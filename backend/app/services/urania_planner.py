"""
Urania planner runtime adapters.

The external planner owns planning only. The backend owns tool execution,
confirmation, persistence, and artifact bookkeeping.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import resource
import shlex
import shutil
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncGenerator, Optional

logger = logging.getLogger(__name__)

try:
    from openai import AsyncOpenAI
    _HAS_OPENAI = True
except ImportError:
    AsyncOpenAI = None
    _HAS_OPENAI = False
    logger.warning('openai SDK not installed -- LLMPlanner unavailable')

from .model_router import ModelRouter, ModelRouterError
from .agent_prompt import PromptBuilder

# Lazy import for observability helpers (avoided at top-level to keep NoopTracer path clean)
def _get_obs_helpers():
    from ..observability.helpers import (
        extract_token_usage_from_stream,
        serialize_messages_for_langfuse,
        compute_retry_metadata,
    )
    return extract_token_usage_from_stream, serialize_messages_for_langfuse, compute_retry_metadata


# ─── Retry & Fallback Infrastructure ─────────────────────────────

# Exponential backoff with jitter for LLM API calls
_DEFAULT_MAX_RETRIES = 3
_RETRYABLE_STATUSES = {429, 500, 502, 503, 504}  # rate limit + server errors
_RETRYABLE_EXCEPTIONS = (
    ConnectionError,
    TimeoutError,
    asyncio.TimeoutError,
)


def _retry_delay(attempt: int, base: float = 1.0, max_delay: float = 30.0) -> float:
    """Exponential backoff with full jitter: random(0, min(max, base * 2^attempt))."""
    import random
    cap = min(max_delay, base * (2 ** attempt))
    return random.uniform(0, cap)


def _should_retry(exc: BaseException) -> bool:
    """Check whether an exception is transient and worth retrying."""
    if isinstance(exc, _RETRYABLE_EXCEPTIONS):
        return True
    # Check HTTP status code for OpenAI APIErrors
    status = getattr(exc, 'status_code', None) or getattr(exc, 'http_status', None)
    if status and status in _RETRYABLE_STATUSES:
        return True
    msg = str(exc).lower()
    for token in ('rate limit', 'rate_limit', 'timeout', 'server error',
                  'service unavailable', 'bad gateway', 'internal server',
                  'connection', 'temporary', 'overloaded', 'econnreset',
                  'econnrefused', 'eai_again', 'too many requests', '529'):
        if token in msg:
            return True
    return False


def _truncate_context(system: str, max_chars: int = 32000) -> str:
    """Protect against context overflow by truncating oversized system prompts."""
    if len(system) <= max_chars:
        return system
    logger.warning('System prompt exceeds %d chars (%d) — truncating', max_chars, len(system))
    # Keep the head (identity + principles) and tail (tools + memories)
    head_limit = max_chars // 2
    tail_limit = max_chars - head_limit - 80
    head = system[:head_limit]
    tail = system[-tail_limit:] if tail_limit > 0 else ''
    return f'{head}\n\n...[CONTEXT TRUNCATED: {len(system) - max_chars} chars removed]...\n\n{tail}'


def _fallback_tool_summary(tool_results: list[dict], locale: str = 'en-US') -> str:
    if str(locale).lower().startswith('zh'):
        lines = ['工具已执行完成，但模型在最终总结阶段请求了新工具调用，因此后端已阻止该请求。结果摘要：']
        for item in tool_results[:8]:
            name = item.get('tool_name') or item.get('toolName') or 'tool'
            status = item.get('status') or 'unknown'
            artifact = item.get('artifact') or {}
            artifact_name = artifact.get('name') or artifact.get('path') or ''
            suffix = f'，文件：{artifact_name}' if artifact_name else ''
            lines.append(f'- {name}: {status}{suffix}')
        return '\n'.join(lines)

    lines = ['The tool run completed, but the model requested another tool during terminal summarization, so the backend blocked it. Result summary:']
    for item in tool_results[:8]:
        name = item.get('tool_name') or item.get('toolName') or 'tool'
        status = item.get('status') or 'unknown'
        artifact = item.get('artifact') or {}
        artifact_name = artifact.get('name') or artifact.get('path') or ''
        suffix = f', artifact: {artifact_name}' if artifact_name else ''
        lines.append(f'- {name}: {status}{suffix}')
    return '\n'.join(lines)


def _ensure_inside_workspace(sub_path: str | Path, work_dir: Path) -> Path:
    """Resolve a path relative to work_dir and assert it stays within work_dir."""
    target = (work_dir / Path(sub_path)).resolve()
    wd = work_dir.resolve()
    if wd not in target.parents and target != wd:
        raise RuntimeError(f'Path traversal blocked: {target} is outside workspace {wd}')
    return target


def _resolve_model_chain(
    router: ModelRouter,
    primary: str,
    fallbacks: list[str] | None = None,
) -> list[dict]:
    """Resolve a chain of model configs, primary first, then fallbacks."""
    chain: list[dict] = []
    tried = set()
    for name in [primary] + (fallbacks or []):
        if not name or name in tried:
            continue
        tried.add(name)
        try:
            cfg = router.resolve_by_name(name)
            chain.append({'name': name, 'cfg': cfg, 'base_url': cfg.base_url, 'api_key': cfg.api_key})
        except ModelRouterError:
            logger.warning('Model %s not found in router, skipping fallback', name)
    return chain


class PlannerEvent:
    """Base event from planner."""

    event_type: str = ''

    def to_sse(self) -> str:
        data = {**self.__dict__, 'type': self.event_type}
        return f'data: {json.dumps(data, ensure_ascii=False)}\n\n'


class TextDeltaEvent(PlannerEvent):
    event_type = 'text_delta'

    def __init__(self, text: str, message_id: str):
        self.text = text
        self.message_id = message_id


class TextDoneEvent(PlannerEvent):
    event_type = 'text_done'

    def __init__(self, message_id: str):
        self.message_id = message_id


class ReasoningDeltaEvent(PlannerEvent):
    """Streaming reasoning/thinking content (e.g. DeepSeek-R1, QwQ)."""

    event_type = 'reasoning_delta'

    def __init__(self, text: str, message_id: str):
        self.text = text
        self.message_id = message_id


class ReasoningDoneEvent(PlannerEvent):
    """Marks the end of the reasoning content stream."""

    event_type = 'reasoning_done'

    def __init__(self, message_id: str):
        self.message_id = message_id


class ToolCallEvent(PlannerEvent):
    event_type = 'tool_call'

    def __init__(
        self,
        call_id: str,
        tool_name: str,
        params: dict,
        risk_level: str = 'safe',
        requires_confirmation: bool = False,
    ):
        self.call_id = call_id
        self.tool_name = tool_name
        self.params = params
        self.status = 'preparing'
        self.risk_level = risk_level
        self.requires_confirmation = requires_confirmation


class ToolCallStartedEvent(PlannerEvent):
    """Frontend-visible tool call that has already been executed by Urania."""

    event_type = 'tool_call'

    def __init__(
        self,
        call_id: str,
        tool_name: str,
        params: dict,
        risk_level: str = 'safe',
        requires_confirmation: bool = False,
    ):
        self.call_id = call_id
        self.tool_name = tool_name
        self.params = params
        self.status = 'preparing'
        self.risk_level = risk_level
        self.requires_confirmation = requires_confirmation


class ToolResultEvent(PlannerEvent):
    event_type = 'tool_result'

    def __init__(
        self,
        call_id: str,
        tool_name: str,
        status: str,
        result=None,
        error: Optional[str] = None,
        artifact: Optional[dict] = None,
        duration_ms: int = 0,
    ):
        self.call_id = call_id
        self.tool_name = tool_name
        self.status = status
        self.result = result
        self.error = error
        self.artifact = artifact
        self.duration_ms = duration_ms


class WorkflowPatchEvent(PlannerEvent):
    event_type = 'workflow_patch'

    def __init__(
        self,
        workflow_id: str,
        step_id: str,
        step_name: str,
        status: str,
        progress: Optional[int] = None,
        detail: Optional[str] = None,
    ):
        self.workflow_id = workflow_id
        self.step_id = step_id
        self.step_name = step_name
        self.status = status
        self.progress = progress
        self.detail = detail


class LoopPatchEvent(PlannerEvent):
    event_type = 'loop_patch'

    def __init__(
        self,
        session_id: str,
        phase: str,
        iteration: int = 0,
        cycle: Optional[int] = None,
        budget: Optional[dict] = None,
        pending_action: Optional[str] = None,
        stop_reason: Optional[str] = None,
        detail: Optional[str] = None,
    ):
        self.session_id = session_id
        self.phase = phase
        self.iteration = iteration
        self.cycle = cycle
        self.budget = budget or {}
        self.pending_action = pending_action
        self.stop_reason = stop_reason
        self.detail = detail


class MemoryWriteEvent(PlannerEvent):
    event_type = 'memory_write'

    def __init__(
        self,
        memory_id: str,
        memory_type: str,
        title: str,
        status: str = 'created',
        reversible: bool = True,
    ):
        self.memory_id = memory_id
        self.memory_type = memory_type
        self.title = title
        self.status = status
        self.reversible = reversible


class ConfirmationRequiredEvent(PlannerEvent):
    event_type = 'confirmation_required'

    def __init__(
        self,
        call_id: str,
        tool_name: str,
        description: str,
        risk_level: str,
        params: dict,
        timeout_sec: int = 300,
    ):
        self.call_id = call_id
        self.tool_name = tool_name
        self.description = description
        self.risk_level = risk_level
        self.params = params
        self.timeout_sec = timeout_sec


class SessionDoneEvent(PlannerEvent):
    event_type = 'session_done'

    def __init__(self, session_id: str, summary: str = ''):
        self.session_id = session_id
        self.summary = summary


class ErrorEvent(PlannerEvent):
    event_type = 'error'

    def __init__(self, message: str, code: str = 'PI_ERROR'):
        self.code = code
        self.message = message


class SubAgentResultEvent(PlannerEvent):
    """Result of a dispatched sub-agent, returned as a tool-like result."""
    event_type = 'subagent_result'

    def __init__(
        self,
        call_id: str,
        subagent_name: str,
        status: str,
        result: Optional[dict] = None,
        error: Optional[str] = None,
        duration_ms: int = 0,
    ):
        self.call_id = call_id
        self.subagent_name = subagent_name
        self.status = status
        self.result = result
        self.error = error
        self.duration_ms = duration_ms


class UraniaPlanner:
    async def plan(
        self,
        session_id: str,
        user_message: str,
        context: dict,
    ) -> AsyncGenerator[PlannerEvent, None]:
        raise NotImplementedError

    async def continue_after_tools(
        self,
        session_id: str,
        user_message: str,
        context: dict,
        tool_results: list[dict],
    ) -> AsyncGenerator[PlannerEvent, None]:
        """Continue planning from persisted tool observations.

        Runtime-specific planners may override this. The default is stateless
        and reconstructs the continuation prompt, which also works after a
        backend restart or confirmation pause.
        """
        continuation = (
            user_message
            + '\n\nContinue the same task using these backend tool observations. '
              'Call another tool only when needed; otherwise provide the final answer.\n'
            + json.dumps(tool_results, ensure_ascii=False)
        )
        async for event in self.plan(session_id, continuation, context):
            yield event


@dataclass
class UraniaRuntimeConfig:
    """Brand-neutral runtime config for Pi/Urania/LLM planners."""

    runtime: str = 'real'
    kind: str = 'llm'
    source: str = 'llm'
    command: str = ''
    models_path: str = ''
    timeout_seconds: float = 180.0
    default_provider: str = ''
    default_model: str = ''
    max_memory_mb: int = 2048
    max_cpu_seconds: int = 60

    @classmethod
    def from_env(cls) -> 'UraniaRuntimeConfig':
        requested = (os.getenv('MATGEN_AGENT_RUNTIME') or os.getenv('MATGEN_URANIA_RUNTIME')
                     or os.getenv('TCLAW_PI_RUNTIME') or 'auto').lower()
        explicit_command = (
            os.getenv('MATGEN_AGENT_COMMAND') or os.getenv('MATGEN_URANIA_COMMAND')
            or os.getenv('TCLAW_PI_COMMAND') or os.getenv('LEGACY_MATGEN_URANIA_RPC_COMMAND')
            or os.getenv('MATCLAW_PI_RPC_COMMAND') or ''
        )
        discovered = _discover_runtime_candidate()
        cmd = '' if requested in {'llm', 'mock'} else (explicit_command or discovered['command'])
        kind = requested if requested in {'pi', 'urania', 'llm', 'mock'} else _runtime_kind(cmd)
        source = 'llm' if not cmd else ('explicit' if explicit_command else discovered['source'])
        return cls(
            runtime='mock' if requested == 'mock' else 'real',
            kind=kind,
            source=source,
            command=cmd,
            models_path=os.getenv('MATGEN_AGENT_MODELS_FILE')
            or os.getenv('MATGEN_URANIA_MODELS_FILE')
            or os.getenv('TCLAW_PI_MODELS_FILE')
            or os.getenv('LEGACY_MATGEN_URANIA_MODELS_FILE')
            or os.getenv('MATCLAW_PI_MODELS_FILE')
            or str(Path.home() / ('.pi' if kind == 'pi' else '.urania') / 'agent' / 'models.json'),
            timeout_seconds=float(os.getenv('MATGEN_AGENT_TIMEOUT_SECONDS') or os.getenv('MATGEN_URANIA_TIMEOUT_SECONDS') or os.getenv('TCLAW_PI_TIMEOUT_SECONDS') or '180'),
            default_provider=os.getenv('MATGEN_DEFAULT_PROVIDER') or os.getenv('TCLAW_DEFAULT_PROVIDER', ''),
            default_model=os.getenv('MATGEN_DEFAULT_MODEL') or os.getenv('TCLAW_DEFAULT_MODEL', ''),
            max_memory_mb=int(os.getenv('MATGEN_AGENT_MAX_MEMORY_MB') or os.getenv('MATGEN_URANIA_MAX_MEMORY_MB') or os.getenv('TCLAW_PI_MAX_MEMORY_MB') or '2048'),
            max_cpu_seconds=int(os.getenv('MATGEN_AGENT_MAX_CPU_SECONDS') or os.getenv('MATGEN_URANIA_MAX_CPU_SECONDS') or os.getenv('TCLAW_PI_MAX_CPU_SECONDS') or '60'),
        )


def _runtime_kind(command: str) -> str:
    lowered = str(command or '').lower()
    return 'pi' if '/pi/' in lowered or Path(lowered).name.startswith('pi') else 'urania' if command else 'llm'


def _discover_runtime_candidate() -> dict:
    """Find one Pi-compatible runtime without packaging duplicate binaries."""
    names = (
        ('vendor', 'pi', 'pi'),
        ('vendor', 'pi', 'bin', 'pi'),
        ('pi', 'pi'),
        ('pi', 'bin', 'pi'),
        ('vendor', 'urania', 'urania'),
        ('vendor', 'urania', 'bin', 'urania'),
        ('vendor', 'urania', 'urania-darwin-arm64'),
        ('vendor', 'urania', 'urania-macos-arm64'),
        ('urania', 'urania'),
        ('urania', 'bin', 'urania'),
        ('urania', 'urania-darwin-arm64'),
        ('urania', 'urania-macos-arm64'),
    )
    for root in Path(__file__).resolve().parents:
        for parts in names:
            candidate = root.joinpath(*parts)
            if candidate.exists() and os.access(candidate, os.X_OK):
                return {'command': str(candidate), 'source': 'bundled', 'kind': _runtime_kind(str(candidate))}
    for name in ('pi', 'urania'):
        found = shutil.which(name)
        if found:
            return {'command': found, 'source': 'system', 'kind': name}
    return {'command': '', 'source': 'llm', 'kind': 'llm'}


def _discover_runtime_command() -> str:
    return str(_discover_runtime_candidate()['command'])


def _discover_extension_path() -> str:
    """Find the MatGen/Pi/Urania tool proxy in dev and packaged layouts."""
    explicit = os.getenv('MATGEN_AGENT_EXTENSION') or os.getenv('MATGEN_URANIA_EXTENSION') or os.getenv('TCLAW_PI_EXTENSION')
    if explicit and Path(explicit).exists():
        return explicit
    for root in Path(__file__).resolve().parents:
        for directory, filenames in (
            ('matgen-extensions', ('matgen-tools.js', 'matgen-tools.ts')),
            ('pi-extensions', ('tclaw-tools.js', 'tclaw-tools.ts')),
            ('urania-extensions', ('urania-tools.js', 'urania-tools.ts')),
        ):
            for filename in filenames:
                candidate = root / directory / filename
                if candidate.exists():
                    return str(candidate)
    return ''


def planner_from_env() -> UraniaPlanner:
    config = UraniaRuntimeConfig.from_env()
    if config.runtime == 'mock':
        return MockUraniaPlanner()
    if config.command:
        return UraniaRpcPlanner(config)
    return LLMPlanner(config)


def sync_urania_models(providers: dict, models_path: str | None = None) -> tuple[list[dict], str]:
    """Upsert Urania providers into Urania's models.json and return flat model list."""
    target = Path(models_path or UraniaRuntimeConfig.from_env().models_path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)

    data: dict = {}
    if target.exists():
        try:
            data = json.loads(target.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            data = {}

    existing = data.setdefault('providers', {})
    for key in list(existing.keys()):
        if key.startswith('urania-') or key.startswith('matgen-'):
            existing.pop(key)

    flat_models: list[dict] = []
    for provider_name, provider_config in providers.items():
        if not isinstance(provider_config, dict):
            continue
        provider_id = _provider_id(provider_name, provider_config)
        existing[provider_id] = provider_config
        for model in provider_config.get('models', []):
            if isinstance(model, dict):
                flat_models.append({
                    'id': model.get('id') or model.get('name') or provider_id,
                    'name': model.get('name') or model.get('id') or provider_id,
                    'provider': provider_id,
                })

    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    return flat_models, str(target)


# ─── Observability helper ────────────────────────────────────────

def _end_llm_span(
    span,
    all_chunks: list,
    text: str,
    reasoning: str,
    start_time: float,
    finish_reason: str,
    tool_call_count: int,
    attempt_count: int,
    error: str | None = None,
    model_chain: list | None = None,
    fallback_info: list | None = None,
):
    """Complete an LLM generation span with token usage and timing."""
    try:
        _extract, _serialize, _retry = _get_obs_helpers()
        duration_ms = int((time.monotonic() - start_time) * 1000)
        usage = _extract(all_chunks) if all_chunks else None
        meta = {
            'duration_ms': duration_ms,
            'finish_reason': finish_reason,
            'tool_calls': tool_call_count,
            **(_retry(attempt_count, error, model_chain or [])),
        }
        if fallback_info:
            meta['fallbacks'] = fallback_info
        if error:
            meta['error'] = error[:500]
        # Langfuse v4.x: use update() for data, then end() with just end_time
        output_data = {'content': text, 'reasoning': reasoning} if not error else {'error': error}
        span.update(
            output=output_data,
            usage_details={
                'input': (usage or {}).get('input', 0),
                'output': (usage or {}).get('output', 0),
            } if usage else None,
            metadata=meta,
        )
        span.end()
    except Exception as oexc:
        logger.warning('LLM span end failed: %s', oexc)


class LLMPlanner(UraniaPlanner):
    """Planner backed by any OpenAI-compatible LLM via ModelRouter.

    Features:
    - Exponential backoff retry for API errors
    - Model fallback chain (primary → fallbacks)
    - Context overflow protection via truncation
    - Langfuse observability (tracer + _obs_trace)
    - Configurable max retries via MATGEN_LLM_MAX_RETRIES env var
    """

    def __init__(self, config: UraniaRuntimeConfig | None = None):
        self.config = config or UraniaRuntimeConfig.from_env()
        self._tool_executor = None
        self._max_retries = int(os.getenv('MATGEN_LLM_MAX_RETRIES', str(_DEFAULT_MAX_RETRIES)))
        self.tracer = None
        self._obs_trace = None

    @staticmethod
    def _process_delta(
        delta,
        *,
        in_reasoning: bool,
        accumulated_text: str,
        accumulated_reasoning: str,
        tool_calls_buffer: dict,
        msg_id: str,
    ):
        """Process a stream delta chunk into events and return updated state.

        Returns (events_list, in_reasoning, accumulated_text, accumulated_reasoning).
        events_list contains ReasoningDeltaEvent, ReasoningDoneEvent, TextDeltaEvent.
        """
        events: list[PlannerEvent] = []

        # ─── Reasoning/thinking content ───
        if delta.reasoning_content:
            if not in_reasoning:
                in_reasoning = True
            events.append(ReasoningDeltaEvent(text=delta.reasoning_content, message_id=msg_id))
            accumulated_reasoning += delta.reasoning_content

        # ─── Text content ───
        if delta.content:
            if in_reasoning:
                in_reasoning = False
                events.append(ReasoningDoneEvent(message_id=msg_id))
            accumulated_text += delta.content
            events.append(TextDeltaEvent(text=delta.content, message_id=msg_id))

        # ─── Tool calls ───
        if delta.tool_calls:
            for tc_delta in delta.tool_calls:
                idx = tc_delta.index
                if idx not in tool_calls_buffer:
                    tool_calls_buffer[idx] = {'id': tc_delta.id or '', 'function': {'name': '', 'arguments': ''}}
                if tc_delta.id:
                    tool_calls_buffer[idx]['id'] = tc_delta.id
                if tc_delta.function:
                    if tc_delta.function.name:
                        tool_calls_buffer[idx]['function']['name'] = tc_delta.function.name
                    if tc_delta.function.arguments:
                        tool_calls_buffer[idx]['function']['arguments'] += tc_delta.function.arguments

        return events, in_reasoning, accumulated_text, accumulated_reasoning

    def set_tool_executor(self, executor):
        """Attach host-side tool executor supplied by AgentHarness."""
        self._tool_executor = executor
        self.router = ModelRouter.get_default()

    def _resolve_model_chain(self, context: dict) -> list[dict]:
        """Resolve primary model + fallbacks into a chain of (name, cfg) tuples."""
        model_name = context.get('model') or self.config.default_model or ''
        fallbacks_raw = context.get('modelFallbacks') or os.getenv('MATGEN_LLM_FALLBACK_MODELS', '')
        fallbacks = [m.strip() for m in fallbacks_raw.split(',') if m.strip()] if isinstance(fallbacks_raw, str) else (fallbacks_raw or [])

        if not model_name:
            model_name = self.router.default_model if hasattr(self.router, 'default_model') and self.router.default_model else ''

        # Build the chain: primary + fallbacks
        chain = _resolve_model_chain(self.router, model_name, fallbacks)
        if not chain:
            # No primary resolved — try all available models
            for name in self.router.available_names:
                try:
                    cfg = self.router.resolve_by_name(name)
                    chain.append({'name': name, 'cfg': cfg, 'base_url': cfg.base_url, 'api_key': cfg.api_key})
                except ModelRouterError:
                    continue
        return chain

    async def _stream_llm_with_retry(
        self,
        client: AsyncOpenAI,
        model: str,
        messages: list,
        tools_list: list | None,
        temperature: float,
        max_tokens: int,
    ) -> tuple[Any, int]:
        """Stream chat completions with exponential backoff retry.

        Returns (stream, attempt_count) on success.
        On unrecoverable failure, raises the last exception.
        """
        last_exc = None
        for attempt in range(1, self._max_retries + 1):
            try:
                stream = await client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                    tools=tools_list if tools_list else None,
                    stream_options={'include_usage': True},
                )
                return stream, attempt
            except Exception as exc:
                last_exc = exc
                if not _should_retry(exc):
                    logger.warning('LLM API non-retryable error: %s', exc)
                    raise
                if attempt < self._max_retries:
                    delay = _retry_delay(attempt)
                    logger.warning(
                        'LLM API error (attempt %d/%d): %s — retrying in %.1fs',
                        attempt, self._max_retries, exc, delay,
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        'LLM API error exhausted %d retries: %s',
                        self._max_retries, exc,
                    )
        raise last_exc  # type: ignore[misc]

    async def _run_model_chain(
        self,
        model_chain: list[dict],
        messages: list,
        tools_list: list | None,
        temperature: float,
        max_tokens: int,
    ) -> tuple[Any, int, str, list[dict]]:
        """Try each model in the chain until one succeeds.

        Returns (stream, attempt_count, model_name, fallback_info).
        """
        last_error = None
        fallback_info: list[dict] = []
        for entry in model_chain:
            name = entry['name']
            client = AsyncOpenAI(base_url=entry['base_url'], api_key=entry['api_key'])
            try:
                stream, attempt = await self._stream_llm_with_retry(
                    client=client,
                    model=entry['cfg'].model,
                    messages=messages,
                    tools_list=tools_list,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                return stream, attempt, name, fallback_info
            except Exception as exc:
                last_error = exc
                fallback_info.append({'model': name, 'error': str(exc)[:300]})
                logger.warning('Model %s failed, trying fallback: %s', name, exc)
                continue
        raise last_error  # type: ignore[misc]

    async def plan(
        self,
        session_id: str,
        user_message: str,
        context: dict,
    ) -> AsyncGenerator[PlannerEvent, None]:
        if not _HAS_OPENAI or AsyncOpenAI is None:
            yield ErrorEvent(
                'openai Python SDK not installed. Run: pip install openai',
                code='LLM_NO_SDK',
            )
            yield SessionDoneEvent(session_id, 'Urania session failed')
            return

        model_chain = self._resolve_model_chain(context)
        if not model_chain:
            yield ErrorEvent(
                'No LLM models configured. Add a model in Settings or set MATGEN_DEFAULT_MODEL.',
                code='LLM_NO_MODELS',
            )
            yield SessionDoneEvent(session_id, 'Urania session failed')
            return

        # Planning receives the backend-owned tool schemas. Terminal-only
        # summarization remains implemented by summarize_tool_results().
        tools_list = list(context.get('tools') or [])
        structure = context.get('structure') or {}
        locale = context.get('locale', 'en-US')
        # Sender options
        thinking_enabled = context.get('thinking', True)
        thinking_intensity = context.get('thinkingIntensity', 'medium')
        web_search_enabled = context.get('webSearch', False)

        system_parts = [context.get('systemPrompt') or PromptBuilder.build_system_prompt(context, mode='plan')]
        # Thinking instruction
        if thinking_enabled:
            intensity_note = {'low': 'Concise reasoning (1-2 sentences).', 'medium': 'Moderate reasoning (1-2 paragraphs).', 'high': 'Thorough step-by-step reasoning.'}.get(thinking_intensity, '')
            system_parts.append(f'Thinking/reasoning is enabled ({thinking_intensity} intensity). {intensity_note} Output your reasoning before the final answer.')
        # Web search instruction
        if web_search_enabled:
            system_parts.append('Web search is enabled. When you need up-to-date information, recent papers, or facts beyond your training data, call the web_search tool. Cite sources in your answer.')
        if structure and not context.get('systemPrompt'):
            system_parts.append('Current structure:')
            system_parts.append(json.dumps({
                'structureId': structure.get('structureId'),
                'name': structure.get('name'),
                'formula': (structure.get('metadata') or {}).get('formula'),
                'atoms': len(structure.get('atoms') or []),
            }, ensure_ascii=False))
        if tools_list:
            system_parts.append('Available backend tools:')
            system_parts.append(json.dumps(tools_list, ensure_ascii=False))

        system = '\n'.join(system_parts)
        # Context overflow protection: truncate oversized system prompts
        system = _truncate_context(system, max_chars=int(os.getenv('MATGEN_LLM_MAX_CONTEXT_CHARS', '32000')))

        messages = [
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': user_message},
        ]

        msg_id = str(uuid.uuid4())
        accumulated_text = ''
        accumulated_reasoning = ''
        in_reasoning = False
        tool_calls_buffer: dict[int, dict] = {}

        try:
            # Find primary model from chain for temperature/max_tokens config
            primary_cfg = model_chain[0]['cfg'] if model_chain else None
            temperature = primary_cfg.temperature if primary_cfg else 0.3
            max_tokens = primary_cfg.max_tokens if primary_cfg else 8192

            # ── Observability: create LLM generation span ──
            _llm_span = None
            _llm_start = time.monotonic()
            _all_chunks: list = []
            _finish_reason: str = ''
            _attempt_count = 0
            _used_model_name = ''
            _fallback_info: list[dict] = []

            stream, _attempt_count, _used_model_name, _fallback_info = await self._run_model_chain(
                model_chain=model_chain,
                messages=messages,
                tools_list=tools_list if tools_list else None,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if self.tracer and self._obs_trace:
                try:
                    _extract, _serialize, _retry = _get_obs_helpers()
                    _llm_span = self.tracer.llm_span(
                        trace=self._obs_trace,
                        name='llm:plan',
                        model=primary_cfg.model if primary_cfg else model_chain[0].get('name', 'unknown'),
                        input_messages=_serialize(messages),
                        model_params={
                            'temperature': temperature,
                            'max_tokens': max_tokens,
                            'model_chain': [m['name'] for m in model_chain],
                            'models_tried': _fallback_info,
                        },
                    )
                except Exception as oexc:
                    logger.warning('LLM span creation failed: %s', oexc)

            async for chunk in stream:
                if _llm_span:
                    _all_chunks.append(chunk)
                choices = chunk.choices
                if not choices:
                    continue
                delta = choices[0].delta

                _events, in_reasoning, accumulated_text, accumulated_reasoning = self._process_delta(
                    delta,
                    in_reasoning=in_reasoning,
                    accumulated_text=accumulated_text,
                    accumulated_reasoning=accumulated_reasoning,
                    tool_calls_buffer=tool_calls_buffer,
                    msg_id=msg_id,
                )
                for _ev in _events:
                    yield _ev

                finish_reason = choices[0].finish_reason
                if finish_reason:
                    # Close any open reasoning block before proceeding
                    if in_reasoning:
                        in_reasoning = False
                        yield ReasoningDoneEvent(message_id=msg_id)

                    # Only emit TextDoneEvent for 'stop' — for 'tool_calls' we defer
                    # until tool execution + summarization complete, to avoid the
                    # frontend showing "completed" before tools actually run.
                    if finish_reason != 'tool_calls' and accumulated_text:
                        yield TextDoneEvent(msg_id)
                        accumulated_text = ''

                    emitted_tool_call_count = len(tool_calls_buffer)
                    for tc in tool_calls_buffer.values():
                        call_id = tc['id'] or str(uuid.uuid4())
                        name = tc['function']['name']
                        if not name:
                            continue
                        try:
                            args = json.loads(tc['function']['arguments']) if tc['function']['arguments'] else {}
                        except json.JSONDecodeError:
                            args = {}
                        yield ToolCallEvent(call_id=call_id, tool_name=name, params=args)
                    tool_calls_buffer.clear()

                    if finish_reason == 'stop':
                        # ── Observability: end LLM span ──
                        if _llm_span:
                            _end_llm_span(_llm_span, _all_chunks, accumulated_text, accumulated_reasoning,
                                          _llm_start, 'stop', len(tool_calls_buffer),
                                          _attempt_count, None, model_chain, _fallback_info)
                        yield SessionDoneEvent(session_id, 'LLM planner session completed')
                        return
                    elif finish_reason == 'tool_calls':
                        _finish_reason = 'tool_calls'
                        if _llm_span:
                            _end_llm_span(_llm_span, _all_chunks, accumulated_text, accumulated_reasoning,
                                          _llm_start, 'tool_calls', emitted_tool_call_count,
                                          _attempt_count, None, model_chain, _fallback_info)
                        return
                    else:
                        # ── Observability: end LLM span ──
                        if _llm_span:
                            _end_llm_span(_llm_span, _all_chunks, accumulated_text, accumulated_reasoning,
                                          _llm_start, finish_reason or 'unknown', len(tool_calls_buffer),
                                          _attempt_count, None, model_chain, _fallback_info)
                        yield SessionDoneEvent(session_id, f'LLM planner finished (reason: {finish_reason})')
                        return

        except Exception as exc:
            logger.error('LLM planner streaming failed after %d model(s): %s', len(model_chain), exc, exc_info=True)
            # ── Observability: end LLM span with error ──
            if _llm_span:
                _end_llm_span(_llm_span, _all_chunks, accumulated_text, accumulated_reasoning,
                              _llm_start, 'error', len(tool_calls_buffer),
                              _attempt_count, str(exc), model_chain, _fallback_info)
            if _should_retry(exc):
                yield ErrorEvent(
                    f'LLM API error (all {len(model_chain)} model(s) exhausted): {exc}',
                    code='LLM_CHAIN_EXHAUSTED',
                )
            else:
                yield ErrorEvent(str(exc), code='LLM_STREAM_FAILED')
            yield SessionDoneEvent(session_id, 'LLM planner session failed')

    async def summarize_tool_results(
        self,
        session_id: str,
        user_message: str,
        context: dict,
        tool_results: list[dict],
    ) -> AsyncGenerator[PlannerEvent, None]:
        """Generate a final assistant answer after backend tool execution."""
        model_chain = self._resolve_model_chain(context)
        if not model_chain:
            yield SessionDoneEvent(session_id, 'LLM planner session completed')
            return

        if not _HAS_OPENAI or AsyncOpenAI is None:
            yield SessionDoneEvent(session_id, 'LLM planner session completed')
            return

        locale = context.get('locale', 'en-US')
        thinking_enabled = context.get('thinking', True)
        thinking_intensity = context.get('thinkingIntensity', 'medium')
        web_search_enabled = context.get('webSearch', False)
        msg_id = str(uuid.uuid4())
        accumulated_text = ''
        accumulated_reasoning = ''
        in_reasoning = False
        tool_calls_buffer: dict[int, dict] = {}

        # Build system prompt with thinking/webSearch options
        sys_parts = [context.get('systemPrompt') or PromptBuilder.build_system_prompt(context, mode='summarize')]
        if thinking_enabled:
            intensity_note = {'low': 'Concise reasoning.', 'medium': 'Moderate reasoning.', 'high': 'Thorough step-by-step reasoning.'}.get(thinking_intensity, '')
            sys_parts.append(f'Thinking is enabled ({thinking_intensity} intensity). {intensity_note}')
        if web_search_enabled:
            sys_parts.append('Web search was available during planning, but this summarization pass must not call tools. Summarize only the provided backend results.')
        sys_parts.append('Terminal summarization pass: do not request tool calls. Produce the final answer from Backend tool results JSON only.')

        system_content = ' '.join(sys_parts)
        # Context overflow protection
        system_content = _truncate_context(system_content, max_chars=int(os.getenv('MATGEN_LLM_MAX_CONTEXT_CHARS', '32000')))

        messages = [
            {'role': 'system', 'content': system_content},
            {'role': 'user', 'content': user_message},
            {
                'role': 'user',
                'content': 'Backend tool results JSON:\n' + json.dumps(tool_results, ensure_ascii=False),
            },
        ]

        try:
            primary_cfg = model_chain[0]['cfg'] if model_chain else None
            temperature = primary_cfg.temperature if primary_cfg else 0.3
            max_tokens = min(primary_cfg.max_tokens if primary_cfg else 8192, 4096)

            # ── Observability: create LLM generation span ──
            _llm_span = None
            _llm_start = time.monotonic()
            _all_chunks: list = []
            _attempt_count = 0
            _used_model_name = ''
            _fallback_info: list[dict] = []

            stream, _attempt_count, _used_model_name, _fallback_info = await self._run_model_chain(
                model_chain=model_chain,
                messages=messages,
                tools_list=None,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if self.tracer and self._obs_trace:
                try:
                    _extract, _serialize, _retry = _get_obs_helpers()
                    _llm_span = self.tracer.llm_span(
                        trace=self._obs_trace,
                        name='llm:summarize',
                        model=primary_cfg.model if primary_cfg else model_chain[0].get('name', 'unknown'),
                        input_messages=_serialize(messages),
                        model_params={
                            'temperature': temperature,
                            'max_tokens': max_tokens,
                            'model_chain': [m['name'] for m in model_chain],
                        },
                    )
                except Exception as oexc:
                    logger.warning('LLM span creation (summarize) failed: %s', oexc)

            async for chunk in stream:
                if _llm_span:
                    _all_chunks.append(chunk)
                choices = chunk.choices
                if not choices:
                    continue
                delta = choices[0].delta

                _events, in_reasoning, accumulated_text, accumulated_reasoning = self._process_delta(
                    delta,
                    in_reasoning=in_reasoning,
                    accumulated_text=accumulated_text,
                    accumulated_reasoning=accumulated_reasoning,
                    tool_calls_buffer=tool_calls_buffer,
                    msg_id=msg_id,
                )
                for _ev in _events:
                    yield _ev

                if choices[0].finish_reason:
                    if in_reasoning:
                        in_reasoning = False
                        yield ReasoningDoneEvent(message_id=msg_id)
                    if choices[0].finish_reason == 'tool_calls' and tool_calls_buffer:
                        logger.warning(
                            'Ignoring %d tool call(s) requested during terminal summarization for session %s',
                            len(tool_calls_buffer),
                            session_id,
                        )
                        tool_calls_buffer.clear()
                    break
            if not accumulated_text and tool_results:
                fallback_text = _fallback_tool_summary(tool_results, locale)
                yield TextDeltaEvent(fallback_text, msg_id)
                accumulated_text = fallback_text
            if accumulated_text:
                yield TextDoneEvent(msg_id)
            # ── Observability: end LLM span ──
            if _llm_span:
                _end_llm_span(_llm_span, _all_chunks, accumulated_text, accumulated_reasoning,
                              _llm_start, 'stop', len(tool_calls_buffer),
                              _attempt_count, None, model_chain, _fallback_info)
            yield SessionDoneEvent(session_id, 'LLM planner session completed')
        except Exception as exc:
            logger.error('LLM planner result summary failed after %d model(s): %s', len(model_chain), exc, exc_info=True)
            # ── Observability: end LLM span with error ──
            if _llm_span:
                _end_llm_span(_llm_span, _all_chunks, accumulated_text, accumulated_reasoning,
                              _llm_start, 'error', len(tool_calls_buffer),
                              _attempt_count, str(exc), model_chain, _fallback_info)
            if _should_retry(exc):
                yield ErrorEvent(
                    f'LLM API error in summarization (all {len(model_chain)} model(s) exhausted): {exc}',
                    code='LLM_SUMMARY_CHAIN_EXHAUSTED',
                )
            else:
                yield ErrorEvent(str(exc), code='LLM_SUMMARY_FAILED')
            yield SessionDoneEvent(session_id, 'LLM planner session completed with tool results')
class UraniaRpcPlanner(UraniaPlanner):
    """Planner adapter for Urania RPC mode."""

    def __init__(self, config: UraniaRuntimeConfig | None = None):
        self.config = config or UraniaRuntimeConfig.from_env()
        self._tool_executor = None

    def set_tool_executor(self, executor):
        """Attach host-side tool executor supplied by AgentHarness."""
        self._tool_executor = executor

    async def plan(
        self,
        session_id: str,
        user_message: str,
        context: dict,
    ) -> AsyncGenerator[PlannerEvent, None]:
        args = self._build_command(context)
        if not self._command_available(args[0]):
            yield ErrorEvent(
                f'Urania runtime command not found: {args[0]}. Set MATGEN_URANIA_COMMAND or LEGACY_MATGEN_URANIA_RPC_COMMAND.',
                code='PI_COMMAND_NOT_FOUND',
            )
            yield SessionDoneEvent(session_id, 'Urania runtime unavailable')
            return

        msg_id = str(uuid.uuid4())
        yielded_text = False
        proc = None

            # Determine working directory for Urania and tool execution.
        # Prefer context['workDir'], then MATGEN_DATA_DIR/projects/<projectId>
        raw_work_dir = context.get('workDir') or os.getenv(
            'MATGEN_DATA_DIR',
            str(Path.home() / '.matgen' / 'data'),
        )
        project_id = context.get('projectId', 'default')
        work_dir = Path(raw_work_dir) / 'projects' / project_id
        work_dir.mkdir(parents=True, exist_ok=True)
        work_dir_str = str(work_dir)

        try:
            proc = await asyncio.create_subprocess_exec(
                *args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=self._build_env(context, session_id),
                cwd=work_dir_str,
            )
            assert proc.stdin is not None
            assert proc.stdout is not None
            assert proc.stderr is not None

            # Start stderr reader task (use read() chunks to avoid 64KB readline limit)
            async def read_stderr():
                buf = b''
                while True:
                    chunk = await proc.stderr.read(4096)
                    if not chunk:
                        break
                    buf += chunk
                    while b'\n' in buf:
                        line, buf = buf.split(b'\n', 1)
                        logger.warning('[urania stderr] %s', line.decode('utf-8', errors='replace').strip())
                if buf:
                    logger.warning('[urania stderr] %s', buf.decode('utf-8', errors='replace').strip())
            stderr_task = asyncio.create_task(read_stderr())

            proc.stdin.write(
                (json.dumps({
                    'type': 'prompt',
                    'message': self._build_prompt(user_message, context),
                }, ensure_ascii=False) + '\n').encode('utf-8')
            )
            await proc.stdin.drain()
            # DON'T close stdin here — the planner needs it open to finish processing.
            # We close it after receiving SessionDoneEvent (see below).

            # Use a line buffer instead of readline() to avoid the 64KB
            # default limit in asyncio.StreamReader which raises:
            #   "Separator is found, but chunk is longer than limit"
            _line_buf = b''
            _LINE_MAX = 2 * 1024 * 1024  # 2 MB per line hard cap
            while True:
                try:
                    chunk = await asyncio.wait_for(proc.stdout.read(4096), timeout=self.config.timeout_seconds)
                except asyncio.TimeoutError:
                    yield ErrorEvent(f'Urania runtime timed out after {self.config.timeout_seconds:.0f}s.', code='PI_TIMEOUT')
                    break
                if not chunk:
                    # Process remainder in buffer
                    if _line_buf:
                        try:
                            raw = json.loads(_line_buf.decode('utf-8'))
                        except (json.JSONDecodeError, Exception):
                            pass
                    break
                _line_buf += chunk
                if len(_line_buf) > _LINE_MAX:
                    # Dump oversized buffer to log and reset to avoid memory blow-up
                    logger.warning('[UraniaRpcPlanner] Dropping oversized line (%d bytes)', len(_line_buf))
                    _line_buf = b''
                    continue
                while b'\n' in _line_buf:
                    raw_line, _line_buf = _line_buf.split(b'\n', 1)
                    if not raw_line:
                        continue
                    try:
                        raw = json.loads(raw_line.decode('utf-8'))
                    except json.JSONDecodeError:
                        text = raw_line.decode('utf-8', errors='replace').strip()
                        if text:
                            yield ErrorEvent(text, code='PI_STDOUT')
                        continue

                    # ── Process each parsed line immediately (was bug: raw used outside loop) ──
                    try:
                        translated = self._translate_raw(raw, session_id, msg_id)
                    except Exception as translate_exc:
                        logger.error('[UraniaRpcPlanner] _translate_raw failed: %s', translate_exc, exc_info=True)
                        yield ErrorEvent(f'Event translation failed: {translate_exc}', code='PI_TRANSLATE')
                        continue
                    events = translated if isinstance(translated, list) else ([translated] if translated else [])

                    # ── Tool execution: planner sent toolCall → execute locally, send result back ───
                    if proc and proc.stdin and not proc.stdin.is_closing():
                        for ev in list(events):
                            if isinstance(ev, ToolCallEvent):
                                logger.info('[UraniaRpcPlanner] Executing tool: %s(%s)', ev.tool_name, ev.params)
                                result = await self._execute_tool(ev.tool_name, ev.params, work_dir, session_id, context, ev.call_id)
                                tool_result_cmd = {
                                    'type': 'toolResult',
                                    'callId': ev.call_id,
                                    'result': result,
                                }
                                try:
                                    proc.stdin.write((json.dumps(tool_result_cmd, ensure_ascii=False) + '\n').encode('utf-8'))
                                    await proc.stdin.drain()
                                    logger.info('[UraniaRpcPlanner] Sent toolResult %s: success=%s', ev.call_id, result.get('success'))
                                except Exception as write_exc:
                                    logger.error('[UraniaRpcPlanner] Failed to send toolResult: %s', write_exc)
                                setattr(ev, 'already_executed', True)
                                backend_event = result.get('backendEvent') if isinstance(result, dict) else None
                                if isinstance(backend_event, dict):
                                    extra = self._planner_event_from_backend_event(backend_event)
                                    if extra:
                                        events.append(extra)

                    for event in events:
                        if isinstance(event, TextDeltaEvent):
                            yielded_text = True
                        elif isinstance(event, TextDoneEvent):
                            yielded_text = False
                        if isinstance(event, SessionDoneEvent) and yielded_text:
                            yield TextDoneEvent(msg_id)
                            yielded_text = False
                        yield event
                        if isinstance(event, SessionDoneEvent):
                            if proc and proc.stdin and not proc.stdin.is_closing():
                                proc.stdin.close()
                            break

            return_code = await proc.wait()
            if yielded_text:
                yield TextDoneEvent(msg_id)
            if return_code == 0:
                yield SessionDoneEvent(session_id, 'Urania session completed')
            else:
                stderr = await proc.stderr.read() if proc.stderr else b''
                detail = stderr.decode('utf-8', errors='replace').strip() or f'Urania exited with code {return_code}'
                yield ErrorEvent(detail, code='PI_EXITED')
                yield SessionDoneEvent(session_id, 'Urania session failed')
        except FileNotFoundError:
            yield ErrorEvent(
                f'Urania runtime command not found: {args[0]}. Set MATGEN_URANIA_COMMAND or LEGACY_MATGEN_URANIA_RPC_COMMAND.',
                code='PI_COMMAND_NOT_FOUND',
            )
            yield SessionDoneEvent(session_id, 'Urania runtime unavailable')
        except Exception as exc:
            yield ErrorEvent(f'Urania runtime failed: {exc}', code='PI_RUNTIME_FAILED')
            yield SessionDoneEvent(session_id, 'Urania session failed')
        finally:
            if proc and proc.returncode is None:
                proc.kill()

    def _build_command(self, context: dict) -> list[str]:
        command = shlex.split(self.config.command)
        provider, model = self._resolve_urania_model(context)
        
        # Build Urania runtime command args. The CLI/env names still use urania for
        # compatibility with the bundled upstream runtime.
        pi_args = [
            *command,
            '--mode', 'rpc',
            '--no-session',
            '--provider', str(provider),
            '--model', str(model),
        ]
        extension = _discover_extension_path()
        if extension and Path(extension).exists():
            pi_args.extend(['--extension', extension])
        
        # Note: Resource limits via ulimit are disabled on macOS
        # On Linux, you can enable the bash wrapper below
        # wrapper = [
        #     'bash', '-c',
        #     f'ulimit -v {self.config.max_memory_mb * 1024} 2>/dev/null; '
        #     f'ulimit -t {self.config.max_cpu_seconds} 2>/dev/null; '
        #     f'exec {" ".join(shlex.quote(a) for a in pi_args)}'
        # ]
        # return wrapper
        
        return pi_args

    def _build_env(self, context: dict, session_id: str) -> dict:
        env = dict(os.environ)
        models_path = Path(self.config.models_path).expanduser()
        if models_path.name == 'models.json':
            env.setdefault('PI_CODING_AGENT_DIR', str(models_path.parent))
        backend_url = os.getenv('MATGEN_BACKEND_URL') or os.getenv('TCLAW_BACKEND_URL') or 'http://127.0.0.1:8000'
        env.setdefault('MATGEN_BACKEND_URL', backend_url)
        env.setdefault('TCLAW_BACKEND_URL', backend_url)
        env['MATGEN_SESSION_ID'] = session_id
        env['TCLAW_SESSION_ID'] = session_id
        env['MATGEN_PROJECT_ID'] = str(context.get('projectId') or context.get('project_id') or 'default')
        env['TCLAW_PROJECT_ID'] = env['MATGEN_PROJECT_ID']
        if context.get('structureId') or context.get('structure_id'):
            env['MATGEN_STRUCTURE_ID'] = str(context.get('structureId') or context.get('structure_id'))
            env['TCLAW_STRUCTURE_ID'] = env['MATGEN_STRUCTURE_ID']
        env['MATGEN_LOCALE'] = str(context.get('locale') or 'en-US')
        env['TCLAW_LOCALE'] = env['MATGEN_LOCALE']
        return env

    def _resolve_urania_model(self, context: dict) -> tuple[str, str]:
        provider = context.get('provider') or context.get('providerId') or ''
        model = context.get('model') or context.get('modelId') or ''

        if model:
            try:
                from .providers import urania_provider_id_for

                cfg = ModelRouter.get_default().resolve_by_name(str(model))
                return urania_provider_id_for(cfg), cfg.model
            except Exception:
                pass

        if provider and model:
            return str(provider), str(model)
        if model and '/' in str(model):
            resolved_provider, resolved_model = str(model).split('/', 1)
            return resolved_provider, resolved_model
        return str(provider or self.config.default_provider or 'urania-default'), str(model or self.config.default_model or 'default')

    def _build_prompt(self, user_message: str, context: dict) -> str:
        return PromptBuilder.build_urania_rpc_prompt(user_message, context)

    def _translate_raw(self, raw: dict, session_id: str, msg_id: str) -> PlannerEvent | list[PlannerEvent] | None:
        if raw.get('type') == 'agent_end':
            return SessionDoneEvent(session_id, 'Urania session completed')
        if raw.get('type') == 'agent_error':
            return ErrorEvent(raw.get('message') or raw.get('error') or 'Urania agent error')
        if raw.get('type') == 'response' and raw.get('success') is False:
            return ErrorEvent(raw.get('error') or raw.get('message') or 'Urania RPC command failed', code='PI_RPC_ERROR')

        payload = raw.get('assistantMessageEvent') or raw.get('messageEvent') or raw.get('event') or raw
        payload_type = payload.get('type')
        if payload_type == 'tool_execution_start':
            return ToolCallStartedEvent(
                call_id=str(payload.get('toolCallId') or payload.get('tool_call_id') or uuid.uuid4()),
                tool_name=str(payload.get('toolName') or payload.get('tool_name') or 'unknown'),
                params=payload.get('args') if isinstance(payload.get('args'), dict) else {},
            )
        if payload_type == 'tool_execution_end':
            return self._translate_tool_execution_end(payload)
        if payload_type == 'text_delta':
            text = payload.get('text') or payload.get('delta') or ''
            # Use messageId from urania event (urania may start a new message after tool execution)
            event_msg_id = payload.get('messageId') or payload.get('message_id') or msg_id
            return TextDeltaEvent(text=text, message_id=event_msg_id) if text else None
        if payload_type == 'message_end':
            message = payload.get('message') or {}
            if message.get('role') == 'assistant':
                event_msg_id = payload.get('messageId') or payload.get('message_id') or msg_id
                return TextDoneEvent(event_msg_id)
        if payload_type in {'error', 'tool_error'}:
            return ErrorEvent(payload.get('message') or payload.get('error') or 'Urania message error')
        if payload_type in {'tool_call', 'tool_request', 'tool_use', 'function_call', 'requested_tool_call'}:
            call = (
                payload.get('toolCall')
                or payload.get('tool_call')
                or payload.get('toolUse')
                or payload.get('tool_use')
                or payload.get('functionCall')
                or payload.get('requestedToolCall')
                or payload.get('requested_tool_call')
                or payload
            )
            function = call.get('function') if isinstance(call.get('function'), dict) else {}
            name = (
                call.get('name')
                or call.get('toolName')
                or call.get('tool_name')
                or call.get('tool')
                or function.get('name')
            )
            if not name:
                return None
            args = (
                call.get('arguments')
                or call.get('args')
                or call.get('input')
                or call.get('parameters')
                or function.get('arguments')
                or {}
            )
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            return ToolCallEvent(
                call_id=(
                    call.get('id')
                    or call.get('toolCallId')
                    or call.get('tool_call_id')
                    or call.get('callId')
                    or call.get('call_id')
                    or str(uuid.uuid4())
                ),
                tool_name=name,
                params=args if isinstance(args, dict) else {},
            )
        return None

    def _translate_tool_execution_end(self, payload: dict) -> PlannerEvent | list[PlannerEvent] | None:
        call_id = str(payload.get('toolCallId') or payload.get('tool_call_id') or uuid.uuid4())
        tool_name = str(payload.get('toolName') or payload.get('tool_name') or 'unknown')
        is_error = bool(payload.get('isError') or payload.get('is_error'))
        result = payload.get('result')
        details = result.get('details') if isinstance(result, dict) else None
        backend_event = None
        if isinstance(details, dict):
            backend_event = details.get('backendEvent') or details.get('backend_event')

        if isinstance(backend_event, dict) and backend_event.get('type') == 'confirmation_required':
            return ConfirmationRequiredEvent(
                call_id=str(backend_event.get('call_id') or call_id),
                tool_name=str(backend_event.get('tool_name') or tool_name),
                description=str(backend_event.get('description') or 'Confirmation required'),
                risk_level=str(backend_event.get('risk_level') or 'medium'),
                params=backend_event.get('params') if isinstance(backend_event.get('params'), dict) else {},
                timeout_sec=int(backend_event.get('timeout_sec') or 300),
            )

        if isinstance(backend_event, dict) and backend_event.get('type') == 'tool_result':
            return ToolResultEvent(
                call_id=str(backend_event.get('call_id') or call_id),
                tool_name=str(backend_event.get('tool_name') or tool_name),
                status=str(backend_event.get('status') or ('failed' if is_error else 'completed')),
                result=backend_event.get('result'),
                error=backend_event.get('error'),
                artifact=backend_event.get('artifact') if isinstance(backend_event.get('artifact'), dict) else None,
                duration_ms=int(backend_event.get('duration_ms') or 0),
            )

        content_text = ''
        if isinstance(result, dict):
            content = result.get('content')
            if isinstance(content, list):
                content_text = '\n'.join(str(item.get('text', '')) for item in content if isinstance(item, dict))
        return ToolResultEvent(
            call_id=call_id,
            tool_name=tool_name,
            status='failed' if is_error else 'completed',
            result=details or content_text or result,
            error=content_text if is_error else None,
        )

    def _planner_event_from_backend_event(self, backend_event: dict) -> PlannerEvent | None:
        event_type = backend_event.get('type')
        if event_type == 'confirmation_required':
            event = ConfirmationRequiredEvent(
                call_id=str(backend_event.get('call_id') or backend_event.get('callId') or uuid.uuid4()),
                tool_name=str(backend_event.get('tool_name') or backend_event.get('toolName') or 'unknown'),
                description=str(backend_event.get('description') or 'Confirmation required'),
                risk_level=str(backend_event.get('risk_level') or backend_event.get('riskLevel') or 'medium'),
                params=backend_event.get('params') if isinstance(backend_event.get('params'), dict) else {},
                timeout_sec=int(backend_event.get('timeout_sec') or backend_event.get('timeoutSec') or 300),
            )
            setattr(event, 'already_persisted', True)
            return event
        if event_type == 'tool_result':
            event = ToolResultEvent(
                call_id=str(backend_event.get('call_id') or backend_event.get('callId') or uuid.uuid4()),
                tool_name=str(backend_event.get('tool_name') or backend_event.get('toolName') or 'unknown'),
                status=str(backend_event.get('status') or 'completed'),
                result=backend_event.get('result'),
                error=backend_event.get('error'),
                artifact=backend_event.get('artifact') if isinstance(backend_event.get('artifact'), dict) else None,
                duration_ms=int(backend_event.get('duration_ms') or backend_event.get('durationMs') or 0),
            )
            setattr(event, 'already_persisted', True)
            return event
        return None

    async def _execute_tool(
        self,
        tool_name: str,
        params: dict,
        work_dir: Path,
        session_id: str | None = None,
        context: dict | None = None,
        call_id: str | None = None,
    ) -> dict:
        """
        Execute a tool locally and return the result dict.
        This is called when Urania sends a `tool_call`/`tool_use` event
        (host-execute mode).
        """
        name = tool_name.lower().replace('_', '').replace('-', '')
        try:
            if self._tool_executor is not None:
                result = await self._tool_executor(tool_name, params or {}, call_id or str(uuid.uuid4()))
                if isinstance(result, dict):
                    return result
                return {'success': True, 'status': 'completed', 'result': result}

            registry_result = await self._execute_registered_tool(tool_name, params or {})
            if registry_result is not None:
                return registry_result

            if name in {'createfolder', 'createdirectory', 'mkdir', 'create_folder', 'create_directory'}:
                raw_path = params.get('path') or params.get('dir') or params.get('directory') or '.'
                target = _ensure_inside_workspace(raw_path, work_dir)
                target.mkdir(parents=True, exist_ok=True)
                return {'success': True, 'path': str(target), 'message': f'Created {target}'}

            if name in {'writefile', 'write_file', 'write', 'savefile', 'save_file'}:
                raw_path = params.get('path') or params.get('file') or params.get('filename') or 'output.txt'
                content = params.get('content') or params.get('text') or ''
                target = _ensure_inside_workspace(raw_path, work_dir)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding='utf-8')
                return {'success': True, 'path': str(target), 'message': f'Wrote {len(content)} chars to {target}'}

            if name in {'readfile', 'read_file', 'read', 'loadfile', 'load_file'}:
                raw_path = params.get('path') or params.get('file') or params.get('filename') or ''
                target = _ensure_inside_workspace(raw_path or '.', work_dir)
                if target.exists() and target.is_file():
                    return {'success': True, 'content': target.read_text(encoding='utf-8', errors='replace')}
                return {'success': False, 'error': f'File not found: {raw_path}'}

            if name in {'listfiles', 'list_files', 'ls', 'list', 'glob'}:
                raw_path = params.get('path') or params.get('dir') or '.'
                pattern = params.get('pattern') or params.get('glob') or '*'
                target_dir = _ensure_inside_workspace(raw_path, work_dir)
                if target_dir.is_dir():
                    matches = [str(p.relative_to(work_dir)) for p in target_dir.glob(pattern) if p.is_file()]
                    return {'success': True, 'files': matches, 'count': len(matches)}
                return {'success': False, 'error': f'Directory not found: {raw_path}'}

            if name in {'executedcommand', 'execute_command', 'exec', 'runcommand', 'run_command', 'shell'}:
                cmd = params.get('command') or params.get('cmd') or ''
                if not cmd:
                    return {'success': False, 'error': 'No command provided'}
                # Safety: strictly whitelisted commands only (no arbitrary shell execution)
                allowed_commands = {
                    'cat', 'head', 'tail', 'ls', 'wc', 'grep', 'sort', 'echo',
                    'sbatch', 'squeue', 'scancel', 'sacct', 'sinfo',
                    'pwd', 'whoami', 'hostname', 'date', 'uptime',
                    'mkdir', 'cp', 'mv', 'diff', 'tar',
                }
                cmd_stripped = cmd.strip()
                cmd_name = cmd_stripped.split()[0] if cmd_stripped else ''
                if cmd_name not in allowed_commands:
                    return {'success': False, 'error': f'Command not in whitelist. Allowed: {", ".join(sorted(allowed_commands))}'}
                proc = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=str(work_dir),
                )
                out, err = await asyncio.wait_for(proc.communicate(), timeout=30)
                return {
                    'success': proc.returncode == 0,
                    'stdout': out.decode('utf-8', errors='replace'),
                    'stderr': err.decode('utf-8', errors='replace'),
                    'exitCode': proc.returncode,
                }

            return {'success': False, 'error': f'Unknown tool: {tool_name}'}
        except Exception as exc:
            logger.error('[UraniaRpcPlanner] _execute_tool failed: %s', exc, exc_info=True)
            return {'success': False, 'error': str(exc)}

    async def _execute_registered_tool(self, tool_name: str, params: dict) -> dict | None:
        """Best-effort dynamic fallback for host-execute calls.

        Normal sessions inject AgentHarness.execute_tool_collect so confirmation
        and DB persistence are preserved. This fallback keeps direct planner
        tests and partially initialized runtimes from falling back to the old
        hard-coded file-tool list.
        """
        try:
            from ..tools import ToolRegistry

            registry = ToolRegistry()
            registry.register_all()
            tool = registry.get(tool_name)
            if tool is None:
                return None
            risk = tool.risk_assessment(params or {})
            if risk.requires_confirmation:
                return {
                    'success': False,
                    'status': 'waiting_confirmation',
                    'confirmation_required': True,
                    'tool': tool_name,
                    'message': risk.description or 'User confirmation required',
                    'risk_level': risk.risk_level,
                }
            result = await tool.execute(params or {})
            return {
                'success': True,
                'status': 'completed',
                'result': result.data,
                'artifact': result.artifact,
            }
        except Exception as exc:
            logger.error('[UraniaRpcPlanner] registered-tool fallback failed: %s', exc, exc_info=True)
            return {'success': False, 'status': 'failed', 'error': str(exc)}

    @staticmethod
    def _command_available(command: str) -> bool:
        return bool(Path(command).exists() or shutil.which(command))


class MockUraniaPlanner(UraniaPlanner):
    """Deterministic planner for local development and tests."""

    async def plan(
        self,
        session_id: str,
        user_message: str,
        context: dict,
    ) -> AsyncGenerator[PlannerEvent, None]:
        locale = context.get('locale', 'en-US')
        zh = str(locale).startswith('zh')
        msg_id = str(uuid.uuid4())
        intro = (
            '我来分析当前结构，并准备吸附能计算或其他材料模拟流程。我的核心能力包括 VASP 结构优化、静态计算、DOS、吸附能计算，以及 RASPA3 吸附等温线。\n'
            if zh else
            'I will analyze the current structure and prepare adsorption-energy calculations or other materials simulations. My core expertise includes VASP relax/static/DOS/adsorption-energy workflows and RASPA3 adsorption isotherms.\n'
        )
        yield TextDeltaEvent(intro, msg_id)
        yield TextDoneEvent(msg_id)

        steps = [
            ('read-structure', 'Read Structure', ToolCallEvent(str(uuid.uuid4()), 'read_cif', {'action': 'read structure'})),
            ('scene-state', 'Scene State', ToolCallEvent(str(uuid.uuid4()), 'get_scene_state', {'include_atoms': False})),
            ('raspa3-inputs', 'RASPA3 Isotherm Inputs', ToolCallEvent(str(uuid.uuid4()), 'build_raspa3_isotherm_inputs', {
                'molecule': 'N2',
                'temperature': 77,
                'pressure_start_bar': 0,
                'pressure_end_bar': 1,
                'pressure_points': 11,
                'cycles': 10000,
                'initialization_cycles': 2000,
            })),
        ]
        for step_id, step_name, call in steps:
            yield WorkflowPatchEvent(session_id, step_id, step_name, 'running')
            await asyncio.sleep(0.05)
            yield call
            yield WorkflowPatchEvent(session_id, step_id, step_name, 'completed', progress=100)

        summary_id = str(uuid.uuid4())
        summary = (
            'RASPA3 输入预览已生成。右侧 Artifacts 中可以查看 isotherm manifest；真实运行仍需要确认和 RASPA3 binary。\n'
            if zh else
            'RASPA3 input preview is ready. The isotherm manifest is available in Artifacts; real execution still requires confirmation and a RASPA3 binary.\n'
        )
        yield TextDeltaEvent(summary, summary_id)
        yield TextDoneEvent(summary_id)
        yield SessionDoneEvent(session_id, 'Mock Urania RASPA3 input preview completed')


def _provider_id(provider_name: str, provider_config: dict) -> str:
    raw = provider_config.get('id') or provider_name or 'default'
    clean = ''.join(ch.lower() if ch.isalnum() or ch in '_.-' else '-' for ch in str(raw)).strip('-')
    if clean.startswith(('urania-', 'matgen-')):
        return clean
    return f'urania-{clean or "default"}'



def _check_urania_available(config: UraniaRuntimeConfig | None = None) -> bool:
    """Check whether any planner backend is available."""
    c = config or UraniaRuntimeConfig.from_env()
    if c.runtime == 'mock':
        return True
    if c.command:
        return bool(Path(c.command).exists() or shutil.which(c.command))
    try:
        router = ModelRouter.get_default()
        return len(router.available_names) > 0
    except Exception:
        return False


def urania_available() -> bool:
    """Convenience: check availability with current env config."""
    return _check_urania_available()
