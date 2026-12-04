"""The automatic mix check: do the types a zone really got match the mix rules.yaml declares for it, and if not, which
step took the buildings? Pure: it works on records of what classify() decided (tools/check_mixes.py makes them from the
area's footprints).

A record is {arch, zone (index into rules.yaml `zones`), comuna, step, global, tier, nb, fallback, declared}, the trace
urbiq.classify.classify fills plus the archetype it gave; `declared` is the zone's mix for that building (after the
neighbourhood's weights). Checks, with their numbers from rules.yaml `mix_check:`:
    share     a type's output share is more than `tolerance` off the share the declared mixes give (the mixes of
              the buildings' own floors tiers added up), in a zone type with at least `min_n` buildings
    dominant  one type is above `max_share` of a zone type (unless the declared mix itself says so)
    fallback  a comuna with at least `min_n` buildings has more than `max_fallback` of them decided by the fallback:
              the `unknown:` rows (no floors anywhere) or `default_zone` (no zone polygon)
A failure is listed as allowed when `mix_check: allow:` has an entry for its zone type or comuna (and check) with a reason.
"""
from collections import Counter
from dataclasses import dataclass

OVERRIDES = ("global", "heritage", "supermarket")     # steps that take a building away from the zone's mix


@dataclass
class Failure:
    check: str          # share | dominant | fallback
    zone: str           # zone type label, or the comuna for `fallback`
    type: str           # archetype ("" for fallback)
    got: float
    want: float
    n: int
    steps: str          # who took the buildings
    allowed: str = ""   # the reason of the allow entry, if any

    def __str__(self) -> str:
        what = {"share": f"{self.type} is {self.got:.0%} of {self.n} buildings, the declared mix gives {self.want:.0%}",
                "dominant": f"{self.type} is {self.got:.0%} of {self.n} buildings, over the {self.want:.0%} limit",
                "fallback": f"{self.got:.0%} of {self.n} buildings decided by the fallback rows, over the {self.want:.0%} limit"}
        return f"[{self.check}] {self.zone}: {what[self.check]}. {self.steps}"


def label(entry: dict) -> str:
    return entry["id"] + (f" ({', '.join(entry['comuna'])})" if "comuna" in entry else "")


def step_name(rec: dict, rules: dict) -> str:
    s = rec["step"]
    if s == "global":
        when = ", ".join(f"{k}: {v}" for k, v in rules["global"][rec["global"]]["when"].items())
        return f"global rule {rec['global']} ({when[:70]})"
    if s in ("zone", "unknown"):
        mix = "the zone mix" if s == "zone" else "the zone's unknown rows"
        tier = f", {rec['tier']} floors" if rec.get("tier") else ""
        return f"neighbourhood {rec['nb']} ({mix}{tier})" if rec.get("nb") else f"{mix}{tier}"
    return s


def _steps(recs: list, rules: dict, top: int = 3) -> str:
    n = len(recs)
    c = Counter(step_name(r, rules) for r in recs)
    return "; ".join(f"{k / n:.0%} by {name}" for name, k in c.most_common(top))


def shares(recs: list) -> tuple[Counter, Counter]:
    """(got, want): per type the number of buildings it was given and the number the declared mixes expect."""
    got, want = Counter(r["arch"] for r in recs), Counter()
    for r in recs:
        tot = sum(r["declared"].values())
        for k, w in r["declared"].items():
            want[k] += w / tot
    return got, want


def check(records: list, rules: dict) -> list[Failure]:
    """Every failure of the mix check, allowed ones included (their `allowed` holds the reason)."""
    mc = rules["mix_check"]
    out: list[Failure] = []
    by_zone: dict = {}
    for r in records:
        if r.get("arch") and r.get("declared"):
            by_zone.setdefault(r["zone"], []).append(r)
    for zi, recs in sorted(by_zone.items()):
        n = len(recs)
        if n < mc["min_n"]:
            continue
        lab = label(rules["zones"][zi])
        got, want = shares(recs)
        for t in sorted(set(got) | set(want)):
            g, w = got[t] / n, want[t] / n
            if abs(g - w) > mc["tolerance"]:
                taken = [r for r in recs if r["arch"] == t] if g > w else [r for r in recs if r["step"] in OVERRIDES]
                head = "taken by" if g > w else "the buildings that left the mix went to"
                out.append(Failure("share", lab, t, g, w, n, f"{head}: {_steps(taken, rules)}" if taken else "", ""))
            if g > mc["max_share"] and w <= mc["max_share"]:
                out.append(Failure("dominant", lab, t, g, mc["max_share"], n,
                                   "taken by: " + _steps([r for r in recs if r["arch"] == t], rules), ""))
    by_comuna: dict = {}
    for r in records:
        if r.get("arch") and r.get("comuna"):
            by_comuna.setdefault(r["comuna"], []).append(r)
    for com, recs in sorted(by_comuna.items()):
        fb = [r for r in recs if r["step"] == "unknown" or r.get("fallback")]
        if len(recs) >= mc["min_n"] and len(fb) / len(recs) > mc["max_fallback"]:
            out.append(Failure("fallback", com, "", len(fb) / len(recs), mc["max_fallback"], len(recs),
                               f"the fallback rows decided {len(fb)} of them", ""))
    for f in out:
        for a in mc.get("allow") or ():
            ids = {f.zone, f.zone.split(" (")[0]}
            if a["zone"] in ids and a.get("check", f.check) == f.check:
                f.allowed = a["reason"]
    return out
