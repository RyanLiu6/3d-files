"""Structural regression tests for the committed Baiqi nameplate outputs."""

import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from shapely.geometry import Polygon

from printkit import checking
from projects.motor_nuclear.baiqi.nameplate import params

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "projects" / "motor_nuclear" / "baiqi" / "nameplate" / "dist"
MATERIALS = ("PETG", "ABS")
EXPECTED_PLATES = [
    "Plate base",
    "Title tile",
    "Name tile",
    "Plug hub",
    "All parts (one plate)",
]
EXPECTED_OBJECTS = ["plate", "title_tile", "name_tile", "plug_hub"]
EXPECTED_STLS = [
    "name.stl",
    "peg_gauge.stl",
    "plate.stl",
    "plug_hub.stl",
    "test_plate.stl",
    "title.stl",
]
COMMON_FILES = [
    "letter_placement_guide.svg",
    "nameplate_assembled.step",
    "nameplate_print.3mf",
    "plate_seated.step",
    "plug_hub.step",
    "preview_dimensions.png",
    "preview_gold_plate_red_letters.png",
    "preview_nameplate.png",
    "preview_parts.png",
    "preview_plates.png",
    "preview_red_plate_gold_letters.png",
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
    assert sum(len(o["parts"]) for o in data["objects"].values()) == 14
    assert data["assemble_count"] == 16  # 8 objects grouped per layout

    by_id = data["objects"]
    plate_members = {
        p["name"]: [by_id[i["object_id"]]["name"] for i in p["instances"]]
        for p in data["plates"]
    }
    assert plate_members == {
        "Plate base": ["plate"],
        "Title tile": ["title_tile"],
        "Name tile": ["name_tile"],
        "Plug hub": ["plug_hub"],
        "All parts (one plate)": EXPECTED_OBJECTS,
    }

    for obj in by_id.values():
        assert obj["name"] in EXPECTED_OBJECTS
        expected_names = {
            "plate": ["plate"],
            "title_tile": ["title_tile_1", "title_tile_2", "title_tile_3"],
            "name_tile": ["name_tile_1", "name_tile_2"],
            "plug_hub": ["plug_hub"],
        }[obj["name"]]
        assert [p["name"] for p in obj["parts"]] == expected_names
        assert all(p["extruder"] == "1" for p in obj["parts"])
        for part in obj["parts"]:
            edges: dict[tuple[int, int], int] = {}
            for a, b_, c_ in part["T"]:
                for u, v in ((a, b_), (b_, c_), (c_, a)):
                    key = (min(int(u), int(v)), max(int(u), int(v)))
                    edges[key] = edges.get(key, 0) + 1
            assert edges and set(edges.values()) == {2}, f"{mat} {part['name']}"

    profile = data["profile"]
    assert profile["filament_type"] == [mat]
    assert profile["filament_settings_id"] == [
        "Bambu PETG Matte @BBL X2D 0.4 nozzle"
        if mat == "PETG"
        else "Bambu ABS @BBL X2D 0.4 nozzle"
    ]
    assert profile["filament_colour"] == ["#FFFFFF"]
    assert profile["filament_multi_colour"] == ["#FFFFFF"]
    assert "PLA" not in " ".join(profile["filament_settings_id"])
    assert profile["brim_type"] == "outer_only"
    assert profile["enable_prime_tower"] == "0"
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
        ("title.stl", (52.4212, 15.0, 1.4)),
        ("name.stl", (33.3105, 15.0163, 1.4)),
    ],
)
def test_committed_stl_geometry(name, expected_extent):
    stats = checking.analyze_stl(DIST / "PETG" / name)
    assert stats["size_ok"]
    assert stats["non_manifold"] == 0
    assert stats["bad_orientation"] == 0
    assert stats["volume"] > 0
    assert stats["extent"] == pytest.approx(expected_extent, abs=0.08)


def _top_z_at(tris, x, y):
    """Highest z where the vertical line (x, y) crosses the STL mesh."""
    zs = []
    for tri in tris:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den
        b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den
        c = 1.0 - a - b
        if min(a, b, c) >= -1e-6:
            zs.append(a * z0 + b * z1 + c * z2)
    return max(zs) if zs else None


def _z_hits(tris, x, y):
    """All z crossings of the vertical line (x, y) through the STL mesh."""
    hits = []
    for tri in tris:
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = tri
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / den
        b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / den
        c = 1.0 - a - b
        if min(a, b, c) >= -1e-6:
            hits.append(a * z0 + b * z1 + c * z2)
    hits.sort()
    merged = []
    for z in hits:
        if not merged or abs(z - merged[-1]) > 1e-3:
            merged.append(z)
    return merged


def _face_opening_polygons(tris, z, *, top):
    """Closed openings in a horizontal mesh face (counters or blind keys)."""
    cr = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    on_plane = np.all(np.abs(tris[:, :, 2] - z) < 1e-3, axis=1)
    face = on_plane & ((cr[:, 2] > 0) if top else (cr[:, 2] < 0))
    edges = set()
    for tri in tris[face]:
        pts = [(round(float(p[0]), 5), round(float(p[1]), 5)) for p in tri]
        for i in range(3):
            j = (i + 1) % 3
            if abs(tri[i, 2] - tri[j, 2]) < 1e-3:
                edges.add((pts[i], pts[j]))
    # Boundary edges survive once (no reversed partner inside the face).
    boundary = [e for e in edges if (e[1], e[0]) not in edges]
    nxt = {a: b for a, b in boundary}
    visited = set()
    openings = []
    for start, _ in boundary:
        if start in visited:
            continue
        loop = []
        cur = start
        while cur not in visited:
            visited.add(cur)
            loop.append(cur)
            cur = nxt[cur]
        signed = 0.5 * sum(
            loop[i][0] * loop[(i + 1) % len(loop)][1]
            - loop[(i + 1) % len(loop)][0] * loop[i][1]
            for i in range(len(loop))
        )
        is_opening = signed < -1e-9 if top else signed > 1e-9
        if is_opening:
            openings.append(Polygon(loop))
    return openings


@pytest.mark.parametrize(
    ("name", "expected_counters", "expected_tiles"),
    [("title.stl", 7, 3), ("name.stl", 2, 2)],
)
def test_committed_tiles_are_keyed_ink_slabs(name, expected_counters, expected_tiles):
    """Committed tiles: open counters, blind key holes, full thickness."""
    tris, size_ok = checking.load_stl(DIST / "PETG" / name)
    assert size_ok

    top_openings = _face_opening_polygons(tris, params.TILE_T, top=True)
    bottom_openings = _face_opening_polygons(tris, 0.0, top=False)
    assert len(top_openings) == expected_counters
    assert len(bottom_openings) == expected_counters + expected_tiles

    # Counters are through-holes: no material at any z under each top opening.
    for opening in top_openings:
        pt = opening.representative_point()
        assert _z_hits(tris, pt.x, pt.y) == []

    # Bottom-only openings are blind key holes with a 0.6 mm roof above.
    blind = []
    for opening in bottom_openings:
        pt = opening.representative_point()
        hits = _z_hits(tris, pt.x, pt.y)
        if hits:
            blind.append(hits)
    assert len(blind) == expected_tiles
    for hits in blind:
        assert hits[0] == pytest.approx(params.KEY_HOLE_DEPTH, abs=1e-3)
        assert hits[-1] == pytest.approx(params.TILE_T, abs=1e-3)

    # Solid ink is full thickness at a top-face triangle interior point.
    cr = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    area = 0.5 * np.linalg.norm(cr, axis=1)
    top = np.all(np.abs(tris[:, :, 2] - params.TILE_T) < 1e-3, axis=1) & (cr[:, 2] > 0)
    idx = np.flatnonzero(top)
    pt = tris[idx[np.argmax(area[idx])]].mean(axis=0)
    hits = _z_hits(tris, pt[0], pt[1])
    assert hits[0] == pytest.approx(0.0, abs=1e-3)
    assert hits[-1] == pytest.approx(params.TILE_T, abs=1e-3)


def test_shared_stls_are_identical_between_materials():
    for name in ("plate.stl", "title.stl", "name.stl"):
        assert (DIST / "PETG" / name).read_bytes() == (DIST / "ABS" / name).read_bytes()


@pytest.mark.parametrize("mat", MATERIALS)
def test_colorway_renders_present_both_paint_schemes(mat):
    cases = [
        ("preview_gold_plate_red_letters.png", 200_000, 20_000),
        ("preview_red_plate_gold_letters.png", 20_000, 200_000),
    ]
    for name, min_gold, min_red in cases:
        img = np.asarray(
            Image.open(DIST / mat / name).convert("RGB")
        ).astype(int)
        r, g, b = img[..., 0], img[..., 1], img[..., 2]
        gold = (r > 130) & (g > 90) & (r > g + 25) & (g > b + 40) & (b < 100)
        red = (r > 110) & (g < 80) & (b < 80) & (r > g * 2)
        assert int(gold.sum()) > min_gold, f"{name}: gold area missing"
        assert int(red.sum()) > min_red, f"{name}: red area missing"
    assert (DIST / mat / "preview_nameplate.png").read_bytes() == (
        DIST / mat / "preview_gold_plate_red_letters.png"
    ).read_bytes()


def test_no_raw_photo_assets_committed_in_project_tree():
    banned = {".jpg", ".jpeg", ".heic", ".webp", ".tif", ".tiff", ".raw", ".mov", ".mp4"}
    found = [
        p.relative_to(ROOT)
        for p in (ROOT / "projects").rglob("*")
        if p.is_file() and p.suffix.lower() in banned
    ]
    assert found == []
