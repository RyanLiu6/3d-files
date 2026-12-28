"""All dimensions for the Motor Nuclear Baiqi nameplate test plug.

Units: millimetres. Shared by build.py and checks.py.

Coordinate frame ("seated"): X = plaque width, Z = up, Y = depth.
The plate bottom edge centre sits at the origin; the peg axis is the world Z
axis (peg points down into the base hole).  The plate leans back by
PLAQUE_LEAN_DEG about X through the origin.  Front face (text) faces -Y.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from printkit.glyphs import FontFace, find_font

# ---------------------------------------------------------------- text ----
DESIGN_VERSION = "V1"  # stays V1 across updates; see CHANGELOG.md
TITLE = "天暴星"
NAME = "白起"

# First candidate that exists and covers every character is used.
# macOS system fonts; generated STLs do not depend on them at runtime.
FONT_CANDIDATES = [
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 2),  # W6, mecha look
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
    ("/Library/Fonts/Arial Unicode.ttf", 0),
]

TITLE_GLYPH_H = 15.0  # ink height, mm (W6 bold strokes; counters ~0.65+ mm)
NAME_GLYPH_H = 15.0
TITLE_TRACK = 1.8  # ink-to-ink gap between glyphs, mm (fits 60 mm plate)
NAME_TRACK = 3.0
ROW_GAP = 3.0  # gap between title ink bottom and name ink top, mm
MIN_COUNTER_D = 0.6  # keep 暴/星 counters (0.65+ mm at 15 mm title); smaller holes are filled

# --------------------------------------------------------------- plate ----
PLATE_W = 60.0
PLATE_H = 40.0
PLATE_T = 3.2
PLATE_CORNER_R = 4.0
PLAQUE_LEAN_DEG = 15.0  # backward lean when seated (0 = vertical like stock)

BORDER_W = 1.4  # raised frame width on front face
BORDER_H = 0.4  # raised frame height above front face (2 x 0.2 mm layers)
BORDER_EMBED = 0.3  # overlap into plate for clean union

# Ink-only letter tiles + contour engraved on the plate. Each tile is the glyph
# ink silhouette extruded to 1.4 mm: the bottom 0.6 mm is a hidden seat/glue
# base inside a matching plate pocket, and the top 0.8 mm is the visible
# letter relief above the plate face. Counters stay open through the tile so
# plate and tiles can be airbrushed separately with zero masking. The contour
# outline is an engraved groove in the plate itself (same paint as plate).
# A hidden off-centre boss on each pocket floor + matching blind hole in each
# tile back makes the fit one-way and prevents flipped/rotated seating.
LETTER_RELIEF = 0.8  # visible letter height above plate face
TILE_BACKING_T = 0.6  # hidden seat/glue thickness in the plate pocket
TILE_T = TILE_BACKING_T + LETTER_RELIEF  # total tile thickness = 1.4 mm
TILE_QUAD_SEGS = 16  # arc resolution for buffers (round joins)
TILE_CLEARANCE = 0.25  # per-side drop-in clearance in the plate pocket
TILE_POCKET_DEPTH = TILE_BACKING_T  # pocket depth: relief starts at plate face

# Counters narrower than this are filled in the plate pocket cutter (no thin
# plate island). 白's two large counters remain as plate islands.
POCKET_MIN_ISLAND_D = 1.0

# Engraved contour line on the plate front face (replaces the old tile halo).
CONTOUR_OFFSET = 0.9  # groove centreline offset outside letter ink
CONTOUR_GROOVE_W = 0.4  # groove width (cut depth = CONTOUR_GROOVE_D)
CONTOUR_GROOVE_D = 0.4  # 2 x 0.2 mm layers
CONTOUR_QUAD_SEGS = 16

# Hidden 走+己 bridge on 起: bottom two layers only, below plate face when seated.
BRIDGE_W = 0.8
BRIDGE_T = 0.4
BRIDGE_OVERLAP = 0.3  # overlap into each glyph for a clean union

# One-way alignment key: boss on pocket floor, blind hole in tile back.
# Hole depth = hidden seat (0.6); boss height 0.4 leaves 0.2 vertical clearance
# under the hole roof bridge (1.2 mm span, 3 layers from the bed).
KEY_HOLE_D = 1.2
KEY_BOSS_D = 0.8  # 0.2 mm radial clearance in the hole
KEY_BOSS_H = 0.4
KEY_HOLE_DEPTH = TILE_BACKING_T
KEY_WALL_MIN = 0.25  # minimum solid ink wall around the hole
KEY_GRID_STEP = 0.1  # candidate search resolution for the off-centre key

# ---------------------------------------------------------------- peg -----
# Peg fit is per material: print peg_gauge.stl in PETG and in ABS, pick the
# relaxed shaft Ø for each from the peg labelled value (Ø x10, e.g. 62 = 6.2),
# then set PETG_PEG_D / ABS_PEG_D below and rebuild.
PETG_PEG_D = 6.8  # +0.4 mm over the 6.4 mm prototype peg (prototype PETG print was loose)
ABS_PEG_D = 6.8
PEG_LEN = 7.5  # peg protrusion below collar underside
PEG_GAP = 1.4  # split slot width (along X)
PEG_TIP_LEAD = 0.6  # tip radius reduction (insertion lead-in)
PEG_BARB_DELTA = 0.25  # radial barb step beyond shaft radius (barb OD = peg_d + 0.5)
PEG_BARB_RAMP = 1.8  # ramp length from tip toward barb step

# Photo/inferred effective Baiqi base hole diameter (no calipers).  Used for
# fit advice in checks.py and as the gauge target range.
BASE_HOLE_D_MIN = 6.8
BASE_HOLE_D_MAX = 7.0


@dataclass(frozen=True)
class MaterialProfile:
    """Per-material build settings. Geometry is shared; only peg fit varies."""

    name: str
    peg_d: float  # relaxed shaft Ø selected with peg_gauge printed in this material
    barb_delta: float  # radial barb step for hub + gauge printed in this material


MATERIAL_ORDER = ("PETG", "ABS")
DEFAULT_MATERIAL = "PETG"
MATERIALS = {
    "PETG": MaterialProfile("PETG", PETG_PEG_D, PEG_BARB_DELTA),
    "ABS": MaterialProfile("ABS", ABS_PEG_D, PEG_BARB_DELTA),
}


def material(name: str) -> MaterialProfile:
    try:
        return MATERIALS[name]
    except KeyError:
        raise KeyError(f"unknown material {name!r}; expected one of {MATERIAL_ORDER}") from None


@lru_cache(maxsize=1)
def font() -> FontFace:
    """Resolve the first project font covering all lettering and gauge labels."""
    return find_font(FONT_CANDIDATES, TITLE + NAME + "0123456789.sS")


COLLAR_D = 7.1
COLLAR_T = 2.6  # collar height: thicker + 45 deg top chamfer shrinks the flat
# print-bottom face (collar use-top) to ~Ø2.2 so it sits almost entirely on the
# hub/flange with a support-free first layer (FDM printability)
COLLAR_TOP_CHAMFER = 2.45  # 45 deg chamfer on collar top (leaves 0.15 full-Ø band)
COLLAR_PLATE_CLEARANCE = 0.08  # gap between collar top and lowest plate corner

# --------------------------------------------------------- plug hub ------
# Separate glue-on hub: mounting flange on the plate back + fin + collar + peg.
# (Plaque plate prints flat with zero supports; hub prints peg-up with brim.)
FLANGE_W = 24.0
FLANGE_H = 12.0
FLANGE_T = 2.4  # thicker flange: stiffer hub + 24 x 2.49 mm print foot (ABS warp)
FIN_ROOT_INSET = 0.5  # fin root sits this far inside flange back face
FIN_T = 2.4
FIN_LEN = 10.0  # fin length up the flange back face (<= FLANGE_H)
FIN_COLLAR_INSET = 0.35  # fin outer point sits this far inside collar rim
FIN_COLLAR_ROOT_Z = 0.30  # fin outer point height above collar underside

# Peg axis is shifted this far behind the plate mid-thickness plane so the
# collar tucks under the flange back edge (strong hub joint + real gusset).
# Also centres the collar's small print-bottom flat face on the flange strip
# for a supported, support-free hub print.
PEG_Y_SHIFT = 2.6

# -------------------------------------------------------------- gauge -----
GAUGE_SPLIT_D = [5.4, 5.6, 5.8, 6.0, 6.2, 6.4, 6.6, 6.8, 7.0, 7.2]
GAUGE_SOLID_D = [6.8, 7.0]
GAUGE_PITCH = 12.0  # room for 4 mm labels ("68S" = 10.2 mm wide with tracking)
GAUGE_BAR_H = 3.0  # 15 x 0.2 mm layers; same for PETG and ABS
GAUGE_BAR_W = 22.0
GAUGE_BAR_PAD = 6.5  # keeps outer labels >= 1 mm inside the bar ends
GAUGE_PEG_Y = 3.5
# Labels are diameter x 10 without the dot ("54" = 5.4 mm), "S" = solid pin.
GAUGE_LABEL_H = 4.0
GAUGE_LABEL_TRACK = 0.2
GAUGE_LABEL_Y = -5.8
GAUGE_LABEL_RAISE = 0.4

# --------------------------------------------------------- test plate -----
TEST_PLATE_W = 34.0
TEST_PLATE_H = 20.0
TEST_PLATE_R = 3.0

# ------------------------------------------------------------ helpers -----
LEAN_RAD = math.radians(PLAQUE_LEAN_DEG)


def collar_top_z() -> float:
    """World z of collar top face.

    Plate bottom corner lowest point is -(PLATE_T/2)*sin(lean); keep the
    collar just under it so hub and plate never interfere in the assembly.
    """
    return -(PLATE_T / 2.0) * math.sin(LEAN_RAD) - COLLAR_PLATE_CLEARANCE


def collar_center_z() -> float:
    return collar_top_z() - COLLAR_T / 2.0


def collar_center() -> tuple[float, float]:
    """World (y, z) of collar centre / peg axis."""
    return (PEG_Y_SHIFT, collar_center_z())


def fin_yz() -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """World (y, z) triangle of the gusset fin: flange root bottom, root top, collar.

    The collar point sits near the collar underside (FIN_COLLAR_ROOT_Z above
    it), where the 45 deg chamfer still leaves the full wall radius, so the
    fin overlaps solid collar material rather than the chamfered void.
    """
    root_y = PLATE_T / 2.0 + FLANGE_T - FIN_ROOT_INSET
    ay, az = rotate_seated(root_y, 0.0)
    by, bz = rotate_seated(root_y, FIN_LEN)
    cy = PEG_Y_SHIFT + COLLAR_D / 2.0 - FIN_COLLAR_INSET
    cz = collar_top_z() - COLLAR_T + FIN_COLLAR_ROOT_Z
    return (ay, az), (by, bz), (cy, cz)


def seat_height() -> float:
    """Plate front-bottom corner height above base surface when plugged."""
    front_corner = (PLATE_T / 2.0) * math.sin(LEAN_RAD)
    collar_bottom = collar_center_z() - COLLAR_T / 2.0
    return front_corner - collar_bottom


def hub_top_cut_z() -> float:
    """World z of the horizontal trim across the hub flange top.

    The flange leans with the plate, so its top face is 15 deg off horizontal.
    Cutting everything above the flange's back-top corner gives a flat 24 mm
    wide horizontal shelf:
      - in use: flush horizontal top on the flange;
      - in print (flipped peg-up): a flat 24 x ~2.07 mm bed contact face,
        so the hub no longer balances on a knife edge.
    """
    return rotate_seated(PLATE_T / 2.0 + FLANGE_T, FLANGE_H)[1]


def row_centers_z(plate_h: float = PLATE_H) -> tuple[float, float]:
    """(title_center_z, name_center_z) in plate-local height coordinates."""
    block = TITLE_GLYPH_H + ROW_GAP + NAME_GLYPH_H
    z0 = plate_h / 2.0 - block / 2.0
    name_z = z0 + NAME_GLYPH_H / 2.0
    title_z = z0 + NAME_GLYPH_H + ROW_GAP + TITLE_GLYPH_H / 2.0
    return title_z, name_z


def rotate_seated(y: float, z: float) -> tuple[float, float]:
    """Rotate plate-local (y, z) by -PLAQUE_LEAN_DEG about X."""
    c, s = math.cos(LEAN_RAD), math.sin(LEAN_RAD)
    return y * c + z * s, -y * s + z * c
