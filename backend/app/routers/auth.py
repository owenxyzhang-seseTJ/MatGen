"""Activation system and usage statistics routes."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..db import get_db
from .state import get_state

logger = logging.getLogger('urania.backend')
router = APIRouter()

_ACTIVATION_SECRET_ENV = os.getenv('MATGEN_ACTIVATION_SECRET')
ACTIVATION_SECRET = _ACTIVATION_SECRET_ENV or 'matgen-dev-secret-change-me'
if _ACTIVATION_SECRET_ENV is None:
    logger.warning(
        'MATGEN_ACTIVATION_SECRET not set \u2014 using insecure dev default. '
        'Set a strong secret via MATGEN_ACTIVATION_SECRET before production use.'
    )


def _activation_file():
    return get_state().data_dir / '.activation'


def _machine_fingerprint() -> str:
    """Return a stable semi-unique machine identifier."""
    hostname = os.uname().nodename
    machine = os.uname().machine
    raw = f'{hostname}-{machine}'
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def _generate_activation_code(secret: str, machine_fp: str) -> str:
    """Generate a deterministic activation code for a given machine."""
    msg = f'matgen-activate:{machine_fp}'
    sig = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).digest()
    short = base64.b32encode(sig[:6]).decode().rstrip('=')
    return f'MATGEN-{short[:5]}-{short[5:]}'


def _verify_activation_code(code: str, secret: str, machine_fp: str) -> bool:
    """Verify an activation code against a machine fingerprint."""
    clean = code.strip().upper().replace('MATGEN-', '').replace('-', '')
    if len(clean) != 10:
        return False
    expected = _generate_activation_code(secret, machine_fp)
    return code.strip().upper() == expected


def _is_activated() -> bool:
    return _activation_file().exists()


def _mark_activated():
    f = _activation_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({
        'activated_at': int(time.time()),
        'machine_fp': _machine_fingerprint(),
    }))


def _deactivate():
    f = _activation_file()
    if f.exists():
        f.unlink()


@router.get('/api/auth/status')
async def auth_status():
    """Return current activation status."""
    fp = _machine_fingerprint()
    return {
        'activated': _is_activated(),
        'machineId': fp,
    }


@router.post('/api/auth/activate')
async def activate(request: dict):
    """Activate with a code. Returns the entered code info on success."""
    code = (request.get('code') or '').strip()
    if not code:
        raise HTTPException(400, 'Activation code is required')

    fp = _machine_fingerprint()
    if _verify_activation_code(code, ACTIVATION_SECRET, fp):
        _mark_activated()
        logger.info('Machine activated with code %s (fp=%s)', code[:12], fp)
        return {'ok': True, 'message': 'Activation successful', 'machineId': fp}
    else:
        logger.warning('Invalid activation attempt: %s (fp=%s)', code[:12], fp)
        raise HTTPException(403, 'Invalid activation code')


@router.post('/api/auth/deactivate')
async def deactivate():
    """Remove activation (for testing)."""
    _deactivate()
    return {'ok': True}


@router.get('/api/usage/stats')
async def usage_stats():
    """Return cumulative LLM token usage and HPC machine hours."""
    with get_db() as db:
        row = db.conn.execute(
            'SELECT COALESCE(SUM(LENGTH(content)), 0) / 4 AS estimated_tokens '
            'FROM messages WHERE role = ?',
            ('assistant',),
        ).fetchone()
        llm_tokens = row[0] if row else 0

        hpc_rows = db.conn.execute(
            "SELECT COALESCE(SUM(updated_at - submitted_at), 0) AS total_seconds "
            "FROM hpc_jobs WHERE status = 'completed' AND updated_at > submitted_at"
        ).fetchone()
        hpc_seconds = hpc_rows[0] if hpc_rows else 0
        hpc_hours = round(hpc_seconds / 3600, 1)

        tool_row = db.conn.execute(
            'SELECT COALESCE(SUM(duration_ms), 0) AS total_ms FROM tool_calls WHERE status = ?',
            ('completed',),
        ).fetchone()
        tool_seconds = (tool_row[0] if tool_row else 0) / 1000
        total_hpc_hours = round(hpc_hours + tool_seconds / 3600, 1)

    return {
        'ok': True,
        'llmTokens': int(llm_tokens),
        'hpcHours': total_hpc_hours,
    }
