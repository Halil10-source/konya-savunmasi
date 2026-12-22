"""Gündüz üssünün kısa iş sesleri (çekiç, kaynak, anahtar, ateş çıtırtısı): çevrimdışı sentez -> assets/sfx/camp_*.wav.
Uğultu/döngü yok; sahnede görülen işe bağlı tek tek çalınır. Çalıştır: python3 tools/gen_sfx_camp.py"""
import os, json, wave
import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")
rs = np.random.RandomState(41)


def save(name, x):
    x = x / max(1e-6, np.abs(x).max()) * 0.7
    n = min(len(x), int(0.004 * SR)); x[:n] *= np.linspace(0.3, 1, n); m = int(0.02 * SR); x[-m:] *= np.linspace(1, 0, m)
    w = wave.open(os.path.join(OUT, name + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()


def lp(x, fc):
    a = 1 - np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):
        s += a * (v - s); y[i] = s
    return y


def hp(x, fc):
    return x - lp(x, fc)


def space(x, g=0.16):
    """Açık alan: birkaç kısa yankı."""
    y = np.concatenate([x, np.zeros(int(0.25 * SR))])
    for (d, k) in ((0.031, 0.5), (0.057, 0.36), (0.094, 0.24), (0.15, 0.14)):
        n = int(d * SR); y[n:n + len(x)] += lp(x, 3200) * g * k * 2
    return y


def ring(modes, t, decay):
    return sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t * d * decay) for (f, a, d, p) in modes)


for k, f0 in enumerate((1180, 1420, 980)):          # örs / sac üstünde çekiç
    t = np.arange(int(0.42 * SR)) / SR
    m = [(f0 * r * (1 + rs.uniform(-0.01, 0.01)), a, d, rs.uniform(0, 6)) for (r, a, d) in ((1, 1, 9), (2.32, 0.55, 14), (3.9, 0.32, 21), (5.6, 0.18, 30), (0.42, 0.5, 26))]
    x = ring(m, t, 1.35) + hp(rs.randn(len(t)), 1800) * np.exp(-t * 320) * 0.8 + np.sin(2 * np.pi * 170 * t) * np.exp(-t * 60) * 0.7
    save("camp_hammer_%d" % (k + 1), space(x))
for k in range(2):                                    # ark kaynağı: kısa cızırtı
    L = 0.55 + 0.25 * k; t = np.arange(int(L * SR)) / SR
    gate = lp((rs.rand(len(t)) > 0.985).astype(float) * 40, 260); buzz = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 100 * t))
    x = hp(rs.randn(len(t)), 2400) * (0.25 + np.clip(gate, 0, 1.4)) * buzz
    env = np.minimum(1, t / 0.03) * np.minimum(1, (L - t) / 0.12)
    save("camp_weld_%d" % (k + 1), space(lp(x, 7800) * env, 0.08))
for k in range(2):                                    # cırcır / somun anahtarı
    t = np.arange(int(0.5 * SR)) / SR; x = np.zeros(len(t))
    for j in range(5 + k):
        i0 = int((0.02 + j * (0.062 + 0.012 * k)) * SR); tt = t[:len(t) - i0]
        x[i0:] += (ring([(2350 + 90 * j, 0.5, 60, 0), (3900, 0.3, 80, 1)], tt, 1.3) + hp(rs.randn(len(tt)), 2500) * np.exp(-tt * 700) * 0.6) * rs.uniform(0.6, 1)
    save("camp_wrench_%d" % (k + 1), space(x, 0.1))
for k in range(4):                                    # ateş çıtırtısı: tek tek patlamalar
    t = np.arange(int(0.6 * SR)) / SR; x = np.zeros(len(t))
    for j in range(rs.randint(2, 6)):
        i0 = int(rs.uniform(0.01, 0.42) * SR); tt = t[:len(t) - i0]; f = rs.uniform(900, 2600)
        x[i0:] += (hp(rs.randn(len(tt)), 700) * np.exp(-tt * rs.uniform(260, 600)) + 0.4 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 220)) * rs.uniform(0.3, 1)
    save("camp_fire_%d" % (k + 1), lp(x, 5200))
p = os.path.join(OUT, "sfx.json"); J = json.load(open(p))
J["one"].update({"camp_hammer": 3, "camp_weld": 2, "camp_wrench": 2, "camp_fire": 4}); J["one"] = dict(sorted(J["one"].items()))
json.dump(J, open(p, "w"), indent=1, ensure_ascii=False)
print("kamp sesleri tamam")
