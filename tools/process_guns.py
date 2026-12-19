"""Gerçek silah kayıtlarından oyun sesleri: The Free Firearm Sound Library (CC0, Ben Jaszczak ve ark.)
atış poligonu kayıtları + CC0 mekanik ve kovan sesleri (standoff/zombie-survival, Freesound CC0 kesitleri).

Her "Prepared SFX" dosyasında birkaç atış var: zarf ile atış başları bulunur, her atış kuyruğuyla
kesilir, 70 Hz altı kesilir, tepe -1 dBFS'e getirilir, kuyruk doğal sönümle kısaltılır, mono 44.1 kHz WAV.

Kullanım: python3 tools/process_guns.py KAYNAK_KLASÖRÜ   (gunsrc: FreeFirearmsSFXLibrary/, standoff-zs/)
"""
import json, os, subprocess, sys, tempfile
import numpy as np
from scipy.signal import butter, sosfiltfilt
from scipy.io import wavfile

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")
SR = 44100
FF = os.path.join(SRC, "FreeFirearmsSFXLibrary", "repo")
PREP = os.path.join(FF, "Prepared SFX")
MAST = os.path.join(FF, "Master Tracks")
ZS = os.path.join(SRC, "standoff-zs", "repo", "public", "games", "zombie-survival", "sfx")


def load(path):
    """Herhangi bir ses dosyası -> mono float32, 44.1 kHz (ffmpeg ile)."""
    with tempfile.TemporaryDirectory() as td:
        t = os.path.join(td, "a.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_f32le", t], check=True)
        sr, x = wavfile.read(t)
    return x.astype(np.float32)


def hp(x, f=70.0):
    return sosfiltfilt(butter(2, f, "hp", fs=SR, output="sos"), x).astype(np.float32)


def env(x, ms=2.0):
    n = max(1, int(SR * ms / 1000))
    return np.convolve(np.abs(x), np.ones(n) / n, mode="same")


def onsets(x, rel=0.35, gap=0.09):
    """Atış başları: zarf tepe değerinin rel katını aşan ve öncesi sessiz olan noktalar."""
    e = env(x)
    th = e.max() * rel
    idx = []
    i = 0
    g = int(gap * SR)
    while i < len(e):
        if e[i] > th:
            # başlangıcı geri sar: zarfın %5'ine indiği yer
            j = i
            while j > 0 and e[j] > th * 0.12 and i - j < int(0.01 * SR):
                j -= 1
            idx.append(j)
            i += g
        else:
            i += 1
    return idx


def shape(seg, length, fade_frac=0.55, pre=0.004):
    seg = seg[: int(length * SR)].copy()
    n = len(seg)
    k = int(n * fade_frac)
    if k > 0:
        t = np.linspace(0, 1, k)
        seg[n - k:] *= (1 - t) ** 2.2   # doğal kuyruk gibi yumuşak bitiş
    a = int(pre * SR)
    seg[:a] *= np.linspace(0, 1, a) if a > 0 else 1
    return seg


def norm(x, peak_db=-1.0, drive=1.4):
    x = x / (np.abs(x).max() + 1e-9)
    # yumuşak doyum: yakın mikrofonun birkaç ms'lik kırpılmasını yuvarlar, gövdeyi öne çıkarır
    x = np.tanh(x * drive) / np.tanh(drive)
    return (x * 10 ** (peak_db / 20)).astype(np.float32)


def takes(path, length, rel=0.35, gap=0.09, last_of_burst=False, hpf=70.0):
    x = hp(load(path), hpf)
    on = onsets(x, rel, gap)
    out = []
    for k, s in enumerate(on):
        if last_of_burst and k + 1 < len(on) and on[k + 1] - s < int(0.25 * SR):
            continue
        nxt = on[k + 1] if k + 1 < len(on) else len(x)
        seg = x[s: min(nxt - int(0.01 * SR), s + int(length * SR))]
        if len(seg) < int(0.12 * SR):
            continue
        out.append(seg)
    return out


def write(name, i, x):
    y = np.clip(x, -1, 1)
    wavfile.write(os.path.join(OUT, "%s_%d.wav" % (name, i + 1)), SR, (y * 32767).astype(np.int16))


def pick(cands, n):
    """En güçlü (en dolgun gövdeli) n çekimi seç; çeşitlilik için farklı dosyalardan sırayla al."""
    scored = []
    for fi, lst in enumerate(cands):
        for t in lst:
            body = np.sqrt(np.mean(t[: int(0.12 * SR)] ** 2)) / (np.abs(t).max() + 1e-9)
            scored.append((fi, body, t))
    res = []
    used = set()
    for fi in range(len(cands)):
        best = sorted([s for s in scored if s[0] == fi], key=lambda s: -s[1])
        for s in best[:max(1, n // len(cands) + 1)]:
            if len(res) < n and id(s[2]) not in used:
                res.append(s[2]); used.add(id(s[2]))
    for s in sorted(scored, key=lambda s: -s[1]):
        if len(res) >= n:
            break
        if id(s[2]) not in used:
            res.append(s[2]); used.add(id(s[2]))
    return res[:n]


def gun(name, files, n, length, fade=0.55, drive=1.4, **kw):
    cands = [takes(os.path.join(PREP, f), length, **kw) for f in files]
    got = pick([c for c in cands if c], n)
    for i, t in enumerate(got):
        write(name, i, norm(shape(t, length, fade), drive=drive))
    print(name, len(got), "/", n, [len(c) for c in cands])
    return len(got)


def foley(name, paths, length=None, peak=-3.0, hpf=90.0, trim=True):
    k = 0
    for p in paths:
        x = hp(load(p), hpf)
        if trim:
            e = env(x, 5)
            on = np.where(e > e.max() * 0.04)[0]
            if len(on):
                x = x[max(0, on[0] - int(0.01 * SR)): on[-1] + int(0.06 * SR)]
        if length:
            x = shape(x, length, 0.3, 0.002)
        write(name, k, norm(x, peak, 1.0))
        k += 1
    print(name, k)
    return k


counts = {}
# --- atışlar
counts["rifle"] = gun("rifle", ["AK-47/C_28P.wav", "AK-47/C_31P.wav"], 4, 1.5)
counts["rifle2"] = gun("rifle2", ["SKS/U_14P.wav", "SKS/U_19P.wav"], 3, 1.5)
counts["smg"] = gun("smg", ["PPSh/P_34P.wav", "Carl Gustav M45/G_31P.wav", "PPSh/P_30P.wav"], 3, 0.75, fade=0.7, gap=0.05)
counts["mg"] = gun("mg", ["AK-47/C_29P.wav", "AK-47/C_34P.wav", "AK-47/C_27P.wav"], 3, 1.0, fade=0.6, gap=0.05, last_of_burst=True, drive=1.8, hpf=55.0)
counts["shotgun"] = gun("shotgun", ["Nova/O_21P.wav", "Nova/O_17P.wav", "Model 12/K_22P.wav"], 3, 1.9, fade=0.6, drive=1.6, hpf=60.0)
counts["sniper"] = gun("sniper", ["Mosin Nagant/M_21P.wav", "Mosin Nagant/M_26P.wav"], 2, 2.4, fade=0.6, drive=1.5, hpf=55.0)
# --- mekanik (192 kHz stüdyo kayıtları + CC0 foley)
counts["reload"] = foley("reload", [os.path.join(ZS, "rifle-mag-out.mp3"), os.path.join(ZS, "rifle-mag-in.mp3")], peak=-4.0)
counts["reload_done"] = foley("reload_done", [os.path.join(ZS, "rifle-bolt-forward.mp3"), os.path.join(ZS, "ak-bolt-forward.mp3")], peak=-4.0)
counts["pump"] = foley("pump", [os.path.join(ZS, "pump-back-1.mp3"), os.path.join(ZS, "pump-forward-1.mp3")], peak=-3.0)
counts["bolt"] = foley("bolt", [os.path.join(ZS, "rifle-bolt-back.mp3"), os.path.join(ZS, "rifle-bolt-forward.mp3")], peak=-4.0)
counts["dry"] = foley("dry", [os.path.join(ZS, "dry-click.mp3"), os.path.join(ZS, "dry-click.mp3")], peak=-6.0, hpf=200.0)
counts["casing"] = foley("casing", [os.path.join(ZS, "brass-%d.mp3" % i) for i in (1, 2, 3, 4, 1, 3)], peak=-6.0, hpf=400.0)
counts["shell"] = foley("shell", [os.path.join(ZS, "hull-%d.mp3" % i) for i in (1, 2, 1)], peak=-6.0, hpf=200.0)

man_p = os.path.join(OUT, "sfx.json")
man = json.load(open(man_p))
for k, v in counts.items():
    if v > 0:
        man["one"][k] = v
json.dump(man, open(man_p, "w"), indent=1)
print("ok")
