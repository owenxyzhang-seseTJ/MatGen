"""HPC workflow tools for CP2K, LAMMPS, and Gaussian.

The tools in this module generate auditable draft inputs and Slurm scripts for
porous-material calculations. They intentionally do not bundle, install, or
license any external simulation engine.
"""
from __future__ import annotations

import csv
import json
import re
import shlex
import time
import uuid
from pathlib import Path
from typing import Any

from . import BaseTool, RiskInfo, ToolResult
from .material_workflows import DEFAULT_REMOTE_ROOT


EV_TO_KJMOL = 96.48533212
HARTREE_TO_KJMOL = 2625.499638

CP2K_GTH_Q = {
    'H': 1, 'B': 3, 'C': 4, 'N': 5, 'O': 6, 'F': 7,
    'Mg': 10, 'Al': 3, 'Si': 4, 'P': 5, 'S': 6, 'Cl': 7,
    'Ca': 10, 'Ti': 12, 'Cr': 14, 'Mn': 15, 'Fe': 16, 'Co': 17,
    'Ni': 18, 'Cu': 11, 'Zn': 12, 'Br': 7, 'Zr': 12, 'I': 7,
}


COMPUTE_PRESETS: list[dict[str, Any]] = [
    {
        'preset_id': 'cp2k_mof_geo_opt_pbe_d3',
        'engine': 'cp2k',
        'material_class': 'mof',
        'scenario': 'periodic_geo_opt',
        'label': 'MOF periodic geometry optimization, PBE-D3 draft',
        'method': {'functional': 'PBE', 'dispersion': 'DFTD3(BJ)', 'basis': 'DZVP-MOLOPT-SR-GTH', 'potential': 'GTH-PBE'},
        'parameters': {'run_type': 'GEO_OPT', 'cutoff_ry': 500, 'rel_cutoff_ry': 60, 'scf_eps': '1.0E-6', 'max_scf': 80, 'optimizer': 'BFGS'},
        'sources': ['CP2K FORCE_EVAL/DFT input reference', 'CP2K geometry and cell optimization documentation'],
        'notes': 'Draft settings for screening. Converge cutoff, rel_cutoff, k-points, spin, and dispersion against the target MOF.',
    },
    {
        'preset_id': 'cp2k_cof_geo_opt_pbe_d3',
        'engine': 'cp2k',
        'material_class': 'cof',
        'scenario': 'periodic_geo_opt',
        'label': 'COF periodic geometry optimization, PBE-D3 draft',
        'method': {'functional': 'PBE', 'dispersion': 'DFTD3(BJ)', 'basis': 'DZVP-MOLOPT-SR-GTH', 'potential': 'GTH-PBE'},
        'parameters': {'run_type': 'GEO_OPT', 'cutoff_ry': 450, 'rel_cutoff_ry': 60, 'scf_eps': '1.0E-6', 'max_scf': 80, 'optimizer': 'BFGS'},
        'sources': ['CP2K FORCE_EVAL/DFT input reference', 'COF periodic DFT literature workflows'],
        'notes': 'Organic framework draft. Validate layer registry, dispersion, and cell constraints before production.',
    },
    {
        'preset_id': 'cp2k_mof_adsorption_energy_pbe_d3',
        'engine': 'cp2k',
        'material_class': 'mof',
        'scenario': 'adsorption_energy',
        'label': 'MOF host/guest adsorption energy, PBE-D3 draft',
        'method': {'functional': 'PBE', 'dispersion': 'DFTD3(BJ)', 'basis': 'DZVP-MOLOPT-SR-GTH', 'potential': 'GTH-PBE'},
        'parameters': {'run_type': 'ENERGY', 'cutoff_ry': 500, 'rel_cutoff_ry': 60, 'scf_eps': '1.0E-6', 'max_scf': 100, 'adsorbate': 'CO2'},
        'sources': ['CP2K FORCE_EVAL/DFT input reference', 'MOF adsorption-energy DFT literature'],
        'notes': 'Generates host, guest, and host_guest folders with a shared parameter manifest.',
    },
    {
        'preset_id': 'cp2k_mof_aimd_nvt_pbe_d3',
        'engine': 'cp2k',
        'material_class': 'mof',
        'scenario': 'aimd_nvt',
        'label': 'MOF AIMD NVT stability draft',
        'method': {'functional': 'PBE', 'dispersion': 'DFTD3(BJ)', 'basis': 'DZVP-MOLOPT-SR-GTH', 'potential': 'GTH-PBE'},
        'parameters': {'run_type': 'MD', 'ensemble': 'NVT', 'temperature_K': 300, 'timestep_fs': 0.5, 'steps': 2000, 'cutoff_ry': 400, 'rel_cutoff_ry': 50},
        'sources': ['CP2K molecular dynamics documentation', 'MOF AIMD screening literature'],
        'notes': 'Short AIMD draft for method setup. Production stability requires longer runs and validated thermostat settings.',
    },
    {
        'preset_id': 'lammps_mof_flexible_md_uff_dreiding',
        'engine': 'lammps',
        'material_class': 'mof',
        'scenario': 'flexible_md',
        'label': 'MOF non-reactive flexible MD, UFF/DREIDING placeholder',
        'method': {'force_field': 'UFF/DREIDING placeholder', 'electrostatics': 'lj/cut/coul/long + pppm'},
        'parameters': {'temperature_K': 300, 'timestep_fs': 1.0, 'steps': 100000, 'cutoff_angstrom': 12.0, 'charge_model': 'user_or_pacmof'},
        'sources': ['LAMMPS atom_style/read_data/pair_style/kspace documentation', 'MOF generic force-field literature'],
        'notes': 'Topology and force-field coefficients are placeholders. Replace with validated UFF4MOF, MOF-FF, DREIDING, or fitted parameters.',
    },
    {
        'preset_id': 'lammps_cof_diffusion_msd_dreiding',
        'engine': 'lammps',
        'material_class': 'cof',
        'scenario': 'diffusion_msd',
        'label': 'COF diffusion/MSD non-reactive MD draft',
        'method': {'force_field': 'DREIDING/UFF placeholder', 'electrostatics': 'lj/cut/coul/long + pppm'},
        'parameters': {'temperature_K': 300, 'timestep_fs': 1.0, 'steps': 200000, 'dump_every': 1000, 'cutoff_angstrom': 12.0},
        'sources': ['LAMMPS compute msd and kspace documentation', 'COF adsorption and diffusion simulation literature'],
        'notes': 'Use this as an input skeleton; final COF parameters should come from a force-field database or paper method.',
    },
    {
        'preset_id': 'lammps_mof_reaxff_screening',
        'engine': 'lammps',
        'material_class': 'mof',
        'scenario': 'reactive_screening',
        'label': 'MOF ReaxFF reactive screening draft',
        'method': {'force_field': 'user_provided_reaxff', 'pair_style': 'reaxff'},
        'parameters': {'temperature_K': 300, 'timestep_fs': 0.25, 'steps': 50000, 'ffield': 'ffield.reax'},
        'sources': ['LAMMPS pair_style reaxff documentation', 'Reactive MD literature for MOF stability'],
        'notes': 'Requires a user-supplied ReaxFF parameter file. Urania does not provide or validate ffield.reax contents.',
    },
    {
        'preset_id': 'gaussian_mof_cluster_opt_freq_d3',
        'engine': 'gaussian',
        'material_class': 'mof',
        'scenario': 'cluster_opt_freq',
        'label': 'MOF active-site cluster Opt/Freq with dispersion',
        'method': {'route': 'B3LYP/def2SVP EmpiricalDispersion=GD3BJ Opt Freq'},
        'parameters': {'charge': 0, 'multiplicity': 1, 'mem': '16GB', 'nprocshared': 16, 'model': 'cluster_cutout'},
        'sources': ['Gaussian input and DFT documentation', 'MOF cluster-model quantum chemistry literature'],
        'notes': 'Cluster termination, charge, spin, and basis/ECP choices must be reviewed for the actual active site.',
    },
    {
        'preset_id': 'gaussian_cof_linker_opt_freq_d3',
        'engine': 'gaussian',
        'material_class': 'cof',
        'scenario': 'linker_opt_freq',
        'label': 'COF linker/fragment Opt/Freq with dispersion',
        'method': {'route': 'B3LYP/def2SVP EmpiricalDispersion=GD3BJ Opt Freq'},
        'parameters': {'charge': 0, 'multiplicity': 1, 'mem': '12GB', 'nprocshared': 12, 'model': 'cluster_cutout'},
        'sources': ['Gaussian input and DFT documentation', 'COF molecular-fragment literature'],
        'notes': 'Fragment boundary atoms and charge state are scientific choices and must be confirmed.',
    },
    {
        'preset_id': 'gaussian_mof_oniom_adsorption',
        'engine': 'gaussian',
        'material_class': 'mof',
        'scenario': 'oniom_adsorption',
        'label': 'MOF adsorption ONIOM cluster draft',
        'method': {'route': 'ONIOM(B3LYP/def2SVP EmpiricalDispersion=GD3BJ:UFF)=EmbedCharge Opt'},
        'parameters': {'charge': 0, 'multiplicity': 1, 'mem': '24GB', 'nprocshared': 24, 'layers': 'active_site_high_framework_low'},
        'sources': ['Gaussian ONIOM documentation', 'MOF QM/MM and cluster-model literature'],
        'notes': 'Layer assignment and link atoms are placeholders. Review them before any Gaussian run.',
    },
]


def _data_dir() -> Path:
    import os
    return Path(os.getenv('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data')).expanduser()


def _safe_name(value: Any) -> str:
    base = Path(str(value or 'item')).stem
    base = re.sub(r'[^A-Za-z0-9_.-]+', '_', base).strip('_')
    return base or 'item'


def _project_dir(project_id: str, *parts: str) -> Path:
    root = _data_dir() / 'projects' / _safe_name(project_id)
    path = root.joinpath(*parts)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _artifact(name: str, kind: str, path: Path, content: str | None = None) -> dict:
    if content is None and path.exists() and path.is_file() and path.stat().st_size < 2_000_000:
        content = path.read_text(encoding='utf-8', errors='replace')
    return {
        'id': str(uuid.uuid4()),
        'name': name,
        'type': kind,
        'size': path.stat().st_size if path.exists() else len((content or '').encode()),
        'path': str(path),
        'modifiedAt': int(time.time() * 1000),
        **({'content': content} if content is not None else {}),
    }


def _atom_fractional(atom: dict) -> tuple[float, float, float]:
    for key in ('fractional', 'frac', 'frac_coords'):
        value = atom.get(key)
        if isinstance(value, (list, tuple)) and len(value) >= 3:
            return float(value[0]), float(value[1]), float(value[2])
    return (
        float(atom.get('x') or atom.get('fracX') or atom.get('fract_x') or 0),
        float(atom.get('y') or atom.get('fracY') or atom.get('fract_y') or 0),
        float(atom.get('z') or atom.get('fracZ') or atom.get('fract_z') or 0),
    )


def _atom_element(atom: dict) -> str:
    return str(atom.get('element') or atom.get('symbol') or 'X').strip() or 'X'


def _lattice(structure: dict) -> dict:
    lattice = structure.get('lattice') or {}
    return {
        'a': float(lattice.get('a') or 20.0),
        'b': float(lattice.get('b') or 20.0),
        'c': float(lattice.get('c') or 20.0),
        'alpha': float(lattice.get('alpha') or 90.0),
        'beta': float(lattice.get('beta') or 90.0),
        'gamma': float(lattice.get('gamma') or 90.0),
    }


def _cartesian(atom: dict, structure: dict) -> tuple[float, float, float]:
    if all(k in atom for k in ('cartX', 'cartY', 'cartZ')):
        return float(atom['cartX']), float(atom['cartY']), float(atom['cartZ'])
    x, y, z = _atom_fractional(atom)
    lat = _lattice(structure)
    # Draft conversion for mostly orthogonal cells. The original CIF is still
    # preserved separately when present; production inputs should be checked.
    return x * lat['a'], y * lat['b'], z * lat['c']


def _structure_xyz(structure: dict, title: str = 'Urania structure') -> str:
    atoms = structure.get('atoms') or [{'element': 'X', 'x': 0, 'y': 0, 'z': 0}]
    lines = [str(len(atoms)), title]
    for atom in atoms:
        x, y, z = _cartesian(atom, structure)
        lines.append(f'{_atom_element(atom):<2} {x: .10f} {y: .10f} {z: .10f}')
    return '\n'.join(lines) + '\n'


def _source_cif_or_note(structure: dict) -> str:
    source = structure.get('sourceText') or structure.get('source_text')
    if source:
        return str(source)
    return '# Original CIF text was not available; coordinates were generated from the active structure object.\n'


def _merge_preset(preset: dict, overrides: dict | None) -> dict:
    merged = json.loads(json.dumps(preset))
    overrides = overrides or {}
    merged.setdefault('method', {}).update(overrides.get('method') or {})
    merged.setdefault('parameters', {}).update(overrides.get('parameters') or {})
    for key, value in overrides.items():
        if key not in {'method', 'parameters'}:
            merged[key] = value
    return merged


def _parameter_manifest(preset: dict, overrides: dict | None) -> dict:
    overrides = overrides or {}
    manifest: dict[str, Any] = {'method': {}, 'parameters': {}}
    method_overrides = overrides.get('method') or {}
    param_overrides = overrides.get('parameters') or {}
    for key, value in (preset.get('method') or {}).items():
        manifest['method'][key] = {
            'value': method_overrides.get(key, value),
            'source': 'user_override' if key in method_overrides else 'preset_default',
            'requires_confirmation': True,
        }
    for key, value in (preset.get('parameters') or {}).items():
        manifest['parameters'][key] = {
            'value': param_overrides.get(key, value),
            'source': 'user_override' if key in param_overrides else 'preset_default',
            'requires_confirmation': True,
        }
    return manifest


def _select_preset(engine: str, material_class: str = '', scenario: str = '', preset_id: str = '') -> dict:
    engine = (engine or '').lower()
    material_class = (material_class or '').lower()
    scenario = (scenario or '').lower()
    for preset in COMPUTE_PRESETS:
        if preset_id and preset['preset_id'] == preset_id:
            return preset
    matches = [
        p for p in COMPUTE_PRESETS
        if p['engine'] == engine
        and (not material_class or p['material_class'] == material_class)
        and (not scenario or p['scenario'] == scenario)
    ]
    if not matches:
        matches = [p for p in COMPUTE_PRESETS if p['engine'] == engine]
    if not matches:
        raise RuntimeError(f'No preset found for engine={engine!r}')
    return matches[0]


def _write_metadata(root: Path, engine: str, material_class: str, scenario: str, preset: dict, overrides: dict | None, extra: dict | None = None) -> dict:
    metadata = {
        'workflow': f'{engine}_{scenario}',
        'engine': engine,
        'materialClass': material_class,
        'scenario': scenario,
        'presetId': preset.get('preset_id'),
        'label': preset.get('label'),
        'root': str(root),
        'sources': preset.get('sources') or [],
        'notes': preset.get('notes') or '',
        'parameters': _parameter_manifest(preset, overrides),
        'safety': {
            'presetPolicy': 'Draft template only; scientific parameters must be reviewed before production.',
            'hpcPolicy': 'Remote upload and Slurm submission require explicit confirmation.',
            'licensePolicy': 'Urania does not distribute CP2K, LAMMPS, Gaussian binaries, Gaussian licenses, or restricted force-field files.',
        },
        **(extra or {}),
    }
    path = root / 'metadata.json'
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')
    return metadata


def _cp2k_kind_block(elements: list[str], method: dict) -> str:
    basis = method.get('basis') or 'DZVP-MOLOPT-SR-GTH'
    potential = method.get('potential') or 'GTH-PBE'
    blocks = []
    for el in elements:
        q = CP2K_GTH_Q.get(el)
        pot_name = f'{potential}-q{q}' if q else f'{potential}-qPLACEHOLDER'
        note = '' if q else '\n      ! Replace qPLACEHOLDER with a validated GTH potential for this element.'
        blocks.append(f'    &KIND {el}\n      BASIS_SET {basis}\n      POTENTIAL {pot_name}{note}\n    &END KIND')
    return '\n'.join(blocks)


def _cp2k_input(project: str, structure: dict, preset: dict, coord_file: str = 'structure.xyz') -> str:
    params = preset.get('parameters') or {}
    method = preset.get('method') or {}
    lat = _lattice(structure)
    elements = sorted({_atom_element(atom) for atom in (structure.get('atoms') or [{'element': 'X'}])})
    run_type = params.get('run_type', 'GEO_OPT')
    functional = method.get('functional', 'PBE')
    dispersion = method.get('dispersion', 'DFTD3(BJ)')
    vdw = ''
    if str(dispersion).upper() not in {'NONE', ''}:
        vdw = f'''
      &VDW_POTENTIAL
        POTENTIAL_TYPE PAIR_POTENTIAL
        &PAIR_POTENTIAL
          TYPE DFTD3(BJ)
          REFERENCE_FUNCTIONAL {functional}
          R_CUTOFF 15
        &END PAIR_POTENTIAL
      &END VDW_POTENTIAL'''
    motion = ''
    if run_type == 'GEO_OPT':
        motion = f'''
&MOTION
  &GEO_OPT
    OPTIMIZER {params.get('optimizer', 'BFGS')}
    MAX_ITER 200
  &END GEO_OPT
&END MOTION'''
    elif run_type == 'MD':
        motion = f'''
&MOTION
  &MD
    ENSEMBLE {params.get('ensemble', 'NVT')}
    STEPS {int(params.get('steps', 2000))}
    TIMESTEP {float(params.get('timestep_fs', 0.5))}
    TEMPERATURE {float(params.get('temperature_K', 300))}
  &END MD
&END MOTION'''
    return f'''&GLOBAL
  PROJECT {project}
  RUN_TYPE {run_type}
  PRINT_LEVEL MEDIUM
&END GLOBAL

&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    POTENTIAL_FILE_NAME GTH_POTENTIALS
    &MGRID
      CUTOFF {params.get('cutoff_ry', 500)}
      REL_CUTOFF {params.get('rel_cutoff_ry', 60)}
    &END MGRID
    &SCF
      EPS_SCF {params.get('scf_eps', '1.0E-6')}
      MAX_SCF {params.get('max_scf', 80)}
      &OT
        PRECONDITIONER FULL_SINGLE_INVERSE
        MINIMIZER DIIS
      &END OT
      &OUTER_SCF
        MAX_SCF 10
      &END OUTER_SCF
    &END SCF
    &XC
      &XC_FUNCTIONAL {functional}
      &END XC_FUNCTIONAL{vdw}
    &END XC
  &END DFT
  &SUBSYS
    &CELL
      ABC {lat['a']:.8f} {lat['b']:.8f} {lat['c']:.8f}
      ALPHA_BETA_GAMMA {lat['alpha']:.8f} {lat['beta']:.8f} {lat['gamma']:.8f}
      PERIODIC XYZ
    &END CELL
    &TOPOLOGY
      COORD_FILE_NAME {coord_file}
      COORD_FILE_FORMAT XYZ
    &END TOPOLOGY
{_cp2k_kind_block(elements, method)}
  &END SUBSYS
&END FORCE_EVAL
{motion}
'''


def _cp2k_slurm() -> str:
    return '''#!/bin/bash
#SBATCH -J urania-cp2k
#SBATCH -o logs/cp2k_%j.out
#SBATCH -e logs/cp2k_%j.err
#SBATCH -N 1
#SBATCH -n 32
#SBATCH -t 24:00:00

set -euo pipefail
mkdir -p logs
module load cp2k || true
CP2K_EXE=${CP2K_EXE:-cp2k.psmp}
if [ -d host ] && [ -d host_guest ] && [ -d guest ]; then
  for d in host guest host_guest; do
    (cd "$d" && "$CP2K_EXE" -i input.inp -o cp2k.out)
  done
else
  "$CP2K_EXE" -i input.inp -o cp2k.out
fi
'''


def _lammps_data(structure: dict) -> str:
    atoms = structure.get('atoms') or [{'element': 'X', 'x': 0, 'y': 0, 'z': 0}]
    elements = sorted({_atom_element(atom) for atom in atoms})
    type_by_el = {el: i + 1 for i, el in enumerate(elements)}
    lat = _lattice(structure)
    lines = [
        'Urania generated LAMMPS data draft',
        '',
        f'{len(atoms)} atoms',
        f'{len(elements)} atom types',
        '',
        f'0.0 {lat["a"]:.8f} xlo xhi',
        f'0.0 {lat["b"]:.8f} ylo yhi',
        f'0.0 {lat["c"]:.8f} zlo zhi',
        '',
        'Masses',
        '',
    ]
    for el, idx in type_by_el.items():
        lines.append(f'{idx} 12.000 # {el} replace with validated mass')
    lines.extend(['', 'Atoms # full', ''])
    for i, atom in enumerate(atoms, start=1):
        x, y, z = _cartesian(atom, structure)
        charge = float(atom.get('charge') or 0.0)
        lines.append(f'{i} 1 {type_by_el[_atom_element(atom)]} {charge:.8f} {x:.8f} {y:.8f} {z:.8f}')
    return '\n'.join(lines) + '\n'


def _lammps_input(preset: dict) -> str:
    params = preset.get('parameters') or {}
    method = preset.get('method') or {}
    if str(method.get('pair_style', '')).lower() == 'reaxff':
        pair = f'''pair_style      reaxff NULL
pair_coeff      * * {params.get('ffield', 'ffield.reax')} ELEMENTS_PLACEHOLDER
fix             qeq all qeq/reaxff 1 0.0 10.0 1.0e-6 reaxff'''
    else:
        cutoff = params.get('cutoff_angstrom', 12.0)
        pair = f'''pair_style      lj/cut/coul/long {cutoff}
pair_modify     mix arithmetic
kspace_style    pppm 1.0e-5
# Add validated pair_coeff, bond_coeff, angle_coeff, dihedral_coeff, and improper_coeff lines here.'''
    msd = ''
    if preset.get('scenario') == 'diffusion_msd':
        msd = '''
compute         molmsd all msd
fix             msdout all ave/time 100 10 1000 c_molmsd[4] file msd.dat'''
    return f'''units           real
atom_style      full
boundary        p p p
read_data       data.structure

{pair}

neighbor        2.0 bin
neigh_modify    every 1 delay 0 check yes

timestep        {float(params.get('timestep_fs', 1.0))}
velocity        all create {float(params.get('temperature_K', 300))} 4928459 mom yes rot yes dist gaussian
fix             nvt all nvt temp {float(params.get('temperature_K', 300))} {float(params.get('temperature_K', 300))} 100.0{msd}

thermo          1000
thermo_style    custom step temp pe ke etotal press
dump            traj all custom {int(params.get('dump_every', 1000))} traj.lammpstrj id type q x y z
run             {int(params.get('steps', 100000))}
'''


def _lammps_slurm() -> str:
    return '''#!/bin/bash
#SBATCH -J urania-lammps
#SBATCH -o logs/lammps_%j.out
#SBATCH -e logs/lammps_%j.err
#SBATCH -N 1
#SBATCH -n 32
#SBATCH -t 24:00:00

set -euo pipefail
mkdir -p logs
module load lammps || true
LAMMPS_EXE=${LAMMPS_EXE:-lmp}
"$LAMMPS_EXE" -in in.lammps
'''


def _gaussian_input(structure: dict, preset: dict) -> str:
    params = preset.get('parameters') or {}
    route = (preset.get('method') or {}).get('route', 'B3LYP/def2SVP EmpiricalDispersion=GD3BJ Opt')
    atoms = structure.get('atoms') or [{'element': 'X', 'x': 0, 'y': 0, 'z': 0}]
    lines = [
        f'%nprocshared={params.get("nprocshared", 16)}',
        f'%mem={params.get("mem", "16GB")}',
        '%chk=urania.chk',
        f'#p {route}',
        '',
        f'Urania {preset.get("label", "Gaussian workflow draft")}',
        '',
        f'{int(params.get("charge", 0))} {int(params.get("multiplicity", 1))}',
    ]
    layer = ''
    if 'ONIOM' in str(route).upper():
        layer = ' H'
    for atom in atoms:
        x, y, z = _cartesian(atom, structure)
        lines.append(f'{_atom_element(atom):<2}{layer} {x: .10f} {y: .10f} {z: .10f}')
    if preset.get('scenario') == 'pbc':
        lat = _lattice(structure)
        lines.extend([
            f'Tv {lat["a"]:.10f} 0.0000000000 0.0000000000',
            f'Tv 0.0000000000 {lat["b"]:.10f} 0.0000000000',
            f'Tv 0.0000000000 0.0000000000 {lat["c"]:.10f}',
        ])
    return '\n'.join(lines) + '\n\n'


def _gaussian_slurm() -> str:
    return '''#!/bin/bash
#SBATCH -J urania-gaussian
#SBATCH -o gaussian_%j.out
#SBATCH -e gaussian_%j.err
#SBATCH -N 1
#SBATCH -n 16
#SBATCH -t 24:00:00

set -euo pipefail
module load gaussian || module load gaussian/g16 || true
GAUSSIAN_EXE=${GAUSSIAN_EXE:-g16}
"$GAUSSIAN_EXE" input.gjf
'''


def _read_texts(root: Path, patterns: list[str]) -> list[tuple[Path, str]]:
    texts: list[tuple[Path, str]] = []
    for pattern in patterns:
        for path in sorted(root.rglob(pattern)):
            if path.is_file() and path.stat().st_size < 20_000_000:
                texts.append((path, path.read_text(encoding='utf-8', errors='replace')))
    return texts


class ListHPCComputePresetsTool(BaseTool):
    name = 'list_hpc_compute_presets'
    description = 'List CP2K, LAMMPS, and Gaussian MOF/COF HPC workflow presets with sources and safety notes.'
    schema_ = {
        'type': 'object',
        'properties': {
            'engine': {'type': 'string', 'enum': ['cp2k', 'lammps', 'gaussian']},
            'material_class': {'type': 'string', 'enum': ['mof', 'cof']},
            'scenario': {'type': 'string'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        engine = (params.get('engine') or '').lower()
        material_class = (params.get('material_class') or params.get('materialClass') or '').lower()
        scenario = (params.get('scenario') or '').lower()
        presets = [
            p for p in COMPUTE_PRESETS
            if (not engine or p['engine'] == engine)
            and (not material_class or p['material_class'] == material_class)
            and (not scenario or p['scenario'] == scenario)
        ]
        return ToolResult(data={'count': len(presets), 'presets': presets})


class PrepareCP2KWorkflowTool(BaseTool):
    name = 'prepare_cp2k_workflow'
    description = 'Generate draft CP2K input, Slurm script, and metadata for MOF/COF HPC workflows.'
    schema_ = {
        'type': 'object',
        'properties': {
            'material_class': {'type': 'string', 'enum': ['mof', 'cof'], 'default': 'mof'},
            'scenario': {'type': 'string', 'enum': ['periodic_geo_opt', 'adsorption_energy', 'aimd_nvt'], 'default': 'periodic_geo_opt'},
            'preset_id': {'type': 'string'},
            'overrides': {'type': 'object'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('project_id', 'default')
        structure = params.get('structure') or {}
        material_class = (params.get('material_class') or params.get('materialClass') or 'mof').lower()
        scenario = (params.get('scenario') or 'periodic_geo_opt').lower()
        base = _select_preset('cp2k', material_class, scenario, params.get('preset_id') or params.get('presetId') or '')
        preset = _merge_preset(base, params.get('overrides'))
        root = _project_dir(project_id, 'cp2k', f'{scenario}_{uuid.uuid4().hex[:8]}')
        (root / 'original_structure.cif').write_text(_source_cif_or_note(structure), encoding='utf-8')
        if scenario == 'adsorption_energy':
            for sub in ('host', 'guest', 'host_guest'):
                folder = root / sub
                folder.mkdir(parents=True, exist_ok=True)
                (folder / 'structure.xyz').write_text(_structure_xyz(structure, f'{sub} structure draft'), encoding='utf-8')
                (folder / 'input.inp').write_text(_cp2k_input(f'urania_{sub}', structure, preset), encoding='utf-8')
        else:
            (root / 'structure.xyz').write_text(_structure_xyz(structure), encoding='utf-8')
            (root / 'input.inp').write_text(_cp2k_input('urania_cp2k', structure, preset), encoding='utf-8')
        (root / 'run_cp2k.slurm').write_text(_cp2k_slurm(), encoding='utf-8')
        (root / 'README.md').write_text('# CP2K workflow draft\n\nReview metadata.json before submitting to HPC.\n', encoding='utf-8')
        metadata = _write_metadata(root, 'cp2k', material_class, scenario, preset, params.get('overrides'))
        return ToolResult(data=metadata, artifact=_artifact('cp2k_metadata.json', 'json', root / 'metadata.json'))


class PrepareLAMMPSWorkflowTool(BaseTool):
    name = 'prepare_lammps_workflow'
    description = 'Generate draft LAMMPS data/input, Slurm script, and metadata for MOF/COF HPC workflows.'
    schema_ = {
        'type': 'object',
        'properties': {
            'material_class': {'type': 'string', 'enum': ['mof', 'cof'], 'default': 'mof'},
            'scenario': {'type': 'string', 'enum': ['flexible_md', 'diffusion_msd', 'reactive_screening'], 'default': 'flexible_md'},
            'preset_id': {'type': 'string'},
            'overrides': {'type': 'object'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('project_id', 'default')
        structure = params.get('structure') or {}
        material_class = (params.get('material_class') or params.get('materialClass') or 'mof').lower()
        scenario = (params.get('scenario') or 'flexible_md').lower()
        base = _select_preset('lammps', material_class, scenario, params.get('preset_id') or params.get('presetId') or '')
        preset = _merge_preset(base, params.get('overrides'))
        root = _project_dir(project_id, 'lammps', f'{scenario}_{uuid.uuid4().hex[:8]}')
        (root / 'original_structure.cif').write_text(_source_cif_or_note(structure), encoding='utf-8')
        (root / 'data.structure').write_text(_lammps_data(structure), encoding='utf-8')
        (root / 'in.lammps').write_text(_lammps_input(preset), encoding='utf-8')
        (root / 'run_lammps.slurm').write_text(_lammps_slurm(), encoding='utf-8')
        (root / 'forcefield.notes.md').write_text(
            '# Force-field review required\n\n'
            '- Replace all placeholder coefficients with literature, database, or user-approved parameters.\n'
            '- For ReaxFF, provide ffield.reax on the licensed/approved HPC system.\n',
            encoding='utf-8',
        )
        metadata = _write_metadata(root, 'lammps', material_class, scenario, preset, params.get('overrides'))
        return ToolResult(data=metadata, artifact=_artifact('lammps_metadata.json', 'json', root / 'metadata.json'))


class PrepareGaussianWorkflowTool(BaseTool):
    name = 'prepare_gaussian_workflow'
    description = 'Generate draft Gaussian input, Slurm script, and metadata for MOF/COF cluster, ONIOM, or PBC workflows.'
    schema_ = {
        'type': 'object',
        'properties': {
            'material_class': {'type': 'string', 'enum': ['mof', 'cof'], 'default': 'mof'},
            'scenario': {'type': 'string', 'enum': ['cluster_opt_freq', 'linker_opt_freq', 'oniom_adsorption', 'pbc'], 'default': 'cluster_opt_freq'},
            'preset_id': {'type': 'string'},
            'overrides': {'type': 'object'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('project_id', 'default')
        structure = params.get('structure') or {}
        material_class = (params.get('material_class') or params.get('materialClass') or 'mof').lower()
        scenario = (params.get('scenario') or 'cluster_opt_freq').lower()
        base = _select_preset('gaussian', material_class, scenario, params.get('preset_id') or params.get('presetId') or '')
        preset = _merge_preset(base, params.get('overrides'))
        root = _project_dir(project_id, 'gaussian', f'{scenario}_{uuid.uuid4().hex[:8]}')
        (root / 'original_structure.cif').write_text(_source_cif_or_note(structure), encoding='utf-8')
        (root / 'input.gjf').write_text(_gaussian_input(structure, preset), encoding='utf-8')
        (root / 'run_gaussian.slurm').write_text(_gaussian_slurm(), encoding='utf-8')
        (root / 'cluster_model.notes.md').write_text(
            '# Gaussian model review required\n\n'
            'Confirm cluster termination, charge, multiplicity, basis/ECP choices, ONIOM layers, and link atoms before running.\n',
            encoding='utf-8',
        )
        metadata = _write_metadata(root, 'gaussian', material_class, scenario, preset, params.get('overrides'))
        return ToolResult(data=metadata, artifact=_artifact('gaussian_metadata.json', 'json', root / 'metadata.json'))


class SubmitHPCComputeWorkflowTool(BaseTool):
    name = 'submit_hpc_compute_workflow'
    description = 'Upload a prepared CP2K/LAMMPS/Gaussian workflow directory and submit its Slurm script to a configured HPC host.'
    schema_ = {
        'type': 'object',
        'properties': {
            'workflow_root': {'type': 'string'},
            'engine': {'type': 'string', 'enum': ['cp2k', 'lammps', 'gaussian']},
            'hostId': {'type': 'string'},
            'remoteRoot': {'type': 'string'},
        },
        'required': ['workflow_root', 'engine', 'hostId'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('high', True, f'Upload and submit {params.get("engine", "compute")} workflow to HPC host {params.get("hostId", "unknown")}')

    async def execute(self, params: dict) -> ToolResult:
        from app.db import get_db
        from app.services.ssh.host_manager import SSHHostManager
        from app.services.ssh.hpc_tools import run_remote_command, test_ssh_connection, upload_tree_remote

        root = Path(str(params.get('workflow_root') or '')).expanduser()
        if not root.exists() or not root.is_dir():
            raise RuntimeError(f'workflow_root not found or not a directory: {root}')
        engine = str(params.get('engine') or '').lower()
        host_id = str(params.get('hostId') or params.get('host_id') or '')
        if engine not in {'cp2k', 'lammps', 'gaussian'}:
            raise RuntimeError('engine must be one of cp2k, lammps, gaussian')
        if not host_id:
            raise RuntimeError('hostId is required')
        with get_db() as db:
            host = SSHHostManager(db).get_host(host_id)
        if not host:
            raise RuntimeError(f'SSH host not found: {host_id}')
        connection = await test_ssh_connection(host)
        if not connection.get('success'):
            raise RuntimeError(f'SSH connection failed for {host_id}: {connection.get("message")}')

        script = _find_slurm_script(root, engine)
        remote_root = str(params.get('remoteRoot') or params.get('remote_root') or host.work_dir or f'/home/{host.username or "matgen"}/matgen').rstrip('/')
        remote_dir = f'{remote_root}/{engine}/{_safe_name(root.name)}-{uuid.uuid4().hex[:8]}'
        upload = await upload_tree_remote(host, root, remote_dir, timeout=240)
        submit = await run_remote_command(host, f'cd {shlex.quote(remote_dir)} && sbatch {shlex.quote(script.name)}', timeout=30)
        stdout = submit.stdout.strip()
        stderr = submit.stderr.strip()
        match = re.search(r'Submitted batch job (\d+)', stdout)
        if not match:
            raise RuntimeError(f'{engine} Slurm submission failed: stdout={stdout} stderr={stderr}')
        job_id = match.group(1)
        now = int(time.time() * 1000)
        record = {
            'jobId': job_id,
            'hostId': host_id,
            'projectId': params.get('project_id', 'default'),
            'sessionId': params.get('session_id', ''),
            'remoteDir': remote_dir,
            'calcType': f'{engine}_workflow',
            'status': 'submitted',
            'submittedAt': now,
            'notes': f'Submitted {engine.upper()} workflow via Urania',
            'metadata': {'workflowRoot': str(root), 'script': script.name, 'upload': upload, 'stdout': stdout, 'stderr': stderr},
        }
        with get_db() as db:
            db.save_hpc_job(record)
        out = root / f'{engine}_slurm_submission.json'
        out.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=record, artifact=_artifact(out.name, 'hpc_job', out))


def _find_slurm_script(root: Path, engine: str) -> Path:
    preferred = [root / f'run_{engine}.slurm', root / 'submit.slurm', root / 'job.slurm']
    for path in preferred:
        if path.exists():
            return path
    matches = sorted(root.glob('*.slurm'))
    if matches:
        return matches[0]
    raise RuntimeError(f'No Slurm script found in {root}')


class FetchHPCComputeResultsTool(BaseTool):
    name = 'fetch_hpc_compute_results'
    description = 'Check a CP2K/LAMMPS/Gaussian Slurm job and fetch parseable output excerpts.'
    schema_ = {
        'type': 'object',
        'properties': {
            'jobId': {'type': 'string'},
            'hostId': {'type': 'string'},
            'remoteDir': {'type': 'string'},
            'engine': {'type': 'string', 'enum': ['cp2k', 'lammps', 'gaussian']},
        },
        'required': ['jobId', 'hostId', 'remoteDir', 'engine'],
    }

    async def execute(self, params: dict) -> ToolResult:
        from app.db import get_db
        from app.services.ssh.host_manager import SSHHostManager
        from app.services.ssh.hpc_tools import check_slurm_job, run_remote_command

        job_id = str(params.get('jobId') or params.get('job_id') or '')
        host_id = str(params.get('hostId') or params.get('host_id') or '')
        remote_dir = str(params.get('remoteDir') or params.get('remote_dir') or '')
        engine = str(params.get('engine') or '').lower()
        with get_db() as db:
            host = SSHHostManager(db).get_host(host_id)
        if not host:
            raise RuntimeError(f'SSH host not found: {host_id}')
        status = await check_slurm_job(host, job_id)
        listing = await run_remote_command(
            host,
            f'cd {shlex.quote(remote_dir)} && find . -maxdepth 4 -type f \\( -name "*.out" -o -name "*.log" -o -name "log.lammps" -o -name "cp2k.out" -o -name "*.err" \\) | sort | head -120',
            timeout=30,
        )
        files = [line.strip() for line in listing.stdout.splitlines() if line.strip()]
        excerpts = []
        for rel in files[:40]:
            cat = await run_remote_command(host, f'cd {shlex.quote(remote_dir)} && printf "\\n__MATGEN_FILE__ {shlex.quote(rel)}\\n" && tail -160 {shlex.quote(rel)}', timeout=30)
            excerpts.append(cat.stdout)
        summary = {'jobId': job_id, 'hostId': host_id, 'remoteDir': remote_dir, 'engine': engine, 'slurm': status, 'files': files, 'rawExcerpt': '\n'.join(excerpts)[:16000]}
        with get_db() as db:
            current = db.get_hpc_job(job_id) or {}
            db.update_hpc_job(job_id, status=status.get('state') or status.get('status') or 'unknown', metadata={**(current.get('metadata') or {}), 'lastFetch': summary})
        out_dir = _project_dir(params.get('project_id', 'default'), engine or 'compute', 'remote_fetch')
        out = out_dir / f'{engine or "compute"}_remote_{_safe_name(job_id)}.json'
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=summary, artifact=_artifact(out.name, 'json', out))


class ParseCP2KOutputTool(BaseTool):
    name = 'parse_cp2k_output'
    description = 'Parse CP2K output files for total energy, SCF status, and convergence hints.'
    schema_ = {'type': 'object', 'properties': {'root': {'type': 'string', 'default': '.'}}}

    async def execute(self, params: dict) -> ToolResult:
        root = Path(str(params.get('root') or '.')).expanduser()
        rows = []
        for path, text in _read_texts(root, ['*.out', '*.log']):
            matches = re.findall(r'ENERGY\|\s+Total FORCE_EVAL.*?:\s+([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)', text)
            rows.append({
                'path': str(path),
                'energy_hartree': float(matches[-1]) if matches else None,
                'energy_kJ_mol': float(matches[-1]) * HARTREE_TO_KJMOL if matches else None,
                'scf_converged': 'SCF run converged' in text or 'convergence criteria satisfied' in text,
                'finished': 'PROGRAM ENDED' in text or '**** **** ******' in text,
                'errors': ';'.join(token for token in ['SCF run NOT converged', 'ERROR', 'ABORT'] if token in text),
            })
        out = root / 'cp2k_summary.csv'
        _write_csv(out, rows, ['path', 'energy_hartree', 'energy_kJ_mol', 'scf_converged', 'finished', 'errors'])
        return ToolResult(data={'rows': rows, 'csv': str(out)}, artifact=_artifact(out.name, 'csv', out))


class ParseLAMMPSOutputTool(BaseTool):
    name = 'parse_lammps_output'
    description = 'Parse LAMMPS thermo output and MSD summaries from log files.'
    schema_ = {'type': 'object', 'properties': {'root': {'type': 'string', 'default': '.'}}}

    async def execute(self, params: dict) -> ToolResult:
        root = Path(str(params.get('root') or '.')).expanduser()
        rows = []
        for path, text in _read_texts(root, ['log.lammps', '*.out', '*.log']):
            thermo = _last_lammps_thermo(text)
            rows.append({'path': str(path), **thermo, 'errors': ';'.join(token for token in ['ERROR:', 'Lost atoms', 'nan'] if token in text)})
        out = root / 'lammps_summary.csv'
        _write_csv(out, rows, ['path', 'step', 'temp', 'pe', 'ke', 'etotal', 'press', 'errors'])
        return ToolResult(data={'rows': rows, 'csv': str(out)}, artifact=_artifact(out.name, 'csv', out))


def _last_lammps_thermo(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    header = []
    values = []
    for line in lines:
        parts = line.split()
        if {'Step', 'Temp'} <= set(parts):
            header = parts
            continue
        if header and len(parts) >= len(header) and re.match(r'^[-+]?\d+', parts[0]):
            values = parts[:len(header)]
    result = {'step': None, 'temp': None, 'pe': None, 'ke': None, 'etotal': None, 'press': None}
    for key, value in zip(header, values):
        normalized = key.lower()
        if normalized in result:
            try:
                result[normalized] = float(value)
            except ValueError:
                result[normalized] = value
    return result


class ParseGaussianOutputTool(BaseTool):
    name = 'parse_gaussian_output'
    description = 'Parse Gaussian log/out files for SCF energies, termination status, and frequency warnings.'
    schema_ = {'type': 'object', 'properties': {'root': {'type': 'string', 'default': '.'}}}

    async def execute(self, params: dict) -> ToolResult:
        root = Path(str(params.get('root') or '.')).expanduser()
        rows = []
        for path, text in _read_texts(root, ['*.log', '*.out']):
            matches = re.findall(r'SCF Done:\s+E\([^)]+\)\s+=\s+([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)', text)
            freqs = [float(x) for x in re.findall(r'Frequencies --\s+([-\d.]+)', text)]
            rows.append({
                'path': str(path),
                'energy_hartree': float(matches[-1]) if matches else None,
                'energy_kJ_mol': float(matches[-1]) * HARTREE_TO_KJMOL if matches else None,
                'normal_termination': 'Normal termination of Gaussian' in text,
                'imaginary_frequencies': sum(1 for value in freqs if value < 0),
                'errors': ';'.join(token for token in ['Error termination', 'Convergence failure', 'Erroneous write'] if token in text),
            })
        out = root / 'gaussian_summary.csv'
        _write_csv(out, rows, ['path', 'energy_hartree', 'energy_kJ_mol', 'normal_termination', 'imaginary_frequencies', 'errors'])
        return ToolResult(data={'rows': rows, 'csv': str(out)}, artifact=_artifact(out.name, 'csv', out))


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in fieldnames})
