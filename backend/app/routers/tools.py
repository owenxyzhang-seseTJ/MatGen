"""Tool schema and execution routes."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from .state import get_state

router = APIRouter()


@router.get('/api/tools/schema')
async def get_tool_schemas():
    """Return all available tool schemas for Urania to use."""
    registry = get_state().tool_registry
    return {
        'tools': registry.list_schemas(),
        'count': len(registry.list_tools()),
    }


@router.get('/api/tools/{tool_name}/schema')
async def get_tool_schema(tool_name: str):
    """Get schema for a single tool."""
    tool = get_state().tool_registry.get(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f'Tool "{tool_name}" not found')
    return tool.schema()


@router.post('/api/tools/execute')
async def execute_tool(request: dict):
    """Execute a tool call from Urania."""
    tool_name = request.get('tool_name') or request.get('toolName')
    call_id = request.get('call_id') or request.get('callId') or str(uuid.uuid4())
    params = request.get('params')
    if params is None:
        params = request.get('parameters')
    if params is None:
        params = request.get('arguments')
    params = params or {}
    context = request.get('context') or {}
    session_id = (
        request.get('session_id')
        or request.get('sessionId')
        or context.get('sessionId')
        or context.get('session_id')
        or params.get('session_id')
    )

    if not tool_name:
        raise HTTPException(400, 'Missing tool_name')

    agent_harness = get_state().agent_harness

    async def event_stream():
        async for event in agent_harness.execute_tool_events(
            session_id=session_id or f'tool-{uuid.uuid4()}',
            tool_name=tool_name,
            call_id=call_id,
            params=params,
            context=context,
        ):
            yield event.to_sse()

    return StreamingResponse(event_stream(), media_type='text/event-stream')


@router.post('/api/tools/confirm')
async def confirm_tool(request: dict):
    """Approve or reject a pending tool confirmation."""
    call_id = request.get('call_id') or request.get('callId')
    action = request.get('action')
    if action == 'approved':
        action = 'approve'
    elif action == 'rejected':
        action = 'reject'

    if not call_id or action not in ('approve', 'reject'):
        raise HTTPException(400, 'Need call_id and action (approve/reject)')

    try:
        result = await get_state().agent_harness.confirm_tool(call_id, action)
        return JSONResponse(
            content=result,
            headers={'Deprecation': 'true', 'Sunset': 'version=2'},
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except KeyError as exc:
        raise HTTPException(404, str(exc))
    except PermissionError as exc:
        raise HTTPException(403, str(exc))
    except TimeoutError as exc:
        raise HTTPException(410, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
