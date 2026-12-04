"""Subagent token cost by feature, from data/sessions/claude_transcripts/*/**/subagents/*.jsonl.

Each subagent is classified by hand (AGENTS, from its brief's task line). Tokens = input + output + cache writes + cache
reads, summed over assistant messages and deduplicated by message id (resumed sessions repeat earlier messages). An agent
that appears in several session files is counted once (the fullest copy). Prints a markdown table.
Run: .venv/Scripts/python.exe tools/cost_by_feature.py
"""
import json
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "sessions" / "claude_transcripts"
KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")

# Feature -> (pack or engine, tier). Tier: simple / complex / engine (one-time) / dropped / dev.
FEATURES = {
    "Zones, area data and pipeline (corridor, 14 comunas)": ("pack", "simple"),
    "Shop signs (names from OSM/Overture)": ("pack (font is engine)", "simple"),
    "Night windows": ("engine (+ pack config)", "simple"),
    "Trees: mix per comuna": ("pack", "simple"),
    "Public-space data (OSM trees, lawns, paths)": ("pack", "simple"),
    "Archetypes v1: definitions and script-drawn façade bands (12 types)": ("pack", "simple"),
    "Open sources: Open Buildings heights, Wikidata, Wikipedia": ("pack data", "simple"),
    "Archetypes: photo-referenced textures (12 types)": ("pack", "complex"),
    "Archetypes: 6 new types for outer comunas": ("pack", "complex"),
    "Supermarkets (2 custom types)": ("pack", "complex"),
    "Parish church archetype": ("pack", "complex"),
    "Landmarks: first set (corridor, quick models)": ("pack", "complex"),
    "Landmarks: photo-referenced rebuild (east/mid/west)": ("pack", "complex"),
    "Landmarks: next sets (about 60 more, incl. churches)": ("pack", "complex"),
    "Landmarks: web reference research": ("pack", "complex"),
    "Malls (13, 17 keys)": ("pack", "complex"),
    "Bridge landmarks (Arzobispo, Pio Nono, Los Carros)": ("pack", "complex"),
    "Bridges: generic Mapocho railing": ("engine + pack config", "complex"),
    "Metro viaducts and stations": ("engine + pack data", "complex"),
    "River water": ("engine + pack config", "complex"),
    "Trees: custom models": ("pack", "complex"),
    "Street-furniture kit": ("pack", "complex"),
    "Paving textures": ("pack", "complex"),
    "Front walls and rejas": ("engine + pack", "complex"),
    "Public space: integration, scoping, fixes": ("engine", "engine (one-time)"),
    "Engine: mesh generator, refactor, area, budget": ("engine", "engine (one-time)"),
    "Engine: texture generator (canvas, primitives, sheets, export)": ("engine", "engine (one-time)"),
    "Engine split, city-tool docs, research, description": ("engine", "engine (one-time)"),
    "Dropped: restricted-source experiments": ("-", "dropped"),
    "Dropped: A/B tests and in-game screenshot tools": ("-", "dropped"),
    "Dropped: v1 vs photo texture comparison": ("-", "dropped"),
    "Dev tooling: audit page, diagrams": ("-", "dev"),
    "This task (cost table)": ("-", "dev"),
}
_L1 = "Landmarks: first set (corridor, quick models)"
_L2 = "Landmarks: photo-referenced rebuild (east/mid/west)"
_L3 = "Landmarks: next sets (about 60 more, incl. churches)"
_LR = "Landmarks: web reference research"
_ZO = "Zones, area data and pipeline (corridor, 14 comunas)"
_PS = "Public space: integration, scoping, fixes"
_EN = "Engine: mesh generator, refactor, area, budget"
_AB = "Dropped: A/B tests and in-game screenshot tools"
_CAD = "Dropped: restricted-source experiments"
_ENG2 = "Engine split, city-tool docs, research, description"
_ARCH = "Archetypes: photo-referenced textures (12 types)"
_BRL = "Bridge landmarks (Arzobispo, Pio Nono, Los Carros)"
_DEV = "Dev tooling: audit page, diagrams"
_TREEM = "Trees: custom models"
_FW = "Front walls and rejas"
# Agent id (6 hex chars after 'agent-a') -> [(feature, weight)]. a1bb09 modelled Turri + Derecho + the three bridges:
# the bridge share is 1/3 by item count (an estimate, the agent's tokens can't be split).
AGENTS = {
    "a28119": [(_L1, 1)], "a2f393": [(_L2, 1)], "adcdb9": [(_L2, 1)], "a35928": [(_L2, 1)],
    "a5a57d": [(_L3, 1)], "a11a79": [(_L3, 1)], "af6c6f": [(_L3, 1)], "a1e42a": [(_L3, 1)],
    "a1bb09": [(_L3, 2 / 3), (_BRL, 1 / 3)],
    "aec8dd": [(_LR, 1)], "a3e07e": [(_LR, 1)], "a0fd0b": [("Malls (13, 17 keys)", 1)],
    "a273ea": [("Bridges: generic Mapocho railing", 1)], "a766e4": [("Metro viaducts and stations", 1)],
    "aae99f": [("River water", 1)], "a44aa8": [(_TREEM, 1)], "a3dd85": [(_TREEM, 1)],
    "aa78c2": [("Trees: mix per comuna", 1)], "a35c5b": [("Street-furniture kit", 1)], "abfc3a": [("Paving textures", 1)],
    "a3b81c": [(_FW, 1)], "a0bb6a": [(_FW, 1)],
    "a1eef6": [("Public-space data (OSM trees, lawns, paths)", 1)],
    "a7a170": [(_PS, 1)], "a014f2": [(_PS, 1)], "af83e3": [(_PS, 1)],
    "ac6648": [("Shop signs (names from OSM/Overture)", 1)], "adadbf": [("Night windows", 1)],
    "a21c7b": [("Supermarkets (2 custom types)", 1)],
    "a5b24f": [("Parish church archetype", 1)], "a6bbd0": [("Archetypes: 6 new types for outer comunas", 1)],
    "a38aa1": [(_ARCH, 1)], "ad022c": [(_ARCH, 1)], "a3fafd": [(_ARCH, 1)],
    "a94d6e": [(_ZO, 1)], "ab9bc6": [(_ZO, 1)], "a4187e": [(_ZO, 1)], "a62148": [(_ZO, 1)],
    "a6044a": [(_EN, 1)], "a94a02": [(_EN, 1)], "a87999": [(_EN, 1)], "a986fd": [(_EN, 1)],
    "a6c932": [("Engine: texture generator (canvas, primitives, sheets, export)", 0.75), ("Archetypes v1: definitions and script-drawn façade bands (12 types)", 0.25)],  # 754 of 2,964 lines in its commit are bands.py
    "a7e1ec": [(_ENG2, 1)], "a63e4c": [(_ENG2, 1)], "aacd28": [(_ENG2, 1)], "a24795": [(_ENG2, 1)],
    "a31ddc": [(_AB, 1)], "a715cd": [(_AB, 1)], "a2f4d1": [(_AB, 1)], "a153ae": [(_AB, 1)], "a8cc73": [(_AB, 1)],
    "ab442b": [(_AB, 1)],
    "a05aad": [(_CAD, 1)], "a8c96d": [(_CAD, 1)], "a37e15": [(_CAD, 1)], "a4059a": [(_CAD, 1)], "ad3a18": [("Open sources: Open Buildings heights, Wikidata, Wikipedia", 1)],
    "a42b39": [(_CAD, 1)], "af0806": [(_CAD, 1)], "a8c47f": [(_CAD, 1)], "acee21": [(_CAD, 1)],
    "adb9e5": [("Dropped: v1 vs photo texture comparison", 1)],
    "a9798d": [(_DEV, 1)], "a9a2df": [(_DEV, 1)], "aafdfd": [(_DEV, 1)], "af25c2": [("This task (cost table)", 1)],
}


def scan(path, seen=None):
    """(tokens, output tokens) of one transcript, deduplicated by message id."""
    seen = set() if seen is None else seen
    tot = out = 0
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        m = r.get("message") or {}
        u = m.get("usage")
        if r.get("type") != "assistant" or not u:
            continue
        key = m.get("id") or r.get("uuid")
        if key in seen:
            continue
        seen.add(key)
        tot += sum(u.get(k, 0) for k in KEYS)
        out += u.get("output_tokens", 0)
    return tot, out


if __name__ == "__main__":
    best = {}  # agent id -> (tokens, output)
    for f in sorted(ROOT.glob("*/**/subagents/*.jsonl")):
        t = scan(f)
        if f.stem not in best or t[0] > best[f.stem][0]:
            best[f.stem] = t
    agg = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
    for aid, (tot, out) in best.items():
        for feat, w in AGENTS.get(aid[6:12], [("UNCLASSIFIED " + aid, 1)]):
            a = agg[feat]
            a[0] += w
            a[1] += w * tot
            a[2] += w * out
    sub = sum(a[1] for a in agg.values())
    main_seen, main = set(), 0
    for f in ROOT.glob("*.jsonl"):
        main += scan(f, main_seen)[0]
    print("| Feature | Pack or engine | Tier | Agents | Tokens (M) | Share | Output (k) |")
    print("|---|---|---|---|---|---|---|")
    for k, a in sorted(agg.items(), key=lambda kv: -kv[1][1]):
        pk, tier = FEATURES.get(k, ("?", "?"))
        print(f"| {k} | {pk} | {tier} | {a[0]:.1f} | {a[1]/1e6:.1f} | {100*a[1]/sub:.1f} % | {a[2]/1e3:.0f} |")
    print(f"| **Subagents total** | | | {len(best)} | {sub/1e6:.1f} | 100 % | {sum(a[2] for a in agg.values())/1e3:.0f} |")
    print(f"| Main thread (unassigned) | | | | {main/1e6:.1f} | | |")
    print()
    for t in ("simple", "complex", "engine (one-time)", "dropped", "dev"):
        v = sum(a[1] for k, a in agg.items() if FEATURES.get(k, ("", ""))[1] == t)
        print(f"tier {t}: {v/1e6:.1f} M")
