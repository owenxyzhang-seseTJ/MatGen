"""Arbor-inspired Research Mode integrated with MatGen project memory."""
from __future__ import annotations
import logging
logger = logging.getLogger(__name__)

import html
import time
import uuid
from pathlib import Path
from typing import Any

from ..db import get_db


def _now_ms() -> int:
    return int(time.time() * 1000)


def _safe(value: str) -> str:
    return ''.join(ch if ch.isalnum() or ch in '-_.' else '_' for ch in str(value or 'item'))[:120]


def _objective_title(objective: str) -> str:
    text = (objective or 'Research run').strip()
    return text[:56] + ('...' if len(text) > 56 else '')


class ResearchRuntime:
    """Small Arbor-style coordinator for materials-computation research runs."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def run_dir(self, project_id: str, run_id: str) -> Path:
        root = self.data_dir / 'projects' / _safe(project_id) / 'research_runs' / _safe(run_id)
        for sub in ('inputs', 'outputs', 'logs', 'artifacts', 'experiments'):
            (root / sub).mkdir(parents=True, exist_ok=True)
        return root

    def create_run(self, request: dict) -> dict:
        project_id = request.get('projectId') or request.get('project_id') or 'default'
        run_id = request.get('runId') or f'research-{uuid.uuid4().hex[:12]}'
        objective = request.get('objective') or request.get('message') or 'Materials computation research run'
        metric = request.get('metric') or 'validated workflow quality'
        mode = request.get('researchMode') or request.get('mode') or 'smoke'
        session_id = request.get('sessionId') or request.get('session_id') or ''
        structure_id = request.get('structureId') or request.get('structure_id') or ''
        budget = request.get('budget') or {'maxCycles': 3, 'maxIdeasPerCycle': 3}
        validation_policy = request.get('validationPolicy') or request.get('validation_policy') or {
            'draftFirst': True,
            'confirmedRealRunsOnly': True,
        }

        self.run_dir(project_id, run_id)
        with get_db() as db:
            db.create_project(project_id, project_id)
            run = db.save_research_run({
                'runId': run_id,
                'projectId': project_id,
                'sessionId': session_id,
                'structureId': structure_id,
                'title': request.get('title') or _objective_title(objective),
                'objective': objective,
                'metric': metric,
                'mode': mode,
                'budget': budget,
                'validationPolicy': validation_policy,
                'metadata': {'source': 'research_mode'},
            })
            contract_memory = db.upsert_project_memory(
                project_id,
                'research_contract',
                f'Research contract: {run["title"]}',
                (
                    f'Objective: {objective}\n'
                    f'Metric: {metric}\n'
                    f'Mode: {mode}\n'
                    f'Budget: {budget}\n'
                    f'Validation policy: {validation_policy}'
                ),
                {
                    'tier': 'semantic',
                    'source': 'research_node',
                    'researchRunId': run_id,
                    'confidence': 0.72,
                    'status': 'active',
                    'evidenceKind': 'neutral',
                    'metric': metric,
                },
                memory_id=f'research-contract-{run_id}',
            )
            root = db.save_research_node({
                'nodeId': f'node-{run_id}-root',
                'runId': run_id,
                'projectId': project_id,
                'title': 'Research contract',
                'mechanism': 'Define the computation target, metric, constraints, and validation policy before exploring alternatives.',
                'hypothesis': objective,
                'observable': metric,
                'conflicts': 'Missing project parameters should be clarified before real execution.',
                'status': 'validated',
                'score': 0.5,
                'memoryIds': [contract_memory['memoryId']],
                'metadata': {'kind': 'root'},
            })
        return {'run': run, 'rootNode': root, 'memories': [contract_memory]}

    def get_run_bundle(self, run_id: str) -> dict:
        with get_db() as db:
            run = db.get_research_run(run_id)
            if not run:
                raise KeyError(run_id)
            nodes = db.list_research_nodes(run_id)
            experiments = db.list_research_experiments(run_id)
            memories = db.list_project_memories(run['projectId'], source='research_node', limit=80)
        return {'run': run, 'nodes': nodes, 'experiments': experiments, 'memories': memories}

    def cycle(self, run_id: str) -> dict:
        bundle = self.get_run_bundle(run_id)
        run = bundle['run']
        existing = bundle['nodes']
        previous_cycles = [
            int((node.get('metadata') or {}).get('cycle') or 0)
            for node in existing
            if (node.get('metadata') or {}).get('kind') == 'hypothesis'
        ]
        cycle_index = (max(previous_cycles) if previous_cycles else 0) + 1
        templates = self._hypothesis_templates(run, cycle_index)
        created_nodes = []
        memories = []
        with get_db() as db:
            parent_id = existing[0]['nodeId'] if existing else ''
            for idx, item in enumerate(templates, start=1):
                node_id = f'node-{run_id}-{cycle_index}-{idx}'
                memory = db.upsert_project_memory(
                    run['projectId'],
                    'research_hypothesis',
                    item['title'],
                    (
                        f'Mechanism: {item["mechanism"]}\n'
                        f'Hypothesis: {item["hypothesis"]}\n'
                        f'Observable: {item["observable"]}\n'
                        f'Conflicts: {item["conflicts"]}'
                    ),
                    {
                        'tier': 'working',
                        'source': 'research_node',
                        'researchRunId': run_id,
                        'nodeId': node_id,
                        'confidence': 0.42,
                        'status': 'active',
                        'evidenceKind': 'neutral',
                        'metric': run.get('metric') or '',
                    },
                    memory_id=f'research-hypothesis-{node_id}',
                )
                node = db.save_research_node({
                    'nodeId': node_id,
                    'runId': run_id,
                    'projectId': run['projectId'],
                    'parentId': parent_id,
                    'title': item['title'],
                    'mechanism': item['mechanism'],
                    'hypothesis': item['hypothesis'],
                    'observable': item['observable'],
                    'conflicts': item['conflicts'],
                    'status': 'pending',
                    'score': 0.0,
                    'memoryIds': [memory['memoryId']],
                    'metadata': {'kind': 'hypothesis', 'cycle': cycle_index},
                })
                created_nodes.append(node)
                memories.append(memory)
        return {'run': run, 'createdNodes': created_nodes, 'memories': memories}

    def dispatch(self, run_id: str, node_id: str, request: dict | None = None) -> dict:
        request = request or {}
        with get_db() as db:
            run = db.get_research_run(run_id)
            node = db.get_research_node(node_id)
            if not run or not node:
                raise KeyError(node_id)
            requested_status = str(request.get('status') or '').lower()
            if requested_status in {'running', 'pending', 'needs_evidence'} or ('success' not in request and 'status' not in request):
                experiment_id = request.get('experimentId') or f'exp-{uuid.uuid4().hex[:10]}'
                insight = request.get('insight') or 'Validation dispatched; awaiting tool evidence before scoring or memory promotion.'
                experiment = db.save_research_experiment({
                    'experimentId': experiment_id,
                    'runId': run_id,
                    'nodeId': node_id,
                    'projectId': run['projectId'],
                    'status': 'running',
                    'toolCalls': request.get('toolCalls') or [],
                    'metrics': request.get('metrics') or {},
                    'artifactIds': request.get('artifactIds') or [],
                    'insight': insight,
                    'error': request.get('error') or '',
                    'metadata': {'mode': run.get('mode'), 'source': 'research_dispatch', 'requiresEvidence': True},
                })
                updated = db.save_research_node({
                    **node,
                    'status': 'running',
                    'score': float(node.get('score') or 0.0),
                    'evidence': {'insight': insight, 'experimentId': experiment_id, 'requiresEvidence': True},
                    'metadata': {**(node.get('metadata') or {}), 'lastExperimentId': experiment_id, 'requiresEvidence': True},
                })
                return {'runId': run_id, 'node': updated, 'experiment': experiment, 'memory': None, 'requiresEvidence': True}
            success = bool(request.get('success', request.get('status') not in {'failed', 'error'}))
            score = float(request.get('score', 0.75 if success else 0.15))
            insight = request.get('insight') or (
                'Draft validation supports this route; promote to best-practice candidate after confirmed execution.'
                if success else
                'This route failed or conflicts with available evidence; avoid repeating the same parameters without a new reason.'
            )
            artifact_ids = request.get('artifactIds') or []
            has_execution_evidence = bool(artifact_ids or request.get('toolCalls') or request.get('metrics'))
            status = 'validated' if success and has_execution_evidence else 'pending_evidence' if success else 'failed'
            experiment_id = request.get('experimentId') or f'exp-{uuid.uuid4().hex[:10]}'
            experiment = db.save_research_experiment({
                'experimentId': experiment_id,
                'runId': run_id,
                'nodeId': node_id,
                'projectId': run['projectId'],
                'status': 'completed' if success else 'failed',
                'toolCalls': request.get('toolCalls') or [],
                'metrics': request.get('metrics') or {'score': score, 'metric': run.get('metric')},
                'artifactIds': artifact_ids,
                'insight': insight,
                'error': request.get('error') or '',
                'metadata': {'mode': run.get('mode'), 'source': 'research_dispatch'},
            })
            memory_type = 'research_insight_positive' if success else 'research_insight_negative'
            memory = db.upsert_project_memory(
                run['projectId'],
                memory_type,
                ('Positive insight: ' if success else 'Failed attempt: ') + (node.get('title') or node_id),
                (
                    f'Hypothesis: {node.get("hypothesis")}\n'
                    f'Insight: {insight}\n'
                    f'Score: {score}\n'
                    f'Artifacts: {artifact_ids}'
                ),
                {
                    'tier': 'procedural',
                    'source': 'research_node',
                    'researchRunId': run_id,
                    'nodeId': node_id,
                    'experimentId': experiment_id,
                    'artifactIds': artifact_ids,
                    'score': score,
                    'metric': run.get('metric') or '',
                    'confidence': 0.78 if success and has_execution_evidence else 0.64 if success else 0.74,
                    'status': 'active' if (not success or has_execution_evidence) else 'draft',
                    'evidenceKind': 'positive' if success else 'negative',
                },
                memory_id=f'research-insight-{node_id}',
            )
            node_memory_ids = list(node.get('memoryIds') or [])
            if memory['memoryId'] not in node_memory_ids:
                node_memory_ids.append(memory['memoryId'])
            updated = db.save_research_node({
                **node,
                'status': status,
                'score': score,
                'evidence': {'insight': insight, 'experimentId': experiment_id},
                'artifactIds': artifact_ids,
                'memoryIds': node_memory_ids,
                'metadata': {**(node.get('metadata') or {}), 'lastExperimentId': experiment_id},
            })
            try:
                from .agent_suggestions import update_belief_after_dispatch
                update_belief_after_dispatch(run['projectId'], run_id, node_id, success, score, insight)
            except Exception as _be:
                logger.warning('Belief update failed for node %s: %s', node_id, _be)
            if success and score >= 0.6 and has_execution_evidence:
                db.save_research_run({**run, 'bestNodeId': node_id, 'status': 'active'})
                best = db.upsert_project_memory(
                    run['projectId'],
                    'research_best_practice',
                    f'Best-practice candidate: {node.get("title") or node_id}',
                    (
                        f'For objective "{run.get("objective")}", current best route is: {node.get("hypothesis")}.\n'
                        f'Use this as a draft best practice until final validation. Evidence: {insight}'
                    ),
                    {
                        'tier': 'procedural',
                        'source': 'research_node',
                        'researchRunId': run_id,
                        'nodeId': node_id,
                        'experimentId': experiment_id,
                        'artifactIds': artifact_ids,
                        'score': score,
                        'metric': run.get('metric') or '',
                        'confidence': 0.82,
                        'status': 'active',
                        'evidenceKind': 'positive',
                    },
                    memory_id=f'research-best-{run_id}',
                )
                memory = best

        # Arbor-style: inline conflict detection against best practices
        if not success:
            try:
                with get_db() as db:
                    _all_mems = db.list_project_memories(run['projectId'], source='research_node', limit=80)
                    for _bp in _all_mems:
                        if _bp.get('memoryType') == 'research_best_practice' and float((_bp.get('metadata') or {}).get('score', 0)) >= 0.6:
                            _conf = float((_bp.get('metadata') or {}).get('confidence', 0.5))
                            if _conf >= 0.7:
                                db.upsert_project_memory(
                                    run['projectId'], 'note', 'Knowledge conflict detected',
                                    'Result conflicts with best practice: %s (conf=%.2f)' % (_bp.get('title', ''), _conf),
                                    {'tier': 'explicit', 'source': 'research_conflict', 'researchRunId': run_id,
                                     'confidence': 0.9, 'status': 'active', 'evidenceKind': 'neutral'},
                                    memory_id='conflict-%s-%s' % (run_id, uuid.uuid4().hex[:6]),
                                )
            except Exception as _cd:
                logger.warning('Conflict detection failed: %s', _cd)

        return {'runId': run_id, 'node': updated, 'experiment': experiment, 'memory': memory}

    def report(self, run_id: str) -> dict:
        bundle = self.get_run_bundle(run_id)
        run = bundle['run']
        nodes = bundle['nodes']
        experiments = bundle['experiments']
        memories = bundle['memories']
        root = self.run_dir(run['projectId'], run_id)
        artifacts = root / 'artifacts'
        markdown = self._render_markdown(run, nodes, experiments, memories)
        md_path = artifacts / 'research_report.md'
        html_path = artifacts / 'research_report.html'
        md_path.write_text(markdown, encoding='utf-8')
        html_path.write_text(self._render_html(run, markdown), encoding='utf-8')
        summary = self._summary(run, nodes, experiments)
        with get_db() as db:
            memory = db.upsert_project_memory(
                run['projectId'],
                'research_final_summary',
                f'Research final summary: {run.get("title")}',
                summary,
                {
                    'tier': 'semantic',
                    'source': 'research_report',
                    'researchRunId': run_id,
                    'artifactIds': [str(md_path), str(html_path)],
                    'confidence': 0.86,
                    'status': 'active',
                    'evidenceKind': 'positive',
                    'metric': run.get('metric') or '',
                },
                memory_id=f'research-final-{run_id}',
            )
            artifact_id = f'artifact-research-report-{run_id}'
            db.save_artifact(None, {
                'id': artifact_id,
                'name': 'research_report.html',
                'type': 'html',
                'size': html_path.stat().st_size,
                'path': str(html_path),
                'modifiedAt': _now_ms(),
            })
        return {
            'runId': run_id,
            'artifact': {'id': artifact_id, 'name': 'research_report.html', 'type': 'html', 'path': str(html_path), 'size': html_path.stat().st_size, 'modifiedAt': _now_ms()},
            'memory': memory,
        }

    def _hypothesis_templates(self, run: dict, cycle_index: int) -> list[dict]:
        objective = run.get('objective') or 'materials computation workflow'
        metric = run.get('metric') or 'workflow quality'
        return [
            {
                'title': f'Baseline draft workflow #{cycle_index}',
                'mechanism': 'Start from conservative, auditable defaults and generate draft inputs before any expensive run.',
                'hypothesis': f'A baseline draft for {objective} will expose missing parameters and reduce execution risk.',
                'observable': f'Completeness of generated inputs and unresolved-field count for {metric}.',
                'conflicts': 'May underperform if literature-specific parameters are required.',
            },
            {
                'title': f'Literature-guided parameter route #{cycle_index}',
                'mechanism': 'Prefer extracted literature or saved project memory over generic defaults.',
                'hypothesis': f'Project memories and imported literature can improve {objective} parameter choices.',
                'observable': f'Higher confidence and fewer missing fields for {metric}.',
                'conflicts': 'Literature may not match the current structure or adsorbate.',
            },
            {
                'title': f'Negative-insight avoidance route #{cycle_index}',
                'mechanism': 'Use failed attempts as constraints to avoid repeating invalid compute paths.',
                'hypothesis': f'Filtering known failed routes will make {objective} more efficient.',
                'observable': f'No repeated failed parameter combinations while optimizing {metric}.',
                'conflicts': 'A previously failed route may become valid after changed assumptions.',
            },
        ]

    def _summary(self, run: dict, nodes: list[dict], experiments: list[dict]) -> str:
        best = next((n for n in nodes if n.get('nodeId') == run.get('bestNodeId')), None)
        return (
            f'Objective: {run.get("objective")}\n'
            f'Metric: {run.get("metric")}\n'
            f'Nodes: {len(nodes)}; Experiments: {len(experiments)}\n'
            f'Best node: {(best or {}).get("title") or run.get("bestNodeId") or "none"}\n'
            'Use high-confidence positive insights as draft best practices; treat negative insights as warnings before repeating failed routes.'
        )

    def _render_markdown(self, run: dict, nodes: list[dict], experiments: list[dict], memories: list[dict]) -> str:
        lines = [
            f'# Research Report: {run.get("title")}',
            '',
            f'- Objective: {run.get("objective")}',
            f'- Metric: {run.get("metric")}',
            f'- Mode: {run.get("mode")}',
            f'- Status: {run.get("status")}',
            f'- Best node: {run.get("bestNodeId") or "none"}',
            '',
            '## Idea Tree',
        ]
        for node in nodes:
            lines.extend([
                f'### {node.get("title") or node.get("nodeId")}',
                f'- Status: {node.get("status")}; Score: {node.get("score")}',
                f'- Mechanism: {node.get("mechanism")}',
                f'- Hypothesis: {node.get("hypothesis")}',
                f'- Observable: {node.get("observable")}',
                f'- Conflicts: {node.get("conflicts")}',
                f'- Memories: {", ".join(node.get("memoryIds") or []) or "none"}',
                '',
            ])
        lines.append('## Experiments')
        for exp in experiments:
            lines.extend([
                f'- {exp.get("experimentId")}: {exp.get("status")} node={exp.get("nodeId")} insight={exp.get("insight")}',
            ])
        lines.append('')
        lines.append('## Project Memories')
        for mem in memories[:20]:
            lines.append(f'- {mem.get("memoryType")}: {mem.get("title")} ({(mem.get("metadata") or {}).get("evidenceKind", "neutral")})')
        lines.append('')
        lines.append('## Summary')
        lines.append(self._summary(run, nodes, experiments))
        return '\n'.join(lines)

    def _render_html(self, run: dict, markdown: str) -> str:
        return (
            '<!doctype html><html><head><meta charset="utf-8">'
            f'<title>{html.escape(run.get("title") or "Research Report")}</title>'
            '<style>body{font:14px/1.6 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;max-width:960px;margin:40px auto;padding:0 24px;color:#1f2430}pre{white-space:pre-wrap;background:#f5f7fb;padding:16px;border-radius:8px}</style>'
            '</head><body><pre>'
            + html.escape(markdown)
            + '</pre></body></html>'
        )
