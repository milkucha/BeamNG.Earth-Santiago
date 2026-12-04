# A/B screenshot sites

Note (2026-12-03): the setups were renamed to the release tiers (docs/TEST_DRIVE.md "A/B setups"). The setup numbers
below (5 `lab-simple`, 6 `lab-basic`) are the earlier A/B setups. The sites were picked on 2026-12-01 by a tool that compared
setups on a restricted source; the tool and those counts were removed on 3 Dec (`docs/decisions/028`), the sites stay.

Six places to take the same screenshot in each setup (docs/TEST_DRIVE.md "A/B setups"): within each neighbourhood, a
centre where at least a quarter of the buildings within 150 m are of the archetypes the site is meant to show. Heading:
degrees clockwise from north (0 north, 90 east).

| Site | Shows | Paste this | Heading |
|---|---|---|---|
| Centro (Lastarria / Merced) | old-town archetypes | -33.43828, -70.64066 | 240 (WSW) |
| Providencia (west, by Plaza Italia) | midrise | -33.43198, -70.62258 | 225 (SW) |
| Las Condes (El Golf) | towers | -33.41663, -70.60016 | 30 (NNE) |
| Ñuñoa (west, residential streets) | houses | -33.45220, -70.61096 | 135 (SE) |
| Puente Alto (población) | a población | -33.61192, -70.58596 | 180 (S) |
| Estación Central (Las Rejas) | blocks | -33.45528, -70.70258 | 330 (NNW) |

## How to get there
BeamNG.Earth (read from `upstream/`): press **M** for the world map, open **‹ Places** on its right, paste the
"latitude, longitude" into the **Latitude, longitude** box and press **Go** (`places.lua` `uiGoText`). From the game's
Lua console: `beamngEarth_core.teleport(-33.43828, -70.64066)` (core.lua `M.teleport(lat, lon)`). A teleport takes no
heading: turn the camera to the heading above (the minimap's compass helps). Use the same teleport in every setup
so the car lands on the same spot.

## Setup 6 (basic) against 5 (simple): the public space
Setup 6 changes only the public space's models and materials; the buildings are those of setup 5. Counted with
`tools/build_tiles.py --radius 1 --digest` (nine 256 m tiles round the site, flat ground, 2026-12-01), no switch set
then `BNE_URBIQ_KIT=generic` (the public space reads no `BNE_URBIQ_TEX`): the same places, the same
tree positions, the same paving triangles.

| Site | Trees (all of them) | Kit rows, setup 5 | Kit rows, setup 6 | Paving tris |
|---|---|---|---|---|
| Centro | 2,056: scl_street 845, scl_plane 175, scl_native 155, palm 125, scl_jacaranda 95, ... -> deciduous 1,867, conifer 115, palm 63, pine_west 9, mediterranean 2 | 32 benches, 15 farol lamps, 8 railing panels, 6 fountains, 21 monuments / statues | 32 stock benches, 15 stock posts, 9 iron railing panels | 4,755 |
| Providencia | 1,555: scl_street 757, deciduous 309, scl_plane 154, ... -> deciduous 1,481, conifer 74 | 11 benches, 2 farol lamps, 3 fountains, 3 monuments | 11 stock benches, 2 stock posts | 1,504 |

At Centro look toward Parque Forestal and the plazas of Lastarria (benches, railings, the fountains and monuments
that are gone in 6, the plazas' paving); at Providencia toward Plaza Italia / Parque Balmaceda. Trees: in 6 the
species mix is upstream's (mostly East Coast oaks, beeches and aspens), palms only where OSM maps one.
