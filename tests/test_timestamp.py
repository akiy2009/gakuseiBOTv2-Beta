from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from cogs.normal.timestanp import parse_timestamp_datetime


def test_parse_timestamp_accepts_recommended_format():
    value = parse_timestamp_datetime("2026-12-15 18:30")

    assert value == datetime(2026, 12, 15, 18, 30, tzinfo=ZoneInfo("Asia/Tokyo"))


def test_parse_timestamp_keeps_legacy_format_compatible():
    value = parse_timestamp_datetime("2026/12/15/18:30")

    assert value == datetime(2026, 12, 15, 18, 30, tzinfo=ZoneInfo("Asia/Tokyo"))


@pytest.mark.parametrize("value", ["", "2026-13-01 12:00", "2026/12/15", "not a date"])
def test_parse_timestamp_rejects_invalid_input(value):
    with pytest.raises(ValueError):
        parse_timestamp_datetime(value)
