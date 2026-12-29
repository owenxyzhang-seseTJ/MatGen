"""Skill provider — merges built-in skills with custom skills from the DB.

Called by agent_skills.py to get the full skill list including user-created skills.
"""
from __future__ import annotations

import json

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


def skill_inventory(*, allow_partial: bool = False) -> dict:
    """List skills in display order. The settings page can still show built-ins during setup."""
    from .agent_skills import SKILLS

    skills = [
        {"name": name, "slash": item.slash, "description": item.description,
         "tool_count": len(item.tool_names), "type": "builtin"}
        for name, item in SKILLS.items()
    ]
    count = len(skills)
    try:
        with get_db() as db:
            rows = db.conn.execute(
                "SELECT name, slash, description, tool_names FROM custom_skills ORDER BY created_at ASC"
            )
            for row in rows:
                item = dict(row)
                tools = json.loads(item.pop("tool_names") or "[]")
                skills.append({**item, "tool_count": len(tools) if isinstance(tools, list) else 0, "type": "custom"})
    except Exception:
        if not allow_partial:
            raise
    return {"total": len(skills), "builtin_count": count, "custom_count": len(skills) - count, "skills": skills}
