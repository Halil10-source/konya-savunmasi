"""Bölge devlerinin sesleri: kazancının ocağı, savrulan köz ve buhar; çengelcinin zinciri; anonsçunun hoparlörü.
Çevrimdışı sentez -> assets/sfx/. Çalıştır: python3 tools/gen_sfx_giants.py"""
import numpy as np
from gen_sfx import (SR, R, T, lp, hp, bp, add, smooth_noise, env_pts, norm, trim, ir, reverb, modal, click, scrape, thump, voice, STATION)
from gen_sfx_special import save


def rm(y, r, wet=0.25, rt=1.8, b=3000):
    return norm(trim(reverb(np.tanh(y), ir(rt * 1.15, rt, r, STATION, b, 800), wet)))


def furnace_open(r):
    """Paslı menteşe gıcırtısı, dökme kapağın çarpması, içeride kabaran ateşin uğultusu."""
    d = 1.7; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n); y = np.zeros(n)
    f = 520 + 260 * np.clip(t / 0.3, 0, 1) + 70 * smooth_noise(n, 30, r)
    gate = np.clip(np.sin(2 * np.pi * np.cumsum(34 + 22 * np.clip(t / 0.3, 0, 1)) / SR) * 3, 0, 1)
    p = 2 * np.pi * np.cumsum(f) / SR
    y += (np.sin(p) + 0.6 * np.sin(2.7 * p) + 0.4 * np.sin(4.1 * p)) * gate * env_pts(n, [(0, 0), (0.03, 0.5), (0.27, 0.6), (0.33, 0), (d, 0)]) * 0.5
    add(y, modal([190, 512, 870, 1490, 2630], [0.5, 0.34, 0.22, 0.12, 0.06], [1, .8, .6, .4, .3], 0.9, r) + thump(0.9, 120, 60, 0.07, r), 0.32 * SR, 1.1)
    roar_ = lp(nz, 420) * 2.2 + bp(nz, 500, 2200) * 0.4 * (0.6 + 0.5 * smooth_noise(n, 11, r))
    y += roar_ * env_pts(n, [(0, 0), (0.3, 0.02), (0.48, 0.8), (0.9, 0.5), (d, 0)])
    for _ in range(22):
        add(y, click(0.02, r, 1500, 6500, 0.003), (0.35 + r.uniform(0, 1.0)) * SR, r.uniform(0.05, 0.3))
    return rm(y, r, 0.22)


def coal_throw(r, i):
    """Kürek ağzından savrulan kütle: sac tıngırtısı ve ağır hava sesi."""
    d = 0.9; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    e = np.exp(-((t - 0.17) / 0.085) ** 2)
    y = (bp(nz, 240, 1100) * 1.8 + bp(nz, 1200, 3200) * 0.35) * e
    add(y, modal([r.uniform(700, 860), 1730, 3120, 4800], [0.22, 0.13, 0.07, 0.03], [1, .7, .4, .2], 0.5, r), 0.05 * SR, 0.3)
    for _ in range(12):
        add(y, click(0.03, r, 900, 4200, 0.004), r.uniform(0.02, 0.3) * SR, r.uniform(0.05, 0.25))
    return rm(y, r, 0.2, 1.2)


def coal_hit(r, i):
    """Köz asfalta düşer: dağılan taş çıtırtısı, kısa cızırtı."""
    d = 1.0; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = thump(d, 170, 80, 0.04, r) * 0.9 + bp(nz, 400, 2600) * np.exp(-t / 0.03) * 0.9
    for _ in range(20):
        add(y, lp(click(0.03, r, 1200, 5200, 0.004), 5200), min(r.exponential(0.09), 0.7) * SR, r.uniform(0.08, 0.4))
    y += hp(nz, 3600) * 0.13 * env_pts(n, [(0, 0), (0.05, 1), (0.4, 0.5), (d, 0)]) * (0.7 + 0.5 * smooth_noise(n, 40, r))
    return rm(y, r, 0.14, 1.0, 4000)


def steam(r, i):
    """Çatlayan kazandan basınçla kaçan buhar."""
    d = 2.4; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = (hp(nz, 1900) * 0.8 + bp(nz, 700, 2400) * 0.6 * (0.8 + 0.3 * smooth_noise(n, 24, r))) * env_pts(n, [(0, 0), (0.02, 1), (0.5, 0.75), (d, 0)])
    w = 2 * np.pi * np.cumsum(1760 * (1 - 0.13 * t / d) + 18 * smooth_noise(n, 8, r)) / SR
    y += np.sin(w) * 0.10 * env_pts(n, [(0, 0), (0.1, 1), (1.2, 0.6), (d, 0)])
    y = lp(y, 5200) + lp(y, 1500) * 0.5      # tiz cızırtı değil, dolgun basınç sesi
    return rm(y * 0.9, r, 0.2, 1.4, 4200)


def link(r, k=1.0):
    f = r.uniform(900, 1500) / k
    return modal([f, f * 1.71, f * 2.9, f * 4.3], [0.09, 0.06, 0.035, 0.02], [1, .8, .5, .3], 0.22, r)


def chain_swing(r):
    """Başın üstünde iki tur dönen kanca: her turda alçalıp yükselen hava sesi ve şıngırdayan halkalar."""
    d = 1.75; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n); y = np.zeros(n)
    for a in (0.42, 0.98, 1.4):
        e = np.exp(-((t - a) / 0.13) ** 2); y += (bp(nz, 160, 620) * 2.3 + bp(nz, 700, 1600) * 0.5) * e
    for _ in range(46):
        at = r.uniform(0.02, 1.5); add(y, link(r), at * SR, r.uniform(0.04, 0.22) * (0.5 + at))
    return rm(y, r, 0.2, 1.3)


def chain_hit(r, i):
    """Demir kancanın sipere saplanması."""
    d = 1.2; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = thump(d, 150, 62, 0.07, r) * 1.7 + bp(nz, 300, 3000) * np.exp(-t / 0.025) * 1.2
    add(y, modal([r.uniform(290, 340), 770, 1420, 2380, 3900], [0.55, 0.32, 0.2, 0.1, 0.05], [1, .8, .6, .4, .2], 1.0, r), 0, 0.8)
    for _ in range(14):
        add(y, link(r), (0.04 + r.exponential(0.12)) * SR, r.uniform(0.06, 0.25))
    return rm(y, r, 0.22, 1.6)


def chain_pull(r, i):
    """Gerilen zincir: halkalar birbirine oturur, siperin demiri inler."""
    d = 0.8; n = int(d * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k in range(9):
        add(y, link(r, 1.4), (0.01 + 0.028 * k + r.uniform(0, 0.012)) * SR, 0.42 * np.exp(-k * 0.16))
    f = r.uniform(150, 190) + 26 * smooth_noise(n, 22, r); p = 2 * np.pi * np.cumsum(f) / SR
    g = np.clip(np.sin(2 * np.pi * np.cumsum(41 + 9 * smooth_noise(n, 9, r)) / SR) * 2.5, 0, 1)
    y += (np.sin(p) + 0.7 * np.sin(2.4 * p) + 0.5 * np.sin(5.2 * p)) * g * 0.35 * env_pts(n, [(0, 0), (0.1, 1), (0.45, 0.7), (d, 0)])
    y += thump(d, 110, 60, 0.05, r) * 0.7
    return rm(y, r, 0.18, 1.2)


def chain_snap(r):
    """Zincir kopar: kırbaç gibi bir çatlama, yere saçılan halkalar."""
    d = 1.8; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = nz * np.exp(-t / 0.006) * 2.0 + bp(nz, 700, 5200) * np.exp(-t / 0.05) * 1.3 + thump(d, 210, 80, 0.05, r)
    add(y, modal([1180, 1960, 3240, 5120], [0.5, 0.33, 0.18, 0.08], [1, .8, .5, .3], 1.1, r), 0, 0.7)
    for _ in range(34):
        add(y, link(r, r.uniform(0.9, 1.5)), min(0.12 + r.exponential(0.3), d - 0.3) * SR, r.uniform(0.08, 0.34))
    return rm(y, r, 0.26, 1.9, 4500)


def tannoy(y, r, dr=3.0):
    """Huni hoparlör: dar bant, boru tınısı, bozulma."""
    y = bp(norm(y, 1.0), 420, 3300)
    y = y + 0.7 * bp(y, 780, 980) + 0.6 * bp(y, 1650, 2050)
    return np.tanh(norm(y, 1.0) * dr)


def horn_hum(r):
    """Amfi ısınır: şebeke uğultusu, cızırtı, tizleşen geri besleme."""
    d = 1.0; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = sum(np.sin(2 * np.pi * 50 * k * t + k) / k ** 0.5 for k in (1, 2, 3, 5, 7, 9, 12, 14)) * 0.16 * env_pts(n, [(0, 0), (0.08, 1), (d, 1)])
    y += bp(nz, 900, 3600) * 0.12 * (smooth_noise(n, 30, r) > 0.35)
    w = 2 * np.pi * np.cumsum(1180 + 420 * (t / d) ** 2) / SR
    y += np.sin(w) * (t / d) ** 3 * 0.8
    y[:int(0.012 * SR)] += r.standard_normal(int(0.012 * SR)) * 0.6
    return rm(tannoy(y, r, 1.6), r, 0.3, 1.6, 3600)


def horn_scream(r, i):
    """Dört hoparlörden birden çıkan kadın çığlığı: üst üste iki ses, bozuk anons cızırtısı, geri besleme, sokakta yankı."""
    d = 2.0; n = int(d * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f, g in ((r.uniform(560, 620), 1.0), (r.uniform(410, 450), 0.7)):
        v = voice(r, d, [(0, f * 0.8), (0.12, f * 1.45), (0.6, f * 1.3), (1, f * 0.7)], [(0, "a"), (0.4, "i"), (0.7, "a"), (1, "o")], rough=0.75, breath=0.6, hiss=0.3, scale=1.2,
                  amp=[(0, 0), (0.06, 1), (0.8, 0.95), (1, 0)], drive=5.0, tone=6500)
        add(y, norm(v[:n], 1.0), 0, g)
    w = 2 * np.pi * np.cumsum(2240 + 90 * np.sin(2 * np.pi * 6.3 * t) - 300 * t / d) / SR
    y += np.sin(w) * 0.22 * env_pts(n, [(0, 0), (0.3, 1), (1.6, 0.8), (d, 0)])
    y = tannoy(y, r, 4.0) * (0.86 + 0.14 * np.sin(2 * np.pi * 50 * t))
    out = np.zeros(int((d + 0.5) * SR))
    for dl, g in ((0.0, 1.0), (0.013, 0.7), (0.031, 0.5), (0.19, 0.28), (0.41, 0.16)):      # ayrı uzaklıktaki huniler, karşı cepheler
        add(out, y, dl * SR, g)
    return norm(trim(reverb(np.tanh(out * 0.9), ir(3.2, 2.8, r, STATION, 3600, 900), 0.36)))


def horn_break(r, i):
    """Vurulan hoparlör: teneke huni çöker, bobin cızlar."""
    d = 1.1; n = int(d * SR); t = np.arange(n) / SR; nz = r.standard_normal(n)
    y = bp(nz, 700, 5200) * np.exp(-t / 0.022) * 1.6 + modal([r.uniform(410, 520), 930, 1540, 2700, 4100], [0.4, 0.3, 0.18, 0.1, 0.05], [1, .9, .7, .4, .2], d, r)[:n] * 1.0
    z = tannoy(np.sign(np.sin(2 * np.pi * np.cumsum(180 + 900 * np.exp(-t / 0.1)) / SR)) * (r.standard_normal(n) * 0.5 + 0.6), r, 2.5)
    y += z * 0.4 * env_pts(n, [(0, 0), (0.03, 1), (0.22, 0.5), (0.4, 0), (d, 0)])
    return rm(y, r, 0.22, 1.4, 4500)


if __name__ == "__main__":
    save("furnace_open", furnace_open(R(1201))); save("chain_swing", chain_swing(R(1202))); save("chain_snap", chain_snap(R(1203))); save("horn_hum", horn_hum(R(1204)))
    for nm, fn, c in (("coal_throw", coal_throw, 2), ("coal_hit", coal_hit, 3), ("steam", steam, 2), ("chain_hit", chain_hit, 2), ("chain_pull", chain_pull, 3), ("horn_scream", horn_scream, 2), ("horn_break", horn_break, 2)):
        for k in range(1, c + 1):
            save(nm, fn(R(1210 + k + 17 * len(nm)), k), k)
    print("dev sesleri tamam")
