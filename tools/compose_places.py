"""Yeni savaş alanlarını (peronlar, liman) gar aşamalarıyla birleştirir.

Her alan bir kez tam render edilir (build_front.py --place rails|harbor, kademe 0). Gar, teras ve siper gerisi o
kademenin bitmiş sokak haritasından alınır (assets/scenes/front/s0..s3); birleşme çizgisi yolun kaldırım taşı
boyunca, dünyada x = 0.7..1.3 m arasındadır. İki yanın zemini orada aynıdır. Derinlik ve zemin haritaları keskin birleşir.
Kademe 3'te kalenin projektörleri sahayı da aydınlatır: sokağın 3. ve 2. kademe gecelerinin yumuşatılmış oranı.

  python tools/compose_places.py RENDER_DIR [rails harbor]
"""
import json, os, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1]
ONLY = sys.argv[2:] or ["rails", "harbor"]
FR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "scenes", "front")
SX0, SY0, SCALE = -480, -400, 1.8
MOON = {"rails": (1.2, 0.07), "harbor": (1.05, 0.03)}      # gece çarpanı, gündüz renginden ay ışığı payı


def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


def seam(shape):
    """0: gar yanı, 1: yeni alan."""
    H, W = shape[:2]
    u = (np.arange(W) + 0.5) / SCALE + SX0
    v = (np.arange(H) + 0.5) / SCALE + SY0
    U, V = np.meshgrid(u, v)
    a = np.radians(5.0)              # harita 5 derece dönük (kamera -40, eğim 35): zemin noktasının dünya konumu
    X = np.cos(a) * U / 40.0 + np.sin(a) * V / (40.0 * np.sin(np.radians(35.0)))
    Y = -np.sin(a) * U / 40.0 + np.cos(a) * V / (40.0 * np.sin(np.radians(35.0)))
    # kuzeyde gar binasının yan duvarı 1.6 m'ye uzanır: çizgi orada sağa kayar
    x0 = 0.7 + 1.0 * np.clip((-6.6 - Y) / 0.8, 0, 1)
    t = np.clip((X - x0) / 0.6, 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, r):
    """Kutu bulanıklık (iki geçiş), küçük ölçekte."""
    for _ in range(2):
        for ax in (0, 1):
            k = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode="edge")
            c = np.cumsum(k, axis=ax)
            n = a.shape[ax]
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax); lo = np.take(c, np.arange(0, n), axis=ax)
            a = (hi - lo) / (2 * r + 1)
    return a


def small(img, q=6):
    H, W = img.shape[:2]
    return np.asarray(Image.fromarray(img).resize((W // q, H // q), Image.BOX), np.float32)


def flood_gain():
    """Kademe 3 projektörünün sahaya verdiği ışık (kanal başına oran)."""
    a, b = small(load(os.path.join(FR, "s2", "night.png"))), small(load(os.path.join(FR, "s3", "night.png")))
    g = (blur(b, 7) + 4.0) / (blur(a, 7) + 4.0)
    g = np.clip(blur(g, 4), 1.0, 3.2)
    return g


def hot(img, fx):
    """Ateşin dibinde beyaza patlayan tahta ve kum turuncuya çekilir. Elektrik kesintisinde shader sıcak ışığı renginden
    tanır (weather.gdshaderinc wx_night): beyazlaşan yer lamba sanılıp karartılmasın."""
    H, W = img.shape[:2]
    e = np.radians(35.0); c5, s5 = np.cos(np.radians(5.0)), np.sin(np.radians(5.0))
    for f in fx:
        if f["kind"] != "fire":
            continue
        x, y, z = f["p"]
        px = (c5 * x - s5 * y - SX0) * SCALE; py = (np.sin(e) * (s5 * x + c5 * y) - np.cos(e) * z - SY0) * SCALE
        r = 115.0 * SCALE * f["s"] ** 0.5
        x0, x1, y0, y1 = int(max(0, px - r)), int(min(W, px + r)), int(max(0, py - r)), int(min(H, py + r))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        k = np.clip(1.5 * (1 - np.hypot(xx - px, yy - py) / r), 0, 1)[..., None]
        q = img[y0:y1, x0:x1]
        t = np.minimum(q, q[..., :1] * np.array([1.0, 0.76, 0.42], np.float32))
        img[y0:y1, x0:x1] = q * (1 - k) + t * k
    return img


def up(a, shape):
    return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((shape[1], shape[0]), Image.BICUBIC)) for i in range(a.shape[2])], -1)


def main():
    k = None
    fg = flood_gain()
    for pl in ONLY:
        d = os.path.join(SRC, pl)
        im = {q: load(os.path.join(d, q + ".png")) for q in ("day", "night", "depth", "ground")}
        meta = json.load(open(os.path.join(d, "front.json")))
        if k is None:
            k = seam(im["day"].shape)[..., None]
        for st in range(4):
            o = os.path.join(FR, pl, "s%d" % st)
            os.makedirs(o, exist_ok=True)
            s_ = os.path.join(FR, "s%d" % st)
            for q in ("day", "night"):
                a, b = load(os.path.join(s_, q + ".png")).astype(np.float32), im[q].astype(np.float32)
                if q == "night":      # ay ışığı: koyu balast ve betonda sürü seçilsin
                    b = b * MOON[pl][0] + im["day"].astype(np.float32) * np.array([0.9, 1.0, 1.2], np.float32) * MOON[pl][1]
                    b = hot(b, meta["fx"])
                if q == "night" and st == 3:
                    b = np.clip(b * up(fg, b.shape), 0, 255)
                Image.fromarray(np.clip(np.round(a * (1 - k) + b * k), 0, 255).astype(np.uint8)).save(os.path.join(o, q + ".png"), optimize=True)
            for q in ("depth", "ground"):
                Image.fromarray(np.where(k > 0.5, im[q], load(os.path.join(s_, q + ".png")))).save(os.path.join(o, q + ".png"), optimize=True)
            j = json.load(open(os.path.join(s_, "front.json")))
            LIM = 1.5 * 40
            j["fx"] = [f for f in j["fx"] if f["p"][0] < LIM] + [f for f in meta["fx"] if f["p"][0] >= LIM]
            at = lambda f: f["c"][0] if "c" in f else f["a"][0]      # daire ya da duvar
            j["obstacles"] = [f for f in j["obstacles"] if at(f) < LIM] + [f for f in meta["obstacles"] if at(f) >= LIM]
            json.dump(j, open(os.path.join(o, "front.json"), "w"), ensure_ascii=False)
        print(pl, "tamam", flush=True)


if __name__ == "__main__":
    main()
