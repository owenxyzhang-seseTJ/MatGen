"""Sample chemically typed periodic quotient graphs without a named net or reference unit cell."""

import itertools
from collections import Counter
from pathlib import Path

import numpy as np

from .engine import Block, Net, Plan, unit
from .pack import screen
from .roll import roll


def formulas(spec):
    parts = spec["species"]
    if "ratio" in spec:
        ratio = spec["ratio"]
        if (
            not ratio
            or set(ratio) - {s["species"] for s in parts}
            or any(type(r) != int or r < 0 for r in ratio.values())
            or not any(ratio.values())
        ):
            raise ValueError(
                "ratio needs known species and non-negative integer counts with at least one positive"
            )
        k = next(m for m, r in ratio.items() if r > 0)
    for vals in itertools.product(*(range(s["min"], s["max"] + 1) for s in parts)):
        if not any(vals):
            continue
        if sum(n * s["charge"] for n, s in zip(vals, parts)) != spec.get("charge", 0):
            continue
        match = Counter()
        formula = Counter()
        for n, s in zip(vals, parts):
            for t in s["types"]:
                match[t] += n * (1 if s["side"] == "cluster" else -1)
            formula[s["species"]] += n
        if any(match.values()):
            continue
        if "ratio" in spec:
            if not formula[k] or any(
                formula[m] * ratio[k] != formula[k] * r for m, r in ratio.items()
            ):
                continue
        yield vals


def incidence(slots, rng):
    # Pair individual groups, not individual donor atoms. Each type is one allowed reaction.
    pools = [{}, {}]
    for i, b in enumerate(slots):
        pool = pools[int(b["side"] != "cluster")]
        for ty in b["types"]:
            pool.setdefault(ty, []).append(i)
    edges = []
    for ty, left in pools[0].items():
        right = pools[1][ty]
        rng.shuffle(right)
        edges.extend((i, j, ty) for i, j in zip(left, right))
    rng.shuffle(edges)
    return edges


def voltage(slots, dim, rng, bound=1):
    edges = incidence(slots, rng)
    n = len(slots)
    # Spanning-tree gauge. First d chords provide a unimodular basis.
    parent = list(range(n))
    shifts = np.zeros((len(edges), 3), int)
    ch = []

    def root(k):
        while parent[k] != k:
            k = parent[k]
        return k

    for k, (i, j, _) in enumerate(edges):
        a, b = root(i), root(j)
        if a == b:
            ch.append(k)
        else:
            parent[a] = b
    if len(ch) != len(edges) - n + 1 or len(ch) < dim:
        return
    shifts[ch[:dim], :dim] = np.eye(dim, dtype=int)
    shifts[ch[dim:], :dim] = rng.integers(-bound, bound + 1, (len(ch) - dim, dim))
    e = np.array([[i, j, *s] for (i, j, t), s in zip(edges, shifts)], int)
    if len(set(map(tuple, e))) != len(e):
        return
    return e, [q[2] for q in edges]


def initial(slots, bs, e, d):
    # Solve harmonic placement at fixed voltages; isotropize total edge covariance.
    n = len(slots)
    C = np.zeros((len(e), n))
    k = np.arange(len(e))
    C[k, e[:, 0]] = -1
    C[k, e[:, 1]] = 1
    S = e[:, 2 : 2 + d]
    F = np.vstack([np.zeros(d), np.linalg.lstsq(C[:, 1:], -S, rcond=None)[0]])
    U = C @ F + S
    w, v = np.linalg.eigh(U.T @ U)
    if w[0] < 1.0e-9:
        raise ValueError("singular")
    L = np.eye(3)
    L[:d, :d] = (v * (1 / np.sqrt(w))) @ v.T
    vec = unit(U @ L[:d, :d])
    # Angular mismatch independent of local permutations.
    score = 0.0
    for i, b in enumerate(bs):
        u = b.xyz[b.ports]
        u = unit(u - u.mean(0))
        a = vec[(e[:, 0] == i) | (e[:, 1] == i)]
        score += np.mean((np.sort((u @ u.T).ravel()) - np.sort((a @ a.T).ravel())) ** 2)
    return score / n, Net(L, F @ L[:d], e)


def signature(net, nm, depth=8):
    # Periodic coordination sequences distinguish some graphs, never certify identity.
    adj = [[] for _ in net.centers]
    for a, b, *s in net.edges.tolist():
        adj[a].append((b, *s))
        adj[b].append((a, *[-v for v in s]))
    out = []
    for i in range(nm):
        seen = front = {(i, 0, 0, 0)}
        sizes = []
        for _ in range(depth):
            nxt = {
                (v, x + u, y + t, z + w)
                for a, x, y, z in front
                for v, u, t, w in adj[a]
            }
            front = nxt - seen
            seen = seen | front
            sizes.append(len(front))
        out.append(tuple(sizes))
    return tuple(sorted(set(out)))


def assignment(net, slots, bs, types):
    def mismatch(u, v):
        # Stable orthogonal Procrustes cost even for rank-deficient trial permutations.
        M = u.T @ v
        w = np.linalg.svd(M, compute_uv=False)
        return -w[0] - w[1] - np.sign(np.linalg.det(M)) * w[2]

    orders = {}
    for i, arms in enumerate(net.arms()):
        t = slots[i]["types"]
        if len(set(t)) == 1:
            continue
        if len(t) > 8:
            raise ValueError("more than eight mixed ports")
        b = bs[i]
        u = b.xyz[b.ports]
        u = unit(u - u.mean(0))
        v = unit(np.array([a[2] for a in arms]))
        matches = [
            p
            for p in itertools.permutations(range(len(t)))
            if all(t[p[j]] == types[h[0]] for j, h in enumerate(arms))
        ]
        orders[i] = list(min(matches, key=lambda p: mismatch(u[list(p)], v)))
    return orders


def search(spec, base=Path(".")):
    rng = np.random.default_rng(spec.get("seed", 42))
    blocks = {s["id"]: Block.read(base / s["file"]) for s in spec["species"]}
    for s in spec["species"]:
        if s["side"] not in ["cluster", "ligand"] or len(s["types"]) != len(
            blocks[s["id"]].ports
        ):
            raise ValueError(s["id"])
    for vals in formulas(spec):
        slots = sorted(
            [s for i, s in zip(vals, spec["species"]) for _ in range(i)],
            key=lambda s: s["side"],
        )
        bs = [blocks[b["id"]] for b in slots]
        nm = sum(b["side"] == "cluster" for b in slots)
        for d in spec.get("dims", [2, 3]):
            stats = Counter()
            pool = {}
            if d not in (2, 3):
                raise ValueError("dimension")
            m = sum(len(s["types"]) for s in slots if s["side"] == "cluster")
            budget = spec.get("samples", 250)
            if m - len(slots) + 1 < d:
                stats["rank_impossible"] = 1
                budget = 0
            for _ in range(budget):
                stats["tried"] += 1
                pair = voltage(slots, d, rng, spec.get("bound", 1))
                if pair is None:
                    continue
                try:
                    score, net = initial(slots, bs, pair[0], d)
                except ValueError:
                    continue
                stats["embedded"] += 1
                key = tuple(
                    sorted((int(a), int(b), *map(int, s)) for a, b, *s in net.edges)
                )
                if key not in pool or pool[key][0] > score:
                    pool[key] = (score, net, pair[1])
            results = []
            seen = set()
            for score, net, ty in sorted(pool.values(), key=lambda p: p[0])[
                : spec.get("budget3d", 20)
            ]:
                sig = signature(net, nm)
                if sig in seen:
                    continue
                stats["solved"] += 1
                try:
                    p = Plan(net, bs, assignment(net, slots, bs, ty), dim=d)
                    a, info = p.solve(maxiter=350)
                    if info["max_gap"] > spec.get("gap", 0.30) or not info["success"]:
                        stats["gap_or_optimizer"] += 1
                        continue
                    if (
                        np.min(1 / np.linalg.norm(np.linalg.inv(a.cell.array), axis=0))
                        < 3.5
                    ):
                        stats["sliver"] += 1
                        continue
                    if (
                        spec.get("roll", True)
                        and np.min(
                            1 / np.linalg.norm(np.linalg.inv(a.cell.array), axis=0)
                        )
                        >= 7
                    ):
                        a = roll(p, a)
                    g = screen(a, p.bonds)
                    if not g["ok"]:
                        stats["contacts"] += 1
                        continue
                except (ValueError, np.linalg.LinAlgError, FloatingPointError):
                    stats["degenerate"] += 1
                    continue
                stats["pass"] += 1
                seen.add(sig)
                results.append(
                    (
                        a,
                        p,
                        dict(
                            slots=[s["id"] for s in slots],
                            types=ty,
                            sequence=sig,
                            score=score,
                            gap=info["max_gap"],
                            **g,
                        ),
                    )
                )
            yield vals, d, dict(stats), results
