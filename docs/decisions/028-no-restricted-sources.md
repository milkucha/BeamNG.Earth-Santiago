# 028 No restricted sources

- Date: 2026-12-03
- Status: active; supersedes 007, 008 (the parts about restricted data), 011 and 015

**Context.** Until now the project also used three restricted sources locally: the SII property cadastre, an exposure
model for residential buildings, and the heritage register of the Consejo de Monumentos Nacionales (CMN). They never
shipped, but they fed a private overlay, a local `cadastre` setup, and the calibration of some zone rules. The repo is
about to be published.

**Decision.** The project uses open data only: OpenStreetMap, Overture Maps, Google Open Buildings, and knowledge written
by hand from general sources. The SII, the exposure model and the CMN register are dropped. Nothing restricted, and
nothing derived from a restricted source, stays in the tree.

**What went.** The pipeline steps and tools that read those sources, the `cadastre` setup and the `BNE_URBIQ_SII` switch,
the private overlay (`data/local/scl/`, `known.json`, `zones.json`, `heritage.json`) and its loaders, the comuna-to-SII
code map in `area.yaml`, the cadastre-typed zone table in `zoning.yaml`, and the figures and maps that described those
sources. The zone rules already written stay: they are knowledge, with no number that describes the restricted data.

**Why.** A published repo must not carry, or invite people to fetch, data whose terms forbid redistribution, and the
open setups (`simple`, `complex`) never needed it.

**What it changes for the decisions before it.** 007 and 008 describe how the restricted sources were kept out of the
repo; they stay as history. 011 (calibrating against the cadastre) and 015 (no cadastre-derived scores in git) have
nothing left to apply to.
