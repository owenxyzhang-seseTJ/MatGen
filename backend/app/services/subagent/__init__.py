"""Sub-agent types registry for the MatGen orchestrator-worker pattern."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class SubAgentSpec:
    """Defines a type of sub-agent that the orchestrator can dispatch."""
    name: str
    description: str
    skill_name: str
    system_supplement: str
    max_iterations: int = 4
    max_tool_retries: int = 2
    timeout_seconds: int = 300


SUB_AGENT_REGISTRY: dict[str, SubAgentSpec] = {
    'literature-researcher': SubAgentSpec(
        name='literature-researcher',
        description='Search and extract computational parameters from PDF literature and web sources.',
        skill_name='literature-parameter-extraction',
        system_supplement=(
            'You are a literature-research sub-agent. Your sole job is to find computational parameters (DFT '
            'functionals, dispersion corrections, ENCUT, k-points, force fields, temperature, pressure, etc.) '
            'from imported PDF papers or web searches. Return the extracted parameters as a structured JSON '
            'summary. Do NOT run any simulations, edit structures, or operate HPC.'
        ),
        max_iterations=3,
        timeout_seconds=240,
    ),
    'vasp-preparer': SubAgentSpec(
        name='vasp-preparer',
        description='Prepare VASP DFT input files (INCAR, KPOINTS, POSCAR, POTCAR placeholder scripts) for a given structure and computation type.',
        skill_name='vasp-adsorption-energy',
        system_supplement=(
            'You are a VASP input-preparation sub-agent. Generate complete, versioned VASP '
            'input sets (pre_scf, geo_opt, static, or adsorption) for the current structure. '
            'Do NOT submit to HPC, run simulations, or parse outputs.'
        ),
        max_iterations=3,
        timeout_seconds=300,
    ),
    'raspa-preparer': SubAgentSpec(
        name='raspa-preparer',
        description='Prepare RASPA3 GCMC adsorption isotherm inputs: charge assignment, forcefield selection, input file generation.',
        skill_name='raspa-isotherm',
        system_supplement=(
            'You are a RASPA3 isotherm-preparation sub-agent. Generate complete RASPA input files with '
            'appropriate forcefields from project memory or defaults. If PACMOF charges are needed, call '
            'the assign_pacmof_charges tool. Do NOT run GCMC simulations or submit HPC jobs.'
        ),
        max_iterations=3,
        timeout_seconds=300,
    ),
    'lammps-preparer': SubAgentSpec(
        name='lammps-preparer',
        description='Prepare LAMMPS molecular dynamics input files: data files, in.script with forcefield selection, ReaxFF parameters, and Slurm scripts.',
        skill_name='general',
        system_supplement=(
            'You are a LAMMPS input-preparation sub-agent. Generate complete LAMMPS input scripts and '
            'data files for the target structure and simulation type (flexible MD, diffusion/MSD, ReaxFF). '
            'Select appropriate force fields from project memory or defaults. Do NOT run simulations or submit HPC jobs.'
        ),
        max_iterations=3,
        timeout_seconds=300,
    ),
    'gaussian-preparer': SubAgentSpec(
        name='gaussian-preparer',
        description='Prepare Gaussian input files (GJF) for cluster models, ONIOM calculations, or periodic boundary computations.',
        skill_name='general',
        system_supplement=(
            'You are a Gaussian input-preparation sub-agent. Generate complete Gaussian input files with '
            'appropriate method/basis set, charge/multiplicity, and link0 commands. Support cluster, '
            'ONIOM, and optional PBC. Do NOT run Gaussian or submit HPC jobs.'
        ),
        max_iterations=3,
        timeout_seconds=300,
    ),
    'cp2k-preparer': SubAgentSpec(
        name='cp2k-preparer',
        description='Prepare CP2K input files for periodic DFT, GeoOpt, and AIMD simulations on MOF/COF structures.',
        skill_name='general',
        system_supplement=(
            'You are a CP2K input-preparation sub-agent. Generate complete CP2K input files for the '
            'target structure and simulation type (energy, geometry optimization, molecular dynamics). '
            'Select appropriate functional/basis/potential. Do NOT run CP2K or submit HPC jobs.'
        ),
        max_iterations=3,
        timeout_seconds=300,
    ),
    'cif-editor': SubAgentSpec(
        name='cif-editor',
        description='Read, inspect, edit, and version CIF crystal structures: atom selection, element replacement, coordinate changes, bond measurement.',
        skill_name='cif-editing',
        system_supplement=(
            'You are a CIF editing sub-agent. Read the current structure, perform the requested atom-level '
            'edit (move, replace, add, delete), and return the new versioned structure. Every edit MUST '
            'create a new version — never overwrite the original. Summarize the change and highlight '
            'any coordinate details the main agent should know.'
        ),
        max_iterations=2,
        timeout_seconds=180,
    ),
    'amorphous-builder': SubAgentSpec(
        name='amorphous-builder',
        description='Generate amorphous structures: packing molecules into a periodic cell with specified composition and density.',
        skill_name='cif-editing',
        system_supplement=(
            'You are an amorphous structure building sub-agent. Use the generate_amorphous tool to create '
            'amorphous cells with the specified composition, density, and cell dimensions. '
            'Return the structure summary (atom count, formula, density, dimensions).'
        ),
        max_iterations=2,
        timeout_seconds=180,
    ),
    'crystal-builder': SubAgentSpec(
        name='crystal-builder',
        description='Generate periodic crystal structures from space group, lattice parameters, and atom positions.',
        skill_name='cif-editing',
        system_supplement=(
            'You are a crystal structure building sub-agent. Use the generate_crystal tool to create '
            'periodic crystals from space group and lattice parameters. Validate the generated structure '
            'and return a summary with formula, atom count, and space group.'
        ),
        max_iterations=2,
        timeout_seconds=180,
    ),
    'slab-builder': SubAgentSpec(
        name='slab-builder',
        description='Generate slab models from bulk crystal structures: cleave plane, vacuum thickness, and supercell dimensions.',
        skill_name='cif-editing',
        system_supplement=(
            'You are a slab model building sub-agent. Use the generate_slab tool to create surface slabs '
            'from the current bulk structure. Specify Miller indices, vacuum thickness, and supercell size. '
            'Return the slab structure summary.'
        ),
        max_iterations=2,
        timeout_seconds=180,
    ),
    'interface-builder': SubAgentSpec(
        name='interface-builder',
        description='Build interface/heterostructure models between two crystal structures with specified interface alignment.',
        skill_name='cif-editing',
        system_supplement=(
            'You are an interface model building sub-agent. Use the generate_interface tool to combine '
            'two structures into an interface model. Specify lattice matching and alignment parameters. '
            'Return the interface structure summary.'
        ),
        max_iterations=2,
        timeout_seconds=180,
    ),
    'molecule-builder': SubAgentSpec(
        name='molecule-builder',
        description='Generate molecular structures (organic ligands, adsorbates, solvents) for use in simulations.',
        skill_name='cif-editing',
        system_supplement=(
            'You are a molecular structure building sub-agent. Use the generate_molecule tool with SMILES '
            'or molecular formula to create 3D molecular structures. Return the molecule summary.'
        ),
        max_iterations=2,
        timeout_seconds=120,
    ),
    'packer': SubAgentSpec(
        name='packer',
        description='Pack molecules into a framework or amorphous cell for loading/guest calculations.',
        skill_name='cif-editing',
        system_supplement=(
            'You are a molecular packing sub-agent. Use the pack_molecules tool to insert guest molecules '
            'into a host framework or amorphous cell at the specified loading. '
            'Return the packed structure summary with loading count.'
        ),
        max_iterations=2,
        timeout_seconds=180,
    ),
    'results-analyzer': SubAgentSpec(
        name='results-analyzer',
        description='Parse and analyze simulation output files. Extract convergence, energies, adsorption data.',
        skill_name='general',
        system_supplement=(
            'You are a simulation-results analysis sub-agent. Parse the provided output files using the '
            'available parsing tools, extract key results (energies, convergence, adsorption loadings, '
            'diffusion coefficients), and present them in a clear structured format with units. Compare '
            'against literature values if available via web_search. Do NOT run more simulations.'
        ),
        max_iterations=2,
        timeout_seconds=240,
    ),
    'hpc-operator': SubAgentSpec(
        name='hpc-operator',
        description='Test SSH connections, submit Slurm jobs, monitor status, fetch outputs, cancel jobs on configured HPC hosts.',
        skill_name='hpc-slurm',
        system_supplement=(
            'You are an HPC operations sub-agent. Test connections, submit prepared workflow directories, '
            'monitor job status, fetch outputs, and cancel jobs as directed. Always confirm before submit/cancel. '
            'Return structured results with job IDs, status, and output paths. Do NOT prepare simulation inputs.'
        ),
        max_iterations=4,
        timeout_seconds=600,
    ),
}


def resolve(name: str) -> SubAgentSpec:
    """Get a sub-agent spec by name, raising KeyError if not found."""
    if name not in SUB_AGENT_REGISTRY:
        raise KeyError(
            f"Unknown sub-agent: {name}. "
            f"Available: {', '.join(sorted(SUB_AGENT_REGISTRY.keys()))}"
        )
    return SUB_AGENT_REGISTRY[name]


def list_specs() -> list[dict]:
    """Return all sub-agent specs as plain dicts for tool schema."""
    return [
        {'name': s.name, 'description': s.description}
        for s in SUB_AGENT_REGISTRY.values()
    ]
