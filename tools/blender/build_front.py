"""Son Tren: Haydarpaşa — ön sahne (gece savunması), diorama bloğu olarak.

Haydarpaşa Garı'nın denize bakan cephesi, terası ve büyük merdiveni arkada; önde meydan, sahil yolu,
rıhtım ve deniz. Sahne bir toprak blok gibi kesilmiş, kenarlarında toprak/dolgu kesiti görünür.
Siper hattı resme gömülmez: oyunda kademeli, hasar alan ayrı parçalardır (build_barricade.py).
Yerleşim (mevziler, siper hattı, tuzak yuvaları, giriş noktaları, engeller) assets/scenes/front/front.json'a yazılır.

Kullanım: python build_front.py --out assets/scenes/front [--scale 1.5] [--samples 64] [--only dusk,night,depth]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import parts
from parts import m, make_car, make_lamp, make_tree, make_barrel, icoblob, litter

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.5)
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--only", default="day,dusk,night,depth")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)

# ------------------------------------------------------------------ yerleşim (yerel sahne pikseli; x denize doğru, y siper hattı boyunca)
X0, X1 = m(-14.0), m(30.0)       # blok arka / ön kenarı (x: gar -> deniz, ekranda soldan sağa)
Y0, Y1 = m(-8.5), m(8.5)
DEP = m(3.2)                     # blok kesit derinliği
XW = m(28.0)                     # rıhtım kenarı; ötesi deniz
ZW = -m(1.1)                     # deniz yüzeyi
XF = m(-9.0)                     # gar cephesi
XT = m(-5.5)                     # teras ön kenarı
ZT = m(2.5)                      # teras yüksekliği
XS = m(-2.2)                     # merdiven altı
STAIR_HALF = m(3.2)
BARR_X = m(-0.6)                 # siper hattı
ROAD = (m(2.6), m(7.0))          # sahil yolu (hat boyunca uzanır)
HERO = (m(-6.3), 0.0, ZT)
POSTS = [
    {"p": [m(-6.25), m(-2.5), ZT], "kind": "terrace"}, {"p": [m(-6.25), m(2.5), ZT], "kind": "terrace"},
    {"p": [m(-1.8), m(-4.6), 0.0], "kind": "line"}, {"p": [m(-1.8), m(4.6), 0.0], "kind": "line"},
    {"p": [m(-6.25), m(-5.0), ZT], "kind": "terrace"}, {"p": [m(-6.25), m(5.0), ZT], "kind": "terrace"},
    {"p": [m(-1.8), m(-7.2), 0.0], "kind": "line"}, {"p": [m(-1.8), m(7.2), 0.0], "kind": "line"},
]
# otomatik silah yuvaları: terasın iki ucunda makineli tüfek, kapının iki yanında bomba atar çukuru
NESTS = [
    {"kind": "mg", "p": [m(-6.75), m(-7.3), ZT]}, {"kind": "mg", "p": [m(-6.75), m(7.3), ZT]},
    {"kind": "agl", "p": [m(-7.95), m(-3.0), ZT]}, {"kind": "agl", "p": [m(-7.95), m(3.0), ZT]},
]
TRAPS = [[m(1.4), m(-3.0)], [m(1.4), m(3.0)], [m(3.4), 0.0], [m(4.6), m(-5.6)], [m(4.6), m(5.6)],
         [m(8.0), m(-2.0)], [m(8.0), m(3.5)], [m(10.5), m(-6.0)], [m(11.0), m(1.0)], [m(17.5), m(-3.0)], [m(17.5), m(5.5)],
         [m(20.5), m(-0.5)], [m(23.0), m(-5.0)], [m(23.0), m(4.0)]]
SPAWNS = [
    {"name": "Deniz", "a": [XW - m(0.4), m(-6.5)], "b": [XW - m(0.4), m(6.5)], "enter": "climb"},
    {"name": "Kadıköy yolu", "a": [ROAD[0] + m(0.4), Y0 - m(0.8)], "b": [ROAD[1] - m(0.4), Y0 - m(0.8)], "enter": "walk"},
    {"name": "Haydarpaşa yolu", "a": [ROAD[0] + m(0.4), Y1 + m(0.8)], "b": [ROAD[1] - m(0.4), Y1 + m(0.8)], "enter": "walk"},
    {"name": "Sahil (kuzey)", "a": [m(12.0), Y0 - m(0.8)], "b": [m(26.0), Y0 - m(0.8)], "enter": "walk"},
    {"name": "Sahil (güney)", "a": [m(12.0), Y1 + m(0.8)], "b": [m(26.0), Y1 + m(0.8)], "enter": "walk"},
]
DOOR = [XF + m(0.6), 0.0]
OBST, LIGHTS, FXP = [], [], []

def facade_coords(b):
    """Düz cephelerde (cephe boyu, yükseklik) koordinatı: x'e bakan yüzde Y, diğerlerinde X."""
    p = b.pos()
    geo = b.node("ShaderNodeNewGeometry")
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
    nsep = b.node("ShaderNodeSeparateXYZ"); b.link(geo.outputs["Normal"], nsep.inputs[0])
    is_x = b.math("GREATER_THAN", b.math("ABSOLUTE", nsep.outputs[0]), 0.5)
    t = b.node("ShaderNodeMix", data_type="FLOAT")
    b.link(is_x, t.inputs[0]); b.link(sep.outputs[0], t.inputs[2]); b.link(sep.outputs[1], t.inputs[3])
    comb = b.node("ShaderNodeCombineXYZ")
    b.link(t.outputs[0], comb.inputs[0]); b.link(sep.outputs[2], comb.inputs[1])
    return comb.outputs[0], nsep


def mat_ashlar(name, c1, c2, mortar, scale, w=0.9, h=0.45, grime=0.45, rough=0.8):
    """Kesme taş duvar: sıra sıra bloklar, taş başına renk farkı, aşağıda kir, yağmur izleri."""
    b = MB(name)
    v, nsep = facade_coords(b)
    br = b.brick(v, scale, w, h, c1, c2, mortar, 0.018, 0.5)
    p = b.pos()
    col = b.mix(b.math("MULTIPLY", b.noise(p, 2.5, 6), 0.3), br.outputs["Color"], (c1[0] * 0.7, c1[1] * 0.68, c1[2] * 0.64))
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
    low = b.math("MULTIPLY", b.math("SUBTRACT", 1.0, b.math("MINIMUM", b.math("DIVIDE", sep.outputs[2], 5.0), 1.0)), grime)
    col = b.mix(low, col, (0.2, 0.18, 0.15))
    # yağmur izi: dikeyde uzamış gürültü
    mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.0, 3.0, 0.25)
    b.link(p, mp.inputs["Vector"])
    streak = b.ramp(b.noise(mp.outputs[0], 3.0, 4), [(0.55, (0, 0, 0)), (0.75, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", streak, 0.35), col, (0.16, 0.15, 0.13))
    b.set("Base Color", col)
    b.set("Roughness", rough)
    b.bump(b.math("ADD", b.math("MULTIPLY", br.outputs["Fac"], -1.0), b.math("MULTIPLY", b.noise(p, 14, 4), 0.4)), 0.7, 0.03)
    return b.mat


def mat_slate():
    b = MB("slate")
    v, nsep = facade_coords(b)
    p = b.pos()
    br = b.brick(p, 7.0, 0.3, 0.16, (0.13, 0.14, 0.16), (0.17, 0.18, 0.2), (0.05, 0.05, 0.06), 0.02, 0.5)
    col = b.mix(b.math("MULTIPLY", b.noise(p, 1.2, 5), 0.5), br.outputs["Color"], (0.24, 0.25, 0.22))
    b.set("Base Color", col)
    b.set("Roughness", 0.55)
    b.bump(b.math("MULTIPLY", br.outputs["Fac"], -1.0), 0.6, 0.02)
    return b.mat


def mat_water():
    b = MB("water")
    p = b.pos()
    b.set("Base Color", (0.012, 0.03, 0.035))
    b.set("Roughness", 0.06)
    b.set("Specular IOR Level", 0.6)
    mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 2.5, 1.0)
    b.link(p, mp.inputs["Vector"])
    w = b.node("ShaderNodeTexWave", i_Scale=0.9, i_Distortion=8.0, i_Detail=6.0)
    b.link(mp.outputs[0], w.inputs["Vector"])
    b.bump(b.math("ADD", w.outputs["Fac"], b.math("MULTIPLY", b.noise(p, 6, 6), 0.6)), 0.35, 0.1)
    return b.mat


def mat_glass_lit(name, lit_frac, night_strength, color=(1.0, 0.7, 0.4)):
    """Pencere camı: gece bir kısmı içeriden yanar (objenin rastgele değerine göre)."""
    b = MB(name)
    oi = b.objinfo()
    b.set("Base Color", (0.015, 0.018, 0.022))
    b.set("Roughness", 0.06)
    b.set("Emission Color", color)
    lit = b.math("LESS_THAN", oi.outputs["Random"], lit_frac)
    em = b.node("ShaderNodeMath", operation="MULTIPLY")
    b.link(lit, em.inputs[0])
    night_emit(em.inputs[1], 0.0, night_strength)
    b.set("Emission Strength", em.outputs[0])
    return b.mat



def mat_section():
    """Blok kesiti: üstte dolgu/moloz, altta katmanlı toprak, kökler ve taşlar."""
    b = MB("section")
    p = b.pos()
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
    wob = b.math("ADD", sep.outputs[2], b.math("MULTIPLY", b.noise(p, 1.5, 4), 0.25))
    bands = b.ramp(wob, [(0.0, (0.1, 0.075, 0.05)), (0.45, (0.17, 0.12, 0.08)), (0.75, (0.24, 0.2, 0.15)), (0.88, (0.34, 0.31, 0.27)), (0.97, (0.42, 0.4, 0.36))])
    # z: blok alt -3.2 m ... 0; aralığı 0..1'e taşı
    mp = b.node("ShaderNodeMapRange"); b.link(wob, mp.inputs[0])
    mp.inputs[1].default_value = -DEP * M; mp.inputs[2].default_value = 0.0
    bands = b.ramp(mp.outputs[0], [(0.0, (0.09, 0.065, 0.045)), (0.4, (0.16, 0.11, 0.07)), (0.7, (0.22, 0.17, 0.12)), (0.86, (0.3, 0.27, 0.23)), (0.95, (0.4, 0.38, 0.34))])
    v = b.node("ShaderNodeTexVoronoi", i_Scale=7.0)
    b.link(p, v.inputs["Vector"])
    stones = b.ramp(v.outputs["Distance"], [(0.0, (1, 1, 1)), (0.22, (0, 0, 0))])
    col = b.mix(b.math("MULTIPLY", stones, 0.6), bands, (0.36, 0.34, 0.31))
    col = b.mix(b.math("MULTIPLY", b.noise(p, 9, 5), 0.35), col, (0.05, 0.04, 0.03))
    b.set("Base Color", col)
    b.set("Roughness", 0.95)
    b.bump(b.math("ADD", stones, b.noise(p, 12, 5)), 1.0, 0.06)
    return b.mat


def mat_water_section():
    b = MB("watersection")
    p = b.pos()
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
    mp = b.node("ShaderNodeMapRange"); b.link(sep.outputs[2], mp.inputs[0])
    mp.inputs[1].default_value = -DEP * M; mp.inputs[2].default_value = ZW * M
    col = b.ramp(mp.outputs[0], [(0.0, (0.004, 0.012, 0.014)), (0.8, (0.02, 0.06, 0.065)), (1.0, (0.05, 0.12, 0.12))])
    b.set("Base Color", col)
    b.set("Roughness", 0.12)
    return b.mat


def mat_road():
    b = MB("road")
    p = b.pos()
    n = b.noise(p, 3.0, 8)
    col = b.ramp(n, [(0.3, (0.07, 0.07, 0.072)), (0.7, (0.12, 0.118, 0.115))])
    crack_v = b.node("ShaderNodeTexVoronoi", i_Scale=1.2, feature="DISTANCE_TO_EDGE")
    b.link(p, crack_v.inputs["Vector"])
    cr = b.ramp(crack_v.outputs["Distance"], [(0.0, (0, 0, 0)), (0.012, (1, 1, 1))])
    col = b.mix(b.math("SUBTRACT", 1.0, cr), col, (0.02, 0.02, 0.02))
    patch = b.ramp(b.noise(p, 0.6, 3), [(0.6, (0, 0, 0)), (0.62, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", patch, 0.6), col, (0.05, 0.05, 0.055))
    b.set("Base Color", col)
    b.set("Roughness", b.ramp(b.noise(p, 1.0, 3), [(0.4, (0.85, 0.85, 0.85)), (0.75, (0.3, 0.3, 0.3))]))
    b.bump(b.math("ADD", b.noise(p, 40, 4), b.math("MULTIPLY", cr, 2.0)), 0.5, 0.02)
    return b.mat


MAT = {
    "stone": mat_ashlar("stone", (0.66, 0.6, 0.5), (0.6, 0.55, 0.46), (0.42, 0.39, 0.34), 0.9),
    "rustic": mat_ashlar("rustic", (0.46, 0.42, 0.38), (0.4, 0.37, 0.34), (0.22, 0.2, 0.18), 0.5, 0.9, 0.5, 0.6, 0.85),
    "trim": mat_simple("trim", (0.72, 0.67, 0.58), 0.7, noise_amt=0.3, nscale=5, bump=0.4),
    "slate": mat_slate(),
    "cobble": mat_tiles("cobble", (0.24, 0.23, 0.22), (0.32, 0.3, 0.28), (0.1, 0.1, 0.09), 3.2, 0.5, 0.5, 0.85, 0.5),
    "plaza": mat_tiles("plaza2", (0.5, 0.47, 0.42), (0.44, 0.42, 0.38), (0.25, 0.24, 0.22), 1.0, 0.5, 0.5, 0.8, 0.45),
    "road": mat_road(),
    "curb": mat_simple("curb", (0.55, 0.53, 0.5), 0.8, noise_amt=0.4, nscale=6, bump=0.5),
    "steps": mat_tiles("steps", (0.6, 0.57, 0.5), (0.55, 0.52, 0.46), (0.36, 0.34, 0.3), 0.8, 0.98, 0.5, 0.8, 0.4),
    "quay": mat_tiles("quay", (0.42, 0.41, 0.39), (0.36, 0.35, 0.33), (0.2, 0.2, 0.19), 0.7, 0.5, 0.5, 0.85, 0.5),
    "water": mat_water(),
    "section": mat_section(),
    "watersection": mat_water_section(),
    "glass_station": mat_glass_lit("glass_station", 0.14, 5.0),
    "glass": mat_simple("glass", (0.02, 0.025, 0.03), 0.06, noise_amt=0.0),
    "glass_broken": mat_simple("glassbroken", (0.03, 0.035, 0.04), 0.35, noise_amt=0.8, nscale=14, bump=1.0),
    "iron": mat_simple("iron", (0.05, 0.055, 0.05), 0.45, 0.8, noise_amt=0.3),
    "bumper": mat_simple("bumper", (0.06, 0.06, 0.06), 0.5, noise_amt=0.3),
    "rim": mat_simple("rim", (0.5, 0.5, 0.52), 0.35, 0.9, noise_amt=0.3),
    "headlight": mat_simple("headlight", (0.7, 0.7, 0.68), 0.1, noise_amt=0.0),
    "headlight_on": mat_emit("headlighton", (1.0, 0.92, 0.75), 0.0, 12.0),
    "taillight": mat_simple("taillight", (0.4, 0.02, 0.02), 0.2, noise_amt=0.0),
    "carpaint": mat_objcolor("carpaint", 0.3, 0.45, 0.9, 0.35),
    "charred": mat_simple("charred", (0.03, 0.025, 0.02), 0.9, noise_amt=0.6, nscale=8),
    "tire": mat_simple("tire", (0.02, 0.02, 0.02), 0.9, noise_amt=0.0),
    "rubber": mat_simple("bollard", (0.08, 0.08, 0.08), 0.6, 0.6),
    "bark": mat_simple("bark", (0.22, 0.18, 0.13), 0.9, noise_amt=0.5, nscale=20, bump=1.0),
    "leaves": mat_leaves(),
    "fire": mat_fire(),
    "lamp_glow": mat_emit("lampglow", (1.0, 0.66, 0.34), 0.0, 9.0),
    "lamp_cold": mat_emit("lampcold", (0.8, 0.9, 1.0), 0.0, 9.0),
    "rust": mat_simple("rust", (0.25, 0.1, 0.04), 0.85, 0.3, noise_amt=0.6, nscale=8, bump=0.6),
    "barrel": mat_objcolor("barrel", 0.6, 0.4, 0.0, 0.6),
    "plastic_black": mat_simple("trashbag", (0.012, 0.012, 0.014), 0.25, noise_amt=0.3, nscale=8, bump=0.6),
    "paper": mat_simple("paper", (0.62, 0.6, 0.55), 0.9, noise_amt=0.5, nscale=3),
    "suitcase": mat_objcolor("suitcase", 0.5, 0.0, 0.2, 0.4),
    "concrete": mat_simple("concrete", (0.5, 0.49, 0.46), 0.85, noise_amt=0.4, nscale=6, bump=0.5),
    "paint_yellow": mat_simple("lineyellow", (0.7, 0.55, 0.1), 0.6, noise_amt=0.5, nscale=30),
    "paint": mat_simple("linewhite", (0.78, 0.78, 0.74), 0.6, noise_amt=0.6, nscale=30),
    "blood": mat_simple("blood", (0.12, 0.01, 0.008), 0.25, noise_amt=0.5, nscale=10),
    "soil": mat_simple("soil", (0.13, 0.1, 0.07), 0.95, noise_amt=0.6, nscale=8, bump=0.8),
    "wood": mat_simple("wood", (0.34, 0.24, 0.15), 0.8, noise_amt=0.5, nscale=16, bump=0.5),
    "boat": mat_objcolor("boat", 0.5, 0.0, 0.2, 0.5),
    "burlap": mat_simple("burlap", (0.5, 0.41, 0.26), 0.95, noise_amt=0.45, nscale=30, bump=0.7),
    "burlap2": mat_simple("burlap2", (0.38, 0.36, 0.23), 0.95, noise_amt=0.45, nscale=30, bump=0.7),
    "olive": mat_simple("olive", (0.17, 0.19, 0.12), 0.6, 0.3, noise_amt=0.3),
    "crate": mat_simple("crate", (0.33, 0.27, 0.16), 0.85, noise_amt=0.5, nscale=12, bump=0.5),
}
# Taranmış PBR dokular (tools/blender/fetch_textures.py indirir; yoksa yukarıdaki üretilmiş malzemeler kalır)
if os.environ.get("PBR", "1") == "1":
    PBR = {
        "stone": ("white_sandstone_blocks_02", 4.0, (0.95, 0.9, 0.82), 0.35),
        "rustic": ("large_sandstone_blocks", 3.2, (0.75, 0.7, 0.64), 0.45),
        "trim": ("grey_plaster_02", 2.0, (1.0, 0.95, 0.85), 0.25),
        "slate": ("roof_slates_02", 2.0, (0.8, 0.82, 0.88), 0.2),
        "cobble": ("cobblestone_floor_04", 2.2, (0.8, 0.78, 0.76), 0.4),
        "plaza": ("granite_tile", 2.4, (1.6, 1.52, 1.4), 0.35),
        "steps": ("brushed_concrete", 1.6, (0.95, 0.92, 0.86), 0.3),
        "road": ("asphalt_02", 4.0, (0.3, 0.3, 0.31), 0.35),
        "curb": ("brushed_concrete", 1.5, (0.9, 0.88, 0.85), 0.3),
        "quay": ("concrete_floor_worn_001", 3.0, (0.8, 0.8, 0.78), 0.45),
        "concrete": ("concrete_floor_damaged_01", 2.5, (0.85, 0.84, 0.8), 0.35),
        "rust": ("rusty_metal_02", 1.5, (0.55, 0.45, 0.38), 0.2),
        "wood": ("brown_planks_03", 1.6, (1.0, 0.95, 0.9), 0.3),
        "crate": ("rough_wood", 1.0, (0.95, 0.9, 0.78), 0.2),
        "soil": ("dirt", 2.5, (0.75, 0.7, 0.65), 0.35),
    }
    for k, (asset, size, tint, grime) in PBR.items():
        if has_tex(asset):
            MAT[k] = mat_pbr("pbr_" + k, asset, size, tint, grime, metal=0.25 if k == "rust" else 0.0)
    if has_tex("gravel_stones"):
        MAT["ballast"] = mat_pbr("pbr_ballast", "gravel_stones", 1.5, (0.8, 0.78, 0.75), 0.3)
    if os.environ.get("RUIN", "1") == "1":
        # ---- kıyamet sonrası zemin: yanık izleri, patlama kraterleri, moloz, kuru yaprak, çamur, su birikintisi
        BURN = [(m(4.6), m(7.5), 3.4, 1.0), (m(-1.4), m(-1.9), 1.1, 0.8), (m(-1.4), m(1.9), 1.1, 0.8),
                (m(26.8), m(4.6), 1.3, 0.8), (m(17.2), m(-1.5), 1.3, 0.8),
                (m(9.5), m(-3.2), 1.7, 0.95), (m(20.5), m(2.6), 2.0, 0.95), (m(12.2), m(6.3), 1.5, 0.9),
                (m(23.5), m(-6.0), 1.6, 0.9), (m(5.0), m(-2.5), 1.3, 0.85), (m(0.8), m(5.6), 1.2, 0.8)]
        RUBBLE = [(m(-8.6), m(-6.5), 2.6, 1.0), (m(-8.6), m(6.8), 2.4, 1.0), (m(-3.0), m(-7.9), 2.0, 0.9),
                  (m(-9.5), m(1.0), 2.4, 0.8), (m(-2.5), m(7.6), 1.8, 0.85)]
        burnt = {"asset": "burned_ground_01", "size": 2.2, "tint": (0.55, 0.5, 0.48), "spots": BURN, "bump": 0.8}
        leaves = {"asset": "dry_decay_leaves", "size": 1.6, "tint": (0.62, 0.5, 0.4), "scale": 0.55, "lo": 0.5, "hi": 0.6, "cavity": 0.6}
        dust = {"asset": "dirt", "size": 2.5, "tint": (0.85, 0.78, 0.68), "scale": 0.3, "lo": 0.4, "hi": 0.6, "cavity": 1.0, "amount": 0.85}
        debris = {"asset": "concrete_debris", "size": 1.8, "tint": (0.8, 0.78, 0.75), "scale": 0.45, "lo": 0.55, "hi": 0.66, "cavity": 0.5}
        rubble = {"asset": "rubble", "size": 2.0, "tint": (0.72, 0.7, 0.66), "spots": RUBBLE, "bump": 1.6}
        mud = {"asset": "brown_mud_leaves_01", "size": 2.4, "tint": (0.62, 0.6, 0.52), "scale": 0.3, "lo": 0.55, "hi": 0.66, "cavity": 0.8}
        wet = (0.42, 0.6, 0.63)
        MAT["road"] = mat_layered("ruin_road", ("asphalt_02", 4.0, (0.3, 0.3, 0.31)), [
            {"asset": "road_damaged", "size": 3.0, "tint": (0.5, 0.48, 0.46), "scale": 0.4, "lo": 0.58, "hi": 0.66, "bump": 1.4},
            {"asset": "worn_asphalt", "size": 2.0, "tint": (0.6, 0.6, 0.6), "scale": 0.8, "lo": 0.6, "hi": 0.7},
            dust, leaves, burnt], grime=0.4, puddles=wet)
        MAT["plaza"] = mat_layered("ruin_plaza", ("granite_tile", 2.4, (1.6, 1.52, 1.4)), [
            dust, debris, leaves, mud, rubble, burnt], grime=0.45, puddles=(0.5, 0.62, 0.65))
        MAT["cobble"] = mat_layered("ruin_cobble", ("cobblestone_floor_04", 2.2, (0.8, 0.78, 0.76)), [
            dust, mud, leaves, rubble, burnt], grime=0.5, puddles=(0.45, 0.62, 0.65))
        MAT["quay"] = mat_layered("ruin_quay", ("concrete_floor_worn_001", 3.0, (0.8, 0.8, 0.78)), [
            dust, mud, {"asset": "rusty_metal_03", "size": 1.5, "tint": (0.45, 0.32, 0.25), "scale": 0.9, "lo": 0.66, "hi": 0.74}, burnt],
            grime=0.5, puddles=(0.6, 0.62, 0.66))
        MAT["steps"] = mat_layered("ruin_steps", ("brushed_concrete", 1.6, (0.95, 0.92, 0.86)), [
            dust, debris, leaves, rubble], grime=0.45)
        MAT["curb"] = mat_layered("ruin_curb", ("brushed_concrete", 1.5, (0.9, 0.88, 0.85)), [dust, leaves, burnt], grime=0.45)
        # cephe: dökülmüş sıva altından görünen moloz taş, yer yer kurum
        MAT["stone"] = mat_layered("ruin_stone", ("white_sandstone_blocks_02", 4.0, (0.95, 0.9, 0.82)), [
            {"asset": "broken_wall", "size": 2.0, "tint": (0.62, 0.58, 0.52), "scale": 0.35, "lo": 0.66, "hi": 0.7, "bump": 2.0},
            {"asset": "worn_cracked_plaster", "size": 2.0, "tint": (0.8, 0.76, 0.68), "scale": 0.5, "lo": 0.62, "hi": 0.7, "amount": 0.7},
        ], grime=0.55)
        MAT["rustic"] = mat_layered("ruin_rustic", ("large_sandstone_blocks", 3.2, (0.75, 0.7, 0.64)), [
            {"asset": "broken_wall", "size": 2.0, "tint": (0.55, 0.52, 0.48), "scale": 0.4, "lo": 0.64, "hi": 0.7, "bump": 2.0}, mud,
        ], grime=0.6)
        MAT["trim"] = mat_layered("ruin_trim", ("grey_plaster_02", 2.0, (1.0, 0.95, 0.85)), [
            {"asset": "damaged_plaster", "size": 1.6, "tint": (0.85, 0.8, 0.72), "scale": 0.6, "lo": 0.6, "hi": 0.68},
        ], grime=0.45)
        # yol boyası: solmuş, kirlenmiş, yer yer altından asfalt görünür
        MAT["paint"] = mat_layered("ruin_paint", ("brushed_concrete", 1.0, (1.55, 1.52, 1.45)), [
            {"asset": "worn_asphalt", "size": 1.2, "tint": (0.45, 0.45, 0.45), "scale": 2.2, "lo": 0.5, "hi": 0.58},
            dust, burnt], grime=0.7)
        MAT["paint_yellow"] = mat_layered("ruin_paint_y", ("brushed_concrete", 1.0, (1.3, 1.0, 0.3)), [
            {"asset": "rusty_metal_03", "size": 1.0, "tint": (0.4, 0.3, 0.25), "scale": 2.0, "lo": 0.55, "hi": 0.62}, dust], grime=0.6)
        MAT["rust"] = mat_pbr("pbr_rust", "rusty_metal_03", 1.2, (0.5, 0.36, 0.28), 0.3, metal=0.2)
        MAT["wood"] = mat_pbr("pbr_wood", "weathered_planks", 1.6, (0.85, 0.8, 0.75), 0.35)
parts.bind(MAT, LIGHTS, OBST, FXP)


def mesh_acc():
    return {"v": [], "f": []}


def acc_poly(acc, pts):
    i = len(acc["v"])
    acc["v"].extend(tuple(g2b(*p)) for p in pts)
    acc["f"].append(tuple(range(i, i + len(pts))))


def acc_mesh(name, acc, mat, coll=None):
    if acc["v"]:
        return mesh_from(name, acc["v"], acc["f"], mat, coll)


def separate_loose(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")


# ------------------------------------------------------------------ diorama bloğu
def slab(name, x0, x1, y0, y1, ztop, zbot, top_mat, side_mat, coll=None):
    vs = [(x0, y0, zbot), (x1, y0, zbot), (x1, y1, zbot), (x0, y1, zbot), (x0, y0, ztop), (x1, y0, ztop), (x1, y1, ztop), (x0, y1, ztop)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_from(name, [tuple(g2b(*v)) for v in vs], faces, top_mat, coll or ground_coll,
                     mats=[top_mat, side_mat], face_mats=[1, 0, 1, 1, 1, 1])


# kara kısmı: üst yüzey katmanları ayrı ince plakalar, gövde kesit malzemeli
slab("block_land", X0, XW, Y0, Y1, -m(0.19), -DEP, MAT["section"], MAT["section"])
slab("block_water", XW, X1, Y0, Y1, ZW - 4, -DEP, MAT["watersection"], MAT["watersection"])
mesh_from("sea", [tuple(g2b(XW, Y0, ZW)), tuple(g2b(X1, Y0, ZW)), tuple(g2b(X1, Y1, ZW)), tuple(g2b(XW, Y1, ZW))], [(0, 1, 2, 3)], MAT["water"], ground_coll)
box("quay_wall", XW - m(0.15), 0, -DEP, m(0.3), Y1 - Y0, DEP, 0.0, MAT["rustic"], ground_coll)
# yüzeyler: gar önü taş döşeme, meydan granit, yol asfaltı, rıhtım beton
slab("surf_station", X0, XS, Y0, Y1, 0, -m(0.2), MAT["cobble"], MAT["section"])
slab("surf_plaza", XS, ROAD[0] - m(0.3), Y0, Y1, 0, -m(0.2), MAT["plaza"], MAT["section"])
slab("curb_a", ROAD[0] - m(0.3), ROAD[0], Y0, Y1, m(0.0), -m(0.2), MAT["curb"], MAT["section"])
slab("surf_road", ROAD[0], ROAD[1], Y0, Y1, -m(0.15), -m(0.2), MAT["road"], MAT["section"])
slab("curb_b", ROAD[1], ROAD[1] + m(0.3), Y0, Y1, 0, -m(0.2), MAT["curb"], MAT["section"])
slab("surf_prom", ROAD[1] + m(0.3), XW - m(1.2), Y0, Y1, 0, -m(0.2), MAT["plaza"], MAT["section"])
slab("surf_quay", XW - m(1.2), XW, Y0, Y1, 0, -m(0.2), MAT["quay"], MAT["section"])
# yol şeritleri (kesik orta çizgi, kenar çizgileri)
mid = (ROAD[0] + ROAD[1]) / 2
y = Y0
while y < Y1:
    box("lane", mid, min(y + m(1.5), Y1) / 2 + y / 2, -m(0.15) + 0.6, m(0.12), min(m(1.5), Y1 - y), 0.2, 0.0, MAT["paint"], ground_coll)
    y += m(3.0)
for xx in (ROAD[0] + m(0.25), ROAD[1] - m(0.25)):
    box("edge", xx, 0, -m(0.15) + 0.6, m(0.1), Y1 - Y0, 0.2, 0.0, MAT["paint"], ground_coll)
# yaya geçidi
for k in range(-3, 4):
    box("zebra", mid, m(k * 0.9), -m(0.15) + 0.7, ROAD[1] - ROAD[0] - m(0.8), m(0.45), 0.2, 0.0, MAT["paint"], ground_coll)
box("quayline", XW - m(0.6), 0, 0.8, m(0.12), Y1 - Y0, 0.3, 0.0, MAT["paint_yellow"], ground_coll)
# rıhtım babaları, zincirli korkuluk, merdiven (denizden çıkanlar için)
for k in range(-3, 4):
    yy = m(k * 2.6)
    cylinder("bollard", XW - m(0.35), yy, 0, m(0.18), m(0.5), MAT["rubber"], 14)
    cylinder("bollardcap", XW - m(0.35), yy, m(0.5), m(0.24), m(0.08), MAT["rubber"], 14)
for yy in (m(-6.0), m(-2.0), m(2.0), m(6.0)):
    for s in (-1, 1):
        box("ladder_rail", XW + m(0.04), yy + s * m(0.25), ZW - m(0.6), m(0.05), m(0.05), -ZW + m(0.9), 0.0, MAT["rust"])
    for k in range(5):
        box("rung", XW + m(0.04), yy, ZW + m(k * 0.25), m(0.05), m(0.5), m(0.04), 0.0, MAT["rust"])
# denizde küçük bir kayık ve yüzen enkaz
bt = box("boat", XW + m(1.0), m(-4.5), ZW - m(0.3), m(1.4), m(4.2), m(0.75), 0.15, MAT["boat"], bevel=0.3)
bt.color = (0.5, 0.12, 0.06, 1); bt.modifiers["bv"].segments = 4
box("boatseat", XW + m(1.0), m(-4.5), ZW + m(0.25), m(1.2), m(0.25), m(0.06), 0.15, MAT["wood"])
for i in range(8):
    icoblob("float", m(random.uniform(9.8, 11.1)), m(random.uniform(-11, 11)), ZW, m(random.uniform(0.12, 0.3)), MAT["plastic_black"] if i % 2 else MAT["wood"], (1.6, 1, 0.3))

# ------------------------------------------------------------------ teras ve merdiven
slab("terrace", XF - m(0.5), XT, Y0, Y1, ZT, 0, MAT["plaza"], MAT["rustic"])
steps = 16
for i in range(steps):
    x0 = XT + (XS - XT) * i / steps
    x1 = XT + (XS - XT) * (i + 1) / steps
    z = ZT * (steps - i) / steps
    box("step", (x0 + x1) / 2 - 1, 0, 0, x1 - x0 + 2, STAIR_HALF * 2, z, 0.0, MAT["steps"], ground_coll)
for s in (-1, 1):
    y = s * (STAIR_HALF + m(0.25))
    vs = [(XT, y - m(0.25), 0), (XS, y - m(0.25), 0), (XT, y - m(0.25), ZT + m(0.9)), (XS, y - m(0.25), m(0.8)),
          (XT, y + m(0.25), 0), (XS, y + m(0.25), 0), (XT, y + m(0.25), ZT + m(0.9)), (XS, y + m(0.25), m(0.8))]
    mesh_from("cheek", [tuple(g2b(*v)) for v in vs], [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], MAT["trim"], ground_coll)
    cylinder("pedestal", XS + m(0.1), y, 0, m(0.45), m(1.1), MAT["trim"], 4)
    make_lamp(XS + m(0.1), y, arms=1)


def balustrade(ax, ay, bx, by, z):
    l = vlen(bx - ax, by - ay)
    n = int(l / m(0.36))
    rot = math.atan2(by - ay, bx - ax)
    box("rail_base", (ax + bx) / 2, (ay + by) / 2, z, l, m(0.3), m(0.12), rot, MAT["trim"])
    box("rail_top", (ax + bx) / 2, (ay + by) / 2, z + m(0.78), l, m(0.34), m(0.14), rot, MAT["trim"])
    for k in range(n + 1):
        t = k / max(n, 1)
        cylinder("baluster", ax + (bx - ax) * t, ay + (by - ay) * t, z + m(0.12), m(0.08), m(0.66), MAT["trim"], 8, r_top=m(0.055))


balustrade(XT - m(0.15), -STAIR_HALF - m(0.5), XT - m(0.15), Y0 + m(0.2), ZT)
balustrade(XT - m(0.15), STAIR_HALF + m(0.5), XT - m(0.15), Y1 - m(0.2), ZT)
OBST.append({"kind": "wall", "a": [XT, -STAIR_HALF - m(0.3)], "b": [XT, Y0]})
OBST.append({"kind": "wall", "a": [XT, STAIR_HALF + m(0.3)], "b": [XT, Y1]})

# ------------------------------------------------------------------ gar binası (blok arka kenarına oturur)
H1, H2 = m(11.5), m(14.0)
glass_acc = mesh_acc()


def window(acc, x, yc, z0, w, h, frame=True):
    r = w / 2
    pts = [(x, yc - r, z0), (x, yc + r, z0)]
    for k in range(9):
        a = math.pi * k / 8
        pts.append((x, yc + r * math.cos(a), z0 + h + r * math.sin(a)))
    acc_poly(acc, pts)
    if frame:
        box("sill", x + m(0.1), yc, z0 - m(0.15), m(0.25), w + m(0.35), m(0.15), 0.0, MAT["trim"])
        box("jamb", x + m(0.05), yc - r - m(0.1), z0, m(0.12), m(0.15), h, 0.0, MAT["trim"])
        box("jamb", x + m(0.05), yc + r + m(0.1), z0, m(0.12), m(0.15), h, 0.0, MAT["trim"])
        box("key", x + m(0.08), yc, z0 + h + r - m(0.05), m(0.18), m(0.25), m(0.35), 0.0, MAT["trim"])


bz = ZT
bx0 = X0 + m(0.4)
BY0, BY1 = Y0 + m(0.4), Y1 - m(0.4)
box("station", (bx0 + XF) / 2, 0, bz, XF - bx0, BY1 - BY0, H1, 0.0, MAT["stone"])
box("plinth", XF + m(0.08), 0, bz, m(0.2), BY1 - BY0, m(3.0), 0.0, MAT["rustic"])
for zc in (m(3.0), m(6.0), m(8.75)):
    box("cornice", XF + m(0.15), 0, bz + zc, m(0.35), BY1 - BY0 + 4, m(0.2), 0.0, MAT["trim"])
box("cornice_top", XF + m(0.25), 0, bz + H1 - m(0.35), m(0.65), BY1 - BY0 + 6, m(0.35), 0.0, MAT["trim"])
bay = m(2.6)
y = BY0 + m(3.4)
k = 0
while y < BY1 - m(3.2):
    if abs(y) > m(3.4):
        window(glass_acc, XF + 1.5, y, bz + m(0.75), m(1.1), m(1.35))
    window(glass_acc, XF + 1.5, y, bz + m(3.75), m(1.0), m(1.3))
    window(glass_acc, XF + 1.5, y, bz + m(6.7), m(1.0), m(1.15))
    window(glass_acc, XF + 1.5, y, bz + m(9.35), m(0.85), m(0.85))
    if k % 2 == 0:
        box("pilaster", XF + m(0.12), y + bay / 2, bz + m(3.0), m(0.25), m(0.4), m(8.5), 0.0, MAT["trim"])
    y += bay
    k += 1
for yc in (m(-2.2), 0, m(2.2)):
    window(glass_acc, XF + 1.5, yc, bz, m(1.6), m(2.8))
box("portico", XF + m(0.35), 0, bz + m(4.6), m(0.7), m(7.4), m(0.4), 0.0, MAT["trim"])
vs = [(XF + m(0.15), m(-3.9), bz + H1), (XF + m(0.15), m(3.9), bz + H1), (XF + m(0.15), 0, bz + H1 + m(1.9)),
      (XF + m(0.75), m(-3.9), bz + H1), (XF + m(0.75), m(3.9), bz + H1), (XF + m(0.75), 0, bz + H1 + m(1.9))]
mesh_from("pediment", [tuple(g2b(*v)) for v in vs], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], MAT["trim"])
# çatı
rh = m(5.0)
x0r, x1r = bx0, XF + m(0.25)
vs = [(x0r, BY0, bz + H1), (x1r, BY0, bz + H1), (x1r, BY1, bz + H1), (x0r, BY1, bz + H1),
      (x0r + m(2.0), BY0 + m(2.2), bz + H1 + rh), (x1r - m(2.0), BY0 + m(2.2), bz + H1 + rh), (x1r - m(2.0), BY1 - m(2.2), bz + H1 + rh), (x0r + m(2.0), BY1 - m(2.2), bz + H1 + rh)]
mesh_from("roof", [tuple(g2b(*v)) for v in vs], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], MAT["slate"])
for yy in range(int(BY0 + m(3.6)), int(BY1 - m(3.0)), int(m(3.2))):
    zz = bz + H1 + m(1.2)
    xx = x1r - m(1.2)
    box("dormer", xx, yy, zz, m(0.9), m(1.2), m(1.6), 0.0, MAT["trim"])
    window(glass_acc, xx + m(0.46), yy, zz + m(0.3), m(0.6), m(0.6), frame=False)
    vs = [(xx - m(0.45), yy - m(0.7), zz + m(1.6)), (xx + m(0.5), yy - m(0.7), zz + m(1.6)), (xx + m(0.5), yy + m(0.7), zz + m(1.6)),
          (xx - m(0.45), yy + m(0.7), zz + m(1.6)), (xx - m(0.45), yy, zz + m(2.3)), (xx + m(0.5), yy, zz + m(2.3))]
    mesh_from("dormroof", [tuple(g2b(*v)) for v in vs], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], MAT["slate"])
# köşe kuleleri
for ty in (BY0 + m(2.3), BY1 - m(2.3)):
    tx = XF - m(1.0)
    tr = m(2.3)
    cylinder("tower", tx, ty, bz, tr, H2 + m(2.0), MAT["stone"], 40)
    cylinder("tower_base", tx, ty, bz, tr + m(0.2), m(3.0), MAT["rustic"], 40)
    for zc in (m(3.0), m(7.5), H2 + m(1.8)):
        cylinder("tower_band", tx, ty, bz + zc, tr + m(0.25), m(0.3), MAT["trim"], 40)
    cylinder("tower_roof", tx, ty, bz + H2 + m(2.1), tr + m(0.4), m(9.0), MAT["slate"], 40, r_top=4)
    cylinder("finial", tx, ty, bz + H2 + m(11.0), m(0.12), m(1.4), MAT["iron"], 8)
    for ang in (-50, -15, 20, 55):
        a = math.radians(ang)
        wx, wy = tx + math.cos(a) * (tr + 1.5), ty + math.sin(a) * (tr + 1.5)
        for zc in (m(4.2), m(9.0)):
            w, h = m(0.85), m(1.4)
            tdx, tdy = -math.sin(a), math.cos(a)
            pts = [(wx - tdx * w / 2, wy - tdy * w / 2, bz + zc), (wx + tdx * w / 2, wy + tdy * w / 2, bz + zc)]
            for k in range(9):
                aa = math.pi * k / 8
                pts.append((wx + tdx * w / 2 * math.cos(aa), wy + tdy * w / 2 * math.cos(aa), bz + zc + h + w / 2 * math.sin(aa)))
            acc_poly(glass_acc, pts)
g = acc_mesh("station_glass", glass_acc, MAT["glass_station"])
separate_loose(g)
LIGHTS.append((XF + m(1.0), 0, bz + m(1.8), (1.0, 0.6, 0.3), 900, "door"))
# terasta ışıldak, kum torbalı mevzi işaretleri değil (oyunda çizilir)
cylinder("spot_stand", XT - m(1.2), m(-1.5), ZT, m(0.12), m(1.5), MAT["iron"], 8)
box("spot_head", XT - m(1.15), m(-1.5), ZT + m(1.5), m(0.55), m(0.55), m(0.5), 0.0, MAT["iron"], bevel=0.05)
cylinder("spot_lens", 0, 0, 0, m(0.2), m(0.04), MAT["lamp_cold"], 16).location = g2b(XT - m(0.86), m(-1.5), ZT + m(1.75))
bpy.data.objects[-1].rotation_euler = (0, math.pi / 2, 0) if False else (0, 0, 0)

# ------------------------------------------------------------------ meydan ve yol: araçlar, fenerler, ağaçlar, enkaz
for (x, y, lit, cold) in ((m(0.3), m(-7.6), True, False), (m(0.3), m(7.6), True, False),
                          (ROAD[1] + m(0.8), m(-5.0), True, True), (ROAD[1] + m(0.8), m(4.5), False, True),
                          (m(11.5), m(-5.0), True, False), (m(11.5), m(5.0), True, True), (m(19.5), m(-6.5), True, True), (m(19.5), m(6.0), False, False), (XW - m(1.5), m(-3.0), True, False), (XW - m(1.5), m(3.5), False, False)):
    make_lamp(x, y, lit=lit, cold=cold, arms=2, broken=not lit)
# meydan düşmanın yaklaştığı açık alan: yalnız kenarda iki araç enkazı ve ateş varilleri
make_car(m(5.6), m(-7.5), 1.62, (0.15, 0.2, 0.32), "ok", seed=4, lights_on=True)
make_car(m(4.6), m(7.5), 1.45, (0.4, 0.08, 0.06), "burnt", seed=3)
make_barrel(m(-1.4), m(-1.9), fire=True)
make_barrel(m(-1.4), m(1.9), fire=True)
make_barrel(XW - m(1.2), m(4.6), fire=True)
make_barrel(m(17.2), m(-1.5), fire=True)
# liman demiryolu: iki hat, balast, traversler (meydanı ikiye bölen tek engelsiz şerit)
RAIL = (m(14.0), m(16.2))
for rx in RAIL:
    box("ballast", rx, 0, 0, m(2.0), Y1 - Y0, m(0.12), 0.0, MAT.get("ballast", MAT["soil"]), ground_coll)
    yy = Y0 + m(0.3)
    while yy < Y1:
        box("sleeper", rx, yy, m(0.12), m(1.6), m(0.22), m(0.07), 0.0, MAT["wood"])
        yy += m(0.62)
    for s_ in (-1, 1):
        box("rail", rx + s_ * m(0.55), 0, m(0.19), m(0.07), Y1 - Y0, m(0.1), 0.0, MAT["iron"])
litter(XS + m(0.5), XW - m(0.8), Y0 + m(0.5), Y1 - m(0.5), 55, 9,
       avoid=lambda x, y: abs(x - BARR_X) < m(1.0))
if os.environ.get("RUIN", "1") == "1":
    import ruins
    ruins.dress(globals())

# ------------------------------------------------------------------ mevziler: her adamın, kahramanın ve silahların kendi siperi
def bag(x, y, z, rot, rs):
    o = box("sandbag", x, y, z, m(0.6) * rs.uniform(0.94, 1.06), m(0.34), m(0.18), rot + rs.uniform(-0.07, 0.07),
            MAT["burlap"] if rs.random() < 0.65 else MAT["burlap2"])
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = 0.035; bv.segments = 1
    sd = o.modifiers.new("s", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    ca = o.modifiers.new("c", "CAST"); ca.factor = 0.08
    for p_ in o.data.polygons:
        p_.use_smooth = True
    return o


def bag_arc(cx, cy, z, r, a0, a1, layers, seed):
    rs = random.Random(seed)
    for L in range(layers):
        rr = r - L * m(0.03)
        span = math.radians(a1 - a0) * rr
        n = max(2, int(round(span / m(0.56))))
        for k in range(n + (0 if L % 2 == 0 else -1)):
            t = (k + (0.5 if L % 2 else 0.0) + 0.5) / n
            a = math.radians(a0 + (a1 - a0) * t)
            bag(cx + math.cos(a) * rr, cy + math.sin(a) * rr, z + L * m(0.165), a + math.pi / 2, rs)


def bag_row(x, y0, y1, z, layers, seed, rot=math.pi / 2):
    rs = random.Random(seed)
    n = max(1, int(round(abs(y1 - y0) / m(0.56))))
    for L in range(layers):
        for k in range(n - (L % 2)):
            t = (k + 0.5 + 0.5 * (L % 2)) / n
            bag(x, y0 + (y1 - y0) * t, z + L * m(0.165), rot, rs)


def crate(x, y, z, rot, w=0.6, d=0.4, h=0.35, mat=None):
    box("crate", x, y, z, m(w), m(d), m(h), rot, mat or MAT["crate"], bevel=0.015)


# kahraman: merdiven başında alçak yarım ay siper, yanında cephane sandıkları
hx, hy = HERO[0], HERO[1]
bag_arc(hx, hy, ZT, m(0.85), -78, 78, 2, 11)
crate(hx - m(0.6), hy + m(0.85), ZT, 0.3, 0.55, 0.35, 0.3, MAT["olive"])
crate(hx - m(0.75), hy + m(0.85), ZT + m(0.3), 0.1, 0.45, 0.3, 0.22, MAT["olive"])
# teras mevzileri: korkuluğun üstüne yığılmış torbalar ve iki yanda dönüş duvarı
for i, ps in enumerate(POSTS):
    x, y, z = ps["p"]
    if ps["kind"] == "terrace":
        bag_row(XT - m(0.15), y - m(0.85), y + m(0.85), ZT + m(0.92), 2, 20 + i)
        bag_row(XT - m(0.45), y - m(0.9), y - m(0.85) + 1, ZT, 3, 40 + i, 0.0)
        bag_row(XT - m(0.45), y + m(0.85), y + m(0.9), ZT, 3, 60 + i, 0.0)
        crate(x - m(0.55), y + m(0.55) * (1 if y > 0 else -1), ZT, 0.2, 0.45, 0.3, 0.25, MAT["olive"])
    else:
        # siper hattının arkasında at nalı tüfek çukuru: önü yüksek, arkası açık
        bag_arc(x, y, 0.0, m(0.8), -105, 105, 3, 80 + i)
        crate(x - m(0.45), y + m(0.45) * (1 if y > 0 else -1), 0.0, 0.5, 0.5, 0.32, 0.28, MAT["olive"])
# makineli tüfek yuvaları: beton taban, üç sıra torba halkası, arkası açık; cephane sandıkları
for i, n_ in enumerate(NESTS):
    x, y, z = n_["p"]
    if n_["kind"] == "mg":
        cylinder("mg_pad", x, y, z, m(1.05), m(0.06), MAT["concrete"], 32)
        bag_arc(x, y, z + m(0.06), m(1.0), -140, 140, 3, 100 + i)
        crate(x - m(0.75), y - m(0.35) * (1 if y > 0 else -1), z + m(0.06), 0.4, 0.5, 0.3, 0.28, MAT["olive"])
        crate(x - m(0.8), y + m(0.1), z + m(0.06), -0.3, 0.5, 0.3, 0.28, MAT["olive"])
        OBST.append({"kind": "circle", "c": [x, y], "r": m(1.1)})
    else:
        # bomba atar: yarı gömülü çukur, tam torba halkası (arkada giriş), sandıklar
        cylinder("agl_pit", x, y, z + 0.5, m(0.8), 0.3, MAT["soil"], 28)
        bag_arc(x, y, z, m(0.95), -150, 150, 2, 120 + i)
        crate(x + m(0.05), y + m(0.5) * (1 if y < 0 else -1), z, 0.0, 0.6, 0.4, 0.3, MAT["olive"])
        crate(x - m(0.4), y + m(0.55) * (1 if y < 0 else -1), z + 0.3, 0.6, 0.45, 0.3, 0.25, MAT["olive"])
        OBST.append({"kind": "circle", "c": [x, y], "r": m(1.0)})

# ------------------------------------------------------------------ ışıklar
sun_data = bpy.data.lights.new("sun", "SUN")
sun = link(bpy.data.objects.new("sun", sun_data))
world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes
bg = wn["Background"]
night_objs = []
for (x, y, z, colr, e, kind) in LIGHTS:
    ld = bpy.data.lights.new("pl", "POINT"); ld.color = colr; ld.energy = e
    ld.shadow_soft_size = 0.4 if kind in ("fire", "door") else 0.12
    ob = link(bpy.data.objects.new("pl", ld), night_coll); ob.location = g2b(x, y, z)
    night_objs.append(ob)
sp = bpy.data.lights.new("spot", "SPOT"); sp.energy = 90000; sp.spot_size = math.radians(30); sp.spot_blend = 0.5
sp.color = (0.85, 0.92, 1.0); sp.shadow_soft_size = 0.1
spo = link(bpy.data.objects.new("spot", sp), night_coll); spo.location = g2b(XT - m(0.8), m(-1.5), ZT + m(1.8))
d = g2b(m(8.0), m(-1.0), 0) - spo.location
spo.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler()
night_objs.append(spo)

apply_rotation()


def sun_from(az_screen_u, az_screen_v, elev):
    u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
    dvec = (az_screen_u * u_hat + az_screen_v * v_hat).normalized()
    to_sun = Vector((dvec.x * math.cos(elev), dvec.y * math.cos(elev), math.sin(elev)))
    sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
    return to_sun


def set_dusk():
    """Gece başlangıcı: alçak, kızıl güneş; fenerler yanmaya başlamış."""
    sc.render.film_transparent = True
    to_sun = sun_from(0.9, 0.35, math.radians(9))
    sun.data.energy = 3.2; sun.data.color = (1.0, 0.55, 0.3); sun.data.angle = math.radians(2.5)
    sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
    sky.sun_elevation = math.radians(9); sky.sun_rotation = math.atan2(to_sun.y, to_sun.x) - math.pi / 2
    world.node_tree.links.new(sky.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.22
    sc.view_settings.exposure = -1.0
    for inp, dv, nv in NIGHT_EMIT:
        inp.default_value = dv + (nv - dv) * 0.35
    for ob in night_objs:
        ob.hide_render = False
        ob.data.energy *= 0.35


def set_day():
    """Oyundaki ışık oranı için nötr gündüz (karakter ve parçalar da bu ışıkla çizildi)."""
    sc.render.film_transparent = True
    sun_from(0.85, 0.5, math.radians(42))
    sun.data.energy = 4.4; sun.data.color = (1.0, 0.87, 0.72); sun.data.angle = math.radians(1.5)
    sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
    sky.sun_elevation = math.radians(42)
    world.node_tree.links.new(sky.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.16
    sc.view_settings.exposure = -1.5
    for inp, dv, nv in NIGHT_EMIT:
        inp.default_value = dv
    for ob in night_objs:
        ob.hide_render = True


def set_night():
    sc.render.film_transparent = True
    sun_from(-0.4, 0.6, math.radians(38))
    sc.view_settings.exposure = float(os.environ.get("NIGHT_EXP", "-2.5"))
    sun.data.energy = float(os.environ.get("NIGHT_MOON", "0.9")); sun.data.color = (0.5, 0.62, 1.0); sun.data.angle = math.radians(0.8)
    for l in list(bg.inputs["Color"].links):
        world.node_tree.links.remove(l)
    bg.inputs["Color"].default_value = (0.008, 0.012, 0.026, 1)
    bg.inputs["Strength"].default_value = 1.0
    hdr = os.path.join(TEX_DIR, "hdri", "moonlit_golf.hdr")
    if os.environ.get("PBR", "1") == "1" and os.path.exists(hdr):
        # gerçek ay ışıklı gökyüzü: yönlü, mavimsi ortam ışığı; ortalaması eski düz renge denk
        im = bpy.data.images.load(hdr, check_existing=True)
        px = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)
        lum = float((px[:, 0] * 0.2126 + px[:, 1] * 0.7152 + px[:, 2] * 0.0722).mean())
        env = wn.new("ShaderNodeTexEnvironment"); env.image = im
        tint = wn.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"
        tint.inputs[0].default_value = 1.0; tint.inputs[7].default_value = (0.75, 0.85, 1.25, 1)
        world.node_tree.links.new(env.outputs[0], tint.inputs[6])
        world.node_tree.links.new(tint.outputs[2], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = float(os.environ.get("NIGHT_SKY", "0.013")) / max(lum, 1e-5)
    for inp, dv, nv in NIGHT_EMIT:
        inp.default_value = nv
    k = float(os.environ.get("NIGHT_LAMP", "0.55"))
    for ob in night_objs:
        ob.hide_render = False
        ob.data.energy *= k


SX0, SY0 = -684.0, -400.0
info = setup_camera(SX0, SY0, 1990.0, 820.0, args.scale)
layout = {
    "iso": info, "terrace_z": ZT, "facade_x": XF, "terrace_x": XT, "stair_x": XS, "stair_half": STAIR_HALF,
    "block": [X0, X1, Y0, Y1], "quay_x": XW, "road": list(ROAD), "barricade_x": BARR_X,
    "hero": list(HERO), "posts": POSTS, "nests": NESTS, "traps": TRAPS, "door": DOOR, "spawns": SPAWNS, "obstacles": OBST, "fx": FXP,
}
json.dump(layout, open(os.path.join(args.out, "front.json"), "w"), indent=1)
only = args.only.split(",")
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
base_energy = [ob.data.energy for ob in night_objs]
if "day" in only:
    set_day(); render(os.path.join(args.out, "day.png"), args.samples)
if "dusk" in only:
    set_dusk(); render(os.path.join(args.out, "dusk.png"), args.samples)
    for ob, e in zip(night_objs, base_energy):
        ob.data.energy = e
if "night" in only:
    set_night(); render(os.path.join(args.out, "night.png"), args.samples)
if "depth" in only:
    sc.render.image_settings.color_mode = "RGB"
    render_depth("depth", False, args.out)
    render_depth("ground", True, args.out)
print("DONE", flush=True)
