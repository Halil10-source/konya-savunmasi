"""build_front.py --crop ile yeniden çizilen kesitleri haritanın kaynak görüntülerine işler.

Tek kesitte depth.png ve ground.png kesitin kadrajıyla çıkar; hepsi yerine oturtulur. Renkte kenar 8 pikselde yumuşar.
Ardından tools/compose_places.py çalıştırılır.

  python tools/patch_front.py KESIT_DIZINI rails      (src_art/front/rails)
"""
import json, os, sys
import numpy as np
from PIL import Image

SRC, NAME = sys.argv[1:3]
FR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src_art", "front", NAME)
SX0, SY0, SCALE, FEATHER = -480, -400, 1.8, 8.0
load = lambda p: np.array(Image.open(p).convert("RGB"))
crops = json.load(open(os.path.join(SRC, "crops.json")))
for q in ("day", "night", "depth", "ground"):
    p = os.path.join(FR, q + ".png")
    full = load(p)
    for k, c in enumerate(crops):
        f = os.path.join(SRC, "%s_c%d.png" % (q, k)) if q in ("day", "night") else os.path.join(SRC, q + ".png")
        if q in ("depth", "ground") and len(crops) > 1:      # çok kesitte derinlik tam kadrajdır
            full = load(f); break
        a = load(f)
        x, y = int(round((c[0] - SX0) * SCALE)), int(round((c[1] - SY0) * SCALE))
        h, w = a.shape[:2]
        if q in ("day", "night"):
            yy, xx = np.mgrid[0:h, 0:w]
            m = np.clip((np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) + 0.5) / FEATHER, 0, 1)[..., None]
            old = full[y:y + h, x:x + w].astype(np.float32)
            print(NAME, q, "kenar farkı %.2f" % np.abs(old - a)[(m[..., 0] < 1)].mean())
            full[y:y + h, x:x + w] = np.round(old * (1 - m) + a * m).astype(np.uint8)
        else:
            full[y:y + h, x:x + w] = a
    Image.fromarray(full).save(p, optimize=True)
