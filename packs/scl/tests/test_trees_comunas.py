"""The tree mix by comuna (adapter/space.py, trees.yaml) and the small street / native tree models."""
import json

import numpy as np
import shapely
import yaml
from shapely.geometry import box

from urbiq import pack
from urbiq.space_kit import ASSETS, trees
from test_space_integration import FORESTAL, GROUPS, space  # noqa: F401  (the fixture)

DOC = yaml.safe_load((pack.root() / "space/trees.yaml").read_text(encoding="utf-8"))


def test_every_comuna_has_a_mix_of_known_groups(space):  # noqa: F811
    comunas = yaml.safe_load((pack.root() / "area.yaml").read_text(encoding="utf-8"))["comunas"]
    assert set(comunas) <= set(DOC["mix"])
    known = set(GROUPS) | set(space.TREE_GROUPS)
    for z, m in DOC["mix"].items():
        assert set(m) <= known, z
    assert "east" not in DOC["mix"] and "east_lon" not in DOC


def test_comunas_at_skips_unnamed_zones(space, monkeypatch):  # noqa: F811
    props = [{"id": "centro", "comuna": None}, {"id": "a", "comuna": "Providencia"}, {"id": "b", "comuna": "Ñuñoa"}]
    geoms = [box(0, 0, 2, 2), box(0, 0, 1, 2), box(1, 0, 3, 2)]
    monkeypatch.setattr(space.area, "zones", lambda open_=False: (props, shapely.STRtree(geoms)))
    got = space.comunas_at(np.array([1., 1., 1., 5.]), np.array([.5, 1.5, 2.5, 5.]))
    assert got.tolist() == ["Providencia", "Ñuñoa", "Ñuñoa", None]


def test_tree_mix_follows_the_comuna(space, monkeypatch):  # noqa: F811
    names = list(GROUPS) + list(space.TREE_GROUPS)
    n = 3000
    rng = np.random.default_rng(2)
    lat, lon = -33.60 + rng.uniform(-2e-2, 2e-2, n), -70.58 + rng.uniform(-2e-2, 2e-2, n)   # Puente Alto-ish
    shares = {}
    for c in ("Puente Alto", "Providencia"):
        monkeypatch.setattr(space, "comunas_at", lambda la, lo, c=c: np.full(len(la), c, object))
        g = space.tree_groups(lat, lon)
        assert (g == space.tree_groups(lat, lon)).all()
        got = {names[i] for i in g}
        assert got <= set(DOC["mix"][c]), c
        shares[c] = {k: float(np.mean([names[i] == k for i in g])) for k in ("scl_street", "scl_jacaranda")}
    assert shares["Puente Alto"]["scl_street"] > .45 > shares["Providencia"]["scl_street"]
    assert shares["Providencia"]["scl_jacaranda"] > 2 * shares["Puente Alto"]["scl_jacaranda"]


def test_new_groups_heights_and_materials():
    sp = trees.spec()
    for g in ("scl_street", "scl_native"):
        assert len(DOC["groups"][g]) >= 3
        for path, h in DOC["groups"][g]:
            assert sp[path.rsplit("/", 1)[1]]["height"] == h
    # main.materials.json keeps every tree material (a kit-only regenerate once dropped them)
    mats = json.loads((ASSETS / "main.materials.json").read_text(encoding="utf-8"))
    for name, s in sp.items():
        for tex in {s["bark"], s["leaf"], s.get("leaf_green", s["leaf"])}:
            assert trees.P + tex in mats, (name, tex)
            assert (ASSETS / f"{tex}.color.png").is_file(), tex
