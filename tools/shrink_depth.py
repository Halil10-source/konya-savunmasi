#!/usr/bin/env python3
"""Üs derinlik resimlerini (assets/scenes/back/{base,tNN}_d.png) kayıpsız WebP'ye çevirir; dosya yarıya iner.
Derinlik 16 bittir (R*256+G, 6000 piksellik aralık); son iki biti atılır: adım 0,37 piksel, yani 1 cm (sınama payı 12 piksel).
Sırayla: build_back.py, assemble_back.py, sonra bu.   python3 tools/shrink_depth.py"""
import glob, os, sys
import numpy as np
from PIL import Image

Q = 4
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets/scenes", sys.argv[1] if len(sys.argv) > 1 else "back")
a0 = b0 = 0
for f in sorted(glob.glob(root + "/base_d.png") + glob.glob(root + "/t[0-9][0-9]_d.png")):
    a = np.array(Image.open(f).convert("RGB")); v = a[..., 0].astype(int) * 256 + a[..., 1]
    w = np.where(v == 0, 0, np.minimum((v + Q // 2) // Q * Q, 65535))
    a[..., 0] = w // 256; a[..., 1] = w % 256
    o = f[:-4] + ".webp"; Image.fromarray(a).save(o, "WEBP", lossless=True, quality=100, method=6, exact=True)
    assert (np.asarray(Image.open(o).convert("RGB")) == a).all() and abs(w - v).max() <= Q // 2 + 1
    a0 += os.path.getsize(f); b0 += os.path.getsize(o); os.remove(f)
    if os.path.exists(f + ".import"):
        os.remove(f + ".import")
print("%.1f -> %.1f MB" % (a0 / 1e6, b0 / 1e6))
