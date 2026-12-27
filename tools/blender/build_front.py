"""Son Tren: Haydarpaşa — ön sahne (gece savunması): garın önündeki kıyamet sonrası sokak.

Solda bombalanmış garın terası, burç penceresinde nişancı yuvası, dar yan merdiven; avluda ikmal kampı ve makineli
tüfek kulesi; sağa doğru enkaz dolu cadde. Kadraj kenardan kenara doludur. Geometri street.py'de, araçlar ruinkit.py'de.
Siper hattı resme gömülmez: oyunda kademeli, hasar alan ayrı parçalardır (build_barricade.py).
Yerleşim (mevziler, siper hattı, tuzak yuvaları, giriş noktaları, engeller) assets/scenes/front/front.json'a yazılır.

Kullanım: python build_front.py --out assets/scenes/front [--scale 2.0] [--samples 64] [--only day,dusk,night,depth]
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SONTREN_ROT", "-40")   # ön sahne: daha yatay bakış (üs -30 kalır)
from common import *
import parts
from parts import m

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=2.0)
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--only", default="day,dusk,night,depth")
ap.add_argument("--stage", type=int, default=0, help="garın onarım kademesi 0..3")
ap.add_argument("--parts", type=int, default=0, help="gündüz ve gece yan yana N dilimde çizilir; bitmiş dilim atlanır (yarıda kesilen çizim sürer)")
ap.add_argument("--crop", default="", help="deneme: u0,v0,u1,v1 oyun pikseli")
ap.add_argument("--city", default="", help="başka durak: eskisehir (boş: Haydarpaşa)")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(args.out, exist_ok=True)

# ------------------------------------------------------------------ yerleşim (yerel sahne pikseli; x düşmana doğru, y siper hattı boyunca)
Y0, Y1 = m(-8.5), m(8.5)         # siper hattının uçları
X0, X1 = m(-16.0), m(25.4)
XF = m(-9.0)                     # gar cephesi kütüğü
XT = m(-5.5)                     # teras ön kenarı
ZT = m(2.0)                      # teras yüksekliği
XS = m(-3.1)                     # merdiven altı
STAIR = (m(1.5), m(2.9))         # dar servis merdiveninin y aralığı
BARR_X = m(-0.6)                 # siper hattı
ROAD_X0 = m(1.4)                 # cadde burada başlar, sağa uzanır
ROAD_Y = (m(-6.4), m(6.2))
HERO = (m(-6.25), 0.0, ZT)
POSTS = [
    {"p": [m(-6.25), m(-2.4), ZT], "kind": "terrace"}, {"p": [m(-6.25), m(4.3), ZT], "kind": "terrace"},
    {"p": [m(-1.8), m(-4.6), 0.0], "kind": "line"}, {"p": [m(-1.8), m(4.6), 0.0], "kind": "line"},
    {"p": [m(-6.25), m(-4.9), ZT], "kind": "terrace"}, {"p": [m(-1.8), m(1.7), 0.0], "kind": "line"},
    {"p": [m(-1.8), m(-7.2), 0.0], "kind": "line"}, {"p": [m(-1.8), m(7.2), 0.0], "kind": "line"},
]
# otomatik silahlar: avludaki kalas kulede ve terasın güney ucunda makineli tüfek; avluda iki bomba atar çukuru
NESTS = [
    {"kind": "mg", "p": [m(-3.95), m(-5.3), m(3.0)], "tower": True}, {"kind": "mg", "p": [m(-6.75), m(6.75), ZT]},
    {"kind": "mortar", "p": [m(-3.9), m(-2.2), 0.0]}, {"kind": "agl", "p": [m(-3.9), m(5.2), 0.0]},
]
# keskin nişancının burcu: ortası, yarıçapı (m), pencerenin yönü ve yarım açısı (derece), denizlik yüksekliği
TURRET = (-8.75, -3.5, 1.9)
WIN_ANG, WIN_HALF, SILL = 46.0, 23.0, m(3.6)
WALL_T = 0.26
_a = math.radians(WIN_ANG)
_r = TURRET[2] - WALL_T - 0.30
PERCH = {"p": [m(TURRET[0] + _r * math.cos(_a)), m(TURRET[1] + _r * math.sin(_a)), SILL - m(1.0)], "sill": SILL, "ang": WIN_ANG, "half": WIN_HALF}
TRAPS = [[m(2.2), m(-3.0)], [m(2.2), m(3.0)], [m(4.2), 0.0], [m(5.4), m(-4.6)], [m(5.4), m(4.8)],
         [m(8.0), m(-2.0)], [m(8.0), m(3.0)], [m(10.8), m(-4.6)], [m(11.0), m(1.0)], [m(14.5), m(-3.0)], [m(14.5), m(3.4)],
         [m(17.5), m(-0.5)], [m(20.0), m(-3.4)], [m(20.0), m(2.6)]]
# zombiler yalnız caddenin uzak ucundan gelir
SPAWNS = [
    {"name": "Cadde ucu", "a": [m(25.2), m(-4.2)], "b": [m(25.2), m(5.6)], "enter": "walk"},
    {"name": "Cadde (kuzey şeridi)", "a": [m(25.0), m(-4.6)], "b": [m(25.8), m(-1.5)], "enter": "walk"},
    {"name": "Cadde (güney şeridi)", "a": [m(25.0), m(1.5)], "b": [m(25.8), m(6.4)], "enter": "walk"},
]
DOOR = [XF + m(0.6), m(0.5)]
OBST, LIGHTS, FXP = [], [], []
STAGE, FLOODS = args.stage, []
CITY, EXTRA = None, {}
if args.city:           # başka durağın yerleşimi: aynı kadraj ve ışık, bambaşka yer
    import importlib
    CITY = importlib.import_module(args.city)
    CITY.layout(globals())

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
    MAT["rust"] = mat_pbr("pbr_rust", "rusty_metal_03", 1.2, (0.5, 0.36, 0.28), 0.3, metal=0.2)
    MAT["wood"] = mat_pbr("pbr_wood", "weathered_planks", 1.6, (0.85, 0.8, 0.75), 0.35)
parts.bind(MAT, LIGHTS, OBST, FXP)


if CITY:
    CITY.build(globals())
else:
    import street
    street.build(globals())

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


def spot(p, at, energy, size, colr, blend=0.6, soft=0.12):
    sp = bpy.data.lights.new("spot", "SPOT"); sp.energy = energy; sp.spot_size = math.radians(size); sp.spot_blend = blend
    sp.color = colr; sp.shadow_soft_size = soft
    o = link(bpy.data.objects.new("spot", sp), night_coll); o.location = g2b(*[m(q) for q in p])
    o.rotation_euler = (o.location - g2b(*[m(q) for q in at])).to_track_quat("Z", "Y").to_euler()
    night_objs.append(o)


TW = [q / m(1.0) for q in NESTS[0]["p"]]
for sp_ in CITY.SPOTS if CITY else ():
    spot(*sp_)
if not CITY:
    spot((TW[0] + 1.1, TW[1] + 0.9, TW[2] + 2.2), (9.5, -1.0, 0.0), 52000, 46, (1.0, 0.9, 0.74))       # kule projektörü: caddenin ortası
    spot((-6.9, 5.6, 5.0), (7.5, 3.6, 0.0), 30000, 44, (0.86, 0.93, 1.0))                              # teras ışıldağı: güney şeridi
    spot((-6.9, -6.4, 4.4), (4.0, -4.6, 0.0), 11000, 52, (1.0, 0.86, 0.66))
    for k, f in enumerate(FLOODS):          # kalenin projektörleri: hattın önü
        spot(f, (4.5, -4.0 if k == 0 else 4.4, 0.0), 15000, 62, (0.9, 0.95, 1.0), 0.8)
    spot((27.5, -5.0, 6.0), (20.0, 1.0, 0.0), 9000, 80, (0.55, 0.66, 1.0), 1.0, 1.5)                   # uzak uçta soğuk pus ışığı

apply_rotation(CITY is None)


def sun_from(az_screen_u, az_screen_v, elev):
    u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
    dvec = (az_screen_u * u_hat + az_screen_v * v_hat).normalized()
    to_sun = Vector((dvec.x * math.cos(elev), dvec.y * math.cos(elev), math.sin(elev)))
    sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
    return to_sun


def set_dusk():
    """Gece başlangıcı: alçak, kızıl güneş; fenerler yanmaya başlamış."""
    sc.render.film_transparent = False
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
    sc.render.film_transparent = False
    sun_from(0.8, 0.6, math.radians(31))
    sun.data.energy = 7.0; sun.data.color = (1.0, 0.8, 0.58); sun.data.angle = math.radians(1.0)
    sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
    sky.sun_elevation = math.radians(31)
    world.node_tree.links.new(sky.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.17
    sc.view_settings.exposure = float(os.environ.get("DAY_EXP", "-0.5"))
    for inp, dv, nv in NIGHT_EMIT:
        inp.default_value = dv
    for ob in night_objs:
        ob.hide_render = True


NLIT = CITY.NIGHT if CITY else {}          # şehrin gece ayarı: koyu tuğla ve pas biraz daha ay ister


def set_night():
    sc.render.film_transparent = False
    sun_from(-0.4, 0.6, math.radians(38))
    sc.view_settings.exposure = float(os.environ.get("NIGHT_EXP", "-0.95"))
    sun.data.energy = float(os.environ.get("NIGHT_MOON", NLIT.get("moon", 1.6))); sun.data.color = (0.5, 0.62, 1.0); sun.data.angle = math.radians(0.8)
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
        bg.inputs["Strength"].default_value = float(os.environ.get("NIGHT_SKY", NLIT.get("sky", 0.034))) / max(lum, 1e-5)
    for inp, dv, nv in NIGHT_EMIT:
        inp.default_value = nv
    k = float(os.environ.get("NIGHT_LAMP", "0.5"))
    for ob in night_objs:
        ob.hide_render = False
        ob.data.energy *= k


def strips(mode, n):
    """Haritayı n dilim hâlinde çizer ve birleştirir; diskte duran dilim yeniden çizilmez."""
    from PIL import Image
    w = (SX1 - SX0) // n
    H, W = int(round((SY1 - SY0) * args.scale)), int(round((SX1 - SX0) * args.scale))
    full = np.zeros((H, W, 3), np.float32); wt = np.zeros((1, W, 1), np.float32)
    for k in range(n):
        p = os.path.join(args.out, "%s_p%d.png" % (mode, k))
        a, b = max(SX0, SX0 + k * w - 10), min(SX1, SX0 + (k + 1) * w + 10 if k < n - 1 else SX1)
        if not os.path.exists(p):
            bpy.data.objects.remove(sc.camera)
            setup_camera(a, SY0, float(b - a), float(SY1 - SY0), args.scale)
            render(p[:-4] + "_yarim.png", args.samples)
            os.replace(p[:-4] + "_yarim.png", p)
        im = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)[:H]
        x = int(round((a - SX0) * args.scale)); im = im[:, :W - x]; mm = im.shape[1]
        ram = np.ones(mm, np.float32); r = np.clip((np.arange(mm) - 8.5) / 18.0 + 0.5, 0.0, 1.0)
        if a > SX0: ram = np.minimum(ram, r)
        if b < SX1: ram = np.minimum(ram, r[::-1])
        ram = ram[None, :, None] + 1e-4
        full[:im.shape[0], x:x + mm] += im * ram; wt[:, x:x + mm] += ram
    Image.fromarray(np.clip(full / wt + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(args.out, mode + ".png"))
    bpy.data.objects.remove(sc.camera)
    setup_camera(SX0, SY0, float(SX1 - SX0), float(SY1 - SY0), args.scale)


# kadraj: oyun görünümü (FRONT_VIEW) ve geniş/yüksek ekran payı; sahne her yönden taşar
SX0, SX1, SY0, SY1 = -480, 960, -400, 376
info = setup_camera(SX0, SY0, float(SX1 - SX0), float(SY1 - SY0), args.scale)
print("FRAME", SX0, SY0, SX1 - SX0, SY1 - SY0, flush=True)
layout = {
    "iso": info, "terrace_z": ZT, "facade_x": XF, "terrace_x": XT, "stair_x": XS, "stair_y": list(STAIR),
    "block": [X0, X1, Y0, Y1], "quay_x": X1, "road_x": ROAD_X0, "road_y": list(ROAD_Y), "barricade_x": BARR_X, "perch": PERCH,
    "hero": list(HERO), "posts": POSTS, "nests": NESTS, "traps": TRAPS, "door": DOOR, "spawns": SPAWNS, "obstacles": OBST, "fx": FXP,
}
layout.update(EXTRA)
json.dump(layout, open(os.path.join(args.out, "front.json"), "w"), indent=1)
only = args.only.split(",")
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
base_energy = [ob.data.energy for ob in night_objs]
# --crop "u0,v0,u1,v1;..." : yalnız deneme kesitleri (düzen dosyası yine yazılır)
crops = [[int(q) for q in c.split(",")] for c in args.crop.split(";") if c]
if crops:
    json.dump(crops, open(os.path.join(args.out, "crops.json"), "w"))
for mode, fn in (("day", set_day), ("dusk", set_dusk), ("night", set_night)):
    if mode not in only:
        continue
    for ob, e in zip(night_objs, base_energy):
        ob.data.energy = e
    fn()
    if crops:
        for k, c in enumerate(crops):
            bpy.data.objects.remove(sc.camera)
            setup_camera(c[0], c[1], float(c[2] - c[0]), float(c[3] - c[1]), args.scale)
            render(os.path.join(args.out, "%s_c%d.png" % (mode, k)), args.samples)
    elif args.parts:
        strips(mode, args.parts)
    else:
        render(os.path.join(args.out, mode + ".png"), args.samples)
if "light" in only:
    # karakter ışığı: aynı gece ışıkları altında gri kart gibi boş zemin (nesneler görünmez ama gölge düşürür). Renk ve doku
    # karışmadığı için yürüyen zombi gölgeden gölgeye parlayıp sönmez; orta gri, lambanın dibinde bile doyup rengini
    # yitirmez. Hep tam kadraj, dörtte bir çözünürlük.
    if "night" not in only:
        set_night()
    bpy.data.objects.remove(sc.camera)
    setup_camera(SX0, SY0, float(SX1 - SX0), float(SY1 - SY0), args.scale * 0.25)
    wb = MB("greycard"); wb.set("Base Color", (0.14, 0.14, 0.14)); wb.set("Roughness", 1.0)
    sc.view_layers[0].material_override = wb.mat
    for ob in props_coll.all_objects:
        ob.visible_camera = False
    sc.render.image_settings.color_depth = "16"
    render(os.path.join(args.out, "light.png"), 64)
    sc.render.image_settings.color_depth = "8"
    sc.view_layers[0].material_override = None
    for ob in props_coll.all_objects:
        ob.visible_camera = True
    if crops:
        bpy.data.objects.remove(sc.camera)
        c = crops[-1]; setup_camera(c[0], c[1], float(c[2] - c[0]), float(c[3] - c[1]), args.scale)
if "depth" in only:
    if len(crops) > 1 or "light" in only:      # derinlik son yamanın ya da çeyrek boy ışığın kadrajıyla değil, tam kadrajla çizilir
        bpy.data.objects.remove(sc.camera)
        setup_camera(SX0, SY0, float(SX1 - SX0), float(SY1 - SY0), args.scale)
    if args.parts > 1:      # tek parça 8,5 GB bellek ister: dilimler tam piksele denk gelir, ek yeri olmaz
        from PIL import Image
        w = (SX1 - SX0) // args.parts
        for nm, hide in (("depth", False), ("ground", True)):
            row = []
            for k in range(args.parts):
                p = os.path.join(args.out, "%s_p%d.png" % (nm, k))
                if not os.path.exists(p):
                    bpy.data.objects.remove(sc.camera)
                    setup_camera(SX0 + k * w, SY0, float(w), float(SY1 - SY0), args.scale)
                    render_depth(nm + "_yarim", hide, args.out)
                    os.replace(os.path.join(args.out, nm + "_yarim.png"), p)
                row.append(np.asarray(Image.open(p).convert("RGB")))
            Image.fromarray(np.concatenate(row, 1)).save(os.path.join(args.out, nm + ".png"))
    else:
        render_depth("depth", False, args.out)
        render_depth("ground", True, args.out)
print("DONE", flush=True)
