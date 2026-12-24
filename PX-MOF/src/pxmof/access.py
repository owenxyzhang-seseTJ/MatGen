"""Conservative path certificate in a periodic union of hard atomic spheres."""

from itertools import product

import numpy as np
from ase.data import vdw_radii
from scipy.ndimage import label
from scipy.spatial import cKDTree


def winding(free):
    comp, n = label(free)
    adj = [set() for _ in range(n + 1)]
    for k in range(3):
        s = np.eye(3, dtype=int)[k]
        for i, j in zip(np.take(comp, -1, k).ravel(), np.take(comp, 0, k).ravel()):
            if i and j:
                adj[i].add((j, *s))
                adj[j].add((i, *(-s)))
    ranks = np.zeros(n + 1, int)
    done = set()
    for i in range(1, n + 1):
        if i in done:
            continue
        st = [i]
        vis = {i: np.zeros(3, int)}
        cycles = []
        while st:
            u = st.pop()
            for v, *s in adj[u]:
                p = vis[u] + s
                if v in vis:
                    cycles.append(p - vis[v])
                else:
                    vis[v] = p
                    st.append(v)
        done.update(vis)
        ranks[list(vis)] = int(np.linalg.matrix_rank(cycles)) if cycles else 0
    return ranks[comp]


class Grid:
    def __init__(self, a, probe=0.8, step=0.29):
        L = a.cell.array
        inv = np.linalg.inv(L)
        self.inv = inv
        self.L = L
        self.probe = probe
        sizes = np.ceil(a.cell.lengths() / step).astype(int)
        self.n = sizes
        xyz = (np.indices(sizes).reshape(3, -1).T / sizes) @ L
        cover = float(
            max(
                np.linalg.norm((np.array(d) / sizes) @ L) / 2
                for d in product([-1, 1], repeat=3)
            )
        )
        # clearance is 1-Lipschitz. Adjacent voxels overlap at the faces.
        self.cover = cover
        ok = np.ones(len(xyz), bool)
        f = a.get_scaled_positions()
        for z in np.unique(a.numbers):
            radius = probe + np.nan_to_num(vdw_radii[z], nan=1.65) + cover
            bounds = np.ceil(radius * np.linalg.norm(inv, axis=0)).astype(int)
            shifts = np.array(list(product(*(range(-k, k + 1) for k in bounds))))
            images = (f[a.numbers == z, None, :] + shifts).reshape(-1, 3) @ L
            tree = cKDTree(images)
            ok[ok] = tree.query(xyz[ok], distance_upper_bound=radius)[0] >= radius
        self.ranks = winding(ok.reshape(sizes))

    def rank(self, x):
        ix = np.rint(x @ self.inv * self.n).astype(int) % self.n
        return int(self.ranks[tuple(ix)])
