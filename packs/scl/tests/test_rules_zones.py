"""rules.yaml covers every zone type zoning.yaml can make, and names only archetypes (and families) that exist."""
import yaml

from urbiq import classify, design
from urbiq.atlas import ASSETS


def _zoning():
    return yaml.safe_load((ASSETS / "zoning.yaml").read_text(encoding="utf-8"))


def test_every_zone_type_has_rules():
    z = _zoning()
    types = {c["id"] for c in z["corridor"]} | {t["type"] for t in z["open"]["types"]}
    have = {r["id"] for r in classify.rules()["zones"]}
    assert not types - have, f"zone types without a rules.yaml entry: {types - have}"
    assert classify.rules()["default_zone"] in have


def test_every_rule_names_an_existing_archetype():
    r, names = classify.rules(), design.archetypes()
    used = {a for g in r["global"] for a in g["pick"]} | set(r["heritage"]["pick"]) | set(r.get("families") or {})
    for z in r["zones"]:
        for mix in [*z["known"].values(), *(u["pick"] for u in z["unknown"]), *z.get("avenue", {}).values()]:
            used |= set(mix)
    assert not used - set(names), f"unknown archetypes: {used - set(names)}"
    for arch, rows in (r.get("families") or {}).items():
        have = {f["name"] for f in names[arch]["families"]}
        for row in rows:
            assert set(row["pick"]) <= have, (arch, set(row["pick"]) - have)


def test_every_zone_has_all_tiers():
    for z in classify.rules()["zones"]:
        assert set(z["known"]) >= {"low", "mid", "high", "tower"}, z["id"]
