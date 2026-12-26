"""Tek seferlik rötuş (0.24): lokomotifin kazan basınç göstergesine kadran çizgileri, ibre ve kir ekler (üs görüntüleri)."""
import glob, math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import label, find_objects
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/scenes/back/")
Q = 12


def dial(n):
    s = n * Q; im = Image.new("RGBA", (s, s)); d = ImageDraw.Draw(im); c = s / 2; r = c * 0.90
    for i in range(300):      # kirli, camı matlaşmış kadran: üstten sol ışık
        k = i / 299; q = r * (1 - k); d.ellipse([c - q, c - q, c + q, c + q], fill=tuple(int(v * (0.70 + 0.30 * k ** 0.5)) for v in (196, 186, 163)) + (255,))
    d.arc([c - r * .78, c - r * .78, c + r * .78, c + r * .78], 20, 58, fill=(150, 34, 24, 255), width=int(r * .16))
    for i in range(9):
        a = math.radians(140 + i * 32.5); q0, q1 = (.58, .86) if i % 2 == 0 else (.70, .86)
        d.line([c + math.cos(a) * r * q0, c + math.sin(a) * r * q0, c + math.cos(a) * r * q1, c + math.sin(a) * r * q1], fill=(38, 33, 28, 255), width=int(r * .085))
    a = math.radians(318); d.line([c - math.cos(a) * r * .22, c - math.sin(a) * r * .22, c + math.cos(a) * r * .72, c + math.sin(a) * r * .72], fill=(20, 17, 15, 255), width=int(r * .12))
    d.ellipse([c - r * .13, c - r * .13, c + r * .13, c + r * .13], fill=(30, 26, 22, 255))
    d.arc([c - r * .84, c - r * .84, c + r * .84, c + r * .84], 195, 250, fill=(244, 240, 228, 150), width=int(r * .10))
    return np.asarray(im.resize((n, n), Image.LANCZOS)).astype(np.float32)


for f in sorted(glob.glob(P + "*.png")):
    im = Image.open(f); mode = im.mode; b = np.asarray(im.convert("RGBA")).astype(np.float32).copy()
    m = (b[..., :3].min(2) > 186) & (b[..., 3] > 200); lab, _ = label(m); L = []
    for i, q in enumerate(find_objects(lab)):
        h, w = q[0].stop - q[0].start, q[1].stop - q[1].start; s = (lab[q] == i + 1).sum()
        if not (12 <= w <= 18 and 12 <= h <= 18 and abs(w - h) <= 1 and s > 0.72 * w * h and b[q][..., :3][lab[q] == i + 1].std() < 14):
            continue
        y0, x0 = q[0].start - 2, q[1].start - 2; rim = b[y0:y0 + h + 4, x0:x0 + w + 4]; ring = np.concatenate([rim[1, 4:-4, :3], rim[-2, 4:-4, :3], rim[4:-4, 1, :3], rim[4:-4, -2, :3]])
        if not (ring[:, 0].mean() > ring[:, 2].mean() * 1.3):      # pirinç çerçevesi olan
            continue
        n = max(w, h) + 2; g = dial(n); yy, xx = q[0].start - 1, q[1].start - 1; k = g[..., 3:] / 255; r = b[yy:yy + n, xx:xx + n]; r[..., :3] = r[..., :3] * (1 - k) + g[..., :3] * k; L.append((x0, y0, w, h))
    if L:
        print(os.path.basename(f), L); Image.fromarray((b + 0.5).clip(0, 255).astype(np.uint8)).convert(mode).save(f, optimize=True)
