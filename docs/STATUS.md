# Status (snapshot, 2026-12-03)

A snapshot, replaced when things change. The dated log up to 2 Dec is `docs/history/status_log.md`.

## What exists
In 15 comunas (`docs/decisions/006-area-14-comunas.md`; Pudahuel, the 15th, `027-pudahuel.md`: built and tested offline, not installed or seen in the game), installed in the game with every setup selectable by
`play.bat --setup <name>` (open data only since 3 Dec: `docs/decisions/028-no-restricted-sources.md`):

| | simple | complex |
|---|---|---|
| Zones | open zones + 40 neighbourhoods | same |
| Floors | OSM / Overture, then Open Buildings, then zone rule | same |
| Archetypes | 21, pre-photo façades (`v1`) where they exist | 21, photo-referenced façades |
| Landmarks | 5 (`packs/scl/tiers.yaml`) | all 127 files (incl. 13 malls, 3 bridges) |
| Public space | our placement, stock models and materials | Santiago trees, kit, paving |
| Metro | no | Lines 4 and 5 viaducts, 13 stations |
| Also drawn (no switch hides them yet) | river colour, bridge railing, entry signs, ground paint, shop signs, front walls | same |

Also in the repo: the engine/pack split proposal (`docs/release/split_proposal.md`, not implemented), the agent
records (`docs/agents/`), the progress renders (`docs/progress/`).

## Verified
- **Offline:** about 2,000 project tests and upstream's 235 building tests; stock digests (`tools/check.py`); with
  the open and tier switches unset the other setups give identical tile and public-space digests; tile budget on dense
  sample tiles within 13k triangles and 0.5 s; renders of every landmark round, the kit, trees, Metro, bridges.
- **In game (the user):** the first build was driven on 28 Nov. On 2 Dec the photoshoot shot stock, simple and
  complex at seven poses (`out/ab_tiers/index.html`, the `Santiago tiers` page). Two
  shots per comparison hit the 3-minute loading cap and may show unfinished trees.

## Not verified in game
Scale, look and frame rate of most rounds after 28 Nov up close: the outer-comuna archetypes, malls, Metro, bridges,
the new trees and signs outside the corridor, night windows, river colour. Heights and fronts of some landmarks are
estimates.

## Open
- **For the user:** whether river colour, the bridge railing, entry signs and public-space paint stay in simple
  (`017`).
- **Archetype gap:** the 1960-89 brick stock looks under-drawn in the open setups. Cause unknown: a missing archetype,
  a mislabelled one, or the `tools/design_bins.py` table.
- **Engine/pack split and rename:** applied 3 Dec (`urbiq/`, `packs/scl/`, `bne_urbiq_scl_*`, `BNE_URBIQ_*`); verified offline,
  not yet installed or played. Before the first apply: `tools/rename_textures.py` (`docs/HANDOVER.md`). Still to do: values out of code, manifest, neutral glue names
  (`docs/ARCHITECTURE.md` "Target").
- **Release work:** installer, parody names for chains, licence notices (ODbL for OSM and Overture, CC BY 4.0 for Open
  Buildings), the half-size texture test, the playbook, the maintainer issue.
- **Known weak spots:** see the end of `docs/history/status_log.md` ("Known weak spots", "Shipping" weak spots): the
  generic Colegio, stadium collisions, signs on about a fifth of sign records, lint leftovers, map cache size.
- **Not handled:** OSM vineyards in Peñalolén (neither upstream nor we draw vines).
