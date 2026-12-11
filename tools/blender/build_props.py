"""Barikat parçaları: kum torbası ve ahşap kapı paneli. Haritayla aynı izometrik kamera ve güneşle,
4 yönde (0, 45, 90, 135°) render edilir. Çıktı: props.png (satır = parça, sütun = yön) ve props.json.

Kullanım: python build_props.py --out DIR
"""
import bpy, bmesh, math, sys, os, json, argparse
from mathutils import Vector, Matrix
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--ss", type=float, default=2.0)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

PX = 24.0
ELEV = math.radians(35.0)
CE, SE = math.cos(ELEV), math.sin(ELEV)
A = 1.0 / math.sqrt(2.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = args.samples
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -1.4
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"


def nodes_mat(name, base, rough, bump_scale, weave=False, wood=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 8
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base[0] * 0.55, base[1] * 0.55, base[2] * 0.55, 1)
    ramp.color_ramp.elements[1].color = (*base, 1)
    l.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25 if wood else 0.6
    if weave:
        w1 = n.new("ShaderNodeTexWave"); w1.inputs["Scale"].default_value = 60; w1.wave_type = "BANDS"; w1.bands_direction = "X"
        w2 = n.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = 60; w2.wave_type = "BANDS"; w2.bands_direction = "Y"
        l.new(tc.outputs["Object"], w1.inputs["Vector"]); l.new(tc.outputs["Object"], w2.inputs["Vector"])
        mx = n.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
        l.new(w1.outputs["Fac"], mx.inputs[0]); l.new(w2.outputs["Fac"], mx.inputs[1])
        l.new(mx.outputs[0], bump.inputs["Height"])
    elif wood:
        w = n.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 1.2; w.inputs["Distortion"].default_value = 1.5
        w.inputs["Detail"].default_value = 4; w.bands_direction = "X"
        l.new(tc.outputs["Object"], w.inputs["Vector"])
        l.new(w.outputs["Fac"], bump.inputs["Height"])
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs[0].default_value = 0.12
        l.new(ramp.outputs["Color"], mix.inputs[6]); l.new(w.outputs["Color"], mix.inputs[7])
        l.new(mix.outputs[2], b.inputs["Base Color"])
    else:
        l.new(nz.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


burlap = nodes_mat("burlap", (0.5, 0.42, 0.28), 0.95, 1, weave=True)
wood = nodes_mat("wood", (0.36, 0.24, 0.13), 0.8, 1, wood=True)
metal = nodes_mat("nail", (0.2, 0.2, 0.2), 0.4, 1)


def sandbag():
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = (0.64, 0.38, 0.2)
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new("s", "SUBSURF"); md.levels = 3; md.render_levels = 3
    cast = o.modifiers.new("c", "CAST"); cast.factor = 0.25
    dis = o.modifiers.new("d", "DISPLACE"); tex = bpy.data.textures.new("t", "CLOUDS"); tex.noise_scale = 0.12
    dis.texture = tex; dis.strength = 0.025
    o.location = (0, 0, 0.085)
    o.data.materials.append(burlap)
    bpy.ops.object.shade_smooth()
    return [o]


def gate():
    objs = []
    L = 1.7
    for zc in (0.25, 0.6, 0.95):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
        o.scale = (L, 0.05, 0.26); o.location = (0, 0, zc); o.rotation_euler = (0, math.radians(1.5 * (zc - 0.6) * 10), 0)
        o.data.materials.append(wood); objs.append(o)
    for xc in (-L / 2 + 0.06, L / 2 - 0.06):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
        o.scale = (0.1, 0.1, 1.25); o.location = (xc, 0.07, 0.62)
        o.data.materials.append(wood); objs.append(o)
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    o.scale = (1.85, 0.05, 0.12); o.location = (0, 0.06, 0.6); o.rotation_euler = (0, math.radians(31), 0)
    o.data.materials.append(wood); objs.append(o)
    for o in objs:
        bv = o.modifiers.new("b", "BEVEL"); bv.width = 0.01
    return objs


sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
sd = (-0.75 * u_hat - 0.66 * v_hat).normalized(); el = math.radians(42)
to_sun = Vector((sd.x * math.cos(el), sd.y * math.cos(el), math.sin(el)))
sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
sun.data.energy = 4.0; sun.data.color = (1.0, 0.93, 0.82); sun.data.angle = math.radians(2)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.75, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
bpy.ops.mesh.primitive_plane_add(size=8); catcher = bpy.context.object; catcher.is_shadow_catcher = True
cam_x = Vector((A, A, 0)); cam_z = Vector((CE * A, -CE * A, SE)); cam_y = cam_z.cross(cam_x)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.data.type = "ORTHO"; sc.camera = cam
ANCHOR = (0.5, 0.7)
PARTS = [("sandbag", sandbag, 40), ("gate", gate, 96)]
os.makedirs(args.out, exist_ok=True)
meta = {}
rows = []
for name, fn, game_px in PARTS:
    for ob in list(sc.objects):
        if ob not in (sun, catcher, cam):
            bpy.data.objects.remove(ob, do_unlink=True)
    objs = fn()
    root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
    for o in objs:
        o.parent = root
    fpx = int(game_px * args.ss)
    sc.render.resolution_x = fpx; sc.render.resolution_y = fpx
    cam.data.ortho_scale = game_px / PX
    off_x = (0.5 - ANCHOR[0]) * game_px / PX; off_y = (ANCHOR[1] - 0.5) * game_px / PX
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    cam.matrix_world = Matrix.Translation(cam_x * off_x + cam_y * off_y + cam_z * 30.0) @ rot.to_4x4()
    frames = []
    for k in range(4):
        root.rotation_euler = (0, 0, -math.radians(k * 45.0))
        p = os.path.join(args.out, "_%s_%d.png" % (name, k))
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        a = np.empty(fpx * fpx * 4, np.float32); im.pixels.foreach_get(a)
        frames.append(a.reshape(fpx, fpx, 4)[::-1].copy())
        bpy.data.images.remove(im); os.remove(p)
    rows.append((name, fpx, frames))
    meta[name] = {"frame": fpx, "scale": 1.0 / args.ss, "anchor": [ANCHOR[0] * fpx, ANCHOR[1] * fpx], "cols": 4}
W = max(f * 4 for _, f, _ in rows); H = sum(f for _, f, _ in rows)
buf = np.zeros((H, W, 4), np.float32)
y = 0
for name, fpx, frames in rows:
    for k, fr in enumerate(frames):
        buf[y:y + fpx, k * fpx:(k + 1) * fpx] = fr
    meta[name]["y"] = y
    y += fpx
img = bpy.data.images.new("props", W, H, alpha=True)
img.pixels.foreach_set(buf[::-1].ravel())
img.filepath_raw = os.path.join(args.out, "props.png"); img.file_format = "PNG"; img.save()
json.dump(meta, open(os.path.join(args.out, "props.json"), "w"), indent=1)
print("DONE")
