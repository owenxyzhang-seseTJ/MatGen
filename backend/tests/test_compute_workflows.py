"""Focused tests for CP2K/LAMMPS/Gaussian workflow tools."""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.tools import ToolRegistry
from app.tools.compute_workflows import (
    ListHPCComputePresetsTool,
    ParseCP2KOutputTool,
    ParseGaussianOutputTool,
    ParseLAMMPSOutputTool,
    PrepareCP2KWorkflowTool,
    PrepareGaussianWorkflowTool,
    PrepareLAMMPSWorkflowTool,
    SubmitHPCComputeWorkflowTool,
)
from app.services.urania_planner import ToolCallEvent, UraniaRpcPlanner


def run(coro):
    return asyncio.run(coro)


def structure() -> dict:
    return {
        'name': 'toy_mof',
        'lattice': {'a': 10.0, 'b': 11.0, 'c': 12.0, 'alpha': 90, 'beta': 90, 'gamma': 90},
        'atoms': [
            {'element': 'C', 'x': 0.0, 'y': 0.0, 'z': 0.0, 'charge': 0.0},
            {'element': 'O', 'x': 0.5, 'y': 0.5, 'z': 0.5, 'charge': -0.1},
        ],
        'sourceText': 'data_toy\n',
    }


def test_list_presets_filters_by_engine():
    result = run(ListHPCComputePresetsTool().execute({'engine': 'cp2k'}))
    assert result.data['count'] >= 3
    assert all(p['engine'] == 'cp2k' for p in result.data['presets'])


def test_prepare_cp2k_workflow_writes_metadata_and_inputs(tmp_path, monkeypatch):
    monkeypatch.setenv('MATGEN_DATA_DIR', str(tmp_path))
    result = run(PrepareCP2KWorkflowTool().execute({
        'project_id': 'p1',
        'structure': structure(),
        'material_class': 'mof',
        'scenario': 'adsorption_energy',
    }))
    root = Path(result.data['root'])
    assert (root / 'metadata.json').exists()
    assert (root / 'run_cp2k.slurm').exists()
    assert (root / 'host' / 'input.inp').exists()
    assert result.data['parameters']['method']['functional']['source'] == 'preset_default'
    assert 'FORCE_EVAL' in (root / 'host' / 'input.inp').read_text()


def test_prepare_lammps_workflow_writes_forcefield_notes(tmp_path, monkeypatch):
    monkeypatch.setenv('MATGEN_DATA_DIR', str(tmp_path))
    result = run(PrepareLAMMPSWorkflowTool().execute({
        'project_id': 'p1',
        'structure': structure(),
        'material_class': 'cof',
        'scenario': 'diffusion_msd',
    }))
    root = Path(result.data['root'])
    assert (root / 'data.structure').exists()
    assert (root / 'in.lammps').exists()
    assert 'compute' in (root / 'in.lammps').read_text()
    assert 'Force-field review required' in (root / 'forcefield.notes.md').read_text()


def test_prepare_gaussian_workflow_writes_input(tmp_path, monkeypatch):
    monkeypatch.setenv('MATGEN_DATA_DIR', str(tmp_path))
    result = run(PrepareGaussianWorkflowTool().execute({
        'project_id': 'p1',
        'structure': structure(),
        'material_class': 'mof',
        'scenario': 'oniom_adsorption',
    }))
    root = Path(result.data['root'])
    gjf = (root / 'input.gjf').read_text()
    assert (root / 'run_gaussian.slurm').exists()
    assert 'ONIOM' in gjf
    assert '%chk=urania.chk' in gjf


def test_submit_hpc_compute_workflow_requires_confirmation():
    risk = SubmitHPCComputeWorkflowTool().risk_assessment({'engine': 'cp2k', 'hostId': 'h1'})
    assert risk.requires_confirmation is True
    assert risk.risk_level == 'high'


def test_parsers_extract_engine_outputs(tmp_path):
    (tmp_path / 'cp2k.out').write_text('ENERGY| Total FORCE_EVAL ( QS ) energy (a.u.): -12.5\nSCF run converged\nPROGRAM ENDED\n')
    cp2k = run(ParseCP2KOutputTool().execute({'root': str(tmp_path)}))
    assert cp2k.data['rows'][0]['energy_hartree'] == -12.5

    (tmp_path / 'log.lammps').write_text('Step Temp PotEng KinEng TotEng Press\n0 300 -1.0 0.5 -0.5 1.0\n')
    lammps = run(ParseLAMMPSOutputTool().execute({'root': str(tmp_path)}))
    assert lammps.data['rows'][0]['temp'] == 300.0

    (tmp_path / 'gaussian.log').write_text('SCF Done:  E(RB3LYP) =  -40.123 A.U.\nFrequencies --   -12.0  100.0\nNormal termination of Gaussian\n')
    gaussian = run(ParseGaussianOutputTool().execute({'root': str(tmp_path)}))
    assert gaussian.data['rows'][0]['energy_hartree'] == -40.123
    assert gaussian.data['rows'][0]['imaginary_frequencies'] == 1


def test_registry_includes_compute_tools():
    registry = ToolRegistry()
    registry.register_all()
    names = {tool.name for tool in registry.list_tools()}
    assert 'prepare_cp2k_workflow' in names
    assert 'prepare_lammps_workflow' in names
    assert 'prepare_gaussian_workflow' in names
    assert 'submit_hpc_compute_workflow' in names


def test_urania_planner_executes_registered_tools_without_hardcoded_router(tmp_path):
    planner = UraniaRpcPlanner()
    result = run(planner._execute_tool(
        'list_hpc_compute_presets',
        {'engine': 'gaussian'},
        tmp_path,
        session_id='s1',
        context={'projectId': 'p1'},
        call_id='c1',
    ))
    assert result['success'] is True
    assert result['result']['count'] >= 1
    assert all(p['engine'] == 'gaussian' for p in result['result']['presets'])


def test_urania_planner_translates_tool_use_payload():
    planner = UraniaRpcPlanner()
    event = planner._translate_raw({
        'type': 'tool_use',
        'id': 'call-1',
        'name': 'prepare_cp2k_workflow',
        'input': {'material_class': 'mof', 'scenario': 'geometry_optimization'},
    }, 's1', 'm1')
    assert isinstance(event, ToolCallEvent)
    assert event.call_id == 'call-1'
    assert event.tool_name == 'prepare_cp2k_workflow'
    assert event.params['material_class'] == 'mof'
