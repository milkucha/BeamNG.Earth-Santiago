"""Architecture diagrams v2: sources x layers and agents x layers, as Excalidraw (master) plus an SVG preview.

Edit the two specs at the bottom, then run:  python tools/diagram_v2.py   (add --force to overwrite the .excalidraw files)
Writes docs/diagrams/v2/{sources_layers,agents_layers}.excalidraw and .svg. Standard library only.

Layout: columns of group frames; nodes inside a group share one size. Order inside each free group is a barycentric
sweep (fewer crossings). Edges are orthogonal: out of the source, along a vertical lane in the gap between columns,
into the target. Edges from one source share a lane (they branch off one trunk); lanes are ordered so trunks nest.
A group id as source or target draws one bundled arrow from the group frame.

spec = dict(groups={gid: (title, col, w, h, [node ids], free)}, nodes={id: (label, style, icon)}, edges=[(src, dst, lic[, label])])
Inside the Legend group, style "line:<lic>" draws a line sample and a STYLE key draws a swatch.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import textwrap
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "v2"
PAD, HEAD, GAP, GGAP, MARGIN, COLGAP, TOP = 14, 36, 12, 28, 76, 240, 96  # COLGAP default; spec["colgap"] overrides
CHAR = 0.55  # average glyph width / font size, for wrapping and label placement

STYLE = {  # fill, stroke, dashed
    "up": ("#f1f3f5", "#868e96", False),
    "ours": ("#fff8e1", "#d9a441", False),
    "local": ("#fff0f0", "#e03131", True),
    "look": ("#ffffff", "#868e96", True),
    "layer": ("#f3f0ff", "#6741d9", False),
    "role": ("#e7f5ff", "#1c7ed6", False),
    "doc": ("#f8f9fa", "#868e96", False),
    "wip": ("#fff9db", "#f08c00", True),
    "tier": ("#ebfbee", "#2f9e44", False),
    "frame": ("transparent", "#ced4da", True),
}
LIC = {  # colour, dashed
    "odbl": ("#1971c2", False), "ccby": ("#2f9e44", False), "local": ("#e03131", True), "other": ("#868e96", False),
    "dispatch": ("#343a40", False), "build": ("#7048e8", False), "proposed": ("#f08c00", True),
}
ICON_STROKE = "#6741d9"


# ------------------------------------------------------------------ icons: polylines in a unit box (y down)
def arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy - ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cx, cy, r):
    return arc(cx, cy, r, r, 0, 360, 24)


def icon_viaduct():
    return ([[(0, .28), (1, .28)], [(0, .4), (1, .4)], [(0, 1), (1, 1)]] + [[(x, .4), (x, 1)] for x in (.1, .5, .9)]
            + [arc(c, .78, .2, .22, 180, 0) for c in (.3, .7)])


def icon_chapel():
    return [[(.15, 1), (.15, .5), (.85, .5), (.85, 1), (.15, 1)], [(.08, .5), (.5, .24), (.92, .5)],
            [(.5, .24), (.5, .02)], [(.4, .1), (.6, .1)], [(.4, 1), (.4, .78)] + arc(.5, .78, .1, .1, 180, 0) + [(.6, .78), (.6, 1)]]


def icon_lamp():
    return [[(.3, 1), (.3, .14)], [(.3, .14), (.38, .06), (.55, .04), (.66, .1)], [(.6, .1), (.9, .1), (.82, .26), (.68, .26), (.6, .1)],
            [(.16, 1), (.44, 1)]]


def icon_tree():
    return [circle(.5, .38, .34), [(.44, 1), (.44, .72)], [(.56, 1), (.56, .72)], [(.25, 1), (.75, 1)]]


def icon_owl():
    return [arc(.5, .58, .3, .4, 0, 360, 28), [(.26, .26), (.24, .04), (.42, .19)], [(.74, .26), (.76, .04), (.58, .19)],
            circle(.38, .4, .1), circle(.62, .4, .1), circle(.38, .4, .025), circle(.62, .4, .025),
            [(.46, .52), (.5, .6), (.54, .52), (.46, .52)], [(.4, .72), (.5, .78), (.6, .72)], [(.4, .84), (.5, .9), (.6, .84)],
            [(.1, 1), (.9, 1)]]


def icon_house():
    return [[(.1, 1), (.1, .5), (.5, .15), (.9, .5), (.9, 1), (.1, 1)], [(.42, 1), (.42, .7), (.58, .7), (.58, 1)],
            [(.7, .32), (.7, .15), (.8, .15), (.8, .4)]]


def icon_shop():
    scallops = []
    for i in range(4):
        scallops += arc(.185 + .21 * i, .3, .105, .1, 180, 360, 8)
    return [[(.08, .12), (.92, .12)], [(.08, .12), (.08, .3)], [(.92, .12), (.92, .3)], scallops,
            [(.14, .38), (.14, 1)], [(.86, .38), (.86, 1)], [(.05, 1), (.95, 1)], [(.6, 1), (.6, .62), (.78, .62), (.78, 1)],
            [(.24, .55), (.5, .55), (.5, .78), (.24, .78), (.24, .55)]]


ICONS = {"viaduct": icon_viaduct, "chapel": icon_chapel, "lamp": icon_lamp, "tree": icon_tree, "owl": icon_owl,
         "house": icon_house, "shop": icon_shop}


# ------------------------------------------------------------------ layout
def tw(s, size):
    return len(s) * size * CHAR


def layout(spec, order):
    """Return (pos {id: (x, y, w, h)}, colx, colw, col_of {id: col}, grp_of {node: group})."""
    G = spec["groups"]
    ncol = max(g[1] for g in G.values()) + 1
    colw = [max(g[2] for g in G.values() if g[1] == c) + 2 * PAD for c in range(ncol)]
    gap = spec.get("colgap", COLGAP)
    colx = [MARGIN + sum(colw[:c]) + c * gap for c in range(ncol)]
    pos, col_of, grp_of, ycol = {}, {}, {}, [TOP] * ncol
    for gid, (_t, c, w, h, _m, _f) in G.items():
        ids = order[gid]
        fh = HEAD + len(ids) * h + (len(ids) - 1) * GAP + PAD
        pos[gid] = (colx[c], ycol[c], colw[c], fh)
        col_of[gid] = c
        for k, nid in enumerate(ids):
            pos[nid] = (colx[c] + (colw[c] - w) / 2, ycol[c] + HEAD + k * (h + GAP), w, h)
            col_of[nid], grp_of[nid] = c, gid
        ycol[c] += fh + GGAP
    return pos, colx, colw, col_of, grp_of


def barycentric(spec):
    order = {gid: list(g[4]) for gid, g in spec["groups"].items()}
    cy = lambda p, i: p[i][1] + p[i][3] / 2
    for sweep in range(8):
        pos = layout(spec, order)[0]
        for gid, g in spec["groups"].items():
            if not g[5]:
                continue
            def key(n):
                ys = [cy(pos, e[1] if e[0] == n else e[0]) for e in spec["edges"] if n in e[:2]]
                return sum(ys) / len(ys) if ys else cy(pos, n)
            order[gid].sort(key=key)
            pos = layout(spec, order)[0]
    return order


def route(spec, order):
    """Return (pos, [(edge, points, label_xy)]) with orthogonal routes."""
    pos, colx, colw, col_of, grp_of = layout(spec, order)
    cyf = lambda i: pos[i][1] + pos[i][3] / 2
    edges = spec["edges"]
    # one lane per (gap, source, licence): edges from a source share a trunk. Order lanes so trunks nest instead of cross:
    # going down, a higher source takes the lane nearer the targets (mirrored for leftward edges).
    dest: dict = {}
    for e in edges:
        s, d, lic = e[:3]
        if col_of[s] != col_of[d]:
            assert abs(col_of[s] - col_of[d]) == 1, e
            dest.setdefault((min(col_of[s], col_of[d]), col_of[d] > col_of[s], s, lic), []).append(cyf(d))
    lane_x = {}
    for gap in {k[0] for k in dest}:
        def rank(k):
            sy, down = cyf(k[2]), sum(dest[k]) / len(dest[k]) > cyf(k[2])
            r = (0 if not down else 1, -sy if down else sy)
            return r if k[1] else (r[0], -r[1])
        ks = sorted((k for k in dest if k[0] == gap and not k[1]), key=rank) + sorted((k for k in dest if k[0] == gap and k[1]), key=rank)
        left, right = colx[gap] + colw[gap], colx[gap + 1]
        for li, k in enumerate(ks):
            lane_x[(gap, k[2], k[3])] = left + (right - left) * (li + 1) / (len(ks) + 1)
    out = []
    for e in edges:
        s, d, lic = e[:3]
        label = e[3] if len(e) > 3 else ""
        a, b = pos[s], pos[d]
        if col_of[s] != col_of[d]:
            lx = lane_x[(min(col_of[s], col_of[d]), s, lic)]
            fwd = col_of[d] > col_of[s]
            p0 = (a[0] + a[2], cyf(s)) if fwd else (a[0], cyf(s))
            p1 = (b[0], cyf(d)) if fwd else (b[0] + b[2], cyf(d))
            pts = [p0, (lx, p0[1]), (lx, p1[1]), p1] if abs(p0[1] - p1[1]) > 1 else [p0, (p1[0], p0[1])]
            lab = (lx + 6 if fwd else p1[0] + 6, p1[1] - 17) if abs(p1[0] - lx) > tw(label, 12) + 12 else (p0[0] + 6, p0[1] - 17)
            if not fwd:
                lab = (min(lx, p1[0]) + 6, p1[1] - 17)
        else:
            order_g = order.get(grp_of.get(s))
            adjacent = grp_of.get(s) == grp_of.get(d) and abs(order_g.index(s) - order_g.index(d)) == 1
            if adjacent:
                x = a[0] + a[2] / 2
                down = b[1] > a[1]
                pts = [(x, a[1] + a[3] if down else a[1]), (x, b[1] if down else b[1] + b[3])]
                lab = (x + 8, (pts[0][1] + pts[1][1]) / 2 - 8)
            else:
                lx = colx[col_of[s]] - 18
                pts = [(a[0], cyf(s)), (lx, cyf(s)), (lx, cyf(d)), (b[0], cyf(d))]
                lab = (lx - tw(label, 12) - 6, (cyf(s) + cyf(d)) / 2 - 8)
        out.append((e, pts, lab))
    return pos, out


# ------------------------------------------------------------------ primitives
def build(spec):
    """Turn a spec into primitives: rect / text / line / arrow dicts, in drawing order."""
    for e in spec["edges"]:
        assert e[0] in spec["nodes"] or e[0] in spec["groups"], e
        assert e[1] in spec["nodes"] or e[1] in spec["groups"], e
        assert e[2] in LIC, e
    order = barycentric(spec)
    pos, routed = route(spec, order)
    P = []
    xs = [p[0] + p[2] for p in pos.values()]
    ys = [p[1] + p[3] for p in pos.values()]
    P.append(dict(k="text", id="title", x=MARGIN, y=24, w=900, s=spec["title"], size=24, align="left", color="#1e1e1e"))
    P.append(dict(k="text", id="subtitle", x=MARGIN, y=58, w=1200, s=spec["subtitle"], size=14, align="left", color="#868e96"))
    for gid, g in spec["groups"].items():
        fill, stroke, dash = STYLE["frame"]
        x, y, w, h = pos[gid]
        P.append(dict(k="rect", id=gid, x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, dash=dash))
        P.append(dict(k="text", id=gid + "_t", x=x + 12, y=y + 9, w=w - 24, s=g[0], size=16, align="left", color="#495057"))
    for k, (e, pts, lab) in enumerate(routed):
        col, dash = LIC[e[2]]
        P.append(dict(k="arrow", id=f"e{k}", pts=pts, color=col, dash=dash, src=e[0], dst=e[1], lic=e[2]))
        if len(e) > 3 and e[3]:
            P.append(dict(k="text", id=f"e{k}_l", x=lab[0], y=lab[1], w=tw(e[3], 12) + 6, s=e[3], size=12, align="left", color=col))
    for gid, g in spec["groups"].items():
        for nid in order[gid]:
            label, style, icon = spec["nodes"][nid]
            x, y, w, h = pos[nid]
            if style.startswith("line:"):  # legend line sample
                col, dash = LIC[style[5:]]
                P.append(dict(k="line", id=nid + "_k", pts=[(x, y + h / 2), (x + 56, y + h / 2)], color=col, dash=dash, sw=2, grp=nid))
                P.append(dict(k="text", id=nid + "_t", x=x + 68, y=y + h / 2 - 9, w=w - 68, s=label, size=13, align="left", color="#343a40", grp=nid))
                continue
            fill, stroke, dash = STYLE[style]
            if g[0] == "Legend":  # legend swatch
                P.append(dict(k="rect", id=nid, x=x, y=y + 3, w=56, h=h - 6, fill=fill, stroke=stroke, dash=dash, grp=nid))
                P.append(dict(k="text", id=nid + "_t", x=x + 68, y=y + h / 2 - 9, w=w - 68, s=label, size=13, align="left", color="#343a40", grp=nid))
                continue
            if icon:
                P.append(dict(k="rect", id=nid, x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, dash=dash, grp=nid))
                size = 48
                for j, poly in enumerate(ICONS[icon]()):
                    P.append(dict(k="line", id=f"{nid}_i{j}", sw=2, color=stroke, dash=False, grp=nid,
                                  pts=[(x + 16 + size * u, y + (h - size) / 2 + size * v) for u, v in poly]))
                name, _, detail = label.partition("\n")
                lines = [name] + textwrap.wrap(detail, 26)
                P.append(dict(k="text", id=nid + "_t", x=x + 78, y=y + h / 2 - len(lines) * 8.5, w=w - 88, s="\n".join(lines),
                              size=14, align="left", color="#1e1e1e", grp=nid))
            else:
                name, _, detail = label.partition("\n")
                lines = textwrap.wrap(name, 36) + textwrap.wrap(detail, 36)
                P.append(dict(k="rect", id=nid, x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, dash=dash, text=("\n".join(lines), 13)))
    return P, max(xs) + 40, max(ys) + 40


# ------------------------------------------------------------------ writers
def to_excalidraw(spec):
    P, _w, _h = build(spec)
    els, seed, byid = [], [1000], {}

    def base(kind, i, x, y, w, h, **kw):
        seed[0] += 1
        e = dict(id=i, type=kind, x=x, y=y, width=w, height=h, angle=0, strokeColor="#1e1e1e", backgroundColor="transparent",
                 fillStyle="solid", strokeWidth=1, strokeStyle="solid", roughness=0, opacity=100, groupIds=[], frameId=None,
                 roundness=None, seed=seed[0], version=1, versionNonce=seed[0], isDeleted=False, boundElements=None,
                 updated=1, link=None, locked=False)
        e.update(kw)
        els.append(e)
        byid[i] = e
        return e

    def text(i, s, x, y, w, size, align, color, container=None, grp=None):
        lines = s.count("\n") + 1
        return base("text", i, x, y, w, lines * size * 1.25, text=s, originalText=s, fontSize=size, fontFamily=2,
                    textAlign=align, verticalAlign="middle" if container else "top", containerId=container, lineHeight=1.25,
                    autoResize=False, strokeColor=color, groupIds=[f"g_{grp}"] if grp else [])

    for p in P:
        k, g = p["k"], [f"g_{p['grp']}"] if p.get("grp") else []
        if k == "text":
            text(p["id"], p["s"], p["x"], p["y"], p["w"], p["size"], p["align"], p["color"], grp=p.get("grp"))
        elif k == "rect":
            bt = p.get("text")
            r = base("rectangle", p["id"], p["x"], p["y"], p["w"], p["h"], backgroundColor=p["fill"], strokeColor=p["stroke"],
                     strokeStyle="dashed" if p["dash"] else "solid", roundness={"type": 3}, groupIds=g,
                     boundElements=[{"type": "text", "id": p["id"] + "_t"}] if bt else [])
            if bt:
                text(p["id"] + "_t", bt[0], p["x"] + 8, p["y"] + 8, p["w"] - 16, bt[1], "center", "#1e1e1e", container=p["id"])
        elif k in ("line", "arrow"):
            (x0, y0), pts = p["pts"][0], p["pts"]
            rel = [[x - x0, y - y0] for x, y in pts]
            w = max(abs(q[0]) for q in rel)
            h = max(abs(q[1]) for q in rel)
            extra = {}
            if k == "arrow":
                extra = dict(startBinding={"elementId": p["src"], "focus": 0, "gap": 1}, endBinding={"elementId": p["dst"], "focus": 0, "gap": 1},
                             startArrowhead=None, endArrowhead="arrow", lastCommittedPoint=None, boundElements=[])
            else:
                extra = dict(startBinding=None, endBinding=None, startArrowhead=None, endArrowhead=None, lastCommittedPoint=None)
            base(k, p["id"], x0, y0, w, h, points=rel, strokeColor=p["color"], strokeWidth=p.get("sw", 2),
                 strokeStyle="dashed" if p["dash"] else "solid", groupIds=g, **extra)
    for p in P:  # arrows are drawn before the nodes they bind to
        if p["k"] == "arrow":
            for t in (p["src"], p["dst"]):
                byid[t]["boundElements"] = (byid[t]["boundElements"] or []) + [{"type": "arrow", "id": p["id"]}]
    return {"type": "excalidraw", "version": 2, "source": "tools/diagram_v2.py", "elements": els,
            "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}


def to_svg(spec):
    P, W, H = build(spec)
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" font-family="Segoe UI, Arial, sans-serif">'
         '<rect width="100%" height="100%" fill="#fff"/><defs>' +
         "".join(f'<marker id="m{n}" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse">'
                 f'<path d="M0,0 L8,4 L0,8 z" fill="{c}"/></marker>' for n, (c, _d) in LIC.items()) + "</defs>"]

    def txt(x, y, lines, size, align, color, w=0):
        ax = x + w / 2 if align == "center" else x
        anchor = "middle" if align == "center" else "start"
        for j, ln in enumerate(lines):
            o.append(f'<text x="{ax:.1f}" y="{y + size * 1.25 * j + size:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{esc(ln)}</text>')

    for p in P:
        k = p["k"]
        if k == "text":
            txt(p["x"], p["y"], p["s"].split("\n"), p["size"], p["align"], p["color"], p["w"])
        elif k == "rect":
            d = ' stroke-dasharray="6 4"' if p["dash"] else ""
            o.append(f'<rect x="{p["x"]:.1f}" y="{p["y"]:.1f}" width="{p["w"]:.1f}" height="{p["h"]:.1f}" rx="8" fill="{p["fill"] if p["fill"] != "transparent" else "none"}" stroke="{p["stroke"]}"{d}/>')
            if p.get("text"):
                lines = p["text"][0].split("\n")
                txt(p["x"], p["y"] + p["h"] / 2 - len(lines) * p["text"][1] * 0.625, lines, p["text"][1], "center", "#1e1e1e", p["w"])
        else:
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in p["pts"])
            d = ' stroke-dasharray="6 4"' if p["dash"] else ""
            m = f' marker-end="url(#m{p["lic"]})"' if k == "arrow" else ""
            o.append(f'<polyline points="{pts}" fill="none" stroke="{p["color"]}" stroke-width="{p.get("sw", 2)}"{d}{m}/>')
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------ spec 1: sources x layers
def legend_nodes(prefix):
    return {
        f"{prefix}up": ("Upstream's (BeamNG.Earth)", "up", None), f"{prefix}ours": ("Ours", "ours", None),
        f"{prefix}look": ("Look-only reference", "look", None),
        f"{prefix}odbl": ("ODbL (OSM, Overture)", "line:odbl", None), f"{prefix}ccby": ("CC BY 4.0", "line:ccby", None),
        f"{prefix}oth": ("Other or per source", "line:other", None),
    }


S1_NODES = {
    "u_over": ("Overture Maps 2026-10\nfootprints, roads, water, land use", "up", None),
    "u_wc": ("ESA WorldCover 10 m\nland cover per cell", "up", None),
    "u_can": ("Meta/WRI canopy height\ncanopy per cell", "up", None),
    "u_img": ("Sentinel-2 imagery (EOX)\nground colour", "up", None),
    "u_dem": ("Terrain tiles (Mapterhorn)\nelevation", "up", None),
    "u_oa": ("OurAirports\nairport records (landmark-only patch)", "up", None),
    "u_osm": ("OSM weekly shards\nrail tags, road signs", "up", None),
    "o_osm": ("OSM via Overpass\ncomunas, land use, POIs, trees, paths, benches, lamps, parks, Metro", "ours", None),
    "o_op": ("Overture places\nshop and supermarket names and places", "ours", None),
    "o_ob": ("Google Open Buildings 2.5D\nfloors per footprint", "ours", None),
    "o_pred": ("Open-knowledge predictions\nzone rules and archetype mix", "ours", None),
    "o_ref": ("Wikipedia, Commons, Mapillary\nlook-only: dimensions, colours, proportions; no pixel ships", "look", None),
    "L_lm": ("Landmarks\n127 files", "layer", "chapel"),
    "L_inf": ("Infrastructure\nMetro, bridges, airport", "layer", "viaduct"),
    "L_fur": ("Street furniture\nand public space", "layer", "lamp"),
    "L_veg": ("Vegetation", "layer", "tree"),
    "L_park": ("Parks and recreation", "layer", "owl"),
    "L_bld": ("Buildings, archetypes\nand zones", "layer", "house"),
    "L_com": ("Commerce\nsupermarkets, brands, signs", "layer", "shop"),
    "U_road": ("Roads, rail, water", "up", None),
    "U_terr": ("Terrain and ground", "up", None),
    "U_bld": ("Stock buildings\noutside the 14 comunas", "up", None),
    **legend_nodes("k_"),
}
SPEC1 = dict(
    title="Sources to world layers",
    subtitle="Where each layer's data comes from. Line colour is the licence. Frames are bundled when a whole group feeds one layer.",
    groups={
        "g_up": ("Upstream's sources (BeamNG.Earth)", 0, 300, 58, ["u_over", "u_wc", "u_can", "u_img", "u_dem", "u_oa", "u_osm"], True),
        "g_ours": ("What Santiago adds", 0, 300, 58, ["o_osm", "o_op", "o_ob", "o_pred", "o_ref"], True),
        "g_ulay": ("Upstream's layers (kept)", 1, 300, 52, ["U_road", "U_terr", "U_bld"], True),
        "g_lay": ("Our world layers", 1, 300, 72, ["L_lm", "L_inf", "L_fur", "L_veg", "L_park", "L_bld", "L_com"], True),
        "g_leg": ("Legend", 1, 300, 26, [k for k in S1_NODES if k.startswith("k_")], False),
    },
    nodes=S1_NODES,
    edges=[
        ("u_over", "U_road", "odbl"), ("u_over", "U_bld", "odbl"), ("u_over", "L_lm", "odbl"), ("u_osm", "U_road", "odbl"),
        ("u_wc", "U_terr", "ccby"), ("u_wc", "L_veg", "ccby"), ("u_can", "U_terr", "ccby"), ("u_can", "L_veg", "ccby"),
        ("u_img", "U_terr", "other"), ("u_dem", "U_terr", "other"), ("u_oa", "L_inf", "other"),
        ("o_osm", "L_bld", "odbl"), ("o_osm", "L_park", "odbl"), ("o_osm", "L_veg", "odbl"), ("o_osm", "L_fur", "odbl"),
        ("o_osm", "L_inf", "odbl"), ("o_osm", "L_com", "odbl"), ("o_op", "L_com", "odbl"),
        ("o_ob", "L_bld", "ccby"), ("o_pred", "L_bld", "other"),
        ("o_ref", "L_lm", "other"), ("o_ref", "L_bld", "other"), ("o_ref", "L_com", "other"),
    ],
)
# the legend line samples: swatches for styles, samples for licences

# ------------------------------------------------------------------ spec 2: agents x layers (the playbook)
S2_NODES = {
    "user": ("User\npicks tier, area and landmarks; checks in the game", "doc", None),
    "orch": ("Orchestrator\nmain session: dispatches, decides order, merges", "role", None),
    "integ": ("Integrator\ntools/check.py, apply.py, installs on request", "role", None),
    "d_play": ("PLAYBOOK.md\nbuilding a new city", "doc", None),
    "d_brief": ("AGENT_BRIEF.md, decisions/024\nworking agreements", "doc", None),
    "d_mod": ("MODELER.md\n9-step model procedure", "doc", None),
    "d_add": ("ADD_PLACE.md\nadding a place (in progress, other branch)", "wip", None),
    "r_res": ("Researcher\nsources, licences, look-only references", "role", None),
    "r_cls": ("Classifier\nrules, zoning, neighbourhoods, supermarket matching", "role", None),
    "r_mod": ("Modeler\nlandmarks, kit pieces, trees, Metro, bridges", "role", None),
    "r_tex": ("Texture designer\nband sheets, archetype yamls, paving, lettering", "role", None),
    "r_qa": ("Tester / QA\ncheck.py, lint, budget, renders, verified list", "role", None),
    "r_pipe": ("Data and pipeline engineer\npipeline/*, heavy.py runs", "role", None),
    "L_lm": ("Landmarks", "layer", "chapel"), "L_inf": ("Infrastructure", "layer", "viaduct"),
    "L_fur": ("Street furniture\nand public space", "layer", "lamp"), "L_veg": ("Vegetation", "layer", "tree"),
    "L_park": ("Parks and recreation", "layer", "owl"), "L_bld": ("Buildings, archetypes\nand zones", "layer", "house"),
    "L_com": ("Commerce", "layer", "shop"),
    "t_simple": ("simple\nrecognisable anchors: 5 landmarks, 12 of 21 archetypes, open zones, stock kit", "tier", None),
    "t_complex": ("complex\nimmersion: 127 landmarks, photo facades, our kit, Metro", "tier", None),
    **legend_nodes("k_"),
}
S2_NODES = {k: v for k, v in S2_NODES.items() if k not in ("k_up", "k_ours", "k_look", "k_loc", "k_odbl", "k_ccby", "k_lline", "k_oth")}
S2_NODES.update({
    "k_role": ("Agent role", "role", None), "k_wip": ("In progress or proposed", "wip", None),
    "k_build": ("Role builds layer", "line:build", None), "k_disp": ("Dispatches, directs, follows a doc", "line:dispatch", None),
})
SPEC2 = dict(
    colgap=190,
    title="Agents to world layers",
    subtitle="Who builds which layer, which procedure doc each role follows, and which layers ship in each release tier.",
    groups={
        "g_dir": ("Direction", 0, 290, 62, ["user", "orch", "integ"], False),
        "g_docs": ("Procedure docs", 0, 290, 56, ["d_play", "d_brief", "d_mod", "d_add"], True),
        "g_roles": ("Roles (in worktrees)", 1, 290, 62, ["r_res", "r_cls", "r_mod", "r_tex", "r_qa", "r_pipe"], True),
        "g_lay": ("World layers", 2, 290, 72, ["L_lm", "L_inf", "L_fur", "L_veg", "L_park", "L_bld", "L_com"], True),
        "g_tier": ("Release tiers", 3, 290, 62, ["t_simple", "t_complex"], True),
        "g_leg": ("Legend", 3, 290, 26, [k for k in S2_NODES if k.startswith("k_")], False),
    },
    nodes=S2_NODES,
    edges=[
        ("user", "orch", "dispatch", "directs"), ("integ", "orch", "dispatch", "merges for"), ("orch", "g_roles", "dispatch", "dispatches"),
        ("orch", "d_play", "dispatch", "follows"),
        ("r_res", "L_lm", "build"), ("r_res", "L_bld", "build"),
        ("r_cls", "L_bld", "build"), ("r_cls", "L_com", "build"), ("r_cls", "L_park", "build"),
        ("r_mod", "L_lm", "build"), ("r_mod", "L_inf", "build"), ("r_mod", "L_veg", "build"), ("r_mod", "L_fur", "build"),
        ("r_tex", "L_bld", "build"), ("r_tex", "L_com", "build"), ("r_tex", "L_lm", "build"), ("r_tex", "L_park", "build"),
        ("r_pipe", "L_bld", "build"), ("r_pipe", "L_fur", "build"), ("r_qa", "g_lay", "build", "checks all"),
        ("r_mod", "d_mod", "dispatch", "follows"), ("r_mod", "d_add", "proposed", "will follow"), ("r_res", "d_add", "proposed"),
        ("r_qa", "d_brief", "dispatch"),
        ("g_lay", "t_complex", "build", "all 7 layers"),
        ("L_lm", "t_simple", "build"), ("L_inf", "t_simple", "proposed"),
        ("L_bld", "t_simple", "build"), ("L_com", "t_simple", "build"), ("L_park", "t_simple", "build"),
    ],
)
DIAGRAMS = {"sources_layers": SPEC1, "agents_layers": SPEC2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="overwrite existing .excalidraw files (they are the master copy)")
    force = ap.parse_args().force
    OUT.mkdir(parents=True, exist_ok=True)
    clash = [f"{n}.excalidraw" for n in DIAGRAMS if (OUT / f"{n}.excalidraw").exists()]
    if clash and not force:
        print(f"refusing to overwrite {', '.join(clash)}: the .excalidraw is the master copy; rerun with --force", file=sys.stderr)
        return 1
    for name, spec in DIAGRAMS.items():
        (OUT / f"{name}.excalidraw").write_text(json.dumps(to_excalidraw(spec), indent=1), encoding="utf-8")
        (OUT / f"{name}.svg").write_text(to_svg(spec), encoding="utf-8")
        print(f"{name}: {len(spec['nodes'])} nodes, {len(spec['edges'])} edges")
    return 0


if __name__ == "__main__":
    sys.exit(main())
