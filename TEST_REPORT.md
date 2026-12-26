# Actual test results

## Complete local suite
- Command: `& '.\\.venv\\Scripts\\python.exe' -m pytest -q`.
- Runtime: Python 3.14.11.
- Latest result: **36 passed, 0 failed**, in 1.02 seconds.
- One dependency warning remains: Starlette deprecates its current `TestClient` integration with `httpx` and recommends `httpx2`.
- Coverage includes API contract and limits, URL safety and redirects, login detection and CSRF authentication, account isolation, HTML/table/chart extraction, relevance and freshness, cache behavior, and a synthetic protected forum with fourteen replies and solution evidence.

The suite was rerun after the final runtime configuration change; its result is recorded above.
