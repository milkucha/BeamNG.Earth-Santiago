# 011 Calibrating the zone rules against the cadastre: tried, dropped

- Date: 2026-12-02
- Status: reversed (the calibration was added and removed the same day); the cadastre itself was dropped on 3 Dec (`028`)

**Context.** `008` allowed using the cadastre as a reference. The plan: write the open zone rules blind
(`docs/zones/knowledge_predictions.md`), score them against the cadastre, then calibrate.

**What happened.** The first attempt was flawed: the corrections went into the predictions document instead of being
scored on what the classifier actually draws, so the score measured nothing. Done properly (scoring the classified
output, the archetype to era / material / use table in `tools/design_bins.py`), the
calibration (`open_adjust` in `rules.yaml`, `era_shift` in `zoning.yaml`) barely helped.

**Decision.** Drop it. The blind rules stay as written; the predictions document stays the blind record.

**Why.** Little gain, and every calibrated factor is another number nobody can explain later.

**Replaced.** Nothing; it removed itself. See `docs/history/lessons.md` and `015`.
