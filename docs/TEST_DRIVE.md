# Test drive

## Start
1. Close BeamNG.drive if it is open.
2. Double-click `play.bat` in the project folder (or run `.venv\Scripts\python.exe tools/play.py`). Wait for
   "Now start BeamNG.drive". Leave that window open.
3. Start BeamNG.drive → Freeroam → **BeamNG.Earth**.
4. Press **M** for the map, paste a "latitude, longitude" from the table below into the search box, press
   **Go**, then **Teleport**. The first visit to a place takes a while; coming back is fast.

To switch the Santiago buildings off for a comparison: close the server window, then start it with
`set BNE_URBIQ=off` before `play.bat` (PowerShell: `$env:BNE_URBIQ="off"; .\play.bat`). Clear it again to switch back.

## A/B setups
One install holds all the setups (both texture sets are exported); switch only by restarting the server. Close the
server window, then from the project folder in PowerShell. The names are the release tiers (renamed 2026-12-02);
the `lab-` setups are the earlier A/B setups under their own names, kept so older screenshots stay reproducible. The
old `simple` is now `lab-simple`, and `open` is gone (it is `complex`); the old `complex` (a local setup on restricted data) was removed on 3 Dec: screenshot
folders made before 2026-12-02 use the old meanings of `simple` and `complex`.

| Setup | Command | Environment | What it shows |
|---|---|---|---|
| stock | `.\play.bat --setup stock` | `BNE_URBIQ=off` | BeamNG.Earth's own buildings |
| simple | `.\play.bat --setup simple` | `BNE_URBIQ_OPEN=on`, `BNE_URBIQ_TEX=v1`, `BNE_URBIQ_KIT=generic`, `BNE_URBIQ_TIER=simple` | the simple tier as it would ship: open zones and Open Buildings floors, pre-photo façades, stock public-space models, no Metro, only the five landmarks (ten files, some have parts) of `packs/scl/tiers.yaml` (Torre Telefónica, GAM, La Moneda, Torre Entel, Costanera Center) |
| complex | `.\play.bat --setup complex` | `BNE_URBIQ_OPEN=on` | the complex tier: photo façades, Santiago models, every landmark, the Metro, open zones and Open Buildings floors |
| lab-v1tex | `.\play.bat --setup lab-v1tex` | `BNE_URBIQ_TEX=v1` | the twelve original archetypes in their pre-photo façades and palettes (the old `v1tex`) |
| lab-simple | `.\play.bat --setup lab-simple` | `BNE_URBIQ_TEX=v1` | the two above together (the old `simple`) |
| lab-basic | `.\play.bat --setup lab-basic` | `BNE_URBIQ_TEX=v1`, `BNE_URBIQ_KIT=generic` | lab-simple with the public space in stock models and materials only (the old `basic`) |

`--setup` sets or clears exactly those variables and never installs. The same by hand (PowerShell), e.g. lab-simple:
`$env:BNE_URBIQ_TEX="v1"; .\play.bat`, and `Remove-Item Env:BNE_URBIQ_TEX`
to go back. Straight from upstream: `cd upstream; $env:BNE_URBIQ_TEX="v1"; .\run_server.bat` (or
`.venv\Scripts\python.exe start.py`), but then the map cache is upstream's default, not `data/bne-cache`.

A/B screenshots of the three tiers in one go: run `.venv\Scripts\python.exe tools\photoshoot.py` (it installs the
extension and starts the first server), start the game and load the level, paste the console line it prints. The rest
is unattended (docs/ab/camera.md "Photoshoot").

- No cache clearing: upstream keys its built tiles on every `BNE_*` variable (`server/revisit.py` code_key /
  switches_key, which the block, plan and peer caches use too), so each setup builds and keeps its own tiles in
  `data/bne-cache`. The first visit of a place in each setup is a first visit (slow); the game's own files of the
  server's output are per session (`/temp/beamngEarth/<session>/`).
- With no switch set (the base the lab setups start from) the server uses: the map's own attributes (OSM / Overture
  class, name, floors, height, OSM start_date year, roof shape, facade colour), the corridor zones (cut from the OSM
  axis), then the hand-drawn neighbourhoods and `zones_open.json`, and the OSM heritage polygons.
- lab-v1tex swaps: brutalist_slab, colonial_row, commercial_low, galpon, glass_tower, highrise_res, midrise_res,
  modern_continuous, neoclassic, rowhouse_1900, social_block, suburban_house (sheets `bne_urbiq_scl_v1_facade_*`, side by
  side in `docs/progress/26-ab-textures/`). Unchanged: the six outer-comuna archetypes, parish_church, the
  supermarkets, landmarks, tiles, front walls (they keep the current family's style), signs.
- lab-basic (the "super simple" tier: what a new city would get with no public-space models of its own) keeps every
  placement of ours (mapped trees and tree rows, paving areas and paths, lawns, plazas, benches facing their path,
  lamps, railings, the carriageway cuts, the levelled plazas) and swaps every Santiago model or material for a stock
  one (`packs/scl/space/generic.yaml`): trees in BeamNG.Earth's own groups (no comuna mix: a canopy tree keeps
  upstream's group; a mapped tree's taxon takes deciduous, mediterranean, palm, eucalyptus, pine_west or poplar), the
  stock wooden bench, the stock lamp post, BeamNG.Earth's French iron railing panel, and the paving in
  `italy_sidewalk_tiles` (plazas), `bne_eu_walk_slabs` (pedestrian streets) and `bne_eu_walk_gravel` (park paths).
  Not drawn: fountains, statues, monuments (no stock shape). The lamp lenses keep upstream's brighter light.
  Unchanged from lab-simple: buildings, façades, landmarks, signs, river, bridges, Metro, lawn and paver paint (upstream's own
  terrain layers). No texture export: every material is already in the install.
- complex and simple (the shippable tiers). `BNE_URBIQ_OPEN=on` adds, over that base:
  the open zones (`zones_open.json` cells and the hand-drawn `neighbourhoods.yaml`) apply everywhere, the corridor
  included (its own old zones give way); a neighbourhood's `era`, `materials` and `floors` steer its archetypes
  (`urbiq/neighbourhood.py`); a footprint without
  OSM / Overture floors or height takes the Open Buildings band (`open_heights.json`) before the zone's rule. Needs
  `open_heights.json` and `heritage_osm.json` in the install (both committed). `BNE_URBIQ_TIER=simple` hides every
  landmark not listed in `packs/scl/tiers.yaml` and the Metro. To ship a landmark in simple, add its key (the file
  name in `packs/scl/landmarks/` without `.yaml`) under `simple: landmarks:` in that file. With the open and tier
  switches unset the other setups are byte-identical (tile and public-space digests at Centro and Providencia).
- Where to stand: `docs/ab/sites.md` (six sites, headings, how many buildings change).

To put back the BeamNG.Earth mod copy the game had before: `.venv\Scripts\python.exe tools/play.py --restore`.
The stock launcher also reinstalls its own copy when you start it.

## Where to look
| Place | Paste this | What should be there |
|---|---|---|
| La Moneda | -33.4437, -70.6537 | The palace (landmark), neoclassical and modernist blocks around it |
| Calle Nueva York / Club de la Unión | -33.4420, -70.6510 | Dense neoclassical and 1930-60 blocks, Club de la Unión, Universidad de Chile |
| Iglesia San Francisco | -33.4437, -70.6480 | Red church with its clock tower, Biblioteca Nacional one block east |
| San Borja / GAM | -33.4395, -70.6400 | Concrete towers, the GAM, Universidad Católica |
| Plaza Baquedano | -33.4372, -70.6345 | Torre Telefónica |
| Barrio Meiggs / Estación Central | -33.4515, -70.6790 | The station shed, street commerce, row houses |
| Las Rejas | -33.4575, -70.7060 | Low houses, workshops, new apartment towers |
| Providencia (Los Leones) | -33.4215, -70.6080 | Apartment blocks with balconies, shops on the avenue |
| Costanera Center | -33.4180, -70.6065 | Gran Torre Costanera and the mall, Titanium to the north-east |
| El Golf | -33.4165, -70.5980 | Glass office towers, houses behind |
| Escuela Militar | -33.4135, -70.5830 | The academy building, apartment blocks |
| Los Dominicos | -33.4083, -70.5445 | Houses with tiled roofs, the church with two towers |

| Torre Entel | -33.4452, -70.6561 | The concrete telecom tower with its antenna platforms (its outline is ours, not the map's) |
| Plaza de Armas | -33.4381, -70.6510 | The Catedral and the buildings round the square |
| Cerro San Cristóbal | -33.4262, -70.6335 | The Virgin on her pedestal and the summit masts; also look for them from Baquedano |

The module draws in 15 comunas (`packs/scl/area.yaml`; map in `docs/progress/25-coverage/`, which still shows the first 14; Pudahuel, the airport's comuna, is in `docs/progress/33-pudahuel/`). Beyond them you will
see BeamNG.Earth's stock buildings; that edge is expected. The places above are the first pilot's, on the old
corridor; `docs/ab/camera.md` has seven poses across the area.

## What to check (only visible in the game)
This list dates from the second version (2026-11-27); what is still unverified in game now is in `docs/STATUS.md`.
Second version (2026-11-27), new things to look at first:
- Variety: do neighbouring buildings and successive floors differ? Do districts read differently (west: strong
  colours and zinc roofs; Las Condes: whites and clay tile; Barrio Cívico stone blocks round La Moneda)?
- Landmarks have their own textures now. Estación Central: is the shed open, with the lattice gable and clock?
  La Moneda: north and south fronts. The San Francisco convent beside the church, the tower behind the GAM.
- From far away (1 km and more): do the Costanera, Titanium, Telefónica and Entel keep their shape, or turn into
  plain boxes? Is the Virgin visible on the hill from Plaza Baquedano?
- Texture memory and frame rate: there are 58 texture sheets now, up from 13.

- Do the Santiago buildings appear at all, with textures (not grey, orange "no material", or black)?
- Colours and brightness by day: washed out, too dark, too saturated?
- Windows and doors: right size next to the car? Any stretched, mirrored or cut at corners?
- Ground floors on slopes and at kerbs: gaps under walls, buried doors?
- Collisions: can you drive through any building, or hit invisible walls?
- Stock door models, porches or signs stuck on top of our façades.
- Landmarks: right place, right way round, right height? Especially Los Dominicos, Torre Telefónica,
  Escuela Militar and Titanium, which were placed by judgement.
- Far view: do buildings change shape or colour as you approach (near/far detail swap)?
- Frame rate in the Centro compared with the Santiago buildings switched off.
- Night: windows light at dusk and thin out after 23:15 and 3:00 (added 2026-11-28).

A screenshot plus the coordinates (shown in the BeamNG.Earth status bar) is the most useful report.
