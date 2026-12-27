from datetime import date
from app.models import FindRequest
from app.services.search_service import SearchService

class FakeFetcher:
    async def fetch(self, url, headers=None):
        from app.services.document_fetcher import FetchedPage
        body = b"""<html><body><a href='https://example.org/irrelevant'>Contact us</a><article><a href='https://example.com/pump'>Pump trips after 20 minutes fix</a><p>Replace the blocked suction filter.</p></article><a href='https://example.com/pump'>Pump trips after 20 minutes fix</a></body></html>"""
        return FetchedPage(url, body, 200, {"content-type": "text/html"})


class EnrichingFetcher:
    async def fetch(self, url, headers=None):
        from app.services.document_fetcher import FetchedPage
        if url.endswith("/search?q=pump+filter+replacement"):
            body = b'{"results":[{"url":"https://example.com/misleading","title":"Pump filter replacement","snippet":"Pump filter replacement"},{"url":"https://example.com/real","title":"Pump filter replacement","snippet":"Pump filter replacement"}]}'
            return FetchedPage(url, body, 200, {"content-type": "application/json"})
        if url.endswith("/misleading"):
            body = b"<main><h1>Pump filter replacement</h1><p>Unrelated company history and contact details.</p></main>"
        else:
            body = b"<main><h1>Pump filter replacement</h1><p>Replace the pump filter replacement cartridge before restarting.</p></main>"
        return FetchedPage(url, body, 200, {"content-type": "text/html"})


class PageDateFetcher:
    async def fetch(self, url, headers=None):
        from app.services.document_fetcher import FetchedPage
        if url.endswith("/search?q=release+notice"):
            body = b'{"results":[{"url":"https://example.com/old","title":"Release notice","snippet":"Release notice"}]}'
            return FetchedPage(url, body, 200, {"content-type": "application/json"})
        body = b"<html><head><meta property='article:published_time' content='2001-01-01'></head><main><h1>Release notice</h1><p>Old release notice.</p></main></html>"
        return FetchedPage(url, body, 200, {"content-type": "text/html"})


def test_search_uses_provided_source_deduplicates_and_ranks():
    import asyncio
    request = FindRequest(contract="agent-search/1", query="Pump trips after 20 minutes", role="engineering", freshness=None, source={"search_url": "https://example.com/find"})
    response = asyncio.run(SearchService(FakeFetcher(), validator=lambda url: url).find(request))
    assert len(response.results) == 1
    assert response.results[0].url == "https://example.com/pump"
    assert "Pump trips" in response.results[0].title


def test_search_enriches_candidates_with_linked_page_evidence():
    import asyncio
    request = FindRequest(contract="agent-search/1", query="pump filter replacement", role=None, freshness=None, source={"search_url": "https://example.com/search"})
    response = asyncio.run(SearchService(EnrichingFetcher(), validator=lambda url: url).find(request))
    assert response.results[0].url == "https://example.com/real"


def test_freshness_uses_published_date_from_linked_page():
    import asyncio
    request = FindRequest(contract="agent-search/1", query="release notice", role=None, freshness={"max_age_days": 30}, source={"search_url": "https://example.com/search"})
    response = asyncio.run(SearchService(PageDateFetcher(), validator=lambda url: url).find(request))
    assert response.results == []
