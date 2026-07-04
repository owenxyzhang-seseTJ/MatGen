"""Material workflow tools for PACMOF, RASPA3, and VASP packaging/parsing."""
from __future__ import annotations

import asyncio
import csv
import json
import os
import re
import shlex
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

from . import BaseTool, RiskInfo, ToolResult


EV_TO_KJMOL = 96.48533212
DEFAULT_REMOTE_ROOT = '/share/home/u21514/data'

ATOMIC_MASSES = {
    'H': 1.00794, 'C': 12.0107, 'N': 14.0067, 'O': 15.9994, 'F': 18.9984,
    'Mg': 24.305, 'Al': 26.9815, 'Si': 28.0855, 'P': 30.9738, 'S': 32.065,
    'Cl': 35.453, 'Ca': 40.078, 'Cr': 51.9961, 'Mn': 54.938, 'Fe': 55.845,
    'Co': 58.9332, 'Ni': 58.6934, 'Cu': 63.546, 'Zn': 65.38, 'Br': 79.904,
    'Zr': 91.224, 'I': 126.9045,
}

GENERIC_LJ = {
    'H': [22.14, 2.571], 'C': [52.84, 3.431], 'N': [34.72, 3.261], 'O': [30.19, 3.118],
    'F': [25.1, 2.997], 'Mg': [55.9, 2.691], 'Al': [254.2, 4.008], 'Si': [202.0, 3.826],
    'P': [153.6, 3.695], 'S': [137.9, 3.594], 'Cl': [114.2, 3.516], 'Ca': [119.7, 3.028],
    'Cr': [7.55, 2.693], 'Mn': [6.54, 2.638], 'Fe': [6.54, 2.594], 'Co': [7.05, 2.559],
    'Ni': [7.55, 2.524], 'Cu': [2.52, 3.114], 'Zn': [62.4, 2.462], 'Br': [126.4, 3.732],
    'Zr': [34.7, 2.783], 'I': [170.9, 4.009],
}


def _data_dir() -> Path:
    return Path(os.getenv('MATGEN_DATA_DIR', Path.home() / '.matgen' / 'data')).expanduser()


def _repo_or_resource_root() -> Path:
    """Return repo root in dev, or Electron Resources root in packaged app."""
    return Path(__file__).resolve().parents[3]


def _user_raspa3_root() -> Path:
    return Path(os.getenv('MATGEN_RASPA3_INSTALL_DIR') or Path.home() / '.matgen' / 'runtimes' / 'raspa3').expanduser()


def _resolve_raspa3_command() -> str:
    candidates: list[str] = []
    env_command = os.getenv('MATGEN_RASPA3_COMMAND')
    if env_command:
        candidates.append(env_command)
    user_root = _user_raspa3_root()
    root = _repo_or_resource_root()
    candidates.extend([
        str(user_root / 'bin' / 'raspa3'),
        str(root / 'vendor' / 'raspa3' / 'bin' / 'raspa3'),
        str(root / 'raspa3' / 'bin' / 'raspa3'),
    ])
    path_command = shutil.which('raspa3')
    if path_command:
        candidates.append(path_command)
    for candidate in candidates:
        path = Path(os.path.expanduser(str(candidate)))
        if path.exists() and os.access(path, os.X_OK):
            return str(path)
        resolved = shutil.which(str(candidate))
        if resolved:
            return resolved
    return ''


def _project_dir(project_id: str, *parts: str) -> Path:
    root = _data_dir() / 'projects' / _safe_name(project_id)
    path = root.joinpath(*parts)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_name(value: Any) -> str:
    base = Path(str(value or 'item')).stem
    base = re.sub(r'[^A-Za-z0-9_.-]+', '_', base).strip('_')
    return base or 'item'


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


def _atom_charge(atom: dict) -> float:
    try:
        return float(atom.get('charge') or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _framework_elements(structure: dict) -> list[str]:
    seen: set[str] = set()
    elements: list[str] = []
    for atom in structure.get('atoms') or []:
        element = str(atom.get('element') or atom.get('symbol') or '').strip()
        if element and element not in seen:
            seen.add(element)
            elements.append(element)
    return elements


def _structure_cif(structure: dict) -> str:
    source = structure.get('sourceText') or structure.get('source_text')
    if source:
        return str(source)

    name = _safe_name(structure.get('name') or 'current_structure')
    lattice = structure.get('lattice') or {}
    atoms = structure.get('atoms') or []
    a = float(lattice.get('a') or 20.0)
    b = float(lattice.get('b') or 20.0)
    c = float(lattice.get('c') or 20.0)
    alpha = float(lattice.get('alpha') or 90.0)
    beta = float(lattice.get('beta') or 90.0)
    gamma = float(lattice.get('gamma') or 90.0)
    lines = [
        f'data_{name}',
        f'_cell_length_a {a:.8f}',
        f'_cell_length_b {b:.8f}',
        f'_cell_length_c {c:.8f}',
        f'_cell_angle_alpha {alpha:.8f}',
        f'_cell_angle_beta {beta:.8f}',
        f'_cell_angle_gamma {gamma:.8f}',
        'loop_',
        '_atom_site_label',
        '_atom_site_type_symbol',
        '_atom_site_fract_x',
        '_atom_site_fract_y',
        '_atom_site_fract_z',
    ]
    for i, atom in enumerate(atoms, start=1):
        element = atom.get('element') or atom.get('symbol') or 'X'
        x, y, z = _atom_fractional(atom)
        lines.append(f'{element}{i} {element} {x:.8f} {y:.8f} {z:.8f}')
    return '\n'.join(lines) + '\n'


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


def _pressure_grid(start_bar: float, end_bar: float, points: int) -> list[float]:
    points = max(1, int(points or 11))
    if points == 1:
        return [round(start_bar, 8)]
    if points == 2:
        return [start_bar, end_bar]
    step = (end_bar - start_bar) / (points - 1)
    return [round(start_bar + i * step, 8) for i in range(points)]


def _n2_molecule() -> dict:
    return {
        'CriticalTemperature': 126.192,
        'CriticalPressure': 3395800.0,
        'AcentricFactor': 0.0372,
        'Type': 'rigid',
        'pseudoAtoms': [
            ['N_n2', [0.0, 0.0, -0.54885]],
            ['N_n2', [0.0, 0.0, 0.54885]],
        ],
    }


def _force_field_json(molecule: str, structure: dict | None = None) -> dict:
    pseudo_atoms = [
        {
            'name': 'N_n2',
            'framework': False,
            'print_to_output': True,
            'element': 'N',
            'print_as': 'N',
            'mass': 14.0067,
            'charge': 0.0,
            'source': 'Default Urania preview N2 model',
        },
    ]
    interactions = [
        {
            'name': 'N_n2',
            'type': 'lennard-jones',
            'parameters': [36.0, 3.31],
            'source': 'Default Urania preview N2 model',
        },
    ]
    if molecule.upper() == 'CO2':
        pseudo_atoms = [
            {'name': 'C_co2', 'framework': False, 'print_to_output': True, 'element': 'C', 'print_as': 'C', 'mass': 12.0, 'charge': 0.6512},
            {'name': 'O_co2', 'framework': False, 'print_to_output': True, 'element': 'O', 'print_as': 'O', 'mass': 15.9994, 'charge': -0.3256},
        ]
        interactions = [
            {'name': 'C_co2', 'type': 'lennard-jones', 'parameters': [29.933, 2.745]},
            {'name': 'O_co2', 'type': 'lennard-jones', 'parameters': [85.671, 3.017]},
        ]
    if structure:
        charge_by_element: dict[str, list[float]] = {}
        for atom in structure.get('atoms') or []:
            element = str(atom.get('element') or atom.get('symbol') or '').strip()
            if element:
                charge_by_element.setdefault(element, []).append(_atom_charge(atom))
        existing = {str(item.get('name')) for item in pseudo_atoms}
        for element in _framework_elements(structure):
            if element in existing:
                continue
            charges = charge_by_element.get(element) or [0.0]
            avg_charge = sum(charges) / len(charges)
            pseudo_atoms.append({
                'name': element,
                'framework': True,
                'print_to_output': True,
                'element': element,
                'print_as': element,
                'mass': ATOMIC_MASSES.get(element, 12.0),
                'charge': avg_charge,
                'source': 'Urania generated framework pseudo atom',
            })
            interactions.append({
                'name': element,
                'type': 'lennard-jones',
                'parameters': GENERIC_LJ.get(element, [50.0, 3.5]),
                'source': 'Urania generated generic framework interaction; replace for production calculations',
            })
    return {
        'MixingRule': 'Lorentz-Berthelot',
        'TruncationMethod': 'shifted',
        'TailCorrections': False,
        'CutOffVDW': 12.0,
        'CutOffCoulomb': 'auto',
        'PseudoAtoms': pseudo_atoms,
        'SelfInteractions': interactions,
    }


def _molecule_json(molecule: str) -> dict:
    if molecule.upper() == 'CO2':
        return {
            'CriticalTemperature': 304.1282,
            'CriticalPressure': 7377300.0,
            'AcentricFactor': 0.22394,
            'Type': 'rigid',
            'pseudoAtoms': [
                ['O_co2', [0.0, 0.0, 1.149]],
                ['C_co2', [0.0, 0.0, 0.0]],
                ['O_co2', [0.0, 0.0, -1.149]],
            ],
        }
    return _n2_molecule()


class AssignPACMOFChargesTool(BaseTool):
    name = 'assign_pacmof_charges'
    description = 'Assign ML partial charges to the current MOF structure with bundled PACMOF when available.'
    schema_ = {
        'type': 'object',
        'properties': {
            'charge_type': {'type': 'string', 'enum': ['DDEC', 'CM5'], 'default': 'DDEC'},
            'create_cif': {'type': 'boolean', 'default': True},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        structure = params.get('structure') or {}
        project_id = params.get('project_id', 'default')
        charge_type = str(params.get('charge_type') or 'DDEC').upper()
        run_dir = _project_dir(project_id, 'pacmof', uuid.uuid4().hex[:10])
        cif_path = run_dir / 'input.cif'
        cif_path.write_text(_structure_cif(structure), encoding='utf-8')

        output_cif = run_dir / f'charged_{charge_type}.cif'
        try:
            import pacmof  # type: ignore
            func = getattr(pacmof, 'get_charges_single_serial', None)
            if func is None:
                raise RuntimeError('pacmof.get_charges_single_serial is unavailable')
            result = func(str(cif_path), create_cif=bool(params.get('create_cif', True)))
            if output_cif.exists():
                content = output_cif.read_text(encoding='utf-8', errors='replace')
            else:
                content = str(result)
                output_cif.write_text(content, encoding='utf-8')
            status = 'completed'
            message = 'PACMOF charges assigned'
        except Exception as exc:
            content = _structure_cif(structure)
            output_cif.write_text(content, encoding='utf-8')
            status = 'fallback'
            message = f'PACMOF unavailable or failed; wrote uncharged CIF copy: {exc}'

        return ToolResult(
            data={'status': status, 'message': message, 'charge_type': charge_type, 'output_cif': str(output_cif)},
            artifact=_artifact(output_cif.name, 'cif', output_cif, output_cif.read_text(encoding='utf-8', errors='replace')),
        )


class ConfigureLocalRASPA3Tool(BaseTool):
    name = 'configure_local_raspa3'
    description = (
        'Check or install a local RASPA3 runtime for MatGen. '
        'Install mode can import an official macOS package or clone/build iRASPA/RASPA3 into ~/.matgen/runtimes/raspa3.'
    )
    schema_ = {
        'type': 'object',
        'properties': {
            'action': {'type': 'string', 'enum': ['check', 'install'], 'default': 'check'},
            'package_path': {'type': 'string', 'description': 'Optional path to an official RASPA3 macOS arm64 .pkg.'},
            'source_dir': {'type': 'string', 'description': 'Optional RASPA3 source directory. Defaults to ~/.matgen/sources/RASPA3.'},
            'repo_url': {'type': 'string', 'description': 'RASPA3 git repository URL. Defaults to https://github.com/iRASPA/RASPA3.git.'},
            'ref': {'type': 'string', 'description': 'RASPA3 git tag/branch to clone when source_dir is missing. Defaults to v3.1.0.'},
            'install_dir': {'type': 'string', 'description': 'Target install directory. Defaults to ~/.matgen/runtimes/raspa3.'},
            'prefer': {'type': 'string', 'enum': ['auto', 'package', 'source'], 'default': 'auto'},
            'force': {'type': 'boolean', 'default': False},
            'timeout_seconds': {'type': 'integer', 'default': 7200},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        if params.get('action', 'check') == 'install':
            return RiskInfo(
                'high',
                True,
                'Install or build RASPA3 locally. This writes a local runtime and may take a long time.',
            )
        return RiskInfo('safe', False, 'Check whether RASPA3 is available locally')

    async def execute(self, params: dict) -> ToolResult:
        action = params.get('action', 'check')
        install_root = Path(params.get('install_dir') or _user_raspa3_root()).expanduser()
        existing = _resolve_raspa3_command()
        if action == 'check':
            return ToolResult(data=self._status(existing, install_root))
        if existing and not params.get('force'):
            return ToolResult(data={**self._status(existing, install_root), 'installed': False, 'message': 'RASPA3 already available'})

        root = _repo_or_resource_root()
        scripts_dir = root / 'scripts'
        pkg_script = scripts_dir / 'vendor-raspa3-pkg.sh'
        build_script = scripts_dir / 'build-raspa3.sh'
        package_raw = params.get('package_path') or os.getenv('MATGEN_RASPA3_PKG') or ''
        package_path = Path(str(package_raw)).expanduser() if package_raw else None
        source_dir = Path(str(params.get('source_dir') or os.getenv('MATGEN_RASPA3_SOURCE') or '~/.matgen/sources/RASPA3')).expanduser()
        repo_url = str(params.get('repo_url') or os.getenv('MATGEN_RASPA3_REPO') or 'https://github.com/iRASPA/RASPA3.git')
        raspa_ref = str(params.get('ref') or os.getenv('MATGEN_RASPA3_REF') or 'v3.1.0')
        prefer = params.get('prefer') or 'auto'

        if prefer in {'auto', 'package'} and package_path and package_path.exists():
            if not pkg_script.exists():
                raise RuntimeError(f'RASPA3 package installer script not found: {pkg_script}')
            command = [str(pkg_script), str(package_path)]
        elif prefer in {'auto', 'source'}:
            if not build_script.exists():
                raise RuntimeError(f'RASPA3 build script not found: {build_script}')
            command = [str(build_script)]
        else:
            raise RuntimeError(
                'No RASPA3 install source available. Provide package_path to an official mac-arm64 .pkg, '
                'or allow MatGen to clone https://github.com/iRASPA/RASPA3.git into ~/.matgen/sources/RASPA3.'
            )

        install_root.mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        env['MATGEN_RASPA3_INSTALL_DIR'] = str(install_root)
        env['MATGEN_RASPA3_SOURCE'] = str(source_dir)
        env['MATGEN_RASPA3_REPO'] = repo_url
        env['MATGEN_RASPA3_REF'] = raspa_ref
        timeout = int(params.get('timeout_seconds') or 7200)
        proc = await asyncio.create_subprocess_exec(
            *command,
            cwd=str(root),
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise RuntimeError(f'RASPA3 configuration timed out after {timeout}s')
        stdout_text = stdout.decode('utf-8', errors='replace')
        stderr_text = stderr.decode('utf-8', errors='replace')
        if proc.returncode != 0:
            raise RuntimeError(f'RASPA3 configuration failed with code {proc.returncode}: {stderr_text[-4000:] or stdout_text[-4000:]}')

        command_path = str(install_root / 'bin' / 'raspa3')
        if not Path(command_path).exists():
            command_path = _resolve_raspa3_command()
        if not command_path:
            raise RuntimeError('RASPA3 install completed but no executable was found')

        log_path = self._write_log(install_root, stdout_text, stderr_text)
        status = self._status(command_path, install_root)
        status.update({'installed': True, 'stdoutTail': stdout_text[-4000:], 'stderrTail': stderr_text[-4000:]})
        return ToolResult(data=status, artifact=_artifact(log_path.name, 'log', log_path))

    def _status(self, command: str, install_root: Path) -> dict:
        return {
            'status': 'online' if command else 'offline',
            'command': command,
            'installDir': str(install_root),
            'configuredByEnv': bool(os.getenv('MATGEN_RASPA3_COMMAND')),
            'userRuntimeExists': (install_root / 'bin' / 'raspa3').exists(),
            'message': 'RASPA3 is available' if command else 'RASPA3 is not available locally',
        }

    def _write_log(self, install_root: Path, stdout: str, stderr: str) -> Path:
        log_dir = install_root / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f'configure_raspa3_{int(time.time())}.log'
        log_path.write_text('STDOUT\n======\n' + stdout + '\n\nSTDERR\n======\n' + stderr, encoding='utf-8')
        return log_path


class BuildRASPA3IsothermInputsTool(BaseTool):
    name = 'build_raspa3_isotherm_inputs'
    description = 'Generate RASPA3 JSON input folders for an adsorption isotherm.'
    schema_ = {
        'type': 'object',
        'properties': {
            'molecule': {'type': 'string', 'default': 'N2'},
            'temperature': {'type': 'number', 'default': 77},
            'pressure_start_bar': {'type': 'number', 'default': 0},
            'pressure_end_bar': {'type': 'number', 'default': 1},
            'pressure_points': {'type': 'integer', 'default': 11},
            'cycles': {'type': 'integer', 'default': 10000},
            'initialization_cycles': {'type': 'integer', 'default': 2000},
            'unit_cells': {'type': 'array', 'items': {'type': 'integer'}, 'default': [1, 1, 1]},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('project_id', 'default')
        structure = params.get('structure') or {}
        molecule = str(params.get('molecule') or 'N2')
        temperature = float(params.get('temperature') or 77)
        pressures = _pressure_grid(
            float(params.get('pressure_start_bar', 0)),
            float(params.get('pressure_end_bar', 1)),
            int(params.get('pressure_points') or 11),
        )
        cycles = int(params.get('cycles') or 10000)
        init_cycles = int(params.get('initialization_cycles') or 2000)
        unit_cells = params.get('unit_cells') if isinstance(params.get('unit_cells'), list) else [1, 1, 1]
        run_id = params.get('run_id') or f'{_safe_name(molecule)}_{int(temperature)}K_{uuid.uuid4().hex[:8]}'
        run_dir = _project_dir(project_id, 'raspa3', str(run_id))
        framework_name = _safe_name(structure.get('name') or 'current_structure')
        framework_file = f'{framework_name}.cif'
        (run_dir / framework_file).write_text(_structure_cif(structure), encoding='utf-8')

        manifest = {
            'run_id': run_id,
            'engine': 'raspa3',
            'molecule': molecule,
            'temperature_K': temperature,
            'pressures_bar': pressures,
            'cycles': cycles,
            'initialization_cycles': init_cycles,
            'framework_file': framework_file,
            'points': [],
        }
        for index, pressure_bar in enumerate(pressures):
            point_dir = run_dir / f'P_{index:03d}_{pressure_bar:g}bar'
            point_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(run_dir / framework_file, point_dir / framework_file)
            (point_dir / f'{molecule}.json').write_text(json.dumps(_molecule_json(molecule), indent=2), encoding='utf-8')
            (point_dir / 'force_field.json').write_text(json.dumps(_force_field_json(molecule, structure), indent=2), encoding='utf-8')
            pressure_pa = max(float(pressure_bar), 1e-12) * 100000.0
            simulation = {
                'SimulationType': 'MonteCarlo',
                'NumberOfCycles': cycles,
                'NumberOfInitializationCycles': init_cycles,
                'PrintEvery': max(100, min(cycles, 1000)),
                'Systems': [{
                    'Type': 'Framework',
                    'Name': framework_name,
                    'NumberOfUnitCells': unit_cells[:3],
                    'ExternalTemperature': temperature,
                    'ExternalPressure': pressure_pa,
                    'ChargeMethod': 'None',
                }],
                'Components': [{
                    'Name': molecule,
                    'FugacityCoefficient': 1.0,
                    'IdealGasRosenbluthWeight': 1.0,
                    'TranslationProbability': 0.5,
                    'ReinsertionProbability': 0.5,
                    'SwapProbability': 1.0,
                    'WidomProbability': 1.0,
                    'CreateNumberOfMolecules': 0,
                }],
            }
            (point_dir / 'simulation.json').write_text(json.dumps(simulation, indent=2), encoding='utf-8')
            manifest['points'].append({'pressure_bar': pressure_bar, 'pressure_pa': pressure_pa, 'dir': str(point_dir)})

        manifest_path = run_dir / 'isotherm_manifest.json'
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=manifest, artifact=_artifact('isotherm_manifest.json', 'json', manifest_path))


class RunRASPA3IsothermTool(BaseTool):
    name = 'run_raspa3_isotherm'
    description = 'Run a generated RASPA3 isotherm manifest locally or submit it to SSH/Slurm. Real mode requires confirmation.'
    schema_ = {
        'type': 'object',
        'properties': {
            'manifest_path': {'type': 'string'},
            'mode': {'type': 'string', 'enum': ['dry_run', 'real'], 'default': 'real'},
            'execution_target': {'type': 'string', 'enum': ['local', 'ssh_slurm'], 'default': 'ssh_slurm'},
            'hostId': {'type': 'string'},
            'remoteRoot': {'type': 'string'},
            'moduleCommands': {'type': 'array', 'items': {'type': 'string'}},
            'raspaCommand': {'type': 'string'},
            'slurmPartition': {'type': 'string'},
            'slurmQos': {'type': 'string'},
            'arrayConcurrency': {'type': 'integer', 'default': 4},
            'fetch_after_completion': {'type': 'boolean', 'default': False},
            'timeout_seconds': {'type': 'number', 'default': 3600},
        },
        'required': ['manifest_path'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        if params.get('mode', 'real') == 'real':
            target = params.get('execution_target') or params.get('executionTarget') or 'ssh_slurm'
            return RiskInfo('high', True, f'Run RASPA3 isotherm via {target}')
        return RiskInfo('safe', False, 'Validate RASPA3 isotherm manifest without running')

    async def execute(self, params: dict) -> ToolResult:
        raw_manifest_path = str(params.get('manifest_path') or '').strip()
        if not raw_manifest_path:
            raise RuntimeError('manifest_path is required for run_raspa3_isotherm')
        manifest_path = Path(raw_manifest_path).expanduser()
        if manifest_path.is_dir():
            raise RuntimeError(f'RASPA3 manifest_path must be a file, got directory: {manifest_path}')
        if not manifest_path.exists():
            raise RuntimeError(f'RASPA3 manifest not found: {manifest_path}')
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if params.get('mode') == 'dry_run':
            return ToolResult(data={'status': 'validated', 'manifest_path': str(manifest_path), 'points': len(manifest.get('points') or [])})

        execution_target = params.get('execution_target') or params.get('executionTarget') or ('ssh_slurm' if params.get('hostId') or params.get('host_id') else 'local')
        if execution_target == 'ssh_slurm':
            return await self._submit_ssh_slurm(manifest_path, manifest, params)

        command = _resolve_raspa3_command()
        if not command:
            raise RuntimeError('RASPA3 command not found. Ask the agent to run configure_local_raspa3, provide a RASPA3 macOS package, or set MATGEN_RASPA3_COMMAND.')
        timeout = float(params.get('timeout_seconds') or os.getenv('MATGEN_RASPA_TIMEOUT_SECONDS', '3600'))
        results = []
        for point in manifest.get('points') or []:
            point_dir = Path(point['dir'])
            proc = await asyncio.create_subprocess_exec(
                command,
                cwd=str(point_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                raise RuntimeError(f'RASPA3 timed out at {point.get("pressure_bar")} bar after {timeout:.0f}s')
            stdout_text = stdout.decode('utf-8', errors='replace')
            stderr_text = stderr.decode('utf-8', errors='replace')
            (point_dir / 'stdout.log').write_text(stdout_text, encoding='utf-8')
            (point_dir / 'stderr.log').write_text(stderr_text, encoding='utf-8')
            results.append({
                'pressure_bar': point.get('pressure_bar'),
                'return_code': proc.returncode,
                'stdout_tail': stdout_text[-2000:],
                'stderr_tail': stderr_text[-2000:],
            })
            if proc.returncode != 0:
                raise RuntimeError(f'RASPA3 failed at {point.get("pressure_bar")} bar: {stderr_text[-1000:]}')

        run_dir = manifest_path.parent
        result_path = run_dir / 'raspa3_run_results.json'
        result_path.write_text(json.dumps({'status': 'completed', 'results': results}, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data={'status': 'completed', 'results': results}, artifact=_artifact(result_path.name, 'json', result_path))

    async def _submit_ssh_slurm(self, manifest_path: Path, manifest: dict, params: dict) -> ToolResult:
        from app.db import get_db
        from app.services.ssh.host_manager import SSHHostManager
        from app.services.ssh.hpc_tools import run_remote_command, test_ssh_connection, upload_text_remote, upload_tree_remote

        host_id = params.get('hostId') or params.get('host_id')
        if not host_id:
            raise RuntimeError('hostId is required for execution_target="ssh_slurm"')
        with get_db() as db:
            host = SSHHostManager(db).get_host(host_id)
        if not host:
            raise RuntimeError(f'SSH host not found: {host_id}')

        connection = await test_ssh_connection(host)
        if not connection.get('success'):
            raise RuntimeError(f'SSH connection failed for {host_id}: {connection.get("message")}')

        project_id = params.get('project_id', 'default')
        session_id = params.get('session_id', '')
        run_name = _safe_name(manifest.get('run_id') or manifest_path.parent.name or f'raspa3_{uuid.uuid4().hex[:8]}')
        remote_root = str(params.get('remoteRoot') or params.get('remote_root') or host.work_dir or DEFAULT_REMOTE_ROOT).rstrip('/')
        remote_dir = f'{remote_root}/raspa3/{run_name}-{uuid.uuid4().hex[:8]}'
        point_dirs = []
        for point in manifest.get('points') or []:
            local_dir = Path(point.get('dir') or '')
            rel = local_dir.relative_to(manifest_path.parent).as_posix() if local_dir.is_absolute() and str(local_dir).startswith(str(manifest_path.parent)) else local_dir.name
            point_dirs.append(rel)

        points_tsv = '\n'.join(point_dirs) + '\n'
        (manifest_path.parent / 'points.tsv').write_text(points_tsv, encoding='utf-8')
        slurm_script = _raspa3_slurm_script(
            point_count=len(point_dirs),
            job_name='matgen-raspa3',
            partition=str(params.get('slurmPartition') or params.get('slurm_partition') or host.slurm_partition or ''),
            qos=str(params.get('slurmQos') or params.get('slurm_qos') or ''),
            walltime=str(params.get('walltime') or host.slurm_default_walltime or '01:00:00'),
            array_concurrency=int(params.get('arrayConcurrency') or params.get('array_concurrency') or 4),
            module_commands=params.get('moduleCommands') or params.get('module_commands'),
            raspa_command=str(params.get('raspaCommand') or params.get('raspa_command') or ''),
            timeout_seconds=int(params.get('timeout_seconds') or 3600),
        )
        (manifest_path.parent / 'run_raspa3_isotherm.slurm').write_text(slurm_script, encoding='utf-8')

        upload_summary = await upload_tree_remote(host, manifest_path.parent, remote_dir, timeout=180)
        await upload_text_remote(host, f'{remote_dir}/run_raspa3_isotherm.slurm', slurm_script, timeout=30)
        submit = await run_remote_command(host, f'cd {shlex.quote(remote_dir)} && sbatch run_raspa3_isotherm.slurm', timeout=30)
        stdout = submit.stdout.strip()
        stderr = submit.stderr.strip()
        match = re.search(r'Submitted batch job (\d+)', stdout)
        if not match:
            raise RuntimeError(f'RASPA3 Slurm submission failed: stdout={stdout} stderr={stderr}')
        job_id = match.group(1)
        now = int(time.time() * 1000)
        job_record = {
            'jobId': job_id,
            'hostId': host_id,
            'projectId': project_id,
            'sessionId': session_id,
            'remoteDir': remote_dir,
            'calcType': 'raspa3_isotherm',
            'status': 'submitted',
            'submittedAt': now,
            'notes': 'Submitted RASPA3 isotherm Slurm array via MatGen',
            'metadata': {
                'manifestPath': str(manifest_path),
                'pointCount': len(point_dirs),
                'upload': upload_summary,
                'stdout': stdout,
                'stderr': stderr,
                'remoteHost': host.to_dict(include_secrets=False),
            },
        }
        with get_db() as db:
            db.save_hpc_job(job_record)

        result_path = manifest_path.parent / 'raspa3_slurm_submission.json'
        result_path.write_text(json.dumps(job_record, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=job_record, artifact=_artifact(result_path.name, 'hpc_job', result_path))


class ParseRASPA3IsothermTool(BaseTool):
    name = 'parse_raspa3_isotherm'
    description = 'Parse RASPA3 isotherm point outputs into CSV and JSON artifacts.'
    schema_ = {
        'type': 'object',
        'properties': {'manifest_path': {'type': 'string'}},
        'required': ['manifest_path'],
    }

    async def execute(self, params: dict) -> ToolResult:
        raw_manifest_path = str(params.get('manifest_path') or '').strip()
        if not raw_manifest_path:
            raise RuntimeError('manifest_path is required for parse_raspa3_isotherm')
        manifest_path = Path(raw_manifest_path).expanduser()
        if manifest_path.is_dir():
            raise RuntimeError(f'RASPA3 manifest_path must be a file, got directory: {manifest_path}')
        if not manifest_path.exists():
            raise RuntimeError(f'RASPA3 manifest not found: {manifest_path}')
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        rows = []
        for point in manifest.get('points') or []:
            point_dir = Path(point['dir'])
            texts = []
            for candidate in [point_dir / 'stdout.log', point_dir / 'stderr.log', *point_dir.rglob('*.data'), *point_dir.rglob('*.txt')]:
                if candidate.exists() and candidate.is_file():
                    texts.append(candidate.read_text(encoding='utf-8', errors='replace')[:200000])
            combined = '\n'.join(texts)
            uptake = _extract_uptake(combined)
            rows.append({'pressure_bar': point.get('pressure_bar'), 'uptake': uptake, 'unit': 'unknown' if uptake is None else 'parsed'})

        run_dir = manifest_path.parent
        json_path = run_dir / 'isotherm.json'
        csv_path = run_dir / 'isotherm.csv'
        json_path.write_text(json.dumps({'manifest': manifest, 'isotherm': rows}, indent=2, ensure_ascii=False), encoding='utf-8')
        with csv_path.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=['pressure_bar', 'uptake', 'unit'])
            writer.writeheader()
            writer.writerows(rows)
        return ToolResult(
            data={'status': 'parsed', 'points': rows, 'json': str(json_path), 'csv': str(csv_path)},
            artifact=_artifact('isotherm.json', 'json', json_path),
        )


class FetchRASPA3IsothermResultsTool(BaseTool):
    name = 'fetch_raspa3_isotherm_results'
    description = 'Check a remote RASPA3 Slurm job and fetch parseable output summaries.'
    schema_ = {
        'type': 'object',
        'properties': {
            'jobId': {'type': 'string'},
            'hostId': {'type': 'string'},
            'remoteDir': {'type': 'string'},
        },
        'required': ['jobId', 'hostId', 'remoteDir'],
    }

    async def execute(self, params: dict) -> ToolResult:
        from app.db import get_db
        from app.services.ssh.host_manager import SSHHostManager
        from app.services.ssh.hpc_tools import check_slurm_job, run_remote_command

        job_id = str(params.get('jobId') or params.get('job_id') or '')
        host_id = str(params.get('hostId') or params.get('host_id') or '')
        remote_dir = str(params.get('remoteDir') or params.get('remote_dir') or '')
        if not job_id or not host_id or not remote_dir:
            raise RuntimeError('jobId, hostId and remoteDir are required')
        with get_db() as db:
            host = SSHHostManager(db).get_host(host_id)
        if not host:
            raise RuntimeError(f'SSH host not found: {host_id}')

        status = await check_slurm_job(host, job_id)
        listing = await run_remote_command(
            host,
            f'cd {shlex.quote(remote_dir)} && find . -maxdepth 3 -type f \\( -name "stdout.log" -o -name "stderr.log" -o -name "*.data" -o -name "_matgen_point_status.json" \\) | sort | head -200',
            timeout=30,
        )
        files = [line.strip() for line in listing.stdout.splitlines() if line.strip()]
        combined_parts = []
        for rel in files[:80]:
            cat = await run_remote_command(host, f'cd {shlex.quote(remote_dir)} && printf "\\n__MATGEN_FILE__ {shlex.quote(rel)}\\n" && tail -200 {shlex.quote(rel)}', timeout=30)
            combined_parts.append(cat.stdout)
        combined = '\n'.join(combined_parts)
        uptake = _extract_uptake(combined)
        summary = {
            'jobId': job_id,
            'hostId': host_id,
            'remoteDir': remote_dir,
            'slurm': status,
            'files': files,
            'uptakeHint': uptake,
            'rawExcerpt': combined[:12000],
        }
        with get_db() as db:
            db.update_hpc_job(job_id, status=status.get('state') or status.get('status') or 'unknown', metadata={**(db.get_hpc_job(job_id) or {}).get('metadata', {}), 'lastFetch': summary})
        out_dir = _project_dir(params.get('project_id', 'default'), 'raspa3', 'remote_fetch')
        out = out_dir / f'raspa3_remote_{_safe_name(job_id)}.json'
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=summary, artifact=_artifact(out.name, 'json', out))


def _extract_uptake(text: str) -> float | None:
    patterns = [
        r'(?:absolute|excess)?\s*(?:adsorption|loading|uptake)[^\n:=]*[:=]\s*([-+]?\d+(?:\.\d+)?)',
        r'Average loading[^\n]*?([-+]?\d+(?:\.\d+)?)',
    ]
    for pattern in patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            try:
                return float(matches[-1])
            except ValueError:
                pass
    return None


def _raspa3_slurm_script(
    *,
    point_count: int,
    job_name: str,
    partition: str,
    qos: str,
    walltime: str,
    array_concurrency: int,
    module_commands: list[str] | None,
    raspa_command: str,
    timeout_seconds: int,
) -> str:
    directives = [
        '#!/bin/bash',
        f'#SBATCH -J {job_name}',
        '#SBATCH -o logs/raspa3_%A_%a.out',
        '#SBATCH -e logs/raspa3_%A_%a.err',
        f'#SBATCH -t {walltime or "01:00:00"}',
        f'#SBATCH --array=1-{max(1, point_count)}%{max(1, array_concurrency)}',
    ]
    if partition:
        directives.append(f'#SBATCH --partition={partition}')
    if qos:
        directives.append(f'#SBATCH --qos={qos}')
    modules = module_commands or [
        'module load raspa3/3.0.28 || module load raspa/3.0 || module load raspa/3 || true',
    ]
    module_block = '\n'.join(modules)
    command_probe = (
        f'RASPA_EXE={shlex.quote(raspa_command)}\n'
        'if [ -z "$RASPA_EXE" ]; then\n'
        '  for candidate in raspa3 simulate raspa; do\n'
        '    if command -v "$candidate" >/dev/null 2>&1; then RASPA_EXE="$candidate"; break; fi\n'
        '  done\n'
        'fi\n'
        'if [ -z "$RASPA_EXE" ]; then\n'
        '  echo "RASPA3 command not found on remote host" >&2\n'
        '  exit 127\n'
        'fi'
    )
    body = f"""
set -euo pipefail
mkdir -p logs

{module_block}
{command_probe}

POINT_DIR=$(sed -n "${{SLURM_ARRAY_TASK_ID}}p" points.tsv)
if [ -z "${{POINT_DIR:-}}" ]; then
  echo "Missing pressure point for task $SLURM_ARRAY_TASK_ID" >&2
  exit 2
fi

cd "$POINT_DIR"
echo "{{\\"status\\":\\"running\\",\\"task\\":$SLURM_ARRAY_TASK_ID,\\"started_at\\":\\"$(date -Is)\\"}}" > _matgen_point_status.json
set +e
timeout {int(timeout_seconds)} "$RASPA_EXE" > stdout.log 2> stderr.log
code=$?
set -e
echo "{{\\"status\\":\\"finished\\",\\"return_code\\":$code,\\"finished_at\\":\\"$(date -Is)\\"}}" > _matgen_point_status.json
exit $code
"""
    return '\n'.join(directives) + body


class PrepareVASPAdsorptionWorkflowTool(BaseTool):
    name = 'prepare_vasp_adsorption_workflow'
    description = 'Prepare host/guest/host+guest VASP adsorption energy folders without POTCAR contents.'
    schema_ = {
        'type': 'object',
        'properties': {
            'adsorbate': {'type': 'string', 'default': 'N2'},
            'site_id': {'type': 'string', 'default': 'site_1'},
            'stage': {'type': 'string', 'enum': ['pre_scf', 'geo_opt', 'static'], 'default': 'pre_scf'},
            'encut': {'type': 'integer', 'default': 500},
            'kpoints': {'type': 'string', 'default': 'Gamma 1x1x1'},
        },
    }

    async def execute(self, params: dict) -> ToolResult:
        project_id = params.get('project_id', 'default')
        structure = params.get('structure') or {}
        adsorbate = _safe_name(params.get('adsorbate') or 'N2')
        site_id = _safe_name(params.get('site_id') or 'site_1')
        stage = params.get('stage') or 'pre_scf'
        root = _project_dir(project_id, 'vasp_adsorption', f'{adsorbate}_{site_id}_{uuid.uuid4().hex[:8]}')
        for subdir in ['host', 'guest', site_id, 'analysis', 'logs']:
            (root / subdir).mkdir(parents=True, exist_ok=True)

        poscar_text = _poscar_from_structure(structure)
        for folder in [root / 'host', root / site_id]:
            (folder / 'POSCAR').write_text(poscar_text, encoding='utf-8')
            (folder / 'INCAR').write_text(_incar(stage, int(params.get('encut') or 500)), encoding='utf-8')
            (folder / 'KPOINTS').write_text(_kpoints(str(params.get('kpoints') or 'Gamma 1x1x1')), encoding='utf-8')
            (folder / 'job.slurm').write_text(_job_slurm(folder.name), encoding='utf-8')
            (folder / 'generate_potcar.sh').write_text(_potcar_script(), encoding='utf-8')
        (root / 'guest' / 'POSCAR').write_text(_guest_poscar(adsorbate), encoding='utf-8')
        (root / 'guest' / 'INCAR').write_text(_incar('static', int(params.get('encut') or 500)), encoding='utf-8')
        (root / 'guest' / 'KPOINTS').write_text(_kpoints('Gamma 1x1x1'), encoding='utf-8')
        (root / 'guest' / 'job.slurm').write_text(_job_slurm('guest'), encoding='utf-8')
        (root / 'guest' / 'generate_potcar.sh').write_text(_potcar_script(), encoding='utf-8')

        metadata = {
            'workflow': 'vasp_adsorption_energy',
            'adsorbate': adsorbate,
            'site_id': site_id,
            'stage': stage,
            'formula': 'Eads = E(host+guest) - E(host) - E(guest)',
            'potcar_policy': 'POTCAR contents are never generated, read, or returned by Urania.',
            'root': str(root),
        }
        metadata_path = root / 'metadata.json'
        metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=metadata, artifact=_artifact('vasp_adsorption_metadata.json', 'json', metadata_path))


class ParseVASPEnergyTool(BaseTool):
    name = 'parse_vasp_energy'
    description = 'Parse final VASP TOTEN energies from OUTCAR or OSZICAR files.'
    schema_ = {'type': 'object', 'properties': {'root': {'type': 'string', 'default': '.'}}}

    async def execute(self, params: dict) -> ToolResult:
        root = Path(str(params.get('root') or '.')).expanduser()
        rows = []
        for outcar in sorted(root.rglob('OUTCAR')):
            rows.append(_parse_vasp_file(outcar))
        if not rows:
            for oszicar in sorted(root.rglob('OSZICAR')):
                rows.append(_parse_vasp_file(oszicar))
        out = root / 'vasp_energies.csv'
        with out.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=['label', 'path', 'energy_ev', 'num_ionic_steps', 'converged_hint', 'errors'])
            writer.writeheader()
            writer.writerows(rows)
        return ToolResult(data={'rows': rows, 'csv': str(out)}, artifact=_artifact(out.name, 'csv', out))


class CheckVASPConvergenceTool(BaseTool):
    name = 'check_vasp_convergence'
    description = 'Classify VASP calculation folders without modifying outputs.'
    schema_ = {'type': 'object', 'properties': {'root': {'type': 'string', 'default': '.'}}}

    async def execute(self, params: dict) -> ToolResult:
        root = Path(str(params.get('root') or '.')).expanduser()
        folders = sorted({p.parent for p in root.rglob('OUTCAR')} | {p.parent for p in root.rglob('OSZICAR')}) or [root]
        rows = [_classify_vasp_folder(folder) for folder in folders]
        out = root / 'vasp_status.csv'
        with out.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=['folder', 'status', 'reason', 'suggestion'])
            writer.writeheader()
            writer.writerows(rows)
        return ToolResult(data={'rows': rows, 'csv': str(out)}, artifact=_artifact(out.name, 'csv', out))


class CalcAdsorptionEnergyTool(BaseTool):
    name = 'calc_adsorption_energy'
    description = 'Calculate Eads = E(host+guest) - E(host) - n E(guest).'
    schema_ = {
        'type': 'object',
        'properties': {
            'host_energy_ev': {'type': 'number'},
            'guest_energy_ev': {'type': 'number'},
            'host_guest_energy_ev': {'type': 'number'},
            'n': {'type': 'number', 'default': 1},
        },
        'required': ['host_energy_ev', 'guest_energy_ev', 'host_guest_energy_ev'],
    }

    async def execute(self, params: dict) -> ToolResult:
        n = float(params.get('n') or 1)
        eads_ev = (float(params['host_guest_energy_ev']) - float(params['host_energy_ev']) - n * float(params['guest_energy_ev'])) / n
        eads_kjmol = eads_ev * EV_TO_KJMOL
        result = {
            'Eads_ev': eads_ev,
            'Eads_kJ_mol': eads_kjmol,
            'sign_convention': 'Eads = E(host+guest) - E(host) - E(guest); negative is exothermic/stabilizing.',
        }
        out = _project_dir(params.get('project_id', 'default'), 'vasp_adsorption', 'analysis') / 'adsorption_energy.json'
        out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=result, artifact=_artifact(out.name, 'json', out))


class PackageVASPHPCJobTool(BaseTool):
    name = 'package_vasp_hpc_job'
    description = 'Prepare a VASP HPC upload/submission summary. Does not upload or submit.'
    schema_ = {
        'type': 'object',
        'properties': {
            'workflow_root': {'type': 'string'},
            'remote_target': {'type': 'string'},
            'job_name': {'type': 'string', 'default': 'urania-vasp'},
        },
        'required': ['workflow_root'],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo('medium', True, 'Package VASP HPC workflow for upload/submission review')

    async def execute(self, params: dict) -> ToolResult:
        root = Path(str(params.get('workflow_root'))).expanduser()
        if not root.exists():
            raise RuntimeError(f'workflow_root not found: {root}')
        files = [str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p.name != 'POTCAR']
        summary = {
            'workflow_root': str(root),
            'remote_target': params.get('remote_target') or '',
            'job_name': params.get('job_name') or 'urania-vasp',
            'file_count': len(files),
            'files': files,
            'potcar_policy': 'POTCAR is excluded. Generate it on the target system with generate_potcar.sh after approval.',
            'requires_confirmation': True,
        }
        out = root / 'hpc_package_summary.json'
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
        return ToolResult(data=summary, artifact=_artifact(out.name, 'json', out))


def _poscar_from_structure(structure: dict) -> str:
    atoms = structure.get('atoms') or []
    elements: list[str] = []
    counts: dict[str, int] = {}
    for atom in atoms:
        el = str(atom.get('element') or atom.get('symbol') or 'X')
        if el not in counts:
            elements.append(el)
            counts[el] = 0
        counts[el] += 1
    if not elements:
        elements = ['X']
        counts = {'X': 1}
        atoms = [{'element': 'X', 'x': 0, 'y': 0, 'z': 0}]
    lattice = structure.get('lattice') or {}
    a = float(lattice.get('a') or 20.0)
    b = float(lattice.get('b') or 20.0)
    c = float(lattice.get('c') or 20.0)
    vectors = lattice.get('vectors') if isinstance(lattice.get('vectors'), list) else None
    if not vectors or len(vectors) < 3:
        vectors = [[a, 0, 0], [0, b, 0], [0, 0, c]]
    lines = [
        _safe_name(structure.get('name') or 'Urania_structure'),
        '1.0',
        ' '.join(f'{float(v):.10f}' for v in vectors[0][:3]),
        ' '.join(f'{float(v):.10f}' for v in vectors[1][:3]),
        ' '.join(f'{float(v):.10f}' for v in vectors[2][:3]),
        ' '.join(elements),
        ' '.join(str(counts[el]) for el in elements),
        'Direct',
    ]
    for el in elements:
        for atom in atoms:
            atom_el = str(atom.get('element') or atom.get('symbol') or 'X')
            if atom_el != el:
                continue
            x, y, z = _atom_fractional(atom)
            lines.append(f'{x:.10f} {y:.10f} {z:.10f}')
    return '\n'.join(lines) + '\n'


def _guest_poscar(adsorbate: str) -> str:
    if adsorbate.upper() == 'N2':
        return 'N2 guest\n1.0\n20 0 0\n0 20 0\n0 0 20\nN\n2\nCartesian\n10 10 9.45\n10 10 10.55\n'
    return f'{adsorbate} guest\n1.0\n20 0 0\n0 20 0\n0 0 20\nX\n1\nCartesian\n10 10 10\n'


def _incar(stage: str, encut: int) -> str:
    nsw = 80 if stage == 'geo_opt' else 0
    ibrion = 2 if stage == 'geo_opt' else -1
    return f'''SYSTEM = Urania {stage}
ENCUT = {encut}
EDIFF = 1E-5
ISMEAR = 0
SIGMA = 0.05
LASPH = .TRUE.
IVDW = 12
NSW = {nsw}
IBRION = {ibrion}
ISIF = 2
'''


def _kpoints(value: str) -> str:
    match = re.search(r'(\d+)\s*x\s*(\d+)\s*x\s*(\d+)', value, flags=re.IGNORECASE)
    grid = match.groups() if match else ('1', '1', '1')
    return f'Automatic mesh\n0\nGamma\n{grid[0]} {grid[1]} {grid[2]}\n0 0 0\n'


def _job_slurm(name: str) -> str:
    return f'''#!/bin/bash
#SBATCH --job-name={_safe_name(name)}
#SBATCH --nodes=1
#SBATCH --ntasks=32
#SBATCH --time=24:00:00
#SBATCH --partition=compute

set -euo pipefail
# Load site-specific VASP modules here.
mpirun -np ${{SLURM_NTASKS}} vasp_std
'''


def _potcar_script() -> str:
    return '''#!/bin/bash
set -euo pipefail
echo "Generate POTCAR on the licensed HPC system. Urania never stores or prints POTCAR contents."
echo "Example: cat /path/to/potpaw_PBE/<ELEMENT>/POTCAR ... > POTCAR"
'''


def _parse_vasp_file(path: Path) -> dict:
    text = path.read_text(errors='ignore')
    if path.name == 'OUTCAR':
        matches = re.findall(r'free\s+energy\s+TOTEN\s+=\s+([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)', text)
    else:
        matches = re.findall(r'F=\s*([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)', text)
    errors = ';'.join(p for p in ['ZBRENT', 'EDDDAV', 'BRMIX', 'Sub-Space-Matrix is not hermitian', 'ERROR', 'Error'] if p in text)
    return {
        'label': path.parent.name,
        'path': str(path),
        'energy_ev': float(matches[-1]) if matches else None,
        'num_ionic_steps': len(matches),
        'converged_hint': 'reached required accuracy' in text or 'General timing and accounting informations' in text,
        'errors': errors,
    }


def _classify_vasp_folder(folder: Path) -> dict:
    outcar = folder / 'OUTCAR'
    oszicar = folder / 'OSZICAR'
    contcar = folder / 'CONTCAR'
    if not outcar.exists() and not oszicar.exists():
        return {'folder': str(folder), 'status': 'not_started', 'reason': 'no OUTCAR/OSZICAR', 'suggestion': 'check submission'}
    text = (outcar if outcar.exists() else oszicar).read_text(errors='ignore')
    if 'reached required accuracy' in text:
        return {'folder': str(folder), 'status': 'converged', 'reason': 'accuracy marker found', 'suggestion': 'parse energy'}
    for pattern, reason in {'ZBRENT': 'line_search_or_geometry_issue', 'EDDDAV': 'electronic_diagonalization_issue', 'BRMIX': 'charge_mixing_issue'}.items():
        if pattern in text:
            return {'folder': str(folder), 'status': 'failed_known', 'reason': reason, 'suggestion': 'inspect and repair after approval'}
    if contcar.exists() and contcar.stat().st_size > 0:
        return {'folder': str(folder), 'status': 'incomplete', 'reason': 'CONTCAR exists but no convergence marker', 'suggestion': 'consider restart after approval'}
    return {'folder': str(folder), 'status': 'failed_unknown', 'reason': 'no known convergence marker', 'suggestion': 'human review'}
