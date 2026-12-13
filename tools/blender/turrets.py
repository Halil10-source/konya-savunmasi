"""Otomatik silah yuvaları: ağır makineli tüfek (DŞK tipi, diz çökmüş nişancı) ve otomatik bomba atar
(AGS tipi, yere oturmuş nişancı). build_humans.py --turrets ile, onun ad alanında çalışır (Char, malzemeler, kamera).

Çıktı: <out>/turrets.png + turrets.json — satır = yön (16; 0 = doğu, saat yönünde 22.5°), sütun = 0 bekleme, 1 ateş (geri tepme).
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


def build_dshk(root):
    """Ağır makineli tüfek, gövde ekseni yerel -Y'ye bakar; pivot (0,0,0) dikme başı. Dönen: (gun_grp, grips, muzzle)."""
    M_ = tmats()
    H = 0.78
    tripod(root, H, 0.78, M_["olive"])
    gun = bpy.data.objects.new("gun", None); sc.collection.objects.link(gun); gun.parent = root
    gun.location = (0, 0, H)
    # beşik ve muylu
    box("cradle", (0.1, 0.32, 0.05), (0, 0.02, 0.01), M_["olive"], gun, 0.006)
    box("yoke_l", (0.02, 0.12, 0.12), (0.075, 0.0, 0.05), M_["olive"], gun, 0.004)
    box("yoke_r", (0.02, 0.12, 0.12), (-0.075, 0.0, 0.05), M_["olive"], gun, 0.004)
    tube("trunnion", 0.018, 0.18, (0, 0.0, 0.08), M_["steel"], gun, "X", 12)
    # gövde
    rec = bpy.data.objects.new("recoil", None); sc.collection.objects.link(rec); rec.parent = gun
    box("receiver", (0.12, 0.62, 0.16), (0, 0.06, 0.13), M_["steel"], rec, 0.008)
    box("feedcover", (0.13, 0.26, 0.05), (0, -0.04, 0.235), M_["steel"], rec, 0.006)
    tube("feedhinge", 0.012, 0.14, (0, 0.09, 0.235), M_["steel"], rec, "X", 10)
    box("backplate", (0.13, 0.04, 0.17), (0, 0.39, 0.13), M_["dark"], rec, 0.006)
    # dikey çatallı kabzalar ve kelebek tetik
    for sx in (-1, 1):
        box("grip_arm", (0.02, 0.1, 0.03), (sx * 0.055, 0.44, 0.1), M_["steel"], rec, 0.004)
        tube("grip", 0.018, 0.13, (sx * 0.075, 0.5, 0.1), M_["wood"], rec, "Z", 12)
    box("trigger", (0.08, 0.01, 0.04), (0, 0.47, 0.13), M_["steel"], rec, 0.002)
    # nişangâh: arka merdiven gez, ön arpacık
    box("rear_sight", (0.04, 0.04, 0.07), (0, 0.24, 0.245), M_["dark"], rec, 0.003)
    box("rear_leaf", (0.03, 0.01, 0.06), (0, 0.24, 0.3), M_["dark"], rec, 0.002)
    # namlu: soğutma kanatlı kısım + düz namlu + namlu freni
    tube("barrel", 0.024, 1.08, (0, -0.79, 0.13), M_["steel"], rec, "Y", 16)
    for k in range(18):
        tube("fin", 0.044, 0.011, (0, -0.3 - k * 0.026, 0.13), M_["steel"], rec, "Y", 18)
    tube("fin_core", 0.03, 0.47, (0, -0.52, 0.13), M_["dark"], rec, "Y", 16)
    tube("gas_tube", 0.014, 0.55, (0, -0.55, 0.075), M_["steel"], rec, "Y", 10)
    box("gas_block", (0.04, 0.05, 0.08), (0, -0.82, 0.1), M_["steel"], rec, 0.004)
    box("front_sight", (0.012, 0.02, 0.07), (0, -0.86, 0.19), M_["dark"], rec, 0.002)
    tube("brake", 0.042, 0.12, (0, -1.38, 0.13), M_["dark"], rec, "Y", 16)
    for sx in (-1, 1):
        box("brake_port", (0.012, 0.05, 0.05), (sx * 0.038, -1.38, 0.13), M_["steel"], rec, 0.002)
    tube("carry", 0.012, 0.16, (0, -0.15, 0.3), M_["steel"], rec, "Y", 8)
    # sol yanda cephane kutusu ve fişek şeridi
    box("ammo_box", (0.14, 0.3, 0.22), (0.17, -0.04, 0.02), M_["green"], rec, 0.008)
    box("ammo_lid", (0.15, 0.31, 0.02), (0.17, -0.04, 0.14), M_["green"], rec, 0.004)
    tube("ammo_handle", 0.008, 0.1, (0.17, -0.04, 0.165), M_["steel"], rec, "Y", 8)
    for i in range(7):
        t = i / 6
        x = 0.16 - t * 0.1; z = 0.15 + math.sin(t * math.pi) * 0.04 + t * 0.06
        tube("round", 0.0075, 0.11, (x, -0.04, z), M_["brass"], rec, "Y", 8)
        tube("tip", 0.0075, 0.03, (x, -0.11, z), M_["dark"], rec, "Y", 8, r2=0.002)
    grips = (Vector((-0.075, 0.5, H + 0.1)), Vector((0.075, 0.5, H + 0.1)))
    return gun, rec, grips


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
    box("sight_mount", (0.04, 0.08, 0.06), (0.12, 0.12, 0.2), M_["dark"], rec, 0.004)
    tube("sight_body", 0.03, 0.2, (0.15, 0.1, 0.27), M_["dark"], rec, "Y", 14)
    tube("sight_eye", 0.026, 0.06, (0.15, 0.22, 0.27), M_["rubber"], rec, "Y", 14)
    tube("sight_lens", 0.027, 0.005, (0.15, -0.005, 0.27), M_["glass"], rec, "Y", 14)
    grips = (Vector((-0.09, 0.41, H + 0.1)), Vector((0.09, 0.41, H + 0.1)))
    return gun, rec, grips


CREW = {"gender": 1, "muscle": 0.6, "weight": 0.5, "skin": SK_MED, "shirt": ("rough_linen", (0.2, 0.22, 0.13)),
        "pants": ("ribbed_corduroy", (0.16, 0.16, 0.11)), "boots": (0.035, 0.03, 0.025), "boot_top": 0.24, "belt": True, "sleeve": "roll",
        "helmet": (0.16, 0.18, 0.11), "vest": ("caban", (0.12, 0.13, 0.085)), "gloves": (0.07, 0.065, 0.055),
        "hair": ((0.05, 0.04, 0.03), "short"), "beard": (0.06, 0.045, 0.035), "seed": 5}


def crew_pose(ch, kind, fire):
    h = ch.h
    h.reset_pose()
    h.rot("upperarm_l", y=-4); h.rot("upperarm_r", y=4)
    for side in ("l", "r"):
        for f in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                h.rot("%s_%s_%s" % (f, k, side), x=-40)
    if kind == "mg":
        # sağ diz yerde, sol ayak önde; gövde öne eğik, omuzlar kabzaların arkasında
        h.move("pelvis", dz=-0.43, dy=0.02)
        h.rot("thigh_l", x=-82, y=6); h.rot("calf_l", x=88); h.rot("foot_l", x=-6)
        h.rot("thigh_r", x=-8, y=-4); h.rot("calf_r", x=112); h.rot("foot_r", x=40)
        h.rot("spine_01", x=10); h.rot("spine_02", x=10); h.rot("spine_03", x=4 + (-3 if fire else 0))
        h.rot("neck_01", x=-4); h.rot("head", x=-6)
    else:
        # yere oturmuş, dizler kalkık, bacaklar sehpanın iki yanında
        h.move("pelvis", dz=-0.8, dy=0.02)
        h.rot("thigh_l", x=-80, y=-18); h.rot("calf_l", x=95); h.rot("foot_l", x=-20)
        h.rot("thigh_r", x=-80, y=18); h.rot("calf_r", x=95); h.rot("foot_r", x=-20)
        h.rot("spine_01", x=14); h.rot("spine_02", x=14); h.rot("spine_03", x=8 + (-3 if fire else 0))
        h.rot("neck_01", x=4); h.rot("head", x=4)


def render_turrets():
    out = {}
    tmp = os.path.join(args.out, "_tmp"); os.makedirs(tmp, exist_ok=True)
    fpx = int(160 * (args.pmul if args.preview else 1))
    world_px = fpx / (args.ss * (args.pmul if args.preview else 1))
    anchor = (0.5, 0.62)
    sc.render.resolution_x = fpx; sc.render.resolution_y = fpx
    cam.data.ortho_scale = world_px / PX
    off_x = (0.5 - anchor[0]) * world_px / PX
    off_y = (anchor[1] - 0.5) * world_px / PX
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    cam.matrix_world = Matrix.Translation(cam_x * off_x + cam_y * off_y + cam_z * 30.0) @ rot.to_4x4()
    dirs = [args.dir] if args.preview else list(range(ND))
    sheets = {}
    for kind in ("mg", "agl"):
        for ob in list(bpy.data.objects):
            if ob not in KEEP:
                bpy.data.objects.remove(ob, do_unlink=True)
        ch = Char("crew_" + kind, dict(CREW, seed=5 if kind == "mg" else 9))
        arm = ch.h.arm
        root = bpy.data.objects.new("troot", None); sc.collection.objects.link(root)
        root.parent = arm
        gun, rec, grips = (build_dshk if kind == "mg" else build_ags)(root)
        # nişancı kabzaların arkasında: iskelet orijini geriye (+Y) kaydırılır -> silah önde
        back = 0.86 if kind == "mg" else 0.78
        root.location = (0, -back, 0)
        # eller kabzalarda (IK)
        tg = []
        for side, gp in (("r", grips[0]), ("l", grips[1])):
            t = bpy.data.objects.new("grip_" + side, None); sc.collection.objects.link(t)
            t.parent = rec
            t.location = gp - Vector((0, 0, gun.location.z))
            pole = bpy.data.objects.new("pole_" + side, None); sc.collection.objects.link(pole)
            pole.parent = arm
            sx = -1 if side == "r" else 1
            pole.location = (sx * 0.7, -back * 0.2, 0.2 if kind == "mg" else 0.0)
            c = arm.pose.bones["lowerarm_" + side].constraints.new("IK")
            c.target = t; c.chain_count = 2; c.pole_target = pole; c.pole_angle = math.radians(-90); c.use_tail = True
        rows = len(dirs)
        buf = np.zeros((rows * fpx, 2 * fpx, 4), np.float32)
        nbuf = np.zeros((rows * fpx, 2 * fpx, 4), np.float32) if not args.nonormals else None
        for fi, fire in enumerate((False, True)):
            crew_pose(ch, kind, fire)
            rec.location = (0, 0.035 if fire else 0.0, 0)
            for ri, d in enumerate(dirs):
                yaw = -math.radians(d * 360.0 / ND)
                face = yaw + math.pi / 2
                # silahın pivotu sprite'ın çapası: iskeleti pivotun arkasına koy
                R4 = Euler((0, 0, face)).to_matrix().to_4x4()
                arm.matrix_world = R4 @ Matrix.Translation((0, back, 0))
                p = os.path.join(tmp, "%s_%d_%d.png" % (kind, d, fi))
                render_to(p)
                buf[ri * fpx:(ri + 1) * fpx, fi * fpx:(fi + 1) * fpx] = load_px(p, fpx)
                if nbuf is not None:
                    vl = sc.view_layers[0]
                    vl.material_override = nmat
                    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
                    smp = sc.cycles.samples; sc.cycles.samples = 4; sc.cycles.use_denoising = False
                    render_to(p)
                    nbuf[ri * fpx:(ri + 1) * fpx, fi * fpx:(fi + 1) * fpx] = load_px(p, fpx)
                    vl.material_override = None
                    view_color(); sc.cycles.samples = smp; sc.cycles.use_denoising = True
        sheets[kind] = (buf, nbuf)
        print("TURRET", kind, flush=True)
    # iki sayfayı alt alta tek atlasa koy
    tag = "_preview" if args.preview else ""
    W = 2 * fpx
    full = np.concatenate([sheets["mg"][0], sheets["agl"][0]], axis=0)
    save_sheet(full, os.path.join(args.out, "turrets" + tag + ".png"))
    if not args.nonormals:
        save_sheet(np.concatenate([sheets["mg"][1], sheets["agl"][1]], axis=0), os.path.join(args.out, "turrets" + tag + "_n.png"))
    if not args.preview:
        meta = {"scale": args.ss, "frames": {}}
        for ki, kind in enumerate(("mg", "agl")):
            for d in range(ND):
                for fi, fn in enumerate(("", "f")):
                    y = (ki * ND + d) * fpx
                    meta["frames"]["%s%s_%d" % (kind, ("_" + fn) if fn else "", d)] = {
                        "rect": [fi * fpx, y, fpx, fpx], "anchor": [anchor[0] * fpx, anchor[1] * fpx]}
        meta["dirs"] = ND
        json.dump(meta, open(os.path.join(args.out, "turrets.json"), "w"), indent=0)


render_turrets()
