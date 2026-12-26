"""Asynchronous bounded retrieval with explicit, revalidated redirects."""
from __future__ import annotations
from dataclasses import dataclass
from urllib.parse import urljoin
import httpx
from app.config import settings, timeout_for_url
from app.exceptions import EngineError
from app.security.url_validation import validate_url

@dataclass
class FetchedPage:
    url: str
    body: bytes
    status_code: int
    headers: dict[str, str]

class DocumentFetcher:
    def __init__(self, timeout: float | None = None, max_bytes: int | None = None, max_redirects: int | None = None, transport=None, validator=validate_url):
        self.timeout = timeout if timeout is not None else settings.request_timeout
        self._custom_timeout = timeout is not None
        self.max_bytes = max_bytes or settings.max_document_bytes
        self.max_redirects = settings.max_redirects if max_redirects is None else max_redirects
        self.transport = transport
        self.validator = validator

    def timeout_for(self, url: str) -> float:
        return self.timeout if self._custom_timeout else timeout_for_url(url)

    async def fetch(self, url: str, *, headers: dict[str, str] | None = None) -> FetchedPage:
        current = self.validator(url)
        timeout_value = self.timeout_for(current)
        timeout = httpx.Timeout(timeout_value, connect=min(10.0, timeout_value))
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, headers={"User-Agent": "FlameSearchEngine/0.1"}, transport=self.transport) as client:
            for hop in range(self.max_redirects + 1):
                try:
                    async with client.stream("GET", current, headers=headers) as response:
                        if response.is_redirect:
                            if hop >= self.max_redirects:
                                raise EngineError("blocked", "The source exceeded the redirect limit.", 502)
                            location = response.headers.get("location")
                            if not location:
                                raise EngineError("internal", "The source returned an invalid redirect.", 502)
                            current = self.validator(urljoin(current, location))
                            continue
                        if response.status_code == 404:
                            raise EngineError("not_found", "The requested page was not found.", 404)
                        if response.status_code >= 500:
                            raise EngineError("not_found", "The source is temporarily unavailable.", 502)
                        chunks: list[bytes] = []
                        size = 0
                        async for chunk in response.aiter_bytes():
                            size += len(chunk)
                            if size > self.max_bytes:
                                raise EngineError("blocked", "The source response exceeded the size limit.", 413)
                            chunks.append(chunk)
                        return FetchedPage(str(response.url), b"".join(chunks), response.status_code, dict(response.headers))
                except httpx.TimeoutException as exc:
                    raise EngineError("not_found", "The source request timed out.", 504) from exc
                except httpx.HTTPError as exc:
                    raise EngineError("not_found", "The source could not be retrieved.", 502) from exc
        raise EngineError("internal", "The source redirect chain could not be resolved.", 502)
