# 025 The airport grounds join the area as a landmark-only patch

- Date: 2026-12-03
- Status: accepted by the user 2026-12-03 as "airport grounds only", built. Superseded in effect the same day by `027-pudahuel.md`: the patch is no longer listed (note at the end).

**Decision.** Arturo Merino Benítez (SCL, Pudahuel) is outside the 14 comunas. Its grounds, and only its grounds, are
added as a **landmark-only patch**: the OSM aerodrome polygon (relation 18591029, 8.2 km², ODbL), in
`packs/scl/area_landmark_only.json`, listed under `landmark_only:` in `packs/scl/area.yaml`. Inside it only landmark
models are drawn (the two terminals, the control tower, the six piers with their boarding bridges, complex tier). The
rest of Pudahuel is stock, and nothing else spreads into the patch: `urbiq.area.in_area` is unchanged, so archetypes, zones,
public space, trees, paving, bridges and the Metro still stop at the comunas. The patch only widens
`urbiq.area.landmark_allowed`.

**Why this shape.** The airport is what makes SCL recognisable from the air and the road, but the 14 comunas were drawn
from the first data set's reach (006) and adding Pudahuel's town would be a new scope. A polygon of the airport alone gives the
landmarks a home without moving the area's edge.

**What the code found on the way.** Landmarks were matched to footprints anywhere (`adapter/santiago.py landmark_of` has
no area test), so four landmarks outside the area (Hipódromo Chile's two stands, the Templo Votivo, the Cementerio
General's west hemicycle) were already drawn, against 006's "byte-identical outside". They are kept as they were, listed
under `outside_landmarks:` in `area.yaml`, so nothing visible changes; any other landmark outside the area and the
patches is now not drawn (`urbiq.landmarks` loads only the allowed ones). The user may want to drop the four or give them
patches of their own.

**Tests.** `packs/scl/tests/landmarks/test_scel.py`: the patch is outside `in_area` and inside `in_landmark_area`; its removal makes
the nine airport landmarks and the hook's match disappear (the config keys change the output); outside the patch and the
area the hook matches nothing; a plain building on airport land still gets no archetype. `tools/check.py`'s stock digests
(La Moneda off, Maipú off and on) do not touch the patch and stay as they are; a digest at the airport with the module on
(it differs from stock there) needs the patched upstream and the tile data, so it is left to the next install.

**Where.** `urbiq/area.py` (`in_landmark_area`, `landmark_allowed`), `urbiq/landmarks/__init__.py` (`_every`),
`packs/scl/area.yaml`, `tools/landmark_area.py` (makes a patch from an OSM relation), `docs/city_tool/MODELER.md`.

**Note 2026-12-03 (later): the patch is not needed any more.** Pudahuel joined the area as the 15th comuna
(`027-pudahuel.md`). The OSM aerodrome polygon (relation 18591029, 8.2 km2) lies wholly inside Pudahuel's outline (OSM
relation 168269): the part outside is under 0.000001 km2. So the airport is in `urbiq.area.in_area`, its nine landmarks
are drawn because the area allows them, and `area.yaml` `landmark_only:` is now empty. What changes in the game on the
airport's land: the non-landmark buildings inside the grounds (hangars, cargo sheds, car-park blocks) now get archetypes
(`galpon`, `commercial_low`, `strip_commercial` by the rules) instead of the stock generator, and the zones, trees,
paving and public space of the area apply there. The mechanism stays for places that are not inside a comuna: `urbiq.area`
(`landmark_only`, `in_landmark_area`), `tools/landmark_area.py` and `area_landmark_only.json` (the airport's polygon, kept as
the worked example). The tests keep proving it by carving the aerodrome out of the area
(`packs/scl/tests/landmarks/test_scel.py`, fixture `carved`): without a patch the nine landmarks and the hook's match
disappear, listing the patch brings them back, `outside_landmarks` still matters. The four older outside landmarks
(Hipódromo, Templo Votivo, the Cementerio hemicycle) are still outside the 15 comunas and still listed.
