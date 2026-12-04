# 010 Open Buildings heights where the map has none

- Date: 2026-12-02
- Status: active

**Decision.** Google Open Buildings 2.5D Temporal (CC BY 4.0) gives a height band per footprint
(`scl/assets/open_heights.json`, made by `pipeline/open_buildings_height.py`, read by `scl/openheights.py`). Height
precedence: OSM or Overture floors or height first, then the Open Buildings band, then the zone's rule.

**Why.** OSM has floors on about a fifth of Santiago's buildings. Without restricted floors data, tower heights were the
biggest loss, and they matter most for recognising the city. Open Buildings covers most footprints and its licence
allows shipping with attribution.

**Replaced.** Per-building floors from restricted sources (dropped on 3 Dec, `028`).

**To do.** Attribute it (CC BY 4.0) in the release notices.
