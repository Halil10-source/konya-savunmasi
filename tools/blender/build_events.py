"""Sabah olayı kartlarının resimleri (assets/ui/events/<ad>.webp). build_humans.py --events ile, onun ad alanında çalışır.

Her sahne: Polyhaven'ın 8k düz panoramasından kamera karesi (gerçek mekân) + aynı panoramanın 1k HDR'ı ile aydınlanan 3B
karakter ve eşya. Yer gölgesi gölge yakalayıcıyla düşer; gece sahnelerinde mekân, kameradan izdüşürülmüş vekil yüzeylerle
sahnedeki lambadan ışık alır. İkisi numpy'da birleştirilip aynı renk ayarından geçer.
Sahne tanımları: events_scenes.py. Kullanım: build_humans.py --out DIR --events --only yabanci,hekim [--samples 64]
"""
from PIL import Image as PILImage
from scipy.ndimage import map_coordinates, gaussian_filter
PILImage.MAX_IMAGE_PIXELS = None
EW, EH = 1440, 448
if os.environ.get("ES"):          # hızlı deneme ölçeği (ör. 0.5)
    EW, EH = int(EW * float(os.environ["ES"])), int(EH * float(os.environ["ES"]))
PLATES = os.path.join(TEX, "plates")
EOUT = os.path.join(args.out, "events"); os.makedirs(EOUT, exist_ok=True)


# ---------------------------------------------------------------- mekân: panoramadan kare
_PL = {}


def pano(name):
    if name not in _PL:
        _PL.clear()
        _PL[name] = np.asarray(PILImage.open(os.path.join(PLATES, name + ".jpg")).convert("RGB"))
    return _PL[name]


def plate(name, yaw, pitch, fov, blur=0.0):
    a = pano(name); h, w = a.shape[:2]; f = EW / 2 / math.tan(math.radians(fov / 2))
    x, y = np.meshgrid(np.arange(EW) - EW / 2 + 0.5, EH / 2 - 0.5 - np.arange(EH))
    v = np.stack([x / f, y / f, np.ones_like(x)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True)
    p = math.radians(pitch)
    Y = v[..., 1] * math.cos(p) + v[..., 2] * math.sin(p); Z = v[..., 2] * math.cos(p) - v[..., 1] * math.sin(p)
    u = (np.degrees(np.arctan2(v[..., 0], Z)) + yaw) / 360 * w + w / 2; t = (0.5 - np.arcsin(np.clip(Y, -1, 1)) / math.pi) * h
    o = np.stack([map_coordinates(a[..., c], [t, u % w], order=1, mode="wrap", output=np.float32) for c in range(3)], -1) / 255.0
    return gaussian_filter(o, (blur, blur, 0)) if blur else o


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lum(a):
    return a @ np.array([0.30, 0.59, 0.11], a.dtype)


def grid():
    y, x = np.mgrid[0:EH, 0:EW].astype(np.float32)
    return x / EW, y / EH


def fbm2(seed, sx=4, sy=2, oct_=5):
    """0..1 arası yumuşak gürültü (sis, duman, leke)."""
    r = np.random.default_rng(seed); o = np.zeros((EH, EW), np.float32); k = 1.0; tot = 0.0
    for i in range(oct_):
        gx, gy = sx * 2 ** i + 3, sy * 2 ** i + 3
        n = r.random((gy, gx)).astype(np.float32); yy, xx = np.mgrid[0:EH, 0:EW].astype(np.float32)
        o += k * map_coordinates(n, [yy / EH * (gy - 3) + 1, xx / EW * (gx - 3) + 1], order=3, mode="nearest"); tot += k; k *= 0.5
    return np.clip(o / tot, 0, 1)


def over(bg, fg):
    """fg: RGBA (düz alfa)."""
    a = fg[..., 3:4]
    return bg * (1 - a) + fg[..., :3] * a


def finish(name, im, gain=1.0, gamma=1.0, sat=1.0, tint=(1, 1, 1), vig=0.5, contrast=0.0, grain=0.010, black=0.0):
    x, y = grid()
    im = np.clip(im, 0, None) * gain
    l = lum(im)[..., None]; im = l + (im - l) * sat
    im = np.clip(im, 0, 1) ** gamma * np.array(tint, np.float32)
    if contrast:
        im = im * (1 - contrast) + contrast * (im * im * (3 - 2 * np.clip(im, 0, 1)))
    im *= (1 - vig * np.clip(((x - 0.5) ** 2 * 1.1 + (y - 0.48) ** 2 * 0.9) * 2.0, 0, 1))[..., None]
    g = np.random.default_rng(3).normal(0, 1, (EH, EW)).astype(np.float32); g = gaussian_filter(g, 0.6) * 1.8
    im = im + (g * grain)[..., None] * (0.4 + np.sqrt(np.clip(lum(im), 0, 1)))[..., None]
    im = black + (1 - black) * im
    f = os.path.join(EOUT, name + ".png")
    PILImage.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f)
    print("OLAY", name, flush=True)


# ---------------------------------------------------------------- sahne kurulumu
ecam = bpy.data.objects.new("ecam", bpy.data.cameras.new("ecam")); sc.collection.objects.link(ecam); KEEP.add(ecam)
SCN = {}
LAST = {}


def scene_begin(pitch=0.0, fov=50.0, h=1.6, pos=(0, 0), yaw=0.0, dof=None, fstop=2.8):
    """Kamera (0,0,h)'de, +Y'ye bakar. Panorama karesiyle aynı pitch/fov verilir. yaw: kamera sağa döner (derece)."""
    sun.hide_render = True
    c = ecam.data; c.type = "PERSP"; c.sensor_fit = "HORIZONTAL"; c.angle = math.radians(fov); c.clip_start = 0.02; c.clip_end = 2000
    ecam.location = (pos[0], pos[1], h); ecam.rotation_euler = (math.radians(90 + pitch), 0, -math.radians(yaw))
    c.dof.use_dof = dof is not None
    if dof:
        c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    sc.camera = ecam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = EW, EH, 100
    SCN.update(fov=fov, pitch=pitch)


def env(name, yaw, strength=1.0, tint=(1, 1, 1), sat=1.0):
    """Aydınlatma: aynı panoramanın HDR'ı; panorama karesinin ortası +Y'ye gelir."""
    t = world.node_tree; t.nodes.clear(); nb = NB(world)
    out = nb.node("ShaderNodeOutputWorld"); bg = nb.node("ShaderNodeBackground", i_Strength=strength); nb.link(bg.outputs[0], out.inputs[0])
    if name is None:
        bg.inputs[0].default_value = (*tint, 1); return
    tc = nb.node("ShaderNodeTexCoord"); mp = nb.node("ShaderNodeMapping"); mp.vector_type = "POINT"
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(-yaw - 90)); nb.link(tc.outputs["Generated"], mp.inputs[0])
    im = nb.node("ShaderNodeTexEnvironment"); im.image = bpy.data.images.load(os.path.join(TEX, "hdri", name + ".hdr"), check_existing=True); nb.link(mp.outputs[0], im.inputs[0])
    hs = nb.node("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; nb.link(im.outputs[0], hs.inputs["Color"])
    mx = nb.node("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"; nb.link(hs.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = tint
    nb.link(mx.outputs[0], bg.inputs[0])


def lamp(kind, loc, energy, col=(1, 1, 1), size=0.1, aim=None, spot=60.0, blend=0.4, vis=False):
    d = bpy.data.lights.new("l", kind); d.energy = energy; d.color = col
    if kind == "SUN":
        d.angle = math.radians(size)
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size = math.radians(spot); d.spot_blend = blend
    ob = bpy.data.objects.new("l", d); sc.collection.objects.link(ob); ob.location = loc
    if aim is not None:
        ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = vis
    return ob


def catcher(size=60.0, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, size / 2 - 5, z)); ob = bpy.context.object
    ob.data.materials.append(plain_mat("gr_c", (0.18, 0.17, 0.16), 0.95, nz=0.0, bumpv=0.0)); ob.is_shadow_catcher = True
    return ob


def quad(pts, mat):
    me = bpy.data.meshes.new("q"); me.from_pydata([tuple(p) for p in pts], [], [tuple(range(len(pts)))]); me.materials.append(mat)
    ob = bpy.data.objects.new("q", me); sc.collection.objects.link(ob)
    return ob


def proj_mat(name, img, k=0.8, amb=0.0, rough=0.85, gloss=0.0, bump=0.0):
    """Mekân karesi, vekil yüzeye pencere koordinatıyla yapışır; sahnedeki lambadan ışık alır. amb: kendi ışığının payı."""
    h, w = img.shape[:2]
    bi = bpy.data.images.new(name, w, h, float_buffer=False); bi.colorspace_settings.name = "sRGB"
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(img, 0, 1)[::-1]; bi.pixels.foreach_set(px.ravel()); bi.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); nb = NB(m)
    tc = nb.node("ShaderNodeTexCoord"); im = nb.node("ShaderNodeTexImage"); im.image = bi; im.extension = "EXTEND"; nb.link(tc.outputs["Window"], im.inputs[0])
    b = nb.node("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = 0.2 + gloss
    mx = nb.node("ShaderNodeVectorMath"); mx.operation = "SCALE"; nb.link(im.outputs[0], mx.inputs[0]); mx.inputs[3].default_value = k; nb.link(mx.outputs[0], b.inputs["Base Color"])
    if bump:
        bw = nb.node("ShaderNodeRGBToBW"); nb.link(im.outputs[0], bw.inputs[0]); bp = nb.node("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.03
        nb.link(bw.outputs[0], bp.inputs["Height"]); nb.link(bp.outputs[0], b.inputs["Normal"])
    if amb:
        nb.link(im.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = amb
    o = nb.node("ShaderNodeOutputMaterial"); nb.link(b.outputs[0], o.inputs[0])
    return m


def pbr(name, asset, size=1.0, tint=(1, 1, 1), rough_mul=1.0, metal=0.0, bump=0.4, sat=1.0, dirt=0.3, wet=0.0, coord="Object", rot=(0, 0, 0)):
    """Taranmış doku, kutu izdüşümü (nesne ya da dünya koordinatı, metre)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); nb = NB(m); d = os.path.join(TEX, asset)
    tc = nb.node("ShaderNodeTexCoord"); mp = nb.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3; mp.inputs["Rotation"].default_value = rot; nb.link(tc.outputs[coord], mp.inputs[0])

    def im(s, cs):
        f = next((os.path.join(d, s + e) for e in (".jpg", ".png") if os.path.exists(os.path.join(d, s + e))), None)
        if f is None:
            return None
        n = nb.node("ShaderNodeTexImage"); n.projection = "BOX"; n.projection_blend = 0.25; n.image = bpy.data.images.load(f, check_existing=True); n.image.colorspace_settings.name = cs; nb.link(mp.outputs[0], n.inputs[0])
        return n.outputs[0]
    c = im("diff", "sRGB"); hs = nb.node("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; nb.link(c, hs.inputs["Color"])
    mx = nb.node("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"; nb.link(hs.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = tint; col = mx.outputs[0]
    nz = nb.noise(tc.outputs[coord], 1.3, 5.0, 0.62)
    if dirt:
        r = nb.node("ShaderNodeMapRange"); nb.link(nz, r.inputs[0]); r.inputs[1].default_value = 0.35; r.inputs[2].default_value = 0.7; r.inputs[3].default_value = 1.0; r.inputs[4].default_value = 1.0 - dirt
        m2 = nb.node("ShaderNodeVectorMath"); m2.operation = "SCALE"; nb.link(col, m2.inputs[0]); nb.link(r.outputs[0], m2.inputs[3]); col = m2.outputs[0]
    b = nb.node("ShaderNodeBsdfPrincipled"); nb.link(col, b.inputs["Base Color"]); b.inputs["Metallic"].default_value = metal
    ro = im("rough", "Non-Color"); rv = nb.math("MULTIPLY", ro, rough_mul) if ro is not None else None
    if wet:
        w = nb.node("ShaderNodeMapRange"); nb.link(nz, w.inputs[0]); w.inputs[1].default_value = 0.62 - 0.3 * wet; w.inputs[2].default_value = 0.72 - 0.3 * wet; w.inputs[3].default_value = 1.0; w.inputs[4].default_value = 0.06
        rv = nb.math("MULTIPLY", rv, w.outputs[0]) if rv is not None else w.outputs[0]
    if rv is not None:
        nb.link(rv, b.inputs["Roughness"])
    h = im("disp", "Non-Color")
    if h is None:
        h = c
    if bump:
        bp = nb.node("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.02 * size; nb.link(h, bp.inputs["Height"]); nb.link(bp.outputs[0], b.inputs["Normal"])
    o = nb.node("ShaderNodeOutputMaterial"); nb.link(b.outputs[0], o.inputs[0])
    return m


_MD = {}


def model(name, part=None):
    key = (name, part)
    if key in _MD and _MD[key][0].name in bpy.data.collections:
        return _MD[key]
    d = os.path.join(TEX, "models", name); before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(d, next(f for f in os.listdir(d) if f.endswith(".gltf"))))
    new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    co = bpy.data.collections.new("lib_" + name); co.use_fake_user = True; P = []
    for o in new:
        if o.type != "MESH" or (part and not re.search(part, o.name)):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            continue
        M_ = o.matrix_world.copy(); o.parent = None; o.matrix_world = M_
        for c in list(o.users_collection):
            c.objects.unlink(o)
        co.objects.link(o); P += [M_ @ Vector(c) for c in o.bound_box]; KEEP.add(o)
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    co.instance_offset = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)); _MD[key] = (co, hi - lo)
    return _MD[key]


def put(name, loc, rz=0.0, tilt=(0, 0), scale=1.0, part=None):
    co, _ = model(name, part)
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = co; sc.collection.objects.link(e)
    e.location = loc; e.scale = (scale,) * 3 if not isinstance(scale, tuple) else scale
    e.rotation_euler = (Matrix.Rotation(math.radians(rz), 3, "Z") @ Euler((math.radians(tilt[0]), math.radians(tilt[1]), 0)).to_matrix()).to_euler()
    return e


def tube(pts, r, mat, seg=10, cyc=False, res=8):
    cu = bpy.data.curves.new("t", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1); sp.points[i].radius = 1.0
    sp.use_endpoint_u = not cyc; sp.use_cyclic_u = cyc; sp.order_u = min(4, len(pts)); cu.resolution_u = res; cu.bevel_depth = r; cu.bevel_resolution = seg // 3; cu.use_fill_caps = True
    ob = bpy.data.objects.new("t", cu); sc.collection.objects.link(ob); cu.materials.append(mat)
    return ob


def boxo(loc, dims, mat, rz=0.0, tilt=(0, 0), bev=0.006, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); ob = bpy.context.object; ob.scale = dims; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.location = loc; ob.rotation_euler = (Matrix.Rotation(math.radians(rz), 3, "Z") @ Euler((math.radians(tilt[0]), math.radians(tilt[1]), 0)).to_matrix()).to_euler(); ob.data.materials.append(mat)
    if bev:
        b = ob.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = seg
    return ob


# ---------------------------------------------------------------- insanlar
def yawm(x, y, rz, z=0.0):
    """rz: 0 kameraya bakar, + saat yönünün tersine (yukarıdan)."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, "Z")


def person(spec, P, root, face=None, name="p", sub=1, ground=True, extra=None):
    """Karakteri kur, pozla ve yakın çekime hazırla. face: portraits.FACE anahtarı -> gerçek saçlı, ince işlenmiş yüz."""
    base = dict(SPECS[spec]) if isinstance(spec, str) else dict(spec)
    base.update(extra or {})
    F = FACE[face] if face else None
    if F:
        base.update(hair=None, beard=None, hat=None, helmet=None, extra=list(base.get("extra", ())) + F["extra"], age=F["age"])
        if F.get("race"):
            base["race"] = F["race"]
    ch = make_char(spec if isinstance(spec, str) else name, base)
    B = bake(ch, P, root, False, 0.0)
    if ground:          # ayak tabanı kök yüksekliğine
        dz = root.translation.z - B.minz
        for ob in B.coll.objects:
            ob.matrix_world = Matrix.Translation((0, 0, dz)) @ ob.matrix_world
        B.pts = {k: v + Vector((0, 0, dz)) for k, v in B.pts.items()}
    else:
        dz = 0.0
    obs = dict(zip(B.keys, list(B.coll.objects)))
    for k, o in obs.items():
        if F and any(q in k for q in ("_brow", "_iris")):
            B.coll.objects.unlink(o); continue
        if "_scarf" in k:
            md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = 2
            tx = bpy.data.textures.new("kir", "CLOUDS"); tx.noise_scale = 0.035; tx.noise_depth = 3
            md = o.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = 0.010; md.mid_level = 0.5
        elif any(q in k for q in ("_shirt", "_vest", "_coat", "_jacket", "_pants")):
            md = o.modifiers.new("y", "SMOOTH"); md.factor = 0.5; md.iterations = 2
            md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = sub + 1
            for ns, st in ((0.16, 0.020), (0.05, 0.007)):       # kumaş kırışığı: geniş kıvrım + ince buruşukluk
                tx = bpy.data.textures.new("kiris", "MARBLE" if ns > 0.1 else "CLOUDS"); tx.noise_scale = ns
                if ns > 0.1:
                    tx.turbulence = 9; tx.noise_depth = 2; tx.marble_type = "SHARP"
                md = o.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = st; md.mid_level = 0.5; md.texture_coords = "GLOBAL"
        elif "body" in k:
            md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = sub
    if F:
        bi = max((j for j, k in enumerate(B.keys) if "body" in k), key=lambda j: len(B.V[j])); me = B.meshes[bi]
        H = _Head(ch, me); V = B.V[bi].copy(); V[:, 2] += dz
        top = H.R[:, 2] > H.ez; M = _rigid(H.R[top].astype(float), V[top].astype(float)); F = dict(F, ez=H.ez, ey=H.ey); rng = np.random.default_rng(zlib.crc32(face.encode()) & 0xffff)
        for m in me.materials:
            _skin(m, F)
        _eyes(B, ch, H, M); kind, col = F["hat"]
        zr = {"beanie": _beanie, "helmet": _helmet, "cap": _cap}[kind](B, H, col, M, rng) if kind else (lambda a: H.top + 0.02)
        _coif(B, ch, H, F, M, zr, rng)
        if not kind:        # şapkasız: bütün tepe, geriye taranmış sık saç
            C = H.C; ax = np.abs(C[:, 0]); fz = H.ez + 0.058 - 0.022 * np.clip((ax - 0.035) / 0.03, 0, 1)
            ms = (C[:, 2] > H.ez - 0.03) & ((C[:, 2] > fz) | (C[:, 1] > H.ey + 0.075)) & ~((np.abs(C[:, 1] - H.ey - 0.098) < 0.024) & (C[:, 2] < H.ez + 0.012) & (ax > 0.072))
            p, n = _scatter(H.R, H.N, H.T, ms, 52000, rng); d = np.stack([p[:, 0] * 5, np.full(len(p), 1.0), np.where(p[:, 2] > H.ez + 0.06, 0.25, -0.7)], 1)
            _strands(B, "sac2", _grow(p, n, d, np.full(len(p), F.get("top", 0.034)), 8, rng, 0.35, 0.30, 0.1, 900), 0.00011, _strand_mat("sac2", F["hair"][0], F["grey"]), M)
    LAST.update(ch=ch, dz=dz, obs=obs)
    for ob in B.coll.objects:
        KEEP.add(ob)
        sc.collection.objects.link(ob)
    return B


def reset_keep():
    KEEP.clear(); KEEP.update({sun, cam, ecam})
    for ob in list(bpy.data.objects):
        if ob not in KEEP:
            bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    _MD.clear()


def blur_part(ob):
    return ob


# ---------------------------------------------------------------- render
def shoot(samples=None, exposure=0.0, look="AgX - Medium High Contrast", film=True):
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = look; sc.view_settings.exposure = exposure
    sc.cycles.samples = samples or args.samples; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3; sc.cycles.transparent_max_bounces = 16; sc.cycles.transmission_bounces = 6
    sc.render.film_transparent = film; sc.render.use_persistent_data = False; sc.view_layers[0].material_override = None
    sc.cycles.adaptive_threshold = 0.02
    f = os.path.join(EOUT, "_t%d.png" % os.getpid()); sc.render.filepath = f; sc.render.image_settings.color_depth = "16"
    t = time.time(); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = "Non-Color"; a = np.empty(EW * EH * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(f); sc.render.image_settings.color_depth = "8"
    print("  render %.0f sn" % (time.time() - t), flush=True)
    return a.reshape(EH, EW, 4)[::-1].copy()


def depth(far=100.0):
    """Kameradan uzaklık (m) ve kaplama."""
    m = bpy.data.materials.get("_depth")
    if m is None:
        def bd(nb, t):
            c = nb.node("ShaderNodeCameraData"); v = nb.math("DIVIDE", c.outputs["View Distance"], far); e = nb.node("ShaderNodeEmission"); nb.link(v, e.inputs[0]); o = nb.node("ShaderNodeOutputMaterial"); nb.link(e.outputs[0], o.inputs[0])
        m = _emit_mat("_depth", bd)
    vl = sc.view_layers[0]; vl.material_override = m; sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
    s0, d0, w0 = sc.cycles.samples, sc.cycles.use_denoising, world.node_tree.nodes; sc.cycles.samples = 4; sc.cycles.use_denoising = False
    hid = [o for o in sc.collection.all_objects if o.is_shadow_catcher or o.type == "LIGHT"]
    for o in hid:
        o.hide_render = True
    f = os.path.join(EOUT, "_d%d.png" % os.getpid()); sc.render.filepath = f; sc.render.image_settings.color_depth = "16"; sc.render.film_transparent = True
    bpy.ops.render.render(write_still=True)
    for o in hid:
        o.hide_render = False
    im = bpy.data.images.load(f); im.colorspace_settings.name = "Non-Color"; a = np.empty(EW * EH * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(f)
    vl.material_override = None; sc.cycles.samples, sc.cycles.use_denoising = s0, d0; sc.render.image_settings.color_depth = "8"
    a = a.reshape(EH, EW, 4)[::-1]
    return np.where(a[..., 3] > 0.02, a[..., 0] * far, far), a[..., 3].copy()


import re
exec(compile(open(os.path.join(_here, "events_scenes.py")).read(), "events_scenes.py", "exec"))
for n_ in (only or list(SCENES)):
    t_ = time.time(); reset_keep(); SCENES[n_](n_); print("OLAY %s %.0f sn" % (n_, time.time() - t_), flush=True)
