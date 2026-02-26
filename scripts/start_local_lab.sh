#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="$ROOT_DIR/lab/lab.pid"
LOG_FILE="$ROOT_DIR/lab/lab.log"

if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "Lab already running with PID $(cat "$PID_FILE")"
  exit 0
fi

cd "$ROOT_DIR"
nohup python "$ROOT_DIR/lab/vuln_lab_server.py" >"$LOG_FILE" 2>&1 &
echo $! > "$PID_FILE"
sleep 1

echo "Started local lab on http://127.0.0.1:8080 (PID $(cat "$PID_FILE"))"
