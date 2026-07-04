"""Structure editing tools for agent-driven, versioned CIF changes."""
from __future__ import annotations

import copy
import json
import math
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any

from . import BaseTool, RiskInfo, ToolResult
from ..db import get_db


def _data_dir() -> Path:
    return Path(os.getenv('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data')).expanduser()


def _safe_name(value: Any) -> str:
    base = Path(str(value or 'structure')).stem
    base = re.sub(r'[^A-Za-z0-9_.-]+', '_', base).strip('_')
    return base or 'structure'


def _project_dir(project_id: str, *parts: str) -> Path:
    path = _data_dir() / 'projects' / _safe_name(project_id)
    path = path.joinpath(*parts)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _artifact(name: str, kind: str, path: Path, content: str | None = None) -> dict:
    if content is None:
        content = path.read_text(encoding='utf-8', errors='replace')
    return {
        'id': str(uuid.uuid4()),
        'name': name,
        'type': kind,
        'size': len(content.encode()),
        'path': str(path),
        'content': content,
        'modifiedAt': int(time.time() * 1000),
    }


def _load_structure(params: dict) -> dict:
    structure = params.get('structure')
    if isinstance(structure, dict) and structure.get('atoms') is not None:
        return copy.deepcopy(structure)
    structure_id = params.get('structure_id') or params.get('structureId')
    if not structure_id:
        raise RuntimeError('structure_id is required')
    with get_db() as db:
        row = db.get_structure(str(structure_id))
    if not row:
        raise RuntimeError(f'Structure not found: {structure_id}')
    return _frontend_structure(row)


def _frontend_structure(structure: dict) -> dict:
    metadata = structure.get('metadata') or {}
    return {
        'structureId': structure.get('structureId') or structure.get('structure_id'),
        'projectId': structure.get('projectId') or structure.get('project_id', 'default'),
        'name': structure.get('name', 'structure'),
        'version': structure.get('version', 1),
        'sourceFormat': structure.get('sourceFormat') or structure.get('source_format') or metadata.get('sourceFormat', 'unknown'),
        'sourceText': structure.get('sourceText') or structure.get('source_text'),
        'lattice': structure.get('lattice'),
        'atoms': structure.get('atoms') or [],
        'bonds': structure.get('bonds') or [],
        'metadata': metadata,
    }


def _atom_index(atom: dict, fallback: int) -> int:
    try:
        return int(atom.get('index'))
    except (TypeError, ValueError):
        return fallback


def _atom_fractional(atom: dict) -> list[float]:
    value = atom.get('fractional')
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    return [
        float(atom.get('x') or atom.get('fracX') or atom.get('fract_x') or 0),
        float(atom.get('y') or atom.get('fracY') or atom.get('fract_y') or 0),
        float(atom.get('z') or atom.get('fracZ') or atom.get('fract_z') or 0),
    ]


def _atom_cartesian(atom: dict, lattice: dict | None = None) -> list[float]:
    value = atom.get('cartesian')
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    frac = _atom_fractional(atom)
    return _fractional_to_cartesian(frac, lattice)


def _vectors(lattice: dict | None) -> list[list[float]]:
    lattice = lattice or {}
    raw = lattice.get('vectors') if isinstance(lattice.get('vectors'), list) else None
    if raw and len(raw) >= 3:
        return [[float(v) for v in raw[i][:3]] for i in range(3)]
    return [
        [float(lattice.get('a') or 20.0), 0.0, 0.0],
        [0.0, float(lattice.get('b') or 20.0), 0.0],
        [0.0, 0.0, float(lattice.get('c') or 20.0)],
    ]


def _fractional_to_cartesian(frac: list[float], lattice: dict | None) -> list[float]:
    a, b, c = _vectors(lattice)
    return [
        frac[0] * a[0] + frac[1] * b[0] + frac[2] * c[0],
        frac[0] * a[1] + frac[1] * b[1] + frac[2] * c[1],
        frac[0] * a[2] + frac[1] * b[2] + frac[2] * c[2],
    ]


def _cartesian_to_fractional(cart: list[float], lattice: dict | None) -> list[float]:
    a, b, c = _vectors(lattice)
    matrix = [
        [a[0], b[0], c[0]],
        [a[1], b[1], c[1]],
        [a[2], b[2], c[2]],
    ]
    det = (
        matrix[0][0] * (matrix[1][1] * matrix[2][2] - matrix[1][2] * matrix[2][1])
        - matrix[0][1] * (matrix[1][0] * matrix[2][2] - matrix[1][2] * matrix[2][0])
        + matrix[0][2] * (matrix[1][0] * matrix[2][1] - matrix[1][1] * matrix[2][0])
    )
    if abs(det) < 1e-12:
        return [0.0, 0.0, 0.0]

    def det_with_column(col: int) -> float:
        m = [row[:] for row in matrix]
        for i in range(3):
            m[i][col] = cart[i]
        return (
            m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
        )

    return [det_with_column(0) / det, det_with_column(1) / det, det_with_column(2) / det]


def _select_atoms(structure: dict, params: dict) -> list[int]:
    atoms = structure.get('atoms') or []
    if params.get('atom_index') is not None:
        wanted = int(params.get('atom_index'))
        return [i for i, atom in enumerate(atoms) if _atom_index(atom, i) == wanted or i == wanted]

    label = params.get('label')
    if label:
        return [i for i, atom in enumerate(atoms) if str(atom.get('label') or atom.get('siteLabel') or '') == str(label)]

    element = params.get('element')
    matches = list(range(len(atoms)))
    if element:
        matches = [i for i in matches if str(atoms[i].get('element') or '').lower() == str(element).lower()]

    near = params.get('fractional_near') or params.get('near_fractional')
    if isinstance(near, list) and len(near) >= 3:
        target = [float(near[0]), float(near[1]), float(near[2])]
        tol = float(params.get('tolerance') or 0.03)
        matches = [
            i for i in matches
            if math.dist(_atom_fractional(atoms[i]), target) <= tol
        ]
    return matches


def _formula(atoms: list[dict]) -> str:
    counts: dict[str, int] = {}
    for atom in atoms:
        el = str(atom.get('element') or 'X')
        counts[el] = counts.get(el, 0) + 1

    def sort_key(el: str) -> tuple[int, str]:
        if el == 'C':
            return (0, '')
        if el == 'H':
            return (1, '')
        return (2, el)

    return ''.join(f'{el}{counts[el] if counts[el] > 1 else ""}' for el in sorted(counts, key=sort_key))


def _cif_from_structure(structure: dict) -> str:
    name = _safe_name(structure.get('name') or 'edited_structure')
    lattice = structure.get('lattice') or {}
    lines = [
        f'data_{name}',
        f'_cell_length_a {float(lattice.get("a") or 20.0):.8f}',
        f'_cell_length_b {float(lattice.get("b") or 20.0):.8f}',
        f'_cell_length_c {float(lattice.get("c") or 20.0):.8f}',
        f'_cell_angle_alpha {float(lattice.get("alpha") or 90.0):.8f}',
        f'_cell_angle_beta {float(lattice.get("beta") or 90.0):.8f}',
        f'_cell_angle_gamma {float(lattice.get("gamma") or 90.0):.8f}',
        'loop_',
        '_atom_site_label',
        '_atom_site_type_symbol',
        '_atom_site_fract_x',
        '_atom_site_fract_y',
        '_atom_site_fract_z',
    ]
    for i, atom in enumerate(structure.get('atoms') or [], start=1):
        element = str(atom.get('element') or 'X')
        x, y, z = _atom_fractional(atom)
        lines.append(f'{element}{i} {element} {x:.8f} {y:.8f} {z:.8f}')
    return '\n'.join(lines) + '\n'


def _save_versioned_structure(old: dict, atoms: list[dict], project_id: str, operation: str, changed: list[dict]) -> tuple[dict, dict]:
    new_version = int(old.get('version') or 1) + 1
    metadata = dict(old.get('metadata') or {})
    metadata.update({
        'sourceFormat': 'cif',
        'formula': _formula(atoms),
        'editedFromStructureId': old.get('structureId') or old.get('structure_id'),
        'editOperation': operation,
        'changedAtoms': changed,
        'importTime': int(time.time() * 1000),
    })
    new_structure = {
        **old,
        'structureId': str(uuid.uuid4()),
        'projectId': project_id,
        'name': f'{Path(str(old.get("name") or "structure")).stem}_edited_v{new_version}.cif',
        'version': new_version,
        'sourceFormat': 'cif',
        'atoms': atoms,
        'bonds': _recompute_bonds(atoms),
        'metadata': metadata,
    }
    cif_text = _cif_from_structure(new_structure)
    new_structure['sourceText'] = cif_text
    new_structure['metadata']['sourceText'] = cif_text

    with get_db() as db:
        db.create_project(project_id, project_id)
        db.save_structure(project_id, new_structure)

    out_dir = _project_dir(project_id, 'structures', 'edits')
    out_path = out_dir / f'{_safe_name(new_structure["name"])}.cif'
    out_path.write_text(cif_text, encoding='utf-8')
    artifact = _artifact(out_path.name, 'cif', out_path, cif_text)
    return new_structure, artifact


def _recompute_bonds(atoms: list[dict]) -> list[dict]:
    try:
        from ..services.structure_parser import _compute_bonds
        return _compute_bonds(atoms)
    except Exception:
        return []


class _BaseStructureEditTool(BaseTool):
    def _risk_for_selection(self, params: dict, delete: bool = False) -> RiskInfo:
        try:
            structure = _load_structure(params)
            matches = _select_atoms(structure, params)
        except Exception:
            return RiskInfo('medium', False, f'{self.name} requires structure review')
        if delete or len(matches) > 1:
            return RiskInfo('high', False, f'{self.name} will modify {len(matches)} atom(s)')
        return RiskInfo('medium', False, f'{self.name} will modify one atom')

    def _result(self, old: dict, atoms: list[dict], project_id: str, operation: str, changed: list[dict]) -> ToolResult:
        new_structure, artifact = _save_versioned_structure(old, atoms, project_id, operation, changed)
        return ToolResult(
            data={
                'old_structure_id': old.get('structureId') or old.get('structure_id'),
                'new_structure_id': new_structure['structureId'],
                'new_structure': new_structure,
                'changed_atoms': changed,
                'diff_summary': f'{operation}: {len(changed)} atom change(s); new version {new_structure["version"]}',
                'cif_artifact': artifact,
            },
            artifact=artifact,
        )


class UpdateAtomPositionTool(_BaseStructureEditTool):
    name = 'update_atom_position'
    description = 'Create a new structure version by moving one selected atom to a new fractional or cartesian position.'
    schema_ = {
        'type': 'object',
        'properties': {
            'structure_id': {'type': 'string'},
            'atom_index': {'type': 'integer'},
            'label': {'type': 'string'},
            'element': {'type': 'string'},
            'fractional_near': {'type': 'array', 'items': {'type': 'number'}},
            'fractional': {'type': 'array', 'items': {'type': 'number'}},
            'cartesian': {'type': 'array', 'items': {'type': 'number'}},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return self._risk_for_selection(params)

    async def execute(self, params: dict) -> ToolResult:
        old = _load_structure(params)
        atoms = copy.deepcopy(old.get('atoms') or [])
        matches = _select_atoms(old, params)
        if len(matches) != 1:
            raise RuntimeError(f'Expected exactly one atom; matched {len(matches)}')
        index = matches[0]
        before = copy.deepcopy(atoms[index])
        if isinstance(params.get('fractional'), list) and len(params['fractional']) >= 3:
            frac = [float(v) for v in params['fractional'][:3]]
            cart = _fractional_to_cartesian(frac, old.get('lattice'))
        elif isinstance(params.get('cartesian'), list) and len(params['cartesian']) >= 3:
            cart = [float(v) for v in params['cartesian'][:3]]
            frac = _cartesian_to_fractional(cart, old.get('lattice'))
        else:
            raise RuntimeError('fractional or cartesian coordinate is required')
        atoms[index]['fractional'] = frac
        atoms[index]['cartesian'] = cart
        changed = [{'index': _atom_index(before, index), 'before': before, 'after': atoms[index]}]
        return self._result(old, atoms, params.get('project_id') or old.get('projectId') or 'default', self.name, changed)


class ReplaceAtomElementTool(_BaseStructureEditTool):
    name = 'replace_atom_element'
    description = 'Create a new structure version by replacing selected atom element symbols.'
    schema_ = {
        'type': 'object',
        'properties': {
            'structure_id': {'type': 'string'},
            'atom_index': {'type': 'integer'},
            'label': {'type': 'string'},
            'element': {'type': 'string'},
            'fractional_near': {'type': 'array', 'items': {'type': 'number'}},
            'new_element': {'type': 'string'},
        },
        'required': ['new_element'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return self._risk_for_selection(params)

    async def execute(self, params: dict) -> ToolResult:
        old = _load_structure(params)
        atoms = copy.deepcopy(old.get('atoms') or [])
        matches = _select_atoms(old, params)
        if not matches:
            raise RuntimeError('No atoms matched selector')
        new_element = str(params.get('new_element') or '').strip()
        if not new_element:
            raise RuntimeError('new_element is required')
        changed = []
        for index in matches:
            before = copy.deepcopy(atoms[index])
            old_element = str(before.get('element') or '')
            atoms[index]['element'] = new_element
            old_label = str(atoms[index].get('label') or '')
            label_match = re.match(rf"^({re.escape(old_element)})(.*)$", old_label, re.IGNORECASE) if old_element else None
            if label_match:
                atoms[index]['label'] = f"{new_element}{label_match.group(2)}"
            changed.append({'index': _atom_index(before, index), 'before': before, 'after': atoms[index]})
        return self._result(old, atoms, params.get('project_id') or old.get('projectId') or 'default', self.name, changed)


class DeleteAtomTool(_BaseStructureEditTool):
    name = 'delete_atom'
    description = 'Create a new structure version by deleting selected atom(s).'
    schema_ = {
        'type': 'object',
        'properties': {
            'structure_id': {'type': 'string'},
            'atom_index': {'type': 'integer'},
            'label': {'type': 'string'},
            'element': {'type': 'string'},
            'fractional_near': {'type': 'array', 'items': {'type': 'number'}},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return self._risk_for_selection(params, delete=True)

    async def execute(self, params: dict) -> ToolResult:
        old = _load_structure(params)
        atoms = copy.deepcopy(old.get('atoms') or [])
        matches = set(_select_atoms(old, params))
        if not matches:
            raise RuntimeError('No atoms matched selector')
        changed = [{'index': _atom_index(atom, i), 'before': atom, 'after': None} for i, atom in enumerate(atoms) if i in matches]
        kept = [atom for i, atom in enumerate(atoms) if i not in matches]
        for new_index, atom in enumerate(kept):
            atom['index'] = new_index
        return self._result(old, kept, params.get('project_id') or old.get('projectId') or 'default', self.name, changed)


class AddAtomTool(_BaseStructureEditTool):
    name = 'add_atom'
    description = 'Create a new structure version by adding one atom at fractional or cartesian coordinates.'
    schema_ = {
        'type': 'object',
        'properties': {
            'structure_id': {'type': 'string'},
            'new_element': {'type': 'string'},
            'fractional': {'type': 'array', 'items': {'type': 'number'}},
            'cartesian': {'type': 'array', 'items': {'type': 'number'}},
            'charge': {'type': 'number'},
        },
        'required': ['new_element'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('medium', False, 'add_atom will create a new structure version')

    async def execute(self, params: dict) -> ToolResult:
        old = _load_structure(params)
        atoms = copy.deepcopy(old.get('atoms') or [])
        if isinstance(params.get('fractional'), list) and len(params['fractional']) >= 3:
            frac = [float(v) for v in params['fractional'][:3]]
            cart = _fractional_to_cartesian(frac, old.get('lattice'))
        elif isinstance(params.get('cartesian'), list) and len(params['cartesian']) >= 3:
            cart = [float(v) for v in params['cartesian'][:3]]
            frac = _cartesian_to_fractional(cart, old.get('lattice'))
        else:
            raise RuntimeError('fractional or cartesian coordinate is required')
        atom = {
            'index': len(atoms),
            'element': str(params.get('new_element') or 'X'),
            'cartesian': cart,
            'fractional': frac,
            'charge': float(params.get('charge') or 0.0),
            'mass': 0,
            'fixed': [False, False, False],
            'tag': 'framework',
        }
        atoms.append(atom)
        changed = [{'index': atom['index'], 'before': None, 'after': atom}]
        return self._result(old, atoms, params.get('project_id') or old.get('projectId') or 'default', self.name, changed)


class ExportEditedCIFTool(_BaseStructureEditTool):
    name = 'export_edited_cif'
    description = 'Export the current structure as a normalized CIF artifact without changing atoms.'
    schema_ = {'type': 'object', 'properties': {'structure_id': {'type': 'string'}}}

    async def execute(self, params: dict) -> ToolResult:
        old = _load_structure(params)
        atoms = copy.deepcopy(old.get('atoms') or [])
        return self._result(old, atoms, params.get('project_id') or old.get('projectId') or 'default', self.name, [])


class NaturalLanguageCIFEditTool(_BaseStructureEditTool):
    name = 'edit_cif_with_llm'
    description = (
        'Interpret a natural-language CIF atom edit request, then create a versioned edited CIF. '
        'Supports moving one atom, replacing an element, deleting selected atoms, and adding one atom. '
        'Use this when the user describes an atom edit in Chinese or English.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'structure_id': {'type': 'string'},
            'instruction': {'type': 'string', 'description': 'Natural language edit instruction.'},
            'selected_atom_indices': {'type': 'array', 'items': {'type': 'integer'}},
            'model': {'type': 'string'},
        },
        'required': ['instruction'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        text = str(params.get('instruction') or '').lower()
        if any(word in text for word in ('delete', 'remove', '删除', '删掉', '去掉', 'all ', '所有')):
            return RiskInfo('high', False, 'Natural-language CIF edit may delete or modify multiple atoms')
        return RiskInfo('medium', False, 'Natural-language CIF edit will create a new structure version')

    async def execute(self, params: dict) -> ToolResult:
        old = _load_structure(params)
        instruction = str(params.get('instruction') or '').strip()
        if not instruction:
            raise RuntimeError('instruction is required')
        plan = await _plan_natural_language_edit(instruction, old, params)
        operation = plan.get('operation')

        next_params = {
            **params,
            **{k: v for k, v in plan.items() if k != 'operation'},
            'structure': old,
            'structure_id': old.get('structureId') or old.get('structure_id'),
            'project_id': params.get('project_id') or old.get('projectId') or 'default',
        }
        if operation == 'update_atom_position':
            return await UpdateAtomPositionTool().execute(next_params)
        if operation == 'replace_atom_element':
            return await ReplaceAtomElementTool().execute(next_params)
        if operation == 'delete_atom':
            return await DeleteAtomTool().execute(next_params)
        if operation == 'add_atom':
            return await AddAtomTool().execute(next_params)
        raise RuntimeError(f'Unsupported natural-language CIF edit operation: {operation}')


async def _plan_natural_language_edit(instruction: str, structure: dict, params: dict) -> dict:
    llm_plan = await _plan_with_llm(instruction, structure, params)
    if llm_plan:
        return llm_plan
    fallback = _plan_with_regex(instruction, structure, params)
    if fallback:
        return fallback
    raise RuntimeError('Could not interpret CIF edit instruction. Please specify atom_index or coordinates more explicitly.')


async def _plan_with_llm(instruction: str, structure: dict, params: dict) -> dict | None:
    try:
        from ..services.model_router import ModelRouter
    except Exception:
        return None

    try:
        router = ModelRouter.get_default()
        models = router.all_models
        if not models:
            return None
        model_name = params.get('model') or models[0].name
        atoms = structure.get('atoms') or []
        atom_preview = [
            {
                'index': _atom_index(atom, i),
                'element': atom.get('element'),
                'label': atom.get('label'),
                'fractional': _atom_fractional(atom),
                'cartesian': _atom_cartesian(atom, structure.get('lattice')),
            }
            for i, atom in enumerate(atoms[:300])
        ]
        system = (
            'You convert natural-language crystal/CIF atom edits to strict JSON. '
            'Return ONLY JSON with one of these forms: '
            '{"operation":"update_atom_position","atom_index":int,"fractional":[x,y,z]} or '
            '{"operation":"update_atom_position","atom_index":int,"cartesian":[x,y,z]} or '
            '{"operation":"replace_atom_element","atom_index":int,"new_element":"N"} or '
            '{"operation":"delete_atom","atom_index":int} or {"operation":"delete_atom","element":"H"} or '
            '{"operation":"add_atom","new_element":"C","fractional":[x,y,z]}. '
            'If the user says "the 5th O", choose the fifth atom whose element is O from the atom list. '
            'Do not invent coordinates.'
        )
        response = await router.chat(
            model=str(model_name),
            system=system,
            messages=[{
                'role': 'user',
                'content': json.dumps({
                    'instruction': instruction,
                    'atoms': atom_preview,
                    'selected_atom_indices': params.get('selected_atom_indices') or [],
                }, ensure_ascii=False),
            }],
            temperature=0.0,
            max_tokens=1024,
        )
        content = str(response.get('content') or '').strip()
        plan = _extract_json_plan(content)
        return _validate_edit_plan(plan, structure) if plan else None
    except Exception:
        return None


def _extract_json_plan(content: str) -> dict | None:
    if not content:
        return None
    if '```' in content:
        match = re.search(r'```(?:json)?\s*(.*?)```', content, re.DOTALL)
        if match:
            content = match.group(1).strip()
    try:
        parsed = json.loads(content)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None


def _validate_edit_plan(plan: dict, structure: dict) -> dict:
    operation = plan.get('operation')
    allowed = {'update_atom_position', 'replace_atom_element', 'delete_atom', 'add_atom'}
    if operation not in allowed:
        raise RuntimeError(f'Unsupported edit operation from LLM: {operation}')
    if operation in {'update_atom_position', 'replace_atom_element', 'delete_atom'}:
        if plan.get('atom_index') is None and not plan.get('element') and not plan.get('label') and not plan.get('fractional_near'):
            raise RuntimeError('LLM edit plan did not include an atom selector')
    if operation == 'update_atom_position' and not isinstance(plan.get('fractional'), list) and not isinstance(plan.get('cartesian'), list):
        raise RuntimeError('LLM edit plan did not include target coordinates')
    if operation in {'replace_atom_element', 'add_atom'} and not plan.get('new_element'):
        raise RuntimeError('LLM edit plan did not include new_element')
    if plan.get('atom_index') is not None:
        atom_count = len(structure.get('atoms') or [])
        index = int(plan['atom_index'])
        if index < 0 or index >= atom_count:
            # Accept 1-based indices from LLMs if they are otherwise in range.
            if 1 <= index <= atom_count:
                plan['atom_index'] = index - 1
            else:
                raise RuntimeError(f'atom_index out of range: {index}')
    return plan


def _plan_with_regex(instruction: str, structure: dict, params: dict) -> dict | None:
    text = instruction.strip()
    selected = params.get('selected_atom_indices')
    selected_index = int(selected[0]) if isinstance(selected, list) and selected else None

    coords = _extract_coordinate_triplet(text)
    selector = _extract_atom_selector(text, structure)
    if selected_index is not None and selector.get('atom_index') is None:
        selector['atom_index'] = selected_index

    replace = re.search(r'(?:改成|替换为|replace(?:\s+\w+)?\s+with|to)\s*([A-Z][a-z]?)\b', text)
    if replace and selector:
        return {'operation': 'replace_atom_element', **selector, 'new_element': replace.group(1)}

    if coords and selector and re.search(r'(?:move|移动|移到|设为|position|坐标|fractional|cartesian)', text, re.IGNORECASE):
        key = 'cartesian' if re.search(r'(?:cartesian|笛卡尔)', text, re.IGNORECASE) else 'fractional'
        return {'operation': 'update_atom_position', **selector, key: coords}

    delete_match = re.search(r'(?:delete|remove|删除|删掉|去掉)(?:\s+all|\s+所有)?\s*([A-Z][a-z]?)?', text, re.IGNORECASE)
    if delete_match:
        element = delete_match.group(1)
        if element and re.search(r'(?:all|所有)', text, re.IGNORECASE):
            return {'operation': 'delete_atom', 'element': element}
        if selector:
            return {'operation': 'delete_atom', **selector}

    add_match = re.search(r'(?:add|添加|加入)\s*([A-Z][a-z]?)', text, re.IGNORECASE)
    if add_match and coords:
        key = 'cartesian' if re.search(r'(?:cartesian|笛卡尔)', text, re.IGNORECASE) else 'fractional'
        return {'operation': 'add_atom', 'new_element': add_match.group(1), key: coords}

    return None


def _extract_coordinate_triplet(text: str) -> list[float] | None:
    numbers = re.findall(r'[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?', text)
    if len(numbers) < 3:
        return None
    return [float(v) for v in numbers[-3:]]


def _extract_atom_selector(text: str, structure: dict) -> dict:
    atoms = structure.get('atoms') or []
    nth_element = re.search(r'第\s*(\d+)\s*个\s*([A-Z][a-z]?)', text)
    if not nth_element:
        nth_element = re.search(r'(?:the\s*)?(\d+)(?:st|nd|rd|th)?\s+([A-Z][a-z]?)\b', text, re.IGNORECASE)
    if nth_element:
        nth = int(nth_element.group(1))
        element = nth_element.group(2)
        matches = [i for i, atom in enumerate(atoms) if str(atom.get('element') or '').lower() == element.lower()]
        if 1 <= nth <= len(matches):
            return {'atom_index': matches[nth - 1]}

    atom_index = re.search(r'(?:atom|原子|index|编号)\s*#?\s*(\d+)', text, re.IGNORECASE)
    if atom_index:
        index = int(atom_index.group(1))
        if 1 <= index <= len(atoms):
            index -= 1
        return {'atom_index': index}

    label = re.search(r'(?:label|标签)\s*[:=]?\s*([A-Za-z][A-Za-z0-9_-]*)', text)
    if label:
        return {'label': label.group(1)}
    return {}
