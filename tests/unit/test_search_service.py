from datetime import date
from app.models import FindRequest
from app.services.search_service import SearchService

class FakeFetcher:
    async def fetch(self, url, headers=None):
        from app.services.document_fetcher import FetchedPage
        body = b"""<html><body><a href='https://example.org/irrelevant'>Contact us</a><article><a href='https://example.com/pump'>Pump trips after 20 minutes fix</a><p>Replace the blocked suction filter.</p></article><a href='https://example.com/pump'>Pump trips after 20 minutes fix</a></body></html>"""
        return FetchedPage(url, body, 200, {"content-type": "text/html"})


def test_search_uses_provided_source_deduplicates_and_ranks():
    import asyncio
    request = FindRequest(contract="agent-search/1", query="Pump trips after 20 minutes", role="engineering", freshness=None, source={"search_url": "https://example.com/find"})
    response = asyncio.run(SearchService(FakeFetcher(), validator=lambda url: url).find(request))
    assert len(response.results) == 1
    assert response.results[0].url == "https://example.com/pump"
    assert "Pump trips" in response.results[0].title
