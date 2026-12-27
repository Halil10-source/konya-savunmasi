"""Oyundaki kişilerin sesi ve oyunculuğu (tools/gen_voice.py kullanır). Sesler ElevenLabs kitaplığındaki lisanslı seslerdir;
aynı kişi iki dilde de aynı sesle konuşur, İngilizcede hafif Türk aksanı kalır (hikâye Türkiye'de geçiyor)."""

# kişi: (ses kimliği, kararlılık 0..1, her satırın başına konan yönlendirme)
PEOPLE = {
    "kahraman": ("AMjkpTkYyZF0aFQa3oLV", 0.45, "low, weary"),
    "nazli": ("YiR3ST2hNpvQuEZqRYxr", 0.4, "quiet, tense"),
    "rifat": ("QAABwpMjK3YR9pYW5FDO", 0.45, "warm, gruff"),
    "sef": ("UtxYDGBMOvX9OvHZf3eY", 0.5, "calm, tired"),
    "reis": ("MuOq11XzQTthwLhmGZ2V", 0.45, "gruff, resigned"),
    "leyla": ("8WPhqbK1tiExOyeiOUT0", 0.45, "focused, exhausted"),
    "makasci": ("nA7C14u2DhGhE4ZLOyGF", 0.45, "slow, menacing"),
    "kuleci": ("V6jwrhELTameIoMZ1qOx", 0.45, "tender, relieved"),
    "tren": ("t2OF8bTMamJQneB9gk1S", 0.45, "anxious"),
    "trabzon": ("xTpzBuvRq10r2DULNCWw", 0.4, "excited, laughing a little"),
    "bodrum": ("5Sv4oz4UmgctrUXTqWne", 0.45, "hushed, uneasy"),
    "izmir": ("Xen0soH4tcGo78ododZU", 0.45, "quiet wonder"),
    "ankara": ("mScWJwY9Ty24PwwvyNcA", 0.45, "grim, cold"),
    "konya": ("L7EcC4y7BGM74ObLiXoF", 0.45, "warm, hearty"),
    "canakkale": ("GP4bSe5OT1Sn6q60rRyh", 0.45, "grave"),
    "erzurum": ("YrlrmEiliSdbYAzQjOWi", 0.45, "dry, deadpan"),
    "antalya": ("634L24QEJPhnGtd0y1iY", 0.4, "moved, voice trembling with joy"),
    "van": ("b1LfWQw2HwiCIFaJIwkb", 0.45, "gentle, hopeful"),
    "mersin": ("qHdpkLDluFJPQyEvzZ5E", 0.45, "uneasy, warning"),
    "zonguldak": ("MbiwVON41USRcducQWYe", 0.45, "rough, matter-of-fact"),
    "sinop": ("G6PqCWIlh1Mwsi8Hc1x6", 0.45, "wry, amused"),
    "kars": ("n5PHgpDCSLDd8lzlFmbt", 0.5, "solemn"),
    "edirne": ("uvU9jrgGLWNPeNA4NgNT", 0.45, "curious, lightly surprised"),
    "bodrumdaki": ("FZJ4zgeZglyoYfEXB25q", 0.35, "desperate, whispering"),
    "hangardaki": ("UfErwbXgw6CHzn22752J", 0.4, "scared, breathless"),
    "gozcu": ("DMdobxyLFDGdvukf5Z6e", 0.35, "shouting, out of breath"),
    "yabanci": ("v6FR4zL4HtUQMrRsNmRm", 0.35, "exhausted, pleading"),
    "tornaci": ("oafr6pIDZj0XlLA4eHub", 0.45, "old, stubborn, warm"),
    "luleci": ("yMOyFeqyzAfjY7SYkSxO", 0.4, "cheeky, chuckling"),
}
# konuşan: (kişi, sinyal kalitesi). 0..1 telsiz; -1 peronda yanımızda; -2 kulağımızın dibinde (anlatan kahraman)
CAST = {
    "gar": ("kahraman", 1.0), "ben": ("kahraman", -2), "kiz": ("nazli", 0.85), "su": ("nazli", 0.88), "nazli": ("nazli", -1),
    "gebze": ("rifat", 0.75), "usta": ("rifat", 0.8), "rifat": ("rifat", -1), "eskisehir": ("sef", 0.6), "sef": ("sef", 0.6),
    "sukru": ("reis", -1), "reis": ("reis", -1), "hekim": ("leyla", -1), "leyla": ("leyla", -1), "makasci": ("makasci", 0.7), "kule": ("kuleci", 0.6),
    "tren": ("tren", 0.65), "trabzon": ("trabzon", 0.45), "bodrum": ("bodrum", 0.4), "izmir": ("izmir", 0.5), "ankara": ("ankara", 0.5), "konya": ("konya", 0.5),
    "canakkale": ("canakkale", 0.4), "erzurum": ("erzurum", 0.4), "antalya": ("antalya", 0.5), "van": ("van", 0.4), "mersin": ("mersin", 0.4),
    "zonguldak": ("zonguldak", 0.35), "sinop": ("sinop", 0.4), "kars": ("kars", 0.35), "edirne": ("edirne", 0.4),
    "kadin": ("bodrumdaki", 0.45), "hangar": ("hangardaki", 0.45), "gozcu": ("gozcu", 0.8), "yolcu": ("yabanci", -1), "tornaci": ("tornaci", -1), "luleci": ("luleci", -1),
}
# satıra özel oyunculuk: kişinin genel yönlendirmesinin yerine geçer
ACT = {
    # Nazlı
    "n1_0": "frightened, whispering into a radio", "n1_2": "tense, whispering", "n5_0": "shaken, afraid", "n5_2": "horrified whisper", "n6_0": "hopeful, surprised",
    "n6_2": "pleading, tender", "n8_0": "puzzled, worried", "n8_2": "urgent", "n11_0": "hushed, listening", "n11_2": "slow, frightened whisper", "n12_0": "uneasy",
    "n12_2": "hushed, scared", "n15_0": "uneasy, curious", "n15_2": "awed, clear", "n17_2": "unsettled, confused", "final_2": "emotional, hopeful",
    "run0_0": "urgent, calling out", "run1_0": "urgent, worried", "run2_0": "urgent, quick", "perch_0": "relieved, warm", "boss0_0": "shouting, terrified", "boss1_0": "fearful, tense",
    "boss_hook_0": "disturbed, hushed", "boss_horn_0": "eerie, frightened", "m0_0": "worried, hopeful", "m1_0": "soft, relieved", "m3_0": "sleepy, tender",
    "k1_2": "light, a little tired", "k2_0": "surprised, hopeful", "k5_0": "uneasy", "k5_2": "scared whisper", "kfinal_2": "determined, urgent", "krun0_0": "urgent, calling out",
    "kperch_0": "relieved, warm", "kboss0_0": "shouting, terrified", "kboss1_0": "fearful, tense", "km0_0": "worried, out of breath",
    "st_nazli_0": "soft, sad smile", "st_kapi_0": "hushed, afraid", "st_tut_1": "voice breaking, tearful", "st_yol1_0": "worried, over train noise", "st_yol3_0": "soft, hopeful whisper",
    "st_eve_0": "emotional, tearful",
    # kahraman: telsizde kısa ve sakin
    "n1_1": "calm, reassuring", "n3_1": "tired, faint smile", "n5_1": "low, alert", "n6_1": "firm, clear", "n8_1": "alert", "n9_1": "firm, hopeful", "n11_1": "low, tense",
    "n12_1": "puzzled", "n15_1": "disbelieving", "n17_1": "warm, half smiling", "n20_1": "warm, moved", "final_0": "proud, resolute", "final_3": "warm, gentle",
    "k1_1": "calm", "k2_2": "firm", "k3_1": "alert, low", "k4_1": "intent, low", "k5_1": "steady, quiet", "k7_1": "wary", "kfinal_3": "warm", "km0_1": "warm, clear",
    "boss_stoker_1": "resolute", "boss_hook_1": "resolute, low", "boss_horn_1": "cold, resolute", "m0_1": "exhausted, relieved", "m1_1": "moved, clear", "m4_1": "tired, warm",
    "w_trabzon_1": "dry, skeptical", "w_bodrum_1": "low, wary", "w_edirne_1": "dry humor", "w_van_1": "wistful",
    "e0_1": "firm, clear", "e1_1": "quiet, steady", "e2_1": "warm, tired", "e3_1": "proud, weary", "e4_1": "quiet pride",
    # kahraman: anlatı
    "st_op1_0": "low, haunted", "st_op5_1": "low, resolute", "st_bin_1": "firm, holding back emotion", "st_tut_0": "resolute, commanding", "st_yol1_1": "cold, defiant",
    "st_eskisehir_0": "calling out, uneasy", "st_eskisehir_2": "resolute", "st_defter_1": "low, thoughtful", "st_yol2_1": "cold, defiant", "st_yol3_1": "grim, quiet",
    "st_erzurum_1": "steady, reassuring", "st_yol4_1": "angry, controlled", "st_yayin_0": "solemn, moved, clear",
    # Rıfat usta
    "n3_0": "gruff, hopeful", "n20_0": "overjoyed, shouting", "n20_2": "warm, clear", "boss_stoker_0": "shaken, grave", "k3_0": "wary, low", "k3_2": "stunned, low",
    "k7_0": "uneasy", "k7_2": "grave, frightened", "kfinal_1": "proud, energetic", "km2_0": "relieved, tired",
    # Eskişehir şefi
    "n9_0": "tired, hopeful, calling", "n9_2": "astonished", "final_1": "warm, moved", "e2_0": "joyful, moved", "e4_0": "tender", "k2_1": "pleading, urgent",
    "krun1_0": "urgent", "st_eskisehir_1": "grim, exhausted", "kfinal_0": "warm, grateful", "km1_0": "relieved, grateful",
    # diğerleri
    "st_kapi_1": "grave, gentle", "st_bin_0": "calm, at peace", "ev_tuccar_0": "loud, jovial street seller", "ev_hekim_0": "out of breath, firm", "st_defter_0": "excited, grave",
    "st_ilac_0": "exhausted, voice trembling with relief", "st_kars_1": "pleading, determined", "st_yol4_0": "slow, cruel, amused", "e0_0": "over train noise, relieved", "e1_0": "worried, over train noise",
    "w_trabzon_2": "laughing", "st_yayin_1": "proud", "st_yayin_2": "relieved", "st_yayin_3": "proud, rough", "st_yayin_4": "warm, clear", "st_kars_0": "overjoyed, calling out",
    "st_erzurum_0": "grave, uneasy", "w_van_2": "smiling",
}
# birlikte okunan parçalar: tek nefeste üretilir, sonra satırlara bölünür (anlatının tonu değişmesin)
TOGETHER = [["st_op1_0", "st_op1_1", "st_op2_0", "st_op3_0", "st_op3_1", "st_op4_0", "st_op5_0", "st_op5_1"]]
# İngilizce metindeki Türkçe adlar İngiliz ağzıyla okunmasın: seslendirmeye sesbilgisi yazımıyla gider (yazıda ad aynen kalır)
IPA = {
    "Haydarpaşa": "hajˈdaɾpaʃa", "Nazlı": "nazˈɫɯ", "Eskişehir": "esˈkiʃehiɾ", "Erzurum": "ˈeɾzuɾum", "Edirne": "eˈdiɾne", "Mersin": "ˈmeɾsin", "İzmir": "ˈizmiɾ",
    "İzmit": "ˈizmit", "Rıfat": "ɾɯˈfat", "Gebze": "ˈɡebze", "Pendik": "ˈpendik", "Trabzon": "ˈtɾabzon", "İdris": "idˈɾis", "Bodrum": "ˈbodɾum", "Ankara": "ˈaŋkaɾa",
    "Konya": "ˈkonja", "Çanakkale": "tʃaˈnakkale", "Antalya": "anˈtalja", "Akdamar": "ˈakdamaɾ", "Van": "ˈvæn", "Zonguldak": "ˈzonɡuldak", "Sinop": "ˈsinop",
    "Kars": "ˈkaɾs", "Yeldeğirmeni": "jeldejiɾˈmeni", "Numune": "nuˈmune",
}
