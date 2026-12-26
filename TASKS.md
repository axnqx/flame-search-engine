# Task Checklist

## Phase 0 — contract and project setup
- [x] Inspect working directory (empty).
- [x] Read official benchmark guide and official `run-benchmark.sh`.
- [x] Verify all three schemas, warnings/errors, byte limits, timeouts, no-redirect rule, and starter behavior.
- [x] Review all 55 official practice prompts and classify capabilities in docs/PRACTICE_TASK_REVIEW.md.
- [x] Search local Produck workflows; no matching workflow.
- [x] Attempt Produck network workflow search; local Produck daemon refused the connection.
- [x] Initialize Python project, pinned dependencies, and project documentation.

## Milestone 1 — API foundation
- [x] Pydantic request/response models and strict validation.
- [x] POST /find, POST /inspect, POST /open.
- [x] Structured errors/warnings and contract mismatch handling.
- [x] Response byte caps, 20-second timeout, configured 60-second host timeout, and no redirects.
- [x] Local health route and server command.
- [x] API boundary, cap, timeout, and model tests.

## Milestone 2 — search
- [x] Use `source.search_url` when supplied.
- [x] Configurable public HTML provider fallback; empty results when disabled/unavailable.
- [x] URL normalization, deduplication, corpus BM25, phrase/title/role/trust scoring.
- [x] Known-date freshness filter and null for unknown dates.
- [x] Result ordering and ten-result cap tests.

## Milestones 3–9
- [x] Bounded asynchronous HTML retrieval and redirect validation.
- [x] Section, table, and chart slices; query-aware inspection and stable IDs.
- [x] Login shell detection, supplied cookie, form/CSRF HTTP login, same-host credential checks.
- [x] Optional Playwright JS-login fallback; package/browser not installed or runtime-tested here.
- [x] Exact slice opening, response warnings, and prompt-injection marking.
- [x] TTL and entry-bounded, account-isolated document cache.
- [x] Synthetic CSRF forum with 14 replies, expired-cookie refresh, invalid credentials, public/empty page, and fix evidence.
- [x] SSRF/IP, redirect, response size, timeout, freshness, role, and credential-scope regression tests.
- [ ] DNS pinning against rebinding and persistent connection reuse/request deduplication remain hardening work.

## Milestone 10 — tests
- [x] Run pytest after implementation and repair.
- [x] Final run after runtime configuration update: 36 passed, 1 dependency deprecation warning.

## Milestone 11 — benchmark smoke check
- [x] Saved and inspected the official starter script.
- [x] Final `MODE=check` passes with query `RFC 9111 HTTP caching freshness`.
- [x] Confirmed the script starts and stops the server on 127.0.0.1:8787.

## Milestones 12–15
- [x] Classify official practice tasks and identify capability gaps.
- [ ] Practice benchmark: not run. New-run NAME, TEAM_NAME, and EMAIL are not supplied, and remaining shared budget is unknown. Do not invent leaderboard identity or consume an uncertain practice slot.
- [ ] Analyze actual practice task results after an approved/configured run.
- [ ] Final benchmark: command prepared, not executed; explicit approval required.
- [x] Draft local demo script and write-up; public repository/video are not published.
