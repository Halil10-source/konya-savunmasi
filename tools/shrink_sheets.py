#!/usr/bin/env python3
"""Var olan karakter sayfalarının uzuv kodu (_u) ve akış (_f) dosyalarına pack_sheets.py'deki inceltmeyi uygular (yinelenebilir)."""
import glob, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from pack_sheets import kaba_u, kaba_f


def one(f):
    a = np.asarray(Image.open(f)); b = (kaba_u if f.endswith("_u.png") else kaba_f)(a)
    if (a != b).any():
        Image.fromarray(b).save(f, compress_level=6)
        return 1
    return 0


if __name__ == "__main__":
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/characters/")
    with ProcessPoolExecutor(3) as e:
        print(sum(e.map(one, sorted(glob.glob(d + "*_u.png") + glob.glob(d + "*_f.png")))), "sayfa inceltildi")
