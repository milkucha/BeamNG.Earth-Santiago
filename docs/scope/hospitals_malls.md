# Hospitals and malls: research brief for the modeler

Research only, no code. Footprints and ids come from MAIN `data/area/buildings/buildings.parquet` (OSM + Overture, ODbL; areas in EPSG:32719) and the cached Overpass files.
Descriptions are words from open knowledge (Wikipedia pages hold almost no appearance text; Commons has the photos). **Confidence is low where marked `?`: the modeler must look at 6+ Commons/Mapillary references per item (look-only) before drawing.** Hospital campuses are not named in OSM at building level: ids below were matched by name where present, otherwise by location (marked `loc`).
Id form: `w`=OSM way, `r`=OSM relation. Several campuses have footprints that exist only in Overture (no OSM id): the modeler finds them with `tools/landmark_live.py`.

## 1. Hospitals and clinics

Today for all of them: BNE draws the OSM footprint as a generic extruded building (height from `building:levels` if tagged, else a default); our archetype layer has **no hospital or institutional archetype** (21 archetypes, none fit; `neighbourhoods.yaml` only mentions Posta Central as an edge use). No hospital has a landmark file. So today every hospital is a plain box or a residential-looking block with window bands.

| # | Name (comuna) | OSM ids (area m²) | Era / look (words) | Recognisable features | Pri |
|---|---|---|---|---|---|
| 1 | Hospital del Salvador (Providencia, Av. Salvador) | Atención Cerrada w894368585 (18 497, 4 lv); r12142013 (7 142); Atención Abierta w1498336017 (4 517, 4 lv); r11129153 (5 347); r11129154 (4 179); Edificio Sur w1074579647 (1 761); +10 more small. Campus total ~38 000 m² (loc; the INGER geriatric institute w894368584 4 079 and Clínica RedSalud Providencia w570566109 2 864 share the block) | Public hospital from 1920s-30s pavilions; the big Atención Cerrada block is a recent wide low slab with long ribbon windows, pale render, a lot of service additions? | Very large footprint on a park-like campus, many mid-rise pavilions linked by corridors; next to Metro Salvador | A |
| 2 | Hospital de Urgencia Asistencia Pública, "Posta Central" (Santiago, Portugal / Curicó) | Torre Valech w545973432 (4 653, 6 lv); w647931228 (1 663, 8 lv); Ex Posta Central w545973430 (2 733, 2 lv). Cluster 6 300 m² (Wikipedia coords -33.4439,-70.6381 match) | On this site since 1967, concrete institutional blocks, white/grey render, repeated window strips, ambulance bays at ground; Torre Valech is the newer taller block? | Ambulance canopy and entrance on Portugal, the tower beside the old low block; sits next to GAM and the Bellas Artes area | A |
| 3 | Hospital Clínico Universidad Católica (Santiago, Marcoleta) | r15834505 (4 526); Centro de Especialidades Médicas w983717884 (6 245, 2 lv); Centro Médico Santa Lucía w1168166262 (1 736). Cluster 15 200 m² | Begun 1937, opened 1940-43 as a Catholic hospital (Wikipedia); a 1930s-40s institutional main block with later extensions; Christus partner since 2013? | Tall old main block on Marcoleta facing the Alameda area, the chapel; reads as "old stone-coloured hospital" next to the university | A |
| 4 | Hospital San Juan de Dios (Santiago, Huérfanos 3255, near Matucana) | Ex Posta 3 w901195397 (2 042, 4 lv); CDT Armas Cruz w91610747 (3 813, 3 lv); w91611902 (2 241). Cluster 6 000+ (loc; the historic main ranges may be Overture-only) | One of the oldest hospitals in Chile (site since 1800s); an old long pavilion range with a historic façade and gardens, plus modern CDT block? | Long old pavilion with arcade and a central pediment? (verify); heritage character | A |
| 5 | Hospital Militar de Santiago (La Reina, Larraín) | w159269574 (14 504); amphitheatre w159269572 (2 679, 3 lv). Site 9.9 ha, 85 000 m² built (Wikipedia) | Opened 2009; three buildings: A outpatient + surgery, B inpatient, C teaching; glass and panel, seismic isolators (A), large windows to the Andes (B) | Wide modern glass-and-panel volume, helipad, big forecourt; the one modern "campus" icon on the east side | A |
| 6 | Complejo Hospitalario Sótero del Río (Puente Alto, Concha y Toro 3459) | Edificio Maternidad w278844410 (6 692); w278875390 (5 036); w107309704 (2 497); Sala Cuna w278844029 (1 580); Salud Mental w278875386. Cluster 15 800 m². Coords -33.57694,-70.57917 | 1938 sanatorium (El Peral, five storeys with wide terraces, 300 beds), grown by pavilions, 25 pavilions and 4 blocks (Wikipedia); a new hospital is planned across the road for ~2027 | The original five-storey terraced sanatorium block; the largest public hospital in the area | A |
| 7 | Clínica Alemana de Santiago (Vitacura, Av. Vitacura 5951) | w142782852 (5 361, 6 lv); tower w236405857 (2 781, 16 lv); Maternidad w234476578 (3 467, 6 lv); w195838457. Cluster 12 300 m² | Private clinic from 1980s, grown into a block of white/light glazed towers joined by bridges | A tall slender tower (16 lv) plus a wide 6-lv podium; bridges | A |
| 8 | Clínica Las Condes (Las Condes, Lo Fontecilla 441 / Estoril) | Edificio A w446606622 (6 843); w446606633 (1 842); w615261531 (1 588, 10 lv); w615261530 (1 535, 10 lv); Edificio G w172159425 (1 258). Cluster ~13 000 m² (Wikipedia coords -33.3844,-70.5308) | Opened 1982, designed by a US hospital-design firm (Wikipedia); a complex of tower blocks on a slope with glazed lobbies | Several 10-storey towers around a wide forecourt; the big private campus in the foothills | A |
| 9 | Clínica Santa María (Providencia, Av. Santa María 0500) | w447567246 (1 798, one of a block); new campus Clínica Santa María Vitacura w1166247035 (797, loc) | Private clinic since 1960s; a tall block over a podium beside the Mapocho? | Tower with the clinic name sign facing the Mapocho river road | A |
| 10 | Hospital Luis Calvo Mackenna (Providencia, Antonio Varas) | Edificio A w197842279 (2 394); Edificio B w1245685309 (2 395); Edificio C w807000687 (4 013), and r8421098 (10 lv) (inferred from location, not tagged) | Paediatric hospital, old pavilions plus a 10-storey block | Tall block among low pavilions | B |
| 11 | Hospital del Trabajador / ACHS (Providencia, Ramón Carnicer 185) | w683410503 (6 498, 5 lv); w683410501 (3 977, 7 lv); w447751131 (6 lv); w712431803 (6 lv). Cluster 12 400 m² | Mutual-insurer hospital; modern glazed and panel mid-rises | Four connected 5-7 storey blocks, the ACHS sign | B |
| 12 | Hospital de La Florida Dra. Eloísa Díaz (La Florida, Froilán Roa) | w887876755 (12 127, 6 lv) (loc) | Public hospital of the 2000s; a wide 6-lv block, light panels and ribbon windows | One large single footprint | B |
| 13 | Clínica Dávila (Recoleta, Av. Recoleta 464) | Overture-only and unnamed (loc): r3935567 (6 112); w944469038 (4 348); w295912187 (3 044); w295912182 (2 594); w295912192 (2 354); about 20 000 m² | Private clinic of the 1930s grown into a block of towers and a car park (w1114741895 3 298 is a parking) | Tower with blue/white sign; the car park block | B |
| 14 | Clínica Indisa (Providencia, Santa María 1810) | w291272212 (5 734) (loc); Centro Médico Los Españoles w447571189 (927); dialysis w1175343343 (375) | Private clinic, mid-rise | Wide block with a glazed entrance | B |
| 15 | Hospital Clínico San Borja Arriarán (Santiago, Santa Rosa 1234) | Overture-only (loc): 4 721 at (-33.4568,-70.6464) and neighbours | Old public hospital grown over a century; low pavilions and a tall block | Main block facing Santa Rosa | B |
| 16 | Clínica Universidad de los Andes (Las Condes, Av. Plaza 2501) | w340680973 (6 183); w340680976; Edificio O w583374419. Cluster 8 200 m² | Opened ~2010; modern glass and panel campus | Big modern block with a glazed atrium | B |
| 17 | Instituto Nacional del Cáncer (Recoleta, Zañartu) | Edificio B w604058751 (8 lv); w744796229 (1 647) | Public institute, mid-rise blocks | none specific | C |
| 18 | Hospital Luis Tisné (Peñalolén, Tobalaba) | r18098459 (3 224) (loc) | 1990s public hospital | none | C |
| 19 | Hospital Félix Bulnes (Quinta Normal) | Overture-only (loc): 4 673 at (-33.443,-70.7033) + 5 others | Public hospital | none | C |
| 20 | Centro de Referencia de Salud Cordillera Oriente (Peñalolén) | w617900639 (3 021); w617900636 (2 268); w617900640; w617900637. 8 100 m² | Public CRS, low modern blocks | none | C |
| 21 | Hospital Clínico IST / ACHS Santiago | w1024339084 (664, 6 lv, height 20 m) | Small mid-rise clinic | none | C |
| 22 | Centro Médico UC San Joaquín (Macul) | w157755853 (5 605) | Modern UC outpatient block | none | C |
| 23 | Clínica MEDS (Las Condes) | w609313393 (3 873, 2 lv) | Low private clinic | none | C |
| 24 | Clínica RedSalud Providencia | w570566109 (2 864) | Private clinic | none | C |
| 25 | Instituto Traumatológico (Santiago, Dr. Gebauer) | r15576168 (2 006) | Public institute | none | C |
| 26 | Hospital Psiquiátrico El Peral (Puente Alto) | w223902926 (OSM node, Wikidata Q16576036) | Old sanatorium pavilions | none | C |

Unidentified hospital-class clusters (name them before modelling): 14 287 m² at (-33.4606,-70.6414) Santiago (has "Pabellón Valentín Errázuriz" w649332254); 8 609 m² at (-33.4569,-70.6995) Estación Central (r8415202, w222919685 8 034); 4 009 m² at (-33.4187,-70.6048) Providencia; the 7 436 m² cluster at (-33.4298,-70.6144) Providencia has pavilion names (Hospitalización, Imagenología, Neuropsiquiatría: a neuropsychiatry institute). Not located in the data: Hospital Dipreca, Hospital FACH, Hospital de Carabineros, Clínica Bupa Santiago, Clínica Bicentenario, Clínica Tabancura (only the Edificio Médico Tabancura w452769739, 1 095, 5 lv, is tagged). Outside the area, skip: Roberto del Río, Hospital Clínico U. de Chile, San José, Barros Luco, Padre Hurtado.

Count: 26 listed (9 A, 7 B, 10 C); OSM-tagged hospital-class buildings of at least 600 m² in the area: 444 (mostly CESFAM, small clinics).

### Proposal: kit plus custom
- **Shared hospital kit** (like `lm_ml_a`): bands for a ribbon-window pavilion, a punched-window ward block, a glazed lobby with an ambulance canopy, a blank service wall, a rooftop plant and helipad piece, a bridge between blocks, a car-park deck (the mall one works), and a sign board. It should hold three or four wall families (pale render, grey panel, brick, white tower glass) so it does not repeat the mall mistake (section 2).
- **Custom landmarks** only for the A list that has a unique silhouette: Salvador (campus layout), Posta Central (Torre Valech + canopy), HCUC (old main block), San Juan de Dios (historic range), Hospital Militar (modern glass campus), Clínica Alemana (slim tower + podium), Clínica Las Condes (tower group), Sótero del Río (terraced sanatorium). Clínica Santa María: kit variant with its tower.
- B and C: kit only, one variant per campus (colour, floors, sign), placed on the real footprints. For campuses made of several footprints (Salvador, Sótero, HCUC), draw the largest 1-3 and let the rest take the kit.
- Build the kit before any custom model, so the C list is done at the same time as the first A models.

## 2. Malls

All 13 share `lm_ml_a` (17 landmark files; footprints in the yamls). Reasons they look generic, from `packs/scl/landmarks/*.yaml` and `packs/scl/code/bands/ml_malls.py`:
1. Every mall is the **same recipe**: `shell` ground 6 m (`ml_wall_lo`) + `shell` upper (`ml_wall_hi`, 4×2 m panels) + one `stage` atrium (`ml_mall_atrium`) + a `slab` canopy at 4.6 m + a name `decal`. The only inputs that change are height (14-22 m), a wall tint and the atrium position.
2. The shell is the footprint extruded: a **flat roof**, no setbacks, no volume change, no corner towers, no curved or angled walls (Apumanque is a different shape on the ground but is drawn as a box).
3. **One façade language** (a grey/blank composite panel). Real malls differ by colour, glazing, cladding and entrances; only 3 bands differ (`ml_brick` for Apumanque, `ml_green_wall` for Egaña, `ml_mall_shops` for Mall del Centro).
4. **One entrance** per mall, same width/canopy. No second entrances, no porte-cochère, no boulevards, no terraces.
5. Anchor blocks (`ml_anchor`) exist only on 4 files and are identical ribbed boxes.
6. Names are a stroke font on a sign board, the same size on all; no brand colour on the building apart from Florida Center's blue trim.
7. Roofs: only two have a `vault`; none have rooftop plant, skylight rows or the car-park deck except in 3 files.

| Mall (comuna, year) | Footprint m² | What is different in reality (words) | Today | Verdict |
|---|---|---|---|---|
| Apumanque (Las Condes, 1981) | 15 720 | Brutalist/organic: stepped terraces of brown-red brick and concrete, with large planters and ramps; a **hill-like ziggurat, not a box**; an open central void; the green terraces cascade down; entrances on several levels | Box, brown brick band, one atrium | **Own model** |
| Parque Arauco (Las Condes, 1982) | 67 087 (+east 18 240, car park 5 083) | Long, low, pale-panel mall along Kennedy, a glazed boulevard "Paseo" with a vault, department stores at the ends, outdoor boulevard (Boulevard) with trees to the east; a big sign tower | Box + glass vault + anchors | **Own model** (A) |
| Alto Las Condes (Las Condes, 1993) | 65 834 | Sand-coloured block, tall glazed entrance on Kennedy, long glazed gallery vault, interior sloping | Box + atrium + vault | Own model (B) or strong variant |
| Costanera Center mall (Providencia, 2012) | 27 496 | Grey aluminium panel podium, six levels, dark glass ribbons, dark canopy | Already its own body (`costanera_mall`) | Keep; refine only |
| Mall Plaza Egaña (La Reina, 2013) | 23 363 | Large green wall over a dark glazed entrance; towers (not drawn) | Kit + green wall band | Variant (green wall + towers) |
| Mall Plaza Los Dominicos (Las Condes, 2015) | 33 370 | Modern white block, wide glazed atrium, skylight over the main street, landscaped roof terraces | Kit | Variant (white, big glass, skylights) |
| Mall Plaza Vespucio (La Florida, 1990) | 68 485 | Huge low mall, panels, skylight, car-park decks on the roof | Kit + roof deck | Variant |
| Florida Center (La Florida, 2003) | 59 789 | White box with blue trim, tall glazed entrance, roof car decks | Kit + blue trim + deck | Variant (blue roof edge, deck) |
| Mall Plaza Tobalaba (Puente Alto, 2005) | 57 551 | Big light box, glazed entrance, roof decks | Kit | Variant |
| Mall Plaza Alameda (Estación Central, 2008) | 18 320 | Beige box, glazed entrance on the Alameda, department store | Kit | Variant |
| Arauco Estación (Estación Central, 2008) | 17 830 (+paseo 7 515) | Long grey block, roof car decks, entrance on the Alameda | Kit + deck | Variant |
| Paseo Quilín (Macul/Peñalolén, 2012) | 23 319 | Light grey box, glazed entrance | Kit | Variant |
| Mall del Centro / Vivo El Centro (Santiago, 2005) | 5 562 | Urban block, shops at street level, warm render | Kit + shops band | Variant |
| Portal La Reina (La Reina) | 18 472 (+park 8 047) | Low strip, Jumbo hypermarket block, porch | Kit | Variant |

Note: era, colours and features above come from memory and the yaml comments, not photos; the Apumanque description is the one the user stated and is the most important to verify with references. Apumanque has the most different volume; Parque Arauco and Alto Las Condes are the two with famous interior/outdoor "streets" that read from outside.

### What the kit is missing
- **Volume**: stepped/terraced masses, curved or chamfered corners, set-back upper floors, a roof that is not flat (sawtooth skylights, vaults on every mall that has one, trellis).
- **Façade families**: brick, stone, painted concrete, glass curtain with louvres, metal mesh, coloured panel stripes; a per-mall palette (not only tint).
- **Entrances**: porch/canopy variants, double-height corner entrances, multiple entrances, a drive-in porte-cochère, escalators visible.
- **Rooftop / site pieces**: car-park ramps, a sign pylon, planters and terraces, the boulevard (outdoor shopping street) as a space, bus bays.
- **Per-mall sign** and brand colour (blue trim, red, green) instead of one font and colour.
- Apumanque needs a **terrace piece** (stacked setbacks with planter edges), which no piece has today (existing: shell, stage, slab, decal, roof vault, roof shapes in `urbiq/landmarks/pieces.py`).

### Proposal
- **Own model**: Apumanque, Parque Arauco (+ its east wing and boulevard), Alto Las Condes (B).
- **Kit variants** (façade, colour, roof, entrances): the other 9 (Plaza ×6, Florida Center, Paseo Quilín, Portal La Reina, Mall del Centro, Arauco Estación). Add 3 more wall families and 2 entrance types to `lm_ml_a`, then pick per mall.
- Costanera mall stays as is.

## 3. Tier proposal

`simple` = recognisable anchors, `complex` = immersion (decision 016).

| Item | Simple | Complex |
|---|---|---|
| Hospitals A (9): Salvador, Posta Central, HCUC, San Juan de Dios, Militar, Alemana, Las Condes, Sótero del Río, Santa María | custom model, no interior detail | custom + campus pavilions + kit on rest |
| Hospitals B (7) | not in simple | kit variant |
| Hospitals C (10) | not in simple | kit, fallback archetype |
| Malls own model: Apumanque, Parque Arauco, Alto Las Condes | yes | yes (+ boulevard, car park, east wing) |
| Malls kit variants (9) | yes (recognisable by colour and sign; they exist today) | upgraded variants |
| Costanera mall | as is | as is |
| Hospital kit | not needed in simple | yes |

Verified: ids and areas by reading the parquet and Overpass cache. Not verified: any appearance claim marked `?`, the unnamed-campus matches by location, and what BNE draws in game (no game run, per the brief).
