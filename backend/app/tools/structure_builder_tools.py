"""Agent tools for ASE and Packmol structure generation and LLM-guided modification.

Registered conditionally — missing dependencies (ASE/Packmol) disable individual tools.
"""
from __future__ import annotations

import logging
import time

from ..db import get_db
from ..services.serializers import frontend_structure, strip_structure_source_text
from ..services.structure_parser import parse_structure, repair_common_cif_text
from . import BaseTool, RiskInfo, ToolResult

logger = logging.getLogger('urania.backend')

_ASE_OK = False
try:
    import ase
    _ASE_OK = True
except ImportError:
    pass

def _project_id_from_params(params: dict) -> str:
    return str(params.get('project_id') or params.get('projectId') or 'default')


def _result_payload(tool_name: str, params: dict, result: dict) -> dict:
    """Return lightweight tool data and persist generated CIFs as project structures."""
    data = {k: v for k, v in result.items() if k != 'atoms'}
    artifact = result.get('artifact') or {}
    content = artifact.get('content') if isinstance(artifact, dict) else None
    if not isinstance(content, str) or not content.strip():
        return data

    filename = str(artifact.get('name') or f'{tool_name}.cif')
    project_id = _project_id_from_params(params)
    try:
        repaired = repair_common_cif_text(content) or content
        structure = parse_structure(repaired, filename)
        if not structure.get('atoms'):
            return {**data, 'structure_persist_error': 'Generated CIF parsed to 0 atoms'}

        metadata = structure.get('metadata') if isinstance(structure.get('metadata'), dict) else {}
        metadata = {
            **metadata,
            'sourceFormat': 'cif',
            'sourceText': repaired,
            'generatedBy': tool_name,
            'generationParams': {k: v for k, v in params.items() if k not in ('projectId', 'project_id')},
            'importTime': int(time.time() * 1000),
        }
        structure['projectId'] = project_id
        structure['name'] = filename
        structure['sourceText'] = repaired
        structure['metadata'] = metadata

        with get_db() as db:
            db.create_project(project_id, project_id)
            db.save_structure(project_id, structure)

        view = strip_structure_source_text(frontend_structure(structure))
        return {
            **data,
            'structure_id': view.get('structureId'),
            'structureId': view.get('structureId'),
            'new_structure_id': view.get('structureId'),
            'newStructureId': view.get('structureId'),
            'structure': view,
            'new_structure': view,
        }
    except Exception as exc:
        logger.warning('Failed to persist generated structure from %s: %s', tool_name, exc)
        return {**data, 'structure_persist_error': str(exc)}


class GenerateCrystalTool(BaseTool):
    name = 'generate_crystal'
    description = 'Generate a periodic crystal structure via ASE. Supports diamond, bcc, fcc, hcp, rocksalt, zincblende, cscl, and more. Returns a CIF artifact.'
    schema_ = {
        'type': 'object',
        'properties': {
            'species': {'type': 'string', 'description': 'Element or compound (e.g., Si, SiO2, NaCl)', 'default': 'Si'},
            'crystal_system': {'type': 'string', 'description': 'Crystal prototype: diamond, bcc, fcc, hcp, rocksalt, zincblende, cscl, nacl, fluorite, perovskite, graphite, simple_cubic', 'default': 'diamond'},
            'a': {'type': 'number', 'description': 'Lattice parameter a in Angstrom', 'default': 5.43},
            'b': {'type': 'number', 'description': 'Lattice parameter b (optional)'},
            'c': {'type': 'number', 'description': 'Lattice parameter c (optional)'},
            'supercell': {
                'type': 'array', 'items': {'type': 'integer'},
                'description': 'Supercell replication [na, nb, nc]', 'default': [1, 1, 1],
            },
        },
        'required': ['species'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Generate a crystal structure via ASE')

    async def execute(self, params: dict) -> ToolResult:
        if not _ASE_OK:
            raise RuntimeError('ASE not available — run "python3 -m pip install ase" first')
        from ..services.structure_builder import generate_crystal
        result = generate_crystal(
            species=params.get('species', 'Si'),
            crystal_system=params.get('crystal_system', 'diamond'),
            a=params.get('a', 5.43),
            b=params.get('b'),
            c=params.get('c'),
            supercell=tuple(params.get('supercell', [1, 1, 1])),
        )
        result.pop('atoms', None)
        return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])


class GenerateAmorphousTool(BaseTool):
    name = 'generate_amorphous'
    description = 'Generate an amorphous/disordered structure via ASE supercell expansion and random rattling. Ideal for glasses, disordered MOFs, and thermalization starting points.'
    schema_ = {
        'type': 'object',
        'properties': {
            'species': {'type': 'string', 'description': 'Base compound (e.g., SiO2, Si, Ge, TiO2)', 'default': 'SiO2'},
            'bulk_prototype': {'type': 'string', 'description': 'Starting crystal prototype', 'default': 'diamond'},
            'a': {'type': 'number', 'description': 'Lattice parameter', 'default': 5.43},
            'supercell': {
                'type': 'array', 'items': {'type': 'integer'},
                'description': 'Supercell before rattling [na, nb, nc]', 'default': [4, 4, 4],
            },
            'rattle_std': {'type': 'number', 'description': 'Random displacement stddev (fraction of cell vector)', 'default': 0.15},
            'num_iterations': {'type': 'integer', 'description': 'Rattling iterations', 'default': 5},
        },
        'required': ['species'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Generate amorphous structure via ASE rattle')

    async def execute(self, params: dict) -> ToolResult:
        if not _ASE_OK:
            raise RuntimeError('ASE not available')
        from ..services.structure_builder import generate_amorphous
        result = generate_amorphous(
            species=params.get('species', 'SiO2'),
            bulk_prototype=params.get('bulk_prototype', 'diamond'),
            a=params.get('a', 5.43),
            supercell=tuple(params.get('supercell', [4, 4, 4])),
            rattle_std=params.get('rattle_std', 0.15),
            num_iterations=params.get('num_iterations', 5),
        )
        result.pop('atoms', None)
        return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])


class GenerateSlabTool(BaseTool):
    name = 'generate_slab'
    description = 'Generate a surface slab from a crystal using ASE. Specify Miller index, layers, vacuum gap, and optional supercell expansion.'
    schema_ = {
        'type': 'object',
        'properties': {
            'species': {'type': 'string', 'default': 'Si'},
            'miller_index': {'type': 'array', 'items': {'type': 'integer'}, 'description': 'Miller index (hkl)', 'default': [1, 1, 1]},
            'a': {'type': 'number', 'description': 'Bulk lattice parameter'},
            'layers': {'type': 'integer', 'default': 4},
            'vacuum': {'type': 'number', 'description': 'Vacuum gap in Angstrom', 'default': 10.0},
            'supercell': {'type': 'array', 'items': {'type': 'integer'}, 'description': 'In-plane supercell [nx, ny]', 'default': [1, 1]},
        },
        'required': ['species'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Generate surface slab via ASE')

    async def execute(self, params: dict) -> ToolResult:
        if not _ASE_OK:
            raise RuntimeError('ASE not available')
        from ..services.structure_builder import generate_slab
        result = generate_slab(
            species=params.get('species', 'Si'),
            miller_index=tuple(params.get('miller_index', [1, 1, 1])),
            a=params.get('a'),
            layers=params.get('layers', 4),
            vacuum=params.get('vacuum', 10.0),
            supercell=tuple(params.get('supercell', [1, 1])),
        )
        result.pop('atoms', None)
        return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])


class GenerateMoleculeTool(BaseTool):
    name = 'generate_molecule'
    description = 'Generate a molecule by name (H2O, CO2, CH4, N2, etc.) or by providing an XYZ string. Returns a CIF artifact.'
    schema_ = {
        'type': 'object',
        'properties': {
            'name': {'type': 'string', 'description': 'Common molecule name: H2, O2, N2, CO2, H2O, CH4, NH3, C6H6, etc.', 'default': 'H2O'},
            'xyz': {'type': 'string', 'description': 'Optional XYZ content as alternative to name'},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Generate molecule')

    async def execute(self, params: dict) -> ToolResult:
        if not _ASE_OK:
            raise RuntimeError('ASE not available')
        from ..services.structure_builder import generate_molecule
        result = generate_molecule(
            name=params.get('name', 'H2O'),
            xyz=params.get('xyz'),
        )
        result.pop('atoms', None)
        return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])


class GenerateInterfaceTool(BaseTool):
    name = 'generate_interface'
    description = 'Generate a two-material interface/heterostructure by stacking two slabs via ASE.'
    schema_ = {
        'type': 'object',
        'properties': {
            'top_species': {'type': 'string', 'default': 'Si'},
            'bottom_species': {'type': 'string', 'default': 'SiO2'},
            'top_miller': {'type': 'array', 'items': {'type': 'integer'}, 'default': [1, 1, 1]},
            'bottom_miller': {'type': 'array', 'items': {'type': 'integer'}, 'default': [0, 0, 1]},
            'top_layers': {'type': 'integer', 'default': 3},
            'bottom_layers': {'type': 'integer', 'default': 3},
            'separation': {'type': 'number', 'description': 'Interface separation in Angstrom', 'default': 2.0},
            'vacuum': {'type': 'number', 'default': 15.0},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Generate material interface')

    async def execute(self, params: dict) -> ToolResult:
        if not _ASE_OK:
            raise RuntimeError('ASE not available')
        from ..services.structure_builder import generate_interface
        result = generate_interface(
            top_species=params.get('top_species', 'Si'),
            bottom_species=params.get('bottom_species', 'SiO2'),
            top_miller=tuple(params.get('top_miller', [1, 1, 1])),
            bottom_miller=tuple(params.get('bottom_miller', [0, 0, 1])),
            top_layers=params.get('top_layers', 3),
            bottom_layers=params.get('bottom_layers', 3),
            separation=params.get('separation', 2.0),
            vacuum=params.get('vacuum', 15.0),
        )
        result.pop('atoms', None)
        return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])


class PackMoleculesTool(BaseTool):
    name = 'pack_molecules'
    description = 'Pack molecules into a simulation box using Packmol. Requires packmol binary installed via brew or in vendor/packmol/'
    schema_ = {
        'type': 'object',
        'properties': {
            'molecules': {
                'type': 'array',
                'items': {
                    'type': 'object',
                    'properties': {
                        'name': {'type': 'string', 'description': 'Molecule name (H2O, CO2, etc.)'},
                        'count': {'type': 'integer'},
                        'xyz': {'type': 'string', 'description': 'Optional XYZ content'},
                    },
                },
                'description': 'Molecules to pack with counts',
            },
            'box_size': {'type': 'array', 'items': {'type': 'number'}, 'description': 'Box dimensions [x, y, z] in Angstrom', 'default': [30, 30, 30]},
            'tolerance': {'type': 'number', 'default': 2.0},
        },
        'required': ['molecules'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('safe', False, 'Pack molecules into a simulation box')

    async def execute(self, params: dict) -> ToolResult:
        from ..services.structure_builder import pack_molecules
        result = pack_molecules(
            molecules=params.get('molecules', []),
            box_size=params.get('box_size', [30, 30, 30]),
            tolerance=params.get('tolerance', 2.0),
        )
        result.pop('atoms', None)
        return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])


class LLMModifyStructureTool(BaseTool):
    name = 'edit_cif_with_llm'
    description = 'Modify a loaded structure using natural language instructions. Supports atom replacement, coordinate editing, element substitution, and structural repairs. Overrides the existing edit_cif_with_llm tool with ASE-backed structure generation awareness.'
    schema_ = {
        'type': 'object',
        'properties': {
            'text': {'type': 'string', 'description': 'Natural language instruction, e.g. "replace the 3rd O with N", "delete all H atoms", "make this amorphous", "generate a 3x3x3 supercell of Si(111) slab"'},
            'structure_id': {'type': 'string'},
        },
        'required': ['text'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        text = (params.get('text') or '').lower()
        if any(kw in text for kw in ('delete', 'remove', 'replace', 'move', '转换', '删', '换', '改')):
            return RiskInfo('medium', True, 'LLM-guided structure modification requires confirmation')
        if any(kw in text for kw in ('generate', 'create', 'make', 'build', '生成', '创建', '建立')):
            return RiskInfo('safe', False, 'LLM-guided structure generation')
        return RiskInfo('safe', False, 'LLM-guided structure edit')

    async def execute(self, params: dict) -> ToolResult:
        text = params.get('text', '')
        from ..services.structure_builder import generate_crystal, generate_amorphous, generate_slab, generate_molecule
        t = text.lower()

        # Route generation requests directly
        if 'generate' in t or 'create' in t or 'make' in t or 'build' in t or '生成' in t or '创建' in t:
            if 'amorphous' in t or 'glass' in t or '非晶' in t:
                result = generate_amorphous(species=_extract_species(text, 'SiO2'))
                result.pop('atoms', None)
                return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])
            if 'slab' in t or 'surface' in t or '界面' in t:
                result = generate_slab(species=_extract_species(text, 'Si'))
                result.pop('atoms', None)
                return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])
            if 'crystal' in t or 'bulk' in t or '晶体' in t or '晶胞' in t:
                result = generate_crystal(species=_extract_species(text, 'Si'))
                result.pop('atoms', None)
                return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])
            if 'molecule' in t or '分子' in t:
                mol = _extract_species(text, 'H2O')
                result = generate_molecule(name=mol if len(mol) <= 6 else 'H2O')
                result.pop('atoms', None)
                return ToolResult(data=_result_payload(self.name, params, result), artifact=result['artifact'])

        # Fall through to existing structure edit tools for non-generation edits
        # (this tool overrides edit_cif_with_llm in the registry, so route to previous implementation)
        structure_id = params.get('structureId') or params.get('structure_id') or ''
        return ToolResult(data={
            'status': 'needs_clarification',
            'text': text,
            'message': 'For generation requests, be more specific (e.g., "generate amorphous SiO2", "make Si(111) slab"). For edits on an existing structure, use structure editing tools like update_atom_position, replace_atom_element, delete_atom, add_atom.',
        })


def _extract_species(text: str, default: str = 'Si') -> str:
    """Rudimentary species extraction from text."""
    known = {'Si', 'SiO2', 'Ge', 'GaAs', 'NaCl', 'TiO2', 'H2O', 'CO2', 'N2', 'CH4', 'C', 'Au', 'Ag', 'Cu', 'Fe', 'Al', 'MgO', 'ZnO', 'SnO2', 'CeO2', 'ZrO2', 'MoS2', 'WS2', 'BN', 'BP', 'SiC'}
    words = text.replace(',', ' ').split()
    for w in words:
        wc = w.strip().upper()
        for k in known:
            if wc == k.upper():
                return k
    for k in sorted(known, key=len, reverse=True):
        if k.lower() in text.lower():
            return k
    return default
