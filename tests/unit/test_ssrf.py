import httpx
import pytest
from app.exceptions import EngineError
from app.services.document_fetcher import DocumentFetcher
from app.security.url_validation import validate_url


def test_ssrf_private_and_metadata_addresses_are_blocked():
    for url in ("http://127.0.0.1/", "http://10.10.1.2/", "http://169.254.169.254/latest/meta-data/", "http://[::1]/"):
        with pytest.raises(EngineError):
            validate_url(url)


@pytest.mark.asyncio
async def test_redirect_to_loopback_is_revalidated_and_blocked():
    async def handler(request: httpx.Request):
        return httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})
    fetcher = DocumentFetcher(transport=httpx.MockTransport(handler), validator=validate_url)
    with pytest.raises(EngineError) as exc:
        await fetcher.fetch("https://example.com/start")
    assert exc.value.code == "blocked"
