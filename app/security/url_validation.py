"""URL validation and SSRF defenses for remote document and search URLs."""
from __future__ import annotations
import ipaddress
import socket
from urllib.parse import urlsplit
from app.exceptions import EngineError


def validate_url(url: str, *, allow_loopback: bool = False) -> str:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise EngineError("blocked", "Only credential-free HTTP(S) URLs are supported.", 400)
    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
        if not allow_loopback:
            raise EngineError("blocked", "Local destinations are not allowed.", 403)
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        try:
            records = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        except OSError as exc:
            raise EngineError("not_found", "The destination host could not be resolved.", 502) from exc
        addresses = {ipaddress.ip_address(record[4][0].split("%", 1)[0]) for record in records}
        if not addresses:
            raise EngineError("blocked", "The destination did not resolve to a public address.", 403)
        for address in addresses:
            if not address.is_global and not (allow_loopback and address.is_loopback):
                raise EngineError("blocked", "Private or reserved network destinations are not allowed.", 403)
    else:
        if not literal.is_global and not (allow_loopback and literal.is_loopback):
            raise EngineError("blocked", "Private or reserved network destinations are not allowed.", 403)
    return url


def same_host(left: str, right: str) -> bool:
    return (urlsplit(left).hostname or "").lower() == (urlsplit(right).hostname or "").lower()
