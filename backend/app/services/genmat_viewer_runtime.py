"""GenMat Viewer runtime adapters.

Structure optimization using RDKit (MMFF94/UFF force fields).
Only non-pore functionality is embedded in MatGen for this phase.
"""
from __future__ import annotations

import logging
from typing import Any

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem
except ModuleNotFoundError:  # pragma: no cover - depends on optional local runtime
    Chem = None
    AllChem = None

logger = logging.getLogger('urania.backend.genmat_runtime')


def require_rdkit():
    if Chem is None or AllChem is None:
        raise RuntimeError(
            'RDKit is not installed in the current Python runtime. '
            'Install RDKit to enable local MMFF/UFF optimization; the GenMat Viewer can still use its browser fallback optimizer.'
        )


def has_meaningful_3d_coordinates(mol: Any) -> bool:
    if mol.GetNumConformers() == 0:
        return False
    conf = mol.GetConformer()
    zs = [float(conf.GetAtomPosition(i).z) for i in range(mol.GetNumAtoms())]
    return (max(zs) - min(zs)) > 0.08


def build_force_field(mol: Any, method: str):
    chosen = method.upper()
    if chosen in ("AUTO", "MMFF"):
        if AllChem.MMFFHasAllMoleculeParams(mol):
            props = AllChem.MMFFGetMoleculeProperties(mol, mmffVariant="MMFF94")
            return AllChem.MMFFGetMoleculeForceField(mol, props), "MMFF94"
        if chosen == "MMFF":
            raise ValueError("MMFF parameters are unavailable for this molecule")

    if chosen in ("AUTO", "UFF"):
        if AllChem.UFFHasAllMoleculeParams(mol):
            return AllChem.UFFGetMoleculeForceField(mol), "UFF"
        if chosen == "UFF":
            raise ValueError("UFF parameters are unavailable for this molecule")

    raise ValueError("This molecule cannot use MMFF/UFF")


def optimize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Optimize a small molecule structure using RDKit (MMFF/UFF)."""
    require_rdkit()
    molblock = payload.get("molblock")
    if not molblock or not isinstance(molblock, str):
        raise ValueError("Missing molblock")

    method = str(payload.get("method", "AUTO")).upper()
    max_iters = int(payload.get("maxIters", 500))
    request_reembed = bool(payload.get("reembed", False))

    mol = Chem.MolFromMolBlock(molblock, removeHs=False, sanitize=True)
    if mol is None:
        raise ValueError("Unable to parse molblock")

    original_count = mol.GetNumAtoms()
    mol = Chem.AddHs(mol)
    mol.UpdatePropertyCache(strict=False)

    need_embed = request_reembed or not has_meaningful_3d_coordinates(mol)
    if need_embed:
        params = AllChem.ETKDGv3()
        params.randomSeed = 0xF00D
        params.useRandomCoords = True
        status = AllChem.EmbedMolecule(mol, params)
        if status != 0:
            raise ValueError("Conformer embedding failed")

    force_field, method_used = build_force_field(mol, method)
    force_field.Initialize()
    force_field.Minimize(maxIts=max_iters)
    energy = float(force_field.CalcEnergy())
    conf = mol.GetConformer()

    coordinates: list[list[float]] = []
    for atom_index in range(original_count):
        position = conf.GetAtomPosition(atom_index)
        coordinates.append([float(position.x), float(position.y), float(position.z)])

    return {
        "ok": True,
        "method": method_used,
        "energy": energy,
        "reembedded": need_embed,
        "coordinates": coordinates,
        "molblock": Chem.MolToMolBlock(mol),
    }
