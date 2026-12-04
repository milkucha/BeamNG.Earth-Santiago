> Superseded by `playbook/skills/add-place/SKILL.md`. Kept as history.

# Adding a comuna (or any place) to the area

For an AI agent. Written 2026-12-03 from how the 14 comunas were added (`git log` of `area.yaml`, `zoning.yaml`,
`neighbourhoods.yaml`, `zones_open.json`, the `pipeline/` steps: 29 Nov the area, 1 Dec the open
cells, 2 Dec the blind predictions and the neighbourhoods, 2-3 Dec the dead-config guard and the airport patch), then
used to add Pudahuel as the 15th (`docs/progress/33-pudahuel/`). Names: engine `urbiq/`, pack `packs/scl/`,
materials `bne_urbiq_scl_*`, switches `BNE_URBIQ_*`. Read `CLAUDE.md`, `docs/AGENT_BRIEF.md`, decisions 006-015 and 025
first. Where this file and the code differ, the code wins and this file gets fixed.

**What "a place" is here.** A comuna is a polygon (OSM `admin_level=8`) that joins the union in `packs/scl/area.json`.
Inside it the engine draws archetypes, zones, public space and landmarks; outside, upstream is byte-identical
(`006`). A smaller thing (an airport, a park) can instead be a landmark-only patch (`025`, `MODELER.md`). Decide which
first, and restate the scope to the user in one line before fetching anything: an "expand the area" once became 20
comunas (`docs/history/lessons.md`, "A misread scope").

## The roles
One agent can play all four, but keep the order and keep the hand-offs written down.

| Role | Question it answers | Writes | Must not look at |
|---|---|---|---|
| **Researcher** | What does open knowledge say: era of development, income, typical stock, landmarks, neighbourhoods? | the knowledge sheet, the blind predictions (`docs/zones/knowledge_predictions.md`), the neighbourhood outlines | any classifier output, any restricted data (`028`) |
| **Classifier** | Which zone type does each cell get, and which archetypes do those types draw? | `zoning.yaml` row, `neighbourhoods.yaml`, `zones_open.json`, `rules.yaml` only if a type is truly missing | any restricted source (`028`) |
| **Modeler** | Which named buildings need their own model? | `packs/scl/landmarks/*.yaml` through `MODELER.md` | |
| **Tester / QA** | Does the output match what was predicted, does every key matter, is outside unchanged? | tests, the map render, the progress entry | |

The integrator (the main session) merges, copies the gitignored files to MAIN, reruns `adapter/apply.py` and installs
when the user says so.

## The procedure

### 0. Work root, so MAIN's data is not touched
Pipeline scripts read and write under `SCL_DATA`. Make a root for the new place and copy into it only what the steps
reuse, so the cached files of the existing area stay as they are:
```
MAIN\out\<place>\data\zones\comunas.geojson           copy of MAIN\data\area\zones\comunas.geojson
MAIN\out\<place>\data\raw\overpass\zl_*               copy of MAIN\data\area\raw\overpass\zl_*  (land use, places, heritage)
MAIN\out\<place>\data\corridor\axis.geojson           copy (the buildings step projects on it; the columns are unused)
set SCL_DATA=MAIN\out\<place>\data
```
Run Python from the worktree root with MAIN's `.venv`, so `urbiq` and `packs/scl` are your copy. Overpass is slow and
busy: a fetch can take many minutes and retries by itself; do not start a second copy.

### 1. Boundary (Classifier; light, network)
```
.venv\Scripts\python.exe pipeline\zones.py add "<OSM name>"       # only that comuna is fetched; the others' stay as they were
```
Input: OSM relation, `admin_level=8`, `boundary=administrative` (ODbL). Output: the comuna added to
`$SCL_DATA\zones\comunas.geojson`. Check: the rings close (the script raises if not), area and bounds are what the
comuna is (`shapely` `.area`, `.bounds`).
Then in the worktree: add the comuna's name (as OSM names it) to `packs/scl/area.yaml` `comunas:`.
`area.json` is rebuilt in step 6.

### 2. The OSM inputs (Classifier; network, light to medium)
```
.venv\Scripts\python.exe -m pipeline.open_data --only "<Name>"       # land use, place names, heritage strips of its bounding box
```
Output: `$SCL_DATA\raw\overpass\zl_*` (new strips only; a way met in two strips is kept once when read). These are inputs,
not outputs of the classifier: the researcher reads the place names (`open_data.load_places`, the ones inside the
comuna's polygon) and the aerodrome or park outlines to anchor the neighbourhoods. A plot of the outline with the place
nodes (`docs/progress/33-pudahuel/outline.png`) is the useful view. Do not fetch or look at footprints yet.

### 3. Research and the blind predictions (Researcher; light)
Inputs: the comuna's OSM place names and outline (steps 1 and 2), general knowledge of its
urban history (Spanish and English Wikipedia read as knowledge, not copied: `012`), its neighbours' rows in
`zoning.yaml`. Write down, **before any footprint of it is fetched, classified or typed, and before any zone map is seen**:
- the comuna's `income` (1 best .. 5 inferior) and `era` (footprint-weighted median construction year) with one line of
  reason each, in the style of the existing rows;
- the predicted distributions (era, floors, material, use, as in `docs/zones/knowledge_predictions.md`) for the comuna
  and for each neighbourhood you will draw, with a confidence;
- the neighbourhoods themselves: name, comuna, `type` (an existing zone of `rules.yaml`), `era`, `floors`, `materials`,
  `use`, `ring` (a handful of lon/lat points anchored on OSM place nodes and streets you know). Draw one only where its
  character differs from the comuna's cells in a way the cells cannot see (a 1960s CORVI block in a comuna of
  self-built houses; a master-planned condominium town in a rural cell).
Output: a dated section in `docs/zones/knowledge_predictions.md` committed **before** step 4 (the footprints). That file is the blind
record: it is never edited with corrections afterwards (`011`).

### 4. Footprints and heights (Classifier; network, medium)
```
.venv\Scripts\python.exe pipeline\buildings.py --only "<Name>"     # (a script, not -m)   Overture footprints + OSM tags of its bounding box
.venv\Scripts\python.exe pipeline\open_buildings_height.py --scope area --parquet $SCL_DATA\buildings\buildings_<name>.parquet --name <name>
```
Outputs: `$SCL_DATA\buildings\buildings_<name>.parquet`,
`$SCL_DATA\open_sources\open_buildings\heights_<name>.parquet`. The Overture release is the one upstream pins
(`raw\overture\release.txt`). The heights script reads windows of Google's public GeoTIFFs over HTTPS and stops over
`--max-gb` (default 2): **ask the user before a read over 1 GB**. Check: fill rates (how many footprints have floors, height, an OSM tag), the licence lines of `pipeline/README.md` still apply (ODbL,
CC BY 4.0).

### 5. Zoning row and cells (Classifier; medium, one core)
1. `packs/scl/zoning.yaml` `open: comunas:` gets the row `<Name>: {income: x, era: yyyy}` from step 3, with the
   one-line reason above it. `types:` stays as it is: the same rows type every comuna, so the new one is consistent
   with its neighbours by construction. Reuse the existing types (`old_centre`, `pericentral`, `estates_6080`,
   `poblacion`, `tract_9010`, `suburban`, `highrise_east`, `highrise_new`, `industrial`). Add a type or a row only when
   the output shows a cell no type fits, and then to `rules.yaml` `zones:` with a mix and a test.
   A `comuna:` list in a `types:` row (the east's towers) names comunas explicitly: decide whether the new one belongs.
2. `packs/scl/neighbourhoods.yaml` gets the areas of step 3, listed **before** any bigger polygon that holds them
   (the first polygon holding a point wins; `test_no_area_is_hidden_by_an_earlier_one`).
3. Cells:
```
.venv\Scripts\python.exe -m pipeline.zoning open --only "<Name>" --png         # needs the files of steps 2 and 4
```
It types the comuna's 250 m cells and **replaces only its features** in `packs/scl/zones_open.json`; every other
comuna's features are kept as they are. The partition into comunas still uses the whole area's boundaries.
4. `heritage_osm.json`: `python -m pipeline.runtime heritage_osm` with `SCL_DATA` set to a root that holds every
   `zl_heritage_*` strip (the old and the new ones; the copy in step 0 plus the new fetch).
5. `open_heights.json`: `.venv\Scripts\python.exe -m pipeline.runtime open_heights_add <buildings_<name>.parquet>
   <heights_<name>.parquet>` adds the comuna's records and keeps the others untouched.
6. Per-comuna keys elsewhere (grep the old comunas' names): `packs/scl/space/trees.yaml` `mix:` (street trees; a
   neighbour's row by reference is enough), the `comuna:` lists in `rules.yaml` (new towers, `torre_residencial`
   looks), `urbiq/upkeep` rows. Public space (`packs/scl/space/`, parks, paving), shop signs and supermarkets come from
   their own pipeline steps (`pipeline/space_*.py`, `shop_names.py`, `supermarkets.py`) over the area; run them for the
   new comuna only if the user wants those layers there, and say in the report which layers the comuna has not got.

### 6. Area file and the patches (Classifier)
```
.venv\Scripts\python.exe -m pipeline.runtime area_json            # SCL_DATA = the root of step 0, comunas.geojson with every comuna
```
Writes `packs/scl/area.json`. Check: the old outline is inside the new one and nothing was removed. If a landmark-only
patch (`area_landmark_only.json`) now lies inside the area or partly beyond it, decide what is still needed and write
the outcome into its decision (`025`).

### 7. Landmarks (Modeler; optional, per `MODELER.md`)
A comuna needs none to be drawn. List the named buildings the user would recognise (OSM `name` + `heritage`/`tourism`/
big `building`), get the user's yes on the list, then one landmark per `MODELER.md` (9 steps; its tests and renders).
Nothing here changes `urbiq.area.in_area`.

### 8. Test and score (Tester / QA)
- **Stock byte-identity outside the area**: `.venv\Scripts\python.exe tools\check.py` (needs the patched upstream in
  MAIN: run it there after the install is rebuilt, not from a worktree). In the worktree: `tests/test_area.py` has
  points outside (Maipú) and inside (each comuna); add the new comuna's centre as an inside point and a point beyond
  its far edge as an outside point.
- **Old outline kept**: every point of the old `area.json` is still inside the new one; every `zones_open.json` feature
  of the other comunas is unchanged (compare with `git show HEAD:...`).
- **Dead config**: `tests/test_dead_config.py` and `tests/test_neighbourhoods.py` read the new row and areas; a key that
  changes nothing fails there. A new comuna in `zoning.yaml` gets a test that moves its `era` and sees its cells' type
  change.
- **Score the output against the blind predictions**: `.venv\Scripts\python.exe tools\score_place.py --parquet
  $SCL_DATA\buildings\buildings_<name>.parquet --comuna "<Name>" --out out\<place>\score.json` classifies the comuna's
  footprints with the open setup (`BNE_URBIQ_OPEN=on`) and prints archetype shares and the era / floors / material / use
  bins for the comuna, each of its neighbourhoods and each zone type; set them beside the predictions in a table. Say where
  they differ and why; do not edit the predictions and do not tune the row to the output (`011`): name the lever and leave
  the decision to the user. About 2 minutes for 40,000 footprints: through `tools/heavy.py`, or run directly when the user
  has said the RAM reserve may be ignored (`024`).
- **Render**: `tools/classify_area_map.py --parquet <buildings_<name>.parquet> --out out\<place>\map` (needs
  `BNE_URBIQ_OPEN=on`; dominant archetype per cell, `zones.png`, `stats.md`), plus a map with the outline and the
  neighbourhoods drawn over it. Copy them to `docs/progress/NN-<place>/` with a README and a line in
  `docs/progress/README.md`.
- The full suites: `.venv\Scripts\python.exe -m pytest -q`.

### 9. Hand over
Say what was verified by tests and renders, and what only the game can show (the look of the new edge, tile time,
trees and paving where the public-space layers are missing). Say which gitignored or MAIN-only files must be copied
into MAIN: `data\area\zones\comunas.geojson` (the 15 outlines), and the new `zl_*` strips if a later run is wanted. Rerun
`adapter/apply.py` after the merge, then `tools/check.py`, then install only when the user asks, with the game closed.

## What was learnt doing it
- Adding by name (`--only`) keeps every other comuna's cached data and zone features untouched; regenerating the
  whole area would also have moved the 250 m grid and re-read edited OSM boundaries.
- The grid of cells does not need to align between comunas: each cell is cut at its comuna's border.
- A comuna's footprint table is its own parquet; the area's `buildings.parquet` is not rebuilt.
- Rural and airport land gives sparse cells (fewer than `min_buildings`): they take their neighbours' type, or no zone
  (`rules.yaml default_zone`).
- OSM and Overpass are slow and sometimes at capacity: a boundary fetch took 20 minutes of retries; the script retries by
  itself, and the strips already cached are never asked again.
- A comuna whose built-up part is a small pocket (Pudahuel: 3 by 4.5 km in 198 km2) gets most of its cells from sparse
  rural footprints; what those take is decided by the comuna's `era` and `income` against the `types` rows. Check which
  zone the cells outside the neighbourhoods got before trusting the comuna row (Pudahuel: `tract_9010`, because its blind
  era is past the rule's 1985).
- A landmark-only patch (`025`) is for places outside every comuna: when the place joins the area, the patch can go.
