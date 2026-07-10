"""Durable Agent turn orchestration and replayable event streaming."""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import AsyncGenerator

from ..db import get_db
from .urania_planner import ErrorEvent, SessionDoneEvent, UraniaPlanner

logger = logging.getLogger(__name__)


class AgentTurnService:
    """Own background turn tasks while SQLite remains the source of truth."""

    def __init__(self, harness):
        self.harness = harness
        self._tasks: dict[str, asyncio.Task] = {}

    def _remember(self, turn_id: str, task: asyncio.Task) -> None:
        self._tasks[turn_id] = task
        task.add_done_callback(lambda _: self._tasks.pop(turn_id, None))

    async def start_turn(self, *, session_id: str, message: str, context: dict, planner: UraniaPlanner) -> dict:
        project_id = str(context.get('projectId') or context.get('project_id') or 'default')
        turn_id = str(context.get('turnId') or context.get('turn_id') or f'turn-{uuid.uuid4().hex}')
        context = {**context, 'projectId': project_id, 'turnId': turn_id}
        self.harness.ensure_project_session(project_id, session_id, context.get('structureId'), context, title=message[:60])
        with get_db() as db:
            turn = db.create_agent_turn(turn_id, session_id, project_id, {
                'message': message, 'context': self.harness.sanitize_payload(context),
            })
        task = asyncio.create_task(self._run(turn_id, session_id, message, context, planner))
        self._remember(turn_id, task)
        return turn

    async def _run(self, turn_id: str, session_id: str, message: str, context: dict, planner: UraniaPlanner) -> None:
        try:
            async for _ in self.harness.run_session(session_id, message, context, planner):
                pass
        except asyncio.CancelledError:
            with get_db() as db:
                db.update_agent_turn(turn_id, 'cancelled', 'user_cancelled')
            raise
        except Exception as exc:
            logger.exception('Agent turn %s failed', turn_id)
            self.harness._session_turns[session_id] = turn_id
            self.harness.log_agent_event(session_id, ErrorEvent(str(exc), code='AGENT_TURN_FAILED'))
            self.harness.log_agent_event(session_id, SessionDoneEvent(session_id, 'Agent turn failed'))
            with get_db() as db:
                db.update_agent_turn(turn_id, 'failed', str(exc)[:500])

    async def resolve_confirmation(
        self, *, session_id: str, turn_id: str, call_id: str, decision: str,
        context: dict, planner: UraniaPlanner,
    ) -> dict:
        with get_db() as db:
            turn = db.get_agent_turn(turn_id)
        if not turn or turn.get('sessionId') != session_id:
            raise KeyError('turn_not_found')
        if turn.get('status') != 'waiting_confirmation':
            raise RuntimeError(f'turn_not_waiting_confirmation:{turn.get("status")}')
        existing = self._tasks.get(turn_id)
        if existing and not existing.done():
            raise RuntimeError('turn_still_running')
        task = asyncio.create_task(self._resolve(turn_id, session_id, call_id, decision, context, planner))
        self._remember(turn_id, task)
        return {'turnId': turn_id, 'sessionId': session_id, 'callId': call_id, 'status': 'resolving'}

    async def _resolve(
        self, turn_id: str, session_id: str, call_id: str, decision: str,
        context: dict, planner: UraniaPlanner,
    ) -> None:
        self.harness._session_turns[session_id] = turn_id
        try:
            result = await self.harness.confirm_tool(
                call_id, decision, expected_session_id=session_id, expected_turn_id=turn_id,
            )
            if result.get('status') == 'failed' and not result.get('resumeRequired'):
                raise RuntimeError(result.get('error') or 'confirmation failed')
            if decision == 'approve':
                async for _ in self.harness.resume_after_confirmation(
                    session_id, call_id, {**context, 'turnId': turn_id}, planner,
                ):
                    pass
            else:
                self.harness.log_agent_event(session_id, SessionDoneEvent(session_id, 'Tool rejected by user'))
                with get_db() as db:
                    db.update_agent_turn(turn_id, 'completed', 'tool_rejected')
                self.harness._session_turns.pop(session_id, None)
        except Exception as exc:
            logger.exception('Confirmation resolution failed for %s', call_id)
            self.harness.log_agent_event(session_id, ErrorEvent(str(exc), code='CONFIRMATION_RESOLVE_FAILED'))
            with get_db() as db:
                call = db.get_tool_call_by_call_id(call_id)
                if call and call.get('status') == 'expired':
                    db.update_agent_turn(turn_id, 'failed', str(exc)[:500])

    async def cancel(self, session_id: str, turn_id: str) -> dict:
        with get_db() as db:
            turn = db.get_agent_turn(turn_id)
            if not turn or turn.get('sessionId') != session_id:
                raise KeyError('turn_not_found')
            db.update_agent_turn(turn_id, 'cancelled', 'user_cancelled')
        self.harness.request_cancel(session_id)
        task = self._tasks.get(turn_id)
        if task and not task.done():
            task.cancel()
        self.harness._session_turns[session_id] = turn_id
        self.harness.log_agent_event(session_id, SessionDoneEvent(session_id, 'Session cancelled by user'))
        self.harness._session_turns.pop(session_id, None)
        return {'sessionId': session_id, 'turnId': turn_id, 'status': 'cancelled'}

    async def stream_events(self, session_id: str, turn_id: str, after: int = 0) -> AsyncGenerator[str, None]:
        cursor = max(0, int(after))
        while True:
            with get_db() as db:
                expired = db.expire_due_confirmations(session_id, turn_id)
                if expired:
                    db.update_agent_turn(turn_id, 'failed', 'confirmation_expired')
                turn = db.get_agent_turn(turn_id)
                events = db.get_agent_events(session_id, turn_id=turn_id, after=cursor)
            if expired:
                self.harness._session_turns[session_id] = turn_id
                self.harness.log_agent_event(
                    session_id,
                    ErrorEvent('Tool confirmation expired', code='CONFIRMATION_EXPIRED'),
                )
                self.harness.log_agent_event(session_id, SessionDoneEvent(session_id, 'Confirmation expired'))
                with get_db() as db:
                    turn = db.get_agent_turn(turn_id)
                    events = db.get_agent_events(session_id, turn_id=turn_id, after=cursor)
                self.harness._session_turns.pop(session_id, None)
            if not turn or turn.get('sessionId') != session_id:
                yield 'data: ' + json.dumps({
                    'sessionId': session_id, 'turnId': turn_id, 'sequence': cursor,
                    'type': 'error', 'payload': {'code': 'TURN_NOT_FOUND', 'message': 'Turn not found'},
                }) + '\n\n'
                return
            for event in events:
                cursor = max(cursor, int(event.get('sequence') or 0))
                yield 'data: ' + json.dumps(event, ensure_ascii=False) + '\n\n'
            if turn.get('status') in {'completed', 'failed', 'cancelled'} and not events:
                return
            await asyncio.sleep(0.12)
