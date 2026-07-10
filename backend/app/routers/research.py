"""Arbor-inspired Research Mode routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException

from ..services.research_runtime import ResearchRuntime
from .state import get_state

router = APIRouter()


def _runtime() -> ResearchRuntime:
    return ResearchRuntime(get_state().data_dir)


@router.post('/api/research/runs')
async def create_research_run(request: dict):
    try:
        return _runtime().create_run(request or {})
    except Exception as exc:
        raise HTTPException(500, f'Failed to create research run: {exc}')


@router.get('/api/research/runs/{run_id}')
async def get_research_run(run_id: str):
    try:
        bundle = _runtime().get_run_bundle(run_id)
        return {'run': bundle['run'], 'experiments': bundle['experiments'], 'memories': bundle['memories']}
    except KeyError:
        raise HTTPException(404, f'Research run {run_id} not found')


@router.get('/api/research/runs/{run_id}/tree')
async def get_research_tree(run_id: str):
    try:
        bundle = _runtime().get_run_bundle(run_id)
        return bundle
    except KeyError:
        raise HTTPException(404, f'Research run {run_id} not found')


@router.post('/api/research/runs/{run_id}/cycle')
async def run_research_cycle(run_id: str):
    try:
        return _runtime().cycle(run_id)
    except KeyError:
        raise HTTPException(404, f'Research run {run_id} not found')
    except Exception as exc:
        raise HTTPException(500, f'Research cycle failed: {exc}')


@router.post('/api/research/runs/{run_id}/ideas/{node_id}/dispatch')
async def dispatch_research_node(run_id: str, node_id: str, request: Optional[dict] = None):
    try:
        return _runtime().dispatch(run_id, node_id, request or {})
    except KeyError:
        raise HTTPException(404, f'Research node {node_id} not found')
    except Exception as exc:
        raise HTTPException(500, f'Research dispatch failed: {exc}')


@router.post('/api/research/runs/{run_id}/report')
async def generate_research_report(run_id: str):
    try:
        return _runtime().report(run_id)
    except KeyError:
        raise HTTPException(404, f'Research run {run_id} not found')
    except Exception as exc:
        raise HTTPException(500, f'Research report failed: {exc}')


@router.post('/api/research/runs/{run_id}/complete')
async def complete_research_run(run_id: str):
    try:
        return _runtime().complete(run_id)
    except KeyError:
        raise HTTPException(404, f'Research run {run_id} not found')
    except ValueError as exc:
        raise HTTPException(409, str(exc))
