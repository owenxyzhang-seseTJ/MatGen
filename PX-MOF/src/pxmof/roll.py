"""Coordinate search over the unconstrained SO(2) roll of each two-port group."""

import numpy as np
from ase.data import vdw_radii

from .engine import unit


def roll(plan, a, sweeps=3, samples=24, seed=42):
    L = a.cell.array
    inv = np.linalg.inv(L)
    rng = np.random.default_rng(seed)
    if np.min(1 / np.linalg.norm(inv, axis=0)) < 7:
        raise ValueError("small cell: use a supercell")
    xyz = a.positions.copy()
    owner = plan.owner[plan.keep]
    radii = np.nan_to_num(vdw_radii[a.numbers], nan=1.7)
    groups = []
    allowed = {i: [] for i in range(plan.n)}
    for u, v, *s in plan.bonds:
        if owner[u] != owner[v]:
            allowed[owner[u]].append((u, v, np.array(s) @ L))
            allowed[owner[v]].append((v, u, -np.array(s) @ L))
    # recover actual axis in world frame, using rigid transform from template
    for slot, p in enumerate(plan.perms):
        if len(p) != 2:
            continue
        ids = np.where(owner == slot)[0]
        ref = plan.xyz[plan.keep[ids]]
        h = xyz[ids]
        U, _, V = np.linalg.svd((ref - ref.mean(0)).T @ (h - h.mean(0)))
        U[:, -1] *= np.linalg.det(U @ V)
        Q = U @ V
        ports = plan.ends[plan.owner[plan.ends] == slot]
        anchor = (plan.xyz[ports] - ref.mean(0)) @ Q + h.mean(0)
        axis = unit(anchor[1] - anchor[0])
        v = h - anchor[0]
        along = (v @ axis)[:, None] * axis
        r = v - along
        if np.linalg.norm(r, axis=1).max() < 0.01:
            continue
        t = np.arange(samples)[:, None, None] * (2 * np.pi / samples)
        pts = anchor[0] + along + np.cos(t) * r + np.sin(t) * np.cross(axis, r)
        groups.append((slot, ids, pts))
    for sweep in range(sweeps):
        changes = 0
        for ix in rng.permutation(len(groups)):
            slot, ids, pts = groups[ix]
            # Closest periodic images to the roll axis per moving atom.
            cen = pts.mean(axis=0)
            ds = xyz[None, :, :] - cen[:, None, :]
            shift = -np.rint(ds @ inv) @ L
            delta = ds + shift
            rad = np.linalg.norm(pts[0] - cen, axis=1)
            mask = (np.linalg.norm(delta, axis=2) < rad[:, None] + 4) & (
                owner[None, :] != slot
            )
            score = np.zeros(samples)
            for u, v, s in allowed[slot]:
                j = np.where(ids == u)[0][0]
                mask[j, v] = False
                d = np.linalg.norm(pts[:, j] - xyz[v] - s, axis=1)
                target = np.linalg.norm(
                    plan.xyz[plan.keep[u]]
                    - plan.xyz[plan.ends[plan.owner[plan.ends] == slot]],
                    axis=1,
                ).min()
                vp = plan.ends[plan.owner[plan.ends] == owner[v]]
                target += np.linalg.norm(
                    plan.xyz[plan.keep[v]] - plan.xyz[vp], axis=1
                ).min()
                score += 40 * (d - target) ** 2
            i, j = np.where(mask)
            D = np.linalg.norm(pts[:, i] - (xyz[j] + shift[i, j]), axis=2)
            score += np.sum(
                np.maximum(0.85 * (radii[ids[i]] + radii[j]) - D, 0) ** 2, axis=1
            )
            best = pts[score.argmin()]
            if np.max(np.abs(xyz[ids] - best)) > 1e-5:
                changes += 1
            xyz[ids] = best
        if changes == 0:
            break
    b = a.copy()
    b.positions = xyz
    return b
