# Motor Nuclear — Baiqi

Baiqi model parts and design notes.

## Modules

- `nameplate/` — V1 replacement nameplate + base plug, built and tested
  (484/484 checks; Bambu Studio CLI slices both PETG and ABS, all 5 plates).
  Start with [`nameplate/README.md`](nameplate/README.md).
- `stand/` — ratcheted wing-support stand (Part 2), design/close-up inputs
  still pending. See [`stand/README.md`](stand/README.md).

Combined design history, reference measurements, open questions, and the
wing-support plan: [`PLAN.md`](PLAN.md).

Design/published updates are tracked in
[`CHANGELOG.md`](../../../CHANGELOG.md); the nameplate stays V1 across updates.

## Printer / material baseline

Bambu Lab X2D, default 0.4 mm nozzle, Textured PEI Plate. Primary material is
**Bambu PETG Matte White**; **Bambu ABS White** is the fallback only if PETG
is unsatisfactory. Letter carriers use **Bambu PLA Basic** on the auxiliary
nozzle (sacrificial release layer).

The printed design is **white on white** (plate and letters both use the
white main filament). Preview renders and 3MF plate thumbnails intentionally
use a **gold nameplate + metallic-red letters** for display; the embedded
filament preset remains white.

## Reference media

The original source photos and loose-fit reference 3MF are kept outside this
repository in the local reference-media library. They are not committed
because they are large raw captures and private reference material.
