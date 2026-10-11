#!/usr/bin/env bash
# One-time setup: create the backend venv, install deps, install frontend deps.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Backend venv"
python -m venv "$ROOT/backend/.venv"
"$ROOT/backend/.venv/bin/pip" install --upgrade pip
"$ROOT/backend/.venv/bin/pip" install -e "$ROOT/backend[dev]"

echo "==> Frontend deps"
( cd "$ROOT/frontend" && npm install )

if [ ! -f "$ROOT/.env" ]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "==> Created .env from .env.example (add your TMDB_API_KEY)"
fi

echo "==> Done. Run: bash scripts/dev.sh"
