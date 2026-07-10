"""
MatGen Urania Backend — FastAPI Tool Gateway

Entry point: uvicorn app.main:app --reload --port 8000

Routes live in app/routers/, split by domain. This module owns app
assembly, lifespan (DB init, tool registration, agent harness, SSHPool),
CORS, and router mounting.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

# Load .env file so Urania runtime env vars are available via os.getenv().
try:
    from dotenv import load_dotenv
    _env_file = Path(__file__).resolve().parent.parent / '.env'
    if _env_file.exists():
        load_dotenv(dotenv_path=_env_file)
        logging.getLogger('urania.backend').info('Loaded .env from %s', _env_file)
except Exception:
    pass


def _add_bundled_pacmof_path():
    """Expose vendored PACMOF when the backend was not launched by Electron."""
    for root in Path(__file__).resolve().parents:
        for candidate_root in (root / 'vendor', root):
            pkg = candidate_root / 'pacmof'
            if (pkg / '__init__.py').exists() or (pkg / 'pacmof.py').exists():
                path = str(candidate_root)
                if path not in sys.path:
                    sys.path.insert(0, path)
                return path
    return ''


_BUNDLED_PACMOF_PATH = _add_bundled_pacmof_path()

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# Ensure data directory exists
DATA_DIR = Path(os.environ.get('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data'))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / 'urania.db'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
)
logger = logging.getLogger('urania.backend')

# ─── Database ───
from .db import init_db

# ─── Services ───
from .observability import create_tracer, BaseTracer
from .services.agent_harness import AgentHarness
from .tools import ToolRegistry

# ─── Routers ───
from .routers import (
    agent_router,
    auth_router,
    misc_router,
    projects_router,
    research_router,
    sessions_router,
    settings_router,
    skills_router,
    ssh_router,
    structures_router,
    tools_router,
)
from .routers.state import get_state

# ─── Global state ───
tool_registry = ToolRegistry()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup: init DB, register tools, create agent harness, start SSHPool."""
    logger.info('Urania Backend starting...')
    logger.info(f'  Data directory: {DATA_DIR}')
    logger.info(f'  Database: {DB_PATH}')

    init_db(str(DB_PATH))
    tool_registry.register_all()

    tracer = create_tracer()
    from .services.agent_harness import AgentHarness
    agent_harness = AgentHarness(tool_registry, DATA_DIR, tracer=tracer)
    from .services.agent_turns import AgentTurnService
    agent_turns = AgentTurnService(agent_harness)

    # Publish shared state into the AppState singleton for routers.
    state = get_state()
    state.tool_registry = tool_registry
    state.agent_harness = agent_harness
    state.agent_turns = agent_turns
    state.tracer = tracer
    state.data_dir = DATA_DIR
    state.db_path = DB_PATH

    # Start SSHPool (async)
    from .services.ssh.pool import SSHPool
    ssh_pool = SSHPool.get_instance()
    state.ssh_pool_task = asyncio.create_task(ssh_pool.start())
    logger.info("SSHPool started")

    logger.info(f'  Registered {len(tool_registry.list_tools())} tools')
    logger.info('Urania Backend ready.')
    yield
    logger.info('Urania Backend shutting down.')
    if tracer:
        await tracer.shutdown()
    await ssh_pool.stop()


app = FastAPI(
    title='MatGen Urania Agent Gateway',
    version='1.0.0',
    lifespan=lifespan,
)

# ─── CORS ───
_cors_origins = os.getenv('MATGEN_CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,file://')
_origins_list = [o.strip() for o in _cors_origins.split(',') if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins_list,
    allow_credentials=False,
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
    allow_headers=['Content-Type', 'Authorization', 'X-Requested-With'],
)

# ─── Request body size limit ───
_MAX_BODY_BYTES = int(os.getenv('MATGEN_MAX_BODY_BYTES', str(50 * 1024 * 1024)))  # 50 MB default


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests with Content-Length exceeding the configured limit."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get('content-length')
        if content_length:
            try:
                if int(content_length) > _MAX_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={'detail': f'Request body exceeds {_MAX_BODY_BYTES} byte limit'},
                    )
            except ValueError:
                pass
        return await call_next(request)


app.add_middleware(BodySizeLimitMiddleware)
logger.info('Body size limit: %d bytes', _MAX_BODY_BYTES)

# ─── Activation middleware ───
_ACTIVATION_BYPASS_PREFIXES = ('/api/health', '/api/auth/', '/api/usage/')


class ActivationMiddleware(BaseHTTPMiddleware):
    """Check activation for all API routes except auth/health/usage."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path.startswith('/api/') and not path.startswith(_ACTIVATION_BYPASS_PREFIXES):
            try:
                from .routers.auth import _is_activated
                if not _is_activated():
                    return JSONResponse(
                        status_code=403,
                        content={'detail': 'Application not activated. Call /api/auth/activate to activate.'},
                    )
            except HTTPException:
                raise
            except Exception:
                pass
        return await call_next(request)


if int(os.getenv('MATGEN_SKIP_ACTIVATION', '0')):
    logger.warning('Activation middleware disabled via MATGEN_SKIP_ACTIVATION=1 — DO NOT USE IN PRODUCTION')
else:
    app.add_middleware(ActivationMiddleware)
    logger.info('Activation middleware enabled')

# ─── Mount domain routers ───
for _router in (
    misc_router,
    tools_router,
    structures_router,
    projects_router,
    research_router,
    sessions_router,
    agent_router,
    settings_router,
    skills_router,
    ssh_router,
    auth_router,
):
    app.include_router(_router)
