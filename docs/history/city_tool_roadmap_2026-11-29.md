# Roadmap: from today's code to engine + packs

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register), the private overlay (`data/local/`, `known.json`, `zones.json`, `heritage.json`), the `cadastre` setup and the SII codes were dropped and removed (`docs/decisions/028-no-restricted-sources.md`). Everything below that mentions them is the plan as it was written; nothing of it is to be built.

> Superseded on 2026-12-03 by `docs/ARCHITECTURE.md` ("Target") and `docs/release/split_proposal.md`, where the steps
> that still hold were folded in. `packs/santiago/`, "neutral engine names" and "leave `bne_scl_` for Santiago" are
> replaced by the naming decision (`docs/decisions/023-naming.md`). Kept as history.

Ordered. Size: S under half a day, M about a day, L several days (agent time, with review). Risk is for breaking
Santiago's output or the stock-digest guarantee. Each step keeps `tools/check.py` green and Santiago's built tiles
unchanged (compare tile hashes before and after). Do not start while other agents are editing area and zone code
(STATUS #5 is the same work as step 2).

| # | Step | Size | Risk | Depends |
|---|---|---|---|---|
| 1 | Pack path parameter | S | low | |
| 2 | Area as a polygon, zones as polygons | M | medium | 1 |
| 3 | Move Santiago content into `packs/santiago/` | M | medium | 1, 2 |
| 4 | Cadastre adapter interface | M | low | 3 |
| 5 | Pipeline from the area and pack data | M | medium | 2, 3 |
| 6 | Façade library: generators and presets | L | medium | 3 |
| 7 | Neutral engine names and adapter | S | medium | 3 |
| 8 | Pack validator, tile lint, check with test point | M | low | 3 |
| 9 | Upstream "regional module" hook proposal | M | medium (external) | 7 |
| 10 | Playbook as skills, second city as a test | L | low | 1-8 |

## 1. Pack path parameter (S, low)
`scl/atlas.py` `ASSETS` and every `ASSETS / "..."` read (`classify.py`, `corridor.py`, `known.py`, `supermarkets.py`,
`frontwall.py`, `landmarks`) take a root from an `SCL_PACK` environment variable or an argument, defaulting to
`scl/assets`. No file moves. Test: all tests pass with the default.

## 2. Area and zones as polygons (M, medium)
- `scl/corridor.py` becomes `scl/area.py`: `contains(lat, lon)`, `zone_at(lat, lon)`, optional `avenue_distance`.
  Keep `Corridor` as one way to build an area (axis + buffer) for corridor packs.
- `scl/classify.py`: replace `zone_at(chainage, refs)` and the `chainage`/`offset` arguments. Chainage and offset
  stay as optional hints (the `avenue_m` rule needs distance to a main street).
- `adapter/santiago.py` `in_corridor` calls `area.contains`.
- `pipeline/corridor.py` (axis from named roads) produces `area.geojson` and `zones.geojson` from the same chainage
  intervals, so Santiago's zones are the old intervals cut by perpendicular lines.
- Risk: zone boundaries shift by metres, so buildings near them can change archetype. Accept a small diff and list it;
  or cut exactly with the old chainage test for Santiago and compare.
- Test: classification of all corridor buildings before and after; a diff report.

## 3. Santiago into `packs/santiago/` (M, medium)
Move the files of INVENTORY "pack" to the layout of PACK_FORMAT. Git moves only. Imports of `scl.landmarks.pieces_*`
become pack-relative: add a pack loader that imports `pieces_*.py` from the pack. `config.yaml` `corridor` goes to
`pack.yaml`. Update the docs and the commands in `CLAUDE.md`. Risk: path breaks in tools and tests, and the texture
export's file list in `adapter/apply.py`. Test: texture export hash equals the old one.

## 4. Cadastre adapter interface (M, low)
Wrap `pipeline/sii.py` and `exposure.py` behind `fetch` and `facts` (PACK_FORMAT). `pipeline/runtime.py` calls the
adapters listed in `data.yaml` in `facts_order` and writes `known.json`. Keep `sii.py` as it is inside. Add a
fixture-based test (synthetic rows) for the interface. Private flag enforced: the pack validator rejects derived
files from a private adapter.

## 5. Pipeline from the area (M, medium)
`pipeline/common.py`: compute the UTM zone from the area, remove `PAJARITOS`, `LOS_DOMINICOS`. `buildings.py`,
`landmarks.py`, `shop_names.py`, `supermarkets.py`: bbox from `area.geojson`; landmark names, chain regexes and
supermarket lists from the pack (`data.yaml`, `chains.yaml`). `zones.py`: admin level and heritage source from
`data.yaml`. Risk: Overpass and Overture behaviour for a new region; first run on a second city will find gaps.

## 6. Façade library (L, medium)
Today the 27 sheets are drawn by Santiago-specific modules with constants inside. Plan:
1. **Pick the generic six**: glass tower, brutalist slab, mid-rise flats, social block, low commercial, galpón (the
   `apt_*`, `commerce`, `industrial`, `low_*` bands).
2. **Parameterise**: each band function takes a params dict: bay width, floor height, window width and height,
   sill, balcony type and share, material, palette, shutters, AC and cable density, weathering strength, ground-floor
   shop share. Defaults equal Santiago's present values, so Santiago renders the same (hash test).
3. **Presets**: `scl/library/presets/<region>.yaml`, each a set of archetype and family definitions plus palettes.
   First two: `latin_american` (from Santiago's generic ones) and one other region, drawn from references
   (Mediterranean or Northern European).
4. **Test render per preset**: one street-level contact sheet in `docs/progress/`. Library tests: every preset loads,
   every param has a range, same params give the same pixels.
5. **Generators for old types** (plaster row, neoclassic, rowhouse) only after the six work; their Santiago versions
   stay in the pack.
Risk: parameterising can change pixels. Gate: byte-equal sheet export for Santiago with default params. No photo
pixels in the library. Licence: library files are ours; presets cite no photo.

## 7. Neutral engine names and adapter (S, medium)
Rename `adapter/santiago.py` to `adapter/city.py`, module name `bne_city`, Lua `cityAssets.lua`, prefix `bne_scl_` to
`bne_city_` only if needed (prefix is in material names inside textures and Lua: changing it touches many files;
leave it as `bne_scl_` for Santiago and use `bne_<pack id>_` for new packs). Env switch stays `BNE_SCL` plus a
`BNE_CITY` alias. Risk: the patch text in `apply.py` is matched exactly, and the installed mod folders must be
cleaned on reinstall.

## 8. Validator, tile lint, test point (M, low)
- `tools/validate_pack.py` (the five checks of PACK_FORMAT).
- `tools/tile_lint.py`: per tile triangles, time, materials, area containment, landmarks.
- `tools/check.py` reads `test_point` and the stock digest from the pack and also compares one tile outside the area
  with the module on.

## 9. Upstream regional-module hook (M, external risk)
Today the patch edits `server/buildings.py` at six sites (stamp, plan call, landmark hook, `doors()` gap, fence
give-way, far landmarks), plus public-space hooks (`surface.py`, `vegetation.py`) and `roads.lua`, `trees.lua`,
`nightlights.lua`. For a shared tool the aim is that packs plug in without patching. Proposal to BeamNG.Earth:
1. A `server/regions/` folder; a module there may define `applies(lat, lon, attrs) -> bool`, `adapt(spec, attrs, lat, lon)`,
   `draw(...)`, `collision(...)`, and optionally `ground(tile)`, `trees(tile)`, `kit(tile)`, `materials()`.
2. Upstream calls `regions.adapt()` at the end of `plan()`, `regions.draw()` in `build()` and `collision_mesh()`,
   one `landmark_of` hook, one `doors()` hook, a ground and a vegetation hook. Default: no regions, byte-identical
   output (digest test in upstream's CI).
3. Region assets (textures, materials, Lua) declared in a manifest; upstream's exporter merges them.
4. A region may not change anything outside its own `applies`.
Steps: (a) shrink our patch to exactly these hooks first, keep it working on the pinned tag; (b) write the proposal
as an issue with the diff against the pinned tag; (c) ask the maintainer before a pull request; (d) until accepted,
our `apply.py` is the shim. Risk: upstream may decline or change the shape; upstream releases keep moving.
Items that are not city-specific (signs, night windows, front walls) could be offered as their own pull requests.

## 10. Playbook as skills, and a second city (L, low)
Turn `PLAYBOOK.md` into prompt files or skills with the check tools. Run it on a second, easy city (simple tier) as
the real test; log time and tokens there to replace the guesses in the playbook. Choose a city that has OSM
buildings with floors or heights, so the simple tier shows a difference from stock.

## Not in this roadmap
Landmark refinement, game-side bug fixes from the first drive, and Santiago's own features: they continue in
`docs/STATUS.md`. A GUI, a tool for non-programmers, and a library of ready photo textures are out of scope (photos
are look-only, so no photo library can exist).
