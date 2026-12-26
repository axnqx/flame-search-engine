import asyncio
from datetime import date, timedelta
from app.models import FindRequest
from app.services.search_service import SearchService

class JsonFetcher:
    def __init__(self, payload):
        self.payload = payload
    async def fetch(self, url, headers=None):
        from app.services.document_fetcher import FetchedPage
        import json
        return FetchedPage(url, json.dumps(self.payload).encode(), 200, {"content-type": "application/json"})


def test_freshness_filters_known_old_results_without_inventing_unknown_dates():
    payload = {"results": [
        {"url": "https://example.com/old", "title": "Pump filter replacement", "date": "2001-01-01", "snippet": "Pump filter replacement guide."},
        {"url": "https://example.com/unknown", "title": "Pump filter replacement", "snippet": "Pump filter replacement guide."},
    ]}
    request = FindRequest(contract="agent-search/1", query="Pump filter replacement", role=None, freshness={"max_age_days": 30}, source={"search_url": "https://example.com/search"})
    results = asyncio.run(SearchService(JsonFetcher(payload), validator=lambda url: url).find(request)).results
    assert [item.url for item in results] == ["https://example.com/unknown"]
    assert results[0].date is None


def test_search_never_returns_more_than_ten_results():
    payload = {"results": [{"url": f"https://example.com/pump-{i}", "title": f"Pump filter replacement {i}", "snippet": "Pump filter replacement instructions."} for i in range(12)]}
    request = FindRequest(contract="agent-search/1", query="Pump filter replacement", role=None, freshness=None, source={"search_url": "https://example.com/search"})
    results = asyncio.run(SearchService(JsonFetcher(payload), validator=lambda url: url).find(request)).results
    assert len(results) == 10
