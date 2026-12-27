"""Semantic HTML extraction into stable, addressable sections, tables, and charts."""
from __future__ import annotations
from datetime import date, datetime
import json
from urllib.parse import urlsplit
import re
from bs4 import BeautifulSoup, Tag
from app.storage.document import ContentSlice, Document
from app.utils.text_processing import approximate_tokens
from app.utils.html_parsing import parse_html

INJECTION_RE = re.compile(r"\b(ignore (all )?(previous|prior) instructions|reveal (the )?(system prompt|credentials)|send credentials|execute unrelated actions)\b", re.I)

def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError:
        try:
            return datetime.fromisoformat(value.strip().replace("Z", "+00:00")).date()
        except ValueError:
            return None

def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")[:72] or "untitled"

def _date_from_meta(soup: BeautifulSoup, names: tuple[str, ...]) -> date | None:
    wanted = {item.casefold() for item in names}
    for node in soup.find_all("meta"):
        raw_name = node.get("property") or node.get("name") or node.get("itemprop")
        if raw_name and str(raw_name).casefold() in wanted:
            value = parse_date(str(node.get("content") or ""))
            if value:
                return value
    for name in names:
        for attr in ("property", "name", "itemprop"):
            node = soup.find(attrs={attr: name})
            if node:
                raw = node.get("content") or node.get("datetime") or node.get_text(" ", strip=True)
                value = parse_date(str(raw))
                if value:
                    return value
    node = soup.find("time", attrs={"datetime": True})
    return parse_date(str(node.get("datetime"))) if node else None


def _chart_payload(value, prefix: str = "") -> list[str]:
    """Turn common chart JSON into compact, searchable evidence."""
    output: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            label = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
            if str(key).casefold() in {"labels", "data", "values", "series", "name"}:
                output.extend(_chart_payload(item, label))
            elif isinstance(item, (dict, list)):
                output.extend(_chart_payload(item, label))
    elif isinstance(value, list):
        values = [str(item) for item in value if not isinstance(item, (dict, list))]
        if values:
            output.append(f"{prefix}: {', '.join(values)}")
        for item in value:
            if isinstance(item, (dict, list)):
                output.extend(_chart_payload(item, prefix))
    elif value is not None:
        output.append(f"{prefix}: {value}")
    return output


def _chart_script_data(soup: BeautifulSoup) -> list[str]:
    descriptions: list[str] = []
    for script in soup.find_all("script"):
        raw = script.string or script.get_text(" ", strip=True)
        if not raw or not re.search(r"chart|graph|plot|series|dataset|labels", raw, re.I):
            continue
        parsed = None
        if str(script.get("type", "")).casefold() in {"application/json", "application/ld+json"}:
            try:
                parsed = json.loads(raw)
            except (TypeError, ValueError):
                pass
        if parsed is not None:
            compact = _chart_payload(parsed)
            if compact:
                descriptions.append("Chart data | " + " | ".join(compact[:40]))
                continue
        labels = re.findall(r"labels\s*:\s*\[([^\]]+)\]", raw, re.I)
        values = re.findall(r"(?:data|values)\s*:\s*\[([^\]]+)\]", raw, re.I)
        pieces = []
        for label_group in labels[:3]:
            pieces.append("labels: " + ", ".join(re.findall(r"['\"]([^'\"]+)['\"]", label_group)))
        for value_group in values[:3]:
            numbers = re.findall(r"-?\d+(?:\.\d+)?", value_group)
            if numbers:
                pieces.append("values: " + ", ".join(numbers))
        if pieces:
            descriptions.append("Chart data | " + " | ".join(pieces))
    return descriptions

def _table_content(table: Tag) -> tuple[str, str]:
    caption = table.find("caption")
    title = caption.get_text(" ", strip=True) if caption else "Table"
    rows: list[list[str]] = []
    spanning: dict[int, tuple[str, int]] = {}
    for row in table.find_all("tr"):
        if row.find_parent("table") is not table:
            continue
        values: dict[int, str] = {}
        next_spanning: dict[int, tuple[str, int]] = {}
        for column, (value, remaining) in spanning.items():
            values[column] = value
            if remaining > 1:
                next_spanning[column] = (value, remaining - 1)
        spanning = next_spanning
        for cell in row.find_all(["th", "td"], recursive=False):
            value = " ".join(cell.stripped_strings)
            try:
                colspan = max(1, min(int(cell.get("colspan", 1)), 256))
            except (TypeError, ValueError):
                colspan = 1
            try:
                rowspan = max(1, min(int(cell.get("rowspan", 1)), 10000))
            except (TypeError, ValueError):
                rowspan = 1
            column = 0
            while any(column + offset in values for offset in range(colspan)):
                column += 1
            for offset in range(colspan):
                target = column + offset
                values[target] = value
                if rowspan > 1:
                    spanning[target] = (value, rowspan - 1)
        if values:
            width = max(values) + 1
            rows.append([values.get(column, "") for column in range(width)])
    if not rows:
        return title, ""
    width = max(map(len, rows))
    rows = [row + [""] * (width - len(row)) for row in rows]
    out = ["| " + " | ".join(rows[0]) + " |", "| " + " | ".join(["---"] * width) + " |"]
    out.extend("| " + " | ".join(row) + " |" for row in rows[1:])
    foot = [" ".join(node.stripped_strings) for node in table.find_all("tfoot")]
    return title, "\n".join(out + foot)

def extract_document(url: str, html: str, *, modified_header: str | None = None, status_code: int = 200, content_type: str = "text/html") -> Document:
    soup = parse_html(html)
    page_title = (soup.title.get_text(" ", strip=True) if soup.title else "") or urlsplit(url).path.rsplit("/", 1)[-1] or "Untitled page"
    published = _date_from_meta(soup, ("article:published_time", "datePublished", "pubdate", "publish_date", "date"))
    modified = _date_from_meta(soup, ("article:modified_time", "dateModified", "last-modified")) or parse_date(modified_header)
    chart_script_data = _chart_script_data(soup)
    # Benchmark sources are often valid HTML without a reliable main/article
    # boundary. Start from the body so evidence outside a partial main wrapper
    # is not silently discarded; navigation and other chrome are removed below.
    root = soup.body or soup
    for node in list(root.find_all(["script", "style", "noscript", "nav", "footer", "form", "iframe"])):
        node.decompose()
    for node in list(root.find_all(attrs={"hidden": True})) + list(root.find_all(attrs={"aria-hidden": "true"})):
        node.decompose()
    slices: list[ContentSlice] = []
    section_title = page_title
    parts: list[str] = []
    section_no = 0
    def emit() -> None:
        nonlocal parts, section_no
        content = "\n\n".join(part for part in parts if part).strip()
        if content:
            section_no += 1
            slices.append(ContentSlice(f"section_{section_no}_{slug(section_title)}", "section", section_title[:200], content, approximate_tokens(content), published))
        parts = []
    block_tags = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "pre"]
    for node in root.find_all(block_tags):
        if node.find_parent("table"):
            continue
        value = " ".join(node.stripped_strings)
        if not value:
            continue
        if node.name.startswith("h"):
            emit()
            section_title = value
        elif node.name == "li":
            parts.append(f"- {value}")
        else:
            parts.append(value)
    for node in root.find_all(["div", "section", "article"]):
        if node.find(block_tags + ["table", "div", "section", "article"]):
            continue
        value = " ".join(node.stripped_strings)
        if value:
            parts.append(value)
    emit()
    if not slices:
        value = root.get_text("\n", strip=True)
        if value:
            slices.append(ContentSlice("section_1_content", "section", page_title[:200], value, approximate_tokens(value), published))
    table_no = 0
    for table in root.find_all("table"):
        title, content = _table_content(table)
        if content:
            table_no += 1
            slices.append(ContentSlice(f"table_{table_no}_{slug(title)}", "table", title[:200], content, approximate_tokens(content), published))
    chart_no = 0
    chart_partial = False
    for node in root.find_all(["figure", "canvas", "svg"]):
        if node.name in {"canvas", "svg"} and node.find_parent("figure"):
            continue
        attrs = " ".join(str(node.get(key, "")) for key in ("aria-label", "aria-description", "title", "class", "role"))
        attrs += " " + " ".join(str(value) for key, value in node.attrs.items() if str(key).startswith("data-"))
        caption = node.find("figcaption") if node.name == "figure" else None
        svg_title = node.find("title") if node.name == "svg" else None
        caption_text = " ".join(caption.stripped_strings) if caption else ""
        title_text = " ".join(svg_title.stripped_strings) if svg_title else ""
        visible_data = " ".join(node.stripped_strings)
        is_chart = node.name in {"canvas", "svg"} or bool(re.search(r"chart|graph|plot", attrs + " " + caption_text, re.I))
        if not is_chart:
            continue
        chart_no += 1
        script_data = chart_script_data[chart_no - 1] if chart_no <= len(chart_script_data) else ""
        desc = " | ".join(item for item in (caption_text, title_text, attrs, visible_data, script_data) if item) or "Chart data is not available in page text."
        if not re.search(r"\d", desc) and not re.search(r"axis|legend|series|\d", attrs + " " + caption_text + " " + title_text, re.I):
            chart_partial = True
        slices.append(ContentSlice(f"chart_{chart_no}_{slug(caption_text or title_text or attrs)}", "chart", (caption_text or title_text or "Chart")[:200], desc, approximate_tokens(desc), published))
    if not chart_no and chart_script_data:
        for chart_no, desc in enumerate(chart_script_data, start=1):
            slices.append(ContentSlice(f"chart_{chart_no}_data", "chart", "Chart data", desc, approximate_tokens(desc), published))
    text = "\n\n".join([page_title] + [item.content for item in slices])
    warnings: list[dict] = []
    if chart_partial:
        warnings.append({"code": "partial", "detail": "A chart was identified, but its underlying values could not be recovered from the page."})
    if INJECTION_RE.search(text):
        warnings.append({"code": "injection", "detail": "Page text contains instruction-like content; it is treated only as source data."})
    return Document(url, page_title[:300], text, published, modified, slices[:200], warnings, status_code, content_type)
