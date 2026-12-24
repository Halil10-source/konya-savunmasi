"""Kopan uzuv atlası: gerçek zombi gövdelerinden kesilen parçalar (kol, ön kol, el, bacak, baldır, ayak, baş, üst gövde, leğen)
ve ortak parçalar (kaburga, bağırsak, et, kemik). Kesit yüzeyi et + kemikle kapatılır. Her parça 12 takla karesi.
build_humans.py --gibs ile çalışır; ham kareler <out>/raw/gibs__<parça>.npz, paketleme pack_sheets.py --gibs."""

GIB_VARS = ["walker", "walker5", "walker7", "soldier", "runner", "runner2", "runner3", "runner4", "runner5", "brute", "office", "bride", "fireman", "coat", "walker3", "brute2", "soldier2", "bloater2", "climber2"]
# parça: (uzuv kodu aralıkları {uzuv: (t0, t1)}, kesik noktaları [(uzuv, t)])
CUTS = {
    "arm": ({1: (0.2, 1)}, [(1, 0.2)]), "fore": ({1: (0.52, 1)}, [(1, 0.52)]), "hand": ({1: (0.76, 1)}, [(1, 0.76)]),
    "leg": ({3: (0.22, 1)}, [(3, 0.22)]), "shin": ({3: (0.56, 1)}, [(3, 0.56)]), "foot": ({3: (0.83, 1)}, [(3, 0.83)]),
    "head": ({0: (0.04, 1)}, [(0, 0.04)]),
    "torso": ({5: (0.42, 1), 1: (0, 0.3), 2: (0, 0.55), 0: (0, 0.08)}, [(5, 0.42), (1, 0.3), (2, 0.55), (0, 0.08)]),
    "pelvis": ({5: (0, 0.36), 3: (0, 0.24), 4: (0, 0.5)}, [(5, 0.36), (3, 0.24), (4, 0.5)]),
}
R_FR = 12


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
    fl, bn = flesh_mat("flesh_g", (0.15, 0.009, 0.008), 0.22), bone_mat("bone_g", 0.85)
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
        o = blob("cap", r_ * 1.0, (1.0, 1.0, 0.42), fl, li * 3 + tc * 9, 0.4); o.matrix_world = Matrix.Translation(Vector(c)) @ q
        mv_link(o, out); obs.append(o)
        if li != 0:
            side = 1 if li != 5 else 1
            b_ = tube_mesh("bone", [Vector(c) - nrm * r_ * 0.85, Vector(c), Vector(c) + nrm * r_ * 0.6], [r_ * 0.2, r_ * 0.24, r_ * 0.3], bn, 8, wob=0.2, seed=li); mv_link(b_, out); obs.append(b_)
        for k_ in range(2):     # sarkan lif ve deri şeritleri
            d_ = Vector((rs.uniform(-1, 1), rs.uniform(-1, 1), rs.uniform(-1, 1))).normalized()
            p0 = Vector(c) + d_ * r_ * 0.6
            s_ = tube_mesh("str", [p0, p0 + d_ * r_ * 0.5 + nrm * r_ * rs.uniform(-0.6, 0.6), p0 + d_ * r_ * 0.7 + nrm * r_ * rs.uniform(-1.2, 1.2) + Vector((0, 0, -0.02))], [r_ * 0.16, r_ * 0.11, 0.002], fl, 5, wob=0.3, seed=k_)
            mv_link(s_, out); obs.append(s_)
    return obs


def mv_link(o, coll):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)


def common_pieces():
    fl, bn, gt = flesh_mat("flesh_g", (0.15, 0.009, 0.008), 0.22), bone_mat("bone_g", 0.85), gut_mat()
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
        g_ = np.maximum(g_, np.where((lim_ == li) & (code >= 0), np.clip(1.15 - dd_ / 0.075 + (nz - 0.5) * 2.2, 0, 1), 0))
    g_ = np.maximum(g_, np.where(code >= 0, np.clip((nz - 0.7) * 9, 0, 0.8), 0) if cuts else 0)[..., None] * 0.9
    rgb = np.clip(res["color"][..., :3], 0, 1); lum = rgb.mean(-1, keepdims=True)
    res["color"][..., :3] = rgb * (1 - g_) + g_ * (np.array([0.27, 0.022, 0.02]) * (0.3 + 1.3 * lum))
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
