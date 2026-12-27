"""Gerçekçi karakter sprite'ları: MakeHuman gövdesi (human.py) + gövdeden türetilmiş giysiler, teçhizat, silah,
zombi yaraları/kanı. Oyunun izometrik kamerasıyla 8 yönde render edilir; sayfa düzeni build_characters.py ile aynı:
satır = yön (0 = doğu, saat yönünde 45°), sütun = kare (0-7 yürüme, 8-11 ateş/saldırı, 12 bekleme, 13 ölü).
Her sayfanın yanında aynı düzende kamera uzayı normal haritası (<ad>_n.png) da üretilir (Light2D için).

Kullanım: python build_humans.py --out DIR [--only hero,walker] [--samples 16] [--preview]
"""
import bpy, bmesh, math, random, sys, os, json, argparse, time
from mathutils import Vector, Matrix, Euler, noise
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--only", default="")
ap.add_argument("--samples", type=int, default=20)
ap.add_argument("--frame", type=int, default=150)
ap.add_argument("--ss", type=float, default=1.5)
ap.add_argument("--px", type=float, default=40.0)
ap.add_argument("--preview", action="store_true", help="tek yön, büyük kareler: kontrol sayfası")
ap.add_argument("--nonormals", action="store_true")
ap.add_argument("--pmul", type=float, default=2.0)
ap.add_argument("--frames", default="", help="önizlemede yalnız bu kareler (ör. 0,4,8,13)")
ap.add_argument("--dir", type=int, default=1)
ap.add_argument("--metaonly", action="store_true", help="render yok: yalnız kare/namlu bilgisi (json)")
ap.add_argument("--turrets", action="store_true", help="karakter yerine silah yuvası sayfalarını üret")
ap.add_argument("--cells", default="", help="--turrets: yalnız bu yön:kare hücreleri (0:0,2:1)")
ap.add_argument("--sheets", action="store_true", help="gece karakterleri: klip tabanlı, sıkı paketli sayfalar (sheets.py, clips.py)")
ap.add_argument("--wear", action="store_true", help="cephe arkası iş sayfaları (*_work) gece kıyafetleriyle (wear.py)")
ap.add_argument("--portraits", action="store_true", help="ekip ekranı portreleri (portraits.py)")
ap.add_argument("--gibs", action="store_true", help="kopan uzuv atlası (gibs.py)")
ap.add_argument("--events", action="store_true", help="sabah olayı kartlarının resimleri (build_events.py)")
ap.add_argument("--props", action="store_true", help="--sheets ile: devlerin kanca, zincir ve hoparlör parçaları (giant_props.py)")
ap.add_argument("--clips", default="", help="--sheets ile yalnız bu klipler")
ap.add_argument("--raiders", action="store_true", help="yol savaşının yağmacıları: motosiklet, zırhlı araba, dresin (raiders.py)")
ap.add_argument("--dirs", default="", help="--sheets önizleme: yalnız bu yerel yönler (derece)")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
PX = args.px
ELEV = math.radians(35.0)
CE, SE = math.cos(ELEV), math.sin(ELEV)
A = 1.0 / math.sqrt(2.0)
WALK, ACT, IDLE, DEAD = 8, 4, 1, 1
Z_ACT, Z_IDLE, Z_HIT, Z_DIE = 5, 3, 3, 4    # zombi: saldırı, nefesli bekleme, isabet sarsılması, iki yığılma (geri/öne)
NF = WALK + ACT + IDLE + DEAD

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = args.samples
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "8"


def view_color():
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -1.5


view_color()

# ---------------------------------------------------------------- malzeme yardımcıları


class NB:
    """Küçük düğüm kurucu."""

    def __init__(self, m):
        self.m = m; self.n = m.node_tree.nodes; self.l = m.node_tree.links

    def node(self, t, **kw):
        nd = self.n.new(t)
        for k, v in kw.items():
            if k.startswith("i_"):
                nd.inputs[k[2:].replace("_", " ")].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def link(self, a, b):
        self.l.new(a, b)

    def math(self, op, a, b=None, c=None, clamp=False):
        if isinstance(c, bool):
            c, clamp = None, c
        nd = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                self.link(v, nd.inputs[i])
        return nd.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        nd = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        for sock, v in ((nd.inputs[0], fac), (nd.inputs[6], a), (nd.inputs[7], b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, tuple):
                sock.default_value = (*v[:3], 1) if len(v) == 3 else v
            else:
                self.link(v, sock)
        return nd.outputs[2]

    def attr(self, name, kind="Fac"):
        nd = self.node("ShaderNodeAttribute", attribute_name=name)
        return nd.outputs[kind]

    def rest(self):
        return self.attr("rest", "Vector")

    def noise(self, vec, scale, detail=4.0, rough=0.55, dist=0.0):
        nd = self.node("ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough, i_Distortion=dist)
        self.link(vec, nd.inputs["Vector"])
        return nd.outputs["Fac"]

    def ramp(self, fac, a, b, ca=None, cb=None):
        nd = self.node("ShaderNodeValToRGB")
        nd.color_ramp.elements[0].position = a; nd.color_ramp.elements[1].position = b
        if ca:
            nd.color_ramp.elements[0].color = (*ca, 1)
        if cb:
            nd.color_ramp.elements[1].color = (*cb, 1)
        self.link(fac, nd.inputs["Fac"])
        return nd.outputs["Color"]

    def img(self, path, vec, cs="sRGB", scale=1.0):
        im = bpy.data.images.load(path, check_existing=True)
        if cs != "sRGB":
            im.colorspace_settings.name = "Non-Color"
        mp = self.node("ShaderNodeMapping", vector_type="POINT")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        self.link(vec, mp.inputs["Vector"])
        t = self.node("ShaderNodeTexImage", projection="BOX", projection_blend=0.3)
        t.image = im
        self.link(mp.outputs[0], t.inputs["Vector"])
        return t.outputs["Color"]


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, NB(m), m.node_tree.nodes["Principled BSDF"]


BLOOD = (0.11, 0.008, 0.006)
BLOOD_DRY = (0.06, 0.012, 0.008)


def add_blood(nb, col, rough, mask, amount=1.0, wet=True):
    """Kan maskesi (0..1) + sıçrama gürültüsü -> renge ve pürüzlülüğe uygula."""
    r = nb.rest()
    sp = nb.noise(r, 34.0, 6.0, 0.7, 0.6)
    spm = nb.math("MULTIPLY_ADD", sp, 1.6, 0.1)
    m = nb.math("MULTIPLY", mask, spm, clamp=True)
    m = nb.math("MULTIPLY", m, amount, clamp=True)
    dry = nb.noise(r, 9.0, 3.0)
    bc = nb.mix(dry, BLOOD, BLOOD_DRY)
    col = nb.mix(m, col, bc)
    rough = nb.math("ADD", nb.math("MULTIPLY", rough, nb.math("SUBTRACT", 1.0, m)),
                    nb.math("MULTIPLY", m, 0.18 if wet else 0.5))
    return col, rough, m


def skin_mat(name, tone, zombie=0.0, blood=0.0, rot=0.0, burnt=False):
    """Deri: ton + benek + SSS; zombi: solgunluk, damarlar, morluklar, göz çukuru, ağız/el kanı, yaralar."""
    m, nb, b = new_mat(name)
    r = nb.rest()
    mot = nb.noise(r, 55.0, 5.0)
    col = nb.mix(nb.math("MULTIPLY", mot, 0.35), tone, tuple(c * 0.72 for c in tone))
    red = nb.noise(r, 6.0, 2.0)
    col = nb.mix(nb.math("MULTIPLY", red, 0.18), col, (tone[0] * 1.05, tone[1] * 0.7, tone[2] * 0.65), "MIX")
    rough = nb.math("MULTIPLY_ADD", nb.noise(r, 80.0, 3.0), 0.2, 0.38)
    eye = nb.attr("m_eye")
    if zombie > 0:
        # damar ağı
        v = nb.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=22.0)
        nb.link(r, v.inputs["Vector"])
        vm = nb.ramp(v.outputs["Distance"], 0.0, 0.035, (0.0, 0.0, 0.0), (1, 1, 1))
        vein_col = nb.mix(0.55 * zombie, (1, 1, 1), vm, "MIX")
        col = nb.mix(1.0, col, vein_col, "MULTIPLY")
        bru = nb.noise(r, 3.5, 4.0)
        brm = nb.ramp(bru, 0.55, 0.72)
        bw = nb.node("ShaderNodeRGBToBW"); nb.link(brm, bw.inputs[0])
        col = nb.mix(nb.math("MULTIPLY", bw.outputs[0], 0.75 * zombie), col, (0.16, 0.09, 0.13))
        # çürük lekeler (yeşil-sarı)
        rt = nb.noise(r, 7.0, 5.0, 0.6, 0.5)
        rtm = nb.ramp(rt, 0.6, 0.7)
        bw2 = nb.node("ShaderNodeRGBToBW"); nb.link(rtm, bw2.inputs[0])
        col = nb.mix(nb.math("MULTIPLY", bw2.outputs[0], rot), col, (0.22, 0.24, 0.1))
        # göz çukuru: koyu kırmızımsı mor
        col = nb.mix(nb.math("MULTIPLY", eye, 0.9), col, (0.05, 0.015, 0.02))
        rough = nb.math("MULTIPLY", rough, 0.85)
    else:
        col = nb.mix(nb.math("MULTIPLY", eye, 0.25), col, tuple(c * 0.6 for c in tone))
    # kir
    dirt = nb.noise(r, 12.0, 4.0)
    dm = nb.math("MULTIPLY", nb.math("SUBTRACT", dirt, 0.45, clamp=True), 1.2 + zombie)
    col = nb.mix(dm, col, (0.16, 0.13, 0.1))
    if blood > 0 or zombie > 0:
        mask = nb.math("MAXIMUM", nb.attr("m_mouth"), nb.attr("m_hand"))
        mask = nb.math("MAXIMUM", mask, nb.attr("m_wound"))
        col, rough, bm = add_blood(nb, col, rough, mask, 1.0 + blood)
        # açık yara: kanın içinde koyu et
        core = nb.math("GREATER_THAN", nb.attr("m_wcore"), 0.5)
        col = nb.mix(core, col, (0.05, 0.004, 0.004))
        h = nb.math("ADD", nb.math("MULTIPLY", nb.attr("m_wcore"), -0.6), nb.math("MULTIPLY", nb.noise(r, 120.0, 2.0), 0.3))
    else:
        h = nb.math("MULTIPLY", nb.noise(r, 140.0, 2.0), 0.3)
    if burnt:
        # kömürleşmiş deri: kabuk çatlaklarından çiğ kırmızı et, kabarmış kabuk lekeleri
        cv = nb.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=34.0)
        nb.link(r, cv.inputs["Vector"])
        crack = nb.ramp(cv.outputs["Distance"], 0.0, 0.05, (1, 1, 1), (0, 0, 0))
        cbw = nb.node("ShaderNodeRGBToBW"); nb.link(crack, cbw.inputs[0])
        col = nb.mix(nb.math("MULTIPLY", cbw.outputs[0], 0.9), col, (0.32, 0.05, 0.035))
        blis = nb.ramp(nb.noise(r, 18.0, 4.0), 0.58, 0.66)
        bb = nb.node("ShaderNodeRGBToBW"); nb.link(blis, bb.inputs[0])
        col = nb.mix(nb.math("MULTIPLY", bb.outputs[0], 0.7), col, (0.42, 0.24, 0.17))
        rough = nb.math("ADD", rough, 0.25)
        h = nb.math("ADD", h, nb.math("MULTIPLY", cv.outputs["Distance"], 6.0))
    nb.link(col, b.inputs["Base Color"])
    nb.link(rough, b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value = 0.12 if zombie == 0 else 0.05
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    b.inputs["Subsurface Scale"].default_value = 0.008
    bump = nb.node("ShaderNodeBump", i_Strength=0.25, i_Distance=0.004)
    nb.link(h, bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def cloth_mat(name, tex, tint, size=0.35, rough_mul=1.0, dirt=0.4, blood=0.0, wear=0.3, sheen=0.3, leather=False):
    """Poly Haven kumaş dokusu (dinlenme koordinatında kutu izdüşümü), renge boyanır; kir, aşınma, kan."""
    m, nb, b = new_mat(name)
    r = nb.rest()
    d = os.path.join(TEX, tex)
    base = nb.img(os.path.join(d, "diff.jpg"), r, scale=1.0 / size)
    bw = nb.node("ShaderNodeRGBToBW"); nb.link(base, bw.inputs[0])
    # dokunun parlaklık desenini koru, rengi tint'e çek
    lum = nb.math("MULTIPLY", bw.outputs[0], 2.2)
    col = nb.mix(1.0, tint, nb.node("ShaderNodeCombineColor").outputs[0], "MULTIPLY")
    cc = col.node.inputs[7]
    comb = nb.node("ShaderNodeCombineColor")
    for i in range(3):
        nb.link(lum, comb.inputs[i])
    nb.link(comb.outputs[0], cc)
    col = nb.mix(0.1, col, base, "MIX")   # biraz özgün renk dokusu
    rimg = nb.img(os.path.join(d, "rough.jpg"), r, "Non-Color", 1.0 / size)
    rbw = nb.node("ShaderNodeRGBToBW"); nb.link(rimg, rbw.inputs[0])
    rough = nb.math("MULTIPLY", rbw.outputs[0], rough_mul)
    # solma/aşınma: geniş lekeler açılır
    wn = nb.noise(r, 4.0, 3.0)
    wm = nb.math("MULTIPLY", nb.math("SUBTRACT", wn, 0.5, clamp=True), wear * 2.5)
    col = nb.mix(wm, col, nb.mix(0.5, col, (0.55, 0.52, 0.46)), "MIX")
    # kir: aşağıda ve rastgele lekelerde
    low = nb.attr("m_low")
    dn = nb.noise(r, 9.0, 5.0, 0.6)
    dm = nb.math("MULTIPLY", nb.math("ADD", nb.math("MULTIPLY", low, 0.9), nb.math("SUBTRACT", dn, 0.55)), dirt, clamp=True)
    col = nb.mix(dm, col, (0.13, 0.105, 0.075))
    rough = nb.math("ADD", rough, nb.math("MULTIPLY", dm, 0.2))
    if blood > 0:
        mask = nb.math("MAXIMUM", nb.attr("m_wound"), nb.attr("m_mouth"))
        mask = nb.math("MAXIMUM", mask, nb.math("MULTIPLY", nb.attr("m_splat"), 1.0))
        col, rough, _ = add_blood(nb, col, rough, mask, blood, wet=False)
    nb.link(col, b.inputs["Base Color"])
    nb.link(nb.math("MINIMUM", rough, 1.0), b.inputs["Roughness"])
    if not leather:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.6
    hp = os.path.join(d, "disp.jpg")
    if os.path.exists(hp):
        h = nb.img(hp, r, "Non-Color", 1.0 / size)
        hb = nb.node("ShaderNodeRGBToBW"); nb.link(h, hb.inputs[0])
        bump = nb.node("ShaderNodeBump", i_Strength=0.5, i_Distance=0.002)
        nb.link(hb.outputs[0], bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def plain_mat(name, color, rough=0.5, metal=0.0, nz=0.2, scale=30.0, bumpv=0.1, coat=0.0):
    m, nb, b = new_mat(name)
    tc = nb.node("ShaderNodeTexCoord")
    v = tc.outputs["Object"]
    n_ = nb.noise(v, scale, 5.0)
    col = nb.mix(nb.math("MULTIPLY", n_, nz), color, tuple(c * 0.5 for c in color))
    nb.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if bumpv:
        bump = nb.node("ShaderNodeBump", i_Strength=bumpv, i_Distance=0.003)
        nb.link(nb.noise(v, scale * 3, 3.0), bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def hair_mat(name, color, grey=0.0):
    m, nb, b = new_mat(name)
    r = nb.rest()
    w = nb.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z", i_Scale=180.0, i_Distortion=14.0, i_Detail=4.0)
    nb.link(r, w.inputs["Vector"])
    col = nb.mix(nb.math("MULTIPLY", w.outputs["Fac"], 0.6), color, tuple(c * 0.4 for c in color))
    if grey:
        col = nb.mix(nb.math("MULTIPLY", nb.noise(r, 40.0), grey), col, (0.45, 0.43, 0.4))
    nb.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Sheen Weight"].default_value = 0.4
    bump = nb.node("ShaderNodeBump", i_Strength=0.6, i_Distance=0.004)
    nb.link(w.outputs["Fac"], bump.inputs["Height"]); nb.link(bump.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- karakter kurulumu

TORSO = {"spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"}
UA = {"upperarm_l", "upperarm_r"}
LA = {"lowerarm_l", "lowerarm_r"}
HAND = {b + s for b in ("hand_", "thumb_01_", "thumb_02_", "thumb_03_", "index_01_", "index_02_", "index_03_",
                         "middle_01_", "middle_02_", "middle_03_", "ring_01_", "ring_02_", "ring_03_",
                         "pinky_01_", "pinky_02_", "pinky_03_") for s in ("l", "r")}
THIGH = {"thigh_l", "thigh_r"}
CALF = {"calf_l", "calf_r"}
FOOT = {"foot_l", "foot_r", "ball_l", "ball_r"}


# ---------------------------------------------------------------- silahlar
# parça: (b=kutu boyut | c=silindir (yarıçap, uzunluk)), konum (namlu -Y), malzeme, {rx: eğim°, ax, rt: uç daralma, tag}
# butt: dipçik sonu (omza dayanır), kick: geri tepme, well: şarjör yuvası, rack: kurma kolu, grip/fore: el hedefleri
GUNS = {
    "rifle": {"butt": 0.31, "kick": 0.035, "muzzle": (0, -0.765, 0.012), "grip": (0.0, 0.06, -0.07), "fore": (0.0, -0.25, -0.035),
              "well": (0, -0.12, -0.035), "rack": (0.045, -0.04, 0.03), "parts": [
        ("b", (0.05, 0.3, 0.075), (0, -0.05, 0), "steel"),
        ("b", (0.045, 0.08, 0.03), (0, -0.08, 0.05), "steel"),
        ("b", (0.05, 0.2, 0.065), (0, -0.3, -0.005), "wood"),
        ("b", (0.04, 0.22, 0.085), (0, 0.2, -0.035), "wood", {"rx": -6}),
        ("b", (0.035, 0.04, 0.1), (0, 0.06, -0.07), "wood", {"rx": 18}),
        ("b", (0.032, 0.06, 0.17), (0, -0.13, -0.11), "steel", {"rx": 14, "tag": "mag"}),
        ("b", (0.012, 0.02, 0.035), (0, -0.6, 0.035), "steel"),
        ("b", (0.012, 0.05, 0.012), (0.03, -0.04, 0.03), "steel"),
        ("c", (0.011, 0.36), (0, -0.55, 0.012), "steel"),
        ("c", (0.0085, 0.3), (0, -0.48, 0.045), "steel"),
        ("c", (0.016, 0.05), (0, -0.74, 0.012), "steel"),
    ]},
    "shotgun": {"butt": 0.39, "kick": 0.05, "muzzle": (0, -0.66, 0.022), "grip": (0.0, 0.09, -0.075), "fore": (0.0, -0.32, -0.042),
                "well": (0, -0.05, -0.045), "rack": (0.0, -0.32, -0.042), "parts": [
        ("b", (0.05, 0.22, 0.07), (0, -0.02, 0), "steel"),
        ("c", (0.012, 0.52), (0, -0.39, 0.022), "steel"),
        ("c", (0.011, 0.4), (0, -0.33, -0.012), "steel"),
        ("b", (0.054, 0.17, 0.052), (0, -0.32, -0.016), "wood", {"tag": "slide"}),
        ("b", (0.042, 0.3, 0.085), (0, 0.25, -0.05), "wood", {"rx": -9}),
        ("b", (0.036, 0.07, 0.085), (0, 0.1, -0.06), "wood", {"rx": 22}),
        ("b", (0.012, 0.055, 0.022), (0, 0.04, -0.048), "steel"),
        ("b", (0.008, 0.008, 0.012), (0, -0.64, 0.038), "brass"),
        ("c", (0.0095, 0.068), (0, -0.05, -0.06), "red", {"tag": "shell"}),
        ("c", (0.0095, 0.06), (-0.032, -0.08, 0.005), "red", {"ax": "z"}),
        ("c", (0.0095, 0.06), (-0.032, -0.055, 0.005), "red", {"ax": "z"}),
        ("c", (0.0095, 0.06), (-0.032, -0.03, 0.005), "red", {"ax": "z"}),
        ("c", (0.0095, 0.06), (-0.032, -0.005, 0.005), "red", {"ax": "z"}),
    ]},
    "smg": {"butt": 0.35, "kick": 0.022, "muzzle": (0, -0.36, 0.01), "grip": (0.0, 0.06, -0.08), "fore": (0.0, -0.17, -0.045),
            "well": (0, -0.08, -0.04), "rack": (0.0, -0.24, 0.05), "parts": [
        ("b", (0.045, 0.27, 0.065), (0, -0.04, 0), "steel"),
        ("c", (0.017, 0.14), (0, -0.245, 0.01), "steel"),
        ("c", (0.011, 0.05), (0, -0.335, 0.01), "steel"),
        ("b", (0.052, 0.12, 0.05), (0, -0.17, -0.022), "poly"),
        ("b", (0.028, 0.034, 0.2), (0, -0.08, -0.12), "steel", {"rx": 8, "tag": "mag"}),
        ("b", (0.035, 0.045, 0.1), (0, 0.06, -0.075), "poly", {"rx": 16}),
        ("b", (0.008, 0.25, 0.01), (0.019, 0.22, -0.005), "steel"),
        ("b", (0.008, 0.25, 0.01), (-0.019, 0.22, -0.005), "steel"),
        ("b", (0.05, 0.016, 0.095), (0, 0.345, -0.04), "poly"),
        ("b", (0.02, 0.02, 0.03), (0, 0.06, 0.045), "steel"),
        ("b", (0.008, 0.012, 0.03), (0, -0.2, 0.045), "steel"),
        ("c", (0.009, 0.13), (0, -0.2, 0.042), "steel"),
        ("b", (0.012, 0.05, 0.02), (0, 0.035, -0.045), "steel"),
    ]},
    "sniper": {"butt": 0.46, "kick": 0.045, "dz": 0.01, "muzzle": (0, -0.84, 0.012), "grip": (0.0, 0.1, -0.07), "fore": (0.0, -0.3, -0.052),
               "well": (0, -0.03, -0.04), "rack": (0.065, 0.05, 0.02), "bolt_piv": (0, 0.05, 0.02), "bolt_knob": (0.065, 0.05, 0.02), "parts": [
        ("b", (0.045, 0.24, 0.06), (0, -0.02, 0), "steel"),
        ("c", (0.012, 0.64), (0, -0.46, 0.012), "steel"),
        ("c", (0.016, 0.06), (0, -0.8, 0.012), "steel"),
        ("b", (0.052, 0.42, 0.06), (0, -0.32, -0.022), "wood"),
        ("b", (0.045, 0.36, 0.11), (0, 0.28, -0.05), "wood", {"rx": -6}),
        ("b", (0.04, 0.14, 0.03), (0, 0.24, 0.022), "wood"),
        ("b", (0.035, 0.06, 0.09), (0, 0.1, -0.06), "wood", {"rx": 20}),
        ("c", (0.017, 0.3), (0, -0.04, 0.075), "steel"),
        ("c", (0.025, 0.07), (0, -0.22, 0.075), "steel", {"rt": 0.75}),
        ("c", (0.021, 0.05), (0, 0.13, 0.075), "steel"),
        ("c", (0.022, 0.004), (0, -0.257, 0.075), "glass"),
        ("b", (0.03, 0.02, 0.04), (0, -0.1, 0.048), "steel"),
        ("b", (0.03, 0.02, 0.04), (0, 0.04, 0.048), "steel"),
        ("c", (0.01, 0.026), (0, -0.04, 0.1), "steel", {"ax": "z"}),
        ("c", (0.006, 0.05), (0.035, 0.05, 0.02), "steel", {"ax": "x", "tag": "bolt"}),
        ("b", (0.03, 0.06, 0.05), (0, -0.03, -0.055), "steel", {"tag": "mag"}),
        ("b", (0.01, 0.2, 0.012), (0.012, -0.5, -0.06), "steel"),
        ("b", (0.01, 0.2, 0.012), (-0.012, -0.5, -0.06), "steel"),
        ("c", (0.006, 0.05), (0, -0.04, -0.02), "brass", {"tag": "shell"}),
    ]},
    "lmg": {"butt": 0.49, "kick": 0.03, "muzzle": (0, -0.88, 0.02), "grip": (0.0, 0.13, -0.085), "fore": (0.0, -0.2, -0.065),
            "well": (-0.02, -0.04, -0.06), "rack": (0.045, -0.08, 0.0), "parts": [
        ("b", (0.06, 0.38, 0.09), (0, -0.02, 0), "steel"),
        ("b", (0.055, 0.18, 0.025), (0, 0.0, 0.055), "steel"),
        ("c", (0.014, 0.6), (0, -0.5, 0.02), "steel"),
        ("c", (0.021, 0.08), (0, -0.84, 0.02), "steel", {"rt": 0.7}),
        ("c", (0.008, 0.42), (0, -0.4, -0.012), "steel"),
        ("b", (0.012, 0.14, 0.012), (0, -0.3, 0.075), "steel"),
        ("b", (0.012, 0.012, 0.05), (0, -0.36, 0.05), "steel"),
        ("b", (0.012, 0.012, 0.05), (0, -0.24, 0.05), "steel"),
        ("b", (0.012, 0.32, 0.014), (0.016, -0.56, -0.02), "steel"),
        ("b", (0.012, 0.32, 0.014), (-0.016, -0.56, -0.02), "steel"),
        ("b", (0.09, 0.12, 0.13), (-0.02, -0.04, -0.115), "olive", {"tag": "mag"}),
        ("b", (0.022, 0.016, 0.03), (0.04, -0.03, -0.04), "brass"),
        ("b", (0.022, 0.016, 0.03), (0.045, -0.03, -0.012), "brass"),
        ("b", (0.035, 0.045, 0.11), (0, 0.13, -0.08), "poly", {"rx": 15}),
        ("b", (0.04, 0.3, 0.03), (0, 0.33, 0.0), "steel"),
        ("b", (0.045, 0.03, 0.12), (0, 0.48, -0.045), "poly"),
        ("b", (0.012, 0.3, 0.012), (0, 0.33, -0.075), "steel", {"rx": -12}),
    ]},
}
WEAPONS = list(GUNS.keys())


class Char:
    def __init__(self, name, s):
        self.name = name; self.s = s
        self.rng = random.Random(s.get("seed", hash(name) & 0xffff))
        self.h = human.Human(name, gender=s.get("gender", 1.0), age=s.get("age", 0.5), muscle=s.get("muscle", 0.5),
                             weight=s.get("weight", 0.5), height=s.get("height", 0.5), prop=s.get("prop", 0.6),
                             race=s.get("race"), extra=s.get("extra", ()), keep=(), arms_down=48)
        h = self.h
        self.dom = h.dominant_bone()
        J = h.joints
        self.waist = J["joint-spine-3"].z if "joint-spine-3" in J else J["joint-pelvis"].z + 0.1
        self.waist = J["joint-pelvis"].z + 0.07
        self.knee = J["joint-l-knee"].z
        self.neck = J["joint-neck"].z
        self.headc = (J["joint-head"] + J["joint-head-2"]) / 2
        self.eyez = J["joint-l-eye"].z
        self.objs = []
        self._wounds()
        zombie = s.get("zombie", 0.0)
        tone = s.get("skin", (0.6, 0.42, 0.32))
        self.skin = skin_mat(name + "_skin", tone, zombie, s.get("blood", 0.0), s.get("rot", 0.3), s.get("burnt", False))
        self.body = h.make_mesh("body", ["body"], mats=[self.skin])
        self._masks(self.body)
        self.objs.append(self.body)
        eyes = h.make_mesh("eyes", ["helper-l-eye", "helper-r-eye"],
                           mats=[plain_mat(name + "_eye", (0.62, 0.6, 0.48) if zombie else (0.06, 0.05, 0.045), 0.15, bumpv=0)])
        self.objs.append(eyes)
        self._clothes()
        self._hair()
        self._gear()

    # -- yardımcılar
    def face_in(self, bones, zmin=-9, zmax=9, pred=None, need=0.5):
        dom = self.dom; co = self.h.co

        def f(ids):
            k = sum(1 for i in ids if dom.get(i) in bones)
            if k < need * len(ids):
                return False
            z = sum(co[i].z for i in ids) / len(ids)
            if not (zmin <= z <= zmax):
                return False
            if pred and not pred(sum((co[i] for i in ids), Vector()) / len(ids), {dom.get(i) for i in ids}):
                return False
            return True
        return f

    def _wounds(self):
        s = self.s; rng = self.rng
        self.wounds = []
        if not s.get("zombie"):
            return
        h = self.h
        body_ids = [i for fi in human._load_base()["g"]["body"] for i in human._load_base()["f"][fi][0]]
        cand = [i for i in set(body_ids) if self.dom.get(i) in (TORSO | UA | LA | THIGH | {"neck_01"})]
        for _ in range(s.get("wounds", 4)):
            i = rng.choice(cand)
            self.wounds.append((h.co[i].copy(), rng.uniform(0.035, 0.08)))
        if s.get("neckbite"):
            p = (h.joints["joint-neck"] + h.joints["joint-l-clavicle"]) / 2
            self.wounds.append((p + Vector((0.0, -0.03, 0.02)), 0.06))

    def _masks(self, ob, cloth=False):
        """Dinlenme konumuna göre vertex maskeleri (deformasyonda kaymaz)."""
        me = ob.data; J = self.h.joints
        idx = [0] * len(me.vertices); me.attributes["mh_index"].data.foreach_get("value", idx)
        rest = [me.attributes["rest"].data[i].vector.copy() for i in range(len(me.vertices))]
        names = ("m_eye", "m_mouth", "m_hand", "m_wound", "m_wcore", "m_low", "m_splat")
        vals = {k: [0.0] * len(rest) for k in names}
        ze = self.s.get("zombie", 0.0)
        mouth = J["joint-mouth"]
        rng = random.Random(7)
        splats = [(Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2), rng.uniform(0.3, 1.5))), rng.uniform(0.05, 0.14))
                  for _ in range(self.s.get("splats", 0))]
        for k, p in enumerate(rest):
            d = min((p - J["joint-l-eye"]).length, (p - J["joint-r-eye"]).length)
            vals["m_eye"][k] = math.exp(-(d / 0.022) ** 2)
            if ze:
                dm = p - mouth
                # ağızdan çeneye, boyna ve göğse akan kan
                down = max(0.0, -dm.z)
                lat = math.hypot(dm.x * 1.3, dm.y + 0.0 if dm.y < 0 else dm.y * 3)
                vals["m_mouth"][k] = max(0.0, 1.0 - lat / (0.035 + down * 0.35)) * (1.0 if down < 0.35 else 0.0) * self.s.get("mouthblood", 1.0)
                if self.dom.get(idx[k]) in HAND or self.dom.get(idx[k]) in LA and p.z < J["joint-l-elbow"].z - 0.12:
                    vals["m_hand"][k] = 0.9
                w = 0.0; c = 0.0
                for (q, rr) in self.wounds:
                    dd = (p - q).length
                    w = max(w, 1.0 - dd / (rr * 2.2))
                    c = max(c, 1.0 - dd / (rr * 0.55))
                vals["m_wound"][k] = max(0.0, w); vals["m_wcore"][k] = max(0.0, c)
                sp = 0.0
                for (q, rr) in splats:
                    sp = max(sp, 1.0 - (p - q).length / rr)
                vals["m_splat"][k] = sp
            vals["m_low"][k] = max(0.0, min(1.0, (0.55 - p.z) / 0.5))
        for kname, arr in vals.items():
            a = me.attributes.new(kname, "FLOAT", "POINT")
            a.data.foreach_set("value", arr)

    def garment(self, gname, filt, offset, mat, thick=0.004, wrinkle=0.004, tear=0.0, hem=0.0, groups=("body",)):
        h = self.h
        ob = h.make_mesh(gname, list(groups), offset=offset, mats=[mat], face_filter=filt)
        if tear > 0 or hem > 0:
            self._tear(ob, tear, hem)
        self._masks(ob, True)
        # kırışık (dinlenme halinde, iskeletten önce)
        if wrinkle:
            tex = bpy.data.textures.get("wr_" + gname) or bpy.data.textures.new("wr_" + gname, "CLOUDS")
            tex.noise_scale = 0.06; tex.noise_depth = 3
            dm = ob.modifiers.new("wr", "DISPLACE"); dm.texture = tex; dm.strength = wrinkle; dm.mid_level = 0.5
            dm.texture_coords = "LOCAL"
            ob.modifiers.move(len(ob.modifiers) - 1, 0)
        if thick:
            so = ob.modifiers.new("th", "SOLIDIFY"); so.thickness = thick; so.offset = -1.0
            so.use_even_offset = False
            ob.modifiers.move(len(ob.modifiers) - 1, 1 if wrinkle else 0)
        self.objs.append(ob)
        return ob

    def _tear(self, ob, tear, hem):
        """Yırtıklar: gürültü eşiğinin altında kalan yüzleri sil; etek/kol uçlarında düzensiz kenar."""
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        rest_l = bm.verts.layers.float_vector.get("rest")
        seed = Vector((self.rng.uniform(0, 100), self.rng.uniform(0, 100), 0))
        vals = []
        for f in bm.faces:
            c = sum((v[rest_l] for v in f.verts), Vector()) / len(f.verts)
            vals.append(noise.noise(c * 6.0 + seed) + 0.3 * noise.noise(c * 22.0 + seed * 2))
        kill = []
        if tear > 0 and vals:
            th = sorted(vals)[int(len(vals) * (1.0 - tear * 0.28)) - 1]
            kill = [f for f, v in zip(bm.faces, vals) if v > th]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        # kenar yırtığı: sınıra yakın yüzleri rastgele sil (2 tur)
        for _ in range(int(hem * 3)):
            bnd = [f for f in bm.faces if any(e.is_boundary for e in f.edges)]
            kill = [f for f in bnd if self.rng.random() < 0.45]
            bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me); bm.free()

    def _clothes(self):
        s = self.s; h = self.h; J = h.joints
        ze = s.get("zombie", 0.0)
        tear = s.get("tear", 0.0)
        bl = s.get("cloth_blood", 0.0)
        boot_top = s.get("boot_top", 0.3)
        sleeve = s.get("sleeve", "long")   # long / short / none / roll
        neckz = self.neck - 0.035
        if s.get("shirt"):
            tex, tint = s["shirt"]
            mat = cloth_mat(self.name + "_shirt", tex, tint, s.get("shirt_size", 0.3), dirt=0.35 + ze * 0.4, blood=bl, wear=0.35)
            arms = set()
            elbow = J["joint-l-elbow"].z
            if sleeve == "long":
                arms = UA | LA
            elif sleeve == "roll":
                arms = UA | LA
            elif sleeve == "short":
                arms = UA
            wrist = J["joint-l-hand"].z

            def pred(c, bs):
                if c.z > neckz:
                    return False
                isarm = bool(bs & (UA | LA))
                if isarm and sleeve == "short" and c.z < elbow + 0.13:
                    return False
                if isarm and sleeve == "roll" and c.z < elbow - 0.07:
                    return False
                if isarm and c.z < wrist + 0.03:
                    return False
                return True
            bones = TORSO | arms | {"neck_01", "pelvis"}
            self.garment("shirt", self.face_in(bones, self.waist - (0.13 if s.get("coat") else 0.05), 9, pred), 0.011 if not s.get("coat") else 0.02,
                         mat, wrinkle=0.005, tear=tear, hem=tear)
            if s.get("coat"):
                # paltonun eteği: kalça ve uyluk üstü
                self.garment("coatskirt", self.face_in({"pelvis", "thigh_l", "thigh_r"}, J["joint-l-knee"].z + 0.14, self.waist - 0.04),
                             0.03, mat, wrinkle=0.008, tear=tear, hem=tear + 0.3)
        if s.get("pants"):
            tex, tint = s["pants"]
            mat = cloth_mat(self.name + "_pants", tex, tint, s.get("pants_size", 0.3), dirt=0.55 + ze * 0.3, blood=bl * 0.7, wear=0.3)
            short = s.get("shorts")
            zmin = self.knee + 0.05 if short else boot_top - (0.08 if not s.get("boots") else 0.0)
            self.garment("pants", self.face_in({"pelvis"} | THIGH | CALF, zmin, self.waist + 0.035), 0.009, mat,
                         wrinkle=0.005, tear=tear * 0.8, hem=tear)
            if s.get("belt"):
                bm_ = plain_mat(self.name + "_belt", (0.06, 0.04, 0.025), 0.5)
                self.garment("belt", self.face_in({"pelvis", "spine_01"}, self.waist - 0.0, self.waist + 0.045, need=0.3), 0.017, bm_,
                             thick=0.006, wrinkle=0)
        if s.get("boots"):
            col = s["boots"]
            mat = cloth_mat(self.name + "_boot", "brown_leather", col, 0.2, rough_mul=0.8, dirt=0.8, wear=0.2, leather=True)
            b = self.garment("boots", self.face_in(FOOT | CALF, -1, boot_top, need=0.3), 0.0, mat, thick=0.008, wrinkle=0.0)
            self._shoe(b)
            # taban: alt vertexleri yere bastır
            for v in b.data.vertices:
                if v.co.z < 0.03:
                    v.co.z = min(v.co.z, 0.0)
        if s.get("gloves"):
            mat = plain_mat(self.name + "_glove", s["gloves"], 0.6, nz=0.3)
            self.garment("gloves", self.face_in(HAND | LA, -9, J["joint-l-hand"].z + 0.07, need=0.5), 0.004, mat, thick=0.002, wrinkle=0.001)
        if s.get("vest"):
            tex, tint = s["vest"]
            mat = cloth_mat(self.name + "_vest", tex, tint, 0.25, dirt=0.35, wear=0.25)
            self.garment("vest", self.face_in(TORSO | {"pelvis"}, self.waist - 0.02, neckz - 0.03,
                                              lambda c, bs: not (bs & UA)), 0.04, mat, thick=0.012, wrinkle=0.006)

    def _shoe(self, ob):
        """Ayak kabuğunu ayakkabıya çevir: parmakları düzleştir (yanal yumuşatma), burnu yuvarla, taban ekle."""
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        rest_l = bm.verts.layers.float_vector.get("rest")
        for _ in range(30):
            new = {}
            for v in bm.verts:
                if v.co.z > 0.09 or not v.link_edges:
                    continue
                avg = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
                new[v] = v.co.lerp(avg, 0.7)
            for v, c in new.items():
                v.co = c
        bm.normal_update()
        for v in bm.verts:
            k = max(0.0, min(1.0, (0.12 - v.co.z) / 0.1))
            v.co += v.normal * (0.011 + 0.008 * k)
            if v.co.z < 0.012:
                v.co.z = 0.0
            v[rest_l] = v.co.copy()
        bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True

    def _hair(self):
        s = self.s; h = self.h; J = h.joints
        hc = self.headc
        if s.get("hair"):
            col, kind = s["hair"]
            mat = hair_mat(self.name + "_hair", col, s.get("grey", 0.0))
            brow = J["joint-l-eye"].z + 0.03
            ear = J["joint-l-eye"].z - 0.025
            front_y = J["joint-l-eye"].y

            def pred(c, bs):
                if c.z > brow:
                    return True
                if kind in ("long", "medium") and c.y > front_y + 0.04 and c.z > ear - (0.12 if kind == "long" else 0.03):
                    return True
                return c.z > ear and c.y > front_y + 0.06
            off = {"short": 0.006, "medium": 0.012, "long": 0.014, "bald": 0.0}[kind]
            if kind != "bald":
                ob = self.garment("hair", self.face_in({"head", "neck_01"}, -9, 9, pred, need=0.6), off, mat, thick=0.004,
                                  wrinkle=0.01 if s.get("zombie") else 0.005, tear=s.get("hairloss", 0.0))
        if s.get("beard"):
            mat = hair_mat(self.name + "_beard", s["beard"], s.get("grey", 0.0))
            mouth = J["joint-mouth"]

            def pb(c, bs):
                return c.y < hc.y - 0.01 and c.z < mouth.z + 0.035 and c.z > mouth.z - 0.075 and (c - mouth).length > 0.022
            self.garment("beard", self.face_in({"head", "neck_01"}, -9, 9, pb, need=0.6), 0.005, mat, thick=0.003, wrinkle=0.004)

    def bone_obj(self, ob, bone, local=Matrix()):
        """Nesneyi kemiğe bağla: local = kemiğin dinlenme uzayında dönüşüm (iskelet uzayından)."""
        arm = self.h.arm
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bone
        bpy.context.view_layer.update()
        ob.matrix_world = arm.matrix_world @ local
        self.objs.append(ob)

    def _gear(self):
        s = self.s; h = self.h; J = h.joints
        if s.get("helmet"):
            hc = self.headc
            mat = plain_mat(self.name + "_helm", s["helmet"], 0.75, nz=0.45, scale=18, bumpv=0.25)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.135)
            ob = bpy.context.object; ob.name = self.name + "_helmet"
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context="VERTS")
            bmesh.ops.scale(bm, vec=(1.0, 1.08, 0.82), verts=bm.verts)
            bm.to_mesh(ob.data); bm.free()
            ob.data.materials.append(mat)
            for p in ob.data.polygons:
                p.use_smooth = True
            so = ob.modifiers.new("th", "SOLIDIFY"); so.thickness = 0.008
            top = J["joint-head-2"]
            self.bone_obj(ob, "head", Matrix.Translation(Vector((0, hc.y + 0.012, top.z - 0.085))))
            sc.collection.objects.unlink(ob) if ob.name in sc.collection.objects and False else None
        if s.get("backpack"):
            mat = cloth_mat(self.name + "_pack", "hessian_230", s["backpack"], 0.25, dirt=0.4, wear=0.3)
            sp = J["joint-spine-1"] if "joint-spine-1" in J else J["joint-neck"]
            for (dims, off) in (((0.3, 0.17, 0.38), (0, 0.17, -0.16)), ((0.26, 0.14, 0.1), (0, 0.17, 0.06)),
                                ((0.34, 0.11, 0.11), (0, 0.15, -0.4))):
                bpy.ops.mesh.primitive_cube_add(size=1)
                ob = bpy.context.object; ob.scale = dims
                bpy.ops.object.transform_apply(scale=True)
                bv = ob.modifiers.new("bv", "BEVEL"); bv.width = 0.03; bv.segments = 3
                ob.data.materials.append(mat)
                for p in ob.data.polygons:
                    p.use_smooth = True
                base = J["joint-neck"]
                self.bone_obj(ob, "spine_03", Matrix.Translation(Vector((0, base.y, base.z)) + Vector(off)))
        if s.get("pouches"):
            mat = cloth_mat(self.name + "_pouch", s["vest"][0] if s.get("vest") else "hessian_230",
                            (s["vest"][1] if s.get("vest") else (0.2, 0.2, 0.15)), 0.25, dirt=0.4)
            base = J["joint-neck"]
            for xo in (-0.1, 0.0, 0.1):
                bpy.ops.mesh.primitive_cube_add(size=1)
                ob = bpy.context.object; ob.scale = (0.075, 0.05, 0.11)
                bpy.ops.object.transform_apply(scale=True)
                bv = ob.modifiers.new("bv", "BEVEL"); bv.width = 0.012; bv.segments = 2
                ob.data.materials.append(mat)
                self.bone_obj(ob, "spine_03", Matrix.Translation(Vector((xo, base.y - 0.16, base.z - 0.3))))
        self.gun = None
        if s.get("gun"):
            self._rifle()

    def _rifle(self):
        """Silah: tür tablosundan parça parça kurulur. Şarjör (ya da elde taşınan fişek), pompa kundağı, sürgü kolu
        ayrı nesnedir; şarjör değiştirme ve atış karelerinde hareket ederler. Namlu ucu ve lazer çıkışı boş nesnedir
        (oyun, namlu alevini her yön/karede tam bu noktadan çıkarır)."""
        h = self.h; J = h.joints
        kind = self.s.get("gun", "rifle")
        if kind is True:
            kind = "rifle"
        self.gkind = kind
        M = {
            "steel": plain_mat("gunsteel", (0.03, 0.03, 0.032), 0.38, 0.85, nz=0.25, scale=60, bumpv=0.05),
            "wood": plain_mat("gunwood", (0.22, 0.1, 0.04), 0.45, nz=0.45, scale=25, bumpv=0.08, coat=0.3),
            "poly": plain_mat("gunpoly", (0.022, 0.022, 0.024), 0.62, 0.0, nz=0.2, scale=80, bumpv=0.04),
            "olive": plain_mat("gunolive", (0.11, 0.12, 0.07), 0.6, 0.2, nz=0.35, scale=40, bumpv=0.06),
            "red": plain_mat("shellred", (0.38, 0.035, 0.025), 0.42, nz=0.15),
            "brass": plain_mat("gunbrass", (0.55, 0.38, 0.12), 0.28, 0.95, nz=0.2),
            "glass": plain_mat("scopeglass", (0.01, 0.02, 0.03), 0.05, 0.5, nz=0.0, bumpv=0),
        }
        D = GUNS[kind]
        root = bpy.data.objects.new(self.name + "_gun", None); sc.collection.objects.link(root)
        self.gun = root
        self.mag = None; self.slide = None; self.bolt = None; self.shell = None
        self.rest = {}
        for part in D["parts"]:
            shape, dims, loc, mk = part[:4]
            opt = part[4] if len(part) > 4 else {}
            rx = math.radians(opt.get("rx", 0.0))
            if shape == "b":
                bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
                ob = bpy.context.object; ob.scale = dims
                bpy.ops.object.transform_apply(scale=True, location=False)
                bv = ob.modifiers.new("bv", "BEVEL"); bv.width = min(dims) * 0.25; bv.segments = 2
                ob.rotation_euler = (rx, 0, 0)
            else:   # c: silindir (r, uzunluk), varsayılan namlu yönünde (Y); ax="x" ya da "z"
                ax = opt.get("ax", "y")
                rot = {"y": (math.pi / 2, 0, 0), "x": (0, math.pi / 2, 0), "z": (0, 0, 0)}[ax]
                bpy.ops.mesh.primitive_cylinder_add(vertices=opt.get("v", 14), radius=dims[0], depth=dims[1], location=loc, rotation=rot)
                ob = bpy.context.object
                if opt.get("rt") is not None:
                    bm = bmesh.new(); bm.from_mesh(ob.data)
                    for v in bm.verts:
                        if v.co.z > 0:
                            v.co.x *= opt["rt"]; v.co.y *= opt["rt"]
                    bm.to_mesh(ob.data); bm.free()
                for pg in ob.data.polygons:
                    pg.use_smooth = True
            ob.data.materials.append(M[mk]); ob.parent = root
            if mk == "wood":
                for pg in ob.data.polygons:
                    pg.use_smooth = True
            tag = opt.get("tag")
            if tag:
                setattr(self, tag, ob)
                self.rest[tag] = ob.matrix_basis.copy()
            if tag == "shell":
                ob.hide_render = True
            self.objs.append(ob)
        if self.s.get("laser"):
            # tüfeğin altındaki lazer modülü: gövde ve kırmızı mercek
            for dims, loc, mk in (((0.026, 0.06, 0.026), (0.0, -0.43, -0.04), "poly"), ((0.012, 0.004, 0.012), (0.0, -0.462, -0.04), "glass")):
                bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
                ob = bpy.context.object; ob.scale = dims
                bpy.ops.object.transform_apply(scale=True, location=False)
                ob.data.materials.append(M[mk]); ob.parent = root; self.objs.append(ob)
        def empty(nm, loc):
            e = bpy.data.objects.new(nm, None); e.parent = root; e.location = loc; sc.collection.objects.link(e)
            return e
        self.muzzle = empty("muzzle", D["muzzle"])
        self.laser_pt = empty("laser", (0.0, -0.466, -0.04))
        self.grip = empty("grip", D["grip"])
        self.fore = empty("fore", D["fore"])
        self.grip_rest = Vector(D["grip"]); self.fore_rest = Vector(D["fore"])
        # şarjör değiştirirken sol elin izlediği serbest hedef
        self.lhand = bpy.data.objects.new("lhand", None); sc.collection.objects.link(self.lhand)
        arm = h.arm
        self.poles = {}
        self.ikc = {}
        for side, tgt in (("r", self.grip), ("l", self.fore)):
            pole = bpy.data.objects.new("pole_" + side, None); sc.collection.objects.link(pole)
            pole.parent = arm
            self.poles[side] = pole
            pb = arm.pose.bones["lowerarm_" + side]
            c = pb.constraints.new("IK"); c.target = tgt; c.chain_count = 2; c.pole_target = pole
            c.pole_angle = math.radians(-90)
            c.use_tail = True
            self.ik = getattr(self, "ik", []) + [c]
            self.ikc[side] = c
        self.objs.append(self.grip)

    def _reset_parts(self):
        for tag in self.rest:
            getattr(self, tag).matrix_basis = self.rest[tag].copy()
        if self.shell is not None:
            self.shell.hide_render = True
        self.grip.location = self.grip_rest; self.fore.location = self.fore_rest
        self.ikc["l"].target = self.fore

    # -- konum: silahı göğüs kemiğine göre yerleştir
    def place_gun(self, mode, t=0.0):
        if self.gun is None:
            return
        h = self.h; J = h.joints
        D = GUNS[self.gkind]
        self._reset_parts()
        bpy.context.view_layer.update()
        pb = h.arm.pose.bones["spine_03"]
        Mb = h.arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()   # dinlenme->pozlu
        sh = J["joint-r-shoulder"]
        butt = D["butt"]
        if mode == "aim":
            kick = D["kick"] * max(0.0, math.cos(2 * math.pi * t)) if t is not None else 0.0
            L = Matrix.Translation(Vector((sh.x + 0.07, sh.y - butt + kick, sh.z + D.get("dz", 0.0)))) @ Euler((math.radians(-1 - 5 * kick / 0.035), 0, 0)).to_matrix().to_4x4()
            self.poles["r"].location = (sh.x - 0.35, sh.y - 0.1, sh.z - 0.5)
            self.poles["l"].location = (-sh.x * 0.3, sh.y - 0.3, sh.z - 0.7)
        elif mode == "reload":
            # silah göğüs önünde, namlu hafif aşağı, şarjör yuvası sola-yukarı dönük
            L = (Matrix.Translation(Vector((sh.x * 0.2, sh.y - butt * 0.45 - 0.06, sh.z - 0.24))) @
                 Euler((math.radians(-32), math.radians(-38), math.radians(-18))).to_matrix().to_4x4())
            self.poles["r"].location = (sh.x - 0.4, sh.y + 0.05, sh.z - 0.6)
            self.poles["l"].location = (-sh.x * 0.6, sh.y + 0.1, sh.z - 0.7)
        else:   # alçak hazır: namlu aşağı-ileri, göğüs önünde çapraz
            L = (Matrix.Translation(Vector((-0.02, sh.y - butt * 0.7, sh.z - 0.3))) @ Euler((math.radians(-25), 0, math.radians(-40))).to_matrix().to_4x4())
            self.poles["r"].location = (sh.x - 0.4, sh.y + 0.1, sh.z - 0.6)
            self.poles["l"].location = (-sh.x + 0.3, sh.y - 0.1, sh.z - 0.6)
        self.gun.matrix_world = Mb @ L
        for p in self.poles.values():
            p.matrix_world = Mb @ Matrix.Translation(Vector(p.location))
        bpy.context.view_layer.update()
        G = self.gun.matrix_world
        Rg = G.to_3x3().normalized().to_4x4()
        if mode == "aim" and t is not None:
            # pompalı: kundak geri-ileri; sürgülü: kol kalkar, geri çekilir
            if self.slide is not None:
                st = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (t - 0.3) / 0.5))))
                self.slide.matrix_basis = Matrix.Translation((0, 0.075 * st, 0)) @ self.rest["slide"]
                self.fore.location = self.fore_rest + Vector((0, 0.075 * st, 0))
            if self.bolt is not None:
                st = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (t - 0.3) / 0.55))))
                piv = Vector(D["bolt_piv"])
                self.bolt.matrix_basis = (Matrix.Translation(piv + Vector((0, 0.06 * st, 0))) @ Matrix.Rotation(math.radians(-70 * min(1.0, st * 2)), 4, "Y")
                                          @ Matrix.Translation(-piv) @ self.rest["bolt"])
                if st > 0.05:
                    self.grip.location = Vector(D["bolt_knob"]) + Vector((0, 0.06 * st, 0.02))
        if mode == "reload":
            ph = t
            well = G @ Vector(D["well"])
            pouch = Mb @ Vector((-sh.x * 0.55, sh.y - 0.12, sh.z - 0.5))
            rack = G @ Vector(D["rack"])
            fore = G @ self.fore_rest
            carry = None
            if ph < 0.15:
                hp = fore.lerp(well, ph / 0.15)
            elif ph < 0.42:
                hp = well.lerp(pouch, (ph - 0.15) / 0.27); carry = "out"
            elif ph < 0.7:
                hp = pouch.lerp(well, (ph - 0.42) / 0.28); carry = "in"
            elif ph < 0.85:
                hp = well.lerp(rack, (ph - 0.7) / 0.15)
            else:
                hp = rack + (G.to_3x3() @ Vector((0, 0.07, 0)))
            self.lhand.matrix_world = Matrix.Translation(hp)
            self.ikc["l"].target = self.lhand
            htag = "shell" if self.shell is not None else ("mag" if self.mag is not None else None)
            held = getattr(self, htag) if htag else None
            if held is not None and carry:
                rest = self.rest[htag]
                off = rest.to_translation() - Vector(D["well"])
                held.hide_render = False
                held.matrix_world = Matrix.Translation(hp) @ Rg @ Matrix.Translation(off) @ rest.to_3x3().to_4x4()
            if self.slide is not None and ph >= 0.85:
                self.slide.matrix_basis = Matrix.Translation((0, 0.075, 0)) @ self.rest["slide"]

    def muzzle_px(self, fpx, world_px):
        """Namlu ucu ve lazer çıkışının kare içindeki konumu, çapa noktasına göre oyun pikseli olarak."""
        bpy.context.view_layer.update()
        out = []
        for e in (self.muzzle, self.laser_pt):
            p = e.matrix_world.to_translation()
            u = p.dot(cam_x) - CAM_C.dot(cam_x); v = p.dot(cam_y) - CAM_C.dot(cam_y)
            ortho = world_px / PX
            px = fpx / 2 + u * fpx / ortho; py = fpx / 2 - v * fpx / ortho
            out.append([round((px - ANCHOR[0] * fpx) / args.ss, 1), round((py - ANCHOR[1] * fpx) / args.ss, 1)])
        return out

    def set_ik(self, on):
        for c in getattr(self, "ik", []):
            c.influence = 1.0 if on else 0.0


# ---------------------------------------------------------------- pozlar


def pose(ch, kind, t):
    if hasattr(ch, "wprops"):
        show_props(ch, kind)
    if ch.s.get("gait") == "crawl":
        ch.h.reset_pose()
        crawl_pose(ch, kind, t)
    else:
        _pose(ch, kind, t)
    side = ch.s.get("maim")
    if side:
        # kopuk kol: önkol ve el dirsekte sıfıra büzülür (çocuk kemikler de), güdük nesnesi dirseği kapatır
        ch.h.arm.pose.bones["lowerarm_" + side].scale = (0.01, 0.01, 0.01)
    if ch.s.get("legless"):
        # patlamada kopmuş bacaklar: baldır ve ayak dizde büzülür, dizde parçalı güdük
        for sd in ("l", "r"):
            ch.h.arm.pose.bones["calf_" + sd].scale = (0.01, 0.01, 0.01)


def crawl_pose(ch, kind, t):
    """Bacaksız sürünen: gövde yüzüstü (çerçeve dönüşü render döngüsünde), göğüs ve baş kalkık, kollar sırayla öne
    uzanıp yere tutunur ve gövdeyi çeker; diz güdükleri sürtünerek gelir."""
    h = ch.h; s = ch.s
    ch.set_ik(False)
    ph = 2 * math.pi * t
    sn, cs = math.sin(ph), math.cos(ph)
    for side, sg in (("l", 1), ("r", -1)):
        for f in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                h.rot("%s_%s_%s" % (f, k, side), x=-35)
    h.rot("thigh_l", x=8, y=8); h.rot("thigh_r", x=8, y=-8)
    if kind == "walk":
        h.rot("spine_01", x=-6); h.rot("spine_02", x=-12, z=sn * 7); h.rot("spine_03", x=-10, z=sn * 4)
        h.rot("neck_01", x=-22); h.rot("head", x=-26, y=sn * 6)
        h.rot("pelvis", z=-sn * 6)
        for side, sg in (("l", 1), ("r", -1)):
            p = ph + (0 if side == "l" else math.pi)
            reach = 0.5 + 0.5 * math.sin(p)          # 1: tam öne uzanmış, 0: çekip göğüs altına almış
            lift = max(0.0, math.cos(p)) * 0.6       # öne giderken el yerden kalkar
            CT = [float(v) for v in os.environ.get("CRAWL_T", "-150,-55,-40,20,5,75,0").split(",")]
            h.rot("upperarm_" + side, x=CT[0] * reach + CT[1] * (1 - reach) - 15 * lift, y=-sg * (CT[2] + CT[3] * (1 - reach)), z=sg * CT[6] * reach)
            h.rot("lowerarm_" + side, x=-(CT[4] + CT[5] * (1 - reach) + 20 * lift))
            h.rot("hand_" + side, x=18 * reach - 10)
            h.rot("thigh_" + side, x=8 + 6 * math.sin(p), y=sg * 8)
    elif kind == "attack":
        # kollarla doğrulur, bir eliyle pençe atar, ağzı açık öne uzanır
        k = math.sin(ph) * 0.5 + 0.5
        h.rot("spine_01", x=-12 - 10 * k); h.rot("spine_02", x=-18 - 8 * k); h.rot("spine_03", x=-10)
        h.rot("neck_01", x=-20); h.rot("head", x=-18 + 10 * k)
        h.rot("upperarm_l", x=-80, y=-30); h.rot("lowerarm_l", x=-70)
        h.rot("upperarm_r", x=-110 - 60 * k, y=20 + 20 * k); h.rot("lowerarm_r", x=-20 - 40 * (1 - k)); h.rot("hand_r", x=30)
        if "jaw" in h.arm.pose.bones:
            h.rot("jaw", x=12 + 12 * k)
    elif kind == "idle":
        br = math.sin(ph)
        h.rot("spine_02", x=-8 - 3 * br); h.rot("spine_03", x=-6)
        h.rot("neck_01", x=-16 - 4 * br); h.rot("head", x=-18, y=10 * cs, z=5 * sn)
        h.rot("upperarm_l", x=-110, y=-24); h.rot("lowerarm_l", x=-50 - 6 * br)
        h.rot("upperarm_r", x=-95, y=24); h.rot("lowerarm_r", x=-62 + 6 * br)
        if "jaw" in h.arm.pose.bones:
            h.rot("jaw", x=8 + 8 * max(0.0, br))
    elif kind == "hit":
        k = math.sin(min(1.0, t * 1.4) * math.pi) if t < 0.72 else 0.35
        h.rot("spine_02", x=-4 + 12 * k, z=10 * k); h.rot("neck_01", x=-10 + 20 * k); h.rot("head", x=-10 + 25 * k, z=-14 * k)
        h.rot("upperarm_l", x=-100 + 30 * k, y=-30 - 20 * k); h.rot("lowerarm_l", x=-40)
        h.rot("upperarm_r", x=-90 + 30 * k, y=30 + 20 * k); h.rot("lowerarm_r", x=-45)
    else:   # die_b / die_f: kollar boşalır, göğüs ve yüz yere iner
        e = t
        h.rot("spine_02", x=-10 * (1 - e)); h.rot("neck_01", x=-18 * (1 - e)); h.rot("head", x=-20 * (1 - e), z=(50 if kind == "die_b" else -40) * e)
        h.rot("upperarm_l", x=-110 * (1 - e) - 20, y=-30 - 40 * e); h.rot("lowerarm_l", x=-50 * (1 - e))
        h.rot("upperarm_r", x=-100 * (1 - e) - 30 * e, y=30 + 50 * e); h.rot("lowerarm_r", x=-55 * (1 - e) - 20 * e)


def add_stump(ch, side, bone_name=None, r=0.047):
    """Dirsekteki (ya da dizdeki) kopuk uç: ıslak kan, yırtık et halkası, ortada beyaz kemik ucu (kemiğin ucuna bağlı)."""
    bone_name = bone_name or ("upperarm_" + side)
    k = r / 0.047
    def sphere(name, r, mat, loc, sc_):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for pl in me.polygons:
            pl.use_smooth = True
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        o.parent = ch.h.arm; o.parent_type = "BONE"; o.parent_bone = bone_name
        o.location = loc; o.scale = sc_
        return o
    flesh, _, b = new_mat("stump_flesh")
    b.inputs["Base Color"].default_value = (0.2, 0.012, 0.01, 1); b.inputs["Roughness"].default_value = 0.22
    b.inputs["Subsurface Weight"].default_value = 0.2
    bone, _, b2 = new_mat("stump_bone")
    b2.inputs["Base Color"].default_value = (0.75, 0.7, 0.6, 1); b2.inputs["Roughness"].default_value = 0.5
    sphere("stump", 0.047 * k, flesh, (0, -0.035 * k, 0), (1.0, 0.75, 1.0))
    sphere("stump_rag", 0.055 * k, flesh, (0, -0.06 * k, 0), (1.05, 0.35, 1.05))
    sphere("stump_bone", 0.014 * k, bone, (0, 0.0, 0), (1, 1.6, 1))


def _pose(ch, kind, t):
    h = ch.h; s = ch.s
    h.reset_pose()
    ze = s.get("zombie", 0.0)
    ph = 2 * math.pi * t
    sn, cs = math.sin(ph), math.cos(ph)
    style = s.get("gait", "walk")
    # kollar dinlenmede zaten aşağıda (arms_down); hafif içe
    h.rot("upperarm_l", y=-4); h.rot("upperarm_r", y=4)
    h.rot("lowerarm_l", x=10); h.rot("lowerarm_r", x=10)
    for side, sg in (("l", 1), ("r", -1)):
        for f in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                h.rot("%s_%s_%s" % (f, k, side), x=-(14 if not ze else 25))
    if kind == "dead":
        dead_pose(ch)
        return
    if kind in ("die_b", "die_f"):
        die_pose(ch, kind, t)
        return
    if ze:
        zombie_pose(ch, kind, t)
        return
    armed = ch.gun is not None and kind != "rescue"
    if kind in WORK_KINDS:
        work_pose(ch, kind, t)
        return
    if kind in ("walk", "run", "rescue"):
        run = kind in ("run", "rescue")
        amp = 40 if run else 26
        lean = 12 if run else 3
        h.rot("spine_01", x=lean * 0.4); h.rot("spine_02", x=lean * 0.6)
        h.rot("spine_02", z=sn * (6 if not armed else 3))
        h.rot("pelvis", z=-sn * 5)
        h.move("pelvis", dz=-0.025 * abs(cs) - (0.05 if run else 0.0), dy=0)
        legs(h, ph, amp, run)
        if not armed:
            for side, sg in (("l", 1), ("r", -1)):
                p = ph + (0 if side == "l" else math.pi)
                h.rot("upperarm_" + side, x=math.sin(p) * amp * 0.85)
                h.rot("lowerarm_" + side, x=-(20 + (55 if run else 10) + max(0, -math.sin(p)) * 25))
        h.rot("head", x=lean * 0.5)
        ch.set_ik(armed)
        ch.place_gun("low")
    elif kind == "shoot":
        # diz çökmüş nişan: sağ diz yerde, sol ayak önde; gövde öne eğik, yanak kundağa
        kneel(h)
        h.rot("spine_01", x=8); h.rot("spine_02", x=6, z=-10)
        h.rot("neck_01", x=4, z=5); h.rot("head", x=6, z=6)
        kick = max(0.0, math.cos(ph))
        h.rot("spine_03", x=-kick * 2.5)
        ch.set_ik(True)
        ch.place_gun("aim", t)
    elif kind == "reload":
        # çömelmiş şarjör değiştirme: gövde öne, baş silaha eğik
        kneel(h, 0.92)
        h.rot("spine_01", x=12); h.rot("spine_02", x=8, z=-4)
        h.rot("neck_01", x=14); h.rot("head", x=16, z=-6)
        ch.set_ik(True)
        ch.place_gun("reload", t)
    elif kind == "idle":
        if armed:
            # siperde çömelmiş bekleyiş, silah alçak hazırda
            kneel(h, 0.95)
            h.rot("spine_01", x=10); h.rot("spine_02", x=4)
            h.rot("head", x=4)
        else:
            h.rot("thigh_l", y=3); h.rot("thigh_r", y=-3)
            h.rot("spine_02", x=2)
        ch.set_ik(armed)
        ch.place_gun("low")


WORK_KINDS = ("carry", "hammer", "weld", "wrench", "talk", "sit")
# iş sayfası düzeni: (tür, kare sayısı)
WORK_LAYOUT = [("walk", 8), ("carry", 8), ("hammer", 6), ("weld", 2), ("wrench", 4), ("talk", 4), ("sit", 2), ("idle", 1)]


def work_props(ch):
    """Cephe arkası işçileri için el aletleri ve taşınan/oturulan sandık (kemiğe bağlı)."""
    h = ch.h; J = h.joints; arm = h.arm
    steel = plain_mat(ch.name + "_tool", (0.05, 0.05, 0.055), 0.35, 0.9, nz=0.3, scale=60, bumpv=0.06)
    rust = plain_mat(ch.name + "_rust", (0.24, 0.11, 0.05), 0.8, 0.3, nz=0.6, scale=30, bumpv=0.2)
    wood = plain_mat(ch.name + "_wood", (0.3, 0.18, 0.08), 0.6, nz=0.5, scale=20, bumpv=0.15)
    crate_m = cloth_mat(ch.name + "_crate", "rough_wood" if os.path.isdir(os.path.join(TEX, "rough_wood")) else "hessian_230",
                        (0.42, 0.32, 0.2), 0.3, dirt=0.5, wear=0.4)
    pb = arm.pose.bones["hand_r"]
    Mr = arm.matrix_world @ pb.bone.matrix_local
    by = (Mr.to_3x3() @ Vector((0, 1, 0))).normalized()
    hc = Mr.to_translation() + by * 0.085
    fwd = by.cross(Vector((1, 0, 0)))
    if fwd.length < 0.1:
        fwd = Vector((0, -1, 0))
    fwd.normalize()
    if fwd.y > 0:
        fwd = -fwd

    def mk(kind, dims, loc, mat, rot_to=None):
        if kind == "box":
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            ob = bpy.context.object; ob.scale = dims
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=dims[0], depth=dims[1], location=loc)
            ob = bpy.context.object
        if rot_to is not None:
            ob.rotation_euler = rot_to.to_track_quat("Z", "Y").to_euler()
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        ob.data.materials.append(mat)
        for p_ in ob.data.polygons:
            p_.use_smooth = kind != "box"
        return ob

    def attach(ob, bone):
        wm = ob.matrix_world.copy()
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bone
        bpy.context.view_layer.update()
        ob.matrix_world = wm
        ch.objs.append(ob)
        return ob

    P = {}
    # çekiç: sap avuçtan öne, baş uçta
    hm = mk("cyl", (0.014, 0.36), hc + fwd * 0.13, wood, fwd)
    hh = mk("box", (0.05, 0.05, 0.13), hc + fwd * 0.3, steel)
    hh.rotation_euler = (0, 0, 0)
    P["hammer"] = [attach(hm, "hand_r"), attach(hh, "hand_r")]
    # kaynak hamlacı: kısa gövde ve bakır uç, hortum ağırlığı
    tb = mk("cyl", (0.016, 0.22), hc + fwd * 0.08, steel, fwd)
    tn = mk("cyl", (0.007, 0.08), hc + fwd * 0.22 + Vector((0, 0, -0.02)), plain_mat(ch.name + "_cu", (0.5, 0.25, 0.1), 0.3, 0.9), fwd)
    P["weld"] = [attach(tb, "hand_r"), attach(tn, "hand_r")]
    # İngiliz anahtarı
    wr = mk("box", (0.025, 0.012, 0.3), hc + fwd * 0.12, steel, fwd)
    wj = mk("box", (0.06, 0.016, 0.05), hc + fwd * 0.27, steel)
    P["wrench"] = [attach(wr, "hand_r"), attach(wj, "hand_r")]
    # taşınan sandık: göğüs önünde, iki kolun arasında
    sp = J["joint-spine-1"] if "joint-spine-1" in J else J["joint-neck"]
    cr = mk("box", (0.36, 0.28, 0.28), Vector((0, sp.y - 0.27, J["joint-pelvis"].z + 0.12)), crate_m)
    bv = cr.modifiers.new("bv", "BEVEL"); bv.width = 0.01; bv.segments = 2
    P["carry"] = [attach(cr, "spine_02")]
    # oturulan sandık / bidon: leğenin altında
    pz = J["joint-pelvis"]
    st = mk("box", (0.46, 0.42, 0.42), Vector((0, pz.y + 0.06, pz.z - 0.32)), crate_m)
    P["sit"] = [attach(st, "pelvis")]
    ch.wprops = P


def show_props(ch, kind):
    for k, obs in getattr(ch, "wprops", {}).items():
        for ob in obs:
            ob.hide_render = k != kind


def work_pose(ch, kind, t):
    h = ch.h
    ph = 2 * math.pi * t
    sn = math.sin(ph)
    show_props(ch, kind)
    if kind == "carry":
        # sandık karın önünde, kollar iki yandan sarar; gövde yük yüzünden hafif geride
        h.rot("spine_01", x=-5); h.rot("spine_02", x=-3)
        h.move("pelvis", dz=-0.02 * abs(math.cos(ph)))
        legs(h, ph, 20, False)
        for side, sg in (("l", 1), ("r", -1)):
            h.rot("upperarm_" + side, x=-14, z=sg * 10)
            h.rot("lowerarm_" + side, x=-22)
        h.rot("head", x=-3)
    elif kind == "hammer":
        # kaldır (0-0.6) -> hızla indir (0.6-0.8) -> darbe ve geri sekme
        if t < 0.6:
            k = t / 0.6
        elif t < 0.8:
            k = 1.0 - (t - 0.6) / 0.2
        else:
            k = 0.06 * (1.0 - (t - 0.8) / 0.2)
        k = k * k * (3 - 2 * k)
        h.rot("thigh_l", x=-14, y=6); h.rot("calf_l", x=12)
        h.rot("thigh_r", x=10, y=-6); h.rot("calf_r", x=6)
        h.move("pelvis", dz=-0.04)
        h.rot("spine_01", x=18 - 10 * k); h.rot("spine_02", x=10 - 8 * k, z=-8 * k)
        h.rot("upperarm_r", x=-12 - 112 * k)
        h.rot("lowerarm_r", x=-8 - 52 * k)
        h.rot("hand_r", x=10 - 40 * k)
        h.rot("upperarm_l", x=-12, z=8); h.rot("lowerarm_l", x=-25)
        h.rot("head", x=20 - 6 * k)
    elif kind == "weld":
        kneel(h, 0.95)
        h.rot("spine_01", x=24); h.rot("spine_02", x=14)
        h.rot("upperarm_r", x=-22 - 3 * sn); h.rot("lowerarm_r", x=-12); h.rot("hand_r", x=-10)
        h.rot("upperarm_l", x=-18, z=8); h.rot("lowerarm_l", x=-20)
        h.rot("neck_01", x=14); h.rot("head", x=18, z=3 * sn)
    elif kind == "wrench":
        h.rot("thigh_l", x=-14, y=8); h.rot("calf_l", x=14)
        h.rot("thigh_r", x=8, y=-8); h.rot("calf_r", x=10)
        h.move("pelvis", dz=-0.05)
        h.rot("spine_01", x=28); h.rot("spine_02", x=16)
        h.rot("upperarm_r", x=-30); h.rot("lowerarm_r", x=-12 - 26 * (0.5 + 0.5 * sn))
        h.rot("hand_r", z=20 * sn)
        h.rot("upperarm_l", x=-26, z=6); h.rot("lowerarm_l", x=-20)
        h.rot("head", x=8)
    elif kind == "talk":
        h.rot("thigh_l", y=5); h.rot("thigh_r", y=-4, x=4)
        h.rot("pelvis", z=4)
        h.rot("spine_02", x=2, z=4 * sn)
        h.rot("upperarm_r", x=-8 - 8 * sn); h.rot("lowerarm_r", x=-30 - 22 * (0.5 + 0.5 * sn)); h.rot("hand_r", y=25 * sn)
        h.rot("upperarm_l", x=6, z=-14); h.rot("lowerarm_l", x=-35)
        h.rot("head", x=-2 + 4 * math.cos(ph), z=7 * sn)
    elif kind == "sit":
        h.move("pelvis", dz=-0.47, dy=0.06)
        h.rot("thigh_l", x=-86, y=8); h.rot("calf_l", x=82)
        h.rot("thigh_r", x=-84, y=-10); h.rot("calf_r", x=78)
        h.rot("spine_01", x=16); h.rot("spine_02", x=10)
        for side, sg in (("l", 1), ("r", -1)):
            h.rot("upperarm_" + side, x=-12, z=sg * 6); h.rot("lowerarm_" + side, x=-10)
        h.rot("head", x=4, z=(-14 if t < 0.5 else 18))


def kneel(h, k=1.0):
    """Sağ diz yerde, sol ayak önde yere basan nişancı çömelmesi."""
    h.rot("thigh_l", x=-82 * k, y=6); h.rot("calf_l", x=88 * k); h.rot("foot_l", x=-4)
    h.rot("thigh_r", x=8, y=-6); h.rot("calf_r", x=98 * k); h.rot("foot_r", x=-38)
    h.move("pelvis", dz=-0.47 * k, dy=0.04)


def legs(h, ph, amp, run, limp=0.0, drag=0.0):
    for side in ("l", "r"):
        p = ph + (0 if side == "l" else math.pi)
        a = amp * (1 - limp if side == "r" else 1.0)
        sw = math.sin(p)
        h.rot("thigh_" + side, x=-sw * a)
        bend = max(0.0, -math.cos(p)) * a * (1.9 if run else 1.5) + (8 if run else 3)
        h.rot("calf_" + side, x=bend)
        h.rot("foot_" + side, x=-bend * 0.35 + sw * a * 0.25 + (drag * 25 if side == "r" else 0))


def zombie_pose(ch, kind, t):
    h = ch.h; s = ch.s
    ph = 2 * math.pi * t
    sn, cs = math.sin(ph), math.cos(ph)
    gait = s.get("gait", "shamble")
    tilt = s.get("tilt", 14)
    ch.set_ik(False)
    if kind in ("walk", "run"):
        if gait == "run":
            amp = 46
            h.rot("spine_01", x=14); h.rot("spine_02", x=12); h.rot("spine_03", x=6)
            h.rot("spine_02", z=sn * 10)
            h.move("pelvis", dz=-0.06 - 0.035 * abs(cs))
            legs(h, ph, amp, True)
            for side, sg in (("l", 1), ("r", -1)):
                p = ph + (0 if side == "l" else math.pi)
                h.rot("upperarm_" + side, x=math.sin(p) * 55 - 15, y=-sg * 10)
                h.rot("lowerarm_" + side, x=-(50 + max(0, -math.sin(p)) * 30))
            h.rot("neck_01", x=10); h.rot("head", x=-6, y=tilt * 0.5 * sn)
        elif gait == "stomp":   # iri: ağır, geniş, sallanan
            amp = 20
            h.rot("spine_01", x=8); h.rot("spine_02", x=10)
            h.rot("pelvis", y=sn * 6); h.rot("spine_02", y=-sn * 8, z=sn * 6)
            h.move("pelvis", dz=-0.05 - 0.03 * abs(cs), dx=sn * 0.04)
            for side in ("l", "r"):
                h.rot("thigh_" + side, y=(8 if side == "l" else -8))
            legs(h, ph, amp, False)
            for side, sg in (("l", 1), ("r", -1)):
                p = ph + (math.pi if side == "l" else 0)
                h.rot("upperarm_" + side, x=math.sin(p) * 14 - 10, y=-sg * 14)
                h.rot("lowerarm_" + side, x=-30 - 10 * math.sin(p))
            h.rot("neck_01", x=14); h.rot("head", x=10, y=sn * 6)
        else:   # topallayan, kolu uzanan yürüyüş
            amp = 21
            limp = s.get("limp", 0.45)
            h.rot("spine_01", x=4); h.rot("spine_02", x=7, y=tilt * 0.4); h.rot("spine_03", x=2)
            h.rot("pelvis", y=sn * 5 * (1 + limp))
            h.move("pelvis", dz=-0.035 - 0.03 * max(0.0, sn) * limp)
            legs(h, ph, amp, False, limp=limp, drag=limp)
            reach = s.get("reach", "one")
            for side, sg in (("l", 1), ("r", -1)):
                p = ph + (math.pi if side == "l" else 0)
                if reach == "both" or (reach == "one" and side == "r"):
                    h.rot("upperarm_" + side, x=-62 + math.sin(p) * 8, y=-sg * 30)
                    h.rot("lowerarm_" + side, x=-12 + math.sin(p) * 6)
                    h.rot("hand_" + side, x=20)
                else:
                    h.rot("upperarm_" + side, x=math.sin(p) * 9, y=sg * 4)
                    h.rot("lowerarm_" + side, x=-12)
            h.rot("neck_01", x=6, y=tilt * 0.5); h.rot("head", x=12, y=tilt, z=sn * 4)
            h.rot("jaw", x=12) if "jaw" in h.arm.pose.bones else None
    elif kind == "attack":
        # ileri atılış, iki kolla kavrayış ve ısırık
        lunge = math.sin(ph) * 0.5 + 0.5
        h.rot("spine_01", x=10 + 14 * lunge); h.rot("spine_02", x=10 + 10 * lunge); h.rot("spine_03", x=6)
        h.rot("thigh_l", x=-26 * lunge - 6); h.rot("calf_l", x=20 + 10 * lunge)
        h.rot("thigh_r", x=16); h.rot("calf_r", x=12); h.rot("foot_r", x=-10)
        h.move("pelvis", dz=-0.06 * lunge - 0.02)
        for side, sg in (("l", 1), ("r", -1)):
            off = 0 if side == "l" else math.pi * 0.5
            sw = math.sin(ph + off)
            h.rot("upperarm_" + side, x=-70 - 30 * sw, y=-sg * 20)
            h.rot("lowerarm_" + side, x=-20 - 25 * max(0, sw))
            h.rot("hand_" + side, x=25)
        h.rot("neck_01", x=18 * lunge); h.rot("head", x=-8, y=s.get("tilt", 10) * 0.4)
    elif kind == "idle":
        # ayakta sallanma: gövde nefesle iner kalkar, baş yana düşer, kollar sarkar
        br = math.sin(ph)
        h.rot("spine_02", x=12 + 3 * br, y=s.get("tilt", 10) * 0.5 + 4 * cs); h.rot("spine_03", x=3 + 2 * br)
        h.rot("neck_01", x=6 + 3 * br); h.rot("head", x=18 - 4 * br, y=s.get("tilt", 10) + 6 * cs, z=4 * sn)
        h.move("pelvis", dz=-0.03 - 0.008 * br, dx=0.015 * cs)
        h.rot("thigh_l", x=-6); h.rot("calf_l", x=10); h.rot("calf_r", x=6)
        h.rot("upperarm_r", x=-10 + 4 * cs, y=4); h.rot("lowerarm_r", x=-20 - 5 * br)
        h.rot("upperarm_l", x=4 - 4 * cs, y=-4); h.rot("lowerarm_l", x=-14)
        if "jaw" in h.arm.pose.bones:
            h.rot("jaw", x=10 + 8 * max(0.0, br))
    elif kind == "hit":
        # isabet: gövde geri savrulur, baş arkaya kopar, kollar açılır; sonra toparlanır
        k = math.sin(min(1.0, t * 1.4) * math.pi) if t < 0.72 else 0.35
        sg = 1 if s.get("seed", 0) % 2 else -1
        h.rot("spine_01", x=-10 * k + 4); h.rot("spine_02", x=-16 * k + 6, y=sg * 14 * k); h.rot("spine_03", x=-8 * k)
        h.rot("neck_01", x=-14 * k); h.rot("head", x=-22 * k, y=sg * 10 * k, z=-sg * 12 * k)
        h.move("pelvis", dz=-0.03 - 0.04 * k, dy=0.05 * k)
        h.rot("thigh_l", x=14 * k); h.rot("calf_l", x=18 * k + 4); h.rot("thigh_r", x=-18 * k); h.rot("calf_r", x=26 * k)
        h.rot("foot_r", x=-10 * k)
        for side, sgn in (("l", 1), ("r", -1)):
            h.rot("upperarm_" + side, x=-30 * k, y=-sgn * (10 + 40 * k)); h.rot("lowerarm_" + side, x=-20 - 20 * k)
            h.rot("hand_" + side, x=-20 * k)


def die_pose(ch, kind, t):
    """Yığılma: dizler boşalır, gövde düşüş yönüne bükülür; son kare dead_pose (cesedin kendisi)."""
    h = ch.h; s = ch.s
    ch.set_ik(False)
    if t >= 0.999:
        dead_pose(ch, kind == "die_b")
        return
    e = t
    sg = 1 if s.get("seed", 0) % 2 else -1
    if kind == "die_f":
        # öne: dizler bükülür, gövde öne katlanır, kollar düşüşü karşılamak için öne uzanır
        h.rot("spine_01", x=18 * e); h.rot("spine_02", x=22 * e); h.rot("spine_03", x=10 * e)
        h.rot("thigh_l", x=-40 * e); h.rot("calf_l", x=70 * e); h.rot("thigh_r", x=-25 * e); h.rot("calf_r", x=60 * e)
        h.rot("foot_l", x=20 * e); h.rot("foot_r", x=25 * e)
        h.move("pelvis", dz=-0.25 * e)
        for side, sgn in (("l", 1), ("r", -1)):
            h.rot("upperarm_" + side, x=-50 * e - 10, y=-sgn * 18); h.rot("lowerarm_" + side, x=-25 * e)
        h.rot("head", x=-10 * e, y=sg * 15 * e)
    else:
        # geriye: diz kırılır, gövde geri yay çizer, kollar savrulur, baş geri düşer
        h.rot("spine_01", x=-14 * e); h.rot("spine_02", x=-18 * e, y=sg * 10 * e); h.rot("spine_03", x=-8 * e)
        h.rot("thigh_l", x=-30 * e); h.rot("calf_l", x=55 * e); h.rot("thigh_r", x=10 * e); h.rot("calf_r", x=30 * e)
        h.move("pelvis", dz=-0.18 * e)
        for side, sgn in (("l", 1), ("r", -1)):
            h.rot("upperarm_" + side, x=-40 * e - (40 * e if side == "r" else 0), y=-sgn * (20 + 50 * e)); h.rot("lowerarm_" + side, x=-30 * e)
        h.rot("neck_01", x=-15 * e); h.rot("head", x=-25 * e, z=sg * 18 * e)


def dead_pose(ch, back=False):
    h = ch.h
    ch.set_ik(False)
    h.rot("upperarm_l", y=-60, x=-30); h.rot("lowerarm_l", x=-40)
    h.rot("upperarm_r", y=30, x=-150); h.rot("lowerarm_r", x=-20)
    h.rot("thigh_l", x=-6, y=10); h.rot("calf_l", x=30)
    h.rot("thigh_r", x=4, y=-6); h.rot("calf_r", x=5); h.rot("foot_r", x=40); h.rot("foot_l", x=40)
    h.rot("head", z=70, x=-10)
    if back:
        h.rot("upperarm_l", y=-75, x=-10); h.rot("upperarm_r", y=75, x=-20); h.rot("lowerarm_r", x=-35)
        h.rot("thigh_l", x=-15, y=14); h.rot("calf_l", x=45); h.rot("head", z=-45, x=15)
    if ch.gun is not None:
        ch.gun.matrix_world = Matrix.Translation((0.35, -0.5, 1.6)) @ Euler((0, math.radians(90), math.radians(30))).to_matrix().to_4x4()


# ---------------------------------------------------------------- karakter tanımları

SK_LIGHT, SK_MED, SK_OLIVE, SK_DARK = (0.68, 0.48, 0.37), (0.6, 0.41, 0.3), (0.52, 0.36, 0.25), (0.36, 0.23, 0.16)
ZSK_GREY, ZSK_GREEN, ZSK_YELL, ZSK_BLUE = (0.46, 0.45, 0.4), (0.42, 0.45, 0.36), (0.5, 0.47, 0.36), (0.4, 0.42, 0.44)

SPECS = {
    "hero": {"gender": 1, "muscle": 0.7, "weight": 0.5, "height": 0.6, "skin": SK_OLIVE,
             "shirt": ("rough_linen", (0.2, 0.22, 0.13)), "pants": ("ribbed_corduroy", (0.17, 0.17, 0.11)), "boots": (0.12, 0.08, 0.05),
             "belt": True, "gloves": (0.06, 0.055, 0.05), "vest": ("caban", (0.11, 0.12, 0.08)), "pouches": True,
             "helmet": (0.16, 0.18, 0.11), "backpack": (0.18, 0.17, 0.11), "beard": (0.05, 0.04, 0.03), "hair": ((0.05, 0.04, 0.03), "short"),
             "gun": "rifle", "sleeve": "roll"},
    "survivor1": {"gender": 1, "muscle": 0.6, "weight": 0.45, "skin": SK_MED, "shirt": ("denim_fabric_04", (0.18, 0.23, 0.33)),
                  "pants": ("cotton_jersey", (0.13, 0.13, 0.14)), "boots": (0.08, 0.06, 0.04), "belt": True,
                  "vest": ("caban", (0.2, 0.18, 0.12)), "hair": ((0.07, 0.05, 0.035), "medium"), "beard": (0.07, 0.05, 0.035), "gun": "rifle"},
    "survivor2": {"gender": 1, "muscle": 0.55, "weight": 0.6, "age": 0.62, "skin": SK_LIGHT, "shirt": ("poly_wool_herringbone", (0.35, 0.2, 0.14)),
                  "pants": ("denim_fabric", (0.2, 0.2, 0.22)), "boots": (0.1, 0.07, 0.05), "belt": True, "grey": 0.5,
                  "hair": ((0.15, 0.12, 0.1), "short"), "beard": (0.2, 0.18, 0.16), "gun": "rifle", "sleeve": "roll"},
    "survivor3": {"gender": 0, "muscle": 0.55, "weight": 0.4, "skin": SK_LIGHT, "shirt": ("knitted_fleece", (0.3, 0.32, 0.28)),
                  "pants": ("stretch_poplin", (0.15, 0.16, 0.2)), "boots": (0.07, 0.05, 0.04), "belt": True,
                  "hair": ((0.3, 0.18, 0.08), "long"), "gun": "rifle", "backpack": (0.32, 0.13, 0.1)},
    "civilian": {"gender": 1, "muscle": 0.4, "weight": 0.55, "age": 0.55, "skin": SK_MED, "shirt": ("jersey_melange", (0.55, 0.5, 0.42)),
                 "pants": ("denim_fabric", (0.17, 0.22, 0.32)), "boots": (0.25, 0.22, 0.2), "boot_top": 0.12, "sleeve": "short",
                 "hair": ((0.1, 0.07, 0.05), "short"), "backpack": (0.15, 0.2, 0.3)},
    # --- zombiler
    "walker": {"zombie": 1.0, "gender": 1, "muscle": 0.4, "weight": 0.4, "skin": ZSK_GREY, "shirt": ("stretch_poplin", (0.42, 0.5, 0.6)),
               "pants": ("denim_fabric", (0.14, 0.16, 0.21)), "boots": (0.07, 0.06, 0.05), "boot_top": 0.15, "sleeve": "short",
               "hair": ((0.07, 0.06, 0.05), "medium"), "hairloss": 0.15, "tear": 0.35, "cloth_blood": 1.0, "splats": 6,
               "wounds": 4, "neckbite": True, "blood": 0.5, "reach": "one", "limp": 0.5, "tilt": 16, "seed": 11},
    "walker2": {"zombie": 1.0, "gender": 0, "muscle": 0.35, "weight": 0.45, "skin": ZSK_YELL, "shirt": ("crepe" if False else "rough_linen", (0.45, 0.38, 0.3)),
                "pants": ("stretch_poplin", (0.2, 0.18, 0.16)), "boots": (0.1, 0.06, 0.05), "boot_top": 0.1,
                "hair": ((0.25, 0.2, 0.15), "long"), "hairloss": 0.2, "tear": 0.4, "cloth_blood": 1.2, "splats": 5, "coat": True,
                "wounds": 5, "blood": 0.6, "reach": "both", "limp": 0.3, "tilt": -12, "seed": 23},
    "walker3": {"zombie": 1.0, "gender": 1, "muscle": 0.5, "weight": 0.8, "age": 0.7, "skin": ZSK_GREEN, "shirt": ("caban", (0.13, 0.13, 0.14)),
                "pants": ("poly_wool_herringbone", (0.16, 0.15, 0.15)), "boots": (0.04, 0.035, 0.03), "boot_top": 0.12, "coat": True,
                "hair": ((0.4, 0.38, 0.36), "short"), "grey": 0.8, "hairloss": 0.3, "tear": 0.3, "cloth_blood": 0.8, "splats": 4,
                "wounds": 3, "blood": 0.4, "reach": "none", "limp": 0.65, "tilt": 22, "seed": 37, "extra": [("stomach/stomach-pregnant-incr.target.gz", 0.5)]},
    "walker4": {"zombie": 1.0, "gender": 1, "muscle": 0.65, "weight": 0.45, "skin": ZSK_BLUE, "shirt": ("rough_linen", (0.24, 0.26, 0.16)),
                "pants": ("ribbed_corduroy", (0.2, 0.21, 0.14)), "boots": (0.1, 0.08, 0.05), "belt": True, "sleeve": "roll",
                "helmet": (0.17, 0.19, 0.12), "vest": ("caban", (0.13, 0.14, 0.09)), "tear": 0.3, "cloth_blood": 1.0, "splats": 6,
                "wounds": 5, "neckbite": True, "blood": 0.7, "reach": "one", "limp": 0.35, "tilt": 10, "seed": 51},
    "runner": {"zombie": 1.0, "gender": 1, "muscle": 0.55, "weight": 0.2, "height": 0.45, "skin": ZSK_GREY, "shirt": ("jersey_melange", (0.45, 0.1, 0.08)),
               "pants": ("cotton_jersey", (0.1, 0.1, 0.12)), "boots": (0.3, 0.3, 0.32), "boot_top": 0.1, "sleeve": "short", "shorts": False,
               "hair": ((0.05, 0.04, 0.035), "short"), "tear": 0.4, "cloth_blood": 1.2, "splats": 8,
               "wounds": 4, "blood": 0.8, "gait": "run", "tilt": 8, "seed": 61},
    "brute": {"zombie": 1.0, "gender": 1, "muscle": 1.0, "weight": 1.0, "height": 1.0, "skin": ZSK_GREEN, "shirt": ("cotton_jersey", (0.3, 0.3, 0.28)),
              "pants": ("denim_fabric_04", (0.14, 0.15, 0.18)), "boots": (0.06, 0.05, 0.04), "belt": True, "sleeve": "none",
              "tear": 0.55, "cloth_blood": 1.4, "splats": 8, "wounds": 7, "blood": 0.9, "gait": "stomp", "tilt": 6, "seed": 71,
              "extra": [("stomach/stomach-pregnant-incr.target.gz", 0.7), ("torso/torso-scale-horiz-incr.target.gz", 0.6)], "scale": 1.18},
    "boss": {"zombie": 1.0, "gender": 1, "muscle": 1.0, "weight": 0.9, "height": 1.0, "skin": (0.38, 0.3, 0.27), "rot": 0.8,
             "pants": ("hessian_230", (0.16, 0.13, 0.1)), "tear": 0.6, "cloth_blood": 1.5, "splats": 10, "wounds": 14, "blood": 1.3,
             "gait": "stomp", "tilt": 4, "seed": 83, "neckbite": True,
             "extra": [("torso/torso-scale-horiz-incr.target.gz", 1.0), ("torso/torso-vshape-incr.target.gz", 1.0),
                       ("stomach/stomach-pregnant-incr.target.gz", 0.4)], "scale": 1.75},
}
# --- yeni türler
SPECS["runner2"] = {"zombie": 1.0, "gender": 0, "muscle": 0.4, "weight": 0.25, "height": 0.42, "skin": ZSK_YELL,
                    "shirt": ("knitted_fleece", (0.42, 0.36, 0.44)), "pants": ("denim_fabric", (0.15, 0.18, 0.26)), "boots": (0.36, 0.34, 0.34),
                    "boot_top": 0.1, "sleeve": "short", "hair": ((0.08, 0.05, 0.04), "long"), "hairloss": 0.25, "tear": 0.45,
                    "cloth_blood": 1.2, "splats": 7, "wounds": 4, "blood": 0.8, "gait": "run", "tilt": -8, "seed": 101}
SPECS["soldier"] = {"zombie": 1.0, "gender": 1, "muscle": 0.75, "weight": 0.5, "height": 0.6, "skin": ZSK_GREY,
                    "shirt": ("rough_linen", (0.19, 0.22, 0.14)), "pants": ("ribbed_corduroy", (0.17, 0.19, 0.12)), "boots": (0.05, 0.045, 0.04),
                    "boot_top": 0.32, "belt": True, "gloves": (0.05, 0.05, 0.045), "vest": ("caban", (0.09, 0.1, 0.07)), "pouches": True,
                    "helmet": (0.13, 0.15, 0.09), "sleeve": "long", "tear": 0.25, "cloth_blood": 0.9, "splats": 5, "wounds": 4,
                    "neckbite": True, "blood": 0.6, "reach": "one", "limp": 0.3, "tilt": 9, "seed": 91}
SPECS["bloater"] = {"zombie": 1.0, "gender": 1, "muscle": 0.15, "weight": 1.0, "height": 0.55, "age": 0.6, "skin": (0.5, 0.5, 0.36), "rot": 1.0,
                    "shirt": ("jersey_melange", (0.5, 0.48, 0.4)), "pants": ("poly_wool_herringbone", (0.2, 0.18, 0.16)), "boots": (0.08, 0.07, 0.06),
                    "boot_top": 0.12, "sleeve": "short", "hair": ((0.1, 0.09, 0.08), "short"), "hairloss": 0.6, "tear": 0.75,
                    "cloth_blood": 0.9, "splats": 6, "wounds": 12, "blood": 0.7, "gait": "stomp", "tilt": 8, "seed": 131,
                    "extra": [("stomach/stomach-pregnant-incr.target.gz", 1.0), ("torso/torso-scale-horiz-incr.target.gz", 0.7),
                              ("stomach/stomach-pregnant-incr.target.gz", 0.6)], "scale": 1.06}
SPECS["climber"] = {"zombie": 1.0, "gender": 1, "muscle": 0.5, "weight": 0.1, "height": 0.95, "skin": ZSK_BLUE,
                    "pants": ("cotton_jersey", (0.12, 0.12, 0.13)), "hair": ((0.03, 0.03, 0.03), "short"), "hairloss": 0.6, "tear": 0.6,
                    "cloth_blood": 1.3, "splats": 9, "wounds": 7, "blood": 1.0, "gait": "run", "tilt": 14, "seed": 113, "mouthblood": 1.5}
SPECS["crawler"] = dict(SPECS["walker"], legless=True, gait="crawl", splats=10, seed=12)
# --- şehir halkından yeni yürüyenler: polis, hastane hastası, demiryolu işçisi; eşofmanlı koşucu; yanık
SPECS["walker5"] = {"zombie": 1.0, "gender": 1, "muscle": 0.6, "weight": 0.55, "height": 0.55, "skin": ZSK_GREY,
                    "shirt": ("stretch_poplin", (0.12, 0.15, 0.27)), "pants": ("poly_wool_herringbone", (0.08, 0.09, 0.15)),
                    "boots": (0.03, 0.03, 0.03), "boot_top": 0.18, "belt": True, "vest": ("caban", (0.07, 0.08, 0.1)),
                    "hair": ((0.04, 0.035, 0.03), "short"), "tear": 0.3, "cloth_blood": 1.1, "splats": 6, "wounds": 5,
                    "neckbite": True, "blood": 0.7, "reach": "both", "limp": 0.4, "tilt": -14, "seed": 141}
SPECS["walker6"] = {"zombie": 1.0, "gender": 0, "muscle": 0.3, "weight": 0.3, "age": 0.65, "skin": (0.55, 0.53, 0.47), "rot": 0.7,
                    "shirt": ("cotton_jersey", (0.55, 0.66, 0.72)), "coat": True, "sleeve": "short",
                    "hair": ((0.3, 0.28, 0.26), "long"), "grey": 0.7, "hairloss": 0.35, "tear": 0.4, "cloth_blood": 1.4,
                    "splats": 8, "wounds": 6, "blood": 0.8, "reach": "both", "limp": 0.55, "tilt": 18, "seed": 151, "mouthblood": 1.3}
SPECS["walker7"] = {"zombie": 1.0, "gender": 1, "muscle": 0.7, "weight": 0.6, "age": 0.55, "skin": ZSK_GREEN,
                    "shirt": ("cotton_jersey", (0.1, 0.13, 0.22)), "pants": ("cotton_jersey", (0.1, 0.13, 0.22)),
                    "boots": (0.06, 0.05, 0.04), "boot_top": 0.22, "gloves": (0.25, 0.2, 0.08), "belt": True,
                    "vest": ("cotton_jersey", (0.8, 0.3, 0.03)), "helmet": (0.5, 0.36, 0.04), "beard": (0.06, 0.05, 0.04),
                    "tear": 0.35, "cloth_blood": 1.0, "splats": 6, "wounds": 4, "blood": 0.6, "reach": "one", "limp": 0.25,
                    "tilt": 7, "seed": 161}
SPECS["runner3"] = {"zombie": 1.0, "gender": 1, "muscle": 0.5, "weight": 0.25, "height": 0.6, "age": 0.3, "skin": ZSK_BLUE,
                    "shirt": ("knitted_fleece", (0.15, 0.16, 0.18)), "pants": ("cotton_jersey", (0.12, 0.12, 0.14)),
                    "boots": (0.8, 0.8, 0.82), "boot_top": 0.09, "hair": ((0.03, 0.025, 0.02), "short"), "tear": 0.45,
                    "cloth_blood": 1.3, "splats": 8, "wounds": 5, "blood": 0.9, "gait": "run", "tilt": 11, "seed": 171, "mouthblood": 1.2}
SPECS["charred"] = {"zombie": 1.0, "gender": 1, "muscle": 0.45, "weight": 0.15, "height": 0.6, "skin": (0.11, 0.075, 0.055), "rot": 1.0,
                    "pants": ("denim_fabric", (0.05, 0.045, 0.04)), "boots": (0.03, 0.025, 0.02), "boot_top": 0.1,
                    "hair": ((0.02, 0.02, 0.02), "short"), "hairloss": 0.85, "tear": 0.8, "cloth_blood": 0.4, "splats": 3,
                    "wounds": 10, "blood": 0.5, "reach": "both", "limp": 0.2, "tilt": 6, "seed": 181, "burnt": True}
FRAME_MUL = {"brute": 1.3, "boss": 2.2, "bloater": 1.15}
SPECS["hero"]["laser"] = True
# mevzideki adamlar: her beden her silahla ayrı sayfa (aynı yüz/giysi, farklı silah)
import zlib
for _body in ("survivor1", "survivor2", "survivor3", "civilian"):
    for _w in WEAPONS:
        SPECS["%s_%s" % (_body, _w)] = dict(SPECS[_body], gun=_w, seed=zlib.crc32(_body.encode()) & 0xffff)
RELOAD = 6
# cephe arkası: silahsız iş sayfaları (8 yön, sarılı düzen)
for _body in ("hero", "survivor1", "survivor2", "survivor3", "civilian"):
    _sp = dict(SPECS[_body], work=True)
    _sp.pop("gun", None); _sp.pop("laser", None)
    SPECS[_body + "_work"] = _sp
# kolu kopmuş zombiler (oyunda isabetle kol koptuğunda bu sayfaya geçilir; kare düzeni aynı)
for _z, _side in (("walker", "r"), ("walker2", "l"), ("walker4", "r"), ("runner", "r")):
    SPECS[_z + "_noarm"] = dict(SPECS[_z], maim=_side, splats=SPECS[_z].get("splats", 4) + 3)

# ---------------------------------------------------------------- ışık, kamera

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
sd = (0.85 * u_hat + 0.5 * v_hat).normalized(); el = math.radians(42)
to_sun = Vector((sd.x * math.cos(el), sd.y * math.cos(el), math.sin(el)))
sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
sun.data.energy = 4.4; sun.data.color = (1.0, 0.87, 0.72); sun.data.angle = math.radians(1.5)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.55, 0.75, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

cam_x = Vector((A, A, 0)); cam_z = Vector((CE * A, -CE * A, SE)); cam_y = cam_z.cross(cam_x)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.data.type = "ORTHO"; sc.camera = cam
ANCHOR = (0.5, 0.78)
CAM_C = Vector((0, 0, 0))

# normal geçişi: kamera uzayı normali -> renk (Godot: x sağ, y aşağı? -> standart OpenGL: y yukarı)
nmat = bpy.data.materials.new("normal_pass"); nmat.use_nodes = True
nt = nmat.node_tree; nt.nodes.clear()
g = nt.nodes.new("ShaderNodeNewGeometry")
vt = nt.nodes.new("ShaderNodeVectorTransform"); vt.vector_type = "NORMAL"; vt.convert_from = "WORLD"; vt.convert_to = "CAMERA"
nt.links.new(g.outputs["Normal"], vt.inputs[0])
# kamera uzayı: +Z kameradan dışarı (Blender kamerası -Z'ye bakar) -> z'yi çevir
mp = nt.nodes.new("ShaderNodeMapping"); mp.vector_type = "POINT"
mp.inputs["Scale"].default_value = (0.5, 0.5, -0.5); mp.inputs["Location"].default_value = (0.5, 0.5, 0.5)
nt.links.new(vt.outputs[0], mp.inputs[0])
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(mp.outputs[0], em.inputs[0])
out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])

os.makedirs(args.out, exist_ok=True)
meta = {}
only = [x for x in args.only.split(",") if x]
KEEP = {sun, cam}


def render_to(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def load_px(p, fpx):
    im = bpy.data.images.load(p)
    a = np.empty(fpx * fpx * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    os.remove(p)
    return a.reshape(fpx, fpx, 4)[::-1]


def save_sheet(buf, path):
    h_, w_ = buf.shape[:2]
    img = bpy.data.images.new("sheet", w_, h_, alpha=True)
    img.pixels.foreach_set(buf[::-1].ravel())
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)


if args.turrets:
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wear.py")).read(), "wear.py", "exec"))
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "turrets.py")).read())
    print("DONE")
    sys.exit(0)

if args.sheets or args.gibs or args.portraits or args.events or args.raiders:
    _here = os.path.dirname(os.path.abspath(__file__))
    exec(compile(open(os.path.join(_here, "wear.py")).read(), "wear.py", "exec"))
    exec(compile(open(os.path.join(_here, "sheets.py")).read(), "sheets.py", "exec"))
    exec(compile(open(os.path.join(_here, "clips.py")).read(), "clips.py", "exec"))
    exec(compile(open(os.path.join(_here, "giants.py")).read(), "giants.py", "exec"))
    if args.props:
        exec(compile(open(os.path.join(_here, "giant_props.py")).read(), "giant_props.py", "exec"))
        sys.exit(0)
    if args.raiders:
        exec(compile(open(os.path.join(_here, "raiders.py")).read(), "raiders.py", "exec"))
        run_raiders(only)
    elif args.events:
        exec(compile(open(os.path.join(_here, "portraits.py")).read(), "portraits.py", "exec"))
        exec(compile(open(os.path.join(_here, "build_events.py")).read(), "build_events.py", "exec"))
    elif args.portraits:
        exec(compile(open(os.path.join(_here, "portraits.py")).read(), "portraits.py", "exec"))
        run_portraits(only)
    elif args.gibs:
        exec(compile(open(os.path.join(_here, "gibs.py")).read(), "gibs.py", "exec"))
    else:
        run_sheets(only)
    print("DONE")
    sys.exit(0)

if args.wear:      # gündüz çalışan kişi gece mevzide görünen kişiyle aynı kıyafettedir; sırt çantası çıkar
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wear.py")).read(), "wear.py", "exec"))
    for _b in ("hero", "survivor1", "survivor2", "survivor3", "civilian"):
        _sp = dict(SPECS["hero" if _b == "hero" else _b + "_rifle"], work=True, rucksack=None, backpack=None)
        for _k in ("gun", "laser", "armor_vest", "pouches"):
            _sp.pop(_k, None)
        SPECS[_b + "_work"] = _sp
    Char = Char2

for name, spec in list(SPECS.items()):
    if only and name not in only:
        continue
    t0 = time.time()
    for ob in list(bpy.data.objects):
        if ob not in KEEP:
            bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.images, bpy.data.textures):
        for d in list(coll):
            if d.users == 0 and d is not nmat:
                coll.remove(d)
    ch = Char(name, spec)
    arm = ch.h.arm
    if spec.get("maim"):
        add_stump(ch, spec["maim"])
    if spec.get("legless"):
        add_stump(ch, "l", "thigh_l", 0.075)
        add_stump(ch, "r", "thigh_r", 0.075)
    k = spec.get("scale", 1.0)
    arm.scale = (k, k, k)
    fm = FRAME_MUL.get(name, 1.0)
    fpx = int(args.frame * fm * (args.pmul if args.preview else 1))
    world_px = fpx / (args.ss * (args.pmul if args.preview else 1))
    sc.render.resolution_x = fpx; sc.render.resolution_y = fpx
    cam.data.ortho_scale = world_px / PX
    off_x = (0.5 - ANCHOR[0]) * world_px / PX
    off_y = (ANCHOR[1] - 0.5) * world_px / PX
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    center = cam_x * off_x + cam_y * off_y
    CAM_C = center
    cam.matrix_world = Matrix.Translation(center + cam_z * 30.0) @ rot.to_4x4()
    zombie = spec.get("zombie", 0.0)
    if spec.get("work"):
        work_props(ch)
    frames = []
    walk_kind = "run" if spec.get("gait") == "run" else ("rescue" if name == "civilian" else "walk")
    for i in range(WALK):
        frames.append((walk_kind, i / WALK))
    zact = Z_ACT if zombie else ACT
    for i in range(zact):
        frames.append(("attack" if zombie else ("shoot" if ch.gun is not None else "idle"), i / zact))
    if zombie:
        for i in range(Z_IDLE):
            frames.append(("idle", i / Z_IDLE))
        for i in range(Z_HIT):
            frames.append(("hit", (i + 1) / (Z_HIT + 1)))
        for kd in ("die_b", "die_f"):
            for i in range(Z_DIE):
                frames.append((kd, (i + 1) / Z_DIE))
    else:
        frames.append(("idle", 0.0))
        frames.append(("dead", 0.0))
    armed = ch.gun is not None and not zombie
    if armed:
        for i in range(RELOAD):
            frames.append(("reload", i / RELOAD))
    if spec.get("work"):
        frames = []
        for kd, n in WORK_LAYOUT:
            for i in range(n):
                frames.append((kd, i / n))
    ndir = 16 if (armed or (zombie and name != "boss")) else 8
    nf = len(frames)
    dirs = [args.dir] if args.preview else range(ndir)
    mz = [[None] * nf for _ in range(ndir)]
    tmp = os.path.join(args.out, "_tmp"); os.makedirs(tmp, exist_ok=True)
    wrap = 18 if (spec.get("work") and not args.preview) else 0
    rpd = int(math.ceil(nf / wrap)) if wrap else 1
    wcols = wrap if wrap else nf
    rows = len(dirs) * rpd
    buf = np.zeros((rows * fpx, wcols * fpx, 4), np.float32)
    nbuf = np.zeros((rows * fpx, wcols * fpx, 4), np.float32) if not (args.nonormals or spec.get("work")) else None

    def cell(ri, fi):
        if wrap:
            r_ = ri * rpd + fi // wrap; c_ = fi % wrap
        else:
            r_ = ri; c_ = fi
        return slice(r_ * fpx, (r_ + 1) * fpx), slice(c_ * fpx, (c_ + 1) * fpx)
    sel = [int(x) for x in args.frames.split(",") if x] if args.preview else []
    for fi, (kind, t) in enumerate(frames):
        if sel and fi not in sel:
            continue
        pose(ch, kind, t)
        for ri, d in enumerate(dirs):
            yaw = -math.radians(d * 360.0 / ndir)
            face = yaw + math.pi / 2          # gövde -Y'ye bakar -> oyunda 0 = +X
            if spec.get("gait") == "crawl":
                # yüzüstü: göğüs hizası kare merkezinde, leğen yere değer; ölürken tam yere yapışır
                e = t if kind in ("die_b", "die_f") else 0.0
                ang = math.radians(80 + 9 * e)
                Rm = Euler((0, 0, face)).to_matrix().to_4x4() @ Euler((ang, 0, 0)).to_matrix().to_4x4()
                mid = Vector((0, 0, 1.2 * k))
                zt = (0.24 - 0.11 * e) * k
                arm.matrix_world = Matrix.Translation(-(Rm.to_3x3() @ mid) + Vector((0, 0, zt))) @ Rm @ Matrix.Diagonal((k, k, k, 1))
            elif kind == "dead" or kind in ("die_b", "die_f"):
                # düşüş: gövde orta noktası etrafında döner ve yere iner (ceset kare ortasında kalır)
                e = 1.0 if kind == "dead" else t ** 1.7
                ang = math.radians(88) * e * (-1 if kind == "die_b" else 1)
                Rm = Euler((0, 0, face)).to_matrix().to_4x4() @ Euler((ang, 0, 0)).to_matrix().to_4x4()
                mid = Vector((0, 0, 1.05 * k))
                zt = (1.05 + (0.11 - 1.05) * e) * k
                arm.matrix_world = Matrix.Translation(-(Rm.to_3x3() @ mid) + Vector((0, 0, zt))) @ Rm @ Matrix.Diagonal((k, k, k, 1))
            else:
                arm.matrix_world = Euler((0, 0, face)).to_matrix().to_4x4() @ Matrix.Diagonal((k, k, k, 1))
            if ch.gun is not None and kind not in ("dead", "die_b", "die_f"):
                ch.place_gun({"shoot": "aim", "reload": "reload"}.get(kind, "low"), t)
                mz[d][fi] = ch.muzzle_px(fpx, world_px)
            elif ch.gun is not None:
                ch.gun.matrix_world = arm.matrix_world @ Matrix.Translation((0.45, -0.55, 0.05)) @ Euler((0, math.radians(90), math.radians(20))).to_matrix().to_4x4()
            p = os.path.join(tmp, "%s_%d_%02d.png" % (name, d, fi))
            if args.metaonly:
                continue
            render_to(p)
            buf[cell(ri, fi)] = load_px(p, fpx)
            if nbuf is not None:
                vl = sc.view_layers[0]
                vl.material_override = nmat
                sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
                smp = sc.cycles.samples; sc.cycles.samples = 4; sc.cycles.use_denoising = False
                render_to(p)
                nbuf[cell(ri, fi)] = load_px(p, fpx)
                vl.material_override = None
                view_color(); sc.cycles.samples = smp; sc.cycles.use_denoising = True
    tag = "_preview" if args.preview else ""
    if not args.metaonly:
        save_sheet(buf, os.path.join(args.out, name + tag + ".png"))
        if nbuf is not None:
            save_sheet(nbuf, os.path.join(args.out, name + tag + "_n.png"))
    if not args.preview:
        meta[name] = {"frame": fpx, "scale": 1.0 / args.ss, "anchor": [ANCHOR[0] * fpx, ANCHOR[1] * fpx],
                      "walk": WALK, "act": ACT, "idle": WALK + ACT, "dead": WALK + ACT + IDLE, "cols": nf, "dirs": ndir}
        if zombie:
            b0 = WALK + Z_ACT
            meta[name].update({"act": Z_ACT, "idle": b0, "idle_n": Z_IDLE, "hit": b0 + Z_IDLE, "hit_n": Z_HIT,
                               "die": [b0 + Z_IDLE + Z_HIT, b0 + Z_IDLE + Z_HIT + Z_DIE], "die_n": Z_DIE,
                               "dead": b0 + Z_IDLE + Z_HIT + Z_DIE - 1,
                               "corpse": [b0 + Z_IDLE + Z_HIT + Z_DIE - 1, b0 + Z_IDLE + Z_HIT + 2 * Z_DIE - 1]})
        if spec.get("work"):
            meta[name] = {"frame": fpx, "scale": 1.0 / args.ss, "anchor": [ANCHOR[0] * fpx, ANCHOR[1] * fpx],
                          "cols": nf, "dirs": ndir, "wrap": wrap, "work": True}
            o_ = 0
            for kd, n in WORK_LAYOUT:
                meta[name][kd] = o_; meta[name][kd + "_n"] = n; o_ += n
            meta[name]["act"] = 4; meta[name]["dead"] = -1
        if armed:
            meta[name]["reload"] = WALK + ACT + IDLE + DEAD
            meta[name]["reload_n"] = RELOAD
            meta[name]["weapon"] = ch.gkind
            # namlu ucu (ve kahramanda lazer çıkışı): [yön][kare] = [dx, dy] çapaya göre oyun pikseli
            meta[name]["mz"] = [[(m_[0] if m_ else None) for m_ in row] for row in mz]
            if spec.get("laser"):
                meta[name]["lz"] = [[(m_[1] if m_ else None) for m_ in row] for row in mz]
    print("SHEET", name, "%.0fs" % (time.time() - t0), flush=True)
    if meta:
        # her sayfadan sonra yaz: süreç yarıda kesilirse biten sayfaların bilgisi kaybolmasın
        mp_ = os.path.join(args.out, "characters.json")
        old_ = json.load(open(mp_)) if os.path.exists(mp_) else {}
        old_.update(meta)
        json.dump(old_, open(mp_, "w"), indent=1)

if meta:
    mp_ = os.path.join(args.out, "characters.json")
    old = json.load(open(mp_)) if os.path.exists(mp_) else {}
    old.update(meta)
    json.dump(old, open(mp_, "w"), indent=1)
print("DONE")
