"""Generate candidates in a private workspace, then export reproducible bundles."""

import csv
import json
from itertools import product
from pathlib import Path
from importlib.metadata import version
from tempfile import TemporaryDirectory

import numpy as np
from ase.io import write

from .chemistry import catalog, compile_one, nodes
from .pack import linked_rings, pack, screen, stack
from .search import search

KINDS = {2: ("slip", "double", "flip"), 3: ("bulk", "pair")}


def _variants(atoms, plan, dim, kinds):
    bonds = plan.bonds
    for kind in KINDS[dim]:
        if kind not in kinds:
            continue
        if kind == "bulk":
            yield kind, atoms, bonds, {}
        elif kind == "pair":
            for offset in [[0.5, 0.5, 0.5], [0.47, 0.41, 0.51], [0.25, 0.25, 0.25]]:
                a, b = pack(atoms, [[0, 0, 0], offset], bonds)
                if not screen(a, b)["ok"]:
                    continue
                witness = linked_rings(plan.net, np.array(offset))
                if witness["link"] is not None:
                    yield kind, a, b, dict(offset=offset, initial_net_witness=witness)
                    break
        else:
            for u, v, h in [
                (0.34, 0.38, 5.8),
                (0.49, 0.48, 6.45),
                (0.11, 0.16, 6.8),
                (0.0, 0.0, 9.0),
            ]:
                if kind == "slip":
                    a, b = atoms.copy(), bonds
                    a.cell[2] = (
                        a.cell[2] / np.linalg.norm(a.cell[2]) * h
                        + u * a.cell[0]
                        + v * a.cell[1]
                    )
                else:
                    a, b = stack(
                        atoms,
                        bonds,
                        [[0, 0], [u, v]],
                        h,
                        [0, 180 if kind == "flip" else 0],
                    )
                if screen(a, b)["ok"]:
                    yield kind, a, b, dict(shift=[u, v], layer_spacing_A=h)
                    break


def _dump(path, value):
    path.write_text(
        json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )


def _groups(config, root):
    metal = config["metal"]
    db = nodes(metal, root)
    choices = [s for s in db if s["side"] == "cluster"]
    if "nodes" in config:
        names = config["nodes"]
        if (
            not isinstance(names, list)
            or not names
            or set(names) - {s["id"] for s in choices}
        ):
            raise ValueError("invalid nodes for " + metal)
        choices = [s for s in choices if s["id"] in names]
    groups = []
    entries = config["ligands"]
    known = catalog()
    if not isinstance(entries, dict) or not entries:
        raise ValueError("ligands must be a nonempty object")
    for name, entry in entries.items():
        if name in {s["id"] for s in choices}:
            raise ValueError("reserved node name")
        if entry is None:
            if name == "MeIm" and metal == "Zn":
                groups.append([next(s for s in db if s["id"] == "MeIm")])
                continue
            if name not in known:
                raise ValueError("unknown ligand " + name)
            entry = known[name]
        if not isinstance(entry, (str, dict)) or (
            isinstance(entry, dict)
            and (
                "smiles" not in entry
                or set(entry) - {"smiles", "mode", "donor_indices"}
            )
        ):
            raise ValueError(
                "use a SMILES string or object with smiles, mode and optional donor_indices"
            )
        groups.append(compile_one(name, entry, root, config.get("conformers", 1)))
    for node, *ligands in product(choices, *groups):
        if set(node["types"]) != set(t for s in ligands for t in s["types"]):
            continue
        bounds = config.get("counts", {})
        counts = [bounds.get("node", [1, config.get("max_nodes", 2)])] + [
            bounds.get(n, [1, 6]) for n in entries
        ]
        yield [
            dict(row, min=lo, max=hi) for row, (lo, hi) in zip([node] + ligands, counts)
        ]


def _validate(c):
    defaults = {
        "samples": 60,
        "seed": 42,
        "budget": 12,
        "max_nodes": 2,
        "conformers": 1,
        "dims": [2, 3],
        "packing": list(KINDS[2] + KINDS[3]),
        "max_gap": 0.30,
        "counts": {},
    }
    if (
        not isinstance(c, dict)
        or not {"metal", "ligands"} <= set(c)
        or set(c) - set(defaults) - {"nodes", "metal", "ligands"}
    ):
        raise ValueError("provide metal and ligands and check for unknown keys")
    c = defaults | c
    for k in ("samples", "budget", "conformers", "max_nodes", "seed"):
        if type(c[k]) is not int or c[k] < int(k != "seed"):
            raise ValueError("invalid " + k)
    if not isinstance(c["ligands"], dict) or not c["ligands"] or "node" in c["ligands"]:
        raise ValueError("invalid ligands or reserved name 'node'")
    if not isinstance(c["counts"], dict) or set(c["counts"]) - set(c["ligands"]) - {
        "node"
    }:
        raise ValueError("unknown count label")
    for k, r in c["counts"].items():
        if (
            not isinstance(r, list)
            or len(r) != 2
            or any(type(x) != int for x in r)
            or not (1 <= r[0] <= r[1])
        ):
            raise ValueError("invalid counts for " + k)
    if type(c["max_gap"]) not in (int, float) or not 0 < c["max_gap"] <= 1:
        raise ValueError("max_gap must be in (0,1]")
    for k, allowed in [("dims", KINDS), ("packing", KINDS[2] + KINDS[3])]:
        if (
            not isinstance(c[k], list)
            or not c[k]
            or any(x not in allowed for x in c[k])
            or len(set(c[k])) != len(c[k])
        ):
            raise ValueError("invalid " + k)
    c["dims"] = [d for d in c["dims"] if set(c["packing"]) & set(KINDS[d])]
    if not c["dims"]:
        raise ValueError("incompatible dims and packing")
    return c


def _enumerate(c, root, audit):
    for species in _groups(c, root):
        spec = dict(
            species=species,
            dims=c["dims"],
            samples=c["samples"],
            seed=c["seed"],
            budget3d=c["budget"],
            gap=c["max_gap"],
        )
        for vals, dim, stats, results in search(spec):
            counts = {s["id"]: v for s, v in zip(species, vals)}
            log = dict(counts=counts, dimension=dim, search=stats, exported=0)
            audit.append(log)
            for a, p, m in results:
                for kind, x, b, extra in _variants(a, p, dim, c["packing"]):
                    check = screen(x, b)
                    if not check["ok"]:
                        continue
                    log["exported"] += 1
                    row = dict(
                        node=species[0]["id"],
                        dimension=dim,
                        packing=kind,
                        formula=x.get_chemical_formula(),
                        atoms=len(x),
                        volume_A3=x.get_volume(),
                        max_gap_A=m["gap"],
                        angular_loss=m["score"],
                    )
                    graph = dict(
                        **row,
                        **extra,
                        counts_per_net=counts,
                        coordination_sequence=m["sequence"],
                        screen=check,
                        slots=m["slots"],
                        port_types=m["types"],
                        edges=p.net.edges.tolist(),
                        permutations=p.perms,
                        bonds=b.tolist(),
                        copy_ids=x.get_tags().tolist(),
                        fragments=[
                            {k: v for k, v in s.items() if k != "file"} for s in species
                        ],
                    )
                    yield row, graph, x


def generate(config, out):
    """Create a new directory containing one bundle per candidate. Return table rows."""
    c = _validate(config)
    if Path(out).exists():
        raise FileExistsError(f"output already exists: {out}")
    audit = []
    with TemporaryDirectory() as tmp:
        candidates = list(_enumerate(c, Path(tmp), audit))
    candidates.sort(
        key=lambda item: (round(item[0]["max_gap_A"], 8), item[0]["angular_loss"])
    )
    path = Path(out)
    path.mkdir(exist_ok=False, parents=True)
    _dump(path / "input.json", c)
    _dump(
        path / "versions.json",
        {k: version(k) for k in ["numpy", "scipy", "ase", "rdkit"]},
    )
    _dump(path / "audit.json", audit)
    rows = []
    for i, (row, graph, a) in enumerate(candidates, 1):
        name = f"candidate_{i:04}"
        rows.append(dict(id=name, **row))
        write(path / (name + ".cif"), a)
        write(path / (name + ".extxyz"), a)
        _dump(path / (name + ".json"), graph)
    with (path / "summary.csv").open("w", newline="", encoding="utf8") as f:
        table = csv.DictWriter(
            f,
            fieldnames="id node dimension packing formula atoms volume_A3 max_gap_A angular_loss".split(),
        )
        table.writeheader()
        table.writerows(rows)
    return rows
