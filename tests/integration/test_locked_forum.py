from urllib.parse import parse_qs
import httpx
import pytest
from app.models import Account, InspectRequest, OpenRequest
from app.services.authentication_service import AuthenticationService
from app.services.document_fetcher import DocumentFetcher
from app.services.document_service import DocumentService, InspectionService

BASE = "https://forum.test"
LOGIN = BASE + "/login"
QUESTION = BASE + "/questions/pump-trips"
LOGIN_HTML = "<html><title>Sign in</title><form method='post' action='/login'><input type='hidden' name='csrf' value='token-1'><input name='username'><input type='password' name='password'></form></html>"
REPLIES = "".join(f"<h3>Reply {i}</h3><p>Forum member {i} shares a diagnostic step for the motor and pump.</p>" for i in range(1, 14)) + "<h3>Reply 14: confirmed fix</h3><p>Replace the worn suction filter, then verify that the anti-siphon valve is not sticking. The pump ran continuously in the follow-up test.</p>"
FORUM_HTML = f"<html><head><title>Pump trips after 20 minutes</title></head><body><main><h1>Pump trips after 20 minutes</h1><p>Question: Has anyone found a lasting fix?</p>{REPLIES}</main></body></html>"


def make_service(valid=True, login_html=LOGIN_HTML):
    state = {"posts": 0}
    async def handler(request: httpx.Request):
        path = request.url.path
        if path == "/login" and request.method == "GET":
            return httpx.Response(200, text=login_html, headers={"content-type": "text/html"})
        if path == "/login" and request.method == "POST":
            state["posts"] += 1
            values = parse_qs(request.content.decode())
            if valid and values.get("username") == ["tester"] and values.get("password") == ["good-pass"] and values.get("csrf") == ["token-1"]:
                return httpx.Response(303, headers={"location": "/questions/pump-trips", "set-cookie": "session=valid; Path=/"})
            return httpx.Response(200, text=login_html, headers={"content-type": "text/html"})
        if path == "/questions/pump-trips":
            if request.headers.get("cookie") == "session=valid":
                return httpx.Response(200, text=FORUM_HTML, headers={"content-type": "text/html"})
            return httpx.Response(200, text=login_html, headers={"content-type": "text/html"})
        return httpx.Response(404)
    transport = httpx.MockTransport(handler)
    validator = lambda url: url
    fetcher = DocumentFetcher(transport=transport, validator=validator)
    auth = AuthenticationService(transport=transport, validator=validator)
    account = Account(username="tester", password="good-pass" if valid else "wrong-pass", login_url=LOGIN, cookie="")
    return InspectionService(DocumentService(fetcher=fetcher, auth=auth, validator=validator)), account, state


@pytest.mark.asyncio
async def test_authorized_csrf_login_retrieves_all_fourteen_replies_and_fix():
    service, account, state = make_service()
    outline = await service.inspect(InspectRequest(contract="agent-search/1", url=QUESTION, query="confirmed fix pump", account=account))
    assert not outline.warnings
    assert len([item for item in outline.outline if item.title.startswith("Reply")]) == 14
    assert any("confirmed fix" in item.title.casefold() for item in outline.outline)
    chosen = next(item for item in outline.outline if "confirmed fix" in item.title.casefold())
    opened = await service.open(OpenRequest(contract="agent-search/1", url=QUESTION, slice_id=chosen.slice_id, account=account))
    assert "Replace the worn suction filter" in opened.content
    assert "anti-siphon valve" in opened.content
    assert state["posts"] == 1


@pytest.mark.asyncio
async def test_invalid_credentials_return_login_required_and_no_login_shell_content():
    service, account, _state = make_service(valid=False)
    outline = await service.inspect(InspectRequest(contract="agent-search/1", url=QUESTION, query="pump", account=account))
    assert outline.outline == []
    assert outline.warnings[0].code == "login_required"
    opened = await service.open(OpenRequest(contract="agent-search/1", url=QUESTION, slice_id="section_1_login", account=account))
    assert opened.content == ""
    assert opened.warnings[0].code == "login_required"


@pytest.mark.asyncio
async def test_parser_fallback_keeps_malformed_login_shell_content_private(monkeypatch):
    from app.utils import html_parsing

    malformed_login = "<html xmlns:broken><title>Sign in</title><form method='post' action='/login'><input type='hidden' name='csrf' value='token-1'><input name='username'><input type='password' name='password'></form>"
    original = html_parsing.BeautifulSoup

    def fail_lxml(markup, parser):
        if parser == "lxml":
            raise ValueError("malformed namespace")
        return original(markup, parser)

    monkeypatch.setattr(html_parsing, "BeautifulSoup", fail_lxml)
    service, account, _state = make_service(valid=False, login_html=malformed_login)
    outline = await service.inspect(InspectRequest(contract="agent-search/1", url=QUESTION, query="pump", account=account))
    assert outline.outline == []
    assert outline.warnings[0].code == "login_required"
    opened = await service.open(OpenRequest(contract="agent-search/1", url=QUESTION, slice_id="section_1_login", account=account))
    assert opened.content == ""
    assert opened.warnings[0].code == "login_required"

@pytest.mark.asyncio
async def test_expired_cookie_reauthenticates_with_supplied_credentials():
    service, account, state = make_service(valid=True)
    account.cookie = "session=expired"
    outline = await service.inspect(InspectRequest(contract="agent-search/1", url=QUESTION, query="confirmed fix", account=account))
    assert not outline.warnings
    assert state["posts"] == 1
    assert len([item for item in outline.outline if item.title.startswith("Reply")]) == 14


@pytest.mark.asyncio
async def test_public_page_is_available_without_account():
    async def handler(request: httpx.Request):
        return httpx.Response(200, text="<html><head><title>Public</title></head><body><main><h1>Public notice</h1><p>Visible page content.</p></main></body></html>", headers={"content-type": "text/html"})
    transport = httpx.MockTransport(handler)
    validator = lambda url: url
    service = InspectionService(DocumentService(fetcher=DocumentFetcher(transport=transport, validator=validator), validator=validator))
    outline = await service.inspect(InspectRequest(contract="agent-search/1", url="https://forum.test/public", query="notice"))
    assert outline.outline
    assert not outline.warnings


@pytest.mark.asyncio
async def test_empty_page_is_not_misclassified_as_login():
    async def handler(request: httpx.Request):
        return httpx.Response(200, text="<html><head><title>Empty</title></head><body></body></html>", headers={"content-type": "text/html"})
    transport = httpx.MockTransport(handler)
    validator = lambda url: url
    service = InspectionService(DocumentService(fetcher=DocumentFetcher(transport=transport, validator=validator), validator=validator))
    outline = await service.inspect(InspectRequest(contract="agent-search/1", url="https://forum.test/empty", query="anything"))
    assert outline.outline == []
    assert not outline.warnings


def test_login_required_warning_never_contains_credentials():
    from app.storage.document_cache import account_namespace
    service, account, _state = make_service(valid=False)
    serialized = account_namespace(account)
    assert account.password not in serialized
    assert not account.cookie or account.cookie not in serialized
    assert "good-pass" not in str(service)
