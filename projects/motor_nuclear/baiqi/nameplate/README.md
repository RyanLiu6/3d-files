# Baiqi nameplate test plug V1 (build123d) — PETG primary + ABS alternative

Parametric parts for the Motor Nuclear Baiqi nameplate: two-row Chinese text
(`天暴星` / `白起`) on an enlarged tilted plaque that plugs into the white
Baiqi base with a stock-style split peg.

V1 design notes:

- **Tighter plug**: default peg shaft Ø **6.80 mm** (the initial Ø6.40
  prototype PETG print was loose). Peg gauge covers Ø5.4–7.2 mm (0.2 mm steps).
- **Keyed ink-only letter tiles + contour on the plate (single material)**:
  each tile is the glyph silhouette extruded to **1.4 mm** — a hidden
  **0.6 mm seat/glue base** inside a matching plate pocket plus **0.8 mm
  visible letter relief**. There is no halo on the tile: the **0.8 mm contour
  outline is now a 0.4 mm wide × 0.4 mm deep engraved groove in the plate
  itself**, offset 0.9 mm outside the ink. Plate and contour are one part,
  painted together; tiles are separate accent-colour prints painted with no
  masking. Title `天暴星` gives **3 tiles** (天/暴/星) and name `白起` gives
  **2** (`白` + `起`); `走`+`己` in `起` are joined by a hidden 0.4 mm bottom
  bridge.
- **One-way fit (poka-yoke)**: each pocket has a hidden **Ø0.8 × 0.4 mm
  boss** on its floor and each tile back has a matching **Ø1.2 × 0.6 mm
  blind hole** at an off-centre point in solid ink. The tile drops in only
  one way; flipped or rotated tiles sit 0.4 mm high on the boss and cannot
  seat flush.
- **Counters stay clean and legible:** counters are **through-holes** in the
  tiles. `白` keeps its two large counters as flush plate islands inside the
  pocket; the 7 small title counters open to the 0.6 mm-deep pocket floor
  (no 0.15 mm fragile islands). Counters show the plate colour; zero masking
  needed for the letter paint.
- **All-parts plate:** the 3MF has a fifth plate,
  `All parts (one plate)`, carrying duplicates of all four objects in a
  compact 2×2 layout (18 mm footprint gaps, room for brims, old prime-tower
  corner clear). Plates 1–4 remain as separate plates — print **either** the
  four separate plates **or** plate 5, not both in one job.
- **Scale unchanged at 60 × 40 mm.**

## Versioning and colours

- This design is **V1** and stays V1 across updates. Published changes are
  recorded in [`CHANGELOG.md`](../../../../CHANGELOG.md) by date.
- **Printed design: single-material white.** The plate (with its engraved
  contour) and all five keyed letter tiles use the same white main filament
  (the only filament slot) in the PETG and ABS profiles.
- **Preview renders: two paint schemes.** `preview_gold_plate_red_letters.png`
  (also `preview_nameplate.png`) is gold plate + metallic red letters;
  `preview_red_plate_gold_letters.png` is deep red plate + metallic gold
  letters. These and the embedded 3MF plate thumbnails are display only; the
  print itself is single-material white. The 2D `preview_parts.png` tints the
  tile footprints blue and draws the hidden key hole dashed; those are diagram
  aids, not print-colour instructions.

Module path: `projects/motor_nuclear/baiqi/nameplate/`. Plan and open
questions: [`../PLAN.md`](../PLAN.md) (Baiqi project level, covers the
nameplate and the planned wing-support stand).
All dimensions are in `params.py` (mm). Every printed part is support-free on
a 0.4 mm nozzle at 0.2 mm layer height (Bambu Lab X2D), prints in **PETG**
(primary — Bambu PETG Matte White) or **ABS** (alternative only if PETG is
not good — Bambu ABS White). There is no PLA part and no secondary material.
Both materials print on the X2D default 0.4 mm nozzle and Textured PEI Plate.

## Rebuild

```sh
cd ~/dev/3d-files
uv sync
uv run python -m projects.motor_nuclear.baiqi.nameplate.build
uv run python -m projects.motor_nuclear.baiqi.nameplate.checks
```

Generic geometry, glyph, mesh, preview, Bambu 3MF, and verification helpers
come from the repo's `printkit` package (`src/printkit/`); this module keeps
only Baiqi nameplate-specific geometry, text, profiles, and audit checks.
Outputs go to `projects/motor_nuclear/baiqi/nameplate/dist/PETG/` and
`dist/ABS/` (referred to below as module-relative `dist/`).

The build needs macOS system font Hiragino Sans GB W6 (candidates in
`params.FONT_CANDIDATES`); the exported STLs/STEPs/3MF do not depend on it.
`profiles/bambu_profile_PETG.json` and `profiles/bambu_profile_ABS.json` are
complete single-filament X2D project profiles embedded in each
`nameplate_print.3mf`, built from the official Bambu Studio
v02.09.02.65 profiles:

- one filament `Bambu PETG Matte @BBL X2D 0.4 nozzle` or
  `Bambu ABS @BBL X2D 0.4 nozzle`
- filament mapping `Auto For Flush` to the main nozzle; prime tower disabled
- no auxiliary nozzle or PLA slot in the project

## Output layout — choose by material

Print only from **one** folder per material; each contains a complete set:

```
dist/PETG/  primary print set (Bambu PETG Matte White)
dist/ABS/   alternative set (Bambu ABS White, only if PETG is unsatisfactory)
  peg_gauge.stl   test_plate.stl   plug_hub.stl
  plate.stl       title.stl        name.stl
  plate_seated.step  plug_hub.step  nameplate_assembled.step
  nameplate_print.3mf            letter_placement_guide.svg
  preview_nameplate.png  preview_gold_plate_red_letters.png
  preview_red_plate_gold_letters.png  preview_parts.png
  preview_dimensions.png  preview_plates.png
```

`nameplate_print.3mf` is a **Bambu Studio project**: open it directly with
**File → Open** or drag it into Bambu Studio. It carries **5 plates**,
**8 objects / 14 parts** (4 row objects + hub, each row tile object holding
its keyed letter tile pieces), on the X2D 256 mm bed:

| Plate | Object | Parts | Material |
|---|---|---|---|
| 1 `Plate base` | `plate` | `plate` (1) | main |
| 2 `Title tile` | `title_tile` | `title_tile_1..3` (天, 暴, 星) | main |
| 3 `Name tile` | `name_tile` | `name_tile_1..2` (白, 起) | main |
| 4 `Plug hub` | `plug_hub` | `plug_hub` (1) | main |
| 5 `All parts (one plate)` | copies of `plate`, `title_tile`, `name_tile`, `plug_hub` | 7 parts | main |

Each keyed letter tile is **one solid part** grouped into its row object, all
in one material; there is no multi-part/temperature conflict. Plates 1–4 each
hold one object group centred on the plate; plate 5 holds one copy of each
object in a 2×2 group with 18 mm clear between object footprints. Because
plate 5 duplicates plates 1–4, print either plates 1–4 or plate 5 — not all
five together.

Embedded profile: **Bambu Lab X2D**, default 0.4 mm nozzle, **Textured PEI
Plate**, `0.20mm Standard @BBL X2D` (0.2 mm layers), supports off, Arachne
walls, global 3 walls / 20 % infill, prime tower off, and per-object
overrides:

- `plate`: 3 walls, 20 % infill, 5 mm brim (PETG) / 6 mm (ABS)
- `title_tile`, `name_tile`: 3 walls, 100 % infill, 4 mm brim (PETG) /
  5 mm (ABS)
- `plug_hub`: 4 walls, 100 % infill, 6 mm brim (PETG) / 10 mm (ABS)

The contour is engraved into the plate; every tile part gets the same 3-wall
/ 100 % / letter brim settings and prints flat with its hidden key hole
bridged internally (1.2 mm span, 3 layers above the bed). **Load only the
main material** (PETG or ABS) in the main nozzle; leave the auxiliary nozzle
unused. No preset, plate, or nozzle mapping changes are needed.

`letter_placement_guide.svg` is a 1:1 (60 × 40 mm) template showing the
engraved contour lines, ink pockets, keyed tile outlines, and hidden key
holes as a reference. Print at 100 % if you want a paper check.

`plate.stl`, `test_plate.stl`, `title.stl` and `name.stl` are byte-identical
between material folders. `plug_hub.stl` and `peg_gauge.stl` follow the
material's peg profile; the 3MFs always differ by profile/brims.

### Parts

| File | What | Print orientation |
|---|---|---|
| `peg_gauge.stl` | Fit gauge: 10 split pegs Ø5.4–7.2 (0.2 step) + solid pins 6.8 / 7.0, embossed labels | As exported (bar on bed, pegs up) |
| `test_plate.stl` | Blank 34×20 mm plaque to test fit + 15° lean before the big print | As exported (face up) |
| `plug_hub.stl` | Glue-on plug: 2.4 mm flange + gusset fin + chamfered collar + split peg; V1 peg Ø6.8 | As exported (peg up); add brim |
| `plate.stl` | 60×40×3.6 mm plaque (3.2 slab + 0.4 rim), five 0.6 mm deep ink pockets on the front face, 5 engraved contour grooves (0.4 × 0.4 mm), 5 hidden Ø0.8 key bosses | As exported (front face up, no supports) |
| `title.stl` | `天暴星` keyed ink tiles: 3 separate solids within a 52.4 × 15.0 × 1.4 mm footprint (0.6 hidden seat + 0.8 relief); 7 open through-counters; blind off-centre key hole per tile | Flat on bed |
| `name.stl` | `白起` keyed ink tiles: 2 separate solids (白 + 起 with hidden bottom bridge) within a 33.3 × 15.0 × 1.4 mm footprint; 2 open through-counters; blind off-centre key hole per tile | Flat on bed |
| `nameplate_print.3mf` | Bambu Studio project: 5 plates (four separate + one all-parts), 8 objects / 14 parts, 1 filament (main only) | As arranged (open as project) |

## Keyed ink tiles + plate contour — why and how

The earlier contour halo belonged to the letter tile, so airbrushing a tile
two-tone meant masking every counter and the halo around every stroke. The
contour now lives on the plate instead, and the letter tiles are pure ink
silhouettes — plate and tiles are painted separately in solid colours with
zero masking.

- **Ink-only letter tiles:** each tile is the glyph ink silhouette extruded
  to `TILE_T = 1.4 mm`: `TILE_BACKING_T = 0.6 mm` hidden seat/glue base
  (3 layers) plus `LETTER_RELIEF = 0.8 mm` visible relief (4 layers). There
  is no halo; `天暴星` gives **3 tiles**, `白起` gives **2** (`白` + one
  `起`). Full ink footprint touches the bed, so every stroke is supported and
  the tiles print flat with no supports.
- **Counters are open through-holes:** title `天暴星` keeps all 7 counters;
  `白起` keeps its 2 large counters. In the plate, `白` keeps two flush plate
  islands inside its pocket (`POCKET_MIN_ISLAND_D = 1.0`); the small title
  counters open to the 0.6 mm-deep pocket floor because their islands would
  shrink to 0.15–0.74 mm after clearance.
- **Plate pockets:** `TILE_POCKET_DEPTH = 0.6 mm`; each pocket is the tile
  footprint + `TILE_CLEARANCE = 0.25 mm` per side (0.50 mm across), with the
  kept counter islands. The seat bottom rests on the pocket floor, so the
  visible letters stand **0.8 mm above the plate face (0.4 mm proud of the
  0.4 mm rim)**.
- **Contour on the plate:** an engraved closed line at
  `CONTOUR_OFFSET = 0.9 mm` outside the ink, `CONTOUR_GROOVE_W = 0.4 mm` wide
  × `CONTOUR_GROOVE_D = 0.4 mm` deep. It is part of the plate (painted with
  the plate); the minimum wall to the ink pocket is 0.45 mm and adjacent
  contour bands stay 0.72 mm apart. There are 3 title + 2 name contour loops.
- **`起`:** `走` and `己` are 0.516 mm apart; a hidden `BRIDGE_W = 0.8 mm` ×
  `BRIDGE_T = 0.4 mm` bottom bridge joins them into one printable tile (2
  layers, ending 0.2 mm below the plate face when seated; invisible from the
  front). Pocket and contour footprints include the bridge area.
- **One-way hidden key (poka-yoke):** each pocket floor has a
  `KEY_BOSS_D = 0.8 mm` × `KEY_BOSS_H = 0.4 mm` boss; each tile back has a
  `KEY_HOLE_D = 1.2 mm` × `KEY_HOLE_DEPTH = 0.6 mm` blind hole at an
  off-centre solid-ink point (0.2 mm radial clearance, ≥0.25 mm wall to the
  ink edge). Correct orientation drops flush onto the floor; a flipped tile
  has its flat face down and sits 0.4 mm high on the boss; a rotated tile
  misses the boss and also sits high. The hole roof is a 1.2 mm internal
  bridge printed 3 layers above the bed — no supports.
- **Printability:** tiles print flat seat-down; pockets and grooves open to
  the front face of the plate; key bosses are short pillars inside the
  pockets. No overhangs needing support, no supports in the profiles.

## Painting and assembly workflow

Paint the plate (including the engraved contour) and each tile separately,
then drop the tiles into their keyed pockets and glue. No masking.

1. **Clean and dry-fit.** Remove brims. Dry-fit all five tiles into their
   pockets: each drops in with ~0.25 mm clearance per side and sits flush on
   the pocket floor over its key boss; the boss/hole pair allows only the
   intended orientation. Letters stand 0.4 mm above the rim.
2. **Surface prep.** Scuff visible faces 600–800 → 1000 grit; wipe with IPA.
   Use a plastic-compatible primer/adhesion promoter (test on a spare print).
   A light filler-primer can knock back 0.2 mm layer lines. Keep the **tile
   bottoms** and **pocket floors** clean/bare for glue; painter's tape on the
   backs holds tiles face-up while prepping.
3. **Airbrush — no masks needed.**
   - Spray the plate one base colour; the engraved contour groove and the
     pocket floors get the same colour (dry-brushing a darker wash into the
     groove is optional, no masking).
   - Spray each tile entirely in its accent colour while lying face-up on
     low-tack tape or a silicone mat; the tape protects the glue face. The
     open counters show the plate colour through them.
   - Keep the tile back (glue face) bare; wipe/sand any overspray before
     gluing.
4. **Cure.** Let paint dry completely (water-based acrylic typically 24 h;
   keep gentle heat — PETG softens near 65–70 °C).
5. **Glue the tiles.** Lightly sand tile backs and the five pocket floors to
   bare material; keep glue light near the small title counters so they do
   not fill. Use **2-part epoxy** (best for PETG, less likely to frost paint)
   or CA gel; drop each tile onto its key boss, press flush and clamp/weight
   until cured. Wipe squeezed glue from the 0.25 mm seam.
6. **Hub and finish.** Glue the hub flange to the plate back (bottom edges
   flush, centred) with the same adhesive. Optional: a light satin/clear
   coat over the assembled plaque unifies the finish and protects the paint.

Each tile is an independent drop-in; reprint one tile or the plate without
touching the other.

## Material settings — Bambu Lab X2D, 0.4 mm nozzle

The embedded 3MF profiles already carry these presets; the table is the
reference for STL-only prints and any slicer adjustments. Use the **same
0.2 mm-layer profile for the gauge and the hub of the same material** — both
print with the peg vertical, so the gauge test predicts the hub fit.

| Setting | PETG (primary) | ABS (alternative) |
|---|---|---|
| Filament preset | `Bambu PETG Matte @BBL X2D 0.4 nozzle`, white `#FFFFFF`, dry | `Bambu ABS @BBL X2D 0.4 nozzle`, white `#FFFFFF`, dry |
| Nozzle | 245 °C first layer, 245–250 °C after | 260 °C first layer, 270 °C after |
| Bed (textured PEI) | 70 °C | 90 °C |
| Part cooling | min 30 % / max 60 %; first 3 layers off (first-layer fan 40 %) | min 10 % / max 60 %; first 3 layers off (first-layer fan 0 %) |
| Enclosure / chamber | chamber 0 °C, open / vented | closed; chamber 65 °C target, air filtration on |
| Bed plate | clean textured PEI; let cool before removing | Textured PEI Plate; glue stick only if needed |
| Brim: plate / test_plate | 5 mm | 6 mm |
| Brim: peg_gauge | 5 mm | 8 mm |
| Brim: plug_hub | 6 mm | 10 mm |
| Brim: title / name tiles | 4 mm | 5 mm |
| Supports | OFF | OFF |

Dry PETG before printing (Bambu PETG Matte TDS: 65 °C for 8 h); wet PETG
strings, pops and bubbles. ABS should also be dry.

Shared overrides for every part and both materials:

- **Layer height 0.2 mm** everywhere. Every height is on the 0.2 mm grid:
  plate 16L (3.2), rim 2L (0.4), ink pockets 3L (0.6), hidden tile seat 3L
  (0.6), letter relief 4L (0.8), tile total 7L (1.4), engraved contour 2L
  (0.4), key boss 2L (0.4), key-hole roof 3L (0.6), 起 bridge 2L (0.4), gauge
  bar 15L (3.0), embossed labels 2L (0.4).
- **Wall generator: Arachne** (for the ~0.5–0.6 mm gauge label strokes and
  glyph edges); 3 walls global with 4 on the hub.
- **Do not auto-orient/auto-rotate**; import the STLs already oriented as
  exported.
- Slow down small perimeters / outer walls (20–40 mm/s) on the hub peg and
  gauge labels; keep overhangs slow.

### Per-part slicer settings (both main materials)

| Part | Walls | Infill | Notes |
|---|---|---|---|
| `peg_gauge.stl` | 4 | 30–50 % | Print first in PETG (or ABS if using ABS). Bar 145×22×3.0; pegs solid from 4 walls |
| `test_plate.stl` | 3 | 20 % | Flat; fit/lean test |
| `plug_hub.stl` | 4 | 100 % | Prints peg-up on flat 24 × 2.49 mm flange foot; ~1.2 g |
| `plate.stl` | 3 | 20–25 % | Flat; front face up with five 0.6 mm ink pockets, engraved contour grooves and key bosses |
| `title_tile` / `name_tile` (3MF) | 3 | 100 % | Title object = 3 keyed tiles (天/暴/星), name object = 2 (白/起); ink-only, hidden key-hole roof bridged internally; print flat, no supports |
| `title.stl`, `name.stl` (standalone) | 3 | 100 % | Same keyed tile geometry (3 title solids / 2 name solids) |

### PETG vs ABS behaviour

- **PETG (primary — Bambu PETG Matte White):** tough with good layer
  adhesion and low warp, no enclosure needed, and the smoother first choice
  for a display stand. It is less heat-resistant than ABS (profile
  vitrification 55 °C vs 100 °C), so keep the finished plaque out of direct
  sun / hot cars. It is hygroscopic: dry before printing.
- **ABS (alternative — Bambu ABS White):** only needed if the PETG version
  is not good (fit, finish, or heat). ABS is tougher and more heat-resistant
  (profile vitrification 100 °C) but shrinks more, warps more, and wants a
  closed chamber around 65 °C plus generous brims. If an ABS print lifts on
  the 145 mm gauge bar or plate corners, raise those brims to 10 mm and slow
  the first layer; do not add supports.
- Keep the gauge, hub, plate and tiles of one set in the same material.
  (Do not mix PETG tiles with an ABS plate, or vice versa.)

### Printability audit (from `checks.py`, 456/456 pass)

- Both `dist/PETG/` and `dist/ABS/` STLs: watertight, consistent normals,
  positive volumes, min z = 0, footprints inside the bed.
- Bed contact (each material): plate 2386 mm², test plate 672 mm², gauge
  3182 mm², hub foot 24.0 × 2.48 mm (60 mm²), title keyed tiles 356 mm²,
  name keyed tiles 212 mm².
- Overhang / supports audit: **supports disabled by default**
  (`enable_support = 0` in both profiles; no per-object support overrides).
  - `plate.stl`, `test_plate.stl`: **zero** downward-facing overhang faces
    (flat face-up prints; pockets, grooves and bosses are upward/vertical).
  - `title.stl` / `name.stl`: the only downward faces are the hidden
    key-hole roof bridges at z=0.6 mm (`Ø1.2 × 3`/`×2`, 3.39 / 2.26 mm²),
    all 90° horizontal bridges over 1.2 mm spans; no 55–85° overhang and no
    support needed.
  - `plug_hub.stl`: only self-supporting slopes (15° leaned flange, 45°
    collar cone); the only >55° faces are the 0.25 mm snap-barb shoulder
    (4.82 mm²) plus 0.38 mm² of tiny ledge slivers, all 90° — 5.20 mm²
    total, no 55–85° faces. Brim 6 mm (PETG) / 10 mm (ABS); no supports.
  - `peg_gauge.stl`: 45.7° collar cones; the only >55° faces are the 0.25 mm
    barb shoulders on the 10 split pegs (44.31 mm²) plus 0.98 mm² of tiny
    solid-pin/collar slivers, all 90° — 45.29 mm² total, no 55–85° faces.
    Brim 5 mm (PETG) / 8 mm (ABS); no supports.
  - If Bambu Studio shows support columns, the project is using a support-on
    preset or the studio support toggle, not the embedded project profile.
- Text: both rows at 15 mm. `天暴星` keeps all **7 counters** (0.65–1.24 mm;
  W6 bold strokes, opening-loss at 0.8 mm 0.083 mm²) and `白起` keeps its two
  large counters (3.28 / 3.45 mm); counters narrower than `MIN_COUNTER_D =
  0.6 mm` are filled. Counters are through-holes in the tiles, showing the
  plate colour. Stroke legibility at the embedded profile's **0.42 mm
  outer-wall line width**: raster opening loses at most 0.024 mm² (title) and
  0.038 mm² (name) as its largest component.
- Keyed ink tiles: 3 title + 2 name solids, exact ink silhouettes (no halo,
  symmetric difference < 0.001 mm²); title footprint 52.42 × 15.0 × 1.4 mm,
  name 33.31 × 15.02 × 1.4 mm; `起` has one hidden 0.4 mm bottom bridge.
  Five pockets match each tile + 0.25 mm per side (max deviation 0.0005 mm),
  separate with min wall 2.42 mm, and stay ≥1.84 mm inside the rim panel;
  `白` keeps 2 flush plate counter islands, title counters open to the pocket
  floor. Hidden keys: each Ø1.2 × 0.6 mm blind hole sits in solid ink with
  ≥0.85 mm wall at an off-centre point (≥5.1 mm from bbox centre); each
  pocket has a matching Ø0.8 × 0.4 mm boss, verified by solid/air probes.
- Engraved contour: 3 title + 2 name closed bands at 0.9 mm offset, 0.4 mm
  wide × 0.4 mm deep; min wall to pocket 0.45 mm, min gap between bands
  0.72 mm, ≥0.99 mm inside the rim panel; depth probes pass. Seated tiles
  have zero interference with plate and hub; letters stand 0.40 mm proud
  of the rim.
- 3MF (`nameplate_print.3mf`): Bambu Studio project with 5 plates
  (`Plate base`, `Title tile`, `Name tile`, `Plug hub`, `All parts (one
  plate)`) in Bambu's PartPlate grid (3 columns × 2 rows, stride 307.2 mm,
  origins (0,0)/(307.2,0)/(614.4,0)/(0,−307.2)/(307.2,−307.2)); 8 objects /
  14 parts (3 title + 2 name keyed tile parts per layout, plus plate and
  hub); each part watertight and positioned in its plate region;
  extents/volumes match CAD; multipart row objects preserve the CAD relative
  layout of their keyed tile pieces (max deviation 0.000 mm); every part
  assigned to extruder 1 (single material); plate metadata has no
  multi-filament map; plate 5 duplicates all four objects in a 2×2 layout:
  minimum footprint gap 18 mm, all footprints + brims inside the bed, old
  prime-tower corner clear.
- 3MF filaments: single-filament X2D profiles — one preset per material
  (`Bambu PETG Matte` / `Bambu ABS`, white), filament_type `[PETG]` / `[ABS]`,
  one map/nozzle/volume entry, 6 variant rows, 5 plate wipe-tower entries,
  prime tower disabled, no PLA/other-material filament values anywhere. No
  auxiliary-nozzle assignment on any part.
- **Slicer verification:** Bambu Studio v02.09.02.65 CLI sliced all five
  plates (`plate`, `title_tile`, `name_tile`, `plug_hub`, all-parts) with
  `error_string: Success.` and `warning_message: ""`; `--info` reports
  `manifold = yes` and the expected part counts (plate 1, title 3, name 2).
  The 3MF meshes are welded/indexed closed manifolds (no open edges).

## Print order — PETG primary, ABS only if needed

1. **Load filament**
   - Main nozzle only: Bambu PETG Matte White (or Bambu ABS White for the
     ABS folder). Leave the auxiliary nozzle empty/unused. Dry PETG; dry ABS.
2. **Check peg fit (V1 default Ø6.8)**
   - The initial prototype's Ø6.4 PETG peg was loose, so V1 defaults to **Ø6.80** shaft
     (barb Ø7.30). Print `dist/PETG/peg_gauge.stl` in PETG if you want to
     compare; labels are **Ø × 10 without the dot**: `54` = Ø5.4 … `72` =
     Ø7.2, `68S`/`70S` = solid pins. Pick the smallest split shaft with firm
     friction and a light barb snap; set `PETG_PEG_D` (or `ABS_PEG_D`) in
     `params.py` and run
     `uv run python -m projects.motor_nuclear.baiqi.nameplate.build`.
   - If Ø6.8 is right, skip the gauge and print the supplied parts.
3. **Print the 3MF (recommended)**
   - Open `dist/PETG/nameplate_print.3mf` (or `dist/ABS/`). Choose **one**
     layout: either print plates 1–4 (plate 1 base, 2 title keyed tiles,
     3 name keyed tiles, 4 plug hub) or print plate 5 (`All parts (one
     plate)`) which already has all four objects arranged on one plate. Do
     **not** print both layouts in one job — that would make every piece
     twice.
   - Plate 5 is a compact 2×2 group: plate + title tile group on top, name
     tile group + hub below, 18 mm clear between footprints (room for
     per-object brims).
   - Or print STLs: `plate.stl`, `title.stl`, `name.stl`, `plug_hub.stl`
     with the same settings — the 3MF is preferable because it embeds the
     material profile, per-object brims and the plate layout.
4. **Paint plate and tiles** (see workflow above)
   - Let the parts cool; remove brims. Each tile lifts by its letter body;
     the key hole is on its hidden back.
   - Airbrush the plate one base colour (including the engraved contour and
     pocket floors) and each of the five tiles entirely in its accent colour;
     keep tile backs and pocket floors bare for glue. No masks. Dry
     completely.
5. **Glue the tiles and hub**
   - Sand each tile back and pocket floor to bare material for a mechanical
     bond. Drop each tile onto its pocket-floor key boss in the only matching
     orientation (0.25 mm clearance per side; seat flush on the floor); glue
     with 2-part epoxy or CA gel and clamp/weight. Glue the hub flange to the
     plate back (bottom edges flush, centred) with the same glue. Re-check
     peg fit and lean in the real base. Optionally clear-coat after cure.
6. **ABS alternative — only if PETG is not good**
   - Same workflow from `dist/ABS/`: print gauge if needed, set `ABS_PEG_D`,
     rebuild; load Bambu ABS White in the main nozzle only; print
     `dist/ABS/nameplate_print.3mf`; paint and glue tiles. No PLA carrier and
     no auxiliary nozzle.

## Assembly / glue notes

- Hub glue face is 24 × 11.36 mm (flange trimmed flat at the top). Align its
  bottom edge flush with the plaque bottom edge and centre in X.
- Peg axis sits 2.6 mm behind the plaque mid-plane (`PEG_Y_SHIFT`): collar
  front rim is recessed 0.6 mm behind the plaque front face, collar clears the
  lowest plate corner by 0.08 mm, and the seated plate front-bottom corner is
  **3.51 mm** above the base surface (`params.seat_height()`).
- Glue: **PETG-to-PETG** — 2-part epoxy or CA gel; **ABS-to-ABS** — ABS
  cement (ABS filings + acetone) or CA gel/epoxy. Lightly sand mating faces
  and clean paint off glue contact areas. Clamp or weight until cured.
- Tiles glue into the 0.6 mm deep ink pockets (0.25 mm clearance per side);
  the 0.6 mm hidden seat sits flush with the 0.4 mm-rimmed face and the 0.8 mm
  letters stand 0.4 mm proud of the rim. The off-centre key boss/hole pair
  makes each fit one-way: correct orientation seats flush, flipped or rotated
  tiles sit 0.4 mm high on the boss. Report the tile as a single glued piece;
  `letter_placement_guide.svg` shows the 1:1 pocket/contour/tile/key-hole
  positions as a backup.
- Re-print the affected material's gauge + hub if `PLAQUE_LEAN_DEG`,
  `PEG_Y_SHIFT`, `PETG_PEG_D`, `ABS_PEG_D`, `PEG_BARB_DELTA`, collar or
  pocket/contour/key dimensions change.
