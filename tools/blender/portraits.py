"""Ekip ekranı portreleri: gövde başına bir baş-omuz fotoğrafı (assets/ui/portraits/<gövde>.png, 256x256).
Göz hizasının biraz altından, dörtte üç önden; yandan sert sıcak ışık, arkadan soğuk kenar ışığı, dumanlı karanlık fon.
  build_humans.py --portraits --out OUT [--only hero,survivor1]  ->  OUT/raw/portraits/<gövde>.png"""
import math, os

PORTR = 256
PORTRAITS = {"hero": "hero", "survivor1": "survivor1_rifle", "survivor2": "survivor2_rifle", "survivor3": "survivor3_rifle", "civilian": "civilian_rifle"}


def _fbm(n, seed, base=3, octv=5):
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1.0; tot = 0.0
    yy, xx = np.mgrid[0:n, 0:n] / n
    for o in range(octv):
        c = base * 2 ** o; g = r.random((c + 2, c + 2))
        x = xx * c; y = yy * c; xi = x.astype(int); yi = y.astype(int); fx = x - xi; fy = y - yi
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        out += amp * ((g[yi, xi] * (1 - fx) + g[yi, xi + 1] * fx) * (1 - fy) + (g[yi + 1, xi] * (1 - fx) + g[yi + 1, xi + 1] * fx) * fy)
        tot += amp; amp *= 0.55
    return out / tot


def _light(name, kind, d, energy, col, **kw):
    li = bpy.data.lights.new(name, kind); li.energy = energy; li.color = col
    for k, v in kw.items():
        setattr(li, k, v)
    ob = bpy.data.objects.new(name, li); sc.collection.objects.link(ob)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    KEEP.add(ob)
    return ob


def run_portraits(only):
    global cam_x, cam_y, cam_z
    out = os.path.join(RAW, "portraits"); os.makedirs(out, exist_ok=True)
    old = (cam_x, cam_y, cam_z)
    az = math.radians(-45); el = math.radians(-5)
    cam_z = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))); cam_x = Vector((-math.sin(az), math.cos(az), 0)); cam_y = cam_z.cross(cam_x)
    sun.data.energy = 0.0
    _bg.inputs["Strength"].default_value = 0.10
    # anahtar: soldan sert sıcak (yanan varil); kenar: sağ arkadan soğuk; dolgu: önden çok zayıf
    _light("key", "SUN", (cam_x * -0.86 + cam_z * 0.42 + cam_y * 0.22).normalized(), 9.0, (1.0, 0.66, 0.38), angle=math.radians(3))
    _light("rim", "SUN", (cam_x * 0.75 - cam_z * 0.72 + cam_y * 0.5).normalized(), 3.0, (0.52, 0.68, 1.0), angle=math.radians(6))
    _light("fill", "SUN", (cam_x * 0.5 + cam_z * 0.9 + cam_y * 0.2).normalized(), 0.6, (0.7, 0.8, 1.0), angle=math.radians(40))
    P = {"pel.dz": -0.02, "pel.z": 12, "spine_01.x": 5, "spine_02.x": 4, "spine_03.x": 3, "spine_03.z": 6, "head.look": 1, "gaze.p": -3, "gaze.w": -6, "gaze.r": -4, "neck_01.x": 2,
         "fl.x": -0.1, "fl.y": -0.05, "fr.x": -0.1, "fr.y": 0.12, "gun.x": 0.13, "gun.y": -0.1, "gun.z": -0.40, "gun.p": 12, "gun.w": 52, "gun.r": -12,
         "rh.grip": 1, "lh.fore": 1, "rh.out": 0.4, "lh.out": 0.1}
    for i, (body, name) in enumerate(PORTRAITS.items()):
        f = os.path.join(out, body + ".png")
        if (only and body not in only) or (os.path.exists(f) and not os.environ.get("FORCE")):
            continue
        ch = make_char(name, SPECS[name])
        B = bake(ch, P, Matrix(), True, 0.0)
        hz = B.pts["head"].z                      # başın ortası karenin üst üçte birine
        for ob in B.coll.objects:
            ob.location.z -= hz - 0.205
        bpy.context.view_layer.update()
        px = PORTR / 0.49
        r = render_cells([(B, math.radians(45 - 26))], PORTR, px, ("color",), max(args.samples, 32))
        a = np.clip(r["color"][0], 0, 1).astype(np.float64)
        yy, xx = np.mgrid[0:PORTR, 0:PORTR] / PORTR
        s = _fbm(PORTR, 5 + i); s2 = _fbm(PORTR, 50 + i, 2, 4)
        glow = np.exp(-((xx + 0.05) ** 2 / 0.22 + (yy - 0.55) ** 2 / 0.35))
        bg = (0.045 + 0.085 * np.clip(s * 1.7 - 0.45, 0, 1))[..., None] * np.array([0.92, 0.97, 1.0]) + (glow * (0.10 + 0.30 * np.clip(s2 * 1.8 - 0.5, 0, 1)))[..., None] * np.array([1.0, 0.56, 0.26])
        al = a[..., 3:4]
        c = a[..., :3] * al + bg * (1 - al)
        # öne geçen ince duman, köşe kararması, hafif tane
        c = c * (1 - 0.10 * s2[..., None]) + 0.05 * np.clip(s2 * 1.6 - 0.5, 0, 1)[..., None] * np.array([1.0, 0.75, 0.5]) * (yy[..., None] * 0.8 + 0.2)
        c = 1.32 * c ** 0.94 * np.array([1.04, 1.0, 0.95])
        c *= (1 - 0.55 * np.clip(((xx - 0.5) ** 2 + (yy - 0.48) ** 2) * 2.0, 0, 1))[..., None]
        c += np.random.default_rng(i).normal(0, 0.008, (PORTR, PORTR, 1))
        o = np.dstack([np.clip(c, 0, 1), np.ones((PORTR, PORTR))]).astype(np.float32)
        im = bpy.data.images.new("p", PORTR, PORTR, alpha=True)
        im.pixels.foreach_set(np.ascontiguousarray(o[::-1]).ravel())
        im.filepath_raw = f; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
        free(B)
        print("CHAR portre", body, flush=True)
    cam_x, cam_y, cam_z = old
