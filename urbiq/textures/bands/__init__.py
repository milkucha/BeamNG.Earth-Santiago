"""One function per band of packs/scl/sheets/*.yaml, in modules by family (colonial, neoclassic, modern, ...).

Every module of this package is imported here, so a new module registers its bands just by existing: write
`packs/scl/code/bands/<family>.py`, decorate each band function with `@band` (its name is the band's name in the
sheet file). The registry and the shared helpers are in `_base.py`."""
import importlib
import pkgutil

from urbiq import pack
from urbiq.textures.bands._base import DRAW, LIGHT, PERIOD, band, bays

pack.extend(__path__, "bands")      # (the pack's façade bands)
for _m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
    if not _m.name.startswith("_"):
        importlib.import_module(f"{__name__}.{_m.name}")

__all__ = ["DRAW", "LIGHT", "PERIOD", "band", "bays"]
