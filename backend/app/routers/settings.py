"""Project root / data directory and agent status routes."""
from __future__ import annotations

import importlib.util
import json
import logging
import os
import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..db import get_db, init_db
from ..services.urania_planner import UraniaRuntimeConfig, urania_available
from .state import get_state

logger = logging.getLogger('urania.backend')
router = APIRouter()


@router.get('/api/settings/project-root')
async def get_project_root():
    """Return the current project data directory path."""
    state = get_state()
    return {
        'path': str(state.data_dir),
        'dbPath': str(state.db_path),
        'exists': state.data_dir.exists(),
        'isWritable': os.access(state.data_dir, os.W_OK),
    }


@router.post('/api/settings/project-root')
async def set_project_root(request: dict):
    """Change the project data directory."""
    state = get_state()
    raw_path = request.get('path', '').strip()
    if not raw_path:
        raise HTTPException(400, 'path is required')

    expanded = os.path.expandvars(os.path.expanduser(raw_path))
    new_dir = Path(expanded).resolve()

    try:
        new_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise HTTPException(400, f'Cannot create directory {new_dir}: {exc}')

    if not os.access(new_dir, os.W_OK):
        raise HTTPException(403, f'No write access to {new_dir}')

    old_db = state.db_path
    new_db = new_dir / 'urania.db'

    if old_db.exists() and old_db != new_db:
        try:
            shutil.copy2(str(old_db), str(new_db))
            logger.info('Copied DB %s -> %s', old_db, new_db)
        except Exception as exc:
            logger.warning('DB copy failed (will start fresh): %s', exc)

    state.data_dir = new_dir
    state.db_path = new_db
    init_db(str(new_db))

    logger.info('Project root changed to %s', new_dir)
    return {'ok': True, 'path': str(new_dir), 'dbPath': str(new_db)}


def _executable_status(command, fallback=None):
    requested = command or ''
    resolved = ''
    if requested:
        candidate = Path(requested).expanduser()
        if candidate.exists() and os.access(candidate, os.X_OK):
            resolved = str(candidate)
        else:
            resolved = shutil.which(requested) or ''
    elif fallback:
        resolved = shutil.which(fallback) or ''
    return {
        'status': 'online' if resolved else 'offline',
        'command': resolved or requested,
        'configured': bool(requested),
        'reason': '' if resolved else f'{fallback or requested or "command"} not found',
    }


def _python_module_status(module_names):
    missing = []
    origins = {}
    for name in module_names:
        spec = importlib.util.find_spec(name)
        if spec:
            origins[name] = spec.origin or ''
        else:
            missing.append(name)
    return {
        'status': 'online' if not missing else 'offline',
        'modules': origins,
        'missing': missing,
        'reason': '' if not missing else 'Missing Python modules: ' + ', '.join(missing),
    }


def _raspa3_status():
    user_command = Path.home() / '.matgen' / 'runtimes' / 'raspa3' / 'bin' / 'raspa3'
    candidates = [os.getenv('MATGEN_RASPA3_COMMAND') or '', str(user_command)]
    here = Path(__file__).resolve()
    root = next(
        (c for c in [here.parents[4], here.parents[5]] if (c / 'package.json').exists() or (c / 'raspa3').exists()),
        here.parents[4],
    )
    candidates.extend([str(root / 'vendor' / 'raspa3' / 'bin' / 'raspa3'), str(root / 'raspa3' / 'bin' / 'raspa3')])
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.exists() and os.access(path, os.X_OK):
            return {'status': 'online', 'command': str(path), 'configured': bool(os.getenv('MATGEN_RASPA3_COMMAND')), 'reason': ''}
        resolved = shutil.which(candidate)
        if resolved:
            return {'status': 'online', 'command': resolved, 'configured': bool(os.getenv('MATGEN_RASPA3_COMMAND')), 'reason': ''}
    resolved = shutil.which('raspa3')
    if resolved:
        return {'status': 'online', 'command': resolved, 'configured': False, 'reason': ''}
    return {'status': 'offline', 'command': os.getenv('MATGEN_RASPA3_COMMAND') or '', 'configured': bool(os.getenv('MATGEN_RASPA3_COMMAND')), 'reason': 'raspa3 not found; run configure_local_raspa3'}


def _runtime_resources(config):
    pacmof_spec = importlib.util.find_spec('pacmof')
    theory_dir = os.getenv('MATGEN_THEORY_WORKFLOW_DIR')
    theory_path = Path(theory_dir).expanduser() if theory_dir else None
    try:
        with get_db() as db:
            ssh_hosts = [dict(row) for row in db.conn.execute('SELECT status FROM ssh_hosts').fetchall()]
        ssh_online = sum(1 for row in ssh_hosts if row.get('status') == 'online')
    except Exception:
        ssh_hosts = []
        ssh_online = 0
    return {
        'urania': _executable_status(config.command, 'urania'),
        'raspa3': _raspa3_status(),
        'webSearch': _python_module_status(['aiohttp', 'bs4', 'lxml']),
        'pdfParsing': _python_module_status(['pdfplumber', 'pypdf']),
        'pacmof': {
            'status': 'online' if pacmof_spec else 'offline',
            'module': pacmof_spec.origin if pacmof_spec else '',
            'reason': '' if pacmof_spec else 'pacmof module not importable',
        },
        'theoryWorkflow': {
            'status': 'online' if theory_path and theory_path.exists() else 'offline',
            'path': str(theory_path) if theory_path else '',
            'reason': '' if theory_path and theory_path.exists() else 'MATGEN_THEORY_WORKFLOW_DIR not found',
        },
        'ssh': {
            'status': 'online' if ssh_online else ('configured' if ssh_hosts else 'offline'),
            'hosts': len(ssh_hosts),
            'onlineHosts': ssh_online,
        },
    }


@router.get('/api/agent/status')
async def agent_status():
    """Return backend-visible Urania runtime status."""
    config = UraniaRuntimeConfig.from_env()
    online = urania_available()
    planner = 'mock' if config.runtime == 'mock' else ('runtime-rpc' if config.command else 'llm')
    return {
        'runtime': config.runtime,
        'kind': config.kind,
        'source': config.source,
        'planner': planner,
        'status': 'online' if online else 'offline',
        'command': config.command,
        'modelsPath': config.models_path,
        'resources': _runtime_resources(config),
    }


# ─── HPC polling interval config ───

_POLLING_CONFIG_PATH = Path.home() / '.matgen' / 'hpc_polling.json'

_DEFAULT_POLLING_CONFIG = {
    'running': 15,        # seconds
    'submitted': 30,
    'queued': 60,
}


def _load_polling_config() -> dict:
    if _POLLING_CONFIG_PATH.exists():
        try:
            return {**_DEFAULT_POLLING_CONFIG, **json.loads(_POLLING_CONFIG_PATH.read_text())}
        except Exception:
            pass
    return dict(_DEFAULT_POLLING_CONFIG)


def _save_polling_config(cfg: dict) -> None:
    _POLLING_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _POLLING_CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))


@router.get('/api/settings/hpc-polling')
async def get_hpc_polling_config():
    """Return user-customised HPC job polling intervals (seconds)."""
    return _load_polling_config()


@router.put('/api/settings/hpc-polling')
async def update_hpc_polling_config(request: dict):
    """Update HPC job polling intervals."""
    current = _load_polling_config()
    for key in ('running', 'submitted', 'queued'):
        val = request.get(key)
        if val is not None:
            try:
                parsed = int(val)
                if 5 <= parsed <= 3600:
                    current[key] = parsed
            except (ValueError, TypeError):
                raise HTTPException(400, f'{key} must be an integer between 5 and 3600')
    _save_polling_config(current)
    return current
