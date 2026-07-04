"""Skill provider — merges built-in skills with custom skills from the DB.

Called by agent_skills.py to get the full skill list including user-created skills.
"""
from __future__ import annotations

import json
from typing import Any

from ..db import get_db


def get_custom_skills() -> dict[str, dict]:
    """Load custom skills from the database as plain dicts."""
    skills: dict[str, dict] = {}
    try:
        with get_db() as db:
            rows = db.conn.execute(
                "SELECT name, slash, description, tool_names, instructions, keywords FROM custom_skills"
            ).fetchall()
            for row in rows:
                d = dict(row)
                name = d.get("name", "")
                if not name:
                    continue
                skills[name] = {
                    "name": name,
                    "slash": d.get("slash", f"/{name}"),
                    "description": d.get("description", ""),
                    "tool_names": tuple(json.loads(d.get("tool_names") or "[]")),
                    "instructions": d.get("instructions", ""),
                    "keywords": tuple(json.loads(d.get("keywords") or "[]")),
                }
    except Exception:
        pass  # Table may not exist yet
    return skills
