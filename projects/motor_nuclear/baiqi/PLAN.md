# Motor Nuclear Baiqi — Nameplate Test Plug & Ratcheted Wing Support Plan

Status: **V1 nameplate — plate with engraved contour + ink pockets and keyed
one-way ink-only letter tiles + 5-plate 3MF with an all-parts plate**
(`projects/motor_nuclear/baiqi/nameplate/`, 427/427 checks;
single-filament PETG & ABS projects; supports off).
Wing-top attach still locked to clip/fork around the stock barrel (v7).
Repository layout (2026-12-27): generic helpers moved to `src/printkit/`;
Baiqi code/docs live under `projects/motor_nuclear/baiqi/{nameplate,stand}/`.
Printer: Bambu Lab X2D, default 0.4 mm nozzle, Textured PEI Plate; **PETG**
(primary — Bambu PETG Matte White) and **ABS** (alternative only if PETG is
not good — Bambu ABS White), **single material only** (no PLA carrier, no
auxiliary nozzle). **No calipers available** — peg fit selected via printed
gauge in each material. Printed design is **white**, painted with an airbrush
after printing; preview renders use gold plate + metallic red letters. Design
stays **V1** across updates; published changes are recorded in
[`CHANGELOG.md`](../../../CHANGELOG.md).

Date: 2026-12-27

## V1 revision — keyed ink-only tiles + contour engraved on the plate

Airbrushing a single-colour letter tile with a fused contour halo forced
masking of counters and halos. The contour now lives on the plate and the
tiles are ink-only silhouettes with hidden one-way keys.

- **Ink-only keyed tiles:** each tile is the glyph ink extruded to 1.4 mm:
  0.6 mm hidden seat/glue base (`TILE_BACKING_T`) inside the plate pocket +
  0.8 mm visible relief (`LETTER_RELIEF`). Five tiles: title `天暴星` = 3
  (`天`, `暴`, `星`), name `白起` = 2 (`白` + one `起`). `走`+`己` in `起` are
  joined by a hidden bottom bridge (`BRIDGE_W = 0.8`, `BRIDGE_T = 0.4`,
  `BRIDGE_OVERLAP = 0.3`) ending 0.2 mm below the plate face when seated.
  Footprints: title 52.42 × 15.0 × 1.4 mm, name 33.31 × 15.02 × 1.4 mm.
- **Counters through the tiles:** title keeps 7, name keeps 2. Plate pockets
  fill small counter holes (`POCKET_MIN_ISLAND_D = 1.0`; title counters would
  leave 0.15–0.74 mm islands); `白` keeps its 2 large islands flush with the
  plate face. Counters show plate colour; no masking.
- **Plate pockets & contour:** five 0.6 mm deep ink pockets (`TILE_CLEARANCE
  = 0.25` per side; max deviation 0.0005 mm; min wall 2.42 mm). Five engraved
  contour loops in the plate at 0.9 mm offset, 0.4 mm wide × 0.4 mm deep (min
  pocket wall 0.45 mm; min loop gap 0.72 mm; ≥0.99 mm inside the rim panel).
  Seated letters remain 0.4 mm proud of the 0.4 mm rim.
- **One-way hidden key:** each pocket floor has a Ø0.8 × 0.4 mm boss
  (`KEY_BOSS_D/H`); each tile back has a Ø1.2 × 0.6 mm blind hole
  (`KEY_HOLE_D/DEPTH`) at an off-centre solid-ink point (≥0.85 mm wall,
  ≥5.1 mm from bbox centre; 0.2 mm radial clearance). Correct orientation
  drops flush; flipped/rotated tiles sit 0.4 mm high on the boss. Hole roofs
  are 1.2 mm internal bridges (3 layers above bed, no supports).
- **3MF/outputs:** still 5 plates, 8 objects / 14 parts (3 title + 2 name
  keyed tile parts + plate + hub per layout, duplicated on plate 5);
  `title.stl`/`name.stl` are multi-solid compounds of ink tiles. Single-
  filament X2D profiles unchanged; supports off.
- **Checks/tests:** `checks.py` **427/427** (ink silhouette equality, hidden
  bridge, 5 pocket clearances/islands, 5 engraved contour bands and margins,
  hidden key placement/off-centre checks, plate/tile solid+air probes for
  pockets/grooves/bosses/through-counters/key roofs, support-off aggregate
  overhang audit with key-hole bridges allowed, 0.42 mm line-width
  legibility, multipart 3MF mesh/volume/relative-layout checks, single
  filament). `pytest` 37 passed. Not re-sliced in Bambu Studio here (CLI not
  installed); profile layout matches a known-good local X2D project.

## Previous V1 revision (superseded) — contour backing tiles + matching contour slots

The rectangular row tiles were replaced with **contour tiles** so the backing
halo follows each glyph outline instead of forming a rectangular panel, and
the plate slots were enlarged to the matching contour + clearance.

- **Contour tiles:** each connected glyph contour is buffered outward by
  `TILE_BORDER = 0.8 mm` (round joins, `TILE_QUAD_SEGS = 16`) and interior
  rings filled, then a 0.6 mm backing (`TILE_BACKING_T`) + 0.8 mm letter
  relief (`LETTER_RELIEF`) = **1.4 mm total** is fused same-material. Number
  of physical pieces: **title 天暴星 = 3** contour tiles; **name 白起 = 2**
  (`白` + one merged `起`; `走`+`己` are 0.516 mm apart and merge at 0.8 mm).
  Footprint extents unchanged: 54.0 × 16.6 mm title, 34.9 × 16.6 mm name.
  Counter backing stays solid under the ink (blind 0.8 mm recesses, no
  through-hole islands).
- **Plate contour slots:** five **0.6 mm deep** contour slots cut into the
  plate front face = each tile buffered by `TILE_CLEARANCE = 0.25 mm`
  per side (0.50 mm across); backing top is **flush with the plate face** and
  letters stand 0.4 mm proud of the 0.4 mm rim. Minimum slot-to-slot plate
  wall **0.824 mm**; slots stay ≥1.04 mm inside the rim panel.
- **3MF/outputs:** still 5 plates, **8 objects / 14 parts** (plate + 3 title
  tile parts + 2 name tile parts + hub, duplicated on plate 5); each contour
  tile is a separate multipart component grouped in `title_tile` /
  `name_tile`. `title.stl`/`name.stl` are multi-solid compounds (3 / 2
  solids). 5 plates, single-filament X2D profiles.
- **Checks/tests:** `checks.py` **414/414** (contour halo symmetric diff,
  3/2 piece counts, 5 slot clearances/depth/separations/rim margins, halo and
  blind-counter solid probes, multipart 3MF mesh/volume + relative-layout
  checks, support-off and aggregate overhang audit, 0.42 mm line-width
  legibility, single filament). pytest 37 passed (multi-part 3MF part names,
  STL extents and blind-counter probes). Revision not re-sliced in Bambu
  Studio (CLI not installed here); profile layout matches a known-good local
  X2D project.

## Previous V1 revision (superseded) — permanent rectangular backing tiles

The separate letters + breakaway frame/gate approach was dropped before the
next print: gates/nubs still needed clipping and cleanup around the painted
edges, and loose letters complicated airbrush two-tone work. The rectangular
tile design kept the single-material benefit and removed every loose/gated
letter; it was then superseded by the contour tile revision above.

- **Monolithic letter tiles:** each row is a **one-piece tile** =
  0.6 mm backing plate (`TILE_BACKING_T`, 3 layers) + 0.8 mm letter relief
  (`LETTER_RELIEF`, 4 layers) = **1.4 mm total** (`TILE_T`), all same-material
  fused (hidden 0.2 mm overlap). Backing is a full rounded rectangle with a
  **0.8 mm border** (`TILE_BORDER`, corner R 0.8) around the ink bounds:
  title tile **54.0 × 16.6 × 1.4 mm**, name tile **34.9 × 16.6 × 1.4 mm**.
  No gates, no nubs, no separate letters, no `起` bridge needed (the backing
  plate holds `走`+`己` permanently).
- **Plate recesses:** two rounded-rectangle **0.6 mm deep** tile recesses in
  the plate front face with **0.25 mm per-side clearance** (`TILE_CLEARANCE`,
  0.50 mm across); backing thickness equals recess depth, so the backing top
  sits **flush with the plate face** and the 0.8 mm letters stand 0.8 mm above
  the face = **0.4 mm proud of the 0.4 mm rim** (same exterior height as
  before). Recess wall between rows 0.89 mm; ≥1.0 mm inside the rim panel.
- **Counters:** letter counters are now **blind 0.8 mm recesses** down to the
  backing top (no through-holes / fragile islands). Backing stays intact
  under every glyph.
- **3MF/outputs:** still 5 plates, **8 objects / 8 parts**, single-filament;
  objects/plates renamed `title_tile` / `name_tile` (`Title tile`,
  `Name tile`); `title.stl`/`name.stl` are now the full tiles (extent 54.0 ×
  16.6 × 1.4 / 34.9 × 16.6 × 1.4). No carrier/frame files.
- **Checks/tests:** `checks.py` **343/343** (tile solids/backing border/
  clearance/recess depth/plate wall & rim margin, blind-counter probes,
  tile-plate/hub interference, single-filament 3MF). `pytest` updated for
  tile extents, object names and blind-counter STL ray probes.
- **Airbrush/assembly:** documented in `nameplate/README.md` — paint plate
  and tiles separately; one colour per tile (border becomes a neat inlaid
  edge) or mask/hand-brush the raised letters for two-tone; glue backing
  bottom into the recess with 2-part epoxy or CA gel. Revision was not
  re-sliced in Bambu Studio (CLI not installed here); single-filament profile
  layout matches a known-good local X2D project.

## Earlier V1 revision (superseded) — single-material breakaway frames (after failed PETG/PLA print)

The earlier V1 print failed: PETG letters were printed on a 0.4 mm PLA carrier
film (auxiliary nozzle) and produced spaghetti. Root cause: PETG does not
bond to PLA, and the mixed-material film has no reliable interface. The PLA
carrier was removed; the intermediate fallback was same-material breakaway
frames with gates, now replaced by the backing tiles above.

- **Single material only:** no PLA filament, no second nozzle, no carrier
  film. Both `nameplate_print.3mf` profiles are single-filament X2D profiles
  (`Bambu PETG Matte` or `Bambu ABS`, white), prime tower off.
- **Breakaway letter frames (superseded):** each row was one connected solid
  of letters + open ring + six 0.8 mm gates; gates had to be clipped and
  sanded before painting. That step and the fragile loose letters are gone in
  the tile design.
- **3MF simplified:** 5 plates, **8 objects / 8 parts**, every part on
  extruder 1, no per-plate filament map metadata. Carrier STLs deleted.
  Project profile arrays trimmed to the single-filament X2D layout (6 variant
  rows, one filament slot, flush matrix 2, no PLA values).
- **Checks/tests at that revision:** `checks.py` **349/349**; pytest updated
  for single-material 3MF.

## Previous V1 design notes (superseded) — pocket cleanup + all-parts plate

1. **Pocket cleanup:** interior pocket islands narrower than
   `POCKET_MIN_ISLAND_WIDTH = 1.0 mm` are filled into the pocket cut. Title
   pockets are now 3 solid rough silhouettes (0 interior islands; previously
   10, eight sub-nozzle slivers 0.004–0.37 mm and two ~0.8 mm posts). Name
   keeps its two large `白` counters (2.68 / 2.85 × 7.68 mm). Title pocket
   area **506.1 mm²** (ink 359.8 mm²); name unchanged 289.7 mm² (ink
   213.7 mm²); clearances unchanged (min gap 0.298 / 0.299 mm). Pockets stay
   ≥1.79 mm inside the rim panel.
2. **Fifth plate in each 3MF:** `All parts (one plate)` duplicates all four
   objects (plate, title letters + carrier, name letters + carrier, hub) on
   one 256 mm bed. Plates 1–4 stay unchanged as separate plates. Print
   **either** plates 1–4 **or** plate 5, not both in one job.
   - Combined layout: compact 2×2 (plate + title top; name + hub bottom),
     `ALL_PLATE_GAP = 18 mm` between footprints (brim clearance); min footprint
     gap 18.0 mm; object + brim spacing/bed margin checked; prime tower at
     (175, 205) clear.
   - Bambu objects belong to one plate, so plate 5 uses **duplicate object
     ids/parts/files** with unique UUID seeds (same display names). Project
     now has **5 plates, 8 objects / 18 parts**; 3MF grid is 3×2
     (origins (0,0), (307.2,0), (614.4,0), (0,−307.2), (307.2,−307.2));
     `wipe_tower_x/y` extended to 5 entries in both profiles.
   - `lib3mf` read: 8 items / 18 meshes. CLI `--slice 0` both PETG & ABS:
     exit 0 Success, all 5 plates sliced, no conflicts/warnings; plate 5 lists
     all four objects and both filaments; bed 70/90 °C.
3. **Title counters preserved:** the first V1 slice showed `暴` and `星` with
   filled counters because `MIN_COUNTER_D = 1.1 mm` exceeded every title
   counter (0.57–1.07 mm at 13 mm). Title glyph height 13 → **15 mm**, track
   2.4 → **1.8 mm**, row gap 4.2 → **3.0 mm**, and `MIN_COUNTER_D` → **0.6
   mm**. `天暴星` now keeps all **7 counters** (0.65–1.24 mm) with W6 bold
   strokes (opening-loss at 0.8 mm: 0.08 mm²); title ink block 52.4 × 15.0
   mm, carrier 58.4 × 21.0 mm. `白起` is unchanged at 15 mm with its 2
   counters (3.28 / 3.45 mm).
4. **Brims actually slice:** global `brim_type` changed `auto_brim` →
   `outer_only` so per-object brims apply to plate/title/name as well as hub.
   `ALL_PLATE_GAP` increased 14 → **18 mm** for ≥2 mm brim-to-brim clearance.
5. **`起` hidden bridge:** name letters are now **2 solids** (`白` + one
   piece `起`). The two `起` islands (`走` + `己`, 0.516 mm apart) are joined
   by a **0.9 mm wide × 0.4 mm thick bridge on the bottom two layers**,
   contained in the merged pocket (zero plate interference); top-face gap is
   unchanged. Pockets updated to include the bridge footprint. 3MF now has
   **8 objects / 18 parts** (name object 3 parts: `name_1`, `name_2`,
   `name_carrier`).
6. **Checks/docs:** `checks.py` **467/467** (pocket island cleanup, title
   counter preservation, 起 bridge/piece count, 5-plate origins, 8 objects/18
   parts, duplicate object UUID uniqueness via lib3mf/pick masks, combined
   plate footprint gap + brim spacing/bed margin + tower clearance);
   committed STLs/tests assert title genus 7 / name genus 2 and 2 name
   letter solids so missing counters or a lost 起 bridge fail CI.

## Prototype revision notes (kept for history) — after first PETG print

User feedback on the first PETG print (2026-12-27):

1. Plug fits **too loose** into the base — increase the plug/peg thickness.
2. Letters (0.8 mm, no backing) are **very fragile**, and **`起` in `白起`
   did not print properly**.
3. Proposed workflow: print letters on a thin **rectangular backing/frame**;
   put the backing in **PLA** (different material, doesn't bond) so it is
   removable/support-like; paint through/with the backing handle, then peel
   the backing off and glue letters to the plate; add **rough indents** in the
   plate matching the letters so glue-up cannot be misaligned.
4. Offered scale increase if helpful — **decision: keep 60×40 for V1**; fix
   the root causes (backing, thicker letters, registration pockets) first.
  Only scale up (e.g. ~1.1–1.15× to ~68×45) in a future update if `起`/strokes still
   fail.

Implemented in V1:

- **Peg fit**: `PETG_PEG_D` and `ABS_PEG_D` 6.4 → **6.8 mm** (+0.4 mm shaft,
  barb Ø7.30). Fit gauge expanded from 5.4–6.8 to **5.4–7.2 mm** (10 split
  pegs + solid 68S/70S; bar 145×22×3.0 mm); gauge label checks updated.
- **Letters**: thickness 0.8 → **1.2 mm** (6 layers) for handling strength.
- **Registration pockets**: plate front face cut with rough letter
  silhouettes (each glyph buffer +**0.30 mm** clearance), **0.4 mm deep**,
  blind/front-only. Pockets stay >2.1 mm inside rim; title and name pockets
  disjoint. Seated letters bottom on pocket floor and stand **0.4 mm proud**
  of the 0.4 mm rim (same visual profile as the initial prototype). `起`'s two islands share a
  merged rough pocket (fine for drop-in location).
- **PLA letter carriers**: each row gets a 0.4 mm thick rounded-rectangle PLA
  film under the letters with a **3.0 mm frame** around the ink:
  title 53.1 × 19.0 mm, name 39.3 × 21.0 mm. Letters print on top at
  z 0.4–1.6 mm; carriers are sacrificial (peel after painting).
  New STLs `title_carrier.stl`, `name_carrier.stl`.
- **3MF V1**: still 4 plates on the X2D bed, now **4 objects / 9 parts**:
  plate / `title_letters` (parts `title_1..3` + `title_carrier`) /
  `name_letters` (parts `name_1..2` + `name_carrier`) / `plug_hub`. Grouping
  the carrier and letters as parts of one object is required: separate
  touching objects triggered Bambu's "gcode path conflicts between
  title_carrier and title_3" check during headless slicing.
- **2-filament Bambu profiles**: both project profiles now embed two
  filaments — slot 1 = main PETG/ABS (white), slot 2 = **`Bambu PLA Basic
  @BBL X2D 0.4 nozzle`** (GFA00, preview colour `#4A90D9`) — with
  `filament_map = ["1","2"]` (main extruder 1, auxiliary extruder 2),
  manual mapping on project and plates, 12 variant rows
  (`filament_self_index` 1×6 + 2×6), 2×2 flush matrix per nozzle (8 values),
  4-entry wipe-tower positions, and `different_settings_to_system` length 4.
  PLA carrier bed temperature in each project profile is set equal to the main
  material (70 °C PETG / 90 °C ABS) because Bambu's `by_highest_temp` bed
  formula reads first-layer filaments (the PLA carrier) and would otherwise
  hold plates 2/3 at 55 °C.
  Parts assign carrier → extruder 2, letters → extruder 1.
- **Checks/docs**: `checks.py` = **365/365**, including pockets/carrier
  geometry, merged pocket containment, 3MF multi-part extruders, 2-filament
  profile values, prime-tower bounds, plate filament maps, 10-part/4-object
  3MF. **Headless Bambu Studio v02.09.02.65 `--slice 0`** on both PETG and
  ABS 3MFs: exit 0 Success, all 4 plates sliced with no conflicts; plates 2/3
  gcode uses both filaments (main + PLA carrier), bed starts at 70/90 °C on
  mixed plates. `README.md` rewritten for V1.

Second-look audit (2026-12-27):

- **Pocket slack is deliberate, not zero-clearance:** 0.30 mm radial =
  0.60 mm across; measured minimum gap 0.298 mm (title), 0.299 mm (name).
  Areas: title pocket 389.4 vs ink 296.0 mm²; name 289.7 vs 213.7 mm².
  Pockets stay ≥2.19 mm inside the rim; 0.4 mm deep.
- **Rough topology:** name has 2 pockets (`白` + one merged `起` pocket for
  its 2 islands); title has 3 pockets; buffered narrow glyph bays leave
  uncut plate islands inside pockets (10 holes title, 2 name), all ≥0.30 mm
  from the ink. Not a press fit; glue fills the 0.3 mm gap.
- **Pocket/carrier geometry unchanged** from this audit (slack kept for hand
  drop-in and 0.2 mm layer tolerance); `checks.py` now asserts measured gap ≈
  `POCKET_CLEARANCE` (previously only containment).
- **Gauge solid pins updated** from Ø6.0/6.4 to **Ø6.8/7.0** (`68S`/`70S`)
  to match the V1 shaft/base-hole range; same 12-peg 145 mm bar. This is the
  only geometry change from the 2026-12-27 triple check; STL/checks rebuilt.
- **Carrier role:** solid 0.4 mm PLA films, not slicer supports; all
  supports off. PETG + PLA Basic is the documented Bambu support pairing.
  **ABS + PLA carrier is a temperature caveat** (65 °C chamber / 90 °C bed
  exceeds PLA Tg); PETG remains the validated path; ABS profile kept but
  needs full cool-down before peeling, or Support for ABS as the carrier if used.
- **Workflow notes added to README:** mask/clean pocket floors and letter
  backs before gluing; CA can frost white; score paint bridges before
  peeling; ABS caveat.

## Earlier iteration — Bambu ABS White + X2D default hardware baked into 3MFs

User confirmation 2026-12-26: both materials are Bambu Lab filament —
**Bambu PETG Matte White** and **Bambu ABS White** — on the **X2D default
0.4 mm nozzle** and the bundled **Textured PEI Plate**. No extra slicer
tweaks should be needed.

- **ABS profile switched** from Generic ABS to the official **`Bambu ABS
  @BBL X2D 0.4 nozzle`** preset (`GFSB00_09` / filament id `GFB00`, vendor
  `Bambu Lab`, white `#FFFFFF`): nozzle 270 °C / 260 °C first layer, bed
  90 °C, chamber 65 °C, fan 10–60 %, max vol 16/25/40/16/18/18 mm³/s,
  air filtration on, `fins_extrude_safe_temp` 87. Regenerated
  `bambu_profile_ABS.json`; rebuilt ABS 3MF.
- **PETG profile unchanged** (`Bambu PETG Matte @BBL X2D 0.4 nozzle`,
  `GFSG03_46` / `GFG03`, vendor `Bambu Lab`, white `#FFFFFF`).
- **Hardware baked into both 3MF profiles**: `printer_model = Bambu Lab
  X2D`, `printer_settings_id = Bambu Lab X2D 0.4 nozzle`, `printer_variant
  = 0.4`, `nozzle_diameter = ["0.4","0.4"]`, `curr_bed_type = Textured PEI
  Plate`, process `0.20mm Standard @BBL X2D` (0.2 mm layers), supports off,
  Arachne, global 3 walls / 20 % infill, plus material per-object brims
  (PETG 5/4/6, ABS 6/5/10). No PLA or other-material filament values remain
  in active filament settings. The fit gauge and test plate stay separate
  STLs (not in the 3MF).
- **Checks/docs**: `checks.py` = **284/284** (added default-nozzle and
  Textured PEI Plate checks plus Bambu ABS identifiers/values);
  `README.md` updated to Bambu ABS White, 65 °C chamber, 10–60 % ABS fan,
  X2D default nozzle + Textured PEI Plate, ready-to-slice note. 3MFs
  rebuilt and audited (lib3mf: 8 meshes / 8 build items each).

## Earlier iteration — PETG primary, ABS alternative, no PLA

User update 2026-12-26: print in **PETG instead of PLA**, specifically
**Bambu Lab PETG Matte White**; output folders are **ABS and PETG only**
(no PLA); if the PETG version is good, ABS will not be printed.

- **Material model**: `params.py` `MATERIAL_ORDER = ("PETG", "ABS")`,
  `DEFAULT_MATERIAL = "PETG"`; `PLA_PEG_D` replaced by `PETG_PEG_D` (both
  `PETG_PEG_D = ABS_PEG_D = 6.4` default), `MATERIALS` has PETG + ABS
  `MaterialProfile`s. `dist/PLA/` removed; build/checks only produce and
  validate `dist/PETG/` and `dist/ABS/`.
- **Official filament presets**: two complete project profiles at the
  project root, generated from Bambu Studio **v02.09.02.65** official
  profiles for X2D 0.4 (`0.20mm Standard @BBL X2D`):
  - `bambu_profile_PETG.json`: `Bambu PETG Matte @BBL X2D 0.4 nozzle`
    (`GFSG03_46` / filament id `GFG03`, vendor `Bambu Lab`, white
    `#FFFFFF`); nozzle 245 °C first / 245–250 °C, textured PEI 70 °C,
    flow 0.95, max vol 13–21 mm³/s by extruder variant, fan 30–60 %,
    chamber 0 °C, air filtration off.
  - `bambu_profile_ABS.json`: `Generic ABS @BBL X2D 0.4 nozzle`
    (`GFSB99_13` / filament id `GFB99`, vendor `Generic`, white
    `#FFFFFF`); nozzle 260 °C first / 270 °C, bed 90 °C, chamber 60 °C,
    air filtration on, flow 0.95, max vol 15 mm³/s, fan 10–80 %.
  - Both remove every Generic PLA filament value; `default_filament_profile`
    is set to the active preset; process overrides preserved (supports off,
    Arachne, top/bottom shells 5/3, 20 % grid infill, 3 walls global).
  - `bambu_profile.json` (Generic PLA base) deleted.
- **Per-material 3MF overrides**: `PLATE_BRIM_MM` per material —
  PETG plate 5 / letters 4 / hub 6 mm; ABS plate 6 / letters 5 / hub
  10 mm. Walls/infill unchanged (plate 3/20 %, letters 3/100 %, hub
  4/100 %). PETG and ABS 3MFs now necessarily differ (profile + brims),
  even when peg fits match; shared geometry STLs stay byte-identical.
- **Docs/checks**: `README.md` rewritten around PETG primary (Bambu PETG
  Matte White, dry 65 °C/8 h, 70 °C bed, 30–60 % fan) with ABS as fallback
  only; print order starts with PETG gauge/fit, test plaque, final parts;
  ABS steps conditional. `checks.py` **282/282**: per-material filament
  preset/type/vendor/IDs/colour/temperatures/flow/fan/chamber checks,
  no PLA filament values, material-specific per-object brims, `dist/` holds
  only `PETG` and `ABS` folders.

## Earlier iteration — one 3MF, 4 plates, PLA + ABS

User follow-up 2026-12-26: combine the print set into one 3MF with the parts
on **different plates**. Replaced the plain single-bed 3MF with a real Bambu
Studio project 3MF (`dist/<PLA|ABS>/nameplate_print.3mf`).

- **4 plates** in Bambu's PartPlate grid (2×2 on the 256 mm bed; stride
  307.2 mm, origins (0,0)/(307.2,0)/(0,−307.2)/(307.2,−307.2)):
  `Plate base` → `plate`; `Title letters` → `title_1..3`; `Name letters` →
  `name_1..2`; `Plug hub` → `plug_hub`. 8 separate objects, each centred on
  its plate in print orientation.
- **Bambu project package**: production-extension object files
  (`3D/Objects/object_*.model` with required `<build/>`), `Metadata/
  project_settings.config`, `Metadata/model_settings.config` (objects, parts,
  plate model_instances, identify_ids, assemble), `slice_info.config`, plate
  PNGs (`plate`, `small`, `no_light`, `top`, `pick` masks R=identify_id),
  auxiliary thumbnails and rels.
- **Clean X2D profile source**: `bambu_profile.json` at the project root
  (Bambu Lab X2D 0.4, `0.20mm Standard @BBL X2D` + Generic PLA). Reset the
  source fan-cover project's custom overrides back to stock X2D values:
  supports off, top/bottom shells 5/3, sparse infill pattern grid; kept
  README choices: Arachne walls, 3 walls, 20 % base infill. Per-object
  overrides in `model_settings.config`: plate 3/20 %/5 mm brim; title+name
  3/100 %/4 mm; hub 4/100 %/6 mm. PLA==ABS 3MF byte-identical while peg fits
  match (brims are PLA profile values; ABS users bump brims).
- **Outputs/checks**: also writes `dist/<PLA|ABS>/preview_plates.png`
  (2×2 layout). `checks.py` = 277/277: validates the project structure,
  PartPlate origins, per-plate membership, world placement inside each plate
  and centred, extents/volumes vs CAD, lib3mf non-strict read (8 meshes,
  8 build items), profile values, per-object settings, thumbnails and pick
  masks. Documentation updated in `README.md`.

## Earlier iteration — pockets restored as 0.4 mm rough registration with 0.30 mm radial clearance

User review 2026-12-26: letters should be separate from the plate so the
base and letters can be painted independently (not etched into the plate).

- **Plate**: flat front face inside the 1.4 mm raised rim; letter pockets and
  their cutters removed (`POCKET_DEPTH`, `POCKET_CLEARANCE` deleted from
  `params.py`). Still 60×40×3.6 mm (3.2 slab + 0.4 rim), prints flat face-up.
- **Letters**: `title.stl` (3 pieces, 52.4×15.0) and `name.stl` (2 pieces,
  33.3×15.0) are now **0.8 mm thick** (4 × 0.2 mm layers) so they still stand
  0.4 mm proud of the rim when glued onto the flat front face
  (`LETTER_T = 0.8`); zero plate∩letters interference in the seated STEP.
- **3MF print set**: `build.py` writes `dist/<PLA|ABS>/nameplate_print.3mf` —
  plain 3MF core (mm, geometry only), **8 separate objects** pre-arranged on
  one bed in print orientation: `plate`, `title_1..3` (`天 暴 星` left→right),
  `name_1..2` (`白`, bridged `起`), `plug_hub`. Bambu Studio: File →
  Import → Import 3MF. Fits a ≥180 mm bed; part groups ≥2 mm apart; fixed
  timestamps so PLA/ABS 3MFs are byte-identical while peg fits match.
- **Glue-up aid**: `dist/<PLA|ABS>/letter_placement_guide.svg` — 1:1
  (60×40 mm) template of the plate + letter footprints to position letters
  at glue-up (print at 100 %).
- **Checks** (`checks.py`): 193/193 pass. Pocket checks replaced by flat
  front-face probes; new 3MF audits (strict lib3mf read, 8 named objects,
  watertight, min z 0, inside 0–256 mm, group gaps, volumes vs CAD,
  PLA/ABS identity); STLs/STEPs/3MFs/previews rebuilt. Peg, hub and gauge
  dimensions unchanged.
- Full print/assembly notes in
  `projects/motor_nuclear/baiqi/nameplate/README.md`.

## Earlier iteration — PLA test + ABS final rebuild

Goal: one geometry set that prints cleanly in **PLA** (cheap fit/visual tests)
and **ABS** (final, strong/heat-resistant), with material-specific peg fits.
All rebuilt; `checks.py` passes 146/146 on both output folders.

- **Per-material output folders**: `dist/PLA/` and `dist/ABS/` each contain a
  complete print set (`peg_gauge.stl`, `test_plate.stl`, `plug_hub.stl`,
  `plate.stl`, `title.stl`, `name.stl`), CAD STEPs and previews. Shared STLs
  are byte-identical between folders; only `plug_hub.stl` differs when
  `PLA_PEG_D` ≠ `ABS_PEG_D`. Legacy root `dist/*.stl` removed by build.
- **Independent peg diameters**: `params.py` now has
  `PLA_PEG_D` / `ABS_PEG_D` (default 6.4 each), `MATERIAL_ORDER = ("PLA",
  "ABS")`, `MATERIALS` (`MaterialProfile` per material: peg Ø + barb Δ) and
  `build.material_view()`. Builders accept `peg_d`/`barb_delta`; hub + gauge
  of each material are built, validated and exported separately. Gauge pegs
  use the material's barb Δ so gauge fit predicts hub fit.
- **Gauge → set → rebuild flow**: print `dist/PLA/peg_gauge.stl` in PLA →
  choose label (Ø × 10: `62` = Ø6.2; `60S`/`64S` = solid) → set `PLA_PEG_D`,
  rebuild → print PLA test plate + hub (and optionally full PLA plaque) →
  repeat gauge selection in ABS → set `ABS_PEG_D`, rebuild → ABS test/final.
- **Hub flange thickened** 2.0 → **2.4 mm** for ABS stiffness/warp margin:
  horizontal trim now z = 10.56 mm, glue face **24 × 11.36 mm**, flat print
  foot **24 × 2.49 mm** (~60 mm²), print height 21.1 mm, hub vol 914 mm³,
  final glue face/trim still clears the plate (seat height unchanged 3.51 mm;
  zero plate∩hub & hub∩letters interference for both materials).
- **PLA vs ABS print guidance** (README): same 0.2 mm-layer support-free
  geometry; Arachne walls; brims — PLA: plate/test/gauge 5 mm, hub 6 mm,
  letters 4 mm; ABS: plate/test 6 mm, gauge 8 mm, hub 10 mm, letters 5 mm.
  PLA: nozzle 200–220 °C, bed 55–60 °C, full part cooling, enclosure
  open/vented, final only for tests (creeps/softens with heat, more
  brittle). ABS: nozzle 250–270 °C, bed 90–100 °C, 0–20 % cooling, enclosure
  closed ~40–50 °C, dry filament, cool fully before removal. Same profile
  for gauge and hub within a material.
- **Material-aware checks**: every STL in both folders (manifold, normals,
  volume, bed contact, overhang ≤55° area>0.3 mm², min z=0); per-material
  hub/gauge solids, assembly interference, hub trim/glue face/test-plate fit,
  split-peg geometry, gauge range + barb fit advice, gauge peg tip height;
  shared text/pocket/glyph/stroke audits; cross-folder byte-identity of
  shared STLs; legacy root cleanup. Fit advice for barb vs inferred base hole
  Ø6.8–7.0 is INFO/WARN (gauge selection is empirical), not a hard failure.
- **Verified with different fits**: temporary end-to-end run with
  `PLA_PEG_D = 6.2`, `ABS_PEG_D = 6.6` → 145/145 checks (hub identity check
  replaced by INFO) and distinct PLA/ABS hubs (57,584 vs 58,184 bytes).
- **Glue notes**: PLA-to-PLA uses CA gel / 2-part epoxy (no acetone welding);
  ABS-to-ABS uses ABS cement or CA/epoxy; keep plate + letters in the same
  material per set. Full print/assembly sheet in
  `projects/motor_nuclear/baiqi/nameplate/README.md`.

## Earlier iteration — ABS X2D printability revamp

Review goal: every STL support-free on a 0.4 mm nozzle at 0.2 mm layers in
ABS on the Bambu Lab X2D. All changes rebuilt; `checks.py` now audits bed
contact, overhang triangles and real raster stroke widths, and passes 87/87.

- **Hub print orientation fixed (was the blocker)**: previously the hub was
  flipped from the seated (15° leaned) frame, so its lowest feature was a
  tilted knife edge (0 mm² bed contact, ~55 mm² of >55° overhang). The hub
  flange top is now trimmed **horizontally in world space** at
  `hub_top_cut_z()` (11.46 mm glue-face height remains). In print (peg up) the
  hub rests on a flat **24 × 2.07 mm flange foot** (50 mm²); in use the flange
  top is a flush horizontal shelf. Peg stays vertical, exactly matching the
  gauge peg orientation.
- **Collar redesigned for support-free print**: collar Ø7.1 now **2.6 mm
  tall** with a **2.45 mm 45° top chamfer** (0.15 mm full-Ø band at the
  seating face). The collar's use-top flat (which is the print bottom after
  flipping) shrinks to Ø~2.2 and sits almost entirely on the flange strip:
  only ~0.38 mm² of sub-line exposed sliver remains (was 6.9 mm²). Fin outer
  point moved to 0.30 mm above the collar underside (`FIN_COLLAR_ROOT_Z`) so
  it overlaps solid collar material, not the chamfer void; hub is still one
  solid. Fin gusset now reaches the collar near the base, structural joint
  unchanged/stronger.
- **Peg axis shift** `PEG_Y_SHIFT` 2.0 → **2.6 mm** behind the plate
  mid-plane: collar front rim is now recessed 0.6 mm behind the plaque front
  face; collar still clears the lowest plate corner by 0.08 mm; seated plate
  front-bottom corner height is now **3.51 mm** (was 2.31; +1.2 mm collar
  height).
- **Text**: title glyph height 11 → **13.0 mm** (keeps ≥0.8 mm strokes for a
  0.4 nozzle; `天暴星` ink block 47.1 × 13.0; name stays 15.0, 33.3 × 15.0;
  row gap 4.2; min margin inside border 2.49 mm). **Counters narrower than
  1.1 mm are filled** in both letters and pockets (`MIN_COUNTER_D`): all
  seven raw title counters (0.57–1.07 mm) are filled, so `暴`/`星` print as
  clean solid silhouettes; `白起` keeps its two 3.28/3.45 mm counters.
- **Layer-grid alignment (0.2 mm)**: rim height 0.5 → **0.4** (2 layers),
  letter thickness 1.3 → **1.2** (6 layers, still 0.4 proud of rim); pockets
  0.4 (2 layers); plate 3.2 (16 layers).
- **Gauge**: bar 95.5×22×2.5 → **121 × 22 × 3.0 mm** (stiffer against ABS
  warp), peg pitch 12 mm, pad 6.5 mm; labels now **4 mm tall, no decimal dot**
  (`54`…`68` = split Ø 5.4–6.8; `60S`/`64S` = solid pins); min label counter
  0.79 mm, strokes ≥0.5 mm; outer labels 1.4 mm inside bar ends. Total gauge
  height 13.1 mm (bar 3.0 + collar 2.6 + peg 7.5).
- **Print audit results** (`checks.py`): bed contact — plate 2386 mm², test
  plate 672, hub foot 49.7, gauge 2654, title 296, name 214. No downward
  face >55° with triangle area >0.3 mm² on any part (gauge max 45.7° collar
  flare; hub remaining >55° faces are tiny barb-step triangles and <0.4 mm²
  collar slivers). Letters raster-opening loss at 0.8 mm ≤0.11 mm²; plate
  counter islands ≥2.88 mm.
- **Print profile documented in README**: Bambu Lab X2D ABS, 0.4 nozzle,
  0.2 mm layers, supports off, Arachne walls, brims (plate/test/gauge 5 mm,
  letters 4 mm, hub 8 mm), walls/infill per part, same profile for gauge and
  hub. Print gauge first → set `PEG_D` → test plate + hub → final parts.
- `projects/motor_nuclear/baiqi/nameplate/README.md` updated
  with the full settings sheet,
  gauge label legend, glue/assembly notes.

## Earlier iteration — nameplate test plug built

Python CAD is in `projects/motor_nuclear/baiqi/nameplate/`
(`params.py`, `parts/`,
`build.py`, `checks.py`, `README.md`); outputs in `dist/` (`*.stl`, `*.step`,
`preview_*.png`). Numbers below are the implemented defaults; all live in
`params.py`.

- **Two glued printed pieces instead of one stock-style body** (user prefers
  glue-up; and a one-piece stock plug has collar/peg/fin protruding on both
  faces so it cannot print flat):
  1. `plate.stl` — 60 × 40 × 3.2 mm plaque, R4 corners, 1.4 × 0.5 mm raised
     rim, glyph pockets 0.4 mm deep (+0.2 mm outline clearance). Prints
     front-face-up flat on the bed, zero supports.
  2. `plug_hub.stl` — mounting flange 24 × 12 × 2.0 mm (glued flat to plate
     back, bottom edge flush with plate bottom edge, centred), gusset fin
     2.4 mm thick × 10 mm up the flange back face, collar Ø7.1 × 1.4 mm
     (top rim 1.2 mm 45° chamfer for printability), split peg below. Prints
     peg-up standing on the flange top edge; add 5–6 mm brim, no supports.
- **Peg (defaults until gauge says otherwise)**: relaxed shaft Ø6.4, split
  slot 1.4 mm (two legs), 0.25 mm radial barb → barb Ø6.9, barb ramp 1.8 mm
  from tip, tip lead-in 0.6 mm, protrusion 7.5 mm below collar underside,
  collar Ø7.1 × 1.4. Key tab omitted (all base holes are round/uniform).
- **Seat geometry**: `PLAQUE_LEAN_DEG = 15°` (back lean about X through the
  plate bottom edge centre; set to 0 for stock-vertical). Peg axis shifted
  **+2.0 mm behind plate mid-plane** (`PEG_Y_SHIFT`) so the collar front rim
  is flush with the plate front face and the collar tucks under the flange
  bottom; collar top clears the lowest (back) plate bottom corner by 0.08 mm.
  Seated plate front-bottom corner is **2.31 mm** above the base surface.
- **Text**: `天暴星` on row 1 (ink height 11.0 mm, tracking 2.4) and `白起`
  on row 2 (ink height 15.0 mm, tracking 3.0), row gap 4.5 mm; ink blocks
  40.6 × 11.0 and 33.3 × 15.0 mm; min margin inside border 3.34 mm. Font:
  Hiragino Sans GB W6 (macOS system; candidates in `params.FONT_CANDIDATES`,
  generated STLs/STEPs don't depend on it). Outlines via fontTools +
  skia-pathops, min stroke/counter feature 1.57 mm (≥0.9 required).
- **Letters**: `title.stl` (3 pieces) and `name.stl` (2 pieces; `起` splits
  into 2 islands) extruded 1.3 mm thick, print flat. Sit in pockets and stand
  0.4 mm proud of the raised rim (1.3 − 0.4 pocket − 0.5 rim).
- **Gauge**: `peg_gauge.stl` 95.5 × 22 × 11.4 mm bar; 8 split pegs Ø5.4–6.8
  in 0.2 steps + 2 solid pins 6.0s / 6.4s, pitch 9.5 mm, embossed labels
  (2.6 mm high) naming the **relaxed shaft Ø**. Print first in ABS on the X2D.
- **Mini test print**: `test_plate.stl` 34 × 20 × 3.2 mm blank plate (same
  hub) to check peg fit + 15° lean on the base before the full plaque.
- **Checks**: `checks.py` passes 64/64 — STL watertight/manifold, consistent
  normals, positive volume, bed orientation, zero plate∩hub / plate∩letters /
  hub∩letters interference, pocket location (blind, front face only, rim
  present), glyph margins & min features, gauge label fit, fin/collar
  clearances.
- **Print orientation**: `plate.stl` and letters flat/face-up; `plug_hub.stl`
  peg-up with brim; `peg_gauge.stl` pegs-up. `test_plate.stl` flat.

## Earlier design notes

- **Wing-top attach mode locked: (B) clip/fork around the stock dark-grey
  barrel cylinder** at each backpack-shoulder wing-root connector, giving
  upward support from below. Stock connector stays in place (reversible, kit
  intact, wing↔backpack joint still carries its own joint load; our arm
  shares/supports the wing mass).
- **Clip design intent**:
  - C-fork / saddle that cradles the barrel from below with an arc covering
    the underside of the barrel; clip axis aligned with the barrel's
    left-right hinge axis so insertion is a push from below.
  - Retention: elastic snap fingers (arc slightly >180° so it clicks on) OR
    a split clamp captured by an M3 screw / printed cam pin — choose after
    measuring barrel Ø and finger clearance; default snap fingers + optional
    screw clamp if ABS creep loosens grip.
  - Load path: arm in compression pushes the saddle up against the barrel
    underside; the saddle must not bear on the square tang or the wing binder
    (leave clearance around the tang/socket and binder lip).
  - Barrel Ø/protrusion/available swing clearance are still **TBC** from a
    close-up photo with scale + calibration test ring (ABS, X2D).
- **No new blocker**: modeling can start with parametric `BARREL_D`,
  `BARREL_LEN`, `CLIP_ARC`, `CLIP_GAP`, `FIT_CLEARANCE`; the clip is one
  replaceable top adapter to re-print once barrel measures are confirmed.

## Earlier design notes (continued)

- **Printer/material locked**: **Bambu Lab X2D**, **ABS** for all final parts.
  Not the earlier assumed A1/PETG. The black printed AB5 base/parts the user
  currently has were NOT printed in ABS (unknown profile), so **the peg gauge
  MUST be printed in ABS on the X2D** before trusting any fit number. ABS
  implications: 0.4–0.7 % shrinkage (~0.03 mm on Ø 6.5 peg; ~0.05 mm on Ø 7
  socket), FDM holes undersize + outer walls oversize, use Bambu Studio
  XY hole/contour compensation (start hole +0.05, contour −0.05, iterate),
  dry filament, enclosed chamber, 0.4 mm nozzle, ≥ 3 walls, no supports inside
  sockets, print split-peg legs upright (layers along leg length so they flex
  instead of splitting), ≥ 1.2 mm walls, avoid sharp internal corners.
- **Wing reference photo confirmed**: the annotated wing reference photo (red
  circles) is the correct reference. Red circles mark the **wing-root
  connectors at the backpack shoulders**.
- **Wing-root connector geometry (from reference photos of the rear and
  wing roots)**: each side has a dark-grey assembly between the
  yellow backpack shoulder and the brown wing binder:
  - **round barrel/cylinder** on the backpack side (axis ~left-right, hinge),
  - **square tang** that slides into a **rectangular socket in the wing
    binder** (the wing part "slots in" onto this tang).
  - User: the arm tops should "go into the part where the wings connect into
    the backpack cylinder part". I.e. target = this wing-root connector, not
    the wing display hub (the round teal hub where the stock clear arms
    attach).
  - **Still open (v6 question)**: which attachment mode at the connector:
    (A) **replace the stock connector** — arm top carries a replica square
    tang + barrel knuckle that plugs into the wing binder's rectangular socket
    (stock connector removed; wing held by the arm);
    (B) **clip/clamp around the stock round barrel** — C-fork top rides on the
    cylinder, stock connector stays in place;
    (C) plug an **existing empty socket** in that assembly (user to point it
    out). Default if no answer: (B) clip-on barrel, since it keeps the stock
    wing↔backpack connection and is reversible; measure barrel Ø from photos
    + test print.
- **Stock nameplate location note**: in the annotated base reference photo the stock
  white nameplate lies on the table at right (front face up, peg/fin visible) —
  extra scale reference. Base white tiles: 4-tile cloverleaf, front tile has
  the two circled inner holes free, outer holes occupied by stock clear arms'
  feet.

## Early corrections from reference photos

Reference photo set (kept outside this repository; raw photos are private):
annotated base/hardware shots (circled part = **`single base mount`**).

### Stock Baiqi plug geometry (v5 re-measured)
- Plate **~46.7 × 10.5 × ~2.5–3 mm** (v5 re-scale: top-down reference photo
  against a 35 mm-wide reference object; earlier 41.3 × 10.9 was 12 % short).
  Rounded corners, **two long slots** near the long edges, panel face has 6
  ejector-pin circles.
- **Peg axis is in the plate plane**, protruding outward from the centre of one
  **long edge** (the long edge). The plaque therefore stands ~10.5 mm tall on
  that edge when plugged.
- Peg assembly: **collar/flange disc Ø ~6.9–7.3 mm** (~1–2 mm thick, with a
  small square tab/key at one edge) + **split/snap barbed peg, relaxed outer
  silhouette Ø ~6.0–6.4 mm** (2+ flexible legs, cross/T axial slot, chamfered
  lead-in barbs) protruding **~7–8 mm** from the plate edge (protrusion and
  collar thickness TBC; earlier "Ø5 / protrusion 4–5 mm" was a misreading of
  the bore reference).
- **Triangular gusset fin** on the fin face, plane perpendicular to plate
  and containing the peg axis, rooted at the same long edge centre, ~15 mm long
  × ~7–8 mm tall × ~1.2 mm thick.
- Cross bar across the fin base, ~14 mm long.
- Clear v5 photos: front-face/split-peg reference shots, an end-on collar-disc
  shot, and three angled stock-plug shots.

### Fit evidence — v5 corrected (user clarification, supersedes v4)
- **Stock plug peg (split/snap barbed, relaxed Ø ~6.0–6.4 mm)** fits **nicely
  in the actual Baiqi base holes**; it is **loose in the 3D-printed AB5 black
  base** main sockets (Ø 7.28 loose-profile). This confirms relaxed peg OD is
  smaller than Ø 7.28 and compresses/snaps into the real holes.
- **Printed `single base mount`** (Ø 7.0 sleeve OD, Ø 4.98 bore, ×10.6, from the
  loose-profile 3MF; circled in the annotated reference image): **tight in the
  printed Ø 7.28 sockets** and **SUPER tight / barely enters the real Baiqi
  base holes**. So the real Baiqi base holes are just under the printed
  sleeve's effective OD (nominal ~Ø 6.8–7.0 mm; FDM holes print undersize and
  outer walls oversized, so a nominal Ø 7.0 sleeve prints > Ø 7.0).
- Earlier v4 inference "stock peg ≈ Ø5.0 because it fits the Ø4.98 bore" is
  **withdrawn**: a Ø 6+ split peg can only enter a Ø 4.98 bore by large elastic
  compression. Do **not** size our peg from the Ø 4.98 bore.
- **Design consequence**: copy the stock **split/snap barbed peg** (relaxed
  Ø ~6.0–6.4 mm) and choose the final OD/slot/barb by printing
  `peg_gauge.stl` **on the user's own printer/material/profile** (the
  tight-vs-real mismatch is FDM tolerance, not CAD nominal). Coupon range
  Ø 5.4–6.8 mm in 0.2 mm steps, split and solid variants. The nameplate is
  the real fit test.
- Print tolerance notes: holes come out undersize, pins/sleeves oversize;
  PETG vs PLA differs. Ask/confirm user's machine + filament used for the
  printed AB5 base (v4 assumption: A1 / P1S, 0.4 mm, PETG HF).

### Base attachment — v5 corrected
- **No recessed "pads"** — all Baiqi base holes are the **same hole type**
  (v4 misread the photo). The two hand-circled holes in the annotated base
  reference photo are the **inner pair of the front cloverleaf tile**,
  flanking the central tower; the stock clear display arms plug into the
  **outer pair** of the same tile.
- Our two arm feet use the **two circled inner holes**.
- Photo estimate of centre-to-centre pitch: **~60 mm (±15 %)**. Not critical:
  feet swivel in the holes and legs telescope, so pitch only sets the A-frame
  splay angle. No ruler photo required unless tighter fit is wanted.

### New top attachment direction (v5 — one photo still missing)
- User: the **ratcheted arms go into the slots on the wings near where the
  wings connect to the backpack**, instead of cradling the backpack.
- One earlier reference photo was a transient file and is **gone**; re-capture
  if needed.
- The annotated wing-root reference photo's red circles show the **two
  dark-grey cylindrical wing connectors** from the backpack into each wing
  binder. User: "these wing parts, each side goes into each side's wings, and
  just slots in."
- **Pending confirmation**: does each arm's top **replace** that connector, or
  plug a **separate** slot/socket on the wing near it (connector stays)?
  Default: two arms, one per wing (left/right); feet in the two circled inner
  front-tile holes; tops use a separate wing slot while the stock
  backpack↔wing connector stays in place. If the photo shows the wing socket
  is occupied by that connector, the top will need to be a replacement
  connector or a fork/clip around it.
- **Assembly decision (locked)**: **two telescoping toothed segments per arm**.
- **Stock clear support arms stay** — they are for display, not
  reinforcement; our ratcheted arms coexist with them.

## Handoff summary (for the follow-up agent)

- **Part 2 wing-top attach locked (v7)**: (B) clip/fork around the stock
  dark-grey barrel cylinder at each wing-root connector (connector stays,
  arm supports from below). The annotated wing-root reference photo (red
  circles) is the correct wing target; the rear close-up shows the barrel +
  square tang
  geometry. Barrel Ø/length still TBC from close-up with scale.
- **Printer/material**: Bambu Lab X2D, ABS; print peg gauge and all test parts
  in ABS on that machine (Bambu Studio hole/contour compensation, dry
  filament, enclosure).
- Reference photos live on a network share; transient system-delete files can
  vanish — copy and rename reference photos into a durable folder first.
- Tooling verified: `uv run --python 3.12 --with build123d` installs build123d
  0.15.0 (system Python 3.15 incompatible). No GUI CAD installed.
- No calipers: all dimensions are parametric in `params.py`; fit is proven by
  printed peg gauges (see "Measurement without calipers"), printed on the
  user's own machine/material.
- Part 1 decisions locked: two-row text (`天暴星` above `白起`), plate may be
  **larger than the stock plug** (~46.7 × 10.5 mm), text as separate glue-on
  parts, no multi-material print.
- Part 2 locked decisions: **two telescoping toothed segments per arm**,
  separate printed pieces (glue/pin fixed, ratchet/pin adjustable), stock
  clear display arms stay, two arms (one per wing) with feet in the two circled
  inner holes of the front base tile.
- Reference 3MF previews and measurements were extracted from the loose/tight
  profile 3MFs (kept outside this repository with the other reference media).

## Goal (revised)

1. **Nameplate test plug**: a standalone replica of the kit's stock base plug
   (stock-plug reference photos) that proves the peg size against the base
   holes. The title
   **天暴星** (row 1) and name **白起** (row 2) are **separate raised parts**,
   printed flat, spray-painted individually, and glued onto the plate. No
   multi-material print. The **plate is enlarged** versus the stock ~46.7 × 10.5
   mm part (the peg, collar, fin and bar geometry still match the stock part);
   exact size set by base clearance.
2. **Ratcheted wing support arms (v5)**: two ratcheted, extendable arms (one
   per wing). Feet plug into the **two circled inner holes on the front base
   tile** (same hole type as all others; same peg design as the nameplate);
  top ends attach to the **wing-root connectors where the wings connect to the
  backpack shoulders** via a **clip/fork around the stock dark-grey barrel
  cylinder** (v7 locked; connector stays, arm supports from below). Each arm =
  **two telescoping
   toothed segments** + toothed tilt knuckle at the top. Together with the
   wing-backpack bridge this forms the triangulated support. Built from
   separate printed pieces (glued/pinned where fixed, pinned/ratcheted where
   adjustable). The stock clear display arms stay. The earlier "spiky cradle
   for the backpack" is dropped.

## Toolchain: parametric Python CAD (build123d)

A prior parametric enclosure project used **build123d** (B-Rep kernel) in
Python, not a GUI. The pattern adopted here:

- `params.py` holds every dimension; `base.py`/`lid.py` build parts with booleans
  and fillets; `build.py` writes **STL + STEP** and renders preview PNGs;
  `checks.py` runs automated fit/printability checks (clearances ≥ 0.3 mm,
  closed solids, prints without supports, no strand thinner than 0.8 mm); the
  committed STLs are tested against a fresh build.
- Verified here: `uv run --python 3.12 --with build123d` installs **build123d
  0.15.0**. (Python 3.15 on PATH is too new for the OCP wheels; pin 3.12.)
- Adopt the same layout at `projects/motor_nuclear/baiqi/nameplate/`:
  `params.py`, `parts/`, `checks.py`, `build.py`, outputs `dist/*.stl`, `*.step`,
  `preview_*.png`. Slicing/printing in Bambu Studio for the **Bambu Lab X2D,
  0.4 mm nozzle**; primary PETG, ABS fallback (dry filament; hole/contour
  compensation for fit).
- The reference Fusion file is a native Fusion 360 archive
  (cannot be opened here). Preview shows a truss bar with several Ø~5 mm pegs
  spaced along it. We re-implement the concept parametrically (peg count/pitch
  as parameters) instead of using the f3d directly.

## Reference findings

### 1. Stock plug (reference photos)

Photo-measured against a 35 mm-wide reference object as scale; ±10–15 %,
**verify with the printed peg gauge (no calipers available)**. One reference
shot is near top-down; v5 re-scale: reference width at plate depth ≈ 35.9 px/mm.

| Feature | v5 estimate | Notes |
|---|---|---|
| Plate | **~46.7 × 10.5 mm**, ~2–3 mm thick (TBC) | Rounded ends, raised rim/recessed panel, 6 ejector circles, 2 long slots near long edges |
| Peg | **split/snap barbed, relaxed Ø ~6.0–6.4 mm**; collar disc Ø ~6.9–7.3 mm | Middle of one long edge; axis lies in the plate plane; 2+ flexible legs, cross/T slot, chamfered barbs |
| Peg protrusion | **~7–8 mm (TBC)** | Collar x1–2 mm thick + barbed legs; snaps through the base tile |
| Key tab | ~2.5 mm wide × ~1 mm tall (TBC) | Small square tab on the collar rim |
| Gusset fin | ~8 mm tall × ~15–18 mm long × ~1.2 mm thick | On the plate face behind the peg, perpendicular blade |
| Cross bar | ~14 mm long × ~7 mm wide × ~2–3 mm high | On the plate face, merges into the collar |

**Still unknown:** which side of the plate faces out once plugged in (fin side
or flat panel side) — default: fin = back, flat panel = front for the letters.
A seated photo (or user statement) settles it. The peg enters any of the
uniform base holes (no special slot).

### 2. Base holes (v5)

- **One uniform hole type** across the white Baiqi base (user-confirmed); no
  recessed pads or groove rings (v4 photo read of the base reference shots was wrong).
- **Effective Ø ~6.8–7.0 mm** (inferred from fit: printed Ø 7.0 `single base
  mount` barely enters; stock split peg fits nicely).
- Base is a **4-tile cloverleaf** around the central tower; each tile has 4
  holes (2 inner near tower + 2 outer). Clear display arms occupy the 2 outer
  holes of each tile, leaving the **2 inner holes** (circled in the annotated
  base reference photo) free for our arm feet.
- Photo estimate centre pitch of the two circled holes: **~60 mm (±15 %)**.
  Not critical for design (swivelling feet + telescoping legs).

### 3. Action Base 5 loose/tight 3MF — pegs and tolerances

The 3MF in the Baiqi folder is geometrically identical (same 23 meshes, 85
placements, 5 plates) to the parent `..._loose_fit_Profile.3mf`; the
`suitbable ... tight_fit_Profile.3mf` gives the tolerance pair. Measured:

| Part (author's name) | Loose | Tight | Notes |
|---|---|---|---|
| Base plate | 115.47 × 100.09 × 7.0 mm hex | same | 9 main sockets + small holes |
| Main base socket | Ø **7.28** through, Ø 9.38 counterbore | Ø **7.08**, Ø 9.38 | center + 8 around |
| Small base holes | 12 × Ø **5.38**, 12 × Ø 3.38 | same | candidate match for Baiqi hole |
| `single base mount` | sleeve Ø **6.99** OD × 10.6, bore Ø **4.98** | Ø **7.04**, bore Ø 4.98 | prints tight in Ø7.28 sockets and SUPER tight in real Baiqi holes (Ø ~6.8–7.0) |
| `3mm adapter` | 7×7 chamfered square × 7 + Ø **4.98** shank + Ø **2.99** pin × ~4.6 | same | Gunpla hand/back pin |
| `5mm connector` | 7×7 chamfered square × 14 | same | square coupler |
| `5mm adapter 90deg` | 7×7 block, 13 × 7 × 10.5 overall | same | right-angle Ø5 |
| `DOUBLEARM MOUNT` | Ø 7.0 OD, bore Ø ~5.7, × 8 | same | sleeve with key |
| `DOUBLE ARM HOLDER` / `single base holder` | Ø 29 disc × 22 / 9.5 | same | arm pivot pucks (Ø 7 sockets) |
| Arm carriers | 13.44 × 70.88 × 8 (and snap 12 × 70.9 × 6) | same | ratchet arm segments |
| `gear` | 10 × 20 × 5 | same | ratchet pawl/gear |
| `final stopper v2` | 7.4 × 8.8 × 13.9 | same | ratchet lock |
| `leiter` rail | 37 × 5 × 10.8 | same | truss/rail |

Design rules from the author: tight profile for **PETG**, loose for **PLA**;
tight/loose differ by ~0.25 mm on the Ø 7 joint (Ø 7.04 peg in Ø 7.08 socket vs
Ø 7.00 in Ø 7.28); Ø 5 pins stay ~4.98–5.0 in both.

### 4. Are the holes interchangeable? (v5)

- **Baiqi base holes are ~Ø 6.8–7.0 mm** (inferred: printed Ø 7.0 `single base
  mount` is SUPER tight / barely enters them; printed holes shrink, sleeves
  grow). The earlier Ø 5.3 estimate from the base reference shots is superseded.
- Stock plug peg = **split/snap barbed peg, relaxed Ø ~6.0–6.4 mm**; fits real
  holes nicely and is loose in the printed AB5 Ø 7.28 main sockets.
- AB5's *main* sockets are Ø 7.28 / Ø 7.08 with Ø 9.38 counterbore; AB5 small
  holes are Ø 5.38. The Baiqi tile holes are one uniform size (~6.8–7.0), all
  interchangeable, no recessed pads.
- Practical result: model a **split/snap** peg parametrically (relaxed OD,
  barb OD, split width, leg length, collar Ø/thickness, protrusion) and print a
  gauge coupon Ø 5.4–6.8 mm (0.2 steps; split + solid) on the user's printer to
  pick the fit. The nameplate is the real fit test; the winning peg goes into
  the arm feet.

### 5. Ratchet references

- **MakerWorld 584008** (RG action base adaptor): hex foot → straight toothed
  rail → toothed knuckle elbow → second toothed rail → U-fork cradle. Copy the
  principle (ratchet teeth + lock tab at a toothed knuckle), not the mesh.
- **Action Base 5**: arm carriers with ratchet teeth, 10 × 20 × 5 pawl/gear,
  stopper clip — proven FDM geometry at 0.4 mm nozzle.

## Part 1 — Nameplate test plug (implemented, V1)

Realised in `projects/motor_nuclear/baiqi/nameplate/` — see the
single-material revision above and `nameplate/README.md` for the current
dimensions, material profiles and assembly notes. Summary:

- **Body = two glued pieces**: `plate.stl` (60×40×3.6; 3.2 slab + 0.4 rim;
  five 0.6 mm ink pockets with 0.25 mm/side clearance, 0.4 mm engraved
  contour, and hidden key bosses) + `plug_hub.stl`
  (trimmed flange 24×12×2.4, gusset fin, chamfered collar Ø7.1×2.6, split peg
  Ø6.8 default; peg-up print on a flat 24×2.49 mm foot with brim). No supports.
- **Material sets**: `dist/PETG/` (primary, Bambu PETG Matte White) and
  `dist/ABS/` (alternative, Bambu ABS White, only if PETG is not good), each
  with 6 STLs + STEPs + previews; per-material peg Ø via `PETG_PEG_D` /
  `ABS_PEG_D` (both 6.8 default) selected from gauges printed in the same
  material. **Single material only** (no PLA carrier, no auxiliary nozzle).
- **Text parts**: `title.stl` (`天暴星`, 15.0 mm, 7 through-counters) is a
  52.42×15.0×1.4 mm footprint of **3 keyed ink solids** (0.6 hidden seat +
  0.8 relief); `name.stl` (`白起`, 15.0 mm, two open counters, `起` includes
  a hidden bottom bridge) is a 33.31×15.02×1.4 mm footprint of **2 keyed ink
  solids**. Drop the five tiles onto their pocket-floor key bosses in the
  five 0.6 mm deep ink pockets (0.25 mm/side clearance; offset 0.9 mm
  engraved contour line on the plate; letters 0.4 mm proud of rim), glue
  flat seat down. `letter_placement_guide.svg` shows contour, pockets, tiles
  and hidden key holes.
- **3MF**: `dist/<PETG|ABS>/nameplate_print.3mf` — Bambu Studio project 3MF
  with **5 plates, 8 objects / 14 parts**, single-filament X2D profile
  (PETG or ABS, white, prime tower off); per-object overrides plate 3/20 %,
  rows 3/100 %, hub 4/100 % with material brims (PETG 5/4/6, ABS 6/5/10);
  plates 1–4 are separate groups and plate 5 duplicates all four object
  groups on one bed (`All parts (one plate)`, print either 1–4 or 5); plus
  `preview_plates.png`.
- **Font**: Hiragino Sans GB W6 via fontTools/skia-pathops (Noto Sans SC can
  be swapped in `params.FONT_CANDIDATES`). Title strokes ≥0.8 mm; name strokes
  ≥0.8 mm.
- **Deliverables in `dist/`**: `dist/<PETG|ABS>/peg_gauge.stl` (145×22×13.1;
  labels 54–72 + 68S/70S), `test_plate.stl`, `plug_hub.stl`, `plate.stl`,
  `title.stl`, `name.stl`, `nameplate_print.3mf` (5-plate single-filament
  Bambu project), `letter_placement_guide.svg`, `preview_plates.png`, seated
  STEPs and previews; `checks.py` = **427/427**.

## Measurement without calipers

No caliper measurements will be provided. Plan:

1. **Photo scaling**: user supplies photos with a known-size reference in
   frame (ruler preferred; a 35 mm-wide object was used for the current
   estimates). Take the top-down shot as square-on as possible; expect
   ±10–15 % (v5 reference estimates: plate ~46.7 × 10.5 mm, peg relaxed
   Ø ~6.0–6.4 mm, collar Ø ~6.9–7.3 mm).
2. **Physical fit gauges**: print `peg_gauge.stl` on the **same printer /
   filament / profile** used for the AB5 base — one coupon carrying **split
   barbed pegs** at Ø 5.4, 5.6, 5.8, 6.0, 6.2, 6.4, 6.6, 6.8 mm (plus a solid
   variant and a collar/key-tab variant) with an embossed 1 mm pitch ruler.
   User reports which fits snug / loose in the real Baiqi base holes; set the
   peg dims in `params.py` from the result. Repeat for peg length (through-tile
   snap) if needed.
3. **Test-print iteration**: nameplate body is the first real print; judge fit
   by feel (holds model without falling out, no forcing). Keep 0.2 mm
   clearance defaults and expose `FIT_CLEARANCE` in `params.py`.
4. **Photo scaling fallback** for anything not coverable by the gauge: trace
   the wing-slot profile from a square-on photo against the photo scale,
   cross-check with kit dimensions (~1/100 scale).

## Part 2 — Ratcheted wing support arms (v5, separate pieces)

```
      wing slot (near backpack↔wing connector)     wing slot
                   \        /                       /
                    \      /                       /
                 toothed top knuckle ×2 (tilt lock)
                       |                              |
             upper toothed segment (telescopes) -----+
                       |                              |
             lower toothed segment (pawl/extend lock)|
                       |                              |
                 foot clevis (swivel)           foot clevis
                    [ peg ]                         [ peg ]
              [ circled inner hole ]          [ circled inner hole ]
             front cloverleaf tile, flanks the central tower
```

- **Triangle**: foot A – foot B – wing contacts = triangulated truss; wing
  weight pushes the arms into compression. Same split/snap peg as the
  nameplate at each foot (foot swivels in the base hole for splay).
- **Two telescoping toothed segments per arm (locked)**: lower rail fixed to
  the foot clevis, upper rail slides in/over it; a toothed rack + pawl/click
  lock (RG adaptor / AB5 style) gives discrete length steps and tool-free
  adjustment. Print rails flat, separate pieces.
- **Rotatable**: foot clevis swivels in the base hole; a toothed tilt knuckle
  at the top sets the lean toward the wing slot (~10° detents + lock tab or
  friction screw); both arms independently adjustable for pose changes.
- **Wing top interface (v7 locked — clip around barrel)**: target is the
  **wing-root connector** at each backpack shoulder (dark-grey barrel cylinder
  on the backpack side + square tang sliding into the wing binder's
  rectangular socket; red circles in the annotated wing reference photo, clear
  in the rear close-up). The arm top is a **C-fork/saddle clip that snaps or clamps
  around the stock barrel from below**; the stock connector and wing stay
  fitted to the backpack. Saddle bears only on the barrel underside; clear the
  tang and binder lip. Retention: snap fingers (>180° arc) by default, with
  optional M3 clamp screw if ABS creep loosens it. Below the clip sits the
  **tilt knuckle** (toothed, lockable) that orients the saddle to the barrel
  axis; arm segments carry the load in compression down to the base.
- **Pieces**: foot clevis + split peg ×2, lower toothed rail ×2, upper toothed
  rail ×2, top tilt knuckle ×2, wing plug/top adapter ×2, pawl/lock tabs ×2.
  Printed flat, PETG/ABS/ASA; fixed joints glued, adjustable joints pinned
  with printed pins or M3 screws. Stock clear display arms stay in place.

## Still needed

### Reference photos still needed

1. **Wing-root connector close-up**: one sharp close-up of ONE shoulder
   connector (front and rear), with and without the wing attached if it pops
   off easily; show the square tang and the wing's rectangular socket, and
   whether any empty round/rectangular socket exists. A shot with a ruler
   (or a 35 mm-wide reference object) beside it for scale. Also a side profile from the
   base to the shoulder connector to get rise/height.
2. Optional: one top-down photo of the real Baiqi base with a 35 mm-wide
   reference object (or ruler) beside it to confirm base hole Ø and the ~60 mm circled-hole
   pitch; not blocking (gauge coupon + telescoping handle pitch).
3. Optional: close-up side view of the stock plug's peg/collar from the side
   to nail collar thickness and protrusion (currently ~7–8 mm TBC).

### Scale references (no calipers)

Ask the user to include a ruler (or known object) in each new photo. Current
photo-derived estimates needing confirmation:

- Stock plug (v5): plate ~46.7 × 10.5 mm × ~2–3 mm thick; split/snap barbed peg
  relaxed Ø ~6.0–6.4 mm, collar Ø ~6.9–7.3 mm, protrusion ~7–8 mm (TBC); key
  tab ~2.5 × 1 mm; fin ~8 × 15–18 × 1.2 mm; bar ~14 × 7 × 2–3 mm.
- Base (v5): one uniform hole type, effective Ø ~6.8–7.0 mm; circled inner
  pair on front tile, centre pitch ~60 mm (±15 %), tile height unknown.
- Wing/backpack: wing-root connector geometry (barrel Ø, tang/socket dims,
  height from base holes to connector, offset from front tile); wing/binder
  mass (~81 g from kit listing), total kit mass. Print material/machine for
  the existing black AB5 parts still unknown; final prints are ABS on Bambu
  Lab X2D so fit gauges will be printed in ABS on that machine.

### Decisions

Resolved:
1. Text layout: **two rows** — `天暴星` (title) above `白起` (name).
2. Plate may be **enlarged** beyond stock size.
3. Separate glue-on letter parts, no multi-material print.
4. Base holes: all the same type; arm feet use the **two circled inner holes
   of the front tile** (clear display arms stay in the outer holes).
5. **Two telescoping toothed segments per arm**; stock clear display arms stay
   (display only, not reinforcement).
6. Separate printed pieces (glue/pin fixed, ratchet/pin adjustable); no
   all-in-one print.
7. Arms' top ends attach at the **wing-root connectors where the wings join
   the backpack shoulders**.
8. Printer/material: **Bambu Lab X2D, ABS**; peg gauge + test parts printed in
   ABS on that machine.
9. **Wing-top attach mode (v7): (B) clip/fork around the stock dark-grey
   barrel cylinder**, providing upward support; stock connector stays fitted.

Open (defaults in parentheses — proceed unless user objects):
1. ~~Glue pockets on the plate~~ — **2026-12-26**: pockets removed per
   user; flat plate face + separate glue-on letters. **Re-resolved
   2026-12-27:** five ink pockets restored in the plate front face (0.6 mm
   deep, 0.25 mm/side clearance) for the keyed ink-only tiles; contour is an
   engraved plate groove; hidden key bosses provide one-way fitting.
2. Ratchet: toothed pawl detents tool-free (default) vs friction + thumb
   screws.
3. Two arms, one per wing (default) vs single arm + diagonal brace.
4. Clip retention: snap fingers (default) vs snap + M3 clamp screw.
5. Plate colour scheme: **single-material white print** (plate with engraved
   contour and all five keyed ink tiles use the same main filament); colours
   come from an airbrush after printing — plate and contour one base colour,
   tiles one accent colour, zero masking. **Preview renders/thumbnails show a
   gold nameplate + metallic red letters** for display only.

## Next steps

1. **PETG fit check (V1 default Ø6.8)**: the initial Ø6.4 prototype peg printed loose; V1 defaults to
   `PETG_PEG_D = 6.8` (barb Ø7.30). Print plate 4 `plug_hub` from
   `dist/PETG/nameplate_print.3mf` (or `dist/PETG/plug_hub.stl`) and test in
   the real base. If still loose, print `dist/PETG/peg_gauge.stl` (extended to
   **5.4–7.2 mm**, 10 split + solid 68S/70S; labels Ø ×10), pick the smallest
   firm split Ø, set `PETG_PEG_D` in `params.py`, and rerun
   `uv run python -m projects.motor_nuclear.baiqi.nameplate.build`.
2. **PETG test plaque**: print `dist/PETG/test_plate.stl` + `plug_hub.stl`
   in PETG (same filament/profile as PETG gauge; hub peg-up on flat
   24×2.49 mm foot + 6 mm brim) → glue hub flange to plate back (bottom edges
   flush, centred) → plug into base; confirm fit, collar seating and whether
   `PLAQUE_LEAN_DEG = 15` looks right.
3. **PETG V1 final parts**: load Bambu PETG Matte White in the X2D main nozzle
   only (leave the auxiliary nozzle unused); open
   `dist/PETG/nameplate_print.3mf` (5 plates, 8 objects / 14 parts,
   single-filament preset + brims 5/4/6 embedded; print either plates 1–4 or
   plate 5, not both) → print plate 1 base, plates 2/3 keyed ink tiles (3 + 2
   pieces), plate 4 hub (or plate 5 all at once) → paint plate (including
   engraved contour and pocket floors) one base colour and each tile one
   accent colour (primer + thin coats; keep pocket floors and tile backs
   bare) → dry → drop each tile onto its off-centre key boss in its matching
   0.6 mm ink pocket (0.25 mm/side clearance; only one orientation seats
   flush) and glue seat down (2-part epoxy or CA gel) → glue hub to plate back
   → verify in real base.
   **If the PETG version is good, do not print ABS.** Full settings and
   painting workflow in `projects/motor_nuclear/baiqi/nameplate/README.md`.
4. **ABS alternative (only if PETG is not good)**: same single-material V1
   workflow from `dist/ABS/` (Bambu ABS White main nozzle only); print gauge
   only if needed, set `ABS_PEG_D`, rebuild; open
   `dist/ABS/nameplate_print.3mf` (5 plates, single-filament preset + brims
   6/5/10 embedded; print either plates 1–4 or plate 5) → paint plate and
   keyed ink tiles separately → glue each tile onto its matching key boss.
5. Attach mode confirmed (B, clip around stock barrel). Need one close-up of
   the shoulder barrel with scale (ruler/known object) to set `BARREL_D`,
   `BARREL_LEN`, tang clearance; start modeling with parametric defaults and
   add a calibration ring gauge for the barrel Ø in PETG (or ABS if using it).
6. Build ratcheted wing arms: foot clevis + split peg (reuse the winning
   `PETG_PEG_D`/barb/split params, or `ABS_PEG_D` if printing ABS), two
   telescoping toothed segments with pawl/click lock, top tilt knuckle, barrel
   clip/saddle adapter (barrel Ø from close-up + calibration ring; re-print
   adapter once confirmed). Print final in PETG (primary; ABS only if PETG is
   not good), dry-fit across poses, load test (~3× wing mass for 24 h,
   <1 mm deflection), keep stock clear arms in place.
