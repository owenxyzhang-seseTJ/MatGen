#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
RUNTIME_DIR="${ROOT_DIR}/vendor/python-runtime"
PYTHON_BIN="${MATGEN_BUILD_PYTHON:-}"

if [ -z "${PYTHON_BIN}" ]; then
  for candidate in python3.12 python3.11 python3.10 python3; do
    if command -v "${candidate}" >/dev/null 2>&1 && "${candidate}" -c 'import sys; raise SystemExit(sys.version_info < (3,10))'; then
      PYTHON_BIN="$(command -v "${candidate}")"
      break
    fi
  done
fi
if [ -z "${PYTHON_BIN}" ]; then
  echo "[matgen] Python >=3.10 is required to build the bundled runtime" >&2
  exit 1
fi

echo "[matgen] Building relocatable Python runtime with ${PYTHON_BIN}"
"${PYTHON_BIN}" -m venv --clear --copies --without-pip "${RUNTIME_DIR}"

VERSION="$(${PYTHON_BIN} -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
SOURCE_STDLIB="$(${PYTHON_BIN} -c 'import sysconfig; print(sysconfig.get_path("stdlib"))')"
TARGET_STDLIB="${RUNTIME_DIR}/lib/python${VERSION}"
mkdir -p "${TARGET_STDLIB}"

# A normal venv references its creator's stdlib and is not portable. Copy the
# stdlib (but not site-packages) so the packaged app works with PYTHONHOME.
rsync -a --delete --exclude='site-packages' "${SOURCE_STDLIB}/" "${TARGET_STDLIB}/"

PYTHONHOME="${RUNTIME_DIR}" "${RUNTIME_DIR}/bin/python" -m ensurepip --upgrade --default-pip
PYTHONHOME="${RUNTIME_DIR}" "${RUNTIME_DIR}/bin/python" -m pip install --upgrade pip wheel setuptools
PYTHONHOME="${RUNTIME_DIR}" "${RUNTIME_DIR}/bin/python" -m pip install -r "${ROOT_DIR}/backend/requirements.txt"

PYTHONHOME="${RUNTIME_DIR}" "${RUNTIME_DIR}/bin/python" - <<'PY'
import sys
assert sys.version_info >= (3, 10)
import fastapi, uvicorn, pytest
print('bundled Python runtime ready:', sys.version)
PY
