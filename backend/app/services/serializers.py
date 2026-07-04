"""Shared serialization helpers for frontend-facing structure/project shapes."""
from __future__ import annotations

import json
import time
from typing import Any


def _json_fallback(value: Any, fallback: Any = None) -> Any:
    if value is None:
        return fallback
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except Exception:
        return fallback


def frontend_structure(structure: dict) -> dict:
    """Return a camelCase structure shape for the renderer."""
    metadata = structure.get('metadata') or {}
    if isinstance(metadata, str):
        metadata = _json_fallback(metadata, {})
    return {
        'structureId': structure.get('structureId') or structure.get('structure_id'),
        'projectId': structure.get('projectId') or structure.get('project_id', 'default'),
        'name': structure.get('name', 'structure'),
        'version': structure.get('version', 1),
        'sourceFormat': structure.get('sourceFormat') or structure.get('source_format') or metadata.get('sourceFormat', 'unknown'),
        'sourceText': structure.get('sourceText') or structure.get('source_text'),
        'lattice': structure.get('lattice'),
        'atoms': structure.get('atoms') or [],
        'bonds': structure.get('bonds') or [],
        'metadata': metadata,
    }


def strip_structure_source_text(structure: dict) -> dict:
    """Return a lightweight structure payload for startup/list APIs."""
    slim = dict(structure)
    slim.pop('sourceText', None)
    metadata = dict(slim.get('metadata') or {})
    metadata.pop('sourceText', None)
    slim['metadata'] = metadata
    return slim


def frontend_project(project: dict) -> dict:
    """Return a camelCase project shape for the renderer."""
    metadata = project.get('metadata') or {}
    if isinstance(metadata, str):
        metadata = _json_fallback(metadata, {})
    now = int(time.time() * 1000)
    return {
        'projectId': project.get('projectId') or project.get('id') or project.get('project_id'),
        'name': project.get('name', 'Untitled Project'),
        'createdAt': project.get('createdAt') or project.get('created_at') or now,
        'updatedAt': project.get('updatedAt') or project.get('updated_at') or project.get('created_at') or now,
        'metadata': metadata,
    }
