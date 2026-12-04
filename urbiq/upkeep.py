"""How well a building is kept, in the open setup (BNE_URBIQ_OPEN=on): a well-kept building wears the clean twin of its
weathered bands (no graffiti, little grime: packs/scl/code/bands/upkeep.py), the rest keep the street look.

The share of clean buildings of a place comes from the comuna's income (zoning.yaml `open: comunas:`, 1 best .. 5
inferior) and the zone type (a hand-drawn neighbourhood has no income of its own: it takes its comuna's and its zone
type's), through rules.yaml `upkeep:`. Which of the two a building is, is a hash of its seed."""
from functools import lru_cache

import yaml

from urbiq import atlas, design
from urbiq.model import Design

SUFFIX = "_clean"


@lru_cache(maxsize=1)
def _income() -> dict:
    z = yaml.safe_load((atlas.ASSETS / "zoning.yaml").read_text(encoding="utf-8"))
    return {k: float(v["income"]) for k, v in z["open"]["comunas"].items()}


def clean_share(comuna: str | None, zone_type: str | None, cfg: dict) -> float:
    """The share (0..cfg max) of the buildings of this comuna and zone type that are kept clean."""
    income = _income().get(comuna)
    if income is None:
        return 0.0
    s = (cfg["clean_income"] - income) / cfg["span"] + cfg["zone_add"].get(zone_type, 0.0)
    return min(float(cfg["max"]), max(0.0, s))


def twin(band: str) -> str:
    """The clean twin of a band (`foo` -> `foo_clean`), or the band itself when it has none (tiles, bands without wear)."""
    t = band + SUFFIX
    try:
        atlas.band(t)
    except KeyError:
        return band
    return t


def apply(d: Design, comuna: str | None, zone_type: str | None, cfg: dict) -> Design:
    """d with its bands swapped for their clean twins when this building is a kept one (extras["clean"] says so)."""
    clean = design.h01(d.seed, "upkeep") < clean_share(comuna, zone_type, cfg)
    d.extras["clean"] = clean
    if clean:
        sw = lambda n: n and twin(n)
        d.ground_band, d.upper_band, d.top_band, d.side_band = (sw(n) for n in (d.ground_band, d.upper_band, d.top_band, d.side_band))
        d.upper_bands = tuple(twin(n) for n in d.upper_bands)
        d.side_bands = tuple(twin(n) for n in d.side_bands) if d.side_bands else d.side_bands
    return d
