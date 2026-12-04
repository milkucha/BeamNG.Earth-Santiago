---
name: public-space
description: "Draw a city's public space on top of BeamNG.Earth: street-furniture kit (benches, lamps, railings, fountains, monuments), paving of plazas, pedestrian streets and park paths, park lawns and groves, with no houses inside parks. Use when streets, plazas and parks should look like that city's."
---

# Public space: kit, paving, plazas, parks

## Purpose
Upstream draws mapped lamps, benches and bins with stock shapes, paints plazas with one paving, and paints parks LAWN
(then turns every LAWN sample whose satellite pixel is not green into bare dirt). This skill adds the city's own
pieces and ground **from OSM alone**, in the pack's area, and leaves everything else as upstream does it. Upstream
tree work is in the `vegetation` skill; shape registration is #1232 (see Status).

## Inputs
- OSM (ODbL) via the pipeline's scoping data (`data/public_space/`): parks, gardens, plazas, pedestrian streets and
  areas, `highway=footway|path|cycleway`, benches, street lamps, fountains, monuments and artworks, `barrier=fence`
  along parks. Overture points for fountains and artworks (ODbL parts). Building footprints (to cut paving and measure
  street widths).
- References to look at (Commons, Mapillary; look-only, nothing ships) for the shapes of the kit and the paving.
- Sentinel-2 cloudless composite (EOX 2023) from the server's imagery cache, only to measure how green each park is;
  the share is kept, no pixels.

## Steps
1. **Build the data.** Run from the worktree root with the main checkout's `.venv`:
   - `.venv\Scripts\python.exe -W ignore -m pipeline.space_data` -> `packs/scl/space/` (`kit.json`, `kit_meta.json`,
     `paving.json`, `lawns.geojson`, `flowerbeds.geojson`, `plazas.geojson`, `pedestrian_streets.geojson`,
     `paths.geojson`, `trees*.json`, `counts.json`). Deterministic, no network. Formats: `packs/scl/space/README.md`.
   - `.venv\Scripts\python.exe -m pipeline.space_ground` -> `ground.json` (parks, the median and pedestrian streets,
     clipped to the area so the server needs no area test; also the tree-mix zones).
   - `.venv\Scripts\python.exe -W ignore -m pipeline.parks` -> `parks.json` (outline, `cover` = share of the park the
     footprints take, `green` = share of lawn pixels that pass upstream's photo test).
2. **Design the kit.** Pieces are script-built meshes (`packs/scl/code/space_kit/pieces.py`): near and far LOD plus a
   collision mesh. Conventions: metres, z up, origin at the base centre, a bench faces -y, a lamp arm reaches -y, a
   railing panel runs along +x from 0 to `length_m`. Draw each as a **type** from several references, not a copy of one
   object. Santiago's set: two benches, two lamps (`farol` for streets, `avenue`), a park railing, a bollard, four
   fountains, standing and equestrian monuments, an obelisk. Keep it small: upstream draws the common things.
3. **Build the kit.** `python tools/build_space_kit.py [--obj out/space-kit/kit.obj]` writes a DAE per piece,
   `main.materials.json` and `kit.yaml` (catalog: height, draw distance `max_m`, `collide`, `spacing_m`, `length_m`,
   `radius_m`) into `packs/scl/space_kit/`, and prints triangles per piece (`cap()` is the budget). Tree shapes are
   built by the same call with `trees=True`; see `vegetation`.
4. **Map data groups to kit pieces** in `kit_aliases.yaml`: the data's generic groups (`bench`, `streetlight`,
   `scl_fountain`, `scl_monument`) to the kit's, a list meaning "one of these by a hash of the item's id";
   `items:` pins one OSM id to a named piece (a monument whose hashed pick was wrong). The same file renames paving
   materials.
5. **Paving.** `paving.json` areas (plazas, pedestrian areas; building footprints cut out) and paths (park paths,
   width from the `width` tag else footway 3 / path 2 / cycleway 3 m). Materials are sheets of the pack
   (`packs/scl/sheets/tiles_paving.yaml`, textures drawn by script). `with_paving` in `adapter/space.py` builds the
   mesh and cuts it by the carriageways; mapped plazas are levelled to a fitted plane (`level`; `BNE_URBIQ_FLAT=off`
   disables). Pedestrian streets are also painted PAVERS on the terrain, inset 1 m so the paint stays under the mesh.
6. **Parks.** Three rules, all in the pack's files (`packs/scl/space/parks.yaml`; decision `026-parks.md`):
   - **No houses in parks.** A footprint with no class and no name, small (<= 200 m2, <= 2 floors), inside an OSM
     park, garden or recreation ground whose footprints cover <= 10 % of it, is left to the stock generator
     (`rules.yaml` `park`, `urbiq/parks.py`). `toilets`, `pavilion`, `gazebo`, `pergola` are skip classes. A footprint
     with a class or a name keeps its archetype.
   - **Dry parks are GRASS, not LAWN.** A park of kind `park`, >= 5000 m2, not housing, with under 60 % green lawn
     pixels is painted GRASS (never turned to dirt). `grass.max_green`, `grass.min_m2`.
   - **Bare lawns get groves.** `urbiq/parkfill.py`: a world-fixed lattice (`spacing_m`) jittered by a hash of its
     index, a coarse lattice of groves (`grove_m`, `grove_share`, `p_grove`) and clearings (`p_open`), only on open
     lawn shrunk `inset_m` from paths and walls, only where fewer than `max_near` canopy or mapped trees stand within
     `near_m`. A lush park gets almost none of ours. A pure function of position: neighbouring tiles agree.
7. **Apply, check, look.** `.venv\Scripts\python.exe adapter/apply.py`; `tools/space_dump.py --lat <lat> --lon <lon> --name <name>` to inspect; a drive.

## How the runtime hooks in (`adapter/space.py`)
`ground_under` / `ground_over` (terrain paint before and after upstream's squares), `trees`, `veg_groups`, `cell`
(mapped trees upstream missed), `rows` (kit rows into road tiles' props; where both upstream and we mapped the same
lamp or bench within `SAME_M` = 1.5 m, ours is dropped, except benches, where ours replace upstream's), `dim_lenses`
(upstream's lamp lenses in the area renamed so a dimmer light applies), `with_paving`, `level`. Every one returns its
input untouched outside the area or with the module off. No kit item stands on a carriageway (a railing panel is tested
by its ends and middle). `BNE_URBIQ_KIT=generic` keeps all placement but uses stock shapes and materials
(`generic.yaml`; a kind with no stock shape is not drawn).

## Done when
- `.venv\Scripts\python.exe -m pytest -q tests/test_space_kit.py tests/test_space_integration.py tests/test_parks.py tests/test_park_fill.py tests/test_ab_kit.py packs/scl/tests/test_space_data.py packs/scl/tests/test_space_polish.py`
  pass. Each key of `parks.yaml` and `rules.yaml` `park` changes the output (a test, or `tests/test_dead_config.py`).
- Every kit piece within its triangle cap; `tools/check.py` clean; module off or outside the area: byte-identical.
- Renders of the kit (`--obj`, near and far) and of a plaza and a park before and after in the progress notes.
- Only the user can verify: how a park reads from the road (GRASS is taller and denser than LAWN: if a dry park
  looks like a meadow, lower `max_green`, or 0 turns the rule off), collision of the kit, and the lamp light at night.

## Must not
- Copy one real object's shape or use photo pixels; draw a type from several references.
- Invent items: every piece stands on an OSM or Overture feature (benches facing their path are placed, not made up).
- Put kit or paving on a carriageway, or change anything outside the area.
- Edit upstream or the engine; kit data goes in `packs/<id>/space/`, shapes in `packs/<id>/space_kit/`.

## Status
- **Standard now:** the data formats (`packs/scl/space/README.md`, `docs/scope/space_interface.md`), the build scripts,
  the placement and paving hooks, the park rules and the generic A/B are the engine's way and work from pack data.
- **Santiago-wired:** every piece in `pieces.py` and its textures, paving materials and names
  (`adoquin`, `maicillo`, `baldosa`), `PRIORITY` and `PAVERS_MAT` in `adapter/space.py`, Santiago's lists of palms and
  cypresses in `pipeline/space_data.py`, the median of the Alameda, and the `adapter/space.py` module name
  (installed as `sclspace.py`).
- **A second city needs:** its own pieces (new code in its pack), paving sheets, `kit_aliases.yaml`, a `generic.yaml`
  mapping to stock shapes (this alone gives a `simple` tier), and `parks.yaml` thresholds judged from its own park
  counts. The `pipeline` scripts still carry Santiago constants (`docs/ARCHITECTURE.md` "Target" step 8).
- **Upstream:** a partial overlap (mapped lamps, benches, regional poles). Shapes could go through #1232 when it
  merges (today `santiagoAssets.lua`). Rebase risk is in the road-tile and surface hooks.
- **Open:** whether the lamp-lens dimming should become a data table for upstream's `nightlights.lua` (its code
  changes fast on `dev`).
