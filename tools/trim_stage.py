#!/usr/bin/env python3
"""Onarım kademelerinin haritası yalnız sol tarafta (gar / rampa) değişir; sağ yarı s0 ile aynıdır. Bu araç s1.. klasörlerinde
yalnız değişen sol kısmı bırakır: oyun (scripts/front_maps.gd) sağını s0'dan tamamlar. Görüntü aynı kalır, dosya küçülür.

  python3 tools/trim_stage.py KLASÖR L1 [L2 L3]      # ör. assets/scenes/front 1152 1152 1536

L: soldan kaç piksel saklanacağı (128'in katı: ekran kartı blokları her küçültme kademesinde tam bölünsün). pack_front.py,
pack_city.py ile snow_map/wet_map bittikten SONRA çalışır; ışık haritası (light.bin) küçük olduğu için bütün kalır."""
import json, os, sys
import numpy as np
from PIL import Image


def main(d, cuts):
    for k, L in enumerate(cuts, 1):
        assert L % 128 == 0
        p = os.path.join(d, "s%d" % k); j = json.load(open(os.path.join(p, "front.json")))
        if j.get("trim"):
            print(p, "zaten kırpılmış"); continue
        W = Image.open(os.path.join(d, "s0", "day.webp")).size[0]; a = b = 0
        for q in ("day.webp", "night.webp", "depth.bin", "ground.bin", "snow.bin", "wet.bin"):
            f = os.path.join(p, q); im = Image.open(f); im.load(); a += os.path.getsize(f)
            l = L * im.size[0] // W; full = np.asarray(im); base = np.asarray(Image.open(os.path.join(d, "s0", q)).convert(im.mode))
            err = np.abs(full[:, l:].astype(int) - base[:, l:].astype(int)); print("  %s s%d sağ taraf farkı ort %.2f" % (q, k, err.mean()))
            c = im.crop((0, 0, l, im.size[1]))
            if q.endswith(".webp"):
                c.save(f, "WEBP", quality=98, method=6)
            else:
                c.save(f, "WEBP", lossless=True, quality=100, method=6, exact=True)
            b += os.path.getsize(f)
        j["trim"] = L; json.dump(j, open(os.path.join(p, "front.json"), "w"), ensure_ascii=False, indent=1)
        print("%s: %.1f -> %.1f MB" % (p, a / 1e6, b / 1e6), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2:]])
