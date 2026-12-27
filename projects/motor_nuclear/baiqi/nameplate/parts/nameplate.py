"""Nameplate: pocketed plaque plate (rim), separate glue-on letters, PLA carriers, plug hub, test plate."""

from __future__ import annotations

from itertools import combinations

import build123d as b
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.ops import nearest_points, unary_union

from printkit import glyphs
from printkit.geometry import (
    box_at,
    extrude_geom,
    faces_from_geom,
    polygon_face,
    rounded_rect_face,
    rounded_rect_points,
    to_bed,
)

from .. import params
from .peg import peg_axis_part


# ----------------------------------------------------------- geometry ------
def letter_pockets() -> dict[str, object]:
    """Rough registration pockets in plate-layout XY (same frame as text_layout).

    Each glyph island is offset outward by POCKET_CLEARANCE, then all islands
    are unioned; the plate cuts these silhouettes POCKET_DEPTH into its front
    face. The clearance makes placement forgiving and easy to drop in after
    painting.
    """
    layout = text_layout()
    out = {}
    for key in ("title", "name"):
        geom = layout[key]
        polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
        buffered = [p.buffer(params.POCKET_CLEARANCE, quad_segs=10) for p in polys]
        # Hidden bottom-layer bridges must sit inside the pocket cut too.
        merged = unary_union([*buffered, *letter_bridges()[key]])
        # Fill interior uncut islands narrower than the printable minimum so
        # the pocket does not leave sub-nozzle slivers or fragile posts.
        cleaned = []
        for poly in ([merged] if merged.geom_type == "Polygon" else list(merged.geoms)):
            holes = []
            for ring in poly.interiors:
                island = Polygon(ring)
                if island.buffer(
                    -params.POCKET_MIN_ISLAND_WIDTH / 2.0, quad_segs=10
                ).is_empty:
                    continue  # narrower than threshold: include in pocket cut
                holes.append(ring.coords)
            cleaned.append(Polygon(poly.exterior.coords, holes))
        out[key] = unary_union(cleaned)
    return out


def text_layout() -> dict:
    """Row geometries in plate-local XY (x = width, y = height from bottom).

    Counters narrower than MIN_COUNTER_D are filled before pocket/letter
    generation so letters and pockets stay identical and FDM-printable.
    """
    title_z, name_z = params.row_centers_z()
    title = affinity.translate(
        glyphs.fill_small_counters(
            glyphs.layout_row(
                params.TITLE,
                params.TITLE_GLYPH_H,
                params.TITLE_TRACK,
                params.font(),
            ),
            params.MIN_COUNTER_D,
        ),
        yoff=title_z,
    )
    name = affinity.translate(
        glyphs.fill_small_counters(
            glyphs.layout_row(
                params.NAME,
                params.NAME_GLYPH_H,
                params.NAME_TRACK,
                params.font(),
            ),
            params.MIN_COUNTER_D,
        ),
        yoff=name_z,
    )
    return {"title": title, "name": name, "title_z": title_z, "name_z": name_z}


def letter_bridges() -> dict[str, list[Polygon]]:
    """Bottom-layer bridges joining glyph islands closer than MAX_GAP.

    Currently bridges the two islands of ``起`` (走 + 己, 0.516 mm apart) so
    the character is one physical piece after the PLA carrier is peeled.
    """
    layout = text_layout()
    out: dict[str, list[Polygon]] = {}
    for key in ("title", "name"):
        geom = layout[key]
        polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
        bridges = []
        for a, b in combinations(polys, 2):
            if a.distance(b) <= params.LETTER_BRIDGE_MAX_GAP:
                pa, pb = nearest_points(a, b)
                bridges.append(
                    LineString([pa, pb]).buffer(
                        params.LETTER_BRIDGE_WIDTH / 2.0, quad_segs=8
                    )
                )
        out[key] = bridges
    return out


def _letters_extruded(key: str, z0: float = 0.0) -> b.Shape:
    """Letter row extruded at z0, with bottom-only bridges joining close islands."""
    geom = extrude_geom(text_layout()[key], params.LETTER_T, z0=z0)
    for bridge in letter_bridges()[key]:
        bridge_solid = extrude_geom(bridge, params.LETTER_BRIDGE_T, z0=z0)
        geom = geom.fuse(bridge_solid).clean()
    return geom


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
    frame_geom = Polygon(rounded_rect_points(w, h, params.PLATE_CORNER_R, 0.0, h / 2.0)).difference(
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

    # Shallow registration pockets cut into the front face only.
    plate = slab
    for geom in letter_pockets().values():
        for face in faces_from_geom(geom):
            cutter = b.extrude(
                face, amount=params.POCKET_DEPTH + 0.2, dir=(0, 0, 1)
            )
            cutter = cutter.rotate(b.Axis.X, 90).moved(
                b.Location((0, -t / 2.0 + params.POCKET_DEPTH, 0))
            )
            plate = plate - cutter
    return plate + rim


def build_plate_seated() -> b.Part:
    return build_plate_local().rotate(b.Axis.X, -params.PLAQUE_LEAN_DEG)


def build_plate_print() -> b.Part:
    """Front face up (z = top), back face on z=0 bed, centered in XY."""
    s = build_plate_local().rotate(b.Axis.X, -90)
    s = s.moved(b.Location((0, -params.PLATE_H / 2.0, params.PLATE_T / 2.0)))
    return to_bed(s, center_xy=True)


def build_letters_print() -> dict[str, b.Compound]:
    """Letter strips flat on the bed (z 0..LETTER_T), layout matching the plate."""
    return _letters_bed(z0=0.0)


def build_letters_on_carrier() -> dict[str, b.Compound]:
    """Letters sitting on the PLA carrier (z BACKER_T..BACKER_T+LETTER_T)."""
    return _letters_bed(z0=params.BACKER_T)


def _letters_bed(z0: float) -> dict[str, b.Compound]:
    out = {}
    for key in ("title", "name"):
        geoms = _letters_extruded(key, z0)
        geoms = geoms.moved(b.Location((0, -params.PLATE_H / 2.0, 0)))
        out[key] = geoms
    return out


def carrier_polygons() -> dict[str, Polygon]:
    """Rounded rectangular PLA carrier films in plate-layout XY (same frame as text_layout).

    This is a full 0.4 mm backing sheet, not a ring frame: the letters sit
    directly on it across the whole row, with BACKER_MARGIN free frame around
    the ink for lifting, airbrushing and peeling.
    """
    layout = text_layout()
    out = {}
    for key in ("title", "name"):
        minx, miny, maxx, maxy = layout[key].bounds
        cx, cy = (minx + maxx) / 2.0, (miny + maxy) / 2.0
        w = maxx - minx + 2 * params.BACKER_MARGIN
        h = maxy - miny + 2 * params.BACKER_MARGIN
        out[key] = Polygon(
            rounded_rect_points(
                w, h, params.BACKER_CORNER_R, cx=cx, cy=cy
            )
        )
    return out


def build_carriers_print() -> dict[str, b.Part]:
    """Thin rectangular PLA backing films under the letters (z 0..BACKER_T)."""
    out = {}
    for key, poly in carrier_polygons().items():
        face = polygon_face(poly).moved(
            b.Location((0, -params.PLATE_H / 2.0, 0))
        )
        out[key] = b.extrude(face, amount=params.BACKER_T, dir=(0, 0, 1))
    return out


def build_letters_seated() -> dict[str, b.Compound]:
    """Glue-on letters seated in the registration pockets (assembly reference / preview)."""
    out = {}
    for key in ("title", "name"):
        part = _letters_extruded(key, 0.0)
        part = (
            part.rotate(b.Axis.X, 90)
            .moved(
                b.Location(
                    (0, -params.PLATE_T / 2.0 + params.POCKET_DEPTH, 0)
                )
            )
            .rotate(b.Axis.X, -params.PLAQUE_LEAN_DEG)
        )
        out[key] = part
    return out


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
