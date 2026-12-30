"""Triangle mesh extraction and painter-sort shading helpers."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_LIGHT = np.array([0.35, -0.55, 0.75])
_LIGHT = _LIGHT / np.linalg.norm(_LIGHT)


@dataclass
class _Vector:
    X: float
    Y: float
    Z: float


@dataclass
class MeshBBox:
    """Minimal bounding box with the attribute shape center_offset expects."""

    min: _Vector
    max: _Vector

    @property
    def size(self) -> _Vector:
        return _Vector(
            self.max.X - self.min.X,
            self.max.Y - self.min.Y,
            self.max.Z - self.min.Z,
        )


class TriMesh:
    """Pre-tessellated, welded triangle mesh usable anywhere a shape is used.

    ``coarse`` optionally carries a decimated (V, T) pair used only for
    preview thumbnails; mesh export always writes the full mesh.
    """

    def __init__(self, V, T, coarse=None):
        self.V = np.asarray(V, dtype=float)
        self.T = np.asarray(T, dtype=int)
        if coarse is not None:
            self.coarse = (np.asarray(coarse[0], dtype=float), np.asarray(coarse[1], dtype=int))
        else:
            self.coarse = None

    def tessellate(self, tolerance: float = 0.06, angular_tolerance: float = 0.3):
        return self.V, self.T

    def bounding_box(self) -> MeshBBox:
        lo = self.V.min(axis=0)
        hi = self.V.max(axis=0)
        return MeshBBox(_Vector(*map(float, lo)), _Vector(*map(float, hi)))


def decimate(V: np.ndarray, T: np.ndarray, cell: float):
    """Vertex-clustering decimation for preview renders (not for printing)."""
    V = np.asarray(V, dtype=float)
    T = np.asarray(T, dtype=int)
    keys = np.floor(V / cell).astype(np.int64)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = int(inv.max()) + 1
    Vc = np.zeros((n, 3))
    np.add.at(Vc, inv, V)
    Vc /= np.bincount(inv, minlength=n)[:, None]
    Tc = inv[T]
    keep = (
        (Tc[:, 0] != Tc[:, 1])
        & (Tc[:, 1] != Tc[:, 2])
        & (Tc[:, 0] != Tc[:, 2])
    )
    Tc = Tc[keep]
    if len(Tc) == 0:
        return Vc, Tc
    # Drop coincident triangles that collapse onto the same 3 clusters.
    _, first = np.unique(np.sort(Tc, axis=1), axis=0, return_index=True)
    Tc = Tc[np.sort(first)]
    used = np.unique(Tc)
    remap = np.full(n, -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return Vc[used], remap[Tc].astype(int)


def write_stl(path, V: np.ndarray, T: np.ndarray, header: str = "") -> None:
    """Write a binary STL from a welded (V, T) triangle mesh."""
    V = np.asarray(V, dtype=np.float32)
    T = np.asarray(T, dtype=np.int64)
    tri = V[T]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1)
    good = ln > 1e-12
    n[good] /= ln[good, None]
    n[~good] = 0.0
    dt = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec = np.zeros(len(T), dtype=dt)
    rec["n"] = n
    rec["v"] = tri
    head = header.encode("ascii", "replace")[:80].ljust(80, b" ")
    with Path(path).open("wb") as fh:
        fh.write(head)
        fh.write(struct.pack("<I", len(T)))
        fh.write(rec.tobytes())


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
    if isinstance(shape, TriMesh):
        return np.asarray(shape.V, dtype=float), np.asarray(shape.T, dtype=int)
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


def preview_tessellate(
    shape,
    tolerance: float = 0.06,
    angular_tolerance: float = 0.3,
):
    """Tessellate for previews: use a TriMesh's coarse mesh when present."""
    if isinstance(shape, TriMesh) and shape.coarse is not None:
        return shape.coarse[0], shape.coarse[1]
    return tessellate(shape, tolerance, angular_tolerance)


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
        V, T = preview_tessellate(shape, tolerance, angular_tolerance)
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
