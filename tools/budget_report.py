r"""Summary and map of the tile budget from build_corridor's tiles.jsonl.

    .venv\Scripts\python.exe tools/budget_report.py DIR      (DIR holds tiles.jsonl; writes summary.md, worst_tiles.png)

Budget: 13,000 triangles and 0.5 s per 256 m tile (CLAUDE.md). "Buildings" is the building mesh (tris); "mesh" adds
the paving mesh over it (an upper bound: roads are not cut out of it). Tiles outside the corridor's buffer are left
out. The same ground is sampled by overlapping spots on different tile grids: each row counts as one sample.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import budget_count as bc  # noqa: E402

CAP_S = 0.5


def load(d: Path) -> list:
    rows = [json.loads(x) for x in (d / "tiles.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    for r in rows:
        r["mesh_tris"] = r["tris"] + r.get("paving_tris", 0)
        r["other_tris"] = r["tris"] - r["wall_tris"] - r["sign_tris"]
        r["kit_n"] = sum(r.get("kit_rows", {}).values())
        r["tree_n"] = sum(v for k, v in r.get("veg_rows", {}).items() if k.startswith("scl_"))
        r["veg_n"] = sum(r.get("veg_rows", {}).values())
    return rows


def why(r: dict) -> str:
    """The materials that carry an over-budget tile, as 'name n (share)'."""
    top = sorted(r["by_mat"].items(), key=lambda kv: -kv[1])[:3]
    return ", ".join(f"{k.replace('bne_urbiq_scl_', '')} {v}" for k, v in top)


def table(rows: list) -> list:
    out = ["| km | tiles | worst bldg tris | of it walls | signs | other | worst mesh tris (+paving) | worst paving | "
           "worst time s | kit rows | veg rows |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for km in sorted({r["chainage"] // 1000 for r in rows}):
        g = [r for r in rows if r["chainage"] // 1000 == km]
        w = max(g, key=lambda r: r["tris"])
        out.append(f"| {km} | {len(g)} | {w['tris']} | {w['wall_tris']} | {w['sign_tris']} | {w['other_tris']} | "
                   f"{max(r['mesh_tris'] for r in g)} | {max(r.get('paving_tris', 0) for r in g)} | "
                   f"{max(r['total_s'] for r in g):.2f} | {max(r['kit_n'] for r in g)} | {max(r['veg_n'] for r in g)} |")
    return out


def main() -> None:
    d = Path(sys.argv[1])
    allrows = load(d)
    rows = [r for r in allrows if r["chainage"] is not None]
    tris = [r["tris"] for r in rows]
    mesh = [r["mesh_tris"] for r in rows]
    h, hm = bc.headroom(tris), bc.headroom(mesh)
    slow = [r for r in rows if r["total_s"] > CAP_S]
    over = sorted((r for r in rows if r["tris"] > bc.CAP_TRIS), key=lambda r: -r["tris"])
    L = [f"# Tile budget of the corridor ({len(rows)} tiles in the corridor, {len(allrows) - len(rows)} outside it left out)",
         "", "Budget: 13,000 triangles and 0.5 s per 256 m tile. Headroom = 13,000 minus triangles.", "",
         "| | tiles over 13k | headroom median | p90 | p10 (tight tail) | min | max |", "|---|---|---|---|---|---|---|",
         f"| building mesh | {h['over']} | {h['median']} | {h['p90']} | {h['p10']} | {h['min']} | {h['max']} |",
         f"| buildings + paving | {hm['over']} | {hm['median']} | {hm['p90']} | {hm['p10']} | {hm['min']} | {hm['max']} |",
         "", f"Tiles over 0.5 s (plan + mesh + paving + kit + vegetation): {len(slow)}; "
         f"median {np.median([r['total_s'] for r in rows]):.2f} s, p90 {np.percentile([r['total_s'] for r in rows], 90):.2f} s, "
         f"max {max(r['total_s'] for r in rows):.2f} s.",
         f"Front walls: {sum(r['wall_tris'] for r in rows)} triangles over all samples, worst tile "
         f"{max(r['wall_tris'] for r in rows)}. Shop signs: worst tile {max(r['sign_tris'] for r in rows)}. "
         f"Paving: worst {max(r.get('paving_tris', 0) for r in rows)} triangles, {max(r.get('paving_s', 0) for r in rows):.2f} s.",
         "", "## Per km of the axis (worst tile of each)", ""] + table(rows)
    L += ["", f"## Tiles over 13,000 building triangles ({len(over)})", "",
          "| chainage m | spot | lat, lon | tris | walls | signs | buildings | time s | biggest materials |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in over[:40]:
        L.append(f"| {r['chainage']} | {r['spot']} | {r['lat']}, {r['lon']} | {r['tris']} | {r['wall_tris']} | "
                 f"{r['sign_tris']} | {r['buildings']} | {r['total_s']} | {why(r)} |")
    if len(over) > 40:
        L.append(f"| ... | {len(over) - 40} more | | | | | | | |")
    L += ["", f"## Tiles over 0.5 s ({len(slow)})", "",
          "| chainage m | spot | total s | plan | mesh | paving | kit | veg | tris |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(slow, key=lambda r: -r["total_s"])[:25]:
        L.append(f"| {r['chainage']} | {r['spot']} | {r['total_s']} | {r['plan_s']} | {r['mesh_s']} | "
                 f"{r.get('paving_s', '')} | {r.get('kit_s', '')} | {r.get('veg_s', '')} | {r['tris']} |")
    err = [r for r in allrows if "veg_error" in r]
    if err:
        L += ["", f"Vegetation not measured for {len(err)} tiles: {err[0]['veg_error']}"]
    wk = max(rows, key=lambda r: r["kit_n"])
    wv = max(rows, key=lambda r: r["veg_n"])
    L += ["", "## Forest rows", "",
          f"Kit rows (scl_*): worst tile {wk['kit_n']} at chainage {wk['chainage']} {wk.get('kit_rows')}.",
          f"Vegetation rows: worst tile {wv['veg_n']} (cap 6000 singles) at chainage {wv['chainage']}; "
          f"worst of our tree groups (scl_*): {max(r['tree_n'] for r in rows)}. "
          f"Median tile: {int(np.median([r['veg_n'] for r in rows]))} rows."]
    (d / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    plot(rows, d / "worst_tiles.png")
    print("\n".join(L[:12]))


def plot(rows: list, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ks = np.arange(0, max(r["chainage"] for r in rows) // 250 + 1) * 250
    best = {}
    for r in rows:
        k = r["chainage"] // 250 * 250
        if k not in best or r["tris"] > best[k]["tris"]:
            best[k] = r
    x = sorted(best)
    wall = [best[k]["wall_tris"] for k in x]
    sign = [best[k]["sign_tris"] for k in x]
    oth = [best[k]["other_tris"] for k in x]
    fig, ax = plt.subplots(figsize=(14, 5))
    xs = np.array(x) / 1000
    w = 0.22
    ax.bar(xs, oth, w, label="buildings (other)", color="#8a8f98")
    ax.bar(xs, sign, w, bottom=oth, label="shop signs", color="#d9822b")
    ax.bar(xs, wall, w, bottom=np.array(oth) + np.array(sign), label="front walls", color="#3f7f5f")
    ax.axhline(bc.CAP_TRIS, color="crimson", ls="--", lw=1.2, label="13,000 budget")
    ax.axhline(5000, color="grey", ls=":", lw=1, label="5,000")
    ax.set(xlabel="chainage along the axis, km (Pajaritos to Los Dominicos)", ylabel="triangles, worst tile per 250 m",
           title="Worst building tile along the corridor")
    for name, s in json.loads((Path(__file__).resolve().parents[1] / "packs" / "scl" / "axis.json").read_text(
            encoding="utf-8"))["refs"].items():
        ax.axvline(s / 1000, color="#bbb", lw=0.5)
        ax.text(s / 1000, ax.get_ylim()[1] * 0.97, name, rotation=90, va="top", ha="right", fontsize=7, color="#555")
    ax.legend(loc="upper left", fontsize=8, bbox_to_anchor=(0.0, 0.8))
    fig.tight_layout()
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    main()
