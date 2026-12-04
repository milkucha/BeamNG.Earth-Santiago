# Urbiquitous playbook (draft, in progress)

How to make a city pack for the Urbiquitous engine with AI agents. Santiago (`packs/scl/`) is the worked example.
Status: drafted from the real code on 3 Dec 2026; parts are still wired to Santiago (each skill's `## Status`, and the
engine to-do list in `playbook/skills/pack-format/references/second-city.md`). Review state per skill: `REVIEW.md`.

## The three parts
| Part | Path | Changed by |
|---|---|---|
| Engine | `urbiq/`, `native/`, `adapter/`, `pipeline/`, `tools/` | engine development only, never by pack work |
| Pack | `packs/<id>/` | the playbook's output: data plus the pack's own `code/` |
| Playbook | `playbook/` | skills (knowledge and procedure), agent roles (who uses which skills) |

A pack change touches nothing outside `packs/<id>/` (plus `playbook/` and `docs/`): `tools/validate_pack.py --since`
checks it (the engine-guard).

## Flow
| # | Step | Skill | Role |
|---|---|---|---|
| 1 | Research the city: open data, licences, references, what upstream does (scaffolds `packs/<id>/`) | `city-research` | researcher |
| 2 | Propose tiers; the user chooses; write the plan | `tier-plan` | orchestrator |
| 3 | Fetch the open data into `data/` and the pack's run-time files | `data-fetch` | data-engineer |
| 4 | District sheet, neighbourhoods, zone grid, rules, mix check | `zones-and-rules` | researcher, zones-and-rules |
| 5 | Archetypes and their façade bands | `archetypes`, `facade-textures` | texture-designer |
| 6 | The other layers, in parallel, each in its own files: landmarks, trees, public space, commerce, infrastructure | `landmarks`, `vegetation`, `public-space`, `commerce`, `infrastructure` | modeler, public-space-builder, texture-designer |
| 7 | Validate: validator, tests, stock digest | `pack-format` | qa-tester |
| 8 | Review renders | `render-review` | qa-tester |
| 9 | Install and play; then release | `install-and-release` | integrator |
| later | Add a district or a place outside the area | `add-place` | zones-and-rules |

Steps 4-6 loop: a zone survey can call for an archetype, a render review for a redraw. Every role follows
`agents/_agreements.md`.

## Layout and conventions
- `skills/<name>/SKILL.md`: one folder per skill, Agent Skills format. YAML front matter with `name` (kebab-case, equal
  to the folder name) and `description` (what it does and when to use it). Body, in this order: `# <name>`, a short
  purpose, `## Inputs`, `## Steps`, topic sections, `## Done when`, `## Must not`, `## Status` (standard now;
  Santiago-wired; a second city needs; open). Optional `references/` for longer notes. Under 300 lines.
- `agents/<role>.md`: thin roles. Front matter `name` (= file name), `description`, `skills` (folders of `skills/`),
  `writes` (the only paths the role may change, inside the pack layout of `pack-format`), then a short body.
  `agents/_agreements.md` holds the rules every role shares.
- Skills run commands (`tools/`, `pipeline/`, `python -m urbiq...`); they never edit the engine. An engine change a
  skill needs is reported as an engine request.
- Commands are written for Windows from the repo root. `python` means the main checkout's `.venv\Scripts\python.exe`
  (a worktree has no `.venv`, `data/`, `out/` or `upstream/`). Heavy jobs go through `tools/heavy.py -- <command>`.
- Model-agnostic: plain Markdown, no harness-only features. Entry for any harness: `AGENTS.md` at the repo root. Claude
  Code finds the skills through thin stubs in `.claude/skills/` written by `tools/sync_skills.py`.
- Open data only: OSM, Overture (ODbL), Open Buildings (CC BY 4.0); Wikipedia, Commons and Mapillary as look-only
  references (no pixel or text ships). No restricted sources (cadastres, registers, risk models) anywhere
  (`docs/decisions/028-no-restricted-sources.md`).
- Every rule or data key a skill adds must change the output (a test or `tests/test_dead_config.py`).
- `tests/test_playbook.py` checks the front matter, the roles, and that every repo path cited in backticks exists.

## Skills
`city-research`, `tier-plan`, `pack-format`, `data-fetch`, `zones-and-rules`, `archetypes`, `facade-textures`,
`landmarks`, `add-place`, `vegetation`, `public-space`, `commerce`, `infrastructure`, `render-review`,
`install-and-release`.
