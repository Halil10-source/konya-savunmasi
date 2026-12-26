"""Özel gecelerin sesleri: hızla yaklaşan frensiz kamyon, devrilip sürüklenişi, sisteki devin adımı.
Çevrimdışı sentez -> assets/sfx/. Çalıştır: python3 tools/gen_sfx_special.py [kamyon] [dev]"""
import os, json
import numpy as np
from gen_sfx import (SR, OUT, R, T, lp, hp, bp, add, pad, smooth_noise, env_pts, norm, trim, ir, reverb, modal, click, scrape, thump, STATION)
from scipy.io import wavfile


def save(name, x, i=1):
    wavfile.write(os.path.join(OUT, "%s_%d.wav" % (name, i)), SR, (np.clip(x, -1, 1) * 32000).astype(np.int16))
    p = os.path.join(OUT, "sfx.json")
    J = json.load(open(p))
    J["one"][name] = max(i, J["one"].get(name, 0))
    J["one"] = dict(sorted(J["one"].items()))
    json.dump(J, open(p, "w"), indent=1)


def truck_run(r):
    """Uzaktan gelen dizel: yüksek devirde homurtu, yaklaştıkça gürleşir ve tizleşir; kesik kesik korna; kilitlenen lastik."""
    d = 3.6
    t = T(d)
    near = np.clip(t / 3.0, 0, 1) ** 2.2                     # yaklaşma: uzaklık süzgeci ve ses düzeyi
    rpm = 27 + 5 * near + 1.2 * np.sin(2 * np.pi * 0.7 * t) + smooth_noise(len(t), 9, r) * 0.8
    ph = np.cumsum(rpm) / SR
    y = np.zeros(len(t))
    for k in range(1, 26):                                   # silindir vuruşları: düzensiz harmonikler
        y += np.sin(2 * np.pi * k * ph + r.uniform(0, 6)) * (0.9 if k % 3 == 0 else 0.45) / k ** 0.75
    puff = 0.55 + 0.45 * np.sin(2 * np.pi * 3 * ph) ** 2
    nz = r.standard_normal(len(t))
    y = np.tanh(y * 0.8) + bp(nz, 180, 1400) * puff * 0.55
    y += bp(nz, 2200, 5200) * 0.10 * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * t))      # turbo ve rüzgâr
    rattle = np.zeros(len(t))
    for _ in range(46):                                      # gevşek kasa sacları
        at = r.uniform(0.2, d - 0.3)
        add(rattle, modal([r.uniform(300, 700), r.uniform(900, 1900), 2900], [0.09, 0.05, 0.03], [1, .7, .4], 0.25, r), at * SR, r.uniform(0.1, 0.4))
    y += rattle * (0.2 + near)
    far = lp(y, 420)
    y = far * (1 - near) * 0.9 + y * near * 1.1
    horn = np.zeros(len(t))
    for a, b in ((0.55, 1.15), (1.35, 1.65), (1.85, 3.0)):
        e = np.clip((t - a) / 0.03, 0, 1) * np.clip((b - t) / 0.05, 0, 1)
        for f in (233.0, 294.5, 370.0):
            p = 2 * np.pi * f * (1 + 0.02 * near.mean()) * t
            horn += e * sum(np.sin(k * p) / k ** 0.8 for k in range(1, 10)) * 0.16
    y += (lp(horn, 900) * (1 - near) + horn * near) * 0.8
    sk = np.clip((t - 2.75) / 0.12, 0, 1)                    # fren yok, direksiyon kırılır: lastik çığlığı
    f = 820 + 90 * smooth_noise(len(t), 25, r)
    ps = 2 * np.pi * np.cumsum(f) / SR
    y += sk * (np.sin(ps) + 0.6 * np.sin(2.01 * ps) + bp(nz, 700, 2600) * 1.3) * 0.5
    y *= env_pts(len(t), [(0, 0.05), (0.4, 0.22), (2.0, 0.5), (3.0, 1.0), (d - 0.12, 1.0), (d, 0)])
    return norm(np.tanh(reverb(y, ir(1.6, 1.4, r, STATION[:5], 3600, 1000), 0.22)[: int((d + 0.6) * SR)] * 0.9))


def truck_crash(r):
    """Yan yatan on ton: toprağı sarsan vuruş, sac ezilmesi, cam, sonra asfaltta uzun sürtünme ve dökülen kasalar."""
    d = 4.6
    n = int(d * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    nz = r.standard_normal(n)
    y += thump(d, 78, 24, 0.42, r) * 2.6
    y += lp(nz, 700) * np.exp(-t / 0.16) * 2.4 + nz * np.exp(-t / 0.03) * 0.9
    for _ in range(34):                                      # ezilen sac: kısa, kirli çınlamalar
        at = abs(r.normal(0.0, 0.32))
        f0 = r.uniform(130, 620)
        m = modal([f0, f0 * 2.37, f0 * 4.1, f0 * 6.3], [0.34, 0.2, 0.11, 0.06], [1, .8, .5, .3], 1.1, r)
        add(y, np.tanh(m * 2.4) * 0.5, at * SR, r.uniform(0.25, 0.8) * np.exp(-at * 1.4))
    for _ in range(60):                                      # cam
        at = 0.02 + r.exponential(0.22)
        add(y, modal([r.uniform(3200, 7800), 9100], [0.03, 0.015], [1, .5], 0.09, r), min(at, d - 0.3) * SR, r.uniform(0.05, 0.22))
    s = scrape(2.2, r, 380, 2600) + scrape(2.2, r, 2200, 6500) * 0.6
    ts = T(2.2)
    groan = np.sin(2 * np.pi * np.cumsum(210 - 60 * ts + 24 * smooth_noise(len(ts), 14, r)) / SR)
    s = (s + np.tanh(groan * 1.6) * 0.18 * np.clip(smooth_noise(len(ts), 8, r) + 0.5, 0, 1.4)) * np.exp(-ts / 1.0)
    add(y, s, 0.12 * SR, 1.9)
    for _ in range(26):                                      # ahşap kasalar ve teker dönüşü
        at = 0.5 + r.exponential(0.7)
        if at < d - 0.4:
            add(y, lp(click(0.12, r, 200, 1800, 0.012), 1500) + thump(0.12, 210, 120, 0.03, r) * 0.4, at * SR, r.uniform(0.1, 0.45) * np.exp(-at * 0.4))
    y = reverb(y * 0.4, ir(2.6, 2.2, r, STATION, 3200, 800), 0.28)
    return norm(np.tanh(norm(trim(y), 1.0) * 1.7))


def truck_skid(r):
    """Kilitlenen lastikler: yükselip alçalan çığlık, altında asfaltın hırıltısı, kasanın gıcırtısı."""
    d = 1.5
    n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n); y = np.zeros(n)
    for f0, g in ((760, 1.0), (905, 0.7), (1130, 0.45)):
        f = f0 * (1 + 0.10 * np.sin(np.pi * t / d) - 0.12 * t / d) + 55 * smooth_noise(n, 22, r)
        ph = 2 * np.pi * np.cumsum(f) / SR
        y += g * np.tanh(1.6 * np.sin(ph) + 0.5 * np.sin(2.01 * ph)) * np.clip(0.75 + 0.5 * smooth_noise(n, 30, r), 0, 1.3)
    y = y * 0.35 + bp(nz, 500, 2400) * 1.1 * np.clip(0.8 + 0.5 * smooth_noise(n, 40, r), 0, 1.5)
    gr = 2 * np.pi * np.cumsum(150 + 40 * smooth_noise(n, 9, r)) / SR
    y += np.tanh(2 * np.sin(gr)) * 0.22 * np.clip(t / d, 0, 1)
    y *= env_pts(n, [(0, 0), (0.05, 0.8), (0.5, 1.0), (1.0, 0.8), (d, 0)])
    return norm(reverb(y, ir(1.4, 1.2, r, STATION[:5], 3600, 1000), 0.25))


def truck_horn(r):
    """Devrilen kamyonun takılı kalan kornası: iki borulu havalı korna; hava bittikçe pesleşir, boğulur, susar."""
    d = 6.2
    n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    sag = 1 - 0.05 * np.clip(t / 3.0, 0, 1) - 0.30 * np.clip((t - 3.0) / 3.0, 0, 1) ** 1.6 + 0.004 * smooth_noise(n, 11, r)
    y = np.zeros(n)
    for f0 in (233.0, 293.0):
        ph = 2 * np.pi * np.cumsum(f0 * sag) / SR
        y += np.tanh(sum(np.sin(k * ph) / k ** 0.75 for k in range(1, 12)) * 0.8)
    air = np.clip(1 - np.clip((t - 2.6) / 3.2, 0, 1) ** 1.4, 0, 1)
    y = lp(y, 2600) * air * (0.86 + 0.14 * np.clip(smooth_noise(n, 16, r) + 0.6, 0, 1)) + bp(nz, 900, 5000) * 0.10 * (1 - air * 0.5)
    y *= env_pts(n, [(0, 0), (0.03, 1), (5.2, 0.8), (d, 0)])
    return norm(reverb(y, ir(1.8, 1.6, r, STATION[:5], 2800, 900), 0.3), 0.7)


def crate_hit(r, i):
    """Asfalta düşen tahta kasa ve sebze: kısa, boş tahta tıkırtısı, ezilen yumuşak yük."""
    d = 0.5
    y = np.zeros(int(d * SR))
    for k in range(r.integers(2, 5)):
        add(y, modal([r.uniform(240, 420), r.uniform(700, 1100), r.uniform(1500, 2300)], [0.05, 0.03, 0.015], [1, .7, .4], 0.2, r), r.uniform(0, 0.12) * SR, r.uniform(0.4, 1.0))
    add(y, lp(click(0.12, r, 150, 900, 0.02), 800), 0.01 * SR, 0.6)
    return norm(trim(reverb(y, ir(1.0, 0.9, r, STATION[:4], 2600, 900), 0.18)))


def giant_step(r, i):
    """Sekiz yüz kiloluk ayak: göğüste duyulan pes vuruş, ezilen moloz, titreyen teneke."""
    d = 1.5
    n = int(d * SR)
    t = np.arange(n) / SR
    nz = r.standard_normal(n)
    y = thump(d, r.uniform(74, 84), 30, 0.26, r) * 2.2
    y += lp(nz, 240) * np.exp(-t / 0.13) * 2.6 + bp(nz, 300, 1500) * np.exp(-t / 0.05) * 0.55
    for _ in range(18):
        at = 0.02 + r.exponential(0.12)
        add(y, lp(click(0.05, r, 500, 4200, 0.006), 3000), min(at, d - 0.2) * SR, r.uniform(0.08, 0.35))
    add(y, modal([r.uniform(420, 560), 1230, 2410], [0.16, 0.09, 0.05], [1, .6, .3], 0.5, r) * (0.6 + 0.4 * np.sin(2 * np.pi * 34 * T(0.5))), 0.05 * SR, 0.12)
    return norm(trim(reverb(np.tanh(y * 0.5), ir(2.0, 1.8, r, STATION, 1700, 500), 0.38)))


def flare(r):
    """İşaret fişeği: kapağın çakılması, barutun parlaması, elden çıkıp uzaklaşan tıslama."""
    d = 1.5; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = np.zeros(n)
    add(y, bp(r.standard_normal(int(0.13 * SR)), 1800, 6500) * np.hanning(int(0.13 * SR)), 0.0, 0.7)
    puff = np.exp(-np.clip(t - 0.12, 0, None) * 9) * (t > 0.12)
    y += bp(nz, 260, 2600) * puff * 1.1
    his = np.clip((t - 0.13) / 0.05, 0, 1) * np.exp(-np.clip(t - 0.25, 0, None) * 1.9)
    y += bp(nz, 2300, 8200) * his * (0.75 + 0.35 * smooth_noise(n, 60, r)) * 0.55
    for _ in range(26):
        add(y, click(0.02, r, 1500, 7000, 0.003), r.uniform(0.15, d - 0.2) * SR, r.uniform(0.05, 0.22))
    return norm(np.tanh(reverb(y, ir(0.9, 0.8, r, STATION[:3], 4200, 1200), 0.14)[:int((d + 0.3) * SR)]), 0.8)


def flare_hiss(r):
    """Yerde yanan fişek: kesik kesik cızırtı, çıtırtı; başı sonu yumuşak."""
    d = 4.2; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = bp(nz, 2600, 7800) * np.clip(0.55 + 0.6 * smooth_noise(n, 22, r) + 0.25 * smooth_noise(n, 90, r), 0.05, 1.4) * 0.4 + bp(nz, 300, 900) * 0.12
    for _ in range(70):
        add(y, click(0.02, r, 1200, 7000, 0.003), r.uniform(0, d - 0.1) * SR, r.uniform(0.05, 0.35))
    return norm(y * env_pts(n, [(0, 0), (0.5, 1), (3.0, 0.85), (d, 0)]), 0.7)


if __name__ == "__main__":
    import sys
    want = sys.argv[1:]
    if not want or "kamyon" in want:
        save("truck_run", truck_run(R(901)))
        save("truck_crash", truck_crash(R(902)))
        save("truck_skid", truck_skid(R(903)))
        save("truck_horn", truck_horn(R(904)))
        for k in (1, 2, 3):
            save("crate_hit", crate_hit(R(920 + k), k), k)
    if not want or "dev" in want:
        for k in (1, 2, 3):
            save("giant_step", giant_step(R(910 + k), k), k)
    if not want or "fisek" in want:
        save("flare", flare(R(930)))
        save("flare_hiss", flare_hiss(R(931)))
    print("özel gece sesleri tamam")
