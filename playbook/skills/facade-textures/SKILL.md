---
name: facade-textures
description: Draw a city's façade textures (band sheets and tiles) by script from look-only references, never from photo pixels. Use when a pack needs a new building front, a redraw of an existing one, or night windows.
---

# Façade textures

Every wall texture of the pack is a Python drawing function. Photos are looked at, never pasted (`docs/decisions/004`).
Santiago's 60 sheets and about 200 bands are the worked example.

## Inputs
- A target: an archetype or landmark front to draw (what it is, era, material, floor and bay sizes).
- 10-30 look-only references per type (Mapillary CC BY-SA, Wikimedia Commons, the user's own photos).
- The pack's sheet files `packs/<id>/sheets/` and band modules `packs/<id>/code/bands/` (Santiago: `packs/scl/`).

## Rules that never bend
- Script only: numpy + Pillow, no host fonts, no photo pixel in a texture, a test or git. References live outside git
  (`data/reference/<type>/` with an `index.json`: id, author, licence, note). No façade is traced; a type is drawn from
  several references.
- Deterministic: every random choice is a hash (`noise.h01`, `var(k, ...)`, `_seed(c, ...)`), no `random`, no clock. Two runs
  must be byte-identical (`test_two_runs_are_byte_identical`).
- Walls are drawn near-white; the building's tint is the vertex colour. Glass, iron, wood and signs keep their own colours.
- Detail comes from textures, not geometry: one quad per wall floor (`docs/decisions/002`).
- A pack change touches only `packs/<id>/` (sheets and band modules). Never edit `urbiq/`.

## The model in one screen
- **Bands sheet** (`kind: bands`): 2048 x 4096 px, 8 slots of 512 px. One band = one storey: `h_m` x `w_m` metres, `bays`
  equal bays. The mesher starts a wall at a hashed bay, so every bay must be a valid start. Full rules:
  `packs/scl/sheets/README.md`.
- **Tile sheet** (`tiles*.yaml`, a `tiles:` mapping): 1024 x 1024, repeats both ways, `m` metres per repeat (roofs, paving,
  concrete, glass).
- **Band function**: `@band def <band_name>(c: Canvas, b, var)` in a module of `packs/<id>/code/bands/`. The module is
  loaded as `urbiq.textures.bands.<module>` just by existing (`pack.extend`, `urbiq/textures/bands/__init__.py`). The name is
  global: a name drawn twice fails with "drawn twice". `@band(period=2)` when the layout repeats every 2 bays (door, window).
- **Canvas** (`urbiq/textures/canvas.py`): metres, x right, z up, supersampled. `c.rect(x0,z0,x1,z1,color=,height=,rough=,mul=)`,
  `c.shape(sdf,...)` with `sd_arch`, `sd_circle`, `sd_poly`. `height` is relief out of the wall (it bakes ambient
  occlusion, shadow and the normal map). `rough` is the data map (low = glass, which the night maps read).
- **Helpers**: `bays(c, n)` gives `(k, x, w)`; `var(k, *keys)` is a hash in [0, 1) for bay k; `_seed(c, *keys)` is an int
  seed; `urbiq/textures/prims.py` has `plaster`, `window`, `surround`, `pilaster`, `moulding`, `dentils`, `railing`,
  `grille`, `roller_shutter`, `shopfront`, `sign`, `brickwork`, `streaks`. Family helpers: `old_kit.py`, `low_kit.py`,
  `apt_common.py` in `packs/scl/code/bands/`. Reuse them before writing a shape.
- Archetypes name bands (`packs/scl/archetypes/<name>.yaml`, families with `ground`, `upper`, `top`, `side` lists), so a
  band's name is a contract: do not rename one without changing its archetypes. Upper variants of one family must share
  `bays`, `w_m` and `h_m`.

## How to draw a band (walkthrough)
1. **Look.** Collect references into `data/reference/<type>/` (`tools/commons_refs.py` lists and saves Commons thumbnails, one
   request every 4 s). Check which building a photo really shows. Dashcams sit at 1.5 m with a fisheye: ground floors are
   seen well, upper floors in steep perspective; say so. If you cannot view images, write "from text and map data" and do
   not claim a visual check.
2. **Write observations** (`docs/progress/06-texture-AB-photo-references/observations.md` and `docs/progress/tex-low/observations.md`
   are the model): a numbered list of what the photos show (opening shapes, piers, plinth colour, signs, shutters, AC units,
   soot, palette) and what the current band gets wrong, with the photo ids that show each point. Palette goes to the
   archetype, not the band.
3. **Pick or add the sheet.** Prefer a new sheet of your own, `packs/<id>/sheets/<material>_<name>.yaml`: `kind: bands`,
   at most 8 bands in slot order, each `{h_m, w_m, bays, draw: "what it shows"}`. Never add to a shipped sheet that another
   agent is changing; shipped slots never move.
4. **Draw the base**: `P.plaster(c, _seed(c, "wall"), ...)` (or `brickwork`, `stone_panels`) over the whole canvas.
5. **Lay out per bay**: `for k, x, w in bays(c, b.bays):` centre `cx = x + w / 2`, draw the opening (`P.surround` first,
   because it paints a filled box, then `P.window`), then per-bay variation from `var(k, "key")` (a shutter closed, a sign
   colour, an AC unit). Variation changes colour or adds a small item, never the layout.
6. **Add the storey's own parts**: string course at z = 0, plinth on a ground band, cornice and dentils on a top band,
   pilaster strips on bay lines (`P.pilaster`), a balustrade per bay (never across the band: the equal-bay test needs the
   relief to repeat). Heights in metres: z = 0 is the storey's floor line.
7. **Weather last**: `P.streaks`, soot, a dirty foot. Colour-only so the relief still repeats.
8. **Iterate small**: `.venv\Scripts\python.exe -m urbiq.textures --out out/textures --only <material> --scale 0.25`. Previews
   are drawn only when every material's colour map is already in `--out`; otherwise add `--no-previews`. View the PNG
   (`<material>.color.png`, 8 slots from the top) beside the references and write what is still wrong.
9. **Check against the archetype**: `tools/ab_texture_sheets.py` puts current and pre-photo bands side by side;
   `urbiq/textures/preview.py` draws each archetype's three-building preview. Copy a few to `docs/progress/NN-name/`.
10. **Test and commit** (below).

Worked example: `neo_upper` and `neo_top` in `packs/scl/code/bands/neoclassic.py` (the header comment lists what the photos
showed and what the bands draw; sheet `packs/scl/sheets/bne_urbiq_scl_facade_old.yaml`).

## Commands
```
.venv\Scripts\python.exe -m urbiq.textures --out out/textures                          # full set, heavy (9-30 min): tools/heavy.py
.venv\Scripts\python.exe -m urbiq.textures --out out/textures --only <material> [<material> ...] --scale 0.25 [--no-previews]
.venv\Scripts\python.exe -m urbiq.textures --out out/textures --export out/mod_scl     # also the BeamNG export
.venv\Scripts\python.exe -m urbiq.textures.night --out out/night [--only <material>]    # night windows
.venv\Scripts\python.exe tools/ab_texture_sheets.py                                     # before / after sheets
```
`--scale` shrinks sheets (tests use 0.125); `--ss` is the supersampling (default 2). The full set is heavy: run it through
`tools/heavy.py -- <command>`, never while the user's game is open.

## Night windows
Automatic for every bands sheet with glass: `urbiq/textures/night.py` finds the glass (low roughness) of each band, groups
it into window cells and lights each cell by a hash of (material, band, place in metres), at three steps (evening, from
23:15, from 3:00), each a subset of the one before. The kind (flat, office, shop) comes from the band name (`kind_of`). So a
band needs no night code: draw glass with `P.glass` / `P.window` (low roughness) and keep curtains and shutters as
non-glass. A sheet with no windows goes in `NO_WINDOWS`. One map per sheet means every building showing a bay shows the
same lit windows. Background and wiring: `docs/scope/night_windows.md`.

## Done when
- `.venv\Scripts\python.exe -m pytest -q tests/textures packs/scl/tests/textures tests/test_assets.py tests/test_night.py`
  passes, then the whole `python -m pytest -q`. What they check:
  - every band has a drawing and `DRAW` equals the sheets' bands (`test_every_band_and_tile_has_a_drawing`,
    `test_band_registry_imports_every_module`);
  - bands repeat every bay, or every `period` bays (`test_bays_are_equal_width`): relief only, keep variation in colour;
  - sheets tile horizontally, tiles both ways, band edges are padded (4 px of the band's own edge colour);
  - two runs are byte-identical; a band drawn twice is an error;
  - every band an archetype names exists, a sheet has at most 8 bands, materials keep their shipped order (`tests/test_assets.py`);
  - night maps sit on window cells, are deterministic and nested (`tests/test_night.py`).
- A new band no archetype names changes nothing: wire it into an archetype family, or a test proves it is used
  (dead-config rule, `docs/decisions/014`).
- You looked at your own PNGs beside the references and listed what is still wrong.
- Report: sheets and bands added, which references (ids, count), what you checked by looking, what only the game shows
  (scale on the wall, mip-map look at distance, normal-map strength, night look).

## Must not
- Put photo pixels, text read off photos, or traced outlines into a texture. No lettering except where the brief is signs.
- Rename a shipped band, move a slot, or add to a sheet someone else is editing.
- Run the full set or install while the game is open or without the heavy lock.

## Status
- **Standard now:** the engine side (canvas, `@band` registry, sheet loader, tests, night maps, export) is generic and lives in
  `urbiq/textures/`.
- **Santiago-wired:** all band modules (`packs/scl/code/bands/`), their helpers (`old_kit.py`, `low_kit.py`,
  `apt_common.py`), the sheet files, palettes and the `v1_*` pre-photo sheets (`BNE_URBIQ_TEX=v1`, simple tier).
  Observations per type: `docs/progress/06-*`, `docs/progress/tex-low/`, `docs/progress/08-tex-old-families/`.
- **Gaps:** there was no tutorial before this one; reference collection per type was ad hoc (`data/reference/` is outside git,
  so a second agent cannot see what was looked at) and `tools/commons_refs.py` is landmark-oriented (Mapillary frames were
  fetched by one-off scripts, not a tool); nothing checks that a drawn band resembles its observations (judged by eye);
  the full set takes 9-30 min.
- **A second city needs:** its own `packs/<id>/sheets/`, `code/bands/` and archetype families, reusing `prims.py`; a
  reference folder per type with an index; the same tests. Regional kit (iron fronts, shutters, signs) is drawn new per city.
