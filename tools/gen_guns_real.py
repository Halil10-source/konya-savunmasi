"""Silah sesleri: gerçek silahların dış mekân kayıtlarından (Free Firearm Sound Library, Ben Jaszczak, CC0 / kamu malı;
yansısı github.com/buddingmonkey/FreeFirearmsSFXLibrary). 192 kHz / 24 bit ana kayıtlardaki aynı atışın yakın, arka ve
orta mikrofonları hizalanıp katmanlanır, sokağın yankısı eklenir, tepe yumuşakça sınırlanır.

  python3 tools/gen_guns_real.py --src KLASÖR [ad ...]     KLASÖR: ana kayıtlar (yoksa indirilir), çıktı assets/sfx/<ad>_<n>.wav
"""
import json, os, re, subprocess, sys, urllib.parse, zlib
import numpy as np, soundfile as sf
from scipy import signal as ss

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "sfx")
BASE = "https://raw.githubusercontent.com/buddingmonkey/FreeFirearmsSFXLibrary/main/Master Tracks/"
DIRS = {"B": "1917", "C": "AK-47", "D": "AR-15", "G": "Carl Gustav M45_Swedish K", "K": "Model 12", "M": "Mosin Nagant", "O": "Nova",
	"P": "PPSh", "U": "SKS", "W": "Tikka"}
BODY = os.path.join(ROOT, "tools", "sfx_raw")
WK = 96000      # iç işlem hızı
SR = 44100

# ad: takımlar [(yakın, arka, orta/uzak)], atış sırası, süre, renk. k_*: katman düzeyleri (dB), eq: oktav bantlarının hedef dengesi (63 Hz .. 16 kHz, dB), wet: sokak yankısı, body: (gövde kayıtları, dB, kesim Hz),
# drive: yumuşak sınırlama, t20: atışın sönme süresi, tail: kuyruğu öne çıkarma (0..1)
GUNS = {
	"rifle": {"sets": [("C_25", "C_39", None), ("C_28", "C_42", None)], "pick": [(0, 0), (0, 2), (1, 1), (0, 3), (1, 3), (1, 0)], "dur": 1.7, "t20": 0.35, "behind": -3, "eq": (-7, -1, 0, 0, 0, -1, -3, -7, -14),
		"wet": 0.15, "drive": 2.6, "tail": 0.55,
		"body": (["rifle.t16.ogg", "rifle.t8.ogg", "rifle.t5.ogg", "rifle.t14.ogg"], 1, 4000)},
	"rifle2": {"sets": [("D_31", "D_27", None), ("D_32", "D_29", None)], "pick": [(0, 0), (0, 1), (1, 0), (0, 2), (1, 1)], "dur": 1.3, "t20": 0.35, "behind": -5, "eq": (-12, -5, -1, 0, 0, 0, -2, -5, -12),
		"wet": 0.12, "drive": 2.2, "tail": 0.5,
		"body": (["rifle2.t13.ogg", "rifle2.t16.ogg", "rifle2.t12.ogg", "rifle2.t10.ogg"], 1, 4000)},
	"smg": {"sets": [("G_25", "G_26", None), ("G_31", "G_32", None)], "pick": [(0, 0), (0, 1), (1, 0), (0, 2), (1, 1), (1, 2)], "dur": 0.8, "t20": 0.2, "behind": -2, "eq": (-16, -7, -1, 0, 0, -1, -3, -6, -13),
		"wet": 0.1, "drive": 2.4, "tail": 0.45,
		"body": (["smg.t11.ogg", "smg.t12.ogg", "smg.t10.ogg"], 1, 4500)},
	"smg2": {"sets": [("P_24", "P_25", None), ("P_30", "P_31", None)], "pick": [(0, 0), (0, 1), (1, 0), (0, 2), (1, 2), (1, 3)], "dur": 0.85, "t20": 0.2, "behind": -1, "eq": (-15, -5, 0, 0, -1, 0, -2, -6, -13),
		"wet": 0.1, "drive": 2.6, "tail": 0.4,
		"body": (["smg.t15.ogg", "smg.t11.ogg", "smg.t10.ogg"], 0, 4000)},
	"mg": {"sets": [("B_23", "B_17", "B_15"), ("B_24", "B_18", "B_16")], "pick": [(0, 0), (1, 0), (0, 1), (1, 1)], "dur": 0.9, "t20": 0.25, "behind": 0, "mid": -8, "eq": (-4, 0, 0, -1, -2, -3, -5, -10, -17),
		"wet": 0.2, "drive": 3.4, "tail": 0.5,
		"body": (["mg.t8.ogg", "mg.t15.ogg", "mg.t16.ogg", "mg.t4.ogg"], 3, 4000), "clack": ("C_13", -15, 0.045)},
	"shotgun": {"sets": [("K_20", "K_19", None), ("K_22", "K_21", None), ("O_19", "O_18", "O_14"), ("O_21", "O_20", "O_16")], "pick": [(0, 0), (1, 0), (2, 0), (3, 1), (0, 1)], "dur": 2.1, "t20": 0.9, "behind": -1, "mid": -9,
		"eq": (-3, 0, 0, -1, -3, -4, -7, -11, -18), "wet": 0.28, "drive": 3.2, "tail": 0.6,
		"body": (["shotgun.t7.ogg", "shotgun.t0.ogg", "shotgun.t16.ogg", "shotgun.t6.ogg"], 1, 3000)},
	"sniper": {"sets": [("M_19", "M_20", None), ("M_21", "M_22", None), ("W_29", "W_28", None)], "pick": [(0, 0), (1, 1), (0, 2), (1, 2)], "dur": 3.4, "t20": 1.6, "behind": -2, "eq": (-2, 0, -1, -1, -1, -2, -4, -8, -15),
		"wet": 0.15, "drive": 3.6, "tail": 0.65,
		"body": (["sniper.t11.ogg", "sniper.t14.ogg", "sniper.t0.ogg", "sniper.t5.ogg"], 3, 4000)},
}


def track(src, n):
	f = os.path.join(src, n + ".wav")
	if not os.path.exists(f):
		subprocess.run(["curl", "-sSL", "--retry", "3", "-A", "asset-fetch/1.0", "-o", f, BASE.split("Master")[0] + urllib.parse.quote("Master Tracks/%s/%s.wav" % (DIRS[n[0]], n))], check=True)
	x, sr = sf.read(f, dtype="float64")
	x = x.reshape(len(x), -1)[:, :2]
	if x.shape[1] == 1:
		x = np.repeat(x, 2, 1)
	return ss.resample_poly(x, WK, sr, axis=0) if sr != WK else x


def onsets(x, gap=0.9):
	"""Atışların başı: 4 ms'lik pencerelerde ani 10 dB sıçrama."""
	m = np.abs(x).max(1)
	h = int(WK * 0.004)
	n = len(m) // h
	e = 20 * np.log10(np.sqrt((m[:n * h].reshape(n, h) ** 2).mean(1)) / (np.abs(m).max() + 1e-12) + 1e-7)
	on, last = [], -1e9
	for i in range(1, n):
		if e[i] > -20 and e[i] - e[max(0, i - 5):i].min() > 10 and (i - last) * h > gap * WK:
			a = max(0, (i - 1) * h)
			seg = m[a:a + 3 * h]
			on.append(a + int(np.argmax(seg > 0.12 * seg.max())))
			last = i
	return on


def match(x, want, k=0.85):
	"""Oktav bantlarını hedef dengeye çeker (en küçük evreli süzgeç: vuruşun önüne yankı düşmez)."""
	n = 1 << 15
	fr = np.fft.rfftfreq(n, 1 / WK)
	P = (np.abs(np.fft.rfft(x[:int(0.4 * WK)] * np.linspace(1, 0.2, len(x[:int(0.4 * WK)]))[:, None], n, axis=0)) ** 2).mean(1)
	c = 63 * 2.0 ** np.arange(9)
	have = np.array([10 * np.log10(P[(fr >= f / 1.41) & (fr < f * 1.41)].sum() + 1e-12) for f in c])
	d = np.array(want) - have
	d = np.clip((d - np.median(d)) * k, -22, 18)
	g = np.interp(np.log2(np.maximum(fr, 20)), np.log2(c), d)
	L = np.concatenate([g, g[-2:0:-1]]) * np.log(10) / 20
	cp = np.fft.ifft(L).real
	w = np.zeros(n); w[0] = 1; w[1:n // 2] = 2; w[n // 2] = 1
	h = np.fft.ifft(np.exp(np.fft.fft(cp * w))).real[:8192] * np.concatenate([np.ones(4096), np.linspace(1, 0, 4096)])
	return np.stack([ss.fftconvolve(x[:, i], h)[:len(x)] for i in range(2)], 1)


def street(x, r, rt=1.5, wet=0.2):
	"""Boş caddenin yankısı: karşı cepheden birkaç boğuk dönüş ve usulca kabarıp sönen dağınık kuyruk (çıtırtısız)."""
	n = int(rt * 1.2 * WK)
	t = np.arange(n) / WK
	h = np.zeros((n, 2))
	b, a = ss.butter(1, [140, 1500], "band", fs=WK)
	for c in range(2):
		no = r.standard_normal(n) * np.exp(-6.9 * t / rt) * np.clip((t - 0.03) / 0.16, 0, 1) ** 1.5
		h[:, c] = ss.lfilter(b, a, no) * 0.05
		for k, at in enumerate([0.052, 0.094, 0.171]):
			p = int((at + r.uniform(-0.006, 0.006)) * WK)
			w = int(0.0016 * WK * (1 + k))
			h[p:p + w, c] += np.hanning(w) / w * 26 * 0.62 ** k * (0.8 if c else 1.0)
	y = np.stack([ss.fftconvolve(x[:, c], h[:, c])[:len(x)] for c in range(2)], 1)
	return x + y * (np.abs(x).max() / (np.abs(y).max() + 1e-9)) * wet


def shot(src, g, i, r, cache):
	st, k = g["sets"][g["pick"][i][0]], g["pick"][i][1]
	N = int((g["dur"] + 0.25) * WK)
	y = np.zeros((N, 2))
	for j, n in enumerate(st):
		if n is None:
			continue
		if n not in cache:
			x = track(src, n)
			cache[n] = (x, onsets(x))
		x, on = cache[n]
		a = on[min(k, len(on) - 1)] - int(0.0015 * WK)
		s = x[max(0, a):a + N]
		nxt = [o for o in on if o > a + 0.3 * WK]
		if nxt and nxt[0] - a < N:      # sonraki atış girmesin
			s = s[:nxt[0] - a - int(0.02 * WK)]
		s = s / np.abs(s).max() * 10 ** ([0, g.get("behind", -3), g.get("mid", -8)][j] / 20)
		y[:len(s)] += s
	b = ss.butter(2, 32, "high", fs=WK, output="sos")
	y = ss.sosfilt(b, y, axis=0)
	y = match(y, g["eq"])
	y /= np.abs(y).max()
	if "clack" in g:      # mekanizmanın çarpması: atıştan hemen sonra
		n, cdb, at = g["clack"]
		c = track(src, n) if n not in cache else cache[n][0]
		cache.setdefault(n, (c, onsets(c)))
		a = cache[n][1][0]
		s = c[a:a + int(0.16 * WK)]
		s = s / np.abs(s).max() * 10 ** (cdb / 20) * np.linspace(1, 0, len(s))[:, None]
		p = int(at * WK)
		y[p:p + len(s)] += s
	if "body" in g:      # gövde: yakın mikrofonun yutmadığı tok patlama, gerçek çatlamanın hemen altından girer
		fs, bdb, cut = g["body"]
		f = fs[i % len(fs)]
		if f not in cache:
			x, sr = sf.read(os.path.join(BODY, f), dtype="float64")
			cache[f] = ss.resample_poly(x if x.ndim == 2 else np.stack([x, x], 1), WK, sr, axis=0)
		c = cache[f]
		h = int(0.004 * WK)
		e = np.sqrt((c[:len(c) // h * h].mean(1).reshape(-1, h) ** 2).mean(1))
		k = q = int(np.argmax(e))
		while q > 0 and k - q < 12 and e[q - 1] > 0.15 * e[k]:
			q -= 1
		a = max(0, q * h - int(0.001 * WK))
		late = [j for j in range(k + 55, len(e) - 1) if e[j] > 0.5 * e[k] and e[j] > 4.0 * e[j - 4:j].min()]      # ikinci bir atış varsa ondan önce biter
		c = c.copy()
		if late:
			z, w = late[0] * h - h, int(0.05 * WK)
			c[z - w:z] *= np.linspace(1, 0, w)[:, None]
			c[z:] = 0
		c = ss.sosfilt(ss.butter(2, cut, "low", fs=WK, output="sos"), c[a:a + N], axis=0)
		c = c / np.abs(c).max() * 10 ** (bdb / 20)
		p = int(0.002 * WK)
		y[p:p + len(c)] += c[:N - p]
	y = street(y, r, wet=g["wet"])
	# kuyruk: ani vuruştan sonra sıkıştırıcı bırakınca oda duyulur (gerçek mikrofonların davranışı)
	e = np.abs(y).max(1)
	al = np.exp(-1 / (0.05 * WK))
	env = ss.lfilter([1 - al], [1, -al], e)
	env = np.maximum(env, 1e-5)
	gain = np.minimum((env.max() / env) ** (0.45 * g["tail"]), 10 ** (14 * g["tail"] / 20))
	gain[:int(0.012 * WK)] = 1.0
	gain = ss.lfilter([0.004], [1, -0.996], gain - 1) + 1
	y = y * gain[:, None]
	y /= np.abs(y).max()
	y = np.tanh(y * g["drive"]) / np.tanh(g["drive"])
	y = ss.resample_poly(y, SR, WK, axis=0)[:int(g["dur"] * SR)]
	# sönüm: atış -20 dB'ye "t20" sn'de insin (seri atışta sesler birbirine bulaşmasın)
	h = int(0.01 * SR)
	e = np.sqrt((y[:len(y) // h * h].mean(1).reshape(-1, h) ** 2).mean(1))
	k = int(np.argmax(e))
	low = np.where(e[k:] > 0.1 * e[k])[0][-1] * 0.01
	if low > g["t20"]:
		t = np.maximum(0, np.arange(len(y)) / SR - k * 0.01 - 0.03)
		y *= np.maximum(0.3, np.exp(-t * 2.3 * (1 / g["t20"] - 1 / low)))[:, None]      # yankısı kalır
	n = int(0.3 * g["dur"] * SR)
	y[-n:] *= (np.cos(np.linspace(0, np.pi, n)) * 0.5 + 0.5)[:, None] ** 1.3
	return y / np.abs(y).max() * 0.94


def save(n, i, y, out=OUT):
	sf.write(os.path.join(out, "%s_%d.wav" % (n, i)), y, SR, subtype="PCM_16")


def main():
	a = sys.argv[1:]
	src = a[a.index("--src") + 1] if "--src" in a else os.path.join(ROOT, "tools", "guns_src")
	out = a[a.index("--out") + 1] if "--out" in a else OUT
	os.makedirs(src, exist_ok=True)
	only = [x for x in a if x in GUNS] or list(GUNS)
	for n in only:
		cache = {}
		g = GUNS[n]
		for i in range(len(g["pick"])):
			save(n, i + 1, shot(src, g, i, np.random.default_rng(zlib.crc32(n.encode()) + i), cache), out)
		print(n, len(g["pick"]), flush=True)


if __name__ == "__main__" and "--mech" not in sys.argv:
	main()


# --- silahın mekanik sesleri (gerçek kayıt): ad -> çeşitler; her çeşit [(kayıt, başlangıç sn)] sıralı parçalar, gürlük dB
MECH = {
	"reload": (-15, [[("C_11", 0.0), ("C_10", 0.55)], [("D_5", 0.0), ("D_4", 0.55)], [("P_6", 0.0), ("P_7", 0.55)]]),      # boş şarjör çıkar, dolusu takılır
	"reload_done": (-11, [[("C_12", 0.0), ("C_13", 0.22)], [("C_14", 0.0)], [("P_8", 0.0)]]),      # kurma kolu
	"pump": (-12, [[("K_2", 0.0)], [("O_6", 0.0)]]),
	"bolt": (-11, [[("M_14", 0.0)], [("B_10", 0.0)]]),
	"dry": (-15, [[("C_7", 0.0)], [("C_6", 0.0)]]),
}


LEVEL = {"rifle": -6.5, "rifle2": -8, "smg": -8.5, "smg2": -8.5, "mg": -6.5, "shotgun": -5, "sniper": -4.5}      # aynı silahın çeşitleri aynı gürlükte


def even(out):
	from gen_sfx_real import loud
	for n, want in LEVEL.items():
		for f in sorted(f for f in os.listdir(out) if re.fullmatch(n + r"_\d+\.wav", f)):
			y, sr = sf.read(os.path.join(out, f), dtype="float64")
			for _ in range(3):      # sınırlayıcı biraz geri alır: birkaç kez yaklaş
				y *= 10 ** (np.clip(want - loud(y.mean(1), sr), -8, 6) / 20)
				m = np.abs(y)
				y = np.where(m > 0.72, np.sign(y) * (0.72 + 0.23 * np.tanh((m - 0.72) / 0.23)), y)
			sf.write(os.path.join(out, f), y, sr, subtype="PCM_16")


def mech(src, out):
	import json
	from gen_sfx_real import loud
	man = json.load(open(os.path.join(out, "sfx.json")))
	for n, (want, vs) in MECH.items():
		for i, parts in enumerate(vs):
			y = np.zeros(int(2.2 * SR)); end = 0
			for f, at in parts:
				x, sr = sf.read(os.path.join(src, f + ".wav"), dtype="float64")
				x = x.mean(1) if x.ndim > 1 else x
				x = ss.resample_poly(x, SR, sr)
				x = ss.sosfiltfilt(ss.butter(2, 90 / (SR / 2), "high", output="sos"), x)
				h = int(0.005 * SR)
				e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1))
				on = np.where(e > 0.07 * e.max())[0]
				if on[0] * h > 0 and (on[-1] - on[0]) * h > 1.1 * SR:      # kayıtta işlem yineleniyorsa yalnız ilki
					gap = [j for j in range(len(on) - 1) if on[j + 1] - on[j] > 50]
					if gap:
						on = on[:gap[0] + 1]
				x = x[max(0, on[0] * h - int(0.004 * SR)):min(len(x), (on[-1] + 16) * h)][:int(1.1 * SR)].copy()
				r = min(len(x), int(0.08 * SR)); x[-r:] *= np.linspace(1, 0, r)
				x *= 10 ** ((want - loud(x, SR)) / 20)
				a = int(at * SR); x = x[:len(y) - a]
				y[a:a + len(x)] += x; end = max(end, a + len(x))
			y = y[:end]; y *= min(1.0, 0.95 / np.abs(y).max())
			sf.write(os.path.join(out, "%s_%d.wav" % (n, i + 1)), y, SR, subtype="PCM_16")
			print("%s_%d %.2f sn" % (n, i + 1, len(y) / SR))
		man["one"][n] = len(vs)
	even(out)
	for n in GUNS:
		k = len([f for f in os.listdir(out) if re.fullmatch(n + r"_\d+\.wav", f)])
		if k:
			man["one"][n] = k
	man["one"] = dict(sorted(man["one"].items()))
	json.dump(man, open(os.path.join(out, "sfx.json"), "w"), indent=1)


if __name__ == "__main__" and "--mech" in sys.argv:
	mech(sys.argv[sys.argv.index("--src") + 1], sys.argv[sys.argv.index("--out") + 1])
