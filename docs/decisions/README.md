# Decisions

One file per decision: context, decision, why, what it replaced, date. Before you change something one of these
covers, read it. If you think it is wrong, say so to the user with the reason; don't quietly work around it.

**Adding or changing one.** New decision: the next number, a short file, a row here. A decision that is reversed or
superseded keeps its file: set its status (`reversed` or `superseded by NNN`), say what replaced it and why, and
point the new file back at it. Nothing is deleted, so the reasoning stays traceable.

Dates are from git and the session records. Where the memory notes give a different day, git wins.

| Id | Date | Decision | Status |
|---|---|---|---|
| [001](001-regional-module.md) | 2026-11-27 | A regional module on BeamNG.Earth, not a fork; byte-identical outside | active |
| [002](002-tile-budget.md) | 2026-11-27 | Upstream's tile budget; detail from textures | active |
| [003](003-determinism.md) | 2026-11-27 | Every random choice is a hash of the building's seed | active |
| [004](004-script-textures.md) | 2026-11-27 | Textures drawn by script; photos are references only | active |
| [005](005-pilot-corridor.md) | 2026-11-27 | First pilot: the corridor ±600 m | superseded by 006 |
| [006](006-area-14-comunas.md) | 2026-11-29 | The area is 14 comunas (15 with Pudahuel, 027) | active |
| [007](007-sii-private.md) | 2026-11-27 | The SII cadastre stays private and local | superseded by 028 (SII dropped) |
| [008](008-derive-knowledge.md) | 2026-12-01 | Derive knowledge, not data; CMN not used | superseded by 028 |
| [009](009-open-zones.md) | 2026-12-01 | Open zones and hand-drawn neighbourhoods for anything shipped | active |
| [010](010-open-buildings-heights.md) | 2026-12-02 | Open Buildings heights; height precedence | active |
| [011](011-calibration-dropped.md) | 2026-12-02 | Calibrating zone rules against the cadastre | reversed (dropped); moot since 028 |
| [012](012-wikipedia-not-a-source.md) | 2026-12-02 | Wikipedia barrio articles are not a separate source | active |
| [013](013-census-planes-not-needed.md) | 2026-12-01 | INE census and planes reguladores not needed | active |
| [014](014-config-must-change-output.md) | 2026-12-02 | Every rule or data key must change the output | active |
| [015](015-no-cadastre-scores-in-git.md) | 2026-12-02 | No cadastre-derived scores in git or docs | superseded by 028 |
| [016](016-release-tiers.md) | 2026-12-02 | Release tiers simple and complex; setup names | active (supersedes the 3-tier ladder) |
| [017](017-simple-tier-content.md) | 2026-12-02 | What goes in the simple tier | active, one open question |
| [018](018-landmark-vs-infrastructure.md) | 2026-12-02 | Landmarks versus infrastructure | active |
| [019](019-simple-landmarks.md) | 2026-12-02 | The simple tier's five landmarks | active |
| [020](020-release-paths.md) | 2026-12-01 | Own repo first; hook issue to upstream when the pack is ready | active |
| [021](021-release-1-scope.md) | 2026-12-02 | Release 1: source install, Windows, parody brand names with brand-adjacent colours (note 12-03) | active |
| [022](022-engine-pack-split.md) | 2026-12-02 | The engine adds nothing on its own; no generic fallbacks | active, not implemented |
| [023](023-naming.md) | 2026-12-02 | Urbiquitous / `urbiq/` / `packs/scl/` / `bne_urbiq_scl_*` / `BNE_URBIQ_*` | active, not applied |
| [024](024-working-agreements.md) | 2026-11-28 to 12-02 | How agents work on this repo | active |
| [025](025-airport-landmark-area.md) | 2026-12-03 | The airport grounds join the area as a landmark-only patch | built; no longer listed since 027 (the airport is in Pudahuel) |
| [026](026-parks.md) | 2026-12-03 | Parks: no houses, dry parks painted GRASS, bare lawns planted | active, not seen in the game |
| [027](027-pudahuel.md) | 2026-12-03 | Pudahuel is the 15th comuna; the airport patch is no longer needed | active, not seen in the game |
| [028](028-no-restricted-sources.md) | 2026-12-03 | No restricted sources: SII, exposure model and CMN dropped; open data only | active |

Superseded proposals that never became a decision of their own are recorded inside the decision that replaced them:
the three-tier ladder (016), archetypes and fallbacks in the engine (022), `packs/santiago/` and keeping the `scl`
names (023), "ship this week" (020).
