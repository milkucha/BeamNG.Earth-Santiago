---
name: data-fetch
description: Fetch and prepare the open data a city pack needs (area polygons, building footprints, heights, place names, land use, heritage and park outlines) into the work root and the pack's small run-time files. Use after the area is decided and before zones, rules or archetypes are written.
---

# data-fetch

Turns the open sources into (a) big, cached, gitignored tables in `data/` and (b) small committed run-time files in
`packs/<id>/` that the engine reads. Nothing else in the playbook fetches from the network. Open data only: OSM and
Overture (ODbL), Google Open Buildings (CC BY 4.0). Names below are Santiago's (`packs/scl/`); see Status for what a
second city must change.

## Inputs
- The agreed scope in one line (city code, which admin units form the area). The user decides it, not you
  (`docs/history/lessons.md`, "A misread scope": an "expand the area" once became 20 comunas).
- The pinned Overture release: it is the one upstream pins, read from `upstream/server/overture_stac_<release>.json.gz`
  (`pipeline/buildings.py`). Do not pick another.
- The pack's `area.yaml` (`area: comunas` and the list of admin units, by their OSM name).

## Work root
Pipeline scripts read and write under `SCL_DATA` (`pipeline/common.py`, default `MAIN/data`). Raw downloads are cached
in `$SCL_DATA/raw/` and never fetched twice; delete a file to refetch. For a new unit added to an existing area make
a separate root and copy in only what the steps reuse (`add-place` step 0), so the cached data of the
rest of the area stays as it is. `data/`, `out/`, `upstream/`, `.venv/` are gitignored and live only in the main
checkout; a worktree has none. Run Python from the worktree with the main `.venv`.

## Steps
All commands from the repo root; `set SCL_DATA=<root>` first. Overpass is slow and often at capacity: a boundary fetch
took 20 minutes of retries. The client retries and caches by itself; never start a second copy.

1. **Area polygons** (light, network). `.venv\Scripts\python.exe pipeline\zones.py add "<OSM name>"` fetches only that
   admin unit (OSM `admin_level=8`, `boundary=administrative`) into `$SCL_DATA/zones/comunas.geojson`. Without `add`,
   `pipeline/zones.py` `run()` fetches every unit named in `area.yaml`. Then
   `.venv\Scripts\python.exe -m pipeline.runtime area_json` writes `packs/<id>/area.json`, the union closed by 5 m
   (`pipeline/area.py` `CLOSE_M`) so slivers between independently mapped borders are inside.
   Check: rings close (the script raises if not); `.area` and `.bounds` match the real unit; when adding, the old
   outline is inside the new one.
2. **OSM land use, places, heritage** (network, light to medium).
   `.venv\Scripts\python.exe -m pipeline.open_data [--only "<Name>"]` queries Overpass in 0.04-degree longitude
   strips: `landuse` (residential, industrial, commercial, retail, railway, military, cemetery, farmland...),
   `place=suburb|neighbourhood|quarter|locality`, heritage tags. Output `$SCL_DATA/raw/overpass/zl_*`. These are
   inputs: the researcher reads the place names to anchor neighbourhoods (skill `zones-and-rules`).
3. **Footprints with tags** (network, medium). `.venv\Scripts\python.exe pipeline\buildings.py [--only "<Name>"]`
   (a script, not `-m`): DuckDB reads the one or two Overture GeoParquet files whose bbox touches the area over
   HTTPS (a few tens of MB), keeps footprints that intersect the area whole, then joins OSM tags (way or relation id
   from Overture `sources`, one Overpass query per 0.03 degrees of longitude). Output
   `$SCL_DATA/buildings/buildings.parquet` (or `buildings_<name>.parquet`), geometry as WKB in WGS84; areas in
   EPSG:32719. Raw rows cached in `raw/overture/`.
4. **Heights** (ask the user before a read over 1 GB). Google Open Buildings 2.5D Temporal, public COGs, no account.
   - First look: `python pipeline/open_buildings_tiles.py --list --bbox W S E N --epsg <UTM epsg> --year 2023`
     (tiles, count, size; nothing downloaded). Open Buildings covers the Global South only: an empty list means no
     heights, and the pack falls back to the zone's floors rule (say so in the report).
   - Sample: `python pipeline/open_buildings_height.py --scope area [--parquet <buildings_x.parquet> --name x]
     [--max-gb 2]`. Windowed reads of bands 2 (height) and 3 (presence); it sums the bytes first and stops over
     `--max-gb`. Output `$SCL_DATA/open_sources/open_buildings/heights_<scope>.parquet` (h_max, h_med, h_p90, n).
   - Run-time file: `python -m pipeline.runtime open_heights` (whole area) or
     `open_heights_add <buildings.parquet> <heights.parquet>` (adds one unit, keeps the rest) writes
     `packs/<id>/open_heights.json`: the floors band `round((h-1)/3)` of the median height, at least 1, plus a `tower`
     flag where the tallest part reaches 45 m, for footprints of 25 m2 and up (~4.7 MB for 423k footprints). Read only
     in the open setup, after OSM or Overture floors and height (`docs/decisions/010`). Attribution: Google Open
     Buildings, CC BY 4.0.
4b. **Sources, ranking and merge** (light, local). The data sources are plug-ins, not code paths: one module per source
   in `pipeline/sources/` (`osm`, `overture`, `open_buildings` today) declares its name, licence, attribution and the
   fields it can give, and writes a table of the same standard columns for every city: footprint `id`, `height_m`,
   `height_max_m`, `floors`, `year`, `use`, `material`, `name` (missing = null) and `source`. The pack's
   `packs/<id>/sources.yaml` says per field which sources win, best first (`rank:`), and which ones BeamNG.Earth itself
   reads at run time (`upstream:`, listed first). The researcher proposes that order from the fill rates
   (`city-research`); you write it down. `python -m pipeline.runtime merge_sources` (SCL_DATA=the area's root; through
   `tools/heavy.py`) builds every table, merges them (per building and field the first source that has a value, and
   which one it was), writes `$SCL_DATA/sources/merged.parquet` and the fill-rate summary
   `packs/<id>/source_coverage.json` (counts per field and source, no rows) and prints it. `open_heights` builds
   `open_heights.json` through the same plug-ins and ranking. To add a source (a national LiDAR model, an open building
   register): copy `pipeline/sources/_template.py` to `pipeline/sources/<name>.py`, fill in the one `build` and the
   licence strings, add the name to the fields' lists in `sources.yaml`, run `tools/validate_pack.py packs/<id>`. Open
   licences only. What the engine reads from the merge today is `floors` and `height_max_m` (through
   `open_heights.json`, from the sources that are not `upstream`); the other fields are merged and counted for the
   coverage report and for later layers.
5. **Heritage run-time file**: `python -m pipeline.runtime heritage_osm` (OSM `heritage` / `historic` /
   `protection_title` polygons, ODbL, into `packs/<id>/heritage_osm.json`). OSM has only a few dozen in a big city, so
   do not lean on it. The zone cells themselves are made by skill `zones-and-rules` from these tables.
6. **Public-space inputs** (optional layers, only when the user wants them): `pipeline/space_scope.py`,
   `space_data.py`, `space_ground.py` (lawns, plazas, paths, trees, kit points from OSM + Overture into
   `packs/<id>/space/`), `pipeline/parks.py` (park outlines with building cover), `shop_names.py`,
   `supermarkets.py`, `metro.py`, `landmarks.py` (candidates). Each names its inputs in its docstring; state in the
   report which layers the area has and which it has not. Command table: `docs/TOOLS.md` "Pipeline".

## Outputs, and where they go
| Output | Where | In git |
|---|---|---|
| Raw Overpass / Overture / COG reads | `$SCL_DATA/raw/`, `open_sources/` | no |
| Boundaries, footprints, heights tables | `$SCL_DATA/zones/`, `buildings/`, `open_sources/` | no |
| `area.json`, `heritage_osm.json`, `open_heights.json`, `space/*` | `packs/<id>/` | yes (ODbL / CC BY derived, attributed in the manifest) |
| `zones_open.json` | `packs/<id>/` (made by `zones-and-rules`) | yes |

Never put a raw table, a footprint list or a download in git (`git ls-files` shows nothing from `data/`).

## Done when
- Fill rates, honestly reported: share of footprints with height, floors, year (`start_date`), use or class, name, and
  an Open Buildings band (`merge_sources`, step 4b).
  Santiago's finding: OSM floors on about a fifth of buildings, hence Open Buildings (`010`). Write the numbers where
  the next skill reads them.
- Footprint count against a known figure for the area; no area-sized empty holes.
- Licence lines recorded for every source: `pipeline/README.md` "Sources, licences and attribution" is the template;
  the pack manifest carries the strings (`© OpenStreetMap contributors, Overture Maps Foundation`, Open Buildings
  CC BY 4.0). ODbL means a shared footprint table stays ODbL.
- `.venv\Scripts\python.exe -m pytest tests\pipeline -q` passes (no network: `test_geo.py`, `test_zones_open.py`,
  `test_add_place.py`).
- Scripts are re-runnable: a second run downloads nothing new.

## Must not
- Use a source without an open licence, or one behind a login, even "only to calibrate".
- Send anything about the user or the project to a service; requests carry only the generic user agent
  `santiago-corridor-pipeline/0.1` (`pipeline/common.py`; rename it per pack).
- Download over 1 GB without the user's yes; run heavy jobs outside `tools/heavy.py` (`docs/TOOLS.md`).
- Run more than one Overpass query at a time, or refetch what is cached.
- Edit the engine. A script that cannot take another city is reported, not patched in the engine.

## Status
- Standard now: the Overture + OSM tags join, the Open Buildings height sampler, the Overpass cache and strips, the
  incremental forms (`zones.py add`, `--only`, `open_heights_add`), `open_buildings_tiles.py` (takes `--bbox`, `--epsg`).
- Santiago-wired; a second city must change them (nothing is parameterised by the pack yet):
  - `pipeline/geo.py` and `common.py` `METRIC_CRS = "EPSG:32719"`: fixed UTM 19S. `docs/city_tool/PACK_FORMAT.md`
    proposes `crs: auto`; nothing reads it.
  - `open_buildings_tiles.py` defaults `--bbox` / `--epsg` to Santiago (`-70.74 -33.64 -70.43 -33.35`, 32719);
    `open_buildings_height.py --scope area` assumes the same CRS.
  - `pipeline/area.py` `AREA_YAML`, `zoning.py` and `runtime.py` `ASSETS` all point at `packs/scl`; `pipeline/*`
    imports itself by bare name through `sys.path` edits; `common.py` `PAJARITOS`, `LOS_DOMINICOS`, `BUFFER_M` are the
    old corridor pilot. `pipeline/run_all.py`'s step list is that pilot (and includes steps outside this playbook):
    use the commands above instead.
  - `area.yaml` `comunas:` is Chile's admin level 8 with Chile-only code labels; another country needs its own admin
    level and a way to name units. `buildings.py` and `open_data.py` carry Santiago strip widths and Spanish name
    words (Villa, Poblacion, Condominio).
  - Source plug-ins and ranking (step 4b) are standard; the three plug-ins read Santiago's `buildings.parquet` columns
  (`osm_*`, Overture's) and the Open Buildings default input paths are Santiago's. A new city's OSM/Overture plug-ins
  work once `buildings.py` is parameterised; other sources are one new file. `merge_sources` and `open_heights` still
  write into `packs/scl` (`runtime.ASSETS`).
- The fill-rate report is `merge_sources` (`source_coverage.json`); it counts only the sources that have a plug-in.
  - Open Buildings has no coverage outside the Global South; a northern city needs another open height source.
- A second city needs: a pack id and manifest, CRS from the area centroid, a `--pack` argument (or an env var) in every
  pipeline script, an area report, a height-source decision.
