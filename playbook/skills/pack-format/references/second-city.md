# Second-city checklist: where the engine is still wired to Santiago

Collected from the `## Status` sections of the skills (3 Dec 2026). Each item is an engine task (`urbiq/`, `adapter/`,
`pipeline/`, `tools/`), not pack work: a pack cannot fix it from `packs/<id>/`. In order of what blocks a second city
first. Tick an item only when a test proves a second pack id works.

## 1. One pack id everywhere (blocks everything)
- [ ] `urbiq/pack.py`: `ID = "scl"`, `root()` is `packs/scl`. Read the id from config or an env var.
- [ ] `pipeline/area.py` `AREA_YAML`, `pipeline/zoning.py` and `pipeline/runtime.py` `ASSETS`: `packs/scl`. A `--pack`
  argument (or the same env var) in every pipeline script; drop the bare-name imports through `sys.path`.
- [ ] `tools/check_mixes.py`, `tools/render/landmark_scene.py`: no `--pack`.
- [ ] `adapter/apply.py` copies `packs/scl` to the server; `tools/play.py`, `tools/check.py` and `tools/release.py`
  assume it (zip name, file lists).
- [ ] Tests read the one pack through `ASSETS`; per-pack tests live in `packs/scl/tests/`.

## 1b. Packs hold data and offline scripts only (user, 3 Dec)
- [ ] Move the landmark piece functions out of `packs/scl/code/landmarks/` into an engine piece library (towers,
  roofs, stairs, arches; ported to Rust like the building mesher). Pack landmark YAML only names pieces, positions and
  sizes; a truly one-off shape ships as a finished mesh file. Offline scripts (band drawing, kit builders) may stay in
  the pack; nothing in a pack runs in the game.

## 2. Names and materials
- [ ] `urbiq/atlas.py` `SHIPPED`: 13 `bne_urbiq_scl_*` names in a fixed order. Per-pack material prefix.
- [ ] `urbiq/design.py`: `ARCHETYPES_DIR` and the error text name `packs/scl/sheets/`.
- [ ] Installed module names `sclspace.py`, `sclmetro.py`, `sclbridges.py`, `santiagoAssets.lua`, and
  `adapter/santiago.py` itself: neutral names.
- [ ] `adapter/space.py` `TREE_GROUPS`: Santiago's five groups hard-coded (append-only index); let the pack declare
  its groups (`docs/ARCHITECTURE.md` "Target" step 4).

## 3. Geography
- [ ] `pipeline/geo.py`, `pipeline/common.py` `METRIC_CRS = "EPSG:32719"`: derive the UTM zone from the area centroid.
- [ ] `pipeline/open_buildings_tiles.py` defaults `--bbox`/`--epsg` to Santiago; `open_buildings_height.py --scope area`
  assumes the same CRS. Open Buildings covers only the Global South: a northern city needs another height source.
- [ ] `urbiq/area.py`: comuna/corridor wording; `zones_corridor.json` and `axis.json` of the old pilot are still read.
  Area loading must work without the corridor files. `pipeline/common.py` `PAJARITOS`, `LOS_DOMINICOS`, `BUFFER_M`
  and `pipeline/run_all.py` are the pilot.
- [ ] `area.yaml` `comunas:` is Chile's admin level 8; the admin level and unit naming must be pack data.
- [ ] `adapter/space.py` `in_corridor`, `comunas_at` use Santiago's area.

## 4. City constants that should be pack data
- [ ] `pipeline/buildings.py`, `pipeline/open_data.py`, `pipeline/zoning.py`: strip widths, Spanish estate-name words
  (Villa, Poblacion, Condominio).
- [ ] `pipeline/shop_names.py` `BRANDS`, `MIN_CHAIN`; `pipeline/supermarkets.py` `CHAINS`, `_NOT`, `COMUNAS`,
  `SEARCH_BBOX`, size thresholds, `own_name`; `urbiq/supermarkets.py` `ARCHETYPE`, `FASCIA` (Liber and Jambo).
  The chain list is duplicated between `brands.yaml` `store` and `CHAINS`.
- [ ] `pipeline/space_data.py`: Santiago's palm and cypress lists. `adapter/space.py` `PRIORITY`, `PAVERS_MAT`.
- [ ] `adapter/metro.py` dimensions (`DECK_W`, `RAIL_H`, `SPAN_M`) and `pipeline/metro.py` `BORDER_M`: into
  `packs/<id>/metro.yaml`. `adapter/apply.py` `RIVER_BROWN`: a pack colour table.
- [ ] `pipeline/common.py` user agent `santiago-corridor-pipeline/0.1`.
- [ ] `tools/design_bins.py` (what an archetype stands for in the score bins) and `archetype_traits.yaml` are
  Santiago tables: a pack-neutral scorer needs the bins from the pack.
- [ ] `urbiq/textures/preview.py` and `tools/render/new_archetypes_scene.py` list Santiago's types.

## 5. Checks and setups
- [ ] `tools/check.py` digest points (La Moneda, Maipú): points inside and outside the pack's area from pack data.
- [ ] **Per-module switches (required for the custom tier, user 3 Dec):** each module (zones, floors, archetypes,
  photo textures, landmarks, public space, own kit/trees, commerce, infrastructure) on or off by itself, read from
  the pack, so simple and complex are fixed module sets and custom is any valid set. Today `urbiq/switches.py` has
  one fixed set of setups and `tools/play.py` `SETUPS` mirrors it.
- [ ] Infrastructure belongs in the simple tier (user 3 Dec): check `urbiq/tiers.py` and the simple setup draw it.
- [ ] Validator: every module marked done in `plan.json` has its `writes` paths (keeps the plan from going stale).
- [ ] `tools/play.py` Windows game paths.
- [ ] `urbiq/tiers.py`: only `simple` lists landmarks; `complex` draws everything.
- [ ] `tools/landmark_outlines.py`, `tools/commons_refs.py`, `tools/lint_tiles.py`, `tools/space_dump.py`: hard-coded
  `MAIN` checkout paths. `tools/budget_report.py` reads a corridor build.
- [ ] `pack.yaml` is read only by the validator; a manifest the engine reads (attribution, switches, infrastructure
  files) is not built.

## 6. Missing tools (the playbook works around them by hand)
- [ ] An area-wide fill-rate report (the research and data-fetch skills count by hand).
- [ ] A "probe a city" command over the open sources.
- [ ] A validator check that every archetype is picked by a rule and every per-district key is filled.
- [ ] Enforcing the brand policy: a chain flagged in the data but absent from `brands.yaml` keeps its real name.
