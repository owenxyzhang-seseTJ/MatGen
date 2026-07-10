"""Misc routes: health checks and GenMat Viewer optimization."""
from __future__ import annotations

import time

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..services.genmat_viewer_runtime import optimize_payload
from ..services.urania_planner import UraniaRuntimeConfig, _discover_extension_path, urania_available

router = APIRouter()


@router.get('/api/health')
async def health_check():
    pi_config = UraniaRuntimeConfig.from_env()
    online = urania_available()
    planner = 'mock' if pi_config.runtime == 'mock' else ('runtime-rpc' if pi_config.command else 'llm')
    runtime_status = {
        'runtime': pi_config.runtime,
        'kind': pi_config.kind,
        'source': pi_config.source,
        'planner': planner,
        'status': 'online' if online else 'offline',
        'command': pi_config.command,
        'extension': _discover_extension_path(),
        'modelsPath': pi_config.models_path,
    }
    return {
        'status': 'ok',
        'timestamp': time.time(),
        'version': '1.0.0',
        'agentRuntime': runtime_status,
        # One-release read-only compatibility alias.
        'urania': runtime_status,
    }


@router.get('/healthz')
async def genmat_viewer_health():
    """Compatibility health endpoint used by embedded GenMat Viewer."""
    return {'ok': True, 'service': 'MatGen backend', 'viewer': 'GenMat Viewer'}


@router.post('/api/optimize')
async def genmat_viewer_optimize(request: dict):
    """RDKit MMFF/UFF optimization endpoint used by GenMat Viewer."""
    try:
        return optimize_payload(request)
    except Exception as exc:
        return JSONResponse(status_code=400, content={'ok': False, 'error': str(exc)})
