#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="$ROOT_DIR/lab/lab.pid"

if [[ ! -f "$PID_FILE" ]]; then
  echo "Lab is not running (no PID file)."
  exit 0
fi

PID="$(cat "$PID_FILE")"
if kill -0 "$PID" 2>/dev/null; then
  kill "$PID"
  echo "Stopped local lab PID $PID"
else
  echo "No running process for PID $PID"
fi

rm -f "$PID_FILE"
