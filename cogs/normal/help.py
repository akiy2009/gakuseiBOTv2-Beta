"""Interactive, paginated help for slash commands and nested command groups."""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands
from discord.ui import Select, View


_PAGE_SIZE = 20
_EMBED_COLOR = discord.Color.dark_grey()


def flatten_commands(
    commands_list: list[app_commands.Command | app_commands.Group],
    prefix: str = "",
) -> list[tuple[str, str]]:
    """Return qualified command paths and descriptions, including group paths."""
    flattened: list[tuple[str, str]] = []
    for command in commands_list:
        qualified_name = f"{prefix} {command.name}".strip()
        description = command.description or "説明は登録されていません。"
        flattened.append((qualified_name, description))
        if isinstance(command, app_commands.Group):
            flattened.extend(flatten_commands(command.commands, qualified_name))
    return flattened


class HelpSelect(Select):
    def __init__(self, entries: list[tuple[str, str]], start: int):
        self.entries = entries
        self.start = start
        options = [
            discord.SelectOption(
                label=f"/{name}"[:100],
                value=str(index),
                description=description[:100],
            )
            for index, (name, description) in enumerate(
                entries[start : start + _PAGE_SIZE], start=start
            )
        ]
        super().__init__(
            placeholder="コマンドを選択して詳細を確認",
            options=options,
            min_values=1,
            max_values=1,
            row=0,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if not isinstance(self.view, HelpView):
            await interaction.response.send_message(
                "ヘルプ画面を更新してください。/help を再実行してください。",
                ephemeral=True,
            )
            return
        try:
            name, description = self.entries[int(self.values[0])]
        except (ValueError, IndexError):
            await interaction.response.send_message(
                "コマンド情報を取得できませんでした。/help を再実行してください。",
                ephemeral=True,
            )
            return
        embed = discord.Embed(
            title=f"/{name}",
            description=description,
            color=_EMBED_COLOR,
        )
        embed.add_field(
            name="使い方",
            value=f"`/{name}` を入力し、表示される項目に沿って実行してください。",
            inline=False,
        )
        self.view.showing_detail = True
        self.view.refresh()
        embed.set_footer(text="一覧に戻るには「一覧へ戻る」を押してください。")
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpPageButton(discord.ui.Button):
    def __init__(self, direction: int, disabled: bool):
        self.direction = direction
        super().__init__(
            label="前へ" if direction < 0 else "次へ",
            style=discord.ButtonStyle.secondary,
            disabled=disabled,
            row=1,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if not isinstance(self.view, HelpView):
            return
        self.view.page = max(
            0,
            min(self.view.page + self.direction, self.view.page_count - 1),
        )
        self.view.showing_detail = False
        self.view.refresh()
        await interaction.response.edit_message(
            embed=self.view.make_embed(), view=self.view
        )


class HelpBackButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="一覧へ戻る",
            style=discord.ButtonStyle.primary,
            row=2,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if not isinstance(self.view, HelpView):
            return
        self.view.showing_detail = False
        self.view.refresh()
        await interaction.response.edit_message(
            embed=self.view.make_embed(), view=self.view
        )


class HelpView(View):
    def __init__(self, entries: list[tuple[str, str]]):
        super().__init__(timeout=180)
        self.entries = entries
        self.page = 0
        self.showing_detail = False
        self.page_count = max(1, (len(entries) + _PAGE_SIZE - 1) // _PAGE_SIZE)
        self.refresh()

    def refresh(self) -> None:
        self.clear_items()
        start = self.page * _PAGE_SIZE
        self.add_item(HelpSelect(self.entries, start))
        self.add_item(HelpPageButton(-1, self.page == 0))
        self.add_item(HelpPageButton(1, self.page >= self.page_count - 1))
        if self.showing_detail:
            self.add_item(HelpBackButton())

    def make_embed(self) -> discord.Embed:
        start = self.page * _PAGE_SIZE
        visible = self.entries[start : start + _PAGE_SIZE]
        lines = [
            f"`/{name}`\n{discord.utils.escape_markdown(description)}"
            for name, description in visible
        ]
        embed = discord.Embed(
            title="コマンドヘルプ",
            description="\n\n".join(lines) or "表示できるコマンドはありません。",
            color=_EMBED_COLOR,
        )
        embed.set_footer(
            text=f"{self.page + 1} / {self.page_count} ページ • 全 {len(self.entries)} コマンド"
        )
        return embed


class HelpCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="help",
        description="コマンド一覧を表示します。選択メニューで使い方も確認できます",
    )
    async def help(self, interaction: discord.Interaction) -> None:
        all_commands = flatten_commands(self.bot.tree.get_commands())
        all_commands.sort(key=lambda entry: entry[0].casefold())

        if not all_commands:
            await interaction.response.send_message(
                "現在、利用できるコマンドがありません。時間をおいて再度お試しください。",
                ephemeral=True,
            )
            return

        view = HelpView(all_commands)
        await interaction.response.send_message(
            embed=view.make_embed(),
            view=view,
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(HelpCog(bot))
