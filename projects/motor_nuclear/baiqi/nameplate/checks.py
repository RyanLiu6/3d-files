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
from shapely.geometry import Polygon

from printkit import glyphs
from printkit.checking import (
    Checker,
    analyze_stl,
    analyze_tris,
    check_stl as _check_stl,
    counter_widths,
    lib3mf_read,
    load_bambu_3mf,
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


_3MF_NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
_3MF_PNS = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# Official Bambu Studio v02.09.02.65 X2D filament presets embedded per folder.
# Slot 1 = part material; slot 2 = sacrificial PLA carrier on the auxiliary nozzle.
PLA_CARRIER = {
    "settings_id": "Bambu PLA Basic @BBL X2D 0.4 nozzle",
    "type": "PLA",
    "id": "GFA00",
    "vendor": "Bambu Lab",
    "colour": "#4A90D9",
    "nozzle": ["220"] * 6,
    "nozzle_initial": ["220"] * 6,
    "bed": "55",
    "max_vol": ["21", "40", "40", "21", "30", "21"],
    "flow": "0.98",
    "fan_max": "100",
    "fan_min": "100",
    "chamber": "0",
    "air": "0",
    "tower_temp": "220",
}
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
    letters_seated = parts["letters_seated"]
    layout = parts["layout"]
    w, h, t = params.PLATE_W, params.PLATE_H, params.PLATE_T
    views = {mat: build.material_view(parts, mat) for mat in params.MATERIAL_ORDER}

    # ---- shared topology ----
    check(
        len(plate.solids()) == 1 and plate.is_valid,
        f"plate solid: single valid solid, vol={plate.volume:.0f} mm³",
    )
    for key in ("title", "name"):
        comp = parts["letters_print"][key]
        solids = comp.solids()
        ok = len(solids) >= 1 and all(
            abs(s.bounding_box().min.Z) < 1e-6
            and abs(s.bounding_box().max.Z - params.LETTER_T) < 1e-4
            for s in solids
        )
        check(ok, f"{key} letters: {len(solids)} valid pieces, all in z 0..{params.LETTER_T}")
    bridges = nameplate.letter_bridges()
    check(
        len(bridges["title"]) == 0 and len(bridges["name"]) == 1,
        f"hidden letter bridges: title {len(bridges['title'])}, name {len(bridges['name'])} (起 joined)",
    )
    check(
        len(parts["letters_print"]["name"].solids()) == 2,
        "name letters: 2 solids (白 + single bridged 起)",
    )

    # ---- exported STLs + FDM printability per material ----
    bed_min = {
        "plate.stl": 2000.0,
        "test_plate.stl": 600.0,
        "plug_hub.stl": 55.0,
        "peg_gauge.stl": 2000.0,
        "title.stl": 150.0,
        "name.stl": 170.0,
        "title_carrier.stl": 900.0,
        "name_carrier.stl": 700.0,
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
            "title.stl": check_stl(folder, "title.stl"),
            "name.stl": check_stl(folder, "name.stl"),
            "title_carrier.stl": check_stl(folder, "title_carrier.stl"),
            "name_carrier.stl": check_stl(folder, "name_carrier.stl"),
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
            check(
                st["overhang_bad_count"] == 0,
                f"[{mat}] {fname}: no overhang >55° (area >0.3 mm²) — "
                f"max down angle {st['max_down_angle']:.1f}°",
            )
        for label in ("title.stl", "name.stl"):
            st = sts[label]
            if st is not None:
                check(
                    abs(st["extent"][2] - params.LETTER_T) < 0.02,
                    f"[{mat}] {label}: flat print thickness {st['extent'][2]:.2f} == {params.LETTER_T}",
                )
        for label in ("title_carrier.stl", "name_carrier.stl"):
            st = sts[label]
            if st is not None:
                check(
                    abs(st["extent"][2] - params.BACKER_T) < 0.02,
                    f"[{mat}] {label}: backing thickness {st['extent'][2]:.2f} == {params.BACKER_T}",
                )
        check(
            (folder / "plate_seated.step").exists()
            and (folder / "nameplate_assembled.step").exists()
            and (folder / "plug_hub.step").exists(),
            f"[{mat}] STEP files exported (plate_seated, plug_hub, nameplate_assembled)",
        )

        # ---- 3MF: Bambu Studio project, 5 plates, 8 objects / 18 parts ----
        p3 = folder / "nameplate_print.3mf"
        check(p3.exists(), f"[{mat}] nameplate_print.3mf exists")
        if p3.exists():
            hub_print = parts["materials"][mat]["hub_print"]
            info = load_bambu_3mf(p3)
            expected_names = [
                "plate",
                "title_letters",
                "name_letters",
                "plug_hub",
            ]
            objs = info["objects"]
            got_names = [objs[oid]["name"] for oid in info["build_order"]]
            all_parts = [p for ob in objs.values() for p in ob["parts"]]
            check(
                got_names == expected_names * 2
                and len(objs) == 8
                and len(all_parts) == 18,
                f"[{mat}] 3MF project: 8 objects / 18 parts (4 separate plates + "
                f"all-parts plate copies); objects {got_names}",
            )
            ok, nmesh, nitem, err = lib3mf_read(p3)
            check(
                ok and nitem == 8 and nmesh == 18,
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
                f"[{mat}] 3MF assemble_items {info['assemble_count']} (8 object + 8 volume)",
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
            car = PLA_CARRIER
            check(
                prof.get("filament_type") == [ef["type"], car["type"]]
                and prof.get("filament_settings_id") == [ef["settings_id"], car["settings_id"]]
                and prof.get("default_filament_profile") == [ef["settings_id"]]
                and prof.get("filament_ids") == ef["ids"] + [car["id"]]
                and prof.get("filament_vendor") == ef["vendor"] + [car["vendor"]]
                and prof.get("filament_colour") == ["#FFFFFF", car["colour"]]
                and prof.get("filament_multi_colour") == ["#FFFFFF", car["colour"]],
                f"[{mat}] 3MF filament presets: {prof.get('filament_settings_id')} "
                f"ids {prof.get('filament_ids')}, type {prof.get('filament_type')}",
            )
            check(
                prof.get("filament_map") == ["1", "2"]
                and prof.get("filament_map_mode") == "Manual"
                and prof.get("filament_nozzle_map") == ["1", "2"]
                and prof.get("filament_volume_map") == ["0", "0"]
                and prof.get("filament_diameter_map") == ["0.4", "0.4"]
                and prof.get("filament_self_index") == ["1"] * 6 + ["2"] * 6
                and len(prof.get("filament_extruder_variant", [])) == 12
                and len(prof.get("flush_volumes_matrix", [])) == 8
                and len(prof.get("flush_volumes_vector", [])) == 4
                and len(prof.get("wipe_tower_x", [])) == 5
                and len(prof.get("wipe_tower_y", [])) == 5,
                f"[{mat}] 3MF 2-nozzle map: main→extruder1, PLA→extruder2, "
                f"12 variant rows, 5 plate towers",
            )
            tw_x = [float(v) for v in prof.get("wipe_tower_x", [])]
            tw_y = [float(v) for v in prof.get("wipe_tower_y", [])]
            tw_w = float(prof.get("prime_tower_width", 35))
            check(
                prof.get("enable_prime_tower") == "1"
                and all(
                    20.5 <= x <= 256.0 - tw_w
                    and 0.0 <= y <= 256.0 - tw_w
                    for x, y in zip(tw_x, tw_y)
                ),
                f"[{mat}] 3MF prime tower at {list(zip(tw_x, tw_y))} inside "
                f"both nozzles' common area",
            )
            check(
                prof.get("nozzle_temperature") == ef["nozzle"] + car["nozzle"]
                and prof.get("nozzle_temperature_initial_layer") == ef["nozzle_initial"] + car["nozzle_initial"]
                and prof.get("textured_plate_temp") == ef["bed"] * 2
                and prof.get("textured_plate_temp_initial_layer") == ef["bed"] * 2
                and prof.get("filament_max_volumetric_speed") == ef["max_vol"] + car["max_vol"]
                and prof.get("filament_flow_ratio") == ["0.95"] * 6 + [car["flow"]] * 6
                and prof.get("fan_max_speed") == ef["fan_max"] + [car["fan_max"]]
                and prof.get("fan_min_speed") == ef["fan_min"] + [car["fan_min"]]
                and prof.get("chamber_temperatures") == ef["chamber"] + [car["chamber"]]
                and prof.get("activate_air_filtration") == ef["air"] + [car["air"]]
                and prof.get("filament_tower_interface_print_temp") == ef["tower_temp"] + [car["tower_temp"]],
                f"[{mat}] 3MF filament values: main+PLA nozzle {prof.get('nozzle_temperature')}, "
                f"bed {prof.get('textured_plate_temp')} (carrier matches main for bed-temp formula), "
                f"maxvol {prof.get('filament_max_volumetric_speed')}",
            )
            check(
                not any(
                    ("PETG" if ef["type"] == "ABS" else "ABS") in json.dumps(v)
                    for k, v in prof.items()
                    if k.startswith("filament_")
                ),
                f"[{mat}] 3MF has no other-material (non-carrier) filament values",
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
                "Title letters",
                "Name letters",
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
                ["title_letters"],
                ["name_letters"],
                ["plug_hub"],
                ["plate", "title_letters", "name_letters", "plug_hub"],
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
                    md.get("filament_map_mode") == "Manual"
                    and md.get("filament_maps") == "1 2"
                    and md.get("filament_volume_maps") == "0 0",
                    f"[{mat}] 3MF plate {pl['id']} filament map: {md.get('filament_maps')} "
                    f"({md.get('filament_map_mode')})",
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
            expected_shapes = {"plate": parts["plate_print"]}
            for key in ("title", "name"):
                sols = sorted(
                    parts["letters_on_carrier"][key].solids(),
                    key=lambda s: s.bounding_box().center().X,
                )
                for i, s in enumerate(sols, start=1):
                    expected_shapes[f"{key}_{i}"] = s
                expected_shapes[f"{key}_carrier"] = parts["carriers_print"][key]
            expected_shapes["plug_hub"] = hub_print

            checked_parts: dict[tuple[int, str], dict] = {}
            tol = 0.05
            for oid, ob in objs.items():
                pi = plate_of[oid]
                ox, oy = origins[pi]
                for part in ob["parts"]:
                    name = part["name"]
                    st = analyze_tris(part["Vw"][part["T"]])
                    checked_parts[(pi, name)] = st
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
                    exp_ext = "2" if name.endswith("_carrier") else "1"
                    part_meta = info["ms_objs"][oid]["parts"].get(part["inner_id"], {})
                    check(
                        part["extruder"] == exp_ext
                        and part_meta.get("name") == name
                        and part_meta.get("extruder") == exp_ext,
                        f"[{mat}] 3MF {name}: part {part['inner_id']} extruder "
                        f"{part['extruder']}, expected {exp_ext}",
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

            # carrier and letters: PLA film below, letters touching its top
            for pi in range(len(plates)):
                for key in ("title", "name"):
                    if (pi, f"{key}_carrier") not in checked_parts:
                        continue
                    car_bb = checked_parts[(pi, f"{key}_carrier")]["bbox"]
                    check(
                        abs(car_bb[0][2]) < 0.01
                        and abs(car_bb[1][2] - params.BACKER_T) < 0.02,
                        f"[{mat}] 3MF plate {pi + 1} {key}_carrier: z 0..{car_bb[1][2]:.2f} "
                        f"(expected 0..{params.BACKER_T})",
                    )
                    for i in (1, 2, 3):
                        ob_name = f"{key}_{i}"
                        if (pi, ob_name) not in checked_parts:
                            continue
                        l_bb = checked_parts[(pi, ob_name)]["bbox"]
                        check(
                            abs(l_bb[0][2] - params.BACKER_T) < 0.02
                            and l_bb[0][0] >= car_bb[0][0] - 0.05
                            and l_bb[1][0] <= car_bb[1][0] + 0.05
                            and l_bb[0][1] >= car_bb[0][1] - 0.05
                            and l_bb[1][1] <= car_bb[1][1] + 0.05,
                            f"[{mat}] 3MF plate {pi + 1} {ob_name}: sits on carrier "
                            f"(min z {l_bb[0][2]:.2f}) inside carrier footprint",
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
            brim_for = {"plate": brims["plate"], "title_letters": brims["letters"],
                        "name_letters": brims["letters"], "plug_hub": brims["hub"]}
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
            # no object footprint in the prime-tower reserve
            tw_x = [float(v) for v in prof.get("wipe_tower_x", [])]
            tw_y = [float(v) for v in prof.get("wipe_tower_y", [])]
            tower_clear = True
            for pi, pl in enumerate(plates):
                tx, ty = tw_x[pi], tw_y[pi]
                for inst in pl["instances"]:
                    ob = objs[inst["object_id"]]
                    for p in ob["parts"]:
                        bb = checked_parts[(pi, p["name"])]["bbox"]
                        if (
                            bb[1][0] > tx
                            and bb[0][0] < tx + 45.0
                            and bb[1][1] > ty
                            and bb[0][1] < ty + 45.0
                        ):
                            tower_clear = False
            check(
                tower_clear,
                f"[{mat}] 3MF prime-tower reserve clear on every plate",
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
                "title_letters": {
                    "wall_loops": "3",
                    "brim_width": brim_l,
                    "sparse_infill_density": "100%",
                },
                "name_letters": {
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
            (folder / "preview_plates.png").exists(),
            f"[{mat}] preview_plates.png exported (5-plate layout)",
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

    check(
        params.LETTER_T - params.POCKET_DEPTH - params.BORDER_H > 0.15,
        f"glue-on letters stand "
        f"{params.LETTER_T - params.POCKET_DEPTH - params.BORDER_H:.2f} mm proud of rim "
        f"(seated {params.POCKET_DEPTH} mm in pockets)",
    )

    # 0.2 mm layer grid alignment for the recommended print profile
    layer = 0.2
    grid = {
        "PLATE_T": params.PLATE_T,
        "BORDER_H": params.BORDER_H,
        "POCKET_DEPTH": params.POCKET_DEPTH,
        "LETTER_T": params.LETTER_T,
        "BACKER_T": params.BACKER_T,
        "GAUGE_BAR_H": params.GAUGE_BAR_H,
        "GAUGE_LABEL_RAISE": params.GAUGE_LABEL_RAISE,
    }
    off = [k for k, v in grid.items() if abs(v / layer - round(v / layer)) > 1e-6]
    check(
        not off
        and params.BORDER_H >= 0.4
        and params.POCKET_DEPTH >= 0.2
        and params.LETTER_T > params.POCKET_DEPTH
        and params.BACKER_T >= 0.2,
        f"feature heights align to {layer} mm layers: "
        + ", ".join(f"{k}={v:.1f} ({round(v / layer)}L)" for k, v in grid.items()),
    )

    # ---- registration pockets + PLA carriers ----
    pockets = nameplate.letter_pockets()
    carriers = nameplate.carrier_polygons()
    panel = Polygon(
        nameplate.rounded_rect_points(
            w - 2 * params.BORDER_W,
            h - 2 * params.BORDER_W,
            max(params.PLATE_CORNER_R - params.BORDER_W, 0.5),
            0.0,
            h / 2.0,
        )
    )
    for key in ("title", "name"):
        g, p, c = layout[key], pockets[key], carriers[key]
        gap = g.distance(p.boundary)
        check(
            g.difference(p).area < 1e-3
            and p.area > g.area
            and p.is_valid
            and abs(gap - params.POCKET_CLEARANCE) < 0.01,
            f"{key} pocket contains full letter silhouette with nominal "
            f"{params.POCKET_CLEARANCE:.2f} mm radial clearance (measured min gap {gap:.3f} mm)",
        )
        check(
            abs(g.difference(p).area) < 1e-3
            and min(
                g.bounds[0] - c.bounds[0],
                c.bounds[2] - g.bounds[2],
                g.bounds[1] - c.bounds[1],
                c.bounds[3] - g.bounds[3],
            )
            >= params.BACKER_MARGIN - 0.05
            and c.contains(g),
            f"{key} PLA carrier encloses letter row with >= {params.BACKER_MARGIN:.1f} mm frame",
        )
        check(
            panel.contains(p) and p.distance(panel.boundary) > 1.0,
            f"{key} pocket stays inside rim panel "
            f"(clear {p.distance(panel.boundary):.2f} mm)",
        )
    check(
        pockets["title"].intersection(pockets["name"]).area < 1e-6,
        "title and name pockets are separate",
    )
    # no sub-nozzle uncut islands left inside pockets
    island_report = {}
    for key in ("title", "name"):
        polys = [pockets[key]] if pockets[key].geom_type == "Polygon" else list(pockets[key].geoms)
        widths = []
        for poly in polys:
            for ring in poly.interiors:
                island = Polygon(ring)
                core = island.buffer(
                    -params.POCKET_MIN_ISLAND_WIDTH / 2.0, quad_segs=10
                )
                widths.append(0.0 if core.is_empty else island.area ** 0.5)
        island_report[key] = (len(widths), widths)
        check(
            all(w > 0 for w in widths)
            and pockets[key].is_valid,
            f"{key} pocket has no interior island narrower than "
            f"{params.POCKET_MIN_ISLAND_WIDTH:.2f} mm ({len(widths)} islands kept)",
        )
    check(
        island_report["title"][0] == 0
        and island_report["name"][0] == 2,
        f"pocket islands: title {island_report['title'][0]} (small slivers filled), "
        f"name {island_report['name'][0]} (白 counters retained)",
    )

    # ---- pocket probes on plate_print ----
    # print frame: x width, y = height - H/2, z = thickness (front face at z=t)
    z_front = t

    def inside(x, y, z):
        return plate_print.is_inside(b.Vertex(float(x), float(y), float(z)))

    for key in ("title", "name"):
        pt = pockets[key].representative_point()
        px, py = pt.x, pt.y - h / 2.0
        check(
            not inside(px, py, z_front - 0.05),
            f"{key}: pocket open at front face at letter probe",
        )
        check(
            inside(px, py, z_front - params.POCKET_DEPTH - 0.05),
            f"{key}: blind pocket floor solid below {params.POCKET_DEPTH} mm depth",
        )
        check(
            not inside(px, py, z_front + 0.05),
            f"{key}: nothing above front face at pocket",
        )
    gap_y = (params.row_centers_z()[0] - params.TITLE_GLYPH_H / 2 + params.row_centers_z()[1] + params.NAME_GLYPH_H / 2) / 2.0 - h / 2.0
    check(inside(0.0, gap_y, z_front - 0.2), "panel between rows is solid at front surface")
    check(not inside(0.0, gap_y, z_front + 0.2), "no material above front panel")
    rim_x = -w / 2.0 + params.BORDER_W / 2.0
    check(inside(rim_x, 0.0, z_front + params.BORDER_H / 2.0), "raised border rim present")
    check(not inside(rim_x, 0.0, z_front + params.BORDER_H + 0.2), "rim top at expected height")

    # ---- shared assembly interference ----
    for key in ("title", "name"):
        inter = plate & letters_seated[key]
        check(inter.volume < 1e-2, f"plate ∩ {key} letters interference = {inter.volume:.4f} mm³")
        inter_c = parts["carriers_print"][key] & parts["letters_on_carrier"][key]
        check(
            inter_c.volume < 1e-2,
            f"{key} carrier ∩ letters interference = {inter_c.volume:.4f} mm³ "
            f"(letters rest on backing at z={params.BACKER_T})",
        )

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
            inter2 = hub & letters_seated[key]
            check(
                inter2.volume < 1e-3,
                f"[{mat}] hub ∩ {key} letters interference = {inter2.volume:.4f} mm³",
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
        "title_carrier.stl",
        "name_carrier.stl",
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
