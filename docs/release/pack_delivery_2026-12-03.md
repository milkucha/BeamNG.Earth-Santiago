# How a city pack could reach upstream (3 Dec 2026)

Read-only survey (Opus agent), upstream `dev` at bb9014a plus PR heads #1404 and #1512. Builds on
`regions_native_vs_ours.md` and `upstream_landscape_2026-12-03.md`. Evidence vs judgment marked.

## 1. How pack data could reach the generator (evidence)
- Game settings `settings/beamngEarth.json` -> `server/experimental.py` (`read_settings`, `env_for`, `apply`) -> `BNE_*`
  env vars at server start (`launcher.start_server`, `start.py`). Every set `BNE_*` enters every cache key
  (`revisit.code_key`, `switches_key`). The server knows the user dir (`BNGE_USER_DIR` / `BNGEARTH_USER_DIR`) and game dir
  (`BNGEARTH_GAME_DIR`).
- Add-ons do not reach generation: `server/addons.py` only downloads/checks mod zips; add-on options reach companions as
  `BNE_*` and game mods via Lua `addonOptions`; the server never reads a mod zip's content for building. The frozen app
  bundles `server/data` read-only (`tools/build_app.py`).
- BeamMP: each player's own app builds the world, so a pack must be on every player's machine.
- Precedent: #1512 `server/storefrontpack.py` (open): data-only `pack.zip` at `<user>/settings/beamngEarth/storefront-pack/`,
  gated by `BNE_STOREFRONTS`, validated in a resource-limited subprocess, digest-pinned per tile, hot-reloaded.
- Verdict: "pack as add-on" is not reachable today; "pack files the server finds" is, in the #1512 shape. An add-on could at
  most drop the file there (judgment).

## 2. Can Rust read tables from outside the repo? (evidence)
Yes. earthfast barely embeds data.
- `countrymap.rs` `country_index(path, …)` opens any band file at run time; `countrybounds.py` gets `country_bands.bin`
  via `regionaldata.file` (sha256 manifest, `signature()` in keys); `house_regions.py` reuses it; `BNE_REGIONAL_DIR` swaps a
  local folder.
- `cisbld` (#1404): atlas/module tables are JSON read by Python from `server/data/`, passed to Rust, parsed with serde,
  cached by hash of the text. Classifier weights are Rust constants.
- `regional_groups`: rules are Rust `const`.
- `code_key` hashes only `.py` and the earthfast binaries, not data, so each data file needs its own key.

## 3. Maintainer, since 1 Dec (all 2026-12-01; nothing new on #621)
- #1404: pin border input, include its identity and availability; DDS only.
- #1512: parse only in the resource-limited validation subprocess; no objection to packs.
- #1232: "The design reads well: owner-keyed registrations, latest wins".
- #1574: "a regional style that only applies inside NZ is the right shape."
- #1545 / #1388: new server logic in Rust, no Python twin (`fast.require`).
- #1565 / #1570: contributor-built binaries never accepted.
- `.agents/skills/port-module`: implement in Rust, delete the replaced Python.
- CHANGELOG: add-ons get absorbed into core; nothing extends the server.

## Likely first PR (judgment)
One opt-in region, Santiago buildings inside its area, #1404/#1574 shape: Rust kernel in `native/earthfast/src/<region>/`
via `fast.require`, thin gate in `buildings.py`; tables in `server/data/` (area and zones as a band file, rules and
archetypes as JSON, atlases as DDS + `cells.json`); own data key per table; digest test elsewhere; no binaries.
The loader comes after a second city: `BNE_*` switch plus a folder under `settings/beamngEarth/`, #1512-style.

## What changes on our side (judgment)
- `urbiq/`: classifier and façade/mesh builder rewritten in Rust without shapely; no Python twin.
- `packs/scl/`: YAML -> JSON + band file; textures -> DDS. `packs/scl/code/` (Python bands, landmarks, space kit) cannot
  ride a data loader: table rows, baked meshes, or out of the first PR.
- `adapter/`: shrinks to the region gate and cache-key wiring; H8-H19 not in this PR.

Not checked: Discord, `dev` commits since 1 Dec, how BeamMP places client mod zips.
