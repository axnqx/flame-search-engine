"""Resilient HTML parsing for untrusted source documents."""
from __future__ import annotations

from bs4 import BeautifulSoup


def parse_html(markup: str | bytes) -> BeautifulSoup:
    """Prefer lxml, but recover from malformed markup it cannot construct."""
    try:
        return BeautifulSoup(markup, "lxml")
    except (ValueError, TypeError):
        return BeautifulSoup(markup, "html.parser")
