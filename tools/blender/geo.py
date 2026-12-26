"""Üs sahnesi ve tren için geometri biriktirici ve yıpranmış malzemeler (camp.py, train.py, build_back.py).

Geo: çok sayıda parçayı (perçin, boru, levha, tahta) tek ağda toplar. Koordinatlar METRE ve oyunun yerel yönünde:
x raylar boyunca (ekranda sağa), y kameraya doğru, z yukarı. flush() Blender nesnesine çevirir (y ters döner).
Malzemeler taranmış dokulardan kurulur; kenar aşınması (Bevel düğümü), oyuk kiri (AO) ve dikey akıntı maskeleri eklenir."""
import math, random
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler
from common import *

PI = math.pi
V3 = Vector


def P(x, y, z=0.0):
    """Yerel metre -> Blender konumu (sahne dönüşünden önce)."""
    return Vector((x, -y, z))


def rot_z(a):
    return Matrix.Rotation(a, 3, "Z")


def frame(d, up=None):
    """d doğrultusunu z ekseni yapan dönüş."""
    d = Vector(d).normalized()
    u = Vector(up) if up is not None else (Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0)))
    x = u.cross(d).normalized()
    y = d.cross(x)
    return Matrix((x, y, d)).transposed()


class Geo:
    def __init__(self, name, mat, bevel=0.0, seg=2, coll=None, parent=None, sharp=35.0, sub=0):
        self.name, self.mat, self.bevel, self.seg = name, mat, bevel, seg
        self.coll, self.parent, self.sharp, self.sub = coll, parent, sharp, sub
        self.v, self.f, self.mi, self.mats = [], [], [], [mat]
        self.cur = 0
        self.T = None          # etkin dönüşüm (4x4) : tüm eklemelere uygulanır

    def use(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        self.cur = self.mats.index(mat)
        return self

    def add(self, verts, faces):
        n = len(self.v)
        if self.T is not None:
            verts = [self.T @ Vector(p) for p in verts]
        self.v.extend((p[0], p[1], p[2]) for p in verts)
        self.f.extend(tuple(i + n for i in f) for f in faces)
        self.mi.extend([self.cur] * len(faces))
        return self

    def box(self, cx, cy, cz, sx, sy, sz, R=None, taper=1.0):
        """Merkez + boyut (m). R: 3x3 dönüş ya da z açısı. taper: üst yüz oranı."""
        if isinstance(R, (int, float)):
            R = rot_z(R)
        vs = []
        for z in (-0.5, 0.5):
            k = taper if z > 0 else 1.0
            for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                p = Vector((x * sx * k, y * sy * k, z * sz))
                if R is not None:
                    p = R @ p
                vs.append((cx + p.x, cy + p.y, cz + p.z))
        return self.add(vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def beam(self, p0, p1, w, h, up=(0, 0, 1)):
        """İki nokta arası dikdörtgen kesitli kiriş (w yanal, h yukarı doğrultuda)."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        F = frame(d, up)          # x: yanal, y: yukarı
        c = (p0 + p1) / 2
        L = d.length
        vs = []
        for z in (-0.5, 0.5):
            for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                q = c + F @ Vector((x * w, y * h, z * L))
                vs.append(tuple(q))
        return self.add(vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def cyl(self, p0, p1, r0, r1=None, n=14, cap=True):
        r1 = r0 if r1 is None else r1
        p0, p1 = Vector(p0), Vector(p1)
        F = frame(p1 - p0)
        vs, fs = [], []
        for i in range(n):
            a = 2 * PI * i / n
            e = F @ Vector((math.cos(a), math.sin(a), 0))
            vs.append(tuple(p0 + e * r0)); vs.append(tuple(p1 + e * r1))
        for i in range(n):
            j = (i + 1) % n
            fs.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        if cap:
            fs.append(tuple(2 * i + 1 for i in range(n)))
            fs.append(tuple(2 * i for i in reversed(range(n))))
        return self.add(vs, fs)

    def lathe(self, org, axis, prof, n=32, a0=0.0, a1=2 * PI, close=True):
        """prof: [(s eksen boyunca, r)], tam ya da kısmi dönel yüzey."""
        org = Vector(org)
        F = frame(axis)
        full = abs(a1 - a0 - 2 * PI) < 1e-6
        m_ = n if full else n + 1
        vs, fs = [], []
        for (s, r) in prof:
            for i in range(m_):
                a = a0 + (a1 - a0) * i / n
                vs.append(tuple(org + F @ Vector((math.cos(a) * r, math.sin(a) * r, s))))
        for k in range(len(prof) - 1):
            for i in range(n):
                j = (i + 1) % m_ if full else i + 1
                fs.append((k * m_ + i, k * m_ + j, (k + 1) * m_ + j, (k + 1) * m_ + i))
        if close and full:
            if prof[0][1] > 1e-6:
                fs.append(tuple(reversed(range(m_))))
            if prof[-1][1] > 1e-6:
                fs.append(tuple((len(prof) - 1) * m_ + i for i in range(m_)))
        return self.add(vs, fs)

    def tube(self, pts, r, n=8, cap=True):
        """Yol boyunca boru."""
        pts = [Vector(p) for p in pts]
        vs, fs = [], []
        F = None
        N = len(pts)
        for k, p in enumerate(pts):
            d = (pts[min(k + 1, N - 1)] - pts[max(k - 1, 0)])
            if F is None:
                F = frame(d)
            else:
                z = d.normalized(); x = F.col[0] - z * F.col[0].dot(z)
                x = x.normalized() if x.length > 1e-5 else frame(d).col[0]
                F = Matrix((x, z.cross(x), z)).transposed()
            rr = r[k] if isinstance(r, (list, tuple)) else r
            for i in range(n):
                a = 2 * PI * i / n
                vs.append(tuple(p + F @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0))))
        for k in range(N - 1):
            for i in range(n):
                j = (i + 1) % n
                fs.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
        if cap:
            fs.append(tuple(reversed(range(n))))
            fs.append(tuple((N - 1) * n + i for i in range(n)))
        return self.add(vs, fs)

    def ball(self, c, r, n=10, m_=6, sq=(1, 1, 1), R=None):
        vs, fs = [], []
        c = Vector(c)
        for k in range(m_ + 1):
            t = PI * k / m_
            for i in range(n):
                a = 2 * PI * i / n
                p = Vector((math.sin(t) * math.cos(a) * r * sq[0], math.sin(t) * math.sin(a) * r * sq[1], math.cos(t) * r * sq[2]))
                if R is not None:
                    p = R @ p
                vs.append(tuple(c + p))
        for k in range(m_):
            for i in range(n):
                j = (i + 1) % n
                fs.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j))
        return self.add(vs, fs)

    def rivet(self, p, nrm, r=0.02, h=None):
        F = frame(nrm); p = Vector(p); h = h or r * 0.7
        vs = []
        for (rr, z) in ((r, 0.0), (r * 0.72, h * 0.75)):
            for i in range(6):
                a = PI / 3 * i
                vs.append(tuple(p + F @ Vector((math.cos(a) * rr, math.sin(a) * rr, z))))
        vs.append(tuple(p + F @ Vector((0, 0, h))))
        fs = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)]
        return self.add(vs, fs)

    def rivets(self, p0, p1, step, nrm, r=0.02):
        p0, p1 = Vector(p0), Vector(p1)
        n = max(1, int(round((p1 - p0).length / step)))
        for i in range(n + 1):
            self.rivet(p0.lerp(p1, i / n), nrm, r)
        return self

    def poly(self, pts, d, mat=None):
        """Düzlemsel çokgeni d vektörü kadar kalınlaştır (levha). pts sırası d'ye göre saat yönü tersi."""
        d = Vector(d)
        n = len(pts)
        vs = [tuple(Vector(p)) for p in pts] + [tuple(Vector(p) + d) for p in pts]
        fs = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            fs.append((i, j, n + j, n + i))
        return self.add(vs, fs)

    def grid(self, fn, nu, nv):
        """fn(u, v) -> nokta; u, v 0..1 : tek yüzeyli örtü (branda, bükük sac)."""
        vs = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
        fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
        return self.add(vs, fs)

    def flush(self, solid=0.0):
        if not self.v:
            return None
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([(x, -y, z) for (x, y, z) in self.v], [], [tuple(reversed(f)) for f in self.f])
        for mt in self.mats:
            me.materials.append(mt)
        me.polygons.foreach_set("material_index", self.mi)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
        me.set_sharp_from_angle(angle=math.radians(self.sharp))
        o = new_obj(self.name, me, self.coll or props_coll)
        if self.parent is not None:
            o.parent = self.parent
        if solid:
            md = o.modifiers.new("so", "SOLIDIFY"); md.thickness = solid; md.offset = 0
        if self.sub:
            md = o.modifiers.new("ss", "SUBSURF"); md.levels = self.sub; md.render_levels = self.sub
        if self.bevel:
            md = o.modifiers.new("bv", "BEVEL"); md.width = self.bevel; md.segments = self.seg
            md.limit_method = "ANGLE"; md.angle_limit = math.radians(40)
        return o


def cable(p0, p1, sag, r=0.011, mat=None, n=18, coll=None, parent=None):
    """Sarkan kablo/ip (yerel metre)."""
    p0, p1 = Vector(p0), Vector(p1)
    g = Geo("cable", mat, coll=coll, parent=parent)
    pts = []
    for k in range(n):
        t = k / (n - 1)
        p = p0.lerp(p1, t); p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    g.tube(pts, r, 6)
    g.flush()
    return pts


# ------------------------------------------------------------------ malzemeler
def _tex(b, vec, asset, size, tint=(1, 1, 1), rot=0.0, sharp=True):
    from common import _tex_layer
    return _tex_layer(b, vec, asset, size, tint, rot)


def _rng(b, v, a, c, lo=0.0, hi=1.0):
    nd = b.node("ShaderNodeMapRange")
    nd.inputs["From Min"].default_value = a; nd.inputs["From Max"].default_value = c
    nd.inputs["To Min"].default_value = lo; nd.inputs["To Max"].default_value = hi
    b.link(v, nd.inputs[0])
    return nd.outputs[0]


def _mixf(b, f, a, c):
    nd = b.node("ShaderNodeMix", data_type="FLOAT")
    for i, v in ((0, f), (2, a), (3, c)):
        if isinstance(v, (int, float)):
            nd.inputs[i].default_value = v
        else:
            b.link(v, nd.inputs[i])
    return nd.outputs[0]


def edge_mask(b, radius=0.02):
    """Bevel düğümüyle dış kenar aşınması (0..1)."""
    bv = b.node("ShaderNodeBevel", samples=2); bv.inputs["Radius"].default_value = radius
    gn = b.node("ShaderNodeNewGeometry")
    d = b.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    b.link(bv.outputs[0], d.inputs[0]); b.link(gn.outputs["Normal"], d.inputs[1])
    return _rng(b, d.outputs["Value"], 0.99, 0.86)


def ao_mask(b, dist=0.18):
    ao = b.node("ShaderNodeAmbientOcclusion", samples=2); ao.inputs["Distance"].default_value = dist
    return _rng(b, ao.outputs["AO"], 0.95, 0.35)


def streak_noise(b, vec, scale=3.0, stretch=0.12):
    mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, stretch)
    b.link(vec, mp.inputs["Vector"])
    return b.noise(mp.outputs[0], scale, 5.0, 0.62)


def mat_worn(name, base, under=("rusty_metal_02", 1.2, (0.75, 0.6, 0.5)), amount=0.35, edge=0.5, ao=0.35, streak=0.35, scale=1.6,
             rough=0.5, metal=0.0, under_metal=0.1, under_rough=0.92, dirt=0.35, dirt_col=(0.05, 0.042, 0.035), bump=0.5, edge_r=0.018, soft=0.07, dust=0.0, coat=0.0):
    """Boyalı/çıplak metal: base = renk (r,g,b) ya da (asset, boyut, ton); altından under dokusu (pas) kenarlarda,
    oyuklarda ve akıntı çizgilerinde görünür. amount 0..1: pas oranı."""
    b = MB(name)
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    n1 = b.noise(vec, scale, 8.0, 0.65)
    if isinstance(base[0], str):
        L = _tex(b, vec, *base)
        col, h0, r0 = L["col"], L["h"], b.math("MULTIPLY", L["rough"], rough / 0.6)
    else:
        nv = b.noise(vec, scale * 3.3, 4.0, 0.6)
        col = b.mix(_rng(b, nv, 0.35, 0.7), tuple(c * 0.72 for c in base), tuple(min(1, c * 1.22) for c in base))
        h0 = b.noise(vec, 22, 3.0)
        r0 = _rng(b, nv, 0.2, 0.8, rough - 0.1, rough + 0.14)
    U = _tex(b, vec, *under)
    # pas tek renk turuncu olmasın: doygunluk kısılır, büyük lekelerle koyu kahveye kayar
    hs = b.node("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.74; b.link(U["col"], hs.inputs["Color"])
    g_ = b.mix(1.0, hs.outputs[0], b.ramp(b.noise(vec, scale * 1.9, 6.0, 0.68), [(0.36, (0.36, 0.33, 0.33)), (0.52, (0.72, 0.66, 0.63)), (0.68, (1.05, 0.98, 0.92))])); g_.node.blend_type = "MULTIPLY"
    U["col"] = g_
    st = streak_noise(b, vec)
    m = b.math("ADD", b.math("MULTIPLY", n1, 1.0), b.math("MULTIPLY", b.math("SUBTRACT", st, 0.5), streak))
    ed = edge_mask(b, edge_r)
    am = ao_mask(b)
    m = b.math("ADD", m, b.math("MULTIPLY", ed, edge * 0.45))
    m = b.math("ADD", m, b.math("MULTIPLY", am, ao * 0.4))
    m = b.math("ADD", m, b.math("MULTIPLY", b.math("SUBTRACT", U["h"], 0.5), 0.16))
    # gürültü ~0.5 ortalamalı: amount arttıkça eşik düşer
    th = 0.80 - 0.55 * amount
    mask = _rng(b, m, th - soft, th + soft)
    c = b.mix(mask, col, U["col"])
    # kir: oyuklarda ve altta toplanan koyu yağ/kurum
    dm = b.math("MINIMUM", b.math("ADD", b.math("MULTIPLY", am, 0.9), b.math("MULTIPLY", _rng(b, st, 0.5, 0.75), 0.5)), 1.0)
    c = b.mix(b.math("MULTIPLY", dm, dirt), c, dirt_col)
    if dust > 0:      # üst yüzlerde toz/kül
        gn = b.node("ShaderNodeNewGeometry"); sp = b.node("ShaderNodeSeparateXYZ"); b.link(gn.outputs["Normal"], sp.inputs[0])
        up = b.math("MULTIPLY", _rng(b, sp.outputs[2], 0.35, 0.95), _rng(b, n1, 0.35, 0.6))
        c = b.mix(b.math("MULTIPLY", up, dust), c, (0.23, 0.205, 0.17))
    b.set("Base Color", c)
    b.set("Roughness", b.math("MINIMUM", _mixf(b, mask, r0, under_rough), 1.0))
    b.set("Metallic", _mixf(b, mask, metal, under_metal))
    if coat:
        b.set("Coat Weight", coat)
    h = b.math("ADD", _mixf(b, mask, b.math("MULTIPLY", h0, 0.35), b.math("MULTIPLY", U["h"], 1.0)), b.math("MULTIPLY", mask, -0.25))
    b.bump(h, bump, 0.012)
    return b.mat


def mat_steel(name, col=(0.42, 0.42, 0.43), rough=0.34, stain=0.35, bump=0.15):
    """İşlenmiş/yeni çelik: ince çizikler, yağ lekesi, yer yer yüzey pası."""
    b = MB(name)
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    mp = b.node("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 2.0, 40.0); b.link(vec, mp.inputs["Vector"])
    sc_ = b.noise(mp.outputs[0], 3.0, 4.0)
    n = b.noise(vec, 2.6, 6.0, 0.6)
    c = b.mix(_rng(b, sc_, 0.3, 0.7), tuple(x * 0.75 for x in col), col)
    c = b.mix(b.math("MULTIPLY", _rng(b, n, 0.5, 0.68), stain), c, (0.16, 0.075, 0.035))
    c = b.mix(b.math("MULTIPLY", ao_mask(b), 0.6), c, (0.02, 0.018, 0.016))
    b.set("Base Color", c); b.set("Metallic", 0.95)
    b.set("Roughness", _rng(b, n, 0.3, 0.7, rough - 0.08, rough + 0.2))
    b.bump(sc_, bump, 0.003)
    return b.mat


def mat_cloth(name, col, asset="hessian_230", size=0.35, dirt=0.5, stain=(0.10, 0.075, 0.05), rough=0.95, sub=0.0, bump=0.6, folds=0.0):
    """Branda, battaniye, çadır bezi: dokuma, lekeler, etekte çamur."""
    b = MB(name)
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    if has_tex(asset):
        L = _tex(b, vec, asset, size, (1, 1, 1))
        g = b.node("ShaderNodeRGBToBW"); b.link(L["col"], g.inputs[0])
        k = _rng(b, g.outputs[0], 0.1, 0.75, 0.62, 1.2)
        h = L["h"]
    else:
        k = b.noise(vec, 60, 2.0); h = k
    cn = b.node("ShaderNodeVectorMath", operation="SCALE"); cn.inputs[0].default_value = col
    b.link(k, cn.inputs["Scale"])
    n = b.noise(vec, 1.3, 7.0, 0.65); st = streak_noise(b, vec, 2.2, 0.2)
    c = b.mix(b.math("MULTIPLY", _rng(b, n, 0.42, 0.72), dirt), cn.outputs[0], stain)
    c = b.mix(b.math("MULTIPLY", _rng(b, st, 0.55, 0.75), dirt * 0.6), c, tuple(x * 0.5 for x in stain))
    c = b.mix(b.math("MULTIPLY", ao_mask(b, 0.3), 0.5), c, (0.02, 0.016, 0.012))
    b.set("Base Color", c); b.set("Roughness", rough)
    if sub:
        b.set("Subsurface Weight", sub); b.bsdf.inputs["Subsurface Radius"].default_value = (0.05, 0.04, 0.03)
    hh = b.math("MULTIPLY", h, 0.5)
    if folds:
        hh = b.math("ADD", hh, b.math("MULTIPLY", b.noise(vec, 3.5, 3.0, 0.5), folds))
    b.bump(hh, bump, 0.012)
    return b.mat


def mat_wood(name, asset, size=1.2, tint=(1, 1, 1), dirt=0.4, moss=0.0, rand=0.25, bump=0.8, paint=None, paint_amt=0.5):
    """Eski tahta: tarama dokusu + kir, istenirse dökülmüş boya katmanı."""
    b = MB(name)
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    L = _tex(b, vec, asset, size, tint)
    n = b.noise(vec, 1.7, 7.0, 0.65)
    isl = b.node("ShaderNodeNewGeometry").outputs["Random Per Island"]          # her tahta ayrı yaşlanmış
    k_ = b.math("ADD", 1.0 - rand * 0.62, b.math("MULTIPLY", isl, rand * 1.24))
    c = b.mix(1.0, L["col"], k_); c.node.blend_type = "MULTIPLY"
    if paint:
        paint = b.mix(b.math("FRACT", b.math("MULTIPLY", isl, 7.31)), tuple(x * (1 - rand * 0.55) for x in paint), tuple(x * (1 + rand * 0.30) + 0.03 * rand for x in paint))
        n = b.math("ADD", n, b.math("MULTIPLY", b.math("SUBTRACT", b.math("FRACT", b.math("MULTIPLY", isl, 13.7)), 0.5), rand * 0.22))
        m = b.math("ADD", n, b.math("MULTIPLY", b.math("SUBTRACT", L["h"], 0.5), 0.35))
        m = b.math("SUBTRACT", m, b.math("MULTIPLY", edge_mask(b, 0.02), 0.3))
        th = 0.25 + 0.5 * (1 - paint_amt)
        c = b.mix(_rng(b, m, th - 0.03, th + 0.03), c, b.mix(_rng(b, b.noise(vec, 3.1, 6.0, 0.66), 0.35, 0.68), b.mix(0.42, paint, (0.05, 0.04, 0.032)), paint))
    c = b.mix(b.math("MULTIPLY", _rng(b, streak_noise(b, vec, 2.0, 0.2), 0.5, 0.75), dirt), c, (0.05, 0.04, 0.03))
    c = b.mix(b.math("MULTIPLY", ao_mask(b, 0.15), 0.7), c, (0.015, 0.012, 0.01))
    if moss:
        c = b.mix(b.math("MULTIPLY", _rng(b, b.noise(vec, 0.9, 6), 0.55, 0.7), moss), c, (0.07, 0.085, 0.03))
    b.set("Base Color", c)
    b.set("Roughness", b.math("MINIMUM", b.math("MULTIPLY", L["rough"], 1.05), 1.0))
    b.bump(L["h"], bump, 0.014)
    return b.mat


def mat_flat(name, col, rough=0.7, metal=0.0, emit=0.0, var=0.25, scale=8.0):
    b = MB(name)
    vec = b.node("ShaderNodeTexCoord").outputs["Object"]
    c = b.mix(_rng(b, b.noise(vec, scale, 5), 0.35, 0.65), tuple(x * (1 - var) for x in col), tuple(min(1, x * (1 + var)) for x in col))
    b.set("Base Color", c); b.set("Roughness", rough); b.set("Metallic", metal)
    if emit:
        b.set("Emission Color", col); b.set("Emission Strength", emit)
    return b.mat
