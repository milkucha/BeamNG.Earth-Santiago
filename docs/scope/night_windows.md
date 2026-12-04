# Night windows

## Findings (upstream v1.10.1-beta, read from `MAIN\upstream\` and the game's West Coast USA level)

- **Emission is not tied to time of day by the material.** Stock West Coast materials carry a constant
  `emissiveFactor` / `emissiveIntensityNits` / `emissiveMap` (e.g. `highrise`: factor 1, 200 nits, in
  `levels/west_coast_usa.zip` art/shapes/buildings/main.materials.json). Props that must switch use
  `instanceEmissive` / `vertColorEmissive` or the TSStatic `nightEmissive` flag
  (`upstream/docs/research/2026-10-10-perf-and-architecture.md:55`).
- **BeamNG.Earth already solves it for its own buildings**, in Lua: `upstream/mod/beamng_earth/lua/ge/extensions/beamngEarth/nightlights.lua`.
  Materials ship dark (`emissiveFactor [0,0,0]`, `buildings.materials.json:21-26`); every `CHECK_S` (line 9) it asks
  `core_environment.getLightState().isNight` (126-132) and, for each name in `M.MATERIALS` (11-32: factor and nits), does
  `setField('emissiveFactor'/'emissiveIntensityNits')` + `flush()` + `reload()` (136-160). `M.MAPS` (54-61) names three
  emissive maps per material (`steps()`, 51-53: `base.emissive.dds`, `base_late...`, `base_dawn...`), swapped at the hours of
  `M.LATE` (62: 23:15 -> step 2, 3:00 -> step 3, 6:30 -> step 1). So emission can be tied to night, by adding our
  materials to those two tables.
- Maps: `upstream/tools/build_night_windows.py` (header 1-30, STEPS line 36) and `build_french_houses.py:21-26,130-136`.
  Each window has a level and a step at which it goes dark; later steps are subsets. Glow saturates from ~0.3 of full
  (comment near OPENINGS), so levels span 1.0 down to 0.05.
- DDS: `tools/mod_textures_dds.py:127` `*.emissive.png` -> colour, non-sRGB BC7; `STEP_SUFFIX` (line 62) gives `_late` /
  `_dawn` variants the same role. A BC4 one-channel mask does not fit: emissiveMap is read as colour (the tint is in the
  map). Pow2 sizes only.
- Ours: `scl/textures/export.py:63-71` builds the stage (no emissive); `export.py:100-111` writes sources for baseColor /
  normal / roughness only; `adapter/apply.py:66` registers `santiago.MATERIALS` (= `atlas.materials()`,
  `adapter/santiago.py:19`). Nothing of ours touches nightlights.lua yet.

## What is built

`scl/textures/night.py`: per bands sheet, three emissive PNGs at quarter size (512 x 1024 RGB; ~0.7 MB each as BC7 with
mips, so 26 sheets x 3 steps ~ 55 MB of DDS; 1.8 MB of PNG here). Windows are the glass (roughness < 0.2) of each band,
grouped into cells (grown 1 px so bars do not split a window; a strip wider than 2.6 m is cut into ~1.5 m panes). Each
cell's lit state, level and tint are hashes of (material, band, position in 0.1 m): the same in every tile and session.
Lit share by kind (`SHARE`): flats .42/.28/.14, offices .35/.10/.04, shops .80/.55/.30 (evening / from 23:15 / from 3:00);
kind from band name and sheet (`kind_of`; landmarks count as offices). Cool tint: 15 % of flats, 70 % of offices, 30 % of
shops. Light is dimmed by the curtain drawn in the colour map and is brighter toward the ceiling.

Limit: one map per sheet, so every building showing a given bay shows the same windows lit. Variety between buildings
comes from the wall's hashed first bay and the mix of bands, not from a per-building share (that would need a per-instance
multiplier; vertex colour does not drive emissive here). Wood-shuttered windows have no glass in the maps and stay dark.

## Wiring (shared code, not changed here; the snippets are untested, only `stage_fields` / `lua_entries` output was looked at)

1. `scl/textures/export.py`: in `material()` before `return`:
   `if name in ROUGH_MAP - {"bne_scl_glass"}: stage.update(night.stage_fields(vfs_dir, name))`
   (`from scl.textures import night`). In `export()` add `("emissiveMap", "emissive")` to the slot loop,
   `ROLES["emissive"] = ("BC7", "color")`, and write the `_late` / `_dawn` PNGs as `<name>{,_late,_dawn}.emissive.webp`
   sources with their manifest entries.
2. `adapter/apply.py`: after the `M.LATE = { { 23.25, 2 }, { 3, 3 }, { 6.5, 1 } }` line (anchor, once) insert
   `night.lua_entries()` (a loop setting `M.MATERIALS[name] = {'1 1 1', 150}` and
   `M.MAPS[name] = steps('scl/' .. name, '.emissive.dds')`).
3. Generate with `python -m scl.textures.night --out out/textures`.

## In game only (not verified)

Brightness (`NITS` 150 and levels 1.0 .. 0.06 are guesses from upstream's values), whether reloading 26 more materials
at dusk hitches (upstream notes material count cost frame rate in Times Square), and that the maps line up with the
colour maps (same UVs, quarter size; checked only as images).
