"""adapter/bridges.py: the Mapocho railing in place of upstream's parapets, only in the area, skip lists honoured."""
import importlib.util
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from urbiq.pack import ROOT


class Frame:
    lat0, lon0 = -33.4354, -70.6389            # Puente Purisima

    def enu_to_geodetic(self, e, n, h):
        return self.lat0 + np.asarray(n) / 111320.0, self.lon0 + np.asarray(e) / 92900.0, h


@pytest.fixture(scope="module")
def br():
    saved = {k: sys.modules.get(k) for k in ("santiago", "dnp")}
    sys.modules["santiago"] = types.SimpleNamespace(ON=True)
    sys.modules["dnp"] = types.SimpleNamespace(hypot=np.hypot)
    spec = importlib.util.spec_from_file_location("sclbridges_test", ROOT / "adapter" / "bridges.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    for k, m in saved.items():
        if m is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = m


def _deck(fid, y0):
    x = np.linspace(-20, 20, 21)
    n = np.c_[x, np.full_like(x, y0), np.full_like(x, 572.0)]
    chunk = {"deck": True, "fid": fid, "n": n.tolist(), "w": 7.0}
    runs = [{"mid": n[:, :2], "edge": n[:, :2] + [0, s * 3.95], "out": np.tile([0.0, s], (21, 1)), "z": n[:, 2],
             "deck": 0, "ends": []} for s in (1, -1)]
    return chunk, runs


def _tags(tags):
    return lambda frame, md, fids, xy: tags


def test_outside_the_area_nothing_changes(br):
    chunk, runs = _deck("a", 0.0)
    keep, ours = br.split(Frame(), runs, [chunk], in_area=lambda la, lo: np.zeros(len(la), bool))
    assert keep is runs and ours == []
    mesh = (np.zeros((3, 3)), np.array([[0, 1, 2]]), np.zeros((3, 2)), ["bne_bridge_concrete"], np.array([0]))
    assert br.dress(mesh, ours, (0, 0, 0)) is mesh


def test_in_the_area_the_railing_replaces_the_parapets(br):
    chunk, runs = _deck("a", 0.0)
    keep, ours = br.split(Frame(), runs, [chunk], in_area=lambda la, lo: np.ones(len(la), bool),
                          ways=_tags({"a": ("secondary", 26103755)}))
    assert keep == [] and len(ours) == 2
    base = (np.zeros((3, 3)), np.array([[0, 1, 2]]), np.zeros((3, 2)), ["bne_bridge_concrete", "bne_bridge_asphalt"],
            np.array([1]))
    P, T, UV, mats, M = br.dress(base, ours, (0.0, 0.0, 500.0))
    assert mats[:2] == base[3] and "bne_urbiq_scl_rejas" in mats
    assert T.max() < len(P) and len(M) == len(T)
    bars = T[M == mats.index("bne_urbiq_scl_rejas")]
    z = P[bars.ravel(), 2]
    assert np.isclose(z.min(), 72.2) and np.isclose(z.max(), 73.3)     # 0.2-1.3 m over the deck, relative to origin
    conc = P[T[M == mats.index("bne_bridge_concrete")].ravel()]
    assert conc[:, 2].max() == pytest.approx(73.4)                     # the pillars
    # every concrete face looks away from its box's middle (closed boxes): the plinth's top looks up
    a = P[T[:, 0]]
    nrm = np.cross(P[T[:, 1]] - a, P[T[:, 2]] - a)
    top = (M == 0) & np.isclose(P[T].mean(1)[:, 2], 72.35) & (np.abs(nrm[:, 2]) > 1e-9)
    assert top.any() and (nrm[top, 2] > 0).all()


def test_skipped_ways_and_motorways_keep_upstream_parapets(br, monkeypatch):
    ca, ra = _deck("a", 0.0)
    cb, rb = _deck("b", 60.0)
    cfg = dict(br.config(), skip_ways={207815697})
    monkeypatch.setattr(br, "config", lambda: cfg)
    keep, ours = br.split(Frame(), ra + rb, [ca, cb], in_area=lambda la, lo: np.ones(len(la), bool),
                          ways=_tags({"a": ("primary", 207815697), "b": ("motorway", 1)}))
    assert ours == [] and keep == ra + rb
