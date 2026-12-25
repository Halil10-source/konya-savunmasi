"""Son Tren: Haydarpaşa — yola konan tuzaklar: 200 litrelik yakıt varilinin beş, tanksavar mayınının üç ayrı hâli.

Yüzeyi (boya, soyulma, pas akıntısı, şablon yazı, çamur) silindir açınımında numpy ile boyanır; gövde kasnaklı torna
ağı, üstüne ezikler vurulur. Sahneyle aynı açı ve gündüz ışığı; gölgesi ve dibindeki yağ lekesi saydam zeminde kalır.
Çıktı: <out>/props.png + props.json (çerçeveler, çapa, ölçek)

Kullanım: python build_props.py --out assets/props [--scale 3] [--samples 64] [--only 0,m1]
"""
import sys, os, argparse, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")
from common import *
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True); ap.add_argument("--scale", type=float, default=3.0); ap.add_argument("--samples", type=int, default=64); ap.add_argument("--only", default=""); ap.add_argument("--tmp", default="")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
TMP = args.tmp or os.path.join(args.out, "_props"); os.makedirs(TMP, exist_ok=True); os.makedirs(args.out, exist_ok=True)
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
R0, HT = 0.29, 0.88
W, H = 1840, 1000          # açınım: 1 px ~ 1 mm; v 0..0.88 gövde, üstü kapak (0.12)


def tex(name, m, w=W, h=H, off=(0, 0)):
    d = os.path.join(TEX, name); f = [x for x in sorted(os.listdir(d)) if ("diff" in x.lower() or "col" in x.lower()) and x.lower().endswith((".jpg", ".png"))][0]
    a = np.asarray(Image.open(os.path.join(d, f)).convert("RGB")).astype(np.float32) / 255; a = a ** 2.2; s = a.shape[0] / (m * 1000.0)
    y, x = np.mgrid[0:h, 0:w]; return a[((y + off[1]) * s).astype(int) % a.shape[0], ((x + off[0]) * s).astype(int) % a.shape[1]]


def nz(sx, sy, seed, octv=4, w=W, h=H):
    """0..1 gürültü; x yönünde kesintisiz sarar. sx, sy: benek boyu (mm)."""
    r = np.random.RandomState(seed); o = np.zeros((h, w), np.float32); t = 0; a = 1.0
    for k in range(octv):
        nx, ny = max(2, int(round(w / sx * 2 ** k))), max(2, int(round(h / sy * 2 ** k)) + 2)
        nx, ny = min(nx, w), min(ny, h); g = r.rand(ny, nx).astype(np.float32); g = np.concatenate([g[:, -2:], g, g[:, :3]], 1)
        yy = np.linspace(0, ny - 1.001, h); xx = 2 + np.arange(w) / w * nx
        o += a * ndi.map_coordinates(g, np.meshgrid(yy, xx, indexing="ij"), order=1); t += a; a *= 0.55
    return o / t


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def stencil(txt, size, font="Oswald.ttf"):
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); f = ImageFont.truetype(os.path.join(TEX, "fonts", font), size)
    return im, d, f


def skin(k, seed, paint, band, wear, word, stain):
    """Açınım dokusu: renk, pürüz, kabartı. v: 0 dip, H üst."""
    v = np.arange(H)[:, None] / 1000.0; u = np.arange(W)[None, :]
    rust = tex("rusty_metal_03", 0.9, off=(seed * 173, seed * 91)); rust2 = tex("rusty_metal_02", 0.7, off=(seed * 57, seed * 31)) if os.path.isdir(os.path.join(TEX, "rusty_metal_02")) else rust
    n1, n2, n3 = nz(260, 260, seed + 1, 5), nz(60, 60, seed + 2, 4), nz(9, 9, seed + 3, 2)
    ribs = sum(np.exp(-((v - c) / 0.012) ** 2) for c in (0.295, 0.585)) + np.exp(-((v - 0.87) / 0.012) ** 2) + np.exp(-((v - 0.012) / 0.014) ** 2)
    # boya: güneşte solmuş, lekeli
    col = np.array(paint, np.float32)[None, None] * (0.62 + 0.75 * n1[..., None]) * (0.9 + 0.2 * n3[..., None]); g = col.mean(-1, keepdims=True); sun = 0.06 + 0.24 * ss(0.45, 0.8, nz(700, 500, seed + 4, 3))[..., None]
    col = col * (1 - sun) + (g * 0.9 + np.array([0.060, 0.030, 0.018])) * sun
    if band is not None:
        bm = ((v > 0.60) & (v < 0.80)).astype(np.float32)[..., None] * (0.92 - 0.35 * ss(0.45, 0.7, n2))[..., None]; col = col * (1 - bm) + np.array(band, np.float32) * (0.7 + 0.5 * n1[..., None]) * bm
    # şablon yazı ve ateş levhası (iki yerde: kamera hangi yandan bakarsa)
    im, d, f = stencil(word, 150)
    for x0 in (180, 1100):
        d.text((x0, H - 560), word, font=f, fill=255)
    m = np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float32) / 255; m = ndi.shift(m, (0, 0)) * (1 - ss(0.46, 0.6, n2) * 0.8); m[:, ::46] *= 0.35
    col = col * (1 - m[..., None] * 0.85) + np.array([0.5, 0.47, 0.40]) * m[..., None] * 0.85
    lb = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lb)
    for cx in (760, 1680):
        cy, s = H - 185, 82; d.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)], fill=(196, 42, 24, 255), outline=(235, 225, 205, 255)); d.line([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy), (cx, cy - s)], fill=(232, 222, 205, 255), width=6)
        d.polygon([(cx - 24, cy + 30), (cx - 30, cy + 4), (cx - 14, cy - 12), (cx - 10, cy - 40), (cx + 8, cy - 18), (cx + 14, cy - 26), (cx + 27, cy + 2), (cx + 22, cy + 30)], fill=(16, 14, 12, 255)); d.rectangle([cx - 28, cy + 36, cx + 28, cy + 41], fill=(16, 14, 12, 255))
    L = np.asarray(lb.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float32) / 255; lm = L[..., 3:] * (0.95 - 0.95 * ss(0.50, 0.58, nz(45, 60, seed + 5, 4)))[..., None]
    col = col * (1 - lm) + (L[..., :3] ** 2.2) * (0.55 + 0.5 * n1[..., None]) * lm
    # soyulma: kasnaklarda, dipte ve eziklerde çok; kenarı kalkık
    chip = 0.55 * n1 + 0.33 * n2 + 0.12 * n3 + 0.16 * ribs + 0.10 * np.exp(-v / 0.09) + 0.08 * ss(0.8, 0.9, v)
    th = np.quantile(chip, 1 - wear); cm = ss(th, th + 0.018, chip); halo = ss(th - 0.05, th + 0.01, chip)
    # pas akıntısı: soyuklardan aşağı süzülür
    src = cm * (nz(16, 16, seed + 6, 2) > 0.56); run = np.zeros((H, W), np.float32); acc = np.zeros(W, np.float32); wob = nz(30, 160, seed + 7, 2)
    for y in range(H - 1, -1, -1):
        acc = np.maximum(acc * (0.9945 - 0.004 * wob[y]), src[y]); run[y] = acc
    run = ndi.gaussian_filter1d(run, 2.2, axis=1, mode="wrap") * (0.35 + 0.9 * nz(10, 300, seed + 8, 3)) * (1 - cm); run = np.clip(run, 0, 1)
    rc = (rust * np.array([0.62, 0.40, 0.33]) + rust2 * 0.16) * (0.55 + 0.7 * n2[..., None])
    col = col * (1 - (halo * 0.45)[..., None]) + np.array([0.13, 0.05, 0.022]) * (halo * 0.45)[..., None]
    col = col * (1 - (run * 0.72)[..., None]) + np.array([0.17, 0.062, 0.022]) * (run * 0.72)[..., None]
    col = col * (1 - cm[..., None]) + rc * cm[..., None]
    # yakıt sızıntısı: üstten inen koyu ıslak izler
    r = np.random.RandomState(seed + 9); oil = np.zeros((H, W), np.float32)
    for _ in range(stain):
        x0 = r.randint(W); ln = r.uniform(0.25, 0.8) * H; wd = r.uniform(7, 30); yy = np.arange(H); cx = x0 + 9 * np.sin(yy / r.uniform(60, 140) + r.rand() * 6) + 14 * (nz(200, 90, seed + 60 + _, 3)[:, 0] - 0.5); t = np.clip((H - 125 - yy) / ln, 0, 1)
        w_ = wd * (1 - 0.6 * t); dx = np.abs((u - cx[:, None] + W / 2) % W - W / 2); oil = np.maximum(oil, np.clip(1.4 - dx / w_[:, None], 0, 1) * ((yy < H - 118) & (t < 1))[:, None])
    oil = ss(0.25, 1.0, ndi.gaussian_filter(oil, 3) * (0.35 + 1.0 * nz(18, 220, seed + 12, 3))); col = col * (1 - 0.62 * oil[..., None])
    # dipte sıçramış çamur, üstte toz ve is
    dirt = tex("brown_mud_rocks_01", 1.2); md = ss(0.30, 0.0, v + (n2 - 0.5) * 0.28) * 0.85; col = col * (1 - md[..., None]) + dirt * 0.62 * md[..., None]
    soot = ss(0.55, 0.75, nz(420, 300, seed + 11, 4)) * 0.45; col *= (1 - soot)[..., None]
    rough = 0.42 + 0.2 * n2 + 0.38 * cm + 0.3 * md + 0.15 * run; rough = np.clip(rough * (1 - 0.6 * oil), 0.12, 1)
    hgt = 0.5 + (1 - cm) * 0.22 + 0.10 * halo * (1 - cm) + rust.mean(-1) * cm * 0.5 + md * n3 * 0.3
    o = []
    for nm, a in (("c", np.clip(col, 0, 1)), ("r", rough), ("h", np.clip(hgt * 0.6, 0, 1))):
        if a.ndim == 2:
            a = np.repeat(a[..., None], 3, -1)
        p = os.path.join(TMP, "s%d_%s.png" % (k, nm)); im = (np.clip(a, 0, 1) ** (1 / 2.2) if nm == "c" else a) * 255; Image.fromarray(im.round().astype(np.uint8)[::-1]).save(p); o.append(p)
    return o


def lid_skin(k, seed, paint, wear):
    """Kapak: yağmur suyunun biriktiği pas gölü, soyulmuş boya, dökülmüş yakıt."""
    n = 600; y, x = np.mgrid[0:n, 0:n] / n * 2 - 1; d = np.hypot(x, y); q = lambda s, sd, o=4: nz(s, s, seed + sd, o, n, n)
    rust = tex("rusty_metal_03", 0.9, n, n, (seed * 37, seed * 11)); a, b, c = q(170, 71, 5), q(40, 72), q(7, 73, 2)
    col = np.array(paint)[None, None] * (0.6 + 0.7 * a[..., None]); f = 0.6 * a + 0.3 * b + 0.1 * c + 0.13 * ss(0.8, 0.98, d) + 0.10 * ss(0.1, 0.5, np.hypot(x + .3, y - .2) < .55); th = np.quantile(f, 1 - min(0.9, wear + 0.22)); m = ss(th, th + 0.03, f)
    col = col * (1 - m[..., None]) + rust * np.array([0.60, 0.38, 0.31]) * (0.55 + 0.7 * b[..., None]) * m[..., None]; w = ss(0.5, 0.62, q(260, 74, 3)) * ss(1.0, 0.8, d); col = col * (1 - 0.6 * w[..., None]); o = []
    for nm, v in (("lc", np.clip(col, 0, 1) ** (1 / 2.2)), ("lr", np.repeat(np.clip(0.5 + 0.35 * m - 0.42 * w, 0.1, 1)[..., None], 3, -1)), ("lh", np.repeat((0.5 + 0.2 * (1 - m) + 0.2 * rust.mean(-1) * m)[..., None], 3, -1))):
        p = os.path.join(TMP, "s%d_%s.png" % (k, nm)); Image.fromarray((v * 255).round().clip(0, 255).astype(np.uint8)[::-1]).save(p); o.append(p)
    return o


def surf(name, maps, metal=0.12):
    mt = MB(name); cor = mt.node("ShaderNodeTexCoord").outputs["UV"]; im = []
    for i, p in enumerate(maps):
        t = mt.node("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.image.colorspace_settings.name = "sRGB" if i == 0 else "Non-Color"; mt.link(cor, t.inputs[0]); im.append(t.outputs[0])
    mt.set("Base Color", im[0]); mt.set("Roughness", im[1]); mt.set("Metallic", metal); mt.bump(im[2], 0.8, 0.004); return mt.mat


def drum(k, seed, maps, lmaps, dents, squash=0.0):
    prof = [(0.000, .272), (0.0, .286), (0.006, .294), (0.016, .294), (0.024, .286), (0.05, .2865)]
    prof += [(z, .2865) for z in np.linspace(0.06, 0.27, 16)] + [(.28, .289), (.288, .297), (.302, .297), (.31, .289)] + [(z, .2865) for z in np.linspace(.32, .56, 18)] + [(.57, .289), (.578, .297), (.592, .297), (.60, .289)]
    prof += [(z, .2865) for z in np.linspace(.61, .84, 17)] + [(.852, .286), (.862, .294), (.874, .2945), (.88, .290), (.878, .284), (.866, .281), (.862, .27)] + [(.862, r) for r in np.linspace(.25, 0.004, 10)]
    n = 128; A_ = np.linspace(0, 2 * np.pi, n + 1); P = np.array(prof)
    z = np.repeat(P[:, :1], n + 1, 1); r = np.repeat(P[:, 1:], n + 1, 1); a = np.repeat(A_[None], len(P), 0)
    for az, zz, ra, rz, dp in dents:      # ezik: içeri göçük, çevresi hafif kabarık
        da = (a - az + np.pi) % (2 * np.pi) - np.pi; q = np.sqrt((da * R0 / ra) ** 2 + ((z - zz) / rz) ** 2); w = np.where(P[:, 1:] > .26, 1.0, 0.0)
        r -= w * dp * (np.exp(-(q * 1.25) ** 2.4) - 0.16 * np.exp(-((q - 1.25) / 0.3) ** 2))
    x, y = r * np.cos(a), r * np.sin(a) * (1 - squash); lid = np.arange(len(P)) >= len(P) - 11; z = z + np.where(lid[:, None], 0.012 * np.cos(r / .28 * 1.5) - 0.012 + 0.004 * np.sin(5 * a + seed) * (r / .28), 0)
    vs = np.stack([x, y, z], -1).reshape(-1, 3); idx = np.arange(len(vs)).reshape(len(P), n + 1); f = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("drum%d" % k); me.from_pydata(vs.tolist(), [], f.tolist()); me.update()
    uv = me.uv_layers.new(name="u"); U = np.repeat((A_ / (2 * np.pi))[None], len(P), 0); V = z / 1.0; U = np.where(lid[:, None], 0.5 + x / 0.58, U); V = np.where(lid[:, None], 0.5 + y / 0.58, V)
    li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); uv.data.foreach_set("uv", np.stack([U.ravel()[li], V.ravel()[li]], -1).ravel())
    me.materials.append(surf("drum%d" % k, maps)); me.materials.append(surf("lid%d" % k, lmaps)); nl = (len(P) - 11) * n
    for p in me.polygons:
        p.use_smooth = True; p.material_index = 1 if p.index >= nl else 0
    o = bpy.data.objects.new("drum%d" % k, me); sc.collection.objects.link(o); out = [o]
    for bx_, by_, br in ((0.185, 0.0, 0.034), (-0.18, 0.03, 0.021)):      # doldurma ve hava tapaları
        bpy.ops.mesh.primitive_cylinder_add(radius=br, depth=0.018, vertices=20, location=(bx_, by_, 0.869)); c = bpy.context.object; c.parent = o; c.data.materials.append(mat_simple("bung%d%d" % (k, len(out)), (0.10, 0.07, 0.05), 0.5, metal=0.5, noise_amt=0.4, nscale=40)); out.append(c)
    return out


def contact(rad):
    """Temas gölgesi: varilin dibinde yumuşak koyuluk."""
    n = 256; y, x = np.mgrid[0:n, 0:n] / n * 2 - 1; d = np.hypot(x, y); p = os.path.join(TMP, "ao.png"); Image.fromarray((ss(1.0, 0.45, d) ** 1.5 * 0.72 * 255).astype(np.uint8)).save(p)
    me = bpy.data.meshes.new("ao"); me.from_pydata([(-rad, -rad, .0005), (rad, -rad, .0005), (rad, rad, .0005), (-rad, rad, .0005)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="u")
    for i, q in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = q
    mt = MB("ao"); t = mt.node("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.image.colorspace_settings.name = "Non-Color"; mt.link(mt.node("ShaderNodeTexCoord").outputs["UV"], t.inputs[0])
    mt.set("Base Color", (0, 0, 0)); mt.set("Roughness", 1.0); mt.set("Specular IOR Level", 0.0); mt.set("Alpha", t.outputs[0]); me.materials.append(mt.mat); o = bpy.data.objects.new("ao", me); sc.collection.objects.link(o); return o


def puddle(k, seed, rad, off):
    """Dibine sızmış yakıt/yağ: yapışkan koyu leke, ortası ıslak parlar; kenarı girintili, saydam."""
    r = np.random.RandomState(seed); n = 512; y, x = np.mgrid[0:n, 0:n] / n * 2 - 1; f = nz(120, 120, seed + 20, 5, n, n); f2 = nz(24, 24, seed + 21, 3, n, n)
    a = ss(0.62, 0.36, np.hypot(x, y) + (f - 0.5) * 0.9) * (0.75 + 0.25 * f2); w = ss(0.55, 0.8, a) * ss(0.42, 0.55, f)
    p1, p2 = os.path.join(TMP, "p%d_a.png" % k), os.path.join(TMP, "p%d_w.png" % k); Image.fromarray((a * 255).astype(np.uint8)).save(p1); Image.fromarray((w * 255).astype(np.uint8)).save(p2)
    me = bpy.data.meshes.new("pud"); me.from_pydata([(-rad, -rad, .001), (rad, -rad, .001), (rad, rad, .001), (-rad, rad, .001)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="u")
    for i, q in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = q
    mt = MB("pud%d" % k); cor = mt.node("ShaderNodeTexCoord").outputs["UV"]; T = []
    for p in (p1, p2):
        t = mt.node("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.image.colorspace_settings.name = "Non-Color"; mt.link(cor, t.inputs[0]); T.append(t.outputs[0])
    mt.set("Base Color", (0.012, 0.010, 0.009)); mt.set("Roughness", mt.math("SUBTRACT", 0.85, mt.math("MULTIPLY", T[1], 0.72))); mt.set("Alpha", mt.math("MULTIPLY", T[0], 0.86)); me.materials.append(mt.mat)
    o = bpy.data.objects.new("pud", me); sc.collection.objects.link(o); o.location = off; return o


def jerry(x, y, rz, col, seed):
    """Yanında duran bidon: preslenmiş yanlar, üç kulp, yan ağız."""
    mt = MB("jer%d" % seed); v = mt.node("ShaderNodeTexCoord").outputs["Object"]; n = mt.noise(v, 9.0, 6); c = mt.ramp(n, [(0.42, tuple(q * 0.7 for q in col)), (0.56, col), (0.60, (0.16, 0.07, 0.035)), (0.75, (0.09, 0.045, 0.028))]); mt.set("Base Color", c); mt.set("Roughness", 0.62); mt.bump(n, 0.4, 0.004)
    out = []; piv = bpy.data.objects.new("jp", None); sc.collection.objects.link(piv); piv.location = (x, y, 0); piv.rotation_euler = (0, 0, rz)

    def bx(sx, sy, sz, lx, ly, lz, bev):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new("j"); [setattr(q, "co", Vector((q.co.x * sx, q.co.y * sy, q.co.z * sz))) for q in bm.verts]; bm.to_mesh(me); bm.free(); me.materials.append(mt.mat)
        o = bpy.data.objects.new("j", me); sc.collection.objects.link(o); o.location = (lx, ly, lz); o.parent = piv; md = o.modifiers.new("b", "BEVEL"); md.width = bev; md.segments = 3; out.append(o)
        for p in me.polygons:
            p.use_smooth = True
    bx(.165, .345, .42, 0, 0, .215, .03); bx(.172, .22, .28, 0, 0, .21, .012); bx(.03, .16, .022, 0, .03, .465, .008); bx(.03, .16, .022, .05, .03, .455, .008); bx(.03, .16, .022, -.05, .03, .455, .008); bx(.05, .03, .06, 0, .1, .435, .008); bx(.05, .03, .06, 0, -.045, .435, .008); bx(.055, .06, .05, 0, -.13, .435, .012)
    return out + [piv]


#        boya                 kuşak               yıpranma yazı      sızıntı ezikler (açı, z, en, boy, derinlik)                          leke  bidon
KINDS = [
    ((0.40, 0.045, 0.028), None, 0.30, "BENZİN", 3, [(0.7, .44, .16, .13, .035), (3.9, .7, .2, .1, .03)], (0.52, 0.12, -0.05), None),
    ((0.36, 0.060, 0.030), (0.46, 0.43, 0.36), 0.36, "BENZİN", 5, [(5.6, .2, .2, .14, .05), (1.2, .74, .13, .1, .03), (2.6, .45, .1, .1, .02)], (0.66, -0.06, 0.12), None),
    ((0.33, 0.030, 0.022), None, 0.55, "YANICI", 2, [(0.3, .72, .24, .14, .055), (4.4, .43, .13, .12, .035)], (0.5, 0.0, 0.1), None),
    ((0.40, 0.085, 0.020), None, 0.33, "MAZOT", 6, [(5.2, .44, .18, .12, .04), (0.9, .16, .16, .1, .03)], (0.7, 0.1, 0.08), (0.42, 0.10, 0.5, (0.12, 0.14, 0.07))),
    ((0.38, 0.050, 0.032), (0.40, 0.30, 0.05), 0.42, "YANICI", 4, [(0.0, .30, .22, .16, .045), (5.0, .7, .15, .1, .035), (2.2, .6, .15, .1, .03)], (0.56, -0.1, 0.0), (0.10, 0.44, 1.9, (0.30, 0.05, 0.03))),
]
def lathe(prof, n, mat, warp=None):
    A_ = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.array(prof); z = np.repeat(P[:, :1], n, 1); r = np.repeat(P[:, 1:], n, 1); a = np.repeat(A_[None], len(P), 0)
    if warp is not None:
        z = z + warp(r, a, z)
    vs = np.stack([r * np.cos(a), r * np.sin(a), z], -1).reshape(-1, 3); i = np.arange(len(vs)).reshape(len(P), n); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("l"); me.from_pydata(vs.tolist(), [], f.tolist()); me.update(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("l", me); sc.collection.objects.link(o); return o


def mine(k, seed):
    """Tanksavar mayını: pres saç gövde, kaburgalı baskı tablası, taşıma kulpu; üstüne toprak ve çakıl serpilmiş, yola yarı gizlenmiş."""
    r = np.random.RandomState(seed); mt = MB("mine%d" % k); v = mt.node("ShaderNodeTexCoord").outputs["Object"]; n = mt.noise(v, 14.0, 7, 0.65); n2 = mt.noise(v, 45.0, 4)
    pc = [(0.15, 0.165, 0.08), (0.20, 0.165, 0.095), (0.13, 0.15, 0.105)][k % 3]; c = mt.ramp(n, [(0.36, tuple(q * 0.55 for q in pc)), (0.54, pc), (0.60, (0.10, 0.045, 0.02)), (0.74, (0.05, 0.026, 0.016))])
    nz_ = mt.node("ShaderNodeSeparateXYZ"); mt.link(mt.node("ShaderNodeNewGeometry").outputs["Normal"], nz_.inputs[0]); du = mt.math("MULTIPLY", mt.math("GREATER_THAN", mt.math("ADD", n2, mt.math("MULTIPLY", n, 0.6)), 0.92), mt.math("GREATER_THAN", nz_.outputs[2], 0.75))
    mt.set("Base Color", mt.mix(mt.math("MULTIPLY", du, 0.85), c, (0.19, 0.145, 0.10))); mt.set("Roughness", 0.68); mt.set("Metallic", 0.1); mt.bump(mt.math("ADD", n, mt.math("MULTIPLY", n2, 0.4)), 0.5, 0.003)
    ir = mat_simple("miron%d" % k, (0.05, 0.035, 0.028), 0.45, metal=0.5, noise_amt=0.4, nscale=60)
    ribs = lambda r_, a, z: np.where((r_ < .115) & (r_ > .045), 0.0035 * np.cos(a * 12), 0.0)
    o = [lathe([(0, .150), (.012, .160), (.045, .162), (.058, .158), (.066, .148), (.066, .140), (.060, .134), (.060, .126), (.074, .122), (.080, .114), (.081, .10), (.081, .08), (.081, .06), (.080, .046), (.074, .042), (.074, .038), (.088, .034), (.090, .026), (.090, .002)], 96, mt.mat, ribs)]
    for a in np.arange(6) * np.pi / 3 + .3:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.007, location=(np.cos(a) * .15, np.sin(a) * .15, .064), segments=10, ring_count=6); b = bpy.context.object; b.data.materials.append(ir); o.append(b)
    cu = bpy.data.curves.new("h", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .005; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    for q, p in zip(sp.bezier_points, [(.155, -.05, .03), (.205, 0, .012), (.155, .05, .03)]):
        q.co = p; q.handle_left_type = q.handle_right_type = "AUTO"
    h = bpy.data.objects.new("h", cu); sc.collection.objects.link(h); cu.materials.append(ir); h.rotation_euler = (0, 0, r.rand() * 6); o.append(h)
    n_ = 512; y, x = np.mgrid[0:n_, 0:n_] / n_ * 2 - 1; f, g = nz(130, 130, seed + 5, 5, n_, n_), nz(22, 22, seed + 6, 3, n_, n_); al = ss(0.80, 0.42, np.hypot(x, y) + (f - .5) * .8) * (0.45 + 0.75 * g); al = np.clip(al * 1.25, 0, 1)
    d = tex("brown_mud_rocks_01", 0.55, n_, n_, (seed * 40, 0)) * 0.75; p1, p2 = os.path.join(TMP, "m%d_a.png" % k), os.path.join(TMP, "m%d_c.png" % k); Image.fromarray((al * 255).astype(np.uint8)).save(p1); Image.fromarray((np.clip(d, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(p2)
    hm = np.exp(-((np.hypot(x, y) - .52) / .22) ** 2) * (0.018 + 0.03 * f); N = 80; ii = (np.linspace(0, n_ - 1, N)).astype(int); rad = .33; gx, gy = np.meshgrid(np.linspace(-rad, rad, N), np.linspace(-rad, rad, N)); vs = np.stack([gx, gy, hm[np.ix_(ii, ii)] * al[np.ix_(ii, ii)]], -1).reshape(-1, 3); id_ = np.arange(N * N).reshape(N, N)
    me = bpy.data.meshes.new("d"); me.from_pydata(vs.tolist(), [], np.stack([id_[:-1, :-1], id_[:-1, 1:], id_[1:, 1:], id_[1:, :-1]], -1).reshape(-1, 4).tolist()); uv = me.uv_layers.new(name="u"); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); U = np.stack([gx / rad * .5 + .5, .5 - gy / rad * .5], -1).reshape(-1, 2); uv.data.foreach_set("uv", U[li].ravel())
    m2 = MB("md%d" % k); cor = m2.node("ShaderNodeTexCoord").outputs["UV"]; T = []
    for i, p in enumerate((p1, p2)):
        t = m2.node("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.image.colorspace_settings.name = "Non-Color" if i == 0 else "sRGB"; m2.link(cor, t.inputs[0]); T.append(t.outputs[0])
    m2.set("Base Color", T[1]); m2.set("Roughness", 0.95); m2.set("Alpha", T[0]); me.materials.append(m2.mat); q = bpy.data.objects.new("d", me); sc.collection.objects.link(q); o.append(q)
    st = mat_simple("mst%d" % k, (0.27, 0.235, 0.20), 0.9, noise_amt=0.5, nscale=30)
    for _ in range(26):
        a, d_ = r.rand() * 6.28, r.uniform(.15, .31); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r.uniform(.006, .018), location=(np.cos(a) * d_, np.sin(a) * d_, .012 if d_ > .17 else .07)); s = bpy.context.object; s.scale = (r.uniform(.7, 1.4), 1, r.uniform(.5, .9)); s.rotation_euler = tuple(r.rand(3) * 6); s.data.materials.append(st); o.append(s)
    o[0].rotation_euler = (r.normal(0, .06), r.normal(0, .06), r.rand() * 6); return o


setup_day_light()
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
EX = 0.78
pts = [project(xx * PX, yy * PX, zz * PX) for xx in (-EX, EX) for yy in (-EX, EX) for zz in (0,)] + [project(xx, yy, 0.93 * PX) for xx in (-12, 12) for yy in (-12, 12)]
sx0, sx1 = math.floor(min(p[0] for p in pts)), math.ceil(max(p[0] for p in pts)); sy0, sy1 = math.floor(min(p[1] for p in pts)) - 2, math.ceil(max(p[1] for p in pts))
setup_camera(sx0, sy0, sx1 - sx0, sy1 - sy0, args.scale)
ims = []
for k, (paint, band, wear, word, stain, dents, pud, jer) in enumerate(KINDS):
    if args.only and str(k) not in args.only.split(","):
        continue
    maps = skin(k, 11 + k * 40, paint, band, wear, word, stain); obs = drum(k, k, maps, lid_skin(k, 11 + k * 40, paint, wear), dents, 0.02 * (k % 3)) + [contact(0.44)]
    obs[0].rotation_euler = (0.012 * (k - 2), 0.01 * (2 - k), [0.9, 2.2, 4.0, 5.3, 3.1][k]); obs.append(puddle(k, 300 + k, pud[0], (pud[1], pud[2], 0)))
    if jer:
        obs += jerry(jer[0], jer[1], jer[2], jer[3], k)
    pth = os.path.join(TMP, "b%d.png" % k); bpy.context.view_layer.update(); render(pth, args.samples); ims.append(Image.open(pth).convert("RGBA").copy())
    for o in obs:
        bpy.data.objects.remove(o)
names = ["barrel%d" % k for k in range(len(KINDS)) if not args.only or str(k) in args.only.split(",")]
for k in range(3):
    if args.only and "m%d" % k not in args.only.split(","):
        continue
    obs = mine(k, 71 + k); pth = os.path.join(TMP, "m%d.png" % k); bpy.context.view_layer.update(); render(pth, args.samples); ims.append(Image.open(pth).convert("RGBA").copy()); names.append("mine%d" % k)
    for o in obs:
        bpy.data.objects.remove(o)
X = 0; fr = {}; boxes = []
for im in ims:
    a = np.asarray(im).copy(); a[..., 3][a[..., 3] < 3] = 0; im = Image.fromarray(a); bb = im.getchannel("A").getbbox(); boxes.append((im.crop(bb), bb))
A_ = Image.new("RGBA", (sum(b[0].width + 4 for b in boxes), max(b[0].height for b in boxes) + 4))
for nm, (im, bb) in zip(names, boxes):
    A_.paste(im, (X + 2, 2)); fr[nm] = {"rect": [X + 2, 2, im.width, im.height], "anchor": [-sx0 * args.scale - bb[0], -sy0 * args.scale - bb[1]]}; X += im.width + 4
A_.save(os.path.join(args.out, "props.png")); json.dump({"scale": args.scale, "frames": fr}, open(os.path.join(args.out, "props.json"), "w")); print("BITTI", A_.size)
