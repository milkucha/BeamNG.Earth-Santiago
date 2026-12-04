"""What a hand-drawn neighbourhood (packs/scl/neighbourhoods.yaml) says about the buildings inside it, applied in the open
setup (BNE_URBIQ_OPEN=on) on top of the neighbourhood's zone `type`:

    era        [from, to]   weighs the zone mix by how much of each archetype's years (archetype_traits.yaml) fall in
                            the range, and gives a building with no mapped year one drawn from the range (the same
                            for every zone's own `era` in rules.yaml: urbiq.classify.inferred_year), which the `year`
                            rules and family rows then read
    materials  [adobe|brick|concrete|light, ...]  most common first: weighs the mix by the archetype's share of those
                            materials (rank weights 1, 1/2, 1/4, ...)
    floors     [lo, hi]     the fallback floors: a building with no mapped floors, height or Open Buildings band takes a
                            hashed pick in the archetype's own range cut to this band (the band itself if they miss);
                            the same overlap weighs the mix

Weights never reach zero (a floor of 0.1 / 0.2), so a mix keeps its other archetypes; the pick is still the building's
seed hash (urbiq.design._weighted). `type`, `comuna`, `ring` and `id` are read by urbiq.area; `name`, `source` and `use`
are documentation only (tests/test_dead_config.py).
"""
from functools import lru_cache

import yaml

from urbiq.atlas import ASSETS


@lru_cache(maxsize=1)
def traits() -> dict:
    return yaml.safe_load((ASSETS / "archetype_traits.yaml").read_text(encoding="utf-8"))


def _overlap(a: tuple, b: tuple) -> float:
    """The share of range a (inclusive, in years or floors) that lies inside range b."""
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return max(0.0, (hi - lo + 1) / (a[1] - a[0] + 1))


def weight(name: str, nb: dict) -> float:
    """The factor a neighbourhood puts on archetype `name` in a mix (1.0 for one it knows nothing about)."""
    t = traits().get(name)
    w = 1.0
    if t and nb.get("era"):
        w *= 0.1 + 0.9 * _overlap(tuple(t["era"]), tuple(nb["era"]))
    if t and nb.get("materials"):
        ranks = [0.5 ** i for i in range(len(nb["materials"]))]
        fit = sum(r * t["materials"].get(m, 0.0) for r, m in zip(ranks, nb["materials"])) / sum(ranks)
        w *= 0.2 + 0.8 * fit
    if nb.get("floors"):
        from urbiq import design
        a = design.archetypes().get(name)
        if a:
            w *= 0.2 + 0.8 * _overlap(tuple(a["floors"]), tuple(nb["floors"]))
    return w


def weigh(mix: dict, nb: dict | None) -> dict:
    """mix {archetype: weight} reweighed by the neighbourhood (a single-archetype mix stays as it is)."""
    if not nb or len(mix) < 2:
        return mix
    return {k: v * weight(k, nb) for k, v in mix.items()}


def floors_band(nb: dict | None) -> tuple[int, int] | None:
    return tuple(nb["floors"]) if nb and nb.get("floors") else None
