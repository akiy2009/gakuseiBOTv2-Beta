import asyncio
from unittest.mock import AsyncMock

import main


def test_load_cog_with_timing_returns_true_and_clears_failure(monkeypatch):
    async def run():
        monkeypatch.setattr(main.bot, "load_extension", AsyncMock())
        main.bot.load_failures["cogs.normal.example"] = "previous failure"
        main.bot.skipped_cogs.add("cogs.normal.example")

        result = await main.load_cog_with_timing("cogs.normal.example")

        assert result is True
        assert "cogs.normal.example" not in main.bot.load_failures
        assert "cogs.normal.example" not in main.bot.skipped_cogs

    asyncio.run(run())


def test_load_cog_with_timing_returns_false_and_records_failure(monkeypatch):
    async def run():
        async def fail(_module):
            raise RuntimeError("import failed")

        monkeypatch.setattr(main.bot, "load_extension", fail)

        result = await main.load_cog_with_timing("cogs.normal.broken")

        assert result is False
        assert main.bot.load_failures["cogs.normal.broken"] == "import failed"

    asyncio.run(run())
