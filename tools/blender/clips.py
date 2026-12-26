"""Gece karakterlerinin klipleri (pozlar): savunmacı siper hareketleri ve zombi türlerinin yürüyüş/saldırı/ölümleri.
sheets.py'den sonra build_humans.py ad alanında çalışır. Açılar ve anahtarlar: anim.py.

Siper ölçüleri (harita ile ortak): alçak torba üstü 0.80 m, adamdan 0.45 m ileride; teras korkuluğu 1.20 m / 0.42 m;
keskin nişancı penceresinin eşiği 1.00 m / 0.30 m. Siper -Y tarafındadır.
"""
from anim import keys, lerp_pose, add_pose, ss, rad

# ================================================================ savunmacılar

GX = {   # silaha göre omuz/namlu farkları: dipçik omuz çukurunda
    "rifle": {}, "shotgun": {}, "smg": {"gun.z": 0.0}, "sniper": {}, "lmg": {"gun.z": -0.03}, "glauncher": {}, "flame": {},
}


def _hold(P, kind, aimk=1.0):
    return P


def crew_base():
    B = {}
    # ---- alçak siper: sağ diz yerde, sol diz torbaya dayalı, silah torbanın üstünde
    aim = {"pel.dz": -0.435, "pel.dy": 0.0, "pel.x": 8, "pel.z": -18, "spine_01.x": 5, "spine_02.x": 6, "spine_03.x": 6, "spine_02.z": -8, "spine_03.z": -6,
           "neck_01.y": -9, "neck_01.x": 4, "head.look": 1, "gaze.p": 5, "gaze.r": -9, "gaze.w": 1,
           "fl.x": -0.05, "fl.y": -0.17, "fl.z": 0.0, "fl.r": 6, "fr.x": -0.02, "fr.y": 0.5, "fr.p": 62, "fr.z": 0.02, "fr.r": 14, "fr.k": 0.1,
           "gun.x": 0.055, "gun.y": -0.035, "gun.z": -0.03, "gun.p": 0.5, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.25, "lh.out": -0.35, "clavicle_r.y": 6, "clavicle_l.y": 0}
    duck = {"pel.dz": -0.665, "pel.dy": 0.31, "pel.x": 16, "pel.z": -12, "spine_01.x": 17, "spine_02.x": 15, "spine_03.x": 12, "spine_02.z": -6, "spine_03.z": -4,
            "neck_01.x": 4, "head.look": 1, "gaze.p": 24, "gaze.r": -3, "gaze.w": -6,
            "fl.x": -0.04, "fl.y": 0.02, "fl.r": 8, "fl.k": 0.12, "fr.x": -0.02, "fr.y": 0.56, "fr.p": 68, "fr.z": 0.02, "fr.r": 16, "fr.k": 0.2,
            "gun.x": 0.07, "gun.y": 0.03, "gun.z": -0.24, "gun.p": 50, "gun.w": 22, "gun.r": -10, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.35, "lh.out": 0.05,
            "clavicle_l.y": 6, "clavicle_r.y": -6}
    # ---- yüksek siper (teras): öne eğik ayakta, ön kollar korkulukta
    aimh = {"pel.dz": -0.075, "pel.dy": 0.13, "pel.x": 9, "pel.z": -20, "spine_01.x": 6, "spine_02.x": 5, "spine_03.x": 5, "spine_02.z": -7, "spine_03.z": -5,
            "neck_01.y": -9, "neck_01.x": 5, "head.look": 1, "gaze.p": 6, "gaze.r": -9, "gaze.w": 1,
            "fl.x": -0.04, "fl.y": -0.06, "fl.r": 8, "fr.x": -0.01, "fr.y": 0.42, "fr.p": 14, "fr.r": 26, "fr.k": 0.05,
            "gun.x": 0.055, "gun.y": -0.035, "gun.z": -0.02, "gun.p": -1.5, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.3, "lh.out": -0.3, "clavicle_r.y": 6}
    B["aim"], B["duck"], B["aimh"] = aim, duck, aimh
    return B


def breathe(P, t, k=1.0, sway=1.0):
    """Nefes: göğüs kalkar, omuz ve silah hafifçe dolanır (kapalı döngü)."""
    a = math.sin(2 * math.pi * t); c = math.cos(2 * math.pi * t)
    return add_pose(P, {"spine_02.x": -1.1 * a, "spine_03.x": -1.3 * a, "pel.dz": 0.004 * a, "clavicle_l.y": -1.5 * a, "clavicle_r.y": 1.5 * a,
                        "gun.z": 0.004 * a, "gun.p": 0.45 * a * sway, "gun.w": 0.55 * c * sway, "gaze.p": -0.8 * a}, k)


def recoil(P, t, k, prof):
    """Atış anı: t=0 tepe. Omuz geri itilir, namlu kalkar, baş sarsılır, sonra yerine oturur."""
    e = prof(t)
    return add_pose(P, {"gun.kick": 0.9 * k * e, "gun.p": 55 * k * e, "gun.w": -14 * k * e, "spine_03.x": -90 * k * e, "spine_02.x": -45 * k * e, "spine_03.z": -70 * k * e,
                        "clavicle_r.y": -110 * k * e, "gaze.p": -45 * k * e, "gaze.r": -40 * k * e, "pel.dy": 0.3 * k * e, "neck_01.x": 40 * k * e})


def crew_clips(ch):
    kind = ch.gkind
    B = crew_base()
    aim, duck, aimh = [add_pose(B[n], {}) for n in ("aim", "duck", "aimh")]
    if kind == "flame":       # alev makinesi: boru koltuk altında, omuza dayanmaz
        for A in (aim, aimh):
            A.update({"gun.z": -0.1, "gun.y": 0.1, "gun.x": 0.0, "gun.p": 5, "gaze.p": 3, "gaze.r": -2, "neck_01.y": -2, "rh.back": 0.6, "rh.out": 0.5})
        duck.update({"gun.p": 38, "gun.z": -0.2})
    elif kind == "glauncher":
        for A in (aim, aimh):
            A["gun.p"] = 5
    out = {}
    D7 = [-60, -40, -20, 0, 20, 40, 60]
    D3 = [-40, 0, 40]
    if ch.name.startswith("hero"):
        D7 = [-80] + D7 + [80]
    N = lambda lst, **kw: dict(poses=[(p,) for p in lst], **kw)
    # --- siperde sinmiş: nefes nefese, omuzlar kalkıp iner
    out["duck"] = N([breathe(duck, i / 4.0, 1.7, 0.6) for i in range(4)], dirs=D7, loop=True, cover="low")
    # --- kalkış: önce baş ve gözler, sonra gövde; silah en son oturur
    peek = lerp_pose(duck, aim, 0.5)
    peek = add_pose(peek, {"gun.z": -0.05, "gun.p": 8, "gun.w": -6, "gaze.p": -8, "spine_02.x": 3})
    out["rise"] = N([keys([(0, duck), (0.45, peek), (1, aim)], t) for t in (0.2, 0.42, 0.64, 0.84)], dirs=D7, cover="low")
    out["aim"] = N([breathe(aim, i / 4.0, 1.0) for i in range(4)], dirs=D7, loop=True, cover="low")
    k = GUNS[kind]["kick"]
    prof = lambda t: {0: 1.0, 1: 0.55, 2: -0.12, 3: 0.03}[t]

    def fire(A):
        fr = [recoil(A, i, k, prof) for i in range(4)]
        if kind == "shotgun":
            for sl, wob in ((0.35, 0.5), (1.0, 1.0), (0.55, 0.6), (0.0, 0.1)):
                fr.append(add_pose(A, {"gun.slide": sl, "gun.p": 5 * wob, "gun.r": -6 * wob, "spine_03.z": -3 * wob, "gun.z": -0.012 * wob, "gaze.p": 3 * wob}))
        elif kind == "sniper":
            for bo, w, wob in ((0.15, 1, 0.6), (1.0, 1, 1.0), (0.9, 1, 1.0), (0.1, 1, 0.6), (0.0, 0.3, 0.2)):
                fr.append(add_pose(A, {"gun.bolt": bo, "rh.bolt": w * 3, "rh.grip": -w if w >= 1 else 0, "gun.p": 3 * wob, "gun.r": 7 * wob, "gaze.r": 5 * wob, "spine_03.z": -3 * wob,
                                       "rh.out": 0.25}))
        return fr
    out["fire"] = N(fire(aim), dirs=D7, cover="low")
    # --- şarjör değiştirme: siperin arkasında, silah kucakta sağa yatık
    rl = add_pose(duck, {"pel.dz": 0.07, "pel.x": -5, "spine_01.x": -6, "spine_02.x": -5, "spine_03.x": -4, "gun.p": -16, "gun.w": 0, "gun.r": 40, "gun.x": 0.02, "gun.y": -0.06, "gun.z": 0.03, "gaze.p": 12, "gaze.w": 12, "gaze.r": 4})
    H = {"lh.fore": -1}
    is_shell = kind in ("shotgun", "glauncher")
    seq = [
        (0.00, rl),
        (0.12, add_pose(rl, dict(H, **{"lh.well": 1, "gun.r": 8}))),
        (0.26, add_pose(rl, dict(H, **{"lh.pouch": 1, "gun.mag": 1, "gun.p": -5, "gaze.w": 8, "gaze.p": 8}))),
        (0.40, add_pose(rl, dict(H, **{"lh.pouch": 1, "gun.p": -5, "gun.r": 10, "gaze.p": 12, "gaze.w": 10}))),
        (0.58, add_pose(rl, dict(H, **{"lh.well": 1, "gun.r": 12, "gun.p": 3}))),
        (0.66, add_pose(rl, dict(H, **{"lh.well": 1, "gun.z": 0.02, "gun.r": 4, "gun.p": 7}))),
        (0.78, add_pose(rl, dict(H, **{"lh.rack": 1, "gun.r": -10, "gun.p": 6, "gun.w": -4}))),
        (0.88, add_pose(rl, dict(H, **{"lh.rack": 1, "gun.r": -14, "gun.p": 9, "gun.w": -8, "gun.kick": 0.02, "gaze.p": -8}))),
        (1.00, duck)]
    fr = []
    for i in range(10):
        t = (i + 0.5) / 10.0
        p = keys(seq, t)
        p["gun.mag"] = 1.0 if (0.13 < t < 0.3) or (0.4 < t < 0.6) else 0.0
        p["gun.hide_mag"] = 1.0 if 0.3 <= t <= 0.4 else 0.0
        if is_shell:
            p["gun.mag"] = 1.0 if 0.38 < t < 0.6 else 0.0; p["gun.hide_mag"] = 0.0
            p["gun.slide"] = {8: 1.0}.get(i, 0.0) if kind == "shotgun" else 0.0
        fr.append(p)
    out["reload"] = N(fr, dirs=D3, cover="low")
    # --- irkilme: yakına düşen patlama / isabet: başını kolunun altına gömer
    fl_ = add_pose(duck, {"pel.dz": -0.02, "spine_01.x": 7, "spine_02.x": 6, "spine_03.x": 6, "gaze.p": 24, "gaze.w": 16, "gaze.r": 8, "lh.fore": -1, "lh.helm": 1, "gun.z": -0.02, "gun.w": 8,
                          "clavicle_l.y": -14, "clavicle_r.y": 14, "pel.dy": 0.02, "lh.up": 0.8})
    out["flinch"] = N([lerp_pose(duck, fl_, 0.45), add_pose(fl_, {"pel.dz": 0.012, "spine_02.x": 2}), add_pose(fl_, {"spine_02.x": -2, "gaze.p": -5})], dirs=D3, cover="low")
    # --- yana bakış ve bağırma: sağa döner, eli ağzında
    lk = add_pose(duck, {"spine_01.x": -4, "spine_02.x": -4, "spine_02.z": -10, "spine_03.z": -10, "gaze.p": -18, "gaze.w": -58, "pel.dz": 0.03})
    sh_ = add_pose(lk, {"lh.fore": -1, "lh.mouth": 1, "lh.out": 0.3, "gaze.p": -8, "spine_03.x": 4, "lh.up": 0.4})
    out["look"] = N([lerp_pose(duck, lk, 0.5), lk, lerp_pose(lk, sh_, 0.7), sh_, add_pose(sh_, {"spine_03.x": 5, "gaze.p": 5, "gun.z": -0.01})], dirs=D3, cover="low")
    # --- sakin an: alnını koluyla siler, sonra silaha bakar
    sw = add_pose(duck, {"spine_01.x": -8, "spine_02.x": -7, "spine_03.x": -4, "pel.dz": 0.05, "gaze.p": -4, "gaze.w": 4, "lh.fore": -1, "lh.face": 1, "lh.up": 0.9, "lh.out": 0.5, "gun.z": -0.05, "gun.p": -6})
    ck = add_pose(duck, {"spine_01.x": -4, "spine_02.x": -4, "pel.dz": 0.04, "gun.r": 48, "gun.p": -6, "gun.w": -20, "gun.z": 0.05, "gaze.p": 20, "gaze.w": 22, "gaze.r": 6})
    out["calm"] = N([lerp_pose(duck, sw, 0.6), sw, add_pose(sw, {"lh.x": 0, "gaze.w": -14, "gaze.r": -6, "spine_03.z": 4}), lerp_pose(sw, ck, 0.6), ck, add_pose(ck, {"gun.r": -20, "gaze.w": -6})],
                    dirs=D3, cover="low")
    # --- ağır yaralı: torbaya yığılmış, eli karnında, başı düşük
    wd = {"pel.dz": -0.79, "pel.dy": 0.12, "pel.x": 6, "pel.z": -46, "spine_01.x": 14, "spine_02.x": 14, "spine_03.x": 12, "spine_02.y": 7, "neck_01.x": 16, "head.look": 0.9, "gaze.p": 44, "gaze.w": -34, "gaze.r": 14,
          "fl.x": 0.02, "fl.y": -0.16, "fl.r": 20, "fl.k": 0.3, "fr.x": -0.1, "fr.y": -0.05, "fr.p": 0, "fr.r": 40, "fr.k": 0.35,
          "gun.x": 0.1, "gun.y": -0.12, "gun.z": -0.42, "gun.p": 8, "gun.w": 34, "gun.r": 60, "rh.grip": 1, "lh.hip": 1, "lh.out": 0.3, "clavicle_l.y": 8, "clavicle_r.y": -8}
    out["wound"] = N([lerp_pose(duck, wd, 0.55), breathe(wd, 0.25, 2.2), breathe(wd, 0.75, 2.2)], dirs=D3, cover="low")
    # --- yüksek siper
    dh = add_pose(duck, {"pel.dz": 0.12})
    mid = lerp_pose(duck, aimh, 0.5); mid = add_pose(mid, {"gun.z": -0.05, "gun.p": 5, "pel.x": 5, "spine_01.x": 4, "gaze.p": -6})
    if ch.name.startswith("hero"):
        # --- elle atış (bomba, molotof, işaret fişeği): silah sol elde aşağı iner, pimi çeker, gerilir, savurur, toparlanır
        R_ = lambda x, y, z: {"rh.grip": -1, "rh.free": 1, "rh.x": x, "rh.y": y, "rh.z": z}
        lo = dict(add_pose(aim, {"gun.p": 46, "gun.w": 26, "gun.z": -0.2, "gun.x": 0.05, "gaze.r": 7}), **{"lh.out": 0.05})
        t0 = dict(add_pose(lo, {"pel.dz": 0.1, "gaze.p": 14}), **R_(-0.02, -0.30, 1.06)); t0.update({"rh.out": 0.35})
        t1 = dict(add_pose(lo, {"pel.dz": 0.26, "pel.x": -10, "pel.dy": 0.07, "spine_01.x": -6, "spine_02.x": -9, "spine_03.x": -10, "spine_02.z": -14, "spine_03.z": -16, "gaze.p": -8, "clavicle_r.y": 6}), **R_(-0.46, 0.33, 1.56))
        t1.update({"rh.out": 0.6, "rh.up": 0.7})
        t2 = dict(add_pose(lo, {"pel.dz": 0.27, "pel.dy": -0.07, "spine_01.x": 3, "spine_02.x": 4, "spine_03.x": 5, "spine_02.z": 17, "spine_03.z": 18, "pel.z": 14, "gaze.p": -4}), **R_(-0.2, -0.42, 1.84))
        t2.update({"rh.out": 0.4, "rh.up": 0.9})
        t3 = dict(add_pose(lo, {"pel.dz": 0.16, "pel.dy": -0.1, "spine_01.x": 9, "spine_02.x": 12, "spine_03.x": 12, "spine_02.z": 24, "spine_03.z": 26, "pel.z": 18, "gaze.p": -2}), **R_(0.12, -0.56, 0.98))
        t3.update({"rh.out": 0.3})
        out["throw"] = N([t0, lerp_pose(t0, t1, 0.55), t1, lerp_pose(t1, t2, 0.5), t2, t3, lerp_pose(t3, aim, 0.5)], dirs=[-60, -30, 0, 30, 60], cover="low", cell=1.12)
    if not ch.name.startswith("hero"):
        out["rise_hi"] = N([keys([(0, duck), (0.5, mid), (1, aimh)], t) for t in (0.17, 0.34, 0.52, 0.7, 0.87)], dirs=D7, cover="high")
        out["aim_hi"] = N([breathe(aimh, i / 4.0, 1.0) for i in range(4)], dirs=D7, loop=True, cover="high")
        out["fire_hi"] = N(fire(aimh), dirs=D7, cover="high")
    # --- ölüm: vurulunca geriye savrulur, dizleri çözülür, silah elinden düşer
    for cn, A, seed in (("die", aim, 4), ("die_hi", aimh, 9)):
        if cn == "die_hi" and ch.name.startswith("hero"):
            continue
        out[cn] = crew_death(ch, A, seed, D3, "low" if cn == "die" else "high")
    # --- koşu: eğik, silah çapraz
    out["run"] = N([crew_run(i / 8.0) for i in range(8)], dirs=[-180, -135, -90, -45, 0, 45, 90, 135], loop=True)
    if ch.name in ("survivor1_sniper", "survivor3_sniper"):
        out.update(perch_clips(ch, fire))
    return out


def crew_run(t):
    P = {"pel.dz": -0.07, "pel.x": 12, "spine_01.x": 8, "spine_02.x": 6, "spine_03.x": 4, "head.look": 0.9, "gaze.p": 8,
         "gun.x": 0.12, "gun.y": -0.12, "gun.z": -0.26, "gun.p": 24, "gun.w": 48, "gun.r": -10, "rh.out": 0.4, "lh.out": 0.1}
    a = 2 * math.pi * t
    for s, ph in (("l", 0.0), ("r", math.pi)):
        c = a + ph
        y = 0.13 - 0.36 * math.cos(c)          # +: arkada
        lift = max(0.0, math.sin(c + math.pi)) if True else 0
        # c: 0 önde basar -> pi arkada; pi..2pi havada öne gelir
        u = (c % (2 * math.pi)) / (2 * math.pi)
        if u < 0.4:
            y = -0.3 + 0.75 * (u / 0.4); z = 0.0; p = 40 * ss(u, 0.2, 0.4)
        else:
            v = (u - 0.4) / 0.6
            y = 0.45 - 0.75 * ss(v); z = 0.34 * math.sin(math.pi * min(1.0, v * 1.02)) ** 0.8; p = 70 * (1 - ss(v, 0.2, 0.75)) - 12 * ss(v, 0.75, 1)
        P["f%s.y" % s] = y; P["f%s.z" % s] = z; P["f%s.p" % s] = p; P["f%s.x" % s] = -0.09
    P["pel.dz"] += 0.03 * math.cos(2 * a - 1.8)
    P["pel.z"] = 7 * math.cos(a); P["spine_02.z"] = -6 * math.cos(a); P["spine_03.z"] = -5 * math.cos(a)
    P["gun.z"] += 0.012 * math.cos(2 * a); P["gun.w"] += 5 * math.sin(a)
    return P


def crew_death(ch, A, seed, dirs, cover):
    rig = ch.rig
    rd = Ragdoll(rig, seed)
    rig.solve(A); G0 = rig.gunM.copy()
    X = rd.run(A, {"head": (0.4, 2.4, 0.2), "shl": (0.2, 2.0, 0.3), "shr": (0.5, 1.4, 0.2), "neck": (0.2, 2.0, 0.2), "all": (0.15, 0.3, 0.0), "har": (-0.8, 0.6, 1.0), "hal": (1.0, 0.4, 1.6)},
               dur=1.5, muscle=0.5, mleg=0.35)
    n = len(X) - 1
    ts = [0.05, 0.14, 0.24, 0.35, 0.48, 0.64, 0.85, 1.5]
    q0 = G0.to_quaternion(); p0 = G0.to_translation()
    q1 = Euler((rad(4), rad(86), rad(62)), "XYZ").to_quaternion()
    poses = []
    for t in ts:
        i = min(n, int(t * 240))
        P = rd.to_pose(X[i], 26)
        k = min(1.0, t / 0.55)
        z = max(0.05, p0.z + 0.6 * t - 4.9 * t * t)
        P["_gun"] = Matrix.Translation(Vector((p0.x - 0.35 * k, p0.y + 0.28 * k, z))) @ q0.slerp(q1, ss(k)).to_matrix().to_4x4()
        poses.append((P, Matrix(), False))
    return {"poses": poses, "dirs": dirs, "cover": cover}


def perch_clips(ch, fire):
    """Pencere eşiğinde keskin nişancı: ayakta, iki ön kol eşikte, sağa ve hafif aşağı nişan."""
    A = {"pel.dz": -0.12, "pel.dy": 0.2, "pel.x": 16, "pel.z": -16, "spine_01.x": 11, "spine_02.x": 9, "spine_03.x": 8, "spine_02.z": -6, "spine_03.z": -4,
         "neck_01.y": -8, "neck_01.x": -2, "head.look": 1, "gaze.p": 9, "gaze.r": -8, "gaze.w": 1,
         "fl.x": -0.03, "fl.y": 0.04, "fl.r": 10, "fr.x": 0.0, "fr.y": 0.46, "fr.p": 12, "fr.r": 24,
         "gun.x": 0.055, "gun.y": -0.035, "gun.z": -0.03, "gun.p": -5, "rh.grip": 1, "lh.fore": 1, "rh.out": 0.45, "lh.out": 0.1, "clavicle_r.y": 6}
    D = [-40, -20, 0, 20, 40, 60]
    N = lambda lst, **kw: dict(poses=[(p,) for p in lst], cover="sill", dirs=D, **kw)
    o = {"perch_aim": N([breathe(A, i / 4.0, 1.0) for i in range(4)], loop=True), "perch_fire": N(fire(A))}
    lk = add_pose(A, {"spine_01.x": -6, "spine_02.x": -6, "spine_03.x": -4, "pel.x": -4, "gun.p": -9, "gun.z": -0.1, "gun.y": -0.03, "gaze.p": -4, "gaze.r": 9, "neck_01.y": 8})
    o["perch_look"] = N([lerp_pose(A, lk, 0.55), add_pose(lk, {"gaze.w": 28}), lk, add_pose(lk, {"gaze.w": -34, "spine_03.z": -5}), add_pose(lk, {"gaze.w": -12, "gaze.p": 8})])
    H = {"lh.fore": -1}
    rl = add_pose(lk, {"gun.p": 12, "gun.r": 20, "gun.w": 12, "gaze.p": 24, "gaze.w": 10, "gun.y": 0.05})
    seq = [(0, lk), (0.2, add_pose(rl, dict(H, **{"lh.well": 1}))), (0.4, add_pose(rl, dict(H, **{"lh.pouch": 1}))), (0.62, add_pose(rl, dict(H, **{"lh.well": 1}))),
           (0.8, add_pose(rl, dict(H, **{"lh.well": 1, "gun.p": 3}))), (1, lk)]
    fr = []
    for i in range(6):
        t = (i + 0.5) / 6; p = keys(seq, t); p["gun.mag"] = 1.0 if 0.2 < t < 0.7 else 0.0; fr.append(p)
    o["perch_reload"] = N(fr)
    return o


# ================================================================ üretim

def guest_clips(ch):
    """Gara sığınan siviller: topallayarak yürüme, korkudan sinme, vurulup düşme. 180 = gara (-x) bakar."""
    s = ch.s; sd = s.get("seed", 5); k = s.get("scale", 1.0); D5 = [120, 150, 180, 210, 240]; D3 = [140, 180, 220]
    N = lambda lst, **kw: dict(poses=[(p,) for p in lst], **kw)
    if s["guest"] == "sling":        # sağ kolu askıda, sol eliyle böğrünü tutar, bir bacağı çekmiyor
        g = dict(L=0.46, st=0.62, lift=0.06, drag=0.6, lean=15, sway=6, bob=0.035, arms="hang", twist=6, head=(6, 5, 4), curl=30, knee=0.03)
        arm = {"upperarm_r.x": -14, "upperarm_r.y": 4, "lowerarm_r.x": -96, "hand_r.x": 6, "upperarm_l.x": -26, "upperarm_l.y": -10, "lowerarm_l.x": -78, "hand_l.x": 10}
    elif s["guest"] == "hurt":       # iki eliyle böğrünü bastırır, sağ bacağı tutmuyor
        g = dict(L=0.5, st=0.6, lift=0.07, drag=0.45, lean=21, sway=8, bob=0.04, arms="hang", twist=8, head=(-4, 6, -10), curl=32, knee=0.03)
        arm = {"upperarm_r.x": -20, "upperarm_r.y": -4, "lowerarm_r.x": -88, "hand_r.x": 10, "upperarm_l.x": 14, "upperarm_l.y": 10, "lowerarm_l.x": -40}
    else:                            # kucağındaki sarılı çocukla hızlı hızlı yürür, arkasına bakar
        g = dict(L=0.6, st=0.56, lift=0.10, drag=0.0, lean=13, sway=4, bob=0.03, arms="hang", twist=6, head=(2, 0, 10), curl=34, knee=0.02)
        arm = {"upperarm_r.x": -34, "upperarm_r.y": -6, "lowerarm_r.x": -84, "hand_r.x": 14, "upperarm_l.x": -30, "upperarm_l.y": 8, "lowerarm_l.x": -92, "hand_l.x": 14}

    def W(t):
        P = z_walk(g, t, sd, 2); a = 2 * math.pi * t; P.update(arm)
        for q in ("upperarm_l.x", "upperarm_r.x"):
            P[q] += 3 * math.sin(2 * a)
        return P
    out = {"walk": N([W(i / 12.0) for i in range(12)], dirs=D5, loop=True, meta={"stride": g["L"] / g["st"] * k})}
    cow = dict(W(0.25)); cow.update({"pel.dz": -0.34, "pel.dy": 0.03, "fl.y": -0.10, "fr.y": 0.26, "fl.z": 0, "fr.z": 0, "fl.p": 0, "fr.p": 38, "spine_01.x": 14, "spine_02.x": 14, "spine_03.x": 14, "head.x": 14, "neck_01.x": 10})
    if s["guest"] == "sling":
        cow.update({"upperarm_l.x": -118, "upperarm_l.y": -14, "lowerarm_l.x": -92})
    sh = lambda t: add_pose(cow, {"spine_03.y": 3 * math.sin(2 * math.pi * t), "head.z": 14 * math.cos(2 * math.pi * t), "pel.dz": 0.01 * math.cos(4 * math.pi * t)})
    out["cower"] = N([sh(i / 4.0) for i in range(4)], dirs=D3, loop=True)
    P0 = W(0.15); sg = 1 if sd % 2 else -1
    out["die"] = rag_clip(ch, P0, {"head": (0.2, -1.5, 0), "neck": (0, -1.3, 0), "shl": (0, -1.2 - 0.4 * sg, 0), "shr": (0, -1.2 + 0.4 * sg, 0), "all": (0, -0.3, 0)}, D3, sd + 3, muscle=0.35, mleg=0.12, tag="face")
    return out


def act_clips(ch):
    """Silahsız ekip hareketleri: yaralıya diz çöküp pansuman yapma, sevinme, soluklanma (sayfa: <beden>_act)."""
    N = lambda lst, **kw: dict(poses=[(p,) for p in lst], **kw)
    ik = {"lh.ik": 1, "lh.free": 1, "rh.ik": 1, "rh.free": 1, "head.look": 1, "fl.x": -0.03, "fr.x": -0.03}
    H = lambda lx, ly, lz, rx, ry, rz, **k: dict({"lh.x": lx, "lh.y": ly, "lh.z": lz, "rh.x": rx, "rh.y": ry, "rh.z": rz}, **{q.replace("_", ".", 1) if q[:3] in ("lh_", "rh_") else q: v for q, v in k.items()})
    stand = dict(ik, **H(0.27, 0.02, 0.86, -0.27, 0.02, 0.86), **{"pel.dz": -0.015, "spine_01.x": 3, "spine_02.x": 3, "gaze.p": 14, "curl": 26, "fl.r": 8, "fr.r": 10, "fl.y": -0.06, "fr.y": 0.08})
    # ---- pansuman: sağ diz yerde, yaralının üstüne eğilmiş; bastırır, sargıyı dolar, sıkar, yüzüne bakıp konuşur
    kn = dict(ik, **{"pel.dz": -0.47, "pel.dy": 0.06, "pel.x": 20, "pel.z": -8, "spine_01.x": 15, "spine_02.x": 14, "spine_03.x": 9, "neck_01.x": 8, "gaze.p": 48, "gaze.w": 2,
                     "fl.y": -0.2, "fl.r": 10, "fr.y": 0.48, "fr.p": 62, "fr.z": 0.02, "fr.r": 14, "fl.k": 0.08, "fr.k": 0.12, "curl": 52, "lh.out": 0.15, "rh.out": 0.15})
    A = lambda d, h: add_pose(dict(kn, **h), d)
    aid = [A({"spine_02.x": 3}, H(0.06, -0.50, 0.34, -0.05, -0.49, 0.37)), A({"spine_02.x": 6, "pel.dy": -0.03, "gaze.p": 4}, H(0.06, -0.52, 0.30, -0.05, -0.50, 0.33)),
           A({"spine_03.z": -9, "spine_02.x": -2, "gaze.w": -12, "gaze.p": -4}, H(0.08, -0.50, 0.32, -0.27, -0.36, 0.56)), A({"spine_03.z": 7, "gaze.w": 4}, H(0.10, -0.49, 0.33, 0.10, -0.52, 0.42)),
           A({"spine_02.x": -5, "spine_03.x": -3, "pel.dy": 0.03}, H(0.24, -0.42, 0.46, -0.23, -0.40, 0.47)), A({"spine_02.x": 1, "gaze.p": -22, "gaze.w": 20, "spine_03.z": 6}, H(0.20, -0.52, 0.50, -0.06, -0.49, 0.35))]
    D5 = [-90, -45, 0, 45, 90]; D4 = [0, 60, 120, 180]
    out = {"aid": N(aid, dirs=D5, loop=True), "kneel": N([keys([(0, stand), (0.5, add_pose(lerp_pose(stand, kn, 0.5), {"spine_01.x": 8, "fr.z": 0.02})), (1, aid[0])], t) for t in (0.2, 0.5, 0.8)], dirs=D5)}
    # ---- sevinç: dizleri yaylanır, iki yumruk havaya; sonra sağ yumruğu sallar
    up = dict(ik, **H(0.31, -0.08, 2.02, -0.31, -0.08, 2.00, lh_out=0.7, rh_out=0.7, lh_up=0.5, rh_up=0.5), **{"pel.dz": 0.02, "spine_01.x": -5, "spine_02.x": -6, "spine_03.x": -6, "gaze.p": -24, "curl": 88, "fl.y": -0.1, "fr.y": 0.12, "fl.r": 12, "fr.r": 14, "fl.x": 0.03, "fr.x": 0.03, "fr.p": 14, "fl.p": 10})
    ga = dict(ik, **H(0.25, -0.24, 1.02, -0.25, -0.24, 1.02, lh_out=0.4, rh_out=0.4), **{"pel.dz": -0.13, "pel.x": 12, "spine_01.x": 8, "spine_02.x": 8, "gaze.p": 14, "curl": 88, "fl.y": -0.1, "fr.y": 0.12, "fl.r": 12, "fr.r": 14, "fl.x": 0.03, "fr.x": 0.03})
    md = add_pose(lerp_pose(ga, up, 0.5), {"lh.y": -0.16, "rh.y": -0.16, "lh.x": 0.05, "rh.x": -0.05})
    pu = dict(up, **H(0.27, 0.0, 0.95, -0.27, -0.14, 1.98, lh_out=0.2, rh_out=0.6, rh_up=0.4)); pu.update({"pel.dz": -0.02, "fr.p": 0, "fl.p": 0, "spine_03.z": 8, "spine_02.y": -4, "gaze.p": -8})
    pd = dict(pu, **H(0.27, -0.02, 0.96, -0.32, -0.30, 1.50, rh_out=0.5, rh_up=0.1)); pd.update({"pel.dz": -0.05, "spine_02.x": 3, "spine_03.x": 2, "gaze.p": 2})
    out["cheer"] = N([ga, md, up, add_pose(up, {"lh.z": -0.06, "rh.z": 0.03, "spine_02.y": 5, "pel.dz": -0.03, "fr.p": -10, "fl.p": -8, "gaze.r": 6}), lerp_pose(up, pu, 0.55), pu, pd, add_pose(pu, {"spine_03.z": 3, "gaze.w": 14})], dirs=D4)
    # ---- soluklanma: elleri dizinde nefes nefese; doğrulur, kolunun tersiyle alnını siler, göğe bakar
    hk = dict(ik, **H(0.17, -0.36, 0.56, -0.17, -0.36, 0.56, lh_out=0.5, rh_out=0.5), **{"pel.dz": -0.10, "pel.dy": 0.16, "pel.x": 34, "spine_01.x": 20, "spine_02.x": 14, "spine_03.x": 6, "gaze.p": 52, "curl": 40, "fl.y": -0.07, "fr.y": 0.06, "fl.r": 14, "fr.r": 16, "fl.x": 0.04, "fr.x": 0.04})
    wp = dict(stand, **H(0.26, 0.0, 0.88, -0.03, -0.17, 1.62, rh_out=0.6, rh_up=0.9)); wp.update({"gaze.p": 6, "gaze.r": 6, "spine_03.x": -3, "curl": 40})
    sk = add_pose(stand, {"gaze.p": -46, "spine_02.x": -7, "spine_03.x": -7, "lh.x": 0.03, "rh.x": -0.03, "lh.z": 0.02, "rh.z": 0.02})
    out["relief"] = N([lerp_pose(stand, hk, 0.5), hk, add_pose(hk, {"spine_02.x": -5, "spine_03.x": -4, "pel.dz": 0.012, "gaze.p": -14}), lerp_pose(hk, wp, 0.6), wp, sk], dirs=D4)
    return out


def clips_for(name, ch):
    if ch.s.get("act"):
        return act_clips(ch)
    if ch.s.get("guest"):
        return guest_clips(ch)
    if ch.s.get("zombie"):
        return zombie_clips(ch)
    return crew_clips(ch)


# ================================================================ zombiler
# Yürüyüş türü -> ölçüler. L: bir ayağın basarken aldığı yol (m), st: basma oranı, lift: ayak kaldırma, drag: sürünen bacak,
# lean: öne eğim, sway: yana yalpa, bob: düşey salınım, arms: kol tutuşu
GAITS = {
    "limp": dict(L=0.42, st=0.64, lift=0.05, drag=1.0, lean=12, sway=6, bob=0.03, arms="one", twist=8, head=(8, 0, 12), curl=30),
    "shuffle": dict(L=0.27, st=0.7, lift=0.02, drag=0.35, lean=30, sway=4, bob=0.012, arms="hang", twist=5, head=(34, 10, -16), curl=22, knee=0.05),
    "stiff": dict(L=0.4, st=0.6, lift=0.06, drag=0.0, lean=3, sway=9, bob=0.02, arms="both", twist=4, head=(-6, 0, 8), curl=36, wide=0.03),
    "twitch": dict(L=0.46, st=0.6, lift=0.09, drag=0.2, lean=15, sway=5, bob=0.03, arms="claw", twist=14, head=(4, 14, 24), curl=48, jerk=1.0),
    "lurch": dict(L=0.5, st=0.6, lift=0.08, drag=0.4, lean=20, sway=10, bob=0.045, arms="one", twist=16, head=(10, -8, -20), curl=34),
    "run": dict(L=0.78, st=0.4, lift=0.26, drag=0.0, lean=26, sway=3, bob=0.05, arms="sprint", twist=15, head=(2, 0, 5), curl=40),
    "run_low": dict(L=0.85, st=0.4, lift=0.2, drag=0.0, lean=44, sway=4, bob=0.05, arms="reach", twist=12, head=(-4, 0, -6), curl=46, knee=0.1),
    # kolları savrularak çırpınan, bacağını savurarak koşan, dimdik ve uzun adımlı depar atan koşucular
    "run_wild": dict(L=0.72, st=0.42, lift=0.22, drag=0.0, lean=17, sway=8, bob=0.055, arms="flail", twist=22, head=(-8, 6, 16), curl=34, jerk=0.35),
    "run_hurt": dict(L=0.7, st=0.44, lift=0.2, drag=0.22, lean=30, sway=11, bob=0.06, arms="one", twist=17, head=(6, -6, -18), curl=38),
    "sprint": dict(L=0.95, st=0.36, lift=0.32, drag=0.0, lean=15, sway=3, bob=0.06, arms="pump", twist=18, head=(-10, 0, 4), curl=44),
    "stomp": dict(L=0.52, st=0.62, lift=0.12, drag=0.0, lean=12, sway=8, bob=0.05, arms="wide", twist=12, head=(12, 0, 0), curl=44, wide=0.07, knee=0.04),
}
GAIT_OF = {"walker": "limp", "walker2": "stiff", "walker3": "shuffle", "walker4": "lurch", "walker5": "stiff", "walker6": "shuffle", "walker7": "limp", "soldier": "lurch",
           "runner": "run", "runner2": "run_wild", "runner3": "run_low", "runner4": "run_hurt", "runner5": "sprint", "climber": "run_low", "brute": "stomp", "boss": "stomp", "bloater": "stomp", "charred": "twitch",
           "fireman": "stomp", "worker": "lurch", "bride": "stiff", "groom": "limp", "office": "twitch", "coat": "shuffle", "nurse": "twitch", "crawler": "limp"}


def z_arms(g, t, sd):
    """Kol duruşu (ileri kinematik)."""
    a = 2 * math.pi * t; c, s_ = math.cos(a), math.sin(a)
    k = g["arms"]
    P = {}
    if k == "one":
        P = {"upperarm_l.x": -62 + 6 * s_, "upperarm_l.z": -8 + 5 * c, "lowerarm_l.x": -2 + 7 * c, "hand_l.x": 24,
             "upperarm_r.x": 18 + 13 * c, "upperarm_r.y": 9, "lowerarm_r.x": 28 + 6 * s_, "hand_r.x": 14}
        if sd % 2:
            P = {n.replace("_l.", "_#.").replace("_r.", "_l.").replace("_#.", "_r."): (-v if n[-1] in "yz" else v) for n, v in P.items()}
    elif k == "both":
        P = {"upperarm_l.x": -70 + 5 * s_, "upperarm_l.z": -14, "lowerarm_l.x": 8 + 5 * c, "hand_l.x": 34 + 6 * c, "upperarm_r.x": -61 - 6 * s_, "upperarm_r.z": 12, "lowerarm_r.x": 0 - 6 * c, "hand_r.x": 30}
    elif k == "hang":
        P = {"upperarm_l.x": -10 - 13 * c, "lowerarm_l.x": 32 + 5 * s_, "hand_l.x": 12, "upperarm_r.x": -13 + 13 * c, "lowerarm_r.x": 34 - 5 * s_, "hand_r.x": 12, "upperarm_l.y": -4, "upperarm_r.y": 5}
    elif k == "claw":
        P = {"upperarm_l.x": -34 - 12 * c, "upperarm_l.y": -14, "lowerarm_l.x": -38 + 14 * s_, "hand_l.x": 40, "upperarm_r.x": -28 + 16 * c, "upperarm_r.y": 20, "lowerarm_r.x": -44 - 12 * s_, "hand_r.x": 46}
    elif k == "sprint":
        P = {"upperarm_l.x": 0 + 52 * c, "lowerarm_l.x": -28 - 14 * c, "upperarm_r.x": 0 - 52 * c, "lowerarm_r.x": -28 + 14 * c, "upperarm_l.y": -9, "upperarm_r.y": 9, "hand_l.x": 16, "hand_r.x": 16}
    elif k == "reach":
        P = {"upperarm_l.x": -84 + 26 * c, "lowerarm_l.x": 4 - 18 * s_, "upperarm_r.x": -84 - 26 * c, "lowerarm_r.x": 4 + 18 * s_, "upperarm_l.z": -6, "upperarm_r.z": 6, "hand_l.x": 28, "hand_r.x": 28}
    elif k == "flail":
        P = {"upperarm_l.x": -30 + 34 * c, "upperarm_l.y": -34 + 10 * s_, "lowerarm_l.x": -22 - 22 * s_, "hand_l.x": 34 + 18 * c, "upperarm_r.x": -44 - 38 * c, "upperarm_r.y": 26 + 12 * s_, "lowerarm_r.x": -16 + 24 * s_, "hand_r.x": 30 - 16 * c}
    elif k == "pump":
        P = {"upperarm_l.x": -4 + 46 * c, "lowerarm_l.x": -72 - 12 * c, "upperarm_r.x": -4 - 46 * c, "lowerarm_r.x": -72 + 12 * c, "upperarm_l.y": -12, "upperarm_r.y": 12, "hand_l.x": 6, "hand_r.x": 6}
    elif k == "wide":
        P = {"upperarm_l.x": 4 + 21 * c, "upperarm_l.y": -22, "lowerarm_l.x": 4, "hand_l.x": 10, "upperarm_r.x": 4 - 21 * c, "upperarm_r.y": 22, "lowerarm_r.x": 4, "hand_r.x": 10}
    return P


def z_walk(g, t, sd, tilt=0.0, amp=1.0):
    """t: 0..1 döngü. Sol ayak t=0'da önde basar; basan ayak yere göre sabit hızla geriye gider (kaymaz)."""
    P = {}
    st, L = g["st"], g["L"] * amp
    ds = "r" if sd % 2 else "l"            # sürünen bacak
    for s, ph in (("l", 0.0), ("r", 0.5)):
        u = (t + ph) % 1.0
        dr = g["drag"] if s == ds else 0.0
        lift = g["lift"] * (1 - 0.95 * min(1, dr))
        if u < st:
            v = u / st
            y = -L / 2 + L * v; z = 0.0
            p = 34 * ss(v, 0.72, 1.0) - 16 * (1 - ss(v, 0.0, 0.18)) * (1 - dr)
        else:
            v = (u - st) / (1 - st)
            y = L / 2 - L * ss(v, 0, 0.94); z = lift * math.sin(math.pi * min(1.0, v)) ** 0.9
            p = 34 * (1 - ss(v, 0.05, 0.7)) - 16 * ss(v, 0.6, 1) * (1 - dr)
        if dr:
            p = p * (1 - 0.6 * dr) + 24 * dr * (1 if u >= st else ss(u / st, 0.6, 1.0)); P["f%s.r" % s] = 46 * dr
            y += 0.1 * dr
        P["f%s.y" % s] = y + 0.12; P["f%s.z" % s] = z; P["f%s.p" % s] = p
        P["f%s.x" % s] = -0.075 + g.get("wide", 0.0) * (1 if s == "l" else 1)
        P["f%s.r" % s] = P.get("f%s.r" % s, 9)
    # sağ ayağın x kayması ayna: IK'da x mutlak; sağda işaret ters
    P["fr.x"] = -P["fr.x"]
    a = 2 * math.pi * t; c, s_ = math.cos(a), math.sin(a)
    ls = (1 if ds == "l" else -1) * g["drag"]
    P["pel.dz"] = -0.035 - g.get("knee", 0.0) - g["bob"] * math.cos(2 * a) * 0.6 - 0.03 * max(0.0, ls * c) - 0.06 * L
    P["pel.dx"] = -0.028 * math.sin(a + 0.6) * (1 + g["sway"] * 0.1)
    P["pel.y"] = g["sway"] * 0.45 * math.sin(a + 0.5); P["pel.z"] = -g["twist"] * 0.5 * c
    P["pel.x"] = g["lean"] * 0.3
    P["spine_01.x"] = g["lean"] * 0.25; P["spine_02.x"] = g["lean"] * 0.28 + 2.5 * math.cos(2 * a + 0.8); P["spine_03.x"] = g["lean"] * 0.25 + 2 * math.cos(2 * a + 0.4)
    P["spine_01.y"] = -g["sway"] * 0.6 * math.sin(a + 0.2) + tilt * 0.3; P["spine_03.y"] = -g["sway"] * 0.4 * math.sin(a - 0.3) + tilt * 0.35
    P["spine_02.z"] = g["twist"] * 0.6 * c; P["spine_03.z"] = g["twist"] * 0.5 * math.cos(a - 0.35)
    hx, hz, hy = g["head"]
    P["neck_01.x"] = hx * 0.5 - g["lean"] * 0.35 + 3 * math.cos(2 * a - 0.6); P["head.x"] = hx * 0.5 - g["lean"] * 0.3 + 4 * math.cos(2 * a - 1.2)
    P["head.y"] = hy + 4 * math.sin(a - 0.8); P["neck_01.y"] = hy * 0.5; P["head.z"] = hz + 5 * math.sin(a - 1.0)
    P.update(z_arms(g, t, sd))
    P["curl"] = g["curl"]
    if g.get("jerk"):
        rj = random.Random(sd * 31 + int(round(t * 12)) % 12)
        for q, m_ in (("head.z", 17), ("head.y", 13), ("neck_01.x", 9), ("spine_03.z", 7), ("upperarm_l.x", 14), ("lowerarm_r.x", 17), ("spine_02.y", 5)):
            if rj.random() < 0.42:
                P[q] = P.get(q, 0) + rj.uniform(-m_, m_) * g["jerk"]
    return P


def z_attack(base, t, sd, both=False):
    """Barikatı pençeleme (sağ-sol sırayla) ya da iki yumrukla dövme."""
    A = dict(base)
    for q in list(A):
        if q.startswith(("upperarm", "lowerarm", "hand")):
            A[q] = 0.0
    A = add_pose(A, {"fl.y": -0.12 - A.get("fl.y", 0) + 0.0, "fr.y": 0.24 - A.get("fr.y", 0), "fl.z": -A.get("fl.z", 0), "fr.z": -A.get("fr.z", 0), "fl.p": -A.get("fl.p", 0), "fr.p": 16 - A.get("fr.p", 0)})
    if both:
        up = {"upperarm_l.x": -152, "upperarm_r.x": -148, "lowerarm_l.x": -34, "lowerarm_r.x": -36, "spine_02.x": -12, "spine_03.x": -12, "pel.dz": 0.015, "head.x": -10, "upperarm_l.y": 4, "upperarm_r.y": -4}
        dn = {"upperarm_l.x": -58, "upperarm_r.x": -56, "lowerarm_l.x": 4, "lowerarm_r.x": 4, "spine_01.x": 9, "spine_02.x": 15, "spine_03.x": 14, "pel.dz": -0.07, "pel.dy": -0.05, "head.x": 8}
        md = {"upperarm_l.x": -72, "upperarm_r.x": -70, "lowerarm_l.x": -26, "lowerarm_r.x": -24, "spine_02.x": 3, "spine_03.x": 3}
        K = [(0.0, md), (0.36, up), (0.5, up), (0.64, dn), (0.74, add_pose(dn, {"upperarm_l.x": -7, "upperarm_r.x": -6})), (1.0, md)]
    else:
        def sw(s):
            o = "r" if s == "l" else "l"; g_ = 1 if s == "l" else -1
            up = {"upperarm_%s.x" % s: -128, "upperarm_%s.y" % s: -16 * g_, "lowerarm_%s.x" % s: -38, "upperarm_%s.x" % o: -52, "lowerarm_%s.x" % o: -30, "spine_02.z": 15 * g_, "spine_03.z": 16 * g_, "spine_02.x": -5, "head.y": 9 * g_,
                  "hand_%s.x" % s: -18}
            dn = {"upperarm_%s.x" % s: -46, "upperarm_%s.z" % s: -20 * g_, "lowerarm_%s.x" % s: 2, "upperarm_%s.x" % o: -64, "lowerarm_%s.x" % o: -44, "spine_02.z": -14 * g_, "spine_03.z": -15 * g_, "spine_02.x": 9, "spine_03.x": 8,
                  "pel.dy": -0.045, "head.x": 8, "head.y": -8 * g_, "hand_%s.x" % s: 36, "pel.dz": -0.025}
            return up, dn
        lu, ld = sw("l"); ru, rd_ = sw("r")
        K = [(0.0, lu), (0.2, ld), (0.3, add_pose(ld, {"spine_03.x": 2})), (0.5, ru), (0.7, rd_), (0.8, add_pose(rd_, {"spine_03.x": 2})), (1.0, lu)]
    return add_pose(A, keys(K, t % 1.0))


def rag_clip(ch, P0, vel, dirs, seed, ts=(0.06, 0.16, 0.28, 0.42, 0.56, 0.72, 0.95, 1.5), pre=(), tag="r", center=0.0, **kw):
    rd = Ragdoll(ch.rig, seed, fat=1.0 + 0.5 * max(0.0, ch.s.get("weight", 0.5) - 0.5)); rd.tag = ch.name + "_" + tag
    # emniyet: gövde havaya fırladıysa ya da sonunda yere inmediyse başka itişle yeniden dene
    T = [rd.idx[q] for q in ("head", "neck", "shl", "shr", "hil", "hir")]; H = rd.rest["head"].z; best = None
    for i, q in enumerate((1.0, 0.8, 1.2, 0.6, 1.35, 0.45, 0.3)):
        X = rd.run(P0, {a: tuple(b * q for b in v) for a, v in vel.items()}, dur=max(ts) + 0.02, **kw)
        end = X[-1][T, 2].max() / H; top = (X[:, T, 2].max() - X[0][T, 2].max()) / H
        bad = max(0.0, end - 0.36) + max(0.0, top - 0.06)
        if best is None or bad < best[0]:
            best = (bad, X, q)
        if bad <= 0:
            break
    if best[2] != 1.0 or best[0] > 0:
        print("DUSUS", rd.tag, "itis x%.2f kusur %.2f" % (best[2], best[0]), flush=True)
    X = best[1]
    n = len(X) - 1
    poses = [(p,) for p in pre]
    for t in ts:
        x = X[min(n, int(t * 240))].copy()
        poses.append((rd.to_pose(x, 30), Matrix(), True, 0.0) if kw.get("ground", 0) is None else (rd.to_pose(x, 30), Matrix(), False))
    return dict(poses=poses, dirs=dirs, cell=1.5)      # yere serilen gövde kare dışına taşmasın


def blast_clip(ch, P0, back, seed):
    """Patlamayla savrulma: 6 kare havada (oyun yükseltir; kareler uçuş oranına göre), 5 kare yere çarpma ve yatma."""
    rs = random.Random(seed)
    rd = Ragdoll(ch.rig, seed); rd.tag = ch.name + ("_bb" if back else "_bf")
    g = 1 if back else -1
    X = rd.run(P0, {"spinx": (-g * rs.uniform(3.2, 7.2), 0, 0), "spinz": (0, 0, rs.uniform(-2, 2)), "spiny": (0, rs.uniform(-1.6, 1.6), 0), "hal": (rs.uniform(1, 4), 0, 3), "har": (-rs.uniform(1, 4), 0, 3),
                    "anl": (0.6, -g * 1.5, 0), "anr": (-0.8, g * 0.5, 0), "tol": (0, 0, 1)}, dur=0.62, muscle=0.1, gravity=0.0, ground=None, drag=0.25)
    poses = []
    for i in range(6):
        x = X[int((0.03 + 0.105 * i) * 240)].copy()
        x[:, :2] -= x[:, :2].mean(0)
        poses.append((rd.to_pose(x, 34), Matrix(), True, 0.0))
    # çarpma: son havadaki duruştan, yere doğru hızla
    x = X[int(0.6 * 240)].copy(); v = (X[int(0.6 * 240)] - X[int(0.6 * 240) - 2]) / (2 / 240.0)
    x[:, :2] -= x[:, :2].mean(0); x[:, 2] -= (x[:, 2] - rd.rr).min() - 0.04
    rd2 = Ragdoll(ch.rig, seed + 1); rd2.tag = rd.tag + "2"
    base = rd.to_pose(x, 34)
    vel = {n: tuple(v[i] * 0.65) for n, i in rd2.idx.items()}
    vel["all"] = (0, g * 1.1, -3.2)
    Y = rd2.run(base, vel, dur=1.05, muscle=0.02, bounce=0.12, fric=0.4)
    for t in (0.05, 0.13, 0.24, 0.42, 1.0):
        poses.append((rd2.to_pose(Y[int(t * 240)], 34), Matrix(), False))
    return dict(poses=poses, dirs=[90, 135, 180, 225, 270], ao_k=[0.25, 0.1, 0.06, 0.06, 0.1, 0.5, 1, 1, 1, 1, 1], cell=1.8)


def z_crawl(t, sd):
    P = {"pel.dz": -0.79, "pel.x": 80, "pel.dy": 0.1, "spine_01.x": -9, "spine_02.x": -12, "spine_03.x": -11, "neck_01.x": -24, "head.x": -26, "fl.ik": 0, "fr.ik": 0,
         "thigh_l.x": 9, "thigh_r.x": 5, "thigh_l.y": 5, "thigh_r.y": -9, "calf_l.x": 6, "calf_r.x": 16, "foot_l.x": 46, "foot_r.x": 48, "curl": 34}
    a = 2 * math.pi * t; c, s_ = math.cos(a), math.sin(a)
    for s, g, ph in (("l", 1, 0.0), ("r", -1, 0.5)):
        u = (t + ph) % 1.0
        if u < 0.6:
            v = u / 0.6; y = -0.96 + 0.46 * v; z = 0.05
        else:
            v = (u - 0.6) / 0.4; y = -0.5 - 0.46 * ss(v); z = 0.05 + 0.2 * math.sin(math.pi * v)
        P[s + "h.ik"] = 1; P[s + "h.free"] = 1; P[s + "h.x"] = g * (0.24 + 0.1 * math.sin(math.pi * u)); P[s + "h.y"] = y; P[s + "h.z"] = z
        P[s + "h.up"] = 1.3; P[s + "h.out"] = 0.6; P["hand_%s.x" % s] = 20
    P["spine_02.z"] = 10 * c; P["spine_03.z"] = 11 * c; P["pel.z"] = -8 * c; P["spine_02.y"] = 7 * s_; P["head.z"] = -10 * c; P["head.y"] = 8 * s_
    P["thigh_l.x"] += 7 * s_; P["thigh_r.x"] -= 8 * s_; P["thigh_r.z"] = 6 * c; P["pel.dz"] += 0.012 * math.cos(2 * a)
    return P


OVER = (-0.62, 0.80)      # siperi aşarken kökün duvar eksenine göre yolu (m): dışarıdan içeriye; oyundaki "climb" hâli bunu izler


def z_over(ch, t, mirror=False):
    """Göğüs hizasındaki siperi (tepesi 1.1 m, yarı kalınlığı ~0.3 m) aşma: ellerini torbaların üstüne atar, kendini çeker, karnının
    üstüne asılır, bacağını aşırır, öbür yana baş aşağı devrilip ellerinin üstüne düşer. s duvar ekseninden uzaklık (+ içerisi)."""
    r0 = ch.rig.head; pz, py, by = r0["pelvis"].z, r0["pelvis"].y, r0["ball_l"].y; root = OVER[0] + (OVER[1] - OVER[0]) * t

    def K(pel, pitch, spine, neck, l, r, fl, fr, twist=0.0, roll=0.0):
        P = {"_ps": pel[0], "_pz": pel[1], "pel.x": pitch, "spine_01.x": spine, "spine_02.x": spine, "spine_03.x": spine * 0.7, "neck_01.x": neck * 0.6, "head.x": neck,
             "spine_02.z": twist, "spine_03.z": twist, "pel.y": roll, "head.y": -roll}
        for q, h in (("l", l), ("r", r)):
            P["_h%ss" % q], P[q + "h.z"], P[q + "h.x"] = h
        for q, a in (("l", fl), ("r", fr)):
            P["_f%ss" % q], P["f%s.z" % q], P["f%s.p" % q], P["f%s.x" % q], P["f%s.k" % q] = a
        return P
    seq = [
        (0.00, K((-0.68, pz - 0.05), 9, 9, -14, (-0.20, 1.14, 0.24), (-0.14, 1.13, -0.22), (-0.52, 0, 0, 0.02, 0.05), (-0.78, 0, 18, -0.02, 0.05), 5)),
        (0.13, K((-0.62, pz - 0.19), 20, 12, -26, (-0.10, 1.13, 0.25), (-0.04, 1.13, -0.23), (-0.52, 0, 8, 0.03, 0.1), (-0.70, 0, 30, -0.03, 0.1), -4)),
        (0.29, K((-0.42, 1.10), 44, 12, -34, (0.08, 1.14, 0.27), (0.12, 1.13, -0.26), (-0.58, 0.42, 48, 0.03, 0.1), (-0.74, 0.28, 60, -0.03, 0.05), 5, 5)),
        (0.44, K((-0.14, 1.27), 80, -4, -34, (0.60, 0.92, 0.22), (0.44, 1.06, -0.30), (-0.46, 1.17, 62, 0.26, 0.9), (-0.92, 0.84, 78, -0.03, 0.05), 9, 12)),
        (0.58, K((0.12, 1.27), 103, 4, -22, (0.86, 0.50, 0.20), (0.70, 0.62, -0.24), (-0.18, 1.18, 70, 0.28, 1.0), (-0.70, 1.26, 88, -0.02, 0.1), 6, 10)),
        (0.71, K((0.38, 1.02), 116, 10, -14, (1.08, 0.08, 0.24), (0.98, 0.08, -0.24), (0.04, 1.02, 88, 0.20, 0.6), (-0.30, 1.30, 104, -0.02, 0.2), -4, 4)),
        (0.84, K((0.62, 0.66), 84, 10, -8, (1.34, 0.07, 0.27), (1.24, 0.07, -0.25), (0.34, 0.22, 74, 0.06, 0.2), (0.10, 0.66, 92, -0.03, 0.2), -7, -4)),
        (1.00, K((0.90, pz - 0.52), 58, 8, 8, (1.56, 0.07, 0.26), (1.48, 0.07, -0.24), (0.42, 0, 74, -0.04, 0.05), (0.24, 0, 80, 0.04, 0.05), 0, 0))]
    P = keys(seq, t)
    P["pel.dy"] = -(P.pop("_ps") - root) - py; P["pel.dz"] = P.pop("_pz") - pz
    for q in "lr":
        P[q + "h.y"] = -(P.pop("_h%ss" % q) - root); P["f%s.y" % q] = -(P.pop("_f%ss" % q) - root) - by
        P[q + "h.ik"] = 1; P[q + "h.free"] = 1; P[q + "h.out"] = 0.5
    P["curl"] = 26; P["_wall"] = root      # duvar ekseninin köke uzaklığı: ip (wear._rope_gear) ona göre yatar
    if mirror:
        o = {}
        for k, v in P.items():
            k2 = k.replace("lh.", "#").replace("rh.", "lh.").replace("#", "rh.").replace("fl.", "#").replace("fr.", "fl.").replace("#", "fr.")
            o[k2] = -v if k2[-2:] in (".y", ".z") and k2[:3] in ("spi", "pel", "hea") or k2.endswith("h.x") or k2 in ("fl.x", "fr.x") else v
        P = o
    return P


def zombie_clips(ch):
    s = ch.s; name = ch.name
    g = dict(GAITS[s.get("gait2") or GAIT_OF.get(name, "limp")])
    sd = s.get("seed", 5); tilt = s.get("tilt", 8) * 0.8
    N = lambda lst, **kw: dict(poses=[(p,) for p in lst], **kw)
    D9 = [90 + 22.5 * i for i in range(9)]; D5 = [120, 150, 180, 210, 240]; D3 = [140, 180, 220]
    out = {}
    W = lambda t, amp=1.0: z_walk(g, t, sd, tilt, amp)
    k = s.get("scale", 1.0)
    out["walk"] = N([W(i / 12.0) for i in range(12)], dirs=D9, loop=True, meta={"stride": g["L"] / g["st"] * k})
    stand = dict(W(0.25)); stand.update({"fl.y": 0.02, "fr.y": 0.2, "fl.z": 0, "fr.z": 0, "fl.p": 0, "fr.p": 10, "pel.dz": -0.05 - g.get("knee", 0.0), "pel.dx": 0, "pel.z": 0})
    sway = lambda t: add_pose(stand, {"spine_01.y": 5 * math.sin(2 * math.pi * t), "spine_02.x": 3 * math.cos(2 * math.pi * t), "head.y": -9 * math.sin(2 * math.pi * t + 0.6), "head.z": 9 * math.cos(2 * math.pi * t),
                                      "pel.dx": 0.03 * math.sin(2 * math.pi * t), "upperarm_l.x": 5 * math.sin(2 * math.pi * t), "upperarm_r.x": -6 * math.sin(2 * math.pi * t + 1)})
    out["idle"] = N([sway(i / 4.0) for i in range(4)], dirs=D3, loop=True)
    out["claw"] = N([z_attack(stand, i / 8.0, sd) for i in range(8)], dirs=D5, loop=True)
    out["hammer"] = N([z_attack(stand, i / 8.0, sd, True) for i in range(8)], dirs=D3, loop=True)
    # --- isabet sarsılmaları: sağ omuz, sol omuz, baş/göğüs
    prof = (0.75, 1.0, 0.4)
    hr = {"spine_01.z": -12, "spine_02.z": -18, "spine_03.z": -20, "spine_02.x": -9, "spine_03.y": -9, "head.z": 22, "head.y": 13, "upperarm_r.x": 34, "upperarm_r.y": 26, "lowerarm_r.x": -20, "pel.dy": 0.05, "pel.z": -10}
    hl = {q.replace("_r.", "_l."): (-v if q[-1] in "yz" and q != "pel.dy" else v) for q, v in hr.items()}
    hh = {"spine_01.x": -10, "spine_02.x": -14, "spine_03.x": -14, "neck_01.x": -24, "head.x": -26, "head.z": 12, "pel.dy": 0.09, "pel.dz": -0.03, "upperarm_l.x": -26, "upperarm_r.x": -20, "upperarm_l.y": -24, "upperarm_r.y": 24, "fr.y": 0.08}
    for n_, H in (("hit_r", hr), ("hit_l", hl), ("hit_h", hh)):
        out[n_] = N([add_pose(stand, H, q) for q in prof], dirs=D3)
    # --- tökezleme: takılır, elleri üstüne düşer, toparlanıp kalkar
    w0 = W(0.1)
    arm0 = {q: 0.0 for q in w0 if q.startswith(("upperarm", "lowerarm", "hand"))}
    trip = add_pose(dict(w0, **arm0), {"spine_01.x": 14, "spine_02.x": 14, "spine_03.x": 10, "pel.dz": -0.12, "pel.dy": -0.12, "upperarm_l.x": -84, "upperarm_r.x": -70, "fr.y": 0.2, "fr.p": 30, "head.x": -20})
    hands = {"lh.free": 1, "rh.free": 1, "lh.x": 0.26, "rh.x": -0.24, "lh.y": -0.78, "rh.y": -0.7, "lh.z": 0.07, "rh.z": 0.07, "lh.ik": 1, "rh.ik": 1, "lh.out": 0.5, "rh.out": 0.5}
    four = dict(arm0, **{"pel.dz": -0.52, "pel.dy": -0.1, "pel.x": 58, "spine_01.x": 10, "spine_02.x": 8, "spine_03.x": 6, "neck_01.x": -8, "head.x": 10, "head.y": 16,
                         "fl.y": 0.42, "fl.p": 74, "fl.x": -0.06, "fr.y": 0.62, "fr.p": 80, "fr.x": 0.06, "curl": 12})
    four.update(hands)
    down = add_pose(four, {"pel.dz": -0.13, "pel.x": 13, "spine_03.x": 4, "head.x": 12, "lh.y": -0.1, "rh.y": -0.12, "fl.y": 0.2, "fr.y": 0.2})
    half = add_pose(lerp_pose(four, stand, 0.45), {"spine_01.x": 16, "spine_02.x": 12, "fl.y": -0.2}); half.update({q: v for q, v in hands.items() if not q.endswith(".ik")}); half["lh.ik"] = 0.6; half["rh.ik"] = 0.0
    seq = [(0, w0), (0.12, trip), (0.27, down), (0.42, add_pose(down, {"head.x": 6, "spine_03.x": 3})), (0.62, four), (0.82, half), (1.0, stand)]
    out["stumble"] = N([keys(seq, (i + 0.6) / 12.0) for i in range(12)], dirs=D3)
    # --- sürünme (bacaksız ya da ezilmiş)
    out["crawl"] = N([z_crawl(i / 8.0, sd) for i in range(8)], dirs=[100, 140, 180, 220, 260], loop=True, cell=1.25, meta={"stride": 0.46 / 0.6 * k})
    # --- yanarak çırpınma
    gb = dict(g, L=max(0.45, g["L"]), st=0.55, lift=0.12, drag=0.0, lean=8, sway=11, twist=22, arms="claw", jerk=1.2, head=(-16, 0, 14), curl=20)

    def brn(t):
        a = 2 * math.pi * t
        P = z_walk(gb, t, sd + 2, 0)
        P.update({"upperarm_l.x": -115 + 40 * math.sin(2 * a), "upperarm_r.x": -100 + 46 * math.cos(2 * a + 0.7), "upperarm_l.y": -30 + 20 * math.cos(a), "upperarm_r.y": 34 + 18 * math.sin(a), "lowerarm_l.x": -50 + 34 * math.cos(2 * a),
                  "lowerarm_r.x": -44 - 36 * math.sin(2 * a)})
        return P
    out["burn"] = N([brn(i / 8.0) for i in range(8)], dirs=D5, loop=True, meta={"stride": gb["L"] / gb["st"] * k})
    if name in ("climber", "climber2", "runner"):
        def clm(t):
            a = 2 * math.pi * t; c = math.cos(a)
            P = {"pel.dz": -0.1 + 0.03 * math.cos(2 * a), "pel.x": 6, "spine_02.x": 8, "spine_02.z": 12 * c, "spine_03.z": 10 * c, "neck_01.x": -26, "head.x": -20, "pel.y": 6 * c, "curl": 50}
            for s_, q, g_ in (("l", 0.0, 1), ("r", 0.5, -1)):
                u = (t + q) % 1.0
                v = u / 0.6 if u < 0.6 else 1 - ss((u - 0.6) / 0.4)
                P[s_ + "h.ik"] = 1; P[s_ + "h.free"] = 1; P[s_ + "h.x"] = 0.2 * g_; P[s_ + "h.y"] = -0.36; P[s_ + "h.z"] = 2.02 - 0.55 * v; P[s_ + "h.out"] = 0.8
                P["f%s.y" % s_] = -0.12; P["f%s.z" % s_] = 0.62 - 0.55 * ((u + 0.5) % 1.0 if False else v); P["f%s.k" % s_] = 0.4; P["f%s.x" % s_] = 0.0; P["f%s.p" % s_] = 34
            return P
        out["climb"] = N([clm(i / 8.0) for i in range(8)], dirs=D3, loop=True, ao=False)
    if name in ("climber", "climber2"):      # siperi aşma: yalnız içeriye doğru
        out["over"] = dict(poses=[(z_over(ch, i / 15.0, name == "climber2"), Matrix(), i in (0, 1, 2, 15)) for i in range(16)], dirs=[180], cell=1.5, ao_k=[1, 1, 0.8, 0.5, 0.3, 0.1, 0, 0, 0, 0, 0.2, 0.4, 0.6, 0.8, 1, 1])
    # --- ölümler
    P0 = W(0.15); P1 = W(0.62)
    rs = random.Random(sd * 13 + 5)
    j = lambda a_, b_: rs.uniform(a_, b_)
    sg = rs.choice((-1, 1))
    out["die_back"] = rag_clip(ch, P0, {"head": (j(-.4, .4), 2.6, 0.5), "neck": (0, 2.3, 0.3), "shl": (0, 2.1, 0.3), "shr": (0, 1.8, 0.2), "all": (sg * 0.1, 0.35, 0), "hal": (1.2, -0.5, 1.5), "har": (-1.0, -0.6, 1.2)}, D3, sd, muscle=0.25, mleg=0.3, tag="back")
    kn = dict(stand); kn.update({"pel.dz": -0.49, "pel.dy": -0.06, "fl.y": 0.42, "fr.y": 0.46, "fl.p": 74, "fr.p": 76, "spine_01.x": 8, "spine_02.x": 6, "head.x": 26, "head.y": 14 * sg, "upperarm_l.x": 8, "upperarm_r.x": 6, "lowerarm_l.x": 30, "lowerarm_r.x": 30})
    out["die_knee"] = rag_clip(ch, kn, {"head": (0.5 * sg, -0.9, 0), "shl": (0.4 * sg, -0.7, 0), "shr": (0.4 * sg, -0.5, 0)}, D3, sd + 1, ts=(0.18, 0.34, 0.5, 0.75, 1.5), pre=(lerp_pose(P1, kn, 0.4), lerp_pose(P1, kn, 0.85), add_pose(kn, {"pel.dz": -0.02, "spine_02.x": 4})),
                               muscle=0.5, tag="knee")
    out["die_spin"] = rag_clip(ch, P1, {"spinz": (0, 0, 6.5 * sg), "head": (1.4 * sg, 1.2, 0.2), "shl": (0.8 * sg, 1.2 * sg, 0.2), "shr": (0.8 * sg, -1.0 * sg, 0.2), "all": (0.25 * sg, 0.2, 0), "hal": (2, 0, 1.6), "har": (-2, 0, 1.6)}, D3, sd + 2, muscle=0.22, mleg=0.4, tag="spin")
    out["die_face"] = rag_clip(ch, P0, {"head": (0.2, -1.9, 0), "neck": (0, -1.7, 0), "shl": (0, -1.6 - 0.4 * sg, 0), "shr": (0, -1.6 + 0.4 * sg, 0), "all": (0, -0.35, 0), "kn%s" % ("l" if sg > 0 else "r"): (0, 1.2, 0)}, D3, sd + 3, muscle=0.35, mleg=0.12, tag="face")
    out["die_head"] = rag_clip(ch, P1, {"head": (0.9 * sg, 1.7, 0.1), "neck": (0.4 * sg, 0.7, 0), "knl": (0.25, -0.8, 0), "knr": (-0.2, -1.0, 0)}, D3, sd + 4, muscle=0.05, tag="head")
    out["blast_b"] = blast_clip(ch, P0, True, sd + 5)
    out["blast_f"] = blast_clip(ch, P1, False, sd + 6)
    return out


COVER_BOX = {"low": (0.45, 0.35, 0.80), "high": (0.42, 0.3, 1.20), "sill": (0.30, 0.26, 1.00)}


# uzağa savrulan gövdelere daha geniş hücre (kare kenarında kesilmesin): (karakter, klip) -> çarpan
CELL_X = {("brute", "blast_f"): 2.3, ("climber", "blast_f"): 2.1, ("climber2", "blast_f"): 2.0, ("boss", "blast_f"): 2.2}


def run_sheets(only):
    want = [c for c in args.clips.split(",") if c]
    dsel = [float(x) for x in args.dirs.split(",") if x]
    for name, spec in SPECS.items():
        if only and name not in only:
            continue
        if not want and not dsel and os.path.exists(os.path.join(RAW, name + ".done")) and not os.environ.get("FORCE"):
            continue
        t0 = time.time()
        ch = make_char(name, spec)
        print("CHAR", name, "%.1fs" % (time.time() - t0), flush=True)
        fm = FRAME_MUL.get(name, 1.0)
        ss_ = float(os.environ.get("SS_" + name.upper(), SS))
        px = PX * ss_
        C = int(round(2.95 * fm * px / 8)) * 8
        clips = clips_for(name, ch)
        for cn, clip in clips.items():
            if want and cn not in want:
                continue
            f = os.path.join(RAW, "%s__%s.npz" % (name, cn))
            if not want and not dsel and os.path.exists(f) and not os.environ.get("FORCE"):
                continue
            if os.environ.get("STILL"):
                clip["poses"] = clip["poses"][:1]; clip["loop"] = False; clip.pop("ao_k", None)
            if dsel:
                clip["dirs"] = [d for d in clip["dirs"] if d in dsel] or [min(clip["dirs"], key=lambda d: abs(d - dsel[0]))]
            t1 = time.time()
            d = render_clip(ch, cn, clip, int(round(C * CELL_X.get((name, cn), clip.get("cell", 1.0)) / 8)) * 8, px)
            np.savez_compressed(f + ".tmp.npz", **d); os.replace(f + ".tmp.npz", f)
            print("CLIP", name, cn, d["n"], "x", d["nd"], "%.1fs" % (time.time() - t1), flush=True)
        if not want and not dsel and not os.environ.get("STILL"):
            open(os.path.join(RAW, name + ".done"), "w").close()
