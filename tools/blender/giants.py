"""Üç bölge devi daha: kazancı (sırtında yanan kazan), çengelci (vinç kancası ve zincir), anonsçu (dört hoparlörlü telsiz direği).
build_humans.py --sheets ile wear.py ve clips.py'den sonra, onların ad alanında çalışır.

Uzuv kodu ekleri (shaders/human.gdshader): 217 + 0..35 = dökülebilen donanım (uzuv 6; oyun prop_cut ile söker),
253..255 = kendi ışığı olan yüzey (uzuv 7: ocak ağzı, lamba teli). Nesnede ob["code"] varsa tag_limbs onu yazar.
Poz anahtarları: _door (ocak kapağı, derece), _coal (kürekte köz), _hook (1: kanca elde), _hang (kancanın yatıklığı, derece)."""


def emis_mat(name, col, k, vary=0.0, scale=30.0):
    """Işıyan yüzey; vary > 0: köz gibi benekli."""
    m, nb, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0.02, 0.012, 0.01, 1); b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = (*col, 1)
    if vary > 0:
        n_ = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(nb.rest(), scale, 3.0, 0.6), 0.34, clamp=True), 3.2, clamp=True)
        nb.link(nb.mix(n_, (0.5, 0.035, 0.004), col), b.inputs["Emission Color"])
        nb.link(nb.math("MULTIPLY_ADD", n_, k * vary, k * (1 - vary)), b.inputs["Emission Strength"])
    else:
        b.inputs["Emission Strength"].default_value = k
    return m


def _code(o, c):
    o["code"] = int(c)
    return o


_tag0 = tag_limbs


def tag_limbs(ch):
    _tag0(ch)
    for ob in ch.objs:
        if ob.type == "MESH" and ob.get("code"):
            n = len(ob.data.vertices); c = ob["code"]
            if isinstance(c, str):                # "kemik|x|y|z": o noktanın uzuv kodu
                b, *q = c.split("|"); v = float(limb_coords(ch, [Vector([float(x) for x in q])], [b])[0])
            else:
                v = c / 255.0
            a = ob.data.attributes.get("limb") or ob.data.attributes.new("limb", "FLOAT", "POINT")
            a.data.foreach_set("value", np.full(n, v, np.float32))


def _free_obj(ch, vs, fs, mat, name, smooth=True, code=0):
    """Kemiğe bağlı olmayan nesne: yerini her pozda dyn() verir."""
    me = bpy.data.meshes.new(ch.name + name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); me.materials.append(mat)
    o = bpy.data.objects.new(ch.name + name, me); sc.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = smooth
    ch._rest_attr(o); ch.objs.append(o)
    if code:
        o["code"] = code
    return o


def _limb_of(ch, bone, p):
    """İskelet henüz kurulmadan: kodu tag_limbs hesaplar."""
    return "%s|%.4f|%.4f|%.4f" % (bone, *Vector(p))


def _bone_pt(ch, bone, rest):
    """Dinlenme uzayındaki nokta -> dünya (dyn içinde)."""
    r = ch.rig
    return ch.h.arm.matrix_world @ (r.H[bone] + r.D[bone] @ (Vector(rest) - r.head[bone]))


class _Hose:
    """İki ucu iki ayrı kemiğe bağlı, her pozda yeniden bükülen hortum, kablo."""

    def __init__(self, ch, name, a, ta, b, tb, r, mat, code, n=16, curl=0.0, turns=0):
        self.ch, self.a, self.ta, self.b, self.tb, self.r, self.n, self.curl, self.turns = ch, a, ta, b, tb, r, n, curl, turns
        self.S = 6
        self.ob = tube_mesh(ch.name + name, [Vector((0, 0, i * 0.05)) for i in range(n + 1)], r, mat, self.S)
        ch._rest_attr(self.ob); ch.objs.append(self.ob); self.ob["code"] = code

    def fit(self):
        ch = self.ch; k = ch.k; p0 = _bone_pt(ch, *self.a); p3 = _bone_pt(ch, *self.b)
        arm = ch.h.arm.matrix_world.to_3x3()
        p1 = p0 + arm @ (ch.rig.D[self.a[0]] @ Vector(self.ta)); p2 = p3 + arm @ (ch.rig.D[self.b[0]] @ Vector(self.tb))
        pts = []
        for i in range(self.n + 1):
            u = i / self.n
            q = p0 * (1 - u) ** 3 + p1 * 3 * u * (1 - u) ** 2 + p2 * 3 * u * u * (1 - u) + p3 * u ** 3
            if self.curl:
                e = math.sin(math.pi * u) ** 0.5; a = 2 * math.pi * self.turns * u
                q = q + Vector((math.cos(a), math.sin(a) * 0.6, math.sin(a) * 0.5)) * self.curl * e * k
            q.z = max(q.z, 0.02); pts.append(q)
        up = Vector((0.13, 0.27, 0.95)).normalized(); me = self.ob.data; j = 0
        for i, p in enumerate(pts):
            t = (pts[min(self.n, i + 1)] - pts[max(0, i - 1)]).normalized(); x = t.cross(up).normalized(); y = t.cross(x)
            for q in range(self.S):
                aa = 2 * math.pi * q / self.S
                me.vertices[j].co = p + (x * math.cos(aa) + y * math.sin(aa)) * self.r * k; j += 1
        me.update(); self.ob.matrix_world = Matrix()


# ================================================================ kazancı
def _gear_stoker(ch):
    """Sırtında lokomotif ocağı: perçinli kazan, yan yüzünde ızgaralı ocak kapağı, baca, bakır borular, manometre, kömür küreği."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist
    IRON = iron_mat("st_iron", (0.085, 0.08, 0.078), 0.42, metal=0.55, rough=0.5, blood=0.15); BAND = iron_mat("st_band", (0.16, 0.15, 0.14), 0.3, metal=0.7, rough=0.42, blood=0.2)
    CAST = iron_mat("st_cast", (0.05, 0.047, 0.045), 0.5, metal=0.4, rough=0.6, blood=0.0); COPP = iron_mat("st_copper", (0.5, 0.2, 0.09), 0.1, paint=(0.11, 0.2, 0.15), metal=0.85, rough=0.32, blood=0.2)
    BRASS = iron_mat("st_brass", (0.55, 0.36, 0.12), 0.08, metal=0.85, rough=0.3, blood=0.1); STEEL = iron_mat("st_steel", (0.26, 0.25, 0.24), 0.35, metal=0.7, rough=0.4, blood=0.7)
    LTH = cloth2("st_apron", "brown_leather", (0.13, 0.088, 0.058), 0.5, dirt=0.9, blood=0.9, wear=0.8, sheen=0.0, rough_mul=0.7, soot=0.9); STRAP = plain_mat("st_strap", (0.07, 0.045, 0.028), 0.6, nz=0.7, scale=30, bumpv=0.3)
    WOOD = plain_mat("st_wood", (0.19, 0.115, 0.06), 0.7, nz=0.8, scale=22, bumpv=0.3); FACE = plain_mat("st_face", (0.6, 0.57, 0.48), 0.4, nz=0.4); RED = plain_mat("st_red", (0.45, 0.03, 0.02), 0.4)
    COAL = plain_mat("st_coal", (0.014, 0.013, 0.013), 0.55, nz=0.8, scale=60, bumpv=0.6); FIRE = emis_mat("st_fire", (1.0, 0.33, 0.045), 5.5, 0.72, 26.0); EMB = emis_mat("st_ember", (1.0, 0.24, 0.03), 4.2, 0.85, 45.0)
    GOG = plain_mat("st_gog", (0.22, 0.10, 0.02), 0.08, 0.2, nz=0.2, bumpv=0, coat=0.8)
    R_ = 0.188; yb = max(K.front(x, jn.z - 0.2, True) for x in (-0.08, 0.0, 0.08)); c = Vector((0.012, yb + R_ * 0.93, 0)); z0, z1 = w - 0.055, jn.z + 0.065
    bn = "spine_02"      # omurganın ortası: kazan yürüyüşte sırttan ayrılmaz
    # gövde: altta kül kutusu, üstte kubbe
    K.lathe((c.x, c.y, z0), (0, 0, 1), [(0, R_ * 0.90), (0.012, R_ * 1.02), (0.05, R_ * 1.02), (0.058, R_), (z1 - z0, R_), (z1 - z0 + 0.03, R_ * 0.95), (z1 - z0 + 0.065, R_ * 0.76), (z1 - z0 + 0.085, R_ * 0.42), (z1 - z0 + 0.09, 0.02)], IRON, bn, 40)
    for zz in (z0 + 0.058, z0 + 0.365, z1 - 0.03):
        K.lathe((c.x, c.y, zz), (0, 0, 1), [(0, R_ + 0.001), (0.002, R_ + 0.009), (0.034, R_ + 0.009), (0.036, R_ + 0.001)], BAND, bn, 40, close=False)
        for i in range(18):
            a = 2 * math.pi * i / 18
            K.ball((c.x + math.cos(a) * (R_ + 0.011), c.y + math.sin(a) * (R_ + 0.011), zz + 0.018), 0.0075, (1, 1, 1), BAND, bn, sub=1)
    for i in range(9):                    # düşey ek yeri perçinleri
        K.ball((c.x + math.cos(2.3) * (R_ + 0.002), c.y + math.sin(2.3) * (R_ + 0.002), z0 + 0.135 + 0.02 * i), 0.0065, (1, 1, 1), BAND, bn, sub=1)
    # ocak ağzı: kazanın solunda (izometrik görünüşte kameraya dönük yan), hafif öne bakar
    da = math.radians(-13); dn = Vector((math.cos(da), math.sin(da), 0)); dt = Vector((-dn.y, dn.x, 0)); zc = z0 + 0.225; hw, hh = 0.118, 0.104
    P_ = lambda u, v, o: Vector((c.x, c.y, 0)) + dn * (math.sqrt(max(0.0, R_ * R_ - u * u)) + o) + dt * u + Vector((0, 0, zc + v))
    n = 15; out_ = []                     # kemerli çerçeve hattı
    for i in range(n + 1):
        a = math.pi * i / n; out_.append((hw * math.cos(a), hh * 0.45 + hh * 0.62 * math.sin(a)))
    out_ = [(hw, -hh)] + out_ + [(-hw, -hh)]
    vs = [P_(0, 0, 0.006)] + [P_(u * 0.9, v * 0.9, 0.006) for u, v in out_]; q = len(out_)
    _code(K.mesh(vs, [(0, 1 + i, 1 + (i + 1) % q) for i in range(q)], FIRE, bn), 253)
    rs = random.Random(4)
    for i in range(16):                   # ağızda yığılı kömür: altı kor, üstü kara
        u = rs.uniform(-0.8, 0.8) * hw; v = -hh * 0.86 + rs.random() * 0.035
        o = K.ball(P_(u, v, 0.013), rs.uniform(0.012, 0.022), (1, 1, 0.8), EMB if i % 3 else COAL, bn, 0.3, 2)
        if i % 3:
            _code(o, 254)
    fr = [P_(u * 1.06, v * 1.06, 0.012) for u, v in out_]
    K.tube(fr + [fr[0]], 0.0125, CAST, bn, 7)
    K.box(P_(0, -hh * 1.28, 0.026), (0.21, 0.085, 0.014), CAST, bn, Matrix((dt, dn, Vector((0, 0, 1)))).transposed(), 0.004)      # kül rafı
    # kapak: iki yatay dökme lama ve ızgara çubukları; menteşesi arkada, _door açısıyla döner
    dv, df = [], []

    def bar(u0, u1, v0, v1, o0, o1):
        b0 = len(dv)
        dv.extend([P_(u, v, o) for u in (u0, u1) for v in (v0, v1) for o in (o0, o1)])
        df.extend([tuple(b0 + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])
    top = lambda u: hh * 0.45 + hh * 0.62 * math.sqrt(max(0.0, 1 - (u / hw) ** 2))
    for i in range(6):
        u = -hw * 0.94 + hw * 1.88 * i / 5
        bar(u - 0.0062, u + 0.0062, -hh * 0.98, top(u) - 0.004, 0.022, 0.038)
    bar(-hw, hw, -hh, -hh + 0.024, 0.024, 0.043); bar(-hw, hw, 0.012, 0.034, 0.024, 0.043); bar(-hw * 0.8, hw * 0.8, hh * 0.72, hh * 0.72 + 0.018, 0.024, 0.043)
    bar(-hw * 0.72, -hw * 0.5, -0.012, 0.052, 0.04, 0.062)      # mandal
    hinge = P_(hw, 0, 0.03); door = _free_obj(ch, [v - hinge for v in dv], df, CAST, "_door", False, _limb_of(ch, bn, P_(0, 0, 0)))
    for v in (-hh * 0.8, 0.03):
        K.lathe(P_(hw * 1.05, v - 0.018, 0.026), (0, 0, 1), [(0, 0.011), (0.036, 0.011)], CAST, bn, 8)
    # baca: kubbenin arkasından çıkar, dirsekli, ağzı yırtık
    cb = Vector((c.x - 0.045, c.y + 0.055, z1 + 0.05)); ct = cb + Vector((-0.03, 0.05, 0.36))
    K.tube([cb, cb + Vector((0, 0.004, 0.10)), cb + Vector((-0.012, 0.022, 0.2)), ct], [0.047, 0.046, 0.046, 0.048], IRON, bn, 16)
    ax = (ct - (cb + Vector((-0.012, 0.022, 0.2)))).normalized()
    K.lathe(ct - ax * 0.03, ax, [(0, 0.05), (0.004, 0.062), (0.022, 0.062), (0.034, 0.058), (0.036, 0.046), (-0.01, 0.042)], BAND, bn, 18, close=False)
    K.lathe(ct - ax * 0.02, ax, [(0, 0.044), (0.001, 0.044)], COAL, bn, 14)
    # emniyet supabı ve buhar tepeliği
    K.lathe((c.x + 0.07, c.y - 0.02, z1 + 0.055), (0, 0, 1), [(0, 0.03), (0.02, 0.03), (0.024, 0.018), (0.075, 0.018), (0.08, 0.026), (0.092, 0.026), (0.097, 0.008), (0.125, 0.006)], BRASS, bn, 16)
    K.tube([(c.x + 0.07, c.y - 0.02, z1 + 0.17), (c.x + 0.07, c.y + 0.06, z1 + 0.155)], 0.006, STEEL, bn, 6)
    # bakır borular: kubbeden omuzları aşıp göğse iner
    for sx in (-1, 1):
        x1 = sx * 0.125; yf = K.front(x1, jn.z - 0.16)
        K.tube([(c.x + sx * 0.10, c.y - 0.05, z1 + 0.045), (sx * 0.135, c.y - 0.14, z1 + 0.085), (sx * 0.145, jn.y + 0.04, jn.z + 0.105), (sx * 0.145, jn.y - 0.085, jn.z + 0.045), (x1, yf - 0.032, jn.z - 0.09), (x1 * 0.9, yf - 0.042, jn.z - 0.2), (x1 * 0.5, K.front(0.05, jn.z - 0.27) - 0.045, jn.z - 0.27)], 0.0165, COPP, bn, 10)
        K.lathe((x1, yf - 0.032, jn.z - 0.105), (0, 0, 1), [(0, 0.022), (0.006, 0.025), (0.02, 0.025), (0.026, 0.022)], BRASS, bn, 6)
    y = K.front(0, jn.z - 0.27) - 0.05
    K.lathe((-0.075, y, jn.z - 0.27), (1, 0, 0), [(0, 0.02), (0.01, 0.027), (0.14, 0.027), (0.15, 0.02)], BRASS, bn, 12)
    K.tube([(0.052 * math.cos(a), y - 0.055, jn.z - 0.27 + 0.052 * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(21)]], 0.0085, RED, bn, 7)      # vana çarkı
    for i in range(3):
        a = math.radians(30 + 60 * i); K.tube([(0.05 * math.cos(a), y - 0.055, jn.z - 0.27 + 0.05 * math.sin(a)), (-0.05 * math.cos(a), y - 0.055, jn.z - 0.27 - 0.05 * math.sin(a))], 0.0055, RED, bn, 5)
    K.tube([(0, y, jn.z - 0.27), (0, y - 0.07, jn.z - 0.27)], 0.009, STEEL, bn, 8)
    gx = 0.128; gy = K.front(gx, jn.z - 0.15) - 0.07; gz = jn.z - 0.145                       # manometre
    K.lathe((gx, gy + 0.03, gz), (0.18, -1, 0.12), [(0, 0.04), (0.026, 0.043), (0.034, 0.043), (0.036, 0.036), (0.030, 0.035)], BRASS, bn, 22, close=False)
    K.lathe((gx + 0.005, gy + 0.002, gz + 0.003), (0.18, -1, 0.12), [(0, 0.036), (0.002, 0.036)], FACE, bn, 22); K.tube([(gx + 0.005, gy - 0.004, gz + 0.003), (gx + 0.026, gy - 0.002, gz + 0.018)], 0.003, RED, bn, 5)
    # taşıma kayışları: omuz ve göğüs
    for sx in (-1, 1):
        K.tube([(sx * 0.13, yb + 0.03, jn.z - 0.06), (sx * 0.098, jn.y + 0.04, jn.z + 0.05), (sx * 0.09, jn.y - 0.075, jn.z + 0.015), (sx * 0.085, K.front(sx * 0.085, jn.z - 0.12) - 0.012, jn.z - 0.12), (sx * 0.10, K.front(sx * 0.10, w + 0.12) - 0.014, w + 0.12), (sx * 0.17, jn.y + 0.02, w + 0.06), (sx * 0.12, yb + 0.02, w + 0.05)], 0.0185, STRAP, bn, 6)
    K.tube(_loop(K, w + 0.015, 0.03), 0.02, STRAP, "pelvis", 6)
    K.box((0.0, K.front(0, w + 0.015) - 0.05, w + 0.015), (0.075, 0.016, 0.058), BRASS, "pelvis", None, 0.004)
    # deri önlük: belden dize, kavrulmuş ve delik
    n, m_ = 13, 9; vs = []; rs = random.Random(8)
    for i in range(n):
        x = -0.22 + 0.44 * i / (n - 1); y0 = K.front(max(-0.19, min(0.19, x)), w - 0.01) - 0.03; L_ = 0.44 + 0.06 * math.sin(i * 1.7) - (0.15 if i in (8, 9) else 0.0)
        for j in range(m_):
            u = j / (m_ - 1.0); vs.append((x * (1 + 0.1 * u), y0 + 0.05 * u * (1 - u) - 0.05 * u + 0.014 * math.sin(i * 1.6) * u + 0.07 * abs(x / 0.22) ** 3, w + 0.0 - L_ * u + rs.uniform(-0.007, 0.007)))
    K.mesh(vs, [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(n - 1) for j in range(m_ - 1) if not (i == 3 and j in (4, 5))], LTH, "pelvis", thick=0.006, smooth=True)
    # göz: alna itilmiş değil, takılı kaynakçı gözlüğü
    ez, ey = J["joint-l-eye"].z, J["joint-l-eye"].y
    for sx in (-1, 1):
        K.lathe((sx * 0.032, ey - 0.004, ez), (sx * 0.12, -1, 0.0), [(0, 0.027), (0.022, 0.026), (0.03, 0.028), (0.034, 0.024), (0.026, 0.021)], BRASS, "head", 16, close=False); K.lathe((sx * 0.034, ey - 0.026, ez), (sx * 0.12, -1, 0), [(0, 0.022), (0.002, 0.022)], GOG, "head", 16)
    K.tube([(math.sin(a) * 0.083, ch.headc.y + 0.008 - math.cos(a) * 0.098, ez + 0.004) for a in [math.radians(d) for d in range(38, 323, 19)]], 0.0085, STRAP, "head", 6)
    n0 = len(ch.objs)
    # kömür küreği: sağ avuçta, sapı ön kola dik; ağzında köz (yalnız atışta)
    hd, el = J["joint-r-hand"], J["joint-r-elbow"]; f = (hd - el).normalized(); g_ = hd + f * 0.075
    side = Vector((0, -1, 0)); side = (side - f * side.dot(f)).normalized(); a, b_ = g_ - side * 0.40, g_ + side * 0.42
    K.tube([a.lerp(b_, t) for t in (0, 0.25, 0.5, 0.75, 1.0)], [0.0165, 0.0155, 0.0155, 0.0165, 0.018], WOOD, "hand_r", 10)
    up = side.cross(f).normalized()
    if up.z < 0:
        up = -up
    lat = side.cross(up).normalized()
    K.tube([a + lat * 0.05, a - side * 0.035 + lat * 0.045, a - side * 0.045, a - side * 0.035 - lat * 0.045, a - lat * 0.05, a + lat * 0.05], 0.009, WOOD, "hand_r", 7)
    K.tube([b_ - side * 0.05, b_ + side * 0.02], [0.023, 0.026], STEEL, "hand_r", 10)
    n, m_ = 9, 8; vs = []
    for i in range(n):
        u = -1 + 2 * i / (n - 1.0)
        for j in range(m_):
            v = j / (m_ - 1.0); wd = 0.088 + 0.03 * math.sin(v * 2.4) - (0.05 * max(0, v - 0.75) / 0.25)
            vs.append(b_ + side * (0.01 + 0.25 * v + (0.02 * (1 - u * u) if v > 0.9 else 0)) + lat * u * wd + up * (0.036 * abs(u) ** 2.4 * (1 - 0.55 * v) + 0.026 * (1 - v) ** 3 - 0.012))
    K.mesh(vs, [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(n - 1) for j in range(m_ - 1)], STEEL, "hand_r", thick=0.005, smooth=True)
    ch.coals = []; rs = random.Random(11)
    for i in range(15):
        o = K.ball(b_ + side * rs.uniform(0.05, 0.2) + lat * rs.uniform(-0.06, 0.06) + up * rs.uniform(0.012, 0.05), rs.uniform(0.018, 0.032), (1, 1, 0.85), EMB if i % 4 else COAL, "hand_r", 0.35, 2)
        if i % 4:
            _code(o, 254)
        ch.coals.append(o)

    shov = ch.objs[n0:]                   # kürek serbest nesne: savururken iki el sapta kayar (_sd: uzay yönü, _sg: sağ elin saptaki yeri)
    lc_ = {o.name: _limb_of(ch, "hand_r", hd) for o in shov}
    for o in shov:
        o.parent = None; o.matrix_world = Matrix()
        if not o.get("code"):
            o["code"] = lc_[o.name]
    B0 = Matrix((lat, side, up)).transposed()

    def dyn(P):
        AW = ch.h.arm.matrix_world.to_3x3()
        M_ = AW @ ch.rig.D[bn] @ Matrix.Rotation(math.radians(-P.get("_door", 0.0)), 3, "Z")
        door.matrix_world = Matrix.Translation(_bone_pt(ch, bn, hinge)) @ M_.to_4x4()
        R_h = ch.rig.D["hand_r"]; w_ = P.get("_sw", 0.0)
        if w_ > 0.0:
            d_ = Vector((P["_sd.x"], P["_sd.y"], P["_sd.z"])).normalized(); u_ = Vector((0, 0, 1)); u_ = (u_ - d_ * u_.dot(d_)).normalized()
            R1 = Matrix((d_.cross(u_), d_, u_)).transposed()
            if (B0.determinant() > 0) != (R1.determinant() > 0):
                R1 = Matrix((-d_.cross(u_), d_, u_)).transposed()
            R_h = R_h.to_quaternion().slerp((R1 @ B0.inverted()).to_quaternion(), min(1.0, w_)).to_matrix()
        M2 = Matrix.Translation(_bone_pt(ch, "hand_r", g_)) @ (AW @ R_h).to_4x4() @ Matrix.Translation(-g_ - side * P.get("_sg", 0.0))
        ch.shM = ch.h.arm.matrix_world.inverted() @ M2
        for o in shov:
            o.matrix_world = M2
        for o in ch.coals:
            o.hide_render = P.get("_coal", 0.0) < 0.5
    ch.dyn = dyn
    ch.fxp = {"fx1": (bn, P_(0, 0, 0.03)), "fx2": (bn, ct + ax * 0.02), "fx3": ("hand_r", b_ + side * 0.15 + up * 0.04)}


# ================================================================ çengelci
def _hook_meshes(ch, HAZ, STEEL, DARK):
    """Vinç kancası bloku; orijin: zincirin bağlandığı üst halka, aşağı -Z, ölçek iskeletinki."""
    obs = []
    cd = _limb_of(ch, "hand_l", ch.h.joints["joint-l-hand"])

    def add(vs, fs, mat, nm, smooth=True):
        obs.append(_free_obj(ch, vs, fs, mat, "_hk" + nm, smooth, cd))

    def lathe(c, ax, prof, mat, nm, segs=20):
        ax = Vector(ax).normalized(); x = ax.orthogonal().normalized(); y = ax.cross(x); c = Vector(c); vs = []; fs = []
        for h_, r_ in prof:
            vs += [c + ax * h_ + (x * math.cos(a) + y * math.sin(a)) * r_ for a in [2 * math.pi * j / segs for j in range(segs)]]
        for i in range(len(prof) - 1):
            fs += [(i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + (j + 1) % segs, (i + 1) * segs + j) for j in range(segs)]
        add(vs, fs + [tuple(range(segs))[::-1], tuple((len(prof) - 1) * segs + j for j in range(segs))], mat, nm)

    def tube(pts, r, mat, nm):
        o = tube_mesh(ch.name + "_hk" + nm, [Vector(p) for p in pts], r, mat, 9); ch._rest_attr(o); ch.objs.append(o); o["code"] = cd; obs.append(o)
    for k in range(3):                    # üç halka
        z = -0.035 - 0.052 * k; w_ = (1, 0, 0) if k % 2 else (0, 1, 0)
        tube([Vector((0, 0, z - 0.036 * math.cos(a))) + Vector(w_) * 0.021 * math.sin(a) for a in [2 * math.pi * q / 14 for q in range(15)]], 0.0095, DARK, "c%d" % k)
    zb = -0.19
    for sx in (-1, 1):                    # yan yanaklar: ikaz boyalı sac
        n = 16; ring = [(0.075 * math.cos(2 * math.pi * i / n), 0.095 * math.sin(2 * math.pi * i / n)) for i in range(n)]
        vs = [(sx * (0.028 + 0.012 * o_), y, zb - 0.055 + z) for o_ in (0, 1) for (y, z) in ring]
        add(vs, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], HAZ, "s%d" % sx, False)
        lathe((sx * 0.038, 0, zb - 0.055), (sx, 0, 0), [(0, 0.022), (0.012, 0.022), (0.016, 0.014)], STEEL, "b%d" % sx, 6)
    lathe((-0.026, 0, zb - 0.055), (1, 0, 0), [(0, 0.07), (0.01, 0.07), (0.018, 0.052), (0.034, 0.052), (0.042, 0.07), (0.052, 0.07)], STEEL, "w", 26)      # makara
    lathe((0, 0, zb - 0.135), (0, 0, -1), [(0, 0.03), (0.02, 0.034), (0.045, 0.03), (0.055, 0.022), (0.08, 0.021)], STEEL, "sw", 16)
    zc = zb - 0.135 - 0.08 - 0.088; pts = [(0, 0, zb - 0.2)]; rr = [0.021]      # kanca: kalın gövde, sivri uç
    for i in range(17):
        a = math.radians(78 - 262 * i / 16.0)
        pts.append((0, 0.004 - 0.083 * math.cos(a) * (1 if i < 14 else 1 + 0.12 * (i - 13)), zc + 0.083 * math.sin(a))); rr.append(0.0235 + 0.012 * math.sin(math.pi * min(1.0, i / 11.0)) - (0.0055 * max(0, i - 11)))
    tube(pts, rr, STEEL, "h")
    ch.hook_len = 0.52; ch.swing = []
    for k in range(9):                    # savururken avuçtan boşalan zincir (_clen: dinlenme biriminde uzunluk)
        w_ = (1, 0, 0) if k % 2 else (0, 1, 0)
        o = tube_mesh(ch.name + "_sw%d" % k, [Vector((0, 0, -0.03 - 0.036 * math.cos(a))) + Vector(w_) * 0.021 * math.sin(a) for a in [2 * math.pi * q / 14 for q in range(15)]], 0.0095, DARK, 7)
        ch._rest_attr(o); ch.objs.append(o); o["code"] = cd; ch.swing.append(o)
    return obs


def _gear_hook(ch):
    """Vinççi: çıplak gövdede çapraz kalın zincir, sol omuzda makara, demir ağızlık, sol elde vinç kancası, tulum önlüğü."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist; hc = ch.headc
    DARK = iron_mat("hk_dark", (0.12, 0.10, 0.09), 0.62, metal=0.6, rough=0.5, blood=0.5); STEEL = iron_mat("hk_steel", (0.27, 0.26, 0.25), 0.3, metal=0.75, rough=0.38, blood=0.9); HAZ = iron_mat("hk_haz", (0.2, 0.19, 0.18), 0.35, paint=(0.62, 0.33, 0.02), metal=0.3, blood=0.6)
    STRAP = plain_mat("hk_strap", (0.085, 0.052, 0.03), 0.6, nz=0.7, scale=30, bumpv=0.3); DEN = cloth2("hk_denim", "denim_fabric", (0.085, 0.115, 0.19), 0.35, dirt=0.9, blood=1.6, wear=0.7, soot=0.6); BRASS = iron_mat("hk_brass", (0.5, 0.33, 0.12), 0.1, metal=0.8, rough=0.35, blood=0.2)
    # tulum göğüslüğü ve tek sağlam askı
    K.plate(-0.115, 0.115, w - 0.01, jn.z - 0.235, DEN, "spine_02", 0.007, 0.016, cut=0.012, rivets=[], seed=5, n=11)
    K.plate(-0.055, 0.06, jn.z - 0.36, jn.z - 0.27, DEN, "spine_02", 0.008, 0.026, cut=0.004, rivets=[], seed=6, n=5)
    K.tube([(-0.095, K.front(-0.095, jn.z - 0.25) - 0.02, jn.z - 0.25), (-0.1, K.front(-0.1, jn.z - 0.1) - 0.014, jn.z - 0.1), (-0.095, jn.y - 0.02, jn.z + 0.045), (-0.07, K.front(-0.07, jn.z - 0.1, True) + 0.014, jn.z - 0.1), (0.03, K.front(0.03, w + 0.1, True) + 0.016, w + 0.1)], 0.017, DEN, "spine_03", 6)
    K.box((-0.095, K.front(-0.095, jn.z - 0.25) - 0.036, jn.z - 0.255), (0.045, 0.012, 0.05), BRASS, "spine_02", None, 0.004)
    K.tube([(0.10, K.front(0.1, jn.z - 0.26) - 0.02, jn.z - 0.26), (0.115, K.front(0.1, jn.z - 0.34) - 0.05, jn.z - 0.34), (0.105, K.front(0.1, jn.z - 0.42) - 0.06, jn.z - 0.44)], [0.016, 0.015, 0.012], DEN, "spine_02", 6)      # kopuk askı
    # geniş kaldırma kemeri
    for dz in (-0.028, 0.0, 0.028):
        K.tube(_loop(K, w + 0.015 + dz, 0.03), 0.018, STRAP, "pelvis", 6)
    K.box((0.0, K.front(0, w + 0.015) - 0.052, w + 0.015), (0.1, 0.018, 0.085), STEEL, "pelvis", None, 0.006)
    # çapraz kalın zincir: göğüsten sırta iki tur (bağ sağ kalçada)
    for t in range(2):
        pts = []
        for k in range(33):
            a = 2 * math.pi * k / 32; u, v = math.cos(a), math.sin(a)      # u: sol omuz (+x) -> sağ kalça
            x = 0.17 * u + 0.01; z = (jn.z + w) * 0.5 + 0.045 - 0.05 * t + (0.235 if u > 0 else 0.2) * u; z = min(z, jn.z + 0.055 - 0.04 * t); zz = min(max(z, w), jn.z - 0.06); xx = max(-0.165, min(0.165, x))
            f_, b_ = K.front(xx, zz) - 0.03 - 0.012 * t, K.front(xx, zz, True) + 0.03 + 0.01 * t; m_ = 0.5 * (f_ + b_)
            pts.append((x * 1.05, m_ + (f_ - m_ if v > 0 else b_ - m_) * min(1.0, abs(v) * 2.2), z))
        K.chain(pts, DARK, "spine_03", 0.0125, 0.058)
    # sol omuzda makara (zincir üstünden geçer) ve deri omuzluk
    sh = J["joint-l-shoulder"]; d = 1 if sh.x > 0 else -1
    for k in range(3):
        K.lathe((sh.x + d * (-0.05 + 0.03 * k), sh.y, sh.z + 0.03), (d, 0, -0.35), [(0, 0.098 - 0.006 * k), (0.022, 0.092 - 0.008 * k)], STRAP, "clavicle_l", 18)
    ax = Vector((d, -0.25, 0.22)).normalized(); c = Vector((sh.x + d * 0.035, sh.y - 0.01, sh.z + 0.115))
    K.lathe(c - ax * 0.03, ax, [(0, 0.082), (0.012, 0.086), (0.022, 0.064), (0.038, 0.064), (0.048, 0.086), (0.06, 0.082)], STEEL, "clavicle_l", 28)
    K.lathe(c - ax * 0.045, ax, [(0, 0.03), (0.09, 0.03), (0.098, 0.018)], DARK, "clavicle_l", 6)
    for sgn in (-1, 1):
        K.box(c + ax * sgn * 0.043 - Vector((0, 0, 0.045)), (0.012, 0.07, 0.18), HAZ, "clavicle_l", ax.to_track_quat("X", "Z").to_matrix(), 0.004)
    # sağ omuzdan sarkan zincir kangalı
    for t in range(5):
        x0 = -0.135 - 0.012 * t; L_ = 0.27 + 0.05 * math.sin(t * 2.3) + 0.02 * t; pts = []
        for k in range(22):
            a = math.pi * 2 * k / 21; u = 0.5 - 0.5 * math.cos(a); sd = 1 if a < math.pi else -1; zz = jn.z + 0.05 - L_ * u
            f_ = K.front(max(x0, -0.165), min(zz, jn.z - 0.06)) - 0.034 - 0.007 * t; b_ = K.front(max(x0, -0.165), min(zz, jn.z - 0.06), True) + 0.03 + 0.007 * t
            y = f_ if sd > 0 else b_
            if zz > jn.z - 0.03:
                e = (zz - (jn.z - 0.03)) / 0.08; y = y * (1 - e) + (jn.y - 0.0) * e
            pts.append((x0 + 0.02 * math.sin(a), y, zz))
        K.chain(pts[:11], DARK, "spine_03", 0.0085, 0.042); K.chain(pts[11:], DARK, "spine_03", 0.0085, 0.042)
    # sol ön kola sarılı zincir
    el, wr = J["joint-l-elbow"], J["joint-l-hand"]; af = (wr - el).normalized(); L_ = (wr - el).length; x_ = af.orthogonal().normalized(); y_ = af.cross(x_)
    K.chain([el + af * L_ * (0.2 + 0.72 * k / 48.0) + (x_ * math.cos(k * 0.62) + y_ * math.sin(k * 0.62)) * (0.066 - 0.014 * k / 48.0) for k in range(49)], DARK, "lowerarm_l", 0.0085, 0.042)
    ua = J["joint-l-shoulder"]; aa = (el - ua).normalized(); od = Vector((d, -0.35, 0)); od = (od - aa * od.dot(aa)).normalized()      # makaradan ön kola inen zincir
    K.chain([ua + aa * (el - ua).length * u + od * (0.098 - 0.036 * u) + Vector((0, 0, 0.05 * (1 - u) ** 3)) for u in [q / 9.0 for q in range(10)]], DARK, "upperarm_l", 0.0095, 0.046)
    # bileklik ve sağ el sargısı
    e2, w2 = J["joint-r-elbow"], J["joint-r-hand"]; a2 = (w2 - e2).normalized(); L2 = (w2 - e2).length
    K.lathe(e2 + a2 * L2 * 0.45, a2, [(0, 0.056), (0.008, 0.06), (L2 * 0.42, 0.05), (L2 * 0.44, 0.044)], STRAP, "lowerarm_r", 16, close=False)
    for u in (0.52, 0.74):
        K.lathe(e2 + a2 * L2 * u, a2, [(0, 0.06 - 0.012 * u), (0.002, 0.064 - 0.012 * u), (0.018, 0.064 - 0.012 * u), (0.02, 0.058 - 0.012 * u)], STEEL, "lowerarm_r", 16, close=False)
    # demir ağızlık: çeneyi saran lama, dişi andıran çubuklar, ense kayışı
    mz = J["joint-mouth"].z; my = J["joint-mouth"].y
    for (dz, r_) in ((0.022, 0.0), (-0.04, -0.006)):
        K.tube([(math.sin(a) * (0.082 + r_), hc.y + 0.004 - math.cos(a) * (abs(hc.y - my) + 0.022 + r_), mz + dz + 0.012 * (1 - math.cos(a))) for a in [math.radians(q) for q in range(-104, 105, 13)]], 0.0085, STEEL, "head", 6)
    for i in range(7):
        a = math.radians(-54 + 18 * i); r1 = abs(hc.y - my) + 0.025
        K.tube([(math.sin(a) * 0.084, hc.y + 0.004 - math.cos(a) * r1, mz + 0.022), (math.sin(a) * 0.087, hc.y - 0.002 - math.cos(a) * (r1 + 0.005), mz - 0.01), (math.sin(a) * 0.078, hc.y + 0.006 - math.cos(a) * (r1 - 0.004), mz - 0.04)], 0.0055, STEEL, "head", 6)
    K.tube([(math.sin(a) * 0.085, hc.y + 0.004 - math.cos(a) * 0.098, mz + 0.03) for a in [math.radians(q) for q in range(100, 261, 16)]], 0.010, STRAP, "head", 6)
    K.tube([(0, hc.y - abs(hc.y - my) - 0.02, mz + 0.022), (0, hc.y - 0.105, J["joint-l-eye"].z + 0.03), (0, hc.y - 0.06, J["joint-head-2"].z - 0.01), (0, hc.y + 0.05, J["joint-head-2"].z - 0.005), (0, hc.y + 0.11, J["joint-l-eye"].z)], 0.0085, STRAP, "head", 6)
    ch.hk = _hook_meshes(ch, HAZ, STEEL, DARK)
    hp = J["joint-l-hand"] + (J["joint-l-hand"] - J["joint-l-elbow"]).normalized() * 0.085

    def dyn(P):
        k = ch.k; p = _bone_pt(ch, "hand_l", hp); show = P.get("_hook", 1.0) > 0.5; a = math.radians(P.get("_hang", 0.0)); L_ = ch.hook_len * k * 1.32
        if "_hang" not in P and p.z < L_ + 0.02:      # yere yakın el: kanca yere yatar
            a = math.acos(max(-0.05, min(1.0, (p.z - 0.05) / L_)))
        yw = math.radians(P.get("_hyaw", 0.0))
        M_ = Matrix.Translation(p) @ Matrix.Rotation(yw, 4, "Z") @ Matrix.Rotation(a, 4, "X") @ Matrix.Diagonal((k * 1.32, k * 1.32, k * 1.32, 1))
        n_ = int(round(P.get("_clen", 0.0) / 0.052)) if show else 0
        for i, o in enumerate(ch.swing):
            o.hide_render = i >= n_; o.matrix_world = M_ @ Matrix.Translation((0, 0, -0.052 * i))
        M_ = M_ @ Matrix.Translation((0, 0, -0.052 * n_))
        for o in ch.hk:
            o.hide_render = not show; o.matrix_world = M_
    ch.dyn = dyn
    ch.fxp = {"fx1": ("hand_l", hp), "fx2": ("clavicle_l", c + Vector((0, 0, 0.08))), "fx3": ("hand_r", J["joint-r-hand"] + a2 * 0.085)}


# ================================================================ anonsçu
def _horn(K, c, ax, mat, inner, dark, bone, code, s=1.0):
    """Reentran hoparlör: ağzı açılan boru, ortada iç koni, arkada sürücü kutusu, U ayak."""
    ax = Vector(ax).normalized(); c = Vector(c)
    pr = [(0.0, 0.03), (0.05, 0.034), (0.11, 0.046), (0.17, 0.066), (0.22, 0.093), (0.262, 0.125), (0.285, 0.15), (0.292, 0.158), (0.297, 0.158), (0.296, 0.15), (0.272, 0.126), (0.228, 0.09), (0.17, 0.062)]
    _code(K.lathe(c, ax, [(h_ * s, r_ * s) for h_, r_ in pr], mat, bone, 36, close=False), code)
    _code(K.lathe(c + ax * 0.165 * s, ax, [(0, 0.064 * s), (0.001, 0.064 * s)], inner, bone, 20), code)
    _code(K.lathe(c + ax * 0.17 * s, ax, [(0, 0.05 * s), (0.02 * s, 0.05 * s), (0.055 * s, 0.03 * s), (0.075 * s, 0.012 * s)], mat, bone, 20), code)
    _code(K.lathe(c - ax * 0.10 * s, ax, [(0, 0.04 * s), (0.008 * s, 0.056 * s), (0.078 * s, 0.056 * s), (0.086 * s, 0.04 * s), (0.105 * s, 0.032 * s)], dark, bone, 18), code)
    return c + ax * 0.12 * s


def _gear_horn(ch):
    """Anonsçu: sırtında amfi kutusu ve anons direği, dört huni hoparlör, gövdeye dolanmış kablolar, elinde mikrofon, kırmızı kasket."""
    K = _Kit(ch); J = K.J; jn = J["joint-neck"]; w = ch.waist; hc = ch.headc; ez, ey = J["joint-l-eye"].z, J["joint-l-eye"].y; bn = "spine_03"
    GREY = iron_mat("an_horn", (0.17, 0.17, 0.16), 0.36, paint=(0.40, 0.41, 0.36), metal=0.2, rough=0.5, blood=0.6); INN = plain_mat("an_in", (0.012, 0.011, 0.011), 0.9); DARK = iron_mat("an_dark", (0.07, 0.07, 0.072), 0.35, metal=0.5, rough=0.5, blood=0.2)
    BOX = iron_mat("an_box", (0.10, 0.11, 0.10), 0.3, paint=(0.115, 0.15, 0.115), metal=0.2, rough=0.55, blood=0.5); PIPE = iron_mat("an_pipe", (0.2, 0.2, 0.19), 0.45, metal=0.6, rough=0.45, blood=0.3); CAB = plain_mat("an_cab", (0.016, 0.015, 0.015), 0.5, nz=0.3); CAB2 = plain_mat("an_cab2", (0.2, 0.03, 0.02), 0.5, nz=0.4)
    STRAP = plain_mat("an_strap", (0.10, 0.09, 0.06), 0.7, nz=0.6, scale=40); GOLD = iron_mat("an_gold", (0.62, 0.42, 0.13), 0.04, metal=0.85, rough=0.3, blood=0.3); TUBE = emis_mat("an_tube", (1.0, 0.36, 0.06), 6.0); LED = emis_mat("an_led", (1.0, 0.05, 0.02), 7.0); STEEL = iron_mat("an_steel", (0.3, 0.3, 0.3), 0.2, metal=0.8, rough=0.35, blood=0.4)
    GLS = plain_mat("an_gls", (0.05, 0.05, 0.05), 0.1, nz=0.1, bumpv=0)
    yb = max(K.front(x, jn.z - 0.2, True) for x in (-0.06, 0, 0.06))
    # amfi kutusu: yan yüzünde (kameraya dönük) lamba penceresi ve düğmeler
    bc = Vector((0.0, yb + 0.092, jn.z - 0.2)); K.box(bc, (0.31, 0.15, 0.33), BOX, bn, None, 0.012)
    for z in (-0.12, 0.12):
        K.box(bc + Vector((0, 0, z)), (0.318, 0.158, 0.014), DARK, bn, None, 0.004)
    sx_ = bc.x + 0.157
    K.box((sx_, bc.y, bc.z + 0.045), (0.006, 0.105, 0.09), INN, bn, None, 0.002)
    for k in range(3):
        _code(K.lathe((sx_ + 0.006, bc.y - 0.034 + 0.034 * k, bc.z + 0.012), (0, 0, 1), [(0, 0.010), (0.045, 0.011), (0.06, 0.004)], TUBE, bn, 10), 253)
    for k in range(4):
        K.tube([(sx_ + 0.018, bc.y - 0.045 + 0.03 * k, bc.z + 0.0), (sx_ + 0.018, bc.y - 0.045 + 0.03 * k, bc.z + 0.09)], 0.003, STEEL, bn, 5)
    for k in range(3):
        K.lathe((sx_, bc.y - 0.035 + 0.035 * k, bc.z - 0.06), (1, 0, 0), [(0, 0.014), (0.016, 0.012)], DARK, bn, 12)
    _code(K.ball((sx_ + 0.004, bc.y + 0.05, bc.z - 0.095), 0.0085, (1, 1, 1), LED, bn, sub=2), 254)
    # direk: iki boru, üstte çapraz kol; dört hoparlör (kod: hangi sırayla kopar)
    zt = J["joint-head-2"].z + 0.10; ym = yb + 0.12
    for sx in (-1, 1):
        K.tube([(sx * 0.07, ym, bc.z - 0.1), (sx * 0.07, ym, jn.z + 0.05), (sx * 0.05, ym + 0.01, zt + 0.08)], 0.0125, PIPE, bn, 8)
    K.tube([(-0.22, ym, zt - 0.05), (0.22, ym, zt - 0.05)], 0.0125, PIPE, bn, 8); K.tube([(-0.07, ym, jn.z + 0.13), (0.07, ym, jn.z + 0.13)], 0.010, PIPE, bn, 8)
    for sx in (-1, 1):
        K.box((sx * 0.06, ym - 0.004, zt - 0.05), (0.036, 0.04, 0.045), DARK, bn, None, 0.004)
    HN = [((0.20, ym - 0.015, zt - 0.035), (0.80, -0.62, 0.04), 1.0, 252), ((-0.17, ym - 0.03, zt - 0.02), (-0.42, -0.9, 0.05), 0.98, 243), ((0.03, ym + 0.01, zt + 0.16), (0.30, -0.93, 0.16), 1.08, 234), ((0.02, ym + 0.07, zt + 0.0), (0.42, 0.9, 0.05), 0.92, 225)]
    ends = []
    for (c, ax, s_, cd) in HN:
        ax = Vector(ax).normalized(); c = Vector(c) + ax * 0.03
        ends.append(c - ax * 0.10 * s_)
        _horn(K, c, ax, GREY, INN, DARK, bn, cd, s_)
        up = Vector((0, 0, 1)); lt = ax.cross(up).normalized(); m = c + ax * 0.03
        _code(K.tube([m + lt * 0.066, m + lt * 0.07 - up * 0.055, m - up * 0.075, m - lt * 0.07 - up * 0.055, m - lt * 0.066], 0.0075, STEEL, bn, 6), cd)
    K.tube([(0.03, ym + 0.01, zt + 0.02), (0.03, ym + 0.01, zt + 0.1)], 0.011, PIPE, bn, 8)
    # kablolar: sürücülerden amfiye, sonra gövdeye ve kola dolanır
    for i, e in enumerate(ends):
        b_ = bc + Vector((-0.1 + 0.066 * i, 0.03, 0.17)); s_ = 0.05 * (1 if i % 2 else -1)
        K.tube([e, e + Vector((s_, 0.05, -0.05)), e.lerp(b_, 0.45) + Vector((s_ * 1.6, 0.055, -0.06)), e.lerp(b_, 0.8) + Vector((0, 0.05, 0)), b_], 0.0075, CAB if i != 2 else CAB2, bn, 6)
    for t in range(3):                    # göğse çapraz dolanan demet
        pts = []
        for k in range(29):
            a = 2 * math.pi * k / 28; u, v = math.cos(a), math.sin(a); x = 0.13 * u; z = (jn.z + w) * 0.5 + 0.03 + 0.025 * t + 0.16 * u * (1 if t % 2 else -0.8); zz = min(max(z, w), jn.z - 0.06); xx = max(-0.13, min(0.13, x))
            f_, b_ = K.front(xx, zz) - 0.02 - 0.006 * t, K.front(xx, zz, True) + 0.02; m_ = 0.5 * (f_ + b_); pts.append((x * 1.1, m_ + (f_ - m_ if v > 0 else b_ - m_) * min(1.0, abs(v) * 2.2), z))
        K.tube(pts, 0.0085, CAB if t != 1 else CAB2, "spine_02", 6)
    el, sh = J["joint-l-elbow"], J["joint-l-shoulder"]; af = (el - sh).normalized(); x_ = af.orthogonal().normalized(); y_ = af.cross(x_)
    K.tube([sh + af * (0.06 + 0.16 * k / 26.0) + (x_ * math.cos(k * 0.7) + y_ * math.sin(k * 0.7)) * 0.058 for k in range(27)], 0.007, CAB, "upperarm_l", 6)
    # askılar, kemer ve kalçada akü
    for sx in (-1, 1):
        K.tube([(sx * 0.11, yb + 0.03, jn.z - 0.06), (sx * 0.09, jn.y + 0.03, jn.z + 0.035), (sx * 0.085, jn.y - 0.07, jn.z - 0.005), (sx * 0.085, K.front(sx * 0.085, jn.z - 0.13) - 0.014, jn.z - 0.13), (sx * 0.115, K.front(sx * 0.11, w + 0.13) - 0.01, w + 0.13), (sx * 0.12, yb + 0.02, w + 0.1)], 0.0125, STRAP, bn, 6)
    K.tube(_loop(K, w + 0.01, 0.024, half=0.15), 0.0145, STRAP, "pelvis", 6)
    hx = 0.165; hy = jn.y + 0.03; K.box((hx, hy, w - 0.07), (0.075, 0.15, 0.13), DARK, "pelvis", None, 0.008)
    for k, m in ((-1, CAB2), (1, CAB)):
        K.lathe((hx, hy + k * 0.045, w - 0.008), (0, 0, 1), [(0, 0.010), (0.018, 0.009)], STEEL, "pelvis", 8)
        K.tube([(hx, hy + k * 0.045, w + 0.01), (hx + 0.02, hy + k * 0.05 + 0.03, w + 0.055), (0.12, yb + 0.05, w + 0.1)], 0.007, m, "pelvis", 6)
    # üniforma: sırma düğmeler, apoletler, göğüs kartı
    for k in range(4):
        z = jn.z - 0.15 - 0.075 * k; K.ball((0.012, K.front(0.0, z) - 0.036, z), 0.0095, (1, 0.6, 1), GOLD, "spine_03" if k < 2 else "spine_01", sub=2)
    for s_, sg in (("l", 1), ("r", -1)):
        sh_ = J["joint-%s-shoulder" % s_]; dd = 1 if sh_.x > 0 else -1; K.box((sh_.x - dd * 0.025, sh_.y, sh_.z + 0.062), (0.1, 0.05, 0.010), GOLD, "clavicle_" + s_, Euler((0, math.radians(dd * 17), 0)).to_matrix(), 0.003)
    K.box((0.075, K.front(0.075, jn.z - 0.17) - 0.036, jn.z - 0.17), (0.06, 0.006, 0.022), GOLD, bn, None, 0.002)
    # kırmızı hareket memuru kasketi: tepsi, sırma şerit, siyah siper
    RED = cloth2("an_cap", "stretch_poplin", (0.62, 0.045, 0.035), 0.3, dirt=0.45, blood=0.5, wear=0.4, soot=0.35); BLK = plain_mat("an_peak", (0.012, 0.012, 0.014), 0.25, nz=0.2, coat=0.4)
    cc = Vector((0, hc.y + 0.012, ez + 0.052)); tl = Vector((0.03, -0.16, 1)).normalized()
    K.lathe(cc, tl, [(0, 0.092), (0.03, 0.094), (0.036, 0.097)], BLK, "head", 32, close=False); K.lathe(cc + tl * 0.012, tl, [(0, 0.0945), (0.001, 0.0965), (0.013, 0.0965), (0.014, 0.0945)], GOLD, "head", 32, close=False)
    K.lathe(cc + tl * 0.034, tl, [(0, 0.096), (0.02, 0.112), (0.034, 0.127), (0.044, 0.128), (0.052, 0.118), (0.054, 0.06), (0.054, 0.004)], RED, "head", 36)
    n = 13; vs = []
    for i in range(n):
        a = math.radians(-62 + 124 * i / (n - 1))
        for j in range(4):
            u = j / 3.0; r_ = 0.092 + 0.052 * u * math.cos(a) ** 0.6; vs.append(cc + Vector((math.sin(a) * r_, -math.cos(a) * r_ * 1.08, -0.004 - 0.03 * u * u + 0.012 * abs(math.sin(a)))))
    K.mesh(vs, [(i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1) for i in range(n - 1) for j in range(3)], BLK, "head", thick=0.004, smooth=True)
    K.ball(cc + Vector((0, -0.112, 0.058)), 0.016, (1, 0.4, 1), GOLD, "head", sub=2)
    # sol elde anons mikrofonu, kıvrık kablosu amfiye gider
    hd, elw = J["joint-l-hand"], J["joint-l-elbow"]; f = (hd - elw).normalized(); g_ = hd + f * 0.075; sd = Vector((0, -1, 0)); sd = (sd - f * sd.dot(f)).normalized()
    K.tube([g_ - sd * 0.08, g_ + sd * 0.07], [0.018, 0.02], DARK, "hand_l", 12); K.lathe(g_ + sd * 0.07, sd, [(0, 0.02), (0.01, 0.034), (0.03, 0.041), (0.055, 0.041), (0.075, 0.03), (0.084, 0.01)], STEEL, "hand_l", 18)
    for k in range(3):
        K.lathe(g_ + sd * (0.10 + 0.016 * k), sd, [(0, 0.0415), (0.004, 0.0425), (0.005, 0.0415)], DARK, "hand_l", 18, close=False)
    hose = _Hose(ch, "_cord", (bn, bc + Vector((0.15, -0.02, -0.12))), (0.16, 0.02, -0.25), ("hand_l", g_ - sd * 0.08), tuple(-sd * 0.22 + Vector((0, 0, -0.12))), 0.0085, CAB, _limb_of(ch, "lowerarm_l", (hd + elw) / 2), n=64, curl=0.02, turns=13)

    def dyn(P):
        hose.fit()
    ch.dyn = dyn
    ch.fxp = {"fx1": (bn, (0.04, ym - 0.1, zt + 0.06)), "fx2": (bn, (sx_, bc.y, bc.z + 0.03)), "fx3": (bn, (0.2, ym - 0.1, zt - 0.02))}


_RIGS2.update({"stoker": _gear_stoker, "crane": _gear_hook, "horns": _gear_horn})
_HE = ("torso/torso-scale-horiz-incr.target.gz", "torso/torso-scale-depth-incr.target.gz", "torso/torso-vshape-incr.target.gz", "stomach/stomach-pregnant-incr.target.gz")
SPECS["boss_stoker"] = {"zombie": 1.0, "gender": 1, "muscle": 0.95, "weight": 0.9, "height": 1.0, "age": 0.55, "skin": (0.30, 0.20, 0.16), "rot": 0.75, "shirt": ("rough_linen", (0.20, 0.17, 0.14)), "sleeve": "roll", "tuck": True,
                        "pants": ("hessian_230", (0.10, 0.095, 0.10)), "boots": (0.05, 0.038, 0.03), "boot_top": 0.2, "gloves": (0.13, 0.08, 0.045), "hat": ("cap", "poly_wool_herringbone", (0.10, 0.09, 0.085)), "beard": (0.03, 0.027, 0.025), "grey": 0.15,
                        "tear": 0.4, "cloth_blood": 0.9, "soot": 1.3, "splats": 5, "wounds": 9, "blood": 0.8, "tilt": 4, "seed": 611, "gore": ("neckhole",), "mouthblood": 1.4, "gait2": "haul", "rig": "stoker",
                        "extra": [(_HE[0], 1.4), (_HE[1], 0.7), (_HE[2], 0.7), (_HE[3], 0.8)], "scale": 1.8}
SPECS["boss_hook"] = {"zombie": 1.0, "gender": 1, "muscle": 1.0, "weight": 0.72, "height": 1.0, "skin": (0.42, 0.40, 0.35), "rot": 0.85, "pants": ("denim_fabric", (0.085, 0.115, 0.19)), "boots": (0.10, 0.075, 0.05), "boot_top": 0.2,
                      "tear": 0.4, "cloth_blood": 1.6, "soot": 0.6, "splats": 9, "wounds": 13, "blood": 1.1, "tilt": 3, "seed": 623, "gore": ("ribs",), "mouthblood": 1.8, "gait2": "stomp", "rig": "crane",
                      "extra": [(_HE[0], 1.9), (_HE[1], 0.6), (_HE[2], 1.5)], "scale": 1.84}
SPECS["boss_horn"] = {"zombie": 1.0, "gender": 0, "muscle": 0.35, "weight": 0.16, "height": 0.95, "age": 0.45, "skin": (0.52, 0.52, 0.48), "rot": 0.7, "shirt": ("poly_wool_herringbone", (0.055, 0.075, 0.16)), "sleeve": "long", "jacket": True,
                      "skirt": ("poly_wool_herringbone", (0.055, 0.075, 0.16)), "skirt_z": 0.50, "skirt_loose": 0.02, "pants": ("stretch_poplin", (0.055, 0.05, 0.055)), "boots": (0.03, 0.026, 0.026), "boot_top": 0.13,
                      "hat_z": 9.0, "hair": ((0.03, 0.026, 0.024), "long"), "hairlen": 0.40, "scarf": ("stretch_poplin", (0.55, 0.50, 0.40)), "tear": 0.36, "cloth_blood": 1.4, "soot": 0.4, "splats": 8, "wounds": 6, "blood": 0.9, "tilt": -6, "seed": 637,
                      "gore": ("jaw",), "mouthblood": 2.0, "gait2": "stalk", "rig": "horns",
                      "extra": [("torso/torso-scale-horiz-decr.target.gz", 0.7), ("torso/torso-scale-depth-decr.target.gz", 0.4), ("hip/hip-scale-horiz-decr.target.gz", 1.0)], "scale": 1.98}
FRAME_MUL["boss_stoker"] = 2.5
FRAME_MUL["boss_hook"] = 2.35
FRAME_MUL["boss_horn"] = 2.75
GAITS["haul"] = dict(L=0.46, st=0.64, lift=0.09, drag=0.0, lean=15, sway=9, bob=0.045, arms="wide", twist=9, head=(-2, 0, 0), curl=48, wide=0.08, knee=0.06)
GAITS["stalk"] = dict(L=0.66, st=0.6, lift=0.11, drag=0.15, lean=15, sway=8, bob=0.045, arms="hang", twist=9, head=(6, 12, -10), curl=40, jerk=0.3)


# ---------------------------------------------------------------- fazladan ölçü noktaları
PT_NAMES = PT_NAMES + ["fx1", "fx2", "fx3"]
_bake0 = bake


def bake(ch, P, root=Matrix(), ground=True, gl=0.0):
    B = _bake0(ch, P, root, ground, gl)
    if hasattr(ch, "fxp"):
        dz = B.pts["neck"].z - (ch.h.arm.matrix_world @ ch.rig.H["neck_01"]).z
        for n_, (b, p) in ch.fxp.items():
            B.pts[n_] = _bone_pt(ch, b, p) + Vector((0, 0, dz))
    return B


# ---------------------------------------------------------------- devlere özgü klipler
_zc0 = zombie_clips


def zombie_clips(ch):
    out = _zc0(ch); n_ = ch.name
    if n_ not in ("boss_stoker", "boss_hook", "boss_horn"):
        return out
    g = dict(GAITS[ch.s["gait2"]]); sd = ch.s["seed"]; D3 = [140, 180, 220]; N = lambda lst, **kw: dict(poses=[(p,) for p in lst], **kw)
    for q in ("stumble", "crawl", "burn", "blast_b", "blast_f", "die_back", "die_spin"):      # devlerde kullanılmaz
        out.pop(q, None)
    st = dict(z_walk(g, 0.25, sd, ch.s["tilt"] * 0.8)); st.update({"fl.y": -0.14, "fr.y": 0.2, "fl.z": 0, "fr.z": 0, "fl.p": 0, "fr.p": 8, "pel.dz": -0.06 - g.get("knee", 0.0), "pel.dx": 0, "pel.z": 0})
    base = {k: (0.0 if k.startswith(("upperarm", "lowerarm", "hand")) else v) for k, v in st.items()}
    P = lambda **kw: add_pose(base, {k.replace("__", "."): v for k, v in kw.items()})
    if n_ == "boss_stoker":
        # köz savurma: kapak açılır, kürek iki elle sol yandan ocağa dalar, közle çıkar, yandan öne savrulur
        def sh(pr, tip, sg=-0.24, span=0.40, **kw):
            d_ = (Vector(tip) - Vector(pr)).normalized(); l_ = Vector(pr) + d_ * span
            q = P(**kw); q.update({"rh.free": 1.0, "rh.ik": 1.0, "rh.x": pr[0], "rh.y": pr[1], "rh.z": pr[2], "lh.free": 1.0, "lh.ik": 1.0, "lh.x": l_.x, "lh.y": l_.y, "lh.z": l_.z,
                                   "_sw": 1.0, "_sd.x": d_.x, "_sd.y": d_.y, "_sd.z": d_.z, "_sg": sg, "curl": 70})
            return q
        rest = P(upperarm_l__x=-8, upperarm_l__y=-20, lowerarm_l__x=-12, upperarm_r__x=-14, upperarm_r__y=18, lowerarm_r__x=-20)
        r0 = sh((-0.12, -0.36, 0.98), (0.10, -0.9, 1.25)); r0.update({"rh.ik": 0.0, "lh.ik": 0.0, "_sw": 0.0, "_sg": 0.0}); r0.update({k_: v_ for k_, v_ in rest.items()})
        kf = [(0, r0),
              (0.17, sh((0.13, -0.42, 1.10), (0.42, 0.28, 1.22), spine_01__z=8, spine_02__z=8, spine_03__z=20, head__z=26, spine_02__x=4)),
              (0.31, sh((0.17, -0.32, 1.12), (0.31, 0.44, 1.30), spine_01__z=8, spine_02__z=8, spine_03__z=24, head__z=30, spine_02__x=8, pel__dz=-0.03)),
              (0.44, sh((0.15, -0.44, 1.12), (0.46, 0.26, 1.38), spine_01__z=8, spine_02__z=10, spine_03__z=22, head__z=18, spine_02__x=2)),
              (0.57, sh((0.10, -0.40, 0.98), (0.62, 0.22, 1.14), spine_01__z=14, spine_02__z=14, spine_03__z=24, head__z=-14, spine_02__x=6, pel__dz=-0.05, pel__dy=0.04)),
              (0.65, sh((0.05, -0.46, 1.06), (0.78, -0.50, 1.28), spine_01__z=6, spine_02__z=6, spine_03__z=8, head__z=-8, pel__dy=-0.02)),
              (0.73, sh((-0.04, -0.48, 1.2), (0.26, -1.2, 1.66), spine_01__z=-4, spine_02__z=-6, spine_03__z=-8, head__z=0, spine_02__x=-4, pel__dy=-0.06)),
              (0.84, sh((-0.10, -0.40, 1.34), (-0.12, -0.95, 2.05), spine_01__z=-8, spine_02__z=-8, spine_03__z=-12, spine_02__x=-6, pel__dy=-0.05)),
              (1.0, r0)]
        ps = []
        for i in range(12):
            t = i / 11.0; q = keys(kf, t); q["_door"] = 118 * ss(t, 0.02, 0.15) * (1 - ss(t, 0.88, 1.0)); q["_coal"] = 1.0 if 0.33 < t < 0.70 else 0.0; ps.append(q)
        out["throw"] = N(ps, dirs=D3)
    elif n_ == "boss_hook":
        rest = P(upperarm_l__x=-18, upperarm_l__y=-14, lowerarm_l__x=-10, upperarm_r__x=6, upperarm_r__y=18, lowerarm_r__x=-20)
        ps = []
        for i in range(12):                 # başının üstünde iki tur çevirir, öne fırlatır
            t = i / 11.0
            if t < 0.72:
                e = ss(t, 0, 0.2); a = 2 * math.pi * 2 * (t / 0.72)
                q = lerp_pose(rest, P(spine_02__x=-8, spine_03__x=-6, spine_02__z=9 * math.cos(a), spine_03__z=9 * math.sin(a), head__x=-4, upperarm_l__x=-152 + 9 * math.cos(a), upperarm_l__y=-6 + 9 * math.sin(a), lowerarm_l__x=-20, upperarm_r__x=-26, upperarm_r__y=36, lowerarm_r__x=-40), e)
                q["_hang"] = 80 * e; q["_hyaw"] = -math.degrees(a); q["_hook"] = 1.0; q["_clen"] = 0.42 * e
            else:
                q = keys([(0.70, P(spine_02__x=-14, spine_03__x=-10, spine_03__z=-14, upperarm_l__x=-168, upperarm_l__y=-12, lowerarm_l__x=-40, upperarm_r__x=-30, upperarm_r__y=30, lowerarm_r__x=-40)),
                          (0.84, P(spine_01__x=10, spine_02__x=14, spine_03__x=12, spine_03__z=16, pel__dy=-0.06, head__x=-14, upperarm_l__x=-92, upperarm_l__z=-8, lowerarm_l__x=-4, upperarm_r__x=14, upperarm_r__y=24, lowerarm_r__x=-26)),
                          (1.0, P(spine_01__x=6, spine_02__x=8, spine_03__x=8, spine_03__z=8, pel__dy=-0.03, head__x=-10, upperarm_l__x=-80, upperarm_l__z=8, lowerarm_l__x=-8, upperarm_r__x=-60, upperarm_r__z=-22, lowerarm_r__x=-30))], t)
                q["_hook"] = 0.0
            ps.append(q)
        out["cast"] = N(ps, dirs=D3, cell=1.3)
        ps = []
        for i in range(8):                  # zincire asılır: iki elle geriye yaslanıp ağır ağır çeker
            a = 2 * math.pi * i / 8; h = 0.5 - 0.5 * math.cos(a)
            q = P(spine_01__x=-6 - 8 * h, spine_02__x=-4 - 10 * h, spine_03__x=2 - 8 * h, pel__dy=0.05 + 0.10 * h, pel__dz=-0.07 - 0.03 * h, head__x=10 + 8 * h, head__z=5 * math.sin(a), upperarm_l__x=-70 + 26 * h, upperarm_l__z=12, lowerarm_l__x=-16 - 44 * h, upperarm_r__x=-62 + 22 * h, upperarm_r__z=-24, lowerarm_r__x=-28 - 42 * h, spine_03__z=7 * math.sin(a))
            q["fl.y"] = -0.34; q["fr.y"] = 0.22; q["fr.p"] = 0.0; q["curl"] = 70; q["_hook"] = 0.0; ps.append(q)
        out["pull"] = N(ps, dirs=D3, loop=True)
    else:
        rest = P(upperarm_l__x=-22, upperarm_l__y=-10, lowerarm_l__x=-34, upperarm_r__x=2, upperarm_r__y=10, lowerarm_r__x=-16)
        arch = P(spine_01__x=-10, spine_02__x=-14, spine_03__x=-14, neck_01__x=-14, head__x=-20, pel__dy=0.05, upperarm_l__x=-66, upperarm_l__y=-20, lowerarm_l__x=-78, upperarm_r__x=-20, upperarm_r__y=44, lowerarm_r__x=-46)
        thr = P(spine_01__x=12, spine_02__x=16, spine_03__x=10, neck_01__x=-10, head__x=-26, pel__dy=-0.05, pel__dz=-0.05, upperarm_l__x=-58, upperarm_l__y=-8, lowerarm_l__x=-98, upperarm_r__x=48, upperarm_r__y=40, lowerarm_r__x=-22)
        ps = []
        for i in range(12):
            t = i / 11.0; q = keys([(0, rest), (0.2, arch), (0.34, thr), (0.82, add_pose(thr, {"spine_02.x": 4, "pel.dz": -0.02})), (1.0, rest)], t)
            if 0.3 < t < 0.85:              # titreyerek haykırır
                s_ = 1 if i % 2 else -1; q = add_pose(q, {"head.y": 9 * s_, "spine_03.z": 6 * s_, "head.x": -4 * s_, "upperarm_r.y": 7 * s_, "spine_02.y": 4 * s_})
            ps.append(q)
        out["scream"] = N(ps, dirs=D3)
    return out
