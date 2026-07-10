"""Shared application state container for routers.

Holds the tool registry, agent harness, tracer, data directory, DB path,
and the CPU-bound parse executor. Populated by main.py during lifespan
startup so routers can import a single typed accessor instead of reaching
back into the main module's globals.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from ..observability import BaseTracer
from ..tools import ToolRegistry


@dataclass
class AppState:
    tool_registry: ToolRegistry = field(default_factory=ToolRegistry)
    agent_harness: object | None = None
    agent_turns: object | None = None
    tracer: Optional[BaseTracer] = None
    data_dir: Path = field(default_factory=lambda: Path.home() / '.matgen' / 'data')
    db_path: Path = field(default_factory=lambda: Path.home() / '.matgen' / 'data' / 'urania.db')
    parse_executor: ThreadPoolExecutor = field(
        default_factory=lambda: ThreadPoolExecutor(max_workers=2)
    )


# Singleton — main.py mutates this during lifespan startup.
_state = AppState()


def get_state() -> AppState:
    return _state
