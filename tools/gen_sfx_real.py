"""Gerçek kayıt karakterinde ses efektleri. Tarifler sfx_cast.py'de.

  python3 tools/gen_sfx_real.py --fetch [--only ad,ad] [--takes 3] [--at 0] --out KLASÖR
      ElevenLabs'tan okumaları indirir (hak harcar): KLASÖR/<ad>.t<n>.mp3
Anahtar ortam değişkeninden (ELEVENLABS_API_KEY) okunur; yoksa istek anahtarsız gider ve ağ vekili ekler."""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_cast as C

URL = "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192"


def ask(text, out, dur, loop=False, infl=0.5):
    body = {"text": text, "prompt_influence": infl, "model_id": "eleven_text_to_sound_v2"}
    if dur:
        body["duration_seconds"] = dur
    if loop:
        body["loop"] = True
    cmd = ["curl", "-sS", "-A", "asset-fetch/1.0", "-X", "POST", "--max-time", "120", "--retry", "3", "--retry-delay", "4",
           URL, "-H", "Content-Type: application/json", "--data-binary", "@-", "-o", out, "-D", out + ".h", "-w", "%{http_code}"]
    env = os.environ.get("ELEVENLABS_API_KEY")
    p = subprocess.run(cmd[:-2] + (["-H", "xi-api-key: " + env] if env else []) + cmd[-2:], input=json.dumps(body).encode(), capture_output=True)
    head = open(out + ".h").read().lower() if os.path.exists(out + ".h") else ""
    if os.path.exists(out + ".h"):
        os.remove(out + ".h")
    code = p.stdout.decode()[-3:]
    if code != "200":
        msg = open(out, errors="replace").read()[:200] if os.path.exists(out) else ""
        if os.path.exists(out):
            os.remove(out)
        return 0, "%s %s %s" % (os.path.basename(out), code, msg)
    c = re.findall(r"character-cost: *(\d+)", head)
    return int(c[0]) if c else 0, ""


def loud(x, sr, loop=False):
    """Kulağa göre gürlük (K ağırlıklı, dB): kısa seste en gür 100 ms, döngüde ortalama."""
    import numpy as np
    from scipy import signal
    b, a_ = signal.butter(2, 60 / (sr / 2), "high")
    y = signal.lfilter(b, a_, x)
    b, a_ = signal.butter(1, 1800 / (sr / 2), "high")
    y = y + 0.58 * signal.lfilter(b, a_, y)
    h = max(1, int(0.1 * sr))
    if len(y) < h:
        y = np.pad(y, (0, h - len(y)))
    c = np.cumsum(np.concatenate([[0], y ** 2]))
    e = (c[h:] - c[:-h]) / h
    return float(10 * np.log10((e.mean() if loop else e.max()) + 1e-12))


def build(a):
    """tools/sfx_raw/<ad>_<n>.ogg -> assets/sfx/<ad>_<n>.wav (döngüler .ogg) ve sfx.json"""
    import json
    import numpy as np
    import soundfile as sf
    from scipy import signal
    here = os.path.dirname(os.path.abspath(__file__))
    raw, out = os.path.join(here, "sfx_raw"), a.out
    lv = json.load(open(os.path.join(here, "sfx_level.json")))
    man = json.load(open(os.path.join(out, "sfx.json")))
    SR = 44100
    for n in list(C.ONE) + list(C.LOOP):
        if n in C.BODY or (a.only and n not in a.only):
            continue
        loop = n in C.LOOP
        src = [f for f in ("%s/%s_%d.ogg" % (raw, n, i) for i in range(1, 12)) if os.path.exists(f)]
        if not src:
            continue
        want = C.LEVEL[n] if n in C.LEVEL else lv[n] + C.GAIN.get(n, 0.0)
        for i, f in enumerate(src):
            x, sr = sf.read(f, dtype="float64")
            x = signal.resample_poly(x, SR, sr) if sr != SR else x
            x = signal.sosfiltfilt(signal.butter(2, (28 if n in C.DEEP else 55) / (SR / 2), "high", output="sos"), x)
            if loop:      # dikişsiz döngü: sonu başına eşit güçle karışır
                w = int(1.2 * SR)
                t = np.linspace(0, np.pi / 2, w)
                y = x[:-w].copy()
                y[:w] = x[:w] * np.sin(t) + x[-w:] * np.cos(t)
                x = y
            else:
                h = int(0.005 * SR)
                e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1))
                on = np.where(e > 0.06 * e.max())[0]
                k = int(np.argmax(e))
                x = x[max(0, on[0] * h - int(0.004 * SR)):min(len(x), (on[-1] + 14) * h)].copy()      # baş ve sondaki sessizlik gider
                if n in C.CUT:
                    x = x[:int(C.CUT[n] * SR)]
                if n in C.BLAST:      # yalnız ilk patlama: ikincisi başlamadan söner
                    late = [j for j in range(k + 120, len(e)) if e[j] > 0.75 * e[k] and e[j] > 3.5 * e[j - 6:j].min()]
                    if late:
                        x = x[:max(1, (late[0] - on[0]) * h)]
                a_, r = min(len(x), int(0.002 * SR)), min(len(x), int(0.12 * SR + 0.12 * len(x)))
                x[:a_] *= np.linspace(0, 1, a_)
                x[-r:] *= np.linspace(1, 0, r) ** 1.5
            x *= 10 ** ((want - loud(x, SR, loop)) / 20)
            p = np.abs(x).max()
            if p > 0.8:      # tepe yumuşakça sınırlanır: 0.8'in üstü 0.97'ye doğru eğilir
                m = np.abs(x)
                x = np.where(m > 0.8, np.sign(x) * (0.8 + 0.17 * np.tanh((m - 0.8) / 0.17)), x)
            if loop:
                with sf.SoundFile(os.path.join(out, n + ".ogg"), "w", SR, 1, format="OGG", subtype="VORBIS", compression_level=0.55) as o:
                    for q in range(0, len(x), 65536):
                        o.write(x[q:q + 65536])
            else:
                sf.write(os.path.join(out, "%s_%d.wav" % (n, i + 1)), x, SR, subtype="PCM_16")
        if loop:
            if n not in man["loop"]:
                man["loop"].append(n)
        else:
            for j in range(len(src) + 1, 20):      # artan eski çeşitler
                for g in ("%s/%s_%d.wav" % (out, n, j), "%s/%s_%d.wav.import" % (out, n, j)):
                    if os.path.exists(g):
                        os.remove(g)
            man["one"][n] = len(src)
        print("%-16s %d çeşit, gürlük %.1f dB" % (n, len(src), want))
    man["one"] = dict(sorted(man["one"].items()))
    json.dump(man, open(os.path.join(out, "sfx.json"), "w"), indent=1)


def fetch(a):
    jobs = []
    groups = [(C.SERIES, False), (C.AGAIN, None)] if a.series else [(C.ONE, False), (C.LOOP, True)]
    for d, loop in groups:
        for n, v in d.items():
            k, dur, texts = v[0], v[1], v[-1]
            if d is C.SERIES:
                k = len(texts)
            if loop is None:      # döngü mü, tek ses mi: asıl listesinden
                loop_ = n in C.LOOP
            else:
                loop_ = loop
            if a.only and n not in a.only:
                continue
            for t in range(a.at, a.at + a.takes * (1 if a.exact else k)):
                f = os.path.join(a.out, "%s.t%d.mp3" % (n, t))
                if not os.path.exists(f):
                    jobs.append((texts[t % len(texts)], f, dur, loop_))
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda j: ask(*j), jobs))
    print(len(jobs), "okuma, harcanan", sum(r[0] for r in res))
    for r in res:
        if r[1]:
            print("HATA", r[1])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--fetch", action="store_true"); p.add_argument("--only", type=lambda s: s.split(",")); p.add_argument("--takes", type=int, default=2)
    p.add_argument("--at", type=int, default=0); p.add_argument("--build", action="store_true"); p.add_argument("--series", action="store_true"); p.add_argument("--exact", action="store_true"); p.add_argument("--out", default="raw")
    a = p.parse_args()
    if a.build:
        build(a)
    if a.fetch:
        fetch(a)
