"""Yağmacı araçları (tools/blender/raiders.py çıktısı) -> assets/scenes/ride/raiders.webp (renk), raiders_n.webp (yarı çözünürlük: RG normal),
raiders.json. Kullanım: pack_raiders.py HAM_KLASÖR ÇIKTI_KLASÖR"""
import sys, os, json
import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
W = 2048; PAD = 4


def shelf(items):
    """Yüksekten alçağa raf dizilimi; köşeler çift sayıda (yarı çözünürlüklü normal dokusu aynı yere denk gelir)."""
    x = y = h = 0; pos = {}
    for k, (w, hh) in sorted(items.items(), key=lambda t: -t[1][1]):
        w += PAD; hh += PAD; w += w % 2; hh += hh % 2
        if x + w > W:
            x = 0; y += h; h = 0
        pos[k] = (x, y); x += w; h = max(h, hh)
    return pos, y + h


def bleed(c, a, n=6):
    """Saydam komşulara renk taşır: kenarda koyu çizgi kalmaz."""
    c = c.copy(); m = a > 0.02
    for _ in range(n):
        s = np.zeros_like(c); k = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            r = np.roll(m, (dy, dx), (0, 1)); s += np.roll(c, (dy, dx), (0, 1)) * r[..., None]; k += r
        f = ~m & (k > 0); c[f] = s[f] / k[f][:, None]; m = m | f
    return c


cells = {}; info = {}
for name in ("moto", "moto2", "araba", "dresin"):
    f = os.path.join(SRC, "veh_%s.npz" % name)
    if not os.path.exists(f):
        print("yok", name); continue
    d = np.load(f); col = d["color"].astype(np.float32) / 255.0; aux = d["aux"]; C = int(d["C"]); px = float(d["px"]); ax, ay = d["anchor"] * C
    n = [np.mod(np.round(aux[..., i]), 1024.0) / 1023.0 for i in (0, 1)]; n = np.stack(n, -1)
    fr = []
    for i in range(len(col)):
        a = col[i, ..., 3]; ys, xs = np.where(a > 0.03)
        x0, x1, y0, y1 = xs.min() // 2 * 2, xs.max() + 1, ys.min() // 2 * 2, ys.max() + 1
        c = bleed(col[i, y0:y1, x0:x1, :3], a[y0:y1, x0:x1]); nn = n[i, y0:y1, x0:x1].copy(); nn[a[y0:y1, x0:x1] < 0.5] = 0.5
        cells[(name, i)] = (np.dstack([c, a[y0:y1, x0:x1]]), nn); fr.append([round(float(x0 - ax), 2), round(float(y0 - ay), 2)])
    ny = len(d["yaws"]); nk = int(d["nk"])
    info[name] = {"px": px, "yaws": d["yaws"].tolist(), "nk": nk, "wreck": [nk * ny, int(d["th"][0][2]) if len(d["th"]) else len(col)],
                  "men": [[round(float(t[0]), 3), round(float(t[1]), 3), int(t[2])] for t in d["th"]], "mz": [[round(float(q), 1) for q in p] for p in d["mz"][:nk * ny]], "at": fr}
    print(name, len(col), "kare")
pos, H = shelf({k: (v[0].shape[1], v[0].shape[0]) for k, v in cells.items()}); H = (H + 3) // 4 * 4
A = np.zeros((H, W, 4), np.float32); N = np.full((H, W, 2), 0.5, np.float32)
for k, (c, n) in cells.items():
    x, y = pos[k]; h, w = c.shape[:2]; A[y:y + h, x:x + w] = c; N[y:y + h, x:x + w] = n
    info[k[0]]["at"][k[1]] += [int(x), int(y), int(w), int(h)]
Image.fromarray((np.clip(A, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "raiders.webp"), quality=93, method=6, exact=True, alpha_quality=100)
Nh = N.reshape(H // 2, 2, W // 2, 2, 2).mean((1, 3)); Nh = np.dstack([Nh, np.full(Nh.shape[:2], 0.5)])
Image.fromarray((np.clip(Nh, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "raiders_n.webp"), quality=90, method=6)
json.dump(info, open(os.path.join(OUT, "raiders.json"), "w"), separators=(",", ":"))
print("tamam", W, H, {f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in ("raiders.webp", "raiders_n.webp", "raiders.json")})
