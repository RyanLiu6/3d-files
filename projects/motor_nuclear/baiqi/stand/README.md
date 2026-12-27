# Baiqi wing-support stand — planned module

Status: **not yet built** — awaiting the shoulder wing-root connector close-up
and scale reference listed under “Still needed” in [`../PLAN.md`](../PLAN.md).

No `params.py` / `build.py` / `checks.py` exist yet for this module; this
directory is the intended home for the Part 2 wing-support arms:

- base feet: use the Baiqi base hole interface and split peg fit selected by
  the nameplate fit gauge (`../nameplate/params.py`, `PETG_PEG_D` /
  `ABS_PEG_D`);
- two telescoping toothed segments per arm, top tilt knuckle, and a clip/fork
  saddle around the stock wing-root barrel;
- two arms, one per wing, stock clear display arms remain.

When starting this module, create its own `params.py`, `parts/`, `build.py`,
`checks.py`, optional `profiles/`, and `dist/`, using `printkit` for generic
geometry, text, mesh, preview, Bambu 3MF, and verification plumbing. Do not
copy shared plumbing from `nameplate/`.
