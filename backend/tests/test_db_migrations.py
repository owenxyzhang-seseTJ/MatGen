from __future__ import annotations

import sqlite3

from app.db import get_db, init_db


def test_numbered_migrations_are_backed_up_and_idempotent(tmp_path):
    db_path = tmp_path / 'legacy.db'
    conn = sqlite3.connect(db_path)
    conn.execute('CREATE TABLE legacy_marker(value TEXT)')
    conn.execute('INSERT INTO legacy_marker(value) VALUES ("keep")')
    conn.commit()
    conn.close()

    init_db(str(db_path))
    backup = tmp_path / 'legacy.db.pre-v3.bak'
    assert backup.exists()

    with get_db() as db:
        versions = [row[0] for row in db.conn.execute('SELECT version FROM schema_migrations ORDER BY version')]
        marker = db.conn.execute('SELECT value FROM legacy_marker').fetchone()[0]
        memory_columns = {row[1] for row in db.conn.execute('PRAGMA table_info(project_memories)')}
    assert versions == [1, 2, 3]
    assert marker == 'keep'
    assert {'tier', 'status', 'confidence', 'source', 'evidence_kind'} <= memory_columns

    # A second startup performs no migration and does not create another backup.
    init_db(str(db_path))
    assert list(tmp_path.glob('legacy.db.pre-v*.bak')) == [backup]
