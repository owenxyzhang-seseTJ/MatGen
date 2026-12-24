from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from ase import Atoms
from scipy.optimize import linear_sum_assignment, minimize
from scipy.spatial.transform import Rotation


@dataclass
class Net:
    cell: np.ndarray
    centers: np.ndarray  # Cartesian
    edges: np.ndarray  # [slot a, slot b, image of b (3 integers)]

    def __post_init__(self):
        self.cell = np.asarray(self.cell, float)
        self.centers = np.asarray(self.centers, float)
        e = np.asarray(self.edges)
        if e.ndim != 2 or e.shape[1] != 5 or not np.array_equal(e, e.astype(int)):
            raise ValueError("expected integer (m,5) incidence")
        self.edges = e.astype(int)
        if (
            e[:, :2].min() < 0
            or e[:, :2].max() >= len(self.centers)
            or np.linalg.det(self.cell) <= 0
        ):
            raise ValueError("invalid indices or cell")

    def arms(self):
        out = [[] for _ in self.centers]
        for k, (a, b, *s) in enumerate(self.edges):
            d = self.centers[b] - self.centers[a] + s @ self.cell
            out[a].append((k, 0, d))
            out[b].append((k, 1, -d))
        return out


@dataclass
class Block:
    symbols: list
    xyz: np.ndarray
    ports: list
    bonds: list

    def __post_init__(self):
        self.xyz = np.asarray(self.xyz, float)
        if len(self.symbols) != len(self.xyz) or set(self.ports) != {
            i for i, z in enumerate(self.symbols) if z == "X"
        }:
            raise ValueError("mark all virtual ports as X")
        self.anchors = []
        for p in self.ports:
            h = [i + j - p for i, j in self.bonds if p in (i, j)]
            if len(h) != 1 or h[0] in self.ports:
                raise ValueError("each port needs one real anchor")
            self.anchors.append(h[0])

    @classmethod
    def read(cls, path):
        from pathlib import Path

        s = Path(path).read_text().splitlines()
        n = int(s[0])
        lines = [l.split() for l in s[2 : n + 2]]
        return cls(
            [a[0] for a in lines],
            [a[1:4] for a in lines],
            list(map(int, s[1].split())),
            [list(map(int, l.split()[:2])) for l in s[n + 2 :] if l.strip()],
        )


def unit(x):
    d = np.linalg.norm(x, axis=-1, keepdims=True)
    if np.min(d) < 1e-9:
        raise ValueError("degenerate arm")
    return x / d


def frames(a, b):
    z = unit(np.cross(a, b))
    return np.stack([a, np.cross(z, a), z], axis=-2)


def complete(v):
    return frames(v, np.eye(3)[np.argmin(abs(v))])


def align(p, d):
    u, v = unit(p), unit(d)
    if len(p) != len(d):
        raise ValueError("coordination mismatch")
    if len(p) == 2:
        return complete(u[0]).T @ complete(v[0]), np.arange(2)
    j = np.argmin(abs(u @ u[0]))
    if abs(u[j] @ u[0]) > 0.999999:
        raise ValueError("collinear multiport")
    a, b = np.where(abs(v @ v.T) < 0.999999)
    R = frames(u[0], u[j]).T @ frames(v[a], v[b])
    if len(R) == 0:
        raise ValueError("collinear target arms")
    cost = (u @ R) @ v.T
    best = np.argmax(cost.max(axis=1).sum(axis=1))
    row, col = linear_sum_assignment(-cost[best].T)
    U, _, V = np.linalg.svd(u[col].T @ v)
    U[:, -1] *= np.linalg.det(U @ V)
    return U @ V, col


def skew(w):
    x, y, z = w.T
    h = np.zeros_like(x)
    return np.stack([h, -z, y, z, h, -x, -y, x, h], 1).reshape(-1, 3, 3)


@lru_cache(maxsize=128)
def projector(n, edgebytes, dim=3):
    e = np.frombuffer(edgebytes, dtype=np.int64).reshape(-1, 5)
    A = np.zeros((len(e), n + 3))
    k = np.arange(len(e))
    A[k, e[:, 0]] += 1
    A[k, e[:, 1]] -= 1
    A[:, n:] = -e[:, 2:]
    A = A[:, 1:]  # fix origin
    if dim not in (2, 3) or (dim == 2 and np.any(e[:, 4])):
        raise ValueError("use in-plane voltages for layers")
    if np.linalg.matrix_rank(A) < n + dim - 1:
        raise ValueError("need connected net of requested rank")
    return A, np.linalg.pinv(A)


class Plan:
    """Discrete compilation. All subsequent coordinates use fixed port assignments."""

    def __init__(self, net, blocks, perms=None, dim=3, vacuum=25.0):
        self.dim, self.vacuum = dim, vacuum
        self.n = n = len(net.centers)
        if n != len(blocks):
            raise ValueError("slot count")
        self.A, self.P = projector(n, net.edges.astype(np.int64).tobytes(), dim)
        self.net = net
        self.owner = []
        self.symbols = []
        self.offsets = []
        self.keep = []
        self.bonds = []
        self.perms = []
        self.ends = np.zeros((len(net.edges), 2), int)
        self.anchor = np.zeros_like(self.ends)
        pieces = []
        cache = {}
        for i, (block, arms) in enumerate(zip(blocks, net.arms())):
            off = len(self.owner)
            self.offsets.append(off)
            x = block.xyz - block.xyz[block.ports].mean(0)
            d = np.array([e[2] for e in arms])
            key = (id(block), d.round(8).tobytes())
            if perms and i in perms:
                order = np.asarray(perms[i])
                if sorted(order) != list(range(len(arms))) or len(order) != len(
                    block.ports
                ):
                    raise ValueError("bad permutation")
                R = (
                    Rotation.align_vectors(unit(d), unit(x[block.ports][order]))[0]
                    .as_matrix()
                    .T
                )
            else:
                if key not in cache:
                    cache[key] = align(x[block.ports], d)
                R, order = cache[key]
            self.perms.append(order.tolist())
            for (k, t, _), j in zip(arms, order):
                self.ends[k, t] = off + block.ports[j]
                self.anchor[k, t] = off + block.anchors[j]
            self.owner.extend([i] * len(x))
            pieces.append(x @ R)
            self.keep.extend([off + j for j in range(len(x)) if j not in block.ports])
            self.symbols.extend(z for z in block.symbols if z != "X")
            self.bonds.extend(
                (off + a, off + b, 0, 0, 0)
                for a, b in block.bonds
                if a not in block.ports and b not in block.ports
            )
        self.xyz = np.concatenate(pieces)
        self.owner = np.array(self.owner)
        self.keep = np.array(self.keep)
        self.bonds.extend(
            tuple([a, b, *s]) for (a, b), s in zip(self.anchor, net.edges[:, 2:])
        )
        self.bonds = np.array(self.bonds, int)
        inv = np.empty(len(self.xyz), int)
        inv[self.keep] = np.arange(len(self.keep))
        self.bonds[:, :2] = inv[self.bonds[:, :2]]
        self.i, self.j = self.ends.T
        self.oi, self.oj = self.owner[self.ends].T

    def loss_grad(self, w, x=None, k=0.002):
        # Variable projection. The residual is orthogonal to A.
        w = w.reshape(-1, 3)
        x = self.xyz if x is None else x
        r = Rotation.from_rotvec(w).as_matrix()
        a = np.einsum("bij,bj->bi", r[self.oi], x[self.i])
        b = np.einsum("bij,bj->bi", r[self.oj], x[self.j])
        d = b - a
        res = self.A @ (self.P @ d) - d
        torque = np.zeros_like(w)
        np.add.at(torque, self.oi, np.cross(a, res))
        np.add.at(torque, self.oj, -np.cross(b, res))
        th = np.linalg.norm(w, axis=1)[:, None]
        safe = np.maximum(th, 1.0e-5)
        c = 0.5 * np.sinc(th / (2 * np.pi)) ** 2
        f = np.where(th < 1.0e-4, 1 / 6 - th**2 / 120, (safe - np.sin(safe)) / safe**3)
        v = np.cross(w, torque)
        g = torque - c * v + f * np.cross(w, v) + k * w
        return 0.5 * ((res * res).sum() + k * (w * w).sum()), g.ravel()

    def coords(self, w, x=None):
        x = self.xyz if x is None else x
        R = Rotation.from_rotvec(w.reshape(-1, 3)).as_matrix()
        y = np.einsum("bij,bj->bi", R[self.owner], x)
        d = y[self.j] - y[self.i]
        z = self.P @ d
        y += np.vstack([np.zeros(3), z[:-3]])[self.owner]
        cell = z[-3:].copy()
        if self.dim == 2:
            cell[2] = unit(np.cross(cell[0], cell[1])) * self.vacuum
        return y[self.keep], cell, self.A @ z - d

    def atoms(self, pos, cell):
        if (
            not np.isfinite(pos).all()
            or not np.isfinite(cell).all()
            or np.linalg.det(cell) < 1.0e-5
        ):
            raise ValueError("collapsed or inverted geometry")
        return Atoms(self.symbols, positions=pos, cell=cell, pbc=True)

    def solve(self, x=None, maxiter=80, tol=1e-7, k=0.002):
        w = np.zeros(self.n * 3)
        initial, g = self.loss_grad(w, x, k)
        info = dict(iterations=0, success=True, initial=initial)
        if maxiter and abs(g).max() > tol:
            sol = minimize(
                self.loss_grad,
                w,
                args=(x, k),
                jac=True,
                method="L-BFGS-B",
                options=dict(maxiter=maxiter, gtol=tol, ftol=1.0e-13),
            )
            w = sol.x
            info.update(
                iterations=sol.nit, success=bool(sol.success), message=sol.message
            )
        pos, L, r = self.coords(w, x)
        info.update(max_gap=float(np.linalg.norm(r, axis=1).max()), w=w)
        return self.atoms(pos, L), info
