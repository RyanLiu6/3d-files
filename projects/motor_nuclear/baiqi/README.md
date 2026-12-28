# Motor Nuclear — Baiqi

Baiqi model parts and design notes.

## Modules

- `nameplate/` — V1 replacement nameplate + base plug, built and tested
  (456/456 checks; single-material keyed ink-only letter tiles with one-way
  hidden keys; contour engraved on the plate; supports disabled; no PLA
  carrier, no gates). Start with [`nameplate/README.md`](nameplate/README.md).
- `stand/` — ratcheted wing-support stand (Part 2), design/close-up inputs
  still pending. See [`stand/README.md`](stand/README.md).

Combined design history, reference measurements, open questions, and the
wing-support plan: [`PLAN.md`](PLAN.md).

Design/published updates are tracked in
[`CHANGELOG.md`](../../../CHANGELOG.md); the nameplate stays V1 across updates.

## Printer / material baseline

Bambu Lab X2D, default 0.4 mm nozzle, Textured PEI Plate. Primary material is
**Bambu PETG Matte White**; **Bambu ABS White** is the fallback only if PETG
is unsatisfactory. The plate (with its engraved contour and hidden key
bosses) and the five keyed ink-only letter tiles all print in the **same main
material** (one filament, one nozzle). Each tile drops into its matching
0.6 mm ink pocket in the one-way keyed orientation and is glued in place.
There is no PLA carrier or auxiliary-nozzle material — the earlier PETG-on-PLA
carrier print failed because PETG does not bond to PLA.

The printed design is **white**; lettering and surface colour come from
airbrush paint. Preview renders and 3MF plate thumbnails intentionally use a
**gold nameplate + metallic-red letters** for display; the embedded filament
preset remains white.

## Reference media

The original source photos and loose-fit reference 3MF are kept outside this
repository in the local reference-media library. They are not committed
because they are large raw captures and private reference material.
