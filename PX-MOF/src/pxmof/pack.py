"""Pack translated nets, preserving unwrapped periodic graphs and layer identity."""

import numpy as np
from ase.data import covalent_radii, vdw_radii
from ase.neighborlist import neighbor_list


def pack(a, offsets, bonds, spacing=None, rotation=None):
    L = a.cell.array.copy()
    copies = []
    allb = []
    if spacing is not None:
        v = np.cross(L[0], L[1])
        axis = v / np.linalg.norm(v)
        L[2] = axis * len(offsets) * spacing
    for k, off in enumerate(offsets):
        b = a.copy()
        if rotation is not None and rotation[k]:
            if spacing is None or not np.isclose(rotation[k] % 180, 0):
                raise ValueError("only commensurate half turn supported")
            b.rotate(rotation[k], axis, center=(0, 0, 0))
        b.translate(np.array(off) @ L)
        t = np.array(bonds, int).copy()
        t[:, :2] += len(a) * k
        if rotation is not None and rotation[k] % 360:
            t[:, 2:4] *= -1
        allb.extend(t)
        copies.append(b)
    x = copies[0].copy()
    for c in copies[1:]:
        x += c
    x.cell = L
    x.set_tags(np.repeat(np.arange(len(copies)), len(a)))
    return x, np.asarray(allb, int)


def stack(a, bonds, offsets, spacing, rotations=None):
    return pack(
        a,
        [[x, y, k / len(offsets)] for k, (x, y) in enumerate(offsets)],
        bonds,
        spacing,
        rotations,
    )


def _excluded(n, bonds):
    """Exclude up to three bonds, tracking each image in the periodic graph."""
    graph = [[] for _ in range(n)]
    for i, j, x, y, z in bonds.tolist():
        graph[i].append((j, x, y, z))
        graph[j].append((i, -x, -y, -z))
    for start in range(n):
        seen = front = {(start, 0, 0, 0)}
        for _ in range(3):
            front = {
                (v, x + u, y + w, z + h)
                for i, x, y, z in front
                for v, u, w, h in graph[i]
            } - seen
            seen = seen | front
        yield seen


def screen(a, bonds):
    """Check intended PBC bonds by exact shift, count new cross-copy contacts."""
    z = a.numbers
    r = covalent_radii[z]
    vd = np.nan_to_num(vdw_radii[z], nan=1.65)
    i, j, S, d = neighbor_list("ijSd", a, max(3.2, 1.6 * vd.max(), 2.38 * r.max()))
    close = d < 0.80 * (vd[i] + vd[j])
    exclusions = list(_excluded(len(z), bonds))
    nonbonded = (
        sum(
            (v, *s) not in exclusions[u]
            for u, v, s in zip(i[close], j[close], S[close])
        )
        // 2
    )
    q = d / (r[i] + r[j])
    m = np.isin(z, [29, 30, 28, 26, 27])
    mm = m[i] & m[j]
    mix = m[i] ^ m[j]
    tags = a.get_tags()
    different = tags[i] != tags[j]
    clash = ((q < 0.72) & ~mm) | (mm & (d < 2.1))
    linked = (q <= 1.19) & ~mix & ~mm | (
        mix & (d <= 2.38) & np.isin(np.where(m[i], z[j], z[i]), [7, 8])
    )
    u, v = bonds[:, :2].T
    dist = np.linalg.norm(
        a.positions[v] + bonds[:, 2:] @ a.cell.array - a.positions[u], axis=1
    )
    rat = dist / (r[u] + r[v])
    bad = (
        ((m[u] ^ m[v]) & (dist > 2.38))
        | ((~m[u] & ~m[v]) & (rat > 1.19))
        | ((m[u] & m[v]) & (dist > 3.1))
    )
    intended = set()
    for ii, jj, *s in bonds:
        intended.add((ii, jj, *s))
        intended.add((jj, ii, *[-x for x in s]))
    new = (
        sum(
            (p, t, *w) not in intended
            for p, t, w in zip(i[linked], j[linked], S[linked])
        )
        // 2
    )
    return dict(
        short_nonbonded=int(nonbonded),
        overlap=int(clash.sum() // 2),
        broken=int(bad.sum()),
        extra=int(new),
        cross=int(np.sum(linked & different) // 2),
        ok=bool(not nonbonded and not clash.any() and not bad.any() and not new),
    )


def linked_rings(net, offset):
    """Sufficient linking witness in the straight-edge embedding of disjoint copies.
    Work in fractional coordinates, short simple cycles only. Return winding number.
    """
    near = net.arms()
    f = net.centers @ np.linalg.inv(net.cell)
    walks = []

    def visit(track):
        if len(walks) >= 80:
            return
        u, img = track[-1]
        for k, t, _ in near[u]:
            a, b, *s = net.edges[k]
            v = int(a if t else b)
            w = tuple(np.array(img) + (1 - 2 * t) * np.array(s))
            if (v, w) == track[0] and len(track) >= 4:
                vtx = np.array([f[j] + r for j, r in track])
                walks.append(vtx)
            elif len(track) < 8 and (v, w) not in track:
                visit(track + [(v, w)])

    visit([(0, (0, 0, 0))])
    for A in walks[:80]:
        for B in walks[:80]:
            if np.linalg.norm(np.mean(A, 0) - np.mean(B, 0) - offset) > 2:
                continue
            # solid-angle sum, two spherical triangles for each pair of segments
            r = A[:, None, :] - B[None, :, :] - offset
            if np.linalg.norm(r, axis=-1).min() < 1.0e-7:
                continue
            u = r / np.linalg.norm(r, axis=-1, keepdims=True)
            v = np.roll(u, -1, 0)
            w = np.roll(v, -1, 1)
            t = np.roll(u, -1, 1)

            def omega(x, y, z):
                return 2 * np.arctan2(
                    (x * np.cross(y, z)).sum(-1),
                    1 + ((x * y) + (y * z) + (z * x)).sum(-1),
                )

            g = (omega(u, v, w) + omega(u, w, t)).sum() / (4 * np.pi)
            if abs(g) > 0.99 and abs(g - round(g)) < 1e-6:
                return dict(
                    link=int(round(g)), ringA=A.tolist(), ringB=(B + offset).tolist()
                )
    return dict(link=None)
