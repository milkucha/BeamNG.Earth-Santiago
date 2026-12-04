> Superseded by `playbook/README.md` (the flow, skills and agent roles). Kept as history.

# Playbook: building a new city

For an AI agent. Updated 2026-12-03 to the current decisions (two tiers, engine/pack split, naming, derive knowledge
not data). It assumes the engine (`urbiq/`) and the pack format exist. Today they do not: the split is decided but not
built (`docs/ARCHITECTURE.md` "Target"). Where a step needs code that is not there, it says "today:" and gives what
Santiago did, with today's names (`urbiq/`, `BNE_URBIQ_*`). Read `CLAUDE.md`, `docs/README.md` and `docs/AGENT_BRIEF.md`
first. The user decides the tier and the area; do not pick them.

## Evidence for the estimates
From git (2026-11-27 to 2026-12-02):
- Day 1: project set up, corridor data, classifier, first textures, 20 landmark models. A working corridor with
  generic-looking archetypes in about one working day, with the user present.
- Day 2: 8 agents in parallel (church, public space, street kit, trees, signs, night windows, front walls, paving),
  merged in one night.
- Days 3-4: 14 comunas, more landmark rounds, malls, Metro, bridges.
- Days 5-6: open-data zones, Open Buildings heights, the tiers.
- Machine time: cold pipeline "a few minutes" (mostly Overpass); full texture export about 9 min; one tile about 0.5 s.

Token cost per feature and tier, measured from the archived transcripts: `docs/agents/cost_by_feature.md` (Santiago,
done once; a second city should be cheaper in complex because the briefs exist). Log the real numbers on the first new
city.

## Rules, generalised from AGENT_BRIEF
1. One git worktree per agent. Gitignored things (`data/`, `out/`, `upstream/`, `.venv/`) live only in the main
   checkout. Write outputs to `out/<task>/`, references to `data/reference/<name>/`.
2. An agent edits only the files its brief names, plus new files. Shared engine code is changed by the integrator;
   other agents describe the change as an exact snippet.
3. Heavy work (full-size textures, Blender, area builds) goes through `tools/heavy.py`. The RAM reserve is soft when
   the user isn't working; with the game open, run only light steps.
4. Do not rely on memory for BeamNG or BeamNG.Earth formats: read `upstream/` and the game install.
5. Every random choice is a hash of the building's seed.
6. Nothing outside the area changes. Upstream output outside the area is byte-identical with the module off.
7. Stay in the tile budget: about 0.5 s and 5-13k triangles per 256 m tile. Detail comes from textures.
8. Textures are drawn by script. No photo pixels, no downloaded imagery, no fonts from the host.
9. Every rule or data key must change the output: a test or a documented `DOC_ONLY` entry. Score the output, not a
   document.
10. Look at your own output next to the references and say honestly what still looks wrong.
11. Small commits, imperative subject, no AI trailers. Commit, never push. Tests pass in the worktree before the report.
12. After each milestone say what was verified by tests or renders and what only the user can check in the game.
13. Copy renders worth showing to `docs/progress/NN-name/` and add a line to its README.
14. Ask the user which model before starting any subagent. Never stop the user's game or server.
15. Before building a feature, check whether BeamNG.Earth already does it or plans to (`docs/VISION.md`).

## Licence rules
- **Open data only** (`docs/decisions/028-no-restricted-sources.md`). Restricted data (a national cadastre, a paid
  dataset, anything with a login or no licence) is not used: not as input, not to calibrate or check rules, and nothing
  derived from it enters the repo. Knowledge of a city (its eras, incomes, typical stock) is written by hand from open
  sources.
- **Open data** (OSM, Overture: ODbL; Open Buildings: CC BY 4.0): fine to derive and ship, with attribution in the
  pack manifest and the mod text.
- **Photos** (Mapillary CC BY-SA, Commons per file): look only. Record id, creator, licence in an `index.json`. No
  pixel enters a texture or the repo. Draw a type from several references, never one façade pixel for pixel.
- **Tree or model generators**: read the licence file first (EZ-Tree: MIT).
- Real brand logos never appear. Chains and big brands get parody names and brand-adjacent colours (the real hue family, a different shade and layout: `021`, note 2026-12-03); small shops keep their real names.

## Common checks (run at the end of every step that changes code or assets)
| Check | Command (today) | Pass |
|---|---|---|
| Unit tests | `.venv\Scripts\python.exe -m pytest tests -q` | all pass |
| Dead config | `tests/test_dead_config.py` (today Santiago's files; per pack later) | every key consumed or documented |
| Pack load | pack validator (new) | area, zones, names, landmarks inside |
| Upstream tests and stock digests | `tools/check.py` | all pass; digest outside the area equals stock |
| Tile lint | `tools/lint_tiles.py` | no errors; warnings listed |
| Budget | `tools/build_corridor.py --budget`, `tools/budget_report.py` | tiles over 13k triangles listed and justified |
| Visual | `tools/build_tiles.py` + `tools/render/*`, street-level renders next to references | agent states what looks wrong |

Today the stock digests are hard-coded to La Moneda and Maipú in `tools/check.py`; the pack's test points replace them.

## Tier simple: per-city rules over open data
Adding a comuna or place to a city that already has a pack is a smaller job, with its own roles and commands: `docs/city_tool/ADD_PLACE.md` (used for Pudahuel, 3 Dec).

Goal: the city's look and mix from open data, zone rules and the first set of archetypes. No custom models, no photo
passes. The engine adds nothing on its own, so a simple pack still ships its own archetypes and façade bands.
Santiago's simple tier: open zones, hand-drawn neighbourhoods, Open Buildings floors, pre-photo façades, stock
public-space models, five landmarks, no Metro (`docs/decisions/017-simple-tier-content.md`).

1. **Decide with the user**: city, city code (IATA-like, used in `bne_urbiq_<code>_*`), area polygon (check it is not
   huge), local language for skip names. Output: the area file and the pack manifest. Check: area size, BeamNG.Earth
   covers it, pack validator passes.
2. **Pin and patch upstream**: `adapter/apply.py` for the tag in the manifest. Check: patch applies; with the module
   off the stock digest holds. Today: upstream is pinned for Santiago; a second city only changes the pack.
3. **Gather open data**: Overture buildings, OSM tags, land use, places, trees, parks; Open Buildings heights
   (`pipeline/open_buildings_*.py`; ask before downloads over 1 GB). Output: `data/` tables and a fill-rate report
   (counts of footprints with floors, height, an OSM tag). Check: fill rates for height, floors, year, use; licences recorded.
4. **Survey the city**: from the fill rates, general knowledge and 10-20 look-only photos, write the zone types and
   hand-drawn neighbourhoods with era, materials and floors. Write them blind first and keep that version as the
   record (`docs/zones/knowledge_predictions.md` is Santiago's). Check: each zone has a polygon inside the area; every
   field changes the output.
5. **Archetypes and bands**: the city's first archetypes and script-drawn bands (Santiago's `v1` set is the example).
   Check: renders at street scale; deterministic (twice the same hash).
6. **Write the rules**: skip lists in the local language, year bands from local history, floor tiers, one mix per zone.
   Check: `tools/classify_area_map.py` shows the archetype map; no archetype above 70 % in a zone unless intended.
7. **A few landmarks** the user picks (Santiago: five). See C1-C2 below for how.
8. **Public-space placement** in stock models and materials (Santiago: `BNE_URBIQ_KIT=generic`). Check: tree groups
   exist in upstream's catalogue; tile lint.
9. **Build a test tile and the whole area**: `tools/build_tiles.py`, then an area build. Check: tile lint, budget,
   stock digest outside the area.
10. **Install and hand over**: `adapter/apply.py`, `tools/check.py`, `tools/play.py --install` with the game closed,
    only when the user asks. Write the list of things only the user can check in the game. Stop.

## Tier complex: photo passes, own models, every landmark, infrastructure
Adds to simple. Time (estimate): several days with 3-8 agents in parallel; Santiago's per-feature costs are in
`docs/agents/cost_by_feature.md`.

- **C1 Landmark list**: the user approves it. Candidates from OSM names, heritage tags, Wikipedia-like lists. A landmark
  is one named building or structure modelled by hand; networks and classes of objects are infrastructure
  (`docs/decisions/018-landmark-vs-infrastructure.md`). Check: each has a live-map footprint match.
- **C2 Landmark model** (the procedure is `docs/city_tool/MODELER.md`): refs in `data/landmark_refs/<key>/` (look-only). Massing, proportions, colour first. YAML parts,
  pieces from the pack. A far (lite) model for distance. Check: render from two sides next to references; footprint,
  bearing, height; the user lists doubts for the game.
- **C3 Photo-referenced texture pass**: per building type, 6-10 look-only photos in `data/reference/<type>/` with
  `index.json`, an `observations.md`, then the bands redrawn (never copied). Families share bays and window positions
  and differ in incidental detail. Check: A/B render against the simple set.
- **C4 New archetypes** where the city has types the first set lacks. Check: street-view render; tests.
- **C5 Own street kit and trees**: DAE shapes with LOD and collision; trees from a generator (licence first). Check:
  render sheets; scale in game is a user check.
- **C6 Signs, supermarkets, front walls**: chains list with parody names; signs from OSM and Overture places; front
  walls per family. Check: sign tile lint; track how many sign records get a board.
- **C7 Infrastructure**: elevated rail, bridge railings, river look, from map data through engine features plus pack
  config. Check: tiles round a point (`tools/metro_tiles.py` style), budget.

Agent split that worked: one agent per family of textures, one for public space, one for signs, one for the
classifier, up to three for landmarks by part of the city; an integrator merges, runs all checks and installs.

## Ending a city
1. `tools/check.py` all passed. 2. Budget summary in `docs/progress/`. 3. Verified/unverified list. 4. Open
questions to the user. 5. No downloaded data in git: `git ls-files` shows no file from `data/`.
