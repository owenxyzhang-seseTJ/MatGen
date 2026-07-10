from __future__ import annotations

import asyncio
import json

import pytest

from app.db import get_db, init_db
from app.services.agent_harness import AgentHarness
from app.services.urania_planner import (
    SessionDoneEvent, TextDeltaEvent, TextDoneEvent, ToolCallEvent,
)
from app.tools import BaseTool, RiskInfo, ToolRegistry, ToolResult


class HighRiskTool(BaseTool):
    name = 'high_risk_contract'
    description = 'high risk test'
    schema_ = {'type': 'object', 'properties': {}}

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('high', True, 'high risk')

    async def execute(self, params: dict) -> ToolResult:
        return ToolResult(data={'ok': True})


class BrokenRiskTool(HighRiskTool):
    name = 'broken_risk_contract'

    def risk_assessment(self, params: dict) -> RiskInfo:
        raise RuntimeError('risk engine unavailable')


class SafeStepTool(BaseTool):
    name = 'safe_step'
    description = 'safe multi-round step'
    schema_ = {'type': 'object', 'properties': {'step': {'type': 'integer'}}}

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'safe')

    async def execute(self, params: dict) -> ToolResult:
        return ToolResult(data={'step': params.get('step'), 'runtimeHydrated': '_harness' in params})


class OneCallPlanner:
    def __init__(self, tool_name: str):
        self.tool_name = tool_name

    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-risk', self.tool_name, {})


class MultiRoundPlanner:
    def __init__(self):
        self.round = 0

    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-1', 'safe_step', {'step': 1})

    async def continue_after_tools(self, session_id: str, user_message: str, context: dict, tool_results: list[dict]):
        self.round += 1
        if self.round == 1:
            yield ToolCallEvent('call-2', 'safe_step', {'step': 2})
            return
        yield TextDeltaEvent('all steps complete', 'message-final')
        yield TextDoneEvent('message-final')
        yield SessionDoneEvent(session_id, 'complete')


def _decode(line: str) -> dict:
    return json.loads(line.removeprefix('data: '))


@pytest.mark.parametrize('tool_cls', [HighRiskTool, BrokenRiskTool])
def test_high_autonomy_never_bypasses_high_or_unknown_risk(tmp_path, tool_cls):
    init_db(str(tmp_path / 'db.sqlite'))
    registry = ToolRegistry()
    registry.register(tool_cls())
    harness = AgentHarness(registry, tmp_path)

    async def collect():
        return [_decode(item) async for item in harness.run_session(
            's-risk', 'run it', {'projectId': 'p-risk', 'autonomyLevel': 'high'}, OneCallPlanner(tool_cls.name),
        )]

    events = asyncio.run(collect())
    assert 'confirmation_required' in [event['type'] for event in events]
    assert 'session_done' not in [event['type'] for event in events]
    with get_db() as db:
        assert db.get_session('s-risk')['status'] == 'waiting_confirmation'
        assert db.get_active_turn('s-risk')['status'] == 'waiting_confirmation'


def test_confirmation_is_atomic_non_replayable_and_expires(tmp_path):
    init_db(str(tmp_path / 'db.sqlite'))
    with get_db() as db:
        db.create_project('p1', 'P1')
        db.create_session('s1', 'p1')
        db.create_agent_turn('t1', 's1', 'p1', {})
        db.save_waiting_confirmation(
            call_id='c1', session_id='s1', turn_id='t1', project_id='p1',
            tool_name='safe_step', params={}, risk_level='high', timeout_sec=300,
        )
        assert db.resolve_tool_confirmation('c1', 's1', 'approve')['status'] == 'approved'
        with pytest.raises(RuntimeError, match='confirmation_not_pending'):
            db.resolve_tool_confirmation('c1', 's1', 'approve')

        db.save_waiting_confirmation(
            call_id='c2', session_id='s1', turn_id='t1', project_id='p1',
            tool_name='safe_step', params={}, risk_level='high', timeout_sec=1,
        )
        db.conn.execute('UPDATE tool_calls SET confirmation_expires_at=1 WHERE call_id="c2"')
        db.conn.commit()
        with pytest.raises(TimeoutError, match='confirmation_expired'):
            db.resolve_tool_confirmation('c2', 's1', 'approve')
        assert db.get_tool_call_by_call_id('c2')['status'] == 'expired'


def test_multi_round_plan_act_observe_and_event_sequence(tmp_path):
    init_db(str(tmp_path / 'db.sqlite'))
    registry = ToolRegistry()
    registry.register(SafeStepTool())
    harness = AgentHarness(registry, tmp_path)

    async def collect():
        return [_decode(item) async for item in harness.run_session(
            's-loop', 'do two steps', {'projectId': 'p-loop', 'turnId': 't-loop'}, MultiRoundPlanner(),
        )]

    events = asyncio.run(collect())
    assert [event['type'] for event in events].count('tool_result') == 2
    assert [event['type'] for event in events][-1] == 'session_done'
    with get_db() as db:
        calls = db.get_tool_calls('s-loop')
        replay = db.get_agent_events('s-loop', turn_id='t-loop')
    assert [call['call_id'] for call in calls] == ['call-1', 'call-2']
    assert [event['sequence'] for event in replay] == list(range(1, len(replay) + 1))
    assert replay[-1]['type'] == 'session_done'
