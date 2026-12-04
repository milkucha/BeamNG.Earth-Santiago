"""Writers for the kit: COLLADA with LODs and a collision mesh (the layout of BeamNG.Earth's
tools/build_rail_crossing_props.py write_dae, used by its French fences), BeamNG v1.5 materials, OBJ for renders."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import numpy as np

from .mesh import Mesh


def _f(a) -> str:
    return " ".join(f"{float(v):.5g}" for v in np.asarray(a).ravel())


def _geom(gid: str, m: Mesh, mats: list[str]) -> str:
    n = len(m.p)
    blocks = "".join(
        f'<triangles count="{len(m.tri[k])}" material="{k}-mat">'
        f'<input semantic="VERTEX" source="#{gid}-v" offset="0"/>'
        f'<input semantic="NORMAL" source="#{gid}-n" offset="0"/>'
        f'<input semantic="TEXCOORD" source="#{gid}-uv" offset="0" set="0"/>'
        f'<p>{" ".join(str(i) for t in m.tri[k] for i in t)}</p></triangles>\n' for k in mats if m.tri.get(k))

    def acc(sid: str, cnt: int, names: str) -> str:
        return (f'<technique_common><accessor source="#{sid}-a" count="{cnt}" stride="{len(names)}">'
                + "".join(f'<param name="{x}" type="float"/>' for x in names) + "</accessor></technique_common>")

    return (f'<geometry id="{gid}"><mesh>\n'
            f'<source id="{gid}-p"><float_array id="{gid}-p-a" count="{n * 3}">{_f(m.p)}</float_array>'
            f'{acc(gid + "-p", n, "XYZ")}</source>\n'
            f'<source id="{gid}-n"><float_array id="{gid}-n-a" count="{n * 3}">{_f(m.n)}</float_array>'
            f'{acc(gid + "-n", n, "XYZ")}</source>\n'
            f'<source id="{gid}-uv"><float_array id="{gid}-uv-a" count="{n * 2}">{_f(m.uv)}</float_array>'
            f'{acc(gid + "-uv", n, "ST")}</source>\n'
            f'<vertices id="{gid}-v"><input semantic="POSITION" source="#{gid}-p"/></vertices>\n'
            f'{blocks}</mesh></geometry>\n')


def _node(nid: str, gid: str, m: Mesh, mats: list[str]) -> str:
    binds = "".join(f'<instance_material symbol="{k}-mat" target="#{k}-mat"/>' for k in mats if m.tri.get(k))
    return (f'<node id="{nid}" name="{nid}"><instance_geometry url="#{gid}"><bind_material><technique_common>'
            f'{binds}</technique_common></bind_material></instance_geometry></node>\n')


def write_dae(path: Path, name: str, lods: list[tuple[int, Mesh]], col: Mesh | None, billboard: bool = False) -> None:
    """lods: [(detail size px, Mesh)], nearest first; col: the collision mesh or None; billboard: the stock trees'
    empty bb_autobillboard25 node (the engine bakes an imposter for the far distance)."""
    bb = '<node id="bb_autobillboard25" name="bb_autobillboard25"/>' if billboard else ""
    col = col or Mesh()
    mats = sorted({k for _, m in lods for k in m.tri} | set(col.tri))
    geoms, nodes = "", ""
    for size, m in lods:
        geoms += _geom(f"{name}{size}-g", m, mats)
        nodes += _node(f"{name}{size}", f"{name}{size}-g", m, mats)
    if col.triangles:
        geoms += _geom(f"{name}-col-g", col, mats)
        nodes += _node(f"Colmesh_{name}-1", f"{name}-col-g", col, mats)
    effects = "".join(f'<effect id="{k}-fx"><profile_COMMON><technique sid="common"><lambert><diffuse>'
                      f'<color>0.8 0.8 0.8 1</color></diffuse></lambert></technique></profile_COMMON></effect>\n'
                      for k in mats)
    materials = "".join(f'<material id="{k}-mat" name="{k}"><instance_effect url="#{k}-fx"/></material>\n'
                        for k in mats)
    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
<asset><contributor><authoring_tool>scl tools/build_space_kit.py</authoring_tool></contributor>
<unit meter="1" name="meter"/><up_axis>Z_UP</up_axis></asset>
<library_effects>
{effects}</library_effects>
<library_materials>
{materials}</library_materials>
<library_geometries>
{geoms}</library_geometries>
<library_visual_scenes><visual_scene id="scene" name="scene">
<node id="base00" name="base00">{bb}<node id="start01" name="start01">
{nodes}</node><node id="collision-1" name="collision-1"/></node>
</visual_scene></library_visual_scenes>
<scene><instance_visual_scene url="#scene"/></scene>
</COLLADA>
"""
    path.write_text(xml, encoding="utf-8", newline="\n")


def write_materials(path: Path, colours: dict[str, tuple[tuple[float, float, float], float, float]]) -> None:
    """colours: material name -> (base colour, metallic, roughness). Plain colours, no maps."""
    out = {}
    for name, (rgb, metallic, rough) in colours.items():
        stage = {"baseColorFactor": [*rgb, 1.], "roughnessFactor": rough, "metallicFactor": metallic}
        out[name] = {"name": name, "mapTo": name, "class": "Material", "version": 1.5, "Stages": [stage],
                     "persistentId": str(uuid.uuid5(uuid.NAMESPACE_URL, "beamng-earth:" + name))}
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_obj(path: Path, meshes: list[Mesh], colours: dict[str, tuple[tuple[float, float, float], float, float]]) -> None:
    """All meshes in one OBJ + MTL (for Blender renders)."""
    mtl = path.with_suffix(".mtl")
    lines = [f"mtllib {mtl.name}"]
    base = 1
    for i, m in enumerate(meshes):
        lines.append(f"o piece{i}")
        lines += [f"v {q[0]:.5f} {q[1]:.5f} {q[2]:.5f}" for q in m.p]
        lines += [f"vn {q[0]:.4f} {q[1]:.4f} {q[2]:.4f}" for q in m.n]
        for k, tris in m.tri.items():
            lines.append(f"usemtl {k}")
            lines += ["f " + " ".join(f"{base + j}//{base + j}" for j in t) for t in tris]
        base += len(m.p)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    mtl.write_text("".join(f"newmtl {k}\nKd {r:.4f} {g:.4f} {b:.4f}\nPm {met}\nPr {rough}\n\n"
                           for k, ((r, g, b), met, rough) in colours.items()), encoding="utf-8")
