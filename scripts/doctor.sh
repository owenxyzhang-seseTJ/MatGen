#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

cd "${ROOT_DIR}"

echo "[matgen] Node: $(node --version)"
echo "[matgen] npm: $(npm --version)"

if [ -x vendor/urania/urania ]; then
  echo "[matgen] Urania runtime: vendor/urania/urania"
else
  echo "[matgen] Urania runtime: missing bundled executable"
fi

if [ -x vendor/python-runtime/bin/python ] && vendor/python-runtime/bin/python - <<'PY' >/dev/null 2>&1
import fastapi
import uvicorn
PY
then
  echo "[matgen] Backend Python: bundled runtime is usable"
elif [ -x .venv/bin/python ] && .venv/bin/python - <<'PY' >/dev/null 2>&1
import fastapi
import uvicorn
PY
then
  echo "[matgen] Backend Python: .venv is usable"
else
  echo "[matgen] Backend Python: will be prepared on first backend start"
fi

npm run build
