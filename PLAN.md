# Flame Search Engine — Execution Plan

## Goal
Build a local Python 3.11+ FastAPI engine for Produck Flame 2.0 Problem 4, with B4-1 as the primary benchmark target. Implement `agent-search/1`, authenticated document retrieval, structured extraction, security controls, tests, and submission materials.

## Verified official contract
Source: https://hack.produck.dev/flame/benchmark (read 2026-12-26) and the linked `run-benchmark.sh` starter.

| Endpoint | Request | Success response | Limits |
|---|---|---|---|
| POST /find | contract, string query, string-or-null role, null or `{max_age_days: positive integer}` freshness, optional `{search_url}` source, optional account | `results`; max 10, ordered best first; URL HTTP(S); title string; date YYYY-MM-DD/null; trust 0..1; why <=300 chars | 64 KiB, 20 seconds (60 seconds designated large source) |
| POST /inspect | contract, string url, string query, optional account | `outline`, `warnings`; max 200 slices; unique 1–200 char slice ID; kind section/table/chart; string title; nonnegative integer tokens | 64 KiB, 20 seconds (60 seconds designated large source) |
| POST /open | contract, string url, string slice_id, optional account | echoes slice_id; kind section/table/chart; string content; date YYYY-MM-DD/null; warnings array | 256 KiB, 20 seconds (60 seconds designated large source) |
| Errors | Any endpoint | `{error:{code,message}}`; codes unsupported, blocked, not_found, internal | No redirects |
| Warnings | Inspect/open | `{code,detail}`; codes login_required, not_found, outdated, injection, partial, other; detail <=300 chars | Always an array |
| Account | Optional on any request | Four string fields: username, password, login_url, cookie | Only use for the supplied benchmark test site; never log |

Starter behavior: Bash + Node.js 22+, default `MODE=check`; starts foreground `ENGINE_CMD` (default `python3 server.py --port $PORT`), waits up to 30 seconds on 127.0.0.1, checks POST /find then /inspect then /open with a 20-second timeout and the above byte caps. Practice/final modes create/resume a benchmark run and poll grading. No practice/final run will be started without explicit approval.

## Milestones
1. API contract and local server.
2. Search adapter and deterministic relevance.
3. Safe asynchronous document retrieval.
4. HTML extraction and structured slices.
5. Authentication detection and benchmark-scoped sessions.
6. Open, warnings, and security hardening.
7. Cache and performance limits.
8. Synthetic protected forum and regression/security tests.
9. Official starter smoke check.
10. Practice benchmark only with sufficient budget; analyze actual results.
11. Final readiness, hand-in materials, and approval before final run/publication.

## Execution notes
- Keep all credentials and benchmark handles out of source, logs, and committed files.
- Public search is optional and must not fabricate results. The supplied `source.search_url` takes precedence.
- No paid service or external search key is assumed.
- Official guide lists 55 practice prompts; B4-1 asks for the working fix to “Pump trips after 20 minutes” on Tidepool forum.
- Current blocker: Produck personal workflow search returned no match; network workflow search failed because the local Produck daemon refused the connection. Continue with independent engineering and document this honestly.
