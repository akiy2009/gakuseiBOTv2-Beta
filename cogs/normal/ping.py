"""Discord and website latency diagnostics with a reusable HTTP connection pool."""

from __future__ import annotations

import time

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands


class PingBOTandWEB(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.session: aiohttp.ClientSession | None = None

    async def cog_load(self) -> None:
        # Reuse keep-alive connections instead of paying DNS/TCP/TLS setup
        # costs every time /ping is invoked.
        connector = aiohttp.TCPConnector(
            limit=50,
            limit_per_host=10,
            ttl_dns_cache=300,
            keepalive_timeout=30,
        )
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=5),
        )

    async def cog_unload(self) -> None:
        if self.session is not None and not self.session.closed:
            await self.session.close()

    @app_commands.command(name="ping", description="サービスの応答速度を測定します。")
    async def ping(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)

        latency = self.bot.latency
        latency_ms = round(latency * 1000) if latency is not None else None

        site_latency: int | None = None
        status: int | str = "接続失敗"
        session = self.session
        if session is not None and not session.closed:
            try:
                start_time = time.perf_counter()
                async with session.get("https://gakuseibot.com") as response:
                    site_latency = round((time.perf_counter() - start_time) * 1000)
                    status = response.status
                    # Drain the body after timing headers so aiohttp can reuse
                    # the keep-alive connection on the next command.
                    await response.read()
            except (TimeoutError, aiohttp.ClientError):
                pass

        embed = discord.Embed(title="Ping 結果", color=discord.Color.green())
        embed.add_field(
            name="🔁 Discord API",
            value=f"{latency_ms}ms" if latency_ms is not None else "測定できません",
            inline=False,
        )
        if site_latency is not None:
            embed.add_field(
                name="🌐 公式サイト",
                value=f"{site_latency}ms (HTTP {status})",
                inline=False,
            )
        else:
            embed.add_field(name="🌐 公式サイト", value="接続失敗", inline=False)

        embed.set_footer(text="gakuseiBOTv2 Ping Utility")
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(PingBOTandWEB(bot))
