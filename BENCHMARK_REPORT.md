# Benchmark Report

## Official starter smoke check
- Starter: official `scripts/run-benchmark.sh` downloaded from the benchmark guide and reviewed.
- Mode: `check` (local only; no benchmark run created).
- Query: `RFC 9111 HTTP caching freshness`.
- Engine: Python 3.14.11, local server on `127.0.0.1:8787`.
- Result: **Engine smoke check passed** on the final runtime configuration. The starter confirmed a valid `/find` result, at least one `/inspect` slice, and the requested `/open` content.

## Attempted smoke query that did not pass
- Query: `Python FastAPI documentation`.
- Outcome: `/find` returned a URL, but its top page had no extractable slice; the starter stopped at `/inspect`.
- This was not reported as a pass. The smoke query was changed to a text-first RFC source that the engine could actually retrieve and inspect.

## Practice and final runs
- Practice: not run. The starter requires participant name, team name, and private contact email for a new run. Those values are not in the session; remaining shared practice budget is also unknown.
- Final: not run. Final remains behind explicit human approval.
- No benchmark score or practice handle is claimed.

## Starter behavior reviewed
- Requires Bash and Node.js 22+.
- Starts `ENGINE_CMD` in a process group, waits up to 30 seconds on loopback, then kills it on exit.
- Check mode posts `/find`, `/inspect`, and `/open` with 20-second per-call timeout and exact byte caps.
- Practice/final creates a run at `/v1/runs`, prints a private `runId.runKey` resume handle and private result URL, polls requested engine calls, then waits for grading. Rate-limit retries are limited to step requests.
