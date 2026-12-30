"""Nameplate: contour-engraved plate, keyed ink-only letter tiles, plug hub."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import build123d as b
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import nearest_points, unary_union

from printkit import glyphs
from printkit.geometry import (
    box_at,
    extrude_geom,
    faces_from_geom,
    max_inscribed_diameter,
    rounded_rect_face,
    rounded_rect_points,
    to_bed,
)

from .. import params
from .peg import peg_axis_part


# ----------------------------------------------------------- geometry ------
def _polygons(geom) -> list[Polygon]:
    """Extract non-empty Polygon parts from a shapely geometry."""
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        out: list[Polygon] = []
        for g in geom.geoms:
            out.extend(_polygons(g))
        return out
    return []


@dataclass(frozen=True)
class LetterTile:
    """One printable ink-only letter tile in layout XY (z = thickness)."""

    row: str
    char: str
    ink: Polygon | MultiPolygon  # glyph ink with counter holes preserved
    bridge: Polygon | None  # hidden 走+己 bridge for 起 (bottom layers only)
    key_xy: tuple[float, float]  # off-centre alignment boss/hole centre

    @property
    def footprint(self):
        """Seat footprint: ink plus hidden bridge when present."""
        if self.bridge is None:
            return self.ink
        return unary_union([self.ink, self.bridge])


@lru_cache(maxsize=1)
def _glyph_rows() -> dict[str, tuple[tuple[str, Polygon | MultiPolygon], ...]]:
    title_z, name_z = params.row_centers_z()
    out: dict[str, tuple[tuple[str, Polygon | MultiPolygon], ...]] = {}
    for key, text, h, track, z in (
        ("title", params.TITLE, params.TITLE_GLYPH_H, params.TITLE_TRACK, title_z),
        ("name", params.NAME, params.NAME_GLYPH_H, params.NAME_TRACK, name_z),
    ):
        items = []
        for ch, geom in glyphs.layout_row_glyphs(text, h, track, params.font()):
            geom = glyphs.fill_small_counters(geom, params.MIN_COUNTER_D)
            items.append((ch, affinity.translate(geom, yoff=z)))
        out[key] = tuple(items)
    return out


def text_layout() -> dict:
    """Row geometries in plate-local XY (x = width, y = height from bottom)."""
    glyph_rows = _glyph_rows()
    out = {}
    for key in ("title", "name"):
        geom = unary_union([g for _, g in glyph_rows[key]])
        if geom.geom_type == "Polygon":
            geom = MultiPolygon([geom])
        out[key] = geom
    title_z, name_z = params.row_centers_z()
    out["title_z"] = title_z
    out["name_z"] = name_z
    return out


def _bridge_between(a: Polygon, b: Polygon) -> Polygon:
    """Rectangular bottom bridge between the nearest points of two glyph pieces."""
    pa, pb = nearest_points(a, b)
    dx, dy = pb.x - pa.x, pb.y - pa.y
    length = math.hypot(dx, dy)
    if length < 1e-9:
        raise ValueError("cannot bridge coincident glyph pieces")
    ux, uy = dx / length, dy / length
    ext = params.BRIDGE_OVERLAP
    p0 = (pa.x - ux * ext, pa.y - uy * ext)
    p1 = (pb.x + ux * ext, pb.y + uy * ext)
    return LineString([p0, p1]).buffer(
        params.BRIDGE_W / 2.0,
        cap_style="flat",
        join_style="mitre",
        quad_segs=4,
    )


def _connect_components(components: list[Polygon]) -> Polygon | None:
    """Bridge disconnected glyph components into one tile footprint."""
    if len(components) < 2:
        return None
    connected = [components[0]]
    pending = list(components[1:])
    bridges: list[Polygon] = []
    while pending:
        best = None
        for a in connected:
            for b_i, b in enumerate(pending):
                d = a.distance(b)
                if best is None or d < best[0]:
                    best = (d, a, b_i)
        if best is None:
            break
        _d, a, b_i = best
        b = pending.pop(b_i)
        bridges.append(_bridge_between(a, b))
        connected.append(b)
    geom = unary_union(bridges)
    if geom.geom_type == "Polygon":
        return geom
    return unary_union(_polygons(geom))


def _find_key_xy(ink: Polygon | MultiPolygon) -> tuple[float, float]:
    """Pick an off-centre solid-ink point with wall for the hidden key hole."""
    radius = params.KEY_HOLE_D / 2.0 + params.KEY_WALL_MIN
    eroded = ink.buffer(-radius, quad_segs=12)
    if eroded.is_empty:
        raise ValueError("no solid ink area large enough for alignment key")
    cx = ink.centroid.x
    minx, miny, maxx, maxy = eroded.bounds
    step = params.KEY_GRID_STEP
    nx = int(math.floor((maxx - minx) / step)) + 1
    ny = int(math.floor((maxy - miny) / step)) + 1
    best_x = best_y = None
    best_score = (-1.0, -1e9, -1e9)
    for iy in range(ny):
        y = miny + iy * step
        for ix in range(nx):
            x = minx + ix * step
            pt = Point(x, y)
            if not eroded.contains(pt):
                continue
            score = (abs(x - cx), -y, -x)
            if score > best_score:
                best_score = score
                best_x, best_y = x, y
    if best_x is None:
        pt = eroded.representative_point()
        best_x, best_y = pt.x, pt.y
    return float(best_x), float(best_y)


@lru_cache(maxsize=1)
def letter_tiles() -> dict[str, tuple[LetterTile, ...]]:
    """The five ink-only letter tiles: 天/暴/星 (title), 白/起 (name)."""
    out: dict[str, tuple[LetterTile, ...]] = {}
    for row in ("title", "name"):
        tiles = []
        for ch, geom in _glyph_rows()[row]:
            parts = _polygons(geom)
            if not parts:
                continue
            bridge = _connect_components(parts)
            tiles.append(
                LetterTile(
                    row=row,
                    char=ch,
                    ink=geom,
                    bridge=bridge,
                    key_xy=_find_key_xy(geom),
                )
            )
        out[row] = tuple(tiles)
    return out


def _buffered_pocket(footprint) -> Polygon:
    """Pocket cutter: footprint + clearance, with only large counter islands kept."""
    buffered = footprint.buffer(
        params.TILE_CLEARANCE, quad_segs=params.TILE_QUAD_SEGS
    )
    parts = _polygons(buffered)
    if not parts:
        raise ValueError("empty pocket footprint")
    kept: list[Polygon] = []
    for p in parts:
        islands = [
            ring
            for ring in p.interiors
            if max_inscribed_diameter(Polygon(ring)) >= params.POCKET_MIN_ISLAND_D
        ]
        kept.append(Polygon(p.exterior, islands))
    return kept[0] if len(kept) == 1 else unary_union(kept)


@lru_cache(maxsize=1)
def tile_pockets() -> dict[str, tuple[Polygon, ...]]:
    """Five ink-shaped plate pockets (0.25 mm/side clearance) with counter islands."""
    return {
        row: tuple(_buffered_pocket(tile.footprint) for tile in tiles)
        for row, tiles in letter_tiles().items()
    }


@lru_cache(maxsize=1)
def contour_grooves() -> dict[str, tuple[Polygon, ...]]:
    """Engraved contour-line cutters on the plate, one per tile."""
    out: dict[str, tuple[Polygon, ...]] = {}
    for row, tiles in letter_tiles().items():
        bands: list[Polygon] = []
        for tile in tiles:
            buffered = tile.footprint.buffer(
                params.CONTOUR_OFFSET, quad_segs=params.CONTOUR_QUAD_SEGS
            )
            filled_parts = [Polygon(p.exterior) for p in _polygons(buffered)]
            if not filled_parts:
                continue
            filled = unary_union(filled_parts)
            band = filled.boundary.buffer(
                params.CONTOUR_GROOVE_W / 2.0,
                quad_segs=params.CONTOUR_QUAD_SEGS,
            )
            bands.extend(_polygons(band))
        out[row] = tuple(bands)
    return out


def _tile_shape_layout(tile: LetterTile) -> b.Shape:
    """Ink-only tile solid in layout XY: 0.6 hidden seat + 0.8 visible relief."""
    body = extrude_geom(tile.ink, params.TILE_T, z0=0.0)
    if tile.bridge is not None:
        bridge_solid = extrude_geom(tile.bridge, params.BRIDGE_T, z0=0.0)
        body = body.fuse(bridge_solid).clean()
    hole_face = Point(*tile.key_xy).buffer(
        params.KEY_HOLE_D / 2.0, quad_segs=params.TILE_QUAD_SEGS
    )
    hole = extrude_geom(hole_face, params.KEY_HOLE_DEPTH, z0=0.0)
    return (body - hole).clean()


def _seat_tile_shape(shape: b.Shape) -> b.Shape:
    """Map tile layout coordinates (z = thickness) into seated plate frame."""
    return (
        shape.rotate(b.Axis.X, 90)
        .moved(b.Location((0, -params.PLATE_T / 2.0 + params.TILE_BACKING_T, 0)))
        .rotate(b.Axis.X, -params.PLAQUE_LEAN_DEG)
    )


def _cut_front_geometry(plate: b.Shape, geom, depth: float) -> b.Shape:
    """Cut a shallow recess into the plate front face (depth in mm)."""
    t = params.PLATE_T
    for face in faces_from_geom(geom):
        cutter = b.extrude(face, amount=depth + 0.2, dir=(0, 0, 1))
        cutter = cutter.rotate(b.Axis.X, 90).moved(
            b.Location((0, -t / 2.0 + depth, 0))
        )
        plate = plate - cutter
    return plate


def _add_key_bosses(plate: b.Shape) -> b.Shape:
    """Fuse hidden alignment bosses onto the pocket floors."""
    t = params.PLATE_T
    floor_y = -t / 2.0 + params.TILE_POCKET_DEPTH
    embed = 0.2
    for tiles in letter_tiles().values():
        for tile in tiles:
            circle = Point(*tile.key_xy).buffer(
                params.KEY_BOSS_D / 2.0, quad_segs=params.TILE_QUAD_SEGS
            )
            boss = extrude_geom(circle, params.KEY_BOSS_H + embed, z0=0.0)
            boss = boss.rotate(b.Axis.X, 90).moved(
                b.Location((0, floor_y + embed, 0))
            )
            plate = plate + boss
    return plate


def build_plate_local() -> b.Part:
    """Plate in plate-local frame: x width, y thickness (-T/2 front), z up."""
    w, h, t = params.PLATE_W, params.PLATE_H, params.PLATE_T

    # Slab: rounded rect in local XY (x, height) extruded along thickness,
    # mapped to x width, y thickness, z height.
    slab = b.extrude(
        rounded_rect_face(w, h, params.PLATE_CORNER_R, 0.0, h / 2.0),
        amount=t,
        dir=(0, 0, 1),
    )
    slab = slab.rotate(b.Axis.X, 90).moved(b.Location((0, t / 2.0, 0)))

    # Raised border rim on front face, embedded BORDER_EMBED into plate.
    inner_w = w - 2 * params.BORDER_W
    inner_h = h - 2 * params.BORDER_W
    # Build the frame as a 2D difference to avoid face-orientation pitfalls.
    frame_geom = Polygon(
        rounded_rect_points(w, h, params.PLATE_CORNER_R, 0.0, h / 2.0)
    ).difference(
        Polygon(
            rounded_rect_points(
                inner_w,
                inner_h,
                max(params.PLATE_CORNER_R - params.BORDER_W, 0.5),
                0.0,
                h / 2.0,
            )
        )
    )
    rim_solids = []
    for face in faces_from_geom(frame_geom):
        s = b.extrude(
            face, amount=params.BORDER_H + params.BORDER_EMBED, dir=(0, 0, 1)
        )
        s = s.moved(b.Location((0, 0, -params.BORDER_EMBED)))
        rim_solids.append(s)
    rim = rim_solids[0]
    for s in rim_solids[1:]:
        rim = rim + s
    rim = rim.rotate(b.Axis.X, 90).moved(b.Location((0, -t / 2.0, 0)))

    # Ink-only letter pockets, engraved contour lines, then keyed floor bosses.
    plate = slab
    for pockets in tile_pockets().values():
        for geom in pockets:
            plate = _cut_front_geometry(plate, geom, params.TILE_POCKET_DEPTH)
    for bands in contour_grooves().values():
        for geom in bands:
            plate = _cut_front_geometry(plate, geom, params.CONTOUR_GROOVE_D)
    plate = plate + rim
    plate = _add_key_bosses(plate)
    return plate


def build_plate_seated() -> b.Part:
    return build_plate_local().rotate(b.Axis.X, -params.PLAQUE_LEAN_DEG)


def build_plate_print() -> b.Part:
    """Front face up (z = top), back face on z=0 bed, centered in XY."""
    s = build_plate_local().rotate(b.Axis.X, -90)
    s = s.moved(b.Location((0, -params.PLATE_H / 2.0, params.PLATE_T / 2.0)))
    return to_bed(s, center_xy=True)


def tile_piece_shapes_print() -> dict[str, list[b.Shape]]:
    """Per-tile solids on the print bed (layout XY, y shifted to centre)."""
    return {
        row: [
            _tile_shape_layout(tile).moved(
                b.Location((0, -params.PLATE_H / 2.0, 0))
            )
            for tile in tiles
        ]
        for row, tiles in letter_tiles().items()
    }


def build_tiles_print() -> dict[str, b.Compound]:
    """All letter tiles of a row as one compound on the bed."""
    return {
        row: b.Compound(children=shapes)
        for row, shapes in tile_piece_shapes_print().items()
    }


def build_tiles_seated() -> dict[str, b.Compound]:
    """Letter tiles dropped into the plate pockets (assembly reference/preview)."""
    return {
        row: b.Compound(
            children=[_seat_tile_shape(_tile_shape_layout(tile)) for tile in tiles]
        )
        for row, tiles in letter_tiles().items()
    }


def build_hub_seated(
    peg_d: float | None = None,
    barb_delta: float | None = None,
) -> b.Part:
    """Glue-on plug hub: tilted mounting flange + fin + collar + split peg.

    peg_d / barb_delta come from the material profile so PETG and ABS hubs can
    carry independently gauge-selected peg fits.
    """
    peg_d = params.material(params.DEFAULT_MATERIAL).peg_d if peg_d is None else peg_d
    barb_delta = params.PEG_BARB_DELTA if barb_delta is None else barb_delta
    t = params.PLATE_T
    z_collar = params.collar_center_z()
    lean = params.PLAQUE_LEAN_DEG

    # Mounting flange: lies flat on plate back (plate-local y = +T/2 .. +T/2+FT),
    # plate-local z = 0..FLANGE_H (bottom edge flush with plate bottom edge).
    flange_local = box_at(
        -params.FLANGE_W / 2.0,
        params.FLANGE_W / 2.0,
        t / 2.0,
        t / 2.0 + params.FLANGE_T,
        0.0,
        params.FLANGE_H,
    )
    flange = flange_local.rotate(b.Axis.X, -lean)

    # Gusset fin: triangular blade in YZ plane, rooted inside the flange near
    # its back face and reaching into the collar rim.
    (ay, az), (by, bz), (cy, cz) = params.fin_yz()
    x0 = -params.FIN_T / 2.0
    tri = [(x0, ay, az), (x0, by, bz), (x0, cy, cz)]
    fin = b.extrude(
        b.Face(b.Wire.make_polygon(tri, close=True)), amount=params.FIN_T, dir=(1, 0, 0)
    )

    collar_peg = peg_axis_part(peg_d, split=True, barb_delta=barb_delta).moved(
        b.Location((0, params.PEG_Y_SHIFT, z_collar))
    )

    hub = flange + fin + collar_peg
    # Horizontal trim across the flange top (world z): gives a flat top shelf
    # in use and a 24 x ~2.07 mm flat bed foot when flipped peg-up for print.
    zcut = params.hub_top_cut_z()
    hub = hub - box_at(-60.0, 60.0, -60.0, 60.0, zcut, zcut + 60.0)
    return hub


def build_hub_print(
    peg_d: float | None = None,
    barb_delta: float | None = None,
) -> b.Part:
    """Peg up: flip 180 deg about X; the trimmed flange top rests flat on the
    bed (24 x ~2.5 mm foot). Add a brim; no supports needed."""
    hub = build_hub_seated(peg_d, barb_delta).rotate(b.Axis.X, 180)
    return to_bed(hub, center_xy=True)


def build_test_plate_print() -> b.Part:
    """Small 34x20 blank plaque (same hub) to test fit/slant first; flat print."""
    w, h, t = params.TEST_PLATE_W, params.TEST_PLATE_H, params.PLATE_T
    slab = b.extrude(
        rounded_rect_face(w, h, params.TEST_PLATE_R, 0.0, h / 2.0),
        amount=t,
        dir=(0, 0, 1),
    )
    # to print frame directly: x width, y = local height, extrude z = thickness
    # (front face up at z = t)
    slab = slab.moved(b.Location((0, -h / 2.0, 0)))
    return to_bed(slab, center_xy=True)
