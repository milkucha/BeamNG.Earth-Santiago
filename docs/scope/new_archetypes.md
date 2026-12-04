# New archetypes for the outer comunas: what exists and the proposed rules

> Done (note 2026-12-03): the mapping below was applied in `scl/assets/rules.yaml` on 2026-11-29. The rules file is
> the current truth; this is the working note.

Six archetypes, each with its own sheet and band module. None is picked by `rules.yaml` yet (the area agent owns
zones); this is the mapping for the orchestrator to apply. Zone types are those of `out/area-interface.md`.
Floors tier: low 1-2, mid 3-5, high 6-14, tower 15+ (`rules.yaml` `tiers`).

| Archetype | Sheet | Families | Floors | Fits |
|---|---|---|---|---|
| `bloque_walkup` | bne_scl_bloque | painted, brick | 3-4 | 1960s-90s social blocks: Puente Alto, La Florida, Penalolen, Lo Prado, Macul |
| `poblacion_house` | bne_scl_poblacion | block, brick, mediagua | 1-2 | self-built: Puente Alto, La Florida, Lo Prado, Penalolen, Recoleta |
| `casa_50s` | bne_scl_casa50 | detached, paired | 1-2 | 1950s-70s stucco houses: Nunoa, La Reina, Macul, Providencia south |
| `condo_house` | bne_scl_condo | render, siding | 2 | gated condominiums 2000s-2020s: Puente Alto, La Florida, Penalolen |
| `torre_residencial` | bne_scl_torre | glass_balcony, ghetto | 8-20 (more if mapped) | towers outside the core: Nunoa, La Florida, Estacion Central |
| `strip_commercial` | bne_scl_strip | showroom, shops, tiltup | 1-2 | Vicuna Mackenna, Americo Vespucio (galpon stays the shed / big box type) |

## Proposed mix per zone type (`rules.yaml` `zones:`)

```yaml
# low = known 1-2 floors, mid = 3-5, high = 6-14, tower = 15+
poblacion:   {low: {poblacion_house: 0.7, commercial_low: 0.15, suburban_house: 0.15},
              mid: {bloque_walkup: 0.8, poblacion_house: 0.2},
              high: {midrise_res: 0.6, torre_residencial: 0.4}, tower: {torre_residencial: 1}}
tract_9010:  {low: {condo_house: 0.5, poblacion_house: 0.3, suburban_house: 0.2},
              mid: {bloque_walkup: 0.7, condo_house: 0.3}}
estates_6080:{low: {casa_50s: 0.6, poblacion_house: 0.2, suburban_house: 0.2},
              mid: {bloque_walkup: 0.8, social_block: 0.2}}
pericentral: {low: {casa_50s: 0.5, suburban_house: 0.3, commercial_low: 0.2},
              high: {midrise_res: 0.5, torre_residencial: 0.5}, tower: {torre_residencial: 1}}
suburban:    {low: {casa_50s: 0.45, condo_house: 0.35, suburban_house: 0.2}}
highrise_new:{high: {torre_residencial: 0.7, midrise_res: 0.3}, tower: {torre_residencial: 1}}
highrise_east: unchanged (glass_tower, highrise_res)
industrial:  {low: {strip_commercial: 0.5, galpon: 0.5}}
avenue (any outer zone, low): {strip_commercial: 0.6, commercial_low: 0.4}   # Vicuna Mackenna, Americo Vespucio
```

## Families (`rules.yaml` `families:`)

- `torre_residencial`: `{zone: [highrise_new], comuna: [Estación Central]}` -> `{ghetto: 0.8, glass_balcony: 0.2}`;
  `{comuna: [Ñuñoa, La Florida]}` -> `{glass_balcony: 0.8, ghetto: 0.2}`; other towers keep the archetype weights.
- `bloque_walkup`: year [1960, 1982) -> `{painted: 0.8, brick: 0.2}`; year [1982, 2100) -> `{brick: 0.7, painted: 0.3}`.
- `poblacion_house`: `{comuna: [Puente Alto, Peñalolén]}` -> `{mediagua: 0.3, block: 0.4, brick: 0.3}`; Recoleta and Lo
  Prado -> `{block: 0.6, brick: 0.4}` (few wooden houses survive there).
- `casa_50s`: `{comuna: [Macul, La Reina]}` -> `{paired: 0.5, detached: 0.5}`; Ñuñoa -> `{detached: 0.7, paired: 0.3}`.
- `condo_house`: year [2000, 2012) -> `{render: 0.7, siding: 0.3}`; [2012, 2100) -> `{siding: 0.6, render: 0.4}`.
- `strip_commercial`: footprint-driven: area > 1200 -> `tiltup`; frontage on a ring avenue and area < 600 -> `shops`;
  otherwise `showroom`.

## Global rules worth adding (`use` / `material`, which no open source fills today)

- `{use: [housing], min_floors: 3, max_floors: 4, year: [1960, 1998]}` in poblacion / estates_6080 / tract_9010
  -> `bloque_walkup`, before the generic `social_block` row.
- `{use: [housing], max_floors: 2, year: [2000, 2100], max_area: 120}` in tract_9010 / suburban -> `condo_house`.
- `{use: [commerce, industry], max_floors: 2, min_area: 300, max_area: 2500}` on an avenue in industrial -> `strip_commercial`.

## Limits

- Bands, not geometry: a wall is one quad per floor, so balconies, cages and the tiled roof overhang are texture.
- A condominium is one archetype per building; the gate, wall and street trees belong to the public-space layer.
- Tall `ghetto` towers (20-35 floors) work through mapped floors: the archetype range 8-20 only applies when the
  mapped data gives nothing.
- Texture check against references: mostly Mapillary dashcam frames with a very wide lens and little façade; see the
  report. `data/reference/<type>/` holds them with `index.json` (look only).
