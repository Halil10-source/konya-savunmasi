"""Son Tren: Haydarpaşa — gündüz üssü: gar binasının arkasındaki peronlar (diorama bloğu).

Raylarda duran vagonlar üssün binalarıdır: koğuş, revir (arka hat), atölye, depo (orta hat), lokomotif (ön hat).
Her vagonun yanında işlevini gösteren eşyalar durur. Dokunma alanları ve hayatta kalanların durduğu yerler
assets/scenes/back/back.json'a yazılır.

Kullanım: python build_back.py --out assets/scenes/back [--scale 1.5] [--samples 64] [--only day,depth]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import parts
from parts import m, make_lamp, make_barrel, icoblob

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.5)
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--only", default="day,depth")
ap.add_argument("--stage", type=int, default=4)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)

X0, X1, Y0, Y1 = m(-14), m(14), m(-9), m(9)
DEP = m(3.2)
PZ = m(0.9)                         # peron yüksekliği
TRACKS = [m(-5.2), m(0.6), m(6.2)]  # ray eksenleri (y); raylar x boyunca
PLATS = [(m(-8.6), m(-6.9)), (m(-3.5), m(-1.1)), (m(2.3), m(4.5))]
WAGONS = [
    {"id": "kogus", "y": TRACKS[0], "x0": m(-12.6), "x1": m(-1.4), "kind": "coach", "color": (0.12, 0.22, 0.15)},
    {"id": "revir", "y": TRACKS[0], "x0": m(0.4), "x1": m(11.4), "kind": "coach", "color": (0.66, 0.64, 0.58)},
    {"id": "atolye", "y": TRACKS[1], "x0": m(-11.8), "x1": m(-2.6), "kind": "box", "color": (0.34, 0.12, 0.07)},
    {"id": "depo", "y": TRACKS[1], "x0": m(2.2), "x1": m(11.0), "kind": "box", "color": (0.3, 0.22, 0.13)},
    {"id": "lokomotif", "y": TRACKS[2], "x0": m(-4.5), "x1": m(5.5), "kind": "loco", "color": (0.05, 0.05, 0.05)},
]

MAT = {
    "ballast": mat_tiles("ballast", (0.3, 0.28, 0.26), (0.36, 0.34, 0.31), (0.18, 0.17, 0.16), 12.0, 0.5, 0.5, 0.95, 0.6),
    "sleeper": mat_simple("sleeper", (0.17, 0.12, 0.08), 0.9, noise_amt=0.6, nscale=20, bump=0.6),
    "rail": mat_simple("rail", (0.32, 0.3, 0.28), 0.35, 0.9, noise_amt=0.4, nscale=10),
    "platform": mat_tiles("platform", (0.52, 0.5, 0.46), (0.47, 0.45, 0.42), (0.3, 0.29, 0.27), 0.9, 0.5, 0.5, 0.85, 0.4),
    "edge": mat_simple("platedge", (0.62, 0.55, 0.2), 0.7, noise_amt=0.5, nscale=8),
    "section": None,
    "wagon": mat_objcolor("wagonpaint", 0.55, 0.15, 0.2, 0.55),
    "roof": mat_simple("wagonroof", (0.16, 0.16, 0.16), 0.75, 0.3, noise_amt=0.5, nscale=4),
    "glass": mat_simple("glass", (0.02, 0.025, 0.03), 0.08, noise_amt=0.0),
    "iron": mat_simple("iron", (0.05, 0.055, 0.05), 0.45, 0.8, noise_amt=0.3),
    "rust": mat_simple("rust", (0.25, 0.1, 0.04), 0.85, 0.3, noise_amt=0.6, nscale=8, bump=0.6),
    "wood": mat_simple("wood", (0.36, 0.25, 0.15), 0.8, noise_amt=0.5, nscale=16, bump=0.5),
    "crate": mat_simple("crate", (0.45, 0.35, 0.2), 0.8, noise_amt=0.5, nscale=10, bump=0.6),
    "canvas": mat_simple("canvas", (0.38, 0.36, 0.26), 0.9, noise_amt=0.4, nscale=6, bump=0.4),
    "white": mat_simple("cloth", (0.75, 0.74, 0.7), 0.9, noise_amt=0.3, nscale=4),
    "red": mat_simple("redpaint", (0.5, 0.05, 0.04), 0.6, noise_amt=0.3),
    "brass": mat_simple("brass", (0.55, 0.4, 0.15), 0.35, 0.9, noise_amt=0.3),
    "stone": mat_simple("rearstone", (0.62, 0.57, 0.48), 0.8, noise_amt=0.35, nscale=3, bump=0.5),
    "fire": mat_fire(),
    "steel": mat_simple("steel", (0.4, 0.42, 0.44), 0.4, 0.9, noise_amt=0.3),
    "concrete": mat_simple("concrete", (0.5, 0.49, 0.46), 0.85, noise_amt=0.4, nscale=6, bump=0.5),
    "sand": mat_simple("sandbag", (0.5, 0.42, 0.28), 0.95, noise_amt=0.5, nscale=10, bump=0.8),
    "barrel": mat_objcolor("barrel", 0.6, 0.4, 0.0, 0.6),
    "lamp_glow": mat_emit("lampglow", (1.0, 0.66, 0.34), 0.0, 9.0),
    "lamp_cold": mat_emit("lampcold", (0.8, 0.9, 1.0), 0.0, 9.0),
    "tire": mat_simple("tire", (0.02, 0.02, 0.02), 0.9, noise_amt=0.0),
    "soil": mat_simple("soil", (0.13, 0.1, 0.07), 0.95, noise_amt=0.6, nscale=8, bump=0.8),
    "grass": mat_grass(),
    "armor": mat_simple("armor", (0.16, 0.18, 0.13), 0.6, 0.7, noise_amt=0.45, nscale=5, bump=0.4),
    "olive": mat_simple("olivebox", (0.18, 0.2, 0.1), 0.8, noise_amt=0.4, nscale=6),
}
# kesit malzemesi ön sahneyle aynı mantık
b = MB("section")
p = b.pos()
sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
mpn = b.node("ShaderNodeMapRange"); b.link(b.math("ADD", sep.outputs[2], b.math("MULTIPLY", b.noise(p, 1.5, 4), 0.25)), mpn.inputs[0])
mpn.inputs[1].default_value = -DEP * M; mpn.inputs[2].default_value = 0.0
bands = b.ramp(mpn.outputs[0], [(0.0, (0.09, 0.065, 0.045)), (0.4, (0.16, 0.11, 0.07)), (0.7, (0.22, 0.17, 0.12)), (0.86, (0.3, 0.27, 0.23)), (0.95, (0.4, 0.38, 0.34))])
vor = b.node("ShaderNodeTexVoronoi", i_Scale=7.0); b.link(p, vor.inputs["Vector"])
stones = b.ramp(vor.outputs["Distance"], [(0.0, (1, 1, 1)), (0.22, (0, 0, 0))])
b.set("Base Color", b.mix(b.math("MULTIPLY", stones, 0.6), bands, (0.36, 0.34, 0.31)))
b.set("Roughness", 0.95)
b.bump(b.math("ADD", stones, b.noise(p, 12, 5)), 1.0, 0.06)
MAT["section"] = b.mat
# Taranmış PBR dokular (fetch_textures.py); yoksa üretilmiş malzemeler kalır
if os.environ.get("PBR", "1") == "1":
    for k, (asset, size, tint, grime, metal) in {
        "ballast": ("gravel_stones", 1.2, (0.85, 0.82, 0.78), 0.3, 0.0),
        "sleeper": ("rough_wood", 1.2, (0.45, 0.36, 0.28), 0.3, 0.0),
        "platform": ("concrete_floor_worn_001", 3.0, (1.7, 1.65, 1.55), 0.35, 0.0),
        "rust": ("rusty_metal_02", 1.5, (0.55, 0.45, 0.38), 0.2, 0.25),
        "wood": ("brown_planks_03", 1.6, (1.0, 0.95, 0.9), 0.3, 0.0),
        "crate": ("rough_wood", 1.0, (1.0, 0.92, 0.75), 0.2, 0.0),
        "stone": ("grey_plaster_02", 3.0, (1.25, 1.18, 1.05), 0.4, 0.0),
        "concrete": ("concrete_floor_damaged_01", 2.5, (0.9, 0.88, 0.84), 0.35, 0.0),
        "soil": ("dirt", 2.5, (0.75, 0.7, 0.65), 0.35, 0.0),
        "roof": ("rusty_corrugated_iron", 1.2, (0.42, 0.4, 0.4), 0.25, 0.3),
    }.items():
        if has_tex(asset):
            MAT[k] = mat_pbr("pbr_" + k, asset, size, tint, grime, metal=metal)
    if os.environ.get("RUIN", "1") == "1":
        import ruins
        ruins.ruin_back_materials(MAT)
OBST, LIGHTS, FXP = [], [], []
parts.bind(MAT, LIGHTS, OBST, FXP)


def slab(name, x0, x1, y0, y1, ztop, zbot, top_mat, side_mat, coll=None):
    vs = [(x0, y0, zbot), (x1, y0, zbot), (x1, y1, zbot), (x0, y1, zbot), (x0, y0, ztop), (x1, y0, ztop), (x1, y1, ztop), (x0, y1, ztop)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_from(name, [tuple(g2b(*v)) for v in vs], faces, top_mat, coll or ground_coll,
                     mats=[top_mat, side_mat], face_mats=[1, 0, 1, 1, 1, 1])


# ------------------------------------------------------------------ blok, raylar, peronlar
slab("block", X0, X1, Y0, Y1, -2, -DEP, MAT["section"], MAT["section"])
slab("ballast_top", X0, X1, Y0, Y1, 0, -2, MAT["ballast"], MAT["section"])
for ty in TRACKS:
    x = X0 + m(0.3)
    while x < X1:
        box("sleeper", x, ty, 0, m(0.24), m(2.5), m(0.12), 0.0, MAT["sleeper"], ground_coll)
        x += m(0.62)
    for s in (-1, 1):
        box("rail", 0, ty + s * m(0.72), m(0.12), X1 - X0, m(0.07), m(0.15), 0.0, MAT["rail"], ground_coll)
for (a, b_) in PLATS:
    slab("platform", X0, X1, a, b_, PZ, 0, MAT["platform"], MAT["concrete"])
    box("platedge", 0, b_ - m(0.2), PZ, X1 - X0, m(0.4), 1, 0.0, MAT["edge"], ground_coll)
    box("platedge", 0, a + m(0.2), PZ, X1 - X0, m(0.4), 1, 0.0, MAT["edge"], ground_coll)
# önde ot bitmiş toprak şerit
slab("verge", X0, X1, m(7.6), Y1, m(0.05), -2, MAT["grass"], MAT["section"])
# gar binasının arka cephesi (en arkada) ve dökme demir sundurma sütunları
box("rear", 0, Y0 + m(0.2), 0, X1 - X0, m(0.4), m(9.5), 0.0, MAT["stone"])
for k in range(-6, 7):
    x = m(k * 2.0)
    for z0 in (m(1.4), m(5.0)):
        box("rearwin", x, Y0 + m(0.42), z0, m(1.0), 1, m(2.4), 0.0, MAT["glass"])
for k in range(-6, 7):
    box("pilaster", m(k * 2.0 + 1.0), Y0 + m(0.5), 0, m(0.4), m(0.2), m(9.5), 0.0, MAT["stone"])
box("rear_cornice", 0, Y0 + m(0.55), m(4.2), X1 - X0, m(0.35), m(0.3), 0.0, MAT["stone"])
box("rear_cornice2", 0, Y0 + m(0.6), m(9.2), X1 - X0, m(0.5), m(0.35), 0.0, MAT["stone"])


# ------------------------------------------------------------------ vagonlar
def bogie(x, y):
    box("bogie", x, y, m(0.2), m(2.2), m(2.0), m(0.35), 0.0, MAT["iron"])
    for dx in (-0.65, 0.65):
        for s in (-1, 1):
            w = cylinder("wheel", 0, 0, -m(0.05), m(0.45), m(0.1), MAT["rust"], 18)
            w.rotation_euler = (math.pi / 2, 0, 0)
            w.location = g2b(x + m(dx), y + s * m(0.72), m(0.45))


def wagon_body(w):
    y, x0, x1 = w["y"], w["x0"], w["x1"]
    W, Z0, H = m(2.9), m(1.05), m(2.75)
    body = box("body_" + w["id"], (x0 + x1) / 2, y, Z0, x1 - x0, W, H, 0.0, MAT["wagon"], bevel=0.15)
    body.color = (*w["color"], 1)
    vs, fs = [], []
    n = 10
    for i in range(n + 1):
        a = math.pi * i / n
        for xx in (x0 + 6, x1 - 6):
            vs.append(tuple(g2b(xx, y + math.cos(a) * (W / 2 + 2), Z0 + H + math.sin(a) * m(0.35))))
    for i in range(n):
        fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    fs.append(tuple(2 * i for i in range(n + 1)))
    fs.append(tuple(2 * i + 1 for i in reversed(range(n + 1))))
    mesh_from("roof", vs, fs, MAT["roof"], smooth=True)
    bogie(x0 + m(2.0), y); bogie(x1 - m(2.0), y)
    box("frame", (x0 + x1) / 2, y, m(0.55), x1 - x0 - m(0.4), m(2.4), m(0.5), 0.0, MAT["iron"])
    for xx in (x0 - m(0.2), x1 + m(0.2)):
        for s in (-1, 1):
            c = cylinder("buffer", 0, 0, 0, m(0.15), m(0.3), MAT["iron"], 12)
            c.rotation_euler = (0, math.pi / 2, 0); c.location = g2b(xx - (m(0.15) if xx > x1 else -m(0.15)) * 0 , y + s * m(0.85), m(0.95))
    # alt kenar çizgisi ve kirlenme şeridi
    box("skirt", (x0 + x1) / 2, y + W / 2 + 1, Z0, x1 - x0 - m(0.2), 1, m(0.25), 0.0, MAT["iron"])
    return W, Z0, H


for w in WAGONS:
    if w["kind"] in ("coach", "box"):
        W, Z0, H = wagon_body(w)
        y, x0, x1 = w["y"], w["x0"], w["x1"]
        face = y + W / 2 + 1.0
        if w["kind"] == "coach":
            x = x0 + m(1.4)
            while x < x1 - m(1.6):
                box("win", x, face + 0.4, Z0 + m(1.15), m(0.9), 1, m(0.85), 0.0, MAT["glass"])
                box("winframe", x, face + 0.2, Z0 + m(1.05), m(1.05), 1, m(1.05), 0.0, MAT["iron"])
                x += m(1.35)
            for xx in (x0 + m(0.55), x1 - m(0.55)):
                box("door", xx, face + 0.5, Z0 + m(0.1), m(0.75), 1, m(2.2), 0.0, MAT["iron"])
                for k in range(3):
                    box("step", xx, face + m(0.25), m(0.35) + k * m(0.25), m(0.6), m(0.4), m(0.05), 0.0, MAT["iron"])
        else:
            xc = (x0 + x1) / 2
            box("opening", xc, face + 0.4, Z0 + m(0.1), m(2.6), 1, m(2.3), 0.0, MAT["glass"])
            sd = box("slidedoor", xc + m(2.7), face + m(0.08), Z0 + m(0.05), m(2.6), m(0.06), m(2.45), 0.0, MAT["wagon"])
            sd.color = (*w["color"], 1)
            x = x0 + m(0.4)
            while x < x1 - m(0.3):
                box("rib", x, face + 0.6, Z0, m(0.08), 1, H, 0.0, MAT["iron"])
                x += m(0.9)
            # rampa
            box("ramp", xc, face + m(0.7), m(0.05), m(2.2), m(1.4), m(0.1), 0.0, MAT["wood"])
        OBST.append({"kind": "rect", "x0": x0 - m(0.3), "x1": x1 + m(0.3), "y0": y - W / 2 - m(0.1), "y1": y + W / 2 + m(0.1)})

# lokomotif: evreye göre hurdadan zırhlıya (0 enkaz, 1 iskelet raylarda, 2 kazan, 3 yürüyen aksam, 4 kabin+tender, 5 zırhlı)
ST = args.stage
L = WAGONS[4]
ly, lx0, lx1 = L["y"], L["x0"], L["x1"]
sr = random.Random(500 + ST)
dz = -m(0.35) if ST == 0 else 0.0          # enkazda gövde tekerleksiz, takozlara çökmüş
BOIL = MAT["rust"] if ST <= 1 else MAT["iron"]
ARM = MAT["armor"]


def hcyl(name, x, y, z, r, length, mat, verts=32):
    c = cylinder(name, 0, 0, 0, r, length, mat, verts)
    c.rotation_euler = (0, math.pi / 2, 0); c.location = g2b(x, y, z)
    return c


def wheel(name, x, y, z, r, w, mat, verts=24, flat=False):
    c = cylinder(name, 0, 0, -w / 2, r, w, mat, verts)
    c.rotation_euler = (0 if flat else math.pi / 2, 0, sr.uniform(-0.3, 0.3) if flat else 0); c.location = g2b(x, y, z)
    return c


_pre_loco = set(bpy.data.objects)
box("loco_frame", (lx0 + lx1) / 2, ly, m(0.45) + dz, lx1 - lx0, m(2.2), m(0.4), 0.0, MAT["rust"] if ST <= 1 else MAT["iron"])
if ST == 0:
    for xx in (lx0 + m(1.0), lx0 + m(4.5), lx1 - m(1.5)):
        box("cribbing", xx, ly, 0, m(0.9), m(1.8), m(0.45), sr.uniform(-0.1, 0.1), MAT["sleeper"])
bl = (lx1 - m(3.4)) - (lx0 + m(1.0))
hcyl("boiler", lx0 + m(1.0), ly, m(2.1) + dz, m(1.0), bl, BOIL)
if ST <= 1:
    # paslı, delik deşik kazan: kurum delikleri, sarkan saclar
    for k in range(9 if ST == 0 else 5):
        a = sr.uniform(0.2, 2.6)
        xx = lx0 + m(1.4) + sr.uniform(0, bl - m(0.8))
        box("hole", xx, ly + math.cos(a) * m(1.0), m(2.1) + dz + math.sin(a) * m(0.95) - m(0.15), m(sr.uniform(0.3, 0.6)), m(0.08), m(sr.uniform(0.2, 0.4)), 0.0, MAT["tire"])
    for k in range(4):
        box("loose_plate", lx0 + m(1.5) + k * m(1.4), ly + m(1.05), m(1.2) + dz, m(0.9), m(0.04), m(0.7), sr.uniform(-0.3, 0.3), MAT["rust"])
else:
    for k in range(1, 5):
        hcyl("band", lx0 + m(1.0) + bl * k / 5, ly, m(2.1), m(1.04), m(0.08), MAT["brass"] if ST >= 3 else MAT["steel"])
    if ST <= 3:   # yeni perçinli yamalar
        for k in range(6):
            a = sr.uniform(0.4, 2.4)
            box("patch", lx0 + m(1.6) + sr.uniform(0, bl - m(1.2)), ly + math.cos(a) * m(1.02), m(2.1) + math.sin(a) * m(0.98) - m(0.2),
                m(sr.uniform(0.5, 0.9)), m(0.05), m(sr.uniform(0.35, 0.55)), 0.0, MAT["steel"])
hcyl("smokebox", lx0, ly, m(2.1) + dz, m(1.05), m(1.0), MAT["rust"] if ST <= 1 else MAT["iron"])
if ST <= 1:
    cylinder("chimney_stub", lx0 + m(0.6), ly, m(2.9) + dz, m(0.3), m(0.35), MAT["rust"], 14)
else:
    cylinder("chimney", lx0 + m(0.6), ly, m(2.9), m(0.28), m(1.2), MAT["iron"], 16, r_top=m(0.34))
    cylinder("dome", (lx0 + lx1) / 2 - m(1.0), ly, m(2.95), m(0.4), m(0.55), MAT["brass"], 16, r_top=m(0.25))
    cylinder("sanddome", (lx0 + lx1) / 2 + m(0.6), ly, m(2.95), m(0.32), m(0.4), MAT["iron"], 16, r_top=m(0.22))
# kabin
cx = lx1 - m(2.2)
if ST <= 2:
    for sx in (-1, 1):   # yalnız iskelet dikmeler
        for sy in (-1, 1):
            box("cabpost", cx + sx * m(1.4), ly + sy * m(1.1), m(0.85) + dz, m(0.12), m(0.12), m(3.0) if not (ST == 0 and sx > 0) else m(1.6), 0.0, MAT["rust"])
    box("cabfloor", cx, ly, m(0.85) + dz, m(3.0), m(2.4), m(0.1), 0.0, MAT["rust"])
    if ST == 0:
        box("cabwall_ruin", cx, ly - m(1.15), m(0.85) + dz, m(3.0), m(0.06), m(1.4), 0.0, MAT["rust"])
elif ST == 3:
    box("cabwall_b", cx, ly - m(1.15), m(0.85), m(3.0), m(0.08), m(3.0), 0.0, MAT["iron"])
    box("cabwall_f", cx - m(1.45), ly, m(0.85), m(0.08), m(2.4), m(3.0), 0.0, MAT["iron"])
    for sy in (-1, 1):
        box("cabpost", cx + m(1.4), ly + sy * m(1.1), m(0.85), m(0.12), m(0.12), m(3.0), 0.0, MAT["iron"])
    box("cabwall_half", cx, ly + m(1.15), m(0.85), m(3.0), m(0.08), m(1.2), 0.0, MAT["iron"])
else:
    cab = box("cab", cx, ly, m(0.85), m(3.0), m(2.4), m(3.0), 0.0, MAT["wagon"] if ST == 4 else ARM, bevel=0.12)
    cab.color = (0.05, 0.05, 0.05, 1)
    box("cabroof", cx, ly, m(3.85), m(3.4), m(2.7), m(0.15), 0.0, MAT["roof"] if ST == 4 else ARM)
    if ST == 4:
        box("cabwin", cx, ly + m(1.21), m(2.5), m(1.4), 1, m(0.85), 0.0, MAT["glass"])
    else:
        for k in range(3):   # zırh mazgalları
            box("slit", cx - m(0.9) + k * m(0.9), ly + m(1.23), m(2.7), m(0.5), 1, m(0.12), 0.0, MAT["tire"])
# ön tampon, mahmuz
if ST >= 3:
    box("buffer_beam", lx0 - m(0.1), ly, m(0.75), m(0.2), m(2.3), m(0.45), 0.0, MAT["red"] if ST < 5 else ARM)
    if ST < 5:
        box("cowcatcher", lx0 - m(0.35), ly, m(0.15), m(0.5), m(1.8), m(0.6), 0.0, MAT["red"])
    else:   # kar küreği gibi çelik saban
        vs = [(lx0 - m(1.6), ly, m(0.08)), (lx0 - m(0.2), ly - m(1.35), m(0.08)), (lx0 - m(0.2), ly + m(1.35), m(0.08)),
              (lx0 - m(1.2), ly, m(1.3)), (lx0 - m(0.2), ly - m(1.35), m(1.4)), (lx0 - m(0.2), ly + m(1.35), m(1.4))]
        mesh_from("plow", [tuple(g2b(*v)) for v in vs], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (0, 2, 5, 3), (1, 4, 5, 2)], ARM)
elif ST >= 1:
    box("buffer_beam", lx0 - m(0.1), ly, m(0.75), m(0.2), m(2.3), m(0.45), 0.0, MAT["rust"])
# tekerlekler ve aksam
DRV = [lx0 + m(2.8), lx0 + m(5.0), lx0 + m(7.2)]
if ST == 0:
    for k, xx in enumerate(DRV[:2]):   # sökülmüş tekerlekler yerde, çamurda
        wheel("drive_loose", xx + m(0.8), ly + m(2.0) + k * m(0.3), m(0.08), m(0.75), m(0.16), MAT["rust"], flat=True)
    wheel("drive_loose", lx0 - m(1.2), ly - m(1.7), m(0.75), m(0.75), m(0.16), MAT["rust"])
else:
    for xx in DRV:
        for s in (-1, 1):
            wheel("drive", xx, ly + s * m(0.95), m(0.8), m(0.75), m(0.16), MAT["rust"] if ST <= 2 else MAT["red"])
            if ST >= 3:
                wheel("hub", xx, ly + s * m(1.04), m(0.8), m(0.2), m(0.05), MAT["steel"], 12)
    if ST >= 3:
        box("rod", lx0 + m(5.0), ly + m(1.12), m(0.75), m(4.6), m(0.08), m(0.12), 0.0, MAT["steel"])
        box("mainrod", lx0 + m(2.2), ly + m(1.16), m(0.95), m(3.0), m(0.07), m(0.14), -0.0, MAT["steel"])
        for s in (-1, 1):
            hcyl("cylinder", lx0 + m(0.4), ly + s * m(1.05), m(0.95), m(0.32), m(1.1), MAT["iron"] if ST < 5 else ARM, 20)
if ST >= 2:
    box("running_board", (lx0 + lx1) / 2 - m(1.0), ly + m(1.15), m(1.3), lx1 - lx0 - m(3.5), m(0.3), m(0.05), 0.0, MAT["iron"])
if ST >= 4:
    cylinder("headlamp", lx0 - m(0.05), ly, m(3.0), m(0.18), m(0.3), MAT["brass"], 12)
    FXP.append({"kind": "smoke", "p": [lx0 + m(0.6), ly, m(4.3)], "s": 0.9 if ST == 4 else 1.2})
# zırh: kazanı saran çokgen çelik kılıf, perçin şeritleri, taret
if ST == 5:
    ax0, ax1 = lx0 + m(0.5), lx1 - m(3.3)
    for sg in (-1, 1):
        # içe yatık perçinli zırh levhaları: altta 1.12 m, üstte 0.78 m; levhalar arası derz, pas akıntısı
        n = 5
        for k in range(n):
            xa = ax0 + (ax1 - ax0) * k / n + m(0.02)
            xb = ax0 + (ax1 - ax0) * (k + 1) / n - m(0.02)
            ya, yb = ly + sg * m(1.14), ly + sg * m(0.8)
            za, zb = m(1.12), m(2.95)
            vs = [(xa, ya, za), (xb, ya, za), (xb, yb, zb), (xa, yb, zb), (xa, ya - sg * m(0.06), za), (xb, ya - sg * m(0.06), za), (xb, yb - sg * m(0.06), zb), (xa, yb - sg * m(0.06), zb)]
            fs = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
            if sg < 0:
                fs = [tuple(reversed(f)) for f in fs]
            mesh_from("armor_plate", [tuple(g2b(*v)) for v in vs], fs, ARM)
            for j in range(4):   # perçin sıraları
                t = (j + 0.5) / 4
                box("rivets", (xa + xb) / 2, ya + (yb - ya) * t + sg * m(0.02), za + (zb - za) * t, xb - xa - m(0.1), m(0.03), m(0.03), 0.0, MAT["iron"])
            if sr.random() < 0.7:
                xs = sr.uniform(xa + m(0.2), xb - m(0.2))
                box("streak", xs, ya + (yb - ya) * 0.5 + sg * m(0.03), za + m(0.1), m(sr.uniform(0.1, 0.3)), m(0.02), m(sr.uniform(0.6, 1.2)), 0.0, MAT["rust"])
        box("mazgal", (ax0 + ax1) / 2, ly + sg * m(0.98), m(2.1), m(0.6), m(0.06), m(0.14), 0.0, MAT["tire"])
    for k in range(6):   # üst kenarda kum torbaları
        box("bag", ax0 + m(0.5) + k * m(0.9), ly + m(0.6), m(2.95), m(0.6), m(0.32), m(0.22), 0.1, MAT["sand"], bevel=0.12)
# tender (kömür vagonu)
tx = lx1 + m(2.8)
if ST <= 1:
    for k in range(7):   # tenderin yerinde sökülmüş paslı saclar
        box("scrap_plate", tx + sr.uniform(-m(1.8), m(1.8)), ly + sr.uniform(-m(1.0), m(1.0)), k * m(0.06), m(sr.uniform(0.8, 1.8)), m(sr.uniform(0.6, 1.2)), m(0.05), sr.uniform(0, 3), MAT["rust"])
    if ST == 1:
        bogie(tx, ly)
elif ST <= 3:
    bogie(tx, ly)
    box("tender_frame", tx, ly, m(0.75), m(4.0), m(2.3), m(0.25), 0.0, MAT["rust"])
    box("tender_wall", tx, ly - m(1.15), m(1.0), m(4.0), m(0.08), m(1.2), 0.0, MAT["rust"])
else:
    box("tender", tx, ly, m(0.95), m(4.0), m(2.5), m(1.9), 0.0, MAT["rust"] if ST == 4 else ARM, bevel=0.1)
    bogie(tx, ly)
    for i in range(25):
        icoblob("coal", tx + rnd.uniform(-m(1.6), m(1.6)), ly + rnd.uniform(-m(0.9), m(0.9)), m(2.85), m(rnd.uniform(0.15, 0.3)), MAT["iron"], (1, 1, 0.6), 1)
    if ST == 5:   # tender üstünde kum torbalı makineli taret
        cylinder("turret", tx + m(0.6), ly, m(2.85), m(0.75), m(0.6), ARM, 20)
        cylinder("turret_top", tx + m(0.6), ly, m(3.45), m(0.6), m(0.12), ARM, 20)
        box("turret_gun", tx - m(0.2), ly, m(3.15), m(1.4), m(0.1), m(0.1), 0.0, MAT["iron"])
        for k in range(8):
            a = k * 0.8
            box("bag", tx + m(0.6) + math.cos(a) * m(1.0), ly + math.sin(a) * m(1.0), m(2.85), m(0.55), m(0.3), m(0.22), a + math.pi / 2, MAT["sand"], bevel=0.12)
OBST.append({"kind": "rect", "x0": lx0 - m(0.6), "x1": lx1 + m(5.0), "y0": ly - m(1.4), "y1": ly + m(1.4)})
LOCO = set(bpy.data.objects) - _pre_loco
# enkaz: lokomotifin üstünde ve çevresinde moloz, kırık kalaslar
if ST == 0:
    for i in range(40):
        icoblob("debris", lx0 + sr.uniform(0, lx1 - lx0), ly + sr.uniform(-m(1.6), m(1.6)), sr.choice([0, m(2.9)]) + dz * 0, m(sr.uniform(0.12, 0.3)), MAT["concrete"], (1, 1, 0.55), 1)
    for k in range(6):
        box("beam", lx0 + sr.uniform(0, lx1 - lx0), ly + sr.uniform(-m(1.5), m(1.5)), m(sr.choice([0.05, 2.9])), m(2.4), m(0.2), m(0.2), sr.uniform(0, 3), MAT["wood"])
# iskele ve vinç (onarım süresince; zırhlı trende sökülmüş)
if 1 <= ST <= 4:
    for xx in (lx0 + m(1.5), lx0 + m(5.5)):
        for yy in (ly + m(1.6), ly + m(2.6)):
            cylinder("scaff", xx, yy, 0, m(0.05), m(4.2), MAT["steel"], 6)
        box("plank", xx, ly + m(2.1), m(2.4), m(0.4), m(1.3), m(0.06), 0.0, MAT["wood"])
    box("plank_long", lx0 + m(3.5), ly + m(2.1), m(2.4), m(4.4), m(0.5), m(0.06), 0.0, MAT["wood"])
if 1 <= ST <= 4:
    for xx in (lx0 - m(1.8), lx0 + m(2.2)):
        for yy in (ly - m(1.9), ly + m(1.9)):
            box("gantry_leg", xx, yy, 0, m(0.2), m(0.2), m(6.0), 0.0, MAT["rust"])
        box("gantry_beam", xx, ly, m(6.0), m(0.25), m(4.0), m(0.25), 0.0, MAT["rust"])
    box("gantry_top", lx0 + m(0.2), ly, m(6.2), m(4.3), m(0.3), m(0.25), 0.0, MAT["rust"])
    cylinder("chain", lx0 + m(0.6), ly, m(3.4), m(0.03), m(2.8), MAT["iron"], 6)
    if ST >= 2:
        box("hook_load", lx0 + m(0.6), ly, m(3.1), m(0.5), m(0.5), m(0.3), 0.0, MAT["steel"])
else:
    for k in range(10):   # sefere hazır: kum torbası siperli ön peron
        box("bag", lx0 - m(1.4) + k * m(0.62), ly + m(2.1), 0, m(0.6), m(0.32), m(0.24), 0.0, MAT["sand"], bevel=0.12)
        box("bag", lx0 - m(1.1) + k * m(0.62), ly + m(2.1), m(0.24), m(0.6), m(0.32), m(0.24), 0.0, MAT["sand"], bevel=0.12)

# ------------------------------------------------------------------ silahhane: limandan sürüklenmiş 20'lik konteyner (ön hat, solda)
CON = {"x0": m(-13.4), "x1": m(-7.35), "y": TRACKS[2]}


def container(x0, x1, yc, z0, col, open_side=False, seed=0, ribs_mat=None):
    cr = random.Random(seed)
    W, H = m(2.44), m(2.59)
    xc = (x0 + x1) / 2
    paint = MAT["wagon"]
    y0, y1 = yc - W / 2, yc + W / 2
    # taban, köşe dikmeleri, üst/alt kirişler
    box("con_floor", xc, yc, z0, x1 - x0, W, m(0.16), 0.0, MAT["iron"])
    for xx in (x0 + m(0.08), x1 - m(0.08)):
        for yy in (y0 + m(0.08), y1 - m(0.08)):
            box("con_post", xx, yy, z0, m(0.16), m(0.16), H, 0.0, paint).color = (*col, 1)
            for zz in (z0, z0 + H - m(0.12)):
                box("con_cast", xx, yy, zz, m(0.18), m(0.18), m(0.12), 0.0, MAT["iron"])
    for yy in (y0 + m(0.06), y1 - m(0.06)):
        for zz in (z0 + m(0.0), z0 + H - m(0.14)):
            box("con_rail", xc, yy, zz, x1 - x0, m(0.13), m(0.14), 0.0, paint).color = (*col, 1)
    box("con_roof", xc, yc, z0 + H - m(0.06), x1 - x0 - m(0.1), W - m(0.1), m(0.06), 0.0, paint).color = (*col, 1)
    # oluklu yan duvarlar: arkada tam, önde (kameraya bakan) açılmış ya da tam
    def wall(xa, xb, yy, zt=H):
        o = box("con_wall", (xa + xb) / 2, yy, z0 + m(0.14), xb - xa, m(0.05), zt - m(0.28), 0.0, paint); o.color = (*col, 1)
        x = xa + m(0.14)
        while x < xb - m(0.1):
            box("con_rib", x, yy + (m(0.035) if yy > yc else -m(0.035)), z0 + m(0.14), m(0.14), m(0.04), zt - m(0.28), 0.0, paint).color = (*col, 1)
            x += m(0.28)
    wall(x0, x1, y0 + m(0.05))
    if open_side:
        op0, op1 = x0 + m(1.0), x1 - m(1.3)
        wall(x0, op0, y1 - m(0.05)); wall(op1, x1, y1 - m(0.05))
        # kesilmiş levha kenarları: kaynak izi, katlanmış sac tente
        vs = [(op0, y1, z0 + H - m(0.15)), (op1, y1, z0 + H - m(0.15)), (op1, y1 + m(1.0), z0 + H - m(0.45)), (op0, y1 + m(1.0), z0 + H - m(0.45))]
        mesh_from("con_flap", [tuple(g2b(*v)) for v in vs], [(0, 1, 2, 3), (3, 2, 1, 0)], MAT["rust"])
        for xx in (op0 + m(0.1), op1 - m(0.1)):
            cylinder("flap_prop", xx, y1 + m(0.95), 0, m(0.035), z0 + H - m(0.45), MAT["steel"], 6)
        # iç: arka duvarda silah rafı, cephane sandıkları, tezgâh, asılı lamba
        box("con_inside", (op0 + op1) / 2, yc, z0 + m(0.16), op1 - op0, m(0.05), H - m(0.3), 0.0, MAT["wood"])
        box("rack", (op0 + op1) / 2, y0 + m(0.25), z0 + m(1.0), op1 - op0 - m(0.4), m(0.1), m(0.08), 0.0, MAT["wood"])
        box("rack2", (op0 + op1) / 2, y0 + m(0.25), z0 + m(1.9), op1 - op0 - m(0.4), m(0.1), m(0.08), 0.0, MAT["wood"])
        x = op0 + m(0.4)
        while x < op1 - m(0.3):
            lean = cr.uniform(-0.08, 0.08)
            g = box("rack_gun", x, y0 + m(0.32), z0 + m(0.3), m(0.06), m(0.08), m(1.15), 0.0, MAT["iron"])
            g.rotation_euler[1] = lean
            box("rack_stock", x, y0 + m(0.32), z0 + m(0.18), m(0.1), m(0.12), m(0.3), 0.0, MAT["wood"])
            x += m(0.24)
        for k in range(5):
            bx = op0 + m(0.5) + k * m(0.62)
            box("ammo_box", bx, yc + m(0.55), z0 + m(0.16), m(0.55), m(0.32), m(0.25), cr.uniform(-0.1, 0.1), MAT["olive"], bevel=0.05)
            if k % 2 == 0:
                box("ammo_box", bx, yc + m(0.55), z0 + m(0.41), m(0.55), m(0.32), m(0.25), cr.uniform(-0.15, 0.15), MAT["olive"], bevel=0.05)
        box("con_bench", op1 - m(0.9), yc - m(0.4), z0 + m(0.16), m(1.4), m(0.6), m(0.85), 0.0, MAT["wood"])
        cylinder("con_lamp", (op0 + op1) / 2, yc, z0 + H - m(0.55), m(0.09), m(0.16), MAT["lamp_glow"], 10)
    else:
        wall(x0, x1, y1 - m(0.05))
    # kapı ucu: kilit kolları
    for yy in (yc - m(0.6), yc - m(0.2), yc + m(0.2), yc + m(0.6)):
        cylinder("lockbar", x1 + m(0.03), yy, z0 + m(0.15), m(0.025), H - m(0.3), MAT["steel"], 6)
    box("door_end", x1 - m(0.02), yc, z0 + m(0.14), m(0.05), W - m(0.2), H - m(0.28), 0.0, paint).color = (*col, 1)
    box("end_wall", x0 + m(0.02), yc, z0 + m(0.14), m(0.05), W - m(0.2), H - m(0.28), 0.0, paint).color = (*col, 1)
    # pas akıntıları
    for k in range(cr.randint(5, 9)):
        box("rust_streak", cr.uniform(x0 + m(0.3), x1 - m(0.3)), y1 + m(0.06) if not open_side else y0 - m(0.06), z0 + m(cr.uniform(0.4, 1.4)),
            m(cr.uniform(0.06, 0.22)), m(0.02), m(cr.uniform(0.5, 1.1)), 0.0, MAT["rust"])
    OBST.append({"kind": "rect", "x0": x0 - m(0.1), "x1": x1 + m(0.1), "y0": y0 - m(0.1), "y1": y1 + m(0.1)})


container(CON["x0"], CON["x1"], CON["y"], 0.0, (0.1, 0.2, 0.3), open_side=True, seed=3)
# sağ uç: üst üste çevre duvarı konteynerleri (10'luk), paslı
_pre_rc = set(bpy.data.objects)
container(m(10.75), m(13.8), TRACKS[2], 0.0, (0.42, 0.14, 0.08), seed=5)
container(m(10.9), m(13.95), TRACKS[2], m(2.59), (0.25, 0.3, 0.22), seed=6)
RAIL_CON = set(bpy.data.objects) - _pre_rc   # final sahnesinde yol açılır (ray boşaltılır)

# ------------------------------------------------------------------ vagon yanlarındaki işlev eşyaları (peronlarda, vagonun kameraya bakan yanında)
rr = random.Random(11)


def crate(x, y, z, s=None):
    s = s or m(rr.uniform(0.6, 0.85))
    return box("crate", x, y, z, s, s, s * rr.uniform(0.8, 1.0), rr.uniform(-0.2, 0.2), MAT["crate"], bevel=0.04)


P1 = (PLATS[1][0] + PLATS[1][1]) / 2   # orta peron (koğuş/revir önü)
P2 = (PLATS[2][0] + PLATS[2][1]) / 2   # ön peron (atölye/depo önü)
# koğuş önü: çamaşır ipi, battaniyeler, kamp ateşi
for xx in (m(-12.0), m(-7.0), m(-2.2)):
    cylinder("pole", xx, P1 - m(0.6), PZ, m(0.04), m(1.8), MAT["wood"], 6)
box("line", m(-7.1), P1 - m(0.6), PZ + m(1.75), m(9.8), 1, 1, 0.0, MAT["iron"])
for i in range(12):
    xx = m(-11.6) + i * m(0.8)
    box("laundry", xx, P1 - m(0.6), PZ + m(1.0), rr.uniform(m(0.4), m(0.7)), m(0.04), rr.uniform(m(0.5), m(0.7)), 0.0, MAT["white"] if i % 3 else MAT["canvas"])
VY = m(8.3)    # öndeki toprak şerit: kamp yeri
for i in range(4):
    box("bedroll", m(-12.0) + i * m(1.1), VY + m(0.1), m(0.05), m(0.75), m(1.7), m(0.15), rr.uniform(-0.1, 0.1), MAT["canvas"], bevel=0.1)
if os.environ.get("RUIN", "1") != "1":
    cylinder("campring", m(-6.8), VY, m(0.05), m(0.45), m(0.15), MAT["concrete"], 12)
for k in range(6 if os.environ.get("RUIN", "1") != "1" else 0):
    a = k * 1.05
    box("log", m(-6.8) + math.cos(a) * m(0.25), VY + math.sin(a) * m(0.25), m(0.12), m(0.6), m(0.1), m(0.1), a, MAT["wood"])
FXP.append({"kind": "fire", "p": [m(-6.8), VY, m(0.2)], "s": 0.8})
FXP.append({"kind": "smoke", "p": [m(-6.8), VY, m(0.6)], "s": 0.7})
for (x, y) in ((m(-8.4), VY - m(0.2)), (m(-5.2), VY + m(0.2))):
    box("seatlog", x, y, m(0.05), m(0.35), m(1.2), m(0.35), 0.0, MAT["wood"])
# revir önü: sedyeler, ilaç dolabı, tente
for i in range(3):
    xx = m(7.4) + i * m(1.2)
    box("stretcher", xx, VY, m(0.5), m(0.75), m(2.0), m(0.08), 0.0, MAT["white"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("leg", xx + sx * m(0.3), VY + sy * m(0.85), m(0.05), m(0.05), m(0.05), m(0.45), 0.0, MAT["steel"])
box("cabinet", m(9.6), P1 - m(0.6), PZ, m(1.5), m(0.6), m(1.75), 0.0, MAT["white"])
box("cabinet_mark", m(9.6), P1 - m(0.29), PZ + m(1.05), m(0.45), 1, m(0.45), 0.0, MAT["red"])
for xx in (m(1.2), m(9.0)):
    for yy in (P1 - m(1.0), P1 + m(1.0)):
        cylinder("tentpole", xx, yy, PZ, m(0.04), m(2.4), MAT["steel"], 6)
box("awning", m(5.1), P1, PZ + m(2.4), m(8.2), m(2.2), m(0.05), 0.0, MAT["canvas"])
# atölye önü: tezgâh, örs, kaynak tüpleri, ocak, kıvılcımlar
box("bench", m(-9.5), P2, PZ, m(3.0), m(0.9), m(0.8), 0.0, MAT["wood"])
box("benchtop", m(-9.5), P2, PZ + m(0.8), m(3.1), m(1.0), m(0.08), 0.0, MAT["wood"])
box("vise", m(-10.6), P2, PZ + m(0.88), m(0.25), m(0.25), m(0.25), 0.0, MAT["iron"])
cylinder("anvil_base", m(-6.8), P2 + m(0.2), PZ, m(0.25), m(0.55), MAT["wood"], 10)
box("anvil", m(-6.8), P2 + m(0.2), PZ + m(0.55), m(0.75), m(0.3), m(0.25), 0.0, MAT["iron"], bevel=0.05)
for i in range(3):
    cylinder("gastank", m(-4.4) + i * m(0.35), P2 - m(0.5), PZ, m(0.15), m(1.3), MAT["red"] if i % 2 else MAT["steel"], 12)
cylinder("forge", m(-3.4), P2 + m(0.4), PZ, m(0.45), m(0.6), MAT["concrete"], 14)
FXP.append({"kind": "fire", "p": [m(-3.4), P2 + m(0.4), PZ + m(0.6)], "s": 0.5})
FXP.append({"kind": "sparks", "p": [m(-6.8), P2 + m(0.2), PZ + m(0.85)], "s": 0.6})
# depo önü: sandık yığınları, variller, kum torbaları
for i in range(12):
    xx = m(3.2) + (i % 6) * m(0.95) + rr.uniform(-4, 4)
    yy = P2 + (i // 6) * m(0.9) - m(0.4) + rr.uniform(-4, 4)
    crate(xx, yy, PZ, m(0.8))
    if i % 3 == 0:
        crate(xx, yy, PZ + m(0.75), m(0.7))
for i in range(5):
    make_barrel(m(9.2) + (i % 3) * m(0.68), P2 - m(0.3) + (i // 3) * m(0.68), z=PZ, col=rr.choice([(0.12, 0.2, 0.3), (0.35, 0.08, 0.05), (0.15, 0.25, 0.12)]))
# lokomotif önü: ray parçaları, kömür yığını
for i in range(6):
    box("railpiece", m(-1.0) + rr.uniform(-m(0.3), m(0.3)), m(8.3) + i * m(0.1), 0, m(6.0), m(0.1), m(0.12), 0.02, MAT["rust"])
for (x, y) in ((m(-12.0), m(8.2)), (m(12.0), m(8.0)), (m(-12.5), m(-3.2)), (m(12.5), m(3.0))):
    make_lamp(x, y, lit=False, arms=1)

if os.environ.get("RUIN", "1") == "1":
    import ruins
    SPOTS_HINT = [[[m(-8.0), m(8.0)], [m(-5.6), m(8.6)], [m(-7.4), m(8.9)], [m(-6.0), m(7.8)], [m(-10.5), m(8.6)], [m(-9.0), m(8.9)]],
                  [[m(6.6), m(8.4)], [m(10.6), m(8.5)]], [[m(-8.6), P2 + m(0.8)], [m(-6.8), P2 + m(0.9)]],
                  [[m(5.0), P2 + m(1.0)], [m(8.4), P2 + m(1.0)]], [[m(-1.0), TRACKS[2] + m(2.1)], [m(1.5), m(8.0)]], [[m(-7.0), m(7.7)], [m(-6.4), m(8.7)]]]
    ruins.dress_back(globals())

# ------------------------------------------------------------------ ışık ve render
# final sahnesi: tren ayrı katman (gölge yakalayıcı zeminle), boş raylar ayrı görüntü
_only0 = args.only.split(",")
if "loco" in _only0:
    for ob in list(bpy.data.objects):
        if ob not in LOCO and ob.type in ("MESH", "CURVE"):
            ob.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    sh = bpy.context.active_object
    sh.scale = ((lx1 - lx0 + m(30)) * M, m(9) * M, 1)
    sh.location = g2b((lx0 + lx1) / 2, ly, 0.0)
    sh.is_shadow_catcher = True
if "noloco" in _only0:
    for ob in LOCO | RAIL_CON:
        ob.hide_render = True
apply_rotation()
setup_day_light(energy=4.4, elev_deg=42, du=-0.15, dv=1.0, exposure=-1.3)
sc.render.film_transparent = True
info = setup_camera(-800.0, -400.0, 1600.0, 740.0, args.scale)


def wagon_rect(x0, x1, y, ztop, W):
    pts = [project(xx, yy, zz) for xx in (x0, x1) for yy in (y - W / 2, y + W / 2) for zz in (0, ztop)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]


spots = {
    "kogus": [[m(-8.0), m(8.0)], [m(-5.6), m(8.6)], [m(-7.4), m(8.9)], [m(-6.0), m(7.8)], [m(-10.5), m(8.6)], [m(-9.0), m(8.9)]],
    "revir": [[m(6.6), m(8.4)], [m(10.6), m(8.5)]],
    "atolye": [[m(-8.6), P2 + m(0.8)], [m(-6.8), P2 + m(0.9)]],
    "depo": [[m(5.0), P2 + m(1.0)], [m(8.4), P2 + m(1.0)]],
    "lokomotif": [[m(-1.0), TRACKS[2] + m(2.1)], [m(1.5), m(8.0)]],
    "silahhane": [[m(-7.0), m(7.7)], [m(-6.4), m(8.7)]],
}
layout = {"iso": info, "platform_z": PZ, "platforms": [list(p) for p in PLATS], "block": [X0, X1, Y0, Y1],
          "wagons": [], "spots": spots, "obstacles": OBST, "fx": FXP, "spot_z": {"kogus": 0.0, "revir": 0.0, "atolye": PZ, "depo": PZ, "lokomotif": 0.0, "silahhane": 0.0}, "stage": ST}
for w in WAGONS:
    x1 = w["x1"] + (m(5.0) if w["id"] == "lokomotif" else 0)
    layout["wagons"].append({"id": w["id"], "y": w["y"], "x0": w["x0"], "x1": x1,
                             "rect": wagon_rect(w["x0"], x1, w["y"], m(4.2), m(3.0)), "label": project((w["x0"] + x1) / 2, w["y"], m(4.6))})
layout["wagons"].append({"id": "silahhane", "y": CON["y"], "x0": CON["x0"], "x1": CON["x1"],
                         "rect": wagon_rect(CON["x0"], CON["x1"], CON["y"], m(2.8), m(2.6)), "label": project((CON["x0"] + CON["x1"]) / 2, CON["y"], m(3.2))})
json.dump(layout, open(os.path.join(args.out, "back.json"), "w"), indent=1)
only = args.only.split(",")
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
if "loco" in only:
    json.dump({"dir": [a - b for a, b in zip(project(lx0 + m(1), ly, 0), project(lx0, ly, 0))],
               "chimney": project(lx0 + m(0.6), ly, m(4.3)), "front": project(lx0 - m(0.4), ly, m(1.0)),
               "rear": project(lx1 + m(5.0), ly, m(1.0))}, open(os.path.join(args.out, "loco.json"), "w"))
    render(os.path.join(args.out, "loco.png"), args.samples)
if "noloco" in only:
    render(os.path.join(args.out, "noloco.png"), args.samples)
if "day" in only:
    render(os.path.join(args.out, "day.png"), args.samples)
if "depth" in only:
    sc.render.image_settings.color_mode = "RGB"
    render_depth("depth", False, args.out)
    render_depth("ground", True, args.out)
print("DONE", flush=True)
