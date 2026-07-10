"""Memory query and iterative refinement tools for the MatGen agent harness.

These tools give the agent Arbor-style memory awareness and the ability
to iterate on solutions through generate → evaluate → refine cycles.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from . import BaseTool, RiskInfo, ToolResult
from ..db import get_db
from ..services.agent_suggestions import consolidate_memories


class SearchMemoriesTool(BaseTool):
    name = 'search_memories'
    description = 'Search project memories by text content and metadata. Returns matching memories with confidence scores and retention metrics.'
    schema_ = {
        'type': 'object',
        'properties': {
            'query': {'type': 'string', 'description': 'Search query text'},
            'project_id': {'type': 'string'},
            'memory_type': {'type': 'string', 'description': 'Optional filter by memory type (e.g., research_best_practice, research_insight_negative, note)'},
            'tier': {'type': 'string', 'enum': ['explicit', 'procedural', 'episodic', 'semantic', 'working']},
            'min_confidence': {'type': 'number', 'description': 'Minimum confidence threshold (0-1)', 'default': 0.0},
            'source': {'type': 'string', 'description': 'Filter by source (research_node, plan_mode, tool_execution, manual)'},
            'include_historical': {'type': 'boolean', 'description': 'Include archived or superseded memories', 'default': False},
            'limit': {'type': 'integer', 'default': 10},
        },
        'required': ['query'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Search project memories')

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('projectId') or params.get('project_id') or 'default'
        query = (params.get('query') or '').lower().strip()
        memory_type = params.get('memoryType') or params.get('memory_type')
        source = params.get('source')
        tier = params.get('tier')
        min_conf = float(params.get('min_confidence', 0.0))
        include_historical = bool(params.get('includeHistorical') or params.get('include_historical') or False)
        limit = int(params.get('limit', 10))

        with get_db() as db:
            memories = db.list_project_memories(
                project_id,
                memory_type=memory_type,
                source=source,
                limit=max(60, limit * 3),
            )

        # Score each memory by text relevance
        query_tokens = set(query.split())
        scored = []
        for mem in memories:
            meta = mem.get('metadata') or {}
            mem_tier = meta.get('tier', '')
            mem_conf = float(meta.get('confidence', 0.5))
            mem_source = meta.get('source', '')
            mem_status = meta.get('status', 'active')

            if not include_historical and mem_status in {'archived', 'superseded'}:
                continue
            if tier and mem_tier != tier:
                continue
            if mem_conf < min_conf:
                continue
            if source and mem_source != source and not (source == 'research' and str(mem_source).startswith('research')):
                continue

            title = (mem.get('title') or '').lower()
            content = (mem.get('content') or '').lower()

            # Simple token-based relevance scoring. Empty queries return top retained memories.
            if query_tokens:
                title_matches = sum(1 for t in query_tokens if t in title)
                content_matches = sum(1 for t in query_tokens if t in content)
                exact_match = query in title or query in content
                relevance = (title_matches * 5 + content_matches * 2) / max(len(query_tokens), 1)
                if exact_match:
                    relevance += 3
            else:
                relevance = float(meta.get('retentionScore', 0.5))

            if relevance > 0:
                retention = meta.get('retentionScore', 0.5)
                scored.append({
                    'memoryId': mem.get('memoryId'),
                    'memoryType': mem.get('memoryType'),
                    'title': mem.get('title'),
                    'content': (mem.get('content') or '')[:300],
                    'tier': mem_tier,
                    'confidence': mem_conf,
                    'retentionScore': retention,
                    'source': mem_source,
                    'relevance': round(relevance, 2),
                    'updatedAt': mem.get('updatedAt'),
                })

        scored.sort(key=lambda s: (s['relevance'], s['confidence']), reverse=True)
        return ToolResult(data={
            'query': query,
            'count': len(scored[:limit]),
            'totalScored': len(scored),
            'results': scored[:limit],
        })


class SaveMemoryTool(BaseTool):
    name = 'save_memory'
    description = 'Propose a draft project memory. Agent-authored memories remain untrusted until evidence is linked or the user pins them.'
    schema_ = {
        'type': 'object',
        'properties': {
            'project_id': {'type': 'string'},
            'memory_type': {
                'type': 'string',
                'enum': ['note', 'fact', 'procedure', 'compute_recipe', 'workflow_pattern'],
                'default': 'note',
            },
            'title': {'type': 'string'},
            'content': {'type': 'string'},
            'session_id': {'type': 'string'},
        },
        'required': ['title', 'content'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Save a memory note')

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('projectId') or params.get('project_id') or 'default'
        memory_type = params.get('memoryType') or params.get('memory_type') or 'note'
        title = params.get('title', '')
        content = params.get('content', '')
        session_id = params.get('sessionId') or params.get('session_id') or ''

        with get_db() as db:
            result = db.upsert_project_memory(
                project_id, memory_type, title, content,
                metadata={
                    'tier': 'working', 'status': 'draft', 'confidence': 0.35,
                    'sessionId': session_id, 'source': 'agent_proposal',
                    'evidenceKind': 'neutral', 'autoGenerated': True,
                },
            )

        return ToolResult(data={
            'status': 'proposed',
            'memoryId': result.get('memoryId'),
            'memoryType': memory_type,
            'title': title,
        })


class ListMemoryTypesTool(BaseTool):
    name = 'list_memory_types'
    description = 'List all memory types and their tier mapping. Helps the agent understand what kinds of project memories exist.'
    schema_ = {
        'type': 'object',
        'properties': {
            'project_id': {'type': 'string'},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'List memory types')

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('projectId') or params.get('project_id') or 'default'
        tiers = {
            'explicit': 'User-saved notes and facts — highest priority in context building',
            'procedural': 'Workflow patterns, best practices, compute recipes — learned from agent runs',
            'episodic': 'Session summaries and episode memories — time-decaying context',
            'semantic': 'Research contracts, final summaries, consolidated knowledge — long-lived',
            'working': 'Research hypotheses and pending ideas — short-lived, updated by evidence',
        }
        with get_db() as db:
            memories = db.list_project_memories(project_id, limit=100)
        type_counts = {}
        tier_counts = {}
        for mem in memories:
            mt = mem.get('memoryType', 'unknown')
            type_counts[mt] = type_counts.get(mt, 0) + 1
            meta = mem.get('metadata') or {}
            tr = meta.get('tier', 'unknown')
            tier_counts[tr] = tier_counts.get(tr, 0) + 1
        return ToolResult(data={
            'memoryTiers': tiers,
            'typeCounts': type_counts,
            'tierCounts': tier_counts,
            'total': len(memories),
        })


class ConsolidateMemoriesTool(BaseTool):
    name = 'consolidate_memories'
    description = 'Run memory consolidation: merge related episodic and procedural memories into higher-tier insights with increased confidence. Run this periodically to keep the memory system healthy.'
    schema_ = {
        'type': 'object',
        'properties': {
            'project_id': {'type': 'string'},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Consolidate related memories')

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('projectId') or params.get('project_id') or 'default'
        count = consolidate_memories(project_id)
        return ToolResult(data={
            'status': 'completed',
            'consolidated': count,
            'message': f'Merged {count} memory group(s) into consolidated patterns',
        })


class IterateSolutionTool(BaseTool):
    name = 'record_iteration_note'
    description = 'Record bookkeeping for one proposed refinement iteration. This tool does not execute, evaluate, or validate a calculation.'
    schema_ = {
        'type': 'object',
        'properties': {
            'project_id': {'type': 'string'},
            'research_run_id': {'type': 'string', 'description': 'Optional existing research run ID to continue'},
            'objective': {'type': 'string', 'description': 'What the iteration cycle aims to achieve'},
            'approach': {'type': 'string', 'description': 'Current approach description'},
            'iteration': {'type': 'integer', 'description': 'Current iteration number', 'default': 1},
            'max_iterations': {'type': 'integer', 'default': 5},
            'from_current_run': {'type': 'boolean', 'description': 'Whether to continue from an existing research run', 'default': False},
        },
        'required': ['objective', 'approach'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, f'Record iteration {params.get("iteration", 1)}')

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('projectId') or params.get('project_id') or 'default'
        objective = params.get('objective', 'Iterative solution refinement')
        approach = params.get('approach', '')
        iteration = int(params.get('iteration', 1))
        max_iter = int(params.get('max_iterations', 5))
        session_id = params.get('sessionId') or params.get('session_id') or ''
        structure_id = params.get('structureId') or params.get('structure_id') or ''

        current_iter = iteration

        # Write a memory tracking this iteration
        with get_db() as db:
            mem = db.upsert_project_memory(
                project_id, 'workflow_pattern',
                f'Iteration {current_iter}/{max_iter}: {objective[:40]}',
                f'Approach: {approach}\nIteration: {current_iter}/{max_iter}',
                {
                    'tier': 'procedural',
                    'source': 'iteration_mode',
                    'iteration': current_iter,
                    'maxIterations': max_iter,
                    'confidence': 0.7 if current_iter > 1 else 0.5,
                    'status': 'active',
                    'evidenceKind': 'neutral',
                    'sessionId': session_id,
                },
            )

        should_continue = current_iter < max_iter
        return ToolResult(data={
            'status': 'iteration_recorded',
            'iteration': current_iter,
            'maxIterations': max_iter,
            'objective': objective,
            'approach': approach,
            'shouldContinue': should_continue,
            'remainingIterations': max_iter - current_iter,
            'memoryId': mem.get('memoryId'),
            'message': f'Iteration {current_iter}/{max_iter} recorded. '
                       f'{"Ready for next approach refinement." if should_continue else "All iterations complete."} '
                       f'Call record_iteration_note again with iteration={current_iter + 1} to record another proposal.',
        })
