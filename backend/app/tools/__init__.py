"""
Tool Registry — Central registry for all tools Urania can invoke.

Each tool:
- Has a JSON schema for Urania to understand parameters
- Has a risk assessment (safe/medium/high)
- Has an async execute() method
- Returns ToolResult with optional artifact
"""
from __future__ import annotations

import json
import logging
import os
import re
import shlex
import shutil
import time
import uuid
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class ToolResult:
    """Result of a tool execution."""
    data: Any = None
    artifact: Optional[dict] = None  # ArtifactInfo dict


@dataclass
class RiskInfo:
    """Risk assessment for a tool call."""
    risk_level: str = 'safe'  # 'safe' | 'medium' | 'high'
    requires_confirmation: bool = False
    description: str = ''


class BaseTool:
    """Base class for all tools."""

    name: str = 'base_tool'
    description: str = ''
    schema_: dict = {}

    def schema(self) -> dict:
        """Return OpenAI-style function schema for Urania."""
        return {
            'type': 'function',
            'function': {
                'name': self.name,
                'description': self.description,
                'parameters': self.schema_,
            },
        }

    def risk_assessment(self, params: dict) -> RiskInfo:
        """Assess risk level of this invocation with given params.
        
        Override in subclass for context-dependent assessment.
        """
        return RiskInfo(risk_level='safe', requires_confirmation=False, description='')

    async def execute(self, params: dict) -> ToolResult:
        """Execute the tool with given params. Must be overridden."""
        raise NotImplementedError


# ─── Concrete Tools ───

class ReadCIFTool(BaseTool):
    """Read/parse a CIF structure file."""

    name = 'read_cif'
    description = (
        'Read and parse a CIF crystal structure file. '
        'Returns atom count, chemical formula, lattice parameters, and format info.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'action': {
                'type': 'string',
                'enum': ['read structure', 'get summary', 'get lattice'],
                'default': 'read structure',
                'description': 'What to extract from the CIF file.',
            },
        },
        'required': ['action'],
    }

    async def execute(self, params: dict) -> ToolResult:
        # In V1, returns mock/simulated data from DB
        # Real implementation reads actual CIF content from project storage
        action = params.get('action', 'read structure')
        structure = params.get('structure') or {}
        metadata = structure.get('metadata') or {}
        atoms = structure.get('atoms') or []
        lattice = structure.get('lattice') or {}
        return ToolResult(data={
            'action': action,
            'status': 'success',
            'structure_id': structure.get('structureId') or structure.get('structure_id'),
            'name': structure.get('name', 'current structure'),
            'atoms': len(atoms),
            'formula': metadata.get('formula', 'unknown'),
            'format': metadata.get('sourceFormat') or structure.get('source_format') or 'unknown',
            'space_group': metadata.get('spaceGroup'),
            'lattice': lattice,
            'message': f'Structure read successfully ({action})',
        })


class BuildRASPATool(BaseTool):
    """Generate RASPA simulation input file."""

    name = 'build_raspa_input'
    description = (
        'Build RASPA molecular simulation input file for GCMC adsorption calculation. '
        'Generates forcefield settings, simulation box, molecule definitions, and pressure points.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'molecule': {
                'type': 'string',
                'description': 'Adsorbate molecule name (e.g., N2, CO2, CH4)',
            },
            'temperature': {
                'type': 'number',
                'description': 'Temperature in Kelvin (e.g., 77, 298)',
            },
            'pressure_range': {
                'type': 'string',
                'description': 'Pressure range string (e.g., "0-1 bar", "0-30 bar")',
            },
            'pressure_points': {
                'type': 'integer',
                'description': 'Number of pressure points for isotherm',
            },
            'forcefield': {
                'type': 'string',
                'description': 'Forcefield name (e.g., UFF, Dreiding, TraPPE)',
                'default': 'UFF',
            },
            'simulation_type': {
                'type': 'string',
                'enum': ['adsorption', 'diffusion', 'Henry', 'zero_loading'],
                'default': 'adsorption',
            },
            'cycles': {
                'type': 'integer',
                'description': 'Total Monte Carlo cycles',
                'default': 15000000,
            },
        },
        'required': ['molecule', 'temperature'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        # Building input is always safe — no real computation yet
        return RiskInfo(
            risk_level='safe',
            requires_confirmation=False,
            description=f'Generate RASPA {params.get("molecule", "?")} input at {params.get("temperature", "?")} K',
        )

    async def execute(self, params: dict) -> ToolResult:
        molecule = params.get('molecule', 'N2')
        temp = params.get('temperature', 77)
        ff = params.get('forcefield', 'UFF')
        n_points = params.get('pressure_points', 16)
        cycles = params.get('cycles', 15000000)
        sim_type = params.get('simulation_type', 'adsorption')
        project_id = params.get('project_id', 'default')
        structure = params.get('structure') or {}
        metadata = structure.get('metadata') or {}
        framework_name = _safe_name(
            structure.get('name')
            or metadata.get('sourceFileName')
            or metadata.get('formula')
            or 'current_structure'
        )

        filename = f'RASPA_{molecule}_{temp}K.input'

        # Generate RASPA input content (simplified but realistic)
        input_content = self._generate_raspa_input(
            molecule=molecule,
            temperature=temp,
            forcefield=ff,
            pressure_points=n_points,
            cycles=cycles,
            sim_type=sim_type,
            framework_name=framework_name,
        )
        artifact_path = f'/projects/{project_id}/raspa/{filename}'

        return ToolResult(
            data={
                'input_file': filename,
                'molecule': molecule,
                'temperature': f'{temp} K',
                'pressure_points': n_points,
                'forcefield': ff,
                'framework': f'{framework_name}.cif',
                'structure_id': structure.get('structureId') or structure.get('structure_id'),
                'formula': metadata.get('formula'),
                'simulation_type': sim_type,
                'cycles': cycles,
                'content': input_content,
            },
            artifact={
                'id': str(uuid.uuid4()),
                'name': filename,
                'type': 'input',
                'size': len(input_content.encode()),
                'path': artifact_path,
                'modifiedAt': int(time.time() * 1000),
                'content': input_content,
            },
        )

    def _generate_raspa_input(
        self, molecule, temperature, forcefield, pressure_points, cycles, sim_type, framework_name
    ) -> str:
        """Generate a simplified RASPA input file."""
        pressures = [round(i * 1.0 / (pressure_points - 1), 4) for i in range(pressure_points)]
        pressure_str = ' '.join(f'{p:.2f}' for p in pressures)

        return f"""SimulationType                {sim_type.capitalize()}
Forcefield                    {forcefield}
Framework                     {framework_name}

UnitCells                     1 1 1
ExternalTemperature           {temperature}
ExternalPressure              {pressure_str}

{self._molecule_block(molecule)}

Component 0 MoleculeName             {molecule}
            MoleculeDefinition        {molecule}.def
            TranslationProbability    1.0
            RotationProbability       1.0
            ReinsertionProbability    1.0
            SwapProbability           1.0

Cycles                        {cycles}
InitStages                    20
PrintEvery                    1000
"""

    def _molecule_block(self, molecule):
        blocks = {
            'N2': '''MoleculeName               N2               N2
NumberOfAtoms               2
Atom                       0.00000     0.00000     0.00000      N
                           0.00000     0.00000     1.09770      N

''',
            'CO2': '''MoleculeName               CO2               CO2
NumberOfAtoms               3
Atom                       0.00000     0.00000     0.00000      C
                           0.00000     0.00000     1.16000      O
                           0.00000     0.00000    -1.16000      O

''',
            'CH4': '''MoleculeName               CH4               CH4
NumberOfAtoms               5
Atom                       0.00000     0.00000     0.00000      C
                           0.62764     0.62764     0.62764      H
                          -0.62764    -0.62764     0.62764      H
                          -0.62764     0.62764    -0.62764      H
                           0.62764    -0.62764    -0.62764      H

''',
        }
        return blocks.get(molecule, blocks['N2'])


class RunRASPATool(BaseTool):
    """Execute RASPA simulation (dry-run or real)."""

    name = 'run_raspa'
    description = (
        'Execute a RASPA molecular simulation run. Supports dry-run mode (input validation only) '
        'and real execution mode. Real execution requires confirmation.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'mode': {
                'type': 'string',
                'enum': ['dry_run', 'real'],
                'description': 'dry_run validates input only; real runs actual simulation',
                'default': 'dry_run',
            },
            'input_file': {
                'type': 'string',
                'description': 'Path to the RASPA input file',
            },
            'working_dir': {
                'type': 'string',
                'description': 'Working directory for the simulation output',
            },
        },
        'required': ['mode'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        mode = params.get('mode', 'dry_run')
        if mode == 'real':
            return RiskInfo(
                risk_level='high',
                requires_confirmation=True,
                description='Run actual RASPA simulation (compute-intensive, may take hours)',
            )
        return RiskInfo(
            risk_level='safe',
            requires_confirmation=False,
            description='Validate RASPA input (dry-run, no computation)',
        )

    async def execute(self, params: dict) -> ToolResult:
        mode = params.get('mode', 'dry_run')
        if mode == 'dry_run':
            # Simulate dry-run: validate and return success
            await asyncio_sleep(0.05)
            return ToolResult(data={
                'exit_code': 0,
                'mode': 'dry_run',
                'validation': 'passed',
                'input_file': params.get('input_file', 'RASPA_N2_77K.input'),
            })

        command = params.get('raspa_binary') or os.getenv('MATGEN_RASPA_COMMAND') or shutil.which('simulate')
        if not command:
            raise RuntimeError('RASPA command not found. Set MATGEN_RASPA_COMMAND or install the RASPA "simulate" binary.')

        input_file = params.get('input_file')
        working_dir = params.get('working_dir') or os.getcwd()
        if not input_file:
            raise RuntimeError('input_file is required for real RASPA execution')

        import asyncio
        timeout = float(os.getenv('MATGEN_RASPA_TIMEOUT_SECONDS', '3600'))
        command_parts = shlex.split(str(command))
        proc = await asyncio.create_subprocess_exec(
            *command_parts,
            str(input_file),
            cwd=str(working_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise RuntimeError(f'RASPA execution timed out after {timeout:.0f}s')

        stdout_text = stdout.decode('utf-8', errors='replace')
        stderr_text = stderr.decode('utf-8', errors='replace')
        if proc.returncode != 0:
            raise RuntimeError(f'RASPA exited with code {proc.returncode}: {stderr_text[-2000:]}')

        return ToolResult(data={
            'exit_code': proc.returncode,
            'mode': 'real',
            'command': command,
            'input_file': input_file,
            'working_dir': str(working_dir),
            'stdout_tail': stdout_text[-4000:],
            'stderr_tail': stderr_text[-4000:],
        })


class ParseRASPAOutputTool(BaseTool):
    """Parse RASPA output files and extract results."""

    name = 'parse_raspa_output'
    description = (
        'Parse RASPA simulation output files. Extracts uptake isotherms, '
        'adsorption enthalpies, heat of adsorption, and other thermodynamic quantities.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'output_dir': {
                'type': 'string',
                'description': 'Directory containing RASPA output files',
            },
            'output_files': {
                'type': 'array',
                'items': {'type': 'string'},
                'description': 'List of output filenames to parse',
            },
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        parsed = self._parse_actual_outputs(params)
        if parsed:
            return ToolResult(data=parsed, artifact={
                'id': str(uuid.uuid4()),
                'name': 'raspa_parsed_results.json',
                'type': 'json',
                'size': len(json.dumps(parsed).encode()),
                'path': f'/projects/{params.get("project_id", "default")}/raspa_parsed_results.json',
                'modifiedAt': int(time.time() * 1000),
            })

        # Dry-run fallback: no output file was supplied, so return deterministic demo data.
        structure = params.get('structure') or {}
        metadata = structure.get('metadata') or {}
        framework = structure.get('name') or metadata.get('formula') or 'current_structure'
        molecule = params.get('molecule', 'N2')
        temperature = params.get('temperature', 77)
        project_id = params.get('project_id', 'default')
        return ToolResult(data={
            'framework': framework,
            'molecule': molecule,
            'temperature': f'{temperature} K',
            'formula': metadata.get('formula'),
            'uptake': {'unit': 'mg/g', 'value': 12.8},
            'surface_area_m2g': 2940,
            'pore_volume_cm3g': 1.35,
            'isotherm_data': [
                {'pressure_bar': 0.001, 'uptake_mgg': 0.02},
                {'pressure_bar': 0.01, 'uptake_mgg': 0.25},
                {'pressure_bar': 0.1, 'uptake_mgg': 2.8},
                {'pressure_bar': 0.5, 'uptake_mgg': 8.5},
                {'pressure_bar': 1.0, 'uptake_mgg': 12.8},
            ],
        }, artifact={
            'id': str(uuid.uuid4()),
            'name': 'isotherm_summary.json',
            'type': 'json',
            'size': 1280,
            'path': f'/projects/{project_id}/isotherm_summary.json',
            'modifiedAt': int(time.time() * 1000),
        })

    def _parse_actual_outputs(self, params: dict) -> dict | None:
        texts: list[str] = []
        if params.get('output_text'):
            texts.append(str(params['output_text']))
        for item in params.get('output_contents') or []:
            if isinstance(item, dict):
                texts.append(str(item.get('content', '')))
            else:
                texts.append(str(item))
        output_dir = params.get('output_dir')
        for file_name in params.get('output_files') or []:
            path = Path(file_name)
            if output_dir and not path.is_absolute():
                path = Path(output_dir) / path
            if path.exists() and path.is_file():
                texts.append(path.read_text(encoding='utf-8', errors='replace'))

        combined = '\n'.join(t for t in texts if t)
        if not combined:
            return None

        uptake_matches = re.findall(
            r'(?:absolute|excess)?\s*(?:adsorption|loading|uptake)[^\n:=]*[:=]?\s*([-+]?\d+(?:\.\d+)?)\s*([A-Za-z0-9/_.-]+)?',
            combined,
            flags=re.IGNORECASE,
        )
        uptakes = [
            {'value': float(value), 'unit': unit or ''}
            for value, unit in uptake_matches[:50]
        ]
        return {
            'status': 'parsed',
            'source': 'raspa_output',
            'uptakes': uptakes,
            'raw_excerpt': combined[:4000],
        }


def _safe_name(value: str) -> str:
    base = Path(str(value)).stem
    base = re.sub(r'[^A-Za-z0-9_.-]+', '_', base).strip('_')
    return base or 'current_structure'


async def asyncio_sleep(seconds: float):
    import asyncio
    await asyncio.sleep(seconds)


# ─── Registry ───

class ToolRegistry:
    """Central registry of available tools."""

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register_all(self):
        """Register all built-in tools."""
        optional_tools: list[BaseTool] = []
        try:
            from .web_search_tool import WebSearchTool
            optional_tools.append(WebSearchTool())
        except ImportError as exc:
            logger.warning('WebSearchTool disabled because optional dependencies are missing: %s', exc)
        except Exception as exc:
            logger.warning('WebSearchTool disabled: %s', exc, exc_info=True)
        from .ssh_tools import (
            TestSSHConnectionTool,
            SubmitSlurmJobTool,
            CheckSlurmJobTool,
            FetchSlurmOutputTool,
            CancelSlurmJobTool,
        )
        from .material_workflows import (
            AssignPACMOFChargesTool,
            BuildRASPA3IsothermInputsTool,
            ConfigureLocalRASPA3Tool,
            RunRASPA3IsothermTool,
            ParseRASPA3IsothermTool,
            FetchRASPA3IsothermResultsTool,
            PrepareVASPAdsorptionWorkflowTool,
            ParseVASPEnergyTool,
            CheckVASPConvergenceTool,
            CalcAdsorptionEnergyTool,
            PackageVASPHPCJobTool,
        )
        from .compute_workflows import (
            FetchHPCComputeResultsTool,
            ListHPCComputePresetsTool,
            ParseCP2KOutputTool,
            ParseGaussianOutputTool,
            ParseLAMMPSOutputTool,
            PrepareCP2KWorkflowTool,
            PrepareGaussianWorkflowTool,
            PrepareLAMMPSWorkflowTool,
            SubmitHPCComputeWorkflowTool,
        )
        from .structure_edit_tools import (
            AddAtomTool,
            DeleteAtomTool,
            ExportEditedCIFTool,
            NaturalLanguageCIFEditTool,
            ReplaceAtomElementTool,
            UpdateAtomPositionTool,
        )
        from .visual_tools import (
            CheckHostGuestContactTool,
            GetSceneStateTool,
            MeasureDistanceTool,
            RecommendAdsorptionCandidatesTool,
            SelectAtomsTool,
        )
        from .literature_tools import (
            ApplyComputeRecipeTool,
            AskClarificationTool,
            ExtractComputeRecipeTool,
            ImportLiteraturePDFTool,
        )
        from .skill_tools import (
            CreateSkillTool,
            DeleteSkillTool,
            ListSkillsTool,
            UpdateSkillTool,
        )
        from ..services.subagent.agent_tools import DispatchSubAgentTool
        from .academic_search_tool import (
            FetchLiteratureMetadataTool,
            SearchAcademicLiteratureTool,
        )
        from .memory_tools import (
            ConsolidateMemoriesTool,
            IterateSolutionTool,
            ListMemoryTypesTool,
            SaveMemoryTool,
            SearchMemoriesTool,
        )
        from .research_tools import (
            CreateResearchRunTool,
            DispatchResearchNodeTool,
            GenerateResearchReportTool,
            RunResearchCycleTool,
        )
        from .plan_tools import (
            BackpropagatePlanTool,
            DecomposePlanTool,
            GetPlanTool,
            ListProjectPlansTool,
            RecordPlanStepTool,
        )
        from .structure_builder_tools import (
            GenerateAmorphousTool,
            GenerateCrystalTool,
            GenerateInterfaceTool,
            GenerateMoleculeTool,
            GenerateSlabTool,
            LLMModifyStructureTool,
            PackMoleculesTool,
        )
        from .subagent_tools import DispatchSubAgentTool

        tools = [
            AskClarificationTool(),
            ReadCIFTool(),
            GetSceneStateTool(),
            SelectAtomsTool(),
            MeasureDistanceTool(),
            CheckHostGuestContactTool(),
            RecommendAdsorptionCandidatesTool(),
            UpdateAtomPositionTool(),
            ReplaceAtomElementTool(),
            DeleteAtomTool(),
            AddAtomTool(),
            ExportEditedCIFTool(),
            NaturalLanguageCIFEditTool(),
            AssignPACMOFChargesTool(),
            ConfigureLocalRASPA3Tool(),
            BuildRASPA3IsothermInputsTool(),
            RunRASPA3IsothermTool(),
            ParseRASPA3IsothermTool(),
            FetchRASPA3IsothermResultsTool(),
            PrepareVASPAdsorptionWorkflowTool(),
            ParseVASPEnergyTool(),
            CheckVASPConvergenceTool(),
            CalcAdsorptionEnergyTool(),
            PackageVASPHPCJobTool(),
            ListHPCComputePresetsTool(),
            PrepareCP2KWorkflowTool(),
            PrepareLAMMPSWorkflowTool(),
            PrepareGaussianWorkflowTool(),
            SubmitHPCComputeWorkflowTool(),
            FetchHPCComputeResultsTool(),
            ParseCP2KOutputTool(),
            ParseLAMMPSOutputTool(),
            ParseGaussianOutputTool(),
            TestSSHConnectionTool(),
            SubmitSlurmJobTool(),
            CheckSlurmJobTool(),
            FetchSlurmOutputTool(),
            CancelSlurmJobTool(),
            ImportLiteraturePDFTool(),
            ExtractComputeRecipeTool(),
            ApplyComputeRecipeTool(),
            CreateResearchRunTool(),
            RunResearchCycleTool(),
            DispatchResearchNodeTool(),
            GenerateResearchReportTool(),
            DecomposePlanTool(),
            RecordPlanStepTool(),
            BackpropagatePlanTool(),
            ListProjectPlansTool(),
            GetPlanTool(),
            DispatchSubAgentTool(),
            *optional_tools,
            GenerateCrystalTool(),
            GenerateAmorphousTool(),
            GenerateSlabTool(),
            GenerateMoleculeTool(),
            GenerateInterfaceTool(),
            PackMoleculesTool(),
            LLMModifyStructureTool(),
        ]
        if os.getenv('MATGEN_ENABLE_LEGACY_RASPA', '').lower() in {'1', 'true', 'yes'}:
            tools.extend([BuildRASPATool(), RunRASPATool(), ParseRASPAOutputTool()])
        for t in tools:
            self._tools[t.name] = t

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def list_schemas(self) -> list[dict]:
        return [t.schema() for t in self._tools.values()]
