"""Tests for printkit.geometry helpers."""

import math

import build123d as b
import pytest
from shapely.geometry import MultiPolygon, Polygon

from printkit import geometry


def test_box_at_bounds_and_volume():
    solid = geometry.box_at(1, 3, -2, 0, 5, 7)
    bb = solid.bounding_box()
    assert (bb.min.X, bb.min.Y, bb.min.Z) == pytest.approx((1, -2, 5))
    assert (bb.size.X, bb.size.Y, bb.size.Z) == pytest.approx((2, 2, 2))
    assert solid.volume == pytest.approx(8.0)


def test_rounded_rect_points_and_face():
    pts = geometry.rounded_rect_points(20, 10, 2, cx=1, cy=-1, n=10)
    assert len(pts) == 4 * (10 + 1)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert min(xs) == pytest.approx(-9.0)
    assert max(xs) == pytest.approx(11.0)
    assert min(ys) == pytest.approx(-6.0)
    assert max(ys) == pytest.approx(4.0)

    face = geometry.rounded_rect_face(20, 10, 2, 0, 0)
    bb = face.bounding_box()
    assert bb.size.X == pytest.approx(20.0)
    assert bb.size.Y == pytest.approx(10.0)
    # Rectangle area minus the four rounded corners (r=2).
    expected = 20 * 10 - (4 - math.pi) * 2**2
    assert face.area == pytest.approx(expected, rel=2e-3)
    assert len(face.wires()) == 1


def test_polygon_face_with_hole():
    outer = [(0, 0), (10, 0), (10, 10), (0, 10)]
    hole = [(2, 2), (2, 4), (4, 4), (4, 2)]
    face = geometry.polygon_face(Polygon(outer, holes=[hole]))
    assert face.area == pytest.approx(100 - 4)
    assert len(face.wires()) == 2


def test_faces_from_geom_supports_multipolygon_and_empty():
    pieces = MultiPolygon(
        [
            Polygon([(0, 0), (2, 0), (2, 1), (0, 1)]),
            Polygon([(4, 0), (5, 0), (5, 1), (4, 1)]),
        ]
    )
    faces = geometry.faces_from_geom(pieces)
    assert len(faces) == 2
    assert sum(f.area for f in faces) == pytest.approx(3.0)
    assert geometry.faces_from_geom(Polygon()) == []


def test_extrude_geom_places_base_at_z0():
    square = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    solid = geometry.extrude_geom(square, 2.0, z0=1.5)
    bb = solid.bounding_box()
    assert bb.min.Z == pytest.approx(1.5)
    assert bb.max.Z == pytest.approx(3.5)
    assert solid.volume == pytest.approx(200.0)
    with pytest.raises(ValueError):
        geometry.extrude_geom(Polygon(), 1.0)


def test_to_bed_centers_xy_and_rests_on_z0():
    solid = b.Solid.make_box(4, 6, 2).moved(b.Location((10, -3, 8)))
    placed = geometry.to_bed(solid)
    bb = placed.bounding_box()
    assert bb.min.Z == pytest.approx(0.0)
    assert (bb.min.X + bb.max.X) / 2 == pytest.approx(0.0)
    assert (bb.min.Y + bb.max.Y) / 2 == pytest.approx(0.0)
    assert geometry.center_offset(solid) == pytest.approx((-12.0, 0.0, -8.0))
    assert geometry.xy_size(solid) == pytest.approx((4.0, 6.0))


def test_max_inscribed_diameter_respects_rectangular_width():
    strip = Polygon([(0, 0), (20, 0), (20, 4), (0, 4)])
    assert geometry.max_inscribed_diameter(strip) == pytest.approx(4.0, abs=0.05)
