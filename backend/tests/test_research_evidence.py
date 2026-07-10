from __future__ import annotations

import pytest

from app.db import get_db, init_db
from app.services.research_runtime import ResearchRuntime


def _runtime(tmp_path) -> ResearchRuntime:
    init_db(str(tmp_path / 'research.db'))
    return ResearchRuntime(tmp_path)


def _call(project_id: str, call_id: str, status: str = 'completed') -> None:
    with get_db() as db:
        db.execute_tool_result(
            call_id, 'validate', {}, {'ok': status == 'completed'} if status == 'completed' else None,
            status, project_id=project_id, error='failed' if status == 'failed' else None,
        )


def test_client_claims_are_not_evidence_and_cross_run_nodes_are_rejected(tmp_path):
    runtime = _runtime(tmp_path)
    first = runtime.create_run({'projectId': 'p1', 'runId': 'r1', 'objective': 'first'})
    second = runtime.create_run({'projectId': 'p1', 'runId': 'r2', 'objective': 'second'})
    node = runtime.cycle(first['run']['runId'])['createdNodes'][0]

    result = runtime.dispatch('r1', node['nodeId'], {
        'success': True, 'score': 1.0, 'metrics': {'validated': True}, 'artifactIds': ['made-up'],
    })
    assert result['requiresEvidence'] is True
    assert result['memory'] is None

    with pytest.raises(ValueError, match='does not belong'):
        runtime.dispatch(second['run']['runId'], node['nodeId'], {})


def test_best_practice_requires_two_distinct_verified_experiments(tmp_path):
    runtime = _runtime(tmp_path)
    runtime.create_run({'projectId': 'p1', 'runId': 'r1', 'objective': 'optimize'})
    node = runtime.cycle('r1')['createdNodes'][0]
    _call('p1', 'positive-1')
    _call('p1', 'positive-2')

    runtime.dispatch('r1', node['nodeId'], {'evidenceRefs': {'callIds': ['positive-1']}})
    runtime.dispatch('r1', node['nodeId'], {'evidenceRefs': {'callIds': ['positive-1']}})
    with get_db() as db:
        assert db.list_project_memories('p1', memory_type='research_best_practice', limit=10) == []

    runtime.dispatch('r1', node['nodeId'], {'evidenceRefs': {'callIds': ['positive-2']}})
    with get_db() as db:
        best = db.list_project_memories('p1', memory_type='research_best_practice', limit=10)
        evidence = db.list_memory_evidence(best[0]['memoryId'])
    assert len(best) == 1
    assert len(evidence) == 2


def test_cycle_budget_and_report_stage_are_enforced(tmp_path):
    runtime = _runtime(tmp_path)
    runtime.create_run({
        'projectId': 'p1', 'runId': 'r1', 'objective': 'bounded',
        'budget': {'maxCycles': 1, 'maxIdeasPerCycle': 2},
    })
    cycle = runtime.cycle('r1')
    assert len(cycle['createdNodes']) == 2
    with pytest.raises(ValueError, match='budget exhausted'):
        runtime.cycle('r1')

    draft = runtime.report('r1')
    assert draft['status'] == 'draft'
    with get_db() as db:
        summary = db.get_project_memory('research-final-r1')
    assert summary['metadata']['status'] == 'draft'

    _call('p1', 'positive-final')
    runtime.dispatch('r1', cycle['createdNodes'][0]['nodeId'], {
        'evidenceRefs': {'callIds': ['positive-final']},
    })
    with get_db() as db:
        second = db.get_research_node(cycle['createdNodes'][1]['nodeId'])
        db.save_research_node({**second, 'status': 'pruned'})
    runtime.complete('r1')
    final = runtime.report('r1')
    assert final['status'] == 'final'
    with get_db() as db:
        summary = db.get_project_memory('research-final-r1')
    assert summary['metadata']['status'] == 'active'
