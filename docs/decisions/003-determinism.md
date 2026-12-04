# 003 Every random choice is a hash of the building's seed

- Date: 2026-11-27
- Status: active

**Decision.** Archetype, family, tint, variant, window lights at night, tree pick: every choice is a hash of the
building's (or item's) seed. No `random` without a seed from the data.

**Why.** A building must look the same from any tile, any session and any machine, because tiles are built
separately and cached. It is also what upstream asks of regional work.

**Replaced.** Nothing.
