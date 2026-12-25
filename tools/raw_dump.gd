extends SceneTree
## astc_rdo.py için: dokuların içe aktarımdan geçmiş ham görüntüsü (kenar düzeltmesi ve boyut kademeleri dahil).
## Dosya: genişlik, yükseklik, kademe sayısı (uint32), ardından kademelerin RGBA8 pikselleri.

func _init() -> void:
	for f in OS.get_environment("RAW_LIST").split(";", false):
		var c := ConfigFile.new()
		c.load("res://" + f + ".import")
		var im := Image.new()
		var b := FileAccess.get_file_as_bytes("res://" + f)
		if f.ends_with(".webp"): im.load_webp_from_buffer(b)
		else: im.load_png_from_buffer(b)
		im.convert(Image.FORMAT_RGBA8)
		if c.get_value("params", "process/fix_alpha_border", false) and im.detect_alpha() != Image.ALPHA_NONE: im.fix_alpha_edges()
		if c.get_value("params", "mipmaps/generate", false): im.generate_mipmaps()
		var o := FileAccess.open(OS.get_environment("RAW_DIR") + "/" + f.replace("/", "__") + ".raw", FileAccess.WRITE)
		o.store_32(im.get_width()); o.store_32(im.get_height()); o.store_32(im.get_mipmap_count() + 1)
		o.store_buffer(im.get_data())
	quit()
