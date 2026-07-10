"""Context engineering helpers for MatGen's agent harness."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from ..db import get_db


def compact_text(text: str, limit: int = 2400) -> str:
    if not text:
        return ''
    if len(text) <= limit:
        return text
    head = max(800, limit // 2)
    tail = max(800, limit - head)
    return text[:head] + '\n...[middle truncated]...\n' + text[-tail:]


def summarize_tool_result(result: Any, limit: int = 3000) -> Any:
    if isinstance(result, dict):
        out = {}
        for key, value in result.items():
            if isinstance(value, str):
                out[key] = compact_text(value, min(1000, limit))
            elif isinstance(value, list):
                out[key] = value[:20] + ([{'truncated': len(value) - 20}] if len(value) > 20 else [])
            elif isinstance(value, dict):
                out[key] = summarize_tool_result(value, limit=1200)
            else:
                out[key] = value
        return out
    if isinstance(result, list):
        return result[:30] + ([{'truncated': len(result) - 30}] if len(result) > 30 else [])
    if isinstance(result, str):
        return compact_text(result, limit)
    return result


def _tokens(text: str) -> set[str]:
    raw = str(text or '').lower()
    tokens = {token for token in re.findall(r'[a-z0-9][a-z0-9_.+-]*', raw) if len(token) > 1}
    cjk = [ch for ch in raw if ord(ch) > 127 and ch.isalnum()]
    tokens.update(cjk)
    tokens.update(''.join(cjk[i:i + 2]) for i in range(max(0, len(cjk) - 1)))
    return tokens


def _memory_context_score(memory: dict, query_text: str) -> float:
    meta = memory.get('metadata') or {}
    tier_weight = {
        'explicit': 1.0,
        'procedural': 0.72,
        'semantic': 0.68,
        'working': 0.58,
        'episodic': 0.42,
    }.get(str(meta.get('tier') or ''), 0.45)
    confidence = float(meta.get('confidence') or 0.5)
    retention = float(meta.get('retentionScore') or 0.5)
    query_tokens = _tokens(query_text)
    memory_tokens = _tokens(' '.join([
        str(memory.get('memoryType') or ''),
        str(memory.get('title') or ''),
        str(memory.get('content') or ''),
        str(meta.get('source') or ''),
        str(meta.get('evidenceKind') or ''),
        ' '.join(str(t) for t in (meta.get('tools') or [])) if isinstance(meta.get('tools'), list) else str(meta.get('tools') or ''),
    ]))
    overlap = len(query_tokens & memory_tokens) / max(len(query_tokens), 1) if query_tokens else 0.0
    evidence_boost = 0.08 if meta.get('evidenceKind') == 'negative' else 0.0
    if meta.get('evidenceKind') == 'positive' and memory.get('memoryType') == 'research_best_practice':
        evidence_boost += 0.08
    if meta.get('status') in {'draft', 'stale'}:
        evidence_boost -= 0.08
    return round(tier_weight * 0.34 + confidence * 0.22 + retention * 0.22 + overlap * 0.22 + evidence_boost, 4)


class AgentContextBuilder:
    """Build compact project/session context for the planner."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def build(self, *, session_id: str, project_id: str, context: dict, workspace: Path, active_skill: dict) -> dict:
        with get_db() as db:
            workflow = db.get_agent_workflow_state(session_id) or {}
            session_summary = db.get_session_summary(session_id) or {}
            messages = db.get_session_messages(session_id)[-12:]
            tool_calls = db.get_tool_calls(session_id)[-12:]
            artifacts = db.get_session_artifacts(session_id)[-12:]
            hpc_jobs = db.list_hpc_jobs(project_id=project_id, session_id=session_id)[:8]
            recipes = db.list_compute_recipes(project_id)[:8]
            literature = db.list_literature_items(project_id)[:8]
            # Fetch more memories; tier-based filter applied below
            all_memories = db.list_project_memories(project_id, limit=60)
            research_run_id = context.get('researchRunId') or context.get('research_run_id')
            research_bundle = {}
            if research_run_id:
                run = db.get_research_run(str(research_run_id))
                if run:
                    nodes = db.list_research_nodes(str(research_run_id))
                    experiments = db.list_research_experiments(str(research_run_id))
                    research_bundle = {
                        'run': run,
                        'frontier': [n for n in nodes if n.get('status') in {'pending', 'running', 'pending_evidence'}][:8],
                        'validated': [n for n in nodes if n.get('status') in {'validated'}][:5],
                        'failed': [n for n in nodes if n.get('status') in {'failed', 'pruned'}][:5],
                        'experiments': experiments[-8:],
                    }

        mode_is_research = (active_skill or {}).get('name') == 'research' or bool(context.get('useResearchMemory'))
        active_memories = [
            m for m in all_memories
            if (
                (m.get('metadata') or {}).get('status', 'active') == 'active'
                or bool((m.get('metadata') or {}).get('pinned'))
                or (
                    mode_is_research
                    and (m.get('metadata') or {}).get('status') in {'draft', 'pending_evidence'}
                    and str((m.get('metadata') or {}).get('source') or '').startswith('research')
                )
            )
        ]
        last_user_message = next((row.get('content') or '' for row in reversed(messages) if row.get('role') == 'user'), '')
        structure = context.get('structure') or {}
        structure_meta = structure.get('metadata') if isinstance(structure, dict) and isinstance(structure.get('metadata'), dict) else {}
        query_text = ' '.join([
            str(context.get('currentUserMessage') or ''),
            last_user_message,
            str((workflow.get('state') or {}).get('intent') or ''),
            str((active_skill or {}).get('name') or ''),
            str(context.get('activeSkill') or ''),
            str(structure.get('name') if isinstance(structure, dict) else ''),
            str(structure_meta.get('formula') or ''),
        ])
        ranked_active = sorted(
            active_memories,
            key=lambda item: (_memory_context_score(item, query_text), int(item.get('updatedAt') or 0)),
            reverse=True,
        )
        explicit = [m for m in ranked_active if (m.get('metadata') or {}).get('tier') == 'explicit']
        procedural = [m for m in ranked_active if (m.get('metadata') or {}).get('tier') == 'procedural']
        episodic = [m for m in ranked_active if (m.get('metadata') or {}).get('tier') == 'episodic']
        research_memories = [m for m in ranked_active if str((m.get('metadata') or {}).get('source', '')).startswith('research')]
        research_positive = [m for m in research_memories if (m.get('metadata') or {}).get('evidenceKind') == 'positive']
        research_negative = [m for m in research_memories if (m.get('metadata') or {}).get('evidenceKind') == 'negative']
        research_best = [m for m in research_memories if m.get('memoryType') == 'research_best_practice']
        research_contracts = [m for m in research_memories if m.get('memoryType') == 'research_contract']
        # Explicit memories: all (max 5)
        # Procedural: most recent 3
        # Episodic: most recent 1
        if mode_is_research:
            memories = (explicit[:5] + research_best[:3] + research_negative[:4] + research_positive[:4] + research_contracts[:2] + procedural[:3] + episodic[:1])[:18]
        else:
            strong_research = [
                m for m in (research_best + research_positive + research_negative)
                if float((m.get('metadata') or {}).get('retentionScore') or 0) >= 0.55
                and (m.get('metadata') or {}).get('status') not in {'superseded', 'archived'}
            ][:5]
            memories = (explicit[:5] + strong_research + procedural[:3] + episodic[:1])[:12]

        return {
            **context,
            'sessionId': session_id,
            'projectId': project_id,
            'sessionWorkspace': str(workspace),
            'workflowState': workflow.get('state') or {},
            'sessionSummary': session_summary,
            'recentMessages': [
                {'role': row.get('role'), 'content': compact_text(row.get('content') or '', 1200)}
                for row in messages
            ],
            'recentToolResults': [
                {
                    'toolName': row.get('tool_name'),
                    'status': row.get('status'),
                    'result': summarize_tool_result(_load_json(row.get('result'), row.get('result')), 1600),
                    'error': row.get('error'),
                    'artifactId': row.get('artifact_id'),
                }
                for row in tool_calls
            ],
            'recentArtifacts': [
                {'id': row.get('artifact_id'), 'name': row.get('name'), 'type': row.get('type'), 'path': row.get('path')}
                for row in artifacts
            ],
            'hpcJobs': hpc_jobs,
            'recipes': recipes,
            'literature': literature,
            'projectMemories': memories,
            'researchMemory': {
                'contracts': research_contracts[:3],
                'positiveInsights': research_positive[:6],
                'negativeInsights': research_negative[:6],
                'bestPractices': research_best[:4],
            },
            'activeResearch': research_bundle,
            'activeSkillInfo': active_skill,
        }

    def initial_state(self, *, session_id: str, project_id: str, message: str, context: dict, skill_name: str) -> dict:
        now = int(time.time() * 1000)
        previous = {}
        with get_db() as db:
            existing = db.get_agent_workflow_state(session_id)
            if existing:
                previous = existing.get('state') or {}

        completed = list(previous.get('completedSteps') or [])
        state = {
            **previous,
            'intent': infer_intent(message, skill_name),
            'activeSkill': skill_name,
            'activeStructureId': context.get('structureId') or context.get('structure_id') or previous.get('activeStructureId'),
            'activeLiteratureId': context.get('activeLiteratureId') or previous.get('activeLiteratureId'),
            'activeRecipeId': context.get('activeRecipeId') or previous.get('activeRecipeId'),
            'completedSteps': completed,
            'missingParameters': previous.get('missingParameters') or [],
            'pendingConfirmations': previous.get('pendingConfirmations') or [],
            'lastArtifacts': previous.get('lastArtifacts') or [],
            'hpcJobs': previous.get('hpcJobs') or [],
            'updatedAt': now,
        }
        return state

    def save_state(self, session_id: str, project_id: str, state: dict) -> dict:
        with get_db() as db:
            return db.save_agent_workflow_state(session_id, project_id, state)

    def update_memory_after_run(self, *, session_id: str, project_id: str, user_message: str, assistant_text: str, tool_results: list[dict], turn_id: str = '') -> list[dict]:
        summary = build_session_summary(user_message, assistant_text, tool_results)
        if not summary:
            return []
        now = int(time.time() * 1000)
        writes = []
        statuses = [(r.get('status') or '').lower() for r in tool_results]
        has_failure = any(status in {'failed', 'error', 'rejected'} for status in statuses)
        has_success = any(status in {'completed', 'success', 'ok'} for status in statuses)
        evidence_kind = 'negative' if has_failure and not has_success else 'positive' if has_success and not has_failure else 'mixed' if tool_results else 'neutral'
        tool_signatures = [
            f"{r.get('tool_name') or r.get('toolName') or 'tool'}:{r.get('status') or 'unknown'}"
            for r in tool_results[:12]
        ]
        with get_db() as db:
            db.save_session_summary(session_id, project_id, summary)
            episode = db.upsert_project_memory(
                project_id,
                'session_episode',
                f'Session {session_id[-8:]}',
                summary,
                {
                    'tier': 'episodic',
                    'confidence': 0.7 if tool_results else 0.58,
                    'sessionId': session_id,
                    'toolCount': len(tool_results),
                    'source': 'agent_run',
                    'autoGenerated': True,
                    'reversible': True,
                    'status': 'active' if tool_results else 'draft',
                    'evidenceKind': evidence_kind,
                    'toolSignatures': tool_signatures,
                    'sourceSessionId': session_id,
                    'lastConfirmedAt': now,
                },
                memory_id=f'episode-{turn_id or session_id}',
            )
            writes.append(episode)
            db.add_memory_evidence(
                evidence_id=f'turn-{turn_id or session_id}-episode',
                memory_id=episode['memoryId'], project_id=project_id,
                session_id=session_id, turn_id=turn_id,
                outcome=evidence_kind if evidence_kind in {'positive', 'negative'} else 'neutral',
            )
            if tool_results:
                successful_tools = [
                    r.get('tool_name') or r.get('toolName')
                    for r in tool_results
                    if (r.get('status') or '').lower() in {'completed', 'success', 'ok'}
                ]
                procedure = db.upsert_project_memory(
                    project_id,
                    'workflow_pattern',
                    f'Agent run {session_id[-8:]}',
                    build_procedural_memory(user_message, assistant_text, tool_results),
                    {
                        'tier': 'procedural',
                        'confidence': 0.78 if successful_tools else 0.55,
                        'sessionId': session_id,
                        'toolCount': len(tool_results),
                        'tools': successful_tools,
                        'source': 'tool_execution',
                        'autoGenerated': True,
                        'reversible': True,
                        'status': 'active' if successful_tools and not has_failure else 'draft',
                        'evidenceKind': evidence_kind,
                        'toolSignatures': tool_signatures,
                        'sourceSessionId': session_id,
                        'lastConfirmedAt': now,
                    },
                    memory_id=f'procedure-{turn_id or session_id}',
                )
                writes.append(procedure)
                for index, result in enumerate(tool_results):
                    call_id = str(result.get('call_id') or result.get('callId') or '')
                    status = str(result.get('status') or '').lower()
                    outcome = 'positive' if status in {'completed', 'success', 'ok'} else 'negative' if status in {'failed', 'error', 'rejected'} else 'neutral'
                    artifact = result.get('artifact') or {}
                    db.add_memory_evidence(
                        evidence_id=f'{procedure["memoryId"]}-call-{call_id or index}-{outcome}',
                        memory_id=procedure['memoryId'], project_id=project_id,
                        session_id=session_id, turn_id=turn_id, call_id=call_id,
                        artifact_id=str(artifact.get('id') or ''), outcome=outcome,
                    )
        return writes


def infer_intent(message: str, skill_name: str) -> str:
    text = (message or '').lower()
    if 'pdf' in text or '文献' in text or 'paper' in text:
        return 'extract_literature_parameters'
    if 'vasp' in text or '吸附能' in text:
        return 'vasp_adsorption_energy'
    if 'cif' in text or '原子' in text or 'atom' in text:
        return 'cif_review_or_edit'
    if 'hpc' in text or 'ssh' in text or 'slurm' in text:
        return 'hpc_job_operation'
    if 'research' in text or 'arbor' in text or '优化' in text or '假设' in text:
        return 'research_idea_tree'
    return skill_name.replace('-', '_')


def build_session_summary(user_message: str, assistant_text: str, tool_results: list[dict]) -> str:
    """Generate a compact LLM-refined summary of a single agent run."""
    tools = []
    for r in tool_results[:8]:
        name = r.get('tool_name') or r.get('toolName') or '?'
        status = r.get('status') or '?'
        artifact = r.get('artifact') or {}
        art_name = artifact.get('name') or artifact.get('path') or ''
        tools.append((name, status, art_name))

    tool_line = '; '.join(f'{n}→{s}{" ("+a+")" if a else ""}' for n, s, a in tools) if tools else 'none'
    um = compact_text((user_message or '').strip(), 600)
    am = compact_text((assistant_text or '').strip(), 800)
    return f'User: {um} | Tools: {tool_line} | Result: {am}'


def build_procedural_memory(user_message: str, assistant_text: str, tool_results: list[dict]) -> str:
    lines = []
    if user_message:
        lines.append('Goal: ' + compact_text(user_message, 500))
    for index, result in enumerate(tool_results[:12], start=1):
        tool_name = result.get('tool_name') or result.get('toolName') or 'tool'
        status = result.get('status') or 'unknown'
        artifact = result.get('artifact') or {}
        artifact_name = artifact.get('name') or artifact.get('path') or ''
        lines.append(f'{index}. {tool_name} -> {status}' + (f' artifact={artifact_name}' if artifact_name else ''))
    if assistant_text:
        lines.append('Outcome: ' + compact_text(assistant_text, 800))
    return '\n'.join(lines)


def _load_json(value: Any, fallback: Any = None) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except Exception:
        return fallback
