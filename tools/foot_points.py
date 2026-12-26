"""Karakter sayfalarındaki her karenin taban noktalarını ölçer ve sayfanın nokta tablosuna yazar (fl, fr: sol ve sağ taban;
bt: yere yatmış gövdenin ortası). Temas gölgesi (scripts/contact.gd) bunların altına düşer. Yeniden çalıştırılabilir.
Kullanım: python3 tools/foot_points.py [ad ...]"""
import base64, glob, json, os, sys
import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "characters")
NEW = ["fl", "fr", "bt"]
NONE = 32767


def olc(name):
    p = os.path.join(DIR, name + ".json")
    js = json.load(open(p, encoding="utf-8"))
    tab = np.frombuffer(base64.b64decode(js["tab"]), "<i2").reshape(-1, 6)
    names = js["pts"]
    pt = np.frombuffer(base64.b64decode(js["pt"]), "<i2").reshape(len(tab), len(names), 2)
    keep = [i for i, n in enumerate(names) if n not in NEW]
    old = pt[:, keep]
    code = np.array(Image.open(os.path.join(DIR, name + "_u.png")).convert("L")).astype(int)
    ss = float(js["ss"])
    out = np.full((len(tab), 3, 2), NONE, int)
    for i, (x, y, w, h, ox, oy) in enumerate(tab):
        c = code[y // 2:(y + h + 1) // 2, x // 2:(x + w + 1) // 2] - 1
        limb = np.where(c >= 0, c // 36, 99)
        at = np.where(c >= 0, (c % 36) / 35.0, 0)
        def oyun(px, py):
            return (px * 2 + 1 + ox * 0.25) / ss, (py * 2 + 1 + oy * 0.25) / ss
        for k, L in enumerate((3, 4)):
            yy, xx = np.nonzero((limb == L) & (at > 0.84))
            if len(yy) < 6:
                continue
            gx, gy = oyun(np.mean(xx), np.percentile(yy, 78))
            out[i, k] = round(gx * 16), round(gy * 16)
        yy, xx = np.nonzero(limb == 5)
        if len(yy) > 20:
            # gövde yatıksa: baştan bacağa yayılımı enine, ayaklarla arasında yükseklik yok
            gx, gy = oyun(np.mean(xx), np.percentile(yy, 70))
            ly, _ = np.nonzero((limb == 3) | (limb == 4))
            hh = np.nonzero(c >= 0)[0]
            boy = (hh.max() - hh.min()) * 2 / ss
            out[i, 2] = round(gx * 16), round(gy * 16)
            js.setdefault("_boy", []).append(boy)
        else:
            js.setdefault("_boy", []).append(-1)
    boy = np.array(js.pop("_boy"))
    # yatan kareler: ölme, savrulma ve sürünme kliplerinde, boyu o sayfanın ayakta boyunun yarısından alçak olanlar
    ay = np.percentile(boy[boy > 0], 80)
    for cn, q in js["clips"].items():
        yat = cn.startswith(("die", "blast", "crawl", "land", "down", "wound", "lie"))
        for f in range(q["f0"], q["f0"] + q["n"] * q["nd"]):
            if not yat or boy[f] > ay * 0.72:
                out[f, 2] = NONE
    # gövdenin iriliği: gölgenin boyu buna göre açılır (yürüyen ya da duran karelerin ortalama boyu)
    w = next((js["clips"][c] for c in ("walk", "idle", "aim", "aim_hi", "kneel") if c in js["clips"]), None)
    js["boy"] = round(float(np.median(boy[w["f0"]:w["f0"] + w["n"] * w["nd"]] if w else boy)), 1)
    js["pts"] = [names[i] for i in keep] + NEW
    allp = np.concatenate([old, np.clip(out, -32768, 32767).astype("<i2")], 1).astype("<i2")
    js["pt"] = base64.b64encode(allp.tobytes()).decode()
    json.dump(js, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    v = out[:, 0, 0] != NONE
    print("%-22s boy %5.1f kare %4d  taban %4d/%4d  yatan %3d  klipler %s" % (name, js["boy"], len(tab), v.sum(), (out[:, 1, 0] != NONE).sum(), (out[:, 2, 0] != NONE).sum(), ",".join(c for c in js["clips"] if c.startswith(("die", "blast", "crawl", "land", "down", "wound", "lie")))))


if __name__ == "__main__":
    ns = sys.argv[1:] or sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(DIR, "*.json")) if os.path.exists(f[:-5] + "_u.png"))
    for n in ns:
        olc(n)
