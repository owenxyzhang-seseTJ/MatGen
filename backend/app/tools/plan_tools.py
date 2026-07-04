"""Arbor-style plan tools for the MatGen agent harness."""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from . import BaseTool, RiskInfo, ToolResult
from ..services.plan_runtime import PlanRuntime


def _runtime() -> PlanRuntime:
    return PlanRuntime(Path(os.environ.get('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data')))


class DecomposePlanTool(BaseTool):
    name = 'decompose_plan'
    description = 'Analyze a computation request and break it into structured plan steps with hypotheses, observables, and success criteria for each step.'
    schema_ = {
        'type': 'object',
        'properties': {
            'goal': {'type': 'string', 'description': 'The overall goal of the computation plan.'},
            'project_id': {'type': 'string'},
            'structure_id': {'type': 'string'},
            'session_id': {'type': 'string'},
            'plan_type': {'type': 'string', 'enum': ['raspa_isotherm', 'vasp_adsorption', 'cif_edit', 'ssh_deployment', 'general_computation'], 'default': 'general_computation'},
            'steps': {
                'type': 'array',
                'items': {
                    'type': 'object',
                    'properties': {
                        'title': {'type': 'string'},
                        'mechanism': {'type': 'string', 'description': 'How this step works'},
                        'hypothesis': {'type': 'string', 'description': 'What we expect to happen'},
                        'observable': {'type': 'string', 'description': 'Measurable outcome'},
                        'conflicts': {'type': 'string', 'description': 'Known risks or parameter gaps'},
                    },
                },
                'description': 'Array of structured plan steps. Each step should be a concrete action (read a structure, build an input, run a simulation, parse output) with clear hypotheses.',
            },
        },
        'required': ['goal', 'steps'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(
            risk_level='safe',
            requires_confirmation=True,
            description='Generate a structured computation plan. Review the plan steps before approving execution.',
        )

    async def execute(self, params: dict) -> ToolResult:
        result = _runtime().create_plan({
            'projectId': params.get('projectId') or params.get('project_id') or 'default',
            'structureId': params.get('structureId') or params.get('structure_id') or '',
            'sessionId': params.get('sessionId') or params.get('session_id') or '',
            'goal': params.get('goal', 'Computation plan'),
            'planType': params.get('planType') or params.get('plan_type') or 'general_computation',
            'metric': params.get('metric') or 'step completion rate',
            'steps': params.get('steps', []),
        })
        return ToolResult(data=result, artifact={
            'id': str(uuid.uuid4()),
            'name': f'{result.get("planId")}.plan.json',
            'type': 'plan',
            'size': len(json.dumps(result, ensure_ascii=False).encode()),
            'path': f'/projects/{result.get("projectId")}/plans/{result.get("planId")}/plan.json',
            'modifiedAt': result.get('updatedAt'),
            'content': json.dumps(result, ensure_ascii=False, indent=2),
        })


class RecordPlanStepTool(BaseTool):
    name = 'record_plan_step'
    description = 'Record the result of a single plan step. Use this to update step status, capture evidence and artifacts, and track plan progress.'
    schema_ = {
        'type': 'object',
        'properties': {
            'plan_id': {'type': 'string'},
            'step_id': {'type': 'string'},
            'status': {'type': 'string', 'enum': ['pending', 'running', 'completed', 'validated', 'failed', 'skipped']},
            'score': {'type': 'number'},
            'evidence': {'type': 'object'},
            'artifact_ids': {'type': 'array', 'items': {'type': 'string'}},
        },
        'required': ['plan_id', 'step_id', 'status'],
    }

    async def execute(self, params: dict) -> ToolResult:
        plan_id = params.get('planId') or params.get('plan_id')
        step_id = params.get('stepId') or params.get('step_id')
        if not plan_id or not step_id:
            raise RuntimeError('plan_id and step_id are required')
        plan = _runtime().update_step(plan_id, step_id, {
            'status': params.get('status'),
            'score': params.get('score'),
            'evidence': params.get('evidence') or {},
            'artifactIds': params.get('artifactIds') or params.get('artifact_ids') or [],
        })
        return ToolResult(data=plan)


class BackpropagatePlanTool(BaseTool):
    name = 'backpropagate_plan'
    description = 'After a plan completes, save success/failure insights as procedural project memory for future planner sessions. Use this once at the end of a plan execution to persist learnings.'
    schema_ = {
        'type': 'object',
        'properties': {
            'plan_id': {'type': 'string'},
            'insight': {'type': 'string', 'description': 'Optional custom insight text. If omitted, an auto-summary is generated.'},
        },
        'required': ['plan_id'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo(
            risk_level='safe',
            requires_confirmation=False,
            description='Persist plan execution insights into project memory for future agent sessions.',
        )

    async def execute(self, params: dict) -> ToolResult:
        plan_id = params.get('planId') or params.get('plan_id')
        if not plan_id:
            raise RuntimeError('plan_id is required')
        result = _runtime().backpropagate(plan_id, params.get('insight'))
        return ToolResult(data=result)


class ListProjectPlansTool(BaseTool):
    name = 'list_project_plans'
    description = 'List all saved plans for a project, including their status and type.'
    schema_ = {
        'type': 'object',
        'properties': {
            'project_id': {'type': 'string'},
            'limit': {'type': 'integer', 'default': 10},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('projectId') or params.get('project_id') or 'default'
        plans = _runtime().list_project_plans(project_id, params.get('limit', 10))
        return ToolResult(data=plans)


class GetPlanTool(BaseTool):
    name = 'get_plan'
    description = 'Get a detailed plan bundle with all steps, experiments, and current status.'
    schema_ = {
        'type': 'object',
        'properties': {
            'plan_id': {'type': 'string'},
        },
        'required': ['plan_id'],
    }

    async def execute(self, params: dict) -> ToolResult:
        plan_id = params.get('planId') or params.get('plan_id')
        if not plan_id:
            raise RuntimeError('plan_id is required')
        bundle = _runtime().get_plan_bundle(plan_id)
        return ToolResult(data=bundle)
