# Knowledge-only predictions of the 28 Wikipedia-sourced areas (no Wikipedia, written blind, 2026-12-02)

A controlled test. The same 28 override areas that `knowledge_predictions.md` (commit d63216b) predicted with
Wikipedia barrio articles, predicted again from the model's own knowledge only: no web pages, and without reading
the areas' fields in `neighbourhoods.yaml` (only name, comuna and outline) or the earlier rows. Nothing restricted was read. The model's knowledge was
itself partly learned from Wikipedia in training, so this compares reading the article now with remembering it.

Bins, unit and confidence scale: as in `knowledge_predictions.md`, "How to score". There is no comuna section.

## Override areas (`packs/scl/neighbourhoods.yaml`)

### Era (% of buildings)

| Area | Comuna | pre-1930 | 1930-59 | 1960-89 | 1990+ | Confidence |
|---|---|---|---|---|---|---|
| lastarria_forestal | Santiago | 25 | 35 | 20 | 20 | low |
| remodelacion_san_borja | Santiago | 15 | 15 | 40 | 30 | medium |
| paris_londres | Santiago | 40 | 50 | 5 | 5 | medium |
| matta_franklin | Santiago | 40 | 25 | 15 | 20 | medium |
| remodelacion_republica | Santiago | 15 | 20 | 45 | 20 | low |
| republica_ejercito | Santiago | 40 | 25 | 10 | 25 | medium |
| yungay_brasil | Santiago | 45 | 20 | 10 | 25 | medium |
| villa_portales | Estación Central | 5 | 10 | 70 | 15 | medium |
| san_eugenio_industrial | Estación Central | 20 | 35 | 25 | 20 | low |
| los_nogales_chuchunco | Estación Central | 5 | 40 | 35 | 20 | low |
| quinta_normal_oriente | Quinta Normal | 30 | 35 | 15 | 20 | low |
| patronato_vega | Recoleta | 40 | 25 | 20 | 15 | medium |
| bellavista_recoleta | Recoleta | 40 | 25 | 15 | 20 | low |
| bellavista_providencia | Providencia | 25 | 30 | 20 | 25 | low |
| unidad_vecinal_providencia | Providencia | 5 | 20 | 50 | 25 | medium |
| pedro_de_valdivia_norte | Providencia | 5 | 50 | 20 | 25 | medium |
| sanhattan | Providencia | 5 | 20 | 25 | 50 | low |
| barrio_italia_providencia | Providencia | 30 | 45 | 10 | 15 | medium |
| barrio_italia_nunoa | Ñuñoa | 15 | 45 | 15 | 25 | low |
| villa_frei | Ñuñoa | 2 | 8 | 70 | 20 | medium |
| villa_olimpica | Ñuñoa | 2 | 10 | 55 | 33 | medium |
| conjunto_empart | Ñuñoa | 5 | 30 | 35 | 30 | low |
| lo_hermida_la_faena | Peñalolén | 0 | 2 | 55 | 43 | medium |
| villa_la_reina | La Reina | 0 | 3 | 70 | 27 | medium |
| el_golf | Las Condes | 0 | 15 | 20 | 65 | medium |
| nueva_las_condes | Las Condes | 0 | 5 | 25 | 70 | medium |
| villa_ohiggins | La Florida | 0 | 5 | 70 | 25 | medium |
| bajos_de_mena | Puente Alto | 0 | 0 | 5 | 95 | high |

### Floors (% of buildings)

| Area | 1-2 | 3-4 | 5-9 | 10+ | Confidence |
|---|---|---|---|---|---|
| lastarria_forestal | 25 | 25 | 30 | 20 | medium |
| remodelacion_san_borja | 25 | 15 | 20 | 40 | low |
| paris_londres | 20 | 60 | 20 | 0 | medium |
| matta_franklin | 80 | 8 | 4 | 8 | medium |
| remodelacion_republica | 35 | 20 | 20 | 25 | low |
| republica_ejercito | 50 | 20 | 10 | 20 | low |
| yungay_brasil | 70 | 10 | 5 | 15 | medium |
| villa_portales | 35 | 45 | 15 | 5 | low |
| san_eugenio_industrial | 90 | 5 | 3 | 2 | medium |
| los_nogales_chuchunco | 90 | 5 | 2 | 3 | high |
| quinta_normal_oriente | 88 | 6 | 3 | 3 | high |
| patronato_vega | 80 | 15 | 4 | 1 | medium |
| bellavista_recoleta | 70 | 20 | 7 | 3 | medium |
| bellavista_providencia | 45 | 20 | 20 | 15 | low |
| unidad_vecinal_providencia | 30 | 30 | 15 | 25 | low |
| pedro_de_valdivia_norte | 75 | 10 | 10 | 5 | medium |
| sanhattan | 30 | 15 | 15 | 40 | low |
| barrio_italia_providencia | 80 | 8 | 8 | 4 | medium |
| barrio_italia_nunoa | 75 | 8 | 7 | 10 | medium |
| villa_frei | 45 | 35 | 5 | 15 | low |
| villa_olimpica | 35 | 35 | 12 | 18 | low |
| conjunto_empart | 55 | 20 | 10 | 15 | low |
| lo_hermida_la_faena | 95 | 4 | 1 | 0 | high |
| villa_la_reina | 95 | 4 | 1 | 0 | high |
| el_golf | 25 | 10 | 20 | 45 | low |
| nueva_las_condes | 40 | 10 | 15 | 35 | low |
| villa_ohiggins | 80 | 18 | 2 | 0 | medium |
| bajos_de_mena | 70 | 30 | 0 | 0 | medium |

### Main material (% of buildings)

| Area | adobe | brick / masonry | concrete | light / other | Confidence |
|---|---|---|---|---|---|
| lastarria_forestal | 10 | 25 | 60 | 5 | medium |
| remodelacion_san_borja | 5 | 20 | 70 | 5 | medium |
| paris_londres | 5 | 45 | 50 | 0 | low |
| matta_franklin | 30 | 40 | 15 | 15 | low |
| remodelacion_republica | 10 | 30 | 55 | 5 | low |
| republica_ejercito | 20 | 35 | 40 | 5 | low |
| yungay_brasil | 35 | 35 | 20 | 10 | low |
| villa_portales | 2 | 30 | 60 | 8 | low |
| san_eugenio_industrial | 15 | 35 | 15 | 35 | low |
| los_nogales_chuchunco | 10 | 50 | 15 | 25 | low |
| quinta_normal_oriente | 30 | 40 | 10 | 20 | low |
| patronato_vega | 25 | 45 | 20 | 10 | low |
| bellavista_recoleta | 25 | 40 | 25 | 10 | low |
| bellavista_providencia | 10 | 35 | 50 | 5 | low |
| unidad_vecinal_providencia | 2 | 20 | 75 | 3 | medium |
| pedro_de_valdivia_norte | 2 | 50 | 40 | 8 | low |
| sanhattan | 2 | 15 | 80 | 3 | medium |
| barrio_italia_providencia | 25 | 50 | 20 | 5 | low |
| barrio_italia_nunoa | 15 | 50 | 30 | 5 | low |
| villa_frei | 1 | 40 | 50 | 9 | low |
| villa_olimpica | 2 | 30 | 60 | 8 | low |
| conjunto_empart | 5 | 45 | 45 | 5 | low |
| lo_hermida_la_faena | 1 | 45 | 10 | 44 | low |
| villa_la_reina | 1 | 60 | 10 | 29 | low |
| el_golf | 0 | 10 | 87 | 3 | medium |
| nueva_las_condes | 0 | 20 | 75 | 5 | low |
| villa_ohiggins | 1 | 55 | 20 | 24 | low |
| bajos_de_mena | 0 | 55 | 20 | 25 | low |

### Use (% of buildings)

| Area | housing | commercial | industrial | other | Confidence |
|---|---|---|---|---|---|
| lastarria_forestal | 50 | 30 | 0 | 20 | low |
| remodelacion_san_borja | 55 | 15 | 0 | 30 | low |
| paris_londres | 30 | 50 | 0 | 20 | low |
| matta_franklin | 70 | 15 | 10 | 5 | medium |
| remodelacion_republica | 60 | 10 | 0 | 30 | low |
| republica_ejercito | 50 | 15 | 2 | 33 | low |
| yungay_brasil | 70 | 15 | 5 | 10 | medium |
| villa_portales | 70 | 10 | 5 | 15 | low |
| san_eugenio_industrial | 50 | 10 | 30 | 10 | low |
| los_nogales_chuchunco | 80 | 8 | 7 | 5 | medium |
| quinta_normal_oriente | 75 | 10 | 8 | 7 | medium |
| patronato_vega | 30 | 55 | 10 | 5 | low |
| bellavista_recoleta | 55 | 30 | 2 | 13 | low |
| bellavista_providencia | 60 | 25 | 0 | 15 | low |
| unidad_vecinal_providencia | 75 | 10 | 0 | 15 | medium |
| pedro_de_valdivia_norte | 85 | 5 | 0 | 10 | medium |
| sanhattan | 35 | 55 | 0 | 10 | low |
| barrio_italia_providencia | 55 | 35 | 3 | 7 | low |
| barrio_italia_nunoa | 70 | 20 | 3 | 7 | medium |
| villa_frei | 85 | 7 | 0 | 8 | low |
| villa_olimpica | 80 | 8 | 0 | 12 | low |
| conjunto_empart | 82 | 8 | 2 | 8 | low |
| lo_hermida_la_faena | 90 | 5 | 1 | 4 | medium |
| villa_la_reina | 90 | 5 | 0 | 5 | medium |
| el_golf | 40 | 50 | 0 | 10 | low |
| nueva_las_condes | 50 | 40 | 0 | 10 | low |
| villa_ohiggins | 90 | 5 | 1 | 4 | medium |
| bajos_de_mena | 93 | 3 | 1 | 3 | high |

## Where these are least sure

Material splits everywhere (how mixed brick and concrete houses are classed is not common knowledge),
and the large polygons around the CORMU and EMPART estates, where the estate is a minority of the footprints.
