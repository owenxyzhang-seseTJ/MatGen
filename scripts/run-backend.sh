#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
PORT="${MATGEN_BACKEND_PORT:-8000}"
HOST="${MATGEN_BACKEND_HOST:-127.0.0.1}"

can_run_backend() {
  local python_bin="$1"
  "${python_bin}" - <<'PY' >/dev/null 2>&1
import fastapi  # noqa: F401
import uvicorn  # noqa: F401
PY
}

create_venv() {
  local venv_dir="${ROOT_DIR}/.venv"
  local bootstrap_python="${PYTHON_BIN:-python3}"

  echo "[matgen] Preparing backend virtual environment at ${venv_dir}"
  "${bootstrap_python}" -m venv "${venv_dir}"
  "${venv_dir}/bin/python" -m pip install --upgrade pip
  "${venv_dir}/bin/python" -m pip install -r "${BACKEND_DIR}/requirements.txt"
}

VENDORED_PYTHON="${ROOT_DIR}/vendor/python-runtime/bin/python"
LOCAL_VENV_PYTHON="${ROOT_DIR}/.venv/bin/python"

if [ -n "${MATGEN_PYTHON:-}" ]; then
  PYTHON_BIN="${MATGEN_PYTHON}"
elif [ -x "${VENDORED_PYTHON}" ] && can_run_backend "${VENDORED_PYTHON}"; then
  PYTHON_BIN="${VENDORED_PYTHON}"
elif [ -x "${LOCAL_VENV_PYTHON}" ] && can_run_backend "${LOCAL_VENV_PYTHON}"; then
  PYTHON_BIN="${LOCAL_VENV_PYTHON}"
else
  create_venv
  PYTHON_BIN="${LOCAL_VENV_PYTHON}"
fi

if [ -z "${MATGEN_URANIA_COMMAND:-}" ] && [ -x "${ROOT_DIR}/vendor/urania/urania" ]; then
  export MATGEN_URANIA_COMMAND="${ROOT_DIR}/vendor/urania/urania"
fi

if [ -z "${MATGEN_URANIA_EXTENSION:-}" ]; then
  if [ -f "${ROOT_DIR}/urania-extensions/urania-tools.js" ]; then
    export MATGEN_URANIA_EXTENSION="${ROOT_DIR}/urania-extensions/urania-tools.js"
  elif [ -f "${ROOT_DIR}/urania-extensions/urania-tools.ts" ]; then
    export MATGEN_URANIA_EXTENSION="${ROOT_DIR}/urania-extensions/urania-tools.ts"
  fi
fi

if [ -z "${MATGEN_RASPA3_COMMAND:-}" ] && [ -x "${ROOT_DIR}/vendor/raspa3/bin/raspa3" ]; then
  export MATGEN_RASPA3_COMMAND="${ROOT_DIR}/vendor/raspa3/bin/raspa3"
fi

export MATGEN_DATA_DIR="${MATGEN_DATA_DIR:-${HOME}/.matgen/data}"

if [ "${1:-}" = "--prepare-only" ]; then
  echo "[matgen] Backend runtime ready: ${PYTHON_BIN}"
  exit 0
fi

echo "[matgen] Backend python: ${PYTHON_BIN}"
cd "${BACKEND_DIR}"
exec "${PYTHON_BIN}" -m uvicorn app.main:app --reload --host "${HOST}" --port "${PORT}"
