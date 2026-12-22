## Gecede kullanılacak insan/zombi sayfalarının deposu: gece başında arka planda yüklenir, önceki geceden kalan
## gereksiz sayfalar bırakılır; dövüş sırasında diskten yükleme olmaz.
extends RefCounted

const Sheet = preload("res://scripts/human_sheet.gd")

var sheets := {}
var pending: Array = []


## Bu gecenin listesi: fazlalıklar bellekten atılır, eksikler sıraya girer.
func want(names: Array) -> void:
	for n in sheets.keys():
		if not names.has(n):
			sheets.erase(n)
	pending.clear()
	for n in names:
		if not sheets.has(n) and not pending.has(n) and Sheet.exists(n):
			pending.append(n)
			Sheet.request(n)


## Her karede çağrılır; hazır olan en çok bir sayfayı devreye alır. Hepsi bittiyse true.
func poll() -> bool:
	for n in pending:
		if Sheet.ready(n):
			sheets[n] = Sheet.open(n)
			pending.erase(n)
			break
	return pending.is_empty()


func get_sheet(n: String) -> RefCounted:
	if not Sheet.exists(n):
		n = "survivor1_rifle"
	if not sheets.has(n):
		sheets[n] = Sheet.open(n)
		pending.erase(n)
	return sheets[n]


func bytes() -> int:
	var b := 0
	for n in sheets:
		b += sheets[n].bytes()
	return b
