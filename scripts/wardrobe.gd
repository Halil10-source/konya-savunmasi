class_name Wardrobe
extends RefCounted
## Aynı kılıktaki zombiler kopya gibi durmasın: her birinin gömleği ve pantolonu başka renk.
## Gölgelendirici, kılığın kumaşını renginden tanır; deri, kan, yara, eldiven, kemer olduğu gibi kalır.

## Boyalar: rengin parlaklığa göre çarpanı.
const DYE := {
	"ak": Vector3(0.940, 0.919, 0.871),
	"krem": Vector3(0.937, 0.873, 0.758),
	"gri": Vector3(0.711, 0.721, 0.737),
	"lacivert": Vector3(0.551, 0.626, 0.777),
	"mavi": Vector3(0.748, 0.832, 0.953),
	"zeytin": Vector3(0.767, 0.767, 0.613),
	"bordo": Vector3(0.871, 0.514, 0.505),
	"hardal": Vector3(0.910, 0.758, 0.542),
	"camgobegi": Vector3(0.688, 0.820, 0.820),
	"kahve": Vector3(0.859, 0.706, 0.596),
	"komur": Vector3(0.499, 0.499, 0.506),
	"yesil": Vector3(0.620, 0.725, 0.600),
	"kirmizi": Vector3(1.255, 0.614, 0.558),
	"mor": Vector3(0.704, 0.627, 0.714),
	"kum": Vector3(1.039, 0.934, 0.790),
	"turuncu": Vector3(1.244, 0.797, 0.512),
	"kot": Vector3(0.839, 0.906, 1.033),
	"kkot": Vector3(0.628, 0.684, 0.801),
}
## u: üst giysinin kumaş rengi (birim yön) ve tutma eşiği, u0: en koyu boyanan parlaklık; l, l0: alt giysi.
## z: kolun ve bacağın nereye kadar giysili olduğu; v: seçenekler (üst, alt).
const SET := {
	"walker": {"u": Vector4(0.5745, 0.5788, 0.5788, 0.988), "u0": 0.270, "l": Vector4(0.5838, 0.5643, 0.5838, 0.988), "l0": 0.090, "z": Vector2(0.34, 0.75), "g": 0.78, "v": [["mavi", "kahve"], ["bordo", "kkot"], ["zeytin", "komur"], ["krem", "kahve"], ["gri", "kum"]]},
	"walker2": {"u": Vector4(0.5088, 0.6178, 0.5996, 0.984), "u0": 0.130, "l": Vector4(0.6392, 0.5673, 0.5193, 0.984), "l0": 0.120, "z": Vector2(0.62, 0.75), "v": [["bordo", "komur"], ["krem", "kkot"], ["mor", "gri"], ["hardal", "kahve"], ["mavi", "kum"]]},
	"walker3": {"u": Vector4(0.6165, 0.5789, 0.5338, 0.984), "u0": 0.100, "l": Vector4(0.6165, 0.5789, 0.5338, 0.984), "l0": 0.100, "z": Vector2(0.62, 0.75), "v": [["lacivert", "lacivert"], ["komur", "komur"], ["zeytin", "zeytin"], ["krem", "krem"], ["bordo", "bordo"]]},
	"walker4": {"u": Vector4(0.6184, 0.6106, 0.4947, 0.988), "u0": 0.120, "l": Vector4(0.6268, 0.6007, 0.4962, 0.984), "l0": 0.100, "z": Vector2(0.62, 0.75), "v": [["kum", "kum"], ["gri", "kot"], ["kahve", "zeytin"], ["mavi", "komur"]]},
	"walker5": {"u": Vector4(0.4986, 0.5511, 0.6691, 0.984), "u0": 0.130, "l": Vector4(0.5552, 0.5552, 0.6193, 0.986), "l0": 0.090, "z": Vector2(0.62, 0.75), "v": [["krem", "kahve"], ["bordo", "komur"], ["zeytin", "kum"], ["ak", "kkot"], ["hardal", "kot"]]},
	"walker6": {"u": Vector4(0.5575, 0.5843, 0.5897, 0.986), "u0": 0.200, "l": Vector4(0.5575, 0.5843, 0.5897, 0.986), "l0": 0.200, "z": Vector2(0.62, 0.75), "g": 0.82, "v": [["krem", "krem"], ["mor", "mor"], ["mavi", "mavi"], ["hardal", "hardal"], ["camgobegi", "camgobegi"]]},
	"walker7": {"u": Vector4(0.5185, 0.5536, 0.6517, 0.986), "u0": 0.130, "l": Vector4(0.5185, 0.5536, 0.6517, 0.986), "l0": 0.130, "z": Vector2(0.62, 0.75), "v": [["gri", "gri"], ["zeytin", "zeytin"], ["kahve", "kahve"], ["lacivert", "lacivert"]]},
	"office": {"u": Vector4(0.5645, 0.5645, 0.6022, 0.990), "u0": 0.100, "l": Vector4(0.5645, 0.5645, 0.6022, 0.990), "l0": 0.100, "z": Vector2(0.62, 0.75), "v": [["lacivert", "lacivert"], ["kahve", "kahve"], ["komur", "komur"], ["kum", "kum"]]},
	"coat": {"u": Vector4(0.7291, 0.5368, 0.4246, 0.986), "u0": 0.130, "l": Vector4(0.7291, 0.5368, 0.4246, 0.986), "l0": 0.130, "z": Vector2(0.62, 0.75), "v": [["komur", "komur"], ["zeytin", "zeytin"], ["lacivert", "lacivert"], ["gri", "gri"], ["bordo", "bordo"]]},
	"runner": {"u": Vector4(0.8128, 0.4417, 0.3799, 0.930), "u0": 0.055, "l": Vector4(0.6030, 0.5641, 0.5641, 0.988), "l0": 0.100, "z": Vector2(0.34, 0.75), "v": [["lacivert", "komur"], ["yesil", "kkot"], ["hardal", "komur"], ["ak", "kkot"], ["gri", "kahve"]]},
	"runner2": {"u": Vector4(0.6019, 0.5434, 0.5852, 0.988), "u0": 0.130, "l": Vector4(0.5626, 0.5626, 0.6058, 0.986), "l0": 0.100, "z": Vector2(0.62, 0.75), "v": [["bordo", "komur"], ["camgobegi", "kahve"], ["ak", "kkot"], ["hardal", "gri"], ["zeytin", "kum"]]},
	"runner3": {"u": Vector4(0.5581, 0.5581, 0.6140, 0.988), "u0": 0.100, "l": Vector4(0.5940, 0.5561, 0.5813, 0.988), "l0": 0.090, "z": Vector2(0.62, 0.75), "v": [["bordo", "komur"], ["zeytin", "kot"], ["gri", "kahve"], ["kum", "komur"]]},
	"runner4": {"u": Vector4(0.8554, 0.4633, 0.2317, 0.900), "u0": 0.070, "l": Vector4(0.5812, 0.5696, 0.5812, 0.986), "l0": 0.100, "z": Vector2(0.80, 0.75), "v": [["camgobegi", "kahve"], ["kirmizi", "komur"], ["yesil", "kkot"], ["mavi", "gri"]]},
	"runner5": {"u": Vector4(0.7236, 0.5848, 0.3667, 0.980), "u0": 0.120, "l": Vector4(0.5727, 0.5993, 0.5594, 0.986), "l0": 0.090, "z": Vector2(0.34, 0.48), "v": [["kirmizi", "komur"], ["lacivert", "ak"], ["yesil", "kkot"], ["mor", "komur"]]},
	"soldier": {"u": Vector4(0.6131, 0.6131, 0.4982, 0.984), "u0": 0.100, "l": Vector4(0.6131, 0.6131, 0.4982, 0.984), "l0": 0.100, "z": Vector2(0.62, 0.75), "v": [["kum", "kum"], ["gri", "gri"], ["kahve", "kahve"]]},
	"brute": {"l": Vector4(0.5901, 0.5644, 0.5773, 0.986), "l0": 0.090, "z": Vector2(0.62, 0.75), "v": [["", "kahve"], ["", "kkot"], ["", "zeytin"]]},
	"brute2": {"l": Vector4(0.6107, 0.5725, 0.5471, 0.988), "l0": 0.100, "z": Vector2(0.62, 0.75), "v": [["", "kkot"], ["", "kahve"], ["", "zeytin"]]},
	"bloater": {"l": Vector4(0.6401, 0.5803, 0.5035, 0.988), "l0": 0.130, "z": Vector2(0.62, 0.75), "v": [["", "kkot"], ["", "komur"], ["", "kahve"]]},
	"bloater2": {"u": Vector4(0.5092, 0.5955, 0.6214, 0.984), "u0": 0.120, "l": Vector4(0.5092, 0.5955, 0.6214, 0.984), "l0": 0.120, "z": Vector2(0.62, 0.75), "v": [["bordo", "bordo"], ["mor", "mor"], ["zeytin", "zeytin"], ["hardal", "hardal"]]},
	"climber2": {"u": Vector4(0.5191, 0.5562, 0.6489, 0.986), "u0": 0.110, "l": Vector4(0.5191, 0.5562, 0.6489, 0.986), "l0": 0.110, "z": Vector2(0.62, 0.75), "v": [["kahve", "kahve"], ["zeytin", "zeytin"], ["gri", "gri"]]},
}

## Ayakkabılar: kara, kahve, füme, toprağa batmış; koşanlarda ara sıra kirli spor ayakkabı.
const SHOES := [Vector3(0.46, 0.44, 0.43), Vector3(0.68, 0.52, 0.41), Vector3(0.51, 0.51, 0.55), Vector3(0.40, 0.36, 0.33), Vector3(0.58, 0.49, 0.42)]
const SNEAKER := Vector3(0.86, 0.86, 0.87)
const BARE := ["walker6", "bride", "bloater2", "boss", "climber", "charred", "charred2"]     # yalınayak ya da kendi yanık botuyla
const TALL := ["walker4", "soldier", "soldier2", "fireman", "coat", "walker7", "climber2"]    # botun boğazı görünür

static var _last := {}


## Bizimkilerin botu (sıra ile, yan yana iki kişi aynı giymez).
static func boots(view, i: int) -> void:
	var c: Vector3 = SHOES[i % SHOES.size()]
	view.param("shoe", Vector4(c.x, c.y, c.z, 0.80))


## Yeni zombinin giysisi. Kılığın kendi rengi de seçeneklerden biridir; peş peşe gelen iki kişi aynı rengi giymez.
static func dress(z, rng: RandomNumberGenerator) -> void:
	z.dye = []
	if not z.sheet in BARE:
		var sh: Vector3 = SHOES[rng.randi() % SHOES.size()]
		if z.sheet.begins_with("runner") and rng.randf() < 0.3:
			sh = SNEAKER
		sh *= rng.randf_range(0.9, 1.1)
		z.view.param("shoe", Vector4(sh.x, sh.y, sh.z, 0.79 if z.sheet in TALL else 0.82))
	var q: Dictionary = SET.get(z.sheet, {})
	if q.is_empty():
		return
	var n: int = q["v"].size() + 1
	var i: int = (int(_last.get(z.sheet, rng.randi() % n)) + 1 + rng.randi() % (n - 1)) % n
	_last[z.sheet] = i
	if i == 0:
		return
	var g: float = float(q.get("g", 1.0)) * rng.randf_range(0.88, 1.1)
	var c: Array = q["v"][i - 1]
	z.dye = [DYE[c[0]] * g if c[0] != "" else Vector3.ZERO, DYE[c[1]] * g if c[1] != "" else Vector3.ZERO]
	z.view.param("dye_z", q["z"])
	for k in 2:
		var d: Vector3 = z.dye[k]
		if d == Vector3.ZERO:
			continue
		z.view.param("dye_ku" if k == 0 else "dye_kl", q["u" if k == 0 else "l"])
		z.view.param("dye_u" if k == 0 else "dye_l", Vector4(d.x, d.y, d.z, q["u0" if k == 0 else "l0"]))


## Kopan parçanın boyası: [kumaş rengi, boya]; parça başka bir kılıktan ödünçse o kılığın kumaşı aranır. Boş: olduğu gibi.
static func scrap(z, part: String) -> Array:
	var q: Dictionary = SET.get(z.gib, {})
	var lower := part in ["leg", "shin", "pelvis"]
	var k := "l" if lower else "u"
	if z.dye.is_empty() or not q.has(k) or not (lower or part in ["torso", "arm", "fore"]):
		return []
	var d: Vector3 = z.dye[1 if lower else 0]
	return [] if d == Vector3.ZERO else [q[k], Vector4(d.x, d.y, d.z, q[k + "0"])]
