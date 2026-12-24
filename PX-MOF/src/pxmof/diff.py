"""Differentiable fixed-correspondence layer. No gradients through port assignment."""

import jax

jax.config.update("jax_enable_x64", True)
import jax.numpy as j
import numpy as np
from ase.data import covalent_radii
from ase.neighborlist import neighbor_list
from scipy.optimize import minimize


def layer(plan, rotors=(), steps=8, rate=0.008, k=0.002):
    """Return function (aligned template, torsions, initial Cayley vectors) -> (xyz,cell,residual).
    Each rotor: (pivot atom, axis atom, moving indices), including virtual X as needed.
    Atom indices here are in the packed template, BEFORE X removal.
    """
    A, P = j.asarray(plan.A), j.asarray(plan.P)

    def build(x, phi, w):
        x = j.asarray(x)
        for t, (a, b, ids) in enumerate(rotors):
            ids = j.asarray(ids)
            u = x[b] - x[a]
            u = u / j.linalg.norm(u)
            v = x[ids] - x[a]
            s, c = j.sin(phi[t]), j.cos(phi[t])
            x = x.at[ids].set(
                x[a] + v * c + j.cross(u, v) * s + (v @ u)[:, None] * u * (1 - c)
            )

        def emit(q):
            h = q[plan.owner] * 0.5
            v = j.cross(h, x)
            y = x + 2 * (v + j.cross(h, v)) / (1 + j.sum(h * h, axis=1, keepdims=True))
            d = y[plan.j] - y[plan.i]
            z = P @ d
            t = j.concatenate([j.zeros((1, 3)), z[:-3]])
            cell = z[-3:]
            if plan.dim == 2:
                c = j.cross(cell[0], cell[1])
                cell = cell.at[2].set(c * plan.vacuum / j.linalg.norm(c))
            return (y + t[plan.owner])[plan.keep], cell, A @ z - d

        def objective(q):
            r = emit(q)[2]
            return 0.5 * (j.sum(r * r) + k * j.sum(q * q))

        def step(_, q):
            return q - rate * jax.grad(objective)(q)

        return emit(jax.lax.fori_loop(0, steps, step, w))

    return build


def refine(
    a, movable, distances=(), angles=(), pin=0.12, repel=12.0, skin=1.6, limit=0.45
):
    """Fixed cell. harmonic distance and cosine restraints, short-range overlap penalty.
    distances rows (i,j,sx,sy,sz,target,k), angles (i,j,k,si[3],sk[3],degrees,weight)
    angle center j. Image shifts refer to input coordinates. Only movable atoms change.
    """
    x = j.asarray(a.positions)
    cell = j.asarray(a.cell.array)
    ids = j.asarray(movable, dtype=int)
    if limit * np.sqrt(3) * 2 > skin:
        raise ValueError("neighbor skin insufficient")
    I, J, S = neighbor_list("ijS", a, 2.8 + skin)
    mask = (I < J) & (np.isin(I, movable) | np.isin(J, movable))
    I, J, S = I[mask], J[mask], S[mask]
    cutoff = 0.87 * (covalent_radii[a.numbers[I]] + covalent_radii[a.numbers[J]])
    if cutoff.max(initial=0) > 2.8:
        raise ValueError("increase cutoff for these radii")
    D = np.asarray(distances, float).reshape(-1, 7)
    B = np.asarray(angles, float).reshape(-1, 11)

    def norm(v):
        return j.sqrt(j.sum(v * v, axis=-1) + 1.0e-16)

    def loss(v):
        y = x.at[ids].add(v.reshape(-1, 3))
        g = y[J] + S @ cell - y[I]
        value = pin * j.sum(v * v) + repel * j.sum(j.minimum(0, norm(g) - cutoff) ** 2)
        if len(D):
            p, q = D[:, :2].astype(int).T
            value += j.sum(
                D[:, 6] * (norm(y[q] - y[p] + D[:, 2:5] @ cell) - D[:, 5]) ** 2
            )
        if len(B):
            p, q, r = B[:, :3].astype(int).T
            h = y[p] - y[q] + B[:, 3:6] @ cell
            g = y[r] - y[q] + B[:, 6:9] @ cell
            value += j.sum(
                B[:, 10]
                * (j.sum(h * g, 1) / norm(h) / norm(g) - np.cos(np.radians(B[:, 9])))
                ** 2
            )
        return 0.5 * value

    f = jax.jit(jax.value_and_grad(loss))
    res = minimize(
        f,
        np.zeros(3 * len(ids)),
        jac=True,
        method="L-BFGS-B",
        bounds=[(-limit, limit)] * (3 * len(ids)),
    )
    b = a.copy()
    b.positions[np.array(movable)] += res.x.reshape(-1, 3)
    return b, res
