# Public space: the interface between the agents

Owner: agent 1 (integrator). Agents 2 (data), 3 (3D kit) and 4 (paving textures) write to these formats; agent 1
reads them in `adapter/space.py` and places them. Ask for a change in your report; do not change the format alone.
A copy lives at `MAIN\out\space-interface.md`.

General rules
- Positions in the runtime files are **WGS84 lon, lat** (degrees), never metres in some frame: the server converts
  them to each tile's frame. Ground height comes from the server (the graded ground), never from the files.
- Yaw: degrees **counter-clockwise from +x (east)**, the server's convention (trees.lua negates it for the engine).
- All runtime files live in the `scl/` tree, so `adapter/apply.py` copies them and their hash keys every cache.
- Every file is optional. A missing file means "nothing of that kind"; agent 1 uses stub data until it exists.
- Only items inside the corridor are drawn (agent 1 filters by `scl.corridor`); you may export the margin too.
- Every random choice is a hash of the item's own id or position (same look from any tile, any session).

## What agent 1 emits upstream (for reference)
Forest rows `[group, x, y, z, yaw, scale, height, rank]` in the anchor frame (`trees.lua` tile rows). `group` is a
`trees.lua` CATALOG name: a stock one (`bench`, `bin`, `streetlight`, `palm`, ...) or one of ours (`scl_*`, from
`santiagoAssets.lua`, which agent 1 generates from `kit.yaml`). `height` m picks the variant nearest it and scales
it; `rank` in [0, 1) thins far away (low rank = shown farther). `scale` is only a sign flag upstream: use 1.0.

## Agent 2: data (`pipeline/space_*.py` -> `scl/assets/space/`)
Agent 1 owns `scl/assets/space/ground.json` (tier A, made by `pipeline/space_ground.py`). Agent 2 writes:

`scl/assets/space/trees.json` — mapped trees (OSM `natural=tree`, tree rows expanded at their spacing):
```json
{"version": 1, "points": [[lon, lat, height_m, "taxon"], ...]}
```
`height_m` 0 if unknown. `taxon`: OSM `genus`, else `species`, else `taxon`, else `leaf_type` (`broadleaved` /
`needleleaved`), else "". Agent 1 maps taxa to groups (`scl/assets/space/trees.yaml`).

`scl/assets/space/kit.json` — street-kit items and lines:
```json
{"version": 1,
 "points": [["group", lon, lat, yaw_deg, "id"], ...],
 "lines":  [["group", [[lon, lat], ...], "id"], ...]}
```
`points`: fountains, monuments, statues, benches, lamps, bollards, bins (group = a `kit.yaml` group or a stock
one). `lines`: railings, low walls, hedges, bollard rows; agent 1 lays the group's piece every `length_m` (from
`kit.yaml`; for a point group, `spacing_m`). `id`: the OSM/Overture id (the hash seed).

`scl/assets/space/paving.json` — paved surfaces drawn as a mesh over the terrain:
```json
{"version": 1,
 "areas": [["material", [ring_outer, ring_hole, ...], "id"], ...],
 "paths": [["material", width_m, [[lon, lat], ...], "id"], ...]}
```
ring = `[[lon, lat], ...]` closed (first == last). `material`: an agent 4 material name (below). Paths are park
paths and pedestrian streets with their drawn width (agent 2 estimates widths where OSM has none).

## Agent 3: the 3D kit (`scl/assets/space_kit/`)
- One `.dae` per shape in `scl/assets/space_kit/`, origin at the base centre, +z up, +x the shape's "along"
  (a railing panel runs along +x from 0 to `length_m`; a bench faces -y). Metres. A collision mesh in the DAE when
  it should collide.
- Materials named `bne_scl_kit_<name>`, defined in `scl/assets/space_kit/main.materials.json` (BeamNG v1.5
  material JSON as the mod's other `main.materials.json`), textures beside it, referenced as
  `/levels/beamng_earth/art/shapes/beamngEarth/scl_kit/<file>.png`. Agent 1's apply step copies the whole folder
  (but `kit.yaml`) to that mod folder.
- `scl/assets/space_kit/kit.yaml`, the catalog agent 1 turns into `santiagoAssets.lua`:
```yaml
groups:
  scl_fountain_round: {dae: scl_fountain_round.dae, height_m: 2.4, max_m: 600, collide: true}
  scl_railing_park:   {dae: scl_railing_park.dae, height_m: 1.1, max_m: 250, collide: true, length_m: 2.5}
  scl_lamp_farol:     {dae: scl_lamp_farol.dae, height_m: 4.2, max_m: 400, collide: true, spacing_m: 20}
```
`height_m`: the shape's real height (the row's height is set to it: no scaling). `max_m`: distance it shows to.
Keep each shape small (benches < 500 tris, a fountain < 3k with LODs if possible): dense plazas have hundreds.

## Agent 4: paving textures
Tile materials (1024 x 1024 repeating, `m` metres a repeat) in `scl/assets/sheets/tiles_paving.yaml`, named
`bne_scl_paving_<key>`, e.g. `bne_scl_paving_granite` (Plaza de Armas), `bne_scl_paving_baldosa` (red/grey
sidewalk tiles), `bne_scl_paving_adoquin` (setts), `bne_scl_paving_maicillo` (park gravel paths). If it is a bands
sheet instead, call it `bne_scl_paving` and say which band is which. The names are what `paving.json` uses.
The overlay mesh lies 4 cm over the terrain (z-fight margin), uv in metres / `m`.

## Names between the data and the kit
`scl/assets/space/kit_aliases.yaml` (agent 1) maps the data's generic names to the kit's: `scl_fountain`,
`scl_monument`, `scl_statue`, `bench`, `streetlight` to one of agent 3's groups by a hash of the item id, and
`bne_scl_paving_granite` to `bne_scl_paving_adoquin`. Keep emitting generic names; tell agent 1 when a name is new.
Mapped benches replace upstream's stock bench within 1.5 m; anything else upstream already draws there is kept and
ours left out.

## Files agent 1 owns (do not edit)
`adapter/space.py`, `adapter/santiago.py`, `adapter/apply.py`, `scl/assets/space/ground.json`,
`scl/assets/space/trees.yaml`, `scl/assets/space/kit_aliases.yaml`, `pipeline/space_ground.py`, `tests/test_space_integration.py`, generated
`santiagoAssets.lua`.
