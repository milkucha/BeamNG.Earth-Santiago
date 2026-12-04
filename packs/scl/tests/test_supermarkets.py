"""Liber and Jambo: matching of chain names, the size rule, the classification, determinism, no real brand drawn."""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

from urbiq import atlas, classify, design, supermarkets
from urbiq.model import Building

from urbiq.pack import ROOT
sys.path.insert(0, str(ROOT / "pipeline"))
import supermarkets as pipe                                          # noqa: E402

RING = np.array([[0.0, 0.0], [60.0, 0.0], [60.0, 80.0], [0.0, 80.0]])
BRANDS = re.compile(r"l[ií]der|jumbo|unimarc|santa ?isabel|tottus|acuenta|mayorista|alvi|montserrat|erbi|ok ?market", re.I)


def _b(**kw) -> Building:
    return Building(ring=RING, lat=-33.44, lon=-70.65, seed=kw.pop("seed", 0.37), **kw)


@pytest.mark.parametrize("name,chain", [
    ("Líder", "lider"), ("Lider Express", "lider"), ("Express de Lider Colón", "lider"), ("Super Lider", "lider"),
    ("Hiper Líder", "lider"), ("Supermercado Lider Alameda", "lider"), ("Jumbo", "jumbo"), ("Jumbo Chile", "jumbo"),
    ("Unimarc", "unimarc"), ("Santa Isabel", "santa isabel"), ("Supermercado Tottus Alameda", "tottus"),
    ("Super Bodega aCuenta", "acuenta"), ("Mayorista 10", "mayorista 10"), ("Supermercado Los Alpes", "other")])
def test_chain_names(name, chain):
    assert pipe.chain_of(name, "grocery_store") == chain


@pytest.mark.parametrize("name,cat", [
    ("Liderman", "grocery_store"), ("Rincón Jumbo", "cafe"), ("Sabores Jumbo - Bilbao", "restaurant"),
    ("Gym Santa Isabel", "gym"), ("Santa Isabel 0419", "bar"), ("Metro santa isabel", "grocery_store"),
    ("Sindicato Lider BCI", "labor_union"), ("Patuelli - Líder en Zapatillas", "shoe_store"),
    ("Mayorista Stephanie Padilla", "shopping"), ("Zumba Espacio Urbano Lider", "sports_and_recreation")])
def test_not_a_supermarket(name, cat):
    assert pipe.chain_of(name, cat) is None


def test_size_rule():
    f = pipe.format_of
    assert f("lider", "Lider Express", 400, 1) == ("liber", "express")
    assert f("lider", "Lider", 2500, 1) == ("liber", "box")
    assert f("lider", "Hiper Lider", 9000, 1) == ("liber", "box")          # Lider is Liber at any size
    assert f("jumbo", "Jumbo", 7000, 1) == ("jambo", "big")
    assert f("jumbo", "Jumbo", 500, 3) is None                             # a Jumbo kiosk of a mixed building stays stock
    assert f("unimarc", "Unimarc", 1800, 1) == ("liber", "box")            # other chains: by size
    assert f("tottus", "Tottus", pipe.BIG_MIN, 1) == ("jambo", "big")
    assert f("santa isabel", "Santa Isabel", 300, 5) == ("liber", "express")
    assert f("tottus", "Tottus", pipe.MALL_MIN, 1) is None                 # a mall is not a store


def test_signs_read_liber_and_jambo():
    assert pipe.own_name("Líder", "grocery_store") == "Liber"
    assert pipe.own_name("Express de Lider Colón", "grocery_store") == "Liber Express"
    assert pipe.own_name("Jumbo", "grocery_store") == "Jambo"
    assert pipe.own_name("Unimarc", "grocery_store") is None                # other chains keep their real name


@pytest.fixture
def store(monkeypatch):
    def put(**rec):
        monkeypatch.setattr(supermarkets, "at", lambda lat, lon: rec)
    return put


def _zone():
    return classify.zone_rules("meiggs_republica")


def test_classification_follows_the_store(store):
    store(brand="jambo", format="big", chain="jumbo")
    assert classify.archetype_of(_b(cls="retail"), _zone(), 30.0, None) == "jambo"
    assert classify.family_of("jambo", _b(), "centro") == "own"
    store(brand="liber", format="box", chain="unimarc")
    assert classify.archetype_of(_b(), _zone(), 30.0, None) == "liber"
    assert classify.family_of("liber", _b(), "centro") == "chain"          # another chain: blank fascia
    store(brand="liber", format="express", chain="lider")
    assert classify.archetype_of(_b(), _zone(), 30.0, None) not in ("liber", "jambo")


def test_design_is_deterministic_one_storey_and_ours():
    for name, h in (("jambo", 9.0), ("liber", 6.5)):
        for i in range(30):
            for fam in ("own", "chain"):
                d1 = design.make(name, _b(seed=i / 30, floors=1), fam)
                assert d1 == design.make(name, _b(seed=i / 30, floors=1), fam)
                assert d1.floors == 1 and d1.height == h and d1.family == fam
                assert d1.ground_band.startswith(name) and d1.side_band.startswith(name)
    assert design.make("jambo", _b(floors=1), "own").side_bands == ("jambo_side", "jambo_dock")   # the back may have docks
    assert supermarkets.EXPRESS_BAND in atlas.sheets()["bne_urbiq_scl_super"]["bands"]


def test_no_real_brand_in_the_drawn_wordmarks():
    src = (ROOT / "packs" / "scl" / "code" / "bands" / "super.py").read_text(encoding="utf-8")
    assert set(re.findall(r'wordmark\(c, "([^"]+)"', src)) == {"Jambo", "Liber"}
    sheet = (ROOT / "packs" / "scl" / "sheets" / "bne_urbiq_scl_super.yaml").read_text(encoding="utf-8")
    assert not BRANDS.search("\n".join(ln for ln in sheet.splitlines() if not ln.lstrip().startswith("#")))
    for n in ("jambo", "liber"):
        assert not BRANDS.search(" ".join(str(f) for f in design.archetypes()[n]["families"]))
