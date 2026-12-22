#!/usr/bin/env python3
"""İmzasız APK'yı yeniden paketler: karakter sayfalarının ASTC dokuları (Godot bunları sıkıştırmadan koyar) kayıpsız
deflate ile sıkışır. Görüntü ve ekran kartındaki bellek aynı kalır, dosya yaklaşık üçte bir küçülür. Yalnız arka planda
yüklenen karakter sayfalarına uygulanır; ana iş parçacığında açılan dokular olduğu gibi kalır.

  python3 tools/pack_apk.py girdi.apk çıktı.apk      (imzalamadan ÖNCE)
"""
import glob, os, re, sys, zipfile

src, dst = sys.argv[1], sys.argv[2]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
names = set()
for f in glob.glob(os.path.join(root, "assets/characters/*.png.import")):
    names.update(re.findall(r"res://(\.godot/imported/[^\"\s]+\.astc\.ctex)", open(f).read()))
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
