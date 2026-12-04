---
name: vegetation
description: Give a city its own tree mix and tree shapes (which species stand where, what they look like) on top of BeamNG.Earth's canopy trees, without moving or removing upstream's trees. Use when a pack must make the trees of a city read as that city.
---

# Vegetation: the city's tree mix and shapes

## Purpose
BeamNG.Earth places trees where the satellite canopy model sees them, and picks a stock species group per climate. A
city is recognised partly by its trees (plane avenues, jacarandas, Canary palms in a square). This skill replaces only
the **species group and the shape** of the trees upstream already places inside the pack's area, adds the mapped
trees upstream missed, and leaves everything outside the area untouched.

Complement, don't replace: upstream keeps the number and position of its canopy trees. We change what each one is.

## Inputs
- OSM `natural=tree` nodes and `tree_row` ways (open data, ODbL), taxon from the tags.
- A written source for shares: a published street-tree survey of the city. Santiago used Hernandez (2016) and
  Hernandez and Villasenor (2018), cited in the header of `packs/scl/space/trees.yaml`. Per-district shares are the
  author's estimates from the survey; say so in the file.
- Species skeletons: EZ-Tree (MIT) grows branch skeletons from parameters; a pack describes each species in
  `packs/scl/space/tree_models.yaml`.
- The area's districts (`urbiq/area.py`) and the ground file's zones (squares, hills).

## Steps
1. **Collect mapped trees.** `pipeline/space_data.py` writes `trees.json` (`[lon, lat, height_m, taxon]`, tree rows
   expanded at their `spacing` tag), `trees_class.json` (plane | palm | eucalyptus | cypress | pine | other_broadleaf)
   and `trees_flagged.json` (avenues known to be tree-lined where OSM has few trees; flags only, **no points are
   invented**). Command: `.venv\Scripts\python.exe -W ignore -m pipeline.space_data`.
2. **Write the mix** in `trees.yaml`: `taxa` (genus, species or leaf type -> group), `mix` (zone or district -> group
   shares; `default` for the rest; shares need not sum to 1), `groups` (our group -> list of `[shape path, height m]`),
   `match_m` (a canopy tree takes the taxon of a mapped tree this near; OSM points sit about 7 m off canopy tops) and
   `clear_m` (a mapped tree with no canopy tree this near is added).
3. **Choose groups.** Use upstream's stock groups where they fit (`deciduous`, `palm`, `eucalyptus`, `pine_west`,
   `poplar`) and add your own only for the city's signature trees. Santiago adds five: `scl_plane`, `scl_jacaranda`,
   `scl_street` (small street trees), `scl_native`, `scl_cypress` (this one reuses a stock Italian cypress shape).
   Our group names are appended after upstream's list (`TREE_GROUPS` in `adapter/space.py`, **append only**, because
   the index is written into tile data).
4. **Describe the shapes** in `tree_models.yaml`: per species the bark and leaf textures, `lods` triangle caps
   `[near, mid, far]`, crown parameters (`clear_m`, `spread`, `fork`, `squash`, `irregular`, `card`, `girth`) and the
   `ez` skeleton options. Several variants per group at different heights; a mapped tree's height picks the nearest.
5. **Grow and build.** `python tools/build_trees.py [--skeletons <ez-tree package>] [--obj out/trees/trees.obj]`.
   `--skeletons` regrows the skeletons (needs Node; they are kept in `tools/tree_skeletons/`); without it the kept
   skeletons are meshed. It writes a DAE per variant, bark and leaf textures (drawn by script in
   `packs/scl/code/space_kit/tree_tex.py`, no photo pixels) and materials into `packs/scl/space_kit/`, and prints
   triangles per LOD. The stock large oak is about 5200 / 3700 / 2400 triangles: stay under it; a tile has a budget
   (5-13k triangles per 256 m tile, `docs/decisions/002`).
6. **Fill bare parks** (optional): see `public-space` (parks). The planted trees enter as ordinary deciduous items
   and step 2's mix regroups them.
7. **Apply and look.** `.venv\Scripts\python.exe adapter/apply.py`, then render the shapes (`--obj`, `tools/render/`),
   then a drive in game.

## How the runtime decides (`adapter/space.py`)
For each canopy tree inside the area (bushes, rocks and far clumps are skipped): a mapped tree within `match_m` gives
its taxon's group; else the zone's mix (square, hill), else the district's, else `default`, picked by a hash of the
position (`_u(lat, lon, 7151)`): the same tree gets the same species from every tile. Outside the area, or with the
module off, the function returns the very object it got. `BNE_URBIQ_KIT=generic` swaps each of our groups for a stock
one (`packs/scl/space/generic.yaml` `trees`), placement unchanged: the A/B setup and the stand-in of the `simple` tier.

## Relation to upstream (open PRs: check `dev` before relying on any)
- **#1545** (regional species by climate; open; the maintainer wants the logic in Rust with no Python twin): it picks a
  stock species per climate. Our mix is the same idea per district. Plan: once #1545 merges, express the mix as data
  for its `regional_groups` and keep only the taxon match and the shapes on our side. Not done.
- **#1232** (shape registration, `trees.register(owner, groups)`; open draft): the way to ship our shapes without
  patching `trees.lua`. Today `santiagoAssets.lua` (installed by `adapter/apply.py`) registers ours. Plan: move to
  #1232's API when it merges. Rebase risk sits in `vegetation.py` and `trees.lua`.
- Upstream's species work needs rasters (climate, land cover). Ours needs none: a table by district.
(Overlap table: `docs/release/upstream_landscape_2026-12-03.md` section 5.)

## Done when
- `.venv\Scripts\python.exe -m pytest -q packs/scl/tests/test_trees_models.py packs/scl/tests/test_trees_comunas.py tests/test_tree_hash.py`
  pass (shapes within LOD caps, hash stable, every district in the mix reaches the output).
- Every key of `trees.yaml` and `tree_models.yaml` changes the output (a test or `tests/test_dead_config.py`).
- `tools/check.py`: with the module off, or outside the area, upstream's tile is byte-identical.
- A render of each variant per LOD and the triangle counts are in the progress note.
- Only the user can verify: how the crowns read from a car at speed, and the framerate on a dense avenue.

## Must not
- Move, delete or add canopy trees inside the area, other than the mapped ones of step 1 and the park fill.
- Invent trees on avenues just because they are known to be tree-lined (flag them, as `trees_flagged.json` does).
- Use photo pixels in bark or leaf textures; photos are references to look at.
- Edit the engine or `trees.lua`; the hook sites are the adapter's.
- Reorder `TREE_GROUPS`.

## Status
- **Standard now:** the mechanism (taxon match, zone/district mix, hashed pick, append-only group list, generic A/B)
  lives in `adapter/space.py` and is driven by the data in `packs/scl/space/`.
- **Santiago-wired:** the five groups' names are hard-coded in `adapter/space.py` (`TREE_GROUPS`) and in the Lua
  catalog; the species recipes (`packs/scl/code/space_kit/trees.py`, `tree_tex.py`) are code, not data; the shares are
  estimates from a citywide survey; `in_corridor` and `comunas_at` use Santiago's area.
- **A second city needs:** its own survey (or a documented estimate), a short list of signature species, per-species
  EZ-Tree parameters and textures (new code in its pack), and its group names declared in the pack instead of in the
  adapter (open: `docs/ARCHITECTURE.md` "Target" step 4). A city whose trees upstream already gets right can stay at
  `mix` over stock groups, with no custom shapes.
- **Open:** how #1545's rasters and our table should be reconciled; whether #1232 lets a pack register groups at
  install time without a Lua file of ours.
