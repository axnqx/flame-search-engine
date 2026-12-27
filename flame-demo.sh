#!/usr/bin/env bash
#
# Flame Search Engine — hackathon demo runner
#
# Runs the live API demonstration in sequence:
#   1. Start the local FastAPI server
#   2. Check /health
#   3. POST /find
#   4. Feed a real result URL into /inspect
#   5. Feed a real slice_id into /open
#   6. Optionally run tests with --with-tests
#
# This script does NOT modify application source files, install dependencies,
# or run the official MODE=final benchmark.
#
# Requirements: Linux, bash, curl, python3, and the existing .venv.
#
# Usage:
#   chmod +x scripts/demo.sh
#   ./scripts/demo.sh
#   ./scripts/demo.sh --with-tests
#
# Run from the repository root, or pass the repository path:
#   ./scripts/demo.sh /path/to/flame-search-engine --with-tests

set -Eeuo pipefail

PORT="${FLAME_PORT:-8787}"
HOST="127.0.0.1"
BASE_URL="http://${HOST}:${PORT}"
RUN_TESTS=0
REPO_DIR=""

for arg in "$@"; do
  case "$arg" in
    --with-tests) RUN_TESTS=1 ;;
    -h|--help)
      sed -n '1,25p' "$0"
      exit 0
      ;;
    *)
      if [[ -z "$REPO_DIR" ]]; then REPO_DIR="$arg"
      else echo "ERROR: Unexpected argument: $arg" >&2; exit 2
      fi
      ;;
  esac
done

REPO_DIR="${REPO_DIR:-$PWD}"
cd "$REPO_DIR"

PYTHON="./.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo "ERROR: Expected existing virtualenv Python at $REPO_DIR/.venv/bin/python"
  echo "No dependencies were installed. Create/use the project's existing environment first."
  exit 1
fi

for command in curl python3; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "ERROR: Required command '$command' was not found."
    exit 1
  fi
done

if [[ ! -f server.py ]]; then
  echo "ERROR: server.py was not found. Run this script from the repository root."
  exit 1
fi

TMP_DIR="$(mktemp -d)"
SERVER_PID=""
cleanup() {
  echo
  echo "============================================================"
  echo "DEMO CLEANUP"
  echo "============================================================"
  if [[ -n "$SERVER_PID" ]] && kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "Stopping demo server (PID $SERVER_PID)..."
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  echo "Removing temporary request/response files..."
  rm -rf "$TMP_DIR"
  echo "Done. Your application source files were not edited."
}
trap cleanup EXIT INT TERM

print_section() {
  sleep 1
  echo
  echo "============================================================"
  echo "$1"
  echo "============================================================"
  sleep 2
}

print_section "FLAME SEARCH ENGINE — RECORDED DEMONSTRATION"
echo "Repository: $REPO_DIR"
echo "API:        $BASE_URL"
echo "Mode:       Local API demonstration"
echo "Final benchmark: NOT RUN"

print_section "1/6 — STARTING THE LOCAL SERVER"
echo "Command: $PYTHON server.py --port $PORT"
"$PYTHON" server.py --port "$PORT" >"$TMP_DIR/server.log" 2>&1 &
SERVER_PID=$!
echo "Server process started with PID $SERVER_PID."

print_section "2/6 — WAITING FOR HEALTH CHECK"
READY=0
for attempt in $(seq 1 30); do
  if curl --silent --show-error --fail "$BASE_URL/health" \
      -o "$TMP_DIR/health.json" 2>/dev/null; then
    READY=1
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "ERROR: Server exited before becoming healthy."
    cat "$TMP_DIR/server.log"
    exit 1
  fi
  sleep 1
done

if [[ "$READY" -ne 1 ]]; then
  echo "ERROR: Server did not become healthy within 30 seconds."
  echo "--- Server log ---"
  cat "$TMP_DIR/server.log"
  exit 1
fi
echo "GET $BASE_URL/health"
python3 -m json.tool "$TMP_DIR/health.json"

print_section "3/6 — LIVE SEARCH: POST /find"
echo "Searching for: RFC 9111 HTTP caching freshness"
sleep 1
cat >"$TMP_DIR/find-request.json" <<'JSON'
{
  "contract": "agent-search/1",
  "query": "RFC 9111 HTTP caching freshness",
  "role": null,
  "freshness": null
}
JSON
echo "Request body:"
sleep 1
cat "$TMP_DIR/find-request.json"
sleep 1
HTTP_CODE="$(curl --silent --show-error --output "$TMP_DIR/find-response.json" \
  --write-out '%{http_code}' \
  -X POST "$BASE_URL/find" \
  -H 'Content-Type: application/json' \
  --data-binary @"$TMP_DIR/find-request.json")"
echo "HTTP status: $HTTP_CODE"
python3 -m json.tool "$TMP_DIR/find-response.json"
if [[ "$HTTP_CODE" != "200" ]]; then
  echo "ERROR: /find did not return HTTP 200."
  exit 1
fi

RESULT_URL="$(python3 - "$TMP_DIR/find-response.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
results = data.get("results") or []
url = results[0].get("url") if results else None
if not url:
    raise SystemExit("No result URL found in /find response.")
print(url)
PY
)"

print_section "4/6 — DOCUMENT INSPECTION: POST /inspect"
echo "Using the first actual URL returned by /find:"
echo "$RESULT_URL"
sleep 2
cat >"$TMP_DIR/inspect-request.json" <<JSON
{
  "contract": "agent-search/1",
  "url": $(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$RESULT_URL"),
  "query": "RFC 9111 HTTP caching freshness"
}
JSON
echo "Request body:"
sleep 2
cat "$TMP_DIR/inspect-request.json"
HTTP_CODE="$(curl --silent --show-error --output "$TMP_DIR/inspect-response.json" \
  --write-out '%{http_code}' \
  -X POST "$BASE_URL/inspect" \
  -H 'Content-Type: application/json' \
  --data-binary @"$TMP_DIR/inspect-request.json")"
echo "HTTP status: $HTTP_CODE"
python3 -m json.tool "$TMP_DIR/inspect-response.json"
if [[ "$HTTP_CODE" != "200" ]]; then
  echo "ERROR: /inspect did not return HTTP 200."
  exit 1
fi

SLICE_ID="$(python3 - "$TMP_DIR/inspect-response.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
outline = data.get("outline") or []
slice_id = outline[0].get("slice_id") if outline else None
if not slice_id:
    raise SystemExit("No slice_id found in /inspect outline.")
print(slice_id)
PY
)"

print_section "5/6 — RETRIEVE SELECTED CONTENT: POST /open"
echo "Using the same URL and actual slice_id returned by /inspect:"
echo "slice_id: $SLICE_ID"
sleep 1
cat >"$TMP_DIR/open-request.json" <<JSON
{
  "contract": "agent-search/1",
  "url": $(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$RESULT_URL"),
  "slice_id": $(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$SLICE_ID")
}
JSON
echo "Request body:"
sleep 1
cat "$TMP_DIR/open-request.json"
HTTP_CODE="$(curl --silent --show-error --output "$TMP_DIR/open-response.json" \
  --write-out '%{http_code}' \
  -X POST "$BASE_URL/open" \
  -H 'Content-Type: application/json' \
  --data-binary @"$TMP_DIR/open-request.json")"
echo "HTTP status: $HTTP_CODE"
python3 -m json.tool "$TMP_DIR/open-response.json"
if [[ "$HTTP_CODE" != "200" ]]; then
  echo "ERROR: /open did not return HTTP 200."
  exit 1
fi

if [[ "$RUN_TESTS" -eq 1 ]]; then
  print_section "6/6 — AUTOMATED TEST EVIDENCE"
  echo "Running the existing synthetic locked-forum integration test:"
  "$PYTHON" -m pytest tests/integration/test_locked_forum.py -v
  echo
  echo "Running the complete existing test suite:"
  "$PYTHON" -m pytest -q
else
  print_section "6/6 — TESTS NOT RUN"
  echo "To include the synthetic fixture and full test suite, rerun:"
  echo "  $0 --with-tests"
fi

print_section "DEMONSTRATION COMPLETE"
echo "The live API sequence completed."
echo "The locked-forum integration test (if run) is a SYNTHETIC fixture,"
echo "not a live external forum and not an official benchmark result."
echo "The official MODE=final benchmark was NOT run."
echo "Server logs were temporary and will be removed during cleanup."
