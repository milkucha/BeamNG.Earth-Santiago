# Regional styles: the native way vs ours (3 Dec 2026)

Read-only survey, 3 Dec 2026. Sources: `gh` on TecnaGamer/BeamNG.Earth, a shallow clone of `dev` (bb9014a, 2026-12-02, in scratch), our docs. Not committed. Builds on `upstream_landscape_2026-12-03.md`. What I read and what I did not is marked "not read".

**Correction to the landscape doc.** Its section 2 quotes the closing reason "the add-on/effort system overlaps the add-on system dev has since gained" for #710. The maintainer wrote that on **#456** (Provence pack, same author, closed 12 Nov 21:49:55Z), not on #710. #710's own closing comment is quoted in section 1.

## 1. #710, the closed "regional addon pack" PR

- **Who:** Madderose (Jonas Hopp). [#710](https://github.com/TecnaGamer/BeamNG.Earth/pull/710), opened 2026-11-03, closed 2026-11-12, +5052/-192, 30 files. Titled "PR Package 2/4". [#456](https://github.com/TecnaGamer/BeamNG.Earth/pull/456) (Provence/France BD TOPO pack, 3/4, 50 files, 2026-10-29) is the same author's regional pack that used #710's system.
- **Architecture:** core stays region-agnostic; regional data sources are declarative packs `addons/<pack>/beamng_earth_addons/<id>/addon.json`.
  - **Layer A** (`addons.py`, `addons.lua`): which regional data sources and sub-features are on; also found inside the frozen `.exe` (`_MEIPASS`).
  - **Layer B** (`effort.py`): how much CPU/GPU/worker budget (Low, Balanced, High, Ultra, Auto-FPS), "without mutating ground-truth geometry".
  - Plus: a live "Refresh World" reload (invalidates revisit and vegetation caches), an in-game benchmark UI, and an issue-report poster.
- **Why closed** (maintainer, [comment 2026-11-12](https://github.com/TecnaGamer/BeamNG.Earth/pull/710#issuecomment-6836869980)): `tools/reports.py` defaulted to the author's fork; "hashing the addon / effort state into every revisit key makes every player's cache go cold while the effort profiles don't change any work yet"; Windows would start on DirectX 12 and `install.py` would reload a running game, "both decisions we made the other way"; the integrity gate "doesn't check a signature". Not a rejection of regional packs: the BD TOPO part was ported (6686be7d); small PRs for stream-waker cleanup and install.py changed-files-only "would still be welcome".
  - On #456 the same day: "the add-on/effort system overlaps the add-on system dev has since gained; the vineyard and lavender rows and the roof tinting are outside the building work; the roof and style changes affect buildings worldwide".
- **Similar to ours:** opt-in packs of data outside core; core must not change for everyone; a pack found at start, also in the frozen exe; a "refresh" idea.
- **Where we differ:**

| | #710 | ours |
|---|---|---|
| What a pack contains | data-source switches (national GIS feeds), no code hooks into building generation | archetypes, façade bands, landmarks, zones, kit, trees, signs, plus code hooks |
| Core change | new loader + Lua UI + effort governor, in every cache key | patch of hook sites only; our hash only in keys inside the area |
| Stock output | cache keys changed for everyone | byte-identical outside the area (digest test) |
| Budget | an "effort" dial | fixed budget (0.5 s, 5-13k tris per tile) |
| Scope creep | install, launch, reports, benchmark | none (we touch no install, launch or defaults) |

  Lesson: the system itself was not the main objection; global side effects were (keys, defaults, install). Ours must avoid exactly those.

## 2. How regions are done upstream today

Selection, location and mechanism per region. "dev" = `dev` at bb9014a unless noted.

| Region | Who / state | Selection | Where it lives | Archetypes, façades, textures | Test, cache |
|---|---|---|---|---|---|
| **Mediterranean** (1.10.0) | Maintainer, commits 2026-11-10 (2c281df0 façade colours, b975a618 church towers, 82e4ab4a trees); in 1.10.0 ([CHANGELOG](https://github.com/TecnaGamer/BeamNG.Earth/blob/dev/CHANGELOG.md), 2026-11-15) | **Lat/lon boxes**: `region_style(lat, lon)` in `server/buildings.py` returns a `Style` (`mediterranean`: 30-46 N, -10 to 40 E) | Python, `server/buildings.py` (`STYLES`, `FACADE_TINTS` per region, `STEEPLE_KIND`, `RUBBLE_STYLES`) | A `Style` is a few numbers: brick share, wall material mix (stucco/siding), roof kinds, pitch, tint indices, attached share. Tints from stock `bne_bld_fac_*` materials. Campanile is a procedural tower. No new art. | `test_buildings.py`; no new cache key |
| **Latin America** (already on dev) | Maintainer, same table | box lat -56..24, lon -120..-30 | same `STYLES["latin_america"]`: stucco 0.9, clay or metal roofs, 10 bright tints, campanile | same | same. **Santiago gets this look today without us** |
| **France** (#456, #505) | #505: exencendre, ported to dev (a30fd933, 88d632b6, 77836497; shipped v1.9.0-beta; GitHub shows "closed"). #456: Madderose; BD TOPO part ported 6686be7d with co-author, rest closed | **Polygons**: `countrybounds` + `native/earthfast/src/countrymap.rs` (band file `country_bands.bin` from Overture divisions, fetched from BeamNG.Earth-data); French house zones by département polygons (`server/house_regions.py`, band files, altitude for Alpine/Pyrenees) | Python (`francehouses.py`, `francehouse_mesh.py`, `house_regions.py`), Rust for lookup and BD TOPO join (`bdtopo.rs`); data in `server/data/` | `BNE_FR_HOUSES` (default **off**): footprint-fitted house models (real geometry, 12 `bne_fr_house_*` materials, shared native tile/LOD path), 11 regional presets (brittany, alsace...). BD TOPO gives measured heights, roofs, materials | `test_france_houses.py`, `test_regional_*`, `test_determinism.py`; digest of other countries pinned; cache keys carry `VERSION` strings (`fr-houses-v1`) |
| **Post-Soviet CIS** (#1404) | Robitnik, **open** since 2026-11-16, 15k lines. Maintainer review 2026-12-01 | **Country polygons** (15 countries) from the border bands, offline fallback "conservative boxes"; `cisbuildings.active(lat, lon)` gates everything | **Rust kernel** `native/earthfast/src/cisbld/` (classify, facade cutter, roof modules) plus thin Python `cisbuildings.py` | Log-odds classifier (storeys, width, series, mapped year/class) -> 5 kinds; **original procedural façade atlases** (5 atlases, 45 modules, `bne_cis_<kind>.cells.json`, a hash per cell for patchwork windows), art scripts in `tools/cis_assets`, sources in `mod/texture_sources`, DDS at install | `cargo test cisbld` (33), `test_cisbuildings` (21), hash-identical Warsaw/Lublin/Prague with it on/off/absent. Review: border data identity must be in cache keys, fallback builds not cached, DDS only (WebP/PNG cooked at runtime can deadlock the game) |
| **New Zealand** (#1574) | thrashcardiom, **open** since 2026-11-27, +20.8k | "only inside NZ" (maintainer: "the right shape"); detector not read | Python: `server/buildings.py` +357, `vegetation.py`, `surface.py`; Lua `groundcover.lua`, `trees.lua`; tests +~500 lines | Building style: single-storey shares, eaves, material and wall-colour shares (from 260 street photos, proportions only, photos deleted), roof colours from 5,359 aerial roofs; one new corrugated roof material on a stock texture | `test_buildings`, `test_vegetation`; review: palm filter degraded flag, optional Lua read must not delete grass, eave overlap on U shapes |
| **Australia** (#1177; #1140 was its 941-file first try, closed itself 2026-11-12) | XavierCraggs, **open**. #1226 (houses, Iliyarne) closed | `climate.in_australia` + `au_state`, "every rule gated"; Rust `regional_groups` already turns AU trees into eucalypts (box) | Python (+ Rust asked for), data npz (NVIS ~15 MB), 145 files | State house styles, signs, streetscape, markings. Maintainer round 1: gate everything to AU, textures as DDS, plug into `earthfast.regional_groups`, "moving the hot parts to earthfast later" | digest tests for other countries; review round 2: no remote native extension in a build script, verified downloads |
| **Regional trees** (#1545, #1608) | ambafatima #1545, **open**; Robitnik #1608 (57k lines, East-European prototypes), **open** | Köppen, ecoregion, land cover, ForestPaths; maintainer asks for `ecoregion.ids(names)` instead of boxes | #1545: 1,400 lines Python species rules; maintainer 2026-12-01: "we want new server logic in Rust with no Python twin" (port to `regional_groups`) | Stock game shapes only, recoloured at runtime; 26 -> 62 groups | EU-Forest validation; data digest of rasters in every cell-cache key, sha256 recipes in `SOURCES.md`, `np.mean` -> fixed-order sums |
| **Regional furniture** | exencendre, via #505 | `countrybounds` at each object | `regionalmarkers.py`, `regionalstops.py`, `regionaltraffic.py` | country-specific poles, delineators, STOP lettering | `test_regional_*` |

**The native pattern, in one paragraph.** A region is a **gated branch of core code**: a country (polygon band file, `countrybounds`) or climate box selects it; the style is a Python `Style`/rules table in `buildings.py` or a Rust kernel (`earthfast`), with art as procedural atlases or recoloured stock shapes, textures shipped as DDS; every change must prove other countries' output is hash-identical (digest tests), the cache key must include the data identity (`VERSION`, data hash, border-file availability), fallbacks must not be cached, downloaded data needs `SOURCES.md` recipes and sha256, and since 2026-12-01 new logic should be Rust with no Python twin. Contributors write it; the maintainer reviews with numbered findings and often ports parts into `dev`. **There is no data-only region format: every region is code in core.**

## 3. Add-ons and the Modding API on dev

[docs/ADDONS.md](https://github.com/TecnaGamer/BeamNG.Earth/blob/dev/docs/ADDONS.md) (643 lines), API `beamngEarth_api` v1.13 on dev.

- **Add-ons** = curated registry (`addons.json` in BeamNG.Earth-data) of game-mod zips or companion programs, installed through the game's mod manager, SHA-256 checked, installable only from the registry. They are gameplay, UI, companions. None changes the world's look.
- **API** (GE Lua only), read side: pose, place, teleport, GPS, weather, speed limit, `places`/`buildings`/`towns` queries, `loadedBuildings`, `collisionReady`, `groundHeight`, coordinate transforms, events. Write side: notify, teleport, GPS, options.
- **[#1232](https://github.com/TecnaGamer/BeamNG.Earth/pull/1232)** (Iliyarne, open draft, 2026-11-13; maintainer review 2026-12-01 "design reads well", asks rebase, version renumber, `.dae/.cdae` path checks): `trees.register(owner, groups)` for tree, hedge and furniture shapes, draw distance and collision. Latest wins, survives codeswap. Not merged.
- **Can an add-on do what our hooks do?**

| Our hook need | Add-on / API today |
|---|---|
| Building classification (our H1, H4) | No. Server logic is Python/Rust in core; nothing is exposed |
| Façade or archetype choice, drawing (H5), materials (H6) | No. Could ship materials as a mod zip, but nothing generates buildings with them |
| Landmark on a real footprint (H3, H7 far model) | No. API only reads `loadedBuildings`; landmarks are `server/landmarks.py` in core (#593, 5 hand models) |
| Extra footprints (H2), ground (H10), DEM (H11), roads/rails/bridges (H14-H16) | No |
| Trees and street-furniture shapes (H12, H13, H19) | Partly, when #1232 merges: shapes yes; which species where (`regional_groups`, Rust) no |
| Signs (H17, our shop signs) | No (#1512 is core code) |
| Night windows, water look (H19, H18) | No |

## 4. Ours vs native

| Aspect | Native (core, per country) | Ours (engine + pack + hooks) |
|---|---|---|
| Region selection | Country polygons (`countrybounds`, Rust band file) or boxes / climate / ecoregion; gate in code | Area file of 14 comuna polygons in the pack; `claim()` per footprint; Santiago coordinates in a few engine values |
| Classification and archetypes | `Style` numbers (Mediterranean, Latin America), France presets; CIS Rust log-odds classifier (open); NZ shares | 21 archetypes picked by zone, year, use, material from rules + zones + Open Buildings floors; hash of seed |
| Façades and textures | Stock `bne_bld_fac_*` tints; CIS procedural atlases + per-cell hash; DDS only | Scripted bands, one quad per wall floor, 70 band modules, `bne_scl_*` sheets, night windows |
| Landmarks | 5 hand models (#593), 3dmr.eu; asked for in #1553, #1070 | 127 generated YAML landmarks on real outlines, far models |
| Public space and trees | Rust `regional_groups` species by climate; #1545/#1608 open; #1232 shapes open | Own kit and tree shapes, paving, plazas, ground layers, entry signs, rivers |
| Signs | #1512 storefront packs (open), townentry, regional poles | ~31k shop signs, storefront fronts, stroke font |
| Data pipeline | Fetched at run time (Overture, OSM, IGN), prebuilt rasters/npz in repo or BeamNG.Earth-data with `SOURCES.md` + sha256 | Offline `pipeline/` to `data/`, `pipeline.runtime`; restricted data never ships |
| Caching | `VERSION`, data digests, border identity in keys; no failed-build entries | `SCL_HASH` in the tile key |
| Testing | pytest digest tests, `cargo test`, golden bake formats | `tools/check.py` stock digest, tests for every key (`test_dead_config`) |
| Language | Rust for new logic, Python for existing | Pure Python with shapely (not in upstream's frozen app) |
| Packaging | Everything in the mod/server release; DDS textures; `BNE_*` switches | Patch + installer from our repo; separate pack zip planned |

## 5. What porting our playbook to the native shape would mean

**Built only because upstream lacked it, and what exists now:**

| Our part | Upstream today | Status |
|---|---|---|
| Region gate by polygon | `countrybounds` / `country_index` (Rust) | Exists for countries; no sub-country polygon for us beyond `house_regions`-style band files (this exists as a pattern) |
| Latin-American coarse look | `latin_america` Style + campanile | Exists, much cruder than our archetypes |
| Archetype classifier from zones + year + use | CIS Rust classifier (#1404, open); France presets | Pattern exists; not landed |
| Procedural façade bands + per-cell hash | CIS atlases + `cells.json` (#1404, open) | Same idea; not landed |
| Footprint-fitted models | `francehouse_mesh.py` (opt-in, FR) | Exists, off by default |
| Own tree shapes | #1232 (draft) + `regional_groups` | Not landed |
| Landmark layer, kit, signs, Metro, bridges, night windows, rivers | nothing native; #1512 signs open | Still ours |
| Hook system itself (H1-H19) | nothing | Ours; #710 was the one attempt |

**Port, by part (S small, M medium, L large; my judgment, not measured):**

| Part | Keep as data (pack) | Rewrite | Drop | Size |
|---|---|---|---|---|
| Area, zones, rules, year bands, floor tiers | yes: YAML/JSON | classifier rule evaluation in Rust (`earthfast`), per #1404 shape | zone calibration code stays offline | M |
| 21 archetypes | yes: YAML | mesh builder (`mesh/building.py`, shapely) to Rust with one-quad-per-floor output | shapely dependency | L |
| Façade bands and sheets | scripts stay offline, output DDS | none at run time | PNG/WebP at run time | S |
| Landmarks (127) | yes: YAML | piece framework to Rust (or ship baked meshes/DAE and place them) | Python pieces at run time | L (M if baked) |
| Trees, kit, paving | species tables, shapes | species rules into `regional_groups` Rust; shapes via #1232 | Python vegetation hooks | M |
| Signs | sign data | font/board geometry to Rust | our `signs` run-time path | M |
| Metro, bridges, rivers | configs | rail/deck/water meshes (fast-moving upstream area) | defer | L, do last |
| Hook sites (53 edits, 46 still apply on dev) | | replaced by a native region entry | `adapter/apply.py` for native parts | M (and goes through review, e.g. 15k-line PRs still sit open weeks) |
| Cache/test discipline | | key = pack hash + border identity; digest tests | | S |

**What it means for "city packs by anyone".** The native pattern cannot host user-made packs: a region is code in core, merged by the maintainer, with nothing data-only and no add-on hook into generation. A user pack would still need a **small loader**: a Rust (per "no Python twin") region entry that reads a pack's area polygon, zone rules, archetype table and atlas list, and returns the same output as a native region. That is a different thing from #710 (no effort system, no UI, no key change outside the area), and it matches the request in #1553 for "reusable procedural archetypes rather than hardcoded per-city overrides" (quoted in the landscape doc, not re-read). Realistic path: first offer Santiago as one native-style region (data table + Rust classifier in the #1404 shape), then propose the loader once two regions share one table schema. Risk: the maintainer may prefer each city as reviewed code; then "anyone" means a fork or separate port, as the wyo-backroads side repos already do.

**Not checked:** NZ's region detector; Discord; whether #1404's kernel can read a table from outside the repo; effort figures are estimates.
