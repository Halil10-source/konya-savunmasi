"""Devrilen kamyondan saçılan yük (build_truck.py --spill, onun ad alanında): kıyamet sonrası erzak. Konserveli tahta kasa, kırık kasa,
paslı teneke, un ve bulgur çuvalı, ezik karton koli; jant kapağı, kaporta parçası, ayna. Her parça 7 duruşta çizilir; havada dönerken
duruşlar art arda gösterilir, son dört sütun (7-10) yerde yatan ayrı hâlleridir (yan, ters, ezik). "grain" satırı dökülen bulgurun ayrı yayılışlarıdır.
Çıktı: <out>/spill.png + spill.json (satır = parça, sütun = duruş)."""
import siperkit
CELL, NP_, NT_ = 64, 11, 7      # hücre, sütun, havadaki duruş sayısı
WD = mat_pbr("sp_wood", "weathered_planks", 0.7, (0.62, 0.52, 0.40), 0.5)
SACK = mat_pbr("sp_sack", "hessian_230", 0.32, (0.74, 0.62, 0.46), 0.8); siperkit.dusty(SACK, dust=0.45)
TIN = [P("sp_tin%d" % i, c, 0.42, chip=ch, dust=0.7) for i, (c, ch) in enumerate([((0.30, 0.26, 0.18), 2.2), ((0.21, 0.055, 0.035), 2.4), ((0.10, 0.125, 0.07), 2.2), ((0.30, 0.29, 0.27), 3.2)])]
RIM = mat_pbr("sp_rim", "rusty_metal_02", 0.5, (0.50, 0.46, 0.42), 0.4, metal=0.6)
CARD = mat_pbr("sp_card", "rough_linen", 0.8, (0.27, 0.155, 0.072), 0.12); siperkit.dusty(CARD, dust=0.18, sat=1.05, val=0.9, dcol=(0.13, 0.095, 0.06)); TAPE = mat_simple("sp_tape", (0.26, 0.18, 0.10), 0.35, noise_amt=0.3); INK = paint_mat("sp_ink", (0.05, 0.045, 0.04), 0.6)
GRAIN = mat_simple("sp_grain", (0.25, 0.165, 0.08), 0.85, noise_amt=0.5)


def tin(x, y, z, r, h, mat, lying=None):
    """Konserve: kıvrık ağız halkaları, gövdede boğumlar, az ezik."""
    n, k = 26, 15; V, F = [], []; rs = random.Random(int(abs(x * 913 + y * 377 + z * 55) * 100) + 3); da = rs.uniform(0, 6.28)
    for i in range(k):
        t = i / (k - 1); rr = r * (1.0 - 0.025 * (1 if i in (4, 6, 8, 10) else 0)) * (1.03 if i in (0, 14) else 1.0)
        for j in range(n):
            q = 2 * math.pi * j / n; d = max(0.0, math.cos(q - da)) ** 8 * math.exp(-((t - 0.55) / 0.22) ** 2) * 0.16; V.append((rr * (1 - d) * math.cos(q), rr * (1 - d) * math.sin(q), t * h))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    L = [raw_mesh("tin", V, F, mat, None, True), cyl_obj("tr", 0, 0, 0.003, r * 0.97, 0.006, RIM, "z", 26, 0.002), cyl_obj("tr", 0, 0, h - 0.004, r * 0.95, 0.006, RIM, "z", 26, 0.002)]
    M = Matrix.Translation((x, y, z)) @ (Matrix.Rotation(lying, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") if lying is not None else Matrix.Rotation(rs.uniform(0, 6), 4, "Z"))
    for o in L:
        o.data.transform(o.matrix_basis); o.matrix_basis.identity(); o.data.transform(M)
    return L


def crate(broken=False):
    rs = random.Random(5 if broken else 2); L = []; w, d, h = 0.56, 0.38, 0.26
    for s in (-1, 1):
        for q in range(3):
            if broken and rs.random() < 0.45:
                continue
            L.append(raw_box(rs.uniform(-0.02, 0.02) if broken else 0, s * d / 2, 0.02 + q * 0.085, w, 0.012, 0.066, WD, bev=0.003, ry=rs.uniform(-0.25, 0.25) if broken else rs.uniform(-0.02, 0.02)))
            L.append(raw_box(s * w / 2, 0, 0.02 + q * 0.085, 0.012, d, 0.066, WD, bev=0.003))
    for q in range(5):
        L.append(raw_box(-w / 2 + 0.06 + q * 0.11, 0, 0.0, 0.085, d, 0.012, WD, bev=0.003))
    for a in (-1, 1):
        for b in (-1, 1):
            L.append(raw_box(a * (w / 2 - 0.02), b * (d / 2 - 0.02), 0.0, 0.03, 0.03, h + 0.02, WD, bev=0.003))
    if broken:
        L += tin(0.13, 0.05, 0.075, 0.055, 0.12, TIN[3], 0.7)
    else:
        for i in range(4):
            for j in range(3):
                if rs.random() < 0.85:
                    L += tin(-0.195 + i * 0.13 + rs.uniform(-0.008, 0.008), -0.115 + j * 0.115, 0.015, 0.053, 0.125, TIN[rs.choice([0, 0, 1, 2, 3])])
        for i, (x, y, a) in enumerate([(-0.16, 0.02, 0.4), (0.02, -0.05, 1.9), (0.14, 0.06, 0.9)]):
            L += tin(x - 0.05, y, 0.19, 0.053, 0.125, TIN[[1, 0, 2][i]], a)
    return L


def bigtin():
    return tin(0, 0, -0.14, 0.125, 0.28, TIN[0])


def sack():
    """Yatan bulgur çuvalı: iki ucu dikişli yassı, ortası dolu; içindeki tane altta toplanır, bez dikişe doğru kırışır, köşeleri kulak gibi kalkar."""
    n, k = 72, 64; u = np.linspace(-1, 1, k)[:, None]; q = np.linspace(0, 2 * np.pi, n, endpoint=False)[None, :]; e = np.abs(u); body = (1 - e ** 3.2) ** 0.62
    wd = 0.20 * (0.90 + 0.12 * (1 - e ** 2)) * (1 - 0.10 * np.exp(-((e - 0.86) / 0.07) ** 2)); th = 0.012 + 0.135 * body
    c, s_ = np.cos(q), np.sin(q); Y = wd * np.sign(c) * np.abs(c) ** 0.8; Z = th * np.sign(s_) * np.abs(s_) ** 0.9; X = 0.36 * u * (1 + 0.045 * np.abs(c) ** 6 * e ** 4) + 0 * q
    f1, f2 = fbm(X * 6, q * 1.4 + 0 * X, 1.0, 4, 5) - 0.5, fbm(X * 22, q * 4.0 + 0 * X, 1.0, 3, 9) - 0.5
    pl = np.sin(q * 11 + f1 * 5) * np.clip((e - 0.45) / 0.5, 0, 1) ** 1.5 * (1 - np.clip((e - 0.94) / 0.06, 0, 1))
    r = 1 + 0.30 * f1 * body + 0.05 * f2; Z = Z * r + 0.010 * pl * np.abs(s_); Y = Y * (1 + 0.10 * f1) + 0.006 * pl * c
    Z = np.where(Z < -0.055, -0.055 + (Z + 0.055) * 0.12, Z) + 0.03 * e ** 5 * np.abs(c) ** 3 - 0.03 * np.exp(-((X - 0.04) / 0.10) ** 2) * np.clip(s_, 0, 1)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3); i_ = np.arange(n * k).reshape(k, n); j_ = np.roll(i_, -1, 1); F = np.stack([i_[:-1], i_[1:], j_[1:], j_[:-1]], -1).reshape(-1, 4)[:, ::-1]
    L = [raw_mesh("sack", V, F, SACK, None, True)]
    for s in (-1, 1):      # ağız dikişi
        L.append(tube("st", [(s * 0.358, y, 0.006 * math.sin(y * 60) + 0.03 * (abs(y) / 0.19) ** 3) for y in np.linspace(-0.175, 0.175, 14)], 0.0045, RIM if s < 0 else SACK))
    return L


def carton():
    """Islanıp ezilmiş koli: köşesi göçük, kapakları açık, üstünde bant ve silik yazı."""
    w, d, h = 0.46, 0.34, 0.28; L = []; g = np.linspace(-1, 1, 20); A_, B_ = np.meshgrid(g, g, indexing="ij"); i_ = np.arange(400).reshape(20, 20); F = np.stack([i_[:-1, :-1], i_[1:, :-1], i_[1:, 1:], i_[:-1, 1:]], -1).reshape(-1, 4)

    def warp(V):
        x, y, z = V[:, 0], V[:, 1], V[:, 2]; t = (z / h).clip(0, 1); b = fbm(x * 5 + 3, y * 5 + z * 4, 1.0, 4, 6) - 0.5
        k = np.exp(-(((x - w / 2) / 0.2) ** 2 + ((y + d / 2) / 0.2) ** 2 + ((z - h) / 0.22) ** 2)); x = x * (1 + 0.05 * np.sin(z * 14) * t) + 0.05 * b - 0.07 * k; y = y * (1 - 0.05 * np.sin(z * 11 + 1)) + 0.04 * b + 0.07 * k
        return np.stack([x, y, z * (1 - 0.13 * k - 0.05 * t * (1 + np.sin(x * 9))) - 0.05 * k], -1)
    sides = [(A_ * w / 2, 0 * A_ - d / 2, (B_ + 1) * h / 2), (A_ * w / 2, 0 * A_ + d / 2, (B_ + 1) * h / 2), (0 * A_ - w / 2, A_ * d / 2, (B_ + 1) * h / 2), (0 * A_ + w / 2, A_ * d / 2, (B_ + 1) * h / 2), (A_ * w / 2, B_ * d / 2, 0 * A_ + 0.004), (A_ * w / 2, B_ * d / 2 * 0.98, 0 * A_ + h * 0.80)]
    for S in sides:
        L.append(raw_mesh("ct", warp(np.stack(S, -1).reshape(-1, 3)), F, CARD, None, True))
    rs = random.Random(3)
    for (ax, s, ln, an) in (("y", -1, 0.165, 2.2), ("y", 1, 0.165, 0.75), ("x", -1, 0.16, 1.0), ("x", 1, 0.16, 2.5)):       # kapaklar: kimi dışa sarkmış, kimi içeri çökmüş
        t = (B_ + 1) / 2; bend = an + 0.35 * t; r = ln * t; cr = 0.012 * (fbm(A_ * 2 + s, B_ * 2 + an, 1.0, 3, 4) - 0.5)
        S = (A_ * w / 2 * (1 - 0.06 * t), s * (d / 2 + r * np.cos(np.pi - bend)), h + r * np.sin(bend) + cr) if ax == "y" else (s * (w / 2 + r * np.cos(np.pi - bend)), A_ * d / 2 * (1 - 0.06 * t), h + r * np.sin(bend) + cr)
        L.append(raw_mesh("fl", warp(np.stack(S, -1).reshape(-1, 3)), F, CARD, None, True))
    for o in L:
        md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.005
    tp = raw_mesh("tape", warp(np.stack([0 * A_ - w / 2 - 0.004, A_ * 0.028, (B_ + 1) * h / 2 * 0.95], -1).reshape(-1, 3)), F, TAPE, None, True); L.append(tp)
    return L


def grain(seed):
    """Dökülen bulgur: ortası tümsek, kenarı tane tane."""
    rs = np.random.default_rng(seed); n = 60; g = np.linspace(-0.42, 0.42, n); X, Y = np.meshgrid(g, g, indexing="ij"); a = rs.uniform(0, 6.28); U = X * math.cos(a) + Y * math.sin(a); W = -X * math.sin(a) + Y * math.cos(a)
    q = np.hypot((U + 0.10) / 0.27, W / 0.15) + 0.9 * (fbm(X * 7 + seed, Y * 7, 1.0, 4, seed) - 0.5); H = 0.045 * np.clip(1 - q, 0, 1) ** 0.8 + 0.006 * (fbm(X * 40, Y * 40, 1.0, 2, 3) - 0.5) * (q < 1) - 0.004
    i_ = np.arange(n * n).reshape(n, n); keep = (q < 1.02)[:-1, :-1]; F = np.stack([i_[:-1, :-1], i_[1:, :-1], i_[1:, 1:], i_[:-1, 1:]], -1)[keep]; L = [raw_mesh("gr", np.stack([X, Y, H], -1).reshape(-1, 3), F, GRAIN, None, True)]
    V, F = [], []; R = 0.0065
    for _ in range(520):
        t, b = rs.uniform(0, 6.28), abs(rs.normal(0, 0.30)) + 0.75; x, y = (math.cos(t) * 0.27 * b - 0.10), math.sin(t) * 0.15 * b; x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        if abs(x) < 0.7 and abs(y) < 0.7:
            c = len(V); V += [(x + R, y, 0.002), (x, y + R * 0.7, 0.002), (x - R, y, 0.002), (x, y - R * 0.7, 0.002), (x, y, 0.009)]; F += [(c, c + 1, c + 4), (c + 1, c + 2, c + 4), (c + 2, c + 3, c + 4), (c + 3, c, c + 4)]
    L.append(raw_mesh("gs", np.array(V), F, GRAIN, None, True)); return L


def hubcap():
    return [cyl_obj("h", 0, 0, 0.03, 0.2, 0.03, MAT["chrome"], "z", 30, 0.012), cyl_obj("h2", 0, 0, 0.055, 0.07, 0.04, MAT["chrome"], "z", 18, 0.01)] + [cyl_obj("h3", 0.13 * math.cos(q), 0.13 * math.sin(q), 0.046, 0.022, 0.012, MAT["black"], "z", 10) for q in np.linspace(0, 5.24, 6)]


def panel():
    X, Y = np.meshgrid(np.linspace(-0.4, 0.4, 14), np.linspace(-0.22, 0.22, 9), indexing="ij"); Z = 0.07 * np.sin(X * 7) * np.cos(Y * 6) + 0.05 * (fbm(X, Y, 5, 3, 3) - 0.5); i_ = np.arange(14 * 9).reshape(14, 9)
    o = raw_mesh("p", np.stack([X, Y, Z + 0.06], -1).reshape(-1, 3), np.stack([i_[:-1, :-1], i_[1:, :-1], i_[1:, 1:], i_[:-1, 1:]], -1).reshape(-1, 4), MAT["cab"], None, True); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = 0.012; return [o]


def mirror():
    return [raw_box(0, 0, 0, 0.16, 0.05, 0.3, MAT["rubber"], bev=0.012), tube("a", [(0, 0, 0.05), (-0.1, 0.05, -0.05), (-0.3, 0.08, -0.02)], 0.012, MAT["frame"])]


for n_, r_ in ROOTS.items():
    for o in list(r_.children):
        bpy.data.objects.remove(o, do_unlink=True)
catcher.hide_render = True; mode("d"); sc.render.use_motion_blur = False
for o in [q for q in sc.objects if q.type == "CAMERA"]:
    bpy.data.objects.remove(o)
setup_camera(-CELL / 2, -CELL / 2, CELL, CELL, args.scale)
W_ = sc.render.resolution_x; rows = [("crate", crate()), ("crateb", crate(True)), ("tin", bigtin()), ("sack", sack()), ("carton", carton()), ("hubcap", hubcap()), ("panel", panel()), ("mirror", mirror())]
groups = []
for nm, L in rows:
    g = bpy.data.objects.new("g_" + nm, None); sc.collection.objects.link(g); g.parent = pivot; bpy.context.view_layer.update()
    for o in L:
        o.parent = g; o.hide_render = True
    groups.append((nm, g, L))
buf = np.zeros((W_ * len(rows), W_ * NP_, 4), np.float32); rs = random.Random(12); REST_ROT = {"crate": (0, 0, 0.5), "crateb": (1.5, 0.2, 0.8), "tin": (1.5708, 0.0, 0.8), "sack": (0.05, 0.03, 0.6), "carton": (0.0, 0.06, 0.45), "hubcap": (0.04, 0.0, 0), "panel": (0.12, 0.08, 0.7), "mirror": (1.5, 0.0, 0.4)}
REST_MORE = {"crate": [(0, 0, 2.05), (1.5708, 0, -0.5), (3.1416, 0, 1.35)], "crateb": [(0, 0.05, 2.6), (3.0, 0.1, 0.2), (0.1, 1.35, 1.7)], "tin": [(1.5708, 0, 2.2), (0, 0, 0.3), (1.5708, 0, -0.35)],
    "sack": [(0.02, -0.04, 1.75), (3.10, 0.05, -0.35), (0.06, 0.02, 2.55, 0.62)], "carton": [(1.5708, 0, -0.45), (0.04, 0, 2.2, 0.36), (3.1416, 0, 1.1, 0.7)], "hubcap": [(3.05, 0.05, 0), (0.05, -0.12, 0.6), (0.22, 0.05, 1.4)],
    "panel": [(3.0, 0.1, 1.9), (0.1, -0.1, 2.4), (2.95, -0.1, -0.3)], "mirror": [(1.45, 0.1, 2.1), (-1.5, 0.0, 1.2), (1.5, 0.0, -0.9)]}


def lay(g, L, r):
    """Yerde yatan ek duruş: parça döndürülür (dördüncü sayı eziklik), en alt noktası yere, ortası hücrenin ortasına gelir."""
    g.rotation_euler = r[:3]; g.scale = (1, 1, 1); g.location = (0, 0, 0)
    if len(r) > 3:
        g.scale = (1.06, 1.06, r[3])
    bpy.context.view_layer.update(); q = np.array([(o.matrix_world @ Vector(v))[:] for o in L for v in o.bound_box]); lo, hi = q.min(0), q.max(0)
    d = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])); g.location = g.parent.matrix_world.to_3x3().inverted() @ d


for ri, (nm, g, L) in enumerate(groups):
    for o in L:
        o.hide_render = False
    ax = (rs.uniform(0.4, 1), rs.uniform(-0.6, 0.6), rs.uniform(-0.5, 0.5))
    for c in range(NP_):
        if c > NT_:
            lay(g, L, REST_MORE[nm][c - NT_ - 1])
        else:
            g.rotation_euler = REST_ROT[nm] if c == NT_ else Matrix.Rotation(c * 2 * math.pi / NT_, 3, Vector(ax).normalized()).to_euler()
        fn = os.path.join(TMP, "sp_%s_%d.png" % (nm, c)); render(fn, 24)
        im_ = bpy.data.images.load(fn); a = np.empty(im_.size[0] * im_.size[1] * 4, np.float32); im_.pixels.foreach_get(a); buf[ri * W_:(ri + 1) * W_, c * W_:(c + 1) * W_] = a.reshape(W_, W_, 4)[::-1]
    for o in L:
        o.hide_render = True
gi = len(rows); buf = np.concatenate([buf, np.zeros((W_, W_ * NP_, 4), np.float32)]); rows.append(("grain", []))
for c in range(NP_):
    L = grain(40 + c); fn = os.path.join(TMP, "sp_grain_%d.png" % c); render(fn, 24)
    im_ = bpy.data.images.load(fn); a = np.empty(im_.size[0] * im_.size[1] * 4, np.float32); im_.pixels.foreach_get(a); buf[gi * W_:(gi + 1) * W_, c * W_:(c + 1) * W_] = a.reshape(W_, W_, 4)[::-1]
    for o in L:
        bpy.data.objects.remove(o, do_unlink=True)
# gölgede kalan yüz gök mavisine dönmesin: karton ve tahta gölgede de kahverengidir
for ri in range(5):
    a = buf[ri * W_:(ri + 1) * W_]; lum = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32); k = np.clip((a[..., 2] - a[..., 0]) / np.maximum(lum, 1e-3) * 2.2 + 0.35, 0, 1) * (0.8 if ri != 2 else 0.4)
    warm = lum[..., None] * np.array([1.10, 0.99, 0.80], np.float32); a[..., :3] = a[..., :3] * (1 - k[..., None]) + warm * k[..., None]
buf[4 * W_:5 * W_, :, :3] *= np.array([1.16, 0.97, 0.80], np.float32)      # karton: yeşile değil kahverengiye çalar
o_ = bpy.data.images.new("spill", buf.shape[1], buf.shape[0], alpha=True); o_.pixels.foreach_set(buf[::-1].ravel()); o_.filepath_raw = os.path.join(args.out, "spill.png"); o_.file_format = "PNG"; o_.save()
json.dump({"scale": args.scale, "cell": W_, "cols": NP_, "rows": [r[0] for r in rows]}, open(os.path.join(args.out, "spill.json"), "w"))
print("SPILL", W_, flush=True)
