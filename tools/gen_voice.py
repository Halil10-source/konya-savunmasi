"""Telsiz konuşmalarının sesi. scripts/radio.gd içindeki CONV satırlarını okur, her satırı çevrimdışı seslendirir
(Supertonic 3, sherpa-onnx; yerelde çalışır, ücretsizdir) ve telsiz süzgecinden geçirir: dar bant, hafif bozulma, cızırtı,
sinyal dalgalanması, mandal sesi. Uzak şehirler daha zayıf gelir. Sesler yapaydır; hiçbir gerçek kişiyi taklit etmez.

  python tools/gen_voice.py MODEL_KLASÖRÜ [--lang tr,en] [--only n1,w_van] [--part 0/2] [--raw KLASÖR]

Çıktı: assets/voice/<dil>/<konuşma>_<sıra>.ogg
"""
import argparse, os, re, sys, zlib
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
# konuşan: (ses, hız, perde oranı, sinyal kalitesi 0..1). Modelde 0-4 kadın, 5-9 erkek sesi.
CAST = {
    "kiz": (1, 1.02, 0.97, 0.85), "gebze": (9, 0.98, 1.0, 0.75), "eskisehir": (6, 1.0, 1.03, 0.6), "gar": (5, 1.04, 0.94, 1.0), "tren": (7, 1.06, 1.0, 0.65),
    "trabzon": (8, 1.14, 1.02, 0.45), "bodrum": (0, 0.94, 0.95, 0.35), "izmir": (3, 1.02, 1.0, 0.5), "ankara": (8, 1.0, 0.9, 0.5), "konya": (6, 0.95, 0.94, 0.5),
    "canakkale": (5, 0.95, 1.06, 0.35), "erzurum": (9, 1.0, 1.08, 0.4), "antalya": (2, 1.0, 1.0, 0.5), "van": (4, 1.0, 1.04, 0.35), "mersin": (7, 0.96, 0.92, 0.4),
    # sabah olayları: telsizdeki kadın ve gözcü süzgeçten geçer; kapıya, rıhtıma gelenler (kalite < 0) yalnız peronun yankısını alır
    "kadin": (4, 0.98, 0.98, 0.45), "gozcu": (7, 1.16, 1.02, 0.8), "sukru": (8, 0.96, 0.88, -1), "yolcu": (5, 0.9, 0.95, -1), "hekim": (2, 0.95, 0.96, -1),
    # hikâye (story_text.gd): kahraman kulağımızın dibinden anlatır (-2); yanındakiler peronda (-1); Makasçı ve uzaktakiler telsizde
    "ben": (5, 0.93, 0.92, -2), "nazli": (1, 0.98, 0.97, -1), "rifat": (9, 0.96, 1.0, -1), "reis": (8, 0.94, 0.88, -1), "leyla": (2, 0.95, 0.96, -1),
    "makasci": (7, 0.88, 0.83, 0.7), "sef": (6, 1.0, 1.03, 0.6), "kule": (8, 0.92, 0.88, 0.6),
    # Eskişehir: Nazlı su kulesinde, Rıfat usta fabrikanın telsizinde; tornacı ile lületaşı ustası kapıda, hangardaki telsizde
    "su": (1, 1.0, 0.97, 0.88), "usta": (9, 0.96, 1.0, 0.8), "tornaci": (8, 0.98, 0.93, -1), "luleci": (7, 0.9, 0.92, -1), "hangar": (0, 1.04, 1.0, 0.45),
    "zonguldak": (9, 0.96, 0.94, 0.3), "sinop": (6, 1.02, 1.1, 0.4), "kars": (8, 0.92, 0.96, 0.3), "edirne": (3, 1.0, 0.93, 0.4),
}
SR = 24000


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


def model(d, threads=2):
    import sherpa_onnx as so
    j = lambda n: os.path.join(d, n)
    c = so.OfflineTtsModelConfig()
    c.supertonic = so.OfflineTtsSupertonicModelConfig(duration_predictor=j("duration_predictor.int8.onnx"), text_encoder=j("text_encoder.int8.onnx"),
        vector_estimator=j("vector_estimator.int8.onnx"), vocoder=j("vocoder.int8.onnx"), tts_json=j("tts.json"), unicode_indexer=j("unicode_indexer.bin"), voice_style=j("voice.bin"))
    c.num_threads = threads
    t = so.OfflineTts(so.OfflineTtsConfig(model=c))

    def say(text, lang, sid, speed):
        g = so.GenerationConfig()
        g.sid, g.num_steps, g.speed, g.extra = sid, 16, speed, {"lang": lang}
        a = t.generate(text, g)
        return np.array(a.samples, np.float32), a.sample_rate
    return say


def trim(x, sr):
    e = np.convolve(np.abs(x), np.ones(int(sr * 0.02)) / (sr * 0.02), "same")
    k = np.where(e > 0.012 * max(1e-6, np.abs(x).max()) + 0.002)[0]
    return x[max(0, k[0] - int(sr * 0.03)):k[-1] + int(sr * 0.08)] if len(k) else x


def radio(x, sr, q, rng):
    """q: sinyal kalitesi. Mandal açılır, konuşma dar bantta ve bozularak gelir, sonunda parazit kesilir."""
    x = signal.resample_poly(x, SR, sr).astype(np.float64)
    x /= np.abs(x).max() + 1e-9
    # sıkıştırma: telsizde fısıltı da bağırış da aynı yükseklikte
    env = np.sqrt(signal.lfilter([0.004], [1, -0.996], x ** 2) + 1e-6)
    x = x * (0.2 / np.maximum(env, 0.03)) ** 0.6
    x /= np.abs(x).max() + 1e-9
    sos = signal.butter(4, [330 + 60 * (1 - q), 2500 + 900 * q], "band", fs=SR, output="sos")
    x = signal.sosfilt(sos, x)
    x += 0.55 * signal.sosfilt(signal.butter(2, [1200, 2100], "band", fs=SR, output="sos"), x)      # hoparlörün burnu
    dr = 2.2 + 2.4 * (1 - q)
    x = np.tanh(x * dr * 1.3) / np.tanh(dr)
    a, b = int(0.10 * SR), int((0.16 + 0.08 * (1 - q)) * SR)
    n = len(x) + a + b
    y = np.zeros(n); y[a:a + len(x)] = x
    t = np.arange(n) / SR
    # sinyal dalgalanması: uzaktakinde söz arada bir geri çekilir
    kn = max(4, int(n / SR * 2.2) + 2)
    fade = np.interp(np.linspace(0, kn - 1, n), np.arange(kn), rng.uniform(0, 1, kn))
    y *= 1 - (1 - q) * 0.62 * fade ** 2
    hiss = signal.sosfilt(signal.butter(2, [500, 5200], "band", fs=SR, output="sos"), rng.normal(0, 1, n))
    hiss *= (0.018 + 0.075 * (1 - q)) * (0.6 + 0.9 * fade)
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
    y = x + wet * 0.3 + wind * 0.02
    y *= 0.15 / np.sqrt((x[x != 0] ** 2).mean())
    return np.tanh(y * 1.05).astype(np.float32) * 0.95


def close(x, sr, rng):
    """Anlatan kahraman: mikrofona yakın, alçak ses; dar bir vagonun belli belirsiz yankısı."""
    x = signal.resample_poly(x, SR, sr).astype(np.float64)
    x = signal.sosfilt(signal.butter(2, 70, "high", fs=SR, output="sos"), x)
    x += 0.35 * signal.sosfilt(signal.butter(2, [110, 320], "band", fs=SR, output="sos"), x)
    x /= np.abs(x).max() + 1e-9
    env = np.sqrt(signal.lfilter([0.003], [1, -0.997], x ** 2) + 1e-6)
    x = x * (0.2 / np.maximum(env, 0.04)) ** 0.4
    x = np.concatenate([np.zeros(int(0.05 * SR)), x / (np.abs(x).max() + 1e-9), np.zeros(int(0.45 * SR))])
    t = np.arange(int(0.3 * SR)) / SR
    ir = signal.sosfilt(signal.butter(1, [300, 2600], "band", fs=SR, output="sos"), rng.normal(0, 1, len(t)) * np.exp(-t / 0.06) * (t > 0.006))
    y = x + 0.09 * signal.fftconvolve(x, ir / np.sqrt((ir ** 2).sum()))[:len(x)]
    y *= 0.17 / np.sqrt((x[x != 0] ** 2).mean())
    return np.tanh(y * 1.02).astype(np.float32) * 0.95


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("--lang", default="tr,en"); ap.add_argument("--only", default=""); ap.add_argument("--part", default="0/1"); ap.add_argument("--raw", default="")
    a = ap.parse_args()
    say = model(a.model)
    p, n = map(int, a.part.split("/"))
    work = [(l, *q) for q in lines() for l in a.lang.split(",") if not a.only or q[0] in a.only.split(",")]
    print(len(work), "satır", flush=True)
    for l, key, i, who, tr, en in work[p::n]:
        sid, speed, pitch, q = CAST[who]
        text = tr if l == "tr" else en
        x, sr = say(text, l, sid, speed / pitch)
        x = trim(x, sr)
        if pitch != 1.0:      # hız perdeyle birlikte değişir; konuşma hızı yukarıda telafi edildi
            x = signal.resample_poly(x, 1000, int(round(1000 * pitch)))
        o = os.path.join(ROOT, "assets", "voice", l); os.makedirs(o, exist_ok=True)
        if a.raw:
            os.makedirs(a.raw, exist_ok=True); sf.write(os.path.join(a.raw, "%s_%s_%d.wav" % (l, key, i)), x, sr)
        rng = np.random.default_rng(zlib.crc32(("%s%d" % (key, i)).encode()))
        y = radio(x, sr, q, rng) if q >= 0 else (room if q > -2 else close)(x, sr, rng)
        sf.write(os.path.join(o, "%s_%d.ogg" % (key, i)), y, SR, format="OGG", subtype="VORBIS")
        print(l, key, i, who, "%.1f sn" % (len(y) / SR), flush=True)
    print("SES TAMAM", flush=True)


if __name__ == "__main__":
    main()
