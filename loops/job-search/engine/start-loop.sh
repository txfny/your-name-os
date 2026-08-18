#!/usr/bin/env bash
# Start the job-search loop engine. Safe to run anytime — builds a private
# virtualenv the first time, then just starts the server. No accounts, no keys.
# Claude runs this automatically; nobody has to remember it.
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "❌ python3 not found. Install Python 3 first (https://www.python.org/downloads/)."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "🌱 first-time setup — building a little Python environment (~30s)…"
  python3 -m venv .venv
  ./.venv/bin/python -m pip install --quiet --upgrade pip
  ./.venv/bin/python -m pip install --quiet pyyaml
fi

echo "▶️  starting the loop engine…"
exec ./.venv/bin/python loop_server.py
