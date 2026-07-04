"""Structure import/export and audio transcription routes."""
from __future__ import annotations

import asyncio
import logging
import os
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from starlette.requests import Request

from ..db import get_db
from ..services.serializers import frontend_structure, strip_structure_source_text
from ..services.structure_parser import (
    parse_structure,
    detect_format,
    repair_cif_with_llm,
    repair_common_cif_text,
)
from .state import get_state

logger = logging.getLogger('urania.backend')
router = APIRouter()

ASR_MODEL = os.getenv('MATGEN_ASR_MODEL', 'glm-asr-2512')
ASR_API_URL = os.getenv('MATGEN_ASR_API_URL', 'https://open.bigmodel.cn/api/paas/v4/audio/transcriptions')


def _safe_cif_name(value):
    base = Path(str(value or 'structure')).stem
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', base).strip('_') or 'structure'


def _structure_to_cif(structure):
    """Serialize canonical structure atoms to a simple valid CIF."""
    name = _safe_cif_name(structure.get('name'))
    lattice = structure.get('lattice') or {}
    lines = [
        f'data_{name}',
        f'_cell_length_a {float(lattice.get("a") or 20.0):.8f}',
        f'_cell_length_b {float(lattice.get("b") or 20.0):.8f}',
        f'_cell_length_c {float(lattice.get("c") or 20.0):.8f}',
        f'_cell_angle_alpha {float(lattice.get("alpha") or 90.0):.8f}',
        f'_cell_angle_beta {float(lattice.get("beta") or 90.0):.8f}',
        f'_cell_angle_gamma {float(lattice.get("gamma") or 90.0):.8f}',
        "_space_group_name_H-M_alt 'P 1'",
        'loop_',
        '_atom_site_label',
        '_atom_site_type_symbol',
        '_atom_site_fract_x',
        '_atom_site_fract_y',
        '_atom_site_fract_z',
    ]
    for index, atom in enumerate(structure.get('atoms') or [], start=1):
        element = str(atom.get('element') or 'X')
        frac = atom.get('fractional') if isinstance(atom.get('fractional'), list) else [0, 0, 0]
        lines.append(f'{element}{index} {element} {float(frac[0]):.8f} {float(frac[1]):.8f} {float(frac[2]):.8f}')
    return '\n'.join(lines) + '\n'


@router.post('/api/structures/import')
async def import_structure(request: Request):
    """Parse an uploaded structure file (CIF/POSCAR/XYZ) into canonical format."""
    content_type = request.headers.get('content-type', '')

    if 'multipart' in content_type:
        form = await request.form()
        file = form.get('file')
        project_id = form.get('projectId', 'default')
        if file is None:
            raise HTTPException(400, 'No file field in multipart body')
        content = (await file.read()).decode('utf-8', errors='replace')
        filename = file.filename or 'structure.cif'
    else:
        body = await request.json()
        content = body.get('content', '')
        filename = body.get('filename', 'structure.cif')
        project_id = body.get('projectId') or body.get('project_id', 'default')

    if not content:
        raise HTTPException(400, 'No file content provided')

    fmt = detect_format(content, filename)
    if fmt == 'unknown':
        raise HTTPException(400, f'Cannot detect format for: {filename}')

    if fmt == 'cif':
        repaired_common = repair_common_cif_text(content)
        if repaired_common and repaired_common != content:
            logger.info("Applied deterministic CIF repair before parsing %s", filename)
            content = repaired_common

    parse_executor = get_state().parse_executor
    structure = None
    parse_error = None
    try:
        loop = asyncio.get_event_loop()
        structure = await loop.run_in_executor(parse_executor, parse_structure, content, filename)
    except asyncio.TimeoutError:
        parse_error = Exception("Structure parsing timed out after 30s")
        logger.warning("Parse timed out for %s", filename)
    except Exception as exc:
        parse_error = exc
        logger.warning("Initial parse failed for %s: %s", filename, exc)

    if (structure is None or len(structure.get('atoms', [])) == 0) and fmt == 'cif':
        repaired_common = repair_common_cif_text(content)
        if repaired_common and repaired_common != content:
            logger.info("Attempting deterministic CIF repair for %s ...", filename)
            try:
                structure = await loop.run_in_executor(parse_executor, parse_structure, repaired_common, filename)
                if len(structure.get('atoms', [])) > 0:
                    content = repaired_common
                    logger.info("Deterministic CIF repair succeeded - %d atoms parsed", len(structure['atoms']))
                else:
                    logger.warning("Deterministic CIF repair produced 0 atoms")
                    structure = None
            except Exception as common_repair_exc:
                logger.warning("Deterministic CIF repair failed for %s: %s", filename, common_repair_exc)
                structure = None

    if (structure is None or len(structure.get('atoms', [])) == 0) and fmt == 'cif':
        logger.info("Attempting LLM CIF repair for %s ...", filename)
        try:
            from ..services.model_router import ModelRouter
            _mr = ModelRouter.get_default()
            repaired = await repair_cif_with_llm(content, model_router=_mr)
            if repaired and repaired != content:
                structure = await loop.run_in_executor(parse_executor, parse_structure, repaired, filename)
                if len(structure.get('atoms', [])) > 0:
                    logger.info("LLM CIF repair succeeded - %d atoms parsed", len(structure['atoms']))
                else:
                    logger.warning("LLM CIF repair produced output but still 0 atoms")
                    structure = None
            else:
                logger.warning("LLM CIF repair returned no usable result")
        except Exception as repair_exc:
            logger.warning("LLM CIF repair itself failed: %s", repair_exc)

    if structure is None or len(structure.get('atoms', [])) == 0:
        detail = str(parse_error) if parse_error else "Parsed 0 atoms"
        raise HTTPException(422, f'Failed to import {filename}: {detail}')

    with get_db() as db:
        structure['projectId'] = project_id
        db.create_project(project_id, project_id)
        db.save_structure(project_id, structure)
        structure_id = structure['structureId']

    result = frontend_structure({**structure, 'structureId': structure_id, 'projectId': project_id})
    if result.get('metadata', {}).get('sourceText'):
        result['metadata'] = {**result['metadata'], 'sourceText': ''}
    result.pop('sourceText', None)
    return result


@router.get('/api/structures/{structure_id}')
async def get_structure(structure_id: str):
    """Get full structure data for viewer."""
    with get_db() as db:
        structure = db.get_structure(structure_id)
        if not structure:
            raise HTTPException(404, f'Structure {structure_id} not found')
        return frontend_structure(structure)


@router.delete('/api/structures/{structure_id}')
async def delete_structure(structure_id: str):
    """Delete a structure and its file on disk. Also removes related artifacts."""
    with get_db() as db:
        structure = db.get_structure(structure_id)
        if not structure:
            raise HTTPException(404, f'Structure {structure_id} not found')
        project_id = structure.get('projectId') or structure.get('project_id') or 'default'
        data_dir = Path(os.getenv('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data'))
        file_path = data_dir / 'projects' / project_id / 'structures' / f'{structure_id}.json'
        if file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
        db.conn.execute('DELETE FROM structures WHERE structure_id = ?', (structure_id,))
        db.conn.commit()
    return {'ok': True}


@router.post('/api/audio/transcribe')
async def transcribe_audio(file: UploadFile = File(...), model: str = Form(ASR_MODEL)):
    """Proxy audio file to GLM-ASR and return transcribed text."""
    api_key = os.getenv('ZHIPUAI_API_KEY')
    if not api_key:
        raise HTTPException(400, 'ZHIPUAI_API_KEY not configured')

    audio_data = await file.read()
    if len(audio_data) > 25 * 1024 * 1024:
        raise HTTPException(400, 'Audio file too large (max 25 MB)')

    content_type = file.content_type or 'audio/wav'

    try:
        import aiohttp

        async with aiohttp.ClientSession() as session:
            form = aiohttp.FormData()
            form.add_field('model', model)
            form.add_field('file', audio_data, filename=file.filename or 'audio.wav', content_type=content_type)
            form.add_field('stream', 'false')

            async with session.post(
                ASR_API_URL,
                headers={'Authorization': f'Bearer {api_key}'},
                data=form,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    logger.error('GLM-ASR error %d: %s', resp.status, error_text)
                    raise HTTPException(502, f'ASR service error: {resp.status}')

                result = await resp.json()
                text = result.get('text', result.get('choices', [{}])[0].get('message', {}).get('content', ''))
                if not text:
                    logger.warning('GLM-ASR returned empty text: %s', result)
                    raise HTTPException(502, 'ASR returned empty transcription')

                return {'ok': True, 'text': text}

    except asyncio.TimeoutError:
        raise HTTPException(504, 'ASR request timed out')
    except ImportError:
        raise HTTPException(500, 'aiohttp not installed')
    except HTTPException:
        raise
    except Exception as e:
        logger.exception('ASR transcription failed')
        raise HTTPException(500, f'ASR transcription failed: {e}')


@router.get('/api/structures/{structure_id}/cif')
async def get_structure_cif(structure_id: str):
    """Return a valid CIF text representation for GenMat Viewer."""
    with get_db() as db:
        structure = db.get_structure(structure_id)
    if not structure:
        raise HTTPException(404, f'Structure {structure_id} not found')
    source = structure.get('sourceText') or structure.get('source_text') or (structure.get('metadata') or {}).get('sourceText')
    text = source if isinstance(source, str) and source.strip() else _structure_to_cif(frontend_structure(structure))
    return JSONResponse(
        content={'ok': True, 'filename': f'{_safe_cif_name(structure.get("name"))}.cif', 'content': text},
        media_type='application/json; charset=utf-8',
    )


@router.post('/api/structures/{structure_id}/versions')
async def save_structure_version_from_viewer(structure_id: str, request: dict):
    """Create a new structure version from GenMat Viewer edited text."""
    content = str(request.get('content') or request.get('text') or '')
    if not content.strip():
        raise HTTPException(400, 'content is required')

    with get_db() as db:
        parent = db.get_structure(structure_id)
    if not parent:
        raise HTTPException(404, f'Structure {structure_id} not found')

    project_id = request.get('projectId') or request.get('project_id') or parent.get('project_id') or parent.get('projectId') or 'default'
    parent_name = parent.get('name') or 'structure'
    filename = str(request.get('filename') or f'{_safe_cif_name(parent_name)}_v{int(parent.get("version") or 1) + 1}.cif')
    fmt = detect_format(content, filename)
    if fmt == 'unknown':
        raise HTTPException(400, f'Cannot detect format for: {filename}')
    if fmt == 'cif':
        repaired_common = repair_common_cif_text(content)
        if repaired_common and repaired_common != content:
            content = repaired_common

    try:
        loop = asyncio.get_event_loop()
        structure = await loop.run_in_executor(get_state().parse_executor, parse_structure, content, filename)
    except Exception as exc:
        raise HTTPException(422, f'Failed to parse edited structure: {exc}')
    if not structure or len(structure.get('atoms') or []) == 0:
        raise HTTPException(422, 'Edited structure parsed 0 atoms')

    parent_version = int(parent.get('version') or 1)
    structure['structureId'] = str(uuid.uuid4())
    structure['projectId'] = project_id
    structure['name'] = request.get('name') or f'{Path(parent_name).stem} v{parent_version + 1}'
    structure['version'] = parent_version + 1
    structure['sourceText'] = content
    metadata = structure.get('metadata') or {}
    metadata.update({
        'sourceFormat': fmt,
        'sourceText': content,
        'parentStructureId': structure_id,
        'createdBy': 'genmat-viewer',
        'viewerOperation': request.get('operation') or 'save_current_scene',
        'viewerSummary': request.get('summary') or '',
    })
    structure['metadata'] = metadata

    with get_db() as db:
        db.create_project(project_id, project_id)
        db.save_structure(project_id, structure)

    return frontend_structure(structure)
