"""
RDKit geometry optimizer — MMFF94 / UFF backend.

POST /structures/:id/optimize  { "method": "mmff" | "uff", "maxIterations": 500 }
→ returns optimized structure with updated atom positions.

If RDKit is not installed, returns a clear error message with install instructions.
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Lazy import — only import rdkit when actually used
_rdkit_available: Optional[bool] = None


def _check_rdkit() -> bool:
    """Return True if RDKit is importable."""
    global _rdkit_available
    if _rdkit_available is None:
        try:
            from rdkit import Chem  # noqa: F401
            _rdkit_available = True
        except ImportError:
            _rdkit_available = False
    return _rdkit_available


def optimize_structure(
    atoms: list[dict],
    method: str = "mmff",
    max_iterations: int = 500,
) -> dict | None:
    """Optimize atom positions using RDKit MMFF94 or UFF force field.

    Args:
        atoms: List of atom dicts with "element" and "cartesian" [x, y, z].
        method: "mmff" (preferred) or "uff" (universal).
        max_iterations: Max optimization steps.

    Returns:
        {"atoms": [...updated positions...], "energy": float} or None if unavailable.
    
    Raises:
        ImportError: If RDKit is not installed.
    """
    if not _check_rdkit():
        raise ImportError(
            "RDKit is not installed. Install it with:\n"
            "  pip install rdkit-pypi\n"
            "Or for conda:\n"
            "  conda install -c conda-forge rdkit"
        )

    from rdkit import Chem
    from rdkit.Chem import AllChem

    # Build RDKit molecule from atoms
    mol = Chem.RWMol()
    for atom in atoms:
        elem = atom["element"]
        rd_atom = Chem.Atom(elem)
        mol.AddAtom(rd_atom)

    # Add 3D conformer
    conf = Chem.Conformer(len(atoms))
    for i, atom in enumerate(atoms):
        x, y, z = atom["cartesian"]
        conf.SetAtomPosition(i, (x, y, z))
    mol.AddConformer(conf)

    # Convert to editable mol for optimization
    mol = mol.GetMol()

    # Choose force field
    if method == "mmff":
        try:
            ff = AllChem.MMFFGetMoleculeForceField(
                mol,
                AllChem.MMFFGetMoleculeProperties(mol),
            )
        except Exception:
            # MMFF may fail for certain elements → fall back to UFF
            logger.warning("MMFF not applicable, falling back to UFF")
            ff = AllChem.UFFGetMoleculeForceField(mol)
    elif method == "uff":
        ff = AllChem.UFFGetMoleculeForceField(mol)
    else:
        raise ValueError(f"Unknown optimization method: {method}. Use 'mmff' or 'uff'.")

    if ff is None:
        raise RuntimeError(f"Could not create {method.upper()} force field for this molecule")

    # Optimize
    ff.Initialize()
    result = ff.Minimize(maxIts=max_iterations)

    # Extract optimized positions
    conf = mol.GetConformer()
    updated_atoms = []
    for i, atom in enumerate(atoms):
        pos = conf.GetAtomPosition(i)
        updated_atoms.append({
            **atom,
            "cartesian": [round(pos.x, 6), round(pos.y, 6), round(pos.z, 6)],
        })

    try:
        energy = ff.CalcEnergy()
    except Exception:
        energy = 0.0

    return {
        "atoms": updated_atoms,
        "energy": round(float(energy), 4),
        "converged": result == 0,
        "method": method,
        "iterations": max_iterations,
    }
