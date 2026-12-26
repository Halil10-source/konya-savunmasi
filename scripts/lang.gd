## Dil: Türkiye'deki telefonda Türkçe, başka dildeki telefonda İngilizce; ayarlardan değişir.
## Kaynak metinler Türkçedir ve anahtar olarak kullanılır; İngilizcesi assets/lang/en.json içindedir (tools/lang.py kurar ve denetler).
extends RefCounted

const Table := preload("res://scripts/lang_table.gd")
const FILE := "res://assets/lang/en.json"

static var cur := "tr"
static var table: Translation


## pref: "tr", "en" ya da "" (telefonun dili).
static func setup(pref: String) -> void:
	var env := OS.get_environment("ST_LANG")
	if env != "":
		pref = env
	cur = pref if pref in ["tr", "en"] else ("tr" if OS.get_locale_language() == "tr" else "en")
	if table != null:
		TranslationServer.remove_translation(table)
		table = null
	if cur == "en":
		var d = JSON.parse_string(FileAccess.get_file_as_string(FILE))
		if d is Dictionary:
			table = Table.new()
			table.locale = "en"
			table.load_table(d)
			TranslationServer.add_translation(table)
	TranslationServer.set_locale(cur)
	# telefonun dili zaten İngilizceyse set_locale haber vermez: kurulmuş yazılara burada haber verilir
	var ml := Engine.get_main_loop() as SceneTree
	if ml != null and ml.root != null:
		ml.root.propagate_notification(Node.NOTIFICATION_TRANSLATION_CHANGED)


static func en() -> bool:
	return cur == "en"


## Durağan işlevlerde ve sabit tablolarda tr() yerine.
static func t(s: String) -> String:
	return String(TranslationServer.translate(s)) if cur != "tr" else s


## Ondalık sayı: Türkçede virgül, İngilizcede nokta.
static func dec(s: String) -> String:
	return s if cur == "en" else s.replace(".", ",")
