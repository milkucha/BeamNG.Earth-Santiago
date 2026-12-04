# Engine / Santiago pack split: proposal (2026-12-01, draft for review)

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register), the private overlay (`data/local/`, `known.json`, `zones.json`, `heritage.json`), the `cadastre` setup and the SII codes were dropped and removed (`docs/decisions/028-no-restricted-sources.md`). Everything below that mentions them is the plan as it was written; nothing of it is to be built.

## Decisions (the user's answers, 2026-12-02; these win over the text below)
- **The engine adds nothing on its own.** It is the workbench that hooks a pack into the game and that the playbook's
  agents use; it never ships without a pack. Archetypes, zone rules, height files and landmarks are pack content. No
  generic fallback sets in the engine (`docs/decisions/022-engine-pack-split.md`).
- **Naming** (replaces decision 4 below, `packs/santiago/`, `id: santiago`, `BNE_CITY_*` and step 9's names): engine
  "Urbiquitous", code `urbiq/`; Santiago pack `packs/scl/` ("SCL" is the pack's name only); materials and textures
  `bne_urbiq_scl_*` (another city `bne_urbiq_<code>_*`, IATA-like code); switches `BNE_URBIQ_*`. Applied during the
  split by renaming the encoded texture files and their hash records, not re-encoding; a full overnight re-export is
  the fallback (`docs/decisions/023-naming.md`). Read every `packs/santiago/` below as `packs/scl/`.
- **Q1:** the cadastre overlay lives in `data/local/`. **Q2:** release 1 is source install only (the hook issue is the
  route to .exe users). **Q3:** CMN is reference only; heritage from OSM tags plus hand-drawn zones (`zones_open.json`
  no longer uses CMN polygons). **Q4:** real small-shop names kept; parody names for chains and big brands. **Q5:**
  the generic kit is not shipped. **Q6:** Linux deferred. **Q7:** rename before release, as above.
- **Since this was written:** the open-zones branch is merged; the setups are now stock / simple / complex / cadastre /
  `lab-*` (the "nocadastre" setup below is `lab-nocadastre`; what ships is `complex` or `simple`,
  `docs/decisions/016-release-tiers.md`). Open Buildings heights (`open_heights.json`) and `heritage_osm.json` are in
  the pack. Calibrating rules on the SII was dropped (`011`).
- Status: steps 1, 2 and 6 and the rename are implemented (3 Dec, `docs/ARCHITECTURE.md` "Layout"). Where the code
  differs from this text:
  - The pack root is `urbiq/pack.py` with `root()`, `local_root()` and `extend()`; no `load(name)` yet (reads still go
    through `atlas.ASSETS`, which is `pack.root()`), no `BNE_CITY_PACK`, no `pack.yaml`, no `pack.json`.
  - The pack's Python is `packs/scl/code/{landmarks,bands,space_kit}/`; `pack.extend()` adds each folder to the engine
    package of the same name, so modules keep their dotted names (`urbiq.landmarks.pieces_west`,
    `urbiq.textures.bands.neoclassic`) instead of a flat `code/pieces_*.py`.
  - The engine keeps no `assets/` of its own: the schema READMEs and `sheets/tiles_signs.yaml` stay in the pack.
  - The overlay is `data/local/scl/` (`pipeline.runtime` and `pipeline.zoning` write there); an install copies it to
    `server/packs/scl/local/` (`apply.py`, `--no-local` leaves it out). The SII file codes of `area.yaml` are still in
    the pack (public codes, read by the pipeline).
  - The pack's tests are in `packs/scl/tests/` (`pytest` with no path runs both suites).
  - The rename took the kit's materials and DAE files too; the texture drawing seeds keep the old names
    (`urbiq.textures.noise.seed_name`), so no pixel changes and `tools/rename_textures.py` only renames files.
  - Not done: `lint.carriageways` into `mesh/geom.py`, `far_landmarks_patch.py` into `adapter/`, the neutral glue names (step 9), the values-out-of-code
    step (5) and everything after step 6.

---

Design only. Nothing here is implemented. It builds on the city-tool inventory, `docs/city_tool/PACK_FORMAT.md` and
the roadmap (2026-11-29; the inventory and roadmap are now in `docs/history/`). Those were written before the 14-comuna area (`scl/area.py`), the A/B switches and the
"no SII in the pack" decision, so where they differ, this file wins for the release. Line numbers are at `main` 914d602.

Decisions this proposal takes (each can be overruled in review):
1. **Two layers per city: the pack (shipped, open data only) and a local overlay (never shipped).** The overlay holds
   whatever comes from the SII cadastre, the exposure model or other unlicensed sources. The engine reads the overlay
   only if it exists and the switch allows it. A release build has no overlay, so in game it behaves like
   `BNE_SCL_SII=off` today.
2. **Ship on the source install, not the .exe.** Most players run BeamNG.Earth as a PyInstaller .exe. Its server code
   is frozen and cannot be patched, and it bundles neither shapely nor PyYAML. The Santiago pack therefore installs
   onto a source checkout of the pinned tag, which runs on the player's own Python 3.10+ in `.venv`. A pack that runs
   on the .exe needs the upstream hook (section 5).
3. **No YAML at run time.** The pack build compiles YAML to JSON. **shapely stays a run-time dependency** (pinned)
   because too much geometry depends on it to rewrite.
4. **The package name `scl` and the material prefix `bne_scl_` stay for now.** Renaming is churn with no gain for the
   first release. The generic glue gets a neutral name. New packs use `bne_<packid>_`.
5. **One pack per install for release 1**, with a registry that can take several packs whose areas do not overlap.

---

## 1. Inventory

E = engine (city-neutral, shipped). P = Santiago pack (shipped). D = dev-only (not shipped). L = local-private (from
the SII, the exposure model or another unlicensed source: never shipped). "E\*" = engine code that still holds
Santiago values (section 2). "rt" = needed at run time; "bt" = build time only.

### `scl/` (code)
| Path | Class | Notes |
|---|---|---|
| `model.py`, `design.py`, `atlas.py`, `mesh/{geom,building,sinks,stats}.py` | E rt | `atlas.SHIPPED` and the `bne_scl_*` names in `design.py` are E\* |
| `area.py`, `known.py`, `switches.py` | E rt | Read `assets/`. They become pack plus overlay readers (step 2) |
| `classify.py` | E\* rt | Supermarket chains, landmark placeholder archetype, corridor axis |
| `corridor.py` | E rt | Axis plus buffer: the helper for corridor-shaped areas. Also reads `heritage.json` (L) |
| `supermarkets.py` | E\* rt | Generic "chain format → archetype" mechanism. The names (`liber`, `jambo`) are pack data |
| `frontwall.py` | E\* rt | Band names `pw_*` hard-coded |
| `entry_signs.py` | E rt | Generic geometry. Imports `scl.lint.carriageways` at run time |
| `lint.py` | E rt (part) / D | `carriageways()` is used at run time. The rest (masks, matplotlib) is dev. Move `carriageways` to `mesh/geom.py` |
| `landmarks/{__init__,frame,pieces}.py` | E\* rt | Framework. Default bands `neo_ground` / `neo_upper` |
| `landmarks/pieces_{d,east,east2,lx,mid,west}.py` | P rt | Piece types written for Santiago's landmarks. Loaded with `pkgutil` from the package |
| `signs/{atlas,font,sign}.py` | E rt | Stroke font (Latin and Spanish accents) |
| `signs/{preview,check_tile}.py` | D | |
| `space_kit/{dae,mesh}.py` | E bt | DAE writer |
| `space_kit/{pieces,trees,tree_tex}.py` | P bt | Farol, monuments, plane tree, jacaranda |
| `textures/{canvas,prims,noise,sheets,tiles,export,night,__main__}.py`, `bands/_base.py` | E bt | `night.py` `_OFFICE` regex lists Santiago band prefixes (E\*) |
| `textures/bands/*` (other 70 modules) | P bt | Later a library (ROADMAP step 6), not part of this split |
| `textures/{preview,preview_old,apt_preview}.py` | D | |

### `scl/assets/` (data)
| Path | Class | Notes |
|---|---|---|
| `archetypes/*.yaml` (21), `rules.yaml`, `frontwalls.yaml`, `bridges.yaml` | P rt | Schemas are engine (READMEs E) |
| `archetypes_v1/`, `sheets/bne_scl_v1_*.yaml` | D (A/B) | Not shipped (texture weight). Stays as a dev variant |
| `sheets/*.yaml` (others), `tiles*.yaml` | P bt+rt | `atlas` reads the layout at run time |
| `landmarks/*.yaml` (127) | P rt | |
| `area.yaml` | P rt | **Remove the SII codes**: they go to a local pipeline config. The pack keeps `area:` and the comuna names |
| `area.json`, `axis.json`, `zones_corridor.json` | P rt | OSM-derived, ODbL |
| `zones_open.json` (coming, branch `worktree-agent-a4187…`) | P rt **if** the CMN question is settled | Uses CMN heritage polygons (no licence stated) as one input |
| `zoning.yaml` | P bt | Hand-written criteria. Calibrating them on the SII is allowed (today's decision) |
| `zones.json` | **L** | Built from the SII and the exposure model |
| `known.json` | **L** | SII, exposure model, plus the open columns. Split in step 3 |
| `heritage.json` | **L** (CMN, no licence) | Not SII, but not shippable until its terms are known |
| `metro.json`, `supermarkets.json`, `signs/signs.json` | P rt | OSM / Overture. signs: real shop names (see Q4) |
| `space/{ground,paving,kit,trees,trees_class}.json`, `*.geojson`, `trees.yaml`, `tree_models.yaml`, `kit_aliases.yaml`, `generic.yaml` | P rt | ODbL. `generic.yaml` could ship as a "stock models" option |
| `space/counts.json`, `trees_flagged.json` | D | Pipeline reports |
| `space_kit/*` (DAE, PNG, materials, `kit.yaml`) | P rt (mod side) | `kit.yaml` P bt |

### `adapter/`
| Path | Class | Notes |
|---|---|---|
| `apply.py` | E\* bt | The patch mechanism is engine. The file names, `santiagoAssets.lua` and the Lua values (`SCL_LIGHT`, `RIVER_BROWN`) are E\* |
| `santiago.py` | E\* rt | Generic glue. Only its name and `BNE_SCL` are Santiago's |
| `space.py` | E\* rt | Ground, trees, kit, paving, plazas, entry signs, rivers. Several Santiago constants |
| `bridges.py` | E rt | Generic "railing in place of parapets inside the area" feature, configured by `bridges.yaml` (P) |
| `metro.py` | E\* rt | Generic "elevated lines from data" feature. The geometry constants are Santiago's |
| `tools/far_landmarks_patch.py` | E bt | Imported by `apply.py`: move into `adapter/` |

### `pipeline/` (all bt, none of it ships to players)
| Path | Class |
|---|---|
| `common.py`, `geo.py`, `report.py`, `run_all.py`, `area.py`, `buildings.py`, `zoning.py`, `open_data.py` (coming), `space_scope.py`, `space_data.py`, `space_ground.py`, `space_map.py`, `shop_names.py`, `landmarks.py`, `runtime.py` | E\* bt: generic steps with Santiago constants (CRS, `PAJARITOS`, brand lists, landmark regexes, Spanish filters; INVENTORY §7) |
| `corridor.py`, `supermarkets.py`, `metro.py` | P bt |
| `sii.py`, `exposure.py` | L bt: the code may stay in the repo, its outputs never ship |

### `tools/`
| Path | Class |
|---|---|
| `check.py`, `build_tiles.py`, `build_corridor.py`, `lint_tiles.py`, `heavy.py`, `budget_*.py`, `area_equiv.py`, `classify_map.py`, `comuna_table.py`, `landmark_live.py`, `space_dump.py`, `metro_tiles.py`, `far_landmarks_check.py` | E D (dev tools, Santiago defaults) |
| `play.py` | D: the dev installer. The player installer is new (step 10) |
| `build_space_kit.py`, `build_trees.py`, `ez_skeleton.mjs`, `tree_skeletons/` | P bt |
| `render/*`, `ab_*.py`, `ab_shots/`, `audit_inventory.py`, `sessions_digest.py` | D |
| `sii_comunas.py` | L |

### `tests/`
| Path | Class |
|---|---|
| `mesh/*`, `textures/test_{textures,export_incremental}.py`, `test_{assets,budget_count,design,lint,night,signs,frontwall,frontwall_block,ab_switches,area,paving,space_kit,space_integration}.py`, `fixtures/v1_assets` | E |
| `landmarks/*`, `test_{parish_church,supermarkets,new_archetypes,trees_comunas,trees_models,metro,bridges,space_data,space_polish,rules_zones,corridor,entry_signs}.py`, `textures/test_{apt,low,old}.py` | P (pack tests, move with the pack) |
| `pipeline/*` | E/L (synthetic fixtures; `test_sii.py` tests the L adapter) |

---

## 2. Santiago hard-coded in engine code

Most Santiago content is already data. What remains in code:

| Where | What | Move to |
|---|---|---|
| `scl/classify.py:109-111,133-135,157-163` | Supermarket chains wired into the classifier: `chain in ("lider", "jumbo")` gives family `own` | `chains:` in the pack (`supermarkets.yaml`): `own_wordmark: [lider, jumbo]`. The classifier asks `chains.at()` only when the pack has one |
| `scl/supermarkets.py:16-17` | `ARCHETYPE = {"box": "liber", "big": "jambo"}`, `EXPRESS_BAND = "super_express"` | Same `chains:` block |
| `scl/classify.py:149` | Landmark collision box from archetype `modern_continuous` | Manifest `landmark_box_archetype` |
| `scl/classify.py:152-155` | Avenue offset and heritage from `corridor.load()` (Alameda axis, `heritage.json`) | Optional pack `avenues` (today's `axis.json`) and overlay `heritage`. No file means no avenue rule and no heritage |
| `scl/landmarks/__init__.py:98-99` | Default bands `neo_ground` / `neo_upper` and `bne_scl_plaster` | Manifest `landmark_defaults` |
| `scl/landmarks/__init__.py:36-45` | Pieces loaded only from the `scl.landmarks` package | Also scan `<pack>/code/pieces_*.py`. A clash raises an error as now |
| `scl/frontwall.py:28-34` | Band names `pw_reja_*`, `pw_gates`, `TINTED`, `GATE_BAY` | `frontwalls.yaml` (`see_through:`, `gates:`, `tinted:`) |
| `scl/atlas.py:18-20` | `SHIPPED` material order (`bne_scl_*`) | Manifest `materials_order`. Default: sorted |
| `scl/design.py:182-193`, `adapter/santiago.py` (`adapt`: `bne_scl_roof_tile` → `_flat`) | Roof and trim material names | Manifest `materials: {roof_tile, roof_flat, trim}` |
| `scl/textures/night.py:35-36,43` | `_SHOP` / `_OFFICE` regexes on Santiago band prefixes (`neo_bank`, `gam_`, `uc_`…), `bne_scl_lm_` | A `night:` key per sheet in `sheets/*.yaml` (`use: office`) |
| `adapter/space.py:34` | `SPACE` path via `corridor.__file__` | Pack root |
| `adapter/space.py:36,297,305` | `TREE_GROUPS` (`scl_plane` …), numbered `25 + i` after upstream's 25 groups | Pack `space/trees.yaml` `groups:` order. The engine numbers after `len(vegetation.GROUPS)` (keeps the assert) |
| `adapter/space.py:312` | `TREE_H_M = 9.0` "a Santiago street tree's" | `trees.yaml` `default_height_m` |
| `adapter/space.py:656-657,691` | Paving materials `bne_scl_paving_*` (priority, pavers) | `space/paving.yaml` `priority:`, `pavers:` |
| `adapter/space.py:525` | `scl_lamplens` group name | Engine name, keep. Prefix from the pack id |
| `adapter/space.py:866` + `apply.py` `RIVER_BROWN` | Every river touching the area is muddy brown (Mapocho) | Pack `water: {rivers: brown, look: {...}}`. The engine writes the Lua table from it |
| `adapter/apply.py` `SCL_LIGHT`, `LANTERN` | Lamp profile tuned on Santiago's streets | Pack `lights.yaml`. Generated into the Lua |
| `adapter/metro.py:24-44` | Viaduct dimensions of Lines 4 and 5, `MAT = "bne_scl_metro"` | `metro.yaml` beside `metro.json` |
| `adapter/santiago.py:17`, `scl/switches.py` | `BNE_SCL`, `BNE_SCL_SII/TEX/KIT` | Keep the names (players never set them). Add `BNE_CITY_*` aliases in step 9 |
| `adapter/apply.py:303-306,323-337` | Installed names `santiago.py`, `sclspace`, `sclbridges`, `sclmetro`, `santiagoAssets.lua`, folders `scl`, `scl_kit` | Neutral names (step 9). Folders come from the pack prefix |
| `scl/assets/area.yaml` | SII comuna codes | Local pipeline config (`data/local/scl/sii.yaml`) |
| `pipeline/*` | INVENTORY §7 items 1-5 | Pack `data.yaml` (later; not needed for the release) |

No hard-coded coordinates in `scl/` or `adapter/` run-time code (grep for `-33.`/`-70.`: none outside docstrings).
The Mapocho appears only in docstrings and `bridges.yaml`. Spanish text appears only in data (`signs.json`,
`skip_names` in `rules.yaml`).

---

## 3. Pack format

### Manifest: `packs/<id>/pack.yaml`
```yaml
format: 1
id: santiago                    # also the material prefix of new packs; Santiago keeps "scl" (prefix: scl)
prefix: scl
name: Santiago de Chile
version: 1.0.0
area: area.json                 # one (Multi)Polygon, lon/lat. The only "inside" test
engine: ">=1.0,<2"              # scl engine version (new: scl/__init__.py __version__)
upstream:
  repo: https://github.com/TecnaGamer/BeamNG.Earth.git
  tags: [v1.10.1-beta]          # tags the patch is tested on; the installer refuses others
  requires: {shapely: "==2.2.0"}  # beyond upstream's requirements.txt, pinned for determinism
sources:
  - {name: OpenStreetMap, licence: ODbL-1.0, files: [area.json, zones_*.json, space/*, metro.json, signs/*]}
  - {name: Overture Maps, licence: "ODbL-1.0 / CDLA-Permissive-2.0 (places)", files: [signs/*, supermarkets.json]}
  - {name: script-drawn, licence: "same as the pack", files: [textures, space_kit]}
attribution: |
  Santiago pack: © OpenStreetMap contributors (ODbL), Overture Maps Foundation. Built on BeamNG.Earth by TecnaGamer (MIT).
private: [known.json, zones.json, heritage.json]   # names that must never appear in a build (validator, release gate)
defaults:                       # what the engine code used to hard-code (section 2)
  landmark_box_archetype: modern_continuous
  landmark_defaults: {ground_band: neo_ground, upper_band: neo_upper, wall: bne_scl_plaster}
  materials: {roof_tile: bne_scl_roof_tile, roof_flat: bne_scl_roof_flat, trim: bne_scl_trim}
  materials_order: [bne_scl_facade_old, ...]        # today's atlas.SHIPPED
variants:                       # the A/B switches that are pack choices
  textures: {current: {}, v1: {archetypes: archetypes_v1, ship: false}}
  kit: {pack: {}, generic: {space: space/generic.yaml, ship: true}}
test_points:                    # tools/check.py: stock digests (module off inside, module on outside)
  - {name: La Moneda, lat: -33.4429, lon: -70.6506, modes: [off]}
  - {name: Maipu, lat: -33.5106, lon: -70.7572, modes: [off, on]}
```

### Source layout (in the repo)
```
packs/santiago/
  pack.yaml
  area.yaml  area.json  axis.json  zones_corridor.json  zones_open.json  zoning.yaml
  rules.yaml  frontwalls.yaml  bridges.yaml  chains.yaml(new)  lights.yaml(new)  water.yaml(new)
  archetypes/  archetypes_v1/  sheets/  landmarks/
  space/   space_kit/  metro.json metro.yaml(new)  supermarkets.json  signs/
  known_open.json(new, step 3)
  code/    pieces_*.py (run time), bands/*.py and space_kit pieces (build time)
  tests/
data/local/scl/            (gitignored: the overlay)
  known.json  zones.json  heritage.json  sii.yaml
```
The engine keeps `scl/assets/` only for engine-owned data (`sheets/README.md`, `tiles_signs.yaml`, schemas).

### Built pack (what ships; `tools/build_pack.py`)
```
santiago-pack-<version>/
  pack.json                     manifest plus content hash
  server/citypacks/santiago/    every YAML compiled to JSON, the geojson, the run-time code/pieces_*.py
  mod/levels/beamng_earth/art/shapes/beamngEarth/scl/       main.materials.json
  mod/levels/beamng_earth/art/shapes/beamngEarth/scl_kit/   DAE, PNG, materials
  mod/texture_sources/...scl/*.webp  +  textures.fragment.json   (upstream's modtextures makes the DDS)
  mod/lua/.../cityAssets.lua    Forest groups, night list, lamp profile, river look (generated)
  engine/                       scl/ without textures, the adapter files, apply.py, the patch
  install.py  uninstall.py  LICENSE  ATTRIBUTION.md  README.md
```
Size today: about 314 MB of WebP texture sources (the "half-size textures" question in STATUS) and about 30 MB of
data.

### Discovery and loading
- `scl/pack.py` (new): `packs()` lists every `server/citypacks/*/pack.json`, or in dev `packs/*/pack.yaml` (and
  `BNE_CITY_PACK=<dir>` for tests). `at(lat, lon)` returns the pack whose area holds the point (bbox first, then the
  prepared polygon). Each module that reads `ASSETS / x` reads `pack.file(x)` instead.
- **Several packs**: allowed if their areas do not overlap (the validator checks every pair). Materials and Forest
  groups are namespaced by `prefix`, the Lua catalog is the union, and `SCL_HASH` becomes the hash of the engine plus
  every pack, so tile caches rebuild when any of them changes. Release 1 ships one pack. The registry is a list from
  day one, so a second city adds no new code paths.
- Load-time checks (cheap, once per process): the engine version matches, `private` names are absent from the
  built pack, and every archetype, band and material named exists (today's `classify.rules()` checks, extended).

### The A/B switches and the local overlay
- `BNE_SCL_SII` becomes the overlay switch (engine level, not a pack variant). On and the overlay exists: zones are
  the corridor's, then the overlay's `zones.json`, then the pack's `zones_open.json`; known facts come from the
  overlay `known.json`, else `known_open.json`. Off, or no overlay (every player): the pack alone. In a release
  build the "nocadastre" setup is simply the default.
- `BNE_SCL_TEX` and `BNE_SCL_KIT` become `variants:`. Variants with `ship: false` are left out of the build
  (`v1` with its four sheets). `generic` can ship as a "stock models" option for weak PCs (Q5).
- `apply.py --local` (dev default: on) copies the overlay into the dev server. `build_pack.py` never reads
  `data/local/` and fails if any `private` name is in its output.

---

## 4. Runtime environment

**What players have.**
- The **.exe / AppImage** (README "Install and play", the usual way): PyInstaller bundles `server/*.py`,
  numpy, Pillow, duckdb, fsspec, certifi and truststore (`upstream/tools/build_app.py:143-210`). Its code cannot be
  patched. It also copies its own mod over `mods/unpacked/beamng_earth` on every start
  (`launcher.py:2596` `install.install_mod`), so starting the .exe undoes our mod-side files.
- A **source install** (`run_server.bat` → `install.py` → `.venv` with `server/requirements.txt`: numpy, Pillow>=11,
  duckdb>=1.5,<2, fsspec, certifi, truststore; Python 3.10+ from python.org). `start.py:77` reinstalls packages when
  the hash of `requirements.txt` changes, and `start.py:67` syncs the mod folder into the game on each start.

**What our run-time code imports** (`scl/` without `textures/`, plus `adapter/{santiago,space,bridges,metro}.py`):
| Package | Where | Verdict |
|---|---|---|
| numpy, Pillow | everywhere / `space.py:98` (ground mask), `signs/font.py` | Have it |
| upstream modules (`dnp`, `buildings`, `surface`, `vegetation`…) | adapter | Have it |
| **shapely** (2.x: `contains_xy`, `STRtree`, `make_valid`, `buffer`, `union_all`, `constrained_delaunay_triangles`) | `area.py`, `mesh/geom.py:90`, `mesh/building.py:258,468`, `landmarks/frame.py`, `pieces*.py`, `entry_signs.py`, `space.py` (paving, kit, insets), `metro.py` | **Install, pinned** (`==2.2.0`, the version in the dev venv: GEOS changes can change bits). Not worth replacing: output would change and it is about 25 call sites of hard geometry |
| **PyYAML** | `area, atlas, classify, design, frontwall, landmarks, space_kit, bridges, space` (11 loaders) | **Drop at run time**: compile to JSON at pack build. One helper `pack.load(name)` reads `.json` (built) or `.yaml` (dev) |
| matplotlib | `scl/lint.py:150` (lazy) | Dev only. Move `carriageways` out so `lint.py` is not copied |
| duckdb, pyarrow, pyshp, requests, Blender, node | pipeline, renders, tree skeletons | Build time only |

**Build time** (the pack author's machine): Python 3.12 venv as now, plus Pillow for textures (about 9 to 30 min),
Blender for renders, node for the EZ-Tree skeletons, and duckdb/pyarrow for the pipeline. The output is the built
pack. Players never run any of this.

**Python versions.** All 43 run-time files parse with Python 3.10 grammar (`ast.parse(feature_version=(3, 10))`,
checked today). That does not catch every 3.11+ library call, so step 11 runs the test suite on 3.10 (`uv python
install 3.10`). shapely 2.2 has wheels for 3.10-3.14 on Windows and Linux x86_64.

**Installer verdict.** Patch `server/requirements.txt` (one more exact-text edit, appending `shapely==2.2.0`), so
upstream's own `install.py` / `start.py` installs it. This needs no separate `uv` or `pip` step, unlike `tools/play.py`
today. Then copy the built pack. Players start with `run_server.bat`, never the .exe (Q2).

---

## 5. Hook interface (the seed of the maintainer issue)

Today `apply.py` makes 53 exact-text edits in 11 upstream files: buildings.py 20 (4 of them the far-landmark
edits), blockworker.py 7, earthd.py 6, vegetation.py 5, nightlights.lua 5, sea.lua 4, roads.lua 2, and one each in
surface.py, townentry.py, trees.lua and waterguard.lua. Grouped
by what a regional module needs:

| # | Hook (proposed name) | Where today | Called with → returns |
|---|---|---|---|
| **Buildings (minimum for any city pack)** ||||
| H1 | `region.claim(attrs, lat, lon)` | `buildings.py` STAMP before `plan()` | marks a footprint as the region's (location, part, neighbour count) |
| H2 | `region.footprints(frame, box, own, min_size)` | INIT of `tile_buildings` (`standalone`) | extra rings and attrs the map lacks |
| H3 | `region.landmark(frame, cx, cy, e, n)` | before `hh_` (SCL_LM), plus `ROAD_PASSAGE_SKIP_ATTRS` and `clearable` | a key: the footprint is one whole model, not split or cut back |
| H4 | `region.adapt(spec, attrs, lat, lon)` | end of `plan()` (after `francehouses.adapt`) | spec with `spec.region` set, or unchanged |
| H5 | `region.draw(mesh, spec, gmin, gmax, mats, mode)` | `build()` and `collision_mesh()` | draws instead of upstream when `spec.region` is set |
| H6 | `region.materials()` and a materials file list | `LOOKS` plus `SKY_WALL_DAY`, `Spec` slots, `roads.lua` list | materials to register; Lua loads every region's `main.materials.json` |
| H7 | `region.far(spec)` | `far_landmarks_patch.EDITS_FAR` (4 edits) | lite model in far packs and skyline instead of a box |
| **Building extras** ||||
| H8 | `region.doors(spec, gaps)` / `region.after_tile(items)` / `region.keeps_fence(spec)` | `doors()` (3 edits) | front walls: measured gaps, then the whole tile, and no stock fence on ours |
| H9 | `region.on_bridge(spec, decks)` | after `spec.gring` | a landmark laid onto upstream's decks |
| **Public space** ||||
| H10 | `region.ground(idx, lat, lon, stage)` stage ∈ {under_roads, over_plazas} | `surface.py`, `blockworker.py`, `earthd.py` | terrain layer index |
| H11 | `region.dem(z, la, lo)` | `blockworker` yards | ground heights (level plazas) |
| H12 | `region.trees(items)`, `region.tree_cell(veg, key)`, `region.tree_groups(rows)` | `vegetation.py` (5 edits) | regrouped, added trees; extra Forest groups |
| H13 | `region.props(frame, box, elev, props, md)` | `blockworker`, `earthd` (`places.tile_rows`) | extra Forest rows (street kit), lens swaps |
| H14 | `region.road_mesh(mesh, frame, box, elev, origin, quad, md)` | 3 sites | paving merged into the road tile mesh |
| **Infrastructure** ||||
| H15 | `region.parapets(frame, parapets, chunks, md)` / `region.deck_mesh(...)` | 2 sites | split stock parapets, add the region's railing |
| H16 | `region.rail_mesh(mesh, frame, tx, ty, ground, md)` | 2 sites | elevated lines merged |
| H17 | `region.town_signs(rows, roads, frame)` | `townentry.py` | moved or dropped entry signs |
| H18 | `region.water(river, frame)` plus a Lua water look table | `earthd.py`, `sea.lua`, `waterguard.lua` | a look id per river |
| **Lua (data-driven, one generated file per region)** ||||
| H19 | `regions/<id>.lua` returning `{catalog, max_m, no_collide, night_sheets, lights, water_looks}` | `trees.lua`, `nightlights.lua` (6 edits), `sea.lua` | merged by upstream at load |

Shape of the proposal:
- Upstream adds `server/regions.py`. It loads region modules from a folder (`<data>/regions/*/region.py`, so the
  .exe can load them too) and calls each hook only if a region defines it. With no regions loaded, every call
  returns its input unchanged, so stock output stays byte-identical. Upstream's CI can prove that with its existing
  digest tests.
- A region may change nothing outside its own `claim` / `area` (our "byte-identical outside" rule, made a contract).
- Region assets (materials, textures, Lua tables) ship as a separate game mod zip. The Add-ons page already installs
  "beamng-mod" zips (`server/addons.py`), so a city pack could become an add-on kind.
- **Ask in two tiers.** The issue should ask for H1-H7 only (buildings: about 12 call sites, all in `buildings.py`
  plus `roads.lua`). H8-H19 are listed as "what Santiago also uses" for later.
- The .exe question: a region that needs shapely cannot run in the frozen app unless upstream bundles it or loads a
  region's own wheel folder. Name this openly in the issue.
- `blockworker.py` and `earthd.py` duplicate several sites (H10, H13, H14, H15, H16). A single upstream call point
  would halve the hook count.

---

## 6. Migration plan

Every step: project tests pass, `tools/check.py` passes (stock digests at La Moneda off, Maipú off and on), and
unless stated, **Santiago's own output is unchanged too**. Prove that with `tools/area_equiv.py` (all designs) plus
`build_tiles.py --digest` at Centro and Providencia with the module on. S under half a day, M about a day, L more
(agent time).

**Wait for the open-zones merge first.** Branch `worktree-agent-a4187ebbc21b057a1` (commit 0fd35f4) changes
`scl/area.py` (`zones(cadastre)`, new `zones_open.json`), `adapter/space.py:215` (`comunas_at`),
`scl/assets/zoning.yaml`, `pipeline/zoning.py`, `pipeline/open_data.py` (new), `tests/test_trees_comunas.py` and
`tools/classify_area_map.py` (new). The brief also mentions `scl/assets/area.json`. Steps 1, 2, 3 and the
`space.py` part of step 5 touch the same files, so start them after that merge. Steps 4, 7 (manifest draft) and 12
can start now.

| # | Step | Size | Notes / proof |
|---|---|---|---|
| 1 | **Pack root.** `scl/pack.py` with `root()` (env `BNE_CITY_PACK`, default `scl/assets`) and `load(name)` (YAML now, JSON later). Replace the 13 `ASSETS /` reads (`area, classify, corridor, design, frontwall, known, landmarks, signs/sign, supermarkets`, `space_kit/__init__`, `space.py:34`, `metro.py:24`, `bridges.py:28`). Move `lint.carriageways` to `mesh/geom.py`; move `far_landmarks_patch.py` into `adapter/` | S | After the merge. Pure refactor |
| 2 | **Local overlay.** `pack.local_root()` = `data/local/<id>/`. `known.py`, `area.py` and `corridor.py` read `known.json`, `zones.json` and `heritage.json` from there. `apply.py --local` copies them into the dev server. Move today's files from `scl/assets/` (gitignored) to `data/local/scl/`, and the SII codes from `area.yaml` to `sii.yaml` there | S-M | Digest unchanged with the overlay present. Without it, equal to `BNE_SCL_SII=off` today |
| 3 | **Open known.** `pipeline/runtime.py` also writes `known_open.json`: the landmark key, OSM levels, OSM start_date and `FIXES`, with the neighbour fill from those alone (no `exp_*`, no `sii_*`). `known.at()` takes the overlay record when allowed, else the open one | M | Changes the no-cadastre setup's output (more facts than "landmark only"). Not stock output: `check.py` stays green. Record the before/after in `docs/ab/` |
| 4 | **Heritage and CMN** | S (decision) | `heritage.json` and the CMN input of `zones_open.json` need a licence answer or an OSM stand-in (`heritage=*`, `historic=district`). Blocks shipping `zones_open.json` (Q3) |
| 5 | **Values out of code** (section 2 table): chains, landmark defaults, front-wall bands, night regexes to sheet keys, tree groups and heights, paving priority, metro dimensions, lights, water look, `materials_order` | M (5 sub-commits of S) | Values moved, not changed: digests identical. `space.py` part after the merge |
| 6 | **Move Santiago into `packs/santiago/`** with `git mv` (assets, `pieces_*.py`, `textures/bands/*` except `_base`, `space_kit/{pieces,trees,tree_tex}.py`, pack tests). The pieces and bands loaders scan the pack's `code/`. Update `CLAUDE.md` commands, READMEs and `area_interface.md` | M | Texture export: same `export_hashes.json`. Tile digests identical |
| 7 | **Manifest and validator.** `pack.yaml` (section 3). `tools/validate_pack.py`: area valid, no overlapping packs, every referenced archetype, band, material and landmark exists, landmark match points inside the area, attribution present, no `private` names, sources cover every file | S-M | Can be drafted now. Wire it in after step 6 |
| 8 | **Pack build.** `tools/build_pack.py` → `out/pack/santiago-<v>/`: YAML compiled to JSON, run-time code, mod assets from the existing export, generated `cityAssets.lua`, `pack.json` with hash. `pack.load` prefers JSON | M | Digest from the built pack = from the source pack. PyYAML no longer imported at run time (a test imports the run-time modules with `yaml` blocked) |
| 9 | **Neutral glue names.** `adapter/santiago.py` → `adapter/city.py` (installed `bnecity.py`), `sclspace/sclbridges/sclmetro` → `cityspace…`, `santiagoAssets.lua` → `cityAssets.lua`, `spec.scl` stays internally. `BNE_CITY*` aliases of `BNE_SCL*`. Install cleans the old names | S-M | `apply.py` edits change text only. Upstream tests on a fresh patched clone |
| 10 | **Player installer.** `install.py` in the built pack: find or download the source zip of a tested tag (`pack.json upstream.tags`), run upstream `install.py --user-dir … --yes`, apply the patch (including `requirements.txt` + shapely), copy the pack, merge `textures.fragment.json`, run modtextures, smoke-import. `uninstall.py`: `git checkout` / re-unzip the touched files, remove our folders. Starting the .exe also restores stock | M-L | Dry run on a clean folder and on a second Windows user. Linux untested (Q6) |
| 11 | **Release gate.** One script: tests on Python 3.10 and 3.12, `check.py`, validator, a private-data scan of the built pack (file names in `private`, SII and exposure column names such as `sii_`, `exp_year`, `rol`, `avaluo`), size report, `ATTRIBUTION.md` generated from `sources` | S | Run before every release zip |
| 12 | **Hook issue draft** from section 5 (H1-H7 asked, the rest listed), with the diff against the pinned tag and the byte-identical proof | S | Can start now. Open the issue when the pack is public (the user's plan) |

Twelve steps, about 7-9 agent-days in total. The release needs steps 1-3, 5-8, 10 and 11, plus step 4's
decision. Step 9 is cosmetic and could come after the first release.

---

## 7. Risks and open questions

**Risks**
- **Look outside the corridor without the SII.** The release has no cadastre facts, so it depends on the quality of
  `zones_open.json` and `known_open.json`. Nobody has seen that look in game yet. An A/B drive of "nocadastre" vs
  "complex" should come before the release.
- **The .exe overwrites our mod.** A player who starts the .exe gets stock Santiago back (harmless, but confusing).
  The README must say "start with `run_server.bat`".
- **Upstream moves on.** Players on a newer release need a second install folder at our tag. Every new tag needs the
  patch re-checked.
- **Determinism across machines.** Unpinned numpy and Pillow come from upstream's requirements. Same as stock, but
  our paving and mask code also depends on shapely and Pillow bits. Pin shapely, and test one tile digest on a
  second machine.
- **Size.** 314 MB of texture sources plus the DDS made at install. Half-size textures would roughly quarter this.

**Questions for the user**
1. Is the local overlay at `data/local/scl/` the right home, or keep the gitignored files in `scl/assets/` (as
   now) with only the build excluding them?
2. Source install only for release 1 (the .exe cannot be patched), with a two-folder setup documented?
3. CMN heritage polygons (in `heritage.json` and as an input to `zones_open.json`): ask CMN or datos.gob.cl for
   terms, or replace them with OSM heritage tags?
4. Shop signs carry real shop names from OSM and Overture (about 31k). STATUS says "parody names for brands". Does
   that cover chain names on signs (pharmacies, banks), or only supermarkets and malls today?
5. Ship the `generic` kit variant as a player option, and leave out `v1`?
6. Linux players: support in release 1 or Windows only?
7. The `scl` / `bne_scl_` names: keep them for good, or rename before the first public release (cheaper now than
   after players have caches)?
