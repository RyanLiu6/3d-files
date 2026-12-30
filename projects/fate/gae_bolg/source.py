"""Source meshes, scaled print meshes, and assembly transforms for Gae Bolg."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from . import params


@lru_cache(maxsize=1)
def source_pack() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Welded 1:1 source meshes keyed by MakerWorld part name."""
    with np.load(params.SOURCE_PACK) as data:
        names = sorted({k[:-2] for k in data.files})
        return {
            n: (
                data[n + "_V"].astype(np.float64),
                data[n + "_T"].astype(np.int32),
            )
            for n in names
        }


def source_part(part: params.Part) -> tuple[np.ndarray, np.ndarray]:
    return source_pack()[part.source]


@lru_cache(maxsize=None)
def source_stats(source_name: str) -> dict:
    V, T = source_pack()[source_name]
    lo = V.min(axis=0)
    hi = V.max(axis=0)
    vol = float(
        np.einsum("ij,ij->i", V[T][:, 0], np.cross(V[T][:, 1], V[T][:, 2])).sum()
        / 6.0
    )
    return {
        "tris": int(len(T)),
        "lo": lo,
        "hi": hi,
        "extent": hi - lo,
        "center": np.array([(lo[0] + hi[0]) / 2.0, 0.0, (lo[2] + hi[2]) / 2.0]),
        "volume": vol,
    }


def print_mesh(part: params.Part) -> tuple[np.ndarray, np.ndarray]:
    """Scaled print-orientation mesh: base on z=0, centred on the bed origin.

    Heroic variant parts are radially remapped about the bore axis by
    ``part.radial_factor``: outer radii grow, the bore and the closed tip cap
    stay at their emitted radius (continuous piecewise map, heights unchanged).
    """
    V, T = source_part(part)
    st = source_stats(part.source)
    cx, cz = st["center"][0], st["center"][2]
    ylo = st["lo"][1]
    s = params.SCALE
    out = np.empty_like(V)
    out[:, 0] = (V[:, 0] - cx) * s
    out[:, 1] = -(V[:, 2] - cz) * s
    out[:, 2] = (V[:, 1] - ylo) * s
    k = part.radial_factor
    if k != 1.0:
        rb = params.BORE_MM / 2.0
        r = np.hypot(out[:, 0], out[:, 1])
        mapped = np.where(r <= rb, r, rb + (r - rb) * k)
        ratio = np.where(r > 1e-12, mapped / np.maximum(r, 1e-12), 1.0)
        out[:, 0] *= ratio
        out[:, 1] *= ratio
    return out, T


def print_extent(part: params.Part) -> tuple[float, float, float]:
    V, _ = print_mesh(part)
    ext = V.max(axis=0) - V.min(axis=0)
    return (float(ext[0]), float(ext[1]), float(ext[2]))


def print_volume(part: params.Part) -> float:
    V, T = print_mesh(part)
    a, b, c = V[T][:, 0], V[T][:, 1], V[T][:, 2]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def total_source_length() -> float:
    return sum(float(source_stats(p.source)["extent"][1]) for p in params.PARTS)


def assembly_layout() -> dict[str, dict[str, float]]:
    """Assembled y-interval [y0, y1] of every part (tail = 0, tip = 250)."""
    y_top = params.TARGET_LENGTH_MM
    out: dict[str, dict[str, float]] = {}
    for part in params.PARTS:
        H = print_extent(part)[2]
        out[part.name] = {"y0": y_top - H, "y1": y_top, "height": H}
        y_top -= H
    return out


def assembled_mesh(
    part: params.Part, frame: params.Part | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Scaled assembled mesh: spear axis along +Y from tail 0 to tip 250.

    ``frame`` supplies the assembled y-interval for variant parts that are not
    part of the faithful 11-part assembly (a heroic head part uses the
    matching faithful part's frame; heights are identical).
    """
    V, T = print_mesh(part)
    lay = assembly_layout()[(frame or part).name]
    y0, y1 = lay["y0"], lay["y1"]
    out = V.copy()
    if part.assemble_flip:
        # print z=0 (base) sits at the top (y1); print z=H at the bottom (y0)
        out[:, 2] = y1 - V[:, 2]
        out[:, 0] = -V[:, 0]
    else:
        out[:, 2] = y0 + V[:, 2]
    # print y -> -z so the assembled frame is right-handed about +Y
    out[:, 1] = -V[:, 1]
    return out, T


def joint_planes() -> list[dict]:
    """The 10 mating planes in tail->tip order, with their part pairs."""
    order = list(params.PARTS)  # tip -> tail
    joints = []
    for i in range(len(order) - 1):
        upper, lower = order[i], order[i + 1]
        lay = assembly_layout()
        joints.append(
            {
                "upper": upper.name,
                "lower": lower.name,
                "y": lay[lower.name]["y1"],
            }
        )
    return joints

