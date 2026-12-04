# Notes for a "make your own city" tool (2026-11-28, not started)

> Note (2026-12-03): the restricted sources named below (the SII cadastre, the exposure model, the CMN register), the private overlay (`data/local/`, `known.json`, `zones.json`, `heritage.json`), the `cadastre` setup and the SII codes were dropped and removed (`docs/decisions/028-no-restricted-sources.md`). Everything below that mentions them is the plan as it was written; nothing of it is to be built.

> Superseded on 2026-12-03: the tiers are simple and complex (`docs/decisions/016-release-tiers.md`), and the engine
> adds nothing on its own (`docs/decisions/022-engine-pack-split.md`). Ideas still open live in `docs/ideas/`. Kept as
> history.

Ideas from a conversation with the user, kept for when the Santiago module ships. Nothing here is decided. The user
leans towards 1 or 2 tiers instead of 3 and wants to think more about it; 3 are kept here for now.

## Three layers
1. **Engine** (code, the same for every city): classifier, mesher, textures, landmarks framework, public space,
   signs, night windows, front walls, and the adapter that hooks into BeamNG.Earth. Needed: the area as any map
   polygon instead of "600 m round one axis" (same work as STATUS #5), and everything Santiago-specific (zones,
   rules, species, kit list) moved out of the code into the city pack.
2. **City pack** (one folder per city): area polygon, zones, rules, archetypes, façade sheets or presets, tree mix,
   street kit choice, landmarks. Santiago is the first pack and the example.
3. **Playbook** (instructions for an AI agent): gather data (OSM, Overture, open cadastre), find building types,
   draw façades, classify, build test tiles, check nothing changes outside the area, install. Start from
   `docs/AGENT_BRIEF.md` and the briefs of 2026-11-28; ship as skills or prompt files with the check tools.

## Tiers
- **Simple:** data only, no custom models, no photos. A façade preset from a shared library plus zone rules.
- **Medium:** new archetypes and façades drawn by script from looking at street photos; public space, signs.
- **Complex:** landmarks from references, a custom street kit, own trees from a tree generator (EZ-Tree, MIT; check
  its licence file first), photo-referenced texture passes.

## What the simple tier adds over stock
Stock gives real outlines, mapped heights where they exist, and an American or European look. A pack adds:
1. the region's look (biggest gain, outside the US and Europe);
2. the right mix in the right places (zone rules instead of a per-building guess from footprint size);
3. better heights where a city has open cadastre or 3D data;
4. local trees and ground from OSM;
5. signs and night windows (city-agnostic).
Little gain in well-mapped US or Western European cities. Items 4-5 and front walls are not city-specific and could
be offered to BeamNG.Earth itself; then the pack's real value is 1 and 2. Show it with stock-vs-pack shots of the
same street.

## The shared façade library: does not exist yet
- Exists: our 27 script-drawn sheets and 13 archetypes. Fairly generic: glass tower, brutalist slab, mid-rise flats,
  low commercial, galpón, modern church. Santiago-specific: colonial adobe row, 1900s rowhouse, local details.
- Upstream has its US/EU styles and French houses in its code, not as a library. No open game-ready façade library
  with a fitting licence is known (not searched).
- To build: parameterised generators (bay width, floor height, windows, balconies, material, colours, shutters,
  weathering) and region presets (e.g. Latin American, Mediterranean, Northern European, South/Southeast Asian),
  each with a test render. First version: the generic Santiago sheets made parameterised, plus one or two presets.

## Limits to design for early
- Licences: each city's data has its own terms. Private data (like the SII cadastre) can be used locally but nothing
  derived from it ships. Photos stay look-only, so packs never contain photo pixels.
- Upstream churn: the patch grew on 2026-11-28 (public-space hooks, doors(), nightlights). For a shared tool,
  propose a small official regional-module hook to BeamNG.Earth so packs plug in without patching.
