import asyncio

import main


def test_cog_reload_events_are_debounced(monkeypatch):
    async def run():
        calls = []

        async def fake_load(module):
            calls.append(module)
            return True

        monkeypatch.setattr(main, "load_cog_with_timing", fake_load)
        main._reload_tasks.clear()

        main._queue_cog_reload("cogs.normal.ping")
        await asyncio.sleep(0.1)
        main._queue_cog_reload("cogs.normal.ping")
        await asyncio.sleep(0.9)

        assert calls == ["cogs.normal.ping"]
        assert "cogs.normal.ping" not in main._reload_tasks

    asyncio.run(run())
