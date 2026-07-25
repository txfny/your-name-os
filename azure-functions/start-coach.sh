#!/usr/bin/env bash
# Start the {{YOUR_NAME}} OS local coach engine. Safe to run anytime — it sets up a
# private virtualenv the first time, then just starts the server. No Azure, no
# Supabase, no login. Claude runs this for {{YOUR_NAME}} automatically.
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "❌ python3 not found. Install Python 3 first (https://www.python.org/downloads/)."
  exit 1
fi

# First-run: create an isolated venv with the two small deps.
if [ ! -d ".venv" ]; then
  echo "🌱 first-time setup — building a little Python environment (~30s)…"
  python3 -m venv .venv
  ./.venv/bin/python -m pip install --quiet --upgrade pip
  ./.venv/bin/python -m pip install --quiet pyyaml python-dateutil
fi

echo "▶️  starting your coach engine…"
exec ./.venv/bin/python coach_server.py
