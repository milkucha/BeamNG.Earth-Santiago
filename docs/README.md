# Docs

Santiago de Chile for BeamNG.drive, as a city pack on top of BeamNG.Earth. It has two aims: a Santiago the user
enjoys driving, and a showcase for a tool (the Urbiquitous engine and a playbook) that lets anyone build their own
city the same way. It complements BeamNG.Earth rather than replacing it. Nothing is set in stone: decisions are
recorded with their reasons so they can be challenged and changed traceably. More: `VISION.md`.

## Start here
1. `../CLAUDE.md`: rules and commands.
2. `STATUS.md`: what exists and what is verified.
3. Then the docs for your kind of task, below.

## Map
| Doc | What it is |
|---|---|
| `VISION.md` | The spirit and the long-term goal |
| `STATUS.md` | Snapshot: what exists per tier, what is verified offline and in game, what is open |
| `ARCHITECTURE.md` | The layout (engine `urbiq/` + pack `packs/scl/`), what is still to do, data flow, hook sites, where to change what, gotchas |
| `TOOLS.md` | Every script: what, when, how heavy, where it writes |
| `AGENT_BRIEF.md` | Rules for subagents working in parallel worktrees |
| `TEST_DRIVE.md` | How to play and switch setups in the game, where to look |
| `PROJECT.md` | The user's portfolio write-up (first person, dated) |
| `decisions/` | One file per decision, with an index; reversed ones stay, marked |
| `history/` | `timeline.md` (the story), `lessons.md` (mistakes and what changed), the old status log, superseded city-tool docs |
| `ideas/` | Open ideas, not decided |
| `release/split_proposal.md` | The engine/pack split plan and the upstream hook design (with the user's decisions on top) |
| `city_tool/PLAYBOOK.md` | How an agent builds a new city pack (future; one of the three products) |
| `city_tool/ADD_PLACE.md` | How an agent adds a comuna or place to the area: roles, steps, commands, tests (used for Pudahuel, 3 Dec) |
| `city_tool/MODELER.md` | How an agent makes a model (a landmark, a landmark-only patch, a kit piece): the 9-step procedure, with tests and renders |
| `city_tool/PACK_FORMAT.md` | The pack folder and manifest (future) |
| `zones/knowledge_predictions.md` | The blind open-knowledge predictions of the building stock (2 Dec; Pudahuel 3 Dec) |
| `diagrams/` | Live Excalidraw diagrams: data sources x layers, agents x layers (made by `tools/diagram.py`; open in VS Code or excalidraw.com) |
| `zones/archetype_gap.md` | Why the 1960-89 brick stock looks under-drawn in the open setups, with fix options (3 Dec) |
| `ab/` | In-game A/B screenshots: camera poses, the photoshoot, sites |
| `scope/` | Dated working notes from the build (area interface, public space, night windows, landmark list). The code wins where they differ |
| `progress/` | Renders and maps per stage, with a README |
| `agents/` | Archived agent briefs, token use, cost per feature (internal, not for release) |
| `../packs/scl/*/README.md` | How to add an archetype, a sheet, a landmark; the public-space data |
| `../pipeline/README.md` | The data pipeline and its sources |

## Reading order by task
- **Any task:** STATUS, the decisions that touch it (`decisions/README.md`), `history/lessons.md`.
- **Change what the game draws:** `ARCHITECTURE.md` (where to change what, gotchas), `TOOLS.md`, the README in
  `packs/scl/<kind>/`.
- **Zones, data, heights:** decisions 006-015, `pipeline/README.md`, `zones/knowledge_predictions.md`.
- **Tiers and setups:** decisions 016-019, `TEST_DRIVE.md`, `agents/cost_by_feature.md`.
- **The split and release:** decisions 020-023, `release/split_proposal.md`, `ARCHITECTURE.md` "Target".
- **A new comuna in the area:** `city_tool/ADD_PLACE.md`, decisions 006, 009, 014, 015, 025, 027.
- **The playbook or a new city:** `VISION.md`, `../playbook/README.md` (draft), `ideas/`.
- **Screenshots in game:** `ab/camera.md`, `TEST_DRIVE.md`.
- **Writing for the public** (README, issue, post): the user's voice guide (path in the user's global instructions).

## Keeping this structure
- Update `STATUS.md` when what exists or what is verified changes.
- A new decision gets a file in `decisions/`; a changed one keeps its file and gets its status updated.
- A mistake worth remembering goes in `history/lessons.md`. A doc that stops being true is moved to `history/` (with
  `git mv`) or marked "Superseded on <date> by <doc>: <why>" at the top. Don't delete.
