#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
PORT="${MATGEN_BACKEND_PORT:-8000}"
HOST="${MATGEN_BACKEND_HOST:-127.0.0.1}"

can_run_backend() {
  local python_bin="$1"
  "${python_bin}" - <<'PY' >/dev/null 2>&1
import sys
assert sys.version_info >= (3, 10), sys.version
import fastapi  # noqa: F401
import uvicorn  # noqa: F401
PY
}

create_venv() {
  local venv_dir="${ROOT_DIR}/.venv"
  local bootstrap_python="${PYTHON_BIN:-}"
  if [ -z "${bootstrap_python}" ]; then
    for candidate in python3.12 python3.11 python3.10 python3; do
      if command -v "${candidate}" >/dev/null 2>&1 && "${candidate}" -c 'import sys; raise SystemExit(sys.version_info < (3,10))'; then
        bootstrap_python="${candidate}"
        break
      fi
    done
  fi
  if [ -z "${bootstrap_python}" ]; then
    echo "[matgen] Python >=3.10 is required" >&2
    exit 1
  fi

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

if [ -z "${MATGEN_AGENT_COMMAND:-}" ]; then
  if [ -x "${ROOT_DIR}/vendor/pi/pi" ]; then
    export MATGEN_AGENT_COMMAND="${ROOT_DIR}/vendor/pi/pi"
  elif [ -x "${ROOT_DIR}/vendor/urania/urania" ]; then
    export MATGEN_AGENT_COMMAND="${ROOT_DIR}/vendor/urania/urania"
  fi
fi

if [ -z "${MATGEN_AGENT_EXTENSION:-}" ]; then
  for extension in \
    "${ROOT_DIR}/matgen-extensions/matgen-tools.js" \
    "${ROOT_DIR}/pi-extensions/tclaw-tools.js" \
    "${ROOT_DIR}/urania-extensions/urania-tools.js" \
    "${ROOT_DIR}/urania-extensions/urania-tools.ts"; do
    if [ -f "${extension}" ]; then
      export MATGEN_AGENT_EXTENSION="${extension}"
      break
    fi
  done
  if [ -n "${MATGEN_AGENT_EXTENSION:-}" ]; then
    export MATGEN_URANIA_EXTENSION="${MATGEN_AGENT_EXTENSION}"
    export TCLAW_PI_EXTENSION="${MATGEN_AGENT_EXTENSION}"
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
