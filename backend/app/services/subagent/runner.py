"""Runs a focused sub-agent planner loop for a dispatched sub-task."""
from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from pathlib import Path
from typing import Optional, AsyncGenerator

from . import SubAgentSpec, resolve as resolve_spec, SUB_AGENT_REGISTRY
from ..urania_planner import (
    LLMPlanner,
    PlannerEvent,
    TextDeltaEvent,
    TextDoneEvent,
    ToolCallEvent,
    ToolResultEvent,
    SessionDoneEvent,
    ErrorEvent,
    SubAgentResultEvent,
    UraniaRuntimeConfig,
)
from ...db import get_db

logger = logging.getLogger(__name__)


class SubAgentResult:
    """Structured result returned from a sub-agent run."""
    def __init__(self, *, success: bool, summary: str, events: list[dict], artifacts: list[dict],
                 error: Optional[str] = None, duration_ms: int = 0):
        self.success = success
        self.summary = summary
        self.events = events
        self.artifacts = artifacts
        self.error = error
        self.duration_ms = duration_ms

    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'summary': self.summary,
            'events': self.events,
            'artifacts': self.artifacts,
            'error': self.error,
            'duration_ms': self.duration_ms,
        }


class SubAgentRunner:
    """Runs a sub-agent with a focused planner, constrained tools, and child session."""

    def __init__(self, harness, data_dir: Path):
        self.harness = harness
        self.data_dir = data_dir

    async def run(
        self,
        *,
        spec_name: str,
        task: str,
        parent_session_id: str,
        parent_project_id: str,
        parent_context: dict,
        call_id: str = '',
    ) -> AsyncGenerator[PlannerEvent, None]:
        spec = resolve_spec(spec_name)
        child_session_id = f'sub-{uuid.uuid4().hex[:12]}'

        # Build focused child context
        child_context = {
            **parent_context,
            'projectId': parent_project_id,
            'sessionId': child_session_id,
            'parentSessionId': parent_session_id,
            'subAgentName': spec.name,
            'subAgentTask': task,
        }

        # Ensure child session in DB with parent link
        self.harness.ensure_project_session(
            parent_project_id, child_session_id,
            context=child_context,
            title=f'[{spec.name}] {task[:60]}',
        )
        with get_db() as db:
            db.conn.execute(
                'UPDATE agent_sessions SET parent_session_id = ? WHERE session_id = ?',
                (parent_session_id, child_session_id),
            )
            db.conn.commit()

        # Build focused planner
        planner = LLMPlanner(UraniaRuntimeConfig.from_env())
        planner._max_retries = spec.max_tool_retries

        # Constrain context: only this sub-agent's skill tools
        all_tools = self.harness.tool_registry.list_schemas()
        from ..agent_skills import SKILLS, filter_tool_schemas
        skill = SKILLS.get(spec.skill_name)
        skill_tools = filter_tool_schemas(all_tools, skill) if skill else all_tools

        workspace = self.harness.session_workspace(parent_project_id, child_session_id)
        child_context['tools'] = skill_tools
        child_context['systemPrompt'] = self._build_subagent_prompt(spec, task, child_context)
        child_context['workDir'] = str(self.data_dir)
        child_context['sessionWorkspace'] = str(workspace)

        # Wire tool executor through AgentHarness
        planner.set_tool_executor(
            lambda tn, params, cid=None: self.harness.execute_tool_collect(
                session_id=child_session_id,
                tool_name=tn,
                call_id=cid or str(uuid.uuid4()),
                params=params or {},
                context=child_context,
            )
        )

        # Run planner and collect results
        start = time.time()
        collected_events: list[dict] = []
        accumulated_text = ''
        collected_artifacts: list[dict] = []
        saw_session_done = False
        saw_error = False

        try:
            async for event in planner.plan(child_session_id, task, child_context):
                ev_dict = {'type': event.event_type, **event.__dict__}
                collected_events.append(ev_dict)

                if isinstance(event, TextDeltaEvent):
                    accumulated_text += event.text
                elif isinstance(event, TextDoneEvent):
                    pass
                elif isinstance(event, ToolResultEvent):
                    if event.artifact:
                        collected_artifacts.append(event.artifact)
                elif isinstance(event, SessionDoneEvent):
                    saw_session_done = True
                elif isinstance(event, ErrorEvent):
                    saw_error = True
                    logger.warning('[subagent:%s] %s', spec.name, event.message)

                yield event

            if not saw_session_done:
                logger.warning('Sub-agent %s finished without SessionDoneEvent', spec.name)

        except Exception as exc:
            logger.error('Sub-agent %s failed: %s', spec.name, exc, exc_info=True)
            err_ev = ErrorEvent(f'Sub-agent {spec.name} failed: {exc}', code='SUBAGENT_FAILED')
            yield err_ev
            yield SessionDoneEvent(child_session_id, 'Sub-agent failed')
            saw_session_done = True
            accumulated_text = str(exc)

        duration_ms = int((time.time() - start) * 1000)
        success = saw_session_done and not saw_error
        result = SubAgentResult(
            success=success,
            summary=(accumulated_text or f'{spec.name} completed')[:3000],
            events=collected_events,
            artifacts=collected_artifacts,
            duration_ms=duration_ms,
        )

        # Emit SubAgentResultEvent back for the orchestrator
        yield SubAgentResultEvent(
            call_id=call_id or child_session_id,
            subagent_name=spec.name,
            status='completed' if success else 'failed',
            result=result.to_dict(),
            error=None if success else accumulated_text,
            duration_ms=duration_ms,
        )

    def _build_subagent_prompt(self, spec: SubAgentSpec, task: str, context: dict) -> str:
        """Combine the sub-agent system supplement with orchestrator context."""
        from ..agent_prompt import PromptBuilder
        base = context.get('systemPrompt') or PromptBuilder.build_system_prompt(context, mode='plan')
        return (
            f'{spec.system_supplement}\n\n'
            f'--- Sub-agent task ---\n{task}\n\n'
            f'--- Context from orchestrator ---\n{base}'
        )
