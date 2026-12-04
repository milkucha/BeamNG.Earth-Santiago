# Landmarks

One file per landmark: `<key>.yaml`. The key is the file name (a landmark made of several buildings has a file for each
part). A landmark is drawn by its own model (`urbiq/landmarks`) on its real footprint instead of an archetype, anywhere in
the Santiago area (the 14 comunas, `urbiq/area.py`), not only along the old corridor. 144 files today. Massing,
proportions and colour first; detail comes from the existing bands and tiles (`packs/scl/sheets/`).

The `complex` tier draws every landmark. The `simple` tier draws only the five that
`packs/scl/tiers.yaml` lists under `simple: landmarks:` (La Moneda, Torre Telefónica, GAM, Torre Entel, Costanera Center;
ten files with their parts; `docs/decisions/019`); the others are ordinary buildings of their zone there. A key in that list that
is not a file here fails `packs/scl/tests/test_tiers.py`.

Fields
  name, overture_id, area_m2: the footprint in data/buildings/buildings.parquet (Overture 2026-10-21.0)
  match: [lat, lon] the mean of the footprint's outer ring vertices (the key of `urbiq.landmarks.match`)
  bearing: compass bearing (degrees, clockwise from north) the main facade faces; its ring edge is the front
  floors: storeys of the main body (for what reads a Design's floors)
  simplify: m the footprint is simplified by (lite: twice); max_verts: its vertices at most (full lod)
  colors: named tints (RGB 0..1) the parts use; "wall", "trim" and "roof" are the defaults
  parts: the model, drawn in order; see urbiq/landmarks/pieces.py for each type's fields. Heights z are metres
         above the ground floor; s / d are metres along / into the main facade (front frame).
Unsure details are left generic (see each entry's note).

New piece types go in a module `packs/scl/code/landmarks/pieces_<name>.py` that defines `PIECES = {type: (draw, collide, top)}`; every such module is loaded automatically. Textures of a landmark's own go in a new sheet (`packs/scl/sheets/`) with their drawing functions in a new module of `packs/scl/code/bands/`.
