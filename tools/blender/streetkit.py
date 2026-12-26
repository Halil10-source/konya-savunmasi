"""Sokak süsleri: yırtık perde, balkona asılmış yardım çarşafı, paslı yağmur borusu."""
import bpy, math, random
import numpy as np
from common import *
import common
from ruinkit import fbm, raw_mesh, raw_box, tube, cyl_obj, put


def _cloth(name, X, Y, Z, keep, mat, uv=None):
    n, k = X.shape; id_ = np.arange(n * k).reshape(n, k)
    F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)[keep]
    used = np.zeros(n * k, bool); used[F.reshape(-1)] = True; re_ = np.cumsum(used) - 1
    o = raw_mesh(name, np.stack([X, Y, Z], -1).reshape(-1, 3)[used], re_[F], mat, None, True)
    if uv is not None and len(o.data.vertices) == int(used.sum()):
        o.data.attributes.new("buv", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([uv[0], uv[1], uv[0] * 0], -1).reshape(-1, 3)[used].astype(np.float32).reshape(-1))
    return o


def _linen(b, v, size, tint):
    """Taranmış keten mavidir: rengi atılır, dokuması kalır, istenen tona boyanır."""
    T = common._tex_layer(b, v, "rough_linen", size, (1.0, 1.0, 1.0), 0.0)
    h = b.node("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = 0.0; h.inputs["Value"].default_value = 1.75
    b.link(T["col"], h.inputs["Color"])
    c = b.mix(1.0, h.outputs[0], tint); c.node.blend_type = "MULTIPLY"; T["col"] = c
    return T


def mat_curtain(name, tint, dirt=0.75):
    """İnce, kirli kumaş: ışığı biraz geçirir, altı çamurlu ve isli."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    b = MB(name); v = common._obj_vec(b)
    T = _linen(b, v, 0.35, tint); D = common._tex_layer(b, v, "dirt", 1.0, (0.36, 0.30, 0.24), 0.0)
    m = b.node("ShaderNodeMapRange", i_From_Min=0.34, i_From_Max=0.62); b.link(b.noise(v, 2.6, 6, 0.65), m.inputs[0])
    b.set("Base Color", b.mix(b.math("MULTIPLY", m.outputs[0], dirt), T["col"], D["col"])); b.set("Roughness", 0.95)
    b.bump(T["h"], 0.4, 0.003)
    return b.mat


def curtain(x0, x1, y, zt, zb, seed, mat):
    """Kornişten sarkan, büzgülü, eteği lime lime olmuş perde; rüzgârla pencereden dışarı savrulmuş."""
    n, k = 90, 150
    U, V = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, k + 1), indexing="ij")
    ph = 6.0 * fbm(U * 1.0, V * 0.8, 1.4, 3, seed)
    fold = np.sin(U * 2 * math.pi * 4.5 + ph * 3.4)
    X = x0 + (x1 - x0) * (U * (1 - 0.30 * V ** 1.4) + 0.10 * V ** 2 * np.sin(seed)) + 0.012 * np.cos(U * 2 * math.pi * 6.5 + ph * 2.2)
    fold = fold * (0.35 + 1.1 * fbm(U * 3.0, V * 0.9, 1.0, 3, seed + 12))
    Y = y + 0.020 * fold * (0.55 + 0.9 * V) + 0.05 * (fbm(U * 2.2, V * 1.6, 1.0, 4, seed + 13) - 0.5) + 0.26 * V ** 2.2 * (0.35 + 0.9 * fbm(U * 1.2, V, 1.0, 3, seed + 2))
    Z = zt - (zt - zb) * V + 0.05 * V ** 2 * np.sin(U * 5 + seed)
    cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (V[:-1, :-1] + V[1:, 1:]) / 2
    hem = 0.62 + 0.52 * fbm(cu * 9, cv * 0.6, 1.0, 5, seed + 5, 0.62)
    rip = np.abs(fbm(cu * 3.2, cv * 0.7, 1.6, 4, seed + 6) - 0.5) < 0.010 + 0.022 * cv ** 2
    hole = fbm(cu * 3, cv * 4, 1.6, 5, seed + 7, 0.6) > 0.70
    return _cloth("curtain", X, Y, Z, (cv < hem) & ~(rip & (cv > 0.25)) & ~hole, mat)


# el yazısı gibi fırçayla: her harf birkaç çizgi (0..1 kutuda)
_GLYPH = {"Y": [[(0, 0), (0.5, 0.48)], [(1, 0.02), (0.5, 0.48), (0.46, 1)]], "A": [[(0.02, 1), (0.48, 0)], [(0.48, 0), (1, 1.02)], [(0.2, 0.64), (0.84, 0.62)]],
          "R": [[(0.08, 1), (0.1, 0)], [(0.1, 0.02), (0.75, 0.06), (0.88, 0.25), (0.7, 0.46), (0.12, 0.5)], [(0.45, 0.5), (0.95, 1.02)]],
          "D": [[(0.08, 0), (0.1, 1)], [(0.05, 0.02), (0.65, 0.1), (0.95, 0.5), (0.65, 0.92), (0.06, 1)]], "I": [[(0.5, 0), (0.48, 1)]],
          "M": [[(-0.12, 1), (0.0, 0)], [(0.0, 0), (0.5, 0.52)], [(0.5, 0.52), (1.0, 0)], [(1.0, 0), (1.14, 1)]]}


def _paint(word, w, h, seed):
    """Boyanmış yazı maskesi (0..1): titrek fırça, kuruyan kıl izi, aşağı akan damlalar."""
    from PIL import Image, ImageDraw, ImageFilter
    rs = random.Random(seed); S = 2
    im = Image.new("L", (w * S, h * S), 0); d = ImageDraw.Draw(im)
    lw = w * 0.80 / len(word); x = w * 0.10
    for ch in word:
        g = 0.62 if ch != "I" else 0.35; oy = rs.uniform(-0.03, 0.03) * h; sk = rs.uniform(-0.05, 0.05)
        for st in _GLYPH[ch]:
            P = []
            for (a, b) in zip(st[:-1], st[1:]):
                for t in np.linspace(0, 1, 14):
                    P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            r0 = rs.uniform(0.040, 0.050) * h
            for (px, py) in P:
                cx, cy = (x + lw * (0.5 - g / 2) + px * g * lw + sk * (0.5 - py) * h) * S, (0.24 * h + oy + py * h * 0.46) * S
                r = r0 * S * rs.uniform(0.86, 1.10); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
            if rs.random() < 0.75:                                       # damla
                px, py = P[-1]; cx, cy = (x + lw * (0.5 - g / 2) + px * g * lw) * S, (0.24 * h + oy + py * h * 0.46) * S; ln = rs.uniform(0.08, 0.26) * h * S; r = 0.011 * h * S
                d.rounded_rectangle([cx - r, cy, cx + r, cy + ln], radius=r, fill=235); d.ellipse([cx - r * 1.4, cy + ln - r * 2, cx + r * 1.4, cy + ln + r], fill=235)
        x += lw
    im = im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(im, np.float32) / 255.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dry = fbm(xx / 60.0, yy / 9.0, 1.0, 4, seed) * 0.6 + fbm(xx / 14.0, yy / 14.0, 1.0, 3, seed + 1) * 0.4
    return a * np.clip((dry - 0.30) * 7 + 0.35, 0.42, 1)


def banner(word, xc, y, zt, w, h, seed):
    """Balkon demirine bağlanmış çarşaf, üstünde kırmızı boyayla yazı; ortası sarkar, alt köşesi sıyrılmıştır."""
    W, H = 900, int(900 * h / w)
    m = _paint(word, W, H, seed)
    im = bpy.data.images.new("banner_%s" % word, W, H, alpha=False, float_buffer=False); im.colorspace_settings.name = "Non-Color"
    px = np.ones((H, W, 4), np.float32); px[..., :3] = m[::-1, :, None]; im.pixels.foreach_set(px.reshape(-1)); im.pack()
    b = MB("banner_%s" % word); v = common._obj_vec(b)
    T = _linen(b, v, 0.5, (0.80, 0.74, 0.62)); D = common._tex_layer(b, v, "dirt", 1.2, (0.42, 0.35, 0.27), 0.0)
    r = b.node("ShaderNodeMapRange", i_From_Min=0.38, i_From_Max=0.66); b.link(b.noise(v, 1.9, 6, 0.65), r.inputs[0])
    col = b.mix(b.math("MULTIPLY", r.outputs[0], 0.82), T["col"], D["col"])
    tx = b.node("ShaderNodeTexImage"); tx.image = im; b.link(b.node("ShaderNodeAttribute", attribute_name="buv").outputs["Vector"], tx.inputs["Vector"])
    col = b.mix(b.math("MULTIPLY", tx.outputs["Color"], 0.92), col, (0.20, 0.016, 0.012))
    b.set("Base Color", col); b.set("Roughness", 0.92); b.bump(T["h"], 0.4, 0.003)
    n, k = 150, 90
    U, V = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, k + 1), indexing="ij")
    sag = 0.075 * np.abs(np.sin(U * math.pi * 4)) ** 0.8                 # dört yerden bağlı: araları sarkar
    fold = 0.030 * np.sin(U * 21 + 4 * fbm(U, V, 1.0, 3, seed)) * (0.35 + V) + 0.05 * (fbm(U * 3, V * 1.4, 1.0, 4, seed + 3) - 0.5)
    X = xc - w / 2 + w * U + 0.02 * np.sin(V * 5 + seed) * V; Y = y + 0.03 + fold + 0.10 * V ** 2
    Z = zt - sag * (1 - V) - h * V * (1 + 0.05 * np.sin(U * 4 + 1)) + 0.20 * np.clip((U - 0.80) / 0.2, 0, 1) ** 1.5 * V ** 2
    cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (V[:-1, :-1] + V[1:, 1:]) / 2
    keep = (cv < 1.03 - 0.16 * fbm(cu * 10, cv, 1.0, 5, seed + 4)) & ~((np.abs(cu - 0.31 - 0.02 * np.sin(cv * 9)) < 0.006) & (cv > 0.70))
    _cloth("banner", X, Y, Z, keep, b.mat, (U, 1 - V))
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):                                # iple bağ
        xx = xc - w / 2 + w * t
        tube("knot", [(xx, y + 0.05, zt - 0.02), (xx + 0.01, y - 0.02, zt + 0.045), (xx - 0.01, y - 0.05, zt - 0.02), (xx + 0.03, y + 0.05, zt - 0.10)], 0.006, bpy.data.materials["st_rope"] if "st_rope" in bpy.data.materials else mat_simple("st_rope", (0.16, 0.13, 0.09), 0.95))


def drainpipe(x, y, zt, zb, mat, seed, broken=True):
    """Cephe derzinden inen teneke yağmur borusu: kelepçeli, eklemli; bir parçası kopup yana yatmış."""
    rs = random.Random(seed); r = 0.052
    raw_box(x, y + 0.04, zt, 0.24, 0.17, 0.20, mat, bev=0.02)
    z = zt; k = 0
    while z > zb + 0.3:
        ln = min(rs.uniform(1.0, 1.5), z - zb)
        dx = rs.uniform(-0.012, 0.012)
        if broken and k == 2:                                            # sarkan parça
            tube("pipe", [(x, y + 0.06, z), (x + 0.10, y + 0.16, z - ln * 0.5), (x + 0.24, y + 0.26, z - ln * 0.95)], r, mat)
        else:
            cyl_obj("pipe", x + dx, y + 0.06, z - ln / 2, r, ln, mat, "z", seg=20)
            cyl_obj("pipej", x + dx, y + 0.06, z - 0.03, r + 0.010, 0.07, mat, "z", seg=20, bev=0.005)
            raw_box(x + dx, y + 0.045, z - ln * 0.45, 0.15, 0.10, 0.028, mat, bev=0.004)
        z -= ln; k += 1
    if zb < 0.6:
        tube("pipe", [(x, y + 0.06, zb + 0.05), (x + 0.01, y + 0.10, zb - 0.06), (x + 0.02, y + 0.24, zb - 0.12)], r, mat)


def lathe(name, x, y, prof, mat, seg=48, flute=None, lean=(0.0, 0.0)):
    """Döküm gövde: (yarıçap, yükseklik) kesiti döndürülür. flute: (z0, z1, sayı, derinlik) oluklu bölüm."""
    P = np.array(prof, float); a = np.linspace(0, 2 * math.pi, seg + 1)
    A_, R_ = np.meshgrid(a, P[:, 0], indexing="ij"); Z = np.broadcast_to(P[:, 1], A_.shape)
    R_ = R_.copy()
    if flute:
        w = np.clip((Z - flute[0]) / 0.05, 0, 1) * np.clip((flute[1] - Z) / 0.05, 0, 1)
        R_ *= 1 - flute[3] * w * np.abs(np.sin(A_ * flute[2] / 2)) ** 0.7
    X = x + R_ * np.cos(A_) + lean[0] * Z; Y = y + R_ * np.sin(A_) + lean[1] * Z
    n, k = A_.shape; id_ = np.arange(n * k).reshape(n, k)
    F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4)
    return raw_mesh(name, np.stack([X, Y, Z], -1).reshape(-1, 3), F, mat, None, True)


def _densify(prof, step=0.03):
    out = [prof[0]]
    for a, b in zip(prof[:-1], prof[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        out += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(1, n + 1)]
    return out


def street_lantern(x, y, mat, glow, glass, lean=(0.012, -0.02)):
    """Eski döküm sokak feneri: basamaklı kaide, oluklu gövde, kıvrımlı iki kol, altıgen camlı fener. Biri kırık, ucu sarkmış."""
    base = [(0.235, 0.0), (0.235, 0.05), (0.21, 0.07), (0.205, 0.16), (0.185, 0.19), (0.165, 0.42), (0.178, 0.45), (0.178, 0.49), (0.135, 0.53), (0.105, 0.72), (0.118, 0.75), (0.118, 0.79), (0.082, 0.83)]
    shaft = [(0.082, 0.83), (0.060, 3.10), (0.082, 3.13), (0.082, 3.18), (0.056, 3.21), (0.050, 3.62), (0.092, 3.68), (0.098, 3.76), (0.060, 3.82), (0.040, 3.92), (0.055, 3.97), (0.045, 4.04), (0.012, 4.16), (0.0, 4.20)]
    lathe("lampbase", x, y, _densify(base), mat, 60, (0.18, 0.42, 16, 0.10), lean)
    lathe("lamppost", x, y, _densify(shaft), mat, 60, (0.86, 3.05, 12, 0.16), lean)
    raw_box(x + 0.10, y + 0.0, 0.22, 0.10, 0.12, 0.18, mat, bev=0.01)                      # kablo kapağı
    tx, ty = x + lean[0] * 3.7, y + lean[1] * 3.7
    out = []
    for k, s in enumerate((-1, 1)):
        drop = 0.0 if k == 0 else -0.10
        P = [(tx, ty + s * 0.05, 3.70), (tx, ty + s * 0.20, 3.86), (tx, ty + s * 0.40, 3.90 + drop * 0.5), (tx, ty + s * 0.52, 3.80 + drop)]
        tube("larm", P, 0.020, mat)
        q = np.linspace(0, 1.55 * 2 * math.pi, 40); r = 0.085 * (1 - q / q[-1] * 0.75)            # kıvrım süs
        tube("lscroll", [(tx, ty + s * (0.20 + r_ * math.cos(a)), 3.755 + r_ * math.sin(a)) for a, r_ in zip(q, r)], 0.010, mat, bez=False)
        cx, cy, cz = tx + (0.0 if k == 0 else 0.03), ty + s * 0.52, 3.72 + drop                # fener
        til = 0.0 if k == 0 else 0.22
        def T(px, py, pz):
            return (cx + px, cy + py * math.cos(til) - pz * math.sin(til) * s, cz + pz * math.cos(til) + py * math.sin(til) * s)
        rt, rb, h = 0.155, 0.095, 0.34
        hx = [(math.cos(math.pi / 3 * i + 0.5), math.sin(math.pi / 3 * i + 0.5)) for i in range(7)]
        for i in range(6):
            tube("lfr", [T(hx[i][0] * rt, hx[i][1] * rt, 0), T(hx[i][0] * rb, hx[i][1] * rb, -h)], 0.008, mat, bez=False)
            if k == 0 or i in (1, 4):
                g = [T(hx[i][0] * rt, hx[i][1] * rt, 0), T(hx[i + 1][0] * rt, hx[i + 1][1] * rt, 0), T(hx[i + 1][0] * rb, hx[i + 1][1] * rb, -h), T(hx[i][0] * rb, hx[i][1] * rb, -h)]
                if k == 1:
                    g[2] = tuple((np.array(g[1]) + np.array(g[2])) / 2)
                raw_mesh("lglass", g, [(0, 1, 2, 3)], glass)
        for (r_, z_) in ((rt, 0), (rb, -h)):
            tube("lring", [T(a * r_, b * r_, z_) for (a, b) in hx], 0.010, mat, bez=False)
        V = [T(a * rt * 1.18, b * rt * 1.18, 0.005) for (a, b) in hx[:6]] + [T(a * 0.05, b * 0.05, 0.13) for (a, b) in hx[:6]] + [T(0, 0, 0.20)]
        raw_mesh("lcap", V, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)], mat)
        raw_mesh("lcup", [T(a * rb, b * rb, -h) for (a, b) in hx[:6]] + [T(0, 0, -h - 0.09)], [(i, (i + 1) % 6, 6) for i in range(6)], mat)
        if k == 0:
            o = lathe("lbulb", cx, cy, [(0.0, cz - 0.27), (0.03, cz - 0.255), (0.042, cz - 0.21), (0.036, cz - 0.16), (0.018, cz - 0.12), (0.018, cz - 0.04)], glow, 20)
            out.append((cx, cy, cz - 0.2))
    return out


def scrap_paper(rs, mat, coll):
    """Buruşmuş, köşesi kıvrık, kenarı yırtık gazete/evrak yaprağı (orijinde; put ile yerleştirilir)."""
    sd = rs.randrange(10 ** 6); w, h = rs.choice(((0.21, 0.29), (0.30, 0.40), (0.15, 0.21)))
    U, V = np.meshgrid(np.linspace(-0.5, 0.5, 15), np.linspace(-0.5, 0.5, 19), indexing="ij")
    cr = np.abs(fbm(U * 3, V * 3, 1.5, 3, sd) - 0.5) * 0.10 + 0.10 * np.clip(np.abs(U + V * rs.choice((-1, 1))) - rs.uniform(0.45, 0.75), 0, 1) ** 1.3
    X = U * w * (1 - 0.12 * fbm(V * 2, U, 1.4, 2, sd + 1)); Y = V * h * (1 - 0.15 * fbm(U * 2, V, 1.4, 2, sd + 2)); Z = 0.004 + cr * rs.uniform(0.35, 1.0)
    cu, cv = (U[:-1, :-1] + U[1:, 1:]) / 2, (V[:-1, :-1] + V[1:, 1:]) / 2
    keep = np.maximum(np.abs(cu), np.abs(cv)) < 0.36 + 0.26 * fbm(cu * 5, cv * 5, 1.5, 3, sd + 3)
    if rs.random() < 0.35:                                               # yarısı yırtık
        keep &= cu + 0.25 * (fbm(cv * 6, cu, 1.4, 3, sd + 4) - 0.5) < rs.uniform(0.0, 0.3)
    if not keep.any():
        keep[:] = True
    o = _cloth("paper", X, Y, Z, keep, mat)
    if coll is not None:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    return o
