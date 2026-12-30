# 3d-files

Parametric 3D-print source files and generated print sets.

## Layout

```
src/printkit/                         generic, project-agnostic Python package
  geometry.py                         shapely/build123d helpers (profiles, faces, extrusion, bed placement)
  glyphs.py                           font outlines -> shapely/build123d letters
  mesh.py                             tessellation and painter-sort shading
  preview.py                          preview renders, top/pick thumbnails, plate grids
  bambu3mf.py                         Bambu Studio multi-plate project 3MF writer
  checking.py                         STL/mesh/3MF verification helpers and Checker

projects/                             one directory per subject hierarchy
  fate/
    gae_bolg/                         Fate Gae Bolg 250 mm spear print set (faithful + heroic heads)
      params.py                       dimensions, scale, detail thresholds, print settings
      source.py                       source pack + scaled print/assembly meshes + radial variant
      build.py                        STLs + Bambu 3MF + previews + painting guide
      painting_guide.py               test-fit / mask map / paint order guide image
      checks.py                       369-check geometry/detail/assembly/3MF/CLI audit
      profiles/                       X2D 0.4 mm (default) + 0.2 mm PETG Bambu presets
      source/                         pinned 1:1 triangle source pack
      dist/PETG/                      generated STLs, 3MF, previews (committed)
      README.md                       print workflow, painting and assembly notes
  motor_nuclear/
    baiqi/                            project family
      PLAN.md                         combined nameplate + wing-support plan and history
      README.md
      nameplate/                      V1 printed nameplate + test plug
        params.py                     all dimensions/materials/text
        parts/                        project-specific geometry
        build.py                      builds STLs/STEPs/3MF/previews + dist/
        checks.py                     480-check geometry/print/3MF audit
        profiles/                     Bambu Studio X2D project profiles per material
        README.md                     print workflow and settings
        dist/PETG/  dist/ABS/         generated print files (committed)
      stand/                          wing-support stand module (design pending in PLAN.md)
  tests/                              pytest suite (printkit helpers + committed outputs)
  .github/workflows/ci.yml            GitHub Actions: install with uv and run pytest
  CHANGELOG.md                        published updates, dated (design stays V1)
```

The generic `printkit` package contains no Baiqi names, dimensions, or material
presets. Project modules own their geometry, text, profiles, and checks, and
only call `printkit` for reusable plumbing.

The Baiqi nameplate design is **V1**; published updates are tracked in
`CHANGELOG.md` instead of bumping the design version. The Fate Gae Bolg
spear is a separate subject and does not affect Baiqi.

## Usage

Run from the repository root. Each project module is a package under
`projects/<subject>/<family>/<module>`:

```sh
uv sync
uv run python -m projects.motor_nuclear.baiqi.nameplate.build
uv run python -m projects.motor_nuclear.baiqi.nameplate.checks
uv run python -m projects.fate.gae_bolg.build
uv run python -m projects.fate.gae_bolg.checks
uv run pytest
```

Outputs are written to `projects/.../dist/<MATERIAL>/`.
`build.py --no-previews` skips the matplotlib previews.

`pytest` covers the generic `printkit` helpers, 3MF round-trip/determinism,
STL/geometry checks, committed nameplate outputs, and repository privacy
hygiene. The same suite runs in GitHub Actions on every push to `main` and
every pull request.

To add another model, create a sibling package such as
`projects/motor_nuclear/baiqi/stand/` with its own `params.py`, `parts/`,
`build.py`, `checks.py`, optional `profiles/`, and `dist/`; reuse `printkit`
modules instead of copying generic code.
