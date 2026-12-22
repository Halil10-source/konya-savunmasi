## Sıkı paketli karakter sayfası (tools/pack_sheets.py): dokular, klipler, kare tablosu ve ölçülmüş noktalar.
extends RefCounted

var name := ""
var tex: Texture2D
var aux: Texture2D
var flow: Texture2D
var ss := 1.75
var clips := {}
var tab := PackedInt32Array()      # kare başına 6: x, y, w, h, ox*4, oy*4
var pts := PackedInt32Array()      # kare başına nokta sayısı * 2 (1/16 oyun pikseli)
var pt_i := {}
var pt_n := 0

const DIR := "res://assets/characters/"


static func exists(n: String) -> bool:
	return FileAccess.file_exists(DIR + n + ".json")


static func open(n: String) -> RefCounted:
	var js = JSON.parse_string(FileAccess.get_file_as_string(DIR + n + ".json"))
	if not (js is Dictionary):
		return null
	var s = load("res://scripts/human_sheet.gd").new()
	s.name = n
	s.ss = float(js["ss"])
	s.tex = _tex(DIR + n + ".png")
	s.aux = _tex(DIR + n + "_a.png")
	s.flow = _tex(DIR + n + "_f.png")
	s.tab = _i16(js["tab"])
	s.pts = _i16(js["pt"])
	var names: Array = js["pts"]
	s.pt_n = names.size()
	for i in names.size():
		s.pt_i[names[i]] = i
	for c in js["clips"]:
		var q: Dictionary = js["clips"][c]
		s.clips[c] = {"f0": int(q["f0"]), "n": int(q["n"]), "nd": int(q["nd"]), "a0": float(q["a0"]), "da": float(q["da"]), "loop": bool(q["loop"]), "stride": float(q.get("stride", 0.0))}
	return s


static func request(n: String) -> void:
	for e in ["", "_a", "_f"]:
		ResourceLoader.load_threaded_request(DIR + n + e + ".png")


static func ready(n: String) -> bool:
	for e in ["", "_a", "_f"]:
		if ResourceLoader.load_threaded_get_status(DIR + n + e + ".png") == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return false
	return true


static func _tex(p: String) -> Texture2D:
	var st := ResourceLoader.load_threaded_get_status(p)
	if st == ResourceLoader.THREAD_LOAD_LOADED or st == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return ResourceLoader.load_threaded_get(p)
	return load(p)


static func _i16(b64: String) -> PackedInt32Array:
	var raw := Marshalls.base64_to_raw(b64)
	var out := PackedInt32Array()
	out.resize(raw.size() / 2)
	for i in out.size():
		out[i] = raw.decode_s16(i * 2)
	return out


## Ekran kartında tuttuğu yer: renk sıkışık (ASTC/BC7, 1 bayt), yarı çözünürlüklü RGBA ve çeyrek çözünürlüklü RGB sıkışmamış.
func bytes() -> int:
	return int(tex.get_width() * tex.get_height() * (1.0 + 1.0 + 3.0 / 16.0))
