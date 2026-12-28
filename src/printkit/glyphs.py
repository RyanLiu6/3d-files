"""TrueType/CJK glyph outlines -> shapely polygons.

Uses fontTools + skia-pathops to merge overlapping strokes and keep counters
as holes, then flattens quadratic/cubic curves to fine polylines.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

import pathops
from fontTools.ttLib import TTCollection, TTFont
from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

from .geometry import max_inscribed_diameter


@dataclass(frozen=True)
class FontFace:
    """A resolved font file/index usable for glyph outlining."""

    path: str
    index: int
    font: TTFont


def _open_font(path: str, index: int):
    if path.lower().endswith(".ttc"):
        coll = TTCollection(path)
        return coll.fonts[index]
    return TTFont(path)


def _font_covers(font: TTFont, text: str) -> bool:
    cmap = font.getBestCmap()
    return all(ord(ch) in cmap for ch in text if not ch.isspace())


def find_font(candidates, required_text: str) -> FontFace:
    """Return the first candidate ``(path, index)`` that covers ``required_text``."""
    for path, index in candidates:
        if not os.path.exists(path):
            continue
        try:
            font = _open_font(path, index)
        except Exception:
            continue
        if _font_covers(font, required_text):
            return FontFace(path=path, index=index, font=font)
    raise RuntimeError(
        "No usable font found for required text. Add an installed font to "
        "the project's FONT_CANDIDATES."
    )


def _flatten(segments, curve_steps: int = 10) -> list[tuple[float, float]]:
    """Flatten pathops contour segments to a closed polyline."""
    pts: list[tuple[float, float]] = []
    cur: tuple[float, float] | None = None
    for verb, seg_pts in segments:
        if verb == "moveTo":
            cur = (float(seg_pts[0][0]), float(seg_pts[0][1]))
            pts.append(cur)
        elif verb == "lineTo":
            cur = (float(seg_pts[0][0]), float(seg_pts[0][1]))
            pts.append(cur)
        elif verb == "qCurveTo":
            if len(seg_pts) != 2:
                raise ValueError(f"unexpected qCurveTo arity {len(seg_pts)}")
            p0 = cur
            p1 = (float(seg_pts[0][0]), float(seg_pts[0][1]))
            p2 = (float(seg_pts[1][0]), float(seg_pts[1][1]))
            for i in range(1, curve_steps + 1):
                t = i / curve_steps
                mt = 1.0 - t
                pts.append(
                    (
                        mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                        mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1],
                    )
                )
            cur = p2
        elif verb == "curveTo":
            p0 = cur
            p1 = (float(seg_pts[0][0]), float(seg_pts[0][1]))
            p2 = (float(seg_pts[1][0]), float(seg_pts[1][1]))
            p3 = (float(seg_pts[2][0]), float(seg_pts[2][1]))
            for i in range(1, curve_steps + 1):
                t = i / curve_steps
                mt = 1.0 - t
                pts.append(
                    (
                        mt**3 * p0[0]
                        + 3 * mt * mt * t * p1[0]
                        + 3 * mt * t * t * p2[0]
                        + t**3 * p3[0],
                        mt**3 * p0[1]
                        + 3 * mt * mt * t * p1[1]
                        + 3 * mt * t * t * p2[1]
                        + t**3 * p3[1],
                    )
                )
            cur = p3
        elif verb == "closePath":
            pass
        elif verb == "conicTo":
            raise ValueError("conic not converted; call convertConicsToQuads")
        else:
            raise ValueError(f"unsupported path verb {verb}")
    return pts


def _signed_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    return 0.5 * sum(
        pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
        for i in range(n)
    )


@lru_cache(maxsize=128)
def _raw_glyph_geom(path: str, index: int, ch: str) -> MultiPolygon:
    """Glyph outline in font units, overlaps removed, holes preserved."""
    font = _open_font(path, index)
    glyph_set = font.getGlyphSet()
    glyph_name = font.getBestCmap()[ord(ch)]
    path_obj = pathops.Path()
    glyph_set[glyph_name].draw(path_obj.getPen(glyphSet=glyph_set))
    path_obj.simplify(fix_winding=True, keep_starting_points=False)

    outers: list[tuple[Polygon, list[tuple[float, float]]]] = []
    holes: list[tuple[Polygon, list[tuple[float, float]]]] = []
    for contour in path_obj.contours:
        pts = _flatten(list(contour.segments))
        if len(pts) < 3:
            continue
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or poly.area <= 0:
            continue
        (outers if _signed_area(pts) > 0 else holes).append((poly, pts))

    polys: list[Polygon] = []
    for outer_poly, outer_pts in outers:
        inner = [
            hole_pts
            for hole_poly, hole_pts in holes
            if outer_poly.contains(hole_poly.representative_point())
        ]
        polys.append(Polygon(outer_pts, inner))
    geom = unary_union(polys)
    if geom.geom_type == "Polygon":
        geom = MultiPolygon([geom])
    return geom


def layout_row_glyphs(
    text: str,
    glyph_h: float,
    tracking: float,
    font: FontFace,
) -> list[tuple[str, MultiPolygon]]:
    """Lay out a single row like :func:`layout_row`, preserving glyph groups.

    Returns ``(char, MultiPolygon)`` pairs in input order, scaled and centred
    with the same row bounds as :func:`layout_row`.
    """
    cmap = font.font.getBestCmap()
    glyph_set = font.font.getGlyphSet()

    entries = []
    for ch in text:
        if ch.isspace():
            entries.append((ch, None, 0.0))
            continue
        geom = _raw_glyph_geom(font.path, font.index, ch)
        advance = float(glyph_set[cmap[ord(ch)]].width)
        entries.append((ch, geom, advance))

    max_ink_h = max(
        (geom.bounds[3] - geom.bounds[1]) for _, geom, _ in entries if geom is not None
    )
    scale = glyph_h / max_ink_h
    tracking_units = tracking / scale

    placed: list[tuple[str, MultiPolygon]] = []
    pen = 0.0
    for ch, geom, advance in entries:
        if geom is not None:
            placed.append(
                (ch, affinity.translate(geom, xoff=pen, yoff=0.0))
            )
        pen += advance + tracking_units

    row = unary_union([geom for _, geom in placed])
    minx, miny, maxx, maxy = row.bounds
    dx = -scale * (minx + maxx) / 2.0
    dy = -scale * (miny + maxy) / 2.0
    out: list[tuple[str, MultiPolygon]] = []
    for ch, geom in placed:
        geom = affinity.affine_transform(geom, [scale, 0.0, 0.0, scale, dx, dy])
        if geom.geom_type == "Polygon":
            geom = MultiPolygon([geom])
        out.append((ch, geom))
    return out


def layout_row(
    text: str,
    glyph_h: float,
    tracking: float,
    font: FontFace,
) -> MultiPolygon:
    """Lay out a single row of text centred on the origin in XY.

    Glyph heights come from the font's own proportions (row scaled so its
    tallest glyph ink height == glyph_h); horizontal advances are the font's
    advances plus ``tracking`` mm; the final ink bounding box is centred.
    """
    row = unary_union(
        [geom for _, geom in layout_row_glyphs(text, glyph_h, tracking, font)]
    )
    if row.geom_type == "Polygon":
        row = MultiPolygon([row])
    return row


def fill_small_counters(geom, min_diameter: float):
    """Drop interior holes narrower than ``min_diameter`` (FDM min feature).

    Tiny counters close up when sliced with a 0.4 mm nozzle; filling them
    keeps letter geometry clean and printable.
    """
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    out = []
    for p in polys:
        if p.interiors:
            keep = [
                ring
                for ring in p.interiors
                if max_inscribed_diameter(Polygon(ring)) >= min_diameter
            ]
            out.append(Polygon(p.exterior.coords, [list(r.coords) for r in keep]))
        else:
            out.append(p)
    return MultiPolygon(out)
