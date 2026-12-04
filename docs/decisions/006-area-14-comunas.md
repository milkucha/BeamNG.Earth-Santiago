# 006 The area is 14 comunas

- Date: 2026-11-29
- Status: active. Supersedes `005-pilot-corridor.md`. Pudahuel was added as a 15th comuna on 2026-12-03 (`027-pudahuel.md`); the other 14 are as decided here.

**Decision.** The module draws in 14 comunas, the ones the user picked (first set by a data source that was dropped on 3 Dec, `028`): Santiago, Recoleta,
Quinta Normal, Lo Prado, Estación Central, Providencia, Ñuñoa, Las Condes, La Florida, La Reina, Macul, Peñalolén,
Vitacura, Puente Alto (about 481 km², `scl/assets/area.yaml`, `area: comunas`). Outside them upstream's output is
byte-identical.

**Why.** The corridor proved the approach; the edge was too visible. These 14 were the ones with data at the time.

**Note.** On 2026-12-01 an expansion request was read as "add the other 20 comunas of Gran Santiago" and an agent
started fetching them. It was a misreading, and the scope went back to these 14 the same day. The fetched files sit
unused in `MAIN/data/area_open/`. More comunas or more of Chile is an idea, not a decision (`docs/ideas/`).

**Replaced.** The corridor (`005`). The area and zone contract: `docs/scope/area_interface.md`.
