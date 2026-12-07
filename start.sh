#!/usr/bin/env bash
# One-command startup for macOS / Linux: venv + deps + all services.
# Usage: ./start.sh [run.py args, e.g. --pipeline --no-browser]
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v java >/dev/null 2>&1; then
  echo "[ERROR] Java not found (required by Spark)."
  if [[ "$OSTYPE" == darwin* ]]; then
    echo "  Install: brew install openjdk@17"
    echo "  Then:    sudo ln -sfn \$(brew --prefix openjdk@17)/libexec/openjdk.jdk /Library/Java/JavaVirtualMachines/openjdk-17.jdk"
  else
    echo "  Install OpenJDK 17, e.g. sudo apt install openjdk-17-jre-headless"
  fi
  exit 1
fi

PY="${PYTHON:-python3}"
if [ ! -d .venv ]; then
  echo "[INFO] Creating virtualenv..."
  "$PY" -m venv .venv
fi
if [ ! -f .venv/.deps_installed ] || [ requirements.txt -nt .venv/.deps_installed ]; then
  echo "[INFO] Installing dependencies..."
  .venv/bin/python -m pip install -q -r requirements.txt
  touch .venv/.deps_installed
fi

if [ ! -f archive/data/full/transit_full.csv/processed.csv ]; then
  echo "[INFO] Generating synthetic dataset..."
  .venv/bin/python scripts/generate_dataset.py
fi

exec .venv/bin/python run.py "$@"
