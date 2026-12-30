"""Verify generated Baiqi nameplate parts (geometry + exported STL files)."""

from __future__ import annotations

import io
import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import build123d as b
import numpy as np
from PIL import Image
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from printkit import glyphs
from printkit.geometry import max_inscribed_diameter
from printkit.checking import (
    Checker,
    analyze_stl,
    analyze_tris,
    check_stl as _check_stl,
    counter_widths,
    lib3mf_read,
    load_bambu_3mf,
    load_stl,
    raster_opening_loss,
    sha256,
)

from . import build, params
from .parts import gauge, nameplate

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

checker = Checker()
check = checker.check
note = checker.note


def check_stl(folder: Path, name: str, **kwargs):
    return _check_stl(checker, folder, name, **kwargs)


def _polygons(geom) -> list[Polygon]:
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    out = []
    for g in geom.geoms:
        out.extend(_polygons(g))
    return out


def downward_overhang_stats(folder: Path, name: str) -> dict:
    """Aggregate downward-facing area across all non-bed triangles."""
    tris, _size_ok = load_stl(folder / name)
    cr = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(2.0 * area, 1e-12)
    cen = tris.mean(axis=1)
    zlo = float(tris[:, :, 2].min())
    bed = (tris[:, :, 2].max(axis=1) < zlo + 1e-3) & (area > 1e-9)
    down = (~bed) & (nz < -1e-6) & (cen[:, 2] > zlo + 0.02)
    angles = np.degrees(np.arcsin(np.clip(-nz[down], 0.0, 1.0)))
    areas = area[down]
    gt55 = angles > 55.0
    gt85 = angles > 85.0
    return {
        "down_area": float(areas.sum()),
        "gt55": float(areas[gt55].sum()),
        "gt55_max": float(angles[gt55].max()) if gt55.any() else 0.0,
        "gt55_min": float(angles[gt55].min()) if gt55.any() else 0.0,
        "mid55_85": float(areas[gt55 & ~gt85].sum()),
        "angle_min": float(angles.min()) if angles.size else 0.0,
        "z_min": float(cen[down, 2].min()) if down.any() else 0.0,
        "z_max": float(cen[down, 2].max()) if down.any() else 0.0,
    }


_3MF_NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
_3MF_PNS = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# Official Bambu Studio v02.09.02.65 X2D filament presets embedded per folder.
# Single-filament project: one main-material preset on the main nozzle.
EXPECTED_FILAMENT = {
    "PETG": {
        "settings_id": "Bambu PETG Matte @BBL X2D 0.4 nozzle",
        "type": "PETG",
        "ids": ["GFG03"],
        "vendor": ["Bambu Lab"],
        "nozzle": ["245", "250", "250", "250", "250", "250"],
        "nozzle_initial": ["245"] * 6,
        "bed": ["70"],
        "max_vol": ["13", "21", "21", "13", "15", "15"],
        "fan_max": ["60"],
        "fan_min": ["30"],
        "chamber": ["0"],
        "air": ["0"],
        "tower_temp": ["250"],
    },
    "ABS": {
        "settings_id": "Bambu ABS @BBL X2D 0.4 nozzle",
        "type": "ABS",
        "ids": ["GFB00"],
        "vendor": ["Bambu Lab"],
        "nozzle": ["270"] * 6,
        "nozzle_initial": ["260"] * 6,
        "bed": ["90"],
        "max_vol": ["16", "25", "40", "16", "18", "18"],
        "fan_max": ["60"],
        "fan_min": ["10"],
        "chamber": ["65"],
        "air": ["1"],
        "tower_temp": ["270"],
    },
}


def main() -> int:
    parts = build.build_all()
    plate = parts["plate_seated"]
    plate_print = parts["plate_print"]
    tiles_seated = parts["tiles_seated"]
    layout = parts["layout"]
    w, h, t = params.PLATE_W, params.PLATE_H, params.PLATE_T
    views = {mat: build.material_view(parts, mat) for mat in params.MATERIAL_ORDER}
    tile_meta = nameplate.letter_tiles()
    tile_piece_map = {
        k: [t.ink for t in v] for k, v in tile_meta.items()
    }
    tile_pocket_map = nameplate.tile_pockets()
    tile_groove_map = nameplate.contour_grooves()
    tile_bounds = {
        k: unary_union(v).bounds for k, v in tile_piece_map.items()
    }

    # ---- shared topology ----
    check(
        len(plate.solids()) == 1 and plate.is_valid,
        f"plate solid: single valid solid, vol={plate.volume:.0f} mm³",
    )
    expected_pieces = {"title": 3, "name": 2}
    for key in ("title", "name"):
        comp = parts["tiles_print"][key]
        solids = comp.solids()
        ok = len(solids) == expected_pieces[key] and all(
            abs(s.bounding_box().min.Z) < 1e-6
            and abs(s.bounding_box().max.Z - params.TILE_T) < 1e-4
            for s in solids
        )
        check(
            ok,
            f"{key} keyed ink tiles: {len(solids)} connected solids in z 0..{params.TILE_T} "
            f"(expected {expected_pieces[key]}; hidden seat {params.TILE_BACKING_T} + "
            f"relief {params.LETTER_RELIEF})",
        )
    check(
        len(parts["tiles_seated"]["title"].solids()) == expected_pieces["title"]
        and len(parts["tiles_seated"]["name"].solids()) == expected_pieces["name"],
        "seated keyed ink tiles: 3 title solids + 2 name solids "
        "(走+己 joined in 起 by the hidden 0.4 mm bottom bridge)",
    )

    # ---- exported STLs + FDM printability per material ----
    bed_min = {
        "plate.stl": 2000.0,
        "test_plate.stl": 600.0,
        "plug_hub.stl": 55.0,
        "peg_gauge.stl": 2000.0,
        "title.stl": 300.0,
        "name.stl": 180.0,
    }
    st_by_mat: dict[str, dict[str, dict | None]] = {}
    for mat in params.MATERIAL_ORDER:
        folder = DIST / mat
        check(folder.is_dir(), f"dist/{mat}/ exists")
        sts = {
            "plate.stl": check_stl(
                folder, "plate.stl", expect_extent=(w, h, t + params.BORDER_H), tol=0.08
            ),
            "test_plate.stl": check_stl(
                folder,
                "test_plate.stl",
                expect_extent=(params.TEST_PLATE_W, params.TEST_PLATE_H, t),
                tol=0.05,
            ),
            "plug_hub.stl": check_stl(folder, "plug_hub.stl"),
            "title.stl": check_stl(
                folder,
                "title.stl",
                expect_extent=(
                    tile_bounds["title"][2] - tile_bounds["title"][0],
                    tile_bounds["title"][3] - tile_bounds["title"][1],
                    params.TILE_T,
                ),
                tol=0.1,
            ),
            "name.stl": check_stl(
                folder,
                "name.stl",
                expect_extent=(
                    tile_bounds["name"][2] - tile_bounds["name"][0],
                    tile_bounds["name"][3] - tile_bounds["name"][1],
                    params.TILE_T,
                ),
                tol=0.1,
            ),
            "peg_gauge.stl": check_stl(
                folder,
                "peg_gauge.stl",
                expect_extent=(
                    gauge.gauge_bar_length(),
                    params.GAUGE_BAR_W,
                    params.GAUGE_BAR_H + params.COLLAR_T + params.PEG_LEN,
                ),
                tol=0.08,
            ),
        }
        st_by_mat[mat] = sts

        hub_st = sts["plug_hub.stl"]
        if hub_st is not None:
            foot_w = params.FLANGE_W
            foot_d = params.FLANGE_T / math.cos(params.LEAN_RAD)
            check(
                abs(hub_st["extent"][0] - foot_w) < 0.05,
                f"[{mat}] plug_hub.stl: width {hub_st['extent'][0]:.2f} == flange {foot_w:.0f}",
            )
            check(
                hub_st["min_z"] < 0.01 and hub_st["extent"][2] < 25,
                f"[{mat}] plug_hub.stl: compact peg-up print",
            )
            check(
                abs(hub_st["bed_ext"][0] - foot_w) < 0.1
                and abs(hub_st["bed_ext"][1] - foot_d) < 0.2,
                f"[{mat}] plug_hub.stl: flat flange foot "
                f"{hub_st['bed_ext'][0]:.1f}×{hub_st['bed_ext'][1]:.2f} mm "
                f"(expected {foot_w:.0f}×{foot_d:.2f})",
            )

        for fname, st in sts.items():
            if st is None:
                continue
            check(
                st["bed_area"] >= bed_min[fname],
                f"[{mat}] {fname}: bed contact {st['bed_area']:.0f} mm² >= {bed_min[fname]:.0f}",
            )
            ov = downward_overhang_stats(folder, fname)
            if fname == "plug_hub.stl":
                check(
                    st["overhang_bad_count"] == 0
                    and ov["mid55_85"] <= 0.01
                    and ov["gt55"] <= 5.5
                    and ov["gt55_min"] >= 89.0,
                    f"[{mat}] {fname}: no supports needed — flange 15° / collar "
                    f"45° slopes; no 55–85° overhang; only 0.25 mm barb + slot "
                    f"ledges at {ov['gt55_min']:.0f}–{ov['gt55_max']:.0f}° total "
                    f"{ov['gt55']:.2f} mm²",
                )
            elif fname == "peg_gauge.stl":
                check(
                    st["overhang_bad_count"] == 0
                    and ov["mid55_85"] <= 0.01
                    and ov["gt55"] <= 46.0
                    and ov["gt55_min"] >= 89.0,
                    f"[{mat}] {fname}: no supports needed — 45.7° collar cones; "
                    f"no 55–85° overhang; only 0.25 mm barb ledges at "
                    f"{ov['gt55_min']:.0f}–{ov['gt55_max']:.0f}° total "
                    f"{ov['gt55']:.2f} mm²",
                )
            elif fname in ("title.stl", "name.stl"):
                key = "title" if fname == "title.stl" else "name"
                allowed = sum(
                    Point(*tile.key_xy)
                    .buffer(params.KEY_HOLE_D / 2.0, quad_segs=params.TILE_QUAD_SEGS)
                    .area
                    for tile in tile_meta[key]
                )
                check(
                    ov["mid55_85"] <= 0.01
                    and abs(ov["down_area"] - allowed) <= 0.08
                    and ov["angle_min"] >= 89.0
                    and ov["z_min"] >= params.KEY_HOLE_DEPTH - 0.08
                    and ov["z_max"] <= params.KEY_HOLE_DEPTH + 0.08,
                    f"[{mat}] {fname}: no supports — only hidden key-hole roof "
                    f"bridges at z={params.KEY_HOLE_DEPTH:.1f} mm "
                    f"(Ø{params.KEY_HOLE_D:.1f} × {len(tile_meta[key])}, "
                    f"{ov['down_area']:.2f} mm², all 90°)",
                )
            else:
                check(
                    st["overhang_bad_count"] == 0
                    and ov["down_area"] <= 0.01
                    and st["max_down_angle"] <= 0.1,
                    f"[{mat}] {fname}: flat print — zero downward overhang faces "
                    f"(area {ov['down_area']:.3f} mm²)",
                )
        for label in ("title.stl", "name.stl"):
            st = sts[label]
            if st is not None:
                check(
                    abs(st["extent"][2] - params.TILE_T) < 0.02,
                    f"[{mat}] {label}: tile print thickness {st['extent'][2]:.2f} == {params.TILE_T}",
                )
        check(
            (folder / "plate_seated.step").exists()
            and (folder / "nameplate_assembled.step").exists()
            and (folder / "plug_hub.step").exists(),
            f"[{mat}] STEP files exported (plate_seated, plug_hub, nameplate_assembled)",
        )
        check(
            not any((folder / old).exists() for old in build.OBSOLETE_MATERIAL_FILES),
            f"[{mat}] obsolete PLA carrier STLs removed from dist/{mat}",
        )

        # ---- 3MF: Bambu Studio project, 5 plates, 8 objects / 14 parts ----
        p3 = folder / "nameplate_print.3mf"
        check(p3.exists(), f"[{mat}] nameplate_print.3mf exists")
        if p3.exists():
            hub_print = parts["materials"][mat]["hub_print"]
            info = load_bambu_3mf(p3)
            expected_names = [
                "plate",
                "title_tile",
                "name_tile",
                "plug_hub",
            ]
            objs = info["objects"]
            got_names = [objs[oid]["name"] for oid in info["build_order"]]
            all_parts = [p for ob in objs.values() for p in ob["parts"]]
            check(
                got_names == expected_names * 2
                and len(objs) == 8
                and len(all_parts) == 14,
                f"[{mat}] 3MF project: 8 objects / 14 parts (plate + 3 title keyed "
                f"tiles + 2 name keyed tiles + hub, duplicated on all-parts plate); "
                f"objects {got_names}",
            )
            ok, nmesh, nitem, err = lib3mf_read(p3)
            check(
                ok and nitem == 8 and nmesh == 14,
                f"[{mat}] 3MF reads in lib3mf (non-strict): {nmesh} meshes, {nitem} items"
                + (f" ({err})" if err else ""),
            )

            # project structure / Bambu metadata
            vals = {m.get("name"): m.text for m in info["root"].findall("m:metadata", _3MF_NS)}
            check(
                str(vals.get("Application", "")).startswith("BambuStudio-")
                and vals.get("BambuStudio:3mfVersion") == "1",
                f"[{mat}] 3MF root metadata: Application={vals.get('Application')}, "
                f"BambuStudio:3mfVersion={vals.get('BambuStudio:3mfVersion')}",
            )
            check(
                all(t in info["names"] for t in info["rels3"])
                and all(t in info["names"] for t in info["root_rels"])
                and                 all(
                    p in info["names"]
                    for comp_list in info["comps"].values()
                    for p, _ in comp_list
                )
                and "Metadata/project_settings.config" in info["names"]
                and "Metadata/model_settings.config" in info["names"]
                and "Metadata/slice_info.config" in info["names"],
                f"[{mat}] 3MF package: relationships + object files + configs present",
            )
            with zipfile.ZipFile(p3) as zf:
                ET.fromstring(zf.read("Metadata/slice_info.config"))
                content_types = zf.read("[Content_Types].xml")
            check(
                b'Extension="png"' in content_types and b'Extension="model"' in content_types,
                f"[{mat}] 3MF slice_info parses + Content_Types declares png/model",
            )
            check(
                info["assemble_count"] == 16,
                f"[{mat}] 3MF assemble_items {info['assemble_count']} (8 objects, "
                f"multi-part contour tile objects grouped)",
            )
            with zipfile.ZipFile(p3) as zf:
                uuid_vals = []
                for zname in zf.namelist():
                    if zname.endswith(".model") or zname == "Metadata/model_settings.config":
                        zroot = ET.fromstring(zf.read(zname))
                        for zel in zroot.iter():
                            for zk, zv in zel.attrib.items():
                                if zk.lower().split("}")[-1] == "uuid":
                                    uuid_vals.append(zv)
            check(
                len(uuid_vals) > 0 and len(set(uuid_vals)) == len(uuid_vals),
                f"[{mat}] 3MF object/component/part UUIDs unique "
                f"({len(uuid_vals)} attributes, {len(set(uuid_vals))} unique)",
            )
            check(
                json.loads(build.BAMBU_PROFILES[mat].read_text()) == info["profile"],
                f"[{mat}] 3MF project_settings matches bambu_profile_{mat}.json",
            )

            prof = info["profile"]
            check(
                prof.get("printer_model") == "Bambu Lab X2D"
                and prof.get("printer_variant") == "0.4"
                and prof.get("printer_settings_id") == "Bambu Lab X2D 0.4 nozzle"
                and prof.get("nozzle_diameter") == ["0.4", "0.4"]
                and prof.get("extruder_nozzle_diameter") == ["0.4", "0.4"],
                f"[{mat}] 3MF printer profile: {prof.get('printer_settings_id')}, "
                f"nozzle {prof.get('nozzle_diameter')}",
            )
            check(
                prof.get("curr_bed_type") == "Textured PEI Plate",
                f"[{mat}] 3MF build plate: {prof.get('curr_bed_type')}",
            )
            check(
                prof.get("print_settings_id") == "0.20mm Standard @BBL X2D"
                and prof.get("layer_height") == "0.2"
                and prof.get("initial_layer_print_height") == "0.2",
                f"[{mat}] 3MF process: {prof.get('print_settings_id')}, "
                f"layer={prof.get('layer_height')}, 1st={prof.get('initial_layer_print_height')}",
            )
            check(
                prof.get("enable_support") == "0"
                and prof.get("wall_generator") == "arachne"
                and prof.get("wall_loops") == "3"
                and prof.get("top_shell_layers") == "5"
                and prof.get("bottom_shell_layers") == "3"
                and prof.get("sparse_infill_density") == "20%"
                and prof.get("sparse_infill_pattern") == "grid",
                f"[{mat}] 3MF process overrides clean (supports off, Arachne, 5/3 shells, 20% grid)",
            )
            ef = EXPECTED_FILAMENT[mat]
            check(
                prof.get("filament_type") == [ef["type"]]
                and prof.get("filament_settings_id") == [ef["settings_id"]]
                and prof.get("default_filament_profile") == [ef["settings_id"]]
                and prof.get("filament_ids") == ef["ids"]
                and prof.get("filament_vendor") == ef["vendor"]
                and prof.get("filament_colour") == ["#FFFFFF"]
                and prof.get("filament_multi_colour") == ["#FFFFFF"],
                f"[{mat}] 3MF single filament preset: {prof.get('filament_settings_id')} "
                f"ids {prof.get('filament_ids')}, type {prof.get('filament_type')}",
            )
            check(
                prof.get("filament_map") == ["1"]
                and prof.get("filament_map_mode") == "Auto For Flush"
                and prof.get("filament_nozzle_map") == ["1"]
                and prof.get("filament_volume_map") == ["0"]
                and prof.get("filament_diameter_map") == ["0.4"]
                and prof.get("filament_self_index") == ["1"] * 6
                and len(prof.get("filament_extruder_variant", [])) == 6
                and prof.get("flush_volumes_matrix") == ["0", "0"]
                and prof.get("flush_volumes_vector") == ["140", "140"]
                and len(prof.get("different_settings_to_system", [])) == 3
                and len(prof.get("wipe_tower_x", [])) == 5
                and len(prof.get("wipe_tower_y", [])) == 5,
                f"[{mat}] 3MF single-filament profile arrays: one slot, 6 variants, "
                f"5 plate entries",
            )
            check(
                prof.get("enable_prime_tower") == "0",
                f"[{mat}] 3MF prime tower disabled (single material)",
            )
            check(
                prof.get("nozzle_temperature") == ef["nozzle"]
                and prof.get("nozzle_temperature_initial_layer") == ef["nozzle_initial"]
                and prof.get("textured_plate_temp") == ef["bed"]
                and prof.get("textured_plate_temp_initial_layer") == ef["bed"]
                and prof.get("filament_max_volumetric_speed") == ef["max_vol"]
                and prof.get("filament_flow_ratio") == ["0.95"] * 6
                and prof.get("fan_max_speed") == ef["fan_max"]
                and prof.get("fan_min_speed") == ef["fan_min"]
                and prof.get("chamber_temperatures") == ef["chamber"]
                and prof.get("activate_air_filtration") == ef["air"]
                and prof.get("filament_tower_interface_print_temp") == ef["tower_temp"],
                f"[{mat}] 3MF filament values: nozzle {prof.get('nozzle_temperature')}, "
                f"bed {prof.get('textured_plate_temp')}, "
                f"maxvol {prof.get('filament_max_volumetric_speed')}",
            )
            check(
                not any(
                    other in json.dumps(v)
                    for k, v in prof.items()
                    if k.startswith("filament_")
                    for other in (
                        ("ABS", "PLA") if ef["type"] == "PETG" else ("PETG", "PLA")
                    )
                )
                and not any(
                    "PLA Basic" in json.dumps(v)
                    for v in prof.values()
                ),
                f"[{mat}] 3MF has no PLA/other-material filament values",
            )
            corners = [tuple(float(v) for v in c.split("x")) for c in prof["printable_area"]]
            xs = [c[0] for c in corners]
            ys = [c[1] for c in corners]
            bed_w, bed_h = max(xs) - min(xs), max(ys) - min(ys)
            check(
                bed_w == 256.0 and bed_h == 256.0,
                f"[{mat}] 3MF printable bed {bed_w:.0f}×{bed_h:.0f} mm",
            )

            # plates: names, membership, order
            plates = info["plates"]
            expected_plate_names = [
                "Plate base",
                "Title tile",
                "Name tile",
                "Plug hub",
                "All parts (one plate)",
            ]
            check(
                [pl["id"] for pl in plates] == [1, 2, 3, 4, 5]
                and [pl["name"] for pl in plates] == expected_plate_names,
                f"[{mat}] 3MF has 5 plates: {[pl['name'] for pl in plates]}",
            )
            expected_plate_objs = [
                ["plate"],
                ["title_tile"],
                ["name_tile"],
                ["plug_hub"],
                ["plate", "title_tile", "name_tile", "plug_hub"],
            ]
            plate_of: dict[int, int] = {}
            for pi, (pl, exp_names) in enumerate(zip(plates, expected_plate_objs)):
                inst = pl["instances"]
                got_here = [objs[i["object_id"]]["name"] for i in inst]
                check(
                    got_here == exp_names and all(i["instance_id"] == 0 for i in inst),
                    f"[{mat}] 3MF plate {pl['id']} ({pl['name']}) holds {got_here}",
                )
                ids_here = [i["identify_id"] for i in inst]
                check(
                    len(set(ids_here)) == len(ids_here) and all(1 <= v <= 255 for v in ids_here),
                    f"[{mat}] 3MF plate {pl['id']} identify_ids {ids_here} unique",
                )
                md = pl["metadata"]
                check(
                    "filament_map_mode" not in md
                    and "filament_maps" not in md
                    and "filament_volume_maps" not in md,
                    f"[{mat}] 3MF plate {pl['id']}: no multi-filament map metadata (single material)",
                )
                for i in inst:
                    plate_of[i["object_id"]] = pi
            check(
                set(plate_of) == set(objs),
                f"[{mat}] 3MF every object on exactly one plate ({len(plate_of)}/{len(objs)})",
            )

            # transforms / plate grid: cols=ceil(sqrt(5))=3, stride=bed*1.2
            cols = int(math.ceil(math.sqrt(len(plates))))
            stride_x, stride_y = bed_w * 1.2, bed_h * 1.2
            origins = {
                pi: ((pi % cols) * stride_x, -(pi // cols) * stride_y)
                for pi in range(len(plates))
            }
            check(
                cols == 3
                and origins[0] == (0.0, 0.0)
                and origins[1] == (307.2, 0.0)
                and origins[2] == (614.4, 0.0)
                and origins[3] == (0.0, -307.2)
                and origins[4] == (307.2, -307.2),
                f"[{mat}] 3MF plate origins match PartPlate grid: {sorted(origins.values())}",
            )

            # per-object mesh/volume/size/placement
            expected_shapes = {
                "plate": parts["plate_print"],
                "plug_hub": hub_print,
            }
            for key in ("title", "name"):
                for i, shape in enumerate(parts["tile_pieces_print"][key]):
                    expected_shapes[f"{key}_tile_{i + 1}"] = shape

            checked_parts: dict[tuple[int, str], dict] = {}
            tol = 0.05
            for oid, ob in objs.items():
                pi = plate_of[oid]
                ox, oy = origins[pi]
                if ob["name"] in ("title_tile", "name_tile"):
                    got = [
                        (
                            float(p["Vw"][:, 0].min()),
                            float(p["Vw"][:, 0].max()),
                            float(p["Vw"][:, 1].min()),
                            float(p["Vw"][:, 1].max()),
                        )
                        for p in ob["parts"]
                    ]
                    exp = []
                    for p in ob["parts"]:
                        bb = expected_shapes[p["name"]].bounding_box()
                        exp.append((bb.min.X, bb.max.X, bb.min.Y, bb.max.Y))
                    rel_got = [
                        (g[0] - got[0][0], g[1] - got[0][0], g[2] - got[0][2], g[3] - got[0][2])
                        for g in got
                    ]
                    rel_exp = [
                        (e[0] - exp[0][0], e[1] - exp[0][0], e[2] - exp[0][2], e[3] - exp[0][2])
                        for e in exp
                    ]
                    deltas = [
                        abs(a - b)
                        for g, e in zip(rel_got, rel_exp)
                        for a, b in zip(g, e)
                    ]
                    max_delta = max(deltas, default=999.0)
                    check(
                        len(got) == len(exp) and max_delta < 0.05,
                        f"[{mat}] 3MF {ob['name']}: {len(got)} contour pieces keep "
                        f"CAD relative layout (max Δ {max_delta:.3f} mm)",
                    )
                for part in ob["parts"]:
                    name = part["name"]
                    st = analyze_tris(part["Vw"][part["T"]])
                    checked_parts[(pi, name)] = st
                    raw_edges: dict[tuple[int, int], int] = {}
                    T_raw = part["T"]
                    for a, b_, c_ in T_raw:
                        for u, v in ((a, b_), (b_, c_), (c_, a)):
                            key_e = (int(u), int(v)) if u < v else (int(v), int(u))
                            raw_edges[key_e] = raw_edges.get(key_e, 0) + 1
                    check(
                        len(T_raw) > 0
                        and all(
                            int(a) != int(b_) and int(b_) != int(c_) and int(c_) != int(a)
                            for a, b_, c_ in T_raw
                        )
                        and all(n == 2 for n in raw_edges.values()),
                        f"[{mat}] 3MF {name}: indexed mesh topologically welded "
                        f"(all {len(raw_edges)} edges shared by 2 triangles)",
                    )
                    shape_bb = expected_shapes[name].bounding_box()
                    exp_min_z = shape_bb.min.Z
                    check(
                        st["degenerate"] == 0
                        and st["non_manifold"] == 0
                        and st["bad_orientation"] == 0
                        and st["volume"] > 0
                        and abs(st["min_z"] - exp_min_z) < 0.01,
                        f"[{mat}] 3MF {name}: watertight, min z {st['min_z']:.2f} "
                        f"(expected {exp_min_z:.2f}), vol={st['volume']:.0f} mm³",
                    )
                    check(
                        abs(st["volume"] - expected_shapes[name].volume)
                        / expected_shapes[name].volume
                        < 0.01
                        and abs(st["extent"][0] - shape_bb.size.X) < tol
                        and abs(st["extent"][1] - shape_bb.size.Y) < tol
                        and abs(st["extent"][2] - shape_bb.size.Z) < tol,
                        f"[{mat}] 3MF {name}: volume/extent match CAD "
                        f"({st['extent'][0]:.1f}×{st['extent'][1]:.1f}×{st['extent'][2]:.1f})",
                    )
                    part_meta = info["ms_objs"][oid]["parts"].get(part["inner_id"], {})
                    check(
                        part["extruder"] == "1"
                        and part_meta.get("name") == name
                        and part_meta.get("extruder") == "1",
                        f"[{mat}] 3MF {name}: part {part['inner_id']} extruder "
                        f"{part['extruder']}, expected 1 (single material)",
                    )
                    if ob["name"] in ("title_tile", "name_tile"):
                        check(
                            abs(st["bbox"][1][2] - params.TILE_T) < 0.02,
                            f"[{mat}] 3MF {name}: contour tile on bed z 0..{params.TILE_T}",
                        )
                    lo, hi = st["bbox"]
                    check(
                        lo[0] >= ox - 1e-3
                        and hi[0] <= ox + bed_w + 1e-3
                        and lo[1] >= oy - 1e-3
                        and hi[1] <= oy + bed_h + 1e-3,
                        f"[{mat}] 3MF {name}: inside plate {pi + 1} region "
                        f"(local x {lo[0] - ox:.1f}–{hi[0] - ox:.1f}, "
                        f"y {lo[1] - oy:.1f}–{hi[1] - oy:.1f})",
                    )

            # plate groups centred on their beds
            for pi, pl in enumerate(plates):
                ox, oy = origins[pi]
                bbs = [
                    checked_parts[(pi, p["name"])]["bbox"]
                    for i in pl["instances"]
                    for p in objs[i["object_id"]]["parts"]
                ]
                lo = np.min([bb[0] for bb in bbs], axis=0)
                hi = np.max([bb[1] for bb in bbs], axis=0)
                cx, cy = (lo[0] + hi[0]) / 2.0 - ox, (lo[1] + hi[1]) / 2.0 - oy
                check(
                    abs(cx - bed_w / 2.0) < 0.2 and abs(cy - bed_h / 2.0) < 0.2,
                    f"[{mat}] 3MF plate {pi + 1} content centred at ({cx:.2f}, {cy:.2f}) "
                    f"(bed centre {bed_w / 2:.0f}, {bed_h / 2:.0f})",
                )

            # combined plate: each object has a clear gap (no overlap/brim merge)
            import itertools

            combined = plates[4]
            ob_bbs = {}
            for inst in combined["instances"]:
                ob = objs[inst["object_id"]]
                bbs = [
                    checked_parts[(4, p["name"])]["bbox"] for p in ob["parts"]
                ]
                ob_bbs[ob["name"]] = (
                    np.min([bb[0] for bb in bbs], axis=0),
                    np.max([bb[1] for bb in bbs], axis=0),
                )

            def _bbox_gap(a, b) -> float:
                dx = max(0.0, b[0][0] - a[1][0], a[0][0] - b[1][0])
                dy = max(0.0, b[0][1] - a[1][1], a[0][1] - b[1][1])
                return math.hypot(dx, dy)

            gaps = {
                f"{a}/{b}": _bbox_gap(ob_bbs[a], ob_bbs[b])
                for a, b in itertools.combinations(ob_bbs, 2)
            }
            check(
                len(ob_bbs) == 4 and min(gaps.values()) >= 12.0,
                f"[{mat}] 3MF all-parts plate: 4 objects separated; min footprint gap "
                f"{min(gaps.values()):.2f} mm ({gaps})",
            )
            brims = build.PLATE_BRIM_MM[mat]
            brim_for = {"plate": brims["plate"], "title_tile": brims["letters"],
                        "name_tile": brims["letters"], "plug_hub": brims["hub"]}
            min_brim_gap = min(
                gaps[f"{a}/{b}"] - brim_for[a] - brim_for[b]
                for a, b in itertools.combinations(ob_bbs, 2)
            )
            check(
                min_brim_gap >= 2.0,
                f"[{mat}] 3MF all-parts plate: brim-to-brim gap {min_brim_gap:.2f} mm (>= 2.0)",
            )
            # footprint + brim must stay on the bed; use local plate coords
            o5x, o5y = origins[4]
            bm = min(
                min(
                    lo[0] - o5x, lo[1] - o5y,
                    bed_w - (hi[0] - o5x), bed_h - (hi[1] - o5y),
                ) - brim_for[name]
                for name, (lo, hi) in ob_bbs.items()
            )
            check(
                bm >= 0.0,
                f"[{mat}] 3MF all-parts plate: object + brim inside bed "
                f"(min margin {bm:.2f} mm)",
            )

            # per-object slicer overrides (material-specific brims, walls, infill)
            brim_p, brim_l, brim_h = {
                "PETG": ("5", "4", "6"),
                "ABS": ("6", "5", "10"),
            }[mat]
            exp_settings = {
                "plate": {
                    "wall_loops": "3",
                    "brim_width": brim_p,
                    "sparse_infill_density": "20%",
                },
                "title_tile": {
                    "wall_loops": "3",
                    "brim_width": brim_l,
                    "sparse_infill_density": "100%",
                },
                "name_tile": {
                    "wall_loops": "3",
                    "brim_width": brim_l,
                    "sparse_infill_density": "100%",
                },
                "plug_hub": {
                    "wall_loops": "4",
                    "brim_width": brim_h,
                    "sparse_infill_density": "100%",
                },
            }
            check(
                all(ob["settings"] == exp_settings[ob["name"]] for ob in objs.values()),
                f"[{mat}] 3MF per-object overrides: plate/letters 3 walls, hub 4, "
                f"brim {brim_p}/{brim_l}/{brim_h}, infill 20/100%",
            )
            check(
                prof.get("brim_type") == "outer_only",
                f"[{mat}] 3MF global brim_type is outer_only so per-object brims slice",
            )
            check(
                prof.get("enable_support") == "0"
                and all(
                    "support" not in k.lower()
                    for ob in objs.values()
                    for k in ob["settings"]
                ),
                f"[{mat}] 3MF print supports disabled (enable_support=0; "
                f"no per-object support overrides)",
            )

            # plate images / thumbnails
            with zipfile.ZipFile(p3) as zf:
                img_ok = True
                for pi in range(1, 6):
                    for fname, sz in (
                        (f"Metadata/plate_{pi}.png", (512, 512)),
                        (f"Metadata/plate_{pi}_small.png", (128, 128)),
                        (f"Metadata/plate_no_light_{pi}.png", (512, 512)),
                        (f"Metadata/top_{pi}.png", (512, 512)),
                        (f"Metadata/pick_{pi}.png", (512, 512)),
                    ):
                        if fname not in info["names"]:
                            img_ok = False
                            continue
                        with Image.open(io.BytesIO(zf.read(fname))) as im:
                            if im.size != sz:
                                img_ok = False
                check(img_ok, f"[{mat}] 3MF plate images: plate/small/no_light/top/pick for 5 plates")
                check(
                    all(
                        f"Auxiliaries/.thumbnails/{nm}" in info["names"]
                        for nm in ("thumbnail_3mf.png", "thumbnail_middle.png", "thumbnail_small.png")
                    ),
                    f"[{mat}] 3MF auxiliary thumbnails present",
                )
                # pick masks encode identify_id in R, transparent elsewhere
                pick_ok = True
                for pi, pl in enumerate(plates, start=1):
                    with Image.open(io.BytesIO(zf.read(f"Metadata/pick_{pi}.png"))) as im:
                        arr = np.array(im.convert("RGBA"))
                    m = arr[..., 3] > 0
                    if not m.any():
                        pick_ok = False
                        continue
                    ids = {int(v) for v in np.unique(arr[..., 0][m])}
                    want = {i["identify_id"] for i in pl["instances"]}
                    if ids != want or arr[..., 1][m].max() != 0 or arr[..., 2][m].max() != 0:
                        pick_ok = False
                check(pick_ok, f"[{mat}] 3MF pick masks: R = identify_id per plate, G/B = 0")
        check(
            (folder / "preview_plates.png").exists()
            and (folder / "preview_gold_plate_red_letters.png").exists()
            and (folder / "preview_red_plate_gold_letters.png").exists(),
            f"[{mat}] preview renders exported (5-plate layout + both paint colorways)",
        )
        check(
            (folder / "letter_placement_guide.svg").exists(),
            f"[{mat}] letter_placement_guide.svg exported (1:1 glue-up template)",
        )

    # ---- text layout & features ----
    inner_x = w / 2.0 - params.BORDER_W
    inner_y0, inner_y1 = params.BORDER_W, h - params.BORDER_W
    margins = {}
    for key, row_h in (("title", params.TITLE_GLYPH_H), ("name", params.NAME_GLYPH_H)):
        g = layout[key]
        minx, miny, maxx, maxy = g.bounds
        check(abs((maxy - miny) - row_h) < 0.03, f"{key}: ink height {maxy - miny:.2f} == {row_h}")
        m_left = minx - (-inner_x)
        m_right = inner_x - maxx
        m_bot = miny - inner_y0
        m_top = inner_y1 - maxy
        margins[key] = min(m_left, m_right, m_bot, m_top)
        check(margins[key] > 2.0, f"{key}: inside border panel, min margin {margins[key]:.2f} mm (>2)")

    # ---- FDM min features: counters, strokes ----
    raw_title = glyphs.layout_row(
        params.TITLE, params.TITLE_GLYPH_H, params.TITLE_TRACK, params.font()
    )
    raw_title_counters = counter_widths(raw_title)
    check(
        min(raw_title_counters, default=0.0) >= params.MIN_COUNTER_D,
        f"all title counters kept (min {min(raw_title_counters, default=0.0):.2f} >= "
        f"{params.MIN_COUNTER_D} mm; raw "
        f"{', '.join(f'{d:.2f}' for d in sorted(raw_title_counters))})",
    )
    kept = []
    for key in ("title", "name"):
        for d in counter_widths(layout[key]):
            kept.append((key, d))
    check(
        all(d >= params.MIN_COUNTER_D - 0.05 for _, d in kept),
        f"kept counters >= {params.MIN_COUNTER_D} mm (remaining: "
        f"{', '.join(f'{d:.2f}' for _, d in sorted(kept, key=lambda t: t[1])) or 'none'})",
    )
    check(
        sum(1 for k, _ in kept if k == "title") >= 6,
        f"title (天暴星) keeps its counters ({sum(1 for k, _ in kept if k == 'title')} kept; expected >= 6)",
    )
    check(
        sum(1 for k, _ in kept if k == "name") >= 2,
        "name (白起) keeps its 2 large counters",
    )
    for key in ("title", "name"):
        largest, _total = raster_opening_loss(layout[key], 0.8)
        check(
            largest <= 0.25,
            f"{key} strokes: opening at 0.8 mm loses max component {largest:.2f} mm² (<=0.25)",
        )
        # Actual outer-wall width in the embedded X2D profiles is 0.42 mm.
        largest_line, _ = raster_opening_loss(layout[key], 0.42)
        check(
            largest_line <= 0.05,
            f"{key} strokes legible at 0.42 mm line width: opening loss "
            f"{largest_line:.3f} mm² max component (<=0.05)",
        )

    proud = params.LETTER_RELIEF - params.BORDER_H
    check(
        proud > 0.15
        and abs(params.TILE_T - params.TILE_BACKING_T - params.LETTER_RELIEF) < 1e-6,
        f"letters stand {proud:.2f} mm proud of rim "
        f"(tile {params.TILE_T:.1f} = backing {params.TILE_BACKING_T:.1f} flush in recess "
        f"+ letter relief {params.LETTER_RELIEF:.1f})",
    )

    # 0.2 mm layer grid alignment for the recommended print profile
    layer = 0.2
    grid = {
        "PLATE_T": params.PLATE_T,
        "BORDER_H": params.BORDER_H,
        "TILE_BACKING_T": params.TILE_BACKING_T,
        "LETTER_RELIEF": params.LETTER_RELIEF,
        "TILE_T": params.TILE_T,
        "CONTOUR_GROOVE_D": params.CONTOUR_GROOVE_D,
        "KEY_BOSS_H": params.KEY_BOSS_H,
        "KEY_HOLE_DEPTH": params.KEY_HOLE_DEPTH,
        "BRIDGE_T": params.BRIDGE_T,
        "GAUGE_BAR_H": params.GAUGE_BAR_H,
        "GAUGE_LABEL_RAISE": params.GAUGE_LABEL_RAISE,
    }
    off = [k for k, v in grid.items() if abs(v / layer - round(v / layer)) > 1e-6]
    check(
        not off
        and params.BORDER_H >= 0.4
        and params.TILE_BACKING_T >= 0.4
        and params.LETTER_RELIEF >= 0.6
        and params.TILE_T > params.TILE_BACKING_T
        and params.CONTOUR_GROOVE_W >= 0.4
        and params.CONTOUR_OFFSET >= 0.8
        and params.KEY_BOSS_D >= 0.8
        and params.KEY_HOLE_D > params.KEY_BOSS_D
        and abs(params.KEY_HOLE_DEPTH - params.TILE_BACKING_T) < 1e-6,
        f"feature heights align to {layer} mm layers: "
        + ", ".join(f"{k}={v:.1f} ({round(v / layer)}L)" for k, v in grid.items()),
    )

    # ---- ink-only keyed tiles, plate pockets and engraved contour lines ----
    panel = Polygon(
        nameplate.rounded_rect_points(
            w - 2 * params.BORDER_W,
            h - 2 * params.BORDER_W,
            max(params.PLATE_CORNER_R - params.BORDER_W, 0.5),
            0.0,
            h / 2.0,
        )
    )
    all_slots: list[tuple[str, int, Polygon]] = []
    all_grooves: list[tuple[str, int, Polygon]] = []
    for key in ("title", "name"):
        g = layout[key]
        tiles = tile_meta[key]
        pieces = tile_piece_map[key]
        pockets = tile_pocket_map[key]
        grooves = tile_groove_map[key]
        check(
            len(tiles) == expected_pieces[key]
            and len(pieces) == expected_pieces[key]
            and len(pockets) == len(pieces)
            and len(grooves) == len(pieces),
            f"{key}: {len(tiles)} ink-only tiles, {len(pockets)} plate pockets, "
            f"{len(grooves)} engraved contour lines",
        )
        union = unary_union(pieces)
        sym = union.symmetric_difference(g).area
        check(
            union.is_valid
            and sym < 1e-3
            and abs(sum(p.area for p in pieces) - union.area) < 1e-3,
            f"{key} tiles are exact ink silhouettes: no halo, all ink covered "
            f"(sym diff {sym:.5f} mm², area {union.area:.1f} mm²)",
        )
        bridges = [t for t in tiles if t.bridge is not None]
        expected_bridges = 1 if key == "name" else 0
        check(
            len(bridges) == expected_bridges
            and all(t.char == "起" for t in bridges)
            and all(b.area > 0.2 for b in (t.bridge for t in bridges)),
            f"{key}: hidden 走+己 bridge count {len(bridges)} "
            f"(expected {expected_bridges}, 起 only)",
        )
        bridge_ok = True
        for tile in bridges:
            comps = _polygons(tile.ink)
            bridge_ok &= all(tile.bridge.intersects(c) for c in comps)
            bridge_ok &= tile.bridge.intersection(tile.ink).area > 0.05
        check(
            bridge_ok,
            f"{key} hidden bottom bridge joins both 走 and 己 components"
            if bridges
            else f"{key}: no hidden bridge needed",
        )
        clearances = []
        island_widths = []
        pocket_ok = True
        for tile, pocket in zip(tiles, pockets):
            raw = tile.footprint.buffer(
                params.TILE_CLEARANCE, quad_segs=params.TILE_QUAD_SEGS
            )
            expected_parts = []
            for p in _polygons(raw):
                kept = [
                    ring
                    for ring in p.interiors
                    if max_inscribed_diameter(Polygon(ring))
                    >= params.POCKET_MIN_ISLAND_D
                ]
                expected_parts.append(Polygon(p.exterior, kept))
            expected = (
                expected_parts[0]
                if len(expected_parts) == 1
                else unary_union(expected_parts)
            )
            clearances.append(tile.footprint.distance(pocket.boundary))
            for ring in pocket.interiors:
                island_widths.append(max_inscribed_diameter(Polygon(ring)))
            pocket_ok &= (
                pocket.is_valid
                and pocket.covers(tile.footprint)
                and pocket.symmetric_difference(expected).area < 0.01
            )
        clear_err = max(
            (abs(c - params.TILE_CLEARANCE) for c in clearances), default=1.0
        )
        white_islands = (
            sum(len(p.interiors) for p in pockets) if key == "name" else 0
        )
        check(
            pocket_ok
            and clear_err < 0.01
            and ((white_islands == 2) if key == "name" else (white_islands == 0))
            and all(w >= params.POCKET_MIN_ISLAND_D for w in island_widths),
            f"{key} plate pockets: ink footprint + "
            f"{params.TILE_CLEARANCE:.2f} mm per-side clearance "
            f"(max deviation {clear_err:.4f} mm); "
            f"{white_islands} kept counter island(s)",
        )
        # Each key is inside solid ink with wall, off-centre and unique.
        key_ok = True
        key_offsets = []
        for tile in tiles:
            kp = Point(*tile.key_xy)
            wall = kp.distance(tile.ink.boundary)
            cx = (tile.ink.bounds[0] + tile.ink.bounds[2]) / 2.0
            cy = (tile.ink.bounds[1] + tile.ink.bounds[3]) / 2.0
            kx, ky = tile.key_xy
            mirror_gap = abs(2.0 * cx - kx - kx)
            rot_gap = math.hypot(2.0 * cx - kx - kx, 2.0 * cy - ky - ky)
            key_offsets.append((tile.char, round(kx - cx, 2), round(ky - cy, 2)))
            key_ok &= (
                tile.ink.contains(kp)
                and wall >= params.KEY_HOLE_D / 2.0 + params.KEY_WALL_MIN - 0.02
                and mirror_gap > params.KEY_HOLE_D
                and rot_gap > params.KEY_HOLE_D
            )
        check(
            key_ok,
            f"{key} hidden alignment keys: inside solid ink, wall >= "
            f"{params.KEY_HOLE_D / 2 + params.KEY_WALL_MIN:.2f} mm, off-centre "
            f"(x,y offsets from bbox centre {key_offsets})",
        )
        # Groove band expected from contour offset + width, and clearances.
        groove_ok = True
        groove_clear = []
        for tile, pocket, band in zip(tiles, pockets, grooves):
            buffered = tile.footprint.buffer(
                params.CONTOUR_OFFSET, quad_segs=params.CONTOUR_QUAD_SEGS
            )
            filled = unary_union([Polygon(p.exterior) for p in _polygons(buffered)])
            expected_band = filled.boundary.buffer(
                params.CONTOUR_GROOVE_W / 2.0,
                quad_segs=params.CONTOUR_QUAD_SEGS,
            )
            expected_polys = _polygons(expected_band)
            expected_union = unary_union(expected_polys)
            groove_clear.append(pocket.distance(band))
            groove_ok &= (
                band.is_valid
                and len(band.interiors) >= 1
                and band.symmetric_difference(expected_union).area < 0.02
                and pocket.intersection(band).area < 1e-6
                and panel.contains(band)
            )
        min_groove_clear = min(groove_clear, default=0.0)
        check(
            groove_ok
            and min_groove_clear >= 0.4,
            f"{key} engraved contour: {len(grooves)} closed bands "
            f"({params.CONTOUR_OFFSET:.1f} mm offset, "
            f"{params.CONTOUR_GROOVE_W:.1f} mm wide), min pocket wall "
            f"{min_groove_clear:.2f} mm",
        )
        footprint = union.bounds
        check(
            footprint[2] - footprint[0] < 250.0
            and footprint[3] - footprint[1] < 250.0,
            f"{key} keyed tile footprint "
            f"{footprint[2] - footprint[0]:.1f} × "
            f"{footprint[3] - footprint[1]:.1f} mm fits bed",
        )
        pocket_margin = min(p.distance(panel.boundary) for p in pockets)
        groove_margin = min(b.distance(panel.boundary) for b in grooves)
        check(
            all(panel.contains(p) for p in pockets)
            and pocket_margin > 0.8
            and groove_margin > 0.8,
            f"{key} pockets and contour stay inside rim panel "
            f"(min clear pocket {pocket_margin:.2f}, groove {groove_margin:.2f} mm)",
        )
        all_slots.extend((key, i + 1, p) for i, p in enumerate(pockets))
        all_grooves.extend((key, i + 1, b_) for i, b_ in enumerate(grooves))
    slot_gaps = [
        (f"{all_slots[i][0]}{all_slots[i][1]}", f"{all_slots[j][0]}{all_slots[j][1]}",
         all_slots[i][2].distance(all_slots[j][2]))
        for i in range(len(all_slots))
        for j in range(i + 1, len(all_slots))
    ]
    min_slot = min(slot_gaps, key=lambda t: t[2]) if slot_gaps else ("", "", 0.0)
    check(
        min_slot[2] >= 1.5
        and all(
            all_slots[i][2].intersection(all_slots[j][2]).area < 1e-6
            for i in range(len(all_slots))
            for j in range(i + 1, len(all_slots))
        ),
        f"all {len(all_slots)} ink pockets are separate; min wall "
        f"{min_slot[2]:.2f} mm ({min_slot[0]}/{min_slot[1]})",
    )
    groove_gaps = [
        (
            f"{all_grooves[i][0]}{all_grooves[i][1]}",
            f"{all_grooves[j][0]}{all_grooves[j][1]}",
            all_grooves[i][2].distance(all_grooves[j][2]),
        )
        for i in range(len(all_grooves))
        for j in range(i + 1, len(all_grooves))
    ]
    min_groove = min(groove_gaps, key=lambda t: t[2]) if groove_gaps else ("", "", 0.0)
    check(
        min_groove[2] >= 0.5
        and all(
            all_grooves[i][2].intersection(all_grooves[j][2]).area < 1e-6
            for i in range(len(all_grooves))
            for j in range(i + 1, len(all_grooves))
        ),
        f"all {len(all_grooves)} contour bands separate; min gap "
        f"{min_groove[2]:.2f} mm ({min_groove[0]}/{min_groove[1]})",
    )

    # ---- pocket / contour / boss / tile probes on plate_print ----
    # print frame: x width, y = height - H/2, z = thickness (front face at z=t)
    z_front = t

    def inside(x, y, z):
        return plate_print.is_inside(b.Vertex(float(x), float(y), float(z)))

    slot_probes_ok = True
    for _key, _idx, pocket in all_slots:
        pt = pocket.representative_point()
        px, py = pt.x, pt.y - h / 2.0
        slot_probes_ok &= not inside(px, py, z_front - 0.05)
        slot_probes_ok &= inside(
            px, py, z_front - params.TILE_POCKET_DEPTH - 0.05
        )
        slot_probes_ok &= not inside(px, py, z_front + 0.05)
    check(
        slot_probes_ok,
        f"all {len(all_slots)} ink pockets: open at front face, blind floor solid "
        f"at {params.TILE_POCKET_DEPTH} mm depth, nothing above",
    )
    groove_probes_ok = True
    for _key, _idx, band in all_grooves:
        pt = band.representative_point()
        px, py = pt.x, pt.y - h / 2.0
        groove_probes_ok &= not inside(px, py, z_front - 0.05)
        groove_probes_ok &= inside(
            px, py, z_front - params.CONTOUR_GROOVE_D - 0.05
        )
        groove_probes_ok &= not inside(px, py, z_front + 0.05)
    check(
        groove_probes_ok,
        f"all {len(all_grooves)} engraved contour bands: open "
        f"{params.CONTOUR_GROOVE_D} mm deep, solid below, nothing above",
    )
    key_boss_ok = True
    for key, tiles in tile_meta.items():
        for tile in tiles:
            kx, ky = tile.key_xy
            py = ky - h / 2.0
            key_boss_ok &= inside(kx, py, z_front - params.TILE_POCKET_DEPTH + 0.05)
            key_boss_ok &= not inside(
                kx, py, z_front - params.TILE_POCKET_DEPTH + params.KEY_BOSS_H + 0.05
            )
            key_boss_ok &= inside(kx, py, z_front - params.TILE_POCKET_DEPTH - 0.05)
    check(
        key_boss_ok,
        f"all {sum(len(v) for v in tile_meta.values())} hidden key bosses: "
        f"Ø{params.KEY_BOSS_D} × {params.KEY_BOSS_H} mm on pocket floor; "
        f"nothing above",
    )
    gap_y = (params.row_centers_z()[0] - params.TITLE_GLYPH_H / 2 + params.row_centers_z()[1] + params.NAME_GLYPH_H / 2) / 2.0 - h / 2.0
    check(inside(0.0, gap_y, z_front - 0.2), "panel between rows is solid at front surface")
    check(not inside(0.0, gap_y, z_front + 0.2), "no material above front panel")
    rim_x = -w / 2.0 + params.BORDER_W / 2.0
    check(inside(rim_x, 0.0, z_front + params.BORDER_H / 2.0), "raised border rim present")
    check(not inside(rim_x, 0.0, z_front + params.BORDER_H + 0.2), "rim top at expected height")

    # ---- tile solid probes: through counters, bridge, key hole roof ----
    for key in ("title", "name"):
        tiles = tile_meta[key]
        shapes = parts["tile_pieces_print"][key]
        holes = [
            (tile.char, Polygon(ring))
            for tile in tiles
            for p in _polygons(tile.ink)
            for ring in p.interiors
        ]

        def any_inside(x, y, z):
            return any(
                shape.is_inside(b.Vertex(float(x), float(y), float(z)))
                for shape in shapes
            )

        ok_top = ok_through = ok_key = ok_bridge = True
        for tile in tiles:
            ink_pt = tile.ink.representative_point()
            x, y = ink_pt.x, ink_pt.y - h / 2.0
            ok_top &= any_inside(x, y, params.TILE_T - 0.05)
            ok_top &= any_inside(x, y, 0.05)
            ok_top &= not any_inside(x, y, params.TILE_T + 0.05)
            kx, ky = tile.key_xy[0], tile.key_xy[1] - h / 2.0
            ok_key &= not any_inside(kx, ky, params.KEY_HOLE_DEPTH - 0.05)
            ok_key &= any_inside(kx, ky, params.KEY_HOLE_DEPTH + 0.05)
            ok_key &= any_inside(kx, ky, params.TILE_T - 0.05)
            if tile.bridge is not None:
                gap_pt = tile.bridge.difference(tile.ink).representative_point()
                bx, by = gap_pt.x, gap_pt.y - h / 2.0
                ok_bridge &= any_inside(bx, by, params.BRIDGE_T - 0.05)
                ok_bridge &= not any_inside(bx, by, params.BRIDGE_T + 0.05)
        for _ch, hole in holes:
            pt = hole.centroid
            x, y = pt.x, pt.y - h / 2.0
            ok_through &= not any_inside(x, y, 0.05)
            ok_through &= not any_inside(x, y, params.TILE_BACKING_T + 0.05)
            ok_through &= not any_inside(x, y, params.TILE_T - 0.05)
        expected_holes = 7 if key == "title" else 2
        check(
            len(holes) == expected_holes and ok_top and ok_through,
            f"{key} tiles: {len(holes)} through-counter(s), solid ink top at "
            f"{params.TILE_T} mm, seat bottom at z=0",
        )
        check(
            ok_key,
            f"{key} tiles: blind key hole Ø{params.KEY_HOLE_D} × "
            f"{params.KEY_HOLE_DEPTH} mm in seat bottom; roof solid at z="
            f"{params.KEY_HOLE_DEPTH} mm",
        )
        if key == "name":
            check(
                ok_bridge,
                f"name 起 hidden bridge: {params.BRIDGE_T} mm bottom layer, "
                f"open above; 走+己 seated as one tile",
            )
    # Counter floors: 白 keeps plate islands flush with plate face; title
    # counters expose the deeper pocket floor (no fragile islands).
    island_ok = True
    white_holes = [
        Polygon(ring)
        for tile in tile_meta["name"]
        if tile.char == "白"
        for p in _polygons(tile.ink)
        for ring in p.interiors
    ]
    for hole in white_holes:
        pt = hole.centroid
        px, py = pt.x, pt.y - h / 2.0
        island_ok &= inside(px, py, z_front - 0.05)
    title_holes = [
        Polygon(ring)
        for tile in tile_meta["title"]
        for p in _polygons(tile.ink)
        for ring in p.interiors
    ]
    for hole in title_holes:
        pt = hole.centroid
        px, py = pt.x, pt.y - h / 2.0
        island_ok &= not inside(px, py, z_front - 0.05)
        island_ok &= inside(px, py, z_front - params.TILE_POCKET_DEPTH - 0.05)
    check(
        island_ok and len(white_holes) == 2 and len(title_holes) == 7,
        "counter floors: 白 has 2 flush plate islands; title's 7 counters "
        "open to the deeper pocket floor",
    )

    # ---- vertical stack: zero seat gap, explicit designed clearances ----
    seat_gap = params.TILE_POCKET_DEPTH - params.TILE_BACKING_T
    key_vertical_gap = params.KEY_HOLE_DEPTH - params.KEY_BOSS_H
    key_radial_gap = (params.KEY_HOLE_D - params.KEY_BOSS_D) / 2.0
    key_roof = params.TILE_T - params.KEY_HOLE_DEPTH
    bridge_recess = params.TILE_BACKING_T - params.BRIDGE_T
    visible_relief = params.TILE_T - params.TILE_BACKING_T
    check(
        abs(seat_gap) < 1e-9
        and abs(visible_relief - params.LETTER_RELIEF) < 1e-9
        and key_vertical_gap > 0.15
        and key_radial_gap > 0.15
        and key_roof >= 0.6
        and bridge_recess > 0.1,
        f"vertical stack: pocket floor flush with tile seat (gap {seat_gap:.4f} mm); "
        f"tile {params.LETTER_RELIEF:.1f} mm visible; key boss/hole clear "
        f"{key_vertical_gap:.2f} vertical / {key_radial_gap:.2f} radial, "
        f"roof {key_roof:.2f} mm; hidden bridge recessed {bridge_recess:.2f} mm",
    )

    # ---- shared assembly interference ----
    for key in ("title", "name"):
        inter = plate & tiles_seated[key]
        check(inter.volume < 1e-2, f"plate ∩ {key} tile interference = {inter.volume:.4f} mm³")

    # collar clearance above lowest plate corner
    collar_top = params.collar_top_z()
    plate_low = -(t / 2.0) * np.sin(params.LEAN_RAD)
    check(collar_top < plate_low, f"collar clears plate bottom corner by {plate_low - collar_top:.2f} mm")
    check(params.seat_height() > 1.5, f"seated plate front-bottom corner height {params.seat_height():.2f} mm")

    # fin geometry sanity (same for all materials)
    (ay, az), (by, bz), (cy, cz) = params.fin_yz()
    collar_yc, collar_zc = params.collar_center()
    dist_c = abs(cy - collar_yc)  # radial offset from the vertical peg/collar axis
    ch = min(params.COLLAR_TOP_CHAMFER, params.COLLAR_T - 0.15)
    local_z = cz - collar_zc
    cone_start = params.COLLAR_T / 2.0 - ch
    r_at_c = (
        params.COLLAR_D / 2.0
        if local_z <= cone_start
        else params.COLLAR_D / 2.0 - (local_z - cone_start)
    )
    check(
        dist_c < r_at_c - 0.1,
        f"fin outer point {dist_c:.2f} mm from collar axis, inside chamfered collar radius {r_at_c:.2f} mm",
    )
    check(
        cz > params.collar_top_z() - params.COLLAR_T + 0.1,
        f"fin outer point {cz - (params.collar_top_z() - params.COLLAR_T):.2f} mm above collar underside (base seat)",
    )
    check(by > ay + 1.0 and bz > az + 5.0, f"fin gusset spans {bz - az:.1f} mm up flange back")

    # ---- per-material hub, peg & gauge validation ----
    glue_h = (params.hub_top_cut_z() + (t / 2.0) * math.sin(params.LEAN_RAD)) / math.cos(params.LEAN_RAD)
    for mat in params.MATERIAL_ORDER:
        prof = params.material(mat)
        view = views[mat]
        hub = view["hub_seated"]
        gauge_shape = view["gauge"]
        check(
            len(hub.solids()) == 1 and hub.is_valid,
            f"[{mat}] hub solid: single valid solid, vol={hub.volume:.0f} mm³",
        )
        check(
            len(gauge_shape.solids()) == 1 and gauge_shape.is_valid,
            f"[{mat}] gauge solid: single valid solid, vol={gauge_shape.volume:.0f} mm³",
        )
        inter_ph = plate & hub
        check(
            inter_ph.volume < 1e-3 if hasattr(inter_ph, "volume") else True,
            f"[{mat}] plate ∩ hub interference = {getattr(inter_ph, 'volume', 0):.4f} mm³",
        )
        for key in ("title", "name"):
            inter2 = hub & tiles_seated[key]
            check(
                inter2.volume < 1e-3,
                f"[{mat}] hub ∩ {key} tile interference = {inter2.volume:.4f} mm³",
            )

        # hub flange horizontal trim -> flat print foot (both materials)
        hb = hub.bounding_box()
        check(
            abs(hb.max.Z - params.hub_top_cut_z()) < 0.02,
            f"[{mat}] hub flange trimmed horizontal at z={params.hub_top_cut_z():.2f} (max z {hb.max.Z:.2f})",
        )
        check(
            glue_h > params.FLANGE_H - 1.0,
            f"[{mat}] hub glue face height {glue_h:.2f} mm (flange {params.FLANGE_H:.0f} mm, top corner trimmed)",
        )
        check(
            params.FLANGE_W <= params.TEST_PLATE_W - 4.0 and glue_h <= params.TEST_PLATE_H,
            f"[{mat}] hub flange {params.FLANGE_W:.0f} mm fits test plate {params.TEST_PLATE_W:.0f} mm with margin",
        )

        # peg fit selected with the gauge printed in the same material
        barb_od = prof.peg_d + 2 * prof.barb_delta
        tip_r = prof.peg_d / 2 - params.PEG_TIP_LEAD
        check(
            params.PEG_GAP < prof.peg_d and tip_r > 0.5,
            f"[{mat}] split peg geometry sane: shaft Ø{prof.peg_d:.2f}, slot {params.PEG_GAP}, "
            f"tip Ø{2 * tip_r:.2f}, barb Ø{barb_od:.2f}",
        )
        in_gauge = params.GAUGE_SPLIT_D[0] <= prof.peg_d <= params.GAUGE_SPLIT_D[-1]
        check(
            in_gauge,
            f"[{mat}] peg Ø{prof.peg_d:.2f} within gauge range "
            f"{params.GAUGE_SPLIT_D[0]:.1f}–{params.GAUGE_SPLIT_D[-1]:.1f}",
        )
        nearest = min(abs(prof.peg_d - d) for d in params.GAUGE_SPLIT_D)
        if nearest > 0.011:
            print(
                f"WARN  [{mat}] peg Ø{prof.peg_d:.2f} is {nearest:.2f} mm off the 0.2 mm gauge step "
                "(fine only if validated with a solid pin / your own test)"
            )
        in_fit = (params.BASE_HOLE_D_MIN - 0.2) <= barb_od <= (params.BASE_HOLE_D_MAX + 0.2)
        if in_fit:
            note(
                f"[{mat}] fit advice: barb Ø{barb_od:.2f} vs base hole "
                f"Ø{params.BASE_HOLE_D_MIN:.1f}–{params.BASE_HOLE_D_MAX:.1f} (in/near range)"
            )
        else:
            print(
                f"WARN  [{mat}] barb Ø{barb_od:.2f} outside nominal base hole "
                f"Ø{params.BASE_HOLE_D_MIN:.1f}–{params.BASE_HOLE_D_MAX:.1f}; trust only your gauge test"
            )
        gb = gauge_shape.bounding_box()
        check(
            abs(gb.max.Z - (params.GAUGE_BAR_H + params.COLLAR_T + params.PEG_LEN)) < 0.03,
            f"[{mat}] gauge peg tips at z={gb.max.Z:.2f} = bar+collar+peg",
        )

    # ---- gauge geometry / labels (shared) ----
    entries = gauge.gauge_entries()
    n_split, n_solid = len(params.GAUGE_SPLIT_D), len(params.GAUGE_SOLID_D)
    check(
        len(entries) == n_split + n_solid
        and sum(e["split"] for e in entries) == n_split
        and sum(not e["split"] for e in entries) == n_solid,
        f"gauge lists {n_split} split + {n_solid} solid diameters",
    )
    expected_labels = [f"{round(d * 10)}" for d in params.GAUGE_SPLIT_D] + [
        f"{round(d * 10)}S" for d in params.GAUGE_SOLID_D
    ]
    check(
        [e["label"] for e in entries] == expected_labels,
        f"gauge labels {expected_labels} (Ø x10 mm, S = solid)",
    )
    max_label_w = 0.0
    min_label_counter = 99.0
    max_label_loss = 0.0
    for e in entries:
        lg = glyphs.layout_row(
            e["label"], params.GAUGE_LABEL_H, params.GAUGE_LABEL_TRACK, params.font()
        )
        max_label_w = max(max_label_w, lg.bounds[2] - lg.bounds[0])
        lb = lg.bounds
        y_lo = lb[1] + params.GAUGE_LABEL_Y
        y_hi = lb[3] + params.GAUGE_LABEL_Y
        ok = (
            lb[2] - lb[0] < params.GAUGE_PITCH - 1.5
            and y_lo > -params.GAUGE_BAR_W / 2 + 0.8
            and y_hi < params.GAUGE_PEG_Y - params.COLLAR_D / 2 - 0.3
        )
        if not ok:
            check(False, f"gauge label {e['label']} placement")
        for d in counter_widths(lg):
            min_label_counter = min(min_label_counter, d)
        largest, _ = raster_opening_loss(lg, 0.5)
        max_label_loss = max(max_label_loss, largest)
    check(
        max_label_w < params.GAUGE_PITCH - 1.5,
        f"gauge labels fit pitch (max width {max_label_w:.1f} < {params.GAUGE_PITCH - 1.5})",
    )
    edge_margin = gauge.gauge_bar_length() / 2.0 - (
        params.GAUGE_PITCH * (len(entries) - 1) / 2.0 + max_label_w / 2.0
    )
    check(edge_margin >= 1.0, f"outer gauge labels sit inside bar edge by {edge_margin:.2f} mm (>=1)")
    check(min_label_counter >= 0.65, f"gauge label counters >= 0.65 mm (min {min_label_counter:.2f})")
    check(
        max_label_loss <= 0.15,
        f"gauge label strokes at 0.5 mm opening lose <= 0.15 mm² (max {max_label_loss:.2f})",
    )

    # ---- cross-material output consistency ----
    petg_dir, abs_dir = DIST / "PETG", DIST / "ABS"
    for fname in (
        "plate.stl",
        "test_plate.stl",
        "title.stl",
        "name.stl",
    ):
        if (petg_dir / fname).exists() and (abs_dir / fname).exists():
            check(
                sha256(petg_dir / fname) == sha256(abs_dir / fname),
                f"PETG/{fname} == ABS/{fname} byte-identical (shared geometry)",
            )
    prof_petg, prof_abs = params.material("PETG"), params.material("ABS")
    if prof_petg.barb_delta == prof_abs.barb_delta:
        if (petg_dir / "peg_gauge.stl").exists() and (abs_dir / "peg_gauge.stl").exists():
            check(
                sha256(petg_dir / "peg_gauge.stl") == sha256(abs_dir / "peg_gauge.stl"),
                "PETG/peg_gauge.stl == ABS/peg_gauge.stl (same barb delta)",
            )
    if (prof_petg.peg_d, prof_petg.barb_delta) == (prof_abs.peg_d, prof_abs.barb_delta):
        if (petg_dir / "plug_hub.stl").exists() and (abs_dir / "plug_hub.stl").exists():
            check(
                sha256(petg_dir / "plug_hub.stl") == sha256(abs_dir / "plug_hub.stl"),
                "PETG/plug_hub.stl == ABS/plug_hub.stl (same peg fit profile)",
            )
        if (petg_dir / "nameplate_print.3mf").exists() and (abs_dir / "nameplate_print.3mf").exists():
            check(
                sha256(petg_dir / "nameplate_print.3mf") != sha256(abs_dir / "nameplate_print.3mf"),
                "PETG/nameplate_print.3mf != ABS/nameplate_print.3mf (material-specific profiles/brims)",
            )
    else:
        note(
            f"PETG vs ABS hubs differ by gauge-selected peg: PETG Ø{prof_petg.peg_d:.2f} "
            f"vs ABS Ø{prof_abs.peg_d:.2f}"
        )
    stale_dirs = sorted(
        p.name
        for p in DIST.iterdir()
        if p.is_dir() and p.name not in params.MATERIAL_ORDER
    )
    check(not stale_dirs, f"only material folders {params.MATERIAL_ORDER} in dist/ (found {stale_dirs})")
    stale = [n for n in build.LEGACY_DIST_FILES if (DIST / n).exists()]
    check(not stale, "no stale legacy files at dist/ root (print from dist/PETG or dist/ABS)")

    # ---- summary ----
    return checker.finish()


if __name__ == "__main__":
    sys.exit(main())
