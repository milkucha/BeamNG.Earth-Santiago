# 016 Release tiers: simple and complex; setup names

- Date: 2026-12-02
- Status: active. Supersedes the three-tier ladder (simple / medium / complex) of the city-tool notes (28 Nov) and the
  playbook (29 Nov), and the A/B setup names of 1 Dec.

**Decision.** A city pack comes in two release tiers, `simple` and `complex`. The setups of `tools/play.py --setup`:

| Setup | What | Ships |
|---|---|---|
| `stock` | BeamNG.Earth's own buildings | n/a |
| `simple` | cheap per-city work over open data (`017`) | yes |
| `complex` | simple plus photo-referenced façades, custom models, every landmark, infrastructure | yes |
| `cadastre` | removed on 3 Dec (`028`) | n/a |
| `lab-*` | the earlier A/B setups under new names (`lab-nocadastre`, `lab-v1tex`, `lab-simple`, `lab-basic`) | no |

The earlier `open` setup is now `complex`. The earlier `complex` became `cadastre` (removed on 3 Dec), the earlier `simple` is
`lab-simple`. Screenshot folders made before 2 Dec use the old meanings.

**Why.** Three tiers had no clear line between medium and complex. Two tiers match two real kinds of work: per-city
rules over open data, and hand-made models and drawings. The cost split is in `docs/agents/cost_by_feature.md`.

**Where.** `tools/play.py` `SETUPS`, `scl/switches.py`, `scl/tiers.py`, `scl/assets/tiers.yaml`, `docs/TEST_DRIVE.md`.
