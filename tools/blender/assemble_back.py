"""build_back.py ara dosyalarını (_nav.json, _camp.json, _tXX.json, loco.json) tek back.json'da toplar.

  python3 tools/blender/assemble_back.py assets/scenes/back
Kişi duraklarını yürünebilir ızgaraya oturtur: durağa giden son serbest hücre "via" olarak yazılır, ulaşılamayan durak atılır.
Uzunluklar oyun pikseli (40 px = 1 m); ızgara satırlarında '#' engel, '1'..'4' yürüme bedeli."""
import sys, os, json, math
from collections import deque

D = sys.argv[1]
PX = 40.0
SX0, SY0, W, H, SCALE = -750.0, -330.0, 1500.0, 660.0, 2.0
ROT, ELEV = math.radians(float(os.environ.get("SONTREN_ROT", "-24"))), math.radians(35.0)
A = math.sqrt(0.5)
load = lambda n: json.load(open(os.path.join(D, n)))
nav, camp = load("_nav.json"), load("_camp.json")
cell, x0, y0, nw, nh = nav["cell"], nav["x0"], nav["y0"], nav["w"], nav["h"]
STEPS = 25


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


def near(seen, x, y, rmax=1.3):
    best, bd = None, rmax
    ci, cj = ij(x, y); k = int(rmax / cell) + 1
    for j in range(max(0, cj - k), min(nh, cj + k + 1)):
        for i in range(max(0, ci - k), min(nw, ci + k + 1)):
            if seen[j][i]:
                d = math.hypot(x0 + (i + 0.5) * cell - x, y0 + (j + 0.5) * cell - y)
                if d < bd:
                    best, bd = (i, j), d
    return best


def fix(sp, raw, seen, tag):
    """Durağı doğrula: kendi hücresi engelse en yakın serbest hücreye kaydır; via = ağdaki giriş hücresi."""
    x, y = sp["p"]
    out = dict(sp)
    if "z" in sp:          # iskele üstü: sabit durur, yürünmez
        out["p"] = [round(x * PX, 1), round(y * PX, 1)]; out["z"] = round(sp["z"] * PX, 1); out["face"] = [round((sp["face"][0] - x), 3), round((sp["face"][1] - y), 3)]
        return out
    v = near(seen, x, y)
    if v is None:
        print("ULAŞILMAZ", tag, sp["p"]); return None
    vx, vy = x0 + (v[0] + 0.5) * cell, y0 + (v[1] + 0.5) * cell
    i, j = ij(x, y)
    if raw[j][i]:
        print("engelde, kaydırıldı", tag, sp["p"], "->", (round(vx, 2), round(vy, 2))); x, y = vx, vy
    out["face"] = [round(sp["face"][0] - x, 3), round(sp["face"][1] - y, 3)]
    out["p"] = [round(x * PX, 1), round(y * PX, 1)]; out["via"] = [round(vx * PX, 1), round(vy * PX, 1)]
    return out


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
    fn = os.path.join(D, "_t%02d.json" % k)
    if not os.path.exists(fn):
        steps.append(None); continue
    t = load("_t%02d.json" % k)
    raw = [r[:] for r in solid]
    for c in t["cells"]:
        raw[c // nw][c % nw] = True
    seen = reach(dilate(raw), start)
    st = {"crop": t.get("crop"), "fx": [fxpx(f) for f in t["fx"]], "cells": t["cells"], "work": [w for w in (fix(s, raw, seen, "tren %d" % k) for s in t["work"]) if w]}
    steps.append(st)
    for id_, l in camp["spots"].items():        # kamp durakları her adımda geçerli kalmalı
        good = [i for i, s in enumerate(l) if near(seen, *s["p"]) is not None]
        allow[id_] = set(good) if allow[id_] is None else allow[id_] & set(good)
        if k == 0:
            spots_all[id_] = [fix(s, raw, seen, id_) for s in l]
for id_ in spots_all:
    keep = [s if (s and i in allow[id_]) else None for i, s in enumerate(spots_all[id_])]
    spots_all[id_] = [s for s in keep if s]
L = {"kogus": (-11.7, -5.0, -5.7, -2.7, 0.1, 3.75), "revir": (-2.6, 2.2, -9.3, -5.7, 0.0, 2.9), "atolye": (5.1, 11.0, -7.1, -3.4, 0.0, 3.1), "silahhane": (-9.8, -7.1, 9.2, 12.5, 0.0, 2.9),
     "depo": (4.4, 10.8, -11.2, -8.4, 0.1, 3.8), "lokomotif": (-6.0, 10.6, 4.0, 6.7, 0.0, 4.3)}
b = []
for id_, (a0, a1, b0, b1, z0, z1) in L.items():
    lx, ly = screen((a0 + a1) / 2 if id_ != "lokomotif" else 3.4, (b0 + b1) / 2, z1)
    b.append({"id": id_, "x0": a0 * PX, "x1": a1 * PX, "y0": b0 * PX, "y1": b1 * PX, "z0": z0 * PX, "z1": z1 * PX, "label": [round(lx, 1), round(ly - 6, 1)]})
J = {"iso": {"elev_deg": 35.0, "rot_deg": math.degrees(ROT), "sx0": SX0, "sy0": SY0, "width": W, "height": H, "scale": SCALE, "dmin": -3000.0, "dmax": 3000.0, "px_per_m": PX},
     "view_h": 640.0, "view_w": 1480.0, "buildings": b, "spots": spots_all, "fx": [fxpx(f) for f in camp["fx"]],
     "nav": {"cell": cell * PX, "x0": x0 * PX, "y0": y0 * PX, "w": nw, "h": nh, "rows": ["".join("#" if solid[j][i] else nav["rows"][j][i] for i in range(nw)) for j in range(nh)]},
     "steps": steps}
if os.path.exists(os.path.join(D, "loco.json")):
    J["loco"] = load("loco.json")
json.dump(J, open(os.path.join(D, "back.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print("back.json", os.path.getsize(os.path.join(D, "back.json")) // 1024, "KB", {k: len(v) for k, v in spots_all.items()}, "adım", sum(1 for s in steps if s))
