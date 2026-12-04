"""Validate a city pack folder (packs/<id>/) against what the engine reads today. Docs: playbook/skills/pack-format.

    validate_pack.py packs/scl                    check the pack
    validate_pack.py packs/scl --since main       also fail if the diff since <ref> touches anything outside
                                                  packs/<id>/, playbook/ or docs/ (the engine-guard)
Exit: 0 ok, 1 invalid (or guard failed), 2 incomplete (only required files missing: a fresh scaffold).
Light by design: keys and references the engine would trip over, not a second engine."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

REQUIRED_FILES = ("area.yaml", "area.json", "rules.yaml", "tiers.yaml")
REQUIRED_DIRS = ("archetypes", "sheets")          # each needs at least one *.yaml
PRIVATE_NAMES = {"known.json", "zones.json", "heritage.json"}
ARCHETYPE_FIELDS = ("label", "floors", "floor_h", "ground_h", "families", "roof", "pitch", "roof_look", "wall",
                    "palette", "cornice", "parapet", "balcony", "setback_top", "continuous")
LICENCE_RE = re.compile(r"ODbL|OpenStreetMap|CC[ -]BY|Open Buildings|Overture", re.I)
GUARD_ALLOWED = ("playbook/", "docs/")


class Report:
    def __init__(self):
        self.missing, self.invalid = [], []

    def miss(self, msg):
        self.missing.append(msg)

    def bad(self, msg):
        self.invalid.append(msg)


def load(path: Path, rep: Report):
    """Parse a yaml/json file; report a parse error and return None."""
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text) if path.suffix in (".json", ".geojson") else yaml.safe_load(text)
    except Exception as e:                                  # noqa: BLE001 - any parse failure is the report
        rep.bad(f"{path.name}: does not parse ({str(e).splitlines()[0][:100]})")
        return None


def check_files(pack: Path, rep: Report) -> dict:
    docs = {}
    for f in REQUIRED_FILES:
        if not (pack / f).is_file():
            rep.miss(f"{f}: required file missing")
        else:
            docs[f] = load(pack / f, rep)
    for d in REQUIRED_DIRS:
        if not list((pack / d).glob("*.yaml")):
            rep.miss(f"{d}/: needs at least one .yaml")
    return docs


def check_private(pack: Path, rep: Report):
    for p in pack.rglob("*"):
        rel = p.relative_to(pack)
        if p.name in PRIVATE_NAMES or (rel.parts and rel.parts[0] == "local"):
            rep.bad(f"{rel.as_posix()}: restricted/private file in the pack (open data only: decision 028)")


def check_licence(pack: Path, rep: Report):
    notes = []
    p = pack / "pack.yaml"
    if p.is_file():
        d = load(p, rep)
        notes.append(str(d.get("attribution", "")) if isinstance(d, dict) else "")
    for f in list(pack.glob("*.json")) + list(pack.glob("*.geojson")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:                                   # noqa: BLE001 - parse errors are reported elsewhere
            continue
        if isinstance(d, dict):
            notes.append(str(d.get("attribution", "")))
    if not any(LICENCE_RE.search(n) for n in notes):
        rep.bad("no open-data licence note: pack.yaml `attribution:` or a GeoJSON `attribution` naming ODbL / "
                "OpenStreetMap / CC BY")


def band_names(pack: Path, rep: Report) -> tuple[set, set]:
    bands, tiles = set(), set()
    for f in sorted((pack / "sheets").glob("*.yaml")):
        d = load(f, rep)
        if not isinstance(d, dict):
            continue
        if "tiles" in d:
            tiles |= set((d.get("tiles") or {}))
        elif d.get("kind") != "bands" or not isinstance(d.get("bands"), dict):
            rep.bad(f"sheets/{f.name}: needs `kind: bands` and a `bands:` mapping")
        else:
            if len(d["bands"]) > 8:
                rep.bad(f"sheets/{f.name}: more than 8 bands")
            for n, b in d["bands"].items():
                if not (isinstance(b, dict) and all(k in b for k in ("h_m", "w_m", "bays"))):
                    rep.bad(f"sheets/{f.name}: band {n} needs h_m, w_m, bays")
                if n in bands:
                    rep.bad(f"sheets/{f.name}: band {n} is on another sheet too")
                bands.add(n)
    return bands, tiles


def check_archetypes(pack: Path, bands: set, tiles: set, rep: Report) -> dict:
    out = {}
    for f in sorted((pack / "archetypes").glob("*.yaml")):
        a = load(f, rep)
        if a is None:
            continue
        w = f"archetypes/{f.name}"
        if not isinstance(a, dict):
            rep.bad(f"{w}: not a mapping")
            continue
        miss = [k for k in ARCHETYPE_FIELDS if k not in a]
        if miss:
            rep.bad(f"{w}: missing field(s) {', '.join(miss)}")
        fams = a.get("families")
        if not isinstance(fams, list) or not fams:
            rep.bad(f"{w}: `families` must be a non-empty list")
            continue
        out[f.stem] = {x.get("name") for x in fams if isinstance(x, dict)}
        for x in fams:
            if not isinstance(x, dict) or not x.get("name"):
                rep.bad(f"{w}: a family has no name")
                continue
            if isinstance(x.get("weight"), bool) or not isinstance(x.get("weight"), (int, float)) or x["weight"] <= 0:
                rep.bad(f"{w}: family {x['name']}: weight must be a number > 0")
            for key in ("ground", "upper", "top", "side"):
                for n in x.get(key) or []:
                    ok = (n[1:] in tiles) if isinstance(n, str) and n.startswith("@") else n in bands
                    if not ok:
                        rep.bad(f"{w}: family {x['name']}: {key} band {n!r} is not in sheets/")
            if not x.get("ground") or not x.get("upper"):
                rep.bad(f"{w}: family {x['name']}: ground and upper must be non-empty")
    return out


def check_rules(docs: dict, archetypes: dict, rep: Report):
    r = docs.get("rules.yaml")
    if r is None:
        return
    if not isinstance(r, dict) or not isinstance(r.get("zones"), list) or "default_zone" not in r:
        rep.bad("rules.yaml: needs `zones:` (list) and `default_zone`")
        return

    def mix(m, where):
        if not isinstance(m, dict):
            rep.bad(f"rules.yaml {where}: a mix must be {{archetype: weight}}")
            return
        for k in set(m) - set(archetypes):
            rep.bad(f"rules.yaml {where}: unknown archetype {k!r}")

    ids = set()
    for z in r["zones"]:
        if not isinstance(z, dict) or "id" not in z:
            rep.bad("rules.yaml: a zone has no id")
            continue
        ids.add(z["id"])
        zw = f"zone {z['id']}"
        for k in ("known", "unknown"):
            if k not in z:
                rep.bad(f"rules.yaml {zw}: missing `{k}`")
        for m in (z.get("known") or {}).values():
            mix(m, zw)
        for u in z.get("unknown") or []:
            mix((u or {}).get("pick"), zw)
        for m in (z.get("avenue") or {}).values():
            mix(m, zw)
    if r["default_zone"] not in ids:
        rep.bad(f"rules.yaml: default_zone {r['default_zone']!r} is not a zone id")
    for i, g in enumerate(r.get("global") or []):
        mix((g or {}).get("pick"), f"global[{i}]")
    for arch, rows in (r.get("families") or {}).items():
        if arch not in archetypes:
            rep.bad(f"rules.yaml families: unknown archetype {arch!r}")
            continue
        for row in rows:
            for fam in set((row or {}).get("pick") or {}) - archetypes[arch]:
                rep.bad(f"rules.yaml families: {arch} has no family {fam!r}")


def check_landmarks(pack: Path, docs: dict, rep: Report):
    keys = set()
    for f in sorted((pack / "landmarks").glob("*.yaml")):
        keys.add(f.stem)
        d = load(f, rep)
        if d is None:
            continue
        if not isinstance(d, dict) or not all(k in d for k in ("name", "match", "parts")) or not isinstance(d["parts"], list):
            rep.bad(f"landmarks/{f.name}: needs name, match and a `parts:` list")
    t = docs.get("tiers.yaml")
    if isinstance(t, dict):
        for tier, body in t.items():
            for k in (body or {}).get("landmarks") or []:
                if k not in keys:
                    rep.bad(f"tiers.yaml {tier}: landmark {k!r} is not a file in landmarks/")
    elif t is not None:
        rep.bad("tiers.yaml: not a mapping")


def check_area(docs: dict, rep: Report):
    a, g = docs.get("area.yaml"), docs.get("area.json")
    if a is not None and not (isinstance(a, dict) and "area" in a):
        rep.bad("area.yaml: needs `area:` (comunas or corridor)")
    if g is not None and not (isinstance(g, dict) and g.get("type") == "FeatureCollection"):
        rep.bad("area.json: not a GeoJSON FeatureCollection")


def check_sources(pack: Path, rep: Report):
    """sources.yaml is optional; when there, its keys, field and source names must be real (pipeline/sources/merge.py)."""
    if not (pack / "sources.yaml").is_file():
        return
    doc = load(pack / "sources.yaml", rep)
    if doc is None:
        return
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
    from sources import merge                               # noqa: E402 (light: yaml and file names only)
    for msg in merge.problems(doc):
        rep.bad(f"sources.yaml: {msg}")


def guard(pack: Path, ref: str, rep: Report):
    """Fail when `git diff <ref>` (committed or not, tracked files) touches a path outside the pack, playbook/ or docs/."""
    try:
        top = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                                  check=True).stdout.strip())
        out = subprocess.run(["git", "diff", "--name-only", ref], capture_output=True, text=True, check=True,
                             cwd=top).stdout
        rel = pack.resolve().relative_to(top.resolve()).as_posix().rstrip("/") + "/"
    except (subprocess.CalledProcessError, FileNotFoundError, ValueError) as e:
        rep.bad(f"engine-guard: could not diff against {ref} ({e})")
        return
    for line in out.split():
        if not line.startswith((rel, *GUARD_ALLOWED)):
            rep.bad(f"engine-guard: {line} is outside {rel}, playbook/ and docs/")


def validate(pack: Path, since: str | None = None) -> Report:
    rep = Report()
    if not pack.is_dir():
        rep.bad(f"{pack}: not a folder")
        return rep
    docs = check_files(pack, rep)
    check_private(pack, rep)
    check_licence(pack, rep)
    bands, tiles = band_names(pack, rep) if (pack / "sheets").is_dir() else (set(), set())
    arch = check_archetypes(pack, bands, tiles, rep) if (pack / "archetypes").is_dir() else {}
    check_rules(docs, arch, rep)
    check_landmarks(pack, docs, rep)
    check_area(docs, rep)
    check_sources(pack, rep)
    if since:
        guard(pack, since, rep)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pack")
    ap.add_argument("--since", help="git ref: fail if the diff since it touches the engine")
    a = ap.parse_args(argv)
    rep = validate(Path(a.pack), a.since)
    for m in rep.invalid:
        print("INVALID   ", m)
    for m in rep.missing:
        print("INCOMPLETE", m)
    if rep.invalid:
        return 1
    if rep.missing:
        print("pack is incomplete")
        return 2
    print("pack ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
