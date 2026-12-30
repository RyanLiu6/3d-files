"""Dimensions, source provenance, and print settings for the Fate Gae Bolg spear.

The printable parts are the 11 segmented parts of the free MakerWorld model
"Fate-Cu Chulainn-Gae Bulg (1:1 2.16m)" by Agresk, uniformly scaled from
1:1 (2167.84 mm) to 250.0 mm overall so the finished spear matches the
250 mm Lance of Longinus print.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE_PACK = ROOT / "source" / "gae_bolg_1to1_parts.npz"
PROFILE_PETG_04 = ROOT / "profiles" / "bambu_profile_PETG_0.4mm.json"
PROFILE_PETG_02 = ROOT / "profiles" / "bambu_profile_PETG_0.2mm.json"
PROFILE_PETG = PROFILE_PETG_04  # default project uses the 0.4 mm nozzle profile
DIST = ROOT / "dist"
MATERIAL_ORDER = ("PETG",)

# What this package is built against: the reprojection pass writes the pack
# from the MakerWorld preview (model print-plate geometry), then nothing
# changes the source meshes. checks.py asserts the digest before auditing.
SOURCE_TITLE = "Fate-Cu Chulainn-Gae Bulg (1:1 2.16m)"
SOURCE_DESIGNER = "Agresk"
SOURCE_URL = "https://makerworld.com/en/models/1999816-fate-cu-chulainn-gae-bulg-1-1-2-16m"
SOURCE_LICENSE = "MakerWorld Standard Digital File License"
SOURCE_PROVENANCE = (
    "11 print-orientation parts, 1:1 scale, decoded from the public preview "
    "GLB and retained as welded triangle meshes; heights sum to 2167.84 mm"
)
SOURCE_PACK_SHA256 = "06bbf7a5f2d4678d625443cf640f3f5b8e96ba38b9ff2055e2507cb7dbb0362d"

SOURCE_LENGTH_MM = 2167.8372674150773  # 1:1 assembled length (sum of the 11 part heights)
TARGET_LENGTH_MM = 250.0  # Lance of Longinus print length
SCALE = TARGET_LENGTH_MM / SOURCE_LENGTH_MM

# --- printer / process ---------------------------------------------------
# Bambu Lab X2D, Bambu PETG Matte. The primary profile targets the 0.4 mm
# nozzle (0.08 mm layers, 0.42 mm lines); the optional 0.2 mm profile keeps
# the full 0.06 mm / 0.22 mm fidelity but the finest detail is below what a
# 0.4 mm bead can resolve. A 0.4 build at ~2x length is required to match
# 0.2-nozzle detail at 250 mm.
LAYER_HEIGHT_MM = 0.06  # 0.2 mm nozzle reference used by detail layer counts
INITIAL_LAYER_MM = 0.10
LINE_WIDTH_MM = 0.22
INITIAL_LINE_WIDTH_MM = 0.25
WALL_LOOPS = 4
LAYER_HEIGHT_04_MM = 0.08
INITIAL_LAYER_04_MM = 0.20
LINE_WIDTH_04_MM = 0.42
WALL_LOOPS_04 = 2
SPARSE_INFILL_DENSITY = "100%"  # solid print: maximum strength at 1/39 diameter
SPARSE_INFILL_PATTERN = "zig-zag"  # Bambu UI "Rectilinear" (100% density requires a solid-capable pattern)
PRINT_SETTINGS_ID = "0.06mm Fine Detail @BBL X2D 0.2 nozzle"
PRINT_SETTINGS_ID_04 = "0.08mm Fine Detail @BBL X2D 0.4 nozzle"
PRINTER_SETTINGS_ID = "Bambu Lab X2D 0.2 nozzle"
PRINTER_SETTINGS_ID_04 = "Bambu Lab X2D 0.4 nozzle"
FILAMENT_SETTINGS_ID = "Bambu PETG Matte @BBL X2D 0.2 nozzle"
FILAMENT_SETTINGS_ID_04 = "Bambu PETG Matte @BBL X2D 0.4 nozzle"
MIN_FEATURE_SIZE = "15%"
WALL_TRANSITION_FILTER_DEVIATION = "10%"
BRIM_WIDTH_MM = 5.0
BRIM_CLEARANCE_MM = 2.0  # minimum clearance from bed edge, not brim-to-brim
FOOTPRINT_GAP_MM = 14.0  # gap between object footprints (4 mm clear brim gap)

# Embedded projects: (nozzle tag, filename, profile path). The unsuffixed
# filename is the 0.4 mm default; the 0.2 mm profile is the high-detail option.
PROJECT_FILES = (
    ("0.4mm", "gae_bolg_print.3mf", PROFILE_PETG_04),
    ("0.2mm", "gae_bolg_print_0.2mm.3mf", PROFILE_PETG_02),
)

# --- assembly bore --------------------------------------------------------
# Source keel: D10 rod through D10.5 bores (10.48 mm measured), blind at tip + tail.
BORE_SOURCE_D_MM = 10.479
BORE_MM = BORE_SOURCE_D_MM * SCALE  # 1.2087 mm
WIRE_OPTIONS_MM = (1.2, 1.0)
ASSEMBLED_BORE_SPAN_MM = 247.8  # open tip-to-tail; ~1.4 mm closed at tip, ~0.9 mm cap
BORE_CLEARANCE_MIN_MM = 0.004  # 1.2 mm wire fit before print shrinkage

# --- detail thresholds at 250 mm (measured from the 1:1 source * SCALE) ----
RIDGE_RELIEF_MM = 1.006 * SCALE  # 0.116 mm spiral-ridge relief (source 1.006 mm)
RIDGE_ARC_MM = 3.7 * SCALE  # 0.427 mm ridge band width (source 3.7 mm)
GROOVE_DEPTH_MM = 0.53 * SCALE  # 0.061 mm engraved knotwork depth
GROOVE_WIDTH_MM = 1.9 * SCALE  # 0.219 mm engraved knotwork groove width
BLADE_WIDTH_MM = 55.9 * SCALE  # 6.446 mm widest barbed blade width
COLLAR_D_MM = 54.0 * SCALE  # 6.227 mm collar flare diameter
TAIL_BULB_D_MM = 35.4 * SCALE  # 4.082 mm tail knob bulb diameter

# --- heroic head variant (parts 01h-03h, radial x1.5 about the bore) ------
# Radial remap anchored at the Ø1.21 bore: outer radii grow ~1.4x (the bore
# radius itself is held), heights and the 250 mm assembled length do not change.
HEROIC_BLADE_WIDTH_MM = 9.06  # barbed blade width, was 6.44 mm (+40.6% width)
HEROIC_COLLAR_D_MM = 8.73  # collar bell, was 6.22 mm (+40.2% diameter)
HEROIC_COLLAR_RIMS_D_MM = (4.51, 4.11)  # collar rims, were 3.41 / 3.14 mm
HEROIC_GROOVE_DEPTH_MM = 0.085  # engraving depth, was 0.061 mm (~1.4 layers)
HEROIC_COLLAR_SHAFT_STEP_MM = 0.520  # heroic collar bottom rim -> Ø3.07 shaft shoulder

# Support-free overhang audit limits: steep (>55° down-facing) regions must be
# sub-line ledges only. 0.25 mm is ~1.2 line widths (0.22 mm line); 10 mm² is
# a tiny total area (circumference x ~0.25 mm ring on the collar bell).
MAX_SUPPORT_FREE_STRIP_MM = 0.25
MAX_SUPPORT_FREE_STEEP_AREA_MM2 = 10.0

# Preview-only decimation cells (mm); never applied to exported meshes.
PREVIEW_CELL_PLATE_MM = 0.15
PREVIEW_CELL_PART_MM = 0.10

RENDER_COLOR = (0.72, 0.10, 0.12)  # crimson preview; printed filament is white


# Heroic head variant: parts 01h-03h are the faithful head parts radially
# enlarged about the bore axis (bore diameter preserved) so the slender
# 250 mm blade reads bolder; heights and overall 250 mm length are unchanged.
HEROIC_HEAD_FACTOR = 1.5


@dataclass(frozen=True)
class Part:
    name: str
    source: str
    description: str
    assemble_flip: bool  # True: flipped 180 deg about Z in the assembly (upright on bed)
    row: int  # layout row on the "all parts" plate
    variant: str = "faithful"
    radial_factor: float = 1.0  # radial remap about the bore axis (1.0 = faithful)


# Assembly order: tip -> tail. All parts print upright. Only 01 keeps its
# source print orientation in the assembly (tip up); 02-11 are flipped 180
# deg about the axis, which makes every butt-joint face planar and identical
# to the mating face once flipped.
PARTS: tuple[Part, ...] = (
    Part("01_tip_blade", "A_A_A_A_A_A_A_A_A_A", "Tip point blade, flat lens", False, 0),
    Part("02_barbed_blade", "A_A_A_A_A_A_A_A_A_B", "Barbed blade, 3 tier barbs, engraved knotwork", True, 0),
    Part("03_collar_tube", "A_A_A_A_A_A_A_A_B", "Collar tube, flared rim", True, 0),
    Part("04_shaft_1", "A_A_A_A_A_A_A_B", "Shaft 1, double-helix ridge, 2 starts", True, 1),
    Part("05_shaft_2", "A_A_A_A_A_A_B", "Shaft 2, double-helix ridge, 2 starts", True, 1),
    Part("06_shaft_3", "A_A_A_A_A_B", "Shaft 3, double-helix ridge, 2 starts", True, 1),
    Part("07_shaft_4", "A_A_A_A_B", "Shaft 4, double-helix ridge, 2 starts", True, 1),
    Part("08_shaft_5", "A_A_A_B", "Shaft 5, double-helix ridge, 2 starts", True, 1),
    Part("09_shaft_6", "A_A_B", "Shaft 6, double-helix ridge, 2 starts", True, 1),
    Part("10_taper", "A_B", "Taper cone to tail ring", True, 2),
    Part("11_tail_knob", "B", "Tail knob with bulb and cap", True, 2),
)
HEROIC_PARTS: tuple[Part, ...] = (
    Part(
        "01h_tip_blade",
        "A_A_A_A_A_A_A_A_A_A",
        "Heroic head tip blade, radial ×1.5 about bore",
        False,
        0,
        "heroic",
        HEROIC_HEAD_FACTOR,
    ),
    Part(
        "02h_barbed_blade",
        "A_A_A_A_A_A_A_A_A_B",
        "Heroic barbed blade, radial ×1.5 about bore",
        True,
        0,
        "heroic",
        HEROIC_HEAD_FACTOR,
    ),
    Part(
        "03h_collar_tube",
        "A_A_A_A_A_A_A_A_B",
        "Heroic collar tube, radial ×1.5 about bore",
        True,
        0,
        "heroic",
        HEROIC_HEAD_FACTOR,
    ),
)
ALL_PRINT_PARTS: tuple[Part, ...] = PARTS + HEROIC_PARTS
PART_BY_NAME = {p.name: p for p in ALL_PRINT_PARTS}
HEROIC_NAMES = tuple(p.name for p in HEROIC_PARTS)
SHAFT_NAMES = tuple(p.name for p in PARTS if p.name.startswith(("04_", "05_", "06_", "07_", "08_", "09_")))
SHAFT_SHAFT_JOINTS = tuple((SHAFT_NAMES[i + 1], SHAFT_NAMES[i]) for i in range(len(SHAFT_NAMES) - 1))

PLATES = (
    ("All parts + both heads", tuple(p.name for p in ALL_PRINT_PARTS)),
    ("Blade heads (faithful + heroic)", tuple(p.name for p in PARTS[:3]) + HEROIC_NAMES),
    ("Shaft + tail", tuple(p.name for p in PARTS[3:])),
)

# Joint seam step limits (assembled radial step between mating contours, mm).
# Round-to-round shaft/collar joints are straight cuts; the shoulder steps
# below are the source model's small intentional shoulders, scaled down.
JOINT_MAX_STEP_MM = {
    ("02_barbed_blade", "01_tip_blade"): 0.02,  # identical lens outline
    ("03_collar_tube", "02_barbed_blade"): 0.05,  # blade width fits collar disc
    ("04_shaft_1", "03_collar_tube"): 0.05,  # collar lower face -> shaft 1
    ("05_shaft_2", "04_shaft_1"): 0.02,
    ("06_shaft_3", "05_shaft_2"): 0.02,
    ("07_shaft_4", "06_shaft_3"): 0.02,
    ("08_shaft_5", "07_shaft_4"): 0.02,
    ("09_shaft_6", "08_shaft_5"): 0.02,
    ("10_taper", "09_shaft_6"): 0.05,  # taper rim slightly wider than shaft
    ("11_tail_knob", "10_taper"): 0.02,
}
