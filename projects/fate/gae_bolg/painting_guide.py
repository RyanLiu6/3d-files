"""Render the test-fit, masking and painting guide for the Gae Bolg set."""

from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

from . import params, source

BG = "#f5f1eb"
INK = "#211d1a"
MUTED = "#5c554e"
CRIMSON = "#ad1f2b"
GUNMETAL = "#3f454e"
ORANGE = "#f08c00"
BLUE = "#1f6fbf"
GREEN = "#2d8a4e"
WASH = "#241a16"
HILITE = "#e5c49f"
PART_FILL = "#d8cbc1"


def _slice_profile(V: np.ndarray, T: np.ndarray, n: int = 70):
    """True side silhouette: max |radius| of each plane slice (axis = z)."""
    lo, hi = float(V[:, 2].min()), float(V[:, 2].max())
    zs = np.linspace(lo + 1e-4, hi - 1e-4, n)
    prof = []
    for z in zs:
        d = V[:, 2] - z
        pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            a, b = T[:, i], T[:, j]
            da, db = d[a], d[b]
            m = (da * db) < 0
            if m.any():
                t = da[m] / (da[m] - db[m])
                P = V[a[m]] + t[:, None] * (V[b[m]] - V[a[m]])
                pts.append(np.hypot(P[:, 0], P[:, 1]))
        prof.append(float(np.concatenate(pts).max()) if pts else 0.0)
    return zs, np.array(prof)


def _panel(fig, rect, title: str):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(
        FancyBboxPatch(
            (0.005, 0.005),
            0.99,
            0.99,
            boxstyle="round,pad=0,rounding_size=0.018",
            facecolor="white",
            edgecolor="#d8d0c6",
            lw=1.2,
        )
    )
    ax.text(0.022, 0.958, title, fontsize=12.5, fontweight="bold", color=INK, va="top")
    return ax


def _panel_testfit(ax):
    x_tip, x_tail = 0.04, 0.965
    yc = 0.69

    def xmap(axis_mm: float) -> float:
        return x_tip + (params.TARGET_LENGTH_MM - axis_mm) / params.TARGET_LENGTH_MM * (x_tail - x_tip)

    lat_scale = 0.105 / 3.2
    for p in params.PARTS:
        V, T = source.assembled_mesh(p)
        zs, prof = _slice_profile(V, T, n=60)
        xs = np.array([xmap(v) for v in zs])
        hw = prof * lat_scale
        top = np.column_stack([xs, yc + hw])
        bot = np.column_stack([xs[::-1], yc - hw[::-1]])
        ax.add_patch(
            Polygon(
                np.vstack([top, bot]),
                closed=True,
                facecolor=CRIMSON,
                edgecolor="#5e1016",
                lw=0.5,
                alpha=0.92,
            )
        )
        mid = xmap((float(zs[0]) + float(zs[-1])) / 2.0)
        ax.text(mid, 0.525, p.name.split("_")[0], ha="center", va="center", fontsize=7.8, color=INK)
    ax.plot([xmap(247.0), xmap(3.0)], [yc, yc], ls=(0, (4, 3)), lw=1.2, color=BLUE)
    ax.annotate(
        "1.2 mm steel rod, cut to 246 mm",
        xy=(xmap(125), yc),
        xytext=(0.54, 0.875),
        fontsize=9.2,
        color=BLUE,
        fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.2),
    )
    ax.text(0.04, 0.875, "tip 01", fontsize=8.5, color=MUTED)
    ax.text(0.925, 0.875, "tail 11", fontsize=8.5, color=MUTED)
    for j in source.joint_planes():
        x = xmap(j["y"])
        ax.plot([x, x], [yc - 0.03, yc + 0.03], color="white", lw=0.7, alpha=0.9)

    bullets = [
        "Slide the rod through each part separately first — no glue, no paint. Tight bore? hand-ream with a 1.2 mm drill bit or sand the rod lightly; never force.",
        "Mark/cut the rod at 246 mm; chamfer ends. Ends stop ~1.4 mm (tip) and ~0.9 mm (tail) inside the closed bore — don't bottom out.",
        "Stack all 11 loose parts on the rod: seams flat, 5 shaft helix ridges line up, barbed outline matches, collar flange even all round.",
        "Pick one head (faithful 01–03 or heroic 01h–03h). Dry-fit both heads off-rod, then re-test the chosen stack after paint before gluing.",
    ]
    ax.text(0.025, 0.385, "DRY-FIT CHECKLIST", fontsize=9.2, fontweight="bold", color=INK)
    y = 0.315
    for line in bullets:
        wrapped = textwrap.wrap(line, 148) or [line]
        ax.add_patch(Circle((0.035, y), 0.0115, facecolor=GREEN, edgecolor=GREEN))
        ax.text(0.035, y, "✓", ha="center", va="center", fontsize=7.2, color="white", fontweight="bold")
        for k, seg in enumerate(wrapped):
            ax.text(0.055, y + 0.012, seg, fontsize=9.2, color=INK, va="top")
            if k < len(wrapped) - 1:
                y -= 0.045
        y -= 0.070


def _panel_mask(ax):
    order = ["02_barbed_blade", "03_collar_tube", "04_shaft_1"]
    y_tops = [0.775, 0.545, 0.315]
    disp_h = 0.185
    cx = 0.20
    labels = ["02 barbed blade\n(or 02h)", "03 collar\n(or 03h)", "04 shaft\n(shared body)"]
    for name, y_top, lab in zip(order, y_tops, labels):
        p = params.PART_BY_NAME[name]
        V, T = source.print_mesh(p)
        zs, prof = _slice_profile(V, T, n=80)
        H = float(zs[-1] - zs[0])
        scale = disp_h / H
        ys = (y_top - disp_h) + (zs - zs[0]) * scale
        hw = prof * scale * 1.45
        xt = cx - hw
        poly = np.vstack(
            [
                np.column_stack([xt, ys]),
                np.column_stack([(cx + (cx - xt))[::-1], ys[::-1]]),
            ]
        )
        ax.add_patch(Polygon(poly, closed=True, facecolor=PART_FILL, edgecolor="#4e443c", lw=0.9, zorder=2))
        ax.plot([cx, cx], [y_top - disp_h, y_top], color=BLUE, lw=1.0, ls=(0, (3, 2)), zorder=3)
        wmax = float(hw.max()) * 1.12
        for yy in (y_top, y_top - disp_h):
            ax.add_patch(
                Rectangle(
                    (cx - wmax, yy - 0.007),
                    2 * wmax,
                    0.014,
                    facecolor=ORANGE,
                    edgecolor="#a85f00",
                    lw=0.6,
                    zorder=4,
                )
            )
            bore_w = max(0.007, 1.21 * scale * 1.45)
            ax.add_patch(
                Rectangle(
                    (cx - bore_w, yy - 0.012),
                    2 * bore_w,
                    0.024,
                    facecolor=BLUE,
                    edgecolor="#123f6d",
                    lw=0.5,
                    zorder=5,
                )
            )
        ax.text(0.31, y_top - disp_h / 2.0, lab, ha="left", va="center", fontsize=7.7, color=MUTED, linespacing=1.2)

    lx = 0.47
    text_w = 50
    # orange legend
    ly = 0.835
    ax.add_patch(Rectangle((lx, ly - 0.020), 0.034, 0.034, facecolor=ORANGE, edgecolor="#a85f00"))
    ax.text(lx + 0.048, ly, "MASK — flat butt-joint faces (orange)", fontsize=9.8, fontweight="bold", color=INK, va="center")
    body = (
        "All 10 joint planes, both faces = 20 faces: every open end of 01–11 "
        "(01 tip blade and 11 tail knob each have one open face). Painter's tape "
        "on the flat face only, trimmed flush to the rim. Don't wrap tape over "
        "barbs, grooves or ridges. Peel it before glue."
    )
    ax.text(
        lx + 0.048,
        ly - 0.040,
        textwrap.fill(body, text_w),
        fontsize=8.5,
        color=INK,
        va="top",
        linespacing=1.35,
    )
    ax.annotate(
        "",
        xy=(cx + 0.055, y_tops[0] + 0.002),
        xytext=(lx - 0.02, ly - 0.035),
        arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.4, connectionstyle="arc3,rad=-0.22"),
    )

    # blue legend
    ly2 = 0.575
    ax.add_patch(Rectangle((lx, ly2 - 0.020), 0.034, 0.034, facecolor=BLUE, edgecolor="#123f6d"))
    ax.text(lx + 0.048, ly2, "KEEP BORE OPEN — Ø1.21 mm (blue plugs)", fontsize=9.8, fontweight="bold", color=INK, va="center")
    body = (
        "Plug each bore end ~2 mm with a tape roll, paper or rod stub while "
        "painting. After the clear coat dries, run the 1.2 mm rod / 1.2 mm drill "
        "through to clear overspray before gluing."
    )
    ax.text(
        lx + 0.048,
        ly2 - 0.040,
        textwrap.fill(body, text_w),
        fontsize=8.5,
        color=INK,
        va="top",
        linespacing=1.35,
    )
    ax.annotate(
        "",
        xy=(cx + 0.006, y_tops[1] + 0.002),
        xytext=(lx - 0.02, ly2 - 0.035),
        arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.4, connectionstyle="arc3,rad=-0.15"),
    )

    # paint-everything-else legend
    ly3 = 0.335
    ax.add_patch(Circle((lx + 0.017, ly3), 0.018, facecolor="#f3e2d2", edgecolor="#8b6d55", lw=1.0))
    ax.text(lx + 0.048, ly3, "PAINT EVERYTHING ELSE — no mask", fontsize=9.8, fontweight="bold", color=INK, va="center")
    body = (
        "Blade faces, barb edges, engraving, collar, spiral ridge crests and "
        "valleys, tail knob. Do NOT sand blade faces, engraving or ridge crests. "
        "Heroic head 01h–03h follows the identical masking rules."
    )
    ax.text(
        lx + 0.048,
        ly3 - 0.040,
        textwrap.fill(body, text_w),
        fontsize=8.5,
        color=INK,
        va="top",
        linespacing=1.35,
    )

    ax.text(
        lx,
        0.125,
        textwrap.fill(
            "Rule: paint and glue never share a face. If a masked face gets painted, sand it back "
            "to bare PETG before gluing — one coat opens a visible gap at 250 mm scale.",
            text_w + 8,
        ),
        fontsize=8.3,
        color=MUTED,
        va="top",
        style="italic",
        linespacing=1.35,
    )


def _panel_paint(ax):
    spec = [
        ("01–02 blade", ["01_tip_blade", "02_barbed_blade"], CRIMSON),
        ("03", ["03_collar_tube"], GUNMETAL),
        ("04–09 shafts", list(params.SHAFT_NAMES), CRIMSON),
        ("10", ["10_taper"], CRIMSON),
        ("11", ["11_tail_knob"], GUNMETAL),
    ]
    heights = [sum(source.print_extent(params.PART_BY_NAME[n])[2] for n in names) for _, names, _ in spec]
    x0, x1 = 0.05, 0.95
    ybar, hbar = 0.755, 0.075
    ax.text(
        x0,
        ybar + hbar + 0.035,
        "Paint map — strip = assembled spear, tip left → tail right (heroic = 01h–03h)",
        fontsize=8.8,
        color=INK,
        fontweight="bold",
    )
    x = x0
    for (label, names, color), h in zip(spec, heights):
        w = (x1 - x0) * h / sum(heights)
        ax.add_patch(Rectangle((x, ybar), w, hbar, facecolor=color, edgecolor="#332a24", lw=0.9))
        ax.text(
            x + w / 2,
            ybar + hbar / 2,
            label,
            ha="center",
            va="center",
            fontsize=8.0 if w > 0.10 else 7.4,
            color="white" if color in (CRIMSON, GUNMETAL) else INK,
            fontweight="bold",
        )
        x += w
    ax.text(
        x0,
        ybar - 0.025,
        "01–02/01h–02h crimson blade · 03/03h gunmetal collar · 04–09 crimson shafts · "
        "10 crimson taper · 11 gunmetal tail knob",
        fontsize=7.6,
        color=MUTED,
        va="top",
    )

    swatches = [
        (CRIMSON, "Crimson base — blade 01–02 / 01h–02h, shafts 04–09, taper 10"),
        (GUNMETAL, "Gunmetal / steel — collar 03 / 03h, tail knob 11"),
        (WASH, "Dark wash — engraving & spiral ridge valleys (then wipe flats)"),
        (HILITE, "Dry-brush — barb edges, ridge crests, collar high points"),
    ]
    y = 0.62
    for color, text in swatches:
        ax.add_patch(Rectangle((0.06, y - 0.012), 0.032, 0.028, facecolor=color, edgecolor="#332a24", lw=0.8))
        ax.text(0.105, y + 0.002, text, fontsize=8.3, color=INK, va="center")
        y -= 0.047

    steps = [
        "Wash parts in dish soap, dry. Handle by edges; no sanding of engraving, blade faces or ridge crests.",
        "One whisper-thin primer or PETG adhesion promoter. NO high-build filler primer — it fills the 0.06–0.085 mm engraving.",
        "Base coats (2 thin, parts separate): crimson on blade, shafts, taper; gunmetal/steel on collar 03/03h and tail knob 11.",
        "Panel-line wash: thinned dark brown/black oil or acrylic. Capillary action fills engraving + ridge grooves; wipe flats with a cloth barely damp with thinner before it dries.",
        "Dry-brush light crimson/tan on barb edges and ridge crests; optional metallic ring on the collar; keep washes off masked faces.",
        "Satin / semi-gloss PETG-safe clear coat. Peel orange-face masks, clear the bore with the 1.2 mm rod/drill, dry-fit, then glue onto the 246 mm rod.",
    ]
    y = 0.425
    for i, txt in enumerate(steps, start=1):
        ax.add_patch(Circle((0.076, y + 0.002), 0.016, facecolor=INK, edgecolor=INK))
        ax.text(0.076, y + 0.002, str(i), ha="center", va="center", fontsize=8.0, color="white", fontweight="bold")
        lines = textwrap.wrap(txt, 94) or [txt]
        for k, seg in enumerate(lines):
            ax.text(0.102, y + 0.012 - k * 0.022, seg, fontsize=8.3, color=INK, va="top")
        y -= 0.022 * len(lines) + 0.013
    ax.text(
        0.05,
        0.024,
        "Rule: paint and glue never share a face — keep joint-face masks on until the clear coat is dry.",
        fontsize=8.2,
        color=MUTED,
        style="italic",
    )


def render(out_path: Path) -> None:
    fig = plt.figure(figsize=(16.0, 11.5), dpi=160, facecolor=BG)
    fig.text(0.025, 0.975, "Gae Bolg 250 mm — test-fit, mask map & paint guide", fontsize=19, fontweight="bold", color=INK, va="top")
    fig.text(
        0.025,
        0.950,
        "Faithful head 01–03 or heroic head 01h–03h + shared body 04–11 · X2D 0.4 mm nozzle · "
        "PETG Matte white · 0.08 mm layers · 100% infill (0.2 mm profile optional)",
        fontsize=10.2,
        color=MUTED,
        va="top",
    )
    _panel_testfit(_panel(fig, [0.025, 0.675, 0.95, 0.255], "1 · DRY-FIT FIRST — no glue, no paint"))
    _panel_mask(_panel(fig, [0.025, 0.035, 0.495, 0.615], "2 · MASK THESE ONLY — keep paint off faces & bore"))
    _panel_paint(_panel(fig, [0.53, 0.035, 0.445, 0.615], "3 · PAINT IT — colors, wash, order"))
    fig.savefig(out_path, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    render(params.DIST / "PETG" / "painting_mask_guide.png")
