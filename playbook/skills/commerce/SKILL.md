---
name: commerce
description: Put shop signs, chain-store brands (parody names on brand-adjacent boards) and supermarket buildings on a city's streets from open data. Use when a pack should show the city's shops (real names for small local shops, parody names for chains) and its supermarket types.
---

# Commerce: shop signs, brands, supermarkets

## Purpose
Streets read as a city largely by their shopfronts. This skill matches named shops (OSM and Overture places) to the
facade edge facing their street, draws a board with letters on it (one quad for the board, one quad per letter, from
one shared atlas material: no extra texture and almost no geometry), dresses chains with parody names, and gives
supermarkets building types of their own.

## The brand policy (as agreed on upstream #1512, and decision `docs/decisions/021-release-1-scope.md`)
- **Small local shops keep their real name** (from OSM or Overture; a name is public data about a business).
- **Chains and big brands get a parody name**, never the real one, **no real logo**. The board keeps the real brand's
  **hue family** in a different shade and layout (decision of 2026-12-03), so people recognise a shop without us
  copying its trade dress. Santiago: Lider -> "Liber", Jumbo -> "Jambo", Cruz Verde -> "Cruz Jade".
- Hues are the author's reading of the logos; the user checks them by eye.
- Upstream #1512 (generated storefront packs, open) has the same policy and is a real overlap: do not file a competing
  design. Read its pack format (`server/storefrontpack.py`: a data-only `pack.zip`, parsed in a size-capped subprocess)
  and consider emitting it. Overview: `docs/release/pack_delivery_2026-12-03.md`.

## Inputs
- OSM named features: `shop`, `amenity` in a list (restaurant, cafe, pharmacy, bank, fuel, ...), `office=travel_agent`,
  `tourism` (hotel, museum, ...). Overture places with confidence >= 0.5 (CDLA Permissive 2.0). Footprints from the
  building data. Licence: ODbL; the derived `signs.json` carries the same licence, so attribute it.
- A list of the city's chains with their real spelling variants. No source gives this as data: write it by hand from
  the most common names in the places data (the pipeline counts them).

## Steps
1. **Fetch and match.** `.venv\Scripts\python.exe pipeline\shop_names.py fetch` (Overpass plus Overture, cached under
   `data/raw/`), then `... build` -> `packs/scl/signs/signs.json`. Each record: building centre (as the server computes
   it, the mean of the outer ring's vertices), the facade edge's middle and outward normal relative to that centre,
   the edge's width, name, category, `chain`. Rules in the script: shopfront at least 3 m (`MIN_FRONT_M`), the edge
   within 28 m of a street, a point outside every footprint takes the nearest within 14 m, at most 2 signs per edge.
2. **Mark chains.** A name that occurs at least `MIN_CHAIN` (4) times in the area, or starts with a listed brand, is
   `chain`. A chain not in the brand table gets one of three neutral boards and **keeps the name it has** (see Status).
3. **Write the brand table** `packs/scl/brands.yaml`: `id`, `parody`, `osm` (the OSM `brand` value, also matched as a
   name), `names` (other spellings), `board` / `ink` / `accent` (`#rrggbb`), `store` (the supermarket chain, if
   any), `wikidata` (provenance only). `generic` words (farmacia, supermercado) are dropped from the front of a name
   before matching. Matching (`urbiq/brands.py`): accents, case and spaces ignored, leading words, longest alias wins.
   Santiago has 68 brands in eight groups (supermarkets, pharmacies, bakeries and cafes, fast food, fuel, banks,
   department stores and home, telecom and post). Parody names must not contain the real name
   (`tests/test_brands.py` checks).
4. **Supermarkets.** `.venv\Scripts\python.exe pipeline\supermarkets.py fetch | build | signs`. `build` matches chain
   stores to footprints and applies a size rule: under 900 m2 a shopfront ("express": only the ground band of the
   building changes), 900-4000 m2 a mid box, 4000 m2 and over a big box, 25000 m2 and over a mall (left to the stock
   generator; the store is one tenant). The thresholds come from a gap in the data between corner stores and big boxes:
   re-derive them for a city. Output `packs/scl/supermarkets.json` (`brand`, `format`, `chain`, `area`, `comuna`).
   `signs` renames the Lider and Jumbo signs and drops the sign of a box that carries its wordmark in its own texture.
5. **Draw.** Archetypes for the boxes (`liber`, `jambo`) and the express ground band (`super_express`) are the pack's
   (`packs/scl/code/bands/super.py`, wordmarks in the engine's stroke font `urbiq/signs/font.py`). A chain's own box
   (`*_plain` bands) is neutral and its fascia is left blank; `urbiq/signs` puts the chain's board there
   (`urbiq/supermarkets.py` `FASCIA`: height, width and repeat of the fascia per type).
6. **Entry signs** (`urbiq/entry_signs.py`): upstream's comuna entry signs stand 1.5 m beyond their road's edge, which
   in a city with dual carriageways means on the median. Each moves to the nearest spot outside every carriageway or is
   dropped. This is pure geometry and reusable as is.
7. `.venv\Scripts\python.exe adapter/apply.py`, then render a street of shops (`tools/render`) and drive.

## Done when
- `.venv\Scripts\python.exe -m pytest -q tests/test_brands.py tests/test_signs.py packs/scl/tests/test_supermarkets.py packs/scl/tests/test_entry_signs.py`
  pass: every key of the brand table changes what is drawn (or is in `DOC_ONLY` with the reason), no parody equals a real
  name, a chain store's board lands on its fascia, `signs.json` formats parse.
- A sample of 50 sign names read by a person: chains show parodies, small shops show real names, nothing offensive.
- `tools/check.py` clean; output outside the area byte-identical.
- Only the user can verify: whether the hues read as the brand without copying it, and whether signs are legible from
  the road at speed.

## Must not
- Draw a real chain name or logo, or copy a trade dress shape, on any sign or fascia.
- Use photos as texture pixels; letters come from the stroke font.
- Put personal data on a sign: only the name of a business or place from the data.
- Invent shops: every sign stands on a place from the data.
- Randomise: the look of a sign is a function of its name and facade, the same from every tile.

## Status
- **Standard now:** the sign matcher and drawer (`urbiq/signs/`), the brand layer (`urbiq/brands.py`), the
  supermarket layer (`urbiq/supermarkets.py`) and entry-sign relocation are engine code that reads pack files.
- **Santiago-wired, still in code and not pack data** (should become pack data):
  - `BRANDS` (the brand prefixes that mark a chain) and `MIN_CHAIN` in `pipeline/shop_names.py`;
  - `CHAINS` (regexes for the supermarket chains), `_NOT` (exclusion regex), `COMUNAS`, `SEARCH_BBOX`, the size
    thresholds, and `own_name` (the Lider -> Liber, Jumbo -> Jambo rename) in `pipeline/supermarkets.py`;
  - the two invented types' constants and colours in `urbiq/supermarkets.py` (`ARCHETYPE`, `FASCIA`: Liber and Jambo
    are hard-coded) and `packs/scl/code/bands/super.py`;
  - the supermarket chain list is duplicated in `brands.yaml` (`store`) and the `CHAINS` regexes.
  `packs/scl/brands.yaml` itself is pack data.
- **A second city needs:** its own chain table and regexes (the largest work: a day of reading the most common names),
  parody names its owner approves, a size rule from its supermarkets' footprints, and one or two supermarket types in
  its pack; or the simple route (no supermarket types, signs only).
- **Honest gap:** a chain flagged by `mark_chains` but absent from `brands.yaml` keeps its real name on a neutral
  board; the policy is only enforced for the 68 brands listed. A second city should list every chain it flags, or
  `dress` should refuse a chain with no entry.
- **Open:** whether to emit #1512's pack format instead of our own `signs.json`; and how much of the brand table could
  be shared between cities that have the same chains (the parody of a multinational need not change per city).
