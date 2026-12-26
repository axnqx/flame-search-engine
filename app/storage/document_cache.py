"""Bounded TTL cache with account-isolated document keys."""
from __future__ import annotations
import hashlib
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Generic, TypeVar
T = TypeVar("T")

@dataclass
class Entry(Generic[T]):
    value: T
    expires_at: float

class BoundedCache(Generic[T]):
    def __init__(self, max_entries: int = 128, ttl_seconds: int = 300):
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._data: OrderedDict[str, Entry[T]] = OrderedDict()

    def get(self, key: str) -> T | None:
        item = self._data.get(key)
        if item is None:
            return None
        if item.expires_at <= time.monotonic():
            self._data.pop(key, None)
            return None
        self._data.move_to_end(key)
        return item.value

    def put(self, key: str, value: T) -> None:
        self._data[key] = Entry(value, time.monotonic() + self.ttl_seconds)
        self._data.move_to_end(key)
        while len(self._data) > self.max_entries:
            self._data.popitem(last=False)

    def clear(self) -> None:
        self._data.clear()


def account_namespace(account) -> str:
    if account is None:
        return "public"
    material = "\0".join((account.username, account.login_url, account.cookie, account.password))
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
