import asyncio
from types import SimpleNamespace

from cogs.normal.ping import PingBOTandWEB
from cogs.normal.shorten import URLShortener


def test_ping_cog_reuses_and_closes_http_session():
    async def run():
        cog = PingBOTandWEB(SimpleNamespace())
        await cog.cog_load()
        session = cog.session
        assert session is not None
        assert not session.closed
        await cog.cog_unload()
        assert session.closed

    asyncio.run(run())


def test_shortener_cog_reuses_and_closes_http_session():
    async def run():
        cog = URLShortener(SimpleNamespace())
        await cog.cog_load()
        session = cog.session
        assert session is not None
        assert not session.closed
        await cog.cog_unload()
        assert session.closed

    asyncio.run(run())
