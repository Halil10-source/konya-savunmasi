"""Otomatik silah yuvaları: iki kişilik ağır makineli tüfek (diz çökmüş nişancı, şeridi besleyen yardımcı), otomatik
bomba atar (yere oturmuş nişancı) ve havan (82 mm, yanında diz çökmüş doldurucu). build_humans.py --turrets ile, onun ad
alanında çalışır (Char2, malzemeler, kamera). --only mg: yalnız o silah. --cells 0:1,3:0 yalnız o yön:kare hücreleri.

Çıktı: <out>/turret_<silah>.png — satır = yön (16; 0 = doğu, saat yönünde 22.5°), sütun = kare:
  mg   0 nişan  1 ateş (mekanizma geride)  2 ateş (şerit ilerlemiş)  3 göz namluda değil, meydana bakıyor
       4 doldurma: kapak açık, yardımcı yeni kutuyu getiriyor  5 doldurma: şerit yatakta, nişancı kurma kolunu çekiyor
  agl  0 nişan  1 ateş  2 ateş  3 bakınma
  mortar 0 hazır  1 ateş  2 bombayı namluya bırakma
Oyunun atlasını tools/pack_turrets.py dizer.
"""

ND = 16


def steel_mat(name, base=(0.035, 0.036, 0.038), wear=0.5):
    """Fosfatlı çelik: koyu, yağlı; kenarlarda ve tutamaklarda aşınmış parlak metal."""
    m, nb, b = new_mat(name)
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    n1 = nb.noise(v, 45.0, 6.0)
    col = nb.mix(nb.math("MULTIPLY", n1, 0.5), base, tuple(c * 0.55 for c in base))
    geo = nb.node("ShaderNodeNewGeometry")
    edge = nb.math("MULTIPLY", nb.math("SUBTRACT", geo.outputs["Pointiness"], 0.5, clamp=True), 6.0 * wear, clamp=True)
    col = nb.mix(edge, col, (0.32, 0.31, 0.3))
    rust = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 9.0, 5.0), 0.62, clamp=True), 3.0, clamp=True)
    col = nb.mix(rust, col, (0.16, 0.07, 0.03))
    nb.link(col, b.inputs["Base Color"])
    nb.link(nb.math("ADD", nb.math("MULTIPLY", edge, -0.2), nb.math("MULTIPLY_ADD", n1, 0.2, 0.38)), b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.85
    bump = nb.node("ShaderNodeBump", i_Strength=0.15, i_Distance=0.002)
    nb.link(nb.noise(v, 160.0, 3.0), bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def paint_mat(name, base, chip=0.5):
    """Haki boya: soluk, tozlu; köşelerde ve rastgele lekelerde dökülmüş, altından çelik görünür."""
    m, nb, b = new_mat(name)
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    n1 = nb.noise(v, 18.0, 6.0)
    col = nb.mix(nb.math("MULTIPLY", n1, 0.4), base, tuple(c * 0.7 for c in base))
    dust = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 6.0, 4.0), 0.45, clamp=True), 1.5, clamp=True)
    col = nb.mix(dust, col, (0.33, 0.3, 0.24))
    geo = nb.node("ShaderNodeNewGeometry")
    edge = nb.math("SUBTRACT", geo.outputs["Pointiness"], 0.52, clamp=True)
    chipn = nb.noise(v, 30.0, 5.0)
    cm = nb.math("GREATER_THAN", nb.math("ADD", nb.math("MULTIPLY", edge, 4.0 * chip), nb.math("MULTIPLY", chipn, 0.6)), 0.75)
    col = nb.mix(cm, col, (0.07, 0.065, 0.06))
    nb.link(col, b.inputs["Base Color"])
    nb.link(nb.math("ADD", nb.math("MULTIPLY", cm, -0.3), 0.7), b.inputs["Roughness"])
    nb.link(nb.math("MULTIPLY", cm, 0.8), b.inputs["Metallic"])
    bump = nb.node("ShaderNodeBump", i_Strength=0.2, i_Distance=0.002)
    nb.link(nb.math("ADD", chipn, nb.math("MULTIPLY", cm, -0.5)), bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


TM = {}


def tmats():
    if not TM:
        TM["steel"] = steel_mat("t_steel")
        TM["dark"] = steel_mat("t_dark", (0.02, 0.02, 0.022), 0.3)
        TM["olive"] = paint_mat("t_olive", (0.13, 0.15, 0.08))
        TM["green"] = paint_mat("t_green", (0.1, 0.13, 0.08), 0.7)
        TM["brass"] = plain_mat("t_brass", (0.55, 0.38, 0.12), 0.3, 1.0, nz=0.3, scale=40, bumpv=0.02)
        TM["wood"] = plain_mat("t_wood", (0.2, 0.09, 0.035), 0.5, nz=0.5, scale=25, bumpv=0.1, coat=0.2)
        TM["rubber"] = plain_mat("t_rubber", (0.02, 0.02, 0.02), 0.8, nz=0.2)
        TM["glass"] = plain_mat("t_glass", (0.05, 0.08, 0.1), 0.05, 0.3, nz=0.0, bumpv=0)
        TM["copper"] = plain_mat("t_copper", (0.42, 0.17, 0.07), 0.35, 1.0, nz=0.3, scale=40, bumpv=0.02)
        TM["stencil"] = paint_mat("t_stencil", (0.42, 0.33, 0.08), 0.8)
        TM["wood2"] = plain_mat("t_wood2", (0.16, 0.13, 0.07), 0.8, nz=0.6, scale=12, bumpv=0.3)
        TM["heat"] = heat_mat()
        TM["rag"] = cloth2("t_rag", "hessian_230", (0.33, 0.28, 0.2), 0.12, 0.9, soot=0.5)
        TM["shield"] = iron_mat("t_shield", (0.2, 0.2, 0.19), 0.75, (0.16, 0.19, 0.13), 0.5, 0.5, 0.6, 0.0)
    return TM


def _ob(me_name, mat, parent, bevel=0.0, smooth=False):
    ob = bpy.context.object
    ob.name = me_name
    if bevel:
        md = ob.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    ob.data.materials.append(mat)
    ob.parent = parent
    me = ob.data                      # iron_mat / cloth2 dokuyu "rest" koordinatından okur
    a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    off = Vector(((zlib.crc32(me_name.encode()) & 255) / 97.0, 0, 0)) + ob.location
    a.data.foreach_set("vector", [c for v in me.vertices for c in (v.co + off)])
    return ob


def box(name, size, loc, mat, parent, bevel=0.004, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object; ob.scale = size
    bpy.ops.object.transform_apply(scale=True, location=False, rotation=False)
    return _ob(name, mat, parent, bevel)


def tube(name, r, length, loc, mat, parent, axis="Y", verts=20, r2=None):
    """Eksen boyunca silindir (merkez loc)."""
    rot = {"Y": (math.pi / 2, 0, 0), "X": (0, math.pi / 2, 0), "Z": (0, 0, 0)}[axis]
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=length, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=length, location=loc, rotation=rot)
    return _ob(name, mat, parent, smooth=True)


def strut(name, a, b, r, mat, parent, verts=10):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(a + b) / 2)
    ob = bpy.context.object
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return _ob(name, mat, parent, smooth=True)


def tripod(parent, h, spread, mat, feet=True):
    """Merkez dikme + üç bacak (ikisi önde yanlara, biri arkada), uçlarda toprak tırnakları."""
    tube("column", 0.035, h - 0.05, (0, 0, (h - 0.05) / 2), mat, parent, "Z", 14)
    tube("collar", 0.05, 0.06, (0, 0, h - 0.12), mat, parent, "Z", 16)
    for ang in (math.radians(-40), math.radians(40), math.radians(180)):
        # yerel: -Y ileri
        dx, dy = math.sin(ang) * spread, -math.cos(ang) * spread
        strut("leg", (0, 0, h - 0.14), (dx, dy, 0.02), 0.019, mat, parent)
        if feet:
            box("spade", (0.08, 0.025, 0.08), (dx, dy, 0.03), mat, parent, 0.004, rot=(0, 0, -ang))
        strut("brace", (dx * 0.45, dy * 0.45, (h - 0.14) * 0.55), (0, 0, (h - 0.14) * 0.6), 0.01, mat, parent)


def empty(name, parent, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.parent = parent; o.location = loc
    return o


def heat_mat():
    """Çok ateş etmiş namlu ucu: mavi, mor, saman sarısı tavlanma halkaları, isli ağız (yerel -Y boyunca)."""
    m, nb, b = new_mat("t_heat")
    tc = nb.node("ShaderNodeTexCoord"); v = tc.outputs["Object"]
    n = nb.noise(v, 14.0, 4.0)
    col = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", n, 0.35, clamp=True), 2.6, clamp=True), (0.05, 0.05, 0.07), (0.15, 0.105, 0.07))
    col = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(v, 31.0, 3.0), 0.5, clamp=True), 3.0, clamp=True), col, (0.055, 0.06, 0.13))
    nb.link(col, b.inputs["Base Color"]); b.inputs["Metallic"].default_value = 0.9; b.inputs["Roughness"].default_value = 0.34
    return m


def ragwrap(name, r, y0, y1, z, parent, mat, seed=3):
    """Namluya ya da kabzaya dolanmış bez: üst üste sarım, düzensiz kenar, sarkan uç."""
    rs = random.Random(seed)
    pts = []
    n = int(abs(y1 - y0) / 0.022)
    for i in range(n * 10 + 1):
        t = i / (n * 10); a = t * n * 2 * math.pi
        rr = r * (1 + 0.12 * rs.random())
        pts.append(Vector((math.cos(a) * rr, y0 + (y1 - y0) * t + 0.004 * math.sin(a * 3), z + math.sin(a) * rr)))
    pts += [pts[-1] + Vector((0.01, 0.0, -0.035)), pts[-1] + Vector((0.004, 0.012, -0.095))]
    ob = tube_mesh(name, pts, 0.013, mat, 6, True, 0.15, seed)
    ob.parent = parent
    return ob


def rnd_round(parent, loc, rot, link=True, spent=False):
    """Tek fişek (12,7'lik) ve çelik baklası; spent: boş kovan."""
    M_ = tmats()
    g = empty("rnd", parent, loc); g.rotation_euler = rot
    tube("case", 0.0135, 0.1, (0, 0, 0), M_["brass"], g, "Y", 8, r2=None)
    if not spent:
        tube("neck", 0.0125, 0.022, (0, -0.06, 0), M_["brass"], g, "Y", 8, r2=0.0085)
        tube("tip", 0.0085, 0.05, (0, -0.095, 0), M_["copper"], g, "Y", 8, r2=0.002)
    if link:
        tube("link", 0.0165, 0.034, (0, 0.012, 0), M_["dark"], g, "Y", 8)
    return g


def belt(parent, pts, step=0.034, phase=0.0, name="belt"):
    """Noktalardan geçen eğri boyunca fişek şeridi; phase: kaç bakla ilerlemiş."""
    P_ = [Vector(p) for p in pts]
    seg = [(P_[i + 1] - P_[i]).length for i in range(len(P_) - 1)]
    L_ = sum(seg); d = (phase % 1.0) * step
    while d < L_:
        q = d; i = 0
        while i < len(seg) - 1 and q > seg[i]:
            q -= seg[i]; i += 1
        t = q / max(1e-6, seg[i]); p = P_[i].lerp(P_[i + 1], t); v = (P_[i + 1] - P_[i]).normalized()
        rnd_round(parent, p, (0, math.atan2(v.x, v.z) - math.pi / 2, 0))
        d += step


def ammo_can(name, parent, loc, rot=0.0, lid=0.0, full=True):
    """Sac cephane kutusu: kaburgalı yan yüzler, katlanır kulp, mandal, soluk sarı şablon bant. lid: kapağın açıklığı (derece)."""
    M_ = tmats()
    g = empty(name, parent, loc); g.rotation_euler = (0, 0, rot)
    box("can", (0.15, 0.31, 0.2), (0, 0, 0.1), M_["green"], g, 0.01)
    for zz in (0.05, 0.15):
        box("rib", (0.158, 0.3, 0.014), (0, 0, zz), M_["green"], g, 0.004)
    box("band", (0.1525, 0.09, 0.05), (0, -0.05, 0.1), M_["stencil"], g, 0.002)
    if lid > 5:
        box("mouth", (0.13, 0.29, 0.004), (0, 0, 0.2005), M_["rubber"], g, 0.001)
        if full:
            for k in range(6):
                rnd_round(g, (-0.05 + 0.02 * k, 0.0, 0.198), (0, 0, 0.02 * (k % 3 - 1)))
    h = empty("lidp", g, (0.075, 0, 0.205)); h.rotation_euler = (0, math.radians(lid), 0)
    box("lid", (0.16, 0.32, 0.018), (-0.075, 0, 0.0), M_["green"], h, 0.005)
    for sy in (-1, 1):
        strut("handle", (-0.075, sy * 0.055, 0.01), (-0.075, sy * 0.045, 0.045), 0.006, M_["steel"], h)
    strut("handle", (-0.075, -0.047, 0.045), (-0.075, 0.047, 0.045), 0.008, M_["steel"], h)
    box("latch", (0.012, 0.04, 0.06), (-0.082, 0, 0.17), M_["steel"], g, 0.003)
    return g


def hmg_tripod(root, H):
    """Ağır sehpa: iç içe geçen boru bacaklar, kelepçeler, toprağa saplanmış mahmuzlar, çevirme yayı ve yükseliş mili."""
    M_ = tmats()
    ol, st = M_["olive"], M_["steel"]
    tube("column", 0.042, 0.3, (0, 0, H - 0.2), ol, root, "Z", 18)
    tube("collar", 0.06, 0.05, (0, 0, H - 0.07), st, root, "Z", 20)
    tube("collar2", 0.062, 0.035, (0, 0, H - 0.3), st, root, "Z", 20)
    for ang, sp in ((math.radians(-42), 0.8), (math.radians(42), 0.8), (math.radians(180), 0.86)):
        d = Vector((math.sin(ang), -math.cos(ang), 0))
        top = d * 0.045 + Vector((0, 0, H - 0.2)); foot = d * sp + Vector((0, 0, 0.03)); mid = top.lerp(foot, 0.58)
        strut("leg_o", top, mid, 0.027, ol, root, 14)
        strut("leg_i", mid, foot, 0.019, st, root, 12)
        strut("clamp", top.lerp(foot, 0.545), top.lerp(foot, 0.605), 0.036, M_["dark"], root, 14)
        wing = top.lerp(foot, 0.575); side = Vector((d.y, -d.x, 0))
        strut("wing", wing + side * 0.03, wing + side * 0.075, 0.008, st, root)
        box("spade", (0.12, 0.022, 0.09), foot, ol, root, 0.004, rot=(math.radians(18), 0, ang))
        strut("brace", top.lerp(foot, 0.4), Vector((0, 0, H - 0.32)), 0.012, st, root)
    # çevirme yayı (arkada) ve üstündeki derece çentikleri
    pr = None
    for k in range(13):
        a = math.radians(-60 + 10 * k)
        q = Vector((math.sin(a) * 0.27, math.cos(a) * 0.27, H - 0.13))
        if pr is not None:
            strut("arc", pr, q, 0.011, st, root, 8)
        pr = q
    strut("elev", (0, 0.2, H - 0.13), (0, 0.24, H + 0.05), 0.016, st, root)
    tube("elev_wheel", 0.05, 0.014, (0, 0.215, H - 0.1), M_["dark"], root, "Z", 18)


def build_hmg(root):
    """Ağır makineli, yerel -Y'ye bakar; pivot sehpanın başı. Dönen parçalar gun, geri tepen parçalar rec altında."""
    M_ = tmats()
    H = 0.8
    hmg_tripod(root, H)
    gun = empty("gun", root, (0, 0, H))
    ol, st, dk = M_["olive"], M_["steel"], M_["dark"]
    # beşik: çatal, muylu, cıvatalar, tepme yayları
    box("cradle", (0.13, 0.44, 0.035), (0, 0.02, 0.0), ol, gun, 0.006)
    for sx in (-1, 1):
        box("yoke", (0.022, 0.15, 0.15), (sx * 0.085, -0.02, 0.06), ol, gun, 0.006)
        box("rail", (0.02, 0.5, 0.03), (sx * 0.075, 0.02, 0.045), st, gun, 0.004)
        tube("spring", 0.018, 0.26, (sx * 0.062, -0.24, 0.03), dk, gun, "Y", 14)
        for k in range(8):
            tube("coil", 0.022, 0.008, (sx * 0.062, -0.14 - k * 0.028, 0.03), st, gun, "Y", 14)
        for yy, zz in ((-0.07, 0.1), (0.03, 0.1), (-0.02, 0.02)):
            tube("bolt", 0.011, 0.012, (sx * 0.1, yy, zz), st, gun, "X", 8)
    tube("trunnion", 0.024, 0.23, (0, -0.02, 0.075), st, gun, "X", 14)
    rec = empty("recoil", gun)
    # gövde: perçinli yan levhalar, kovan atma ağzı, besleme yatağı
    box("receiver", (0.105, 0.6, 0.15), (0, 0.1, 0.13), st, rec, 0.008)
    for sx in (-1, 1):
        box("plate", (0.008, 0.5, 0.1), (sx * 0.056, 0.12, 0.12), dk, rec, 0.003)
        for k in range(6):
            tube("rivet", 0.0085, 0.006, (sx * 0.061, -0.1 + k * 0.085, 0.165), st, rec, "X", 8)
            tube("rivet", 0.0085, 0.006, (sx * 0.061, -0.1 + k * 0.085, 0.08), st, rec, "X", 8)
    box("eject", (0.05, 0.12, 0.05), (-0.03, -0.02, 0.045), M_["rubber"], rec, 0.004)
    box("chute", (0.09, 0.13, 0.06), (-0.085, -0.02, 0.05), dk, rec, 0.005, rot=(0, math.radians(38), 0))
    box("feedtray", (0.25, 0.13, 0.018), (0.03, -0.06, 0.2), st, rec, 0.004)
    for sy in (-1, 1):
        box("feedlip", (0.12, 0.012, 0.035), (0.1, -0.06 + sy * 0.066, 0.21), st, rec, 0.003)
    box("trayhole", (0.085, 0.1, 0.004), (0, -0.06, 0.211), M_["rubber"], rec, 0.001)
    cov = empty("cover", rec, (0, 0.1, 0.215))          # üst kapak menteşesi arkada
    box("cover", (0.118, 0.3, 0.045), (0, -0.14, 0.025), st, cov, 0.01)
    box("coverrib", (0.03, 0.26, 0.012), (0, -0.14, 0.052), dk, cov, 0.004)
    box("coverlatch", (0.05, 0.03, 0.03), (0, -0.295, 0.02), dk, cov, 0.004)
    tube("hinge", 0.014, 0.135, (0, 0.1, 0.215), st, rec, "X", 10)
    # kurma kolu (sağda, yarıkta), arka levha, kürek kabzalar, kelebek tetik
    box("slot", (0.004, 0.3, 0.02), (-0.062, 0.16, 0.135), M_["rubber"], rec, 0.001)
    ch_ = empty("charge", rec, (-0.062, 0.02, 0.135))
    strut("chandle", (0, 0, 0), (-0.055, 0, 0.0), 0.011, st, ch_)
    tube("cknob", 0.018, 0.045, (-0.065, 0, 0), M_["wood"], ch_, "Y", 12)
    box("backplate", (0.125, 0.035, 0.18), (0, 0.415, 0.125), dk, rec, 0.008)
    tube("buffer", 0.034, 0.05, (0, 0.45, 0.15), st, rec, "Y", 16)
    for sx in (-1, 1):
        for zz in (0.05, 0.18):
            strut("arm", (sx * 0.05, 0.42, zz), (sx * 0.085, 0.53, zz), 0.011, st, rec)
        tube("grip", 0.02, 0.13, (sx * 0.085, 0.535, 0.115), M_["wood"], rec, "Z", 14)
        tube("gripcap", 0.021, 0.012, (sx * 0.085, 0.535, 0.185), st, rec, "Z", 14)
    box("trigger", (0.09, 0.012, 0.035), (0, 0.475, 0.115), st, rec, 0.003)
    # nişangâh: yükseltilmiş arka gez ve halka arpacık
    box("rear_base", (0.05, 0.06, 0.03), (0, 0.27, 0.225), dk, rec, 0.004)
    for sx in (-1, 1):
        box("rear_leaf", (0.007, 0.012, 0.11), (sx * 0.02, 0.27, 0.285), dk, rec, 0.002)
    box("rear_bar", (0.05, 0.014, 0.014), (0, 0.27, 0.3), dk, rec, 0.002)
    # namlu: içte namlu, üstünde delikli ısı kılıfı (halkalar ve çıtalar), tavlanmış uç, yarıklı ağız freni
    tube("barrel", 0.021, 1.1, (0, -0.74, 0.13), st, rec, "Y", 16)
    tube("bar_root", 0.05, 0.09, (0, -0.24, 0.13), dk, rec, "Y", 20)
    for k in range(9):
        tube("ring", 0.047, 0.018, (0, -0.31 - k * 0.062, 0.13), dk, rec, "Y", 20)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        box("slat", (0.021, 0.54, 0.006), (math.cos(a) * 0.045, -0.56, 0.13 + math.sin(a) * 0.045), dk, rec, 0.002, rot=(0, math.pi / 2 - a, 0))
    tube("hot", 0.0225, 0.3, (0, -1.0, 0.13), M_["heat"], rec, "Y", 16)
    tube("brake", 0.034, 0.05, (0, -1.24, 0.13), dk, rec, "Y", 18, r2=0.046)
    for k in range(4):
        tube("brk", 0.047 if k % 2 == 0 else 0.03, 0.022, (0, -1.27 - k * 0.022, 0.13), dk if k % 2 == 0 else st, rec, "Y", 18)
    tube("gas", 0.015, 0.52, (0, -0.52, 0.066), st, rec, "Y", 12)
    box("gas_block", (0.045, 0.055, 0.1), (0, -0.8, 0.1), dk, rec, 0.006)
    box("fs_base", (0.03, 0.05, 0.03), (0, -0.87, 0.165), dk, rec, 0.004)
    strut("fs_post", (0, -0.87, 0.17), (0, -0.87, 0.235), 0.006, dk, rec)
    for k in range(10):
        a0, a1 = k * math.pi / 5, (k + 1) * math.pi / 5
        strut("fs_ring", (math.cos(a0) * 0.032, -0.87, 0.255 + math.sin(a0) * 0.032), (math.cos(a1) * 0.032, -0.87, 0.255 + math.sin(a1) * 0.032), 0.0055, dk, rec, 6)
    strut("carry_a", (0.02, -0.27, 0.16), (0.05, -0.27, 0.245), 0.009, st, rec)
    tube("carry", 0.016, 0.15, (0.052, -0.33, 0.25), M_["wood"], rec, "Y", 12)
    ragwrap("rag", 0.054, -0.36, -0.5, 0.13, rec, M_["rag"], 5)
    # kalkan: vagon kapısından kesilmiş iki sac, kaynak dikişi, cıvatalar, namlu yarığı
    sh = empty("shield", gun, (0, -0.21, 0.0))
    for sx in (-1, 1):
        box("sh_plate", (0.3, 0.014, 0.4), (sx * 0.205, 0.035, 0.06), M_["shield"], sh, 0.004, rot=(math.radians(-9), 0, math.radians(sx * 17)))
        box("sh_edge", (0.31, 0.022, 0.022), (sx * 0.205, 0.06, 0.255), st, sh, 0.004, rot=(math.radians(-9), 0, math.radians(sx * 17)))
        for zz in (-0.09, 0.03, 0.17):
            tube("sh_bolt", 0.013, 0.03, (sx * 0.085, 0.004, zz), st, sh, "Y", 8)
            tube("sh_bolt", 0.013, 0.03, (sx * 0.32, 0.07, zz), st, sh, "Y", 8)
        strut("sh_stay", (sx * 0.12, 0.03, -0.02), (sx * 0.08, 0.22, 0.02), 0.011, st, sh)
    box("sh_low", (0.17, 0.014, 0.12), (0, 0.0, -0.08), M_["shield"], sh, 0.004)
    # sol yanda kutu yatağı ve kutu
    box("canrack", (0.17, 0.33, 0.014), (0.21, -0.06, -0.115), ol, gun, 0.004)
    strut("canarm", (0.09, -0.06, 0.0), (0.2, -0.06, -0.11), 0.014, ol, gun)
    for sy in (-1, 1):
        box("canlip", (0.17, 0.012, 0.05), (0.21, -0.06 + sy * 0.165, -0.095), ol, gun, 0.003)
    # boş baklalar sağdan sarkar
    for k in range(9):
        tube("elink", 0.0165, 0.03, (-0.075 - 0.02 * min(k, 3) - 0.004 * k, -0.06 + 0.005 * math.sin(k), 0.2 - max(0, k - 1) * 0.031), dk, rec, "Y", 8)
    feed = [(0.215, -0.06, 0.07), (0.225, -0.06, 0.14), (0.205, -0.06, 0.21), (0.16, -0.06, 0.245), (0.1, -0.06, 0.24), (0.03, -0.06, 0.225)]
    grips = (Vector((-0.085, 0.535, H + 0.115)), Vector((0.085, 0.535, H + 0.115)))
    return gun, rec, grips, {"cover": cov, "charge": ch_, "feed": feed}


def nest_floor(kind, root):
    """Yuvanın dibindeki eşya: silahla dönmez. Boş kovan ve bakla yığını, yedek kutular, yedek namlu, bidon."""
    M_ = tmats()
    g = bpy.data.objects.new("floor", None); sc.collection.objects.link(g)
    rs = random.Random(17 if kind == "mg" else 23)
    # dünya: +X düşman yönü; nişancı arkada (-X), yardımcı solda (+Y)
    if kind == "mg":
        for k in range(46):
            a = rs.gauss(-1.15, 0.5); r = abs(rs.gauss(0.42, 0.17)) + 0.12
            rnd_round(g, (math.cos(a) * r, math.sin(a) * r, 0.014 + 0.02 * (rs.random() < 0.35)), (rs.uniform(-0.2, 0.2), 0, rs.uniform(0, 6.3)), False, True)
        for k in range(22):
            a = rs.gauss(-1.2, 0.5); r = abs(rs.gauss(0.45, 0.2)) + 0.1
            tube("lnk", 0.015, 0.028, (math.cos(a) * r, math.sin(a) * r, 0.014), M_["dark"], g, "X" if rs.random() < 0.5 else "Y", 6)
        ammo_can("spare1", g, (0.62, 0.62, 0.0), 0.5, 0.0)
        ammo_can("spare2", g, (0.42, 0.78, 0.0), 0.2, 0.0)
        ammo_can("spare3", g, (0.52, 0.7, 0.205), 0.75, 0.0)
        strut("sparebar", (0.82, -0.62, 0.05), (0.2, -0.92, 0.34), 0.022, M_["steel"], g, 12)
        strut("sparebar2", (0.72, -0.67, 0.095), (0.42, -0.81, 0.235), 0.04, M_["dark"], g, 14)
    else:
        for k in range(16):
            a = rs.gauss(-1.0, 0.55); r = abs(rs.gauss(0.42, 0.16)) + 0.12
            q = Vector((math.cos(a) * r, math.sin(a) * r, 0.02)); u = rs.uniform(0, 6.3)
            strut("c40", q, q + Vector((math.cos(u) * 0.055, math.sin(u) * 0.055, rs.uniform(-0.004, 0.012))), 0.019, M_["brass"], g, 12)
        box("crate", (0.34, 0.5, 0.18), (0.62, 0.56, 0.09), M_["wood2"], g, 0.006, rot=(0, 0, 0.45))
        for k in range(12):
            u, v = (k % 3 - 1) * 0.085, (k // 3 - 1.5) * 0.105
            c_, s_ = math.cos(0.45), math.sin(0.45)
            q = (0.62 + u * c_ - v * s_, 0.56 + u * s_ + v * c_, 0.185)
            tube("g40", 0.024, 0.04, q, M_["brass"], g, "Z", 12)
            tube("g40t", 0.021, 0.038, (q[0], q[1], q[2] + 0.036), M_["olive"], g, "Z", 12, r2=0.011)
        tube("sparedrum", 0.165, 0.12, (0.66, -0.62, 0.062), M_["green"], g, "Z", 28)
        tube("sparedrumc", 0.055, 0.13, (0.66, -0.62, 0.064), M_["steel"], g, "Z", 14)
    return g


def build_ags(root):
    """Otomatik bomba atar: alçak sehpa, sağda tambur şarjör, solda optik nişangâh."""
    M_ = tmats()
    H = 0.42
    tripod(root, H, 0.62, M_["olive"])
    gun = bpy.data.objects.new("gun", None); sc.collection.objects.link(gun); gun.parent = root
    gun.location = (0, 0, H)
    box("cradle", (0.16, 0.3, 0.05), (0, 0.0, 0.0), M_["olive"], gun, 0.006)
    for sx in (-1, 1):
        box("yoke", (0.02, 0.1, 0.12), (sx * 0.11, 0.0, 0.05), M_["olive"], gun, 0.004)
    rec = bpy.data.objects.new("recoil", None); sc.collection.objects.link(rec); rec.parent = gun
    box("receiver", (0.2, 0.5, 0.18), (0, 0.04, 0.12), M_["olive"], rec, 0.02)
    box("topcover", (0.205, 0.36, 0.04), (0, 0.0, 0.225), M_["olive"], rec, 0.01)
    for k in range(4):
        box("rib", (0.21, 0.012, 0.012), (0, -0.12 + k * 0.08, 0.247), M_["dark"], rec, 0.002)
    box("backplate", (0.17, 0.04, 0.14), (0, 0.31, 0.12), M_["dark"], rec, 0.006)
    for sx in (-1, 1):
        box("grip_arm", (0.02, 0.1, 0.03), (sx * 0.07, 0.36, 0.1), M_["steel"], rec, 0.004)
        tube("grip", 0.02, 0.12, (sx * 0.09, 0.41, 0.1), M_["rubber"], rec, "Z", 12)
    tube("barrel_shroud", 0.045, 0.3, (0, -0.36, 0.12), M_["dark"], rec, "Y", 18)
    for k in range(6):
        tube("fin", 0.056, 0.012, (0, -0.25 - k * 0.035, 0.12), M_["steel"], rec, "Y", 18)
    tube("muzzle", 0.05, 0.07, (0, -0.54, 0.12), M_["steel"], rec, "Y", 18)
    # sağ yanda tambur şarjör (oyuncunun sağı = -X)
    tube("drum", 0.17, 0.13, (-0.2, 0.0, 0.07), M_["green"], rec, "X", 32)
    tube("drum_cap", 0.06, 0.135, (-0.2, 0.0, 0.07), M_["steel"], rec, "X", 16)
    for k in range(8):
        a = k * math.pi / 4
        box("drum_rib", (0.136, 0.012, 0.03), (-0.2, math.cos(a) * 0.12, 0.07 + math.sin(a) * 0.12), M_["olive"], rec, 0.002, rot=(a, 0, 0))
    box("drum_handle", (0.02, 0.12, 0.02), (-0.28, 0.0, 0.25), M_["steel"], rec, 0.003)
    box("feed_way", (0.08, 0.1, 0.06), (-0.12, 0.0, 0.14), M_["olive"], rec, 0.005)
    # solda optik nişangâh
    box("sight_mount", (0.05, 0.08, 0.05), (0.115, 0.12, 0.2), M_["dark"], rec, 0.004)
    strut("sight_arm", (0.115, 0.12, 0.2), (0.15, 0.11, 0.262), 0.016, M_["steel"], rec)
    tube("sight_body", 0.03, 0.2, (0.15, 0.1, 0.27), M_["dark"], rec, "Y", 14)
    tube("sight_eye", 0.026, 0.06, (0.15, 0.22, 0.27), M_["rubber"], rec, "Y", 14)
    tube("sight_lens", 0.027, 0.005, (0.15, -0.005, 0.27), M_["glass"], rec, "Y", 14)
    grips = (Vector((-0.09, 0.41, H + 0.1)), Vector((0.09, 0.41, H + 0.1)))
    return gun, rec, grips


def bomb82(root, name="bomb"):
    """82 mm havan bombası: damla gövde, tapa, kuyruk borusu ve kanatçıklar; ekseni yerel +Z (burun yukarı), merkez gövdede."""
    M_ = tmats()
    g = bpy.data.objects.new(name, None); sc.collection.objects.link(g); g.parent = root
    prof = [(-0.115, 0.012), (-0.1, 0.024), (-0.06, 0.036), (-0.01, 0.041), (0.03, 0.04), (0.075, 0.03), (0.105, 0.019)]
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        tube("b_body", r0, z1 - z0, (0, 0, (z0 + z1) / 2), M_["green"], g, "Z", 16, r2=r1)
    tube("b_band", 0.0418, 0.012, (0, 0, 0.008), M_["brass"], g, "Z", 16)
    tube("b_fuse", 0.018, 0.045, (0, 0, 0.127), M_["brass"], g, "Z", 12, r2=0.008)
    tube("b_tail", 0.012, 0.085, (0, 0, -0.155), M_["steel"], g, "Z", 10)
    for k in range(4):
        a = k * math.pi / 4
        box("b_fin", (0.078, 0.003, 0.05), (0, 0, -0.175), M_["steel"], g, 0.001, rot=(0, 0, a))
    return g


MORTAR_EL = math.radians(69)


def build_mortar(root):
    """82 mm havan: yuvarlak taban levhası, namlu, iki ayaklı sehpa, yükseliş ve yan vidaları, nişangâh. Namlu yerel -Y'ye bakar."""
    M_ = tmats()
    gun = bpy.data.objects.new("gun", None); sc.collection.objects.link(gun); gun.parent = root
    by = 0.24
    d = Vector((0, -math.cos(MORTAR_EL), math.sin(MORTAR_EL)))
    base = Vector((0, by, 0.075))
    # taban levhası: toprağa oturmuş kalın disk, kaburgalar ve küre yuvası
    tube("plate", 0.29, 0.03, (0, by, 0.03), M_["olive"], gun, "Z", 28, r2=0.265)
    for k in range(6):
        a = k * math.pi / 3
        box("rib", (0.23, 0.014, 0.022), (math.cos(a) * 0.14, by + math.sin(a) * 0.14, 0.052), M_["olive"], gun, 0.003, rot=(0, 0, a))
    tube("socket", 0.065, 0.05, (0, by, 0.065), M_["steel"], gun, "Z", 18)
    rec = bpy.data.objects.new("recoil", None); sc.collection.objects.link(rec); rec.parent = gun
    L_ = 1.2
    strut("tube", base, base + d * L_, 0.05, M_["steel"], rec, 24)
    strut("breech", base - d * 0.02, base + d * 0.17, 0.062, M_["dark"], rec, 20)
    strut("ball", base - d * 0.06, base, 0.03, M_["steel"], rec, 14)
    strut("band1", base + d * 0.66, base + d * 0.74, 0.066, M_["olive"], rec, 20)
    strut("lip", base + d * (L_ - 0.05), base + d * L_, 0.057, M_["dark"], rec, 22)
    strut("bore", base + d * (L_ - 0.01), base + d * (L_ + 0.002), 0.041, M_["rubber"], rec, 20)
    # sehpa: bilezikten öne inen iki ayak, zincir, yükseliş mili
    col = base + d * 0.7
    piv = Vector((0, col.y - 0.2, col.z - 0.22))
    strut("elev", col + Vector((0, -0.05, -0.02)), piv + Vector((0, -0.02, -0.12)), 0.022, M_["steel"], gun)
    strut("yoke", col + Vector((-0.1, -0.055, 0)), col + Vector((0.1, -0.055, 0)), 0.018, M_["steel"], gun)
    tube("elev_wheel", 0.045, 0.012, (0.12, col.y - 0.055, col.z), M_["dark"], gun, "X", 16)
    for sx in (-1, 1):
        foot = Vector((sx * 0.36, piv.y - 0.3, 0.02))
        strut("leg", piv, foot, 0.02, M_["olive"], gun)
        box("spike", (0.09, 0.03, 0.05), foot, M_["olive"], gun, 0.004)
        strut("damper", col + Vector((sx * 0.055, -0.03, -0.02)), piv + Vector((sx * 0.03, 0.03, 0.02)), 0.014, M_["steel"], gun)
    strut("spread", (-0.21, piv.y - 0.17, piv.z * 0.43), (0.21, piv.y - 0.17, piv.z * 0.43), 0.008, M_["steel"], gun)
    # nişangâh: solda, bileziğin üstünde
    box("sight_arm", (0.09, 0.02, 0.02), (0.09, col.y - 0.03, col.z + 0.05), M_["dark"], gun, 0.003)
    box("sight_box", (0.045, 0.06, 0.07), (0.145, col.y - 0.03, col.z + 0.09), M_["dark"], gun, 0.005)
    tube("sight_tube", 0.013, 0.11, (0.145, col.y - 0.01, col.z + 0.14), M_["dark"], gun, "Y", 12)
    return gun, rec, (base + d * L_, d)


def mortar_crate():
    """Yuvanın içinde duran cephane sandığı (yönle dönmez): kapağı açık, içinde bombalar; yanında boş taşıma kılıfı."""
    M_ = tmats()
    g = bpy.data.objects.new("crate", None); sc.collection.objects.link(g)
    wd = M_["green"]
    box("floor", (0.5, 0.3, 0.02), (0, 0, 0.03), wd, g, 0.003)
    for sy in (-1, 1):
        box("side", (0.5, 0.018, 0.17), (0, sy * 0.15, 0.1), wd, g, 0.004)
    for sx in (-1, 1):
        box("end", (0.018, 0.3, 0.17), (sx * 0.25, 0, 0.1), wd, g, 0.004)
        box("rope", (0.012, 0.12, 0.02), (sx * 0.268, 0, 0.12), M_["wood"], g, 0.004)
    box("lid", (0.5, 0.018, 0.29), (0, 0.24, 0.27), wd, g, 0.004, rot=(math.radians(-24), 0, 0))
    for k in range(4):
        b = bomb82(g, "crate_b%d" % k)
        b.location = (-0.17 + k * 0.11, 0, 0.15); b.rotation_euler = (math.radians(90), 0, math.radians(3 * (k % 2)))
    return g


MORTAR_CREW = {"shirt": ("rough_linen", (0.17, 0.15, 0.12)), "pants": ("ribbed_corduroy", (0.13, 0.13, 0.1)), "helmet": (0.13, 0.15, 0.1),
               "hair": ((0.09, 0.07, 0.05), "short"), "beard": (0.09, 0.07, 0.05)}
CREW = {"gender": 1, "muscle": 0.6, "weight": 0.5, "skin": SK_MED, "shirt": ("rough_linen", (0.2, 0.22, 0.13)),
        "pants": ("ribbed_corduroy", (0.16, 0.16, 0.11)), "boots": (0.035, 0.03, 0.025), "boot_top": 0.24, "belt": True, "sleeve": "roll",
        "helmet": (0.16, 0.18, 0.11), "vest": ("caban", (0.12, 0.13, 0.085)), "gloves": (0.07, 0.065, 0.055),
        "hair": ((0.05, 0.04, 0.03), "short"), "beard": (0.06, 0.045, 0.035), "seed": 5}


def mortar_pose(ch, fr):
    """Havancı: sağ diz yerde. 0: bomba kucakta hazır, 1: ateş — başını eğmiş, elleri kulaklarında, 2: bombayı namlunun ağzına uzatmış."""
    h = ch.h
    h.reset_pose()
    h.rot("upperarm_l", y=-4); h.rot("upperarm_r", y=4)
    curl = -46 if fr != 1 else -14
    for side in ("l", "r"):
        for f in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                h.rot("%s_%s_%s" % (f, k, side), x=curl)
    h.move("pelvis", dz=(-0.43, -0.58, -0.4)[fr], dy=(0.02, 0.27, -0.05)[fr], dx=(0, -0.1, 0)[fr])
    h.rot("thigh_l", x=(-82, -100, -76)[fr], y=8); h.rot("calf_l", x=(88, 112, 82)[fr]); h.rot("foot_l", x=-6)
    h.rot("thigh_r", x=(-8, -20, -2)[fr], y=-4); h.rot("calf_r", x=(112, 122, 106)[fr]); h.rot("foot_r", x=40)
    b = (9, 20, 4)[fr]; tilt = -11 if fr == 1 else 0      # ateşte namludan uzağa, yana ve aşağı kapanır
    h.rot("spine_01", x=b, y=tilt); h.rot("spine_02", x=b, y=tilt); h.rot("spine_03", x=b * 0.7)
    h.rot("neck_01", x=(2, 16, -14)[fr], y=(0, 0, 0)[fr]); h.rot("head", x=(6, 18, -12)[fr])


def fists(h, curl=-40, sides=("l", "r")):
    for side in sides:
        for f in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                h.rot("%s_%s_%s" % (f, k, side), x=curl)


def crew_pose(ch, kind, fr):
    """Nişancı. fr: 0 nişan, 1-2 ateş, 3 bakınma, 4-5 doldurma (mg)."""
    h = ch.h
    h.reset_pose()
    h.rot("upperarm_l", y=-4); h.rot("upperarm_r", y=4)
    fists(h, -44)
    k = (0, -3, -1.2, 0, 0, 0)[fr]            # omuzlardan geçen geri tepme
    if kind == "mg":
        # sağ diz yerde, sol ayak önde; gövde silaha yüklenmiş, göz gez hizasında
        h.move("pelvis", dz=-0.43, dy=0.02 + (0.012 if fr == 1 else 0.0))
        h.rot("thigh_l", x=-82, y=9); h.rot("calf_l", x=88); h.rot("foot_l", x=-6)
        h.rot("thigh_r", x=-8, y=-5); h.rot("calf_r", x=112); h.rot("foot_r", x=40)
        if fr <= 2:
            h.rot("spine_01", x=12); h.rot("spine_02", x=12); h.rot("spine_03", x=8 + k)
            h.rot("neck_01", x=2 + k, y=3); h.rot("head", x=-12 - k, y=5)
        elif fr == 3:
            h.rot("spine_01", x=8); h.rot("spine_02", x=5, z=5); h.rot("spine_03", x=2, z=6)
            h.rot("neck_01", x=-4, z=12); h.rot("head", x=-4, z=20)
        else:
            h.rot("spine_01", x=13, z=-5); h.rot("spine_02", x=12, z=-7 if fr == 5 else -3); h.rot("spine_03", x=8, z=-8 if fr == 5 else -3)
            h.rot("neck_01", x=8, z=6); h.rot("head", x=10 if fr == 4 else 2, z=8)
    else:
        # yere oturmuş, dizler kalkık, bacaklar sehpanın iki yanında
        h.move("pelvis", dz=-0.8, dy=0.02)
        h.rot("thigh_l", x=-80, y=-18); h.rot("calf_l", x=95); h.rot("foot_l", x=-20)
        h.rot("thigh_r", x=-80, y=18); h.rot("calf_r", x=95); h.rot("foot_r", x=-20)
        if fr <= 2:
            h.rot("spine_01", x=14); h.rot("spine_02", x=14); h.rot("spine_03", x=8 + k)
            h.rot("neck_01", x=4 + k, y=-3); h.rot("head", x=2 - k, y=-5)
        else:
            h.rot("spine_01", x=9); h.rot("spine_02", x=8, z=5); h.rot("spine_03", x=3, z=6)
            h.rot("neck_01", x=-2, z=12); h.rot("head", x=-4, z=18)


def loader_pose(ch, fr):
    """Yardımcı: silahın solunda, yüzü silaha dönük, sol diz yerde; şeridi iki eliyle besler, kutu değiştirir."""
    h = ch.h
    h.reset_pose()
    h.rot("upperarm_l", y=-4); h.rot("upperarm_r", y=4)
    fists(h, -30 if fr != 4 else -18)
    h.move("pelvis", dz=(-0.45, -0.46, -0.45, -0.42, -0.5, -0.46)[fr], dy=0.02)
    h.rot("thigh_r", x=-84, y=-8); h.rot("calf_r", x=92); h.rot("foot_r", x=-8)
    h.rot("thigh_l", x=-6, y=6); h.rot("calf_l", x=112); h.rot("foot_l", x=40)
    b = (13, 15, 14, 7, 17, 15)[fr]
    h.rot("spine_01", x=b); h.rot("spine_02", x=b); h.rot("spine_03", x=b * 0.6)
    if fr == 3:
        h.rot("neck_01", x=-6, z=24); h.rot("head", x=-6, z=34)       # kalkanın üstünden meydana bakıyor
    elif fr in (1, 2):
        h.rot("neck_01", x=10, y=-4); h.rot("head", x=(12, 9)[fr - 1], y=-6)
    else:
        h.rot("neck_01", x=8); h.rot("head", x=(8, 0, 0, 0, 14, 12)[fr], z=(16, 0, 0, 0, 0, 0)[fr])


_NIGHT = dict(soot=0.42, boot_top=0.3, kneepads=(0.05, 0.05, 0.045), canteen=True)
CREWS = {
    # makineli: miğferli, çelik yelekli, boynunda poşu; kolları sıvalı
    "mg": dict(CREW, **_NIGHT, seed=5, shirt=("rough_linen", (0.30, 0.31, 0.2)), pants=("ribbed_corduroy", (0.26, 0.25, 0.17)), helmet=(0.19, 0.21, 0.135),
               vest=("caban", (0.2, 0.2, 0.13)), armor_vest=True, pouches=True, scarf=("hessian_230", (0.36, 0.3, 0.2)), bandage="l"),
    # yardımcı: yün bereli, kareli gömlekli, çapraz kayışlı
    "load": dict(CREW, **_NIGHT, seed=23, helmet=None, hat=("beanie", "knitted_fleece", (0.27, 0.12, 0.08)), jacket=True, sleeve="roll",
                 shirt=("poly_wool_herringbone", (0.24, 0.29, 0.36), {"plaid": (0.09, 0.08, 0.08)}), pants=("denim_fabric", (0.24, 0.27, 0.34)),
                 vest=("caban", (0.27, 0.22, 0.14)), strap=(0.13, 0.08, 0.045), hair=((0.13, 0.1, 0.07), "medium"), beard=(0.13, 0.1, 0.07), skin=SK_LIGHT, muscle=0.5, weight=0.45),
    # bombaatar: kasketli, kırlaşmış sakallı, deri kayışlı
    "agl": dict(CREW, **_NIGHT, seed=9, helmet=None, hat=("cap", "cotton_jersey", (0.2, 0.17, 0.11)), age=0.62, grey=0.5, jacket=True,
                shirt=("poly_wool_herringbone", (0.33, 0.22, 0.15)), pants=("cotton_jersey", (0.22, 0.21, 0.19)), vest=("caban", (0.21, 0.21, 0.15)), strap=(0.1, 0.07, 0.04),
                hair=((0.2, 0.18, 0.16), "short"), beard=(0.26, 0.24, 0.22), skin=SK_OLIVE, scarf=("jersey_melange", (0.2, 0.23, 0.26))),
    "mortar": dict(CREW, **_NIGHT, seed=14, **MORTAR_CREW),
}


def ik_hands(arm, targets, poles, wrist=None):
    """targets/poles: {-1: sağ, 1: sol} -> dünya nesnesi."""
    for side, sx in (("r", -1), ("l", 1)):
        c = arm.pose.bones["lowerarm_" + side].constraints.new("IK")
        c.target = targets[sx]; c.chain_count = 2; c.pole_target = poles[sx]; c.pole_angle = math.radians(-90); c.use_tail = True


def render_turrets():
    cells = os.path.join(args.out, "cells"); os.makedirs(cells, exist_ok=True)
    # yuvanın dibi loş kalır: sokaktan ve gökten yansıyan yumuşak dolgu ışığı metalin ve kumaşın dokusunu açar
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN")); sc.collection.objects.link(fill)
    fill.data.energy = 1.5; fill.data.color = (0.78, 0.88, 1.0); fill.data.angle = math.radians(50)
    fill.rotation_euler = (cam_z * 0.8 + cam_x * 0.75 + Vector((0, 0, 0.5))).to_track_quat("Z", "Y").to_euler()
    KEEP.add(fill)
    F = 256
    pm = args.pmul if args.preview else 1
    fpx = int(F * pm)
    world_px = F / args.ss
    anchor = (0.5, 0.62)
    sc.render.resolution_x = fpx; sc.render.resolution_y = fpx
    cam.data.ortho_scale = world_px / PX
    off_x = (0.5 - anchor[0]) * world_px / PX
    off_y = (anchor[1] - 0.5) * world_px / PX
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    cam.matrix_world = Matrix.Translation(cam_x * off_x + cam_y * off_y + cam_z * 30.0) @ rot.to_4x4()
    pick = [tuple(int(q) for q in c.split(":")) for c in args.cells.split(",") if c]
    kinds = [k for k in args.only.split(",") if k] or ["mg", "agl", "mortar"]
    COLS_ = {"mg": 6, "agl": 4, "mortar": 3}
    for kind in kinds:
        for ob in list(bpy.data.objects):
            if ob not in KEEP:
                bpy.data.objects.remove(ob, do_unlink=True)
        mort = kind == "mortar"
        ch = Char2("crew_" + kind, dict(CREWS[kind]))
        arm = ch.h.arm
        root = bpy.data.objects.new("troot", None); sc.collection.objects.link(root)
        root.parent = arm
        parts = {}
        if kind == "mg":
            gun, rec, grips, parts = build_hmg(root)
        else:
            gun, rec, grips = {"agl": build_ags, "mortar": build_mortar}[kind](root)
        ld = None
        if mort:      # doldurucu namlunun solunda, yüzü namluya dönük: sol eli ileri yönde kalır
            back = 0.0
            root.location = (-0.06, -0.54, 0); root.rotation_euler = (0, 0, math.radians(90))
            bomb = bomb82(None, "held")
            crate = mortar_crate()
            crate.location = (-0.36, -0.5, 0.0); crate.rotation_euler = (0, 0, math.radians(14))
        else:         # nişancı kabzaların arkasında: iskelet orijini geriye (+Y) kaydırılır -> silah önde
            back = 0.93 if kind == "mg" else 0.78
            root.location = (0, -back, 0)
            nest_floor(kind, root)
        if kind == "mg":
            ld = Char2("crew_load", dict(CREWS["load"]))
        tg = {}; pl = {}
        for sx in (-1, 1):
            tg[sx] = empty("grip%d" % sx, arm if mort else rec)
            pl[sx] = empty("pole%d" % sx, arm, (sx * 0.46, 0.05, 0.05 if kind == "mg" else -0.2) if not mort else (sx * 0.8, 0.1, 0.1))
        ik_hands(arm, tg, pl)
        if ld:
            tl = {sx: empty("lg%d" % sx, root) for sx in (-1, 1)}
            ql = {sx: empty("lp%d" % sx, ld.h.arm, (sx * 0.75, 0.0, 0.15)) for sx in (-1, 1)}
            ik_hands(ld.h.arm, tl, ql)
        done = []
        for fi in range(COLS_[kind]):
            todo = [d for d in range(ND) if (not pick or (d, fi) in pick) and not os.path.exists(os.path.join(cells, "%s_%d_%d.png" % (kind, d, fi)))]
            if not todo:
                continue
            for ob in [o_ for o_ in bpy.data.objects if o_.get("tmp")]:
                bpy.data.objects.remove(ob, do_unlink=True)
            keep_ = set(bpy.data.objects)
            bm = None
            if mort:
                mortar_pose(ch, fi)
                arm.matrix_world = Matrix.Identity(4)
                bpy.context.view_layer.update()
                R90 = Matrix.Translation(root.location) @ Matrix.Rotation(math.radians(90), 4, "Z")
                mz, md = grips
                hd = Vector(arm.pose.bones["head"].head)
                if fi == 0:        # kucakta, burnu ileri-yukarı
                    bm = Matrix.Translation((0.04, -0.36, 0.66)) @ Matrix.Rotation(math.radians(52), 4, "Y")
                    hands = {1: (0.15, -0.31, 0.69), -1: (-0.09, -0.31, 0.62)}
                elif fi == 2:      # namlu ağzında: kuyruk içeri girmek üzere
                    q = R90 @ (mz + md * 0.13)
                    bm = Matrix.Translation(q) @ (R90.to_3x3() @ md).to_track_quat("Z", "Y").to_matrix().to_4x4()
                    hands = {1: q + Vector((0.09, 0.075, 0.0)), -1: q + Vector((-0.07, 0.085, -0.01))}
                else:              # eller kulaklarda
                    hands = {sx: hd + Vector((sx * 0.15, -0.01, 0.04)) for sx in (-1, 1)}
                for sx, t in tg.items():
                    t.location = hands[sx]
                for o_ in bomb.children:
                    o_.hide_render = bm is None
            else:
                crew_pose(ch, kind, fi)
                rec.location = (0, (0, 0.045, 0.016, 0, 0, 0)[fi], 0)
                H = gun.location.z
                for i, sx in enumerate((-1, 1)):
                    tg[sx].location = grips[i] - Vector((0, 0, H)) + Vector((sx * 0.012, 0.03, -0.01))
            if kind == "mg":
                loader_pose(ld, fi)
                cov = parts["cover"]; hdl = parts["charge"]
                cov.rotation_euler = (math.radians((0, 0, 0, 0, -78, -34)[fi]), 0, 0)
                hdl.location.y = (0.02, 0.05, 0.03, 0.02, 0.02, 0.25)[fi]
                H = gun.location.z
                can = (0.21, -0.06, -0.108) if fi != 4 else (0.36, -0.03, 0.0)
                ammo_can("feedcan", gun, can, 0.0 if fi != 4 else 0.25, 100.0 if fi != 4 else 0.0)
                if fi != 4:
                    belt(gun, parts["feed"], phase=(0, 0.33, 0.7, 0.0, 0, 0.0)[fi])
                if fi == 4:
                    tg[-1].location = (-0.02, -0.06, 0.5)
                    lh = {-1: (0.37, 0.15, H + 0.06), 1: (0.35, -0.22, H + 0.06)}
                elif fi == 5:
                    tg[-1].location = (-0.15, 0.27, 0.13)
                    lh = {-1: (0.2, 0.03, H + 0.24), 1: (0.14, -0.15, H + 0.245)}
                elif fi == 3:
                    lh = {-1: (0.24, 0.03, H + 0.17), 1: (0.3, -0.24, H + 0.06)}
                else:
                    j = (0, 0.012, -0.008)[fi]
                    lh = {-1: (0.27, 0.045 + j, H + 0.17 + j), 1: (0.235, -0.165, H + 0.225 - j)}
                for sx, t in tl.items():
                    t.location = lh[sx]
            if kind == "agl":
                for o_ in rec.children:
                    if o_.name.startswith(("drum_rib", "drum_handle")):
                        o_.rotation_euler.x += math.radians(15) if fi == 2 else 0
            for o_ in set(bpy.data.objects) - keep_:
                o_["tmp"] = 1
            for d in todo:
                # silahın pivotu sprite'ın çapası: iskelet pivota göre yerleşir
                R4 = Euler((0, 0, math.pi / 2 - math.radians(d * 360.0 / ND))).to_matrix().to_4x4()
                loc = Matrix.Translation(root.location) @ root.rotation_euler.to_matrix().to_4x4()
                arm.matrix_world = R4 @ loc.inverted()
                if ld:
                    ld.h.arm.matrix_world = R4 @ Matrix.Translation((0.72, 0.24, 0)) @ Matrix.Rotation(math.radians(-72), 4, "Z")
                if mort and bm is not None:
                    bomb.matrix_world = arm.matrix_world @ bm
                render_to(os.path.join(cells, "%s_%d_%d.png" % (kind, d, fi)))
                print("HUCRE", kind, d, fi, flush=True)
        print("TURRET", kind, flush=True)


render_turrets()
