#!/usr/bin/env bash
# Web sürümünü build/web klasörüne çıkarır.
# Kullanım: GODOT=/yol/godot tools/build_web.sh
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
mkdir -p build/web
"$GODOT" --headless --path . --export-release "Web" build/web/index.html
python3 - <<'PY'
p = "build/web/index.html"
s = open(p, encoding="utf-8").read()
s = s.replace('<html lang="en">', '<html lang="tr">', 1)
meta = ('<meta name="claude:search" content="Konya Alaaddin Tepesi\'nde geçen bir zombi savunma oyunu. '
        'Gündüz benzin, cephane ve malzeme arayıp ekibi üç mevziye dağıtırsın; gece komutanı tepedeki yollardan '
        'mevziler arasında gezdirip zombilere ateş eder, sokaklardan gelen sağ kalanları kurtarırsın. '
        'Zombiler araçların, ağaçların ve duvarların etrafından dolaşır. Blender\'da render edilmiş gerçekçi izometrik haritalı, last stand türünde bir Godot oyunu.">')
if 'claude:search' not in s:
    s = s.replace('</title>', '</title>\n\t\t' + meta, 1)
# .pck dosyasını .js içine göm: bazı barındırma servisleri .pck uzantısını sunmuyor.
import base64
pck = open("build/web/index.pck", "rb").read()
open("build/web/index.pck.js", "w").write("window.__KS_PCK=\"" + base64.b64encode(pck).decode() + "\";")
import os
os.remove("build/web/index.pck")
hook = (
    '<script src="index.pck.js"></script>\n'
    '<script>(function(){const f=window.fetch.bind(window);window.fetch=function(u,o){'
    'const s=typeof u==="string"?u:(u&&u.url)||"";'
    'if(s.split("?")[0].endsWith("index.pck")&&window.__KS_PCK){'
    'const b=atob(window.__KS_PCK),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);'
    'return Promise.resolve(new Response(a,{status:200,headers:{"Content-Type":"application/octet-stream","Content-Length":String(a.length)}}));}'
    'return f(u,o);};})();</script>\n'
)
if "index.pck.js" not in s:
    s = s.replace('<script src="index.js"></script>', hook + '<script src="index.js"></script>', 1)
assert "index.pck.js" in s
open(p, "w", encoding="utf-8").write(s)
PY
echo "Web sürümü hazır: build/web/"
