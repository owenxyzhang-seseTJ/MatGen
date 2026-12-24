"""Check the installed package and all example CIFs independently of the solver."""

import json
from pathlib import Path

import gemmi
import numpy as np
import pytest
from ase.io import read

from pxmof import generate
from pxmof.pack import screen

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def ranks(n, bonds):
    # Compute spans of cycle translations on the *atomic* quotient graph.
    adj = [[] for _ in range(n)]
    for i, j, *shift in bonds:
        adj[i].append((j, np.array(shift)))
        adj[j].append((i, -np.array(shift)))
    unseen = set(range(n))
    ranks = []
    while unseen:
        root = unseen.pop()
        shifts = {root: np.zeros(3, dtype=int)}
        stack = [root]
        cycles = []
        while stack:
            i = stack.pop()
            for j, v in adj[i]:
                s = shifts[i] + v
                if j in shifts:
                    cycles.append(s - shifts[j])
                else:
                    stack.append(j)
                    unseen.remove(j)
                    shifts[j] = s
        ranks.append(np.linalg.matrix_rank(cycles))
    return ranks


@pytest.mark.parametrize(
    "example", sorted(EXAMPLES.glob("*.json")), ids=lambda p: p.stem
)
def test_installed_examples(example, tmp_path):
    out = tmp_path / "run"
    rows = generate(json.loads(example.read_text()), out)
    assert rows
    if example.stem == "zinc":
        assert {r["node"] for r in rows} == {"Zn2", "Zn4O"}
        assert {r["packing"] for r in rows} >= {"bulk", "pair", "slip"}
    if example.stem == "mixed":
        assert {r["dimension"] for r in rows} == {2, 3}
    for r in rows:
        path = out / r["id"]
        a = read(path.with_suffix(".extxyz"))
        cif = gemmi.cif.read_file(str(path.with_suffix(".cif"))).sole_block()
        assert len(cif.find_values("_atom_site_fract_x")) == len(a) == r["atoms"]
        assert read(path.with_suffix(".cif")).get_chemical_formula() == r["formula"]
        data = json.loads(path.with_suffix(".json").read_text())
        assert np.isclose(a.get_volume(), r["volume_A3"])
        assert screen(a, np.array(data["bonds"]))["ok"]
        components = 2 if r["packing"] in ("pair", "flip", "double") else 1
        assert ranks(len(a), data["bonds"]) == [r["dimension"]] * components
        assert (
            sum(
                data["counts_per_net"][s["id"]] * s["charge"] for s in data["fragments"]
            )
            == 0
        )
        if r["packing"] == "pair":
            assert abs(data["initial_net_witness"]["link"]) >= 1


@pytest.mark.parametrize(
    "change",
    [
        {"ligands": {"foo": None}},
        {"ligands": {"x": "CC(=O)O"}},
        {"dims": [1]},
        {"counts": {"node": [3, 1]}},
        {"metal": "Au"},
        {"nodes": ["Cu2"]},
        {"ligands": {"../x": "O=C(O)c1ccc(C(=O)O)cc1"}},
        {"dims": [2], "packing": ["bulk"]},
        {"samples": 0},
        {"unrecognized": True},
    ],
)
def test_invalid(change, tmp_path):
    with pytest.raises(ValueError):
        generate({"metal": "Zn", "ligands": {"BDC": None}} | change, tmp_path / "fail")
    assert not (tmp_path / "fail").exists()


def test_empty_and_no_overwrite(tmp_path):
    c = {"metal": "Zn", "ligands": {"BIPY": None}}
    out = tmp_path / "run"
    assert generate(c, out) == []
    assert json.loads((out / "audit.json").read_text()) == []
    with pytest.raises(FileExistsError):
        generate(c, out)


def test_repeatability(tmp_path):
    spec = {
        "metal": "Zn",
        "ligands": {"BDC": None},
        "max_nodes": 1,
        "samples": 12,
        "dims": [3],
    }
    a, b = [generate(spec, tmp_path / d) for d in ("a", "b")]
    assert a and a == b
