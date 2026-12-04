"""Render a scene written by urbiq.mesh (OBJ + MTL, z up, tint in vertex colours) in Blender, headless:

  blender -b --factory-startup -P tools/render/render.py -- out/scenes/a_row.obj [--views street,aerial]
          [--samples 32] [--res 1280x720] [--out out/renders]

Each material: its texture (out/textures/<material>.color.png, else the placeholder in out/textures_placeholder/,
else flat grey) multiplied by the vertex colour. Sun + sky, a ground plane, cameras from the scene's JSON (a car
driver's eye, 1.2 m, down the street; an oblique aerial), else from the scene's bounds. PNGs to out/renders/.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "out" / "textures"      # (--tex <dir> overrides: a worktree has no out/)
PLACEHOLDER = ROOT / "out" / "textures_placeholder"
FLAT = {"scl_road": (0.30, 0.30, 0.31), "scl_sidewalk": (0.62, 0.61, 0.58), "scl_ground": (0.42, 0.45, 0.33)}


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {"scene": a[0], "views": None, "samples": 32, "res": (1280, 720), "out": str(ROOT / "out" / "renders")}
    i = 1
    while i < len(a):
        k, v = a[i], a[i + 1]
        if k == "--views":
            out["views"] = v.split(",")
        elif k == "--samples":
            out["samples"] = int(v)
        elif k == "--res":
            out["res"] = tuple(int(x) for x in v.split("x"))
        elif k == "--out":
            out["out"] = v
        elif k == "--tex":
            global TEX
            TEX = Path(v)
        i += 2
    return out


def texture_for(name):
    for d in (TEX, PLACEHOLDER):
        p = d / f"{name}.color.png"
        if p.exists():
            return p, d is TEX
    return None, False


def import_scene(path):
    bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z")
    objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not objs:
        raise SystemExit("nothing imported")
    return objs


def make_material(mat, color_attr):
    name = mat.name.split(".")[0]
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.25 if name == "bne_urbiq_scl_glass" else 0.85
    if name == "bne_urbiq_scl_glass":
        bsdf.inputs["Metallic"].default_value = 0.3
    else:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0 if name in FLAT else 0.25
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = color_attr or ""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(vc.outputs["Color"], mix.inputs[7])
    tex_path, real = texture_for(name)
    if tex_path is not None:
        img = bpy.data.images.load(str(tex_path), check_existing=True)
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        tx.extension = "REPEAT"
        tx.interpolation = "Linear"
        nt.links.new(tx.outputs["Color"], mix.inputs[6])
    else:
        c = FLAT.get(name, (0.6, 0.6, 0.6))
        mix.inputs[6].default_value = (*c, 1.0) if name in FLAT else (0.8, 0.8, 0.8, 1.0)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mat.use_backface_culling = True
    return "real" if real else ("placeholder" if tex_path else "flat")


def world_and_sun():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "PREETHAM", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    try:
        sky.sun_elevation = math.radians(38)
        sky.sun_rotation = math.radians(140)
    except AttributeError:
        pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.25
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(1.0)
    sun = bpy.data.objects.new("sun", sun_data)
    sun.rotation_euler = (math.radians(52), 0.0, math.radians(140 + 90))
    sc.collection.objects.link(sun)


def ground(z, half=2000.0):
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("plane")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.09, 0.11, 0.06, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0      # (no sky sheen at grazing angles)
    nt.links.new(bsdf.outputs["BSDF"], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("ground", me))


def camera(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 5000
    cam = bpy.data.objects.new(name, cd)
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    return cam


def engine(samples):
    sc = bpy.context.scene
    for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = e
            try:
                sc.eevee.taa_render_samples = samples
            except AttributeError:
                pass
            return e
        except TypeError:
            continue
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    return "CYCLES"


def main():
    a = args()
    scene = Path(a["scene"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = import_scene(scene)
    kinds = {}
    for o in objs:
        ca = o.data.color_attributes
        attr = ca[0].name if len(ca) else None
        if attr is None:
            print("warning: no vertex colours imported (tints missing)")
        for m in o.data.materials:
            if m is not None and m.name not in kinds:
                kinds[m.name] = make_material(m, attr)
    print("materials:", kinds)
    info = {}
    js = scene.with_suffix(".json")
    if js.exists():
        info = json.loads(js.read_text(encoding="utf-8"))
    ground(float(info.get("ground_z", 0.0)) - 0.3)
    world_and_sun()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = a["res"]
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.exposure = -0.9     # (the sun washed the wall tints out to near white)
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    print("engine:", engine(a["samples"]))
    cams = info.get("cameras")
    if not cams:
        lo = Vector((min(v[i] for o in objs for v in o.bound_box) for i in range(3)))
        hi = Vector((max(v[i] for o in objs for v in o.bound_box) for i in range(3)))
        c = (lo + hi) / 2
        cams = {"aerial": {"loc": [lo.x - 40, lo.y - 60, hi.z + 60], "target": list(c), "lens": 30},
                "street": {"loc": [lo.x - 5, lo.y - 5, lo.z + 1.2], "target": [c.x, c.y, lo.z + 5], "lens": 22}}
    out = Path(a["out"])
    out.mkdir(parents=True, exist_ok=True)
    for name, cfg in cams.items():
        if a["views"] and not any(name.startswith(v) for v in a["views"]):
            continue
        sc.camera = camera(name, cfg["loc"], cfg["target"], cfg.get("lens", 24))
        sc.render.filepath = str(out / f"{scene.stem}_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("wrote", sc.render.filepath)


main()
