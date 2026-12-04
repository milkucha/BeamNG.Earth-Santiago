> Superseded by `playbook/skills/pack-format` (what a pack is today, the scaffold and the validator). Kept as history.

# City pack format (proposal)

A city pack is one folder. The engine reads it and nothing else city-specific. Santiago becomes the first pack.
This is derived from the files that exist today; where a file does not exist yet it says "new". Nothing here is
implemented.

Updated 2026-12-03. Written on 2026-11-29; the later manifest, built-pack layout and overlay in
`docs/release/split_proposal.md` section 3 win where they differ. Current decisions that apply here:
- The engine (`urbiq/`) adds nothing on its own: every archetype, band, rule and landmark is pack content, and there is
  no engine library of generic façades or fallback presets (`docs/decisions/022-engine-pack-split.md`). The "presets"
  and "library" parts below are kept only as an open idea (`docs/ideas/beyond_santiago.md`).
- Packs live at `packs/<code>/` with an IATA-like city code: Santiago is `packs/scl/`. Materials are
  `bne_urbiq_<code>_*`, switches `BNE_URBIQ_*` (`docs/decisions/023-naming.md`). Today's code still uses `packs/scl/`
  and `bne_urbiq_scl_*`.
- Tiers are `simple` and `complex` (`docs/decisions/016-release-tiers.md`).
- Open data only (`docs/decisions/028-no-restricted-sources.md`): a pack uses no restricted source.

## Folder

```
packs/<code>/
  pack.yaml              identity, tier, upstream tag, CRS, attribution, licence notes      (new)
  area.geojson           the area: one Polygon (lon/lat). Replaces axis.json + buffer_m     (new)
  zones.geojson          zone polygons with an `id`; first match in `rules.yaml` order       (new; replaces `to:` refs)
  rules.yaml             classification rules (same schema as today's packs/scl/rules.yaml, zones by id)
  families.yaml          optional: family choice rows (today the `families:` block of rules.yaml)
  archetypes/*.yaml      pack archetypes; a name here overrides the library's
  sheets/*.yaml          pack sheets and tiles (same layout rules as packs/scl/sheets/README.md)
  presets.yaml           (open idea, not decided) library façade presets with overrides
  space/
    trees.yaml           tree mix: taxa -> groups, per-zone mix, east_lon style splits as zone ids
    kit.yaml             street-kit choice: group -> shapes (today kit_aliases.yaml)
    kit/                 DAE shapes (pack-made) or `library:` references
  frontwalls.yaml       optional
  landmarks/*.yaml       one file per landmark (same schema as today)
  chains.yaml            chain names -> neutral archetype or sign board (today supermarkets + BRANDS)  (new)
  adapters/              data-source adapters for this country (python, section "Adapters")
  data.yaml              what each pipeline step downloads for this city (bbox, source, release)  (new)
  tests/                 pack tests (assets load, every archetype named in rules exists, area is a Polygon)
  README.md
```
Not in the pack, never in git: `data/` (downloads), `out/` (textures, tiles). A pack may carry ODbL-derived files
(`space/*.geojson`) with the attribution in `pack.yaml`.

## `pack.yaml`
```yaml
id: scl                           # the city code: folder packs/scl/, materials bne_urbiq_scl_*
name: Santiago de Chile
tier: complex                     # simple | complex
engine: ">=0.1"
upstream: {repo: https://github.com/TecnaGamer/BeamNG.Earth.git, tag: v1.10.1-beta}
crs: auto                         # or EPSG:32719; auto = UTM zone of the area centroid
test_point: {lat: -33.4429, lon: -70.6506, note: La Moneda}   # stock digest is taken here, OUTSIDE the area if possible
attribution:
  - "© OpenStreetMap contributors, Overture Maps Foundation"
```
Today's equivalent: `config.yaml` (`corridor`, `upstream`, `limits`) and constants in `pipeline/common.py`.

## `area.geojson` and `zones.geojson`
- `area.geojson`: one Polygon, WGS84 lon/lat. The only place where the engine learns "inside". Santiago: the union
  of its 14 comunas (today `packs/scl/area.json`, from `area.yaml`; the corridor buffer stays as a helper for
  corridor-shaped areas).
- `zones.geojson`: FeatureCollection, each feature `{id, name}` and a Polygon. Done for Santiago since 2026-11-29:
  `urbiq/area.py` looks zones up by point (`docs/scope/area_interface.md`), from `zones_corridor.json` and
  `zones_open.json`, plus the hand-drawn `neighbourhoods.yaml`.
- Optional per-building offset to a "main street" (the `avenue_m: 70` rule) stays: the pack gives a list of avenue
  centrelines in `avenues.geojson` (new). Santiago's is the old axis.

## `rules.yaml`
Same schema as now (see header of `packs/scl/rules.yaml`): `min_area`, `avenue_m`, `tiers`, `skip_classes`,
`skip_names`, `global`, `heritage`, `zones`, `families`. Only two changes: `zones[].to` becomes a zone id of
`zones.geojson`, and `when` gains `zone:` everywhere. `skip_names` are in the local language. Archetype names must exist
in `archetypes/` of the pack (checked at load, as now).

## Archetypes and sheets
- Archetype schema: `packs/scl/archetypes/README.md` unchanged.
- Sheets: unchanged schema (8 bands of 512 px on 2048 x 4096). A band is drawn by a function in the pack's own python
  module (`code/bands/`). The canvas, primitives and noise it draws with are engine.

```yaml
# sheets/bne_urbiq_<code>_old_a.yaml
material: bne_urbiq_<code>_old_a
bands:
  - {name: my_band, draw: bands.my_band:draw}                      # own module in the pack
```

## Presets (open idea, not decided; conflicts with "no generic fallbacks in the engine")
`presets.yaml` picks region presets from the shared library (`urbiq/library/presets/<region>.yaml`):
```yaml
base: latin_american            # library preset family
use: {low: [plaster_row, shopfront], mid: [apartment_block], tower: [curtain_wall]}
palette: [[0.96, 0.84, 0.46], ...]
overrides:
  plaster_row: {bay_m: 3.2, shutters: false}
```
A preset is a list of archetype+family definitions generated from parameters. The library does not exist and is not
planned in the engine. A simple-tier pack draws its own archetypes, starting from a copy of another pack's if that
helps.

## Tree mix and street kit
- `space/trees.yaml`: today's schema. Replace `east_lon` by per-zone mixes (zone ids from `zones.geojson`). `taxa` maps
  OSM genus to a group; groups come from upstream's `trees.lua` catalogue or from the pack's `kit/` models.
- `space/kit.yaml`: today `kit_aliases.yaml` plus `space_kit/kit.yaml`. Maps data groups (`bench`, `streetlight`,
  `scl_fountain`...) to shape names. A city may use the engine's neutral shapes or its own.
- `data/` outputs of `space_data.py` (lawns, paths, plazas, trees, kit points) are built per city, not stored in the
  engine.

## Landmarks
Unchanged: `landmarks/<key>.yaml` with `name`, `overture_id`, `match [lat, lon]`, `bearing`, `floors`, `colors`, `parts`.
New: `pack.yaml` may list `landmark_sheets` (the `lm_*` sheets) so the exporter includes them. Piece types come from
the engine (`urbiq/landmarks/pieces*.py`) plus any `pieces_<city>.py` in the pack.

## Chains (`chains.yaml`, new)
```yaml
brands: [unimarc, lider, jumbo]          # chains and big brands get parody names; no logos
supermarkets:
  - {match: "^(supermercado )?unimarc", brand: liber, format: box}
  - {match: "jumbo", brand: jambo, format: big}
formats: {express: ground_band_only, box: archetype liber, big: archetype jambo}
```
Replaces `BRANDS` in `pipeline/shop_names.py` and the regex list in `pipeline/supermarkets.py`. Invented brand names
only, no real logos (brand-adjacent colours, decision 021).

## Adapters
A data adapter is a python module in `adapters/` that implements one interface. The engine calls only the interface.

```python
# adapters/<name>.py
class BuildingFacts:                       # one row per Overture/OSM footprint id the adapter could match
    id: str
    year: int | None
    floors: int | None
    material: str | None                    # adobe | masonry | concrete | steel | wood
    use: str | None                         # housing | commerce | office | industry | public
    height_m: float | None
    source: str                             # for the report

def fetch(area, data_dir) -> None           # download or locate raw files (may need a manual login step: say so)
def facts(buildings, data_dir) -> Iterable[BuildingFacts]
```
Adapters planned:
| Adapter | From today's code | Licence |
|---|---|---|
| `osm_tags` | tags already joined in `pipeline/buildings.py` | ODbL |
| `open_heights` | `pipeline/open_buildings_height.py` | CC BY 4.0 |
| `heritage` | OSM heritage tags (`heritage_osm.json`) | ODbL |
| `overture_places`, `osm_places` | `pipeline/shop_names.py` | ODbL |
The classifier reads year, floors, material, use where an adapter gives them. Merge order of conflicting values is
set in `data.yaml` (`facts_order`).

## `data.yaml` (new)
```yaml
bbox: auto                       # from area.geojson, plus margin
buildings: {source: overture, release: pinned-by-upstream}
osm: {admin_level: 8, tags: [...]}
facts_order: [osm_tags, open_heights]
heritage: {adapter: osm}
landmark_candidates: {wide_bbox: auto, names: [...]}      # replaces WELL_KNOWN / OVERPASS_NAMES
```

## Santiago as the worked example
| Today | In the pack |
|---|---|
| `packs/scl/area.yaml`, `area.json` | `pack.yaml`, `area.geojson` |
| `packs/scl/axis.json`, `zones_corridor.json`, `zones_open.json`, `neighbourhoods.yaml` | `avenues.geojson`, `zones.geojson`, `neighbourhoods.yaml` |
| `packs/scl/rules.yaml`, `zoning.yaml`, `tiers.yaml` | `rules.yaml` (+ `families.yaml`), `zoning.yaml`, `tiers.yaml` |
| `packs/scl/open_heights.json`, `heritage_osm.json` | same names in the pack |
| `packs/scl/archetypes/*`, `sheets/*`, `packs/scl/code/bands/*` | all in the pack (`archetypes/`, `sheets/`, `code/bands/`) |
| `packs/scl/landmarks/*`, `urbiq/landmarks/pieces_*` | `landmarks/`, `code/pieces_*.py` |
| `packs/scl/space/*`, `space_kit/` | `space/` |
| `packs/scl/frontwalls.yaml` | `frontwalls.yaml` |
| `pipeline/supermarkets.py`, `shop_names.py` constants | `chains.yaml` |
| `adapter/santiago.py` | engine glue under `urbiq` names, plus the pack id |

## Checks on a pack (the engine runs these at load)
1. `area.geojson` is a valid Polygon; zones lie inside it.
2. Every archetype name in rules exists; every band name exists in a sheet or a generator.
3. Every landmark `match` lies inside the area.
4. Attribution list is not empty.
