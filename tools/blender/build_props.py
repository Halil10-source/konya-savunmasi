"""Son Tren: Haydarpaşa — oyunda yerleştirilen tekil parçalar: mayın, yakıt varili, makineli tüfek yuvası.
Sahneyle aynı açıdan, aynı gündüz ışığıyla render edilir. Çıktı: assets/props/props.png + props.json

Kullanım: python build_props.py --out assets/props [--scale 1.5] [--samples 48]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")   # ön sahne: daha yatay bakış (üs -30 kalır)
from common import *

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.5)
ap.add_argument("--samples", type=int, default=48)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)


def objmat(name, base, rough=0.7, metal=0.0, scale=6.0, amt=0.35, bump=0.4, weave=False):
    b = MB(name)
    tc = b.node("ShaderNodeTexCoord"); p = tc.outputs["Object"]
    n = b.node("ShaderNodeTexNoise", i_Scale=scale, i_Detail=8.0); b.link(p, n.inputs["Vector"])
    col = b.mix(b.ramp(n.outputs["Fac"], [(0.3, (0, 0, 0)), (0.7, (1, 1, 1))]), (base[0] * (1 - amt), base[1] * (1 - amt), base[2] * (1 - amt)), base)
    b.set("Base Color", col); b.set("Roughness", rough); b.set("Metallic", metal)
    h = n.outputs["Fac"]
    if weave:
        w1 = b.node("ShaderNodeTexWave", i_Scale=70.0); w1.wave_type = "BANDS"; w1.bands_direction = "X"
        w2 = b.node("ShaderNodeTexWave", i_Scale=70.0); w2.wave_type = "BANDS"; w2.bands_direction = "Y"
        b.link(p, w1.inputs["Vector"]); b.link(p, w2.inputs["Vector"])
        h = b.math("ADD", b.math("MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"]), b.math("MULTIPLY", n.outputs["Fac"], 1.5))
    b.bump(h, bump, 0.01)
    return b.mat


MATS = {
    "olive": objmat("olive", (0.17, 0.19, 0.12), 0.6, 0.3),
    "dirt": objmat("dirt", (0.2, 0.15, 0.1), 0.95, scale=12, amt=0.5, bump=0.9),
    "barrel_red": objmat("barrelred", (0.45, 0.05, 0.03), 0.45, 0.6, scale=4),
    "hazard": objmat("hazard", (0.8, 0.6, 0.05), 0.5, scale=10, amt=0.2),
    "iron": objmat("iron", (0.05, 0.05, 0.05), 0.4, 0.8),
    "burlap": objmat("burlap", (0.58, 0.47, 0.29), 0.95, scale=4, amt=0.35, bump=0.6, weave=True),
    "burlap2": objmat("burlap2", (0.44, 0.42, 0.26), 0.95, scale=4, amt=0.35, bump=0.6, weave=True),
    "wood": objmat("wood", (0.35, 0.24, 0.13), 0.8),
    "brass": objmat("brass", (0.6, 0.45, 0.15), 0.35, 0.9),
}


def cube(name, sx, sy, sz, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, coll=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z = v.co.z * sz + sz / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if bevel:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = 2
    return o


def cyl(name, r, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), verts=24, coll=None, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o


def sandbag(coll, loc, rz, mat):
    o = cube("bag", 0.62, 0.36, 0.19, mat, loc, (0, 0, rz), coll=coll)
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = 0.035; bv.segments = 1
    md = o.modifiers.new("s", "SUBSURF"); md.levels = 2; md.render_levels = 2
    for p in o.data.polygons:
        p.use_smooth = True


items = {}
# mayın: yarı gömülü tanksavar mayını, üstünde toprak
c = bpy.data.collections.new("mine"); sc.collection.children.link(c); items["mine"] = c
mound = cyl("mound", 0.42, 0.06, MATS["dirt"], coll=c, r2=0.3)
cyl("mine", 0.17, 0.07, MATS["olive"], (0, 0, 0.03), coll=c)
cyl("fuze", 0.05, 0.03, MATS["iron"], (0, 0, 0.1), coll=c)
cyl("handle", 0.02, 0.06, MATS["iron"], (0.12, 0, 0.07), (0, 1.57, 0), coll=c)
# yakıt varili
c = bpy.data.collections.new("barrel"); sc.collection.children.link(c); items["barrel"] = c
cyl("drum", 0.29, 0.88, MATS["barrel_red"], coll=c)
for z in (0.28, 0.6):
    cyl("hoop", 0.296, 0.03, MATS["barrel_red"], (0, 0, z), coll=c)
cube("label", 0.01, 0.2, 0.2, MATS["hazard"], (0.2, -0.2, 0.42), (0, 0.785, -0.785), coll=c)
cube("label2", 0.01, 0.2, 0.2, MATS["hazard"], (0.05, 0.285, 0.42), (0.785, 0, 0), coll=c)
cyl("cap", 0.04, 0.02, MATS["iron"], (0.15, 0.1, 0.88), coll=c)
# otomatik silahlar: sehpa üstünde ağır makineli tüfek ve otomatik bomba atar. +x'e bakacak kurulur,
# 8 yönde döndürülerek render edilir (yuvaları sahneye işlendi).
guns = {}


def tripod(c, h):
    for ang in (0.0, 2.3, -2.3):
        dx, dy = math.cos(ang) * 0.55, math.sin(ang) * 0.55
        L = math.sqrt(dx * dx + dy * dy + h * h)
        o = cyl("leg", 0.02, L, MATS["iron"], (dx, dy, 0), coll=c, verts=8)
        o.rotation_euler = (0, 0, 0)
        v = Vector((-dx, -dy, h)).normalized()
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    cyl("pintle", 0.035, 0.12, MATS["iron"], (0, 0, h - 0.02), coll=c)


c = bpy.data.collections.new("mg"); sc.collection.children.link(c); guns["mg"] = c
tripod(c, 0.62)
cube("receiver", 0.62, 0.16, 0.19, MATS["iron"], (0.05, 0, 0.66), bevel=0.012, coll=c)
cube("feedcover", 0.3, 0.17, 0.04, MATS["iron"], (0.1, 0, 0.85), bevel=0.01, coll=c)
cyl("jacket", 0.045, 0.42, MATS["iron"], (0.36, 0, 0.75), (0, 1.5708, 0), coll=c)
for k in range(6):
    cyl("hole", 0.047, 0.02, MATS["olive"], (0.42 + k * 0.06, 0, 0.75), (0, 1.5708, 0), 12, coll=c)
cyl("barrel", 0.028, 1.05, MATS["iron"], (0.36, 0, 0.75), (0, 1.5708, 0), coll=c)
cyl("flash", 0.04, 0.1, MATS["iron"], (1.38, 0, 0.75), (0, 1.5708, 0), coll=c)
for sy in (-0.07, 0.07):
    cyl("grip", 0.022, 0.13, MATS["wood"], (-0.3, sy, 0.75), (0, 1.5708, 0), 10, coll=c)
cube("ammocan", 0.3, 0.13, 0.2, MATS["olive"], (0.05, 0.2, 0.52), bevel=0.01, coll=c)
for i in range(9):
    cyl("round", 0.009, 0.08, MATS["brass"], (0.05 + (i - 4) * 0.026, 0.12, 0.74 - abs(i - 4) * 0.012), (1.5708, 0, 0), 6, coll=c)
cube("shield", 0.02, 0.62, 0.42, MATS["olive"], (0.32, 0, 0.5), bevel=0.01, coll=c)

c = bpy.data.collections.new("agl"); sc.collection.children.link(c); guns["agl"] = c
tripod(c, 0.58)
cube("receiver", 0.68, 0.26, 0.24, MATS["olive"], (0.02, 0, 0.6), bevel=0.02, coll=c)
cube("topcover", 0.5, 0.27, 0.05, MATS["iron"], (0.05, 0, 0.84), bevel=0.01, coll=c)
cyl("barrel", 0.05, 0.42, MATS["iron"], (0.36, 0, 0.72), (0, 1.5708, 0), coll=c)
for k in range(5):
    cyl("fin", 0.062, 0.018, MATS["iron"], (0.4 + k * 0.06, 0, 0.72), (0, 1.5708, 0), 14, coll=c)
cyl("muzzle", 0.058, 0.06, MATS["iron"], (0.78, 0, 0.72), (0, 1.5708, 0), coll=c)
cube("sight", 0.05, 0.04, 0.16, MATS["iron"], (-0.05, -0.1, 0.89), coll=c)
for sy in (-0.09, 0.09):
    cyl("grip", 0.024, 0.14, MATS["iron"], (-0.38, sy, 0.73), (0, 1.5708, 0), 10, coll=c)
cube("ammocan", 0.36, 0.28, 0.32, MATS["olive"], (0.0, 0.32, 0.38), bevel=0.015, coll=c)
cube("belt", 0.2, 0.06, 0.08, MATS["brass"], (0.0, 0.17, 0.72), (0.3, 0, 0), coll=c)

gun_pivots = {}
for name, c in guns.items():
    gp = bpy.data.objects.new("gp_" + name, None); sc.collection.objects.link(gp)
    for ob in c.objects:
        if ob.parent is None:
            ob.parent = gp
    gun_pivots[name] = gp
    items[name] = c

pivot = bpy.data.objects.new("root", None); sc.collection.objects.link(pivot)
for c in items.values():
    for ob in c.objects:
        if ob.parent is None:
            ob.parent = pivot
for gp in gun_pivots.values():
    gp.parent = pivot
pivot.rotation_euler = (0, 0, -ROT)
bpy.context.view_layer.update()
setup_day_light()
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
meta = {"scale": args.scale, "frames": {}}
imgs = []
jobs = [("mine", "mine", None), ("barrel", "barrel", None)]
for gname in guns:
    for k in range(8):
        jobs.append(("%s_%d" % (gname, k), gname, k))
EXT = {"mine": (0.5, 0.2), "barrel": (0.4, 1.0), "mg": (1.45, 1.05), "agl": (1.0, 1.05)}
for fname, name, k in jobs:
    ext = EXT[name]
    if k is not None:
        # yerel açı k*45° (oyunda atan2(y, x)); Blender'da y ters olduğu için -k*45°
        gun_pivots[name].rotation_euler = (0, 0, -math.radians(45 * k))
    pts = [project(xx * PX, yy * PX, zz * PX) for xx in (-ext[0], ext[0]) for yy in (-ext[0], ext[0]) for zz in (0, ext[1])]
    sx0 = math.floor(min(p[0] for p in pts)) - 2; sx1 = math.ceil(max(p[0] for p in pts)) + 2
    sy0 = math.floor(min(p[1] for p in pts)) - 2; sy1 = math.ceil(max(p[1] for p in pts)) + 2
    for o in sc.objects:
        if o.type == "CAMERA":
            bpy.data.objects.remove(o)
    setup_camera(sx0, sy0, sx1 - sx0, sy1 - sy0, args.scale)
    for n2, c2 in items.items():
        c2.hide_render = n2 != name
    bpy.context.view_layer.update()
    pth = os.path.join(args.out, "_" + fname + ".png")
    render(pth, args.samples)
    imgs.append((fname, pth, (-sx0 * args.scale, -sy0 * args.scale)))
# yan yana atlas
loaded = []
for name, pth, anc in imgs:
    im = bpy.data.images.load(pth)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    loaded.append((name, a.reshape(im.size[1], im.size[0], 4)[::-1], anc))
W = sum(a.shape[1] for _, a, _ in loaded); H = max(a.shape[0] for _, a, _ in loaded)
atlas = np.zeros((H, W, 4), np.float32)
x = 0
for name, a, anc in loaded:
    atlas[:a.shape[0], x:x + a.shape[1]] = a
    meta["frames"][name] = {"rect": [x, 0, a.shape[1], a.shape[0]], "anchor": list(anc)}
    x += a.shape[1]
out = bpy.data.images.new("props", W, H, alpha=True)
out.pixels.foreach_set(atlas[::-1].ravel())
out.filepath_raw = os.path.join(args.out, "props.png"); out.file_format = "PNG"; out.save()
for _, pth, _ in imgs:
    os.remove(pth)
json.dump(meta, open(os.path.join(args.out, "props.json"), "w"), indent=1)
print("DONE", flush=True)
