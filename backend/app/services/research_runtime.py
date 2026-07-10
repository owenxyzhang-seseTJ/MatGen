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
        budget = run.get('budget') or {}
        max_cycles = max(1, int(budget.get('maxCycles') or budget.get('maxResearchCycles') or 3))
        if cycle_index > max_cycles:
            raise ValueError(f'Research cycle budget exhausted ({max_cycles})')
        max_ideas = max(1, int(budget.get('maxIdeasPerCycle') or budget.get('maxHypothesesPerCycle') or 3))
        templates = self._hypothesis_templates(run, cycle_index)[:max_ideas]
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
        return self._dispatch_verified(run_id, node_id, request)

    def _resolve_evidence(self, db, run: dict, node: dict, request: dict) -> dict:
        refs = request.get('evidenceRefs') or request.get('evidence_refs') or {}
        call_ids = refs.get('callIds') or refs.get('call_ids') or request.get('callIds') or request.get('call_ids') or []
        artifact_ids = refs.get('artifactIds') or refs.get('artifact_ids') or request.get('artifactIds') or request.get('artifact_ids') or []
        call_ids = [str(value) for value in call_ids if value]
        artifact_ids = [str(value) for value in artifact_ids if value]
        calls = []
        verified_artifacts = []
        for call_id in call_ids:
            call = db.get_tool_call_by_call_id(call_id)
            if not call or call.get('status') not in {'completed', 'failed'}:
                continue
            call_project = str(call.get('project_id') or '')
            if not call_project and call.get('session_id'):
                session = db.get_session(str(call.get('session_id')))
                call_project = str((session or {}).get('project_id') or '')
            if call_project != run['projectId']:
                continue
            calls.append(call)
        for artifact_id in artifact_ids:
            artifact = db.get_artifact(artifact_id)
            if not artifact:
                continue
            owner = db.get_tool_call_by_call_id(str(artifact.get('call_id') or '')) if artifact.get('call_id') else None
            if owner and owner.get('status') == 'completed':
                owner_project = str(owner.get('project_id') or '')
                if not owner_project and owner.get('session_id'):
                    session = db.get_session(str(owner.get('session_id')))
                    owner_project = str((session or {}).get('project_id') or '')
                if owner_project == run['projectId']:
                    verified_artifacts.append(artifact)
                    if all(item.get('call_id') != owner.get('call_id') for item in calls):
                        calls.append(owner)
        failed = [call for call in calls if call.get('status') == 'failed']
        completed = [call for call in calls if call.get('status') == 'completed']
        outcome = 'negative' if failed else 'positive' if completed or verified_artifacts else 'neutral'
        evidence_ids = sorted({
            *(f'call:{call.get("call_id")}' for call in calls),
            *(f'artifact:{item.get("artifact_id")}' for item in verified_artifacts),
        })
        return {
            'outcome': outcome, 'calls': calls, 'artifacts': verified_artifacts,
            'callIds': [call.get('call_id') for call in calls],
            'artifactIds': [item.get('artifact_id') for item in verified_artifacts],
            'evidenceIds': evidence_ids,
        }

    def _dispatch_verified(self, run_id: str, node_id: str, request: dict) -> dict:
        with get_db() as db:
            run = db.get_research_run(run_id)
            node = db.get_research_node(node_id)
            if not run or not node:
                raise KeyError(node_id)
            if node.get('runId') != run_id or node.get('projectId') != run.get('projectId'):
                raise ValueError('Research node does not belong to the requested run')
            evidence = self._resolve_evidence(db, run, node, request)
            if evidence['outcome'] == 'neutral':
                experiment_id = request.get('experimentId') or f'exp-{uuid.uuid4().hex[:10]}'
                insight = request.get('insight') or 'Validation is awaiting server-verified tool or artifact evidence.'
                experiment = db.save_research_experiment({
                    'experimentId': experiment_id, 'runId': run_id, 'nodeId': node_id,
                    'projectId': run['projectId'], 'status': 'running', 'toolCalls': [],
                    'metrics': {}, 'artifactIds': [], 'insight': insight,
                    'metadata': {'source': 'research_dispatch', 'requiresEvidence': True, 'verifiedEvidence': False},
                })
                updated = db.save_research_node({
                    **node, 'status': 'pending_evidence',
                    'evidence': {'experimentId': experiment_id, 'requiresEvidence': True},
                    'metadata': {**(node.get('metadata') or {}), 'requiresEvidence': True, 'lastExperimentId': experiment_id},
                })
                return {'runId': run_id, 'node': updated, 'experiment': experiment, 'memory': None, 'requiresEvidence': True}

            success = evidence['outcome'] == 'positive'
            score = 0.75 if success else 0.15
            insight = request.get('insight') or ('Verified execution supports this route.' if success else 'Verified execution failed; avoid repeating unchanged parameters.')
            experiment_id = request.get('experimentId') or f'exp-{uuid.uuid4().hex[:10]}'
            experiment = db.save_research_experiment({
                'experimentId': experiment_id, 'runId': run_id, 'nodeId': node_id,
                'projectId': run['projectId'], 'status': 'completed' if success else 'failed',
                'toolCalls': evidence['callIds'], 'metrics': {'score': score, 'derived': True},
                'artifactIds': evidence['artifactIds'], 'insight': insight,
                'error': '' if success else 'Verified tool failure',
                'metadata': {
                    'source': 'research_dispatch', 'verifiedEvidence': True,
                    'evidenceIds': evidence['evidenceIds'], 'outcome': evidence['outcome'],
                },
            })
            memory_type = 'research_best_candidate' if success else 'research_insight_negative'
            memory = db.upsert_project_memory(
                run['projectId'], memory_type,
                ('Best-practice candidate: ' if success else 'Verified failed attempt: ') + (node.get('title') or node_id),
                f'Hypothesis: {node.get("hypothesis")}\nInsight: {insight}\nScore: {score}\nEvidence: {evidence["evidenceIds"]}',
                {
                    'tier': 'procedural', 'source': 'research_node', 'researchRunId': run_id,
                    'nodeId': node_id, 'experimentId': experiment_id,
                    'artifactIds': evidence['artifactIds'], 'score': score,
                    'confidence': 0.62 if success else 0.68, 'status': 'active',
                    'evidenceKind': 'positive' if success else 'negative',
                },
                memory_id=f'research-insight-{node_id}',
            )
            for evidence_id in evidence['evidenceIds']:
                kind, ref = evidence_id.split(':', 1)
                db.add_memory_evidence(
                    evidence_id=f'research-{run_id}-{node_id}-{evidence_id}',
                    memory_id=memory['memoryId'], project_id=run['projectId'],
                    call_id=ref if kind == 'call' else '', artifact_id=ref if kind == 'artifact' else '',
                    experiment_id=experiment_id, outcome=evidence['outcome'],
                )
            verified_by_evidence: dict[tuple[str, ...], dict] = {}
            for exp in db.list_research_experiments(run_id, node_id=node_id):
                meta = exp.get('metadata') or {}
                evidence_key = tuple(sorted(str(value) for value in (meta.get('evidenceIds') or []) if value))
                if exp.get('status') == 'completed' and meta.get('verifiedEvidence') and evidence_key:
                    verified_by_evidence[evidence_key] = exp
            verified_positive = list(verified_by_evidence.values())
            status = 'validated' if success else 'failed'
            updated = db.save_research_node({
                **node, 'status': status, 'score': score,
                'evidence': {'insight': insight, 'experimentId': experiment_id, 'evidenceIds': evidence['evidenceIds']},
                'artifactIds': evidence['artifactIds'],
                'memoryIds': list(dict.fromkeys([*(node.get('memoryIds') or []), memory['memoryId']])),
                'metadata': {**(node.get('metadata') or {}), 'lastExperimentId': experiment_id, 'requiresEvidence': False},
            })
            if success and len(verified_positive) >= 2:
                best = db.upsert_project_memory(
                    run['projectId'], 'research_best_practice',
                    f'Best practice: {node.get("title") or node_id}',
                    f'For objective "{run.get("objective")}": {node.get("hypothesis")}\nEvidence: {len(verified_positive)} independent verified experiments.',
                    {
                        'tier': 'procedural', 'source': 'research_node', 'researchRunId': run_id,
                        'nodeId': node_id, 'score': score, 'confidence': 0.82,
                        'status': 'active', 'evidenceKind': 'positive',
                        'verifiedExperimentCount': len(verified_positive),
                    }, memory_id=f'research-best-{run_id}',
                )
                for exp in verified_positive:
                    db.add_memory_evidence(
                        evidence_id=f'best-{run_id}-{exp["experimentId"]}',
                        memory_id=best['memoryId'], project_id=run['projectId'],
                        experiment_id=exp['experimentId'], outcome='positive',
                    )
                db.save_research_run({**run, 'bestNodeId': node_id, 'status': 'active'})
                memory = best
            if not success:
                best_practices = [
                    item for item in db.list_project_memories(run['projectId'], source='research_node', limit=80)
                    if item.get('memoryType') == 'research_best_practice'
                ]
                for best_practice in best_practices:
                    conflict = db.upsert_project_memory(
                        run['projectId'], 'research_conflict', 'Verified knowledge conflict',
                        f'Negative evidence for {node.get("title") or node_id} conflicts with {best_practice.get("title")}.',
                        {
                            'tier': 'procedural', 'source': 'research_conflict',
                            'researchRunId': run_id, 'confidence': 0.72,
                            'status': 'active', 'evidenceKind': 'negative',
                            'conflictsWith': best_practice.get('memoryId'),
                        },
                        memory_id=f'conflict-{run_id}-{node_id}-{best_practice.get("memoryId")}',
                    )
                    for evidence_id in evidence['evidenceIds']:
                        kind, ref = evidence_id.split(':', 1)
                        db.add_memory_evidence(
                            evidence_id=f'{conflict["memoryId"]}-{evidence_id}',
                            memory_id=conflict['memoryId'], project_id=run['projectId'],
                            call_id=ref if kind == 'call' else '', artifact_id=ref if kind == 'artifact' else '',
                            experiment_id=experiment_id, outcome='negative',
                        )
            return {'runId': run_id, 'node': updated, 'experiment': experiment, 'memory': memory, 'requiresEvidence': False}

    def complete(self, run_id: str) -> dict:
        bundle = self.get_run_bundle(run_id)
        run = bundle['run']
        hypotheses = [
            node for node in bundle['nodes']
            if (node.get('metadata') or {}).get('kind') == 'hypothesis'
        ]
        pending = [
            node for node in hypotheses
            if node.get('status') in {'pending', 'running', 'pending_evidence'}
        ]
        verified_positive = [
            exp for exp in bundle['experiments']
            if exp.get('status') == 'completed'
            and (exp.get('metadata') or {}).get('verifiedEvidence')
        ]
        if pending:
            raise ValueError(f'{len(pending)} research node(s) still require evaluation')
        if not verified_positive:
            raise ValueError('At least one server-verified positive experiment is required')
        with get_db() as db:
            return db.save_research_run({**run, 'status': 'completed'})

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
        verified_positive = [
            exp for exp in experiments
            if exp.get('status') == 'completed' and (exp.get('metadata') or {}).get('verifiedEvidence')
        ]
        is_final = run.get('status') == 'completed' and bool(verified_positive)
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
                    'confidence': 0.86 if is_final else 0.35,
                    'status': 'active' if is_final else 'draft',
                    'evidenceKind': 'positive' if is_final else 'neutral',
                    'metric': run.get('metric') or '',
                    'reportStage': 'final' if is_final else 'draft',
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
            'status': 'final' if is_final else 'draft',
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
