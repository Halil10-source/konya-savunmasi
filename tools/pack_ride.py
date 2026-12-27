"""Yol savaşının çizimlerini (tools/blender/build_ride.py) oyunun okuduğu dosyalara çevirir: assets/scenes/ride/

  python tools/pack_ride.py TREN_KLASÖRÜ ARAZİ_KLASÖRÜ [kiyi,bogaz,…]

train.webp, train_l.webp (yalnız lambaların ışığı), wheel.webp (altı teker karesi alt alta), depth.bin ve ground.bin (cephe haritası
gibi iki baytlı derinlik), light.bin (yerin aldığı ışık: ay + lambalar, kök(oran / 1.6)), g_<arazi>.webp + _n.webp (kabartı) + _m.webp (su),
ride.json (yerleşim, kutular, arazinin satır satır ortalama rengi)."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "scenes", "ride")
KART = 0.41                 # ışık çizimindeki gri kartın (0.14) gündüz görüntüdeki parlaklığı
LAMP = 1.15                 # lambaların yere vuran payı


def rd(p, mode="RGB"):
    return Image.open(p).convert(mode)


def light(src, w, h, d, g):
    """Yerin lambalardan aldığı ışık (dörtte bir boy). Trenin kapladığı yerde güvertenin, çatının, platformun ışığı: adamın ayağı
    oradadır; eşya ve duvar gölgeleri yayılır ki adam bir adımda kararmasın. Ay ışığı oyunda eklenir: her arazinin kendi gökyüzü var."""
    def ac(n):
        a = np.asarray(Image.open(os.path.join(src, n)))
        a = a.astype(np.float32) / (65535.0 if a.dtype == np.uint16 else 255.0)
        return np.stack([np.asarray(Image.fromarray(a[..., c]).resize((w, h), Image.BILINEAR)) for c in range(3)], -1)
    yer = ndi.gaussian_filter(ac("light.png"), (1.1, 1.1, 0))
    dec = lambda q: q[..., 0].astype(np.int32) * 256 + q[..., 1]
    m = (np.abs(dec(d) - dec(g)) > 60).astype(np.float32)
    m = np.asarray(Image.fromarray(m).resize((w, h), Image.BOX))
    t = ac("light_t.png"); mb = lambda s: ndi.gaussian_filter(m, s)[..., None]
    ust = ndi.gaussian_filter(t * m[..., None], (3.0, 3.0, 0)) / np.maximum(mb(3.0), 1e-3)
    ust = np.maximum(ust, ndi.gaussian_filter(t * m[..., None], (7.0, 7.0, 0)) / np.maximum(mb(7.0), 1e-3) * 0.8)
    k = np.clip(ndi.gaussian_filter(ndi.binary_fill_holes(m > 0.5).astype(np.float32), 0.8), 0, 1)[..., None]
    a = yer * (1 - k) + ust * k
    return np.round(np.sqrt(np.clip(a * LAMP / KART / 1.6, 0, 1)) * 255).astype(np.uint8)


def main():
    tr, gr = sys.argv[1], sys.argv[2]
    bios = sys.argv[3].split(",") if len(sys.argv) > 3 else []
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "ride.json")
    old = json.load(open(p)) if os.path.exists(p) else {}
    j = json.load(open(os.path.join(tr, "train.json")))
    t = rd(os.path.join(tr, "train.png"), "RGBA")
    s = t.width / 660.0                                     # kutu: -600..60, -230..70
    j["train"] = {"box": [-600, -230, 660, t.height / s], "scale": s}
    t.save(os.path.join(OUT, "train.webp"), quality=95, method=6)
    rd(os.path.join(tr, "train_l.png")).save(os.path.join(OUT, "train_l.webp"), quality=93, method=6)
    rd(os.path.join(tr, "train_s.png"), "L").save(os.path.join(OUT, "train_s.webp"), quality=90, method=6)
    wh = [rd(os.path.join(tr, "wheel%d.png" % k), "RGBA") for k in range(6)]
    w, h = wh[0].size
    a = Image.new("RGBA", (w, h * 6))
    for k, q in enumerate(wh):
        a.paste(q, (0, k * h))
    a.save(os.path.join(OUT, "wheel.webp"), quality=94, method=6)
    j["shadow"] = json.load(open(os.path.join(tr, "shadow.json")))
    j["wheel"] = {"box": [-600, -26, 620, h / (w / 620.0)], "n": 6}
    d = np.asarray(rd(os.path.join(tr, "depth.png"))); g = np.asarray(rd(os.path.join(tr, "ground.png")))
    for n, q in (("depth", d), ("ground", g)):
        Image.fromarray(q).save(os.path.join(OUT, n + ".bin"), "WEBP", lossless=True, exact=True, method=6)
    Image.fromarray(light(tr, d.shape[1] // 4, d.shape[0] // 4, d, g)).save(os.path.join(OUT, "light.bin"), "WEBP", lossless=True, method=6)
    j["biome"] = old.get("biome", {})
    for b in bios:
        im = rd(os.path.join(gr, "g_%s.png" % b))
        # ekran kartı sıkıştırması 4'ün katı boy ister: birkaç satır atılır; en tam 2560 birimdir, biraz esnetilir
        W, H = im.width // 4 * 4, im.height // 4 * 4
        k = im.width / 2560.0
        im.resize((W, im.height), Image.LANCZOS).crop((0, 0, W, H)).save(os.path.join(OUT, "g_%s.webp" % b), quality=95, method=6)
        n = rd(os.path.join(gr, "g_%s_n.png" % b)).resize((W // 8 * 4, im.height // 8 * 4), Image.LANCZOS)
        n.save(os.path.join(OUT, "g_%s_n.webp" % b), quality=92, method=6)
        m = rd(os.path.join(gr, "g_%s_m.png" % b), "L"); wet = np.asarray(m).mean() > 1.0
        if wet:
            m.resize((W // 4, im.height // 4), Image.BOX).save(os.path.join(OUT, "g_%s_m.webp" % b), quality=90, method=6)
        rows = np.asarray(im.resize((1, 64), Image.BOX), np.float32)[:, 0] / 255.0
        j["biome"][b] = {"h": H / k, "w": W, "water": bool(wet), "rows": [[round(float(v), 3) for v in r] for r in rows]}
    json.dump(j, open(p, "w"), ensure_ascii=False, indent=1)
    print("tamam", {q: os.path.getsize(os.path.join(OUT, q)) // 1024 for q in sorted(os.listdir(OUT))})


if __name__ == "__main__":
    main()
