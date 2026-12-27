"""Haydarpaşa'dan sonraki şehirlerin haritaları: build_front.py --city çizimini oyunun okuduğu dosyalara çevirir. Bu haritalar tek
parça çizilir (kesit birleştirme yok); ardından kar ve yağmur haritaları çıkar.

  python tools/pack_city.py ŞEHİR ÇİZİM0 [ÇİZİM1 …]      # çizim klasörleri kademe sırasıyla

Çıktı: assets/scenes/<şehir>/s0, s1 …
"""
import json, os, sys
import numpy as np
import compose_front as CF
import pack_front as PF
import snow_map, wet_map

# ateş varilinin avluya vuran ışığı: ekran yeri (u, v), yarıçap, güç
DRUM = {"eskisehir": (-95, -23, 150, 0.2)}


def main():
    city, srcs = sys.argv[1], sys.argv[2:]
    for st, src in enumerate(srcs):
        d = os.path.join(PF.ROOT, "assets", "scenes", city, "s%d" % st)
        os.makedirs(d, exist_ok=True)
        j = json.load(open(os.path.join(src, "front.json")))
        im = PF.dirt({q: PF.load(os.path.join(src, q + ".png")) for q, _ in PF.MAPS})
        im["night"] = CF.lantern(im["night"], im["day"], *DRUM[city])
        for q, lossy in PF.MAPS:
            PF.webp(im[q][:PF.ROWS], os.path.join(d, q + (".webp" if lossy else ".bin")), lossy)
        PF.webp(PF.light(st, im, j, src, DRUM[city]), os.path.join(d, "light.bin"), False)
        j["iso"]["height"] = PF.ROWS / PF.SCALE
        json.dump(j, open(os.path.join(d, "front.json"), "w"), ensure_ascii=False, indent=1)
        snow_map.one(d); wet_map.one(d)


if __name__ == "__main__":
    main()
