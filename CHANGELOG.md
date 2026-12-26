# Changelog

## Unreleased
- Verified the official Flame benchmark guide and starter script.
- Added the execution plan, official contract matrix, and task checklist.
## Milestone 1 — API foundation
- Added strict Pydantic request/response schemas, `/find`, `/inspect`, `/open`, health, structured errors, size caps, and local server entry point.
- Added pinned dependencies and contract/model tests.
- Actual test result: 10 passed; 1 dependency deprecation warning.
- Remaining: service implementations are placeholders; continue with retrieval and extraction.
## Search and practice review
- Added corpus-wide BM25 and explicit role intent scoring; verified finance, engineering, and security results diverge in regression tests.
- Reviewed the official 55-prompt practice list and documented capability coverage and gaps.
- Official `MODE=check` passed with `RFC 9111 HTTP caching freshness`.
- Practice and final benchmark runs remain unperformed.
