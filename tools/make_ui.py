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


# ------------------------------------------------------------------ paneller: taranmış sac
# Orta bölüm bir doku periyodu kadardır ve oyunda bire bir döşenir (TILE): ek yeri görünmez. Pres çizgisi tam dilim sınırındadır.
SCAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender", "tex")


def scan(asset, n):
    im = Image.open(os.path.join(SCAN, asset, "diff.jpg")).convert("RGB")
    return np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255.0


def wrap(t, w, h, mg, ox=0, oy=0):
    """Doku periyodu orta bölümle çakışacak biçimde kenarlara taşırılır."""
    n = t.shape[0]
    return t[np.ix_((np.arange(h) - mg + oy) % n, (np.arange(w) - mg + ox) % n)]


def sheet(cw, ch, mg, base, seed, contrast=0.55, rust=0.35, scratch=0.5, border=3, radius=4, alpha=255, rivets=False, paint=None, cover=0.7, glow=1.0, groove=1.0):
    """cw, ch: orta bölüm (ikisi de doku periyodunu böler); mg: dilim payı."""
    w, h = cw + 2 * mg, ch + 2 * mg
    n = cw
    rs = np.random.default_rng(seed)
    ox, oy = int(rs.integers(0, n)), int(rs.integers(0, n))
    lum = lambda q: q @ np.array([0.3, 0.59, 0.11], np.float32)
    A = lum(wrap(scan("green_metal_rust", n), w, h, mg, ox, oy)); A = A / A.mean()                    # ince çizik ve akıntı
    B = lum(wrap(scan("rusty_metal_sheet", n), w, h, mg, oy, ox)); B = B / B.mean()                   # benek
    Q = scan("rusty_metal_04", n); q = np.clip((Q[..., 0] - Q[..., 2]) * 3.2 - 0.10, 0, 1)
    rm = wrap(q[..., None], w, h, mg, ox // 2, oy // 3)[..., 0]
    P = wrap(Q, w, h, mg, ox // 2, oy // 3)
    k = 1 + contrast * ((A - 1) * scratch * 2 + (B - 1) * 0.9)
    rgb = np.array(base, np.float32)[None, None] * 255 * k[..., None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    e = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy])
    if paint is not None:                                                                             # pul pul dökülmüş boya: kenarda ve pas altında kalkar
        g = lum(P); g = (g - g.min()) / (g.max() - g.min())
        keep = np.clip((g + 0.16 * np.clip(e / mg, 0, 1) - (1 - cover)) * 14, 0, 1)
        pc = np.array(paint, np.float32)[None, None] * 255 * (0.72 + 0.34 * B + 0.10 * (A - 1))[..., None]
        rgb = rgb * (1 - keep[..., None]) + pc * keep[..., None]
        rm = rm * (1 - keep * 0.85)
    rc = np.array([0.30, 0.155, 0.085], np.float32) * 255 * (0.35 + 0.9 * lum(P))[..., None] * (np.mean(base) / 0.12) ** 0.45
    a_ = np.clip(rm * rust * (1.0 + 0.7 * np.clip(1 - e / (mg * 1.4), 0, 1)), 0, 0.9)[..., None]
    rgb = rgb * (1 - a_) + rc * a_
    # pres kenar: dış pah, dilim sınırında ince oluk
    lit = np.zeros((h, w), np.float32)
    for t in range(border):
        f = 1 - t / border
        lit[t, t:w - t] += 34 * f * glow; lit[t:h - t, t] += 22 * f * glow
        lit[h - 1 - t, t:w - t] -= 60 * f; lit[t:h - t, w - 1 - t] -= 46 * f
    m = mg - 1
    v = groove
    lit[m, m:w - m] -= 9 * v; lit[m:h - m, m] -= 7 * v; lit[h - 1 - m, m:w - m] -= 7 * v; lit[m:h - m, w - 1 - m] -= 5 * v
    lit[m - 1, m:w - m] += 4 * v; lit[m:h - m, m - 1] += 3 * v; lit[h - m, m:w - m] += 5 * v; lit[m:h - m, w - m] += 4 * v
    rgb += lit[..., None] * np.array([1.0, 0.96, 0.88], np.float32)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    if rivets:                                                                                        # perçin: 4 kat büyük çizilip küçültülür
        s4 = 4; r = 4.6; c0 = mg * 0.5 + 1
        for (cx, cy) in ((c0, c0), (w - c0, c0), (c0, h - c0), (w - c0, h - c0)):
            t = Image.new("RGBA", (24 * s4, 24 * s4), (0, 0, 0, 0)); d = ImageDraw.Draw(t); o = 12 * s4
            d.ellipse([o - 7 * s4, o - 5 * s4, o + 7 * s4, o + 9 * s4], fill=(0, 0, 0, 90)); t = t.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(t)
            for j in range(18):
                f = j / 17.0; rr = r * s4 * (1 - f); q_ = -1.7 * s4 * f
                d.ellipse([o + q_ - rr, o + q_ - rr, o + q_ + rr, o + q_ + rr], fill=(int(38 + 84 * f), int(34 + 78 * f), int(30 + 68 * f), 255))
            t = t.resize((24, 24), Image.LANCZOS); im.alpha_composite(t, (int(cx) - 12, int(cy) - 12))
    out = np.asarray(im, np.float32).copy()
    mask = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=radius * 2, fill=alpha)
    out[..., 3] = np.asarray(mask.resize((w, h), Image.LANCZOS), np.float32)
    return out


def tone(a, k, add=0.0):
    o = a.copy(); o[..., :3] = np.clip(o[..., :3] * k + add, 0, 255)
    return o


save(sheet(1024, 1024, 22, (0.082, 0.079, 0.073), 2, 1.0, 0.75, 0.55, 5, 6, 246, True), "plate.png")
cd = sheet(640, 640, 12, (0.170, 0.163, 0.150), 3, 0.85, 0.34, 0.10, 3, 4)
save(cd, "card.png"); save(tone(cd, 1.2, 5), "card_hi.png")
save(sheet(640, 640, 10, (0.060, 0.059, 0.056), 5, 0.8, 0.25, 0.3, 2, 3, 230, glow=0.3, groove=0.0), "inset.png")
# düğmeler ve sekmeler: orta bölüm 512 x 64 (en büyük düğmeden geniş)
def bar(base, seed, **k):
    k.setdefault("rust", 0.3); h_ = k.pop("ch", 128)
    a = sheet(512, 512, 10, base, seed, border=3, radius=4, **k)
    top, bot = a[:10 + h_], a[-10:]                      # boyu kısalt: alt pay korunur
    return np.concatenate([top, bot])
b = bar((0.215, 0.207, 0.192), 11, scratch=0.2, contrast=0.8, groove=0.8); save(b, "btn.png"); save(tone(b, 1.25, 8), "btn_hover.png"); save(tone(b, 0.68), "btn_press.png")
bd = bar((0.10, 0.098, 0.094), 12, rust=0.14, glow=0.4); bd[..., 3] *= 0.85; save(bd, "btn_off.png")
pr = bar((0.20, 0.185, 0.165), 13, rust=0.5, paint=(0.43, 0.20, 0.06), cover=0.86, groove=0.6)
save(pr, "btn_primary.png"); save(tone(pr, 1.2, 6), "btn_primary_hover.png"); save(tone(pr, 0.72), "btn_primary_press.png")
gr = bar((0.20, 0.185, 0.165), 15, rust=0.5, paint=(0.19, 0.24, 0.13), cover=0.86, groove=0.6); save(gr, "btn_green.png"); save(tone(gr, 1.2, 6), "btn_green_hover.png")
save(bar((0.125, 0.122, 0.114), 21, rust=0.35, contrast=0.8, scratch=0.3, groove=0.6), "tab.png")
save(bar((0.17, 0.16, 0.14), 22, rust=0.5, paint=(0.385, 0.29, 0.085), cover=0.78, groove=0.6), "tab_on.png")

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
