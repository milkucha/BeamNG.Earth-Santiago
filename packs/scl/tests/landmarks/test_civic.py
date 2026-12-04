"""The civic landmarks of the Centro (bellas_artes ... ariztia; bands in packs/scl/code/bands/lm_civic.py) on their live
map outlines (tests/fixtures/landmarks_civic_live.json, from tools/landmark_live.py): each outline holds its match
point and is the outline the adapter matches (vertex mean, area), each model draws on it within budget with its
front where the YAML says, the heights are the references', and the bands are the lm_civic sheets'."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from urbiq import atlas, landmarks, mesh
from urbiq.landmarks import pieces
from urbiq.landmarks.frame import Frame, bearing_normal
from urbiq.model import Building

CIVIC = ("bellas_artes", "correo_central", "museo_historico", "municipalidad", "ex_congreso", "teatro_municipal",
         "san_agustin", "bolsa", "palacio_errazuriz", "ariztia")
LIVE = json.loads((Path(__file__).parents[1] / "fixtures" / "landmarks_civic_live.json").read_text(encoding="utf-8"))
BASE, BOTTOM = 10.0, 8.5
# key: (min, max) of the model's top, m (refs.md in MAIN/data/landmark_refs/nNN_<key>/)
TOPS = {"bellas_artes": (27.0, 32.0), "correo_central": (19.0, 22.0), "museo_historico": (27.0, 32.0),
        "municipalidad": (18.0, 22.0), "ex_congreso": (20.0, 24.0), "teatro_municipal": (19.0, 26.0),
        "san_agustin": (26.0, 31.0), "bolsa": (29.0, 34.0), "palacio_errazuriz": (12.0, 14.5),
        "ariztia": (48.0, 53.0)}


def local(key):
    """The live outline in metres round its match point (open ring)."""
    lat, lon = landmarks.entry(key)["match"]
    ll = np.asarray(LIVE[key], float)[:-1]
    kx = 111320.0 * math.cos(math.radians(lat))
    return np.column_stack([(ll[:, 0] - lon) * kx, (ll[:, 1] - lat) * 111320.0])


def inside(r, x, y):
    n = len(r)
    c = False
    for i in range(n):
        (x0, y0), (x1, y1) = r[i], r[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def drawn(key, ring, lod):
    s = mesh.RecordingSink()
    d = landmarks.design(key, Building(ring=ring, lat=-33.44, lon=-70.65, seed=0.4))
    landmarks.draw(s, ring, d, BASE, BOTTOM, lod)
    return s, d


@pytest.mark.parametrize("key", CIVIC)
def test_live_outline_is_the_matched_one(key):
    r = local(key)
    e = landmarks.entry(key)
    assert np.abs(r.mean(0)).max() < 0.5, key                 # the match point is the vertex mean (adapter's cx, cy)
    assert inside(r, 0.0, 0.0), key                           # ... and inside the outline (landmark_of)
    area = abs(float(np.dot(r[:, 0], np.roll(r[:, 1], -1)) - np.dot(np.roll(r[:, 0], -1), r[:, 1]))) / 2
    assert abs(area - e["area_m2"]) < 0.03 * e["area_m2"], (key, area)
    assert landmarks.match(*e["match"]) == key
    for k2, la, lo in landmarks.points():                     # no other landmark's point falls in this outline
        if k2 != key:
            kx = 111320.0 * math.cos(math.radians(e["match"][0]))
            assert not inside(r, (lo - e["match"][1]) * kx, (la - e["match"][0]) * 111320.0), (key, k2)


@pytest.mark.parametrize("key", CIVIC)
def test_draws_on_its_live_outline(key):
    r = local(key)
    full, d = drawn(key, r, "full")
    lite, _ = drawn(key, r, "lite")
    coll, _ = drawn(key, r, "collision")
    assert 0 < lite.tri_count <= 300 and lite.tri_count < full.tri_count <= 1500, (key, full.tri_count, lite.tri_count)
    assert coll.tri_count > 0 and max(coll.P[2::3]) >= BASE + landmarks.height(key) - 1e-6
    p, fr = landmarks.prepared(key, r, d)
    nb = bearing_normal(landmarks.entry(key)["bearing"])
    assert fr.n[0] * nb[0] + fr.n[1] * nb[1] > 0.9, key
    P = np.array(full.P).reshape(-1, 3)
    assert np.isfinite(P).all()


@pytest.mark.parametrize("key", CIVIC)
def test_heights_from_the_references(key):
    lo, hi = TOPS[key]
    assert lo <= landmarks.height(key) <= hi, (key, landmarks.height(key))


def test_bands_are_the_civic_sheets():
    mine = {b for m, s in atlas.sheets().items() if m.startswith("bne_urbiq_scl_lm_civic_") for b in s.get("bands", {})}
    assert len(mine) == 31
    shared = {"mo_balustrade"}
    for key in CIVIC:
        for p in landmarks.entry(key)["parts"]:
            assert p["type"] in pieces.PIECES
            names = [n for v in (p.get("faces") or {}).values() for n in ([v] if isinstance(v, str) else v)]
            names += [p[f] for f in ("band",) if p.get(f)]
            for n in names:
                if n.startswith("@"):
                    pieces.material(n[1:])
                else:
                    assert n in mine | shared, (key, n)
