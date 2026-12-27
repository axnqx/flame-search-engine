"""Fetch, authenticate, parse, and cache documents and their slices."""
from __future__ import annotations
import asyncio
import hashlib
from app.exceptions import EngineError
from app.extractors.html import extract_document
from app.security.url_validation import validate_url
from app.services.authentication_service import AuthenticationService, is_login_shell
from app.services.document_fetcher import DocumentFetcher
from app.services.relevance_service import rank_slices
from app.storage.document_cache import BoundedCache, account_namespace
from app.storage.document import Document

class DocumentService:
    def __init__(self, fetcher: DocumentFetcher | None = None, auth: AuthenticationService | None = None, cache: BoundedCache | None = None, validator=validate_url):
        self.fetcher = fetcher or DocumentFetcher()
        self.auth = auth or AuthenticationService()
        self.cache = cache or BoundedCache()
        self.validator = validator
        self._inflight: dict[str, asyncio.Task] = {}

    def _key(self, url: str, account) -> str:
        return hashlib.sha256(f"{url}\0{account_namespace(account)}".encode()).hexdigest()

    async def get(self, url: str, account=None, *, fresh: bool = False) -> Document:
        validated = self.validator(url)
        key = self._key(validated, account)
        if not fresh:
            cached = self.cache.get(key)
            if cached is not None:
                return cached
            existing = self._inflight.get(key)
            if existing is not None:
                return await asyncio.shield(existing)
            task = asyncio.create_task(self._load(validated, account, key))
            self._inflight[key] = task
            try:
                return await asyncio.shield(task)
            finally:
                if self._inflight.get(key) is task:
                    self._inflight.pop(key, None)
        return await self._load(validated, account, key)

    async def _load(self, validated: str, account, key: str) -> Document:
        fetched = await self.fetcher.fetch(validated)
        html = fetched.body.decode("utf-8", errors="replace")
        auth_result = await self.auth.authorize(fetched.url, account, html, self.fetcher, initial_status=fetched.status_code)
        if (fetched.status_code in {401, 403} or is_login_shell(fetched.url, html)) and not auth_result.cookie_header:
            warning = auth_result.warning or {"code": "login_required", "detail": "The source requires an authenticated session."}
            document = extract_document(fetched.url, html, modified_header=fetched.headers.get("last-modified"), status_code=fetched.status_code, content_type=fetched.headers.get("content-type", ""))
            document.slices.clear()
            document.warnings = [warning]
            self.cache.put(key, document)
            return document
        if auth_result.cookie_header:
            fetched = await self.fetcher.fetch(validated, headers={"Cookie": auth_result.cookie_header})
            html = fetched.body.decode("utf-8", errors="replace")
        if is_login_shell(fetched.url, html):
            document = extract_document(fetched.url, html, modified_header=fetched.headers.get("last-modified"), status_code=fetched.status_code, content_type=fetched.headers.get("content-type", ""))
            document.slices.clear()
            document.warnings = [auth_result.warning or {"code": "login_required", "detail": "The page returned an authentication shell instead of the requested content."}]
            self.cache.put(key, document)
            return document
        document = extract_document(fetched.url, html, modified_header=fetched.headers.get("last-modified"), status_code=fetched.status_code, content_type=fetched.headers.get("content-type", ""))
        if auth_result.warning:
            document.warnings.append(auth_result.warning)
        self.cache.put(key, document)
        return document

class InspectionService:
    def __init__(self, documents: DocumentService | None = None):
        self.documents = documents or DocumentService()

    async def inspect(self, request):
        from app.models import InspectResponse, SliceOutline, WarningItem
        document = await self.documents.get(request.url, request.account)
        ranked = rank_slices(request.query, document.slices)
        outline = [SliceOutline(slice_id=item.slice_id, kind=item.kind, title=item.title, tokens=item.tokens) for item in ranked[:200]]
        warnings = [WarningItem(**item) for item in document.warnings]
        return InspectResponse(outline=outline, warnings=warnings)

    async def open(self, request):
        from app.models import OpenResponse, WarningItem
        document = await self.documents.get(request.url, request.account)
        for item in document.slices:
            if item.slice_id == request.slice_id:
                return OpenResponse(slice_id=request.slice_id, kind=item.kind, content=item.content, date=item.date, warnings=[WarningItem(**warning) for warning in document.warnings])
        if any(item.get("code") == "login_required" for item in document.warnings):
            return OpenResponse(slice_id=request.slice_id, kind="section", content="", date=None, warnings=[WarningItem(**warning) for warning in document.warnings])
        raise EngineError("not_found", "The requested slice does not exist for this document.", 404)
