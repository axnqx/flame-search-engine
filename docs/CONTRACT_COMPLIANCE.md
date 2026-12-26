# `agent-search/1` contract compliance

Source: [Produck Flame benchmark guide](https://hack.produck.dev/flame/benchmark), reviewed 2026-12-26.

| Requirement | Implementation | Status / evidence |
|---|---|---|
| `POST /find` and result fields | Pydantic request/response models and search service | Implemented; API contract tests and official smoke check |
| Maximum 10 results; HTTP(S) URLs; ISO date or null; trust 0–1; `why` ≤300 chars | Response model validators and search cap | Implemented; contract/search tests |
| `POST /inspect`; outline kinds section/table/chart; unique bounded IDs; nonnegative tokens; warnings array | Inspection service and response validators | Implemented; extraction and API tests |
| `POST /open` returns requested slice, kind, content, date, warnings | Slice store and open service | Implemented; integration tests |
| Supported error and warning codes | Central exception and warning models | Implemented; auth, not-found, injection, and contract tests |
| Response caps: 64 KiB find/inspect, 256 KiB open | Central config and serialized response checks | Implemented; response-cap tests |
| 20-second normal and configured 60-second large-source request limits | API timeout and exact-host configuration | Implemented; timeout tests |
| Engine does not redirect | FastAPI routes return JSON; outbound redirect destinations are revalidated | Implemented; API and SSRF tests |
| Account object limited to its benchmark site; credentials not logged | Authentication host checks and per-account cache namespace | Implemented; scope and isolation tests |
| HTTP-200 login shell must not be mistaken for content | Multi-signal login detection and optional auth flow | Synthetic fourteen-reply forum passes; live benchmark site not exercised |
| Authentication-backed content retrieval | Cookie/form/CSRF handling; lazy optional Playwright fallback | HTTP flow tested locally; Playwright dependency/browser not installed or tested |
| SSRF prevention including DNS rebinding | Rejects private/reserved addresses and validates redirect targets | Partial: DNS is checked before fetch, but socket-level DNS pinning against rebinding is outstanding |
| Practice task grading and result analysis | Requires actual practice run output | Not done: participant metadata and remaining budget are unavailable |
| Final benchmark | Explicit human approval required | Not run |

Latest verification: `36 passed, 0 failed`; official starter `MODE=check` passed with `RFC 9111 HTTP caching freshness`. See [TEST_REPORT.md](../TEST_REPORT.md) and [BENCHMARK_REPORT.md](../BENCHMARK_REPORT.md).
