## Cephe haritasının dokuları (gar onarımının dört kademesinden biri). day ve night ekran kartında sıkışık durur
## (ASTC / BC7) ve arka planda okunur. depth ve ground kayıpsız WebP'dir (.bin, tools/pack_front.py): iş parçacıklarında
## açılıp iki kanallı (RG8) dokuya çevrilir; shader'lar 16 bitlik değeri bu iki kanaldan okur. light: karakterlerin gece ışığı.
## Onarım yalnız haritanın solunu değiştirir: s1.. klasörlerinde sol kısım durur (front.json "trim" piksel), sağı s0'dan tamamlanır.
extends RefCounted

static var dir := "res://assets/scenes/front/"      # bulunulan şehrin haritası (city.gd "front")
const RAW := ["depth", "ground", "light"]
const BIN := ["depth", "ground", "snow", "wet", "light"]      # içe aktarılmadan okunanlar
const TEX := ["day", "night"]

var _k := 0
var _dir := ""
var _job := -1
var _out: Array = [null, null, null, null, null]
var _cut := 0


static func exists(k: int) -> bool:
	return FileAccess.file_exists(dir + "s%d/depth.bin" % k)


static func path(k: int, map: String) -> String:
	return dir + "s%d/%s.%s" % [k, map, "bin" if BIN.has(map) else "webp"]


## Kademenin s0'dan ayrılan sol kısmının genişliği; bütün saklanan haritada 0.
static func trim(k: int) -> int:
	if k == 0:
		return 0
	return int((JSON.parse_string(FileAccess.get_file_as_string(dir + "s%d/front.json" % k)) as Dictionary).get("trim", 0))


## İçe aktarılmadan okunan harita (derinlik, zemin, kar, su, ışık), bütün hâliyle.
static func image(k: int, map: String, fmt: Image.Format, cut := -1, from := "") -> Image:
	var d := dir if from == "" else from
	var im := _webp(d + "s%d/%s.bin" % [k, map], fmt)
	if im == null or map == "light" or k == 0 or (trim(k) if cut < 0 else cut) == 0:
		return im
	var all := _webp(d + "s0/%s.bin" % map, fmt)
	if all:
		all.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i.ZERO)
	return all


static func _webp(p: String, fmt: Image.Format) -> Image:
	var im := Image.new()
	if im.load_webp_from_buffer(FileAccess.get_file_as_bytes(p)) != OK:
		push_error("harita açılamadı: " + p)
		return null
	im.convert(fmt)
	return im


## Ekran kartında sıkışık dokunun ham blokları: [genişlik, yükseklik, biçim, veri (bütün küçültme kademeleri)].
static func _blocks(p: String) -> Array:
	var cf := ConfigFile.new()
	if cf.load(p + ".import") != OK:
		return []
	var f := ""
	for key in cf.get_section_keys("remap"):
		if key == "path" or (key.begins_with("path.") and OS.has_feature(key.get_slice(".", 1))):
			f = cf.get_value("remap", key)
			break
	var b := FileAccess.get_file_as_bytes(f)
	return [b.decode_u16(40), b.decode_u16(42), b.decode_u32(48), b.slice(52)] if b.size() > 52 else []


## Sol kısmı s[k]'dan, sağı s0'dan olan doku: 4x4'lük bloklar satır satır dizilir, görüntü yeniden sıkıştırılmaz.
static func _join(lp: String, rp: String) -> Image:
	var l := _blocks(lp)
	var r := _blocks(rp)
	if l.is_empty() or r.is_empty() or l[2] != r[2]:
		return null
	var w: int = r[0]
	var h: int = r[1]
	var lw: int = l[0]
	var lh: int = l[1]
	var lb: PackedByteArray = l[3]
	var rb: PackedByteArray = r[3]
	var out := PackedByteArray()
	var bs := 8 if Image.create_empty(4, 4, false, r[2]).get_data_size() == 8 else 16
	var lo := 0
	var ro := 0
	while ro < rb.size():
		var cw := (w + 3) / 4 * bs
		var lc := (lw + 3) / 4 * bs
		var rows := (h + 3) / 4
		if lo < lb.size() and lw % 4 == 0 and (lh + 3) / 4 == rows:
			for y in rows:
				out.append_array(lb.slice(lo + y * lc, lo + (y + 1) * lc))
				out.append_array(rb.slice(ro + y * cw + lc, ro + (y + 1) * cw))
		else:
			out.append_array(rb.slice(ro, ro + rows * cw))
		lo += rows * lc
		ro += rows * cw
		w = maxi(1, w / 2)
		h = maxi(1, h / 2)
		lw = maxi(1, lw / 2)
		lh = maxi(1, lh / 2)
	return Image.create_from_data(r[0], r[1], true, r[2], out)


## Dokuları arka planda hazırlamaya başlar.
func start(k: int, urgent := false) -> void:
	_k = k
	_dir = dir
	_cut = trim(k)
	if _cut == 0:
		for m in TEX:
			ResourceLoader.load_threaded_request(path(k, m))
	_job = WorkerThreadPool.add_group_task(_one, RAW.size() + (TEX.size() if _cut > 0 else 0), -1, urgent, "cephe haritası")


func is_for(k: int) -> bool:
	return _k == k and _dir == dir


func ready() -> bool:
	for m in TEX:
		if _cut == 0 and ResourceLoader.load_threaded_get_status(path(_k, m)) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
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
	for i in TEX.size():
		var im: Image = _out[RAW.size() + i]
		if im:
			d[TEX[i]] = ImageTexture.create_from_image(im)
		else:
			d[TEX[i]] = ResourceLoader.load_threaded_get(_path(TEX[i])) if _cut == 0 else load(dir + "s0/%s.webp" % TEX[i])
	for i in RAW.size():
		d[RAW[i]] = ImageTexture.create_from_image(_out[i]) if _out[i] else null
	_out = [null, null, null, null, null]
	return d


func _path(map: String) -> String:
	return _dir + "s%d/%s.webp" % [_k, map]


func _one(i: int) -> void:
	if i < RAW.size():
		_out[i] = image(_k, RAW[i], Image.FORMAT_RGB8 if RAW[i] == "light" else Image.FORMAT_RG8, _cut, _dir)
	else:
		_out[i] = _join(_path(TEX[i - RAW.size()]), _dir + "s0/%s.webp" % TEX[i - RAW.size()])
