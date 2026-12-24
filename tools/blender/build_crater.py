"""Bomba çukurları: kırılıp kalkmış asfalt, altından çıkan toprak, saçılmış moloz ve is.
Oyunun bakış açısından, gece projektörünün geldiği yönden ışıkla çizilir; saydam kenarla yola oturur.
  /opt/bpyenv/bin/python tools/blender/build_crater.py --out DIR  -> crater.png + crater.json (4 değişik çukur yan yana)"""
import os, sys, math, json, argparse
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image

ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--n", type=int, default=4); ap.add_argument("--samples", type=int, default=64)
a = ap.parse_args(sys.argv[1:] if "--" not in sys.argv else sys.argv[sys.argv.index("--") + 1:])
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, "tex")
ELEV = math.radians(35.0); SPAN = 3.6; PX = 288        # kare genişliği: 3,6 m = 288 px (oyunda 144 px)
os.makedirs(a.out, exist_ok=True)


def tex(name):
    d = os.path.join(TEX, name)
    f = [x for x in sorted(os.listdir(d)) if ("diff" in x.lower() or "col" in x.lower()) and x.lower().endswith((".jpg", ".png"))][0]
    im = np.asarray(Image.open(os.path.join(d, f)).convert("RGB")).astype(np.float32) / 255
    return im ** 2.2


def noise(p, f, seed, oct_=4):
    """Değer gürültüsü (ızgara, düzgün ara değer)."""
    r = np.random.RandomState(seed); out = 0; amp = 1.0; tot = 0
    for o in range(oct_):
        g = r.rand(64, 64); q = p * f * 2 ** o + r.rand(2) * 50; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t)
        c = lambda dx, dy: g[(i[..., 0] + dx) % 64, (i[..., 1] + dy) % 64]
        out = out + amp * ((c(0, 0) * (1 - t[..., 0]) + c(1, 0) * t[..., 0]) * (1 - t[..., 1]) + (c(0, 1) * (1 - t[..., 0]) + c(1, 1) * t[..., 0]) * t[..., 1]); tot += amp; amp *= 0.5
    return out / tot


def cells(p, f, seed):
    """Kırık levhalar: en yakın iki noktaya uzaklık farkı (çatlak) ve hücre numarası."""
    r = np.random.RandomState(seed); q = p * f; i = np.floor(q).astype(int); J = r.rand(64, 64, 2); V = r.rand(64, 64)
    d1 = np.full(q.shape[:-1], 9.0); d2 = d1.copy(); idv = np.zeros_like(d1)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = i + (dx, dy); o = c + J[c[..., 0] % 64, c[..., 1] % 64]; d = np.hypot(*(np.moveaxis(o - q, -1, 0))); v = V[c[..., 0] % 64, c[..., 1] % 64]
            n1 = d < d1; d2 = np.where(n1, d1, np.minimum(d2, d)); idv = np.where(n1, v, idv); d1 = np.where(n1, d, d1)
    return d2 - d1, idv


ASPH, DIRT, GRAV = tex("asphalt_04"), tex("brown_mud_rocks_01"), tex("bicolour_gravel")


def samp(T, p, m):
    h, w = T.shape[:2]; i = (p / m % 1.0 * (w, h)).astype(int); return T[i[..., 1] % h, i[..., 0] % w]


bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.cycles.transparent_max_bounces = 16; sc.render.threads_mode = "FIXED"; sc.render.threads = 3
sc.view_settings.view_transform = "Standard"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = SPAN; H = int(round(PX * 0.72)); sc.render.resolution_x = PX; sc.render.resolution_y = H
cam.location = (0, -20 * math.cos(ELEV), 20 * math.sin(ELEV)); cam.rotation_euler = (math.pi / 2 - ELEV, 0, 0)
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sc.collection.objects.link(sun); sun.data.energy = 3.6; sun.data.angle = math.radians(4); sun.data.color = (1, 0.95, 0.87)
e = math.radians(27); d = Vector((-0.5, 0.86, 0)).normalized(); sun.rotation_euler = Vector((d.x * math.cos(e), d.y * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.88, 1, 1); W.node_tree.nodes["Background"].inputs[1].default_value = 0.42
mat = bpy.data.materials.new("m"); mat.use_nodes = True; nt = mat.node_tree; N = nt.nodes; bs = N["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.95
at = N.new("ShaderNodeAttribute"); at.attribute_name = "col"; nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
al = N.new("ShaderNodeAttribute"); al.attribute_name = "alp"; nt.links.new(al.outputs["Fac"], bs.inputs["Alpha"])

frames = []
G = 720
for k in range(a.n):
    rs = np.random.RandomState(100 + k)
    R0 = (0.62, 0.74, 0.56, 0.68)[k % 4]; DEP = (0.25, 0.30, 0.22, 0.27)[k % 4]
    ax = np.linspace(-SPAN * 0.56, SPAN * 0.56, G); X, Y = np.meshgrid(ax, ax, indexing="xy"); P = np.stack([X, Y], -1)
    r = np.hypot(X, Y); th = np.arctan2(Y, X); ring = np.stack([np.cos(th), np.sin(th)], -1)
    wob = 1 + 0.30 * (noise(ring * 1.0 + 7, 1.7, 11 + k, 3) - 0.5) * 2; edge = R0 * wob                         # asfaltın koptuğu düzensiz sınır
    cr, cid = cells(P + 0.10 * (np.stack([noise(P, 3, 5 + k), noise(P, 3, 6 + k)], -1) - 0.5), 3.6, 31 + k)
    slab = (cid - 0.5) * 0.24; out = r + slab * 0.8 > edge * 1.05                                                    # hücre hücre kopan levhalar: sınır köşeli
    q = r / edge
    bowl = -DEP * np.clip(1 - (q / 1.02) ** 2, 0, 1) ** 0.75 - 0.045 * (q < 1.12)
    lift = np.clip(1.75 - q, 0, 0.75) / 0.75                                                                       # sınırdaki levhalar dışarı doğru kalkar
    tiltx, tilty = np.cos(cid * 41.0), np.sin(cid * 67.0)
    up = lift ** 1.6 * (0.035 + 0.075 * cid) + lift * 0.05 * (tiltx * (X * 3.6 % 1 - 0.5) + tilty * (Y * 3.6 % 1 - 0.5))
    crack = np.clip(cr / 0.06, 0, 1); up = up - (1 - crack) * 0.035 * np.clip(lift * 2.5, 0, 1)
    fine = (noise(P, 16, 71 + k, 4) - 0.5); clod = np.clip(noise(P, 7, 81 + k, 3) - 0.55, 0, 1) * 0.22
    Z = np.where(out, up + fine * 0.006, bowl + fine * 0.05 + clod * np.clip(q * 1.4, 0.4, 1))
    spr = noise(ring * 1.0 + 3, 5.2, 21 + k, 3); throw = np.clip(1.25 - (r - edge) / (0.35 + 1.5 * np.clip(spr - 0.3, 0, 1)), 0, 1)  # saçılan toprak: ışın ışın
    dust = throw * np.clip(noise(P, 9, 91 + k, 4) * 1.9 - 0.45, 0, 1); Z += out * dust * 0.018
    asph = samp(ASPH, P + 3, 2.0); asph = asph * 0.10 / max(1e-4, asph.mean()); dirt = samp(DIRT, P + 5, 1.7); dirt = dirt * (0.085, 0.066, 0.049) / dirt.mean((0, 1)); gr = samp(GRAV, P + 1, 1.4); gr = gr * 0.12 / gr.mean()
    depth = np.clip(-bowl / DEP, 0, 1)
    ino = dirt * (1.25 - 0.75 * depth[..., None]) ; band = np.clip(1 - np.abs(q - 0.93) / 0.12, 0, 1)[..., None]; ino = ino * (1 - 0.7 * band) + gr * 0.8 * 0.7 * band          # asfaltın altındaki mıcır tabakası
    oc = asph * (0.72 + 0.5 * cid[..., None]) * (0.35 + 0.65 * crack[..., None]); oc = oc * (1 - 0.72 * dust[..., None]) + dirt * 1.35 * 0.72 * dust[..., None]
    soot = np.clip(1.3 - r / (R0 * 2.1), 0, 1) * (0.35 + 0.65 * noise(P, 2.2, 51 + k, 4)); C = np.where(out[..., None], oc, ino) * (1 - 0.62 * np.clip(soot * 1.2, 0, 1))[..., None]
    fade = np.clip((1.95 - q + (cid - 0.5) * 0.35) / 0.35, 0, 1)                                                  # dışta yalnız kırık levha ve toprak kalır
    al_ = np.where(out, np.maximum(fade * np.clip(0.55 + lift, 0, 1), np.maximum(dust * 0.85, np.clip(soot * 0.85 - 0.18, 0, 0.6))), 1.0) * np.clip((SPAN * 0.485 - r) / 0.35, 0, 1)
    me = bpy.data.meshes.new("c"); idx = np.arange(G * G).reshape(G, G); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me.vertices.add(G * G); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4)); me.update()
    ca = me.attributes.new("col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([C, np.ones((G, G, 1))], -1).astype(np.float32).ravel())
    aa = me.attributes.new("alp", "FLOAT", "POINT"); aa.data.foreach_set("value", al_.astype(np.float32).ravel())
    me.materials.append(mat); ob = bpy.data.objects.new("c", me); sc.collection.objects.link(ob); obs = [ob]
    for j in range(46):      # kopmuş asfalt parçaları ve taşlar
        ang = rs.uniform(0, 6.283); rr = R0 * (0.35 + abs(rs.normal(0.85, 0.42))); s = rs.uniform(0.018, 0.075) * (1.35 if rr > R0 * 0.9 and rs.rand() < 0.25 else 1)
        x, y = rr * math.cos(ang), rr * math.sin(ang); iy, ix = [min(G - 1, max(0, int((v / (SPAN * 1.12) + 0.5) * G))) for v in (y, x)]
        if al_[iy, ix] < 0.25 and rs.rand() < 0.7:
            continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=(x, y, Z[iy, ix] + s * 0.3)); c = bpy.context.object; c.scale = (rs.uniform(0.8, 1.6), rs.uniform(0.7, 1.3), rs.uniform(0.35, 0.8)); c.rotation_euler = rs.uniform(-0.5, 0.5, 3) + (0, 0, rs.uniform(0, 6))
        for v in c.data.vertices:
            v.co *= rs.uniform(0.72, 1.2)
        cm = c.data.attributes.new("col", "FLOAT_COLOR", "POINT"); b = rs.uniform(0.045, 0.12); cc = (b, b * 0.97, b * 0.92, 1) if rs.rand() < 0.65 else (b * 1.1, b * 0.85, b * 0.64, 1); cm.data.foreach_set("color", np.tile(cc, len(c.data.vertices)).astype(np.float32))
        ac = c.data.attributes.new("alp", "FLOAT", "POINT"); ac.data.foreach_set("value", np.ones(len(c.data.vertices), np.float32)); c.data.materials.append(mat); obs.append(c)
    fn = os.path.join(a.out, "_c%d.png" % k); sc.render.filepath = fn; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "8"; bpy.ops.render.render(write_still=True)
    frames.append(np.asarray(Image.open(fn).convert("RGBA")))
    for o in obs:
        bpy.data.objects.remove(o)
    print("cukur", k, flush=True)
S = np.concatenate(frames, 1); S = np.concatenate([np.clip(S[..., :3] * (0.86, 0.97, 1.14), 0, 255).astype(np.uint8), S[..., 3:]], -1)      # oyunun sıcak gece rengi üstüne binecek
Image.fromarray(S).save(os.path.join(a.out, "crater.png"))
json.dump({"n": a.n, "w": PX, "h": H, "scale": PX / SPAN / 40.0, "r": [0.62, 0.74, 0.56, 0.68][: a.n]}, open(os.path.join(a.out, "crater.json"), "w"))
print("TAMAM", S.shape)
