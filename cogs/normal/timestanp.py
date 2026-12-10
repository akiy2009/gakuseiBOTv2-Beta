"""Discord timestamp generator with friendly Japanese date input."""

from datetime import datetime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands

_JST = ZoneInfo("Asia/Tokyo")


def parse_timestamp_datetime(value: str) -> datetime:
    """Parse supported Japanese-local date formats into an aware datetime."""
    for date_format in ("%Y-%m-%d %H:%M", "%Y/%m/%d/%H:%M"):
        try:
            return datetime.strptime(value.strip(), date_format).replace(tzinfo=_JST)
        except ValueError:
            continue
    raise ValueError("日時は YYYY-MM-DD HH:MM 形式で入力してください。")


class SetTimestamp(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="timestamp",
        description="日本時間の日時をDiscordタイムスタンプに変換します",
    )
    @app_commands.describe(
        date_str="日本時間。例: 2026-12-15 18:30（旧形式 YYYY/MM/DD/HH:MM も可）",
        type="Discord上での表示形式",
    )
    @app_commands.choices(
        type=[
            app_commands.Choice(name="日時（おすすめ）", value="f"),
            app_commands.Choice(name="日時＋曜日", value="F"),
            app_commands.Choice(name="日付のみ", value="D"),
            app_commands.Choice(name="時刻のみ", value="t"),
            app_commands.Choice(name="短い日付", value="d"),
            app_commands.Choice(name="現在時刻との差", value="R"),
        ]
    )
    async def timestamp(
        self,
        interaction: discord.Interaction,
        date_str: str,
        type: app_commands.Choice[str],
    ) -> None:
        try:
            parsed_date = parse_timestamp_datetime(date_str)
        except ValueError:
            await interaction.response.send_message(
                "日時を読み取れませんでした。\n"
                "例：`2026-12-15 18:30`（日本時間）\n"
                "旧形式 `2026/12/15/18:30` も使用できます。",
                ephemeral=True,
            )
            return

        unix_time = int(parsed_date.timestamp())
        timestamp_text = f"<t:{unix_time}:{type.value}>"
        embed = discord.Embed(
            title="Discordタイムスタンプ",
            description=f"**表示プレビュー**\n{timestamp_text}",
            color=discord.Color.dark_grey(),
        )
        embed.add_field(
            name="コピー用コード",
            value=f"`{timestamp_text}`",
            inline=False,
        )
        embed.add_field(
            name="入力日時（日本時間）",
            value=parsed_date.strftime("%Y年%m月%d日 %H:%M JST"),
            inline=True,
        )
        embed.add_field(
            name="表示形式",
            value=type.name,
            inline=True,
        )
        embed.set_footer(
            text="コードをコピーしてDiscordのメッセージに貼り付けてください。"
        )
        await interaction.response.send_message(
            embed=embed,
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SetTimestamp(bot))
