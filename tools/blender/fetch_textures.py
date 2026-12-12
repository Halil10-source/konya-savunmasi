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
    # kıyamet sonrası katmanlar: yanık, moloz, yaprak, çamur, hasarlı sıva/yol
    "road_damaged", "worn_asphalt", "burned_ground_01", "rubble", "concrete_debris", "hacked_concrete",
    "dry_decay_leaves", "leaf_scattered_gravel", "brown_mud_leaves_01", "muddy_tracks", "overgrown_concrete_pavers",
    "damaged_plaster", "worn_cracked_plaster", "rough_plaster_broken", "broken_wall", "castle_brick_broken_06",
    "old_sandstone_02", "rusty_metal_03", "rusty_metal_sheet", "worn_corrugated_iron", "weathered_planks", "old_planks_02",
    # karakter giysileri
    "denim_fabric", "denim_fabric_04", "caban", "cotton_jersey", "rough_linen", "jersey_melange", "ribbed_corduroy",
    "poly_wool_herringbone", "hessian_230", "brown_leather", "fabric_leather_02", "knitted_fleece", "stretch_poplin",
]
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
HDRIS = ["moonlit_golf", "kloppenheim_04"]
# Taranmış 3B modeller (glTF, 1k dokulu): tools/blender/tex/models/<ad>/
MODELS = [
    "old_tyre", "rusted_wheel_rim_01", "metal_jerrycan", "metal_jerrycan_green", "propane_tank", "trashbag",
    "cardboard_box_01", "wooden_crate_01", "old_military_crate", "wooden_military_crate", "ammo_box", "metal_trash_can",
    "concrete_road_barrier", "concrete_road_barrier_02", "modular_electricity_poles", "modular_chainlink_fence",
    "dead_tree_trunk", "dead_tree_trunk_02", "dry_branches_medium_01", "weed_plant_02", "grass_medium_01", "nettle_plant",
    "water_manhole_cover", "fire_hydrant", "utility_box_01", "wheelchair_01", "vintage_suitcase", "old_gas_mask",
    "portable_searchlight", "flood_lights", "portable_generator", "Barrel_01", "Barrel_02", "barrel_03", "barrel_stove",
    "cement_bag", "compost_bags", "plastic_crate_01", "hand_truck", "boulder_01", "rock_07", "street_lamp_01",
    "street_lamp_02", "covered_car", "stone_fire_pit", "metal_toolbox", "old_military_compressor", "wooden_barrels_01",
]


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

for mname in MODELS:
    d = os.path.join(OUT, "models", mname)
    os.makedirs(d, exist_ok=True)
    try:
        g = api("files/" + mname)["gltf"]["1k"]["gltf"]
    except Exception as e:
        print("model YOK", mname, e, flush=True)
        continue
    get(g["url"], os.path.join(d, mname + ".gltf"))
    # glTF'deki 1k jpg dokularda saydamlık kanalı yok: ayrı alfa haritalarını da indir
    allf = api("files/" + mname)
    for key, v in allf.items():
        if (key.lower().endswith("alpha") or key == "dry_diff") and "1k" in v:
            fmt = "jpg" if "jpg" in v["1k"] else "png"
            os.makedirs(os.path.join(d, "textures"), exist_ok=True)
            get(v["1k"][fmt]["url"], os.path.join(d, "textures", "%s_%s_1k.%s" % (mname, key, fmt)))
    for rel, inc in g.get("include", {}).items():
        os.makedirs(os.path.dirname(os.path.join(d, rel)) or d, exist_ok=True)
        get(inc["url"], os.path.join(d, rel))
    print("model", mname, flush=True)
