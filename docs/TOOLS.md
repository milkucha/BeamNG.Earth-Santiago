# Tools

Every script, what it is for and how heavy it is. Run from the repo root (or your worktree root) with
`MAIN\.venv\Scripts\python.exe`. Each script's docstring has the full usage. "Heavy" means: run it through
`tools/heavy.py -- <command>`, one at a time, never while the user's game is open. Names: engine `urbiq`, pack `packs/scl`, switches
`BNE_URBIQ_*`.

## Install and play
| Script | What, when | Cost | Writes |
|---|---|---|---|
| `adapter/apply.py` | Patch `upstream/` with our module: copies `urbiq/`, `packs/scl/` and the adapter files, makes the hook edits, writes `SCL_HASH`, exports textures (`--no-textures` to skip). After any change to `urbiq/`, `packs/` or `adapter/` | seconds; longer when textures changed (only changed PNGs are re-encoded) | `upstream/`, `out/export.stamp` |
| `tools/build_native.py` | Build the Rust classifier and mesher (`native/urbiq`, pyo3, one abi3 binary) and copy it to `<upstream>/server/urbiq_native.pyd`. Run before `apply.py`, which hashes it and `native/tables/` into `RUST_HASH`. Used only with `BNE_URBIQ_RUST=on` (open setup, current textures: `urbiq/switches.py`) | under a minute | `native/urbiq/target`, `upstream/server/` |
| `tools/rename_textures.py` | Once, after the split (decision 023): rename the built textures `out/textures/bne_scl_*.png`, the mod's WebP sources and their records to `bne_urbiq_scl_*`, so nothing is re-encoded. Dry run unless `--apply`; game closed | seconds | `out/textures`, `upstream/mod/texture_sources` |
| `tools/check.py` | Everything that must pass before an install: the engine's and the pack's tests, upstream's building tests on the patched server, stock digests at La Moneda and Maipú | a few minutes | nothing |
| `tools/play.py` / `play.bat` | `--install`: the mod into the game (game closed). No flag: start the world server. `--setup <name>`: start in a setup (stock, simple, complex, lab-*; never installs). `--restore`: put back the game's own mod copy | light | the game's mods folder, `data/bne-cache` |
| `tools/photoshoot.py` | Shoot every setup at the seven poses in one go: installs `tools/ab_shots/abshots.lua`, switches servers itself; the user loads the level and pastes one console line (`docs/ab/camera.md`) | about 15 min per setup, game running | `screenshots\ab\` in the game's user folder, `out/photoshoot/` logs |
| `tools/ab_compare.py` | Side-by-side images from the photoshoot | light | `compare/` next to the shots |

## Checks and budget
| Script | What, when | Cost | Writes |
|---|---|---|---|
| `tools/build_tiles.py` | Build tiles round a point through upstream's code, without the game; per-tile triangles and time; `--digest`, `--obj` | light for radius 1 | `out/tiles` with `--obj` |
| `tools/build_corridor.py` | Build every tile along the old corridor axis; `--budget DIR` for the budget report | heavy | `out/corridor_build.jsonl`, `DIR/tiles.jsonl` |
| `tools/budget_report.py`, `tools/budget_count.py` | Budget summary and map from `tiles.jsonl` (count helpers) | light | `summary.md`, `worst_tiles.png` |
| `tools/lint_tiles.py` | Tile lint: paving, paint, kit, trees on carriageways, signs, plaza relief (`urbiq/lint.py`). One spot light; `--corridor` heavy | light / heavy | json, report dir |
| `tools/area_equiv.py` | Save or compare the classification of every footprint: proves a refactor changed nothing | medium | `out/area/*.json` |
| `tools/far_landmarks_check.py`, `tools/far_landmarks_patch.py` | What a landmark becomes in the far packs and skyline; the patch is imported by `apply.py` | light | `out/` |
| `tools/landmark_outlines.py` | Overture footprints in a bbox, and the outline fixture a landmark batch's tests read (`--out`). Network once, writes only that file | light | the file named |
| `tools/landmark_area.py` | Make a landmark-only patch of the area from an OSM relation or way (`025`) | network once | `packs/scl/area_landmark_only.json` |
| `tools/scel_landmarks.py` | Write the airport's landmark files from the outline fixture and the OSM boarding bridges (an example of deriving repeated parts from data) | light | `packs/scl/landmarks/scel_*.yaml` |
| `tools/landmark_live.py` | Which live-map footprint each landmark key matches | light | stdout |
| `tools/metro_tiles.py` | Build the Metro viaduct pieces for tiles round a point; `--obj` for renders | light | `out/` |
| `tools/space_dump.py` | What the public-space hooks do at one spot (terrain mask before/after, tree groups) | light | PNG in `out/` |
| `tools/diagram.py` | Write `docs/diagrams/*.excalidraw` and `.svg` from the node/edge tables in the script. The `.excalidraw` files are the master copy: the script refuses to overwrite an existing one unless run with `--force` | light | `docs/diagrams/` |

## Classification and zones
| Script | What, when | Cost | Writes |
|---|---|---|---|
| `tools/classify_area_map.py` | Archetype map of the whole area from open data, dominant archetype per cell | medium | PNG and stats |
| `tools/zone_editor.py` (+ `tools/zone_editor.html`) | Data for the zone mix editor page: the open setups' rules, zones, archetype catalogue with texture wear; `--parquet` adds the drawn shares per zone and rule row (pure classifier). The page exports a YAML patch against `rules.yaml` / `neighbourhoods.yaml`, applies nothing | light; about 3 min, one core, with `--parquet` | `out/zone_editor/` |
| `tools/comuna_table.py` | Archetype shares per comuna | medium | stdout, cache json |
| `tools/design_bins.py` | What each archetype stands for in era / material / use bins; used by `score_place.py` | n/a (a table) | |
| `tools/classify_shares.py` | Counts what the open setup draws per comuna (archetype, family, exposed-brick façades, kept-clean buildings). `--scl-root` runs an older copy of `urbiq/` for a before/after | heavy (about 5 min, through `heavy.py`) | JSON given by `--out` |
| `tools/score_place.py` | What the open setup draws in one comuna, in the bins of the blind predictions: per comuna, neighbourhood and zone type. Step 7 of `docs/city_tool/ADD_PLACE.md` | medium (about 2 min for 40k footprints) | JSON given by `--out` |

## Textures, models, renders
| Script | What, when | Cost | Writes |
|---|---|---|---|
| `python -m urbiq.textures` | Draw the band sheets. Iterate with `--only <material> --scale 0.25` | full set heavy, about 9-30 min | `out/textures/` |
| `tools/ab_texture_sheets.py` | Current vs pre-photo bands per archetype | light | `docs/progress/26-ab-textures/` |
| `tools/build_space_kit.py` | Build the street-furniture kit (DAE, materials) | light | `packs/scl/space_kit/` |
| `tools/build_trees.py` (+ `tools/ez_skeleton.mjs`, `tools/tree_skeletons/`) | Build the plane and jacaranda trees; `--skeletons` needs Node | light / medium | `packs/scl/space_kit/` |
| `tools/render/landmark_scene.py` | Any landmark group on its live outline: OBJ scene, `--preview` (no Blender, light), `--render` (Blender, through `heavy.py`), `--contact NN-name` | light / heavy | `out/<task>/`, `docs/progress/` |
| `tools/parks_plan.py` | Plan views of parks before and after the park ground and tree fill (flat colours; upstream's own `_build` over the cached canopy, read only) | light | `docs/progress/30-parks/` |
| `tools/render/*.py` | Blender scenes and contact sheets per batch (landmarks, kit, trees, Metro, front walls, archetypes) | heavy (Blender) | `out/<task>/` |

## Pipeline (offline data, `MAIN/data/`)
Set `SCL_DATA` to the data root (`MAIN\data\area` for the area). Overpass and downloads are cached under `data/raw/`.

| Script | What | Cost |
|---|---|---|
| `pipeline/run_all.py` | The original pipeline steps in order (corridor, zones, buildings, landmarks) | network, minutes |
| `pipeline/area.py`, `zones.py` | The area polygon from `area.yaml`; comuna boundaries | network |
| `pipeline/corridor.py` | The old corridor axis and buffer | network |
| `pipeline/buildings.py` | Overture footprints with OSM tags | network |
| `pipeline/open_data.py` | OSM land use and place names in strips, for the open zones | network |
| `pipeline/zones.py add`, `open_data --only`, `buildings.py --only`, `zoning open --only`, `open_buildings_height.py --parquet`, `runtime open_heights_add` / `area_json` | Add one comuna to the area without redoing the others (`docs/city_tool/ADD_PLACE.md`) | network, medium | the work root's `data/`, `packs/scl/` |
| `pipeline/zoning.py` | `zones_corridor.json`, `zones_open.json` (committed) | medium |
| `pipeline/runtime.py` | Everything into the run-time files in `packs/scl/` | heavy (about 3 GB) |
| `pipeline/open_buildings_tiles.py`, `open_buildings_height.py` | Find and download Open Buildings tiles (ask before >1 GB), sample heights per footprint (`open_heights.json`), compare | download, heavy |
| `pipeline/sources/` (plug-ins), `runtime merge_sources` | The source plug-ins, the ranking (`packs/scl/sources.yaml`), the merge and the fill-rate summary `source_coverage.json` (`playbook/skills/data-fetch` step 4b) | light | the work root `sources/`, `packs/scl/` |
| `pipeline/space_scope.py`, `space_data.py`, `space_ground.py`, `space_map.py` | Public space: fetch, build `packs/scl/space/`, ground paint, a map | network, medium |
| `pipeline/parks.py` | Park outlines with building cover and the share of green lawn pixels (EOX cache, read only) into `packs/scl/space/parks.json` | medium |
| `pipeline/shop_names.py`, `supermarkets.py`, `metro.py`, `landmarks.py` | Signs, supermarkets, Metro, landmark candidates | network |
| `pipeline/wikidata_*.py`, `wikipedia_barrios.py` | Probes of Wikidata and Wikipedia (`012`); output stays in `data/` | network |
| `pipeline/geo.py`, `common.py` | Shared helpers | |

## Agents and internal
| Script | What | Writes |
|---|---|---|
| `tools/heavy.py` | Runs one heavy job at a time once 11 GB are free (`FREE_GB`) | lock file |
| `tools/sessions_digest.py` | Agent briefs and token use from the archived transcripts | `docs/agents/` |
| `tools/cost_by_feature.py` | Subagent tokens per feature | `docs/agents/cost_by_feature.md` |
| `tools/audit_inventory.py` | Inventory of every model and texture, with thumbnails | `out/audit/` |
