"""DispatchSubAgentTool — orchestrator calls this to delegate a sub-task to a focused sub-agent."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from . import BaseTool, RiskInfo, ToolResult
from ..services.subagent import SUB_AGENT_REGISTRY
from ..services.urania_planner import SubAgentResultEvent

logger = logging.getLogger(__name__)

_SPEC_NAMES = sorted(SUB_AGENT_REGISTRY.keys())
_HIGH_RISK_AGENTS = {'hpc-operator'}


class DispatchSubAgentTool(BaseTool):
    name = 'dispatch_subagent'
    description = (
        'Dispatch a specialized sub-agent to handle a focused sub-task. '
        'The sub-agent runs with constrained tools and a focused system prompt. '
        'Available sub-agents: ' + ', '.join(_SPEC_NAMES) + '. '
        'Returns the sub-agent\'s structured result including summary and artifacts.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'subagent': {
                'type': 'string',
                'enum': _SPEC_NAMES,
                'description': 'Which sub-agent to dispatch.',
            },
            'task': {
                'type': 'string',
                'description': 'Clear, specific task description for the sub-agent. Include the structure ID, project ID, or any relevant context needed.',
            },
        },
        'required': ['subagent', 'task'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        name = params.get('subagent', '?')
        description = f'Dispatch {name} sub-agent: {params.get("task", "?")[:100]}'
        if name in _HIGH_RISK_AGENTS:
            return RiskInfo('high', True, description)
        return RiskInfo('medium', True, description)

    async def execute(self, params: dict) -> ToolResult:
        from ..services.subagent.runner import SubAgentRunner

        spec_name = params.get('subagent', '')
        task = params.get('task', '')
        if not spec_name or not task:
            raise ValueError('subagent and task are required')

        harness = params.get('_harness')
        if not harness:
            raise RuntimeError('DispatchSubAgentTool requires _harness in params')

        parent_session_id = params.get('session_id') or params.get('sessionId') or ''
        parent_project_id = params.get('project_id') or 'default'
        parent_context = params.get('_context') or {}

        runner = SubAgentRunner(harness, harness.data_dir)
        result_event = None
        async for event in runner.run(
            spec_name=spec_name,
            task=task,
            parent_session_id=parent_session_id,
            parent_project_id=parent_project_id,
            parent_context=parent_context,
        ):
            if isinstance(event, SubAgentResultEvent):
                result_event = event

        if result_event and result_event.result:
            return ToolResult(data=result_event.result)
        return ToolResult(data={
            'subagent': spec_name,
            'success': False,
            'summary': f'Sub-agent {spec_name} did not return a result',
            'events': [],
            'artifacts': [],
            'error': 'No SubAgentResultEvent received',
        })
