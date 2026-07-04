"""Focused tests for project memory lifecycle and self-evolution helpers."""
from __future__ import annotations

import asyncio

from app.db import get_db, init_db
from app.services.agent_context import AgentContextBuilder
from app.services.agent_suggestions import consolidate_memories, generate_suggestions
from app.services.plan_runtime import PlanRuntime
from app.services.research_runtime import ResearchRuntime
from app.tools.memory_tools import SearchMemoriesTool


def _init(tmp_path):
    init_db(str(tmp_path / 'urania-test.db'))


def test_consolidate_memories_creates_workflow_pattern(tmp_path):
    _init(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        for idx in range(2):
            db.upsert_project_memory(
                'p1',
                'session_episode',
                f'RASPA adsorption run {idx}',
                'RASPA N2 adsorption workflow succeeded.',
                {'tier': 'episodic', 'source': 'agent_run', 'confidence': 0.7},
            )

    assert consolidate_memories('p1') == 1

    with get_db() as db:
        rows = db.list_project_memories('p1', memory_type='workflow_pattern', source='consolidation', limit=10)
    assert len(rows) == 1
    assert rows[0]['title'].startswith('Consolidated:')


def test_filtered_memory_query_does_not_limit_before_metadata_filters(tmp_path):
    _init(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        for idx in range(25):
            db.upsert_project_memory(
                'p1',
                'note',
                f'recent {idx}',
                'not research',
                {'tier': 'explicit', 'source': 'manual'},
            )
        db.upsert_project_memory(
            'p1',
            'research_best_practice',
            'older research match',
            'Use saved force-field parameters.',
            {'tier': 'procedural', 'source': 'research_node', 'evidenceKind': 'positive'},
            memory_id='research-match',
        )

    with get_db() as db:
        rows = db.list_project_memories('p1', source='research', limit=1)

    assert [row['memoryId'] for row in rows] == ['research-match']


def test_archived_and_superseded_memories_are_not_injected_into_agent_context(tmp_path):
    _init(tmp_path)
    builder = AgentContextBuilder(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        db.create_session('s1', 'p1')
        db.save_project_memory('p1', 'note', 'active note', 'keep this')
        archived = db.save_project_memory('p1', 'note', 'archived note', 'do not inject')
        superseded = db.save_project_memory('p1', 'note', 'superseded note', 'do not inject')
        db.update_project_memory_metadata(archived['memoryId'], {'status': 'archived'})
        db.update_project_memory_metadata(superseded['memoryId'], {'status': 'superseded'})

    context = builder.build(
        session_id='s1',
        project_id='p1',
        context={},
        workspace=tmp_path,
        active_skill={'name': 'general'},
    )
    titles = {memory['title'] for memory in context['projectMemories']}
    assert titles == {'active note'}


def test_search_memories_empty_query_returns_string_content(tmp_path):
    _init(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        db.save_project_memory('p1', 'note', 'manual preference', 'Use ENCUT 520 eV.')
        archived = db.save_project_memory('p1', 'note', 'old preference', 'Use ENCUT 400 eV.')
        db.update_project_memory_metadata(archived['memoryId'], {'status': 'archived'})

    result = asyncio.run(SearchMemoriesTool().execute({'project_id': 'p1', 'query': ''}))
    assert result.data['count'] == 1
    assert result.data['results'][0]['content'] == 'Use ENCUT 520 eV.'


def test_hpc_suggestion_uses_camel_case_job_id(tmp_path):
    _init(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        db.save_hpc_job({'jobId': '12345', 'projectId': 'p1', 'status': 'running'})

    suggestions = generate_suggestions('p1')
    hpc = next(item for item in suggestions if item['id'] == 'check_hpc')
    assert hpc['description'] == 'Job 12345 is still running. Check progress.'
    assert hpc['action']['value'] == '/hpc check 12345'


def test_research_failure_records_conflict_memory_against_best_practice(tmp_path):
    _init(tmp_path)
    runtime = ResearchRuntime(tmp_path)
    created = runtime.create_run({'projectId': 'p1', 'runId': 'r1', 'objective': 'optimize RASPA workflow'})
    run_id = created['run']['runId']
    first_cycle = runtime.cycle(run_id)
    first_node = first_cycle['createdNodes'][0]['nodeId']
    runtime.dispatch(run_id, first_node, {
        'success': True,
        'score': 0.9,
        'insight': 'baseline route works',
        'metrics': {'score': 0.9, 'validated': True},
    })

    second_cycle = runtime.cycle(run_id)
    cycle_numbers = {(node['metadata'] or {}).get('cycle') for node in second_cycle['createdNodes']}
    assert cycle_numbers == {2}
    failed_node = second_cycle['createdNodes'][0]['nodeId']
    runtime.dispatch(run_id, failed_node, {'success': False, 'score': 0.1, 'insight': 'same route now fails'})

    with get_db() as db:
        conflicts = db.list_project_memories('p1', source='research_conflict', limit=10)
    assert len(conflicts) == 1
    assert conflicts[0]['title'] == 'Knowledge conflict detected'


def test_research_dispatch_without_evidence_does_not_promote_memory(tmp_path):
    _init(tmp_path)
    runtime = ResearchRuntime(tmp_path)
    created = runtime.create_run({'projectId': 'p1', 'runId': 'r1', 'objective': 'optimize RASPA workflow'})
    run_id = created['run']['runId']
    first_cycle = runtime.cycle(run_id)
    first_node = first_cycle['createdNodes'][0]['nodeId']

    result = runtime.dispatch(run_id, first_node, {'status': 'running'})

    assert result['requiresEvidence'] is True
    assert result['memory'] is None
    assert result['node']['status'] == 'running'
    with get_db() as db:
        best = db.list_project_memories('p1', memory_type='research_best_practice', limit=10)
    assert best == []


def test_plan_generated_step_ids_chain_to_previous_generated_step(tmp_path):
    _init(tmp_path)
    plan = PlanRuntime(tmp_path).create_plan({
        'projectId': 'p1',
        'planId': 'plan-1',
        'goal': 'prepare inputs',
        'steps': [
            {'title': 'Inspect structure'},
            {'title': 'Draft input'},
            {'title': 'Review parameters'},
        ],
    })

    parents = []
    with get_db() as db:
        for step in plan['steps']:
            parents.append(db.get_research_node(step['stepId'])['parentId'])
    assert parents == ['node-plan-1-root', 'plan-1-step-1', 'plan-1-step-2']
