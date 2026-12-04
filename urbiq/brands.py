"""The brand layer: a chain's shop sign shows a parody name on a brand-adjacent board (assets/brands.yaml, decision 021).

`match(name)` finds the chain a shop name belongs to; `dress(record)` is a sign record with the parody name and the
brand's colours in place of the real name. A name is matched by its leading words, accents, case and spaces ignored
("Farmacias Cruz Verde", "CRUZ VERDE Express" and "Cruz Verde" are one brand); the longest alias wins. Pure functions,
nothing random: the sign's look is a function of the name, so it is the same from every tile."""
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

import yaml

from urbiq.atlas import ASSETS

BRANDS_YAML = ASSETS / "brands.yaml"


@dataclass(frozen=True)
class Brand:
    id: str
    parody: str
    board: tuple
    ink: tuple
    accent: tuple | None
    store: str | None           # supermarkets.json `chain`


def _words(s: str) -> list[str]:
    s = "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", s)


def _rgb(h: str) -> tuple:
    return tuple(round(int(h[i:i + 2], 16) / 255.0, 4) for i in (1, 3, 5))


@lru_cache(maxsize=1)
def table() -> tuple[dict, frozenset, tuple]:
    """({alias key: Brand}, generic words, all brands)."""
    doc = yaml.safe_load(BRANDS_YAML.read_text(encoding="utf-8"))
    idx, out, generic = {}, [], frozenset(doc.get("generic", ()))
    for r in doc["brands"]:
        b = Brand(r["id"], r["parody"], _rgb(r["board"]), _rgb(r["ink"]), _rgb(r["accent"]) if r.get("accent") else None,
                  r.get("store"))
        out.append(b)
        for a in (r["osm"], *r.get("names", ())):
            idx["".join(_bare(a, generic))] = b
    return idx, generic, tuple(out)


def _bare(name: str, generic) -> list[str]:
    w = _words(name)
    while w and w[0] in generic:
        w = w[1:]
    return w


def match(name: str) -> Brand | None:
    """The brand a shop called `name` is, or None (an independent shop keeps its own name)."""
    idx, generic, _ = table()
    w = _bare(name, generic)
    for i in range(len(w), 0, -1):
        b = idx.get("".join(w[:i]))
        if b:
            return b
    return None


def dress(rec: dict) -> dict:
    """The sign record of a branded shop with the parody name and the brand's colours; any other record as it is."""
    b = match(rec["name"])
    if not b:
        return rec
    return {**rec, "name": b.parody, "brand": b.id, "store": b.store, "board": b.board, "ink": b.ink, "accent": b.accent}
