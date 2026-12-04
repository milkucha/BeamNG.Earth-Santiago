# Public-space data

Made by `pipeline/space_data.py` (`python -W ignore -m pipeline.space_data`, from the worktree root; reads
`data/public_space/` and `data/buildings/` of the main checkout, no network, deterministic) and `pipeline/space_ground.py`
(`ground.json`). Covers the Santiago area (the union of the 14 comunas, `urbiq/area.py`) and the old corridor (axis
+-600 m), each plus a 325 m margin, so every item is inside the area or a little outside it; the adapter tests a point
with `adapter/space.in_corridor`, which is `urbiq.area.in_area`. All coordinates are WGS84 `lon, lat`, rounded to
6 decimals (0.1 m). Yaw is degrees counter-clockwise from east (`docs/scope/space_interface.md`).

Data: (c) OpenStreetMap contributors, ODbL (Overpass 2026-11-27) and Overture Maps Foundation 2026-10-21.0 (ODbL
parts: fountain and artwork points). Derived files carry the same licence: attribute them when shared.

## Files in the interface formats (`adapter/space.py` reads these)
- `trees.json` `{"version":1,"points":[[lon,lat,height_m,"taxon"],...]}`: OSM `natural=tree` nodes plus `tree_row`
  ways expanded at their `spacing` tag (default 8 m for palm/plane, 7 m otherwise; a row point within 2 m of a
  mapped tree is dropped). `taxon` = genus, else species, else taxon, else leaf_type, else "".
- `trees_class.json` extra (same order as `points`): `classes` = plane | palm | eucalyptus | cypress | pine |
  other_broadleaf, and `source` = osm_tree | tree_row. Casuarina and Taxus count as pine, leaf_type palm as palm.
- `trees_flagged.json` avenues known to be tree-lined where OSM has few or none (Alameda median strips,
  Providencia both sides, Parque Forestal edge): centre lines with `mapped_trees_within_12m`. No points invented.
- `kit.json` `{"version":1,"points":[[group,lon,lat,yaw_deg,id],...],"lines":[[group,[[lon,lat],...],id],...]}`.
  Groups: `scl_fountain`, `scl_monument` (monuments, memorials, artworks, bandstands), `scl_statue` (artwork_type
  statue), `bench`, `streetlight`, `scl_railing_park` (lines: `barrier=fence` hugging a park, garden or square
  boundary). Yaw faces the nearest path/footway/pedestrian street (within 25 m benches, 30 m monuments), or the OSM
  `direction` tag on benches; 0 when unknown (`facing_known` false in `kit_meta.json`). Fountains and lamps: 0.
  Overture fountain and artwork points are included unless an OSM one lies within 15 m.
- `ground.json` (`pipeline/space_ground.py`): the parks, gardens and the Alameda median (`lawn_under`, `lawn_over`,
  painted LAWN on the terrain blocks) and the pedestrian streets at their width between the buildings (`pavers`), clipped to
  the area, so the server needs no area test; plus the zones of the tree mix (squares, cerros).
- `kit_meta.json` `items[id]`: kind, subtype, name, source, facing_known, area_m2 (pool polygons), railing fence_type.
- `paving.json` `{"version":1,"areas":[[material,[rings],id],...],"paths":[[material,width_m,[[lon,lat],...],id],...]}`.
  Plazas and pedestrian areas -> `bne_urbiq_scl_paving_granite`; pedestrian streets -> `bne_urbiq_scl_paving_baldosa`; park paths
  (2-4 m, `width` tag else footway 3 / path 2 / cycleway 3) -> `bne_urbiq_scl_paving_maicillo`. Areas have building
  footprints cut out.

## Extra GeoJSON (lon/lat polygons, richer attributes)
- `lawns.geojson` kind grass | park | garden | recreation_ground; `median` true for the Alameda strips ("Parque
  Central Alameda" and unnamed ones); `inferred` true when no grass is mapped in that park (park area minus paths,
  plazas, buildings, flower beds) and false for mapped `landuse=grass`. Parks that hold mapped grass are covered by
  those polygons only; parks that are paved plazas (Overture `pedestrian`, name "Plaza ...") give no lawn.
- `flowerbeds.geojson`, `plazas.geojson` (kind plaza | pedestrian_area), `pedestrian_streets.geojson`,
  `paths.geojson` (polygons of the same paths as `paving.json`).
- `pedestrian_streets.geojson` properties `width_m`, `width_method`, `width_note`: `osm_width` (width tag),
  `facade_gap_median` (rays cast both ways every ~4 m against the building footprints; median gap), `one_side_x2`
  (a facade on one side only, twice its distance), `default` (7 m, 5 m for pasajes). Clamped to 4-18 m (3-8 m for
  pasajes). The OSM lines that merely outline a plaza are skipped.
- `counts.json` counts per category (the whole area: 44,921 trees, 4,675 kit points, 5,227 paths).
- `trees.yaml` (hand-written): Santiago's tree mix by comuna and square, the taxa of mapped trees; `tree_models.yaml` the
  shapes of our tree models (`packs/scl/code/space_kit/trees.py`); `kit_aliases.yaml` the data's generic group and material
  names -> the kit's own.

## Limits
Park paths and railings need the parent park/garden to be mapped; Overture benches and lamps are not included
(upstream already draws them, so OSM-mapped ones may double up). Footpath polygons are cut by building footprints
only, not by roads (no road geometry here). Heights of OSM `height` tags are in metres or 0.

## Stock stand-ins
- `generic.yaml` (hand-written, not made by the pipeline): the stock trees.lua groups, stock props and stock materials
  the `simple` tier draws instead of ours (`BNE_URBIQ_KIT=generic`, `adapter/space.py`; the `lab-basic` setup too).
  Placement is unchanged.
