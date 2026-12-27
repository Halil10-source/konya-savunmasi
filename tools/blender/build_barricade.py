"""Son Tren: Haydarpaşa — siper hattı: 5 kademe x 6 yıkım aşaması x 7 bölüm, geçit kapısı ve dikenli tel.

Hattın tamamı (16.1 m) tek parça kurulur: bölümler birbirinin devamıdır, hiçbiri ötekinin tekrarı değildir.
Hurda yığını katı cisim fiziğiyle dökülür; torbalar alttakinin üstüne yayılır (siperkit.Heap). Her yıkım aşaması bir
öncekinin devamıdır: gevşeyen parçalar fizikle devrilir, kırılanlar enkaz bırakır, torbalar patlayıp kumunu döker.
Kademeler: hurda yığını, tahta perde (kazıklı, içi toprak dolgu), kum torbası, beton bariyer, çelik zırh.
Aşama 0 sağlam … 4 dökülmüş, 5 yıkık (geçilir). Ortadaki bölümde tekerlekli geçit kapısı vardır (açılış kareleri g1…g6).
Işık ön sahnenin (build_front.py) gündüz ve gece ışığıyla aynıdır; yere düşen gölge ayrı çizilir (*_sd, *_sn).
Çıktı: --out klasörüne kareler ve barricade.json; tools/pack_barricade.py atlasları kurar.

Kullanım: python build_barricade.py --out KLASÖR --tier hurda [--samples 24] [--stages 0,1] [--segs 0,3] [--modes d,n]  (--modes k: kar maskesi)
          python build_barricade.py --out KLASÖR --tier hurda --ek 4 --stages 0 --segs 0,1,2,3      (hattın harita kenarına uzanan ucu)
          python build_barricade.py --out KLASÖR --tier wire
"""
import sys, os, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")   # ön sahne: daha yatay bakış (üs -30 kalır)
from siper_parts import *
import siper_parts as SP
import siperkit as SK
from siperkit import Heap, put_bag, dusty, dusty_objs, Physics, smooth, _meshes, _blur

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--tier", required=True)
ap.add_argument("--scale", type=float, default=2.0)
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--modes", default="d,n")
ap.add_argument("--stages", default="0,1,2,3,4,5")
ap.add_argument("--segs", default="0,1,2,3,4,5,6")
ap.add_argument("--gate", type=int, default=1)
ap.add_argument("--line", type=int, default=0, help="deneme: hattın tamamını zeminle tek resim çizer")
ap.add_argument("--ek", type=int, default=0, help="hattın güney ucundan harita kenarına uzanan, hasar almayan bölüm sayısı (kare adları 7'den başlar)")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)
SEG = 2.3                 # bölüm boyu (m), hat boyunca (yerel y)
HS = SEG / 2
N, GATE = (args.ek, -9) if args.ek else (7, 3)
K0 = 7 if args.ek else 0  # ilk bölümün hattaki sırası
STAGES = 6
GATE_FRAMES = 6
TIERS = ["hurda", "tahta", "kum", "beton", "celik", "travers", "vagon"]      # son ikisi Eskişehir'in
YC = lambda i: (i + K0 - 3) * SEG
LOOSE = [0.0, 0.12, 0.28, 0.47, 0.70, 1.01]
GY = 0.62                 # geçidin yarı genişliği
WIRE_VARIANTS = 3
T0 = time.time()


def seg_of(y):
    return max(0, min(N - 1, int(math.floor(y / SEG + 3.5)) - K0))


for m_ in list(MAT.values()):
    if m_ not in (MAT["glass"], MAT["fence"], MAT["berm"], MAT["sand"]):
        dusty(m_, dust=0.62, sat=0.66, val=0.74)


# ------------------------------------------------------------------ kayıt
class Item:
    """Siperin bir parçası. pile: fizikle yığıldı (her aşamada serbest), yoksa yerinde çakılı durur, gevşeyince düşer."""
    def __init__(self, seg, root, kind, z, mass=12.0, pile=False, brk=0.35, tough=0.0):
        self.seg, self.root, self.kind, self.z, self.mass, self.pile, self.brk, self.tough = seg, root, kind, z, mass, pile, brk, tough
        self.q = 0.0; self.loose = False; self.gone = False


class Bag:
    def __init__(self, seg, x, y, rz, row, seed, kw):
        self.seg, self.x, self.y, self.rz, self.row, self.seed, self.kw = seg, x, y, rz, row, seed, kw
        self.q = 0.0; self.state = "in"


class Line:
    def __init__(self, tier):
        self.tier = tier
        self.items, self.bags, self.fallen, self.junk = [], [], [], []
        self.wheels = []
        self.coll = bpy.data.collections.new(tier); sc.collection.children.link(self.coll)
        self.rs = random.Random(4100 + TIERS.index(tier) * 77 + 13 * K0)
        self.leaf = None

    # parça ekle: poz (x, y, z, rx, ry, rz)
    def add(self, piece, x, y, z, rx=0.0, ry=0.0, rz=0.0, mass=None, pile=False, brk=0.35, tough=0.0, seg=None):
        root = place(self.coll, piece, (x, y, z, rx, ry, rz))
        bpy.context.view_layer.update()
        dusty_objs([c for c in root.children if c.type == "EMPTY"], dust=0.66, sat=0.55, val=0.68)
        it = Item(seg_of(y) if seg is None else seg, root, piece.kind, z + piece.height * max(0.25, abs(math.cos(ry) * math.cos(rx))) * 0.7,
                  mass or 12.0, pile, brk, tough)
        self.items.append(it)
        return it

    def bagrow(self, row, x, along, y0, y1, skip=0.0, off=0.0, jx=0.025, jr=0.10, **kw):
        st = 0.485 if along else 0.285
        y = y0 + off
        while y < y1:
            if self.rs.random() >= skip:
                yy = y + st / 2 + self.rs.uniform(-0.015, 0.015)
                self.bags.append(Bag(seg_of(yy), x + self.rs.uniform(-jx, jx), yy, (math.pi / 2 if along else 0.0) + self.rs.uniform(-jr, jr) + (math.pi if self.rs.random() < 0.5 else 0), row, self.rs.randint(0, 10 ** 6), kw))
            y += st * self.rs.uniform(0.94, 1.05)

    def rank(self):
        """Dökülme sırası: yüksekteki ve zayıf olan önce; komşular birlikte gider (tepede gedik açılır, tek tek eksilmez)."""
        nz = lambda y: float(fbm(np.array([y + 40.0]), np.array([2.0]), 1.15, 2, 31)[0])
        for i in range(N):
            for lst, key in (([t for t in self.items if t.seg == i], lambda t: 0.62 * t.z / 1.4 + 0.75 * nz(-t.root.location.y)), ([b for b in self.bags if b.seg == i], lambda b: 0.62 * b.row / 9.0 + 0.95 * nz(b.y))):
                lst.sort(key=lambda t: -(key(t) + 0.10 * self.rs.random()) + getattr(t, "tough", 0.0))
                for k, t in enumerate(lst):
                    t.q = k / max(1, len(lst))


# ------------------------------------------------------------------ toprak ve moloz dolgu
BERM = {   # kademe: (çekirdek yüksekliği aşama aşama, çekirdek yarı genişliği, etek yüksekliği aşama aşama, etek yarı genişliği)
    "hurda": ([0.42, 0.40, 0.36, 0.30, 0.24, 0.17], 0.42, [0.17, 0.18, 0.19, 0.20, 0.20, 0.19], 0.98),
    "tahta": ([0.86, 0.80, 0.68, 0.50, 0.34, 0.20], 0.33, [0.13, 0.15, 0.20, 0.25, 0.27, 0.25], 0.95),
    "kum": ([0.05, 0.05, 0.08, 0.13, 0.18, 0.20], 0.40, [0.09, 0.10, 0.13, 0.17, 0.20, 0.20], 1.05),
    "beton": ([0.50, 0.46, 0.40, 0.32, 0.25, 0.18], 0.36, [0.14, 0.15, 0.18, 0.21, 0.23, 0.22], 1.0),
    "celik": ([0.30, 0.28, 0.26, 0.24, 0.20, 0.15], 0.40, [0.10, 0.11, 0.13, 0.16, 0.18, 0.18], 1.0),
    "travers": ([0.80, 0.75, 0.64, 0.48, 0.33, 0.20], 0.32, [0.15, 0.17, 0.21, 0.25, 0.27, 0.25], 1.0),
    "vagon": ([0.34, 0.32, 0.29, 0.25, 0.21, 0.16], 0.40, [0.11, 0.12, 0.14, 0.17, 0.19, 0.19], 1.0),
}


def berm_z(X, Y, tier, st):
    hc, wc, he, we = BERM[tier]
    hc, he = hc[st], he[st]
    # hat boyunca kesintisiz gürültü: tepe çizgisi inişli çıkışlı, etekler düzensiz
    n1 = fbm(Y * 0.9 + 3, Y * 0 + 1.7, 1.0, 4, 71) - 0.5
    n2 = fbm(X + 9, Y, 1.5, 5, 72) - 0.5
    n3 = fbm(X, Y + 5, 5.5, 4, 73) - 0.5
    ax = np.abs(X - 0.06 + 0.35 * n2)
    core = 1 - smooth(wc - 0.05, wc + 0.24 + 0.25 * st / 5, ax)
    skirt = np.clip(1 - (ax / (we * (1 + 0.5 * n1))) ** 2, 0, 1) ** 1.25
    z = hc * (1 + 0.7 * n1 + 0.45 * n2) * core
    z = np.maximum(z, he * (1 + 1.1 * n1 + 0.9 * n2) * skirt) + n3 * 0.10 * np.clip(skirt * 1.6, 0, 1)
    # geçit: tekerleğin temizlediği yol; yıkıldıkça molozla dolar
    g = 1 - smooth(GY - 0.12, GY + 0.10, np.abs(Y))
    z = z * (1 - g * (0.93 if st < 4 else 0.55 if st < 5 else 0.2)) + g * 0.012
    return z - 0.012 * (1 - np.clip(skirt * 3, 0, 1))


def berm_mesh(L, st, heap):
    """Bölüm bölüm zemin ağı; kenarı alfayla haritaya karışır."""
    for i in range(N):
        y0, y1 = YC(i) - HS - (0.30 if i == 0 else 0.03), YC(i) + HS + (0.30 if i == N - 1 else 0.03)
        nu, nv = 86, int((y1 - y0) / 0.028)
        U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
        X, Y = -1.25 + 2.65 * U, y0 + (y1 - y0) * V
        Z = berm_z(X, Y, L.tier, st)
        # kesilen güney yüzü: içi boş kabuk görünmesin, toprak kendi eğimiyle dökülmüş dursun (sağlam komşu üstünü örter)
        m = 7
        k = np.linspace(0, 1, m + 1)[1:]
        zt = np.clip(Z[:, -1:], 0, None)
        n4 = fbm(X[:, -1:] + 3.0 * k, Y[:, -1:] + 5.0 * k, 4.0, 4, 77) - 0.5
        X = np.concatenate([X, np.repeat(X[:, -1:], m, 1)], 1)
        Y = np.concatenate([Y, Y[:, -1:] + (0.02 + 0.26 * zt * k ** 1.3) * (1 + 0.7 * n4)], 1)
        Z = np.concatenate([Z, zt * (1 - k ** 1.5) * (1 + 0.35 * n4 * (1 - k)) - 0.012 * k], 1)
        U = np.concatenate([U, np.repeat(U[:, -1:], m, 1)], 1)
        V = np.concatenate([V, np.ones((V.shape[0], m))], 1)
        id_ = np.arange(X.size).reshape(X.shape)
        o = raw_mesh("berm", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4), MAT["berm"], L.coll, True)
        ed = np.minimum(U, 1 - U) / 0.24
        if i == 0:
            ed = np.minimum(ed, V / 0.12)
        if i == N - 1:
            ed = np.minimum(ed, (1 - V) / 0.12)
        g = 1 - smooth(GY - 0.1, GY + 0.1, np.abs(Y))
        ed = ed * (1 - 0.55 * g * (st < 4))
        fa = o.data.attributes.new("fade", "FLOAT", "POINT")
        hz = Z.copy(); hz[:, -m:] = Z[:, -m - 1:-m]
        fa.data.foreach_set("value", np.clip(np.minimum(ed, np.clip(hz / 0.05, 0.25, 1)), 0, 1).reshape(-1).astype(np.float32))
        L.junk.append((i, o))
    heap.H = np.maximum(heap.H, berm_z(heap.X, heap.Y, L.tier, st))


_ROCK = {}


def rock_obj(rs, s, mats):
    if not _ROCK:
        r2 = random.Random(12)
        _ROCK["m"] = []
        for k in range(26):
            o = hull_mesh(r2, 1.0, MAT["s_conc"], r2.uniform(0.45, 0.9), r2.randint(9, 20))
            bpy.context.scene.collection.objects.link(o)
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(o); me.use_fake_user = True
            _ROCK["m"].append(me)
    o = bpy.data.objects.new("rock", rs.choice(_ROCK["m"]))
    o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = MAT[rs.choice(mats)]
    o.scale = (s, s * rs.uniform(0.7, 1.1), s * rs.uniform(0.6, 1.0))
    return o


def lay(L, o, i, x, y, heap, rz, lift=0.0, tilt=0.25, raise_=0.0):
    """Küçük parçayı alanın eğimine yatırıp bırakır."""
    e = 0.05
    G = lambda: (float(heap.at(x + e, y) - heap.at(x - e, y)) / (2 * e), float(heap.at(x, y + e) - heap.at(x, y - e)) / (2 * e))
    gx, gy = G()
    lim = L.rs.uniform(0.35, 0.95)
    for _ in range(26):         # dik yüzde durmaz: düzlüğe kadar kayar
        g_ = math.hypot(gx, gy)
        if g_ < lim:
            break
        y_ = y - 0.05 * gy / g_
        if abs(y_ - YC(i)) > HS + 0.12 or not -1.3 < x < 1.5:
            break
        x, y = x - 0.05 * gx / g_, y_
        gx, gy = G()
    n = Vector((-gx, gy, 1)).normalized()      # Blender'da y ters
    q = Vector((0, 0, 1)).rotation_difference(n)
    q = q.slerp(Vector((0, 0, 1)).rotation_difference(Vector((0, 0, 1))), 0.25)
    R = q.to_matrix() @ Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(L.rs.uniform(-tilt, tilt), 3, "X") @ Matrix.Rotation(L.rs.uniform(-tilt, tilt), 3, "Y")
    o.rotation_euler = R.to_euler()
    o.location = (x, -y, float(heap.at(x, y)) + lift)
    if o.name not in L.coll.objects:
        L.coll.objects.link(o)
    L.junk.append((i, o))
    return o


def rubble(L, st, heap):
    """Döküntü: iri betondan çakıla kadar taş, tuğla, kıymık, sac, teneke, kâğıt, boş kovan. Aşama arttıkça çoğalır."""
    rs = random.Random(900 + TIERS.index(L.tier) + 13 * K0)
    dens = {"hurda": 1.0, "tahta": 1.1, "kum": 0.55, "beton": 1.5, "celik": 0.9, "travers": 1.9, "vagon": 1.1}[L.tier]
    n = int(N * SEG * (95 + 40 * st) * dens)
    kinds = ("stone", "chunk", "brick", "splinter", "shred", "can", "paper", "casing", "rag")
    wt = {"hurda": (20, 5, 3, 4, 1.6, 1.2, 0.7, 2, 0.8), "tahta": (18, 4, 2.4, 8, 0.4, 0.5, 0.3, 3, 0.3), "kum": (14, 2, 1, 1.6, 0.3, 0.7, 0.3, 7, 0.3),
          "beton": (24, 12, 3, 1, 0.4, 0.4, 0.3, 4, 0.2), "celik": (16, 4, 1.4, 1, 2.2, 0.5, 0.2, 6, 0.2),
          "travers": (44, 2.5, 0.7, 3.5, 0.5, 0.4, 0.2, 3, 0.3), "vagon": (20, 2.5, 1.0, 3, 1.8, 0.5, 0.2, 6, 0.2)}[L.tier]
    for k in range(n):
        y = rs.uniform(Y0 - 0.05, Y1 + 0.05)
        x = rs.gauss(0.08, 0.52 + 0.05 * st)
        big = rs.random()
        rz = rs.uniform(0, 6.28)
        kind = rs.choices(kinds, wt)[0]
        if not -1.2 < x < 1.45 or (abs(y) < GY and st < 4 and rs.random() < 0.93):
            continue
        i = seg_of(y)
        if kind == "stone":
            s = 0.012 + 0.032 * big ** 3 if L.tier != "travers" else 0.018 + 0.022 * big      # balast: hep aynı elekten geçmiş kırma taş
            lay(L, rock_obj(rs, s, ("block", "concrete", "s_conc", "brick" if L.tier != "travers" else "block")), i, x, y, heap, rz, s * 0.2)
        elif kind == "chunk":
            s = 0.04 + 0.10 * big ** 2.5
            lay(L, rock_obj(rs, s, ("s_conc", "concrete", "concrete2", "s_conc")), i, x, y, heap, rz, s * 0.18)
        elif kind == "brick":
            lay(L, cube("brick", rs.uniform(0.09, 0.2), 0.095, 0.055, MAT["brick"], bevel=0.007, jag=0.03, rs=rs), i, x, y, heap, rz, -0.01, 0.4)
        elif kind == "splinter":
            lay(L, cube("splinter", rs.uniform(0.02, 0.07), rs.uniform(0.12, 0.45), 0.016, MAT[rs.choice(WOODS)], color=wood_tint(rs)), i, x, y, heap, rz, 0.0, 0.15)
        elif kind == "shred":
            lay(L, shreds(rs, rs.uniform(0.1, 0.3), rs.uniform(0.08, 0.2), MAT[rs.choice(("s_rust2", "s_tin", "rust"))]), i, x, y, heap, rz, 0.01)
        elif kind == "can":
            o = cyl("can", 0.033, 0.11, MAT["paint_old"], seg=12, color=rs.choice(PAINT_COLS)); lay(L, o, i, x, y, heap, rz, 0.02)
            o.rotation_euler = (1.5708, 0, rz)
        elif kind == "paper":
            lay(L, shreds(rs, 0.13, 0.18, MAT["paper"]), i, x, y, heap, rz, 0.004, 0.1)
        elif kind == "casing":
            o = cyl("casing", 0.006, 0.045, MAT["brass"], seg=6); lay(L, o, i, x, y, heap, rz, 0.006); o.rotation_euler = (1.5708, 0, rz)
        else:
            lay(L, shreds(rs, rs.uniform(0.2, 0.4), rs.uniform(0.15, 0.3), MAT["s_cloth"]), i, x, y, heap, rz, 0.006, 0.1)


# ------------------------------------------------------------------ fizik
def proxy(root):
    """Parçanın dış kabuğu: tek ağ, ortası ağırlık merkezinde."""
    dg = bpy.context.evaluated_depsgraph_get()
    P = []
    for me, mw in _meshes(list(root.children), dg):
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        if n > 40:
            d = np.random.RandomState(1).normal(size=(40, 3))
            co = co[np.unique((co @ d.T).argmax(0))]
        P.append((np.c_[co, np.ones(len(co))] @ np.array(mw).T)[:, :3])
    if not P:                   # boru, tel: sınır kutusu
        P = [np.array([(o.matrix_world @ Vector(q))[:] for q in o.bound_box]) for o in root.children]
    P = np.concatenate(P)
    P = P + np.random.RandomState(2).normal(scale=0.004, size=P.shape)
    c = (P.min(0) + P.max(0)) / 2
    bm = bmesh.new()
    for p in P:
        bm.verts.new(p - c)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
    me = bpy.data.meshes.new("proxy"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("proxy", me); o.location = c
    return o


def heap_collider(heap, F, step=6):
    X, Y, Z = heap.X[::step, ::step], heap.Y[::step, ::step], F[::step, ::step]
    id_ = np.arange(X.size).reshape(X.shape)
    me = bpy.data.meshes.new("env")
    fs = np.stack([id_[:-1, :-1], id_[:-1, 1:], id_[1:, 1:], id_[1:, :-1]], -1).reshape(-1, 4)
    me.from_pydata(np.stack([X, -Y, Z], -1).reshape(-1, 3).tolist(), [], fs.tolist())
    return bpy.data.objects.new("env", me)


def settle(L, active, passive, env, frames=110, walls=()):
    ph = Physics()
    ph.add(env, passive=True, shape="MESH")
    prox = []
    for w in walls:
        ph.add(w, passive=True, shape="BOX", friction=0.2)
    for it in passive:
        ph.add(proxy(it.root), passive=True)
    for it in active:
        p = proxy(it.root); ph.add(p, mass=it.mass); prox.append((it, p, p.matrix_basis.copy()))
    bpy.context.view_layer.update()
    m0 = [Matrix.Translation(p.location) for it, p, _ in prox]
    res = ph.run(frames)
    for (it, p, _), a in zip(prox, m0):
        b = res.get(p.name)
        if b is None:
            continue
        it.root.matrix_basis = b @ a.inverted() @ it.root.matrix_basis
        c = b.translation
        it.z = c.z
        y = -c.y
        if not (-1.45 < c.x < 1.75) or c.z < -0.3 or abs(y - YC(it.seg)) > HS + 0.55 or (it.seg == GATE and it.pile and abs(y) < GY - 0.1 and c.z < 1.0 and not it.loose):
            it.gone = True
    ph.close()
    for it in list(L.items):
        if it.gone:
            kill(L, it)
    bpy.context.view_layer.update()


def kill(L, it):
    for c in list(it.root.children):
        bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.objects.remove(it.root, do_unlink=True)
    L.items.remove(it)


def shard(rs, kind):
    """Kırılan parçadan kalan enkaz."""
    if kind == "wood":
        return cube("splinter", rs.uniform(0.04, 0.17), rs.uniform(0.22, 0.75), 0.028, MAT[rs.choice(WOODS)], color=wood_tint(rs), jag=0.012, rs=rs), 0.02
    if kind == "concrete":
        s = rs.uniform(0.06, 0.22); return rock_obj(rs, s, ("s_conc", "concrete", "concrete2")), s * 0.25
    if kind == "metal":
        return shreds(rs, rs.uniform(0.2, 0.5), rs.uniform(0.16, 0.4), MAT[rs.choice(("s_tin", "s_rust2", "paint_old", "s_steelplate"))], rs.choice(PAINT_COLS)), 0.04
    return shreds(rs, rs.uniform(0.15, 0.3), rs.uniform(0.1, 0.2), MAT["tire"]), 0.03


# ------------------------------------------------------------------ geçit kapısı
def gate_posts(L):
    rs = L.rs
    t = L.tier
    for s in (-1, 1):
        y = s * (GY + 0.07)
        if t in ("hurda", "tahta", "kum"):
            p = post_p(rs, 1.55 + rs.uniform(-0.1, 0.12), 0.085)
        elif t in ("travers", "vagon"):
            p = railpost_p(rs, 1.6 + rs.uniform(-0.05, 0.1))
        else:
            p = ibeam_p(rs, 1.6)
        L.add(p, -0.05, y, -0.05, 0, rs.uniform(-0.03, 0.03), rs.uniform(-0.1, 0.1), mass=40, brk=0.15, tough=0.35, seg=GATE)
        # yan perde: yığını geçitten uzak tutan kalaslar / sac
        for k, zz in enumerate(np.arange(0.24, 1.1, 0.225)):
            pl = Piece([cube("side", rs.uniform(0.85, 1.05), 0.045, 0.2, MAT["creosote" if t == "travers" else rs.choice(WOODS)] if t not in ("celik", "vagon") else MAT["s_rust2"], bevel=0.006, color=wood_tint(rs), loc=(0, 0, -0.1))], 0.2, 0.03, "wood" if t not in ("celik", "vagon") else "metal")
            L.add(pl, -0.04 + rs.uniform(-0.06, 0.06), y + s * 0.10, zz - 0.02, rs.uniform(-0.02, 0.02), rs.uniform(-0.04, 0.04), 0, mass=12, tough=0.2, seg=GATE)


def gate_leaf(L):
    """Tekerlekli kanat: menteşe (0, 0), kapalıyken +y'ye uzanır, dışarı (+x) kaplaması kademeye göre."""
    rs = random.Random(77 + TIERS.index(L.tier))
    t = L.tier
    W, H = 2 * GY - 0.08, 1.18
    r = MAT["darkiron"]
    objs = []
    bar = lambda a, b, rad=0.024, m=r: objs.append(curve_obj("tube", [(p[0], -p[1], p[2]) for p in (a, b)], rad, m))
    for zz in (0.12, 0.62, H):
        bar((0, 0, zz), (0, W, zz))
    for yy in (0.0, W * 0.5, W):
        bar((0, yy, 0.08), (0, yy, H))
    bar((-0.01, 0.02, 0.14), (-0.01, W - 0.02, H - 0.05), 0.02)
    # payanda ve tekerlek: serbest uçta içeri doğru üçgen ayak
    bar((-0.02, W - 0.05, 0.62), (-0.42, W - 0.05, 0.13), 0.022); bar((0, W - 0.05, 0.12), (-0.42, W - 0.05, 0.12), 0.022)
    for xx in (-0.40, -0.02):
        wh = cyl("wheel", 0.085, 0.045, MAT["tire"], seg=18, loc=(xx, -(W - 0.02), 0.085), rot=(1.5708, 0, 0)); objs.append(wh)
        objs.append(cyl("hub", 0.03, 0.055, r, seg=10, loc=(xx, -(W - 0.025), 0.085), rot=(1.5708, 0, 0)))
    inner = []       # kaplama
    def piece(p, x, y, z, rx=0.0, ry=0.0, rz=0.0):
        root = bpy.data.objects.new("gp", None); root.location = (x, -y, z); root.rotation_euler = (rx, ry, rz)
        for o in p.objs:
            o.parent = root; inner.append(o)
        objs.append(root)
    if t == "hurda":
        piece(sheet_p(rs, W * 0.62, H * 0.98, "corr"), 0.05, W * 0.30, 0.08, 0.01, -0.05)
        piece(sheet_p(rs, W * 0.55, H * 0.8, "corr2"), 0.075, W * 0.74, 0.10, -0.04, -0.03)
        piece(cardoor_p(rs), 0.12, W * 0.52, 0.18, 0.05, -0.04)
        for k in range(2):
            piece(mdl("old_tyre", rs, rot=0, tilt=(0, 0), height=0.6, kind="rubber"), 0.22, 0.32 + k * 0.52, 0.02 + 0.5 * k, 0, 0.1, 1.5708)
    elif t == "tahta":
        y = 0.02
        while y < W - 0.04:
            w = min(rs.uniform(0.12, 0.2), W - y)
            piece(plank_p(rs, H * rs.uniform(0.94, 1.12), w, 0.034), 0.045, y + w / 2, 0.06, rs.uniform(-0.015, 0.015), rs.uniform(-0.02, 0.02))
            y += w + 0.006
        for zz in (0.35, 0.95):
            piece(hplank_p(rs, W * 1.02, 0.13, 0.03), 0.085, W / 2, zz, 0, 0, 0)
        for k in range(4):
            piece(stake_p(rs, 0.62), 0.05, 0.14 + k * 0.29, 0.62, 0, 0.95, 0)
    elif t == "travers":
        y = 0.02
        while y < W - 0.04:
            w = min(rs.uniform(0.13, 0.19), W - y)
            piece(plank_p(rs, H * rs.uniform(0.95, 1.08), w, 0.036), 0.045, y + w / 2, 0.06, rs.uniform(-0.012, 0.012), rs.uniform(-0.02, 0.02))
            y += w + 0.006
        for zz in (0.30, 0.86):       # ray tabanından kesilmiş lama kuşaklar
            piece(Piece([cube("lama", 0.012, W * 1.01, 0.09, MAT["rust"], bevel=0.003)] + [cyl("civata", 0.018, 0.02, MAT["darkiron"], seg=6, loc=(0.006, -W / 2 + 0.1 + q * W / 5, 0.045), rot=(0, 1.5708, 0)) for q in range(5)], 0.09, 0.01, "metal"), 0.068, W / 2, zz)
    elif t == "vagon":
        piece(wagonside_p(rs, W, H, "sac", SP.OXIDE[0]), 0.045, W / 2, 0.06, 0, -0.02)
        for k in range(4):
            piece(Piece([cyl("spike", 0.013, 0.34, MAT["rust"], seg=8, r2=0.002)], 0.3, 0.01, "metal"), 0.09, 0.16 + k * 0.28, 0.62 + 0.10 * (k % 2), 0, 1.35, 0)
    elif t == "kum":
        piece(sheet_p(rs, W, H * 0.98, "s_tin"), 0.05, W / 2, 0.07)
        for zz in (0.3, 0.75, 1.12):
            piece(hplank_p(rs, W * 1.02, 0.15, 0.035), 0.085, W / 2, zz)
    elif t == "beton":
        piece(plate_p(rs, W, H * 0.62, "s_steelplate"), 0.05, W / 2, 0.06)
        piece(plate_p(rs, W * 0.96, H * 0.5, "s_rust2", slit=False), 0.075, W / 2, H * 0.52, 0.01)
    else:
        piece(plate_p(rs, W, H, "s_steelplate", slit=True), 0.05, W / 2, 0.06, 0, -0.02)
        for k in range(5):
            piece(Piece([cyl("spike", 0.012, 0.36, MAT["rust"], seg=8, r2=0.002)], 0.3, 0.01, "metal"), 0.07, 0.12 + k * 0.23, 0.55 + 0.12 * (k % 2), 0, 1.35, 0)
    piece(wire_tangle_p(rs, W * 0.95), 0.0, W / 2, H - 0.05)
    root = bpy.data.objects.new("leaf", None)
    for o in objs:
        o.parent = root
    for o in [root] + objs + inner:
        if o.name not in L.coll.objects:
            L.coll.objects.link(o)
    dusty_objs([o for o in inner if o.type == "EMPTY"], dust=0.6, sat=0.55, val=0.68)
    root.location = (0.0, GY - 0.04, 0.0)
    L.leaf = root


def leaf_pose(L, k, st):
    """k: 0 kapalı … GATE_FRAMES tam açık. Hasar arttıkça kanat sarkar."""
    a = -math.radians(96) * (1 - math.cos(math.pi * k / GATE_FRAMES)) / 2 if k else 0.0
    sag = [0, 0.01, 0.03, 0.055, 0.09, 0][st]
    L.leaf.rotation_euler = (sag, (-0.02 * st) if st else 0.0, a)
    L.leaf.location = (0.0, GY - 0.04, -0.01 * st)


# ------------------------------------------------------------------ kademe tasarımları
def spans(rs, lo, hi, wmin, wmax):
    out, y = [], lo
    while y < hi - 0.05:
        w = min(rs.uniform(wmin, wmax), hi - y + 0.12)
        out.append((y + w / 2, w)); y += w
    return out


Y0, Y1 = (YC(0) - HS - 0.4, YC(N - 1) + HS) if args.ek else (-N * HS, N * HS)      # ek, hattın ucunun üstüne biner: arada çentik kalmaz
SIDES = [(Y0, Y1)] if args.ek else [(Y0, -GY - 0.2), (GY + 0.2, Y1)]


def lean(L, x, kinds, wts, hh, ln=-0.72, wmin=0.5, wmax=0.95, tuck=0.0):
    """Düşmana eğimli kaplama: yığına yaslanmış sac, kapı, kalas, levha."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, wmin, wmax):
            k = rs.choices(kinds, wts)[0]
            l_ = ln + J(0.12)
            h = rs.uniform(*hh)
            xx = x + J(0.06)
            if k == "tin":
                L.add(sheet_p(rs, w + 0.12, h, rs.choice(("s_tin", "corr", "corr2"))), xx, cy, 0.02, J(0.09), l_, J(0.14), mass=8, brk=0.2)
            elif k == "door":
                L.add(door_p(rs), xx + 0.12, cy, 0.0, J(0.07), l_ - 0.12, J(0.14), mass=18)
            elif k == "cardoor":
                L.add(cardoor_p(rs), xx, cy, 0.05, J(0.12), l_, J(0.25), mass=20, brk=0.1)
            elif k == "planks":
                y = cy - w / 2
                while y < cy + w / 2:
                    pw = rs.uniform(0.10, 0.22)
                    if rs.random() > 0.08:
                        L.add(plank_p(rs, h * rs.uniform(0.85, 1.25), pw, 0.032), xx + J(0.05), y + pw / 2, 0.0, J(0.09), l_ + J(0.05), J(0.1), mass=7, brk=0.5)
                    y += pw + rs.uniform(0.0, 0.04)
            elif k == "pallet":
                L.add(pallet_p(rs), xx, cy, 0.03, J(0.08), l_, J(0.18), mass=16, brk=0.4)
            elif k == "plate":
                L.add(plate_p(rs, w + 0.06, h, slit=rs.random() < 0.3), xx, cy, 0.0, J(0.03), l_, J(0.05), mass=60, brk=0.05, tough=0.15)
            elif k == "sleepers":
                y = cy - w / 2 + 0.13
                while y < cy + w / 2:
                    if rs.random() > 0.10:
                        L.add(sleeper_p(rs, h * rs.uniform(0.85, 1.2), True), xx + J(0.05), y, 0.0, J(0.07), l_ + J(0.06), J(0.12), mass=45, brk=0.35, tough=0.05)
                    y += rs.uniform(0.27, 0.40)
            elif k in ("lata", "sac"):
                L.add(wagonside_p(rs, w + 0.05, h, "plank" if k == "lata" else "sac"), xx, cy, 0.0, J(0.03), l_, J(0.05), mass=70, brk=0.12, tough=0.12)
            elif k == "container":
                L.add(container_panel_p(rs, w + 0.08, h), xx, cy, 0.0, J(0.04), l_, J(0.07), mass=40, brk=0.05, tough=0.1)


def tier_hurda(L, heap):
    """Fizikle dökülmüş hurda: eşya, lastik, varil, kasa, moloz; önüne yaslanmış saclar."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    big = [lambda: mdl("sofa_02", rs, height=0.7, lie=0.3, kind="wood"), lambda: fridge_p(rs), lambda: mdl("exterior_aircon_unit", rs, part="aircon_unit$", height=0.9, lie=0.2),
           lambda: mdl(rs.choice(("Barrel_01", "Barrel_02", "barrel_03")), rs, height=0.88, lie=0.28), lambda: mdl("wooden_crate_02", rs, height=0.47, kind="wood"),
           lambda: mdl(rs.choice(("Barrel_01", "barrel_03")), rs, height=0.88, lie=0.28), lambda: mdl("wooden_table_02", rs, height=0.7, kind="wood"), lambda: mdl("metal_tool_chest", rs, height=0.8), lambda: mdl("worn_metal_rack", rs, height=1.0)]
    bw = (1.0, 0.8, 1.0, 2.2, 1.4, 2.0, 1.0, 0.7, 0.6)
    mid = [lambda: mdl("old_tyre", rs, tilt=(1.5708, 0), dz=0.09, height=0.18, lie=0.09, kind="rubber")] * 6 + [
        lambda: mdl(rs.choice(("wooden_crate_01", "old_military_crate", "wooden_military_crate")), rs, height=0.35, kind="wood"), lambda: mdl("wooden_crate_01", rs, height=0.35, kind="wood"),
        lambda: pallet_p(rs), lambda: mdl("Television_01", rs, height=0.46), lambda: mdl(rs.choice(("rusted_wheel_rim_01", "rusted_wheel_rim_02")), rs, height=0.15),
        lambda: mdl("metal_trash_can", rs, height=0.6), lambda: mdl("trashbag", rs, kind="rubber"), lambda: mdl("plastic_monobloc_chair_01", rs, height=0.8), lambda: mdl("vintage_suitcase", rs, height=0.4, kind="wood"),
        lambda: mdl("utility_box_02", rs, height=0.6), lambda: mdl("wooden_stool_01", rs, height=0.4, kind="wood"), lambda: mdl("cardboard_box_01", rs, kind="wood")]
    small = [lambda: block_p(rs), lambda: block_p(rs), lambda: plank_p(rs, rs.uniform(0.7, 1.7)), lambda: plank_p(rs, rs.uniform(0.6, 1.3)), lambda: mdl("metal_jerrycan", rs, height=0.4),
             lambda: mdl("can_rusted", rs, scale=1.4), lambda: Piece([rock_obj(rs, rs.uniform(0.09, 0.2), ("s_conc", "concrete"))], 0.2, 0.1, "concrete")]
    heavy = []
    for i in range(N):
        n = 0
        for grp, wt, cnt, z0, dz in ((big, bw, 2 if i != GATE else 0, 0.75, 0.55), (mid, None, 9 if i != GATE else 5, 1.7, 0.27), (small, None, 9 if i != GATE else 4, 4.4, 0.16)):
            for k in range(cnt):
                p = (rs.choices(grp, wt)[0] if wt else rs.choice(grp))()
                y = YC(i) + J(HS - 0.35) if i != GATE else rs.choice((-1, 1)) * rs.uniform(GY + 0.27, HS - 0.05)
                it = L.add(p, J(0.22), y, z0 + k * dz, J(0.5), J(0.5), J(3.1), mass={"rubber": 12, "wood": 16, "metal": 24, "concrete": 22}[p.kind], pile=True, seg=i, brk=0.25 if p.kind != "wood" else 0.5)
                heavy.append(it)
    walls = []
    for s in (-1, 1):
        w = cube("wall", 0.3, N * SEG + 2, 6.5, MAT["iron"]); w.location = (s * (0.60 + 0.15), -(Y0 + Y1) / 2, 0); walls.append(w)
        w = cube("wall", 3.0, 0.3, 6.5, MAT["iron"]); w.location = (0, s * ((Y1 - Y0) / 2 + 0.18) - (Y0 + Y1) / 2, 0); walls.append(w)
        if not args.ek:
            w = cube("wall", 1.6, 0.1, 6.5, MAT["iron"]); w.location = (0, s * (GY + 0.10), 0); walls.append(w)
    post = [it for it in L.items if it not in heavy]
    settle(L, heavy, post, heap_collider(heap, heap.H), 190, walls)
    # duvarlar kalkınca yığın kendi eğimine oturur
    w = [cube("wall", 1.2, 0.1, 1.15, MAT["iron"], loc=(0, s * (GY + 0.10), 0)) for s in (-1, 1) if not args.ek]
    settle(L, [t for t in heavy if not t.gone], post, heap_collider(heap, heap.H), 70, w)
    lean(L, 0.98, ("tin", "door", "cardoor", "planks", "pallet", "gap"), (2.6, 1.0, 1.2, 2.2, 1.0, 2.4), (0.75, 1.2), -0.80)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.5, 1.2):       # yığına saplanmış uzun parçalar
            k = rs.random()
            if k < 0.35:
                L.add(plank_p(rs, rs.uniform(1.0, 1.5), 0.12, 0.05), J(0.3), cy, 0.35, J(0.6), rs.uniform(-0.9, 0.9), J(1), mass=9)
            elif k < 0.55:
                L.add(rebar_p(rs), J(0.3), cy, 0.6, J(0.5), J(0.6), 0, mass=2)
            elif k < 0.7:
                L.add(wire_tangle_p(rs, rs.uniform(0.8, 1.5)), 0.05, cy, float(heap.H.max()) * 0 + 0.85, J(0.1), J(0.1), J(0.2), mass=3)


def tier_tahta(L, heap):
    """Kazık sıraları arasına yatırılmış travers ve kalaslar, içi toprak dolgu; önde eğik kalaslar ve sivri kazıklar."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    for x, top in ((-0.44, (1.0, 1.5)), (0.36, (0.85, 1.2))):
        for a, b in SIDES:
            for cy, w in spans(rs, a, b, 0.55, 0.95):
                h = rs.uniform(*top)
                o = cyl("log", rs.uniform(0.055, 0.085), h, MAT["wood3"], seg=11, r2=rs.uniform(0.045, 0.07), color=wood_tint(rs))
                L.add(Piece([o], h, 0.07, "wood"), x + (0.09 if x > 0 else -0.09) + J(0.02), cy - w / 2 + 0.05, 0, J(0.06), J(0.06), J(3), mass=20, tough=0.12, brk=0.3)
            for row in range(6 if x < 0 else 5):
                y = a - rs.uniform(0, 0.4)
                while y < b:
                    ln_ = min(rs.uniform(1.0, 2.3), b - y + 0.1)
                    if ln_ < 0.3:
                        break
                    k = rs.random()
                    if k < 0.34:       # travers
                        o = cube("sleeper", 0.17, ln_, 0.165, MAT[rs.choice(("s_timber", "wood2", "wood3"))], bevel=0.02, color=wood_tint(rs), jag=0.02, rs=rs)
                    elif k < 0.55:     # tomruk
                        o = cyl("logh", rs.uniform(0.07, 0.09), ln_, MAT["wood3"], seg=11, color=wood_tint(rs), loc=(0, ln_ / 2, 0.085), rot=(1.5708, 0, 0))
                    else:              # kalın tahta
                        o = cube("board", rs.uniform(0.04, 0.06), ln_, rs.uniform(0.15, 0.175), MAT[rs.choice(WOODS)], bevel=0.005, color=wood_tint(rs))
                    L.add(Piece([o], 0.165, 0.09, "wood"), x + J(0.02), y + ln_ / 2, row * 0.168 + J(0.01), J(0.018), J(0.05), J(0.03), mass=24, brk=0.45)
                    y += ln_ + rs.uniform(0.0, 0.07)
    lean(L, 0.98, ("planks", "pallet", "door", "tin", "gap"), (5, 1.1, 0.7, 0.8, 2.0), (0.8, 1.2), -0.80)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.30, 0.55):
            if rs.random() < 0.85:
                L.add(stake_p(rs, rs.uniform(0.85, 1.35)), 0.40 + J(0.06), cy, 0.10 + J(0.05), J(0.22), rs.uniform(0.62, 1.0), J(0.2), mass=6, brk=0.55)
        for cy, w in spans(rs, a, b, 0.7, 1.4):
            k = rs.random()
            if k < 0.45:
                L.add(plank_p(rs, rs.uniform(1.0, 1.25), 0.14, 0.06), -0.95, cy, 0, J(0.08), rs.uniform(0.45, 0.62), J(0.1), mass=9)
            elif k < 0.7:
                L.add(mdl(rs.choice(("wooden_crate_01", "wooden_military_crate", "wooden_bucket_01", "metal_toolbox")), rs, rot=1.5708 + J(0.4), height=0.4, kind="wood"), -0.85, cy, 0, mass=15)
            if rs.random() < 0.55:       # dolgunun üstünde ezik eşya
                L.add(mdl(rs.choice(("old_tyre", "old_tyre", "rusted_wheel_rim_01")), rs, tilt=(1.5708, 0), dz=0.09, height=0.18, kind="rubber"), J(0.08), cy, 0.84, J(0.2), J(0.2), J(3), mass=12, seg=seg_of(cy))
    for a, b in SIDES:
        L.bagrow(4, -0.18, False, a, b, 0.55)
        L.bagrow(5, 0.05, True, a, b, 0.6)
        L.bagrow(0, 0.86, True, a, b, 0.45)


def tier_kum(L, heap):
    """Dar örgülü torba set: kafa ve boy sıraları, dışa eğimli; arkada oluklu sac istinat, dipte toprak."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    rows = [((-0.42, 0), (0.08, 0), (0.56, 0)), ((-0.52, 1), (-0.22, 1), (0.20, 0), (0.62, 1)), ((-0.36, 0), (0.12, 0), (0.54, 1)), ((-0.46, 1), (-0.16, 1), (0.24, 0)),
            ((-0.33, 0), (0.12, 0), (0.44, 1)), ((-0.40, 1), (-0.10, 1), (0.19, 1)), ((-0.27, 0), (0.12, 1)), ((-0.30, 1), (-0.01, 1)), ((-0.17, 0),)]
    for a, b in SIDES:
        for r, row in enumerate(rows):
            for x, al in row:
                L.bagrow(r, x, al, a, b, skip=0.0 if r < 6 else 0.05, off=rs.uniform(-0.15, 0.05))
        cy = a + rs.uniform(0.3, 0.6)       # üstte mazgal araları: kısa torba öbekleri
        while cy < b - 0.3:
            ln_ = rs.uniform(0.5, 1.1)
            L.bagrow(9, -0.15, rs.random() < 0.5, cy, min(cy + ln_, b), jr=0.2)
            if rs.random() < 0.5:
                L.bagrow(10, -0.13, True, cy + 0.1, min(cy + ln_ - 0.1, b), jr=0.2)
            cy += ln_ + rs.uniform(0.35, 0.7)
        for cy, w in spans(rs, a, b, 0.75, 1.05):
            L.add(post_p(rs, rs.uniform(1.0, 1.35), 0.05), -0.80, cy - w / 2, 0, J(0.06), rs.uniform(0.0, 0.08), 0, mass=14, tough=0.1)
            if rs.random() < 0.55:
                L.add(sheet_p(rs, w + 0.08, rs.uniform(0.65, 0.95), rs.choice(("s_tin", "corr", "corr2"))), -0.74, cy, 0.0, J(0.03), rs.uniform(0.0, 0.08), 0, mass=9, brk=0.1)
            else:
                for j in range(4):
                    L.add(hplank_p(rs, w + 0.08, 0.2), -0.75, cy, 0.22 + j * 0.22, J(0.03), 0.04, 0, mass=8)
        for cy, w in spans(rs, a, b, 1.1, 2.2):
            L.add(mdl(rs.choice(("ammo_box", "wooden_military_crate", "metal_jerrycan_green", "old_military_crate")), rs, rot=1.5708 + J(0.5), height=0.35, kind="wood"), -1.02, cy, 0, mass=14)
        for cy, w in spans(rs, a, b, 0.5, 1.4):
            if rs.random() < 0.7:
                L.bags.append(Bag(seg_of(cy), rs.uniform(0.92, 1.15), cy, rs.uniform(0, 3), 0, rs.randint(0, 99999), {"full": rs.uniform(0.35, 0.8), "press": 0.7, "droop": 0.1}))


def tier_beton(L, heap):
    """Yol bariyerleri ve kırık döşemeler, arası moloz dolgu; üstünde yer yer torba, içinden çıkan demirler."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    for a, b in SIDES:
        y = a
        while y < b - 0.3:
            nm = "concrete_road_barrier" if rs.random() < 0.7 else "concrete_road_barrier_02"
            k = min(1.0, max(0.42, (b - y) / 1.56))
            p = mdl(nm, rs, rot=1.5708 + (math.pi if rs.random() < 0.5 else 0), height=0.83, lie=0.32, kind="concrete")
            p.objs[0].scale = (k, 1.0, 1.06)
            L.add(p, 0.26 + J(0.08), y + 1.56 * k / 2, 0, J(0.03), J(0.09), J(0.10), mass=300, brk=0.35, tough=0.25)
            y += 1.56 * k + rs.uniform(0.0, 0.08)
        for cy, w in spans(rs, a, b, 0.7, 1.2):          # arkada dikine gömülü döşeme parçaları
            slab(L, -0.44 + J(0.05), cy, 0.38, w + 0.1, rs.uniform(0.9, 1.25), rs.uniform(-0.10, 0.10), J(0.12), 0.12)
        for cy, w in spans(rs, a, b, 0.55, 1.0):         # önde eğik yaslanmış kırık döşemeler
            if rs.random() < 0.72:
                slab(L, 0.98 + J(0.06), cy, 0.40, w + 0.18, rs.uniform(0.7, 1.05), -0.85 + J(0.14), J(0.2), 0.11)
        for cy, w in spans(rs, a, b, 0.35, 0.8):
            if rs.random() < 0.6:
                L.add(rebar_p(rs), J(0.45), cy, 0.55, J(0.5), J(0.6), 0, mass=2, brk=0.0)
            if rs.random() < 0.35:
                L.add(block_p(rs), J(0.15) - 0.1, cy, 0.62, J(0.4), J(0.4), J(3), mass=14, brk=0.5)
        cy = a + 0.2
        while cy < b - 0.3:
            ln_ = rs.uniform(0.6, 1.0)
            for r, (x, al) in enumerate(((0.24, 0), (0.20, 1), (0.22, 0))):
                L.bagrow(5 + r, x, al, cy, min(cy + ln_ - r * 0.12, b), 0.05, jr=0.18)
            cy += ln_ + rs.uniform(0.7, 1.5)
        L.bagrow(5, -0.44, False, a, b, 0.6)
        L.bagrow(6, -0.42, True, a, b, 0.7)
        for cy, w in spans(rs, a, b, 1.2, 2.4):
            L.add(mdl(rs.choice(("old_tyre", "cement_bag", "ammo_box", "metal_toolbox")), rs, tilt=(0, 0), rot=J(3), height=0.2, kind="rubber"), -0.92, cy, 0, mass=12)


def slab(L, x, y, zc, w, h, ry, rz, t):
    rs = L.rs
    o = broken_slab("slab", (0, 0, 0), w, h, t, (0, 0, 0), MAT["s_conc"], rs.randint(1, 9999), MAT["s_rust2"], 0.18, props_coll, 6)
    if o is None:
        return
    kids = [q for q in bpy.data.objects if q.parent is o]
    M_ = Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
    for q in [o] + kids:
        q.parent = None; q.matrix_world = Matrix.Translation((0, 0, h / 2 - 0.05)) @ M_ @ q.matrix_basis
        props_coll.objects.unlink(q)
    L.add(Piece([o] + kids, h, 0.07, "concrete"), x, y, 0.0, rs.uniform(-0.05, 0.05), ry, rz, mass=130, brk=0.45, tough=0.1)


def tier_celik(L, heap):
    """I-profil iskelete bindirilmiş paslı zırh levhaları; üst yaka mazgallı, arkada torba, önde kirpi ve kazık demirler."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.8, 1.05):
            L.add(ibeam_p(rs, rs.uniform(1.25, 1.55)), -0.10, cy - w / 2 + 0.08, 0, J(0.03), J(0.04), J(0.06), mass=60, tough=0.35, brk=0.0)
            L.add(ibeam_p(rs, 1.25), -0.98, cy - w / 2 + 0.16, 0, J(0.02), 0.72, 0, mass=55, tough=0.2, brk=0.0)
    lean(L, 0.84, ("plate", "container"), (6, 1.3), (1.08, 1.34), -0.66, 0.7, 1.35)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.6, 1.1):
            if rs.random() < 0.8:
                L.add(plate_p(rs, w - 0.02, rs.uniform(0.40, 0.58), slit=False), 0.05 + J(0.03), cy, 0.88 + J(0.04), J(0.05), -0.28 + J(0.08), J(0.06), mass=35, brk=0.05)
        for r, (x, al, sk) in enumerate(((-0.44, 0, 0), (-0.50, 1, 0.0), (-0.40, 0, 0.05), (-0.42, 1, 0.12), (-0.36, 0, 0.2), (-0.36, 1, 0.45))):
            L.bagrow(r + 1, x, al, a, b, sk)
        for cy, w in spans(rs, a, b, 1.5, 2.6):
            L.add(hedgehog_p(rs), rs.uniform(1.08, 1.22), cy, 0, 0, 0, J(3), mass=90, tough=0.3, brk=0.0)
        L.bagrow(0, 0.98, True, a, b, 0.5)
        for cy, w in spans(rs, a, b, 0.4, 0.9):          # kaynaklı demir dikenler
            L.add(Piece([cyl("spike", 0.013, 0.55, MAT["rust"], seg=8, r2=0.002)], 0.4, 0.01, "metal"), 0.40 + J(0.1), cy, 0.62 + J(0.08), J(0.2), 1.15 + J(0.15), 0, mass=3)
        for cy, w in spans(rs, a, b, 1.6, 3.0):
            L.add(mdl(rs.choice(("ammo_box", "wooden_military_crate", "metal_toolbox")), rs, rot=J(3), height=0.35), -0.86, cy, 0, mass=14)
            if rs.random() < 0.6:
                L.add(wire_tangle_p(rs, rs.uniform(1.0, 1.7)), 0.0, cy, 1.30, 0, 0, J(0.06), mass=3)


def clear_wheels(L):
    """Teker takımının üstüne binen etek torbaları kalkar."""
    L.bags = [b for b in L.bags if not (b.x > 0.6 and any(abs(b.y - w) < 0.95 for w in L.wheels))]


def tier_travers(L, heap):
    """Sökülmüş traverslerden sandık duvar: boyuna ve enine sıralar, içi balast; ray kazıklar tutar. Önde yaslanmış traversler,
    verev kesilmiş raylar, sökülmüş teker takımları."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    for a, b in SIDES:
        for x, top in ((-0.60, (1.15, 1.45)), (0.52, (0.95, 1.2))):
            for cy, w in spans(rs, a, b, 0.8, 1.15):
                L.add(railpost_p(rs, rs.uniform(*top)), x + J(0.02), cy - w / 2 + 0.06, 0, J(0.04), J(0.05), J(0.25), mass=70, tough=0.25, brk=0.0)
        z = 0.0
        for row in range(6):
            if row % 2 == 0:             # boyuna
                for x in (-0.44, 0.34):
                    y = a - rs.uniform(0, 0.5)
                    while y < b:
                        ln_ = min(rs.uniform(1.15, 1.85), b - y + 0.08)
                        if ln_ < 0.35:
                            break
                        if not (row == 4 and rs.random() < 0.14):
                            L.add(sleeper_p(rs, ln_), x + J(0.025), y + ln_ / 2, z + J(0.006), J(0.010), J(0.03), J(0.022), mass=60, brk=0.28, tough=0.05)
                        y += ln_ + rs.uniform(0.0, 0.06)
            else:                        # enine: başları iki yüzden taşar
                for cy, w in spans(rs, a + 0.12, b - 0.05, 0.42, 0.78):
                    if not (row == 5 and rs.random() < 0.30):
                        L.add(sleeper_p(rs, rs.uniform(1.0, 1.28)), -0.05 + J(0.07), cy, z + J(0.006), J(0.02), J(0.012), 1.5708 + J(0.10), mass=45, brk=0.30)
            z += 0.157
        for cy, w in spans(rs, a, b, 1.2, 2.1):         # tepede ray parçaları
            if rs.random() < 0.8:
                L.add(railbar_p(rs, min(1.8, w * rs.uniform(0.8, 1.05))), rs.choice((-0.30, 0.02, 0.24)) + J(0.05), cy, 0.94, J(0.03), J(0.25), J(0.10), mass=55, brk=0.0)
    lean(L, 0.98, ("sleepers", "lata", "tin", "gap"), (6, 0.7, 0.6, 1.6), (0.95, 1.30), -0.82)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.55, 1.05):       # düşmana çevrilmiş kesik raylar
            if rs.random() < 0.8:
                L.add(railpost_p(rs, rs.uniform(1.05, 1.45), 0.22), 0.42 + J(0.06), cy, 0.12 + J(0.05), J(0.16), rs.uniform(0.78, 1.05), J(0.15), mass=30, brk=0.0, tough=0.05)
        for cy, w in spans(rs, a, b, 2.2, 3.4):
            if w > 1.6 and rs.random() < 0.62:
                L.wheels.append(cy)
                L.add(wheelset_p(rs), 1.02 + J(0.05), cy, 0.0, 0, 0, J(0.10), mass=300, tough=0.35, brk=0.0)
        for cy, w in spans(rs, a, b, 0.9, 1.8):         # siperin içinde
            k = rs.random()
            if k < 0.35:
                L.add(mdl(rs.choice(("wooden_crate_01", "wooden_military_crate", "metal_toolbox", "ammo_box")), rs, rot=1.5708 + J(0.4), height=0.35, kind="wood"), -0.98, cy, 0, mass=15)
            elif k < 0.6:
                L.add(sleeper_p(rs, rs.uniform(0.8, 1.2)), -0.95, cy, 0, 0, 0, J(0.2), mass=40)
        L.bagrow(6, -0.30, False, a, b, 0.50)
        L.bagrow(7, -0.10, True, a, b, 0.62)
        L.bagrow(0, 0.92, True, a, b, 0.6)
    clear_wheels(L)


def tier_vagon(L, heap):
    """Ray kazıklara perçinlenmiş yük vagonu yanları; üstte bindirme sac, arkada torba, önde teker takımları ve tamponlar."""
    rs = L.rs
    J = lambda a: rs.uniform(-a, a)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.8, 1.05):
            L.add(railpost_p(rs, rs.uniform(1.30, 1.60)), -0.08, cy - w / 2 + 0.08, 0, J(0.03), J(0.04), J(0.08), mass=70, tough=0.35, brk=0.0)
            L.add(railpost_p(rs, 1.25), -0.98, cy - w / 2 + 0.16, 0, J(0.02), 0.72, 0, mass=60, tough=0.2, brk=0.0)
    lean(L, 0.84, ("sac", "lata"), (3, 2.4), (1.10, 1.32), -0.66, 0.95, 1.65)
    for a, b in SIDES:
        for cy, w in spans(rs, a, b, 0.7, 1.3):          # üst yaka: bindirilmiş saclar
            r = rs.random()
            if r < 0.55:
                L.add(wagonside_p(rs, w - 0.02, rs.uniform(0.40, 0.55), "sac"), 0.04 + J(0.03), cy, 0.90 + J(0.04), J(0.04), -0.26 + J(0.07), J(0.05), mass=35, brk=0.05)
            elif r < 0.85:
                L.add(plate_p(rs, w - 0.02, rs.uniform(0.40, 0.55), "s_rust2", slit=False), 0.04 + J(0.03), cy, 0.90 + J(0.04), J(0.05), -0.28 + J(0.08), J(0.06), mass=35, brk=0.05)
        for r, (x, al, sk) in enumerate(((-0.44, 0, 0), (-0.50, 1, 0.0), (-0.40, 0, 0.05), (-0.42, 1, 0.12), (-0.36, 0, 0.2), (-0.36, 1, 0.45))):
            L.bagrow(r + 1, x, al, a, b, sk)
        for cy, w in spans(rs, a, b, 0.9, 1.7):           # sırtta boydan boya raylar
            if rs.random() < 0.6:
                L.add(railbar_p(rs, w), -0.02 + J(0.03), cy, 1.27 + J(0.03), J(0.03), 0.3 + J(0.3), J(0.03), mass=50, brk=0.0)
        for cy, w in spans(rs, a, b, 1.9, 2.9):
            k = rs.random()
            if w > 1.6 and k < 0.6:
                L.wheels.append(cy)
                L.add(wheelset_p(rs), 1.10 + J(0.04), cy, 0, 0, 0, J(0.08), mass=300, tough=0.35, brk=0.0)
            else:
                L.add(hedgehog_p(rs), 1.15, cy, 0, 0, 0, J(3), mass=90, tough=0.3, brk=0.0)
        for cy, w in spans(rs, a, b, 1.3, 2.4):
            if rs.random() < 0.5:
                L.add(buffer_p(rs), 0.62 + J(0.05), cy, 0.42 + J(0.06), J(0.1), J(0.12), J(0.15), mass=60, brk=0.0)
        L.bagrow(0, 0.98, True, a, b, 0.6)
        for cy, w in spans(rs, a, b, 0.55, 1.5):          # verev kesik ray dikenler: seyrek, her biri başka boyda
            if rs.random() < 0.78:
                L.add(railpost_p(rs, rs.uniform(0.55, 1.10), rs.uniform(0.12, 0.26)), 0.30 + J(0.10), cy + J(0.12), 0.58 + J(0.16), J(0.34), 1.08 + J(0.24), J(0.3), mass=22, brk=0.0)
        for cy, w in spans(rs, a, b, 1.6, 3.0):
            L.add(mdl(rs.choice(("ammo_box", "wooden_military_crate", "metal_toolbox")), rs, rot=J(3), height=0.35), -0.86, cy, 0, mass=14)
            if rs.random() < 0.5:
                L.add(wire_tangle_p(rs, rs.uniform(1.0, 1.7)), 0.0, cy, 1.32, 0, 0, J(0.06), mass=3)
    clear_wheels(L)


# ------------------------------------------------------------------ aşama kurma
def clear_junk(L):
    for i, o in L.junk:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            (bpy.data.meshes if isinstance(me, bpy.types.Mesh) else bpy.data.curves).remove(me)
    L.junk = []


def advance(L, st, heap):
    """Bir önceki aşamadan bu aşamaya: gevşeyenleri it, kır, devir; fizikle oturt."""
    rs = random.Random(6000 + TIERS.index(L.tier) * 10 + st)
    act, new = [], []
    for it in list(L.items):
        if it.loose or it.q >= LOOSE[st]:
            continue
        if rs.random() < it.brk * (0.5 + 0.25 * st):
            c = it.root.matrix_basis.translation
            for _ in range(rs.randint(2, 5)):
                L.fallen.append(("shard", it.seg, c.x + rs.uniform(-0.35, 0.45), -c.y + rs.uniform(-0.4, 0.4), it.kind, rs.randint(0, 99999)))
            kill(L, it)
            continue
        it.loose = True
        d = -1 if rs.random() < 0.55 else 1
        k = rs.uniform(0.10, 0.30)
        piv = Matrix.Translation(it.root.matrix_basis.translation)
        it.root.matrix_basis = Matrix.Translation((d * k, rs.uniform(-0.08, 0.08), 0.05)) @ piv @ Matrix.Rotation(d * rs.uniform(0.2, 0.55), 4, "Y") @ Matrix.Rotation(rs.uniform(-0.25, 0.25), 4, "X") @ piv.inverted() @ it.root.matrix_basis
        new.append(it)
    bpy.context.view_layer.update()
    nxt = LOOSE[min(st + 1, STAGES - 1)]
    act = [it for it in L.items if it.loose or (it.pile and it.q < nxt)]      # altı boşalan komşular da kayar, gerisi yerinde durur
    ids = {id(it) for it in act}
    pas = [it for it in L.items if id(it) not in ids]
    if new:
        # torba yığını da engeldir
        settle(L, act, pas, heap_collider(L.solid, L.solid.H, 3), 80)
    mid = lambda i, y: abs(y - (Y0 + (i + 0.5) * SEG))
    if st == 5:                  # yarık: bölümün ortası çiğnenip yere inmiş, kum iki yana dağılmış
        for b in L.bags:
            if b.state != "out" and mid(b.seg, b.y) < 0.74 + rs.uniform(-0.14, 0.14):
                b.state = "out"
                if b.row <= 0 and rs.random() < 0.30:
                    L.fallen.append(("bag", b.seg, b.x + rs.uniform(-0.2, 0.2), b.y, rs.uniform(0.2, 0.4), rs.randint(0, 99999)))
                elif rs.random() < 0.06:
                    L.fallen.append(("sand", b.seg, b.x, b.y, rs.uniform(0.22, 0.4), rs.randint(0, 99999)))
        L.fallen = [f for f in L.fallen if f[0] != "bag" or mid(f[1], f[3]) > 0.62 or f[4] < 0.45 or rs.random() < 0.22]
    for b in L.bags:
        if b.state == "in" and b.q < LOOSE[st]:
            if b.row <= 0 or (st == 5 and b.row <= 1 and rs.random() < 0.55):
                b.state = "slump"; b.kw = dict(b.kw, full=b.kw.get("full", 1.0) * rs.uniform(0.35, 0.75), press=0.7, droop=0.1); b.rz += rs.uniform(-0.4, 0.4)
                continue
            b.state = "out"
            r = rs.random()
            back = b.x < 0.05 and rs.random() < 0.6
            fx = -rs.uniform(0.80, 1.22) if back else rs.uniform(0.72, 1.40)
            if r < 0.13:             # patladı: kumu dibe aktı, boş çuval kaldı
                L.fallen.append(("sand", b.seg, fx * 0.86, b.y + rs.uniform(-0.15, 0.15), rs.uniform(0.18, 0.36), rs.randint(0, 99999)))
                L.fallen.append(("bag", b.seg, fx, b.y + rs.uniform(-0.3, 0.3), 0.26, rs.randint(0, 99999)))
            elif r < 0.17:           # kumu gediğin içinde kaldı
                L.fallen.append(("sand", b.seg, b.x, b.y, rs.uniform(0.16, 0.26), rs.randint(0, 99999)))
            elif r < 0.50:
                L.fallen.append(("bag", b.seg, fx, b.y + rs.uniform(-0.35, 0.35), rs.uniform(0.6, 1.0), rs.randint(0, 99999)))


def sand_pile(L, i, x, y, r, seed, heap):
    U, T = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 2 * np.pi, 34), indexing="ij")
    q = 1 + 0.35 * (fbm(np.cos(T) + 2, np.sin(T) + 2, 1.4, 3, seed % 97) - 0.5) * 2
    X, Y = x + U * r * q * np.cos(T), y + U * r * q * np.sin(T)
    B = heap.at(X, Y, L.soft)
    top = np.maximum(B, float(B[0].mean()) * 0.4 + 0.6 * B)
    Z = top + 0.24 * r * np.clip(1 - U ** 1.15, 0, 1) + (fbm(X, Y, 9.0, 3, 4) - 0.5) * 0.02 - 0.015 * U ** 3
    id_ = np.arange(U.size).reshape(U.shape)
    o = raw_mesh("sandpile", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4), MAT["sand"], L.coll, True)
    L.junk.append((i, o))
    wi = heap.window(x, y, r * 1.3)
    d = np.hypot(heap.X[wi] - x, heap.Y[wi] - y) / r
    heap.H[wi] = np.maximum(heap.H[wi], np.where(d < 1, heap.at(heap.X[wi], heap.Y[wi], L.soft) + 0.24 * r * (1 - np.clip(d, 0, 1) ** 1.15), -9))


def build_stage(L, st):
    clear_junk(L)
    heap = Heap(-1.7, 2.0, Y0 - 0.5, Y1 + 0.5, 0.025)
    berm_mesh(L, st, heap)
    if st == 0:
        L.solid = None
        if not args.ek:
            gate_posts(L)
        {"hurda": tier_hurda, "tahta": tier_tahta, "kum": tier_kum, "beton": tier_beton, "celik": tier_celik, "travers": tier_travers, "vagon": tier_vagon}[L.tier](L, heap)
        if not args.ek:
            gate_leaf(L)
        L.rank()
    else:
        advance(L, st, heap)
    bpy.context.view_layer.update()
    heap.raster([c for it in L.items for c in it.root.children])
    L.soft = _blur(heap.H, 2)
    rubble(L, st, heap)
    bg = []
    for b in L.bags:
        if b.state != "out":
            o = put_bag(heap, b.x, b.y, b.rz, random.Random(b.seed), L.coll, **b.kw)
            if o is not None:
                L.junk.append((b.seg, o)); bg.append(o)
    # sonraki aşamanın çarpışma zemini: toprak ve torbalar (parçaların kendisi ayrı cisimdir)
    h2 = Heap(-1.7, 2.0, Y0 - 0.5, Y1 + 0.5, 0.05)
    h2.H = np.maximum(h2.H, berm_z(h2.X, h2.Y, L.tier, min(5, st + 1)))
    if bg:
        bpy.context.view_layer.update(); h2.raster(bg)
    L.solid = h2
    L.soft = _blur(heap.H, 2)
    for f in L.fallen:
        if f[0] == "sand":
            sand_pile(L, f[1], f[2], f[3], f[4], f[5], heap)
    L.soft = _blur(heap.H, 2)
    for f in L.fallen:
        r2 = random.Random(f[5])
        x, y = max(-1.25, min(1.45, f[2])), f[3]
        if abs(y) < GY + 0.1 and st < 4:       # geçit açık kalır
            y = math.copysign(GY + 0.25 + 0.2 * r2.random(), y)
        if f[0] == "bag":
            o = put_bag(heap, x, y, r2.uniform(0, 3.14), r2, L.coll, full=f[4], press=0.65, droop=0.12)
            if o is not None:
                L.junk.append((f[1], o))
        elif f[0] == "shard":
            o, lf = shard(r2, f[4]); lay(L, o, f[1], x, y, heap, r2.uniform(0, 6.28), lf)
    if L.leaf:
        for o in L.leaf.children_recursive:
            o.hide_render = st >= 5
        leaf_pose(L, 0, st)
    print("kuruldu", L.tier, st, len(L.items), "parça", sum(b.state != "out" for b in L.bags), "torba", len(L.fallen), "düşen", "%.0fs" % (time.time() - T0), flush=True)


def knife_rest(coll, rd, open_, stage):
    """At (chevaux-de-frise): boyuna kalas, iki ucunda çapraz ayak, üstüne sarılı dikenli tel. Açıkken yana, içeri çekilir."""
    root = bpy.data.objects.new("knife", None)
    objs = []
    ln = 1.24
    objs.append(cyl("beam", 0.035, ln, MAT["wood3"], seg=9, loc=(0, ln / 2, 0.56), rot=(1.5708, 0, 0), color=(0.6, 0.55, 0.5)))
    for yy in (-0.5, 0.5):
        for s_ in (-1, 1):
            objs.append(cyl("leg", 0.03, 1.15, MAT["wood3"], seg=8, loc=(-s_ * 0.40, yy + s_ * 0.03, 0.0), rot=(0, s_ * 0.78, 0), color=(0.55, 0.5, 0.45)))
    for k in range(3):
        pts = [((0.30 - 0.05 * k) * math.cos(a) + rd.uniform(-0.02, 0.02), -0.6 + 1.2 * a / 28.0 + 0.03 * k, 0.56 + (0.30 - 0.05 * k) * math.sin(a)) for a in np.linspace(0, 28, 150)]
        objs.append(curve_obj("wire", pts, 0.0055, MAT["wire"]))
        for q in pts[::5]:
            objs.append(cube("barb", 0.032, 0.007, 0.007, MAT["wire"], loc=q, rot=(rd.uniform(0, 3), rd.uniform(0, 3), rd.uniform(0, 3))))
    for o in objs:
        o.parent = root
    for o in [root] + objs:
        coll.objects.link(o)
    if open_:
        root.location = (-0.35, -1.02, 0.0); root.rotation_euler = (0, 0, 1.1)
    elif stage == 2:
        root.rotation_euler = (0.1, 0.5, 0.25)


def build_wire(stage, variant):
    """Concertina dikenli tel: helis bobin + kazıklar. Hasarda bobin ezilir, kopar, kazıklar devrilir."""
    coll = bpy.data.collections.new("wire_%d_%d" % (stage, variant))
    sc.collection.children.link(coll)
    rd = random.Random(9000 + stage * 10 + variant)
    R = 0.42 * rd.uniform(0.9, 1.05)
    turns = 9
    cut = [None, None, (0.55, 0.62), (0.2, 0.75)][stage]
    if cut and variant:
        cut = (cut[0] - 0.1 * variant, cut[1] - 0.1 * variant)
    sag = [0.0, 0.12, 0.3, 0.55][stage]
    n = turns * 24
    segs, cur = [], []
    ph = rd.uniform(0, 6)
    for i in range(n + 1):
        t = i / n
        if cut and cut[0] < t < cut[1]:
            if cur:
                segs.append(cur); cur = []
            continue
        a = 2 * math.pi * turns * t + ph
        yy = -SEG / 2 + SEG * t
        squash = 1.0 - sag * (0.6 + 0.4 * math.sin(t * 7 + variant * 2))
        x = R * math.cos(a) + rd.uniform(-0.02, 0.02) + 0.06 * math.sin(t * 5 + variant)
        z = R + R * math.sin(a) * squash - (R * sag * 0.8) + 0.04 * math.sin(t * 9 + ph)
        cur.append((x, yy + 0.04 * math.sin(a), max(0.02, z)))
    if cur:
        segs.append(cur)
    if variant >= WIRE_VARIANTS:      # geçidin önü: bobin iki yana toplanmış, araya tekerlekli at (kirpi) çekilir
        segs = [[p for p in sp if side * p[1] > 0.66] for sp in segs for side in (-1, 1)]
        segs = [sp for sp in segs if len(sp) > 2]
        if stage < 3:
            knife_rest(coll, rd, variant > WIRE_VARIANTS, stage)
    for sp in segs:
        o = curve_obj("wire", [(x, -y, z) for x, y, z in sp], 0.0065, MAT["wire"])
        coll.objects.link(o)
        for k in range(0, len(sp), 3):
            x, y, z = sp[k]
            b = cube("barb", 0.035, 0.008, 0.008, MAT["wire"], loc=(x, -y, z), rot=(rd.uniform(0, 3), rd.uniform(0, 3), rd.uniform(0, 3)))
            coll.objects.link(b)
    # takılı kalmış paçavralar, teneke (alarm) ve kazıklar
    for _ in range(rd.randint(1, 3)):
        t = rd.uniform(0.1, 0.9) if variant < WIRE_VARIANTS else rd.choice((0.08, 0.92))
        rg = cube("rag", rd.uniform(0.1, 0.25), rd.uniform(0.1, 0.2), 0.01, MAT["rag"], loc=(rd.uniform(-0.3, 0.3), -(-SEG / 2 + SEG * t), rd.uniform(0.3, 0.7)),
                  rot=(rd.uniform(0.5, 1.5), 0, rd.uniform(0, 3)), color=rd.choice([(0.3, 0.25, 0.2), (0.4, 0.1, 0.08), (0.5, 0.48, 0.42)]))
        coll.objects.link(rg)
    for yy in ((-0.9 + rd.uniform(-0.1, 0.1), rd.uniform(-0.1, 0.1), 0.9 + rd.uniform(-0.1, 0.1)) if variant < WIRE_VARIANTS else (-0.74, 0.74, -1.05, 1.05)):
        if rd.random() < 0.5:
            p = Piece([cyl("picket", 0.025, 1.0, MAT["rust"], seg=8)], 1.0, 0.03, "metal")
        else:
            p = post_p(rd, 1.0, 0.03)
        if stage >= 2 and rd.random() < 0.5:
            place(coll, p, (rd.uniform(-0.3, 0.3), yy, 0.03, 0, rd.choice((-1, 1)) * 1.4, rd.uniform(-0.5, 0.5)))
        else:
            place(coll, p, (0.0, yy, 0, rd.uniform(-0.08, 0.08), rd.uniform(-0.1, 0.1) * (1 + stage), 0))
    return coll

# ------------------------------------------------------------------ ışık: ön sahnenin gündüzü ve gecesi
sun = link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")))
world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn["Background"]
night_objs = []


def lamp(p, e, colr, soft=0.25):
    ld = bpy.data.lights.new("pl", "POINT"); ld.energy = e; ld.color = colr; ld.shadow_soft_size = soft
    o = link(bpy.data.objects.new("pl", ld)); o.location = (p[0], -p[1], p[2]); night_objs.append(o)


def spot(p, at, e, size, colr, blend=0.7, soft=0.15):
    ld = bpy.data.lights.new("sp", "SPOT"); ld.energy = e; ld.color = colr; ld.spot_size = math.radians(size); ld.spot_blend = blend; ld.shadow_soft_size = soft
    o = link(bpy.data.objects.new("sp", ld)); o.location = (p[0], -p[1], p[2])
    o.rotation_euler = (o.location - Vector((at[0], -at[1], at[2]))).to_track_quat("Z", "Y").to_euler(); night_objs.append(o)


# hattaki yerel ışıkların ortalaması (parçalar hattın herhangi bir yerinde durabilir): kule ve teras ışıldağı, avlu lambaları
spot((-2.6, -4.6, 5.0), (3.5, 1.5, 0.0), 9000, 95, (1.0, 0.9, 0.74))
spot((-6.2, 5.6, 5.0), (3.0, -1.0, 0.0), 6500, 80, (0.86, 0.93, 1.0))
lamp((-2.6, 1.6, 2.3), 190, (1.0, 0.64, 0.34))
lamp((3.8, -1.2, 1.5), 300, (1.0, 0.93, 0.82), 1.1)      # ışıldağın yoldan seken ışığı: zombiye bakan yüz kendi rengiyle seçilir
lamp((3.4, 2.6, 1.3), 170, (0.86, 0.92, 1.0), 1.1)


def sun_from(uu, vv, elev):
    d = (uu * Vector((A, A, 0)) + vv * Vector((A, -A, 0))).normalized()
    sun.rotation_euler = Vector((d.x * math.cos(elev), d.y * math.cos(elev), math.sin(elev))).to_track_quat("Z", "Y").to_euler()


sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False; sky.sun_elevation = math.radians(31)
hdr = os.path.join(TEX_DIR, "hdri", "moonlit_golf.hdr")
im = bpy.data.images.load(hdr); px_ = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)
lum = float((px_[:, 0] * 0.2126 + px_[:, 1] * 0.7152 + px_[:, 2] * 0.0722).mean())
env = wn.new("ShaderNodeTexEnvironment"); env.image = im
tint = wn.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.0; tint.inputs[7].default_value = (0.75, 0.85, 1.25, 1)
world.node_tree.links.new(env.outputs[0], tint.inputs[6])


def up_mask():
    """Kar maskesi (kip k): göğe açık ve yukarı bakan yüz beyaz. Işık yok; oyun kar örtüsünü bundan kurar."""
    mt = bpy.data.materials.new("up_mask"); mt.use_nodes = True
    nt = mt.node_tree; nt.nodes.clear()
    N = lambda t, **k: SK._node(nt, t, **k)
    geo = N("ShaderNodeNewGeometry"); sep = N("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    mr = N("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs[1].default_value = 0.30; mr.inputs[2].default_value = 0.92; nt.links.new(sep.outputs[2], mr.inputs[0])
    up = N("ShaderNodeCombineXYZ"); up.inputs[2].default_value = 1.0
    ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 12; ao.inputs["Distance"].default_value = 0.45; nt.links.new(up.outputs[0], ao.inputs["Normal"])
    ar = N("ShaderNodeMapRange"); ar.inputs[1].default_value = 0.25; ar.inputs[2].default_value = 0.80; nt.links.new(ao.outputs["AO"], ar.inputs[0])
    mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(mr.outputs[0], mu.inputs[0]); nt.links.new(ar.outputs[0], mu.inputs[1])
    em = N("ShaderNodeEmission"); nt.links.new(mu.outputs[0], em.inputs["Color"])
    out = N("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])
    return mt


def light_mode(mode):
    L = world.node_tree.links
    if mode == "k":
        vl = bpy.context.view_layer
        if vl.material_override is None:
            vl.material_override = up_mask(); sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"
            sc.view_settings.exposure = 0.0; sc.view_settings.gamma = 1.0
        for o in night_objs:
            o.hide_render = True
        return
    if mode == "d":
        sun_from(0.8, 0.6, math.radians(31))
        sun.data.energy = 7.0; sun.data.color = (1.0, 0.8, 0.58); sun.data.angle = math.radians(1.0)
        L.new(sky.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.17
        sc.view_settings.exposure = -0.5
    else:
        sun_from(-0.4, 0.6, math.radians(38))
        sun.data.energy = 1.6; sun.data.color = (0.5, 0.62, 1.0); sun.data.angle = math.radians(0.8)
        L.new(tint.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.034 / max(lum, 1e-5)
        sc.view_settings.exposure = -0.95
    for o in night_objs:
        o.hide_render = mode == "d"

# ------------------------------------------------------------------ render
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.use_persistent_data = True
pivot = bpy.data.objects.new("root", None); sc.collection.objects.link(pivot)
pivot.rotation_euler = (0, 0, -ROT)
for o in night_objs:
    o.parent = pivot
pts = [project(xx * PX, yy * PX, zz * PX) for xx in (-1.7, 2.0) for yy in (-HS - 0.55, HS + 0.55) for zz in (0, 1.9)]
sx0 = math.floor(min(p[0] for p in pts)); sx1 = math.ceil(max(p[0] for p in pts))
sy0 = math.floor(min(p[1] for p in pts)); sy1 = math.ceil(max(p[1] for p in pts))
W, H = sx1 - sx0, sy1 - sy0
modes = args.modes.split(",")
stages = [int(q) for q in args.stages.split(",")]
segs = [int(q) for q in args.segs.split(",")]
catcher = cube("catcher", 30, 30, 0.02, MAT["concrete"], loc=(0, 0, -0.035)); link(catcher); catcher.is_shadow_catcher = True; catcher.hide_render = True


def meta():
    return {"seg_m": SEG, "seg_px": SEG * PX, "frame": [int(round(W * args.scale)), int(round(H * args.scale))], "scale": args.scale, "anchor": [-sx0 * args.scale, -sy0 * args.scale],
            "tiers": TIERS, "stages": STAGES, "segs": N, "gate": GATE, "gate_frames": GATE_FRAMES, "gate_y": GY, "wire_variants": WIRE_VARIANTS}


def cam(scale):
    if sc.camera:
        bpy.data.objects.remove(sc.camera)
    setup_camera(sx0, sy0, W, H, scale)


def at_seg(i):
    """Bölümü karenin ortasına getir (ışık bölümle birlikte kayar: kare hattın her yerinde kullanılabilir)."""
    pivot.location = Matrix.Rotation(-ROT, 3, "Z") @ Vector((0, YC(i), 0))


def show(L, i, shadow=False, solo=False):
    """Yalnız i. bölüm görünür; komşuları gölge ve yansıma verir ama çizilmez.
    solo: güney komşusu hiç yok sayılır; bölümün uç yüzü gerçek ışıkla çizilir (komşu yıkılınca açıkta kalan yüz)."""
    for it in L.items:
        near = abs(it.seg - i) <= 1 and not (solo and it.seg > i)
        for o in it.root.children:
            o.hide_render = not (it.seg == i if shadow else near); o.visible_camera = it.seg == i and not shadow
    for s, o in L.junk:
        o.hide_render = not (s == i if shadow else abs(s - i) <= 1 and not (solo and s > i)); o.visible_camera = s == i and not shadow
        if shadow and o.name.startswith("berm"):
            o.hide_render = True
    if L.leaf:
        for o in L.leaf.children_recursive:
            o.hide_render = not (i == GATE and L.st < 5 or (not shadow and abs(i - GATE) <= 1 and L.st < 5 and not (solo and GATE > i))); o.visible_camera = i == GATE and not shadow
    catcher.hide_render = not shadow


def parent_all(L, p):
    for it in L.items:
        it.root.parent = p
    for _, o in L.junk:
        o.parent = p
    if L.leaf:
        L.leaf.parent = p


if not args.ek:
    json.dump(meta(), open(os.path.join(args.out, "barricade.json"), "w"), indent=1)
if args.tier == "wire":
    cam(args.scale)
    for st in range(4):
        for v in range(WIRE_VARIANTS + 2):
            name = "wire_%d_%d" % (st, v)
            coll = build_wire(st, v)
            for ob in coll.objects:
                if ob.parent is None:
                    ob.parent = pivot
            for m_ in modes:
                light_mode(m_); render(os.path.join(args.out, "%s_%s.png" % (name, m_)), args.samples)
            for ob in list(coll.objects):
                bpy.data.objects.remove(ob, do_unlink=True)
            bpy.data.collections.remove(coll)
elif args.tier == "bits":       # siperden kopup düşen parçalar: havada dönen kareler + son kare yerde yatar
    def bag_bit(rs, lie=0):
        """lie 0: havada dönen dolu torba; 1..3 yerde: dolu, yana yayılmış, patlamış (kumu önüne akmış)."""
        h = Heap(-0.7, 0.7, -0.7, 0.7, 0.02)
        c_ = bpy.data.collections.new("tmp")
        kw = [dict(full=0.95, press=0.0, free=True), dict(full=0.95, press=0.3), dict(full=0.72, press=0.5, droop=0.06, W=0.33), dict(full=0.36, press=0.8, droop=0.08, W=0.33)][lie]
        o = put_bag(h, 0, 0, 0.3, rs, c_, **kw)
        obs = [o]
        if lie == 3:
            U, T = np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 2 * np.pi, 40), indexing="ij")
            q = 1 + 0.7 * (fbm(np.cos(T) + 2, np.sin(T) + 2, 1.6, 4, 12) - 0.5)
            X, Y = 0.21 + U * 0.25 * q * np.cos(T), 0.05 + U * 0.21 * q * np.sin(T)
            Z = 0.085 * np.clip(1 - U ** 1.25, 0, 1) + (fbm(X, Y, 9.0, 3, 4) - 0.5) * 0.02 * (1 - U) + 0.002
            id_ = np.arange(U.size).reshape(U.shape)
            obs.append(raw_mesh("sandpile", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4), MAT["sand"], c_, True))
        for q in obs:
            c_.objects.unlink(q)
        return Piece(obs, 0.15, 0.07, "sand")
    BITS = {"bag": bag_bit, "plank": lambda r: plank_p(r, 0.85, 0.15, 0.035), "log": lambda r: Piece([cyl("log", 0.07, 0.95, MAT["wood3"], seg=11, r2=0.06, color=wood_tint(r))], 0.95, 0.07, "wood"),
            "tyre": lambda r: mdl("old_tyre", r, tilt=(1.5708, 0), dz=0.0, height=0.18, kind="rubber"), "sheet": lambda r: sheet_p(r, 0.62, 0.7, "corr"), "tin": lambda r: sheet_p(r, 0.5, 0.55, "s_tin"),
            "crate": lambda r: mdl("wooden_crate_01", r, height=0.35, kind="wood"), "chunk": lambda r: Piece([rock_obj(r, 0.17, ("s_conc",))], 0.3, 0.1, "concrete"), "chunk2": lambda r: Piece([rock_obj(r, 0.10, ("s_conc",))], 0.2, 0.1, "concrete"),
            "brick": lambda r: Piece([cube("brick", 0.19, 0.095, 0.055, MAT["brick"], bevel=0.007, jag=0.03, rs=r)], 0.05, 0.03, "concrete"), "plate": lambda r: plate_p(r, 0.55, 0.5, slit=False), "beam": lambda r: ibeam_p(r, 0.7)}
    pp = [project(xx * PX, yy * PX, zz * PX) for xx in (-0.75, 0.75) for yy in (-0.75, 0.75) for zz in (-0.75, 0.75)]
    a, b = min(p[0] for p in pp), min(p[1] for p in pp); BW = max(max(p[0] for p in pp) - a, max(p[1] for p in pp) - b)
    BW = math.ceil(BW); a, b = math.floor(a), math.floor(b)
    if sc.camera:
        bpy.data.objects.remove(sc.camera)
    setup_camera(a, b, BW, BW, args.scale)
    json.dump({"names": list(BITS), "frames": 11, "anchor": [-a * args.scale, -b * args.scale]}, open(os.path.join(args.out, "bits.json"), "w"))
    for n_, (nm, fn_) in enumerate(BITS.items()):
        rs = random.Random(50 + n_)
        coll = bpy.data.collections.new(nm); sc.collection.children.link(coll)
        root = place(coll, fn_(rs), (0, 0, 0, 0, 0, 0))
        bpy.context.view_layer.update(); dusty_objs([c for c in root.children if c.type == "EMPTY"], dust=0.6, sat=0.55, val=0.68)
        c0 = proxy(root).location.copy()
        piv = bpy.data.objects.new("piv", None); coll.objects.link(piv); piv.parent = pivot
        root.parent = piv; root.location = -c0
        ax = Vector((rs.uniform(-0.4, 0.4), 1.0, rs.uniform(-0.6, 0.6))).normalized()
        for k in range(11):
            fns = [(m_, os.path.join(args.out, "bit_%s_%d_%s.png" % (nm, k, m_))) for m_ in modes]
            ry = rs.uniform(0, 3) if k == 8 else 0.0
            if all(os.path.exists(f_) for _, f_ in fns):
                y8 = ry if k == 8 else (y8 if k > 8 else 0.0)
                continue
            if nm == "bag" and k >= 8:      # yerde yatan torba ayrı biçimdir
                for o in list(root.children):
                    bpy.data.objects.remove(o, do_unlink=True)
                bpy.data.objects.remove(root)
                root = place(coll, bag_bit(random.Random(80 + k), k - 7), (0, 0, 0, 0, 0, 0)); root.parent = piv; root.location = (0, 0, -0.06)
            piv.rotation_mode = "QUATERNION"
            lie = nm in ("plank", "log", "beam", "sheet", "tin", "plate")
            from mathutils import Quaternion
            if k == 8:
                y8 = ry
            # yerde üç ayrı duruş: aynı parça yan yana düşünce kopya gibi durmaz
            piv.rotation_quaternion = Quaternion(ax, 2 * math.pi * k / 8 + 0.4) if k < 8 else Quaternion((0, 0, 1), y8 + (k - 8) * 1.15) @ (Quaternion((0, 1, 0), 1.5 + (k == 10) * 3.14) if lie else Quaternion((1, 0, 0), (k - 8) * 0.10 if nm != "bag" else 0.0))
            for m_, f_ in fns:
                light_mode(m_); render(f_, args.samples)
        for o in list(coll.objects):
            bpy.data.objects.remove(o, do_unlink=True)
else:
    L = Line(args.tier)
    L.solid = None
    for st in range(max(stages) + 1):
        L.st = st
        build_stage(L, st)
        if st not in stages:
            continue
        parent_all(L, pivot)
        bpy.context.view_layer.update()
        if args.line:       # deneme: bütün hat, taş zemin üstünde
            pivot.location = (0, 0, 0)
            pl = cube("plane", 30, 30, 0.02, mat_pbr("pl", "cobblestone_floor_08", 1.6, (0.5, 0.47, 0.43), 0.5), loc=(0, 0, -0.03)); link(pl); pl.parent = pivot
            P_ = [project(xx * PX, yy * PX, zz * PX) for xx in (-1.8, 2.1) for yy in (Y0 - 0.3, Y1 + 0.3) for zz in (0, 1.6)]
            a, b = min(p[0] for p in P_), max(p[0] for p in P_); c, d = min(p[1] for p in P_), max(p[1] for p in P_)
            if sc.camera:
                bpy.data.objects.remove(sc.camera)
            setup_camera(a, c, b - a, d - c, args.scale)
            sc.render.film_transparent = False
            for m_ in modes:
                light_mode(m_); render(os.path.join(args.out, "line_%s_%d_%s.png" % (args.tier, st, m_)), args.samples)
            bpy.data.objects.remove(pl)
            parent_all(L, None); pivot.location = (0, 0, 0)
            continue
        for i in segs:
            at_seg(i)
            cam(args.scale)
            show(L, i)
            ks = range(GATE_FRAMES + 1) if i == GATE and st < 5 and args.gate else [0]
            for k in ks:
                nm = "%s_%d_%d" % (args.tier, st, i + K0) if k == 0 else "%s_%d_g%d" % (args.tier, st, k)
                if L.leaf:
                    leaf_pose(L, k, st)
                for m_ in modes:
                    fn = os.path.join(args.out, "%s_%s.png" % (nm, m_))
                    if not os.path.exists(fn):
                        light_mode(m_); render(fn, args.samples)
            if L.leaf:
                leaf_pose(L, 0, st)
            if modes == ["k"]:        # maskede uç yüz ve gölge yok
                continue
            if not args.ek and i < N - 1:
                show(L, i, solo=True)
                for m_ in modes:
                    fn = os.path.join(args.out, "%s_%d_%d_e%s.png" % (args.tier, st, i, m_))
                    if not os.path.exists(fn):
                        light_mode(m_); render(fn, max(8, args.samples * 2 // 3))
            show(L, i, True)
            cam(args.scale / 2)
            for m_ in modes:
                fn = os.path.join(args.out, "%s_%d_%d_s%s.png" % (args.tier, st, i + K0, m_))
                if not os.path.exists(fn):
                    light_mode(m_); render(fn, max(8, args.samples // 2))
            catcher.hide_render = True
        parent_all(L, None)
        pivot.location = (0, 0, 0)
print("DONE", W, "x", H, "%.0fs" % (time.time() - T0), flush=True)
