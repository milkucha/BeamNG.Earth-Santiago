# 002 Stay in upstream's tile budget; detail from textures

- Date: 2026-11-27
- Status: active

**Context.** BeamNG.Earth builds each 256 m tile while you drive.

**Decision.** About 0.5 s and 5-13k triangles per tile, like upstream. A façade is one quad per wall floor; the
character comes from the texture, not geometry. Landmarks have their own triangle cap in
`tests/landmarks/test_landmarks.py` (raised twice as landmarks were added, never per landmark).

**Why.** More geometry costs frame rate and build time for every player. Textures are cheap at run time.

**Replaced.** Nothing. Budget tools: `tools/budget_report.py`, `tools/build_corridor.py --budget`,
`docs/progress/10-budget/summary.md`.
