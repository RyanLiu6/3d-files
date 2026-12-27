"""Tests for printkit.checking mesh/geometry verification helpers."""

import struct

import numpy as np
import pytest
from shapely.geometry import Polygon

from printkit import checking


def _cube_tris(size=10.0):
    s = size
    v = np.array(
        [
            [0, 0, 0],
            [s, 0, 0],
            [s, s, 0],
            [0, s, 0],
            [0, 0, s],
            [s, 0, s],
            [s, s, s],
            [0, s, s],
        ],
        dtype=float,
    )
    faces = [
        (0, 2, 1),
        (0, 3, 2),  # bottom (-Z)
        (4, 5, 6),
        (4, 6, 7),  # top (+Z)
        (0, 1, 5),
        (0, 5, 4),  # front (-Y)
        (3, 7, 6),
        (3, 6, 2),  # back (+Y)
        (0, 4, 7),
        (0, 7, 3),  # left (-X)
        (1, 2, 6),
        (1, 6, 5),  # right (+X)
    ]
    tris = np.array([[v[a], v[b], v[c]] for a, b, c in faces], dtype=np.float32)
    return tris, faces, v


def _write_stl(path, tris):
    out = bytearray(b"unit-test binary stl".ljust(80, b"\0"))
    out += struct.pack("<I", len(tris))
    for tri in tris:
        out += struct.pack("<3f", 0.0, 0.0, 0.0)
        for p in tri:
            out += struct.pack("<3f", *[float(x) for x in p])
        out += struct.pack("<H", 0)
    path.write_bytes(bytes(out))


def test_stl_roundtrip_and_cube_metrics(tmp_path):
    tris, _, _ = _cube_tris(10.0)
    path = tmp_path / "cube.stl"
    _write_stl(path, tris)

    loaded, size_ok = checking.load_stl(path)
    assert size_ok and loaded.shape == (12, 3, 3)
    stats = checking.analyze_stl(path)
    assert stats["size_ok"]
    assert stats["n"] == 12
    assert stats["degenerate"] == 0
    assert stats["non_manifold"] == 0
    assert stats["bad_orientation"] == 0
    assert stats["volume"] == pytest.approx(1000.0)
    assert stats["extent"] == pytest.approx((10.0, 10.0, 10.0))
    assert stats["min_z"] == pytest.approx(0.0)
    assert stats["bed_area"] == pytest.approx(100.0)
    assert stats["bed_ext"] == pytest.approx((10.0, 10.0))
    assert stats["overhang_bad_count"] == 0


def test_analyze_tris_detects_flipped_face(tmp_path):
    tris, faces, _ = _cube_tris(10.0)
    flipped = tris.copy()
    # Swap two vertices of one triangle -> inconsistent edge winding.
    flipped[2] = flipped[2][[0, 2, 1]]
    stats = checking.analyze_tris(flipped)
    assert stats["bad_orientation"] > 0
    assert stats["volume"] == pytest.approx(1000.0 - 2 * (100.0 * 10.0 / 6.0))


def test_checker_and_hash(tmp_path):
    checker = checking.Checker()
    assert checker.check(True, "first") is True
    assert checker.check(False, "second") is False
    assert len(checker.results) == 2
    assert checker.finish() == 1

    ok_checker = checking.Checker()
    ok_checker.check(True, "pass")
    assert ok_checker.finish() == 0

    p = tmp_path / "bytes.bin"
    p.write_bytes(b"abc")
    assert checking.sha256(p) == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_counter_widths_and_raster_opening_loss():
    donut = Polygon(
        [(0, 0), (10, 0), (10, 10), (0, 10)],
        holes=[[(4, 4), (4, 6), (6, 6), (6, 4)]],
    )
    assert checking.counter_widths(donut) == pytest.approx([2.0], abs=0.05)

    solid = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert checking.counter_widths(solid) == []

    # A 2 mm-wide strip survives a 0.4 mm opening; a 0.2 mm strip vanishes.
    wide = Polygon([(0, 0), (20, 0), (20, 2), (0, 2)])
    largest, total = checking.raster_opening_loss(wide, 0.4)
    assert total < 1.0
    assert largest < 0.5

    narrow = Polygon([(0, 0), (20, 0), (20, 0.2), (0, 0.2)])
    largest, total = checking.raster_opening_loss(narrow, 0.4)
    assert largest > 3.0
    assert total > 3.0
