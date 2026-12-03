from datetime import datetime, timedelta, timezone

import pytest

import scripts.check_bot_heartbeat as heartbeat
from scripts.check_bot_heartbeat import _parse_timestamp, check_heartbeat


NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


def test_heartbeat_is_healthy_within_age_limit(monkeypatch):
    # Network access is not used by this unit test; test timestamp parsing separately.
    timestamp = (NOW - timedelta(seconds=120)).isoformat()
    parsed = _parse_timestamp(timestamp)
    assert parsed == NOW - timedelta(seconds=120)


def test_heartbeat_timestamp_requires_timezone():
    with pytest.raises(ValueError):
        _parse_timestamp("2026-12-03T12:00:00")


@pytest.mark.parametrize(
    "url",
    [
        "http://example.supabase.co",
        "https://user:pass@example.supabase.co",
        "https://example.supabase.co?token=secret",
    ],
)
def test_heartbeat_rejects_unsafe_supabase_urls(url):
    with pytest.raises(ValueError):
        check_heartbeat(url, "service-key", now=NOW)


def test_heartbeat_requires_key_and_positive_age():
    with pytest.raises(ValueError):
        check_heartbeat("https://example.supabase.co", "", now=NOW)
    with pytest.raises(ValueError):
        check_heartbeat(
            "https://example.supabase.co",
            "service-key",
            max_age_seconds=0,
            now=NOW,
        )


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        import json

        return json.dumps(self.payload).encode("utf-8")


def test_heartbeat_check_reports_fresh_row(monkeypatch):
    checked_at = (NOW - timedelta(seconds=120)).isoformat()
    monkeypatch.setattr(
        heartbeat,
        "urlopen",
        lambda request, timeout: FakeResponse([{"checked_at": checked_at}]),
    )

    result = check_heartbeat(
        "https://example.supabase.co",
        "service-key",
        max_age_seconds=600,
        now=NOW,
    )

    assert result["healthy"] == "true"
    assert result["age_seconds"] == "120"


def test_heartbeat_check_reports_stale_row(monkeypatch):
    checked_at = (NOW - timedelta(seconds=900)).isoformat()
    monkeypatch.setattr(
        heartbeat,
        "urlopen",
        lambda request, timeout: FakeResponse([{"checked_at": checked_at}]),
    )

    result = check_heartbeat(
        "https://example.supabase.co",
        "service-key",
        max_age_seconds=600,
        now=NOW,
    )

    assert result["healthy"] == "false"
    assert "stale" in result["detail"]


def test_heartbeat_check_reports_missing_row(monkeypatch):
    monkeypatch.setattr(
        heartbeat,
        "urlopen",
        lambda request, timeout: FakeResponse([]),
    )

    result = check_heartbeat(
        "https://example.supabase.co",
        "service-key",
        now=NOW,
    )

    assert result["healthy"] == "false"
    assert result["last_seen"] == "never"
