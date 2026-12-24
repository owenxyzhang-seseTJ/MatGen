"""Compile typed fragments from neutral SMILES and node geometry priors."""

import json
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, rdMolDescriptors

from .engine import Block, unit


def export(name, z, x, ports, bonds, root):
    path = Path(root) / (name + ".xyz")
    with path.open("w") as f:
        print(len(z), file=f)
        print(*ports, file=f)
        for s, r in zip(z, x):
            print(s, *r, file=f)
        for i, j in bonds:
            print(i, j, "S", file=f)
    Block.read(path)
    return str(path)


def compile_one(name, entry, root, count=1):
    import re

    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]{0,48}", name):
        raise ValueError("invalid ligand name")
    if isinstance(entry, str):
        entry = dict(smiles=entry)
    mode = entry.get("mode", "bridge")
    smiles = entry["smiles"]
    m = Chem.MolFromSmiles(smiles)
    if m is None or len(Chem.GetMolFrags(m)) != 1 or Chem.GetFormalCharge(m) != 0:
        raise ValueError("single neutral precursor required")
    m = Chem.AddHs(m)
    if mode not in {"bridge", "pyridyl", "amine"}:
        raise ValueError("unknown donor mode")
    query = Chem.MolFromSmarts(
        {
            "bridge": "[C,c:1]-[C:2](=[O:3])-[OH:4]",
            "pyridyl": "[nH0;+0]",
            "amine": "[NX3;H0;+0]",
        }[mode]
    )
    hits = list(m.GetSubstructMatches(query))
    if "donor_indices" in entry:
        hits = [h for h in hits if h[0] in entry["donor_indices"]]
        if set(entry["donor_indices"]) != {h[0] for h in hits}:
            raise ValueError("unmatched donor index")
    if len(hits) < 2:
        raise ValueError("need at least two specified groups")
    drop = set()
    if mode == "bridge":
        for a, c, o, h in hits:
            drop.update([c, o, h])
            drop.update(
                i.GetIdx()
                for i in m.GetAtomWithIdx(h).GetNeighbors()
                if i.GetAtomicNum() == 1
            )
    keep = [i for i in range(m.GetNumAtoms()) if i not in drop]
    idx = {i: k for k, i in enumerate(keep)}
    params = AllChem.ETKDGv3()
    params.randomSeed = 3701
    params.numThreads = 1
    params.pruneRmsThresh = 0.25
    conf = AllChem.EmbedMultipleConfs(m, numConfs=max(5, 3 * count), params=params)
    if not len(conf):
        raise ValueError("conformer failure")
    mm = AllChem.MMFFHasAllMoleculeParams(m)
    e = (AllChem.MMFFOptimizeMoleculeConfs if mm else AllChem.UFFOptimizeMoleculeConfs)(
        m, numThreads=1, maxIters=800
    )
    sym = [a.GetSymbol() for a in m.GetAtoms()]

    rows = []
    for k in sorted(conf, key=lambda i: e[i][1]):
        if e[k][0] != 0:
            continue
        coords = m.GetConformer(k).GetPositions()
        z = [sym[i] for i in keep]
        x = list(coords[keep])
        bonds = [
            (idx[b.GetBeginAtomIdx()], idx[b.GetEndAtomIdx()])
            for b in m.GetBonds()
            if b.GetBeginAtomIdx() in idx and b.GetEndAtomIdx() in idx
        ]
        ports = []
        for hit in hits:
            a = hit[0]
            if mode == "bridge":
                axis = unit(coords[hit[1]] - coords[a])
                dist = 0.74
            else:
                axis = unit(
                    coords[a]
                    - np.mean(
                        [
                            coords[p.GetIdx()]
                            for p in m.GetAtomWithIdx(a).GetNeighbors()
                        ],
                        axis=0,
                    )
                )
                dist = 1.05
            ports.append(len(z))
            bonds.append([idx[a], len(z)])
            z.append("X")
            x.append(coords[a] + axis * dist)
        label = name + "_" + str(len(rows))
        path = export(label, z, x, ports, bonds, root)
        rows.append(
            dict(
                id=label,
                species=name,
                smiles=smiles,
                mode=mode,
                types=[("bridge" if mode == "bridge" else "axial")] * len(hits),
                file=path,
                charge=-len(hits) if mode == "bridge" else 0,
                side="ligand",
                rotors=rdMolDescriptors.CalcNumRotatableBonds(m),
                conf_energy=e[k][1],
                forcefield="MMFF94" if mm else "UFF",
                anchor_indices=[h[0] for h in hits],
            )
        )
        if len(rows) >= count:
            break
    if not rows:
        raise ValueError("force field failed")
    return rows


def monomer(mode, element, root):
    z = [element]
    x = [np.zeros(3)]
    b = []
    ports = []
    types = []

    def add(el, pos, *anchors):
        i = len(z)
        z.append(el)
        x.append(pos)
        b.extend((i, a) for a in anchors)
        return i

    def port(pos, i, t):
        ports.append(add("X", pos, i))
        types.append(t)

    ex, ey, ez = np.eye(3)
    for s in [-1, 1]:
        if mode == "chelate":
            axis = s * ex
            o1 = add("O", 1.85 * axis + 1.08 * ey, 0)
            o2 = add("O", 1.85 * axis - 1.08 * ey, 0)
            carbon = add("C", 2.49 * axis, o1, o2)
        else:
            e = unit(np.array([s, s, 1.0]))
            perp = unit(np.cross(e, [0.0, 0.0, 1.0]))
            a = np.deg2rad(55.0)
            d = e * np.cos(a) + perp * np.sin(a)
            axis = e * np.cos(a - np.pi / 3) + perp * np.sin(a - np.pi / 3)
            o1 = add("O", 1.97 * e, 0)
            carbon = add("C", x[o1] + 1.26 * d, o1)
            add("O", x[carbon] + 1.24 * (d - axis), carbon)
        port(x[carbon] + 0.75 * axis, carbon, "bridge")
    for s in [-1, 1]:
        axis = s * ez if mode == "chelate" else unit(np.array([s, -s, -1.0]))
        port(1.08 * axis, 0, "axial")
    key = element + "_" + mode
    return dict(
        id=key,
        species=element,
        file=export(key, z, x, ports, b, root),
        charge=2,
        side="cluster",
        mode=mode,
        types=types,
    )


def wheel(element, axial, root):
    # analytic D4 donor geometry, independent of any coordinate file
    z = [element, element]
    x = [[0, 0, -1.47], [0, 0, 1.47]]
    b = []
    p = []
    for i in range(4):
        u = np.array([np.cos(i * np.pi / 2), np.sin(i * np.pi / 2), 0])
        a = len(z)
        z += ["O", "O", "C", "X"]
        x.extend(
            [2.00 * u + [0, 0, -1.10], 2.00 * u + [0, 0, 1.10], 2.63 * u, 3.38 * u]
        )
        b.extend([(a, 0), (a + 1, 1), (a, a + 2), (a + 1, a + 2), (a + 2, a + 3)])
        p.append(a + 3)
    for i, s in enumerate([-1, 1] if axial else []):
        p.append(len(z))
        b.append((i, len(z)))
        z.append("X")
        x.append([0, 0, s * 2.53])

    if element == "Cu":
        block = Block.read(DATA / "N409.xyz")
        z, x, p, b = block.symbols, list(block.xyz), block.ports, block.bonds
        if axial:
            for i, j in [(1, 4), (4, 1)]:
                p.append(len(z))
                b.append((i, len(z)))
                z.append("X")
                x.append(x[i] + 1.1 * unit(x[i] - x[j]))
    key = element + "2" + ("N2" if axial else "")
    return dict(
        id=key,
        charge=4,
        side="cluster",
        species=element + "2",
        mode="paddlewheel",
        types=["bridge"] * 4 + ["axial"] * (2 if axial else 0),
        file=export(key, z, x, p, b, root),
    )


DATA = Path(__file__).parent / "data"


def catalog():
    return json.loads((DATA / "ligands.json").read_text())


def nodes(element, root):
    if element not in ("Zn", "Cu", "Co"):
        raise ValueError("metal must be Zn, Cu or Co")
    rows = [wheel(element, a, root) for a in (False, True)]
    if element in ("Zn", "Co"):
        rows += [monomer(k, element, root) for k in ("mono", "chelate")]
    if element == "Zn":
        for key, side, file, q, port, n in [
            ("Zn4O", "cluster", "N16", 6, "bridge", 6),
            ("Zn_tet", "cluster", "idealZn", 2, "N", 4),
            ("MeIm", "ligand", "idealMeIm", -1, "N", 2),
        ]:
            rows.append(
                dict(
                    id=key,
                    species=key,
                    file=str(DATA / (file + ".xyz")),
                    charge=q,
                    side=side,
                    types=[port] * n,
                    mode=key,
                )
            )
    return rows
