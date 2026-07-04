"""Session recovery, messages, tool-calls, and artifacts routes."""
from __future__ import annotations

import json
import time
import uuid

from fastapi import APIRouter, HTTPException

from ..db import get_db

router = APIRouter()


def _json_loads(value, fallback=None):
    if value is None:
        return fallback
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except Exception:
        return fallback


@router.get('/api/sessions/{project_id}')
async def get_sessions(project_id: str):
    """Get all agent sessions for a project (for session recovery)."""
    with get_db() as db:
        sessions = db.get_project_sessions(project_id)
        result = []
        for s in sessions:
            item = dict(s)
            item['title'] = item.get('summary') or f'\u5bf9\u8bdd {item.get("created_at", 0)}'
            result.append(item)
        return result


@router.post('/api/sessions')
async def create_session(request: dict):
    """Create a new empty agent session within a project."""
    project_id = request.get('projectId') or request.get('project_id')
    if not project_id:
        raise HTTPException(400, 'projectId is required')
    title = request.get('title') or request.get('summary') or '\u65b0\u5bf9\u8bdd'
    session_id = f'sess-{int(time.time() * 1000)}-{uuid.uuid4().hex[:8]}'
    with get_db() as db:
        db.create_session(session_id, project_id, title=title)
    return {
        'sessionId': session_id,
        'projectId': project_id,
        'title': title,
        'createdAt': int(time.time() * 1000),
        'updatedAt': int(time.time() * 1000),
        'status': 'active',
        'messageCount': 0,
    }


@router.delete('/api/sessions/{session_id}')
async def delete_session(session_id: str):
    """Delete an agent session and its messages."""
    with get_db() as db:
        existing = db.get_session(session_id)
        if not existing:
            raise HTTPException(404, f'Session {session_id} not found')
        db.conn.execute('DELETE FROM artifacts WHERE call_id IN (SELECT call_id FROM tool_calls WHERE session_id = ?)', (session_id,))
        db.conn.execute('DELETE FROM messages WHERE session_id = ?', (session_id,))
        db.conn.execute('DELETE FROM tool_calls WHERE session_id = ?', (session_id,))
        db.conn.execute('DELETE FROM workflow_events WHERE workflow_id = ?', (session_id,))
        db.conn.execute('DELETE FROM agent_events WHERE session_id = ?', (session_id,))
        db.conn.execute('DELETE FROM session_summaries WHERE session_id = ?', (session_id,))
        db.conn.execute('DELETE FROM agent_workflow_state WHERE session_id = ?', (session_id,))
        db.conn.execute('DELETE FROM pending_confirmations WHERE session_id = ?', (session_id,))
        db.conn.execute('DELETE FROM agent_sessions WHERE session_id = ?', (session_id,))
        db.conn.commit()
    return {'ok': True}


@router.get('/api/sessions/{session_id}/checkpoints')
async def list_session_checkpoints(session_id: str):
    """List all checkpoints for a session (for recovery)."""
    with get_db() as db:
        return db.list_checkpoints(session_id)


@router.get('/api/sessions/{session_id}/checkpoints/{step}')
async def get_session_checkpoint(session_id: str, step: int):
    """Get a specific checkpoint by step number."""
    with get_db() as db:
        ck = db.get_checkpoint(session_id, step)
        if not ck:
            raise HTTPException(404, f'Checkpoint step {step} not found for session {session_id}')
        return ck


@router.get('/api/sessions/{session_id}/messages')
async def get_session_messages(session_id: str):
    """Get all messages for a specific agent session."""
    with get_db() as db:
        return db.get_session_messages(session_id)


@router.get('/api/sessions/{session_id}/tool-calls')
async def get_session_tool_calls(session_id: str):
    """Get tool call history for a specific agent session."""
    with get_db() as db:
        rows = db.get_tool_calls(session_id)
        out = []
        for row in rows:
            try:
                params = _json_loads(row.get('params'), {})
            except Exception:
                params = {}
            try:
                result = _json_loads(row.get('result'), row.get('result'))
            except Exception:
                result = row.get('result')
            out.append({
                'callId': row.get('call_id'),
                'toolName': row.get('tool_name'),
                'params': params,
                'status': row.get('status'),
                'result': result,
                'error': row.get('error'),
                'artifactId': row.get('artifact_id'),
                'riskLevel': row.get('risk_level'),
                'requiresConfirmation': bool(row.get('requires_confirmation')),
                'durationMs': row.get('duration_ms'),
                'startedAt': row.get('started_at'),
                'completedAt': row.get('completed_at'),
            })
        return out


@router.get('/api/sessions/{session_id}/workflow-events')
async def get_session_workflow_events(session_id: str):
    """Get workflow events for a specific agent session."""
    with get_db() as db:
        rows = db.get_session_workflow_events(session_id)
        return [{
            'eventId': row.get('event_id'),
            'workflowId': row.get('workflow_id'),
            'stepId': row.get('step_id'),
            'stepName': row.get('step_name'),
            'status': row.get('status'),
            'progress': row.get('progress'),
            'detail': row.get('detail'),
            'createdAt': row.get('created_at'),
        } for row in rows]


@router.get('/api/sessions/{session_id}/artifacts')
async def get_session_artifacts(session_id: str):
    """Get generated artifacts for a specific agent session."""
    with get_db() as db:
        rows = db.get_session_artifacts(session_id)
        return [{
            'id': row.get('artifact_id'),
            'name': row.get('name'),
            'type': row.get('type'),
            'size': row.get('size'),
            'path': row.get('path'),
            'content': row.get('content'),
            'modifiedAt': row.get('modified_at'),
        } for row in rows]
