"""Sub-agent dispatch tool for the MatGen agent harness."""

from __future__ import annotations

import json
import logging
import time
import uuid
from pathlib import Path
from typing import Any

from . import list_specs
from ..urania_planner import (
    SubAgentResultEvent,
    ErrorEvent,
    ToolResultEvent,
)
from ...tools import BaseTool, RiskInfo, ToolResult

logger = logging.getLogger(__name__)


def _spec_names() -> list[str]:
    try:
        specs = list_specs()
        return [s['name'] for s in specs]
    except Exception:
        return ['literature-researcher', 'vasp-preparer', 'raspa-preparer',
                'cif-editor', 'crystal-builder', 'slab-builder',
                'interface-builder', 'hpc-operator', 'results-analyzer']


class DispatchSubAgentTool(BaseTool):
    name = 'dispatch_subagent'
    description = (
        'Dispatch a focused sub-agent to handle a specific sub-task. '
        'Sub-agents have constrained tool sets and run in a child session. '
        'Available types: ' + ', '.join(_spec_names()) + '. '
        'The sub-agent returns structured results with summary, artifacts, and events.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'type': {
                'type': 'string',
                'enum': _spec_names(),
                'description': 'Sub-agent type (e.g. vasp-preparer, literature-researcher, cif-editor)',
            },
            'task': {'type': 'string', 'description': 'Detailed task description for the sub-agent'},
        },
        'required': ['type', 'task'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('medium', True,
                        f'Dispatch sub-agent {params.get("type", "?")} for: {params.get("task", "")[:60]}')

    async def execute(self, params: dict) -> ToolResult:
        spec_name = params.get('type') or params.get('toolName') or params.get('tool_name', '')
        task = params.get('task', '')
        if not spec_name or not task:
            raise ValueError('Both "type" and "task" are required')

        # Lazy import to avoid circular import chains
        from .runner import SubAgentRunner
        from ...routers.state import get_state

        state = get_state()
        if not state.agent_harness:
            raise RuntimeError('Agent harness not available')

        data_dir = state.data_dir or Path.home() / '.matgen' / 'data'
        runner = SubAgentRunner(state.agent_harness, data_dir)
        project_id = params.get('project_id', params.get('projectId', 'default'))
        session_id = params.get('session_id', params.get('sessionId', ''))

        async for event in runner.run(
            spec_name=spec_name, task=task,
            parent_session_id=session_id or f'sub-{uuid.uuid4().hex[:12]}',
            parent_project_id=project_id,
            parent_context=params.get('context', {}),
            call_id=params.get('callId') or params.get('call_id') or uuid.uuid4().hex[:12],
        ):
            if isinstance(event, SubAgentResultEvent):
                result_data = event.result or {}
                return ToolResult(data=result_data, artifact={
                    'id': f'subagent-{event.subagent_name}-{uuid.uuid4().hex[:8]}',
                    'name': f'subagent_{event.subagent_name}_result.json',
                    'type': 'subagent_result',
                    'size': len(json.dumps(result_data, ensure_ascii=False).encode()),
                    'path': f'/subagents/{event.subagent_name}/{uuid.uuid4().hex[:8]}/result.json',
                    'modifiedAt': int(time.time() * 1000),
                    'content': json.dumps(result_data, ensure_ascii=False, indent=2),
                })
            if isinstance(event, ToolResultEvent):
                if event.error or event.status != 'completed':
                    return ToolResult(data={'success': False, 'error': event.error or event.status})
                if event.artifact:
                    return ToolResult(data=event.result or {}, artifact=event.artifact)

        return ToolResult(data={'success': False, 'error': 'Sub-agent returned no result'})
