"""Small document structures shared by extraction, inspection, and open."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date

@dataclass
class ContentSlice:
    slice_id: str
    kind: str
    title: str
    content: str
    tokens: int
    date: date | None = None

@dataclass
class Document:
    url: str
    title: str
    text: str
    published: date | None
    modified: date | None
    slices: list[ContentSlice] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    status_code: int = 200
    content_type: str = "text/html"
