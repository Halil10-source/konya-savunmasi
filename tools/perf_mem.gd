## Geceden geceye bellek: robot oyunu oynar, her evre değişiminde doku/işlemci belleği ve düğüm sayısı yazılır.
## xvfb-run godot --path . --fixed-fps 30 --disable-vsync -s tools/perf_mem.gd -- --nights=6 --skill=0.8 --diff=0
extends "res://tools/balance.gd"

var was := ""


func _process(delta: float) -> bool:
	RenderingServer.render_loop_enabled = false
	var r: bool = super(delta)
	if g and g.is_node_ready():
		var now := "%s %d%s" % [g.mode, int(g.state.get("night", 0)), " sayfa bekliyor" if g.front and g.front.hum and not g.front.hum.pending.is_empty() else ""]
		if now != was:
			was = now
			print("BELLEK %-26s hava %-6s doku %4d MB  işlemci %4d MB  düğüm %5d  nesne %6d  sayfa %2d (%d MB)" % [now, g.front.weather, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0,
				OS.get_static_memory_usage() / 1048576.0, Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_COUNT), g.front.hum.sheets.size(), g.front.hum.bytes() / 1048576.0])
	return r
