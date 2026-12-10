from cogs.admin.admin import _is_runtime_cog_module


def test_reload_validation_accepts_only_existing_runtime_cogs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "cogs" / "normal").mkdir(parents=True)
    (tmp_path / "cogs" / "normal" / "ping.py").write_text(
        "async def setup(bot): pass\n", encoding="utf-8"
    )

    assert _is_runtime_cog_module("cogs.normal.ping")
    assert not _is_runtime_cog_module("os")
    assert not _is_runtime_cog_module("cogs.normal.missing")
    assert not _is_runtime_cog_module("cogs..ping")
    assert not _is_runtime_cog_module("cogs.normal.__init__")
    assert not _is_runtime_cog_module("cogs.normal.test_private")
