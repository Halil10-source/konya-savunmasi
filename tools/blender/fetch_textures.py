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
    # gündüz üssü (camp.py, train.py): çamur, otlu balast, boyası dökülmüş ahşap/sac, brandalar, kazan sacı
    "brown_mud", "brown_mud_03", "mud_forest", "tarred_gravel", "gravel_road", "withered_grass", "sparse_grass", "rocks_ground_06",
    "container_side", "corrugated_iron", "corrugated_iron_02", "corrugated_iron_03", "box_profile_metal_sheet", "rust_coarse_01",
    "rusty_metal", "rusty_metal_04", "rusty_metal_05", "green_metal_rust", "blue_metal_plate", "metal_plate", "metal_plate_02",
    "rusty_painted_metal", "wood_peeling_paint_weathered", "weathered_peeling_timber", "distressed_painted_planks",
    "weathered_plank_siding", "wooden_planks", "wood_planks_dirt", "oriented_strand_board", "bitumen", "hessian_380",
    "broken_brick_wall", "red_brick_03", "factory_brick", "rough_plaster_brick_02", "red_brick_plaster_patch_02",
]
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
HDRIS = ["moonlit_golf", "kloppenheim_04", "abandoned_slipway", "bloem_train_track_cloudy", "burnt_warehouse", "seal_point_rocks"]
# olay kartlarının arka planı (build_events.py): aynı yerlerin 8k düz panoramaları, tools/blender/tex/plates/<ad>.jpg
PLATES = ["abandoned_slipway", "abandoned_tiled_room", "bloem_train_track_cloudy", "burnt_warehouse", "dresden_station_night",
          "overcast_industrial_courtyard", "seal_point_rocks"]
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
    # gündüz üssü: atölye, revir, koğuş, depo ve tren onarımı eşyaları
    "portable_welding_cart", "bench_vice_01", "drill_press_01", "old_drill_press", "overhead_crane", "steel_frame_shelves_01",
    "steel_frame_shelves_02", "steel_frame_shelves_03", "worn_metal_rack", "old_bed_frame", "medical_box", "vintage_crutches_01",
    "tool_cart", "metal_tool_chest", "wooden_picnic_table", "painted_wooden_bench", "wooden_table_02", "wooden_stool_01",
    "metal_stool_02", "folding_wooden_stool", "plastic_monobloc_chair_01", "sofa_02", "ladder_sectioned_01", "wooden_ladder",
    "wooden_ladder_02", "small_lpg_tank", "plastic_jerrycan", "industrial_storage_cart", "industrial_pastic_container",
    "plastic_container", "plastic_crate_02", "plastic_crate_03", "wooden_crate_02", "wooden_bucket_01", "wooden_bucket_02",
    "modular_pipes", "modular_industrial_pipes_01", "modular_electric_cables", "exterior_aircon_unit", "power_box_01",
    "utility_box_02", "hanging_industrial_lamp", "caged_hanging_light", "vintage_oil_lamp", "Lantern_01", "security_light",
    "vintage_radio_transceiver", "boombox", "sledgehammer_01", "rusted_spade_01", "picke_dirty_01", "wooden_axe", "crowbar_01",
    "pipe_wrench", "cross_pein_hammer", "adjustable_wrench", "bolt_cutters_01", "handsaw_wood", "tire_pump", "oil_tin",
    "small_oil_can_01", "can_rusted", "russian_food_cans_01", "metal_jug", "pot_enamel_01", "watering_can_metal_01",
    "bolt_action_rifle_7_62", "tree_small_02", "tree_stump_01", "root_cluster_01", "bark_debris_01", "rock_moss_set_01",
    "shrub_01", "shrub_02", "shrub_03", "shrub_04", "dead_quiver_trunk", "namaqualand_boulder_05", "rubber_boots",
    "plastic_broom", "wooden_broom", "standing_chalkboard_01", "lateral_sea_marker", "rusted_wheel_rim_02", "modular_fire_escape",
    # olay kartları
    "brass_pot_01", "clipboard", "lifebuoy", "pastic_torch_6v", "vintage_flashlight", "vintage_pocket_watch", "wooden_bowl_01",
]

# gece sokağı (street.py): çatlak asfalt, dökülmüş sıva, cephe parçaları, eşya
STREET_TEX = [
    "cobblestone_embedded_asphalt", "asphalt_04", "asphalt_06", "road_damaged_2", "cracked_concrete_02",
    "damaged_concrete_floor_02", "rebar_reinforced_concrete", "brown_mud_rocks_01", "broken_brick_wall",
    "plaster_brick_01", "rough_plaster_brick_02", "red_brick_plaster_patch_02", "worn_mossy_plasterwall",
    "rusty_painted_metal", "green_metal_rust", "rusted_shutter", "concrete_wall_008", "brown_mud_02", "rocky_gravel",
    "metal_grate_rusty", "plastered_stone_wall", "worn_tile_floor", "cobblestone_floor_08", "pavement_03",
    "concrete_pavement_02", "interior_tiles", "volcanic_rock_tiles", "tarred_gravel", "withered_grass",
    # gar duvarı (stonekit.py): derzsiz yontma taş yüzü ve kırıkta görünen moloz örgü
    "sandstone_cracks", "byzantine_stone_wall", "old_stone_wall_02", "beige_wall_001",
]
STREET_MODELS = [
    "modular_urban_apartments_facade", "modular_factory_facade", "rollershutter_door", "rollershutter_window_01",
    "rollershutter_window_02", "modular_fire_escape", "exterior_aircon_unit", "industrial_wall_lamp",
    "caged_hanging_light", "namaqualand_rocks_01", "namaqualand_stones_01", "shrub_01", "shrub_03",
    "dead_quiver_branch_01", "modular_electric_cables", "steel_frame_shelves_01", "sofa_02", "Television_01",
    "wooden_ladder", "ladder_sectioned_01", "old_bed_frame", "plastic_monobloc_chair_01", "korean_public_payphone_01",
    "medical_box", "grass_medium_02", "stone_01", "power_box_01", "rusted_wheel_rim_02", "small_lpg_tank",
    "plastic_jerrycan", "painted_wooden_bench", "modular_street_seating", "bark_debris_01", "rock_moss_set_01",
    "tree_small_02", "root_cluster_01", "modular_pipes",
]
TEXTURES += [t for t in STREET_TEX if t not in TEXTURES]
MODELS += [m for m in STREET_MODELS if m not in MODELS]
# tabela ve duvar yazıları (SIL OFL)
FONTS = {"Oswald.ttf": "ofl/oswald/Oswald%5Bwght%5D.ttf", "PermanentMarker-Regular.ttf": "apache/permanentmarker/PermanentMarker-Regular.ttf",
         "Caveat.ttf": "ofl/caveat/Caveat%5Bwght%5D.ttf"}


def get(url, path):
    if os.path.exists(path):
        return
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    with urllib.request.urlopen(req) as r, open(path, "wb") as f:
        f.write(r.read())


def api(path):
    req = urllib.request.Request("https://api.polyhaven.com/" + path, headers={"User-Agent": "asset-fetch/1.0"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, ".gdignore"), "w").close()   # ham dokular oyun paketine girmesin
for name, path in FONTS.items():
    os.makedirs(os.path.join(OUT, "fonts"), exist_ok=True)
    get("https://raw.githubusercontent.com/google/fonts/main/" + path, os.path.join(OUT, "fonts", name))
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
for h in PLATES:
    os.makedirs(os.path.join(OUT, "plates"), exist_ok=True)
    get(api("files/" + h)["tonemapped"]["url"], os.path.join(OUT, "plates", h + ".jpg"))
    print("plaka", h, flush=True)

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
