"""Verify the 250 mm Fate Gae Bolg print set.

Audits the 14 committed PETG STLs (11 faithful spear parts + heroic 01h-03h
head variant: manifold/no-overhang/bore/detail metrics), the 10 assembled
faithful seams (contours, ridge phase, coaxial bore) plus the heroic head
seams, and both Bambu Studio 3MF projects (X2D 0.4 mm default + 0.2 mm
high-detail profiles; plates, brim clearance, meshes and real slicer runs).
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from scipy.ndimage import label, maximum_filter1d
from scipy.signal import find_peaks
from shapely.geometry import box

from printkit import bambu3mf
from printkit.checking import (
    Checker,
    analyze_tris,
    check_stl as _check_stl,
    lib3mf_read,
    load_bambu_3mf,
    load_stl,
    sha256,
)

from . import build, params, source

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PETG = DIST / "PETG"
checker = Checker()
check = checker.check
note = checker.note


def check_stl(folder: Path, name: str, **kwargs):
    return _check_stl(checker, folder, name, **kwargs)


# ------------------------------------------------------- mesh utilities ----
def welded(tris: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Weld an STL triangle soup into (V, T) at 0.0001 mm."""
    flat = np.asarray(tris, dtype=float).reshape(-1, 3)
    keys = np.round(flat * 1e4).astype(np.int64)
    _, first, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    V = flat[first]
    return V, inv.reshape(-1, 3)


def slice_points(V: np.ndarray, T: np.ndarray, axis: int, val: float) -> np.ndarray:
    """Points where a plane (axis = val) crosses triangle edges."""
    d = V[:, axis] - val
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a = T[:, i]
        b = T[:, j]
        da = d[a]
        db = d[b]
        m = (da * db) < 0
        if m.any():
            t = da[m] / (da[m] - db[m])
            pts.append(V[a[m]] + t[:, None] * (V[b[m]] - V[a[m]]))
    return np.concatenate(pts) if pts else np.zeros((0, 3))


N_BINS = 360


def radial_profile(P2: np.ndarray, cutoff: float = 0.85) -> tuple[np.ndarray, int]:
    """Outer radius per 1-degree bin around the axis (bore points ignored)."""
    r = np.hypot(P2[:, 0], P2[:, 1])
    m = r > cutoff
    P2 = P2[m]
    r = r[m]
    th = np.arctan2(P2[:, 1], P2[:, 0])
    idx = np.floor(((th + np.pi) / (2 * np.pi)) * N_BINS).astype(int) % N_BINS
    out = np.full(N_BINS, np.nan)
    for b in np.unique(idx):
        bb = idx == b
        out[b] = r[bb].max()
    good = ~np.isnan(out)
    xi = np.arange(N_BINS)
    xg = np.concatenate([xi[good] - N_BINS, xi[good], xi[good] + N_BINS])
    yg = np.tile(out[good], 3)
    return np.interp(xi, xg, yg), int(good.sum())


def circular_runs(mask: np.ndarray) -> list[tuple[int, int, int]]:
    n = len(mask)
    idx = np.where(mask)[0]
    if len(idx) == 0:
        return []
    starts = idx[~mask[(idx - 1) % n]]
    out = []
    for s in starts:
        e = int(s)
        w = 1
        while mask[(e + 1) % n] and w < n:
            e = (e + 1) % n
            w += 1
        out.append((int(s), e, w))
    return out


def bump_info(r: np.ndarray) -> dict:
    base = float(np.percentile(r, 5))
    crest = float(np.percentile(r, 95))
    relief = crest - base
    runs = circular_runs(r > base + 0.4 * relief)
    arcs = [w * (2 * math.pi / N_BINS) * base for _, _, w in runs]
    centers = [((s + (w - 1) / 2) % N_BINS) * (360.0 / N_BINS) for s, _, w in runs]
    return {"relief": relief, "base": base, "bands": len(runs), "arcs": arcs, "centers": centers}


def ring_metric(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def optimal_shift(ru: np.ndarray, rl: np.ndarray) -> int:
    errs = [(float(np.mean(np.abs(ru - np.roll(rl, k)))), k) for k in range(N_BINS)]
    e, k = min(errs)
    return k if k < 180 else k - 360


def assembled_from_stl(
    part: params.Part, V: np.ndarray, T: np.ndarray, frame: params.Part | None = None
):
    """Transform a committed print-orientation STL into the assembly frame."""
    lay = source.assembly_layout()[(frame or part).name]
    y0, y1 = lay["y0"], lay["y1"]
    out = np.empty_like(V)
    out[:, 0] = -V[:, 0] if part.assemble_flip else V[:, 0]
    out[:, 1] = -V[:, 1]
    out[:, 2] = (y1 - V[:, 2]) if part.assemble_flip else (y0 + V[:, 2])
    return out, T


def bore_stats(V: np.ndarray, T: np.ndarray, H: float, units: float = 1.0):
    """Bore diameter, open span, axis offset and closed lengths of a mesh."""
    rb = params.BORE_MM / 2.0 / units
    cutoff = 0.85 / units
    zs = np.linspace(0.005 * H, 0.995 * H, 240)
    opened = []
    radii, cxs, cys = [], [], []
    for z in zs:
        P = slice_points(V, T, 2, z)
        if len(P) == 0:
            opened.append(False)
            continue
        r = np.hypot(P[:, 0], P[:, 1])
        small = r < cutoff
        if not small.any():
            opened.append(False)
            continue
        mn = r[small].min()
        ok = abs(mn - rb) < 0.06 / units
        opened.append(ok)
        if ok:
            m = small & (r < rb + 0.08 / units)
            radii.append(r[m].mean())
            cxs.append(P[m, 0].mean())
            cys.append(P[m, 1].mean())
    opened = np.array(opened)
    idx = np.where(opened)[0]
    span = float(zs[idx[-1]] - zs[idx[0]]) if len(idx) else 0.0
    closed_lo = float(zs[idx[0]] - zs[0]) if len(idx) else H
    closed_hi = float(zs[-1] - zs[idx[-1]]) if len(idx) else H
    diam = 2.0 * float(np.median(radii)) if radii else 0.0
    cx = float(np.mean(cxs)) if cxs else 99.0
    cy = float(np.mean(cys)) if cys else 99.0
    return {"diam": diam, "span": span, "cx": cx, "cy": cy, "closed_lo": closed_lo, "closed_hi": closed_hi}


def groove_scan(V, T, y0: float, sign: int) -> list[dict]:
    """Engraved grooves on one blade face (+X or -X) sampled at width y0."""
    P = slice_points(V, T, 1, y0)
    x = P[:, 0] * sign
    z = P[:, 2]
    m = x > 0
    x, z = x[m], z[m]
    zb = np.arange(0.5, 17.0, 0.01)
    nb = len(zb)
    prof = np.full(nb, np.nan)
    bi = np.floor((z - zb[0]) / 0.01).astype(int)
    ok = (bi >= 0) & (bi < nb)
    for k in np.unique(bi[ok]):
        kk = bi[ok] == k
        prof[k] = x[ok][kk].max()
    good = ~np.isnan(prof)
    xi = np.arange(nb)
    prof = np.interp(xi, xi[good], prof[good])
    base = maximum_filter1d(prof, size=25)
    dev = base - prof
    lab, nl = label(dev > 0.025)
    runs = []
    for k in range(1, nl + 1):
        idx = np.where(lab == k)[0]
        if runs and idx[0] - runs[-1][-1] - 1 <= 6:
            runs[-1] = np.r_[runs[-1], idx]
        else:
            runs.append(idx)
    out = []
    for idx in runs:
        w = (idx[-1] - idx[0] + 1) * 0.01
        if w >= 0.06:
            out.append({"z": float(zb[idx[0]]), "width": float(w), "depth": float(dev[idx].max())})
    return out


# ------------------------------------------------------------- sections ----
def check_source() -> None:
    check(params.SOURCE_PACK.exists(), f"source pack present: {params.SOURCE_PACK.name}")
    digest = sha256(params.SOURCE_PACK)
    check(digest == params.SOURCE_PACK_SHA256, f"source pack digest {digest[:16]}… matches params")
    pack = source.source_pack()
    names = {p.source for p in params.ALL_PRINT_PARTS}
    check(
        names <= set(pack)
        and len(params.PARTS) == 11
        and len(params.HEROIC_PARTS) == 3
        and all(
            p.radial_factor == params.HEROIC_HEAD_FACTOR for p in params.HEROIC_PARTS
        ),
        f"source pack has all {len(names)} parts; 11 faithful + 3 heroic (radial ×{params.HEROIC_HEAD_FACTOR})",
    )
    total = source.total_source_length()
    check(
        abs(total - params.SOURCE_LENGTH_MM) < 0.01,
        f"1:1 source assembled length {total:.2f} mm == {params.SOURCE_LENGTH_MM:.2f}",
    )
    check(
        abs(params.TARGET_LENGTH_MM - 250.0) < 1e-9 and abs(params.SCALE - 250.0 / total) < 1e-12,
        f"scale 1:1 -> 250 mm = ×{params.SCALE:.5f}",
    )
    # source meshes are clean closed manifolds
    bad = []
    for p in params.PARTS:
        V, T = source.source_part(p)
        st = analyze_tris(V[T])
        if not (st["non_manifold"] == 0 and st["bad_orientation"] == 0 and st["degenerate"] == 0 and st["volume"] > 0):
            bad.append(p.source)
    check(not bad, "source meshes: 11 closed, consistently oriented, positive volume")


def check_stls() -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    meshes = {}
    for p in params.ALL_PRINT_PARTS:
        tri, _ = load_stl(PETG / f"{p.name}.stl")
        V, T = welded(tri)
        meshes[p.name] = (V, T, tri)
        exp = source.print_extent(p)
        st = check_stl(PETG, f"{p.name}.stl", expect_extent=tuple(round(x, 2) for x in exp), tol=0.02)
        if st is None:
            continue
        src = source.source_stats(p.source)
        check(
            st["n"] == src["tris"],
            f"{p.name}: {st['n']} tris == source {src['tris']} (no mesh repair)",
        )
        vol_exp = source.print_volume(p)
        check(
            abs(st["volume"] - vol_exp) / vol_exp < 0.002,
            f"{p.name}: solid volume {st['volume']:.1f} mm³ ~ scaled source {vol_exp:.1f}",
        )
        check(st["bed_area"] > 0.5, f"{p.name}: flat bed contact {st['bed_area']:.2f} mm²")

        # --- overhang audit: steep faces only as sub-linewidth strips -------
        tri_v = tri
        cr = np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0])
        area = 0.5 * np.linalg.norm(cr, axis=1)
        nz = cr[:, 2] / np.maximum(2.0 * area, 1e-12)
        oa = np.degrees(np.arcsin(np.clip(-nz, 0.0, 1.0)))
        bed = (tri_v[:, :, 2].max(axis=1) < 1e-3) & (area > 1e-9)
        cen = tri_v.mean(axis=1)
        down = (~bed) & (nz < -1e-9) & (cen[:, 2] > 0.02)
        steep = down & (oa > 55.0)
        if steep.any():
            edges = [
                tri_v[:, 1] - tri_v[:, 0],
                tri_v[:, 2] - tri_v[:, 1],
                tri_v[:, 0] - tri_v[:, 2],
            ]
            hl = np.stack([np.hypot(e[:, 0], e[:, 1]) for e in edges])
            L = hl.max(axis=0)
            strip = np.where(L > 1e-9, 2.0 * area * np.abs(nz) / np.maximum(L, 1e-9), 0.0)
            strip_max = float(strip[steep].max())
            steep_area = float(area[steep].sum())
        else:
            strip_max, steep_area = 0.0, 0.0
        max_down = float(oa[down].max()) if down.any() else 0.0
        check(
            st["overhang_bad_count"] == 0
            and strip_max <= params.MAX_SUPPORT_FREE_STRIP_MM
            and steep_area <= params.MAX_SUPPORT_FREE_STEEP_AREA_MM2,
            f"{p.name}: support-free overhang — max >55° strip {strip_max:.3f} mm "
            f"(≤{params.MAX_SUPPORT_FREE_STRIP_MM:.2f}), steep area {steep_area:.2f} mm² "
            f"(≤{params.MAX_SUPPORT_FREE_STEEP_AREA_MM2:.0f}), max down angle {max_down:.0f}°",
        )

        # --- coaxial keel bore ----------------------------------------------
        H = float(V[:, 2].max())
        bs = bore_stats(V, T, H)
        check(
            abs(bs["diam"] - params.BORE_MM) < 0.03,
            f"{p.name}: bore Ø{bs['diam']:.3f} mm (nominal {params.BORE_MM:.3f}, "
            f"1.2 mm rod clearance {bs['diam'] - 1.2:+.3f})",
        )
        check(
            math.hypot(bs["cx"], bs["cy"]) < 0.05,
            f"{p.name}: bore axis offset ({bs['cx']:+.3f}, {bs['cy']:+.3f}) mm < 0.05",
        )
        # source-derived open span (at 1:1, scaled)
        sv, st_s = source.source_part(p)
        stt = source.source_stats(p.source)
        Vs = np.column_stack(
            [
                sv[:, 0] - stt["center"][0],
                -(sv[:, 2] - stt["center"][2]),
                sv[:, 1] - stt["lo"][1],
            ]
        )
        bs_src = bore_stats(Vs, st_s, float(stt["extent"][1]), units=params.SCALE)
        exp_span = bs_src["span"] * params.SCALE
        min_frac = (
            0.92
            if p.name in ("01_tip_blade", "01h_tip_blade", "11_tail_knob")
            else 0.98
        )
        check(
            abs(bs["span"] - exp_span) < 0.08 and bs["span"] >= min_frac * H,
            f"{p.name}: bore open {bs['span']:.2f}/{H:.2f} mm "
            f"({bs['span'] / H * 100:.1f}%, source {exp_span:.2f})",
        )
        check_bore_ends(p, V, T, H)
    return meshes


def check_bore_ends(p, V, T, H) -> None:
    """Bore open at butt-joint faces; tip point / tail cap closed at the far end."""
    rb = params.BORE_MM / 2.0
    low = float(np.hypot(*slice_points(V, T, 2, 0.1)[:, :2].T).min())
    high = float(np.hypot(*slice_points(V, T, 2, H - 0.1)[:, :2].T).min())
    if p.name in ("01_tip_blade", "01h_tip_blade", "11_tail_knob"):
        check(
            abs(low - rb) < 0.05 and high < rb - 0.1,
            f"{p.name}: bore open at z=0 (r={low:.3f}) and closed at the end point (r={high:.2f})",
        )
    else:
        check(
            abs(low - rb) < 0.05 and abs(high - rb) < 0.05,
            f"{p.name}: bore open at both end faces (r={low:.3f}/{high:.3f} mm)",
        )


def check_details(meshes: dict) -> None:
    # --- rigid shaft spiral ridges -----------------------------------------
    # The shafts are 2-start helical ridges (pitch ~2 mm): one fixed-height slice
    # can cross a ridge almost tangentially (wide arc) or land in a sculpted
    # end bevel/recess, so the audit aggregates 10 heights per shaft.
    reliefs, arcs_all = [], []
    for name in params.SHAFT_NAMES:
        V, T, _ = meshes[name]
        H = float(V[:, 2].max())
        samples = []
        for frac in np.linspace(0.08, 0.92, 10):
            P = slice_points(V, T, 2, float(frac) * H)
            r, _ = radial_profile(P[:, :2])
            samples.append(bump_info(r))
        good = [s for s in samples if 0.10 <= s["relief"] <= 0.135 and 2 <= s["bands"] <= 6]
        reliefs_p = [s["relief"] for s in good]
        arcs_p = [a for s in good for a in s["arcs"]]
        bands_p = [s["bands"] for s in good]
        reliefs.extend(reliefs_p)
        arcs_all.extend(arcs_p)
        check(
            len(good) >= 7 and 0.110 <= float(np.median(reliefs_p)) <= 0.122,
            f"{name}: helical ridge relief median {np.median(reliefs_p):.3f} mm "
            f"({min(reliefs_p):.3f}–{max(reliefs_p):.3f} across {len(good)}/10 slices = "
            f"{min(reliefs_p) / params.LINE_WIDTH_MM:.2f}–{max(reliefs_p) / params.LINE_WIDTH_MM:.2f} line widths)",
        )
        check(
            min(bands_p) >= 2 and min(arcs_p) >= 0.25 and 0.35 <= float(np.median(arcs_p)) <= 0.85,
            f"{name}: ridge band arc median {np.median(arcs_p):.2f} mm "
            f"(min {min(arcs_p):.2f} = {min(arcs_p) / params.LINE_WIDTH_MM:.1f} line widths, "
            f"max {max(arcs_p):.2f}; {min(bands_p)}–{max(bands_p)} bands/slice)",
        )
    note(
        f"shaft ridge relief {min(reliefs):.3f}–{max(reliefs):.3f} mm "
        f"(2+ layers of 0.06), band arc median {np.median(arcs_all):.2f} mm "
        f"(min {min(arcs_all):.2f})"
    )

    # --- barbed blade engraving + barbs + collar (faithful, heroic) -------
    blade_specs = [
        ("02_barbed_blade", "02h_barbed_blade", "faithful", 0.045, 0.08, params.BLADE_WIDTH_MM),
        (
            "02h_barbed_blade",
            "02h_barbed_blade",
            "heroic",
            0.07,
            0.10,
            params.HEROIC_BLADE_WIDTH_MM,
        ),
    ]
    for blade_name, _hbar, label, dmin, dmax, nominal_w in blade_specs:
        V, T, _ = meshes[blade_name]
        H = float(V[:, 2].max())
        all_depths, med_widths = [], []
        for y0 in (1.0, -1.0):
            for sign in (1, -1):
                gs = groove_scan(V, T, y0, sign)
                depths = [g["depth"] for g in gs]
                widths = [g["width"] for g in gs]
                check(
                    len(gs) >= 9 and min(depths) >= dmin and max(depths) <= dmax,
                    f"{label} engraving y={y0:+.1f} {'+' if sign > 0 else '-'}X: {len(gs)} grooves, "
                    f"depth {min(depths):.3f}–{max(depths):.3f} mm "
                    f"(= {min(depths) / params.LAYER_HEIGHT_MM:.2f}–{max(depths) / params.LAYER_HEIGHT_MM:.2f} layers)",
                )
                check(
                    float(np.median(widths)) >= 0.12,
                    f"{label} engraving y={y0:+.1f} {'+' if sign > 0 else '-'}X: median groove width "
                    f"{np.median(widths):.2f} mm (≥0.12; faithful nominal {params.GROOVE_WIDTH_MM:.2f})",
                )
                all_depths.extend(depths)
                med_widths.append(float(np.median(widths)))
        note(
            f"{label} engraving overall: {len(all_depths)} grooves measured across 4 scans, "
            f"median depth {np.median(all_depths):.3f} mm, median width {np.median(med_widths):.2f} mm"
        )

        # barb tiers (width silhouette)
        zs = np.arange(0.05, H - 0.05, 0.025)
        ws = []
        for z in zs:
            P = slice_points(V, T, 2, z)
            ws.append(float(P[:, 1].max() - P[:, 1].min()))
        ws = np.array(ws)
        peaks, props = find_peaks(ws, prominence=0.5, distance=8)
        dips, _ = find_peaks(-ws, prominence=0.5, distance=8)
        peak_z = [float(zs[i]) for i in peaks]
        peak_w = [float(ws[i]) for i in peaks]
        notch = [float(ws[peaks[k]] - ws[d]) for k, d in enumerate(dips)]
        check(
            len(peaks) == 3 and len(dips) == 2,
            f"{label} barbed blade: 3 barb tiers (peaks at z={['%.2f' % v for v in peak_z]} mm, 2 cut notches)",
        )
        check(
            all(w >= 0.93 * nominal_w for w in peak_w) and max(ws) >= nominal_w - 0.03,
            f"{label} barbed blade: tier widths {min(peak_w):.2f}–{max(peak_w):.2f} mm (max {max(ws):.2f}, "
            f"nominal {nominal_w:.2f})",
        )
        check(
            all(n >= 2.0 for n in notch),
            f"{label} barbed blade: notch depths {min(notch):.2f}–{max(notch):.2f} mm (deep sawtooth tiers)",
        )

    # --- collar flare (faithful, heroic) ----------------------------------
    collar_specs = [
        ("03_collar_tube", "faithful", params.COLLAR_D_MM),
        ("03h_collar_tube", "heroic", params.HEROIC_COLLAR_D_MM),
    ]
    for collar_name, label, nominal_d in collar_specs:
        V, T, _ = meshes[collar_name]
        H = float(V[:, 2].max())
        r_max = float(np.hypot(V[:, 0], V[:, 1]).max())
        prof_top, _ = radial_profile(slice_points(V, T, 2, 0.05)[:, :2])
        prof_bot, _ = radial_profile(slice_points(V, T, 2, H - 0.05)[:, :2])
        rim_top, rim_bot = float(prof_top.max()), float(prof_bot.max())
        check(
            abs(2 * r_max - nominal_d) < 0.04,
            f"{label} collar: bell flare Ø{2 * r_max:.2f} mm (nominal {nominal_d:.2f})",
        )
        check(
            r_max >= 1.5 * max(rim_top, rim_bot),
            f"{label} collar: bell Ø{2 * r_max:.2f} vs rims Ø{2 * rim_top:.2f}/{2 * rim_bot:.2f} mm (flare ratio {r_max / max(rim_top, rim_bot):.2f})",
        )

    # --- tail knob ---------------------------------------------------------
    V, T, _ = meshes["11_tail_knob"]
    H = float(V[:, 2].max())
    r_bulb = float(np.hypot(V[:, 0], V[:, 1]).max())
    cap = slice_points(V, T, 2, H - 0.05)
    cap_r = np.hypot(cap[:, 0], cap[:, 1])
    check(
        abs(2 * r_bulb - params.TAIL_BULB_D_MM) < 0.04,
        f"tail knob: bulb Ø{2 * r_bulb:.2f} mm (nominal {params.TAIL_BULB_D_MM:.2f})",
    )
    check(
        float(cap_r.max()) < 0.25 and float(cap_r.min()) > 0.10,
        f"tail knob: end cap dome Ø{2 * cap_r.max():.2f} mm",
    )

    # --- taper cone --------------------------------------------------------
    V, T, _ = meshes["10_taper"]
    H = float(V[:, 2].max())
    prof_top, _ = radial_profile(slice_points(V, T, 2, 0.05)[:, :2])
    prof_bot, _ = radial_profile(slice_points(V, T, 2, H - 0.05)[:, :2])
    r_big, r_small = float(prof_top.max()), float(prof_bot.max())
    check(
        r_big - r_small >= 0.15,
        f"taper: cone Ø{2 * r_big:.2f} -> Ø{2 * r_small:.2f} mm over {H:.1f} mm",
    )


def check_assembly(meshes: dict) -> None:
    lay = source.assembly_layout()
    length = sum(v["height"] for v in lay.values())
    check(abs(length - params.TARGET_LENGTH_MM) < 0.01, f"assembled length {length:.3f} mm == 250.0")
    joints = source.joint_planes()
    check(len(joints) == 10, f"10 butt joints (11 parts butt-joined, no glue bosses)")

    asm = {}
    for name in (p.name for p in params.PARTS):
        V, T, _ = meshes[name]
        asm[name] = assembled_from_stl(params.PART_BY_NAME[name], V, T)

    # overall assembled envelope
    allV = np.concatenate([asm[n][0] for n in asm])
    width_ext = float(allV[:, 1].max() - allV[:, 1].min())
    thick_ext = float(allV[:, 0].max() - allV[:, 0].min())
    axis_ext = float(allV[:, 2].max() - allV[:, 2].min())
    check(abs(axis_ext - params.TARGET_LENGTH_MM) < 0.02, f"assembled axis extent {axis_ext:.3f} mm (tail cap to tip point)")
    note(f"assembled envelope: max collar Ø{thick_ext:.2f} mm (thickness axis), blade width {width_ext:.2f} mm")

    eps = 0.015
    rb = params.BORE_MM / 2.0
    for j in joints:
        up = params.PART_BY_NAME[j["upper"]]
        lo = params.PART_BY_NAME[j["lower"]]
        y = j["y"]
        Vu, Tu = asm[up.name]
        Vl, Tl = asm[lo.name]
        Pu = slice_points(Vu, Tu, 2, y + eps)
        Pl = slice_points(Vl, Tl, 2, y - eps)
        ru, _ = radial_profile(Pu[:, :2])
        rl, _ = radial_profile(Pl[:, :2])

        # coaxial open bore at both sides of the seam
        bore_ok = []
        for P in (Pu, Pl):
            r = np.hypot(P[:, 0], P[:, 1])
            small = r < 0.85
            if small.any():
                m = small & (r < rb + 0.08)
                bore_ok.append(abs(float(r[small].min()) - rb) < 0.05 and math.hypot(P[m, 0].mean(), P[m, 1].mean()) < 0.05)
            else:
                bore_ok.append(False)
        check(all(bore_ok), f"joint {up.name} / {lo.name} @ y={y:.2f}: coaxial open bore both sides")

        if up.name in params.SHAFT_NAMES and lo.name in params.SHAFT_NAMES:
            k = optimal_shift(ru, rl)
            rl_shift = np.roll(rl, k)
            diff = np.abs(ru - rl_shift)
            iu = bump_info(ru)
            il = bump_info(rl_shift)
            mismatch = max(
                min(ring_metric(cu, cl) for cl in il["centers"]) for cu in iu["centers"]
            )
            check(
                iu["bands"] == il["bands"] and mismatch <= 2.5 and abs(iu["relief"] - il["relief"]) <= 0.01,
                f"joint {up.name} / {lo.name}: ridge continuity — {iu['bands']} bands, "
                f"centers match {mismatch:.1f}° (≤2.5°), relief Δ {abs(iu['relief'] - il['relief']):.4f} mm",
            )
            check(
                float(diff.mean()) <= 0.01 and float(np.percentile(diff, 95)) <= 0.03,
                f"joint {up.name} / {lo.name}: profile residual mean {diff.mean():.4f} / p95 "
                f"{np.percentile(diff, 95):.4f} mm after {abs(k)}° seam rotation",
            )
        else:
            d = np.abs(ru - rl)
            if (up.name, lo.name) == ("02_barbed_blade", "03_collar_tube"):
                blade_r, collar_r = float(ru.max()), float(rl.max())
                roundness = float(rl.max() - rl.min())
                check(
                    blade_r <= collar_r + 0.05 and roundness <= 0.01 and float(ru.min()) < collar_r,
                    f"joint {up.name} / {lo.name}: blade lens r {float(ru.min()):.2f}–{blade_r:.2f} mm "
                    f"fits collar rim r {collar_r:.2f} mm (roundness {roundness:.4f}, step {blade_r - collar_r:+.3f})",
                )
            else:
                tol = 0.05 if up.name == "01_tip_blade" else 0.02
                shoulder = up.name in ("03_collar_tube", "09_shaft_6")
                if up.name == "03_collar_tube":
                    tol = 0.04
                if up.name == "09_shaft_6":
                    tol = 0.06
                ok = float(d.max()) <= tol and (shoulder or float(np.median(d)) <= 0.02)
                kind = "shoulder face" if shoulder else "flush contour"
                check(
                    ok,
                    f"joint {up.name} / {lo.name} @ y={y:.2f}: {kind} radial step max {d.max():.4f} mm "
                    f"(p95 {np.percentile(d, 95):.4f}, median {np.median(d):.4f}, ≤{tol})",
                )

    # keel bore: closed tip point & tail cap only
    bs_tip = bore_stats(*meshes["01_tip_blade"][:2], float(meshes["01_tip_blade"][0][:, 2].max()))
    bs_tail = bore_stats(*meshes["11_tail_knob"][:2], float(meshes["11_tail_knob"][0][:, 2].max()))
    open_span = params.TARGET_LENGTH_MM - bs_tip["closed_hi"] - bs_tail["closed_hi"]
    check(
        open_span >= 245.0,
        f"assembled keel bore open span {open_span:.1f} mm (tip closed {bs_tip['closed_hi']:.2f}, "
        f"tail cap closed {bs_tail['closed_hi']:.2f}); cut 1.2 mm rod ~246 mm",
    )


def check_heroic_head(meshes: dict) -> None:
    """Heroic head (01h-03h): seams match, bore preserved, shaft shoulder."""
    pairs = [
        ("01h_tip_blade", "02h_barbed_blade"),
        ("02h_barbed_blade", "03h_collar_tube"),
    ]
    asm = {}
    for hi, lo in pairs:
        for name in (hi, lo):
            hp = params.PART_BY_NAME[name]
            fp = params.PART_BY_NAME[name.replace("h_", "_")]
            V, T, _ = meshes[name]
            asm[name] = assembled_from_stl(hp, V, T, frame=fp)
    eps = 0.015
    # tip / barbed lens seam (same tolerance as the faithful tip joint)
    up, lo = params.PART_BY_NAME["01h_tip_blade"], params.PART_BY_NAME["02h_barbed_blade"]
    y = source.assembly_layout()["02_barbed_blade"]["y1"]
    Vu, Tu = asm[up.name]
    Vl, Tl = asm[lo.name]
    ru, _ = radial_profile(slice_points(Vu, Tu, 2, y + eps)[:, :2])
    rl, _ = radial_profile(slice_points(Vl, Tl, 2, y - eps)[:, :2])
    d = np.abs(ru - rl)
    check(
        float(d.max()) <= 0.05 and float(np.median(d)) <= 0.02,
        f"heroic joint {up.name} / {lo.name} @ y={y:.2f}: flush lens contour radial step "
        f"max {d.max():.4f} mm (p95 {np.percentile(d, 95):.4f}, median {np.median(d):.4f}, ≤0.05)",
    )
    # barbed / collar rim seam: blade lens fits the collar rim, round collar
    up, lo = params.PART_BY_NAME["02h_barbed_blade"], params.PART_BY_NAME["03h_collar_tube"]
    y = source.assembly_layout()["03_collar_tube"]["y1"]
    Vu, Tu = asm[up.name]
    Vl, Tl = asm[lo.name]
    ru, _ = radial_profile(slice_points(Vu, Tu, 2, y + eps)[:, :2])
    rl, _ = radial_profile(slice_points(Vl, Tl, 2, y - eps)[:, :2])
    blade_r, collar_r = float(ru.max()), float(rl.max())
    roundness = float(rl.max() - rl.min())
    check(
        blade_r <= collar_r + 0.05 and roundness <= 0.01 and float(ru.min()) < collar_r,
        f"heroic joint {up.name} / {lo.name}: blade lens r {float(ru.min()):.2f}–{blade_r:.2f} mm "
        f"fits collar rim r {collar_r:.2f} mm (roundness {roundness:.4f}, step {blade_r - collar_r:+.3f})",
    )
    # collar bottom rim over the shared Ø3.07 faithful shaft: intentional flange
    Vc, Tc, _ = meshes["03h_collar_tube"]
    Hc = float(Vc[:, 2].max())
    prof_bot, _ = radial_profile(slice_points(Vc, Tc, 2, Hc - 0.05)[:, :2])
    Vs, Ts, _ = meshes["04_shaft_1"]
    prof_shaft, _ = radial_profile(slice_points(Vs, Ts, 2, 0.05)[:, :2])
    step = float(prof_bot.max() - prof_shaft.max())
    check(
        abs(step - params.HEROIC_COLLAR_SHAFT_STEP_MM) < 0.03,
        f"heroic collar onto shared Ø3.07 shaft: bottom rim Ø{2 * float(prof_bot.max()):.2f} mm, "
        f"controlled flange step {step:.3f} mm (nominal {params.HEROIC_COLLAR_SHAFT_STEP_MM:.3f})",
    )
    note(
        f"heroic variant: 01h/02h/03h radial ×{params.HEROIC_HEAD_FACTOR:g} about the Ø1.21 bore; heights, "
        "250 mm assembled length and keel rod unchanged; print both heads from plates 1–2 and pick one"
    )


def check_3mf(tag: str, filename: str, profile_path: Path) -> None:
    path = PETG / filename
    check(path.exists(), f"{tag}: 3MF present: {path.name}")
    if not path.exists():
        return
    raw_profile = json.loads(profile_path.read_text())
    ok, n_obj, n_build, err = lib3mf_read(path)
    check(ok and n_obj > 0, f"{tag}: lib3mf non-strict read: {n_obj} mesh objects, {n_build} build items {err}")

    data = load_bambu_3mf(path)
    pr = data["profile"]
    check(pr == raw_profile, f"{tag}: embedded profile == profiles/{profile_path.name}")

    # machine / process / filament configuration
    if tag == "0.4mm":
        expect = {
            "printer_settings_id": params.PRINTER_SETTINGS_ID_04,
            "printer_model": "Bambu Lab X2D",
            "printer_variant": "0.4",
            "nozzle_diameter": ["0.4", "0.4"],
            "extruder_nozzle_diameter": ["0.4", "0.4"],
            "max_layer_height": ["0.28", "0.28"],
            "min_layer_height": ["0.08", "0.08"],
            "print_settings_id": params.PRINT_SETTINGS_ID_04,
            "layer_height": "0.08",
            "initial_layer_print_height": "0.2",
            "line_width": "0.42",
            "outer_wall_line_width": "0.42",
            "inner_wall_line_width": "0.45",
            "initial_layer_line_width": "0.5",
            "wall_generator": "arachne",
            "wall_loops": "2",
            "sparse_infill_density": "100%",
            "sparse_infill_pattern": params.SPARSE_INFILL_PATTERN,
            "enable_support": "0",
            "enable_prime_tower": "0",
            "brim_type": "outer_only",
            "brim_width": "5",
            "min_feature_size": params.MIN_FEATURE_SIZE,
            "wall_transition_filter_deviation": params.WALL_TRANSITION_FILTER_DEVIATION,
            "filament_settings_id": [params.FILAMENT_SETTINGS_ID_04],
            "filament_type": ["PETG"],
            "filament_colour": ["#FFFFFF"],
            "filament_max_volumetric_speed": ["13", "21", "13", "15"],
            "nozzle_temperature": ["245", "250", "250", "250"],
            "nozzle_temperature_initial_layer": ["245", "245", "245", "245"],
            "filament_flow_ratio": ["0.95", "0.95", "0.95", "0.95"],
            "overhang_fan_speed": ["50"],
            "filament_self_index": ["1", "1", "1", "1"],
            "filament_diameter_map": ["0.4"],
            "print_compatible_printers": [params.PRINTER_SETTINGS_ID_04],
        }
        expected_outer_wall = ["60", "60", "50", "50"]
        forbidden = ("X2D 0.2 nozzle", "0.06mm Fine Detail @BBL X2D 0.2 nozzle")
    else:
        expect = {
            "printer_settings_id": params.PRINTER_SETTINGS_ID,
            "printer_model": "Bambu Lab X2D",
            "printer_variant": "0.2",
            "nozzle_diameter": ["0.2", "0.2"],
            "extruder_nozzle_diameter": ["0.2", "0.2"],
            "max_layer_height": ["0.14", "0.14"],
            "min_layer_height": ["0.04", "0.04"],
            "print_settings_id": params.PRINT_SETTINGS_ID,
            "layer_height": "0.06",
            "initial_layer_print_height": "0.1",
            "line_width": "0.22",
            "outer_wall_line_width": "0.22",
            "inner_wall_line_width": "0.22",
            "initial_layer_line_width": "0.25",
            "wall_generator": "arachne",
            "wall_loops": "4",
            "sparse_infill_density": "100%",
            "sparse_infill_pattern": params.SPARSE_INFILL_PATTERN,
            "enable_support": "0",
            "enable_prime_tower": "0",
            "brim_type": "outer_only",
            "brim_width": "5",
            "min_feature_size": params.MIN_FEATURE_SIZE,
            "wall_transition_filter_deviation": params.WALL_TRANSITION_FILTER_DEVIATION,
            "filament_settings_id": [params.FILAMENT_SETTINGS_ID],
            "filament_type": ["PETG"],
            "filament_colour": ["#FFFFFF"],
            "filament_max_volumetric_speed": ["1", "2", "0.5", "0.5"],
            "nozzle_temperature": ["245", "270", "250", "270"],
            "nozzle_temperature_initial_layer": ["245", "260", "245", "260"],
            "filament_flow_ratio": ["0.95", "0.95", "0.95", "0.95"],
            "overhang_fan_speed": ["90"],
            "filament_self_index": ["1", "1", "1", "1"],
            "filament_diameter_map": ["0.2"],
            "print_compatible_printers": [params.PRINTER_SETTINGS_ID],
        }
        expected_outer_wall = ["60", "120", "50", "50"]
        forbidden = ("X2D 0.4 nozzle", "0.20mm Standard @BBL X2D")
    for key, val in expect.items():
        check(pr.get(key) == val, f"{tag}: profile {key} == {val!r} (got {pr.get(key)!r})")

    variant_keys = [
        "outer_wall_speed", "inner_wall_speed", "initial_layer_speed", "top_surface_speed",
        "sparse_infill_speed", "bridge_speed", "travel_speed", "default_acceleration",
        "outer_wall_acceleration", "filament_preheat_temperature_delta", "slow_down_min_speed",
        "override_process_overhang_speed", "long_retractions_when_ec", "filament_extruder_variant",
        "print_extruder_variant", "filament_max_volumetric_speed", "nozzle_temperature",
    ]
    bad_len = [k for k in variant_keys if len(pr.get(k, [])) != 4]
    six = [k for k, v in pr.items() if isinstance(v, list) and len(v) == 6]
    check(not bad_len and not six, f"{tag}: profile extruder-variant arrays are 4-slot (2 extruders × direct/high-flow)")
    check(
        pr.get("outer_wall_speed") == expected_outer_wall
        and pr.get("filament_extruder_variant")
        == ["Direct Drive Standard", "Direct Drive High Flow", "Bowden Standard", "Bowden High Flow"],
        f"{tag}: profile speeds/variants: outer wall {pr.get('outer_wall_speed')}, direct std 60 mm/s",
    )
    text_blob = json.dumps(pr)
    check(
        all(token not in text_blob for token in forbidden),
        f"{tag}: profile contains no cross-nozzle X2D preset ids",
    )
    check(
        "X2D" in pr.get("machine_start_gcode", "") and "X2D" in pr.get("machine_end_gcode", ""),
        f"{tag}: machine g-code is the X2D start/end sequence",
    )

    # privacy sweep over text members
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        leaked = []
        for fn in names:
            if fn.endswith(".png"):
                continue
            txt = zf.read(fn).decode("utf-8", "ignore")
            if "/Users/" in txt or "/home/" in txt or "/Volumes/" in txt:
                leaked.append(fn)
    check(not leaked, f"{tag}: 3MF contains no private filesystem paths ({len(names)} members)")
    required = [
        "Metadata/plate_1.png", "Metadata/plate_2.png", "Metadata/plate_3.png",
        "Metadata/top_2.png", "Metadata/pick_2.png",
        "Metadata/top_3.png", "Metadata/pick_3.png",
        "Auxiliaries/.thumbnails/thumbnail_3mf.png",
    ]
    missing = [f for f in required if f not in names]
    check(not missing, f"{tag}: 3MF thumbnails/masks present ({missing or 'all'})")

    # plates & object membership
    exp_plates = [name for name, _ in params.PLATES]
    check(
        [p["name"] for p in data["plates"]] == exp_plates
        and [p["id"] for p in data["plates"]] == [1, 2, 3],
        f"{tag}: 3MF plates: {[p['name'] for p in data['plates']]}",
    )
    obj_by_id = data["objects"]
    plate_members = {}
    for p in data["plates"]:
        names_in_plate = []
        for inst in p["instances"]:
            names_in_plate.append(obj_by_id[inst["object_id"]]["name"])
        plate_members[p["name"]] = names_in_plate
        check(
            len(names_in_plate) == len(params.PLATES[p["id"] - 1][1]),
            f"plate '{p['name']}': {len(names_in_plate)} objects",
        )
    expected_members = {name: list(names) for name, names in params.PLATES}
    check(plate_members == expected_members, "each plate holds its exact part set in tip→tail order")
    n_expected = sum(len(names) for _, names in params.PLATES)
    check(
        len(data["objects"]) == n_expected and data["assemble_count"] == 2 * n_expected,
        f"{n_expected} plate duplicate objects / {2 * n_expected} assemble items "
        f"(got {len(data['objects'])}/{data['assemble_count']})",
    )

    # meshes: every 3MF part valid and matching the committed STL volume
    exp_vol = {p.name: source.print_volume(p) for p in params.ALL_PRINT_PARTS}
    bad_mesh = []
    part_total = 0
    for oid, obj in data["objects"].items():
        if len(obj["parts"]) != 1 or obj["parts"][0]["name"] != obj["name"]:
            bad_mesh.append(f"{oid}:part-name")
            continue
        part = obj["parts"][0]
        part_total += len(part["T"])
        st = analyze_tris(part["Vw"][part["T"]])
        vexp = exp_vol.get(obj["name"])
        if not (
            st["non_manifold"] == 0
            and st["bad_orientation"] == 0
            and st["degenerate"] == 0
            and vexp is not None
            and abs(st["volume"] - vexp) / vexp < 0.003
            and part["extruder"] == "1"
        ):
            bad_mesh.append(obj["name"])
    check(not bad_mesh, f"{tag}: 3MF meshes: {len(data['objects'])} objects, {part_total} tris, watertight & volume-matched {bad_mesh or ''}")

    # plate layout: inside bed, brims disjoint with clearance
    bed_w, bed_h = bambu3mf.bed_size(pr)
    bed = min(bed_w, bed_h)
    n_plates = len(data["plates"])
    for p in data["plates"]:
        ox, oy = bambu3mf.plate_origin(p["id"] - 1, n_plates, bed_w, bed_h)
        boxes = {}
        for inst in p["instances"]:
            obj = obj_by_id[inst["object_id"]]
            Vw = obj["parts"][0]["Vw"].copy()
            Vw[:, 0] -= ox
            Vw[:, 1] -= oy
            lo = Vw[:, :2].min(axis=0)
            hi = Vw[:, :2].max(axis=0)
            boxes[obj["name"]] = box(
                lo[0] - params.BRIM_WIDTH_MM,
                lo[1] - params.BRIM_WIDTH_MM,
                hi[0] + params.BRIM_WIDTH_MM,
                hi[1] + params.BRIM_WIDTH_MM,
            )
        inside = all(
            b.bounds[0] >= 2.0
            and b.bounds[1] >= 2.0
            and b.bounds[2] <= bed_w - 2.0
            and b.bounds[3] <= bed_h - 2.0
            for b in boxes.values()
        )
        check(inside, f"plate '{p['name']}': footprints + 5 mm brim inside bed with ≥2 mm margin")
        names_p = list(boxes)
        min_gap = 1e9
        overlaps = []
        for i in range(len(names_p)):
            for k in range(i + 1, len(names_p)):
                a, b = boxes[names_p[i]], boxes[names_p[k]]
                if a.intersects(b):
                    overlaps.append((names_p[i], names_p[k]))
                # axis-separated clear gap (positive = separate along at least one axis)
                dx = max(a.bounds[0] - b.bounds[2], b.bounds[0] - a.bounds[2])
                dy = max(a.bounds[1] - b.bounds[3], b.bounds[1] - a.bounds[3])
                min_gap = min(min_gap, max(dx, dy))
        check(
            not overlaps and min_gap >= 2.0,
            f"plate '{p['name']}': {len(names_p)} brim boxes disjoint, min clear gap {min_gap:.2f} mm (≥2)",
        )


def _bambu_cli() -> str | None:
    """Bambu Studio CLI binary if available (``BAMBU_STUDIO_CLI`` overrides)."""
    env = os.environ.get("BAMBU_STUDIO_CLI")
    if env == "0":
        return None
    if env:
        return env if Path(env).exists() else None
    cands = [
        Path("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"),
        Path("/Applications/Bambu Studio.app/Contents/MacOS/BambuStudio"),
    ]
    which = shutil.which("bambu-studio")
    if which:
        cands.append(Path(which))
    volumes = Path("/Volumes")
    if volumes.is_dir():
        for vol in sorted(volumes.iterdir()):
            cands.append(vol / "BambuStudio.app/Contents/MacOS/BambuStudio")
    for c in cands:
        if c.is_file():
            return str(c)
    return None


def check_bambu_cli() -> None:
    """Slice every plate of both projects with the real Bambu Studio CLI."""
    cli = _bambu_cli()
    if cli is None:
        note("Bambu Studio CLI not found — skipping slicer verification (set BAMBU_STUDIO_CLI)")
        return
    expected_objects = sum(len(names) for _, names in params.PLATES)
    for tag, filename, profile_path in params.PROJECT_FILES:
        path = PETG / filename
        if not path.exists():
            continue
        prof = json.loads(profile_path.read_text())
        exp_layer = float(prof["layer_height"])
        exp_walls = int(prof["wall_loops"])
        try:
            info = subprocess.run(
                [cli, "--info", str(path)], capture_output=True, text=True, timeout=120
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            check(False, f"{tag}: Bambu Studio CLI --info failed to run: {exc}")
            continue
        manifolds = info.stdout.count("manifold = yes")
        not_manifold = info.stdout.count("manifold = no")
        check(
            info.returncode == 0
            and manifolds == expected_objects
            and not_manifold == 0,
            f"{tag}: Bambu Studio CLI --info: {manifolds} objects manifold = yes, "
            f"{not_manifold} not, exit {info.returncode}",
        )
        with tempfile.TemporaryDirectory(prefix=f"gae_bolg_bambu_{tag}_") as td:
            for pi, (plate_name, names) in enumerate(params.PLATES, start=1):
                out = Path(td) / f"p{pi}"
                out.mkdir()
                try:
                    run = subprocess.run(
                        [cli, "--slice", str(pi), "--outputdir", str(out), str(path)],
                        capture_output=True,
                        text=True,
                        timeout=300,
                    )
                except (OSError, subprocess.TimeoutExpired) as exc:
                    check(False, f"{tag}: Bambu Studio CLI slice plate {pi} ({plate_name}): {exc}")
                    continue
                res_path = out / "result.json"
                if run.returncode != 0 or not res_path.exists():
                    msg = (run.stdout + run.stderr).strip().splitlines()
                    check(
                        False,
                        f"{tag}: Bambu Studio CLI slice plate {pi} ({plate_name}): exit {run.returncode}: "
                        + " | ".join(msg[:3]),
                    )
                    continue
                res = json.loads(res_path.read_text())
                sliced = res.get("sliced_plates") or [{}]
                sp = sliced[0]
                ft = sp.get("feature_type_times", {})
                objs = sp.get("objects", [])
                filaments = sp.get("filaments", [])
                good = (
                    res.get("error_string") == "Success."
                    and res.get("return_code") == 0
                    and sp.get("warning_message") == ""
                    and sp.get("id") == pi
                    and len(objs) == len(names)
                    and sorted(o["name"] for o in objs) == sorted(names)
                    and res.get("sparse_infill_density") == 100.0
                    and res.get("wall_loops") == exp_walls
                    and abs(float(res.get("layer_height", 0.0)) - exp_layer) < 1e-3
                    and not [k for k in ft if "support" in k.lower()]
                    and ft.get("Internal solid infill", 0.0) > 0.0
                    and len(filaments) == 1
                    and filaments[0].get("filament_id") == "GFG03"
                )
                grams = filaments[0].get("total_used_g", 0.0) if filaments else 0.0
                minutes = float(sp.get("main_predication", 0.0)) / 60.0
                check(
                    good,
                    f"{tag}: Bambu Studio CLI slice plate {pi} ({plate_name}): error_string="
                    f"{res.get('error_string')!r}, warning={sp.get('warning_message')!r}, "
                    f"{len(objs)} objects, {sp.get('triangle_count')} tris, "
                    f"{grams:.2f} g, est {minutes:.0f} min",
                )


def main() -> int:
    check_source()
    meshes = check_stls()
    if len(meshes) == len(params.ALL_PRINT_PARTS):
        check_details(meshes)
        check_assembly(meshes)
        check_heroic_head(meshes)
    for tag, filename, profile_path in params.PROJECT_FILES:
        check_3mf(tag, filename, profile_path)
    check_bambu_cli()
    return checker.finish()


if __name__ == "__main__":
    raise SystemExit(main())
