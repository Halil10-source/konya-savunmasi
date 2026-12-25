"""Devrilen kamyondan saçılan yük (build_truck.py --spill, onun ad alanında): sebze kasası, kırık kasa, lahana, domates,
çuval, jant kapağı, kaporta parçası, ayna. Her parça 8 duruşta çizilir; havada dönerken duruşlar art arda gösterilir,
son duruş (7) yerde yatan hâlidir. Çıktı: <out>/spill.png + spill.json (satır = parça, sütun = duruş)."""
CELL, NP_ = 72, 8
WD = mat_pbr("sp_wood", "weathered_planks", 0.7, (0.75, 0.6, 0.42), 0.5)
CABB = mat_simple("sp_cab", (0.16, 0.30, 0.07), 0.55, noise_amt=0.5); LEAF = mat_simple("sp_leaf", (0.10, 0.22, 0.05), 0.6, noise_amt=0.6)
TOM = mat_simple("sp_tom", (0.42, 0.03, 0.012), 0.22, noise_amt=0.3); SACK = mat_pbr("sp_sack", "hessian_230", 0.3, (0.85, 0.72, 0.5), 0.5) if os.path.isdir(os.path.join(TEX_DIR, "hessian_230")) else mat_simple("sp_sack", (0.4, 0.32, 0.2), 0.9)


def crate(broken=False):
    rs = random.Random(5 if broken else 2); L = []; w, d, h = 0.56, 0.38, 0.26
    for s in (-1, 1):
        for q in range(3):
            if broken and rs.random() < 0.45:
                continue
            L.append(raw_box(rs.uniform(-0.02, 0.02) if broken else 0, s * d / 2, 0.02 + q * 0.085, w, 0.012, 0.066, WD, bev=0.003, ry=rs.uniform(-0.25, 0.25) if broken else 0))
            L.append(raw_box(s * w / 2, 0, 0.02 + q * 0.085, 0.012, d, 0.066, WD, bev=0.003))
    for q in range(5):
        L.append(raw_box(-w / 2 + 0.06 + q * 0.11, 0, 0.0, 0.085, d, 0.012, WD, bev=0.003))
    for a in (-1, 1):
        for b in (-1, 1):
            L.append(raw_box(a * (w / 2 - 0.02), b * (d / 2 - 0.02), 0.0, 0.03, 0.03, h + 0.02, WD, bev=0.003))
    if not broken:
        for q in range(12):
            L.append(icosphere("t", rs.uniform(-0.2, 0.2), rs.uniform(-0.12, 0.12), 0.2 + rs.uniform(0, 0.05), 0.047, TOM, (1, 1, 0.85)))
    return L


def cabbage():
    L = [icosphere("c", 0, 0, 0.12, 0.115, CABB, (1, 1, 0.92))]; rs = random.Random(4)
    for q in range(9):
        a = rs.uniform(0, 6.3); o = icosphere("l", math.cos(a) * 0.05, math.sin(a) * 0.05, 0.09, 0.11, LEAF, (1.05, 0.95, 0.75)); md = o.modifiers.new("b", "BOOLEAN"); bpy.data.objects[o.name]; o.modifiers.remove(md)
        o.scale = (0.98, 0.9, 0.86); o.rotation_euler = (rs.uniform(-0.5, 0.5), rs.uniform(-0.5, 0.5), a); L.append(o)
    return L


def sack():
    n, mz = 22, 14; v, f = [], []; rs = random.Random(8)
    for i in range(mz + 1):
        t = i / mz; r = 0.17 * (math.sin(math.pi * min(1, t * 1.12 + 0.02)) ** 0.42 if t < 0.88 else 0.34)
        for j in range(n):
            a = 2 * math.pi * j / n; k = 1 + 0.07 * math.sin(a * 5 + t * 9) + 0.05 * rs.uniform(-1, 1); v.append((r * k * math.cos(a) * 1.15, r * k * math.sin(a) * 0.8, t * 0.62))
    for i in range(mz):
        for j in range(n):
            f.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    return [raw_mesh("sack", v, f, SACK, None, True)]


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
W_ = sc.render.resolution_x; rows = [("crate", crate()), ("crateb", crate(True)), ("cabbage", cabbage()), ("sack", sack()), ("hubcap", hubcap()), ("panel", panel()), ("mirror", mirror())]
groups = []
for nm, L in rows:
    g = bpy.data.objects.new("g_" + nm, None); sc.collection.objects.link(g); g.parent = pivot; bpy.context.view_layer.update()
    for o in L:
        o.parent = g; o.hide_render = True
    groups.append((nm, g, L))
buf = np.zeros((W_ * len(rows), W_ * NP_, 4), np.float32); rs = random.Random(12); REST_ROT = {"crate": (0, 0, 0.5), "crateb": (1.5, 0.2, 0.8), "cabbage": (0.3, 0.2, 0), "sack": (1.45, 0.1, 0.6), "hubcap": (0.04, 0.0, 0), "panel": (0.12, 0.08, 0.7), "mirror": (1.5, 0.0, 0.4)}
for ri, (nm, g, L) in enumerate(groups):
    for o in L:
        o.hide_render = False
    ax = (rs.uniform(0.4, 1), rs.uniform(-0.6, 0.6), rs.uniform(-0.5, 0.5))
    for c in range(NP_):
        g.rotation_euler = REST_ROT[nm] if c == NP_ - 1 else Matrix.Rotation(c * 2 * math.pi / (NP_ - 1), 3, Vector(ax).normalized()).to_euler()
        fn = os.path.join(TMP, "sp_%s_%d.png" % (nm, c)); render(fn, 24)
        im_ = bpy.data.images.load(fn); a = np.empty(im_.size[0] * im_.size[1] * 4, np.float32); im_.pixels.foreach_get(a); buf[ri * W_:(ri + 1) * W_, c * W_:(c + 1) * W_] = a.reshape(W_, W_, 4)[::-1]
    for o in L:
        o.hide_render = True
o_ = bpy.data.images.new("spill", buf.shape[1], buf.shape[0], alpha=True); o_.pixels.foreach_set(buf[::-1].ravel()); o_.filepath_raw = os.path.join(args.out, "spill.png"); o_.file_format = "PNG"; o_.save()
json.dump({"scale": args.scale, "cell": W_, "cols": NP_, "rows": [r[0] for r in rows]}, open(os.path.join(args.out, "spill.json"), "w"))
print("SPILL", W_, flush=True)
