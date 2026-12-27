#!/usr/bin/env python3
"""Android dokularını (ASTC 4x4) yeniden kodlar: ekran kartındaki boyut ve biçim aynı kalır, ama komşu bloklar birbirine
benzetildiği için APK'daki sıkışık hali belirgin küçülür. Her blok özgün görüntüyle karşılaştırılır; kenarı ya da rengi
bozulan blok kayıpsız arama sonucuna geri döner, yani gözle görülür kayıp olmaz.

  ASTCENC=/yol/astcenc-avx2 GODOT=/yol/godot python3 tools/astc_rdo.py [ad parçası ...]
      (doku içe aktarımından SONRA, APK dışa aktarımından ÖNCE; numpy, pillow ister)

astcenc 6: github.com/ARM-software/astc-encoder, `cmake -DASTCENC_ISA_AVX2=ON -DASTCENC_RDO=ON`.
Sonuçlar build/astc/ altında saklanır; kaynağı değişmeyen doku ikinci kez kodlanmaz."""
import concurrent.futures as cf, glob, hashlib, os, re, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ENC, GODOT = os.environ.get("ASTCENC", "astcenc-avx2"), os.environ.get("GODOT", "godot")
CACHE = os.path.join(ROOT, "build", "astc")
VER = "3"
ASTC4 = 35      # Image.FORMAT_ASTC_4x4


def rule(f):
    """(sıkıştırma gücü, saydamlıkla ağırlıklı mı)"""
    if "/characters/" in f:
        return (0, False) if f.endswith("_a.png") else (40, True)
    if "/scenes/ride/" in f:
        return (40, f.endswith(("raiders.webp", "wheel.webp", "train.webp")))      # yol: hep akar
    if "/scenes/" in f:
        return (20, False)      # harita: bütün ekranı kaplar
    if "/fx/" in f and "truck" not in f:
        return (15, False)      # önçarpılmış alfa: renk saydamlıkla zaten azalır
    return (40, True)


def astc(png, out, w, h, args):
    subprocess.run([ENC, "-cl", png, out, "4x4", "-medium", "-j", "1"] + args, stdout=subprocess.DEVNULL, check=True)
    b = open(out, "rb").read()[16:]
    subprocess.run([ENC, "-dl", out, out + ".png", "-j", "1"], stdout=subprocess.DEVNULL, check=True)
    return np.frombuffer(b, np.uint8).reshape(-1, 16), np.asarray(Image.open(out + ".png").convert("RGBA")).astype(np.int32)


def blocks(e, f):
    H, W = e.shape
    return f(np.pad(e, ((0, -H % 4), (0, -W % 4))).reshape((H + 3) // 4, 4, -1, 4), axis=(1, 3)).reshape(-1)


def level(px, d, lam, weighted):
    """Tek boyut kademesini kodlar; (bloklar, geri dönen blok oranı, gövdedeki renk hatası)"""
    h, w = px.shape[:2]
    p = os.path.join(d, "s.png"); Image.fromarray(px).save(p, compress_level=1)
    a = ["-a", "1"] if weighted else []
    r, dr = astc(p, os.path.join(d, "r.astc"), w, h, a)
    s = px.astype(np.int32); wt = s[..., 3] / 255.0 if weighted else np.ones((h, w))
    ce = lambda x: ((x[..., :3] - s[..., :3]) ** 2).mean(2) * wt
    if lam == 0:
        return r, 0.0, ce(dr).mean() / max(wt.mean(), 1e-6)
    x, dx = astc(p, os.path.join(d, "x.astc"), w, h, a + ["-rdo-lambda", str(lam)])
    ea, er = blocks(np.abs(dx - s)[..., 3], np.max), blocks(np.abs(dr - s)[..., 3], np.max)
    cx, cr = blocks(ce(dx), np.mean), blocks(ce(dr), np.mean)
    bad = ((ea > 10) & (ea > er + 4)) | ((cx > cr * 2.5 + 6) & (cx > 30))
    y = np.where(bad[:, None], r, x)
    return y, bad.mean(), (np.where(bad, cr, cx)).mean() / max(wt.mean(), 1e-6)


def one(job):
    src, ctex, raw = job
    lam, weighted = rule(src)
    head = open(ctex, "rb").read()
    assert head[:4] == b"GST2" and struct.unpack("<I", head[4:8])[0] == 1
    b = open(raw, "rb").read(); W, H, n = struct.unpack("<3I", b[:12])
    out, back, err, at = [], [], [], 12
    with tempfile.TemporaryDirectory() as d:
        for i in range(n):
            w, h = max(1, W >> i), max(1, H >> i)
            px = np.frombuffer(b, np.uint8, w * h * 4, at).reshape(h, w, 4); at += w * h * 4
            y, k, e = level(px, d, lam, weighted)
            out.append(y.tobytes()); back.append(k); err.append(e)
    data = b"".join(out)
    assert at == len(b) and len(data) == len(head) - 52, (src, len(data), len(head) - 52)
    os.remove(raw)
    return src, ctex, head[:52] + data, back[0], 10 * np.log10(65025 / max(err[0], 1e-9))


def main():
    os.chdir(ROOT); os.makedirs(CACHE, exist_ok=True)
    pick = sys.argv[1:]
    jobs = []
    for im in sorted(glob.glob("assets/**/*.import", recursive=True)):
        src = im[:-7]
        if pick and not any(p in src for p in pick):
            continue
        t = open(im).read()
        m = re.search(r'^path\.astc="res://(.*?)"', t, re.M)
        if not m or "high_quality=true" not in t:
            continue
        if struct.unpack("<I", open(m[1], "rb").read(52)[48:])[0] != ASTC4:      # tek kanallı maskeler 8x8 blokla içe aktarılır: zaten küçük
            continue
        if "mipmaps/generate=true" in t and any(v % 4 for v in Image.open(src).size):      # Godot küçük kademeleri dörde tamamlanmış boydan türetir: olduğu gibi kalsın
            continue
        key = hashlib.md5((VER + str(rule(src)) + t.split("[params]")[1]).encode() + open(src, "rb").read()).hexdigest()
        jobs.append((src, m[1], os.path.join(CACHE, os.path.basename(src) + "-" + key + ".ctex")))
    todo = [j for j in jobs if not os.path.exists(j[2])]
    print("%d doku, %d tanesi kodlanacak" % (len(jobs), len(todo)), flush=True)
    a = b = 0
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as ex:
        for k in range(0, len(todo), 12):      # ham görüntüler diskte birikmesin
            part = todo[k:k + 12]
            env = dict(os.environ, RAW_DIR=CACHE, RAW_LIST=";".join(j[0] for j in part))
            subprocess.run([GODOT, "--headless", "--path", ROOT, "-s", "res://tools/raw_dump.gd"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            for (src, ctex, data, back, q), j in zip(ex.map(one, [(j[0], j[1], os.path.join(CACHE, j[0].replace("/", "__") + ".raw")) for j in part]), part):
                open(j[2] + ".tmp", "wb").write(data); os.replace(j[2] + ".tmp", j[2])
                print("%-44s renk %.1f dB, geri dönen blok %.1f%%" % (src[7:], q, back * 100), flush=True)
    for src, ctex, c in jobs:      # içe aktarılmış dosyanın yerine koy, denetim özetini yenile
        d = open(c, "rb").read()
        if open(ctex, "rb").read() == d:
            continue
        open(ctex, "wb").write(d)
        dest = re.findall(r'"res://(.*?)"', re.search(r"^dest_files=\[(.*?)\]", open(src + ".import").read(), re.M)[1])
        md = re.sub(r"\.(bptc|astc|s3tc|etc2)\.ctex$", ".md5", ctex); h = hashlib.md5()
        for f in dest:
            h.update(open(f, "rb").read())
        s = open(md).read(); open(md, "w").write(re.sub(r'dest_md5="\w+"', 'dest_md5="%s"' % h.hexdigest(), s))
    print("tamam", flush=True)


main()
