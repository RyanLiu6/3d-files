"""Build the 250 mm Fate Gae Bolg print set: STLs, Bambu 3MF, previews."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.patches import Rectangle
from shapely.geometry import MultiPoint

from printkit import bambu3mf, mesh, preview

from . import painting_guide, params, source

PROJECT_TITLE = "Gae Bolg (Fate) 250 mm print set (faithful + heroic head)"
APPLICATION = "BambuStudio-02.09.02.65"
UUID_NAMESPACE = uuid.UUID("a3f2c1e4-6b7d-4f90-9c1a-2d3e4f5a6b7c")
BUILD_DATE = "2026-12-29"
PROJECT_FILENAME = params.PROJECT_FILES[0][1]

_CRIMSON = params.RENDER_COLOR
_HEROIC = (0.85, 0.50, 0.06)  # amber preview distinguishes the heroic head
_SHARED = (0.42, 0.46, 0.50)  # grey preview for the shared body on plate maps


def _part_color(name: str):
    part = params.PART_BY_NAME[name]
    if part.variant == "heroic":
        return _HEROIC
    if part.name in params.HEROIC_NAMES:
        return _HEROIC
    if name.startswith(("04_", "05_", "06_", "07_", "08_", "09_", "10_", "11_")):
        return _SHARED
    return _CRIMSON


def load_profile(profile_path: Path | None = None) -> dict:
    return json.loads((profile_path or params.PROFILE_PETG).read_text())


# ---------------------------------------------------------------- layout ---
def layout_placements(names) -> dict[str, tuple[float, float]]:
    """Place a plate's parts in rows of their ``Part.row``, centred on bed."""
    rows: dict[int, list[str]] = {}
    for n in names:
        rows.setdefault(params.PART_BY_NAME[n].row, []).append(n)
    keys = sorted(rows)
    heights = [
        max(source.print_extent(params.PART_BY_NAME[n])[1] for n in rows[k])
        for k in keys
    ]
    total = sum(heights) + params.FOOTPRINT_GAP_MM * (len(keys) - 1)
    y = total / 2.0
    out: dict[str, tuple[float, float]] = {}
    for k, row_h in zip(keys, heights):
        names_row = rows[k]
        widths = [source.print_extent(params.PART_BY_NAME[n])[0] for n in names_row]
        row_w = sum(widths) + params.FOOTPRINT_GAP_MM * (len(names_row) - 1)
        x = -row_w / 2.0
        yc = y - row_h / 2.0
        for n, w in zip(names_row, widths):
            out[n] = (x + w / 2.0, yc)
            x += w + params.FOOTPRINT_GAP_MM
        y -= row_h + params.FOOTPRINT_GAP_MM
    return out


def brim_boxes(names, placements) -> dict[str, tuple[float, float, float, float]]:
    """Brim extents (x0, y0, x1, y1) in bed-centre coordinates."""
    out = {}
    b = params.BRIM_WIDTH_MM
    for n in names:
        sx, sy, _ = source.print_extent(params.PART_BY_NAME[n])
        cx, cy = placements[n]
        out[n] = (cx - sx / 2.0 - b, cy - sy / 2.0 - b, cx + sx / 2.0 + b, cy + sy / 2.0 + b)
    return out


# ------------------------------------------------------------------ build ---
def build_part_meshes() -> dict[str, mesh.TriMesh]:
    meshes = {}
    for p in params.ALL_PRINT_PARTS:
        V, T = source.print_mesh(p)
        Vc, Tc = mesh.decimate(V, T, params.PREVIEW_CELL_PLATE_MM)
        meshes[p.name] = mesh.TriMesh(V, T, coarse=(Vc, Tc))
    return meshes


def write_stls(meshes: dict[str, mesh.TriMesh], folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for p in params.ALL_PRINT_PARTS:
        t = meshes[p.name]
        path = folder / f"{p.name}.stl"
        header = (
            f"Gae Bolg {params.TARGET_LENGTH_MM:.0f}mm {p.name} "
            f"src {params.SOURCE_TITLE} by {params.SOURCE_DESIGNER}"
        )
        mesh.write_stl(path, t.V, t.T, header)
        written.append(path)
    return written


def plate_specs(meshes: dict[str, mesh.TriMesh]) -> tuple[list[bambu3mf.PlateSpec], dict]:
    specs = []
    plate_layouts = {}
    for pi, (plate_name, names) in enumerate(params.PLATES):
        placements = layout_placements(names)
        plate_layouts[plate_name] = placements
        objs = [
            bambu3mf.ObjectSpec(
                name=n,
                parts=[
                    bambu3mf.PartSpec(
                        n, meshes[n], extruder=1, color=_CRIMSON, key=f"p{pi + 1}-{n}"
                    )
                ],
                placement=placements[n],
                key=f"p{pi + 1}-{n}",
            )
            for n in names
        ]
        specs.append(bambu3mf.PlateSpec(name=plate_name, objects=objs))
    return specs, plate_layouts


def write_project(
    meshes: dict[str, mesh.TriMesh],
    outdir: Path,
    tag: str,
    filename: str,
    profile_path: Path,
) -> dict:
    specs, plate_layouts = plate_specs(meshes)
    out = outdir / filename
    layout = bambu3mf.write_project(
        out,
        plates=specs,
        profile=load_profile(profile_path),
        title=PROJECT_TITLE,
        application=APPLICATION,
        uuid_namespace=UUID_NAMESPACE,
        build_date=BUILD_DATE,
        source_file=filename,
    )
    return {"tag": tag, "layout": layout, "plate_layouts": plate_layouts, "path": out}


# --------------------------------------------------------------- previews ---
def _outline(P: np.ndarray) -> np.ndarray:
    hull = MultiPoint(P).convex_hull
    return np.asarray(hull.exterior.coords)


def preview_plates(plate_layouts: dict, profile: dict, out_path: Path) -> None:
    bed_w, bed_h = bambu3mf.bed_size(profile)
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 6.0), dpi=140)
    for ax, (plate_name, names) in zip(axes, params.PLATES):
        ax.add_patch(
            Rectangle((0, 0), bed_w, bed_h, fill=False, edgecolor="0.35", lw=1.2)
        )
        ax.add_patch(
            Rectangle(
                (5, 5),
                bed_w - 10,
                bed_h - 10,
                fill=False,
                edgecolor="0.75",
                lw=0.7,
                ls=":",
            )
        )
        placements = plate_layouts[plate_name]
        brims = brim_boxes(names, placements)
        for n in names:
            V, _ = mesh.decimate(*source.print_mesh(params.PART_BY_NAME[n]), 0.10)
            cx, cy = placements[n]
            P = V[:, :2] + np.array([bed_w / 2 + cx, bed_h / 2 + cy])
            col = _part_color(n)
            ax.add_patch(
                MplPolygon(
                    _outline(P),
                    closed=True,
                    facecolor=(*col, 0.78),
                    edgecolor="0.25",
                    lw=0.4,
                )
            )
            x0, y0, x1, y1 = brims[n]
            ax.add_patch(
                Rectangle(
                    (x0 + bed_w / 2, y0 + bed_h / 2),
                    x1 - x0,
                    y1 - y0,
                    fill=False,
                    edgecolor=(*col, 0.45),
                    lw=0.7,
                    ls="--",
                )
            )
            ax.annotate(
                n.split("_")[0],
                (bed_w / 2 + cx, bed_h / 2 + cy + (y1 - y0) / 2),
                ha="center",
                va="bottom",
                fontsize=5.2,
                color="0.15",
            )
        ax.set_xlim(-4, bed_w + 4)
        ax.set_ylim(-4, bed_h + 4)
        ax.set_aspect("equal")
        ax.set_title(f"{plate_name} — {len(names)} objects", fontsize=10)
        ax.set_xlabel("bed x (mm)", fontsize=7)
        ax.tick_params(labelsize=6)
    fig.suptitle(
        "Gae Bolg 250 mm — plate layout (bed 256×256 mm, brim 5 mm outer_only dashed, "
        "≥4 mm clear between brims)\ncrimson = faithful head 01–03 · amber = heroic head 01h–03h · "
        "grey = shared body 04–11; labels 01–11 = tip→tail",
        fontsize=10.5,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path)
    plt.close(fig)


def preview_parts(out_path: Path) -> None:
    fig, axes = plt.subplots(3, 5, figsize=(16.5, 11.8), dpi=140)
    for ax, p in zip(axes.flat, params.ALL_PRINT_PARTS):
        V, T = source.print_mesh(p)
        Vc, Tc = mesh.decimate(V, T, params.PREVIEW_CELL_PART_MM)
        col = _HEROIC if p.variant == "heroic" else _CRIMSON
        preview.render_scene(ax, [(mesh.TriMesh(Vc, Tc), col)], elev=24, azim=-62)
        sx, sy, h = source.print_extent(p)
        variant = " · heroic" if p.variant == "heroic" else ""
        ax.set_title(f"{p.name}{variant}\n{h:.2f} mm tall · {sx:.2f}×{sy:.2f} mm footprint", fontsize=7.4)
    for ax in axes.flat[len(params.ALL_PRINT_PARTS):]:
        ax.axis("off")
    info = axes.flat[len(params.ALL_PRINT_PARTS)]
    info.axis("off")
    lines = [
        "Gae Bolg (Fate) — 250 mm print set",
        "",
        "Source: " + params.SOURCE_TITLE,
        "Designer: " + params.SOURCE_DESIGNER,
        f"Scale: 1:1 → 250 mm (×{params.SCALE:.5f})",
        "",
        "Two head variants (same 250 mm spear):",
        "  01–03     faithful (blade 6.44 mm wide)",
        f"  01h–03h   heroic ×{params.HEROIC_HEAD_FACTOR:g} radial ({params.HEROIC_BLADE_WIDTH_MM:.2f} mm),",
        "            bore Ø1.21 unchanged, same lengths",
        "Body 04–11 is shared. Print both heads on",
        "plate 1/2 and pick one after printing.",
        "",
        "All parts print upright (z = spear axis):",
        "z=0 base faces the next-larger-diameter",
        "part; parts 02–11 are flipped 180° in",
        "the assembly, 01 stays upright.",
        "",
        "Projects (both 3MFs have all 3 plates):",
        "  gae_bolg_print.3mf        X2D 0.4 mm nozzle,",
        "                            0.08 mm layers, 0.42 lines, 2 walls",
        "  gae_bolg_print_0.2mm.3mf  X2D 0.2 mm nozzle (max detail),",
        "                            0.06 mm layers, 0.22 lines, 4 walls",
        "PETG Matte, 100% Rectilinear infill, Arachne,",
        "5 mm outer brim, no supports.",
        "",
        f"Bore: Ø{params.BORE_MM:.2f} mm coaxial (source Ø10.48 × scale);",
        "1.2 mm rod with light ream, or 1.0 mm wire + glue.",
    ]
    info.text(0.0, 0.98, "\n".join(lines), va="top", ha="left", fontsize=8.2, family="monospace")
    fig.suptitle(
        "Gae Bolg parts — faithful 01–11 (crimson) + heroic head 01h–03h (amber)",
        fontsize=12,
    )
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def _frame_for(part: params.Part) -> params.Part | None:
    if part.variant == "heroic":
        return params.PART_BY_NAME[part.name.replace("h_", "_")]
    return None


def _assembled_tri_subset(source_names, y0: float, y1: float):
    """Full-res assembled triangles of the given parts within [y0, y1]."""
    Vs = []
    Ts = []
    offset = 0
    for name in source_names:
        part = params.PART_BY_NAME[name]
        V, T = source.assembled_mesh(part, _frame_for(part))
        tri_y = V[:, 2][T]
        keep = (tri_y.max(axis=1) >= y0) & (tri_y.min(axis=1) <= y1)
        Tk = T[keep]
        used = np.unique(Tk)
        remap = np.full(len(V), -1, dtype=np.int64)
        remap[used] = np.arange(len(used))
        Vs.append(V[used])
        Ts.append(remap[Tk] + offset)
        offset += len(used)
    return np.concatenate(Vs), np.concatenate(Ts)


def _assemble_full(heroic: bool):
    """Coarse assembled meshes for the whole spear, faithful or heroic head."""
    names = params.HEROIC_NAMES if heroic else tuple(p.name for p in params.PARTS[:3])
    body = tuple(p.name for p in params.PARTS[3:])
    color = _HEROIC if heroic else _CRIMSON
    out = []
    for name in names + body:
        part = params.PART_BY_NAME[name]
        V, T = source.assembled_mesh(part, _frame_for(part))
        Vc, Tc = mesh.decimate(V, T, 0.22)
        out.append((mesh.TriMesh(Vc, Tc), color if name in names else _CRIMSON))
    return out


def _head_silhouette(heroic: bool):
    names = params.HEROIC_NAMES if heroic else tuple(p.name for p in params.PARTS[:3])
    V, T = _assembled_tri_subset(names, 195.0, 250.5)
    ys = np.linspace(V[:, 2].min() + 0.05, V[:, 2].max() - 0.05, 140)
    widths = []
    for y in ys:
        d = V[:, 2] - y
        ls = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            a, b = T[:, i], T[:, j]
            da, db = d[a], d[b]
            m = (da * db) < 0
            if m.any():
                t = da[m] / (da[m] - db[m])
                P = V[a[m]] + t[:, None] * (V[b[m]] - V[a[m]])
                ls.append(np.hypot(P[:, 0], P[:, 1]))
        widths.append(float(np.concatenate(ls).max()) if ls else 0.0)
    return ys, np.array(widths)


def _equalize_scene_limits(axes) -> None:
    """Give panels identical projected limits so rendered objects share a scale."""
    x0 = min(float(a.get_xlim()[0]) for a in axes)
    x1 = max(float(a.get_xlim()[1]) for a in axes)
    y0 = min(float(a.get_ylim()[0]) for a in axes)
    y1 = max(float(a.get_ylim()[1]) for a in axes)
    for a in axes:
        a.set_xlim(x0, x1)
        a.set_ylim(y0, y1)


def preview_assembled(out_path: Path) -> None:
    fig = plt.figure(figsize=(15.0, 14.5), dpi=140)
    gs = fig.add_gridspec(3, 2, height_ratios=[1.15, 1.0, 0.85], hspace=0.28)

    # Top row: full assembled spear — faithful vs heroic, same 250.0 mm length.
    top_axes = []
    for col, heroic in enumerate((False, True)):
        ax = fig.add_subplot(gs[0, col])
        top_axes.append(ax)
        preview.render_scene(ax, _assemble_full(heroic), elev=6, azim=-70, max_edge=8.0)
        if heroic:
            bw = source.print_extent(params.PART_BY_NAME["02h_barbed_blade"])[1]
            cd = 2.0 * float(np.hypot(*source.print_mesh(params.PART_BY_NAME["03h_collar_tube"])[0][:, :2].T).max())
            title = (
                f"HEROIC HEAD — 250.0 mm overall (×{params.HEROIC_HEAD_FACTOR:g} radial)\n"
                f"blade {bw:.2f} mm wide · collar Ø{cd:.2f} mm"
            )
        else:
            title = (
                f"FAITHFUL HEAD — 250.0 mm overall\n"
                f"blade {params.BLADE_WIDTH_MM:.2f} mm wide · collar Ø{params.COLLAR_D_MM:.2f} mm · "
                "original 1:1 proportions"
            )
        ax.set_title(title, fontsize=9.5, color=_HEROIC if heroic else _CRIMSON, fontweight="bold")
    _equalize_scene_limits(top_axes)

    # Middle row: full-resolution head closeups, forced to the same scale.
    head_axes = []
    for col, heroic in enumerate((False, True)):
        ax = fig.add_subplot(gs[1, col])
        head_axes.append(ax)
        names = params.HEROIC_NAMES if heroic else tuple(p.name for p in params.PARTS[:3])
        V, T = _assembled_tri_subset(names, 195.0, 250.5)
        preview.render_scene(
            ax,
            [(mesh.TriMesh(V, T), _HEROIC if heroic else _CRIMSON)],
            elev=8,
            azim=178,
            max_edge=8.0,
        )
        if heroic:
            title = (
                f"Heroic head (01h–03h, full mesh, SAME scale as left): blade "
                f"{params.HEROIC_BLADE_WIDTH_MM:.2f} mm, collar Ø{params.HEROIC_COLLAR_D_MM:.2f} mm; "
                f"engraving {params.HEROIC_GROOVE_DEPTH_MM:.3f} mm deep, 3 barb tiers"
            )
        else:
            title = (
                f"Faithful head (01–03, full mesh): blade {params.BLADE_WIDTH_MM:.2f} mm, "
                f"collar Ø{params.COLLAR_D_MM:.2f} mm; engraving {params.GROOVE_DEPTH_MM:.3f} mm deep; "
                "3 barb tiers"
            )
        ax.set_title(title, fontsize=8.4)
    _equalize_scene_limits(head_axes)

    # Bottom left: overlay outlines at the same scale — identical length, larger heroic radii.
    ax = fig.add_subplot(gs[2, 0])
    max_half = 0.0
    for heroic, color in ((False, _CRIMSON), (True, _HEROIC)):
        ys, ws = _head_silhouette(heroic)
        max_half = max(max_half, float(ws.max()))
        ax.fill_between(ys, -ws, ws, color=color, alpha=0.22)
        ax.plot(ys, ws, color=color, lw=1.5)
        ax.plot(ys, -ws, color=color, lw=1.5)
    ax.set_xlim(252, 189)
    ax.set_ylim(-(max_half + 0.45), max_half + 0.45)
    ax.set_aspect("equal")
    ax.set_xlabel("assembled position from tail (mm), tip at left", fontsize=8)
    ax.set_ylabel("half-width (mm from axis)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(alpha=0.25, lw=0.5)
    pct = 100.0 * (params.HEROIC_BLADE_WIDTH_MM / params.BLADE_WIDTH_MM - 1.0)
    ax.set_title(
        f"Head outline overlay at same scale — crimson = faithful (blade {params.BLADE_WIDTH_MM:.2f} mm), "
        f"amber = heroic (blade {params.HEROIC_BLADE_WIDTH_MM:.2f} mm, +{pct:.0f}% width)\n"
        f"Radial ×{params.HEROIC_HEAD_FACTOR:g} about bore: wider barbs/collar, identical 59.33 mm head "
        "length and 250.0 mm spear length; bore Ø1.21 unchanged",
        fontsize=8.0,
    )

    # Bottom right: shared body detail (full mesh collar + shaft 1/2 ridge joint).
    ax = fig.add_subplot(gs[2, 1])
    V, T = _assembled_tri_subset(("03_collar_tube", "04_shaft_1", "05_shaft_2"), 164.0, 196.0)
    Vh = V.copy()
    Vh[:, 0] = V[:, 2]  # lay the crop horizontal to fill the wide panel
    Vh[:, 2] = -V[:, 0]
    preview.render_scene(ax, [(mesh.TriMesh(Vh, T), _CRIMSON)], elev=14, azim=-58, max_edge=8.0)
    ax.set_title(
        "Shared body 04–11 — collar + shaft 1/2 joint (full mesh; same for both heads); "
        f"ridge relief {params.RIDGE_RELIEF_MM:.3f} mm",
        fontsize=8.4,
    )
    fig.suptitle(
        "Gae Bolg 250 mm — faithful head 01–03 vs heroic head 01h–03h "
        f"(×{params.HEROIC_HEAD_FACTOR:g} radial; both use shared body 04–11)",
        fontsize=13,
        fontweight="bold",
    )
    fig.subplots_adjust(left=0.04, right=0.97, top=0.94, bottom=0.04, hspace=0.30)
    fig.savefig(out_path)
    plt.close(fig)


# ------------------------------------------------------------------- main ---
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-previews", action="store_true")
    args = parser.parse_args(argv)

    outdir = params.DIST / "PETG"
    meshes = build_part_meshes()
    stls = write_stls(meshes, outdir)
    infos = [
        write_project(meshes, outdir, tag, filename, profile)
        for tag, filename, profile in params.PROJECT_FILES
    ]
    tris = sum(len(t.T) for t in meshes.values())
    vol = sum(source.print_volume(p) for p in params.PARTS)
    vol_all = sum(source.print_volume(p) for p in params.ALL_PRINT_PARTS)
    names = ", ".join(info["path"].name for info in infos)
    print(
        f"wrote {len(stls)} STLs + {names} to {outdir.relative_to(params.ROOT.parents[2])} "
        f"({tris} triangles, faithful {vol:.1f} mm³ + with both heads {vol_all:.1f} mm³, scale {params.SCALE:.5f})"
    )
    if not args.no_previews:
        info = infos[0]
        profile = load_profile(params.PROJECT_FILES[0][2])
        preview_plates(info["plate_layouts"], profile, outdir / "preview_plates.png")
        preview_parts(outdir / "preview_parts.png")
        preview_assembled(outdir / "preview_assembled.png")
        painting_guide.render(outdir / "painting_mask_guide.png")
        print("previews: preview_plates.png, preview_parts.png, preview_assembled.png, painting_mask_guide.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
