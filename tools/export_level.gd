## Seviye yerleşimini Blender için JSON'a döker.
## godot --headless --path . --script res://tools/export_level.gd
extends SceneTree


func _v(v):
	if v is Vector2:
		return [v.x, v.y]
	if v is Color:
		return [v.r, v.g, v.b]
	if v is Dictionary:
		var o := {}
		for k in v:
			o[k] = _v(v[k])
		return o
	if v is Array:
		var a := []
		for x in v:
			a.append(_v(x))
		return a
	return v


func _initialize() -> void:
	var L = load("res://scripts/level_konya.gd")
	var lv = L.new()
	var out := {
		"px_per_m": L.PX_PER_M, "C": _v(L.C), "R": L.R, "RI": L.RI, "H1": L.H1, "H2": L.H2,
		"PATH_R": L.PATH_R, "PATH_W": L.PATH_W, "PARAPET_W": L.PARAPET_W, "GAP_HALF": L.GAP_HALF,
		"STAIR_OUT": L.STAIR_OUT, "INNER_GAP_HALF": L.INNER_GAP_HALF, "INNER_STAIR": L.INNER_STAIR,
		"ROAD_IN": L.ROAD_IN, "ROAD_OUT": L.ROAD_OUT, "EXTENT": L.EXTENT, "STREET_W": L.STREET_W,
		"INNER_STAIRS": L.INNER_STAIRS, "mevzis": _v(lv.mevzis), "obstacles": _v(lv.obstacles),
		"lights": _v(lv.lights), "camp_c": _v(lv.camp_c), "mosque_c": _v(lv.mosque_c),
		"mosque_size": _v(lv.mosque_size),
	}
	var f := FileAccess.open("res://tools/blender/level.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "\t"))
	f.close()
	var kinds := {}
	for o in lv.obstacles:
		kinds[o["kind"]] = kinds.get(o["kind"], 0) + 1
	print("level.json yazıldı: ", kinds, " ışık: ", lv.lights.size())
	quit()
