"""Yol savaşının yağmacıları: motosikletliler, zırhlı araba, dresin. build_humans.py --raiders ile, onun ad alanında çalışır
(aynı ışık, aynı kamera, aynı kare pişirme: sheets.py). Araç ile üstündekiler tek kare olarak çekilir.

Araç ekseni metre: x ileri (trene doğru), y sağ yan, z yukarı. Oyunda araç ekranın soluna gider: baktığı yön = 180° + sapma.
Çıktı OUT/raw/veh_<ad>.npz; tools/pack_raiders.py bunları assets/scenes/ride/raiders.* olarak paketler."""
import types

os.environ["SONTREN_ROT"] = "-45"
_src = open(os.path.join(_here, "common.py")).read().replace("bpy.ops.wm.read_factory_settings(use_empty=True)", "")
_cm = types.ModuleType("common"); _cm.__file__ = os.path.join(_here, "common.py"); sys.modules["common"] = _cm
exec(compile(_src, "common.py", "exec"), _cm.__dict__)
# ortak dosya çekim ayarlarını değiştirir: karakterlerinkine geri dön
sc.view_settings.look = "AgX - Medium High Contrast"; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 12
import geo as GE, carkit as CK2, campkit as KP, ruinkit as RK
from geo import Geo, mat_worn, mat_flat

SPECS["raid_driver"] = {"gender": 1, "muscle": 0.6, "weight": 0.45, "height": 0.52, "skin": SK_OLIVE, "shirt": ("fabric_leather_02", (0.052, 0.045, 0.040)), "jacket": True, "sleeve": "long",
                        "pants": ("denim_fabric", (0.10, 0.11, 0.14)), "boots": (0.035, 0.03, 0.027), "boot_top": 0.3, "gloves": (0.05, 0.042, 0.035), "kneepads": (0.05, 0.05, 0.05),
                        "helmet": (0.075, 0.07, 0.065), "scarf": ("jersey_melange", (0.30, 0.10, 0.07)), "beard": (0.05, 0.04, 0.03), "soot": 0.7, "seed": 601}
SPECS["raid_smg"] = {"gender": 1, "muscle": 0.7, "weight": 0.5, "height": 0.56, "skin": SK_MED, "shirt": ("caban", (0.13, 0.115, 0.08)), "jacket": True, "sleeve": "roll",
                     "pants": ("ribbed_corduroy", (0.12, 0.10, 0.075)), "boots": (0.07, 0.05, 0.035), "boot_top": 0.26, "gloves": (0.05, 0.045, 0.04), "belt": True, "pouches": True,
                     "vest": ("fabric_leather_02", (0.06, 0.05, 0.042)), "scarf": ("jersey_melange", (0.34, 0.31, 0.24)), "hair": ((0.05, 0.04, 0.03), "short"), "beard": (0.05, 0.04, 0.03), "gun": "smg", "soot": 0.6, "seed": 612}
SPECS["raid_shot"] = dict(SPECS["raid_smg"], gun="shotgun", shirt=("cotton_jersey", (0.09, 0.10, 0.085)), pants=("denim_fabric_04", (0.12, 0.14, 0.18)), vest=("caban", (0.19, 0.09, 0.055)), sleeve="none",
                          hair=((0.16, 0.12, 0.08), "medium"), skin=SK_LIGHT, seed=623)
SPECS["raid_lmg"] = {"gender": 1, "muscle": 0.85, "weight": 0.62, "height": 0.6, "skin": SK_OLIVE, "shirt": ("rough_linen", (0.17, 0.155, 0.115)), "sleeve": "none", "pants": ("ribbed_corduroy", (0.10, 0.10, 0.075)),
                     "boots": (0.05, 0.04, 0.03), "boot_top": 0.28, "gloves": (0.05, 0.045, 0.04), "belt": True, "pouches": True, "vest": ("fabric_leather_02", (0.055, 0.045, 0.038)), "helmet": (0.10, 0.095, 0.075),
                     "beard": (0.06, 0.045, 0.03), "scarf": ("jersey_melange", (0.11, 0.105, 0.10)), "gun": "lmg", "soot": 0.8, "seed": 634}

SM = {}


def kmats():
    if SM:
        return SM
    C2 = CK2._mats()
    SM.update(C2)
    SM["rust"] = mat_worn("rd_rust", (0.075, 0.062, 0.055), ("rusty_metal_02", 1.4, (0.75, 0.55, 0.42)), 0.55, edge=0.35, streak=0.4, rough=0.75, metal=0.3)
    SM["steel"] = mat_worn("rd_steel", (0.085, 0.085, 0.088), ("rusty_metal_03", 1.6, (0.62, 0.48, 0.40)), 0.35, edge=0.6, streak=0.35, rough=0.5, metal=0.5)
    SM["plate"] = mat_worn("rd_plate", (0.115, 0.11, 0.10), ("rusty_metal_04", 1.2, (0.62, 0.44, 0.34)), 0.42, edge=0.45, streak=0.6, rough=0.66, metal=0.35)
    SM["alu"] = mat_worn("rd_alu", (0.20, 0.20, 0.20), ("rusty_metal_03", 2.0, (0.45, 0.38, 0.33)), 0.22, edge=0.4, streak=0.3, rough=0.42, metal=0.6)
    SM["red"] = mat_worn("rd_red", (0.17, 0.030, 0.020), ("rusty_metal_02", 1.6, (0.70, 0.52, 0.42)), 0.30, edge=0.55, streak=0.4, rough=0.42)
    SM["black"] = mat_worn("rd_black", (0.020, 0.020, 0.022), ("rusty_metal_02", 1.6, (0.65, 0.50, 0.42)), 0.24, edge=0.5, streak=0.4, rough=0.42)
    SM["oliv"] = mat_worn("rd_oliv", (0.085, 0.090, 0.055), ("rusty_metal_03", 1.4, (0.66, 0.50, 0.40)), 0.32, edge=0.5, streak=0.5, rough=0.62)
    SM["seat"] = mat_flat("rd_seat", (0.030, 0.026, 0.023), 0.62, var=0.4, scale=14.0)
    SM["wood"] = GE.mat_wood("rd_wood", "old_planks_02", 1.1, (0.75, 0.66, 0.56), dirt=0.5)
    SM["cable"] = mat_flat("rd_cable", (0.014, 0.014, 0.015), 0.7)
    SM["on"] = mat_flat("rd_on", (1.0, 0.86, 0.62), 0.3, emit=5.0)
    SM["canvas"] = GE.mat_cloth("rd_canvas", (0.17, 0.15, 0.10), dirt=0.7)
    return SM


def ring(g, c, ax, R, r, n=36, m_=10):
    """Simit: lastik, jant."""
    F = GE.frame(ax); V, Fc = [], []
    for i in range(n):
        a = 2 * PI_ * i / n
        for j in range(m_):
            b = 2 * PI_ * j / m_
            q = Vector(((R + r[0] * math.cos(b)) * math.cos(a), (R + r[0] * math.cos(b)) * math.sin(a), r[1] * math.sin(b)))
            V.append(Vector(c) + F @ q)
    for i in range(n):
        for j in range(m_):
            Fc.append((i * m_ + j, ((i + 1) % n) * m_ + j, ((i + 1) % n) * m_ + (j + 1) % m_, i * m_ + (j + 1) % m_))
    g.add(V, Fc)


PI_ = math.pi


def moto(paint, seed=1, bags=True):
    """1970'lerden kalma, parça parça toplanmış arazi motosikleti: çıplak şase, tek silindir, sarılı egzoz, kasalar, siper levhası."""
    M = kmats(); rs = random.Random(seed); g = Geo("moto", M["black"], bevel=0.004)
    WF, WR, R = 0.74, -0.70, 0.325
    for (x, w, kn) in ((WF, 0.047, 0.9), (WR, 0.060, 1.0)):
        g.use(M["rubber"]); ring(g, (x, 0, R), (0, 1, 0), R - 0.052, (0.052, w), 44, 12)
        for i in range(34):            # dişler
            a = 2 * PI_ * i / 34
            for s in (-1, 1):
                p = Vector((x + math.cos(a + s * 0.05) * (R - 0.001), s * w * 0.46, R + math.sin(a + s * 0.05) * (R - 0.001)))
                g.box(p.x, p.y, p.z, 0.020, w * 0.62, 0.028, Matrix.Rotation(-a, 3, "Y"))
        g.use(M["alu"]); ring(g, (x, 0, R), (0, 1, 0), R - 0.105, (0.014, w * 0.62), 40, 8)
        g.lathe((x, -0.055, R), (0, 1, 0), [(0, 0.001), (0.0, 0.055), (0.02, 0.075), (0.09, 0.075), (0.11, 0.05), (0.11, 0.001)], 20)
        g.use(M["steel"])
        for i in range(64):            # sık, ince teller: dönerken tek tek seçilmez
            a = 2 * PI_ * i / 64; s = 1 if i % 2 else -1
            g.cyl((x + 0.065 * math.cos(a + 0.5 * s), s * 0.045, R + 0.065 * math.sin(a + 0.5 * s)), (x + (R - 0.115) * math.cos(a), 0, R + (R - 0.115) * math.sin(a)), 0.0014, n=4, cap=False)
        g.lathe((x, 0.072, R), (0, 1, 0), [(0, 0.055), (0, 0.105), (0.005, 0.105), (0.005, 0.055)], 24, close=False)
    # ön çatal, gidon
    hx, hz = 0.43, 1.00
    for s in (-1, 1):
        g.use(M["steel"]).cyl((WF, s * 0.095, R), (hx + 0.13, s * 0.095, 0.72), 0.021, n=12); g.use(M["black"]).cyl((hx + 0.14, s * 0.095, 0.70), (hx - 0.01, s * 0.095, hz), 0.026, n=12)
        g.use(M["rubber"]).cyl((hx + 0.19, s * 0.095, 0.60), (hx + 0.13, s * 0.095, 0.73), 0.031, n=12)
        g.use(M["steel"]).tube([(hx - 0.02, s * 0.05, hz + 0.03), (hx, s * 0.18, hz + 0.10), (hx - 0.08, s * 0.34, hz + 0.115), (hx - 0.14, s * 0.43, hz + 0.10)], 0.012, 8)
        g.use(M["rubber"]).cyl((hx - 0.085, s * 0.345, hz + 0.115), (hx - 0.145, s * 0.44, hz + 0.10), 0.019, n=10)
        g.use(M["steel"]).tube([(hx - 0.06, s * 0.31, hz + 0.115), (hx + 0.02, s * 0.36, hz + 0.11), (hx - 0.02, s * 0.44, hz + 0.10)], 0.006, 6)
        g.tube([(hx + 0.02, s * 0.16, hz + 0.10), (hx + 0.05, s * 0.26, hz + 0.26)], 0.006, 6); g.use(M["black"]).ball((hx + 0.05, s * 0.27, hz + 0.29), 0.055, 12, 8, (0.35, 1.0, 0.8))
    g.use(M["black"]).box(hx - 0.0, 0, hz - 0.02, 0.09, 0.24, 0.035, Matrix.Rotation(0.45, 3, "Y")); g.box(hx + 0.10, 0, 0.77, 0.09, 0.24, 0.03, Matrix.Rotation(0.45, 3, "Y"))
    # far: tel kafesli
    g.use(M["black"]).lathe((hx + 0.09, 0, hz - 0.10), (1, 0, -0.06), [(-0.06, 0.03), (-0.02, 0.075), (0.05, 0.092), (0.075, 0.094)], 24, close=False); g.use(M["on"]).lathe((hx + 0.16, 0, hz - 0.105), (1, 0, -0.06), [(0, 0.085), (0.012, 0.05), (0.016, 0.001)], 24, close=False)
    g.use(M["steel"])
    for q in (-0.045, 0, 0.045):
        g.tube([(hx + 0.165, q, hz - 0.20), (hx + 0.20, q, hz - 0.105), (hx + 0.165, q, hz - 0.01)], 0.004, 5); g.tube([(hx + 0.165, -0.09, hz - 0.105 + q), (hx + 0.20, 0, hz - 0.105 + q), (hx + 0.165, 0.09, hz - 0.105 + q)], 0.004, 5)
    # çamurluklar
    for (cx, a0, a1, w, rr, mt) in ((WF, 0.75, 2.45, 0.065, R + 0.055, paint), (WR, 0.85, 2.75, 0.085, R + 0.06, paint)):
        n = 14; g.use(mt)
        V = []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            for q, dz in ((-1, -0.022), (-0.55, 0.004), (0, 0.012), (0.55, 0.004), (1, -0.022)):
                V.append((cx + (rr + dz) * math.cos(a), q * w, R + (rr + dz) * math.sin(a)))
        g.add(V, [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(n) for j in range(4)])
    # şase
    g.use(M["black"])
    for s in (-1, 1):
        g.tube([(hx - 0.03, s * 0.02, hz - 0.03), (0.34, s * 0.09, 0.62), (0.20, s * 0.13, 0.30), (-0.22, s * 0.13, 0.28), (-0.36, s * 0.12, 0.45), (-0.30, s * 0.11, 0.74)], 0.017, 8)
        g.tube([(hx - 0.04, s * 0.02, hz - 0.02), (0.10, s * 0.07, 0.86), (-0.32, s * 0.11, 0.76), (-0.92, s * 0.12, 0.80)], 0.016, 8)
        g.tube([(-0.30, s * 0.12, 0.42), (-0.50, s * 0.12, 0.36), (WR, s * 0.105, R)], 0.020, 8)
        g.use(M["steel"]).cyl((-0.56, s * 0.135, 0.42), (-0.47, s * 0.135, 0.77), 0.014, n=10)
        for i in range(8):             # yay
            t = i / 7.0; g.use(M["steel"]); ring(g, (-0.555 + 0.075 * t, s * 0.135, 0.45 + 0.27 * t), (0.25, 0, 1), 0.027, (0.006, 0.006), 14, 5)
        g.use(M["black"]).box(-0.02, s * 0.20, 0.30, 0.10, 0.12, 0.022); g.box(-0.55, s * 0.20, 0.42, 0.08, 0.11, 0.02)
    # motor: karter, silindir kanatları, kapak, karbüratör
    g.use(M["alu"]).box(0.0, 0, 0.42, 0.40, 0.24, 0.22); g.lathe((-0.03, -0.17, 0.40), (0, 1, 0), [(0, 0.02), (0.012, 0.115), (0.33, 0.115), (0.342, 0.02)], 26); g.lathe((0.14, -0.15, 0.41), (0, 1, 0), [(0, 0.02), (0.01, 0.085), (0.29, 0.085), (0.30, 0.02)], 22)
    for i in range(8):
        q = Matrix.Rotation(-0.16, 3, "Y"); g.box(0.075 + i * 0.0055, 0, 0.55 + i * 0.027, 0.19 - 0.004 * i, 0.20, 0.010, q)
    g.box(0.095, 0, 0.66, 0.10, 0.12, 0.24, Matrix.Rotation(-0.16, 3, "Y")); g.use(M["black"]).cyl((0.03, 0.0, 0.62), (-0.14, 0.02, 0.63), 0.034, n=14); g.use(M["canvas"]).ball((-0.20, 0.02, 0.64), 0.065, 12, 8)
    # egzoz: ısı bandı sarılı, yukarı kalkık susturucu
    pts = [(0.17, 0.06, 0.70), (0.30, 0.10, 0.60), (0.27, 0.17, 0.38), (0.05, 0.19, 0.31), (-0.28, 0.19, 0.42), (-0.50, 0.20, 0.55)]
    g.use(M["rust"]).tube(pts, 0.024, 10); g.use(M["canvas"])
    for i in range(22):
        t = i / 21.0 * 3.2; k = int(t); f = t - k; a, b = Vector(pts[k]), Vector(pts[k + 1]); c = a.lerp(b, f); ring(g, c, (b - a).normalized() + Vector((0.12, 0, 0.1)), 0.024, (0.005, 0.009), 12, 5)
    g.use(M["rust"]).lathe((-0.46, 0.205, 0.53), (-0.86, 0.02, 0.32), [(0, 0.028), (0.03, 0.052), (0.42, 0.052), (0.45, 0.030), (0.50, 0.026), (0.50, 0.018)], 18)
    # depo: damla biçimi, diz oyuğu
    n, m_ = 16, 20; V = []
    for i in range(n + 1):
        t = i / n; x = 0.36 - 0.56 * t; w = 0.150 * math.sin(PI_ * min(1.0, 0.12 + 0.95 * t)) ** 0.55 * (1 - 0.30 * max(0.0, t - 0.45) / 0.55); h = 0.105 * math.sin(PI_ * min(1, 0.10 + 0.86 * t)) ** 0.6
        zc = 0.90 - 0.06 * t
        for j in range(m_):
            a = 2 * PI_ * j / m_; V.append((x, w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), zc + h * (math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)) + (0.18 if math.sin(a) > 0 else 0))))
    F = [(i * m_ + j, i * m_ + (j + 1) % m_, (i + 1) * m_ + (j + 1) % m_, (i + 1) * m_ + j) for i in range(n) for j in range(m_)]
    g.use(paint).add(V, F + [tuple(range(m_)), tuple(reversed(range(n * m_, (n + 1) * m_)))]); g.use(M["alu"]).cyl((0.13, 0, 1.0), (0.13, 0, 1.03), 0.034, n=16)
    # sele, arka taşıyıcı
    V = []; n = 14
    for i in range(n + 1):
        t = i / n; x = -0.17 - 0.78 * t; w = 0.115 + 0.03 * math.sin(PI_ * t); z = 0.855 + 0.055 * (t > 0.48) + 0.02 * math.sin(t * 5)
        V += [(x, -w, z - 0.075), (x, -w * 0.96, z - 0.01), (x, -w * 0.55, z + 0.012), (x, w * 0.55, z + 0.012), (x, w * 0.96, z - 0.01), (x, w, z - 0.075)]
    g.use(M["seat"]).add(V, [(i * 6 + j, (i + 1) * 6 + j, (i + 1) * 6 + j + 1, i * 6 + j + 1) for i in range(n) for j in range(5)] + [tuple(range(6)), tuple(reversed(range(n * 6, n * 6 + 6)))])
    g.use(M["steel"])
    for s in (-1, 1):
        g.tube([(-0.80, s * 0.13, 0.80), (-1.06, s * 0.14, 0.86), (-1.09, s * 0.10, 0.88)], 0.010, 6)
    for i in range(4):
        g.cyl((-0.90 - i * 0.055, -0.14, 0.835 + i * 0.012), (-0.90 - i * 0.055, 0.14, 0.835 + i * 0.012), 0.007, n=6)
    g.use(M["black"]).box(-1.08, 0, 0.74, 0.02, 0.10, 0.07); g.use(M["tail"]).box(-1.095, 0, 0.75, 0.012, 0.085, 0.05)
    if bags:
        for s in (-1, 1):
            g.use(M["oliv"]).box(-0.78, s * 0.245, 0.60, 0.36, 0.15, 0.30); g.use(M["steel"])
            for q in (-0.10, 0.10):
                g.box(-0.78 + q, s * 0.245, 0.60, 0.022, 0.158, 0.31)
        g.use(M["canvas"]).cyl((-0.98, -0.24, 0.93), (-0.98, 0.24, 0.93), 0.075, n=16); g.use(M["cable"])
        for q in (-0.14, 0.14):
            ring(g, (-0.98, q, 0.93), (0, 1, 0), 0.076, (0.005, 0.010), 18, 5)
    # gidon önü siper levhası: kesilmiş yol işareti, dört cıvata
    V = [(hx + 0.13, -0.27, 1.02), (hx + 0.13, 0.25, 1.02), (hx + 0.09, 0.29, 1.24), (hx + 0.045, 0.13, 1.40), (hx + 0.045, -0.15, 1.41), (hx + 0.09, -0.30, 1.22)]
    g.use(M["plate"]).add(V + [(p[0] - 0.006, p[1], p[2]) for p in V], [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)])
    for q in ((0.16, 1.10), (-0.17, 1.10), (0.12, 1.30), (-0.12, 1.30)):
        g.use(M["alu"]).ball((hx + 0.13 - (q[1] - 1.02) * 0.22, q[0], q[1]), 0.012, 8, 5)
    g.use(M["cable"])
    for s in (-1, 1):
        g.tube([(hx - 0.06, s * 0.30, hz + 0.10), (hx + 0.10, s * 0.16, hz + 0.05), (hx + 0.02, s * 0.07, hz - 0.12), (0.2, s * 0.06, 0.80)], 0.005, 5)
    o = g.flush(); _cm.props_coll.objects.unlink(o) if o.name in _cm.props_coll.objects else None
    return [o]


def collect():
    """Model kitaplığının sahneye bıraktıklarını (ağaçlı) dünya konumunda düz ağlara indirger."""
    bpy.context.view_layer.update(); out = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(_cm.props_coll.all_objects):
        if o.type in ("MESH", "CURVE") and not o.hide_render:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); out.append(bpy.data.objects.new("v", me))
    for o in list(_cm.props_coll.all_objects):
        bpy.data.objects.remove(o)
    return out


def araba(seed=7, hood="shut", crew=True, door="shut"):
    """Zırhlı araba: pencerelere sac, önünde koç başı, tavanı kesik (nişancı oradan çıkar), üstünde torba ve bidon."""
    M = kmats(); body = bpy.data.materials.get("rd_car") or CK2.mat_paint("rd_car", (0.085, 0.080, 0.058), 0.42)
    CK2.wreck_car(0, 0, 0, body, seed=seed, burnt=False, hood=hood, door=door, z=0.10, flats=[False] * 4, holes=34)
    obs = [o for o in collect() if max(v.co.z for v in o.data.vertices) > 0.16]      # yere dökülmüş cam arabayla gitmez
    g = Geo("arm", M["plate"], bevel=0.005)
    H2, W2, BL, RF = CK2.H2, CK2.W_ / 2, CK2.BELT + 0.07, CK2.ROOF + 0.07
    CAB0, CAB1 = CK2.CAB; RX0, RX1 = CK2.RX
    rw = CK2.W_ * 0.405
    # yan saclar: her biri başka parçadan, mazgallı, kaynak ve cıvatalı
    for s in (-1, 1):
        for (x0, x1, dz, mt) in ((-1.05, -0.32, 0.0, "plate"), (-0.36, 0.42, 0.02, "rust"), (0.38, 0.78, -0.02, "steel")):
            y0, y1 = s * (W2 - 0.03), s * (rw + 0.055); zc = (BL + RF) / 2
            def pt(x, z):
                t = (z - BL) / (RF - BL); return (x, y0 + (y1 - y0) * t, z)
            slit = 0.055
            for (za, zb) in ((BL - 0.05 + dz, zc + 0.03), (zc + 0.03 + slit, RF - 0.04 + dz)):
                xx0 = x0 + (0.10 * (za - BL) if x0 < -1 else 0); q = [pt(x0, za), pt(x1 - (0.0 if x1 < 0.7 else 0.55 * (za - BL)), za), pt(x1 - (0.0 if x1 < 0.7 else 0.55 * (zb - BL)), zb), pt(x0 + (0.0 if x0 > -1 else 0.35 * (zb - BL)), zb)]
                g.use(M[mt]).add(q + [(p[0], p[1] - s * 0.008, p[2]) for p in q], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
                for (qx, qz) in ((x0 + 0.06, za + 0.03), (x1 - 0.12, za + 0.03), (x0 + 0.12, zb - 0.03), (x1 - 0.20, zb - 0.03)):
                    p = pt(qx, qz); g.use(M["alu"]).ball((p[0], p[1] + s * 0.004, p[2]), 0.013, 8, 5)
        # kapı altı levhası ve basamak
        g.use(M["rust"]).box(0.15, s * (W2 + 0.012), 0.50, 1.35, 0.012, 0.34, Matrix.Rotation(s * 0.02, 3, "X")); g.use(M["steel"]).cyl((-0.95, s * (W2 + 0.09), 0.30), (0.95, s * (W2 + 0.09), 0.30), 0.028, n=12)
        for q in (-0.7, 0.0, 0.7):
            g.cyl((q, s * (W2 - 0.05), 0.33), (q, s * (W2 + 0.09), 0.30), 0.018, n=8)
    # ön cam: baklava tel ve sac
    A_, B_ = Vector((CAB1 + 0.02, 0, BL + 0.01)), Vector((RX1 + 0.05, 0, RF - 0.03)); d = B_ - A_
    g.use(M["steel"])
    for i in range(15):
        t = -1 + 2 * i / 14.0
        g.cyl(A_ + Vector((0.02, t * W2 * 0.86, 0.01)), B_ + Vector((0.03, t * rw * 0.92, 0.0)), 0.0045, n=5)
    for i in range(6):
        p = A_ + d * (i / 5.0); w = W2 * 0.86 + (rw * 0.92 - W2 * 0.86) * i / 5.0; g.cyl(p + Vector((0.025, -w, 0.01)), p + Vector((0.025, w, 0.01)), 0.0055, n=5)
    # koç başı: kaynaklı boru ve sac kama
    X = H2 + 0.18
    g.use(M["rust"])
    for z in (0.40, 0.60, 0.80):
        g.tube([(H2 - 0.10, -W2 - 0.04, z), (X, -W2 * 0.7, z), (X + 0.10, 0, z), (X, W2 * 0.7, z), (H2 - 0.10, W2 + 0.04, z)], 0.032, 10)
    for y in (-0.55, -0.2, 0.2, 0.55):
        g.cyl((X + 0.09 - abs(y) * 0.14, y, 0.34), (X + 0.09 - abs(y) * 0.14, y, 0.90), 0.026, n=10)
    for s in (-1, 1):
        V = [(X + 0.16, 0, 0.24), (X + 0.16, 0, 0.58), (H2 - 0.02, s * (W2 + 0.05), 0.24), (H2 - 0.02, s * (W2 + 0.05), 0.50)]
        g.use(M["plate"]).add(V + [(p[0] - 0.012, p[1], p[2]) for p in V], [(0, 1, 3, 2), (6, 7, 5, 4), (0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6)])
        for q in (0.25, 0.7):
            p = Vector(V[0]).lerp(Vector(V[2]), q); g.use(M["rust"]).lathe((p.x, p.y, 0.40), (0.9, s * 0.3, 0.05), [(0, 0.035), (0.22, 0.001)], 10, close=False)
        g.use(M["black"]).lathe((X - 0.02, s * 0.36, 1.0), (1, 0, 0), [(-0.08, 0.03), (-0.03, 0.075), (0.04, 0.085)], 20, close=False); g.use(M["on"]).lathe((X + 0.015, s * 0.36, 1.0), (1, 0, 0), [(0, 0.078), (0.012, 0.04), (0.015, 0.001)], 20, close=False)
        g.use(M["rust"]).cyl((X - 0.03, s * 0.36, 0.80), (X - 0.03, s * 0.36, 0.95), 0.015, n=8)
    # tavan: ızgara taşıyıcı, nişancı deliği çevresinde torbalar, bidonlar, stepne
    z = RF + 0.05
    g.use(M["steel"])
    for s in (-1, 1):
        g.tube([(RX0 - 0.10, s * rw, z + 0.02), (RX1 + 0.12, s * rw, z + 0.02)], 0.017, 8); g.tube([(RX0 - 0.10, s * rw, z + 0.17), (RX1 + 0.12, s * rw, z + 0.17)], 0.014, 8)
        for q in np.linspace(RX0 - 0.08, RX1 + 0.10, 5):
            g.cyl((q, s * rw, z - 0.10), (q, s * rw, z + 0.17), 0.011, n=7)
    for q in np.linspace(RX0 - 0.08, RX1 + 0.10, 7):
        g.cyl((q, -rw, z + 0.02), (q, rw, z + 0.02), 0.009, n=6)
    g.use(M["hole"]).lathe((-0.25, 0.02, RF + 0.012), (0, 0, 1), [(0, 0.30), (0.006, 0.001)], 28, close=False)
    g.use(M["rubber"]); ring(g, (-1.60, 0.10, CK2._deck(np.array(-1.6)) + 0.30), (0.25, 0.05, 1), 0.23, (0.07, 0.085), 34, 10); g.use(M["alu"]); ring(g, (-1.60, 0.10, CK2._deck(np.array(-1.6)) + 0.30), (0.25, 0.05, 1), 0.12, (0.04, 0.05), 24, 8)
    # egzozlar: arka direğin yanından yukarı
    g.use(M["rust"]).tube([(-1.35, W2 + 0.02, 0.35), (-1.42, W2 + 0.07, 0.60), (-1.42, W2 + 0.05, 1.25), (-1.50, W2 + 0.05, 1.36)], 0.036, 10)
    g.use(M["cable"]).tube([(-1.95, -0.6, 0.95), (-1.98, -0.62, 1.8), (-2.10, -0.66, 2.35)], 0.006, 5)
    o = g.flush(); _cm.props_coll.objects.unlink(o)
    KP.sandbag_ring if hasattr(KP, "sandbag_ring") else None
    rs = random.Random(seed)
    for (x, y, a) in ((0.12, -0.24, 1.45), (0.14, 0.25, 1.65), (-0.24, 0.42, 0.05), (-0.26, -0.40, -0.05), (0.13, 0.0, 1.57)):
        _bag(x, y, z + (0.16 if (x, y) == (0.13, 0.0) else 0.045), a, rs)
    _jerry(-0.68, -0.22, z + 0.02, 0.1); _jerry(-0.68, 0.0, z + 0.02, -0.05)
    return obs + [o] + collect()


def _bag(x, y, z, a, rs):
    """Dolgun kum torbası (yastık biçimi)."""
    M = kmats(); n, m_ = 18, 14; V = []
    L, W, H = 0.27, 0.155, 0.085; ph = rs.uniform(0, 6)
    for i in range(n + 1):
        u = -1 + 2 * i / n
        for j in range(m_):
            t = 2 * PI_ * j / m_; e = (1 - abs(u) ** 3.4) ** 0.5
            q = Vector((u * L * (1 + 0.05 * math.sin(t * 3 + ph)), W * e * math.copysign(abs(math.cos(t)) ** 0.75, math.cos(t)) * (1 + 0.05 * math.sin(u * 5 + ph)), H * (0.25 + 0.75 * e) * math.copysign(abs(math.sin(t)) ** 0.8, math.sin(t)) * (1 + 0.08 * math.sin(u * 4 + t * 2 + ph))))
            V.append(q)
    R = Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(rs.gauss(0, 0.05), 3, "X")
    g = Geo("bag", M["canvas"]); g.add([Vector((x, y, z + H * 0.9)) + R @ q for q in V], [(i * m_ + j, i * m_ + (j + 1) % m_, (i + 1) * m_ + (j + 1) % m_, (i + 1) * m_ + j) for i in range(n) for j in range(m_)] + [tuple(range(m_)), tuple(reversed(range(n * m_, (n + 1) * m_)))])
    g.flush()


def _jerry(x, y, z, a):
    M = kmats(); g = Geo("jerry", M["oliv"], bevel=0.02, seg=3); R = GE.rot_z(a)
    g.box(x, y, z + 0.22, 0.16, 0.34, 0.42, R); g.flush()
    g = Geo("jerry2", M["oliv"], bevel=0.003)
    for q in (-0.08, 0, 0.08):
        g.tube([(x, y - 0.10, z + 0.42), (x + q * 0.35, y - 0.10, z + 0.475), (x + q * 0.35, y + 0.09, z + 0.475), (x, y + 0.09, z + 0.42)], 0.010, 6)
    g.use(M["steel"]).cyl((x, y + 0.13, z + 0.42), (x, y + 0.15, z + 0.47), 0.026, n=12)
    g.flush()


def dresin(wreck=False):
    """Zırhlı dresin: ray üstünde kısa platform, kaynaklı kazan sacından kule, önde kalkanlı mazgal, arkada dizel motor."""
    M = kmats(); g = Geo("dres", M["rust"], bevel=0.006); T = 0.72
    for x in (-1.15, 1.15):
        for s in (-1, 1):
            g.use(M["steel"]).lathe((x, s * (T + 0.03), 0.33), (0, s, 0), [(-0.09, 0.05), (-0.055, 0.33), (-0.03, 0.335), (-0.02, 0.30), (0.05, 0.293), (0.055, 0.24), (0.03, 0.22), (0.03, 0.08), (0.07, 0.07), (0.075, 0.001)], 40)
            g.use(M["rust"]).box(x, s * (T + 0.16), 0.36, 0.26, 0.10, 0.22)
            for q in (-0.13, 0.13):
                for i in range(6):
                    ring(g, (x + q, s * (T + 0.16), 0.47 + i * 0.022), (0, 0, 1), 0.036, (0.008, 0.008), 14, 5)
        g.use(M["steel"]).cyl((x, -T, 0.33), (x, T, 0.33), 0.055, n=16)
    for s in (-1, 1):
        g.use(M["rust"]).box(0, s * 0.86, 0.66, 4.1, 0.09, 0.20); g.box(0, s * 0.86, 0.74, 4.1, 0.16, 0.022); g.box(0, s * 0.86, 0.57, 4.1, 0.16, 0.022)
        g.rivets((-1.95, s * 0.945, 0.69), (1.95, s * 0.945, 0.69), 0.13, (0, s, 0), 0.013)
    rs = random.Random(5); y = -1.0
    while y < 1.0:
        w = rs.uniform(0.17, 0.23); g.use(M["wood"]).box(rs.gauss(0, 0.015), y + w / 2, 0.795, 4.15 + rs.gauss(0, 0.03), w - 0.012, 0.055); y += w
    D = 0.82
    # tampon ve kamalı ön
    g.use(M["plate"])
    for s in (-1, 1):
        V = [(2.75, 0, 0.16), (2.55, 0, 0.98), (2.02, s * 1.12, 0.18), (2.02, s * 1.12, 1.0)]
        g.use(M["plate"]).add(V + [(p[0] - 0.016, p[1], p[2]) for p in V], [(0, 1, 3, 2), (6, 7, 5, 4), (0, 2, 6, 4), (1, 5, 7, 3), (2, 3, 7, 6)])
        for q in np.linspace(0.12, 0.9, 6):
            a, b = Vector(V[0]).lerp(Vector(V[2]), q), Vector(V[1]).lerp(Vector(V[3]), q); g.use(M["rust"]).beam(a + Vector((0.02, 0, 0)), b + Vector((0.02, 0, 0)), 0.03, 0.035)
        g.use(M["rust"]).beam((2.0, s * 0.8, 0.70), (2.5, s * 0.15, 0.80), 0.06, 0.06)
    # gövde: yan levhalar (mazgallı), arka duvar, eğik ön kalkan
    def wall(p0, p1, z0, z1, slit, mt, lean=0.0, step=0.62):
        p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; d = (p1 - p0).normalized(); nrm = Vector((d.y, -d.x, 0)); x = 0.0; k = 0
        while x < L - 0.05:
            w = min(step + rs.uniform(-0.1, 0.12), L - x); mm = M[mt[k % len(mt)]]; off = nrm * rs.uniform(0.0, 0.012)
            hi = z1 + rs.uniform(-0.05, 0.06)
            for (a, b) in ((z0, slit[0]), (slit[1], hi)) if slit and k % 2 == 1 else ((z0, hi),):
                ps = []
                for (q, z) in ((x + 0.006, a), (x + w - 0.006, a), (x + w - 0.006, b), (x + 0.006, b)):
                    ps.append(p0 + d * q + off + Vector((0, 0, z)) - nrm * lean * (z - z0))
                g.use(mm).add([tuple(p) for p in ps] + [tuple(p - nrm * 0.014) for p in ps], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
                for i in range(3):
                    for e in (0.04, w - 0.05):
                        p = p0 + d * (x + e) + off + Vector((0, 0, a + (b - a) * (0.12 + 0.38 * i))) - nrm * lean * (a + (b - a) * (0.12 + 0.38 * i) - z0); g.use(M["alu"]).ball(p + nrm * 0.004, 0.013, 7, 4)
            x += w; k += 1
    for s in (1, -1):
        a, b = ((-1.0, 1.05), (1.55, 1.05)) if s > 0 else ((1.55, -1.05), (-1.0, -1.05))
        wall((b[0], b[1], 0) if s > 0 else (b[0], b[1], 0), (a[0], a[1], 0) if s > 0 else (a[0], a[1], 0), D - 0.12, D + 1.02, (D + 0.66, D + 0.76), ("plate", "rust", "steel", "plate", "red"), 0.06)
    wall((1.55, 1.05, 0), (1.55, -1.05, 0), D - 0.05, D + 1.05, (D + 0.72, D + 0.84), ("steel", "plate", "rust"), 0.22, 0.70)
    wall((-1.0, -1.05, 0), (-1.0, 1.05, 0), D - 0.05, D + 0.70, None, ("rust", "plate"), 0.0)
    # nişancı kalkanı
    for s in (-1, 1):
        V = [(1.42, s * 0.10, D + 1.00), (1.42, s * 0.62, D + 1.00), (1.28, s * 0.58, D + 1.52), (1.26, s * 0.10, D + 1.62)]
        g.use(M["steel"]).add(V + [(p[0] - 0.014, p[1], p[2]) for p in V], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
        g.rivets((1.43, s * 0.14, D + 1.04), (1.43, s * 0.58, D + 1.04), 0.11, (1, 0, 0), 0.010)
    # motor: kaput, ızgara, egzoz bacası, depo
    g.use(M["oliv"]).box(-1.52, 0, D + 0.36, 0.86, 1.30, 0.68); g.use(M["black"])
    for i in range(9):
        g.box(-1.52, 0.655, D + 0.14 + i * 0.052, 0.62, 0.02, 0.018, Matrix.Rotation(0.5, 3, "X"))
    g.use(M["rust"]).cyl((-1.40, 0.30, D + 0.66), (-1.40, 0.30, D + 1.32), 0.055, 0.050, n=18); g.lathe((-1.40, 0.30, D + 1.30), (-0.35, 0, 1), [(0, 0.05), (0.02, 0.075), (0.05, 0.078), (0.12, 0.06), (0.13, 0.045)], 18, close=False)
    g.use(M["red"]).cyl((-1.78, -0.62, D + 0.86), (-1.18, -0.62, D + 0.86), 0.17, n=24); g.use(M["steel"])
    for q in (-1.66, -1.30):
        ring(g, (q, -0.62, D + 0.86), (1, 0, 0), 0.172, (0.006, 0.018), 24, 5)
    # ışıldak, boru iskele, anten, zincir
    if not wreck:
        g.use(M["on"]).lathe((1.63, 0.80, D + 1.27), (1, 0, -0.05), [(0, 0.135), (0.014, 0.07), (0.018, 0.001)], 26, close=False)
    g.use(M["black"]).lathe((1.55, 0.80, D + 1.27), (1, 0, -0.05), [(-0.13, 0.05), (-0.06, 0.12), (0.05, 0.15), (0.09, 0.155)], 26, close=False); g.use(M["rust"]).cyl((1.50, 0.80, D + 0.9), (1.50, 0.80, D + 1.15), 0.022, n=9)
    g.use(M["cable"]).tube([(-1.95, 0.7, D), (-1.97, 0.72, D + 1.5), (-2.10, 0.76, D + 2.4)], 0.008, 5)
    o = g.flush(); _cm.props_coll.objects.unlink(o)
    rs = random.Random(9)
    for (x, y) in ((-0.55, 0.86), (-0.02, 0.87), (0.52, 0.86), (1.05, 0.86), (0.75, -0.87), (0.2, -0.86), (-0.35, -0.87)):
        _bag(x, y, D + 1.00, rs.gauss(0, 0.07), rs)
    _jerry(-0.80, -0.75, D, 0.3); _jerry(-0.80, -0.50, D, -0.1)
    return [o] + collect()


# ---------------------------------------------------------------- kişiler
def seated(rig, seat, foot, hand=None, gun=None, lean=12.0, look=0.0):
    """Araca oturmuş kişi. Noktalar iskelet uzayında: ileri = −y. seat: leğen, foot: (±x, y, z), hand: gidon."""
    H = rig.head; p = H["pelvis"]; b = H["ball_l"]
    P = {"pel.dy": seat[1] - p.y, "pel.dz": seat[2] - p.z, "pel.x": lean * 0.5, "spine_01.x": lean * 0.5, "spine_02.x": lean * 0.45, "spine_03.x": lean * 0.35, "neck_01.x": -lean * 0.3, "head.look": 0.9, "gaze.p": 3 + look, "gaze.w": 0}
    for s in ("l", "r"):
        P["f" + s + ".x"] = (foot[0] - b.x) * (1 if s == "l" else -1); P["f" + s + ".y"] = foot[1] - b.y; P["f" + s + ".z"] = foot[2] - b.z; P["f" + s + ".k"] = 0.30; P["f" + s + ".r"] = 12
    if hand:
        for s, sg in (("l", 1), ("r", -1)):
            P.update({s + "h.free": 1.0, s + "h.ik": 1.0, s + "h.x": sg * hand[0], s + "h.y": hand[1], s + "h.z": hand[2], s + "h.out": 0.5})
        P["curl"] = 62; P["gun.free"] = 1.0
    if gun:
        P.update(gun)
    return P


def place(x, y=0.0, z=0.0, yaw=0.0):
    """İskelet −Y'ye bakar; araç +X'e: 90° döndür. (Geo'nun y'si Blender'da ters.)"""
    return Matrix.Translation((x, -y, z)) @ Matrix.Rotation(math.radians(90 + yaw), 4, "Z")


def kick(P, k):
    return add_pose_(P, {"gun.kick": 0.030 * k, "gun.p": 2.2 * k, "spine_03.x": -3.5 * k, "spine_02.x": -2.0 * k, "gaze.p": -2.0 * k})


from anim import add_pose as add_pose_
AIM = {"gun.x": 0.05, "gun.y": -0.05, "gun.z": -0.05, "gun.p": 2.0, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.5, "lh.out": 0.1, "gaze.r": -6}


def make(name):
    """-> (kareler: [(Baked listesi, araç nesneleri, eğim matrisi)], namlu, sapmalar, hücreler, savrulanlar: [(oturduğu yer, ilk hücre)])."""
    fr = []; mz = []; TH = []

    def thrown(ch, A, x, y, seed):
        """Araçtan geriye savrulan adam: sekiz kare; ayağının altındaki yer çapadır."""
        c = crew_death(ch, A, seed, [0], "low") if ch.s.get("gun") else rag_clip(ch, A, {"head": (0.5, 2.6, 0.3), "neck": (0.2, 2.2, 0.3), "shl": (0.2, 2.2, 0.4), "shr": (-0.4, 1.6, 0.2), "all": (0.3, 0.5, 0.0), "hal": (1.2, 0.4, 1.8), "har": (-0.8, 0.8, 1.2)}, [0], seed, muscle=0.35, mleg=0.25)
        TH.append((x, y, len(fr)))
        for q in c["poses"]:
            fr.append(([bake(ch, q[0], place(0), False)], [], Matrix()))
    lim = lambda *k: Matrix.Rotation(math.radians(k[0]), 4, "X") @ Matrix.Rotation(math.radians(k[1] if len(k) > 1 else 0), 4, "Y")
    if name in ("moto", "moto2"):
        dr = make_char_("raid_driver"); gn = make_char_("raid_smg" if name == "moto" else "raid_shot", False); M = kmats()
        V = moto(M["red"] if name == "moto" else M["oliv"], 3 if name == "moto" else 9, name == "moto")
        for kare in (0, 1, 2):
            D_ = seated(dr.rig, (0, 0.0, 0.93), (0.215, -0.22, 0.345), (0.385, -0.555, 1.10), lean=26 + kare)
            G_ = seated(gn.rig, (0, 0.0, 0.985), (0.225, -0.10, 0.46), None, dict(AIM, **{"gun.w": -4.0}), lean=7)
            if kare == 1:
                G_ = kick(G_, 1.0)
            if kare == 2:              # şarjör değiştiriyor / sokuluyor
                G_ = add_pose_(G_, {"gun.p": 24, "gun.z": -0.10, "gun.w": 26, "gaze.p": 16, "lh.fore": -1, "lh.well": 1, "spine_02.x": 7})
            bs = [bake(dr, D_, place(-0.13), False), bake(gn, G_, place(-0.60), False)]
            fr.append((bs, V, Matrix())); mz.append(bs[1].pts["mz"])
        fall = [(-14, 0, 0.0), (-34, 2, 0.0), (-58, 4, 0.02), (-79, 5, 0.03), (-84, 3, 0.03), (-82, 2, 0.03)]
        for (a, b, dz) in fall:
            fr.append(([], V, Matrix.Translation((0, 0, dz + 0.10 * math.sin(math.radians(-a)))) @ lim(-a, b)))
        yaws = [-18, -12, -6, 0, 6, 12, 18]; ext = [(3, 10), (4, 24), (5, 42), (6, 60), (7, 74), (8, 82)]
        thrown(dr, D_, -0.13, 0.0, 3); thrown(gn, G_, -0.60, 0.0, 5)
    elif name == "araba":
        gn = make_char_("raid_lmg"); V = araba()
        W = araba(11, "open", False, "open")
        base = {"pel.dz": -0.05, "pel.dy": 0.10, "pel.x": 8, "pel.z": -14, "spine_01.x": 5, "spine_02.x": 5, "spine_03.x": 4, "head.look": 1, "gaze.p": 5, "gaze.r": -7, "fl.x": -0.02, "fl.y": -0.10, "fr.y": 0.28, "fr.p": 10, "fr.r": 20,
                "gun.x": 0.055, "gun.y": -0.035, "gun.z": -0.03, "gun.p": 0.5, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.35, "lh.out": -0.2, "clavicle_r.y": 6}
        for kare in (0, 1, 2):
            P = base if kare == 0 else (kick(base, 1.0) if kare == 1 else add_pose_(base, {"pel.dz": -0.42, "spine_01.x": 14, "spine_02.x": 12, "gun.p": 26, "gun.z": -0.12, "gaze.p": 14, "fl.k": 0.2, "fr.k": 0.2}))
            b = bake(gn, P, place(-0.27, 0.02, 0.50), False); fr.append(([b], V, Matrix())); mz.append(b.pts["mz"])
        for (a, b) in ((2, 1), (5, 2), (3, 3), (0, 3), (-1, 3), (-1, 3)):
            fr.append(([], W, lim(a, b)))
        yaws = [-18, -12, -6, 0, 6, 12, 18]; ext = [(3, 10), (4, 26), (5, 44), (6, 58), (7, 66), (8, 70)]
        thrown(gn, base, -0.27, 0.02, 8)
    else:
        gn = make_char_("raid_lmg"); g2 = make_char_("raid_smg", False); V = dresin(); W = dresin(True)
        base = {"pel.dz": -0.03, "pel.dy": 0.10, "pel.x": 8, "pel.z": -14, "spine_01.x": 5, "spine_02.x": 5, "spine_03.x": 4, "head.look": 1, "gaze.p": 5, "gaze.r": -7, "fl.x": -0.02, "fl.y": -0.10, "fr.y": 0.28, "fr.p": 10, "fr.r": 20,
                "gun.x": 0.055, "gun.y": -0.035, "gun.z": -0.03, "gun.p": 0.0, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.35, "lh.out": -0.2, "clavicle_r.y": 6}
        for kare in range(4):
            P = kick(base, 1.0) if kare in (1, 3) else base
            Q = add_pose_(base, {"gun.w": -3}) if kare < 2 else add_pose_(base, {"pel.dz": -0.42, "spine_01.x": 14, "spine_02.x": 12, "gun.p": 26, "gun.z": -0.12, "gaze.p": 14})
            if kare == 1:
                Q = kick(Q, 1.0)
            bs = [bake(gn, P, place(0.72, 0.0, 0.94), False), bake(g2, Q, place(0.45, 0.62, 0.86), False)]
            fr.append((bs, V, Matrix())); mz.append(bs[0].pts["mz"]);
        fr.append(([], W, Matrix())); fr.append(([], W, lim(0, 1.2)))
        yaws = [0]; ext = [(4, 0), (5, 0)]
        thrown(gn, base, 0.72, 0.0, 6); thrown(g2, base, 0.45, 0.62, 11)
    cells = [(k, y) for k in range(len(mz)) for y in yaws] + ext
    TH = [(x, y, len(cells) + 8 * i, k) for i, (x, y, k) in enumerate(TH)]
    cells += [(k + i, -9) for (_, _, _, k) in TH for i in range(8)]
    return fr, mz, yaws, cells, TH


_first = [True]


def make_char_(name, fresh=True):
    """make_char sahneyi temizler: ikinci kişide temizleme yapılmaz."""
    if fresh:
        ch = make_char(name, SPECS[name]); SM.clear()
        for c in ("props", "ground", "night"):
            if c not in bpy.data.collections:
                cc = bpy.data.collections.new(c); _cm.col.children.link(cc); setattr(_cm, c + "_coll", cc)
        for m_ in (CK2, KP, RK, GE):
            for c in ("props_coll", "ground_coll", "night_coll"):
                if hasattr(m_, c):
                    setattr(m_, c, getattr(_cm, c))
        return ch
    keep = set(KEEP); KEEP.update(bpy.data.objects)
    try:
        ch = make_char(name, SPECS[name])
    finally:
        KEEP.clear(); KEEP.update(keep)
    return ch


def run_raiders(only):
    for name in ("moto", "moto2", "araba", "dresin"):
        if only and name not in only:
            continue
        f = os.path.join(RAW, "veh_%s.npz" % name); t0 = time.time()
        fr, mz, yaws, cells, TH = make(name)
        px = PX * SS; C = {"moto": 2.9, "moto2": 2.9, "araba": 5.6, "dresin": 6.0}[name]; C = int(math.ceil(C * px / 8)) * 8
        items = []; B_ = []
        for (bs, V, T_) in fr:
            c = bpy.data.collections.new("veh_pose")
            for b in bs:
                for o in list(b.coll.objects):
                    o2 = bpy.data.objects.new("b", o.data); o2.matrix_world = T_; c.objects.link(o2)
            for v in V:
                o2 = bpy.data.objects.new("v", v.data); o2.matrix_world = T_; c.objects.link(o2)
            q = Baked(); q.coll = c; B_.append(q)
        if args.dirs:
            pick = [int(x) for x in args.dirs.split(",")]; cells = [cells[i] for i in pick if i < len(cells)]
        for (k, y) in cells:           # +X ileri; ekranın solu = dünya 225°
            items.append((B_[k], math.radians(225.0 - y)))
        print("KARE", name, len(items), "hücre", C, "%.0fs" % (time.time() - t0), flush=True)
        r = render_cells(items, C, px, ("color", "aux"), args.samples)
        col_ = r["color"]; aux = r["aux"]
        pts = []
        for (k, y) in cells:
            pts.append(cam_px(mz[k], math.radians(225.0 - y), px) if k < len(mz) else (0, 0))
        np.savez_compressed(f, color=(np.clip(col_, 0, 1) * 255).astype(np.uint8), aux=aux.astype(np.float32), cells=np.array(cells, np.int32), mz=np.array(pts, np.float32), C=C, px=px, yaws=np.array(yaws), nk=len(mz), th=np.array([t[:3] for t in TH], np.float32), anchor=np.array(ANCHOR))
        print("ARAC", name, "%.0fs" % (time.time() - t0), flush=True)
