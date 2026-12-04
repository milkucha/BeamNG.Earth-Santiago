# 005 First pilot: the Alameda / Providencia / Apoquindo corridor

- Date: 2026-11-27
- Status: superseded by `006-area-14-comunas.md` (2026-11-29)

**Context.** A first area small enough to build in a day and check by driving.

**Decision (then).** The axis Alameda, Av. Providencia, Av. Apoquindo from Pajaritos to Los Dominicos, buffered by
600 m (about 5 blocks) each side, about 26k footprints. Barrio Yungay left out. Every landmark in the corridor.

**Why it was replaced.** The first drive worked, and the edge of the corridor was obvious in game (Plaza de Armas half
stock, for one). The user then wanted more of the city, so the area grew to 14 comunas (`006`).

**What is left of it.** `area: corridor` in `scl/assets/area.yaml` still works, `axis.json` and
`zones_corridor.json` are still read, `config.yaml` still has the `corridor:` block and `tools/build_corridor.py`
and `pipeline/corridor.py` still work on the axis. Treat them as one way to define an area,
not as the area.
