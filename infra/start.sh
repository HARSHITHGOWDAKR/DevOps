#!/usr/bin/env bash
set -euo pipefail

# Optional model download for clean CI/CD containers when volume mount is absent
TARGET_MODEL="${MODEL_PATH:-/app/models/alzheimer_final_99.keras}"
if [ ! -f "${TARGET_MODEL}" ] && [ -n "${MODEL_DOWNLOAD_URL:-}" ]; then
  echo "Downloading model artifact from ${MODEL_DOWNLOAD_URL}..."
  mkdir -p "$(dirname "${TARGET_MODEL}")"
  curl -fsSL "${MODEL_DOWNLOAD_URL}" -o "${TARGET_MODEL}"
  if [ -n "${MODEL_SHA256:-}" ]; then
    echo "${MODEL_SHA256}  ${TARGET_MODEL}" | sha256sum -c -
  fi
elif [ ! -f "${TARGET_MODEL}" ] && [ "${AUTO_CREATE_SMOKE_MODEL:-false}" = "true" ]; then
  FALLBACK_MODEL="${TARGET_MODEL}"
  if ! mkdir -p "$(dirname "${FALLBACK_MODEL}")" 2>/dev/null || [ ! -w "$(dirname "${FALLBACK_MODEL}")" ]; then
    FALLBACK_MODEL="/tmp/alzheimer_smoke.keras"
  fi
  echo "Model not found; generating fallback demo model at ${FALLBACK_MODEL}..."
  python -m alzheimer_ml.inference --create-smoke-model "${FALLBACK_MODEL}"
  export MODEL_PATH="${FALLBACK_MODEL}"
fi

MODE="${SERVICE_MODE:-both}"
UI_PORT="${PORT:-8501}"

if [ "${MODE}" = "api" ]; then
  exec uvicorn alzheimer_ml.api:app --host 0.0.0.0 --port 8000
elif [ "${MODE}" = "ui" ]; then
  exec streamlit run code/app.py --server.port "${UI_PORT}" --server.address 0.0.0.0 --server.headless true
else
  uvicorn alzheimer_ml.api:app --host 0.0.0.0 --port 8000 &
  API_PID=$!
  streamlit run code/app.py --server.port "${UI_PORT}" --server.address 0.0.0.0 --server.headless true &
  UI_PID=$!

  trap 'kill -TERM "${API_PID}" "${UI_PID}" 2>/dev/null || true' SIGINT SIGTERM
  wait -n "${API_PID}" "${UI_PID}"
  EXIT_CODE=$?
  kill -TERM "${API_PID}" "${UI_PID}" 2>/dev/null || true
  exit "${EXIT_CODE}"
fi
