"""Reusable mesh/3MF verification helpers for print projects."""

from __future__ import annotations

import hashlib
import io
import json
import math
import struct
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.geometry import Polygon

from .geometry import max_inscribed_diameter

_3MF_NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
_3MF_PNS = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"


class Checker:
    """Collect pass/fail checks and print a summary in the project CLI style."""

    def __init__(self) -> None:
        self.results: list[tuple[bool, str]] = []

    def check(self, ok: bool, msg: str) -> bool:
        self.results.append((bool(ok), msg))
        print(("PASS  " if ok else "FAIL  ") + msg)
        return bool(ok)

    def note(self, msg: str) -> None:
        print("INFO  " + msg)

    def finish(self) -> int:
        failed = [m for ok, m in self.results if not ok]
        print()
        print(f"{len(self.results) - len(failed)}/{len(self.results)} checks passed")
        if failed:
            print("FAILED:")
            for m in failed:
                print("  -", m)
            return 1
        print("ALL CHECKS PASSED")
        return 0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ------------------------------------------------------------------ STL ----
def load_stl(path: Path):
    data = path.read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    dt = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec = np.frombuffer(data, dtype=dt, count=n, offset=84)
    return rec["v"].astype(float), len(data) == 84 + 50 * n


def analyze_tris(tris):
    tris = np.asarray(tris, dtype=float)
    flat = tris.reshape(-1, 3)
    keys = np.round(flat * 1e4).astype(np.int64)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    idx = inv.reshape(-1, 3)

    degenerate = int(
        np.sum(
            (idx[:, 0] == idx[:, 1])
            | (idx[:, 1] == idx[:, 2])
            | (idx[:, 2] == idx[:, 0])
        )
    )
    edges: dict[tuple[int, int], int] = {}
    for a, c, d in idx:
        for u, v in ((a, c), (c, d), (d, a)):
            key = (u, v) if u < v else (v, u)
            sgn = 1 if u < v else -1
            edges[key] = edges.get(key, 0) + sgn
    bad_edges = sum(1 for v in edges.values() if v != 0)
    counts: dict[tuple[int, int], int] = {}
    for a, c, d in idx:
        for u, v in ((a, c), (c, d), (d, a)):
            key = (u, v) if u < v else (v, u)
            counts[key] = counts.get(key, 0) + 1
    non_manifold = sum(1 for v in counts.values() if v != 2)

    vol = float(
        np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum()
        / 6.0
    )
    lo = flat.min(axis=0)
    hi = flat.max(axis=0)
    zlo = float(lo[2])

    # FDM printability: bed contact and downward overhang audit from triangles.
    cr = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(2.0 * area, 1e-12)
    bed = (tris[:, :, 2].max(axis=1) < zlo + 1e-3) & (area > 1e-9)
    bed_area = float(area[bed].sum())
    if bed.any():
        bv = tris[bed].reshape(-1, 3)
        bed_ext = (float(np.ptp(bv[:, 0])), float(np.ptp(bv[:, 1])))
    else:
        bed_ext = (0.0, 0.0)
    cen = tris.mean(axis=1)
    down = (~bed) & (nz < -1e-9) & (cen[:, 2] > zlo + 0.02)
    oa = np.degrees(np.arcsin(np.clip(-nz, 0.0, 1.0)))
    bad_overhang = down & (area > 0.3) & (oa > 55.0)
    small_down = down & (area > 0.05)
    max_down = float(oa[small_down].max()) if small_down.any() else 0.0

    return {
        "n": len(tris),
        "degenerate": degenerate,
        "non_manifold": non_manifold,
        "bad_orientation": bad_edges,
        "volume": vol,
        "bbox": (lo, hi),
        "extent": hi - lo,
        "min_z": float(lo[2]),
        "bed_area": bed_area,
        "bed_ext": bed_ext,
        "overhang_bad_count": int(bad_overhang.sum()),
        "overhang_bad_area": float(area[bad_overhang].sum()),
        "max_down_angle": max_down,
    }


def analyze_stl(path: Path):
    tris, size_ok = load_stl(path)
    return {**analyze_tris(tris), "size_ok": size_ok}


# ------------------------------------------------------------------ 3MF ----
def load_bambu_3mf(path: Path) -> dict:
    """Parse a Bambu Studio project 3MF: world meshes, plates, objects, profile."""
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        root = ET.fromstring(zf.read("3D/3dmodel.model"))
        ms = ET.fromstring(zf.read("Metadata/model_settings.config"))
        profile = json.loads(zf.read("Metadata/project_settings.config"))
        rels3 = ET.fromstring(zf.read("3D/_rels/3dmodel.model.rels"))
        rels0 = ET.fromstring(zf.read("_rels/.rels"))

        # Production extension: outer root object -> (external file, inner id)
        comps: dict[int, list[tuple[str, int]]] = {}
        for el in root.findall("m:resources/m:object", _3MF_NS):
            comp_list = []
            for comp in el.findall("m:components/m:component", _3MF_NS):
                comp_list.append(
                    (
                        comp.get("{" + _3MF_PNS + "}path").lstrip("/"),
                        int(comp.get("objectid")),
                    )
                )
            if comp_list:
                comps[int(el.get("id"))] = comp_list

        local: dict[tuple[str, int], tuple[np.ndarray, np.ndarray]] = {}
        for fname in sorted({p for comp_list in comps.values() for p, _ in comp_list}):
            mroot = ET.fromstring(zf.read(fname))
            for ob in mroot.findall("m:resources/m:object", _3MF_NS):
                iid = int(ob.get("id"))
                vs = ob.findall("m:mesh/m:vertices/m:vertex", _3MF_NS)
                ts = ob.findall("m:mesh/m:triangles/m:triangle", _3MF_NS)
                V = np.array(
                    [[float(v.get("x")), float(v.get("y")), float(v.get("z"))] for v in vs],
                    dtype=float,
                )
                T = np.array(
                    [[int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))] for t in ts],
                    dtype=int,
                )
                local[(fname, iid)] = (V, T)

        build: list[tuple[int, np.ndarray]] = []
        for it in root.findall("m:build/m:item", _3MF_NS):
            M = np.array(
                [float(x) for x in it.get("transform").split()], dtype=float
            ).reshape(4, 3)
            build.append((int(it.get("objectid")), M))

        ms_objs: dict[int, dict] = {}
        for ob in ms.findall("object"):
            oid = int(ob.get("id"))
            md = {}
            for m in ob.findall("metadata"):
                key = m.get("key")
                if key:
                    md[key] = m.get("value")
            parts_meta = {}
            for part in ob.findall("part"):
                part_md = {}
                for m in part.findall("metadata"):
                    key = m.get("key")
                    if key:
                        part_md[key] = m.get("value")
                parts_meta[int(part.get("id"))] = {
                    "name": part_md.get("name", ""),
                    "extruder": part_md.get("extruder"),
                }
            ms_objs[oid] = {
                "name": md.get("name", ""),
                "extruder": md.get("extruder"),
                "settings": {k: v for k, v in md.items() if k not in ("name", "extruder")},
                "parts": parts_meta,
            }

        plates = []
        for pl in ms.findall("plate"):
            md = {
                m.get("key"): m.get("value")
                for m in pl.findall("metadata")
                if m.get("key")
            }
            inst = []
            for mi in pl.findall("model_instance"):
                d = {
                    m.get("key"): m.get("value")
                    for m in mi.findall("metadata")
                    if m.get("key")
                }
                inst.append(
                    {
                        "object_id": int(d["object_id"]),
                        "instance_id": int(d.get("instance_id", 0)),
                        "identify_id": int(d.get("identify_id", 0)),
                    }
                )
            plates.append(
                {
                    "id": int(md["plater_id"]),
                    "name": md.get("plater_name", ""),
                    "metadata": md,
                    "instances": inst,
                }
            )

        objects: dict[int, dict] = {}
        for oid, M in build:
            mo = ms_objs.get(oid, {})
            meta_parts = mo.get("parts", {})
            obj_parts = []
            for cpath, iid in comps[oid]:
                if (cpath, iid) not in local:
                    raise KeyError(f"object {oid}: missing mesh {cpath} id {iid}")
                V, T = local[(cpath, iid)]
                Vw = np.c_[V, np.ones(len(V))] @ M
                pm = meta_parts.get(iid, {})
                obj_parts.append(
                    {
                        "inner_id": iid,
                        "name": pm.get("name", ""),
                        "extruder": pm.get("extruder"),
                        "path": cpath,
                        "V": V,
                        "T": T,
                        "Vw": Vw,
                    }
                )
            objects[oid] = {
                "outer_id": oid,
                "name": mo.get("name", ""),
                "extruder": mo.get("extruder"),
                "settings": mo.get("settings", {}),
                "parts": obj_parts,
                "transform": M,
            }

        return {
            "names": names,
            "root": root,
            "root_rels": {r.get("Target").lstrip("/") for r in rels0},
            "rels3": {r.get("Target").lstrip("/") for r in rels3},
            "profile": profile,
            "comps": comps,
            "build_order": [oid for oid, _ in build],
            "objects": objects,
            "plates": plates,
            "ms_objs": ms_objs,
            "assemble_count": len(ms.findall("assemble/assemble_item")),
        }


def lib3mf_read(path: Path) -> tuple[bool, int, int, str]:
    """Read with lib3mf (non-strict: Bambu project metadata is non-core)."""
    import lib3mf

    try:
        wrapper = lib3mf.get_wrapper()
        model = wrapper.CreateModel()
        reader = model.QueryReader("3mf")
        reader.SetStrictModeActive(False)
        reader.ReadFromFile(str(path))
        return True, model.GetMeshObjects().Count(), model.GetBuildItems().Count(), ""
    except Exception as exc:  # noqa: BLE001 - report any parse failure as failed check
        return False, 0, 0, str(exc)


def check_stl(
    checker: Checker,
    folder: Path,
    name: str,
    *,
    expect_extent: tuple[float, float, float] | None = None,
    tol: float = 0.06,
):
    rel = f"{folder.name}/{name}"
    path = folder / name
    if not path.exists():
        checker.check(False, f"{rel}: missing")
        return None
    st = analyze_stl(path)
    ok_basic = (
        st["size_ok"]
        and st["degenerate"] == 0
        and st["non_manifold"] == 0
        and st["bad_orientation"] == 0
        and st["volume"] > 0
    )
    checker.check(
        ok_basic,
        f"{rel}: {st['n']} tris, watertight={st['non_manifold'] == 0}, "
        f"consistent_normals={st['bad_orientation'] == 0}, vol={st['volume']:.0f} mm³",
    )
    checker.check(
        abs(st["min_z"]) < 0.01,
        f"{rel}: rests on bed (min z = {st['min_z']:.4f})",
    )
    xy = st["extent"][:2]
    checker.check(max(xy) <= 300.0, f"{rel}: footprint {xy[0]:.1f}×{xy[1]:.1f} mm fits bed")
    if expect_extent is not None:
        ok = all(abs(a - e) <= tol for a, e in zip(st["extent"], expect_extent))
        checker.check(
            ok,
            f"{rel}: bbox {tuple(round(float(x), 2) for x in st['extent'])} ~ {expect_extent}",
        )
    return st


# ------------------------------------------------------------- geometry ----
def counter_widths(geom) -> list[float]:
    """Max-inscribed diameter of every interior hole in a shapely geometry."""
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    return [
        max_inscribed_diameter(Polygon(ring))
        for p in polys
        for ring in p.interiors
    ]


def raster_opening_loss(geom, width_mm: float, px: float = 40.0) -> tuple[float, float]:
    """Largest / total disconnected area lost when opening at ``width_mm``.

    Simulates 0.4 mm FDM line widths: features thinner than ``width_mm``
    disappear; compact corner-rounding slivers stay small.  Returns
    (largest lost component mm², total lost mm²).
    """
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    losses: list[float] = []
    total = 0.0
    r_px = width_mm / 2.0 * px
    for p in polys:
        minx, miny, maxx, maxy = p.bounds
        pad = 0.6
        W = int(math.ceil((maxx - minx + 2 * pad) * px))
        H = int(math.ceil((maxy - miny + 2 * pad) * px))
        img = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(img)

        def tx(pts):
            return [
                ((x - minx + pad) * px, (H - 1) - (y - miny + pad) * px)
                for x, y in pts
            ]

        d.polygon(tx(p.exterior.coords), fill=255)
        for r in p.interiors:
            d.polygon(tx(r.coords), fill=0)
        mask = np.array(img) > 0
        dist = ndimage.distance_transform_edt(mask)
        eroded = dist > r_px
        if eroded.any():
            dback = ndimage.distance_transform_edt(~eroded)
            opened = dback <= r_px
            lost = mask & ~opened
        else:
            lost = mask
        lab, n = ndimage.label(lost)
        if n:
            sizes = ndimage.sum(lost, lab, range(1, n + 1)) / (px * px)
            losses.append(float(sizes.max()))
            total += float(sizes.sum())
        else:
            losses.append(0.0)
    return (max(losses) if losses else 0.0), total
