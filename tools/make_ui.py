"""Arayüz dokuları: kıyamet sonrası metal paneller (perçin, pas, çizik), aşınmış düğmeler, tehlike şeridi ve
şablon (stencil) tarzı beyaz simgeler (oyunda renklendirilir). Çıktı: assets/ui/*.png

Kullanım: python3 tools/make_ui.py
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui")
os.makedirs(OUT, exist_ok=True)
R = np.random.default_rng(7)


def noise(w, h, scale, octaves=4, seed=0):
    """Değer gürültüsü (yumuşak, çok oktavlı)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale * (2 ** o)))
        g = rng.random((s + 1, s + 1)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(img, np.float32) / 255.0 * amp
        tot += amp
        amp *= 0.5
    return out / tot


def save(a, name):
    a = np.clip(a, 0, 255).astype(np.uint8)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, name))


def plate(w, h, base, border=6, rivets=True, rust=0.6, seed=1, scratches=26, alpha=245, radius=6):
    n1 = noise(w, h, 3, 5, seed)
    n2 = noise(w, h, 9, 3, seed + 1)
    rgb = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        rgb[..., i] = base[i] * (0.82 + 0.36 * n1) * 255
    # pas lekeleri: altta yoğun, akıntı şeklinde
    yy = np.linspace(0, 1, h)[:, None]
    streak = noise(w, h, 1, 2, seed + 5)
    streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).resize((w, h)).filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    rm = np.clip((n2 - 0.55) * 3.0 + yy * 0.6 * rust + (streak - 0.6) * 1.5 * rust, 0, 1) * rust
    rust_col = np.array([0.36, 0.17, 0.07]) * 255
    rgb = rgb * (1 - rm[..., None] * 0.8) + rust_col * rm[..., None] * 0.8 * (0.7 + 0.6 * n1[..., None])
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov, "RGBA")
    rnd = random.Random(seed)
    for _ in range(scratches):
        x0, y0 = rnd.uniform(0, w), rnd.uniform(0, h)
        a = rnd.uniform(-0.6, 0.6) + (math.pi if rnd.random() < 0.5 else 0)
        L = rnd.uniform(6, w * 0.3)
        d.line([(x0, y0), (x0 + math.cos(a) * L, y0 + math.sin(a) * L)], fill=(190, 185, 170, rnd.randint(10, 26)), width=1)
    # kenar: üst/sol ışık, alt/sağ gölge (pres sac kenarı)
    for k in range(border):
        t = k / border
        hi = int(38 * (1 - t)); lo = int(110 * (1 - t))
        d.line([(k, k), (w - 1 - k, k)], fill=(255, 245, 220, hi))
        d.line([(k, k), (k, h - 1 - k)], fill=(255, 245, 220, int(hi * 0.7)))
        d.line([(k, h - 1 - k), (w - 1 - k, h - 1 - k)], fill=(0, 0, 0, lo))
        d.line([(w - 1 - k, k), (w - 1 - k, h - 1 - k)], fill=(0, 0, 0, int(lo * 0.8)))
    d.rectangle([0, 0, w - 1, h - 1], outline=(0, 0, 0, 200), width=1)
    if rivets:
        for (cx, cy) in ((border + 7, border + 7), (w - border - 8, border + 7), (border + 7, h - border - 8), (w - border - 8, h - border - 8)):
            d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(30, 28, 25, 255))
            d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(110, 104, 92, 255))
            d.ellipse([cx - 2, cy - 3, cx + 1, cy], fill=(190, 182, 165, 200))
            d.ellipse([cx - 5, cy - 1, cx + 5, cy + 7], fill=(80, 38, 15, 30))
    im = Image.alpha_composite(im, ov)
    a = np.asarray(im, np.float32)
    # köşe yuvarlama
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=alpha)
    a[..., 3] = np.asarray(mask, np.float32)
    return a


def chipped_paint(a, col, seed, cover=0.75):
    """Boyalı sac: boya pul pul dökülmüş, altından metal görünür."""
    h, w = a.shape[:2]
    n = noise(w, h, 6, 4, seed)
    edge = np.ones((h, w), np.float32)
    bw = 5
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float32)
    edge = np.clip(dist / (bw * 1.2), 0, 1)
    paint = (n * (0.55 + 0.45 * edge) + 0.25 * edge) > (1.15 - cover)
    out = a.copy()
    pc = np.array(col, np.float32) * 255
    shade = 0.85 + 0.3 * noise(w, h, 12, 2, seed + 3)
    out[..., :3] = np.where(paint[..., None], pc * shade[..., None] * (0.75 + 0.25 * (a[..., :3] / 255.0)), a[..., :3])
    return out


# ------------------------------------------------------------------ paneller
save(plate(256, 256, (0.12, 0.12, 0.11), border=7, rust=0.5, seed=2), "plate.png")
save(plate(128, 128, (0.16, 0.155, 0.14), border=4, rivets=False, rust=0.35, seed=3, scratches=12, radius=4), "card.png")
save(plate(128, 128, (0.2, 0.19, 0.17), border=4, rivets=False, rust=0.25, seed=4, scratches=10, radius=4), "card_hi.png")
save(plate(128, 128, (0.09, 0.09, 0.085), border=3, rivets=False, rust=0.2, seed=5, scratches=12, radius=3, alpha=225), "inset.png")
# düğmeler
b = plate(160, 56, (0.2, 0.2, 0.19), border=4, rivets=False, rust=0.3, seed=11, scratches=15, radius=4)
save(b, "btn.png")
bh = b.copy(); bh[..., :3] = np.clip(bh[..., :3] * 1.25 + 8, 0, 255); save(bh, "btn_hover.png")
bp = b.copy(); bp[..., :3] = bp[..., :3] * 0.7; save(bp, "btn_press.png")
bd = plate(160, 56, (0.1, 0.1, 0.1), border=3, rivets=False, rust=0.15, seed=12, scratches=8, radius=4); bd[..., 3] *= 0.85; save(bd, "btn_off.png")
pr = chipped_paint(plate(160, 56, (0.18, 0.17, 0.15), border=4, rivets=False, rust=0.2, seed=13, scratches=10, radius=4), (0.62, 0.3, 0.07), 14, 0.82)
save(pr, "btn_primary.png")
prh = pr.copy(); prh[..., :3] = np.clip(prh[..., :3] * 1.2 + 6, 0, 255); save(prh, "btn_primary_hover.png")
prp = pr.copy(); prp[..., :3] *= 0.72; save(prp, "btn_primary_press.png")
gr = chipped_paint(plate(160, 56, (0.18, 0.17, 0.15), border=4, rivets=False, rust=0.2, seed=15, scratches=10, radius=4), (0.24, 0.3, 0.16), 16, 0.82)
save(gr, "btn_green.png")
grh = gr.copy(); grh[..., :3] = np.clip(grh[..., :3] * 1.2 + 6, 0, 255); save(grh, "btn_green_hover.png")
# sekmeler
tab = plate(160, 64, (0.13, 0.13, 0.12), border=3, rivets=False, rust=0.3, seed=21, scratches=10, radius=3); save(tab, "tab.png")
ta = chipped_paint(plate(160, 64, (0.2, 0.19, 0.17), border=3, rivets=False, rust=0.2, seed=22, scratches=10, radius=3), (0.55, 0.42, 0.12), 23, 0.6)
save(ta, "tab_on.png")

# tehlike şeridi (döşenir)
w, h = 64, 16
hz = np.zeros((h, w, 4), np.float32)
yy, xx = np.mgrid[0:h, 0:w]
stripe = ((xx + yy) // 8) % 2 == 0
n = noise(w, h, 4, 3, 31)
hz[..., 0] = np.where(stripe, 0.85 * 255, 0.08 * 255) * (0.8 + 0.3 * n)
hz[..., 1] = np.where(stripe, 0.62 * 255, 0.08 * 255) * (0.8 + 0.3 * n)
hz[..., 2] = np.where(stripe, 0.12 * 255, 0.07 * 255) * (0.8 + 0.3 * n)
hz[..., 3] = 255 * np.where(n > 0.25, 1.0, 0.65)
save(hz, "hazard.png")

# ------------------------------------------------------------------ simgeler (beyaz, 4x çizip küçült)
S = 96
K = 4


def icon(name, fn):
    im = Image.new("L", (S * K, S * K), 0)
    d = ImageDraw.Draw(im)
    fn(d, S * K)
    im = im.resize((S, S), Image.LANCZOS)
    a = np.zeros((S, S, 4), np.float32)
    a[..., :3] = 255
    a[..., 3] = np.asarray(im, np.float32)
    save(a, "i_" + name + ".png")


def P(pts, s):
    return [(x * s, y * s) for x, y in pts]


def gear(d, s, cx=0.5, cy=0.5, r=0.36, teeth=8, hole=0.13, fill=255):
    pts = []
    for i in range(teeth * 2):
        a = i * math.pi / teeth
        rr = r if i % 2 == 0 else r * 0.78
        for da in (-0.17, 0.17):
            pts.append((cx + math.cos(a + da) * rr, cy + math.sin(a + da) * rr))
    d.polygon(P(pts, s), fill=fill)
    d.ellipse([(cx - hole) * s, (cy - hole) * s, (cx + hole) * s, (cy + hole) * s], fill=0)


def i_scrap(d, s):
    gear(d, s, 0.38, 0.42, 0.28, 7, 0.09)
    d.polygon(P([(0.55, 0.6), (0.92, 0.5), (0.95, 0.62), (0.6, 0.75)], s), fill=255)
    d.polygon(P([(0.12, 0.78), (0.5, 0.72), (0.56, 0.86), (0.16, 0.9)], s), fill=255)
    d.rectangle(P([(0.7, 0.18), (0.78, 0.45)], s), fill=255)
    d.rectangle(P([(0.64, 0.14), (0.84, 0.22)], s), fill=255)


def i_parts(d, s):
    gear(d, s, 0.5, 0.5, 0.4, 10, 0.12)
    d.ellipse(P([(0.36, 0.36), (0.64, 0.64)], s), outline=0, width=int(0.03 * s))


def i_crew(d, s):   # kask ve omuzlar
    d.chord(P([(0.2, 0.12), (0.8, 0.7)], s), 180, 360, fill=255)
    d.rectangle(P([(0.14, 0.4), (0.86, 0.46)], s), fill=255)
    d.ellipse(P([(0.33, 0.42), (0.67, 0.66)], s), fill=255)
    d.chord(P([(0.08, 0.62), (0.92, 1.25)], s), 180, 360, fill=255)


def i_train(d, s):
    d.rectangle(P([(0.1, 0.42), (0.62, 0.7)], s), fill=255)        # kazan
    d.rectangle(P([(0.6, 0.26), (0.9, 0.7)], s), fill=255)         # kabin
    d.rectangle(P([(0.66, 0.32), (0.84, 0.46)], s), fill=0)        # pencere
    d.rectangle(P([(0.18, 0.22), (0.28, 0.42)], s), fill=255)      # baca
    d.rectangle(P([(0.14, 0.18), (0.32, 0.24)], s), fill=255)
    d.polygon(P([(0.02, 0.72), (0.1, 0.5), (0.1, 0.72)], s), fill=255)
    for x in (0.24, 0.46, 0.74):
        d.ellipse(P([(x - 0.1, 0.62), (x + 0.1, 0.82)], s), fill=255)
        d.ellipse(P([(x - 0.04, 0.68), (x + 0.04, 0.76)], s), fill=0)
    d.rectangle(P([(0.0, 0.86), (1.0, 0.9)], s), fill=255)


def i_wrench(d, s):
    d.polygon(P([(0.22, 0.86), (0.14, 0.78), (0.6, 0.32), (0.68, 0.4)], s), fill=255)
    d.ellipse(P([(0.52, 0.08), (0.92, 0.48)], s), fill=255)
    d.polygon(P([(0.68, 0.06), (0.8, 0.2), (0.74, 0.3), (0.6, 0.22)], s), fill=0)
    d.ellipse(P([(0.1, 0.74), (0.3, 0.94)], s), fill=255)


def i_gun(d, s):
    d.polygon(P([(0.04, 0.42), (0.62, 0.42), (0.62, 0.38), (0.96, 0.38), (0.96, 0.46), (0.62, 0.48), (0.58, 0.54),
                 (0.42, 0.54), (0.38, 0.68), (0.3, 0.68), (0.32, 0.54), (0.2, 0.54), (0.06, 0.66), (0.02, 0.6)], s), fill=255)
    d.polygon(P([(0.44, 0.54), (0.52, 0.54), (0.56, 0.78), (0.48, 0.8)], s), fill=255)


def i_bed(d, s):
    d.rectangle(P([(0.06, 0.3), (0.12, 0.84)], s), fill=255)
    d.rectangle(P([(0.88, 0.5), (0.94, 0.84)], s), fill=255)
    d.rectangle(P([(0.06, 0.6), (0.94, 0.7)], s), fill=255)
    d.rounded_rectangle(P([(0.16, 0.42), (0.36, 0.58)], s), radius=int(0.04 * s), fill=255)
    d.rounded_rectangle(P([(0.38, 0.46), (0.92, 0.6)], s), radius=int(0.04 * s), fill=255)


def i_cross(d, s):
    d.rectangle(P([(0.38, 0.12), (0.62, 0.88)], s), fill=255)
    d.rectangle(P([(0.12, 0.38), (0.88, 0.62)], s), fill=255)


def i_box(d, s):
    d.rectangle(P([(0.12, 0.22), (0.88, 0.86)], s), fill=255)
    for y in (0.42, 0.64):
        d.line(P([(0.12, y), (0.88, y)], s), fill=0, width=int(0.035 * s))
    d.line(P([(0.14, 0.24), (0.86, 0.84)], s), fill=0, width=int(0.04 * s))
    d.rectangle(P([(0.12, 0.22), (0.88, 0.86)], s), outline=0, width=int(0.035 * s))


def i_lock(d, s):
    d.arc(P([(0.28, 0.1), (0.72, 0.6)], s), 180, 360, fill=255, width=int(0.08 * s))
    d.rectangle(P([(0.28, 0.32), (0.36, 0.48)], s), fill=255)
    d.rectangle(P([(0.64, 0.32), (0.72, 0.48)], s), fill=255)
    d.rounded_rectangle(P([(0.18, 0.44), (0.82, 0.9)], s), radius=int(0.06 * s), fill=255)
    d.ellipse(P([(0.44, 0.56), (0.56, 0.68)], s), fill=0)
    d.rectangle(P([(0.47, 0.64), (0.53, 0.78)], s), fill=0)


def i_chevron(d, s):
    d.polygon(P([(0.1, 0.55), (0.5, 0.25), (0.9, 0.55), (0.9, 0.75), (0.5, 0.45), (0.1, 0.75)], s), fill=255)


def i_skull(d, s):
    d.ellipse(P([(0.18, 0.1), (0.82, 0.7)], s), fill=255)
    d.rectangle(P([(0.3, 0.55), (0.7, 0.86)], s), fill=255)
    d.ellipse(P([(0.28, 0.34), (0.46, 0.52)], s), fill=0)
    d.ellipse(P([(0.54, 0.34), (0.72, 0.52)], s), fill=0)
    d.polygon(P([(0.5, 0.54), (0.45, 0.64), (0.55, 0.64)], s), fill=0)
    for x in (0.4, 0.5, 0.6):
        d.line(P([(x, 0.72), (x, 0.86)], s), fill=0, width=int(0.03 * s))


def i_shield(d, s):
    d.polygon(P([(0.5, 0.06), (0.86, 0.2), (0.82, 0.56), (0.5, 0.94), (0.18, 0.56), (0.14, 0.2)], s), fill=255)
    d.polygon(P([(0.5, 0.18), (0.74, 0.28), (0.71, 0.54), (0.5, 0.8)], s), fill=0)


def i_clock(d, s):
    d.ellipse(P([(0.1, 0.1), (0.9, 0.9)], s), fill=255)
    d.ellipse(P([(0.18, 0.18), (0.82, 0.82)], s), fill=0)
    d.line(P([(0.5, 0.5), (0.5, 0.26)], s), fill=255, width=int(0.06 * s))
    d.line(P([(0.5, 0.5), (0.68, 0.58)], s), fill=255, width=int(0.06 * s))


def i_ammo(d, s):
    for x in (0.22, 0.44, 0.66):
        d.rectangle(P([(x, 0.4), (x + 0.14, 0.88)], s), fill=255)
        d.chord(P([(x, 0.16), (x + 0.14, 0.6)], s), 180, 360, fill=255)
        d.line(P([(x, 0.78), (x + 0.14, 0.78)], s), fill=0, width=int(0.025 * s))


def i_target(d, s):
    for r, f in ((0.42, 255), (0.32, 0), (0.22, 255), (0.12, 0)):
        d.ellipse(P([(0.5 - r, 0.5 - r), (0.5 + r, 0.5 + r)], s), fill=f)
    d.rectangle(P([(0.48, 0.02), (0.52, 0.98)], s), fill=255)
    d.rectangle(P([(0.02, 0.48), (0.98, 0.52)], s), fill=255)


def i_heart(d, s):
    d.ellipse(P([(0.1, 0.16), (0.52, 0.58)], s), fill=255)
    d.ellipse(P([(0.48, 0.16), (0.9, 0.58)], s), fill=255)
    d.polygon(P([(0.12, 0.44), (0.88, 0.44), (0.5, 0.88)], s), fill=255)


def i_speed(d, s):
    for k in range(3):
        x = 0.12 + k * 0.26
        d.polygon(P([(x, 0.2), (x + 0.3, 0.5), (x, 0.8), (x + 0.1, 0.5)], s), fill=255)


def i_sound(d, s):
    d.polygon(P([(0.1, 0.38), (0.28, 0.38), (0.5, 0.18), (0.5, 0.82), (0.28, 0.62), (0.1, 0.62)], s), fill=255)
    d.arc(P([(0.42, 0.28), (0.72, 0.72)], s), -50, 50, fill=255, width=int(0.06 * s))
    d.arc(P([(0.44, 0.14), (0.9, 0.86)], s), -50, 50, fill=255, width=int(0.06 * s))


def i_pause(d, s):
    d.rectangle(P([(0.2, 0.14), (0.42, 0.86)], s), fill=255)
    d.rectangle(P([(0.58, 0.14), (0.8, 0.86)], s), fill=255)


def i_gear(d, s):
    gear(d, s, r=0.44, hole=0.16)


def i_moon(d, s):
    d.ellipse(P([(0.14, 0.12), (0.86, 0.84)], s), fill=255)
    d.ellipse(P([(0.36, 0.02), (1.0, 0.7)], s), fill=0)


def i_sun(d, s):
    d.ellipse(P([(0.3, 0.3), (0.7, 0.7)], s), fill=255)
    for i in range(8):
        a = i * math.pi / 4
        d.line(P([(0.5 + math.cos(a) * 0.28, 0.5 + math.sin(a) * 0.28), (0.5 + math.cos(a) * 0.44, 0.5 + math.sin(a) * 0.44)], s),
               fill=255, width=int(0.07 * s))


def i_check(d, s):
    d.line(P([(0.14, 0.52), (0.4, 0.78), (0.88, 0.22)], s), fill=255, width=int(0.13 * s), joint="curve")


def i_inf(d, s):   # sonsuz işareti
    w = int(0.1 * s)
    pts = []
    for i in range(121):
        a = i * 2 * math.pi / 120
        k = 0.43 / (1 + math.sin(a) ** 2)
        pts.append((0.5 + math.cos(a) * k, 0.5 + math.sin(a) * math.cos(a) * k * 1.25))
    d.line(P(pts, s), fill=255, width=w, joint="curve")
    for x, y in pts[::3]:
        d.ellipse([(x * s - w / 2), (y * s - w / 2), (x * s + w / 2), (y * s + w / 2)], fill=255)


def i_cup(d, s):   # kupa
    d.arc(P([(0.06, 0.14), (0.42, 0.52)], s), 80, 280, fill=255, width=int(0.07 * s))
    d.arc(P([(0.58, 0.14), (0.94, 0.52)], s), 260, 100, fill=255, width=int(0.07 * s))
    d.polygon(P([(0.24, 0.08), (0.76, 0.08), (0.72, 0.4), (0.62, 0.56), (0.55, 0.6), (0.55, 0.76), (0.45, 0.76), (0.45, 0.6), (0.38, 0.56), (0.28, 0.4)], s), fill=255)
    d.rectangle(P([(0.34, 0.74), (0.66, 0.8)], s), fill=255)
    d.rectangle(P([(0.26, 0.82), (0.74, 0.92)], s), fill=255)


def i_medal(d, s):   # kurdeleli madalya
    d.polygon(P([(0.2, 0.05), (0.42, 0.05), (0.56, 0.42), (0.4, 0.48)], s), fill=255)
    d.polygon(P([(0.8, 0.05), (0.58, 0.05), (0.44, 0.42), (0.6, 0.48)], s), fill=255)
    d.ellipse(P([(0.24, 0.42), (0.76, 0.94)], s), fill=255)
    d.ellipse(P([(0.3, 0.48), (0.7, 0.88)], s), fill=0)
    st = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 0.17 if i % 2 == 0 else 0.07
        st.append((0.5 + math.cos(a) * r, 0.68 + math.sin(a) * r))
    d.polygon(P(st, s), fill=255)


def i_gren(d, s):   # el bombası
    d.ellipse(P([(0.2, 0.32), (0.76, 0.94)], s), fill=255)
    for y in (0.48, 0.63, 0.78):
        d.line(P([(0.2, y), (0.76, y)], s), fill=0, width=int(0.035 * s))
    for x in (0.38, 0.58):
        d.line(P([(x, 0.34), (x, 0.92)], s), fill=0, width=int(0.035 * s))
    d.rectangle(P([(0.38, 0.16), (0.58, 0.34)], s), fill=255)
    d.polygon(P([(0.5, 0.1), (0.74, 0.1), (0.9, 0.46), (0.82, 0.5), (0.68, 0.2), (0.5, 0.2)], s), fill=255)
    d.ellipse(P([(0.14, 0.08), (0.36, 0.3)], s), fill=255)
    d.ellipse(P([(0.19, 0.13), (0.31, 0.25)], s), fill=0)


def i_fire(d, s):   # alev
    d.polygon(P([(0.52, 0.03), (0.62, 0.2), (0.76, 0.34), (0.84, 0.54), (0.8, 0.76), (0.66, 0.92), (0.5, 0.96), (0.32, 0.92), (0.2, 0.77), (0.17, 0.58), (0.25, 0.4), (0.32, 0.5), (0.4, 0.44), (0.42, 0.24)], s), fill=255)
    d.polygon(P([(0.52, 0.5), (0.62, 0.64), (0.64, 0.78), (0.57, 0.89), (0.46, 0.9), (0.37, 0.81), (0.37, 0.7), (0.46, 0.66)], s), fill=0)


def i_molo(d, s):   # molotof: şişe ve yanan bez
    d.polygon(P([(0.28, 0.5), (0.36, 0.4), (0.38, 0.3), (0.56, 0.3), (0.58, 0.4), (0.66, 0.5), (0.66, 0.94), (0.28, 0.94)], s), fill=255)
    d.rectangle(P([(0.33, 0.62), (0.61, 0.8)], s), fill=0)
    d.polygon(P([(0.44, 0.3), (0.42, 0.2), (0.5, 0.02), (0.56, 0.12), (0.68, 0.06), (0.66, 0.2), (0.54, 0.3)], s), fill=255)


for nm, fn in list(globals().items()):
    if nm.startswith("i_") and callable(fn):
        icon(nm[2:], fn)
print("ok", sorted(os.listdir(OUT)))
