#!/usr/bin/env bash
# Run backend (reload) and frontend (vite dev) together for development.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

if [ ! -x "$BACKEND/.venv/bin/uvicorn" ]; then
  echo "Backend venv missing. Run: bash scripts/setup.sh" >&2
  exit 1
fi

if [ ! -d "$FRONTEND/node_modules" ]; then
  echo "Frontend deps missing. Run: bash scripts/setup.sh" >&2
  exit 1
fi

trap 'kill 0' EXIT

( cd "$BACKEND" && ./.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8420 ) &
( cd "$FRONTEND" && npm run dev ) &

wait
