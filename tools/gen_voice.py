"""Konuşmaların sesi. scripts/radio.gd ve scripts/story_text.gd içindeki satırları okur; kişilerin sesi ve oyunculuğu
tools/voice_cast.py'dedir. İki adım:

  python tools/gen_voice.py --fetch [--lang tr,en] [--only n1_0,st_op1_0] [--seed 1000]
      satırları ElevenLabs'ten (eleven_v4) alır, temiz okumayı tools/voice_raw/<dil>/<konuşma>_<sıra>.ogg olarak saklar (kredi harcar).
      Anahtar kodda yoktur: ortam ELEVENLABS_API_KEY verirse o kullanılır, yoksa isteğe bulut ortamının ağ sırrı eklenir.
  python tools/gen_voice.py [--lang tr,en] [--only ...]
      saklanan okumalara telsiz, peron ya da yakın anlatı süzgecini uygular (kredi harcamaz): assets/voice/<dil>/<konuşma>_<sıra>.ogg

Var olan okumanın üstüne yalnız --only ile yazılır. Bir satırın yazısı değişirse sesi yeniden alınmalıdır.
"""
import argparse, io, json, os, re, sys, zlib
import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from voice_cast import ACT, CAST, IPA, PEOPLE  # noqa: E402

RAW = os.path.join(HERE, "voice_raw")
SR = 24000      # telsiz; yanımızdaki ve anlatan ses 44,1 kHz kalır (main ayarlar)


def lines():
    return parse("radio.gd", ["CONV", "EVENT"]) + parse("story_text.gd", ["LINES"])


def parse(f, tables):
    s = open(os.path.join(ROOT, "scripts", f), encoding="utf-8").read()
    who = dict(re.findall(r'^const (\w) := "(\w+)"', s, re.M))
    cut = lambda n: s[s.index("const %s := {" % n):s.index("\n}\n", s.index("const %s := {" % n))]
    body = "\n\t#\n".join(cut(n).split("\n", 1)[1] for n in tables)
    out = []
    for m in re.finditer(r'^\t"(\w+)": \[(.*?)\](?:,|)$(?=\n\t"|\n\t#|\Z)', body, re.M | re.S):
        for i, q in enumerate(re.finditer(r'\[(?:"(\w+)"|(\w)), "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)"\]', m.group(2))):
            out.append((m.group(1), i, q.group(1) or who[q.group(2)], q.group(3), q.group(4)))
    return out


def fetch(text, lang, who, key, seed):
    import urllib.request
    vid, stab, act = PEOPLE[CAST[who][0]]
    if lang == "en":
        text = re.sub("|".join(sorted(IPA, key=len, reverse=True)), lambda m: "/%s/" % IPA[m.group(0)], text)
    body = {"text": "[%s] %s" % (ACT.get(key, act), text), "model_id": "eleven_v4", "language_code": lang, "seed": seed, "voice_settings": {"stability": stab, "similarity_boost": 0.8}}
    h = {"Content-Type": "application/json", "User-Agent": "asset-fetch/1.0"}
    if os.environ.get("ELEVENLABS_API_KEY"):
        h["xi-api-key"] = os.environ["ELEVENLABS_API_KEY"]
    r = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_192" % vid, json.dumps(body).encode(), h)
    x, sr = sf.read(io.BytesIO(urllib.request.urlopen(r, timeout=90).read()), dtype="float32")
    return trim(x if x.ndim == 1 else x[:, 0], sr), sr


def trim(x, sr):
    e = np.convolve(np.abs(x), np.ones(int(sr * 0.02)) / (sr * 0.02), "same")
    k = np.where(e > 0.012 * max(1e-6, np.abs(x).max()) + 0.002)[0]
    return x[max(0, k[0] - int(sr * 0.03)):k[-1] + int(sr * 0.08)] if len(k) else x


def radio(x, sr, q, rng):
    """q: sinyal kalitesi. Mandal açılır, konuşma dar bantta ve bozularak gelir, sonunda parazit kesilir."""
    x = signal.resample_poly(x, SR, sr).astype(np.float64)
    x /= np.abs(x).max() + 1e-9
    # sıkıştırma: telsizde fısıltı da bağırış da aynı yükseklikte
    env = np.sqrt(np.maximum(signal.filtfilt([0.006], [1, -0.994], x ** 2), 0) + 1e-6)      # ileriye de bakar: ilk hece patlamaz
    x = x * (0.2 / np.maximum(env, 0.03)) ** 0.6
    x /= np.abs(x).max() + 1e-9
    sos = signal.butter(4, [300 + 60 * (1 - q), 2900 + 800 * q], "band", fs=SR, output="sos")
    x = signal.sosfilt(sos, x)
    x += 0.55 * signal.sosfilt(signal.butter(2, [1200, 2100], "band", fs=SR, output="sos"), x)      # hoparlörün burnu
    dr = 1.3 + 2.0 * (1 - q)      # sözün anlaşılması bozulmadan önce gelir
    x = np.tanh(x * dr * 1.3) / np.tanh(dr)
    a, b = int(0.10 * SR), int((0.16 + 0.08 * (1 - q)) * SR)
    n = len(x) + a + b
    y = np.zeros(n); y[a:a + len(x)] = x
    t = np.arange(n) / SR
    # sinyal dalgalanması: uzaktakinde söz arada bir geri çekilir
    kn = max(4, int(n / SR * 2.2) + 2)
    fade = np.interp(np.linspace(0, kn - 1, n), np.arange(kn), rng.uniform(0, 1, kn))
    y *= 1 - (1 - q) * 0.5 * fade ** 2
    hiss = signal.sosfilt(signal.butter(2, [500, 5200], "band", fs=SR, output="sos"), rng.normal(0, 1, n))
    hiss *= (0.016 + 0.06 * (1 - q)) * (0.6 + 0.9 * fade)
    pops = np.zeros(n)
    for k in rng.integers(0, n - 200, rng.poisson(n / SR * (0.8 + 5.0 * (1 - q)))):
        m = int(rng.integers(12, 90)); pops[k:k + m] += rng.normal(0, 1, m) * np.exp(-np.arange(m) / (m * 0.3)) * rng.uniform(0.08, 0.35)
    y = y * 0.8 + hiss + signal.sosfilt(signal.butter(2, [600, 6000], "band", fs=SR, output="sos"), pops)
    if q < 0.6:      # uzak istasyonda araya giren ıslık
        f = 900 + 500 * rng.random() + 60 * np.sin(2 * np.pi * 0.23 * t + rng.random() * 6)
        y += 0.012 * (1 - q) * np.sin(2 * np.pi * np.cumsum(f) / SR)
    # mandal: baştaki tık, sondaki parazit kuyruğu
    ck = int(0.006 * SR)
    y[:ck] += rng.normal(0, 1, ck) * np.exp(-np.arange(ck) / (ck * 0.3)) * 0.4
    sq = int(0.075 * SR); s0 = n - sq - int(0.02 * SR)
    y[s0:s0 + sq] += signal.sosfilt(signal.butter(2, [700, 5000], "band", fs=SR, output="sos"), rng.normal(0, 1, sq)) * 0.5 * np.hanning(sq) ** 0.4
    y[s0 + sq:] *= np.linspace(1, 0, n - s0 - sq) ** 2
    rms = np.sqrt((y[a:a + len(x)] ** 2).mean())
    y *= 0.17 / rms
    return np.tanh(y * 1.05).astype(np.float32) * 0.95


def room(x, sr, rng):
    """Yanımızda konuşan kişi: taş peronun kısa yankısı, hafif rüzgâr."""
    x = signal.resample_poly(x, SR, sr).astype(np.float64)
    x = signal.sosfilt(signal.butter(2, 95, "high", fs=SR, output="sos"), x)
    x = np.concatenate([np.zeros(int(0.05 * SR)), x / (np.abs(x).max() + 1e-9), np.zeros(int(0.7 * SR))])
    t = np.arange(int(0.65 * SR)) / SR
    ir = rng.normal(0, 1, len(t)) * np.exp(-t / 0.16) * (t > 0.018)
    ir = signal.sosfilt(signal.butter(1, [250, 3200], "band", fs=SR, output="sos"), ir)
    wet = signal.fftconvolve(x, ir / np.sqrt((ir ** 2).sum()))[:len(x)]
    for d, g in ((0.021, 0.22), (0.037, 0.15), (0.058, 0.1)):
        k = int(d * SR); wet[k:] += x[:-k] * g / 0.3
    wind = signal.sosfilt(signal.butter(2, [120, 700], "band", fs=SR, output="sos"), rng.normal(0, 1, len(x)))
    y = x + wet * 0.22 + wind * 0.018
    y *= 0.15 / np.sqrt((x[x != 0] ** 2).mean())
    return np.tanh(y * 1.05).astype(np.float32) * 0.95


def close(x, sr, rng):
    """Anlatan kahraman: mikrofona yakın, alçak ses; dar bir vagonun belli belirsiz yankısı."""
    x = signal.resample_poly(x, SR, sr).astype(np.float64)
    x = signal.sosfilt(signal.butter(2, 70, "high", fs=SR, output="sos"), x)
    x += 0.35 * signal.sosfilt(signal.butter(2, [110, 320], "band", fs=SR, output="sos"), x)
    x /= np.abs(x).max() + 1e-9
    env = np.sqrt(np.maximum(signal.filtfilt([0.005], [1, -0.995], x ** 2), 0) + 1e-6)
    x = x * (0.2 / np.maximum(env, 0.04)) ** 0.4
    x = np.concatenate([np.zeros(int(0.05 * SR)), x / (np.abs(x).max() + 1e-9), np.zeros(int(0.45 * SR))])
    t = np.arange(int(0.3 * SR)) / SR
    ir = signal.sosfilt(signal.butter(1, [300, 2600], "band", fs=SR, output="sos"), rng.normal(0, 1, len(t)) * np.exp(-t / 0.06) * (t > 0.006))
    y = x + 0.09 * signal.fftconvolve(x, ir / np.sqrt((ir ** 2).sum()))[:len(x)]
    y *= 0.17 / np.sqrt((x[x != 0] ** 2).mean())
    return np.tanh(y * 1.02).astype(np.float32) * 0.95


def main():
    global SR
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true"); ap.add_argument("--lang", default="tr,en"); ap.add_argument("--only", default=""); ap.add_argument("--seed", type=int, default=1000)
    a = ap.parse_args()
    only = set(filter(None, a.only.split(",")))
    n = miss = 0
    for conv, i, who, tr, en in lines():
        key = "%s_%d" % (conv, i)
        if only and key not in only and conv not in only:
            continue
        for l in a.lang.split(","):
            raw = os.path.join(RAW, l, key + ".ogg")
            if a.fetch and (only or not os.path.exists(raw)):
                os.makedirs(os.path.dirname(raw), exist_ok=True)
                x, sr = fetch(tr if l == "tr" else en, l, who, key, a.seed)
                sf.write(raw, x / (np.abs(x).max() + 1e-9) * 0.9, sr, format="OGG", subtype="VORBIS", compression_level=0.5)
            if not os.path.exists(raw):
                print("OKUMA YOK", l, key); miss += 1
                continue
            x, sr = sf.read(raw, dtype="float32")
            q = CAST[who][1]
            SR = 24000 if q >= 0 else 44100
            rng = np.random.default_rng(zlib.crc32(key.encode()))
            y = radio(x, sr, q, rng) if q >= 0 else (room if q > -2 else close)(x, sr, rng)
            o = os.path.join(ROOT, "assets", "voice", l); os.makedirs(o, exist_ok=True)
            sf.write(os.path.join(o, key + ".ogg"), y, SR, format="OGG", subtype="VORBIS", compression_level=0.72 if q >= 0 else 0.62)
            n += 1
    print("SES TAMAM", n, "eksik", miss, flush=True)
    sys.exit(1 if miss else 0)


if __name__ == "__main__":
    main()
