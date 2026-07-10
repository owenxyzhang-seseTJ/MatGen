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
                    {
                        'tier': 'episodic', 'source': 'agent_run', 'confidence': 0.7,
                        'status': 'active', 'evidenceKind': 'positive', 'sourceSessionId': f's{idx}',
                    },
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
    with get_db() as db:
        db.execute_tool_result('positive-1', 'validate_route', {}, {'ok': True}, 'completed', project_id='p1')
        db.execute_tool_result('positive-2', 'validate_route', {}, {'ok': True}, 'completed', project_id='p1')
    runtime.dispatch(run_id, first_node, {'insight': 'baseline route works', 'evidenceRefs': {'callIds': ['positive-1']}})
    runtime.dispatch(run_id, first_node, {'insight': 'baseline route repeats', 'evidenceRefs': {'callIds': ['positive-2']}})

    second_cycle = runtime.cycle(run_id)
    cycle_numbers = {(node['metadata'] or {}).get('cycle') for node in second_cycle['createdNodes']}
    assert cycle_numbers == {2}
    failed_node = second_cycle['createdNodes'][0]['nodeId']
    with get_db() as db:
        db.execute_tool_result('negative-1', 'validate_route', {}, None, 'failed', project_id='p1', error='failed')
    runtime.dispatch(run_id, failed_node, {'insight': 'same route now fails', 'evidenceRefs': {'callIds': ['negative-1']}})

    with get_db() as db:
        conflicts = db.list_project_memories('p1', source='research_conflict', limit=10)
    assert len(conflicts) == 1
    assert conflicts[0]['title'] == 'Verified knowledge conflict'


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
    assert result['node']['status'] == 'pending_evidence'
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


def test_current_cjk_request_drives_memory_ranking(tmp_path):
    _init(tmp_path)
    builder = AgentContextBuilder(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        db.create_session('s1', 'p1')
        db.save_project_memory('p1', 'note', 'HPC queue', '检查 Slurm 排队状态')
        db.save_project_memory('p1', 'note', '吸附能参数', '吸附能计算使用已确认参数')
    context = builder.build(
        session_id='s1', project_id='p1',
        context={'currentUserMessage': '请继续吸附能计算'}, workspace=tmp_path,
        active_skill={'name': 'general'},
    )
    assert context['projectMemories'][0]['title'] == '吸附能参数'


def test_memory_evidence_is_idempotent_per_turn(tmp_path):
    _init(tmp_path)
    builder = AgentContextBuilder(tmp_path)
    with get_db() as db:
        db.create_project('p1', 'P1')
        db.create_session('s1', 'p1')
    kwargs = {
        'session_id': 's1', 'project_id': 'p1', 'turn_id': 't1',
        'user_message': 'run', 'assistant_text': 'done',
        'tool_results': [{'call_id': 'c1', 'tool_name': 'safe', 'status': 'completed'}],
    }
    builder.update_memory_after_run(**kwargs)
    builder.update_memory_after_run(**kwargs)
    with get_db() as db:
        evidence = db.list_memory_evidence('procedure-t1')
        memory = db.get_project_memory('procedure-t1')
    assert len(evidence) == 1
    assert memory['metadata']['observedCount'] == 1
