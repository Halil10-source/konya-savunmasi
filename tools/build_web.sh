#!/usr/bin/env bash
# Web sürümünü build/web klasörüne çıkarır.
# Kullanım: GODOT=/yol/godot tools/build_web.sh
# İndirme küçük kalsın diye projenin kopyasında, dokular `tools/set_imports.py --web` ile ayarlandıktan sonra çalıştırılır.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
mkdir -p build/web
"$GODOT" --headless --path . --export-release "Web" build/web/index.html
python3 - <<'PY'
p = "build/web/index.html"
s = open(p, encoding="utf-8").read()
s = s.replace('<html lang="en">', '<html lang="tr">', 1)
meta = ('<meta name="claude:search" content="Son Tren: Haydarpaşa. İstanbul\'da, Haydarpaşa Garı önünde geçen izometrik bir zombi siper savunma oyunu. '
        'Gece kahraman terasta sabit durur, oyuncu nişangâhı sürükler, ateş otomatiktir; adamlar mevzilerden, makineli tüfekler yuvalardan ateş eder. '
        'Zombiler yıkık caddenin ucundan gelir, siperi kademe kademe parçalar. Gündüz raylardaki vagon üssünde atölye, koğuş, revir, depo ve lokomotif yükseltilir: '
        'hurdadan çeliğe siper, dikenli tel, mayın, varil, el bombası, molotof, kritik, delici, seri ve yanıcı mermi. Blender\'da render edilmiş gerçekçi diorama görünümlü bir Godot oyunu.">')
if 'claude:search' not in s:
    s = s.replace('</title>', '</title>\n\t\t' + meta, 1)
# .pck dosyasını .js içine göm: bazı barındırma servisleri .pck uzantısını sunmuyor.
import base64, os
pck = open("build/web/index.pck", "rb").read()
# Tek dosya en çok 32 MiB olabilsin diye base64 metni parçalara bölünür (index.pck.js, index.pck2.js, ...).
b64 = base64.b64encode(pck).decode()
CH = 30 * 1024 * 1024
parts = [b64[i:i + CH] for i in range(0, len(b64), CH)]
import glob as _g
for old in _g.glob("build/web/index.pck*.js"):
    os.remove(old)
names = []
for i, part in enumerate(parts):
    nm = "index.pck.js" if i == 0 else "index.pck%d.js" % (i + 1)
    names.append(nm)
    open("build/web/" + nm, "w").write("(window.__ST_PCKP=window.__ST_PCKP||[]).push(\"" + part + "\");")
import os
os.remove("build/web/index.pck")
hook = (
    "".join('<script src="%s"></script>\n' % nm for nm in names) +
    '<script>window.__ST_PCK=(window.__ST_PCKP||[]).join("");(function(){const f=window.fetch.bind(window);window.fetch=function(u,o){'
    'const s=typeof u==="string"?u:(u&&u.url)||"";'
    'if(s.split("?")[0].endsWith("index.pck")&&window.__ST_PCK){'
    'const b=atob(window.__ST_PCK),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);'
    'return Promise.resolve(new Response(a,{status:200,headers:{"Content-Type":"application/octet-stream","Content-Length":String(a.length)}}));}'
    'return f(u,o);};})();</script>\n'
)
if "index.pck.js" not in s:
    s = s.replace('<script src="index.js"></script>', hook + '<script src="index.js"></script>', 1)
assert "index.pck.js" in s
open(p, "w", encoding="utf-8").write(s)
PY
echo "Web sürümü hazır: build/web/"
