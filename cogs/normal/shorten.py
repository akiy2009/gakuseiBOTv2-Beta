"""URL shortening command with a reusable HTTP connection pool."""

from __future__ import annotations

from urllib.parse import urlsplit

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands


def _valid_http_url(candidate: str) -> bool:
    try:
        parsed = urlsplit(candidate)
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


class URLShortener(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.session: aiohttp.ClientSession | None = None

    async def cog_load(self) -> None:
        connector = aiohttp.TCPConnector(
            limit=50,
            limit_per_host=10,
            ttl_dns_cache=300,
            keepalive_timeout=30,
        )
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=10),
        )

    async def cog_unload(self) -> None:
        if self.session is not None and not self.session.closed:
            await self.session.close()

    @app_commands.command(name="shorten", description="URLを短縮します")
    @app_commands.describe(url="短縮したいURLを入力してください")
    async def shorten(self, interaction: discord.Interaction, url: str) -> None:
        candidate = url.strip()
        if "://" not in candidate:
            candidate = f"https://{candidate}"

        if not _valid_http_url(candidate):
            await interaction.response.send_message(
                "有効な http または https のURLを入力してください。",
                ephemeral=True,
            )
            return

        session = self.session
        if session is None or session.closed:
            await interaction.response.send_message(
                "短縮サービスを準備中です。少し待ってから再試行してください。",
                ephemeral=True,
            )
            return

        await interaction.response.defer(thinking=True)
        try:
            async with session.get(
                "https://is.gd/create.php",
                params={"format": "simple", "url": candidate},
            ) as response:
                result = (await response.text()).strip()
                if response.status != 200 or result.lower().startswith("error:"):
                    await interaction.followup.send(
                        "URL短縮サービスがリクエストを受け付けませんでした。",
                        ephemeral=True,
                    )
                    return

            if not result.startswith(("https://", "http://")):
                await interaction.followup.send(
                    "URL短縮サービスから有効な結果が返されませんでした。",
                    ephemeral=True,
                )
                return
            await interaction.followup.send(f"短縮URL: {result}")
        except (TimeoutError, aiohttp.ClientError):
            await interaction.followup.send(
                "URL短縮サービスに接続できませんでした。時間をおいて再試行してください。",
                ephemeral=True,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(URLShortener(bot))
