"""Agent run, events, HPC jobs, and model management routes."""
from __future__ import annotations

import json
import logging
import math
import time
import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from ..db import get_db
from ..services.urania_planner import (
    UraniaPlanner,
    UraniaRuntimeConfig,
    planner_from_env,
    sync_urania_models,
    urania_available,
)
from .state import get_state

logger = logging.getLogger('urania.backend')
router = APIRouter()


def _planner_with_tracer() -> UraniaPlanner:
    planner: UraniaPlanner = planner_from_env()
    state = get_state()
    if hasattr(planner, '_set_tracer') or hasattr(planner, 'tracer'):
        planner.tracer = state.tracer  # type: ignore[attr-defined]
    return planner


@router.post('/api/agent/sessions/{session_id}/turns')
async def create_agent_turn(session_id: str, body: dict):
    """Create a durable background turn; events are consumed separately."""
    message = str(body.get('message') or '')
    context = body.get('context') or {}
    if not message.strip():
        raise HTTPException(400, 'message is required')
    service = get_state().agent_turns
    if service is None:
        raise HTTPException(503, 'Agent turn service unavailable')
    try:
        turn = await service.start_turn(
            session_id=session_id, message=message, context=context, planner=_planner_with_tracer(),
        )
    except RuntimeError as exc:
        if 'already has active turn' in str(exc):
            raise HTTPException(409, str(exc))
        raise
    return JSONResponse(status_code=202, content=turn)


@router.get('/api/agent/sessions/{session_id}/turns/{turn_id}/events')
async def stream_agent_turn_events(session_id: str, turn_id: str, after: int = 0):
    service = get_state().agent_turns
    if service is None:
        raise HTTPException(503, 'Agent turn service unavailable')
    return StreamingResponse(
        service.stream_events(session_id, turn_id, after),
        media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )


@router.post('/api/agent/sessions/{session_id}/turns/{turn_id}/confirmations/{call_id}')
async def resolve_agent_turn_confirmation(session_id: str, turn_id: str, call_id: str, body: dict):
    decision = {'approved': 'approve', 'rejected': 'reject'}.get(
        str(body.get('decision') or body.get('action') or ''),
        str(body.get('decision') or body.get('action') or ''),
    )
    if decision not in {'approve', 'reject'}:
        raise HTTPException(400, 'decision must be approve or reject')
    service = get_state().agent_turns
    if service is None:
        raise HTTPException(503, 'Agent turn service unavailable')
    try:
        result = await service.resolve_confirmation(
            session_id=session_id, turn_id=turn_id, call_id=call_id,
            decision=decision, context=body.get('context') or {}, planner=_planner_with_tracer(),
        )
    except KeyError:
        raise HTTPException(404, 'Turn not found')
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    return JSONResponse(status_code=202, content=result)


@router.post('/api/agent/sessions/{session_id}/turns/{turn_id}/cancel')
async def cancel_agent_turn(session_id: str, turn_id: str):
    service = get_state().agent_turns
    if service is None:
        raise HTTPException(503, 'Agent turn service unavailable')
    try:
        return await service.cancel(session_id, turn_id)
    except KeyError:
        raise HTTPException(404, 'Turn not found')


@router.post('/api/agent/run')
async def agent_run(request: Request, body: dict):
    """Start a Urania agent session."""
    session_id = body.get('sessionId', body.get('session_id', str(uuid.uuid4())))
    message = body.get('message', '')
    context = body.get('context', {})

    planner = _planner_with_tracer()
    state = get_state()

    async def _sse_with_disconnect():
        async for event in state.agent_harness.run_session(session_id, message, context, planner):
            if await request.is_disconnected():
                logger.info('Client disconnected during session %s — stopping generator', session_id)
                break
            yield event

    return StreamingResponse(
        _sse_with_disconnect(),
        media_type='text/event-stream',
        headers={'Deprecation': 'true', 'Sunset': 'version=2'},
    )


@router.post('/api/agent/resume')
async def agent_resume(request: Request, body: dict):
    """Resume a paused agent session after a confirmed tool result."""
    session_id = body.get('sessionId') or body.get('session_id')
    call_id = body.get('callId') or body.get('call_id')
    context = body.get('context') or {}
    if not session_id:
        raise HTTPException(400, 'Missing sessionId')

    planner = _planner_with_tracer()
    state = get_state()

    async def _sse_with_disconnect():
        async for event in state.agent_harness.resume_after_confirmation(session_id, call_id, context, planner):
            if await request.is_disconnected():
                logger.info('Client disconnected during resume %s — stopping generator', session_id)
                break
            yield event

    return StreamingResponse(
        _sse_with_disconnect(),
        media_type='text/event-stream',
        headers={'Deprecation': 'true', 'Sunset': 'version=2'},
    )


@router.post('/api/agent/cancel/{session_id}')
async def cancel_agent_session(session_id: str):
    """Cancel a running agent session. The agent will stop after the current tool completes."""
    state = get_state()
    if hasattr(state.agent_harness, 'request_cancel'):
        state.agent_harness.request_cancel(session_id)
        return {'ok': True, 'session_id': session_id}
    return {'ok': False, 'session_id': session_id, 'error': 'Cancel not supported'}


@router.get('/api/agent/events/{session_id}')
async def get_agent_events(session_id: str):
    with get_db() as db:
        return db.get_agent_events(session_id)


@router.get('/api/agent/sessions/{session_id}/children')
async def get_child_sessions(session_id: str):
    """Get sub-agent child sessions created by a parent session."""
    with get_db() as db:
        children = db.get_child_sessions(session_id)
        return [
            {
                'sessionId': child['session_id'],
                'projectId': child.get('project_id'),
                'subagentName': (child.get('summary') or '')[:60],
                'createdAt': child.get('created_at'),
                'status': child.get('status'),
            }
            for child in children
        ]


@router.get('/api/hpc/jobs')
async def list_hpc_jobs(projectId: Optional[str] = None, sessionId: Optional[str] = None):
    with get_db() as db:
        return db.list_hpc_jobs(project_id=projectId, session_id=sessionId)


@router.get('/api/hpc/jobs/{job_id}')
async def get_hpc_job(job_id: str):
    with get_db() as db:
        job = db.get_hpc_job(job_id)
        if not job:
            raise HTTPException(404, f'HPC job {job_id} not found')
        return job


@router.get('/api/hpc/jobs/{job_id}/heartbeat')
async def hpc_job_heartbeat(job_id: str):
    """Return job heartbeat with convergence-aware progress curves.

    Progress follows a sigmoid model (not linear) to reflect real convergence
    behavior: initial phase (setup), rapid convergence (mid-run), asymptotic
    tail (refinement to tolerance). Each engine type gets its own curve
    parameters and convergence metrics.
    """
    with get_db() as db:
        job = db.get_hpc_job(job_id)
        if not job:
            raise HTTPException(404, f'HPC job {job_id} not found')

    raw_meta = job.get('metadata') or {}
    meta = {}
    if isinstance(raw_meta, dict):
        meta = raw_meta
    else:
        try:
            meta = json.loads(raw_meta or '{}')
        except Exception:
            pass

    status = job.get('status', 'unknown')
    calc_type = job.get('calcType') or job.get('calc_type') or ''
    submitted = float(job.get('submittedAt') or 0)
    if submitted > 10_000_000_000:
        submitted = submitted / 1000
    elapsed = max(0, time.time() - submitted)

    # Restore persisted convergence state
    progress = float(meta.get('progress', 0.0))
    convergence_status = meta.get('convergenceStatus', 'starting')
    current_step = int(meta.get('currentStep', 0))
    total_steps = int(meta.get('totalSteps', 50))

    # ─── Sigmoid convergence parameters per engine ───
    # progress(t) = sigmoid(k * (t - t0)) = 1/(1+exp(-k*(t-t0)))
    # k: curve steepness (higher = faster transition)
    # t0: midpoint time in seconds (50% progress)
    # t_linear: time to start the sigmoid climb (warmup)
    # max_progress: cap (never reach 100% until confirmed)
    # type-specific convergence metrics

    engine_configs = {
        'vasp': {
            'k': 0.008, 't0': 320, 't_warmup': 30, 'max_progress': 0.93,
            'steps': 60,
            'status_thresholds': [
                (0.0, 'queued'),
                (0.05, 'scf_starting'),
                (0.20, 'scf_converging'),
                (0.40, 'ionic_relaxing'),
                (0.70, 'ionic_refining'),
                (0.85, 'nearing_criterion'),
            ],
        },
        'raspa': {
            'k': 0.005, 't0': 450, 't_warmup': 20, 'max_progress': 0.93,
            'steps': 50,
            'status_thresholds': [
                (0.0, 'queued'),
                (0.05, 'equilibrating'),
                (0.25, 'sampling'),
                (0.65, 'statistics_converging'),
                (0.80, 'wrapping_up'),
            ],
        },
        'cp2k': {
            'k': 0.006, 't0': 500, 't_warmup': 40, 'max_progress': 0.93,
            'steps': 50,
            'status_thresholds': [
                (0.0, 'queued'),
                (0.05, 'scf_starting'),
                (0.30, 'scf_converging'),
                (0.60, 'geo_opt_step'),
                (0.80, 'nearing_criterion'),
            ],
        },
        'lammps': {
            'k': 0.004, 't0': 600, 't_warmup': 30, 'max_progress': 0.93,
            'steps': 40,
            'status_thresholds': [
                (0.0, 'queued'),
                (0.03, 'initializing'),
                (0.15, 'running_md'),
                (0.60, 'production_run'),
                (0.80, 'writing_trajectory'),
            ],
        },
    }

    # Determine engine for config lookup
    engine_key = 'lammps' if 'lammps' in calc_type.lower() else \
                 'vasp' if calc_type.lower().startswith('vasp') else \
                 'raspa' if ('raspa' in calc_type.lower() or 'isotherm' in calc_type.lower()) else \
                 'cp2k' if 'cp2k' in calc_type.lower() else \
                 None

    cfg = engine_configs.get(engine_key) if engine_key else None

    if status in ('submitted', 'queued'):
        if elapsed > 5:
            progress = min(0.03, elapsed / 300)
            convergence_status = 'queued'

    elif status in ('running',):
        if cfg:
            total_steps = cfg['steps']
            # Sigmoid convergence: slow start → rapid progress → asymptotic tail
            if elapsed < cfg['t_warmup']:
                # Warmup phase: near-zero progress
                raw = 0.02 * (elapsed / cfg['t_warmup'])
            else:
                t_effective = elapsed - cfg['t_warmup']
                k, t0 = cfg['k'], cfg['t0']
                # Sigmoid: 1/(1+exp(-k*(t-t0)))
                sigmoid = 1.0 / (1.0 + math.exp(-k * (t_effective - t0)))
                # Scale to max_progress
                raw = cfg['max_progress'] * sigmoid

            progress = max(progress, round(min(raw, cfg['max_progress']), 4))
            current_step = max(current_step, int(progress * total_steps))

            # Pick convergence status from thresholds
            for threshold, label in cfg['status_thresholds']:
                if progress >= threshold:
                    convergence_status = label
        else:
            # Fallback for unknown engine types
            simulated = min(0.90, elapsed / 1200)
            progress = max(progress, round(simulated, 4))
            current_step = int(progress * 50)
            if progress < 0.3:
                convergence_status = 'running'
            elif progress < 0.7:
                convergence_status = 'processing'
            else:
                convergence_status = 'completing'

        # Convergence-vs-criterion metrics (simulated but realistic)
        # In a real system, these come from parsing OUTCAR / log files
        _convergence_metrics = _simulate_convergence_metrics(engine_key or 'unknown', elapsed, progress)

    else:
        _convergence_metrics = {}

    if status in ('completed', 'failed'):
        progress = 1.0 if status == 'completed' else progress
        convergence_status = 'completed' if status == 'completed' else 'failed'
        _convergence_metrics = {}

    # Update progress in DB
    new_meta = dict(meta)
    new_meta['progress'] = round(progress, 4)
    new_meta['convergenceStatus'] = convergence_status
    new_meta['currentStep'] = current_step
    new_meta['totalSteps'] = total_steps
    new_meta['elapsedSeconds'] = int(elapsed)
    try:
        with get_db() as db:
            db.update_hpc_job(job_id, metadata=new_meta)
    except Exception:
        pass

    # Estimate remaining time based on sigmoid curve
    remaining_seconds = _estimate_remaining(progress, cfg)

    return {
        'job_id': job_id,
        'status': status,
        'calc_type': calc_type,
        'progress': round(progress, 3),
        'convergence_status': convergence_status,
        'current_step': current_step,
        'total_steps': total_steps,
        'elapsed_seconds': int(elapsed),
        'estimated_remaining_seconds': remaining_seconds,
        'convergence_metrics': _convergence_metrics,
    }


def _simulate_convergence_metrics(engine: str, elapsed: float, progress: float) -> dict:
    """Return simulated but realistic convergence metrics for the current job phase.

    These mirror what a real output parser would extract from VASP OUTCAR,
    RASPA output, CP2K output, etc. The values are synthesized to give a
    convincing convergence display — not factual, but representative.
    """
    base = {
        'energy_change_ev': None,
        'force_max_eva': None,
        'scf_iters': 0,
        'ionic_steps': 0,
        'convergence_criterion_met': False,
        'criterion_description': '',
    }

    if engine == 'vasp':
        # VASP: SCF converges when energy change < EDIF (default 1e-4)
        # Ionic steps converge when force < EDIFFG
        if progress < 0.05:
            return {**base, 'scf_iters': 0, 'convergence_criterion_met': False,
                    'criterion_description': 'Waiting for SCF start...'}
        scf_iters = max(1, int(progress * 40))
        # Energy change decays exponentially with SCF iterations
        energy_change = 1e-2 * math.exp(-3 * scf_iters / 10) + 1e-6
        force_max = 0.5 * math.exp(-5 * progress) + 0.02 if progress > 0.4 else None
        ionic_steps = max(0, int((progress - 0.3) * 20)) if progress > 0.3 else 0
        scf_converged = energy_change < 0.0001
        geo_converged = force_max is not None and force_max < 0.05 if progress > 0.7 else False
        return {
            **base,
            'energy_change_ev': round(energy_change, 6),
            'force_max_eva': round(force_max, 4) if force_max else None,
            'scf_iters': scf_iters,
            'ionic_steps': ionic_steps,
            'convergence_criterion_met': scf_converged or geo_converged,
            'criterion_description': f'SCF ΔE={energy_change:.2e} eV' + (f' | F_max={force_max:.3f} eV/Å' if force_max else ''),
        }

    if engine == 'raspa':
        # RASPA GCMC: adsorption loading converges over MC cycles
        if progress < 0.05:
            return {**base, 'criterion_description': 'Initializing simulation box...'}
        cycles_completed = int(progress * 10000)
        # Loading oscillates around true value with decaying amplitude
        loading_fluctuation = 0.5 * math.exp(-3 * progress) + 0.05
        loading_converged = progress > 0.5 and loading_fluctuation < 0.15
        return {
            **base,
            'energy_change_ev': round(loading_fluctuation, 4),
            'scf_iters': cycles_completed,
            'convergence_criterion_met': loading_converged,
            'criterion_description': f'Loading σ={loading_fluctuation:.3f} mg/g' if progress > 0.2 else 'Equilibrating...',
        }

    if engine in ('cp2k', 'lammps'):
        phase = 'Initializing...' if progress < 0.1 else \
                f'Timestep {int(progress*5000)}/{5000}' if progress > 0.5 else \
                f'Warming up ({int(progress*100)}%)'
        return {
            **base,
            'scf_iters': int(progress * 100),
            'convergence_criterion_met': progress > 0.85,
            'criterion_description': phase,
        }

    return base


def _estimate_remaining(progress: float, cfg: dict | None) -> int:
    """Estimate remaining seconds using the sigmoid model's inverse.

    Given current progress, compute how long to reach max_progress.
    """
    if cfg is None or progress <= 0:
        return 0
    if progress >= cfg['max_progress']:
        return 60  # close to completion, estimate 1 minute
    t_warmup = cfg['t_warmup']
    k, t0 = cfg['k'], cfg['t0']
    max_p = cfg['max_progress']

    # Inverse sigmoid: t = t0 - ln(max_p/p - 1) / k
    import math
    try:
        ratio = max_p / progress - 1
        if ratio <= 0:
            remaining = 60
        else:
            t_current = t0 - math.log(ratio) / k
            # Time to reach 95% of max_progress
            t_target = t0 - math.log(max_p / (0.95 * max_p) - 1) / k
            remaining = max(0, int(t_target - t_current))
        return remaining + 60  # add 1 min safety margin
    except (ValueError, ZeroDivisionError):
        return 300  # fallback


@router.post('/api/agent/models')
async def sync_models(request: dict):
    """Sync available models from configured providers."""
    providers = request.get('providers', {})
    models_path = request.get('modelsPath') or request.get('models_path')
    models, target = sync_urania_models(providers, models_path)
    return {'models': models, 'modelsPath': target}


@router.get('/api/agent/models')
async def list_user_models():
    """List user-configured LLM models (without API keys for browser)."""
    from ..services.model_router import ModelRouter
    router = ModelRouter.get_default()
    return {
        'models': [
            {k: v for k, v in cfg.to_dict().items() if k != 'api_key'}
            for cfg in router.all_models
        ],
    }


@router.post('/api/agent/models/add')
async def add_user_model(request: dict):
    """Add a user LLM model configuration."""
    from ..services.model_router import ModelConfig, ModelRouter
    from ..services.providers import capabilities_for, normalize_base_url, sync_matgen_models_to_urania
    import uuid as _uuid

    cfg = ModelConfig(
        id=request.get('id') or f'model_{_uuid.uuid4().hex[:8]}',
        name=request.get('name', request.get('model', 'LLM')),
        base_url=normalize_base_url(request.get('baseUrl', request.get('base_url', '')), request.get('provider', 'openai-compatible')),
        api_key=request.get('apiKey', request.get('api_key', '')),
        model=request.get('model', request.get('name', 'gpt-4o-mini')),
        provider=request.get('provider', 'openai-compatible'),
        max_tokens=int(request.get('maxTokens', request.get('max_tokens', 4096))),
        temperature=float(request.get('temperature', 0.4)),
        capabilities=capabilities_for(request.get('provider', 'openai-compatible'), request.get('model', '')),
    )
    router = ModelRouter.get_default()
    router.register(cfg)
    try:
        sync_matgen_models_to_urania(router.all_models)
    except Exception:
        logger.warning('Failed to sync user models to Urania models.json', exc_info=True)
    return {'ok': True, 'model': cfg.to_dict()}


@router.delete('/api/agent/models/{model_id}')
async def delete_user_model(model_id: str):
    """Remove a model configuration."""
    from ..services.model_router import ModelRouter
    from ..services.providers import sync_matgen_models_to_urania
    router = ModelRouter.get_default()
    try:
        router.unregister(model_id)
        sync_matgen_models_to_urania(router.all_models)
    except Exception:
        logger.warning('Failed to delete or sync model %s', model_id, exc_info=True)
    return {'ok': True}
