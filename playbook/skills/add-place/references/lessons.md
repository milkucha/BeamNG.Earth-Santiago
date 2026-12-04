# What was learnt adding the comunas

From adding Pudahuel (the 15th comuna, 3 Dec 2026) with the procedure of the add-place skill.

- Adding by name (`--only`) keeps every other comuna's cached data and zone features untouched; regenerating the whole area
  would also have moved the 250 m grid and re-read edited OSM boundaries.
- The grid of cells does not need to align between comunas: each cell is cut at its comuna's border.
- A comuna's footprint table is its own parquet; the area's `buildings.parquet` is not rebuilt.
- Rural and airport land gives sparse cells (fewer than `min_buildings`): they take their neighbours' type, or no zone
  (`rules.yaml default_zone`).
- OSM and Overpass are slow and sometimes at capacity: a boundary fetch took 20 minutes of retries; the script retries by
  itself, and the strips already cached are never asked again.
- A comuna whose built-up part is a small pocket (Pudahuel: 3 by 4.5 km in 198 km2) gets most of its cells from sparse rural
  footprints; what those take is decided by the comuna's `era` and `income` against the `types` rows. Check which zone the cells
  outside the neighbourhoods got before trusting the comuna row (Pudahuel: `tract_9010`, because its blind era is past the
  rule's 1985).
- A landmark-only patch (`025`) is for places outside every comuna: when the place joins the area, the patch can go (the
  airport's patch lay wholly in Pudahuel; `area.yaml` `landmark_only:` is now empty and its polygon stays in
  `area_landmark_only.json` as the example).
- Landmarks were once matched anywhere, with no area test; four outside the area were drawn by accident (`025`). Now
  `urbiq.area.landmark_allowed` decides.
