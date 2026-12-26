"""Sabah olayı kartlarının sahneleri (build_events.py içinde çalışır)."""
SCENES = {}


def scene(f):
    SCENES[f.__name__] = f
    return f


def POSE(**k):
    """Ayakta, kolları ters kinematikle: lh/rh = (x, y, z) el yeri; diğerleri clips.py'deki gibi ('.' yerine '_')."""
    P = {"lh.ik": 1, "lh.free": 1, "rh.ik": 1, "rh.free": 1, "head.look": 1, "fl.x": -0.03, "fr.x": -0.03, "pel.dz": -0.015, "spine_01.x": 3, "spine_02.x": 3, "curl": 26, "fl.r": 8, "fr.r": 10, "fl.y": -0.06, "fr.y": 0.08}
    for s in ("lh", "rh"):
        x, y, z = k.pop(s, ((0.27 if s == "lh" else -0.27), 0.0, 0.86)); P.update({s + ".x": x, s + ".y": y, s + ".z": z})
    P.update(k.pop("p", {}))
    for q, v in k.items():
        P[q.replace("__", ".")] = v
    return P


def world_pt(root, p):
    return root @ Vector(p)


def sling_rifle(root, side=-1, lean=9, z0=0.72, back=0.17, out=0.13):
    """Omza asılı eski mavzer: namlu yukarı, kayış göğüsten geçer."""
    co, d = model("bolt_action_rifle_7_62"); ax = max(range(3), key=lambda i: d[i])
    e = bpy.data.objects.new("rifle", None); e.instance_type = "COLLECTION"; e.instance_collection = co; sc.collection.objects.link(e)
    A_ = {0: Matrix.Rotation(math.radians(float(os.environ.get("RSG", "-90"))), 4, "Y"), 1: Matrix.Rotation(math.radians(90), 4, "X"), 2: Matrix.Identity(4)}[ax]
    c = Matrix.Translation((side * out, back, z0 + d[ax] / 2)) @ Matrix.Rotation(math.radians(side * lean), 4, "Y") @ Matrix.Rotation(math.radians(-6), 4, "X") @ Matrix.Rotation(math.radians(25 * side), 4, "Z")
    e.matrix_world = root @ c @ A_ @ Matrix.Translation(-Vector((0, 0, d[2] / 2)))
    KEEP.add(e)
    return e


# ================================================================ KAPIDA: kapıya dayanan adam
FACE["yabanci"] = dict(FACE["survivor1"], extra=[(_H % "rectangular", 0.6), (_H % "fat-decr", 0.9), (_H % "age-incr", 0.5)], age=0.55, hat=("beanie", (0.10, 0.09, 0.075)), beard=((0.10, 0.075, 0.055), 0.022, 1.0), grey=0.25)
FACE["hekim"] = dict(FACE["survivor2"], extra=[(_H % "oval", 0.7), (_H % "fat-decr", 0.8), (_H % "age-incr", 0.6)], age=0.6, hat=(None, None), beard=((0.22, 0.20, 0.18), 0.006, 0.8), grey=0.55)


@scene
def yabanci(n):
    root = yawm(0.42, 8.2, 8)
    sp = dict(SPECS["guest3"], rig="none", shirt=("caban", (0.15, 0.135, 0.105)), pants=("ribbed_corduroy", (0.11, 0.095, 0.075)), scarf=("hessian_230", (0.27, 0.21, 0.13)), soot=0.8, cloth_blood=0.0, splats=0, blood=0.0, boot_top=0.34, tear=0.0, coat=True, gloves=(0.07, 0.055, 0.04), belt=True)
    P = POSE(lh=(0.30, -0.01, 0.84), rh=(-0.15, -0.17, 1.30), p={"pel.y": 2, "spine_02.z": 4, "gaze.p": 7, "gaze.w": -5, "rh.out": 0.1, "curl_r": 85, "curl_l": 40, "fl.y": -0.12, "fr.y": 0.10, "fl.x": 0.02, "pel.dx": 0.015})
    B = person(sp, P, root, face="yabanci", name="yabanci")
    scene_begin(pitch=-2.0, fov=48, h=1.6)
    sling_rifle(root, z0=0.80)
    st = cloth2("yb_strap", "brown_leather", (0.16, 0.10, 0.06), 0.3)
    tube([root @ Vector(p) for p in [(-0.13, 0.17, 1.66), (-0.15, 0.06, 1.545), (-0.15, -0.08, 1.46), (-0.16, -0.165, 1.30), (-0.17, -0.02, 1.08), (-0.13, 0.16, 0.98)]], 0.013, st)
    catcher(); env("bloem_train_track_cloudy", 31, 0.42, (0.80, 0.92, 1.12), 0.6)
    lamp("SUN", (0, 0, 5), 4.2, (1.0, 0.62, 0.34), 5, aim=(-2.0, -6.0, 3.9))          # arkadan doğan güneş: omuzda ince sıcak kenar
    lamp("SUN", (0, 0, 5), 0.45, (0.75, 0.86, 1.0), 40, aim=(2.5, 5.0, 2.0))
    fg = shoot(exposure=-0.1)
    bg = plate("bloem_train_track_cloudy", 31, -2.0, 48, 0.9)
    x, y = grid(); hz = 0.5 - math.tan(math.radians(2.0)) / math.tan(math.radians(24)) * EW / 2 / EH
    # şafak: gökte sıcak bir yarık, yerde mavi gölge, raylar boyunca pus
    l = lum(bg)[..., None]; bg = l + (bg - l) * 0.5
    sky = smooth(hz + 0.02, hz - 0.05, y)[..., None]
    bg = bg * (0.50 + 0.20 * sky) * np.array([0.92, 0.97, 1.06], np.float32)
    glow = np.exp(-((x - 0.56) / 0.26) ** 2 - ((y - hz) / 0.17) ** 2)[..., None]; bg = bg + glow * np.array([0.52, 0.30, 0.13], np.float32) * (0.30 + 0.70 * sky)
    mist = (np.exp(-((y - hz - 0.03) / 0.10) ** 2) * (0.35 + 0.6 * fbm2(5, 5, 2)))[..., None]
    mc = np.array([0.60, 0.53, 0.47], np.float32) * (0.75 + 0.45 * glow); bg = bg * (1 - 0.75 * mist) + mc * 0.75 * mist
    im = over(bg, fg)
    m2 = (np.exp(-((y - hz - 0.20) / 0.20) ** 2) * smooth(0.42, 0.8, fbm2(9, 4, 2)))[..., None] * 0.42; im = im * (1 - m2) + mc * 0.85 * m2
    finish(n, im, 1.15, 1.0, 1.0, (1.0, 0.985, 0.98), 0.5, 0.25)


# ================================================================ KAPIDA: yaralı hekim
def wrap(B, a, b, r0, r1, mat, turns=7, thick=0.0045):
    """Kola sarılı sargı bezi: üst üste binen sarımlar (a: dirsek, b: bilek; dünya noktaları)."""
    a, b = Vector(a), Vector(b); d = b - a; u = d.normalized(); s_ = u.orthogonal().normalized(); t_ = u.cross(s_); bm = bmesh.new(); N = 28; K = turns * 5; R_ = []
    rr = random.Random(5); ph = [rr.uniform(-1, 1) for _ in range(turns + 2)]
    for i in range(K + 1):
        t = i / K; q = t * turns; fr = q - int(q); r = r0 + (r1 - r0) * t + thick * (1.0 - fr) + 0.002 * ph[int(q)]; row = []
        for j in range(N):
            an = 2 * math.pi * j / N; p = a + d * t + u * 0.010 * math.sin(an + ph[int(q)] * 3) + (s_ * math.cos(an) + t_ * math.sin(an)) * r; row.append(bm.verts.new(p))
        R_.append(row)
    for p_, q_ in zip(R_, R_[1:]):
        for j in range(N):
            bm.faces.new((p_[j], p_[(j + 1) % N], q_[(j + 1) % N], q_[j]))
    me = bpy.data.meshes.new("w"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p_ in me.polygons:
        p_.use_smooth = True
    o = bpy.data.objects.new("wrap", me); sc.collection.objects.link(o); KEEP.add(o)
    return o




@scene
def hekim(n):
    root = yawm(-0.42, 4.3, 16)
    sp = dict(SPECS["guest1"], rig="none", guest=None, jacket=False, shirt=("caban", (0.13, 0.16, 0.20)), sleeve="roll", hem=0.02, weight=0.40, muscle=0.4, skin=(0.66, 0.48, 0.38), pants=("denim_fabric", (0.09, 0.10, 0.13)), scarf=None, cloth_blood=0.4, splats=2, soot=0.4, blood=0.05, tear=0.0, boot_top=0.12, belt=True, hair=((0.24, 0.225, 0.21), "short"), grey=0.6)
    P = POSE(rh=(0.09, -0.24, 1.16), lh=(-0.10, -0.27, 1.06), p={"spine_01.x": 9, "spine_02.x": 7, "spine_02.y": -6, "spine_03.y": -5, "gaze.p": 8, "gaze.r": 8, "gaze.w": -8, "pel.dz": -0.03, "rh.out": 0.2, "lh.out": 0.35, "curl_l": 45, "fl.y": -0.2, "fr.y": 0.12})
    B = person(sp, P, root, face="hekim", name="hekim"); rg = LAST["ch"].rig; MW = Matrix.Translation((0, 0, LAST["dz"])) @ root
    BZ = cloth2("hk_bnd", "rough_linen", (0.72, 0.68, 0.60), 0.25, dirt=0.25, blood=0.0, wear=0.2); BK = cloth2("hk_bld", "rough_linen", (0.30, 0.05, 0.035), 0.25, dirt=0.3, wear=0.2)
    el, wr = MW @ rg.H["lowerarm_r"], MW @ rg.H["hand_r"]
    wrap(B, el.lerp(wr, -0.05), el.lerp(wr, 1.02), 0.060, 0.044, BZ); wrap(B, el.lerp(wr, 0.42), el.lerp(wr, 0.62), 0.0565, 0.0545, BK, 2)
    # boyundan geçen askı ve stetoskop
    ch3 = lambda p: MW @ (rg.H["spine_03"] + rg.D["spine_03"] @ (Vector(p) - rg.head["spine_03"])); jn = LAST["ch"].h.joints["joint-neck"]; yf = jn.y
    mid = el.lerp(wr, 0.55); fr = (root.to_3x3() @ Vector((0, -1, 0)))
    for sx in (-0.012, 0.0, 0.012):
        tube([ch3((-0.055 + sx, yf + 0.09, jn.z + 0.015)), ch3((-0.085 + sx, yf - 0.01, jn.z + 0.03)), ch3((-0.10 + sx, yf - 0.13, jn.z - 0.10)), mid + fr * 0.075 + Vector((0, 0, 0.10)), mid + fr * 0.066 + Vector((sx, 0, 0.0)), mid - Vector((0, 0, 0.066)), mid - fr * 0.05 + Vector((0, 0, 0.02)), ch3((0.02, yf - 0.135, jn.z - 0.16)), ch3((0.09 + sx, yf - 0.05, jn.z + 0.01)), ch3((0.06 + sx, yf + 0.08, jn.z + 0.02))], 0.012, BZ)
    RB = plain_mat("hk_rub", (0.02, 0.02, 0.022), 0.35, nz=0.1); CR = plain_mat("hk_cr", (0.6, 0.6, 0.62), 0.2, 1.0, nz=0.1)
    tube([ch3((-0.095, yf - 0.14, jn.z - 0.19)), ch3((-0.10, yf - 0.145, jn.z - 0.10)), ch3((-0.085, yf - 0.06, jn.z + 0.02)), ch3((-0.03, yf + 0.085, jn.z + 0.045)), ch3((0.05, yf + 0.08, jn.z + 0.045)), ch3((0.09, yf - 0.05, jn.z + 0.02)), ch3((0.095, yf - 0.15, jn.z - 0.12)), ch3((0.075, yf - 0.17, jn.z - 0.27))], 0.0065, RB)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.022, depth=0.012, location=ch3((0.075, yf - 0.172, jn.z - 0.285))); cp = bpy.context.object; cp.rotation_euler = (math.radians(80), 0, math.radians(16)); cp.data.materials.append(CR); KEEP.add(cp)
    # gözlük
    hd = lambda p: MW @ (rg.H["head"] + rg.D["head"] @ (Vector(p) - rg.head["head"])); je = LAST["ch"].h.joints["joint-l-eye"]
    for sg in (-1, 1):
        tube([hd((sg * je.x + 0.021 * math.cos(q), je.y - 0.032, je.z - 0.001 + 0.0165 * math.sin(q))) for q in [2 * math.pi * k / 12 for k in range(12)]], 0.0012, CR, cyc=True)
        tube([hd((sg * (abs(je.x) + 0.021), je.y - 0.030, je.z + 0.004)), hd((sg * 0.074, je.y + 0.02, je.z + 0.004)), hd((sg * 0.080, je.y + 0.09, je.z - 0.004))], 0.0012, CR)
    tube([hd((-abs(je.x) + 0.021, je.y - 0.033, je.z + 0.003)), hd((0, je.y - 0.037, je.z + 0.006)), hd((abs(je.x) - 0.021, je.y - 0.033, je.z + 0.003))], 0.0012, CR)
    scene_begin(pitch=-3.6, fov=48, h=1.6)
    put("medical_box", root @ Vector((0.62, 0.10, 0)), rz=30)
    catcher()
    env("burnt_warehouse", 38, 0.9, (1, 1, 1), 0.8)
    lamp("AREA", (-2.0, 1.7, 1.9), 44, (1.0, 0.80, 0.58), 0.35, aim=(-0.42, 4.3, 1.45))      # içerideki gaz lambası
    lamp("AREA", (0.6, 0.8, 1.8), 7, (0.75, 0.85, 1.0), 1.4, aim=(-0.42, 4.3, 1.3))
    fg = shoot(exposure=-0.5)
    bg = plate("burnt_warehouse", 38, -3.6, 48, 1.4); x, y = grid()
    l = lum(bg)[..., None]; bg = l + (bg - l) * 0.7 * (1 - smooth(0.6, 0.9, l)); bg = bg ** 1.5 * (0.52 + 0.36 * smooth(0.75, 1.0, l)) * np.array([0.98, 0.99, 1.0], np.float32)
    im = over(bg, fg)
    # kapıdan taşan ışık: parlak yerler kenarları yıkar, havada toz
    bl = gaussian_filter(np.clip(lum(im) - 0.55, 0, 1), EW / 26.0)[..., None]; im = im + bl * np.array([0.95, 0.90, 0.80], np.float32) * 0.75
    du = (smooth(0.5, 0.85, fbm2(9, 5, 3)) * 0.10)[..., None]; im = im * (1 - du) + np.array([0.75, 0.70, 0.62], np.float32) * du
    finish(n, im, 1.0, 1.0, 0.9, (1.0, 0.985, 0.96), 0.5, 0.25)


# ================================================================ KEŞİF: tramvay hattında sürü
@scene
def suru(n):
    zs = ["walker", "walker2", "walker3", "walker5", "office", "coat", "runner", "soldier"]; L = []
    for i, z in enumerate(zs):
        sd = SPECS[z].get("seed", 5); g = dict(GAITS[SPECS[z].get("gait2") or GAIT_OF.get(z, "limp")])
        ch = make_char(z, SPECS[z])
        for t in (0.1, 0.55):
            B = bake(ch, z_walk(g, t, sd, SPECS[z].get("tilt", 8) * 0.8), Matrix(), True, 0.0)
            B.coll.use_fake_user = True; L.append(B.coll)
            for o in B.coll.objects:
                KEEP.add(o)
    scene_begin(pitch=-1.0, fov=42, h=1.7)
    r = np.random.default_rng(12); k = 0
    for q in range(420):
        d = 17 + 75 * r.random() ** 1.1; hw = 1.0 + 0.16 * d; x = float(np.clip(r.normal(0, 0.62), -1.7, 1.7)) * hw + 0.03 * d
        if q < 9:
            d = 12.5 + 0.9 * q; x = [-3.2, 0.4, 2.9, -1.3, -4.6, 1.6, 4.4, -2.4, 0.2][q]
        e = bpy.data.objects.new("z", None); e.instance_type = "COLLECTION"; e.instance_collection = L[int(r.integers(len(L)))]; sc.collection.objects.link(e)
        e.location = (x, d, 0); e.rotation_euler = (0, 0, math.radians(float(r.normal(0, 13)))); e.scale = (float(r.uniform(0.95, 1.06)),) * 3
    catcher(200); env("bloem_train_track_cloudy", -147, 0.55, (0.92, 0.97, 1.03), 0.5); lamp("SUN", (0, 0, 5), 1.6, (1.0, 0.93, 0.84), 20, aim=(1.0, -6.0, 2.6))
    fg = shoot(exposure=-0.7); d, al = depth()
    bg = plate("bloem_train_track_cloudy", -147, -1.0, 42, 0.8)
    x, y = grid(); hz = 0.5 - math.tan(math.radians(1.0)) / math.tan(math.radians(21)) * EW / 2 / EH
    l = lum(bg)[..., None]; bg = l + (bg - l) * 0.35; bg = bg * 0.60
    mc = np.array([0.46, 0.455, 0.44], np.float32)
    f = (np.exp(-((y - hz) / 0.13) ** 2) * (0.55 + 0.4 * fbm2(5, 5, 2)))[..., None]; bg = bg * (1 - f) + mc * f
    fz = (1 - np.exp(-np.clip(d - 10, 0, None) / 26))[..., None] * 0.94
    c = fg[..., :3]; cl = lum(c)[..., None]; c = (cl + (c - cl) * 0.45) * 0.85; c = np.where(al[..., None] > 0.05, c * (1 - fz) + mc * fz, c)
    im = over(bg, np.dstack([c, fg[..., 3]]))
    du = (smooth(hz - 0.05, hz + 0.25, y) * smooth(0.5, 0.85, fbm2(9, 5, 3)))[..., None] * 0.22; im = im * (1 - du) + np.array([0.50, 0.47, 0.42], np.float32) * du
    finish(n, im, 1.05, 1.05, 0.95, (1.0, 0.99, 0.95), 0.6, 0.35)


# ================================================================ HAVA: lodos
def gull(loc, rz, roll, flap, s=1.0):
    """Martı: gövde, kuyruk, iki kırık kanat (uçları koyu)."""
    bm = bmesh.new()
    secs = []
    N = 14
    for i in range(-N, N + 1):
        t = i / N; a = abs(t); sp = t * 0.62; z = (0.11 * a / 0.45 if a < 0.45 else 0.11 - 0.10 * (a - 0.45) / 0.55) * flap; y = 0.02 - 0.10 * a / 0.45 if a < 0.45 else -0.08 + 0.20 * (a - 0.45) / 0.55; ch_ = 0.15 * (1 - 0.35 * a) * (1 - max(0, a - 0.8) / 0.2 * 0.85)
        secs.append([bm.verts.new((sp, y - ch_ * 0.4, z)), bm.verts.new((sp, y - ch_ * 0.1, z + 0.014 * (1 - a))), bm.verts.new((sp, y + ch_ * 0.6, z - 0.006))])
    for p_, q_ in zip(secs, secs[1:]):
        for j in range(2):
            bm.faces.new((p_[j], q_[j], q_[j + 1], p_[j + 1]))
    me = bpy.data.meshes.new("g"); bm.to_mesh(me); bm.free()
    W = plain_mat("g_w", (0.62, 0.64, 0.66), 0.8, nz=0.1); K_ = plain_mat("g_k", (0.05, 0.05, 0.055), 0.8, nz=0.1)
    me.materials.append(W); me.materials.append(K_)
    for p_ in me.polygons:
        p_.use_smooth = True; p_.material_index = 1 if abs(p_.center.x) > 0.50 else 0
    o = bpy.data.objects.new("g", me); sc.collection.objects.link(o); M_ = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Diagonal((s, s, s, 1)); o.matrix_world = M_
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10); b = bpy.context.object; b.matrix_world = M_ @ Matrix.Translation((0, 0.03, -0.01)) @ Matrix.Diagonal((0.055, 0.21, 0.052, 1)); b.data.materials.append(W)
    for p_ in b.data.polygons:
        p_.use_smooth = True
    return o


@scene
def lodos(n):
    scene_begin(pitch=3.2, fov=55, h=1.6)
    r = np.random.default_rng(4)
    for (x, y_, z, rz, ro, fl, s) in [(-2.2, 9, 2.7, 150, 24, 1.0, 1.1), (1.1, 13, 4.1, 165, -14, 0.4, 1.1), (2.6, 11, 3.0, 140, 30, 1.2, 1.1), (4.9, 17, 4.6, 160, 8, 0.7, 1.1), (-4.6, 19, 4.9, 170, -20, 1.0, 1.1), (0.0, 24, 6.0, 150, 10, 0.2, 1.1), (6.6, 25, 5.2, 158, 20, 1.0, 1.1), (3.2, 30, 7.4, 150, -8, 0.6, 1.1), (-1.6, 33, 7.0, 150, 12, 0.9, 1.1)]:
        gull((x, y_, z), rz + 180, ro, fl, s)
    env("seal_point_rocks", -22, 0.5, (0.8, 0.9, 1.0), 0.3)
    fg = shoot(exposure=-0.4)
    bg = plate("seal_point_rocks", -22, 3.2, 55, 0.6); x, y = grid(); hz = 0.5 + math.tan(math.radians(3.2)) / math.tan(math.radians(27.5)) * EW / 2 / EH
    l = lum(bg)[..., None]; bg = l + (bg - l) * 0.22
    sky = smooth(hz + 0.004, hz - 0.004, y)[..., None]
    # fırtına: göğü kurşunlaştır, bulut kütlelerini koyult, ufukta ince bir aydınlık bırak
    c = fbm2(21, 3, 2, 6); c2 = fbm2(33, 6, 3, 5); dk = (0.42 + 0.55 * smooth(0.30, 0.72, 0.65 * c + 0.35 * c2)); up = smooth(hz, 0.0, y)
    s_ = (bg ** 1.6) * (dk * (1 - 0.40 * up) + 0.22 * np.exp(-((y - hz) / 0.10) ** 2))[..., None] * 1.05
    sea = np.clip(bg, 0, 1) ** 1.25 * (0.62 + 0.40 * smooth(0.55, 0.9, l[..., 0]))[..., None]
    bg = (sea * (1 - sky) + s_ * sky) * np.array([0.95, 0.99, 1.03], np.float32)
    im = over(bg, np.dstack([fg[..., :3] * 1.0, fg[..., 3]]))
    # rüzgârla savrulan serpinti
    sp = (np.exp(-((y - hz - 0.10) / 0.13) ** 2) * smooth(0.52, 0.8, fbm2(8, 10, 2, 5)))[..., None] * 0.35; im = im * (1 - sp) + np.array([0.60, 0.64, 0.67], np.float32) * sp
    finish(n, im, 1.0, 0.98, 1.0, (0.98, 1.0, 1.02), 0.6, 0.3)



def flame(loc, h=0.03, col=(1.0, 0.52, 0.14), e=60.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=loc); o = bpy.context.object
    for v in o.data.vertices:
        t = (v.co.z + 1) / 2; v.co.x *= (1 - t) ** 0.7 * 1.2 + 0.05; v.co.y *= (1 - t) ** 0.7 * 1.2 + 0.05
    o.scale = (h * 0.28, h * 0.28, h * 0.5)
    m = bpy.data.materials.new("fl"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); nb = NB(m); em_ = nb.node("ShaderNodeEmission", i_Strength=e); em_.inputs[0].default_value = (*col, 1); ou = nb.node("ShaderNodeOutputMaterial"); nb.link(em_.outputs[0], ou.inputs[0])
    o.data.materials.append(m); o.visible_shadow = False
    return o


def bloom(im, th=0.7, r=30.0, k=0.6, tint=(1, 0.85, 0.65)):
    b = np.clip(lum(im) - th, 0, 1); g = gaussian_filter(b, EW / r) * 0.6 + gaussian_filter(b, EW / (r * 4)) * 0.4
    return im + g[..., None] * np.array(tint, np.float32) * k


# ================================================================ TELSİZ: bodrumdaki sesler
@scene
def bodrum(n):
    root = yawm(0.62, 2.02, -62)
    sp = dict(SPECS["survivor1_rifle"]); [sp.pop(k, None) for k in ("gun", "laser", "armor_vest", "pouches", "rucksack", "backpack")]
    P = POSE(rh=(-0.20, -0.52, 1.02), lh=(0.125, -0.27, 1.38), p={"spine_01.x": 16, "spine_02.x": 13, "spine_03.x": 8, "pel.dy": 0.05, "pel.dz": -0.06, "gaze.p": 22, "gaze.w": 6, "gaze.r": -8, "curl": 48, "curl_l": 60, "lh.out": -0.25, "lh.up": -0.6})
    person(sp, P, root, face="survivor1")
    scene_begin(pitch=-6.0, fov=48, h=1.40, pos=(0.06, -0.42), dof=2.06, fstop=4.0)
    wd = pbr("masa", "old_planks_02", 1.1, (0.55, 0.42, 0.32), dirt=0.45, bump=0.5)
    boxo((0.0, 1.62, 0.80), (2.4, 0.75, 0.045), wd, bev=0.004)
    wl = pbr("duvar", "old_stone_wall_02", 2.4, (0.62, 0.56, 0.50), dirt=0.55, bump=1.0)
    boxo((0, 2.95, 1.2), (7, 0.2, 4), wl, bev=0)
    zt = 0.823
    put("vintage_radio_transceiver", (0.03, 1.66, zt), rz=-10)
    put("Lantern_01", (-0.52, 1.50, zt), rz=20); flame((-0.52, 1.50, zt + 0.118), 0.034, e=45); lamp("POINT", (-0.52, 1.44, zt + 0.16), 13, (1.0, 0.60, 0.28), 0.03)
    lamp("POINT", (-0.42, 1.34, zt + 0.42), 11, (1.0, 0.64, 0.33), 0.08)
    put("metal_jug", (-0.98, 1.72, zt), rz=40, scale=0.8); put("clipboard", (-0.22, 1.36, zt), rz=74)
    put("pastic_torch_6v", (0.52, 1.38, zt), rz=150)
    put("caged_hanging_light", (-1.35, 2.35, 1.62))
    env(None, 0, 0.020, (0.45, 0.62, 1.0)); lamp("AREA", (1.9, 2.75, 2.3), 26, (0.50, 0.66, 1.0), 0.5, aim=(0.45, 2.0, 1.2))
    im = shoot(exposure=0.9, film=False)[..., :3]; x, y = grid()
    im = bloom(im, 0.75, 34, 0.9, (1.0, 0.62, 0.30))
    sm = (smooth(0.45, 0.85, fbm2(14, 4, 2)) * 0.10 * np.exp(-((x - 0.30) / 0.3) ** 2))[..., None]; im = im * (1 - sm) + np.array([0.75, 0.45, 0.22], np.float32) * sm
    finish(n, im, 1.0, 1.0, 0.95, (1.0, 0.99, 0.98), 0.45, 0.2)


# ================================================================ BULUNTU: cepteki mektup
def paper(name, w, h, dpi, draw, base=(203, 184, 148), seed=1, blood=()):
    """Eski kâğıt dokusu: leke, kat izi, el yazısı."""
    from PIL import ImageDraw
    W_, H_ = int(w * dpi), int(h * dpi); r = np.random.default_rng(seed); a = np.zeros((H_, W_), np.float32); k = 1.0
    for i in range(6):
        g = r.random((3 * 2 ** i + 3, 4 * 2 ** i + 3)).astype(np.float32); yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); a += k * map_coordinates(g, [yy / H_ * 3 * 2 ** i + 1, xx / W_ * 4 * 2 ** i + 1], order=3, mode="nearest"); k *= 0.55
    a = (a - a.min()) / (a.max() - a.min()); yy, xx = np.mgrid[0:H_, 0:W_] / np.array([H_, W_], np.float32)[:, None, None]; e = np.minimum(np.minimum(xx, 1 - xx) * w / h, np.minimum(yy, 1 - yy))
    c = np.array(base, np.float32)[None, None] * (0.80 + 0.26 * a - 0.25 * np.exp(-e / 0.05) * (0.4 + a))[..., None]
    im = PILImage.fromarray(np.clip(c, 0, 255).astype(np.uint8)); draw(im, ImageDraw.Draw(im)); c = np.asarray(im).astype(np.float32)
    for (bx, by, br, bk) in blood:
        d = np.hypot((xx - bx) * w / h, yy - by) + 0.10 * (a - 0.5); m = np.clip((br - d) / 0.025, 0, 1) * bk * (0.65 + 0.35 * a) + np.exp(-((d - br) / 0.008) ** 2) * 0.25 * bk; c = c * (1 - m[..., None]) + np.array([62, 14, 9], np.float32) * m[..., None]
    bi = bpy.data.images.new(name, W_, H_); px = np.ones((H_, W_, 4), np.float32); px[..., :3] = np.clip(c / 255.0, 0, 1)[::-1]; bi.pixels.foreach_set(px.ravel()); bi.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; nb = NB(m); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    uv = nb.node("ShaderNodeUVMap"); t = nb.node("ShaderNodeTexImage"); t.image = bi; nb.link(uv.outputs[0], t.inputs[0]); nb.link(t.outputs[0], b.inputs["Base Color"])
    tc = nb.node("ShaderNodeTexCoord"); bp = nb.node("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.002; nb.link(nb.noise(tc.outputs["Object"], 55, 4.0, 0.6), bp.inputs["Height"]); nb.link(bp.outputs[0], b.inputs["Normal"])
    return m


def sheet(w, h, mat, hf, nx=60, ny=40, thick=0.0006):
    """hf(u, v) -> z: katlı, kıvrık kâğıt."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(((i / nx - 0.5) * w, (j / ny - 0.5) * h, hf(i / nx, j / ny))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i])); f.smooth = True
            for l_, (p, q) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l_[uv].uv = (p / nx, q / ny)
    me = bpy.data.meshes.new("sh"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("sh", me); sc.collection.objects.link(o)
    md = o.modifiers.new("s", "SOLIDIFY"); md.thickness = thick
    return o


@scene
def mektup(n):
    from PIL import ImageFont
    fn = os.path.join(TEX, "fonts", "Caveat.ttf"); ink = (28, 32, 66)

    def write(im, d, lines, size, x0, y0, dy, sl=0.0):
        r = random.Random(4)
        for q, t in enumerate(lines):
            x = x0 + r.uniform(-4, 4); y = y0 + q * dy
            for ch_ in t:
                f = ImageFont.truetype(fn, int(size * r.uniform(0.96, 1.05))); c = tuple(int(v * r.uniform(0.8, 1.25)) for v in ink); d.text((x, y + r.uniform(-1.5, 1.5) + sl * x), ch_, font=f, fill=c); x += d.textlength(ch_, font=f) * 1.0
    env_ = paper("zarf", 0.22, 0.125, 4600, lambda im, d: (write(im, d, ["Rıhtım Cad. 14", "kömürlük"], 118, 300, 190, 120, -0.02)), (196, 172, 130), 3, ((0.93, 0.15, 0.24, 0.85), (0.10, 0.92, 0.10, 0.6)))
    let_ = paper("mektup", 0.21, 0.15, 4600, lambda im, d: ([d.line([(0, y), (im.width, y)], fill=(150, 150, 165), width=2) for y in range(80, im.height, 72)], write(im, d, ["Döşemenin altında.", "Ne bulursan senindir.", "", "Beni beklemeyin."], 82, 90, 60, 72, -0.01)), (214, 204, 178), 8, ((0.04, 0.10, 0.16, 0.7),))
    scene_begin(pitch=-38, fov=36, h=0.80, pos=(0, 0), dof=1.12, fstop=4.0)
    gr = pbr("yer", "cobblestone_embedded_asphalt", 1.6, (0.62, 0.62, 0.64), dirt=0.4, bump=1.0, wet=0.75)
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 4, 0)); g_ = bpy.context.object; g_.data.materials.append(gr)
    e = sheet(0.22, 0.125, env_, lambda u, v: 0.002 + 0.004 * math.sin(u * 5) * v + 0.010 * max(0, u - 0.8) * 4 * v); e.location = (0.04, 0.98, 0.012); e.rotation_euler = (math.radians(6), math.radians(-2), math.radians(9))
    l_ = sheet(0.21, 0.15, let_, lambda u, v: 0.010 * abs(v - 0.5) * 2 + 0.003 * math.sin(u * 7 + v * 3)); l_.location = (-0.20, 1.12, 0.014); l_.rotation_euler = (math.radians(1), math.radians(1), math.radians(-13))
    put("vintage_pocket_watch", (0.235, 1.045, 0.026), rz=-14, tilt=(-86, 0))
    env("bloem_train_track_cloudy", 31, 0.35, (0.8, 0.92, 1.1), 0.5)
    lamp("SUN", (0, 0, 5), 1.7, (1.0, 0.74, 0.50), 4, aim=(3.2, -2.4, 3.4))
    im = shoot(exposure=-0.15, film=False)[..., :3]
    finish(n, im, 1.1, 1.0, 0.95, (1.0, 0.99, 0.97), 0.6, 0.25)


# ================================================================ GARDA: son konserve
@scene
def kavga(n):
    def crew(b):
        sp = dict(SPECS[b + "_rifle"]); [sp.pop(k, None) for k in ("gun", "laser", "armor_vest", "pouches", "rucksack", "backpack", "strap", "canteen")]
        return sp
    ra = yawm(-0.36, 2.75, 78); rb = yawm(0.36, 2.72, -78)          # yüz yüze
    can = Vector((0.02, 2.60, 1.20))
    L = lambda r_, p: r_.inverted() @ Vector(p)
    a1, a2 = L(ra, can + Vector((-0.02, -0.015, 0.0))), L(ra, (0.22, 2.80, 1.36)); b1, b2 = L(rb, can + Vector((0.035, 0.0, -0.01))), L(rb, (-0.20, 2.62, 1.33))
    PA = POSE(rh=tuple(a1), lh=tuple(a2), p={"spine_01.x": 9, "spine_02.x": 9, "spine_03.x": 5, "spine_03.z": 8, "gaze.p": 4, "gaze.w": -4, "gaze.r": 8, "pel.dz": -0.07, "fl.y": -0.24, "fr.y": 0.26, "fr.p": 16, "curl": 70, "lh.out": 0.5, "rh.out": 0.35})
    PB = POSE(lh=tuple(b1), rh=tuple(b2), p={"spine_01.x": 4, "spine_02.x": 3, "spine_03.x": -2, "spine_03.z": -8, "gaze.p": 6, "gaze.w": 3, "gaze.r": -7, "pel.dz": -0.05, "fr.y": -0.18, "fl.y": 0.24, "curl": 70, "lh.out": 0.35, "rh.out": 0.5})
    person(crew("survivor1"), PA, ra, face="survivor1", name="survivor1"); person(crew("survivor2"), PB, rb, face="survivor2", name="survivor2")
    scene_begin(pitch=-6.5, fov=50, h=1.62)
    put("can_rusted", can - Vector((0, 0, 0.055)), rz=20, tilt=(6, -14), scale=0.72)
    boxo((-1.55, 3.1, 0.90), (1.3, 0.8, 0.05), pbr("ms", "old_planks_02", 1.1, (0.55, 0.42, 0.32), dirt=0.4)); put("pot_enamel_01", (-1.74, 3.02, 0.925), rz=30, scale=1.15); put("russian_food_cans_01", (-1.18, 2.88, 0.925), rz=-20); put("Lantern_01", (-1.42, 2.98, 0.925))
    flame((-1.42, 2.98, 0.925 + 0.118), 0.034, e=45)
    lamp("POINT", (-1.75, 1.9, 1.55), 62, (1.0, 0.62, 0.32), 0.10); lamp("AREA", (2.6, 3.6, 2.3), 60, (0.62, 0.76, 1.0), 0.8, aim=(0.1, 2.7, 1.4)); lamp("AREA", (0.3, 0.3, 2.0), 11, (0.9, 0.9, 1.0), 1.2, aim=(0, 2.7, 1.3))
    bgp = plate("abandoned_tiled_room", 62, -5.0, 50, 1.6); l = lum(bgp)[..., None]; x, y = grid()
    bgp = (l + (bgp - l) * 0.6) ** 1.9; warm = np.exp(-((x - 0.10) / 0.33) ** 2 - ((y - 0.55) / 0.7) ** 2)[..., None]
    bgp = bgp * (0.16 * np.array([0.72, 0.86, 1.15], np.float32) + 0.62 * warm * np.array([1.1, 0.78, 0.48], np.float32)); win = smooth(0.72, 0.98, l); bgp = bgp + win * np.array([0.10, 0.14, 0.20], np.float32)
    env(None, 0, 0.05, (0.55, 0.7, 1.0))
    fg = shoot(exposure=-0.2); im = bloom(over(bgp, fg), 0.75, 34, 0.7, (1.0, 0.65, 0.35))
    finish(n, im, 1.08, 1.0, 0.95, (1.0, 0.99, 0.97), 0.5, 0.25)


# ================================================================ GARDA: jeneratör öksürüyor
@scene
def jenerator(n):
    root = yawm(-0.62, 3.05, 58)
    sp = dict(SPECS["survivor2_rifle"]); [sp.pop(k, None) for k in ("gun", "laser", "armor_vest", "pouches", "rucksack", "backpack", "strap", "canteen")]
    P = POSE(rh=(-0.10, -0.62, 0.47), lh=(0.20, -0.56, 0.56), p={"pel.dz": -0.47, "pel.dy": 0.04, "pel.x": 14, "spine_01.x": 16, "spine_02.x": 14, "spine_03.x": 9, "gaze.p": 34, "gaze.w": -4, "fl.y": -0.24, "fr.y": 0.46, "fr.p": 62, "fr.z": 0.02, "fl.r": 14, "fr.k": 0.12, "fl.k": 0.10, "curl": 60, "lh.out": 0.4, "rh.out": 0.3})
    person(sp, P, root, face="survivor2", name="survivor2")
    scene_begin(pitch=-13.5, fov=48, h=1.45)
    put("portable_generator", (0.10, 2.92, 0), rz=-16, scale=1.05); put("metal_toolbox", (-0.62, 2.30, 0), rz=30); put("metal_jerrycan", (0.98, 3.25, 0), rz=-30); put("pipe_wrench", (-0.18, 2.35, 0.01), rz=60)
    put("portable_searchlight", (0.62, 2.25, 0.0), rz=205)
    BLK = plain_mat("kab", (0.015, 0.015, 0.017), 0.5, nz=0.2)
    tube([(0.42, 3.05, 0.12), (0.75, 3.35, 0.02), (1.3, 3.2, 0.012), (1.75, 3.9, 0.012), (2.6, 4.2, 0.012), (3.3, 5.6, 0.012)], 0.011, BLK); tube([(0.42, 3.08, 0.12), (0.6, 3.7, 0.02), (0.2, 4.4, 0.012), (0.9, 5.0, 0.012), (1.6, 6.3, 0.012)], 0.011, BLK)
    pl = plate("overcast_industrial_courtyard", 100, -13.5, 48, 0.7); l = lum(pl)[..., None]; pl = l + (pl - l) * 0.5
    PM = proj_mat("mekan", pl, 0.9, 0.035, 0.75, 0.25, 0.5); quad([(-30, -1, 0), (30, -1, 0), (30, 11.5, 0), (-30, 11.5, 0)], PM); quad([(-30, 11.5, 0), (30, 11.5, 0), (30, 11.5, 14), (-30, 11.5, 14)], PM)
    lamp("SPOT", (0.62, 2.34, 0.19), 170, (1.0, 0.90, 0.74), 0.04, aim=(-0.15, 3.0, 0.45), spot=95, blend=0.8)
    lamp("SPOT", (4.6, 9.5, 3.4), 3600, (1.0, 0.86, 0.66), 0.12, aim=(0.2, 3.0, 0.5), spot=50, blend=0.6)          # arkada titreyen projektör
    lamp("AREA", (-3.5, 5.0, 4.0), 260, (0.45, 0.60, 1.0), 2.0, aim=(-0.3, 3.0, 0.7))
    env(None, 0, 0.015, (0.45, 0.6, 1.0))
    im = shoot(exposure=0.15, film=False)[..., :3]; x, y = grid()
    # teklerken attığı mavi-gri duman
    f = fbm2(31, 7, 4, 6); cx = 0.60 + 0.20 * (0.48 - y) + 0.05 * (fbm2(3, 1, 4, 3) - 0.5); w = 0.022 + 0.20 * np.clip(0.50 - y, 0, 1)
    sm = (np.exp(-((x - cx) / w) ** 2) * smooth(0.52, 0.40, y) * smooth(0.25, 0.75, f) * (0.80 - 0.5 * np.clip(0.6 - y, 0, 1)))[..., None]
    im = im * (1 - sm) + np.array([0.40, 0.385, 0.36], np.float32) * sm * (0.7 + 0.6 * f[..., None]); im = bloom(im, 0.7, 34, 0.6)
    finish(n, im, 1.08, 1.0, 0.95, (1.0, 1.0, 1.0), 0.5, 0.25)



# ================================================================ GARDA: kilitli ambar
def reel(loc, rz=0.0, tilt=0.0, r=0.46, w=0.42):
    """Ahşap makarada kalın bakır kablo. rz: aksın yönü; tilt 0: yuvarlanacak gibi dik."""
    M_ = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(90 + tilt), 4, "Y")
    wd = pbr("makara", "weathered_planks", 0.9, (0.75, 0.62, 0.48), dirt=0.45, bump=0.7); st = plain_mat("mk_st", (0.10, 0.07, 0.05), 0.6, 0.8, nz=0.6)
    cu = plain_mat("mk_cu", (0.58, 0.24, 0.11), 0.34, 1.0, nz=0.5, scale=18, bumpv=0.1)
    for sg in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=0.045); o = bpy.context.object; o.matrix_world = M_ @ Matrix.Translation((0, 0, sg * w / 2)); o.data.materials.append(wd); b = o.modifiers.new("b", "BEVEL"); b.width = 0.006; b.segments = 2
        for k in range(6):
            q = 2 * math.pi * k / 6; bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.014, depth=0.02); o = bpy.context.object; o.matrix_world = M_ @ Matrix.Translation((r * 0.62 * math.cos(q), r * 0.62 * math.sin(q), sg * (w / 2 + 0.028))); o.data.materials.append(st)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.014); o = bpy.context.object; o.matrix_world = M_ @ Matrix.Translation((0, 0, sg * (w / 2 + 0.022))); o.data.materials.append(st)
    n_ = 15; d = (w - 0.05) / n_; bm = bmesh.new(); N = 72; prof = []
    for k in range(n_):
        for j in range(6):
            q = math.pi * j / 6; prof.append((r * 0.74 + d * 0.5 * math.sin(q) + 0.004 * math.sin(k * 7.0), -w / 2 + 0.025 + d * (k + 0.5) - d * 0.5 * math.cos(q)))
    R_ = [[bm.verts.new((p * math.cos(2 * math.pi * i / N), p * math.sin(2 * math.pi * i / N), z)) for i in range(N)] for p, z in prof]
    for a_, b_ in zip(R_, R_[1:]):
        for i in range(N):
            bm.faces.new((a_[i], a_[(i + 1) % N], b_[(i + 1) % N], b_[i]))
    me = bpy.data.meshes.new("cu"); bm.to_mesh(me); bm.free(); me.materials.append(cu)
    for p_ in me.polygons:
        p_.use_smooth = True
    o = bpy.data.objects.new("cu", me); sc.collection.objects.link(o); o.matrix_world = M_


def ibeam(a, b, mat, h=0.22, w=0.12, t=0.014, roll=0.0):
    a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat("Y", "Z").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Y"); M_ = Matrix.Translation((a + b) / 2) @ q
    for (dx, dz, sx, sz) in ((0, h / 2, w, t), (0, -h / 2, w, t), (0, 0, t, h)):
        o = boxo((0, 0, 0), (sx, d.length, sz), mat, bev=0.003); o.matrix_world = M_ @ Matrix.Translation((dx, 0, dz))


def sagsheet(loc, w, l, rz, tilt, mat, sag=0.25, n=11):
    """Sarkmış oluklu sac."""
    bm = bmesh.new(); nx, ny = n * 8, 14; V = [[bm.verts.new(((i / nx - 0.5) * w, (j / ny - 0.5) * l, 0.022 * math.sin(2 * math.pi * n * i / nx) - sag * (j / ny) ** 2 + 0.05 * math.sin(3 * i / nx + 4 * j / ny))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i])); f.smooth = True
    me = bpy.data.meshes.new("sac"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("sac", me); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rz)); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.002


@scene
def ambar(n):
    root = yawm(-1.05, 4.3, 128)
    sp = dict(SPECS["survivor1_rifle"]); [sp.pop(k, None) for k in ("gun", "laser", "armor_vest", "pouches", "canteen", "strap")]
    P = POSE(rh=(-0.24, -0.44, 1.18), lh=(0.24, -0.12, 0.98), p={"spine_01.x": 6, "spine_02.x": 4, "gaze.p": 0, "gaze.w": 16, "fl.y": -0.22, "fr.y": 0.16, "fr.p": 12, "curl": 70, "pel.dz": -0.03})
    person(sp, P, root, face="survivor1", name="survivor1"); rg = LAST["ch"].rig; hr = Matrix.Translation((0, 0, LAST["dz"])) @ root @ rg.H["hand_r"]
    scene_begin(pitch=-8.5, fov=56, h=1.62)
    RS = pbr("pas", "rusty_metal_02", 1.2, (0.55, 0.45, 0.40), dirt=0.4, metal=0.3); SC = pbr("sac", "rusty_corrugated_iron", 2.0, (0.6, 0.55, 0.52), dirt=0.4, metal=0.2)
    ibeam((-2.6, 7.2, 3.4), (2.6, 5.4, 0.12), RS, roll=8); ibeam((-4.4, 7.6, 3.0), (3.9, 7.2, 3.35), RS); sagsheet((2.1, 5.9, 2.35), 2.2, 2.6, 24, (-38, 14), SC, 0.5); sagsheet((-2.7, 6.0, 2.75), 1.7, 2.2, -18, (-24, -10), SC, 0.4)
    reel((0.86, 3.35, 0.46), 24); reel((1.62, 3.95, 0.40), -38, r=0.40, w=0.34); reel((0.20, 4.75, 0.36), 70, r=0.36, w=0.3)
    put("wooden_military_crate", (2.35, 3.5, 0), rz=-22); put("wooden_military_crate", (2.40, 3.55, 0.462), rz=-12); put("wooden_crate_02", (-2.35, 3.55, 0), rz=20); put("wooden_crate_01", (-2.30, 3.60, model("wooden_crate_02")[1].z), rz=-8, scale=0.8)
    put("metal_toolbox", (-0.10, 2.75, 0), rz=30); put("rusted_wheel_rim_01", (-1.55, 3.05, 0), rz=0)
    r = np.random.default_rng(6); bk = pbr("tugla", "factory_brick", 0.6, (0.8, 0.7, 0.65), dirt=0.3)
    for q in range(150):
        x_, y_ = r.normal(1.1, 1.3), 5.2 + abs(r.normal(0, 0.8)); s_ = r.uniform(0.04, 0.16); boxo((x_, y_, s_ * 0.3), (s_ * 1.6, s_, s_ * 0.7), bk, r.uniform(0, 180), (r.uniform(-30, 30), r.uniform(-30, 30)), 0.008)
    for k in range(5):
        tube([(0.3 + 0.5 * k, 7.0 - 0.2 * k, 3.4), (0.32 + 0.5 * k, 6.9 - 0.2 * k, 2.7 - 0.1 * k), (0.40 + 0.47 * k, 6.9 - 0.2 * k, 2.2 + 0.15 * math.sin(k * 3))], 0.007, RS)
    fl = pbr("zemin", "damaged_concrete_floor_02", 2.6, (0.62, 0.58, 0.54), dirt=0.5, bump=0.8, wet=0.35); quad([(-12, -1, 0), (12, -1, 0), (12, 9, 0), (-12, 9, 0)], fl)
    br = pbr("dv", "broken_brick_wall", 2.6, (0.75, 0.66, 0.60), dirt=0.55, bump=1.0); quad([(-5.6, 8.2, -0.1), (5.6, 8.2, -0.1), (5.6, 8.2, 5), (-5.6, 8.2, 5)], br); quad([(-4.6, -1, -0.1), (-5.0, 8.3, -0.1), (-5.0, 8.3, 5), (-4.6, -1, 5)], br); quad([(4.9, 8.3, -0.1), (4.7, -1, -0.1), (4.7, -1, 5), (4.9, 8.3, 5)], br)
    put("steel_frame_shelves_03", (-3.5, 7.7, 0), rz=0); put("steel_frame_shelves_02", (3.6, 7.75, 0), rz=90); put("steel_frame_shelves_03", (-0.6, 7.75, 0), rz=0); put("hand_truck", (-2.0, 6.9, 0), rz=150)
    # çöken tavandan inen gün ışığı + el feneri
    lamp("SPOT", (0.9, 7.6, 8.0), 11000, (0.84, 0.92, 1.0), 0.2, aim=(0.7, 5.0, 0.0), spot=44, blend=0.6); lamp("AREA", (0.7, 6.4, 3.9), 420, (0.75, 0.87, 1.0), 1.6, aim=(0.4, 6.8, 0))
    fd = (Vector((1.1, 3.6, 0.5)) - hr).normalized(); f_ = put("vintage_flashlight", hr + fd * 0.05, rz=math.degrees(math.atan2(fd.y, fd.x)) + 90, scale=0.8)
    lamp("SPOT", hr + fd * 0.22, 420, (1.0, 0.86, 0.64), 0.03, aim=(1.0, 3.6, 0.5), spot=46, blend=0.6); lamp("AREA", (-2.6, 0.6, 2.6), 9, (0.7, 0.82, 1.0), 1.6, aim=(0, 4, 0.8))
    env(None, 0, 0.05, (0.6, 0.78, 1.0))
    im = shoot(exposure=0.25, film=False)[..., :3]; d, al = depth(40.0); x, y = grid()
    sh = np.zeros((EH, EW), np.float32)
    for (x0, w0, k0) in ((0.50, 0.05, 0.9), (0.60, 0.03, 0.6), (0.69, 0.045, 0.5)):
        c = x0 + 0.10 * (y - 0.1); sh += k0 * np.exp(-((x - c) / (w0 * (0.6 + 0.8 * y))) ** 2)
    sh *= (0.55 + 0.45 * fbm2(17, 9, 5)) * smooth(1.05, 0.1, y) * smooth(3.6, 5.2, d); im = im + sh[..., None] * np.array([0.30, 0.32, 0.33], np.float32)
    du = (smooth(0.45, 0.85, fbm2(9, 5, 3)) * 0.16 * smooth(2.5, 7, d))[..., None]; im = im * (1 - du) + np.array([0.46, 0.45, 0.43], np.float32) * du
    finish(n, bloom(im, 0.75, 34, 0.5, (0.95, 0.97, 1.0)), 1.12, 1.0, 0.95, (1.0, 0.995, 0.97), 0.55, 0.25)


# ================================================================ su
def water(size=60.0, z=0.0, scale=0.7, wind=5.0, chop=1.0, col=(0.012, 0.020, 0.022), res=16, t=2.0, spat=26):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, z)); o = bpy.context.object
    m = o.modifiers.new("o", "OCEAN"); m.geometry_mode = "GENERATE"; m.repeat_x = m.repeat_y = max(1, int(size / spat)); m.spatial_size = spat; m.resolution = res; m.viewport_resolution = res; m.wave_scale = scale; m.wind_velocity = wind; m.choppiness = chop; m.time = t; m.wave_scale_min = 0.0; m.random_seed = 3
    mt = bpy.data.materials.new("su"); mt.use_nodes = True; nb = NB(mt); b = mt.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.06; b.inputs["IOR"].default_value = 1.33
    tc = nb.node("ShaderNodeTexCoord"); bp = nb.node("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.30; bp.inputs["Distance"].default_value = 0.03; nb.link(nb.noise(tc.outputs["Object"], 5.5, 4.0, 0.6, 0.4), bp.inputs["Height"]); nb.link(bp.outputs[0], b.inputs["Normal"])
    o.data.materials.append(mt); o.location = (-size / 2, -4, z)
    return o


# ================================================================ KEŞİF: batık mavnadaki sandık
@scene
def mavna(n):
    for (z_, x_, y_, rz_, t_) in (("walker4", -1.55, 8.6, 14, 0.1), ("walker3", 0.75, 9.8, -10, 0.55)):
        sd = SPECS[z_].get("seed", 5); g = dict(GAITS[GAIT_OF.get(z_, "limp")]); ch = make_char(z_, SPECS[z_]); B = bake(ch, z_walk(g, t_, sd, 8), yawm(x_, y_, rz_, -0.95), False)
        for o in B.coll.objects:
            KEEP.add(o); sc.collection.objects.link(o)
    scene_begin(pitch=-9.5, fov=58, h=1.35)
    RS = pbr("sac", "rusty_metal_04", 2.6, (0.60, 0.50, 0.44), dirt=0.5, metal=0.15, bump=0.6); R2 = pbr("kab", "rusty_metal_02", 1.2, (0.45, 0.36, 0.31), dirt=0.5, metal=0.2)
    W_, L_, H_ = 3.1, 12.5, 2.75
    for sg in (-1, 1):          # borda sacı içeri eğik, postalar
        quad([(sg * (W_ - 0.35), -1, -1.4), (sg * (W_ - 0.35), L_, -1.4), (sg * W_, L_, H_), (sg * W_, -1, H_)], RS)
        for k in range(17):
            y_ = 0.4 + 0.75 * k; ibeam((sg * (W_ - 0.42), y_, -1.3), (sg * (W_ - 0.09), y_, H_), R2, 0.16, 0.09, 0.012, 90)
        for z_ in (0.55, 1.65):
            x0 = sg * (W_ - 0.20 + 0.05 * z_); ibeam((x0, -1, z_), (x0, L_, z_), R2, 0.12, 0.08, 0.012)
    quad([(-W_, L_, -1.4), (W_, L_, -1.4), (W_, L_, H_), (-W_, L_, H_)], RS)
    hy0, hy1, hx = 4.1, 6.6, 1.05          # ambar ağzı
    for pts in ([(-W_, -1, H_), (W_, -1, H_), (W_, hy0, H_), (-W_, hy0, H_)], [(-W_, hy1, H_), (W_, hy1, H_), (W_, L_, H_), (-W_, L_, H_)], [(-W_, hy0, H_), (-hx, hy0, H_), (-hx, hy1, H_), (-W_, hy1, H_)], [(hx, hy0, H_), (W_, hy0, H_), (W_, hy1, H_), (hx, hy1, H_)]):
        quad(pts, RS)
    for k in range(17):
        y_ = 0.4 + 0.75 * k
        if not hy0 < y_ < hy1:
            ibeam((-W_, y_, H_ - 0.09), (W_, y_, H_ - 0.09), R2, 0.18, 0.1, 0.012)
    for (a_, b_) in (((-hx, hy0), (hx, hy0)), ((-hx, hy1), (hx, hy1)), ((-hx, hy0), (-hx, hy1)), ((hx, hy0), (hx, hy1))):
        ibeam((*a_, H_ - 0.02), (*b_, H_ - 0.02), R2, 0.26, 0.09, 0.014)
    for sx in (-0.21, 0.21):
        tube([(-1.75 + sx, 5.1, H_ + 0.2), (-1.72 + sx, 5.05, 1.2), (-1.68 + sx, 5.0, -1.0)], 0.018, R2)
    for k in range(9):
        tube([(-1.96, 5.08, 2.6 - 0.32 * k), (-1.54, 5.08, 2.6 - 0.32 * k)], 0.012, R2)
    put("old_military_crate", (0.42, 3.75, -0.10), rz=-22, tilt=(5, -10), scale=1.15, part=r"_a($|\.)"); put("wooden_crate_02", (1.95, 5.6, -0.22), rz=30, tilt=(10, 6)); put("barrel_03", (-2.0, 3.6, -0.42), rz=0, tilt=(74, 12)); put("lifebuoy", (-0.80, 3.35, -0.03), rz=30, tilt=(-86, 4), scale=0.8); put("plastic_jerrycan", (1.6, 3.3, -0.12), rz=50, tilt=(80, 10))
    r = np.random.default_rng(3); wd = pbr("tahta", "old_planks_02", 1.0, (0.4, 0.33, 0.27), dirt=0.4)
    for q in range(16):
        boxo((r.uniform(-2.2, 2.2), r.uniform(3.0, 8), 0.0), (r.uniform(0.25, 0.9), r.uniform(0.05, 0.12), 0.02), wd, r.uniform(0, 180), (r.uniform(-4, 4), r.uniform(-4, 4)), 0.004)
    water(26, 0.0, 0.10, 2.2, 0.4, (0.010, 0.016, 0.013), 12, 3.0, 13)
    lamp("SPOT", (0.35, 5.6, 9.0), 5200, (0.80, 0.92, 1.0), 0.3, aim=(0.35, 5.0, 0.0), spot=24, blend=0.5); lamp("AREA", (0, 5.35, H_ + 0.1), 60, (0.75, 0.88, 1.0), 1.8, aim=(0, 5.3, 0))
    lamp("SPOT", (0.35, 0.2, 1.25), 300, (1.0, 0.90, 0.74), 0.03, aim=(0.45, 4.4, 0.25), spot=40, blend=0.7); lamp("AREA", (0.0, 11.9, 1.7), 7, (0.55, 0.75, 0.9), 1.6, aim=(0, 8, 0.6))
    env(None, 0, 0.004, (0.5, 0.7, 1.0))
    im = shoot(exposure=0.5, film=False)[..., :3]; d, al = depth(40.0); x, y = grid()
    sh = np.zeros((EH, EW), np.float32)
    for (x0, w0, k0) in ((0.47, 0.05, 0.8), (0.56, 0.06, 1.0), (0.64, 0.03, 0.5)):
        sh += k0 * np.exp(-((x - x0 - 0.05 * (y - 0.3)) / (w0 * (0.7 + 0.5 * y))) ** 2)
    sh *= (0.45 + 0.55 * fbm2(17, 8, 4)) * smooth(0.80, 0.25, y) * smooth(3.6, 5.6, d); im = im + sh[..., None] * np.array([0.13, 0.16, 0.17], np.float32)
    finish(n, bloom(im, 0.7, 34, 0.6, (0.9, 0.97, 1.0)), 1.15, 0.95, 0.95, (0.97, 1.0, 1.0), 0.5, 0.2)



# ================================================================ RIHTIM: Takacı Şükrü
FACE["sukru"] = dict(FACE["survivor2"], extra=[(_H % "square", 0.6), (_H % "fat-incr", 0.3), (_H % "age-incr", 0.9), (_E % "nose-left-dilatation", 0.6), (_E % "nose-right-dilatation", 0.6)], age=0.72, hat=("beanie", (0.055, 0.075, 0.11)), beard=((0.30, 0.285, 0.265), 0.010, 1.0), grey=0.75)


def taka(M_, L=7.6, B_=1.28):
    """Ahşap taka: bindirme kaplamalı tekne, küpeşte, güverte, köşk, direk, lastik usturmaçalar."""
    objs = []
    yt = (0, math.pi / 2, 0); paint = pbr("tk_boya", "distressed_painted_planks", 1.5, (0.42, 0.95, 1.35), dirt=0.45, bump=0.6, rot=yt); red = pbr("tk_alt", "distressed_painted_planks", 1.5, (1.0, 0.26, 0.20), dirt=0.55, bump=0.6, rot=yt); wh2 = pbr("tk_bant", "distressed_painted_planks", 1.5, (2.0, 2.05, 2.15), dirt=0.4, bump=0.6, rot=yt); wht = pbr("tk_beyaz", "distressed_painted_planks", 1.5, (2.0, 2.05, 2.15), dirt=0.4, bump=0.6)
    dk = pbr("tk_guv", "old_planks_02", 1.2, (0.62, 0.52, 0.42), dirt=0.45, bump=0.6); wd = pbr("tk_ahs", "weathered_planks", 0.8, (0.55, 0.38, 0.25), dirt=0.4)
    h2 = L / 2
    hb = lambda t: B_ * max(0.0, (1 - max(0.0, t) ** 2.6)) ** 0.75 * (1 - 0.28 * max(0.0, -t) ** 2.4)
    sh = lambda t: 0.78 + 0.62 * max(0.0, t) ** 2.1 + 0.22 * max(0.0, -t) ** 2
    kz = lambda t: -0.42 + 0.55 * max(0.0, t - 0.55) ** 1.5 * 2.2
    NS, NP, SUB = 60, 9, 4; bm = bmesh.new(); rows = {}
    for sg in (-1, 1):
        G = []
        for i in range(NS + 1):
            t = -1 + 2 * i / NS; row = []
            for p in range(NP):
                for q in range(SUB):
                    v = (p + q / (SUB - 1) * 0.999) / NP; b = hb(t) * (1 - (1 - v) ** 2.3) ** 0.62 * (0.93 + 0.07 * v); z = kz(t) + (sh(t) - kz(t)) * v
                    out = 0.016 * (1 - q / (SUB - 1)); rk = 0.32 * max(0.0, t) ** 3 * v        # baş bodoslaması öne yatar; her tahta alttakine biner
                    row.append(bm.verts.new((t * h2 + rk, sg * (b + out * min(1, hb(t) * 4)), z)))
            G.append(row)
        for i in range(NS):
            for j in range(NP * SUB - 1):
                f = bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]) if sg > 0 else (G[i][j + 1], G[i + 1][j + 1], G[i + 1][j], G[i][j]))
                zc = sum(v.co.z for v in f.verts) / 4; f.material_index = 1 if zc < 0.10 else (2 if zc > sh(-1 + 2 * (i + 0.5) / NS) - 0.13 else 0)
        rows[sg] = G
    for j in range(NP * SUB - 1):      # ayna kıç
        bm.faces.new((rows[1][0][j], rows[1][0][j + 1], rows[-1][0][j + 1], rows[-1][0][j])).material_index = 0
    me = bpy.data.meshes.new("tekne"); bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in (paint, red, wh2)]
    o = bpy.data.objects.new("tekne", me); sc.collection.objects.link(o); o.matrix_world = M_; objs.append(o); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.04; m.offset = -1
    T_ = lambda p: M_ @ Vector(p)
    for sg in (-1, 1):
        ts = [-1 + 2 * i / 24 for i in range(25)]
        tube([T_((t * h2 + 0.32 * max(0, t) ** 3, sg * (hb(t) + 0.02), sh(t) + 0.02)) for t in ts], 0.042, wd); tube([T_((t * h2 + 0.27 * max(0, t) ** 3, sg * (hb(t) * 0.995 + 0.03), sh(t) - 0.15)) for t in ts], 0.026, wd)
    tube([T_((h2 * 0.93, 0, -0.2)), T_((h2 * 1.03, 0, 0.7)), T_((h2 * 1.12, 0, 1.52))], 0.06, wd)
    N = 40; V = []; bm = bmesh.new()
    for i in range(N + 1):
        t = -0.985 + 1.93 * i / N; V.append([bm.verts.new((t * h2, sg * hb(t) * 0.96, sh(t) - 0.34)) for sg in (-1, 1)])
    for p, q in zip(V, V[1:]):
        bm.faces.new((p[0], q[0], q[1], p[1]))
    me = bpy.data.meshes.new("guv"); bm.to_mesh(me); bm.free(); me.materials.append(dk); o = bpy.data.objects.new("guv", me); sc.collection.objects.link(o); o.matrix_world = M_

    def bx(c, d, mat, rz=0.0, tilt=(0, 0), bev=0.012):
        o = boxo((0, 0, 0), d, mat, bev=bev); o.matrix_world = M_ @ Matrix.Translation(c) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Euler((math.radians(tilt[0]), math.radians(tilt[1]), 0)).to_matrix().to_4x4(); return o
    zd = 0.50; gl = bpy.data.materials.new("cam"); gl.use_nodes = True; b = gl.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.012, 0.016, 0.018, 1); b.inputs["Roughness"].default_value = 0.12
    cx = -2.15; bx((cx, 0, zd + 0.78), (1.35, 1.42, 1.56), wht); bx((cx + 0.04, 0, zd + 1.60), (1.62, 1.66, 0.06), paint)
    for sg in (-1, 1):
        for xx in (-0.33, 0.30):
            bx((cx + xx, sg * 0.708, zd + 1.12), (0.44, 0.02, 0.42), gl, bev=0.003)
            for (ax_, az, w_, hh) in ((0, 0.225, 0.52, 0.04), (0, -0.225, 0.52, 0.04), (0.24, 0, 0.04, 0.46), (-0.24, 0, 0.04, 0.46)):
                bx((cx + xx + ax_, sg * 0.715, zd + 1.12 + az), (w_, 0.03, hh), wd, bev=0.004)
    for yy in (-0.44, 0.0, 0.44):
        bx((cx + 0.678, yy, zd + 1.12), (0.02, 0.36, 0.42), gl, bev=0.003)
    IR = pbr("tk_demir", "rusty_metal_02", 0.8, (0.45, 0.38, 0.34), metal=0.4); tube([T_((cx - 0.4, 0.35, zd + 1.6)), T_((cx - 0.4, 0.35, zd + 2.25)), T_((cx - 0.48, 0.35, zd + 2.36))], 0.045, IR)
    tube([T_((0.35, 0, zd)), T_((0.30, 0, 3.6))], 0.055, wd); RP = cloth2("tk_halat", "hessian_230", (0.36, 0.29, 0.19), 0.2, dirt=0.4)
    for e in ((h2 * 1.05, 0, 1.45), (cx + 0.5, 0.6, zd + 1.65), (cx + 0.5, -0.6, zd + 1.65)):
        tube([T_((0.30, 0, 3.45)), T_(e)], 0.008, RP)
    tube([T_((0.33, 0, 1.35)), T_((2.3, 0.1, 2.55))], 0.035, wd); tube([T_((2.3, 0.1, 2.55)), T_((2.3, 0.1, 1.5))], 0.007, RP)
    for (tx_, sg) in ((-2.7, -1), (-0.9, -1), (0.9, -1), (2.2, -1)):
        t = tx_ / h2; e = put("old_tyre", (0, 0, 0)); e.matrix_world = M_ @ Matrix.Translation((tx_, sg * (hb(t) + 0.15), sh(t) - 0.44)) @ Matrix.Rotation(math.radians(sg * -82), 4, "X") @ Matrix.Diagonal((0.72, 0.72, 0.72, 1)); tube([T_((tx_, sg * hb(t), sh(t) + 0.03)), T_((tx_, sg * (hb(t) + 0.10), sh(t) - 0.42))], 0.011, RP)
    return zd, hb, sh, T_, bx


@scene
def tuccar(n):
    Mb = Matrix.Translation((-0.10, 8.3, -0.30)) @ Matrix.Rotation(math.radians(9), 4, "Z") @ Matrix.Rotation(math.radians(-1.6), 4, "X"); zd = 0.50
    root = Mb @ yawm(-0.72, 0.10, -58, zd)
    sp = dict(SPECS["guest1"], rig="none", guest=None, jacket=True, shirt=("caban", (0.075, 0.095, 0.13)), sleeve="long", hem=0.03, weight=0.62, muscle=0.6, skin=(0.60, 0.40, 0.30), pants=("cotton_jersey", (0.52, 0.24, 0.045)), vest=("cotton_jersey", (0.52, 0.24, 0.045)), scarf=None, cloth_blood=0.0, splats=0, soot=0.5, blood=0.0, tear=0.0, boot_top=0.4, boots=(0.02, 0.022, 0.025), belt=False)
    P = POSE(rh=(-0.10, -0.58, 1.20), lh=(0.24, -0.50, 1.24), p={"spine_01.x": 10, "spine_02.x": 8, "spine_03.z": 4, "gaze.p": 4, "gaze.w": 52, "gaze.r": 4, "neck_01.z": 20, "fl.y": -0.20, "fr.y": 0.18, "curl": 78, "pel.dz": -0.05})
    person(sp, P, root, face="sukru", name="sukru"); rg = LAST["ch"].rig; MW = Matrix.Translation((0, 0, LAST["dz"])) @ root; hr, hl = MW @ rg.H["hand_r"], MW @ rg.H["hand_l"]
    scene_begin(pitch=-6.6, fov=50, h=1.78)
    zd, hb, sh, T_, bx = taka(Mb)
    # yük: sandıklar, bidonlar; üstünde kaldırılan branda
    C = [("wooden_crate_02", (0.55, 0.0), 0, 1.0), ("wooden_military_crate", (1.35, -0.30), 8, 1.0), ("wooden_crate_01", (1.35, 0.42), -6, 1.0), ("metal_jerrycan_green", (0.02, -0.55), 80, 1.0), ("metal_jerrycan", (0.02, 0.42), 70, 1.0), ("wooden_crate_01", (0.75, -0.62), 4, 0.8)]
    for (m_, (x_, y_), rz_, k_) in C:
        e = put(m_, (0, 0, 0)); e.matrix_world = Mb @ Matrix.Translation((x_, y_, zd)) @ Matrix.Rotation(math.radians(rz_), 4, "Z") @ Matrix.Diagonal((k_, k_, k_, 1))
    e = put("medical_box", (0, 0, 0)); e.matrix_world = Mb @ Matrix.Translation((0.50, -0.10, zd + model("wooden_crate_02")[1].z)) @ Matrix.Rotation(math.radians(12), 4, "Z")
    ih = Mb.inverted(); h1, h2_ = ih @ hr, ih @ hl; hm = (h1 + h2_) / 2; NX, NY = 90, 60; bm = bmesh.new(); V = []; xe = 2.45; x0 = hm.x + 0.02
    f1, f2 = fbm2(61, 5, 3, 5), fbm2(62, 9, 7, 5)
    for i in range(NX + 1):
        u = i / NX; row = []
        for j in range(NY + 1):
            v = j / NY; op = smooth(0.80, 0.38, u); yn = -0.98 + 1.02 * op; yn = yn + (hm.y - 0.16 - yn) * math.exp(-(u / 0.13) ** 2); y_ = yn + (0.98 - yn) * v; x_ = x0 + (xe - x0) * u          # küpeşte tarafı açık: altından yük görünür
            f1_ = lambda a_, b_, F: float(F[int(np.clip(b_, 0, 1) * (EH - 1)), int(np.clip(a_, 0, 1) * (EW - 1))]) - 0.5
            n1, n2 = f1_(u, v, f1), f1_(u, v, f2); ed = math.exp(-(v / 0.10) ** 2) * op          # katlanıp sarkan kenar
            top = 0.60 + 0.05 * math.sin(4 * u + 3 * v); lift = (hm.z - zd - top) * math.exp(-(u / 0.24) ** 1.4) * (0.30 + 0.70 * math.exp(-((y_ - hm.y) / 0.40) ** 2)); side = smooth(0.74, 0.99, abs(y_)) * (0.55 if u > 0.3 else 0.55 * u / 0.3); end = smooth(0.80, 1.0, u) * 0.60
            fold = 0.045 * math.sin(26 * v + 9 * u + 7 * n1) * (0.35 + 0.65 * math.exp(-(u / 0.35) ** 2)) + 0.030 * math.sin(17 * u + 5 * v + 9 * n2)
            row.append(bm.verts.new((x_ + 0.05 * n2, y_ + 0.05 * n1, zd + max(0.02, top + lift - max(side, end) - 0.16 * ed) + 0.16 * n1 + 0.09 * n2 + fold)))
        V.append(row)
    for i in range(NX):
        for j in range(NY):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1])); f.smooth = True
    me = bpy.data.meshes.new("branda"); bm.to_mesh(me); bm.free(); me.materials.append(pbr("branda_yesil", "rough_linen", 0.5, (0.17, 0.165, 0.10), dirt=0.6, bump=0.3)); o = bpy.data.objects.new("branda", me); sc.collection.objects.link(o); o.matrix_world = Mb; m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.004; m = o.modifiers.new("ss", "SUBSURF"); m.levels = m.render_levels = 1
    # rıhtım: taş kenar, baba, halat
    st = pbr("rihtim", "large_sandstone_blocks", 2.2, (0.42, 0.42, 0.42), dirt=0.5, bump=0.8, wet=0.5); boxo((0, 4.2, -1.0), (30, 4.6, 2.0), st, bev=0.05); IR = pbr("baba", "rusty_metal_02", 0.7, (0.35, 0.30, 0.28), metal=0.4)
    for bx_ in (-2.35, 2.75):
        for (r_, h_, z_) in ((0.17, 0.30, 0.15), (0.24, 0.09, 0.33), (0.26, 0.04, 0.02)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r_, depth=h_, location=(bx_, 6.05, z_)); o = bpy.context.object; o.data.materials.append(IR); m = o.modifiers.new("b", "BEVEL"); m.width = 0.03; m.segments = 3; [setattr(p_, "use_smooth", True) for p_ in o.data.polygons]
    RP = cloth2("rh_halat", "hessian_230", (0.085, 0.066, 0.042), 0.2, dirt=0.5)
    for (bx_, tx_) in ((-2.35, -3.3), (2.75, 3.4)):
        for k in range(3):
            tube([(bx_ + 0.19 * math.cos(q), 6.05 + 0.19 * math.sin(q), 0.12 + 0.045 * k) for q in [2 * math.pi * i / 14 for i in range(14)]], 0.021, RP, cyc=True)
        e_ = T_((tx_, -hb(tx_ / 3.8), sh(tx_ / 3.8) + 0.04)); a_ = Vector((bx_, 6.24, 0.16)); tube([a_, a_.lerp(e_, 0.35) - Vector((0, 0, 0.14)), a_.lerp(e_, 0.7) - Vector((0, 0, 0.10)), e_], 0.021, RP)
    water(120, -0.30, 0.13, 3.5, 0.8, (0.012, 0.020, 0.022), 14, 4.0, 24)
    env("abandoned_slipway", 0, 0.85, (0.92, 0.97, 1.05), 0.6); lamp("SUN", (0, 0, 5), 2.6, (1.0, 0.90, 0.78), 10, aim=(4.0, 3.4, 1.2))
    fg = shoot(exposure=0.60); d, al = depth(120.0); x, y = grid(); hz = 0.5 - math.tan(math.radians(6.6)) / math.tan(math.radians(25)) * EW / 2 / EH
    bg = plate("abandoned_slipway", 0, -6.6, 50, 0.6); l = lum(bg)[..., None]; bg = l + (bg - l) * 0.45
    mc = np.array([0.60, 0.61, 0.61], np.float32); f = (np.exp(-((y - hz) / 0.11) ** 2) * (0.55 + 0.4 * fbm2(5, 5, 2)))[..., None]; bg = (bg * 0.78) * (1 - f) + mc * f
    fz = (1 - np.exp(-np.clip(d - 10, 0, None) / 24))[..., None] * 0.97; c = np.where(al[..., None] > 0.05, fg[..., :3] * (1 - fz) + mc * fz, fg[..., :3])
    im = over(bg, np.dstack([c, fg[..., 3]]))
    fu = (np.exp(-((x - 0.225 - 0.12 * (0.24 - y)) / (0.010 + 0.12 * np.clip(0.22 - y, 0, 1))) ** 2) * smooth(0.22, 0.16, y) * smooth(0.25, 0.75, fbm2(31, 7, 4, 6)) * 0.55)[..., None]; im = im * (1 - fu) + 0.30 * fu
    finish(n, im, 1.05, 1.05, 0.95, (0.99, 1.0, 1.01), 0.5, 0.3)



# ================================================================ GARDA: peronda köpek
def flames(cx, cy, w, h, seed=3, n=13):
    """Ekran uzayında alev dilleri; (EH, EW) yoğunluk."""
    x, y = grid(); asp = EW / EH; r = np.random.default_rng(seed); out = np.zeros((EH, EW), np.float32); w1, w2 = fbm2(seed, 26, 5, 4) - 0.5, fbm2(seed + 1, 60, 12, 4)
    for k in range(n):
        bx = cx + w * r.normal(0, 0.42); hh = h * r.uniform(0.35, 1.0) * math.exp(-((bx - cx) / w) ** 2 * 0.8); t = np.clip((cy - y) / hh, -0.2, 1.6); ww = w * r.uniform(0.13, 0.24) * np.clip(1.05 - t, 0, 1) ** 0.75 * (0.55 + 0.9 * np.clip(t, 0, 1) * (1 - np.clip(t, 0, 1)) * 2.2)
        xc = bx + w * 0.55 * t * (w1 * 1.5) + w * 0.12 * np.sin(t * 5 + k * 1.7) * t; out += np.exp(-((x - xc) / np.maximum(ww, 1e-4)) ** 2) * smooth(-0.12, 0.05, t) * smooth(1.05, 0.55, t) * (0.6 + 0.4 * r.random())
    return np.clip(out * (0.45 + 0.9 * w2), 0, 2.2)


def fire_rgb(f):
    f = f[..., None]; return np.concatenate([1.25 * f ** 0.75, 0.62 * f ** 1.35, 0.17 * f ** 2.4], -1)


DOG = {        # zincir: baştan kuyruğa / kökten uca (x, y, z, yarıçap); köpek +X'e bakar
    "govde": [(0.27, 0, 0.275, .118), (0.17, 0, 0.245, .142), (0.02, 0, 0.215, .140), (-0.16, 0.01, 0.190, .134), (-0.31, 0.015, 0.165, .122), (-0.38, 0.02, 0.15, .10)],
    "boyun": [(0.425, 0, 0.545, .070), (0.37, 0, 0.455, .080), (0.30, 0, 0.36, .102), (0.22, 0, 0.29, .125)],
    "kafa": [(0.515, 0, 0.590, .052), (0.470, 0, 0.603, .073), (0.425, 0, 0.592, .072)],
    "cene": [(0.652, 0, 0.553, .027), (0.615, 0, 0.560, .036), (0.565, 0, 0.568, .043), (0.500, 0, 0.576, .055)],
    "altcene": [(0.628, 0, 0.528, .016), (0.575, 0, 0.528, .024), (0.500, 0, 0.535, .040), (0.45, 0, 0.545, .05)],
    "but": [(-0.29, -0.075, 0.155, .105), (-0.20, -0.12, 0.125, .092), (-0.09, -0.155, 0.085, .055)],
    "incik": [(-0.09, -0.155, 0.080, .046), (-0.18, -0.185, 0.055, .034), (-0.27, -0.200, 0.040, .028)],
    "ayak": [(-0.27, -0.205, 0.034, .028), (-0.17, -0.215, 0.028, .026), (-0.085, -0.222, 0.030, .033), (-0.055, -0.224, 0.026, .027)],
    "kutuk": [(0.20, -0.075, 0.215, .078), (0.215, -0.118, 0.150, .054), (0.235, -0.135, 0.102, .042)],
    "omuz": [(0.20, 0.07, 0.215, .082), (0.17, 0.105, 0.12, .056), (0.16, 0.115, 0.055, .044)],
    "onkol": [(0.16, 0.115, 0.052, .042), (0.32, 0.115, 0.048, .033), (0.43, 0.115, 0.040, .030), (0.485, 0.115, 0.034, .037), (0.515, 0.115, 0.028, .029)],
    "kuyruk": [(-0.44, 0.0, 0.12, .045), (-0.53, -0.07, 0.050, .037), (-0.52, -0.20, 0.036, .034), (-0.42, -0.31, 0.034, .030), (-0.29, -0.36, 0.028, .020)]}


def dog(M_, look=0.0, nod=0.0, tilt_=0.0, fur=190000, seed=5):
    """Sokak köpeği: gövde küre zincirlerinden, kürk tek tek teller. look: başın yana dönüşü (derece)."""
    rng = np.random.default_rng(seed); HK = 1.20; pv = Vector((0.33, 0, 0.40)); RH = Matrix.Translation(pv) @ Matrix.Rotation(math.radians(look), 4, "Z") @ Matrix.Rotation(math.radians(nod), 4, "Y") @ Matrix.Rotation(math.radians(tilt_), 4, "X") @ Matrix.Diagonal((HK, HK, HK, 1)) @ Matrix.Translation(-pv - Vector((0.035, 0, 0.055)))
    RN = Matrix.Translation(pv) @ Matrix.Rotation(math.radians(look * 0.5), 4, "Z") @ Matrix.Translation(-pv); C = {}
    for k, pts in DOG.items():
        q = []
        for (x_, y_, z_, r_) in pts:
            v = Vector((x_, y_, z_))
            if k in ("kafa", "cene", "altcene") or (k == "boyun" and x_ > 0.4):
                v = RH @ v; r_ = r_ * HK
            elif k == "boyun" and x_ > 0.33:
                v = RN @ v
            q.append((*v, r_))
        C[k] = np.array(q, np.float32)
    bm = bmesh.new()
    for k, q in C.items():
        for a_, b_ in zip(q, q[1:]):
            L_ = np.linalg.norm(b_[:3] - a_[:3]); n_ = max(2, int(L_ / (0.18 * min(a_[3], b_[3]))))
            for i in range(n_ + 1):
                c = a_ + (b_ - a_) * i / n_; sx = (1, 0.86, 1.08) if k == "govde" else (1, 1, 1); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation(c[:3]) @ Matrix.Diagonal((c[3] * sx[0], c[3] * sx[1], c[3] * sx[2], 1)))
    me = bpy.data.meshes.new("kopek"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("kopek", me); sc.collection.objects.link(o)
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.0085; m.use_smooth_shade = True; m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = 9
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me2 = bpy.data.meshes.new_from_object(e); bpy.data.objects.remove(o); o = bpy.data.objects.new("kopek", me2); sc.collection.objects.link(o); o.matrix_world = M_
    me2.materials.clear(); me2.materials.append(plain_mat("k_deri", (0.055, 0.036, 0.024), 0.75, nz=0.3))
    me2.calc_loop_triangles(); V = np.empty(len(me2.vertices) * 3, np.float32); me2.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N_ = np.empty(len(V) * 3, np.float32); me2.vertices.foreach_get("normal", N_); N_ = N_.reshape(-1, 3); T = np.empty(len(me2.loop_triangles) * 3, np.int32); me2.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    # kulaklar: dik, uçları hafif öne düşük
    ears = []
    for sg in (-1, 1):
        bm = bmesh.new(); G = []
        for i in range(13):
            t = i / 12; w_ = 0.036 * (1 - t) ** 0.62 * (1 + 0.35 * math.sin(math.pi * t)); row = []
            for j in range(9):
                u = j / 8 * 2 - 1; bend = 0.055 * max(0, t - 0.70) ** 1.5 * 1.6; row.append(bm.verts.new(RH @ Vector((0.430 + 0.012 * t - 0.016 * (1 - u * u) * (1 - t) + bend + w_ * 0.30 * u * sg, sg * (0.050 + 0.028 * t) + w_ * u * 0.92, 0.638 + 0.112 * t - bend * 0.8))))
            G.append(row)
        for i in range(12):
            for j in range(8):
                f = bm.faces.new((G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j])); f.smooth = True
        em_ = bpy.data.meshes.new("kulak"); bm.to_mesh(em_); bm.free(); em_.materials.append(plain_mat("k_kulak", (0.10, 0.055, 0.042), 0.7, nz=0.3)); eo = bpy.data.objects.new("kulak", em_); sc.collection.objects.link(eo); eo.matrix_world = M_; m = eo.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.004; ears.append(em_)
    # göz, burun
    blk = plain_mat("k_burun", (0.008, 0.007, 0.007), 0.28, nz=0.1); eye = plain_mat("k_goz", (0.020, 0.009, 0.004), 0.04, nz=0.0)
    for sg in (-1, 1):
        for (p_, r_, mt, sc_) in (((0.512, sg * 0.0425, 0.609), 0.0112, eye, (1, 1, 1)), ((0.509, sg * 0.0415, 0.609), 0.0125, blk, (0.85, 1, 0.92))):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=r_); q = bpy.context.object; q.matrix_world = M_ @ RH @ Matrix.Translation(p_) @ Matrix.Diagonal((*sc_, 1)); q.data.materials.append(mt); [setattr(f, "use_smooth", True) for f in q.data.polygons]
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.005); q = bpy.context.object; q.matrix_world = M_ @ RH @ Matrix.Translation((0.684, sg * 0.0085, 0.559)); q.data.materials.append(plain_mat("k_delik", (0.001, 0.001, 0.001), 0.9))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1); q = bpy.context.object; q.matrix_world = M_ @ RH @ Matrix.Translation((0.674, 0, 0.563)) @ Matrix.Diagonal((0.013, 0.019, 0.0135, 1)); q.data.materials.append(blk); [setattr(f, "use_smooth", True) for f in q.data.polygons]
    # kürk: her kök en yakın zincir parçasına bağlanır; yön parçanın ucuna doğru, boy bölgeye göre
    LN = {"govde": .034, "boyun": .046, "kafa": .013, "cene": .0065, "altcene": .008, "but": .032, "incik": .016, "ayak": .008, "kutuk": .022, "omuz": .026, "onkol": .013, "kuyruk": .060}; seg = []; nm = []
    for k, q in C.items():
        for a_, b_ in zip(q, q[1:]):
            seg.append(np.concatenate([a_, b_])); nm.append(k)
    seg = np.array(seg, np.float32); p, nn = _scatter(V, N_, T, np.ones(len(T), bool), fur, rng); A, B2 = seg[:, :3], seg[:, 4:7]; best = np.full(len(p), 9.0); bi = np.zeros(len(p), int); d = np.zeros_like(p)
    for i in range(len(seg)):
        ab = B2[i] - A[i]; t = np.clip(((p - A[i]) @ ab) / (ab @ ab), 0, 1); q = np.linalg.norm(p - (A[i] + t[:, None] * ab), axis=1) - (seg[i, 3] + (seg[i, 7] - seg[i, 3]) * t); mk = q < best; best[mk] = q[mk]; bi[mk] = i; d[mk] = ab / np.linalg.norm(ab)
    kn = np.array(nm)[bi]; L_ = np.array([LN[k] for k in LN])[np.array([list(LN).index(k) for k in kn])]; d = d + rng.normal(0, 0.10, d.shape); d[:, 2] -= np.where(np.isin(kn, ["govde", "boyun", "but", "kuyruk"]), 0.45, 0.05); d -= (d * nn).sum(1)[:, None] * nn * 0.9; d /= np.linalg.norm(d, axis=1)[:, None]
    ih = np.array((RH.inverted()), np.float32); ph = p @ ih[:3, :3].T + ih[:3, 3]; hd = np.isin(kn, ["kafa", "cene", "altcene"]); eyed = np.minimum(np.linalg.norm(ph - [0.512, 0.0425, 0.609], axis=1), np.linalg.norm(ph - [0.512, -0.0425, 0.609], axis=1)); keep = ~(hd & ((eyed < 0.0135) | (ph[:, 0] > 0.668))); L_ = np.where(hd & (eyed < 0.03), L_ * 0.45, L_)
    nz = np.sin(p[:, 0] * 23 + 2) * np.sin(p[:, 2] * 31 + p[:, 1] * 17) * 0.5; dark = (hd & (ph[:, 0] + 0.02 * nz > 0.545)) | (hd & (eyed < 0.024)); pale = ~dark & ((np.isin(kn, ["ayak"])) | ((kn == "onkol") & (p[:, 0] > 0.36)) | ((p[:, 2] < 0.17 + 0.03 * nz) & np.isin(kn, ["govde", "omuz", "kutuk"])) | ((kn == "boyun") & (nn[:, 0] > 0.55)) | ((kn == "kuyruk") & (p[:, 0] > -0.36))); sad = ~dark & ~pale & (nn[:, 2] > 0.35 + 0.3 * nz) & np.isin(kn, ["govde", "boyun"])

    class _B:
        coll = sc.collection
    MT = {"koyu": _strand_mat("k_koyu", (0.030, 0.022, 0.018)), "acik": _strand_mat("k_acik", (0.62, 0.52, 0.40)), "sirt": _strand_mat("k_sirt", (0.20, 0.120, 0.062)), "kum": _strand_mat("k_kum", (0.46, 0.30, 0.155))}
    for k, mk in (("koyu", dark), ("acik", pale), ("sirt", sad), ("kum", ~dark & ~pale & ~sad)):
        mk = mk & keep; q = _grow(p[mk], nn[mk], d[mk], L_[mk], 7, rng, 0.42, 0.17, 0.12, max(1, int(mk.sum() / 9))); _strands(_B, "kurk_" + k, q, np.where(L_[mk] > 0.02, 0.00034, 0.00026), MT[k], M_)
    for em_ in ears:
        em_.calc_loop_triangles(); V = np.array([v.co for v in em_.vertices], np.float32); N_ = np.array([v.normal for v in em_.vertices], np.float32); T = np.array([t.vertices for t in em_.loop_triangles]); up = np.array(RH.to_3x3() @ Vector((0.1, 0, 1)), np.float32)
        for sd in (1, -1):
            q, n2 = _scatter(V, N_ * sd, T, np.ones(len(T), bool), 3500, rng); _strands(_B, "kurk_kulak", _grow(q, n2, np.tile(up, (len(q), 1)), 0.012, 6, rng, 0.22, 0.12, 0.0, 200), 0.0003, MT["koyu"], M_)
    return o


@scene
def kopek(n):
    scene_begin(pitch=-9.5, fov=49, h=0.92, dof=2.9, fstop=3.5)
    Md = Matrix.Translation((-0.52, 3.15, 0.0)) @ Matrix.Rotation(math.radians(-12), 4, "Z") @ Matrix.Diagonal((1.06, 1.06, 1.06, 1)); dog(Md, look=-6, nod=-6, tilt_=6)
    bl = cloth2("k_battaniye", "hessian_230", (0.30, 0.26, 0.21), 0.5, dirt=0.5)          # altındaki çuval
    w1 = fbm2(8, 5, 4, 4); o = sheet(1.5, 1.05, bl, lambda u, v: 0.012 + 0.030 * float(w1[int(v * (EH - 1)), int(u * (EW - 1))]), thick=0.006); o.location = (-0.56, 3.12, -0.012); o.rotation_euler = (0, 0, math.radians(-16))
    put("stone_fire_pit", (0.92, 2.88, 0), rz=20, scale=0.62); IR = pbr("sac_ay", "rusty_metal_02", 0.5, (0.30, 0.25, 0.22), metal=0.6)
    for q in (20, 140, 260):
        c, s_ = math.cos(math.radians(q)), math.sin(math.radians(q)); tube([(0.92 + 0.40 * c, 2.88 + 0.40 * s_, 0), (0.92 + 0.02 * c, 2.88 + 0.02 * s_, 1.35)], 0.011, IR)
    tube([(0.92, 2.88, 1.30), (0.92, 2.88, 0.62)], 0.005, IR); put("brass_pot_01", (0.92, 2.88, 0.36), rz=30, scale=0.95)
    wd = pbr("odun", "burned_ground_01", 0.5, (0.35, 0.30, 0.27)); r = random.Random(2)
    for q in range(7):
        a_ = r.uniform(0, 6.28); tube([(0.92 + 0.24 * math.cos(a_), 2.88 + 0.24 * math.sin(a_), 0.10), (0.92 - 0.05 * math.cos(a_), 2.88 - 0.05 * math.sin(a_), 0.22)], 0.022, wd)
    put("wooden_bowl_01", (0.12, 2.52, 0.005), rz=20)
    pl = plate("dresden_station_night", 112, -9.5, 49, 0.9); l = lum(pl)[..., None]; pl = l + (pl - l) * 0.45; PM = proj_mat("peron", pl, 0.70, 0.004, 0.8, 0.2, 0.5); quad([(-30, 0, 0), (30, 0, 0), (30, 40, 0), (-30, 40, 0)], PM); quad([(-40, 40, 0), (40, 40, 0), (40, 40, 20), (-40, 40, 20)], PM)
    for (loc, e_, sz) in (((0.72, 2.66, 0.40), 24, 0.10), ((0.64, 2.80, 0.26), 9, 0.06), ((1.0, 3.0, 0.60), 9, 0.10)):
        lamp("POINT", loc, e_, (1.0, 0.46, 0.15), sz)
    lamp("SPOT", (6.5, 26, 5.0), 5200, (0.72, 0.84, 1.0), 0.25, aim=(-0.5, 5, 0), spot=60, blend=0.8); lamp("AREA", (-2.6, 4.6, 2.4), 22, (0.45, 0.62, 1.0), 0.8, aim=(-0.6, 3.0, 0.3)); lamp("AREA", (-0.6, 0.4, 1.6), 1.3, (0.75, 0.85, 1.0), 1.0, aim=(-0.4, 3, 0.4))
    env(None, 0, 0.010, (0.45, 0.62, 1.0))
    im = shoot(exposure=0.35, film=False)[..., :3]; d, al = depth(60.0); x, y = grid()
    f_ = EW / 2 / math.tan(math.radians(24.5)); pj = lambda X, Y, Z: (0.5 + f_ * X / (Y * math.cos(math.radians(9.5)) - (Z - 0.92) * math.sin(math.radians(9.5))) / EW, 0.5 - f_ * ((Z - 0.92) * math.cos(math.radians(9.5)) + Y * math.sin(math.radians(9.5))) / (Y * math.cos(math.radians(9.5)) - (Z - 0.92) * math.sin(math.radians(9.5))) / EH)
    cx, cy = pj(0.92, 2.85, 0.15); _, ct = pj(0.92, 2.85, 0.47); F = flames(cx, cy, 0.054, cy - ct, 3) * (0.08 + 0.92 * smooth(2.78, 2.90, d)) * 0.72; pit = smooth(0.0, 0.02, cy + 0.02 - y); im = im + fire_rgb(F * pit) * 0.9
    r2 = np.random.default_rng(4); sp = np.zeros((EH, EW), np.float32)
    for q in range(26):
        X_ = cx + r2.normal(0, 0.04) + 0.06 * r2.random(); Y_ = cy - r2.uniform(0.15, 0.95); sp += np.exp(-(((x - X_) * EW) ** 2 + ((y - Y_) * EH) ** 2) / (2 * (EW / 1440 * r2.uniform(0.7, 1.5)) ** 2)) * r2.uniform(0.4, 1.2)
    im = im + sp[..., None] * np.array([1.3, 0.62, 0.20], np.float32); gl = np.exp(-(((x - cx) / 0.16) ** 2 + ((y - cy + 0.12) / 0.55) ** 2))[..., None]; im = im + gl * np.array([0.085, 0.036, 0.010], np.float32)
    finish(n, bloom(im, 0.75, 34, 0.7, (1.0, 0.60, 0.28)), 1.1, 1.0, 0.95, (1.0, 0.995, 0.98), 0.5, 0.25)


@scene
def _raf(n):
    """Model rafı: eldeki eşyaların boyu ve görünüşü (kontrol sayfası)."""
    L = os.environ.get("RAF", "").split(","); scene_begin(pitch=-14, fov=50, h=1.9, pos=(0, 0)); env("overcast_industrial_courtyard", 100, 1.0)
    for i, m in enumerate(L):
        co, d = model(m); k = 0.55 / max(d); put(m, (-1.75 + 0.70 * (i % 6), 3.4 + 0.95 * (i // 6), 0.0), rz=25, scale=k); print("MODEL", m, [round(v, 2) for v in d], flush=True)
    catcher(); a = shoot(12, 0.6); finish(n, over(np.full((EH, EW, 3), 0.35, np.float32), a), grain=0, vig=0)
