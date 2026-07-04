"""PDF literature import and compute recipe extraction."""
from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from ..db import get_db


RECIPE_FIELDS = [
    'material',
    'adsorbate',
    'temperature_K',
    'pressure_range',
    'pressure_points',
    'force_field',
    'charge_method',
    'cycles',
    'raspa_version',
    'vasp_version',
    'dft_functional',
    'cutoff_eV',
    'kpoints',
    'convergence_criteria',
    'adsorption_energy_formula',
]


def extract_pdf_text(path: str | Path) -> tuple[str, dict]:
    pdf_path = Path(path)
    if not pdf_path.exists():
        raise FileNotFoundError(f'PDF not found: {pdf_path}')

    errors: list[str] = []
    pages: list[str] = []
    try:
        import pdfplumber  # type: ignore
        with pdfplumber.open(str(pdf_path)) as pdf:
            for index, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ''
                pages.append(f'\n\n[page {index}]\n{text}')
        return ''.join(pages).strip(), {'parser': 'pdfplumber', 'pages': len(pages), 'errors': errors}
    except Exception as exc:
        errors.append(f'pdfplumber: {exc}')

    try:
        from pypdf import PdfReader  # type: ignore
        reader = PdfReader(str(pdf_path))
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ''
            pages.append(f'\n\n[page {index}]\n{text}')
        return ''.join(pages).strip(), {'parser': 'pypdf', 'pages': len(pages), 'errors': errors}
    except Exception as exc:
        errors.append(f'pypdf: {exc}')
        raise RuntimeError('Cannot extract PDF text. Install pdfplumber or pypdf. ' + '; '.join(errors))


def save_literature_pdf(*, project_id: str, source_path: str | Path, filename: str | None, data_dir: Path) -> dict:
    literature_id = f'lit-{uuid.uuid4().hex[:10]}'
    target_dir = data_dir / 'projects' / _safe(project_id) / 'literature' / literature_id
    target_dir.mkdir(parents=True, exist_ok=True)
    source = Path(source_path)
    target = target_dir / (filename or source.name or 'paper.pdf')
    if source.resolve() != target.resolve():
        target.write_bytes(source.read_bytes())

    text, meta = extract_pdf_text(target)
    text_path = target.with_suffix('.txt')
    text_path.write_text(text, encoding='utf-8')
    status = 'needs_review' if len(text.strip()) < 500 else 'imported'
    item = {
        'literatureId': literature_id,
        'projectId': project_id,
        'filename': target.name,
        'title': infer_title(text, target.name),
        'path': str(target),
        'textExcerpt': text[:2500],
        'textPath': str(text_path),
        'status': status,
        'metadata': {**meta, 'textLength': len(text)},
    }
    with get_db() as db:
        return db.save_literature_item(item)


def extract_recipe_from_text(*, project_id: str, text: str, literature_id: str = '', llm_json: dict | None = None) -> dict:
    extracted = dict(llm_json or {})
    heuristic = heuristic_extract(text)
    parameters = {**heuristic.get('parameters', {}), **(extracted.get('parameters') or {})}
    citations = (extracted.get('citations') or heuristic.get('citations') or [])[:24]
    workflow_type = extracted.get('workflowType') or extracted.get('workflow_type') or infer_workflow_type(text)
    missing = [field for field in RECIPE_FIELDS if field not in parameters or parameters.get(field) in (None, '', [])]
    if workflow_type == 'raspa_isotherm':
        missing = [field for field in missing if field in {'material', 'adsorbate', 'temperature_K', 'pressure_range', 'force_field', 'charge_method', 'cycles', 'raspa_version'}]
    elif workflow_type == 'vasp_adsorption_energy':
        missing = [field for field in missing if field in {'material', 'adsorbate', 'dft_functional', 'cutoff_eV', 'kpoints', 'convergence_criteria', 'adsorption_energy_formula'}]
    confidence = float(extracted.get('confidence') or heuristic.get('confidence') or max(0.2, 1.0 - len(missing) * 0.08))
    recipe = {
        'recipeId': extracted.get('recipeId') or f'recipe-{uuid.uuid4().hex[:10]}',
        'projectId': project_id,
        'literatureId': literature_id,
        'name': extracted.get('name') or default_recipe_name(workflow_type, parameters),
        'workflowType': workflow_type,
        'parameters': parameters,
        'missingFields': missing,
        'citations': citations,
        'confidence': min(1.0, max(0.0, confidence)),
        'status': 'needs_review' if missing or len(text.strip()) < 500 else 'draft',
    }
    with get_db() as db:
        return db.save_compute_recipe(recipe)


def recipe_application_draft(recipe: dict, context: dict | None = None) -> dict:
    params = recipe.get('parameters') or {}
    workflow_type = recipe.get('workflowType') or recipe.get('workflow_type')
    if workflow_type == 'raspa_isotherm':
        tool_name = 'build_raspa3_isotherm_inputs'
        draft_params = {
            'molecule': params.get('adsorbate') or params.get('molecule') or 'N2',
            'temperature': params.get('temperature_K') or params.get('temperature') or 77,
            'pressure_range': params.get('pressure_range') or '0-1 bar',
            'pressure_points': params.get('pressure_points') or 11,
            'forcefield': params.get('force_field') or 'UFF',
            'charge_method': params.get('charge_method') or 'pacmof',
            'cycles': params.get('cycles') or 1000,
        }
    elif workflow_type == 'vasp_adsorption_energy':
        tool_name = 'prepare_vasp_adsorption_workflow'
        draft_params = {
            'adsorbate': params.get('adsorbate') or 'guest',
            'functional': params.get('dft_functional') or 'PBE-D3',
            'cutoff_eV': params.get('cutoff_eV') or 520,
            'kpoints': params.get('kpoints') or 'Gamma',
            'formula': params.get('adsorption_energy_formula') or 'Eads = E(host+guest) - E(host) - E(guest)',
        }
    else:
        tool_name = 'ask_clarification'
        draft_params = {'question': 'Which workflow should this recipe be applied to: RASPA isotherm or VASP adsorption energy?'}

    context = context or {}
    if context.get('structureId'):
        draft_params['structure_id'] = context['structureId']
    return {
        'recipeId': recipe.get('recipeId'),
        'workflowType': workflow_type,
        'toolName': tool_name,
        'params': draft_params,
        'missingFields': recipe.get('missingFields') or [],
        'citations': recipe.get('citations') or [],
        'status': 'draft_ready' if not recipe.get('missingFields') else 'needs_review',
    }


def heuristic_extract(text: str) -> dict:
    compact = re.sub(r'\s+', ' ', text or '')
    params: dict[str, Any] = {}
    citations = []

    temp = re.search(r'(\d+(?:\.\d+)?)\s*K\b', compact, flags=re.I)
    if temp:
        params['temperature_K'] = float(temp.group(1))
        citations.append(citation_for(text, temp.group(0)))
    pressure = re.search(r'(\d+(?:\.\d+)?)\s*(?:-|to|–)\s*(\d+(?:\.\d+)?)\s*(bar|kpa|pa|atm)', compact, flags=re.I)
    if pressure:
        params['pressure_range'] = f'{pressure.group(1)}-{pressure.group(2)} {pressure.group(3)}'
        citations.append(citation_for(text, pressure.group(0)))
    molecule = re.search(r'\b(N2|CO2|CH4|H2|O2|Ar|Xe|Kr|water|H2O)\b', compact, flags=re.I)
    if molecule:
        params['adsorbate'] = molecule.group(1).upper().replace('WATER', 'H2O')
    force_field = re.search(r'\b(UFF|Dreiding|TraPPE)\b', compact, flags=re.I)
    if force_field:
        params['force_field'] = force_field.group(1)
    charge_method = re.search(r'\b(DDEC|EQeq|PACMOF|Qeq)\b', compact, flags=re.I)
    if charge_method:
        params['charge_method'] = charge_method.group(1)
    cycles = re.search(r'(\d{3,})\s*(?:cycles|cycle)', compact, flags=re.I)
    if cycles:
        params['cycles'] = int(cycles.group(1))
    functional = re.search(r'\b(PBE(?:-D3)?|B3LYP|SCAN|r2SCAN|PBEsol)\b', compact, flags=re.I)
    if functional:
        params['dft_functional'] = functional.group(1)
    cutoff = re.search(r'(\d{2,4})\s*eV\b', compact, flags=re.I)
    if cutoff:
        params['cutoff_eV'] = int(cutoff.group(1))
    kpoints = re.search(r'(\d+\s*[x×]\s*\d+\s*[x×]\s*\d+|Gamma(?:-centered)?)\s*k[- ]?points?', compact, flags=re.I)
    if kpoints:
        params['kpoints'] = kpoints.group(1)
    if 'E(host+guest)' in text or 'adsorption energy' in compact.lower() or '吸附能' in compact:
        params['adsorption_energy_formula'] = 'Eads = E(host+guest) - E(host) - E(guest)'

    return {'parameters': params, 'citations': [c for c in citations if c], 'confidence': 0.55}


def infer_workflow_type(text: str) -> str:
    lower = (text or '').lower()
    if 'vasp' in lower or 'dft' in lower or 'adsorption energy' in lower or '吸附能' in lower:
        return 'vasp_adsorption_energy'
    return 'raspa_isotherm'


def infer_title(text: str, fallback: str) -> str:
    for line in (text or '').splitlines():
        stripped = line.strip()
        if 20 <= len(stripped) <= 180 and not stripped.lower().startswith(('abstract', 'introduction')):
            return stripped
    return Path(fallback).stem


def default_recipe_name(workflow_type: str, params: dict) -> str:
    adsorbate = params.get('adsorbate') or params.get('molecule') or 'adsorbate'
    if workflow_type == 'vasp_adsorption_energy':
        return f'VASP adsorption energy - {adsorbate}'
    temp = params.get('temperature_K') or params.get('temperature') or '?'
    return f'RASPA isotherm - {adsorbate} at {temp} K'


def citation_for(text: str, token: str) -> dict | None:
    index = (text or '').find(token)
    if index < 0:
        return None
    prefix = text[:index]
    pages = re.findall(r'\[page\s+(\d+)\]', prefix, flags=re.I)
    start = max(0, index - 180)
    end = min(len(text), index + 220)
    return {'page': int(pages[-1]) if pages else None, 'snippet': text[start:end].replace('\n', ' ').strip()}


def _safe(value: str) -> str:
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', str(value or 'default')).strip('_') or 'default'
