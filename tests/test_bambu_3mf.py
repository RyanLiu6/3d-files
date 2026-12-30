"""Tests for the generic Bambu Studio 3MF writer."""

import uuid
import zipfile

import build123d as b
import numpy as np
import pytest

from printkit import bambu3mf
from printkit.checking import load_bambu_3mf

_TEST_PROFILE = {
    "printable_area": ["0x0", "64x0", "64x64", "0x64"],
    "printable_height": "64",
    "filament_settings_id": ["Test Main", "Test PLA"],
    "filament_type": ["PETG", "PLA"],
    "filament_colour": ["#FFFFFF", "#4A90D9"],
    "wipe_tower_x": ["50", "50"],
    "wipe_tower_y": ["50", "50"],
}
_TEST_UUID = uuid.UUID("12345678-1234-5678-1234-567812345678")


def test_plate_grid_matches_bambu_layout():
    assert [bambu3mf.plate_cols(n) for n in range(1, 9)] == [1, 2, 2, 2, 3, 3, 3, 3]
    assert bambu3mf.plate_origin(0, 1, 256, 256) == pytest.approx((0.0, 0.0))
    assert bambu3mf.plate_origin(0, 4, 256, 256) == pytest.approx((0.0, 0.0))
    assert bambu3mf.plate_origin(1, 4, 256, 256) == pytest.approx((307.2, 0.0))
    assert bambu3mf.plate_origin(2, 4, 256, 256) == pytest.approx((0.0, -307.2))
    # 5-plate grid has 3 columns; plate 5 is row 1, col 1.
    assert bambu3mf.plate_origin(4, 5, 256, 256) == pytest.approx((307.2, -307.2))


def test_format_and_bed_helpers():
    assert bambu3mf._fmt(1.23456) == "1.2346"
    assert bambu3mf._fmt(6.8) == "6.8"
    assert bambu3mf._fmt(4e-5) == "0"
    assert bambu3mf._xml('a&b<c>"d"') == "a&amp;b&lt;c&gt;&quot;d&quot;"
    assert bambu3mf.bed_size({"printable_area": ["0x0", "256x0", "256x256", "0x256"]}) == (
        256.0,
        256.0,
    )


def test_write_project_roundtrip_and_layout(tmp_path):
    base = b.Solid.make_box(10, 10, 2)
    letters = b.Solid.make_box(8, 4, 1).moved(b.Location((0, 0, 0)))
    carrier = b.Solid.make_box(12, 6, 0.4)
    plates = [
        bambu3mf.PlateSpec(
            name="Plate base",
            objects=[
                bambu3mf.ObjectSpec(
                    name="base",
                    parts=[bambu3mf.PartSpec("base", base, extruder=1)],
                    settings={"brim_type": "outer_only"},
                )
            ],
        ),
        bambu3mf.PlateSpec(
            name="Title letters",
            objects=[
                bambu3mf.ObjectSpec(
                    name="title",
                    parts=[
                        bambu3mf.PartSpec("title_carrier", carrier, extruder=2),
                        bambu3mf.PartSpec("title_letters", letters, extruder=1),
                    ],
                    settings={"wall_loops": "3"},
                )
            ],
        ),
    ]

    out = tmp_path / "roundtrip.3mf"
    layout = bambu3mf.write_project(
        out,
        plates=plates,
        profile=_TEST_PROFILE,
        title="Unit test project",
        application="BambuStudio-02.09.02.65",
        uuid_namespace=_TEST_UUID,
        build_date="2026-01-01",
        source_file="unit_test.3mf",
    )

    assert layout["bed_w"] == 64.0 and layout["bed_h"] == 64.0
    assert [p["name"] for p in layout["plates"]] == ["Plate base", "Title letters"]
    assert sum(len(o["parts"]) for o in layout["objects"]) == 3

    # Required package members and images.
    with zipfile.ZipFile(out) as zf:
        names = set(zf.namelist())
    for required in (
        "[Content_Types].xml",
        "_rels/.rels",
        "3D/3dmodel.model",
        "3D/_rels/3dmodel.model.rels",
        "Metadata/model_settings.config",
        "Metadata/project_settings.config",
        "Metadata/slice_info.config",
        "Metadata/plate_1.png",
        "Metadata/plate_2.png",
        "Metadata/top_2.png",
        "Metadata/pick_2.png",
        "Auxiliaries/.thumbnails/thumbnail_3mf.png",
    ):
        assert required in names

    parsed = load_bambu_3mf(out)
    assert parsed["profile"] == _TEST_PROFILE
    assert parsed["assemble_count"] == 4  # 2 objects x (obj + volume)
    assert len(parsed["plates"]) == 2
    assert [p["id"] for p in parsed["plates"]] == [1, 2]
    assert [p["name"] for p in parsed["plates"]] == ["Plate base", "Title letters"]

    objs = parsed["objects"]
    assert len(objs) == 2
    by_name = {o["name"]: o for o in objs.values()}
    assert by_name["base"]["parts"][0]["extruder"] == "1"
    assert {p["name"]: p["extruder"] for p in by_name["title"]["parts"]} == {
        "title_carrier": "2",
        "title_letters": "1",
    }
    assert by_name["base"]["settings"]["brim_type"] == "outer_only"
    assert by_name["title"]["settings"]["wall_loops"] == "3"

    # Plate 2 is offset by one bed stride in +X; its object is centred in the
    # bed at 64 mm: 32 mm model x + 76.8 mm plate origin = 108.8 mm.
    title_obj = by_name["title"]
    carrier_part = next(
        p for p in title_obj["parts"] if p["name"] == "title_carrier"
    )
    xs = carrier_part["Vw"][:, 0]
    assert (xs.min() + xs.max()) / 2 == pytest.approx(64 * 0.5 + 64 * 1.2)
    # Parsed build transforms are (4, 3) row-major; translation is row 3.
    assert title_obj["transform"][3, 0] == pytest.approx(64 * 1.2)


def test_write_project_is_byte_deterministic(tmp_path):
    box = b.Solid.make_box(5, 5, 1)
    plates = [
        bambu3mf.PlateSpec(
            name="P1",
            objects=[
                bambu3mf.ObjectSpec(
                    name="box",
                    parts=[bambu3mf.PartSpec("box", box)],
                )
            ],
        )
    ]
    kwargs = dict(
        plates=plates,
        profile=_TEST_PROFILE,
        title="Deterministic",
        application="BambuStudio-02.09.02.65",
        uuid_namespace=_TEST_UUID,
        build_date="2026-01-01",
        source_file="deterministic.3mf",
    )
    p1 = tmp_path / "one.3mf"
    p2 = tmp_path / "two.3mf"
    bambu3mf.write_project(p1, **kwargs)
    bambu3mf.write_project(p2, **kwargs)
    assert p1.read_bytes() == p2.read_bytes()


def test_write_project_accepts_trimesh_with_coarse_preview(tmp_path):
    from printkit import mesh

    box = b.Solid.make_box(4.0, 4.0, 2.0)
    V, T = mesh.tessellate(box)
    Vc = np.array(
        [[0.0, 0.0, 0.0], [4.0, 0.0, 0.0], [0.0, 4.0, 0.0], [0.0, 0.0, 2.0]]
    )
    Tc = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]])
    plates = [
        bambu3mf.PlateSpec(
            name="TriMesh plate",
            objects=[
                bambu3mf.ObjectSpec(
                    name="box",
                    parts=[bambu3mf.PartSpec("box", mesh.TriMesh(V, T, coarse=(Vc, Tc)))],
                )
            ],
        )
    ]
    out = tmp_path / "trimesh.3mf"
    bambu3mf.write_project(
        out,
        plates=plates,
        profile=_TEST_PROFILE,
        title="TriMesh test",
        application="BambuStudio-02.09.02.65",
        uuid_namespace=_TEST_UUID,
        build_date="2026-01-01",
    )
    parsed = load_bambu_3mf(out)
    obj = next(iter(parsed["objects"].values()))
    part = obj["parts"][0]
    # The mesh in the 3MF is the full-resolution mesh, not the coarse preview.
    assert len(part["T"]) == len(T)
    assert part["V"].shape == V.shape
