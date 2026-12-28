"""Build Baiqi nameplate test parts: STL/STEP + preview PNGs in dist/."""

from __future__ import annotations

import argparse
import json
import math
import uuid
from pathlib import Path

import build123d as b
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle as MplCircle, Polygon as MplPolygon
from shapely import affinity
from shapely.geometry import Polygon, box as shapely_box

from printkit import bambu3mf, preview
from printkit.bambu3mf import ObjectSpec, PartSpec, PlateSpec
from printkit.geometry import center_offset, xy_size

from . import params
from .parts import gauge, nameplate

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

# Render-only palette. The printed design is white: the plate and keyed letter
# tiles all use the same white main filament in the 3MF profiles.
BODY_COLOR = (0.88, 0.70, 0.22)  # metallic gold nameplate
HUB_COLOR = (0.62, 0.47, 0.13)  # darker gold for the back hub
POCKET_COLOR = (0.66, 0.50, 0.14)  # recessed pocket shade in 2D diagrams
GROOVE_COLOR = (0.56, 0.42, 0.11)  # engraved contour line shade
TEXT_COLOR = (0.78, 0.06, 0.08)  # metallic red letters
GAUGE_COLOR = (0.72, 0.74, 0.77)
TILE_DIAGRAM_COLOR = (0.29, 0.56, 0.85)  # tile aid in 2D preview only

# Two paint schemes rendered for comparison. Preview colours only; the print
# itself is single-material white.
COLORWAYS = {
    "gold_plate_red_letters": (
        "gold plate + metallic red letters",
        BODY_COLOR,
        HUB_COLOR,
        TEXT_COLOR,
    ),
    "red_plate_gold_letters": (
        "deep red plate + metallic gold letters",
        (0.68, 0.07, 0.09),
        (0.45, 0.05, 0.07),
        (0.96, 0.77, 0.27),
    ),
}


def _polygons(geom):
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    out = []
    for g in geom.geoms:
        out.extend(_polygons(g))
    return out


# ------------------------------------------------------------ previews -----
def preview_nameplate(
    front_shapes,
    back_shapes,
    out: Path,
    material: str,
    peg_d: float,
    colorway_label: str = "gold plate + metallic red letters",
):
    fig, axes = plt.subplots(1, 2, figsize=(12, 6), dpi=130, facecolor="white")
    views = [("Front 3/4", 12, -72, front_shapes), ("Back 3/4 (glued hub)", 15, 112, back_shapes)]
    for ax, (title, elev, azim, shapes) in zip(axes, views):
        preview.render_scene(ax, shapes, elev, azim, tolerance=0.05)
        ax.set_title(title, fontsize=11)
    fig.suptitle(
        f"Baiqi nameplate {params.DESIGN_VERSION} [{material}] — "
        f"{params.PLATE_W:.0f}×{params.PLATE_H:.0f}×{params.PLATE_T:.1f} mm, "
        f"lean {params.PLAQUE_LEAN_DEG:.0f}°, peg Ø{peg_d:.1f}×{params.PEG_LEN:.1f} mm\n"
        f"render: {colorway_label}; "
        f"print: single white material",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def preview_parts(parts, out: Path):
    import matplotlib.gridspec as gridspec

    fig = plt.figure(figsize=(13, 10), dpi=130, facecolor="white")
    gs = gridspec.GridSpec(3, 2, height_ratios=[1.0, 0.72, 1.05], hspace=0.22, wspace=0.06)

    # 2D keyed ink-only tiles (print layout, top view)
    for idx, (key, label) in enumerate(
        [("title", "title.stl"), ("name", "name.stl")]
    ):
        ax = fig.add_subplot(gs[0, idx])
        geom = parts["letters_layout_bed"][key]
        tiles = nameplate.letter_tiles()[key]
        ax.set_aspect("equal")
        ax.axis("off")
        for tile in tiles:
            for comp in _polygons(
                affinity.translate(tile.ink, yoff=-params.PLATE_H / 2.0)
            ):
                ax.add_patch(
                    MplPolygon(
                        np.array(comp.exterior.coords),
                        closed=True,
                        facecolor=(*TILE_DIAGRAM_COLOR, 0.32),
                        edgecolor=TILE_DIAGRAM_COLOR,
                        linewidth=1.2,
                    )
                )
                for ring in comp.interiors:
                    ax.add_patch(
                        MplPolygon(
                            np.array(ring.coords),
                            closed=True,
                            facecolor="white",
                            edgecolor=TILE_DIAGRAM_COLOR,
                            linewidth=0.6,
                        )
                    )
            hole = MplCircle(
                (tile.key_xy[0], tile.key_xy[1] - params.PLATE_H / 2.0),
                params.KEY_HOLE_D / 2.0,
                facecolor="white",
                edgecolor=TILE_DIAGRAM_COLOR,
                linewidth=0.8,
                linestyle="--",
            )
            ax.add_patch(hole)
        tminx, tminy, tmaxx, tmaxy = geom.bounds
        m = 3.0
        ax.set_xlim(tminx - m, tmaxx + m)
        ax.set_ylim(tminy - m, tmaxy + m)
        ax.set_title(
            f"{key}.stl — {len(params.TITLE if key == 'title' else params.NAME)} glyphs "
            f"({geom.bounds[2]-geom.bounds[0]:.1f} × {geom.bounds[3]-geom.bounds[1]:.1f} mm ink) "
            f"on {len(tiles)} ink-only keyed tile{'s' if len(tiles) != 1 else ''}\n"
            f"{params.TILE_BACKING_T:.1f} hidden seat + {params.LETTER_RELIEF:.1f} relief = "
            f"{params.TILE_T:.1f} mm; counters open; key hole dashed",
            fontsize=9,
        )

    mat = parts["material"]
    peg_d = parts["peg_d"]

    # Gauge full row
    ax = fig.add_subplot(gs[1, :])
    preview.render_scene(ax, [(parts["gauge"], GAUGE_COLOR)], 26, -70, tolerance=0.04, margin=0.03)
    ax.set_title(
        f"peg_gauge.stl [{mat}] — split {round(params.GAUGE_SPLIT_D[0]*10)}–"
        f"{round(params.GAUGE_SPLIT_D[-1]*10)} + solid "
        f"{' / '.join(f'{round(d*10)}S' for d in params.GAUGE_SOLID_D)}; "
        f"labels = Ø x10 mm, S = solid",
        fontsize=10,
    )

    # Hub close-up
    ax = fig.add_subplot(gs[2, 0])
    preview.render_scene(ax, [(parts["hub_print"], HUB_COLOR)], 20, -56, tolerance=0.03, margin=0.10)
    ax.set_title(
        f"plug_hub.stl [{mat}] — peg up, Ø{peg_d:.1f} (brim)",
        fontsize=10,
    )

    # Plate print orientation
    ax = fig.add_subplot(gs[2, 1])
    preview.render_scene(ax, [(parts["plate_print"], BODY_COLOR)], 42, -68, tolerance=0.04, margin=0.05)
    ax.set_title(
        f"plate.stl [{mat}] — face up: ink pockets + contour + key bosses",
        fontsize=10,
    )

    fig.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.03)
    fig.savefig(out)
    plt.close(fig)


def preview_dimensions(parts, out: Path):
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13, 6), dpi=130, gridspec_kw={"width_ratios": [1.35, 1.0]}
    )
    fig.patch.set_facecolor("white")
    layout = parts["layout"]

    # ---- front orthographic view (plate-local; pre-lean) ----
    ax1.set_aspect("equal")
    ax1.axis("off")
    w, h, t = params.PLATE_W, params.PLATE_H, params.PLATE_T
    ax1.add_patch(
        MplPolygon(
            nameplate.rounded_rect_points(w, h, params.PLATE_CORNER_R, 0.0, h / 2.0),
            closed=True,
            facecolor=BODY_COLOR,
            edgecolor="black",
            linewidth=1.0,
        )
    )
    ax1.add_patch(
        MplPolygon(
            nameplate.rounded_rect_points(
                w - 2 * params.BORDER_W,
                h - 2 * params.BORDER_W,
                params.PLATE_CORNER_R - params.BORDER_W,
                0.0,
                h / 2.0,
            ),
            closed=True,
            facecolor="none",
            edgecolor="0.45",
            linewidth=0.8,
            linestyle="--",
        )
    )
    for key in ("title", "name"):
        for band in nameplate.contour_grooves()[key]:
            ax1.add_patch(
                MplPolygon(
                    np.array(band.exterior.coords),
                    closed=True,
                    facecolor=GROOVE_COLOR,
                    edgecolor="none",
                )
            )
            for ring in band.interiors:
                ax1.add_patch(
                    MplPolygon(
                        np.array(ring.coords),
                        closed=True,
                        facecolor=BODY_COLOR,
                        edgecolor="none",
                    )
                )
        for pocket in nameplate.tile_pockets()[key]:
            ax1.add_patch(
                MplPolygon(
                    np.array(pocket.exterior.coords),
                    closed=True,
                    facecolor=POCKET_COLOR,
                    edgecolor="#8a6a1f",
                    linewidth=0.4,
                )
            )
            for ring in pocket.interiors:
                ax1.add_patch(
                    MplPolygon(
                        np.array(ring.coords),
                        closed=True,
                        facecolor=BODY_COLOR,
                        edgecolor="#8a6a1f",
                        linewidth=0.4,
                    )
                )
        for tile in nameplate.letter_tiles()[key]:
            for pg in _polygons(tile.ink):
                ax1.add_patch(
                    MplPolygon(
                        np.array(pg.exterior.coords),
                        closed=True,
                        facecolor=TEXT_COLOR,
                        edgecolor="none",
                    )
                )
                hole_fill = BODY_COLOR if key == "name" and tile.char == "白" else POCKET_COLOR
                for ring in pg.interiors:
                    ax1.add_patch(
                        MplPolygon(
                            np.array(ring.coords),
                            closed=True,
                            facecolor=hole_fill,
                            edgecolor="none",
                        )
                    )

    def dim(x0, y0, x1, y1, label, off=0.0, vertical=False):
        ax1.annotate(
            "",
            xy=(x1, y1),
            xytext=(x0, y0),
            arrowprops=dict(arrowstyle="<->", color="0.2", lw=0.8),
        )
        if vertical:
            ax1.text(x0 + 1.0 + off, (y0 + y1) / 2, label, rotation=90, va="center", fontsize=8)
        else:
            ax1.text((x0 + x1) / 2, y0 - 1.2 + off, label, ha="center", va="top", fontsize=8)

    dim(-w / 2, -4.2, w / 2, -4.2, f"{w:.0f}")
    dim(-w / 2 - 3.2, 0, -w / 2 - 3.2, h, f"{h:.0f}", vertical=True)
    dim(w / 2 + 2.5, layout["title_z"] - params.TITLE_GLYPH_H / 2,
        w / 2 + 2.5, layout["title_z"] + params.TITLE_GLYPH_H / 2,
        f"title {params.TITLE_GLYPH_H:.1f}", vertical=True, off=0.6)
    dim(w / 2 + 2.5, layout["name_z"] - params.NAME_GLYPH_H / 2,
        w / 2 + 2.5, layout["name_z"] + params.NAME_GLYPH_H / 2,
        f"name {params.NAME_GLYPH_H:.1f}", vertical=True, off=0.6)
    ax1.set_xlim(-w / 2 - 9, w / 2 + 9)
    ax1.set_ylim(-9, h + 4)
    ax1.set_title(
        f"Front — {params.TILE_POCKET_DEPTH:.1f} mm ink pockets "
        f"(+{params.TILE_CLEARANCE:.2f}), {params.CONTOUR_GROOVE_W:.1f}×"
        f"{params.CONTOUR_GROOVE_D:.1f} mm engraved contour, "
        f"{params.LETTER_RELIEF:.1f} mm relief, rim {params.BORDER_H:.1f}",
        fontsize=10,
    )

    # ---- side view (seated, X axis out of page; y right = back) ----
    ax2.set_aspect("equal")
    ax2.axis("off")
    c, s = math.cos(params.LEAN_RAD), math.sin(params.LEAN_RAD)
    th = params.PLAQUE_LEAN_DEG
    # plate corners (plate-local y=+-T/2, z=0..H) -> world y,z
    corners_local = [(-t / 2, 0), (t / 2, 0), (t / 2, h), (-t / 2, h)]
    plate_world = [params.rotate_seated(y, z) for y, z in corners_local]
    ax2.add_patch(
        MplPolygon(plate_world, closed=True, facecolor=BODY_COLOR, edgecolor="black", lw=1.0)
    )
    # flange (plate-local y=T/2..T/2+FT, z=0..FLANGE_H)
    fl_local = [
        (t / 2, 0),
        (t / 2 + params.FLANGE_T, 0),
        (t / 2 + params.FLANGE_T, params.FLANGE_H),
        (t / 2, params.FLANGE_H),
    ]
    # Flange is horizontally trimmed at hub_top_cut_z (flat top shelf /
    # flat print foot), so clip the side-view polygon to match.
    fl_trim = Polygon([params.rotate_seated(y, z) for y, z in fl_local]).intersection(
        shapely_box(-100, -100, 100, params.hub_top_cut_z())
    )
    for pg in ([fl_trim] if fl_trim.geom_type == "Polygon" else fl_trim.geoms):
        ax2.add_patch(
            MplPolygon(
                np.array(pg.exterior.coords),
                closed=True,
                facecolor=HUB_COLOR,
                edgecolor="black",
                lw=0.8,
            )
        )
    # gusset fin triangle
    (ay, az), (by, bz), (cy, cz) = params.fin_yz()
    ax2.add_patch(
        MplPolygon(
            [(ay, az), (by, bz), (cy, cz)],
            closed=True,
            facecolor=HUB_COLOR,
            edgecolor="black",
            lw=0.8,
        )
    )
    # collar side profile (shifted behind plate plane)
    yc = params.PEG_Y_SHIFT
    zc = params.collar_center_z()
    cr = params.COLLAR_D / 2
    ax2.add_patch(
        MplPolygon(
            [
                (yc - cr, zc - params.COLLAR_T / 2),
                (yc + cr, zc - params.COLLAR_T / 2),
                (yc + cr, zc + params.COLLAR_T / 2 - params.COLLAR_TOP_CHAMFER),
                (yc + cr - params.COLLAR_TOP_CHAMFER, zc + params.COLLAR_T / 2),
                (yc - cr + params.COLLAR_TOP_CHAMFER, zc + params.COLLAR_T / 2),
                (yc - cr, zc + params.COLLAR_T / 2 - params.COLLAR_TOP_CHAMFER),
            ],
            closed=True,
            facecolor=HUB_COLOR,
            edgecolor="black",
            lw=0.8,
        )
    )
    # peg side profile (not split in side projection)
    peg_d = parts["peg_d"]
    mat = parts["material"]
    barb_delta = params.material(mat).barb_delta
    z_peg_root = zc - params.COLLAR_T / 2
    z_tip = z_peg_root - params.PEG_LEN
    r = peg_d / 2
    peg_pts = [
        (yc - r, z_peg_root),
        (yc + r, z_peg_root),
        (yc + r, z_tip + params.PEG_BARB_RAMP),
        (yc - r, z_tip + params.PEG_BARB_RAMP),
    ]
    ax2.add_patch(MplPolygon(peg_pts, closed=True, facecolor=HUB_COLOR, edgecolor="black", lw=0.8))
    ax2.add_patch(
        MplPolygon(
            [
                (yc - r, z_tip + params.PEG_BARB_RAMP),
                (yc + r, z_tip + params.PEG_BARB_RAMP),
                (yc + r - params.PEG_TIP_LEAD, z_tip),
                (yc - (r - params.PEG_TIP_LEAD), z_tip),
            ],
            closed=True,
            facecolor=HUB_COLOR,
            edgecolor="black",
            lw=0.8,
        )
    )
    # annotations
    ax2.axhline(zc - params.COLLAR_T / 2, color="0.5", lw=0.6, ls=":")
    ax2.text(0.3, zc - params.COLLAR_T / 2 - 1.4, "base top (seated)", fontsize=7, color="0.35")
    ax2.axvline(yc, color="0.5", lw=0.6, ls=":")
    ax2.text(0.4, h * 0.75, f"lean {th:.0f}°", fontsize=9)
    ax2.annotate(
        f"peg Ø{peg_d:.1f} × {params.PEG_LEN:.1f} split [{mat}]",
        xy=(yc + r, (z_peg_root + z_tip) / 2),
        xytext=(yc + cr + 4.0, z_tip + 1.0),
        fontsize=8,
        arrowprops=dict(arrowstyle="-", color="0.3", lw=0.7),
    )
    ax2.annotate(
        f"collar Ø{params.COLLAR_D:.1f}×{params.COLLAR_T:.1f}",
        xy=(yc, zc - 0.2),
        xytext=(yc - cr - 7.5, zc - 5.5),
        fontsize=8,
        arrowprops=dict(arrowstyle="-", color="0.3", lw=0.7),
    )
    ax2.annotate(
        f"flange {params.FLANGE_W:.0f}×{params.FLANGE_H:.0f}×{params.FLANGE_T:.1f}\n"
        "(glued to plate back;\ntop trimmed horizontal)",
        xy=params.rotate_seated(t / 2 + params.FLANGE_T, params.FLANGE_H * 0.55),
        xytext=(params.FLANGE_T + 5.0, params.FLANGE_H * 0.55),
        fontsize=8,
        arrowprops=dict(arrowstyle="-", color="0.3", lw=0.7),
    )
    ax2.annotate(
        f"plate t={t:.1f}",
        xy=params.rotate_seated(-t / 2, h * 0.42),
        xytext=(-17, h * 0.42),
        fontsize=8,
        arrowprops=dict(arrowstyle="-", color="0.3", lw=0.7),
    )
    ax2.set_xlim(-18, 22)
    ax2.set_ylim(z_tip - 5, h + 4)
    ax2.set_title(
        f"Side view (seated) [{mat}] — hub glued to leaned plate back, peg Ø{peg_d:.1f} (barb Ø{peg_d + 2 * barb_delta:.2f})",
        fontsize=10,
    )

    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


# --------------------------------------------------------------- build -----
OBSOLETE_MATERIAL_FILES = (
    "title_carrier.stl",
    "name_carrier.stl",
)

LEGACY_DIST_FILES = (
    "plate.stl",
    "test_plate.stl",
    "plug_hub.stl",
    "title.stl",
    "name.stl",
    "peg_gauge.stl",
    "plate_seated.step",
    "plug_hub.step",
    "nameplate_assembled.step",
    "preview_nameplate.png",
    "preview_parts.png",
    "preview_dimensions.png",
)


def build_all():
    parts = {}
    parts["plate_seated"] = nameplate.build_plate_seated()
    parts["plate_print"] = nameplate.build_plate_print()
    parts["tiles_seated"] = nameplate.build_tiles_seated()
    parts["tiles_print"] = nameplate.build_tiles_print()
    parts["tile_pieces_print"] = nameplate.tile_piece_shapes_print()
    parts["test_plate_print"] = nameplate.build_test_plate_print()
    layout = nameplate.text_layout()
    parts["layout"] = layout
    parts["letters_layout_bed"] = {
        "title": affinity.translate(layout["title"], yoff=-params.PLATE_H / 2.0),
        "name": affinity.translate(layout["name"], yoff=-params.PLATE_H / 2.0),
    }
    parts["materials"] = {}
    for mat in params.MATERIAL_ORDER:
        prof = params.material(mat)
        parts["materials"][mat] = {
            "hub_seated": nameplate.build_hub_seated(prof.peg_d, prof.barb_delta),
            "hub_print": nameplate.build_hub_print(prof.peg_d, prof.barb_delta),
            "gauge": gauge.build_gauge(prof.barb_delta),
        }
    return parts


def material_view(parts: dict, mat: str) -> dict:
    """Shared parts + material-specific hub/gauge, for previews and checks."""
    prof = params.material(mat)
    view = dict(parts)
    view.update(parts["materials"][mat])
    view["material"] = mat
    view["peg_d"] = prof.peg_d
    view["barb_delta"] = prof.barb_delta
    return view


# ------------------------------------------------------------- 3MF --------
# Bambu Studio project profiles per material: machine + process + filaments.
BAMBU_PROFILES = {
    "PETG": ROOT / "profiles" / "bambu_profile_PETG.json",
    "ABS": ROOT / "profiles" / "bambu_profile_ABS.json",
}
BAMBU_APPLICATION = "BambuStudio-02.09.02.65"
BAMBU_TITLE = f"Baiqi nameplate {params.DESIGN_VERSION} print set"
BAMBU_BUILD_DATE = "2026-12-26"
BAMBU_UUID_NS = uuid.UUID("8f2a8e6e-4f1c-5b36-9d3a-1c6a0e6f2b47")
PLATE_NAMES = (
    "Plate base",
    "Title tile",
    "Name tile",
    "Plug hub",
    "All parts (one plate)",
)
ALL_PLATE_GAP = 18.0  # mm clear between object footprints on the combined plate (room for brims)
# Per-object brims in the 3MF (mm), matching the README material table.
PLATE_BRIM_MM = {
    "PETG": {"plate": 5, "letters": 4, "hub": 6},
    "ABS": {"plate": 6, "letters": 5, "hub": 10},
}


def _all_plate_placements(parts: dict, mat: str) -> dict[str, tuple[float, float]]:
    """Centre offsets (relative to bed centre) for the all-parts plate.

    Compact 2x2 layout: plate + title tile on top, name tile + hub on
    bottom, with ALL_PLATE_GAP mm between footprints and the whole group
    centred on the bed. Leaves the old top-right prime-tower corner clear
    (prime tower is disabled in the single-material profiles).
    """
    hub_print = parts["materials"][mat]["hub_print"]
    sizes = {
        "plate": xy_size(parts["plate_print"]),
        "title_tile": xy_size(parts["tiles_print"]["title"]),
        "name_tile": xy_size(parts["tiles_print"]["name"]),
        "plug_hub": xy_size(hub_print),
    }
    gap = ALL_PLATE_GAP
    top_w = sizes["plate"][0] + gap + sizes["title_tile"][0]
    top_h = max(sizes["plate"][1], sizes["title_tile"][1])
    bot_w = sizes["name_tile"][0] + gap + sizes["plug_hub"][0]
    bot_h = max(sizes["name_tile"][1], sizes["plug_hub"][1])
    total_h = top_h + gap + bot_h
    y_top = total_h / 2.0 - top_h / 2.0
    y_bot = -total_h / 2.0 + bot_h / 2.0
    return {
        "plate": (-top_w / 2.0 + sizes["plate"][0] / 2.0, y_top),
        "title_tile": (top_w / 2.0 - sizes["title_tile"][0] / 2.0, y_top),
        "name_tile": (-bot_w / 2.0 + sizes["name_tile"][0] / 2.0, y_bot),
        "plug_hub": (bot_w / 2.0 - sizes["plug_hub"][0] / 2.0, y_bot),
    }


def _plate_specs(parts: dict, mat: str) -> list[PlateSpec]:
    """Plate groups (base, title tile, name tile, hub)."""
    mp = parts["materials"][mat]

    def settings(walls: int, brim_key: str, infill: str) -> dict:
        return {
            "wall_loops": str(walls),
            "brim_width": str(PLATE_BRIM_MM[mat][brim_key]),
            "sparse_infill_density": infill,
        }

    plates = [
        PlateSpec(
            PLATE_NAMES[0],
            [
                ObjectSpec(
                    "plate",
                    [
                        PartSpec(
                            "plate",
                            parts["plate_print"],
                            extruder=1,
                            color=BODY_COLOR,
                            offset=center_offset(parts["plate_print"]),
                        )
                    ],
                    settings=settings(3, "plate", "20%"),
                )
            ],
        )
    ]
    for key, pname in (("title", PLATE_NAMES[1]), ("name", PLATE_NAMES[2])):
        row_shape = parts["tiles_print"][key]
        row_offset = center_offset(row_shape)
        part_list = [
            PartSpec(
                f"{key}_tile_{i + 1}",
                piece_shape,
                extruder=1,
                color=TEXT_COLOR,
                offset=row_offset,
            )
            for i, piece_shape in enumerate(parts["tile_pieces_print"][key])
        ]
        plates.append(
            PlateSpec(
                pname,
                [
                    ObjectSpec(
                        f"{key}_tile",
                        part_list,
                        settings=settings(3, "letters", "100%"),
                    )
                ],
            )
        )
    plates.append(
        PlateSpec(
            PLATE_NAMES[3],
            [
                ObjectSpec(
                    "plug_hub",
                    [
                        PartSpec(
                            "plug_hub",
                            mp["hub_print"],
                            extruder=1,
                            color=HUB_COLOR,
                            offset=center_offset(mp["hub_print"]),
                        )
                    ],
                    settings=settings(4, "hub", "100%"),
                )
            ],
        )
    )

    # Plate 5: a duplicate copy of all four objects on one bed. Bambu objects
    # belong to one plate only, so the combined plate needs its own objects/
    # parts with unique ids and UUID seeds (display names repeat).
    placements = _all_plate_placements(parts, mat)
    combined_objects = []
    for plate in plates[:4]:
        for ob in plate.objects:
            dup_parts = [
                PartSpec(
                    name=part.name,
                    shape=part.shape,
                    extruder=part.extruder,
                    color=part.color,
                    offset=part.offset,
                    key=f"{part.key or part.name}__all",
                )
                for part in ob.parts
            ]
            combined_objects.append(
                ObjectSpec(
                    name=ob.name,
                    parts=dup_parts,
                    settings=dict(ob.settings),
                    placement=placements[ob.name],
                    key=f"{ob.key or ob.name}__all",
                )
            )
    plates.append(PlateSpec(PLATE_NAMES[4], combined_objects))
    return plates


def write_3mf(path: Path, parts: dict, mat: str) -> None:
    """Write the Baiqi 5-plate Bambu Studio project 3MF."""
    profile = json.loads(BAMBU_PROFILES[mat].read_text())
    layout = bambu3mf.write_project(
        path,
        plates=_plate_specs(parts, mat),
        profile=profile,
        title=BAMBU_TITLE,
        application=BAMBU_APPLICATION,
        uuid_namespace=BAMBU_UUID_NS,
        build_date=BAMBU_BUILD_DATE,
        source_file=path.name,
    )
    preview.render_plate_grid(
        layout["plates"],
        layout["bed_w"],
        layout["bed_h"],
        f"Baiqi nameplate {params.DESIGN_VERSION} print project [{mat}] — {len(layout['plates'])} plates, "
        f"{int(layout['bed_w'])} mm bed",
        path.parent / "preview_plates.png",
    )


def write_placement_guide(path: Path) -> None:
    """1:1 (mm) SVG of the plate, ink pockets, engraved contour and keyed tiles."""
    w, h = params.PLATE_W, params.PLATE_H
    bw = params.BORDER_W

    def ring_d(coords):
        pts = [f"{x + w / 2.0:.3f} {h - y:.3f}" for x, y in coords]
        return "M " + " L ".join(pts) + " Z"

    def geom_d(geom) -> str:
        parts = []
        for poly in _polygons(geom):
            parts.append(ring_d(poly.exterior.coords))
            parts.extend(ring_d(r.coords) for r in poly.interiors)
        return " ".join(parts)

    pocket_paths = []
    grooves_paths = []
    tile_paths = []
    for key in ("title", "name"):
        for geom in nameplate.contour_grooves()[key]:
            grooves_paths.append(
                f' <path d="{geom_d(geom)}" fill="#8a6a1f" fill-rule="evenodd" '
                f'stroke="none"/>'
            )
        for geom in nameplate.tile_pockets()[key]:
            pocket_paths.append(
                f' <path d="{geom_d(geom)}" fill="#e6e6de" fill-rule="evenodd" '
                f'stroke="#7a7a70" stroke-width="0.05"/>'
            )
        for tile in nameplate.letter_tiles()[key]:
            tile_paths.append(
                f' <path d="{geom_d(tile.ink)}" fill="#d8d8d8" fill-rule="evenodd" '
                f'stroke="#2f6fb0" stroke-width="0.08"/>'
            )
            kx, ky = tile.key_xy
            tile_paths.append(
                f' <circle cx="{kx + w / 2.0:.3f}" cy="{h - ky:.3f}" '
                f'r="{params.KEY_HOLE_D / 2.0:.3f}" fill="none" '
                f'stroke="#2f6fb0" stroke-width="0.06" stroke-dasharray="0.5 0.3"/>'
            )
    paths = tile_paths
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}mm" height="{h:g}mm" viewBox="0 0 {w:g} {h:g}">
 <rect x="0.05" y="0.05" width="{w - 0.1:g}" height="{h - 0.1:g}" fill="white" stroke="black" stroke-width="0.1"/>
 <rect x="{bw:g}" y="{bw:g}" width="{w - 2 * bw:g}" height="{h - 2 * bw:g}" fill="none" stroke="black" stroke-width="0.08"/>
{chr(10).join(grooves_paths)}
{chr(10).join(pocket_paths)}
{chr(10).join(paths)}
</svg>
"""
    path.write_text(svg)


def export_all(parts):
    DIST.mkdir(exist_ok=True)
    for legacy in LEGACY_DIST_FILES:
        (DIST / legacy).unlink(missing_ok=True)
    tol = dict(tolerance=0.02, angular_tolerance=0.2)
    files: dict[str, dict[str, Path]] = {}

    for mat in params.MATERIAL_ORDER:
        outdir = DIST / mat
        outdir.mkdir(parents=True, exist_ok=True)
        mp = parts["materials"][mat]
        for obsolete in OBSOLETE_MATERIAL_FILES:
            (outdir / obsolete).unlink(missing_ok=True)
        shapes = {
            "plate.stl": parts["plate_print"],
            "test_plate.stl": parts["test_plate_print"],
            "plug_hub.stl": mp["hub_print"],
            "title.stl": parts["tiles_print"]["title"],
            "name.stl": parts["tiles_print"]["name"],
            "peg_gauge.stl": mp["gauge"],
        }
        mat_files = {}
        for name, shape in shapes.items():
            path = outdir / name
            ok = b.export_stl(shape, path, **tol)
            if not ok:
                raise RuntimeError(f"STL export failed: {mat}/{name}")
            mat_files[name] = path

        assembled = b.Compound(
            children=[
                parts["plate_seated"],
                parts["tiles_seated"]["title"],
                parts["tiles_seated"]["name"],
                mp["hub_seated"],
            ]
        )
        b.export_step(parts["plate_seated"], outdir / "plate_seated.step")
        b.export_step(mp["hub_seated"], outdir / "plug_hub.step")
        b.export_step(assembled, outdir / "nameplate_assembled.step")
        write_3mf(outdir / "nameplate_print.3mf", parts, mat)
        write_placement_guide(outdir / "letter_placement_guide.svg")
        files[mat] = mat_files
    return files


def report(parts, files):
    font = params.font()
    print(f"font: {font.path} [index {font.index}]")
    for mat in params.MATERIAL_ORDER:
        prof = params.material(mat)
        print(
            f"[{mat}] peg Ø{prof.peg_d:.2f} shaft, barb Ø{prof.peg_d + 2 * prof.barb_delta:.2f}, "
            f"slot {params.PEG_GAP:.1f}"
        )
        for name in (
            "plate.stl",
            "test_plate.stl",
            "plug_hub.stl",
            "title.stl",
            "name.stl",
            "peg_gauge.stl",
        ):
            p = files[mat][name]
            print(f"  dist/{mat}/{name:15s} {p.stat().st_size / 1024:7.1f} KiB")
        p3 = DIST / mat / "nameplate_print.3mf"
        print(f"  dist/{mat}/nameplate_print.3mf {p3.stat().st_size / 1024:7.1f} KiB")
        mp = parts["materials"][mat]
        for label, shape in (
            ("plate", parts["plate_seated"]),
            ("hub", mp["hub_seated"]),
            ("gauge", mp["gauge"]),
        ):
            bb = shape.bounding_box()
            print(
                f"  {label}: solids={len(shape.solids())} valid={shape.is_valid} vol={shape.volume:.0f} mm³ "
                f"bbox=({bb.size.X:.1f}, {bb.size.Y:.1f}, {bb.size.Z:.1f})"
            )
    tiles = nameplate.letter_tiles()
    print(
        f"text: title h={params.TITLE_GLYPH_H} name h={params.NAME_GLYPH_H} "
        f"ink-only keyed letter tiles "
        f"({len(tiles['title'])} title + {len(tiles['name'])} name; "
        f"{params.TILE_BACKING_T:.1f} mm hidden seat, {params.LETTER_RELIEF:.1f} mm relief, "
        f"total {params.TILE_T:.1f} mm) in {params.TILE_POCKET_DEPTH:.1f} mm ink pockets "
        f"(+{params.TILE_CLEARANCE:.2f} clearance), "
        f"{params.CONTOUR_GROOVE_W:.1f}×{params.CONTOUR_GROOVE_D:.1f} mm engraved contour on plate, "
        f"hidden Ø{params.KEY_BOSS_D:.1f} key bosses, rim {params.BORDER_H} tall"
    )
    print(f"seat height (plate front-bottom corner above base): {params.seat_height():.2f} mm")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-previews", action="store_true")
    args = ap.parse_args()

    parts = build_all()
    files = export_all(parts)
    report(parts, files)

    if not args.no_previews:
        for mat in params.MATERIAL_ORDER:
            view = material_view(parts, mat)
            outdir = DIST / mat
            for colorway, (label, body_color, hub_color, text_color) in COLORWAYS.items():
                front_shapes = [
                    (view["plate_seated"], body_color),
                    (view["tiles_seated"]["title"], text_color),
                    (view["tiles_seated"]["name"], text_color),
                    (view["hub_seated"], hub_color),
                ]
                back_shapes = [
                    (view["plate_seated"], body_color),
                    (view["hub_seated"], hub_color),
                ]
                preview_nameplate(
                    front_shapes,
                    back_shapes,
                    outdir / f"preview_{colorway}.png",
                    mat,
                    view["peg_d"],
                    colorway_label=label,
                )
            # Keep the historical generic preview as the gold/red primary.
            (outdir / "preview_nameplate.png").write_bytes(
                (outdir / "preview_gold_plate_red_letters.png").read_bytes()
            )
            preview_parts(view, outdir / "preview_parts.png")
            preview_dimensions(view, outdir / "preview_dimensions.png")
        print(
            "previews: dist/<PETG|ABS>/preview_nameplate.png, "
            "preview_gold_plate_red_letters.png, preview_red_plate_gold_letters.png, "
            "preview_parts.png, preview_dimensions.png, preview_plates.png"
        )


if __name__ == "__main__":
    main()
