"""Split/snap peg + collar builders shared by hub and gauge."""

from __future__ import annotations

import build123d as b

from printkit.geometry import box_at

from .. import params


def build_collar_chamfered() -> b.Compound:
    """Collar disc around the peg axis, centred at z=0.

    Underside (seated: rests on base) is flat full Ø; top rim has a 45 deg
    chamfer so the hub prints peg-up without supports.
    """
    r = params.COLLAR_D / 2.0
    ch = min(params.COLLAR_TOP_CHAMFER, params.COLLAR_T - 0.15)
    z_bot = -params.COLLAR_T / 2.0
    cyl_h = params.COLLAR_T - ch
    cyl = b.Solid.make_cylinder(r, cyl_h).moved(b.Location((0, 0, z_bot)))
    if ch > 1e-6:
        cone = b.Solid.make_cone(r, r - ch, ch).moved(b.Location((0, 0, z_bot + cyl_h)))
        return cyl + cone
    return cyl


def build_split_peg(
    diameter: float,
    length: float = params.PEG_LEN,
    barb_delta: float | None = None,
) -> b.Part:
    """Split snap peg in local frame: root at z=0, tip at z=-length.

    Profile from root to tip: shaft radius r -> barb step out to r+delta ->
    linear ramp down to (r - tip_lead) at the tip.  Slot along X of width
    PEG_GAP leaves two flexible half-legs.
    """
    r = diameter / 2.0
    delta = params.PEG_BARB_DELTA if barb_delta is None else barb_delta
    if r - params.PEG_TIP_LEAD <= 0.3:
        raise ValueError(f"peg Ø{diameter} too small for tip lead")
    ramp_h = min(params.PEG_BARB_RAMP, length * 0.6)
    tip_r = r - params.PEG_TIP_LEAD
    barb_r = r + delta
    z_tip = -length

    ramp = b.Solid.make_cone(tip_r, barb_r, ramp_h).moved(b.Location((0, 0, z_tip)))
    shaft_h = length - ramp_h
    shaft = b.Solid.make_cylinder(r, shaft_h).moved(b.Location((0, 0, z_tip + ramp_h)))
    peg = ramp + shaft

    slot = box_at(
        -params.PEG_GAP / 2.0,
        params.PEG_GAP / 2.0,
        -(r + 2.0),
        r + 2.0,
        z_tip - 0.5,
        0.001,
    )
    return peg - slot


def build_solid_peg(diameter: float, length: float = params.PEG_LEN) -> b.Part:
    """Straight solid test pin (gauge only), small lead-in chamfer at tip."""
    r = diameter / 2.0
    lead = min(0.5, r * 0.3)
    lead_h = min(0.8, length * 0.3)
    cone = b.Solid.make_cone(r - lead, r, lead_h).moved(b.Location((0, 0, -length)))
    shaft = b.Solid.make_cylinder(r, length - lead_h).moved(b.Location((0, 0, -length + lead_h)))
    return cone + shaft


def peg_axis_part(
    diameter: float,
    *,
    split: bool = True,
    barb_delta: float | None = None,
) -> b.Part:
    """Collar (centred at z=0) + peg hanging down (-Z) from collar underside.

    Seated frame: peg points down.  Rotate 180 deg about X for print frame.
    """
    peg = (
        build_split_peg(diameter, barb_delta=barb_delta)
        if split
        else build_solid_peg(diameter)
    )
    peg = peg.moved(b.Location((0, 0, -params.COLLAR_T / 2.0)))
    return build_collar_chamfered() + peg
