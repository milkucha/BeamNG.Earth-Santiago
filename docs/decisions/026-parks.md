# 026 Parks: no houses in them, dry parks painted GRASS, bare lawns planted

- Date: 2026-12-03
- Status: active, not yet seen in the game

**Context.** About 1,000 footprints inside OSM parks passed every skip rule and, with no class and no floors, took their
zone's small-footprint mix: houses in parks (INVENTORY section 6). Separately the user finds some parks not green or
lush: our LAWN paint is turned to bare DIRT by upstream's `surface.photo_lawns` wherever the satellite pixel is not
green, and upstream and OSM place no trees where the canopy model sees none (`docs/progress/30-parks/README.md`).

**Decision.**
- A footprint with no class and no name, at most 200 m2 and 2 floors, inside an OSM park, garden or recreation ground
  whose footprints cover at most 10 % of it, is the stock generator's (`rules.yaml` `park`, `urbiq/parks.py`,
  `parks.json` from `pipeline/parks.py`). `toilets`, `pavilion`, `gazebo`, `pergola` are skip classes. A class or a name
  keeps the archetype. 977 footprints change.
- A park (kind park, 5,000 m2 or more, not housing) with under 60 % green lawn pixels in the EOX 2023 composite is
  painted GRASS, not LAWN (`parks.yaml` `grass`). The share is measured once per park by the pipeline from the tiles
  in the server's cache; nothing of the imagery is kept.
- Open lawn in parks gets seeded groves of trees where fewer than 5 canopy or OSM trees stand within 25 m
  (`parks.yaml` `trees`, `urbiq/parkfill.py`), as ordinary deciduous items that `trees()` regroups into Santiago's mix.
- All three live in our own files; upstream's only hooks are the ones already there (`ground_under`, `ground_over`,
  `cell`). Outside the 14 comunas and with the module off nothing changes.

**Why.** Complement, don't replace: upstream keeps placing its canopy trees and painting its ground; we fill only what
it leaves bare, and stop drawing houses where a park's own sheds and toilets stand. Rules and keys each have a test
that changes them and sees the output change (`tests/test_parks.py`, `tests/test_park_fill.py`).

**Open.** `GRASS` is a taller, denser cover than `LAWN`; if a dry park looks like a meadow in the game, lower `max_green`
or set it to 0 (off). `max_cover` 0.10 and `max_area` 200 are judged from counts, not from a look at each park.

**Replaced.** Nothing.
