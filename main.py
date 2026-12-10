from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path
from typing import Any

import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from bot_logging import configure_logging, get_startup_log

# Load .env before reading any configuration. Existing environment variables win.
load_dotenv(Path(os.getenv("ENV_FILE", ".env")), override=False)
configure_logging()
logger = logging.getLogger(__name__)

PREFIX = os.getenv("PREFIX", "/").strip() or "/"


def _read_heavy_threshold() -> float:
    try:
        value = float(os.getenv("HEAVY_THRESHOLD", "1.5"))
        return value if value > 0 else 1.5
    except ValueError:
        logger.warning("HEAVY_THRESHOLD must be a positive number; using 1.5 seconds.")
        return 1.5


HEAVY_THRESHOLD = _read_heavy_threshold()
HEAVY_COGS_PATH = Path(os.getenv("HEAVY_COGS_PATH", "data/heavy_cogs.json"))


def _read_optional_id(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        logger.warning("%s must be an integer; related feature is disabled.", name)
        return None


REPORT_CHANNEL_ID = _read_optional_id("REPORT_CHANNEL_ID")

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# Used by the admin Cog to display/clear extension load failures.
bot.load_failures = {}
bot.skipped_cogs = set()

status_list = [
    discord.Game("動作中..."),
    discord.Game("コマンドを待機中"),
    discord.Game("ヘルプを確認中"),
    discord.Game("ダッシュボードを確認中"),
]

_status_index = 0
_cogs_loaded = False
_commands_synced = False
_startup_reported = False
_observer: Observer | None = None
_reload_tasks: dict[str, asyncio.Task[None]] = {}


def load_heavy_cog_list() -> list[str]:
    """Return the configured list, recovering safely from a missing/broken file."""
    if not HEAVY_COGS_PATH.exists():
        return []
    try:
        with HEAVY_COGS_PATH.open("r", encoding="utf-8") as file:
            value = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        logger.warning("Could not read %s: %s", HEAVY_COGS_PATH, error, exc_info=True)
        return []

    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        logger.warning("%s must contain a JSON array of strings.", HEAVY_COGS_PATH)
        return []
    return value


def save_heavy_cog_list(cog_list: list[str]) -> None:
    """Persist the heavy Cog list, creating the data directory when needed."""
    HEAVY_COGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with HEAVY_COGS_PATH.open("w", encoding="utf-8") as file:
        json.dump(cog_list, file, indent=2, ensure_ascii=False)


async def load_all_cogs() -> bool:
    """Load every runtime Cog and report whether startup loading fully succeeded.

    Successfully loaded extensions are left untouched on a retry. Failed extensions
    remain eligible for a retry on the next gateway ready event.
    """
    heavy_cogs = set(load_heavy_cog_list())
    cog_root = Path("cogs")
    if not cog_root.is_dir():
        logger.warning("cogs/ directory was not found; no Cogs were loaded.")
        return False

    all_loaded = True
    for file_path in sorted(cog_root.rglob("*.py")):
        if (
            file_path.name == "__init__.py"
            or file_path.stem.startswith("test_")
            or file_path.stem.endswith("_test")
            or "tests" in file_path.parts
        ):
            continue

        cog_module = ".".join(file_path.with_suffix("").parts)
        cog_name = file_path.stem
        if cog_name in heavy_cogs or cog_module in heavy_cogs:
            bot.skipped_cogs.add(cog_module)
            logger.info("Skipping configured heavy Cog: %s", cog_module)
            continue

        if cog_module in bot.extensions:
            continue

        if not await load_cog_with_timing(cog_module):
            all_loaded = False

    if not all_loaded:
        logger.warning(
            "One or more Cogs failed to load. They will be retried on the next ready event."
        )
    return all_loaded


async def load_cog_with_timing(cog_module: str) -> bool:
    """Load or reload one Cog, returning success for startup retry decisions."""
    start = time.perf_counter()
    try:
        try:
            await bot.load_extension(cog_module)
            action = "Load"
        except commands.ExtensionAlreadyLoaded:
            await bot.reload_extension(cog_module)
            action = "Reload"

        elapsed = time.perf_counter() - start
        bot.load_failures.pop(cog_module, None)
        bot.skipped_cogs.discard(cog_module)
        logger.info("%s %s completed in %.2fs", action, cog_module, elapsed)
        if elapsed > HEAVY_THRESHOLD:
            logger.warning(
                "Cog %s took %.2fs (warning threshold: %.2fs)",
                cog_module,
                elapsed,
                HEAVY_THRESHOLD,
            )
        return True
    except Exception as error:
        bot.load_failures[cog_module] = str(error)
        logger.exception("Failed to load/reload Cog %s", cog_module)
        return False


class CogChangeHandler(FileSystemEventHandler):
    def __init__(self, loop: asyncio.AbstractEventLoop):
        self.loop = loop

    def _schedule_reload(self, event: Any, path_override: str | None = None) -> None:
        if event.is_directory:
            return

        path = Path(path_override or event.src_path)
        if path.suffix != ".py" or path.name == "__init__.py":
            return

        try:
            relative_path = path.resolve().relative_to(Path.cwd().resolve())
        except (OSError, ValueError):
            return

        if (
            not relative_path.parts
            or relative_path.parts[0] != "cogs"
            or "tests" in relative_path.parts
            or relative_path.stem.startswith("test_")
            or relative_path.stem.endswith("_test")
        ):
            return

        cog_module = ".".join(relative_path.with_suffix("").parts)
        # Watchdog can emit several events while an editor saves a file.
        # Marshal the event onto the Discord loop and debounce reloads there.
        self.loop.call_soon_threadsafe(_queue_cog_reload, cog_module)

    def on_modified(self, event: Any) -> None:
        self._schedule_reload(event)

    def on_created(self, event: Any) -> None:
        self._schedule_reload(event)

    def on_moved(self, event: Any) -> None:
        # Editors commonly save via atomic rename (temporary file -> target).
        if not event.is_directory:
            self._schedule_reload(event, event.dest_path)


async def _reload_after_delay(cog_module: str) -> None:
    task = asyncio.current_task()
    try:
        await asyncio.sleep(0.75)
        await load_cog_with_timing(cog_module)
    except asyncio.CancelledError:
        raise
    finally:
        if _reload_tasks.get(cog_module) is task:
            _reload_tasks.pop(cog_module, None)


def _queue_cog_reload(cog_module: str) -> None:
    """Debounce repeated filesystem events before reloading an extension."""
    previous = _reload_tasks.get(cog_module)
    if previous is not None:
        previous.cancel()
    _reload_tasks[cog_module] = asyncio.create_task(
        _reload_after_delay(cog_module),
        name=f"cog-reload:{cog_module}",
    )


def start_watching(loop: asyncio.AbstractEventLoop) -> None:
    """Start one watcher at most, even when Discord reconnects."""
    global _observer

    if _observer is not None and _observer.is_alive():
        return
    if not Path("cogs").is_dir():
        logger.warning("Watchdog was not started because cogs/ is missing.")
        return

    try:
        observer = Observer()
        observer.schedule(CogChangeHandler(loop), path="cogs", recursive=True)
        observer.start()
        _observer = observer
        logger.info("Cog folder monitoring started.")
    except Exception:
        logger.exception("Could not start Cog watcher")


@tasks.loop(seconds=300)
async def change_status() -> None:
    global _status_index

    if not status_list:
        return
    await bot.change_presence(activity=status_list[_status_index])
    _status_index = (_status_index + 1) % len(status_list)


@change_status.before_loop
async def before_change_status() -> None:
    await bot.wait_until_ready()


@change_status.error
async def on_change_status_error(error: Exception) -> None:
    logger.error(
        "Presence rotation task failed and will stop.",
        exc_info=(type(error), error, error.__traceback__),
    )


async def send_startup_report() -> None:
    if REPORT_CHANNEL_ID is None:
        return

    try:
        channel = bot.get_channel(REPORT_CHANNEL_ID)
        if channel is None:
            channel = await bot.fetch_channel(REPORT_CHANNEL_ID)
    except (discord.NotFound, discord.Forbidden, discord.HTTPException) as error:
        logger.warning("Could not access startup report channel: %s", error)
        return

    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        logger.warning("REPORT_CHANNEL_ID is not a text channel or thread.")
        return

    content = get_startup_log().strip() or "起動ログはありません。"
    chunk_size = 3900
    for offset in range(0, len(content), chunk_size):
        embed = discord.Embed(
            title="BOT 起動ログ",
            description=f"```\n{content[offset : offset + chunk_size]}\n```",
            color=discord.Color.green(),
        )
        try:
            await channel.send(embed=embed)
        except (discord.Forbidden, discord.HTTPException) as error:
            logger.warning("Could not send startup report: %s", error)
            return


@bot.event
async def on_ready() -> None:
    global _cogs_loaded, _commands_synced, _startup_reported

    logger.info("Logged in as %s (ID: %s)", bot.user, bot.user.id)

    # on_ready can run more than once after a gateway reconnect. Keep failed Cog
    # loads retryable instead of permanently marking a partial startup as complete.
    if not _cogs_loaded:
        _cogs_loaded = await load_all_cogs()

    if not _commands_synced:
        try:
            synced = await bot.tree.sync()
            logger.info("Synced %d slash commands", len(synced))
            _commands_synced = True
        except Exception:
            logger.exception("Slash command synchronization failed")

    start_watching(asyncio.get_running_loop())
    if not change_status.is_running():
        change_status.start()

    if not _startup_reported:
        await send_startup_report()
        _startup_reported = True


if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token or token == "your_discord_bot_token_here":
        raise SystemExit(
            "DISCORD_TOKEN is missing. Set it in the environment or in a .env file."
        )
    try:
        bot.run(token)
    finally:
        # Stop the watchdog thread even when login or gateway startup fails.
        observer = _observer
        if observer is not None and observer.is_alive():
            observer.stop()
            observer.join(timeout=5)
