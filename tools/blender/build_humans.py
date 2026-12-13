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
ap.add_argument("--turrets", action="store_true", help="karakter yerine silah yuvası sayfalarını üret")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
PX = args.px
ELEV = math.radians(35.0)
CE, SE = math.cos(ELEV), math.sin(ELEV)
A = 1.0 / math.sqrt(2.0)
WALK, ACT, IDLE, DEAD = 8, 4, 1, 1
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


def skin_mat(name, tone, zombie=0.0, blood=0.0, rot=0.0):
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
        self.skin = skin_mat(name + "_skin", tone, zombie, s.get("blood", 0.0), s.get("rot", 0.3))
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
        h = self.h; J = h.joints
        steel = plain_mat("gunsteel", (0.03, 0.03, 0.032), 0.38, 0.85, nz=0.25, scale=60, bumpv=0.05)
        wood = plain_mat("gunwood", (0.22, 0.1, 0.04), 0.45, nz=0.45, scale=25, bumpv=0.08, coat=0.3)
        root = bpy.data.objects.new(self.name + "_gun", None); sc.collection.objects.link(root)
        parts = [
            # (boyut x,y,z), konum (y ileri namlu yönü -Y), malzeme
            ((0.05, 0.3, 0.075), (0, -0.05, 0), steel),          # gövde
            ((0.045, 0.08, 0.03), (0, -0.08, 0.05), steel),        # kapak
            ((0.05, 0.2, 0.065), (0, -0.3, -0.005), wood),         # el kundağı
            ((0.04, 0.22, 0.085), (0, 0.2, -0.035), wood),         # dipçik
            ((0.035, 0.04, 0.1), (0, 0.06, -0.07), wood),          # kabza
            ((0.032, 0.06, 0.17), (0, -0.13, -0.1), steel),        # şarjör
            ((0.012, 0.02, 0.035), (0, -0.6, 0.035), steel),       # arpacık
        ]
        for dims, loc, mt in parts:
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            ob = bpy.context.object; ob.scale = dims
            bpy.ops.object.transform_apply(scale=True, location=False)
            bv = ob.modifiers.new("bv", "BEVEL"); bv.width = min(dims) * 0.25; bv.segments = 2
            ob.data.materials.append(mt); ob.parent = root
            if mt is wood:
                for p in ob.data.polygons:
                    p.use_smooth = True
            self.objs.append(ob)
        # dipçik eğimi, şarjör kavisi
        bpy.ops.mesh.primitive_cylinder_add(radius=0.011, depth=0.36, location=(0, -0.55, 0.012), rotation=(math.pi / 2, 0, 0))
        ob = bpy.context.object; ob.data.materials.append(steel); ob.parent = root; self.objs.append(ob)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.05, location=(0, -0.74, 0.012), rotation=(math.pi / 2, 0, 0))
        ob = bpy.context.object; ob.data.materials.append(steel); ob.parent = root; self.objs.append(ob)
        # askı kayışı
        self.gun = root
        # el hedefleri (IK)
        self.grip = bpy.data.objects.new("grip", None); self.grip.parent = root; self.grip.location = (0.0, 0.06, -0.07)
        self.fore = bpy.data.objects.new("fore", None); self.fore.parent = root; self.fore.location = (0.0, -0.25, -0.035)
        sc.collection.objects.link(self.grip); sc.collection.objects.link(self.fore)
        arm = h.arm
        self.poles = {}
        for side, tgt in (("r", self.grip), ("l", self.fore)):
            pole = bpy.data.objects.new("pole_" + side, None); sc.collection.objects.link(pole)
            pole.parent = arm
            self.poles[side] = pole
            pb = arm.pose.bones["lowerarm_" + side]
            c = pb.constraints.new("IK"); c.target = tgt; c.chain_count = 2; c.pole_target = pole
            c.pole_angle = math.radians(-90 if side == "r" else -90)
            c.use_tail = True
            self.ik = getattr(self, "ik", []) + [c]
        # hedeflere doğru bilek: el kemiği el kundağına/ kabzaya hizalı kalsın
        self.objs.append(self.grip)

    # -- konum: tüfeği göğüs kemiğine göre yerleştir
    def place_gun(self, mode, t=0.0):
        if self.gun is None:
            return
        h = self.h; J = h.joints
        bpy.context.view_layer.update()
        pb = h.arm.pose.bones["spine_03"]
        Mb = h.arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()   # dinlenme->pozlu
        sh = J["joint-r-shoulder"]
        if mode == "aim":
            kick = 0.035 * max(0.0, math.cos(2 * math.pi * t)) if t is not None else 0.0
            L = Matrix.Translation(Vector((sh.x + 0.07, sh.y - 0.31 + kick, sh.z + 0.0))) @ Euler((math.radians(-1 - 5 * kick / 0.035), 0, 0)).to_matrix().to_4x4()
            self.poles["r"].location = (sh.x - 0.35, sh.y - 0.1, sh.z - 0.5)
            self.poles["l"].location = (-sh.x * 0.3, sh.y - 0.3, sh.z - 0.7)
        else:   # alçak hazır: namlu aşağı-ileri, göğüs önünde çapraz
            L = (Matrix.Translation(Vector((-0.02, sh.y - 0.22, sh.z - 0.3))) @ Euler((math.radians(-25), 0, math.radians(-40))).to_matrix().to_4x4())
            self.poles["r"].location = (sh.x - 0.4, sh.y + 0.1, sh.z - 0.6)
            self.poles["l"].location = (-sh.x + 0.3, sh.y - 0.1, sh.z - 0.6)
        self.gun.matrix_world = Mb @ L
        # direkleri de gövdeyle döndür
        for p in self.poles.values():
            p.matrix_world = Mb @ Matrix.Translation(Vector(p.location))

    def set_ik(self, on):
        for c in getattr(self, "ik", []):
            c.influence = 1.0 if on else 0.0


# ---------------------------------------------------------------- pozlar


def pose(ch, kind, t):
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
    if ze:
        zombie_pose(ch, kind, t)
        return
    armed = ch.gun is not None and kind != "rescue"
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
        # ağırlık ön ayakta, sol ayak önde
        h.rot("thigh_l", x=-14, y=4); h.rot("calf_l", x=10)
        h.rot("thigh_r", x=12, y=-4); h.rot("calf_r", x=8); h.rot("foot_r", x=-12)
        h.move("pelvis", dz=-0.03)
        h.rot("spine_01", x=4); h.rot("spine_02", x=4, z=-8)
        h.rot("neck_01", x=6, z=4); h.rot("head", x=4, z=5)
        kick = max(0.0, math.cos(ph))
        h.rot("spine_03", x=-kick * 2.5)
        ch.set_ik(True)
        ch.place_gun("aim", t)
    elif kind == "idle":
        h.rot("thigh_l", y=3); h.rot("thigh_r", y=-3)
        h.rot("spine_02", x=2)
        ch.set_ik(armed)
        ch.place_gun("low")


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
        h.rot("spine_02", x=12, y=s.get("tilt", 10) * 0.5); h.rot("head", x=18, y=s.get("tilt", 10))
        h.move("pelvis", dz=-0.03)
        h.rot("thigh_l", x=-6); h.rot("calf_l", x=10); h.rot("calf_r", x=6)
        h.rot("upperarm_r", x=-10); h.rot("lowerarm_r", x=-20)


def dead_pose(ch):
    h = ch.h
    ch.set_ik(False)
    h.rot("upperarm_l", y=-60, x=-30); h.rot("lowerarm_l", x=-40)
    h.rot("upperarm_r", y=30, x=-150); h.rot("lowerarm_r", x=-20)
    h.rot("thigh_l", x=-6, y=10); h.rot("calf_l", x=30)
    h.rot("thigh_r", x=4, y=-6); h.rot("calf_r", x=5); h.rot("foot_r", x=40); h.rot("foot_l", x=40)
    h.rot("head", z=70, x=-10)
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
FRAME_MUL = {"brute": 1.3, "boss": 2.2}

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
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "turrets.py")).read())
    print("DONE")
    sys.exit(0)

for name, spec in SPECS.items():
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
    cam.matrix_world = Matrix.Translation(center + cam_z * 30.0) @ rot.to_4x4()
    zombie = spec.get("zombie", 0.0)
    frames = []
    walk_kind = "run" if spec.get("gait") == "run" else ("rescue" if name == "civilian" else "walk")
    for i in range(WALK):
        frames.append((walk_kind, i / WALK))
    for i in range(ACT):
        frames.append(("attack" if zombie else ("shoot" if ch.gun is not None else "idle"), i / ACT))
    frames.append(("idle", 0.0))
    frames.append(("dead", 0.0))
    dirs = [args.dir] if args.preview else range(8)
    tmp = os.path.join(args.out, "_tmp"); os.makedirs(tmp, exist_ok=True)
    rows = len(dirs)
    buf = np.zeros((rows * fpx, NF * fpx, 4), np.float32)
    nbuf = np.zeros((rows * fpx, NF * fpx, 4), np.float32) if not args.nonormals else None
    sel = [int(x) for x in args.frames.split(",") if x] if args.preview else []
    for fi, (kind, t) in enumerate(frames):
        if sel and fi not in sel:
            continue
        pose(ch, kind, t)
        for ri, d in enumerate(dirs):
            yaw = -math.radians(d * 45.0)
            face = yaw + math.pi / 2          # gövde -Y'ye bakar -> oyunda 0 = +X
            if kind == "dead":
                Rm = Euler((0, 0, face)).to_matrix().to_4x4() @ Euler((math.radians(88), 0, 0)).to_matrix().to_4x4()
                mid = Vector((0, 0, 1.05 * k))
                arm.matrix_world = Matrix.Translation(-(Rm.to_3x3() @ mid) + Vector((0, 0, 0.11 * k))) @ Rm @ Matrix.Diagonal((k, k, k, 1))
            else:
                arm.matrix_world = Euler((0, 0, face)).to_matrix().to_4x4() @ Matrix.Diagonal((k, k, k, 1))
            if ch.gun is not None and kind != "dead":
                ch.place_gun("aim" if kind == "shoot" else "low", t)
            elif ch.gun is not None:
                ch.gun.matrix_world = arm.matrix_world @ Matrix.Translation((0.45, -0.55, 0.05)) @ Euler((0, math.radians(90), math.radians(20))).to_matrix().to_4x4()
            p = os.path.join(tmp, "%s_%d_%02d.png" % (name, d, fi))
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
    tag = "_preview" if args.preview else ""
    save_sheet(buf, os.path.join(args.out, name + tag + ".png"))
    if nbuf is not None:
        save_sheet(nbuf, os.path.join(args.out, name + tag + "_n.png"))
    if not args.preview:
        meta[name] = {"frame": fpx, "scale": 1.0 / args.ss, "anchor": [ANCHOR[0] * fpx, ANCHOR[1] * fpx],
                      "walk": WALK, "act": ACT, "idle": WALK + ACT, "dead": WALK + ACT + IDLE, "cols": NF}
    print("SHEET", name, "%.0fs" % (time.time() - t0), flush=True)

if meta:
    mp_ = os.path.join(args.out, "characters.json")
    old = json.load(open(mp_)) if os.path.exists(mp_) else {}
    old.update(meta)
    json.dump(old, open(mp_, "w"), indent=1)
print("DONE")
