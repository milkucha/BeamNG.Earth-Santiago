# Cost by feature and proposed tiers (internal, not for release)

> Note (2026-12-03): since this was written, Open Buildings heights (`open_heights.json`) are on main and used by the
> simple and complex setups; the simple tier has five landmarks, not three (`docs/decisions/019-simple-landmarks.md`);
> and archetypes and fallbacks are pack content, never engine (`022`). The token figures are unchanged. Tier
> decisions: `docs/decisions/016`-`018`.

Made 2026-12-02 with `tools/cost_by_feature.py` from the refreshed archive `data/sessions/claude_transcripts/` (67 distinct subagents, deduplicated by agent id and message id). Tokens = input + output + cache writes + cache reads; about 98 % are cache reads, billed at roughly a tenth of fresh input, so compare rows with each other, not with a price. Each subagent was assigned to one feature by hand from its brief's task line. Re-run the script to refresh; add new agents to `AGENTS` in it.

## Summary

| | Subagent tokens | Output tokens | Notes |
|---|---|---|---|
| **Simple pack** (data + rules over OSM/Overture, plus 3 landmarks) | about 131 M | about 0.7 M | 116 M for the simple rows below, plus 3 landmarks at about 5 M each |
| **Complex pack** (everything per-city) | about 944 M | about 4.1 M | simple rows 116 M plus complex rows 828 M |
| Engine (one-time, not per city) | 221 M | 0.9 M | paid once |
| Dropped experiments (excluded above) | 162 M | 0.6 M | A/B 108 M, restricted sources 29 M, v1-vs-photo 25 M |
| Dev tooling and this task | 8 M | 0.1 M | audit page, diagrams |
| Main thread, unassigned | 323 M | - | cannot be split by feature. If spread in proportion to the subagent work, multiply the per-city figures by about 1.24 (simple about 160 M, complex about 1.17 B) |

Caveats: the numbers are Santiago's, done once with Opus, Sonnet and Fable mixed; a second city should be cheaper in the complex tier, because the landmark and archetype briefs now exist. The photo-referenced landmark rebuild (216 M) redid about 28 landmarks that the first set (27 M) had already drawn, so a clean run costs less than Santiago did. The archive stops at 2026-12-02 (it was refreshed from the live transcripts today); work after that is not counted.

## Table

Share = of the 1,335 M subagent tokens. "Commits" are the commits touching the feature's paths (`git log -- <paths>`; paths overlap, so they do not add up; feature code and its data are counted together).

| Feature | Pack or engine | Agent tokens (share) | Commits | Proposed tier | Why |
|---|---|---|---|---|---|
| Landmarks: next sets (about 60: churches, palaces, museums, stadiums, parks; includes 2/3 of the last round) | pack (framework is engine) | 234 M (17.5 %) | 27 on `scl/assets/landmarks` (127 files) + 17 on `scl/landmarks` | complex | One hand-modelled named building each, with photo references |
| Landmarks: photo-referenced rebuild (east, mid, west) | pack | 217 M (16.2 %) | (same) | complex | Redrawn from street photos after the first drive |
| Archetypes: photo-referenced textures (12 types) | pack | 132 M (9.9 %) | 58 on `scl/textures` (about 21k lines), 10 on `archetypes` | complex | About 30 street photos per type, bands drawn by script |
| Public space: integration, scoping, fixes | engine | 123 M (9.2 %) | 14 on `adapter/space.py`, 37 on `adapter/` | engine (one-time) | Hook sites, tile machinery, placement. The tree, paving and kit content is in the rows below |
| Engine: mesh generator, refactor, 14-comuna area, budget | engine | 69 M (5.1 %) | 15 on `scl/mesh`, `classify`, `design`, `atlas` | engine (one-time) | City-neutral code |
| Zones, area data and pipeline (corridor, 14 comunas) | pack | 61 M (4.6 %) | 22 on `pipeline/` | simple | OSM/Overture data and zone rules in YAML. The pipeline scripts themselves are engine work reused per city |
| Landmarks: web reference research | pack | 48 M (3.6 %) | - | complex | Finding references for the landmark lists. Half of it was the first Wikipedia and Commons sweep |
| Landmarks: first set (corridor, quick models) | pack | 27 M (2.0 %) | (in the 27 above) | complex | Same kind of work as the rebuild |
| Engine: texture generator (canvas, primitives, noise, sheets, export) | engine | 19 M (1.5 %) | 1 first commit (d901a25), then in `scl/textures` | engine (one-time) | 75 % of the first texture agent (a6c932) |
| Archetypes v1: definitions and script-drawn façade bands (12 types) | pack | 6.5 M (0.5 %) + main thread | 1 on `archetypes_v1`, first `bands.py` | simple | The first Santiago types (colonial, rowhouse, neoclassic, modern, midrise, brutalist, glass tower, social block, houses, commerce, shed) with script-drawn bands, before the photo passes. See the split note below |
| Open sources: Open Buildings heights, Wikidata, Wikipedia | pack data | 6.8 M (0.5 %) | 2 on the branch (e310e1e, 036458e), not on main | simple | Heights from Google Open Buildings 2.5D (CC BY 4.0) into `open_heights.json` via `pipeline/open_buildings_height.py`. See the note below |
| Front walls and rejas | engine + pack | 22 M (1.6 %) | 3 on `frontwall.py`, `frontwalls.yaml` | complex | Block-aware placement is engine. The reja and wall bands are per-city drawing |
| Trees: custom models | pack | 22 M (1.6 %) | 6 on space kit and trees | complex | Plane tree and jacaranda modelled |
| Shop signs (names from OSM and Overture) | pack (font is engine) | 22 M (1.6 %) | 2 on `scl/signs` | simple | Names come from open data. Stroke font and boards are engine and were paid here once |
| Archetypes: 6 new types for outer comunas | pack | 19 M (1.4 %) | (in the archetype 10) | complex | New band sheets, drawn |
| Malls (13 malls, 17 keys) | pack | 18 M (1.4 %) | 3 | complex | Hand-set landmarks on a shared kit, with names in stroke lettering |
| Parish church archetype | pack | 17 M (1.3 %) | 1 | complex | A custom building type |
| Supermarkets (two custom types) | pack | 17 M (1.3 %) | 2 on `supermarkets` | complex (borderline) | Cheap to run, but it needs custom building types and invented names. Chain-to-archetype logic is engine |
| Metro viaducts and stations | engine + pack data | 12 M (0.9 %) | 1 on `adapter/metro.py` (+ merges) | complex | Infrastructure: network from OSM, geometry code, stations drawn. Needs the engine's "elevated line" feature |
| Street-furniture kit | pack | 11 M (0.8 %) | 6 on `space_kit` | complex | Modelled benches, lamps, fountains, monuments |
| Engine split, city-tool docs, research, description | engine | 10 M (0.8 %) | docs | engine (one-time) | Planning |
| Bridge landmarks (Arzobispo, Pío Nono, Los Carros) | pack | about 10 M (0.7 %, estimated) | 2 | complex | Named structures modelled by hand. Shares an agent with Turri and Derecho; I set 1/3 by item count |
| Bridges: generic Mapocho railing | engine + pack config | 10 M (0.7 %) | 2 on `bridges.py`, `bridges.yaml` | complex | Infrastructure as a class: one rule over every road bridge in the area. Engine feature plus a small YAML |
| Trees: mix per comuna | pack | 10 M (0.7 %) | 2 | simple | Species mix by area from OSM and general knowledge |
| River water | engine + pack config | 8 M (0.6 %) | 1 | complex (small) | River works: colour and banks. Engine feature, a few lines of config per city |
| Public-space data (OSM trees, lawns, paths) | pack | 6.5 M (0.5 %) | 13 on `pipeline/space_*` and `scl/assets/space` | simple | Open data only |
| Paving textures | pack | 6.4 M (0.5 %) | in `scl/textures` | complex | Drawn per city |
| Night windows | engine (+ pack config) | 3.7 M (0.3 %) | 3 on `night.py` | simple | Emission maps follow the façade sheets. Santiago band names are hard-coded in the engine today (see the split proposal) |
| Dropped: A/B tests and screenshot tools | - | 108 M (8.1 %) | 2 on `tools/ab_*` | not shipped | Experiments |
| Dropped: restricted-source experiments | - | 29 M (2.2 %) | 6 on the restricted-source pipeline (removed) | not shipped | Restricted data, dropped on 3 Dec. Only the zone rules it calibrated remain |
| Dropped: v1 vs photo texture comparison | - | 25 M (1.9 %) | - | not shipped | Experiment |
| Dev tooling (audit page, diagrams), this task | - | 8 M (0.6 %) | - | not shipped | |
| **Subagents total** | | **1,335 M** (5.7 M output) | 196 commits in the repo | | |
| Main thread, unassigned | | 323 M | | | |

Rows not attributed with confidence: the last landmark round (a1bb09: Turri, Derecho, and the bridges, split by count), the public-space integrator (engine and pack content mixed), the signs agent (font is engine), and everything in the main thread. Landmarks cannot be split into buildings, monuments, stations or stadiums either: the batches mix them. Counting files in `scl/assets/landmarks`: 127 files, of which 4 bridges, about 19 malls and plazas, about 22 stadium and sports files (12 are Monumental pieces), about 22 towers and offices, about 17 churches; the rest museums, palaces, civic buildings.

## What the pack holds

| Part | Pack or engine |
|---|---|
| 21 archetypes (YAML); the 12-type v1 set is their first version | Pack data. Loader and schemas are engine. A pack needs its archetypes to show anything: the v1 set (simple) is what a simple pack ships, the photo-referenced versions are the complex upgrade. Note `archetypes_v1` and the `v1_*` sheets are kept only as a dev A/B variant in the repo |
| Façade texture bands (about 70 modules) and sheets | Pack, drawn per city. The canvas, primitives and noise are engine |
| `rules.yaml`, `zoning.yaml`, zones, area, axis | Pack (zone rules are data).  |
| Landmarks (127 files) | Pack. The framework (`scl/landmarks`, matching) is engine, the piece types `pieces_*.py` are Santiago's |
| `bridges.yaml` | The generic Mapocho railing config: which road bridges get a railing, and its size. The feature (`adapter/bridges.py`) is engine |
| Metro | `adapter/metro.py` is the generic "elevated line from data" feature, `metro.json` and `bne_scl_metro` are pack |
| River | Brown water in the patch (a Lua value, engine with a Santiago value) |
| Public space: trees, lawns, paths, paving, kit, rejas, entry signs | Placement and hooks are engine. Data, models and textures are pack |
| Shop signs, supermarkets | Font and boards engine. Names and chain types are pack |
| Night windows | Engine, with a few band-name regexes that belong in the pack |
| Open Buildings heights | Pack data (`scl/assets/open_heights.json`, made by `pipeline/open_buildings_height.py`; on an unmerged branch, not yet in main). Google Open Buildings 2.5D, CC BY 4.0, attributed. The script is engine, the file is per city |

## Answers

**Are bridges landmarks or infrastructure?** Both, and the split is clean. The three named structures (Arzobispo with two decks, Pío Nono, Los Carros) are landmarks: each is one named structure modelled by hand (4 `puente_*` files, about 10 M tokens). The railing on every other Mapocho road bridge is infrastructure: one rule over a class (`bridges.yaml`, about 10 M). Both are complex tier.

**Is the Metro viaduct a landmark?** No. It is a network (Lines 4 and 5, 13 stations) drawn from map data by one engine feature. It is infrastructure, complex tier, about 12 M tokens. A single named station modelled by hand would be a landmark.

**Rule for the playbook.** A landmark is a single named building or structure, modelled by hand on its own footprint (one file, one name). Infrastructure is a network or a class of objects handled by one rule or one feature (Metro, bridges as a class, river works, street furniture, trees, signs). Landmarks are billed per item; infrastructure is billed per system. In the pack, landmarks live in `landmarks/`, infrastructure is a feature switch plus config.

## Tier split in one line

- **Simple (116 M):** the first archetypes and their script-drawn façades (v1), zones and area data, zone rules, Open Buildings heights, shop signs, tree mix, OSM public-space data, night windows. Plus 1 to 3 landmarks (about 5 M each).
- **Complex adds (828 M):** photo-referenced archetypes and textures, all landmark sets, malls, bridges, Metro, river, custom trees, street kit, paving, front walls and rejas, supermarkets.
- **Engine, once (221 M):** mesh and texture generators, area and classifier, public-space hooks, planning.

Open question for the tiers: signs, supermarkets and front walls sit on the border. They are cheap, but each needs one custom drawn asset per city. I put signs in simple (open names, text only) and the other two in complex.

## Notes on the two corrections (2026-12-02)

**Archetypes in the simple tier.** The engine adds nothing by itself, so a simple pack must ship archetypes. The agent that wrote the first texture code (a6c932, 25.8 M) produced one commit of 2,964 lines: 754 are `bands.py`, the Santiago bands (colonial, neoclassic, midrise, social, houses, commerce, sheds), and 2,210 are generic machinery (canvas, 961 lines of drawing primitives, noise, sheets, tiles, export, tests, preview). I split its tokens 25 % to the v1 archetype row and 75 % to the engine generator, by lines. This is a rough proxy: the briefs do not allow a cleaner cut. The mesh generator agent (a94a02, 10 M) is pure engine and stays there. The v1 archetype YAML and `sheets.yaml` themselves were written in the main thread of the first session (5bef9496, 134 M main tokens), which cannot be split, so the v1 row is a **lower bound**; the true cost of a simple archetype set is higher by an unknown share of that main thread. The photo-referenced passes (`tex_apt`, `tex_old`, `tex_low`, 132 M) and the 6 new types stay complex. The v1-vs-photo comparison (25 M) stays a dropped experiment.

**Open Buildings.** The archive has one agent for it: ad3a18 (6.8 M, 2026-12-02), whose brief was Wikidata, Wikipedia and Open Buildings as open replacements for the cadastre. Its two commits (e310e1e probes, 036458e height sampling per footprint) are on branch `worktree-agent-ad3a18b263e0f7ab5`, not main. It was filed as "dropped cadastre work" in the first version of this table; it belongs here as pack data, simple tier. I found no archived agent that built the final `open_heights.json` beyond that branch. The agent that applied it (a31ddc, the "open" A/B setup, 49.6 M) stays in the dropped A/B row, because its job was the comparison setup. If a later agent produced the file and is not in the archive (the archive ends 2026-12-02 14:08), its cost is missing here.
