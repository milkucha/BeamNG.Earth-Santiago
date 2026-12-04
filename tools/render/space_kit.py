"""Blender script: render each piece of the kit OBJ (tools/build_space_kit.py --obj) in its own frame, with a
1.75 m grey figure for scale.

  blender -b --factory-startup -P tools/render/space_kit.py -- out/space-kit/kit.obj <out dir> [size px]
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
obj_path, out_dir = Path(a[0]), Path(a[1])
size = int(a[2]) if len(a) > 2 else 512
out_dir.mkdir(parents=True, exist_ok=True)
PBR = {"steel": (.7, .45), "iron_black": (.4, .5), "iron_green": (.3, .55), "bronze": (.6, .5), "water": (0., .08),
       "glass": (0., .2)}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=str(obj_path), forward_axis="Y", up_axis="Z")
pieces = sorted((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: int(o.name[5:].split(".")[0]))
for o in pieces:
    for m in o.data.materials:
        key = m.name.split(".")[0].replace("bne_urbiq_scl_kit_", "")
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        met, rough = PBR.get(key, (0., .85))
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough

sc = bpy.context.scene
w = bpy.data.worlds.new("sky")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (.55, .65, .8, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = .6
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
sc.collection.objects.link(sun)


def plain(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.
    return m


def quad_obj(name, verts, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(range(len(verts)))] if len(verts) == 4 else
                   [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


quad_obj("ground", [(-500, -500, 0), (500, -500, 0), (500, 500, 0), (-500, 500, 0)], plain("pave", (.42, .40, .37)))
figure_mat = plain("figure", (.5, .5, .5))
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = e
        break
    except TypeError:
        continue
sc.eevee.taa_render_samples = 32
sc.render.resolution_x = sc.render.resolution_y = size
sc.view_settings.view_transform = "AgX"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.lens = 50
sc.collection.objects.link(cam)
sc.camera = cam

for i, o in enumerate(pieces):
    for p in pieces:
        p.hide_render = p is not o
    lo = Vector([min(v[k] for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for k in range(3)])
    hi = Vector([max(v[k] for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for k in range(3)])
    x0 = lo.x - .7
    fig = quad_obj(f"fig{i}", [(x0 - .2, -.12, 0), (x0 + .2, -.12, 0), (x0 + .2, .12, 0), (x0 - .2, .12, 0),
                               (x0 - .2, -.12, 1.75), (x0 + .2, -.12, 1.75), (x0 + .2, .12, 1.75),
                               (x0 - .2, .12, 1.75)], figure_mat)
    c = (Vector((x0 - .2, lo.y, 0)) + hi) / 2
    r = max((hi - Vector((x0 - .2, lo.y, 0))).length / 2, 1.)
    d = Vector((-.45, -1., .42)).normalized()
    cam.location = c + d * r * 2.9
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(out_dir / f"piece_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(fig)
