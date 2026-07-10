"""Focused event-contract tests for the agent loop."""
from __future__ import annotations

import asyncio
import json

from app.db import get_db, init_db
from app.services.agent_harness import AgentHarness
from app.services.urania_planner import SessionDoneEvent, TextDeltaEvent, TextDoneEvent, ToolCallEvent
from app.tools import BaseTool, RiskInfo, ToolRegistry, ToolResult


class ConfirmOnlyTool(BaseTool):
    name = 'confirm_only_tool'
    description = 'Test tool that always requires confirmation.'
    schema_ = {'type': 'object', 'properties': {}}

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('medium', True, 'Needs confirmation')

    async def execute(self, params: dict) -> ToolResult:
        return ToolResult(data={'ok': True, 'hasHarness': '_harness' in params})


class SafeTool(BaseTool):
    name = 'safe_tool_contract'
    description = 'Safe tool for persistence contract tests.'
    schema_ = {'type': 'object', 'properties': {}}

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Safe')

    async def execute(self, params: dict) -> ToolResult:
        return ToolResult(data={'ok': True, 'hasHarness': '_harness' in params})


class ToolCallPlanner:
    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-1', 'confirm_only_tool', {})


class SafeToolPlanner:
    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-safe', 'safe_tool_contract', {'x': 1})


class ResumeSummarizer:
    async def summarize_tool_results(self, session_id: str, user_message: str, context: dict, tool_results: list[dict]):
        yield TextDeltaEvent('resume summary', 'msg-resume')
        yield TextDoneEvent('msg-resume')


class ResumeMultiRoundPlanner:
    """After resume, requests a safe tool, then on the next round provides a final answer."""

    def __init__(self):
        self._round = 0

    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-confirmed', 'confirm_only_tool', {})

    async def continue_after_tools(self, session_id: str, user_message: str, context: dict, tool_results: list[dict]):
        self._round += 1
        if self._round == 1:
            yield ToolCallEvent('call-followup', 'safe_tool_contract', {'step': self._round})
            return
        yield TextDeltaEvent('multi-round complete', 'msg-multi')
        yield TextDoneEvent('msg-multi')
        yield SessionDoneEvent(session_id, 'multi-round done')


class ResumeNewConfirmationPlanner:
    """After resume, requests another tool that requires confirmation."""

    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-first', 'confirm_only_tool', {})

    async def continue_after_tools(self, session_id: str, user_message: str, context: dict, tool_results: list[dict]):
        yield ToolCallEvent('call-second', 'confirm_only_tool', {})


class SingleSafeToolPlanner:
    """Planner that calls a safe tool once then finishes."""

    async def plan(self, session_id: str, user_message: str, context: dict):
        yield ToolCallEvent('call-safe-1', 'safe_tool_contract', {'turn': 1})

    async def continue_after_tools(self, session_id: str, user_message: str, context: dict, tool_results: list[dict]):
        yield TextDeltaEvent('turn done', 'msg-done')
        yield TextDoneEvent('msg-done')
        yield SessionDoneEvent(session_id, 'turn complete')


def _decode_sse(line: str) -> dict:
    assert line.startswith('data: ')
    return json.loads(line[len('data: '):])


def test_waiting_confirmation_pauses_without_session_done(tmp_path):
    init_db(str(tmp_path / 'urania-test.db'))
    registry = ToolRegistry()
    registry.register(ConfirmOnlyTool())
    harness = AgentHarness(registry, tmp_path)

    async def collect():
        return [
            _decode_sse(event)
            async for event in harness.run_session(
                's-confirm',
                'run the risky action',
                {'projectId': 'p-confirm', 'autonomyLevel': 'medium'},
                ToolCallPlanner(),
            )
        ]

    events = asyncio.run(collect())
    event_types = [event['type'] for event in events]
    loop_phases = [event.get('phase') for event in events if event['type'] == 'loop_patch']

    assert 'confirmation_required' in event_types
    assert 'session_done' not in event_types
    assert 'pause' in loop_phases


def test_safe_tool_persists_sanitized_params_and_finishes_after_memory(tmp_path):
    init_db(str(tmp_path / 'urania-test.db'))
    registry = ToolRegistry()
    registry.register(SafeTool())
    harness = AgentHarness(registry, tmp_path)

    async def collect():
        return [
            _decode_sse(event)
            async for event in harness.run_session(
                's-safe',
                'run the safe action',
                {'projectId': 'p-safe', 'autonomyLevel': 'medium'},
                SafeToolPlanner(),
            )
        ]

    events = asyncio.run(collect())
    event_types = [event['type'] for event in events]
    with get_db() as db:
        calls = db.get_tool_calls('s-safe')

    assert calls
    assert '_harness' not in calls[0]['params']
    assert '_context' not in calls[0]['params']
    assert event_types.index('memory_write') < event_types.index('session_done')


def test_confirm_approval_resumes_without_fake_user_message(tmp_path):
    init_db(str(tmp_path / 'urania-test.db'))
    registry = ToolRegistry()
    registry.register(ConfirmOnlyTool())
    harness = AgentHarness(registry, tmp_path)

    async def collect():
        first_events = [
            _decode_sse(event)
            async for event in harness.run_session(
                's-resume',
                'run the risky action',
                {'projectId': 'p-resume', 'autonomyLevel': 'medium'},
                ToolCallPlanner(),
            )
        ]
        approval = await harness.confirm_tool('call-1', 'approve')
        resume_events = [
            _decode_sse(event)
            async for event in harness.resume_after_confirmation(
                's-resume',
                'call-1',
                {'projectId': 'p-resume'},
                ResumeSummarizer(),
            )
        ]
        return first_events, approval, resume_events

    first_events, approval, resume_events = asyncio.run(collect())
    with get_db() as db:
        messages = db.get_session_messages('s-resume')

    assert 'session_done' not in [event['type'] for event in first_events]
    assert approval['resumeRequired'] is True
    assert [event['type'] for event in resume_events][-1] == 'session_done'
    assert [message['role'] for message in messages] == ['user', 'assistant']
    assert messages[0]['content'] == 'run the risky action'


def test_resume_multi_round_continuation_feeds_observations_back_to_planner(tmp_path):
    """After resume, the planner requests a follow-up tool; the result is fed back
    and the planner provides a final answer on the next round."""
    init_db(str(tmp_path / 'urania-test.db'))
    registry = ToolRegistry()
    registry.register(ConfirmOnlyTool())
    registry.register(SafeTool())
    harness = AgentHarness(registry, tmp_path)
    planner = ResumeMultiRoundPlanner()

    async def collect():
        first_events = [
            _decode_sse(event)
            async for event in harness.run_session(
                's-multi',
                'run the risky action',
                {'projectId': 'p-multi', 'autonomyLevel': 'medium'},
                planner,
            )
        ]
        await harness.confirm_tool('call-confirmed', 'approve')
        resume_events = [
            _decode_sse(event)
            async for event in harness.resume_after_confirmation(
                's-multi',
                'call-confirmed',
                {'projectId': 'p-multi', 'autonomyLevel': 'medium'},
                planner,
            )
        ]
        return first_events, resume_events

    first_events, resume_events = asyncio.run(collect())
    resume_types = [event['type'] for event in resume_events]

    # The follow-up safe tool was executed during resume
    assert 'tool_result' in resume_types
    assert resume_types[-1] == 'session_done'

    # Two tool results in total: the confirmed tool + the follow-up safe tool
    with get_db() as db:
        calls = db.get_tool_calls('s-multi')
    call_ids = [c['call_id'] for c in calls]
    assert 'call-confirmed' in call_ids
    assert 'call-followup' in call_ids


def test_resume_new_confirmation_pauses_without_session_done(tmp_path):
    """After resume, if the planner requests another confirmation tool, the session
    pauses without emitting session_done."""
    init_db(str(tmp_path / 'urania-test.db'))
    registry = ToolRegistry()
    registry.register(ConfirmOnlyTool())
    harness = AgentHarness(registry, tmp_path)
    planner = ResumeNewConfirmationPlanner()

    async def collect():
        first_events = [
            _decode_sse(event)
            async for event in harness.run_session(
                's-reconfirm',
                'run the risky action',
                {'projectId': 'p-reconfirm', 'autonomyLevel': 'medium'},
                planner,
            )
        ]
        await harness.confirm_tool('call-first', 'approve')
        resume_events = [
            _decode_sse(event)
            async for event in harness.resume_after_confirmation(
                's-reconfirm',
                'call-first',
                {'projectId': 'p-reconfirm', 'autonomyLevel': 'medium'},
                planner,
            )
        ]
        return first_events, resume_events

    first_events, resume_events = asyncio.run(collect())
    resume_types = [event['type'] for event in resume_events]

    assert 'confirmation_required' in resume_types
    assert 'session_done' not in resume_types
    with get_db() as db:
        turn = db.get_active_turn('s-reconfirm')
    assert turn['status'] == 'waiting_confirmation'


def test_multi_turn_budget_does_not_accumulate_across_turns(tmp_path):
    """Tool-call budget is per-turn, not per-session."""
    init_db(str(tmp_path / 'urania-test.db'))
    registry = ToolRegistry()
    registry.register(SafeTool())
    harness = AgentHarness(registry, tmp_path)

    async def run_turn(session_id: str, turn_id: str, message: str):
        return [
            _decode_sse(event)
            async for event in harness.run_session(
                session_id,
                message,
                {'projectId': 'p-budget', 'turnId': turn_id, 'autonomyLevel': 'medium'},
                SingleSafeToolPlanner(),
            )
        ]

    turn1_events = asyncio.run(run_turn('s-budget', 't-budget-1', 'turn 1'))
    turn2_events = asyncio.run(run_turn('s-budget', 't-budget-2', 'turn 2'))

    assert [e['type'] for e in turn1_events][-1] == 'session_done'
    assert [e['type'] for e in turn2_events][-1] == 'session_done'

    # Each turn should have exactly one tool result
    assert [e['type'] for e in turn1_events].count('tool_result') == 1
    assert [e['type'] for e in turn2_events].count('tool_result') == 1
