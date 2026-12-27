"""Yol savaşının sesleri: rayda giden vagon (ray ekleri, gövde uğultusu), motosiklet ve araba motoru (dikişsiz döngüler),
devrilen motosiklet, vagonun gıcırtısı. Çevrimdışı sentez -> assets/sfx/. Çalıştır: python3 tools/gen_sfx_ride.py"""
import os, json, subprocess
import numpy as np
from gen_sfx import SR, OUT, R, T, lp, hp, bp, add, smooth_noise, norm, ir, reverb, modal, clack, scrape, thump, circ, lfo_circ, click
from gen_sfx_special import save
from scipy.io import wavfile


def ogg(name, x, sr, q=3):
    tmp = os.path.join(OUT, "_tmp.wav"); wavfile.write(tmp, sr, (np.clip(x, -1, 1) * 32000).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", str(q), os.path.join(OUT, name + ".ogg")], check=True); os.remove(tmp)
    p = os.path.join(OUT, "sfx.json"); J = json.load(open(p))
    if name not in J["loop"]:
        J["loop"].append(name)
    json.dump(J, open(p, "w"), indent=1)


def wadd(buf, x, at, g=1.0):
    """Döngünün sonundan başa sarar."""
    i = (int(at) + np.arange(len(x))) % len(buf); np.add.at(buf, i, x * g)


def engine(L, sr, r, hz, fire, body, ring, lope=0.0, tone=2600.0, low=150.0):
    """Patlama darbeleri: her silindir kendi zamanında, egzozun boru yankısıyla. hz: devir/sn (döngüde tam sayı), fire: devirdeki patlama açıları"""
    n = int(L * sr); y = np.zeros(n); T_ = sr / hz; cyc = int(round(L * hz))
    t = np.arange(int(0.10 * sr)) / sr
    for i in range(cyc):
        for k, (a, g) in enumerate(fire):
            jit = r.normal(0, 0.006) * T_
            amp = g * (1 + r.normal(0, 0.10)) * (1 - lope * (r.uniform() < 0.12))
            f0 = body * (1 + r.normal(0, 0.02))
            p = np.exp(-t / 0.011) * np.sin(2 * np.pi * f0 * t) + 0.55 * np.exp(-t / 0.020) * np.sin(2 * np.pi * f0 * 0.5 * t + 0.6) + 0.5 * np.exp(-t / 0.004) * r.standard_normal(len(t))
            wadd(y, p, (i + a) * T_ + jit, amp)
    y = circ(y, lambda f: (1 + 1.6 * np.exp(-((f - ring) / (ring * 0.25)) ** 2)) / (1 + (f / tone) ** 2.4) * (f / low) ** 2 / (1 + (f / low) ** 2), sr)      # telefon hoparlörü pesi veremez: gövde orta tonda
    return np.tanh(y / np.abs(y).max() * 2.2)


def moto_run(r):
    sr = 32000; L = 4.0; n = int(L * sr)
    y = engine(L, sr, r, 34.0, [(0.0, 1.0)], 128.0, 310.0, 0.5, 3200.0, 230.0)
    nz = circ(r.standard_normal(n), lambda f: np.exp(-((np.log(f) - np.log(2600)) / 0.7) ** 2), sr); nz /= nz.std()
    ch = 0.5 + 0.5 * np.sin(2 * np.pi * 68.0 * np.arange(n) / sr)      # zincir ve supap tıkırtısı
    y = y * (1 + 0.10 * lfo_circ(n, (2, 3, 5), r)) + nz * 0.035 * ch
    ogg("moto_run", norm(y, 0.62), sr)


def car_run(r):
    sr = 32000; L = 5.0; n = int(L * sr)
    y = engine(L, sr, r, 27.0, [(0.0, 1.0), (0.5, 0.86)], 82.0, 190.0, 0.25, 1700.0, 120.0)
    nz = circ(r.standard_normal(n), lambda f: 1 / (1 + (f / 500) ** 2) * (f > 40), sr); nz /= nz.std()
    y = y * (1 + 0.08 * lfo_circ(n, (2, 3, 7), r)) + nz * 0.10
    for _ in range(26):                # gevşek sac ve kasa takırtısı
        wadd(y, clack(r, 0.6, r.uniform(1.2, 2.6)), r.uniform(0, L) * sr, r.uniform(0.04, 0.16))
    ogg("car_run", norm(y, 0.62), sr)


def rail_run(r):
    """4,3 m/sn, 12 m'lik raylar: ek yeri 2,8 sn'de bir; iki boji, dört vuruş (ta-tak ... ta-tak)."""
    sr = 32000; J = 12.0 / 4.3; L = J * 3; n = int(L * sr); y = np.zeros(n)
    rum = circ(r.standard_normal(n), lambda f: (f > 24) / (1 + (f / 95) ** 2.2), sr); rum /= rum.std()
    roll = circ(r.standard_normal(n), lambda f: np.exp(-((np.log(f) - np.log(620)) / 0.55) ** 2), sr); roll /= roll.std()
    hiss = circ(r.standard_normal(n), lambda f: np.exp(-((np.log(f) - np.log(3300)) / 0.4) ** 2), sr); hiss /= hiss.std()
    w = np.arange(n) / sr
    turn = 1 + 0.18 * np.sin(2 * np.pi * round(4.3 / 2.9 * L) / L * w)      # teker bir turu: hafif düzlük
    y += rum * 0.20 * (1 + 0.15 * lfo_circ(n, (3, 5, 8), r)) + roll * 0.050 * turn * (1 + 0.3 * lfo_circ(n, (2, 5, 9), r)) + hiss * 0.012 * turn
    for i in range(3):
        for d, g in ((0.0, 1.0), (1.8, 0.86), (7.6, 0.62), (9.4, 0.55)):      # dingil aralıkları (m)
            at = (i * J + d / 4.3) * sr
            hit = thump(0.22, 150, 62, 0.055, r); wadd(y, hit, at, 0.55 * g)
            wadd(y, modal([r.uniform(420, 470), 980, 1730, 2850], [0.05, 0.035, 0.022, 0.012], [1, .6, .4, .25], 0.2, r), at + 0.002 * sr, 0.30 * g)
            wadd(y, click(0.03, r, 1200, 5200, 0.006), at, 0.35 * g)
    for _ in range(7):                 # gevşek zincir, kapı
        wadd(y, clack(r, 0.5, r.uniform(1.6, 3.0)), r.uniform(0, L) * sr, r.uniform(0.04, 0.10))
    y = y + 0.22 * np.roll(circ(y, lambda f: 1 / (1 + (f / 1500) ** 2), sr), int(0.043 * sr))
    ogg("rail_run", norm(np.tanh(y * 1.1), 0.66), sr)


def moto_crash(r):
    d = 1.9; n = int(d * SR); y = np.zeros(n); t = np.arange(n) / SR
    add(y, thump(0.3, 170, 55, 0.07, r), 0, 0.9)
    for i in range(16):
        at = 0.02 + 1.3 * r.uniform() ** 1.6
        add(y, clack(r, 0.9, r.uniform(0.9, 2.2)), at * SR, 0.55 * np.exp(-at * 1.2) * r.uniform(0.5, 1.2))
    s = scrape(1.5, r, 1100, 5200); add(y, s * np.exp(-T(1.5)[: len(s)] / 0.6), 0.05 * SR, 0.9)
    rev = np.sin(2 * np.pi * np.cumsum(95 + 260 * np.exp(-t / 0.25)) / SR); y += np.tanh(rev * 3) * 0.16 * np.exp(-t / 0.28)      # boşa çıkan gaz
    return norm(np.tanh(reverb(y, ir(1.0, 0.8, r, (), 4200, 1200), 0.18)[: int((d + 0.3) * SR)]))


def wagon_creak(r):
    d = r.uniform(0.7, 1.1); t = T(d); f = 210 + 60 * smooth_noise(len(t), 6, r); ph = np.cumsum(f) / SR
    st = (np.mod(ph, 1.0) < 0.08).astype(float) * (0.6 + 0.4 * smooth_noise(len(t), 40, r))      # takılıp kayma darbeleri
    y = bp(st, 380, 2600) + 0.5 * bp(st, 900, 1500)
    return norm(reverb(y * np.sin(np.pi * t / d) ** 0.7, ir(0.7, 0.5, r, (), 3500, 1000), 0.25), 0.7)


if __name__ == "__main__":
    moto_run(R(1201)); car_run(R(1202)); rail_run(R(1203))
    for i in range(2):
        save("moto_crash", moto_crash(R(1210 + i)), i + 1); save("wagon_creak", wagon_creak(R(1220 + i)), i + 1)
    for f in ("moto_run.ogg", "car_run.ogg", "rail_run.ogg", "moto_crash_1.wav", "wagon_creak_1.wav"):
        print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")
