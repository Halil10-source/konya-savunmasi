"""Kıyamet sonrası sahne döşemesi: moloz yığınları, taranmış modeller (Poly Haven), otlar, kablolar, cephe hasarı.
build_front.py içinden çağrılır: ruins.dress(globals())"""
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from common import *

GRASS = ["large_a", "large_b", "large_c", "mid_a", "mid_b", "mid_c", "small_a", "small_b", "tall_a", "tall_b", "tall_c"]
WEEDS = ["a", "b", "c", "d", "e"]
NETTLE = ["medium_a", "medium_b", "small_a", "tall_a", "tall_b"]


class Kit:
    """Sahne döşeme araçları: model yerleştirme, moloz parçası, moloz yığını, ot tutamı."""

    def __init__(self, G, seed):
        self.G = G
        self.m = G["m"]; self.MAT = G["MAT"]; self.OBST = G["OBST"]
        self.R = random.Random(seed)
        MAT = self.MAT
        if "mound" not in MAT:
            MAT["brick"] = mat_pbr("ruin_brick", "castle_brick_broken_06", 1.2, (0.8, 0.7, 0.62), 0.3)
            MAT["mound"] = mat_layered("ruin_mound", ("rubble", 1.6, (0.75, 0.72, 0.68)), [
                {"asset": "concrete_debris", "size": 1.2, "tint": (0.8, 0.78, 0.74), "scale": 1.2, "lo": 0.5, "hi": 0.6},
                {"asset": "dirt", "size": 2.0, "tint": (0.7, 0.62, 0.54), "scale": 0.8, "lo": 0.55, "hi": 0.65, "cavity": 0.8}], grime=0.4)
            MAT["chunk"] = mat_pbr("ruin_chunk", "concrete_debris", 0.8, (0.85, 0.83, 0.8), 0.3)
            MAT["chunk2"] = mat_pbr("ruin_chunk2", "hacked_concrete", 0.8, (0.8, 0.78, 0.74), 0.3)
            MAT["plank"] = mat_pbr("ruin_plank", "old_planks_02", 1.2, (0.8, 0.75, 0.7), 0.3)
            MAT["soot"] = _mat_soot()
            MAT["cable"] = mat_simple("cable", (0.012, 0.012, 0.012), 0.45, noise_amt=0.0)
        self.chunk_mats = [MAT["chunk"], MAT["chunk2"], MAT["stone"], MAT["brick"], MAT["brick"], MAT.get("trim", MAT["stone"])]

    def M(self, v):
        return v / self.m(1.0)

    def gm(self, name, x, y, z=0.0, rot=None, scale=1.0, ground=True, tilt=(0.0, 0.0), part=None, obst=0.0, sink=0.0):
        """x, y, z metre (yerel sahne). obst: yaya engeli yarıçapı (m)."""
        m = self.m
        rot = self.R.uniform(0, 2 * math.pi) if rot is None else rot
        o = place_model(name, m(x), m(y), m(z), rot, scale, ground_coll if ground else props_coll, tilt, sink, part)
        if o is not None and obst:
            self.OBST.append({"kind": "circle", "c": [m(x), m(y)], "r": m(obst)})
        return o

    def chunk(self, x, y, z, sx, sy, sz, mat, rs=None, coll=None):
        """Rastgele yönlü, köşeleri kırık moloz parçası (metre)."""
        import bmesh
        rs = rs or self.R
        m = self.m
        me = bpy.data.meshes.new("chunk")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx * rs.uniform(0.75, 1.25), v.co.y * sy * rs.uniform(0.75, 1.25), v.co.z * sz * rs.uniform(0.75, 1.25)))
        bm.to_mesh(me); bm.free()
        me.materials.append(mat)
        o = new_obj("chunk", me, coll or ground_coll)
        o.location = g2b(m(x), m(y), m(z))
        o.rotation_euler = (rs.uniform(-0.6, 0.6), rs.uniform(-0.6, 0.6), rs.uniform(0, 6.3))
        bv = o.modifiers.new("bv", "BEVEL"); bv.width = min(sx, sy, sz) * 0.12; bv.segments = 1
        return o

    def rubble_pile(self, x, y, r, h, seed, n=60, z=0.0, squash=(1.0, 1.0), planks=4, rebar=3):
        """Yığın: düzensiz tümsek + üstüne serpili kırık beton, tuğla, taş, tahta ve inşaat demiri."""
        m, MAT = self.m, self.MAT
        rs = random.Random(seed)
        NR, NA = 9, 28
        verts, faces = [], []
        ph = [rs.uniform(0, 6.3) for _ in range(3)]
        for i in range(NR + 1):
            t = i / NR
            for j in range(NA):
                a = 2 * math.pi * j / NA
                wob = 1 + 0.22 * math.sin(3 * a + ph[0]) + 0.12 * math.sin(5 * a + ph[1])
                rr = r * t * wob
                zz = h * _mound_h(t) * (0.85 + 0.3 * rs.random()) if i < NR else -0.03
                verts.append(tuple(g2b(m(x + rr * math.cos(a) * squash[0]), m(y + rr * math.sin(a) * squash[1]), m(z + zz))))
        for i in range(NR):
            for j in range(NA):
                a0, a1 = i * NA + j, i * NA + (j + 1) % NA
                faces.append((a0, a1, a1 + NA, a0 + NA))
        o = mesh_from("mound", verts, faces, MAT["mound"], ground_coll, smooth=True)
        sd = o.modifiers.new("s", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
        for k in range(n):
            t = math.sqrt(rs.random()) * 0.95
            a = rs.uniform(0, 2 * math.pi)
            cx, cy = x + r * t * math.cos(a) * squash[0], y + r * t * math.sin(a) * squash[1]
            s = rs.choice((0.08, 0.12, 0.16, 0.22, 0.3, 0.42)) * (1.15 - t * 0.5)
            mat = rs.choice(self.chunk_mats)
            if mat is MAT["brick"]:
                self.chunk(cx, cy, z + h * _mound_h(t) * 0.92, 0.23, 0.11, 0.065, mat, rs)
            else:
                self.chunk(cx, cy, z + h * _mound_h(t) * 0.9, s, s * rs.uniform(0.5, 1.0), s * rs.uniform(0.25, 0.6), mat, rs)
        for k in range(planks):
            t = rs.uniform(0.1, 0.7); a = rs.uniform(0, 6.3)
            self.chunk(x + r * t * math.cos(a), y + r * t * math.sin(a), z + h * _mound_h(t), rs.uniform(0.9, 1.8), 0.16, 0.035, MAT["plank"], rs)
        for k in range(rebar):
            t = rs.uniform(0.0, 0.5); a = rs.uniform(0, 6.3)
            o = self.chunk(x + r * t * math.cos(a), y + r * t * math.sin(a), z + h * _mound_h(t) + 0.2, 0.016, 0.016, rs.uniform(0.7, 1.4), MAT["rust"], rs)
            o.rotation_euler = (rs.uniform(-0.9, 0.9), rs.uniform(-0.9, 0.9), 0)
        for k in range(n // 6):
            t = math.sqrt(rs.random()); a = rs.uniform(0, 6.3)
            self.gm("rock_07", x + r * t * math.cos(a), y + r * t * math.sin(a), z + h * _mound_h(t) * 0.85, scale=rs.uniform(0.8, 1.8))

    def tuft(self, x, y, z=0.0, big=1.0):
        R = self.R
        k = R.random()
        if k < 0.55:
            self.gm("grass_medium_01", x, y, z, part="^grass_medium_01_%s_LOD0$" % R.choice(GRASS), scale=R.uniform(1.0, 1.8) * big)
        elif k < 0.8:
            self.gm("weed_plant_02", x, y, z, part="^weed_plant_02_%s_LOD0$" % R.choice(WEEDS), scale=R.uniform(1.0, 1.8) * big)
        else:
            self.gm("nettle_plant", x, y, z, part="^nettle_plant_%s_LOD0$" % R.choice(NETTLE), scale=R.uniform(1.2, 2.2) * big)


def _mound_h(t):
    return max(0.0, 1.0 - t * t) ** 1.4


def dress(G):
    K = Kit(G, 1907)
    m = G["m"]; MAT = G["MAT"]; OBST = G["OBST"]
    XF, XT, XS, XW, ZT = G["XF"], G["XT"], G["XS"], G["XW"], G["ZT"]
    ROAD, Y0, Y1, BARR_X, STAIR_HALF = G["ROAD"], G["Y0"], G["Y1"], G["BARR_X"], G["STAIR_HALF"]
    R = K.R
    M = K.M
    bx = M(BARR_X)
    gm, chunk, rubble_pile, tuft = K.gm, K.chunk, K.rubble_pile, K.tuft
    chunk_mats = K.chunk_mats

    # ---- 1) moloz yığınları: cepheden kopan taşlar, köşelerde çökmüş duvarlar (yollara taşmaz)
    rubble_pile(-4.6, -7.0, 1.5, 0.75, 11, n=70)                 # teras önü, sol köşe
    rubble_pile(-4.4, 6.6, 1.3, 0.6, 12, n=55)
    rubble_pile(-3.0, -4.6, 0.7, 0.3, 13, n=22, planks=1, rebar=1)
    rubble_pile(0.9, -8.1, 1.3, 0.55, 14, n=45, squash=(1.3, 0.7))   # meydan kenarı
    rubble_pile(1.2, 8.0, 1.1, 0.45, 15, n=40, squash=(1.3, 0.7))
    rubble_pile(10.2, 8.0, 1.2, 0.5, 16, n=45, squash=(1.4, 0.6))
    rubble_pile(26.7, 7.7, 1.0, 0.45, 17, n=35, squash=(0.8, 0.8))
    rubble_pile(26.7, -7.8, 0.9, 0.35, 18, n=30, squash=(0.8, 0.8))
    for (x, y) in ((-8.3, -5.6), (-8.3, 5.9), (-8.4, -2.0), (-8.4, 2.3)):     # terasta cepheden dökülenler
        rubble_pile(x, y, 0.55, 0.22, int(abs(x * 10 + y * 7)), n=18, z=M(ZT), planks=0, rebar=0)

    # ---- 2) terasta savunanların ikmali: askeri sandıklar, cephane, bidon, jeneratör, projektör
    for s in (-1, 1):
        gm("wooden_military_crate", -8.55, s * 4.0, M(ZT), rot=math.pi / 2 + R.uniform(-0.1, 0.1), ground=False)
        gm("wooden_military_crate", -8.55, s * 4.0, M(ZT) + 0.46, rot=math.pi / 2 + R.uniform(-0.25, 0.25), ground=False)
        gm("old_military_crate", -8.5, s * 6.3, M(ZT), rot=math.pi / 2, ground=False, part="_a$")
        gm("ammo_box", -7.9, s * 6.0, M(ZT), rot=R.uniform(0, 6))
        gm("ammo_box", -8.0, s * 6.25, M(ZT), rot=R.uniform(0, 6))
        gm("metal_jerrycan", -8.6, s * 3.2, M(ZT), rot=R.uniform(-0.3, 0.3))
        gm("metal_jerrycan_green", -8.65, s * 2.85, M(ZT), rot=R.uniform(-0.3, 0.3))
        gm("flood_lights", -8.45, s * 1.8, M(ZT), rot=0.0, ground=False, part="^flood_lights_standing_double_a")
    gm("portable_generator", -8.4, -7.5, M(ZT), rot=math.pi / 2, ground=False)
    gm("propane_tank", -8.7, 7.7, M(ZT), ground=False)
    gm("old_gas_mask", -7.4, 1.6, M(ZT), tilt=(math.pi / 2, 0.0), scale=0.9)
    gm("metal_toolbox", -8.6, -3.3, M(ZT), rot=1.4)

    # ---- 3) gar önü ve meydan: kaçışın izleri (valiz, tekerlekli sandalye, çöp), devrik bariyerler
    gm("wheelchair_01", -3.4, 6.0, rot=2.2, tilt=(0.0, 1.45), sink=0.05)
    gm("vintage_suitcase", -3.3, -6.0, part="^vintage_suitcase_01", tilt=(math.pi / 2, 0.0))
    gm("vintage_suitcase", 0.4, 6.8, part="^vintage_suitcase_02", tilt=(math.pi / 2, 0.0), rot=0.6)
    gm("vintage_suitcase", 1.6, -6.6, part="^vintage_suitcase_01", rot=2.0)
    for (x, y) in ((-3.6, 7.8), (-3.1, 7.4), (-4.0, -8.0), (1.9, -7.4), (2.0, 7.3), (7.6, -7.9), (7.9, 7.8), (8.3, 7.5)):
        gm("trashbag", x, y, scale=R.uniform(0.8, 1.15), sink=0.04)
    gm("metal_trash_can", 7.7, 6.9, part="^metal_trash_can_rust$", tilt=(math.pi / 2, 0.0), rot=0.4)
    gm("metal_trash_can", 7.6, 6.2, part="^metal_trash_can_rust_lid$", rot=0.3)
    gm("metal_trash_can", 7.8, -6.9, part="^metal_trash_can(_handle_left|_handle_right|_lid)?$", rot=1.0, ground=False)
    gm("cardboard_box_01", 1.5, 6.9, scale=1.0, tilt=(0.0, 0.25))
    gm("cardboard_box_01", -3.8, -7.4, scale=0.9)
    gm("water_manhole_cover", 4.2, 3.6, -0.15, rot=0.3)
    gm("water_manhole_cover", 5.3, -3.4, -0.15, rot=1.3, tilt=(0.0, 0.12))
    # yol kenarında devrik beton bariyerler (kontrol noktası kalıntısı), yolu kapatmaz
    for (x, y, rot, tilt) in ((2.95, -3.1, math.pi / 2, 0.0), (2.95, -1.4, math.pi / 2 + 0.15, 0.0), (6.7, 2.3, math.pi / 2 - 0.2, 0.0),
                              (6.55, 4.1, math.pi / 2 + 0.6, 1.5)):
        gm("concrete_road_barrier", x, y, rot=rot, tilt=(0.0, tilt), ground=False, obst=0.75)
    gm("fire_hydrant", 7.6, -1.1, rot=math.pi, ground=False, part=None)
    gm("utility_box_01", 7.65, 6.6 - 1.4, rot=math.pi / 2, ground=False, obst=0.35)
    gm("covered_car", 9.8, -7.6, rot=math.pi / 2 + 0.06, ground=False, obst=1.2)

    # ---- 4) yaklaşma alanı (gezinti): yalnız alçak enkaz; uzun nesneler kenarlarda
    for k in range(14):
        x, y = R.uniform(8.0, 26.0), R.uniform(-7.8, 7.8)
        kind = R.random()
        if kind < 0.35:
            gm("old_tyre", x, y, tilt=(math.pi / 2, 0.0), sink=0.02)
        elif kind < 0.55:
            gm("rusted_wheel_rim_01", x, y, tilt=(math.pi / 2, 0.0))
        elif kind < 0.75:
            gm("dry_branches_medium_01", x, y, part="_" + R.choice("abc") + "$", scale=R.uniform(0.9, 1.4))
        else:
            gm("cardboard_box_01", x, y, scale=R.uniform(0.8, 1.0), tilt=(0.0, R.choice((0.0, 1.57))))
    for (x, y) in ((12.6, -4.0), (12.9, 2.8), (21.8, -1.8)):       # devrik bariyer: siper olarak kullanılmış
        gm("concrete_road_barrier_02", x, y, rot=R.uniform(-0.5, 0.5), tilt=(0.0, R.choice((0.0, 1.55))), ground=False, obst=0.8)
    # yatık tel örgü parçaları
    for (x, y, r_) in ((18.6, -4.6, 0.3), (23.2, 5.6, 1.9)):
        gm("modular_chainlink_fence", x, y, 0.03, rot=r_, part="^modular_chainlink_fence_double$", tilt=(math.pi / 2, 0.0))
    gm("wooden_barrels_01", 26.4, -6.6, rot=0.4, scale=0.8)
    for (x, y) in ((27.0, 7.0), (27.2, 6.4), (26.9, -7.4)):
        gm("old_tyre", x, y, tilt=(math.pi / 2, 0.0), rot=R.uniform(0, 6))
    gm("old_tyre", 27.0, 6.9, 0.16, tilt=(math.pi / 2, 0.0))
    gm("Barrel_02", 26.2, 7.6, ground=False)
    gm("barrel_03", 26.0, -7.9, tilt=(math.pi / 2, 0.0), rot=0.9)
    gm("propane_tank", 11.2, 7.9, tilt=(math.pi / 2, 0.0), rot=2.0)

    # ---- 5) elektrik direkleri ve sarkan kablolar (kenarda); biri yıkılmış
    poles = []
    for (x, s) in ((8.9, -1), (17.9, -1), (8.9, 1), (17.9, 1)):
        o = gm("modular_electricity_poles", x, s * 8.15, rot=math.pi / 2, ground=False, part="^preset_01_", obst=0.25)
        poles.append((x, s * 8.15))
    gm("modular_electricity_poles", 26.6, -8.0, rot=math.pi / 2, ground=False, part="^preset_02_", tilt=(0.0, -0.32), obst=0.25)
    z_top = 5.62
    for s in (-1, 1):
        for dy in (-0.52, 0.0, 0.52):
            _cable(Vector(g2b(m(8.9), m(s * 8.15 + dy), m(z_top))), Vector(g2b(m(17.9), m(s * 8.15 + dy), m(z_top))), 0.55 + abs(dy) * 0.3)
    # yıkık direğe giden kopuk kablo: yere sarkar
    for dy in (-0.52, 0.52):
        _cable(Vector(g2b(m(17.9), m(-8.15 + dy), m(z_top))), Vector(g2b(m(24.2), m(-8.4 + dy), m(0.02))), 0.4)
    for dy in (-0.4, 0.3):
        _cable(Vector(g2b(m(8.9), m(8.15 + dy), m(z_top))), Vector(g2b(m(4.2), m(8.0 + dy * 2), m(0.02))), 0.3)

    # ---- 6) çatlaklarda biten ot ve yabani bitkiler: bordür, ray, duvar dipleri, döşeme derzleri
    def near_barricade(x):
        return abs(x - bx) < 1.0

    lines = [(M(ROAD[0]) - 0.32, 0.06), (M(ROAD[0]) + 0.05, 0.06), (M(ROAD[1]) - 0.05, 0.06), (M(ROAD[1]) + 0.33, 0.06),
             (13.0, 0.15), (15.0, 0.15), (15.2, 0.15), (17.2, 0.15), (M(XW) - 1.25, 0.08), (M(XT) + 0.15, 0.1)]
    for (lx, jit) in lines:
        y = M(Y0) + R.uniform(0, 0.6)
        while y < M(Y1):
            if R.random() < 0.6:
                tuft(lx + R.uniform(-jit, jit), y)
            y += R.uniform(0.25, 1.1)
    for k in range(260):
        x, y = R.uniform(M(XS), M(XW) - 0.4), R.uniform(M(Y0) + 0.2, M(Y1) - 0.2)
        if near_barricade(x) or M(ROAD[0]) < x < M(ROAD[1]):
            continue
        for j in range(R.randint(1, 3)):
            tuft(x + R.uniform(-0.25, 0.25), y + R.uniform(-0.25, 0.25))
    for k in range(40):                                   # teras ve cephe dibi
        tuft(R.uniform(M(XF) + 0.1, M(XF) + 0.5), R.uniform(M(Y0) + 0.5, M(Y1) - 0.5), M(ZT))

    # ---- 7) serpili beton kırıntısı ve taşlar (alçak, yürünür)
    for k in range(120):
        x, y = R.uniform(M(XS), M(XW) - 0.5), R.uniform(M(Y0) + 0.2, M(Y1) - 0.2)
        if near_barricade(x):
            continue
        s = R.uniform(0.04, 0.16)
        chunk(x, y, 0.02, s, s * R.uniform(0.5, 1), s * 0.45, R.choice(chunk_mats), R)

    # ---- 8) cephe hasarı: tahtayla kapatılmış zemin kat pencereleri, kurumlu pencere üstleri
    _facade_damage(G, R)


def _cable(a, b, sag, coll=None):
    cu = bpy.data.curves.new("cable", "CURVE")
    cu.dimensions = "3D"; cu.bevel_depth = 0.011; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    N = 18
    sp.points.add(N - 1)
    for k in range(N):
        t = k / (N - 1)
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        sp.points[k].co = (p.x, p.y, p.z, 1.0)
    ob = bpy.data.objects.new("cable", cu)
    link(ob, coll or props_coll)
    cu.materials.append(bpy.data.materials["cable"])
    return ob


def soot_quad(vs, mat):
    """Kurum lekesi: köşe sırası alt-sol, alt-sağ, üst-sağ, üst-sol; UV ile yönlenir."""
    o = mesh_from("soot", [tuple(v) for v in vs], [(0, 1, 2, 3)], mat)
    uv = o.data.uv_layers.new(name="UVMap")
    for li, c in zip(o.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = c
    return o


def _mat_soot():
    """Yangın isi: dikine uzamış, aşağıda yoğun; saydam kenarlı."""
    b = MB("soot")
    tc = b.node("ShaderNodeTexCoord")
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(tc.outputs["UV"], sep.inputs[0])
    mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 4.0, 0.35)
    b.link(tc.outputs["Object"], mp.inputs["Vector"])
    n = b.noise(mp.outputs[0], 2.5, 5.0, 0.6)
    # dikeyde: aşağıda tam, yukarı doğru söner; yanlarda söner
    vz = b.math("SUBTRACT", 1.0, sep.outputs[1])
    side = b.math("SUBTRACT", 1.0, b.math("ABSOLUTE", b.math("MULTIPLY", b.math("SUBTRACT", sep.outputs[0], 0.5), 2.0)))
    side = b.math("POWER", side, 0.6)
    a = b.math("MULTIPLY", b.math("MULTIPLY", vz, side), b.math("ADD", n, 0.2))
    a = b.math("MINIMUM", b.math("MULTIPLY", a, 1.6), 0.92)
    b.set("Base Color", (0.012, 0.01, 0.009))
    b.set("Roughness", 0.95)
    b.set("Alpha", a)
    return b.mat


def _facade_damage(G, R):
    m = G["m"]; MAT = G["MAT"]
    XF, ZT, Y0, Y1 = G["XF"], G["ZT"], G["Y0"], G["Y1"]
    BY0, BY1 = Y0 + m(0.4), Y1 - m(0.4)
    bz = ZT
    bay = m(2.6)
    y = BY0 + m(3.4)
    rows = []
    while y < BY1 - m(3.2):
        rows.append(y)
        y += bay
    for i, yc in enumerate(rows):
        burnt = R.random() < 0.55
        ground_win = abs(yc) > m(3.4)
        if ground_win and R.random() < 0.7:          # zemin kat: çapraz çakılmış tahtalar
            for k in range(R.randint(3, 5)):
                zc = bz + m(0.85 + k * 0.32 + R.uniform(-0.05, 0.05))
                o = box("board", XF + m(0.22), yc, zc, m(0.04), m(1.45), m(0.17), 0.0, MAT["plank"])
                ang = R.uniform(-0.35, 0.35)
                # tahtayı cephe düzleminde (y-z) döndür: kendi merkezinde
                c = Vector(g2b(XF + m(0.22), yc, zc + m(0.085)))
                for v in o.data.vertices:
                    p = v.co - c
                    v.co = c + Matrix.Rotation(ang, 3, "X") @ p
        if burnt:                                    # kurum: pencere üstünde yukarı yayılan is
            for zc, h in ((m(3.75), m(2.6)), (m(6.7), m(2.4))):
                if R.random() < 0.6:
                    w = m(R.uniform(1.4, 2.0))
                    z0 = bz + zc + m(0.9)
                    vs = [g2b(XF + 2.0, yc - w / 2, z0), g2b(XF + 2.0, yc + w / 2, z0), g2b(XF + 2.0, yc + w / 2, z0 + h), g2b(XF + 2.0, yc - w / 2, z0 + h)]
                    soot_quad(vs, MAT["soot"])


def ruin_back_materials(MAT):
    """Arka üs zeminleri: bakımsız peron, otlanmış balast, çamurlu toprak şerit, hasarlı arka cephe."""
    dust = {"asset": "dirt", "size": 2.5, "tint": (0.85, 0.78, 0.68), "scale": 0.3, "lo": 0.42, "hi": 0.6, "cavity": 1.0, "amount": 0.8}
    leaves = {"asset": "dry_decay_leaves", "size": 1.6, "tint": (0.62, 0.5, 0.4), "scale": 0.55, "lo": 0.52, "hi": 0.62, "cavity": 0.6}
    debris = {"asset": "concrete_debris", "size": 1.8, "tint": (0.8, 0.78, 0.75), "scale": 0.45, "lo": 0.56, "hi": 0.66, "cavity": 0.5}
    MAT["platform"] = mat_layered("ruin_platform", ("concrete_floor_worn_001", 3.0, (1.7, 1.65, 1.55)), [
        dust, debris, leaves, {"asset": "worn_cracked_plaster", "size": 2.5, "tint": (0.9, 0.86, 0.8), "scale": 0.35, "lo": 0.62, "hi": 0.7, "amount": 0.6}],
        grime=0.45, puddles=(0.5, 0.63, 0.66))
    MAT["ballast"] = mat_layered("ruin_ballast", ("gravel_stones", 1.2, (0.85, 0.82, 0.78)), [
        {"asset": "leaf_scattered_gravel", "size": 1.6, "tint": (0.9, 0.85, 0.8), "scale": 0.4, "lo": 0.45, "hi": 0.6},
        {"asset": "brown_mud_leaves_01", "size": 2.0, "tint": (0.7, 0.66, 0.56), "scale": 0.35, "lo": 0.55, "hi": 0.65, "cavity": 0.6},
        {"asset": "rusty_metal_03", "size": 1.0, "tint": (0.42, 0.3, 0.22), "scale": 0.8, "lo": 0.66, "hi": 0.74}], grime=0.4)
    MAT["grass"] = mat_layered("ruin_verge", ("brown_mud_leaves_01", 2.4, (0.72, 0.7, 0.6)), [
        {"asset": "dry_decay_leaves", "size": 1.6, "tint": (0.7, 0.58, 0.46), "scale": 0.5, "lo": 0.45, "hi": 0.58},
        {"asset": "muddy_tracks", "size": 2.5, "tint": (0.7, 0.62, 0.55), "scale": 0.35, "lo": 0.58, "hi": 0.68}], grime=0.35,
        puddles=(0.6, 0.64, 0.67))
    MAT["stone"] = mat_layered("ruin_rear", ("grey_plaster_02", 3.0, (1.25, 1.18, 1.05)), [
        {"asset": "damaged_plaster", "size": 2.0, "tint": (0.95, 0.9, 0.82), "scale": 0.4, "lo": 0.58, "hi": 0.66},
        {"asset": "castle_brick_broken_06", "size": 1.6, "tint": (0.8, 0.7, 0.62), "scale": 0.35, "lo": 0.68, "hi": 0.72, "bump": 1.5}], grime=0.55)


def dress_back(G):
    K = Kit(G, 2024)
    m = G["m"]; MAT = G["MAT"]
    X0, X1, Y0, Y1, PZ = G["X0"], G["X1"], G["Y0"], G["Y1"], G["PZ"]
    TRACKS, PLATS = G["TRACKS"], G["PLATS"]
    M, R, gm = K.M, K.R, K.gm
    pz = M(PZ)
    P1 = M((PLATS[1][0] + PLATS[1][1]) / 2)
    P2 = M((PLATS[2][0] + PLATS[2][1]) / 2)
    spots = [(M(p[0]), M(p[1])) for lst in G["SPOTS_HINT"] for p in lst]

    def free(x, y, r=0.55):
        return all((x - sx) ** 2 + (y - sy) ** 2 > r * r for (sx, sy) in spots)

    # ---- otlanmış hatlar: rayların dışı ve arası, peron dipleri, toprak şerit
    for ty in TRACKS:
        tyl = M(ty)
        for side in (-1.25, -0.95, 0.0, 0.95, 1.25):
            x = M(X0) + R.uniform(0, 0.5)
            while x < M(X1):
                if R.random() < (0.35 if side == 0.0 else 0.6):
                    K.tuft(x, tyl + side + R.uniform(-0.12, 0.12), big=1.15)
                x += R.uniform(0.3, 1.0)
    for (a, b_) in PLATS:
        for yy in (M(a) - 0.1, M(b_) + 0.1):
            x = M(X0) + R.uniform(0, 0.5)
            while x < M(X1):
                if R.random() < 0.55:
                    K.tuft(x, yy + R.uniform(-0.08, 0.08), big=1.2)
                x += R.uniform(0.3, 1.1)
        for k in range(14):                         # peron çatlaklarından çıkan otlar
            x, y = R.uniform(M(X0) + 0.3, M(X1) - 0.3), R.uniform(M(a) + 0.4, M(b_) - 0.4)
            if free(x, y):
                K.tuft(x, y, pz)
    for k in range(120):
        x, y = R.uniform(M(X0) + 0.2, M(X1) - 0.2), R.uniform(7.7, M(Y1) - 0.15)
        if free(x, y, 0.45):
            K.tuft(x, y, 0.05, big=1.3)

    # ---- köşelerde moloz, çökmüş duvar parçaları
    K.rubble_pile(13.0, 8.4, 1.0, 0.45, 31, n=35, squash=(0.8, 0.6))
    K.rubble_pile(-13.3, -4.6, 0.9, 0.4, 32, n=30, squash=(0.6, 1.0))
    K.rubble_pile(13.2, 1.3, 0.8, 0.35, 33, n=25, squash=(0.6, 1.0))
    K.rubble_pile(-13.2, -8.3, 0.7, 0.3, 34, n=20, z=pz, planks=1, rebar=1)

    # ---- kamp (koğuş önü, toprak şerit): taş ocak, soba, oturak kasalar, bidonlar
    gm("stone_fire_pit", -6.8, M(G["VY"]), 0.03, scale=0.62, rot=0.3)
    gm("barrel_stove", -3.9, 8.5, 0.03, rot=2.0, ground=False, obst=0.35)
    gm("plastic_crate_01", -11.4, 7.85, 0.05, rot=0.2)
    gm("plastic_crate_01", -11.4, 7.85, 0.31, rot=0.5)
    gm("metal_jerrycan", -12.9, 8.0, 0.05, rot=1.2)
    gm("metal_jerrycan_green", -12.7, 8.4, 0.05, rot=0.4)
    gm("cardboard_box_01", -13.3, 8.7, 0.05, rot=0.3)
    gm("wooden_crate_01", -4.3, 7.75, 0.05, rot=0.05)
    gm("trashbag", -13.4, 7.9, 0.03)
    # ---- revir önü: tekerlekli sandalye, karton, su bidonu
    gm("wheelchair_01", 6.0, 8.2, 0.05, rot=-0.6, ground=False)
    gm("cardboard_box_01", 10.6, 8.7, 0.05, rot=0.1)
    gm("cardboard_box_01", 10.6, 8.7, 0.39, rot=0.5, scale=0.85)
    gm("plastic_bottle_gallon" if has_model("plastic_bottle_gallon") else "propane_tank", 11.1, 8.3, 0.05)
    # ---- atölye önü (ön peron): alet kutusu, kompresör, lastik yığını, el arabası
    gm("metal_toolbox", -9.0, P2 - 0.05, pz + 0.88, rot=0.1)
    gm("old_military_compressor", -5.3, P2 - 0.55, pz, rot=math.pi / 2, ground=False)
    for k in range(3):
        gm("old_tyre", -12.7, P2 + 0.3, pz + k * 0.16, tilt=(math.pi / 2, 0.0), rot=R.uniform(0, 6))
    gm("hand_truck", -2.4, P2 + 0.6, pz, rot=0.6, ground=False)
    # ---- depo önü: kum torbası ve çimento yığını, yeni variller
    gm("compost_bags", 2.7, P2 + 0.55, pz, rot=0.0, part="^compost_bags_floor$")
    gm("compost_bags", 2.7, P2 + 0.55, pz + 0.17, rot=0.1, part="^compost_bags_floorstacked$")
    gm("cement_bag", 10.9, P2 + 0.7, pz, rot=0.1)
    gm("cement_bag", 10.9, P2 + 0.7, pz + 0.18, rot=-0.2)
    gm("Barrel_01", 11.6, P2 - 0.6, pz, ground=False)
    gm("Barrel_02", 12.2, P2 - 0.2, pz, ground=False)
    # ---- lokomotif çevresi: projektör, jeneratör
    gm("flood_lights", -5.6, 7.9, 0.05, rot=math.pi / 2 + 0.3, ground=False, part="^flood_lights_standing_double_b")
    gm("portable_generator", -3.0, 8.75, 0.05, rot=0.1, ground=False)
    gm("dead_tree_trunk", 12.4, 8.65, 0.03, rot=0.05)
    for (x, y) in ((13.4, 7.8), (13.5, 7.85)):
        gm("old_tyre", x, y, 0.05, tilt=(math.pi / 2, 0.0))

    # ---- arka cephe: kapatılmış pencereler, kurum
    _rear_damage(G, K)


def _rear_damage(G, K):
    m, MAT, R = G["m"], G["MAT"], K.R
    Y0 = G["Y0"]
    for k in range(-6, 7):
        x = m(k * 2.0)
        for z0 in (m(1.4), m(5.0)):
            r = R.random()
            if z0 < m(2) and r < 0.6:
                for j in range(R.randint(3, 5)):
                    zc = z0 + m(0.25 + j * 0.45 + R.uniform(-0.05, 0.05))
                    o = box("board", x, Y0 + m(0.47), zc, m(1.3), m(0.04), m(0.17), 0.0, MAT["plank"])
                    ang = R.uniform(-0.3, 0.3)
                    c = Vector(g2b(x, Y0 + m(0.47), zc + m(0.085)))
                    for v in o.data.vertices:
                        v.co = c + Matrix.Rotation(ang, 3, "Y") @ (v.co - c)
            elif r > 0.6:
                w = m(R.uniform(1.4, 1.9)); h = m(R.uniform(1.8, 2.6))
                zb = z0 + m(1.9)
                yv = Y0 + m(0.46)
                vs = [g2b(x - w / 2, yv, zb), g2b(x + w / 2, yv, zb), g2b(x + w / 2, yv, zb + h), g2b(x - w / 2, yv, zb + h)]
                soot_quad(vs, MAT["soot"])
