# 027 Pudahuel joins the area as the 15th comuna

- Date: 2026-12-03
- Status: active, not yet seen in the game. Adds to `006-area-14-comunas.md`; changes the outcome of `025`.

**Decision.** The module draws in Pudahuel too (OSM relation 168269, 198 km2): `packs/scl/area.yaml` lists it, `area.json` includes it, `zoning.yaml` has its income and era row, `neighbourhoods.yaml` three
areas of it, `zones_open.json` its cells, `open_heights.json` its heights. Outside the 15 comunas upstream's output is
unchanged. The airport's landmark-only patch (`025`) is no longer listed: the aerodrome lies inside Pudahuel.

**Why.** The user asked for the comuna of the airport to be a full comuna, and for the steps to become a repeatable
procedure: `docs/city_tool/ADD_PLACE.md` (roles researcher, classifier, modeler, tester; commands, inputs, outputs).

**What it is not.** Not the rest of Gran Santiago (the misread of 2026-12-01, `006`): one comuna, asked for by name.
Its public space, shop signs and supermarkets were not run (the layers' pipelines are per area and the user did not ask
for them); the comuna has the archetypes, zones, trees by group and the landmarks, and stock public space.

**Evidence.** `docs/progress/33-pudahuel/` (map, the blind predictions against what is drawn),
`docs/zones/knowledge_predictions.md` "Pudahuel". One finding for the user: rural cells with six or more small
footprints are typed `tract_9010` because the comuna's blind `era` (1988) is past the rule's 1985, so `condo_house` is
drawn on 34 % of Pudahuel's footprints against the 18 % predicted; the lever is the era or a rural row, not applied.

**Update 2026-12-03 (the user's decision): Pudahuel's `era` in `zoning.yaml` is 1982, not 1988.** The blind prediction
file stays as written (`011`); only the zoning row moved, so the rural west is no longer typed `tract_9010` (rule floor
1985). Pudahuel's cells were retyped (`pipeline.zoning open --only Pudahuel`) and rescored (`tools/score_place.py`).
`condo_house` went from 34.0 % to 16.9 % (predicted 18 %); `poblacion_house` 34.1 to 45.9 (38), `commercial_low` 5.5 to
9.5 (8), `casa_50s` 1.9 to 4.1 (6), `suburban_house` 14.9 to 13.7 (14). `tract_9010` footprints 24,740 to 11,029;
`poblacion` 8,906 to 21,080. Era bins 0.9/11.5/42.9/44.7 to 1.5/15.9/48.5/34.0 (predicted 1/4/42/53). The three
neighbourhoods are unchanged.
