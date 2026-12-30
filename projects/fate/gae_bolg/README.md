# Fate Gae Bolg — 250 mm print set

Cu Chulainn's spear from *Fate/stay night*, printed as a segmented model at
**250.0 mm overall length** so it matches the 250 mm Lance of Longinus print
(the 1:1 model is scaled ×0.11532). One filament (white PETG), painted
afterwards. Ships with **two interchangeable head variants** (same 250 mm
length, same Ø1.21 mm keel bore): the faithful head (01–03, original 1:1
proportions) and an optional **heroic** head (01h–03h, radially enlarged
×1.5 about the bore so the 250 mm blade reads visibly bolder: 9.06 mm wide
instead of 6.44 mm, +41 %). Body 04–11 is shared. Both heads print on the
*All parts + both heads* plate (~1.0 g extra) — pick the one you like after
printing.

Two embedded Bambu projects ship: **`gae_bolg_print.3mf` (default, X2D
0.4 mm nozzle)** and **`gae_bolg_print_0.2mm.3mf` (optional 0.2 mm nozzle,
maximum detail)**. The 0.4 mm nozzle prints the silhouette, barbs, collar
and bore at 250 mm, but the finest engraving (~0.24 mm wide × 0.085 mm deep)
and ridge detail are at or below one 0.4 mm bead — use the heroic head and
expect softer engraving. If you need the full 0.2-nozzle fidelity with a
0.4 mm nozzle, print at ~2× length (500 mm).

## Source and license

- **Model:** [Fate-Cu Chulainn-Gae Bulg (1:1 2.16m)](https://makerworld.com/en/models/1999816-fate-cu-chulainn-gae-bulg-1-1-2-16m)
  by **Agresk** on MakerWorld — free download, MakerWorld Standard Digital
  File License (personal printing; not for commercial use/redistribution of
  the files).
- The 11 printable parts are the model's print-plate geometry as segmented by
  the designer (1:1 assembled height 2167.84 mm, source spans 0–2167.84 mm:
  tip blade 177.8, barbed blade 145.0, collar 191.6, six shaft segments
  210/210/220/220/220/201.9, taper 171.5, tail knob 200.0 mm). They were
  extracted from the public preview mesh into welded triangle meshes and kept
  in [`source/gae_bolg_1to1_parts.npz`](source/gae_bolg_1to1_parts.npz)
  (digest pinned in `params.py`), then uniformly scaled.
- The original MakerWorld download also contains the designer's STEP/build
  files; use it if you want the 1:1 CAD. This 250 mm set is a triangle-mesh
  rescale (no STEP export).

## Files

`dist/PETG/`:

- `01_tip_blade.stl` … `11_tail_knob.stl` — 11 faithful spear STLs; plus
  `01h_tip_blade.stl`, `02h_barbed_blade.stl`, `03h_collar_tube.stl` — the
  heroic head variant (14 STLs total). All upright (Z = spear axis), base
  on Z=0, centred on the bed origin.
- `gae_bolg_print.3mf` — **default project**, X2D **0.4 mm nozzles**,
  Bambu PETG Matte, 0.08 mm layers, both heads on plate 1:
  1. **All parts + both heads** — 14 objects (11 faithful + 3 heroic):
     slicer estimate **~1 h 22 min, 3.43 g**;
  2. **Blade heads (faithful + heroic)** — 6 objects 01–03 + 01h–03h
     (**~56 min, 1.61 g**);
  3. **Shaft + tail** — 8 objects 04–11 (**~1 h 6 min, 1.83 g**).
- `gae_bolg_print_0.2mm.3mf` — same meshes/plates/objects with the **0.2 mm
  nozzle** profile (0.06 mm layers, maximum detail):
  1. plate 1 **~2 h 22 min, 3.22 g**; 2. plate 2 **~1 h 30 min, 1.50 g**;
  3. plate 3 **~1 h 40 min, 1.72 g**.
- `preview_assembled.png`, `preview_parts.png`, `preview_plates.png` —
  faithful vs heroic full-spear views, head close-ups and overlay, part
  grid (crimson = faithful, amber = heroic), and colour-coded bed layout
  with 5 mm brims.
- `painting_mask_guide.png` — illustrated dry-fit checklist, mask map
  (orange = flat joint faces, blue = bore openings), paint zones and paint
  order for both head variants (shown below).

| # | Part | Scales to (mm) | Notes |
|---|------|----------------|-------|
| 01 | `01_tip_blade` | 1.91 × 4.12 × 20.51 | flat lens point; stays upright in assembly |
| 02 | `02_barbed_blade` | 2.26 × 6.44 × 16.72 | 3 barb tiers, 10 engraved knotwork lines per face |
| 03 | `03_collar_tube` | 6.22 × 6.22 × 22.10 | bell flare Ø6.22 (nominal 6.23), rims Ø3.41/Ø3.14 |
| 01h | `01h_tip_blade` | 2.31 × 5.58 × 20.51 | heroic tip, radial ×1.5 about bore |
| 02h | `02h_barbed_blade` | 2.88 × 9.06 × 16.72 | heroic barbed blade, 3 tiers, engraving 0.085 mm deep |
| 03h | `03h_collar_tube` | 8.72 × 8.72 × 22.10 | heroic collar, bell Ø8.73, rims Ø4.51/Ø4.11 |
| 04–09 | `04_shaft_1` … `09_shaft_6` | 3.30 × 3.30 × 23.28–25.37 | 2-start helical ridges, relief 0.116 mm |
| 10 | `10_taper` | 4.09 × 4.08 × 19.78 | cone Ø3.28 → Ø2.89 |
| 11 | `11_tail_knob` | 4.07 × 4.07 × 23.06 | bulb Ø4.07 (nominal 4.08), end cap Ø0.33 |

Solid volume: 11-part faithful spear 1648 mm³ (≈2.3 g PETG at 100 %
infill); with both heads printed 2360 mm³ (≈3.2 g).

## Two head variants

| | Faithful 01–03 | Heroic 01h–03h |
|---|---|---|
| Blade width (barbed) | 6.44 mm | **9.06 mm** (×1.41 outer, +41 %) |
| Collar bell / rims | Ø6.22 / Ø3.41, Ø3.14 mm | Ø8.73 / Ø4.51, Ø4.11 mm |
| Engraving depth / width | 0.061 mm / ~0.22 mm | **0.085 mm** / ~0.24 mm |
| Heights / overall length | 20.51 + 16.72 + 22.10 = 59.33 mm | identical (250.0 mm total) |
| Keel bore | Ø1.21 mm | Ø1.21 mm (preserved) |
| Collar → shared Ø3.07 shaft | flush shoulder (0.02 mm) | 0.52 mm flange step |

The heroic head is a radial remap of the same source meshes about the bore
axis (`r' = r_bore + (r − r_bore) × 1.5`): the bore diameter, closed tip
point, heights and all three head seams stay intact, and the collar/shaft
interface becomes a ~0.52 mm intentional flange/step instead of a near-flush
shoulder. Its deeper/wider engraving is easier to read after paint.
Printing both heads on plate 1 costs ~1.0 g PETG / ~28 min; glue on whichever
you prefer (or paint both and swap for photos).

## Print settings (PETG)

The 3MFs embed `profiles/bambu_profile_PETG_0.4mm.json` (default) and
`profiles/bambu_profile_PETG_0.2mm.json` (high detail), derived from the
official BambuStudio presets for the X2D:

| Setting | 0.4 mm profile — `gae_bolg_print.3mf` | 0.2 mm profile — `gae_bolg_print_0.2mm.3mf` |
|---|---|---|
| Printer | Bambu Lab X2D 0.4 nozzle (`printer_variant 0.4`, nozzle Ø0.4 ×2) | Bambu Lab X2D 0.2 nozzle (`printer_variant 0.2`, nozzle Ø0.2 ×2) |
| Filament | Bambu PETG Matte @BBL X2D 0.4 nozzle — **white** | Bambu PETG Matte @BBL X2D 0.2 nozzle — **white** |
| Nozzle / bed | 245 °C initial, 250 °C layers; bed 70 °C; flow 0.95 | 245 °C initial, 270 °C layers; bed 70 °C; flow 0.95 |
| Layers | **0.08 mm** (0.20 mm initial), max 0.28 | 0.06 mm (0.10 mm initial), max 0.14 |
| Line widths | outer 0.42 / inner 0.45 / sparse 0.45 / internal solid 0.42 (initial 0.50) | 0.22 everywhere (initial 0.25) |
| Walls | 2 loops (solid 100 % infill), Arachne, min feature 15 %, transition filter 10 % | 4 loops, Arachne, same feature controls |
| Infill | **100 %**, Rectilinear (`zig-zag`; `rectilinear` is not a Bambu enum and breaks 3MF load) | **100 %**, Rectilinear (`zig-zag`) |
| Support / prime tower | **off** / **off** | **off** / **off** |
| Brim | `outer_only`, 5 mm (4 mm between brims, ≥2 mm to bed edge) | `outer_only`, 5 mm |
| Speeds | outer wall 60, inner 120, infill 100, bridge 25 (volumetric cap 13–21 mm³/s) | outer wall 60, inner 150, infill 100, bridge 25 (volumetric cap 0.5–2 mm³/s) |

Slicer notes:

- **0.4 mm nozzle (default project) — fidelity limit at 250 mm.** The
  silhouette, 3 barb tiers, 10° collar flare, bore and all 10 butt joints
  print per the model checks, but the detail features are smaller than one
  0.4 mm bead: heroic engraving is ~0.24 mm wide × 0.085 mm deep (~1 layer at
  0.08 mm), faithful engraving ~0.22 mm × 0.061 mm (<1 layer), and shaft
  ridges are 0.116 mm relief (~1.5 layers) with ~0.43 mm bands (~1 bead).
  Expect **softer knotwork and helix ridges**; the heroic head retains more
  than faithful. For full 0.2-nozzle fidelity on a 0.4 nozzle, print at
  ~2× length (500 mm) so features double, or use the 0.2 mm profile.
- **0.2 mm nozzle profile** is the high-detail option; at 250 mm the
  engraving is ~1 layer deep and ridges ~2 layers deep, as designed.
- All parts print upright; the 10 seams are flat butt joints whose mating
  faces match (verified in `checks.py`). Do not flip parts on the plate.
- **Mask before paint:** orange bands in `painting_mask_guide.png` = flat
  butt-joint faces (all 10 joints, both sides = 20 faces; tape trimmed to
  the rim); blue = Ø1.21 mm bore openings (plug, then clear with the rod
  after clear coat). Everything else gets paint — including barbs,
  engraving and ridge valleys. Test-fit dry and again painted, then glue.
- Tiny footprints with Ø1.21 mm bores: clean the PEI plate, keep
  elephant-foot compensation 0.15 (already in both profiles), and let the
  first layer cool before the next plate if you print in batches. With the
  0.4 mm nozzle, Arachne may still leave the bore tight — test-fit the 1.2 mm
  rod early and hand-ream a part if needed. If Bambu Studio warns that the
  embedded profile differs from your local X2D preset, keep the project
  settings and select the matching nozzle profile.
- Filament preset stays **white**; preview renders and 3MF thumbnails are
  intentionally crimson to show the paint scheme.

## Assembly

Stack tip → tail as the part numbers count (01 = point, 11 = tail knob).
Pick **one** head (`01, 02, 03` faithful or `01h, 02h, 03h` heroic) and use
the shared body `04–11`. 01/01h assemble as-printed (tip up); 02–11 (and
02h/03h) flip **180° about the spear axis**, so every STL base (`z=0`) points
toward the tip and its top face mates with the next part. Orient by diameter:

```
tip 01 ─ 02 barbed (lens 4.13 mm) ─ 03 collar ─ 04..09 shafts (Ø3.07) ─ 10 taper ─ 11 tail bulb
    or
tip 01h ─ 02h barbed (blade 9.06 mm) ─ 03h collar (0.52 mm flange) ─ 04..09 ─ 10 ─ 11
```

Keel:

- All parts share a coaxial **Ø1.21 mm bore** (source Ø10.48 mm × scale),
  open through every butt joint, closed 1.4 mm before the tip point and
  0.9 mm before the tail cap (247.8 mm open span).
- Recommended keel: **1.2 mm steel rod/wire**, cut **~246 mm**. Nominal
  bore clearance is only +0.011 mm on diameter, so test-fit: print one shaft
  first; if the bore is tight from elephant foot/flow, ream it with a
  1.2 mm drill bit or run a 1.2 mm rod through with light sanding before
  gluing. Alternative: **1.0 mm piano wire** (looser, fill with CA/epoxy).
- Dry-fit all 11 chosen parts on the rod (test-fit the spare head off-rod),
  check ridge lines across the 5 shaft seams and the barbed-blade outline at
  the tip joint, then glue joints with thin CA or 5-minute epoxy. Painted
  parts: mask the mating faces and the bore ends first; paint thickness on
  joint faces will open a visible gap at 250 mm scale. The heroic collar's
  0.52 mm step over shaft 1 is a designed flange, not a gap — glue it flush
  on the plane and the rim overhang stays even all around.

## Painting guide

![Gae Bolg test-fit, masking and paint guide](dist/PETG/painting_mask_guide.png)

Printed white PETG is a good base for airbrush or brush paint; the sculpt
detail is shallow (scale 1:8.7), so paint strategy matters:

1. **Wash** (dish soap) and dry; scuff lightly with 1000–1500 grit only on
   broad surfaces — avoid sanding the blade faces and shafts hard.
2. **Primer:** one very thin coat of white/grey primer or adhesion promoter
   for PETG. Do **not** use high-build filler primer or heavy wet sanding on
   the barbed blade or shafts: the engraving (0.06 mm faithful / 0.085 mm
   heroic ≈ 1–1.4 layers) and ridge grooves (0.12 mm) will fill in.
3. **Base colours (Fate/stay night Gae Bolg):** crimson red for the blade +
   barbs (01–02 or 01h–02h), the six shaft segments (04–09) and taper (10);
   dark gunmetal/steel accent on the collar (03/03h) and tail knob (11),
   with optional red or gold rings on the collar; keep the six shaft
   segments uniform so the helix reads continuously across seams.
4. **Panel-line wash** is what makes the 250 mm detail pop: apply a thin
   dark brown/black oil or acrylic wash over the barbed blade and shafts;
   capillary action pulls paint into the 0.06–0.085 mm knotwork lines and spiral
   ridge valleys. Wipe the flats back with a cloth damp with thinner/alcohol
   while the wash is still wet. The engraved knotwork will read as crisp
   dark linework from normal viewing distance.
5. **Highlights:** after the wash dries, dry-brush light crimson/edge
   highlight along the barb edges and ridge crests; airbrush a subtle
   gradient up the blade.
6. **Finish and assemble:** satin or semi-gloss clear coat (PETG-friendly
   acrylic), then glue on the rod. The 10 butt joints are tight; putty is
   normally unnecessary — if you fill a seam, mask the adjacent grooves.

Material-formula note: use paints rated for plastics or add a PETG adhesion
promoter; test on the brim/plate skirt before committing to the model.

## Reproduce and verify

Run from the repository root:

```sh
uv sync
uv run python -m projects.fate.gae_bolg.build
uv run python -m projects.fate.gae_bolg.checks
uv run pytest
```

`build.py --no-previews` skips the matplotlib renders (including
`painting_mask_guide.png`). `checks.py` runs
**369 checks** over the committed outputs (including a real Bambu Studio CLI
slice of all three plates for **both** nozzle profiles when the app is
installed; set `BAMBU_STUDIO_CLI` to the binary path or `0` to skip):

- **Source:** pack digest, 11 closed source meshes, 1:1 length 2167.84 mm,
  scale ×0.115322 = 250.0 mm.
- **STLs (all 14: faithful 01–11 + heroic 01h–03h):** watertight, consistent
  normals, triangle count = source (no repair), volume within 0.2 % of
  transformed mesh, flat bed contact, bbox.
- **Overhang / supports:** every triangle >55° down-facing is a narrow ledge —
  max strip 0.231 mm (heroic collar ring, ~1.05 line widths; faithful parts
  ≤0.152 mm), total steep area ≤7.21 mm² (criterion ≤0.25 mm strip and
  ≤10 mm²); no supports needed.
- **Detail geometry at 250 mm (measured on STLs; printability depends on nozzle — see print notes):**
  - bore Ø1.211 mm coaxial within 0.025 mm, open 99 % of each middle part,
    both ends open on all butt joints;
  - shafts: ridge relief median 0.116 mm (≥0.52 line width, 2 layers of
    0.06 mm), band arc min 0.38 mm (≥1.7 line widths, median 0.40–0.51 mm
    depending on slice), 2–5 ridge bands per cross-section;
  - faithful barbed blade: 10 engraved grooves per face (40 across 4 scans),
    depth 0.061 mm median (≈1 layer), median width 0.30 mm measured; 3 barb
    tiers at z=10.03/12.58/15.98 mm, 2 notches 2.49–2.95 mm deep; max blade
    width 6.43 mm; collar bell Ø6.22 vs rim Ø3.41/Ø3.14 (flare ratio 1.83);
  - heroic barbed blade (02h): 10 grooves per face, depth **0.083–0.087 mm**
    (1.38–1.45 layers), median width 0.24 mm; 3 barb tiers at the same z,
    notches 3.72–4.38 mm deep; max blade width **9.04 mm**; collar bell
    **Ø8.73** vs rims Ø4.51/Ø4.11 (flare ratio 1.94);
  - shared body: tail bulb Ø4.07, cap Ø0.33; taper Ø3.28 → Ø2.89.
- **Assembly (faithful):** assembled extent 250.000 mm; all 10 joints have
  coaxial open bores; shaft/shaft ridge seam centers match within 0–2° with
  residual profile p95 ≤0.018 mm; other joints within 0.002–0.037 mm radial
  step; keel bore open span 247.8 mm.
- **Heroic head seams/interface:** 01h/02h lens contour step max 0.043 mm
  (p95 0.024); 02h lens r 1.03–2.27 mm fits 03h collar rim r 2.23 mm
  (roundness 0.004, step +0.040); 03h bottom rim Ø4.11 over Ø3.07 shaft =
  0.516 mm controlled flange (nominal 0.520); bore Ø1.211 mm unchanged;
  heights/overall 250.0 mm unchanged.
- **Bambu Studio:** CLI `--info` reports `manifold = yes` for all 28 objects
  in both projects; CLI `--slice` succeeds on all 6 plate slices with
  `error_string: Success.` and empty `warning_message`:
  - **0.4 mm** (`gae_bolg_print.3mf`): plate 1 14 objects **3.43 g / ~82 min**,
    plate 2 6 objects **1.61 g / ~56 min**, plate 3 8 objects **1.83 g /
    ~66 min**; 0.08 mm layers, 2 walls, no supports.
  - **0.2 mm** (`gae_bolg_print_0.2mm.3mf`): plate 1 **3.22 g / ~142 min**,
    plate 2 **1.50 g / ~90 min**, plate 3 **1.72 g / ~100 min**; 0.06 mm
    layers, 4 walls, no supports.
- **3MF (both projects):** parse in lib3mf; embedded profile equals the
  matching JSON preset; X2D 0.4 mm / 0.08 mm / 2-wall and X2D 0.2 mm /
  0.06 mm / 4-wall profiles, Arachne, 100 % (Rectilinear / `zig-zag`) PETG
  Matte, 4-slot extruder variant arrays, no cross-nozzle preset ids;
  3 plates / 28 duplicate objects / 56 assemble items per project, all
  watertight and volume-matched; brim boxes disjoint with 4.00 mm clear gap
  and inside the 256 mm bed; no private paths in either package.
