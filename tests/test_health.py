import asyncio
import sqlite3
from types import SimpleNamespace

import pytest

import cogs.normal.health as health_module
from cogs.normal.health import (
    HealthCog,
    parse_ids,
    safe_supabase_url,
    sqlite_check_sync,
)


def test_parse_ids_ignores_invalid_and_duplicates():
    assert parse_ids("123, 456,invalid,123,-1,0") == {123, 456}


def test_safe_supabase_url_requires_https():
    assert (
        safe_supabase_url("https://example.supabase.co/")
        == "https://example.supabase.co"
    )
    with pytest.raises(ValueError):
        safe_supabase_url("http://example.supabase.co")
    with pytest.raises(ValueError):
        safe_supabase_url("https://user:pass@example.supabase.co")


def test_sqlite_check_passes_for_valid_database(tmp_path):
    path = tmp_path / "health.sqlite3"
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY)")
    connection.commit()
    connection.close()

    assert sqlite_check_sync(str(path)) == "SQLite quick_check: ok"


def test_sqlite_check_does_not_create_missing_database(tmp_path):
    path = tmp_path / "missing.sqlite3"
    with pytest.raises(FileNotFoundError):
        sqlite_check_sync(str(path))
    assert not path.exists()


def test_sqlite_lightweight_check_skips_full_integrity_scan(tmp_path):
    path = tmp_path / "health.sqlite3"
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY)")
    connection.commit()
    connection.close()

    assert sqlite_check_sync(str(path), full_check=False) == "SQLite connection: ok"


def test_health_monitor_runs_full_sqlite_check_only_periodically(monkeypatch):
    calls = []

    def fake_check(path, *, full_check=True):
        calls.append(full_check)
        return "SQLite quick_check: ok" if full_check else "SQLite connection: ok"

    monkeypatch.setattr(health_module, "sqlite_check_sync", fake_check)
    monkeypatch.setenv("HEALTH_SQLITE_FULL_CHECK_INTERVAL_SECONDS", "900")
    monkeypatch.setenv("USER_DATA_DB", "unused.sqlite3")
    cog = HealthCog(SimpleNamespace())

    async def run():
        first = await cog.check_sqlite()
        second = await cog.check_sqlite()
        return first, second

    first, second = asyncio.run(run())
    assert first.ok is True
    assert second.ok is True
    assert calls == [True, False]
