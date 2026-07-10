"""
SQLite Database Layer for MatGen Urania.

Managed entirely by Python backend. Frontend accesses only via API.
Tables: projects, structures, agent_sessions, tool_calls, workflow_events, artifacts.
"""
from __future__ import annotations

import json
import logging
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from .migrations import apply_migrations

logger = logging.getLogger(__name__)

DB_PATH: Optional[str] = None


def _json_dumps_safe(value: Any, *, ensure_ascii: bool = False) -> str:
    try:
        return json.dumps(value, ensure_ascii=ensure_ascii)
    except TypeError:
        return json.dumps(value, ensure_ascii=ensure_ascii, default=str)


def _default_memory_tier(memory_type: str) -> str:
    if memory_type in {'procedure', 'compute_recipe', 'workflow_pattern', 'research_insight_positive', 'research_insight_negative', 'research_best_practice'}:
        return 'procedural'
    if memory_type in {'fact', 'structure_fact', 'literature_fact', 'research_contract', 'research_final_summary'}:
        return 'semantic'
    if memory_type == 'research_hypothesis':
        return 'working'
    return 'episodic'


def _memory_retention_score(metadata: dict, now_ms: Optional[int] = None) -> float:
    """Score memory usefulness using confidence, evidence count, and time decay."""
    now = now_ms or int(time.time() * 1000)
    tier = str(metadata.get('tier') or 'episodic')
    confidence = float(metadata.get('confidence') or 0.5)
    observed_count = max(1, int(metadata.get('observedCount') or 1))
    last_confirmed = int(metadata.get('lastConfirmedAt') or metadata.get('firstSeenAt') or now)
    age_days = max(0.0, (now - last_confirmed) / 86_400_000)
    half_life_days = {
        'explicit': 3650.0,
        'working': 2.0,
        'episodic': 14.0,
        'semantic': 90.0,
        'procedural': 180.0,
    }.get(tier, 30.0)
    decay = 0.5 ** (age_days / half_life_days)
    evidence_boost = min(1.2, 1.0 + (observed_count - 1) * 0.04)
    if metadata.get('pinned'):
        evidence_boost = max(evidence_boost, 1.1)
    if metadata.get('status') == 'superseded':
        decay *= 0.15
    if metadata.get('status') == 'archived':
        decay *= 0.25
    return round(max(0.0, min(1.0, confidence * decay * evidence_boost)), 3)


def init_db(db_path: str) -> None:
    """Initialize database schema."""
    global DB_PATH
    DB_PATH = db_path

    conn = _get_conn()
    try:
        conn.executescript('''
            -- Projects
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL DEFAULT 'Untitled',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                metadata TEXT DEFAULT '{}'
            );

            -- Structures (CIF/POSCAR/XYZ)
            CREATE TABLE IF NOT EXISTS structures (
                structure_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                name TEXT NOT NULL,
                version INTEGER DEFAULT 1,
                source_format TEXT DEFAULT 'unknown',
                source_text TEXT,
                lattice TEXT,
                atoms TEXT NOT NULL DEFAULT '[]',
                bonds TEXT DEFAULT '[]',
                metadata TEXT DEFAULT '{}',
                imported_at INTEGER,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );
            CREATE INDEX IF NOT EXISTS idx_structures_project ON structures(project_id);

            -- Agent sessions (Urania conversations)
            CREATE TABLE IF NOT EXISTS agent_sessions (
                session_id TEXT PRIMARY KEY,
                project_id TEXT,
                structure_id TEXT,
                model TEXT DEFAULT '',
                autonomy_level TEXT DEFAULT 'medium',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                status TEXT DEFAULT 'active',
                summary TEXT DEFAULT ''
            );

            -- Messages (agent conversation history)
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'assistant',
                content TEXT DEFAULT '',
                timestamp INTEGER NOT NULL,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);

            -- Tool calls (individual invocations)
            CREATE TABLE IF NOT EXISTS tool_calls (
                call_id TEXT PRIMARY KEY,
                session_id TEXT,
                tool_name TEXT NOT NULL,
                params TEXT DEFAULT '{}',
                status TEXT DEFAULT 'pending',
                result TEXT,
                error TEXT,
                artifact_id TEXT,
                risk_level TEXT DEFAULT 'safe',
                requires_confirmation INTEGER DEFAULT 0,
                duration_ms INTEGER DEFAULT 0,
                started_at INTEGER,
                completed_at INTEGER,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_tool_calls_session ON tool_calls(session_id);

            -- Workflow events (step progress)
            CREATE TABLE IF NOT EXISTS workflow_events (
                event_id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                step_id TEXT NOT NULL,
                step_name TEXT NOT NULL,
                status TEXT DEFAULT 'waiting',
                progress INTEGER DEFAULT 0,
                detail TEXT,
                created_at INTEGER NOT NULL,
                FOREIGN KEY (workflow_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_workflow_workflow ON workflow_events(workflow_id);

            -- Artifacts (generated files)
            CREATE TABLE IF NOT EXISTS artifacts (
                artifact_id TEXT PRIMARY KEY,
                call_id TEXT,
                name TEXT NOT NULL,
                type TEXT DEFAULT 'unknown',
                size INTEGER DEFAULT 0,
                path TEXT,
                content TEXT,
                modified_at INTEGER,
                FOREIGN KEY (call_id) REFERENCES tool_calls(call_id)
            );
            CREATE TABLE IF NOT EXISTS pending_confirmations (
                call_id TEXT PRIMARY KEY,
                session_id TEXT,
                tool_name TEXT NOT NULL,
                params TEXT DEFAULT '{}',
                risk_level TEXT DEFAULT 'medium',
                description TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                expires_at INTEGER,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_pending_confirmations_session ON pending_confirmations(session_id);
            CREATE TABLE IF NOT EXISTS ssh_hosts (
                host_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                hostname TEXT NOT NULL,
                port INTEGER DEFAULT 22,
                username TEXT DEFAULT "",
                auth_method TEXT DEFAULT "key",
                private_key_enc TEXT DEFAULT "",
                password_enc TEXT DEFAULT "",
                slurm_queue TEXT DEFAULT "",
                slurm_partition TEXT DEFAULT "",
                slurm_default_nodes INTEGER DEFAULT 1,
                slurm_default_ntasks INTEGER DEFAULT 1,
                slurm_default_walltime TEXT DEFAULT "01:00:00",
                jump_host_id TEXT DEFAULT "",
                work_dir TEXT DEFAULT "",
                status TEXT DEFAULT "unknown",
                created_at INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS agent_events (
                event_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_agent_events_session ON agent_events(session_id);
            CREATE TABLE IF NOT EXISTS hpc_jobs (
                job_id TEXT PRIMARY KEY,
                host_id TEXT DEFAULT '',
                project_id TEXT DEFAULT '',
                session_id TEXT DEFAULT '',
                remote_dir TEXT DEFAULT '',
                calc_type TEXT DEFAULT '',
                status TEXT DEFAULT 'submitted',
                submitted_at INTEGER DEFAULT 0,
                updated_at INTEGER DEFAULT 0,
                notes TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}'
            );
            CREATE INDEX IF NOT EXISTS idx_hpc_jobs_project ON hpc_jobs(project_id);
            CREATE INDEX IF NOT EXISTS idx_hpc_jobs_session ON hpc_jobs(session_id);

            CREATE TABLE IF NOT EXISTS agent_workflow_state (
                session_id TEXT PRIMARY KEY,
                project_id TEXT DEFAULT '',
                state TEXT DEFAULT '{}',
                updated_at INTEGER NOT NULL,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_agent_workflow_state_project ON agent_workflow_state(project_id);

            -- Checkpoints (state snapshots for recovery)
            CREATE TABLE IF NOT EXISTS checkpoints (
                checkpoint_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                project_id TEXT DEFAULT '',
                step INTEGER NOT NULL,
                state TEXT DEFAULT '{}',
                context TEXT DEFAULT '{}',
                summary TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_checkpoints_session ON checkpoints(session_id);

            CREATE TABLE IF NOT EXISTS session_summaries (
                session_id TEXT PRIMARY KEY,
                project_id TEXT DEFAULT '',
                summary TEXT DEFAULT '',
                updated_at INTEGER NOT NULL,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            );
            CREATE INDEX IF NOT EXISTS idx_session_summaries_project ON session_summaries(project_id);

            CREATE TABLE IF NOT EXISTS project_memories (
                memory_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                memory_type TEXT DEFAULT 'research',
                title TEXT DEFAULT '',
                content TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}',
                updated_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_project_memories_project ON project_memories(project_id);

            CREATE TABLE IF NOT EXISTS literature_items (
                literature_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                filename TEXT DEFAULT '',
                title TEXT DEFAULT '',
                path TEXT DEFAULT '',
                text_excerpt TEXT DEFAULT '',
                text_path TEXT DEFAULT '',
                status TEXT DEFAULT 'imported',
                metadata TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_literature_project ON literature_items(project_id);

            CREATE TABLE IF NOT EXISTS compute_recipes (
                recipe_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                literature_id TEXT DEFAULT '',
                name TEXT DEFAULT '',
                workflow_type TEXT DEFAULT '',
                parameters TEXT DEFAULT '{}',
                missing_fields TEXT DEFAULT '[]',
                citations TEXT DEFAULT '[]',
                confidence REAL DEFAULT 0,
                status TEXT DEFAULT 'draft',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_compute_recipes_project ON compute_recipes(project_id);

            CREATE TABLE IF NOT EXISTS research_runs (
                run_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                session_id TEXT DEFAULT '',
                structure_id TEXT DEFAULT '',
                title TEXT DEFAULT '',
                objective TEXT DEFAULT '',
                metric TEXT DEFAULT '',
                mode TEXT DEFAULT 'smoke',
                budget TEXT DEFAULT '{}',
                validation_policy TEXT DEFAULT '{}',
                status TEXT DEFAULT 'active',
                best_node_id TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_research_runs_project ON research_runs(project_id);

            CREATE TABLE IF NOT EXISTS research_idea_nodes (
                node_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                project_id TEXT NOT NULL,
                parent_id TEXT DEFAULT '',
                title TEXT DEFAULT '',
                mechanism TEXT DEFAULT '',
                hypothesis TEXT DEFAULT '',
                observable TEXT DEFAULT '',
                conflicts TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                score REAL DEFAULT 0,
                evidence TEXT DEFAULT '{}',
                artifact_ids TEXT DEFAULT '[]',
                memory_ids TEXT DEFAULT '[]',
                metadata TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                FOREIGN KEY (run_id) REFERENCES research_runs(run_id)
            );
            CREATE INDEX IF NOT EXISTS idx_research_nodes_run ON research_idea_nodes(run_id);

            CREATE TABLE IF NOT EXISTS custom_skills (
                skill_id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                slash TEXT DEFAULT '',
                description TEXT DEFAULT '',
                tool_names TEXT DEFAULT '[]',
                instructions TEXT DEFAULT '',
                keywords TEXT DEFAULT '[]',
                created_at REAL,
                updated_at REAL
            );
            CREATE TABLE IF NOT EXISTS research_experiments (
                experiment_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                node_id TEXT NOT NULL,
                project_id TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                tool_calls TEXT DEFAULT '[]',
                metrics TEXT DEFAULT '{}',
                artifact_ids TEXT DEFAULT '[]',
                insight TEXT DEFAULT '',
                error TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                FOREIGN KEY (run_id) REFERENCES research_runs(run_id),
                FOREIGN KEY (node_id) REFERENCES research_idea_nodes(node_id)
            );
            CREATE INDEX IF NOT EXISTS idx_research_experiments_run ON research_experiments(run_id);
        ''')
        conn.commit()
        # Legacy columns predate the numbered migration system. Check explicitly
        # instead of swallowing every ALTER failure.
        ssh_columns = {row[1] for row in conn.execute('PRAGMA table_info(ssh_hosts)').fetchall()}
        if 'jump_host_id' not in ssh_columns:
            conn.execute('ALTER TABLE ssh_hosts ADD COLUMN jump_host_id TEXT DEFAULT ""')
        session_columns = {row[1] for row in conn.execute('PRAGMA table_info(agent_sessions)').fetchall()}
        if 'parent_session_id' not in session_columns:
            conn.execute('ALTER TABLE agent_sessions ADD COLUMN parent_session_id TEXT DEFAULT ""')
        conn.commit()
        schema_version = apply_migrations(conn, db_path)
        logger.info('Database initialized at %s (schema v%s)', db_path, schema_version)
    finally:
        conn.close()


_PRAGMA_SET = False


def _get_conn() -> sqlite3.Connection:
    """Get a new database connection with row factory."""
    global _PRAGMA_SET
    if not DB_PATH:
        raise RuntimeError('Database not initialized — call init_db first')
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    # WAL mode is persisted in the DB file — only set on first connection
    if not _PRAGMA_SET:
        conn.execute('PRAGMA journal_mode=WAL')
        _PRAGMA_SET = True
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


class UraniaDB:
    """High-level database accessor."""

    def __init__(self):
        self._conn: Optional[sqlite3.Connection] = None

    def __enter__(self):
        self._conn = _get_conn()
        return self

    def __exit__(self, *args):
        if self._conn:
            self._conn.close()
            self._conn = None

    @property
    def conn(self) -> sqlite3.Connection:
        if not self._conn:
            raise RuntimeError('Use as context manager: "with get_db() as db:"')
        return self._conn

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    # ─── Projects ───

    def create_project(self, project_id: str, name: str, metadata: Optional[dict] = None):
        now = int(time.time() * 1000)
        self.conn.execute(
            'INSERT OR IGNORE INTO projects (id, name, created_at, updated_at, metadata) VALUES (?, ?, ?, ?, ?)',
            (project_id, name, now, now, json.dumps(metadata or {})),
        )
        self.conn.commit()

    def list_projects(self) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM projects ORDER BY updated_at DESC'
        ).fetchall()
        return [dict(r) for r in rows]

    def get_project(self, project_id: str) -> Optional[dict]:
        row = self.conn.execute(
            'SELECT * FROM projects WHERE id = ?', (project_id,)
        ).fetchone()
        return dict(row) if row else None

    # ─── Structures ───

    def save_structure(self, project_id: str, structure: dict):
        """Insert or update a structure."""
        now = int(time.time() * 1000)
        sid = structure.get('structureId', str(uuid.uuid4()))
        self.conn.execute('''
            INSERT OR REPLACE INTO structures
            (structure_id, project_id, name, version, source_format, source_text, lattice, atoms, bonds, metadata, imported_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            sid,
            project_id,
            structure.get('name', 'unnamed'),
            structure.get('version', 1),
            structure.get('metadata', {}).get('sourceFormat', ''),
            (structure.get('sourceText') or structure.get('source_text') or structure.get('metadata', {}).get('sourceText', ''))[:50000],
            json.dumps(structure.get('lattice')),
            json.dumps(structure.get('atoms', [])),
            json.dumps(structure.get('bonds', [])),
            json.dumps(structure.get('metadata', {})),
            now,
        ))
        # Update project timestamp
        self.conn.execute(
            'UPDATE projects SET updated_at = ? WHERE id = ?', (now, project_id)
        )
        self.conn.commit()

    def get_structure(self, structure_id: str) -> Optional[dict]:
        row = self.conn.execute(
            'SELECT * FROM structures WHERE structure_id = ?', (structure_id,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        # Parse JSON fields
        for field in ('lattice', 'atoms', 'bonds', 'metadata'):
            if isinstance(d.get(field), str):
                d[field] = json.loads(d[field])
        return d

    def list_project_structures(self, project_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM structures WHERE project_id = ? ORDER BY imported_at DESC', (project_id,)
        ).fetchall()
        results = []
        for r in rows:
            d = dict(r)
            for field in ('lattice', 'atoms', 'bonds', 'metadata'):
                if isinstance(d.get(field), str):
                    d[field] = json.loads(d[field])
            results.append(d)
        return results

    # ─── Agent Sessions ───

    def create_session(self, session_id: str, project_id: str, **kwargs) -> dict:
        now = int(time.time() * 1000)
        self.conn.execute('''
            INSERT INTO agent_sessions
            (session_id, project_id, structure_id, model, autonomy_level, parent_session_id, created_at, updated_at, status, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                project_id=excluded.project_id,
                structure_id=COALESCE(excluded.structure_id, agent_sessions.structure_id),
                model=CASE WHEN excluded.model != '' THEN excluded.model ELSE agent_sessions.model END,
                autonomy_level=excluded.autonomy_level,
                parent_session_id=CASE WHEN excluded.parent_session_id != '' THEN excluded.parent_session_id ELSE agent_sessions.parent_session_id END,
                updated_at=excluded.updated_at,
                summary=CASE WHEN excluded.summary != '' THEN excluded.summary ELSE agent_sessions.summary END
        ''', (
            session_id,
            project_id,
            kwargs.get('structure_id'),
            kwargs.get('model', ''),
            kwargs.get('autonomy_level', 'medium'),
            kwargs.get('parent_session_id', ''),
            now, now, 'active',
            kwargs.get('title', '') or kwargs.get('summary', ''),
        ))
        self.conn.commit()
        return {'sessionId': session_id, 'projectId': project_id, **kwargs}

    def update_session_status(self, session_id: str, status: str) -> None:
        now = int(time.time() * 1000)
        self.conn.execute(
            'UPDATE agent_sessions SET status = ?, updated_at = ? WHERE session_id = ?',
            (status, now, session_id),
        )
        self.conn.commit()

    def get_session(self, session_id: str) -> Optional[dict]:
        row = self.conn.execute(
            'SELECT * FROM agent_sessions WHERE session_id = ?', (session_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_child_sessions(self, parent_session_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM agent_sessions WHERE parent_session_id = ? ORDER BY created_at ASC',
            (parent_session_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def update_session_summary(self, session_id: str, summary: str):
        now = int(time.time() * 1000)
        self.conn.execute(
            'UPDATE agent_sessions SET summary = ?, updated_at = ? WHERE session_id = ?',
            (summary, now, session_id),
        )
        self.conn.commit()

    def save_message(self, session_id: str, message_id: str, role: str, content: str):
        now = int(time.time() * 1000)
        self.conn.execute(
            'INSERT OR REPLACE INTO messages (message_id, session_id, role, content, timestamp) VALUES (?, ?, ?, ?, ?)',
            (message_id, session_id, role, content, now),
        )
        self.conn.commit()

    def get_session_messages(self, session_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM messages WHERE session_id = ? ORDER BY timestamp ASC', (session_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_project_sessions(self, project_id: str) -> list[dict]:
        rows = self.conn.execute(
            '''SELECT s.*,
               (SELECT COUNT(*) FROM messages m WHERE m.session_id = s.session_id) AS message_count
               FROM agent_sessions s
               WHERE s.project_id = ? ORDER BY s.updated_at DESC''',
            (project_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    # ─── Tool Calls ───

    def create_agent_turn(self, turn_id: str, session_id: str, project_id: str, request: dict) -> dict:
        now = int(time.time() * 1000)
        active = self.conn.execute(
            '''SELECT turn_id FROM agent_turns WHERE session_id = ?
               AND status IN ('running', 'waiting_confirmation') LIMIT 1''',
            (session_id,),
        ).fetchone()
        if active and active['turn_id'] != turn_id:
            raise RuntimeError(f'Session {session_id} already has active turn {active["turn_id"]}')
        try:
            self.conn.execute(
                '''INSERT INTO agent_turns(turn_id, session_id, project_id, status, request, created_at, updated_at)
                   VALUES (?, ?, ?, 'running', ?, ?, ?)
                   ON CONFLICT(turn_id) DO NOTHING''',
                (turn_id, session_id, project_id, _json_dumps_safe(request), now, now),
            )
        except sqlite3.IntegrityError as exc:
            raise RuntimeError(f'Session {session_id} already has an active turn') from exc
        self.update_session_status(session_id, 'running')
        return self.get_agent_turn(turn_id) or {'turnId': turn_id, 'sessionId': session_id, 'status': 'running'}

    def get_agent_turn(self, turn_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM agent_turns WHERE turn_id = ?', (turn_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        return {
            'turnId': data.get('turn_id'), 'sessionId': data.get('session_id'),
            'projectId': data.get('project_id'), 'status': data.get('status'),
            'request': _json_field(data.get('request'), {}), 'stopReason': data.get('stop_reason') or '',
            'createdAt': data.get('created_at'), 'updatedAt': data.get('updated_at'),
        }

    def update_agent_turn(self, turn_id: str, status: str, stop_reason: str = '') -> Optional[dict]:
        now = int(time.time() * 1000)
        row = self.conn.execute('SELECT session_id FROM agent_turns WHERE turn_id = ?', (turn_id,)).fetchone()
        if not row:
            return None
        self.conn.execute(
            'UPDATE agent_turns SET status=?, stop_reason=?, updated_at=? WHERE turn_id=?',
            (status, stop_reason or '', now, turn_id),
        )
        session_status = 'waiting_confirmation' if status == 'waiting_confirmation' else status
        self.conn.execute(
            'UPDATE agent_sessions SET status=?, updated_at=? WHERE session_id=?',
            (session_status, now, row['session_id']),
        )
        self.conn.commit()
        return self.get_agent_turn(turn_id)

    def get_active_turn(self, session_id: str) -> Optional[dict]:
        row = self.conn.execute(
            '''SELECT turn_id FROM agent_turns WHERE session_id=?
               AND status IN ('running', 'waiting_confirmation') ORDER BY created_at DESC LIMIT 1''',
            (session_id,),
        ).fetchone()
        return self.get_agent_turn(row['turn_id']) if row else None

    def execute_tool_result(
        self,
        call_id: str,
        tool_name: str,
        params: dict,
        result: Any,
        status: str,
        duration_ms: int = 0,
        session_id: Optional[str] = None,
        risk_level: str = 'safe',
        requires_confirmation: bool = False,
        artifact: Optional[dict] = None,
        error: Optional[str] = None,
        turn_id: str = '',
        project_id: str = '',
        attempt_count: int = 0,
    ):
        now = int(time.time() * 1000)
        artifact_id = artifact.get('id') if artifact else None
        result_json = _json_dumps_safe(result, ensure_ascii=False) if result is not None else None
        completed_at = now if status in {'completed', 'failed', 'rejected', 'expired', 'cancelled'} else None
        self.conn.execute('''
            INSERT INTO tool_calls
            (call_id, session_id, tool_name, params, status, result, error, artifact_id, risk_level,
             requires_confirmation, duration_ms, started_at, completed_at, turn_id, project_id, attempt_count, resolved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(call_id) DO UPDATE SET
                session_id=COALESCE(excluded.session_id, tool_calls.session_id),
                tool_name=excluded.tool_name,
                params=CASE WHEN excluded.params != '{}' THEN excluded.params ELSE tool_calls.params END,
                status=excluded.status,
                result=COALESCE(excluded.result, tool_calls.result),
                error=excluded.error,
                artifact_id=COALESCE(excluded.artifact_id, tool_calls.artifact_id),
                risk_level=CASE WHEN excluded.risk_level='safe' AND tool_calls.risk_level!='safe'
                                THEN tool_calls.risk_level ELSE excluded.risk_level END,
                requires_confirmation=MAX(tool_calls.requires_confirmation, excluded.requires_confirmation),
                duration_ms=excluded.duration_ms,
                completed_at=COALESCE(excluded.completed_at, tool_calls.completed_at),
                turn_id=CASE WHEN excluded.turn_id!='' THEN excluded.turn_id ELSE tool_calls.turn_id END,
                project_id=CASE WHEN excluded.project_id!='' THEN excluded.project_id ELSE tool_calls.project_id END,
                attempt_count=MAX(tool_calls.attempt_count, excluded.attempt_count),
                resolved_at=COALESCE(excluded.resolved_at, tool_calls.resolved_at)
        ''', (
            call_id,
            session_id,
            tool_name,
            _json_dumps_safe(params),
            status,
            result_json,
            error,
            artifact_id,
            risk_level,
            1 if requires_confirmation else 0,
            duration_ms,
            now,
            completed_at,
            turn_id,
            project_id,
            int(attempt_count or 0),
            completed_at,
        ))
        if artifact:
            self.save_artifact(call_id, artifact)
        self.conn.commit()

    def get_tool_calls(self, session_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM tool_calls WHERE session_id = ? ORDER BY started_at ASC', (session_id,)
        ).fetchall()
        return [self._tool_call_row(dict(r)) for r in rows]

    def get_tool_call_by_call_id(self, call_id: str) -> Optional[dict]:
        """Recover a tool call by call_id (last resort for confirmation recovery)."""
        row = self.conn.execute(
            'SELECT * FROM tool_calls WHERE call_id = ?', (call_id,)
        ).fetchone()
        if not row:
            return None
        return self._tool_call_row(dict(row))

    @staticmethod
    def _tool_call_row(data: dict) -> dict:
        data = dict(data)
        data['params'] = _json_field(data.get('params'), {})
        data['result'] = _json_field(data.get('result'), data.get('result'))
        return data

    def save_waiting_confirmation(
        self, *, call_id: str, session_id: str, turn_id: str, project_id: str,
        tool_name: str, params: dict, risk_level: str, timeout_sec: int,
    ) -> dict:
        now = int(time.time() * 1000)
        expires_at = now + max(1, int(timeout_sec)) * 1000
        self.conn.execute(
            '''INSERT INTO tool_calls
               (call_id, session_id, turn_id, project_id, tool_name, params, status, risk_level,
                requires_confirmation, duration_ms, started_at, completed_at, confirmation_expires_at, attempt_count)
               VALUES (?, ?, ?, ?, ?, ?, 'waiting_confirmation', ?, 1, 0, ?, NULL, ?, 0)
               ON CONFLICT(call_id) DO UPDATE SET
                   status=CASE WHEN tool_calls.status IN ('planned', 'pending', 'waiting_confirmation')
                               THEN 'waiting_confirmation' ELSE tool_calls.status END,
                   confirmation_expires_at=excluded.confirmation_expires_at''',
            (call_id, session_id, turn_id or '', project_id or '', tool_name,
             _json_dumps_safe(params), risk_level, now, expires_at),
        )
        self.conn.commit()
        return self.get_tool_call_by_call_id(call_id) or {}

    def resolve_tool_confirmation(self, call_id: str, session_id: str, decision: str) -> dict:
        if decision not in {'approve', 'reject'}:
            raise ValueError('decision must be approve or reject')
        now = int(time.time() * 1000)
        self.conn.execute('BEGIN IMMEDIATE')
        try:
            row = self.conn.execute('SELECT * FROM tool_calls WHERE call_id=?', (call_id,)).fetchone()
            if not row:
                raise KeyError('confirmation_not_found')
            item = dict(row)
            if item.get('session_id') != session_id:
                raise PermissionError('confirmation_session_mismatch')
            if item.get('status') != 'waiting_confirmation':
                raise RuntimeError(f'confirmation_not_pending:{item.get("status")}')
            expires_at = int(item.get('confirmation_expires_at') or 0)
            if expires_at and expires_at <= now:
                self.conn.execute(
                    "UPDATE tool_calls SET status='expired', resolved_at=?, completed_at=? WHERE call_id=?",
                    (now, now, call_id),
                )
                self.conn.commit()
                raise TimeoutError('confirmation_expired')
            status = 'approved' if decision == 'approve' else 'rejected'
            completed_at = now if status == 'rejected' else None
            cursor = self.conn.execute(
                '''UPDATE tool_calls SET status=?, approved_at=?, resolved_at=?, completed_at=?
                   WHERE call_id=? AND session_id=? AND status='waiting_confirmation' ''',
                (status, now if status == 'approved' else None, now, completed_at, call_id, session_id),
            )
            if cursor.rowcount != 1:
                raise RuntimeError('confirmation_race_lost')
            self.conn.commit()
        except Exception:
            if self.conn.in_transaction:
                self.conn.rollback()
            raise
        return self.get_tool_call_by_call_id(call_id) or {}

    def expire_due_confirmations(self, session_id: str, turn_id: str) -> list[dict]:
        now = int(time.time() * 1000)
        rows = self.conn.execute(
            '''SELECT * FROM tool_calls WHERE session_id=? AND turn_id=?
               AND status='waiting_confirmation' AND confirmation_expires_at IS NOT NULL
               AND confirmation_expires_at <= ?''',
            (session_id, turn_id, now),
        ).fetchall()
        if not rows:
            return []
        ids = [str(row['call_id']) for row in rows]
        self.conn.executemany(
            "UPDATE tool_calls SET status='expired', resolved_at=?, completed_at=? WHERE call_id=? AND status='waiting_confirmation'",
            [(now, now, call_id) for call_id in ids],
        )
        self.conn.commit()
        return [self.get_tool_call_by_call_id(call_id) or {} for call_id in ids]

    # ─── Confirmations ───

    def save_pending_confirmation(
        self,
        call_id: str,
        session_id: Optional[str],
        tool_name: str,
        params: dict,
        risk_level: str = 'medium',
        description: str = '',
        timeout_sec: int = 300,
    ):
        return self.save_waiting_confirmation(
            call_id=call_id, session_id=str(session_id or ''), turn_id='', project_id='',
            tool_name=tool_name, params=params, risk_level=risk_level, timeout_sec=timeout_sec,
        )

    def get_pending_confirmation(self, call_id: str) -> Optional[dict]:
        data = self.get_tool_call_by_call_id(call_id)
        return data if data and data.get('status') == 'waiting_confirmation' else None

    def delete_pending_confirmation(self, call_id: str):
        # Compatibility no-op: confirmations are resolved through the atomic
        # tool_calls state transition and must never be deleted before claim.
        return None

    # ─── Workflow Events ───

    def save_workflow_event(self, workflow_id: str, step_id: str, step_name: str, status: str, **kwargs):
        event_id = f'{workflow_id}_{step_id}'
        now = int(time.time() * 1000)
        self.conn.execute('''
            INSERT OR REPLACE INTO workflow_events
            (event_id, workflow_id, step_id, step_name, status, progress, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (event_id, workflow_id, step_id, step_name, status, kwargs.get('progress', 0), kwargs.get('detail'), now))
        self.conn.commit()

    def get_workflow_events(self, project_id: str) -> list[dict]:
        rows = self.conn.execute(
            '''SELECT we.* FROM workflow_events we
               JOIN agent_sessions ase ON we.workflow_id = ase.session_id
               WHERE ase.project_id = ?
               ORDER BY we.created_at ASC''',
            (project_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_session_workflow_events(self, session_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM workflow_events WHERE workflow_id = ? ORDER BY created_at ASC',
            (session_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ─── Artifacts ───

    def save_artifact(self, call_id: str, artifact: dict):
        aid = artifact.get('id', str(uuid.uuid4()))
        self.conn.execute('''
            INSERT OR REPLACE INTO artifacts
            (artifact_id, call_id, name, type, size, path, content, modified_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            aid,
            call_id,
            artifact.get('name'),
            artifact.get('type', 'unknown'),
            artifact.get('size', 0),
            artifact.get('path'),
            artifact.get('content'),
            artifact.get('modifiedAt', int(time.time() * 1000)),
        ))
        self.conn.commit()

    def get_session_artifacts(self, session_id: str) -> list[dict]:
        rows = self.conn.execute(
            '''SELECT a.* FROM artifacts a
               JOIN tool_calls tc ON a.call_id = tc.call_id
               WHERE tc.session_id = ?
               ORDER BY a.modified_at ASC''',
            (session_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_artifact(self, artifact_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM artifacts WHERE artifact_id=?', (artifact_id,)).fetchone()
        return dict(row) if row else None

    # ─── Agent Events ───

    def save_agent_event(
        self,
        session_id: str,
        event_type: str,
        payload: Any,
        event_id: Optional[str] = None,
        turn_id: str = '',
    ) -> dict:
        now = int(time.time() * 1000)
        eid = event_id or str(uuid.uuid4())
        sequence = int(self.conn.execute(
            'SELECT COALESCE(MAX(sequence), 0) + 1 FROM agent_events WHERE session_id=? AND turn_id=?',
            (session_id, turn_id or ''),
        ).fetchone()[0])
        self.conn.execute(
            '''INSERT INTO agent_events
               (event_id, session_id, turn_id, sequence, event_type, payload, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (eid, session_id, turn_id or '', sequence, event_type,
             json.dumps(payload or {}, ensure_ascii=False), now),
        )
        self.conn.commit()
        return {
            'eventId': eid, 'sessionId': session_id, 'turnId': turn_id or '',
            'sequence': sequence, 'type': event_type, 'payload': payload or {}, 'createdAt': now,
        }

    def get_agent_events(self, session_id: str, turn_id: str = '', after: int = 0) -> list[dict]:
        clauses = ['session_id = ?', '(sequence > ? OR (sequence = 0 AND ? = 0))']
        params: list[Any] = [session_id, int(after), int(after)]
        if turn_id:
            clauses.append('turn_id = ?')
            params.append(turn_id)
        rows = self.conn.execute(
            f'SELECT * FROM agent_events WHERE {" AND ".join(clauses)} ORDER BY sequence ASC, created_at ASC',
            tuple(params),
        ).fetchall()
        events = []
        for row in rows:
            data = dict(row)
            try:
                payload = json.loads(data.get('payload') or '{}')
            except Exception:
                payload = {}
            events.append({
                'eventId': data.get('event_id'),
                'sessionId': data.get('session_id'),
                'turnId': data.get('turn_id') or '',
                'sequence': int(data.get('sequence') or 0),
                'type': data.get('event_type'),
                'payload': payload,
                'createdAt': data.get('created_at'),
            })
        return events

    # ─── HPC Jobs ───

    def save_hpc_job(self, job: dict) -> dict:
        now = int(time.time() * 1000)
        job_id = str(job.get('job_id') or job.get('jobId') or uuid.uuid4())
        submitted_at = int(job.get('submitted_at') or job.get('submittedAt') or now)
        metadata = job.get('metadata') or {}
        metadata_text = metadata if isinstance(metadata, str) else json.dumps(metadata, ensure_ascii=False)
        self.conn.execute(
            '''INSERT OR REPLACE INTO hpc_jobs
               (job_id, host_id, project_id, session_id, remote_dir, calc_type, status, submitted_at, updated_at, notes, metadata)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                job_id,
                job.get('host_id') or job.get('hostId') or '',
                job.get('project_id') or job.get('projectId') or '',
                job.get('session_id') or job.get('sessionId') or '',
                job.get('remote_dir') or job.get('remoteDir') or '',
                job.get('calc_type') or job.get('calcType') or '',
                job.get('status') or 'submitted',
                submitted_at,
                int(job.get('updated_at') or job.get('updatedAt') or now),
                job.get('notes') or '',
                metadata_text,
            ),
        )
        self.conn.commit()
        return self.get_hpc_job(job_id) or {'jobId': job_id}

    def update_hpc_job(self, job_id: str, **fields) -> Optional[dict]:
        current = self.get_hpc_job(job_id)
        if not current:
            return None
        metadata = fields.get('metadata') if fields.get('metadata') is not None else current.get('metadata') or {}
        metadata_text = metadata if isinstance(metadata, str) else json.dumps(metadata, ensure_ascii=False)
        self.conn.execute(
            '''UPDATE hpc_jobs
               SET host_id = ?, project_id = ?, session_id = ?, remote_dir = ?, calc_type = ?,
                   status = ?, updated_at = ?, notes = ?, metadata = ?
               WHERE job_id = ?''',
            (
                fields.get('host_id') or fields.get('hostId') or current.get('hostId') or '',
                fields.get('project_id') or fields.get('projectId') or current.get('projectId') or '',
                fields.get('session_id') or fields.get('sessionId') or current.get('sessionId') or '',
                fields.get('remote_dir') or fields.get('remoteDir') or current.get('remoteDir') or '',
                fields.get('calc_type') or fields.get('calcType') or current.get('calcType') or '',
                fields.get('status') or current.get('status') or 'submitted',
                int(time.time() * 1000),
                fields.get('notes') if fields.get('notes') is not None else current.get('notes') or '',
                metadata_text,
                job_id,
            ),
        )
        self.conn.commit()
        return self.get_hpc_job(job_id)

    def get_hpc_job(self, job_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM hpc_jobs WHERE job_id = ?', (job_id,)).fetchone()
        return self._hpc_job_row(row) if row else None

    def list_hpc_jobs(self, project_id: Optional[str] = None, session_id: Optional[str] = None) -> list[dict]:
        clauses = []
        params: list[Any] = []
        if project_id:
            clauses.append('project_id = ?')
            params.append(project_id)
        if session_id:
            clauses.append('session_id = ?')
            params.append(session_id)
        where = ('WHERE ' + ' AND '.join(clauses)) if clauses else ''
        rows = self.conn.execute(f'SELECT * FROM hpc_jobs {where} ORDER BY submitted_at DESC', params).fetchall()
        return [self._hpc_job_row(row) for row in rows]

    def _hpc_job_row(self, row: sqlite3.Row) -> dict:
        data = dict(row)
        try:
            metadata = json.loads(data.get('metadata') or '{}')
        except Exception:
            metadata = {}
        return {
            'jobId': data.get('job_id'),
            'hostId': data.get('host_id'),
            'projectId': data.get('project_id'),
            'sessionId': data.get('session_id'),
            'remoteDir': data.get('remote_dir'),
            'calcType': data.get('calc_type'),
            'status': data.get('status'),
            'submittedAt': data.get('submitted_at'),
            'updatedAt': data.get('updated_at'),
            'notes': data.get('notes'),
            'metadata': metadata,
        }

    # ─── Agent Workflow State / Memory ───

    def save_agent_workflow_state(self, session_id: str, project_id: str, state: dict) -> dict:
        now = int(time.time() * 1000)
        self.conn.execute(
            '''INSERT OR REPLACE INTO agent_workflow_state
               (session_id, project_id, state, updated_at)
               VALUES (?, ?, ?, ?)''',
            (session_id, project_id, json.dumps(state or {}, ensure_ascii=False), now),
        )
        self.conn.commit()
        return {'sessionId': session_id, 'projectId': project_id, 'state': state or {}, 'updatedAt': now}

    def get_agent_workflow_state(self, session_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM agent_workflow_state WHERE session_id = ?', (session_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        try:
            state = json.loads(data.get('state') or '{}')
        except Exception:
            state = {}
        return {'sessionId': data.get('session_id'), 'projectId': data.get('project_id'), 'state': state, 'updatedAt': data.get('updated_at')}

    # ─── Checkpoints ───

    def save_checkpoint(self, session_id: str, project_id: str, step: int, state: dict, context: dict | None = None, summary: str = '') -> dict:
        now = int(time.time() * 1000)
        ck_id = f'ck-{session_id[-8:]}-{step}'
        self.conn.execute(
            '''INSERT OR REPLACE INTO checkpoints
               (checkpoint_id, session_id, project_id, step, state, context, summary, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (ck_id, session_id, project_id, step,
             json.dumps(state or {}, ensure_ascii=False),
             json.dumps(context or {}, ensure_ascii=False),
             (summary or '')[:500],
             now),
        )
        self.conn.commit()
        # Keep max 100 checkpoints per session (delete oldest)
        self.conn.execute(
            '''DELETE FROM checkpoints WHERE session_id = ? AND checkpoint_id NOT IN (
                SELECT checkpoint_id FROM checkpoints WHERE session_id = ? ORDER BY step DESC LIMIT 100
            )''',
            (session_id, session_id),
        )
        self.conn.commit()
        return {'checkpointId': ck_id, 'sessionId': session_id, 'step': step, 'createdAt': now}

    def get_checkpoint(self, session_id: str, step: int = -1) -> dict | None:
        if step >= 0:
            row = self.conn.execute(
                'SELECT * FROM checkpoints WHERE session_id = ? AND step = ? ORDER BY created_at DESC LIMIT 1',
                (session_id, step),
            ).fetchone()
        else:
            row = self.conn.execute(
                'SELECT * FROM checkpoints WHERE session_id = ? ORDER BY step DESC LIMIT 1',
                (session_id,),
            ).fetchone()
        if not row:
            return None
        data = dict(row)
        try:
            data['state'] = json.loads(data.get('state') or '{}')
        except Exception:
            data['state'] = {}
        data['context'] = {}
        try:
            data['context'] = json.loads(data.get('context') or '{}')
        except Exception:
            pass
        return data

    def list_checkpoints(self, session_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT checkpoint_id, session_id, step, summary, created_at FROM checkpoints WHERE session_id = ? ORDER BY step DESC',
            (session_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def save_session_summary(self, session_id: str, project_id: str, summary: str) -> dict:
        now = int(time.time() * 1000)
        self.conn.execute(
            '''INSERT OR REPLACE INTO session_summaries
               (session_id, project_id, summary, updated_at)
               VALUES (?, ?, ?, ?)''',
            (session_id, project_id, summary or '', now),
        )
        self.conn.commit()
        return {'sessionId': session_id, 'projectId': project_id, 'summary': summary or '', 'updatedAt': now}

    def get_session_summary(self, session_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM session_summaries WHERE session_id = ?', (session_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        return {'sessionId': data.get('session_id'), 'projectId': data.get('project_id'), 'summary': data.get('summary') or '', 'updatedAt': data.get('updated_at')}

    def upsert_project_memory(self, project_id: str, memory_type: str, title: str, content: str, metadata: Optional[dict] = None, memory_id: Optional[str] = None) -> dict:
        now = int(time.time() * 1000)
        mid = memory_id or str(uuid.uuid4())
        metadata = dict(metadata or {})
        existing = self.conn.execute('SELECT * FROM project_memories WHERE memory_id = ?', (mid,)).fetchone()
        if existing:
            try:
                previous_metadata = json.loads(dict(existing).get('metadata') or '{}')
            except Exception:
                previous_metadata = {}
            metadata = {
                **previous_metadata,
                **metadata,
                'firstSeenAt': previous_metadata.get('firstSeenAt') or now,
                # A content upsert is not independent evidence. Evidence writes
                # update observedCount/confidence through add_memory_evidence().
                'lastConfirmedAt': metadata.get('lastConfirmedAt') or previous_metadata.get('lastConfirmedAt') or now,
                'observedCount': int(metadata.get('observedCount') or previous_metadata.get('observedCount') or 1),
                'confidence': float(metadata.get('confidence') if metadata.get('confidence') is not None else previous_metadata.get('confidence') or 0.55),
            }
        else:
            metadata = {
                'tier': metadata.get('tier') or _default_memory_tier(memory_type),
                'confidence': float(metadata.get('confidence') or 0.62),
                'observedCount': int(metadata.get('observedCount') or 1),
                'firstSeenAt': int(metadata.get('firstSeenAt') or now),
                'lastConfirmedAt': int(metadata.get('lastConfirmedAt') or now),
                'supersedes': metadata.get('supersedes') or [],
                'status': metadata.get('status') or 'active',
                **metadata,
            }
        metadata['retentionScore'] = _memory_retention_score(metadata, now)
        tier = str(metadata.get('tier') or _default_memory_tier(memory_type))
        status = str(metadata.get('status') or 'active')
        confidence = max(0.0, min(1.0, float(metadata.get('confidence') or 0.5)))
        source = str(metadata.get('source') or '')
        evidence_kind = str(metadata.get('evidenceKind') or 'neutral')
        observed_count = max(1, int(metadata.get('observedCount') or 1))
        first_seen_at = int(metadata.get('firstSeenAt') or now)
        last_confirmed_at = int(metadata.get('lastConfirmedAt') or now)
        self.conn.execute(
            '''INSERT INTO project_memories
               (memory_id, project_id, memory_type, title, content, metadata, updated_at,
                tier, status, confidence, source, evidence_kind, observed_count, first_seen_at, last_confirmed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(memory_id) DO UPDATE SET
                   project_id=excluded.project_id, memory_type=excluded.memory_type,
                   title=excluded.title, content=excluded.content, metadata=excluded.metadata,
                   updated_at=excluded.updated_at, tier=excluded.tier, status=excluded.status,
                   confidence=excluded.confidence, source=excluded.source,
                   evidence_kind=excluded.evidence_kind, observed_count=excluded.observed_count,
                   first_seen_at=excluded.first_seen_at, last_confirmed_at=excluded.last_confirmed_at''',
            (mid, project_id, memory_type or 'research', title or '', content or '',
             json.dumps(metadata or {}, ensure_ascii=False), now, tier, status, confidence,
             source, evidence_kind, observed_count, first_seen_at, last_confirmed_at),
        )
        self.conn.commit()
        return self.get_project_memory(mid) or {}

    def get_project_memory(self, memory_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM project_memories WHERE memory_id=?', (memory_id,)).fetchone()
        return self._memory_row(dict(row)) if row else None

    @staticmethod
    def _memory_row(data: dict) -> dict:
        try:
            metadata = json.loads(data.get('metadata') or '{}')
        except Exception:
            metadata = {}
        metadata.update({
            'tier': data.get('tier') or metadata.get('tier') or 'episodic',
            'status': data.get('status') or metadata.get('status') or 'active',
            'confidence': float(data.get('confidence') if data.get('confidence') is not None else metadata.get('confidence') or 0.5),
            'source': data.get('source') or metadata.get('source') or '',
            'evidenceKind': data.get('evidence_kind') or metadata.get('evidenceKind') or 'neutral',
            'observedCount': int(data.get('observed_count') or metadata.get('observedCount') or 1),
            'firstSeenAt': int(data.get('first_seen_at') or metadata.get('firstSeenAt') or data.get('updated_at') or 0),
            'lastConfirmedAt': int(data.get('last_confirmed_at') or metadata.get('lastConfirmedAt') or data.get('updated_at') or 0),
        })
        metadata['retentionScore'] = _memory_retention_score(metadata)
        return {
            'memoryId': data.get('memory_id'), 'projectId': data.get('project_id'),
            'memoryType': data.get('memory_type'), 'title': data.get('title'),
            'content': data.get('content'), 'metadata': metadata, 'updatedAt': data.get('updated_at'),
        }

    def list_project_memories(self, project_id: str, memory_type: Optional[str] = None, limit: int = 20, source: Optional[str] = None, status: Optional[str] = None, evidence_kind: Optional[str] = None) -> list[dict]:
        fetch_limit = max(int(limit), 1000) if (source or status or evidence_kind) else int(limit)
        clauses = ['project_id = ?']
        params: list[Any] = [project_id]
        if memory_type:
            clauses.append('memory_type = ?')
            params.append(memory_type)
        rows = self.conn.execute(
            f'SELECT * FROM project_memories WHERE {" AND ".join(clauses)} ORDER BY updated_at DESC LIMIT ?',
            (*params, fetch_limit),
        ).fetchall()
        out = []
        now = int(time.time() * 1000)
        for row in rows:
            item = self._memory_row(dict(row))
            metadata = item['metadata']
            metadata['retentionScore'] = _memory_retention_score(metadata, now)
            if metadata.get('status') != 'superseded' and metadata['retentionScore'] < 0.15:
                metadata['status'] = metadata.get('status') or 'stale'
            if source:
                item_source = str(metadata.get('source') or '')
                if source == 'research':
                    if not item_source.startswith('research'):
                        continue
                elif item_source != source:
                    continue
            if status and metadata.get('status') != status:
                continue
            if evidence_kind and metadata.get('evidenceKind') != evidence_kind:
                continue
            out.append(item)
        out.sort(key=lambda item: (
            float((item.get('metadata') or {}).get('retentionScore') or 0),
            int(item.get('updatedAt') or 0),
        ), reverse=True)
        return out[:int(limit)]

    def update_project_memory_metadata(self, memory_id: str, updates: dict) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM project_memories WHERE memory_id = ?', (memory_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        try:
            metadata = json.loads(data.get('metadata') or '{}')
        except Exception:
            metadata = {}
        metadata.update(updates or {})
        metadata['retentionScore'] = _memory_retention_score(metadata)
        now = int(time.time() * 1000)
        self.conn.execute(
            '''UPDATE project_memories SET metadata=?, updated_at=?, tier=?, status=?, confidence=?,
               source=?, evidence_kind=?, observed_count=?, first_seen_at=?, last_confirmed_at=?
               WHERE memory_id=?''',
            (json.dumps(metadata, ensure_ascii=False), now,
             metadata.get('tier') or data.get('tier') or 'episodic',
             metadata.get('status') or data.get('status') or 'active',
             float(metadata.get('confidence') or data.get('confidence') or 0.5),
             metadata.get('source') or data.get('source') or '',
             metadata.get('evidenceKind') or data.get('evidence_kind') or 'neutral',
             int(metadata.get('observedCount') or data.get('observed_count') or 1),
             int(metadata.get('firstSeenAt') or data.get('first_seen_at') or now),
             int(metadata.get('lastConfirmedAt') or data.get('last_confirmed_at') or now),
             memory_id),
        )
        self.conn.commit()
        return self.get_project_memory(memory_id)

    def save_project_memory(self, project_id: str, memory_type: str, title: str, content: str, tier: str = 'explicit', metadata: Optional[dict] = None) -> dict:
        """Save a user-managed explicit memory. Always L1/explicit tier."""
        return self.upsert_project_memory(
            project_id, memory_type, title, content,
            metadata={'tier': tier, 'status': 'active', 'source': 'user', **dict(metadata or {})},
        )

    def add_memory_evidence(
        self, *, evidence_id: str, memory_id: str, project_id: str,
        session_id: str = '', turn_id: str = '', call_id: str = '', artifact_id: str = '',
        experiment_id: str = '', outcome: str = 'neutral', metadata: Optional[dict] = None,
    ) -> dict:
        now = int(time.time() * 1000)
        self.conn.execute(
            '''INSERT INTO memory_evidence
               (evidence_id, memory_id, project_id, session_id, turn_id, call_id, artifact_id,
                experiment_id, outcome, metadata, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(evidence_id) DO NOTHING''',
            (evidence_id, memory_id, project_id, session_id or '', turn_id or '', call_id or '',
             artifact_id or '', experiment_id or '', outcome or 'neutral',
             _json_dumps_safe(metadata or {}), now),
        )
        rows = self.conn.execute(
            'SELECT outcome FROM memory_evidence WHERE memory_id=?', (memory_id,),
        ).fetchall()
        outcomes = [str(row['outcome'] or 'neutral') for row in rows]
        count = len(outcomes)
        if 'user_confirmed' in outcomes:
            confidence = 0.95
        elif outcome == 'negative' or outcomes.count('negative') > outcomes.count('positive'):
            confidence = min(0.9, 0.58 + 0.08 * outcomes.count('negative'))
        else:
            confidence = min(0.92, 0.5 + 0.12 * outcomes.count('positive') + 0.03 * outcomes.count('neutral'))
        memory = self.get_project_memory(memory_id)
        meta = dict((memory or {}).get('metadata') or {})
        meta.update({'observedCount': max(1, count), 'confidence': round(confidence, 3), 'lastConfirmedAt': now})
        self.update_project_memory_metadata(memory_id, meta)
        return {'evidenceId': evidence_id, 'memoryId': memory_id, 'outcome': outcome, 'count': count}

    def list_memory_evidence(self, memory_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM memory_evidence WHERE memory_id=? ORDER BY created_at ASC', (memory_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def delete_project_memory(self, memory_id: str) -> bool:
        cursor = self.conn.execute('DELETE FROM project_memories WHERE memory_id = ?', (memory_id,))
        changed = cursor.rowcount > 0
        if changed:
            self.conn.commit()
        return changed

    # ─── Research Runs / Arbor-style Idea Tree ───

    def save_research_run(self, run: dict) -> dict:
        now = int(time.time() * 1000)
        run_id = str(run.get('runId') or run.get('run_id') or uuid.uuid4())
        created_at = int(run.get('createdAt') or run.get('created_at') or now)
        metadata = run.get('metadata') or {}
        self.conn.execute(
            '''INSERT OR REPLACE INTO research_runs
               (run_id, project_id, session_id, structure_id, title, objective, metric, mode, budget,
                validation_policy, status, best_node_id, metadata, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                run_id,
                run.get('projectId') or run.get('project_id') or 'default',
                run.get('sessionId') or run.get('session_id') or '',
                run.get('structureId') or run.get('structure_id') or '',
                run.get('title') or '',
                run.get('objective') or '',
                run.get('metric') or '',
                run.get('mode') or 'smoke',
                json.dumps(run.get('budget') or {}, ensure_ascii=False),
                json.dumps(run.get('validationPolicy') or run.get('validation_policy') or {}, ensure_ascii=False),
                run.get('status') or 'active',
                run.get('bestNodeId') or run.get('best_node_id') or '',
                metadata if isinstance(metadata, str) else json.dumps(metadata, ensure_ascii=False),
                created_at,
                now,
            ),
        )
        self.conn.commit()
        return self.get_research_run(run_id) or {'runId': run_id}

    def get_research_run(self, run_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM research_runs WHERE run_id = ?', (run_id,)).fetchone()
        if not row:
            return None
        return _research_run_from_row(dict(row))

    def list_research_runs(self, project_id: str, limit: int = 20) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM research_runs WHERE project_id = ? ORDER BY updated_at DESC LIMIT ?',
            (project_id, int(limit)),
        ).fetchall()
        return [_research_run_from_row(dict(row)) for row in rows]

    def save_research_node(self, node: dict) -> dict:
        now = int(time.time() * 1000)
        node_id = str(node.get('nodeId') or node.get('node_id') or uuid.uuid4())
        created_at = int(node.get('createdAt') or node.get('created_at') or now)
        self.conn.execute(
            '''INSERT OR REPLACE INTO research_idea_nodes
               (node_id, run_id, project_id, parent_id, title, mechanism, hypothesis, observable, conflicts,
                status, score, evidence, artifact_ids, memory_ids, metadata, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                node_id,
                node.get('runId') or node.get('run_id'),
                node.get('projectId') or node.get('project_id') or 'default',
                node.get('parentId') or node.get('parent_id') or '',
                node.get('title') or '',
                node.get('mechanism') or '',
                node.get('hypothesis') or '',
                node.get('observable') or '',
                node.get('conflicts') or '',
                node.get('status') or 'pending',
                float(node.get('score') or 0),
                json.dumps(node.get('evidence') or {}, ensure_ascii=False),
                json.dumps(node.get('artifactIds') or node.get('artifact_ids') or [], ensure_ascii=False),
                json.dumps(node.get('memoryIds') or node.get('memory_ids') or [], ensure_ascii=False),
                json.dumps(node.get('metadata') or {}, ensure_ascii=False),
                created_at,
                now,
            ),
        )
        self.conn.commit()
        return self.get_research_node(node_id) or {'nodeId': node_id}

    def get_research_node(self, node_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM research_idea_nodes WHERE node_id = ?', (node_id,)).fetchone()
        if not row:
            return None
        return _research_node_from_row(dict(row))

    def list_research_nodes(self, run_id: str) -> list[dict]:
        rows = self.conn.execute(
            'SELECT * FROM research_idea_nodes WHERE run_id = ? ORDER BY created_at ASC',
            (run_id,),
        ).fetchall()
        return [_research_node_from_row(dict(row)) for row in rows]

    def save_research_experiment(self, experiment: dict) -> dict:
        now = int(time.time() * 1000)
        experiment_id = str(experiment.get('experimentId') or experiment.get('experiment_id') or uuid.uuid4())
        created_at = int(experiment.get('createdAt') or experiment.get('created_at') or now)
        self.conn.execute(
            '''INSERT OR REPLACE INTO research_experiments
               (experiment_id, run_id, node_id, project_id, status, tool_calls, metrics,
                artifact_ids, insight, error, metadata, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                experiment_id,
                experiment.get('runId') or experiment.get('run_id'),
                experiment.get('nodeId') or experiment.get('node_id'),
                experiment.get('projectId') or experiment.get('project_id') or 'default',
                experiment.get('status') or 'pending',
                json.dumps(experiment.get('toolCalls') or experiment.get('tool_calls') or [], ensure_ascii=False),
                json.dumps(experiment.get('metrics') or {}, ensure_ascii=False),
                json.dumps(experiment.get('artifactIds') or experiment.get('artifact_ids') or [], ensure_ascii=False),
                experiment.get('insight') or '',
                experiment.get('error') or '',
                json.dumps(experiment.get('metadata') or {}, ensure_ascii=False),
                created_at,
                now,
            ),
        )
        self.conn.commit()
        return self.get_research_experiment(experiment_id) or {'experimentId': experiment_id}

    def get_research_experiment(self, experiment_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM research_experiments WHERE experiment_id = ?', (experiment_id,)).fetchone()
        if not row:
            return None
        return _research_experiment_from_row(dict(row))

    def list_research_experiments(self, run_id: str, node_id: Optional[str] = None) -> list[dict]:
        if node_id:
            rows = self.conn.execute(
                'SELECT * FROM research_experiments WHERE run_id = ? AND node_id = ? ORDER BY created_at ASC',
                (run_id, node_id),
            ).fetchall()
        else:
            rows = self.conn.execute(
                'SELECT * FROM research_experiments WHERE run_id = ? ORDER BY created_at ASC',
                (run_id,),
            ).fetchall()
        return [_research_experiment_from_row(dict(row)) for row in rows]

    # ─── Literature / Compute Recipes ───

    def save_literature_item(self, item: dict) -> dict:
        now = int(time.time() * 1000)
        literature_id = str(item.get('literature_id') or item.get('literatureId') or uuid.uuid4())
        created_at = int(item.get('created_at') or item.get('createdAt') or now)
        metadata = item.get('metadata') or {}
        self.conn.execute(
            '''INSERT OR REPLACE INTO literature_items
               (literature_id, project_id, filename, title, path, text_excerpt, text_path, status, metadata, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                literature_id,
                item.get('project_id') or item.get('projectId') or 'default',
                item.get('filename') or '',
                item.get('title') or '',
                item.get('path') or '',
                item.get('text_excerpt') or item.get('textExcerpt') or '',
                item.get('text_path') or item.get('textPath') or '',
                item.get('status') or 'imported',
                metadata if isinstance(metadata, str) else json.dumps(metadata, ensure_ascii=False),
                created_at,
                int(item.get('updated_at') or item.get('updatedAt') or now),
            ),
        )
        self.conn.commit()
        return self.get_literature_item(literature_id) or {'literatureId': literature_id}

    def get_literature_item(self, literature_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM literature_items WHERE literature_id = ?', (literature_id,)).fetchone()
        return self._literature_row(row) if row else None

    def list_literature_items(self, project_id: str) -> list[dict]:
        rows = self.conn.execute('SELECT * FROM literature_items WHERE project_id = ? ORDER BY updated_at DESC', (project_id,)).fetchall()
        return [self._literature_row(row) for row in rows]

    def save_compute_recipe(self, recipe: dict) -> dict:
        now = int(time.time() * 1000)
        recipe_id = str(recipe.get('recipe_id') or recipe.get('recipeId') or uuid.uuid4())
        created_at = int(recipe.get('created_at') or recipe.get('createdAt') or now)
        self.conn.execute(
            '''INSERT OR REPLACE INTO compute_recipes
               (recipe_id, project_id, literature_id, name, workflow_type, parameters, missing_fields, citations, confidence, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                recipe_id,
                recipe.get('project_id') or recipe.get('projectId') or 'default',
                recipe.get('literature_id') or recipe.get('literatureId') or '',
                recipe.get('name') or '',
                recipe.get('workflow_type') or recipe.get('workflowType') or '',
                json.dumps(recipe.get('parameters') or {}, ensure_ascii=False),
                json.dumps(recipe.get('missing_fields') or recipe.get('missingFields') or [], ensure_ascii=False),
                json.dumps(recipe.get('citations') or [], ensure_ascii=False),
                float(recipe.get('confidence') or 0),
                recipe.get('status') or 'draft',
                created_at,
                int(recipe.get('updated_at') or recipe.get('updatedAt') or now),
            ),
        )
        self.conn.commit()
        return self.get_compute_recipe(recipe_id) or {'recipeId': recipe_id}

    def get_compute_recipe(self, recipe_id: str) -> Optional[dict]:
        row = self.conn.execute('SELECT * FROM compute_recipes WHERE recipe_id = ?', (recipe_id,)).fetchone()
        return self._recipe_row(row) if row else None

    def list_compute_recipes(self, project_id: str) -> list[dict]:
        rows = self.conn.execute('SELECT * FROM compute_recipes WHERE project_id = ? ORDER BY updated_at DESC', (project_id,)).fetchall()
        return [self._recipe_row(row) for row in rows]

    def _literature_row(self, row: sqlite3.Row) -> dict:
        data = dict(row)
        try:
            metadata = json.loads(data.get('metadata') or '{}')
        except Exception:
            metadata = {}
        return {
            'literatureId': data.get('literature_id'),
            'projectId': data.get('project_id'),
            'filename': data.get('filename'),
            'title': data.get('title'),
            'path': data.get('path'),
            'textExcerpt': data.get('text_excerpt'),
            'textPath': data.get('text_path'),
            'status': data.get('status'),
            'metadata': metadata,
            'createdAt': data.get('created_at'),
            'updatedAt': data.get('updated_at'),
        }

    def _recipe_row(self, row: sqlite3.Row) -> dict:
        data = dict(row)
        def parse(value, fallback):
            try:
                return json.loads(value or '')
            except Exception:
                return fallback
        return {
            'recipeId': data.get('recipe_id'),
            'projectId': data.get('project_id'),
            'literatureId': data.get('literature_id'),
            'name': data.get('name'),
            'workflowType': data.get('workflow_type'),
            'parameters': parse(data.get('parameters'), {}),
            'missingFields': parse(data.get('missing_fields'), []),
            'citations': parse(data.get('citations'), []),
            'confidence': data.get('confidence'),
            'status': data.get('status'),
            'createdAt': data.get('created_at'),
            'updatedAt': data.get('updated_at'),
        }


def _json_field(value: Any, fallback: Any) -> Any:
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value or '')
    except Exception:
        return fallback


def _research_run_from_row(data: dict) -> dict:
    return {
        'runId': data.get('run_id'),
        'projectId': data.get('project_id'),
        'sessionId': data.get('session_id'),
        'structureId': data.get('structure_id'),
        'title': data.get('title'),
        'objective': data.get('objective'),
        'metric': data.get('metric'),
        'mode': data.get('mode'),
        'budget': _json_field(data.get('budget'), {}),
        'validationPolicy': _json_field(data.get('validation_policy'), {}),
        'status': data.get('status'),
        'bestNodeId': data.get('best_node_id'),
        'metadata': _json_field(data.get('metadata'), {}),
        'createdAt': data.get('created_at'),
        'updatedAt': data.get('updated_at'),
    }


def _research_node_from_row(data: dict) -> dict:
    return {
        'nodeId': data.get('node_id'),
        'runId': data.get('run_id'),
        'projectId': data.get('project_id'),
        'parentId': data.get('parent_id') or '',
        'title': data.get('title'),
        'mechanism': data.get('mechanism'),
        'hypothesis': data.get('hypothesis'),
        'observable': data.get('observable'),
        'conflicts': data.get('conflicts'),
        'status': data.get('status'),
        'score': data.get('score'),
        'evidence': _json_field(data.get('evidence'), {}),
        'artifactIds': _json_field(data.get('artifact_ids'), []),
        'memoryIds': _json_field(data.get('memory_ids'), []),
        'metadata': _json_field(data.get('metadata'), {}),
        'createdAt': data.get('created_at'),
        'updatedAt': data.get('updated_at'),
    }


def _research_experiment_from_row(data: dict) -> dict:
    return {
        'experimentId': data.get('experiment_id'),
        'runId': data.get('run_id'),
        'nodeId': data.get('node_id'),
        'projectId': data.get('project_id'),
        'status': data.get('status'),
        'toolCalls': _json_field(data.get('tool_calls'), []),
        'metrics': _json_field(data.get('metrics'), {}),
        'artifactIds': _json_field(data.get('artifact_ids'), []),
        'insight': data.get('insight'),
        'error': data.get('error'),
        'metadata': _json_field(data.get('metadata'), {}),
        'createdAt': data.get('created_at'),
        'updatedAt': data.get('updated_at'),
    }


# Singleton getter
def get_db() -> UraniaDB:
    return UraniaDB()
