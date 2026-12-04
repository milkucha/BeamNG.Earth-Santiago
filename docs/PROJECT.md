# Santiago for BeamNG.Earth

As of 1 December 2026. Facts that changed since were corrected on 3 December (licences, tiers, the engine, what I've
seen in game); numbers and the day-by-day list are still as of 1 December.

## Summary

I made Santiago de Chile in the driving game BeamNG.drive look like the real city instead of a generic one. It runs as a regional module on top of BeamNG.Earth, an open-source mod (MIT, by TecnaGamer) that streams real roads, terrain and stock buildings into the game. My module replaces the stock buildings across 14 comunas (about 481 km²) with Santiago's own types: its façades, 127 landmark files, malls, shop signs, trees, street furniture and the Metro viaducts. Everything is drawn by script and generated from map data, with no photo pixels.

I directed the work and made the decisions. Claude acted as orchestrator and dispatched about 50 specialised subagents (Opus, Sonnet, Haiku) for the data pipelines, textures, landmark modelling, public space and checks. The whole project so far took about four days (27 to 30 November 2026), 190 commits and about 1.4 billion tokens. It is not released yet, and I haven't seen the latest rounds in the game. The status below says which parts are verified and which are not.

## The problem and why it is interesting

BeamNG.Earth gives you the real street layout of any place, but its buildings are an American or European guess from footprint size. In Santiago that reads wrong straight away: the plaster rows of the old centre, the 1960s slab blocks, the brick social housing, the glass towers of Providencia and Las Condes, the iron gates in front of the houses all look different from what the stock generator makes.

What makes it a good problem is the set of limits around it:

- The game has a budget. A 256 m tile has to build in about 0.5 s and 5 to 13 thousand triangles, so detail has to come from textures, not geometry.
- The output has to be deterministic, so a building looks the same from any tile or session.
- Outside my area the stock output must stay byte-identical, because it is someone else's mod.
- The data is open (OSM, Overture, Open Buildings) plus photo references I can only look at, never copy.

## What was built

Numbers are from the repo's docs and tests.

- **Area:** 14 comunas of Santiago (about 481 of the Región Metropolitana's 15,454 km²). The first pilot was a 600 m corridor along Alameda, Providencia and Apoquindo, from Pajaritos to Los Dominicos, with 26,423 footprints.
- **Buildings:** 21 archetypes (colonial row, 1900 rowhouse, neoclassic, modern continuous, mid-rise flats, brutalist slab, glass tower, social block, parish church, suburban and 1950s houses, condominium rows, self-built poblaciones, walk-up blocks, strip commerce, residential towers, sheds and others), each with sub-families by district and era, chosen by zone, year, use, material and name.
- **Landmarks:** 127 landmark definition files, each on its real map outline: La Moneda, the Catedral, Estación Central, Torre Entel, the Costanera Center towers, the Cementerio General, stadiums, churches, museums, bridges over the Mapocho and more. Far away they fall back to a light model.
- **Malls:** 13 big malls (17 landmark keys) on a shared kit, with their names drawn in a stroke font. Chains such as supermarkets get invented neutral names, never real logos.
- **Shop signs:** 30,936 signs on 20,502 buildings, from OSM and Overture names, in a script-drawn stroke font (a board plus one quad per letter).
- **Public space:** 44,921 mapped trees, 11,559 lawns and 5,227 park paths in the area, a tree mix per comuna, a street-furniture kit (benches, lamps, fountains, monuments), paving, front walls and see-through iron gates (rejas) in front of low houses.
- **Infrastructure:** Metro Lines 4 and 5 as elevated viaducts with 13 stations (stock leaves them out), brown river water, a Mapocho railing on the road bridges.
- **Night:** emission maps for every façade sheet so windows light up at dusk and thin out later.
- **Tests:** 2,007 collected tests in the project, plus the 235 building tests of upstream, run on a freshly patched clone.

## How it works

```
pipeline (offline)  ->  data and pack  ->  engine  ->  hook into BeamNG.Earth
```

- **Pipeline:** Python scripts fetch OSM and Overture data for the area, build zones from it, find landmarks, shop names and public space, and write the runtime files.
- **Classification:** a footprint plus its attributes becomes a `Design`. Rules in a YAML file pick the archetype by zone, year, floors, use, material and name. Where a floor count is missing, neighbours fill it. Every random choice is a hash of the building's seed.
- **Façades:** one quad per wall floor, textured from script-drawn "bands" (a repeating bay with windows, balconies, cables, weathering) on shared texture sheets. Archetypes and sheets are data files, not code.
- **Landmarks:** one file each, with its own pieces and bands, matched to the live map outline by a point inside it. A landmark can bring its own outline where the map has none, and bridge landmarks are laid onto upstream's road decks.
- **Public space:** ground paint, paving meshes, tree and kit placement, hooked into upstream's surface and vegetation code.
- **Adapter:** the only part that touches BeamNG.Earth. It applies a small patch to the pinned upstream tag, with hook sites only. The logic stays in my own code.
- **Checks:** unit tests, a stock-digest check (module off gives upstream's exact output), a tile lint over 314 sampled tiles for things like paving on carriageways, a triangle and time budget report, and Blender renders that I compare with street photos.

## How it was made

I decided what to build and in which order, approved looks, and set the rules. Claude ran the work as orchestrator: it wrote briefs, started subagents in separate git worktrees, merged their branches and ran the checks. The briefs became rules for the next agents, for example one worktree per agent, agents edit only the files their brief names, and every claim says what was verified offline and what only I can see in the game.

By day (from the git history):

- **27 Nov, 66 commits:** set-up, the corridor data, classifier, first script-drawn textures, 20 landmark models, photo-referenced texture families, house families by district.
- **28 Nov, 44 commits:** eight agents in parallel for the parish church, public space, street kit, trees, shop signs, night windows, front walls and paving, merged in one night. I installed it and drove it for the first time.
- **29 Nov, 58 commits:** the area grew from the corridor to 14 comunas, six new archetypes, three more landmark rounds, supermarkets, fixes from the first drive.
- **30 Nov, 20 commits:** malls, Metro viaducts, trees by comuna, bridges and the last landmark round.
- **1 Dec, 2 commits:** the comuna coverage map, and the archived agent briefs and token use for writing the playbook.

Token use (from the archived transcripts): about 1.41 billion tokens in total, 98 % of them cache reads, with 5.5 million output tokens. Opus took about 980 M, Sonnet about 303 M, Fable about 127 M and Haiku under 1 M. Cache reads cost about a tenth of fresh input, so the real cost is far lower than the headline.

## Decisions and trade-offs

- **A plug-in, not a fork.** The module hooks into BeamNG.Earth and the patch is kept small, so upstream can move on and the module only has to follow its hook sites. I think that is the only way this stays maintainable.
- **Texture detail instead of geometry.** The tile budget is tight, so a façade is one quad per floor and the character comes from the texture. It is also what keeps the build time close to stock.
- **Script-drawn textures.** No photo pixels and no downloaded imagery. I compared a script-only version with a version redrawn after looking at about 30 street photos per type, and kept the photo-informed one, still drawn by script.
- **Licences.** OSM and Overture are ODbL and Google Open Buildings is CC BY 4.0, so they are attributed. Mapillary photos (CC BY-SA) are references for looking only. Restricted sources (a property cadastre, an exposure model, a heritage register) were used locally early on and dropped on 3 Dec: the project runs on open data alone. Chains and big brands get invented names; small shops keep their real ones.
- **Determinism and stock safety.** Seeds are hashes, and an automated check proves upstream's output is unchanged with the module off or outside the area.
- **Two tiers for other cities.** Simple (open data: OSM, Overture and Open Buildings heights, zone rules from general knowledge, the first set of script-drawn façades, stock street furniture, a handful of landmarks; Santiago's has five) and complex (photo-referenced façades, full landmark sets, our own trees and street furniture, infrastructure like the Metro). A complex pack can keep being polished after release.

## What is next

Three products, in this order:

1. **The Santiago city pack,** shipped first as a showcase: an installer that patches BeamNG.Earth with pre-exported textures, a proposed regional-pack hook for upstream so packs install without patching, and publication on BeamNG's mod repository and GitHub.
2. **The engine, now called Urbiquitous:** the workbench that hooks a city pack into the game and that the agents build packs with. It adds nothing on its own and never ships without a pack. The split plan has twelve steps, from a pack loader to a player installer, and a second city is the real test.
3. **The playbook:** rules, skills and agent roles so anyone can tell their own AI agents "build a city pack for Buenos Aires".

Also open: a maintainer conversation about the upstream hook, more comunas, and the weak spots listed in the status file (some stadium and landmark details, sparse floor data in a few comunas).

## What is verified

Verified offline, by tests and Blender renders: the classification, the geometry, the textures, the landmarks on their outlines, the tile budget (at most 10,531 triangles and 0.37 s on 20 dense tiles of 10 comunas), and that the stock output is unchanged with the module off. The first rounds (the corridor, the street kit, signs, trees) were installed and driven once; I saw no fps drop.

On 2 December I shot stock, the simple tier and the complex tier side by side in the game at seven spots across the area.

Not verified up close in the game: the latest rounds (14 comunas, the new archetypes, the malls, the Metro, the bridges, the new trees and signs outside the corridor). Their look, scale and frame rate are still to be checked by me in the game, and a few heights and fronts are estimates.

## Skills demonstrated

- Directing and orchestrating AI agents: briefs, parallel worktrees, merging, review and cost tracking at the scale of tens of agents
- Geospatial data pipelines: OSM, Overture, Overpass, administrative boundaries, zoning and joining open and restricted datasets
- Procedural texture and 3D generation: script-drawn façade bands, night emission maps, stroke-font signs, landmark models, Blender renders
- Game modding for BeamNG.drive: mesh and material export, collision and LODs, Lua hooks, performance budgets per tile
- Python: typed code, deterministic design, data-driven rules in YAML
- Testing and verification: 2,007 tests, a stock-output digest check, tile lint, budget reports
- Licence and data-privacy handling: ODbL attribution, look-only references, private data kept local
- Working with an open-source project: a small patch, a proposed upstream hook and credit to the maintainer
- Product scoping: three products and two tiers, with the open points written down
