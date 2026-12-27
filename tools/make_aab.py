#!/usr/bin/env python3
"""Paketlenmiş APK'dan Google Play'in istediği AAB'yi kurar (Android SDK gerekmez).
Oyun dosyaları (assets/) Godot'un kendi AAB düzenindeki gibi "assetPackInstallTime" varlık paketine girer: uygulamayla birlikte
kurulur, taban modül küçük kalır (Play sınırı: taban 200 MB, varlık paketi 1,5 GB).

  python3 tools/make_aab.py --bundletool bundletool.jar --key yukleme.p12 --pass-file parola.txt girdi.apk çıktı.aab

aapt2, bundletool'un içinden çıkar (resmî sürüm: github.com/google/bundletool/releases). Anahtar ve parola depoya GİRMEZ.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, zipfile

PACK = "assetPackInstallTime"
# APK'da sıkıştırılmadan duran türler AAB'den kurulan pakette de öyle kalsın (hızlı okunur)
RAW = ["assets/**.scn", "assets/**.fontdata", "assets/**.sparsepck", "assets/_cl_", "**.arsc"]
a = argparse.ArgumentParser()
a.add_argument("src"); a.add_argument("dst"); a.add_argument("--bundletool", required=True); a.add_argument("--key"); a.add_argument("--pass-file"); a.add_argument("--alias", default="yukleme")
a = a.parse_args()
T = tempfile.mkdtemp(prefix="aab")


def run(*c, **k):
    r = subprocess.run(c, capture_output=True, text=True, **k)
    if r.returncode:
        sys.exit("HATA %s\n%s\n%s" % (os.path.basename(c[0]), r.stdout[-3000:], r.stderr[-3000:]))
    return r.stdout


def copy(zi, zo, names):      # (ad, yeni ad): AAB'nin içi hep deflate; Play indirme boyutunu buradan hesaplar
    for n, m in names:
        zo.writestr(zipfile.ZipInfo(m, (2020, 1, 1, 0, 0, 0)), zi.read(n), zipfile.ZIP_DEFLATED, 9 if not n.endswith(".ctex") else 6)


with zipfile.ZipFile(a.bundletool) as z:
    z.extract("linux/aapt2", T)
aapt = os.path.join(T, "linux/aapt2"); os.chmod(aapt, 0o755)
src = zipfile.ZipFile(a.src)
names = [n for n in src.namelist() if not n.endswith("/")]
small = os.path.join(T, "small.apk"); proto = os.path.join(T, "proto.apk")
with zipfile.ZipFile(small, "w", zipfile.ZIP_DEFLATED) as z:      # yalnız kod ve kaynaklar
    for n in names:
        if n == "AndroidManifest.xml" or n == "resources.arsc" or n.startswith("res/"):
            z.writestr(n, src.read(n))
    t = "res/mipmap-anydpi-v26/themed_icon.xml"      # Godot tek renkli simge yoksa bu dosyayı koymaz ama kaynak tablosunda bırakır; bundletool eksik dosyayı reddeder
    if t not in names and "res/mipmap-anydpi-v26/icon.xml" in names:
        z.writestr(t, src.read("res/mipmap-anydpi-v26/icon.xml"))
run(aapt, "convert", "--output-format", "proto", "-o", proto, small)
base = os.path.join(T, "base.zip")
with zipfile.ZipFile(proto) as p, zipfile.ZipFile(base, "w", zipfile.ZIP_DEFLATED) as z:
    copy(p, z, [(n, "manifest/AndroidManifest.xml" if n == "AndroidManifest.xml" else n) for n in p.namelist() if not n.endswith("/")])
    copy(src, z, [(n, "dex/" + n) for n in names if n.endswith(".dex") and "/" not in n] + [(n, n) for n in names if n.startswith("lib/")]
         + [(n, "root/" + n) for n in names if n.startswith("kotlin/")] )
pkg = [l.split("'")[1] for l in run(aapt, "dump", "badging", a.src).split("\n") if l.startswith("package:")][0]
m = os.path.join(T, "AndroidManifest.xml")
open(m, "w").write("""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" xmlns:dist="http://schemas.android.com/apk/distribution" package="%s" split="%s">
<dist:module dist:type="asset-pack"><dist:fusing dist:include="true"/><dist:delivery><dist:install-time/></dist:delivery></dist:module>
</manifest>
""" % (pkg, PACK))
pm = os.path.join(T, "pack.apk")
run(aapt, "link", "--proto-format", "--manifest", m, "-o", pm)
pack = os.path.join(T, PACK + ".zip")
with zipfile.ZipFile(pm) as p, zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as z:
    copy(p, z, [("AndroidManifest.xml", "manifest/AndroidManifest.xml")])
    copy(src, z, [(n, n) for n in names if n.startswith("assets/") and not n.startswith("assets/dexopt/")])
cfg = os.path.join(T, "cfg.json")
json.dump({"compression": {"uncompressedGlob": RAW},
           "optimizations": {"uncompressNativeLibraries": {"enabled": True, "alignment": "PAGE_ALIGNMENT_16K"},
                             "splitsConfig": {"splitDimension": [{"value": "LANGUAGE", "negate": True}]}}}, open(cfg, "w"))
if os.path.exists(a.dst):
    os.remove(a.dst)
java = ["java", "-Xmx3g", "-jar", a.bundletool]
meta = []      # açılışı hızlandıran derleme profili
for n in names:
    if n.startswith("assets/dexopt/"):
        f = os.path.join(T, os.path.basename(n)); open(f, "wb").write(src.read(n))
        meta.append("--metadata-file=com.android.tools.build.profiles/%s:%s" % (os.path.basename(n), f))
run(*java, "build-bundle", "--modules=%s,%s" % (base, pack), "--config=" + cfg, "--output=" + a.dst, *meta)
if a.key:
    run("jarsigner", "-sigalg", "SHA256withRSA", "-digestalg", "SHA-256", "-storetype", "PKCS12", "-keystore", a.key, "-storepass:file", a.pass_file, a.dst, a.alias)
    assert "jar verified" in run("jarsigner", "-verify", a.dst)
run(*java, "validate", "--bundle=" + a.dst)
with zipfile.ZipFile(a.dst) as z:      # denetim: bütün dosyalar aynen içeride
    have = {i.filename: (i.CRC, i.file_size) for i in z.infolist()}
    for i in src.infolist():
        n = i.filename
        t = PACK + "/" + n if n.startswith("assets/") else "base/" + n if n.startswith("lib/") else "base/dex/" + n if n.endswith(".dex") else None
        if t and not n.startswith("assets/dexopt/"):
            assert have.get(t) == (i.CRC, i.file_size), n
print("%s  %.1f MB, %d dosya, imza: %s" % (os.path.basename(a.dst), os.path.getsize(a.dst) / 1048576, len(have), "var" if a.key else "yok"))
shutil.rmtree(T)
