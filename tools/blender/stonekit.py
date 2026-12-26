"""Gar duvarı: tek tek yontma taş. Yüz, 2 cm'lik kabartma ağıdır: ince derzler, pahlı ve ton ton taşlar, kopmuş köşeler,
kurşun oyukları, top oyuklarında taşların arkasından çıkan moloz örgü. Kırık üst kenar taş taş basamaklanır; hiçbir
delik kâğıt gibi kesilip karanlığa açılmaz. Ölçüler metre, eksenler ruinkit ile aynı (y izleyiciye)."""
import bpy, bmesh, math, random
import numpy as np
from common import *
import common
from ruinkit import fbm, raw_mesh, wall_x, wall_y


def smooth(e0, e1, q):
    t = np.clip((q - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ malzeme
def mat_stone(name="sk_stone", tint=(0.60, 0.54, 0.45), wall=True):
    """Yontma taş. wall: köşe nitelikleri (tone, core, cav, wet) kullanılır; yoksa tek parça söve/denizlik taşı."""
    b = MB(name)
    vec = common._obj_vec(b)
    at = lambda n: b.node("ShaderNodeAttribute", attribute_name=n)
    if wall:
        off = b.node("ShaderNodeVectorMath", operation="ADD"); b.link(vec, off.inputs[0]); b.link(at("blk").outputs["Vector"], off.inputs[1]); v2 = off.outputs[0]
    else:
        v2 = vec
    T = common._tex_layer(b, v2, "sandstone_cracks", 1.5, (1, 1, 1), 0.2)
    hs = b.node("ShaderNodeHueSaturation", i_Saturation=0.30, i_Value=0.95); b.link(T["col"], hs.inputs["Color"])
    col = b.mix(1.0, hs.outputs[0], tint); col.node.blend_type = "MULTIPLY"
    h = T["h"]
    # her taşın içinde yumuşak ton dalgası ve gözenek
    n1 = b.noise(v2, 2.2, 6, 0.65)
    col = b.mix(b.math("MULTIPLY", n1, 0.55), col, b.mix(0.5, col, (0.16, 0.14, 0.115)))
    pit = b.node("ShaderNodeMapRange", i_From_Min=0.62, i_From_Max=0.74); b.link(b.noise(v2, 26.0, 3, 0.6), pit.inputs[0])
    col = b.mix(b.math("MULTIPLY", pit.outputs[0], 0.4), col, (0.10, 0.085, 0.07))
    if wall:
        c2 = b.mix(1.0, col, at("tone").outputs["Color"]); c2.node.blend_type = "MULTIPLY"; col = c2
        C = common._tex_layer(b, vec, "byzantine_stone_wall", 1.7, (0.62, 0.56, 0.48), 0.0)
        core = at("core").outputs["Fac"]
        col = b.mix(core, col, C["col"])
        hn = b.node("ShaderNodeMix", data_type="FLOAT"); b.link(core, hn.inputs[0]); b.link(h, hn.inputs[2]); b.link(b.math("MULTIPLY", C["h"], 2.6), hn.inputs[3]); h = hn.outputs[0]
        cav = at("cav").outputs["Fac"]
        col = b.mix(b.math("MULTIPLY", cav, 0.62), col, (0.055, 0.047, 0.038))
        # yukarıdan akan kara yağmur izleri ve is; dipte rutubet
        sv = b.node("ShaderNodeMapping"); sv.inputs["Scale"].default_value = (1.0, 1.0, 0.13); b.link(vec, sv.inputs["Vector"])
        st = b.node("ShaderNodeMapRange", i_From_Min=0.50, i_From_Max=0.72); b.link(b.noise(sv.outputs[0], 3.4, 6, 0.62), st.inputs[0])
        wet = at("wet")
        sp = b.node("ShaderNodeSeparateColor"); b.link(wet.outputs["Color"], sp.inputs[0])
        k = b.math("MULTIPLY", st.outputs[0], b.math("ADD", 0.18, b.math("MULTIPLY", sp.outputs[0], 0.72)))
        col = b.mix(k, col, (0.050, 0.043, 0.036))
        md = b.node("ShaderNodeMapRange", i_From_Min=0.36, i_From_Max=0.62); b.link(b.noise(vec, 1.6, 6, 0.65), md.inputs[0])
        col = b.mix(b.math("MULTIPLY", b.math("MULTIPLY", sp.outputs[1], md.outputs[0]), 0.85), col, (0.085, 0.070, 0.050))
        # yosun: derzde ve rutubette
        ms = b.node("ShaderNodeMapRange", i_From_Min=0.60, i_From_Max=0.74); b.link(b.noise(vec, 1.1, 7, 0.7), ms.inputs[0])
        col = b.mix(b.math("MULTIPLY", ms.outputs[0], 0.38), col, (0.095, 0.098, 0.050))
        col = b.mix(b.math("MULTIPLY", sp.outputs[2], 0.9), col, (0.022, 0.019, 0.017))      # is (yangın dili)
    col = common._grime(b, vec, col, 0.45)
    ao = b.node("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.22; ao.samples = 5
    ar = b.node("ShaderNodeMapRange", i_From_Min=0.3, i_From_Max=0.9, i_To_Min=0.45); b.link(ao.outputs["AO"], ar.inputs[0])
    ml = b.mix(1.0, col, ar.outputs[0]); ml.node.blend_type = "MULTIPLY"
    b.set("Base Color", ml); b.set("Roughness", 0.92)
    b.bump(b.math("ADD", b.math("MULTIPLY", h, 0.9), b.math("MULTIPLY", pit.outputs[0], -0.35)), 0.55, 0.012)
    return b.mat


# ------------------------------------------------------------------ duvar
def stone_wall(name, u0, u1, z0, z1, fn, mat, holes=(), openings=(), seed=1, thick=0.4, top=None, res=0.02, course=(0.25, 0.37),
               length=(0.42, 1.0), wear=1.0, soot=(), coll=None, missing=0.02):
    """holes: (u, z, r) küçükse kurşun, büyükse top oyuğu; openings: (ua, ub, za, zb); top(u) kırık üst kenar;
    soot: (u, z, r) üstüne is dili çıkan yerler."""
    rs = np.random.RandomState(seed * 13 + 5)
    # sıralar ve taşlar
    zs = [z0]
    while zs[-1] < z1 - 0.12:
        zs.append(zs[-1] + rs.uniform(*course))
    zs = np.array(zs)
    if top is None:
        zs = z0 + (zs - z0) * (z1 - z0) / (zs[-1] - z0)
    nc = len(zs) - 1
    edges = []
    for c in range(nc):
        e = [u0 - rs.uniform(0.0, 0.5)]
        while e[-1] < u1:
            e.append(e[-1] + rs.uniform(*length))
        edges.append(np.array(e))
    zt = float(zs[-1])
    nu, nv = max(2, int(round((u1 - u0) / res))), max(2, int(round((zt - z0) / res)))
    us, vs = np.linspace(u0, u1, nu + 1), np.linspace(z0, zt, nv + 1)
    U, V = np.meshgrid(us, vs, indexing="ij")
    wn = (fbm(U, V, 7.0, 3, seed + 3) - 0.5) * 0.012            # derz çizgisi hafif oynak
    ci = np.clip(np.searchsorted(zs, V + wn, side="right") - 1, 0, nc - 1)
    a, b, bid = np.zeros_like(U), np.zeros_like(U), np.zeros(U.shape, int)
    tot = 0
    base = []
    for c in range(nc):
        m_ = ci == c
        e = edges[c]
        i = np.clip(np.searchsorted(e, (U + wn)[m_], side="right") - 1, 0, len(e) - 2)
        a[m_], b[m_], bid[m_] = e[i], e[i + 1], tot + i
        base.append(tot); tot += len(e) - 1
    cz, dz = zs[ci], zs[ci + 1]
    du = np.minimum(U + wn - a, b - U - wn); dv = np.minimum(V + wn - cz, dz - V - wn)
    d = np.minimum(du, dv)
    R = lambda lo, hi: rs.uniform(lo, hi, tot)[bid]
    nf, nm = fbm(U, V, 9.0, 4, seed + 11) - 0.5, fbm(U, V, 2.3, 4, seed + 12) - 0.5
    # derz ve pah
    w = 0.016 * (1 - smooth(0.003, 0.014, d + nf * 0.014)) + 0.005 * (1 - smooth(0.008, 0.035, d))
    cav = (1 - smooth(0.003, 0.015, d + nf * 0.014))
    w = w + R(-0.010, 0.009) + (U - (a + b) / 2) * R(-0.012, 0.012) + (V - (cz + dz) / 2) * R(-0.03, 0.03) + nf * 0.010 + nm * 0.010
    core = np.zeros_like(U)
    # kopmuş köşe ve kenarlar
    for _ in range(2):
        pu, pv, pr = R(0, 1), R(0, 1), R(0.0, 1.0)
        rad = np.where(pr < 0.30 * wear, 0.04 + 0.30 * pr / 0.3 * 0.4, 0.0)
        cu, cv = np.where(pu < 0.5, a, b), np.where(pv < 0.5, cz, dz)
        dd = np.hypot(U - cu, V - cv) + nf * 0.05
        q = np.clip(1 - dd / np.maximum(rad, 1e-4), 0, 1)
        w = w + 0.055 * q ** 0.6 * (rad > 0); cav = np.maximum(cav * (1 - q), 0.25 * q)
    # düşmüş taş: moloz örgü görünür
    gone = R(0, 1) < missing * wear
    if top is not None:
        T = top(U) + (fbm(U, V * 0, 1.7, 4, seed + 5) - 0.5) * 0.7
        gone |= ((a + b) / 2 * 0 + (cz + dz) / 2 > T - 0.05 - 0.55 * R(0, 1) ** 2)
    alive = np.ones_like(U, bool)
    recess = np.zeros_like(U)
    for k, (hu, hz, r) in enumerate(holes):
        dd = np.hypot(U - hu, V - hz)
        if r < 0.16:                   # kurşun: huni ağızlı küçük oyuk, çevresinde kavlamış açık taş
            q = np.clip(1 - (dd + nf * 0.02) / (r * 0.75), 0, 1)
            w = w + 0.05 * q ** 0.8; cav = np.maximum(cav, 0.85 * smooth(0.45, 0.9, q))
            continue
        n_ = fbm(U + k * 3, V, 1.9, 5, seed + 40 + k) - 0.5
        # yakındaki taşlar bütün bütün düşer
        cu, cv = (a + b) / 2, (cz + dz) / 2
        near = np.hypot((np.clip(hu, a, b) - hu) * 0.8 + (cu - hu) * 0.35, cv - hz) < r * 0.85
        gone |= near
        q = np.clip(1 - dd / (r * (1.15 + 0.9 * n_)), 0, 1)
        recess = np.maximum(recess, (0.04 + 0.62 * q ** 0.7) * min(1.0, thick / 0.45))
        cr = np.clip(1 - dd / (r * 1.9), 0, 1)
        w = w + 0.03 * cr * (0.5 + nf)
    fd = 0.115 + 0.05 * (fbm(U, V, 3.3, 4, seed + 21) - 0.5) + 0.075 * (fbm(U, V, 7.5, 4, seed + 22) - 0.5)     # taş yüzünün arkasındaki örgü
    edge = smooth(0.0, 0.045, d + 0.02 + nf * 0.03)
    dep = np.minimum(fd * min(1.0, thick / 0.4) + recess, thick * 0.72)
    w = np.where(gone, dep * (0.55 + 0.45 * edge), w)
    core = np.where(gone, 1.0, core)
    big = np.clip(recess * 6, 0, 1)
    w = np.where(~gone, w + 0.0, w)
    # kırık üst kenar: örgü taşlardan biraz alçakta biter
    if top is not None:
        T2 = np.maximum(top(U) + (fbm(U, V * 0.4, 1.7, 4, seed + 5) - 0.5) * 0.7 - 0.10 + (fbm(U, V * 0.15, 4.0, 3, seed + 6) - 0.5) * 0.26, z0 + 0.05)
        alive &= ~(gone & (V > T2)) & (V < z1 + 0.1)
    for (oa, ob, oc, od) in openings:
        ins = (U > oa - 1e-6) & (U < ob + 1e-6) & (V > oc - 1e-6) & (V < od + 1e-6)
        alive &= ~ins
        dd = np.maximum(np.maximum(oa - U, U - ob), np.maximum(oc - V, V - od))
        w = np.where(dd < 0.05, np.minimum(w, 0.02), w)
        core = np.where(dd < 0.05, 0.0, core)
    # nitelikler
    tone = np.stack([1 + R(-0.24, 0.20)] * 3, -1) * np.stack([1 + R(-0.05, 0.05), np.ones_like(U), 1 + R(-0.10, 0.06)], -1)
    dark = R(0, 1) < 0.07
    tone = np.where(dark[..., None], tone * 0.62, tone)
    blk = np.stack([R(-9, 9), R(-9, 9), R(-9, 9)], -1)
    tline = np.minimum(z1, top(U)) if top is not None else z1
    wetT = np.clip(1 - (tline - V) / 1.5, 0, 1); wetB = np.clip(1 - (V - z0 + nm * 0.6) / 0.85, 0, 1)
    sm = np.zeros_like(U)
    for (oa, ob, oc, od) in openings:       # pencere ve kapı üstünde yangın isi
        cu, hw = (oa + ob) / 2, (ob - oa) / 2
        q = np.clip(1 - np.abs(U - cu + nm * 0.7) / (hw * 1.25), 0, 1) * np.clip(1 - (V - od) / (1.5 + nm), 0, 1) * (V > od - 0.1)
        sm = np.maximum(sm, 0.8 * q ** 0.7)
    for (hu, hz, r) in list(soot):
        sm = np.maximum(sm, 0.85 * np.clip(1 - np.hypot((U - hu) * 1.2, (V - hz - r * 0.5) * 0.62) / (r * (1.1 + nm * 1.4)), 0, 1) ** 0.8)
    for (hu, hz, r) in holes:
        if r >= 0.3:
            sm = np.maximum(sm, 0.45 * np.clip(1 - np.hypot(U - hu, V - hz) / (r * (2.1 + nm * 2)), 0, 1))
    # örgü: ön yüz + kalınlık
    K = alive[:-1, :-1] & alive[1:, :-1] & alive[1:, 1:] & alive[:-1, 1:]
    if not K.any():
        return None
    V_ = V.copy(); crest = []
    if top is not None:                # en üst sıra ızgaraya değil kırığın kendisine oturur
        kv = np.zeros_like(alive); kv[:-1, :-1] |= K; kv[1:, :-1] |= K; kv[1:, 1:] |= K; kv[:-1, 1:] |= K
        for i in range(U.shape[0]):
            j = np.flatnonzero(kv[i])
            if len(j) and gone[i, j[-1]] and j[-1] > 1:
                V_[i, j[-1]] = np.clip(T2[i, j[-1]], V[i, j[-1]] - res * 0.9, V[i, j[-1]] + res)
                if i % 5 == 0:
                    crest.append((U[i, j[-1]], V_[i, j[-1]]))
    N = U.size
    id_ = np.arange(N).reshape(U.shape)
    q = lambda I: np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1)[K]
    F = [q(id_), q(id_ + N)[:, ::-1]]
    pk = np.pad(K, 1); rim = []
    for sl, i0, i1 in (((slice(0, -2), slice(1, -1)), id_[:-1, :-1], id_[:-1, 1:]), ((slice(2, None), slice(1, -1)), id_[1:, :-1], id_[1:, 1:]),
                       ((slice(1, -1), slice(0, -2)), id_[:-1, :-1], id_[1:, :-1]), ((slice(1, -1), slice(2, None)), id_[:-1, 1:], id_[1:, 1:])):
        m_ = K & ~pk[sl]
        rim.append((i0[m_], i1[m_], sl))
    F = np.concatenate(F)
    U_, V_ = _soften(rim, U, V_, gone)
    P = lambda W: np.stack([np.broadcast_to(np.asarray(q, float), U.shape) for q in fn(U_, V_, W)], -1).reshape(-1, 3)
    A_, B_ = P(w), P(np.full_like(U, thick))
    used = np.zeros(2 * N, bool); used[F.reshape(-1)] = True
    re_ = np.cumsum(used) - 1
    o = _mesh(name, np.concatenate([A_, B_])[used], re_[F], mat, coll)
    two = lambda x: np.concatenate([x.reshape(-1, *x.shape[2:]), x.reshape(-1, *x.shape[2:])])[used]
    corev = np.concatenate([core.reshape(-1), np.full(N, 0.9 if top is not None else 0.0)])[used]
    me = o.data
    fa = lambda n, v: me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    fa("core", corev); fa("cav", two(cav * (1 - core)))
    v3 = lambda n, v: me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).reshape(-1))
    v3("blk", two(blk)); v3("tone", two(tone)); v3("wet", two(np.stack([wetT, wetB, sm], -1)))
    _rim(name, rim, K, U_, V_, w, gone, bid, tone, blk, np.stack([wetT, wetB, sm], -1), fn, thick, mat, seed, coll)
    # kırığın üstünde oynak taşlar ve harç topakları
    r2 = random.Random(seed)
    for (u, v) in crest:
        for _ in range(2):
            if r2.random() < 0.8:
                if fbm(u, v, 1.9, 3, seed + 61) < 0.47:          # döküntü öbek öbek durur, dizili inci gibi değil
                    continue
                s_ = 0.014 + 0.095 * r2.random() ** 2.4
                q = [float(np.asarray(t)) for t in fn(np.array(u + r2.uniform(-0.05, 0.05)), np.array(v + s_ * 0.25), np.array(r2.uniform(0.08, 0.92) * thick))]
                put_rock(r2, q, s_, coll)
    return o


def _soften(rim, U, V, gone, it=14):
    """Örgünün kırık kenarı ızgara basamağı gibi durmasın: sınır çizgisi komşularının ortasına çekilerek yumuşatılır."""
    nv = U.shape[1]; N = U.size; a = np.concatenate([q[0] for q in rim]); b = np.concatenate([q[1] for q in rim])
    D = ((-1, 0), (1, 0), (0, -1), (0, 1)); free = np.zeros(N, bool); g = gone.reshape(-1); stone = np.zeros(N, bool)
    for k, (i0, i1, _) in enumerate(rim):
        ins = -D[k][0] * nv - D[k][1]
        for q in (i0, i1):
            c = g[np.clip(q + 2 * ins, 0, N - 1)]; free[q[c]] = True; stone[q[~c]] = True
    free &= ~stone
    u, v = U.reshape(-1).copy(), V.reshape(-1).copy()
    n = np.zeros(N); np.add.at(n, a, 1); np.add.at(n, b, 1); n = np.maximum(n, 1)
    for _ in range(it):
        for x in (u, v):
            t = np.zeros(N); np.add.at(t, a, x[b]); np.add.at(t, b, x[a]); x[free] += 0.6 * (t / n - x)[free]
    return u.reshape(U.shape), v.reshape(V.shape)


def _rim(name, rim, K, U, V, W0, gone, bid, tone, blk, wet, fn, thick, mat, seed, coll):
    """Duvarın kalınlık yüzleri (kırık üst kenar, taş yanı, pencere içi): önden arkaya tek dörtgen çekilirse yüzey şerit
    şerit yırtık kağıt gibi durur. Burada kalınlık boyunca bölünür; örgü pürüzlenir, taşın kenarı aşınır."""
    nu, nv = U.shape; N = nu * nv
    m = max(3, int(round(thick / 0.026))); D = ((-1, 0), (1, 0), (0, -1), (0, 1))
    nrm = np.zeros((N, 2)); own = np.full(N, -1); E = []
    for k, (i0, i1, _) in enumerate(rim):
        if not len(i0):
            continue
        # kenarın iç yanındaki köşe: hangi taşa ait olduğunu o söyler (sınır köşeleri komşu taşa düşebilir)
        ins = -D[k][0] * nv - D[k][1]
        for q in (i0, i1):
            np.add.at(nrm, q, np.array(D[k], float)); own[q] = np.clip(q + 2 * ins, 0, N - 1)
        E.append((i0, i1, k))
    if not E:
        return
    B = np.flatnonzero(own >= 0); re_ = np.full(N, -1); re_[B] = np.arange(len(B)); src = own[B]
    for _ in range(6):                                                    # basamak yönleri birbirine karışsın
        x = nrm.copy()
        for (i0, i1, k) in E:
            np.add.at(x, i0, nrm[i1] * 0.5); np.add.at(x, i1, nrm[i0] * 0.5)
        g_ = gone.reshape(-1)[np.maximum(own, 0)] & (own >= 0); x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-6); nrm = np.where(g_[:, None], x, nrm)
    n_ = nrm[B] / np.maximum(np.linalg.norm(nrm[B], axis=1, keepdims=True), 1e-6)
    cr = gone.reshape(-1)[src].astype(float)
    t = np.linspace(0, 1, m + 1)[None]; u, v, w0 = (x.reshape(-1)[B][:, None] for x in (U, V, W0))
    w = w0 + (thick - w0) * t; env = np.sin(np.pi * np.clip(t, 0, 1)) ** 0.4
    a, b = np.broadcast_to(u + v * 0.37, w.shape), w + v * 0.61
    big = 0.17 * (fbm(a, b, 3.6, 4, seed + 71) - 0.5) + 0.10 * (fbm(a, b, 12.0, 3, seed + 72) - 0.5) + 0.012
    small = 0.020 * (fbm(a, b, 5.0, 4, seed + 73) - 0.5) - 0.012 * (1 - env)
    d = np.where(cr[:, None] > 0.5, big, small) * env
    P = np.stack([np.broadcast_to(np.asarray(x, float), w.shape) for x in fn(u + n_[:, :1] * d, v + n_[:, 1:] * d, w)], -1).reshape(-1, 3)
    F = []
    for (i0, i1, k) in E:
        p, r = re_[i0][:, None] * (m + 1) + np.arange(m)[None], re_[i1][:, None] * (m + 1) + np.arange(m)[None]
        f = np.stack([p, r, r + 1, p + 1], -1).reshape(-1, 4)
        F.append(f if k in (1, 2) else f[:, ::-1])
    o = _mesh(name + "_rim", P, np.concatenate(F), mat, coll); me = o.data
    if len(me.vertices) != len(P):
        return
    rp = lambda x: np.repeat(x, m + 1, 0)
    fa = lambda n, x: me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", rp(x).astype(np.float32))
    v3 = lambda n, x: me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", rp(x).astype(np.float32).reshape(-1))
    fa("core", cr); fa("cav", cr * 0.0)
    v3("blk", blk.reshape(-1, 3)[src]); v3("tone", np.where(cr[:, None] > 0.5, 1.0, tone.reshape(-1, 3)[src])); v3("wet", wet.reshape(-1, 3)[B])


_ROCKS = []


def put_rock(rs, p, s_, coll=None):
    if not _ROCKS:
        import rubblekit as RB
        for k in range(18):                # kırık taş: köşeli, yüzleri pürüzlü
            r3 = np.random.RandomState(k + 40)
            h_ = (1.0, r3.uniform(0.55, 0.95), r3.uniform(0.35, 0.8))
            cut = [(r3.normal(size=3), r3.uniform(0.45, 0.85)) for _ in range(6)]
            _ROCKS.append(RB.poly_piece("rockproto", h_, cut, 900 + k, _rock_mats()[k % 3], 3, 0.10, 0.03, (0, 0, 0), 70.0))
    o = bpy.data.objects.new("crestrock", rs.choice(_ROCKS))
    link(o, coll or props_coll)
    o.location = (p[0], -p[1], p[2]); o.rotation_euler = (rs.uniform(0, 6), rs.uniform(0, 6), rs.uniform(0, 6))
    o.scale = (s_ * rs.uniform(0.8, 1.3), s_ * rs.uniform(0.7, 1.0), s_ * rs.uniform(0.6, 0.9))
    return o


def _rock_mats():
    if "sk_rock0" not in bpy.data.materials:
        mat_stone("sk_rock0", (0.40, 0.36, 0.30), False); mat_stone("sk_rock1", (0.26, 0.26, 0.25), False); mat_stone("sk_rock2", (0.34, 0.29, 0.24), False)
    return [bpy.data.materials["sk_rock%d" % k] for k in range(3)]


def _mesh(name, v, f, mat, coll):
    v = v.copy(); v[:, 1] *= -1
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).reshape(-1))
    f = f[:, ::-1]
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.reshape(-1).astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.update(calc_edges=True); me.validate()
    me.materials.append(mat)
    return new_obj(name, me, coll or props_coll)


# ------------------------------------------------------------------ ateş varili
def burn_drum(x, y, mats, seed=3):
    """Ağzı açık, yanmış, ezik saç varil: boğumlar, delikler, içinde kor ve kararmış odunlar. (x, y) metre. Alevin yüksekliği döner."""
    rs = random.Random(seed)
    R0, H = 0.286, 0.86
    nt, nz = 96, 58
    T, Z = np.meshgrid(np.linspace(0, 2 * np.pi, nt, endpoint=False), np.linspace(0, H, nz), indexing="ij")
    n = fbm(np.cos(T) * 1.3 + 4, Z * 1.6 + np.sin(T) * 1.3, 1.6, 4, seed) - 0.5
    rr = R0 + n * 0.022
    for zc in (0.29, 0.575):
        rr = rr + 0.013 * np.exp(-((Z - zc) / 0.014) ** 2) - 0.004 * np.exp(-((Z - zc) / 0.04) ** 2)
    rr = rr + 0.010 * smooth(H - 0.022, H - 0.006, Z) + 0.008 * (1 - smooth(0.004, 0.018, Z))
    for k in range(5):                 # göçükler
        ta, za, ra, da = rs.uniform(0, 6.28), rs.uniform(0.15, 0.8), rs.uniform(0.10, 0.2), rs.uniform(0.02, 0.055)
        dt = (T - ta + np.pi) % (2 * np.pi) - np.pi
        rr = rr - da * np.exp(-((dt * R0 / ra) ** 2 + ((Z - za) / (ra * 0.8)) ** 2))
    Zt = Z + (Z > H - 0.03) * 0.018 * np.sin(T * 2 + 1)
    keep = np.ones((nt, nz - 1), bool)
    for k in range(13):                # keskiyle açılmış hava delikleri
        i, j = int((k + rs.uniform(-0.2, 0.2)) / 13 * nt) % nt, int(rs.uniform(0.10, 0.17) / H * nz) + (k % 2) * 6
        for a in range(3):
            for b in range(2 + k % 2):
                keep[(i + a) % nt, j + b] = False
    P = lambda r, z: np.stack([x + r * np.cos(T), y + r * np.sin(T), z], -1).reshape(-1, 3)
    id_ = np.arange(nt * nz).reshape(nt, nz); i2 = np.roll(id_, -1, 0)
    q = np.stack([id_[:, :-1], i2[:, :-1], i2[:, 1:], id_[:, 1:]], -1)[keep]
    N = nt * nz
    rim = np.stack([id_[:, -1], i2[:, -1], i2[:, -1] + N, id_[:, -1] + N], -1)
    _mesh("drum", np.concatenate([P(rr, Zt), P(rr - 0.006, Zt)]), np.concatenate([q, q[:, ::-1] + N, rim]), mats["drum"], props_coll)
    # kor yatağı ve küllenmiş odunlar
    U, A = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 2 * np.pi, 40), indexing="ij")
    ex, ey = x + 0.262 * U * np.cos(A), y + 0.262 * U * np.sin(A)
    ez = 0.66 + 0.07 * (1 - U ** 2) + (fbm(ex, ey, 9.0, 4, 9) - 0.5) * 0.09
    i3 = np.arange(U.size).reshape(U.shape)
    raw_mesh("embers", np.stack([ex, ey, ez], -1).reshape(-1, 3), np.stack([i3[:-1, :-1], i3[1:, :-1], i3[1:, 1:], i3[:-1, 1:]], -1).reshape(-1, 4), mats["ember"], props_coll, True)
    cyl = lambda *a_, **k_: common.cylinder(*a_, **k_)
    import ruinkit as RK
    for k in range(6):
        a = rs.uniform(0, 6.28); r = rs.uniform(0.04, 0.17); ln = rs.uniform(0.34, 0.62)
        t = rs.uniform(0.25, 0.6); a2 = a + rs.uniform(2.4, 3.9)
        p0 = (x + r * math.cos(a2), y + r * math.sin(a2), 0.62)
        p1 = (p0[0] + ln * math.sin(t) * math.cos(a), p0[1] + ln * math.sin(t) * math.sin(a), 0.62 + ln * math.cos(t))
        RK.tube("log", [p0, tuple((p0[i] + p1[i]) / 2 + rs.uniform(-0.01, 0.01) for i in range(3)), p1], rs.uniform(0.018, 0.034), mats["char"], bez=False)
    # dipte kül, yarılmış odun, balta izi
    for k in range(7):
        a, r = rs.uniform(0, 6.28), rs.uniform(0.42, 0.75)
        px, py, an = x + r * math.cos(a), y + r * math.sin(a), rs.uniform(0, 3.14)
        RK.tube("wood", [(px, py, 0.05), (px + 0.34 * math.cos(an), py + 0.34 * math.sin(an), 0.06)], rs.uniform(0.03, 0.05), mats["wood"], bez=False)
    return 0.80


def drum_mats():
    M_ = {}
    b = MB("sk_drum")
    v = common._obj_vec(b)
    T = common._tex_layer(b, v, "rusty_metal_03", 0.8, (0.40, 0.27, 0.20), 0.2)
    geo = b.node("ShaderNodeNewGeometry"); sp = b.node("ShaderNodeSeparateXYZ"); b.link(geo.outputs["Position"], sp.inputs[0])
    z = b.math("ADD", sp.outputs[2], b.math("MULTIPLY", b.math("SUBTRACT", b.noise(v, 4.0, 5, 0.65), 0.5), 0.55))
    lo = b.node("ShaderNodeMapRange", i_From_Min=0.42, i_From_Max=0.16); b.link(z, lo.inputs[0])            # dipte kalan boya
    col = b.mix(b.math("MULTIPLY", lo.outputs[0], 0.75), T["col"], (0.055, 0.080, 0.085))
    hi = b.node("ShaderNodeMapRange", i_From_Min=0.42, i_From_Max=0.78); b.link(z, hi.inputs[0])            # ağızda is ve külrengi yanık
    col = b.mix(b.math("MULTIPLY", hi.outputs[0], 0.72), col, (0.030, 0.026, 0.024))
    ash = b.node("ShaderNodeMapRange", i_From_Min=0.55, i_From_Max=0.68); b.link(b.noise(v, 9.0, 5, 0.7), ash.inputs[0])
    col = b.mix(b.math("MULTIPLY", b.math("MULTIPLY", hi.outputs[0], ash.outputs[0]), 0.55), col, (0.20, 0.17, 0.145))
    b.set("Base Color", col); b.set("Roughness", 0.82); b.set("Metallic", 0.25); b.bump(T["h"], 0.5, 0.006)
    M_["drum"] = b.mat
    b = MB("sk_ember")
    v = common._obj_vec(b)
    n = b.node("ShaderNodeTexVoronoi", i_Scale=26.0); b.link(v, n.inputs["Vector"])
    mr = b.node("ShaderNodeMapRange", i_From_Min=0.45, i_From_Max=0.7); b.link(b.noise(v, 11.0, 5, 0.7), mr.inputs[0])
    ck = b.node("ShaderNodeMapRange", i_From_Min=0.2, i_From_Max=0.55); b.link(n.outputs["Distance"], ck.inputs[0])
    g = b.math("MAXIMUM", mr.outputs[0], b.math("MULTIPLY", ck.outputs[0], 0.8))
    b.set("Base Color", (0.05, 0.043, 0.04)); b.set("Roughness", 1.0)
    b.set("Emission Color", b.mix(g, (0.62, 0.030, 0.002), (1.0, 0.20, 0.012))); b.set("Emission Strength", b.math("MULTIPLY", g, 1.7))   # güçlü ışıma AgX'te beyaza kaçar
    M_["ember"] = b.mat
    M_["char"] = mat_simple("sk_char", (0.014, 0.012, 0.011), 0.95, noise_amt=0.6, nscale=30)
    M_["wood"] = mat_pbr("sk_wood", "rough_wood", 0.7, (0.46, 0.38, 0.30), 0.5)
    return M_


# ------------------------------------------------------------------ kırık kenarlı levha, tuğla duvar, moloz
def contour_plate(name, fld, u0, u1, v0, v1, res, thick, fn, mat, coll=None, seed=1, rough=0.02):
    """fld(U, V) > 0 olan yer dolu. Sınır ızgaraya değil fld = 0 çizgisine oturur; kırık yüz pürüzlü ve eğridir."""
    nu, nv = max(2, int(round((u1 - u0) / res))), max(2, int(round((v1 - v0) / res)))
    U, V = np.meshgrid(np.linspace(u0, u1, nu + 1), np.linspace(v0, v1, nv + 1), indexing="ij")
    f = fld(U, V)
    A = f > 0
    if not A.any():
        return None
    K = A[:-1, :-1].astype(int) + A[1:, :-1] + A[1:, 1:] + A[:-1, 1:] >= 2
    gu, gv = np.gradient(f, (u1 - u0) / nu, (v1 - v0) / nv)
    g2 = gu ** 2 + gv ** 2 + 1e-4
    kv = np.zeros(A.shape, int)
    kv[:-1, :-1] += K; kv[1:, :-1] += K; kv[1:, 1:] += K; kv[:-1, 1:] += K
    full = np.zeros(A.shape, bool); full[1:-1, 1:-1] = kv[1:-1, 1:-1] == 4
    e = (kv > 0) & ~full
    st = np.clip(-f / np.sqrt(g2), -res, res) * e
    ins = lambda W, a, b: np.clip(W, a, b)
    U2, V2 = ins(U + st * gu / np.sqrt(g2), u0, u1), ins(V + st * gv / np.sqrt(g2), v0, v1)
    rs = np.random.RandomState(seed)
    ring = [(0.0, 0.0), (0.33, 1.0), (0.7, 0.6), (1.0, -0.3)]          # ön yüz, iki ara halka, arka yüz
    nx, ny = gu / np.sqrt(g2) * e, gv / np.sqrt(g2) * e
    P = []
    for (t, k) in ring:
        r_ = (rs.uniform(-1, 1, U.shape) * 0.22 + (fbm(U * 1.0 + t * 0.7, V, 5.0, 4, seed) - 0.5) * 2.4 - k * 0.5) * rough * (t > 0)
        P.append(np.stack([np.broadcast_to(np.asarray(q, float), U.shape) for q in fn(U2 + nx * r_, V2 + ny * r_, np.full_like(U, t * thick))], -1).reshape(-1, 3))
    N = U.size; id_ = np.arange(N).reshape(U.shape)
    q = lambda I: np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1)[K]
    F = [q(id_), q(id_ + 3 * N)[:, ::-1]]
    pk = np.pad(K, 1)
    for sl, i0, i1 in (((slice(0, -2), slice(1, -1)), id_[:-1, :-1], id_[:-1, 1:]), ((slice(2, None), slice(1, -1)), id_[1:, 1:], id_[1:, :-1]),
                       ((slice(1, -1), slice(0, -2)), id_[1:, :-1], id_[:-1, :-1]), ((slice(1, -1), slice(2, None)), id_[:-1, 1:], id_[1:, 1:])):
        m_ = K & ~pk[sl]
        for r in range(3):
            F.append(np.stack([i0[m_] + r * N, i1[m_] + r * N, i1[m_] + (r + 1) * N, i0[m_] + (r + 1) * N], -1))
    F = np.concatenate(F)
    used = np.zeros(4 * N, bool); used[F.reshape(-1)] = True
    re_ = np.cumsum(used) - 1
    o = raw_mesh(name, np.concatenate(P)[used], re_[F], mat, coll or props_coll)
    return o


def broken_slab(name, c, sx, sy, t, euler, mat, seed=1, rebar_mat=None, jag=0.25, coll=None, nre=10):
    """Kırık beton döşeme: kenarı gerçek kırık çizgisi, kırık yüzü pürüzlü; demirler sarkar."""
    import ruinkit as RK
    hx, hy = sx / 2, sy / 2

    def fld(U, V):
        e = np.minimum(np.minimum(U + hx, hx - U), np.minimum(V + hy, hy - V))
        return e - jag * (fbm(U, V, 1.4, 4, seed) * 2.0 - 0.55) - 0.10 * (fbm(U, V, 6.0, 4, seed + 1) - 0.5) + 0.002
    o = contour_plate(name, fld, -hx, hx, -hy, hy, max(0.03, min(sx, sy) / 90), t, lambda u, v, w: (u, v, -w), mat, coll, seed, 0.03)
    if o is None:
        return None
    o.location = (c[0], -c[1], c[2]); o.rotation_euler = euler
    if rebar_mat is not None:
        rs = random.Random(seed)
        for k in range(nre):
            s = rs.choice((0, 1, 2, 3)); a = rs.uniform(-0.8, 0.8)
            if s < 2:
                p, d = Vector(((hx - 0.25) * (1 if s else -1), a * hy, -t / 2)), Vector((1 if s else -1, rs.uniform(-0.25, 0.25), rs.uniform(-0.2, 0.35)))
            else:
                p, d = Vector((a * hx, (hy - 0.25) * (1 if s == 2 else -1), -t / 2)), Vector((rs.uniform(-0.25, 0.25), 1 if s == 2 else -1, rs.uniform(-0.2, 0.35)))
            ln = rs.uniform(0.4, 1.1)
            q = [p, p + d * ln * 0.5, p + d * ln + Vector((rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2), rs.uniform(-0.4, 0.1)))]
            RK.tube("rebar", q, 0.009, rebar_mat, coll, raw=True).parent = o
    return o


def brick_wall(name, u0, u1, z0, z1, fn, brick, plaster, holes=(), openings=(), seed=1, thick=0.30, top=None, peel=0.5, base_peel=0.6, coll=None, res=0.022):
    """Sıvalı tuğla cephe tek kabartma yüzeyde: kalkmış sıvanın kenarı kalınlığıyla durur, altından tuğla çıkar; oyukta iki
    tuğla sırası ayrı ayrı kırılır; üst kenar tuğla tuğla dökülür. Kâğıt gibi kesilmiş delik yoktur."""
    rs = np.random.RandomState(seed * 7 + 3)
    nu, nv = max(2, int(round((u1 - u0) / res))), max(2, int(round((z1 - z0) / res)))
    U, V = np.meshgrid(np.linspace(u0, u1, nu + 1), np.linspace(z0, z1, nv + 1), indexing="ij")
    ch, cl = 0.075, 0.245
    nf, nm = fbm(U, V, 8.0, 4, seed + 1) - 0.5, fbm(U, V, 1.6, 4, seed) - 0.5

    def bricks(k):                      # k: ön ya da arka sıra
        r = np.floor((V - z0) / ch).astype(int)
        i = np.floor((U - u0) / cl + 0.5 * ((r + k) % 2)).astype(int)
        bu, bv = u0 + (i + 0.5 - 0.5 * ((r + k) % 2)) * cl, z0 + (r + 0.5) * ch
        h = (np.sin(i * 127.1 + r * 311.7 + k * 74.7 + seed) * 43758.5453) % 1.0
        return bu, bv, h
    rt = np.random.RandomState(seed * 13 + 1); tooth = []
    while len(tooth) * ch < z1 - z0 + 1:
        tooth += [rt.uniform(-0.34, 0.34)] * rt.randint(1, 5)
    tooth = np.array(tooth)
    gone = []
    for k in (0, 1):
        bu, bv, h = bricks(k)
        # kırılan tuğla: kimi yerinden bütün çıkar, kimi ortasından kopar (tarak dişi gibi dizilmez)
        bb = np.where(h > 0.40, U + 0.045 * (fbm(U, V, 9.0, 3, seed + 51 + k) - 0.5) * 2, bu)
        g = np.zeros(U.shape, bool)
        if top is not None:
            # yıkık kenar merdiven gibi inmez: sıralar 1-4'erli öbekler halinde diş diş kopar, arada iri parça düşmüştür
            T = top(bb + tooth[np.clip(np.floor((V - z0) / ch).astype(int), 0, len(tooth) - 1)]) + (fbm(bu, bv * 0, 1.3, 4, seed + 5 + k) - 0.5) * 0.9 + (0.0 if k == 0 else 0.12)
            T = T - 0.55 * np.clip((fbm(bu * 1.0, bv * 0.6, 2.1, 3, seed + 41) - 0.56) * 7, 0, 1)
            g |= bv > T - 0.16 * h ** 3
        for q, (hu, hz, r) in enumerate(holes):
            if r < 0.16:
                if k == 0:
                    g |= np.hypot(bu - hu, bv - hz) < r * (0.6 + 0.5 * h)
                continue
            n_ = fbm(bu + q * 3, bv, 1.8, 4, seed + 30 + q) - 0.5
            g |= np.hypot(bb - hu, bv - hz) < r * (1.0 + 1.1 * n_ + 0.16 * (h - 0.5)) * (1.0 if k == 0 else 0.62)
        gone.append(g)
    alive = ~(gone[0] & gone[1])
    for (a, b, c, d) in openings:
        alive &= ~((U > a - 1e-6) & (U < b + 1e-6) & (V > c - 1e-6) & (V < d + 1e-6))
    # sıva
    q = fbm(U, V, 0.75, 5, seed + 9, 0.6) + 0.22 * np.clip(1.0 - (V - z0) / 0.9, 0, 1) * base_peel + nf * 0.05
    for (hu, hz, r) in holes:
        q = q + 0.3 * np.clip(1.6 - np.hypot(U - hu, V - hz) / max(r, 0.1), 0, 1)
    pl = q < 1.0 - peel * 0.9 + 0.02
    if top is not None:
        pl &= V < top(U) + (fbm(U, V * 0.2, 1.9, 4, seed + 8) - 0.5) * 0.9 - 0.22
    cr = np.abs(fbm(U + nf * 0.1, V, 0.9, 5, seed + 17) - 0.5)
    crack = (cr < 0.0045) & (fbm(U, V, 0.5, 3, seed + 18) > 0.46)            # kılcal çatlaklar
    pl &= ~crack & ~gone[0]
    if plaster is None:
        pl[:] = False
    _, bv, h0 = bricks(0)
    mort = np.minimum(np.abs((V - z0) / ch - np.round((V - z0) / ch)) * ch, 1.0) < 0.012
    w = np.where(pl, nm * 0.012 + nf * 0.004, 0.030 + (h0 - 0.5) * 0.012 + nf * 0.012 + mort * 0.005)
    w = np.where(gone[0], thick * 0.5 + (bricks(1)[2] - 0.5) * 0.03 + nf * 0.03, w)
    K = alive[:-1, :-1] & alive[1:, :-1] & alive[1:, 1:] & alive[:-1, 1:]
    if not K.any():
        return None
    P = lambda W: np.stack([np.broadcast_to(np.asarray(t, float), U.shape) for t in fn(U, V, W)], -1).reshape(-1, 3)
    N = U.size; id_ = np.arange(N).reshape(U.shape)
    quad = lambda I: np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1)[K]
    mi = [(pl[:-1, :-1].astype(int) + pl[1:, :-1] + pl[1:, 1:] + pl[:-1, 1:] >= 2)[K].astype(np.int32)]
    F = [quad(id_), quad(id_ + N)[:, ::-1]]; mi.append(np.zeros(len(F[1]), np.int32))
    pk = np.pad(K, 1)
    for sl, i0, i1 in (((slice(0, -2), slice(1, -1)), id_[:-1, :-1], id_[:-1, 1:]), ((slice(2, None), slice(1, -1)), id_[1:, :-1], id_[1:, 1:]),
                       ((slice(1, -1), slice(0, -2)), id_[:-1, :-1], id_[1:, :-1]), ((slice(1, -1), slice(2, None)), id_[:-1, 1:], id_[1:, 1:])):
        m_ = K & ~pk[sl]
        F.append(np.stack([i0[m_], i1[m_], i1[m_] + N, i0[m_] + N], -1)); mi.append(np.zeros(int(m_.sum()), np.int32))
    F = np.concatenate(F); mi = np.concatenate(mi)
    used = np.zeros(2 * N, bool); used[F.reshape(-1)] = True
    re_ = np.cumsum(used) - 1
    o = _mesh(name, np.concatenate([P(w), P(np.full_like(U, thick))])[used], re_[F], brick, coll)
    if plaster is not None:
        o.data.materials.append(plaster)
        if len(o.data.polygons) == len(mi):
            o.data.polygons.foreach_set("material_index", mi)
    o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), bool))
    # kırık üst kenarda oynak tuğla ve harç
    if top is not None:
        r2 = random.Random(seed)
        ct = np.where(alive.any(1), alive.shape[1] - 1 - np.argmax(alive[:, ::-1], 1), 0)
        import rubblekit as RB
        r3 = np.random.RandomState(seed + 5); L_ = []
        for i in range(3, len(ct) - 3, 4):      # tepede oynak tuğla kırıkları ve harç kırıntısı
            if ct[i] <= 3:
                continue
            for _ in range(5):
                L_.append([float(np.asarray(t)) for t in fn(U[i, 0] + r3.uniform(-0.05, 0.05), V[i, ct[i]], r3.uniform(0.05, 0.95) * thick)])
            if r3.random_sample() < 0.34:
                q = [float(np.asarray(t)) for t in fn(U[i, 0], V[i, ct[i]] + 0.028, r3.uniform(0.25, 0.75) * thick)]
                RB.piece("half" if r3.random_sample() < 0.7 else "brick", r3, q, 1.0, (r3.normal() * 0.14, r3.normal() * 0.14, r3.normal() * 0.35 + (math.pi / 2 if r3.random_sample() < 0.3 else 0)), coll)
        if L_:
            L_ = np.array(L_)
            RB.crumbs("crest_crumbs", L_[:, 0], L_[:, 1], L_[:, 2] - 0.006, 0.007 + 0.024 * r3.random_sample(len(L_)) ** 2.2, RB.crumb_tones(r3, len(L_), 0.5), r3, coll)
    return o


def mat_rubble():
    if "sk_rubble" in bpy.data.materials:
        return bpy.data.materials["sk_rubble"]
    b = MB("sk_rubble")
    vec = common._obj_vec(b)
    T = common._tex_layer(b, vec, "sandstone_cracks", 1.1, (1, 1, 1), 0.2)
    hs = b.node("ShaderNodeHueSaturation", i_Saturation=0.25, i_Value=1.15); b.link(T["col"], hs.inputs["Color"])
    tn = b.node("ShaderNodeAttribute", attribute_name="tone")
    col = b.mix(1.0, hs.outputs[0], tn.outputs["Color"]); col.node.blend_type = "MULTIPLY"
    n = b.noise(vec, 3.0, 6, 0.65)
    col = b.mix(b.math("MULTIPLY", n, 0.5), col, (0.10, 0.085, 0.068))
    col = common._grime(b, vec, col, 0.4)
    ao = b.node("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.16; ao.samples = 5
    ar = b.node("ShaderNodeMapRange", i_From_Min=0.25, i_From_Max=0.9, i_To_Min=0.30); b.link(ao.outputs["AO"], ar.inputs[0])
    ml = b.mix(1.0, col, ar.outputs[0]); ml.node.blend_type = "MULTIPLY"
    b.set("Base Color", ml); b.set("Roughness", 0.94); b.bump(b.math("ADD", T["h"], b.noise(vec, 40.0, 3, 0.6)), 0.5, 0.008)
    return b.mat


RUB = [((0.46, 0.44, 0.40), 0.34), ((0.36, 0.34, 0.31), 0.16), ((0.31, 0.175, 0.125), 0.20), ((0.52, 0.45, 0.35), 0.18), ((0.22, 0.20, 0.18), 0.12)]     # beton, koyu beton, tuğla, sıva, is


def heap_fn(K):
    """ruins.Kit.rubble_pile yerine: yüzlerce köşeli parçanın üst üste bindiği gerçek moloz; dibi toza karışır."""
    def pile(x, y, r, h, seed, n=60, z=0.0, squash=(1.0, 1.0), planks=4, rebar=3):
        import ruins
        rs = np.random.RandomState(seed)
        ex, ey = r * squash[0] * 1.45, r * squash[1] * 1.45
        res = 0.028 if r < 2.4 else 0.036
        X, Y = np.meshgrid(np.arange(-ex, ex, res), np.arange(-ey, ey, res), indexing="ij")
        ang = np.arctan2(Y / squash[1], X / squash[0])
        rad = np.hypot(X / squash[0], Y / squash[1]) / (r * (0.78 + 0.62 * fbm(np.cos(ang) * 1.5 + 5, np.sin(ang) * 1.5 + seed % 7, 1.0, 3, seed)))
        base = lambda t: h * np.maximum(0.0, 1 - t ** 1.7) ** 1.35
        Z = base(rad) * (0.75 + 0.5 * fbm(X, Y, 0.9, 4, seed + 1)) + (fbm(X, Y, 3.0, 4, seed + 2) - 0.5) * 0.10 * np.clip(1.4 - rad, 0, 1) - 0.05 * np.clip(rad - 0.55, 0, 1.0)
        C = np.empty(X.shape + (3,)); C[:] = (0.33, 0.285, 0.225)
        P = np.cumsum([p for _, p in RUB])
        cnt = int(560 * r * r * squash[0] * squash[1] + 90)
        sz = 0.03 + 0.21 * rs.random_sample(cnt) ** 3.0 * min(1.0, 0.5 + r * 0.25)
        sz = sz[np.argsort(sz + rs.uniform(-0.06, 0.06, cnt))]                        # iriler çoğunlukla üstte, aralarına kırıntı dolar
        GX, GY = np.gradient(Z, res)
        k_ = np.clip(1.15 / np.maximum(np.hypot(GX, GY), 1e-6), 0, 1); GX, GY = GX * k_, GY * k_; Z0 = Z.copy()
        for s in sz:
            t = rs.random_sample() ** 0.55 * 1.18; a = rs.uniform(0, 2 * np.pi)
            if t > 0.9 and s > 0.12:
                t *= 0.7
            cx, cy = r * t * math.cos(a) * squash[0], r * t * math.sin(a) * squash[1]
            k = int(np.searchsorted(P, rs.random_sample()))
            col = np.array(RUB[min(k, 4)][0]) * rs.uniform(0.75, 1.22)
            lx, ly, lz = s, s * rs.uniform(0.4, 0.95), s * rs.uniform(0.16, 0.42)
            if k == 2 and s < 0.16:
                lx, ly, lz = 0.115, 0.055, 0.045
            i0, i1 = int((cx - s * 1.5 + ex) / res), int((cx + s * 1.5 + ex) / res) + 1
            j0, j1 = int((cy - s * 1.5 + ey) / res), int((cy + s * 1.5 + ey) / res) + 1
            sl = (slice(max(0, i0), max(0, i1)), slice(max(0, j0), max(0, j1)))
            if Z[sl].size < 4:
                continue
            dx, dy = X[sl] - cx, Y[sl] - cy
            q = rs.uniform(0, 3.14); u, v = dx * math.cos(q) + dy * math.sin(q), -dx * math.sin(q) + dy * math.cos(q)
            ic, jc = min(X.shape[0] - 1, max(0, int((cx + ex) / res))), min(X.shape[1] - 1, max(0, int((cy + ey) / res)))
            gx, gy = float(GX[ic, jc]), float(GY[ic, jc])
            tu, tv = rs.uniform(-0.32, 0.32, 2) + np.array((gx * math.cos(q) + gy * math.sin(q), -gx * math.sin(q) + gy * math.cos(q)))      # yamaca yatar
            z0 = min(float(Z[ic, jc]), float(Z0[ic, jc]) + 0.12) + lz * rs.uniform(-0.5, 0.25)
            tp = z0 + lz * 0.6 + u * tu + v * tv                       # eğik üst yüz
            for _ in range(3):                                          # yontulmuş yan yüzler
                w = rs.uniform(0, 6.28); tp = np.minimum(tp, z0 + lz * 0.9 + u * tu + v * tv - (u * math.cos(w) + v * math.sin(w) - s * rs.uniform(0.15, 0.6)) * rs.uniform(0.5, 1.6))
            inside = (np.abs(u) < lx) & (np.abs(v) < ly) & (np.abs(u) / lx + np.abs(v) / ly < rs.uniform(1.35, 1.9))
            m_ = inside & (tp > Z[sl])
            Z[sl] = np.where(m_, tp, Z[sl]); C[sl] = np.where(m_[..., None], col, C[sl])
        dust = np.clip((fbm(X, Y, 2.0, 4, seed + 3) - 0.42) * 3.0, 0, 0.6)[..., None]
        C = (C * (1 - dust) + np.array((0.36, 0.32, 0.26)) * dust) * 0.8
        keep = Z > -0.045
        K_ = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
        id_ = np.arange(X.size).reshape(X.shape)
        F = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1)[K_]
        used = np.zeros(X.size, bool); used[F.reshape(-1)] = True
        re_ = np.cumsum(used) - 1
        o = _mesh("mound", np.stack([X + x, Y + y, Z + z], -1).reshape(-1, 3)[used], re_[F], mat_rubble(), common.ground_coll if False else props_coll)
        o.data.attributes.new("tone", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", C.reshape(-1, 3)[used].astype(np.float32).reshape(-1))
        o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), bool))
        # üstte gerçek parçalar: tahta, inşaat demiri, birkaç iri kırık
        r2 = random.Random(seed); m, MAT = K.m, K.MAT
        ht = lambda px, py: float(Z[min(X.shape[0] - 1, max(0, int((px + ex) / res))), min(X.shape[1] - 1, max(0, int((py + ey) / res)))])
        spot = lambda lo, hi: (lambda t, a: (r * t * math.cos(a) * squash[0], r * t * math.sin(a) * squash[1]))(r2.uniform(lo, hi), r2.uniform(0, 6.3))
        for k in range(planks):
            px, py = spot(0.1, 0.75)
            K.chunk(x + px, y + py, z + ht(px, py) + 0.04, r2.uniform(0.9, 1.8), 0.14, 0.032, MAT["plank"], r2)
        for k in range(rebar):
            px, py = spot(0.0, 0.6); q = Vector((r2.uniform(-1, 1), r2.uniform(-1, 1), r2.uniform(0.3, 1.0))); ln = r2.uniform(0.35, 0.95)
            p0 = Vector((x + px, y + py, z + ht(px, py) - 0.03))
            import ruinkit as RK
            RK.tube("rebar", [tuple(p0), tuple(p0 + q * ln * 0.5), tuple(p0 + q * ln + Vector((r2.uniform(-0.2, 0.2), r2.uniform(-0.2, 0.2), -r2.uniform(0, 0.25))))], 0.0085, MAT["rust"])
        for k in range(n // 3):          # gevşek duran tuğlalar
            px, py = spot(0.1, 1.15)
            K.chunk(x + px, y + py, z + ht(px, py) + 0.015, 0.225 * r2.choice((1, 1, 0.55)), 0.108, 0.062, MAT.get("brick", MAT["plank"]), r2)
        for k in range(n // 2):
            px, py = spot(0.15, 1.15); s_ = 0.03 + 0.12 * r2.random() ** 1.6
            put_rock(r2, (x + px, y + py, z + ht(px, py) + s_ * 0.3), s_)
        return o
    return pile
