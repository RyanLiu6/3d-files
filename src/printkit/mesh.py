"""Triangle mesh extraction and painter-sort shading helpers."""

from __future__ import annotations

import numpy as np

_LIGHT = np.array([0.35, -0.55, 0.75])
_LIGHT = _LIGHT / np.linalg.norm(_LIGHT)


def tessellate(
    shape,
    tolerance: float = 0.06,
    angular_tolerance: float = 0.3,
    weld_tol: float = 1e-4,
):
    """Tessellate a build123d shape to a welded (V[N,3], T[M,3]) mesh.

    OpenCASCADE emits face-local vertices, so coincident corner vertices appear
    multiple times in the raw tessellation. Re-indexing by position makes the
    triangle indices topologically closed (a manifold indexed mesh), which is
    required by 3MF viewers/slicers that do not re-weld by coordinate.
    """
    verts, tris = shape.tessellate(tolerance, angular_tolerance)
    V = np.array([[v.X, v.Y, v.Z] for v in verts], dtype=float)
    T = np.array(tris, dtype=int)
    if len(T) == 0:
        return V, T
    keys = np.round(V / weld_tol).astype(np.int64)
    _, first, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    Vw = V[first]
    Tw = inv[T]
    keep = (Tw[:, 0] != Tw[:, 1]) & (Tw[:, 1] != Tw[:, 2]) & (Tw[:, 2] != Tw[:, 0])
    return Vw, Tw[keep]


def subdivide_triangles(V: np.ndarray, T: np.ndarray, max_edge: float):
    """Split triangles along their longest edge until all edges <= max_edge."""
    verts = [v for v in V]
    stack = [tuple(int(i) for i in t) for t in T]
    out = []
    while stack:
        a, b, c = stack.pop()
        pa, pb, pc = verts[a], verts[b], verts[c]
        dab = np.linalg.norm(pa - pb)
        dbc = np.linalg.norm(pb - pc)
        dca = np.linalg.norm(pc - pa)
        longest = max(dab, dbc, dca)
        if longest <= max_edge:
            out.append((a, b, c))
            continue
        if dab >= dbc and dab >= dca:
            i, j, k = a, b, c
        elif dbc >= dca:
            i, j, k = b, c, a
        else:
            i, j, k = c, a, b
        m = len(verts)
        verts.append((verts[i] + verts[j]) / 2.0)
        stack.append((i, m, k))
        stack.append((m, j, k))
    return np.array(verts, dtype=float), np.array(out, dtype=int)


def scene_triangles(
    shapes_colors,
    tolerance: float = 0.06,
    max_edge: float = 2.5,
    angular_tolerance: float = 0.3,
):
    """Return list of (tri_world, rgb) with triangles subdivided for painter sort."""
    out = []
    for shape, color in shapes_colors:
        V, T = tessellate(shape, tolerance, angular_tolerance)
        if len(T) == 0:
            continue
        V, T = subdivide_triangles(V, T, max_edge)
        tri_pts = V[T]
        n = np.cross(tri_pts[:, 1] - tri_pts[:, 0], tri_pts[:, 2] - tri_pts[:, 0])
        norm = np.linalg.norm(n, axis=1)
        good = norm > 1e-12
        n[good] /= norm[good, None]
        n[~good] = (0.0, 0.0, 1.0)
        shade = 0.48 + 0.52 * np.abs(n @ _LIGHT)
        col = np.array(color)
        rgb = np.clip(shade[:, None] * col[None, :], 0, 1)
        out.append((tri_pts, rgb))
    return out
