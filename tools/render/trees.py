"""Blender script: render the tree variants (tools/build_trees.py --obj) with their script-drawn textures.

  blender -b --factory-startup -P tools/render/trees.py -- <obj dir> <packs/scl/space_kit> <out dir> [size px] [only]

Writes sheet_<variant>.png (near, mid and far LOD side by side, a 1.75 m figure beside them), street_plane.png and
street_jacaranda.png (a row of six at street level), and street_mix.png (planes and jacarandas together);
street_small.png and street_comuna_mix.png with the small street and native trees. [only]: comma-separated name
parts: sheets of those variants and the new two street views only.
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
objs, tex, out = Path(a[0]), Path(a[1]), Path(a[2])
size = int(a[3]) if len(a) > 3 else 700
only = a[4].split(",") if len(a) > 4 else []
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = e
        break
    except TypeError:
        continue
sc.eevee.taa_render_samples = 24
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("sky")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (.62, .72, .88, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = .8
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam


def material(name):
    key = name.split(".")[0].replace("bne_urbiq_scl_tree_", "")
    m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
    if m.use_nodes and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes):
        return m
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf, outn = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], outn.inputs[0])
    bsdf.inputs["Roughness"].default_value = .9
    col = nt.nodes.new("ShaderNodeTexImage")
    col.image = bpy.data.images.load(str(tex / f"{key}.color.png"))
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    op = tex / f"{key}.data.png"
    if op.exists():
        al = nt.nodes.new("ShaderNodeTexImage")
        al.image = bpy.data.images.load(str(op))
        al.image.colorspace_settings.name = "Non-Color"
        nt.links.new(al.outputs["Color"], bsdf.inputs["Alpha"])
        m.use_backface_culling = False
    return m


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for i, slot in enumerate(o.material_slots):
            slot.material = material(slot.material.name)
        for p in o.data.polygons:
            p.use_smooth = True
    return new[0]


def plain(name, rgb, verts):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def clear(keep=()):
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o not in keep:
            bpy.data.objects.remove(o)


def look(loc, target, lens=50, ortho=None):
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def shot(name, x, y):
    sc.render.resolution_x, sc.render.resolution_y = x, y
    sc.render.filepath = str(out / name)
    bpy.ops.render.render(write_still=True)


names = sorted({p.name.rsplit("_lod", 1)[0] for p in objs.glob("*_lod0.obj")})
ground = plain("ground", (.40, .38, .35), [(-500, -500, 0), (500, -500, 0), (500, 500, 0), (-500, 500, 0)])
for n in [n for n in names if not only or any(k in n for k in only)]:   # contact sheet: near, mid, far LOD side by side
    clear((ground,))
    x, hmax = 0., 0.
    for i in range(3):
        o = load(objs / f"{n}_lod{i}.obj")
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo, hi = min(v.x for v in bb), max(v.x for v in bb)
        o.location.x = x - lo
        x += hi - lo + 1.5
        hmax = max(hmax, max(v.z for v in bb))
    fig = plain("fig", (.5, .5, .5), [(-.2, -.12, 0), (.2, -.12, 0), (.2, .12, 0), (-.2, .12, 0)])
    me = bpy.data.meshes.new("figb")
    me.from_pydata([(-.2, -.12, 0), (.2, -.12, 0), (.2, .12, 0), (-.2, .12, 0), (-.2, -.12, 1.75), (.2, -.12, 1.75),
                    (.2, .12, 1.75), (-.2, .12, 1.75)], [], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2),
                                                           (2, 6, 7, 3), (3, 7, 4, 0)])
    fb = bpy.data.objects.new("figb", me)
    fb.location.x = x
    me.materials.append(fig.data.materials[0])
    sc.collection.objects.link(fb)
    wd = x + .4
    look((wd / 2, -60, hmax * .5 + 3), (wd / 2, 0, hmax * .5), ortho=max(wd * 1.05, hmax * 1.9))
    shot(f"sheet_{n}.png", int(size * 1.9), size)

street_rng = random.Random(7)
road = plain("road", (.16, .16, .17), [(-300, -6, .01), (300, -6, .01), (300, 6, .01), (-300, 6, .01)])
walk = plain("walk", (.62, .60, .56), [(-300, -10, .02), (300, -10, .02), (300, 10, .02), (-300, 10, .02)])
road.location.z = .03


def street(fname, variants):
    clear((ground, road, walk))
    cache = {v: load(objs / f"{v}_lod0.obj") for v in set(variants)}
    for o in cache.values():
        o.hide_render = True
    for i, v in enumerate(variants):
        o = cache[v].copy()
        sc.collection.objects.link(o)
        o.hide_render = False
        o.location = (i // 2 * 11 + street_rng.uniform(-1, 1), (-7.5 if i % 2 == 0 else 7.5), 0)
        o.rotation_euler.z = street_rng.uniform(0, 6.28)
        s = street_rng.uniform(.92, 1.08)
        o.scale = (s, s, s)
    look((-14, -3.5, 1.7), (20, 0, 7), lens=28)
    shot(fname, int(size * 1.9), size)


pl = [n for n in names if "plane" in n]
ja = [n for n in names if "jacaranda" in n]
st = [n for n in names if "street" in n]
na = [n for n in names if "native" in n]
if not only:
    street("street_plane.png", [pl[1], pl[2], pl[4], pl[3], pl[2], pl[0]])
    street("street_jacaranda.png", [ja[1], ja[0], ja[2], ja[3], ja[1], ja[2]])
    street("street_mix.png", [pl[2], ja[1], pl[4], ja[2], pl[3], ja[0]])
if len(st) >= 4 and len(na) >= 3:
    street("street_small.png", [st[0], st[1], st[2], st[3], st[1], st[2]])
    street("street_comuna_mix.png", [st[2], pl[0], st[1], ja[0], na[1], st[3], st[0], na[2]])   # an Nunoa-like block
