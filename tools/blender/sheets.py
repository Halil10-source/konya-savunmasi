"""Sıkı paketli karakter sayfaları için render aşaması. build_humans.py --sheets ile, onun ad alanında çalışır.

Her klip (yürüme, siperden kalkış, ölüm...) için: pozlar -> değerlendirilmiş (iskeletli) mesh'ler -> her yön için
kopya; bir poz grubunun tüm yönleri TEK görüntüde yan yana render edilir (kare başına maliyet ~0.2 sn). Çıktı ham
kareler (<out>/raw/<sayfa>__<klip>.npz); kırpma, paketleme ve PNG yazımı pack_sheets.py'de.

Kare başına geçişler:
  color  RGBA, yönsüz yumuşak ışıkla (oyundaki ışığı shader normal haritasından kurar)
  aux    kamera uzayı normali (nx, ny), uzuv kodu, kolun/başın arkasında gövde var mı
  flow   bir sonraki kareye ekran kayması (oyunda ara kare üretmek için)
  ao     zemindeki temas gölgesi (köşelerden hesaplanır)
Uzuv kodu: 0 yok, 1 + uzuv*36 + konum(0..35): 0 baş, 1 sol kol, 2 sağ kol, 3 sol bacak, 4 sağ bacak, 5 gövde, 6 silah; konum uzvun
kökünden ucuna. Shader kopan uzvu bu koda bakarak siler, kesik yeri kanla boyar.
"""
import anim, importlib
importlib.reload(anim)
from anim import Rig, Ragdoll

SS = float(os.environ.get("SS", "1.75"))
RAW = os.path.join(args.out, "raw"); os.makedirs(RAW, exist_ok=True)
LIMBS = ("head", "arm_l", "arm_r", "leg_l", "leg_r", "torso")

# ---- yönsüz ışık: yumuşak gökyüzü + üstten hafif anahtar; oyundaki yön ışığı shader'da eklenir
view_color()
sc.view_settings.look = "AgX - Base Contrast" if False else "AgX - Medium High Contrast"
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.55"))
sun.data.energy = 1.5; sun.data.color = (1.0, 0.97, 0.93); sun.data.angle = math.radians(35)
to_sun_ = (cam_z * 0.55 + cam_y * 0.75 - cam_x * 0.35).normalized()
sun.rotation_euler = to_sun_.to_track_quat("Z", "Y").to_euler()
wn_ = world.node_tree
for n_ in list(wn_.nodes):
    if n_.type != "OUTPUT_WORLD":
        wn_.nodes.remove(n_)
_nb = NB(world)
_geo = _nb.node("ShaderNodeTexCoord")
_sep = _nb.node("ShaderNodeSeparateXYZ"); _nb.link(_geo.outputs["Generated"], _sep.inputs[0])
_rmp = _nb.node("ShaderNodeValToRGB")
_rmp.color_ramp.elements[0].position = 0.32; _rmp.color_ramp.elements[0].color = (0.16, 0.15, 0.14, 1)
_rmp.color_ramp.elements[1].position = 0.85; _rmp.color_ramp.elements[1].color = (1.0, 1.0, 1.03, 1)
_mr = _nb.math("MULTIPLY_ADD", _sep.outputs[2], 0.5, 0.5); _nb.link(_mr, _rmp.inputs[0])
_bg = _nb.node("ShaderNodeBackground", i_Strength=1.15); _nb.link(_rmp.outputs[0], _bg.inputs[0])
_nb.link(_bg.outputs[0], [n for n in wn_.nodes if n.type == "OUTPUT_WORLD"][0].inputs[0])

sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
_bn = int(os.environ.get("BNC", "2"))
sc.cycles.max_bounces = 4 if _bn > 1 else 1; sc.cycles.diffuse_bounces = _bn; sc.cycles.glossy_bounces = _bn; sc.cycles.transparent_max_bounces = 12
sc.render.use_persistent_data = True


def _emit_mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    nb = NB(m)
    build(nb, t)
    m.use_fake_user = True
    return m


def _m_aux(nb, t):
    """Tek örnekli, süzgeçsiz geçiş: her kanala iki değer paketlenir (10 bit normal + 12 bit akış*1024)."""
    g_ = nb.node("ShaderNodeNewGeometry")
    v = nb.node("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA")
    nb.link(g_.outputs["Normal"], v.inputs[0])
    s = nb.node("ShaderNodeSeparateXYZ"); nb.link(v.outputs[0], s.inputs[0])
    a = nb.node("ShaderNodeAttribute", attribute_name="mv")
    w = nb.node("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="CAMERA")
    nb.link(a.outputs["Vector"], w.inputs[0])
    q = nb.node("ShaderNodeSeparateXYZ"); nb.link(w.outputs[0], q.inputs[0])
    c = nb.node("ShaderNodeCombineColor")
    for i in (0, 1):
        n_ = nb.math("ROUND", nb.math("MULTIPLY", nb.math("MULTIPLY_ADD", s.outputs[i], 0.5, 0.5), 1023.0))
        f_ = nb.math("ROUND", nb.math("MULTIPLY", nb.math("MULTIPLY_ADD", q.outputs[i], 0.25, 0.5), 4095.0))
        nb.link(nb.math("MULTIPLY_ADD", f_, 1024.0, n_), c.inputs[i])
    nb.link(nb.attr("limb"), c.inputs[2])
    e = nb.node("ShaderNodeEmission"); nb.link(c.outputs[0], e.inputs[0])
    o = nb.node("ShaderNodeOutputMaterial"); nb.link(e.outputs[0], o.inputs[0])


def _m_behind(nb, t):
    """Kollar ve baş saydam: arkasında gövde/bacak varsa ışıklılığı, yoksa boş."""
    lim = nb.attr("limb")
    # kod aralığı: baş+kollar 1..108 (/255)
    k = nb.math("MULTIPLY", nb.math("GREATER_THAN", lim, 0.5 / 255), nb.math("LESS_THAN", lim, 108.5 / 255))
    g_ = nb.node("ShaderNodeNewGeometry")
    v = nb.node("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA")
    nb.link(g_.outputs["Normal"], v.inputs[0])
    s = nb.node("ShaderNodeSeparateXYZ"); nb.link(v.outputs[0], s.inputs[0])
    sh = nb.math("MULTIPLY_ADD", nb.math("ABSOLUTE", s.outputs[2]), 0.5, 0.5)
    # sökülebilen donanım (218..252) da saydam; baş ve kollar geçerken yeşile yazılır: donanımın ardındaki baş kaybolmasın
    kp = nb.math("MULTIPLY", nb.math("GREATER_THAN", lim, 217.5 / 255), nb.math("LESS_THAN", lim, 252.5 / 255))
    cr = nb.node("ShaderNodeCombineXYZ"); nb.link(sh, cr.inputs[0])
    cg = nb.node("ShaderNodeCombineXYZ"); nb.link(sh, cg.inputs[1])
    e = nb.node("ShaderNodeEmission"); nb.link(cr.outputs[0], e.inputs[0])
    eg = nb.node("ShaderNodeEmission"); nb.link(cg.outputs[0], eg.inputs[0]); nb.link(k, eg.inputs[1])
    tr = nb.node("ShaderNodeBsdfTransparent")
    ad = nb.node("ShaderNodeAddShader"); nb.link(tr.outputs[0], ad.inputs[0]); nb.link(eg.outputs[0], ad.inputs[1])
    mx = nb.node("ShaderNodeMixShader"); nb.link(nb.math("MAXIMUM", k, kp), mx.inputs[0]); nb.link(e.outputs[0], mx.inputs[1]); nb.link(ad.outputs[0], mx.inputs[2])
    o = nb.node("ShaderNodeOutputMaterial"); nb.link(mx.outputs[0], o.inputs[0])


AUXM = {"aux": _emit_mat("p_aux", _m_aux), "behind": _emit_mat("p_behind", _m_behind)}


def limb_coords(ch, pts, bones):
    """Dinlenme konumları + baskın kemik -> uzuv kodu (1..216)/255."""
    J = ch.h.joints
    RB = ch.rig
    out = np.zeros(len(pts), np.float32)
    zn, zt = J["joint-neck"].z - 0.02, J["joint-head-2"].z + 0.02
    zc = J["joint-pelvis"].z - 0.1

    def along(p, chain):
        """Çok parçalı doğru üzerinde 0..1 konum."""
        best = (9.0, 0.0)
        tot = sum((b - a).length for a, b in zip(chain, chain[1:]))
        acc = 0.0
        for a, b in zip(chain, chain[1:]):
            d = b - a; L = d.length
            t_ = max(0.0, min(1.0, (p - a).dot(d) / (L * L)))
            q = (p - (a + d * t_)).length
            if q < best[0]:
                best = (q, (acc + t_ * L) / tot)
            acc += L
        return best[1]
    chains = {}
    for s in ("l", "r"):
        h_ = RB.head
        hd = h_["hand_" + s]; tip = hd + (hd - h_["lowerarm_" + s]).normalized() * 0.18
        chains["arm_" + s] = [h_["upperarm_" + s], h_["lowerarm_" + s], hd, tip]
        an = h_["foot_" + s]
        chains["leg_" + s] = [h_["thigh_" + s], h_["calf_" + s], an, Vector((an.x, an.y - 0.16, 0.0))]
    for i, p in enumerate(pts):
        b = bones[i] or ""
        side = "l" if b.endswith("_l") else ("r" if b.endswith("_r") else "")
        if b in ("head", "neck_01") or b.startswith("_head"):
            li, t_ = 0, (p.z - zn) / (zt - zn)
        elif side and (b[:8] in ("upperarm", "lowerarm") or b[:4] in ("hand", "inde", "midd", "ring", "pink", "thum")):
            li, t_ = (1 if side == "l" else 2), along(p, chains["arm_" + side])
        elif side and b[:4] in ("thig", "calf", "foot", "ball"):
            li, t_ = (3 if side == "l" else 4), along(p, chains["leg_" + side])
        else:
            li, t_ = 5, (p.z - zc) / (zn - zc)
        out[i] = (1 + li * 36 + max(0, min(35, int(t_ * 35.99)))) / 255.0
    return out


def tag_limbs(ch):
    """Tüm mesh'lere 'limb' özniteliği yaz (dinlenme konumundan)."""
    for ob in ch.objs:
        if ob.type != "MESH":
            continue
        me = ob.data
        n = len(me.vertices)
        if "mh_index" in me.attributes and "rest" in me.attributes:
            gn = [g_.name for g_ in ob.vertex_groups]
            dom_ = [max(((g_.weight, gn[g_.group]) for g_ in v.groups), default=(0, None))[1] for v in me.vertices]
            pts = [d.vector.copy() for d in me.attributes["rest"].data]
            vals = limb_coords(ch, pts, dom_)
        else:
            bone = ob.get("limb_bone") or (ob.parent_bone if ob.parent_type == "BONE" else "")
            if ob.parent is not None and ob.parent is getattr(ch, "gun", None):
                vals = np.full(n, 217 / 255.0, np.float32)      # silah: kopmaz, yaralanmaz
            else:
                Mw = ob.matrix_world
                pts = [Mw @ v.co for v in me.vertices]
                vals = limb_coords(ch, pts, [bone] * n)
        a = me.attributes.get("limb") or me.attributes.new("limb", "FLOAT", "POINT")
        a.data.foreach_set("value", vals)


class Baked:
    __slots__ = ("coll", "meshes", "V", "keys", "pts", "minz", "ao_pts")


def bake(ch, P, root=Matrix(), ground=True, gl=0.0):
    """Pozu uygula ve değerlendirilmiş mesh'leri kopyala; en alçak nokta zemine oturtulur (ground) ve gl kadar kaldırılır."""
    rig = ch.rig
    k = ch.k
    rig.apply(P)
    arm = ch.h.arm
    arm.matrix_world = root @ Matrix.Diagonal((k, k, k, 1))
    if ch.gun is not None:
        ch.gun_parts(P)
        if rig.gunM is not None:
            ch.gun.matrix_world = arm.matrix_world @ rig.gunM
        elif "_gun" in P:
            ch.gun.matrix_world = P["_gun"]
    if hasattr(ch, "dyn"):
        ch.dyn(P)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    B = Baked(); B.meshes = []; B.V = []; B.keys = []
    minz = 9.0
    for ob in ch.objs:
        if ob.type != "MESH" or ob.hide_render:
            continue
        ev = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        n = len(me.vertices)
        v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(n, 3)
        M_ = np.array(ob.matrix_world, np.float32)
        v = v @ M_[:3, :3].T + M_[:3, 3]
        B.meshes.append(me); B.V.append(v); B.keys.append(ob.name)
        if ob.parent is None or ob.parent is not ch.gun:
            minz = min(minz, float(v[:, 2].min()))
    dz = (gl - minz) if ground else 0.0
    B.minz = minz
    for me, v in zip(B.meshes, B.V):
        v[:, 2] += dz
        me.vertices.foreach_set("co", v.ravel())
        me.update()
    # ölçü noktaları (iskelet uzayı -> dünya)
    MW = Matrix.Translation((0, 0, dz)) @ arm.matrix_world
    D, H = rig.D, rig.H
    hd = rig.head

    def bp(b, rest):
        return MW @ (H[b] + D[b] @ (rest - hd[b]))
    J = ch.h.joints
    pts = {"neck": MW @ H["neck_01"], "head": bp("head", (J["joint-head"] + J["joint-head-2"]) / 2),
           "chest": bp("spine_03", (hd["upperarm_l"] + hd["upperarm_r"]) / 2 + Vector((0, -0.05, -0.12))),
           "waist": MW @ H["spine_01"],
           "al": bp("upperarm_l", hd["upperarm_l"].lerp(hd["lowerarm_l"], 0.6)), "ar": bp("upperarm_r", hd["upperarm_r"].lerp(hd["lowerarm_r"], 0.6)),
           "ll": bp("thigh_l", hd["thigh_l"].lerp(hd["calf_l"], 0.75)), "lr": bp("thigh_r", hd["thigh_r"].lerp(hd["calf_r"], 0.75))}
    if ch.gun is not None:
        G = ch.gun.matrix_world
        pts["mz"] = Matrix.Translation((0, 0, dz)) @ G @ ch.muzzle.location
        pts["lz"] = Matrix.Translation((0, 0, dz)) @ G @ ch.laser_pt.location
    B.pts = pts
    c = bpy.data.collections.new("pose")
    for me in B.meshes:
        c.objects.link(bpy.data.objects.new("b", me))
    B.coll = c
    return B


def set_flow(B, N):
    """Köşe başına bir sonraki poza kayma (nesne uzayı, metre)."""
    nk = {k: v for k, v in zip(N.keys, N.V)} if N is not None else {}
    for me, v, k in zip(B.meshes, B.V, B.keys):
        a = me.attributes.get("mv") or me.attributes.new("mv", "FLOAT_VECTOR", "POINT")
        w = nk.get(k)
        d = (w - v) if w is not None and w.shape == v.shape else np.zeros_like(v)
        a.data.foreach_set("vector", d.ravel())


def free(B):
    for ob in list(B.coll.objects):
        bpy.data.objects.remove(ob)
    bpy.data.collections.remove(B.coll)
    for me in B.meshes:
        bpy.data.meshes.remove(me)


def ground_ao(B, yaw, C, px, rng_np):
    """Zemindeki temas gölgesi: gövde yüzey örneklerinin yere biçim çarpanı. Dönen: C/2 x C/2 alfa."""
    pts = B.ao_pts
    c, s = math.cos(yaw), math.sin(yaw)
    x = pts[:, 0] * c - pts[:, 1] * s; y = pts[:, 0] * s + pts[:, 1] * c; h = np.maximum(pts[:, 2], 0.012); a = pts[:, 3]
    m_ = C // 4
    step = 4.0 / px
    gx = (np.arange(m_) + 0.5) * step - ANCHOR[0] * C / px
    gy = -((np.arange(m_) + 0.5) * step - ANCHOR[1] * C / px) / SE       # görüntü satırı -> zemindeki v (kameradan uzağa +)
    U, W = np.meshgrid(gx, gy)
    # zemin noktası: u*cam_x + w*ileri (kameranın yatay ileri yönü)
    fw = Vector((-cam_z.x, -cam_z.y, 0)).normalized()
    X = U * cam_x.x + W * fw.x; Y = U * cam_x.y + W * fw.y
    acc = np.zeros(m_ * m_, np.float32)
    Xf, Yf = X.ravel(), Y.ravel()
    for i0 in range(0, len(x), 64):
        sl = slice(i0, i0 + 64)
        d2 = (Xf[:, None] - x[sl]) ** 2 + (Yf[:, None] - y[sl]) ** 2 + h[sl] ** 2
        acc += (a[sl] * h[sl] ** 1.2 / (math.pi * d2 ** 1.6)).sum(1).astype(np.float32)
    o = 1.0 - np.exp(-acc * 0.42)
    return np.clip(o, 0, 1).reshape(m_, m_)


def ao_samples(B, n=520):
    P_, A_ = [], []
    for me, v in zip(B.meshes, B.V):
        nt = len(me.polygons)
        if nt < 4:
            continue
        ar = np.empty(nt, np.float32); me.polygons.foreach_get("area", ar)
        ce = np.empty(nt * 3, np.float32); me.polygons.foreach_get("center", ce)
        P_.append(ce.reshape(nt, 3)); A_.append(ar)
    P_ = np.concatenate(P_); A_ = np.concatenate(A_)
    r_ = np.random.default_rng(5)
    pick = r_.choice(len(A_), n, p=A_ / A_.sum())
    # giysi + deri çift kat, ön + arka yüz: etkin alan yaklaşık gövde alanı (1.9 m2) / 2
    tot = min(float(A_.sum()) * 0.3, 1.1 * 1.8)
    return np.concatenate([P_[pick], np.full((n, 1), tot / n, np.float32)], 1)


def _load_img(path, w, h):
    im = bpy.data.images.load(path)
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im); os.remove(path)
    return a.reshape(h, w, 4)[::-1]


def pass_setup(ps, samples):
    vl = sc.view_layers[0]
    if ps == "color":
        vl.material_override = None
        view_color(); sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.55"))
        sc.cycles.samples = samples; sc.cycles.use_denoising = True
        sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"; sc.cycles.filter_width = 1.35
        sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "8"
    else:
        vl.material_override = AUXM[ps]
        sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
        sc.cycles.samples = 1; sc.cycles.use_denoising = False
        sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 0.01
        sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "32"


def render_cells(items, C, px, passes=("color", "aux"), samples=None):
    """items: [(Baked, yaw)] -> {geçiş: [n, C, C, k]}. Tüm hücreler tek görüntüde."""
    n = len(items)
    cols = int(math.ceil(math.sqrt(n * 1.6))); rows = int(math.ceil(n / cols))
    W, H = cols * C, rows * C
    m_ = 1.0 / px           # piksel başına metre
    sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
    cam.data.ortho_scale = max(W, H) * m_
    cam.data.sensor_fit = "AUTO"
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    cam.matrix_world = Matrix.Translation(cam_z * 60.0) @ rot.to_4x4()
    cam.data.clip_end = 200
    inst = []
    for i, (B, yaw) in enumerate(items):
        cx = (i % cols) * C + ANCHOR[0] * C - W / 2
        cy = H / 2 - ((i // cols) * C + ANCHOR[1] * C)
        e = bpy.data.objects.new("inst", None)
        e.instance_type = "COLLECTION"; e.instance_collection = B.coll
        e.matrix_world = Matrix.Translation(cam_x * (cx * m_) + cam_y * (cy * m_)) @ Matrix.Rotation(yaw, 4, "Z")
        sc.collection.objects.link(e); inst.append(e)
    vl = sc.view_layers[0]
    tmp = os.path.join(RAW, "_t%d" % os.getpid())
    res = {}

    def cut(a, k):
        return np.stack([a[(i // cols) * C:(i // cols + 1) * C, (i % cols) * C:(i % cols + 1) * C, :k] for i in range(n)])
    for ps in passes:
        pass_setup(ps, samples or args.samples)
        f = tmp + (".png" if ps == "color" else ".exr")
        sc.render.filepath = f
        t0_ = time.time()
        bpy.ops.render.render(write_still=True)
        PROF[ps] = round(time.time() - t0_, 1)
        res[ps] = cut(_load_img(f, W, H), 4)
    vl.material_override = None
    view_color()
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
    for e in inst:
        bpy.data.objects.remove(e)
    return res


def cam_px(p, yaw, px):
    """Dünya noktası (yön dönmüş) -> çapaya göre oyun pikseli."""
    q = Matrix.Rotation(yaw, 3, "Z") @ p
    return (q.dot(cam_x) * PX, -q.dot(cam_y) * PX)


PROF = {}
PT_NAMES = ["neck", "head", "chest", "waist", "al", "ar", "ll", "lr", "mz", "lz"]


def render_clip(ch, name, clip, C, px, samples=None, passes=("color", "aux")):
    """clip: {"poses": [(P, root, ground, gl)], "loop": bool, "dirs": [oyun-yerel açı...]} -> ham sözlük."""
    ts = time.time()
    poses = clip["poses"]
    Bs = [bake(ch, *p) for p in poses]
    n = len(Bs)
    if os.environ.get("COVER") and clip.get("cover"):       # önizleme: siper kutusu
        d0, th, hh = COVER_BOX[clip["cover"]]
        mt = bpy.data.materials.get("cov") or plain_mat("cov", (0.35, 0.3, 0.2), 0.9)
        for B in Bs:
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co = Vector((v.co.x * 1.3, -(d0 + th / 2) + v.co.y * th, (v.co.z + 0.5) * hh))
            me = bpy.data.meshes.new("cov"); bm.to_mesh(me); bm.free(); me.materials.append(mt)
            B.coll.objects.link(bpy.data.objects.new("cov", me))
    for i, B in enumerate(Bs):
        nx = Bs[i + 1] if i + 1 < n else (Bs[0] if clip.get("loop") else None)
        set_flow(B, nx)
        B.ao_pts = ao_samples(B)
    tb = time.time()
    yaws = [math.pi / 2 - math.radians(a + YAW_LOCAL) for a in clip["dirs"]]
    items = [(B, y) for y in yaws for B in Bs]
    out = None
    if ch.s.get("zombie"):
        passes = tuple(passes) + ("behind",)
    MAXC = 64 if C <= 260 else 24          # devlerin iri hücreleri tek seferde 5-6 GB bellek yer
    for i0 in range(0, len(items), MAXC):
        r_ = render_cells(items[i0:i0 + MAXC], C, px, passes, samples)
        if out is None:
            out = {k: [v] for k, v in r_.items()}
        else:
            for k, v in r_.items():
                out[k].append(v)
    out = {k: np.concatenate(v) for k, v in out.items()}
    if os.environ.get("PROF"):
        print("   bake %.1f render %.1f" % (tb - ts, time.time() - tb), PROF)
    nd = len(yaws)
    if clip.get("ao", True):
        ao = np.stack([ground_ao(B, y, C, px, None) for y in yaws for B in Bs])
        lift = clip.get("ao_k")
        if lift is not None:
            ao *= np.tile(np.array(lift, np.float32), nd)[:, None, None]
    else:
        ao = np.zeros((nd * n, C // 4, C // 4), np.float32)
    pt = np.full((nd * n, len(PT_NAMES), 2), 9999.0, np.float32)
    for di, y in enumerate(yaws):
        for i, B in enumerate(Bs):
            for j, q in enumerate(PT_NAMES):
                if q in B.pts:
                    pt[di * n + i, j] = cam_px(B.pts[q], y, px)
    for B in Bs:
        free(B)
    d = {"n": n, "nd": nd, "dirs": np.array(clip["dirs"], np.float32), "pt": pt, "ao": (ao * 255 + 0.5).astype(np.uint8), "C": C, "ss": px / PX,
         "loop": bool(clip.get("loop")), "extra": json.dumps(clip.get("meta", {}))}
    d["color"] = (np.clip(out["color"], 0, 1) * 255 + 0.5).astype(np.uint8)
    if "aux" in out:
        a_ = out["aux"]; msk = a_[..., 3] > 0.5
        r_ = np.where(msk[..., None], np.rint(a_[..., :2].astype(np.float64)), 0)
        f_ = np.floor(r_ / 1024.0); n_ = r_ - f_ * 1024.0
        d["aux"] = np.stack([np.where(msk, n_[..., 0] / 1023 * 255, 128), np.where(msk, n_[..., 1] / 1023 * 255, 128),
                             np.where(msk, np.clip(a_[..., 2], 0, 1) * 255, 0), msk * 255.0], -1).round().astype(np.uint8)
        mv = (f_ / 4095.0 - 0.5) * 4.0 * px
        d["flow"] = np.stack([np.where(msk, mv[..., 0], 0), np.where(msk, -mv[..., 1], 0), msk.astype(np.float32)], -1)[:, ::2, ::2].astype(np.float16)
    if "behind" in out:
        b_ = out["behind"]
        bv = b_[..., 0] * (b_[..., 3] > 0.5)
        if "aux" in d:
            bv = np.where(d["aux"][..., 2] >= 218, np.maximum(bv, np.clip(b_[..., 1], 0, 1)), bv)
        d["behind"] = (np.clip(bv, 0, 1) * 255 + 0.5).astype(np.uint8)
    return d


# oyunun yerel ekseni dünya ekseninden 40 derece dönük (front.json rot_deg): yerel açı a -> dünya a - 40
YAW_LOCAL = -40.0


def make_char(name, spec):
    for ob in list(bpy.data.objects):
        if ob not in KEEP:
            bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.images, bpy.data.textures, bpy.data.collections):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
    ch = Char2(name, spec)
    ch.k = spec.get("scale", 1.0)
    ch.rig = Rig(ch)
    if ch.gun is not None:
        ch.gun_def = GUNS[ch.gkind]
        for c_ in ch.ik:
            c_.influence = 0.0
    tag_limbs(ch)
    # kaynak nesneler yalnız değerlendirilir; görüntüye girmez
    src = bpy.data.collections.new("src"); sc.collection.children.link(src)
    for ob in list(sc.collection.objects):
        if ob not in KEEP:
            src.objects.link(ob); sc.collection.objects.unlink(ob)
    src.hide_render = True
    return ch


def _gun_parts(self, P):
    """Şarjör/fişek/pompa/sürgü parçalarını poz değerlerine göre yerleştir."""
    self._reset_parts()
    D = GUNS[self.gkind]
    g = P.get
    if self.slide is not None and g("gun.slide", 0.0) > 0:
        self.slide.matrix_basis = Matrix.Translation((0, 0.075 * g("gun.slide"), 0)) @ self.rest["slide"]
    if self.bolt is not None and g("gun.bolt", 0.0) > 0:
        st = g("gun.bolt"); piv = Vector(D["bolt_piv"])
        self.bolt.matrix_basis = (Matrix.Translation(piv + Vector((0, 0.06 * st, 0))) @ Matrix.Rotation(math.radians(-70 * min(1.0, st * 2)), 4, "Y")
                                  @ Matrix.Translation(-piv) @ self.rest["bolt"])
    w = g("gun.mag", 0.0)       # 1: şarjör sol elde
    tag = "shell" if self.shell is not None else ("mag" if self.mag is not None else None)
    if self.mag is not None:
        self.mag.hide_render = False
    if tag and w > 0.5 and self.rig.gunM is not None:
        held = getattr(self, tag); held.hide_render = False
        A_ = self.h.arm.matrix_world.inverted()
        hand = self.rig.H["hand_l"] + (self.rig.H["hand_l"] - self.rig.H["lowerarm_l"]).normalized() * 0.08
        G = self.rig.gunM
        rest = self.rest[tag]
        off = rest.to_translation() - Vector(D["well"])
        # silahın yerel uzayında: el konumuna taşı
        loc_ = G.inverted() @ hand
        held.matrix_basis = Matrix.Translation(loc_ + off) @ rest.to_3x3().to_4x4()
    elif self.shell is not None:
        self.shell.hide_render = True
    if g("gun.hide_mag", 0.0) > 0.5 and self.mag is not None and w <= 0.5:
        self.mag.hide_render = True


Char2.gun_parts = _gun_parts
