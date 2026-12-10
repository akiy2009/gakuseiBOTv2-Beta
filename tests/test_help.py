import discord
from discord import app_commands

from cogs.normal.help import flatten_commands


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
