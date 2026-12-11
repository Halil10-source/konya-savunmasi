"""Karakter sprite'ları: Blender'da 3D insan/zombi modelleri kurulur, oyunun izometrik kamerasıyla
8 yönde render edilir. Her tip için bir sprite sayfası: satır = yön (0 = doğu, saat yönünde 45°),
sütun = kare (0-7 yürüme, 8-11 ateş/saldırı, 12 bekleme). Ayaklar her karede aynı piksele düşer.

Kullanım: python build_characters.py --out DIR [--only hero,walker] [--samples 16]
"""
import bpy, bmesh, math, random, sys, os, json, argparse, time
from mathutils import Vector, Matrix, Euler

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--only", default="")
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--frame", type=int, default=120)       # kare boyu (piksel)
ap.add_argument("--ss", type=float, default=1.5)        # oyundaki boyutun kaç katı render edilir
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

PX = 24.0
ELEV = math.radians(35.0)
CE, SE = math.cos(ELEV), math.sin(ELEV)
A = 1.0 / math.sqrt(2.0)
WALK, ACT, IDLE, DEAD = 8, 4, 1, 1
NF = WALK + ACT + IDLE + DEAD

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = args.samples
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.render.film_transparent = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -1.4
sc.render.resolution_x = args.frame
sc.render.resolution_y = args.frame
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"


def mat(name, color, rough=0.7, metal=0.0, noise=0.25, blood=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n["Principled BSDF"]
    geo = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 6
    l.new(geo.outputs["Object"], nz.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mx = n.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; mx.inputs[1].default_value = noise
    l.new(nz.outputs["Fac"], mx.inputs[0]); l.new(mx.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (*color, 1)
    mix.inputs[7].default_value = (color[0] * 0.4, color[1] * 0.4, color[2] * 0.4, 1)
    out = mix.outputs[2]
    if blood > 0:
        nb = n.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 6; nb.inputs["Detail"].default_value = 8
        l.new(geo.outputs["Object"], nb.inputs["Vector"])
        cr = n.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 1.0 - blood; cr.color_ramp.elements[1].position = 1.0 - blood + 0.04
        l.new(nb.outputs["Fac"], cr.inputs["Fac"])
        m2 = n.new("ShaderNodeMix"); m2.data_type = "RGBA"
        l.new(cr.outputs["Color"], m2.inputs[0]); l.new(out, m2.inputs[6])
        m2.inputs[7].default_value = (0.18, 0.015, 0.01, 1)
        out = m2.outputs[2]
    l.new(out, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    return m


def capsule(name, r0, r1, length, material, parent, offset=(0, 0, 0), segs=10):
    """Eklemden aşağı uzanan (-Z) yuvarlak uzuv."""
    bm = bmesh.new()
    rings = []
    for k, (z, r) in enumerate(((0.0, r0), (-length, r1))):
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    top = bm.verts.new((0, 0, r0 * 0.8)); bot = bm.verts.new((0, 0, -length - r1 * 0.8))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rings[0][j], rings[0][i], top))
        bm.faces.new((rings[1][i], rings[1][j], bot))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.parent = parent; ob.location = offset
    sub = ob.modifiers.new("s", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    return ob


def blob(name, size, material, parent, offset=(0, 0, 0), bevel=0.5):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.parent = parent; ob.location = offset
    bv = ob.modifiers.new("b", "BEVEL"); bv.width = min(size) * 0.3 * bevel; bv.segments = 2
    sub = ob.modifiers.new("s", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return ob


def sphere(name, r, material, parent, offset=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.parent = parent; ob.location = offset; ob.scale = scale
    return ob


def pivot(name, parent, loc):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    e.parent = parent; e.location = loc
    return e


class Body:
    def __init__(self, spec):
        s = spec
        k = s.get("scale", 1.0); wk = s.get("width", 1.0)
        self.spec = s
        self.root = pivot("root", None, (0, 0, 0))
        self.root.scale = (k * wk, k * wk, k)
        skin = mat("skin", s["skin"], 0.55, sss=0.05 if not s.get("zombie") else 0.0, noise=0.35 if s.get("zombie") else 0.15,
                   blood=s.get("blood", 0.0) * 0.6)
        shirt = mat("shirt", s["shirt"], 0.85, blood=s.get("blood", 0.0))
        pants = mat("pants", s["pants"], 0.85, blood=s.get("blood", 0.0) * 0.6)
        boots = mat("boots", s.get("boots", (0.05, 0.045, 0.04)), 0.6)
        self.hip = pivot("hip", self.root, (0, 0, 0.95))
        self.chest = pivot("chest", self.hip, (0, 0, 0.0))
        blob("pelvis", (0.2, 0.34, 0.18), pants, self.hip, (0, 0, -0.02))
        blob("torso", (0.22, 0.4 * s.get("belly", 1.0), 0.52), shirt, self.chest, (0.0, 0, 0.28))
        if s.get("vest"):
            vest = mat("vest", s["vest"], 0.8)
            blob("vest", (0.26, 0.42, 0.34), vest, self.chest, (0.0, 0, 0.32))
        if s.get("backpack"):
            bp = mat("pack", s["backpack"], 0.8)
            blob("pack", (0.16, 0.3, 0.36), bp, self.chest, (-0.18, 0, 0.32))
        self.neck = pivot("neck", self.chest, (0.0, 0, 0.56))
        capsule("neckm", 0.055, 0.055, 0.08, skin, self.neck, (0, 0, 0.08))
        self.head = pivot("head", self.neck, (0.0, 0, 0.1))
        sphere("headm", 0.105, skin, self.head, (0.01, 0, 0.08), (1.05, 0.95, 1.15))
        hc = s.get("hair")
        if hc:
            hair = mat("hair", hc, 0.8)
            sphere("hairm", 0.11, hair, self.head, (-0.015, 0, 0.11), (1.02, 0.98, 0.9))
        if s.get("beret"):
            bm_ = mat("beret", s["beret"], 0.8)
            sphere("beretm", 0.115, bm_, self.head, (-0.01, 0.02, 0.17), (1.1, 1.05, 0.45))
        if s.get("cap"):
            cm = mat("cap", s["cap"], 0.8)
            sphere("capm", 0.112, cm, self.head, (0.0, 0, 0.14), (1.05, 1.02, 0.6))
            blob("visor", (0.09, 0.14, 0.015), cm, self.head, (0.1, 0, 0.13))
        self.legs = []
        for side in (-1, 1):
            th = pivot("thigh", self.hip, (0, 0.1 * side, -0.04))
            capsule("thighm", 0.085, 0.065, 0.42, pants, th)
            kn = pivot("knee", th, (0, 0, -0.43))
            capsule("shinm", 0.062, 0.05, 0.4, pants, kn)
            ft = pivot("foot", kn, (0, 0, -0.42))
            blob("boot", (0.26, 0.11, 0.1), boots, ft, (0.06, 0, -0.03))
            self.legs.append((th, kn, ft))
        self.arms = []
        for side in (-1, 1):
            sh = pivot("shoulder", self.chest, (0.0, 0.23 * side * s.get("belly", 1.0), 0.5))
            capsule("uarm", 0.062, 0.05, 0.3, shirt, sh)
            el = pivot("elbow", sh, (0, 0, -0.31))
            capsule("farm", 0.05, 0.042, 0.27, skin if s.get("sleeves_short") else shirt, el)
            hd = pivot("hand", el, (0, 0, -0.29))
            sphere("handm", 0.045, skin, hd, (0, 0, -0.02))
            self.arms.append((sh, el, hd))
        self.gun = None
        if s.get("gun"):
            gm = mat("gun", (0.04, 0.04, 0.04), 0.4, 0.6, noise=0.1)
            wood = mat("gunwood", (0.25, 0.15, 0.07), 0.6)
            self.gun = pivot("gun", self.chest, (0.28, 0.0, 0.3))
            length = 0.85 if s["gun"] == "rifle" else 0.3
            blob("gunbody", (length, 0.05, 0.08), gm, self.gun, (length * 0.3, 0, 0), 0.2)
            if s["gun"] == "rifle":
                blob("stock", (0.25, 0.05, 0.1), wood, self.gun, (-0.18, 0, -0.03), 0.3)
                blob("mag", (0.06, 0.04, 0.16), gm, self.gun, (0.15, 0, -0.1), 0.2)

    def pose(self, kind, t):
        """kind: walk/run/shoot/attack/idle/rescue; t: 0..1 döngü."""
        s = self.spec
        zombie = s.get("zombie", False)
        ph = 2 * math.pi * t
        r = math.radians
        if kind == "dead":
            self._dead_pose()
            return
        lean = r(18) if zombie else (r(8) if kind == "run" else 0)
        self.chest.rotation_euler = (0, lean, 0)
        self.hip.location = (0, 0, 0.95)
        self.head.rotation_euler = (r(14) if zombie else 0, r(18) if zombie else 0, 0)
        amp = {"walk": 28, "run": 42, "rescue": 42}.get(kind, 0)
        if zombie and kind == "walk":
            amp = 20
        for i, (th, kn, ft) in enumerate(self.legs):
            p = ph + (0 if i == 0 else math.pi)
            if amp:
                sw = math.sin(p) * r(amp)
                bend = max(0.0, -math.cos(p)) * r(amp * 1.6)
                if zombie and i == 1:
                    sw *= 0.6  # topallama
                th.rotation_euler = (0, -sw, 0)
                kn.rotation_euler = (0, bend, 0)
                ft.rotation_euler = (0, -bend * 0.3, 0)
            else:
                th.rotation_euler = (0, r(-4 if i else 4), 0) if kind != "shoot" else (0, r(-14 if i else 12), 0)
                kn.rotation_euler = (0, r(6), 0)
                ft.rotation_euler = (0, 0, 0)
        if amp:
            self.hip.location = (0, 0, 0.95 + abs(math.sin(ph)) * 0.03 - 0.02)
        for i, (sh, el, hd) in enumerate(self.arms):
            side = -1 if i == 0 else 1
            if zombie:
                if kind == "attack":
                    sw = math.sin(ph + (0 if i == 0 else math.pi)) * r(40)
                    sh.rotation_euler = (r(10) * side, -r(95) + sw, 0)
                    el.rotation_euler = (0, -r(20), 0)
                else:
                    sw = math.sin(ph + (math.pi if i == 0 else 0)) * r(10)
                    sh.rotation_euler = (r(6) * side, -r(80) + sw, 0)
                    el.rotation_euler = (0, -r(15), 0)
            elif self.gun is not None and kind != "rescue":
                if kind == "shoot":
                    # nişan: tüfek omuzda, ileri
                    sh.rotation_euler = (r(-20) * side if i == 0 else r(30), -r(80), 0)
                    el.rotation_euler = (0, -r(10) if i == 1 else -r(40), 0)
                else:
                    sh.rotation_euler = (r(-10) * side, -r(35), 0)
                    el.rotation_euler = (0, -r(75), 0)
            else:
                sw = math.sin(ph + (math.pi if i == 0 else 0)) * r(amp * 0.9 if amp else 4)
                sh.rotation_euler = (r(6) * side, sw, 0)
                el.rotation_euler = (0, -r(20 + (25 if kind in ("run", "rescue") else 0)), 0)
        if self.gun is not None:
            if kind == "shoot":
                kick = r(4) * max(0.0, math.cos(ph))
                self.gun.location = (0.28, -0.05, 0.42)
                self.gun.rotation_euler = (0, -kick, 0)
            else:
                self.gun.location = (0.22, 0.0, 0.26)
                self.gun.rotation_euler = (r(-40), r(-15), 0)


def _dead_pose(self):
    r = math.radians
    self.chest.rotation_euler = (0, r(4), 0)
    self.hip.location = (0, 0, 0.95)
    self.head.rotation_euler = (r(70), r(10), 0)
    for i, (th, kn, ft) in enumerate(self.legs):
        th.rotation_euler = (r(8 if i else -12), r(-6 if i else 10), 0)
        kn.rotation_euler = (0, r(25 if i else 5), 0)
        ft.rotation_euler = (0, r(30), 0)
    for i, (sh, el, hd) in enumerate(self.arms):
        side = -1 if i == 0 else 1
        sh.rotation_euler = (r(55 if i == 0 else -100) * side, r(-20 if i else 30), 0)
        el.rotation_euler = (0, -r(40 if i else 10), 0)
    if self.gun is not None:
        self.gun.location = (0.1, -0.5, 0.1)
        self.gun.rotation_euler = (r(-80), 0, r(30))


Body._dead_pose = _dead_pose

SPECS = {
    "hero": {"skin": (0.62, 0.42, 0.3), "shirt": (0.22, 0.24, 0.14), "pants": (0.2, 0.21, 0.13), "vest": (0.15, 0.15, 0.1),
             "beret": (0.5, 0.06, 0.05), "hair": (0.05, 0.04, 0.03), "gun": "rifle", "backpack": (0.2, 0.2, 0.13)},
    "survivor1": {"skin": (0.66, 0.46, 0.33), "shirt": (0.18, 0.24, 0.34), "pants": (0.12, 0.13, 0.18), "hair": (0.08, 0.06, 0.04), "gun": "rifle", "vest": (0.2, 0.18, 0.12)},
    "survivor2": {"skin": (0.55, 0.38, 0.27), "shirt": (0.38, 0.2, 0.15), "pants": (0.22, 0.2, 0.17), "cap": (0.12, 0.14, 0.1), "gun": "rifle"},
    "survivor3": {"skin": (0.7, 0.52, 0.4), "shirt": (0.32, 0.33, 0.3), "pants": (0.16, 0.17, 0.2), "hair": (0.3, 0.2, 0.1), "gun": "rifle", "backpack": (0.3, 0.12, 0.1)},
    "civilian": {"skin": (0.66, 0.46, 0.33), "shirt": (0.55, 0.5, 0.42), "pants": (0.18, 0.22, 0.3), "hair": (0.1, 0.07, 0.05), "backpack": (0.15, 0.2, 0.3), "sleeves_short": True},
    "walker": {"zombie": True, "skin": (0.42, 0.46, 0.36), "shirt": (0.3, 0.3, 0.32), "pants": (0.15, 0.16, 0.2), "hair": (0.08, 0.07, 0.06), "blood": 0.35, "sleeves_short": True},
    "walker2": {"zombie": True, "skin": (0.5, 0.48, 0.4), "shirt": (0.45, 0.38, 0.28), "pants": (0.25, 0.22, 0.18), "blood": 0.45, "hair": (0.25, 0.22, 0.2)},
    "runner": {"zombie": True, "skin": (0.46, 0.43, 0.38), "shirt": (0.5, 0.12, 0.1), "pants": (0.12, 0.12, 0.14), "blood": 0.4, "scale": 0.95, "width": 0.9, "sleeves_short": True},
    "brute": {"zombie": True, "skin": (0.38, 0.4, 0.32), "shirt": (0.2, 0.22, 0.25), "pants": (0.14, 0.13, 0.12), "blood": 0.5, "scale": 1.25, "width": 1.35, "belly": 1.25, "sleeves_short": True},
    "boss": {"zombie": True, "skin": (0.36, 0.26, 0.24), "shirt": (0.12, 0.1, 0.1), "pants": (0.1, 0.09, 0.08), "blood": 0.6, "scale": 2.0, "width": 1.5, "belly": 1.3, "sleeves_short": True},
}
# tip → (kare ölçeği: büyük tipler için daha geniş kare)
FRAME_MUL = {"brute": 1.3, "boss": 2.2}

# ışık ve kamera (haritayla aynı)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
sd = (-0.75 * u_hat - 0.66 * v_hat).normalized(); el = math.radians(42)
to_sun = Vector((sd.x * math.cos(el), sd.y * math.cos(el), math.sin(el)))
sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
sun.data.energy = 4.0; sun.data.color = (1.0, 0.93, 0.82); sun.data.angle = math.radians(2)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.75, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
# gölge yakalayıcı zemin
bpy.ops.mesh.primitive_plane_add(size=8)
catcher = bpy.context.object; catcher.is_shadow_catcher = True

cam_x = Vector((A, A, 0)); cam_z = Vector((CE * A, -CE * A, SE)); cam_y = cam_z.cross(cam_x)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.data.type = "ORTHO"; sc.camera = cam
ANCHOR = (0.5, 0.78)   # ayak noktasının karedeki yeri (sol üstten oran)

os.makedirs(args.out, exist_ok=True)
meta = {}
only = [x for x in args.only.split(",") if x]
for name, spec in SPECS.items():
    if only and name not in only:
        continue
    t0 = time.time()
    # önceki modeli sil
    for ob in list(sc.objects):
        if ob not in (sun, catcher, cam):
            bpy.data.objects.remove(ob, do_unlink=True)
    body = Body(spec)
    fm = FRAME_MUL.get(name, 1.0)
    fpx = int(args.frame * fm)
    world_px = fpx / args.ss               # karenin oyundaki ekran genişliği
    sc.render.resolution_x = fpx; sc.render.resolution_y = fpx
    cam.data.ortho_scale = world_px / PX
    # ayak (dünya orijini) karede ANCHOR noktasına düşsün
    off_x = (0.5 - ANCHOR[0]) * world_px / PX
    off_y = (ANCHOR[1] - 0.5) * world_px / PX
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    center = cam_x * off_x + cam_y * off_y
    cam.matrix_world = Matrix.Translation(center + cam_z * 30.0) @ rot.to_4x4()
    zombie = spec.get("zombie", False)
    frames = []
    for k in range(WALK):
        frames.append(("run" if name in ("runner",) else ("rescue" if name == "civilian" else "walk"), k / WALK))
    for k in range(ACT):
        frames.append(("attack" if zombie else "shoot", k / ACT))
    frames.append(("idle", 0.0))
    frames.append(("dead", 0.0))
    tmp = os.path.join(args.out, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    paths = []
    for d in range(8):
        for fi, (kind, t) in enumerate(frames):
            yaw = -math.radians(d * 45.0)
            if kind == "dead":
                # yüzüstü yere düşmüş, gövdenin ortası ayak noktasına gelsin
                body.root.rotation_euler = Euler((0, math.radians(86), yaw), "XYZ")
                kk = spec.get("scale", 1.0)
                body.root.location = (-0.9 * kk * math.cos(yaw), -0.9 * kk * math.sin(yaw), 0.1 * kk * spec.get("width", 1.0))
            else:
                body.root.rotation_euler = (0, 0, yaw)
                body.root.location = (0, 0, 0)
            body.pose(kind, t)
            p = os.path.join(tmp, "%s_%d_%02d.png" % (name, d, fi))
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            paths.append((d, fi, p))
    # sayfaya birleştir
    sheet = bpy.data.images.new(name, NF * fpx, 8 * fpx, alpha=True)
    import numpy as np
    buf = np.zeros((8 * fpx, NF * fpx, 4), np.float32)
    for d, fi, p in paths:
        im = bpy.data.images.load(p)
        a = np.empty(fpx * fpx * 4, np.float32); im.pixels.foreach_get(a)
        a = a.reshape(fpx, fpx, 4)[::-1]          # üstten aşağı
        buf[d * fpx:(d + 1) * fpx, fi * fpx:(fi + 1) * fpx] = a
        bpy.data.images.remove(im)
        os.remove(p)
    sheet.pixels.foreach_set(buf[::-1].ravel())
    sheet.filepath_raw = os.path.join(args.out, name + ".png")
    sheet.file_format = "PNG"
    sheet.save()
    meta[name] = {"frame": fpx, "scale": 1.0 / args.ss, "anchor": [ANCHOR[0] * fpx, ANCHOR[1] * fpx],
                  "walk": WALK, "act": ACT, "idle": WALK + ACT, "dead": WALK + ACT + IDLE, "cols": NF}
    print("SHEET", name, "%.0fs" % (time.time() - t0), flush=True)
old = {}
mp = os.path.join(args.out, "characters.json")
if os.path.exists(mp):
    old = json.load(open(mp))
old.update(meta)
json.dump(old, open(mp, "w"), indent=1)
print("DONE")
