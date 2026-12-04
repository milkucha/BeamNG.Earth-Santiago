"""Write the architecture diagrams as Excalidraw files (and an SVG preview) from the tables below.

The .excalidraw files are the MASTER copy (people edit them in Excalidraw). This script refuses to overwrite an
existing .excalidraw unless run with --force: python tools/diagram.py --force   (rebuilds both files from the tables
below and loses hand edits; use it only to start over, or after merging the hand edits back into the tables).
Without --force it writes only diagrams whose .excalidraw does not exist yet, and their .svg preview.
Writes docs/diagrams/{sources_layers,agents_layers}.excalidraw and .svg. Open the .excalidraw in the VS Code
Excalidraw extension or on excalidraw.com. Standard library only. Layout is automatic: a node's `col` is its
column, its order in the table is its row, a group frames the nodes that name it (stacked in the column).

Node:  id: (col, group, label, style)       Group: id: (col, title, style)       Edge: (src, dst, licence, label)
src/dst may be a node or a group id. Styles and licences are in STYLE and LIC.
"""
from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "diagrams"
W, GAP_X, GAP_Y, PAD, HEAD = 250, 150, 14, 14, 34  # node width, column gap, row gap, group padding, group title height

# style: (fill, stroke, strokeStyle)
STYLE = {
    "up": ("#e9ecef", "#495057", "solid"),        # upstream's (BeamNG.Earth)
    "ours": ("#fff3bf", "#e67700", "solid"),      # ours
    "local": ("#ffe3e3", "#c92a2a", "dashed"),    # local only, never ships
    "look": ("#f8f9fa", "#868e96", "dashed"),     # look-only references
    "layer": ("#e5dbff", "#5f3dc4", "solid"),     # a world layer
    "role": ("#d0ebff", "#1864ab", "solid"),      # an agent role
    "doc": ("#f1f3f5", "#495057", "solid"),       # a procedure doc
    "wip": ("#fff9db", "#f08c00", "dashed"),      # in progress / proposed
    "tier": ("#d3f9d8", "#2b8a3e", "solid"),
    "frame": ("transparent", "#adb5bd", "dashed"),
}
# licence -> (colour, dashed?)
LIC = {
    "odbl": ("#1971c2", False), "ccby": ("#2f9e44", False), "local": ("#e03131", True),
    "other": ("#868e96", False), "dispatch": ("#343a40", False), "build": ("#7048e8", False),
    "proposed": ("#f08c00", True),
}

# ---------------------------------------------------------------- diagram 1: sources x layers
G1 = {
    "g_up": (0, "Upstream's sources (BeamNG.Earth)", "frame"),
    "g_ours": (0, "What Santiago adds", "frame"),
    "g_take": (1, "What we take from each", "frame"),
    "g_lay": (2, "Our world layers", "frame"),
    "g_ulay": (2, "Upstream's layers (kept)", "frame"),
    "g_leg": (3, "Legend", "frame"),
}
N1 = {
    "u_over": (0, "g_up", "Overture Maps 2026-10 (buildings, roads, water, land use)", "up"),
    "u_wc": (0, "g_up", "ESA WorldCover 10 m", "up"),
    "u_can": (0, "g_up", "Meta/WRI canopy height", "up"),
    "u_img": (0, "g_up", "Sentinel-2 imagery (EOX)", "up"),
    "u_dem": (0, "g_up", "Terrain tiles (Mapterhorn, Terrarium)", "up"),
    "u_oa": (0, "g_up", "OurAirports", "up"),
    "u_osm": (0, "g_up", "OSM weekly shards (rail tags, road signs)", "up"),
    "o_osm": (0, "g_ours", "OSM via Overpass (comunas, land use, POIs, trees, parks, Metro)", "ours"),
    "o_ob": (0, "g_ours", "Google Open Buildings 2.5D", "ours"),
    "o_op": (0, "g_ours", "Overture places", "ours"),
    "o_pred": (0, "g_ours", "Open-knowledge predictions (zone rules from general knowledge)", "ours"),
    "o_ref": (0, "g_ours", "Wikipedia, Commons, Mapillary: look-only references, no pixel ships", "look"),
    # middle
    "t_foot": (1, "g_take", "Footprints, roads, water, land use", "up"),
    "t_cover": (1, "g_take", "Land cover and canopy per cell", "up"),
    "t_ground": (1, "g_take", "Ground colour and elevation", "up"),
    "t_air": (1, "g_take", "Airport records (landmark-only patch)", "up"),
    "t_rail": (1, "g_take", "Rail tags, road signs", "up"),
    "t_zones": (1, "g_take", "Comunas, land use, names, heritage polygons", "ours"),
    "t_space": (1, "g_take", "Trees, paths, fountains, benches, lamps, fences", "ours"),
    "t_metro": (1, "g_take", "Metro lines and stations", "ours"),
    "t_poi": (1, "g_take", "Shop and supermarket names and places", "ours"),
    "t_floors": (1, "g_take", "Floors per footprint", "ours"),
    "t_lmfoot": (1, "g_take", "Landmark footprints and ids", "ours"),
    "t_know": (1, "g_take", "Zone rules and archetype mix", "ours"),
    "t_look": (1, "g_take", "Dimensions, colours, proportions (looked at, never copied)", "look"),
    # layers
    "L_lm": (2, "g_lay", "Landmarks (144 files)", "layer"),
    "L_inf": (2, "g_lay", "Infrastructure: Metro, bridges, airport", "layer"),
    "L_veg": (2, "g_lay", "Vegetation", "layer"),
    "L_park": (2, "g_lay", "Parks and recreation", "layer"),
    "L_com": (2, "g_lay", "Commerce: supermarkets, brands, signs", "layer"),
    "L_bld": (2, "g_lay", "Buildings, archetypes and zones", "layer"),
    "L_fur": (2, "g_lay", "Street furniture and public space", "layer"),
    "U_road": (2, "g_ulay", "Roads, rail, water", "up"),
    "U_terr": (2, "g_ulay", "Terrain and ground", "up"),
    "U_bld": (2, "g_ulay", "Stock buildings outside the 14 comunas", "up"),
    # legend
    "k_up": (3, "g_leg", "Upstream's (BeamNG.Earth)", "up"),
    "k_ours": (3, "g_leg", "Ours", "ours"),
    "k_look": (3, "g_leg", "Look-only reference", "look"),
    "k_odbl": (3, "g_leg", "Blue line: ODbL", "up"),
    "k_ccby": (3, "g_leg", "Green line: CC BY 4.0", "up"),
    "k_oline": (3, "g_leg", "Grey line: other or per source", "up"),
}
E1 = [
    ("u_over", "t_foot", "odbl", ""), ("u_wc", "t_cover", "ccby", ""), ("u_can", "t_cover", "ccby", ""),
    ("u_img", "t_ground", "other", ""), ("u_dem", "t_ground", "other", ""), ("u_oa", "t_air", "other", ""),
    ("u_osm", "t_rail", "odbl", ""), ("u_over", "t_lmfoot", "odbl", ""),
    ("o_osm", "t_zones", "odbl", ""), ("o_osm", "t_space", "odbl", ""), ("o_osm", "t_metro", "odbl", ""),
    ("o_osm", "t_poi", "odbl", ""), ("o_op", "t_poi", "odbl", ""), ("o_ob", "t_floors", "ccby", ""),
    ("o_pred", "t_know", "other", ""), ("o_ref", "t_look", "other", ""),
    # to upstream's layers
    ("t_foot", "U_road", "odbl", ""), ("t_foot", "U_bld", "odbl", ""), ("t_ground", "U_terr", "other", ""),
    ("t_cover", "L_veg", "ccby", ""), ("t_cover", "U_terr", "ccby", ""), ("t_rail", "U_road", "odbl", ""),
    # to ours
    ("t_lmfoot", "L_lm", "odbl", ""), ("t_look", "L_lm", "other", ""), ("t_air", "L_inf", "other", ""),
    ("t_metro", "L_inf", "odbl", ""), ("t_zones", "L_bld", "odbl", ""), ("t_zones", "L_park", "odbl", ""),
    ("t_space", "L_veg", "odbl", ""), ("t_space", "L_park", "odbl", ""), ("t_space", "L_fur", "odbl", ""),
    ("t_poi", "L_com", "odbl", ""), ("t_floors", "L_bld", "ccby", ""), ("t_know", "L_bld", "other", ""),
    ("t_look", "L_bld", "other", ""), ("t_look", "L_com", "other", ""),
]

# ---------------------------------------------------------------- diagram 2: agents x layers (the playbook)
G2 = {
    "g_dir": (0, "Direction", "frame"),
    "g_roles": (1, "Roles (in worktrees)", "frame"),
    "g_lay": (2, "World layers", "frame"),
    "g_docs": (3, "Procedure docs", "frame"),
    "g_tier": (4, "Release tiers", "frame"),
    "g_leg": (4, "Legend", "frame"),
}
N2 = {
    "orch": (0, "g_dir", "Orchestrator: main session. Dispatches, decides order, merges", "role"),
    "user": (0, "g_dir", "User: picks tier, area and landmarks; checks in the game", "doc"),
    "integ": (0, "g_dir", "Integrator: merges, tools/check.py, apply.py, installs on request", "role"),
    "r_res": (1, "g_roles", "Researcher: sources, licences, look-only references", "role"),
    "r_cls": (1, "g_roles", "Classifier: rules, zoning, neighbourhoods, supermarket matching", "role"),
    "r_mod": (1, "g_roles", "Modeler: landmarks, kit pieces, trees, Metro, bridges", "role"),
    "r_tex": (1, "g_roles", "Texture designer: band sheets, archetype yamls, paving, lettering", "role"),
    "r_qa": (1, "g_roles", "Tester / QA: check.py, lint, budget, renders, verified list", "role"),
    "r_pipe": (1, "g_roles", "Data and pipeline engineer: pipeline/*, heavy.py runs", "role"),
    "L_lm": (2, "g_lay", "Landmarks", "layer"),
    "L_inf": (2, "g_lay", "Infrastructure", "layer"),
    "L_veg": (2, "g_lay", "Vegetation", "layer"),
    "L_park": (2, "g_lay", "Parks and recreation", "layer"),
    "L_com": (2, "g_lay", "Commerce", "layer"),
    "L_bld": (2, "g_lay", "Buildings, archetypes and zones", "layer"),
    "L_fur": (2, "g_lay", "Street furniture and public space", "layer"),
    "d_mod": (3, "g_docs", "MODELER.md: 9-step model procedure", "doc"),
    "d_add": (3, "g_docs", "ADD_PLACE.md: adding a place (done for Pudahuel)", "doc"),
    "d_play": (3, "g_docs", "PLAYBOOK.md: building a new city", "doc"),
    "d_brief": (3, "g_docs", "AGENT_BRIEF.md and decisions/024: working agreements", "doc"),
    "t_simple": (4, "g_tier", "simple: recognisable anchors (5 landmarks, open zones, stock kit)", "tier"),
    "t_complex": (4, "g_tier", "complex: immersion (144 landmarks, photo facades, our kit, Metro)", "tier"),
    "k_role": (4, "g_leg", "Agent role", "role"),
    "k_wip": (4, "g_leg", "Dashed: in progress or proposed", "wip"),
    "k_build": (4, "g_leg", "Violet line: role builds layer", "doc"),
    "k_disp": (4, "g_leg", "Black line: dispatches / follows doc", "doc"),
}
E2 = [
    ("orch", "g_roles", "dispatch", "dispatches"), ("user", "orch", "dispatch", "directs"), ("integ", "orch", "dispatch", "merges for"),
    ("r_res", "L_lm", "build", ""), ("r_res", "L_bld", "build", ""),
    ("r_cls", "L_bld", "build", ""), ("r_cls", "L_com", "build", ""), ("r_cls", "L_park", "build", ""),
    ("r_mod", "L_lm", "build", ""), ("r_mod", "L_inf", "build", ""), ("r_mod", "L_veg", "build", ""), ("r_mod", "L_fur", "build", ""),
    ("r_tex", "L_bld", "build", ""), ("r_tex", "L_com", "build", ""), ("r_tex", "L_lm", "build", ""), ("r_tex", "L_park", "build", ""),
    ("r_qa", "g_lay", "build", "checks all"), ("r_pipe", "L_bld", "build", ""), ("r_pipe", "L_fur", "build", ""),
    ("r_mod", "d_mod", "dispatch", "follows"), ("r_mod", "d_add", "dispatch", "will follow"),
    ("r_res", "d_add", "dispatch", ""), ("orch", "d_play", "dispatch", "follows"), ("r_qa", "d_brief", "dispatch", ""),
    ("L_lm", "t_simple", "build", "5 anchors"), ("L_lm", "t_complex", "build", "144"),
    ("L_inf", "t_simple", "proposed", "proposed: simple"), ("L_inf", "t_complex", "build", ""),
    ("L_bld", "t_simple", "build", "12 of 21 archetypes"), ("L_bld", "t_complex", "build", ""),
    ("L_com", "t_simple", "build", ""), ("L_com", "t_complex", "build", ""),
    ("L_park", "t_simple", "build", ""), ("L_park", "t_complex", "build", ""),
    ("L_veg", "t_complex", "build", "our trees"), ("L_fur", "t_complex", "build", "our kit"),
]

DIAGRAMS = {
    "sources_layers": (G1, N1, E1),
    "agents_layers": (G2, N2, E2),
}
MAX_NODES = 60


def layout(groups, nodes):
    """Return {id: (x, y, w, h)} for nodes and groups."""
    pos, ycol = {}, {}
    for gid, (col, _title, _s) in groups.items():
        members = [(n, v) for n, v in nodes.items() if v[1] == gid]
        x = col * (W + 2 * PAD + GAP_X)
        y = ycol.get(col, 0)
        y0 = y
        y += HEAD
        for nid, (_c, _g, label, _st) in members:
            h = 24 + 18 * len(textwrap.wrap(label, 30))
            pos[nid] = (x + PAD, y, W, h)
            y += h + GAP_Y
        pos[gid] = (x, y0, W + 2 * PAD, y - y0 + PAD - GAP_Y)
        ycol[col] = y + PAD + 10
    return pos


def anchor(a, b):
    """Edge end points: right->left across columns, bottom->top within one."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    if bx > ax + aw - 1:
        return (ax + aw, ay + ah / 2), (bx, by + bh / 2)
    if bx + bw < ax + 1:
        return (ax, ay + ah / 2), (bx + bw, by + bh / 2)
    if by >= ay:
        return (ax + aw / 2, ay + ah), (bx + bw / 2, by)
    return (ax + aw / 2, ay), (bx + bw / 2, by + bh)


def check(groups, nodes, edges):
    ids = set(groups) | set(nodes)
    assert len(nodes) <= MAX_NODES, f"{len(nodes)} nodes"
    for n, v in nodes.items():
        assert v[1] in groups and v[3] in STYLE, n
    for s, d, lic, _l in edges:
        assert s in ids and d in ids and lic in LIC, (s, d, lic)


def excalidraw(groups, nodes, edges):
    check(groups, nodes, edges)
    pos = layout(groups, nodes)
    els, seed = [], [1000]
    bound: dict[str, list] = {}

    def base(kind, i, x, y, w, h, **kw):
        seed[0] += 1
        e = dict(id=i, type=kind, x=x, y=y, width=w, height=h, angle=0, strokeColor="#1e1e1e", backgroundColor="transparent",
                 fillStyle="solid", strokeWidth=1, strokeStyle="solid", roughness=0, opacity=100, groupIds=[], frameId=None,
                 roundness=None, seed=seed[0], version=1, versionNonce=seed[0], isDeleted=False, boundElements=None,
                 updated=1, link=None, locked=False)
        e.update(kw)
        return e

    def text(i, container, s, x, y, w, h, size, align="center", valign="middle"):
        return base("text", i, x, y, w, h, text=s, originalText=s, fontSize=size, fontFamily=2, textAlign=align,
                    verticalAlign=valign, containerId=container, lineHeight=1.25, autoResize=True)

    for gid, (_c, title, st) in groups.items():
        x, y, w, h = pos[gid]
        fill, stroke, ss = STYLE[st]
        els.append(base("rectangle", gid, x, y, w, h, backgroundColor=fill, strokeColor=stroke, strokeStyle=ss,
                        roundness={"type": 3}, boundElements=[]))
        els.append(text(gid + "_t", None, title, x + 8, y + 6, w - 16, 22, 16, "left", "top"))
    for nid, (_c, _g, label, st) in nodes.items():
        x, y, w, h = pos[nid]
        fill, stroke, ss = STYLE[st]
        wrapped = "\n".join(textwrap.wrap(label, 30))
        els.append(base("rectangle", nid, x, y, w, h, backgroundColor=fill, strokeColor=stroke, strokeStyle=ss,
                        roundness={"type": 3}, boundElements=[{"type": "text", "id": nid + "_t"}]))
        els.append(text(nid + "_t", nid, wrapped, x + 6, y + 12, w - 12, h - 24, 14))
    byid = {e["id"]: e for e in els}
    for k, (s, d, lic, label) in enumerate(edges):
        aid = f"e{k}"
        p, q = anchor(pos[s], pos[d])
        col, dashed = LIC[lic]
        el = base("arrow", aid, p[0], p[1], q[0] - p[0], q[1] - p[1], strokeColor=col, strokeWidth=2,
                  strokeStyle="dashed" if dashed else "solid", roundness={"type": 2},
                  points=[[0, 0], [q[0] - p[0], q[1] - p[1]]], lastCommittedPoint=None,
                  startBinding={"elementId": s, "focus": 0, "gap": 2}, endBinding={"elementId": d, "focus": 0, "gap": 2},
                  startArrowhead=None, endArrowhead="arrow", boundElements=[])
        els.append(el)
        for t in (s, d):
            byid[t]["boundElements"] = (byid[t]["boundElements"] or []) + [{"type": "arrow", "id": aid}]
        if label:
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            el["boundElements"].append({"type": "text", "id": aid + "_t"})
            els.append(text(aid + "_t", aid, label, mx - 50, my - 9, 100, 18, 12))
    return {"type": "excalidraw", "version": 2, "source": "tools/diagram.py", "elements": els,
            "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}


def svg(groups, nodes, edges):
    pos = layout(groups, nodes)
    xs = [p[0] + p[2] for p in pos.values()]
    ys = [p[1] + p[3] for p in pos.values()]
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{max(xs) + 20:.0f}" height="{max(ys) + 20:.0f}" '
         f'font-family="Segoe UI, Arial, sans-serif"><rect width="100%" height="100%" fill="#fff"/>',
         '<defs>' + ''.join(f'<marker id="m{n}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
                            f'<path d="M0,0 L8,4 L0,8 z" fill="{c}"/></marker>' for n, (c, _d) in LIC.items()) + '</defs>']

    def box(i, st, title=None, label=None):
        x, y, w, h = pos[i]
        fill, stroke, ss = STYLE[st]
        d = ' stroke-dasharray="6 4"' if ss == "dashed" else ""
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}"{d}/>')
        if title:
            o.append(f'<text x="{x + 8}" y="{y + 22}" font-size="15" font-weight="bold">{esc(title)}</text>')
        for j, line in enumerate(textwrap.wrap(label or "", 30)):
            o.append(f'<text x="{x + w / 2}" y="{y + 24 + 18 * j}" font-size="13" text-anchor="middle">{esc(line)}</text>')

    for gid, (_c, title, st) in groups.items():
        box(gid, st, title=title)
    for s, d, lic, label in edges:
        p, q = anchor(pos[s], pos[d])
        col, dashed = LIC[lic]
        da = ' stroke-dasharray="6 4"' if dashed else ""
        o.append(f'<line x1="{p[0]}" y1="{p[1]}" x2="{q[0]}" y2="{q[1]}" stroke="{col}" stroke-width="2"{da} marker-end="url(#m{lic})"/>')
        if label:
            o.append(f'<text x="{(p[0] + q[0]) / 2}" y="{(p[1] + q[1]) / 2 - 4}" font-size="11" text-anchor="middle" '
                     f'fill="{col}">{esc(label)}</text>')
    for nid, (_c, _g, label, st) in nodes.items():
        box(nid, st, label=label)
    o.append("</svg>")
    return "\n".join(o)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    force = "--force" in sys.argv[1:]
    for name, (g, n, e) in DIAGRAMS.items():
        if (OUT / f"{name}.excalidraw").exists() and not force:
            print(f"{name}: {name}.excalidraw exists and is the master copy; not overwritten (use --force)")
            continue
        (OUT / f"{name}.excalidraw").write_text(json.dumps(excalidraw(g, n, e), indent=1), encoding="utf-8")
        (OUT / f"{name}.svg").write_text(svg(g, n, e), encoding="utf-8")
        print(f"{name}: {len(n)} nodes, {len(e)} edges")


if __name__ == "__main__":
    sys.exit(main())
