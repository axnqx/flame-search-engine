# Architecture

## Runtime
FastAPI exposes the exact `agent-search/1` HTTP boundary on `127.0.0.1:8787`. Pydantic validates payloads. API handlers translate service outcomes into compact JSON and structured benchmark errors.

## Request flow
`/find` → search adapter → URL normalization/SSRF checks → deterministic ranker. `/inspect` and `/open` → safe document fetch → authentication assessment → HTML parser → stable slice representation → query ranking or exact slice lookup. Services remain independent of HTTP response serialization.

## Trust and isolation
All URLs and retrieved text are untrusted. Only HTTP(S) is allowed; private, loopback, link-local and reserved destinations are rejected. Redirects are disabled by default and any future allowed redirect must be revalidated. Benchmark account secrets are request-scoped, never logged, and session/cache keys are isolated by host and account identity.

## Caching
Bounded in-memory cache with TTL for public documents and parsed slices. Authenticated content uses isolated session namespaces. A freshness request bypasses stale entries.

## B4-1 path
Detect the HTTP-200 login shell using multiple form/title/URL/content signals; authenticate only to the supplied benchmark forum using its supplied account; preserve the authorized session; inspect addressable forum sections; open the relevant replies slice and retain the source evidence.
