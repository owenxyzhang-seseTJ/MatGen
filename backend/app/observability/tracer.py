"""Tracer abstraction layer for LLM/tool observability.

BaseTracer(ABC) — abstract interface
NoopTracer     — no-op fallback when Langfuse is unavailable
create_tracer  — factory: LangfuseTracer if env vars present, else NoopTracer
"""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Optional

logger = logging.getLogger(__name__)


class Span:
    """Generic Span interface (duck-typed, no Langfuse dependency)."""

    def end(self, **kwargs: Any):
        pass

    def update(self, **kwargs: Any):
        pass

    def set_input(self, **kwargs: Any):
        pass

    def set_output(self, **kwargs: Any):
        pass


class Trace:
    """Generic Trace interface (duck-typed, no Langfuse dependency)."""

    def span(self, name: str, **kwargs: Any) -> Span:
        return Span()

    def generation(self, name: str, **kwargs: Any) -> Span:
        return Span()

    def end(self):
        pass


class BaseTracer(ABC):
    """Abstract base for all tracers."""

    @abstractmethod
    def get_trace(
        self,
        session_id: str,
        *,
        user_id: Optional[str] = None,
        session_name: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> Trace:
        """Get or create a session-level trace."""
        ...

    @abstractmethod
    def llm_span(
        self,
        trace: Trace,
        *,
        name: str,
        model: str,
        input_messages: list,
        model_params: Optional[dict] = None,
        usage: Optional[dict] = None,
        metadata: Optional[dict] = None,
    ) -> Span:
        """Create an LLM generation span."""
        ...

    @abstractmethod
    def tool_span(
        self,
        trace: Trace,
        *,
        name: str,
        input: dict,
        output: Optional[Any] = None,
        duration_ms: Optional[int] = None,
        status: str = 'success',
        metadata: Optional[dict] = None,
    ) -> Span:
        """Create a tool execution span."""
        ...

    @abstractmethod
    async def shutdown(self):
        """Flush pending events and clean up."""
        ...

    @abstractmethod
    def flush(self):
        """Synchronous flush (called from non-async paths)."""
        ...


class NoopTracer(BaseTracer):
    """No-op tracer — all operations are zero-cost."""

    _trace = Trace()
    _span = Span()

    def get_trace(
        self,
        session_id: str,
        *,
        user_id: Optional[str] = None,
        session_name: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> Trace:
        return self._trace

    def llm_span(
        self,
        trace: Trace,
        *,
        name: str,
        model: str,
        input_messages: list,
        model_params: Optional[dict] = None,
        usage: Optional[dict] = None,
        metadata: Optional[dict] = None,
    ) -> Span:
        return self._span

    def tool_span(
        self,
        trace: Trace,
        *,
        name: str,
        input: dict,
        output: Optional[Any] = None,
        duration_ms: Optional[int] = None,
        status: str = 'success',
        metadata: Optional[dict] = None,
    ) -> Span:
        return self._span

    async def shutdown(self):
        pass

    def flush(self):
        pass


def is_langfuse_available() -> bool:
    """Check if required Langfuse env vars are set."""
    return bool(
        os.getenv('LANGFUSE_PUBLIC_KEY')
        and os.getenv('LANGFUSE_SECRET_KEY')
        and os.getenv('LANGFUSE_HOST')
    )


def create_tracer() -> BaseTracer:
    """Factory: create the appropriate tracer based on environment."""
    if is_langfuse_available():
        try:
            from .langfuse_tracer import LangfuseTracer

            tracer = LangfuseTracer()
            logger.info(
                'Langfuse tracer initialized (host=%s)',
                os.environ['LANGFUSE_HOST'],
            )
            return tracer
        except Exception as exc:
            logger.warning(
                'Failed to initialize Langfuse tracer: %s. '
                'Falling back to NoopTracer.',
                exc,
            )
    else:
        logger.info(
            'Langfuse not configured (set LANGFUSE_PUBLIC_KEY, '
            'LANGFUSE_SECRET_KEY, LANGFUSE_HOST). Using NoopTracer.'
        )
    return NoopTracer()
