"""Yol savaşının zemini: x boyunca 64 m'de bir kendini tekrarlayan şerit (raylar, yol, kıyı, uçurum, bozkır, kar).

Yükseklik ağı, gürültüler ve dokular 64 m'ye tam bölünür; serpilen her nesne ±64 m kopyalanır: iki ucu dikişsiz birleşir.
Birimler metre: x geride kalan yol (sağ), y kameraya, z yukarı. Ana hat y = 0, oyundaki yürüme düzlemi z = 0."""
import math, os, random
from geo import *
from ride_rt import *
import camp
import campkit as CK
from camp import _smooth, RAIL_PROF, mat_stones

PER = 64.0
X0, X1 = -9.0, 73.0
RES = 0.055
RT_ = PER / (2 * PI)
RR = random.Random(5)


# ------------------------------------------------------------------ periyodik gürültü (numpy)
def pn(x, y, cells, octv=4, seed=1, ys=1.0):
    """fBm, x'te 64 m periyotlu. cells: ilk oktavda 64 m'deki göz sayısı; ys: y yönünde sıklık çarpanı."""
    out = np.zeros_like(x); a = 1.0; t = 0.0
    for k in range(octv):
        n = cells * 2 ** k; g = np.random.RandomState(seed * 97 + k).rand(n, 512)
        u = x / PER * n; v = y / PER * n * ys + 211.3 + 7.7 * k
        i, j = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - i, v - j
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        i0, i1, j0, j1 = i % n, (i + 1) % n, j % 512, (j + 1) % 512
        out += a * ((g[i0, j0] * (1 - fu) + g[i1, j0] * fu) * (1 - fv) + (g[i0, j1] * (1 - fu) + g[i1, j1] * fu) * fv); t += a; a *= 0.5
    return out / t


# ------------------------------------------------------------------ malzeme
class Land:
    """Doku katmanlarını vertex maskeleriyle üst üste bindiren zemin malzemesi (64 m periyotlu)."""
    def __init__(self, name):
        self.b = b = MB(name)
        self.vec = b.node("ShaderNodeTexCoord").outputs["Object"]
        sp = b.node("ShaderNodeSeparateXYZ"); b.link(self.vec, sp.inputs[0]); self.x, self.yb, self.z = sp.outputs
        self.y = b.math("MULTIPLY", self.yb, -1.0)
        th = b.math("MULTIPLY", self.x, 2 * PI / PER)
        cb = b.node("ShaderNodeCombineXYZ")
        b.link(b.math("MULTIPLY", b.math("COSINE", th), RT_), cb.inputs[0]); b.link(b.math("MULTIPLY", b.math("SINE", th), RT_), cb.inputs[1]); b.link(self.yb, cb.inputs[2])
        self.tor = cb.outputs[0]
        self.c = self.r = self.h = None

    def noise(self, scale, detail=5.0, rough=0.6, w=0.0):
        b = self.b; nd = b.node("ShaderNodeTexNoise", noise_dimensions="4D", i_Scale=scale, i_Detail=detail, i_Roughness=rough)
        b.link(self.tor, nd.inputs["Vector"]); b.link(b.math("ADD", self.z, w), nd.inputs["W"]); return nd.outputs["Fac"]

    def attr(self, nm):
        b = self.b; nd = b.node("ShaderNodeAttribute", attribute_name=nm); s = b.node("ShaderNodeSeparateColor"); b.link(nd.outputs["Color"], s.inputs[0])
        return [s.outputs[0], s.outputs[1], s.outputs[2], nd.outputs["Alpha"]]

    def rng(self, v, lo, hi):
        nd = self.b.node("ShaderNodeMapRange", i_From_Min=lo, i_From_Max=hi); self.b.link(v, nd.inputs[0]); return nd.outputs[0]

    def tex(self, asset, n, tint, off=(0.0, 0.0), sat=1.0, val=1.0):
        """n: 64 m'deki tekrar sayısı (doku boyu 64/n m)."""
        b = self.b; k = n / PER
        mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (k, k, k); mp.inputs["Location"].default_value = (off[0], off[1], 0.0); b.link(self.vec, mp.inputs["Vector"])

        def img(short, color):
            fn = os.path.join(TEX_DIR, asset, short + ".jpg")
            if not os.path.exists(fn):
                fn = fn[:-4] + ".png"
            im = bpy.data.images.load(fn, check_existing=True)
            if not color:
                im.colorspace_settings.name = "Non-Color"
            nd = b.node("ShaderNodeTexImage", projection="BOX", projection_blend=0.3); nd.image = im; b.link(mp.outputs[0], nd.inputs["Vector"]); return nd.outputs["Color"]
        src = img("diff", True)
        if sat != 1.0 or val != 1.0:
            hs = b.node("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val; b.link(src, hs.inputs["Color"]); src = hs.outputs[0]
        col = b.mix(1.0, src, tint); col.node.blend_type = "MULTIPLY"
        dn = next((f[:-4] for f in ("disp.jpg", "disp.png") if os.path.exists(os.path.join(TEX_DIR, asset, f))), None)
        return {"col": col, "rough": img("rough", False), "h": img(dn, False) if dn else img("diff", True)}

    def fmix(self, m, a, c):
        nd = self.b.node("ShaderNodeMix", data_type="FLOAT")
        for i, v in ((0, m), (2, a), (3, c)):
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                self.b.link(v, nd.inputs[i])
        return nd.outputs[0]

    def lay(self, T, mask=None, k=0.35, hk=1.0, w=3.0):
        """Katmanın kendi yüksekliği kenarını kırar: çim, taş ve asfalt birbirine düz çizgiyle bağlanmaz."""
        b = self.b
        if mask is None:
            self.c, self.r, self.h = T["col"], T["rough"], b.math("MULTIPLY", T["h"], hk); return None
        br = b.math("SUBTRACT", b.math("ADD", T["h"], b.math("MULTIPLY", self.noise(2.6, 6.0, 0.65, w), 0.7)), 0.85)
        m = self.rng(b.math("ADD", mask, b.math("MULTIPLY", br, k)), 0.32, 0.68)
        self.c = b.mix(m, self.c, T["col"]); self.r = self.fmix(m, self.r, T["rough"]); self.h = self.fmix(m, self.h, b.math("MULTIPLY", T["h"], hk))
        return m

    def tone(self, m, col):
        self.c = self.b.mix(m, self.c, col)

    def mul(self, *a):
        v = a[0]
        for q in a[1:]:
            v = self.b.math("MULTIPLY", v, q)
        return v

    def done(self, bump=0.85, dist=0.028, rough_min=0.12):
        b = self.b
        g = b.mix(0.55, self.c, b.ramp(self.noise(0.16, 4.0, 0.6, 9.0), [(0.35, (0.66, 0.64, 0.64)), (0.65, (1.16, 1.11, 1.03))])); g.node.blend_type = "MULTIPLY"
        b.set("Base Color", g); b.set("Roughness", b.math("MAXIMUM", self.r, rough_min)); b.bump(self.h, bump, dist)
        return b.mat


def mat_kiyi():
    L = Land("g_kiyi"); b = L.b
    bal, road, grass, rock = L.attr("mA"); gravel, wet, oil, foam = L.attr("mB")
    n1 = L.noise(0.55, 6.0); n2 = L.noise(2.6, 6.0, 0.65, 4.0)
    L.lay(L.tex("brown_mud_rocks_01", 32, (0.92, 0.86, 0.78)))
    L.lay(L.tex("dirt", 28, (0.78, 0.72, 0.64)), L.rng(n1, 0.3, 0.72), 0.5, 0.6)
    L.lay(L.tex("bicolour_gravel", 30, (0.72, 0.68, 0.62)), gravel, 0.6, 1.3)
    L.lay(L.tex("sparse_grass", 42, (0.92, 0.92, 1.0), sat=0.55), L.mul(grass, 0.85), 0.6, 1.4)
    L.lay(L.tex("rocks_ground_06", 26, (0.40, 0.40, 0.40), sat=0.6), rock, 0.5, 2.0)
    asphalt(L, road, n1, n2, 7.1)
    ballast_mat(L, bal, n1)
    wetness(L, wet, n1)
    m = L.rng(b.math("ADD", foam, b.math("MULTIPLY", n2, 0.35)), 0.5, 0.95); L.tone(L.mul(m, 0.5), (0.05, 0.055, 0.045)); L.r = L.fmix(m, L.r, 0.25)
    return L.done()


def asphalt(L, road, n1, n2, yc, tint=(0.86, 0.84, 0.83), lines=0.75):
    """Bakımsız asfalt: iki ayrı döküm, yama, çatlak, silinmiş çizgiler, lastik izleri."""
    b = L.b
    m = L.lay(L.tex("asphalt_02", 22, tint, sat=0.30), road, 0.22, 0.7)
    m2 = L.rng(n1, 0.50, 0.56); L_ = L.tex("worn_asphalt", 20, tint, sat=0.35, val=1.25)
    q = L.mul(m, m2); L.c = b.mix(q, L.c, L_["col"]); L.h = L.fmix(q, L.h, b.math("MULTIPLY", L_["h"], 0.5))
    D = L.tex("road_damaged", 10, tint, sat=0.38, val=1.1); q = L.mul(m, L.rng(L.noise(0.21, 3.0, 0.5, 31.0), 0.50, 0.60)); L.c = b.mix(q, L.c, D["col"]); L.h = L.fmix(q, L.h, D["h"])
    # yol çizgileri: ortada kesik, kenarlarda sürekli; aşınmış
    ay = lambda c, w: b.math("LESS_THAN", b.math("ABSOLUTE", b.math("SUBTRACT", b.math("ADD", L.y, b.math("MULTIPLY", b.math("SUBTRACT", n1, 0.5), 0.10)), c)), w)
    dash = b.math("LESS_THAN", b.math("FRACT", b.math("DIVIDE", L.x, 8.0)), 0.42)
    mk = b.math("ADD", L.mul(ay(yc, 0.065), dash), b.math("ADD", ay(yc - 2.45, 0.055), ay(yc + 2.45, 0.055)))
    mk = L.mul(mk, m, L.rng(b.math("ADD", n2, b.math("MULTIPLY", n1, 0.6)), 0.70, 0.92), lines)
    L.tone(mk, (0.42, 0.41, 0.37))
    # tekerlek yolu: iki koyu şerit
    tr = b.math("ADD", b.math("ADD", *[L.rng(b.math("ABSOLUTE", b.math("SUBTRACT", L.y, yc + q_)), 0.34, 0.12) for q_ in (-1.95, -0.55)]), b.math("ADD", *[L.rng(b.math("ABSOLUTE", b.math("SUBTRACT", L.y, yc + q_)), 0.34, 0.12) for q_ in (0.55, 1.95)]))
    L.tone(L.mul(tr, m, 0.20), (0.02, 0.019, 0.019))
    return m


def ballast_mat(L, bal, n1, tint=(0.95, 0.92, 0.9)):
    b = L.b
    m = L.lay(L.tex("leaf_scattered_gravel", 70, tint), bal, 0.6, 2.2)
    L.tone(L.mul(m, L.rng(n1, 0.42, 0.62), 0.45), (0.11, 0.05, 0.026))
    mid = L.rng(b.math("ABSOLUTE", L.y), 0.55, 0.15)           # rayların arası: yağ ve kurum
    L.tone(L.mul(m, mid, 0.45), (0.018, 0.015, 0.013))


def wetness(L, wet, n1, amt=0.5):
    b = L.b
    L.tone(L.mul(wet, amt), (0.018, 0.014, 0.010)); L.r = L.mul(L.r, b.math("SUBTRACT", 1.0, L.mul(wet, 0.66)))
    L.h = L.mul(L.h, b.math("SUBTRACT", 1.0, L.mul(wet, 0.55)))


def mat_bogaz():
    L = Land("g_bogaz"); b = L.b
    bal, road, grass, rock = L.attr("mA"); gravel, wet, oil, foam = L.attr("mB")
    n1 = L.noise(0.55, 6.0); n2 = L.noise(2.6, 6.0, 0.65, 4.0)
    L.lay(L.tex("brown_mud_leaves_01", 34, (0.60, 0.58, 0.56), sat=0.55))
    L.lay(L.tex("mud_forest", 26, (1.05, 1.0, 0.95), sat=0.6), L.rng(n1, 0.3, 0.72), 0.5, 0.6)
    L.lay(L.tex("bicolour_gravel", 30, (0.52, 0.50, 0.47)), gravel, 0.6, 1.3)
    L.lay(L.tex("sparse_grass", 42, (0.62, 0.70, 0.68), sat=0.6), L.mul(grass, 0.85), 0.6, 1.4)
    R = L.tex("rocks_ground_06", 12, (0.40, 0.40, 0.39), sat=0.55); mr = L.lay(R, rock, 0.3, 3.0)
    S = L.tex("byzantine_stone_wall", 9, (0.42, 0.42, 0.41), sat=0.5); q = L.mul(mr, L.rng(L.noise(0.35, 4.0, 0.6, 17.0), 0.46, 0.6), 0.0)
    # kaya: yatay tabaka bantları, yosun, aşağı süzülen su izi
    band = b.math("SINE", b.math("ADD", b.math("MULTIPLY", L.z, 5.2), b.math("MULTIPLY", n1, 9.0)))
    L.tone(L.mul(mr, L.rng(band, 0.1, 0.9), 0.30), (0.055, 0.050, 0.045))
    L.tone(L.mul(mr, L.rng(b.math("ADD", n1, b.math("MULTIPLY", b.math("SUBTRACT", n2, 0.5), 0.6)), 0.52, 0.66), 0.55), (0.052, 0.062, 0.026))
    asphalt(L, road, n1, n2, 7.1, (0.62, 0.61, 0.61))
    ballast_mat(L, bal, n1, (0.78, 0.75, 0.72))
    wetness(L, b.math("MAXIMUM", wet, L.mul(b.math("MAXIMUM", road, bal), L.rng(n1, 0.46, 0.62), 0.55)), n1, 0.55)
    return L.done(0.95, 0.04)


def mat_bozkir():
    L = Land("g_bozkir"); b = L.b
    bal, road, grass, rock = L.attr("mA"); gravel, wet, oil, foam = L.attr("mB")
    n1 = L.noise(0.55, 6.0); n2 = L.noise(2.6, 6.0, 0.65, 4.0)
    n3 = L.noise(0.13, 4.0, 0.55, 23.0)
    L.lay(L.tex("dirt", 30, (0.80, 0.73, 0.64), sat=0.85))
    L.lay(L.tex("brown_mud_rocks_01", 26, (1.02, 0.90, 0.76), sat=0.8), L.rng(n3, 0.40, 0.62), 0.5, 0.8)
    L.lay(L.tex("bicolour_gravel", 32, (0.74, 0.66, 0.56)), L.rng(n1, 0.45, 0.72), 0.5, 0.9)
    L.lay(L.tex("withered_grass", 34, (0.58, 0.54, 0.46), sat=0.85), L.mul(grass, 0.95), 0.6, 1.5)
    L.lay(L.tex("burned_ground_01", 40, (0.98, 0.90, 0.74), sat=0.9), L.mul(grass, L.rng(n1, 0.5, 0.65)), 0.6, 1.4)
    # sürülmüş tarla: iki ayrı toprak iri lekelerle karışır (tek doku karo gibi tekrar ediyordu), karığın dibi koyu, sırtı kuru
    mt_ = L.lay(L.tex("brown_mud_02", 13, (0.74, 0.60, 0.46), sat=0.9), rock, 0.35, 1.6)
    F = L.tex("dirt", 19, (0.62, 0.50, 0.38), (0.37, 0.61)); q = L.mul(mt_, L.rng(b.math("ADD", n3, b.math("MULTIPLY", b.math("SUBTRACT", n2, 0.5), 0.35)), 0.44, 0.58)); L.c = b.mix(q, L.c, F["col"]); L.h = L.fmix(q, L.h, b.math("MULTIPLY", F["h"], 1.4))
    L.tone(L.mul(mt_, oil, 0.62), (0.030, 0.021, 0.014))
    L.lay(L.tex("muddy_tracks", 16, (1.02, 0.86, 0.68), sat=0.8, val=1.15), L.mul(road, 0.9), 0.3, 0.9)
    L.lay(L.tex("gravel_road", 22, (0.92, 0.80, 0.64), sat=0.5), L.mul(road, L.rng(n1, 0.40, 0.60)), 0.35, 0.8)
    ballast_mat(L, bal, n1, (1.02, 0.96, 0.90))
    wetness(L, wet, n1, 0.35)
    return L.done()


def mat_kar():
    L = Land("g_kar"); b = L.b
    bal, road, grass, rock = L.attr("mA"); gravel, wet, oil, snow = L.attr("mB")
    n1 = L.noise(0.55, 6.0); n2 = L.noise(2.6, 6.0, 0.65, 4.0)
    L.lay(L.tex("brown_mud_rocks_01", 32, (0.62, 0.58, 0.55)))
    L.lay(L.tex("burned_ground_01", 38, (0.80, 0.74, 0.62)), L.mul(grass, 0.9), 0.6, 1.4)
    asphalt(L, road, n1, n2, 7.1, (0.58, 0.58, 0.60), 0.4)
    ballast_mat(L, bal, n1, (0.72, 0.70, 0.70))
    wetness(L, wet, n1, 0.5)
    # kar: çukurlarda ve düzlükte tutar; çiğnenen yerde kirli ve sıkışık
    br = b.math("MULTIPLY", b.math("SUBTRACT", b.math("ADD", n2, b.math("MULTIPLY", L.h, -0.45)), 0.18), 1.1)
    m = L.rng(b.math("ADD", snow, b.math("MULTIPLY", br, 0.75)), 0.52, 0.78)
    sc_ = b.mix(L.rng(n1, 0.3, 0.7), (0.60, 0.64, 0.70), (0.74, 0.76, 0.79))
    sc_ = b.mix(L.mul(b.math("MAXIMUM", road, b.math("MULTIPLY", bal, 0.8)), 0.45), sc_, (0.30, 0.28, 0.26))
    L.c = b.mix(m, L.c, sc_); L.r = L.fmix(m, L.r, 0.62); L.h = L.fmix(m, L.h, b.math("ADD", b.math("MULTIPLY", L.noise(1.4, 6.0, 0.55, 12.0), 1.6), b.math("MULTIPLY", L.noise(22.0, 3.0, 0.6, 2.0), 0.10)))
    return L.done(0.8, 0.05)


# ------------------------------------------------------------------ yükseklik ve maskeler
def grid(y0, y1):
    xs = np.arange(X0, X1, RES); ys = np.arange(y0, y1, RES)
    return np.meshgrid(xs, ys, indexing="ij")


def track_bed(z, y, x, warp, ty=0.0, hgt=0.02, hw=1.55, soft=0.75):
    d = np.abs(y - ty) + warp * 0.35
    k = 1 - _smooth(d, hw, hw + soft)
    z[:] = z * (1 - k) + k * (hgt + (pn(x, y, 448, 3, 61) - 0.5) * 0.045)
    return k


def land(biome):
    y0, y1 = {"kiyi": (-19.0, 14.5), "bogaz": (-13.0, 14.5), "bozkir": (-16.0, 14.5), "kar": (-16.0, 14.5)}[biome]
    x, y = grid(y0, y1)
    warp = (pn(x, y, 58, 4, 21) - 0.5) * 0.9; wide = pn(x, y, 13, 4, 7) - 0.5
    z = (pn(x, y, 14, 4, 3) - 0.5) * 0.16 + (pn(x, y, 102, 5, 9) - 0.5) * 0.06
    O = lambda: np.zeros_like(x)
    m = {k: O() for k in ("bal", "road", "grass", "rock", "gravel", "wet", "oil", "foam")}
    # hendek (ana hat ile yol arası)
    k = np.exp(-((y - 2.75 + warp * 0.4) / 0.62) ** 2); z -= 0.17 * k; m["wet"] = np.maximum(m["wet"], k * _smooth(pn(x, y, 9, 3, 77), 0.42, 0.56) * (1.0 if biome != "bozkir" else 0.25))
    # yol
    ed = warp * 0.55 + (pn(x, y, 192, 3, 33) - 0.5) * 0.35
    rd = _smooth(y + ed, 4.12, 4.38) * (1 - _smooth(y + ed, 9.88, 10.14))
    if biome in ("kiyi", "bogaz", "kar"):
        z = z * (1 - rd) + rd * (0.03 + 0.03 * (1 - ((y - 7.1) / 2.9) ** 2)); m["road"] = rd
        # çukurlar
        for i in range(9 if biome != "kar" else 5):
            px, py, r = RR.uniform(0, 64), RR.uniform(4.9, 9.3), RR.uniform(0.28, 0.75)
            dx = (x - px + 32) % 64 - 32; d = np.hypot(dx / 1.35, y - py) / r + warp * 0.9 + (pn(x, y, 150, 4, 300 + i) - 0.5) * 1.7
            q = 1 - _smooth(d, 0.72, 1.0); z -= q * 0.07; m["road"] = m["road"] * (1 - q * 0.95); m["gravel"] = np.maximum(m["gravel"], q * 0.6); m["wet"] = np.maximum(m["wet"], np.maximum((1 - _smooth(d, 0.35, 0.85)) * RR.choice((0.4, 0.95, 1.0)), q * 0.45))
        sh = np.maximum(np.exp(-((y - 4.0) / 0.42) ** 2), np.exp(-((y - 10.3) / 0.45) ** 2)); m["gravel"] = np.maximum(m["gravel"], sh * 0.95 * (1 - m["road"]))
    else:       # stabilize köy yolu: iki tekerlek izi, ortası ot
        m["road"] = rd * 0.95
        for c in (5.6, 7.0, 7.9, 9.2):
            wv = np.sin(x * 2 * PI / 64 * 2 + c) * 0.22 + np.sin(x * 2 * PI / 64 * 5 + c * 2) * 0.07
            q = np.exp(-((y - c + wv + warp * 0.12) / 0.17) ** 2); z -= q * 0.055 * (0.6 + 0.8 * pn(x, y, 26, 3, 5))
            m["wet"] = np.maximum(m["wet"], q * _smooth(pn(x, y, 7, 3, 91), 0.56, 0.68) * 0.8)
    g = _smooth(pn(x, y, 22, 5, 71), 0.40, 0.56)
    if biome == "kiyi":
        sea = -1.55
        shore = _smooth(-y + wide * 2.6 + warp * 0.8, 7.4, 10.4)
        z = z * (1 - shore) + shore * (-2.25 + (pn(x, y, 40, 4, 8) - 0.5) * 0.7)
        m["rock"] = _smooth(-y + wide * 2.4 + warp * 1.2, 7.0, 8.0)
        m["foam"] = 1 - _smooth(np.abs(z - sea) + warp * 0.12, 0.05, 0.42)
        k2 = track_bed(z, y, x, warp, -4.2, 0.0, 1.45, 0.8); m["bal"] = k2 * 0.8
        g = g * (1 - m["rock"]) * (0.35 + 0.65 * _smooth(np.abs(y + 4.2), 0.0, 1.9))
    elif biome == "bogaz":
        c0 = 4.0 + wide * 2.2 + (pn(x, y, 6, 2, 13) - 0.5) * 1.6
        t = np.clip((-y - c0) / 3.2, 0, 1.6)
        ledge = (np.sin(t * 11 + wide * 9 + pn(x, y, 20, 3, 4) * 5) * 0.09 + (pn(x, y, 48, 5, 17, 2.0) - 0.5) * 0.55) * _smooth(t, 0.02, 0.2)
        cl = 7.4 * np.clip(t + ledge * 0.55, 0, 1.6) ** 0.86
        z = z + np.maximum(cl, 0) * _smooth(t, 0.0, 0.03); m["rock"] = _smooth(t + (pn(x, y, 60, 3, 2) - 0.5) * 0.08, 0.02, 0.09)
        scree = np.exp(-((-y - c0 + 0.25) / 0.7) ** 2); z += scree * 0.12 * pn(x, y, 80, 3, 14); m["gravel"] = np.maximum(m["gravel"], scree * 0.8)
        g = g * (1 - m["rock"] * 0.8)
    elif biome == "bozkir":
        far = _smooth(-y + wide * 1.5, 7.6, 8.4)
        fu = np.sin((y + wide * 0.5 + warp * 0.10) * 2 * PI / 0.74); lump = pn(x, y, 170, 4, 15) - 0.5
        z += far * (0.085 * fu * (0.7 + 0.6 * pn(x, y, 30, 3, 19)) + lump * 0.16); m["rock"] = far * 0.95
        m["oil"] = far * np.clip(0.5 - 0.6 * fu + lump * 0.9, 0, 1)
        z += np.exp(-((y + 7.4 + wide) / 0.9) ** 2) * 0.22
        g = np.clip(g + 0.35, 0, 1) * (1 - far * 0.9)
    else:
        far = _smooth(-y, 4.5, 9.0); z += far * 0.5 * pn(x, y, 8, 3, 15) + 0.10 * np.exp(-((y - 3.7 + wide) / 0.5) ** 2) + 0.28 * np.exp(-((y - 10.7 + wide) / 0.55) ** 2)
        sn = np.ones_like(x) * 0.80
        for c in (5.35, 6.65, 7.6, 9.0):
            sn -= 0.62 * np.exp(-((y - c + np.sin(x * 2 * PI / 64 * 3 + c) * 0.18 + warp * 0.2) / 0.24) ** 2)
        sn -= 0.42 * np.exp(-(y / 1.25) ** 2) + 0.10 * np.exp(-((y - 2.75) / 0.8) ** 2)
        m["foam"] = np.clip(sn + (pn(x, y, 30, 4, 55) - 0.5) * 0.7, 0, 1)
    m["bal"] = np.maximum(m["bal"], track_bed(z, y, x, warp, 0.0, 0.02))
    m["grass"] = np.clip(g, 0, 1) * (1 - m["road"]) * (1 - 0.92 * m["bal"]) * (1 - m["wet"] * 0.7)
    if biome == "bozkir":       # köy yolunun ortası ve kenarı otlu
        m["grass"] = np.maximum(m["grass"], rd * np.exp(-((y - 7.45) / 0.22) ** 2) * g * 0.9)
    mt = {"kiyi": mat_kiyi, "bogaz": mat_bogaz, "bozkir": mat_bozkir, "kar": mat_kar}[biome]()
    nx, ny = x.shape
    me = bpy.data.meshes.new("land"); me.vertices.add(nx * ny); me.vertices.foreach_set("co", np.stack([x, -y, z], -1).astype(np.float32).ravel())
    idx = np.arange(nx * ny).reshape(nx, ny); fa = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me.loops.add(len(fa) * 4); me.loops.foreach_set("vertex_index", fa.astype(np.int32).ravel())
    me.polygons.add(len(fa)); me.polygons.foreach_set("loop_start", np.arange(0, len(fa) * 4, 4, dtype=np.int32)); me.update(calc_edges=True)
    for nm, ks in (("mA", ("bal", "road", "grass", "rock")), ("mB", ("gravel", "wet", "oil", "foam"))):
        at = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.stack([m[k] for k in ks], -1).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(fa), bool)); me.materials.append(mt)
    new_obj("land", me, ground_coll)

    def H(px, py):
        i, j = int(((px % PER) - X0) / RES), int((py - y0) / RES)
        return float(z[min(max(i, 0), nx - 1), min(max(j, 0), ny - 1)])
    H.m = lambda k, px, py: float(m[k][min(max(int(((px % PER) - X0) / RES), 0), nx - 1), min(max(int((py - y0) / RES), 0), ny - 1)])
    return H


# ------------------------------------------------------------------ serpme
def rep(x, r=1.5):
    """x'in çerçevedeki bütün kopyaları."""
    x = x % PER
    return [q for q in (x - PER, x, x + PER) if X0 + 1.0 < q < X1 - 1.0 or -r < q < PER + r]


def put(name, x, y, z, rot=0.0, scale=1.0, tilt=(0.0, 0.0), part=None, sink=0.0, tint=None):
    out = []
    for q in rep(x):
        o = camp.model(name, q, y, z, rot, scale, tilt, part, sink, ground=True)
        if o is not None:
            out.append(o)
    return out


_PARTS = {}


def parts(name):
    """Modelin ayrı parçaları (ör. tek tek ot kümeleri)."""
    if name not in _PARTS:
        from common import _import_model
        import re
        _PARTS[name] = ["^" + re.escape(o.name) + "$" for o in _import_model(name) if o.type == "MESH"]
    return _PARTS[name]


def scatter(H, name, n, dens, sc_rng, seed, yr=(-13.0, 13.4), tilt=0.12, sink=0.0, split=False):
    """n deneme; dens(x, y) olasılık. split: modelin parçaları tek tek kullanılır."""
    rs = random.Random(seed); c = 0; ps = parts(name) if split else [None]
    for i in range(n):
        x, y = rs.uniform(0, PER), rs.uniform(*yr)
        if rs.random() > dens(x, y):
            continue
        put(name, x, y, H(x, y), rs.uniform(0, 6.28), rs.uniform(*sc_rng), (rs.gauss(0, tilt), rs.gauss(0, tilt)), rs.choice(ps), sink); c += 1
    print("SERP", name, c, flush=True)


def stones(H, ty, n, wd, seed, mat, size=(0.045, 0.095), clear_top=0.0):
    """Tek tek balast taşları."""
    rs = np.random.RandomState(seed)
    x = rs.uniform(0, PER, n); y = ty + rs.normal(0, wd * 0.62, n); k = np.abs(y - ty) < wd * 1.55; x, y = x[k], y[k]
    x = np.concatenate([x, x[x < 5] + PER, x[x > PER - 5] - PER]); y = np.concatenate([y, y[: 0]]) if False else np.concatenate([y, y[(x[:len(y)] < 5)], y[(x[:len(y)] > PER - 5)]])
    base, faces = camp._rock(random.Random(4)); base = np.array(base); n0 = int(k.sum())
    n = len(x); sel = np.concatenate([np.arange(n0), np.nonzero(x[:n0] < 5)[0], np.nonzero(x[:n0] > PER - 5)[0]])
    sz = rs.uniform(*size, n0)[sel]; a = rs.uniform(0, 6.28, n0)[sel]; b_ = rs.uniform(-0.9, 0.9, n0)[sel]; jit = rs.uniform(0.75, 1.25, (n0, 1, 3))[sel]
    v = np.repeat(base[None], n, 0) * jit * sz[:, None, None]
    ca, sa, cb, sb = np.cos(a)[:, None], np.sin(a)[:, None], np.cos(b_)[:, None], np.sin(b_)[:, None]
    X, Y, Z = v[..., 0], v[..., 1], v[..., 2]; X, Z = X * cb - Z * sb, X * sb + Z * cb; X, Y = X * ca - Y * sa, X * sa + Y * ca
    zz = np.array([H(p, q) for p, q in zip(x, y)])
    vs = np.stack([X + x[:, None], -(Y + y[:, None]), Z + (zz + sz * 0.22)[:, None]], -1).reshape(-1, 3).astype(np.float32)
    lv, ls, c = [], [], 0
    for f in faces:
        ls.append(c); lv += list(reversed(f)); c += len(f)
    nl, nb = len(lv), len(base)
    me = bpy.data.meshes.new("stones"); me.vertices.add(len(vs)); me.vertices.foreach_set("co", vs.ravel())
    L = (np.array(lv)[None] + np.arange(n)[:, None] * nb).ravel().astype(np.int32); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L)
    S_ = (np.array(ls)[None] + np.arange(n)[:, None] * nl).ravel().astype(np.int32); me.polygons.add(len(S_)); me.polygons.foreach_set("loop_start", S_); me.update(calc_edges=True)
    me.materials.append(mat); new_obj("stones", me, ground_coll)


def track(M, ty, live=True, seed=12, z0=0.07):
    """Ahşap traversli hat; travers aralığı 0.64 m (64 m'ye tam bölünür)."""
    rs = random.Random(seed); g = Geo("sleepers", M["sleeper"], bevel=0.018, seg=1, coll=ground_coll)
    for i in range(100):
        x = i * 0.64 + 0.32
        if not live and rs.random() < 0.07:
            continue
        dy, dz, a, w = rs.gauss(0, 0.03), rs.gauss(0, 0.007), rs.gauss(0, 0.012 if live else 0.04), rs.uniform(-0.1, 0.1)
        for q in rep(x, 6.0):
            g.use(M["sleeper"]).box(q, ty + dy, z0 - 0.03 + dz, 0.24, 2.45 + w, 0.15, a)
            for s in (-0.75, 0.75):
                g.use(M["rust_dk"]).box(q, ty + s, z0 + 0.052 + dz, 0.16, 0.27, 0.018)
                for u in (-0.11, 0.11):
                    g.cyl((q + 0.03, ty + s + u, z0 + 0.05), (q + 0.03, ty + s + u, z0 + 0.095), 0.016, n=6)
    g.flush()
    g = Geo("rails", M["rail"] if live else M["rust"], coll=ground_coll)
    for s in (-0.75, 0.75):
        camp.rail(g, X0, X1, ty + s, z0 + 0.055, None if live else (lambda x, s=s: (0.03 * math.sin(x * 2 * PI / 64 * 7 + s), 0)))
        for k in range(8):       # cebire (ray eki)
            for q in rep(k * 8.0 + (0.0 if s < 0 else 4.0) + 0.6, 6.0):
                for o in (-1, 1):
                    g.use(M["rust_dk"]).box(q, ty + s + o * 0.028, z0 + 0.055 + 0.07, 0.56, 0.018, 0.075)
                    for u in (-0.2, -0.08, 0.08, 0.2):
                        g.cyl((q + u, ty + s + o * 0.03, z0 + 0.125), (q + u, ty + s + o * 0.06, z0 + 0.125), 0.014, n=6)
        g.use(M["rail"] if live else M["rust"])
    g.flush()


def water(H, sea=-1.55, y0=-19.0, y1=-6.4):
    """Deniz: küçük dalga kabartması, kıyıda köpük. Oyun dalgayı ayrıca canlandırır (maske: nesne indisi 1)."""
    L = Land("sea"); b = L.b
    at = L.attr("sh")[0]; n = L.noise(1.1, 5.0, 0.55); n2 = L.noise(4.5, 5.0, 0.6, 3.0)
    c = b.mix(L.rng(b.math("ADD", at, b.math("MULTIPLY", n, 0.4)), 0.3, 1.1), (0.010, 0.022, 0.028), (0.040, 0.060, 0.054))
    f = L.rng(b.math("ADD", at, b.math("MULTIPLY", b.math("SUBTRACT", n2, 0.5), 1.5)), 0.86, 1.05)
    b.set("Base Color", b.mix(f, c, (0.52, 0.55, 0.55))); b.set("Roughness", L.fmix(f, 0.16, 0.7)); b.set("IOR", 1.33); b.set("Specular IOR Level", 0.4)
    b.bump(b.math("ADD", n, b.math("MULTIPLY", n2, 0.35)), 0.55, 0.16)
    xs = np.arange(X0, X1 + 0.1, 0.2); ys = np.arange(y0, y1, 0.2); x, y = np.meshgrid(xs, ys, indexing="ij"); nx, ny = x.shape
    d = np.array([[H(px, py) for py in ys] for px in xs]); sh = np.clip(1 - (sea - d) / 0.75, 0, 1)
    me = bpy.data.meshes.new("sea"); me.vertices.add(nx * ny); me.vertices.foreach_set("co", np.stack([x, -y, np.full_like(x, sea)], -1).astype(np.float32).ravel())
    idx = np.arange(nx * ny).reshape(nx, ny); fa = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    me.loops.add(len(fa) * 4); me.loops.foreach_set("vertex_index", fa.astype(np.int32).ravel()); me.polygons.add(len(fa)); me.polygons.foreach_set("loop_start", np.arange(0, len(fa) * 4, 4, dtype=np.int32)); me.update(calc_edges=True)
    a_ = me.color_attributes.new("sh", "FLOAT_COLOR", "POINT"); a_.data.foreach_set("color", np.stack([sh] * 4, -1).astype(np.float32).ravel())
    me.materials.append(b.mat); o = new_obj("sea", me, ground_coll); o.pass_index = 1
    return o


def guard_rail(M, H, y, gaps=((21.0, 27.5),), bent=((44.0, 2.4, 0.5),)):
    """W kesitli oto korkuluk: yer yer kopuk, bir yerde çarpılmış."""
    g = Geo("guard", M["galv"], bevel=0.0, coll=ground_coll)
    prof = [(0.0, 0.0), (0.045, 0.035), (0.045, 0.09), (0.0, 0.14), (0.0, 0.17), (0.045, 0.22), (0.045, 0.275), (0.0, 0.31)]

    def off(x):
        dy = dz = 0.0
        for (cx, r, a) in bent:
            q = ((x - cx + 32) % 64 - 32) / r; w = math.exp(-q * q); dy += a * w; dz -= a * 0.35 * w
        return dy, dz
    isgap = lambda x: any(a < x % PER < b for (a, b) in gaps)
    x = X0
    while x < X1:
        if not isgap(x + 0.25):
            a, b_ = off(x), off(x + 0.5)
            for (p, q) in zip(prof[:-1], prof[1:]):
                A_ = [(x, y - p[0] + a[0], 0.42 + p[1] + a[1]), (x + 0.5, y - p[0] + b_[0], 0.42 + p[1] + b_[1]), (x + 0.5, y - q[0] + b_[0], 0.42 + q[1] + b_[1]), (x, y - q[0] + a[0], 0.42 + q[1] + a[1])]
                g.add(A_, [(3, 2, 1, 0)])
        x += 0.5
    for k in range(32):
        for q in rep(k * 2.0 + 0.5, 6.0):
            if not isgap(q):
                a = off(q); g.use(M["rust_dk"]).beam((q, y + 0.06, H(q, y) - 0.1), (q, y + 0.06 + a[0], 0.74 + a[1]), 0.09, 0.06, up=(1, 0, 0))
    g.flush()


# ------------------------------------------------------------------ biyomlar
def mats():
    camp.materials(); M = camp.MAT
    M["rail"] = CK.mat_rail_steel() if hasattr(CK, "mat_rail_steel") else M["steel"]
    M["galv"] = mat_worn("g_galv", (0.24, 0.24, 0.235), ("rusty_metal_04", 1.6, (0.50, 0.40, 0.34)), 0.34, edge=0.1, streak=0.5, rough=0.7, metal=0.2, dirt=0.35, dust=0.3)
    return M


def build(biome):
    M = mats(); H = land(biome); st = mat_stones()
    free = lambda x, y: (1 - H.m("bal", x, y)) * (1 - H.m("road", x, y)) * (1 - 0.8 * H.m("wet", x, y))
    n_st = {"kiyi": 26000, "bogaz": 26000, "bozkir": 23000, "kar": 9000}[biome]
    stones(H, 0.0, n_st, 1.75, 8, st); track(M, 0.0)
    if biome == "kiyi":
        stones(H, -4.2, 13000, 1.65, 9, st); track(M, -4.2, False, 21, 0.045); water(H)
        rock = lambda x, y: H.m("rock", x, y) * (1.0 if y > -11.2 else 0.25)
        scatter(H, "namaqualand_boulder_05", 700, lambda x, y: rock(x, y) * 0.95, (0.55, 1.1), 31, (-10.6, -7.0), 0.6, 0.12)
        scatter(H, "boulder_01", 330, lambda x, y: rock(x, y) * 0.9, (0.40, 0.80), 34, (-10.4, -7.3), 0.6, 0.15)
        scatter(H, "rock_moss_set_01", 150, lambda x, y: rock(x, y) * 0.9, (0.26, 0.46), 35, (-10.8, -7.4), 0.5, 0.2, True)
        scatter(H, "rock_07", 1400, lambda x, y: rock(x, y) * 0.9, (1.0, 3.2), 32, (-10.4, -6.6), 0.6, 0.03)
        gr = lambda x, y: free(x, y) * (0.25 + 0.75 * H.m("grass", x, y)) * (1 - H.m("rock", x, y))
        scatter(H, "grass_medium_01", 7000, lambda x, y: gr(x, y) * 0.75, (1.2, 2.5), 41, (-8.0, 13.6), 0.1, 0.0, True)
        scatter(H, "grass_medium_02", 4200, lambda x, y: gr(x, y) * 0.65, (1.0, 2.0), 42, (-8.0, 13.6), 0.1, 0.0, True)
        scatter(H, "weed_plant_02", 1000, lambda x, y: gr(x, y) * 0.55, (1.5, 3.0), 43, (-8.0, 13.6), 0.1, 0.0, True)
        scatter(H, "nettle_plant", 900, lambda x, y: gr(x, y) * 0.45, (1.8, 3.4), 44, (-8.0, 13.6), 0.1, 0.0, True)
        scatter(H, "grass_medium_02", 260, lambda x, y: 0.55 * H.m("bal", x, y), (0.8, 1.5), 45, (-5.4, -3.0), 0.1, 0.0, True)
        litter(M, H, 50, ("plastic_crate_01", "old_tyre", "trashbag", "metal_jerrycan", "rusted_wheel_rim_01", "vintage_suitcase", "cardboard_box_01"), 16)
        guard_rail(M, H, 10.55)
    elif biome == "bogaz":
        rk = lambda x, y: H.m("gravel", x, y) * (1.0 if y < 0 else 0.0)
        scatter(H, "rock_07", 700, lambda x, y: rk(x, y) * 0.7, (0.6, 2.2), 32, (-7.0, -2.6), 0.5, 0.03)
        scatter(H, "rock_09", 700, lambda x, y: rk(x, y) * 0.7, (0.6, 2.4), 33, (-7.0, -2.6), 0.5, 0.03)
        scatter(H, "boulder_01", 70, lambda x, y: rk(x, y) * 0.6, (0.25, 0.55), 34, (-7.0, -3.6), 0.4, 0.1)
        led = lambda x, y: H.m("rock", x, y) * 0.35 * (1.0 if H(x, y) < 6 else 0)
        for (nm, n, s0, s1, sd) in (("shrub_01", 60, 0.35, 0.8, 51), ("shrub_03", 160, 1.4, 2.4, 52), ("nettle_plant", 260, 2.0, 4.0, 53), ("grass_medium_01", 900, 1.3, 2.6, 54)):
            scatter(H, nm, n, led, (s0, s1), sd, (-8.5, -4.0), 0.15, 0.03, nm.startswith("grass") or nm.startswith("nettle"))
        gr = lambda x, y: free(x, y) * (0.3 + 0.7 * H.m("grass", x, y)) * (1 - H.m("rock", x, y))
        scatter(H, "grass_medium_01", 5200, lambda x, y: gr(x, y) * 0.7, (1.2, 2.6), 41, (-5.0, 13.6), 0.1, 0.0, True)
        scatter(H, "nettle_plant", 1300, lambda x, y: gr(x, y) * 0.5, (2.0, 4.0), 44, (-5.0, 13.6), 0.1, 0.0, True)
        scatter(H, "dry_branches_medium_01", 70, lambda x, y: free(x, y) * 0.5, (0.5, 1.0), 46, (-4.5, 13.4), 0.1, 0.0, True)
        scatter(H, "bark_debris_01", 60, lambda x, y: free(x, y) * 0.5, (0.8, 1.3), 47, (-4.5, 13.4), 0.05)
        parapet(M, H, 10.7)
        litter(M, H, 51, ("old_tyre", "trashbag", "vintage_suitcase", "wooden_crate_01", "metal_jerrycan"), 9)
    elif biome == "bozkir":
        gr = lambda x, y: free(x, y) * (0.25 + 0.75 * H.m("grass", x, y)) * (1 - 0.95 * H.m("rock", x, y))
        scatter(H, "grass_medium_01", 9000, lambda x, y: gr(x, y) * 0.7, (1.2, 2.4), 41, (-9.0, 13.6), 0.1, 0.0, True)
        scatter(H, "grass_medium_02", 5200, lambda x, y: gr(x, y) * 0.7, (1.0, 2.1), 42, (-9.0, 13.6), 0.1, 0.0, True)
        scatter(H, "shrub_02", 80, lambda x, y: gr(x, y) * 0.5, (0.3, 0.6), 43, (-9.0, 13.4), 0.1, 0.02)
        scatter(H, "grass_medium_01", 2600, lambda x, y: H.m("rock", x, y) * (1 - H.m("oil", x, y)) * 0.5, (0.7, 1.4), 47, (-16.0, -7.6), 0.1, 0.0, True)      # anız
        scatter(H, "namaqualand_stones_01", 60, lambda x, y: free(x, y) * 0.6, (0.5, 1.0), 35, (-8.0, 13.4), 0.1, 0.02, True)
        scatter(H, "rock_07", 160, lambda x, y: free(x, y) * 0.5, (0.4, 1.4), 32, (-9.0, 13.4), 0.5, 0.03)
        litter(M, H, 52, ("old_tyre", "rusted_wheel_rim_02", "wooden_crate_02", "metal_jerrycan"), 7)
    else:
        gr = lambda x, y: free(x, y) * (0.2 + 0.8 * H.m("grass", x, y))
        scatter(H, "grass_medium_01", 2400, lambda x, y: gr(x, y) * 0.5, (1.2, 2.4), 41, (-10.0, 13.6), 0.15, 0.03, True)
        scatter(H, "shrub_02", 60, lambda x, y: gr(x, y) * 0.6, (0.3, 0.6), 43, (-10.0, 13.4), 0.1, 0.04)
        scatter(H, "rock_07", 140, lambda x, y: free(x, y) * 0.5, (0.5, 1.6), 32, (-11.0, 13.4), 0.5, 0.05)
        guard_rail(M, H, 10.75, ((8.0, 15.0), (38, 42)), ((52.0, 2.0, 0.4),))
    turn()
    return H


def parapet(M, H, y):
    """Yolun uçurum kenarındaki taş korkuluk bloğu dizisi."""
    rs = random.Random(4); g = Geo("parapet", M["concrete"], bevel=0.03, seg=2, coll=ground_coll)
    for k in range(20):
        x = k * 3.2 + 1.0
        if k in (6, 7, 13):
            continue
        a, dz = rs.gauss(0, 0.03), rs.gauss(0, 0.02)
        for q in rep(x, 6.0):
            g.box(q, y + a, 0.28 + dz, 1.9, 0.42, 0.62, a); g.box(q, y + a, 0.62 + dz, 2.0, 0.5, 0.09, a)
    g.flush()


def litter(M, H, seed, names, n):
    """Kaçanların geride bıraktıkları: hat ile yol arasında ve banketlerde."""
    rs = random.Random(seed); k = 0
    while k < n:
        x, y = rs.uniform(0, PER), rs.choice((rs.uniform(2.0, 4.0), rs.uniform(10.0, 13.0), rs.uniform(-3.0, -2.0)))
        if H.m("road", x, y) > 0.2:
            continue
        put(rs.choice(names), x, y, H(x, y), rs.uniform(0, 6.28), rs.uniform(0.85, 1.05), (rs.gauss(0, 0.15), rs.gauss(0, 0.15)), None, 0.03); k += 1
