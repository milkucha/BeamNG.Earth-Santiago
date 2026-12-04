---
name: zones-and-rules
description: Define a city pack's area, zone types, hand-drawn neighbourhoods and the rules that pick an archetype for each footprint (by zone, year, floors, class, area, use, material), with a test that every rule changes the output and an automatic check that the output matches the declared mixes. Use after data-fetch, before or while archetypes are drawn.
---

# zones-and-rules

How a footprint gets an archetype, and how to write that down for a new city. The chain, as the engine runs it
(`urbiq/classify.py`, `urbiq/area.py`, `urbiq/neighbourhood.py`):

```
in_area? -> zone at the point -> skip lists -> `global` rules (first match) -> heritage -> the zone's mix by floors tier
  -> neighbourhood weights (era, materials, floors) -> hashed pick of the building's seed -> family rows
```
Everything is data in the pack (`packs/<id>/`): `area.yaml` + `area.json`, `zoning.yaml`, `zones_open.json`,
`neighbourhoods.yaml`, `rules.yaml`, `archetype_traits.yaml`. Every choice is a hash of the building's seed
(`docs/decisions/003`), so a rule changes which seeds pick what, never adds randomness.

## Inputs
- Output of skill `data-fetch`: footprints, fill rates, OSM land use and place names, Open Buildings floors.
- The archetype names that exist or are planned (skill `archetypes`). Rules may name only existing ones; the loader
  raises otherwise (`classify.rules()`).
- Open knowledge of the city's history: Wikipedia and Commons read as knowledge (not copied), OSM place names, the
  user's own knowledge. No restricted source of any kind.

## Concepts (the file for each)
- **Area** (`area.yaml`, `area.json`): the polygon inside which the engine draws; outside it upstream is
  byte-identical. Built by `data-fetch` step 1.
- **Zone type**: a named archetype mix in `rules.yaml` `zones:` (Santiago has 9 area types: `old_centre`,
  `pericentral`, `estates_6080`, `poblacion`, `tract_9010`, `suburban`, `highrise_east`, `highrise_new`, `industrial`).
  Each has `known:` mixes per floors tier (`tiers: low 1-2, mid 3-5, high 6-14, tower 15+`), optional `avenue:`,
  `unknown:` rows by `max_area` (footprint with no floors anywhere) and an `era: [from, to]` (the years a building
  with no mapped year is given, by hash: `classify.inferred_year`).
- **Cells** (`zoning.yaml` `open:`, `types:`; made into `zones_open.json`): 250 m cells cut at admin borders, each typed
  by the first `types:` row whose `when` it matches. `when` keys: `n`, `coverage`, `med_area`, `year`, `quality`,
  `big_low_share`, `high_share`, `mid_share`, `industry_share`, `estate_share`, `heritage_share`, `apt_share`,
  `comm_share`, `comuna`. In the open path `year` and `quality` are not measured: each admin unit gets a hand-written
  `income` (1 best .. 5 poor) and `era` (footprint-weighted median year) under `open: comunas:`, moved by what the cell
  shows (`plot_adjust`, `estate_quality_add`, `apartment_era_add`, `heritage_era`, `estate_era`, `estate_place_m`).
- **Neighbourhoods** (`neighbourhoods.yaml`): hand-drawn polygons that override the cell's type. Fields `id`, `name`,
  `comuna`, `type`, `source`, `era`, `floors`, `materials` (adobe | brick | concrete | light, most common first), `use`
  (words), `ring` (lon/lat points). `era` and `materials` reweigh the mix by `archetype_traits.yaml`; `floors` is the
  fallback band for a building with no floors. Floor of 0.1 / 0.2 on the weights, so the mix keeps its tail. First
  polygon holding a point wins, so a small area goes before the big one that holds it.
- **Rules** (`rules.yaml`): `min_area`, `skip_classes`, `skip_names` (local language), `park`, `global:` rows
  (`when` then `pick`, first match wins), `heritage`, `zones:`, `families:` (which family of an archetype by
  zone/year/area/comuna), `upkeep`, `default_zone`, `vocab`, `mix_check`. `when` keys: `cls`, `name`, `min_floors`,
  `max_floors`, `min_area`, `max_area`, `year` (given by `era`), `zone`, `not_zone`, `comuna`, `use`, `material`.
  `use` (housing | commerce | office | industry | public) and `material` (adobe | masonry | concrete | steel | wood)
  are the source plug-ins' merged columns (`pipeline/sources/`, ranked in `sources.yaml`): at run time the engine reads
  them from the building class and the facade material the server hands over, through `rules.yaml` `vocab:`
  (`classify.sourced`). A building the vocab does not know has neither, so a `use` / `material` rule fires only for
  some (coverage in `source_coverage.json`). Write the vocab words from the city's own tags.
- **Mix check** (`rules.yaml` `mix_check:`): `tolerance`, `max_share`, `max_fallback`, `min_n`, `allow:`. See below.

## Method
1. **District sheet.** For each admin unit: `income` (1 best .. 5 poor) and `era` (the footprint-weighted median year),
   one line of reason each, from open knowledge. It goes into `zoning.yaml` `open: comunas:` with the reason as a
   comment. No predictions file: the output is judged by the mix check (step 5), not against numbers written before.
2. **Draw the neighbourhoods** only where the character differs from the unit's cells in a way cells cannot see (a
   1960s block estate in a unit of self-built houses; a master-planned condominium town in a rural cell). Anchor rings
   on OSM place nodes and streets you know: a plot of outline plus place nodes is the useful view
   (`docs/progress/33-pudahuel/outline.png`). 40 of them cover Santiago's 14 units.
3. **Make the zone grid**: add the unit's row to `zoning.yaml` `open: comunas:`; reuse the existing `types:` (they type
   every unit the same way, so a new unit is consistent by construction). Then
   `.venv\Scripts\python.exe -m pipeline.zoning open --png [--only "<Name>"]` (`--only` takes every argument after it, so it goes last) (`SCL_DATA` set; `data-fetch` done).
   `--only` replaces just that unit's features in `zones_open.json`.
4. **Write rules** from the sheet: skip words in the local language; era bands from the city's history; floors tiers;
   one mix per zone type with a tail; `vocab` words; `global` rows for what a zone cannot say (use, material, class);
   families rows per archetype. Archetype gaps go to skill `archetypes` (Santiago's example: the exposed-brick
   1960-89 house was missing, `docs/zones/archetype_gap.md`).
5. **Automatic mix check.** `SCL_DATA=<data>\area .venv\Scripts\python.exe tools\heavy.py -- .venv\Scripts\python.exe
   tools\check_mixes.py --parquet <buildings.parquet>` (`--comuna <Name>` for one unit; about 5 min for the whole
   area). It classifies the footprints with a trace of which step decided each type (skip, a `global` rule's index,
   heritage, a neighbourhood, the zone mix by floors tier, the `unknown` rows) and, per zone type, compares the types
   it got with the declared mix, the buildings' own floors tiers added up. It fails when a type is more than
   `tolerance` off its declared share, when one type is above `max_share` of a zone, or when a unit is mostly decided by
   the fallback rows. Exit code 1 when anything fails that is not allowed.

## When the check fails
Every failure line names the zone, the type, what it got against what the mix declares, and the steps that took the
buildings, for example "galpon is 31 % of 4200 buildings, the declared mix gives 5 %. taken by: 90 % by global
rule 4 (use: ['industry'])". Read it as: that step is the cause.
1. Fix the cause in pack data: narrow or remove the `global` rule that takes too much (add a `zone`, `max_area`,
   `min_floors`), fix a `vocab` word that maps a class to the wrong use, fix the `unknown:` rows, or, if the declared mix
   is what is wrong, say why from open knowledge and change the mix. Never tune a mix or a rule only to make the check
   pass; the cause must be a thing you can explain.
2. Rerun the check (`--comuna` for a quick one, the whole area at the end), and the tests below.
3. It ends one of three ways:
   - **fixed**: the failure is gone;
   - **allowed**: the output is right and the declared mix is what must not change (a real industrial zone that is
     mostly sheds). Add `mix_check: allow: [{zone: <zone type or unit>, check: share | dominant | fallback,
     reason: "<why, in a sentence>"}]` to `rules.yaml`. The reason is required; the check lists the exception every run;
   - **escalated**: after 3 tries, or when the cause is missing data (a unit with no floors anywhere, a class the
     source never tags), hand it to the user, or to the data engineer if a source must be added, with the failure lines.

## How rules are proven to change output (dead-config guard)
Rule (`docs/decisions/014`): every key of a rule or data file must provably change what the game draws, or be listed
as documentation. Neighbourhood `era`, `materials` and `floors` were once written and never read; this is why.
- `tests/test_dead_config.py` lists every key of `neighbourhoods.yaml`, `zoning.yaml` `open:`, `rules.yaml` and
  `tiers.yaml` (`_declared`), and the keys with a probe (`_probed`). A probe changes the key's value on 150 sample
  buildings (`outcomes`, `changes`, `_one`) and asserts the classification (archetype, floors, family) changed.
- Keys that nothing reads go in `DOC_ONLY` with the reason (`neighbourhoods.yaml:id|name|source|use`,
  `rules.yaml:corridor_zones`). A key in neither set fails `test_every_key_is_consumed_or_documented`; a probe for a
  key that was removed fails too; `test_the_guard_catches_a_new_dead_key` proves the guard itself.
- Companion tests: `tests/test_neighbourhoods.py` (ids unique, types exist in rules, comuna names, first-hit wins,
  without the overrides file the open mode is as before), `packs/scl/tests/test_rules_zones.py` (every zone type of
  `zoning.yaml` has a rules entry; every rule names an existing archetype), `tests/test_area.py` (points inside and
  outside; add the new unit's centre inside and a point beyond its far edge outside).
- `use` and `material` rules are probed too (`test_use_and_material_rules_fire_from_the_sources`, `test_vocab_words...`); the
  mix check's keys are probed in `tests/test_mixcheck.py`.
- A new key in a new pack: write the probe in the same change. A new unit in `zoning.yaml` gets a test that moves its
  `era` and sees its cells' type change.
- Run: `.venv\Scripts\python.exe -m pytest tests\test_dead_config.py tests\test_neighbourhoods.py
  packs\scl\tests\test_rules_zones.py tests\test_area.py tests\test_mixcheck.py -q`.

## Done when
- Every admin unit has `income` and `era` with a reason; every neighbourhood ring is inside its unit; every zone type
  that `zoning.yaml` can make has a `rules.yaml` entry.
- `tools/check_mixes.py` reports no failure that is not an allowed exception with a reason.
- The tests above pass; `tools/check.py` passes (stock digest outside the area equals stock).
- Report: what was verified by tests and the check, what only the game shows (the look of the edge, tile time).

## Must not
- Tune a unit's `income` / `era`, a mix or a rule only to make the check pass, with no reason from open knowledge.
- Allow an exception without a reason, or to silence a failure whose cause nobody has found.
- Add a rule or key with no probe and no `DOC_ONLY` entry.
- Edit `urbiq/`: if a rule type is missing, hand the engine owner an exact snippet.
- Ship anything derived from a restricted source; no number from one goes in a doc or commit message.

## Status
- Standard now: the file formats and the engine chain above; the dead-config guard; `pipeline.zoning open`
  incremental (`--only`); `tools/check_mixes.py` (`urbiq/mixcheck.py`); `use` / `material` rules from `vocab`.
- Santiago-wired: zone type names and their mixes (`rules.yaml` is Santiago's archetypes; the corridor's
  10 pilot zones and `zone: *corridor` global rules are the old pilot and a new pack should not have them);
  `zoning.yaml` `types:` rows carry Santiago thresholds and `comuna:` lists (the east's towers); `open: comunas:` and
  `neighbourhoods.yaml` are Santiago's 14-15 units; `archetype_traits.yaml` covers Santiago's 18 archetypes; Spanish
  skip words and `vocab`; estate-name regexes (Villa, Poblacion) in `pipeline/open_data.py` / `zoning.py`.
- Santiago-wired in code: `pipeline/zoning.py` and `runtime.py` `ASSETS = packs/scl`; tests read `ASSETS` (the one pack).
- History: the blind predictions and scoring of Santiago's first survey stay as history in
  `docs/zones/knowledge_predictions.md`; the skill no longer asks for them.
- Gaps: in the open path `year` is a hashed draw from an era, not data, so year-based rows steer by zone and
  neighbourhood only; `use` comes from the building class only (amenity and shop tags are not in what the server hands
  over); `tools/classify_area_map.py` and `tools/area_equiv.py` import a module that no longer exists (`urbiq.known`).
- A second city needs: a pack id threaded through the scripts and tests, its own `types:` rows, zone mixes and `vocab`
  (start from Santiago's structure, not its values), its own traits table and skip words, and a probe per new key.
