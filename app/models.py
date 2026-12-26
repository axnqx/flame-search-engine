"""Strict agent-search/1 request and response models."""
from __future__ import annotations
from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator, model_validator
from app.config import CONTRACT, MAX_RESULTS, MAX_SLICES

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Account(StrictModel):
    username: StrictStr
    password: StrictStr
    login_url: StrictStr
    cookie: StrictStr

class Source(StrictModel):
    search_url: StrictStr

class Freshness(StrictModel):
    max_age_days: StrictInt = Field(gt=0)

class FindRequest(StrictModel):
    contract: StrictStr
    query: StrictStr = Field(min_length=1)
    role: StrictStr | None
    freshness: Freshness | None
    source: Source | None = None
    account: Account | None = None

    @field_validator("contract")
    @classmethod
    def supported_contract(cls, value: str) -> str:
        if value != CONTRACT:
            raise ValueError("unsupported contract")
        return value

class InspectRequest(StrictModel):
    contract: StrictStr
    url: StrictStr = Field(min_length=1)
    query: StrictStr = Field(min_length=1)
    account: Account | None = None

    @field_validator("contract")
    @classmethod
    def supported_contract(cls, value: str) -> str:
        if value != CONTRACT:
            raise ValueError("unsupported contract")
        return value

class OpenRequest(StrictModel):
    contract: StrictStr
    url: StrictStr = Field(min_length=1)
    slice_id: StrictStr = Field(min_length=1, max_length=200)
    account: Account | None = None

    @field_validator("contract")
    @classmethod
    def supported_contract(cls, value: str) -> str:
        if value != CONTRACT:
            raise ValueError("unsupported contract")
        return value

class SearchResult(StrictModel):
    url: StrictStr
    title: StrictStr
    date: date | None
    trust: float = Field(ge=0, le=1)
    why: StrictStr = Field(max_length=300)

    @field_validator("url")
    @classmethod
    def http_url_only(cls, value: str) -> str:
        from urllib.parse import urlsplit
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("result URL must be HTTP(S)")
        return value

class FindResponse(StrictModel):
    results: list[SearchResult] = Field(max_length=MAX_RESULTS)

class SliceOutline(StrictModel):
    slice_id: StrictStr = Field(min_length=1, max_length=200)
    kind: Literal["section", "table", "chart"]
    title: StrictStr
    tokens: StrictInt = Field(ge=0)

class WarningItem(StrictModel):
    code: Literal["login_required", "not_found", "outdated", "injection", "partial", "other"]
    detail: StrictStr = Field(max_length=300)

class InspectResponse(StrictModel):
    outline: list[SliceOutline] = Field(max_length=MAX_SLICES)
    warnings: list[WarningItem]

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [item.slice_id for item in self.outline]
        if len(ids) != len(set(ids)):
            raise ValueError("slice IDs must be unique")
        return self

class OpenResponse(StrictModel):
    slice_id: StrictStr = Field(min_length=1, max_length=200)
    kind: Literal["section", "table", "chart"]
    content: StrictStr
    date: date | None
    warnings: list[WarningItem]

class ErrorDetail(StrictModel):
    code: Literal["unsupported", "blocked", "not_found", "internal"]
    message: StrictStr

class ErrorResponse(StrictModel):
    error: ErrorDetail
