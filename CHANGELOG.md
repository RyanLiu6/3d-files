# Changelog

All notable published updates are recorded here.

The Baiqi nameplate design remains **V1** across updates; this file tracks
what changed and when. Add a new dated entry when changes are published.

## [V1] — 2026-12-27 (keyed ink-only tiles + contour on plate)

### Changed

- **Contour moved from the tile onto the plate:** five engraved contour loops
  (3 title + 2 name) at 0.9 mm offset, 0.4 mm wide × 0.4 mm deep, painted with
  the plate. Tiles are now **ink-only silhouettes** (0.6 mm hidden seat/glue
  base + 0.8 mm visible relief = 1.4 mm total) with no halo; painting plate
  and tiles separately needs **zero masking**.
- **Counters are open through-holes** in the tiles: `天暴星` keeps 7, `白起`
  keeps 2. In the plate, `白` keeps two flush counter islands; the small title
  counters open to the 0.6 mm-deep pocket floor (no sub-nozzle islands).
- **Keyed one-way fit:** each pocket has a hidden Ø0.8 × 0.4 mm boss; each
  tile back has a Ø1.2 × 0.6 mm blind hole at an off-centre solid-ink point
  (≥0.85 mm wall, 0.2 mm radial clearance). Flipped or rotated tiles sit
  0.4 mm high and cannot seat flush. `起` (`走` + `己`) joins via a hidden
  0.4 mm bottom bridge.
- **Plate pockets:** five 0.6 mm deep ink pockets (0.25 mm/side clearance,
  min wall 2.42 mm); letters stand 0.4 mm proud of the 0.4 mm rim. Seated
  tile/plate/hub interference is zero. Supports remain off; the only tile
  overhang is the internal 1.2 mm key-hole roof bridge (3 layers above the
  bed), no 55–85° faces.
- `title.stl` / `name.stl` are now 52.42 × 15.0 × 1.4 mm and 33.31 × 15.02 ×
  1.4 mm multi-solid compounds (3 / 2 ink tiles). 3MF still has 5 plates,
  8 objects / 14 parts, single-filament X2D profiles; placement guide and
  previews show pockets, grooves, key bosses and hidden key holes.
- Airbrush workflow simplified: spray plate + engraved contour one base
  colour, spray each tile one accent colour with its back protected, then
  glue onto the key boss. No masking.

### Checks / tests

- `checks.py` **456/456**: ink-silhouette equality, 起 bridge, five pocket
  clearances/islands, five contour bands and margins, hidden key placement
  and off-centre checks, plate/tile solid+air probes for pockets/grooves/
  bosses/through-counters/key roofs, support-off aggregate overhang audit,
  0.42 mm line-width legibility, multipart 3MF mesh/volume/relative layout,
  single-filament profiles.
- `pytest`: 38 passed (multi-part 3MF object/part names, STL extents,
  counter/key-hole ray probes, welded indexed 3MF meshes, single-material
  profile).
 - **3MF repair-prompt fix:** welded coincident tessellation vertices before
   writing 3MF indices (`printkit.mesh.tessellate`), eliminating spurious
   open edges/parts in Bambu Studio. Bambu Studio CLI `--info` now reports
   `manifold = yes` with plate/title/name part counts 1/3/2, and all five
   plates slice with `warning_message: ""`.
- **Paint colorway renders:** added `preview_gold_plate_red_letters.png` and
   `preview_red_plate_gold_letters.png` (both materials); `preview_nameplate.png`
   remains the gold/red primary.
- **Gap audit:** explicit vertical stack check — pocket floor flush with tile
   seat (0.0000 mm), key clearance 0.20 mm vertical / 0.20 mm radial, key-hole
   roof 0.80 mm, hidden 起 bridge recessed 0.20 mm; all five 3MF plates slice
   in Bambu Studio with `warning_message: ""`.

## [V1] — 2026-12-27 (contour backing tiles + matching contour slots — superseded)

### Changed

- Replaced rectangular row tiles and two rectangular plate recesses with
  **contour backing tiles + contour plate slots**: each connected glyph
  contour is buffered outward by **0.8 mm** (`TILE_BORDER`, round joins,
  interior rings filled) to form a solid halo, with 0.6 mm backing + 0.8 mm
  letter relief = 1.4 mm total. Title `天暴星` gives **3** contour tiles;
  name `白起` gives **2** (`白` + one merged `起`; `走`+`己` merge at 0.8 mm).
- Plate front face now has **five 0.6 mm deep contour slots** (tile outline +
  0.25 mm per-side clearance); backing top stays flush with the plate face
  and letters stand 0.4 mm proud of the 0.4 mm rim. Minimum slot wall is
  0.824 mm; slots stay ≥1.04 mm inside the rim panel. Counter recesses stay
  blind down to the solid backing.
- `title.stl` / `name.stl` remain 54.0 × 16.6 × 1.4 mm and 34.9 × 16.6 ×
  1.4 mm footprints but are now multi-solid compounds (3 title solids / 2
  name solids). 3MF still has 8 objects, now **14 parts** (`title_tile` =
  3 parts, `name_tile` = 2 parts; duplicated on plate 5); single-filament
  X2D profiles unchanged.
- Airbrush/assembly workflow updated for contour halos and matching slots:
  paint the five tiles and plate separately (one colour per tile or
  mask/hand-brush raised letters), then glue each flat tile backing into its
  contour slot with 2-part epoxy or CA gel.

### Checks / tests

- `checks.py` **414/414**: contour halo symmetric diff, 3/2 piece counts,
  five slot clearances/depth/separations/rim margins, halo and blind-counter
  solid probes, multipart 3MF mesh/volume + relative-layout checks,
  support-off and aggregate overhang audit, 0.42 mm line-width legibility,
  single-filament profiles.
- `pytest`: 37 passed (multi-part 3MF object/part names, STL extents and
  blind-counter ray probes, single-material profile).

## [V1] — 2026-12-27 (permanent rectangular backing tiles — superseded)

### Changed

- Replaced the gate-connected breakaway frames with **permanent monolithic
  letter tiles**: each row is one same-material solid = 0.6 mm backing plate
  + 0.8 mm letter relief (1.4 mm total) with an **0.8 mm border** around the
  ink. No gates, nubs, loose letters, or separate `起` bridge; the backing
  keeps every glyph and both `起` islands one piece.
- Plate front face now has two **0.6 mm deep rounded-rectangle tile
  recesses** with 0.25 mm per-side clearance. Backing thickness equals recess
  depth, so the backing top is flush with the plate face and letters stand
  0.8 mm above it (0.4 mm proud of the 0.4 mm rim). Counters are blind 0.8 mm
  recesses down to the backing.
- `title.stl` (54.0 × 16.6 × 1.4 mm) and `name.stl` (34.9 × 16.6 × 1.4 mm)
  are now the full tiles; 3MF plates/objects renamed `Title tile` /
  `title_tile` and `Name tile` / `name_tile`.
- Airbrush/assembly workflow updated: paint plate and tiles separately
  (border flush with plate face; two-tone by masking the flat backing or
  hand-brushing the raised letters), then glue the tile backing into the
  recess with 2-part epoxy or CA gel.

### Checks / tests

- `checks.py` **343/343**: tile solids, backing border, recess clearance and
  depth, plate wall/rim margins, blind-counter probes, tile/plate/hub
  interference, single-filament 3MF.
- `pytest`: 37 passed (tile extents, object names, STL blind-counter ray
  probes, single-material profile).

## [V1] — 2026-12-27 (single-material breakaway frames)

### Fixed

- Replaced the sacrificial PLA letter carriers with **same-material
  breakaway frames**: each row is one connected solid (letters + open 1.8 mm
  runner ring + six 0.8 mm gates, two per glyph piece) printed in the main
  filament. The prior PETG-on-PLA carrier print produced spaghetti because
  PETG does not bond to PLA; the design now uses no PLA and no auxiliary
  nozzle.

### Changed

- 3MF projects are **single-filament** (PETG or ABS only), prime tower off,
  no multi-filament plate maps; 8 objects / 8 parts (was 18 parts). Carrier
  STLs (`title_carrier.stl`, `name_carrier.stl`) removed from both material
  folders.
- `title.stl` / `name.stl` now include their breakaway frame (58.4 × 21.0 and
  39.3 × 21.0 × 1.2 mm); seated letters after cutting gates are unchanged.
- Added **airbrush workflow** to the nameplate README: PETG/ABS surface prep
  and adhesion promoter, thin coat spraying on the frame, gate clipping,
  bare-plastic glue zones, epoxy/CA glue-up, optional clear coat.
- Checks updated to 349/349; pytest updated for single-filament 3MF and
  combined letters+frame STLs.

## [V1] — 2026-12-27

### Added

- First published V1 Baiqi nameplate and test plug: 60 × 40 mm plaque with
  0.4 mm registration pockets, separate 1.2 mm glue-on letters on sacrificial
  0.4 mm PLA carriers, split plug, peg gauge, and test plate.
- Bambu Studio X2D project 3MFs for PETG (primary) and ABS (alternative):
  5 plates (four separate parts plates + one all-parts plate), 8 objects /
  18 parts, two filaments mapped to main and auxiliary nozzles. The two `起`
  islands are joined by a hidden bottom-layer bridge so `起` stays one piece.
- Reusable `printkit` package plus the `projects/motor_nuclear/baiqi/nameplate`
  module, pytest suite, and GitHub Actions CI.
- White-on-white print design; preview renders and embedded plate thumbnails
  use a gold nameplate and metallic-red letters for display only.
- Private reference photos excluded and docs sanitized of local paths/photo
  filenames.
