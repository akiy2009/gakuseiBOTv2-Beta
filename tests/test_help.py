import discord
from discord import app_commands

from cogs.normal.help import HelpView, flatten_commands


def _callback():
    async def callback(interaction: discord.Interaction):
        pass

    return callback


def test_flatten_commands_includes_nested_group_commands():
    group = app_commands.Group(name="remind", description="リマインダーを管理")
    group.add_command(
        app_commands.Command(
            name="add",
            description="リマインダーを登録",
            callback=_callback(),
        )
    )
    group.add_command(
        app_commands.Command(
            name="list",
            description="一覧を表示",
            callback=_callback(),
        )
    )
    root = app_commands.Command(
        name="ping",
        description="応答速度を測定",
        callback=_callback(),
    )

    result = flatten_commands([root, group])

    assert ("ping", "応答速度を測定") in result
    assert ("remind", "リマインダーを管理") in result
    assert ("remind add", "リマインダーを登録") in result
    assert ("remind list", "一覧を表示") in result


def test_help_view_paginates_and_uses_stable_select_values():
    entries = [(f"command-{index}", f"説明 {index}") for index in range(45)]

    view = HelpView(entries)

    assert view.page_count == 3
    assert len(view.children) == 3
    select = next(
        child for child in view.children if isinstance(child, discord.ui.Select)
    )
    assert len(select.options) == 20
    assert select.options[0].value == "0"
    assert select.options[-1].value == "19"
    assert "1 / 3 ページ" in view.make_embed().footer.text


def test_help_view_exposes_return_navigation_in_detail_mode():
    view = HelpView([("help", "ヘルプを表示")])
    view.showing_detail = True
    view.refresh()

    assert any(
        isinstance(child, discord.ui.Button) and child.label == "一覧へ戻る"
        for child in view.children
    )
