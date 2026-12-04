# Inventory: engine, Santiago pack, mixed

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register), the private overlay (`data/local/`, `known.json`, `zones.json`, `heritage.json`), the `cadastre` setup and the SII codes were dropped and removed (`docs/decisions/028-no-restricted-sources.md`). Everything below that mentions them is the plan as it was written; nothing of it is to be built.

> Superseded on 2026-12-03 by the audit in `docs/release/split_proposal.md` section 1, written later against the
> 14-comuna code. Kept as history.

Written 2026-11-29 from the code at `main`. Nothing was moved. "Engine" = works for any city as it is. "Pack" =
belongs in the Santiago city pack. "Mixed" = engine logic with Santiago values inside; the values are listed.
Line numbers are not given because other agents are editing the area and zone code. Grep the named constant.

## 1. `scl/` the generator

| Path | Class | Notes |
|---|---|---|
| `model.py` (Building, Design, Sink) | engine | Docstring says "Santiago"; no logic does. |
| `design.py` (archetype and family loader, `make`) | engine | Reads `assets/archetypes/*.yaml`. |
| `atlas.py` (sheet and tile catalogue, `ASSETS` path) | engine | `ASSETS` is the one fixed path; a pack needs it to be a parameter. |
| `mesh/` (geom, building, sinks, stats) | engine | One quad per wall floor. `building.py` calls the signs hook. |
| `classify.py` | mixed | Logic is generic (skip lists, global rules, zone, heritage, known/unknown mix). Santiago bits: `from scl import corridor, supermarkets`; `supermarkets.at(...)` (Liber/Jambo); the zone is chosen by **chainage along one axis** (`zone_at(chainage, refs)`), which only works for a linear corridor. |
| `corridor.py` | mixed | The "area" object. Today: one polyline plus `buffer_m`, `refs` (named chainages), optional heritage rings. Engine needs a polygon and zone polygons. Reads `assets/axis.json`, `assets/heritage.json`. |
| `known.py` | mixed | Generic idea: extra per-building facts keyed by footprint centre. Reads `assets/known.json` (not in git). Fields year, floors, material, use are cadastre-shaped. |
| `supermarkets.py` | pack | Names "Liber", "Jambo", `ARCHETYPE = {"box": "liber", "big": "jambo"}`. Generic form: "chain format -> archetype", a pack table. |
| `frontwall.py` | mixed | Engine: setback measure, wall quads. Reads `assets/frontwalls.yaml` (pack: style names `pw_*`, shares per family such as `west_villa`, `providencia`, `las_condes`). |
| `landmarks/__init__.py`, `frame.py`, `pieces.py` | engine | Landmark framework: footprint frame, part types. `pieces.py` (725 lines) may hold Santiago-only piece names: check before calling it all engine. |
| `landmarks/pieces_west.py`, `pieces_mid.py`, `pieces_east.py` | pack (mostly) | Piece types written for the 31 landmarks. Some are reusable (dome, arcade, colonnade); a later pass sorts them. |
| `signs/` (font, sign, atlas, preview, check_tile) | engine | Stroke font, board plus one quad per letter. Covers Latin with Spanish accents; other scripts need a new font. |
| `space_kit/` (dae, mesh, pieces, trees, tree_tex) | mixed | `dae.py`, `mesh.py`: engine (DAE writer). `pieces.py` shapes (farol lamp, equestrian monument, octagon fountain) and the plane tree and jacaranda in `trees.py` / `tree_tex.py`: pack. The tree builder itself: engine. |
| `textures/` core: `canvas.py`, `prims.py`, `noise.py`, `export.py`, `sheets.py`, `tiles.py`, `night.py`, `preview*.py`, `__main__.py`, `bands/_base.py` | engine | Drawing primitives, sheet layout, night maps, exporter. |
| `textures/bands/` other modules | pack today, library later | See section 4. |

### `scl/assets/`
| Asset | Class | Notes |
|---|---|---|
| `archetypes/*.yaml` (15) | mixed | Schema is engine. Generic enough to seed a library: `glass_tower`, `brutalist_slab`, `midrise_res`, `highrise_res`, `galpon`, `commercial_low`, `social_block`, `modern_continuous`, `suburban_house`. Santiago: `colonial_row`, `neoclassic`, `rowhouse_1900`, `parish_church`, `liber`, `jambo` (invented names). In `suburban_house.yaml` the families `west_fachada`, `west_villa`, `providencia`, `las_condes` are Santiago districts and the palettes are Chilean owner-painted colours. |
| `rules.yaml` | mixed | Schema is engine. Pack content: `skip_names` (catedral, basílica, templo, estadio), `tiers`, `avenue_m: 70`, the `global` rules (`material: adobe`, `use: industry`; year bands 1880 / 1925 / 1958 / 1982 follow Chilean building history), the `zones` (`pajaritos`, `estacion_central`, `meiggs_republica`, `centro`, `lastarria_san_borja`, `providencia_west`, `providencia_core`, `el_golf`, `apoquindo_mid`, `los_dominicos`) whose `to:` keys are named points of `axis.json` (Las Rejas, Estación Central, Los Héroes, Santa Lucía, Baquedano, Pedro de Valdivia, Tobalaba, Escuela Militar, Manquehue, Los Dominicos), the `families` rows that use `zone:` ids, and the `heritage` mix. |
| `axis.json` | pack | Eastbound carriageway polyline, `buffer_m: 600`, `refs` (named chainages). |
| `frontwalls.yaml` | pack | Style names and shares per family. |
| `sheets/*.yaml` (27 sheets) + `tiles*.yaml` | mixed | Layout rules are engine (`README.md`: 8 bands of 512 px on 2048 x 4096). Sheets `facade_apt|low|mod|old`, `apt_a-d`, `low_a-d`, `old_a-d`: generic-ish. `church`, `super`, `rejas`: Santiago. `lm_west|mid|east_*` and `tiles_lm_*`: pack. `tiles_paving.yaml`: pack-ish (paseo, adoquín, maicillo). `tiles_signs.yaml`: engine. |
| `landmarks/*.yaml` (31) | pack | biblioteca, castillo_hidalgo, catedral, club_union, costanera (+mall, t1, t3, t4), divina_providencia, entel, escuela_militar (+frente), estacion_central (+wing_e, wing_w), gam (+villavicencio), los_dominicos, moneda, planetario, san_cristobal (antenas, virgen), san_francisco (+convento), santa_lucia_torreon, telefonica, titanium, tribunales, uc_casa_central, uchile. Each has `overture_id`, `match` [lat, lon], `bearing`. The README is engine. |
| `supermarkets.json`, `signs/signs.json` | pack data | Derived from OSM + Overture (ODbL). |
| `space/*.json`, `*.geojson` | pack data | Lawns, paths, plazas, trees, kit points of the corridor (ODbL). |
| `space/trees.yaml` | mixed | Schema engine. Santiago: `east_lon: -70.634` (Plaza Italia), groups `scl_plane`, `scl_jacaranda`, `scl_cypress`, the taxa map (Platanus, Quercus, Tilia ... to `scl_plane`). `match_m`, `clear_m` are generic. |
| `space/kit_aliases.yaml`, `space/tree_models.yaml` | pack | |
| `space_kit/` (13 DAE, tree textures, `kit.yaml`) | pack | Bench, farol, fountains, monuments, jacaranda, plane tree. |
| `known.json`, `heritage.json` | pack, **not in git** | Derived from SII, exposure model, CMN. Never ship (section 6). |

## 2. `adapter/`
| File | Class | Notes |
|---|---|---|
| `apply.py` | mixed | Engine: the patch mechanism (exact-text edits that fail loudly), tree hash, export stamp, Lua writer. Santiago: module name `santiago`, `santiagoAssets.lua`, `sclspace`, the copied file list, the `STAMP` and `SCL_LM` edit text. Pinned tag from `config.yaml`. |
| `santiago.py` | mixed | Engine: `ON` switch (`BNE_SCL`), `adapt`, `draw`, landmark hook, the "inside the area" gate. Santiago: the name, `in_corridor()` (calls `corridor.load().locate`), `landmark_of` keyed to the landmark files. |
| `space.py` | mixed | Engine: ground paint, tree regroup, kit rows. Santiago: `TREE_GROUPS = ("scl_plane", "scl_cypress", "scl_jacaranda")`, the east/west jacaranda mix. |
| `tools/far_landmarks_patch.py`, `far_landmarks_check.py` | mixed | Hook is engine; the landmark list is pack. |

## 3. `pipeline/`
| File | Class | Santiago-specific bits |
|---|---|---|
| `common.py` | mixed | `METRIC_CRS = "EPSG:32719"` (UTM 19S), `PAJARITOS`, `LOS_DOMINICOS`, user agent. Overpass client and cache: engine. The UTM zone should come from the area. |
| `geo.py` | engine | Chainage and offset, buffering, footprint matching. |
| `corridor.py` | mixed | Builds the axis by shortest path over OSM ways named Alameda, Providencia, Apoquindo, with two bridged gaps. A generic pipeline reads the area polygon from the pack. |
| `zones.py` | mixed | Comunas by OSM `admin_level=8` and `ref:INE` (Chile). CMN heritage ArcGIS URL, item id, layer index (Chile only). |
| `buildings.py` | mixed | Overture + OSM join: engine. Santiago: comuna assignment, CMN code columns, the EPSG note. Release `2026-10-21.0` follows upstream's pin. |
| `exposure.py` | pack | Contreras & Heresi model URL, shapefile fields (`Comuna`). The footprint match is generic. |
| `sii.py` | pack: a cadastre adapter | (a restricted-source adapter; removed on 3 Dec, `028`) |
| `runtime.py` | mixed | Writes `known.json`, `heritage.json`, `axis.json`. Reads `sii_buildings.parquet` if present, else runs without it (`NO_SII`). |
| `landmarks.py` | mixed | `WELL_KNOWN` (a regex per Santiago landmark), `WIDE_BBOX = (-33.48, -70.73, -33.38, -70.52)`, `OVERPASS_NAMES`. The ranking is engine. |
| `shop_names.py` | mixed | `BRANDS` (Chilean chains: unimarc, lider, jumbo, tottus, santaisabel, ahumada, cruzverde, salcobrand, bancoestado ...), Spanish word filters. Sign extraction: engine. |
| `supermarkets.py` | pack | `COMUNAS` (14), `SEARCH_BBOX`, chain regexes, `MALL_MIN`, Liber/Jambo mapping. |
| `space_data.py`, `space_ground.py`, `space_map.py` | mixed | OSM space extraction is engine. Santiago strings: "Alameda median", "Providencia (north side)", "forestal", ref keys `apoquindo`, `tobalaba`, `dominicos`. |
| `report.py`, `run_all.py` | engine | Fill-rate report; step runner. |

## 4. Textures: where a façade library could start
Generic (parameterise first): `apt_*` (glass tower, brutalist slab, social block, mid, ground), `apartments`,
`commerce`, `low_commerce`, `industrial`, `low_industrial`, `modern`, `old_modern`, `houses`, `low_houses`,
`low_walls`, `low_kit`, `old_kit`, `church`.
Santiago-specific (stay in the pack): `colonial`, `old_colonial`, `old_neo`, `neoclassic`, `rowhouse`,
`old_rowhouse`, `super`, `low_rejas`, all `lm_*`. The palettes in `houses` and `low_houses` are Chilean.

## 5. `tools/`, `tests/`, config
| Item | Class |
|---|---|
| `heavy.py`, `check.py`, `budget_count.py`, `budget_report.py`, `build_tiles.py`, `classify_map.py`, `play.py`, `build_space_kit.py`, `build_trees.py`, `render/*` | engine with Santiago defaults. `check.py` has the La Moneda test point (`--lat -33.4429 --lon -70.6506`) and one stock digest. `build_corridor.py` assumes the axis. |
| `tests/` | Engine: mesh, textures, atlas, assets, budget, signs, night. Santiago: landmarks, corridor, supermarkets, parish church, space data and kit, `tests/pipeline/test_sii.py`. `tests/fixtures/v1_assets/` is a frozen v1 copy. |
| `config.yaml` | `upstream` and `limits`: engine. `corridor` (Pajaritos, Los Dominicos, 600): pack. |

## 6. Data sources by step

| Step | Source | Licence | Ships? |
|---|---|---|---|
| Building footprints | Overture buildings, release 2026-10-21.0 (the one upstream pins) | ODbL, with CC BY 4.0 parts (Esri Community Maps, Google Open Buildings); Microsoft ML footprints ODbL | Derived files stay ODbL and credit them. Use the credit text in upstream `overture.py`. |
| Roads, tags, landmarks, trees, parks, places | OpenStreetMap via Overpass | ODbL | Yes, with "© OpenStreetMap contributors". |
| Shop names for signs | Overture places + OSM | ODbL / Overture's terms per release (check the release) | Derived: attribute. |
| Cadastre (year, floors, material, use) | SII Detalle Catastral, the user's own login download | Private, no open licence | **Never.** Stays in `data/sii/`. `known.json` is gitignored. |
| Exposure model | aleaicv/ExposureModels | None stated | Personal use. Ask the authors before sharing derived data. |
| Heritage polygons | CMN ArcGIS `ZT_MN` | None stated, unverified | Personal use. `heritage.json` not in git. |
| Terrain, imagery | Copernicus GLO-30 and satellite tiles, via BeamNG.Earth upstream | Upstream's terms | Not ours. The pack never copies them. |
| Street photos | Mapillary API v4 | CC BY-SA 4.0 | **Look only.** No pixels in textures or repo. Keep `index.json` with creator and licence. |
| Reference photos | Wikimedia Commons | Per file | Look only. Record file page, author, licence. |
| Landmark research | `data/landmark_refs/` | Mixed | Look only. |
| Tree generator | EZ-Tree | MIT (check its LICENSE file) | Possible; not yet vendored. |
| Textures, models, fonts | Drawn by script | Ours | Yes. |

## 7. Santiago values that must leave the code
1. `config.yaml` `corridor`; `pipeline/common.py` `PAJARITOS`, `LOS_DOMINICOS`, `METRIC_CRS`.
2. `pipeline/landmarks.py` `WIDE_BBOX`, `WELL_KNOWN`, `OVERPASS_NAMES`.
3. `pipeline/supermarkets.py` `COMUNAS`, `SEARCH_BBOX`, chain regexes; `pipeline/shop_names.py` `BRANDS`.
4. `pipeline/zones.py` CMN URLs, `ref:INE`, `admin_level=8`.
5. `pipeline/sii.py` and `pipeline/exposure.py` as a whole (the cadastre adapter).
6. `adapter/space.py` `TREE_GROUPS` and the east/west jacaranda split; `trees.yaml` `east_lon`.
7. `adapter/santiago.py` module name and `in_corridor`; `adapter/apply.py` file names.
8. `scl/classify.py` call to `supermarkets`, and `zone_at(chainage, refs)`.
9. `rules.yaml` zone ids and `to:` references.
10. `tools/check.py` La Moneda digest and coordinates.
