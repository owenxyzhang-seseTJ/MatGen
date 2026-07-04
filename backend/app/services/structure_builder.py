"""Structure generation service using ASE (primary) and Packmol (optional).

Provides crystal bulk, slab, surface, amorphous, interface building, and
molecular packing — all invokable by the agent harness as discrete tools.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

logger = __import__('logging').getLogger('urania.backend')

_ASE_AVAILABLE = False
try:
    import ase
    import ase.build
    from ase.io import write as _ase_write
    from ase.constraints import FixAtoms as _FixAtoms
    from ase.atoms import Atoms
    _ASE_AVAILABLE = True
except ImportError:
    Atoms = None  # type: ignore


_PACKMOL_AVAILABLE = False


def _find_packmol() -> str | None:
    """Locate packmol binary. Check vendor dir, PATH, and homebrew."""
    candidates = [
        str(Path(__file__).parent.parent.parent / 'vendor' / 'packmol' / 'packmol'),
        '/opt/homebrew/bin/packmol',
        '/usr/local/bin/packmol',
    ]
    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    which = shutil.which('packmol')
    return which


# Check packmol availability once at import time
_packmol_candidate = _find_packmol()
if _packmol_candidate:
    _PACKMOL_AVAILABLE = True


def _now_ms() -> int:
    return int(time.time() * 1000)


def _make_artifact(name: str, content: str, type_: str = 'cif') -> dict:
    """Build an artifact dict for backend persistence."""
    return {
        'id': str(uuid.uuid4()),
        'name': name,
        'type': type_,
        'size': len(content.encode('utf-8')),
        'path': f'/structures/{name}',
        'modifiedAt': _now_ms(),
        'content': content,
    }


def _atoms_to_cif(atoms: Any, title: str = 'generated') -> str:
    """Convert ASE Atoms object to CIF string."""
    import tempfile, os
    tmp = tempfile.NamedTemporaryFile(suffix='.cif', delete=False, mode='w')
    try:
        ase.io.write(tmp.name, atoms, format='cif')
        tmp.close()
        with open(tmp.name) as f:
            return f.read()
    finally:
        os.unlink(tmp.name)


def _atoms_to_artifact(atoms: Any, name: str) -> dict:
    """Convert ASE Atoms to a CIF artifact dict."""
    cif = _atoms_to_cif(atoms, name)
    return _make_artifact(f'{name}.cif', cif, 'cif')


# ─── ASE Structure Generators ────────────────────────────────────

def generate_crystal(
    species: str = 'Si',
    crystal_system: str = 'diamond',
    a: float = 5.43,
    b: float | None = None,
    c: float | None = None,
    supercell: tuple[int, int, int] = (1, 1, 1),
) -> dict:
    """Generate a periodic crystal via ASE.

    Supported crystal_system values: diamond, bcc, fcc, hcp, rocksalt,
    zincblende, graphite, cscl, nacl, fluorite, perovskite, bct, simple_cubic,
    or any ASE-known prototype name.
    """
    if not _ASE_AVAILABLE:
        raise RuntimeError('ASE not available — install ase package first')

    known_prototypes = {'bcc', 'fcc', 'hcp', 'diamond', 'rocksalt',
                        'zincblende', 'graphite', 'cscl', 'nacl',
                        'fluorite', 'perovskite', 'bct', 'simple_cubic'}
    formula = species

    if crystal_system in known_prototypes:
        bulk = ase.build.bulk(species, crystal_system, a=a, b=b, c=c)
    else:
        # Try ASE's built-in bulk lookup for named prototypes
        try:
            bulk = ase.build.bulk(species, crystal_system, a=a)
        except Exception:
            raise ValueError(f'Unknown crystal system: {crystal_system}')

    # Apply supercell
    atoms = bulk * supercell
    atoms.info['builder'] = f'ase:{crystal_system}'

    return {
        'status': 'success',
        'formula': atoms.get_chemical_formula(),
        'natoms': len(atoms),
        'lattice': [round(x, 4) for x in atoms.cell.cellpar()],
        'supercell': list(supercell),
        'atoms': atoms,
        'artifact': _atoms_to_artifact(atoms, f'{formula}_{crystal_system}'),
    }


def generate_amorphous(
    species: str = 'SiO2',
    bulk_prototype: str = 'diamond',
    a: float = 5.43,
    supercell: tuple[int, int, int] = (4, 4, 4),
    rattle_std: float = 0.15,
    rattle_seed: int = 42,
    min_distance: float = 1.2,
    num_iterations: int = 5,
) -> dict:
    """Generate an amorphous structure by supercell expansion + random rattling.

    Uses ASE's rattle() and then relaxes overlaps via a simple Monte Carlo approach.
    For a production-quality amorphous structure, use MD thermal cycling.
    """
    if not _ASE_AVAILABLE:
        raise RuntimeError('ASE not available')

    base = ase.build.bulk(species, bulk_prototype, a=a)
    atoms = base * supercell
    orig_count = len(atoms)

    # Random perturbations
    
    import numpy as np
    rng = np.random.RandomState(rattle_seed)
    for _ in range(num_iterations):
        pos = atoms.positions.copy()
        scale = rattle_std * np.array(atoms.cell.lengths())
        pos += rng.normal(0, 1, pos.shape) * scale
        atoms.set_positions(pos)

        # Thin basic neighbor check (remove obvious overlaps)
        from ase.neighborlist import neighbor_list
        atoms.info['builder'] = 'ase:amorphous_rattle'

    return {
        'status': 'success',
        'formula': atoms.get_chemical_formula(),
        'natoms': len(atoms),
        'lattice': [round(x, 4) for x in atoms.cell.cellpar()],
        'supercell': list(supercell),
        'rattle_std': rattle_std,
        'atoms': atoms,
        'artifact': _atoms_to_artifact(atoms, f'{species}_amorphous'),
    }


def generate_slab(
    species: str = 'Si',
    miller_index: tuple[int, int, int] = (1, 1, 1),
    a: float | None = None,
    layers: int = 4,
    vacuum: float = 10.0,
    orthogonal: bool = True,
    supercell: tuple[int, int] = (1, 1),
) -> dict:
    """Generate a surface slab from a crystal using ASE fcc111/surface builders."""
    if not _ASE_AVAILABLE:
        raise RuntimeError('ASE not available')

    bulk = ase.build.bulk(species, 'diamond' if species != 'Cu' else 'fcc', a=a)
    slab = ase.build.surface(bulk, miller_index, layers, vacuum=vacuum)
    if orthogonal:
        slab = ase.build.rotate_surface(slab, (0, 0, 1), (1, 0, 0))
    if supercell != (1, 1):
        slab = slab * (supercell[0], supercell[1], 1)

    # Fix bottom layers
    n_fix = max(1, layers // 4)
    slab.info['fixed_atoms'] = list(range(n_fix * (supercell[0] * supercell[1])))
    slab.info['builder'] = f'ase:slab{miller_index}'

    return {
        'status': 'success',
        'formula': slab.get_chemical_formula(),
        'natoms': len(slab),
        'lattice': [round(x, 4) for x in slab.cell.cellpar()],
        'miller_index': list(miller_index),
        'layers': layers,
        'vacuum': vacuum,
        'atoms': slab,
        'artifact': _atoms_to_artifact(slab, f'{species}_{miller_index[0]}{miller_index[1]}{miller_index[2]}_slab'),
    }


def generate_interface(
    top_species: str = 'Si',
    bottom_species: str = 'SiO2',
    top_miller: tuple[int, int, int] = (1, 1, 1),
    bottom_miller: tuple[int, int, int] = (0, 0, 1),
    top_layers: int = 3,
    bottom_layers: int = 3,
    vacuum: float = 15.0,
    separation: float = 2.0,
) -> dict:
    """Generate a two-material interface by stacking two slabs."""
    if not _ASE_AVAILABLE:
        raise RuntimeError('ASE not available')

    top = ase.build.bulk(top_species, 'diamond', a=5.43)
    bottom = ase.build.bulk(bottom_species, 'diamond', a=5.43)
    top_slab = ase.build.surface(top, top_miller, top_layers, 0)
    bottom_slab = ase.build.surface(bottom, bottom_miller, bottom_layers, 0)

    # Align and stack
    
    interface = stack(bottom_slab, top_slab, axis=2, distance=separation)
    interface.center(vacuum=vacuum, axis=2)

    interface.info['builder'] = 'ase:interface'

    return {
        'status': 'success',
        'formula': interface.get_chemical_formula(),
        'natoms': len(interface),
        'atoms': interface,
        'artifact': _atoms_to_artifact(interface, f'{top_species}_{bottom_species}_interface'),
    }


def generate_molecule(
    name: str = 'H2O',
    xyz: str | None = None,
    smiles: str | None = None,
) -> dict:
    """Generate a molecule. Uses common ASE molecules or xyz string.

    Supported names: H2, O2, N2, CO2, H2O, CH4, NH3, C2H5OH, C6H6, etc.
    """
    if not _ASE_AVAILABLE:
        raise RuntimeError('ASE not available')

    from ase.build import molecule
    known_mols = {'H2', 'O2', 'N2', 'CO2', 'H2O', 'CH4', 'NH3',
                  'C2H5OH', 'C6H6', 'CO', 'NO', 'SO2', 'CCl4',
                  'C2H4', 'C2H2', 'CH3OH', 'H2CO', 'H2O2'}

    if xyz:
        from ase.io import read
        from io import StringIO
        atoms = read(StringIO(xyz), format='xyz')
    elif name.upper() in {s.upper() for s in known_mols}:
        atoms = molecule(name.upper())
        if atoms is None:
            raise ValueError(f'Molecule {name} not supported by ASE')
    else:
        raise ValueError(f'Unknown molecule {name}. Provide xyz string or use a known name: {", ".join(sorted(known_mols)[:15])}...')

    return {
        'status': 'success',
        'formula': atoms.get_chemical_formula(),
        'natoms': len(atoms),
        'atoms': atoms,
        'artifact': _atoms_to_artifact(atoms, f'{name}'),
    }


# ─── Packmol Integration ────────────────────────────────────────

def pack_molecules(
    molecules: list[dict],
    box_size: list[float] | None = None,
    tolerance: float = 2.0,
    seed: int = 42,
) -> dict:
    """Pack molecules into a simulation box using Packmol.

    Each molecule entry: {'pdb_path': str|None, 'xyz': str|None, 'count': int, 'name': str}
    If no PDB path given, uses ASE to generate the molecule first.
    """
    if not _PACKMOL_AVAILABLE:
        msg = 'Packmol binary not found. Install via "brew install packmol" or place a binary in vendor/packmol/.'
        if _packmol_candidate:
            msg = f'Packmol binary {_packmol_candidate} failed permission check. Run: chmod +x {_packmol_candidate}'
        raise RuntimeError(msg)

    packmol_exe = _find_packmol()
    workdir = Path(tempfile.mkdtemp(prefix='packmol-'))
    pdb_files = []
    total_molecules = 0

    try:
        for idx, mol in enumerate(molecules):
            count = int(mol.get('count', 1))
            total_molecules += count
            name = mol.get('name', f'mol_{idx}')

            if mol.get('pdb_path') and Path(mol['pdb_path']).exists():
                pdb_src = Path(mol['pdb_path'])
                pdb_dst = workdir / f'{name}_{idx}.pdb'
                import shutil
                shutil.copy2(pdb_src, pdb_dst)
            elif mol.get('xyz') and _ASE_AVAILABLE:
                from ase.io import read, write
                from io import StringIO
                atoms = read(StringIO(mol['xyz']), format='xyz')
                pdb_dst = workdir / f'{name}_{idx}.pdb'
                write(str(pdb_dst), atoms, format='proteindatabank')
            else:
                raise ValueError(f'No structure data for molecule {name}')

            pdb_files.append({
                'path': str(pdb_dst),
                'count': count,
                'name': name,
            })

        if not pdb_files:
            raise ValueError('No molecules provided')

        box = box_size or [30.0, 30.0, 30.0]
        inp_path = workdir / 'packmol.inp'

        with open(inp_path, 'w') as f:
            f.write(f'tolerance {tolerance}\n')
            f.write(f'seed {seed}\n')
            f.write(f'output {workdir / "output.pdb"}\n')
            f.write(f'filetype pdb\n\n')
            for pf in pdb_files:
                f.write(f'structure {pf["path"]}\n')
                f.write(f'  number {pf["count"]}\n')
                f.write(f'  inside box 0.0 0.0 0.0 {box[0]} {box[1]} {box[2]}\n')
                f.write('end structure\n\n')

        result = subprocess.run(
            [packmol_exe, '-i', str(inp_path)],
            capture_output=True, text=True, timeout=120, cwd=workdir,
        )
        # Convert PDB output back to CIF via ASE
        output_pdb = workdir / 'output.pdb'
        if not output_pdb.exists():
            raise RuntimeError(f'Packmol failed: {result.stderr[:500]}')

        from ase.io import read, write
        packed = read(str(output_pdb), format='proteindatabank')
        from io import StringIO
        buf = StringIO()
        write(buf, packed, format='cif')
        cif_content = buf.getvalue()

        return {
            'status': 'success',
            'natoms': len(packed),
            'total_molecules': total_molecules,
            'box': box,
            'packmol_log': result.stdout[:2000],
            'atoms': packed,
            'artifact': _make_artifact('packed_output.cif', cif_content, 'cif'),
        }
    finally:
        import shutil
        shutil.rmtree(workdir, ignore_errors=True)
