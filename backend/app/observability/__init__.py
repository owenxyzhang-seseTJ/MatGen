"""Observability module for Urania Agent.

Provides Langfuse LLM observability with graceful degradation via NoopTracer.
"""
from .tracer import BaseTracer, NoopTracer, create_tracer

__all__ = ['BaseTracer', 'NoopTracer', 'create_tracer']
