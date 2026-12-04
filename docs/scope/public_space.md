# Public space in BeamNG.Earth: what is drawn, what we can add

> Note (2026-12-03): the scoping study of 2026-11-27, on the corridor. Tiers A and B were built on 28 Nov and the data
> now covers the 14 comunas (`scl/assets/space/`). Its "A/B" tiers are not the release tiers simple/complex.

Data: OSM (Overpass 2026-11-27) and the Overture release the server caches (2026-10-21.0), corridor + 325 m. Files in `data/public_space/`: `spaces.geojson`, `spaces_table.csv`, `emblematic.json`, scripts. Nothing seen in-game.

## 1. What upstream draws (RECOMMENDED flags, `start.py:24-31`: trees, buildings, detail, sea)
- **Lawns: not from polygons.** Ground = WorldCover class (`surface.py:73-80`); built-up land is dirt with 90 % noise-patch LAWN (`:112-124`), reverted to dirt where the photo is not green (`photo_lawns` `:1418`). Mapped lawns (`paint_grass` `:1029`) are Europe-only: `europewalks.py:63` default off, `:88-92` returns None for lon -168..-33.
- **Park paths, pedestrian streets: not drawn.** `roads.STYLE` omits footway/pedestrian (`roads.py:77`), though the cached Overture roads hold them, named.
- **Plazas: drawn**, only Overture `land_use` subtype `pedestrian` (`surface.py:1010,1361`): painted as PAVERS terrain layer (`:1066`; Chile has no surface tag, so grey pavers, `plazas.py:135`). The mesh (`plazas.py:181`) is skipped in detail mode (`blockworker.py:1934,2522`).
- **Fountains, statues, flower beds, park railings: not drawn** (Overture has 116 fountains, 194 artworks here). `fences.py:46` draws chain-link and noise walls only.
- **Benches, lamps: drawn.** Mapped benches use the stock wooden bench (`areaprops.py:807`, `trees.lua:245`); mapped lamps the American `eca_lamppost` (`worldprops.py:126`); local lamps Europe-only (`citylamps.py:40`).
- **Trees:** CHMv2 canopy tops. Chile gets generic East-Coast oak/beech/aspen (`trees.lua:152`) and 5 % Douglas fir (Rust `regional_groups`, `lib.rs:5342`): no palms, plane trees or eucalyptus. Cache: 419k deciduous, 0 palm. Guessed street trees skip primary roads (`furniture.py:724`): none on the Alameda.
- **Water:** Mapocho is an Overture line drawn as a River object (`riverlines.py`) over a filtered 30 m DEM.
- **Ground photo:** no Chilean source (`imagery_regional.py`); the chain ends at EOX Sentinel-2 z14 (`imagery.py:155`), ~8 m/px here. Block photo is 1 m/texel (`earthd.py:407`); roads and lots are painted over it, plazas only as a layer. Parks stay blurry.

## 2. Extension points
- **Rows:** after `places.tile_rows` (`blockworker.py:1869`, twin in `earthd.py`) add `props.extend(santiago.space_rows(...))`; rows are `[group,x,y,z,yaw,scale,height,rank]` with groups from the `trees.lua` CATALOG. Copy `areaprops.STREET_MODELS`.
- **Ground:** wrap `paint_grass`/`paint_lots` (`blockworker.py:910,936`) using existing layers; a new layer needs `surface.MATERIALS` plus `terrain.lua`.
- **Mesh overlay:** `plazas.mesh/merge` pattern with our own materials; lift the `not lift` guard in the corridor.
- **New shapes:** French fences pattern: `tools/build_french_fences.py` (DAE via `Mesh/write_dae`), generated `frFenceAssets.lua`, required at `trees.lua:413`; we add `santiagoAssets.lua` plus 3 Lua lines.
- **No patch:** `local_models.json` (`threedmr.py:348`): GLB at lat/lon, unrotated, up to 400k triangles.
- Stock shapes are referenced by VFS path from the installed levels (`trees.lua:140`). I scanned the game zips: no fountain, no plane tree. Unused: `fanpalm_*`, `cypress_tree`, Italy benches and planters, Utah railings, `italy_castle_statue`.

## 3. The map
225 parks, 148 gardens, 27 squares, 915 grass polygons, 47 flower beds, 123 pedestrian lines in the corridor (10.7 km), 73 pedestrian areas, 113 fountains, 109 monuments, 8,593 mapped trees (CHM: 81k tops). The Alameda median is 10 named "Parque Central Alameda" polygons plus unnamed strips (km 1.7-6.1).

| Space | Map | km | Mapped inside |
|---|---|---|---|
| Plaza de la Constitucion | 15k m² | 5.8 | 4 fountains, 8 monuments |
| Plaza de la Ciudadania | 26k m² | 5.8 | 2.5 km paths, 4 fountains |
| Paseo Bulnes | 22k m² + 738 m | 5.7 | 39 benches, 91 trees |
| Paseo Ahumada / Estado | 625 / 558 m | 6.1-6.3 | 4 / 1 trees |
| Paseo Huerfanos, Nueva York | 840, 217 m | 5.6-6.4 | 61, 7 trees |
| Plaza de Armas (margin) | 19k m² | 6.3 | none mapped |
| Cerro Santa Lucia | 67k m² | 6.9 | 4 km paths, 14 fountains |
| Parque Forestal | 161k m² | 7.3 | 8.7 km paths, 25 benches |
| Plaza Baquedano | 11k m² | 7.8 | 31 flower beds |
| Parque Balmaceda / San Borja | 58k m² / open way | 8.4 / 7.3 | obelisk |
| Parque de las Esculturas | 18k m² | 10.6 | 1.3 km paths |
| Plaza Peru | 8k m² | 12.0 | 51 trees |
| Los Dominicos park | 62k m² | 17.0 | 2.5 km paths, 4 fountains |
| Alameda median | 62k m² | 1.7-6.1 | O'Higgins, San Martin |
| Araucano, Quinta Normal, Almagro | outside 600 m | 14.5, 3.2, 5.7 | in margin |

## 4. Menu
**A. ~10 h, low risk.** Corridor tree mix by group swap (`vegetation.py:1455`): palms, cypress, eucalyptus, existing shapes. Parks, gardens, median painted LAWN. Pedestrian lines buffered (Ahumada ~12 m) and painted PAVERS. Check by dumping masks offline. Risks: 8 m photo blur, `photo_lawns`, ground-cover cost, block-cache keys.
**B. ~35 h, medium.** Scripted Santiago paving as mesh overlay; park paths; OSM tree points and rows (new pipeline step); fountain and monument kit via Lua catalog; park railings. Risks: Lua patch, z-fight at 2.5 cm, Forest budget, upstream churn (blockworker/earthd twins).
**C. ~80-120 h, high.** La Moneda plazas, Santa Lucia, Baquedano as GLB or mesh set pieces. The 30 m DEM puts terraces and stairs wrong; local models carry no grading.
Offline: row and mask dumps, `tools/build_tiles.py`, Blender. Look and fps are in-game only.

## 5. Unknowns
LAWN on a blurred photo; Mapocho level against the DEM; ground-block cache keys; pedestrian widths (unmapped); CHM accuracy; Forest cost of dense plazas.
