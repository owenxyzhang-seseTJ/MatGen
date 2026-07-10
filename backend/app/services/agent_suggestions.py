"""Arbor-style proactive suggestion engine for MatGen agent.

After any agent run, analyzes project state and memory to suggest
the most logical next research step -- mirroring Arbor's self-organized
research lifecycle.
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from ..db import get_db


def generate_suggestions(
    project_id: str,
    session_id: str | None = None,
    structure_id: str | None = None,
) -> list[dict]:
    """Generate proactive next-step suggestions based on project state and memory.

    Returns a list of suggestion dicts sorted by priority.
    """
    suggestions: list[dict] = []
    with get_db() as db:
        structures = db.list_project_structures(project_id)
        memories = db.list_project_memories(project_id, limit=30)
        recipes = db.list_compute_recipes(project_id)
        literature = db.list_literature_items(project_id)
        hpc_jobs = db.list_hpc_jobs(project_id=project_id)
        runs = db.list_research_runs(project_id)
    has_structure = bool(structures)
    active_structure = structures[0] if structures else None
    has_recipe = bool(recipes)
    has_literature = bool(literature)
    active_hpc = [j for j in hpc_jobs if j.get('status') in {'submitted', 'running', 'queued'}]
    has_active_hpc = bool(active_hpc)
    active_research = [r for r in runs if r.get('status') == 'active']
    has_active_research = bool(active_research)

    # Negative insight -> suggest review
    negative_memories = [
        m for m in memories
        if m.get('memoryType') == 'research_insight_negative'
        and (m.get('metadata') or {}).get('evidenceKind') == 'negative'
    ]
    if negative_memories:
        latest = negative_memories[0]
        suggestions.append({
            'id': 'avoid_failed',
            'type': 'negative_insight',
            'priority': 80,
            'title': 'Review failed attempt',
            'description': 'A previous "%s" did not succeed. Review before repeating.' % latest.get('title', 'attempt'),
            'action': {'type': 'show_memory', 'memoryId': latest.get('memoryId')},
        })

    # Unapplied recipe -> suggest apply
    if has_recipe:
        suggestions.append({
            'id': 'apply_recipe',
            'type': 'recipe',
            'priority': 70,
            'title': 'Run computation from saved recipe',
            'description': 'Apply saved recipe "%s" to draft a workflow.' % recipes[0].get('name', ''),
            'action': {'type': 'slash', 'value': '/literature apply ' + (recipes[0].get('recipeId', ''))},
        })

    # Unextracted literature -> suggest extract
    if has_literature:
        pending = [l for l in literature if not l.get('recipeExtracted')]
        if pending:
            suggestions.append({
                'id': 'extract_literature',
                'type': 'literature',
                'priority': 65,
                'title': 'Extract parameters from imported PDF',
                'description': 'Extract computational parameters from "%s".' % pending[0].get('title', 'Untitled'),
                'action': {'type': 'slash', 'value': '/literature extract %s' % pending[0].get('literatureId', '')},
            })

    # Structure-loaded computation suggestions
    if has_structure and active_structure:
        meta = active_structure.get('metadata') or {}
        formula = meta.get('formula', '') if isinstance(meta, dict) else ''
        name = active_structure.get('name', 'structure')
        label = formula or name
        suggestions.append({
            'id': 'raspa_isotherm',
            'type': 'computation',
            'priority': 60,
            'title': 'Run RASPA adsorption isotherm',
            'description': 'Start N2 adsorption isotherm on %s.' % label,
            'action': {'type': 'slash', 'value': '/raspa Run N2 adsorption at 77 K from 0 to 1 bar'},
        })
        suggestions.append({
            'id': 'vasp_energy',
            'type': 'computation',
            'priority': 55,
            'title': 'Calculate VASP adsorption energy',
            'description': 'Prepare guest adsorption calculation on %s.' % label,
            'action': {'type': 'slash', 'value': '/vasp Prepare guest adsorption energy calculation'},
        })

    # Active research run -> suggest dispatch or next cycle
    if has_active_research:
        run = active_research[0]
        all_nodes = []
        with get_db() as db:
            all_nodes = db.list_research_nodes(run.get('runId'))
        pending_nodes = [n for n in (all_nodes or []) if n.get('status') in {'pending', 'running', 'pending_evidence'}]
        if pending_nodes:
            suggestions.append({
                'id': 'dispatch_node',
                'type': 'research',
                'priority': 90,
                'title': 'Validate research hypothesis',
                'description': 'Hypothesis "%s" is ready for validation.' % pending_nodes[0].get('title', ''),
                'action': {'type': 'research_dispatch', 'runId': run.get('runId'),
                           'nodeId': pending_nodes[0].get('nodeId')},
            })
        else:
            suggestions.append({
                'id': 'next_cycle',
                'type': 'research',
                'priority': 85,
                'title': 'Run next research cycle',
                'description': 'All hypotheses dispatched. Generate a new cycle of ideas.',
                'action': {'type': 'research_cycle', 'runId': run.get('runId')},
            })

    # Active HPC -> suggest check
    if has_active_hpc:
        job = active_hpc[0]
        job_id = job.get('jobId') or job.get('job_id') or ''
        suggestions.append({
            'id': 'check_hpc',
            'type': 'hpc',
            'priority': 95,
            'title': 'Check HPC job status',
            'description': 'Job %s is still running. Check progress.' % (job_id or '?'),
            'action': {'type': 'slash', 'value': '/hpc check ' + job_id},
        })

    # Onboarding fallbacks
    if not has_structure:
        suggestions.append({
            'id': 'import_structure',
            'type': 'onboarding',
            'priority': 50,
            'title': 'Import a crystal structure',
            'description': 'Import a CIF or POSCAR to begin computations.',
            'action': {'type': 'import_structure'},
        })
    elif not has_literature:
        suggestions.append({
            'id': 'import_literature',
            'type': 'onboarding',
            'priority': 40,
            'title': 'Import a research paper',
            'description': 'Upload a PDF to extract computational parameters.',
            'action': {'type': 'import_literature'},
        })

    suggestions.sort(key=lambda s: s.get('priority', 0), reverse=True)
    # Research continuation — always check for unfinished research
    try:
        continuation = get_research_continuation(project_id)
        if continuation and not has_active_research:
            if continuation['nextAction'] == 'dispatch':
                suggestions.insert(0, {
                    'id': 'continue_research_dispatch',
                    'type': 'research',
                    'priority': 88,
                    'title': 'Continue research: %s' % continuation.get('title', ''),
                    'description': 'You have an active research run. %s' % continuation.get('progress', ''),
                    'action': {'type': 'research_dispatch',
                               'runId': continuation.get('runId'),
                               'nodeId': continuation.get('nextNodeId')},
                })
            elif continuation['nextAction'] == 'cycle':
                suggestions.insert(0, {
                    'id': 'continue_research_cycle',
                    'type': 'research',
                    'priority': 83,
                    'title': 'Research cycle ready',
                    'description': continuation.get('progress', 'Ready for the next cycle of hypotheses.'),
                    'action': {'type': 'research_cycle', 'runId': continuation.get('runId')},
                })
    except Exception:
        pass
    return suggestions[:6]


def update_belief_after_dispatch(
    project_id: str,
    run_id: str,
    node_id: str,
    success: bool,
    score: float,
    insight: str,
):
    """Update confidence in related memories when a research node is dispatched.

    Arbor-style: when evidence supports or falsifies a hypothesis, propagate
    belief update to related memories to keep the knowledge base consistent.
    """
    with get_db() as db:
        node = db.get_research_node(node_id)
        memories = db.list_project_memories(project_id, source='research_node', limit=60)
        if not node:
            return
        hypothesis_text = (node.get('hypothesis') or '').lower()
        title_text = (node.get('title') or '').lower()
        now_ms = int(time.time() * 1000)

        for mem in memories:
            meta = mem.get('metadata') or {}
            mem_id = mem.get('memoryId')
            if not mem_id:
                continue
            if meta.get('nodeId') == node_id:
                continue

            mem_type = mem.get('memoryType', '')
            mem_title = (mem.get('title') or '').lower()
            mem_content = (mem.get('content') or '').lower()

            # Check for shared terms between hypothesis and existing memory
            shared = set(hypothesis_text.split()) & set(mem_content.split())
            if len(shared) < 2:
                shared = set(title_text.split()) & set(mem_title.split())
            if len(shared) < 2:
                continue

            current = max(0.05, float(meta.get('confidence') or 0.5))
            if mem_type == 'research_insight_positive' and success:
                new_conf = min(0.95, current + 0.06 * score)
            elif mem_type == 'research_insight_negative' and not success:
                new_conf = min(0.95, current + 0.05 * (1 - score))
            elif mem_type == 'research_insight_positive' and not success:
                new_conf = max(0.1, current - 0.08)
            elif mem_type == 'research_insight_negative' and success:
                new_conf = max(0.1, current - 0.06)
            else:
                new_conf = current

            meta['confidence'] = round(new_conf, 3)
            meta['lastBeliefUpdateAt'] = now_ms
            meta['observedCount'] = int(meta.get('observedCount') or 0) + 1
            db.update_project_memory_metadata(mem_id, meta)


def update_belief_after_session(
    project_id: str,
    session_id: str,
    tool_results: list[dict],
):
    """After a session completes, check if tool failures contradict best practices."""
    if not tool_results:
        return
    failed = [r for r in tool_results if (r.get('status') or '').lower() in {'failed', 'error'}]
    if not failed:
        return
    with get_db() as db:
        best = [m for m in db.list_project_memories(project_id, source='research_node', limit=60)
                if m.get('memoryType') == 'research_best_practice']
        if not best:
            return
        now_ms = int(time.time() * 1000)
        for bp in best:
            meta = bp.get('metadata') or {}
            mem_id = bp.get('memoryId')
            if not mem_id:
                continue
            current = max(0.05, float(meta.get('confidence') or 0.5))
            new_conf = max(0.05, current - 0.03 * len(failed))
            meta['confidence'] = round(new_conf, 3)
            meta['lastBeliefUpdateAt'] = now_ms
            db.update_project_memory_metadata(mem_id, meta)


def detect_knowledge_conflicts(
    project_id: str,
    score: float,
    success: bool,
    insight_text: str,
) -> list[dict]:
    """Detect if a new result contradicts existing project memories.

    Returns a list of conflicting memories with their details.
    Used by research_runtime.dispatch to surface contradictions.
    """
    conflicts = []
    with get_db() as db:
        memories = db.list_project_memories(project_id, source='research_node', limit=100)
        best_practices = [m for m in memories if m.get('memoryType') == 'research_best_practice'
                          and float((m.get('metadata') or {}).get('score', 0)) >= 0.6]
        if success or not best_practices:
            return conflicts
        # A failure against a high-confidence best practice is a conflict
        for bp in best_practices:
            conf = float((bp.get('metadata') or {}).get('confidence', 0.5))
            if conf >= 0.7 and score < 0.4:
                conflicts.append({
                    'memoryId': bp.get('memoryId'),
                    'title': bp.get('title', ''),
                    'confidence': conf,
                    'description': f'Best practice (conf={conf:.2f}) suggests this approach works, '
                                   f'but the current attempt failed (score={score:.2f}). May need different parameters.',
                })
        # Check for contradictory positive/negative insights
        positive = [m for m in memories if m.get('memoryType') == 'research_insight_positive']
        negative = [m for m in memories if m.get('memoryType') == 'research_insight_negative']
        for p in positive[:5]:
            p_score = float((p.get('metadata') or {}).get('score', 0))
            if p_score >= 0.7 and not success:
                conflicts.append({
                    'memoryId': p.get('memoryId'),
                    'title': p.get('title', 'Positive insight'),
                    'confidence': p_score,
                    'description': 'A previous positive insight conflicts with this failure. '
                                   'The parameters may differ significantly.',
                })
    return conflicts


def consolidate_memories(project_id: str, limit: int = 30) -> int:
    """Consolidate related episodic/procedural memories into higher-tier insights.

    Arbor-style: find related session_episode and workflow_pattern memories,
    merge them into a procedural memory with higher confidence when patterns
    repeat across multiple sessions.

    Returns the number of consolidated memories created.
    """
    with get_db() as db:
        episodes = db.list_project_memories(project_id, memory_type='session_episode', limit=limit)
        procedure = db.list_project_memories(project_id, memory_type='workflow_pattern', limit=limit)
    if not episodes and not procedure:
        return 0
    now_ms = int(time.time() * 1000)
    all_recent = [
        memory for memory in (episodes or []) + (procedure or [])
        if (memory.get('metadata') or {}).get('status', 'active') == 'active'
        and (memory.get('metadata') or {}).get('evidenceKind') == 'positive'
    ]
    # Group by topic (extract shared terms from titles)
    topic_groups: dict[str, list[dict]] = {}
    for mem in all_recent:
        title = (mem.get('title') or '').lower()
        content = (mem.get('content') or '').lower()
        key_tokens = set()
        for token in ['raspa', 'vasp', 'n2', 'co2', 'adsorption', 'isotherm', 'energy',
                      'cif', 'edit', 'structure', 'slab', 'surface', 'amorphous',
                      'ssh', 'hpc', 'slurm', 'job', 'lammps', 'cp2k', 'gaussian']:
            if token in title or token in content:
                key_tokens.add(token)
        if key_tokens:
            topic = '_'.join(sorted(key_tokens))
            topic_groups.setdefault(topic, []).append(mem)
    consolidated = 0
    for topic, group in topic_groups.items():
        sources: dict[str, dict] = {}
        for memory in group:
            meta = memory.get('metadata') or {}
            source_id = str(
                meta.get('sourceSessionId') or meta.get('sessionId')
                or meta.get('experimentId') or memory.get('memoryId') or ''
            )
            if source_id:
                sources[source_id] = memory
        if len(sources) < 2:
            continue
        try:
            selected = list(sources.values())
            avg_conf = sum(float(m.get('metadata', {}).get('confidence', 0.5) or 0.5) for m in selected) / len(selected)
            new_conf = min(0.88, avg_conf + 0.08)
            titles = [m.get('title', '') for m in selected[:5]]
            summary = ' | '.join(titles[:3])
            memory_id = f'consolidated-{topic}'
            with get_db() as db:
                previous_evidence = {row.get('evidence_id') for row in db.list_memory_evidence(memory_id)}
                evidence_ids = {f'{memory_id}-source-{source_id}' for source_id in sources}
                if evidence_ids and evidence_ids.issubset(previous_evidence):
                    continue
                consolidated_memory = db.upsert_project_memory(
                    project_id, 'workflow_pattern',
                    f'Consolidated: {topic}',
                    f'Consolidated from {len(sources)} independent sessions/experiments: {summary}',
                    {'tier': 'procedural', 'source': 'consolidation',
                     'confidence': round(new_conf, 3), 'status': 'active',
                     'evidenceKind': 'positive', 'score': round(new_conf, 3),
                     'observedCount': len(sources),
                     'consolidatedAt': now_ms},
                    memory_id=memory_id,
                )
                for source_id, source_memory in sources.items():
                    db.add_memory_evidence(
                        evidence_id=f'{memory_id}-source-{source_id}',
                        memory_id=consolidated_memory['memoryId'], project_id=project_id,
                        session_id=str((source_memory.get('metadata') or {}).get('sourceSessionId') or ''),
                        outcome='positive', metadata={'sourceMemoryId': source_memory.get('memoryId')},
                    )
            consolidated += 1
        except Exception:
            continue
    return consolidated


def get_research_continuation(project_id: str) -> dict | None:
    """Check if there is an active research run to continue.

    Returns a dict with run info and next action, or None.
    Used by the agent harness to auto-suggest research continuation
    when a new session starts.
    """
    with get_db() as db:
        runs = db.list_research_runs(project_id)
    active = [r for r in runs if r.get('status') == 'active']
    if not active:
        return None
    run = active[0]
    with get_db() as db:
        nodes = db.list_research_nodes(run.get('runId'))
    hypo_nodes = [n for n in nodes if (n.get('metadata') or {}).get('kind') == 'hypothesis']
    pending = [n for n in hypo_nodes if n.get('status') in {'pending', 'running', 'pending_evidence'}]
    validated = [n for n in hypo_nodes if n.get('status') in {'validated', 'completed'}]
    failed = [n for n in hypo_nodes if n.get('status') == 'failed']

    if pending:
        next_node = pending[0]
        return {
            'runId': run.get('runId'),
            'title': run.get('title'),
            'objective': run.get('objective'),
            'nextAction': 'dispatch',
            'nextNodeTitle': next_node.get('title'),
            'nextNodeId': next_node.get('nodeId'),
            'progress': f'{len(validated) + len(failed)}/{len(hypo_nodes)} hypotheses evaluated',
        }
    if hypo_nodes and not pending:
        return {
            'runId': run.get('runId'),
            'title': run.get('title'),
            'objective': run.get('objective'),
            'nextAction': 'cycle',
            'progress': f'All {len(hypo_nodes)} hypotheses evaluated. Ready for next cycle.',
        }
    return None
