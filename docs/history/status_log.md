# Status and handover (2026-11-29)

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register) were dropped and their files, tools and figures removed (`docs/decisions/028-no-restricted-sources.md`). What mentions them is history.

> Superseded on 2026-12-03 by `docs/STATUS.md` (a snapshot) and `docs/HANDOVER.md`. This is the old dated log, kept as
> history. Names in it are as they were then: the setups `open`, `nocadastre`, `basic` and the old `simple` and
> `complex` were renamed on 2026-12-02 (`docs/decisions/016-release-tiers.md`), and the area is no longer the corridor.

Read `CLAUDE.md` first (goal, layout, commands, rules), then this. This file says where the project is and what
is outstanding. It is not an instruction to start any of it: the user decides what to do next.

## Where we are
The second version was driven by the user (city recognisable, look approved). On 2026-11-28 eight agents built the
approved items and public space tiers A + B; all is merged into `main`, wired in, and installed (see "Install" below
for whether the install finished). Nothing of it has been seen in the game yet.

In the corridor (Pajaritos to Los Dominicos, 600 m each side of the Alameda / Providencia / Apoquindo axis):
- 13 archetypes (new: `parish_church`, 4 era families), chosen by zone, year, use, material and now name
  (`when: {name: [...]}` in `scl/assets/rules.yaml`).
- 27 band sheets (new: `bne_scl_church`), 65 materials (new: 5 paving tiles, `bne_scl_signs`), all drawn by script.
- 31 landmark files. Far away they keep a lite model.

### New on 2026-11-28 (all offline-verified only)
| Item | What | Code |
|---|---|---|
| Public space A | Parks, gardens, Alameda median painted LAWN; pedestrian streets PAVERS at measured width; corridor tree mix (plane-tree stand-ins = large oak/beech, palms, cypress, eucalyptus, pines) | `adapter/space.py` (installed as `server/sclspace.py`), `scl/assets/space/trees.yaml`, `pipeline/space_ground.py` |
| Public space B | Mapped OSM trees where the canopy has none; street kit as Forest rows; paving mesh 4 cm over the ground (Paseos: `paving_paseo`, plazas: `adoquin`, park paths: `maicillo`) | same, `scl/assets/space/kit_aliases.yaml` |
| Space data | 1,660 lawns, 138 pedestrian streets, 1,395 paths, 92 plazas, 8,785 trees, 1,865 kit points (plaques, murals, busts left out) | `pipeline/space_data.py` -> `scl/assets/space/` (ODbL) |
| Street kit | 13 DAE shapes with LOD + collision: park and stone bench, farol, avenue lamp, railing, bollard, 4 fountains, equestrian and standing monument, obelisk | `scl/space_kit/`, `scl/assets/space_kit/`, `tools/build_space_kit.py` |
| Paving | 5 seamless tiles: paseo slabs, baldosa, adoquÃ­n, maicillo, tactile | `scl/textures/bands/paving.py`, `tiles_paving.yaml` |
| Parish church | 19 of 22 churches/chapels (3 are landmarks); ~44 mapped only as place of worship stay stock | `parish_church.yaml`, `bands/church.py` |
| Shop signs | 8,614 named signs on 4,566 buildings from OSM + Overture; script-drawn stroke font; board + one quad per letter, glyph atlas with alphaTest; chains in neutral boards, no logos | `pipeline/shop_names.py`, `scl/signs/`, hook in `scl/mesh/building.py` |
| Night windows | Emission maps for every band sheet in 3 steps (evening, 23:15, 3:00) registered in upstream's `nightlights.lua` | `scl/textures/night.py`, `docs/scope/night_windows.md` |
| Front walls | Wall / reja / gate quads before low houses with a 1-15 m setback, gap measured in upstream's `doors()`; upstream's inferred fences give way on our buildings | `scl/frontwall.py`, `scl/assets/frontwalls.yaml` |
| Fast install | `adapter/apply.py` skips the 9-min texture export when the PNGs, sheets and exporter are unchanged (`out/export.stamp`; delete it to force) | `adapter/apply.py` |

### The 14 comunas (2026-11-29, offline-verified only)
- Zone types of the outer comunas use the six new archetypes (`scl/assets/rules.yaml`, `docs/scope/area_interface.md`);
  outside the corridor the global house and tower rules give way to the zone's mix, and a zone entry can name comunas.
  The corridor classifies exactly as before (`tools/area_equiv.py --mode corridor`: 0 differ). Shares per comuna:
  `tools/comuna_table.py`.
- Area-wide runtime data: public space (`pipeline/space_scope.py` fetches Overpass in strips, then `space_data`,
  `space_ground`: 44,921 trees, 11,559 lawns, 5,227 park paths; Overture land use and points are still corridor-only),
  shop signs (30,936 on 20,502 buildings). Largest committed runtime file 5.7 MB.
- Not seen in the game: the new archetypes in the outer comunas, the area-wide paint and kit, the signs there. Tile
  budget on 20 dense tiles of 10 comunas: at most 10,531 triangles, 0.37 s.

### Merged into `main` on 2026-11-29, NOT installed
1,689 project tests and upstream's 235 building tests (on a fresh patched clone) pass.
- After-drive fixes: tile lint (`tools/lint_tiles.py`; paving on carriageways 28,293 -> 99 mÂ², kit 205 -> 3),
  plazas levelled to <= 3 % (`BNE_SCL_FLAT=off`), dimmer lamps, block-aware front walls, see-through reja band
  (`bne_scl_rejas`, alphaTest), tree polish.
- Supermarkets: Lider -> "Liber", Jumbo -> "Jambo", other chains Liber or Jambo by size (`pipeline/supermarkets.py`).
- The area is the 14 comunas; six new archetypes (bloque_walkup, condo_house, strip_commercial,
  torre_residencial, poblacion, casa_50s) with their sheets, 19 new materials, night maps.
- Landmarks: the approved list (1-45 without #23, with Teatro Oriente and Colegio Pedro de Valdivia PeÃ±alolÃ©n), in
  groups A-D (`docs/progress/16`-`19`). The landmark triangle cap in `tests/landmarks/test_landmarks.py` went from
  20,000 to 24,000 (more landmarks, none heavier).
- Malls (2026-11-30): 13 big malls as 17 landmark keys on a shared kit, `ml_` bands in `bne_scl_lm_ml_a/_b`,
  names in the sign stroke font (`docs/progress/20-malls/`). Heights and main fronts are estimates (no reference
  photos); Paseo Quilín's outline is unnamed on the map (the 23k m² building by its Lider); light name boards read
  weakly from afar. All landmarks on the test rectangles: 22,026 triangles (cap 24,000 unchanged).
- Not handled: OSM `landuse=vineyard` (6 areas in Peñalolén: Cousiño Macul, Aquitania, Domus Aurea): neither
  upstream nor scl draws vines.
- City-tool documents: `docs/city_tool/`.

### Merged on 2026-11-30 after the install, NOT installed
2,007 project tests and upstream's 235 building tests (fresh patched clone) pass. `tools/check.py` (stock digests)
not rerun since these merges: run it before the next install.
- Rivers in the area muddy brown (`RIVER_BROWN` in the sea.lua edit; a river touching the area is brown along its
  whole length). Comuna entry signs moved off carriageways or dropped (`scl/entry_signs.py`).
- Trees: mix per comuna from Hernández 2016 (per-comuna split estimated), new groups `scl_street` and `scl_native`.
- Metro: Line 5 (Vicuña Mackenna, 6 km) and Line 4 (Concha y Toro, 7 km) viaducts with 13 stations
  (`adapter/metro.py`, `scl/assets/metro.json`); no ramps; heights estimated.
- Bridges: diagnosis in `docs/progress/24-bridges/` (the DEM has no Mapocho channel, so decks sit at street level;
  upstream's problem). Mapocho railing replaces jersey barriers on ordinary decks (`adapter/bridges.py`,
  `skip_ways` in `scl/assets/bridges.yaml`).
- Landmarks E: Edificios Turri (4 keys, blank billboards), Facultad de Derecho, Puente del Arzobispo, Pío Nono,
  Los Carros (structure around upstream's deck; hook `santiago.on_bridge`). Landmark triangle cap 24,000 -> 30,000.
- Only in game: river colour, railing and metro concrete not dark (vertex colours), piers clear of lanes, arches
  lining up with decks, Los Carros deck, the new trees' LODs and fps.

### A/B setups (2026-12-01, offline-verified only, NOT installed)
- Five setups from one install, by server environment (`tools/play.py --setup stock|complex|nocadastre|v1tex|simple`,
  docs/TEST_DRIVE.md "A/B setups"): `BNE_SCL_SII=off` (no restricted facts),
  `BNE_SCL_TEX=v1` (the twelve original archetypes on the pre-photo sheets `bne_scl_v1_facade_*`, 4 new materials).
  Unset, every design of the area parquet is identical (digest of all 556,731). Sites: `docs/ab/sites.md`.
- Sixth setup `basic` (2026-12-01): `simple` plus `BNE_SCL_KIT=generic`, our public-space placement in stock models
  and materials only (`scl/assets/space/generic.yaml`; no fountains, statues or monuments). Unset, the tile and
  public-space digests at Centro and Providencia are unchanged. Not installed, not seen in game.
- The texture export re-encodes only the PNGs whose content changed (`export_hashes.json` beside the WebP sources).

### Zones from open data only (2026-12-01, code done, data NOT yet made)
For the pack that ships (open data only). Scope: the 14 comunas (adding the other 20 of Gran Santiago was
dropped by the user the same day; fetched files of that false start sit in `MAIN/data/area_open/`, uncommitted,
unused).
- Code (committed, tested): `pipeline/open_data.py` (OSM land use and place names in Overpass strips),
  `pipeline/zoning.py` `open_facts` / `open_cell_stats` / `area_zones(open_data=True)`, the `open:` section of
  `scl/assets/zoning.yaml` (hand-written `income` and `era` per comuna, plot-size adjustment, the type rows),
  `scl/area.py` (`zones(cadastre=False)` is the corridor's zones then `zones_open.json`), `adapter/space.py`
  `comunas_at` follows the switch, `tools/classify_area_map.py` (archetype map + shares in no-cadastre mode).
  Nothing of it reads `exp_*` or `sii*` columns (`tests/pipeline/test_zones_open.py` checks the source).
- NOT done: the data run. `tools/heavy.py` needs 11 GB free and the user's game left 2.5-7.6 GB, so the runtime run,
  the land-use fetch and the open-zones run never started. Order, each through `tools/heavy.py`, `SCL_DATA=MAIN/data/area`:
  `python -m pipeline.open_data`, `python -m pipeline.zoning open --png` (writes the committed
  `scl/assets/zones_open.json`), `python -m pipeline.runtime`,
  then `tools/classify_area_map.py`, copy to `docs/progress/27-open-zones/`.

### Open setup (2026-12-02, offline-verified only, NOT installed)
- Seventh setup `open` (`tools/play.py --setup open` = `BNE_SCL_SII=off` + `BNE_SCL_OPEN=on`, `scl/switches.py`): the open
  zones and neighbourhoods apply in the corridor too, heritage from OSM (`heritage_osm.json`, no CMN), floors by
  OSM / Overture, then Open Buildings (`open_heights.json`, CC BY 4.0, 4.7 MB, 423k footprints), then the zone rule.
  `zones_open.json` was rebuilt without the CMN polygons (OSM has only a few dozen heritage polygons, so the old-centre
  rule rests on the comuna era). Four neighbourhood outlines refitted. Light calibration of the rules that drive the
  output, open setup only: `open_adjust` factors in `rules.yaml`, `era_shift` in `zoning.yaml` `open:`;
  `docs/zones/knowledge_predictions.md` stays the blind record. Output scored with `tools/score_output.py`
  (archetype -> era / material / use through `tools/design_bins.py`). With the switch unset the other six setups give identical tile and
  public-space digests at Centro and Providencia.

### Shipping (decided 2026-11-30, not started)
Ship the Santiago map and the city tool this week. Patch installer on BeamNG.Earth's own Python with pre-exported
textures; propose a regional-pack hook to BeamNG.Earth. The restricted sources were later dropped (`028`).
Half-size textures if an A/B render shows little loss. Parody names for brands (malls, chain shops, billboards).
- Weak spots: the Colegio is generic (no reference photo; the user may supply photos or a description); stadium
  bowls and the Monumental's bank collide as solid blocks, the Monumental pitch sits at ground level; HipÃ³dromo
  stands generic; BahÃ¡'Ã­ petals one-sided. HipÃ³dromo, the Cementerio's west hemicycle (Independencia) and the Templo
  Votivo (MaipÃº) are outside the area and will not show. bloque_walkup and torre_residencial are only 1-4 % per
  comuna (sparse floor data). Lint left open: 712 trees on carriageways (likely canopy overhang), lawn paint on roads
  in PeÃ±alolÃ©n / La Florida (OSM roadside grass), paving inside buildings in Recoleta / Lo Prado, signs ~21 % of
  records, front-wall lint not rerun. The server's first load of the 5x larger `ground.json` is untimed.
- To install (game closed): `adapter/apply.py` (the texture export runs: textures changed), `tools/check.py` (La
  Moneda and MaipÃº stock digests), `tools/play.py --install`. Delete `data/bne-cache` so old tiles rebuild.

## Verified without the game
- 818 project tests and upstream's building tests pass; with `BNE_SCL=off` the La Moneda digest is still stock
  (`tools/check.py`, all passed after the final apply).
- Agents' own checks: public-space previews and masks (`docs/progress/09-public-space/`), kit renders
  (`docs/progress/09-space-kit/`), paving and sign previews and night strips (in `out/`, not in git), church band
  renders. Worst tile measured by the integrator: 54 kit rows, 1,250 paving triangles, 0.3 s.
- NOT done: a corridor build with everything on (triangle and time budget per tile), renders of front walls and of
  a sign tile with the final hooks. The heavy lock blocked them while the game ran.

## For the user to check in the game
1. Parks and median green under the blurry 8 m ground photo; Paseos paved; z-fighting of the paving mesh.
2. Trees: do the stand-ins read as Santiago (plane trees on Providencia, palms in squares)?
3. Kit: scale and facing of benches, lamps, fountains, monuments; fps in Plaza de la CiudadanÃ­a / ConstituciÃ³n.
4. Signs: legible from the car? Floating off the wall? (`vertColor` + `alphaTest` untested in game.)
5. Night: windows light at dusk, fewer after 23:15 and 3:00; brightness (150 nits is a guess); any hitch at dusk.
6. Front walls in Providencia / Ã‘uÃ±oa side streets: position, overlaps with neighbours, walls on alley sides.
7. Parish churches (e.g. Santo Toribio, Gratitud Nacional): era looks right?

## Outstanding

### 1. Map cache size
Deleted on 2026-11-28 (it was ~14 GB). The `--cache-cap 8` is not holding; probable cause, not confirmed:
`upstream/server/cache.py` never evicts files used in the last hour (`PROTECT_S`). Delete `data/bne-cache` with
the server closed if the disk fills.

### 2. Known weak spots from the agents
- Plaza de Armas and the west half of Parque Forestal are outside the 600 m corridor: only partly changed.
- Our Chilean streetlights mostly give way to upstream's American lamps; OSM benches may double upstream's.
- Some paving triangles flip at sharp path bends. Paseo tile repeats visibly every 4.8 m; baldosa is grey only.
- Monuments are blocky figures; benches have straight sides; fountains have no water jets; lamps do not glow.
- Signs: only ~20 % of sign records got a board in the test tile (not traced); two-line boards too small.
- Night: one map per sheet, so the same faÃ§ade shows the same lit windows; wood-shuttered windows stay dark.
- Front walls: no parcel data, fixed 2.2 m height, style by family only.
- Church: no bell tower (one volume per design), coarse stained glass.

### 3. Not started
- Landmark refinement (#4 of the earlier list): refs in `data/landmark_refs/`; doubts unchecked in game: La Moneda
  south front, Catedral dome, Castillo Hidalgo, plaza positions at GAM, lower Costanera towers, mast heights.
- Building relief (#5): parked by the user.
- Mesher suggestions: a `side_ground` family key, the top band on side walls.
- Merged agent worktrees in `.claude/worktrees/`; all commits are in `main`. Delete only
  with the user's yes.
- The "make your own city" tool: ideas in `docs/scope/city_tool.md`. The user plans to ship next week.

## Working agreements
- Hands-off, small verified steps, commit each crucial step; say what was verified offline and what only the
  user can see in the game.
- Keep 8 GB of RAM free; one heavy job at a time (`tools/heavy.py`, which waits for 11 GB free: nothing heavy
  runs while the game is open). Ask before downloads over 1 GB.
- Agents: `docs/AGENT_BRIEF.md`. Ask the user which model before starting any.
- Never stop the user's game or server processes without their yes; ask them to close them.
- The Mapillary token lives only in `data/mapillary_token.txt`. Do not print it or copy it.
- Copy renders and maps worth showing to `docs/progress/`.

## Install
Finished on 2026-11-28 after `tools/check.py` passed: `tools/play.py --install` completed, the server loads the
Santiago module with 65 materials. Whether that run skipped the texture export by the new stamp was not captured in the
log. To play: `play.bat` (starts the server), then BeamNG.drive > Freeroam > BeamNG.Earth.

## After the first drive (2026-11-28, later)
- Installed 2026-11-28 (check passed): the statue arm fix, the plane tree and jacaranda models (`docs/progress/11-trees/`),
  the budget tools. Install: `adapter/apply.py`, `tools/check.py`, `tools/play.py --install` with the game closed.
- Budget (`docs/progress/10-budget/summary.md`): 50 of 314 tiles over 13k building triangles, all in the centre
  (km 5-8, plaster wall quads) plus one stock tile at Tobalaba; median headroom ~5.3k. The user saw no fps drop.
- User feedback still to act on: dirt paths over streets, jagged pedestrian-street edges, cannot drive into Plaza de
  Armas, front walls misplaced, plazas sloped (Copernicus GLO-30 surface model, 30 m), streetlights too bright,
  no see-through reja band, buildings too flat (relief), more landmarks (list to come from the user), a cheap
  scalable fidelity check (tile lint first, sampled vision check later).
