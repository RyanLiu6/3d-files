"""build123d / shapely geometry helpers shared by print projects."""

from __future__ import annotations

import math

import build123d as b
from shapely.geometry import Polygon


def box_at(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> b.Solid:
    """Axis-aligned box between two corner coordinates."""
    return b.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(b.Location((x0, y0, z0)))


def rounded_rect_points(
    w: float,
    h: float,
    r: float,
    cx: float = 0.0,
    cy: float = 0.0,
    n: int = 10,
) -> list[tuple[float, float]]:
    """CCW rounded rectangle polygon points."""
    r = min(r, w / 2.0 - 1e-3, h / 2.0 - 1e-3)
    hw, hh = w / 2.0, h / 2.0
    corners = [
        (cx + hw - r, cy - hh + r, -90.0),
        (cx + hw - r, cy + hh - r, 0.0),
        (cx - hw + r, cy + hh - r, 90.0),
        (cx - hw + r, cy - hh + r, 180.0),
    ]
    pts = []
    for ox, oy, a0 in corners:
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def rounded_rect_face(w: float, h: float, r: float, cx: float, cy: float) -> b.Face:
    pts = [(x, y, 0.0) for x, y in rounded_rect_points(w, h, r, cx, cy)]
    return b.Face(b.Wire.make_polygon(pts, close=True))


def polygon_face(poly: Polygon) -> b.Face:
    """build123d planar face on XY (z=0) from a shapely Polygon (with holes)."""

    def wire(coords):
        pts = [(float(x), float(y), 0.0) for x, y in coords]
        if (
            len(pts) > 1
            and abs(pts[0][0] - pts[-1][0]) < 1e-9
            and abs(pts[0][1] - pts[-1][1]) < 1e-9
        ):
            pts = pts[:-1]
        return b.Wire.make_polygon(pts, close=True)

    outer = wire(poly.exterior.coords)
    holes = [wire(ring.coords) for ring in poly.interiors]
    return b.Face(outer, holes) if holes else b.Face(outer)


def faces_from_geom(geom) -> list[b.Face]:
    """One build123d face per Polygon in a Polygon/MultiPolygon."""
    if geom.is_empty:
        return []
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    return [polygon_face(p) for p in polys if p.geom_type == "Polygon" and p.area > 0]


def extrude_geom(geom, thickness: float, z0: float = 0.0):
    """Extrude all faces of a geom from z0 upward by thickness; returns Compound."""
    solids = []
    for face in faces_from_geom(geom):
        if z0 != 0.0:
            face = face.moved(b.Location((0, 0, z0)))
        solids.append(b.extrude(face, amount=thickness, dir=(0, 0, 1)))
    if not solids:
        raise ValueError("empty geometry")
    return solids[0] if len(solids) == 1 else b.Compound(children=solids)


def to_bed(shape, center_xy: bool = True):
    """Translate a shape so min Z is 0 and optionally centre it in XY."""
    bb = shape.bounding_box()
    dx = -(bb.min.X + bb.max.X) / 2.0 if center_xy else 0.0
    dy = -(bb.min.Y + bb.max.Y) / 2.0 if center_xy else 0.0
    dz = -bb.min.Z
    return shape.moved(b.Location((dx, dy, dz)))


def center_offset(shape) -> tuple[float, float, float]:
    """Translation that centres a shape's XY bounding box at the origin and rests Z=0."""
    bb = shape.bounding_box()
    return (
        -(bb.min.X + bb.max.X) / 2.0,
        -(bb.min.Y + bb.max.Y) / 2.0,
        -bb.min.Z,
    )


def xy_size(shape) -> tuple[float, float]:
    bb = shape.bounding_box()
    return bb.size.X, bb.size.Y


def max_inscribed_diameter(poly: Polygon, hi: float = 8.0) -> float:
    """Width of the largest inscribed circle (approx. counter/slot width)."""
    lo = 0.0
    for _ in range(24):
        mid = (lo + hi) / 2.0
        if poly.buffer(-mid, quad_segs=12).is_empty:
            hi = mid
        else:
            lo = mid
    return 2.0 * lo
