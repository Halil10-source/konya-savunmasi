"""Karakter canlandırması: sayısal poz sözlükleri, iki kemikli ters kinematik ve basit ragdoll (Verlet).

Poz = düz sözlük {"kemik.x": derece, "pel.dz": metre, "fl.y": metre, ...}; verilmeyen değer 0'dır. Pozlar doğrusal
karıştırılabildiği için ara kareler (siperden kalkış, çöküş, şarjör) anahtar pozlardan üretilir. Bacaklar ve kollar
hedefe ters kinematikle gider: ayak yere, eller silaha yapışık kalır (kayma ve kopma olmaz).

Eksenler human.py ile aynı: gövde -Y'ye bakar, +X karakterin solu, +Z yukarı. Açılar dinlenme eksenlerinde:
omurga x>0 öne eğilir, üst kol x<0 öne kalkar, uyluk x<0 öne kalkar, baldır x>0 bükülür, z>0 sola döner.

Anahtarlar:
  <kemik>.x/.y/.z      ileri kinematik açı
  pel.dx/dy/dz, pel.x/y/z   leğen kayması (m) ve dönmesi (derece)
  fl.* / fr.*          sol/sağ ayak: x,y,z = ayak tarağının dinlenme yerine göre kayması (m), p = topuk kalkışı (derece),
                       r = ayak burnunun dışa dönmesi, k = dizin dışa açılması (m), ik = ağırlık (0: ileri kinematik)
  gun.x/y/z            dipçik ucunun sağ omuza göre yeri (gövde eksenleri, m); gun.p namlu yukarı, gun.w sola, gun.r yatış
  gun.kick             geri tepme (m)
  rh.<hedef>, lh.<hedef>  el hedefi ağırlıkları: grip, fore, well, pouch, rack, bolt, face, mouth, helm, knee, ground, hip
  head.look            1: baş yönü gövdeden bağımsız: gaze.p (aşağı +), gaze.w (sola +), gaze.r (yana yatma)
"""
import math, random
from mathutils import Vector, Matrix, Euler
import numpy as np

rad = math.radians


def lerp_pose(a, b, k):
    return {q: a.get(q, 0.0) * (1 - k) + b.get(q, 0.0) * k for q in set(a) | set(b)}


def add_pose(a, b, k=1.0):
    o = dict(a)
    for q, v in b.items():
        o[q] = o.get(q, 0.0) + v * k
    return o


def ss(x, a=0.0, b=1.0):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def keys(kf, t):
    """Anahtar kareler [(zaman, poz)]: aralarda yumuşak (Catmull-Rom, taşmasız) geçiş."""
    if t <= kf[0][0]:
        return dict(kf[0][1])
    if t >= kf[-1][0]:
        return dict(kf[-1][1])
    for i in range(len(kf) - 1):
        t0, a = kf[i]; t1, b = kf[i + 1]
        if t0 <= t <= t1:
            break
    u = (t - t0) / max(1e-6, t1 - t0)
    names = set(a) | set(b)
    pm = kf[i - 1] if i > 0 else kf[i]
    pn = kf[i + 2] if i + 2 < len(kf) else kf[i + 1]
    out = {}
    h = t1 - t0
    for q in names:
        p0, p1 = a.get(q, 0.0), b.get(q, 0.0)
        d = (p1 - p0) / h
        m0 = (p1 - pm[1].get(q, 0.0)) / max(1e-6, t1 - pm[0]) if i > 0 else 0.0
        m1 = (pn[1].get(q, 0.0) - p0) / max(1e-6, pn[0] - t0) if i + 2 < len(kf) else 0.0
        if d == 0.0 or m0 * d <= 0:
            m0 = 0.0
        if d == 0.0 or m1 * d <= 0:
            m1 = 0.0
        m0 = max(-3 * abs(d), min(3 * abs(d), m0)); m1 = max(-3 * abs(d), min(3 * abs(d), m1))
        u2, u3 = u * u, u * u * u
        out[q] = (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * h * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * h * m1
    return out


def _basis(u, x):
    """u boyunca, x'e yakın yan eksenli dik taban (sütunlar)."""
    u = u.normalized()
    x = x - u * x.dot(u)
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) - u * u.x
        if x.length < 1e-6:
            x = Vector((0, 1, 0))
    x.normalize()
    return Matrix((u, x, u.cross(x))).transposed()


SIDES = (("l", 1.0), ("r", -1.0))


class Rig:
    def __init__(self, ch):
        self.ch = ch
        arm = ch.h.arm
        self.arm = arm
        self.names, self.par, self.head, self.tail, self.M = [], {}, {}, {}, {}

        def walk(b):
            self.names.append(b.name)
            self.par[b.name] = b.parent.name if b.parent else None
            self.head[b.name] = b.head_local.copy(); self.tail[b.name] = b.tail_local.copy()
            self.M[b.name] = b.matrix_local.to_3x3().copy()
            for c in b.children:
                walk(c)
        for b in arm.data.bones:
            if b.parent is None:
                walk(b)
        self.fingers = [n for n in self.names if any(n.startswith(p) for p in ("index", "middle", "ring", "pinky", "thumb"))]
        self.ankle_z = self.head["foot_l"].z
        self.scale = 1.0

    # -- ters kinematik
    def _two_bone(self, S, T, a, b, pole):
        d = T - S
        L = min(max(d.length, abs(a - b) + 1e-3), a + b - 1e-3)
        dn = d.normalized() if d.length > 1e-6 else Vector((0, 0, -1))
        p = pole - dn * pole.dot(dn)
        if p.length < 1e-5:
            p = Vector((0, 1, 0)) - dn * dn.y
        p.normalize()
        ca = (a * a + L * L - b * b) / (2 * a * L)
        ca = max(-1.0, min(1.0, ca))
        E = S + dn * (a * ca) + p * (a * math.sqrt(max(0.0, 1 - ca * ca)))
        return E, S + dn * L, p

    def solve(self, P):
        """Pozu çöz: her kemiğin iskelet uzayındaki dönüş farkı D ve baş noktaları H."""
        g = P.get
        D, H = {}, {}
        self.gunM = None
        I = Matrix.Identity(3)
        pel_off = Vector((g("pel.dx", 0.0), g("pel.dy", 0.0), g("pel.dz", 0.0)))
        ch = self.ch

        def loc(n):
            x, y, z = g(n + ".x", 0.0), g(n + ".y", 0.0), g(n + ".z", 0.0)
            if n == "pelvis":
                x += g("pel.x", 0.0); y += g("pel.y", 0.0); z += g("pel.z", 0.0)
            if x == 0 and y == 0 and z == 0:
                return I
            return Euler((rad(x), rad(y), rad(z)), "XYZ").to_matrix()

        def fk(n):
            p = self.par[n]
            if p is None:
                D[n] = I.copy(); H[n] = self.head[n].copy()
                return
            D[n] = D[p] @ loc(n)
            H[n] = H[p] + D[p] @ (self.head[n] - self.head[p])
            if n == "pelvis":
                H[n] = H[n] + pel_off
        curl = g("curl", 14.0)
        limbs = {"upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r", "thigh_l", "calf_l", "foot_l", "ball_l",
                 "thigh_r", "calf_r", "foot_r", "ball_r"}
        for n in self.names:
            if n in limbs or n in self.fingers:
                continue
            if n == "head" and g("head.look", 0.0) > 0:
                w = g("head.look", 0.0)
                fk(n)
                Gz = Euler((rad(g("gaze.p", 0.0)), rad(g("gaze.r", 0.0)), rad(g("gaze.w", 0.0))), "XYZ").to_matrix()
                D[n] = D[n].to_quaternion().slerp(Gz.to_quaternion(), w).to_matrix()
                # boyun yarı yolda
                nk = "neck_01"
                D[nk] = D[self.par[nk]].to_quaternion().slerp(D[n].to_quaternion(), 0.5 * w).slerp(D[nk].to_quaternion(), 0.35).to_matrix()
                H[n] = H[nk] + D[nk] @ (self.head[n] - self.head[nk])
                continue
            fk(n)
        # bacaklar
        for s, sg in SIDES:
            th, ca, fo, ba = "thigh_" + s, "calf_" + s, "foot_" + s, "ball_" + s
            f = "f" + s
            fk(th); fk(ca); fk(fo); fk(ba)
            w = g(f + ".ik", 1.0)
            if w > 0:
                ball = self.head[ba]
                T = Vector((ball.x + g(f + ".x", 0.0) * 1.0, ball.y + g(f + ".y", 0.0), ball.z + g(f + ".z", 0.0)))
                yaw = Euler((0, 0, rad(g(f + ".r", 0.0) * sg))).to_matrix()
                Rf = yaw @ Euler((rad(g(f + ".p", 0.0)), 0, 0)).to_matrix()
                ank = T + Rf @ (self.head[fo] - ball)
                S = H[th]
                a = (self.head[ca] - self.head[th]).length; b = (self.head[fo] - self.head[ca]).length
                pole = Vector((sg * (0.12 + g(f + ".k", 0.0) * 2.0), -1.0, 0.25)) + yaw @ Vector((0, -0.3, 0))
                E, A_, p = self._two_bone(S, ank, a, b, pole)
                u, fv = (E - S), (A_ - E)
                X = p.cross(u).normalized()
                X0 = Vector((1, 0, 0))
                Dt = _basis(u, X) @ _basis(self.head[ca] - self.head[th], X0).transposed()
                Dc = _basis(fv, X) @ _basis(self.head[fo] - self.head[ca], X0).transposed()
                if w < 1:
                    Dt = D[th].to_quaternion().slerp(Dt.to_quaternion(), w).to_matrix()
                    Dc = D[ca].to_quaternion().slerp(Dc.to_quaternion(), w).to_matrix()
                    Rf = D[fo].to_quaternion().slerp(Rf.to_quaternion(), w).to_matrix()
                D[th], D[ca], D[fo] = Dt, Dc, Rf
                H[ca] = H[th] + Dt @ (self.head[ca] - self.head[th])
                H[fo] = H[ca] + Dc @ (self.head[fo] - self.head[ca])
                H[ba] = H[fo] + Rf @ (ball - self.head[fo])
                toe = yaw if g(f + ".p", 0.0) > 0 else Rf
                D[ba] = toe if w >= 1 else D[fo].to_quaternion().slerp(toe.to_quaternion(), w).to_matrix()
        # silah
        gun = getattr(ch, "gun", None)
        anch = {}
        c3 = "spine_03"

        def cpt(v):   # göğse bağlı nokta (dinlenme koordinatı)
            return H[c3] + D[c3] @ (v - self.head[c3])
        if gun is not None and g("gun.free", 0.0) < 0.5:
            GD = ch.gun_def
            for s in ("l", "r"):
                fk("upperarm_" + s)
            Sr = H["upperarm_r"]
            Rg = Euler((rad(-g("gun.p", 0.0)), rad(g("gun.r", 0.0)), rad(g("gun.w", 0.0))), "XYZ").to_matrix()
            B = Sr + Vector((g("gun.x", 0.0), g("gun.y", 0.0), g("gun.z", 0.0)))
            kick = g("gun.kick", 0.0)
            org = B - Rg @ Vector((0, GD["butt"] - kick, 0))
            self.gunM = Matrix.Translation(org) @ Rg.to_4x4()
            G = self.gunM
            for nm in ("grip", "fore", "well", "rack"):
                anch[nm] = G @ Vector(GD[nm])
            anch["slide"] = G @ (Vector(GD["fore"]) + Vector((0, 0.075 * g("gun.slide", 0.0), 0)))
            bo = g("gun.bolt", 0.0)
            kn = Vector(GD.get("bolt_knob", GD["rack"]))
            anch["bolt"] = G @ (kn + Vector((0, 0.06 * bo, 0.02)))
        hd = H["head"]; Dh = D["head"]
        eye = self.ch.h.joints["joint-l-eye"]
        hz = self.head["head"]
        face0 = Vector((0, eye.y - 0.01, eye.z + 0.045)); mouth0 = self.ch.h.joints["joint-mouth"] + Vector((0, -0.02, 0))
        anch["face"] = hd + Dh @ (face0 - hz)
        anch["mouth"] = hd + Dh @ (mouth0 - hz)
        anch["helm"] = hd + Dh @ (Vector((0, 0.02, self.ch.h.joints["joint-head-2"].z + 0.01)) - hz)
        for s, sg in SIDES:
            fk("upperarm_" + s)
        shl = self.head["upperarm_l"]
        anch["pouch"] = cpt(Vector((shl.x * 0.5, shl.y - 0.17, shl.z - 0.42)))
        anch["hip"] = H["pelvis"] + D["pelvis"] @ Vector((0.0, -0.06, 0.02))
        anch["knee"] = H["calf_l"] + Vector((0, -0.05, 0.04))
        anch["ground"] = Vector((0.18, -0.42, 0.03))
        anch["free"] = Vector((0, 0, 0))
        self.anch = anch
        for s, sg in SIDES:
            ua, la, ha = "upperarm_" + s, "lowerarm_" + s, "hand_" + s
            fk(ua); fk(la); fk(ha)
            pre = s + "h."
            W = {k: g(pre + k, 0.0) for k in anch}
            tot = sum(max(0.0, v) for v in W.values())
            iw = g(pre + "ik", None)
            if iw is None:
                iw = 1.0 if (gun is not None and g("gun.free", 0.0) < 0.5) else 0.0
            if iw <= 0:
                continue
            if tot <= 1e-4:
                if "grip" not in anch:
                    continue
                W["grip" if s == "r" else "fore"] = 1.0; tot = 1.0
            anch["free"] = Vector((g(pre + "x", 0.0), g(pre + "y", 0.0), g(pre + "z", 0.0)))
            T = sum((anch[k] * max(0.0, v) for k, v in W.items()), Vector()) / tot
            S = H[ua]
            a = (self.head[la] - self.head[ua]).length; b = (self.head[ha] - self.head[la]).length
            pole = Vector((sg * (0.55 + g(pre + "out", 0.0)), 0.55 + g(pre + "back", 0.0), -1.0 + g(pre + "up", 0.0)))
            wrist = T
            for _ in range(3):
                E, A_, p = self._two_bone(S, wrist, a, b, pole)
                wrist = T - (A_ - E).normalized() * 0.075
            E, A_, p = self._two_bone(S, wrist, a, b, pole)
            u, fv = E - S, A_ - E
            X = u.cross(p).normalized()
            X0 = Vector((1, 0, 0))
            Du = _basis(u, X) @ _basis(self.head[la] - self.head[ua], X0).transposed()
            Dl = _basis(fv, X) @ _basis(self.head[ha] - self.head[la], X0).transposed()
            if iw < 1:
                Du = D[ua].to_quaternion().slerp(Du.to_quaternion(), iw).to_matrix()
                Dl = D[la].to_quaternion().slerp(Dl.to_quaternion(), iw).to_matrix()
            D[ua], D[la] = Du, Dl
            H[la] = H[ua] + Du @ (self.head[la] - self.head[ua])
            H[ha] = H[la] + Dl @ (self.head[ha] - self.head[la])
            D[ha] = Dl @ loc(ha)
        for n in self.fingers:
            c = curl if "thumb" not in n else curl * 0.4
            side = n[-1]
            c = g("curl_" + side, c) if "thumb" not in n else c
            D[n] = D[self.par[n]] @ Euler((rad(-c), 0, 0)).to_matrix()
            H[n] = H[self.par[n]] + D[self.par[n]] @ (self.head[n] - self.head[self.par[n]])
        if "_D" in P:
            self._override(P, D, H)
        self.D, self.H = D, H
        return D, H

    def _override(self, P, D, H):
        """Ragdoll sonucu: verilen kemiklerin mutlak dönüşü; diğerleri ebeveynini izler."""
        DD = P["_D"]
        for n in self.names:
            p = self.par[n]
            if p is None:
                continue
            if n in DD:
                D[n] = DD[n]
            elif n in self.fingers:
                D[n] = D[p] @ Euler((rad(-P.get("curl", 14.0) * (0.4 if "thumb" in n else 1.0)), 0, 0)).to_matrix()
            else:
                D[n] = D[p].copy()
            H[n] = H[p] + D[p] @ (self.head[n] - self.head[p])
            if n == "pelvis":
                H[n] = P["_pel"].copy()

    def apply(self, P):
        D, H = self.solve(P)
        pbs = self.arm.pose.bones
        for n in self.names:
            p = self.par[n]
            pb = pbs[n]
            if p is None:
                pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
                continue
            R = D[p].transposed() @ D[n]
            M = self.M[n]
            pb.rotation_quaternion = (M.transposed() @ R @ M).to_quaternion()
            if n == "pelvis":
                pb.location = M.transposed() @ (H[n] - self.head[n])
        return D, H


# ---------------------------------------------------------------- ragdoll

class Ragdoll:
    """Parçacık + mesafe kısıtı (Verlet). Gövde yarı katı, diz ve dirsek ters bükülmez, zemin sürtünmeli.
    Kas: başlangıç duruşuna çeken, zamanla sönen yay (ani ölümde hemen, ağır yaralıda geç gevşer)."""
    P = ["head", "neck", "shl", "shr", "ell", "elr", "hal", "har", "hil", "hir", "knl", "knr", "anl", "anr", "tol", "tor", "fil", "fir"]
    RAD = {"head": 0.1, "neck": 0.08, "shl": 0.09, "shr": 0.09, "ell": 0.045, "elr": 0.045, "hal": 0.035, "har": 0.035, "hil": 0.11, "hir": 0.11,
           "knl": 0.06, "knr": 0.06, "anl": 0.045, "anr": 0.045, "tol": 0.03, "tor": 0.03, "fil": 0.025, "fir": 0.025}
    MASS = {"head": 4.5, "neck": 6, "shl": 9, "shr": 9, "hil": 10, "hir": 10, "knl": 5, "knr": 5, "anl": 2.5, "anr": 2.5, "ell": 1.8, "elr": 1.8,
            "hal": 1.0, "har": 1.0, "tol": 0.8, "tor": 0.8, "fil": 0.4, "fir": 0.4}

    def __init__(self, rig, seed=0, fat=1.0):
        self.rig = rig
        self.rng = random.Random(seed)
        r = rig
        J = r.ch.h.joints
        self.rest = {"head": Vector((0, r.head["head"].y, J["joint-head-2"].z - 0.09)), "neck": r.head["neck_01"].copy()}
        for s in ("l", "r"):
            self.rest["sh" + s] = r.head["upperarm_" + s].copy(); self.rest["el" + s] = r.head["lowerarm_" + s].copy()
            self.rest["ha" + s] = r.head["hand_" + s].copy(); self.rest["fi" + s] = r.head["hand_" + s] + (r.head["hand_" + s] - r.head["lowerarm_" + s]).normalized() * 0.13
            self.rest["hi" + s] = r.head["thigh_" + s].copy(); self.rest["kn" + s] = r.head["calf_" + s].copy()
            self.rest["an" + s] = r.head["foot_" + s].copy(); self.rest["to" + s] = r.head["ball_" + s].copy()
        self.idx = {n: i for i, n in enumerate(self.P)}
        self.rr = np.array([self.RAD[n] * (fat if n in ("hil", "hir", "shl", "shr", "neck") else 1.0) for n in self.P])
        self.w = np.array([1.0 / self.MASS[n] for n in self.P]); self.m = 1.0 / self.w
        L = []

        def c(a, b, k=1.0):
            L.append((self.idx[a], self.idx[b], (self.rest[a] - self.rest[b]).length, k))
        for a, b in (("shl", "shr"), ("hil", "hir"), ("neck", "shl"), ("neck", "shr"), ("shl", "hil"), ("shr", "hir"), ("shl", "hir"), ("shr", "hil"),
                     ("neck", "hil"), ("neck", "hir")):
            c(a, b, 1.0 if a != "neck" or b.startswith("sh") else 0.4)
        c("head", "neck")
        c("head", "shl", 0.06); c("head", "shr", 0.06)
        for s in ("l", "r"):
            for a, b in (("sh", "el"), ("el", "ha"), ("ha", "fi"), ("hi", "kn"), ("kn", "an"), ("an", "to")):
                c(a + s, b + s)
            c("el" + s, "fi" + s, 0.25)
            c("kn" + s, "to" + s, 0.3)
        self.cons = L

    def from_pose(self, P):
        D, H = self.rig.solve(P)
        X = np.zeros((len(self.P), 3))

        def put(n, v):
            X[self.idx[n]] = v
        R = self.rig
        put("head", H["head"] + D["head"] @ (self.rest["head"] - R.head["head"])); put("neck", H["neck_01"])
        for s in ("l", "r"):
            put("sh" + s, H["upperarm_" + s]); put("el" + s, H["lowerarm_" + s]); put("ha" + s, H["hand_" + s])
            put("fi" + s, H["hand_" + s] + D["hand_" + s] @ (self.rest["fi" + s] - R.head["hand_" + s]))
            put("hi" + s, H["thigh_" + s]); put("kn" + s, H["calf_" + s]); put("an" + s, H["foot_" + s]); put("to" + s, H["ball_" + s])
        return X

    def run(self, P0, vel, dur=1.2, dt=1 / 240.0, muscle=0.15, mleg=None, gravity=9.81, ground=0.0, hooks=None, fric=0.55, bounce=0.0, drag=0.4):
        """vel: {parça: (vx,vy,vz)} m/s, "all" hepsine. Dönen: her adımda konumlar (n, 18, 3)."""
        X = self.from_pose(P0)
        if ground is not None:
            low = (X[:, 2] - self.rr).min()
            X[:, 2] -= min(0.0, low - ground)
        V = np.zeros_like(X)
        for k, v in vel.items():
            v = np.array(v, float)
            if k == "all":
                V += v
            elif k == "spinz":     # düşey eksen etrafında dönme (rad/s)
                c_ = X.mean(0); V[:, 0] += -v[2] * (X[:, 1] - c_[1]); V[:, 1] += v[2] * (X[:, 0] - c_[0])
            elif k == "spinx":     # yanal eksen (takla)
                c_ = X.mean(0); V[:, 1] += -v[0] * (X[:, 2] - c_[2]); V[:, 2] += v[0] * (X[:, 1] - c_[1])
            elif k == "spiny":
                c_ = X.mean(0); V[:, 0] += v[1] * (X[:, 2] - c_[2]); V[:, 2] += -v[1] * (X[:, 0] - c_[0])
            else:
                V[self.idx[k]] += v
        prev = X - V * dt
        base = X - X[[self.idx["hil"], self.idx["hir"]]].mean(0)
        leg = np.array([n[:2] in ("kn", "an", "to") for n in self.P])
        n = int(dur / dt)
        out = np.zeros((n + 1,) + X.shape); out[0] = X
        g = np.array([0, 0, -gravity])
        ia = np.array([c[0] for c in self.cons]); ib = np.array([c[1] for c in self.cons])
        ln = np.array([c[2] for c in self.cons]); kk = np.array([c[3] for c in self.cons])
        order = list(range(len(self.cons)))
        for i in range(1, n + 1):
            tt = i * dt
            vel_ = (X - prev) * (1.0 - drag * dt)
            prev = X.copy()
            X = X + vel_ + g * dt * dt
            # kas: gövdeye göre başlangıç duruşuna çekilme
            ma = max(0.0, 1.0 - tt / max(1e-3, muscle)); ml = max(0.0, 1.0 - tt / max(1e-3, mleg if mleg is not None else muscle))
            if ma > 0 or ml > 0:
                R = self._torso_rot(X)
                tgt = X[[self.idx["hil"], self.idx["hir"]]].mean(0) + base @ (self._R0.T @ R) if hasattr(self, "_R0") else None
                if tgt is None:
                    self._R0 = R
                else:
                    kf = np.where(leg, ml, ma)[:, None] * 0.022
                    d_ = (tgt - X) * kf
                    X = X + self._internal(X, d_)
            if hooks:
                hooks(self, tt, X, prev)
            for it in range(14):
                for j in order:
                    a, b = ia[j], ib[j]
                    d = X[b] - X[a]
                    L = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) + 1e-9
                    wa, wb = self.w[a], self.w[b]
                    f = (L - ln[j]) / L * kk[j] / (wa + wb)
                    X[a] += d * (f * wa); X[b] -= d * (f * wb)
                self._limits(X, 1.0 if tt < 0.6 else max(0.0, 1.0 - (tt - 0.6) / 0.25))
                if ground is not None:
                    pen = ground + self.rr - X[:, 2]
                    hit = pen > 0
                    if hit.any():
                        X[hit, 2] += pen[hit]
            if ground is not None:
                hit = X[:, 2] <= ground + self.rr + 1e-4
                # sürtünme ve sekme: yatay hız kırılır, düşey hız sönümlenir
                dxy = X[hit, :2] - prev[hit, :2]
                prev[hit, :2] = X[hit, :2] - dxy * (1.0 - fric * min(1.0, dt * 60))
                vz = X[hit, 2] - prev[hit, 2]
                prev[hit, 2] = X[hit, 2] - np.where(vz < 0, -vz * bounce, vz * 0.5)
            out[i] = X
        if hasattr(self, "_R0"):
            del self._R0
        import os
        if os.environ.get("RAGDBG"):
            Ragdoll.n_dbg = getattr(Ragdoll, "n_dbg", 0) + 1
            np.save("%s/%02d_%s.npy" % (os.environ["RAGDBG"], Ragdoll.n_dbg, getattr(self, "tag", "r")), out[::12])
        return out

    def _internal(self, X, d):
        """İç kuvvet: net itme ve net dönme bırakmayacak biçimde düzelt (gövde kendi kendini fırlatmasın)."""
        m = self.m[:, None]; M = m.sum()
        d = d - (d * m).sum(0) / M
        c = (X * m).sum(0) / M; r = X - c
        L = (np.cross(r, d) * m).sum(0)
        r2 = (r * r).sum(1)
        I = (self.m * r2).sum() * np.eye(3) - (r * m).T @ r
        w = np.linalg.solve(I + np.eye(3) * 1e-6, L)
        return d - np.cross(w, r)

    def _torso_rot(self, X):
        i = self.idx
        up = (X[i["shl"]] + X[i["shr"]]) / 2 - (X[i["hil"]] + X[i["hir"]]) / 2
        up /= np.linalg.norm(up) + 1e-9
        x = X[i["shl"]] - X[i["shr"]] + X[i["hil"]] - X[i["hir"]]
        x -= up * x.dot(up); x /= np.linalg.norm(x) + 1e-9
        y = np.cross(up, x)
        return np.stack([x, y, up])       # satırlar: eksenler

    def _limits(self, X, kl=1.0):
        """Diz yalnız geriye, dirsek yalnız öne bükülür; baş göğse/sırta gömülmez."""
        i = self.idx
        R = self._torso_rot(X)
        xax, yax = R[0], R[1]            # y: geri
        for s, sg in SIDES:
            H, K, A_ = X[i["hi" + s]], X[i["kn" + s]], X[i["an" + s]]
            d = A_ - H; L = np.linalg.norm(d) + 1e-9; dn = d / L
            mid = K - H; off = mid - dn * mid.dot(dn)
            # diz, kalça-bilek doğrusunun "ön" tarafında kalmalı: ön = gövde yan ekseni x bacak
            fr = np.cross(dn, xax)
            e = off.dot(fr)
            if e < 0.004:
                push = fr * (0.004 - e) * 0.5 * kl
                X[i["kn" + s]] += push; X[i["hi" + s]] -= push * 0.25; X[i["an" + s]] -= push   # momentum korunur
            S, E, W = X[i["sh" + s]], X[i["el" + s]], X[i["ha" + s]]
            if (W - S).dot(W - S) < 0.02:      # el omuza yapışmasın
                X[i["ha" + s]] += (W - S) * 0.1
        hd, nk = X[i["head"]], X[i["neck"]]
        up = R[2]
        e = (hd - nk).dot(up) / (np.linalg.norm(hd - nk) + 1e-9)
        if e < 0.35:
            X[i["head"]] += up * (0.35 - e) * 0.05
        # bacaklar iç içe geçmesin
        d = X[i["knl"]] - X[i["knr"]]; L = np.linalg.norm(d) + 1e-9
        if L < 0.13:
            X[i["knl"]] += d / L * (0.13 - L) / 2; X[i["knr"]] -= d / L * (0.13 - L) / 2

    # -- parçacık -> kemik dönüşleri
    def to_pose(self, X, curl=20.0):
        i = self.idx
        v = lambda n: Vector(X[i[n]])
        r = self.rest
        D = {}

        def frame(up, x):
            return _basis(up, x)
        hm, hm0 = (v("hil") + v("hir")) / 2, (r["hil"] + r["hir"]) / 2
        sm, sm0 = (v("shl") + v("shr")) / 2, (r["shl"] + r["shr"]) / 2
        pel = frame(sm - hm, v("hil") - v("hir")) @ frame(sm0 - hm0, r["hil"] - r["hir"]).transposed()
        che = frame(sm - hm, v("shl") - v("shr")) @ frame(sm0 - hm0, r["shl"] - r["shr"]).transposed()
        qp, qc = pel.to_quaternion(), che.to_quaternion()
        D["pelvis"] = pel
        D["spine_01"] = qp.slerp(qc, 0.33).to_matrix(); D["spine_02"] = qp.slerp(qc, 0.66).to_matrix(); D["spine_03"] = che
        for s in ("l", "r"):
            D["clavicle_" + s] = che
        # baş
        h_ = v("head") - v("neck"); h0 = r["head"] - r["neck"]
        swing = (che @ h0).rotation_difference(h_)
        Dh = swing.to_matrix() @ che
        D["neck_01"] = qc.slerp(Dh.to_quaternion(), 0.55).to_matrix(); D["head"] = Dh
        for s, sg in SIDES:
            for (a, b, c, up_, lo_, sgn) in (("sh", "el", "ha", "upperarm_", "lowerarm_", 1), ("hi", "kn", "an", "thigh_", "calf_", -1)):
                u, f = v(b + s) - v(a + s), v(c + s) - v(b + s)
                u0, f0 = r[b + s] - r[a + s], r[c + s] - r[b + s]
                par = che if sgn == 1 else pel
                X0 = Vector((1, 0, 0))
                n = f.cross(u) if sgn == 1 else u.cross(f)
                fallback = (par @ u0).rotation_difference(u).to_matrix() @ par @ X0
                k = min(1.0, n.length / (u.length * f.length + 1e-9) / 0.35)
                if n.length > 1e-6:
                    n.normalize()
                    if n.dot(fallback) < 0:
                        n = -n if sgn == -1 else n
                    xa = (fallback * (1 - k) + n * k)
                else:
                    xa = fallback
                Du = _basis(u, xa) @ _basis(u0, X0).transposed()
                Dl = _basis(f, xa) @ _basis(f0, X0).transposed()
                D[up_ + s] = Du; D[lo_ + s] = Dl
            f = v("fi" + s) - v("ha" + s)
            D["hand_" + s] = (D["lowerarm_" + s] @ (r["fi" + s] - r["ha" + s])).rotation_difference(f).to_matrix() @ D["lowerarm_" + s]
            t = v("to" + s) - v("an" + s); t0 = r["to" + s] - r["an" + s]
            D["foot_" + s] = (D["calf_" + s] @ t0).rotation_difference(t).to_matrix() @ D["calf_" + s]
            D["ball_" + s] = D["foot_" + s]
        # leğen kemiğinin başı: kalça ortasından dinlenme farkıyla
        pp = hm + pel @ (self.rig.head["pelvis"] - hm0)
        return {"_D": D, "_pel": pp, "curl": curl, "gun.free": 1.0}
