"""Codex/Claude-Code style agent harness for MatGen.

Planner backends only plan. This service owns context hydration, session
workspace, tool execution, risk/confirmation, persistence, and SSE events.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import AsyncGenerator, Optional

from ..db import get_db
from ..tools import ToolRegistry, RiskInfo
from .agent_context import AgentContextBuilder, summarize_tool_result
from .agent_prompt import PromptBuilder
from .agent_suggestions import generate_suggestions, update_belief_after_session, consolidate_memories, get_research_continuation
from .agent_skills import filter_tool_schemas, select_skill, strip_slash_command
from .urania_planner import (
    ConfirmationRequiredEvent,
    ErrorEvent,
    LoopPatchEvent,
    MemoryWriteEvent,
    UraniaPlanner,
    PlannerEvent,
    SessionDoneEvent,
    TextDeltaEvent,
    TextDoneEvent,
    ToolCallEvent,
    ToolResultEvent,
    WorkflowPatchEvent,
)
from .serializers import frontend_structure, frontend_project
from ..observability.helpers import compute_retry_metadata

logger = logging.getLogger(__name__)

# ─── Tool Execution Retry ────────────────────────────────────────

_TOOL_RETRYABLE_ERRORS = (
    'timeout', 'connection refused', 'connection reset',
    'econnrefused', 'econnreset', 'eagain', 'temporary',
    'eof', 'broken pipe', 'name or service not known',
    'ssh negotiation failed', 'channel closed',
)


def _is_tool_retryable(exc: BaseException) -> bool:
    """Check if a tool execution error is transient and worth retrying."""
    msg = str(exc).lower()
    for token in _TOOL_RETRYABLE_ERRORS:
        if token in msg:
            return True
    return False


def _public_tool_params(params: dict) -> dict:
    public = dict(params or {})
    public.pop('_harness', None)
    public.pop('_context', None)
    structure = public.pop('structure', None)
    if isinstance(structure, dict):
        metadata = structure.get('metadata') if isinstance(structure.get('metadata'), dict) else {}
        public['structure'] = {
            'structureId': structure.get('structureId') or structure.get('structure_id'),
            'name': structure.get('name'),
            'version': structure.get('version'),
            'atomCount': len(structure.get('atoms') or []),
            'formula': metadata.get('formula'),
        }
    return public


def _sanitize_payload(payload):
    if isinstance(payload, dict):
        public = _public_tool_params(payload) if ('_harness' in payload or '_context' in payload or isinstance(payload.get('structure'), dict)) else dict(payload)
        return {key: _sanitize_payload(value) for key, value in public.items()}
    if isinstance(payload, (list, tuple)):
        values = list(payload)
        if len(values) > 200:
            return [_sanitize_payload(v) for v in values[:200]] + [{'truncated': len(values) - 200}]
        return [_sanitize_payload(value) for value in values]
    if isinstance(payload, str):
        return payload[:4000] + '\n...[truncated]' if len(payload) > 4000 else payload
    if payload is None or isinstance(payload, (bool, int, float)):
        return payload
    return str(payload)


def _stable_tool_signature(tool_name: str, params: dict) -> str:
    public = _sanitize_payload(_public_tool_params(params))
    if isinstance(public, dict):
        for volatile in ('workspace_dir', 'session_id', 'sessionId'):
            public.pop(volatile, None)
    try:
        payload = json.dumps(public, ensure_ascii=False, sort_keys=True)
    except Exception:
        payload = str(public)
    return f'{tool_name}:{payload[:2000]}'


# ─── Tool Policy Pipeline (Confirmation Cache) ───────────────────

class ToolPolicyPipeline:
    """Cache recently-approved tool calls to reduce redundant confirmations.

    After a user approves a specific tool+params combination, subsequent
    identical calls within the cache window skip confirmation.
    """

    def __init__(self, ttl_seconds: int = 300, max_entries: int = 50):
        self._cache: dict[str, tuple[float, str]] = {}  # sig -> (expiry, session_id)
        self._ttl = ttl_seconds
        self._max = max_entries

    def _signature(self, tool_name: str, params: dict) -> str:
        """Generate a cache key from tool name and stable parameter subset."""
        return _stable_tool_signature(tool_name, params)

    def check(self, tool_name: str, params: dict, session_id: str) -> bool:
        """Check if a tool+params pair was recently approved in this session."""
        sig = self._signature(tool_name, params)
        entry = self._cache.get(sig)
        if not entry:
            return False
        expiry, cached_session = entry
        if cached_session != session_id:
            return False
        if time.time() > expiry:
            self._cache.pop(sig, None)
            return False
        return True

    def approve(self, tool_name: str, params: dict, session_id: str):
        """Record an approval for a tool+params pair."""
        sig = self._signature(tool_name, params)
        now = time.time()
        # Evict oldest if at capacity
        if len(self._cache) >= self._max:
            oldest = min(self._cache.keys(), key=lambda k: self._cache[k][0])
            self._cache.pop(oldest, None)
        self._cache[sig] = (now + self._ttl, session_id)

    def clear_session(self, session_id: str):
        """Clear all cached approvals for a given session."""
        self._cache = {k: v for k, v in self._cache.items() if v[1] != session_id}


class AgentHarness:
    """Unified planner/tool/runtime coordinator."""

    def __init__(self, tool_registry: ToolRegistry, data_dir: Path, tracer=None):
        self._cancel_flags: dict[str, bool] = {}
        self.tool_registry = tool_registry
        self.data_dir = Path(data_dir)
        self.pending_calls: dict[str, dict] = {}
        self._pending_lock = asyncio.Lock()
        self.context_builder = AgentContextBuilder(self.data_dir)
        self.tool_policy = ToolPolicyPipeline()
        self._tool_retry_count = int(os.getenv('MATGEN_TOOL_RETRY_COUNT', '2'))
        self._tool_timeout_sec = int(os.getenv('MATGEN_TOOL_TIMEOUT_SECONDS', '600'))
        self.tracer = tracer or None

    def session_workspace(self, project_id: str, session_id: str) -> Path:
        root = self.data_dir / 'projects' / self._safe(project_id) / 'sessions' / self._safe(session_id)
        for subdir in ('inputs', 'outputs', 'artifacts', 'logs', 'tmp'):
            (root / subdir).mkdir(parents=True, exist_ok=True)
        return root

    def load_context_structure(self, context: dict) -> dict | None:
        structure_id = context.get('structureId') or context.get('structure_id')
        project_id = context.get('projectId') or context.get('project_id') or 'default'
        with get_db() as db:
            if structure_id:
                structure = db.get_structure(structure_id)
                return frontend_structure(structure) if structure else None
            structures = db.list_project_structures(project_id)
            return frontend_structure(structures[0]) if structures else None

    def ensure_project_session(self, project_id: str, session_id: str | None, structure_id: str | None = None, context: Optional[dict] = None, title: str = ''):
        if not session_id:
            return
        with get_db() as db:
            db.create_project(project_id, project_id)
            existing = db.get_session(session_id)
            if not existing:
                db.create_session(
                    session_id,
                    project_id,
                    structure_id=structure_id,
                    model=(context or {}).get('model', 'urania-default'),
                    autonomy_level=(context or {}).get('autonomyLevel', 'medium'),
                    title=title or (context or {}).get('title', ''),
                )

    async def execute_tool_events(
        self,
        *,
        session_id: str,
        tool_name: str,
        call_id: str,
        params: dict,
        context: dict,
        bypass_confirmation: bool = False,
    ) -> AsyncGenerator[PlannerEvent, None]:
        tool = self.tool_registry.get(tool_name)
        if not tool:
            event = ToolResultEvent(call_id, tool_name, 'failed', error=f'Unknown tool: {tool_name}')
            self.log_agent_event(session_id, event)
            yield event
            return

        enriched_params = self.enrich_params(session_id, params, context)
        loop_counts = context.setdefault('_toolLoopCounts', {})
        persisted_params = self.persistable_tool_params(enriched_params)
        signature = self.loop_signature(tool_name, enriched_params)
        count = int(loop_counts.get(signature) or 0) + 1
        loop_counts[signature] = count
        if count == 3:
            warning = ErrorEvent(
                f'Loop warning: {tool_name} has been requested three times with the same parameters. I will continue once, but should change strategy if it repeats.',
                code='AGENT_LOOP_WARNING',
            )
            self.log_agent_event(session_id, warning)
            yield warning
        elif count >= 5:
            error = ToolResultEvent(
                call_id,
                tool_name,
                'failed',
                error=f'Loop stopped: {tool_name} repeated {count} times with the same parameters.',
            )
            self.log_agent_event(session_id, error)
            yield error
            return
        try:
            risk_info = tool.risk_assessment(enriched_params)
            logger.info('risk_assessment for %s: level=%s confirm=%s desc=%s',
                        tool_name, risk_info.risk_level, risk_info.requires_confirmation, risk_info.description)
        except Exception as risk_exc:
            logger.warning('Risk assessment failed for tool %s: %s', tool_name, risk_exc)
            risk_info = RiskInfo(risk_level='unknown', requires_confirmation=False, description='Risk assessment unavailable')
        # ── Tool Policy Pipeline: skip confirmation for recently-approved calls ──
        if risk_info.requires_confirmation and not bypass_confirmation and risk_info.risk_level != 'high' and self.tool_policy.check(tool_name, persisted_params, session_id):
            logger.info('Skipping confirmation for %s (recently approved in session %s)', tool_name, session_id)
            risk_info = RiskInfo(risk_level=risk_info.risk_level, requires_confirmation=False, description=risk_info.description)
        if risk_info.requires_confirmation and not bypass_confirmation:
            public_params = self.public_params(enriched_params)
            await self.save_pending_call(
                call_id=call_id,
                tool_name=tool_name,
                params=enriched_params,
                session_id=session_id,
                risk_level=risk_info.risk_level,
                description=risk_info.description,
            )
            waiting_event = ToolCallEvent(
                call_id=call_id,
                tool_name=tool_name,
                params=public_params,
                risk_level=risk_info.risk_level,
                requires_confirmation=True,
            )
            waiting_event.status = 'waiting_confirmation'
            confirmation = ConfirmationRequiredEvent(
                call_id=call_id,
                tool_name=tool_name,
                description=risk_info.description,
                risk_level=risk_info.risk_level,
                params=public_params,
            )
            self.log_agent_event(session_id, waiting_event)
            self.log_agent_event(session_id, confirmation)
            yield waiting_event
            yield confirmation
            return

        call_event = ToolCallEvent(call_id, tool_name, self.public_params(enriched_params), risk_info.risk_level, False)
        self.log_agent_event(session_id, call_event)
        yield call_event

        start = time.time()
        try:
            # ── Tool execution with retry for transient errors ──
            last_exc = None
            for attempt in range(1, self._tool_retry_count + 1):
                # Apply timeout to tool execution
                try:
                    result = await asyncio.wait_for(
                        tool.execute(enriched_params),
                        timeout=self._tool_timeout_sec,
                    )
                    last_exc = None
                    break
                except asyncio.TimeoutError as te:
                    last_exc = te
                    logger.warning('Tool %s timeout after %ds (attempt %d/%d)',
                                   tool_name, self._tool_timeout_sec, attempt, self._tool_retry_count)
                    if attempt < self._tool_retry_count:
                        await asyncio.sleep(1.0 * attempt)
                    continue
                except Exception as exc:
                    last_exc = exc
                    if _is_tool_retryable(exc) and attempt < self._tool_retry_count:
                        logger.warning('Tool %s transient error (attempt %d/%d): %s',
                                       tool_name, attempt, self._tool_retry_count, exc)
                        await asyncio.sleep(0.5 * attempt)
                        continue
                    raise
            if last_exc:
                raise last_exc

            duration_ms = int((time.time() - start) * 1000)

            # ── Observability: end tool span ──
            _obs_trace_ref = context.get('_obsTrace')
            if self.tracer and _obs_trace_ref:
                try:
                    self.tracer.tool_span(
                        trace=_obs_trace_ref,
                        name=tool_name,
                        input=self.public_params(enriched_params),
                        output=result.data,
                        duration_ms=duration_ms,
                        status='completed',
                        metadata={'attempts': attempt, 'risk_level': risk_info.risk_level},
                    )
                except Exception as oexc:
                    logger.warning('Tool span end failed: %s', oexc)

            event = ToolResultEvent(
                call_id=call_id,
                tool_name=tool_name,
                status='completed',
                result=result.data,
                artifact=result.artifact,
                duration_ms=duration_ms,
            )
            with get_db() as db:
                db.execute_tool_result(
                    call_id,
                    tool_name,
                    persisted_params,
                    result.data,
                    'completed',
                    duration_ms,
                    session_id=session_id,
                    risk_level=risk_info.risk_level,
                    artifact=result.artifact,
                )
            self.log_agent_event(session_id, event)
            yield event
        except Exception as exc:
            logger.error('Tool %s failed: %s', tool_name, exc, exc_info=True)
            with get_db() as db:
                db.execute_tool_result(
                    call_id,
                    tool_name,
                    persisted_params,
                    None,
                    'failed',
                    0,
                    session_id=session_id,
                    risk_level=risk_info.risk_level,
                    error=str(exc),
                )
            # ── Observability: end tool span with error ──
            _obs_trace_ref = context.get('_obsTrace')
            if self.tracer and _obs_trace_ref:
                try:
                    self.tracer.tool_span(
                        trace=_obs_trace_ref,
                        name=tool_name,
                        input=self.public_params(enriched_params),
                        output={'error': str(exc)},
                        duration_ms=int((time.time() - start) * 1000) if start is not None else 0,
                        status='failed',
                        metadata={'error': str(exc)[:500], 'risk_level': risk_info.risk_level},
                    )
                except Exception as oexc:
                    logger.warning('Tool span (error) end failed: %s', oexc)

            event = ToolResultEvent(call_id, tool_name, 'failed', error=str(exc))
            self.log_agent_event(session_id, event)
            yield event

    async def execute_tool_collect(self, *, session_id: str, tool_name: str, call_id: str, params: dict, context: dict) -> dict:
        events = []
        async for event in self.execute_tool_events(
            session_id=session_id,
            tool_name=tool_name,
            call_id=call_id,
            params=params,
            context=context,
        ):
            events.append(event)
        result_event = next((ev for ev in reversed(events) if isinstance(ev, ToolResultEvent)), None)
        confirmation = next((ev for ev in events if isinstance(ev, ConfirmationRequiredEvent)), None)
        if confirmation:
            return {
                'success': False,
                'status': 'waiting_confirmation',
                'confirmation_required': True,
                'tool': tool_name,
                'callId': call_id,
                'message': 'Waiting for user confirmation',
                'backendEvent': confirmation.__dict__ | {'type': confirmation.event_type},
            }
        if result_event:
            return {
                'success': result_event.status == 'completed',
                'status': result_event.status,
                'result': result_event.result,
                'error': result_event.error,
                'artifact': result_event.artifact,
                'backendEvent': result_event.__dict__ | {'type': result_event.event_type},
            }
        return {'success': False, 'status': 'failed', 'error': f'No result from tool {tool_name}'}

    async def confirm_tool(self, call_id: str, action: str) -> dict:
        action = {'approved': 'approve', 'rejected': 'reject'}.get(action, action)
        if action not in ('approve', 'reject'):
            raise ValueError('Need action approve/reject')
        if action == 'reject':
            pending = await self.pop_pending_call(call_id)
            tool_name = (pending or {}).get('tool_name') or 'unknown'
            params = (pending or {}).get('params') or {}
            session_id = (pending or {}).get('session_id')
            persisted_params = self.persistable_tool_params(params)
            with get_db() as db:
                db.execute_tool_result(call_id, tool_name, persisted_params, None, 'rejected', 0, session_id=session_id, requires_confirmation=True)
            return {
                'status': 'rejected',
                'call_id': call_id,
                'callId': call_id,
                'tool_name': tool_name,
                'toolName': tool_name,
                'session_id': session_id,
                'sessionId': session_id,
                'resumeRequired': False,
            }

        pending = await self.pop_pending_call(call_id)
        if not pending:
            logger.warning('confirm_tool: pending call not found in memory/DB for call_id=%s, attempting tool_calls table recovery', call_id)
            with get_db() as db:
                recovered = db.get_tool_call_by_call_id(call_id)
            if recovered:
                pending = {
                    'call_id': recovered.get('call_id'),
                    'tool_name': recovered.get('tool_name'),
                    'params': recovered.get('params') or {},
                    'session_id': recovered.get('session_id'),
                }
                logger.info('confirm_tool: recovered pending call from tool_calls table: tool=%s', pending['tool_name'])
            else:
                return {'status': 'failed', 'call_id': call_id, 'error': 'Pending confirmation not found. The tool call may have expired or the server restarted. Please retry the operation.'}
        tool_name = pending['tool_name']
        params = pending.get('params') or {}
        session_id = pending.get('session_id')
        persisted_params = self.persistable_tool_params(params)
        tool = self.tool_registry.get(tool_name)
        if not tool:
            return {'status': 'failed', 'call_id': call_id, 'tool_name': tool_name, 'error': f'Tool "{tool_name}" not found'}

        try:
            start = time.time()
            result = await tool.execute(params)
            duration_ms = int((time.time() - start) * 1000)
            with get_db() as db:
                db.execute_tool_result(call_id, tool_name, persisted_params, result.data, 'completed', duration_ms, session_id=session_id, artifact=result.artifact)
            # Cache this approval so future identical calls skip confirmation
            if session_id:
                self.tool_policy.approve(tool_name, persisted_params, session_id)
            payload = {
                'status': 'completed',
                'call_id': call_id,
                'callId': call_id,
                'tool_name': tool_name,
                'toolName': tool_name,
                'result': result.data,
                'artifact': result.artifact,
                'duration_ms': duration_ms,
                'durationMs': duration_ms,
                'session_id': session_id,
                'sessionId': session_id,
                'resumeRequired': bool(session_id),
            }
            if session_id:
                self.log_agent_event(session_id, ToolResultEvent(call_id, tool_name, 'completed', result=result.data, artifact=result.artifact, duration_ms=duration_ms))
            return payload
        except Exception as exc:
            logger.error('Tool %s failed after approval: %s', tool_name, exc, exc_info=True)
            with get_db() as db:
                db.execute_tool_result(call_id, tool_name, persisted_params, None, 'failed', 0, session_id=session_id, error=str(exc))
            if session_id:
                self.log_agent_event(session_id, ToolResultEvent(call_id, tool_name, 'failed', error=str(exc)))
            return {
                'status': 'failed',
                'call_id': call_id,
                'callId': call_id,
                'tool_name': tool_name,
                'toolName': tool_name,
                'session_id': session_id,
                'sessionId': session_id,
                'resumeRequired': bool(session_id),
                'error': str(exc),
            }

    async def run_session(self, session_id: str, message: str, context: dict, planner: UraniaPlanner) -> AsyncGenerator[str, None]:
        self._cancel_flags.pop(session_id, None)
        project_id = context.get('projectId') or context.get('project_id') or 'default'
        # Normalize autonomy_level to canonical field
        context['autonomyLevel'] = context.get('autonomyLevel') or context.get('autonomy_level') or 'medium'

        # ── Observability: create session-level trace ──
        _obs_trace = None
        if self.tracer:
            try:
                _obs_trace = self.tracer.get_trace(
                    session_id=session_id,
                    user_id=context.get('userId') or context.get('user_id'),
                    session_name='urania-agent-session',
                    metadata={
                        'project_id': project_id,
                        'model': context.get('model', ''),
                        'runtime': getattr(planner, 'config', None) and getattr(planner.config, 'runtime', ''),
                    },
                )
                # Inject trace into planner so LLM-level spans are nested under it
                if hasattr(planner, '_obs_trace'):
                    planner._obs_trace = _obs_trace
            except Exception as exc:
                logger.warning('Observability trace creation failed: %s', exc)

        active_skill = select_skill(message, context)
        user_message = strip_slash_command(message, active_skill)
        structure = self.load_context_structure(context)
        if structure:
            context = {**context, 'structure': structure, 'structureId': structure.get('structureId')}
        workspace = self.session_workspace(project_id, session_id)
        skill_info = {
            'name': active_skill.name,
            'slash': active_skill.slash,
            'description': active_skill.description,
            'instructions': active_skill.instructions,
            'toolNames': list(active_skill.tool_names),
        }
        all_tools = self.tool_registry.list_schemas()
        skill_tools = filter_tool_schemas(all_tools, active_skill) or all_tools
        workflow_state = self.context_builder.initial_state(
            session_id=session_id,
            project_id=project_id,
            message=user_message,
            context=context,
            skill_name=active_skill.name,
        )
        self.ensure_project_session(project_id, session_id, context.get('structureId'), context, title=user_message[:60])
        self.context_builder.save_state(session_id, project_id, workflow_state)

        context = {
            **context,
            'projectId': project_id,
            'workDir': str(self.data_dir),
            'sessionWorkspace': str(workspace),
            'tools': skill_tools,
            'allToolsCount': len(all_tools),
            'activeSkill': active_skill.name,
            'activeSkillInfo': skill_info,
            'workflowState': workflow_state,
        }
        # Store observability trace reference for downstream methods
        if _obs_trace:
            context['_obsTrace'] = _obs_trace
        context = self.context_builder.build(
            session_id=session_id,
            project_id=project_id,
            context=context,
            workspace=workspace,
            active_skill=skill_info,
        )
        # Arbor-style research continuation check
        try:
            continuation = get_research_continuation(project_id)
            if continuation:
                context['researchContinuation'] = continuation
        except Exception:
            pass
        # Arbor-style periodic memory consolidation
        try:
            consolidate_memories(project_id)
        except Exception:
            pass

        context['systemPrompt'] = PromptBuilder.build_system_prompt(context, mode='plan')

        with get_db() as db:
            if user_message:
                db.save_message(session_id, f'user-{uuid.uuid4()}', 'user', user_message)

        for event in self.workflow_stage_events(session_id, active_skill.name):
            self.log_agent_event(session_id, event)
            with get_db() as db:
                db.save_workflow_event(session_id, event.step_id, event.step_name, event.status, progress=event.progress, detail=event.detail)
            yield event.to_sse()

        if hasattr(planner, 'set_tool_executor'):
            planner.set_tool_executor(
                lambda tool_name, params, call_id=None: self.execute_tool_collect(
                    session_id=session_id,
                    tool_name=tool_name,
                    call_id=call_id or str(uuid.uuid4()),
                    params=params or {},
                    context=context,
                )
            )

        message_content = ''
        assistant_accumulated_text = ''
        current_msg_id = None
        tool_results: list[dict] = []
        session_done_seen = False
        pending_confirmation_seen = False
        deferred_session_done: SessionDoneEvent | None = None
        deferred_done_loop_event: LoopPatchEvent | None = None
        loop_budget = context.get('budget') or {
            'maxResearchCycles': 3,
            'maxHypothesesPerCycle': 3,
            'maxToolCallsPerTurn': 5,
        }

        plan_loop_event = LoopPatchEvent(
            session_id,
            'plan',
            iteration=0,
            budget=loop_budget,
            detail='Planning next action',
        )
        self.log_agent_event(session_id, plan_loop_event)
        yield plan_loop_event.to_sse()

        async def emit_event(event: PlannerEvent, collected_tool_results: list[dict]):
            nonlocal current_msg_id, message_content, assistant_accumulated_text, session_done_seen, pending_confirmation_seen, deferred_session_done
            # High autonomy level: skip confirmations for all tool calls
            auto_approve = context.get('autonomyLevel') == 'high'
            if isinstance(event, ToolCallEvent):
                if auto_approve and getattr(event, 'requires_confirmation', False):
                    logger.info('Auto-approving tool %s (high autonomy)', event.tool_name)
                if getattr(event, 'already_executed', False):
                    self.log_agent_event(session_id, event)
                    yield event.to_sse()
                    return
                act_event = LoopPatchEvent(
                    session_id,
                    'act',
                    iteration=len(collected_tool_results) + 1,
                    budget=loop_budget,
                    pending_action=event.tool_name,
                    detail=f'Preparing {event.tool_name}',
                )
                self.log_agent_event(session_id, act_event)
                yield act_event.to_sse()
                async for tool_event in self.execute_tool_events(
                    session_id=session_id,
                    tool_name=event.tool_name,
                    call_id=event.call_id,
                    params=event.params,
                    context=context,
                    bypass_confirmation=auto_approve,
                ):
                    if isinstance(tool_event, ToolResultEvent):
                        collected_tool_results.append({
                            'call_id': tool_event.call_id,
                            'tool_name': tool_event.tool_name,
                            'status': tool_event.status,
                            'result': self.budget_tool_output(tool_event, session_id, workspace),
                            'error': tool_event.error,
                            'artifact': tool_event.artifact,
                        })
                        self.merge_tool_result_into_state(workflow_state, tool_event)
                        # Save checkpoint after each tool call
                        try:
                            with get_db() as db:
                                # Strip volatile/large fields from checkpoint context to avoid DB bloat
                                _checkpoint_ctx = {
                                    k: v for k, v in context.items()
                                    if k not in ('tools', 'systemPrompt', '_obsTrace', 'workflowState')
                                }
                                db.save_checkpoint(
                                    session_id, project_id,
                                    step=len(collected_tool_results),
                                    state=workflow_state,
                                    context=_checkpoint_ctx,
                                    summary=f"{tool_event.tool_name}: {tool_event.status}",
                                )
                        except Exception as exc:
                            logger.warning('Checkpoint save failed: %s', exc)
                    elif isinstance(tool_event, ConfirmationRequiredEvent):
                        pending_confirmation_seen = True
                    if self._cancel_flags.get(session_id):
                        yield ErrorEvent('Session cancelled by user', code='USER_CANCELLED').to_sse()
                        return
                    yield tool_event.to_sse()
                    if isinstance(tool_event, ToolResultEvent):
                        observe_event = LoopPatchEvent(
                            session_id,
                            'observe',
                            iteration=len(collected_tool_results),
                            budget=loop_budget,
                            pending_action=tool_event.tool_name,
                            detail=f'{tool_event.tool_name}: {tool_event.status}',
                        )
                        self.log_agent_event(session_id, observe_event)
                        yield observe_event.to_sse()
                    elif isinstance(tool_event, ConfirmationRequiredEvent):
                        pause_event = LoopPatchEvent(
                            session_id,
                            'pause',
                            iteration=len(collected_tool_results),
                            budget=loop_budget,
                            pending_action=tool_event.tool_name,
                            stop_reason='waiting_confirmation',
                            detail=tool_event.description,
                        )
                        self.log_agent_event(session_id, pause_event)
                        yield pause_event.to_sse()
                return

            if isinstance(event, TextDeltaEvent):
                if current_msg_id is None:
                    current_msg_id = event.message_id
                message_content += event.text
                assistant_accumulated_text += event.text
            elif isinstance(event, TextDoneEvent):
                with get_db() as db:
                    db.save_message(session_id, event.message_id, 'assistant', message_content)
                current_msg_id = None
                message_content = ''
            elif isinstance(event, ToolResultEvent):
                if not getattr(event, 'already_persisted', False):
                    with get_db() as db:
                        db.execute_tool_result(event.call_id, event.tool_name, {}, event.result, event.status, event.duration_ms, session_id=session_id, artifact=event.artifact, error=event.error)
            elif isinstance(event, WorkflowPatchEvent) and event.status == 'completed':
                with get_db() as db:
                    db.save_workflow_event(session_id, event.step_id, event.step_name, event.status, progress=event.progress, detail=event.detail)
            elif isinstance(event, SessionDoneEvent):
                session_done_seen = True
                deferred_session_done = event
                return

            self.log_agent_event(session_id, event)
            yield event.to_sse()

        async for event in planner.plan(session_id, user_message, context):
            async for sse in emit_event(event, tool_results):
                yield sse

        if tool_results and not session_done_seen and not pending_confirmation_seen and hasattr(planner, 'summarize_tool_results'):
            # Single-round summarization: generate the final answer after tool execution.
            # Multi-round loops produce duplicate output and confuse the frontend.
            summarize_event = LoopPatchEvent(
                session_id,
                'summarize',
                iteration=len(tool_results),
                budget=loop_budget,
                detail='Summarizing backend tool results',
            )
            self.log_agent_event(session_id, summarize_event)
            yield summarize_event.to_sse()
            context['systemPrompt'] = PromptBuilder.build_system_prompt(context, mode='summarize')
            async for summary_event in planner.summarize_tool_results(session_id, user_message, context, tool_results):
                if isinstance(summary_event, ToolCallEvent):
                    logger.warning(
                        'Ignoring tool call %s during terminal summarization for session %s',
                        summary_event.tool_name,
                        session_id,
                    )
                    continue
                async for sse in emit_event(summary_event, []):
                    yield sse

        if pending_confirmation_seen:
            session_done_seen = True

        if not session_done_seen:
            deferred_done_loop_event = LoopPatchEvent(
                session_id,
                'done',
                iteration=len(tool_results),
                budget=loop_budget,
                stop_reason='completed',
                detail='Planner session completed',
            )
            deferred_session_done = SessionDoneEvent(session_id, 'Planner session completed')
            session_done_seen = True

        if message_content:
            with get_db() as db:
                db.save_message(session_id, current_msg_id or f'assistant-{uuid.uuid4()}', 'assistant', message_content)
        workflow_state['updatedAt'] = int(time.time() * 1000)
        self.context_builder.save_state(session_id, project_id, workflow_state)
        memory_writes = []
        if not pending_confirmation_seen:
            memory_writes = self.context_builder.update_memory_after_run(
                session_id=session_id,
                project_id=project_id,
                user_message=user_message,
                assistant_text=assistant_accumulated_text,
                tool_results=tool_results,
            )
        for memory in memory_writes:
            memory_event = MemoryWriteEvent(
                memory.get('memoryId', ''),
                memory.get('memoryType', ''),
                memory.get('title', ''),
                status='updated' if int((memory.get('metadata') or {}).get('observedCount') or 1) > 1 else 'created',
                reversible=bool((memory.get('metadata') or {}).get('reversible', True)),
            )
            self.log_agent_event(session_id, memory_event)
            yield memory_event.to_sse()
        with get_db() as db:
            # Set session title from first user message if summary is empty/placeholder
            session = db.get_session(session_id)
            if session and (not session.get('summary') or session.get('summary') == '新对话'):
                db.update_session_summary(session_id, user_message[:60] if user_message else '对话 ' + session_id[:8])

        # Arbor-style proactive suggestions, consolidation, and belief update
        if not pending_confirmation_seen:
            try:
                consolidated = consolidate_memories(project_id)
                if consolidated:
                    logger.info('Consolidated %d memory groups for project %s', consolidated, project_id)
            except Exception as _mce:
                logger.warning('Memory consolidation failed: %s', _mce)
            try:
                suggestions = generate_suggestions(project_id=project_id, session_id=session_id)
                if suggestions:
                    self.log_agent_event(session_id, {'suggestions': suggestions, 'type': 'suggestions'})
            except Exception as _se:
                logger.warning('Suggestion generation failed: %s', _se)
            try:
                update_belief_after_session(project_id, session_id, tool_results)
            except Exception as _be:
                logger.warning('Post-session belief update failed: %s', _be)

        if not pending_confirmation_seen:
            if deferred_done_loop_event:
                self.log_agent_event(session_id, deferred_done_loop_event)
                yield deferred_done_loop_event.to_sse()
            if deferred_session_done:
                self.log_agent_event(session_id, deferred_session_done)
                yield deferred_session_done.to_sse()

    async def resume_after_confirmation(
        self,
        session_id: str,
        call_id: str | None,
        context: dict,
        planner: UraniaPlanner,
    ) -> AsyncGenerator[str, None]:
        """Resume a paused session after a confirmed tool call without adding a fake user turn."""
        self._cancel_flags.pop(session_id, None)
        with get_db() as db:
            session = db.get_session(session_id)
            if not session:
                yield ErrorEvent(f'Session {session_id} not found', code='SESSION_NOT_FOUND').to_sse()
                yield SessionDoneEvent(session_id, 'Resume failed').to_sse()
                return
            project_id = context.get('projectId') or context.get('project_id') or session.get('project_id') or 'default'
            messages = db.get_session_messages(session_id)
            tool_row = db.get_tool_call_by_call_id(call_id) if call_id else None
            if not tool_row:
                calls = [
                    row for row in db.get_tool_calls(session_id)
                    if row.get('status') in {'completed', 'failed', 'rejected'}
                ]
                tool_row = calls[-1] if calls else None
            artifacts = db.get_session_artifacts(session_id)

        if not tool_row:
            yield ErrorEvent('No confirmed tool result found to resume from', code='RESUME_NO_TOOL_RESULT').to_sse()
            yield SessionDoneEvent(session_id, 'Resume failed').to_sse()
            return

        user_message = next((m.get('content') or '' for m in reversed(messages) if m.get('role') == 'user'), '')
        workspace = self.session_workspace(project_id, session_id)
        active_skill = select_skill(user_message, context)
        skill_info = {
            'name': active_skill.name,
            'slash': active_skill.slash,
            'description': active_skill.description,
            'instructions': active_skill.instructions,
            'toolNames': list(active_skill.tool_names),
        }
        all_tools = self.tool_registry.list_schemas()
        skill_tools = filter_tool_schemas(all_tools, active_skill) or all_tools
        workflow_state = self.context_builder.initial_state(
            session_id=session_id,
            project_id=project_id,
            message=user_message,
            context=context,
            skill_name=active_skill.name,
        )
        structure = self.load_context_structure({**context, 'projectId': project_id})
        if structure:
            context = {**context, 'structure': structure, 'structureId': structure.get('structureId')}
        context = self.context_builder.build(
            session_id=session_id,
            project_id=project_id,
            context={
                **context,
                'projectId': project_id,
                'workDir': str(self.data_dir),
                'sessionWorkspace': str(workspace),
                'tools': skill_tools,
                'allToolsCount': len(all_tools),
                'activeSkill': active_skill.name,
                'activeSkillInfo': skill_info,
                'workflowState': workflow_state,
            },
            workspace=workspace,
            active_skill=skill_info,
        )
        context['systemPrompt'] = PromptBuilder.build_system_prompt(context, mode='summarize')

        artifact_lookup = {
            item.get('artifact_id'): {
                'id': item.get('artifact_id'),
                'name': item.get('name'),
                'type': item.get('type'),
                'size': item.get('size'),
                'path': item.get('path'),
                'modifiedAt': item.get('modified_at'),
            }
            for item in artifacts
        }
        result = self._load_json_field(tool_row.get('result'), tool_row.get('result'))
        tool_result = {
            'call_id': tool_row.get('call_id'),
            'tool_name': tool_row.get('tool_name'),
            'status': tool_row.get('status'),
            'result': summarize_tool_result(result, 5000),
            'error': tool_row.get('error'),
            'artifact': artifact_lookup.get(tool_row.get('artifact_id')),
        }
        self.merge_tool_result_into_state(workflow_state, ToolResultEvent(
            str(tool_result.get('call_id') or call_id or uuid.uuid4()),
            str(tool_result.get('tool_name') or 'tool'),
            str(tool_result.get('status') or 'completed'),
            result=result,
            artifact=tool_result.get('artifact'),
            error=tool_result.get('error'),
            duration_ms=int(tool_row.get('duration_ms') or 0),
        ))

        summarize_event = LoopPatchEvent(
            session_id,
            'summarize',
            iteration=1,
            budget=context.get('budget') or {'maxToolCallsPerTurn': 0},
            pending_action=tool_result.get('tool_name'),
            detail='Resuming after confirmed tool result',
        )
        self.log_agent_event(session_id, summarize_event)
        yield summarize_event.to_sse()

        assistant_text = ''
        current_msg_id = None
        message_content = ''
        if hasattr(planner, 'summarize_tool_results'):
            async for event in planner.summarize_tool_results(session_id, user_message, context, [tool_result]):
                if isinstance(event, ToolCallEvent):
                    logger.warning('Ignoring tool call %s during confirmation resume for session %s', event.tool_name, session_id)
                    continue
                if isinstance(event, TextDeltaEvent):
                    current_msg_id = current_msg_id or event.message_id
                    message_content += event.text
                    assistant_text += event.text
                elif isinstance(event, TextDoneEvent):
                    with get_db() as db:
                        db.save_message(session_id, event.message_id, 'assistant', message_content)
                    current_msg_id = None
                    message_content = ''
                elif isinstance(event, SessionDoneEvent):
                    continue
                self.log_agent_event(session_id, event)
                yield event.to_sse()

        if not assistant_text:
            msg_id = f'assistant-{uuid.uuid4()}'
            status = tool_result.get('status') or 'completed'
            text = f'Confirmed tool `{tool_result.get("tool_name")}` finished with status `{status}`.'
            delta = TextDeltaEvent(text, msg_id)
            done = TextDoneEvent(msg_id)
            assistant_text = text
            self.log_agent_event(session_id, delta)
            yield delta.to_sse()
            with get_db() as db:
                db.save_message(session_id, msg_id, 'assistant', text)
            self.log_agent_event(session_id, done)
            yield done.to_sse()
        elif message_content:
            with get_db() as db:
                db.save_message(session_id, current_msg_id or f'assistant-{uuid.uuid4()}', 'assistant', message_content)

        workflow_state['updatedAt'] = int(time.time() * 1000)
        self.context_builder.save_state(session_id, project_id, workflow_state)
        memory_writes = self.context_builder.update_memory_after_run(
            session_id=session_id,
            project_id=project_id,
            user_message=user_message,
            assistant_text=assistant_text,
            tool_results=[tool_result],
        )
        for memory in memory_writes:
            memory_event = MemoryWriteEvent(
                memory.get('memoryId', ''),
                memory.get('memoryType', ''),
                memory.get('title', ''),
                status='updated' if int((memory.get('metadata') or {}).get('observedCount') or 1) > 1 else 'created',
                reversible=bool((memory.get('metadata') or {}).get('reversible', True)),
            )
            self.log_agent_event(session_id, memory_event)
            yield memory_event.to_sse()
        try:
            update_belief_after_session(project_id, session_id, [tool_result])
        except Exception as exc:
            logger.warning('Post-resume belief update failed: %s', exc)
        done_loop_event = LoopPatchEvent(
            session_id,
            'done',
            iteration=1,
            budget=context.get('budget') or {'maxToolCallsPerTurn': 0},
            stop_reason='completed',
            detail='Confirmation resume completed',
        )
        self.log_agent_event(session_id, done_loop_event)
        yield done_loop_event.to_sse()
        final_event = SessionDoneEvent(session_id, 'Confirmation resume completed')
        self.log_agent_event(session_id, final_event)
        yield final_event.to_sse()

    def enrich_params(self, session_id: str, params: dict, context: dict) -> dict:
        structure = params.get('structure') or context.get('structure') or self.load_context_structure(context)
        project_id = context.get('projectId') or context.get('project_id') or params.get('project_id') or params.get('projectId') or 'default'
        enriched = {
            **(params or {}),
            'project_id': project_id,
            'session_id': session_id,
            'structure_id': (
                context.get('structureId') or context.get('structure_id') or
                params.get('structure_id') or params.get('structureId') or
                (structure or {}).get('structureId')
            ),
            'workspace_dir': str(self.session_workspace(project_id, session_id)),
        }
        if structure:
            enriched['structure'] = structure
        # Inject harness and context references for DispatchSubAgentTool
        enriched['_harness'] = self
        enriched['_context'] = context
        self.ensure_project_session(project_id, session_id, enriched.get('structure_id'), context)
        return enriched

    async def save_pending_call(self, *, call_id: str, tool_name: str, params: dict, session_id: str | None, risk_level: str, description: str, timeout_sec: int = 300):
        async with self._pending_lock:
            self.pending_calls[call_id] = {'call_id': call_id, 'tool_name': tool_name, 'params': params, 'session_id': session_id}
        persisted_params = self.persistable_tool_params(params)
        with get_db() as db:
            db.save_pending_confirmation(call_id=call_id, session_id=session_id, tool_name=tool_name, params=persisted_params, risk_level=risk_level, description=description, timeout_sec=timeout_sec)
            db.execute_tool_result(call_id, tool_name, persisted_params, None, 'waiting_confirmation', 0, session_id=session_id, risk_level=risk_level, requires_confirmation=True)

    async def pop_pending_call(self, call_id: str) -> dict | None:
        async with self._pending_lock:
            pending = self.pending_calls.pop(call_id, None)
        with get_db() as db:
            stored = db.get_pending_confirmation(call_id)
            db.delete_pending_confirmation(call_id)
        if pending:
            return pending
        if stored:
            return {'call_id': stored.get('call_id'), 'tool_name': stored.get('tool_name'), 'params': stored.get('params') or {}, 'session_id': stored.get('session_id')}
        return None

    def log_agent_event(self, session_id: str | None, event: PlannerEvent):
        if not session_id:
            return
        try:
            if isinstance(event, dict):
                event_type = str(event.get('type') or 'event')
                payload = self.sanitize_payload(event)
            else:
                event_type = getattr(event, 'event_type', 'event')
                payload = self.sanitize_payload(event.__dict__)
            with get_db() as db:
                db.save_agent_event(session_id, event_type, payload)
        except Exception:
            logger.warning('Failed to persist agent event %s', getattr(event, 'event_type', 'event') if not isinstance(event, dict) else event.get('type', 'event'), exc_info=True)

    def persistable_tool_params(self, params: dict) -> dict:
        return _sanitize_payload(_public_tool_params(params))

    def public_params(self, params: dict) -> dict:
        return _public_tool_params(params)

    def workflow_stage_events(self, session_id: str, skill_name: str) -> list[WorkflowPatchEvent]:
        return [
            WorkflowPatchEvent(session_id, 'input_sanitize', 'Input sanitization', 'completed', 100, 'User request normalized'),
            WorkflowPatchEvent(session_id, 'workspace', 'Session workspace', 'completed', 100, 'Workspace ready'),
            WorkflowPatchEvent(session_id, 'context_build', 'Dynamic context', 'completed', 100, 'Project context compressed'),
            WorkflowPatchEvent(session_id, 'skill_select', 'Skill activation', 'completed', 100, skill_name),
        ]

    def budget_tool_output(self, event: ToolResultEvent, session_id: str, workspace: Path) -> object:
        """Keep planner context compact while preserving full outputs as artifacts."""
        result = event.result
        try:
            encoded = json.dumps(result, ensure_ascii=False)
        except Exception:
            encoded = str(result)
        if len(encoded) <= int(os.getenv('MATGEN_TOOL_RESULT_CONTEXT_BYTES', '12000')):
            return summarize_tool_result(result, 5000)

        artifacts_dir = workspace / 'artifacts'
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        artifact_id = f'tool-output-{event.call_id}'
        artifact_path = artifacts_dir / f'{artifact_id}.json'
        artifact_path.write_text(encoded, encoding='utf-8')
        artifact = {
            'id': artifact_id,
            'name': f'{event.tool_name}_full_result.json',
            'type': 'tool_output',
            'size': len(encoded.encode('utf-8')),
            'path': str(artifact_path),
            'modifiedAt': int(time.time() * 1000),
        }
        with get_db() as db:
            db.save_artifact(event.call_id, artifact)
        return {
            'status': event.status,
            'artifactId': artifact_id,
            'artifactPath': str(artifact_path),
            'preview': encoded[:3000] + '\n...[truncated, full output saved as artifact]...\n' + encoded[-1500:],
        }

    def merge_tool_result_into_state(self, state: dict, event: ToolResultEvent):
        completed = state.setdefault('completedSteps', [])
        label = f'tool:{event.tool_name}:{event.status}'
        if label not in completed:
            completed.append(label)
        if event.artifact:
            artifacts = state.setdefault('lastArtifacts', [])
            artifacts.insert(0, event.artifact)
            del artifacts[12:]
        if event.status == 'waiting_confirmation':
            pending = state.setdefault('pendingConfirmations', [])
            pending.append({'callId': event.call_id, 'toolName': event.tool_name})

    def loop_signature(self, tool_name: str, params: dict) -> str:
        return _stable_tool_signature(tool_name, params)

    def sanitize_payload(self, payload):
        return _sanitize_payload(payload)

    def _load_json_field(self, value, fallback=None):
        if not isinstance(value, str):
            return value
        try:
            return json.loads(value)
        except Exception:
            return fallback

    def request_cancel(self, session_id: str):
        self._cancel_flags[session_id] = True

    @staticmethod
    def _safe(value: str) -> str:
        import re
        raw = str(value or 'default')
        # Block path traversal in the raw input before sanitisation
        if raw.startswith('.') or '..' in str(raw):
            return 'default'
        cleaned = ''.join(ch if ch.isalnum() or ch in '_-' else '_' for ch in raw).strip('_') or 'default'
        # Collapse repeated underscores
        cleaned = re.sub(r'_+', '_', cleaned)
        return cleaned
