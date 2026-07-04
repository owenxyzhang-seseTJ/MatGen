"""Research Mode tools exposed to the agent harness."""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from . import BaseTool, RiskInfo, ToolResult
from ..services.research_runtime import ResearchRuntime


def _runtime() -> ResearchRuntime:
    return ResearchRuntime(Path(os.environ.get('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data')))


class CreateResearchRunTool(BaseTool):
    name = 'create_research_run'
    description = 'Create an Arbor-style Research Mode run and persist its contract into project memory.'
    schema_ = {
        'type': 'object',
        'properties': {
            'project_id': {'type': 'string'},
            'structure_id': {'type': 'string'},
            'session_id': {'type': 'string'},
            'objective': {'type': 'string'},
            'metric': {'type': 'string'},
            'research_mode': {'type': 'string', 'enum': ['smoke', 'interactive', 'real'], 'default': 'smoke'},
            'budget': {'type': 'object'},
            'validation_policy': {'type': 'object'},
        },
        'required': ['objective'],
    }

    async def execute(self, params: dict) -> ToolResult:
        payload = {
            'projectId': params.get('projectId') or params.get('project_id') or 'default',
            'structureId': params.get('structureId') or params.get('structure_id') or '',
            'sessionId': params.get('sessionId') or params.get('session_id') or '',
            'objective': params.get('objective') or 'Materials computation research run',
            'metric': params.get('metric') or 'validated workflow quality',
            'researchMode': params.get('researchMode') or params.get('research_mode') or 'smoke',
            'budget': params.get('budget'),
            'validationPolicy': params.get('validationPolicy') or params.get('validation_policy'),
        }
        result = _runtime().create_run(payload)
        return ToolResult(data=result, artifact={
            'id': str(uuid.uuid4()),
            'name': f"{result['run']['runId']}.research_contract.json",
            'type': 'research_contract',
            'size': len(json.dumps(result, ensure_ascii=False).encode()),
            'path': f"/projects/{payload['projectId']}/research/{result['run']['runId']}/contract.json",
            'modifiedAt': result['run'].get('updatedAt'),
            'content': json.dumps(result, ensure_ascii=False, indent=2),
        })


class RunResearchCycleTool(BaseTool):
    name = 'run_research_cycle'
    description = 'Generate the next Idea Tree hypotheses for an existing Research Mode run and save them to project memory.'
    schema_ = {
        'type': 'object',
        'properties': {
            'research_run_id': {'type': 'string'},
            'run_id': {'type': 'string'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        run_id = params.get('researchRunId') or params.get('research_run_id') or params.get('run_id')
        if not run_id:
            raise RuntimeError('research_run_id is required')
        result = _runtime().cycle(run_id)
        return ToolResult(data=result)


class DispatchResearchNodeTool(BaseTool):
    name = 'dispatch_research_node'
    description = 'Record validation evidence for a Research Mode Idea Tree node and write positive or negative insight memory.'
    schema_ = {
        'type': 'object',
        'properties': {
            'research_run_id': {'type': 'string'},
            'run_id': {'type': 'string'},
            'node_id': {'type': 'string'},
            'status': {'type': 'string', 'description': 'Use running/pending when evidence is not ready; failed/error for negative evidence.'},
            'success': {'type': 'boolean'},
            'score': {'type': 'number'},
            'insight': {'type': 'string'},
            'artifact_ids': {'type': 'array', 'items': {'type': 'string'}},
            'metrics': {'type': 'object'},
            'error': {'type': 'string'},
        },
        'required': ['node_id'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(
            risk_level='safe',
            requires_confirmation=False,
            description='Record research evidence and update project memory. This does not run a real calculation.',
        )

    async def execute(self, params: dict) -> ToolResult:
        run_id = params.get('researchRunId') or params.get('research_run_id') or params.get('run_id')
        node_id = params.get('nodeId') or params.get('node_id')
        if not run_id or not node_id:
            raise RuntimeError('research_run_id and node_id are required')
        payload = {
            'score': params.get('score'),
            'insight': params.get('insight'),
            'artifactIds': params.get('artifactIds') or params.get('artifact_ids') or [],
            'metrics': params.get('metrics') or {},
            'error': params.get('error') or '',
        }
        if 'success' in params:
            payload['success'] = params.get('success')
        if params.get('status'):
            payload['status'] = params.get('status')
        result = _runtime().dispatch(run_id, node_id, payload)
        return ToolResult(data=result)


class GenerateResearchReportTool(BaseTool):
    name = 'generate_research_report'
    description = 'Generate a Research Mode report artifact and save its final summary into long-term project memory.'
    schema_ = {
        'type': 'object',
        'properties': {
            'research_run_id': {'type': 'string'},
            'run_id': {'type': 'string'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        run_id = params.get('researchRunId') or params.get('research_run_id') or params.get('run_id')
        if not run_id:
            raise RuntimeError('research_run_id is required')
        result = _runtime().report(run_id)
        return ToolResult(data=result, artifact=result.get('artifact'))
