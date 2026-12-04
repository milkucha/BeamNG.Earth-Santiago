---
name: install-and-release
description: Run the pre-install checks, patch the upstream mod, install into the game in a chosen setup, restore the game's own copy, and build the release zip. Use when a pack is ready to try in the game or to ship.
---

# install-and-release

## Purpose
Take a validated pack from the worktree to a running game and to a release archive, without changing anything outside the
pack's area and without touching the user's running game.

## Inputs
- A pack that passed the validator and tests; the pinned upstream clone; textures drawn.
- The user's request to install (never automatic) and confirmation that the game is closed.

## Steps
1. Native build, only when the Rust path changed: `python tools/build_native.py` (under a minute). It copies the binary
   beside the patched server and must run before `apply.py`, which hashes it into the tile cache key. The Rust path is
   opt-in: `BNE_URBIQ_RUST=on`, default off.
2. Patch upstream: `python adapter/apply.py` (`--no-textures` skips the texture export). Rerun after any change to the
   engine or the pack. If the patch stops applying, fix the hook sites only; check against upstream's `dev` branch.
3. Run every pre-install check: `python tools/check.py`. It runs the engine and pack tests, upstream's building tests on
   the patched server, and the stock digests: with the module off, and outside the pack's area with it on, the tiles are
   byte-identical to stock. Any failure blocks the install. Never edit a digest to make it pass; only a changed upstream
   pin justifies new digests, recomputed from an unpatched clone and stated in the report.
4. Install, only when the user asks and the game is closed: `python tools/play.py --install`. The first install keeps a copy
   of the game's own mod in `data/backup/`. Never stop the user's game or server; ask them to close it.
5. Start a setup: `play.bat` or `python tools/play.py --setup <stock|simple|complex|...>`. `--setup` only sets the server's
   environment (`BNE_URBIQ_*` switches) and never installs. Each setup keeps its own tiles in the map cache, so switching
   needs no clearing. User guide: `docs/TEST_DRIVE.md` (places to look at, coordinates to paste into the map).
6. To undo: `python tools/play.py --restore` puts back the game's own mod copy.
7. Release: `python tools/release.py [--out <zip>]`. It packs only git-tracked files (nothing from `data/`, `out/`,
   `upstream/` can enter), fails on restricted file names, and includes `NOTICE.md`. Both shipping
   tiers are in one zip (the tier is a server switch). Textures are drawn by the player.
8. Licence notices: `NOTICE.md` must list every source used (OSM and Overture are ODbL, Open Buildings is CC BY 4.0, the
   upstream mod's licence) and ship in the zip. Add attribution for any new source before building.
9. Report what was verified and what was not (next section).

## Verified offline vs only a human in the game
- Offline: tests, stock digests, lint, budget, renders (`render-review`), the zip's file list.
- Only a human can verify: the level loads and the mod starts; frame rate and stutter while driving; how buildings,
  textures and landmarks look in the engine's lighting; collision and drivability; that the intended setup is active
  (compare against `stock`); first-visit tile build time. Hand the user this as a checklist with coordinates to teleport to.

## Done when
- `tools/check.py` exits 0 and its output is quoted; the report names the setup, the commit and what the user must check.
- For a release: the zip builds, its file list holds no data or private files, `NOTICE.md` is in it.

## Must not
- Install unasked or with the game open; stop the user's game or server; push; skip or weaken a check; ship
  restricted-source data, photos or untracked files; run heavy steps outside `tools/heavy.py`; add timing or proof runs
  nobody asked for.

## Status
- Standard now: the check, apply, play and release commands, the setup switches, the stock-digest rule.
- Santiago-wired: the digests (La Moneda and Maipu points), `SETUPS` and the Windows game paths in `tools/play.py`, the
  file lists in `tools/release.py`, the pinned upstream tag in `config.yaml`.
- A second city needs: digest points inside and outside its area, its own tier file, entries in the release lists, and a
  test-drive table of places.
