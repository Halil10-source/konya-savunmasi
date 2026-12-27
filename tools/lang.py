#!/usr/bin/env python3
"""İngilizce tablo denetimi: betiklerdeki her Türkçe yazının assets/lang/en.json içinde karşılığı var mı,
biçim işaretleri (%d, %s, {a}) aynı sırada mı, artık kullanılmayan satır kaldı mı.
    python3 tools/lang.py            eksikleri ve uymayanları yazar (varsa çıkış kodu 1)
    python3 tools/lang.py --temizle  kullanılmayan satırları siler
"""
import glob, json, os, re, sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
F = os.path.join(P, "assets/lang/en.json")
TR = set("çğıöşüÇĞİÖŞÜâ")
SKIP = {"radio.gd", "story_text.gd", "lang.gd", "lang_table.gd", "game_debug.gd"}       # telsiz metni iki dilli yazılır
SPEC = re.compile(r"%%|%[-+0]*\d*(?:\.\d+)?[sdf]|\{[a-z]\}")
OK = re.compile(r"^(shader_type|NAV |USTE|DEFENDERS|MORNING |SHOT|DEV %|cephe harit|harita aç|%d kare|dil kal|TÜRKÇE|ENGLISH)|^(Efekt|Muzik|Master|İ|ı|DILYOK.*)$")


def strings(src):
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == "#":
            i = src.find("\n", i)
            if i < 0:
                return
        elif c in "\"'":
            j = i + 1
            while src[j] != c:
                j += 2 if src[j] == "\\" else 1
            yield src.count("\n", 0, i) + 1, src[i + 1:j]
            i = j
        i += 1


def main():
    en = json.load(open(F, encoding="utf-8"))
    data = open(os.path.join(P, "scripts/data.gd"), encoding="utf-8").read()
    names = {n for m in re.findall(r"const NAMES\w* := \[(.*?)\]", data, re.S) for n in re.findall(r'"([^"]+)"', m)}
    used, bad = set(), 0
    for f in sorted(glob.glob(os.path.join(P, "scripts/*.gd"))):
        if os.path.basename(f) in SKIP:
            continue
        for line, s in strings(open(f, encoding="utf-8").read()):
            s = s.replace("\\n", "\n").replace('\\"', '"')
            if re.match(r"^[skmb]:\S", s):
                s = s[2:]
            if s in en:
                used.add(s)
            elif not OK.match(s) and s not in names and (set(s) & TR or re.fullmatch(r"[A-ZÇĞİÖŞÜ][A-Za-zçğıöşü]{2,}.*", s, re.S) or (" " in s.strip() and re.search("[A-Za-z]{3}", s))):
                print("EKSİK  %s:%d  %r" % (os.path.basename(f), line, s))
                bad += 1
    for k, v in en.items():
        if [x for x in SPEC.findall(k) if x != "%%"] != [x for x in SPEC.findall(v) if x != "%%"]:
            print("BİÇİM  %r => %r" % (k, v))
            bad += 1
    old = [k for k in en if k not in used]
    if old:
        print("kullanılmayan %d satır: %s" % (len(old), ", ".join(repr(k[:40]) for k in old[:12])))
        if "--temizle" in sys.argv:
            json.dump({k: v for k, v in en.items() if k in used}, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("%d satır, %d sorun" % (len(en), bad))
    sys.exit(1 if bad else 0)


main()
