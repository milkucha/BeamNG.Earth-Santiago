r"""Digest the archived Claude Code transcripts (data/sessions/claude_transcripts, not in git):
the agent briefs into docs/agents/briefs/<session>.md and the token use into docs/agents/token_use.md.

    .venv\Scripts\python.exe tools/sessions_digest.py

Internal reference for writing the playbook's skills; not part of a release.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "sessions" / "claude_transcripts"
OUT = ROOT / "docs" / "agents"
SEEN: set = set()   # message and tool-use ids across all files: resumed sessions repeat earlier messages
KINDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def lines(p: Path):
    for ln in p.open(encoding="utf-8", errors="replace"):
        try:
            yield json.loads(ln)
        except json.JSONDecodeError:
            pass


def tally(p: Path, into: dict) -> None:
    """Sum usage per model, once per API message (streamed chunks repeat the same id)."""
    seen = SEEN
    for d in lines(p):
        m = d.get("message") or {}
        u, mid = m.get("usage"), m.get("id")
        if d.get("type") != "assistant" or not u or mid in seen or m.get("model") in (None, "<synthetic>"):
            continue
        seen.add(mid)
        t = into[m["model"]]
        for k in KINDS:
            t[k] += u.get(k) or 0
        t["calls"] += 1


def briefs(p: Path) -> list[str]:
    out = []
    for d in lines(p):
        m = d.get("message") or {}
        if d.get("type") != "assistant" or not isinstance(m.get("content"), list):
            continue
        for c in m["content"]:
            if c.get("type") != "tool_use" or c.get("name") not in ("Agent", "Task", "SendMessage") or c.get("id") in SEEN:
                continue
            SEEN.add(c.get("id"))
            i = c.get("input") or {}
            when = (d.get("timestamp") or "")[:16].replace("T", " ")
            if c["name"] == "SendMessage":
                head = f"### {when} follow-up to `{i.get('to')}`"
                body = i.get("message") or i.get("content") or ""
            else:
                head = (f"### {when} {i.get('description', '')} "
                        f"(`{i.get('subagent_type') or 'general-purpose'}`, model `{i.get('model') or 'inherited'}`)")
                body = i.get("prompt") or ""
            out.append(f"{head}\n\n````text\n{body if isinstance(body, str) else json.dumps(body)}\n````\n")
    return out


def main() -> int:
    tok = ROOT / "data" / "mapillary_token.txt"
    secret = tok.read_text().strip() if tok.is_file() else None
    (OUT / "briefs").mkdir(parents=True, exist_ok=True)
    rows, grand = [], defaultdict(lambda: defaultdict(int))
    logs = sorted(SRC.glob("*.jsonl"), key=lambda p: next((d["timestamp"] for d in lines(p) if d.get("timestamp")), ""))
    for main_log in logs:
        sid = main_log.stem
        first = next((d.get("timestamp") for d in lines(main_log) if d.get("timestamp")), "")[:10]
        own, sub = defaultdict(lambda: defaultdict(int)), defaultdict(lambda: defaultdict(int))
        b = briefs(main_log)   # before tally: both share SEEN, ids differ (tool-use vs message)
        tally(main_log, own)
        subs = sorted((SRC / sid).glob("**/subagents/*.jsonl")) if (SRC / sid).is_dir() else []
        for s in subs:
            tally(s, sub)
        for part in (own, sub):
            for model, t in part.items():
                for k, v in t.items():
                    grand[model][k] += v
        if total_all(own) or total_all(sub):
            rows.append((first, sid, own, sub, len(subs)))
        if b:
            text = f"# Agent briefs, session {sid} (started {first})\n\n" + "\n".join(b)
            if secret and secret in text:
                sys.exit(f"{sid}: the Mapillary token appears in a brief; not written")
            (OUT / "briefs" / f"{first}_{sid[:8]}.md").write_text(text, encoding="utf-8")
    write_tokens(rows, grand)
    print(f"{len(rows)} sessions; briefs and token_use.md in {OUT}")
    return 0


def total_all(part: dict) -> int:
    return sum(total(t) for t in part.values())


def total(t: dict) -> int:
    return sum(t[k] for k in KINDS)


def fmt(n: int) -> str:
    return f"{n / 1e6:,.1f} M"


def write_tokens(rows, grand) -> None:
    L = ["# Token use, Santiago project",
         "",
         "From the archived transcripts (`tools/sessions_digest.py`). One row per session: the main conversation and"
         " its subagents. Tokens = input + output + cache writes + cache reads; cache reads are most of it and are"
         " billed at about a tenth of fresh input. Weekly-allowance percentages are not in the transcripts.",
         "",
         "| Started | Session | Main | Subagents (n) | Output tokens (all) |",
         "|---|---|---|---|---|"]
    for first, sid, own, sub, n in rows:
        out = sum(t["output_tokens"] for t in own.values()) + sum(t["output_tokens"] for t in sub.values())
        L.append(f"| {first} | `{sid[:8]}` | {fmt(sum(map(total, own.values())))} | "
                 f"{fmt(sum(map(total, sub.values())))} ({n}) | {fmt(out)} |")
    L += ["", "## By model (whole project)", "",
          "| Model | API calls | Fresh input | Output | Cache writes | Cache reads | Total |", "|---|---|---|---|---|---|---|"]
    for model, t in sorted(grand.items(), key=lambda kv: -total(kv[1])):
        L.append(f"| {model} | {t['calls']:,} | {fmt(t['input_tokens'])} | {fmt(t['output_tokens'])} | "
                 f"{fmt(t['cache_creation_input_tokens'])} | {fmt(t['cache_read_input_tokens'])} | {fmt(total(t))} |")
    g = {k: sum(t[k] for t in grand.values()) for k in (*KINDS, "calls")}
    L.append(f"| **all** | {g['calls']:,} | {fmt(g['input_tokens'])} | {fmt(g['output_tokens'])} | "
             f"{fmt(g['cache_creation_input_tokens'])} | {fmt(g['cache_read_input_tokens'])} | {fmt(total(g))} |")
    (OUT / "token_use.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
