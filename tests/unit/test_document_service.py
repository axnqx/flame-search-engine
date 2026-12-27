import asyncio

from app.services.authentication_service import AuthenticationService
from app.services.document_fetcher import FetchedPage
from app.services.document_service import DocumentService


class SlowFetcher:
    def __init__(self):
        self.calls = 0

    async def fetch(self, url, headers=None):
        self.calls += 1
        await asyncio.sleep(0.01)
        return FetchedPage(url, b"<main><h1>Notice</h1><p>Visible source text.</p></main>", 200, {"content-type": "text/html"})


def test_concurrent_document_lookups_share_one_fetch():
    async def run():
        fetcher = SlowFetcher()
        validator = lambda url: url
        service = DocumentService(fetcher=fetcher, auth=AuthenticationService(validator=validator), validator=validator)
        documents = await asyncio.gather(
            service.get("https://example.com/notice"),
            service.get("https://example.com/notice"),
        )
        assert documents[0].text == documents[1].text
        assert fetcher.calls == 1

    asyncio.run(run())
