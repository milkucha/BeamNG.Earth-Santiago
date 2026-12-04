# Knowledge-only predictions of the area's building stock (written blind, 2026-12-02)

> Note (2026-12-03): the calibration step mentioned below was tried and dropped the same day
> (`docs/decisions/011-calibration-dropped.md`). This file stays the blind record and is not to be edited with
> corrections. The cadastre it was once meant to be scored against was dropped on 3 Dec (`028`).

These are the predictions of the **open-knowledge** zone rules, written blind, from open knowledge only; nothing
restricted was read.

Sources: Spanish and English Wikipedia barrio articles (read as knowledge, not copied: CC BY-SA), OSM place names and
named residential areas (© OpenStreetMap contributors, ODbL), and general knowledge of Santiago's urban history
(the colonial grid and its 1860-1930 adobe and brick fronts; the 1930-60 chalets of Providencia and Ñuñoa; the CORVI
and CORMU estates of 1955-75; the poblaciones and erradicaciones of 1960-85; the SERVIU and developer villas of
1985-2010 in Puente Alto, La Florida and Peñalolén; the 1990-2020 tower boom in the east, then in Santiago centre,
Estación Central, Ñuñoa, Macul and La Florida).

The rules themselves: `packs/scl/zoning.yaml` `open:` (income and era per comuna) and
`packs/scl/neighbourhoods.yaml` (40 hand-drawn areas, each with an era range, floors band, materials and use mix).

## How to score

- **Unit:** building footprints of 25 m2 or more, each counted once (not floor area: a tower with 200
  flats is one building).
- **Area:** a comuna row covers the whole comuna; an area row covers its polygon in `neighbourhoods.yaml`.
- **Era:** construction year: pre-1930, 1930-59, 1960-89, 1990+.
- **Floors:** 1-2, 3-4, 5-9, 10+.
- **Material**: adobe; brick or masonry (and stone); concrete (and steel); light or other (wood, metal profiles,
  prefabricated and the rest).
- **Use**: housing; commercial (commerce, offices, hotels); industrial (industry, storage); other (education, health,
  culture, worship, sport, public, parking and the rest).
- Each row sums to 100 (%). Confidence is about the numbers, not only the order: **high** means within about 10
  points per bin, **medium** within about 15-20, **low** a guess at the order of the bins.

## Comunas

### Era (% of buildings)

| Comuna | pre-1930 | 1930-59 | 1960-89 | 1990+ | Confidence |
|---|---|---|---|---|---|
| Santiago | 40 | 30 | 15 | 15 | medium |
| Recoleta | 15 | 40 | 30 | 15 | medium |
| Quinta Normal | 10 | 45 | 30 | 15 | medium |
| Lo Prado | 1 | 12 | 67 | 20 | medium |
| Estación Central | 5 | 40 | 30 | 25 | low |
| Providencia | 10 | 45 | 22 | 23 | medium |
| Ñuñoa | 6 | 47 | 22 | 25 | medium |
| Las Condes | 1 | 9 | 50 | 40 | medium |
| La Florida | 1 | 6 | 48 | 45 | medium |
| La Reina | 1 | 18 | 55 | 26 | medium |
| Macul | 2 | 30 | 40 | 28 | low |
| Peñalolén | 1 | 4 | 45 | 50 | medium |
| Vitacura | 0 | 8 | 52 | 40 | medium |
| Puente Alto | 1 | 4 | 25 | 70 | high |

### Floors (% of buildings)

| Comuna | 1-2 | 3-4 | 5-9 | 10+ | Confidence |
|---|---|---|---|---|---|
| Santiago | 74 | 12 | 8 | 6 | medium |
| Recoleta | 88 | 7 | 2 | 3 | medium |
| Quinta Normal | 92 | 5 | 1 | 2 | high |
| Lo Prado | 93 | 6 | 0.5 | 0.5 | high |
| Estación Central | 88 | 6 | 2 | 4 | medium |
| Providencia | 62 | 12 | 11 | 15 | medium |
| Ñuñoa | 76 | 10 | 5 | 9 | medium |
| Las Condes | 80 | 6 | 6 | 8 | medium |
| La Florida | 90 | 7 | 1 | 2 | high |
| La Reina | 95 | 3 | 1 | 1 | high |
| Macul | 87 | 7 | 2 | 4 | medium |
| Peñalolén | 93 | 5 | 1 | 1 | high |
| Vitacura | 82 | 6 | 7 | 5 | medium |
| Puente Alto | 90 | 9 | 0.5 | 0.5 | high |

### Main material (% of buildings)

| Comuna | adobe | brick / masonry | concrete | light / other | Confidence |
|---|---|---|---|---|---|
| Santiago | 25 | 45 | 25 | 5 | low |
| Recoleta | 12 | 65 | 10 | 13 | low |
| Quinta Normal | 12 | 65 | 8 | 15 | low |
| Lo Prado | 2 | 63 | 5 | 30 | low |
| Estación Central | 8 | 62 | 12 | 18 | low |
| Providencia | 4 | 51 | 43 | 2 | low |
| Ñuñoa | 4 | 66 | 27 | 3 | medium |
| Las Condes | 0.5 | 62 | 30 | 7.5 | low |
| La Florida | 1 | 64 | 7 | 28 | low |
| La Reina | 1 | 72 | 10 | 17 | medium |
| Macul | 3 | 72 | 12 | 13 | medium |
| Peñalolén | 1 | 55 | 6 | 38 | low |
| Vitacura | 0 | 62 | 30 | 8 | low |
| Puente Alto | 1 | 62 | 7 | 30 | low |

### Use (% of buildings)

| Comuna | housing | commercial | industrial | other | Confidence |
|---|---|---|---|---|---|
| Santiago | 65 | 25 | 5 | 5 | medium |
| Recoleta | 80 | 13 | 4 | 3 | medium |
| Quinta Normal | 82 | 8 | 7 | 3 | medium |
| Lo Prado | 90 | 7 | 1 | 2 | high |
| Estación Central | 80 | 10 | 7 | 3 | medium |
| Providencia | 72 | 22 | 1 | 5 | medium |
| Ñuñoa | 87 | 9 | 1 | 3 | high |
| Las Condes | 87 | 9 | 0.5 | 3.5 | medium |
| La Florida | 90 | 7 | 1 | 2 | high |
| La Reina | 92 | 4 | 0.5 | 3.5 | high |
| Macul | 85 | 8 | 5 | 2 | medium |
| Peñalolén | 92 | 5 | 1 | 2 | high |
| Vitacura | 88 | 8 | 0 | 4 | medium |
| Puente Alto | 92 | 6 | 1 | 1 | high |

## Override areas (`packs/scl/neighbourhoods.yaml`)

Nine of the 40 lie mostly inside the 600 m corridor (`centro_historico`, `lastarria_forestal`,
`remodelacion_san_borja`, `paris_londres`, `republica_ejercito`, `estacion_central_torres`, `bellavista_providencia`,
`unidad_vecinal_providencia`, `el_golf`), where the corridor's own zones still decide the archetypes. Their
predictions stand all the same.

### Era (% of buildings)

| Area | Comuna | pre-1930 | 1930-59 | 1960-89 | 1990+ | Confidence |
|---|---|---|---|---|---|---|
| centro_historico | Santiago | 20 | 40 | 25 | 15 | medium |
| lastarria_forestal | Santiago | 30 | 35 | 20 | 15 | medium |
| remodelacion_san_borja | Santiago | 2 | 5 | 75 | 18 | medium |
| paris_londres | Santiago | 85 | 10 | 2 | 3 | high |
| santiago_sur_renovacion | Santiago | 35 | 20 | 10 | 35 | low |
| matta_franklin | Santiago | 50 | 30 | 10 | 10 | medium |
| remodelacion_republica | Santiago | 5 | 10 | 75 | 10 | low |
| republica_ejercito | Santiago | 50 | 20 | 10 | 20 | medium |
| yungay_brasil | Santiago | 55 | 22 | 8 | 15 | medium |
| villa_portales | Estación Central | 3 | 45 | 45 | 7 | low |
| estacion_central_torres | Estación Central | 15 | 35 | 20 | 30 | low |
| san_eugenio_industrial | Estación Central | 20 | 35 | 30 | 15 | low |
| los_nogales_chuchunco | Estación Central | 3 | 50 | 35 | 12 | medium |
| villa_francia | Estación Central | 0 | 5 | 80 | 15 | medium |
| quinta_normal_oriente | Quinta Normal | 15 | 50 | 23 | 12 | medium |
| patronato_vega | Recoleta | 45 | 30 | 15 | 10 | medium |
| bellavista_recoleta | Recoleta | 40 | 30 | 15 | 15 | medium |
| recoleta_norte | Recoleta | 2 | 25 | 55 | 18 | medium |
| bellavista_providencia | Providencia | 35 | 35 | 15 | 15 | medium |
| unidad_vecinal_providencia | Providencia | 0 | 45 | 50 | 5 | low |
| pedro_de_valdivia_norte | Providencia | 5 | 60 | 20 | 15 | medium |
| sanhattan | Providencia | 1 | 10 | 14 | 75 | medium |
| barrio_italia_providencia | Providencia | 55 | 30 | 7 | 8 | medium |
| barrio_italia_nunoa | Ñuñoa | 45 | 35 | 10 | 10 | low |
| villa_frei | Ñuñoa | 2 | 5 | 88 | 5 | high |
| villa_olimpica | Ñuñoa | 2 | 80 | 13 | 5 | low |
| conjunto_empart | Ñuñoa | 2 | 75 | 13 | 10 | low |
| villa_macul | Macul | 2 | 70 | 20 | 8 | medium |
| macul_vicuna_mackenna | Macul | 3 | 35 | 40 | 22 | low |
| lo_hermida_la_faena | Peñalolén | 0 | 2 | 58 | 40 | medium |
| penalolen_condominios | Peñalolén | 0 | 1 | 14 | 85 | medium |
| villa_la_reina | La Reina | 0 | 3 | 82 | 15 | medium |
| el_golf | Las Condes | 1 | 12 | 22 | 65 | medium |
| nueva_las_condes | Las Condes | 0 | 3 | 20 | 77 | low |
| vitacura_nueva_costanera | Vitacura | 0 | 12 | 38 | 50 | low |
| la_florida_centro | La Florida | 1 | 10 | 44 | 45 | low |
| villa_ohiggins | La Florida | 0 | 2 | 88 | 10 | medium |
| la_florida_alta | La Florida | 0 | 2 | 38 | 60 | medium |
| puente_alto_centro | Puente Alto | 15 | 30 | 30 | 25 | low |
| bajos_de_mena | Puente Alto | 0 | 0 | 15 | 85 | high |

### Floors (% of buildings)

| Area | 1-2 | 3-4 | 5-9 | 10+ | Confidence |
|---|---|---|---|---|---|
| centro_historico | 20 | 20 | 35 | 25 | medium |
| lastarria_forestal | 25 | 25 | 30 | 20 | medium |
| remodelacion_san_borja | 25 | 10 | 10 | 55 | low |
| paris_londres | 30 | 60 | 10 | 0 | medium |
| santiago_sur_renovacion | 55 | 10 | 8 | 27 | low |
| matta_franklin | 85 | 8 | 3 | 4 | medium |
| remodelacion_republica | 20 | 20 | 20 | 40 | low |
| republica_ejercito | 50 | 25 | 12 | 13 | low |
| yungay_brasil | 78 | 10 | 7 | 5 | medium |
| villa_portales | 30 | 25 | 45 | 0 | low |
| estacion_central_torres | 65 | 7 | 5 | 23 | low |
| san_eugenio_industrial | 85 | 10 | 3 | 2 | medium |
| los_nogales_chuchunco | 96 | 3 | 1 | 0 | high |
| villa_francia | 88 | 11 | 1 | 0 | medium |
| quinta_normal_oriente | 94 | 4 | 1 | 1 | high |
| patronato_vega | 75 | 18 | 5 | 2 | medium |
| bellavista_recoleta | 80 | 12 | 5 | 3 | medium |
| recoleta_norte | 92 | 7 | 1 | 0 | high |
| bellavista_providencia | 70 | 15 | 10 | 5 | medium |
| unidad_vecinal_providencia | 20 | 35 | 40 | 5 | low |
| pedro_de_valdivia_norte | 85 | 8 | 4 | 3 | medium |
| sanhattan | 20 | 10 | 15 | 55 | medium |
| barrio_italia_providencia | 92 | 5 | 2 | 1 | high |
| barrio_italia_nunoa | 88 | 6 | 3 | 3 | medium |
| villa_frei | 50 | 35 | 3 | 12 | medium |
| villa_olimpica | 30 | 40 | 25 | 5 | low |
| conjunto_empart | 25 | 65 | 8 | 2 | low |
| villa_macul | 95 | 4 | 1 | 0 | high |
| macul_vicuna_mackenna | 85 | 10 | 3 | 2 | low |
| lo_hermida_la_faena | 96 | 4 | 0 | 0 | high |
| penalolen_condominios | 96 | 3 | 1 | 0 | high |
| villa_la_reina | 97 | 3 | 0 | 0 | high |
| el_golf | 18 | 12 | 20 | 50 | medium |
| nueva_las_condes | 40 | 10 | 15 | 35 | low |
| vitacura_nueva_costanera | 55 | 20 | 20 | 5 | low |
| la_florida_centro | 82 | 8 | 3 | 7 | medium |
| villa_ohiggins | 85 | 15 | 0 | 0 | medium |
| la_florida_alta | 96 | 3 | 1 | 0 | high |
| puente_alto_centro | 88 | 9 | 2 | 1 | medium |
| bajos_de_mena | 70 | 30 | 0 | 0 | medium |

### Main material (% of buildings)

| Area | adobe | brick / masonry | concrete | light / other | Confidence |
|---|---|---|---|---|---|
| centro_historico | 8 | 22 | 68 | 2 | medium |
| lastarria_forestal | 10 | 35 | 53 | 2 | low |
| remodelacion_san_borja | 0 | 15 | 83 | 2 | medium |
| paris_londres | 5 | 70 | 25 | 0 | low |
| santiago_sur_renovacion | 20 | 37 | 40 | 3 | low |
| matta_franklin | 35 | 52 | 8 | 5 | low |
| remodelacion_republica | 0 | 20 | 78 | 2 | low |
| republica_ejercito | 25 | 45 | 28 | 2 | low |
| yungay_brasil | 40 | 45 | 12 | 3 | medium |
| villa_portales | 0 | 25 | 70 | 5 | low |
| estacion_central_torres | 15 | 45 | 35 | 5 | low |
| san_eugenio_industrial | 8 | 40 | 22 | 30 | low |
| los_nogales_chuchunco | 8 | 62 | 5 | 25 | low |
| villa_francia | 1 | 62 | 12 | 25 | low |
| quinta_normal_oriente | 18 | 65 | 5 | 12 | low |
| patronato_vega | 35 | 45 | 15 | 5 | low |
| bellavista_recoleta | 30 | 52 | 15 | 3 | low |
| recoleta_norte | 3 | 67 | 8 | 22 | low |
| bellavista_providencia | 22 | 52 | 24 | 2 | low |
| unidad_vecinal_providencia | 0 | 30 | 68 | 2 | low |
| pedro_de_valdivia_norte | 3 | 72 | 23 | 2 | medium |
| sanhattan | 0 | 10 | 88 | 2 | medium |
| barrio_italia_providencia | 40 | 50 | 7 | 3 | low |
| barrio_italia_nunoa | 35 | 52 | 10 | 3 | low |
| villa_frei | 0 | 45 | 53 | 2 | medium |
| villa_olimpica | 0 | 40 | 58 | 2 | low |
| conjunto_empart | 0 | 70 | 28 | 2 | low |
| villa_macul | 1 | 85 | 8 | 6 | medium |
| macul_vicuna_mackenna | 2 | 35 | 30 | 33 | low |
| lo_hermida_la_faena | 0 | 52 | 3 | 45 | low |
| penalolen_condominios | 0 | 62 | 8 | 30 | low |
| villa_la_reina | 0 | 78 | 5 | 17 | medium |
| el_golf | 0 | 18 | 80 | 2 | medium |
| nueva_las_condes | 0 | 35 | 62 | 3 | low |
| vitacura_nueva_costanera | 0 | 45 | 52 | 3 | low |
| la_florida_centro | 1 | 58 | 25 | 16 | low |
| villa_ohiggins | 0 | 70 | 15 | 15 | low |
| la_florida_alta | 0 | 66 | 6 | 28 | low |
| puente_alto_centro | 12 | 66 | 12 | 10 | low |
| bajos_de_mena | 0 | 55 | 15 | 30 | low |

### Use (% of buildings)

| Area | housing | commercial | industrial | other | Confidence |
|---|---|---|---|---|---|
| centro_historico | 15 | 70 | 0 | 15 | medium |
| lastarria_forestal | 55 | 30 | 0 | 15 | medium |
| remodelacion_san_borja | 60 | 10 | 0 | 30 | low |
| paris_londres | 20 | 70 | 0 | 10 | low |
| santiago_sur_renovacion | 70 | 20 | 5 | 5 | medium |
| matta_franklin | 65 | 18 | 14 | 3 | medium |
| remodelacion_republica | 80 | 10 | 0 | 10 | low |
| republica_ejercito | 40 | 20 | 2 | 38 | low |
| yungay_brasil | 72 | 18 | 5 | 5 | medium |
| villa_portales | 85 | 5 | 0 | 10 | medium |
| estacion_central_torres | 70 | 22 | 5 | 3 | medium |
| san_eugenio_industrial | 40 | 10 | 45 | 5 | low |
| los_nogales_chuchunco | 88 | 7 | 3 | 2 | high |
| villa_francia | 92 | 5 | 1 | 2 | high |
| quinta_normal_oriente | 80 | 8 | 9 | 3 | medium |
| patronato_vega | 25 | 65 | 5 | 5 | medium |
| bellavista_recoleta | 55 | 35 | 2 | 8 | medium |
| recoleta_norte | 88 | 7 | 3 | 2 | high |
| bellavista_providencia | 50 | 40 | 0 | 10 | medium |
| unidad_vecinal_providencia | 85 | 5 | 0 | 10 | medium |
| pedro_de_valdivia_norte | 85 | 5 | 0 | 10 | medium |
| sanhattan | 25 | 70 | 0 | 5 | medium |
| barrio_italia_providencia | 50 | 45 | 3 | 2 | medium |
| barrio_italia_nunoa | 65 | 30 | 3 | 2 | low |
| villa_frei | 92 | 5 | 0 | 3 | high |
| villa_olimpica | 90 | 5 | 0 | 5 | medium |
| conjunto_empart | 92 | 5 | 0 | 3 | medium |
| villa_macul | 93 | 5 | 0 | 2 | high |
| macul_vicuna_mackenna | 40 | 20 | 35 | 5 | low |
| lo_hermida_la_faena | 93 | 5 | 1 | 1 | high |
| penalolen_condominios | 96 | 2 | 0 | 2 | high |
| villa_la_reina | 94 | 4 | 0 | 2 | high |
| el_golf | 35 | 60 | 0 | 5 | medium |
| nueva_las_condes | 45 | 45 | 0 | 10 | low |
| vitacura_nueva_costanera | 55 | 40 | 0 | 5 | low |
| la_florida_centro | 75 | 20 | 3 | 2 | medium |
| villa_ohiggins | 93 | 5 | 0 | 2 | high |
| la_florida_alta | 96 | 2 | 0 | 2 | high |
| puente_alto_centro | 65 | 30 | 2 | 3 | medium |
| bajos_de_mena | 96 | 3 | 0 | 1 | high |

## Where these are least sure

- **Material** is the weakest dimension everywhere: how self-built and mixed houses (brick, wood, or
  "light") are classed and how much 1990-2010 social housing is reinforced masonry against concrete is not something open sources
  say. The light share in Lo Prado, Peñalolén, La Florida and Puente Alto could be off by 15-20 points either way.
- **Adobe in the old centre**: many adobe fronts are brick-faced or were rebuilt; the
  pre-1930 and adobe bins of Yungay, Matta, Barrio Italia and Patronato carry that risk.
- **Outlines** of Villa Olímpica, Remodelación República, Unidad Vecinal Providencia and the Macul industrial strip
  are drawn from memory, not from an OSM polygon; the Peñalolén and La Florida condominium areas are broad.
- **Mixed renewal areas** (`santiago_sur_renovacion`, `estacion_central_torres`, `la_florida_centro`): the share of
  towers by count depends on how many old houses are left between them.
- **Comuna era medians** are guesses within about 10-15 years; Estación Central and Macul are the least sure.

## Pudahuel, the 15th comuna (written blind, 2026-12-03)

Written before any Pudahuel footprint was classified, typed into a zone or drawn, and before any Open Buildings height of
it was read. What was looked at: the OSM boundary of the comuna (admin_level 8, relation 168269: about 198 km2, from
-70.955 to -70.731 longitude), its OSM place names and the outline of the airport patch (`area_landmark_only.json`), as
inputs; general knowledge of Pudahuel's history (a rural comuna of haciendas and chacras until the 1960s; the
poblaciones and erradicaciones of the 1960s-80s along Avenida San Pablo and Teniente Cruz; the SERVIU villas of the
1990s in Pudahuel Sur; Ciudad de los Valles, a master-planned town on Ruta 68 from about 2001; the airport since 1967;
the logistics and industrial parks along Vespucio and Ruta 68; farmland and sheds in the west). No restricted source and no classifier output was read. Same unit, bins and confidence as above.

The urban part is small: the OSM place names put the old poblaciones and the villas of Pudahuel Sur in a pocket of
about 3 km by 4.5 km at the comuna's east edge (-70.77 to -70.73, -33.43 to -33.47), Ciudad de los Valles about 11 km
further west (-70.85, -33.46), and the rest of the comuna is farmland, rural houses, sheds and the airport. So the
comuna row below is a mix of three populations, and what the classifier draws there depends more on the sparse cells
than on any other comuna's did.

Rules written from this (`packs/scl/zoning.yaml` `open:`): `income: 4.0`, `era: 1988`. Reason: 1960s-80s poblaciones and
1990s SERVIU villas in the east pocket, Ciudad de los Valles since 2001, sheds and rural houses between; the era is a
footprint-weighted median, so the younger Ciudad de los Valles and the industrial sheds pull it above Lo Prado's 1968;
income is 4.0, a little better than Lo Prado's 4.2 because of Ciudad de los Valles and the logistics employment, and a
little worse than Quinta Normal's 3.7.

### Pudahuel (% of buildings)

| Dimension | Prediction | Confidence |
|---|---|---|
| Era pre-1930 / 1930-59 / 1960-89 / 1990+ | 1 / 4 / 42 / 53 | low |
| Floors 1-2 / 3-4 / 5-9 / 10+ | 93 / 6 / 0.7 / 0.3 | medium |
| Material adobe / brick-masonry / concrete / light-other | 2 / 56 / 8 / 34 | low |
| Use housing / commercial / industrial / other | 82 / 6 / 9 / 3 | low |

What the classifier should draw (archetype shares of the comuna's footprints of 25 m2 or more, a guess to within
about 10 points; the loose items are the sheds and rural buildings): poblacion_house 38, condo_house 18,
suburban_house 14, casa_50s 6, commercial_low 8, galpon 6 (sheds and the airport's big low buildings), bloque_walkup 4,
other 6. No tower archetype above 1 %. The cells should be mostly `poblacion` and `tract_9010` in the east pocket and
at Ciudad de los Valles, `industrial` where the big sheds and the airport are, and no zone (the rules' default) where a
cell has fewer than 6 buildings, which most of the western half will.

### Override areas to draw (`packs/scl/neighbourhoods.yaml`)

| Area | Comuna | Type | pre-1930 / 1930-59 / 1960-89 / 1990+ | Floors 1-2 / 3-4 / 5-9 / 10+ | adobe / brick / concrete / light | housing / commercial / industrial / other | Confidence |
|---|---|---|---|---|---|---|---|
| ciudad_de_los_valles | Pudahuel | tract_9010 | 0 / 0 / 0 / 100 | 90 / 9 / 1 / 0 | 0 / 60 / 10 / 30 | 93 / 4 / 0 / 3 | low (era high) |
| pudahuel_poblaciones | Pudahuel | poblacion | 0 / 3 / 72 / 25 | 90 / 9 / 1 / 0 | 3 / 50 / 4 / 43 | 90 / 7 / 1 / 2 | low |
| pudahuel_sur_villas | Pudahuel | tract_9010 | 0 / 1 / 14 / 85 | 80 / 19 / 1 / 0 | 0 / 60 / 10 / 30 | 94 / 4 / 0 / 2 | low |

Not drawn: the industrial parks (Lo Boza, Ojos del Salado, Aeropuerto, Vespucio Oeste, El Pórtico) lie almost wholly in
Renca and Quilicura; the sliver in Pudahuel is already big low sheds, which the open cells type `industrial` by
themselves. The airport is a landmark patch already (`025`), and its non-landmark buildings should fall to the sparse
cells or `industrial`. No area is drawn for the farmland: nothing the cells cannot see.

### Where these are least sure
- The share of rural and shed buildings in the footprints: if Overture maps many sheds and farm buildings, the housing
  share, the light-material share and the `galpon` and `commercial_low` shares move by 10-15 points.
- Material (light against brick) in the poblaciones, as for Lo Prado and Peñalolén.
- Whether the 3-5 storey social blocks of Pudahuel Sur (the OSM places "Condominio Las Torres" and "Condominio Edificios
  Real Audiencia", next to the Lo Prado border) are a visible share of the footprints; they are put at 4 % `bloque_walkup`.
