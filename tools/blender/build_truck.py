"""Son Tren: Haydarpaşa — devrilen kamyon gecesi: caddenin ucundan gelen kapalı kasa kamyon savrulur, yan yatar, sürüklenir.

Hareket saniyede 20 kare hesaplanır: gövde ters sarkaç gibi giderek hızlanarak devrilir, yere vurunca seker, sürtünerek durur;
tekerlekler yola göre döner, devrildikten sonra boşta döner. Her kare kendi yerinde, hareket bulanıklığıyla, ön sahnenin gündüzü
ve gerçek gece ışıklarıyla (kule projektörü, teras ışıldağı, ay) çizilir, gölgesi yakalayıcı düzlemden gelir.
Çıktı: <out>/truck.png (gündüz rengi, gece alfa), truck_n.png (gece), truck.json (kare dikdörtgenleri, çapa, yol, dönen
tekerlek kareleri, yatan gövdenin ayak izi, yakıt deposu ve kasa ağzı). --spill: saçılan yük (sebze kasaları) spill.png.

Kullanım: python build_truck.py --out assets/fx [--scale 1.6] [--samples 40] [--part 0/2] [--frames 0,9] [--spill]
Kareler <tmp> klasöründe birikir; --part ile paylaşılıp çizildikten sonra seçeneksiz çalıştırma atlası kurar.
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")
import common
from common import *
import parts
from parts import m

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.6)
ap.add_argument("--samples", type=int, default=40)
ap.add_argument("--frames", default="")
ap.add_argument("--tmp", default="")
ap.add_argument("--part", default="")
ap.add_argument("--spill", action="store_true")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)
TMP = args.tmp or os.path.join(args.out, "_truck"); os.makedirs(TMP, exist_ok=True)
MAT = {"tire": mat_pbr("tr_tire", "tarred_gravel", 0.5, (0.12, 0.12, 0.12), 0.5)}
parts.bind(MAT, [], [], [])
import street
from ruinkit import *


def _vec(b):      # doku kamyonla birlikte gitsin: konum eklenmez
    return b.node("ShaderNodeTexCoord").outputs["Object"]


common._obj_vec = _vec
street.materials(MAT, m, {"burn": [], "rubble": []})
P = street.painted
MAT.update({
    "cab": P("tr_cab", (0.05, 0.125, 0.155), 0.27, chip=2.3, dust=0.6), "box": P("tr_box", (0.42, 0.395, 0.32), 0.24, chip=2.1, dust=0.7), "rib": P("tr_rib", (0.36, 0.335, 0.27), 0.36, chip=2.6, dust=0.6),
    "roofb": P("tr_roof", (0.36, 0.35, 0.31), 0.44, chip=1.0, dust=0.8), "frame": mat_pbr("tr_frame", "rusty_metal_03", 0.9, (0.27, 0.22, 0.19), 0.6, metal=0.3), "under": mat_pbr("tr_under", "burned_ground_01", 1.1, (0.42, 0.38, 0.34), 0.5),
    "glass": mat_simple("tr_glass", (0.02, 0.026, 0.028), 0.08, noise_amt=0.2), "rubber": mat_simple("tr_rubber", (0.014, 0.014, 0.014), 0.8, noise_amt=0.2),
    "chrome": mat_pbr("tr_chrome", "rusty_metal_02", 0.8, (0.62, 0.6, 0.57), 0.3, metal=0.8), "wood": mat_pbr("tr_wood", "weathered_planks", 1.2, (0.5, 0.42, 0.34), 0.5), "tank": P("tr_tank", (0.24, 0.24, 0.23), 0.4, chip=2.0),
    "lampon": mat_emit("tr_lampon", (1.0, 0.86, 0.62), 0.6, 30.0), "tail": mat_simple("tr_tail", (0.25, 0.012, 0.01), 0.25), "amber": mat_simple("tr_amber", (0.4, 0.14, 0.01), 0.3), "black": mat_simple("tr_black", (0.01, 0.0095, 0.009), 0.95, noise_amt=0.3),
    "sign": paint_mat("tr_sign", (0.20, 0.03, 0.02), 0.45), "burn": mat_pbr("tr_burn", "rusty_metal_03", 0.9, (0.20, 0.135, 0.105), 0.55, metal=0.15), "ash": mat_pbr("tr_ash", "burned_ground_01", 0.8, (0.34, 0.32, 0.31), 0.3),
})


def bloody(mat, x0=2.75, x1=3.25, z1=1.75):
    """Önüne çıkanı ezmiş kamyon: burnunda, tamponunda ve camın altında sıçramış, süzülmüş koyu kan."""
    nt = mat.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); N, Lk = nt.nodes.new, nt.links.new
    tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sp.inputs[0])

    def mr(o, a, b_):
        q = N("ShaderNodeMapRange"); q.inputs["From Min"].default_value = a; q.inputs["From Max"].default_value = b_; Lk(o, q.inputs[0]); return q.outputs[0]

    def mul(a, b_):
        q = N("ShaderNodeMath"); q.operation = "MULTIPLY"; Lk(a, q.inputs[0]); Lk(b_, q.inputs[1]); return q.outputs[0]
    st_ = N("ShaderNodeMapping"); st_.inputs["Scale"].default_value = (3.2, 3.2, 1.1); Lk(tc.outputs["Object"], st_.inputs[0])       # aşağı süzülme: z boyunca uzamış leke
    ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.5; ns.inputs["Detail"].default_value = 8; ns.inputs["Roughness"].default_value = 0.68; Lk(st_.outputs[0], ns.inputs["Vector"])
    k = mul(mul(mr(sp.outputs[0], x0, x1), mr(sp.outputs[2], z1, z1 - 0.7)), mr(ns.outputs["Fac"], 0.47, 0.56))
    for inp, val in (("Base Color", (0.055, 0.004, 0.003, 1)), ("Roughness", 0.24)):
        t = b.inputs[inp]; col = inp == "Base Color"; mx = N("ShaderNodeMix"); mx.data_type = "RGBA" if col else "FLOAT"; a_, b2, o_ = (6, 7, 2) if col else (2, 3, 0)
        if t.is_linked:
            Lk(t.links[0].from_socket, mx.inputs[a_])
        else:
            mx.inputs[a_].default_value = t.default_value
        mx.inputs[b2].default_value = val; Lk(k, mx.inputs[0]); Lk(mx.outputs[o_], t)


def grime(mat, k=1.0):
    """Yıllarca yıkanmamış kasa: saçaklardan aşağı inen pas ve kir akıntısı, eteklerde sıçramış kuru çamur, köşelerde is."""
    nt = mat.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); N, Lk = nt.nodes.new, nt.links.new
    tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sp.inputs[0])

    def noise_(scl, sz, det=8):
        q = N("ShaderNodeMapping"); q.inputs["Scale"].default_value = scl; Lk(tc.outputs["Object"], q.inputs[0]); n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sz; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = 0.66; Lk(q.outputs[0], n.inputs["Vector"]); return n.outputs["Fac"]

    def rng_(o, a, b_, c=0.0, d=1.0):
        q = N("ShaderNodeMapRange"); q.inputs["From Min"].default_value = a; q.inputs["From Max"].default_value = b_; q.inputs["To Min"].default_value = c; q.inputs["To Max"].default_value = d; Lk(o, q.inputs[0]); return q.outputs[0]

    def op(o, a, b_):
        q = N("ShaderNodeMath"); q.operation = o; q.use_clamp = True; Lk(a, q.inputs[0]); Lk(b_, q.inputs[1]); return q.outputs[0]
    t = b.inputs["Base Color"]; src = t.links[0].from_socket if t.is_linked else None
    for fac, col in ((op("MULTIPLY", rng_(noise_((5.5, 5.5, 0.35), 1.6), 0.46, 0.66), rng_(noise_((1, 1, 1), 1.3), 0.36, 0.6, 0.0, 0.85 * k)), (0.075, 0.055, 0.04, 1)),
                     (op("MULTIPLY", rng_(noise_((9, 9, 0.5), 1.4), 0.55, 0.64), rng_(noise_((1, 1, 1), 2.1), 0.45, 0.62, 0.0, 0.8 * k)), (0.15, 0.062, 0.026, 1)),
                     (op("MULTIPLY", rng_(sp.outputs[2], 1.75, 0.85), rng_(noise_((1, 1, 1), 3.4), 0.36, 0.62, 0.1, 0.95 * k)), (0.10, 0.082, 0.062, 1))):
        mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; Lk(fac, mx.inputs[0]); mx.inputs[7].default_value = col
        if src:
            Lk(src, mx.inputs[6])
        else:
            mx.inputs[6].default_value = t.default_value
        src = mx.outputs[2]
    Lk(src, t)


for q in ("box", "rib", "cab", "roofb", "tank", "sign"):
    grime(MAT[q])
for q in ("cab", "chrome"):
    bloody(MAT[q])


# ------------------------------------------------------------------ kamyon: x ileri, y sağ yan (oyunun y'si), z yukarı; metre
def baked(objs, name, warp=None, hide=()):
    """Parçaların dönüşümünü köşelere işler: doku koordinatı kamyonun gövdesine bağlanır; warp: ezilme."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for o in objs:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
        if warp:
            n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = warp(co.reshape(-1, 3)); me.vertices.foreach_set("co", co.ravel()); me.update()
        q = bpy.data.objects.new(name + "_" + o.name, me); sc.collection.objects.link(q); q.parent = root
        if o.get("whl"):                 # tekerlek parçası: kendi ekseninde dönebilsin
            c = Vector(o["whl"]); me.transform(Matrix.Translation(-c)); q.location = c; q["whl"] = 1
    return root


def drop(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def grid(o, cuts):
    """Ezilme için gövdeyi böler."""
    md = o.modifiers.new("sub", "SUBSURF"); md.subdivision_type = "SIMPLE"; md.levels = md.render_levels = cuts
    return o


CAB0, CAB1, CZ0, CZ1, CW = 1.42, 3.22, 0.78, 2.52, 2.12       # kabin
BX0, BX1, BZ0, BZ1, BW = -3.35, 1.22, 0.98, 3.12, 2.30        # kasa


def wheel(x, y, w=0.27, r=0.47, out=1, bare=False):
    L = []
    if not bare:
        prof = [(r * 0.56, -w / 2), (r * 0.9, -w / 2), (r * 0.985, -w * 0.4), (r, -w * 0.3), (r, w * 0.3), (r * 0.985, w * 0.4), (r * 0.9, w / 2), (r * 0.56, w / 2)]
        seg = 40; v, f = [], []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            for (rr, yy) in prof:
                rr2 = rr * (0.975 if rr > r * 0.95 and k % 2 else 1.0)        # diş
                v.append((rr2 * math.cos(a), yy, rr2 * math.sin(a)))
        n = len(prof)
        for k in range(seg):
            for q in range(n):
                f.append((k * n + q, k * n + (q + 1) % n, ((k + 1) % seg) * n + (q + 1) % n, ((k + 1) % seg) * n + q))
        o = raw_mesh("tyre", v, f, MAT["tire"], None, False); o.location = (x, -y, r); L.append(o)
    L.append(cyl_obj("rim", x, y, r, r * 0.6, w * 0.82, MAT["frame"], "y", 26, 0.02))
    L.append(cyl_obj("dish", x, y + out * w * 0.43, r, r * 0.44, 0.03, MAT["black"], "y", 24))
    L.append(cyl_obj("hubc", x, y + out * w * 0.5, r, r * 0.2, 0.12, MAT["frame"], "y", 14, 0.015))
    for k in range(6):
        a = k * math.pi / 3
        L.append(cyl_obj("nut", x + math.cos(a) * r * 0.31, y + out * w * 0.47, r + math.sin(a) * r * 0.31, 0.022, 0.05, MAT["frame"], "y", 6))
        L.append(cyl_obj("whole", x + math.cos(a + 0.5) * r * 0.43, y + out * w * 0.455, r + math.sin(a + 0.5) * r * 0.43, 0.034, 0.02, MAT["black"], "y", 10))       # jant delikleri: dönüş seçilsin
    for o in L:
        o["whl"] = (x, -y, r)
    return L


def chassis(burnt=False):
    F, U = MAT["burn" if burnt else "frame"], MAT["ash" if burnt else "under"]; L = []
    for s in (-1, 1):
        L.append(raw_box(-0.1, s * 0.43, 0.70, 6.3, 0.08, 0.22, F, bev=0.012))
        L += [raw_box(-0.1, s * (0.43 - 0.05), zz, 6.3, 0.14, 0.02, F) for zz in (0.70, 0.90)]
        for xx in (2.3, -1.75):                                        # makaslar
            for q in range(4):
                n = 1.0 - 0.17 * q; z0 = 0.58 - 0.024 * q
                L.append(tube("leaf", [(xx - 0.62 * n, s * 0.56, z0 + 0.12 * n * n), (xx - 0.3 * n, s * 0.56, z0 + 0.02), (xx, s * 0.56, z0), (xx + 0.3 * n, s * 0.56, z0 + 0.02), (xx + 0.62 * n, s * 0.56, z0 + 0.12 * n * n)], 0.018, F))
            L.append(raw_box(xx, s * 0.56, 0.44, 0.14, 0.14, 0.18, F, bev=0.01))
    for k in range(9):
        L.append(raw_box(-3.1 + k * 0.72, 0, 0.74, 0.09, 0.8, 0.14, F, bev=0.01))
    for k in range(7):                                                 # kasa altı kirişleri ve tahtası
        L.append(raw_box(BX0 + 0.3 + k * 0.65, 0, 0.90, 0.08, BW * 0.96, 0.09, F, bev=0.008))
    L.append(raw_box((BX0 + BX1) / 2, 0, BZ0 - 0.025, BX1 - BX0 - 0.04, BW * 0.98, 0.03, U if burnt else MAT["wood"]))
    # akslar, diferansiyel, şaft, motor karteri, egzoz
    L.append(cyl_obj("axf", 2.3, 0, 0.47, 0.055, 1.9, F, "y", 14)); L.append(cyl_obj("axr", -1.75, 0, 0.47, 0.09, 1.7, F, "y", 16))
    o = icosphere("diff", -1.75, 0, 0.47, 0.24, F, (0.95, 1.0, 1.0)); L.append(o)
    L.append(tube("shaft", [(-1.6, 0, 0.52), (0.1, 0.02, 0.62), (1.5, 0.02, 0.72)], 0.045, F)); L.append(cyl_obj("bell", 1.5, 0, 0.74, 0.2, 0.5, F, "x", 20, 0.03)); L.append(raw_box(2.3, 0, 0.62, 1.0, 0.44, 0.34, F, bev=0.05))
    L.append(tube("exh", [(2.0, 0.3, 0.7), (1.3, 0.62, 0.6), (0.5, 0.66, 0.6), (-0.9, 0.66, 0.62), (-1.3, 0.7, 0.95), (-2.2, 0.7, 0.95), (-2.6, 0.95, 0.62), (-2.7, 1.12, 0.6)], 0.035, F)); L.append(cyl_obj("muf", 0.1, 0.68, 0.6, 0.12, 0.75, F, "x", 20, 0.02))
    for s in (-1, 1):
        L.append(tube("brk", [(-1.6, s * 0.3, 0.6), (-0.6, s * 0.35, 0.66), (0.9, s * 0.36, 0.66), (2.1, s * 0.4, 0.62)], 0.009, F))
    # yakıt deposu (sol yan: yan yatınca yukarıda kalır), akü kutusu, yedek teker, takozlar
    L.append(cyl_obj("tank", 0.42, -0.84, 0.62, 0.245, 1.05, MAT["burn"] if burnt else MAT["tank"], "x", 28, 0.03))
    for xx in (0.1, 0.74):
        L.append(tube("strap", [(xx, -0.84 + 0.252 * math.cos(a), 0.62 + 0.252 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)], 0.014, F))
    L.append(cyl_obj("cap", 0.62, -0.96, 0.86, 0.05, 0.05, MAT["chrome"], "z", 12)); L.append(raw_box(0.35, 0.86, 0.45, 0.62, 0.36, 0.34, U, bev=0.02))
    L += wheel(-2.85, 0.0, 0.22, 0.4) if False else []
    for xx in (-2.62, -0.92):                                          # arka çamurluklar
        for s in (-1, 1):
            L.append(raw_box(xx, s * 0.92, 0.42, 0.02, 0.46, 0.5, MAT["rubber"] if not burnt else F, ry=0.08 * (1 if xx < -2 else -1)))
    L.append(raw_box(BX0 - 0.02, 0, 0.56, 0.08, 2.0, 0.12, F, bev=0.01))        # arka tampon
    for s in (-1, 1):
        L.append(raw_box(BX0 - 0.07, s * 0.82, 0.72, 0.04, 0.28, 0.1, MAT["tail"] if not burnt else F, bev=0.01)); L.append(raw_box(BX0 - 0.02, s * 0.6, 0.6, 0.05, 0.05, 0.36, F))
    for (x, ys) in ((2.3, (0.93,)), (-1.75, (0.72, 1.0))):
        for s in (-1, 1):
            for q, y in enumerate(ys):
                L += wheel(x, s * y, bare=burnt, out=s)
    return L


def icosphere(name, x, y, z, r, mat, sq=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = new_obj(name, me, props_coll); o.location = (x, -y, z); o.scale = sq
    return o


def cab(burnt=False, lights=False, broken=False):
    C, K = MAT["burn"] if burnt else MAT["cab"], MAT["black"]; L = []; W = CW; xm = (CAB0 + CAB1) / 2; lx = CAB1 - CAB0
    # gövde: önü hafif yatık, köşeleri yuvarlak; kesit çevresi x boyunca örülür
    zs = [CZ0, 1.0, 1.35, 1.62, 1.66, 2.3, 2.42, CZ1]
    fx = lambda z: CAB1 - max(0.0, z - 1.6) * 0.22 - max(0.0, z - 2.36) * 0.6      # ön yüzün eğimi
    bx = lambda z: CAB0 + max(0.0, z - 2.36) * 0.4
    hw = lambda z: W / 2 - max(0.0, z - 1.6) * 0.085 - max(0.0, z - 2.36) * 0.55 - 0.02 * abs(z - 1.4)
    ring, NR = [], 0
    for z in np.linspace(CZ0, CZ1, 34):
        x0, x1, h = bx(z), fx(z), hw(z); r = 0.16; pts = []
        for (cx, cy, a0) in ((x1 - r, h - r, 0), (x0 + 0.08, h - 0.08, 90), (x0 + 0.08, -h + 0.08, 180), (x1 - r, -h + r, 270)):
            rr = r if cx > xm else 0.08
            for a in np.linspace(a0, a0 + 90, 7):
                pts.append((cx + rr * math.cos(math.radians(a)), cy + rr * math.sin(math.radians(a))))
        P2 = np.array(pts); Q = []
        for i in range(len(P2)):                                # uzun kenarları böl
            a, b_ = P2[i], P2[(i + 1) % len(P2)]; n = max(1, int(np.linalg.norm(b_ - a) / 0.07))
            n = {6: 24, 13: 30, 20: 24, 27: 28}.get(i, 1)
            Q += [a + (b_ - a) * t / n for t in range(n)]
        ring.append([(q[0], -q[1], z) for q in Q]); NR = len(Q)
    V = np.array(ring); nz = len(ring); id_ = np.arange(nz * NR).reshape(nz, NR); f, keep = [], []
    win = []       # cam boşlukları: ön, yan kapılar, arka küçük cam
    for i in range(nz - 1):
        for j in range(NR):
            c = (V[i, j] + V[i, (j + 1) % NR] + V[i + 1, j] + V[i + 1, (j + 1) % NR]) / 4; x, y, z = c[0], c[1], c[2]
            nrm_front = x > fx(z) - 0.09; side = abs(y) > hw(z) - 0.06
            hole = (nrm_front and 1.62 < z < 2.32 and abs(y) < hw(z) - 0.1) or (side and 1.62 < z < 2.26 and CAB0 + 0.42 < x < fx(z) - 0.24)
            if not hole:
                f.append((int(id_[i, j]), int(id_[i, (j + 1) % NR]), int(id_[i + 1, (j + 1) % NR]), int(id_[i + 1, j])))
    f.append(tuple(int(q) for q in id_[-1])); f.append(tuple(int(q) for q in id_[0][::-1]))
    o = raw_mesh("cab", V.reshape(-1, 3), f, C, None, True); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.03; md.offset = -1
    md2 = o.modifiers.new("es", "EDGE_SPLIT"); md2.split_angle = 0.7; L.append(o)
    # cam, silecek, çerçeve lastiği
    zf0, zf1 = 1.6, 2.34
    fr = [(fx(zf0) + 0.004, hw(zf0) - 0.1, zf0), (fx(zf1) + 0.004, hw(zf1) - 0.1, zf1), (fx(zf1) + 0.004, -hw(zf1) + 0.1, zf1), (fx(zf0) + 0.004, -hw(zf0) + 0.1, zf0)]
    L.append(tube("wfr", fr + [fr[0]], 0.022, MAT["rubber"] if not burnt else C, bez=False))
    if not burnt:
        n = 1 if not broken else 0
        if n:
            L.append(raw_mesh("wind", [(p[0] - 0.025, -p[1], p[2]) for p in fr], [(0, 1, 2, 3)], MAT["glass"]))
        else:
            rs = random.Random(3)
            for k in range(16):                                 # kırık cam: kenarda kalan dişler
                t = rs.random(); e = rs.randrange(4); a, b_ = np.array(fr[e]), np.array(fr[(e + 1) % 4]); p = a + (b_ - a) * t; c = np.mean(fr, 0); q = p + (c - p) * rs.uniform(0.1, 0.34); w = (b_ - a) / np.linalg.norm(b_ - a) * rs.uniform(0.05, 0.13)
                L.append(raw_mesh("jag", [(v_[0] - 0.02, -v_[1], v_[2]) for v_ in (p - w, p + w, q)], [(0, 1, 2)], MAT["glass"]))
        for s in (-1, 1):
            L.append(tube("wip", [(fx(1.62) + 0.03, s * 0.12, 1.61), (fx(1.9) + 0.03, s * 0.12 + 0.34, 1.9), ], 0.008, K))
    for s in (-1, 1):
        xa, xb = CAB0 + 0.4, 0.0
        w4 = [(CAB0 + 0.4, 1.6), (CAB0 + 0.4, 2.28), (fx(2.28) - 0.22, 2.28), (fx(1.6) - 0.2, 1.6)]
        L.append(tube("sfr", [(a, s * (hw(z) + 0.004), z) for a, z in w4 + [w4[0]]], 0.016, MAT["rubber"] if not burnt else C, bez=False))
        if not burnt and not (broken and s < 0):
            L.append(raw_mesh("sgl", [(a, -s * (hw(z) - 0.02), z) for a, z in w4], [(0, 1, 2, 3)], MAT["glass"]))
        # kapı derzi, kolu, basamak, ayna
        dr = [(CAB0 + 0.3, 0.92), (CAB0 + 0.3, 2.36), (fx(2.36) - 0.16, 2.36), (fx(1.5) - 0.14, 1.5), (fx(1.2) - 0.36, 0.92)]
        L.append(tube("seam", [(a, s * (hw(z) - 0.001), z) for a, z in dr + [dr[0]]], 0.007, K, bez=False)); L.append(raw_box(CAB0 + 0.44, s * (hw(1.45) + 0.012), 1.43, 0.16, 0.03, 0.035, MAT["chrome"] if not burnt else C, bev=0.008))
        L.append(raw_box(CAB0 + 0.95, s * (W / 2 - 0.03), 0.58, 0.55, 0.2, 0.04, MAT["frame"], bev=0.01)); L.append(tube("strp", [(CAB0 + 0.06, s * hw(1.28), 1.28), (fx(1.28) - 0.1, s * hw(1.28), 1.28)], 0.012, MAT["rubber"] if not burnt else C))
        L.append(tube("mira", [(fx(1.7) - 0.1, s * hw(1.7), 1.7), (fx(1.7) + 0.1, s * (hw(1.7) + 0.2), 1.76), (fx(1.7) + 0.1, s * (hw(1.7) + 0.2), 2.2), (fx(2.24) - 0.12, s * hw(2.24), 2.24)], 0.011, MAT["frame"], bez=False))
        L.append(raw_box(fx(1.7) + 0.1, s * (hw(1.7) + 0.2), 1.8, 0.04, 0.16, 0.34, MAT["rubber"], bev=0.012))
        # çamurluk kemeri ve lastik boşluğu
        L.append(tube("arch", [(2.3 + 0.58 * math.cos(a), s * (W / 2 + 0.005), 0.5 + 0.56 * math.sin(a)) for a in np.linspace(0.42, math.pi - 0.42, 15)], 0.035, MAT["rubber"] if not burnt else C))
        L.append(cyl_obj("well", 2.3, s * (W / 2 - 0.02), 0.5, 0.53, 0.06, K, "y", 32))
    # ızgara, farlar, tampon, plaka
    L.append(raw_box(CAB1 + 0.0, 0, 1.03, 0.04, 1.24, 0.36, K, bev=0.02))
    for k in range(5):
        L.append(raw_box(CAB1 + 0.025, 0, 1.07 + k * 0.068, 0.02, 1.2, 0.018, MAT["chrome"] if not burnt else C))
    for s in (-1, 1):
        L.append(cyl_obj("hlr", CAB1 + 0.01, s * 0.80, 1.16, 0.125, 0.05, MAT["chrome"] if not burnt else C, "x", 24, 0.01)); L.append(cyl_obj("hl", CAB1 + 0.03, s * 0.80, 1.16, 0.10, 0.04, (MAT["lampon"] if lights else MAT["glass"]) if not burnt else K, "x", 24, 0.01))
        L.append(raw_box(CAB1 - 0.02, s * 0.8, 0.94, 0.05, 0.2, 0.07, MAT["amber"] if not burnt else K, bev=0.01))
    L.append(raw_box(CAB1 + 0.06, 0, 0.56, 0.16, 2.2, 0.26, MAT["chrome"] if not burnt else C, bev=0.035)); L.append(raw_box(CAB1 + 0.15, 0, 0.62, 0.012, 0.5, 0.12, MAT["pw"] if not burnt else C))
    # içi: gösterge, koltuk, direksiyon
    L.append(raw_box(CAB1 - 0.42, 0, 1.22, 0.4, W * 0.84, 0.34, K, bev=0.05)); L.append(raw_box(CAB0 + 0.4, 0, 1.1, 0.55, W * 0.8, 0.16, K, bev=0.04)); L.append(raw_box(CAB0 + 0.16, 0, 1.2, 0.14, W * 0.8, 0.75, K, bev=0.04))
    for k in range(5):                                     # tavan lambaları
        L.append(raw_box(fx(2.5) - 0.06, -0.6 + k * 0.3, 2.47, 0.06, 0.1, 0.06, MAT["amber"] if not burnt else C, bev=0.015))
    L.append(raw_box(CAB0 + 0.62, 0, CZ1 - 0.01, 0.55, 0.9, 0.05, C, bev=0.02))
    return L


def cargo(burnt=False, door="shut"):
    B, R_, T = (MAT["burn"],) * 3 if burnt else (MAT["box"], MAT["rib"], MAT["roofb"]); K = MAT["black"]; L = []; xm = (BX0 + BX1) / 2; lx = BX1 - BX0; zm = BZ1 - BZ0; rs = random.Random(9)
    for s in (-1, 1):                                        # yan sac: hafif bombeli, sıra kaburgalı
        nx, nz = 60, 24; X, Z = np.meshgrid(np.linspace(BX0, BX1, nx), np.linspace(BZ0, BZ1, nz), indexing="ij")
        Y = s * (BW / 2 - 0.02 - np.abs(fbm(X, Z, 1.1, 3, 21 + s) - 0.5) * (0.16 if burnt else 0.075)); id_ = np.arange(nx * nz).reshape(nx, nz)
        f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1); cx, cz = (X[:-1, :-1] + X[1:, 1:]) / 2, (Z[:-1, :-1] + Z[1:, 1:]) / 2
        k_ = fbm(cx, cz, 1.3, 4, 40 + s) > (0.40 if burnt else 0.2)
        o = raw_mesh("side", np.stack([X, -Y, Z], -1).reshape(-1, 3), f[k_], B, None, True); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.015; L.append(o)
        for k in range(10):
            L.append(raw_box(BX0 + 0.05 + k * (lx - 0.1) / 9, s * (BW / 2 + 0.005), BZ0, 0.05, 0.05, zm, R_, bev=0.01))
        for z in (BZ0 + 0.02, BZ1 - 0.06):
            L.append(raw_box(xm, s * (BW / 2 + 0.01), z - 0.02, lx + 0.04, 0.06, 0.10, R_, bev=0.012))
        if not burnt:
            L.append(raw_box(xm, s * (BW / 2 + 0.016), BZ0 + 0.52, lx, 0.012, 0.12, MAT["sign"]))
    # tavan: oluklu, çökük
    nx, ny = 70, 26; X, Y = np.meshgrid(np.linspace(BX0, BX1, nx), np.linspace(-BW / 2, BW / 2, ny), indexing="ij")
    Z = BZ1 + 0.02 + 0.012 * np.sin(X * 2 * math.pi / 0.3) - np.clip(fbm(X, Y, 0.8, 3, 6) - 0.45, 0, 1) * (0.6 if burnt else 0.22); id_ = np.arange(nx * ny).reshape(nx, ny)
    f = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1); k_ = fbm((X[:-1, :-1]), (Y[:-1, :-1]), 1.0, 4, 77) > (0.42 if burnt else 0.24)
    o = raw_mesh("roof", np.stack([X, -Y, Z], -1).reshape(-1, 3), f[k_], T, None, True); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.015; L.append(o)
    L.append(raw_box(BX1, 0, BZ0, 0.04, BW - 0.04, zm, B)); L.append(raw_box(xm, 0, BZ0 + 0.02, lx - 0.1, BW - 0.16, 0.03, K))
    for y in (-BW / 2 + 0.02, BW / 2 - 0.02):                 # arka çerçeve
        L.append(raw_box(BX0, y, BZ0, 0.08, 0.08, zm, R_, bev=0.012))
    for z in (BZ0 - 0.02, BZ1 - 0.06):
        L.append(raw_box(BX0, 0, z, 0.08, BW, 0.08, R_, bev=0.012))
    # arka kapılar: s=+1 sağ (devrilince altta kalıp yere serilir), s=-1 sol
    ang = {"shut": (0.0, 0.0), "open": (2.1, 0.62)}[door]
    for s, a in ((1, ang[0]), (-1, ang[1])):
        D = [raw_box(0, -s * BW / 4, 0.02, 0.05, BW / 2 - 0.05, zm - 0.1, B, bev=0.012)] + [raw_box(-0.03, -s * (0.1 + q * 0.42), 0.02, 0.03, 0.05, zm - 0.1, R_, bev=0.008) for q in range(3)] + [tube("lockb", [(-0.07, -s * (BW / 2 - 0.16), 0.0), (-0.07, -s * (BW / 2 - 0.16), zm - 0.06)], 0.016, MAT["frame"])]
        h = bpy.data.objects.new("hinge", None); link(h, props_coll); h.location = (BX0 - 0.03, -s * (BW / 2 - 0.03), BZ0); h.rotation_euler = (0, 0, s * a)
        for d in D:
            d.parent = h
        L += D
    return L


def letters():
    """Sol yanda soluk tabela yazısı (yan yatınca göğe bakar)."""
    L = []
    for (t, z, s_) in (("YAŞ SEBZE", BZ0 + 1.30, 0.52), ("MEYVE NAKLİYAT", BZ0 + 0.86, 0.34)):
        for sd in (-1, 1):
            o = text(t, 0, 0, 0, s_, MAT["sign"])
            bpy.context.view_layer.update(); bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; w = max(v.x for v in bb) - min(v.x for v in bb)
            o.location = Vector(((BX0 + BX1) / 2 - (w / 2 if sd > 0 else -w / 2), -sd * (BW / 2 + 0.012), z)); o.rotation_euler = (math.pi / 2, 0, 0 if sd > 0 else math.pi)
            L.append(o)
    return L


def crush(co):
    """Yere vuran sağ ön köşe ezilir, kaporta buruşur, kasa hafif çarpılır."""
    x, y, z = co[:, 0], co[:, 1], co[:, 2]; side = np.clip((-y - 0.2) / 0.9, 0, 1); front = np.clip((x - 2.2) / 1.0, 0, 1); top = np.clip((z - 1.0) / 1.5, 0, 1)
    n1, n2 = fbm(x + 9, z + y * 0.7, 2.6, 3, 5) - 0.5, fbm(x - 4, z - y, 3.4, 3, 8) - 0.5; cabm = np.clip((x - 1.35) / 0.2, 0, 1)
    out = co.copy(); out[:, 0] -= front * (0.10 + 0.34 * side * top + 0.22 * n1) * cabm; out[:, 1] += side * cabm * (0.10 * top + 0.16 * n2) + 0.05 * n1 * cabm; out[:, 2] -= cabm * top * (0.10 * side + 0.16 * n2)
    bx_ = 1 - cabm; out[:, 1] += bx_ * np.clip((z - 1.0) / 2.0, 0, 1) * (0.10 * np.sin((x + 3.3) / 4.5 * math.pi) + 0.05 * n1); return out


def build(parts_, warp=None, name="t"):
    r = baked(parts_, name, warp); drop([o for o in list(props_coll.objects)]); return r


ROOTS = {
    "drive": build(chassis() + cab(lights=True) + cargo() + letters(), None, "drive"),
    "tip": build(chassis() + cab(lights=True, broken=True) + cargo() + letters(), None, "tip"),
    "down": build(chassis() + cab(lights=False, broken=True) + cargo(door="open") + letters(), crush, "down"),
    "burnt": build(chassis(True) + cab(True) + cargo(True, "open"), crush, "burnt"),
}

# ------------------------------------------------------------------ yol: konum (m), yön sapması ve yatış (derece), zaman (sn)
# yön 180 = gara doğru; sola (kameraya) kırar, sağ yanına (kuzeye) devrilir
X1, Y0, Y1, YAW1 = 12.0, -0.55, 0.75, 37.5              # durduğu yer
V0, T_TIP, T_HIT, T_END = 10.6, 0.34, 1.22, 2.36        # hız (m/s), devrilmeye başlama, yere vurma, durma


def motion(t):
    """t anında (x, y, yön, yatış, yükselme, tekerlek açısı, hız). Yolun sonu hep aynı noktadır (oyundaki engel sabit)."""
    vh = 7.4                                              # yere vurduğu andaki hız
    A_ = lambda q: V0 * min(q, T_TIP) + (0 if q <= T_TIP else (lambda u: V0 * u - (V0 - vh) * u * u / (2 * (T_HIT - T_TIP)))(min(q, T_HIT) - T_TIP))
    D = T_END - T_HIT
    B_ = lambda q: 0.0 if q <= T_HIT else vh * D / 2.1 * (1 - (1 - min(1.0, (q - T_HIT) / D)) ** 2.1)      # sürtünerek yavaşlama
    tot = A_(T_HIT) + B_(T_END); go = A_(t) + B_(t)
    q = go / tot; yq = max(0.0, min(1.0, (t - 0.2) / (T_END - 0.55))); ys = yq * yq * (3 - 2 * yq)
    yaw = YAW1 * (0.86 * min(1, ys * 1.25) + 0.14 * ys) if t < T_END else YAW1
    x = X1 + (tot - go) * 0.97; y = Y0 + (Y1 - Y0) * max(0.0, (q - 0.18) / 0.82) ** 1.35
    u = (t - T_TIP) / (T_HIT - T_TIP); k = 2.7; lift = 0.0
    if u <= 0:
        roll = -2.2 * max(0.0, 1 - abs(t - 0.24) / 0.14)      # kırışta yaylar önce ters yana yatar
    elif u < 1:
        roll = 90 * (math.exp(k * u) - 1) / (math.exp(k) - 1)
    else:
        w = t - T_HIT; roll = 90 - 9.5 * abs(math.sin(math.pi * w / 0.27)) * math.exp(-w * 7.5); lift = 0.07 * abs(math.sin(math.pi * w / 0.27)) * math.exp(-w * 9)
    roll_dist = go if t < T_TIP else A_(T_TIP) + V0 * (t - T_TIP)       # boşta kalan tekerlek aynı hızla döner
    return x, y, yaw, roll, lift, -roll_dist / 0.47


DT = 1.0 / 20
KEYS = [("drive",) + motion(0.0) + (0.0,), ("drive",) + motion(0.13) + (0.13,)]
t_ = 0.13 + DT
while t_ < T_HIT + 0.42:
    KEYS.append(("drive" if t_ < T_TIP + 0.12 else ("tip" if t_ < T_HIT - 0.01 else "down"),) + motion(t_) + (t_,)); t_ += DT
while t_ < T_END - 0.05:
    KEYS.append(("down",) + motion(t_) + (t_,)); t_ += 0.15
REST = len(KEYS)
for q in range(4):                 # yatan kamyon: üstte kalan tekerlekler döner (altı bijon: 60 derecede bir aynı görüntü)
    m_ = motion(T_END); KEYS.append(("down",) + m_[:5] + (-math.radians(15 * q), T_END + 0.001 * q))
KEYS.append(("burnt",) + motion(T_END)[:5] + (0.0, 99.0)); BURNT = len(KEYS) - 1
PIV = (0.0, 1.13, 0.06)            # yatışın döndüğü kenar (sağ alt)


def pose_of(x, y, yaw, roll, lift):
    R1 = Matrix.Translation(Vector((PIV[0], -PIV[1], PIV[2]))) @ Matrix.Rotation(math.radians(roll), 4, "X") @ Matrix.Translation(-Vector((PIV[0], -PIV[1], PIV[2])))
    h = math.pi - math.radians(yaw)      # oyunun yönü (x'ten y'ye)
    return Matrix.Translation(Vector((x, -y, lift))) @ Matrix.Rotation(-h, 4, "Z") @ R1


def pose(k):
    return pose_of(*KEYS[k][1:6])


def animate(root, k):
    """Hareket bulanıklığı: k. karenin 1/60 sn öncesi ve sonrası anahtar kare olur, 1/60 sn'lik pozlama ortada."""
    kind, t = KEYS[k][0], KEYS[k][7]; still = k == 0 or k >= REST; h = 1 / 60.0
    root.rotation_mode = "QUATERNION"; qa = None
    if root.animation_data:
        root.animation_data_clear()
    for o in root.children:
        if o.get("whl") and o.animation_data:
            o.animation_data_clear()
    for fr, tt in ((1, t - h), (2, t), (3, t + h)):
        mo = motion(max(0.0, tt)) if k and k < REST else KEYS[k][1:7]
        if k == 0:                       # düz gidiş karesi: yalnız tekerlek döner, gövde keskin kalır
            mo = tuple(mo[:5]) + (motion(max(0.0, tt + h))[5],)
        M_ = pose_of(*mo[:5]); q = M_.to_quaternion()
        if qa is not None and q.dot(qa) < 0:
            q.negate()
        qa = q; root.location = M_.to_translation(); root.rotation_quaternion = q
        root.keyframe_insert("location", frame=fr); root.keyframe_insert("rotation_quaternion", frame=fr)
        for o in root.children:
            if o.get("whl"):
                o.rotation_euler = (0, mo[5], 0); o.keyframe_insert("rotation_euler", frame=fr)
    sc.render.use_motion_blur = k < REST; sc.render.motion_blur_shutter = 0.5; sc.frame_set(2)


def spt(M_, p):
    """Kamyon noktası (oyun y'si) -> yerel sahne metresi."""
    v = M_ @ Vector((p[0], -p[1], p[2])); return (v.x, -v.y, v.z)


# ------------------------------------------------------------------ ışık
sun = link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))); world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn["Background"]; NIGHTS = []


def spot(p, at, e, size, colr, blend=0.6, soft=0.12):
    ld = bpy.data.lights.new("sp", "SPOT"); ld.energy = e * 0.5; ld.color = colr; ld.spot_size = math.radians(size); ld.spot_blend = blend; ld.shadow_soft_size = soft
    o = link(bpy.data.objects.new("sp", ld)); o.location = (p[0], -p[1], p[2]); o.rotation_euler = (o.location - Vector((at[0], -at[1], at[2]))).to_track_quat("Z", "Y").to_euler(); NIGHTS.append(o)


spot((-2.85, -4.4, 5.2), (9.5, -1.0, 0.0), 52000, 46, (1.0, 0.9, 0.74)); spot((-6.9, 5.6, 5.0), (7.5, 3.6, 0.0), 30000, 44, (0.86, 0.93, 1.0)); spot((-6.9, -6.4, 4.4), (4.0, -4.6, 0.0), 11000, 52, (1.0, 0.86, 0.66))
spot((27.5, -5.0, 6.0), (20.0, 1.0, 0.0), 9000, 80, (0.55, 0.66, 1.0), 1.0, 1.5)
sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False; sky.sun_elevation = math.radians(31)
im = bpy.data.images.load(os.path.join(TEX_DIR, "hdri", "moonlit_golf.hdr")); px_ = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4); lum = float((px_[:, 0] * 0.2126 + px_[:, 1] * 0.7152 + px_[:, 2] * 0.0722).mean())
env = wn.new("ShaderNodeTexEnvironment"); env.image = im; tint = wn.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.0; tint.inputs[7].default_value = (0.75, 0.85, 1.25, 1); world.node_tree.links.new(env.outputs[0], tint.inputs[6])


def sun_from(uu, vv, elev):
    d = (uu * Vector((A, A, 0)) + vv * Vector((A, -A, 0))).normalized(); sun.rotation_euler = Vector((d.x * math.cos(elev), d.y * math.cos(elev), math.sin(elev))).to_track_quat("Z", "Y").to_euler()


def mode(md):
    if md == "d":
        sun_from(0.8, 0.6, math.radians(31)); sun.data.energy = 7.0; sun.data.color = (1.0, 0.8, 0.58); sun.data.angle = math.radians(1.0); world.node_tree.links.new(sky.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.17; sc.view_settings.exposure = -0.5
    else:
        sun_from(-0.4, 0.6, math.radians(38)); sun.data.energy = 1.6; sun.data.color = (0.5, 0.62, 1.0); sun.data.angle = math.radians(0.8); world.node_tree.links.new(tint.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.034 / max(lum, 1e-5); sc.view_settings.exposure = -0.95
    for o in NIGHTS:
        o.hide_render = md == "d"
    for inp, dv, nv in common.NIGHT_EMIT:
        inp.default_value = dv if md == "d" else nv


pivot = bpy.data.objects.new("root", None); sc.collection.objects.link(pivot); pivot.rotation_euler = (0, 0, -ROT)
for o in NIGHTS + list(ROOTS.values()):
    o.parent = pivot
me = bpy.data.meshes.new("catch"); me.from_pydata([(-60, -60, 0), (90, -60, 0), (90, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); catcher = bpy.data.objects.new("catch", me); sc.collection.objects.link(catcher); catcher.is_shadow_catcher = True
me.materials.append(mat_simple("tr_gnd", (0.12, 0.115, 0.11), 0.9))
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.use_persistent_data = True
common.render.__globals__["sc"] = sc

want = [int(q) for q in args.frames.split(",")] if args.frames else range(len(KEYS))
if args.part:
    a_, b_ = (int(q) for q in args.part.split("/")); want = [k for k in range(len(KEYS)) if k % b_ == a_]
print("KARE", len(KEYS), "REST", REST, flush=True)
if args.spill:
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "truck_spill.py")).read(), "truck_spill.py", "exec")); sys.exit()
meta = {"scale": args.scale, "frames": [], "t": [], "path": [], "rest": REST, "burnt": BURNT, "spin": [REST + q for q in range(4)], "hit": T_HIT, "tip": T_TIP}
for k in range(len(KEYS)):
    kind, x, y, yaw, roll, lift, wa, t = KEYS[k]; M_ = pose(k); cx, cy = project(x * PX, y * PX, 0)
    pts = [project(*[q * PX for q in spt(M_, (a, b_, c))]) for a in (-4.3 if roll > 80 else -3.55, 3.5) for b_ in (-1.25, 1.35) for c in (0.0, 3.2)]
    sx0, sx1 = math.floor(min(p[0] for p in pts)) - 6, math.ceil(max(p[0] for p in pts)) + 6; sy0, sy1 = math.floor(min(p[1] for p in pts)) - 6, math.ceil(max(p[1] for p in pts)) + 10
    if roll > 60:
        sy1 += 6
    sx0 -= 24                      # gölge payı
    meta["path"].append([x * PX, y * PX, yaw, roll]); meta["t"].append(t); meta["frames"].append({"off": [sx0 - cx, sy0 - cy], "size": [sx1 - sx0, sy1 - sy0]})
    if k not in want:
        continue
    if all(os.path.exists(os.path.join(TMP, "k%d_%s.png" % (k, md))) for md in "nd") and not args.frames:
        continue
    for n_, r_ in ROOTS.items():
        for o in r_.children:
            o.hide_render = n_ != kind
    animate(ROOTS[kind], k)
    for o in [q for q in sc.objects if q.type == "CAMERA"]:
        bpy.data.objects.remove(o)
    setup_camera(sx0, sy0, sx1 - sx0, sy1 - sy0, args.scale)
    for md in ("n", "d"):
        fn = os.path.join(TMP, "k%d_%s.png" % (k, md))
        if os.path.exists(fn) and not args.frames:
            continue
        mode(md); bpy.context.view_layer.update(); render(fn, args.samples)
MF = pose(REST)
g = lambda p: [round(q * PX, 1) for q in spt(MF, p)]
meta["final"] = {"foot": [g((3.35, 1.13, 0)), g((3.35, 1.13, 2.4)), g((1.3, 1.13, 3.1)), g((-3.4, 1.13, 3.1)), g((-3.4, 1.13, 0.0))], "tank": g((0.42, -0.84, 0.62)), "engine": g((2.6, 0.0, 1.0)), "mouth": g((-3.4, 0.4, 2.0)), "out": g((-5.0, 0.6, 2.0)), "cab": g((2.5, 0.0, 1.9)), "axis": [g((3.3, 0.6, 1.4)), g((-3.3, 0.6, 1.4))]}
json.dump(meta, open(os.path.join(TMP, "truck_meta.json"), "w"))
if args.frames or args.part:
    print("DONE"); sys.exit()
# ------------------------------------------------------------------ atlas
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load(fn):
    im_ = bpy.data.images.load(fn); im_.alpha_mode = "CHANNEL_PACKED"; a = np.empty(im_.size[0] * im_.size[1] * 4, np.float32); im_.pixels.foreach_get(a); return a.reshape(im_.size[1], im_.size[0], 4)[::-1]


ims = [(load(os.path.join(TMP, "k%d_d.png" % k)), load(os.path.join(TMP, "k%d_n.png" % k))) for k in range(len(KEYS))]
WA = 4096; x = y = rowh = 0; order = sorted(range(len(ims)), key=lambda q: -ims[q][0].shape[0]); place = {}
for k in order:
    h, w = ims[k][0].shape[:2]
    if x + w > WA:
        x, y, rowh = 0, y + rowh + 2, 0
    place[k] = (x, y); x += w + 2; rowh = max(rowh, h)


def soft(a):
    """Yere düşen gölge kare kenarında kesilmesin: gövde dışındaki yarı saydam yer kenara doğru söner."""
    h, w = a.shape[:2]; e = np.minimum(np.minimum(np.arange(w)[None, :], w - 1 - np.arange(w)[None, :]), np.minimum(np.arange(h)[:, None], h - 1 - np.arange(h)[:, None])) / 95.0
    e = np.clip(e, 0, 1); e = e * e * (3 - 2 * e); body = np.clip((a[..., 3] - 0.93) / 0.07, 0, 1); lit = np.clip(a[..., :3].max(-1) / 0.06, 0, 1); k = np.maximum(body, lit)
    a[..., 3] *= k + (1 - k) * e * 0.82
    return a


HA = (y + rowh + 3) // 4 * 4; dA, nA = np.zeros((HA, WA, 4), np.float32), np.zeros((HA, WA, 4), np.float32)
for k, (d, n) in enumerate(ims):
    x, y = place[k]; h, w = d.shape[:2]; d = d.copy(); n = soft(n.copy()); d[..., 3] = n[..., 3]; dA[y:y + h, x:x + w] = d; nA[y:y + h, x:x + w] = n; meta["frames"][k]["rect"] = [x, y, w, h]
for nm, a in (("truck", dA), ("truck_n", nA)):
    o_ = bpy.data.images.new(nm, WA, HA, alpha=True); o_.alpha_mode = "CHANNEL_PACKED"; o_.pixels.foreach_set(a[::-1].ravel()); o_.filepath_raw = os.path.join(args.out, nm + ".png"); o_.file_format = "PNG"; o_.save()
json.dump(meta, open(os.path.join(args.out, "truck.json"), "w"), indent=1)
print("DONE", WA, HA, flush=True)
