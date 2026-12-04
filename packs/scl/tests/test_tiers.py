"""BNE_URBIQ_TIER=simple: only the landmarks of packs/scl/tiers.yaml, and no Metro. Unset, everything is drawn."""
import numpy as np
import pytest
import yaml

from urbiq import landmarks, switches, tiers
from urbiq.atlas import ASSETS
import test_metro


def _list(monkeypatch, keys):
    monkeypatch.setattr(tiers, "_doc", lambda: {"simple": {"landmarks": list(keys)}})


def test_the_file_lists_real_landmarks():
    doc = yaml.safe_load((ASSETS / "tiers.yaml").read_text(encoding="utf-8"))
    assert set(doc) == {"simple"} and set(doc["simple"]) == {"landmarks"}
    picked = doc["simple"]["landmarks"] or []
    assert picked and len(picked) == len(set(picked))
    assert set(picked) <= set(landmarks.keys())


def test_unset_draws_every_landmark(monkeypatch):
    monkeypatch.delenv("BNE_URBIQ_TIER", raising=False)
    _list(monkeypatch, [])
    assert len(landmarks.keys()) > 40 and switches.tier() == "" and "BNE_URBIQ_TIER" not in switches.active()


def test_a_landmark_off_the_list_is_not_drawn_in_simple(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_TIER", "simple")
    every = landmarks._every()
    keep, gone = list(every)[:1], list(every)[1]
    _list(monkeypatch, keep)
    assert landmarks.keys() == tuple(keep) and gone not in landmarks.keys()
    la, lo = every[gone]["match"]
    assert landmarks.match(la, lo) is None              # its footprint is an ordinary building
    assert (gone, la, lo) not in landmarks.points()
    la, lo = every[keep[0]]["match"]
    assert landmarks.match(la, lo) == keep[0]           # a listed one still matches
    _list(monkeypatch, [])
    assert landmarks.keys() == ()


def test_no_metro_in_simple(monkeypatch):
    mod, saved = test_metro._load()
    try:
        frame = test_metro.Frame()
        ground = lambda xy: np.full(len(np.atleast_2d(xy)), 550.0)
        tiles = [(tx, ty) for tx in range(-2, 3) for ty in range(-2, 3)]
        monkeypatch.delenv("BNE_URBIQ_TIER", raising=False)
        drawn = [t for t in tiles if mod.with_metro(None, frame, *t, ground) is not None]
        assert drawn                                    # the Metro is there without the tier
        monkeypatch.setenv("BNE_URBIQ_TIER", "simple")
        assert all(mod.with_metro(None, frame, *t, ground) is None for t in tiles)
    finally:
        import sys
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
