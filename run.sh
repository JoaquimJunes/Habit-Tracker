#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${HABIT_PORT:-8765}"
URL="http://127.0.0.1:${PORT}"

cd "${ROOT_DIR}/backend"
python3 -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT}" --log-level warning &
SERVER_PID=$!

cleanup() {
  if kill -0 "${SERVER_PID}" 2>/dev/null; then
    kill "${SERVER_PID}" 2>/dev/null || true
    wait "${SERVER_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

for _ in $(seq 1 30); do
  if curl -fsS "${URL}/api/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.2
done

if command -v google-chrome >/dev/null 2>&1; then
  google-chrome --app="${URL}" --new-window
elif command -v chromium >/dev/null 2>&1; then
  chromium --app="${URL}" --new-window
elif command -v chromium-browser >/dev/null 2>&1; then
  chromium-browser --app="${URL}" --new-window
elif command -v brave-browser >/dev/null 2>&1; then
  brave-browser --app="${URL}" --new-window
else
  echo "Habit Analytics running at ${URL} (press Ctrl+C to stop)"
  xdg-open "${URL}" >/dev/null 2>&1 || true
  wait "${SERVER_PID}"
fi
