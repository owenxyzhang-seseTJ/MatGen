"""Skill management tools for the MatGen agent harness.

Users can create, update, list, and delete custom skills via the agent.
Custom skills are stored in the database and merged with built-in skills
at runtime by the skill provider.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

from . import BaseTool, RiskInfo, ToolResult
from ..db import get_db


class CreateSkillTool(BaseTool):
    name = "create_skill"
    description = "Create a custom agent skill. Skills define domain-specific capabilities with tool sets, instructions, and keyword matching for automatic activation."
    schema_ = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Unique skill name (e.g., my_job_search)"},
            "slash": {"type": "string", "description": "Slash command to activate (e.g., /job)"},
            "description": {"type": "string", "description": "Short description of what this skill does"},
            "tool_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Tool names this skill can use",
            },
            "instructions": {"type": "string", "description": "Instructions for the agent when this skill is active"},
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords for automatic skill detection",
            },
        },
        "required": ["name", "description", "tool_names", "instructions"],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo("safe", False, f"Create custom skill: {params.get('name', '')}")

    async def execute(self, params: dict) -> ToolResult:
        name = params.get("name", "").strip()
        if not name:
            raise ValueError("Skill name is required")
        if not name.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Skill name must contain only letters, numbers, underscores, and hyphens")

        slash = params.get("slash") or f"/{name}"
        description = params.get("description", "")
        tool_names = params.get("toolNames") or params.get("tool_names") or []
        instructions = params.get("instructions", "")
        keywords = params.get("keywords") or params.get("keywords") or []

        with get_db() as db:
            db.conn.execute(
                """INSERT OR REPLACE INTO custom_skills
                   (skill_id, name, slash, description, tool_names, instructions, keywords, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    f"skill-{uuid.uuid4().hex[:8]}",
                    name, slash, description,
                    json.dumps(tool_names, ensure_ascii=False),
                    instructions,
                    json.dumps(keywords, ensure_ascii=False),
                    __import__("time").time(),
                    __import__("time").time(),
                ),
            )
            db.conn.commit()

        return ToolResult(data={
            "status": "created",
            "name": name,
            "slash": slash,
            "tool_count": len(tool_names),
        })


class UpdateSkillTool(BaseTool):
    name = "update_skill"
    description = "Update an existing custom skill's properties. Provide only the fields you want to change."
    schema_ = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Name of the skill to update"},
            "description": {"type": "string"},
            "tool_names": {"type": "array", "items": {"type": "string"}},
            "instructions": {"type": "string"},
            "keywords": {"type": "array", "items": {"type": "string"}},
            "slash": {"type": "string"},
        },
        "required": ["name"],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo("safe", False, f"Update custom skill: {params.get('name', '')}")

    async def execute(self, params: dict) -> ToolResult:
        name = params.get("name", "").strip()
        with get_db() as db:
            row = db.conn.execute(
                "SELECT * FROM custom_skills WHERE name = ?", (name,)
            ).fetchone()
            if not row:
                raise ValueError(f'Skill "{name}" not found')
            existing = dict(row)
            existing["tool_names"] = json.loads(existing.get("tool_names") or "[]")
            existing["keywords"] = json.loads(existing.get("keywords") or "[]")

            updates = {
                "description": params.get("description", existing["description"]),
                "tool_names": json.dumps(
                    params.get("toolNames") or params.get("tool_names") or existing["tool_names"],
                    ensure_ascii=False,
                ),
                "instructions": params.get("instructions", existing["instructions"]),
                "keywords": json.dumps(
                    params.get("keywords") or params.get("keywords") or existing["keywords"],
                    ensure_ascii=False,
                ),
                "slash": params.get("slash") or existing.get("slash", f"/{name}"),
                "updated_at": __import__("time").time(),
            }
            db.conn.execute(
                """UPDATE custom_skills SET
                   description=?, tool_names=?, instructions=?, keywords=?, slash=?, updated_at=?
                   WHERE name=?""",
                (updates["description"], updates["tool_names"], updates["instructions"],
                 updates["keywords"], updates["slash"], updates["updated_at"], name),
            )
            db.conn.commit()

        return ToolResult(data={"status": "updated", "name": name})


class ListSkillsTool(BaseTool):
    name = "list_skills"
    description = "List all available agent skills, both built-in and custom. Shows name, slash command, and description."
    schema_ = {"type": "object", "properties": {}}

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo("safe", False, "List agent skills")

    async def execute(self, params: dict) -> ToolResult:
        # Get built-in skills
        from ..services.agent_skills import SKILLS
        builtin = []
        for name, skill in SKILLS.items():
            builtin.append({
                "name": name,
                "slash": skill.slash,
                "description": skill.description,
                "tool_count": len(skill.tool_names),
                "type": "builtin",
            })

        # Get custom skills
        custom = []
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

        return ToolResult(data={
            "total": len(builtin) + len(custom),
            "builtin_count": len(builtin),
            "custom_count": len(custom),
            "skills": builtin + custom,
        })


class DeleteSkillTool(BaseTool):
    name = "delete_skill"
    description = "Delete a custom skill by name. Built-in skills cannot be deleted."
    schema_ = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
        },
        "required": ["name"],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo("medium", True, f"Delete custom skill: {params.get('name', '')}")

    async def execute(self, params: dict) -> ToolResult:
        name = params.get("name", "").strip()
        with get_db() as db:
            db.conn.execute("DELETE FROM custom_skills WHERE name = ?", (name,))
            db.conn.commit()
        return ToolResult(data={"status": "deleted", "name": name})
