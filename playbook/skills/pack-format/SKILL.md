---
name: pack-format
description: What a city pack (packs/<id>/) contains today, which engine code reads each file, how to scaffold a new pack and how to validate it. Use before writing any pack file, when starting a new city, and before handing a pack over.
---

# Pack format

A pack is one folder, `packs/<id>/`, of data plus the pack's own Python in `code/`. The engine (`urbiq/`, `native/`,
`adapter/`) reads it and adds nothing city-specific of its own (`docs/decisions/022`). A pack change touches nothing
outside `packs/<id>/`. Santiago, `packs/scl/`, is the worked example. Every other playbook skill writes into the files
described here.

## Inputs
A city code (short, IATA-like: `scl`), and the open data the other skills fetch. No restricted sources (cadastres,
registers, risk models) at all (`docs/decisions/028-no-restricted-sources.md`).

## What is in a pack
Required (the validator fails with "incomplete" without them):

| Path | Holds | Read by |
|---|---|---|
| `area.yaml` | `area:` mode (`comunas` or `corridor`), `landmark_only`, `outside_landmarks`, the comuna list | `urbiq/area.py` |
| `area.json` | GeoJSON FeatureCollection of the area polygons, with an `attribution` key (OSM, ODbL) | `urbiq/area.py` |
| `rules.yaml` | which archetype a building gets: `zones:` (`id`, `known`, `unknown`, optional `avenue`), `global:` rules, `default_zone`, `tiers:`, `families:` rows, skip lists, `upkeep:` | `urbiq/classify.py`, `urbiq/upkeep.py` |
| `tiers.yaml` | per release tier, the landmark keys it draws (`simple: landmarks: [...]`) | `urbiq/tiers.py` |
| `archetypes/<name>.yaml` | one building type: `label floors floor_h ground_h families roof pitch roof_look wall palette cornice parapet balcony setback_top continuous`; each family names bands | `urbiq/design.py` (full rules: `packs/scl/archetypes/README.md`) |
| `sheets/<material>.yaml` | `kind: bands` + `bands:` (max 8, each `h_m w_m bays draw`), or a `tiles:` mapping; file name = material name | `urbiq/atlas.py`, drawn by `urbiq/textures` with `code/bands/` (layout: `packs/scl/sheets/README.md`) |

Optional, each tied to a feature:

| Path | Holds | Read by |
|---|---|---|
| `landmarks/<key>.yaml` | one landmark on its real footprint: `name match parts ...` (+ `code/landmarks/pieces_*.py` for new piece types) | `urbiq/landmarks/` |
| `zoning.yaml`, `zones_corridor.json`, `zones_open.json`, `neighbourhoods.yaml`, `axis.json` | zone polygons (open data only) and how they were made | `urbiq/area.py`, `pipeline/zoning.py` |
| `heritage_osm.json`, `open_heights.json`, `archetype_traits.yaml` | open-data heritage and height hints | `urbiq/corridor.py`, `urbiq/openheights.py` |
| `sources.yaml`, `source_coverage.json` | which open source gives each building value, best first (`upstream:`, `rank:` per field), and the share each supplied (counts only) | `pipeline/sources/merge.py`, `pipeline/runtime.py`; checked by `tools/validate_pack.py` |
| `brands.yaml`, `supermarkets.json`, `signs/`, `frontwalls.yaml` | commerce and signs | `urbiq/brands.py`, `supermarkets.py`, `signs/`, `frontwall.py` |
| `space/`, `space_kit/` | public space: trees, parks, paving, plazas, kit pieces (+ `code/space_kit/`) | `urbiq/parks.py`, `parkfill.py`, `space_kit/`, `adapter/space.py` |
| `metro.json`, `bridges.yaml` | infrastructure | `adapter/metro.py`, `adapter/bridges.py` |
| `archetypes_v1/` | the old look, worn with `BNE_URBIQ_TEX=v1` (Santiago-only history) | `urbiq/design.py` |
| `code/{bands,landmarks,space_kit}/` | the pack's Python, added to the engine package path by `urbiq.pack.extend` | `urbiq/pack.py` |
| `tests/` | the pack's pytest | pytest |
| `research.md`, `research.json`, `plan.md`, `plan.json` | the city research, the chosen tier and module plan (`city-research`, `zones-and-rules`, `tier-plan`) | people and the orchestrator; documentation, read by no engine code |
| `pack.yaml` | `id`, `name`, `attribution` (new; scaffolded, not yet read by the engine) | validator only |

Never in a pack: files named like the old private overlay (`known.json`, `zones.json`, `heritage.json`, `local/`; the
validator rejects them), restricted or derived data, photos or pixels copied from references. Every file or key must change the output (a test, or the dead-config check).

## Steps
1. Scaffold: `.venv\Scripts\python.exe tools/new_pack.py <id>` makes `packs/<id>/` with `pack.yaml` and empty
   `archetypes/ sheets/ landmarks/`.
2. Fill it layer by layer with the other skills (zones-and-rules, archetypes, facade-textures, landmarks, ...).
3. Validate as you go: `.venv\Scripts\python.exe tools/validate_pack.py packs/<id>`. Add `--since <ref>` (e.g. the
   commit you branched from) to also prove nothing outside `packs/<id>/`, `playbook/`, `docs/` changed.
4. Run `.venv\Scripts\python.exe -m pytest -q` and `tools/check.py`.

## What the validator checks
Exit 0 ok, 1 invalid (or guard failed), 2 incomplete (only required files missing). It checks: required files and
folders exist and parse; `area.yaml`/`area.json` shape; every archetype has the required fields, positive family
weights, non-empty `ground`/`upper`, and every band it names exists in `sheets/` (or `@tile` in a tiles sheet); sheets
have at most 8 bands, each with `h_m w_m bays`, no band twice; `rules.yaml` zone shape, `default_zone` is a zone, every
archetype and family a mix names exists; landmark files have `name match parts`; `tiers.yaml` landmark keys are files;
no private files; an open-data licence note exists (`pack.yaml` `attribution` or a GeoJSON `attribution` naming ODbL /
OpenStreetMap / CC BY). It does not render anything or check the engine's deeper rules (band `bays` alignment, the
`rules.yaml` condition keys): `pytest` and the engine's loaders do.

## Done when
`validate_pack.py packs/<id> --since <ref>` exits 0, pytest passes, and `tools/check.py` is clean.

## Must not
Edit `urbiq/`, `native/` or `adapter/`; put restricted or derived-from-restricted data in the pack; copy pixels.

## Status
Standard now: the folder layout, the validator, the scaffold, open-data-only rules.
Still Santiago-wired in the engine (a second city cannot run yet without engine work, which is not a playbook change):
- `urbiq/pack.py`: `ID = "scl"`; `root()` is `packs/scl`. There is one pack per checkout.
- `urbiq/atlas.py` `SHIPPED`: 13 `bne_urbiq_scl_*` material names fixed in order; sheet names carry the `scl` code.
- `urbiq/area.py`: comuna/corridor wording, `zones_corridor.json` and `axis.json` for the old pilot.
- `urbiq/switches.py`, `rules.yaml` (`corridor_zones`, `upkeep` comuna incomes), `tiers.yaml` (only a `simple` tier;
  `complex` draws everything), `classify.py` (`comuna` rules): Chilean terms.
- `adapter/apply.py` copies `packs/scl` to the server; `tools/play.py` and `check.py` assume it.
- `docs/city_tool/PACK_FORMAT.md` (`pack.yaml`, `area.geojson`, `zones.geojson`) is a proposal and mostly unimplemented;
  `pack.yaml` here is only read by the validator.
A second city needs: `pack.py` reading the pack id from config, per-pack material prefixes in `atlas.py`, and area
loading that does not require the corridor files. The full list, as the engine to-do for a second city:
`references/second-city.md`.
