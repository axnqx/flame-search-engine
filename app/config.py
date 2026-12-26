"""Central limits and runtime defaults for the benchmark contract."""
from dataclasses import dataclass
import os
from urllib.parse import urlsplit

from dotenv import load_dotenv

load_dotenv()

CONTRACT = "agent-search/1"
FIND_LIMIT_BYTES = 64 * 1024
INSPECT_LIMIT_BYTES = 64 * 1024
OPEN_LIMIT_BYTES = 256 * 1024
NORMAL_TIMEOUT_SECONDS = 20
LARGE_SOURCE_TIMEOUT_SECONDS = 60
MAX_RESULTS = 10
MAX_SLICES = 200
MAX_WARNING_DETAIL = 300
MAX_WHY = 300

@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("FLAME_HOST", "127.0.0.1")
    port: int = int(os.getenv("FLAME_PORT", "8787"))
    request_timeout: float = NORMAL_TIMEOUT_SECONDS
    max_document_bytes: int = 8 * 1024 * 1024
    max_redirects: int = 3
    cache_ttl_seconds: int = 300
    cache_max_entries: int = 128

settings = Settings()

def timeout_for_url(url: str | None) -> int:
    """Use the designated extended timeout only for explicitly configured hosts."""
    if not url:
        return NORMAL_TIMEOUT_SECONDS
    host = (urlsplit(url).hostname or "").casefold().rstrip(".")
    large_hosts = {item.strip().casefold().rstrip(".") for item in os.getenv("FLAME_LARGE_SOURCE_HOSTS", "").split(",") if item.strip()}
    return LARGE_SOURCE_TIMEOUT_SECONDS if host in large_hosts else NORMAL_TIMEOUT_SECONDS
