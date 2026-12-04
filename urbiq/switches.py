"""The server switches: environment variables that change what the module draws. They make the setups of
tools/play.py (stock, simple, complex, lab-*: docs/TEST_DRIVE.md) and serve side-by-side screenshots. Unset,
nothing changes: every caller takes the default path. Read on every call (cheap), so a test can set them; the server
reads them as it starts. Upstream's tile caches key on every BNE_* variable (revisit.code_key / switches_key), so each
setup keeps its own tiles.

    BNE_URBIQ=off       the whole module off: BeamNG.Earth's own buildings and public space (adapter/santiago.py).
    BNE_URBIQ_OPEN=on   the open data path, the one `complex` and `simple` run: the open zones and the hand-drawn
                        neighbourhoods apply everywhere, the corridor included (its own zones give way), the
                        neighbourhoods' era, materials and floors weigh the archetype pick, and a footprint without
                        OSM / Overture floors takes the Open Buildings band (open_heights.json, urbiq.openheights)
                        before the zone's rule. Unset, the corridor's zones, then the neighbourhoods and the open zones.
    BNE_URBIQ_TEX=v1    the twelve archetypes that existed before the photo-referenced passes of 2026-11-27 wear
                        their layout v1 bands and palettes (packs/scl/archetypes_v1/, sheets bne_urbiq_scl_v1_facade_*);
                        every other archetype, the landmarks and the tiles stay as they are.
    BNE_URBIQ_KIT=generic  the public space keeps all its placement (mapped trees and rows, paving areas and paths,
                        lawns, benches, lamps, railings, the carriageway cuts) but wears stock models and materials only
                        (packs/scl/space/generic.yaml): trees in BeamNG.Earth's own groups, the stock bench, post and
                        French iron railing, stock paving materials; no fountains, statues or monuments (no stock
                        shape); upstream's lamp lenses keep their stock light (adapter/space.py).
    BNE_URBIQ_TIER=simple  the simple tier as it ships: only the five landmarks (ten files) that packs/scl/tiers.yaml lists
                        under `simple: landmarks:` (picked on 2 Dec, docs/decisions/019) are drawn, every other one is an
                        ordinary building of its zone, and the Metro viaducts and stations are not drawn. Unset (or any
                        other value), every landmark and the Metro are drawn.
    BNE_URBIQ_RUST=on   the classifier and the building mesher run in Rust (native/urbiq, built by tools/build_native.py)
                        instead of Python; the same output. Only in the open setup with the current textures; landmarks,
                        buildings with shop signs and the front walls stay Python (see rust()). Needs the binary: without
                        it the server stops at the first building. Default off.
    BNE_URBIQ_FLAT=off (read by adapter/space.py) the mapped plazas are not levelled.

The setups: stock = BNE_URBIQ=off; complex = OPEN on; simple = OPEN on + TEX v1 + KIT generic + TIER simple; `lab-*` are
the older A/B combinations.
"""
import os

OFF = {"off", "false", "0", "no"}


def open_data() -> bool:
    """True with BNE_URBIQ_OPEN=on: the open setup (see the module doc)."""
    return os.environ.get("BNE_URBIQ_OPEN", "").strip().lower() in {"on", "true", "1", "yes"}


def tier() -> str:
    """"simple" with BNE_URBIQ_TIER=simple, else "" (nothing hidden)."""
    return "simple" if os.environ.get("BNE_URBIQ_TIER", "").strip().lower() == "simple" else ""


def texture_set() -> str:
    """"v1" with BNE_URBIQ_TEX=v1 (the pre-photo façades), else "current"."""
    return "v1" if os.environ.get("BNE_URBIQ_TEX", "").strip().lower() == "v1" else "current"


def kit() -> str:
    """"generic" with BNE_URBIQ_KIT=generic (stock public-space models and materials), else "santiago"."""
    return "generic" if os.environ.get("BNE_URBIQ_KIT", "").strip().lower() == "generic" else "santiago"


def rust() -> bool:
    """True with BNE_URBIQ_RUST=on, in the open setup with the current textures (what native/urbiq ports: the simple tier's
    v1 archetypes are Python only). Then adapter/santiago.py classifies and draws with the Rust module,
    except landmarks and buildings with shop signs (drawn by the Python mesher); front walls stay Python."""
    return os.environ.get("BNE_URBIQ_RUST", "").strip().lower() in {"on", "true", "1", "yes"} and open_data() \
        and texture_set() == "current"


def active() -> dict:
    """{variable: value} of the switches set to a non-default value (for logs and file names)."""
    out = {}
    if open_data():
        out["BNE_URBIQ_OPEN"] = "on"
    if tier():
        out["BNE_URBIQ_TIER"] = tier()
    if texture_set() != "current":
        out["BNE_URBIQ_TEX"] = texture_set()
    if kit() != "santiago":
        out["BNE_URBIQ_KIT"] = kit()
    if rust():
        out["BNE_URBIQ_RUST"] = "on"
    return out
