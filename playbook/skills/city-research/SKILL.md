---
name: city-research
description: Research a city and area before making a pack. Finds the open data that exists and its licences, the gaps, the city's building types and landmarks (as knowledge), and what BeamNG.Earth upstream already does there. Writes packs/<id>/research.md and research.json.
---

# city-research

Step 1 of the flow (`playbook/README.md`). Nothing is built here: the output is a report the user reads and `tier-plan`
consumes. Open data only (OSM, Overture, Open Buildings, upstream's own sources); Wikipedia, Commons and Mapillary are
read as look-only references. Ignore every restricted source (cadastres, registers, risk models): if a city has one, the
report says "exists, not used" and nothing more.

## Inputs
- City name, a city code (`<id>`, IATA-like: Santiago is `scl`), the area (comunas/districts by name, or a bbox). If the
  area is not given, propose one and ask. Check it is not huge: Santiago's is 15 comunas, about 1 GB of Open Buildings.
- The local language (skip names, shop words, heritage words).
- Whether the machine may download (ask before anything over 1 GB; `docs/decisions/024-working-agreements.md`).

## Output
- `packs/<id>/research.md`: the report (sections below), prose and tables, no data rows.
- `packs/<id>/research.json`: a small machine-readable summary read by `tier-plan` (schema below).
- `data/reference/<topic>/index.json` (gitignored): one record per look-only photo: id, creator, licence, url.
  Never in the pack, never a pixel in the repo.

## Steps

### 1. Scaffold and pin the area
`python tools/new_pack.py <id>` makes the folder this report goes in (`pack-format`). Write the area as OSM admin boundaries (Santiago: `packs/scl/area.yaml`, `area.json` from `pipeline/area.py`). Compute
its bbox, UTM EPSG (327xx south, 326xx north) and size in km2. Check BeamNG.Earth covers it (upstream serves terrain
and imagery worldwide; see step 5).

### 2. Probe each open source (small queries first)
For each source record: exists (y/n), coverage in the area, fill rate of the fields that matter, licence, how it was
probed, cost to fetch fully.

| Source | What to learn | How (Santiago example) |
|---|---|---|
| OSM | building count and share with `building:levels`, `height`, `start_date`, `building:material`, `name`; land use, parks, trees (`natural=tree`, rows), benches, lamps, paths, rail/metro, admin boundaries, heritage tags, shops | Overpass count queries; `pipeline/open_data.py` (land use and place names in strips), `pipeline/common.py` (cached Overpass client) |
| Overture Maps | building footprints, `height`/`num_floors` fill, places (shops, supermarkets, brands), land use, water. Use the release upstream pins (`upstream/server/overture_stac_*.json.gz`); DuckDB over HTTPS with a bbox filter | `pipeline/buildings.py`, `pipeline/shop_names.py`, `pipeline/supermarkets.py` |
| Open Buildings 2.5D Temporal | floors per footprint from height rasters. Check the area has tiles and the total size | `pipeline/open_buildings_tiles.py --list --bbox W S E N --epsg <utm> --year <y>`; then (ask first if > 1 GB) `--get --max-gb 1`; heights per footprint: `pipeline/open_buildings_height.py` |
| Upstream's own data | terrain (Mapterhorn), imagery (Sentinel-2 via EOX), land cover (ESA WorldCover), canopy (Meta/WRI), roads/rail/water (OSM + Overture), airports (OurAirports) | read `upstream/` and `docs/diagrams/v2/sources_layers.svg`; nothing to fetch |
| Wikipedia / Wikidata | district articles (era, materials, character) as knowledge; lists of heritage buildings and landmarks | `pipeline/wikipedia_barrios.py`, `wikidata_*.py` (probes, output stays in `data/`); read, never copy text (CC BY-SA) |
| Commons / Mapillary | whether look-only references exist for each building type and landmark. Count, do not collect | `tools/commons_refs.py` (records id, creator, licence) |

**Discover local sources beyond this list.** Search the national and city open-data portals, the country's page on
the OSM wiki, the national mapping agency, and 3D city models (LOD2 roofs) or LiDAR. Rate every find in the same
table (what it has, coverage, fill, licence, cost). Only open licences pass (CC0, CC BY, ODbL and similar); official
data is fine when its licence is open. A restricted source is recorded as "exists, not used" and nothing more.

**Hand-off to the data engineer: propose the ranking.** From the fill rates and the licences, write in `research.md` a
"Proposed source ranking" table: per building field (`height_m`, `height_max_m`, `floors`, `year`, `use`, `material`,
`name`) the sources in order, best first, with the evidence (fill share, how fresh, how well it matches footprints).
A source that has no plug-in yet is listed with what it needs (`pipeline/sources/_template.py`). The user decides; the
data engineer then writes it as `packs/<id>/sources.yaml` (skill `data-fetch`). Sources are never hard-coded: the order
is pack data.

Fill rates: make tables (height, floors, year, use, material; footprint size bins) over the footprint table of
`data-fetch` step 3 for the whole area and put the numbers in the report (`python -m pipeline.runtime merge_sources`
prints them per field and source for the sources that have a plug-in, `data-fetch` step 4b). Santiago's finding: OSM floors and year are sparse, Overture
heights are patchy, Open Buildings gave floors almost everywhere and became the base of the simple tier
(`docs/decisions/017-simple-tier-content.md`).

### 3. Licences and attribution
Table of source, licence, attribution string, what may ship. OSM and Overture: ODbL (attribute, share-alike on the
database); Open Buildings: CC BY 4.0 (or ODbL); Wikipedia text CC BY-SA (knowledge only); photos look-only. These
strings go into `pack.yaml` `attribution` (`pack-format`). Flag any source whose licence is unclear as
"do not use".

### 4. The city as knowledge
Written from open knowledge and Wikipedia. The per-district sheet (income, era, one line of reason each) is
`zones-and-rules` method step 1.
- Urban history in eras (colonial grid, chalets, social-housing estates, tower boom...) with years and where each is.
- Building types, as many as the evidence supports: each needs a reason (a meaningful share of buildings, or a
  district it defines) and an estimated share of the city, since every type costs its own textures and rules. Per
  type: name in the local language, era, floors, materials, roof, typical fronts, where found. Santiago has 21
  (12 in the simple tier): `packs/scl/archetypes/`, `docs/zones/archetype_gap.md`.
- Districts or neighbourhoods whose character differs from their surroundings (`packs/scl/neighbourhoods.yaml`).
- Landmark candidates, ranked: name, kind (building, structure, network), OSM id/footprint match, why it matters, size.
  A landmark is one named building; networks and classes of objects are infrastructure
  (`docs/decisions/018-landmark-vs-infrastructure.md`). Source: OSM names and heritage tags, Wikidata
  (`pipeline/landmarks.py` shows the ranking idea).
- Local vocabulary: skip names (churches, schools to leave to upstream), shop and chain names (real brands become
  parody names later), year bands that matter locally.

### 5. What BeamNG.Earth already does there
Read upstream, do not rely on memory. `upstream/server/` has regional work: French house styles (`house_regions.py`,
`francehouses.py`, `bdtopo.py`), regional roads/markers/stops (`regional*.py`), imagery packs (`imagery_regional.py`),
LOD2 roofs (`lod2roofs.py`), `streetfront.py`. Check `upstream/` on `dev` plus its issues and PRs. Record: does upstream
draw buildings for this region with any regional style? Roads, markers, traffic, trees, parks, airports? What is the
generic fallback for the rest of the world (what this pack replaces)? Anything planned that would overlap
(`docs/VISION.md`: complement, do not replace).

### 6. Gaps and risks
What the data cannot say (use, age, materials), what must come from rules and knowledge, what is too big (area size,
Overpass timeouts, download size), what the engine cannot draw yet (say so as an engine request, not a pack task).

## research.json schema
```json
{
  "city": "Santiago", "id": "scl", "language": "es", "epsg": 32719, "area_km2": 0, "bbox": [0, 0, 0, 0],
  "sources": {"osm": {"ok": true, "licence": "ODbL", "fill": {"floors": 0.0, "height": 0.0, "year": 0.0}},
              "overture": {}, "open_buildings": {"ok": true, "size_gb": 0.0}, "places": {}},
  "upstream": {"regional_style": false, "notes": ""},
  "types": ["name", "..."], "landmarks": [{"key": "", "name": "", "osm": "", "rank": 1}],
  "gaps": ["..."], "downloads_needing_ok": [{"what": "", "size_gb": 0.0}]
}
```
Fill rates are shares 0..1 over the area's footprints. Numbers only from a run, never typed from memory.

## Done when
- `research.md` has all six sections and every source row says exists/coverage/licence/fill/cost.
- `research.json` parses and matches the schema; `tier-plan` can read it without asking anything.
- Fill rates come from a run on the real area (state the command and date), not one sample tile.
- The licence table covers every source mentioned; no restricted source is used, fetched or described beyond "exists".
- Every landmark candidate has a footprint match (OSM id) or says "no match".
- The upstream section cites the files read in `upstream/` and the branch (`dev`) checked.
- `git ls-files` shows nothing from `data/`; no photo, no row of source data in the pack.

## Must not
Pick the tier or the area for the user; download over 1 GB without asking; copy Wikipedia text or photo pixels; use or
describe restricted data; edit the engine; stop the user's game or server.

## Status
- Standard now: the source probes exist as Santiago scripts (`pipeline/open_data.py`, `open_buildings_tiles.py`,
  `open_buildings_height.py`, `shop_names.py`, `supermarkets.py`, `wikipedia_barrios.py`); the Open Buildings tile tool
  takes any `--bbox/--epsg/--year`.
- Santiago-wired: `pipeline/area.py`, `corridor.py`, `landmarks.py` assume Santiago's comunas or the old
  corridor; `pipeline/README.md` describes the pilot. The researcher agent is the first automatic step: it runs the
  per-source scripts with the new bbox and writes the report. A single probe script is optional, only if the probes
  repeat often.
- Gap: `research.md` and `research.json` are new; Santiago has none (its equivalent is scattered over
  `docs/decisions/` 004-017 and `docs/zones/`). Write Santiago's as the first example. The upstream regional-style
  list above is from a read of `upstream/server` file names, not of its issues; check them.
- A second city needs: its heritage tags (how OSM marks protected buildings varies by country; they help find
  landmarks and old districts), a skip list in the local language (name words for buildings the pack leaves to
  upstream, e.g. Santiago's "iglesia", "colegio"), and a check that Open Buildings covers it (coverage is not uniform
  worldwide).
