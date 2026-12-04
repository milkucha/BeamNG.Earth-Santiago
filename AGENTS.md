# AGENTS.md

Instructions for any AI agent or harness working in this repo. Claude Code also reads `CLAUDE.md` (project rules and
commands); where they overlap they agree.

## What this is
Urbiquitous puts a city into BeamNG.drive on top of BeamNG.Earth (pinned in `upstream/`, MIT). Three parts:
- **Engine**: `urbiq/` (run time), `adapter/` (the only code that touches BeamNG.Earth), `native/` (Rust port),
  `pipeline/` (offline data scripts), `tools/` (checks, builds, installs).
- **Pack**: `packs/<id>/`, one city as data plus its own `code/`. Santiago, `packs/scl/`, is the worked example.
- **Playbook**: `playbook/`, the skills and agent roles that build a pack. Start at `playbook/README.md`.

## How to work
- Pack work goes through `playbook/`: pick the skill for the step (`playbook/skills/<name>/SKILL.md`) and the role
  that owns the files (`playbook/agents/<role>.md`, its `writes`; shared rules in `playbook/agents/_agreements.md`).
- Engine-guard: a pack change touches nothing outside `packs/<id>/`, `playbook/` and `docs/`. An engine change a pack
  needs is a separate engine task: describe it, do not make it inside pack work.
- Open data only (OSM, Overture, Open Buildings); photos and Wikipedia are look-only. Nothing restricted, ever
  (`docs/decisions/028-no-restricted-sources.md`).
- Every random choice is a hash of the building's seed; every rule or data key must change the output (a test).
- Outside the pack's area, or with the module off, upstream's output stays byte-identical (`tools/check.py`).
- Commit in your branch; never push. Ask before downloads over 1 GB, timing runs, installs (game closed) and deleting
  worktrees. Heavy jobs go through `tools/heavy.py`.

## Checks
Python 3.12 in the main checkout's `.venv` (a worktree has none; `data/`, `out/`, `upstream/` exist only there too).
```
.venv\Scripts\python.exe tools/validate_pack.py packs/<id> --since <branch point>
.venv\Scripts\python.exe -m pytest -q tests/test_playbook.py tests/test_validate_pack.py
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe tools/check.py              (main checkout, after adapter/apply.py)
```
After editing a skill's front matter, run `python tools/sync_skills.py` (Claude Code's stubs in `.claude/skills/`).
