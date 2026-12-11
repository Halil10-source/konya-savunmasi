## Yürüme ızgarası ve yol bulma. Engeller 8 px'lik hücrelere işlenir; her birim kendi boyuna göre
## (dost, küçük zombi, iri zombi) engellerden yeterince uzak hücrelerde yürür. Yollar A* ile bulunur,
## sonra görüş hattı kontrolüyle düzeltilir: karakterler zikzak değil, doğal çizgilerle yürür.
extends RefCounted

const CELL := 10.0
const ORIGIN := Vector2(-1300, -1300)
const COLS := 260
const ROWS := 260
const CLEARANCE := {"friend": 6.0, "small": 8.0, "large": 14.0}

var static_block := PackedByteArray()
var friend_extra: Array = []
var zombie_extra: Array = []
var astar := {}
var walk := {}


func _init() -> void:
	static_block.resize(COLS * ROWS)
	for k in CLEARANCE:
		var g := AStarGrid2D.new()
		g.region = Rect2i(0, 0, COLS, ROWS)
		g.cell_size = Vector2(CELL, CELL)
		g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
		g.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
		g.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
		g.update()
		astar[k] = g
		var w := PackedByteArray()
		w.resize(COLS * ROWS)
		walk[k] = w


## Dostlar için tepenin dışındaki hücreler pahalı: komutan bir mevziden ötekine giderken
## kapıdan çıkıp sokaktan dolaşmaz, tepenin içindeki yolları kullanır.
func set_outside_cost(center: Vector2, radius: float, cost: float) -> void:
	var g: AStarGrid2D = astar["friend"]
	for y in ROWS:
		for x in COLS:
			if center_of(Vector2i(x, y)).distance_to(center) > radius:
				g.set_point_weight_scale(Vector2i(x, y), cost)


func cell_of(p: Vector2) -> Vector2i:
	return Vector2i(floori((p.x - ORIGIN.x) / CELL), floori((p.y - ORIGIN.y) / CELL))


func center_of(c: Vector2i) -> Vector2:
	return ORIGIN + (Vector2(c) + Vector2(0.5, 0.5)) * CELL


func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < COLS and c.y < ROWS


func add_static(obstacles: Array) -> void:
	for o in obstacles:
		_mark(static_block, o)


func _mark(arr: PackedByteArray, o: Dictionary) -> void:
	var lo: Vector2
	var hi: Vector2
	match o["type"]:
		"circle":
			var r: float = o["r"]
			lo = o["c"] - Vector2(r, r)
			hi = o["c"] + Vector2(r, r)
		"rect":
			var e: float = (o["size"] as Vector2).length() * 0.5
			lo = o["c"] - Vector2(e, e)
			hi = o["c"] + Vector2(e, e)
		"seg":
			var hw: float = o["w"] * 0.5
			lo = Vector2(minf(o["a"].x, o["b"].x), minf(o["a"].y, o["b"].y)) - Vector2(hw, hw)
			hi = Vector2(maxf(o["a"].x, o["b"].x), maxf(o["a"].y, o["b"].y)) + Vector2(hw, hw)
	var c0 := cell_of(lo)
	var c1 := cell_of(hi)
	for y in range(maxi(c0.y, 0), mini(c1.y, ROWS - 1) + 1):
		for x in range(maxi(c0.x, 0), mini(c1.x, COLS - 1) + 1):
			var p := center_of(Vector2i(x, y))
			var hit := false
			match o["type"]:
				"circle":
					hit = p.distance_to(o["c"]) <= float(o["r"])
				"rect":
					var l: Vector2 = (p - o["c"]).rotated(-float(o["rot"]))
					var h: Vector2 = o["size"] * 0.5
					hit = absf(l.x) <= h.x and absf(l.y) <= h.y
				"seg":
					var cp := Geometry2D.get_closest_point_to_segment(p, o["a"], o["b"])
					hit = cp.distance_to(p) <= float(o["w"]) * 0.5
			if hit:
				arr[y * COLS + x] = 1


func rebuild() -> void:
	var fb := static_block.duplicate()
	for o in friend_extra:
		_mark(fb, o)
	var zb := static_block.duplicate()
	for o in zombie_extra:
		_mark(zb, o)
	var df := _distance(fb)
	var dz := _distance(zb)
	_apply("friend", df)
	_apply("small", dz)
	_apply("large", dz)


## Her hücrenin en yakın engele uzaklığı (px), iki geçişli yaklaşık mesafe dönüşümü.
func _distance(blocked: PackedByteArray) -> PackedFloat32Array:
	var n := COLS * ROWS
	var d := PackedFloat32Array()
	d.resize(n)
	var a := CELL
	var b := CELL * 1.41421
	for i in n:
		d[i] = 0.0 if blocked[i] == 1 else 100000.0
	for y in ROWS:
		for x in COLS:
			var i := y * COLS + x
			var v := d[i]
			if v == 0.0:
				continue
			if x == 0 or y == 0:
				v = minf(v, a)
			if x > 0:
				v = minf(v, d[i - 1] + a)
			if y > 0:
				v = minf(v, d[i - COLS] + a)
				if x > 0:
					v = minf(v, d[i - COLS - 1] + b)
				if x < COLS - 1:
					v = minf(v, d[i - COLS + 1] + b)
			d[i] = v
	for y in range(ROWS - 1, -1, -1):
		for x in range(COLS - 1, -1, -1):
			var i := y * COLS + x
			var v := d[i]
			if v == 0.0:
				continue
			if x == COLS - 1 or y == ROWS - 1:
				v = minf(v, a)
			if x < COLS - 1:
				v = minf(v, d[i + 1] + a)
			if y < ROWS - 1:
				v = minf(v, d[i + COLS] + a)
				if x < COLS - 1:
					v = minf(v, d[i + COLS + 1] + b)
				if x > 0:
					v = minf(v, d[i + COLS - 1] + b)
			d[i] = v
	return d


func _apply(kind: String, d: PackedFloat32Array) -> void:
	var g: AStarGrid2D = astar[kind]
	var w: PackedByteArray = walk[kind]
	var thr: float = float(CLEARANCE[kind]) + CELL * 0.5
	for y in ROWS:
		for x in COLS:
			var i := y * COLS + x
			var ok := d[i] >= thr
			w[i] = 1 if ok else 0
			g.set_point_solid(Vector2i(x, y), not ok)
	walk[kind] = w


func walkable_at(kind: String, p: Vector2) -> bool:
	var c := cell_of(p)
	return in_bounds(c) and walk[kind][c.y * COLS + c.x] == 1


func nearest_walkable(kind: String, c: Vector2i) -> Vector2i:
	var w: PackedByteArray = walk[kind]
	if in_bounds(c) and w[c.y * COLS + c.x] == 1:
		return c
	for r in range(1, 16):
		var best := Vector2i(-1, -1)
		var best_d := INF
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if absi(dx) != r and absi(dy) != r:
					continue
				var q := c + Vector2i(dx, dy)
				if in_bounds(q) and w[q.y * COLS + q.x] == 1:
					var dd := float(dx * dx + dy * dy)
					if dd < best_d:
						best_d = dd
						best = q
		if best.x >= 0:
			return best
	return Vector2i(-1, -1)


## a'dan b'ye düz çizginin geçtiği BÜTÜN hücreler yürünebilir mi? (hücre hücre tarama;
## köşe kesme yok, böylece birimler engellerin kenarından bile geçmez)
func line_clear(kind: String, a: Vector2, b: Vector2) -> bool:
	var w: PackedByteArray = walk[kind]
	var c := cell_of(a)
	var end := cell_of(b)
	if not in_bounds(c) or not in_bounds(end):
		return false
	var d := b - a
	var sx := 1 if d.x > 0.0 else -1
	var sy := 1 if d.y > 0.0 else -1
	var la := (a - ORIGIN) / CELL
	var t_dx := absf(1.0 / d.x) if d.x != 0.0 else INF
	var t_dy := absf(1.0 / d.y) if d.y != 0.0 else INF
	var nx := (floorf(la.x) + (1.0 if sx > 0 else 0.0) - la.x) * CELL
	var ny := (floorf(la.y) + (1.0 if sy > 0 else 0.0) - la.y) * CELL
	var t_mx := absf(nx / d.x) if d.x != 0.0 else INF
	var t_my := absf(ny / d.y) if d.y != 0.0 else INF
	t_dx *= CELL
	t_dy *= CELL
	var guard := 0
	while true:
		if not in_bounds(c) or w[c.y * COLS + c.x] == 0:
			return false
		if c == end or guard > 2000:
			return true
		guard += 1
		if absf(t_mx - t_my) < 1e-6:
			# tam köşeden geçiyor: iki komşuyu da kontrol et
			var c1 := c + Vector2i(sx, 0)
			var c2 := c + Vector2i(0, sy)
			if not in_bounds(c1) or not in_bounds(c2) or w[c1.y * COLS + c1.x] == 0 or w[c2.y * COLS + c2.x] == 0:
				return false
			c += Vector2i(sx, sy)
			t_mx += t_dx
			t_my += t_dy
		elif t_mx < t_my:
			c.x += sx
			t_mx += t_dx
		else:
			c.y += sy
			t_my += t_dy
		if t_mx > 1.0 + t_dx and t_my > 1.0 + t_dy:
			return w[end.y * COLS + end.x] == 1
	return true


## from'dan to'ya yürünecek noktalar (başlangıç hariç). Yol yoksa boş dizi.
func find_path(kind: String, from: Vector2, to: Vector2) -> PackedVector2Array:
	var fc := nearest_walkable(kind, cell_of(from))
	var tc := nearest_walkable(kind, cell_of(to))
	if fc.x < 0 or tc.x < 0:
		return PackedVector2Array()
	var g: AStarGrid2D = astar[kind]
	var ids := g.get_id_path(fc, tc)
	if ids.is_empty():
		return PackedVector2Array()
	var pts: Array = []
	if not walkable_at(kind, from):
		pts.append(center_of(fc))
	else:
		pts.append(from)
	for i in range(1, ids.size()):
		pts.append(center_of(ids[i]))
	if walkable_at(kind, to):
		pts.append(to)
	var out := PackedVector2Array()
	if not walkable_at(kind, from):
		out.append(pts[0])
	var i := 0
	while i < pts.size() - 1:
		var j := i + 1
		while j + 1 < pts.size() and line_clear(kind, pts[i], pts[j + 1]):
			j += 1
		out.append(pts[j])
		i = j
	return out
