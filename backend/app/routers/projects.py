"""Project, workflow, literature, recipe, and memory routes."""
from __future__ import annotations

import logging
import time
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from starlette.requests import Request

from ..db import get_db
from ..services.serializers import frontend_project, frontend_structure, strip_structure_source_text
from .state import get_state
from ..services.plan_runtime import PlanRuntime
from ..services.agent_suggestions import generate_suggestions

logger = logging.getLogger('urania.backend')
router = APIRouter()


def _ensure_project(db, project_id: str, name: str | None = None) -> None:
    """Create a lightweight project row when UI state references a new id."""
    if db.get_project(project_id):
        return
    db.create_project(project_id, name or ('Default Project' if project_id == 'default' else project_id))


@router.post('/api/projects')
async def create_project(request: dict):
    name = request.get('name', 'Untitled Project')
    project_id = str(uuid.uuid4())
    with get_db() as db:
        db.create_project(project_id, name)
    now = int(time.time() * 1000)
    return {'projectId': project_id, 'name': name, 'createdAt': now, 'updatedAt': now, 'metadata': {}}


@router.get('/api/projects')
async def list_projects():
    with get_db() as db:
        projects = db.list_projects()
        return [frontend_project(project) for project in projects]


@router.get('/api/projects/{project_id}')
async def get_project(project_id: str):
    with get_db() as db:
        project = db.get_project(project_id)
        if not project:
            raise HTTPException(404, f'Project {project_id} not found')
        return frontend_project(project)


@router.delete('/api/projects/{project_id}')
async def delete_project(project_id: str):
    """Delete a project and all its structures, sessions, and related data."""
    with get_db() as db:
        project = db.get_project(project_id)
        if not project:
            raise HTTPException(404, f'Project {project_id} not found')
        db.conn.execute('DELETE FROM structures WHERE project_id = ?', (project_id,))
        for row in db.conn.execute('SELECT session_id FROM agent_sessions WHERE project_id = ?', (project_id,)):
            sid = row[0]
            db.conn.execute('DELETE FROM artifacts WHERE call_id IN (SELECT call_id FROM tool_calls WHERE session_id = ?)', (sid,))
            db.conn.execute('DELETE FROM messages WHERE session_id = ?', (sid,))
            db.conn.execute('DELETE FROM tool_calls WHERE session_id = ?', (sid,))
            db.conn.execute('DELETE FROM workflow_events WHERE workflow_id = ?', (sid,))
            db.conn.execute('DELETE FROM agent_events WHERE session_id = ?', (sid,))
            db.conn.execute('DELETE FROM session_summaries WHERE session_id = ?', (sid,))
            db.conn.execute('DELETE FROM agent_workflow_state WHERE session_id = ?', (sid,))
            db.conn.execute('DELETE FROM pending_confirmations WHERE session_id = ?', (sid,))
        db.conn.execute('DELETE FROM agent_sessions WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM workflow_events WHERE workflow_id = ?', (project_id,))
        db.conn.execute('DELETE FROM project_memories WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM compute_recipes WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM literature_items WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM hpc_jobs WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM research_experiments WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM research_idea_nodes WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM research_runs WHERE project_id = ?', (project_id,))
        db.conn.execute('DELETE FROM projects WHERE id = ?', (project_id,))
        db.conn.commit()
    return {'ok': True}


@router.get('/api/projects/{project_id}/structures')
async def list_project_structures(project_id: str):
    """Return structures already persisted for a project."""
    with get_db() as db:
        project = db.get_project(project_id)
        if not project:
            raise HTTPException(404, f'Project {project_id} not found')
        return [
            strip_structure_source_text(frontend_structure(structure))
            for structure in db.list_project_structures(project_id)
        ]


@router.get('/api/workflows/{project_id}')
async def get_workflows(project_id: str):
    """Get workflow history and events for a project."""
    with get_db() as db:
        return db.get_workflow_events(project_id)


@router.get('/api/agent/workflow/{session_id}')
async def get_agent_workflow_state(session_id: str):
    """Return the DeerFlow-style workflow state for a session."""
    with get_db() as db:
        state = db.get_agent_workflow_state(session_id)
        session = db.get_session(session_id)
        if not state and not session:
            raise HTTPException(404, f'Session {session_id} not found')
        return {
            'sessionId': session_id,
            'projectId': (state or {}).get('projectId') or (session or {}).get('project_id'),
            'state': (state or {}).get('state') or {},
            'updatedAt': (state or {}).get('updatedAt'),
        }


@router.post('/api/literature/import')
async def import_literature(request: Request):
    """Import a PDF paper and extract local text for recipe extraction."""
    from ..services.literature_recipes import save_literature_pdf

    content_type = request.headers.get('content-type', '')
    project_id = 'default'
    data_dir = get_state().data_dir
    if 'multipart' in content_type:
        form = await request.form()
        file = form.get('file')
        project_id = str(form.get('projectId') or form.get('project_id') or 'default')
        if file is None:
            raise HTTPException(400, 'No file field in multipart body')
        target_dir = data_dir / 'tmp' / 'literature_uploads'
        target_dir.mkdir(parents=True, exist_ok=True)
        filename = getattr(file, 'filename', None) or 'paper.pdf'
        tmp_path = target_dir / f'{uuid.uuid4().hex}_{Path(filename).name}'
        tmp_path.write_bytes(await file.read())
        source_path = tmp_path
    else:
        body = await request.json()
        project_id = body.get('projectId') or body.get('project_id') or 'default'
        source_path = body.get('path') or body.get('filePath') or body.get('file_path')
        filename = body.get('filename')
        if not source_path:
            raise HTTPException(400, 'path is required for JSON import')
    try:
        return save_literature_pdf(project_id=project_id, source_path=source_path, filename=filename, data_dir=data_dir)
    except Exception as exc:
        raise HTTPException(422, f'Failed to import literature: {exc}')


@router.post('/api/literature/{literature_id}/extract-parameters')
async def extract_literature_parameters(literature_id: str, request: Optional[dict] = None):
    """Extract a structured compute recipe from an imported PDF."""
    from ..services.literature_recipes import extract_recipe_from_text

    with get_db() as db:
        item = db.get_literature_item(literature_id)
    if not item:
        raise HTTPException(404, f'Literature {literature_id} not found')
    text_path = item.get('textPath')
    text = ''
    if text_path and Path(text_path).exists():
        text = Path(text_path).read_text(encoding='utf-8', errors='replace')
    else:
        text = item.get('textExcerpt') or ''
    if not text.strip():
        raise HTTPException(422, 'No extracted text available for this literature item')
    try:
        return extract_recipe_from_text(project_id=item.get('projectId') or 'default', text=text, literature_id=literature_id)
    except Exception as exc:
        raise HTTPException(500, f'Parameter extraction failed: {exc}')


@router.get('/api/projects/{project_id}/recipes')
async def list_project_recipes(project_id: str):
    with get_db() as db:
        return db.list_compute_recipes(project_id)

@router.get('/api/projects/{project_id}/plans')
async def list_project_plans(project_id: str, limit: int = 10):
    """List all plans for a project."""
    with get_db() as db:
        _ensure_project(db, project_id)
    plans = PlanRuntime(get_state().data_dir).list_project_plans(project_id, limit=limit)
    return plans

@router.get('/api/plans/{plan_id}')
async def get_plan_bundle(plan_id: str):
    """Get a detailed plan bundle with steps and experiments."""
    try:
        bundle = PlanRuntime(get_state().data_dir).get_plan_bundle(plan_id)
        return bundle
    except KeyError:
        raise HTTPException(404, f'Plan {plan_id} not found')

@router.post('/api/plans/{plan_id}/backpropagate')
async def backpropagate_plan(plan_id: str, request: Optional[dict] = None):
    """Backpropagate plan insights to project memory."""
    request = request or {}
    try:
        return PlanRuntime(get_state().data_dir).backpropagate(plan_id, request.get('insight'))
    except KeyError:
        raise HTTPException(404, f'Plan {plan_id} not found')
    except Exception as exc:
        raise HTTPException(500, f'Plan backpropagation failed: {exc}')


@router.get('/api/projects/{project_id}/literature')
async def list_project_literature(project_id: str):
    with get_db() as db:
        return db.list_literature_items(project_id)


@router.get('/api/projects/{project_id}/memories')
async def list_project_memories(
    project_id: str,
    memoryType: Optional[str] = None,
    source: Optional[str] = None,
    status: Optional[str] = None,
    evidenceKind: Optional[str] = None,
    limit: int = 20,
):
    """Return lifecycle-scored project memory for debugging and agent context."""
    with get_db() as db:
        _ensure_project(db, project_id)
        return db.list_project_memories(
            project_id,
            memory_type=memoryType,
            source=source,
            status=status,
            evidence_kind=evidenceKind,
            limit=limit,
        )


@router.post('/api/projects/{project_id}/memories')
async def create_project_memory(project_id: str, request: dict):
    """Save an explicit (L1) memory for a project."""
    memory_type = request.get('memoryType') or request.get('memory_type', 'note')
    title = request.get('title', '')
    content = request.get('content', '')
    if not content:
        raise HTTPException(400, 'content is required')
    with get_db() as db:
        _ensure_project(db, project_id)
        result = db.save_project_memory(project_id, memory_type, title, content, tier='explicit')
        db.add_memory_evidence(
            evidence_id=f'user-memory-{result["memoryId"]}', memory_id=result['memoryId'],
            project_id=project_id, outcome='user_confirmed',
        )
        result = db.get_project_memory(result['memoryId']) or result
        return {'ok': True, 'memory': result}


@router.delete('/api/memories/{memory_id}')
async def delete_project_memory(memory_id: str):
    """Delete a project memory by ID."""
    with get_db() as db:
        ok = db.delete_project_memory(memory_id)
        if not ok:
            raise HTTPException(404, f'Memory {memory_id} not found')
        return {'ok': True}


@router.post('/api/memories/{memory_id}/supersede')
async def supersede_project_memory(memory_id: str, request: Optional[dict] = None):
    request = request or {}
    with get_db() as db:
        memory = db.update_project_memory_metadata(memory_id, {
            'status': 'superseded',
            'supersededBy': request.get('supersededBy') or request.get('superseded_by') or '',
        })
        if not memory:
            raise HTTPException(404, f'Memory {memory_id} not found')
        return {'ok': True, 'memory': memory}


@router.post('/api/memories/{memory_id}/pin')
async def pin_project_memory(memory_id: str):
    with get_db() as db:
        memory = db.update_project_memory_metadata(memory_id, {'pinned': True, 'status': 'active'})
        if not memory:
            raise HTTPException(404, f'Memory {memory_id} not found')
        db.add_memory_evidence(
            evidence_id=f'user-pin-{memory_id}', memory_id=memory_id,
            project_id=memory['projectId'], outcome='user_confirmed',
        )
        memory = db.get_project_memory(memory_id) or memory
        return {'ok': True, 'memory': memory}


@router.post('/api/memories/{memory_id}/archive')
async def archive_project_memory(memory_id: str):
    with get_db() as db:
        memory = db.update_project_memory_metadata(memory_id, {'status': 'archived'})
        if not memory:
            raise HTTPException(404, f'Memory {memory_id} not found')
        return {'ok': True, 'memory': memory}


@router.post('/api/projects/{project_id}/recipes/{recipe_id}/apply')
async def apply_project_recipe(project_id: str, recipe_id: str, request: Optional[dict] = None):
    """Return a safe workflow draft from a compute recipe; does not execute real compute."""
    from ..services.literature_recipes import recipe_application_draft

    with get_db() as db:
        recipe = db.get_compute_recipe(recipe_id)
    if not recipe or recipe.get('projectId') != project_id:
        raise HTTPException(404, f'Recipe {recipe_id} not found')
    return recipe_application_draft(recipe, request or {})

@router.get('/api/projects/{project_id}/suggestions')
async def get_project_suggestions(project_id: str):
    """Arbor-style proactive next-step suggestions based on project state and memory."""
    with get_db() as db:
        _ensure_project(db, project_id)
    try:
        return generate_suggestions(project_id)
    except Exception as exc:
        raise HTTPException(500, f'Suggestion generation failed: {exc}')


@router.post('/api/projects/{project_id}/consolidate-memories')
async def consolidate_project_memories(project_id: str):
    """Arbor-style memory consolidation. Merges related episodic memories into higher-tier insights."""
    from ..services.agent_suggestions import consolidate_memories
    try:
        count = consolidate_memories(project_id)
        return {'consolidated': count}
    except Exception as exc:
        raise HTTPException(500, f'Consolidation failed: {exc}')
