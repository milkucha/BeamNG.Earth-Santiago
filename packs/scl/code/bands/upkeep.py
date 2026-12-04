"""Clean twins of the weathered bands: `<band>_clean` is the band drawn again with no graffiti, no painted-over
patches, no flaking and a third of its grime (a street kept up by its owners; urbiq/upkeep.py picks it per building).

A twin is drawn by the original's own function and, because urbiq.textures.sheets.seed_names gives it the original's
names, with the original's hashes: the windows, doors and details fall in the same places, only the wear is left out.
Twins sit on their own sheets (packs/scl/sheets/bne_urbiq_scl_upkeep_*.yaml), one entry per band that the clean pass
really changes (packs/scl/tests/textures/test_upkeep_twins.py)."""
import sys
from contextlib import contextmanager

from urbiq import atlas
from urbiq.textures import prims as P
from urbiq.textures.bands import DRAW, LIGHT, PERIOD
from urbiq.textures.bands import apt_common, lm_mid_util, lm_west_ec, low_kit, neoclassic, old_kit

SUFFIX = "_clean"
GRIME_LEFT = 0.3            # share of the grime (dirt at the foot of a wall, patchy dirt) a clean twin keeps


def _none(*_a, **_k):
    return None


def _scaled(fn, kw: str, pos: int):
    """fn with its argument `kw` (positional index `pos`) times GRIME_LEFT."""
    def f(*a, **k):
        if kw in k:
            k[kw] = k[kw] * GRIME_LEFT
        elif len(a) > pos:
            a = a[:pos] + (a[pos] * GRIME_LEFT,) + a[pos + 1:]
        return fn(*a, **k)
    return f


def _plaster(fn):
    def f(*a, **k):
        for kw in ("grime_bottom", "grime_top"):
            if kw in k:
                k[kw] = k[kw] * GRIME_LEFT
        return fn(*a, **k)
    return f


# what a clean pass swaps: the graffiti, painted-over and flaking helpers of the band modules (no-ops) and the
# grime helpers (scaled)
_REPLACE = {id(f): r for f, r in (
    (low_kit.graffiti, _none), (low_kit.repaint, _none), (low_kit.flaking, _none), (old_kit.patches, _none),
    (neoclassic._patches, _none), (lm_mid_util.patches, _none), (lm_mid_util.tags, _none),
    (lm_west_ec._graffiti_patch, _none),
    (apt_common.grime, _scaled(apt_common.grime, "amount", 5)), (P.plaster, _plaster(P.plaster)))}


@contextmanager
def clean_mode():
    """Inside it every band module draws with the swaps above (module attributes, so `from x import grime` too)."""
    saved = []
    for name, mod in list(sys.modules.items()):
        if name.startswith("urbiq.textures.") and mod is not None:
            for attr, v in list(vars(mod).items()):
                r = _REPLACE.get(id(v)) if callable(v) else None
                if r is not None:
                    saved.append((mod, attr, v))
                    setattr(mod, attr, r)
    try:
        yield
    finally:
        for mod, attr, v in saved:
            setattr(mod, attr, v)


def _twin(orig: str):
    def draw(c, b, var):
        with clean_mode():
            DRAW[orig](c, b, var)
    draw.__name__ = orig + SUFFIX
    return draw


for _name in [n for s in atlas.sheets().values() for n in s.get("bands", {}) if n.endswith(SUFFIX)]:
    _orig = _name[:-len(SUFFIX)]
    if _orig not in DRAW:
        raise ValueError(f"band {_name}: there is no band {_orig} to be the twin of")
    DRAW[_name] = _twin(_orig)
    if _orig in PERIOD:
        PERIOD[_name] = PERIOD[_orig]
    if _orig in LIGHT:
        LIGHT[_name] = LIGHT[_orig]
