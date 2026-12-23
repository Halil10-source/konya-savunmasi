## Çizim maliyeti ölçümü: gece sahnesini dondurup katmanları tek tek kapatarak kare süresini karşılaştırır.
## xvfb-run godot --path . --resolution 1560x720 --disable-vsync --fixed-fps 60 -s tools/perf_gpu.gd -- --night=3 --men=5 --sec=30 [--wx=rain]
## Yazılım çizicide (llvmpipe) süreler telefonunkine eşit değildir; katmanların birbirine oranı anlamlıdır.
extends "res://tools/perf.gd"

var stage := -1
var tests: Array = []
var n := 0
var acc: Array = []
var tick0 := 0
var base := 0.0
var undo := Callable()
var wx := ""
var frames := 7


func _initialize() -> void:
	super()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--wx="):
			wx = a.substr(5)
	RenderingServer.render_loop_enabled = false


func _hide(l: Array) -> Callable:
	var was := []
	for c in l:
		if c and c.visible:
			was.append(c)
			c.visible = false
	return func():
		for c in was:
			c.visible = true


func _shader(node: CanvasItem, code: String) -> Callable:
	var m := node.material
	var s := Shader.new()
	s.code = code
	var nm := ShaderMaterial.new()
	nm.shader = s
	node.material = nm
	return func(): node.material = m


func _plan() -> void:
	var f = g.front
	var hv := []
	var sh := []
	for z in f.zombies:
		if z.view:
			hv.append(z.view)
			sh.append(z.view.shadow if "shadow" in z.view else null)
	for d in f.defenders:
		if d.view:
			hv.append(d.view)
			sh.append(d.view.shadow if "shadow" in d.view else null)
	print("sahne: %s  zombi %d, savunmacı %d, düğüm %d, çizim %d, doku %d MB" % [f.weather, f.zombies.size(), f.defenders.size(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0])
	tests = [["tam", func(): return Callable()],
		["sis perdesi yok", func(): return _hide([g.fog])],
		["arka perde yok", func(): return _hide([g.backdrop])],
		["yağış yok", func(): return _hide([f.precip])],
		["harita düz doku", func(): return _shader(f.map_spr, "shader_type canvas_item;")],
		["harita yok", func(): return _hide([f.map_spr])],
		["insan gölgesi yok", func(): return _hide(sh)],
		["insan yok", func(): return _hide(hv + sh)],
		["kan yok", func(): return _hide([f.gore] + f.decal_layer.get_children())],
		["üst katman yok", func(): return _hide([f.top_layer])],
		["oyuncu katmanı yok", func(): return _hide([f.actor_layer])],
		["hüzme yok", func(): return _hide([f.beams])],
		["fx yok", func(): return _hide([f.fx])],
		["arayüz yok", func(): return _hide(g.hud.get_children().filter(func(c): return c is CanvasItem))],
		["tam (yeniden)", func(): return Callable()]]


func _process(delta: float) -> bool:
	if stage < 0:
		if g and g.is_node_ready() and g.mode == "night" and g.front.running and g.front.t > sec:
			g.front.process_mode = Node.PROCESS_MODE_DISABLED
			RenderingServer.render_loop_enabled = true
			stage = 0
			n = -4
			# yazılım çizici sıkışık dokuyu (BC7) her okumada açar, telefonun çipi açmaz: ölçümde harita açık dokuyla çizilir
			for k in ["day", "night"]:
				var im: Image = g.tex["front_" + k].get_image()
				if im.is_compressed():
					im.decompress()
					g.tex["front_" + k] = ImageTexture.create_from_image(im)
			g.front.map_spr.texture = g.tex["front_day"]
			g.front.apply_globals()
			return false
		if g and g.is_node_ready() and g.mode == "night" and wx != "" and g.front.weather != wx:
			g.front.set_weather(wx)
		var s0 := sec
		sec = 1e9
		var r := super(delta)
		sec = s0
		return r
	var now := Time.get_ticks_usec()
	if n == -2:
		_plan()
	if n == 0:
		undo = tests[stage][1].call()
	elif n > 2:
		acc.append((now - tick0) / 1000.0)
	tick0 = now
	n += 1
	if n > frames + 2:
		acc.sort()
		var med: float = acc[acc.size() / 2]
		if stage == 0:
			base = med
		print("%-22s %7.1f ms   fark %+6.1f ms (%%%d)" % [tests[stage][0], med, med - base, roundi((base - med) / base * 100.0)])
		if undo.is_valid():
			undo.call()
		acc.clear()
		n = 0
		stage += 1
		if stage >= tests.size():
			return true
	return false
