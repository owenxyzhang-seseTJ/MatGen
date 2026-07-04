"""Arbor-inspired Plan Runtime for MatGen agent harness.

The /plan skill follows Arbor's core cycle:
  1. Contract — define the goal, metric, constraints
  2. Decompose — break request into structured steps with hypotheses
  3. Execute — run each step, recording evidence
  4. Backpropagate — persist insights as procedural memory
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from ..db import get_db


def _now_ms() -> int:
    return int(time.time() * 1000)


def _safe(value: str) -> str:
    return ''.join(ch if ch.isalnum() or ch in '-_.' else '_' for ch in str(value or 'plan'))[:120]


class PlanRuntime:
    """Tracks structured computation plans with Arbor-style lifecycle."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def plan_dir(self, project_id: str, plan_id: str) -> Path:
        root = self.data_dir / 'projects' / _safe(project_id) / 'plans' / _safe(plan_id)
        for sub in ('steps', 'artifacts', 'logs'):
            (root / sub).mkdir(parents=True, exist_ok=True)
        return root

    def create_plan(self, request: dict) -> dict:
        project_id = request.get('projectId') or request.get('project_id') or 'default'
        plan_id = request.get('planId') or f'plan-{uuid.uuid4().hex[:12]}'
        goal = request.get('goal') or request.get('message') or request.get('objective') or 'Computation plan'
        session_id = request.get('sessionId') or request.get('session_id') or ''
        structure_id = request.get('structureId') or request.get('structure_id') or ''
        plan_type = request.get('planType') or request.get('plan_type') or 'computation'
        steps = request.get('steps') or []
        self.plan_dir(project_id, plan_id)
        with get_db() as db:
            db.create_project(project_id, project_id)
            plan = db.save_research_run({
                'runId': plan_id,
                'projectId': project_id,
                'sessionId': session_id,
                'structureId': structure_id,
                'title': request.get('title') or (goal[:56] + ('...' if len(goal) > 56 else '')),
                'objective': goal,
                'metric': request.get('metric') or 'step completion rate',
                'mode': 'plan',
                'budget': request.get('budget') or {'maxSteps': len(steps) or 8},
                'validationPolicy': request.get('validationPolicy') or {'draftFirst': True, 'confirmedRealRunsOnly': True},
                'metadata': {'source': 'plan_mode', 'planType': plan_type, 'steps': steps},
            })
            previous_step_id = f'node-{plan_id}-root'
            for idx, step in enumerate(steps):
                step_id = step.get('stepId') or f'{plan_id}-step-{idx+1}'
                db.save_research_node({
                    'nodeId': step_id,
                    'runId': plan_id,
                    'projectId': project_id,
                    'parentId': previous_step_id,
                    'title': step.get('title', f'Step {idx+1}'),
                    'mechanism': step.get('mechanism', ''),
                    'hypothesis': step.get('hypothesis', ''),
                    'observable': step.get('observable', ''),
                    'conflicts': step.get('conflicts', ''),
                    'status': step.get('status', 'pending'),
                    'score': 0.0,
                    'memoryIds': [],
                    'metadata': {'kind': 'plan_step', 'stepIndex': idx, 'stepId': step_id},
                })
                previous_step_id = step_id
        return self.get_plan_bundle(plan_id)

    def get_plan_bundle(self, plan_id: str) -> dict:
        with get_db() as db:
            run = db.get_research_run(plan_id)
            if not run:
                raise KeyError(plan_id)
            nodes = db.list_research_nodes(plan_id)
            experiments = db.list_research_experiments(plan_id)
        plan_state = dict(run)
        plan_state['planType'] = (plan_state.get('metadata') or {}).get('planType', 'computation')
        return {
            'planId': plan_id,
            'projectId': run.get('projectId'),
            'goal': run.get('objective'),
            'metric': run.get('metric'),
            'status': run.get('status'),
            'steps': [
                {
                    'stepId': n.get('nodeId'),
                    'title': n.get('title'),
                    'hypothesis': n.get('hypothesis'),
                    'observable': n.get('observable'),
                    'status': n.get('status'),
                    'score': n.get('score'),
                    'evidence': n.get('evidence'),
                    'artifactIds': n.get('artifactIds'),
                    'memoryIds': n.get('memoryIds'),
                    'stepIndex': (n.get('metadata') or {}).get('stepIndex', 0),
                }
                for n in nodes
                if (n.get('metadata') or {}).get('kind') == 'plan_step'
            ],
            'experiments': experiments,
            'createdAt': run.get('createdAt'),
            'updatedAt': run.get('updatedAt'),
        }

    def update_step(self, plan_id: str, step_id: str, update: dict) -> dict:
        with get_db() as db:
            plan = db.get_research_run(plan_id)
            node = db.get_research_node(step_id)
            if not plan or not node:
                raise KeyError(step_id)
            new_status = update.get('status', node.get('status'))
            new_score = float(update.get('score', node.get('score') or 0.0))
            evidence = update.get('evidence', node.get('evidence') or {})
            artifact_ids = update.get('artifactIds', node.get('artifactIds') or [])
            updated = db.save_research_node({
                **node,
                'status': new_status,
                'score': new_score,
                'evidence': evidence,
                'artifactIds': artifact_ids,
                'metadata': {**(node.get('metadata') or {}), 'lastEvidenceAt': _now_ms()},
            })
            if new_status == 'completed' or new_status == 'validated':
                all_nodes = db.list_research_nodes(plan_id)
                plan_steps = [n for n in all_nodes if (n.get('metadata') or {}).get('kind') == 'plan_step']
                completed = sum(1 for s in plan_steps if s.get('status') in {'completed', 'validated'})
                failed = sum(1 for s in plan_steps if s.get('status') in {'failed', 'error'})
                total = len(plan_steps)
                if completed + failed >= total:
                    progress_status = 'completed' if failed == 0 else 'partial'
                    db.save_research_run({**plan, 'status': progress_status, 'metadata': {**(plan.get('metadata') or {}), 'completedSteps': completed, 'failedSteps': failed, 'totalSteps': total}})
            return self.get_plan_bundle(plan_id)

    def backpropagate(self, plan_id: str, insight: str | None = None) -> dict:
        bundle = self.get_plan_bundle(plan_id)
        plan = bundle
        steps = bundle.get('steps', [])
        project_id = plan.get('projectId') or 'default'
        goal = plan.get('goal') or 'computation plan'
        completed = [s for s in steps if s.get('status') in {'completed', 'validated'}]
        failed = [s for s in steps if s.get('status') in {'failed', 'error'}]
        insight = insight or self._default_insight(goal, completed, failed)
        memories = []
        with get_db() as db:
            if completed and not failed:
                mem = db.upsert_project_memory(
                    project_id, 'research_best_practice',
                    f'Plan: {goal[:40]}',
                    f'Completed {len(completed)}/{len(steps)} steps. Insight: {insight}',
                    {'tier': 'procedural', 'source': 'plan_mode', 'researchRunId': plan_id,
                     'planId': plan_id, 'confidence': 0.80, 'status': 'active',
                     'evidenceKind': 'positive', 'score': 0.82},
                    memory_id=f'plan-best-{plan_id}',
                )
                memories.append(mem)
            if failed:
                mem = db.upsert_project_memory(
                    project_id, 'research_insight_negative',
                    f'Plan failed step: {goal[:40]}',
                    f'Failed {len(failed)}/{len(steps)} steps. Avoid: {failed[0].get("title")}. Insight: {insight}',
                    {'tier': 'procedural', 'source': 'plan_mode', 'researchRunId': plan_id,
                     'planId': plan_id, 'confidence': 0.74, 'status': 'active',
                     'evidenceKind': 'negative', 'score': 0.18},
                    memory_id=f'plan-fail-{plan_id}',
                )
                memories.append(mem)
        return {'planId': plan_id, 'insight': insight, 'memories': memories}

    def _default_insight(self, goal: str, completed: list, failed: list) -> str:
        if completed and not failed:
            return f'The plan for "{goal[:60]}" completed all steps without failure. The step sequence and parameter choices can serve as a draft best practice for similar future work.'
        if failed:
            names = [s.get('title', '?') for s in failed[:3]]
            return f'The plan for "{goal[:60]}" had {len(failed)} failing step(s): {", ".join(names)}. These parameter combinations should be avoided or require different assumptions.'
        return f'The plan for "{goal[:60]}" completed with mixed results. Review step details for specific insights.'

    def list_project_plans(self, project_id: str, limit: int = 10) -> list[dict]:
        with get_db() as db:
            runs = db.list_research_runs(project_id, limit=limit)
        plans = []
        for r in runs:
            meta = r.get('metadata') or {}
            if meta.get('source') == 'plan_mode':
                plans.append({
                    'planId': r.get('runId'),
                    'goal': r.get('objective'),
                    'status': r.get('status'),
                    'planType': meta.get('planType', 'computation'),
                    'createdAt': r.get('createdAt'),
                    'updatedAt': r.get('updatedAt'),
                })
        return plans
