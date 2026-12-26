import os
from app.config import timeout_for_url


def test_extended_timeout_requires_explicit_host_configuration(monkeypatch):
    monkeypatch.setenv("FLAME_LARGE_SOURCE_HOSTS", "large.example.org,archive.example.net")
    assert timeout_for_url("https://large.example.org/report") == 60
    assert timeout_for_url("https://other.example.org/report") == 20
