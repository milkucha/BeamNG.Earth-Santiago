"""The automatic mix check (urbiq/mixcheck.py): a synthetic zone where a global rule takes the buildings fails for that
reason and passes once the rule is gone; every `mix_check:` key changes the verdict; the real classify() fills the trace."""
import copy

import numpy as np
import pytest

from urbiq import area, classify, mixcheck
from urbiq.model import Building

MC = {"tolerance": 0.10, "max_share": 0.70, "max_fallback": 0.50, "min_n": 50, "allow": []}
RULES = {"zones": [{"id": "z", "known": {}}],
         "global": [{"when": {"cls": ["x"]}, "pick": {"shed": 1}}, {"when": {"use": ["housing"], "min_floors": 3}, "pick": {"shed": 1}}],
         "mix_check": MC}


def recs(n=200, took=0.0, step="zone", comuna="C", fallback=False):
    """n buildings declared half `a`, half `b`; the first `took` of them are taken by global rule 1 and become `shed`."""
    out = []
    for i in range(n):
        r = {"zone": 0, "comuna": comuna, "declared": {"a": 0.5, "b": 0.5}, "fallback": fallback,
             "arch": "ab"[i % 2], "step": step, "tier": "mid", "nb": None}
        if i < took * n:
            r.update(arch="shed", step="global", **{"global": 1})
        out.append(r)
    return out


def rules(**mc):
    r = copy.deepcopy(RULES)
    r["mix_check"].update(mc)
    return r


def test_a_rule_taking_the_zone_fails_for_that_reason_and_passes_when_fixed():
    bad = mixcheck.check(recs(took=0.75), rules())
    kinds = {(f.check, f.type) for f in bad}
    assert ("dominant", "shed") in kinds and ("share", "shed") in kinds and ("share", "a") in kinds
    shed = next(f for f in bad if f.check == "share" and f.type == "shed")
    assert "z" in shed.zone and shed.got == 0.75 and shed.want == 0.0 and "100% by global rule 1" in shed.steps
    assert "use: ['housing']" in shed.steps
    assert "global rule 1" in next(f for f in bad if f.type == "a").steps      # the buildings that left the mix went there
    assert mixcheck.check(recs(took=0.0), rules()) == []                       # the rule's buildings back in the mix


def test_every_mix_check_key_changes_the_verdict():
    r = recs(took=0.3)
    assert mixcheck.check(r, rules()) and not mixcheck.check(r, rules(tolerance=0.5))
    d = recs(took=0.8)
    assert any(f.check == "dominant" for f in mixcheck.check(d, rules())) and \
        not any(f.check == "dominant" for f in mixcheck.check(d, rules(max_share=0.9)))
    f = recs(step="unknown")
    assert any(x.check == "fallback" for x in mixcheck.check(f, rules())) and \
        not any(x.check == "fallback" for x in mixcheck.check(f, rules(max_fallback=1.0)))
    assert mixcheck.check(recs(n=40, took=0.8), rules()) == [] and mixcheck.check(recs(n=40, took=0.8), rules(min_n=10))
    allow = [{"zone": "z", "check": "dominant", "reason": "all sheds on purpose"}]
    got = {(x.check, bool(x.allowed)) for x in mixcheck.check(d, rules(allow=allow))}
    assert ("dominant", True) in got and ("share", False) in got                 # only the named check is allowed
    assert all(x.allowed for x in mixcheck.check(d, rules(allow=[{"zone": "z", "reason": "r"}])))
    assert mixcheck.check(f, rules(allow=[{"zone": "C", "reason": "r"}]))[0].allowed == "r"     # a comuna name allows a fallback


def test_a_declared_dominant_type_is_not_a_failure():
    r = [{**x, "declared": {"a": 0.9, "b": 0.1}, "arch": "a" if i % 10 else "b"} for i, x in enumerate(recs())]
    assert mixcheck.check(r, rules()) == []


def test_classify_fills_the_trace(monkeypatch):
    monkeypatch.setenv("BNE_URBIQ_OPEN", "on")
    lat, lon = -33.4383, -70.6407
    ring = np.array([[0, 0], [10, 0], [10, 12], [0, 12]], float)
    t: dict = {}
    d = classify.classify(Building(ring=ring, lat=lat, lon=lon, seed=0.3, floors=2), trace=t)
    assert d and t["step"] in ("zone", "heritage", "global") and t["zone_id"] and t["declared"]
    assert classify.rules()["zones"][t["zone"]]["id"] == t["zone_id"]
    t2: dict = {}
    assert classify.classify(Building(ring=ring, lat=lat, lon=lon, seed=0.3, cls="stadium"), trace=t2) is None
    assert t2["step"] == "skip"
    t3: dict = {}
    classify.classify(Building(ring=ring, lat=0.0, lon=0.0, seed=0.3), trace=t3)
    assert t3["step"] == "outside"
    r = copy.deepcopy(classify.rules())
    r["global"].insert(0, {"when": {}, "pick": {"galpon": 1}})
    monkeypatch.setattr(classify, "rules", lambda: r)
    t4: dict = {}
    classify.classify(Building(ring=ring, lat=lat, lon=lon, seed=0.3, floors=2), trace=t4)
    assert t4["step"] == "global" and t4["global"] == 0 and t4["declared"]       # declared even when a rule decided
