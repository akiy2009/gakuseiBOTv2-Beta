"""Optional HSS-backed timetable command for gakuseiBOT."""

from __future__ import annotations

import logging
import os
import sys
from collections.abc import Iterable
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands

logger = logging.getLogger(__name__)

_REQUIRED_ENV = ("HSS_API_TOKEN", "HSS_SCHOOL_ID", "HSS_GRADE", "HSS_CLASS")
_DAY_LABELS = {
    "sun": "日曜日",
    "mon": "月曜日",
    "tue": "火曜日",
    "wed": "水曜日",
    "thu": "木曜日",
    "fri": "金曜日",
    "sat": "土曜日",
}
_DAY_VALUES = {
    "日曜日": "sun",
    "月曜日": "mon",
    "火曜日": "tue",
    "水曜日": "wed",
    "木曜日": "thu",
    "金曜日": "fri",
    "土曜日": "sat",
}
_DAY_CHOICES = [
    app_commands.Choice(name=label, value=value) for label, value in _DAY_VALUES.items()
]
_MAX_LESSONS = 20
_MAX_EMBED_DESCRIPTION = 3900
_TOKYO_TIMEZONE = ZoneInfo("Asia/Tokyo")
_WEEKDAY_VALUES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def current_day_value(now: datetime | None = None) -> str:
    """Return the current weekday in Japan Standard Time."""
    local_now = (now or datetime.now(_TOKYO_TIMEZONE)).astimezone(_TOKYO_TIMEZONE)
    return _WEEKDAY_VALUES[local_now.weekday()]


def _positive_int_env(name: str) -> int:
    """Read a required positive integer from the process environment."""
    raw_value = os.getenv(name, "").strip()
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be a positive integer") from error
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _safe_label(value: Any, limit: int = 100) -> str:
    """Normalize untrusted API text before placing it in a Discord embed."""
    text = " ".join(str(value or "").split())
    if not text:
        return ""
    return discord.utils.escape_markdown(text)[:limit]


def format_lessons(lessons: Iterable[Any] | None) -> str:
    """Format HSS lesson objects within Discord's embed description limit."""
    if lessons is None:
        return "この曜日には登録された授業がありません。"

    rows: list[str] = []
    current_length = 0

    for index, lesson in enumerate(lessons, start=1):
        if index > _MAX_LESSONS:
            row = "…残りのコマは省略しました。"
        elif lesson is None:
            row = f"**{index}限** 登録なし"
        else:
            name = _safe_label(getattr(lesson, "name", None)) or "名称未設定"
            place = _safe_label(getattr(lesson, "place", None))
            if bool(getattr(lesson, "is_event", False)):
                name = f"{name}（行事）"
            suffix = f" — {place}" if place else ""
            row = f"**{index}限** {name}{suffix}"

        extra_length = len(row) + (1 if rows else 0)
        if current_length + extra_length > _MAX_EMBED_DESCRIPTION:
            marker = "…以降の内容は文字数制限のため省略しました。"
            if rows and current_length + len(marker) + 1 <= _MAX_EMBED_DESCRIPTION:
                rows.append(marker)
            elif not rows:
                rows.append(row[: _MAX_EMBED_DESCRIPTION - 1] + "…")
            break

        rows.append(row)
        current_length += extra_length
        if index > _MAX_LESSONS:
            break

    return "\n".join(rows) if rows else "この曜日には登録された授業がありません。"


class HssTimetableCog(commands.Cog):
    """Display one configured HSS school's timetable without blocking Bot startup."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client: Any | None = None
        self.school: Any | None = None
        self.classroom: Any | None = None
        self.grade: int | None = None
        self.class_number: int | None = None
        self.state = "not_configured"

    async def cog_load(self) -> None:
        settings = {name: os.getenv(name, "").strip() for name in _REQUIRED_ENV}
        if not all(settings.values()):
            self.state = "not_configured"
            return

        # The repository, Docker image, and CI all target Python 3.12.x.
        if sys.version_info < (3, 12):
            self.state = "unsupported_python"
            logger.warning("HSS timetable integration requires Python 3.12 or later.")
            return

        try:
            school_id = _positive_int_env("HSS_SCHOOL_ID")
            self.grade = _positive_int_env("HSS_GRADE")
            self.class_number = _positive_int_env("HSS_CLASS")
        except ValueError:
            self.state = "invalid_configuration"
            logger.warning(
                "HSS timetable configuration contains an invalid positive integer."
            )
            return

        try:
            import hss

            # HSS.py 2.x public API: Client -> setup(token) -> get_school(id).
            client = hss.Client()
            self.client = client
            await client.setup(token=settings["HSS_API_TOKEN"])

            school = client.get_school(school_id)
            if school is None:
                self.state = "school_not_found"
                logger.warning(
                    "HSS could not access the configured school (school_id=%s).",
                    school_id,
                )
                await self._close_client()
                return

            classroom = school.classes.get(self.grade, {}).get(self.class_number)
            if classroom is None:
                self.state = "class_not_found"
                logger.warning(
                    "HSS could not find the configured grade/class (grade=%s, class=%s).",
                    self.grade,
                    self.class_number,
                )
                await self._close_client()
                return

            self.school = school
            self.classroom = classroom
            self.state = "ready"
            logger.info(
                "HSS timetable integration is ready (school_id=%s, grade=%s, class=%s).",
                school_id,
                self.grade,
                self.class_number,
            )
        except ImportError:
            self.state = "missing_dependency"
            logger.warning(
                "HSS timetable is configured but HSS.py is not installed. "
                "Install requirements-hss.txt using Python 3.12."
            )
            await self._close_client()
        except Exception as error:
            self.state = "connection_failed"
            # Never log the token or exception message: HTTP libraries may include
            # request details. The exception class is enough for operational triage.
            logger.warning(
                "HSS timetable initialization failed (%s). Check configuration and API access.",
                type(error).__name__,
            )
            await self._close_client()

    async def _close_client(self) -> None:
        """Close the HSS HTTP session once, including partial initialization paths."""
        client, self.client = self.client, None
        if client is None:
            return
        try:
            await client.close()
        except Exception:
            logger.debug("HSS client cleanup failed.", exc_info=True)

    async def cog_unload(self) -> None:
        await self._close_client()

    def _unavailable_message(self) -> str:
        messages = {
            "not_configured": "HSS 時間割は未設定です。運営に HSS_API_TOKEN、HSS_SCHOOL_ID、HSS_GRADE、HSS_CLASS の設定を依頼してください。",
            "unsupported_python": "HSS 時間割機能には Python 3.12 以上が必要です。",
            "invalid_configuration": "HSS の設定値が不正です。運営に確認してください。",
            "missing_dependency": "HSS の追加ライブラリがインストールされていません。運営に確認してください。",
            "school_not_found": "設定された学校データを取得できません。学校 ID と API 権限を確認してください。",
            "class_not_found": "設定された学年・クラスが見つかりません。HSS の設定を確認してください。",
            "connection_failed": "HSS API に接続できませんでした。トークンと接続状態を運営に確認してください。",
        }
        return messages.get(
            self.state, "HSS 時間割機能は現在利用できません。運営に確認してください。"
        )

    @app_commands.command(
        name="timetable", description="HSS に登録された曜日別の時間割を表示します"
    )
    @app_commands.choices(day=_DAY_CHOICES)
    async def timetable(
        self,
        interaction: discord.Interaction,
        day: app_commands.Choice[str] | None = None,
    ) -> None:
        if self.state != "ready" or self.classroom is None or self.school is None:
            await interaction.response.send_message(
                self._unavailable_message(),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return

        # Omitted day means today in Japan Standard Time; explicit choices remain available.
        day_value = day.value if day is not None else current_day_value()

        # HSS.py 2.x exposes class timetable data as timeline.mon/tue/... .
        day_timeline = getattr(self.classroom.timeline, day_value, None)
        lessons = getattr(day_timeline, "lessons", None)
        embed = discord.Embed(
            title=f"{_safe_label(self.school.name, 180)} — {_DAY_LABELS[day_value]}",
            description=format_lessons(lessons),
            color=discord.Color.blurple(),
        )
        embed.set_footer(text=f"{self.grade}年 {self.class_number}組 | HSS API")
        await interaction.response.send_message(
            embed=embed,
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(HssTimetableCog(bot))
