# Santiago corridor pipeline

> Note (2026-12-03): written for the corridor pilot. The area is now 14 comunas (`packs/scl/area.yaml`,
> `pipeline/area.py`), with `SCL_DATA=MAIN\data\area` for the area-wide data. The steps added later (open data, open
> zones, Open Buildings, public space, signs, supermarkets, Metro) are listed in `docs/TOOLS.md`. The pipeline uses
> open data only; the restricted sources were dropped on 3 Dec (`docs/decisions/028-no-restricted-sources.md`).

Building data for the main avenue of Santiago, for the BeamNG.Earth mod: Av. Libertador Bernardo O'Higgins (the
Alameda) from Metro Pajaritos, then Providencia, then Apoquindo up to Metro Los Dominicos. The corridor is that axis
buffered by 600 m on each side. The pipeline collects every building footprint in it, adds what OpenStreetMap knows
about each one, and ranks landmark candidates.

Everything lands in `data/` (gitignored). Raw downloads are cached under `data/raw/`, so a rerun never downloads
anything twice. Delete a file in there if you want it fetched again.

## Run it

```
.venv\Scripts\python.exe pipeline\run_all.py            # all steps, in order
.venv\Scripts\python.exe pipeline\run_all.py zones      # one or more steps by name
.venv\Scripts\python.exe -m pytest tests\pipeline -q    # unit tests, no network
```

A cold run takes a few minutes, mostly waiting for Overpass. Packages beyond the base venv: `pyarrow`, `matplotlib`
and `pyshp` (a pure Python shapefile reader).

## Steps and outputs

| step | script | output |
|---|---|---|
| 1 | `corridor.py` | `data/corridor/axis.geojson`, `corridor.geojson`, `chainage.json` |
| 2 | `zones.py` | `data/zones/comunas.geojson` |
| 3 | `buildings.py` | `data/buildings/buildings.parquet` |
| 4 | `landmarks.py` | `data/landmarks/candidates.json` |

Zones run before buildings because the buildings table carries each building's comuna.
`geo.py` holds the pure functions (chainage and offset, buffering, OSM ids, footprint matching); `common.py` has the
paths, the cached Overpass client and the downloader.

**The axis.** The Alameda and Providencia are twin one-way carriageways for most of their length. The axis is the
eastbound carriageway: a directed shortest path over the OSM ways named for the avenues (two small gaps are bridged).
Chainage is metres along it from the west end; offset is metres from it, positive to the north. The axis starts where
the Alameda ways start, about 250 m east of the Pajaritos station node, so the station gets chainage 0 and an offset of
-250 m.

**Buildings.** Overture release 2026-10-21.0, the one BeamNG.Earth pins. The file list comes from
`upstream/server/overture_stac_2026-10-21.0.json.gz`. DuckDB reads the two GeoParquet files that touch the corridor over
HTTPS with a bbox filter (about 18 MB crosses the wire), then footprints that intersect the corridor are kept whole.
Areas and distances use EPSG:32719. The OSM way or relation id comes from Overture's `sources` (`w123@4`), and the OSM
tags are joined on it from one Overpass query per 0.03 degrees of longitude.

## Zones from open data

`pipeline/open_data.py` fetches OSM land use and place names for the area (cached), then
`python -m pipeline.zoning open` writes `packs/scl/zones_open.json` (committed). It uses
footprint size, density and attributes, OSM land use and names, OSM heritage polygons (`heritage` / `historic` / `protection_title`; OSM has only a few dozen
in the area, two of them Zonas Típicas, so the old-centre rule rests mostly on the comuna era) and the hand-written
`open:` section of `zoning.yaml`. `python -m pipeline.runtime heritage_osm` writes `packs/scl/heritage_osm.json` (the OSM heritage polygons the
classifier reads).

## Open Buildings heights

`pipeline/open_buildings_height.py` samples Google Open Buildings 2.5D Temporal per footprint (`data/open_sources/`);
`python -m pipeline.runtime open_heights` (SCL_DATA=`data/area`) writes `packs/scl/open_heights.json` (committed,
~4.7 MB, 423k footprints of 25 m2 and up): the floors band of the median height, `round((h - 1) / 3)` at least 1, and for footprints whose tallest part
reaches 45 m the floors of that height (`tower`). Read only with `BNE_URBIQ_OPEN=on`, after OSM / Overture floors and
height. Attribution: Google Open Buildings, CC BY 4.0.

## Sources, licences and attribution

| data | source | licence |
|---|---|---|
| Buildings | Overture Maps Foundation, buildings theme, release 2026-10-21.0 | ODbL 1.0, with CC BY 4.0 parts (Esri Community Maps, Google Open Buildings and others, see below) |
| Roads, boundaries, tags, landmarks | OpenStreetMap via Overpass (overpass-api.de) | ODbL 1.0 |
| Building heights | Google Open Buildings 2.5D Temporal (2023), public COGs | CC BY 4.0 |

Attribution strings to carry into anything built from this:

- `© OpenStreetMap contributors, Overture Maps Foundation`
- Overture's buildings theme also asks for credit to Esri Community Maps contributors (CC BY 4.0), Google Open Buildings
  (CC BY 4.0), Microsoft Global ML Building Footprints (ODbL) and the other sources listed in the `buildings` entry of
  `ATTRIBUTION` in `upstream/server/overture.py`. Use that text as it is.
- `Building heights: Google Open Buildings 2.5D Temporal, CC BY 4.0 (https://sites.research.google/open-buildings/)`

ODbL means derived databases must stay under ODbL with attribution, so `buildings.parquet` (OSM and Overture derived)
has to be shared alike if it is ever shared.

## Politeness and privacy

Overpass requests go to one endpoint at a time, back off on 429/502/503/504, use the user agent
`santiago-corridor-pipeline/0.1` and are cached by query text. Nothing personal goes into any request.
