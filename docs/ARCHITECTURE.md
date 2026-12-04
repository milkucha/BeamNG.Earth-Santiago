# Architecture

The engine/pack split is applied (3 Dec, `docs/decisions/022-engine-pack-split.md`, `023-naming.md`): the generator is
`urbiq/`, Santiago is the pack `packs/scl/`, materials are `bne_urbiq_scl_*`, switches `BNE_URBIQ_*`. What is still to
do is under "Target" at the end.

## Layout

```
urbiq/            the engine, "Urbiquitous": the workbench that hooks a pack into the game. Adds nothing alone.
  pack.py           where the pack is: root() = packs/scl/, extend() = the pack's code folders join the engine's
                    packages
  area, classify, corridor, neighbourhood, openheights, tiers, supermarkets, switches    which rules apply where
  design, model, atlas, frontwall, entry_signs, lint                                           what a building is
  mesh/             geometry into a Sink          landmarks/   framework + frame + generic pieces
  signs/            stroke font, shop signs       space_kit/   DAE writer and mesh (the kit itself is the pack's)
  textures/         canvas, noise, prims, sheet and tile drawing, export, night windows; bands/_base (the registry)
packs/scl/        the Santiago pack: everything about the city
  *.yaml, *.json    rules, zoning, area, zones_corridor / zones_open, tiers, neighbourhoods, open_heights, ...
  archetypes/ sheets/ landmarks/ space/ space_kit/ signs/     (a README in each says how to add to it)
  code/             the pack's Python: landmarks/pieces_*.py (run time), bands/*.py (the façade drawing, build time),
                    space_kit/{pieces,trees,tree_tex}.py (build time). urbiq.pack.extend() adds each folder to the
                    engine package of the same name, so the modules still import as urbiq.landmarks.pieces_west,
                    urbiq.textures.bands.neoclassic, urbiq.space_kit.pieces
  tests/            the pack's own tests (landmarks, trees, Metro, bridges, supermarkets, rules by zone, ...)
adapter/          glue + patch into BeamNG.Earth (santiago.py, space.py, bridges.py, metro.py, apply.py)
pipeline/ tools/  offline data scripts, checks, builds, the dev installer (tools/play.py)
```

Installed (`adapter/apply.py`): `server/urbiq/` (without `textures/`), `server/packs/scl/` (without `tests/` and
`code/bands/`), and the glue under its old names `server/santiago.py`, `sclspace.py`, `sclbridges.py`, `sclmetro.py`.
The engine finds the pack relative to itself (`urbiq/pack.py`), so the same code runs from the checkout and from
`server/`.

## Data flow

```
OSM (Overpass), Overture, Open Buildings, Wikidata
        |
   pipeline/*.py  ------------->  MAIN/data/  (gitignored)
        |
   python -m pipeline.runtime  ->  packs/scl/*.json   committed: area, axis, zones_corridor, zones_open, metro,
        |                                              open_heights, heritage_osm, signs, space/...
   python -m urbiq.textures    ->  out/textures/  (band sheets, PNG)
        |
   adapter/apply.py            ->  upstream/  (copies urbiq/ to server/urbiq/, packs/scl/ to server/packs/scl/,
        |                          adapter files to server/, patches the hook sites,
        |                          writes SCL_HASH, exports textures to the mod as WebP)
   tools/check.py              ->  tests + upstream building tests + stock digests
        |
   tools/play.py --install     ->  the mod into BeamNG.drive; play.bat starts the world server with the setup's
                                   BNE_URBIQ_* variables
        |
   BeamNG.Earth in the game: the server builds each 256 m tile on demand, calls our hooks
```

Inside the server, for each building: footprint + map attributes -> `urbiq/classify.py` (zone from `urbiq/area.py`,
the map's own attributes, neighbourhood weights, Open Buildings floors) -> `Design` (`urbiq/design.py`, seeded) ->
geometry into a `Sink` (`urbiq/mesh/`). Landmarks bypass the archetypes (`urbiq/landmarks/`). Public space, bridges and
the Metro go through `adapter/space.py`, `bridges.py`, `metro.py`.

## Upstream hook sites
`adapter/apply.py` makes exact-text edits in about 11 upstream files (`server/buildings.py`, `blockworker.py`,
`earthd.py`, `vegetation.py`, `surface.py`, `townentry.py`, and the mod's `nightlights.lua`, `sea.lua`, `roads.lua`,
`trees.lua`, `waterguard.lua`), restoring each file first so it can run again. The full list, grouped as hooks
H1-H19: `docs/release/split_proposal.md` section 5. Installed module names: `server/santiago.py`, `sclspace.py`,
`sclbridges.py`, `sclmetro.py`, `server/urbiq/`, `server/packs/scl/`, Lua `santiagoAssets.lua`. Pinned tag: `config.yaml` (v1.10.1-beta.dev.670).

## Where to change what

| To change | Edit | Then |
|---|---|---|
| Which archetype a building gets | `packs/scl/rules.yaml` (zones, tiers, families, `when:`) | `tools/classify_area_map.py`; tests |
| Open zone types, per-comuna era/income | `packs/scl/zoning.yaml` `open:`, then rebuild `zones_open.json` (`pipeline/zoning.py`) | `tests/test_dead_config.py` |
| A neighbourhood | `packs/scl/neighbourhoods.yaml` | same |
| An archetype | `packs/scl/archetypes/<name>.yaml` (README there) | renders |
| A façade drawing | `packs/scl/code/bands/<module>.py`, sheet `packs/scl/sheets/bne_urbiq_scl_<name>.yaml` (README there) | `python -m urbiq.textures --only <material> --scale 0.25` while iterating |
| A landmark | `packs/scl/landmarks/<key>.yaml`, pieces in `urbiq/landmarks/pieces_*.py` (README there); procedure: `docs/city_tool/MODELER.md` | `tools/landmark_outlines.py`, `tools/render/landmark_scene.py` |
| Where landmarks draw outside the comunas | `packs/scl/area.yaml` `landmark_only:` (polygons in `area_landmark_only.json`) and `outside_landmarks:`; `docs/decisions/025` | `packs/scl/tests/landmarks/test_scel.py` |
| What the simple tier shows | `packs/scl/tiers.yaml`, `urbiq/tiers.py` | `packs/scl/tests/test_tiers.py` |
| A setup / switch | `tools/play.py` `SETUPS`, `urbiq/switches.py` | `docs/TEST_DRIVE.md` |
| The area | `packs/scl/area.yaml`, then `pipeline/zones.py` and `pipeline.runtime` | `tools/check.py` |
| Trees, paving, kit, lawns | `packs/scl/space/` (README there), `adapter/space.py` | `tools/space_dump.py` |
| Bridges railing, Metro | `packs/scl/bridges.yaml`, `adapter/bridges.py`; `packs/scl/metro.json`, `adapter/metro.py` | `tools/metro_tiles.py` |
| Signs, supermarkets | `pipeline/shop_names.py`, `pipeline/supermarkets.py`, `urbiq/signs/`, `urbiq/supermarkets.py` | |
| Front walls | `packs/scl/frontwalls.yaml`, `urbiq/frontwall.py` | `tools/render/frontwall_*.py` |
| A hook into upstream | `adapter/apply.py` `EDITS` (hook sites only) | upstream building tests, `tools/check.py` |
| Lamp brightness, river colour | `adapter/apply.py` (`SCL_LIGHT`, `RIVER_BROWN`) | in game only |

## Gotchas
- **Edit `urbiq/` and `packs/scl/`, never the copy.** `adapter/apply.py` deletes and recopies them into
  `upstream/server/urbiq/` (without `textures/`) and `upstream/server/packs/scl/` (without `tests/` and `code/bands/`).
  Anything edited in `upstream/` is lost on the next apply.
- **Tile cache.** Upstream keys built tiles on its top-level server `.py` files and every `BNE_*` variable
  (`upstream/server/revisit.py` `code_key`). Our two trees (code and data) reach that key only
  through `SCL_HASH`, which `apply.py` writes into the installed `server/santiago.py` (`.md` and `.pyc` files are left
  out of it). So rerun `apply.py` after any change to `urbiq/` or `packs/scl/`.
  If the game still shows old tiles, set `BNGE_SIM_BUMP=<new tag>` for the server, or delete
  `data/bne-cache/revisit/` with the server closed (keeps the downloads). Each setup keeps its own tiles because its
  `BNE_*` values differ.
- **Texture export is incremental.** `apply.py` skips the export when sheets and exporter are unchanged
  (`out/export.stamp`; delete it to force), and re-encodes only PNGs whose content changed (`export_hashes.json`
  beside the WebP sources in the mod). A full export is about 9 minutes, the PNG render (`urbiq.textures`) longer.
- **Data paths.** Pipeline scripts read `SCL_DATA` (default `MAIN/data`); the area's data is under `MAIN/data/area/`.
  Run Python from your worktree root with MAIN's `.venv`, so `urbiq` and `packs/scl` are your copy.
- **Switches** are read on every call in `urbiq/switches.py` (tests can set them); the server reads them at start. A
  switch change needs a server restart, not an install. `BNE_URBIQ=off` turns the whole module off.
- **The game must be closed during an install** (`tools/play.py --install`). Never stop the user's game or server.
- **The .exe overwrites the mod.** Starting BeamNG.Earth's own launcher reinstalls its stock mod copy;
  `tools/play.py --restore` puts back the copy the game had.
- **Stock digests.** `tools/check.py` checks La Moneda with the module off and Maipú (outside the area) off and on.
  Run it before every install.
- **Heavy jobs** go through `tools/heavy.py` (waits for `FREE_GB` = 11 GB free). With the game open there is no room.

## Target: engine and packs
Decided: `docs/decisions/022-engine-pack-split.md` and `023-naming.md`. Plan: `docs/release/split_proposal.md` (its
"Decisions" section at the top says what changed since it was written). Steps, in order, from the proposal plus the
29 Nov roadmap steps that still hold:

1. ~~Pack root~~ done (3 Dec): `urbiq/pack.py` gives the pack folder. The reads still go through
   `atlas.ASSETS` (= `pack.root()`) instead of a `load(name)` that also reads compiled JSON; that comes with the pack
   build (step 7).
2. ~~Local overlay~~ gone (3 Dec): the restricted sources and their overlay were dropped (`docs/decisions/028-no-restricted-sources.md`).
3. Open facts: `known_open.json` from OSM alone (step 3).
4. Values out of code: chains, landmark defaults, front-wall bands, night regexes, tree groups, paving, Metro
   dimensions, lights, water look (step 5; table in section 2).
5. ~~Move Santiago into `packs/scl/` and the engine into `urbiq/`~~ done (3 Dec), materials renamed to
   `bne_urbiq_scl_*` (the encoded textures and their hash records are renamed with `tools/rename_textures.py`), switches
   `BNE_URBIQ_*`. Still to do: the neutral glue names (`adapter/santiago.py` and `sclspace.py`, `sclbridges.py`,
   `sclmetro.py` as installed, `santiagoAssets.lua`; proposal step 9).
6. Manifest (`packs/scl/pack.yaml`) and validator, tile lint per pack, `tools/check.py` reading the pack's test points
   (step 7; roadmap step 8).
7. Pack build, player installer, release gate with a private-data scan (steps 8, 10, 11).
8. Pipeline driven by the pack's area and data file instead of Santiago constants (roadmap step 5).
9. The hook issue to BeamNG.Earth, when the pack is public (step 12, `020`).
10. The playbook as skills, tested on a second city in the simple tier (roadmap step 10,
    `docs/city_tool/PLAYBOOK.md`).

Every step keeps `tools/check.py` green and Santiago's own output unchanged unless it says otherwise
(`tools/area_equiv.py`, `tools/build_tiles.py --digest`).
