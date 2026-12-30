"""Tests for printkit.mesh."""

import build123d as b
import numpy as np
import pytest

from printkit import mesh


def _triangle_area(V, T):
    tri = V[T]
    return 0.5 * np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
    ).sum()


def test_subdivide_triangles_limits_edges_and_preserves_area():
    V = np.array([[0.0, 0.0, 0.0], [4.0, 0.0, 0.0], [0.0, 3.0, 0.0]])
    T = np.array([[0, 1, 2]])
    V2, T2 = mesh.subdivide_triangles(V, T, max_edge=1.0)
    assert len(V2) > len(V)
    assert len(T2) > len(T)
    # Every edge of every resulting triangle is within the limit.
    tri = V2[T2]
    edges = np.concatenate(
        [
            tri[:, 1] - tri[:, 0],
            tri[:, 2] - tri[:, 1],
            tri[:, 0] - tri[:, 2],
        ]
    )
    lengths = np.linalg.norm(edges, axis=1)
    assert lengths.max() == pytest.approx(1.0, abs=1e-9)
    assert _triangle_area(V2, T2) == pytest.approx(_triangle_area(V, T), rel=1e-9)
    assert T2.min() >= 0 and T2.max() < len(V2)


def test_tessellate_box_signed_volume():
    box = b.Solid.make_box(2, 3, 4)
    V, T = mesh.tessellate(box)
    assert V.shape[1] == 3
    assert T.shape[1] == 3
    assert T.min() >= 0 and T.max() < len(V)
    tri = V[T]
    signed_volume = (
        np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()
        / 6.0
    )
    assert signed_volume == pytest.approx(24.0)


def test_tessellate_welds_face_local_vertices_into_manifold():
    box = b.Solid.make_box(2, 3, 4)
    V, T = mesh.tessellate(box)
    assert len(V) == 8
    assert len(T) == 12
    edges: dict[tuple[int, int], int] = {}
    for a, b_, c_ in T:
        for u, v in ((a, b_), (b_, c_), (c_, a)):
            key = (min(u, v), max(u, v))
            edges[key] = edges.get(key, 0) + 1
    assert len(edges) == 18
    assert set(edges.values()) == {2}


def test_scene_triangles_subdivides_and_shades():
    box = b.Solid.make_box(2, 3, 4)
    scenes = mesh.scene_triangles([(box, (0.5, 0.5, 0.5))], max_edge=1.5)
    assert len(scenes) == 1
    triangles, colors = scenes[0]
    assert triangles.shape[1:] == (3, 3)
    assert colors.shape == (len(triangles), 3)
    assert colors.min() >= 0.0 and colors.max() <= 1.0
    # The subdivider should have refined the large box faces.
    assert len(triangles) > 12
