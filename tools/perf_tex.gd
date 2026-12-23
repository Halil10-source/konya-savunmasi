## Gece sahnesinde ekran kartında duran dokuların dökümü (büyükten küçüğe).
## xvfb-run godot --path . --fixed-fps 60 --disable-vsync -s tools/perf_tex.gd -- --night=5 --men=5
extends "res://tools/perf.gd"


func _walk(d: String, out: Array) -> void:
	for f in DirAccess.get_files_at(d):
		if f.ends_with(".png") or f.ends_with(".webp") or f.ends_with(".jpg"):
			out.append(d + "/" + f)
	for s in DirAccess.get_directories_at(d):
		_walk(d + "/" + s, out)


func _process(delta: float) -> bool:
	RenderingServer.render_loop_enabled = false
	if g and g.is_node_ready() and g.mode == "night" and g.front.running and g.front.t > 1.5:
		var files: Array = []
		_walk("res://assets", files)
		var rows := []
		var dirs := {}
		for p in files:
			if ResourceLoader.has_cached(p):
				var res: Resource = load(p)
				if not res is Texture2D:
					continue
				var t: Texture2D = res
				var im := t.get_image()
				if im == null:
					continue
				var mb := im.get_data_size() / 1048576.0
				if im.get_format() == Image.FORMAT_RGB8:
					mb *= 4.0 / 3.0
				rows.append([mb, p, im.get_format(), t.get_size(), im.has_mipmaps()])
				dirs[p.get_base_dir()] = dirs.get(p.get_base_dir(), 0.0) + mb
		for nm in ["day", "night", "depth", "ground"]:
			var t2: Texture2D = g.tex["front_" + nm]
			var im2 := t2.get_image()
			rows.append([im2.get_data_size() / 1048576.0 * 4.0 / 3.0, "harita " + nm, im2.get_format(), t2.get_size(), im2.has_mipmaps()])
		rows.sort_custom(func(a, b): return a[0] > b[0])
		var tot := 0.0
		for r in rows:
			tot += r[0]
		print("TOPLAM %.0f MB, sayaç %.0f MB" % [tot, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0])
		for k in dirs:
			print("  klasör %-40s %6.1f MB" % [k, dirs[k]])
		for r in rows.slice(0, 80):
			print("%6.1f MB  biçim %2d %s %s  %s" % [r[0], r[2], r[3], "mip" if r[4] else "", r[1]])
		return true
	return super(delta)
