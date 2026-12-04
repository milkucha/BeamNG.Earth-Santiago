> Superseded by the `## Status` sections of `playbook/skills/*/SKILL.md` and `playbook/skills/pack-format/references/second-city.md`. Kept as history.

# Inventory: what Santiago is made of, where it comes from, how it was built

Made 2026-12-03 by reading code and assets (`urbiq/`, `adapter/`, `pipeline/`, `upstream/`, MAIN `data/`), not docs, for a
live architecture diagram and the modeler playbook. Where a doc and the code differ, the code is stated and the doc
named. Names: engine `urbiq/`, pack `packs/scl/`, materials `bne_urbiq_scl_*`, switches `BNE_URBIQ_*`. Nothing here was run in the game or installed.

## 0. Setups and what they switch

`tools/play.py` `SETUPS` (lines 64-78) sets these server variables; `urbiq/switches.py` reads them.

| Setup | OPEN | TEX | KIT | TIER | Net effect |
|---|---|---|---|---|---|
| `simple` | on | v1 | generic | simple | open zones and Open Buildings floors; 12 of 21 archetypes in pre-photo façades; stock trees, bench, lamp post, railing and paving materials, no fountains or monuments; 10 landmark files; no Metro |
| `complex` | on | - | - | - | same data; photo façades; our trees and kit; all 144 landmark files; Metro |

What the code gates, and what it does not (the doc `017` says complex adds supermarkets, front walls and rejas, and
that "no switch hides" river, railing, entry signs and public-space paint; the code agrees only for the second list):

| Gated by | What |
|---|---|
| `BNE_URBIQ_TIER=simple` | landmark list (`urbiq/landmarks/__init__.py:38-41`, `tiers.yaml`); Metro (`adapter/metro.py:268`) |
| `BNE_URBIQ_KIT=generic` | public-space models and materials (`adapter/space.py:45,290,413,472,678,794`, `space/generic.yaml`) |
| `BNE_URBIQ_TEX=v1` | the 12 archetypes with a twin in `packs/scl/archetypes_v1/` (`urbiq/design.py:168-171`); front-wall family (`urbiq/frontwall.py:97`) |
| `BNE_URBIQ_OPEN` | zones, floors, year inference (`urbiq/classify.py`, `urbiq/openheights.py`) |
| Nothing | supermarkets (Liber, Jambo), the 9 archetypes without a v1 twin, shop signs, front walls and rejas, Mapocho bridge railing (`adapter/bridges.py`), river colour (`adapter/apply.py:243-259`), comuna entry signs (`urbiq/entry_signs.py`), night windows (`urbiq/textures/night.py`), the parks' ground paint (LAWN, PAVERS) and the tree and flower-bed placement: all drawn in both `simple` and `complex` |

Tier column below: S = in `simple`, C = `complex` only, S+C = both (as the code runs, not as the docs say).

## 1. What the world is made of, by layer

### 1.1 Landmarks (144 files, `packs/scl/landmarks/<key>.yaml`)
Made the same way: a YAML of `parts` (type + metres along/into the façade) drawn by the pieces in `urbiq/landmarks/pieces*.py`
(script-generated mesh, no Blender), on the real footprint (Overture id, match point, bearing), three LODs (full, lite,
collision), textures from a `bne_urbiq_scl_lm_*` band sheet (script-drawn, `packs/scl/code/bands/lm_*.py`) or a flat colour. `-` = no band
sheet, only tile materials (`@lm_*`, `ld_*`, `lmw_*` in `tiles_lm_*.yaml`) or colours. Sheet names drop the `bne_urbiq_scl_`.

| Landmark | Files (keys) | Band sheet | Tier |
|---|---|---|---|
| Torre Telefónica | telefonica | lm_mid_b | S |
| GAM + Villavicencio tower | gam, gam_villavicencio | lm_mid_b | S |
| La Moneda | moneda | lm_west_b | S |
| Torre Entel | entel | lm_west_d | S |
| Costanera Center (Gran Torre, mall, T1, T3, T4) | costanera, costanera_mall, costanera_t1, costanera_t3, costanera_t4 | lm_east_a (Gran Torre: tile materials) | S |
| Malls, 13 (Parque Arauco +oriente +parking, Alto Las Condes, Apumanque, Arauco Estación +paseo, Florida Center, Mall del Centro, Paseo Quilín, Plaza Alameda, Plaza Egaña, Plaza Los Dominicos, Plaza Tobalaba, Plaza Vespucio, Portal La Reina +parking) | parque_arauco, parque_arauco_oriente, parque_arauco_parking, alto_las_condes, apumanque, arauco_estacion, arauco_estacion_paseo, florida_center, mall_del_centro, paseo_quilin, plaza_alameda, plaza_egana, plaza_los_dominicos, plaza_tobalaba, plaza_vespucio, portal_la_reina, portal_la_reina_parking (17) | lm_ml_a (shared kit), lm_ml_b (names in our stroke font) | C |
| Estadio Monumental (bowl, 10 stands, benches) | monumental, _arica, _cancha, _caupolican, _cordillera, _foso, _galvarino, _lautaro, _magallanes, _oceano, _rapanui, _tucapel (12) | lm_d_c | C |
| Estación Central (shed + 2 wings) | estacion_central, _wing_e, _wing_w | lm_west_a | C |
| Edificios Turri | turri_c, turri_e, turri_e_back, turri_o | lm_lx_a | C |
| Torres de Tajamar | tajamar_a, _b, _c, _d | lm_c_a | C |
| Club Hípico (3 stands), Hipódromo Chile (2) | hipico_tribuna, _2, _3; hipodromo_tribuna, _2 | lm_c_b; lm_d_a | C |
| Museo Nacional de Historia Natural (+3 halls) | mnhn, mnhn_patio_e, _s, _w | lm_d_b (halls: -) | C |
| Cementerio General (portal, 2 hemicycles) | cementerio_portal, cementerio_hemiciclo_e, _o | lm_d_a | C |
| Cerro Santa Lucía (Terraza Neptuno ×2, Torreón, Castillo Hidalgo) | santa_lucia_neptuno, santa_lucia_terraza, santa_lucia_torreon, castillo_hidalgo | lm_c_a; lm_mid_a (Torreón: -) | C |
| Escuela Militar (+Hall de Honor), Los Dominicos | escuela_militar, escuela_militar_frente, los_dominicos | lm_east_a; lm_east_b | C |
| San Francisco (church + convent) | san_francisco, san_francisco_convento | lm_mid_a; lm_mid_d | C |
| La Chascona (street + upper house) | chascona, chascona_alta | lm_d_b | C |
| Colegio Pedro de Valdivia (+gym) | cpdv, cpdv_gimnasio | lm_d_c | C |
| La Vega Central (2 halls) | vega, vega_central | lm_d_a | C |
| Named Mapocho bridges (decision 018: landmarks) | puente_arzobispo_e, puente_arzobispo_o, puente_los_carros, puente_pionono | -; Pío Nono: lm_lx_a + rejas | C |
| Civic centre | bellas_artes, correo_central, museo_historico, municipalidad, ex_congreso, teatro_municipal, san_agustin, bolsa, ariztia, tribunales, club_union, uchile, catedral | lm_civic_a-d, lm_west_b/c/d, lm_b_e (San Agustín) | C |
| Plaza de Armas (its four sides, 8 new + the Catedral, Correo, Museo Histórico, Municipalidad above; `docs/progress/32-plaza-de-armas`) | palacio_arzobispal, parroquia_sagrario, portal_fernandez_concha, portal_bulnes, portal_bulnes_norte, edificio_edwards, edificio_plaza_de_armas (the mirrored tower), odeon (the round pergola); statues: `kit_aliases.yaml` `items` (Valdivia, Libertad Americana, pueblos indígenas, two cardinals) | lm_plaza_a, lm_plaza_b (`bands/lm_plaza.py`) | C |
| Churches and basilicas | merced, salvador, gratitud_nacional, sacramentinos, san_borja, santo_domingo, divina_providencia, lourdes, votivo | lm_b_a/c/d/e, lm_mid_c, lm_d_b, lm_d_c | C |
| Other singles | biblioteca (lm_mid_c), uc_casa_central (lm_mid_d), estacion_mapocho, palacio_cousino, palacio_pereira (lm_b_b), palacio_errazuriz (lm_civic_b/c), mercado_central (lm_b_a), estadio_nacional, eao, santander_arena (lm_d_c), cepal, claro_arena, teatro_oriente (lm_c_b), consorcio (lm_c_a), derecho (lm_lx_a), funicular_pionono (lm_d_a), museo_memoria (lm_d_b), titanium, torre_santa_maria, bahai, planetario, fuente_alemana, san_cristobal_antenas, san_cristobal_virgen (tile materials) | as listed | C |

Source of footprints and facts: Overture buildings and OSM (ODbL); drawings and dimensions from look-only photos and Commons
(`data/landmark_refs/`, not in git). Piece modules by round: `pieces.py` (core), `pieces_d`, `pieces_east`, `pieces_east2`,
`pieces_lx`, `pieces_mid`, `pieces_west` (loaded automatically, `urbiq/landmarks/__init__.py:48+`).
Gap: the tier line for the other 117 files is "C" by the five-landmark rule (`019`); no per-landmark cost or priority is recorded.

### 1.2 Infrastructure

| Item | Source files | How made | Tier |
|---|---|---|---|
| Metro Line 4 and 5 viaducts (13 stations) | `adapter/metro.py` (installed as `sclmetro.py`), `packs/scl/metro.json` (OSM, `pipeline/metro.py`), sheet `bne_urbiq_scl_metro` (`bands/mt_metro.py`) | script-generated mesh merged into upstream's railway mesh: box-girder deck, piers by arc length, station boxes; texture sheet drawn by script | C |
| Mapocho railing on road bridges | `adapter/bridges.py` (`sclbridges.py`), `packs/scl/bridges.yaml`, band `pw_reja_full` of `bne_urbiq_scl_rejas` | plinth + iron-bar band + pillars on upstream's decks; skips 7 landmark-bridge ways and motorway classes | S+C |
| Named bridges (Arzobispo ×2, Pío Nono, Los Carros) | landmarks, see 1.1 | pieces | C |
| River colour (Mapocho and others) | `adapter/apply.py:243-259`, `adapter/space.py` `river_msg` | Lua and server patch: grey-brown opaque water | S+C |
| Comuna entry signs moved off carriageways | `urbiq/entry_signs.py`, `adapter/space.py` `town_rows` | geometry only; stock sign models | S+C |
| Night windows | `urbiq/textures/night.py` | emission maps cut from each façade sheet | S+C |

### 1.3 Vegetation

| Item | Files | How made | Tier |
|---|---|---|---|
| Plane trees (5: a-e, 9-26 m, e pollarded) | `packs/scl/code/space_kit/trees.py`, `tree_tex.py`, `packs/scl/space/tree_models.yaml`, `tools/tree_skeletons/`, DAEs `scl_tree_plane_a..e` | EZ-Tree (MIT) skeletons via Node → Python meshing → script-drawn bark and leaf PNGs, 3 LODs + trunk collision | C |
| Jacarandas (4: a-d; a-c in bloom) | `scl_tree_jacaranda_a..d` | same | C |
| Small street trees (4) and natives (3) | `scl_tree_street_a..d`, `scl_tree_native_a..c` (reuse other skeletons, other leaf atlases) | same | C |
| Cypress, palms, pines, eucalyptus, poplar, deciduous | upstream `trees.lua` groups, mapped by `trees.yaml` taxa | stock | S+C (S uses stock for all, `generic.yaml:7-12`) |
| Trees on bare park lawn | `urbiq/parkfill.py`, `packs/scl/space/parks.yaml` `trees`, `parks.json`, `lawns.geojson`; `adapter/space.py` `cell` | seeded groves on open park lawn where fewer than 5 canopy or OSM trees stand within 25 m (`docs/decisions/026-parks.md`) | S+C |
| Tree placement and per-comuna mix | `packs/scl/space/trees.json` (44,921 points: OSM trees and rows), `trees_class.json`, `trees_flagged.json`, `trees.yaml` (shares from Hernández 2016 survey, per-comuna estimate), `adapter/space.py` | pipeline `pipeline/space_data.py`; hashed pick per tree | S+C |

### 1.4 Parks and recreation

| Item | Files | How made | Tier |
|---|---|---|---|
| Lawns (11,559), flower beds (123), median strips (17) | `space/lawns.geojson`, `flowerbeds.geojson`, `ground.json`; `adapter/space.py` `ground_under/over` | OSM polygons painted on the terrain layer LAWN | S+C |
| Park paths (5,227), plazas (194), pedestrian streets (324) | `space/paths.geojson`, `plazas.geojson`, `pedestrian_streets.geojson`, `paving.json`; sheet `tiles_paving.yaml`, `bands/paving.py` | mesh overlay cut by carriageways; our paving materials (`bne_urbiq_scl_paving_*`); `generic.yaml` swaps stock materials | placement S+C; our paving C |
| Stadiums, hippodromes, Santa Lucía, cemetery | landmarks (1.1) | pieces | C |
| Dry parks painted GRASS | `parks.yaml` `grass`, `parks.json` `green`, `adapter/space.py` `ground_under`, `ground_over` | a park with under 60 % green satellite lawn pixels is GRASS, which upstream's `photo_lawns` does not turn to dirt | S+C |
| Park structures (kiosks, toilets, pavilions) | `rules.yaml` `park`, `urbiq/parks.py` (section 6) | a classless, nameless small footprint in a park is the stock generator's | S+C |

### 1.5 Commerce

| Item | Files | How made | Tier |
|---|---|---|---|
| Liber (mid supermarket) and Jambo (big box) | `urbiq/supermarkets.py`, `packs/scl/supermarkets.json` (289 stores), `archetypes/liber.yaml`, `jambo.yaml`, `bands/super.py`, sheet `bne_urbiq_scl_super` | archetype + script-drawn bands; section 4 | S+C |
| Express supermarket shopfront | band `super_express` | ground band replaced on a mixed building | S+C |
| Strip commercial, commercial low, galpón | `archetypes/strip_commercial.yaml`, `commercial_low.yaml`, `galpon.yaml`; sheets `bne_urbiq_scl_strip`, `facade_low`, `low_*` | script-drawn | strip S+C; the other two have v1 twins |
| Shop signs (30,893) | `urbiq/signs/` (stroke font `font.py`, atlas), `packs/scl/signs/signs.json` (`pipeline/shop_names.py`), `tiles_signs.yaml` | board quad + one quad per letter, from OSM and Overture place names; real names kept except Lider → Liber, Jumbo → Jambo (`pipeline/supermarkets.py:295`) | S+C |
| Mall name boards | `bne_urbiq_scl_lm_ml_b` | stroke lettering, no logos | C |
| Front walls and rejas | `urbiq/frontwall.py`, `packs/scl/frontwalls.yaml`, sheets `bne_urbiq_scl_rejas`, `bne_urbiq_scl_low_d` | one textured quad per wall run, block-aware | S+C |

### 1.6 Buildings and archetypes (21, `packs/scl/archetypes/`)
Drawn floor by floor, one quad per wall per floor (`urbiq/mesh/building.py`), façades from band sheets drawn by script. `v1` = has a pre-photo twin worn in `simple`.

| Archetype | Sheets | v1 | Archetype | Sheets | v1 |
|---|---|---|---|---|---|
| neoclassic | facade_old, old_c | v1 | highrise_res | apt_a, apt_b, facade_apt | v1 |
| rowhouse_1900 | facade_old, old_a, old_b | v1 | midrise_res | apt_a, apt_b, facade_apt | v1 |
| colonial_row | facade_old, old_a | v1 | glass_tower | apt_c, apt_d, facade_apt | v1 |
| modern_continuous | facade_mod, old_b, old_d | v1 | brutalist_slab | apt_a, apt_b, facade_apt, facade_mod | v1 |
| suburban_house | facade_low, low_a, low_b | v1 | social_block | apt_c, facade_apt | v1 |
| commercial_low | facade_low, low_c, low_d | v1 | galpon | facade_low, low_b, low_d | v1 |
| bloque_walkup | bloque | - | poblacion_house | poblacion | - |
| casa_50s | casa50 | - | condo_house | condo | - |
| torre_residencial | torre | - | parish_church | church | - |
| strip_commercial | facade_low, strip | - | liber, jambo | super | - |

Shared tile materials: `tiles.yaml`. Rules: `rules.yaml`, `zoning.yaml`, `neighbourhoods.yaml` (hand-drawn), `zones_open.json` (69 zones),
`zones_corridor.json`, `archetype_traits.yaml`. Gap: the 9 non-v1 archetypes and the 12 v1 twins are one folder each with no per-archetype tier label.

### 1.7 Street furniture and public space (13 hand-built shapes, `packs/scl/code/space_kit/pieces.py`, DAEs in `packs/scl/space_kit/`)
Each is a Python function returning near and far meshes and a collision mesh; flat PBR colours (`COLOURS`, `pieces.py:21-30`), no textures.
Placement: OSM points/lines in `space/kit.json` (4,675 points, 111 railing lines), group names mapped by `kit_aliases.yaml`. All C (S uses stock bench, stock post, French iron railing; fountains, statues, monuments not drawn: `generic.yaml:27-35`).

| Item | DAE group(s) | Height | Note |
|---|---|---|---|
| Park bench (cast-iron scrolls, wood slats) | scl_bench_park | 0.87 m | 2 of 3 benches picked |
| Stone bench | scl_bench_stone | 0.45 m | |
| Historic farol lamp | scl_lamp_farol | 4.0 m | `streetlight` group |
| Avenue pole (swan-neck) | scl_lamp_avenue | 9.75 m | built and in `kit.yaml`, but placed nowhere: `kit.json` has no such group (groups: bench, streetlight, scl_monument, scl_fountain, scl_statue, scl_railing_park) and `kit_aliases.yaml` maps `streetlight` to the farol only |
| Park railing panel (spear tops, plinth) | scl_railing_park | 1.17 m, panel 2.5 m | OSM `barrier=fence` at parks |
| Bollard | scl_bollard | 0.82 m | built, placed nowhere (same reason) |
| Fountains: round S/L, octagon S/L | scl_fountain_round_s/l, scl_fountain_octagon_s/l | 2.4-3.6 m | OSM and Overture fountains |
| Monuments: equestrian, standing figure, obelisk | scl_monument_equestrian, _standing, scl_obelisk | 5.5-8.2 m | `scl_monument` / `scl_statue` groups |

Stock (not ours): upstream's lamp lenses (renamed `SCL_LENS`, dimmer), bus stops, signals, road furniture.

### 1.8 Signs
Shop signs and mall boards in 1.5. Road, direction and town-entry signs are upstream's (entry signs relocated, 1.2). No Santiago sign model exists.

## 2. Data sources

### 2.1 What BeamNG.Earth fetches itself (`upstream/CREDITS.md`, `upstream/server/`), as relevant to Santiago
| Source | Used for | Licence | Layer |
|---|---|---|---|
| Overture Maps release 2026-10-21.0 (buildings, transportation, base: water, land use, infrastructure; places; divisions), from `overture_stac_2026-10-21.0.json.gz` via `server/overture.py`, `mapdata.py` | footprints, roads, water, land use, gas stations; carries OSM, Microsoft ML, Google Open Buildings, Esri Community Maps, TomTom, USGS 3DEP | ODbL 1.0 with CC BY 4.0 parts (Esri, Google) | buildings, roads, vegetation base |
| ESA WorldCover 10 m 2021 | land cover per cell | CC BY 4.0 | vegetation, ground |
| Meta and WRI canopy height v2 | canopy height per cell | CC BY 4.0 | vegetation |
| Mapterhorn terrain tiles (AWS Terrarium fallback) | elevation | per source | terrain |
| EOX Sentinel-2 cloudless 2023 / 2016 (and the project's own tile host `tiles.tgforever.net`, WorldCover composite `bngs2`) | ground imagery, colour match | 2023: CC BY-NC-SA 4.0; 2016: CC BY 4.0 | terrain |
| OSM weekly shards on BeamNG.Earth-data (rail tags, highway signs) | railway tags, signs | ODbL | infrastructure |
| Open-Meteo | weather | CC BY 4.0 | - |
| Wikidata (bridge types), Nominatim, Photon, Overpass (search), 3D Model Repository (`3dmr=` tag) | bridge type, map search, optional landmark models | CC0 / ODbL / per model | infrastructure |
| Overture divisions (`places_<release>.json.gz`) | town names, direction signs | ODbL | signs |
Not relevant to Santiago: country-specific sets (IGN, NVDB, German LoD2, USGS, NAIP, HK, Canadian DEMs and orthos).

### 2.2 What we add (`pipeline/`, committed outputs in `packs/scl/`)
| Source | Licence | What we use | Script / output | Layer | Ships |
|---|---|---|---|---|---|
| OSM via Overpass: comunas, land use, names, heritage polygons, POIs, trees, parks, paths, fountains, benches, lamps, fences, Metro | ODbL | zones, area, space data, signs, supermarkets, Metro | `area.py`, `open_data.py`, `space_data.py`, `space_scope.py`, `shop_names.py`, `metro.py`, `supermarkets.py` → `area.json`, `zones_open.json`, `space/*`, `signs.json`, `metro.json`, `heritage_osm.json` | all | yes |
| Overture buildings 2026-10-21.0 (DuckDB over HTTPS) | ODbL (+CC BY 4.0 parts) | footprints for landmarks, supermarkets, signs | `buildings.py` → `data/` only | buildings | derived keys only |
| Overture places (same release) | CDLA Permissive 2.0 per `pipeline/shop_names.py:6` (the brief says ODbL: treat as ODbL when mixed with OSM) | shop names, supermarket matches (confidence ≥ 0.5) | `shop_names.py`, `supermarkets.py` → `signs.json`, `supermarkets.json` | commerce | yes (derived) |
| Google Open Buildings 2.5D Temporal (2023) | CC BY 4.0 | floors band per footprint, tower floors | `open_buildings_*.py` → `open_heights.json` (423k footprints) | buildings | yes |
| Wikidata items with height, floors, inception | CC0 | coverage test only | `wikidata_*.py` → `data/open_sources/` | researcher | no |
| Spanish Wikipedia barrios list | CC BY-SA | read as knowledge for hand-drawn neighbourhoods; not copied (decision 012) | `wikipedia_barrios.py` → `data/open_sources/` | zones | no |
| Hernández 2016 tree survey (literature) | cited | tree mix shares | by hand in `trees.yaml` | vegetation | yes |
| Mapillary and Commons photos | CC BY-SA, per file | look-only references | `data/reference/`, `data/landmark_refs/` | textures, landmarks | no pixel ships |
| EZ-Tree (Daniel Greenheck) | MIT | tree skeletons | `tools/ez_skeleton.mjs` | vegetation | skeleton JSONs in `tools/tree_skeletons/` |

Restricted sources: none. The SII cadastre, the exposure model and the CMN register were dropped on 3 Dec (`docs/decisions/028-no-restricted-sources.md`); `rules.yaml` and `zoning.yaml` hold zone knowledge written from open sources.
Gap: attribution strings for ODbL, Open Buildings and Overture's CC BY 4.0 parts are not yet in the mod text (HANDOVER "Later").

## 3. How the existing models were made

### 3.1 Landmarks (all rounds)
1. Pick the building (user approves list; `docs/scope/landmarks_next.md`); find its live footprint with `tools/landmark_live.py KEY` (reads upstream's cached map data) so the match point equals what the server sees.
2. Collect look-only references (Mapillary, Commons) in `data/landmark_refs/<key>/`; a web-research agent did a first sweep (cost row "Landmarks: web reference research").
3. Write `packs/scl/landmarks/<key>.yaml`: name, `overture_id`, `area_m2`, `match`, `bearing`, `floors`, `simplify`, `max_verts`, `colors`, `parts` (body, prism, box, roof, revolve, pediment, columns, merlons, …). New piece types go in a new `urbiq/landmarks/pieces_<name>.py` (auto-loaded).
4. Draw its façade bands: a new sheet `packs/scl/sheets/bne_urbiq_scl_lm_<round>_<x>.yaml` plus a module in `packs/scl/code/bands/lm_<round>*.py` (8 bands of 512 px on 2048×4096, numpy + Pillow, near-white walls tinted by the part), or tile materials in `tiles_lm_*.yaml`.
5. Preview: per-round scene script `tools/render/lm_<round>_scene.py` writes OBJ + cameras on the real footprint with neighbours as grey blocks; `tools/render/render.py` renders it headless in Blender (Blender is a renderer only; no model is authored in Blender). Compare scripts `lm_*_compare.py` put it next to the reference.
6. Tests per round `packs/scl/tests/landmarks/test_<round>.py`: YAML complete, match point inside the live outline (`*_outlines.json` snapshots for d, lx, malls), every LOD draws on every ring, triangle budget, determinism, closed collision solid, height equals drawn top, front faces the bearing. Plus `tests/test_dead_config.py`.
7. Copy renders to `docs/progress/NN-name/` with a README line; list doubts only the game can settle (scale, z-fighting).

Ad hoc or inconsistent:
- Sheet and module names follow the round, not the building: `lm_b_*`, `lm_c_*`, `lm_civic_*`, `lm_d_*`, `lm_east_*`, `lm_lx_*`, `lm_mid_*`, `lm_ml_*`, `lm_west_*`; tile sets `ld_*`, `lmw_*`, `lm_*`. A landmark can span 3-4 sheets (`ex_congreso`, `san_agustin`).
- No single render or compare tool: 13 scene scripts, 5 compare scripts; `tools/render/landmarks_scene.py` reads only the corridor parquet, so rounds b-e and malls carry their own.
- Outline snapshots exist only for rounds d, lx, malls; others rely on the corridor parquet.
- Stale text: `packs/scl/landmarks/README.md` and the `urbiq/landmarks/__init__.py` docstring still say "corridor" and `packs/scl/landmarks.yaml` (HANDOVER item 4).
- Quality is uneven: first-round "quick" models (20 of them) were rebuilt from photos (east, mid, west); later rounds started photo-referenced. Several keys carry no band sheet (flat colour or tiles).
- Costanera and GAM are drawn in `simple` with the same models as `complex`; no "simple" landmark variant exists.

### 3.2 Space-kit models (13) and trees (16)
Kit: `packs/scl/code/space_kit/pieces.py` builds each shape from primitives in `mesh.py` (bars, cylinders, basins; metres, z up, origin at base centre; bench faces -y, lamp arm reaches -y) with a near and a far mesh and a collision mesh; `tools/build_space_kit.py` writes the DAEs (`dae.py`, layout copied from upstream's `write_dae`), `main.materials.json` (flat PBR colours) and `kit.yaml` (heights, caps, spacing); `--obj` writes a row for Blender. Triangle caps per shape in `pieces.cap`. Tests: `tests/test_space_kit.py` (files, caps, determinism, origin conventions), `test_space_polish.py`. Renders: `tools/render/space_kit.py`, `space_kit_sheet.py` → `docs/progress/09-space-kit/`. References: `data/reference/space_kit/index.json` (look-only, "drawn as types").
Trees: `tools/build_trees.py --skeletons` (Node) grows EZ-Tree skeletons from `tree_models.yaml`; `trees.py` meshes bark tubes and alpha-tested leaf cards in 3 LODs (caps per species) with a trunk collision mesh; `tree_tex.py` draws bark and leaf-cluster PNGs (seeded, tileable); DAEs and PNGs in `packs/scl/space_kit/`. Tests `test_trees_models.py`, `test_trees_comunas.py`; renders `tools/render/trees.py`, `trees_sheet.py` (`docs/progress/11-trees`, `21-trees-comunas`).
Inconsistent: kit shapes are Python functions, landmarks are YAML parts; furniture has flat colours, trees and landmarks have drawn textures; street, native and some jacaranda variants reuse another variant's skeleton (`skeleton:`) with a different leaf atlas; the avenue lamp and the bollard are built but never placed; no scale-in-game check is automated.

### 3.3 Archetypes and bands (for the texture designer)
`archetypes/<name>.yaml` (families, floor heights, roofs, palette, wall) + `sheets/bne_urbiq_scl_<name>.yaml` (band slots) + `textures/bands/<family>.py` (`@band` functions on a `Canvas`: `prims.py` plaster, windows, balconies, grime; deterministic by seed). Run `python -m urbiq.textures --out out/textures --only <material> --scale 0.25`. Photo passes: 6-10 look-only photos in `data/reference/<type>/` + `observations.md`, then bands redrawn (`docs/progress/06`, `08-*`). Rule: wall near-white (tinted by the building), glass and iron in their own colours.

## 4. Supermarkets

How `packs/scl/supermarkets.json` is built (`pipeline/supermarkets.py`):
- `fetch`: 14 comunas from OSM, OSM `shop=supermarket` (Overpass), Overture places in grocery and supermarket categories (confidence ≥ 0.5, line 42), Overture footprints.
- `build` (line 232): each place matched to the footprint that contains it, else the nearest within 25 m; one store per building (non-express outranks express); `format_of` (217-230): footprint under 900 m² → Liber `express`; Lider → Liber `box` (any size above 900); Jumbo ≥ 900 m² → Jambo `big` (below: left to stock); other chains Jambo from 4,000 m², else Liber `box`; ≥ 25,000 m² (a mall) or < 60 m²: left to stock (`EXPRESS_MAX`, `BIG_MIN`, `MALL_MIN`, lines 49-51).
- Output: 289 records `{lat, lon, brand, format, chain, area, comuna}` keyed by the footprint centre: Liber box 128 (32 Lider), Liber express 124 (46 Lider), Jambo big 37 (10 Jumbo). Chains: Lider 78, OK Market 51, Santa Isabel 44, Unimarc 32, Tottus 21, Jumbo 10, others.

How used:
- `urbiq/supermarkets.py:30-40` `at()`: nearest store within `REACH_M = 8` m (line 15). `ARCHETYPE = {box: liber, big: jambo}` (line 16).
- `urbiq/classify.py:110-112` returns `liber`/`jambo` for box and big (before any zone rule); `:136-138` family `own` (chain Lider or Jumbo: wordmark) else `chain` (blank fascia, the real name as a shop sign); `:162-164` forces one floor; `:170-171` an `express` store keeps its building and only its ground band becomes `super_express`.
- Signs: `pipeline/supermarkets.py:295` renames Lider and Jumbo shop signs to Liber and Jambo (Express kept) and drops the sign where the wordmark is already on the wall.

Are the textures applied in `complex`? Yes by the code: nothing gates `classify.py:110`, and `liber`/`jambo` have no v1 twin, so `simple` draws them too (docs `017` and `cost_by_feature` place supermarkets in complex only: code differs). They are applied to the 289 footprints above (165 whole-building Liber/Jambo, 124 shopfront bands), only inside the 14 comunas, when the live footprint centre lies within 8 m of a stored centre. Whether the game shows them was not checked here (the user's game is running).

Colours follow the real brands? No, by design (`super.py:1-9` docstring; playbook: real brand logos and colours never appear).
| | Real brand | Ours | File:line |
|---|---|---|---|
| Líder | blue and yellow | Liber: plum `(0.33,0.14,0.38)` and cream `(0.95,0.90,0.78)`, grey-white metal panels | `bands/super.py:20` PLUM, CREAM; `_liber` 202-; express fascia PLUM `:282` |
| Jumbo | green with orange and yellow accents | Jambo: burnt orange `(0.80,0.36,0.11)` and charcoal `(0.20,0.21,0.23)`; yellow only on dock bollards `(0.90,0.72,0.10)` | `:21` ORANGE, CHARCOAL; `:24` YELLOW; stripes `:114,153,171`; bollards in `jambo_dock` |
Only a loose echo: Jambo's orange matches Jumbo's orange accent; there is no green, and no blue or yellow in Liber. Wordmarks "Liber" and "Jambo" in our stroke font (`urbiq/signs/font.py`), never the real names, on the 42 Lider/Jumbo boxes (32 Liber, 10 Jambo) that carry `own`; the other chains' 123 boxes (96 Liber, 27 Jambo) show a blank fascia with the real chain name as a shop sign.
Gap: other chains (Santa Isabel, Unimarc, Tottus, OK Market) still show their real names on signs; the parody-name set for them is open (HANDOVER "Later").

## 5. Brand data

Cached data (MAIN `data/raw/overpass/osm_pois_*.json` ×14, `sm_osm_*.json` ×6; strips of the area, named features only: `pipeline/shop_names.py:38-41`). 12,657 unique elements; 11,849 carry `shop` or `amenity`.
- `brand` on 2,086 (17.6 %); `brand:wikidata` on 2,010 (17.0 %); `operator` on 779. 241 distinct `brand` values, 216 distinct `brand:wikidata`.
- By sector (brand-tagged / total): pharmacy 348/555, bank 287/348, supermarket 297/516, fast_food 240/664, fuel 111/137.
- Overture places (`places_corridor_bbox.parquet`, 72,691 rows): the cache keeps only `id, name, category, confidence, lon, lat`. No brand field is cached. To count Overture brands, re-run the DuckDB query of `pipeline/shop_names.py` (`fetch_overture_places`, ~lines 53-75) adding `brand.names.primary` and `brand.wikidata` (Overture places schema); a bbox-filtered range read of the places files, expected tens of MB, not run (read-only task).

Top 30 `brand` values (OSM tag, same elements):
| # | Brand | n | Sector | # | Brand | n | Sector |
|---|---|---|---|---|---|---|---|
| 1 | Cruz Verde | 140 | pharmacy | 16 | Shell | 47 | fuel |
| 2 | Lider | 121 | supermarket | 17 | Subway | 45 | fast food |
| 3 | SalcoBrand | 94 | pharmacy | 18 | BCI | 36 | bank |
| 4 | Castaño | 83 | bakery, cafe | 19 | Chilexpress | 34 | post |
| 5 | Oxxo | 80 | convenience | 20 | Scotiabank | 31 | bank |
| 6 | Santa Isabel | 69 | supermarket | 21 | Dunkin' | 29 | fast food |
| 7 | Starbucks | 63 | cafe | 22 | Itaú Corpbanca | 28 | bank |
| 8 | Copec | 62 | fuel | 23 | Tottus | 28 | supermarket |
| 9 | Farmacias Ahumada | 59 | pharmacy | 24 | McDonald's | 25 | fast food |
| 10 | Farmacias del Dr. Simi | 55 | pharmacy | 25 | KFC | 22 | fast food |
| 11 | OK Market | 54 | convenience | 26 | Jumbo | 21 | supermarket |
| 12 | Banco Estado | 53 | bank | 27 | Papa John's | 21 | fast food |
| 13 | Banco Santander | 51 | bank | 28 | Burger King | 20 | fast food |
| 14 | Banco de Chile | 49 | bank | 29 | Santander | 17 | bank |
| 15 | Unimarc | 48 | supermarket | 30 | Entel | 12 | phone shop |
Notes: "Banco Santander" and "Santander" are one chain (68). Chains present by name but without a `brand` tag (undercounted): Under Pizza 14, Aramco 12, Doggis 6, Farmacias Knop 6, Banco Edwards-Citi 5, Banco BICE 5. `Lider` 121 here against 78 `lider` stores in `supermarkets.json` (which needs a footprint match and the Overture-OSM merge). Shops tagged `shop=yes` are 1,060 with no brand.
Gap: the cache is names-only and the Overture side has no brand column; a brand-to-parody-name table would need the Overture fetch.

## 6. Houses in parks

Where an archetype is assigned: `urbiq/classify.py` `archetype_of` (line 98+), called from `classify()` (line 148+) with the adapter's `Building` (`adapter/santiago.py:196-212`).
- No part of the path reads parks, land use or leisure: `grep park|leisure|garden` finds nothing in `classify.py`, `area.py`, `model.py`, `adapter/santiago.py`. The `Building` has `cls` (Overture class lower-cased, `adapter/santiago.py:210`), name, floors, height, year only.
- Skips (`classify.py:105-109`): class in `rules.yaml:25-28` (`kiosk`, `hut`, `shed`, `service`, `tent`, `roof`, `canopy`, `carport`, `garage`, `parking`, …), name in `rules.yaml:29` (catedral, basílica, templo, estadio, estacionamiento), area under `min_area: 25` (`rules.yaml:11`). Not skipped: `toilets`, `pavilion`, `gazebo`, `pergola`, `restaurant`, `civic`, and any building with no class.
- The zone of the point decides the rest (`zone_of`, `classify.py:49-53`); parks are not zones. With no floors or height mapped, the building takes the first `unknown` row of its zone whose `max_area` fits: e.g. poblacion zone `rules.yaml:265-266` ≤ 150 m² → `poblacion_house` 0.85; estates_6080 `:254-255` ≤ 200 m² → `casa_50s` 0.7, `poblacion_house` 0.15; corridor zones `suburban_house`, `rowhouse_1900`, `colonial_row` for small footprints (e.g. `rules.yaml:101-102`).
- Open Buildings floors (`adapter/santiago.py:205-207`) then give the footprint a floors band, which pushes small structures into the `known` mixes instead.

Likely cause: a park structure mapped as a plain `building=yes` has no Overture class, no name, 25 m² or more, so it passes every skip rule and takes its zone's small-footprint mix, which is houses. Measured on MAIN's area building table (`data/area/buildings/buildings.parquet`, 556,731 footprints) against the filled polygons of OSM parks, gardens and recreation grounds (`space/lawns.geojson` kinds park, garden, recreation_ground): 1,677 footprints sit inside; 1,478 of them have no class; 1,079 pass the skips (598 stay stock). The classifier (open setup, no floors, my own seed stand-in so the split is indicative) gives them: poblacion_house 212, casa_50s 181, condo_house 174, suburban_house 142, commercial_low 174, galpón 77, bloque_walkup 44, rowhouse_1900 25, colonial_row 18, midrise_res 23, parish_church 4; about 750 are house archetypes, 640 of the 1,079 are under 150 m². A real church or school inside a park also gets a house if its class is empty. Caveat: OSM `park` polygons also cover residential or club land, so some of these are real houses.
Fixed 2026-12-03 (`docs/decisions/026-parks.md`): `rules.yaml` `park` and `urbiq/parks.py`; 977 footprints of the 14 comunas go to the stock generator (the count above used lawn polygons only; park outlines now come from `parks.json`). Still open: OSM `amenity`/`leisure` tags on the building itself are not read.

## 7. Agent roles

Defined in docs (`AGENT_BRIEF.md`, `decisions/024`, `PLAYBOOK.md`, `agents/README.md`, `release/split_proposal.md`): orchestrator (main session, dispatches, merges), integrator (merges, runs all checks, installs), and "agents" per family: textures (one per family), public space, signs, classifier, landmarks (up to three by part of the city), plus one-off research agents (data search, prior art, licence reading, web references) and experiment agents (A/B, audits). There is no named researcher, classifier, modeler, texture designer or QA role in the docs; these map the work the transcripts show (`docs/agents/cost_by_feature.md`, `briefs/`).

| Role (docs name / proposed) | What it does today | Layers |
|---|---|---|
| Orchestrator (docs) | dispatches, decides order, talks to the user, merges | all |
| Integrator (docs) | merges worktrees, `tools/check.py`, `apply.py`, install on request | all |
| Researcher (implied: data search, licence, web-reference agents) | finds sources and refs, reads licences, writes `data/reference/*/index.json`, `observations.md`; `pipeline/*` fetch | data sources 2; landmarks (refs); textures (photo passes); zones knowledge |
| Classifier (docs: "one for the classifier") | `rules.yaml`, `zoning.yaml`, `neighbourhoods.yaml`, `urbiq/classify.py`, zone scoring (`tools/score_*`, `classify_area_map.py`), supermarket matching | buildings, commerce, parks (gap 6) |
| Modeler (implied: landmark, public-space, kit, trees, Metro, bridge agents) | YAML parts and `pieces_*`, `space_kit/pieces.py`, trees, `adapter/metro.py`, `bridges.py` | landmarks, infrastructure, street furniture, vegetation |
| Texture designer (docs: "one agent per family of textures") | `packs/scl/code/bands/*.py`, `sheets/*.yaml`, archetype yamls, paving, signs lettering, night maps | buildings, commerce (Liber, Jambo, signs), landmarks' façades, parks (paving) |
| Tester / QA (implied; the integrator and each agent) | `tools/check.py`, `lint_tiles.py`, budget reports, `tests/`, Blender renders next to references, a verified/unverified list | all; in-game checks only by the user |
| Data/pipeline engineer (implied) | `pipeline/*`, `tools/heavy.py` runs | data layers |
| User | picks tier, area, landmark list; checks in the game; decisions (`017` open) | all |

Gap: nothing yet splits "modeler" from "texture designer" for landmarks (one agent did both per round) or assigns QA to a separate agent.
