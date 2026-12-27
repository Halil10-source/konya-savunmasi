"""Kopan uzuv atlası: gerçek zombi gövdelerinden kesilen parçalar (kol, ön kol, el, bacak, baldır, ayak, baş, üst gövde, leğen)
ve ortak parçalar (kaburga, bağırsak, et, kemik). Kesit yüzeyi et + kemikle kapatılır. Her parça 12 takla karesi.
build_humans.py --gibs ile çalışır; ham kareler <out>/raw/gibs__<parça>.npz, paketleme pack_sheets.py --gibs."""

GIB_VARS = ["walker", "walker5", "walker7", "soldier", "runner", "runner2", "runner3", "runner4", "runner5", "brute", "office", "bride", "fireman", "coat", "walker3", "brute2", "soldier2", "bloater2", "climber2", "charred"]
# parça: (uzuv kodu aralıkları {uzuv: (t0, t1)}, kesik noktaları [(uzuv, t)])
CUTS = {
    "arm": ({1: (0.2, 1)}, [(1, 0.2)]), "fore": ({1: (0.52, 1)}, [(1, 0.52)]), "hand": ({1: (0.76, 1)}, [(1, 0.76)]),
    "leg": ({3: (0.22, 1)}, [(3, 0.22)]), "shin": ({3: (0.56, 1)}, [(3, 0.56)]), "foot": ({3: (0.83, 1)}, [(3, 0.83)]),
    "head": ({0: (0.04, 1)}, [(0, 0.04)]),
    "torso": ({5: (0.42, 1), 1: (0, 0.3), 2: (0, 0.55), 0: (0, 0.08)}, [(5, 0.42), (1, 0.3), (2, 0.55), (0, 0.08)]),
    "pelvis": ({5: (0, 0.36), 3: (0, 0.24), 4: (0, 0.5)}, [(5, 0.36), (3, 0.24), (4, 0.5)]),
}
R_FR = 12


# ------------------------------------------------------------------ kesit: deri kenarı, yağ, kas demetleri, kırık kemik
def cut_mat():
    """Kopuk yüz: "kr" özniteliği merkezden kenara 0..1. Ortada koyu, lifli kas; kenarda ince sarımsı yağ ve deri; üstü pıhtı ve ıslak kan."""
    m = bpy.data.materials.get("cut_g")
    if m:
        return m
    m, nb, b = new_mat("cut_g")
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    at = nb.node("ShaderNodeAttribute"); at.attribute_name = "kr"; kr = at.outputs["Fac"]
    vo = nb.node("ShaderNodeTexVoronoi", i_Scale=62.0); vo.feature = "DISTANCE_TO_EDGE"; nb.link(v, vo.inputs["Vector"])
    vc = nb.node("ShaderNodeTexVoronoi", i_Scale=62.0); nb.link(v, vc.inputs["Vector"])
    n1 = nb.noise(v, 38.0, 6.0, 0.7, 0.6); n2 = nb.noise(v, 130.0, 4.0, 0.65)
    ton = nb.node("ShaderNodeSeparateColor"); nb.link(vc.outputs["Color"], ton.inputs[0])
    kas = nb.mix(ton.outputs[0], (0.050, 0.0045, 0.0045), (0.135, 0.015, 0.012))              # demet demet ayrı ton
    kas = nb.mix(nb.math("MULTIPLY", n2, 0.55), kas, (0.026, 0.003, 0.003))
    ara = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", vo.outputs["Distance"], 14.0, None, True), clamp=True)
    kas = nb.mix(nb.math("MULTIPLY", ara, 0.65), kas, (0.012, 0.002, 0.002))                    # demet arası koyu
    ph = nb.math("MULTIPLY", nb.math("SUBTRACT", n1, 0.52, clamp=True), 7.0, None, True)
    kas = nb.mix(nb.math("MULTIPLY", ph, 0.8), kas, (0.010, 0.0016, 0.0016))                    # pıhtı
    yg = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.math("ADD", kr, nb.math("MULTIPLY", nb.math("SUBTRACT", n1, 0.5), 0.55)), 0.84, clamp=True), 9.0, None, True)
    yag = nb.mix(n2, (0.110, 0.030, 0.018), (0.235, 0.125, 0.065))
    c = nb.mix(nb.math("MULTIPLY", yg, 0.8), kas, yag)
    nb.link(c, b.inputs["Base Color"])
    nb.link(nb.math("ADD", 0.16, nb.math("MULTIPLY", n2, 0.42)), b.inputs["Roughness"])
    h = nb.math("ADD", nb.math("MULTIPLY", vo.outputs["Distance"], 5.0, None, True), nb.math("MULTIPLY", n2, 0.5))
    bump = nb.node("ShaderNodeBump", i_Strength=0.9, i_Distance=0.006); nb.link(h, bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def gut_g():
    """Islak, kana bulanmış bağırsak: morumsu, damarlı."""
    m = bpy.data.materials.get("gut_g2")
    if m:
        return m
    m, nb, b = new_mat("gut_g2"); tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    n1 = nb.noise(v, 24.0, 5.0, 0.65, 0.8); n2 = nb.noise(v, 70.0, 4.0, 0.7)
    c = nb.mix(n1, (0.050, 0.006, 0.007), (0.200, 0.070, 0.060)); c = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", n2, 0.5, clamp=True), 5.0, None, True), c, (0.022, 0.003, 0.003))
    nb.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.2
    return m


def cut_face(r, seed, hollow=0.0):
    """Yerel +Z parçanın içine bakar; yırtık yüz -Z'ye taşar. hollow: ortası çukur (gövde boşluğu)."""
    rs = random.Random(seed); nr, na = 13, 44
    ph = [rs.uniform(0, 6.283) for _ in range(5)]
    vs, kr = [Vector((0, 0, 0))], [0.0]
    lob = [(rs.uniform(0, 6.283), rs.uniform(0.15, 0.7), rs.uniform(0.16, 0.34), rs.uniform(-0.55, 0.75)) for _ in range(9)]      # kas demetleri: kimi uzun kopmuş, kimi geri çekilmiş

    def hz(u, a):
        x, y = u * math.cos(a), u * math.sin(a); z = 0.0
        for (la, lr, lw, lh) in lob:
            d = math.hypot(x - lr * math.cos(la), y - lr * math.sin(la)) / lw
            if d < 1:
                z -= lh * 0.34 * (1 - d * d) ** 2
        z += 0.10 * noise.noise(Vector((x * 5 + seed, y * 5, 0))) + 0.05 * noise.noise(Vector((x * 13, y * 13 + seed, 3)))
        z += hollow * (1 - u * u) + 0.22 * u ** 6                                         # kenar geri kıvrılır, derinin altına girer
        return z * r
    vs[0].z = hz(0, 0)
    for i in range(1, nr + 1):
        u = i / nr
        for j in range(na):
            a = 2 * math.pi * j / na
            w = 1 + u ** 3 * (0.06 * math.sin(3 * a + ph[0]) + 0.05 * math.sin(7 * a + ph[1]) + 0.045 * math.sin(13 * a + ph[2]))
            rr = r * u * w; vs.append(Vector((rr * math.cos(a), rr * math.sin(a), hz(u, a)))); kr.append(u)
    fs = [(0, 1 + (j + 1) % na, 1 + j) for j in range(na)]
    for i in range(1, nr):
        o0, o1 = 1 + (i - 1) * na, 1 + i * na
        fs += [(o0 + j, o0 + (j + 1) % na, o1 + (j + 1) % na, o1 + j) for j in range(na)]
    me = bpy.data.meshes.new("cap"); me.from_pydata([tuple(q) for q in vs], [], fs)
    at = me.attributes.new("kr", "FLOAT", "POINT"); at.data.foreach_set("value", kr)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(cut_mat()); ob = bpy.data.objects.new("cap", me); sc.collection.objects.link(ob)
    return ob


def bone_end(r, seed, two=False):
    """Kırık kemik ucu: içi iliklik halka, kenarı kıymık kıymık. İki kemik: ön kol ve baldır."""
    rs = random.Random(seed); obs = []
    for k in range(2 if two else 1):
        R0 = r * ((0.17, 0.12)[k] if two else 0.21); off = Vector((r * (0.24 if k == 0 else -0.26), r * 0.05, 0)) if two else Vector((r * 0.05, -r * 0.03, 0))
        n = 14; pr = [rs.uniform(0.0, 0.5) ** 1.2 for _ in range(n)]; L = r * rs.uniform(0.18, 0.42)
        vs, fs = [], []
        for (rk, zf) in ((1.0, lambda j: r * 0.7), (1.0, lambda j: -L * 0.5), (0.94, lambda j: -L - r * pr[j]), (0.58, lambda j: -L * 0.9 - r * pr[j] * 0.8), (0.52, lambda j: L * 0.2), (0.0, lambda j: L * 0.35)):
            for j in range(n):
                a = 2 * math.pi * j / n; vs.append(tuple(off + Vector((R0 * rk * math.cos(a), R0 * rk * math.sin(a), zf(j)))))
        for i in range(5):
            fs += [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for j in range(n)]
        me = bpy.data.meshes.new("bone"); me.from_pydata(vs, [], fs); me.materials.append(bone_mat("bone_g2", 0.95, (0.40, 0.31, 0.21))); me.materials.append(cut_mat())
        for p in me.polygons:
            p.use_smooth = True; p.material_index = 1 if p.index >= 3 * n else 0
        ob = bpy.data.objects.new("bone", me); sc.collection.objects.link(ob); obs.append(ob)
    return obs


def cut_piece(B, spec, out):
    """Pozlanmış mesh'lerden uzuv koduna göre parça ayır; gövde kabuğunun açık kenarını et ile kapat."""
    ranges, cuts = spec
    obs = []
    rs = random.Random(3)
    centers = {c: [] for c in cuts}
    for me0, key in zip(B.meshes, B.keys):
        me = me0.copy()
        a = me.attributes.get("limb")
        if a is None:
            continue
        n = len(me.vertices)
        v = np.empty(n, np.float32); a.data.foreach_get("value", v)
        code = np.rint(v * 255) - 1; limb = np.floor(code / 36); t = (code - limb * 36) / 35
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        keep = np.zeros(n, bool)
        if os.environ.get("GIBDBG"):
            print("  mesh", key, n, {int(l_): np.histogram(t[limb == l_], 10, (0, 1))[0].tolist() for l_ in np.unique(limb)})
        jag = np.array([noise.noise(Vector(p) * 30.0) for p in co]) * 0.025
        for li, (t0, t1) in ranges.items():
            keep |= (limb == li) & (t + jag >= t0) & (t <= t1 + (jag if t1 < 1 else 1))
        for (li, tc) in cuts:
            m_ = (limb == li) & (np.abs(t - tc) < 0.12)
            centers[(li, tc)].append((0 if key.startswith("body") else 1, co[m_], t[m_]))
        bm = bmesh.new(); bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        kill = [f for f in bm.faces if not all(keep[q.index] for q in f.verts)]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context="VERTS")
        if len(bm.faces) < 6:
            bm.free(); bpy.data.meshes.remove(me); continue
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("gib", me); out.objects.link(ob); obs.append(ob)
    fl, bn = flesh_mat("flesh_g2", (0.058, 0.0050, 0.0045), 0.26), bone_mat("bone_g2", 0.95, (0.40, 0.31, 0.21))
    for (li, tc), L_ in centers.items():
        use = [e for e in L_ if e[0] == 0 and len(e[1]) > 8] or [e for e in L_ if len(e[1]) > 8]
        if not use:
            continue
        pts = np.concatenate([e[1] for e in use]); tt = np.concatenate([e[2] for e in use])
        lo_, hi_ = pts[tt < tc], pts[tt >= tc]
        if len(lo_) < 3 or len(hi_) < 3:
            continue
        nrm = Vector(hi_.mean(0) - lo_.mean(0)).normalized()
        nn_ = np.array(nrm); near = np.abs(tt - tc) < 0.05
        sl = pts[near] if near.sum() > 5 else pts
        c = sl.mean(0); q_ = sl - c; q_ = q_ - np.outer(q_ @ nn_, nn_); r_ = float(np.median(np.sqrt((q_ ** 2).sum(1)))) * 1.06
        keep_hi = any(l_ == li and abs(a_ - tc) < 1e-6 for l_, (a_, b_) in ranges.items())
        if not keep_hi:
            nrm = -nrm      # nrm: kesikten parçanın içine
        q = nrm.to_track_quat("Z", "Y").to_matrix().to_4x4()
        body = li == 5
        o = cut_face(r_ * (0.97 if not body else 0.99), int(li * 31 + tc * 97), 0.35 if body else 0.0); M_ = Matrix.Translation(Vector(c)) @ q; o.matrix_world = M_
        mv_link(o, out); obs.append(o)
        for b_ in bone_end(r_ * (1.0 if not body else 0.62), int(li * 17 + tc * 53), li in (1, 2, 3, 4) and tc > 0.5):
            b_.matrix_world = M_; mv_link(b_, out); obs.append(b_)
        ex, ey = q.to_3x3() @ Vector((1, 0, 0)), q.to_3x3() @ Vector((0, 1, 0))
        for k_ in range(rs.randint(4, 6)):     # sarkan ince lif, damar ve deri şeritleri
            a_ = rs.uniform(0, 6.283); d_ = ex * math.cos(a_) + ey * math.sin(a_); p0 = Vector(c) + d_ * r_ * rs.uniform(0.25, 0.92); ln = r_ * rs.uniform(0.35, 0.95); th = r_ * rs.uniform(0.035, 0.075)
            P_ = [p0 + nrm * r_ * 0.15, p0 - nrm * ln * 0.35 + d_ * ln * 0.10, p0 - nrm * ln * 0.75 + d_ * ln * rs.uniform(-0.1, 0.4), p0 - nrm * ln * rs.uniform(0.85, 1.1) + d_ * ln * rs.uniform(0.0, 0.6) + Vector((0, 0, -0.012))]
            s_ = tube_mesh("str", P_, [th * 1.3, th, th * 0.8, th * 0.25], fl, 5, wob=0.35, seed=k_); mv_link(s_, out); obs.append(s_)
        if body:                               # gövde ikiye ayrılınca bağırsak sarkar
            for k_ in range(3):
                h_ = rs.uniform(0, 6.28); p_ = Vector(c) + (ex * math.cos(h_) + ey * math.sin(h_)) * r_ * 0.35 + nrm * r_ * 0.2; P_ = []
                for i_ in range(rs.randint(9, 13)):
                    P_.append(p_.copy()); h_ += rs.uniform(-1.2, 1.2)
                    p_ = p_ + (ex * math.cos(h_) + ey * math.sin(h_)) * 0.024 - nrm * rs.uniform(0.002, 0.020) - (p_ - Vector(c)) * 0.08
                s_ = tube_mesh("gu", P_, [0.0125 + 0.003 * math.sin(i_ * 1.7 + k_) for i_ in range(len(P_))], gut_g(), 8); mv_link(s_, out); obs.append(s_)
    return obs


def mv_link(o, coll):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)


def common_pieces():
    fl, bn, gt = flesh_mat("flesh_g3", (0.080, 0.0065, 0.0055), 0.24), bone_mat("bone_g3", 0.85, (0.50, 0.40, 0.28)), gut_g()
    P = {}

    def coll(n):
        c = bpy.data.collections.new("g_" + n); P[n] = c; return c
    c = coll("ribs"); rs = random.Random(8)
    o = tube_mesh("sp", [Vector((0, 0.03 * math.sin(i), i * 0.05 - 0.14)) for i in range(7)], 0.02, bn, 8, wob=0.25); mv_link(o, c)
    for k in range(5):
        for sx in (1, -1):
            if sx < 0 and k > 2:
                continue
            n_ = 9 if sx > 0 else 5
            o = tube_mesh("rb", [Vector((sx * (0.13 * math.sin(math.radians(i * 20))), 0.13 - 0.13 * math.cos(math.radians(i * 20)) * 1.0 - 0.13, k * 0.045 - 0.1 - 0.006 * i)) for i in range(n_)], 0.0085, bn, 6, wob=0.15, seed=k); mv_link(o, c)
    o = blob("rf", 0.09, (1.1, 0.5, 1.2), fl, 4.0, 0.6); o.location = (0.05, -0.03, 0.0); mv_link(o, c)
    for n, sd in (("gut1", 3), ("gut2", 11)):
        c = coll(n); rs = random.Random(sd)
        for k in range(3):
            p = Vector((rs.uniform(-.03, .03), rs.uniform(-.03, .03), rs.uniform(-.02, .02))); pts = []; h = rs.uniform(0, 6)
            for i in range(rs.randint(12, 20)):
                pts.append(p.copy()); h += rs.uniform(-1.1, 1.1); p = p + Vector((math.cos(h), math.sin(h), rs.uniform(-0.35, 0.35))) * 0.03 - p * 0.12
            mv_link(tube_mesh("gu", pts, [0.016 + 0.005 * math.sin(i * 1.7) for i in range(len(pts))], gt, 7), c)
        mv_link(blob("gf", 0.035, (1, 1, .7), fl, sd), c)
    for n, sd, r_ in (("meat1", 2, 0.075), ("meat2", 5, 0.055), ("meat3", 9, 0.04), ("meat4", 14, 0.06)):
        c = coll(n); rs = random.Random(sd)
        mv_link(blob("m", r_, (rs.uniform(.8, 1.4), rs.uniform(.6, 1), rs.uniform(.5, .8)), fl, sd, 0.7), c)
        if sd % 2 == 0:
            mv_link(tube_mesh("mb", [Vector((-r_ * 1.2, 0, 0)), Vector((0, 0.01, 0.0)), Vector((r_ * 1.3, -0.01, 0.01))], [0.012, 0.01, 0.014], bn, 7, wob=0.2), c)
    c = coll("bone1"); mv_link(tube_mesh("bo", [Vector((0, 0, z)) for z in (-0.2, -0.17, -0.12, 0.05, 0.13, 0.17)], [0.022, 0.028, 0.014, 0.013, 0.02, 0.006], bn, 8, wob=0.15), c)
    mv_link(blob("bm", 0.03, (1, 1, 1.4), fl, 3, 0.6), c)
    c = coll("bone2"); mv_link(tube_mesh("bo", [Vector((0.02 * math.sin(z * 9), 0, z)) for z in (-0.09, -0.06, 0.0, 0.05, 0.08)], [0.018, 0.012, 0.011, 0.012, 0.003], bn, 7, wob=0.2), c)
    c = coll("skull"); mv_link(blob("sk", 0.055, (1.0, 1.0, 0.45), bn, 6, 0.35), c); mv_link(blob("br", 0.045, (0.9, 0.9, 0.5), gt, 8, 0.6), c)
    return P


def render_gib(name, coll, px, cuts=()):
    """Parçayı ağırlık merkezine al, eğik bir eksende 12 karede takla attır."""
    pts = []
    for ob in coll.objects:
        n = len(ob.data.vertices)
        if n:
            v = np.empty(n * 3, np.float32); ob.data.vertices.foreach_get("co", v); M_ = np.array(ob.matrix_world, np.float32); pts.append(v.reshape(n, 3) @ M_[:3, :3].T + M_[:3, 3])
    pts = np.concatenate(pts); c = (pts.min(0) + pts.max(0)) / 2; r_ = float(np.sqrt(((pts - c) ** 2).sum(1)).max())
    C = int(math.ceil((2 * r_ * px + 10) / 8)) * 8
    cols = 6; W, H = cols * C, 2 * C; m_ = 1.0 / px
    sc.render.resolution_x = W; sc.render.resolution_y = H
    cam.data.ortho_scale = max(W, H) * m_
    cam.matrix_world = Matrix.Translation(cam_z * 60.0) @ Matrix((cam_x, cam_y, cam_z)).transposed().to_4x4()
    # uzun ekseni görüntü düzleminde tutacak takla: eksen = kameraya dik eğik
    w, vec = np.linalg.eigh(np.cov((pts - c).T)); long_ = Vector(vec[:, 2])
    base = long_.rotation_difference(cam_x).to_matrix().to_4x4()
    ax = (cam_x * 0.8 + cam_y * 0.35 + cam_z * 0.5).normalized()
    inst = []
    for i in range(R_FR):
        cx = (i % cols) * C + C / 2 - W / 2; cy = H / 2 - ((i // cols) * C + C / 2)
        e = bpy.data.objects.new("inst", None); e.instance_type = "COLLECTION"; e.instance_collection = coll
        e.matrix_world = Matrix.Translation(cam_x * (cx * m_) + cam_y * (cy * m_)) @ Matrix.Rotation(2 * math.pi * i / R_FR, 4, ax) @ base @ Matrix.Translation(-Vector(c))
        sc.collection.objects.link(e); inst.append(e)
    res = {}
    vl = sc.view_layers[0]
    for ps in ("color", "aux"):
        tmp = os.path.join(RAW, "_g%d" % os.getpid())
        pass_setup(ps, 20); f = tmp + (".png" if ps == "color" else ".exr"); sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        a = _load_img(f, W, H)
        res[ps] = np.stack([a[(i // cols) * C:(i // cols + 1) * C, (i % cols) * C:(i % cols + 1) * C] for i in range(R_FR)])
    vl.material_override = None
    for e in inst:
        bpy.data.objects.remove(e)
    a_ = res["aux"]; msk = a_[..., 3] > 0.5; r2 = np.where(msk[..., None], np.rint(a_[..., :2].astype(np.float64)), 0); n_ = r2 % 1024.0
    # kesiğin yanındaki giysi ve deri kana bulanır (uzuv koduna göre), üstte seyrek sıçrama
    code = np.where(msk, np.clip(a_[..., 2], 0, 1) * 255, 0).round() - 1; lim_ = np.floor(code / 36); t_ = (code - lim_ * 36) / 35
    rs = np.random.RandomState(len(name))

    def vn(q):      # yumuşak değer gürültüsü (kare başına farklı; parça hızla döndüğü için fark edilmez)
        m = C // q + 2; g = rs.rand(R_FR, m, m).astype(np.float32); u = np.arange(C) / q; i = u.astype(int); f = u - i; f = f * f * (3 - 2 * f)
        r_ = g[:, i] * (1 - f)[None, :, None] + g[:, i + 1] * f[None, :, None]
        return r_[:, :, i] * (1 - f) + r_[:, :, i + 1] * f
    nz = vn(7) * 0.6 + vn(3) * 0.4
    g_ = np.zeros(msk.shape, np.float32)
    for li, tc in cuts:
        dd_ = np.abs(t_ - tc) * (0.55 if li != 5 else 0.8)
        g_ = np.maximum(g_, np.where((lim_ == li) & (code >= 0), np.clip(1.15 - dd_ / 0.075 + (nz - 0.5) * 1.5, 0, 1), 0))
    g_ = np.maximum(g_, np.where(code >= 0, np.clip((nz - 0.72) * 5, 0, 0.6), 0) if cuts else 0)[..., None] * 0.95
    rgb = np.clip(res["color"][..., :3], 0, 1); lum = rgb.mean(-1, keepdims=True)
    # kan kumaşa işler: dokusu altından görünür, rengi koyulur (düz kırmızı boya gibi durmaz)
    kan = np.minimum(rgb * np.array([0.58, 0.17, 0.15]) + np.array([0.040, 0.004, 0.004]), np.array([0.25, 0.062, 0.054]) * (0.40 + 1.4 * lum))
    res["color"][..., :3] = rgb * (1 - g_) + g_ * kan
    aux = np.stack([np.where(msk, n_[..., 0] / 1023 * 255, 128), np.where(msk, n_[..., 1] / 1023 * 255, 128), msk * 255.0], -1).round().astype(np.uint8)
    np.savez_compressed(os.path.join(RAW, "gibs__%s.npz" % name), color=(np.clip(res["color"], 0, 1) * 255 + .5).astype(np.uint8), aux=aux, C=C, ss=px / PX, r=r_)
    print("GIB", name, C, "%.2f" % r_, flush=True)


def run_gibs():
    px = PX * float(os.environ.get("SS", "2.25"))
    done = lambda n: os.path.exists(os.path.join(RAW, "gibs__%s.npz" % n))
    for v in GIB_VARS:
        if only and v not in only or all(done(v + "_" + p) for p in CUTS):
            continue
        ch = make_char(v, SPECS[v])
        A_ = {"upperarm_l.y": -30, "upperarm_l.x": -12, "lowerarm_l.x": 14, "upperarm_r.y": 24, "lowerarm_r.x": 24, "fl.ik": 0, "fr.ik": 0, "thigh_l.x": -16, "calf_l.x": 34, "thigh_r.x": 14, "calf_r.x": 20, "curl": 34, "head.x": 8}
        B = bake(ch, A_)
        for p, spec in CUTS.items():
            if done(v + "_" + p):
                continue
            c = bpy.data.collections.new("g")
            cut_piece(B, spec, c)
            bpy.context.view_layer.update()
            render_gib(v + "_" + p, c, px, spec[1])
    if not only or "common" in only:
        for n, c in common_pieces().items():
            bpy.context.view_layer.update()
            render_gib("x_" + n, c, px)


run_gibs()
