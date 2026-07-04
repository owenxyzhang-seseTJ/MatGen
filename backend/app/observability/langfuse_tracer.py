"""Langfuse tracer implementation (SDK v4.x API)."""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Optional

from langfuse import Langfuse as _Langfuse
from langfuse.types import TraceContext

from .tracer import BaseTracer, Span, Trace

logger = logging.getLogger(__name__)


def _make_langfuse_trace_id(session_id: str) -> str:
    """Convert any session ID to a valid 32-hex-char Langfuse trace ID.

    Langfuse v4.x enforces the format: exactly 32 lowercase hex characters.
    UUIDs with hyphens are rejected. We hash the session_id to produce
    a compliant ID.
    """
    import hashlib
    return hashlib.sha256(session_id.encode()).hexdigest()[:32]


class LangfuseTracer(BaseTracer):
    """Langfuse-backed tracer for LLM and tool observability (SDK v4.x).

    Each agent session maps to one Langfuse trace (via TraceContext).
    Every LLM API call becomes a generation observation; every tool
    execution becomes a tool observation.
    """

    def __init__(self):
        self._client = _Langfuse(
            public_key=os.environ['LANGFUSE_PUBLIC_KEY'],
            secret_key=os.environ['LANGFUSE_SECRET_KEY'],
            host=os.environ['LANGFUSE_HOST'],
            debug=os.environ.get('LANGFUSE_DEBUG', '').lower()
            in ('1', 'true', 'yes'),
        )
        self._trace_contexts: dict[str, TraceContext] = {}

    # ── Trace lifecycle ──────────────────────────────────────────

    def get_trace(
        self,
        session_id: str,
        *,
        user_id: Optional[str] = None,
        session_name: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> TraceContext:
        """Get or create a TraceContext for the given session.

        In Langfuse v4.x, traces are implicit — linked via TraceContext.
        We generate a valid 32-hex-char trace ID from the session UUID.
        """
        if session_id not in self._trace_contexts:
            # Langfuse v4.x requires 32 lowercase hex chars for trace ID
            trace_id = _make_langfuse_trace_id(session_id)
            tc = TraceContext(trace_id=trace_id)
            self._trace_contexts[session_id] = tc
            # Store session-level metadata
            if session_name or metadata or user_id:
                try:
                    self._client.create_event(
                        trace_context=tc,
                        name='session_start',
                        input={'session_name': session_name or 'urania-agent-session'},
                        metadata={
                            'user_id': user_id,
                            'actual_session_id': session_id,
                            **(metadata or {}),
                        },
                    )
                except Exception as exc:
                    logger.warning('Langfuse session event failed: %s', exc)
        return self._trace_contexts[session_id]

    # ── LLM spans ────────────────────────────────────────────────

    def llm_span(
        self,
        trace: TraceContext,
        *,
        name: str,
        model: str,
        input_messages: list,
        model_params: Optional[dict] = None,
        usage: Optional[dict] = None,
        metadata: Optional[dict] = None,
    ) -> Any:
        """Create an LLM generation observation."""
        try:
            return self._client.start_observation(
                trace_context=trace,
                name=name,
                as_type='generation',
                model=model,
                input=input_messages,
                model_parameters=model_params or {},
                usage_details={
                    'input': (usage or {}).get('input', 0),
                    'output': (usage or {}).get('output', 0),
                } if usage else None,
                metadata=metadata,
            )
        except Exception as exc:
            logger.warning('Langfuse LLM span creation failed: %s', exc)
            return _NoopObservation()

    # ── Tool spans ───────────────────────────────────────────────

    def tool_span(
        self,
        trace: TraceContext,
        *,
        name: str,
        input: dict,
        output: Optional[Any] = None,
        duration_ms: Optional[int] = None,
        status: str = 'success',
        metadata: Optional[dict] = None,
    ) -> Any:
        """Create a tool execution observation."""
        try:
            span = self._client.start_observation(
                trace_context=trace,
                name=f'tool:{name}',
                as_type='tool',
                input=input,
                metadata={'status': status, **(metadata or {})},
            )
            if output is not None:
                span.update(
                    output=output,
                    metadata={
                        'duration_ms': duration_ms,
                        'status': status,
                        **(metadata or {}),
                    },
                )
                span.end()
            return span
        except Exception as exc:
            logger.warning('Langfuse tool span creation failed: %s', exc)
            return _NoopObservation()

    # ── Shutdown / flush ─────────────────────────────────────────

    async def shutdown(self):
        try:
            self._client.shutdown()
        except Exception as exc:
            logger.warning('Langfuse shutdown error: %s', exc)

    def flush(self):
        try:
            self._client.flush()
        except Exception as exc:
            logger.warning('Langfuse flush error: %s', exc)


class _NoopObservation:
    """Fallback when Langfuse SDK call fails — never crashes the caller."""

    def update(self, **kwargs):
        pass

    def end(self, **kwargs):
        pass

    def create_event(self, **kwargs):
        pass
