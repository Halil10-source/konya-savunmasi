## Oyunun bütün sayısal ayarları burada. Denge ayarı için sadece bu dosyayı değiştirmen yeterli.
extends RefCounted

const CITY_NAME := "Konya"
const AREA_NAME := "Alaaddin Tepesi"
const NEXT_CITY := "Ankara"

const FUEL_TARGET := 60.0
const DAY_HOURS := 8
const CAMP_MAX_HP := 220.0
const CAMP_DAILY_HEAL := 25.0
const BARRICADE_HP := 320.0

const START_FUEL := 0.0
const START_AMMO := 60
const START_SCRAP := 20
const START_SURVIVORS := 3

# Hayatta kalanlar (savunma noktalarındaki ekip)
const SURVIVOR_RANGE := 520.0
const SURVIVOR_COOLDOWN := 1.05
const SURVIVOR_ACCURACY := 0.7
const SURVIVOR_DAMAGE := 14.0

# Birimler
const HERO_SPEED := 130.0
const HERO_HP := 140.0
const HERO_RANGE := 560.0
const SURVIVOR_SPEED := 100.0
const RESCUE_SPEED := 125.0
const SURVIVOR_HP := 60.0
const MAX_PER_MEVZI := 4

# Gece gelen sağ kalanlar
const RESCUE_MIN := 1
const RESCUE_MAX := 2

const ZOMBIES := {
	"walker": {"name": "Yürüyen", "hp": 40.0, "speed": 40.0, "dmg": 6.0, "radius": 11.0,
		"color": Color(0.5, 0.6, 0.42), "scrap": 0},
	"runner": {"name": "Koşucu", "hp": 22.0, "speed": 82.0, "dmg": 4.0, "radius": 9.0,
		"color": Color(0.66, 0.55, 0.45), "scrap": 0},
	"brute": {"name": "İri", "hp": 190.0, "speed": 27.0, "dmg": 18.0, "radius": 17.0,
		"color": Color(0.36, 0.4, 0.32), "scrap": 2},
	"boss": {"name": "Dev", "hp": 1300.0, "speed": 19.0, "dmg": 45.0, "radius": 28.0,
		"color": Color(0.45, 0.28, 0.26), "scrap": 25},
}

const WEAPON_ORDER := ["tabanca", "pompali", "tufek"]
const WEAPONS := {
	"tabanca": {"name": "Tabanca", "damage": 20.0, "cooldown": 0.32, "mag": 12, "reload": 1.1,
		"pellets": 1, "spread": 0.0, "assist": 26.0, "auto": false, "infinite": true, "cost": 0},
	"pompali": {"name": "Pompalı", "damage": 15.0, "cooldown": 0.85, "mag": 6, "reload": 2.0,
		"pellets": 7, "spread": 38.0, "assist": 0.0, "auto": false, "infinite": false, "cost": 40},
	"tufek": {"name": "Otomatik tüfek", "damage": 16.0, "cooldown": 0.1, "mag": 30, "reload": 1.8,
		"pellets": 1, "spread": 0.0, "assist": 22.0, "auto": true, "infinite": false, "cost": 90},
}

const ACTIONS := [
	{"id": "fuel", "name": "Benzin ara", "hours": 3,
		"desc": "Terk edilmiş araçlar. +5–10 L. %10 risk: biri kaybolur."},
	{"id": "ammo", "name": "Cephane ara", "hours": 2, "desc": "Karakol ve dükkânlar. +30–60 mermi."},
	{"id": "scrap", "name": "Malzeme topla", "hours": 2, "desc": "Tahta, hurda, kum torbası. +15–25 malzeme."},
	{"id": "people", "name": "Hayatta kalan ara", "hours": 3, "desc": "%55 ihtimalle ekibe biri katılır."},
	{"id": "repair", "name": "Barikatları onar", "hours": 1, "desc": "Bütün barikatlar %40 onarılır. 10 malzeme."},
	{"id": "meal", "name": "Etli ekmek ziyafeti", "hours": 1, "desc": "Kamp +40 can, bu gece ekip %25 hızlı ateş eder."},
]
const REPAIR_COST := 10
const FORTIFY_COST := 35
const FORTIFY_AMOUNT := 60.0

const DAY_COLOR := Color(1.0, 0.97, 0.92)
const NIGHT_COLOR := Color(0.27, 0.31, 0.48)


## n. gecenin zombi listesi
static func night_wave(n: int, final_night: bool, rng: RandomNumberGenerator) -> Array:
	var level := n + (1 if final_night else 0)
	var count := 10 + level * 5
	var wave: Array = []
	for i in count:
		var r := rng.randf()
		var t := "walker"
		if level >= 2 and r < minf(0.35, 0.1 * level):
			t = "runner"
		elif level >= 3 and r > 1.0 - minf(0.18, 0.04 * level):
			t = "brute"
		wave.append(t)
	if final_night:
		wave.append("brute")
		wave.append("brute")
		wave.insert(int(wave.size() * 0.6), "boss")
	return wave
