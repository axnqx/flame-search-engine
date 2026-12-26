"""Deterministic text normalization and approximate token counts."""
from __future__ import annotations
import re
import unicodedata

TOKEN_RE = re.compile(r"[\w]+(?:['’-][\w]+)*", re.UNICODE)
STOP_WORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "in", "is", "it", "of", "on", "or", "the", "to", "was", "what", "when", "where", "which", "with"}

def normalize_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())

def terms(value: str, *, keep_stop_words: bool = False) -> list[str]:
    found = TOKEN_RE.findall(normalize_text(value))
    return found if keep_stop_words else [item for item in found if item not in STOP_WORDS]

def approximate_tokens(value: str) -> int:
    return len(TOKEN_RE.findall(value))

def safe_excerpt(value: str, limit: int = 300) -> str:
    compact = " ".join(value.split())
    return compact[:limit]
