"""Tests for the observability module and its integration points."""

import os
import time
import pytest

# ─── Helpers ─────────────────────────────────────────────────────

from app.observability.helpers import (
    extract_token_usage_from_stream,
    serialize_messages_for_langfuse,
    compute_retry_metadata,
)


class TestHelpers:
    def test_extract_token_usage_empty(self):
        assert extract_token_usage_from_stream([]) is None

    def test_extract_token_usage_none(self):
        assert extract_token_usage_from_stream(None) is None

    def test_serialize_short_message(self):
        msgs = serialize_messages_for_langfuse(
            [{'role': 'user', 'content': 'hello'}]
        )
        assert msgs[0]['content'] == 'hello'

    def test_serialize_truncates_long(self):
        msgs = serialize_messages_for_langfuse(
            [{'role': 'user', 'content': 'A' * 20000}],
            max_content_chars=100,
        )
        assert 'truncated' in msgs[0]['content']
        assert len(msgs[0]['content']) < 200

    def test_compute_retry_metadata(self):
        meta = compute_retry_metadata(
            3, 'rate limit',
            [{'name': 'gpt-4'}, {'name': 'gpt-3.5'}],
        )
        assert meta['retry_count'] == 2
        assert meta['primary_model'] == 'gpt-4'
        assert meta['fallback_count'] == 1
        assert 'rate limit' in meta['last_error']

    def test_compute_retry_metadata_no_chain(self):
        meta = compute_retry_metadata(1)
        assert meta['retry_count'] == 0
        assert meta['primary_model'] is None


# ─── Tracer Abstraction ──────────────────────────────────────────

from app.observability.tracer import (
    BaseTracer,
    NoopTracer,
    Trace,
    Span,
    create_tracer,
    is_langfuse_available,
)


class TestTracerAbstraction:
    def test_base_tracer_is_abc(self):
        import abc
        assert issubclass(BaseTracer, abc.ABC)

    def test_noop_tracer_get_trace(self):
        t = NoopTracer()
        trace = t.get_trace('test-sid')
        assert isinstance(trace, Trace)

    def test_noop_tracer_llm_span(self):
        t = NoopTracer()
        trace = t.get_trace('test-sid')
        span = t.llm_span(trace, name='test', model='gpt-4', input_messages=[])
        assert isinstance(span, Span)

    def test_noop_tracer_tool_span(self):
        t = NoopTracer()
        trace = t.get_trace('test-sid')
        span = t.tool_span(trace, name='read_cif', input={'path': '/tmp'})
        assert isinstance(span, Span)

    def test_noop_tracer_shutdown(self):
        import asyncio
        t = NoopTracer()
        asyncio.run(t.shutdown())  # should not raise

    def test_noop_tracer_flush(self):
        t = NoopTracer()
        t.flush()  # should not raise

    def test_trace_and_span_are_singletons(self):
        t = NoopTracer()
        assert t.get_trace('a') is t.get_trace('b')  # same Trace
        trace = t.get_trace('x')
        assert t.llm_span(trace, name='a', model='m', input_messages=[]) is \
               t.llm_span(trace, name='b', model='m', input_messages=[])  # same Span


class TestCreateTracer:
    def test_no_env_returns_noop(self, monkeypatch):
        monkeypatch.delenv('LANGFUSE_PUBLIC_KEY', raising=False)
        monkeypatch.delenv('LANGFUSE_SECRET_KEY', raising=False)
        monkeypatch.delenv('LANGFUSE_HOST', raising=False)
        tracer = create_tracer()
        assert isinstance(tracer, NoopTracer)

    def test_is_langfuse_available_no_env(self, monkeypatch):
        monkeypatch.delenv('LANGFUSE_PUBLIC_KEY', raising=False)
        monkeypatch.delenv('LANGFUSE_SECRET_KEY', raising=False)
        monkeypatch.delenv('LANGFUSE_HOST', raising=False)
        assert is_langfuse_available() is False

    def test_is_langfuse_available_partial(self, monkeypatch):
        monkeypatch.setenv('LANGFUSE_PUBLIC_KEY', 'pk-test')
        monkeypatch.delenv('LANGFUSE_SECRET_KEY', raising=False)
        monkeypatch.delenv('LANGFUSE_HOST', raising=False)
        assert is_langfuse_available() is False

    def test_is_langfuse_available_full(self, monkeypatch):
        monkeypatch.setenv('LANGFUSE_PUBLIC_KEY', 'pk-test')
        monkeypatch.setenv('LANGFUSE_SECRET_KEY', 'sk-test')
        monkeypatch.setenv('LANGFUSE_HOST', 'https://cloud.langfuse.com')
        assert is_langfuse_available() is True


# ─── LLMPlanner Observability Integration ───────────────────────

from app.services.urania_planner import (
    LLMPlanner,
    UraniaRuntimeConfig,
    _end_llm_span,
    _resolve_model_chain,
    _truncate_context,
)


class TestLLMPlannerObservability:
    def test_planner_has_tracer_attrs(self):
        config = UraniaRuntimeConfig(runtime='mock')
        planner = LLMPlanner(config)
        assert hasattr(planner, 'tracer')
        assert hasattr(planner, '_obs_trace')
        assert planner.tracer is None
        assert planner._obs_trace is None

    def test_planner_accepts_tracer_injection(self):
        config = UraniaRuntimeConfig(runtime='mock')
        planner = LLMPlanner(config)
        planner.tracer = NoopTracer()
        planner._obs_trace = planner.tracer.get_trace('test-sid')
        assert planner.tracer is not None
        assert planner._obs_trace is not None

    def test_include_usage_is_true(self):
        import inspect
        src = inspect.getsource(LLMPlanner._stream_llm_with_retry)
        assert "'include_usage': True" in src

    def test_stream_retry_returns_tuple(self):
        import inspect
        sig = inspect.signature(LLMPlanner._stream_llm_with_retry)
        ret = sig.return_annotation
        # Should be tuple[Any, int]
        assert 'tuple' in str(ret).lower()
        assert 'int' in str(ret)

    def test_run_model_chain_returns_extended(self):
        import inspect
        sig = inspect.signature(LLMPlanner._run_model_chain)
        ret = sig.return_annotation
        # Should be tuple[Any, int, str, list[dict]]
        assert 'tuple' in str(ret).lower()
        assert 'int' in str(ret)
        assert 'str' in str(ret)
        assert 'list' in str(ret)

    def test_plan_has_obs_instrumentation(self):
        import inspect
        src = inspect.getsource(LLMPlanner.plan)
        assert '_llm_span' in src
        assert '_all_chunks' in src
        assert '_end_llm_span' in src

    def test_end_llm_span_noop(self):
        """_end_llm_span should not crash when called with NoopTracer span."""
        span = NoopTracer()._span
        _end_llm_span(
            span, [], 'text', '', time.time(),
            'stop', 0, 1, None,
            [{'name': 'gpt-4'}], [],
        )

    def test_end_llm_span_with_error(self):
        span = NoopTracer()._span
        _end_llm_span(
            span, [], '', '', time.time(),
            'error', 0, 3, 'rate limit',
            [{'name': 'gpt-4'}, {'name': 'gpt-3.5'}],
            [{'model': 'deepseek', 'error': 'timeout'}],
        )

    def test_summarize_tool_results_has_obs(self):
        import inspect
        src = inspect.getsource(LLMPlanner.summarize_tool_results)
        assert '_llm_span' in src
        assert '_all_chunks' in src
        assert '_end_llm_span' in src


# ─── AgentHarness Observability Integration ──────────────────────

from app.services.agent_harness import AgentHarness, ToolPolicyPipeline
from app.tools import ToolRegistry


class TestAgentHarnessObservability:
    def test_harness_accepts_tracer(self):
        reg = ToolRegistry()
        harness = AgentHarness(reg, '/tmp', tracer=None)
        assert harness.tracer is None

        harness2 = AgentHarness(reg, '/tmp', tracer=NoopTracer())
        assert harness2.tracer is not None
        assert isinstance(harness2.tracer, NoopTracer)

    def test_harness_run_session_trace_injection(self):
        """Verify that run_session injects _obs_trace into the planner."""
        import inspect
        src = inspect.getsource(AgentHarness.run_session)
        assert '_obs_trace' in src
        assert 'tracer.get_trace' in src
        assert 'planner._obs_trace' in src

    def test_execute_tool_events_has_obs(self):
        import inspect
        src = inspect.getsource(AgentHarness.execute_tool_events)
        assert 'tracer.tool_span' in src
        assert '_obs_trace_ref' in src


class TestToolPolicyPipeline:
    def test_cache_hit(self):
        tp = ToolPolicyPipeline(ttl_seconds=60)
        tp.approve('read_cif', {'path': '/tmp/test.cif'}, 'session-1')
        assert tp.check('read_cif', {'path': '/tmp/test.cif'}, 'session-1')

    def test_cache_miss_different_session(self):
        tp = ToolPolicyPipeline(ttl_seconds=60)
        tp.approve('read_cif', {'path': '/tmp/test.cif'}, 'session-1')
        assert not tp.check('read_cif', {'path': '/tmp/test.cif'}, 'session-2')

    def test_cache_miss_different_tool(self):
        tp = ToolPolicyPipeline(ttl_seconds=60)
        tp.approve('read_cif', {'path': '/tmp/test.cif'}, 'session-1')
        assert not tp.check('write_file', {'path': '/tmp/test.cif'}, 'session-1')

    def test_clear_session(self):
        tp = ToolPolicyPipeline(ttl_seconds=60)
        tp.approve('tool_a', {}, 'session-1')
        tp.approve('tool_b', {}, 'session-2')
        tp.clear_session('session-1')
        assert not tp.check('tool_a', {}, 'session-1')
        assert tp.check('tool_b', {}, 'session-2')

    def test_eviction(self):
        tp = ToolPolicyPipeline(ttl_seconds=60, max_entries=2)
        tp.approve('tool_a', {}, 's1')
        tp.approve('tool_b', {}, 's1')
        tp.approve('tool_c', {}, 's1')  # should evict oldest
        assert not tp.check('tool_a', {}, 's1')  # evicted
        assert tp.check('tool_b', {}, 's1')
        assert tp.check('tool_c', {}, 's1')
