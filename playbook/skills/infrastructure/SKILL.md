---
name: infrastructure
description: "Decide and build a city's infrastructure features beyond buildings: elevated metro viaducts and stations, bridge railings, river look, an airport outside the main area. Use when a city has such a feature that upstream does not draw its way; read the Status section first, most of it is Santiago code today."
---

# Infrastructure: viaducts, bridges, rivers, airport

## Read this first
Landmarks and infrastructure are different jobs (`docs/decisions/018-landmark-vs-infrastructure.md`). A **landmark** is
one named structure modelled on its own footprint (the `landmarks` skill). **Infrastructure** is a
network or a class handled by one rule. This skill covers four infrastructure features. **Today each is a Santiago
module in `adapter/`, not an engine feature driven by pack data.** The skill says what is reusable and what a second
city must write. If your city's feature is one named bridge or one airport terminal, it is a landmark, not this.

All four sit where upstream code changes quickly (`deck_mesh`/`parapets`, `rail_mesh`, `sea.lua`). Upstream already
draws rail beds, stations, platforms, catenary, and bridges by many authors (#1106, #1587, #1605, #990); the
overlap table (`docs/release/upstream_landscape_2026-12-03.md` section 5) puts these **out of the first upstream ask**.
Keep each one behind its own switch so a rebase can drop it.

## 1. Elevated metro (`adapter/metro.py`, data `packs/scl/metro.json`)
- **Data** (`pipeline/metro.py`; `.venv\Scripts\python.exe -m pipeline.metro fetch` then `build`): OSM `railway=subway`
  ways inside the area that are bridges (`bridge=*` or `layer >= 1`), plus the stations on them
  (`railway=station`, `subway=yes`). A line's two tracks (two ways about 4 m apart) are averaged into **one**
  centreline (resampled at 4 m), so one deck on one row of piers carries both. Output keeps the ODbL attribution.
- **Model**: a precast box-girder deck (two tracks, parapets), single central piers every `SPAN_M` (36 m), each slid up
  to 12 m along the line off any carriageway or left out, an abutment at a line's end; stations 120 m long with a
  curved roof and covered walkways to stair towers placed on the first pavement off the carriageways. Rail level is
  `RAIL_H` (9 m) over the smoothed ground. Every piece is placed by arc length from the line's start, so each tile
  draws the same pieces: a piece belongs to the tile holding its point. Detail comes from the `bne_urbiq_scl_metro`
  sheet's `mt_*` bands, one quad per face, to keep the tile budget.
- **Hook**: `with_metro()` merges its mesh into the road tile's railway mesh (installed as `server/sclmetro.py`).
  The `simple` tier does not draw the Metro (`packs/scl/tiers.yaml`).
- **Check**: `packs/scl/tests/test_metro.py` (every slice, pier and station piece is drawn by exactly one tile,
  deterministic, inside the budget). `tools/metro_tiles.py` for a tile report.

## 2. Bridge railings (`adapter/bridges.py`, `packs/scl/bridges.yaml`)
- Inside the area, the New Jersey parapets upstream draws on **ordinary road decks** give way to the city's railing: a
  low plinth, see-through bars (a band of the pack's railing sheet at half scale) and square pillars every
  `pillar_every_m`. The deck, slab, girders and piers stay upstream's.
- `split(frame, parapets, chunks, md)` returns the parapets upstream keeps and the runs we draw; `dress()` adds our
  mesh. `skip_ways` lists OSM way ids left to upstream (the bridges that are landmarks); `keep_classes` the road
  classes that keep jersey barriers (motorway and trunk viaducts).
- **Landmark bridges** (three named Mapocho bridges) are separate pieces laid onto the road decks through their
  outline; they appear in `skip_ways`, which must be kept in step by hand (a risk; add a test that fails when a
  landmark bridge's way is missing from the list).
- Check: `packs/scl/tests/test_bridges.py`. Output with the module off or outside the area: the very same list and mesh.

## 3. Rivers
`adapter/space.py` `river_msg` appends a flag to upstream's river message when a river runs through the area, and
`adapter/apply.py` patches `sea.lua` so flagged rivers get a silty grey-brown, opaque look (`RIVER_BROWN`: base and
underwater colour, clarity, fog density). The colours are **constants inside `adapter/apply.py`**, not pack data, and the
patch edits an upstream Lua file that churns. If a second city wants a river look, the minimum is one flag and one
colour table in the pack; ask upstream for that as data rather than adding a second patch.

## 4. Airport outside the main area (decisions `025`, `027`)
An airport can sit outside the comunas the pack draws. The engine's answer is a **landmark-only patch**: a polygon
listed under `landmark_only:` in `area.yaml` (made by `tools/landmark_area.py` from an OSM relation) inside which only
landmarks are drawn; archetypes, zones, trees, paving, bridges and the Metro still stop at the area's edge
(`urbiq/area.py` `in_landmark_area`, `landmark_allowed`). Santiago's airport later turned out to lie inside a 15th comuna,
so the patch is empty today and kept as the worked example (`packs/scl/area_landmark_only.json`,
`packs/scl/tests/landmarks/test_scel.py` proves it by carving the aerodrome out). The terminals, tower and piers are
landmarks (see `landmarks`).

## Steps, for any of the four
1. Decide: landmark or infrastructure; which tier (`simple` leaves most of this out, `complex` adds it).
2. Check upstream `dev` for the feature before writing code (rails, bridges and river water change often).
3. Write data into `packs/<id>/` (centrelines, ways lists, constants) and the model constants next to it.
4. Make the module return its inputs untouched outside the area and with the switch off; test that.
5. Add a test per key that changes the output (`tests/test_dead_config.py`), and a budget test (triangles per tile).
6. `.venv\Scripts\python.exe adapter/apply.py`, `tools/check.py`, then render and drive.

## Done when
- The feature's tests pass: `.venv\Scripts\python.exe -m pytest -q packs/scl/tests/test_metro.py packs/scl/tests/test_bridges.py packs/scl/tests/landmarks/test_scel.py`
  and `tools/check.py` (stock digests unchanged outside the area).
- Tile budget kept (about 0.5 s and 5-13k triangles per 256 m tile): `tools/budget_report.py <dir>` over a `tools/build_corridor.py` run
  (corridor-shaped, Santiago-wired).
- Verified in game by the user: pier placement against real traffic lanes, station clearance for lorries, railing
  colour and the look of the river from the road.

## Must not
- Change anything outside the area or with the switch off.
- Draw an element from restricted sources: line and bridge data comes from OSM, shapes from several references.
- Edit upstream beyond the existing hook sites; a new patch is an engine decision, not a pack change.
- Put a landmark's bridge in the generic railing, or the other way round.

## Status
- **Standard now:** the landmark-only patch (`urbiq/area.py`, `tools/landmark_area.py`) and the tier switch.
- **Santiago-wired, and not reusable by editing pack data:**
  - `adapter/metro.py`: all dimensions are module constants (`DECK_W`, `RAIL_H`, `SPAN_M`, ...), the `mt_*` bands and
    the `bne_urbiq_scl_metro` sheet are Santiago's, and the data step (`pipeline/metro.py`) merges tracks and
    `BORDER_M` handles Vicuña Mackenna's median being a municipal border. It is a viaduct-and-station generator for
    one kind of line (twin-track precast, central piers). Moving the constants into `packs/<id>/metro.yaml`
    (`docs/ARCHITECTURE.md` "Target" step 4) is planned, not done.
  - `adapter/bridges.py`: the algorithm is generic (replace parapets on ordinary decks by a railing), but the railing
    design, `skip_ways` and the module name are Santiago's; the config is already a pack file.
  - Rivers: colours in `adapter/apply.py`.
  - The airport: nothing city-specific in the mechanism; the nine landmarks are Santiago's.
- **A second city needs:** a decision for each feature (many cities need none); its own railing and viaduct design
  (new code in its pack, copying the module's structure); its data via a pipeline script with its own OSM filters;
  neutral installed module names (`sclmetro.py`, `sclbridges.py` are still Santiago's); and a pack-manifest entry
  so the validator knows which files these features read.
- **Open:** how much of metro/bridges/rivers upstream wants in core as hooks (our message to them says these can wait);
  whether the metro should be a landmark-class feature per station rather than a generator.
