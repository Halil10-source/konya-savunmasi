## Gecede kullanılacak insan/zombi sayfalarının deposu: gece başında arka planda yüklenir, önceki geceden kalan
## gereksiz sayfalar bırakılır; dövüş sırasında diskten yükleme olmaz.
extends RefCounted

const Sheet = preload("res://scripts/human_sheet.gd")

var sheets := {}
var pending: Array = []
var stale: Array = []


## Bu gecenin listesi: fazlalıklar bellekten atılır, eksikler sıraya girer.
func want(names: Array) -> void:
	for n in sheets.keys():
		if not names.has(n):
			sheets.erase(n)
	# istenmiş ama artık gerekmeyen sayfa yüklenince bırakılır; alınmazsa bellekte kalırdı
	for n in pending:
		if not names.has(n) and not stale.has(n):
			stale.append(n)
	pending.clear()
	for n in names:
		stale.erase(n)
		if not sheets.has(n) and not pending.has(n) and Sheet.exists(n):
			pending.append(n)
			Sheet.request(n)


## Her karede çağrılır; hazır olan en çok bir sayfayı devreye alır. Hepsi bittiyse true.
func poll() -> bool:
	for n in stale:
		if Sheet.ready(n):
			Sheet.drop(n)
			stale.erase(n)
			break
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


## Verilen listeden bellekte hazır olanlar. Boşsa ve sırada bekleyen varsa çağıran bekler; ana iş parçacığı diskten yüklemeyle takılmaz.
func only_ready(names: Array) -> Array:
	return names.filter(func(n): return sheets.has(n))


func waiting(names: Array) -> bool:
	for n in names:
		if pending.has(n):
			return true
	return false


func bytes() -> int:
	var b := 0
	for n in sheets:
		b += sheets[n].bytes()
	return b
