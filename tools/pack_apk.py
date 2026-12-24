#!/usr/bin/env python3
"""İmzasız APK'yı yeniden paketler: ASTC ve ETC2 dokuları (Godot bunları sıkıştırmadan koyar) kayıpsız deflate ile sıkışır.
Görüntü ve ekran kartındaki bellek aynı kalır, dosya yaklaşık üçte bir küçülür. Karakter sayfaları arka planda yüklenir;
harita, siper ve patlama dokuları sahne kurulurken bir kez açılır. `pip install deflate` varsa (libdeflate, 12. düzey)
yüzde iki kadar daha küçük çıkar; açılması aynı hızdadır.

  python3 tools/pack_apk.py girdi.apk çıktı.apk      (imzalamadan ÖNCE)
"""
import glob, os, re, sys, zipfile

try:
    import deflate

    class Best:      # zipfile'ın beklediği arayüz: veriyi topla, sonunda tek seferde sıkıştır
        def __init__(self): self.b = []
        def compress(self, d): self.b.append(bytes(d)); return b""
        def flush(self): return bytes(deflate.deflate_compress(b"".join(self.b), 12))
    _old = zipfile._get_compressor
    zipfile._get_compressor = lambda t, level=None: Best() if t == zipfile.ZIP_DEFLATED else _old(t, level)
except ImportError:
    print("deflate yok: zlib ile sıkıştırılıyor")

src, dst = sys.argv[1], sys.argv[2]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
names = set()
for f in glob.glob(os.path.join(root, "assets/**/*.png.import"), recursive=True) + glob.glob(os.path.join(root, "assets/**/*.webp.import"), recursive=True):
    names.update(re.findall(r"res://(\.godot/imported/[^\"\s]+\.(?:astc|etc2)\.ctex)", open(f).read()))
n = a = b = 0
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", allowZip64=False) as zo:
    for i in zi.infolist():
        o = zipfile.ZipInfo(i.filename, i.date_time); o.external_attr = i.external_attr; o.create_system = i.create_system
        o.compress_type = i.compress_type
        d = zi.read(i)
        if i.compress_type == 0 and i.filename.startswith("assets/") and i.filename[7:] in names:
            o.compress_type = zipfile.ZIP_DEFLATED; n += 1; a += len(d)
        zo.writestr(o, d, compresslevel=7)
        if o.compress_type != i.compress_type:
            b += zo.getinfo(i.filename).compress_size
with zipfile.ZipFile(src) as x, zipfile.ZipFile(dst) as y:      # denetim: her dosyanın içeriği aynı
    assert [(i.filename, i.CRC, i.file_size) for i in x.infolist()] == [(i.filename, i.CRC, i.file_size) for i in y.infolist()]
print("%d doku %.1f -> %.1f MB; APK %.1f -> %.1f MB" % (n, a / 1048576, b / 1048576, os.path.getsize(src) / 1048576, os.path.getsize(dst) / 1048576))
