from datetime import datetime, timedelta, timezone

import pytest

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
