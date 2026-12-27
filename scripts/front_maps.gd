## Cephe haritasının dokuları (gar onarımının dört kademesinden biri). day ve night ekran kartında sıkışık durur
## (ASTC / BC7) ve arka planda okunur. depth ve ground kayıpsız WebP'dir (.bin, tools/pack_front.py): iş parçacıklarında
## açılıp iki kanallı (RG8) dokuya çevrilir; shader'lar 16 bitlik değeri bu iki kanaldan okur. light: karakterlerin gece ışığı.
extends RefCounted

static var dir := "res://assets/scenes/front/"      # bulunulan şehrin haritası (city.gd "front")
const RAW := ["depth", "ground", "light"]
const BIN := ["depth", "ground", "snow", "wet", "light"]      # içe aktarılmadan okunanlar
const TEX := ["day", "night"]

var _k := 0
var _dir := ""
var _job := -1
var _out: Array = [null, null, null]


static func exists(k: int) -> bool:
	return FileAccess.file_exists(dir + "s%d/depth.bin" % k)


static func path(k: int, map: String) -> String:
	return dir + "s%d/%s.%s" % [k, map, "bin" if BIN.has(map) else "webp"]


## Dokuları arka planda hazırlamaya başlar.
func start(k: int, urgent := false) -> void:
	_k = k
	_dir = dir
	for m in TEX:
		ResourceLoader.load_threaded_request(path(k, m))
	_job = WorkerThreadPool.add_group_task(_one, RAW.size(), -1, urgent, "cephe haritası")


func is_for(k: int) -> bool:
	return _k == k and _dir == dir


func ready() -> bool:
	for m in TEX:
		if ResourceLoader.load_threaded_get_status(path(_k, m)) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return false
	return _job < 0 or WorkerThreadPool.is_group_task_completed(_job)


func wait() -> void:
	if _job >= 0:
		WorkerThreadPool.wait_for_group_task_completion(_job)
		_job = -1


## {day, night, depth, ground, light}: hazır dokular (bitmediyse bekler).
func textures() -> Dictionary:
	wait()
	var d := {}
	for m in TEX:
		d[m] = ResourceLoader.load_threaded_get(path(_k, m))
	for i in RAW.size():
		d[RAW[i]] = ImageTexture.create_from_image(_out[i]) if _out[i] else null
	_out = [null, null, null]
	return d


func _one(i: int) -> void:
	var im := Image.new()
	var p := path(_k, RAW[i])
	if im.load_webp_from_buffer(FileAccess.get_file_as_bytes(p)) != OK:
		push_error("harita açılamadı: " + p)
		return
	im.convert(Image.FORMAT_RGB8 if RAW[i] == "light" else Image.FORMAT_RG8)
	_out[i] = im
