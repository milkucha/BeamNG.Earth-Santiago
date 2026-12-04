# Chile beyond Santiago, and other cities

- Since: 2026-11-28
- State: open idea

**More of Santiago and Chile.** The area is 14 comunas (`006`). The rest of Gran Santiago, then other Chilean cities
(Valparaíso, Concepción...), would reuse most of the Santiago pack's archetypes. Open question: one Chile pack with
regions, or a pack per city. The shipped setups use open data only (`028`), so more area is mostly open data, zone rules and landmarks.

**Other cities through the playbook.** The playbook (`docs/city_tool/PLAYBOOK.md`) is how someone else builds a pack
with their own agents. The first real test is a second city in the simple tier, logging time and tokens to replace
the estimates. Pick a city with OSM floors or heights, where a simple pack shows a clear gain over stock (outside the
US and Western Europe, where stock already fits).

**Things that may belong upstream instead.** Shop signs, night windows and front walls are not city-specific. They
could be offered to BeamNG.Earth as their own pull requests one day, which fits "complement, don't replace".

**A shared façade library** (parameterised generators and regional presets) was in the 29 Nov roadmap. It conflicts
with "no generic fallbacks in the engine" (`022`) if it lives in the engine; it could live as a pack others copy from.
Not decided.
