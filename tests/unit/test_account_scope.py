import httpx
import pytest
from app.models import Account, InspectRequest
from app.services.authentication_service import AuthenticationService
from app.services.document_fetcher import DocumentFetcher
from app.services.document_service import DocumentService, InspectionService


@pytest.mark.asyncio
async def test_supplied_credentials_are_never_sent_to_an_unrelated_host():
    seen = []
    async def handler(request: httpx.Request):
        seen.append((str(request.url), request.headers.get("cookie")))
        return httpx.Response(200, text="<html><title>Sign in</title><form><input type='password'></form></html>", headers={"content-type": "text/html"})
    transport = httpx.MockTransport(handler)
    validator = lambda url: url
    service = InspectionService(DocumentService(fetcher=DocumentFetcher(transport=transport, validator=validator), auth=AuthenticationService(transport=transport, validator=validator), validator=validator))
    account = Account(username="person", password="never-send", login_url="https://other.test/login", cookie="private=secret")
    response = await service.inspect(InspectRequest(contract="agent-search/1", url="https://forum.test/topic", query="topic", account=account))
    assert response.warnings[0].code == "login_required"
    assert len(seen) == 1
    assert seen[0][1] is None
    assert "never-send" not in response.model_dump_json()
