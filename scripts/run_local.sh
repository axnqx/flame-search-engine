#!/usr/bin/env bash
set -euo pipefail
python server.py --port "${PORT:-8787}"
