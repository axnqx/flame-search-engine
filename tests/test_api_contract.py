from datetime import date
from fastapi.testclient import TestClient
import app.main as main
from app.storage.document import Document
from app.models import Account

client = TestClient(main.app)


def test_health_is_local_development_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_find_accepts_required_nullable_fields(monkeypatch):
    async def fake_find(request):
        from app.models import FindResponse
        return FindResponse(results=[])
    monkeypatch.setattr(main.search_service, "find", fake_find)
    response = client.post("/find", json={"contract": "agent-search/1", "query": "anything", "role": None, "freshness": None})
    assert response.status_code == 200
    assert response.json() == {"results": []}


def test_find_rejects_missing_required_role():
    response = client.post("/find", json={"contract": "agent-search/1", "query": "anything", "freshness": None})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unsupported"


def test_find_rejects_invalid_contract():
    response = client.post("/find", json={"contract": "agent-search/2", "query": "anything", "role": None, "freshness": None})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unsupported"


def test_find_rejects_nonpositive_freshness():
    response = client.post("/find", json={"contract": "agent-search/1", "query": "anything", "role": None, "freshness": {"max_age_days": 0}})
    assert response.status_code == 400


def test_inspect_and_open_response_shapes(monkeypatch):
    async def fake_get(url, account=None, fresh=False):
        return Document(url, "Fixture", "", None, None, [], [])
    monkeypatch.setattr(main.inspection_service.documents, "get", fake_get)
    inspect = client.post("/inspect", json={"contract": "agent-search/1", "url": "https://example.org", "query": "example"})
    opened = client.post("/open", json={"contract": "agent-search/1", "url": "https://example.org", "slice_id": "absent"})
    assert inspect.status_code == 200
    assert inspect.json() == {"outline": [], "warnings": []}
    assert opened.status_code == 404
    assert opened.json()["error"]["code"] == "not_found"


def test_open_returns_exact_requested_slice(monkeypatch):
    async def fake_get(url, account=None, fresh=False):
        from app.storage.document import ContentSlice
        return Document(url, "Fixture", "", date(2025, 1, 2), None, [ContentSlice("wanted", "section", "Wanted", "source content", 2, date(2025, 1, 2))], [])
    monkeypatch.setattr(main.inspection_service.documents, "get", fake_get)
    response = client.post("/open", json={"contract": "agent-search/1", "url": "https://example.org", "slice_id": "wanted"})
    assert response.status_code == 200
    assert response.json() == {"slice_id": "wanted", "kind": "section", "content": "source content", "date": "2025-01-02", "warnings": []}


def test_unknown_paths_do_not_redirect():
    response = client.post("/missing", follow_redirects=False)
    assert response.status_code == 404
    assert response.headers.get("location") is None


def test_find_enforces_response_byte_limit(monkeypatch):
    async def fake_find(request):
        from app.models import FindResponse
        return FindResponse(results=[])
    monkeypatch.setattr(main.search_service, "find", fake_find)
    monkeypatch.setattr(main, "FIND_LIMIT_BYTES", 2)
    response = client.post("/find", json={"contract": "agent-search/1", "query": "anything", "role": None, "freshness": None})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal"


def test_find_endpoint_timeout_is_structured(monkeypatch):
    import asyncio
    async def slow_find(request):
        await asyncio.sleep(0.05)
        from app.models import FindResponse
        return FindResponse(results=[])
    monkeypatch.setattr(main.search_service, "find", slow_find)
    monkeypatch.setattr(main, "timeout_for_url", lambda url: 0.005)
    response = client.post("/find", json={"contract": "agent-search/1", "query": "anything", "role": None, "freshness": None})
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "not_found"