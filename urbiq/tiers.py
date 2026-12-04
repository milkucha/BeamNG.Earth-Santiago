"""The release tiers' lists (packs/scl/tiers.yaml), read when BNE_URBIQ_TIER names a tier (urbiq.switches.tier)."""
from functools import lru_cache

import yaml

from urbiq.atlas import ASSETS


@lru_cache(maxsize=1)
def _doc() -> dict:
    return yaml.safe_load((ASSETS / "tiers.yaml").read_text(encoding="utf-8"))


def landmarks(tier: str) -> list[str]:
    """The landmark keys (packs/scl/landmarks/<key>.yaml) a tier draws."""
    return list(_doc()[tier].get("landmarks") or [])
