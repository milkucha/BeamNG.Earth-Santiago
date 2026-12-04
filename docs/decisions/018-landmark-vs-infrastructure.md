# 018 Landmarks versus infrastructure

- Date: 2026-12-02
- Status: active

**Decision.** A landmark is a single named building or structure, modelled by hand on its own footprint (one file in
`scl/assets/landmarks/`, one name). Infrastructure is a network or a class of objects handled by one rule or feature.
- The Metro (Lines 4 and 5, 13 stations, `adapter/metro.py`) is infrastructure.
- The three named Mapocho bridges (Arzobispo, Pío Nono, Los Carros) are landmarks.
- The Mapocho railing on every other road bridge (`adapter/bridges.py`, `bridges.yaml`) is infrastructure.

**Why.** Landmarks are paid per item, infrastructure per system. It decides which tier a thing goes in and where it
lives in a pack (`landmarks/` versus a feature switch plus config). Details: `docs/agents/cost_by_feature.md`.
