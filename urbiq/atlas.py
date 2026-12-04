"""Where each band or tile of packs/scl/sheets/ sits in its texture (layout rules: packs/scl/sheets/README.md).

The sheets directory holds one `<material>.yaml` per bands sheet (`kind: bands`, its `bands:` in slot order) and
`tiles.yaml` with every tile material (`tiles:`). Material names are the file names (bands) or the keys (tiles)."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from urbiq import pack

ASSETS = pack.root()           # the city pack's folder (urbiq/pack.py)
SHEETS_DIR = ASSETS / "sheets"
SLOTS = 8                       # bands per sheet
SHEET_PX = (2048, 4096)         # a bands sheet
TILE_PX = (1024, 1024)          # a tile sheet
# The materials shipped before the sheets were split into files, in the order the adapter registered them: they
# keep their place, so nothing already shipped is renumbered. New materials follow, sorted by name.
SHIPPED = ("bne_urbiq_scl_facade_old", "bne_urbiq_scl_facade_mod", "bne_urbiq_scl_facade_apt", "bne_urbiq_scl_facade_low", "bne_urbiq_scl_glass",
           "bne_urbiq_scl_plaster", "bne_urbiq_scl_concrete", "bne_urbiq_scl_brick", "bne_urbiq_scl_roof_tile", "bne_urbiq_scl_roof_zinc",
           "bne_urbiq_scl_roof_flat", "bne_urbiq_scl_trim", "bne_urbiq_scl_metal")


@dataclass(frozen=True)
class Band:
    name: str
    material: str
    slot: int
    h_m: float
    w_m: float
    bays: int

    @property
    def v(self) -> tuple[float, float]:
        """(v bottom, v top), v up."""
        return 1.0 - (self.slot + 1) / SLOTS, 1.0 - self.slot / SLOTS

    @property
    def bay_m(self) -> float:
        return self.w_m / self.bays


@dataclass(frozen=True)
class Tile:
    material: str
    m: tuple[float, float]      # metres one repeat covers (u, v)


def order(names) -> tuple[str, ...]:
    """SHIPPED materials first in their order, then the others sorted by name."""
    names = set(names)
    return tuple(m for m in SHIPPED if m in names) + tuple(sorted(names - set(SHIPPED)))


def load_sheets(folder: Path = SHEETS_DIR) -> dict:
    """{material: sheet dict} of every file in folder, in order() (clear errors for a malformed file)."""
    found: dict[str, dict] = {}
    for path in sorted(Path(folder).glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(doc, dict):
            raise ValueError(f"{path.name}: not a mapping")
        if "tiles" in doc:
            entries = {}
            for mat, t in (doc["tiles"] or {}).items():
                t = dict(t or {})
                if t.setdefault("kind", "tile") != "tile" or "m" not in t:
                    raise ValueError(f"{path.name}: tile {mat} needs `m` (and kind: tile)")
                entries[mat] = t
        elif doc.get("kind") == "bands":
            if not isinstance(doc.get("bands"), dict) or not doc["bands"]:
                raise ValueError(f"{path.name}: a bands sheet needs a `bands:` mapping")
            entries = {path.stem: doc}
        else:
            raise ValueError(f"{path.name}: neither a bands sheet (kind: bands) nor a `tiles:` file")
        for mat in entries:
            if mat in found:
                raise ValueError(f"{path.name}: material {mat} is defined twice")
        found.update(entries)
    return {m: found[m] for m in order(found)}


@lru_cache(maxsize=1)
def sheets() -> dict:
    return load_sheets()


def bands_of(sheets_: dict) -> dict[str, Band]:
    out: dict[str, Band] = {}
    for mat, sheet in sheets_.items():
        for slot, (name, b) in enumerate(sheet.get("bands", {}).items()):
            if slot >= SLOTS:
                raise ValueError(f"sheets/{mat}.yaml: band {name}: more than {SLOTS} bands on one sheet")
            if name in out:
                raise ValueError(f"sheets/{mat}.yaml: band {name} is also on {out[name].material}")
            try:
                out[name] = Band(name, mat, slot, float(b["h_m"]), float(b["w_m"]), int(b["bays"]))
            except (KeyError, TypeError, ValueError) as e:
                raise ValueError(f"sheets/{mat}.yaml: band {name} needs h_m, w_m and bays ({e})") from None
    return out


@lru_cache(maxsize=1)
def _bands() -> dict[str, Band]:
    return bands_of(sheets())


def band(name: str) -> Band:
    return _bands()[name]


def tile(material: str) -> Tile:
    s = sheets()[material]
    if s["kind"] != "tile":
        raise KeyError(f"{material} is not a tile material")
    return Tile(material, (float(s["m"][0]), float(s["m"][1])))


def materials() -> tuple[str, ...]:
    """Every material name: the shipped ones in their order, then new ones by name (the order the adapter
    registers them in)."""
    return tuple(sheets())
