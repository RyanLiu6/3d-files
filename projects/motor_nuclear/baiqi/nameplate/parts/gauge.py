"""Fit-test gauge: row of split + solid pegs with diameter labels."""

from __future__ import annotations

import build123d as b
from shapely import affinity

from printkit import geometry, glyphs
from printkit.geometry import rounded_rect_face

from .. import params
from .peg import peg_axis_part


def gauge_entries() -> list[dict]:
    """Ordered gauge pegs: all split diameters then the solid pins.

    Labels are Ø x 10 without the dot ("54" = 5.4 mm) to stay printable at
    FDM stroke widths; "S" marks a solid test pin.
    """
    entries = [
        {"label": f"{round(d * 10):d}", "d": d, "split": True}
        for d in params.GAUGE_SPLIT_D
    ]
    entries += [
        {"label": f"{round(d * 10):d}S", "d": d, "split": False}
        for d in params.GAUGE_SOLID_D
    ]
    return entries


def gauge_bar_length() -> float:
    n = len(gauge_entries())
    return (n - 1) * params.GAUGE_PITCH + 2 * params.GAUGE_BAR_PAD


def build_gauge(barb_delta: float | None = None) -> b.Part:
    """Bar on bed (z 0..GAUGE_BAR_H), pegs up, labels raised on bar top.

    barb_delta matches the hub pegs printed in the same material.
    """
    entries = gauge_entries()
    n = len(entries)
    bar_len = gauge_bar_length()
    bar_h = params.GAUGE_BAR_H

    bar = b.extrude(
        rounded_rect_face(bar_len, params.GAUGE_BAR_W, 3.0, 0.0, 0.0),
        amount=bar_h,
        dir=(0, 0, 1),
    )

    xs = [
        (i - (n - 1) / 2.0) * params.GAUGE_PITCH for i in range(n)
    ]
    pegs = []
    labels = []
    for entry, x in zip(entries, xs):
        # peg_axis_part has collar centred at z=0, peg below.  Flip so the
        # peg points up and the collar sits on the bar top; the collar top
        # face (seating reference) is at z = bar_top + COLLAR_T.
        unit = peg_axis_part(entry["d"], split=entry["split"], barb_delta=barb_delta)
        unit = unit.rotate(b.Axis.X, 180)
        unit = unit.moved(
            b.Location((x, params.GAUGE_PEG_Y, bar_h + params.COLLAR_T / 2.0))
        )
        pegs.append(unit)

        label_geom = glyphs.layout_row(
            entry["label"],
            params.GAUGE_LABEL_H,
            params.GAUGE_LABEL_TRACK,
            params.font(),
        )
        label_geom = affinity.translate(label_geom, xoff=x, yoff=params.GAUGE_LABEL_Y)
        for face in geometry.faces_from_geom(label_geom):
            s = b.extrude(face, amount=params.GAUGE_LABEL_RAISE, dir=(0, 0, 1))
            s = s.moved(b.Location((0, 0, bar_h - 0.05)))
            labels.append(s)

    out = bar
    for p in pegs:
        out = out + p
    for l in labels:
        out = out + l
    return out
