# 009 Open zones and hand-drawn neighbourhoods

- Date: 2026-12-01 (code), 2026-12-02 (applied in the corridor, neighbourhood fields wired in)
- Status: active

**Decision.** For anything that ships, zones come from open data: `scl/assets/zones_open.json` (cells typed from OSM
land use and names, footprint size and density, and the hand-written `open:` section of `scl/assets/zoning.yaml`)
plus 40 hand-drawn neighbourhoods in `scl/assets/neighbourhoods.yaml`. They apply everywhere in the area, the old
corridor included. A neighbourhood's `era`, `materials` and `floors` steer its archetypes (`scl/neighbourhood.py`).
Read with `BNE_SCL_OPEN=on`, which the `simple` and `complex` setups set.

**Why.** `008`: the zones made from restricted data can't ship.

**Replaced.** The zones made from restricted data (removed on 3 Dec, `028`). The neighbourhood fields were at first written but never read; that is how `014` came about.
