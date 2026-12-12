"""Sahnelerde ortak kullanılan ayrıntılı nesneler: araçlar, fenerler, ağaçlar, variller, enkaz.
Ölçüler metre cinsinden verilir, PX ile piksele çevrilir. Kullanan betik MAT, LIGHTS, OBST sözlük/listelerini verir.
"""
from common import *

MAT, LIGHTS, OBST = {}, [], []
FX = []      # oyunda canlandırılacak noktalar: {"kind": fire/lamp/smoke, "p": [x, y, z], "s": boyut}


def bind(mat, lights, obst, fx=None):
    global MAT, LIGHTS, OBST, FX
    MAT, LIGHTS, OBST = mat, lights, obst
    if fx is not None:
        FX = fx


def m(v):
    return v * PX


def _extrude_profile(name, prof, w, x, y, rot, mat, mats=None, face_mat_fn=None, z0=0.0):
    """prof: (l, z) metre çokgeni (yan profil), genişlik w metre boyunca yerel y'de çekilir."""
    cs, sn = math.cos(rot), math.sin(rot)
    vs = []
    for side in (-0.5, 0.5):
        for (l, z) in prof:
            lx, ly = m(l), m(side * w)
            vs.append(tuple(g2b(x + lx * cs - ly * sn, y + lx * sn + ly * cs, m(z) + z0)))
    n = len(prof)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    fm = None
    if face_mat_fn:
        fm = [0, 0] + [face_mat_fn(i) for i in range(n)]
    return mesh_from(name, vs, faces, mat, mats=mats, face_mats=fm)


def make_car(x, y, rot, colr, state="ok", length=4.4, width=1.75, seed=0, lights_on=False):
    """Sedan: alt gövde profili + daraltılmış kabin, camlar, tamponlar, farlar, jantlı tekerlekler.
    state: ok / wreck (kirli, camları kırık, bir tekerlek yatık) / burnt (yanmış, alev)."""
    rs = random.Random(seed)
    L, W = length, width
    body_mat = MAT["charred"] if state == "burnt" else MAT["carpaint"]
    cs, sn = math.cos(rot), math.sin(rot)

    def at(l, w_):
        lx, ly = m(l), m(w_)
        return x + lx * cs - ly * sn, y + lx * sn + ly * cs
    tilt = rs.uniform(-0.03, 0.03) if state != "ok" else 0.0
    h0 = 0.18 if state != "burnt" else 0.08
    prof = [(-L / 2, h0 + 0.18), (-L / 2 + 0.05, h0 + 0.55), (-L / 2 + 0.9, h0 + 0.62), (L / 2 - 1.1, h0 + 0.62),
            (L / 2 - 0.05, h0 + 0.5), (L / 2, h0 + 0.2), (L / 2 - 0.1, h0), (L / 2 - 0.55, h0),
            (L / 2 - 0.6, h0 + 0.3), (L / 2 - 1.15, h0 + 0.3), (L / 2 - 1.2, h0), (-L / 2 + 1.2, h0),
            (-L / 2 + 1.15, h0 + 0.3), (-L / 2 + 0.6, h0 + 0.3), (-L / 2 + 0.55, h0), (-L / 2 + 0.1, h0)]
    b = _extrude_profile("carbody", prof, W, x, y, rot, body_mat)
    b.color = (*colr, 1)
    md = b.modifiers.new("bv", "BEVEL"); md.width = 0.05; md.segments = 3; md.limit_method = "ANGLE"
    for p in b.data.polygons:
        p.use_smooth = True
    gh = [(-L / 2 + 0.95, h0 + 0.62), (-L / 2 + 1.35, h0 + 1.05), (L / 2 - 1.85, h0 + 1.05), (L / 2 - 1.15, h0 + 0.62)]
    glass = MAT["glass_broken"] if state == "wreck" else MAT["glass"]
    if state == "burnt":
        glass = MAT["charred"]
    cab = _extrude_profile("cabin", gh, W * 0.84, x, y, rot, body_mat, mats=[body_mat, glass],
                           face_mat_fn=lambda i: 0 if i == 1 else 1)
    cab.data.polygons[0].material_index = 1; cab.data.polygons[1].material_index = 1
    cab.color = (*colr, 1)
    md = cab.modifiers.new("bv", "BEVEL"); md.width = 0.04; md.segments = 2
    # kapı çizgileri ve kolları (yalnız kameraya bakan yanda değil, iki yanda)
    for side in (-1, 1):
        for l in (-0.25, 0.75):
            px, py = at(l, side * (W / 2 + 0.005))
            box("doorline", px, py, m(h0 + 0.2), 1.2, 1.2, m(0.75), rot, MAT["tire"])
    # tamponlar
    for l in (-L / 2 - 0.04, L / 2 + 0.04):
        px, py = at(l, 0)
        box("bumper", px, py, m(h0 + 0.12), m(0.12), m(W * 0.98), m(0.14), rot, MAT["bumper"], bevel=0.03)
    # farlar / stoplar
    for side in (-1, 1):
        px, py = at(L / 2 + 0.01, side * W * 0.34)
        hl = box("headlight", px, py, m(h0 + 0.36), m(0.04), m(0.3), m(0.13), rot,
                 MAT["headlight_on"] if lights_on else MAT["headlight"])
        px, py = at(-L / 2 - 0.01, side * W * 0.36)
        box("taillight", px, py, m(h0 + 0.4), m(0.04), m(0.26), m(0.1), rot, MAT["taillight"])
        px, py = at(L / 2 - 1.6, side * (W * 0.47))
        box("mirror", px, py, m(h0 + 0.66), m(0.12), m(0.2), m(0.09), rot, body_mat).color = (*colr, 1)
    if lights_on:
        px, py = at(L / 2 + 1.2, 0)
        LIGHTS.append((px, py, m(0.5), (1.0, 0.9, 0.7), 300, "lamp"))
    # tekerlekler
    for k, l in enumerate((-L / 2 + 0.88, L / 2 - 0.88)):
        for side in (-1, 1):
            px, py = at(l, side * (W / 2 - 0.12))
            flat = state != "ok" and rs.random() < 0.4
            r = 0.31 if not flat else 0.26
            t = cylinder("tire", 0, 0, -m(0.1), m(r), m(0.2), MAT["tire"], 20)
            t.rotation_euler = (math.pi / 2, 0, -rot); t.location = g2b(px, py, m(r))
            hub = cylinder("rim", 0, 0, -m(0.102), m(r * 0.6), m(0.204), MAT["rim"] if state != "burnt" else MAT["rust"], 14)
            hub.rotation_euler = t.rotation_euler; hub.location = t.location
    if state == "burnt":
        for l in (-L * 0.25, L * 0.2):
            fx_, fy_ = at(l, 0)
            FX.append({"kind": "fire", "p": [fx_, fy_, m(0.9)], "s": 1.2})
        FX.append({"kind": "smoke", "p": [x, y, m(1.6)], "s": 1.5})
        LIGHTS.append((x, y, m(1.8), (1.0, 0.45, 0.12), 2200, "fire"))
    if state == "wreck":
        for i in range(10):
            gx, gy = at(rs.uniform(-L / 2, L / 2), rs.choice((-1, 1)) * (W / 2 + rs.uniform(0.1, 0.6)))
            box("shard", gx, gy, 0.6, m(rs.uniform(0.03, 0.08)), m(rs.uniform(0.03, 0.07)), 0.4, rs.uniform(0, 3), MAT["glass"], ground_coll)
    for l in (-L * 0.3, 0, L * 0.3):
        cx_, cy_ = at(l, 0)
        OBST.append({"kind": "circle", "c": [cx_, cy_], "r": m(W * 0.62)})


def make_lamp(x, y, lit=True, cold=False, arms=2, broken=False):
    """Tarihî tip döküm sokak feneri: kaideli gövde, kollar, cam fenerler."""
    cylinder("lampbase", x, y, 0, m(0.22), m(0.5), MAT["iron"], 12, r_top=m(0.15))
    cylinder("lampring", x, y, m(0.5), m(0.17), m(0.06), MAT["iron"], 12)
    cylinder("lamppost", x, y, m(0.5), m(0.08), m(3.4), MAT["iron"], 10, r_top=m(0.06))
    cylinder("lamptop", x, y, m(3.9), m(0.1), m(0.15), MAT["iron"], 10)
    dirs = [(0, -1), (0, 1)] if arms == 2 else [(1, 0)]
    for k, (dx, dy) in enumerate(dirs):
        ax, ay = x + dx * m(0.45), y + dy * m(0.45)
        box("arm", x + dx * m(0.22), y + dy * m(0.22), m(3.95), m(0.06) if dy else m(0.45), m(0.45) if dy else m(0.06), m(0.05), 0.0, MAT["iron"])
        on = lit and not (broken and k == 1)
        mat = (MAT["lamp_cold"] if cold else MAT["lamp_glow"]) if on else MAT["glass"]
        cylinder("lantern", ax, ay, m(3.6), m(0.11), m(0.32), mat, 6, r_top=m(0.15))
        cylinder("lampcap", ax, ay, m(3.92), m(0.17), m(0.1), MAT["iron"], 6, r_top=m(0.03))
        if on:
            FX.append({"kind": "lamp", "p": [ax, ay, m(3.75)], "s": 1.0, "cold": cold})
            LIGHTS.append((ax, ay, m(3.7), (0.85, 0.92, 1.0) if cold else (1.0, 0.66, 0.34), 480, "lamp"))
    OBST.append({"kind": "circle", "c": [x, y], "r": m(0.35)})


def make_tree(x, y, seed, h=None):
    rs = random.Random(seed)
    h = h or m(rs.uniform(6.5, 8))
    tr = cylinder("trunk", x, y, 0, m(0.22), h * 0.6, MAT["bark"], 10, r_top=m(0.12))
    for i in range(3):
        a = rs.uniform(0, 6.28)
        bx_, by_ = x + math.cos(a) * m(0.7), y + math.sin(a) * m(0.7)
        mesh_from("branch", [tuple(g2b(x, y, h * 0.45)), tuple(g2b(x + 2, y, h * 0.45)), tuple(g2b(bx_, by_, h * 0.72)), tuple(g2b(bx_ - 2, by_, h * 0.72))],
                  [(0, 1, 2, 3)], MAT["bark"])
    for i in range(rs.randint(9, 13)):
        ang = rs.uniform(0, 6.28); rr = rs.uniform(0, m(1.6))
        br = m(rs.uniform(1.0, 1.6))
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=br * M)
        me = bpy.data.meshes.new("can"); bm.to_mesh(me); bm.free()
        me.materials.append(MAT["leaves"])
        for poly in me.polygons:
            poly.use_smooth = True
        ob = new_obj("canopy", me)
        ob.location = g2b(x + math.cos(ang) * rr, y + math.sin(ang) * rr, h * rs.uniform(0.62, 0.92))
        ob.scale = (1, 1, rs.uniform(0.7, 0.9))
        ob.color = (*rs.choice([(0.1, 0.16, 0.05), (0.08, 0.14, 0.05), (0.13, 0.17, 0.06)]), 1)
        tex = bpy.data.textures.new("cl", "CLOUDS"); tex.noise_scale = rs.uniform(0.3, 0.5)
        md = ob.modifiers.new("disp", "DISPLACE"); md.texture = tex; md.strength = br * M * 0.5; md.mid_level = 0.5
    OBST.append({"kind": "circle", "c": [x, y], "r": m(0.5)})


def make_barrel(x, y, fire=False, z=0.0, tipped=False, col=None):
    if tipped:
        o = cylinder("barrel", 0, 0, -m(0.42), m(0.3), m(0.84), MAT["barrel"], 18)
        o.rotation_euler = (math.pi / 2, 0, random.uniform(0, 3)); o.location = g2b(x, y, z + m(0.3))
    else:
        o = cylinder("barrel", x, y, z, m(0.3), m(0.88), MAT["barrel"] if not fire else MAT["rust"], 18)
        for zz in (0.28, 0.6):
            cylinder("hoop", x, y, z + m(zz), m(0.305), m(0.03), MAT["iron"], 18)
    o.color = (*(col or (0.12, 0.22, 0.32)), 1)
    if fire:
        cylinder("embers", x, y, z + m(0.82), m(0.27), m(0.04), MAT["fire"], 12)
        FX.append({"kind": "fire", "p": [x, y, z + m(0.86)], "s": 0.6})
        LIGHTS.append((x, y, z + m(1.6), (1.0, 0.5, 0.15), 1300, "fire"))
    OBST.append({"kind": "circle", "c": [x, y], "r": m(0.38)})


def icoblob(name, x, y, z, r, mat, sq=(1, 1, 0.6), sub=2, coll=None):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    ob = new_obj(name, me, coll)
    ob.scale = (r * M * sq[0], r * M * sq[1], r * M * sq[2]); ob.location = g2b(x, y, z)
    return ob


def litter(x0, x1, y0, y1, n, seed, avoid=None):
    """Kaçışın izleri: bavullar, çöp torbaları, gazeteler, ayakkabılar, kan izleri."""
    lr = random.Random(seed)
    for i in range(n):
        x, y = lr.uniform(x0, x1), lr.uniform(y0, y1)
        if avoid and avoid(x, y):
            continue
        k = lr.random()
        if k < 0.25:
            s = box("suitcase", x, y, 0, m(lr.uniform(0.45, 0.65)), m(lr.uniform(0.22, 0.3)), m(lr.uniform(0.5, 0.65)) if lr.random() < 0.4 else m(0.22),
                    lr.uniform(0, 3.14), MAT["suitcase"], bevel=0.03)
            s.color = (*lr.choice([(0.35, 0.08, 0.06), (0.06, 0.08, 0.15), (0.12, 0.1, 0.08), (0.25, 0.25, 0.27), (0.3, 0.22, 0.1)]), 1)
        elif k < 0.72:
            box("paper", x, y, 0.8, m(lr.uniform(0.15, 0.3)), m(lr.uniform(0.12, 0.22)), 0.3, lr.uniform(0, 3.14), MAT["paper"], ground_coll)
        elif k < 0.82:
            icoblob("bag", x, y, m(0.12), m(lr.uniform(0.2, 0.3)), MAT["plastic_black"], (1, 0.8, 0.6))
        elif k < 0.95:
            box("shoe", x, y, 0, m(0.27), m(0.1), m(0.1), lr.uniform(0, 3.14), MAT["tire"], bevel=0.02)
        else:
            box("blood", x, y, 0.6, m(lr.uniform(0.4, 1.1)), m(lr.uniform(0.3, 0.8)), 0.2, lr.uniform(0, 3.14), MAT["blood"], ground_coll)
