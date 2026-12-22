"""Gar onarım kademelerini birleştirir: tam sokak bir kez (kademe 0), gar kesiti her kademede ayrı render edilir;
kesit sağ kenarında yumuşak geçişle tam görüntüye oturur. Derinlik görüntüleri geçişsiz, keskin birleşir.

  python tools/compose_front.py RENDER_DIR      (RENDER_DIR/s0, s1, s2, s3, isteğe bağlı s3n: tam gece)
"""
import os, shutil, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "scenes", "front")
SCALE, FEATHER = 1.8, 60.0


def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


base = {k: load(os.path.join(SRC, "s0", k + ".png")) for k in ("day", "night", "depth", "ground")}
for st in range(4):
    d = os.path.join(SRC, "s%d" % st)
    if not os.path.exists(os.path.join(d, "front.json")):
        print("yok", d); continue
    o = os.path.join(OUT, "s%d" % st)
    os.makedirs(o, exist_ok=True)
    shutil.copy(os.path.join(d, "front.json"), os.path.join(o, "front.json"))
    for k in base:
        img = base[k]
        full = os.path.join(SRC, "s%dn" % st, k + ".png")
        crop = os.path.join(d, k + ("_c0.png" if k in ("day", "night") else ".png"))
        if st and os.path.exists(full):
            img = load(full)
        elif st and os.path.exists(crop):
            c = load(crop)
            h, w = min(c.shape[0], img.shape[0]), c.shape[1]
            img = img.copy()
            if k in ("day", "night"):
                a = np.clip((w - np.arange(w)) / (FEATHER * SCALE), 0, 1)
                a = (a * a * (3 - 2 * a))[None, :, None]
                img[:h, :w] = np.round(c[:h] * a + img[:h, :w] * (1 - a)).astype(np.uint8)
            else:
                q = w - int(FEATHER * SCALE * 0.5)
                img[:h, :q] = c[:h, :q]
        elif st:
            print("eksik", crop); continue
        Image.fromarray(img).save(os.path.join(o, k + ".png"), optimize=True)
    print("kademe", st, base["day"].shape, flush=True)
