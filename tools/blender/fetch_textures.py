"""Poly Haven'dan (CC0) taranmış dokuları ve HDRI'ları indirir: tools/blender/tex/<ad>/.
Kullanım: python3 fetch_textures.py"""
import json, os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tex")
TEXTURES = [
    "white_sandstone_blocks_02", "large_sandstone_blocks", "grey_plaster_02", "roof_slates_02",
    "cobblestone_floor_04", "granite_tile_02", "granite_tile", "asphalt_02", "brushed_concrete",
    "concrete_floor_worn_001", "concrete_floor_damaged_01", "rusty_metal_02", "brown_planks_03",
    "rough_wood", "dirt", "gravel_stones", "rusty_corrugated_iron", "painted_metal_shutter",
]
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
HDRIS = ["moonlit_golf", "kloppenheim_04"]


def get(url, path):
    if os.path.exists(path):
        return
    req = urllib.request.Request(url, headers={"User-Agent": "sontren-asset-fetch"})
    with urllib.request.urlopen(req) as r, open(path, "wb") as f:
        f.write(r.read())


def api(path):
    req = urllib.request.Request("https://api.polyhaven.com/" + path, headers={"User-Agent": "sontren-asset-fetch"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, ".gdignore"), "w").close()   # ham dokular oyun paketine girmesin
for t in TEXTURES:
    d = os.path.join(OUT, t)
    os.makedirs(d, exist_ok=True)
    files = api("files/" + t)
    for k, short in MAPS.items():
        get(files[k]["1k"]["jpg"]["url"], os.path.join(d, short + ".jpg"))
    disp = files.get("Displacement", {}).get("1k", {})
    if "png" in disp or "jpg" in disp:
        get(disp.get("jpg", disp.get("png"))["url"], os.path.join(d, "disp" + (".jpg" if "jpg" in disp else ".png")))
    print("tex", t, flush=True)
for h in HDRIS:
    os.makedirs(os.path.join(OUT, "hdri"), exist_ok=True)
    files = api("files/" + h)
    get(files["hdri"]["1k"]["hdr"]["url"], os.path.join(OUT, "hdri", h + ".hdr"))
    print("hdri", h, flush=True)
