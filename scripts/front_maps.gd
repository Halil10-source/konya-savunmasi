## Cephe haritaları: ham WebP dosyalarından (tools/compose_places.py) dört doku kurar. Sokağın dört gar kademesi tam
## durur; yeni alanlar bir kez saklanır ve gar yanı yüklerken eklenir: sol sokak, orta birleşme şeridi, sağ yeni alan.
## Dört görüntü iş parçacıklarında aynı anda açılır.
extends RefCounted

const DIR := "res://assets/scenes/front/"
const MAPS := ["day", "night", "depth", "ground"]

var _pl := ""
var _k := 0
var _xa := 0
var _xb := 0
var _job := -1
var _out: Array = [null, null, null, null]


static func exists(pl: String, k: int) -> bool:
	return FileAccess.file_exists(path(pl, k, "day"))


static func path(pl: String, k: int, map: String) -> String:
	return DIR + ("" if pl == "street" else pl + "/") + "s%d/%s.bin" % [k, map]


## Dört görüntüyü arka planda açmaya başlar. seam: front.json'daki birleşme şeridi [sol, sağ] (piksel).
func start(pl: String, k: int, seam: Array, urgent := false) -> void:
	_pl = pl
	_k = k
	_xa = int(seam[0]) if seam.size() == 2 else 0
	_xb = int(seam[1]) if seam.size() == 2 else 0
	_job = WorkerThreadPool.add_group_task(_one, MAPS.size(), -1, urgent, "cephe haritası")


func is_for(pl: String, k: int) -> bool:
	return _pl == pl and _k == k


func wait() -> void:
	if _job >= 0:
		WorkerThreadPool.wait_for_group_task_completion(_job)
		_job = -1


## {day, night, depth, ground}: hazır dokular (bitmediyse bekler).
func textures() -> Dictionary:
	wait()
	var d := {}
	for i in MAPS.size():
		d[MAPS[i]] = ImageTexture.create_from_image(_out[i]) if _out[i] else null
	_out = [null, null, null, null]
	return d


func _one(i: int) -> void:
	var m: String = MAPS[i]
	var im := _open(path("street", _k, m))
	if im and _pl != "street":
		var mid := _open(path(_pl, _k, m))
		var right := _open(DIR + _pl + "/%s.bin" % ("night3" if m == "night" and _k == 3 else m))
		if mid and right:
			im.blit_rect(mid, Rect2i(Vector2i.ZERO, mid.get_size()), Vector2i(_xa, 0))
			im.blit_rect(right, Rect2i(Vector2i.ZERO, right.get_size()), Vector2i(_xb, 0))
	if im and i < 2:
		im.generate_mipmaps()
	_out[i] = im


func _open(p: String) -> Image:
	var im := Image.new()
	if im.load_webp_from_buffer(FileAccess.get_file_as_bytes(p)) != OK:
		push_error("harita açılamadı: " + p)
		return null
	if im.get_format() != Image.FORMAT_RGB8:
		im.convert(Image.FORMAT_RGB8)
	return im
