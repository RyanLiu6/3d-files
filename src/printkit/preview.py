"""Offline thumbnails and preview renders for print projects."""

from __future__ import annotations

import io
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon as MplPolygon
from PIL import Image, ImageDraw

from . import mesh


def render_scene(
    ax,
    shapes_colors,
    elev: float,
    azim: float,
    *,
    tolerance: float = 0.06,
    angular_tolerance: float = 0.3,
    margin: float = 0.04,
    max_edge: float = 2.5,
):
    """Painter-sorted orthographic render of tessellated shapes onto a 2D axes."""
    el = math.radians(elev)
    az = math.radians(azim)
    d = np.array(
        [math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]
    )
    right = np.cross(np.array([0.0, 0.0, 1.0]), d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    tris_world = []
    tris_rgb = []
    for tri_pts, rgb in mesh.scene_triangles(
        shapes_colors, tolerance, max_edge, angular_tolerance
    ):
        tris_world.append(tri_pts)
        tris_rgb.append(rgb)
    P = np.concatenate(tris_world, axis=0)
    C = np.concatenate(tris_rgb, axis=0)
    sx = P @ right
    sy = P @ up
    depth = P @ d
    tri_sx = sx.reshape(-1, 3)
    tri_sy = sy.reshape(-1, 3)
    tri_depth = depth.reshape(-1, 3).mean(axis=1)
    order = np.argsort(tri_depth)
    polys = np.stack([tri_sx[order], tri_sy[order]], axis=-1)
    coll = PolyCollection(
        polys, facecolors=C[order], edgecolors=C[order], linewidths=0.15
    )
    ax.add_collection(coll)
    x0, x1 = sx.min(), sx.max()
    y0, y1 = sy.min(), sy.max()
    pad_x = (x1 - x0) * margin
    pad_y = (y1 - y0) * margin
    ax.set_xlim(x0 - pad_x, x1 + pad_x)
    ax.set_ylim(y0 - pad_y, y1 + pad_y)
    ax.set_aspect("equal")
    ax.set_axis_off()


def render_png_bytes(
    shapes_colors, elev: float, azim: float, size: int = 512
) -> bytes:
    """Transparent RGBA PNG of a scene rendered into a square image."""
    fig = plt.figure(figsize=(size / 100.0, size / 100.0), dpi=100)
    fig.patch.set_alpha(0.0)
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.set_facecolor((0.0, 0.0, 0.0, 0.0))
    render_scene(ax, shapes_colors, elev, azim, tolerance=0.06, margin=0.10)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, transparent=True, pad_inches=0)
    plt.close(fig)
    return buf.getvalue()


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _fit_mapper(xy: np.ndarray, size: int, margin: float = 0.06):
    lo, hi = xy.min(axis=0), xy.max(axis=0)
    c = (lo + hi) / 2.0
    span = max(float(hi[0] - lo[0]), float(hi[1] - lo[1]), 1e-6) * (
        1.0 + 2.0 * margin
    )

    def mapper(P):
        return np.column_stack(
            [
                (P[:, 0] - (c[0] - span / 2.0)) / span * size,
                (1.0 - (P[:, 1] - (c[1] - span / 2.0)) / span) * size,
            ]
        )

    return mapper


def draw_tris(img: Image.Image, V, T, mapper, color):
    P = mapper(V[:, :2])
    d = ImageDraw.Draw(img)
    for a, b, c in T:
        tri = [
            (float(P[a, 0]), float(P[a, 1])),
            (float(P[b, 0]), float(P[b, 1])),
            (float(P[c, 0]), float(P[c, 1])),
        ]
        d.polygon(tri, fill=color)
        d.line(tri + [tri[0]], fill=color, width=1)


def top_images(plate_objects: list[dict], size: int = 512):
    """Top orthographic, pick-id mask, and no-light plate images.

    ``plate_objects`` entries carry ``identify_id`` and ``parts`` with
    ``local_V``, ``T``, and ``top_rgba`` (0-255 RGBA).
    """
    allv = np.concatenate(
        [p["preview_local_V"][:, :2] for o in plate_objects for p in o["parts"]]
    )
    items = [(o["identify_id"], p) for o in plate_objects for p in o["parts"]]
    ordered = sorted(items, key=lambda item: float(np.max(item[1]["preview_local_V"][:, 2])))
    pick = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    mp = _fit_mapper(allv, size)
    for identify_id, p in ordered:
        draw_tris(pick, p["preview_local_V"], p["preview_T"], mp, (identify_id, 0, 0, 255))
    ss = 2
    top_hi = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    mt = _fit_mapper(allv, size * ss)
    for _identify_id, p in ordered:
        draw_tris(top_hi, p["preview_local_V"], p["preview_T"], mt, p["top_rgba"])
    top = top_hi.resize((size, size), Image.LANCZOS)
    arr = np.array(top)
    sil = np.zeros_like(arr)
    m = arr[..., 3] > 0
    sil[m] = (235, 235, 235, 255)
    return top, pick, Image.fromarray(sil, "RGBA")


def fit_rgba(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    w, h = size
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    r = min(w / img.width, h / img.height)
    im = img.resize(
        (max(1, round(img.width * r)), max(1, round(img.height * r))),
        Image.LANCZOS,
    )
    canvas.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


def render_plate_grid(
    plates: list[dict],
    bed_w: float,
    bed_h: float,
    title: str,
    out,
    *,
    ncols: int = 3,
    tick_step: int = 64,
) -> None:
    """Plot every bed with its placed parts (plate-local coordinates)."""
    n = len(plates)
    nrows = int(math.ceil(n / ncols))
    fig, axes = plt.subplots(
        nrows, ncols, figsize=(5 * ncols, 5 * nrows), dpi=120, facecolor="white"
    )
    axes = np.atleast_1d(axes).ravel()
    ticks_x = list(range(0, int(bed_w) + 1, tick_step))
    ticks_y = list(range(0, int(bed_h) + 1, tick_step))
    for pi, (ax, pl) in enumerate(zip(axes, plates), start=1):
        ax.add_patch(
            MplPolygon(
                [(0, 0), (bed_w, 0), (bed_w, bed_h), (0, bed_h)],
                closed=True,
                facecolor="#f2f2f2",
                edgecolor="#888888",
                lw=1.0,
            )
        )
        part_items = [p for o in pl["objects"] for p in o["parts"]]
        for p in sorted(
            part_items, key=lambda p: float(np.max(p["preview_local_V"][:, 2]))
        ):
            col = tuple(v / 255.0 for v in p["top_rgba"][:3])
            P = p["preview_local_V"][:, :2]
            ax.add_collection(
                PolyCollection(
                    P[p["preview_T"]], facecolors=[col], edgecolors=[col], linewidths=0.1
                )
            )
        ax.set_xlim(-8, bed_w + 8)
        ax.set_ylim(-8, bed_h + 8)
        ax.set_aspect("equal")
        ax.set_xticks(ticks_x)
        ax.set_yticks(ticks_y)
        ax.tick_params(labelsize=7)
        ax.set_title(f"Plate {pi}: {pl['name']}", fontsize=11)
    for ax in axes[n:]:
        ax.axis("off")
    fig.suptitle(title, fontsize=12)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
