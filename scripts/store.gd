## Kayıt dosyaları: önce yan dosyaya yazılır, eskisi yedek kalır. Yazarken telefon kapansa da ilerleme silinmez.
extends RefCounted


static func has(path: String) -> bool:
	return FileAccess.file_exists(path) or FileAccess.file_exists(path + ".bak")


static func write(path: String, d: Dictionary) -> void:
	var f := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify(d))
	var ok := f.get_error() == OK
	f.close()
	if not ok:      # yer kalmamış: eski kayıt olduğu gibi durur
		return
	var p := ProjectSettings.globalize_path(path)
	if FileAccess.file_exists(path):
		DirAccess.rename_absolute(p, p + ".bak")
	DirAccess.rename_absolute(p + ".tmp", p)


## Kaydı okur; bozuksa bir önceki yedeği. key: geçerli kayıtta bulunması gereken alan.
static func read(path: String, key: String) -> Dictionary:
	for p in [path, path + ".bak"]:
		if FileAccess.file_exists(p):
			var js := JSON.new()
			if js.parse(FileAccess.get_file_as_string(p)) == OK and js.data is Dictionary and js.data.has(key):
				return js.data
	return {}


static func erase(path: String) -> void:
	for p in [path, path + ".bak"]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(p))
