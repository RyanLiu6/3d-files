"""Structural tests for the 250 mm Fate Gae Bolg spear print set."""

import json
import zipfile
from pathlib import Path

import pytest
from shapely.geometry import box

from printkit.checking import analyze_stl, load_bambu_3mf, sha256
from projects.fate.gae_bolg import build, params, source

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "projects" / "fate" / "gae_bolg"
DIST = PROJECT / "dist" / "PETG"
EXPECTED_FILES = (
    [f"{p.name}.stl" for p in params.ALL_PRINT_PARTS]
    + [
        *[filename for _, filename, _ in params.PROJECT_FILES],
        "preview_plates.png",
        "preview_parts.png",
        "preview_assembled.png",
        "painting_mask_guide.png",
    ]
)


def test_source_pack_digest_and_250mm_scale():
    assert sha256(params.SOURCE_PACK) == params.SOURCE_PACK_SHA256
    total = source.total_source_length()
    assert total == pytest.approx(params.SOURCE_LENGTH_MM, abs=1e-6)
    assert total * params.SCALE == pytest.approx(250.0, abs=1e-9)
    assert len(params.PARTS) == 11
    assert len(params.HEROIC_PARTS) == 3
    assert len(params.ALL_PRINT_PARTS) == 14
    assert len({p.source for p in params.ALL_PRINT_PARTS}) == 11


def test_profile_is_x2d_0_4_nozzle_petg_fine_detail():
    pr = json.loads(params.PROFILE_PETG_04.read_text())
    assert pr["printer_settings_id"] == "Bambu Lab X2D 0.4 nozzle"
    assert pr["printer_model"] == "Bambu Lab X2D"
    assert pr["printer_variant"] == "0.4"
    assert pr["nozzle_diameter"] == ["0.4", "0.4"]
    assert pr["extruder_nozzle_diameter"] == ["0.4", "0.4"]
    assert pr["max_layer_height"] == ["0.28", "0.28"]
    assert pr["min_layer_height"] == ["0.08", "0.08"]
    assert pr["filament_settings_id"] == ["Bambu PETG Matte @BBL X2D 0.4 nozzle"]
    assert pr["filament_type"] == ["PETG"]
    assert pr["filament_colour"] == ["#FFFFFF"]
    assert pr["layer_height"] == "0.08"
    assert pr["initial_layer_print_height"] == "0.2"
    assert pr["line_width"] == "0.42"
    assert pr["outer_wall_line_width"] == "0.42"
    assert pr["wall_generator"] == "arachne"
    assert pr["wall_loops"] == "2"
    assert pr["sparse_infill_density"] == "100%"
    assert pr["sparse_infill_pattern"] == "zig-zag"  # Bambu UI "Rectilinear"
    assert pr["enable_support"] == "0"
    assert pr["enable_prime_tower"] == "0"
    assert pr["brim_type"] == "outer_only"
    assert pr["brim_width"] == "5"
    assert pr["filament_diameter_map"] == ["0.4"]
    assert pr["print_compatible_printers"] == ["Bambu Lab X2D 0.4 nozzle"]
    assert pr["filament_max_volumetric_speed"] == ["13", "21", "13", "15"]
    assert pr["nozzle_temperature"] == ["245", "250", "250", "250"]
    blob = json.dumps(pr)
    assert "X2D 0.2 nozzle" not in blob
    assert not [k for k, v in pr.items() if isinstance(v, list) and len(v) == 6]


def test_profile_is_x2d_0_2_nozzle_petg_fine_detail():
    pr = json.loads(params.PROFILE_PETG_02.read_text())
    assert pr["printer_settings_id"] == "Bambu Lab X2D 0.2 nozzle"
    assert pr["printer_model"] == "Bambu Lab X2D"
    assert pr["printer_variant"] == "0.2"
    assert pr["nozzle_diameter"] == ["0.2", "0.2"]
    assert pr["extruder_nozzle_diameter"] == ["0.2", "0.2"]
    assert pr["filament_settings_id"] == ["Bambu PETG Matte @BBL X2D 0.2 nozzle"]
    assert pr["filament_type"] == ["PETG"]
    assert pr["filament_colour"] == ["#FFFFFF"]
    assert pr["layer_height"] == "0.06"
    assert pr["initial_layer_print_height"] == "0.1"
    assert pr["line_width"] == "0.22"
    assert pr["wall_generator"] == "arachne"
    assert pr["wall_loops"] == "4"
    assert pr["sparse_infill_density"] == "100%"
    assert pr["sparse_infill_pattern"] == "zig-zag"  # Bambu UI "Rectilinear"
    assert pr["enable_support"] == "0"
    assert pr["enable_prime_tower"] == "0"
    assert pr["brim_type"] == "outer_only"
    assert pr["brim_width"] == "5"
    blob = json.dumps(pr)
    assert "X2D 0.4 nozzle" not in blob
    assert not [k for k, v in pr.items() if isinstance(v, list) and len(v) == 6]


@pytest.mark.parametrize("plate_name,names", params.PLATES)
def test_plate_layout_fits_bed_and_brims_are_clear(plate_name, names):
    placements = build.layout_placements(names)
    assert set(placements) == set(names)
    bed = 256.0
    boxes = {}
    for n in names:
        sx, sy, _ = source.print_extent(params.PART_BY_NAME[n])
        cx, cy = placements[n]
        x0, x1 = bed / 2 + cx - sx / 2 - params.BRIM_WIDTH_MM, bed / 2 + cx + sx / 2 + params.BRIM_WIDTH_MM
        y0, y1 = bed / 2 + cy - sy / 2 - params.BRIM_WIDTH_MM, bed / 2 + cy + sy / 2 + params.BRIM_WIDTH_MM
        assert x0 >= 2.0 and y0 >= 2.0 and x1 <= bed - 2.0 and y1 <= bed - 2.0
        boxes[n] = box(x0, y0, x1, y1)
    order = list(names)
    for i in range(len(order)):
        for k in range(i + 1, len(order)):
            a, b = boxes[order[i]], boxes[order[k]]
            assert not a.intersects(b)
            gap = max(
                a.bounds[0] - b.bounds[2],
                b.bounds[0] - a.bounds[2],
                a.bounds[1] - b.bounds[3],
                b.bounds[1] - a.bounds[3],
            )
            assert gap >= 2.0


def test_committed_outputs_match_build_parameters():
    for name in EXPECTED_FILES:
        path = DIST / name
        assert path.is_file() and path.stat().st_size > 0, f"missing {name}"
    for p in params.ALL_PRINT_PARTS:
        st = analyze_stl(DIST / f"{p.name}.stl")
        assert st["non_manifold"] == 0 and st["bad_orientation"] == 0
        ext = source.print_extent(p)
        assert st["extent"] == pytest.approx(ext, abs=0.02)
        assert st["min_z"] == pytest.approx(0.0, abs=0.01)
    for tag, filename, profile_path in params.PROJECT_FILES:
        prism = json.loads(profile_path.read_text())
        data = load_bambu_3mf(DIST / filename)
        assert data["profile"] == prism, tag
        assert [p["name"] for p in data["plates"]] == [n for n, _ in params.PLATES]
        assert [len(p["instances"]) for p in data["plates"]] == [14, 6, 8]
        assert len(data["objects"]) == 28 and data["assemble_count"] == 56
        with zipfile.ZipFile(DIST / filename) as zf:
            names = set(zf.namelist())
        assert {"Metadata/plate_1.png", "Metadata/plate_2.png", "Metadata/plate_3.png"} <= names


def test_heroic_head_variant_is_bore_preserving_radial_enlargement():
    import numpy as np

    for name, base in (
        ("01h_tip_blade", "01_tip_blade"),
        ("02h_barbed_blade", "02_barbed_blade"),
        ("03h_collar_tube", "03_collar_tube"),
    ):
        hp, fp = params.PART_BY_NAME[name], params.PART_BY_NAME[base]
        assert hp.source == fp.source
        assert hp.variant == "heroic" and hp.radial_factor == params.HEROIC_HEAD_FACTOR == 1.5
        hx, hy, hz = source.print_extent(hp)
        fx, fy, fz = source.print_extent(fp)
        assert hz == pytest.approx(fz, abs=0.005)  # heights unchanged
        assert hy > fy * 1.15  # outer widths grow
        assert source.print_volume(hp) > source.print_volume(fp) * 1.15

    # blade width target and unchanged 250 mm assembly frame
    V, T = source.print_mesh(params.PART_BY_NAME["02h_barbed_blade"])
    assert source.print_extent(params.PART_BY_NAME["02h_barbed_blade"])[1] == pytest.approx(
        params.HEROIC_BLADE_WIDTH_MM, abs=0.03
    )
    assert params.HEROIC_BLADE_WIDTH_MM == pytest.approx(1.406 * params.BLADE_WIDTH_MM, rel=0.01)
    lay = source.assembly_layout()
    for hname in params.HEROIC_NAMES:
        base = hname.replace("h_", "_")
        assert source.print_extent(params.PART_BY_NAME[hname])[2] == pytest.approx(lay[base]["height"], abs=0.005)

    # bore radius preserved under the radial remap (the map is anchored at the bore)
    r = np.hypot(V[:, 0], V[:, 1])
    bore_pts = r[(r > params.BORE_MM / 2 - 0.02) & (r < params.BORE_MM / 2 + 0.02)]
    assert bore_pts.size > 100
    assert float(np.median(bore_pts)) == pytest.approx(params.BORE_MM / 2, abs=0.003)
