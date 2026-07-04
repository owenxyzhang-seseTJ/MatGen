"""Scene-state and structure-inspection tools for Urania visual workflows."""
from __future__ import annotations

import math
from typing import Any

from . import BaseTool, ToolResult


def _atoms(params: dict) -> list[dict]:
    structure = params.get('structure') or {}
    atoms = structure.get('atoms') or []
    if not isinstance(atoms, list):
        return []
    return atoms


def _lattice(params: dict) -> dict:
    structure = params.get('structure') or {}
    lattice = structure.get('lattice') or {}
    return lattice if isinstance(lattice, dict) else {}


def _atom_index(atom: dict, fallback: int) -> int:
    try:
        return int(atom.get('index'))
    except (TypeError, ValueError):
        return fallback


def _fractional(atom: dict) -> list[float]:
    value = atom.get('fractional')
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    return [
        float(atom.get('x') or atom.get('fracX') or atom.get('fract_x') or 0),
        float(atom.get('y') or atom.get('fracY') or atom.get('fract_y') or 0),
        float(atom.get('z') or atom.get('fracZ') or atom.get('fract_z') or 0),
    ]


def _cartesian(atom: dict, lattice: dict) -> list[float]:
    value = atom.get('cartesian')
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    frac = _fractional(atom)
    a, b, c = _vectors(lattice)
    return [
        frac[0] * a[0] + frac[1] * b[0] + frac[2] * c[0],
        frac[0] * a[1] + frac[1] * b[1] + frac[2] * c[1],
        frac[0] * a[2] + frac[1] * b[2] + frac[2] * c[2],
    ]


def _vectors(lattice: dict) -> list[list[float]]:
    raw = lattice.get('vectors') if isinstance(lattice.get('vectors'), list) else None
    if raw and len(raw) >= 3:
        return [[float(v) for v in raw[i][:3]] for i in range(3)]
    return [
        [float(lattice.get('a') or 20.0), 0.0, 0.0],
        [0.0, float(lattice.get('b') or 20.0), 0.0],
        [0.0, 0.0, float(lattice.get('c') or 20.0)],
    ]


def _element_counts(atoms: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for atom in atoms:
        element = str(atom.get('element') or atom.get('symbol') or 'X')
        counts[element] = counts.get(element, 0) + 1
    return counts


AtomRef = tuple[int, dict]


def _select_atoms(atoms: list[dict], params: dict) -> list[AtomRef]:
    selected: list[AtomRef] = list(enumerate(atoms))
    if params.get('atom_indices') is not None:
        wanted = {int(value) for value in params.get('atom_indices') or []}
        selected = [(i, atom) for i, atom in selected if _atom_index(atom, i) in wanted or i in wanted]
    if params.get('atom_index') is not None:
        wanted = int(params.get('atom_index'))
        selected = [(i, atom) for i, atom in selected if _atom_index(atom, i) == wanted or i == wanted]
    if params.get('element'):
        element = str(params.get('element')).lower()
        selected = [
            (i, atom) for i, atom in selected
            if str(atom.get('element') or atom.get('symbol') or '').lower() == element
        ]
    if params.get('label'):
        label = str(params.get('label'))
        selected = [
            (i, atom) for i, atom in selected
            if str(atom.get('label') or atom.get('siteLabel') or '') == label
        ]
    return selected


def _summaries(atom_refs: list[AtomRef], lattice: dict) -> list[dict[str, Any]]:
    return [_atom_summary(atom, i, lattice) for i, atom in atom_refs]


def _indices(atom_refs: list[AtomRef]) -> list[int]:
    return [_atom_index(atom, i) for i, atom in atom_refs]


def _atom_summary(atom: dict, fallback: int, lattice: dict) -> dict[str, Any]:
    return {
        'index': _atom_index(atom, fallback),
        'element': atom.get('element') or atom.get('symbol') or 'X',
        'label': atom.get('label') or atom.get('siteLabel'),
        'fractional': _fractional(atom),
        'cartesian': _cartesian(atom, lattice),
        'charge': atom.get('charge'),
    }


class GetSceneStateTool(BaseTool):
    name = 'get_scene_state'
    description = 'Return the current structure scene state: atoms, lattice, formula, element counts, and selected atom summary.'
    schema_ = {
        'type': 'object',
        'properties': {
            'include_atoms': {'type': 'boolean', 'default': True},
            'element': {'type': 'string'},
            'atom_index': {'type': 'integer'},
            'atom_indices': {'type': 'array', 'items': {'type': 'integer'}},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        structure = params.get('structure') or {}
        atoms = _atoms(params)
        lattice = _lattice(params)
        selected = _select_atoms(atoms, params)
        include_atoms = bool(params.get('include_atoms', True))
        data = {
            'structure_id': structure.get('structureId') or structure.get('structure_id'),
            'name': structure.get('name'),
            'version': structure.get('version', 1),
            'source_format': structure.get('sourceFormat') or structure.get('source_format'),
            'formula': (structure.get('metadata') or {}).get('formula'),
            'atom_count': len(atoms),
            'element_counts': _element_counts(atoms),
            'lattice': lattice,
            'selected_count': len(selected),
            'selected_atom_indices': _indices(selected),
        }
        if include_atoms:
            data['atoms'] = _summaries(selected or list(enumerate(atoms)), lattice)
        return ToolResult(data=data)


class SelectAtomsTool(BaseTool):
    name = 'select_atoms'
    description = 'Select atoms by element, label, atom_index, or atom_indices and return indices for viewer highlighting or follow-up edits.'
    schema_ = {
        'type': 'object',
        'properties': {
            'element': {'type': 'string'},
            'label': {'type': 'string'},
            'atom_index': {'type': 'integer'},
            'atom_indices': {'type': 'array', 'items': {'type': 'integer'}},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        atoms = _atoms(params)
        lattice = _lattice(params)
        selected = _select_atoms(atoms, params)
        selected_indices = _indices(selected)
        return ToolResult(data={
            'count': len(selected),
            'atom_indices': selected_indices,
            'atoms': _summaries(selected, lattice),
            'viewer_action': {
                'type': 'highlight_atoms',
                'atom_indices': selected_indices,
            },
        })


class MeasureDistanceTool(BaseTool):
    name = 'measure_distance'
    description = 'Measure Cartesian distance in Angstrom between two atoms in the current structure.'
    schema_ = {
        'type': 'object',
        'properties': {
            'atom_index_a': {'type': 'integer'},
            'atom_index_b': {'type': 'integer'},
        },
        'required': ['atom_index_a', 'atom_index_b'],
    }

    async def execute(self, params: dict) -> ToolResult:
        atoms = _atoms(params)
        lattice = _lattice(params)
        a = _find_atom(atoms, int(params['atom_index_a']))
        b = _find_atom(atoms, int(params['atom_index_b']))
        if a is None or b is None:
            raise RuntimeError('Both atom_index_a and atom_index_b must match atoms in the current structure')
        ca = _cartesian(a[1], lattice)
        cb = _cartesian(b[1], lattice)
        distance = math.dist(ca, cb)
        return ToolResult(data={
            'atom_index_a': _atom_index(a[1], a[0]),
            'atom_index_b': _atom_index(b[1], b[0]),
            'distance_angstrom': distance,
            'atoms': [_atom_summary(a[1], a[0], lattice), _atom_summary(b[1], b[0], lattice)],
            'viewer_action': {
                'type': 'measure_distance',
                'atom_indices': [_atom_index(a[1], a[0]), _atom_index(b[1], b[0])],
                'distance_angstrom': distance,
            },
        })


class CheckHostGuestContactTool(BaseTool):
    name = 'check_host_guest_contact'
    description = 'Find nearest contacts between guest atom indices and the host framework atoms.'
    schema_ = {
        'type': 'object',
        'properties': {
            'guest_atom_indices': {'type': 'array', 'items': {'type': 'integer'}},
            'max_contacts': {'type': 'integer', 'default': 10},
        },
        'required': ['guest_atom_indices'],
    }

    async def execute(self, params: dict) -> ToolResult:
        atoms = _atoms(params)
        lattice = _lattice(params)
        guest_indices = {int(value) for value in params.get('guest_atom_indices') or []}
        guest = [(i, atom) for i, atom in enumerate(atoms) if _atom_index(atom, i) in guest_indices or i in guest_indices]
        host = [(i, atom) for i, atom in enumerate(atoms) if (i, atom) not in guest]
        contacts = []
        for gi, guest_atom in guest:
            gc = _cartesian(guest_atom, lattice)
            for hi, host_atom in host:
                contacts.append({
                    'guest_atom_index': _atom_index(guest_atom, gi),
                    'host_atom_index': _atom_index(host_atom, hi),
                    'guest_element': guest_atom.get('element') or guest_atom.get('symbol') or 'X',
                    'host_element': host_atom.get('element') or host_atom.get('symbol') or 'X',
                    'distance_angstrom': math.dist(gc, _cartesian(host_atom, lattice)),
                })
        contacts.sort(key=lambda item: item['distance_angstrom'])
        max_contacts = max(1, int(params.get('max_contacts') or 10))
        return ToolResult(data={
            'guest_atom_indices': sorted(guest_indices),
            'nearest_contacts': contacts[:max_contacts],
            'min_distance_angstrom': contacts[0]['distance_angstrom'] if contacts else None,
        })


class RecommendAdsorptionCandidatesTool(BaseTool):
    name = 'recommend_adsorption_candidates'
    description = 'Recommend simple candidate adsorption anchor atoms/sites from the current structure for follow-up RASPA or VASP setup.'
    schema_ = {
        'type': 'object',
        'properties': {
            'guest': {'type': 'string', 'default': 'N2'},
            'max_candidates': {'type': 'integer', 'default': 8},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        atoms = _atoms(params)
        lattice = _lattice(params)
        priority = {'O': 0, 'N': 1, 'F': 2, 'Cl': 3, 'S': 4, 'Cu': 5, 'Zn': 6, 'Fe': 7, 'Cr': 8}
        scored = []
        for i, atom in enumerate(atoms):
            element = str(atom.get('element') or atom.get('symbol') or 'X')
            if element in {'H', 'C'}:
                continue
            scored.append((priority.get(element, 50), i, atom))
        scored.sort(key=lambda item: (item[0], item[1]))
        max_candidates = max(1, int(params.get('max_candidates') or 8))
        candidates = []
        for rank, (_, i, atom) in enumerate(scored[:max_candidates], start=1):
            candidates.append({
                'id': f'site_{rank}',
                'anchor_atom_index': _atom_index(atom, i),
                'anchor_element': atom.get('element') or atom.get('symbol') or 'X',
                'guest': params.get('guest') or 'N2',
                'fractional': _fractional(atom),
                'cartesian': _cartesian(atom, lattice),
                'reason': 'polar or metal atom near framework adsorption site',
                'selected_for_vasp': False,
            })
        return ToolResult(data={
            'guest': params.get('guest') or 'N2',
            'candidate_count': len(candidates),
            'candidates': candidates,
        })


def _find_atom(atoms: list[dict], wanted: int) -> tuple[int, dict] | None:
    for i, atom in enumerate(atoms):
        if _atom_index(atom, i) == wanted or i == wanted:
            return i, atom
    return None
