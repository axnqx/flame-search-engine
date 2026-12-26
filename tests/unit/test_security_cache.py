import pytest
from app.exceptions import EngineError
from app.security.url_validation import validate_url
from app.storage.document_cache import BoundedCache


def test_private_and_non_http_urls_are_blocked():
    with pytest.raises(EngineError):
        validate_url("http://127.0.0.1/admin")
    with pytest.raises(EngineError):
        validate_url("file:///etc/passwd")


def test_cache_is_bounded_and_evicts_oldest():
    cache = BoundedCache(max_entries=2, ttl_seconds=10)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert cache.get("a") is None
    assert cache.get("b") == 2
    assert cache.get("c") == 3
