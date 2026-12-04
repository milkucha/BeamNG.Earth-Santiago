# Timeline

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register) were dropped and their files, tools and figures removed (`docs/decisions/028-no-restricted-sources.md`). What mentions them is history.

A short story of the project, from git and the session records. Details per day: `status_log.md` (the old dated
status file) and `docs/progress/README.md` (renders per stage). Decisions: `docs/decisions/`.

**27 Nov. A corridor in a day.** The idea: Santiago's buildings as a regional module on BeamNG.Earth instead of a
standalone level (`001`). Pilot area: the Alameda / Providencia / Apoquindo corridor ±600 m (`005`). In one day, with
the user present: the data pipeline (Overture footprints, OSM tags), the classifier and archetypes, the mesher (one
quad per wall floor), the first script-drawn textures, 20 landmark models, and the adapter that patches upstream. The
After a first look the
user asked for a second pass: every archetype redrawn after looking at Mapillary street photos (`004`), landmarks
rebuilt from references. About 66 commits.

**28 Nov. Eight agents in parallel.** Parish churches, public space (lawns, paving, pedestrian streets, trees, street
kit), shop signs with real names, night windows, front walls and rejas, all merged in one night and installed. The
user drove it for the first time: the city was recognisable. Feedback: paths over streets, sloped plazas, lamps too
bright, front walls misplaced, buildings a bit flat. The first ideas for a "make your own city" tool were written down.

**29 Nov. From a corridor to 14 comunas.** The area grew to 14 comunas (`006`), with six new
archetypes for the outer comunas, three more landmark rounds, supermarkets as invented brands, a tile lint, and fixes
from the drive. The city-tool roadmap, inventory, pack format and playbook were drafted (three tiers then).

**30 Nov. Malls, Metro, bridges.** Thirteen malls, the Metro Line 4 and 5 viaducts, trees mixed by comuna, the
Mapocho railing and three bridge landmarks, brown rivers. Shipping was discussed: "this week", parody names for
brands.

**1 Dec. What can we actually ship?** A licence re-check showed the restricted sources could not ship. Decision: derive knowledge, not data (`008`; all three sources dropped on 3 Dec, `028`). The A/B setups (open data, pre-photo façades,
stock kit) let the user compare in game. Open-data zones were written. An expansion request was misread as "20 more
comunas" and rescoped back to 14. Release path: our own repo first, the hook issue to upstream later (`020`). The
portfolio write-up (`docs/PROJECT.md`) was written.

**2 Dec. Tiers, the split, a name.** Open Buildings heights (`010`), OSM heritage instead of the CMN, the open setup.
Calibration against a restricted source was tried and dropped (`011`); the neighbourhood fields turned out unread, which led
to the dead-config guard (`014`). The setups were renamed to the release tiers stock / simple / complex (`016`), and the user picked simple's five landmarks (`019`). The engine/pack split was proposed
and the user answered it: the engine adds nothing on its own (`022`), and it is called Urbiquitous (`023`). The
one-command photoshoot shot stock, simple and complex, at seven poses (the
`Santiago tiers` page, `out/ab_tiers/index.html`).

**3 Dec. Documentation for handover.** The docs were restructured so a new agent can pick the project up cold
(this folder, `docs/decisions/`, `docs/HANDOVER.md`).

Numbers at the end of 2 Dec: about 216 commits, about 2,000 project tests plus upstream's 235 building tests, 127
landmark files, 21 archetypes, about 1.4 billion tokens up to 1 Dec (`docs/agents/token_use.md`).
