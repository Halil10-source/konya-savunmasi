#!/usr/bin/env python3
"""Ham karakter karelerini (tools/blender/build_humans.py --sheets çıktısı) sıkı atlaslara paketler.

  python3 tools/pack_sheets.py HAM_KLASÖR assets/characters [sayfa ...]

Sayfa başına dört doku ve bir tablo:
  <ad>.png     renk + alfa; ayak dibindeki temas gölgesi alfaya siyah olarak gömülü
  <ad>_a.png   yarı çözünürlük: R,G kamera uzayı normali, B kolun/başın arkasındaki gövdenin parlaklığı
  <ad>_u.png   yarı çözünürlük, tek kanal: uzuv kodu (sheets.py)
  <ad>_f.png   çeyrek çözünürlük: R,G bir sonraki kareye kayma (128 = 0, FLOW_K piksel/birim), ara kare üretimi için
  <ad>.json    klipler ve kare tablosu (base64 int16)
characters.json'a sayfanın kısa kaydı (v=2) yazılır. Dikdörtgenler 4'ün katına oturur ki alt çözünürlükler çakışsın.
"""
import base64, glob, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

FLOW_K = 0.25        # bir birim = 0.25 kare pikseli


def kaba_u(a):
    """Uzuv kodunun uzuv boyunca yeri (0..35) ikişer adımla: kesik yeri en çok 1/35 kayar, dosya dörtte bir küçülür."""
    c = a.astype(int) - 1; l = c // 36; t = c - l * 36
    return np.where(a == 0, 0, l * 36 + np.minimum((t + 1) // 2 * 2, 35) + 1).astype(np.uint8)


def kaba_f(a):
    """Akış yarım piksellik adımlarla (oyun arasını süzgeçle doldurur)."""
    return np.clip(128 + np.round((a.astype(int) - 128) / 2.0) * 2, 0, 255).astype(np.uint8)
PTS_CREW = ["mz", "lz"]
PTS_Z = ["neck", "head", "chest", "waist", "al", "ar", "ll", "lr"]
PT_NAMES = ["neck", "head", "chest", "waist", "al", "ar", "ll", "lr", "mz", "lz"]
PTS_FX = ["fx1", "fx2", "fx3"]        # devlerin donanımındaki noktalar (tools/blender/giants.py)
AX, AY = 0.5, 0.78


def dilate_rgb(rgb, a, r=4):
    """Saydam komşulara kenar rengini yay (doğrusal süzgeçte koyu/açık saçak olmasın)."""
    m = a > 96
    if not m.any():
        return rgb
    d, idx = ndi.distance_transform_edt(~m, return_indices=True)
    out = rgb.copy()
    k = (~m) & (d <= r)
    out[k] = rgb[idx[0][k], idx[1][k]]
    out[(~m) & (d > r)] = 0
    return out


def pack(sizes, W):
    """Ufuk çizgisi paketleyici: [(w, h)] -> konumlar, yükseklik."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    sky = np.zeros(W // 4, np.int32)
    pos = [None] * len(sizes)
    for i in order:
        w, h = sizes[i][0] // 4, sizes[i][1]
        v = np.lib.stride_tricks.sliding_window_view(sky, w).max(1)
        x = int(np.argmin(v)); y = int(v[x])
        pos[i] = (x * 4, y); sky[x:x + w] = y + h
    return pos, int(sky.max())


ALAN_HEDEF = 12.0e6   # sığmayan (dev) gövdeler bu alana inecek kadar küçültülür


def kucult(d, C2):
    """Ham klibi C2 kare boyuna indir: renk alfa çarpımlı, uzuv kodu en yakın piksel, akış değeri oranla küçülür. Nokta ölçüleri oyun pikselidir, değişmez."""
    C = int(d["C"]); k = C2 / C
    o = {q: d[q] for q in d.files}

    def rs(im, n, f):
        return np.asarray(Image.fromarray(im).resize((n, n), f))
    pre = d["color"].astype(np.float32); al = pre[..., 3:4] / 255
    pm = np.concatenate([pre[..., :3] * al, pre[..., 3:4]], -1)
    col = np.stack([np.stack([rs(pm[i, ..., c], C2, Image.LANCZOS) for c in range(4)], -1) for i in range(len(pm))])
    a2 = np.clip(col[..., 3:4], 0, 255)
    o["color"] = np.dstack([np.clip(col[..., :3] / np.maximum(a2 / 255, 1e-3), 0, 255).reshape(-1, C2, 3), a2.reshape(-1, C2, 1)]).reshape(-1, C2, C2, 4).round().astype(np.uint8)
    ix = np.minimum(((np.arange(C2) + 0.5) / k).astype(int), C - 1)
    o["aux"] = d["aux"][:, ix][:, :, ix]
    if "behind" in d:
        o["behind"] = d["behind"][:, ix][:, :, ix]
    if "flow" in d:
        n = C2 // 2; ih = np.minimum(((np.arange(n) + 0.5) / k).astype(int), C // 2 - 1)
        F = d["flow"][:, ih][:, :, ih].astype(np.float32); F[..., :2] *= k; o["flow"] = F
    o["C"] = C2; o["ss"] = float(d["ss"]) * k
    return o


def sade(ia):
    """Yardımcı dokunun gürültüsünü alır: normal 6'lık, gövde parlaklığı 8'lik basamaklarla (en çok 1.3 derece, gözle
    görülmez). Uzuv koduna dokunulmaz. Kayıpsız dosya üçte bir küçülür."""
    o = ia.copy()
    o[..., :2] = np.clip((np.round((ia[..., :2].astype(np.int16) - 128) / 6.0) * 6 + 128), 0, 255).astype(np.uint8)
    if (ia[..., 3] < 250).mean() > 0.05 and (ia[..., 3] > 1).any():
        o[..., 3] = np.maximum(ia[..., 3] // 8 * 8, 1)
    return o


def temiz(nx, ny, back, code):
    """Yardımcı dokunun oyunda okunmayan yerlerini sabitler; 4x4'lük sıkıştırma blokları yalnız gerekeni taşır (dosya
    yarıya iner, gövdedeki normaller netleşir). Normal: gövdesi olmayan blok düz. Arkadaki gövde: yalnız kol ve başta
    (kod < 109) ve sökülebilen donanımda (218..252, devlerin hoparlörleri) okunur, bloğun geri kalanı onların ortalamasını alır."""
    H, W = code.shape; h, w = (H + 3) // 4, (W + 3) // 4
    bl = lambda x: np.pad(x.astype(np.int64), ((0, h * 4 - H), (0, w * 4 - W))).reshape(h, 4, w, 4).sum((1, 3))
    up = lambda x: np.repeat(np.repeat(x, 4, 0), 4, 1)[:H, :W]
    body = code > 0; arm = body & ((code < 109) | ((code >= 218) & (code <= 252)))
    on = up(bl(body) > 0); na = bl(arm)
    fill = np.where(na > 0, bl(np.where(arm, back, 0)) // np.maximum(na, 1), 255).astype(np.uint8)
    return np.dstack([np.where(on, nx, 128), np.where(on, ny, 128), np.where(arm, back, up(fill))]).astype(np.uint8)


def sheet(name, files, out, K=0.0):
    """K: 0 değilse bütün klipler bu oranda küçültülür (kare boyu klipten klibe değişebilir)."""
    crew = None
    frames = []      # (klip, kare verisi)
    clips = {}
    f0 = 0
    order = sorted(files, key=lambda f: f)
    pts_all = []
    ss = None
    for f in order:
        cn = os.path.basename(f)[:-4].split("__", 1)[1]
        d = np.load(f)
        if K:
            d = kucult(d, int(round(int(d["C"]) * K / 8)) * 8)
        n, nd, C = int(d["n"]), int(d["nd"]), int(d["C"])
        dirs = d["dirs"]
        clips[cn] = {"f0": f0, "n": n, "nd": nd, "a0": float(dirs[0]), "da": float(dirs[1] - dirs[0]) if nd > 1 else 0.0, "loop": bool(d["loop"])}
        clips[cn].update(json.loads(str(d["extra"])))
        col, aux, ao = d["color"], d["aux"], d["ao"]
        beh = d["behind"] if "behind" in d else None
        flow = d["flow"] if "flow" in d else None
        crew = beh is None if crew is None else crew
        ax, ay = AX * C, AY * C
        for i in range(n * nd):
            a = col[i, ..., 3].astype(np.float32) / 255
            s = np.asarray(Image.fromarray(ao[i]).resize((C, C), Image.BICUBIC), np.float32) / 255
            s = np.clip((s - 0.14) * 1.1, 0, 0.72)
            fa = a + (1 - a) * s
            m = fa > 0.03
            if not m.any():
                m[int(ay), int(ax)] = True
            ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]
            x0, x1, y0, y1 = max(0, xs[0] - 1), min(C, xs[-1] + 2), max(0, ys[0] - 1), min(C, ys[-1] + 2)
            x0 -= x0 % 4; y0 -= y0 % 4
            w = (x1 - x0 + 3) // 4 * 4; h = (y1 - y0 + 3) // 4 * 4
            x0 = min(x0, C - w); y0 = min(y0, C - h)
            rgb = col[i, y0:y0 + h, x0:x0 + w, :3]
            aa = a[y0:y0 + h, x0:x0 + w]
            rgb = dilate_rgb(rgb, (aa * 255), 5).astype(np.float32)
            ff = fa[y0:y0 + h, x0:x0 + w]
            rgb = rgb * np.where(ff > 0.004, np.where(aa > 0.5, 1.0, aa / np.maximum(ff, 1e-3)), 1.0)[..., None]
            c4 = np.dstack([np.clip(rgb, 0, 255), ff * 255]).round().astype(np.uint8)
            # yardımcı doku: 2x2'den ortası; maske dışına en yakın değer yayılır
            A = aux[i, y0:y0 + h, x0:x0 + w]
            msk = A[..., 3] > 0
            far = np.zeros(msk.shape, bool)
            if msk.any():
                dst, idx = ndi.distance_transform_edt(~msk, return_indices=True)
                A = A[idx[0], idx[1]]; far = dst > 2.0
            nn = A[..., :2].reshape(h // 2, 2, w // 2, 2, 2).astype(np.float32).mean((1, 3))
            lc = np.where(far[::2, ::2], 0, A[::2, ::2, 2])
            bb = np.maximum(beh[i, y0:y0 + h:2, x0:x0 + w:2], 1) if beh is not None else np.full(lc.shape, 255, np.uint8)
            a4 = np.dstack([nn, lc, bb]).round().astype(np.uint8)
            fl = np.full((h // 4, w // 4, 3), 128, np.uint8)
            if flow is not None:
                F = flow[i, y0 // 2:(y0 + h) // 2, x0 // 2:(x0 + w) // 2].astype(np.float32)
                fm = F[..., 2] > 0.5
                if fm.any():
                    idx = ndi.distance_transform_edt(~fm, return_indices=True, return_distances=False)
                    G = F[idx[0], idx[1]][..., :2]
                    G = G.reshape(h // 4, 2, w // 4, 2, 2).mean((1, 3))
                    fl[..., :2] = np.clip(128 + G / FLOW_K, 1, 255).round()
            frames.append((c4, a4, fl, x0 - ax, y0 - ay))
        pts_all.append(d["pt"])
        f0 += n * nd
        if ss is None or C < C0:
            ss = float(d["ss"]); C0 = C
    sizes = [(c.shape[1] + 4, c.shape[0] + 4) for c, *_ in frames]
    area = sum(w * h for w, h in sizes)
    best = None
    for W in range(512, 4097, 64):
        if W * 4096 < area:
            continue
        if W * W * 1.9 < area:
            continue
        pos, H = pack(sizes, W)
        if H <= 4096 and (best is None or W * H < best[0]):
            best = (W * H, W, H, pos)
        if W * W > area * 1.7 and best:
            break
    if best is None:
        C2 = int(C0 * (ALAN_HEDEF / area) ** 0.5) // 8 * 8
        print("%s 4096'ya sığmıyor: kare %d -> %d" % (name, C0, C2), flush=True)
        return sheet(name, files, out, C2 / C0)
    _, W, H, pos = best
    H = (H + 7) // 8 * 8
    im = np.zeros((H, W, 4), np.uint8); ia = np.zeros((H // 2, W // 2, 4), np.uint8); fi = np.full((H // 4, W // 4, 3), 128, np.uint8)
    ia[..., :2] = 128; ia[..., 3] = 1
    tab = np.zeros((len(frames), 6), np.int16)
    for (c, a, fl, ox, oy), (x, y), t in zip(frames, pos, tab):
        h, w = c.shape[:2]
        im[y:y + h, x:x + w] = c; ia[y // 2:(y + h) // 2, x // 2:(x + w) // 2] = a; fi[y // 4:(y + h) // 4, x // 4:(x + w) // 4] = fl
        t[:] = (x, y, w, h, round(ox * 4), round(oy * 4))
    Image.fromarray(im).save(os.path.join(out, name + ".png"), optimize=False, compress_level=6)
    ia = np.asarray(sade(ia))      # uzuv kodu ayrı dosyada: normaller ekran kartında sıkışabilir, kod bozulmaz
    Image.fromarray(kaba_u(ia[..., 2])).save(os.path.join(out, name + "_u.png"), compress_level=6)
    Image.fromarray(temiz(ia[..., 0], ia[..., 1], ia[..., 3], ia[..., 2])).save(os.path.join(out, name + "_a.png"), compress_level=6)
    Image.fromarray(kaba_f(fi)).save(os.path.join(out, name + "_f.png"), compress_level=6)
    names = list(PTS_CREW if crew else PTS_Z)
    k_ = max(q.shape[1] for q in pts_all)      # eski klipler dev noktaları (fx1..3) olmadan kaydedilmiş olabilir
    P0 = np.concatenate([np.pad(q, ((0, 0), (0, k_ - q.shape[1]), (0, 0)), constant_values=9999.0) for q in pts_all])
    ix_ = [PT_NAMES.index(q) for q in names]
    if P0.shape[1] > len(PT_NAMES) and (P0[:, len(PT_NAMES)] < 9000).any():
        ix_ += range(len(PT_NAMES), P0.shape[1]); names += PTS_FX
    P = P0[:, ix_]
    P = np.clip(np.nan_to_num(P) * 16, -32768, 32767).round().astype("<i2")
    js = {"size": [int(im.shape[1]), int(im.shape[0])], "v": 2, "ss": ss, "clips": clips, "pts": names, "tab": base64.b64encode(tab.astype("<i2").tobytes()).decode(), "pt": base64.b64encode(P.tobytes()).decode()}
    json.dump(js, open(os.path.join(out, name + ".json"), "w"), separators=(",", ":"))
    mp = os.path.join(out, "characters.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    meta[name] = {"v": 2, "size": [W, H], "frames": len(frames)}
    if "perch_aim" in clips:       # penceredeki nişancının klipleri: [ilk kare, kare sayısı, yön sayısı]
        meta[name].update({k: [clips[k]["f0"], clips[k]["n"], clips[k]["nd"]] for k in clips if k.startswith("perch_")})
    json.dump(meta, open(mp, "w"), indent=0, ensure_ascii=False, sort_keys=True)
    print("%-22s %4dx%-4d kare %4d doluluk %.0f%%  %.1f MB" % (name, W, H, len(frames), 100 * area / (W * H), W * H * (1 + 0.25 + 0.25 + 3 / 16) / 1e6), flush=True)


def gibs(raw, out):
    """Kopan parçalar: gibs__*.npz -> gibs.png, gibs_n.png (yarı çöz. normal), gibs.json."""
    fr, own, meta, ss = [], [], {}, 1.0
    for f in sorted(glob.glob(os.path.join(raw, "gibs__*.npz"))):
        n = os.path.basename(f)[6:-4]; d = np.load(f); C = int(d["C"]); ss = float(d["ss"]); hs = []
        meta[n] = {"f": [], "r": round(float(d["r"]), 3)}
        for i in range(len(d["color"])):
            c, a = d["color"][i], d["aux"][i]
            m = c[..., 3] > 8; ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]
            x0, x1, y0, y1 = max(0, xs[0] - 1), min(C, xs[-1] + 2), max(0, ys[0] - 1), min(C, ys[-1] + 2)
            x0 -= x0 % 4; y0 -= y0 % 4; w = min((x1 - x0 + 3) // 4 * 4, C - x0); h = min((y1 - y0 + 3) // 4 * 4, C - y0)
            c = c[y0:y0 + h, x0:x0 + w]; c = np.dstack([dilate_rgb(c[..., :3], c[..., 3], 5), c[..., 3]])
            k = a[..., 2] > 0; idx = ndi.distance_transform_edt(~k, return_indices=True, return_distances=False); a = a[idx[0], idx[1]][y0:y0 + h, x0:x0 + w]
            a = a.reshape(h // 2, 2, w // 2, 2, 3).astype(np.float32).mean((1, 3)).round().astype(np.uint8)
            fr.append((c, a)); own.append(n); hs.append(ys[-1] - ys[0]); meta[n]["f"].append([0, 0, int(w), int(h), int(x0 - C // 2), int(y0 - C // 2)])
        meta[n]["rest"] = [int(i) for i in np.argsort(hs)[:4]]
    sizes = [(c.shape[1] + 4, c.shape[0] + 4) for c, _ in fr]; best = None
    for W in range(512, 4097, 64):
        if W * 4096 < sum(w * h for w, h in sizes):
            continue
        pos, H = pack(sizes, W); H = (H + 7) // 8 * 8
        if H <= 4096 and (best is None or max(W, H) * 1e-3 + W * H < best[0]) and H < W * 2.2:
            best = (W * H, W, H, pos)
    _, W, H, pos = best
    im = np.zeros((H, W, 4), np.uint8); nm = np.full((H // 2, W // 2, 3), 128, np.uint8); cnt = {}
    for (c, a), n, (x, y) in zip(fr, own, pos):
        h, w = c.shape[:2]; im[y:y + h, x:x + w] = c; nm[y // 2:(y + h) // 2, x // 2:(x + w) // 2] = a
        i = cnt.get(n, 0); cnt[n] = i + 1; meta[n]["f"][i][:2] = [int(x), int(y)]
    Image.fromarray(im).save(os.path.join(out, "gibs.png")); Image.fromarray(nm).save(os.path.join(out, "gibs_n.png"))
    json.dump({"ss": ss, "size": [W, H], "p": meta}, open(os.path.join(out, "gibs.json"), "w"), separators=(",", ":"))
    print("gibs", W, H, len(fr), "%.1f MB" % (W * H * 4.75 / 1e6))


def main():
    raw, out = sys.argv[1], sys.argv[2]
    if "--gibs" in sys.argv:
        return gibs(raw, out)
    os.makedirs(out, exist_ok=True)
    g = {}
    for f in glob.glob(os.path.join(raw, "*__*.npz")):
        if os.path.basename(f).startswith("gibs__") or f.endswith(".tmp.npz"):
            continue
        g.setdefault(os.path.basename(f).split("__")[0], []).append(f)
    for n in sorted(sys.argv[3:] or g):
        sheet(n, g[n], out)


if __name__ == "__main__":
    main()
