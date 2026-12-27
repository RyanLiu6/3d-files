"""Structural regression tests for the committed Baiqi nameplate outputs."""

import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from printkit import checking

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "projects" / "motor_nuclear" / "baiqi" / "nameplate" / "dist"
MATERIALS = ("PETG", "ABS")
EXPECTED_PLATES = [
    "Plate base",
    "Title letters",
    "Name letters",
    "Plug hub",
    "All parts (one plate)",
]
EXPECTED_OBJECTS = ["plate", "title_letters", "name_letters", "plug_hub"]
EXPECTED_STLS = [
    "name.stl",
    "name_carrier.stl",
    "peg_gauge.stl",
    "plate.stl",
    "plug_hub.stl",
    "test_plate.stl",
    "title.stl",
    "title_carrier.stl",
]
COMMON_FILES = [
    "letter_placement_guide.svg",
    "nameplate_assembled.step",
    "nameplate_print.3mf",
    "plate_seated.step",
    "plug_hub.step",
    "preview_dimensions.png",
    "preview_nameplate.png",
    "preview_parts.png",
    "preview_plates.png",
]


@pytest.mark.parametrize("mat", MATERIALS)
def test_material_folder_has_expected_files(mat):
    folder = DIST / mat
    assert folder.is_dir()
    for name in EXPECTED_STLS + COMMON_FILES:
        path = folder / name
        assert path.is_file() and path.stat().st_size > 0, f"missing {mat}/{name}"


@pytest.mark.parametrize("mat", MATERIALS)
def test_nameplate_3mf_project_structure(mat):
    path = DIST / mat / "nameplate_print.3mf"
    data = checking.load_bambu_3mf(path)

    assert [p["name"] for p in data["plates"]] == EXPECTED_PLATES
    assert [p["id"] for p in data["plates"]] == [1, 2, 3, 4, 5]
    assert len(data["objects"]) == 8
    assert sum(len(o["parts"]) for o in data["objects"].values()) == 18
    assert data["assemble_count"] == 16  # 8 objects x (object + volume)

    by_id = data["objects"]
    plate_members = {
        p["name"]: [by_id[i["object_id"]]["name"] for i in p["instances"]]
        for p in data["plates"]
    }
    assert plate_members == {
        "Plate base": ["plate"],
        "Title letters": ["title_letters"],
        "Name letters": ["name_letters"],
        "Plug hub": ["plug_hub"],
        "All parts (one plate)": EXPECTED_OBJECTS,
    }

    for obj in by_id.values():
        assert obj["name"] in EXPECTED_OBJECTS
        extruders = {p["extruder"] for p in obj["parts"]}
        if obj["name"] in ("title_letters", "name_letters"):
            # One PLA carrier (extruder 2) plus main-material letters (1).
            assert extruders == {"1", "2"}
            assert sum(1 for p in obj["parts"] if p["extruder"] == "2") == 1
            letters = [p for p in obj["parts"] if p["extruder"] == "1"]
            assert len(letters) == (3 if obj["name"] == "title_letters" else 2)
        else:
            assert extruders == {"1"}

    profile = data["profile"]
    assert profile["filament_type"] == [mat, "PLA"]
    assert profile["filament_settings_id"][0].startswith(
        "Bambu PETG Matte" if mat == "PETG" else "Bambu ABS"
    )
    assert profile["filament_settings_id"][1].startswith("Bambu PLA Basic")
    assert profile["filament_colour"] == ["#FFFFFF", "#4A90D9"]
    assert profile["brim_type"] == "outer_only"
    with zipfile.ZipFile(path) as zf:
        assert b"Baiqi nameplate V1 print set" in zf.read("3D/3dmodel.model")
    assert profile["printable_area"] == ["0x0", "256x0", "256x256", "0x256"]
    assert len(profile["wipe_tower_x"]) == 5
    assert len(profile["wipe_tower_y"]) == 5


@pytest.mark.parametrize("mat", MATERIALS)
def test_committed_3mf_has_no_private_paths_or_photos(mat):
    path = DIST / mat / "nameplate_print.3mf"
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        assert not any(
            n.lower().endswith((".jpg", ".jpeg", ".heic", ".webp", ".raw"))
            for n in names
        )
        markers = (b"/Users/", b"/Volumes/", b"/home/", b"PXL_", b"smbdelete")
        for name in names:
            if name.endswith((".model", ".config", ".xml", ".rels")):
                data = zf.read(name)
                for marker in markers:
                    assert marker not in data, f"{mat}/{name} contains {marker!r}"


@pytest.mark.parametrize(
    ("name", "expected_extent"),
    [
        ("plate.stl", (60.0, 40.0, 3.6)),
        ("plug_hub.stl", (24.0, 7.95, 21.15)),
        ("title.stl", (52.4, 15.0, 1.2)),
        ("name.stl", (33.3, 15.0, 1.2)),
    ],
)
def test_committed_stl_geometry(name, expected_extent):
    stats = checking.analyze_stl(DIST / "PETG" / name)
    assert stats["size_ok"]
    assert stats["non_manifold"] == 0
    assert stats["bad_orientation"] == 0
    assert stats["volume"] > 0
    assert stats["extent"] == pytest.approx(expected_extent, abs=0.08)


@pytest.mark.parametrize(("name", "expected_holes"), [("title.stl", 7), ("name.stl", 2)])
def test_committed_letter_counters_preserved(name, expected_holes):
    """Flat extruded glyphs have one through-hole per enclosed counter."""
    raw = (DIST / "PETG" / name).read_bytes()
    n = int.from_bytes(raw[80:84], "little")
    dtype = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    tris = np.frombuffer(raw[84:], dtype=dtype, count=n)["v"].reshape(-1, 3, 3)
    verts, inv = np.unique(tris.reshape(-1, 3).round(5), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    edges = np.sort(
        np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1
    )
    unique_edges = np.unique(edges, axis=0)
    parent = np.arange(len(verts))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v in unique_edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[rv] = ru

    components = len({find(i) for i in range(len(verts))})
    chi = len(verts) - len(unique_edges) + len(faces)
    genus = (2 * components - chi) // 2
    assert genus == expected_holes


def test_shared_stls_are_identical_between_materials():
    for name in ("plate.stl", "title.stl", "name.stl", "title_carrier.stl", "name_carrier.stl"):
        assert (DIST / "PETG" / name).read_bytes() == (DIST / "ABS" / name).read_bytes()


@pytest.mark.parametrize("mat", MATERIALS)
def test_render_is_gold_nameplate_with_metallic_red_letters(mat):
    img = np.asarray(
        Image.open(DIST / mat / "preview_nameplate.png").convert("RGB")
    ).astype(int)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    gold = (r > 130) & (g > 90) & (r > g + 25) & (g > b + 40) & (b < 100)
    red = (r > 110) & (g < 80) & (b < 80) & (r > g * 2)
    assert int(gold.sum()) > 200_000, "gold nameplate area missing from render"
    assert int(red.sum()) > 20_000, "metallic red letter area missing from render"


def test_no_raw_photo_assets_committed_in_project_tree():
    banned = {".jpg", ".jpeg", ".heic", ".webp", ".tif", ".tiff", ".raw", ".mov", ".mp4"}
    found = [
        p.relative_to(ROOT)
        for p in (ROOT / "projects").rglob("*")
        if p.is_file() and p.suffix.lower() in banned
    ]
    assert found == []
