---
name: add-place
description: Add a district (comuna), an airport or another place to a city pack's area without touching what is already there. Use when asked to expand the area, add a comuna, or give a place outside the area its landmarks.
---

# add-place

A place joins the area in one of three ways. Decide which first, and restate the scope to the user in one line before
fetching anything: an "expand the area" once became 20 comunas (`docs/history/lessons.md`, "A misread scope").
Santiago added 14 comunas, then Pudahuel as the 15th (`docs/progress/33-pudahuel/`); the airport was a patch first
(`docs/decisions/025`). Where this file and the code differ, the code wins. Background: decisions 006, 010, 014, 025,
027, 028.

| The place is | Do | Skill |
|---|---|---|
| a whole district (OSM `admin_level=8` in Chile) | join the area union: steps 0-9 below | this one |
| small, outside every district (airport, stadium, campus) | a landmark-only patch (step 6), then models | this one + `landmarks` |
| one named building inside the area | a landmark, nothing else | `landmarks` |

Inside a district the engine draws archetypes, zones, public space and landmarks; outside, upstream is byte-identical
(`006`). A landmark-only patch widens only `urbiq.area.landmark_allowed`; `in_area` is unchanged.

## Inputs
The place name (as OSM names it), the pack (`packs/<id>/`), the user's yes to the scope, and the layers wanted (zones
only, or also public space, signs, supermarkets).

## Roles
One agent can play all of them; keep the order and write the hand-offs down.

| Role | Question | Writes | Must not look at |
|---|---|---|---|
| researcher | What does open knowledge say: era, income, typical stock, neighbourhoods? | the district sheet, the neighbourhood outlines | |
| zones-and-rules | Which zone type does each cell get, which archetypes do those types draw? | `area.yaml` row, `zoning.yaml` row, `neighbourhoods.yaml`, `zones_open.json`; `rules.yaml` only if a type is truly missing | |
| modeler | Which named buildings need their own model? | `landmarks/` through the `landmarks` skill | |
| qa-tester | Does the mix check pass, does every key matter, is outside unchanged? | tests, mix check, progress entry | |

The orchestrator merges, copies the gitignored files to the main checkout, reruns `adapter/apply.py`, and installs only
when the user says so, with the game closed.

## Steps

### 0. Work root, so existing data is not touched
Pipeline scripts read and write under `SCL_DATA`. Make a root for the new place and copy into it only what the steps
reuse:
```
<main>\out\<place>\data\zones\comunas.geojson           copy of <main>\data\area\zones\comunas.geojson
<main>\out\<place>\data\raw\overpass\zl_*               copy of <main>\data\area\raw\overpass\zl_*  (land use, places, heritage)
<main>\out\<place>\data\corridor\axis.geojson           copy (the buildings step projects on it; the columns are unused)
set SCL_DATA=<main>\out\<place>\data
```

### 1. Boundary (zones-and-rules)
`data-fetch` step 1 with `pipeline\zones.py add "<OSM name>"`: only that district is fetched. Then add it to
`packs/<id>/area.yaml` `comunas:` in the format of the rows already there. `area.json` is rebuilt in step 6.

### 2. OSM inputs (zones-and-rules)
`data-fetch` step 2 with `--only "<Name>"` (new strips only). The researcher reads the place names inside the polygon
(`open_data.load_places`) and plots them over the outline (`docs/progress/33-pudahuel/outline.png`). Do not fetch or
look at footprints yet.

### 3. District sheet and neighbourhoods (researcher)
`zones-and-rules` method steps 1-2 for this district: `income` and `era` with a reason each, and the neighbourhood rings.

### 4. Footprints and heights (zones-and-rules)
`data-fetch` steps 3-4 with `buildings.py --only "<Name>"` and `open_buildings_height.py --scope area --parquet
$SCL_DATA\buildings\buildings_<name>.parquet --name <name>`. Ask the user before a read over 1 GB. Note the fill rates.

### 5. Zoning row, cells and run-time files (zones-and-rules)
1. `zoning.yaml` `open: comunas:` gets `<Name>: {income: x, era: yyyy}` from step 3, with the one-line reason above it.
   Reuse the existing `types:`; a `comuna:` list in a `types:` row names districts explicitly: decide whether the new
   one belongs. A new type only when the output shows a cell no type fits (then `rules.yaml` `zones:`, with a test).
2. `neighbourhoods.yaml` gets the areas of step 3, **before** any bigger polygon that holds them.
3. Cells: `zones-and-rules` method step 3 with `--only "<Name>"`; it replaces only that district's features in
   `zones_open.json`.
4. `python -m pipeline.runtime heritage_osm` (with `SCL_DATA` at a root holding every `zl_heritage_*` strip) and
   `python -m pipeline.runtime open_heights_add <buildings_<name>.parquet> <heights_<name>.parquet>` (adds the
   district, keeps the others).
5. Per-district keys elsewhere (grep an old district's name in `packs/<id>/`): `space/trees.yaml` `mix:` (a
   neighbour's row by reference, `Pudahuel: *west`, is enough); the `comuna:` lists in `rules.yaml` (towers, look
   rows). Public space, signs and supermarkets have their own steps over the area (`public-space`, `commerce`): run them
   only if the user wants those layers, and say which layers the district has not got.

### 6. Area file and patches
`python -m pipeline.runtime area_json` (with `SCL_DATA` at the root of step 0, whose `comunas.geojson` holds every
district) writes `packs/<id>/area.json`. The old outline must lie inside the new one. If a landmark-only patch now lies
inside the area, decide whether it is still needed and record it in its decision (`025`, `027`). A patch for a place
outside every district: `python tools\landmark_area.py --id <id> --relation <osm id>` (or `--way`), listed under
`landmark_only:` in `area.yaml`, with the user's yes.

### 7. Landmarks (modeler; optional)
A district needs none. List the named buildings the user would recognise, get the user's yes on the list, then one
landmark each through `landmarks`.

### 8. Test and score (qa-tester)
- Stock identical outside: `tests/test_area.py` gets the new district's centre as inside and a point beyond its far
  edge as outside (`tests/test_pudahuel.py` is the template); `tools/check.py` runs in the main checkout after the
  patch is rebuilt.
- Old outline kept: every point of the old `area.json` is inside the new one; the other districts' features of
  `zones_open.json` are unchanged (compare with `git show HEAD:...`).
- Dead config: the new row gets a test that moves its `era` and sees its cells' type change (`zones-and-rules`,
  "How rules are proven to change output").
- Run the mix check on this district: `zones-and-rules` method step 5 (`tools/check_mixes.py --comuna "<Name>"`) and, if
  it fails, "When the check fails".
- The full suite: `python -m pytest -q`.

### 9. Hand over
What was verified by tests and renders; what only the game shows (the new edge, tile time, missing layers); which
gitignored files the main checkout needs (`data\area\zones\comunas.geojson` with all outlines, the new `zl_*` strips).
Rerun `adapter/apply.py` after the merge, then `tools/check.py`; install only when the user asks.

## Done when
- The scope line was agreed; the old outline and the other
  districts' zone features are unchanged; the new row and areas change the output (tests); stock outside is identical;
  the mix check passes or its failures are allowed with a reason; the whole suite passes; a progress entry
  exists.
- The report lists layers present and missing, what was verified, what only the game shows, and what the user decides.

## Must not
- Regenerate the whole area (it moves the 250 m grid and re-reads edited boundaries); always add by name (`--only`).
- Tune a row to the output, or allow a mix-check failure without a reason.
- Move `in_area` for a patch, or add a patch for a place inside a district.
- Download over 1 GB without asking; install with the game open; push; use a source that is not open data.

## Status
- **Standard now:** the roles and the order (research, district sheet, footprints, cells, mix check); the incremental
  commands (`zones.py add`, `open_data --only`, `buildings.py --only`, `zoning open --only`, `runtime area_json`,
  `open_heights_add`, `check_mixes.py`).
- **Santiago-wired:** the work-root layout under `data\area`, `area.yaml` `comunas:` (Chile's admin level 8), the
  `zoning.yaml` types and `income`/`era` rows, `rules.yaml` comuna lists, `trees.yaml` mix rows, the 250 m grid; the
  pipeline scripts and `tools/check_mixes.py` read `packs/scl` only.
- **Open:** no validator lists every per-district key yet (step 5.5 is a grep); Pudahuel's public-space, signs and
  supermarket layers were not run.
- **A second city needs:** the area file first (`pack-format`), its own work-root convention, zoning types for the
  city, and the OSM admin level of its districts. Lessons: `references/lessons.md`.
