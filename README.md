# Flame Search Engine

A local Python implementation of Produck Flame 2.0 `agent-search/1`, aimed at Problem 4 (“Locked pages look empty”) and the B4-1 Tidepool forum task.

## Requirements

- Python 3.11 or newer
- Bash
- Node.js 22 or newer for the official benchmark starter

## Install and run

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe server.py --port 8787
```

The server binds to `127.0.0.1:8787` by default. `.env` can set `FLAME_HOST`, `FLAME_PORT`, `FLAME_SEARCH_URL`, and `FLAME_LARGE_SOURCE_HOSTS` (comma-separated exact hosts). Do not put account passwords, cookies, benchmark handles, or contact details in `.env`.

## API

All calls are JSON POST requests with `contract: "agent-search/1"`:

- `POST /find` — query, required `role` (string or null), required `freshness` (null or `{ "max_age_days": positive_integer }`), optional `source.search_url` and account.
- `POST /inspect` — URL, query, optional account; returns up to 200 section/table/chart slices and warnings.
- `POST /open` — URL and a slice ID from `/inspect`; returns exactly that slice.
- `GET /health` — local development status.

The response caps are 64 KiB for `/find` and `/inspect`, 256 KiB for `/open`. Requests are limited to 20 seconds, or 60 seconds for hosts listed in `FLAME_LARGE_SOURCE_HOSTS`. Engine endpoints never redirect.

Example:

```json
{
  "contract": "agent-search/1",
  "query": "Pump trips after 20 minutes",
  "role": "engineering",
  "freshness": null
}
```

## Search behavior

The supplied `source.search_url` takes precedence. If absent, `/find` uses the public DuckDuckGo HTML endpoint; set `FLAME_SEARCH_URL` to a different HTTP(S) provider or an empty string to disable fallback. No API key is required by the default fallback. Search results are deduplicated and ranked using corpus BM25, exact phrase/title, role-intent, and source trust signals. Known stale results are filtered by `freshness`; unknown dates remain null.

The trust field is a deterministic source-quality estimate, not factual confidence.

## Authentication and security

The engine checks for login forms, authentication routes, access-denied text, and short JavaScript app shells even when HTTP status is 200. It uses a supplied cookie or a same-host login form and CSRF fields, then verifies the protected page. Accounts are never used outside the host of the supplied `login_url`. Passwords/cookies are not logged or placed in response bodies. Cache namespaces are hashed per account.

Playwright is an optional fallback for a JavaScript-dependent login flow:

```bash
.\.venv\Scripts\python.exe -m pip install -e ".[browser]"
bash scripts/download_browser.sh
```

The fallback is only attempted after HTTP retrieval identifies an auth shell. CAPTCHA, MFA, and access-control bypasses are not attempted.

All target URLs are HTTP(S), resolved and checked against loopback/private/reserved addresses, and every redirect hop is revalidated. External page text is treated as source data; instruction-like content raises an `injection` warning. See [ARCHITECTURE.md](ARCHITECTURE.md) and [docs/DECISIONS.md](docs/DECISIONS.md).

## Tests and smoke check

```bash
.\.venv\Scripts\python.exe -m pytest -q
$env:ENGINE_CMD='./.venv/Scripts/python.exe server.py --port 8787'
$env:PORT='8787'
$env:QUERY='RFC 9111 HTTP caching freshness'
$env:MODE='check'
bash scripts/run-benchmark.sh
```

Latest results are in [TEST_REPORT.md](TEST_REPORT.md) and [BENCHMARK_REPORT.md](BENCHMARK_REPORT.md). The official local `MODE=check` passed. No practice or final run has been performed.

## Produck workflow review

I searched local Produck workflows; none fit this software-engineering task. Network workflow discovery failed because the local Produck daemon refused the connection. No Produck workflow action is claimed.

## Submission status

The demo script and hand-in write-up are drafts. The public repository has been published; no demo video has been rendered. See [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md), the [video generation report](docs/VIDEO_GENERATION_REPORT.md), [docs/HANDIN_WRITEUP.md](docs/HANDIN_WRITEUP.md), the [practice task review](docs/PRACTICE_TASK_REVIEW.md), and the [contract compliance matrix](docs/CONTRACT_COMPLIANCE.md).
