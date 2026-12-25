"""Oyunun bütün sesleri burada, fizikten esinlenen sentezle çevrimdışı üretilir (kayıt yok, lisans derdi yok).

  python3 tools/gen_sfx.py            -> assets/sfx/*.wav (kısa sesler), *.ogg (döngüler, müzik), sfx.json

Silahlar: süpersonik çatlama + namlu ağzı patlaması + gövde gümlemesi + mekanizma tıkırtısı, kuru ses gar
binasının ve çevre yapıların yansımalarıyla (erken yansıma + yankı kuyruğu + cepheden geri tepme) evrişilir.
Zombi sesleri kaynak-süzgeç modeliyle: titreşen, düzensiz (jitter, alt harmonik) gırtlak darbeleri, hırıltı
nefesi, zamanla kayan formantlar. Döngüler frekans alanında dairesel süzülür, olaylar sona katlanır: dikişsiz.
"""
import json, os, subprocess, sys, zlib
import numpy as np
import scipy.signal as ss
from scipy.io import wavfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "sfx")
SR = 44100
MANIFEST = {"one": {}, "loop": []}
ONLY = sys.argv[1:]


# ------------------------------------------------------------------ yardımcılar
def T(d, sr=SR):
    return np.arange(int(d * sr)) / sr


def R(seed):
    return np.random.default_rng(seed)


def sos(kind, f, sr=SR, order=2):
    if kind == "bp":
        f = [max(20.0, f[0]), min(sr / 2 - 100, f[1])]
    else:
        f = min(sr / 2 - 100, max(20.0, f))
    return ss.butter(order, f, btype={"lp": "low", "hp": "high", "bp": "band"}[kind], fs=sr, output="sos")


def lp(x, f, o=2, sr=SR):
    return ss.sosfilt(sos("lp", f, sr, o), x)


def hp(x, f, o=2, sr=SR):
    return ss.sosfilt(sos("hp", f, sr, o), x)


def bp(x, a, b, o=2, sr=SR):
    return ss.sosfilt(sos("bp", (a, b), sr, o), x)


def pad(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x))])


def add(buf, x, at, gain=1.0):
    i = int(at)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i] * gain


def smooth_noise(n, rate, rng, sr=SR):
    """rate Hz civarında yavaş değişen, -1..1 aralığında rastgele eğri."""
    k = max(2, int(n * rate / sr) + 2)
    pts = rng.uniform(-1, 1, k)
    xs = np.linspace(0, n, k)
    from scipy.interpolate import CubicSpline
    return np.clip(CubicSpline(xs, pts)(np.arange(n)), -1.3, 1.3)


def env_pts(n, pts, sr=SR):
    """[(t_sn, değer), ...] doğrusal zarf."""
    ts = [p[0] for p in pts]
    vs = [p[1] for p in pts]
    return np.interp(np.arange(n) / sr, ts, vs)


def norm(x, peak=0.89):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def fade(x, a=0.002, b=0.05, sr=SR):
    n = len(x)
    na, nb = min(n, int(a * sr)), min(n, int(b * sr))
    x = x.copy()
    if na > 0:
        x[:na] *= np.linspace(0, 1, na)
    if nb > 0:
        x[-nb:] *= np.linspace(1, 0, nb) ** 2
    return x


def trim(x, thr=0.0006, sr=SR):
    """Kuyruktaki duyulmaz sessizliği kes."""
    a = np.abs(x)
    m = a.max()
    idx = np.where(a > thr * m * 40)[0]
    end = min(len(x), (idx[-1] if len(idx) else len(x)) + int(0.05 * sr))
    return fade(x[:end], 0.0005, 0.04)


def ir(dur, rt60, rng, early=(), bright=5500.0, dark=1400.0, sr=SR, pre=0.008):
    """Dış mekân / gar avlusu yanıtı: seyrek erken yansımalar + giderek koyulaşan yoğun kuyruk."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    tail = rng.standard_normal(n)
    hi = lp(tail, bright) * np.exp(-6.9 * t / (rt60 * 0.45))
    lo = lp(tail, dark) * np.exp(-6.9 * t / rt60)
    h = (hi * 0.6 + lo * 1.0) * np.clip((t - pre) / 0.02, 0, 1)
    h *= np.sqrt(3.0 / max(1e-9, np.sum(h * h)))  # kuyruk enerjisi sabit: wet oranı her yerde aynı anlamda
    for d, g, f in early:
        i = int(d * sr)
        if i < n:
            spike = np.zeros(n)
            spike[i] = g * (1 if rng.random() < 0.5 else -1)
            h += lp(spike, f, 1)
    h[0] = 1.0
    return h


def reverb(x, h, wet=0.4):
    y = ss.fftconvolve(x, h)[: len(x) + len(h) - 1]
    y[0:] -= np.concatenate([x, np.zeros(len(y) - len(x))])  # yalnız ıslak kısım
    return np.concatenate([x, np.zeros(len(y) - len(x))]) + y * wet


STATION = [(0.031, 0.45, 5000), (0.047, 0.35, 4000), (0.083, 0.3, 3000), (0.12, 0.22, 2500),
           (0.19, 0.16, 2000), (0.29, 0.28, 1800), (0.42, 0.12, 1500), (0.61, 0.14, 1200), (0.9, 0.07, 900)]


def save(name, x, sr=SR, i=None):
    os.makedirs(OUT, exist_ok=True)
    fn = name if i is None else "%s_%d" % (name, i)
    x = np.clip(x, -1, 1)
    wavfile.write(os.path.join(OUT, fn + ".wav"), sr, (x * 32000).astype(np.int16))
    MANIFEST["one"][name] = max(MANIFEST["one"].get(name, 0), (i or 1))


def save_ogg(name, x, sr=SR, q=4):
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, "_tmp.wav")
    x = np.clip(x, -1, 1)
    wavfile.write(tmp, sr, (x * 32000).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", str(q),
                    os.path.join(OUT, name + ".ogg")], check=True)
    os.remove(tmp)
    if name not in MANIFEST["loop"]:
        MANIFEST["loop"].append(name)


# gerçek kayıtlarla değiştirilenler (tools/process_guns.py): sentez yalnız açıkça istenirse yazılır
REAL = {"rifle", "rifle2", "smg", "mg", "shotgun", "sniper", "reload", "reload_done", "pump", "bolt", "dry", "casing", "shell"}


def variants(name, count, fn):
    if ONLY and name not in ONLY:
        return
    if name in REAL and not ONLY:
        return
    for i in range(1, count + 1):
        save(name, fn(R(zlib.crc32(name.encode()) % 100000 * 31 + i), i), i=i)
    print(name, count)


# ------------------------------------------------------------------ yapı taşları
def modal(freqs, decays, amps, dur, rng, jitter=0.02, sr=SR):
    t = T(dur, sr)
    y = np.zeros(len(t))
    for f, d, a in zip(freqs, decays, amps):
        f *= 1 + rng.uniform(-jitter, jitter)
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    k = min(len(y), int(0.03 * sr))
    if k > 0:
        y[-k:] *= np.linspace(1, 0, k)
    return y


def click(dur, rng, f1=2500, f2=7000, dec=0.004):
    t = T(dur)
    return bp(rng.standard_normal(len(t)), f1, f2) * np.exp(-t / dec)


def clack(rng, bright=1.0, size=1.0, dur=0.18):
    """Metal metale çarpma: kısa gürültü + birkaç sönümlü kip."""
    base = rng.uniform(900, 1500) / size
    fr = [base, base * 2.31, base * 3.87, base * 5.4, base * 7.1]
    y = modal(fr, [0.03, 0.02, 0.014, 0.01, 0.007], [0.5, 0.45, 0.35, 0.25, 0.2 * bright], dur, rng)
    y += click(dur, rng, 1500, 9000, 0.0025) * 1.4 * bright
    y += lp(rng.standard_normal(len(y)), 600) * np.exp(-T(dur) / 0.01) * 0.6 * size
    return y


def scrape(dur, rng, f1=1800, f2=6000):
    t = T(dur)
    am = np.clip(smooth_noise(len(t), 90, rng) * 0.6 + 0.6, 0, 1.5)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6
    return bp(rng.standard_normal(len(t)), f1, f2) * am * e * 0.5


def thump(dur, f0, f1, dec, rng):
    t = T(dur)
    f = f1 + (f0 - f1) * np.exp(-t / (dec * 0.5))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / dec)


# ------------------------------------------------------------------ silahlar
def gun(rng, crack, blast_dec, body_dec, f0, mech, rt, wet, slap, dur, tone=7000.0, boom=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    # süpersonik mermi çatlaması: bant sınırlı N dalgası
    if crack > 0:
        w = int(0.00055 * SR)
        nw = np.concatenate([np.linspace(1, -1, w), np.zeros(n - w)])
        y += hp(nw, 900) * crack * 2.2
    # namlu ağzı: geniş bant patlama
    nz = rng.standard_normal(n)
    y += hp(nz, 250) * np.exp(-t / blast_dec) * 1.4
    y += lp(nz, 2500) * np.exp(-t / (blast_dec * 2.5)) * 1.1
    # gövde: göğse vuran düşük gümleme
    y += thump(0.45, f0 * 2.2, f0, body_dec, rng)[:n] * 1.6 * boom
    y += lp(rng.standard_normal(n), 380) * np.exp(-t / (body_dec * 1.3)) * 2.0 * boom
    # mekanizma (sürgü geri gelir)
    if mech > 0:
        add(y, clack(rng, 0.8, 0.8, 0.08), int(rng.uniform(0.004, 0.009) * SR), 0.25 * mech)
    y = np.tanh(y * 1.3)
    y = lp(y, tone, 1)
    h = ir(rt * 1.1, rt, rng, STATION, bright=4200, dark=1100)
    out = reverb(y, h, wet)
    # gar cephesinden ve karşı binalardan geri tepme
    for d, g in slap:
        e = lp(np.concatenate([np.zeros(int(d * SR)), y]), 1800, 2) * g
        out = pad(out, max(len(out), len(e)))
        out[: len(e)] += e
    out = pad(out, int(dur * SR))
    return norm(fade(out, 0.0, 0.25))


def sounds_guns():
    variants("rifle", 4, lambda r, i: gun(r, 1.0, 0.0035, 0.028, r.uniform(85, 100), 1.0, 1.5, 0.32,
                                          [(0.27 + r.uniform(0, .03), 0.22), (0.52, 0.09)], 1.9))
    variants("rifle2", 3, lambda r, i: gun(r, 0.85, 0.0032, 0.025, r.uniform(95, 110), 0.8, 1.4, 0.4,
                                           [(0.26, 0.2), (0.5, 0.08)], 1.8, tone=5500))
    variants("smg", 3, lambda r, i: gun(r, 0.25, 0.0028, 0.018, r.uniform(125, 140), 1.6, 1.1, 0.34,
                                        [(0.24, 0.16)], 1.3, tone=6000, boom=0.75))
    variants("mg", 3, lambda r, i: gun(r, 1.1, 0.005, 0.04, r.uniform(68, 76), 1.2, 1.7, 0.36,
                                       [(0.28, 0.22), (0.55, 0.1)], 1.9, boom=1.2))
    variants("shotgun", 3, lambda r, i: gun(r, 0.15, 0.008, 0.065, r.uniform(55, 62), 0.3, 2.0, 0.38,
                                            [(0.3, 0.3), (0.62, 0.14), (1.0, 0.05)], 2.5, tone=5000, boom=1.5))
    variants("sniper", 2, lambda r, i: gun(r, 1.5, 0.006, 0.05, r.uniform(50, 56), 0.3, 2.6, 0.42,
                                           [(0.31, 0.34), (0.66, 0.17), (1.1, 0.08)], 3.2, boom=1.4))


# ------------------------------------------------------------------ mekanizma
def seq(parts, dur):
    y = np.zeros(int(dur * SR))
    for at, x, g in parts:
        add(y, x, at * SR, g)
    return y


def room(y, rng, wet=0.12, rt=0.6):
    return reverb(y, ir(rt, rt, rng, STATION[:4], 5000, 1800), wet)


def sounds_mech():
    variants("reload", 2, lambda r, i: norm(trim(room(seq([
        (0.0, clack(r, 0.6, 1.2), 0.5),                     # şarjör mandalı
        (0.04, scrape(0.16, r, 1200, 4000), 0.6),           # şarjör kayar
        (0.42, scrape(0.12, r, 1500, 5000), 0.5),
        (0.55, clack(r, 1.0, 1.4), 1.0),                    # yeni şarjör oturur
        (0.58, clack(r, 1.2, 0.9), 0.5),
        (0.86, scrape(0.1, r, 2000, 7000), 0.6),            # kurma kolu geri
        (0.95, clack(r, 1.0, 1.0), 0.7),
        (1.06, clack(r, 1.3, 1.1), 1.0)], 1.5), r))))      # sürgü ileri
    variants("reload_done", 2, lambda r, i: norm(trim(room(seq([
        (0.0, scrape(0.07, r, 2000, 7000), 0.5), (0.07, clack(r, 1.2, 1.1), 1.0), (0.09, clack(r, 1.0, 0.8), 0.5)], 0.5), r))))
    variants("pump", 2, lambda r, i: norm(trim(room(seq([
        (0.0, clack(r, 0.7, 1.3), 0.7), (0.02, scrape(0.1, r, 900, 3500), 0.9), (0.12, clack(r, 1.0, 1.5), 1.0),
        (0.2, scrape(0.08, r, 900, 3500), 0.7), (0.28, clack(r, 1.2, 1.4), 1.0)], 0.6), r))))
    variants("bolt", 2, lambda r, i: norm(trim(room(seq([
        (0.0, clack(r, 0.8, 0.9), 0.6), (0.06, scrape(0.09, r, 1800, 6000), 0.7), (0.15, clack(r, 1.0, 1.0), 0.8),
        (0.27, scrape(0.07, r, 1800, 6000), 0.6), (0.34, clack(r, 1.1, 1.0), 1.0), (0.4, clack(r, 0.9, 0.7), 0.6)], 0.7), r))))
    variants("dry", 2, lambda r, i: norm(trim(room(seq([(0.0, clack(r, 1.3, 0.7, 0.06), 1.0)], 0.3), r))))
    variants("click", 1, lambda r, i: norm(trim(seq([(0.0, click(0.03, r, 2000, 8000, 0.0015), 1.0),
                                                      (0.0, modal([2300, 4100], [0.006, 0.004], [0.4, 0.3], 0.03, r), 1.0)], 0.06)), 0.7))
    variants("flashlight", 1, lambda r, i: norm(trim(seq([(0.0, clack(r, 1.4, 0.5, 0.05), 1.0),
                                                           (0.07, clack(r, 1.2, 0.5, 0.05), 0.6)], 0.2))))


# ------------------------------------------------------------------ kovan, sekme, isabet
def casing(r, i):
    """Pirinç kovan asfalta düşer: 2-4 sekme, sonra yuvarlanıp tıngırdar."""
    y = np.zeros(int(0.7 * SR))
    base = r.uniform(3400, 4300)
    fr = [base, base * 1.53, base * 2.21, base * 2.94, base * 3.71]
    at, g = 0.0, 1.0
    for k in range(r.integers(3, 6)):
        hit = modal(fr, [0.06, 0.045, 0.03, 0.02, 0.012], [1, .7, .5, .35, .25], 0.25, r, jitter=0.015)
        hit += click(0.25, r, 4000, 14000, 0.0007) * 0.8
        add(y, hit, at * SR, g)
        at += r.uniform(0.07, 0.16) * g ** 0.5
        g *= r.uniform(0.3, 0.55)
    for k in range(r.integers(4, 9)):  # yuvarlanma tıkırtısı
        add(y, modal(fr[:3], [0.01, 0.008, 0.006], [1, .6, .4], 0.05, r), (at + k * r.uniform(0.02, 0.05)) * SR, 0.06)
    return norm(trim(hp(y, 1500)), 0.8)


def shell(r, i):
    """Pompalı kovanı: plastik gövde, pirinç dip; tok ve kısa."""
    y = np.zeros(int(0.5 * SR))
    at, g = 0.0, 1.0
    for k in range(3):
        hit = modal([r.uniform(700, 900), 1900, 3100], [0.015, 0.01, 0.006], [1, .6, .4], 0.1, r) + click(0.1, r, 800, 5000, 0.002) * 0.7
        add(y, hit, at * SR, g)
        at += r.uniform(0.08, 0.14)
        g *= 0.4
    return norm(trim(y), 0.8)


def ricochet(r, i):
    d = r.uniform(0.35, 0.7)
    t = T(d)
    f0, f1 = r.uniform(3200, 5200), r.uniform(900, 1800)
    f = f1 + (f0 - f1) * np.exp(-t / (d * 0.45))
    tumble = 1 + 0.35 * np.sin(2 * np.pi * r.uniform(40, 90) * t)    # dönen mermi
    ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + 0.25 * np.sin(2 * ph + 0.5)) * tumble
    e = np.minimum(1, t / 0.015) * np.exp(-t / (d * 0.5)) * (1 - t / d)
    y = whine * e * 0.6
    y += bp(r.standard_normal(len(t)), 2000, 8000) * np.exp(-t / (d * 0.25)) * 0.18
    imp = click(0.1, r, 1500, 10000, 0.003) * 1.4 + modal([2700, 4400], [0.02, 0.012], [0.5, 0.3], 0.1, r)
    y = pad(y, len(y))
    out = np.zeros(int((d + 0.1) * SR))
    add(out, imp, 0)
    add(out, y, 0.004 * SR)
    return norm(trim(reverb(out, ir(1.2, 1.2, r, STATION[:6]), 0.3)))


def impact_dirt(r, i):
    t = T(0.35)
    y = hp(r.standard_normal(len(t)), 500) * np.exp(-t / 0.03) * 0.8
    y += thump(0.35, 140, 70, 0.025, r) * 0.9
    for k in range(r.integers(6, 14)):  # toprak, çakıl serpintisi
        add(y, click(0.02, r, 1500, 7000, 0.0015), r.uniform(0.02, 0.25) * SR, r.uniform(0.05, 0.25))
    return norm(trim(reverb(y, ir(0.9, 0.9, r, STATION[:5]), 0.25)))


def impact_metal(r, i):
    y = modal([r.uniform(1800, 2600), 3900, 5700, 7400], [0.15, 0.09, 0.05, 0.03], [1, .7, .5, .3], 0.6, r)
    y += click(0.6, r, 2000, 12000, 0.002) * 1.5
    return norm(trim(reverb(y, ir(1.0, 1.0, r, STATION[:5]), 0.25)))


def wet(r, d, f1=500, f2=2600, dec=0.05):
    t = T(d)
    s = bp(r.standard_normal(len(t)), f1, f2) * np.exp(-t / dec)
    am = np.clip(smooth_noise(len(t), 140, r) + 0.6, 0, 2)
    return s * am


def drops(r, d, k, g=0.2):
    y = np.zeros(int(d * SR))
    for _ in range(k):
        f = r.uniform(400, 1400)
        tt = T(0.04)
        dr = np.sin(2 * np.pi * np.cumsum(f * (1 + tt * 12)) / SR) * np.exp(-tt / 0.008)  # yükselen "plop"
        add(y, dr + click(0.04, r, 1000, 5000, 0.001) * 0.5, r.uniform(0.03, d * 0.9) ** 1.0 * SR, g * r.uniform(0.3, 1))
    return y


def hit_flesh(r, i):
    y = np.zeros(int(0.35 * SR))
    add(y, thump(0.2, 170, 85, 0.02, r), 0, 1.0)
    add(y, wet(r, 0.15, 600, 2800, 0.025), 0, 1.0)
    add(y, click(0.05, r, 900, 4000, 0.002), 0, 0.5)
    return norm(trim(room(y, r, 0.1)))


def headshot(r, i):
    y = np.zeros(int(0.9 * SR))
    add(y, click(0.05, r, 1800, 9000, 0.0012), 0, 1.6)                  # kemik çatlar
    for k in range(r.integers(4, 9)):
        add(y, click(0.02, r, 2000, 6000, 0.0008), r.uniform(0.001, 0.025) * SR, r.uniform(0.3, 0.8))
    add(y, thump(0.2, 200, 90, 0.025, r), 0.002 * SR, 0.9)
    add(y, wet(r, 0.3, 500, 3200, 0.06), 0.004 * SR, 1.2)                 # ıslak patlama
    add(y, drops(r, 0.6, 14, 0.25), 0.1 * SR)                              # serpinti
    return norm(trim(room(y, r, 0.15, 0.8)))


def dismember(r, i):
    y = np.zeros(int(0.9 * SR))
    n = r.integers(18, 34)
    for k in range(n):                                                     # doku ezilir
        at = r.uniform(0, 0.16)
        add(y, click(0.03, r, 700, 4500, r.uniform(0.001, 0.004)), at * SR, r.uniform(0.2, 0.7))
    add(y, click(0.04, r, 1500, 7000, 0.0015), r.uniform(0.04, 0.09) * SR, 1.8)   # kemik kırılır
    add(y, wet(r, 0.35, 300, 2200, 0.09), 0.01 * SR, 1.4)                       # yırtılma
    add(y, thump(0.25, 140, 70, 0.035, r), 0, 0.8)
    add(y, drops(r, 0.7, 10, 0.2), 0.15 * SR)
    return norm(trim(room(y, r, 0.15, 0.8)))


def splat(r, i):
    y = np.zeros(int(0.4 * SR))
    add(y, wet(r, 0.2, 300, 1800, 0.03), 0, 1.0)
    add(y, thump(0.15, 120, 60, 0.02, r), 0, 0.6)
    add(y, drops(r, 0.3, 4, 0.15), 0.03 * SR)
    return norm(trim(y), 0.8)


def sounds_impacts():
    variants("casing", 6, casing)
    variants("shell", 3, shell)
    variants("ricochet", 5, ricochet)
    variants("impact_dirt", 4, impact_dirt)
    variants("armor", 3, impact_metal)
    variants("hit_flesh", 5, hit_flesh)
    variants("headshot", 4, headshot)
    variants("dismember", 3, dismember)
    variants("splat", 3, splat)


# ------------------------------------------------------------------ ses yolu (zombi, köpek, martı)
VOW = {"a": (720, 1150, 2450, 3400), "o": (520, 860, 2400, 3300), "u": (360, 720, 2300, 3200),
       "e": (520, 1750, 2500, 3400), "ə": (560, 1300, 2350, 3300), "i": (320, 2100, 2800, 3500)}


def biquad_bp(f, q, sr=SR):
    w = 2 * np.pi * f / sr
    al = np.sin(w) / (2 * q)
    b = np.array([al, 0, -al])
    a = np.array([1 + al, -2 * np.cos(w), 1 - al])
    return b / a[0], a / a[0]


def formant_filter(src, path, scale=1.0, q=(6, 8, 10, 12), gains=(1.0, 0.7, 0.35, 0.2), blk=256):
    n = len(src)
    out = np.zeros(n)
    times = np.array([p[0] for p in path])
    for k in range(4):
        fv = np.array([VOW[p[1]][k] for p in path]) * scale
        zi = np.zeros(2)
        for s in range(0, n, blk):
            f = np.interp(s / n, times, fv)
            b, a = biquad_bp(f, q[k])
            seg, zi = ss.lfilter(b, a, src[s:s + blk], zi=zi)
            out[s:s + blk] += seg * gains[k]
    return out


def voice(r, dur, f0pts, path, rough=0.3, breath=0.25, jit=0.03, scale=1.0, amp=None, drive=2.0,
          tone=4500, op=0.55, gurgle=0.0, hiss=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = env_pts(n, [(p[0] * dur, p[1]) for p in f0pts])
    f0 = f0 * (1 + jit * smooth_noise(n, 25, r) + jit * 0.5 * smooth_noise(n, 7, r))
    ph = np.cumsum(f0 / SR)
    p = ph % 1.0
    cyc = ph.astype(int)
    pulse = np.where(p < op, np.sin(np.pi * p / op) ** 2, 0.0)
    src = np.diff(pulse, prepend=0) * 30.0
    # düzensiz, yırtık ses telleri: döngü başına genlik, alt harmonik
    camp = 1 + rough * r.uniform(-0.9, 0.6, cyc.max() + 2)
    sub = 1 - rough * 0.55 * (cyc % 2)
    src *= camp[cyc] * sub
    nz = r.standard_normal(n)
    src += hp(nz, 400) * breath * (0.4 + pulse) * 1.6
    src += hp(nz, 2000) * hiss
    y = formant_filter(src, path, scale)
    y += lp(src, 300) * 0.15
    if gurgle > 0:  # ıslak gırtlak: kabarcıklar ve genlik titremesi
        y *= 1 - gurgle * 0.6 * np.clip(smooth_noise(n, 35, r), 0, 1)
        y += drops(r, dur, int(dur * 22 * gurgle), 0.25 * gurgle)[:n] * 0.5
    e = env_pts(n, [(p[0] * dur, p[1]) for p in (amp or [(0, 0), (0.08, 1), (0.75, 0.85), (1, 0)])])
    y = np.tanh(norm(y, 1.0) * drive * e) * e
    y = lp(hp(y, 70), tone)
    return y


def zroom(y, r, wet=0.22):
    return reverb(y, ir(1.4, 1.3, r, STATION[:6], 3500, 1000), wet)


def moan(r, i):
    d = r.uniform(1.5, 2.6)
    f = r.uniform(70, 105)
    path = [(0, "o"), (0.3, r.choice(["a", "ə"])), (0.7, "u"), (1, "u")]
    y = voice(r, d, [(0, f * 0.9), (0.25, f * 1.15), (0.6, f), (1, f * 0.7)], path, rough=r.uniform(0.25, 0.5),
              breath=0.35, scale=r.uniform(0.82, 0.95), amp=[(0, 0), (0.15, 0.8), (0.4, 1), (0.8, 0.7), (1, 0)], drive=2.5, tone=3500)
    return norm(trim(zroom(y, r)))


def growl(r, i):
    d = r.uniform(0.55, 1.0)
    f = r.uniform(58, 80)
    y = voice(r, d, [(0, f), (0.3, f * 1.25), (1, f * 0.8)], [(0, "a"), (0.5, "ə"), (1, "o")], rough=0.85,
              breath=0.6, hiss=0.15, scale=0.85, amp=[(0, 0), (0.04, 1), (0.6, 0.9), (1, 0)], drive=4.0, tone=4000)
    return norm(trim(zroom(y, r, 0.15)))


def attack(r, i):
    d = r.uniform(0.32, 0.5)
    f = r.uniform(110, 160)
    y = voice(r, d, [(0, f), (0.3, f * 1.4), (1, f * 0.9)], [(0, "a"), (1, "e")], rough=0.9, breath=0.8,
              hiss=0.35, scale=0.95, amp=[(0, 0), (0.02, 1), (0.7, 0.8), (1, 0)], drive=5.0, tone=5000)
    return norm(trim(zroom(y, r, 0.15)))


def scream(r, i):
    d = r.uniform(0.8, 1.3)
    f = r.uniform(270, 380)
    y = voice(r, d, [(0, f * 0.8), (0.15, f * 1.2), (0.6, f), (1, f * 0.7)], [(0, "e"), (0.4, "a"), (1, "a")],
              rough=0.55, breath=0.45, hiss=0.2, jit=0.05, scale=1.25, amp=[(0, 0), (0.05, 1), (0.7, 0.8), (1, 0)],
              drive=4.5, tone=6500, op=0.45)
    return norm(trim(zroom(y, r, 0.25)))


def roar(r, i, low=False):
    d = r.uniform(1.7, 2.2) if not low else r.uniform(2.4, 2.9)
    f = r.uniform(50, 62) if not low else r.uniform(36, 44)
    y = voice(r, d, [(0, f * 0.8), (0.2, f * 1.3), (0.7, f * 1.1), (1, f * 0.6)], [(0, "o"), (0.25, "a"), (0.8, "a"), (1, "o")],
              rough=0.95, breath=0.7, hiss=0.25, scale=0.72 if not low else 0.6, amp=[(0, 0), (0.1, 1), (0.75, 0.9), (1, 0)],
              drive=5.5, tone=3200)
    t = T(d)
    if low:  # dev: göğüs boşluğu, alt oktav
        y += np.sin(2 * np.pi * np.cumsum(env_pts(len(t), [(0, f * 0.4), (d * 0.3, f * 0.6), (d, f * 0.3)])) / SR) \
            * env_pts(len(t), [(0, 0), (0.3, 0.5), (d * 0.8, 0.4), (d, 0)])
        y = np.tanh(y * 1.5)
    return norm(trim(reverb(y, ir(2.6, 2.4, r, STATION), 0.35)))


def death(r, i):
    d = r.uniform(0.9, 1.5)
    f = r.uniform(80, 115)
    y = voice(r, d, [(0, f * 1.2), (0.3, f), (1, f * 0.45)], [(0, "a"), (0.5, "o"), (1, "u")], rough=0.7,
              breath=0.6, scale=0.88, amp=[(0, 0), (0.05, 1), (0.5, 0.6), (1, 0)], drive=3.0, tone=3200, gurgle=0.9)
    return norm(trim(zroom(y, r, 0.18)))


def bark(r, d=0.16):
    f = r.uniform(380, 520)
    return voice(r, d, [(0, f), (0.3, f * 1.1), (1, f * 0.7)], [(0, "a"), (1, "o")], rough=0.4, breath=0.5,
                 scale=1.55, amp=[(0, 0), (0.1, 1), (0.5, 0.7), (1, 0)], drive=3.0, tone=5000)


def gull(r):
    d = r.uniform(0.28, 0.42)
    f = r.uniform(1100, 1400)
    return voice(r, d, [(0, f * 0.85), (0.35, f * 1.35), (1, f * 0.8)], [(0, "i"), (0.4, "a"), (1, "u")], rough=0.15,
                 breath=0.3, jit=0.015, scale=2.4, amp=[(0, 0), (0.15, 1), (0.6, 0.7), (1, 0)], drive=2.2, tone=8000, op=0.4)


def sounds_voices():
    variants("moan", 6, moan)
    variants("growl", 5, growl)
    variants("attack", 4, attack)
    variants("scream", 4, scream)
    variants("roar", 2, lambda r, i: roar(r, i))
    variants("roar_boss", 2, lambda r, i: roar(r, i, True))
    variants("die", 5, death)


# ------------------------------------------------------------------ patlamalar, darbeler
def explosion(r, i, big=True):
    d = 4.5 if big else 2.8
    n = int(d * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    w = int(0.0012 * SR)
    add(y, hp(np.concatenate([np.linspace(1, -1, w), np.zeros(200)]), 200), 0, 2.5)
    nz = r.standard_normal(n)
    y += nz * np.exp(-t / (0.035 if big else 0.025)) * 1.4
    y += lp(nz, 900) * np.exp(-t / (0.25 if big else 0.14)) * 3.0
    y += lp(nz, 150) * np.exp(-t / (1.0 if big else 0.5)) * (6.0 if big else 3.5)
    y += thump(d, 70 if big else 95, 28 if big else 40, 0.35 if big else 0.18, r) * (2.4 if big else 1.6)
    # toprak, çakıl, metal parçaları yere iner
    k = 70 if big else 30
    for _ in range(k):
        at = 0.2 + r.exponential(0.5 if big else 0.3)
        if at > d - 0.2:
            continue
        g = np.exp(-at * 0.8) * r.uniform(0.1, 0.4)
        if r.random() < 0.15:
            add(y, modal([r.uniform(1500, 3500), 4800], [0.04, 0.02], [1, .5], 0.1, r), at * SR, g * 0.6)
        else:
            add(y, lp(click(0.04, r, 400, 4000, 0.004), 3000), at * SR, g)
    y = y * 0.3
    dry = y.copy()
    y = reverb(y, ir(3.2, 3.0, r, STATION, 3000, 700), 0.35)
    for dl, g in [(0.33, 0.22), (0.7, 0.12), (1.25, 0.06)]:
        e = lp(np.concatenate([np.zeros(int(dl * SR)), dry]), 900) * g
        y = pad(y, max(len(y), len(e)))
        y[: len(e)] += e
    return norm(trim(np.tanh(norm(pad(y, int((d + 1) * SR)), 1.0) * 1.5)))


def bloat(r, i):
    y = explosion(r, i, False) * 0.6
    y = pad(y, int(2.5 * SR))
    add(y, wet(r, 0.6, 200, 2200, 0.12), 0, 1.5)
    add(y, drops(r, 1.8, 40, 0.35), 0.15 * SR)
    return norm(trim(y))


def impact_wood(r, i):
    b = r.uniform(170, 230)
    y = modal([b, b * 2.4, b * 4.3, b * 6.9], [0.05, 0.035, 0.02, 0.012], [1, .6, .4, .25], 0.4, r, 0.05)
    y += click(0.4, r, 800, 5000, 0.003) * 0.9 + lp(r.standard_normal(len(y)), 300) * np.exp(-T(0.4) / 0.02)
    if r.random() < 0.5:  # tahta çatırdar
        for k in range(6):
            add(y, click(0.02, r, 1000, 4000, 0.002), r.uniform(0.01, 0.08) * SR, 0.3)
    return norm(trim(room(y, r, 0.2, 1.0)))


def impact_scrap(r, i):
    y = impact_wood(r, i) * 0.6
    b = r.uniform(240, 380)
    sheet = modal([b, b * 1.7, b * 2.9, b * 4.1, b * 5.6, b * 7.9], [0.25, 0.2, 0.15, 0.1, 0.06, 0.04], [1, .8, .7, .5, .4, .3], 0.9, r, 0.08)
    # oluklu sac takırdar
    am = 1 + 0.8 * np.sign(np.sin(2 * np.pi * r.uniform(14, 22) * T(0.9))) * np.exp(-T(0.9) / 0.25)
    sheet *= am
    y = pad(y, len(sheet)) + sheet * 0.5
    return norm(trim(room(y, r, 0.22, 1.2)))


def impact_sand(r, i):
    t = T(0.5)
    y = lp(r.standard_normal(len(t)), 350) * np.exp(-t / 0.05) * 2 + thump(0.5, 110, 55, 0.04, r)
    y += bp(r.standard_normal(len(t)), 2000, 7000) * np.exp(-t / 0.12) * 0.12 * np.clip(smooth_noise(len(t), 60, r) + 0.5, 0, 1)
    return norm(trim(room(y, r, 0.15)))


def impact_concrete(r, i):
    t = T(0.5)
    y = thump(0.5, 130, 75, 0.03, r) + hp(r.standard_normal(len(t)), 1500) * np.exp(-t / 0.012) * 0.6
    for k in range(r.integers(5, 12)):  # kırıntı
        add(y, click(0.02, r, 2000, 8000, 0.001), r.uniform(0.01, 0.3) * SR, r.uniform(0.05, 0.2))
    return norm(trim(room(y, r, 0.2, 1.0)))


def impact_steel(r, i):
    b = r.uniform(190, 240)
    fr = [b, b * 2.63, b * 4.9, b * 7.6, b * 11.1, b * 15.3]
    y = modal(fr, [0.7, 0.5, 0.35, 0.22, 0.14, 0.08], [1, .8, .55, .4, .3, .2], 1.4, r, 0.03)
    y += click(1.4, r, 1500, 9000, 0.003) * 1.2 + thump(1.4, 120, 70, 0.03, r) * 0.8
    return norm(trim(room(y, r, 0.25, 1.4)))


def bit(kind):
    """Siperden kopan parçanın yere çarpması."""
    def fn(r, i):
        t = T(0.7)
        y = np.zeros(len(t))
        hits = [0.0] + list(np.cumsum(r.uniform(0.07, 0.16, r.integers(1, 3)) * np.array([1.0, 0.7])[: 1]))
        for k, at in enumerate(hits):
            g = 0.45 ** k
            if kind == "wood":
                b = r.uniform(260, 420); h = modal([b, b * 2.4, b * 4.3, b * 6.8], [0.07, 0.045, 0.03, 0.015], [1, .7, .45, .25], 0.3, r) + click(0.3, r, 900, 5000, 0.003) * 0.7
            elif kind == "sand":
                h = thump(0.3, 105, 55, 0.05, r) + lp(r.standard_normal(int(0.3 * SR)), 500) * np.exp(-T(0.3) / 0.045)
                g *= 0.6 ** k
            elif kind == "tin":
                b = r.uniform(420, 700); h = modal([b, b * 1.63, b * 2.7, b * 4.4, b * 6.1], [0.2, 0.17, 0.12, 0.09, 0.05], [1, .8, .7, .5, .3], 0.55, r, 0.06) * (1 + 0.5 * np.sin(2 * np.pi * r.uniform(16, 26) * T(0.55)))
            elif kind == "metal":
                b = r.uniform(330, 520); h = modal([b, b * 2.76, b * 5.4, b * 8.9], [0.32, 0.2, 0.11, 0.05], [1, .7, .5, .3], 0.6, r) + click(0.6, r, 2000, 9000, 0.003)
            elif kind == "rubber":
                h = thump(0.3, 150, 85, 0.06, r)
            else:
                h = thump(0.25, 210, 120, 0.018, r) + bp(r.standard_normal(int(0.25 * SR)), 1200, 6000) * np.exp(-T(0.25) / 0.012)
            add(y, h, at * SR, g)
        return norm(trim(room(y, r, 0.16, 0.8)), 0.8)
    return fn


def crumble(r, i, full=False):
    """Siperin bir sırası dökülür (full: bölüm bütünüyle çöker): gıcırtı, kopuş, ardı ardına düşen parçalar, akan toprak."""
    d = 2.6 if full else 1.5
    t = T(d)
    y = np.zeros(len(t))
    cr = bp(r.standard_normal(len(t)), 260, 900) * (np.clip(smooth_noise(len(t), 38, r), 0, 1) ** 2) * np.exp(-((t - 0.09) / 0.09) ** 2)      # tahta/sac gerilir
    y += cr * 1.4
    for k in range(26 if full else 11):
        at = 0.10 + r.gamma(2.0, 0.17 if full else 0.11)
        kd = r.choice(["wood", "stone", "sand", "stone", "tin", "sand"])
        h = bit(kd)(r, k)
        add(y, h, at * SR, r.uniform(0.15, 0.6) * np.exp(-at * 0.7))
    e = np.clip((t - 0.08) / 0.12, 0, 1) * np.exp(-np.clip(t - 0.25, 0, None) / (0.6 if full else 0.32))
    y += lp(r.standard_normal(len(t)), 420) * e * (1.5 if full else 0.8)
    y += bp(r.standard_normal(len(t)), 1800, 6500) * e * 0.20 * np.clip(smooth_noise(len(t), 70, r) + 0.55, 0, 1.2)
    if full:
        add(y, thump(1.0, 70, 34, 0.22, r), 0.12 * SR, 2.6); add(y, thump(0.8, 90, 42, 0.12, r), 0.42 * SR, 1.4)
    return norm(trim(room(y, r, 0.24, 1.5)))


def gate_snd(r, i):
    """Geçit: sürgü kalkar, paslı menteşe inler, tekerlek taşta döner, kanat dayanır."""
    d = 1.7
    t = T(d)
    y = np.zeros(len(t))
    add(y, clack(r, 0.8, 1.6, 0.25), 0.0, 0.7); add(y, clack(r, 0.6, 2.0, 0.25), 0.11 * SR, 0.5)
    f = 310 + 90 * np.sin(2 * np.pi * r.uniform(0.7, 1.1) * t + r.uniform(0, 6)) + 60 * smooth_noise(len(t), 9, r)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sq = (np.sin(ph) + 0.6 * np.sin(2.02 * ph) + 0.4 * np.sin(3.1 * ph)) * np.clip(smooth_noise(len(t), 24, r) + 0.25, 0, 1) * np.sin(np.pi * np.clip((t - 0.15) / 1.15, 0, 1)) ** 0.7
    y += bp(sq, 300, 4200) * 0.5
    y += bp(r.standard_normal(len(t)), 250, 1500) * np.clip(np.sin(2 * np.pi * 9 * t) * 0.5 + 0.6, 0, 1) * np.sin(np.pi * np.clip((t - 0.15) / 1.15, 0, 1)) * 0.35
    add(y, impact_wood(r, 1), 1.22 * SR, 0.6)
    return norm(trim(room(y, r, 0.2, 1.0)))


def glass(r, i):
    y = np.zeros(int(1.4 * SR))
    add(y, click(0.05, r, 2500, 12000, 0.002), 0, 2.0)
    for k in range(60):
        at = r.exponential(0.09)
        f = r.uniform(2800, 9500)
        add(y, modal([f, f * 1.6], [0.03, 0.015], [1, .5], 0.08, r), at * SR, r.uniform(0.05, 0.4) * np.exp(-at * 3))
    t = T(1.4)  # alev sarar
    fire = lp(r.standard_normal(len(t)), 1200) * np.clip((t - 0.05) / 0.25, 0, 1) * np.exp(-np.clip(t - 0.4, 0, None) / 0.5) * 0.9
    y += fire
    return norm(trim(room(y, r, 0.2, 1.2)))


def whoosh(r, i):
    d = r.uniform(0.35, 0.5)
    t = T(d)
    nz = r.standard_normal(len(t))
    y = np.zeros(len(t))
    zi = np.zeros(2)
    for s in range(0, len(t), 256):
        c = 400 + 2200 * np.sin(np.pi * s / len(t))
        b, a = biquad_bp(c, 1.4)
        y[s:s + 256], zi = ss.lfilter(b, a, nz[s:s + 256], zi=zi)
    y = lp(y, 4000) * np.sin(np.pi * t / d) ** 2
    return norm(trim(y), 0.8)


def launcher(r, i):
    t = T(1.2)
    y = thump(1.2, 180, 95, 0.05, r) * 1.5 + bp(r.standard_normal(len(t)), 150, 900) * np.exp(-t / 0.03)
    add(y, clack(r, 0.7, 1.2), 0.01 * SR, 0.3)
    return norm(trim(reverb(np.tanh(y), ir(1.5, 1.4, r, STATION), 0.3)))


def mortar(r, i):
    """Havan atışı: bombanın namludan kayışı, borunun içinden gelen boğuk tok gümleme, yerin titremesi."""
    t = T(1.9)
    n = len(t)
    nz = r.standard_normal(n)
    y = np.zeros(n)
    add(y, bp(r.standard_normal(int(0.09 * SR)), 1200, 4200) * np.linspace(0.2, 1, int(0.09 * SR)), 0, 0.1)      # namluya sürtünme
    at = int(0.09 * SR)
    b = np.zeros(n - at); tb = t[: n - at]
    b += thump(len(b) / SR, r.uniform(150, 165), 58, 0.11, r)[: len(b)] * 2.0
    b += bp(nz[at:], 110, 620) * np.exp(-tb / 0.05) * 3.2
    b += lp(nz[at:], 2600) * np.exp(-tb / 0.012) * 1.1
    b += modal([r.uniform(205, 225), 431, 655], [0.16, 0.09, 0.05], [1, 0.5, 0.25], len(b) / SR, r)[: len(b)] * 0.35      # boru çınlaması
    y[at:] += b
    y = np.tanh(y * 1.1)
    return norm(trim(reverb(y, ir(2.2, 2.0, r, STATION, 3000, 700), 0.32)))


def whistle(r, i):
    """Tepeden inen bomba: alçalan, titrek hava ıslığı; düştüğü anda kesilir."""
    d = 0.95
    t = T(d)
    n = len(t)
    f = r.uniform(1500, 1650) * (1.0 - 0.42 * (t / d) ** 1.6) * (1 + 0.004 * np.sin(2 * np.pi * r.uniform(17, 23) * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    air = bp(r.standard_normal(n), 700, 2600)
    y = (np.sin(ph) * 0.35 + np.sin(2 * ph) * 0.06) * (0.7 + 0.3 * smooth_noise(n, 30, r)) + air * 0.55
    y *= (t / d) ** 1.8 * np.clip((d - t) / 0.02, 0, 1)
    return norm(y, 0.7)


def flame(r, i):
    """Alev makinesi: basınçlı püskürtme ve harlı alev; kısa parçalar üst üste binerek süreklileşir."""
    d = 0.75
    n = int(d * SR)
    t = np.arange(n) / SR
    nz = r.standard_normal(n)
    am = 1.0 + 0.45 * smooth_noise(n, 26, r)
    y = lp(nz, 260) * 5.0 * am + bp(nz, 300, 1400) * 1.5 * (1 + 0.5 * smooth_noise(n, 60, r)) + hp(nz, 3000) * 0.16
    y = np.tanh(y * 0.5) * np.minimum(1, t / 0.05) * np.clip((d - t) / 0.3, 0, 1)
    for _ in range(9):
        add(y, lp(click(0.03, r, 500, 3000, 0.004), 3500), r.uniform(0.05, 0.5) * SR, r.uniform(0.1, 0.4))
    return norm(fade(y, 0.02, 0.1), 0.6)


def build(r, i):
    y = np.zeros(int(1.6 * SR))
    at = 0.0
    for k in range(4):
        h = impact_wood(r, i) * 0.6 if r.random() < 0.6 else impact_steel(r, i)[: int(0.4 * SR)] * 0.4
        add(y, h, at * SR)
        at += r.uniform(0.28, 0.36)
    return norm(trim(y))


def horn(r, i):
    """Dizel lokomotif düdüğü: beş borulu akor, nefesli giriş, yankı."""
    d = 3.0
    t = T(d)
    y = np.zeros(len(t))
    for f in [311.1, 370.0, 440.0, 523.3, 622.3]:
        f *= 1 + r.uniform(-0.004, 0.004)
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.002 * np.sin(2 * np.pi * 4.5 * t))) / SR
        saw = sum(np.sin(k * ph) / k for k in range(1, 12))
        y += saw
    y = lp(y, 3500) + bp(r.standard_normal(len(t)), 800, 4000) * 0.15
    e = env_pts(len(t), [(0, 0), (0.12, 0.8), (0.25, 1), (2.4, 0.95), (2.7, 0)])
    y = np.tanh(y * e * 0.5)
    return norm(trim(reverb(y, ir(4.5, 4.0, r, STATION + [(1.3, 0.2, 800), (1.9, 0.12, 700)], 3000, 800), 0.5)))


def thunder(r, i):
    d = 7.0
    t = T(d)
    nz = r.standard_normal(len(t))
    e = np.zeros(len(t))
    at = r.uniform(0.0, 0.2)
    for k in range(r.integers(5, 10)):  # şimşeğin parçaları farklı uzaklıklardan gelir
        g = r.uniform(0.3, 1.0) * np.exp(-at * 0.25)
        e += g * np.clip((t - at) / 0.05, 0, 1) * np.exp(-np.clip(t - at, 0, None) / r.uniform(0.4, 1.4))
        at += r.exponential(0.5)
    y = lp(nz, 260) * e * 2.5 + lp(nz, 1600) * e ** 2 * 0.6
    if r.random() < 0.6:  # yakın çatlak
        add(y, hp(click(0.3, r, 300, 9000, 0.03), 200), 0, 1.0)
    return norm(trim(reverb(np.tanh(y), ir(3, 3, r, STATION, 1500, 500), 0.4)))


def power_down(r, i):
    d = 2.6
    t = T(d)
    f = 50 * np.clip(1 - (t / d) ** 1.5, 0.05, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(np.sin(k * ph) / k ** 0.7 for k in (1, 2, 3, 5, 7)) * (1 - t / d) ** 1.4 * 0.4
    y += bp(r.standard_normal(len(t)), 3000, 8000) * np.exp(-t / 0.4) * 0.05
    add(y, clack(r, 1.0, 2.2, 0.3), 0, 1.2)  # röle düşer
    for k in range(3):
        add(y, click(0.02, r, 2000, 9000, 0.001), r.uniform(0.1, 0.6) * SR, 0.6)  # kıvılcım çıtırtısı
    return norm(trim(room(y, r, 0.2, 1.2)))


def scrap(r, i):
    y = np.zeros(int(0.8 * SR))
    for k in range(r.integers(4, 7)):
        add(y, clack(r, 0.9, r.uniform(0.6, 1.4), 0.2), r.uniform(0, 0.35) * SR, r.uniform(0.3, 0.8))
    return norm(trim(room(y, r, 0.15)), 0.8)


def radio(r, i):
    d = 1.2
    t = T(d)
    y = bp(r.standard_normal(len(t)), 900, 3500) * 0.5 * (0.6 + 0.4 * np.clip(smooth_noise(len(t), 30, r), 0, 1))
    for k in range(3):  # yarım cümle hışırtısı
        at = r.uniform(0.2, 0.8)
        v = voice(r, 0.18, [(0, 160), (1, 140)], [(0, "a"), (0.5, "e"), (1, "o")], rough=0.1, breath=0.2, scale=1.1, tone=3000)
        add(y, bp(v, 400, 2800), at * SR, 0.6)
    add(y, modal([1200], [0.06], [1], 0.1, r), 0, 0.4)  # bip
    return norm(trim(np.tanh(y * 2)), 0.7)


def crawl(r, i):
    d = r.uniform(0.6, 0.9)
    t = T(d)
    y = scrape(d, r, 300, 2500) * 1.5 + lp(r.standard_normal(len(t)), 200) * np.sin(np.pi * t / d) * 0.5
    add(y, thump(0.2, 110, 60, 0.03, r), 0, 0.7)
    return norm(trim(y), 0.8)


def climb(r, i):
    y = np.zeros(int(0.9 * SR))
    for k in range(r.integers(4, 8)):  # tel örgü sarsılır
        add(y, modal([r.uniform(600, 900), 1800, 3300], [0.08, 0.05, 0.03], [1, .6, .4], 0.2, r) + click(0.2, r, 1500, 7000, 0.003),
            r.uniform(0, 0.5) * SR, r.uniform(0.3, 0.8))
    return norm(trim(room(y, r, 0.2)), 0.8)


def sounds_world():
    variants("explosion", 2, lambda r, i: explosion(r, i, True))
    variants("explosion_small", 3, lambda r, i: explosion(r, i, False))
    variants("bloat", 2, bloat)
    variants("impact_hurda", 4, impact_scrap)
    variants("impact_tahta", 4, impact_wood)
    variants("impact_kum", 3, impact_sand)
    variants("impact_beton", 3, impact_concrete)
    variants("impact_celik", 3, impact_steel)
    for k in ("wood", "sand", "tin", "metal", "rubber", "stone"):
        variants("bit_" + k, 3, bit(k))
    variants("crumble", 4, crumble)
    variants("collapse", 2, lambda r, i: crumble(r, i, True))
    variants("gate", 2, gate_snd)
    variants("glass", 2, glass)
    variants("throw", 2, whoosh)
    variants("thump", 2, launcher)
    variants("mortar", 2, mortar)
    variants("whistle", 2, whistle)
    variants("flame", 3, flame)
    variants("build", 2, build)
    variants("horn", 1, horn)
    variants("thunder", 3, thunder)
    variants("power_down", 1, power_down)
    variants("scrap", 2, scrap)
    variants("radio", 2, radio)
    variants("crawl", 3, crawl)
    variants("climb", 2, climb)


# ------------------------------------------------------------------ döngüler (dikişsiz)
def circ(x, fn, sr=SR):
    """Frekans alanında süz: sonuç tam periyodik (döngü dikişi yok)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    return np.fft.irfft(X * fn(np.maximum(f, 1e-3)), len(x))


def lfo_circ(n, cycles_list, rng):
    t = np.arange(n) / n
    return sum(rng.uniform(0.3, 1) * np.sin(2 * np.pi * c * t + rng.uniform(0, 6.28)) for c in cycles_list)


def fold(buf, L):
    out = buf[:L].copy()
    k = L
    while k < len(buf):
        seg = buf[k:k + L]
        out[: len(seg)] += seg
        k += L
    return out


def far(x, r, f=1200, wet=0.7, rt=2.8):
    return reverb(lp(x, f), ir(rt, rt, r, STATION, 1500, 600), wet)


def amb_night(r):
    sr = 32000
    L = 64 * sr
    n = L
    nz = r.standard_normal(n)
    gust = 0.62 + 0.38 * np.tanh(0.6 * lfo_circ(n, [1, 2, 3, 5], r))
    wind = circ(nz, lambda f: 1 / (1 + (f / 260) ** 2) / np.sqrt(1 + (30 / f) ** 4), sr) * gust
    whistle = circ(r.standard_normal(n), lambda f: np.exp(-((f - 880) / 60) ** 2) + 0.6 * np.exp(-((f - 1320) / 50) ** 2), sr) \
        * np.clip(lfo_circ(n, [2, 3, 7], r), 0, None) * 0.25
    sea = circ(r.standard_normal(n), lambda f: 1 / (1 + (f / 500) ** 2) / (1 + (60 / f) ** 2), sr) \
        * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * np.arange(n) / n) ** 2) * 0.25
    y = norm(wind, 0.35) + norm(whistle, 0.05) + norm(sea, 0.06)
    ev = np.zeros(L + 6 * sr)
    # olayları 44.1k üret, 32k'ya indir
    def place(x, at, g):
        xs = ss.resample_poly(x, 320, 441)
        add(ev, xs, at * sr, g)
    for k in range(5):  # uzak silah sesi seri halinde
        at = r.uniform(0, 60)
        for b in range(r.integers(1, 6)):
            place(far(gun(r, 0.5, 0.003, 0.03, 90, 0, 1.5, 0.1, [], 1.0)[: int(0.4 * SR)], r, 900, 1.0, 3.0), at + b * r.uniform(0.09, 0.2), 0.05)
    place(far(explosion(r, 0, False), r, 400, 0.9, 3.5), r.uniform(10, 50), 0.07)
    for k in range(6):  # uzak inlemeler
        place(far(moan(r, 0), r, 900, 0.8), r.uniform(0, 62), r.uniform(0.04, 0.08))
    for k in range(2):  # sokak köpekleri
        at = r.uniform(0, 60)
        for b in range(r.integers(2, 5)):
            place(far(bark(r), r, 1600, 0.8, 2.2), at + b * r.uniform(0.35, 0.6), 0.05)
    # uzak siren
    t = T(9)
    f = 750 + 450 * np.sin(2 * np.pi * t / 4.5 - 1.5)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sir = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.sin(np.pi * t / 9) ** 2
    place(far(sir, r, 1400, 0.9, 3.5), r.uniform(5, 50), 0.01)
    for k in range(5):  # gar çatısı gıcırdar
        d = r.uniform(0.4, 1.0)
        tt = T(d)
        ff = r.uniform(300, 700) * (1 + 0.3 * np.sin(np.pi * tt / d))
        sq = np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.sin(np.pi * tt / d) * (0.5 + 0.5 * np.clip(smooth_noise(len(tt), 40, r), 0, 1))
        place(far(bp(sq, 250, 2500), r, 2500, 0.5, 2.0), r.uniform(0, 63), 0.03)
    y = y + fold(ev, L)
    save_ogg("amb_night", norm(y, 0.7), sr, 3)
    print("amb_night")


def _bell(r, f0, d=4.0):
    """Dövme çan: uyumsuz tınılar, tizler çabuk söner, hafif vuru."""
    t = T(d)
    y = np.zeros(len(t))
    for k, (q, g, tau) in enumerate([(0.5, 0.5, 2.4), (1.0, 1.0, 1.8), (1.19, 0.7, 1.3), (1.5, 0.4, 1.0), (2.0, 0.6, 0.8), (2.74, 0.3, 0.45), (3.76, 0.2, 0.25)]):
        y += g * np.exp(-t / tau) * (np.sin(2 * np.pi * f0 * q * t + k) + 0.4 * np.sin(2 * np.pi * f0 * q * 1.003 * t))
    return y * np.minimum(1, t / 0.002) * 0.3


def _sheet(r, d=0.5):
    """Rüzgârda oluklu sacın takırtısı."""
    t = T(d)
    y = np.zeros(len(t))
    for k in range(r.integers(2, 6)):
        n = r.standard_normal(int(0.09 * SR)) * np.exp(-T(0.09) / r.uniform(0.008, 0.025))
        f = r.uniform(260, 900)
        add(y, bp(n, f, f * 2.6), r.uniform(0, d * 0.7) * SR, r.uniform(0.3, 1.0))
    return y


def _creak(r, a, b, d):
    tt = T(d)
    ff = r.uniform(a, b) * (1 + 0.25 * np.sin(np.pi * tt / d))
    sq = ss.sawtooth(2 * np.pi * np.cumsum(ff) / SR) * np.sin(np.pi * tt / d) * np.clip(smooth_noise(len(tt), 30, r), 0, 1)
    return bp(sq, a, b * 4)


def _amb_place(r, name, wind_f, wind_g, sea_g, events):
    """Alan ortamı: rüzgâr + (limanda) dalga + olaylar; 64 sn dikişsiz döngü."""
    sr = 32000
    n = L = 64 * sr
    gust = 0.6 + 0.4 * np.tanh(0.7 * lfo_circ(n, [1, 2, 3, 5], r))
    y = norm(circ(r.standard_normal(n), lambda f: 1 / (1 + (f / wind_f) ** 2) / np.sqrt(1 + (30 / f) ** 4), sr) * gust, wind_g)
    if sea_g > 0:
        ph = 2 * np.pi * np.arange(n) / n
        swell = (0.5 + 0.5 * np.sin(9 * ph + 0.8 * np.sin(2 * ph))) ** 2.2
        lap = (0.5 + 0.5 * np.sin(23 * ph + 1.5 * np.sin(3 * ph))) ** 5
        y += norm(circ(r.standard_normal(n), lambda f: 1 / (1 + (f / 420) ** 2) / (1 + (55 / f) ** 2), sr) * (0.18 + swell), sea_g)
        y += norm(circ(r.standard_normal(n), lambda f: np.exp(-((f - 1500) / 1100) ** 2), sr) * (0.05 + swell * 0.6 + lap), sea_g * 0.32)      # köpük ve rıhtıma çarpan su
    ev = np.zeros(L + 8 * sr)

    def place(x, at, g):
        add(ev, ss.resample_poly(x, 320, 441), at * sr, g)
    events(place)
    for k in range(6):
        place(far(moan(r, 0), r, 900, 0.8), r.uniform(0, 62), r.uniform(0.04, 0.08))
    y = y + fold(ev, L)
    save_ogg(name, norm(y, 0.7), sr, 3)
    print(name)


def amb_day(r):
    sr = 32000
    L = 64 * sr
    n = L
    sea = circ(r.standard_normal(n), lambda f: 1 / (1 + (f / 700) ** 2) / (1 + (50 / f) ** 2), sr)
    swell = 0.35 + 0.65 * np.sin(np.pi * (np.arange(n) / n * 8 + 0.1 * lfo_circ(n, [1, 2], r))) ** 4
    wind = circ(r.standard_normal(n), lambda f: 1 / (1 + (f / 220) ** 2) / np.sqrt(1 + (30 / f) ** 4), sr) * (0.6 + 0.4 * np.tanh(lfo_circ(n, [1, 3], r)))
    y = norm(sea * swell, 0.3) + norm(wind, 0.15)
    ev = np.zeros(L + 6 * sr)

    def place(x, at, g):
        add(ev, ss.resample_poly(x, 320, 441), at * sr, g)
    for k in range(9):  # martılar
        at = r.uniform(0, 62)
        for b in range(r.integers(1, 5)):
            place(far(gull(r), r, 5000, 0.5, 2.0), at + b * r.uniform(0.3, 0.5), r.uniform(0.05, 0.12))
    # uzak vapur düdüğü
    t = T(4)
    ph = 2 * np.pi * np.cumsum(np.full(len(t), 110.0)) / SR
    sh = sum(np.sin(k * ph) / k for k in range(1, 9)) * env_pts(len(t), [(0, 0), (0.3, 1), (3.3, 1), (4, 0)])
    place(far(sh, r, 900, 0.9, 4.0), r.uniform(10, 40), 0.06)
    for k in range(4):  # ekip çalışıyor: uzaktan çekiç
        at = r.uniform(0, 60)
        for b in range(r.integers(2, 6)):
            place(far(impact_wood(r, 0), r, 3000, 0.6, 1.5), at + b * r.uniform(0.4, 0.7), 0.04)
    y = y + fold(ev, L)
    save_ogg("amb_day", norm(y, 0.7), sr, 3)
    print("amb_day")


def rain(r):
    sr = 32000
    L = 24 * sr
    hiss = circ(r.standard_normal(L), lambda f: 1 / np.sqrt(1 + (f / 5000) ** 2) / (1 + (300 / f) ** 2), sr)
    hiss *= 1 + 0.15 * lfo_circ(L, [1, 2, 3], r)
    drops_ = np.zeros(L + sr)
    k = 9000
    pos = r.integers(0, L, k)
    amp = r.pareto(2.5, k) * 0.15
    np.add.at(drops_, pos, amp * r.choice([-1, 1], k))
    dr = circ(fold(drops_, L), lambda f: np.exp(-((np.log(f) - np.log(3000)) / 0.9) ** 2), sr)
    tin = np.zeros(L + sr)  # sac üstüne damla
    for p in r.integers(0, L, 260):
        f = r.uniform(900, 3000)
        tt = np.arange(int(0.05 * sr)) / sr
        add(tin, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012), p, r.uniform(0.02, 0.1))
    y = norm(hiss, 0.3) + norm(dr, 0.35) + fold(tin, L) * 0.5
    save_ogg("rain", norm(y, 0.7), sr, 3)
    print("rain")


def storm(r):
    sr = 32000
    L = 24 * sr
    nz = r.standard_normal(L)
    g = 0.5 + 0.5 * np.tanh(lfo_circ(L, [1, 2, 3, 5], r) * 1.4)
    y = circ(nz, lambda f: 1 / (1 + (f / 400) ** 2) / np.sqrt(1 + (40 / f) ** 4), sr) * g
    howl = circ(r.standard_normal(L), lambda f: np.exp(-((f - 520) / 40) ** 2) + np.exp(-((f - 780) / 30) ** 2), sr) * g ** 2
    y = norm(y, 0.5) + norm(howl, 0.12)
    save_ogg("storm", norm(y, 0.7), sr, 3)
    print("storm")


def train_idle(r):
    sr = 32000
    L = 8 * sr
    t = np.arange(L) / sr
    f = 30.0  # 8 sn'de tam döngü: 240 devir
    ph = 2 * np.pi * f * t
    y = sum(np.sin(k * ph + r.uniform(0, 6)) / k for k in range(1, 14)) * (1 + 0.3 * np.sin(ph / 2))
    y = circ(y, lambda fr: 1 / (1 + (fr / 300) ** 2), sr) + circ(r.standard_normal(L), lambda fr: 1 / (1 + (fr / 900) ** 2), sr) * 0.4 * (1 + np.sin(ph))
    save_ogg("train_idle", norm(y, 0.6), sr, 3)
    print("train_idle")


def train_depart(r):
    d = 12.0
    t = T(d)
    rpm = 30 + 22 * np.clip((t - 1.5) / 4, 0, 1)
    ph = 2 * np.pi * np.cumsum(rpm) / SR
    eng = sum(np.sin(k * ph) / k for k in range(1, 14)) * (1 + 0.3 * np.sin(ph / 2))
    eng = lp(eng, 400) * env_pts(len(t), [(0, 0.5), (2, 0.8), (6, 1), (12, 0.6)])
    y = eng * 0.8 + lp(r.standard_normal(len(t)), 900) * 0.15
    # tekerlek: ray eklerinde tak-tak, giderek hızlanır
    v = np.clip((t - 2.0) / 10, 0, 1) ** 1.3 * 9 + 0.01
    pos = np.cumsum(v) / SR
    joints = np.where(np.diff(np.floor(pos / 2.2)) > 0)[0]
    for j in joints:
        for o in (0.0, 0.11 / max(0.4, v[j] / 3)):
            add(y, clack(r, 0.6, 2.2, 0.15) + thump(0.15, 90, 50, 0.02, r), j + o * SR, 0.4)
    hr = horn(r, 0)
    add(y, hr, 0.4 * SR, 0.8)
    y = reverb(y, ir(2.5, 2.5, r, STATION, 2500, 700), 0.3)
    save("train_depart", norm(fade(pad(y, int(d * SR)), 0.01, 2.5)), i=1)
    print("train_depart")


# ------------------------------------------------------------------ müzik (üç katman, eş uzunluk)
BPM = 72
BEAT = 60 / BPM
BARS = 20
MLEN = BARS * 4 * BEAT  # 66.7 sn


def nf(m):
    return 440 * 2 ** ((m - 69) / 12)


def stereo_rev(x, r, rt=3.5, wet=0.45, sr=SR):
    out = []
    for c in range(2):
        out.append(reverb(x, ir(rt, rt, r, (), 3000, 900), wet))
    n = max(len(o) for o in out)
    return np.stack([pad(o, n) for o in out], 1)


def piano(r, m, d=5.0):
    f = nf(m)
    t = T(d)
    y = np.zeros(len(t))
    for s in (-0.6, 0, 0.7):  # üç tel
        fs = f * 2 ** (s / 1200)
        for k in range(1, 14):
            fk = k * fs * np.sqrt(1 + 0.0004 * k * k)
            y += np.sin(2 * np.pi * fk * t) / k ** 1.3 * np.exp(-t * (0.5 + 0.35 * k)) * (1 if k < 9 else 0.4)
    y += lp(click(d, r, 200, 3000, 0.004), 2000) * 0.5
    return y * np.minimum(1, t / 0.003)


def saw_pad(freqs, t, r, cut, det=0.006):
    y = np.zeros(len(t))
    for f in freqs:
        for dd in (-det, 0, det * 0.7):
            ph = 2 * np.pi * np.cumsum(np.full(len(t), f * (1 + dd))) / SR + r.uniform(0, 6)
            y += sum(np.sin(k * ph) / k for k in range(1, 10))
    return lp(y, cut)


def music(r):
    L = int(MLEN * SR)
    tail = int(8 * SR)
    N = L + tail
    t = np.arange(N) / SR
    bar = 4 * BEAT
    # akorlar: Re minör frigyen; 4 ölçü her biri
    prog = [(38, 45), (38, 45), (34, 41), (39, 46), (38, 45)]  # D, D, Bb, Eb, D (kök, beşli)
    # --- katman 1: drone + piyano ---
    drone = np.zeros(N)
    for ci, (a, b) in enumerate(prog):
        s0 = ci * 4 * bar
        seg_t = T(4 * bar + 3)
        e = np.minimum(1, seg_t / 2.5) * np.minimum(1, np.clip(4 * bar + 3 - seg_t, 0, None) / 3)
        cut = 500 + 300 * np.sin(np.pi * seg_t / (4 * bar))
        tone = saw_pad([nf(a - 12), nf(a), nf(b)], seg_t, r, 700) * e
        add(drone, lp(tone, 420) * 0.25, s0 * SR)
    for k in range(BARS // 2):
        at = (k * 2 + r.choice([0, 0.5, 1])) * bar
        ch = prog[min(4, int(at / (4 * bar)))]
        m = ch[0] + 24 + int(r.choice([0, 3, 7, 1, 12]))
        add(drone, piano(r, m), at * SR, 0.18 * r.uniform(0.6, 1))
    s1 = stereo_rev(drone, r, 4.0, 0.5)
    # --- katman 2: nabız (kalp atışı davul, alçak ostinato, metal tik) ---
    pulse = np.zeros(N)
    for b in range(BARS * 4):
        at = b * BEAT
        add(pulse, thump(0.5, 95, 48, 0.09, r) + lp(click(0.5, r, 60, 400, 0.03), 300), at * SR, 0.7)
        add(pulse, thump(0.4, 85, 45, 0.07, r), (at + BEAT * 0.32) * SR, 0.45)
        for e8 in range(2):
            g = 0.06 if e8 == 0 else 0.1
            add(pulse, click(0.05, r, 4000, 11000, 0.0025) + modal([r.uniform(2900, 3900)], [0.006], [0.3], 0.05, r),
                (at + e8 * BEAT / 2 + r.uniform(0, 0.012)) * SR, g * 0.5)
    bass = np.zeros(N)
    pat = [0, 0, 1, 0, 0, 0, 3, 1]
    for b in range(BARS * 8):
        at = b * BEAT / 2
        ch = prog[min(4, int(at / (4 * bar)))]
        f = nf(ch[0] - 12 + pat[b % 8])
        tt = T(BEAT / 2)
        ph = 2 * np.pi * f * tt
        note = sum(np.sin(k * ph) / k for k in range(1, 8)) * np.exp(-tt / 0.18) * np.minimum(1, tt / 0.005)
        add(bass, lp(note, 500), at * SR, 0.3)
    s2 = stereo_rev(pulse + bass, r, 2.2, 0.25)
    # --- katman 3: gerilim (yüksek yaylı küme, tremolo, glissando çığlıklar) ---
    st = np.zeros(N)
    trem = 0.55 + 0.45 * np.sin(2 * np.pi * 11.5 * t) ** 2
    for ci, (a, b) in enumerate(prog):
        s0 = ci * 4 * bar
        seg_t = T(4 * bar + 2)
        e = np.clip(seg_t / (4 * bar), 0, 1) ** 1.5 * np.minimum(1, np.clip(4 * bar + 2 - seg_t, 0, None) / 1.5)
        cl = saw_pad([nf(a + 24), nf(a + 25), nf(b + 24), nf(a + 36)], seg_t, r, 4500, 0.004)
        add(st, hp(cl, 500) * e * 0.12, s0 * SR)
    st *= trem
    for k in range(5):  # yükselen glissando
        at = r.uniform(0, MLEN - 4)
        tt = T(3.5)
        f = nf(r.choice([74, 77, 79])) * 2 ** (tt / 3.5 * r.uniform(0.6, 1.2))
        ph = 2 * np.pi * np.cumsum(f) / SR
        gl = sum(np.sin(k * ph) / k for k in range(1, 8)) * np.sin(np.pi * tt / 3.5) ** 2 * (1 + 0.05 * np.sin(2 * np.pi * 6 * tt))
        add(st, lp(gl, 5000), at * SR, 0.05)
    s3 = stereo_rev(st, r, 3.0, 0.5)
    for name, s in (("mus_drone", s1), ("mus_pulse", s2), ("mus_tension", s3)):
        s = pad2(s, N + int(5 * SR))
        loop = s[:L].copy()
        k = L
        while k < len(s):
            seg = s[k:k + L]
            loop[: len(seg)] += seg
            k += L
        save_ogg(name, loop / max(1e-9, np.abs(loop).max()) * 0.8, SR, 4)
        print(name)


def pad2(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros((n - len(x), x.shape[1]))])


def main():
    if os.path.exists(os.path.join(OUT, "sfx.json")):
        MANIFEST.update(json.load(open(os.path.join(OUT, "sfx.json"))))
    sounds_guns()
    sounds_mech()
    sounds_impacts()
    sounds_voices()
    sounds_world()
    for nm, fn in (("train_depart", train_depart),):
        if not ONLY or nm in ONLY:
            fn(R(77))
    for nm, fn in (("amb_night", amb_night), ("amb_day", amb_day), ("rain", rain), ("storm", storm), ("train_idle", train_idle)):
        if not ONLY or nm in ONLY:
            fn(R(len(nm) * 101))
    if not ONLY or "music" in ONLY:
        music(R(2024))
    json.dump(MANIFEST, open(os.path.join(OUT, "sfx.json"), "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
