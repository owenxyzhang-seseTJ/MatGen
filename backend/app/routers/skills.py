"""API routes for skill management (list built-in + custom skills)."""
from __future__ import annotations

import json
import time
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..db import get_db
from ..services.agent_skills import SKILLS

router = APIRouter()


class CreateSkillRequest(BaseModel):
    name: str
    slash: str = ""
    description: str = ""
    toolNames: list[str] = []
    instructions: str = ""
    keywords: list[str] = []


@router.get("/api/skills")
async def list_skills():
    """List all skills — built-in + custom."""
    builtin = []
    for name, skill in SKILLS.items():
        builtin.append({
            "name": name,
            "slash": skill.slash,
            "description": skill.description,
            "tool_count": len(skill.tool_names),
            "type": "builtin",
        })

    custom = []
    try:
        with get_db() as db:
            rows = db.conn.execute(
                "SELECT name, slash, description, tool_names FROM custom_skills ORDER BY created_at ASC"
            ).fetchall()
            for row in rows:
                d = dict(row)
                tool_names = json.loads(d.get("tool_names") or "[]")
                custom.append({
                    "name": d["name"],
                    "slash": d.get("slash", f"/{d['name']}"),
                    "description": d.get("description", ""),
                    "tool_count": len(tool_names) if isinstance(tool_names, list) else 0,
                    "type": "custom",
                })
    except Exception:
        pass

    return {
        "total": len(builtin) + len(custom),
        "builtin_count": len(builtin),
        "custom_count": len(custom),
        "skills": builtin + custom,
    }


@router.post("/api/skills")
async def create_skill(req: CreateSkillRequest):
    """Create a custom skill."""
    name = req.name.strip()
    if not name:
        raise HTTPException(400, "Skill name is required")
    found = False
    try:
        with get_db() as db:
            row = db.conn.execute("SELECT name FROM custom_skills WHERE name = ?", (name,)).fetchone()
            if row:
                found = True
    except Exception:
        pass
    if found:
        raise HTTPException(409, f'Skill "{name}" already exists')

    try:
        with get_db() as db:
            db.conn.execute(
                """INSERT INTO custom_skills
                   (skill_id, name, slash, description, tool_names, instructions, keywords, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    f"skill-{uuid.uuid4().hex[:8]}",
                    name,
                    req.slash or f"/{name}",
                    req.description,
                    json.dumps(req.toolNames, ensure_ascii=False),
                    req.instructions,
                    json.dumps(req.keywords, ensure_ascii=False),
                    time.time(),
                    time.time(),
                ),
            )
            db.conn.commit()
        return {"ok": True, "name": name}
    except Exception as exc:
        raise HTTPException(500, f"Failed to create skill: {exc}")


@router.delete("/api/skills/{name}")
async def delete_skill(name: str):
    """Delete a custom skill."""
    try:
        with get_db() as db:
            db.conn.execute("DELETE FROM custom_skills WHERE name = ?", (name,))
            db.conn.commit()
        return {"ok": True, "name": name}
    except Exception as exc:
        raise HTTPException(500, f"Failed to delete skill: {exc}")
