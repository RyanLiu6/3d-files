"""Write Bambu Studio multi-plate project 3MF files.

A project package contains:
- root 3dmodel.model controlling build items and worlds transforms;
- one external object .model file per part (production extension);
- Metadata/model_settings.config with object/part overrides and plates;
- Metadata/project_settings.config with machine/process/filament presets;
- plate thumbnails, top/pick masks, and auxiliary cover images.

Plates follow BambuStudio PartPlate's grid: cols = ceil(sqrt(n_plates)),
stride = bed * 1.2, extra rows toward -Y. Object transforms are global.
"""

from __future__ import annotations

import io
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from . import mesh, preview
from .geometry import center_offset

_3MF_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="png" ContentType="image/png"/>
 <Default Extension="gcode" ContentType="text/x.gcode"/>
</Types>
"""

_3MF_ROOT_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
 <Relationship Target="/Auxiliaries/.thumbnails/thumbnail_3mf.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>
 <Relationship Target="/Metadata/plate_1.png" Id="rel-4" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-middle"/>
 <Relationship Target="/Metadata/plate_1_small.png" Id="rel-5" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-small"/>
</Relationships>
"""

_SLICE_INFO_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<config>
  <header>
    <header_item key="X-BBL-Client-Type" value="slicer"/>
    <header_item key="X-BBL-Client-Version" value="{version}"/>
  </header>
</config>
"""


@dataclass
class PartSpec:
    """One mesh part belonging to a plate object."""

    name: str
    shape: object
    extruder: int = 1
    color: tuple[float, float, float] = (0.75, 0.75, 0.75)
    offset: tuple[float, float, float] | None = None
    key: str | None = None


@dataclass
class ObjectSpec:
    """A Bambu object on a plate, made of one or more parts."""

    name: str
    parts: list[PartSpec]
    settings: dict[str, str] = field(default_factory=dict)
    placement: tuple[float, float] = (0.0, 0.0)
    key: str | None = None


@dataclass
class PlateSpec:
    """A single build plate."""

    name: str
    objects: list[ObjectSpec]


# ------------------------------------------------------------- helpers -----
def _u(namespace: uuid.UUID, key: str) -> str:
    return str(uuid.uuid5(namespace, key))


def _fmt(v: float) -> str:
    v = 0.0 if abs(float(v)) < 5e-5 else float(v)
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def _xml(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _zip_entry(zf: zipfile.ZipFile, name: str, data):
    zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
    zi.compress_type = zipfile.ZIP_DEFLATED
    zf.writestr(zi, data)


def bed_size(profile: dict) -> tuple[float, float]:
    pts = [tuple(float(v) for v in c.split("x")) for c in profile["printable_area"]]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return max(xs) - min(xs), max(ys) - min(ys)


def plate_cols(n: int) -> int:
    """Bambu PartPlate::compute_colum_count: ceil(sqrt(n_plates))."""
    v = math.sqrt(n)
    r = math.floor(v + 0.5)
    return int(r + 1 if v > r else max(1, r))


def plate_origin(
    index: int, n_plates: int, bed_w: float, bed_h: float
) -> tuple[float, float]:
    cols = plate_cols(n_plates)
    row, col = divmod(index, cols)
    return col * bed_w * 1.2, -row * bed_h * 1.2


# ----------------------------------------------------------- XML builders --
def _mesh_lines(V, T, ind: str = "    ") -> list[str]:
    out = [f"{ind}<vertices>"]
    out.extend(
        f'{ind} <vertex x="{_fmt(x)}" y="{_fmt(y)}" z="{_fmt(z)}"/>'
        for x, y, z in V
    )
    out.append(f"{ind}</vertices>")
    out.append(f"{ind}<triangles>")
    out.extend(f'{ind} <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in T)
    out.append(f"{ind}</triangles>")
    return out


def _obj_file_xml(obj: dict, namespace: uuid.UUID) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        " <resources>",
        f'  <object id="{obj["inner_id"]}" p:UUID="{_u(namespace, "mesh-" + obj["key"])}" type="model">',
        "   <mesh>",
    ]
    lines.extend(_mesh_lines(obj["V"], obj["T"], ind="    "))
    lines += [
        "   </mesh>",
        "  </object>",
        " </resources>",
        " <build/>",
        "</model>",
    ]
    return "\n".join(lines) + "\n"


def _main_model_xml(
    objects: list[dict],
    *,
    title: str,
    application: str,
    build_date: str,
    namespace: uuid.UUID,
) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">',
        f" <metadata name=\"Application\">{_xml(application)}</metadata>",
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        f' <metadata name="CreationDate">{_xml(build_date)}</metadata>',
        f' <metadata name="ModificationDate">{_xml(build_date)}</metadata>',
        f" <metadata name=\"Title\">{_xml(title)}</metadata>",
        ' <metadata name="Thumbnail_Middle">/Metadata/plate_1.png</metadata>',
        ' <metadata name="Thumbnail_Small">/Metadata/plate_1_small.png</metadata>',
        " <resources>",
    ]
    for o in objects:
        lines += [
            f'  <object id="{o["outer_id"]}" p:UUID="{_u(namespace, "obj-" + o["key"])}" type="model">',
            "   <components>",
        ]
        for p in o["parts"]:
            lines.append(
                f'    <component p:path="/3D/Objects/object_{p["inner_id"]}.model" '
                f'objectid="{p["inner_id"]}" p:UUID="{_u(namespace, "comp-" + p["key"])}" '
                'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
            )
        lines += ["   </components>", "  </object>"]
    lines += [
        " </resources>",
        f' <build p:UUID="{_u(namespace, "build")}">',
    ]
    for o in objects:
        lines.append(
            f'  <item objectid="{o["outer_id"]}" p:UUID="{_u(namespace, "item-" + o["key"])}" '
            f'transform="{o["transform"]}" printable="1"/>'
        )
    lines += [" </build>", "</model>"]
    return "\n".join(lines) + "\n"


def _model_settings_xml(
    objects: list[dict],
    plates: list[dict],
    *,
    source_file: str,
    namespace: uuid.UUID,
    filament_count: int = 2,
) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<config>"]
    for o in objects:
        face_count = sum(len(p["T"]) for p in o["parts"])
        lines += [
            f'  <object id="{o["outer_id"]}">',
            f'    <metadata key="name" value="{_xml(o["name"])}"/>',
            '    <metadata key="extruder" value="1"/>',
            f'    <metadata face_count="{face_count}"/>',
        ]
        for k, v in o["settings"].items():
            lines.append(
                f'    <metadata key="{_xml(k)}" value="{_xml(v)}"/>'
            )
        for p in o["parts"]:
            lines += [
                f'    <part id="{p["inner_id"]}" subtype="normal_part" uuid="{_u(namespace, "part-" + p["key"])}">',
                f'      <metadata key="name" value="{_xml(p["name"])}"/>',
                f'      <metadata key="extruder" value="{p["extruder"]}"/>',
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>',
                f'      <metadata key="source_file" value="{_xml(source_file)}"/>',
                '      <metadata key="source_object_id" value="0"/>',
                '      <metadata key="source_volume_id" value="0"/>',
                '      <metadata key="source_offset_x" value="0"/>',
                '      <metadata key="source_offset_y" value="0"/>',
                '      <metadata key="source_offset_z" value="0"/>',
                f'      <mesh_stat face_count="{len(p["T"])}" edges_fixed="0" degenerate_facets="0" '
                'facets_removed="0" facets_reversed="0" backwards_edges="0"/>',
                "    </part>",
            ]
        lines.append("  </object>")
    for pi, pl in enumerate(plates, start=1):
        lines += [
            "  <plate>",
            f'    <metadata key="plater_id" value="{pi}"/>',
            f'    <metadata key="plater_name" value="{_xml(pl["name"])}"/>',
            '    <metadata key="locked" value="false"/>',
            *(
                [
                    '    <metadata key="filament_map_mode" value="Manual"/>',
                    f'    <metadata key="filament_maps" value="{" ".join(str(i) for i in range(1, filament_count + 1))}"/>',
                    f'    <metadata key="filament_volume_maps" value="{" ".join("0" for _ in range(filament_count))}"/>',
                ]
                if filament_count > 1
                else []
            ),
            f'    <metadata key="thumbnail_file" value="Metadata/plate_{pi}.png"/>',
            f'    <metadata key="thumbnail_no_light_file" value="Metadata/plate_no_light_{pi}.png"/>',
            f'    <metadata key="top_file" value="Metadata/top_{pi}.png"/>',
            f'    <metadata key="pick_file" value="Metadata/pick_{pi}.png"/>',
        ]
        for o in pl["objects"]:
            lines += [
                "    <model_instance>",
                f'      <metadata key="object_id" value="{o["outer_id"]}"/>',
                '      <metadata key="instance_id" value="0"/>',
                f'      <metadata key="identify_id" value="{o["identify_id"]}"/>',
                "    </model_instance>",
            ]
        lines.append("  </plate>")
    lines.append("  <assemble>")
    for o in objects:
        lines.append(
            f'    <assemble_item object_id="{o["outer_id"]}" instance_id="0" '
            f'transform="{o["transform"]}" offset="0 0 0" />'
        )
        lines.append(
            f'    <assemble_item object_id="{o["outer_id"]}" volume_id="0" '
            'transform="1 0 0 0 1 0 0 0 1 0 0 0" />'
        )
    lines += ["  </assemble>", "</config>"]
    return "\n".join(lines) + "\n"


def _three_d_rels_xml(parts_list: list[dict]) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, p in enumerate(parts_list, start=1):
        lines.append(
            f' <Relationship Target="/3D/Objects/object_{p["inner_id"]}.model" Id="rel-{i}" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
    lines.append("</Relationships>")
    return "\n".join(lines) + "\n"


def _rgba(color: tuple[float, float, float]) -> tuple[int, int, int, int]:
    return tuple(int(round(255 * v)) for v in color) + (255,)


# --------------------------------------------------------------- writer ----
def write_project(
    path: Path,
    *,
    plates: list[PlateSpec],
    profile: dict,
    title: str,
    application: str,
    uuid_namespace: uuid.UUID,
    build_date: str = "2026-01-01",
    source_file: str | None = None,
) -> dict:
    """Write a complete Bambu Studio multi-plate project 3MF.

    Returns plate/object layout data useful for project previews:
    ``{"plates", "objects", "bed_w", "bed_h"}``.
    """
    path = Path(path)
    profile = profile if isinstance(profile, dict) else json.loads(Path(profile).read_text())
    bed_w, bed_h = bed_size(profile)
    specs = plates
    nplates = len(specs)
    source_file = source_file or path.name
    client_version = (
        application.rsplit("-", 1)[1] if "-" in application else application
    )

    objects: list[dict] = []
    internal_plates: list[dict] = []
    o_idx = 0
    part_idx = 0
    for pi, spec in enumerate(specs):
        ox, oy = plate_origin(pi, nplates, bed_w, bed_h)
        plate_objs = []
        for ob in spec.objects:
            obj_parts = []
            placement = ob.placement
            for part in ob.parts:
                V, T = mesh.tessellate(part.shape, 0.02, 0.2)
                Vp, Tp = mesh.preview_tessellate(part.shape, 0.02, 0.2)
                offset = (
                    part.offset
                    if part.offset is not None
                    else center_offset(part.shape)
                )
                lx = bed_w / 2.0 + placement[0] + offset[0]
                ly = bed_h / 2.0 + placement[1] + offset[1]
                lz = offset[2]
                Vlocal = V + np.array([lx, ly, lz])
                obj_parts.append(
                    {
                        "inner_id": 2 * part_idx + 1,
                        "name": part.name,
                        "key": part.key or part.name,
                        "V": Vlocal,
                        "T": T,
                        "local_V": Vlocal,
                        "preview_local_V": Vp + np.array([lx, ly, lz]),
                        "preview_T": Tp,
                        "shape": part.shape,
                        "placement": (lx, ly, lz),
                        "extruder": part.extruder,
                        "top_rgba": _rgba(part.color),
                    }
                )
                part_idx += 1
            obj = {
                "outer_id": 2 * (o_idx + 1),
                "name": ob.name,
                "key": ob.key or ob.name,
                "parts": obj_parts,
                "transform": f"1 0 0 0 1 0 0 0 1 {_fmt(ox)} {_fmt(oy)} 0",
                "identify_id": 11 + o_idx,
                "settings": ob.settings,
            }
            objects.append(obj)
            plate_objs.append(obj)
            o_idx += 1
        internal_plates.append({"name": spec.name, "objects": plate_objs})

    entries: dict[str, bytes | str] = {}
    plate_imgs: list[Image.Image] = []
    for pi, pl in enumerate(internal_plates, start=1):
        scene = []
        for obj in pl["objects"]:
            for part in obj["parts"]:
                moved = mesh.TriMesh(part["preview_local_V"], part["preview_T"])
                color = tuple(v / 255.0 for v in part["top_rgba"][:3])
                scene.append((moved, color))
        png_3d = preview.render_png_bytes(scene, 65, -90)
        im_3d = Image.open(io.BytesIO(png_3d)).convert("RGBA")
        plate_imgs.append(im_3d)
        entries[f"Metadata/plate_{pi}.png"] = preview.png_bytes(im_3d)
        entries[f"Metadata/plate_{pi}_small.png"] = preview.png_bytes(
            im_3d.resize((128, 128), Image.LANCZOS)
        )
        top, pick, nolight = preview.top_images(pl["objects"])
        entries[f"Metadata/top_{pi}.png"] = preview.png_bytes(top)
        entries[f"Metadata/pick_{pi}.png"] = preview.png_bytes(pick)
        entries[f"Metadata/plate_no_light_{pi}.png"] = preview.png_bytes(nolight)

    cols = max(1, math.ceil(math.sqrt(len(plate_imgs))))
    rows = max(1, math.ceil(len(plate_imgs) / cols))
    tile = max(1, 512 // cols)
    sheet = Image.new("RGBA", (cols * tile, rows * tile), (0, 0, 0, 0))
    for i, im in enumerate(plate_imgs):
        sheet.alpha_composite(
            preview.fit_rgba(im, (tile, tile)),
            ((i % cols) * tile, (i // cols) * tile),
        )
    for nm, sz in (
        ("thumbnail_3mf.png", (240, 181)),
        ("thumbnail_middle.png", (680, 512)),
        ("thumbnail_small.png", (250, 188)),
    ):
        entries[f"Auxiliaries/.thumbnails/{nm}"] = preview.png_bytes(
            preview.fit_rgba(sheet, sz)
        )

    entries["[Content_Types].xml"] = _3MF_CONTENT_TYPES
    entries["_rels/.rels"] = _3MF_ROOT_RELS
    entries["3D/3dmodel.model"] = _main_model_xml(
        objects,
        title=title,
        application=application,
        build_date=build_date,
        namespace=uuid_namespace,
    )
    all_parts = [p for o in objects for p in o["parts"]]
    entries["3D/_rels/3dmodel.model.rels"] = _three_d_rels_xml(all_parts)
    for p in all_parts:
        entries[f'3D/Objects/object_{p["inner_id"]}.model'] = _obj_file_xml(
            p, uuid_namespace
        )
    entries["Metadata/project_settings.config"] = (
        json.dumps(profile, indent=4, sort_keys=True) + "\n"
    )
    entries["Metadata/model_settings.config"] = _model_settings_xml(
        objects,
        internal_plates,
        source_file=source_file,
        namespace=uuid_namespace,
        filament_count=len(profile.get("filament_settings_id", [])) or 1,
    )
    entries["Metadata/slice_info.config"] = _SLICE_INFO_TEMPLATE.format(
        version=client_version
    )

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            _zip_entry(zf, name, data)

    return {
        "plates": internal_plates,
        "objects": objects,
        "bed_w": bed_w,
        "bed_h": bed_h,
    }
