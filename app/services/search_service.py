"""Search through a supplied benchmark source or a configurable public provider."""
from __future__ import annotations
import asyncio
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
import json
import os
from urllib.parse import parse_qs, parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit
from app.config import MAX_RESULTS
from app.exceptions import EngineError
from app.models import FindRequest, FindResponse, SearchResult
from app.security.url_validation import validate_url
from app.services.relevance_service import rank_documents
from app.services.authentication_service import AuthenticationService
from app.services.authentication_service import is_login_shell
from app.extractors.html import extract_document
from app.utils.html_parsing import parse_html


def _with_query(url: str, query: str) -> str:
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    if not any(key.casefold() in {"q", "query", "search"} for key, _ in pairs):
        pairs.append(("q", query))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(pairs), ""))


def _date(value) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
        except ValueError:
            try:
                return parsedate_to_datetime(str(value)).date()
            except (TypeError, ValueError, OverflowError):
                return None


def _trust(url: str) -> float:
    host = (urlsplit(url).hostname or "").casefold()
    if host.endswith((".gov", ".gov.uk", ".edu", ".ac.uk")):
        return 0.9
    return 0.75 if urlsplit(url).scheme == "https" else 0.55


class SearchService:
    def __init__(self, fetcher=None, validator=validate_url, default_search_url: str | None = None, auth=None):
        if fetcher is None:
            from app.services.document_fetcher import DocumentFetcher
            fetcher = DocumentFetcher()
        self.fetcher = fetcher
        self.validator = validator
        self.default_search_url = default_search_url if default_search_url is not None else os.getenv("FLAME_SEARCH_URL", "https://html.duckduckgo.com/html/")
        self.auth = auth or AuthenticationService(validator=validator)

    @staticmethod
    def _json_rows(body) -> list[dict]:
        if isinstance(body, list):
            values = body
        elif isinstance(body, dict):
            values = []
            for key in ("results", "items", "hits", "data"):
                candidate = body.get(key)
                if isinstance(candidate, list):
                    values = candidate
                    break
        else:
            values = []
        rows: list[dict] = []
        for item in values:
            row = item.get("_source", item) if isinstance(item, dict) else {}
            if not isinstance(row, dict):
                continue
            url = row.get("url") or row.get("link") or row.get("href")
            if not url:
                continue
            title = row.get("title") or row.get("name") or row.get("headline") or url
            snippet = row.get("snippet") or row.get("description") or row.get("summary") or row.get("text") or row.get("content") or row.get("body") or ""
            published = row.get("date") or row.get("published") or row.get("published_at") or row.get("publishedAt") or row.get("datePublished")
            rows.append({"url": url, "title": title, "date": published, "snippet": snippet})
        return rows

    async def _enrich_candidate(self, candidate: dict, cookie_header: str | None) -> dict:
        """Fetch a result page so ranking and freshness use page evidence, not only snippets."""
        try:
            url = self.validator(str(candidate["url"]).strip())
            headers = {"Cookie": cookie_header} if cookie_header else None
            page = await self.fetcher.fetch(url, headers=headers)
            html = page.body.decode("utf-8", errors="replace")
            if is_login_shell(page.url, html):
                return candidate
            document = extract_document(
                page.url,
                html,
                modified_header=page.headers.get("last-modified"),
                status_code=page.status_code,
                content_type=page.headers.get("content-type", ""),
            )
            if not candidate.get("date"):
                candidate["date"] = document.published or document.modified or page.headers.get("last-modified")
            candidate["text"] = " ".join(item for item in (document.title, document.text) if item)
        except (EngineError, KeyError, TypeError, ValueError):
            pass
        return candidate

    async def _bounded_enrich(self, candidate: dict, cookie_header: str | None) -> dict:
        try:
            return await asyncio.wait_for(self._enrich_candidate(candidate, cookie_header), timeout=4.0)
        except (asyncio.TimeoutError, EngineError, KeyError, TypeError, ValueError):
            return candidate

    async def find(self, request: FindRequest) -> FindResponse:
        search_base = request.source.search_url if request.source else self.default_search_url
        if not search_base:
            return FindResponse(results=[])
        search_url = self.validator(_with_query(search_base, request.query))
        page = await self.fetcher.fetch(search_url)
        initial_html = page.body.decode("utf-8", errors="replace")
        auth_result = await self.auth.authorize(page.url, request.account, initial_html, self.fetcher, initial_status=page.status_code)
        if auth_result.warning:
            return FindResponse(results=[])
        if auth_result.cookie_header:
            page = await self.fetcher.fetch(search_url, headers={"Cookie": auth_result.cookie_header})
        candidates: list[dict] = []
        content_type = page.headers.get("content-type", "")
        if "json" in content_type:
            try:
                body = json.loads(page.body)
                candidates.extend(self._json_rows(body))
            except (ValueError, TypeError):
                candidates = []
        else:
            soup = parse_html(page.body)
            anchors = soup.select("a.result__a[href]") or soup.find_all("a", href=True)
            for anchor in anchors:
                title = " ".join(anchor.stripped_strings)
                href = urljoin(page.url, str(anchor["href"]))
                parsed_href = urlsplit(href)
                query_fields = parse_qs(parsed_href.query)
                if parsed_href.path == "/l/" and query_fields.get("uddg"):
                    href = unquote(query_fields["uddg"][0])
                if not title or title.casefold() in {"read more", "more", "click here"}:
                    continue
                parent = anchor.find_parent(["li", "article", "div"])
                snippet_node = parent.select_one(".result__snippet") if parent else None
                snippet = " ".join(snippet_node.stripped_strings) if snippet_node else title
                if parent and not snippet_node and parent.name != "body":
                    snippet = " ".join(parent.stripped_strings)
                time_node = anchor.find("time") or (parent.find("time") if parent else None)
                raw_date = time_node.get("datetime") if time_node else (parent.get("data-date") if parent else None)
                candidates.append({"url": href, "title": title, "date": raw_date, "snippet": snippet})

        if candidates:
            enriched = await asyncio.gather(
                *(self._bounded_enrich(candidate, auth_result.cookie_header) for candidate in candidates[:10]),
                return_exceptions=True,
            )
            candidates[:10] = [item if isinstance(item, dict) else candidate for item, candidate in zip(enriched, candidates[:10])]

        eligible: list[tuple[dict, SearchResult]] = []
        found: set[str] = set()
        cutoff = date.today() - timedelta(days=request.freshness.max_age_days) if request.freshness else None
        for candidate in candidates:
            url = str(candidate["url"]).strip()
            try:
                self.validator(url)
            except EngineError:
                continue
            parts = urlsplit(url)
            normalized = urlunsplit((parts.scheme.casefold(), (parts.netloc or "").casefold(), parts.path or "/", parts.query, ""))
            if normalized in found:
                continue
            published = _date(candidate.get("date"))
            if cutoff and published and published < cutoff:
                continue
            title = " ".join(str(candidate.get("title", "")).split())[:300] or url
            snippet = " ".join(str(candidate.get("snippet", "")).split())
            page_text = " ".join(str(candidate.get("text", "")).split())
            trust = _trust(url)
            role_text = f" for the {request.role} role" if request.role else ""
            result = SearchResult(url=url, title=title, date=published, trust=trust, why=f"Title and page evidence match the query{role_text}."[:300])
            found.add(normalized)
            eligible.append(({"title": title, "text": " ".join(item for item in (snippet, page_text) if item), "trust": trust}, result))
        scores = rank_documents(request.query, [item[0] for item in eligible], request.role)
        ranked = sorted((pair for pair in zip(scores, (item[1] for item in eligible)) if pair[0] > 0), key=lambda item: (-item[0], item[1].url))
        return FindResponse(results=[item for _, item in ranked[:MAX_RESULTS]])
