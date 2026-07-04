"""Literature and recipe tools for the agent harness."""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from . import BaseTool, RiskInfo, ToolResult
from ..db import get_db
from ..services.literature_recipes import extract_recipe_from_text, recipe_application_draft, save_literature_pdf


class AskClarificationTool(BaseTool):
    name = 'ask_clarification'
    description = 'Ask the user a concise clarification question when required parameters are missing or ambiguous.'
    schema_ = {
        'type': 'object',
        'properties': {
            'question': {'type': 'string', 'description': 'The exact clarification question to show the user.'},
            'missing_fields': {'type': 'array', 'items': {'type': 'string'}},
            'options': {'type': 'array', 'items': {'type': 'string'}},
            'context': {'type': 'object'},
        },
        'required': ['question'],
    }

    async def execute(self, params: dict) -> ToolResult:
        return ToolResult(data={
            'status': 'needs_clarification',
            'question': params.get('question') or 'Please clarify the missing parameters.',
            'missing_fields': params.get('missing_fields') or [],
            'options': params.get('options') or [],
            'context': params.get('context') or {},
        })


class ImportLiteraturePDFTool(BaseTool):
    name = 'import_literature_pdf'
    description = 'Import a local PDF paper, extract text, and register it as project literature.'
    schema_ = {
        'type': 'object',
        'properties': {
            'path': {'type': 'string', 'description': 'Absolute local path to a PDF file.'},
            'filename': {'type': 'string'},
            'project_id': {'type': 'string'},
        },
        'required': ['path'],
    }

    async def execute(self, params: dict) -> ToolResult:
        data_dir = Path(os.environ.get('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data'))
        item = save_literature_pdf(
            project_id=params.get('project_id') or params.get('projectId') or 'default',
            source_path=params['path'],
            filename=params.get('filename'),
            data_dir=data_dir,
        )
        return ToolResult(data=item, artifact={
            'id': str(uuid.uuid4()),
            'name': f"{item.get('title') or item.get('filename')}.literature.json",
            'type': 'literature',
            'size': len(json.dumps(item, ensure_ascii=False).encode()),
            'path': item.get('path'),
            'modifiedAt': item.get('updatedAt'),
            'content': json.dumps(item, ensure_ascii=False, indent=2),
        })


class ExtractComputeRecipeTool(BaseTool):
    name = 'extract_compute_recipe'
    description = 'Extract RASPA/VASP computational parameters from imported literature text and save a compute recipe.'
    schema_ = {
        'type': 'object',
        'properties': {
            'literature_id': {'type': 'string'},
            'text': {'type': 'string', 'description': 'Optional raw text when no literature_id is available.'},
            'project_id': {'type': 'string'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('project_id') or params.get('projectId') or 'default'
        literature_id = params.get('literature_id') or params.get('literatureId') or ''
        text = params.get('text') or ''
        if literature_id:
            with get_db() as db:
                item = db.get_literature_item(literature_id)
            if not item:
                raise RuntimeError(f'Literature item not found: {literature_id}')
            text_path = item.get('textPath')
            if text_path and Path(text_path).exists():
                text = Path(text_path).read_text(encoding='utf-8', errors='replace')
            else:
                text = item.get('textExcerpt') or ''
            project_id = item.get('projectId') or project_id
        if not text.strip():
            raise RuntimeError('No literature text available for parameter extraction')
        recipe = extract_recipe_from_text(project_id=project_id, text=text, literature_id=literature_id)
        return ToolResult(data=recipe, artifact={
            'id': str(uuid.uuid4()),
            'name': f"{recipe.get('name') or recipe.get('recipeId')}.recipe.json",
            'type': 'compute_recipe',
            'size': len(json.dumps(recipe, ensure_ascii=False).encode()),
            'path': f"/projects/{project_id}/recipes/{recipe.get('recipeId')}.json",
            'modifiedAt': recipe.get('updatedAt'),
            'content': json.dumps(recipe, ensure_ascii=False, indent=2),
        })


class ApplyComputeRecipeTool(BaseTool):
    name = 'apply_compute_recipe'
    description = 'Apply a saved compute recipe to draft a MatGen workflow. Does not run real simulations.'
    schema_ = {
        'type': 'object',
        'properties': {
            'recipe_id': {'type': 'string'},
            'project_id': {'type': 'string'},
            'structure_id': {'type': 'string'},
        },
        'required': ['recipe_id'],
    }

    async def execute(self, params: dict) -> ToolResult:
        recipe_id = params.get('recipe_id') or params.get('recipeId')
        with get_db() as db:
            recipe = db.get_compute_recipe(recipe_id)
        if not recipe:
            raise RuntimeError(f'Compute recipe not found: {recipe_id}')
        return ToolResult(data=recipe_application_draft(recipe, params))
