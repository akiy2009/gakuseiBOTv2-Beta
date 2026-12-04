import asyncio
import sys
from datetime import datetime, timezone
from types import SimpleNamespace

from cogs.normal import timetable


def _set_hss_environment(monkeypatch, **overrides):
    values = {
        "HSS_API_TOKEN": "test-token-not-for-logs",
        "HSS_SCHOOL_ID": "123",
        "HSS_GRADE": "2",
        "HSS_CLASS": "3",
    }
    values.update(overrides)
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(timetable.sys, "version_info", (3, 12))


def test_hss_integration_is_disabled_when_not_configured(monkeypatch):
    for name in timetable._REQUIRED_ENV:
        monkeypatch.delenv(name, raising=False)

    cog = timetable.HssTimetableCog(bot=object())
    asyncio.run(cog.cog_load())

    assert cog.state == "not_configured"
    assert cog.client is None
    asyncio.run(cog.cog_unload())


def test_hss_configuration_requires_positive_integer_ids(monkeypatch):
    _set_hss_environment(monkeypatch, HSS_GRADE="0")

    cog = timetable.HssTimetableCog(bot=object())
    asyncio.run(cog.cog_load())

    assert cog.state == "invalid_configuration"
    assert cog.client is None


def test_format_lessons_handles_empty_and_missing_values():
    assert timetable.format_lessons([]) == "この曜日には登録された授業がありません。"
    assert timetable.format_lessons(None) == "この曜日には登録された授業がありません。"

    lesson = SimpleNamespace(name="数学", place="第1教室", is_event=False)
    assert timetable.format_lessons([lesson]) == "**1限** 数学 — 第1教室"


def test_format_lessons_escapes_untrusted_markdown_and_limits_rows():
    lesson = SimpleNamespace(name="**通知**", place="@everyone", is_event=True)
    formatted = timetable.format_lessons([lesson] * 25)

    assert "\\*\\*通知\\*\\*" in formatted
    assert len(formatted) <= timetable._MAX_EMBED_DESCRIPTION
    assert "残りのコマは省略しました" in formatted


def test_hss_integration_initializes_and_closes_client(monkeypatch):
    _set_hss_environment(monkeypatch)

    lessons = [SimpleNamespace(name="数学", place="第1教室", is_event=False)]
    classroom = SimpleNamespace(
        timeline=SimpleNamespace(mon=SimpleNamespace(lessons=lessons))
    )
    school = SimpleNamespace(name="テスト高専", classes={2: {3: classroom}})

    class FakeClient:
        def __init__(self):
            self.token = None
            self.closed = False

        async def setup(self, token):
            self.token = token

        def get_school(self, school_id):
            assert school_id == 123
            return school

        async def close(self):
            self.closed = True

    fake_client = FakeClient()
    monkeypatch.setitem(sys.modules, "hss", SimpleNamespace(Client=lambda: fake_client))

    cog = timetable.HssTimetableCog(bot=object())
    asyncio.run(cog.cog_load())

    assert cog.state == "ready"
    assert cog.school is school
    assert cog.classroom is classroom
    assert fake_client.token == "test-token-not-for-logs"

    asyncio.run(cog.cog_unload())
    assert fake_client.closed
    assert cog.client is None


def test_hss_client_is_closed_when_school_is_missing(monkeypatch):
    _set_hss_environment(monkeypatch)

    class FakeClient:
        closed = False

        async def setup(self, token):
            pass

        def get_school(self, school_id):
            return None

        async def close(self):
            self.closed = True

    fake_client = FakeClient()
    monkeypatch.setitem(sys.modules, "hss", SimpleNamespace(Client=lambda: fake_client))

    cog = timetable.HssTimetableCog(bot=object())
    asyncio.run(cog.cog_load())

    assert cog.state == "school_not_found"
    assert fake_client.closed
    assert cog.client is None


def test_hss_client_is_closed_when_class_is_missing(monkeypatch):
    _set_hss_environment(monkeypatch)
    school = SimpleNamespace(name="テスト高専", classes={})

    class FakeClient:
        closed = False

        async def setup(self, token):
            pass

        def get_school(self, school_id):
            return school

        async def close(self):
            self.closed = True

    fake_client = FakeClient()
    monkeypatch.setitem(sys.modules, "hss", SimpleNamespace(Client=lambda: fake_client))

    cog = timetable.HssTimetableCog(bot=object())
    asyncio.run(cog.cog_load())

    assert cog.state == "class_not_found"
    assert fake_client.closed
    assert cog.client is None


def test_current_day_value_uses_japan_standard_time():
    # Monday 15:30 UTC is already Tuesday in Japan.
    now = datetime(2026, 11, 30, 15, 30, tzinfo=timezone.utc)
    assert timetable.current_day_value(now) == "tue"
