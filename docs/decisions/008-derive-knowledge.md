# 008 Derive knowledge, not data

- Date: 2026-12-01 (CMN dropped 2026-12-02)
- Status: superseded by 028: the SII, the exposure model and the CMN register were dropped on 3 Dec (`028-no-restricted-sources.md`); what is below is history.

**Context.** Three useful sources can't ship: the SII cadastre (terms), the CMN heritage register (no licence
stated), and the Santiago exposure model (aleaicv/ExposureModels, no licence).

**Decision.** Restricted sources are used only as reference, to write or check rules at coarse granularity (zones big
enough that no per-building data can be rebuilt from them). The pack ships none of their data. The seeded randomness
then assigns buildings from the zone mixes. The CMN is not used at all: heritage comes from OSM tags
(`heritage_osm.json`) plus the hand-drawn zones. This is also a playbook rule for other cities.

**Why.** Knowledge of a city can't be restricted the way a dataset can. The cadastre adds a little fidelity;
recognisability comes from tower heights and landmarks.

**Replaced.** The cadastre-made zones (`zones.json`) for anything shippable; see `009-open-zones.md`. Calibrating the
rules against the cadastre was the planned use of "reference" and was dropped (`011`).
