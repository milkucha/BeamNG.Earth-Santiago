# Santiago for BeamNG.Earth

Santiago de Chile in BeamNG.drive, as a city pack on top of the BeamNG.Earth mod
(https://github.com/TecnaGamer/BeamNG.Earth, MIT, pinned in `upstream/`). It draws Santiago's own archetypes, façades,
landmarks and public space on the real footprints of 15 comunas; outside them BeamNG.Earth is untouched. It is also
the showcase for a tool (the Urbiquitous engine plus a playbook) so others can build their own city. Personal project;
it will be shared. Nothing is sold.

**Read `docs/README.md`, then `docs/STATUS.md`.**

## Names
Engine "Urbiquitous" = `urbiq/`; Santiago = pack `packs/scl/`; materials `bne_urbiq_scl_*`; switches `BNE_URBIQ_*`
(`docs/decisions/023-naming.md`). What still has old names: `docs/ARCHITECTURE.md` "Target".

## Rules
- Complement, don't replace: don't redo what BeamNG.drive or BeamNG.Earth already does; check what upstream does or
  plans before building anything big (`docs/VISION.md`).
- Do not rely on memory for BeamNG or BeamNG.Earth formats: read `upstream/` and the game install.
- Every random choice is a hash of the building's seed.
- Nothing changes outside the area: with the module off, or outside the 15 comunas, upstream output is
  byte-identical (`tools/check.py`).
- Keep the patch to upstream small (hook sites only); logic lives in `adapter/` and `urbiq/`.
- Stay in upstream's budget: about 0.5 s and 5-13k triangles per 256 m tile. Detail comes from textures (one quad per
  wall floor), not geometry.
- Textures are drawn by script. Photos are references to look at, never pixels in a texture or the repo.
- Open data only (`docs/decisions/028-no-restricted-sources.md`): no cadastre, exposure model or heritage register;
  every source is open (OSM, Overture, Open Buildings) or written from general knowledge. Nothing restricted, or derived
  from a restricted source, may enter the tree.
- Every rule or data key must provably change the output (a test, `tests/test_dead_config.py`, or a `DOC_ONLY`
  entry). Evaluate the output, not intent documents.
- Release tiers are `simple` and `complex`; `lab-*` are old A/B setups
  (`docs/decisions/016-release-tiers.md`).
- Licences: OSM and Overture are ODbL, Open Buildings is CC BY 4.0: attribute them.
- After each milestone say what was verified by tests or renders and what only the user can verify in the game.
- Working agreements (`docs/decisions/024-working-agreements.md`): the main session orchestrates and dispatches
  agents in worktrees; heavy jobs through `tools/heavy.py` (the 8 GB RAM reserve is soft when the user isn't
  working); commit, never push; install only when the user asks, with the game closed; never stop the user's game or
  server; ask before timing or proof runs, downloads over 1 GB, and deleting worktrees.

## Commands
- Tests: `.venv\Scripts\python.exe -m pytest -q` (the engine's `tests/` and the pack's `packs/scl/tests/`)
- Upstream building tests (after patching): `cd upstream\server; ..\..\.venv\Scripts\python.exe -m pytest tests/test_buildings.py tests/test_france_houses.py tests/test_determinism.py -q`
- All pre-install checks: `.venv\Scripts\python.exe tools/check.py`
- Rebuild run-time assets from the pipeline's data: `.venv\Scripts\python.exe -m pipeline.runtime` (heavy)
- Regenerate textures: `.venv\Scripts\python.exe -m urbiq.textures --out out/textures` (iterate with `--only <material> --scale 0.25`)
- Patch upstream: `.venv\Scripts\python.exe adapter/apply.py` (`--no-textures` to skip the export). Rerun after any change to `urbiq/` or `packs/`.
- Install and play: `play.bat` or `tools/play.py` (`--install`, `--restore`, `--setup stock|simple|complex|lab-*`). Game closed during an install. Guide: `docs/TEST_DRIVE.md`
- Every other script: `docs/TOOLS.md`.
- Python 3.12 in `.venv` (made with `uv`). Blender 5.0 at `C:\Program Files\Blender Foundation\Blender 5.0`.

## Layout
`urbiq/` the engine (pure Python, typed, no imports from BeamNG.Earth; adds nothing without a pack); `packs/scl/`
the Santiago pack: data (archetypes, rules, zones, landmarks, sheets, public space), `code/` (landmark pieces, façade
bands, kit pieces) and `tests/`; `adapter/` the only code that touches BeamNG.Earth; `pipeline/` offline data scripts
(outputs in `data/`); `tools/` checks, builds, installs; `tests/` the engine's pytest. `data/`, `out/`, `upstream/`, `.venv/` are not in git and exist only in the main checkout.
Details: `docs/ARCHITECTURE.md`.

## Upstream
Installed from a pinned tag (`config.yaml`), but upstream's real work happens on `dev`: check proposals and the
hook patch against `dev`. If the patch stops applying, fix the hook sites only.

## Progress visuals
Copy renders, sheets and maps worth showing to `docs/progress/NN-name/` with a line in its README, and commit them.
