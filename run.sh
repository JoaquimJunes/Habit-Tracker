#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -n "${HABIT_PORT:-}" ]]; then
  PORT="${HABIT_PORT}"
else
  PORT="$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')"
fi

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

READY=0
for _ in $(seq 1 30); do
  if ! kill -0 "${SERVER_PID}" 2>/dev/null; then
    echo "Error: Habit Analytics server failed to start on ${URL}." >&2
    exit 1
  fi
  if curl -fsS "${URL}/api/health" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 0.2
done

if [[ "${READY}" -ne 1 ]]; then
  echo "Error: Habit Analytics server did not become ready on ${URL}." >&2
  exit 1
fi

PROFILE_DIR="${HOME}/.local/share/habit-analytics/browser-profile"
mkdir -p "${PROFILE_DIR}"

if command -v google-chrome >/dev/null 2>&1; then
  google-chrome --user-data-dir="${PROFILE_DIR}" --app="${URL}" --new-window >/dev/null 2>&1
elif command -v chromium >/dev/null 2>&1; then
  chromium --user-data-dir="${PROFILE_DIR}" --app="${URL}" --new-window >/dev/null 2>&1
elif command -v chromium-browser >/dev/null 2>&1; then
  chromium-browser --user-data-dir="${PROFILE_DIR}" --app="${URL}" --new-window >/dev/null 2>&1
elif command -v brave-browser >/dev/null 2>&1; then
  brave-browser --user-data-dir="${PROFILE_DIR}" --app="${URL}" --new-window >/dev/null 2>&1
else
  echo "Habit Analytics running at ${URL} (press Ctrl+C to stop)"
  xdg-open "${URL}" >/dev/null 2>&1 || true
  wait "${SERVER_PID}"
fi
