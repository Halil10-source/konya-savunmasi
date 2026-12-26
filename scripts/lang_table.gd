## İngilizce tablo: birebir karşılık yoksa kalıba bakar ("%d. gece", "Sırada: " + ...), o da yoksa
## metni parçalarına ayırıp parça parça çevirir. Böylece kodda birleştirilen yazılar da çevrilir.
extends Translation

const CUTS := ["\n", "   ·   ", "  ·  ", " · ", " — ", "   ", ". ", ", ", ": ", " → "]
const CACHE := 900

var exact := {}
var pats: Array = []       ## {re, lit, out: [parçalar], kinds: [s|d]}
var cache := {}
var misses := {}
var log_on := false
var pct := RegEx.create_from_string("%(\\d+)")
const ONE := {"days": "day", "nights": "night", "waves": "wave", "kills": "kill", "points": "point", "hits": "hit", "headshots": "headshot", "people": "person", "men": "man", "jobs": "job", "mines": "mine"}
var ones := RegEx.create_from_string("(?<![\\d.,\\-])(1 (?:more )?)(days|nights|waves|kills|points|hits|headshots|people|men|jobs|mines)\\b")


func load_table(d: Dictionary) -> void:
	log_on = OS.get_environment("ST_LANGLOG") != ""
	var spec := RegEx.create_from_string("%%|%[-+0]*\\d*(?:\\.\\d+)?[sdf]|\\{[a-z]\\}")
	for k: String in d:
		var v: String = d[k]
		exact[k] = v
		if k.length() < 34 and not k.contains("%"):      # büyük harfli başlıklar (Data.up_key)
			var ku := k.replace("i", "İ").replace("ı", "I").to_upper()
			if not d.has(ku):
				exact[ku] = v.to_upper()
		var kt := k.strip_edges(true, true) if k.contains("\n") else k
		var vt := v.strip_edges(true, true) if k.contains("\n") else v
		if kt != k:
			exact[kt] = vt
			if k.ends_with(" "):
				kt += " "
				vt += " "
		var pre := kt.begins_with(" ")
		var post := kt.ends_with(" ")
		var kp := _cut(spec, kt)
		if kp[1].is_empty() and not pre and not post:
			continue
		var vp := _cut(spec, vt)
		var re := "^"
		var kinds: Array = []
		var out: Array = vp[0].duplicate()
		if pre:
			re += "(.*?)"      # öndeki parça boş olabilir: " EVRE 1" tek başına da yazılır
			kinds.append("s")
			out.push_front("")
		var lit := 0
		var big := ""
		var long := "".join(PackedStringArray(kp[0])).strip_edges().length() >= 5
		for i in kp[0].size():
			var s: String = kp[0][i]
			lit += s.length()
			if s.length() > big.length():
				big = s
			re += _esc(s)
			if i < kp[1].size():
				var t: String = kp[1][i]
				if t.ends_with("d"):
					re += "([-+]?\\d+)"
					kinds.append("d")
				elif t.ends_with("f"):
					re += "([-+]?[\\d.]+)"
					kinds.append("d")
				else:
					re += "(.*?)" if t == "%s" and long else "(.+?)"      # ek parça boş kalabilir: "GÖREV TAMAM +40 hurda"
					kinds.append("s")
		if post:
			re += "(.+)"
			kinds.append("s")
			out.append("")
		if out.size() != kinds.size() + 1:
			push_warning("dil kalıbı uymuyor: " + k)
			continue
		pats.append({"re": RegEx.create_from_string(re + "$"), "lit": lit, "big": big, "out": out, "kinds": kinds})
	pats.sort_custom(func(a, b): return a["lit"] > b["lit"])


## Metni sabit parçalara ve biçim işaretlerine böler ("%%" sabit sayılır).
func _cut(spec: RegEx, s: String) -> Array:
	var lits: Array = []
	var marks: Array = []
	var cur := ""
	var at := 0
	for m in spec.search_all(s):
		cur += s.substr(at, m.get_start() - at)
		at = m.get_end()
		if m.get_string() == "%%":
			cur += "%"
		else:
			lits.append(cur)
			marks.append(m.get_string())
			cur = ""
	lits.append(cur + s.substr(at))
	return [lits, marks]


func _esc(s: String) -> String:
	var o := ""
	for c in s:
		o += ("\\" + c) if "\\^$.|?*+()[]{}-/".contains(c) else c
	return o


func _get_message(src: StringName, _ctx: StringName) -> StringName:
	var s := String(src)
	if s.length() < 2:
		return src
	var c = cache.get(s)
	if c != null:
		return c
	var r := pct.sub(look(s), "$1%", true)      # %40 → 40%
	for m in ones.search_all(r):      # 1 days → 1 day
		r = r.replace(m.get_string(), m.get_string(1) + ONE[m.get_string(2)])
	if cache.size() > CACHE:
		cache.clear()
	cache[s] = r
	return r


func _get_plural_message(src: StringName, _p: StringName, _n: int, ctx: StringName) -> StringName:
	return _get_message(src, ctx)


func _letters(s: String) -> bool:
	return s.to_lower() != s.to_upper()


func look(s: String) -> String:
	if exact.has(s):
		return exact[s]
	if not _letters(s):
		return s
	if s.begins_with("•"):      # madde işareti cümleye karışmaz: "• Kemal düştü" → "• We lost Kemal"
		var b := s.trim_prefix("•").strip_edges(true, false)
		return s.left(s.length() - b.length()) + look(b)
	var r := _try(s, 0)
	if log_on and r == s and not misses.has(s):
		misses[s] = true
		print("DILYOK ", s.c_escape())
	return r


func _try(s: String, deep: int) -> String:
	if exact.has(s):
		return exact[s]
	if deep > 5 or not _letters(s):
		return s
	for p in pats:
		if not s.contains(p["big"]):
			continue
		var m: RegExMatch = p["re"].search(s)
		if m == null:
			continue
		var o: String = p["out"][0]
		for i in p["kinds"].size():
			var a := m.get_string(i + 1)
			o += (_try(a, deep + 1) if p["kinds"][i] == "s" else a) + String(p["out"][i + 1])
		return o
	for c: String in CUTS:
		if not s.contains(c):
			continue
		var parts: Array = []
		var hit := false
		var q := s.split(c)
		for i in q.size():
			var a := q[i]
			var dot := c == ". " and i < q.size() - 1
			var b := _try(a + "." if dot else a, deep + 1)
			hit = hit or b != (a + "." if dot else a)
			parts.append(b.trim_suffix(".") if dot else b)
		if hit:
			return c.join(parts)
	var e := s.strip_edges()
	if e != s and e != "":
		return s.replace(e, _try(e, deep + 1))
	## cümle başında büyütülmüş sözcük
	var low := s.left(1).replace("İ", "i").replace("I", "ı").to_lower() + s.substr(1)
	if low != s:
		var b := s
		if exact.has(low):
			b = exact[low]
		if b != s:
			return b.left(1).to_upper() + b.substr(1)
	return s
