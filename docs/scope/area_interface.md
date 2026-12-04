# The area and its zones: interface for the follow-up agents (2026-11-29)

The Santiago module no longer works on "600 m round one axis". It works on an **area** made of map polygons and
classifies by **zone polygons**. This file is the contract: what the files are, how a zone is found, how rules
name zones, and how to add an archetype for a zone.

## Files

| File | What | In git |
|---|---|---|
| `scl/assets/area.yaml` | `area: comunas` (default) or `area: corridor` (the old pilot, reproduced exactly); the comunas | yes |
| `scl/assets/area.json` | GeoJSON, one feature: the union of the 14 comunas (OSM admin_level 8, ODbL), lon/lat | yes |
| `scl/assets/zones_corridor.json` | GeoJSON: the corridor's 10 zones (the 600 m corridor cut at the old chainages) | yes |
| `scl/assets/zoning.yaml` | how the zone polygons are made: the corridor cuts, the cell size, the urban-type criteria | yes |
| `scl/assets/zones_open.json` | GeoJSON: the rest of the area typed from open data only (`pipeline/zoning.py open`, `zoning.yaml` `open:`), read after the corridor's zones | yes (ODbL: OSM, Overture, OSM heritage) |
| `scl/assets/neighbourhoods.yaml` | 40 hand-drawn named areas (Yungay, Villa Frei, Bajos de Mena, ...) with a zone type, written from open knowledge; they win over `zones_open.json`'s cells. Predictions to score: `docs/zones/knowledge_predictions.md` | yes |
| `scl/assets/heritage_osm.json` | OSM heritage polygons of the area (ODbL); read by the classifier | yes |
| `scl/assets/open_heights.json` | per footprint: floors band from Open Buildings heights, tower floors (CC BY 4.0; `pipeline/runtime.py open_heights`); read with `BNE_SCL_OPEN=on` | yes |
| `scl/assets/rules.yaml` | archetype mix per zone type (`zones:`), `default_zone`, families per zone (`families:`) | yes |
| `scl/area.py` | run time: `in_area(lat, lon)`, `zone_at(lat, lon)`, `zones_at(lats, lons)`, `config()` | yes |
| `pipeline/area.py` | pipeline: `load_area_wgs()`, `load_area_xy()`, `bounds()`, `mode()` | yes |
| `pipeline/zoning.py` | writes `zones_corridor.json` and `zones_open.json` (run by `pipeline/runtime.py`) | yes |

## Zone schema
A zone feature's `properties`:
- `id`: unique, `<comuna slug>.<type>` (e.g. `nunoa.pericentral`) or the corridor zone's name (`centro`).
- `type`: the rules.yaml zone it takes (several polygons share one type).
- `comuna`: OSM name of the comuna (`null` for corridor zones).

Lookup: `scl.area.zone_at(lat, lon)` returns the properties of the **first** feature holding the point;
corridor zones come first, then the neighbourhoods and `zones_open.json` in file order. No feature: `None`, and `scl.classify.zone_of` gives
rules.yaml's `default_zone`. Test with `scl.area.in_area` first: zone polygons can reach 1 m past the area.

Zone types today: the corridor's 10 (`pajaritos` ... `los_dominicos`, unchanged) and 9 for the rest:
`old_centre`, `pericentral`, `estates_6080`, `poblacion`, `tract_9010`, `suburban`, `highrise_east`,
`highrise_new`, `industrial` (criteria: `zoning.yaml` `types`; first matching row wins).

## How rules reference zones
- `rules.yaml` `zones:` is a list of zone **types**, each with `known` (per floors tier), optional `avenue`
  (only where the corridor's axis is within `avenue_m`), and `unknown` (by footprint size). Same format as before;
  the `to:` key is gone (the cuts moved to `zoning.yaml` `corridor:`).
- `families:` rows: `when: {zone: [types...]}` matches the zone type; `when: {comuna: [names...]}` matches the
  comuna (OSM spelling, e.g. `Ñuñoa`). Every other `when` key is unchanged.
- `heritage:` applies only in the zone types listed in its `zones:` (the corridor's): a Zona Típica of the new
  comunas (Villa Frei, Población Los Castaños) is a 1950-60s estate, not a neoclassic block.
- A new zone type needs an entry in `zones:`; `classify.rules()` rejects unknown archetypes, and
  `tests/test_area.py::test_every_zone_type_has_rules` fails if a polygon's type has no entry.

## Adding a new archetype for a zone
1. Draw it as today (`scl/assets/archetypes/README.md`, a sheet in `scl/assets/sheets/`, bands module).
2. Put it into the zone's mix in `rules.yaml` `zones:` (e.g. replace `suburban_house` in `poblacion.known.low`),
   and, if it has families, a `families:` row with `when: {zone: [poblacion]}` (optionally `comuna:`).
3. Do not edit the corridor's 10 zones unless you mean to change the corridor: `tools/area_equiv.py` proves they
   are unchanged (`--compare out/area/before.json --mode comunas --only-ours` must report 0 differ).
4. A finer zone (e.g. one villa) is a new row in `zoning.yaml` `types` with a `comuna:` and stats range, or a hand
   polygon in `scl/assets/neighbourhoods.yaml` (tried after the corridor's zones and before
   `zones_open.json`'s cells; its fields and the test that checks it: the file's header, `tests/test_neighbourhoods.py`).

## Public space, signs, other pipelines
- Pipeline: take the area from `pipeline/area.py` (`load_area_wgs()`, `bounds()`), not
  `corridor.load_corridor_wgs()`. Cache downloads per bbox (see `buildings.RAW_OVERTURE`).
  Fetch in small tiles (Overpass slices of 0.03 degrees of longitude, as `pipeline/buildings.py` does).
- Run time: `scl.area.in_area(lat, lon)` (vectorized, ~1 us per point, deterministic). `adapter/space.py`'s
  `in_corridor` already calls it in comunas mode, so the space layers apply wherever their data reaches; today
  their data (`scl/assets/space/`) still covers only the corridor, except one thing: the canopy trees of the
  vegetation model are regrouped into Santiago's tree mix over the whole area (trees agent: decide if you want
  that outside the corridor).

## Zone types and their archetypes (2026-11-29)
The six archetypes of `docs/scope/new_archetypes.md` are in `rules.yaml` (shares per comuna: `tools/comuna_table.py`).
Outside the corridor the global house and tower rules do not apply (they carry `zone: *corridor` or
`not_zone: [poblacion, tract_9010, pericentral, highrise_new]`), so the zone's own mix decides by tier. A zone entry
with a `comuna: [...]` list (same id, `classify.zone_rules(type, comuna)`) is that type's mix in those comunas:
`suburban` in Vitacura / Las Condes (big-garden `suburban_house`) and in Puente Alto / La Florida / Penalolen
(condominiums), `highrise_east` in Vitacura / Las Condes (the rest of it: Nunoa, Providencia, La Reina, `casa_50s`).
New global rows: `torre_residencial` for 10+ floors since 2000 in the outer comunas, `bloque_walkup` for 3-4 floors
1960-98 in poblacion / estates / tract zones, `condo_house` for small 2000s houses in tract / suburban zones,
`strip_commercial` for commerce 300-2500 m2 in industrial zones.

| Zone type | Low | Mid | High / tower |
|---|---|---|---|
| `poblacion` | `poblacion_house` | `bloque_walkup` | midrise, `torre_residencial` |
| `tract_9010` | `condo_house`, `poblacion_house` | `bloque_walkup` | midrise, `torre_residencial` |
| `estates_6080` | `casa_50s` | `bloque_walkup` | midrise, brutalist, highrise |
| `pericentral` | `casa_50s` | midrise, `bloque_walkup` | `torre_residencial` |
| `suburban` | `casa_50s`, `condo_house` (east: `suburban_house`) | midrise | midrise, highrise, glass |
| `highrise_east` | `casa_50s` (Las Condes / Vitacura: `suburban_house`) | midrise | midrise, highrise, glass |
| `highrise_new` | `suburban_house`, commercial | midrise, `bloque_walkup` | `torre_residencial` |
| `industrial` | `strip_commercial`, `galpon` | `galpon` | midrise, glass |
| `old_centre` | colonial and 1900s rows (unchanged) | | |
Still to draw: `old_centre` (covered), a cite (cité) type for `pericentral`, a mall / sawtooth factory for `industrial`.

## The data root
The pipeline's data root: `SCL_DATA` (default `MAIN\data`). The area run of 2026-11-29 lives in `MAIN\datarea\` (its own `raw/`, `buildings/`, `zones/`).

## Commands
- Zones: `.venv\Scripts\python.exe -m pipeline.runtime` (all run-time files) or
  `set SCL_DATA=...\data\area` then `.venv\Scripts\python.exe -m pipeline.zoning corridor area --png`.
- Proof the corridor is unchanged: `tools/area_equiv.py --parquet MAIN\data\buildings\buildings.parquet
  --compare MAIN\out\area\before.json --mode corridor` (and `--mode comunas --only-ours`).
- Outside the area stays stock: `tools/check.py --upstream <patched copy>` (La Moneda off; Maipú off and on).
