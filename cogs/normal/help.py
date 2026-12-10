"""Interactive help for both top-level and grouped application commands."""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands
from discord.ui import Select, View


def flatten_commands(
    commands_list: list[app_commands.Command | app_commands.Group],
    prefix: str = "",
) -> list[tuple[str, str]]:
    """Return (qualified command path, description) for every command leaf."""
    flattened: list[tuple[str, str]] = []
    for command in commands_list:
        qualified_name = f"{prefix} {command.name}".strip()
        description = command.description or "説明なし"
        if isinstance(command, app_commands.Group):
            flattened.append((qualified_name, description))
            flattened.extend(flatten_commands(command.commands, qualified_name))
        else:
            flattened.append((qualified_name, description))
    return flattened


class HelpSelect(Select):
    def __init__(self, commands_list: list[tuple[str, str]]):
        self.command_entries = dict(commands_list)
        options = [
            discord.SelectOption(
                label=f"/{name}"[:100],
                value=name[:100],
                description=description[:100],
            )
            for name, description in commands_list[:25]
        ]
        super().__init__(
            placeholder="コマンドを選択してください",
            options=options,
            min_values=1,
            max_values=1,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        qualified_name = self.values[0]
        description = self.command_entries.get(qualified_name)
        if description is None:
            await interaction.response.send_message(
                "選択したコマンドが見つかりません。/help をもう一度実行してください。",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title=f"/{qualified_name}",
            description=description,
            color=discord.Color.blue(),
        )
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpView(View):
    def __init__(self, commands_list: list[tuple[str, str]]):
        super().__init__(timeout=180)
        self.add_item(HelpSelect(commands_list))


class HelpCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="help",
        description="コマンド一覧を表示し、選択して詳細を確認できます",
    )
    async def help(self, interaction: discord.Interaction) -> None:
        all_commands = flatten_commands(self.bot.tree.get_commands())
        all_commands.sort(key=lambda entry: entry[0])

        if not all_commands:
            await interaction.response.send_message(
                "登録されているコマンドはありません。Bot の起動ログを確認してください。",
                ephemeral=True,
            )
            return

        lines = [
            f"/{name} — {description}"
            for name, description in all_commands
        ]
        description = "\n".join(lines)
        if len(description) > 4000:
            description = description[:3997] + "..."

        embed = discord.Embed(
            title="Help - コマンド一覧",
            description=description,
            color=discord.Color.blue(),
        )
        if len(all_commands) > 25:
            embed.set_footer(
                text=f"全{len(all_commands)}件。選択メニューには先頭25件を表示しています。"
            )

        await interaction.response.send_message(
            embed=embed,
            view=HelpView(all_commands) if all_commands else None,
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(HelpCog(bot))
