"""The brand layer (urbiq/brands.py, assets/brands.yaml, decision 021): a chain's sign shows a parody name on a
brand-adjacent board, never the real name; every key of the table changes what is drawn (or is listed in DOC_ONLY with
the reason); a chain store's board goes on its fascia; Liber and Jambo wear their brand-adjacent colours."""
import copy
import json

import numpy as np
import pytest
import yaml
from PIL import Image

from urbiq import brands, supermarkets
from urbiq.mesh.sinks import RecordingSink
from urbiq.signs import sign
from urbiq.textures import sheets

DOC = yaml.safe_load(brands.BRANDS_YAML.read_text(encoding="utf-8"))
DOC_ONLY = {
    "id": "the brand's unique name (tests check it is unique); it is copied into the sign record as `brand`, nothing reads it",
    "wikidata": "OSM brand:wikidata, provenance: signs.json carries no brand tag, a sign is matched by the name it shows",
}

RING = [(0.0, 0.0), (36.0, 0.0), (36.0, 30.0), (0.0, 30.0)]
FACADE = [True, False, False, False]


def _rec(name, **kw):
    return {"name": name, "dx": 0.0, "dy": -15.0, "nx": 0.0, "ny": -1.0, "w": 36.0, "px": 0.0, "py": -15.0, **kw}


def _draw(name, gh=6.5, fascia=None):
    texts = []
    real = sign.text_layout
    sign.text_layout = lambda n, w, h, seed=None: (texts.append(n), real(n, w, h, seed))[1]
    try:
        s = RecordingSink()
        sign.draw(s, RING, FACADE, RING, (_rec(name),), 0.0, gh, fascia)
    finally:
        sign.text_layout = real
    return s, texts


def _board_z(s):
    z = s.P[2:12:3]
    return min(z), max(z)


def _colours(s):
    return sorted({tuple(round(x, 4) for x in s.C[i:i + 3]) for i in range(0, len(s.C), 12)})


@pytest.fixture
def table(monkeypatch, tmp_path):
    """use(doc): the brand layer reads `doc` instead of assets/brands.yaml."""
    def use(doc):
        p = tmp_path / "brands.yaml"
        p.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        monkeypatch.setattr(brands, "BRANDS_YAML", p)
        brands.table.cache_clear()
    yield use
    brands.table.cache_clear()


def _doc():
    return copy.deepcopy(DOC)


def _brand(doc, bid):
    return next(r for r in doc["brands"] if r["id"] == bid)


# ------------------------------------------------------------------------------------------------ the table

def test_table_covers_the_top_brands():
    ids = [b.id for b in brands.table()[2]]
    assert len(ids) == len(set(ids)) >= 30
    for must in ("cruz_verde", "lider", "salcobrand", "castano", "oxxo", "santa_isabel", "starbucks", "copec",
                 "mcdonalds", "kfc", "subway", "burger_king", "unimarc", "tottus", "jumbo"):
        assert must in ids


def test_a_parody_is_never_a_real_name():
    """No parody is, or starts with, any brand's real name; Liber and Jambo are the user's own (their `names`
    list the parody on purpose, so signs the pipeline already renamed stay one brand)."""
    idx = brands.table()[0]
    own = {"lider", "jumbo"}
    for b in brands.table()[2]:
        m = brands.match(b.parody)
        assert m is None or (b.id in own and m.id == b.id), (b.parody, m)
        key = "".join(brands._words(b.parody))
        for alias, owner in idx.items():
            if owner.id in own or not alias:
                continue
            assert alias not in key, (b.parody, alias)


def test_names_are_matched_by_their_leading_words():
    m = lambda n: (brands.match(n) or brands.Brand("", "", (), (), None, None)).id            # noqa: E731
    assert m("Farmacias Cruz Verde") == m("CRUZ VERDE Express") == m("Cruz  Verde") == "cruz_verde"
    assert m("BancoEstado") == m("Banco Estado Express") == "banco_estado"
    assert m("Farmacias del Dr. Simi") == "simi" and m("Supermercado Mayorista 10") == "mayorista_10"
    assert m("McDonald's") == "mcdonalds" and m("Líder Express") == "lider"
    assert m("Cruz Roja") == m("Café Cruz Verde") == m("Almacén Don Pepe") == ""             # an independent shop


# ------------------------------------------------------------------------------------------------ what is drawn

def test_no_real_brand_name_is_drawn():
    own = {"lider", "jumbo"}
    idx = brands.table()[0]
    for r in DOC["brands"]:
        for real in (r["osm"], *r.get("names", ())):
            s, texts = _draw(real)
            assert texts == [r["parody"]], (real, texts)
            if r["id"] in own:
                continue
            key = "".join(brands._words(" ".join(texts)))
            assert not any(a in key for a, o in idx.items() if o.id not in own), (real, texts)


def test_signs_in_the_data_never_show_a_table_brand():
    p = sign.SIGNS_JSON
    if not p.exists():
        pytest.skip("packs/scl/signs/signs.json not built")
    n = 0
    for r in json.loads(p.read_text(encoding="utf-8"))["signs"]:
        d = brands.dress(r)
        m = brands.match(d["name"])
        assert m is None or m.parody == d["name"], (r["name"], d["name"])
        n += d is not r
    assert n > 2000                                    # the layer reaches the data: thousands of signs are dressed


def test_a_branded_board_has_the_brand_colours_and_an_accent_bar():
    s, _ = _draw("Cruz Verde")
    b = brands.match("Cruz Verde")
    assert b.board in _colours(s) and b.ink in _colours(s) and b.accent in _colours(s)
    plain, _ = _draw("Ferretería Don Pepe")
    assert b.board not in _colours(plain)


def test_stock_signs_of_independent_shops_are_untouched():
    rec = _rec("Panadería Don Pepe")
    assert brands.dress(rec) is rec


# ------------------------------------------------------------------------------------------------ every key counts

def _declared():
    return {"generic", "brands"} | {k for r in DOC["brands"] for k in r}


def test_every_key_is_probed_or_documented():
    probed = {"generic", "brands", "osm", "names", "parody", "board", "ink", "accent", "store"}
    assert not _declared() - probed - set(DOC_ONLY)
    assert not probed & set(DOC_ONLY)
    assert not set(DOC_ONLY) - _declared()


def test_generic_changes_the_match(table):
    assert brands.match("Farmacias Cruz Verde").id == "cruz_verde"
    d = _doc()
    d["generic"] = []
    table(d)
    assert brands.match("Farmacias Cruz Verde") is None


def test_osm_names_parody_change_the_text_drawn(table):
    d = _doc()
    _brand(d, "oxxo")["osm"] = "Oxxo Gas"
    _brand(d, "oxxo")["names"] = ["Tienda Oxx"]
    _brand(d, "oxxo")["parody"] = "Oxxito"
    table(d)
    assert _draw("Oxxo Gas")[1] == ["Oxxito"] and _draw("Tienda Oxx")[1] == ["Oxxito"]
    assert _draw("Oxxo")[1] == ["Oxxo"]                # (no longer a name of the brand: drawn as it is)


def test_board_ink_accent_change_the_colours_drawn(table):
    before = _colours(_draw("Oxxo")[0])
    full_n = _draw("Oxxo")[0].n
    for key, hexv in (("board", "#102030"), ("ink", "#203040"), ("accent", "#304050")):
        d = _doc()
        _brand(d, "oxxo")[key] = hexv
        table(d)
        after = _colours(_draw("Oxxo")[0])
        want = brands._rgb(hexv)
        assert after != before and want in after, key
    d = _doc()
    del _brand(d, "oxxo")["accent"]
    table(d)
    assert brands.match("Oxxo").accent is None
    assert _draw("Oxxo")[0].n == full_n - 4                     # no accent: no bar, one quad fewer


def test_store_decides_which_sign_goes_on_the_fascia(table):
    f = {"store": "santa isabel", **supermarkets.FASCIA["liber"]}
    on, _ = _draw("Santa Isabel", fascia=f)
    top, _ = _draw("Santa Isabel")
    lo, hi = _board_z(on)
    assert supermarkets.FASCIA["liber"]["z0"] <= lo < hi <= supermarkets.FASCIA["liber"]["z1"]
    assert _board_z(top)[1] == pytest.approx(6.3)      # (no fascia: the top of the wall, as before)
    assert _board_z(_draw("Cruz Verde", fascia=f)[0])[1] == pytest.approx(6.3)      # another shop's sign stays up there
    d = _doc()
    _brand(d, "santa_isabel")["store"] = "unimarc"
    table(d)
    assert _board_z(_draw("Santa Isabel", fascia=f)[0])[1] == pytest.approx(6.3)


def test_the_fascia_board_sits_in_the_entrance_repeat():
    f = {"store": "tottus", **supermarkets.FASCIA["jambo"]}
    s, _ = _draw("Tottus", gh=9.0, fascia=f)
    xs = s.P[0:12:3]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(18.0)       # a 36 m wall: one repeat of 45 m stretched to it, centred
    f2 = supermarkets.FASCIA["jambo"]
    assert max(xs) - min(xs) <= f2["w"] * 36.0 / f2["w_m"]


# ------------------------------------------------------------------------------------------------ the textures

def _slots(tmp_path, scale=0.125):
    sheets.build(tmp_path, ["bne_urbiq_scl_super"], scale, log=None)
    a = np.asarray(Image.open(tmp_path / "bne_urbiq_scl_super.color.png")).astype(int)
    h = a.shape[0] // 8
    return [a[i * h:(i + 1) * h] for i in range(8)]


def _share(slot, test):
    r, g, b = slot[..., 0], slot[..., 1], slot[..., 2]
    return float(test(r, g, b).mean())


def test_liber_is_blue_and_jambo_green_with_accents(tmp_path):
    names = list(yaml.safe_load((supermarkets.ASSETS / "sheets" / "bne_urbiq_scl_super.yaml").read_text(encoding="utf-8"))["bands"])
    sl = dict(zip(names, _slots(tmp_path, 0.25)))
    blue = lambda r, g, b: (b > r + 60) & (b > g + 25)                                           # noqa: E731
    green = lambda r, g, b: (g > r + 50) & (g > b + 30)                                          # noqa: E731
    yellow = lambda r, g, b: (r > 200) & (g > 170) & (b < 110)                                   # noqa: E731
    orange = lambda r, g, b: (r > 200) & (110 < g) & (g < 160) & (b < 80)                        # noqa: E731
    assert _share(sl["liber_front"], blue) > 0.01 and _share(sl["liber_front"], yellow) > 0.0005
    assert _share(sl["jambo_front"], green) > 0.01 and _share(sl["jambo_front"], orange) > 0.001
    assert _share(sl["jambo_front"], yellow) > 0.0003
    for n in ("liber_front_plain", "jambo_front_plain", "liber_side", "jambo_side", "super_express"):
        assert _share(sl[n], blue) < 0.002 and _share(sl[n], green) < 0.002, n               # a chain store carries no brand hue


def test_fascia_numbers_move_the_texture(tmp_path, monkeypatch):
    from urbiq.textures.bands import super as sup
    a = _slots(tmp_path / "a")[5]
    monkeypatch.setitem(sup.FASCIA, "liber", {**supermarkets.FASCIA["liber"], "z0": 3.0})
    b = _slots(tmp_path / "b")[5]
    assert not np.array_equal(a, b)


# ------------------------------------------------------------------------------------------------ the classifier and the mesher

def _store(monkeypatch, chain, fmt="box"):
    monkeypatch.setattr(supermarkets, "at", lambda lat, lon: {"brand": "liber", "format": fmt, "chain": chain})


def test_classify_gives_a_chain_store_its_fascia_and_an_own_store_none(monkeypatch):
    from urbiq import classify
    from urbiq.model import Building
    ring = np.array([[0.0, 0.0], [60.0, 0.0], [60.0, 80.0], [0.0, 80.0]])
    b = Building(ring=ring, lat=-33.44, lon=-70.65, seed=0.37)
    _store(monkeypatch, "santa isabel")
    d = classify.classify(b)
    assert d.archetype == "liber" and d.extras["fascia"] == {"store": "santa isabel", **supermarkets.FASCIA["liber"]}
    _store(monkeypatch, "lider")
    assert "fascia" not in classify.classify(b).extras
    monkeypatch.setattr(supermarkets, "at", lambda lat, lon: {"brand": "jambo", "format": "big", "chain": "tottus"})
    assert classify.classify(b).extras["fascia"]["store"] == "tottus"


def test_the_mesher_puts_the_chain_board_on_the_fascia():
    from urbiq import design, mesh
    from urbiq.model import Building
    ring = np.array([[0.0, 0.0], [50.0, 0.0], [50.0, 36.0], [0.0, 36.0]])
    d = design.make("liber", Building(ring=ring, lat=-33.44, lon=-70.65, seed=0.37, floors=1), "chain")
    zs = {}
    for fascia in (None, {"store": "santa isabel", **supermarkets.FASCIA["liber"]}):
        d.extras["signs"] = (_rec("Santa Isabel", dy=-18.0, py=-18.0, w=50.0),)
        d.extras["fascia"] = fascia
        s = RecordingSink()
        mesh.draw(s, ring, d, 0.0, 0.0)
        k = s.materials.index("bne_urbiq_scl_signs")
        tri = next(i for i, m in enumerate(s.M) if m == k)
        zs[bool(fascia)] = sorted({s.P[3 * v + 2] for v in s.T[3 * tri:3 * tri + 3]})
    assert zs[False][-1] == pytest.approx(6.3)
    assert supermarkets.FASCIA["liber"]["z0"] < zs[True][0] < zs[True][-1] < supermarkets.FASCIA["liber"]["z1"]
