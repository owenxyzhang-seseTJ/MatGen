"""Focused event-contract tests for the agent loop."""
from __future__ import annotations

import asyncio
import json

from app.db import get_db, init_db
from app.services.agent_harness import AgentHarness
from app.services.urania_planner import TextDeltaEvent, TextDoneEvent, ToolCallEvent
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
