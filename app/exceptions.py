"""Typed application errors translated at the HTTP boundary."""
from dataclasses import dataclass
from typing import Literal

ErrorCode = Literal["unsupported", "blocked", "not_found", "internal"]

@dataclass
class EngineError(Exception):
    code: ErrorCode
    message: str
    status_code: int = 400

    def __str__(self) -> str:
        return self.message
