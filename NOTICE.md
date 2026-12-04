# Notices

Santiago for BeamNG.Earth is a city pack and engine that run on top of BeamNG.Earth. It is a personal project and
nothing in it is sold. It is not affiliated with BeamNG or the BeamNG.Earth authors.

## This repository (MIT)

The code and the hand-written data in this repository are MIT licensed, copyright 2026 milkucha: see `LICENSE`. Data
derived from the sources below keeps their terms.

## BeamNG.Earth (MIT)

The pack patches and runs inside [BeamNG.Earth](https://github.com/TecnaGamer/BeamNG.Earth) by TecnaGamer, used under
the MIT licence. Its copyright notice and licence text stay with its own repository (`upstream/`, cloned at the tag
pinned in `config.yaml`); nothing of it is copied into this repository. The terrain, ground imagery, roads, stock
buildings and their sources are BeamNG.Earth's, credited in its own `CREDITS.md`.

## Map and building data

- **OpenStreetMap**: (c) OpenStreetMap contributors, Open Database Licence (ODbL) 1.0,
  https://www.openstreetmap.org/copyright. Comuna outlines, the corridor axis, land use, names, tags, heritage polygons,
  the Metro line, parks, plazas, paths, street furniture, trees, shop and supermarket names, and the zones derived from
  them.
- **Overture Maps Foundation**, release 2026-10-21.0, https://overturemaps.org. Per theme, as Overture asks
  (https://docs.overturemaps.org/attribution/):
  - Buildings (footprint centres and matches for signs, supermarkets, landmarks and zones): ODbL. (c) OpenStreetMap
    contributors, available under the Open Database License. Esri Community Maps contributors, available under CC BY
    4.0. Global ML Building Footprints, licensed by Microsoft under the Open Database License. Google Open Buildings,
    available under CC BY 4.0.
  - Base, land use (park and plaza outlines whose id starts with `ov:`): ODbL. (c) OpenStreetMap contributors,
    available under the Open Database License.
  - Places (shop names in `signs/signs.json`, supermarket matches in `supermarkets.json`, only places with confidence
    0.5 or more): data from Meta, Microsoft, PinMeTo, Krick, RenderSEO, DAC, BrightQuery, Birdeye, Uberall and
    OpenTravel Alliance, available under CDLA Permissive 2.0 (https://cdla.dev/permissive-2-0/). Data from Foursquare,
    Copyright 2024 Foursquare Labs, Inc. All rights reserved, available under Apache 2.0
    (https://www.apache.org/licenses/LICENSE-2.0); Foursquare data was transformed to the Overture schema, changed
    2026-03-18; notice: https://opensource.foursquare.com/places-notice-txt/ (both texts ship with this release:
    `licenses/Apache-2.0.txt`, `licenses/Foursquare-NOTICE.txt`). Data from AllThePlaces, available under
    CC0 1.0. Which provider each name came from was not kept.
- **Google Open Buildings 2.5D Temporal**: CC BY 4.0 (Google offers it under CC BY 4.0 or ODbL 1.0; this project uses
  CC BY 4.0), https://sites.research.google/gr/open-buildings/. Made from Copernicus Sentinel data (2016-2023) processed
  by the European Space Agency (W. Sirko et al., "High-Resolution Building and Road Detection from Sentinel-2",
  arXiv:2310.11622, 2023). Changed: each footprint's median height is turned into a floors band and a tower flag.
  Those values are `packs/scl/open_heights.json`; the row counts are in `packs/scl/source_coverage.json`.
- **Sentinel-2 cloudless 2023**: EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified
  Copernicus Sentinel data 2023), CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/; terms:
  https://cloudless.eox.at/documentation/license). Used only to measure how green each park is. The field `green` in
  `packs/scl/space/parks.json` (the share of a park's lawn whose 2023 pixel is green) is derived from it; no pixels are
  kept. Those values are under CC BY-NC-SA 4.0: non-commercial use only, and an adaptation of them must be shared under
  the same licence. The rest of `parks.json` (outlines, names, `cover`) is OpenStreetMap and Overture data under ODbL.

## Derived databases (ODbL)

These shipped files are derivative databases of OpenStreetMap and Overture Maps data and are licensed under the Open
Database Licence 1.0 (https://opendatacommons.org/licenses/odbl/1-0/), (c) OpenStreetMap contributors and Overture Maps
Foundation:

- `packs/scl/area.json`, `area_landmark_only.json`, `axis.json`, `zones_open.json`, `zones_corridor.json`,
  `heritage_osm.json`, `metro.json`, `supermarkets.json`, `signs/signs.json`
- `packs/scl/space/`: `parks.json` (except `green`, see above), `lawns.geojson`, `flowerbeds.geojson`, `plazas.geojson`,
  `pedestrian_streets.geojson`, `paths.geojson`, `ground.json`, `paving.json`, `kit.json`, `kit_meta.json`,
  `trees.json`, `trees_class.json`, `trees_flagged.json`, `counts.json`
- the footprint ids, areas and match points in `packs/scl/landmarks/*.yaml`

Each one ships whole, in the machine-readable form the game reads, so the derived database itself is what is offered.
The scripts that make them are not part of this player showcase; they will be published with the engine. `packs/scl/open_heights.json` is keyed by footprint and
carries Google Open Buildings values (CC BY 4.0, above).

## Tree generator

- **EZ-Tree** by Daniel Greenheck, MIT licence, Copyright (c) 2024 Daniel Greenheck,
  https://github.com/dgreenheck/ez-tree. Its branching code, run offline and not shipped, grew the skeletons of the tree
  models `packs/scl/space_kit/scl_tree_*.dae`. Its bark and leaf textures are not used; the tree textures are drawn by
  script.

## Knowledge, not data

These were read, and nothing of them is copied:

- Tree mix shares in `packs/scl/space/trees.yaml`: Hernandez, J. (2016), "Estructura y composicion del arbolado de
  Santiago. Actualizacion al 2014", FONDECYT 1140319, and Hernandez and Villasenor (2018), Urban For. Urban Green.
  29:10-18.
- Neighbourhood descriptions in `packs/scl/neighbourhoods.yaml`: Wikipedia articles (CC BY-SA) read as background, no
  text copied.
- Brand items in `packs/scl/brands.yaml`: Wikidata item ids (CC0), kept as provenance only.
- Photographs from Wikimedia Commons and Mapillary: looked at as references only. No pixel of them is in any shipped
  file.

## Not included

No restricted data is used or shipped: every source is open and listed above. Photographs used as references are looked at, never copied into a texture.
Textures are drawn by script (on the player's machine at install; the tree textures and street kit in the repository
are script-drawn too). The sign lettering is a stroke font drawn by script, not a font file. Shop names of small
businesses are real map names; chains and big brands are invented.
