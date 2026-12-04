---
name: tier-plan
description: Turn a city research report into tier proposals (simple, complex, or a custom set of modules and layers) with contents, data needs, rough effort and engine switches, then write the plan file the user approves and the orchestrator dispatches from.
---

# tier-plan

Step 2 of the flow (`playbook/README.md`). The user chooses; this skill proposes, prices and records the choice.

## Inputs
- `packs/<id>/research.md` and `research.json` (from `city-research`). If missing or stale, stop and run that skill.
- The user's budget in time and tokens, and which agents/models they allow (ask: `docs/decisions/024-working-agreements.md`).

## Output
`packs/<id>/plan.md` (human) and `packs/<id>/plan.json` (the orchestrator's input). Both are pack files, no data rows.

## Module catalogue
The layers of `docs/diagrams/v2/agents_layers.svg`, each with its skill, data need and effort. Effort is Santiago's
measured cost, not a promise (`docs/agents/cost_by_feature.md`; `docs/city_tool/PLAYBOOK.md` "Evidence").

| Module | Skill | Data needs | Effort (agent-days, Santiago) | Engine switch |
|---|---|---|---|---|
| Area and pack scaffold | `pack-format` | admin boundaries | 0.5 | always |
| Zones (open) and neighbourhoods | `zones-and-rules` | OSM land use, places, Wikipedia | 1 | `BNE_URBIQ_OPEN=on` |
| Floors per building | `data-fetch` | Open Buildings (or OSM/Overture heights) | 0.5 + download | in `BNE_URBIQ_OPEN` |
| Archetypes and bands, first set (pre-photo) | `archetypes` | knowledge, a few look-only refs | 1-2 | `BNE_URBIQ_TEX=v1` |
| Archetypes, photo-referenced pass | `facade-textures` | 6-10 look-only photos per type | 2-4, parallel by family | default (current) textures |
| Rules (skip lists, year bands, mixes) | `zones-and-rules` | research report | 1 | `BNE_URBIQ_OPEN` |
| Landmarks, a few (user picks) | `landmarks` | refs, OSM footprints | about 0.2 each | `BNE_URBIQ_TIER=simple` + `tiers.yaml` list |
| Landmarks, all | `landmarks` | same | 5-20 by list length | no tier filter |
| Public space, stock models | `public-space` | OSM trees, paths, benches, parks | 1 | `BNE_URBIQ_KIT=generic` |
| Public space, own kit and trees | `public-space`, `vegetation` | tree taxa, kit shapes (generator licence) | 2-3 | default (`santiago` kit) |
| Commerce (signs, supermarkets, front walls) | `commerce` | Overture places, chain list | 1-2 | default; none hides it in simple |
| Infrastructure (rail/metro, bridges, river) | `infrastructure` | OSM rail, bridges | 1-3 | not drawn in the simple tier |
| Add a place later | `add-place` | one more boundary | 0.2-0.5 | none |

Rust acceleration (`BNE_URBIQ_RUST=on`) is a build option, not a tier choice; it needs the native binary
(`tools/build_native.py`) and applies only to the open setup with current textures (`rust()` in `urbiq/switches.py`).

## Steps

### 1. Read the research and mark what the city has
For each module: is the data there (`research.json` fill rates, sources), does upstream already do it (`research.md`
section 5), is a look-only reference available. A module whose data is missing is marked "blocked: <why>" and priced
with the fallback (rules from knowledge only).

### 2. Propose tiers
Always offer these, adapted to the findings; say what each contains and omits in plain words.
- **simple** (`docs/decisions/016-release-tiers.md`, `017`): cheap per-city work over open data. Open zones,
  neighbourhoods, floors, first-set archetypes (pre-photo), stock public-space models, a few landmarks, and the
  infrastructure (rail/metro, bridges; the user's decision, 3 Dec). Cheap enough that someone makes it for their own
  city.
- **complex**: simple plus photo-referenced façades, own models (trees, street kit, supermarkets, front walls), every
  landmark.
- **custom**: the user ticks modules from the catalogue. The planner checks dependencies: landmarks need the area and
  footprints; the photo pass needs the first-set archetypes; commerce needs places; rules need zones. Simple and
  complex are fixed module sets; custom is any valid set. The engine must switch each module on or off by itself:
  per-module switches are on the engine to-do list (`skills/pack-format/references/second-city.md`).
- There is no `cadastre` tier in the playbook: no restricted data.

For each: modules, data to fetch (sizes; downloads needing OK), agents and parallel groups, rough effort in agent-days
and tokens (cost table times the city's counts, e.g. the landmark list length), what the user must check in game, and
risks from the research gaps.

### 3. Open questions to the user
Ask explicitly, never assume: area size, which tier, the landmark list (the user approves it; Santiago's simple tier
has 5), items whose tier is unsettled (Santiago's open question in `017`: river colour, bridge railing, entry signs,
public-space paint), which models and agents are allowed.

### 4. Write the plan
`plan.md`: the chosen tier and why, module table with status (todo/blocked/skip), order and parallel groups, the user's
decisions with date, checks per module. `plan.json`:
```json
{
  "id": "scl", "tier": "simple|complex|custom", "decided": "2026-12-03",
  "env": {"BNE_URBIQ_OPEN": "on", "BNE_URBIQ_TEX": "v1", "BNE_URBIQ_KIT": "generic", "BNE_URBIQ_TIER": "simple"},
  "modules": [{"name": "zones", "skill": "zones-and-rules", "status": "todo", "writes": ["packs/scl/zoning.yaml"],
               "needs": ["area"], "parallel_group": 1, "est_agent_days": 1, "checks": ["tests", "dead-config"]}],
  "landmarks": ["key", "..."],
  "downloads": [{"what": "Open Buildings tiles", "size_gb": 0.0, "approved": false}]
}
```
`env` is what `urbiq/switches.py` reads for that tier (the setups line in its module doc; `SETUPS` in `tools/play.py`).
The landmark list becomes `packs/<id>/tiers.yaml` (`urbiq/tiers.py`; validated by a test like
`packs/scl/tests/test_tiers.py`). `writes` are the pack paths one agent may change, so parallel agents never collide.

### 5. Hand over
The orchestrator reads `plan.json`, groups modules by `parallel_group`, dispatches one agent per module in its own
worktree (asking the user which model first) and tracks status in the plan. It updates a module's `status` in the
same commit that merges the module, so the plan never drifts from the pack; once every module is done the plan is the
pack's build record.

## Done when
- The plan names a tier the user chose in chat (date recorded); nothing was assumed.
- Every module in `plan.json` has a skill and `writes` paths inside `packs/<id>/`; no two parallel modules share a
  path; `needs` has no cycle; every blocked module says why.
- Every downloads entry over 1 GB has the user's yes or `approved: false`.
- Every `env` key is a real switch (grep `urbiq/switches.py`); each landmark key is a file under
  `packs/<id>/landmarks/` once those exist (or marked "to be made").
- Effort figures cite the cost table with the city's own counts; unknowns say so.
- No restricted source appears anywhere in the plan.

## Must not
Choose the tier or area for the user; start any build; change the engine or `urbiq/tiers.py`; promise effort as exact;
include a module whose data is missing without marking it blocked.

## Status
- Standard now: the two tiers and their switches (`urbiq/switches.py`, `urbiq/tiers.py`, `packs/scl/tiers.yaml`,
  `tools/play.py --setup`); effort evidence from `docs/city_tool/PLAYBOOK.md` and `docs/agents/cost_by_feature.md`.
- Santiago-wired: the simple tier is only "landmark filter + TEX v1 + KIT generic"; items `017` lists as open still draw in simple because
  no switch hides them, so a custom tier cannot yet drop them.
- Gap (engine to-do, must be built): the engine's switches are one fixed set, so a module without its own switch
  (infrastructure, commerce) is on or off only by whether its files are in the pack. Custom needs per-module switches
  read from the pack (`second-city.md`). Until then a custom pack is built with only the chosen modules' files.
- Decided (user, 3 Dec): the plan is a separate `plan.json` in the pack: `pack.yaml` is identity and attribution and
  ships; the plan is process. To keep it from going stale, the orchestrator updates statuses in the merge commits, and
  the validator should check that every module marked done has its `writes` paths (to build).
- A second city needs: its own `tiers.yaml`, its `plan.json`, and test points replacing La Moneda and Maipú in
  `tools/check.py`.
