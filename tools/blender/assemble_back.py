"""build_back.py çıktısından (KAYNAK) oyunun kullandığı dosyaları (HEDEF) kurar: base/ground/base_d.png, kırpılmış ve
yalnız değişen yeri kaplayan tren katmanları tNN.png + tNN_d.png, kalkış katmanı loco*.png ve hepsinin verisi back.json.

  python3 tools/blender/assemble_back.py KAYNAK assets/scenes/back
Eksik adımın yerine en yakın adım konur (ara denemeler için).
Kişi duraklarını yürünebilir ızgaraya oturtur: durağa giden son serbest hücre "via" olarak yazılır, ulaşılamayan durak atılır.
Uzunluklar oyun pikseli (40 px = 1 m); ızgara satırlarında '#' engel, '1'..'4' yürüme bedeli."""
import sys, os, json, math, shutil
from collections import deque
import numpy as np
from PIL import Image

D, OUT = sys.argv[1], sys.argv[2]
PX = 40.0
SX0, SY0, W, H, SCALE = -750.0, -330.0, 1500.0, 660.0, 2.0
ROT, ELEV = math.radians(float(os.environ.get("SONTREN_ROT", "-24"))), math.radians(35.0)
A = math.sqrt(0.5)
load = lambda n: json.load(open(os.path.join(D, n)))
nav, camp = load("_nav.json"), load("_camp.json")
CITY = sys.argv[3] if len(sys.argv) > 3 else "haydarpasa"
cell, x0, y0, nw, nh = nav["cell"], nav["x0"], nav["y0"], nav["w"], nav["h"]
STEPS = {"haydarpasa": 25, "eskisehir": 3}[CITY]


def screen(x, y, z=0.0):
    x, y, z = x * PX, y * PX, z * PX
    wx, wy = x * math.cos(ROT) - y * math.sin(ROT), x * math.sin(ROT) + y * math.cos(ROT)
    return ((wx - wy) * A, (wx + wy) * A * math.sin(ELEV) - z * math.cos(ELEV))


solid = [[c == "#" for c in r] for r in nav["rows"]]


def dilate(s):
    """Omuz payı: engelin 4 komşusu da kapanır (kişi yarıçapı ~25 cm)."""
    o = [r[:] for r in s]
    for j in range(nh):
        for i in range(nw):
            if s[j][i]:
                for (di, dj) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= i + di < nw and 0 <= j + dj < nh:
                        o[j + dj][i + di] = True
    return o


def outside(i, j):
    """Görünen alanın dışı: kişi ekrandan çıkmasın."""
    sx, sy = screen(x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell)
    return not (-640 < sx < 640 and -300 < sy < 305)


def reach(s, start):
    seen = [[False] * nw for _ in range(nh)]; q = deque([start]); seen[start[1]][start[0]] = True
    while q:
        i, j = q.popleft()
        for (di, dj) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < nw and 0 <= b < nh and not s[b][a] and not seen[b][a]:
                seen[b][a] = True; q.append((a, b))
    return seen


def ij(x, y):
    return int((x - x0) / cell), int((y - y0) / cell)


def clear(raw, ax, ay, bx, by):
    """İki nokta arasındaki doğru engel hücresinden geçmiyor."""
    n = max(1, int(math.hypot(bx - ax, by - ay) / 0.02))
    for q in range(n + 1):
        i, j = ij(ax + (bx - ax) * q / n, ay + (by - ay) * q / n)
        if raw[j][i]:
            return False
    return True


def near(seen, x, y, rmax=1.3, raw=None):
    """En yakın erişilir hücre; raw verilirse arada engel olmayanı."""
    best, bd = None, rmax
    ci, cj = ij(x, y); k = int(rmax / cell) + 1
    for j in range(max(0, cj - k), min(nh, cj + k + 1)):
        for i in range(max(0, ci - k), min(nw, ci + k + 1)):
            if seen[j][i]:
                d = math.hypot(x0 + (i + 0.5) * cell - x, y0 + (j + 0.5) * cell - y)
                if d < bd and (raw is None or clear(raw, x, y, x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell)):
                    best, bd = (i, j), d
    return best


def fix(sp, raw, seen, tag):
    """Durağı doğrula: kendi hücresi engelse en yakın serbest hücreye kaydır; via = ağdaki giriş hücresi."""
    x, y = sp["p"]
    out = dict(sp)
    if "z" in sp:          # iskele üstü: sabit durur, yürünmez
        out["p"] = [round(x * PX, 1), round(y * PX, 1)]; out["z"] = round(sp["z"] * PX, 1); out["face"] = [round((sp["face"][0] - x), 3), round((sp["face"][1] - y), 3)]
        return out
    i, j = ij(x, y)
    v = None if raw[j][i] else near(seen, x, y, 1.3, raw)
    move = v is None         # durak engelin içinde ya da yolla arasında engel var: yolun ulaştığı yana kaydırılır
    if move:
        v = near(seen, x, y)
    if v is None:
        print("ULAŞILMAZ", tag, sp["p"]); return None
    vx, vy = x0 + (v[0] + 0.5) * cell, y0 + (v[1] + 0.5) * cell
    if move:
        print("engelde, kaydırıldı", tag, sp["p"], "->", (round(vx, 2), round(vy, 2))); x, y = vx, vy
    out["face"] = [round(sp["face"][0] - x, 3), round(sp["face"][1] - y, 3)]
    out["p"] = [round(x * PX, 1), round(y * PX, 1)]; out["via"] = [round(vx * PX, 1), round(vy * PX, 1)]
    return out


# ------------------------------------------------------------------ görüntüler
def blur(a, r, n=2):
    for _ in range(n):
        for ax in (0, 1):
            p = [(0, 0)] * a.ndim; p[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, p, "edge"), ax, dtype=np.float64); m = a.shape[ax]
            a = ((c.take(range(2 * r + 1, 2 * r + 1 + m), ax) - c.take(range(0, m), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def newer(src, dst):
    return not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)


def keep_big(m, amin):
    """Küçük kopuk lekeleri at (gürültü farkı); m: bool."""
    s = 8; h, w = m.shape; H2, W2 = -(-h // s), -(-w // s)
    q = np.zeros((H2 * s, W2 * s), bool); q[:h, :w] = m; q = q.reshape(H2, s, W2, s).any((1, 3))
    lab = np.zeros(q.shape, int); n = 0; out = np.zeros(q.shape, bool)
    for j in range(H2):
        for i in range(W2):
            if q[j, i] and not lab[j, i]:
                n += 1; st = [(j, i)]; lab[j, i] = n; cells = []
                while st:
                    a_, b_ = st.pop(); cells.append((a_, b_))
                    for (dj, di) in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                        y, x = a_ + dj, b_ + di
                        if 0 <= y < H2 and 0 <= x < W2 and q[y, x] and not lab[y, x]:
                            lab[y, x] = n; st.append((y, x))
                if len(cells) * s * s >= amin:
                    for c in cells:
                        out[c] = True
    return m & np.repeat(np.repeat(out, s, 0), s, 1)[:h, :w]


def layer(k, crop):
    """tNN: tabandan gerçekten farklı olan yer (yumuşak kenarlı) kalır, gerisi saydam; yeni kırpım döner."""
    im = np.asarray(Image.open(os.path.join(D, "t%02d.png" % k)).convert("RGB")); dp = np.asarray(Image.open(os.path.join(D, "t%02d_d.png" % k)).convert("RGB"))
    X, Y, w, h = crop
    b = BASE[Y:Y + h, X:X + w]; bd = BASE_D[Y:Y + h, X:X + w]
    # işaretli fark bulanıklaştırılır: render gürültüsü sönümlenir, gölge ve cisim kalır
    d = np.abs(blur(im.astype(np.float32) - b.astype(np.float32), 6)).max(-1) > 5.0
    z = lambda q: q[..., 0].astype(np.int32) * 256 + q[..., 1]
    e = blur((np.abs(z(dp) - z(bd)) > 60).astype(np.float32), 1) > 0.5
    m = keep_big(d | e, 900) | keep_big(e, 120)
    al = np.clip(blur((blur(m.astype(np.float32), 5) > 0.015).astype(np.float32), 5) * 1.2 - 0.1, 0, 1)
    ys, xs = np.where(al > 0.004)
    y0, y1, x0, x1 = ys.min() // 4 * 4, min(h, (ys.max() // 4 + 1) * 4), xs.min() // 4 * 4, min(w, (xs.max() // 4 + 1) * 4)
    a8 = np.round(al * 255).astype(np.uint8); rgb = im.copy(); rgb[a8 == 0] = 0
    Image.fromarray(np.dstack([rgb, a8])[y0:y1, x0:x1]).save(os.path.join(OUT, "t%02d.png" % k), optimize=True)
    # derinlik: maske dışı taban derinliği (blit bütün kırpımı yazar)
    dd = np.where((al > 0.02)[..., None], dp, bd); Image.fromarray(dd[y0:y1, x0:x1]).save(os.path.join(OUT, "t%02d_d.png" % k), optimize=True)
    return [int(X + x0), int(Y + y0), int(x1 - x0), int(y1 - y0)]


for n in ("base", "base_d", "ground"):
    if newer(os.path.join(D, n + ".png"), os.path.join(OUT, n + ".png")):
        Image.open(os.path.join(D, n + ".png")).convert("RGB").save(os.path.join(OUT, n + ".png"), optimize=True)
BASE = np.asarray(Image.open(os.path.join(OUT, "base.png"))); BASE_D = np.asarray(Image.open(os.path.join(OUT, "base_d.png")))
have = [k for k in range(STEPS) if os.path.exists(os.path.join(D, "t%02d.png" % k))]
crops = json.load(open(os.path.join(D, "_crops.json"))) if os.path.exists(os.path.join(D, "_crops.json")) else {}
for k in have:
    src = os.path.join(D, "t%02d.png" % k)
    if str(k) not in crops or crops[str(k)][1] != os.path.getmtime(src) or not os.path.exists(os.path.join(OUT, "t%02d.png" % k)):
        crops[str(k)] = [layer(k, load("_t%02d.json" % k)["crop"]), os.path.getmtime(src)]
        print("katman", k, crops[str(k)][0], os.path.getsize(os.path.join(OUT, "t%02d.png" % k)) // 1024, "KB")
json.dump(crops, open(os.path.join(D, "_crops.json"), "w"))
near_k = {k: min(have, key=lambda q: abs(q - k)) for k in range(STEPS)}
for k, q in near_k.items():
    if q != k:
        for e in ("", "_d"):
            shutil.copy(os.path.join(OUT, "t%02d%s.png" % (q, e)), os.path.join(OUT, "t%02d%s.png" % (k, e)))
if os.path.exists(os.path.join(D, "loco.json")):
    for n in ("loco.png", "loco_d.png"):
        shutil.copy(os.path.join(D, n), os.path.join(OUT, n))

T1 = 5.3
# hat üstü ve tren bölgesi: her adımın kendi engelleri
for j in range(nh):
    for i in range(nw):
        if outside(i, j):
            solid[j][i] = True
steps, start = [], ij(-4.0, 1.5)
spots_all = {}
fxpx = lambda f: dict({k: v for k, v in f.items() if k not in ("p", "step")}, p=[round(v * PX, 1) for v in f["p"]])
allow = {k: None for k in camp["spots"]}
base_seen = None
for k in range(STEPS):
    t = load("_t%02d.json" % near_k[k])
    raw = [r[:] for r in solid]
    for c in t["cells"]:
        raw[c // nw][c % nw] = True
    seen = reach(dilate(raw), start)
    st = {"crop": crops[str(near_k[k])][0], "fx": [fxpx(f) for f in t["fx"]], "cells": t["cells"], "work": [w for w in (fix(s, raw, seen, "tren %d" % k) for s in t["work"]) if w]}
    steps.append(st)
    for id_, l in camp["spots"].items():        # kamp durakları her adımda geçerli kalmalı
        good = [i for i, s in enumerate(l) if near(seen, *s["p"]) is not None]
        allow[id_] = set(good) if allow[id_] is None else allow[id_] & set(good)
        if k == 0:
            spots_all[id_] = [fix(s, raw, seen, id_) for s in l]
for id_ in spots_all:
    keep = [s if (s and i in allow[id_]) else None for i, s in enumerate(spots_all[id_])]
    spots_all[id_] = [s for s in keep if s]
Y = camp.get("lay") or {"kogus": {"x0": -11.4, "x1": -5.2, "y": -4.3}, "revir": {"x0": -2.4, "x1": 2.0, "y0": -9.3, "y1": -5.9}, "atolye": {"x0": 5.5, "x1": 10.7, "y0": -6.9, "y1": -3.7},
                        "depo": {"x0": 4.6, "x1": 10.6, "y": -9.8}, "silahhane": {"x0": -9.7, "x1": -7.26, "y0": 9.3, "y1": 12.3}}
box = lambda n, a, b, c, d, z0, z1: (Y[n]["x0"] - a, Y[n]["x1"] + b, Y[n].get("y0", Y[n].get("y")) - c, Y[n].get("y1", Y[n].get("y")) + d, z0, z1)
L = {"kogus": box("kogus", 0.3, 0.2, 1.4, 1.6, 0.1, 3.75), "revir": box("revir", 0.2, 0.2, 0.0, 0.2, 0.0, 2.9), "atolye": box("atolye", 0.4, 0.3, 0.2, 0.3, 0.0, 3.1), "silahhane": box("silahhane", 0.1, 0.16, 0.1, 0.2, 0.0, 2.9),
     "depo": box("depo", 0.2, 0.2, 1.4, 1.4, 0.1, 3.8), "lokomotif": (-6.0, 10.6, 4.0, 6.7, 0.0, 4.3)}
b = []
for id_, (a0, a1, b0, b1, z0, z1) in L.items():
    lx, ly = screen({"lokomotif": 3.4, "kogus": Y["kogus"]["x0"] + 4.2}.get(id_, (a0 + a1) / 2), (b0 + b1) / 2, z1)
    b.append({"id": id_, "x0": a0 * PX, "x1": a1 * PX, "y0": b0 * PX, "y1": b1 * PX, "z0": z0 * PX, "z1": z1 * PX, "label": [round(lx, 1), round(ly - 6, 1)]})
J = {"iso": {"elev_deg": 35.0, "rot_deg": math.degrees(ROT), "sx0": SX0, "sy0": SY0, "width": W, "height": H, "scale": SCALE, "dmin": -3000.0, "dmax": 3000.0, "px_per_m": PX},
     "view_h": 640.0, "view_w": 1480.0, "buildings": b, "spots": spots_all, "fx": [fxpx(f) for f in camp["fx"]],
     "nav": {"cell": cell * PX, "x0": x0 * PX, "y0": y0 * PX, "w": nw, "h": nh, "rows": ["".join("#" if solid[j][i] else nav["rows"][j][i] for i in range(nw)) for j in range(nh)]},
     "steps": steps}
if os.path.exists(os.path.join(D, "loco.json")):
    J["loco"] = load("loco.json")
elif CITY != "haydarpasa":           # kalkış katmanı aynı tren, aynı hat, aynı ışık: Haydarpaşa'nınki kullanılır
    J["loco"] = json.load(open(os.path.join(OUT, "..", "back", "back.json")))["loco"]
json.dump(J, open(os.path.join(OUT, "back.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print("back.json", os.path.getsize(os.path.join(OUT, "back.json")) // 1024, "KB", {k: len(v) for k, v in spots_all.items()}, "adım", have)
