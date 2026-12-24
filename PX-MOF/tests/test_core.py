import numpy as np
import pytest
from ase import Atoms

from pxmof.access import winding
from pxmof.chemistry import catalog, compile_one, nodes
from pxmof.pack import screen
from pxmof.search import formulas, search


def test_pbc_overlap():
    # These H atoms approach through the x boundary. Their own C-H bonds are intact.
    a = Atoms(
        "CHHC",
        positions=[[1.5, 0, 0], [0.4, 0, 0], [9.6, 0, 0], [8.5, 0, 0]],
        cell=[10] * 3,
        pbc=True,
    )
    b = np.array([[0, 1, 0, 0, 0], [2, 3, 0, 0, 0]])
    assert screen(a, b)["short_nonbonded"] == 3  # H...H plus two C...H
    assert not screen(a, b)["ok"]


def test_periodic_bond_image():
    a = Atoms("CC", positions=[[0.75, 0, 0], [9.25, 0, 0]], cell=[10] * 3, pbc=True)
    assert screen(a, np.array([[0, 1, -1, 0, 0]]))["ok"]
    assert not screen(a, np.array([[0, 1, 0, 0, 0]]))["ok"]


def test_percolation():
    a = np.ones((5, 5, 5), bool)
    for d in range(3, -1, -1):
        assert winding(a).max() == d
        if d:
            a[(slice(None),) * (d - 1) + (0,)] = False


def test_ratio():
    m = dict(charge=4, types=["bridge"] * 4, side="cluster", species="M", min=1, max=1)
    l = dict(charge=-2, types=["bridge"] * 2, side="ligand", species="A", min=0, max=2)
    spec = dict(species=[m, l, dict(l, species="B")], ratio={"A": 1, "B": 1})
    assert list(formulas(spec)) == [(1, 1, 1)]
    m["charge"] = 3
    assert not list(formulas(spec))


@pytest.fixture
def plan(tmp_path):
    node = next(q for q in nodes("Zn", tmp_path) if q["id"] == "Zn2")
    link = compile_one("L", catalog()["BDC"], tmp_path)[0]
    spec = dict(
        species=[dict(node, min=1, max=1), dict(link, min=2, max=2)],
        dims=[2],
        samples=12,
    )
    return next(search(spec))[-1][0][1]


def test_analytic_gradient(plan):
    w = np.random.default_rng(8).normal(size=3 * plan.n) * 0.12
    _, grad = plan.loss_grad(w)
    for direction in np.eye(len(w)):
        h = 1e-6 * direction
        fd = (plan.loss_grad(w + h)[0] - plan.loss_grad(w - h)[0]) / (2e-6)
        assert np.isclose(fd, grad @ direction, atol=1e-6)


def test_jax(plan):
    jax = pytest.importorskip("jax")
    import jax.numpy as j

    from pxmof.diff import layer

    build = layer(plan, steps=2)

    def volume(t):
        _, cell, _ = build(t * j.asarray(plan.xyz), j.zeros(0), j.zeros((plan.n, 3)))
        return j.linalg.det(cell)

    fd = (volume(1.00001) - volume(0.99999)) / 2e-5
    assert np.isclose(float(jax.grad(volume)(1.0)), float(fd), rtol=1.0e-6)


def test_isolated_hydrogen_contact():
    a = Atoms("HH", positions=[[0.4, 0, 0], [9.6, 0, 0]], cell=[10] * 3, pbc=True)
    assert screen(a, np.empty((0, 5), dtype=int))["short_nonbonded"] == 1
