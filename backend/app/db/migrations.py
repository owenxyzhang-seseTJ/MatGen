"""Transactional schema migrations for the MatGen database."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path


LATEST_SCHEMA_VERSION = 3


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {str(row[1]) for row in conn.execute(f'PRAGMA table_info({table})').fetchall()}


def _add_column(conn: sqlite3.Connection, table: str, definition: str) -> None:
    name = definition.split()[0]
    if name not in _columns(conn, table):
        conn.execute(f'ALTER TABLE {table} ADD COLUMN {definition}')


def _migration_1(conn: sqlite3.Connection) -> None:
    """Add persisted turns, replayable events, and a strict tool-call state machine."""
    conn.execute('''CREATE TABLE IF NOT EXISTS agent_turns (
            turn_id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            project_id TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'running',
            request TEXT NOT NULL DEFAULT '{}',
            stop_reason TEXT NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
        )''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_agent_turns_session ON agent_turns(session_id, created_at)')
    for definition in (
        "turn_id TEXT DEFAULT ''",
        "project_id TEXT DEFAULT ''",
        "confirmation_expires_at INTEGER",
        "approved_at INTEGER",
        "resolved_at INTEGER",
        "attempt_count INTEGER NOT NULL DEFAULT 0",
    ):
        _add_column(conn, 'tool_calls', definition)
    _add_column(conn, 'agent_events', "turn_id TEXT DEFAULT ''")
    _add_column(conn, 'agent_events', 'sequence INTEGER NOT NULL DEFAULT 0')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_agent_events_turn_sequence ON agent_events(session_id, turn_id, sequence)')

    # Migrate durable confirmations into tool_calls. Existing rows are updated,
    # never replaced, so completed calls and artifact foreign keys survive.
    if _columns(conn, 'pending_confirmations'):
        rows = conn.execute('SELECT * FROM pending_confirmations').fetchall()
        for row in rows:
            item = dict(row)
            conn.execute(
                '''INSERT INTO tool_calls
                   (call_id, session_id, tool_name, params, status, risk_level,
                    requires_confirmation, started_at, completed_at, confirmation_expires_at)
                   VALUES (?, ?, ?, ?, 'waiting_confirmation', ?, 1, ?, NULL, ?)
                   ON CONFLICT(call_id) DO UPDATE SET
                       status = CASE WHEN tool_calls.status IN ('planned', 'pending', 'waiting_confirmation')
                                     THEN 'waiting_confirmation' ELSE tool_calls.status END,
                       confirmation_expires_at = excluded.confirmation_expires_at,
                       requires_confirmation = 1''',
                (
                    item.get('call_id'), item.get('session_id'), item.get('tool_name'),
                    item.get('params') or '{}', item.get('risk_level') or 'medium',
                    item.get('created_at') or int(time.time() * 1000), item.get('expires_at'),
                ),
            )


def _migration_2(conn: sqlite3.Connection) -> None:
    """Normalize memory lifecycle fields and add an immutable evidence ledger."""
    for definition in (
        "tier TEXT NOT NULL DEFAULT 'episodic'",
        "status TEXT NOT NULL DEFAULT 'active'",
        'confidence REAL NOT NULL DEFAULT 0.5',
        "source TEXT NOT NULL DEFAULT ''",
        "evidence_kind TEXT NOT NULL DEFAULT 'neutral'",
        'observed_count INTEGER NOT NULL DEFAULT 1',
        'first_seen_at INTEGER NOT NULL DEFAULT 0',
        'last_confirmed_at INTEGER NOT NULL DEFAULT 0',
    ):
        _add_column(conn, 'project_memories', definition)
    conn.execute('''CREATE TABLE IF NOT EXISTS memory_evidence (
            evidence_id TEXT PRIMARY KEY,
            memory_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            session_id TEXT NOT NULL DEFAULT '',
            turn_id TEXT NOT NULL DEFAULT '',
            call_id TEXT NOT NULL DEFAULT '',
            artifact_id TEXT NOT NULL DEFAULT '',
            experiment_id TEXT NOT NULL DEFAULT '',
            outcome TEXT NOT NULL DEFAULT 'neutral',
            metadata TEXT NOT NULL DEFAULT '{}',
            created_at INTEGER NOT NULL,
            FOREIGN KEY (memory_id) REFERENCES project_memories(memory_id)
        )''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memory_evidence_memory ON memory_evidence(memory_id, created_at)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memory_evidence_project ON memory_evidence(project_id, created_at)')
    rows = conn.execute('SELECT memory_id, metadata, updated_at FROM project_memories').fetchall()
    for row in rows:
        item = dict(row)
        try:
            meta = json.loads(item.get('metadata') or '{}')
        except Exception:
            meta = {}
        now = int(item.get('updated_at') or time.time() * 1000)
        conn.execute(
            '''UPDATE project_memories SET tier=?, status=?, confidence=?, source=?, evidence_kind=?,
               observed_count=?, first_seen_at=?, last_confirmed_at=? WHERE memory_id=?''',
            (
                meta.get('tier') or 'episodic', meta.get('status') or 'active',
                float(meta.get('confidence') or 0.5), str(meta.get('source') or ''),
                str(meta.get('evidenceKind') or 'neutral'), int(meta.get('observedCount') or 1),
                int(meta.get('firstSeenAt') or now), int(meta.get('lastConfirmedAt') or now),
                item.get('memory_id'),
            ),
        )


def _migration_3(conn: sqlite3.Connection) -> None:
    """Enforce one active turn per session and unique replay order."""
    duplicates = conn.execute(
        '''SELECT session_id FROM agent_turns WHERE status IN ('running', 'waiting_confirmation')
           GROUP BY session_id HAVING COUNT(*) > 1'''
    ).fetchall()
    for row in duplicates:
        session_id = row[0]
        keep = conn.execute(
            '''SELECT turn_id FROM agent_turns WHERE session_id=?
               AND status IN ('running', 'waiting_confirmation') ORDER BY updated_at DESC LIMIT 1''',
            (session_id,),
        ).fetchone()[0]
        conn.execute(
            '''UPDATE agent_turns SET status='failed', stop_reason='superseded_during_migration'
               WHERE session_id=? AND turn_id!=? AND status IN ('running', 'waiting_confirmation')''',
            (session_id, keep),
        )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_agent_turns_one_active ON agent_turns(session_id) WHERE status IN ('running', 'waiting_confirmation')"
    )
    conn.execute(
        'CREATE UNIQUE INDEX IF NOT EXISTS idx_agent_events_sequence_unique ON agent_events(session_id, turn_id, sequence) WHERE sequence > 0'
    )
    conn.execute('CREATE INDEX IF NOT EXISTS idx_tool_calls_turn ON tool_calls(session_id, turn_id, started_at)')


MIGRATIONS = {1: _migration_1, 2: _migration_2, 3: _migration_3}


def apply_migrations(conn: sqlite3.Connection, db_path: str) -> int:
    conn.execute('''CREATE TABLE IF NOT EXISTS schema_migrations (
        version INTEGER PRIMARY KEY, applied_at INTEGER NOT NULL
    )''')
    applied = {int(row[0]) for row in conn.execute('SELECT version FROM schema_migrations').fetchall()}
    pending = [version for version in sorted(MIGRATIONS) if version not in applied]
    if not pending:
        return max(applied, default=0)

    path = Path(db_path)
    if path.exists() and path.stat().st_size:
        backup = path.with_suffix(path.suffix + f'.pre-v{pending[-1]}.bak')
        if not backup.exists():
            backup_conn = sqlite3.connect(str(backup))
            try:
                conn.backup(backup_conn)
            finally:
                backup_conn.close()

    for version in pending:
        try:
            conn.execute('BEGIN IMMEDIATE')
            MIGRATIONS[version](conn)
            conn.execute(
                'INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)',
                (version, int(time.time() * 1000)),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return pending[-1]
