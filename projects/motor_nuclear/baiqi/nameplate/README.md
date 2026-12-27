# Baiqi nameplate test plug V1 (build123d) — PETG primary + ABS alternative

Parametric parts for the Motor Nuclear Baiqi nameplate: two-row Chinese text
(`天暴星` / `白起`) on an enlarged tilted plaque that plugs into the white
Baiqi base with a stock-style split peg.

V1 design notes:

- **Tighter plug**: default peg shaft Ø **6.80 mm** (the initial Ø6.40
  prototype PETG print was loose). Peg gauge covers Ø5.4–7.2 mm (0.2 mm steps).
- **Thicker letters, 1.2 mm** (was 0.8), so they are less fragile.
- **Sacrificial PLA carriers** under both letter rows: a 0.4 mm full PLA
  rectangle film with a **3 mm free margin** around the letters. The main
  material prints on top of the PLA; it does not bond strongly, so the sheet
  gives you a handle for peeling, airbrushing and drying, then peels off
  before glue-up.
- **Registration pockets** in the plate front face: rough letter silhouettes
  0.4 mm deep with 0.3 mm clearance. Glue-up is drop-in; letters still stand
  0.4 mm proud of the rim.
- **Pocket cleanup:** interior uncut islands narrower than 1.0 mm are
  filled into the pocket cut. The title pockets no longer leave sub-nozzle
  slivers; the two large `白` counters stay as printable plate islands.
- **All-parts plate:** the 3MF has a fifth plate,
  `All parts (one plate)`, carrying duplicates of all four objects in a
  compact 2×2 layout (18 mm footprint gaps, room for brims, prime-tower area clear). Plates
  1–4 remain as separate plates — print **either** the four separate plates
  **or** plate 5, not both in one job.
- **Scale unchanged at 60 × 40 mm.** The carriers, thicker letters and pockets
  address the initial prototype failures without enlarging the plaque further.

## Versioning and colours

- This design is **V1** and stays V1 across updates. Published changes are
  recorded in [`CHANGELOG.md`](../../../../CHANGELOG.md) by date.
- **Printed design: white on white.** The plate and letters both use the same
  white main filament (slot 1) in the PETG and ABS profiles. The sacrificial
  PLA carrier is slot 2; its blue preview colour is only an aid.
- **Preview renders: gold nameplate + metallic red letters.** The preview
  PNGs and embedded 3MF plate thumbnails use a gold body and metallic-red
  lettering for display only; they do not change the embedded white filament
  preset. Renders are styling, not a print-colour instruction.

Module path: `projects/motor_nuclear/baiqi/nameplate/`. Plan and open
questions: [`../PLAN.md`](../PLAN.md) (Baiqi project level, covers the
nameplate and the planned wing-support stand).
All dimensions are in `params.py` (mm). Every printed part is support-free on
a 0.4 mm nozzle at 0.2 mm layer height (Bambu Lab X2D), prints in **PETG**
(primary — Bambu PETG Matte White) or **ABS** (alternative only if PETG is
not good — Bambu ABS White), with **Bambu PLA Basic** as the sacrificial
carrier material on the auxiliary nozzle. There is no PLA structural version.
Both main materials print on the X2D default 0.4 mm nozzle and Textured PEI
Plate.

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
complete two-filament X2D project profiles embedded in each
`nameplate_print.3mf`, built from official Bambu Studio v02.09.02.65
profiles:

- slot 1 (main nozzle): `Bambu PETG Matte @BBL X2D 0.4 nozzle` or
  `Bambu ABS @BBL X2D 0.4 nozzle`
- slot 2 (auxiliary nozzle, `#4A90D9` preview colour): `Bambu PLA Basic
  @BBL X2D 0.4 nozzle`

## Output layout — choose by material

Print only from **one** folder per material; each contains a complete set:

```
dist/PETG/  primary print set (Bambu PETG Matte White)
dist/ABS/   alternative set (Bambu ABS White, only if PETG is unsatisfactory)
  peg_gauge.stl   test_plate.stl   plug_hub.stl
  plate.stl       title.stl        name.stl
  title_carrier.stl  name_carrier.stl
  plate_seated.step  plug_hub.step  nameplate_assembled.step
  nameplate_print.3mf            letter_placement_guide.svg
  preview_nameplate.png  preview_parts.png  preview_dimensions.png  preview_plates.png
```

`nameplate_print.3mf` is a **Bambu Studio project**: open it directly with
**File → Open** or drag it into Bambu Studio. It carries **5 plates**,
**8 objects / 18 parts** (the four separate plates plus copies on plate 5),
on the X2D 256 mm bed:

| Plate | Object | Parts | Material slot |
|---|---|---|---|
| 1 `Plate base` | `plate` | `plate` | 1 main |
| 2 `Title letters` | `title_letters` | `title_1`–`title_3` (`天 暴 星`) + `title_carrier` | letters slot 1; carrier slot 2 (PLA) |
| 3 `Name letters` | `name_letters` | `name_1`–`name_2` (`白`, single bridged `起`) + `name_carrier` | letters slot 1; carrier slot 2 (PLA) |
| 4 `Plug hub` | `plug_hub` | `plug_hub` | 1 main |
| 5 `All parts (one plate)` | copies of `plate`, `title_letters`, `name_letters`, `plug_hub` | same 9 parts, new ids | 1 main + 2 PLA |

Each row's letters and PLA carrier are parts of **one object**; this avoids
Bambu Studio's "gcode path conflicts between touching objects" check and
lets each part carry its own extruder assignment (main nozzle = letters,
auxiliary nozzle = carrier). Plates 1–4 each hold one object centred on the
plate; plate 5 holds one copy of each object in a 2×2 group with 18 mm
clear between footprints. Plate 2/3 are centred with the PLA film (3 mm
margin) around the ink. Because plate 5 duplicates plates 1–4, print either
plates 1–4 or plate 5 — not all five together.

Embedded profile: **Bambu Lab X2D**, default 0.4 mm nozzle, **Textured PEI
Plate**, `0.20mm Standard @BBL X2D` (0.2 mm layers), supports off, Arachne
walls, global 3 walls / 20 % infill, and per-object overrides:

- `plate`: 3 walls, 20 % infill, 5 mm brim (PETG) / 6 mm (ABS)
- `title_letters`, `name_letters`: 3 walls, 100 % infill, 4 mm brim (PETG) /
  5 mm (ABS)
- `plug_hub`: 4 walls, 100 % infill, 6 mm brim (PETG) / 10 mm (ABS)

The PLA carrier is printed as part of the letter object; it gets the same
3-wall / 100 % / letter brim settings. On the X2D the 3MF maps filament 1 →
main extruder, filament 2 → auxiliary extruder. **Before slicing, load the
main material in the main nozzle and PLA in the auxiliary nozzle**; then all
five plates are ready — no preset, plate, nozzle, or mapping changes needed.
The blue PLA preview colour is just an aid; any PLA colour works.

`letter_placement_guide.svg` is a 1:1 (60 × 40 mm) template showing the
registration pockets and letter footprints as a backup reference. Print at
100 % if you want a paper check.

`plate.stl`, `test_plate.stl`, `title.stl`, `name.stl`, `title_carrier.stl`
and `name_carrier.stl` are byte-identical between material folders.
`plug_hub.stl` and `peg_gauge.stl` follow the material's peg profile; the
3MFs always differ by profile/brims.

### Parts

| File | What | Print orientation |
|---|---|---|
| `peg_gauge.stl` | Fit gauge: 10 split pegs Ø5.4–7.2 (0.2 step) + solid pins 6.8 / 7.0, embossed labels | As exported (bar on bed, pegs up) |
| `test_plate.stl` | Blank 34×20 mm plaque to test fit + 15° lean before the big print | As exported (face up) |
| `plug_hub.stl` | Glue-on plug: 2.4 mm flange + gusset fin + chamfered collar + split peg; V1 peg Ø6.8 | As exported (peg up); add brim |
| `plate.stl` | 60×40×3.6 mm plaque (3.2 slab + 0.4 rim), 0.4 mm deep registration pockets on the front face | As exported (front face up, no supports) |
| `title.stl` | `天暴星` letters (52.4 × 15.0 × 1.2 mm; 3 pieces, all 7 counters preserved); standalone, or use the 3MF plate with PLA carrier | Flat on bed |
| `name.stl` | `白起` letters (33.3 × 15.0 × 1.2 mm; 2 pieces — `白` and one-piece `起` joined by a hidden 0.4 mm bottom bridge); standalone, or 3MF plate with PLA carrier | Flat on bed |
| `title_carrier.stl` | 58.4 × 21.0 × 0.4 mm full rectangular PLA film for the title row; 3 mm margin around ink; closes the 3MF plate 2 | Flat on bed |
| `name_carrier.stl` | 39.3 × 21.0 × 0.4 mm full rectangular PLA film for the name row; 3 mm margin around ink; closes the 3MF plate 3 | Flat on bed |
| `nameplate_print.3mf` | Bambu Studio project: 5 plates (four separate + one all-parts), 8 objects / 18 parts, 2 filaments mapped to X2D main + auxiliary nozzles | As arranged (open as project) |

## Pocket fit — deliberate slack

The registration pockets are **rough offset outlines, not a tight fit**:
`POCKET_CLEARANCE = 0.30 mm` outward on every side, i.e. **0.60 mm across**
(measured minimum: 0.298 mm title, 0.299 mm name). They are 0.4 mm deep, so
letters seat 0.4 mm in the plate and stand 0.4 mm proud of the rim.

Consequences of the 0.30 mm offset + union:

- Title = 3 separate pockets; name = 2 pockets (`白`, and one **merged
  `起` pocket** around both `起` islands). `白` keeps its two counters.
- Interior uncut islands narrower than 1.0 mm are filled into the pocket cut
  (`POCKET_MIN_ISLAND_WIDTH`). The title pockets are now solid rough
  silhouettes (no islands); the name pockets keep only the two large `白`
  counters (2.68 / 2.85 × 7.68 mm).
- Pocket footprint vs letter ink area: title 506.1 vs 359.8 mm²; name 289.8
  vs 213.7 mm². Pockets stay at least 1.79 mm inside the rim panel.
- **`起` stays one piece:** its `走` and `己` islands (0.516 mm apart) are
  joined by a 0.9 mm wide × 0.4 mm thick bridge on the bottom two layers of
  the letter. The top face keeps the normal gap; the bridge sits flush in
  the 0.4 mm pocket and is contained in the pocket cut. Without it, peeling
  the PLA carrier leaves two separate `起` pieces.
- Slack is intentional for hand drop-in after painting and for PETG/ABS
  first-layer tolerance. It is not a press fit; the glued letter is located
  by the pocket, and glue can fill the 0.3 mm gap. If you want to tighten
  visually, `POCKET_CLEARANCE = 0.20` is not a drop-in one-line change: the
  two `起` islands are only 0.516 mm apart, so 0.20 mm buffers would leave a
  ~0.12 mm-wide separating wall (below the 0.4 mm nozzle width). Rebuild and
  inspect/merge that pocket if changing the clearance.

## Material settings — Bambu Lab X2D, 0.4 mm nozzle

The embedded 3MF profiles already carry these presets; the table is the
reference for STL-only prints and any slicer adjustments. Use the **same
0.2 mm-layer profile for the gauge and the hub of the same material** — both
print with the peg vertical, so the gauge test predicts the hub fit.

| Setting | PETG (primary) | ABS (alternative) | PLA carrier (slot 2) |
|---|---|---|---|
| Filament preset | `Bambu PETG Matte @BBL X2D 0.4 nozzle`, white `#FFFFFF`, dry | `Bambu ABS @BBL X2D 0.4 nozzle`, white `#FFFFFF`, dry | `Bambu PLA Basic @BBL X2D 0.4 nozzle`, any colour (preview `#4A90D9`) |
| Nozzle | 245 °C first layer, 245–250 °C after | 260 °C first layer, 270 °C after | 220 °C both |
| Bed (textured PEI) | 70 °C | 90 °C | 70 °C in PETG folder / 90 °C in ABS folder (matches main bed) |
| Part cooling | min 30 % / max 60 %; first 3 layers off (first-layer fan 40 %) | min 10 % / max 60 %; first 3 layers off (first-layer fan 0 %) | min/max 100 % |
| Enclosure / chamber | chamber 0 °C, open / vented | closed; chamber 65 °C target, air filtration on | chamber 0 °C |
| Bed plate | clean textured PEI; let cool before removing | Textured PEI Plate; glue stick only if needed | clean textured PEI |
| Brim: plate / test_plate | 5 mm | 6 mm | — |
| Brim: peg_gauge | 5 mm | 8 mm | — |
| Brim: plug_hub | 6 mm | 10 mm | — |
| Brim: title / name rows | 4 mm | 5 mm | same object brim |
| Supports | OFF | OFF | OFF |

Dry PETG before printing (Bambu PETG Matte TDS: 65 °C for 8 h); wet PETG
strings, pops and bubbles. ABS should also be dry.

Shared overrides for every part and both materials:

- **Layer height 0.2 mm** everywhere. Every height is on the 0.2 mm grid:
  plate 16L (3.2), rim 2L (0.4), pockets 2L (0.4), letters 6L (1.2),
  carrier 2L (0.4), gauge bar 15L (3.0), embossed labels 2L (0.4).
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
| `plate.stl` | 3 | 20–25 % | Flat; front face up with registration pockets |
| `title_letters` / `name_letters` (3MF) | 3 | 100 % | Letters on 0.4 mm PLA carrier; use the 3MF so the carrier is included |
| `title.stl`, `name.stl` (standalone) | 3 | 100 % | Five glue-on pieces (title 3 + name 2), fragile without the carrier |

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
- Keep the gauge, hub, plate and letters of one set in the same material.
  (Do not mix PETG letters with an ABS plate, or vice versa.)
- **ABS + PLA carrier temperature caveat:** ABS runs a 65 °C chamber and
  90 °C bed, above PLA's glass transition, so the 0.4 mm PLA carrier will be
  soft during an ABS print. Bambu documents PLA Basic under PETG as a
  support pairing; it does not list PLA as an ABS support. PETG is the
  validated path here. If you print ABS, let it cool fully before peeling,
  test plates 2/3 first, or substitute Bambu **Support for ABS** for the
  carrier in the ABS profile.

### Printability audit (from `checks.py`, 467/467 pass)

- Both `dist/PETG/` and `dist/ABS/` STLs: watertight, consistent normals,
  positive volumes, min z = 0, footprints inside the bed.
- Bed contact (each material): plate 2386 mm², test plate 672 mm², gauge
  3182 mm², hub foot 24.0 × 2.49 mm (60 mm²), title 360 mm², name 214 mm²,
  title carrier 1223 mm², name carrier 823 mm².
- Overhang audit (no supports): no downward-facing triangle >55° with area
  >0.3 mm² on any part. Gauge max 45.7°; hub only the sub-line 0.25 mm barb
  step and sub-0.4 mm² collar slivers.
- Text: both rows at 15 mm. `天暴星` keeps all **7 counters** (0.65–1.24 mm;
  W6 bold strokes, opening-loss at 0.8 mm 0.08 mm²) and `白起` keeps its two
  large counters (3.28 / 3.45 mm); counters narrower than `MIN_COUNTER_D =
  0.6 mm` are filled. The title was enlarged from 13 → 15 mm after the first
  V1 slice revealed that a 1.1 mm counter threshold had filled all title
  counters and broken `暴` / `星` detail.
- Hidden `起` bridge: name letters are 2 solids (`白` + one-piece `起`); the
  `走`/`己` islands are joined by a 0.9 mm wide × 0.4 mm thick bottom bridge
  wholly contained in the pocket (zero plate interference); top-face gap
  remains 0.516 mm.
- Plate pockets: each letter silhouette sits inside its pocket at the
  nominal 0.30 mm radial clearance (measured minimum 0.298 / 0.299 mm);
  pockets stay >1.79 mm inside the rim panel and are disjoint between rows;
  blind depth 0.4 mm verified by solid/air probes; no interior pocket island
  narrower than 1.0 mm remains (title 0, name 2 `白` counters). Seated letters
  have zero interference with plate and hub, and stand 0.40 mm proud of the
  rim. Carriers enclose letters with 3.00 mm margins; letters rest on carrier
  top at z = 0.40 with zero overlap.
- 3MF (`nameplate_print.3mf`): Bambu Studio project with 5 plates
  (`Plate base`, `Title letters`, `Name letters`, `Plug hub`, `All parts (one
  plate)`) in Bambu's PartPlate grid (3 columns × 2 rows, stride 307.2 mm,
  origins (0,0)/(307.2,0)/(614.4,0)/(0,−307.2)/(307.2,−307.2)); 8 objects /
  18 parts; each part watertight and positioned in its plate region;
  extents/volumes match CAD; parts belonging to a row share one object
  transform; carriers assigned to extruder 2 and letters to extruder 1;
  plate metadata manual filament maps; lib3mf read (8 items, 18 meshes); pick
  masks identify 8 objects; 2-filament project profile with main + PLA presets
  and five per-plate wipe-tower positions. Plate 5 duplicates all four objects
  in a 2×2 layout: minimum footprint gap 18 mm, all footprints + brims inside
  the bed, prime-tower reserve clear.
- Bed-temp detail: Bambu picks the plate bed temperature from the highest first-layer filament; the PLA carrier is the only first-layer material on plates 2/3, so both slots carry the main bed temperature (70 °C PETG / 90 °C ABS). Without this, plates 2/3 would start at PLA's 55 °C bed and never heat to PETG/ABS bed temp.
- **Real Bambu Studio v02.09.02.65 CLI `--slice 0`** on both
  `dist/PETG/nameplate_print.3mf` and `dist/ABS/nameplate_print.3mf`: exit 0
  (`Success`), all 5 plates sliced, no conflicts; plates 2/3/5 list both
  filaments (main + PLA carrier), plate 1/4 main only; bed temp starts at
  70 °C (PETG) / 90 °C (ABS) on the mixed plates; filament masses match the
  model volumes.

## Print order — PETG primary, ABS only if needed

1. **Load filaments**
   - Main nozzle: Bambu PETG Matte White (or Bambu ABS White for the ABS
     folder).
   - Auxiliary nozzle: PLA (Bambu PLA Basic preset is embedded). Dry PETG;
     dry PLA if it has been out.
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
     layout: either print plates 1–4 (plate 1 base, 2 title letters, 3 name
     letters, 4 plug hub) or print plate 5 (`All parts (one plate)`), which
     already has all four objects arranged on one plate. Do **not** print
     both layouts in one job — that would make every part twice.
   - Plate 5 is a compact 2×2 group: plate + title on top, name + hub below,
     18 mm clear between footprints (room for per-object brims), well clear of the top-right prime tower.
   - Or print STLs: `plate.stl`, `title_carrier.stl`, `name_carrier.stl`,
     `title.stl`, `name.stl`, `plug_hub.stl` with the same settings — the
     3MF is preferable because it embeds both filaments and keeps the carrier
     and letters aligned.
4. **Paint the letters on their PLA backing**
   - Let the letter plates cool; lift each row by its PLA carrier frame.
     The 1.2 mm letters remain attached to the 0.4 mm PLA film.
   - Paint plate and letter sheets separately; dry completely. The PLA
     carrier is the handle during airbrushing.
5. **Peel the carriers, glue into the pockets**
   - Flex a carrier corner and peel the PLA film off the backs of the
     letters (PETG/ABS does not bond strongly to PLA). Clean any stuck
     fragments off the letter bottoms.
   - If paint bridged the letter/carrier seam, score around the letter bases
     with a hobby knife before peeling.
   - **Mask or wipe the pocket floors and letter backs to bare material
     before gluing** — paint is a weak bond line. Set each letter into its
     matching pocket on the plate front face; the 0.3 mm clearance makes
     placement forgiving and each letter stands 0.4 mm proud of the rim.
     Glue with **PETG-to-PETG**: CA gel or 2-part epoxy (acetone/ABS cement
     does not weld PETG), or **ABS-to-ABS**: ABS cement or CA gel/epoxy. CA
     can frost white finishes; use epoxy if cosmetics matter.
   - Glue the hub flange to the plate back (bottom edges flush, centred) with
     the same glue. Re-check peg fit and lean in the real base.
6. **ABS alternative — only if PETG is not good**
   - Same workflow from `dist/ABS/`: print gauge if needed, set `ABS_PEG_D`,
     rebuild; load Bambu ABS White in main, PLA in auxiliary; print
     `dist/ABS/nameplate_print.3mf`; peel carriers, paint, glue. Note the
     ABS + PLA carrier temperature caveat above.

## Assembly / glue notes

- Hub glue face is 24 × 11.36 mm (flange trimmed flat at the top). Align its
  bottom edge flush with the plaque bottom edge and centre in X.
- Peg axis sits 2.6 mm behind the plaque mid-plane (`PEG_Y_SHIFT`): collar
  front rim is recessed 0.6 mm behind the plaque front face, collar clears the
  lowest plate corner by 0.08 mm, and the seated plate front-bottom corner is
  **3.51 mm** above the base surface (`params.seat_height()`).
- Glue: **PETG-to-PETG** — CA gel or 2-part epoxy; **ABS-to-ABS** — ABS cement
  (ABS filings + acetone) or CA gel/epoxy. Lightly sand mating faces and clean
  paint off glue contact areas. Clamp or weight until cured.
- Letters glue into the 0.4 mm deep front pockets (0.30 mm radial clearance);
  the 1.2 mm letters stand 0.4 mm proud of the 0.4 mm rim. The carriers are
  solid 0.4 mm sacrificial PLA films, not slicer-generated supports (supports
  stay OFF). `letter_placement_guide.svg` shows the 1:1 pocket/letter positions
  as a backup.
- Re-print the affected material's gauge + hub if `PLAQUE_LEAN_DEG`,
  `PEG_Y_SHIFT`, `PETG_PEG_D`, `ABS_PEG_D`, `PEG_BARB_DELTA`, collar or pocket
  dimensions change.
