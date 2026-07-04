#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

cd "${ROOT_DIR}"

if [ ! -d node_modules ]; then
  echo "[matgen] Installing Node dependencies"
  npm install
else
  echo "[matgen] Node dependencies already installed"
fi

if [ ! -f backend/.env ] && [ -f backend/.env.example ]; then
  cp backend/.env.example backend/.env
  echo "[matgen] Created backend/.env from backend/.env.example"
fi

MATGEN_BACKEND_PORT="${MATGEN_BACKEND_PORT:-8000}" MATGEN_BACKEND_HOST="${MATGEN_BACKEND_HOST:-127.0.0.1}" \
  "${ROOT_DIR}/scripts/run-backend.sh" --prepare-only
