"""Gece sahnesinin geometrisi: garın önündeki kıyamet sonrası sokak (kadrajı kenardan kenara doldurur).

Solda bombalanmış garın terası, burç penceresinde nişancı yuvası, dar yan merdiven; avluda ikmal kampı ve makineli
tüfek kulesi. Sağa doğru cadde: kırık asfalt, gömülü tramvay rayı, kraterler, raydan çıkmış tramvay, yanık araçlar;
arkada yıkık dükkân cepheleri ve çökmüş apartman, önde moloz ve tel örgü. build_front.py çağırır: street.build(globals())."""
import bpy, math, random
import numpy as np
from mathutils import Vector
from common import *
import common
import ruins, parts
from ruinkit import *
import ruinkit
import stonekit as SK
import siperkit
import rubblekit as RB
import carkit as CK
import streetkit as SX
from siperkit import sandbag, sandbag_wall, sandbag_ring     # yayılan gerçek torbalar


def ruined_wall(name, u0, u1, z0, z1, fn, core, face, holes=(), openings=(), seed=1, thick=0.28, top=None, peel=0.5, cell=None, **kw):
    """Kesme taş yüzlü duvarlar taş taş örülür (stonekit); sıvalı tuğla cepheler eski kurucuda kalır."""
    if face is not None and face.name.startswith("sk_trim"):
        w = (1.0, 0.9, 0.55, 0.4)[STAGE]
        return SK.stone_wall(name, u0, u1, z0, z1, fn, STONE["m"], holes, openings, seed, thick, top, res=0.032 if name == "wing" else 0.02, wear=w, missing=(0.022, 0.012, 0.0, 0.0)[STAGE])
    return SK.brick_wall(name, u0, u1, z0, z1, fn, core, face, holes, openings, seed, thick, top, peel)


broken_slab = SK.broken_slab


STAGE, STONE = 0, {}


def painted(name, color, wear=0.5, rough=0.45, rust="rusty_metal_03", rtint=(0.42, 0.3, 0.24), chip=1.0, dust=0.35):
    """Boyalı sac: soyulmuş boya altından taranmış pas; aşağıda çamur, üstte toz."""
    b = MB(name)
    v = common._obj_vec(b)
    T = common._tex_layer(b, v, rust, 1.1, rtint, 0.2)
    n = b.math("ADD", b.math("MULTIPLY", b.noise(v, 1.7 * chip, 7, 0.68), 0.75), b.math("MULTIPLY", b.noise(v, 14.0 * chip, 4, 0.6), 0.25))
    mr = b.node("ShaderNodeMapRange", i_From_Min=0.62 - wear * 0.3, i_From_Max=0.66 - wear * 0.3)
    at = b.node("ShaderNodeAttribute", attribute_name="rusty")
    n = b.math("ADD", n, b.math("MULTIPLY", at.outputs["Fac"], 0.22))
    b.link(n, mr.inputs[0])
    fade = b.mix(b.math("MULTIPLY", b.noise(v, 0.8, 4), 0.75), color, tuple(c * 0.55 + 0.09 for c in color))
    st = b.node("ShaderNodeMapping"); st.inputs["Scale"].default_value = (9.0, 9.0, 0.8); b.link(v, st.inputs[0])
    sm = b.node("ShaderNodeMapRange", i_From_Min=0.47, i_From_Max=0.7); b.link(b.noise(st.outputs[0], 1.0, 6, 0.65), sm.inputs[0])
    fade = b.mix(b.math("MULTIPLY", sm.outputs[0], 0.62), fade, (0.070, 0.048, 0.034))            # pas ve kir akıntısı
    sc_ = b.node("ShaderNodeMapping"); sc_.inputs["Scale"].default_value = (2.0, 2.0, 30.0); b.link(v, sc_.inputs[0])
    sr = b.node("ShaderNodeMapRange", i_From_Min=0.64, i_From_Max=0.70); b.link(b.noise(sc_.outputs[0], 1.6, 4, 0.7), sr.inputs[0])
    fade = b.mix(b.math("MULTIPLY", sr.outputs[0], 0.5), fade, tuple(c * 0.4 + 0.16 for c in color))   # boyuna çizikler
    col = b.mix(mr.outputs[0], fade, T["col"])
    D = common._tex_layer(b, v, "dirt", 2.0, (0.5, 0.45, 0.38), 0.0)
    dm = b.node("ShaderNodeMapRange", i_From_Min=0.5, i_From_Max=0.8)
    b.link(b.noise(v, 1.1, 5, 0.6), dm.inputs[0])
    col = b.mix(b.math("MULTIPLY", dm.outputs[0], dust), col, D["col"])
    b.set("Base Color", col)
    rn = b.node("ShaderNodeMix", data_type="FLOAT"); b.link(mr.outputs[0], rn.inputs[0]); rn.inputs[2].default_value = rough; b.link(T["rough"], rn.inputs[3])
    b.set("Roughness", rn.outputs[0]); b.set("Metallic", 0.15)
    b.bump(b.math("SUBTRACT", b.math("MULTIPLY", T["h"], b.math("MULTIPLY", mr.outputs[0], 0.6)), b.math("MULTIPLY", mr.outputs[0], 0.5)), 0.6, 0.01)
    return b.mat


def _obj_vec(b):
    """Sahne koordinatı + nesnenin konumu: orijinde kurulu zeminler değişmez, tek tek konan parçalar farklı doku yeri alır."""
    v = b.node("ShaderNodeVectorMath", operation="ADD")
    b.link(b.node("ShaderNodeTexCoord").outputs["Object"], v.inputs[0])
    b.link(b.node("ShaderNodeObjectInfo").outputs["Location"], v.inputs[1])
    return v.outputs[0]


common._obj_vec = _obj_vec


def materials(MAT, m, SPOTS):
    L = mat_layered
    # taranmış dokuların çiğ rengi: hardal pas kahveye, pembe sıva griye, turuncu çakıl toprağa döner
    common.TEX_FIX.update({"rusty_metal_03": (0.462, 0.62, 0.80), "rusty_metal_02": (0.462, 0.55, 0.78), "rust_coarse_01": (0.49, 0.7, 0.85), "rocky_gravel": (0.505, 0.42, 0.78),
                           "rebar_reinforced_concrete": (0.5, 0.10, 0.72), "broken_brick_wall": (0.5, 0.60, 0.86), "red_brick_plaster_patch_02": (0.5, 0.66, 0.9),
                           "rough_plaster_brick_02": (0.5, 0.75, 0.95), "brown_mud_rocks_01": (0.5, 0.7, 1.0), "rusted_shutter": (0.48, 0.65, 0.85), "rusty_painted_metal": (0.49, 0.65, 0.9)})
    dust = {"asset": "dirt", "size": 2.5, "tint": (0.95, 0.9, 0.82), "scale": 0.35, "lo": 0.45, "hi": 0.7, "cavity": 1.0, "amount": 0.6}
    mud = {"asset": "brown_mud_02", "size": 2.6, "tint": (0.8, 0.78, 0.74), "scale": 0.32, "lo": 0.7, "hi": 0.86, "cavity": 0.9, "amount": 0.6}
    debris = {"asset": "concrete_debris", "size": 1.6, "tint": (0.95, 0.93, 0.9), "scale": 0.45, "lo": 0.6, "hi": 0.68, "cavity": 0.4, "bump": 1.6}
    leaves = {"asset": "dry_decay_leaves", "size": 1.5, "tint": (0.62, 0.52, 0.42), "scale": 0.6, "lo": 0.62, "hi": 0.7, "cavity": 0.6}
    burnt = {"asset": "burned_ground_01", "size": 2.2, "tint": (0.42, 0.39, 0.38), "spots": SPOTS["burn"], "bump": 0.9}
    rub = {"asset": "rubble", "size": 1.9, "tint": (0.66, 0.63, 0.6), "spots": SPOTS["rubble"], "bump": 1.8}
    wet = (0.36, 0.6, 0.625)
    MAT["asphalt"] = L("st_asphalt", ("asphalt_02", 2.7, (1.62, 1.55, 1.48)), [
        {"asset": "cracked_concrete_02", "size": 2.9, "tint": (0.78, 0.82, 0.88), "scale": 0.24, "lo": 0.47, "hi": 0.52, "bump": 1.6},
        {"asset": "asphalt_04", "size": 2.2, "tint": (0.62, 0.61, 0.6), "scale": 0.3, "lo": 0.6, "hi": 0.63},
        {"asset": "tarred_gravel", "size": 1.5, "tint": (1.05, 1.0, 0.95), "scale": 0.55, "lo": 0.63, "hi": 0.65, "bump": 2.4},
        dict(dust, amount=0.36, lo=0.52, hi=0.74), dict(mud, amount=0.4, lo=0.74, hi=0.86), debris, leaves, rub, burnt], grime=0.4, puddles=(0.36, 0.62, 0.64),
        cracks=[(0.4, 0.02, 0.36), (1.5, 0.01, 0.48), (4.6, 0.006, 0.55)])
    MAT["walk"] = L("st_walk", ("concrete_pavement_02", 2.4, (1.15, 1.1, 1.03)), [
        {"asset": "cracked_concrete_02", "size": 2.6, "tint": (1.0, 0.97, 0.92), "scale": 0.4, "lo": 0.54, "hi": 0.6, "bump": 1.4},
        dust, mud, leaves, debris, rub, burnt], grime=0.55, puddles=(0.5, 0.63, 0.65))
    MAT["yard"] = L("st_yard", ("cobblestone_floor_08", 1.6, (0.62, 0.58, 0.53)), [
        dict(mud, scale=0.4, lo=0.5, hi=0.64), {"asset": "muddy_tracks", "size": 2.6, "tint": (0.5, 0.45, 0.4), "scale": 0.35, "lo": 0.55, "hi": 0.66},
        dust, leaves, rub, burnt], grime=0.5, puddles=(0.45, 0.6, 0.625))
    MAT["lot"] = L("st_lot", ("brown_mud_rocks_01", 2.4, (0.95, 0.9, 0.84)), [
        {"asset": "rocky_gravel", "size": 1.8, "tint": (0.6, 0.56, 0.5), "scale": 0.35, "lo": 0.5, "hi": 0.64},
        dict(debris, scale=0.9, lo=0.57, hi=0.62, cavity=0.9, tint=(0.52, 0.485, 0.43), amount=0.62), {"asset": "withered_grass", "size": 1.6, "tint": (0.72, 0.68, 0.55), "scale": 0.5, "lo": 0.56, "hi": 0.66, "amount": 0.8}, leaves, rub, burnt], grime=0.5, puddles=(0.4, 0.6, 0.63))
    MAT["setts"] = L("st_setts", ("cobblestone_floor_04", 1.6, (0.9, 0.87, 0.83)), [dust, mud, leaves, burnt], grime=0.5, puddles=(0.5, 0.62, 0.64))
    MAT["curb"] = L("st_curb", ("cracked_concrete_02", 1.6, (0.85, 0.83, 0.79)), [dust, leaves], grime=0.5)
    MAT["conc"] = L("st_conc", ("cracked_concrete_02", 2.2, (0.78, 0.76, 0.72)), [
        {"asset": "rebar_reinforced_concrete", "size": 1.6, "tint": (0.75, 0.72, 0.68), "scale": 0.5, "lo": 0.6, "hi": 0.66, "bump": 1.6}, dust, burnt], grime=0.55)
    MAT["brickw"] = L("st_brick", ("broken_brick_wall", 2.0, (0.62, 0.52, 0.46)), [
        {"asset": "red_brick_plaster_patch_02", "size": 2.2, "tint": (0.6, 0.52, 0.46), "scale": 0.4, "lo": 0.52, "hi": 0.6}], grime=0.6)
    soot = SPOTS.get("soot")
    for k, (asset, tint) in {"pl_ochre": ("rough_plaster_brick_02", (0.95, 0.78, 0.5)), "pl_grey": ("concrete_wall_008", (0.8, 0.78, 0.74)),
                             "pl_green": ("worn_mossy_plasterwall", (0.8, 0.86, 0.74)), "pl_rose": ("damaged_plaster", (0.86, 0.62, 0.52)),
                             "pl_blue": ("damaged_plaster", (0.56, 0.66, 0.72))}.items():
        MAT[k] = L("st_" + k, (asset, 2.6, tint), [
            {"asset": "worn_cracked_plaster", "size": 2.0, "tint": tuple(c * 0.9 for c in tint), "scale": 0.5, "lo": 0.52, "hi": 0.6, "amount": 0.7},
            {"asset": "worn_mossy_plasterwall", "size": 2.4, "tint": (0.5, 0.5, 0.44), "scale": 0.35, "lo": 0.58, "hi": 0.66, "amount": 0.7}], grime=0.75)
    STONE["m"] = SK.mat_stone()
    MAT["ashlar"] = SK.mat_stone("sk_trim", (0.56, 0.51, 0.43), wall=False)     # söve, denizlik, silme: tek parça taş
    MAT["ashlar_core"] = L("st_ashlar_core", ("byzantine_stone_wall", 1.7, (0.5, 0.46, 0.41)), [], grime=0.6)
    MAT["rust2"] = mat_pbr("st_rust2", "rusty_metal_03", 1.0, (0.45, 0.33, 0.27), 0.4, metal=0.35)
    MAT["steel2"] = mat_pbr("st_steel2", "rusty_metal_02", 1.2, (0.42, 0.38, 0.36), 0.4, metal=0.6)
    MAT["tin"] = L("st_tin", ("worn_corrugated_iron", 1.6, (0.5, 0.47, 0.45)), [{"asset": "rusty_metal_03", "size": 1.1, "tint": (0.45, 0.32, 0.26), "scale": 0.8, "lo": 0.5, "hi": 0.6}], grime=0.4, metal=0.3)
    MAT["shutter"] = L("st_shutter", ("rusted_shutter", 2.0, (0.6, 0.58, 0.55)), [dict(dust, amount=0.4)], grime=0.6, metal=0.2)
    MAT["shutter2"] = L("st_shutter2", ("painted_metal_shutter", 2.0, (0.5, 0.52, 0.5)), [{"asset": "rusty_metal_03", "size": 1.1, "tint": (0.42, 0.3, 0.25), "scale": 0.9, "lo": 0.54, "hi": 0.6}], grime=0.6)
    MAT["bag1"] = L("st_bag1", ("hessian_230", 0.45, (0.62, 0.52, 0.38)), [{"asset": "dirt", "size": 1.0, "tint": (0.42, 0.36, 0.3), "scale": 3.0, "lo": 0.45, "hi": 0.7, "amount": 0.75}], grime=0.3)
    MAT["bag2"] = L("st_bag2", ("hessian_230", 0.45, (0.44, 0.43, 0.32)), [{"asset": "brown_mud_02", "size": 1.0, "tint": (0.4, 0.35, 0.3), "scale": 3.0, "lo": 0.45, "hi": 0.68, "amount": 0.8}], grime=0.3)
    MAT["bag3"] = L("st_bag3", ("hessian_230", 0.45, (0.5, 0.44, 0.36)), [{"asset": "burned_ground_01", "size": 1.0, "tint": (0.4, 0.37, 0.35), "scale": 3.0, "lo": 0.5, "hi": 0.7, "amount": 0.7}], grime=0.3)
    MAT["cloth"] = L("st_cloth", ("rough_linen", 0.8, (0.7, 0.6, 0.44)), [{"asset": "dirt", "size": 1.4, "tint": (0.4, 0.35, 0.3), "scale": 1.4, "lo": 0.45, "hi": 0.65, "amount": 0.7}], grime=0.3)
    MAT["tarp"] = L("st_tarp", ("hessian_230", 0.3, (0.24, 0.27, 0.19)), [{"asset": "dirt", "size": 1.6, "tint": (0.45, 0.4, 0.33), "scale": 1.2, "lo": 0.48, "hi": 0.66, "amount": 0.6}], grime=0.4)
    MAT["tarpb"] = L("st_tarpb", ("hessian_230", 0.3, (0.12, 0.2, 0.3)), [{"asset": "dirt", "size": 1.6, "tint": (0.45, 0.4, 0.33), "scale": 1.2, "lo": 0.48, "hi": 0.66, "amount": 0.6}], grime=0.4)
    MAT["timber"] = mat_pbr("st_timber", "weathered_planks", 1.4, (0.62, 0.54, 0.46), 0.45)
    MAT["tiles_in"] = L("st_tiles", ("interior_tiles", 1.6, (0.6, 0.58, 0.54)), [dust], grime=0.6)
    MAT["interior"] = mat_simple("st_interior", (0.02, 0.018, 0.016), 0.95, noise_amt=0.4)
    MAT["walk_clean"] = L("st_walk_clean", ("concrete_pavement_02", 2.4, (1.15, 1.1, 1.03)), [
        {"asset": "cracked_concrete_02", "size": 2.6, "tint": (1.0, 0.97, 0.92), "scale": 0.4, "lo": 0.6, "hi": 0.66, "bump": 1.2}, dict(dust, amount=0.35)], grime=0.45, puddles=(0.6, 0.66, 0.68))
    MAT["newbrick"] = L("st_newbrick", ("red_brick_plaster_patch_02", 2.0, (0.85, 0.62, 0.5)), [
        {"asset": "broken_brick_wall", "size": 2.0, "tint": (0.8, 0.62, 0.52), "scale": 0.5, "lo": 0.5, "hi": 0.58}], grime=0.35)
    MAT["steelplate"] = L("st_steelplate", ("rusty_painted_metal", 1.6, (0.6, 0.62, 0.6)), [
        {"asset": "rusty_metal_03", "size": 1.0, "tint": (0.45, 0.32, 0.26), "scale": 0.9, "lo": 0.56, "hi": 0.64}], grime=0.4, metal=0.35)
    MAT["green2"] = L("st_green2", ("green_metal_rust", 1.6, (0.55, 0.6, 0.5)), [dict(dust, amount=0.4)], grime=0.4, metal=0.2)
    MAT["win_warm"] = mat_emit("st_win_warm", (1.0, 0.56, 0.24), 0.0, 1.7)
    MAT["flood"] = mat_emit("st_flood", (0.9, 0.95, 1.0), 0.0, 40.0)
    MAT["black"] = mat_simple("st_black", (0.012, 0.011, 0.01), 0.85, noise_amt=0.3)
    MAT["wheel"] = L("st_wheel", ("rusty_metal_03", 1.1, (0.20, 0.14, 0.11)), [], grime=0.6, metal=0.3)
    MAT["pane"] = MAT_["pane"] = mat_pane()
    MAT["shard"] = mat_simple("st_shard", (0.1, 0.13, 0.13), 0.08, noise_amt=0.1)
    MAT["carcass"] = L("st_carcass", ("rusty_metal_03", 1.3, (0.42, 0.3, 0.24)), [
        {"asset": "burned_ground_01", "size": 1.0, "tint": (0.5, 0.48, 0.47), "scale": 1.0, "lo": 0.48, "hi": 0.62}], grime=0.35, metal=0.15)
    MAT["car_a"] = painted("st_car_a", (0.09, 0.13, 0.17), 0.62)
    MAT["car_b"] = painted("st_car_b", (0.42, 0.4, 0.36), 0.55)
    MAT["car_y"] = painted("st_car_y", (0.40, 0.275, 0.07), 0.6)
    MAT["tram_red"] = painted("st_tram_red", (0.27, 0.036, 0.028), 0.36, chip=1.3, dust=0.55)
    MAT["tram_cream"] = painted("st_tram_cream", (0.52, 0.46, 0.345), 0.34, chip=1.3, dust=0.55)
    MAT["tram_roof"] = painted("st_tram_roof", (0.2, 0.2, 0.185), 0.42, chip=0.9, dust=0.6)
    for k, c in {"sg_red": (0.33, 0.03, 0.025), "sg_blue": (0.03, 0.09, 0.2), "sg_green": (0.03, 0.13, 0.07), "sg_white": (0.55, 0.53, 0.48), "sg_yel": (0.5, 0.34, 0.04)}.items():
        MAT[k] = painted("st_" + k, c, 0.42, chip=1.6)
    MAT["pw"] = paint_mat("st_pw", (0.62, 0.6, 0.55), 0.35)
    MAT["pr"] = paint_mat("st_pr", (0.32, 0.012, 0.01), 0.1)
    MAT["px"] = paint_mat("st_px", (0.135, 0.018, 0.013), 0.5, 4.0)      # kapıya sürülmüş eski kırmızı boya
    MAT["pk"] = paint_mat("st_pk", (0.012, 0.012, 0.012), 0.2)
    MAT["road_paint"] = paint_mat("st_road_paint", (0.5, 0.49, 0.45), 0.75, 2.2)
    MAT["bloodp"] = paint_mat("st_bloodp", (0.03, 0.0045, 0.003), 0.25, 6.0)
    MAT["brass2"] = mat_simple("st_brass", (0.32, 0.22, 0.08), 0.4, 0.8, noise_amt=0.6, nscale=9)
    MAT["fire_glow"] = mat_emit("st_fire_glow", (1.0, 0.35, 0.08), 0.0, 14.0)
    MAT["bulb"] = mat_emit("st_bulb", (1.0, 0.68, 0.36), 0.0, 30.0)
    MAT["posterA"] = mat_pbr("st_poster", "rough_plaster_broken", 0.8, (0.9, 0.85, 0.72), 0.5)


MAT_ = {}


def mat_pane():
    """Kırık camekân camı: arkası görünür, toz ve kir köşelerde toplanır, kırık yüzü göğü yansıtır."""
    m_ = bpy.data.materials.new("st_pane"); m_.use_nodes = True
    nt = m_.node_tree; nt.nodes.clear()
    N = nt.nodes.new; ln = nt.links.new
    out = N("ShaderNodeOutputMaterial"); mix = N("ShaderNodeMixShader"); tr = N("ShaderNodeBsdfTransparent"); pb = N("ShaderNodeBsdfPrincipled")
    tr.inputs[0].default_value = (0.62, 0.70, 0.68, 1.0)
    pb.inputs["Base Color"].default_value = (0.105, 0.105, 0.09, 1.0); pb.inputs["Roughness"].default_value = 0.22
    co = N("ShaderNodeTexCoord"); no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3.2; no.inputs["Detail"].default_value = 8.0; no.inputs["Roughness"].default_value = 0.7
    ra = N("ShaderNodeValToRGB"); ra.color_ramp.elements[0].position = 0.36; ra.color_ramp.elements[0].color = (0.16, 0.16, 0.16, 1); ra.color_ramp.elements[1].position = 0.68; ra.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1)
    ln(co.outputs["Object"], no.inputs["Vector"]); ln(no.outputs["Fac"], ra.inputs["Fac"]); ln(ra.outputs["Color"], mix.inputs[0])
    ln(tr.outputs[0], mix.inputs[1]); ln(pb.outputs[0], mix.inputs[2]); ln(mix.outputs[0], out.inputs["Surface"])
    return m_


def broken_pane(x0, x1, y, z0, z1, sd):
    """Çerçevesinde kalmış kırık cam: ortası düzensiz boşluk, kenarda geniş, düz ve eğri kırıklı parçalar; yer yer bütün kenar boş."""
    q = random.Random(sd * 7919 + 13)
    w, h = x1 - x0, z1 - z0
    per = 2 * (w + h)
    def edge(t):
        t %= per
        for (L_, px, pz, dx, dz) in ((w, x0, z0, 1, 0), (h, x1, z0, 0, 1), (w, x1, z1, -1, 0), (h, x0, z1, 0, -1)):
            if t <= L_:
                return px + dx * t, pz + dz * t
            t -= L_
        return x0, z0
    # boşluğun merkezi ve kırık ışınları: köşelerde cam daha çok kalır, vurulan yana yakın kenar boşalır
    cx, cz = x0 + w * q.uniform(0.3, 0.7), z0 + h * q.uniform(0.35, 0.75)
    ts = []; t = q.uniform(0, 0.2)
    while t < per:
        ts.append(t); t += q.choice((0.05, 0.09, 0.16, 0.24, 0.33)) * q.uniform(0.8, 1.25)
    corners = (0.0, w, w + h, 2 * w + h)
    ts = sorted(ts + list(corners))
    gone0 = q.uniform(0, per); gonel = per * q.uniform(0.22, 0.42)
    keep = []
    for t in ts:
        ex, ez = edge(t)
        k = q.uniform(0.04, 0.30) if q.random() < 0.6 else q.uniform(0.30, 0.62)
        if any(abs(t - c_) < 0.02 for c_ in corners):
            k = max(k, q.uniform(0.18, 0.45))
        if (t - gone0) % per < gonel:
            k = 0.0 if q.random() < 0.75 else q.uniform(0.03, 0.10)
        keep.append((ex, ez, ex + (cx - ex) * k + q.uniform(-0.02, 0.02) * (k > 0), ez + (cz - ez) * k + q.uniform(-0.02, 0.02) * (k > 0), k))
    V, F = [], []
    for i, A_ in enumerate(keep):
        B_ = keep[(i + 1) % len(keep)]
        if A_[4] <= 0.0 and B_[4] <= 0.0:
            continue
        n = len(V)
        V += [(A_[0], y, A_[1]), (B_[0], y, B_[1]), (B_[2], y, B_[3]), (A_[2], y, A_[3])]
        if A_[4] <= 0.0:
            F.append((n, n + 1, n + 2))
        elif B_[4] <= 0.0:
            F.append((n, n + 1, n + 3))
        else:
            F.append((n, n + 1, n + 2, n + 3))
    if F:
        raw_mesh("pane", V, F, MAT_["pane"])


def build(G):
    m, MAT, OBST, LIGHTS, FXP = G["m"], G["MAT"], G["OBST"], G["LIGHTS"], G["FXP"]
    S = 1.0 / m(1.0)
    XT, XS, ZT = G["XT"] * S, G["XS"] * S, G["ZT"] * S
    SY0, SY1 = G["STAIR"][0] * S, G["STAIR"][1] * S
    RY0, RY1, RX0 = G["ROAD_Y"][0] * S, G["ROAD_Y"][1] * S, G["ROAD_X0"] * S
    XF = G["XF"] * S
    XE = 31.0
    R = random.Random(2041)
    CR = [(6.4, 2.9, 1.25, 0.16), (12.8, -2.4, 1.5, 0.2), (19.2, 3.6, 1.7, 0.22), (16.2, 0.9, 0.7, 0.1), (9.4, 5.0, 0.8, 0.1), (24.0, -1.4, 1.4, 0.18), (3.4, -3.9, 0.7, 0.09)]
    burn = [(m(x), m(y), r * 1.55, 1.0) for (x, y, r, d) in CR] + [
        (m(9.6), m(8.3), 2.6, 1.0), (m(17.6), m(-6.6), 3.0, 0.9), (m(5.0), m(-7.3), 2.2, 0.9), (m(-2.9), m(-0.4), 0.8, 0.8), (m(22.0), m(9.4), 2.6, 1.0), (m(13.5), m(-9.0), 2.5, 0.8)]
    rubs = [(m(11.0), m(-8.6), 3.4, 1.0), (m(-8.0), m(7.6), 1.6, 0.9), (m(1.0), m(-8.4), 1.5, 0.8), (m(15.0), m(11.5), 3.0, 0.9), (m(4.0), m(11.5), 2.4, 0.9), (m(-4.4), m(9.6), 1.8, 0.8), (m(25.5), m(-8.0), 2.0, 0.9)]
    materials(MAT, m, {"burn": burn, "rubble": rubs})
    K = ruins.Kit(G, 911); K.xmax = 99.0
    K.chunk_mats = [MAT["chunk"], MAT["chunk2"], MAT["conc"], MAT["brick"], MAT["brick"], MAT["brick"]]
    gm, pile = K.gm, RB.heap_fn(K)
    BAGS = [MAT["bag1"], MAT["bag2"], MAT["bag3"]]
    carm = lambda body: {"body": MAT[body], "dark": MAT["black"], "metal": MAT["rust2"], "tire": MAT["tire"], "seat": MAT["carcass"], "glass": MAT["shard"]}

    def fire(x, y, z, s, e=1200, dz=0.7, colr=(1.0, 0.46, 0.14)):
        FXP.append({"kind": "fire", "p": [m(x), m(y), m(z)], "s": s})
        if e:
            LIGHTS.append((m(x), m(y), m(z + dz), colr, e, "fire"))

    def obst(x, y, r):
        OBST.append({"kind": "circle", "c": [m(x), m(y)], "r": m(r)})

    # ================================================================== zemin
    def h_road(X, Y):
        z = -0.15 + (fbm(X, Y, 0.35, 4, 3) - 0.5) * 0.07 + (fbm(X, Y, 5.0, 3, 8) - 0.5) * 0.012
        dm = np.clip((fbm(X, Y, 0.22, 3, 77) - 0.5) * 9, 0, 1)
        z += plates(X, Y, 620, 5, 0.03, RX0, XE, RY0, RY1, dm)
        # tekerlek izleri ve kenar çöküntüsü
        z -= 0.03 * np.exp(-((np.abs(Y) - 3.4) / 0.5) ** 2)
        return z + craters(X, Y, CR)

    def h_flat(X, Y, s=1):
        return (fbm(X, Y, 0.5, 4, 21 + s) - 0.5) * 0.05 + plates(X, Y, 500, 30 + s, 0.018, X.min(), X.max(), Y.min(), Y.max(), np.clip((fbm(X, Y, 0.3, 3, 60 + s) - 0.48) * 8, 0, 1))
    field("road", RX0, XE, RY0, RY1, 0.05, h_road, MAT["asphalt"])
    field("walk_n", RX0 - 2.4, XE, -9.6, RY0 - 0.14, 0.06, lambda X, Y: h_flat(X, Y, 1), MAT["walk"])
    field("walk_s", RX0, XE, RY1 + 0.14, 9.0, 0.06, lambda X, Y: h_flat(X, Y, 2), MAT["walk"])
    field("yard", -6.0, RX0 - 0.1, -9.6, 9.0, 0.06, lambda X, Y: (fbm(X, Y, 0.4, 4, 91) - 0.5) * 0.07 + (fbm(X, Y, 2.2, 3, 92) - 0.5) * 0.02, MAT["yard"])
    field("lot", -18.0, XE, 9.0, 20.0, 0.1, lambda X, Y: (fbm(X, Y, 0.28, 5, 95) - 0.45) * 0.55 * np.clip((Y - 9.0) / 2.0, 0, 1) - 0.01, MAT["lot"])
    field("lot_w", -18.0, -5.9, 7.7, 9.05, 0.08, lambda X, Y: (fbm(X, Y, 0.6, 4, 98) - 0.5) * 0.06 - 0.005, MAT["lot"])
    field("back", -18.0, XE, -22.0, -9.6, 0.15, lambda X, Y: (fbm(X, Y, 0.3, 4, 97) - 0.5) * 0.5 * np.clip((-9.6 - Y) / 1.5, 0, 1) - 0.01, MAT["lot"])
    # bordürler: parça parça, kimi devrik ya da eksik
    x = RX0
    while x < XE:
        for (y, seed) in ((RY0 - 0.07, 1), (RY1 + 0.07, 2)):
            if R.random() < 0.9 and not (9.2 < x < 13.0 and y < 0 and R.random() < 0.6):
                o = raw_box(x + 0.5, y + R.uniform(-0.03, 0.03), -0.2, 0.97, 0.15, 0.225 + R.uniform(-0.03, 0.02), MAT["curb"], rz=R.uniform(-0.04, 0.04), ry=R.uniform(-0.03, 0.03), bev=0.02, coll=ground_coll)
        x += 1.0
    # sökülen bordürün yerinde toprak ve kaldırımın kırık alt kenarı görünür
    soil = lambda X, Y: -0.135 + (fbm(X, Y, 1.6, 4, 61) - 0.5) * 0.09
    field("gutter_n", RX0 - 0.3, XE, RY0 - 0.34, RY0 + 0.12, 0.04, soil, MAT["lot"])
    field("gutter_s", RX0 - 0.3, XE, RY1 - 0.12, RY1 + 0.34, 0.04, soil, MAT["lot"])
    field("gutter_w", RX0 - 0.34, RX0 + 0.12, RY0 - 0.3, RY1 + 0.3, 0.04, soil, MAT["lot"])
    raw_box((RX0 + XE) / 2 - 1.2, RY0 - 0.21, -0.3, XE - RX0 + 2.4, 0.1, 0.27, MAT["conc"], coll=ground_coll)
    y = RY0
    while y < RY1:
        raw_box(RX0 - 0.05, y + 0.5, -0.2, 0.15, 0.97, 0.225 + R.uniform(-0.03, 0.02), MAT["curb"], rz=R.uniform(-0.04, 0.04), bev=0.02, coll=ground_coll)
        y += 1.0
    # gömülü tramvay rayı: iki çelik şerit, arası parke; uçta patlamayla kıvrılmış
    TY = -1.0
    field("setts", RX0 + 1.2, XE, TY - 1.0, TY + 1.0, 0.05, lambda X, Y: h_road(X, Y) + 0.012 - 0.1 * np.clip(1.0 - (1.0 - np.abs(Y - TY)) / 0.12, 0, 1) - 0.3 * (fbm(X, Y, 0.45, 4, 15) > 0.62), MAT["setts"])
    for s in (-1, 1):
        px = [(RX0 + 2.4, TY + s * 0.72, 0.02 + (0.75 if s > 0 else 0.35)), (RX0 + 2.8, TY + s * 0.72 + 0.25, 0.3 if s > 0 else 0.1), (RX0 + 3.6, TY + s * 0.72 + 0.06, -0.1)]
        o = tube("rail_bent", px + [(RX0 + 4.6, TY + s * 0.72, -0.13)], 0.034, MAT["steel2"], ground_coll)
        raw_box((RX0 + 4.6 + XE) / 2, TY + s * 0.72, -0.2, XE - RX0 - 4.6, 0.06, 0.078, MAT["steel2"], coll=ground_coll)
        raw_box((RX0 + 4.6 + XE) / 2, TY + s * 0.655, -0.2, XE - RX0 - 4.6, 0.03, 0.055, MAT["black"], coll=ground_coll)
    # silinmiş yol çizgileri, yaya geçidi artığı
    gx, gy = np.linspace(RX0, XE, int((XE - RX0) / 0.05) + 1), np.linspace(RY0, RY1, int((RY1 - RY0) / 0.05) + 1)

    def paint(xc, yc, lx, ly):
        """Yol boyası asfaltın kendi ızgarasına serilir: çukura iner, kırık plakayla birlikte kalkar, havada asılı kalmaz."""
        ax, ay = gx[np.abs(gx - xc) <= lx / 2 + 0.01], gy[np.abs(gy - yc) <= ly / 2 + 0.01]
        X, Y = np.meshgrid(ax, ay, indexing="ij")
        idx = np.arange(X.size).reshape(X.shape)
        f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        raw_mesh("paint", np.stack([X, Y, h_road(X, Y) + 0.004], -1).reshape(-1, 3), f, MAT["road_paint"], ground_coll, smooth=True)
    for k in range(9):
        paint(5.0 + k * 3.0, 2.6, 1.5, 0.15)
    for k in range(9):
        if abs(-5.2 + k * 1.25 - TY) > 1.2:      # ray yatağının parkesinde boya yok
            paint(3.5, -5.2 + k * 1.25, 1.7, 0.5)
    text("DUR", 8.4, 0.0, -0.135, 1.5, MAT["road_paint"], face="z", rot=math.pi / 2, squeeze=0.8)
    # kurumuş kan: göllenme, etrafında damlalar ve sürüklenme izi
    for (x, y, r, a) in ((2.4, 1.2, 0.75, 0.3), (4.8, -2.6, 0.6, 1.1), (7.6, 1.6, 0.8, 0.1), (10.6, -0.6, 0.5, 0.0), (15.0, 3.4, 0.9, 0.4), (12.4, 4.4, 0.55, 2.0)):
        blood_stain(x, y, -0.126, r, a, int(x * 10))

    # ================================================================== kuzey cepheleri: dükkânlar, üstünde daireler
    YB = -9.3
    fn = wall_x(YB)

    def shop(x0, x1, plaster, name, sg, shutter, seed, goods="", top=None, glow=0.0, door=True, windows=True, gs=1.0, mark=False):
        """Tek dükkân: ayaklar, camekân/kepenk, tabela, tente; üst katta pencereler ve balkon."""
        rs = random.Random(seed)
        w = x1 - x0
        oz = 2.55
        ops = [(x0 + 0.35, x1 - 0.35 - (1.15 if door else 0), 0.35 if shutter not in ("half", "gone") else 0.0, oz)]
        if door:
            ops.append((x1 - 1.35, x1 - 0.35, 0.0, 2.3))
        wins = []
        if windows:
            n = max(1, int(w / 2.0))
            for k in range(n):
                c = x0 + w * (k + 0.5) / n
                wins.append((c - 0.55, c + 0.55, 4.15, 5.85))
        holes = [(rs.uniform(x0, x1), rs.uniform(3.0, 6.0), rs.uniform(0.25, 0.8)) for _ in range(rs.randint(1, 3))]
        holes += [(rs.uniform(x0, x1), rs.uniform(0.5, 3.0), rs.uniform(0.06, 0.14)) for _ in range(16)]
        ruined_wall("shop", x0, x1, 0, 7.4, fn, MAT["brickw"], MAT[plaster], holes, ops + wins, seed, 0.3, top, peel=rs.uniform(0.42, 0.58))
        # dükkân içi: fayans zemin, arka duvar, raflar
        raw_box((x0 + x1) / 2, YB - 2.2, 0.02, w - 0.1, 3.9, 0.05, MAT["tiles_in"])
        raw_box((x0 + x1) / 2, YB - 4.0, 0, w, 0.2, 3.1, MAT["interior"])
        raw_box((x0 + x1) / 2, YB - 2.2, 2.95, w, 4.0, 0.22, MAT["conc"])
        for xx in (x0 + 0.05, x1 - 0.05):
            raw_box(xx, YB - 2.2, 0, 0.12, 3.9, 3.0, MAT["interior"])
        if goods:
            gm(goods, (x0 + x1) / 2 - 0.4, YB - 2.0, 0.07, rot=rs.uniform(-0.3, 0.3), ground=False, scale=0.095 if "shelves" in goods else 1.0)
        # camekân çerçevesi ve sivri cam kırıkları
        a, b, c, d = ops[0]
        for xx in np.linspace(a, b, 4):
            raw_box(xx, YB - 0.12, c, 0.05, 0.06, d - c, MAT["steel2"])
        raw_box((a + b) / 2, YB - 0.12, d - 0.5, b - a, 0.06, 0.05, MAT["steel2"])
        if shutter in ("gone", "half", "glass"):
            for k in range(26):
                xx = rs.uniform(a, b); up = rs.random() < 0.4
                h = rs.uniform(0.1, 0.5)
                z0 = d - 0.45 if up else c
                v = [(xx - rs.uniform(0.05, 0.16), YB - 0.12, z0), (xx + rs.uniform(0.05, 0.16), YB - 0.12, z0), (xx + rs.uniform(-0.1, 0.1), YB - 0.12, z0 - h if up else z0 + h)]
            xs_ = np.linspace(a, b, 4)
            for q in range(3):
                broken_pane(xs_[q] + 0.025, xs_[q + 1] - 0.025, YB - 0.118, c, d - 0.5, seed * 10 + q)
                broken_pane(xs_[q] + 0.025, xs_[q + 1] - 0.025, YB - 0.118, d - 0.45, d, seed * 10 + 5 + q)
        if shutter == "closed" or shutter == "half" or shutter == "bent":
            h = {"closed": oz - 0.1, "half": 1.15, "bent": oz - 0.3}[shutter]
            sh = corrugated("shutter", b - a + 0.06, h, MAT["shutter" if seed % 2 else "shutter2"], 0.012, 0.09, bend=0.0, dent=0.16 if shutter != "closed" else 0.05, seed=seed, tear=0.12 if shutter == "bent" else 0.0)
            put(sh, (a + b) / 2, YB + 0.02, oz - h, rs.uniform(-0.02, 0.02) if shutter == "closed" else 0.0, 0.0, 0.0 if shutter == "closed" else rs.uniform(-0.06, 0.06))
            raw_box((a + b) / 2, YB + 0.1, oz - 0.06, b - a + 0.2, 0.3, 0.32, MAT["shutter2"], bev=0.04)
        elif shutter == "boards":
            for k in range(7):
                o = raw_box((a + b) / 2 + rs.uniform(-0.1, 0.1), YB + 0.05, c + 0.1 + k * 0.31, b - a + rs.uniform(0.0, 0.5), 0.035, 0.2, MAT["timber"], ry=rs.uniform(-0.12, 0.12))
        if door:
            o = raw_box(x1 - 0.85, YB - 0.15, 0.05, 0.95, 0.05, 2.15, MAT["timber" if seed % 3 else "steel2"], bev=0.01)
            for v in o.data.vertices:
                v.co.x -= 0.47
            wood = seed % 3
            rail = [(-0.47, 0.18, 0.86, 0.13), (-0.47, 1.0, 0.86, 0.13), (-0.47, 1.9, 0.86, 0.13)] if wood else [(-0.47, 0.03, 0.93, 0.3), (-0.47, 2.02, 0.93, 0.1), (-0.05, 0.03, 0.08, 2.1), (-0.89, 0.03, 0.08, 2.1)]
            for (cx_, z_, w_, h_) in rail + [(-0.84, 0.98, 0.05, 0.2), (-0.80, 1.06, 0.13, 0.03)]:      # kuşaklar, kapı kolu
                q = raw_box(0, 0, 0, w_, 0.03 if w_ > 0.2 or h_ > 1 else 0.05, h_, MAT["brass2"] if w_ < 0.14 and h_ < 0.3 else o.data.materials[0], bev=0.006)
                q.parent = o; q.location = (cx_, -0.036, z_)
            ang = rs.uniform(-1.2, 0.0)
            put(o, x1 - 0.38, YB - 0.12, 0.05, -0.03 if mark else ang, 0.0, rs.uniform(-0.05, 0.05) * (0.2 if mark else 1.0))
            if mark:        # karantina işareti kapalı kapının üstünde
                text("X", x1 - 0.90, YB - 0.055, 0.60, 1.25, MAT["px"], "PermanentMarker-Regular.ttf", rot=0.1)
        # tabela
        if name:
            sw = min(w - 0.3, 4.2)
            sgn = raw_box((x0 + x1) / 2, YB + 0.13, 2.78, sw, 0.12, 0.62, MAT[sg], bev=0.015)
            t = text(name, 0, 0, 0, 0.44, MAT["pw"], squeeze=min(1.0, (sw - 0.3) / (0.2 * len(name) + 0.01)))
            ang = rs.choice((0.0, rs.uniform(-0.09, 0.09)))
            sgn.rotation_euler = (0, -ang, 0)
            t.parent = sgn; t.location = (0, -0.07, 0.16)
        # üst kat: pencere kasaları, kırık camlar, tahtalar, balkon
        for (p, q, r, s_) in wins:
            c0 = (p + q) / 2
            raw_box(c0, YB + 0.06, r - 0.1, q - p + 0.3, 0.3, 0.1, MAT["conc"], bev=0.02)
            u = rs.random()
            raw_box(c0, YB - 1.6, r - 0.3, 2.0, 0.05, 2.6, MAT["interior"])
            for xx in (p + 0.03, c0, q - 0.03):
                raw_box(xx, YB - 0.14, r, 0.06, 0.07, s_ - r, MAT["timber"], ry=0.0 if u > 0.3 else rs.uniform(-0.1, 0.1))
            raw_box(c0, YB - 0.14, r + 1.05, q - p, 0.07, 0.05, MAT["timber"])
            if u < 0.35:
                for k in range(4):
                    raw_box(c0, YB + 0.05, r + 0.15 + k * 0.4, q - p + 0.3, 0.03, 0.17, MAT["timber"], ry=rs.uniform(-0.25, 0.25))
            elif u < 0.6:
                SX.curtain(p + 0.03, c0 + 0.16, YB - 0.10, s_ - 0.06, r - 0.25, seed, SX.mat_curtain("cur%d" % (seed % 3), ((0.86, 0.80, 0.68), (0.62, 0.36, 0.28), (0.52, 0.55, 0.50))[seed % 3]))
            if rs.random() < 0.6:
                vs = [g2b(m(p - 0.1), m(YB + 0.035), m(s_ - 0.1)), g2b(m(q + 0.1), m(YB + 0.035), m(s_ - 0.1)), g2b(m(q + 0.25), m(YB + 0.035), m(s_ + 1.6)), g2b(m(p - 0.25), m(YB + 0.035), m(s_ + 1.6))]
                ruins.soot_quad(vs, MAT["soot"])
        if windows and rs.random() < 0.75:
            bw = min(w - 0.6, 3.0)
            cx = (x0 + x1) / 2 + rs.uniform(-0.2, 0.2)
            broken_slab("balcony", (cx, YB + 0.55, 3.72), bw, 1.1, 0.16, (0, rs.uniform(-0.04, 0.04), 0), RB.mat_slab(), seed, RB.mat_rebar(), 0.12, nre=5)
            for k in range(int(bw / 0.13)):
                if rs.random() < 0.82:
                    raw_box(cx - bw / 2 + k * 0.13, YB + 1.02, 3.72, 0.018, 0.018, 0.9, MAT["rust2"], ry=rs.uniform(-0.05, 0.05))
            raw_box(cx, YB + 1.02, 4.62, bw, 0.05, 0.04, MAT["rust2"], ry=rs.uniform(-0.03, 0.03))
            if name == "LOKANTA":
                SX.banner("YARDIM", cx - 0.1, YB + 1.05, 4.62, 2.3, 1.02, 7)
        if rs.random() < 0.6:
            gm("exterior_aircon_unit", x0 + 0.7, YB + 0.32, 3.25, rot=0.0, ground=False)
        if glow:
            LIGHTS.append((m((x0 + x1) / 2), m(YB - 1.6), m(1.0), (1.0, 0.42, 0.12), glow, "fire"))
        LIGHT_soot(x0, x1, rs)

    def LIGHT_soot(x0, x1, rs):
        if rs.random() < 0.5:
            a = rs.uniform(x0, x1 - 1.5)
            vs = [g2b(m(a), m(YB + 0.034), m(2.4)), g2b(m(a + 2.0), m(YB + 0.034), m(2.4)), g2b(m(a + 2.4), m(YB + 0.034), m(4.6)), g2b(m(a - 0.4), m(YB + 0.034), m(4.6))]
            ruins.soot_quad(vs, MAT["soot"])

    shop(1.6, 5.4, "pl_ochre", "TEKEL BÜFE", "sg_red", "half", 3, "steel_frame_shelves_01", mark=True)
    shop(5.4, 8.8, "pl_grey", "ECZANE", "sg_green", "boards", 8, top=lambda u: 7.0 - np.clip(u - 6.6, 0, 9) * 1.25)
    # çökmüş bina: 8.8..13.4 arası
    shop(13.6, 17.2, "pl_blue", "LOKANTA", "sg_blue", "gone", 14, "steel_frame_shelves_01", top=lambda u: 4.6 + np.clip(u - 13.6, 0, 9) * 1.4)
    shop(17.2, 20.8, "pl_rose", "OTEL GAR", "sg_yel", "glass", 21, "sofa_02", mark=True)
    shop(20.8, 24.4, "pl_green", "KUAFÖR", "sg_white", "bent", 27, "steel_frame_shelves_01")
    shop(24.4, 28.2, "pl_grey", "ÇAY OCAĞI", "sg_red", "closed", 33)
    shop(28.2, 31.4, "pl_ochre", "", "sg_red", "boards", 37)
    MAT["pipe"] = painted("st_pipe", (0.17, 0.175, 0.17), 0.62, 0.6)
    for k, (xx, zt, zb, br) in enumerate(((5.4, 6.9, 0.35, True), (17.2, 7.1, 0.35, True), (20.8, 7.0, 3.6, False), (24.4, 7.1, 0.35, True), (28.2, 6.9, 0.35, False))):
        SX.drainpipe(xx, YB, zt, zb, MAT["pipe"], 60 + k, br)
    # duvar yazıları ve karantina işaretleri
    for (s_, x, z, sz, mt, a) in (("GAR >>>", 7.2, 3.35, 0.0, "pr", 0), ("SU YOK", 26.4, 1.0, 0.6, "pw", -0.04), ("KAPALI", 26.4, 1.75, 0.45, "pk", 0.03)):
        if sz:
            text(s_, x, YB + 0.07, z, sz, MAT[mt], "PermanentMarker-Regular.ttf", rot=a)

    # ------------------------------------------------------------------ çökmüş apartman: üst üste yığılmış döşemeler
    fs = []
    for (c, sx, sy, e, sd) in (((10.2, -11.4, 2.2), 3.8, 3.4, (0.5, 0.2, 0.15), 1), ((12.2, -11.3, 2.9), 3.2, 3.0, (0.42, -0.38, -0.2), 2), ((11.0, -12.4, 4.1), 4.4, 3.0, (0.3, 0.12, 0.1), 3),
                              ((9.7, -9.2, 0.95), 1.7, 1.3, (0.65, 0.3, 0.6), 4), ((12.4, -9.4, 1.0), 1.9, 1.4, (0.8, -0.2, -0.4), 5), ((11.1, -8.2, 0.45), 1.3, 0.9, (0.35, 0.25, 0.9), 6)):
        fs.append(broken_slab("floor_slab", c, sx, sy, 0.2, e, RB.mat_slab(), 300 + sd, RB.mat_rebar(), 0.35, nre=14))
    bpy.context.view_layer.update()
    pile(11.0, -11.6, 3.4, 2.7, 201, squash=(0.95, 0.8), rebar=14, big=1.08, cap=1450, mix=RB.MIX_HOUSE, solids=fs[:3])
    pile(10.7, -9.0, 2.3, 0.95, 202, squash=(1.05, 0.55), rebar=8, solids=fs[3:])
    pile(12.4, -7.9, 0.9, 0.35, 203, rebar=2)
    for (x, y, z, s_, a, b) in ((9.2, -10.2, 1.0, 2.6, 0.5, 0.3), (12.9, -10.1, 1.2, 2.4, -0.4, 0.5), (10.8, -9.7, 1.3, 2.2, 1.2, -0.3)):
        o = raw_box(0, 0, 0, 0.32, 0.32, s_, MAT["conc"], bev=0.03); put(o, x, y, z, a, a * 0.8, b)
    gm("sofa_02", 11.9, -8.9, 0.75, rot=0.5, tilt=(0.35, 0.3), ground=False)
    gm("old_bed_frame", 10.0, -10.0, 1.75, rot=-0.4, tilt=(0.5, -0.35), ground=False)
    gm("Television_01", 11.5, -7.55, 0.12, rot=2.6, tilt=(0.0, 0.5), ground=False)
    gm("wooden_ladder", 9.3, -9.0, 0.6, rot=0.9, tilt=(-0.9, 0.2), ground=False)

    # ================================================================== sokak enkazı
    wreck_tram(18.6, -6.75, 0.045, {"red": MAT["tram_red"], "cream": MAT["tram_cream"], "roof": MAT["tram_roof"], "brass": MAT["brass2"], "dark": MAT["steel2"], "wood": MAT["timber"], "glass": MAT["shard"], "paint": MAT["pw"], "wheel": MAT["wheel"], "black": MAT["black"]}, lean=0.1, z=-0.12)
    for k in range(5):
        obst(15.0 + k * 1.8, -6.7, 1.35)
    CK.wreck_car(5.3, -7.35, 0.2, CK.mat_burnt(), 11, burnt=True)
    CK.wreck_car(10.0, 8.35, math.pi + 0.25, CK.mat_burnt(), 12, burnt=True, hood="none", door="none")
    CK.wreck_car(22.4, 9.6, 0.12, CK.mat_paint("cp_y", (0.36, 0.25, 0.075), 0.55), 13, burnt=False, door="shut")
    CK.wreck_car(26.2, -6.2, 2.75, CK.mat_paint("cp_a", (0.10, 0.16, 0.21), 0.5), 15, burnt=False)
    for (x, y) in ((4.4, -7.4), (5.9, -7.2), (9.2, 8.2), (10.9, 8.5), (25.4, -6.0), (26.9, -6.4)):
        obst(x, y, 1.05)
    RB.hedgehog(2.9, -5.5, -0.15, 0.95, 1); RB.hedgehog(3.4, 5.5, -0.15, 0.95, 2); RB.hedgehog(13.8, 5.9, -0.1, 0.9, 3)
    for (x, y) in ((2.9, -5.5), (3.4, 5.5), (13.8, 5.9)):
        obst(x, y, 0.6)
    # beton bariyerler: güney kaldırımı boyunca, kimi devrik
    for (x, y, r_, t) in ((1.9, 8.6, 0.1, 0), (4.4, 9.0, -0.05, 0), (6.7, 9.3, 0.2, 0), (17.6, 8.7, 0.35, 1.45), (19.4, 9.3, -0.1, 0), (25.0, 9.0, 0.15, 0)):
        gm("concrete_road_barrier" if R.random() < 0.6 else "concrete_road_barrier_02", x, y, 0.0, rot=r_ + math.pi / 2 * 0, tilt=(0.0, 0.0) if not t else (t, 0.0), ground=False)
    razor_wire([(1.7, 8.55, 0.8), (4.3, 9.0, 0.82), (6.9, 9.35, 0.8)], 0.27, MAT["steel2"], 3)
    razor_wire([(17.8, 10.2, 0.27), (19.6, 10.7, 0.25), (21.0, 11.3, 0.27)], 0.28, MAT["steel2"], 4)
    # yıkık durak: devrik iskelet, bank
    for s in (0, 1):
        tube("stop", [(7.2 + s * 1.9, -6.75, 0.0), (7.25 + s * 1.9, -6.95, 1.2), (7.5 + s * 1.7, -7.6, 1.75 - s * 0.8)], 0.035, MAT["steel2"])
    put(corrugated("stoproof", 2.6, 1.2, MAT["tin"], 0.015, 0.09, 0.2, 0.12, 9, tear=0.1), 8.5, -7.7, 0.55, 0.12, 1.15, 0.28)
    gm("painted_wooden_bench", 7.9, -7.6, 0.0, rot=0.1, ground=False)
    # kaçışın izleri: bavullar, bebek arabası yerine sandalye, bidon, çöp, kepenk altındaki kasalar
    for (n, x, y, z, kw) in (("vintage_suitcase", 2.3, -7.6, 0, dict(part="^vintage_suitcase_01", tilt=(math.pi / 2, 0.0), rot=0.6)), ("vintage_suitcase", 14.2, -7.3, 0, dict(part="^vintage_suitcase_02", tilt=(math.pi / 2, 0.0), rot=2.0)),
                             ("wheelchair_01", 13.4, 7.2, 0, dict(rot=2.2, tilt=(0.0, 1.45), sink=0.05)), ("korean_public_payphone_01", 21.6, -8.9, 0.9, dict(rot=0.0)),
                             ("plastic_monobloc_chair_01", 15.3, -8.1, 0.0, dict(rot=0.7, tilt=(1.45, 0.0))), ("plastic_monobloc_chair_01", 14.5, -8.5, 0.0, dict(rot=2.4)),
                             ("metal_trash_can", 1.9, -8.6, 0, dict(tilt=(1.5, 0.0), rot=1.0)), ("cardboard_box_01", 3.3, -8.6, 0, dict(rot=0.4)), ("cardboard_box_01", 24.2, -8.5, 0, dict(rot=1.4)),
                             ("plastic_crate_01", 25.4, -8.7, 0, dict(rot=0.2)), ("shopping", 0, 0, 0, {}), ("fire_hydrant", 21.4, 7.0, 0, dict(rot=0.4, part="_aged$")), ("utility_box_01", 24.3, 7.4, 0, dict(rot=0.1)),
                             ("small_lpg_tank", 4.4, -8.75, 0, dict(rot=0.4, tilt=(1.5, 0.0))), ("water_manhole_cover", 7.0, 4.6, -0.14, dict(rot=0.3, tilt=(0.0, 0.14))), ("water_manhole_cover", 17.2, 4.4, -0.15, dict(rot=1.3))):
        if has_model(n):
            gm(n, x, y, z, ground=n == "water_manhole_cover", **kw)
    MAT["paper2"] = SX.mat_curtain("paper2", (0.50, 0.46, 0.37), 0.85)
    trs = random.Random(431)

    def trash(x, y, sc):
        """Aylardır duran çöp: sönmüş, yan yatmış, birbirine yaslanmış torbalar; biri yırtık, çevresine çöpü saçılmış."""
        n = trs.choice((1, 2, 2, 3))
        a0 = trs.uniform(0, 6.28)
        for i in range(n):
            q = sc * trs.uniform(0.78, 1.08) * (1.0 if i < 2 else 0.8)
            d, a = (0.0, 0.0) if i == 0 else (trs.uniform(0.40, 0.50) * sc, a0 + i * 2.2 + trs.uniform(-0.4, 0.4))
            lay = i > 0 or trs.random() < 0.6
            o = gm("trashbag", x + d * math.cos(a), y + d * math.sin(a), 0.135 * q if lay else 0.0, rot=trs.uniform(0, 6.28),
                   tilt=(trs.uniform(1.25, 1.8), trs.uniform(-0.35, 0.35)) if lay else (trs.uniform(-0.12, 0.12), trs.uniform(-0.12, 0.12)), sink=0.03)
            if o is None:
                continue
            u = o.scale[0] * q
            o.scale = (u * trs.uniform(1.05, 1.22), u * 0.62, u * trs.uniform(0.92, 1.08)) if lay else (u * 1.18, u * 1.12, u * trs.uniform(0.58, 0.72))
            siperkit.dusty_objs([o], dust=0.70, sat=0.4, val=1.9, dcol=(0.150, 0.128, 0.100), scale=5.0)
        for _ in range(4 + 3 * n):
            a, d = trs.uniform(0, 6.28), 0.28 + abs(trs.gauss(0, 0.34))
            px, py = x + d * math.cos(a) * 1.2, y + d * math.sin(a)
            if trs.random() < 0.6:
                put(SX.scrap_paper(trs, MAT["paper2"], ground_coll), px, py, 0.022, trs.uniform(0, 6))
            else:
                c = trs.uniform(0.035, 0.08)
                K.chunk(px, py, 0.012, c, c * trs.uniform(0.5, 1.4), c * 0.4, trs.choice((MAT["plank"], MAT["chunk2"], MAT["cloth"])), trs)

    for k in range(26):
        x, y = R.uniform(2, 28), R.choice((R.uniform(-8.9, -6.4), R.uniform(6.3, 8.9), R.uniform(9.2, 13.5)))
        n = R.choice(("old_tyre", "trashbag", "trashbag", "rusted_wheel_rim_01", "dry_branches_medium_01", "bark_debris_01", "cardboard_box_01", "metal_jerrycan"))
        if n == "old_tyre":
            gm(n, x, y, 0, tilt=(math.pi / 2, 0.0), sink=0.02)
        elif n == "dry_branches_medium_01":
            gm(n, x, y, 0, part="_" + R.choice("abc") + "$", scale=R.uniform(0.9, 1.5))
        elif n == "bark_debris_01":
            gm(n, x, y, 0, part="_" + R.choice("abcd") + "$", scale=1.4)
        elif n in ("rusted_wheel_rim_01", "metal_jerrycan"):
            gm(n, x, y, 0, tilt=(math.pi / 2, 0.0))
        elif n == "trashbag":
            K.R.uniform(0, 2 * math.pi)                 # rastgele dizinin sırası bozulmasın
            trash(x, y, R.uniform(0.8, 1.15))
        else:
            gm(n, x, y, 0, scale=R.uniform(0.8, 1.15), sink=0.03)
    # sarılı cesetler: güney kaldırımında sıra
    for k in range(4):
        shroud(3.6 + k * 0.66 + (0.0, 0.05, -0.04, 0.12)[k], 7.35 + (0.0, 0.10, -0.03, 0.16)[k], 1.5 + (0.03, -0.09, 0.06, 0.24)[k], MAT["cloth"], 70 + k, (1.72, 1.6, 1.78, 1.5)[k])
    # kâğıt, gazete, el ilanı, boş kovan, tuğla kırığı
    prs = random.Random(77); MAT["paper2"] = SX.mat_curtain("paper2", (0.50, 0.46, 0.37), 0.85)
    for k in range(150):
        x, y = R.uniform(-5, 29), R.uniform(-9, 12)
        if k % 3:
            continue
        z = -0.13 if RX0 < x and RY0 < y < RY1 else 0.015
        if R.random() < 0.35:
            R.uniform(0, 1); R.uniform(0, 1)                    # rastgele dizinin sırası bozulmasın
            o = SX.scrap_paper(prs, MAT["paper2"], ground_coll)
            put(o, x, y, z + 0.01, R.uniform(0, 6))
    for k in range(420):
        x = R.uniform(-5, 29)
        y = R.choice((R.uniform(-9.2, -5.8), R.uniform(5.6, 13.0), R.uniform(-6, 6)))
        z = -0.13 if RX0 < x and RY0 < y < RY1 else 0.01
        s = R.choice((0.04, 0.06, 0.08, 0.11, 0.17))
        K.chunk(x, y, z, s, s * R.uniform(0.5, 1), s * 0.5, R.choice(K.chunk_mats), R)
    for (cx, cy, r, d) in CR:                       # krater çevresine saçılan asfalt parçaları
        for k in range(26):
            a, q = R.uniform(0, 6.28), r * R.uniform(0.95, 1.9)
            s = R.uniform(0.07, 0.26)
            K.chunk(cx + math.cos(a) * q, cy + math.sin(a) * q, -0.11, s, s * R.uniform(0.6, 1), s * 0.4, MAT["asphalt"], R)
    # güney boş arsa: yıkık bahçe duvarı, moloz, kuru ağaç, tel örgü
    [R.uniform(0, 1) for _ in range(42)]        # rastgele dizinin sırası bozulmasın: sonraki döküntüler yerinde kalır
    RB.garden_wall(1.0, 13.0, 11.4, lambda u: 0.72 + 0.42 * np.sin(u * 0.9) + 0.1 * np.sin(u * 2.3), 55, (0.86, 0.83, 0.72), 0.44)
    RB.garden_wall(17.5, 30.0, 12.4, lambda u: 0.66 + 0.40 * np.sin(u * 0.7 + 1) + 0.1 * np.sin(u * 1.9), 56, (0.74, 0.80, 0.72), 0.5)
    slabs = [broken_slab("slab_s", c, sx, sy, 0.16, e, RB.mat_slab(), 330 + sd, RB.mat_rebar(), 0.3, nre=9) for (c, sx, sy, e, sd) in (
        ((14.0, 12.2, 0.52), 2.1, 1.5, (0.42, 0.24, 0.4), 11), ((16.6, 11.7, 0.42), 1.7, 1.3, (0.28, -0.34, -0.5), 12), ((-3.6, 10.5, 0.45), 1.8, 1.3, (0.36, -0.26, 0.3), 13), ((2.3, 12.4, 0.46), 1.8, 1.2, (0.40, 0.25, 0.8), 14))]
    bpy.context.view_layer.update()
    pile(15.2, 11.9, 2.4, 0.9, 211, squash=(1.2, 0.75), rebar=7, solids=slabs[:2])
    pile(3.2, 12.6, 2.1, 0.75, 212, squash=(1.3, 0.72), rebar=6, solids=slabs[3:])
    pile(-4.6, 10.6, 1.8, 0.72, 213, squash=(1.2, 0.8), rebar=5, solids=slabs[2:3])
    pile(27.0, 11.2, 2.0, 0.75, 214, squash=(1.2, 0.7), rebar=5)
    gm("dead_tree_trunk", 20.4, 12.0, 0.0, rot=0.3, ground=False)
    gm("dead_tree_trunk_02", 7.6, 12.6, 0.0, rot=1.2, ground=False)

    # tek ayakta sokak lambası (kaldırım, kuzey) ve devrik olanı. Şehirde elektrik yok: oyunda parlamaz, çevresindeki ışık uzak yangının
    MAT["lampiron"] = painted("st_lampiron", (0.030, 0.042, 0.036), 0.42, 0.62)
    for (lx, ly, lz) in SX.street_lantern(8.9, -6.55, MAT["lampiron"], MAT["lamp_glow"], MAT["shard"]):
        LIGHTS.append((m(lx), m(ly), m(lz) - m(0.02), (1.0, 0.66, 0.34), 480, "lamp"))
    obst(8.9, -6.55, 0.35)
    gm("street_lamp_02", 15.6, 7.9, 0.1, rot=1.2, tilt=(1.45, 0.0), ground=False)

    # kuru ot: yalnız çatlak ve duvar diplerinde, seyrek
    def dead_tuft(x, y, z=0.0, big=1.0):
        k = R.random()
        if k < 0.5:
            gm("grass_medium_02", x, y, z, part="^grass_medium_02_%s" % R.choice("abcde"), scale=R.uniform(0.8, 1.5) * big)
        elif k < 0.8:
            gm("shrub_03", x, y, z, part="^shrub_03_%s" % R.choice("abcd"), scale=R.uniform(0.8, 1.6) * big)
        else:
            K.tuft(x, y, z, big * 0.8)
    for (x0_, x1_, y_, n) in ((RX0, 30, RY0 - 0.2, 34), (RX0, 30, RY1 + 0.2, 34), (1.6, 30, YB + 0.25, 36), (1, 13, 11.55, 22), (17, 30, 12.6, 22)):
        for k in range(n):
            dead_tuft(R.uniform(x0_, x1_), y_ + R.uniform(-0.12, 0.12))
    for k in range(120):
        dead_tuft(R.uniform(-15, 30), R.uniform(9.4, 14.5), 0.0, 1.3)

    # ================================================================== gar: teras, istinat duvarı, dar merdiven
    station(G, K, MAT, BAGS, R, fire, obst, dead_tuft)
    # taranmış eşya fabrikadan çıkmış gibi durmasın: solgun, tozlu, köşeleri kirli
    own = {id(q) for q in MAT.values()}
    for o in bpy.data.objects:
        for sl in o.material_slots:
            q = sl.material
            if q is not None and not q.name.startswith(("st_", "sk_", "pbr_")) and id(q) not in own:
                own_dirt = q.name.startswith(("cp_", "car_", "cur", "banner"))        # kiri kendi malzemesinde olanlar az tozlanır
                siperkit.dusty(q, dust=0.28 if own_dirt else 0.5, sat=0.85 if own_dirt else 0.58, val=0.88 if own_dirt else 0.72)
    siperkit.dusty(MAT["brick"], dust=0.5, sat=0.7, val=0.8)


def flood_head(MAT, gm, x, y, z, yaw=0.0):
    """Direk tepesinde çift başlıklı gerçek ışıldak (düşmana, +x'e bakar)."""
    c, s = math.cos(yaw), math.sin(yaw)
    gm("flood_lights", x, y, z, rot=-math.pi / 2 + yaw - ROT, ground=False, scale=1.35, part="^flood_lights_floor_double_a")      # -ROT: kitaplık sahneyle birlikte bir kez daha döner
    for q in (-0.27, 0.27):
        o = cyl_obj("flood_glow", 0, 0, 0, 0.095, 0.006, MAT["flood"], "x")
        o.location = (x + c * 0.172 - s * q, -(y + s * 0.172 + c * q), z + 0.275); o.rotation_euler = (0, math.pi / 2 + 0.10, -yaw)


def flood_mast(MAT, gm, x, y, z0, h, yaw=0.0):
    """Işıldak direği: çelik boru, çapraz ayaklar, sarkan kablo."""
    tube("fmast", [(x, y, z0), (x, y, z0 + h)], 0.03, MAT["steel2"])
    for a in (0.5, 2.6, 4.7):
        tube("fleg", [(x + 0.42 * math.cos(a), y + 0.42 * math.sin(a), z0), (x, y, z0 + 0.75)], 0.014, MAT["steel2"], bez=False)
    tube("fcable", [(x, y, z0 + h), (x - 0.06, y + 0.05, z0 + h * 0.6), (x - 0.03, y + 0.04, z0 + 0.2), (x - 0.5, y + 0.3, z0 + 0.02)], 0.009, MAT["cable"])
    flood_head(MAT, gm, x, y, z0 + h, yaw)


def low_cover(x, y, z, BAGS, seed):
    """Diz çökülen siper: üstü 0.80 m, adamın 0.45 m önünde; yanlarda alçalan dönüşler."""
    sandbag_wall(x + 0.625, y, z, 1.56, 5, math.pi / 2, BAGS, seed)
    for s in (-1, 1):
        sandbag_wall(x + 0.3, y + s * 0.86, z, 0.6, 3, s * 0.5, BAGS, seed + 200 * s)


def station(G, K, MAT, BAGS, R, fire, obst, tuft):
    global STAGE
    m, OBST, LIGHTS, FXP = G["m"], G["OBST"], G["LIGHTS"], G["FXP"]
    S = 1.0 / m(1.0)
    gm, pile = K.gm, RB.heap_fn(K)
    STAGE = G["STAGE"]
    XT, XS, ZT, XF = G["XT"] * S, G["XS"] * S, G["ZT"] * S, G["XF"] * S
    SY0, SY1 = G["STAIR"][0] * S, G["STAIR"][1] * S
    YS, YN = 8.0, -8.9        # terasın ön (güney) ve arka (kuzey) kenarı
    ST = G["STAGE"]           # gar onarımı: 0 yıkık, 1 temizlenmiş ve tahkimli, 2 örülmüş, 3 kale
    # teras döşemesi: hafif çökmüş, kırık karo
    field("terrace", -18.0, XT, YN, YS, 0.06, lambda X, Y: ZT + (fbm(X, Y, 0.5, 4, 131) - 0.5) * 0.04 + plates(X, Y, 260, 35, 0.014, -18, XT, YN, YS, np.clip((fbm(X, Y, 0.3, 3, 61) - 0.46) * 8, 0, 1) * (1.0, 0.8, 0.3, 0.1)[ST]), MAT["walk" if ST < 2 else "walk_clean"])
    # istinat duvarları: güney yüzü (izleyiciye bakar), doğu yüzü
    hol = [(-13.0, 1.2, 0.5), (-9.4, 0.9, 0.42), (-6.4, 1.6, 0.4)] if ST < 2 else []
    ruined_wall("ret_s", -18.0, XT, -0.2, ZT + 0.02, wall_x(YS), MAT["ashlar_core"], MAT["ashlar"], hol, (), 141, 0.4, None, peel=0.3, cell=(0.16, 0.12))
    ruined_wall("ret_e", YN, YS, -0.2, ZT + 0.02, wall_y(XT), MAT["ashlar_core"], MAT["ashlar"], [(-6.5, 1.2, 0.5), (5.4, 0.8, 0.5)] if ST < 2 else [], (), 142, 0.4, None, peel=0.3, cell=(0.16, 0.12))
    raw_box((-18 + XT) / 2, YS - 0.12, ZT - 0.02, -(-18 - XT) + 0.1, 0.42, 0.1, MAT["curb"], bev=0.03, coll=ground_coll)
    # dar servis merdiveni: 1.4 m, demir korkuluk, kum torbasıyla daraltılmış ağız
    n = 11
    yc, w = (SY0 + SY1) / 2, SY1 - SY0
    for i in range(n):
        x0 = XT + (XS - XT) * i / n; x1 = XT + (XS - XT) * (i + 1) / n
        z = ZT * (n - i) / (n + 0.0)
        raw_box((x0 + x1) / 2 - 0.02, yc + R.uniform(-0.01, 0.01), -0.05, x1 - x0 + 0.05, w, z - ZT / n + 0.06, MAT["ashlar"], bev=0.022, coll=ground_coll)
    slope = lambda u: ZT * (1 - (u - XT) / (XS - XT))
    # izleyiciye bakan yanak: istinat duvarıyla aynı kesme taş örgü, üstünde eğimli kapak taşı
    ruined_wall("stair_side", XT, XS + 0.05, -0.2, ZT + 0.1, wall_x(yc + w / 2 + 0.23), MAT["ashlar_core"], MAT["ashlar"], [], (), 143, 0.1, lambda u: slope(u) + 0.02)
    for s in (-1, 1):
        y = yc + s * (w / 2 + 0.1)
        v = [(XT, y - 0.1, -0.1), (XS, y - 0.1, -0.1), (XT, y - 0.1, ZT + 0.12), (XS, y - 0.1, 0.18), (XT, y + 0.1, -0.1), (XS, y + 0.1, -0.1), (XT, y + 0.1, ZT + 0.12), (XS, y + 0.1, 0.18)]
        o = raw_mesh("stringer", v, [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], MAT["ashlar_core"], ground_coll)
        md = o.modifiers.new("b", "BEVEL"); md.width = 0.025
        for k in range(4):      # kapak taşları
            xa, xb = XT + (XS - XT) * (k + 0.012) / 4, XT + (XS - XT) * (k + 0.988) / 4
            xc = (xa + xb) / 2
            yo, wd = (y + 0.05, 0.36) if s > 0 else (y, 0.24)
            raw_box(xc, yo + R.uniform(-0.008, 0.008), slope(xc) + 0.05, math.hypot(xb - xa, slope(xa) - slope(xb)), wd, 0.11, MAT["ashlar"], ry=math.atan2(ZT, XS - XT) + R.uniform(-0.01, 0.01), bev=0.022, coll=ground_coll)
        if s < 0:
            tube("handrail", [(XT + 0.1, y, ZT + 1.0), (XS - 0.6, y, 1.25), (XS - 0.1, y + 0.1, 0.95)], 0.022, MAT["rust2"], bez=False)
            for k in range(5):
                t = k / 4.4
                xx = XT + 0.1 + (XS - XT - 0.3) * t
                raw_box(xx, y, ZT * (1 - t) + 0.05, 0.025, 0.025, 0.93, MAT["rust2"], ry=R.uniform(-0.03, 0.03))
    OBST.append({"kind": "wall", "a": [m(XT), m(SY0)], "b": [m(XT), m(YN)]})
    OBST.append({"kind": "wall", "a": [m(XT), m(SY1)], "b": [m(XT), m(YS)]})
    # korkuluk duvarı: parça parça; açık yerler sac ve torbayla kapalı
    def parapet(y0, y1, seed, hf):
        ruined_wall("parapet", y0, y1, ZT, ZT + 0.9, wall_y(XT + 0.02), MAT["ashlar_core"], MAT["ashlar"], [], (), seed, 0.3, hf, peel=0.25, cell=(0.12, 0.09))
    if ST < 2:
        parapet(YN, -1.15, 151, lambda u: ZT + 0.62 + 0.25 * np.sin(u * 1.7))
        parapet(SY1 + 0.15, YS - 0.1, 152, lambda u: ZT + 0.6 + 0.25 * np.sin(u * 1.4 + 1))
    else:
        parapet(YN, -1.15, 151, None)
        parapet(SY1 + 0.15, YS - 0.1, 152, None)
    hx, hy = G["HERO"][0] * S, G["HERO"][1] * S
    low_cover(hx, hy, ZT, BAGS, 11)
    for i, ps in enumerate(G["POSTS"]):
        x, y, z = [q * S for q in ps["p"]]
        if ps["kind"] == "terrace":
            raw_box(XT - 0.14, y, ZT, 0.3, 1.9, 0.75, MAT["ashlar"], bev=0.03)      # korkuluğun sağlam kalan parçası
            sandbag_wall(XT - 0.155, y, ZT + 0.74, 1.95, 3, math.pi / 2, BAGS, 20 + i)
            sandbag_wall(XT - 0.6, y - 1.0, ZT, 0.6, 4, 0.0, BAGS, 40 + i)
        else:
            low_cover(x, y, 0.0, BAGS, 80 + i)
        gm("ammo_box", x - 0.55, y + 0.5, z, rot=R.uniform(0, 6))
    # ------------------------------------------------------------------ makineli tüfek kulesi ve yuvalar, bomba atar çukurları
    for i, ns in enumerate(G["NESTS"]):
        x, y, z = [q * S for q in ns["p"]]
        if ns.get("tower"):
            mg_tower(x, y, z, MAT, BAGS, R, gm)
            obst(x, y, 1.25)
        elif ns["kind"] == "mg":
            raw_box(x, y, z, 2.1, 2.1, 0.05, MAT["timber"])
            sandbag_ring(x, y, z + 0.04, 1.02, -140, 140, 3, BAGS, 100 + i)
            gm("ammo_box", x - 1.0, y - 0.9, z, rot=0.5); gm("wooden_military_crate", x - 1.5, y - 0.3, z, rot=1.5, ground=False)
        else:
            cylinder("agl_pit", m(x), m(y), 0.6, m(0.78), 0.3, MAT["lot"], 28)
            sandbag_ring(x, y, 0.0, 0.98, -160, 160, 3, BAGS, 120 + i)
            gm("old_military_crate", x - 0.5, y - 1.45, 0, rot=0.2, ground=False, part="_a$")
            gm("ammo_box", x + 0.35, y - 1.4, 0, rot=0.9)
            obst(x, y, 1.05)

    # ------------------------------------------------------------------ burç: pencerede nişancı yuvası
    WX, WY, WR = G["TURRET"]
    a0, a1 = math.radians(G["WIN_ANG"] - G["WIN_HALF"]), math.radians(G["WIN_ANG"] + G["WIN_HALF"])
    zs = G["SILL"] * S
    ztop = ZT + 5.6

    def tw(r0):
        return lambda u, v, w: (WX + (r0 - w) * np.cos(u / WR), WY + (r0 - w) * np.sin(u / WR), v)
    op = [(a0 * WR, a1 * WR, zs, zs + 1.45)]
    holes = [] if ST >= 2 else [(math.radians(80) * WR, ZT + 5.0, 0.55), (math.radians(62) * WR, ZT + 0.9, 0.3), (math.radians(10) * WR, ZT + 4.6, 0.4), (math.radians(95) * WR, ZT + 1.6, 0.35)]
    holes += [(math.radians(R.uniform(0, 110)) * WR, ZT + R.uniform(0.3, 5.5), R.uniform(0.04, 0.1)) for _ in range((40, 40, 22, 10)[ST])]
    ruined_wall("turret", math.radians(-110) * WR, math.radians(215) * WR, ZT - 0.05, ztop, tw(WR), MAT["ashlar_core"], MAT["ashlar"], holes, op, 161, G["WALL_T"],
                lambda u: ZT + 5.3 + 1.0 * np.sin(u * 0.9 + 0.6), peel=(0.22, 0.22, 0.16, 0.08)[ST], cell=(0.12, 0.1))
    for zc, h, ex in ((ZT + 1.55, 0.14, 0.1), (zs + 1.95, 0.2, 0.14)):       # taş silmeler
        cells("band", math.radians(-60) * WR, math.radians(150) * WR, zc, zc + h, 0.1, h / 2, lambda U, V: fbm(U, V, 1.1, 3, 9) > (0.33 if ST < 2 else 0.0), 0.12, tw(WR + ex), MAT["ashlar"], None, 0.2, 4, 0.01)
    # pencere: taş söve, denizlik, kırık kasa, sarkan kepenk; içeride döşeme, arka duvar karanlığı ve kandil
    ac = (a0 + a1) / 2
    ca, sa = math.cos(ac), math.sin(ac)
    ww = 2 * WR * math.sin((a1 - a0) / 2)
    px, py = WX + WR * ca, WY + WR * sa
    rz = ac + math.pi / 2          # pencere düzleminin teğet yönü (Godot açısı)

    def at(t, r):                  # t: teğet boyunca, r: dışarı
        return px - sa * t + ca * r, py + ca * t + sa * r
    x, y = at(0, 0.03); raw_box(x, y, zs - 0.12, ww + 0.36, 0.42, 0.13, MAT["ashlar"], rz=rz, bev=0.02)
    for s in (-1, 1):
        x, y = at(s * (ww / 2 + 0.06), -0.02); raw_box(x, y, zs, 0.16, 0.3, 1.45, MAT["ashlar"], rz=rz, bev=0.02)
    x, y = at(0, 0.0); raw_box(x, y, zs + 1.42, ww + 0.4, 0.36, 0.26, MAT["ashlar"], rz=rz, bev=0.02)
    x, y = at(-ww / 2 + 0.04, -0.12); raw_box(x, y, zs, 0.06, 0.07, 1.4, MAT["timber"], rz=rz)
    x, y = at(ww / 2 - 0.04, -0.12); raw_box(x, y, zs, 0.06, 0.07, 1.4, MAT["timber"], rz=rz)
    x, y = at(0, -0.12); raw_box(x, y, zs + 1.34, ww, 0.07, 0.06, MAT["timber"], rz=rz)
    x, y = at(ww / 2 + 0.34, 0.12); o = raw_box(x, y, zs + 0.15, 0.56, 0.05, 1.3, MAT["timber"], rz=rz - 0.35, ry=0.13)     # sarkan kepenk
    # denizlikte iki kum torbası: tüfeğin yatağı
    rsb = random.Random(4)
    for t in (-ww / 2 + 0.2,):
        x, y = at(t, 0.05); sandbag(x, y, zs + 0.01, rz + rsb.uniform(-0.1, 0.1), BAGS, rsb)
    x, y = at(0.1, -0.02)
    cylinder("turret_floor", m(WX), m(WY), m(zs - 1.0), m(WR - 0.3), m(0.12), MAT["timber"], 32)
    cylinder("turret_ceil", m(WX), m(WY), m(zs + 2.0), m(WR - 0.2), m(0.15), MAT["conc"], 32)
    x, y = WX - 0.75 * ca - 0.5, WY - 0.75 * sa
    LIGHTS.append((m(WX - 0.4), m(WY - 0.35), m(zs + 1.15), (1.0, 0.6, 0.28), 95, "lamp"))
    cyl_obj("lantern", WX - 0.9, WY - 0.2, zs + 1.05, 0.05, 0.14, MAT["bulb"])
    FXP.append({"kind": "window", "p": [m(px), m(py), m(zs + 0.7)], "s": 1.0})
    # burç dibinde ve terasta molozlar
    if ST == 0:
        pile(WX + 1.6, WY - 2.6, 1.3, 0.75, 221, n=60, z=ZT, planks=3, rebar=3)
        pile(WX + 2.3, WY + 1.7, 0.6, 0.18, 222, n=22, z=ZT, planks=1, rebar=1)
    elif ST == 1:
        pile(WX + 1.4, WY - 3.2, 0.8, 0.4, 221, n=30, z=ZT, planks=1, rebar=1)

    # ------------------------------------------------------------------ kuzey kanadı: kemerli pencereli taş cephe (avlunun arkası)
    NW = -8.9
    ops = [(-15.6, -14.5, 3.0, 5.4), (-12.9, -11.8, 3.0, 5.4), (-7.6, -6.5, 3.0, 5.4), (-5.0, -3.9, 1.0, 3.6), (-2.6, -1.5, 1.0, 3.6), (-0.4, 0.7, 0.0, 2.5)]
    ruined_wall("wing", -18.0, 1.6, 0.0, 7.2, wall_x(NW), MAT["ashlar_core"], MAT["ashlar"], ([(-6.4, 4.4, 0.8), (0.2, 4.0, 0.9), (-3.2, 5.2, 0.5)] if ST < 2 else [(0.2, 4.4, 0.6)]) + [(R.uniform(-8, 1.4), R.uniform(0.5, 6), R.uniform(0.05, 0.12)) for _ in range(40)],
                ops, 171, 0.45, lambda u: 6.6 - np.clip(u + 0.8, 0, 5) * 1.5, peel=0.25, cell=(0.14, 0.1))
    raw_box(-8.0, NW - 1.6, 0, 20.4, 0.2, 7.5, MAT["interior"])
    for (a, b, c, d) in ops:
        raw_box((a + b) / 2, NW + 0.05, c - 0.13, b - a + 0.4, 0.4, 0.13, MAT["ashlar"], bev=0.02)
        raw_box((a + b) / 2, NW + 0.04, d, b - a + 0.5, 0.32, 0.26, MAT["ashlar"], bev=0.02)
        for xx in (a - 0.08, b + 0.08):
            raw_box(xx, NW + 0.04, c, 0.18, 0.26, d - c, MAT["ashlar"], bev=0.02)
        if c > 0:
            for k in range(5 if ST < 2 else 0):
                raw_box((a + b) / 2, NW + 0.1, c + 0.15 + k * 0.5, b - a + 0.35, 0.04, 0.2, MAT["timber"], ry=R.uniform(-0.15, 0.15))
    # sokağa bakan kapı siperin dışında kalır: savunanlar ardını eşyayla doldurup önünü tahta, sonra sac ve torbayla kapatmıştır
    da, db, _, dh = ops[-1]
    dc, rd = (da + db) / 2, random.Random(77)
    if ST < 2:
        o = raw_box(0, 0, 0, 0.98, 0.05, 2.2, MAT["timber"], bev=0.01); put(o, dc - 0.05, NW - 0.34, 0.0, 0.05, 0.07, 0.03)      # yerinden sökülmüş kapı kanadı
        tn = corrugated("door_tin", db - da + 0.02, 1.25, MAT["tin"], 0.014, 0.09, dent=0.12, seed=77, tear=0.10)
        put(tn, dc + 0.03, NW - 0.16, 0.0, 0.02, 0.0, 0.03)
        zz = 0.24
        while zz < dh - 0.2:
            bh = rd.uniform(0.15, 0.23)
            o = raw_box(0, 0, 0, db - da + rd.uniform(0.22, 0.5), 0.035, bh, MAT["timber"], bev=0.008)
            put(o, dc + rd.uniform(-0.07, 0.07), NW + 0.14 + rd.uniform(0, 0.03), zz, rd.uniform(-0.02, 0.02), 0.0, rd.choice((-1, 1)) * rd.uniform(0.01, 0.10))
            zz += bh + rd.uniform(0.02, 0.24 if ST == 0 else 0.07)
        for s_ in (-1, 1):                     # çapraz destek
            o = raw_box(0, 0, 0, 0.13, 0.05, 2.35, MAT["timber"], bev=0.008); put(o, dc + s_ * 0.44, NW + 0.19, 0.04, 0.0, 0.0, -s_ * (0.40 if s_ > 0 else 0.06))
        sandbag_wall(dc, NW + 0.46, 0.0, 1.25, 2 + ST, 0.0, BAGS, 310)
    else:
        raw_box(dc, NW - 0.02, 0.0, db - da, 0.08, dh, MAT["steelplate"], bev=0.012)
        for zz in (0.25, 1.15, 2.05):
            raw_box(dc, NW + 0.045, zz, db - da - 0.04, 0.05, 0.1, MAT["rust2"], bev=0.01)
        for xx in (-0.38, 0.38):
            raw_box(dc + xx, NW + 0.045, 0.02, 0.07, 0.04, dh - 0.05, MAT["rust2"], bev=0.01)
        sandbag_wall(dc, NW + 0.46, 0.0, 1.35, 3, 0.0, BAGS, 310)
    text("HAYDARPAŞA", -3.3, NW + 0.05, 4.35, 0.62, MAT["pk"], squeeze=0.95)
    if ST >= 2:
        for (a, b, c, d) in ops:
            if c <= 0:
                continue
            if ST == 2 or b < -7.0:        # tuğlayla örülmüş ya da sac kapaklı
                raw_box((a + b) / 2, NW - 0.08, c, b - a, 0.12, d - c, MAT["steelplate"], bev=0.01)
                for zz in (0.3, 1.2, 2.1):
                    raw_box((a + b) / 2, NW, c + zz, b - a - 0.05, 0.05, 0.09, MAT["rust2"])
            else:                          # içeride hayat var: sıcak ışıklı, demir parmaklıklı pencere
                raw_box((a + b) / 2, NW - 0.2, c, b - a, 0.03, d - c, MAT["win_warm"])
                for k in range(6):
                    raw_box(a + (b - a) * (k + 0.5) / 6, NW + 0.02, c, 0.025, 0.025, d - c, MAT["rust2"])
                raw_box((a + b) / 2, NW - 0.1, c + 1.25, b - a, 0.06, 0.05, MAT["timber"])
                LIGHTS.append((m((a + b) / 2), m(NW + 0.6), m(c + 1.2), (1.0, 0.66, 0.34), 130, "lamp"))
    text("SON DURAK", -4.6, NW + 0.05, 0.35, 0.5, MAT["pr"], "PermanentMarker-Regular.ttf", rot=0.04)

    # ------------------------------------------------------------------ çökmüş gar salonu: cephe kütüğü, kolon artıkları, çelik makas
    dy0, dy1 = G["DOOR"][1] * S - 0.75, G["DOOR"][1] * S + 0.75
    prof = (lambda u: ZT + 1.15 + 0.35 * np.sin(u * 1.9) - np.clip(u - 2.0, 0, 9) * 0.1, lambda u: ZT + 1.35 + 0.2 * np.sin(u * 1.9),
            lambda u: ZT + 2.05 + 0.08 * np.sin(u * 2.3), None)[ST]
    zf = ZT + (1.9, 1.9, 2.4, 2.7)[ST]
    ruined_wall("facade", -1.6, YS - 0.2, ZT, zf, wall_y(XF), MAT["ashlar_core" if ST < 2 else "newbrick"], MAT["ashlar"], [], [(dy0, dy1, ZT, ZT + 2.3)], 181, 0.5, prof, peel=(0.25, 0.25, 0.5, 0.18)[ST], cell=(0.12, 0.08))
    if ST == 0:
        hs_ = []
        for (c, sx, sy, e, sd) in (((-11.0, 5.0, ZT + 1.4), 3.0, 2.2, (0.45, 0.35, 0.3), 21), ((-12.4, 2.0, ZT + 1.7), 3.0, 2.6, (0.25, -0.3, 0.5), 22)):
            hs_.append(broken_slab("hall_slab", c, sx, sy, 0.22, e, RB.mat_slab(), 350 + sd, RB.mat_rebar(), 0.35))
        bpy.context.view_layer.update()
        pile(-11.6, 3.4, 2.6, 1.5, 231, z=ZT, squash=(0.8, 1.3), rebar=10, big=1.2, solids=hs_)
        pile(-10.6, 7.0, 1.3, 0.6, 232, z=ZT, rebar=4)
        pile(-9.9, 2.6, 0.9, 0.5, 233, z=ZT, rebar=3)
        for k in range(3):
            a = [(-13.0 + k * 0.3, 0.8 + k * 2.4, ZT + 3.2), (-9.6, 2.0 + k * 2.2, ZT + 0.35)]
            # kafes kiriş: üst ve alt başlık, aralarında zikzak çapraz; çöküşte bel vermiş
            B = lambda t, dz: tuple(a[0][i] + (a[1][i] - a[0][i]) * t + (dz - 0.22 * math.sin(math.pi * t) * (0.6 + 0.4 * k) if i == 2 else (0.10 * math.sin(5 * t + k) if i == 1 else 0)) for i in range(3))
            for dz in (0.0, 0.34):
                tube("truss", [B(t, dz) for t in np.linspace(0, 1, 9)], 0.030, RB.mat_iron())
            for j in range(9):
                tube("web", [B(j / 9, 0.0), B((j + 0.5) / 9, 0.34)], 0.012, RB.mat_iron(), bez=False); tube("web", [B((j + 0.5) / 9, 0.34), B((j + 1) / 9, 0.0)], 0.012, RB.mat_iron(), bez=False)
    else:
        # salon temizlendi: çelik ayaklar üstünde oluklu sac örtü, altında ikmal
        for y in (1.6, 4.4, 7.4):
            raw_box(-9.5, y, ZT, 0.12, 0.12, zf - ZT + 0.35, MAT["rust2"])
            raw_box(-11.4, y, zf + 0.4, 4.4, 0.08, 0.14, MAT["rust2"], ry=0.06)
        for k in range(6):
            o = corrugated("hallroof", 1.15, 4.3, MAT["tin"], 0.016, 0.09, 0.0, 0.03, 40 + k, tear=0.05 if ST == 1 else 0.0)
            put(o, -9.35, 1.4 + k * 1.1, zf + 0.42 + R.uniform(0, 0.02), math.pi / 2, math.pi / 2 - 0.06, 0.0)
        for k in range(3):
            gm("cement_bag", -9.9 + R.uniform(-0.05, 0.05), 2.4 + R.uniform(-0.05, 0.05), ZT + 0.12 * k, rot=1.5 + R.uniform(-0.1, 0.1), ground=False)
    repairs(G, K, MAT, BAGS, R, ST, gm, pile, fire)
    # terasta ikmal ve ışık
    for (n_, x, y, kw) in (("wooden_military_crate", -8.3, 5.2, dict(rot=1.5)), ("old_military_crate", -8.2, 4.4, dict(rot=1.6, part="_a$")), ("portable_generator", -8.35, -4.6 + 6.9, dict(rot=1.5)),
                           ("metal_jerrycan_green", -7.7, 2.9, dict(rot=0.5)), ("ammo_box", -7.5, 0.9, dict(rot=0.3)), ("ammo_box", -7.2, 1.2, dict(rot=1.1)), ("medical_box", -7.6, -1.0, dict(rot=0.4)),
                           ("flood_lights", -7.0, -6.6, dict(rot=0.0, part="^flood_lights_standing_double_a"))):
        gm(n_, x, y, ZT, ground=False, **kw)

    flood_mast(MAT, gm, -6.95, 5.6, ZT, 2.72, 0.15)          # terasın ışıldağı: oyundaki ışık huzmesi buradan çıkar

    # ------------------------------------------------------------------ avlu kampı: ateş, branda, sedye, sandıklar, tahta yol
    # siperdeki tek ateş: ağzı açık, delikli, yanmış varil; alev ağzı ancak bir karış aşar
    fz = SK.burn_drum(-2.75, -0.35, SK.drum_mats())
    FXP.append({"kind": "fire", "p": [m(-2.75), m(-0.35), m(fz)], "s": 0.42, "drum": True})
    LIGHTS.append((m(-2.75), m(-0.35), m(1.22), (1.0, 0.47, 0.15), 420, "fire"))
    obst(-2.75, -0.35, 0.38)
    # güney köşesi alçak durur: yüksek branda ya da çatı arkasındaki bomba atar çukurunu izleyiciden gizler
    for (n_, x, y, z, kw) in (("wooden_military_crate", -2.95, 7.75, 0.0, dict(rot=0.08)), ("wooden_military_crate", -2.9, 8.45, 0.0, dict(rot=-0.12)), ("ammo_box", -2.9, 7.7, 0.46, dict(rot=0.5)),
                              ("old_military_crate", -5.0, 6.75, 0.0, dict(rot=1.5, part="_a$")), ("metal_jerrycan_green", -4.6, 6.95, 0.0, dict(rot=0.7))):
        gm(n_, x, y, z, ground=False, **kw)
    if ST < 2:       # sandıkların üstüne atılmış branda
        tarp("lean", [(-3.4, 8.05, 0.52), (-2.45, 8.05, 0.52), (-2.35, 8.95, 0.16), (-3.45, 8.95, 0.12)], MAT["tarp"], 0.02, 5)
    gm("old_bed_frame", -4.4, 7.9, 0.0, rot=1.57, ground=False)
    gm("medical_box", -3.6, 7.2, 0.0, rot=0.3, ground=False)
    for k in range(9):       # çamurda tahta yol: merdivenden mevzilere
        raw_box(XS + 0.2 + k * 0.2, (SY0 + SY1) / 2 + R.uniform(-0.05, 0.05) + k * 0.05, 0.02, 0.15, 1.0, 0.035, MAT["timber"], rz=R.uniform(-0.1, 0.1), ry=R.uniform(-0.02, 0.02), coll=ground_coll)
    for k in range(12):
        raw_box(-2.6 + R.uniform(-0.04, 0.04), -3.4 - k * 0.2, 0.02, 1.0, 0.15, 0.035, MAT["timber"], rz=R.uniform(-0.1, 0.1), coll=ground_coll)
    for (n_, x, y, z, kw) in (("wooden_military_crate", -4.9, 0.3, 0, dict(rot=0.1)), ("wooden_military_crate", -4.85, 0.35, 0.46, dict(rot=0.35)), ("wooden_military_crate", -4.85, -0.5, 0, dict(rot=1.6)),
                              ("metal_jerrycan", -4.2, 0.7, 0, dict(rot=0.4)), ("metal_jerrycan", -4.0, 0.95, 0, dict(rot=1.9)), ("plastic_jerrycan", -4.3, 4.1, 0, dict(rot=0.2)), ("old_tyre", -4.9, 3.9, 0, dict(tilt=(1.57, 0.0))),
                              ("old_tyre", -4.85, 3.95, 0.17, dict(tilt=(1.57, 0.0))), ("Barrel_01", -5.0, -7.9, 0, dict(rot=1.0)), ("Barrel_02", -4.3, -8.2, 0, dict(rot=2.0)), ("hand_truck", -1.2, -8.2, 0, dict(rot=0.4)),
                              ("cement_bag", -2.2, 8.9, 0, dict(rot=0.2)), ("metal_toolbox", -3.7, 0.4, 0, dict(rot=0.7)), ("ladder_sectioned_01", -6.6, -8.4, 2.0, dict(rot=0.0, tilt=(-0.25, 0.0)))):
        gm(n_, x, y, z, ground=False, **kw)
    # avlu ampulleri: kablodan sarkan sıcak ışıklar (gar duvarından kuleye ve brandaya)
    TX, TY_, TZ = [q * S for q in G["NESTS"][0]["p"]]
    for (a, b, sag, nb) in (((-5.4, -1.3, ZT + 2.6), (TX, TY_ + 1.0, TZ + 1.0), 0.5, 3), ((-5.4, -1.3, ZT + 2.6), (-5.3, 6.2, ZT + 1.6), 0.6, 4)):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 14)]
        tube("wire", pts, 0.009, MAT["cable"])
        for k in range(nb):
            t = (k + 0.7) / (nb + 0.4)
            q = [a[i] + (b[i] - a[i]) * t for i in range(3)]; q[2] -= sag * 4 * t * (1 - t) + 0.12
            light_bulb(MAT, q[0], q[1], q[2])
            LIGHTS.append((m(q[0]), m(q[1]), m(q[2] - 0.12), (1.0, 0.68, 0.38), 85, "lamp"))
            FXP.append({"kind": "bulb", "p": [m(q[0]), m(q[1]), m(q[2])], "s": 0.5})
    raw_box(-5.4, -1.3, ZT, 0.09, 0.09, 2.65, MAT["timber"])
    # teras: gar cephesinden mevzilerin üstüne gerili lamba dizisi (adamlar karanlıkta kalmasın)
    for (y0, y1, sag, nb) in ((-5.6, 0.6, 0.3, 3), (0.6, 5.6, 0.25, 3)):
        xe = 0.2 if y1 > 5 else 0.0                                      # son ucu ışıldak direğine bağlı: ayrı direk yok
        P = lambda t: (-7.15 + xe * t + 0.15 * math.sin(math.pi * t), y0 + (y1 - y0) * t, ZT + 2.45 - sag * 4 * t * (1 - t))
        tube("wire", [P(t) for t in np.linspace(0, 1, 14)], 0.009, MAT["cable"])
        for k in range(nb):
            q = P((k + 0.5) / nb)
            light_bulb(MAT, q[0], q[1], q[2] - 0.12)
            cyl_obj("shade", q[0], q[1], q[2] - 0.05, 0.11, 0.05, MAT["rust2"])
            LIGHTS.append((m(q[0]), m(q[1]), m(q[2] - 0.2), (1.0, 0.72, 0.44), 150, "lamp"))
            FXP.append({"kind": "bulb", "p": [m(q[0]), m(q[1]), m(q[2] - 0.12)], "s": 0.55})
    for y in (-5.6, 0.6):
        raw_box(-7.15, y, ZT, 0.07, 0.07, 2.5, MAT["timber"])
    # araçlar ve dükkânlar çoktan yanıp sönmüş: yangın yalnız oyunda olunca (molotof, patlama, kamyon) çıkar
    # işaret fişeğini oyunda kahraman atar (scripts/flares.gd): haritada sabit kırmızı ışık yok


def blood_stain(x, y, z, r, a, sd, soak=(0.42, 0.20, 0.17)):
    """Asfalta işlemiş eski kan: zemini boyayan ıslak iz (çatlak ve çakıl altından görünür), kuruyup kararmış göl,
    koyu kuruma halkası, sıçrama ve sürüklenme. Saydamlıkla çizilir; kenarı kâğıt gibi kesilmez."""
    N, M = 640, 480; soak_ = soak
    U, V = np.meshgrid(np.linspace(-2.6 * r, 2.8 * r, N), np.linspace(-2.0 * r, 2.0 * r, M))
    n1, n2 = fbm(U, V, 2.2 / r, 5, sd), fbm(U, V, 7.0 / r, 4, sd + 9)
    d = np.hypot(U / 1.25, V) / r - 0.75 * (n1 - 0.5) - 0.22 * (n2 - 0.5)
    sm = lambda e0, e1, q: (lambda t: t * t * (3 - 2 * t))(np.clip((q - e0) / (e1 - e0), 0, 1))
    pool = 1 - sm(0.40, 0.56, d)                                    # göl
    ring = np.exp(-((d - 0.47) / 0.05) ** 2)                        # kuruma halkası
    soak = 1 - sm(0.46, 1.05, d)                                    # çevreye yayılmış nem
    rs = np.random.RandomState(sd)
    drops = np.zeros_like(U)
    for k in range(150):                                            # sıçrama: merkezden dışa uzayan damlalar
        t, q = rs.uniform(0, 6.28), r * (0.55 + 1.5 * rs.rand() ** 1.6)
        cx, cy, w = q * math.cos(t) * 1.2, q * math.sin(t), 0.008 + 0.028 * rs.rand() ** 3
        if abs(cx) > 2.4 * r or abs(cy) > 1.8 * r:
            continue
        du, dv = U - cx, V - cy
        l, c = du * math.cos(t) + dv * math.sin(t), -du * math.sin(t) + dv * math.cos(t)
        drops = np.maximum(drops, (1 - sm(0.6, 1.15, np.hypot(l / (1.0 + 1.6 * rs.rand()), c) / w)) * rs.uniform(0.5, 1.0))
    yc = 0.16 * r * np.sin(U / r * 1.4 + sd)                         # sürüklenme: kesik kesik fırça izleri
    str_ = fbm(U * 0.7 / r, V * 16.0, 1.0, 3, sd + 5)
    drag = sm(0.40, 0.66, str_) * np.exp(-(np.abs(V - yc) / (0.24 * r)) ** 3) * sm(0.0, 0.3 * r, U) * (1 - sm(0.7 * r, 2.5 * r, U + 0.8 * r * (n1 - 0.5)))
    grit = 0.45 + 0.55 * sm(0.34, 0.60, fbm(U, V, 38.0, 3, sd + 21))   # asfaltın pürüzü kanı yer yer tutmaz
    A_ = np.clip((pool * (0.62 + 0.30 * n2) + 0.30 * ring + 0.75 * drops + 0.50 * drag) * grit, 0, 0.93)
    T_ = np.clip(0.75 * soak + 0.4 * drag + 0.6 * drops, 0, 1)
    edge = sm(0, 0.12 * r, 2.6 * r + U) * sm(0, 0.12 * r, 2.8 * r - U) * sm(0, 0.12 * r, 2.0 * r - np.abs(V))
    W_ = np.clip(pool * (1 - ring) * sm(0.42, 0.62, n1), 0, 1)       # gölün ortası hâlâ nemli: parlar
    px = np.ones((M, N, 4), np.float32); px[..., 0] = A_ * edge; px[..., 1] = T_ * edge; px[..., 2] = W_
    im = bpy.data.images.new("stain%d" % sd, N, M, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(px[::-1].ravel()); im.pack()
    b = MB("st_stain%d" % sd)
    t = b.node("ShaderNodeTexImage"); t.image = im
    b.link(b.node("ShaderNodeUVMap").outputs[0], t.inputs[0])
    sp = b.node("ShaderNodeSeparateColor"); b.link(t.outputs[0], sp.inputs[0])
    b.set("Base Color", b.mix(b.noise(common._obj_vec(b), 9.0, 4, 0.6), (0.030, 0.0050, 0.0036), (0.012, 0.0026, 0.0022)))
    b.set("Roughness", b.math("SUBTRACT", 0.82, b.math("MULTIPLY", sp.outputs[2], 0.42)))
    out = next(n for n in b.mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = next(n for n in b.mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tr = b.node("ShaderNodeBsdfTransparent"); b.link(b.mix(sp.outputs[1], (1.0, 1.0, 1.0), soak_), tr.inputs[0])
    mx = b.node("ShaderNodeMixShader")
    b.link(sp.outputs[0], mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(bsdf.outputs[0], mx.inputs[2])
    b.link(mx.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("bloodstain")
    x0, x1, y0, y1 = -2.6 * r, 2.8 * r, -2.0 * r, 2.0 * r
    me.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = q
    me.materials.append(b.mat)
    o = new_obj("bloodstain", me, night_free_coll())
    o.location = (x, -y, z); o.rotation_euler = (0, 0, a); o.visible_shadow = False
    return o


def night_free_coll():
    """Derinlik geçişinde gizlenen, yalnız renk görüntülerinde duran saydam izler."""
    c = bpy.data.collections.get("stains")
    if c is None:
        c = bpy.data.collections.new("stains"); bpy.context.scene.collection.children.link(c)
    return c


def repairs(G, K, MAT, BAGS, R, ST, gm, pile, fire):
    """Garın onarım kademeleri: her kademe öncekinin üstüne eklenir."""
    m, LIGHTS, FXP, OBST = G["m"], G["LIGHTS"], G["FXP"], G["OBST"]
    S = 1.0 / m(1.0)
    XT, ZT, XF = G["XT"] * S, G["ZT"] * S, G["XF"] * S
    WX, WY, WR = G["TURRET"]
    if ST == 0:
        return
    T = MAT["timber"]

    def bulbs(a, b, sag, nb, e=85):
        P = lambda t: [a[i] + (b[i] - a[i]) * t - (sag * 4 * t * (1 - t) if i == 2 else 0) for i in range(3)]
        tube("wire", [P(t) for t in np.linspace(0, 1, 14)], 0.009, MAT["cable"])
        for k in range(nb):
            q = P((k + 0.7) / (nb + 0.4)); q[2] -= 0.12
            light_bulb(MAT, q[0], q[1], q[2])
            LIGHTS.append((m(q[0]), m(q[1]), m(q[2] - 0.12), (1.0, 0.68, 0.38), e, "lamp"))
            FXP.append({"kind": "bulb", "p": [m(q[0]), m(q[1]), m(q[2])], "s": 0.5})

    def radial(ang, z, w, h, mat, off=0.06, t=0.035, roll=0.0):
        a = math.radians(ang)
        return raw_box(WX + (WR + off) * math.cos(a), WY + (WR + off) * math.sin(a), z, w, t, h, mat, rz=a + math.pi / 2, ry=roll)
    # ---------------- 1: enkaz temizlendi, delikler tahtayla kapandı, ikmal düzeni
    if ST == 1:
        for (ang, z, r) in ((80, ZT + 5.0, 0.55), (62, ZT + 0.9, 0.3), (95, ZT + 1.6, 0.35), (10, ZT + 4.6, 0.4)):
            for k in range(int(r * 2 / 0.2) + 2):
                radial(ang, z - r - 0.1 + k * 0.2, 2 * r + R.uniform(0.2, 0.5), 0.17, T, roll=R.uniform(-0.12, 0.12))
        for (x, z, r) in ((-9.4, 0.9, 0.42), (-6.4, 1.6, 0.4)):          # istinat duvarındaki delikler
            for k in range(5):
                raw_box(x + R.uniform(-0.06, 0.06), 8.06, z - r - 0.05 + k * 0.2, 2 * r + R.uniform(0.2, 0.5), 0.035, 0.17, T, ry=R.uniform(-0.12, 0.12))
        # burca yaslı iskele
        for (dx, dy) in ((0, 0), (1.5, 0), (0, 0.8), (1.5, 0.8)):
            tube("scaf", [(-10.4 + dx, -1.35 + dy, ZT), (-10.4 + dx, -1.35 + dy, ZT + 3.9)], 0.024, MAT["steel2"])
        for zz in (1.5, 3.0):
            raw_box(-9.65, -0.95, ZT + zz, 1.75, 0.85, 0.045, T)
            tube("scaf", [(-10.4, -0.55, ZT + zz + 0.8), (-8.9, -0.55, ZT + zz + 0.8)], 0.02, MAT["steel2"])
        tube("scaf", [(-10.4, -0.55, ZT), (-8.9, -0.55, ZT + 1.5)], 0.02, MAT["steel2"])
    # korkuluktaki kırıklar: kalas ve sac
    ys = (-7.6, -3.65, 5.75)
    for k, y in enumerate(ys):
        if ST == 1:
            for j in range(3):
                raw_box(XT + 0.06, y + R.uniform(-0.05, 0.05), ZT + 0.12 + j * 0.27, 0.04, 1.3 + R.uniform(-0.1, 0.2), 0.2, T, rz=R.uniform(-0.02, 0.02))
            sandbag_wall(XT - 0.2, y, ZT, 1.1, 3, math.pi / 2, BAGS, 400 + k)
        else:                      # mazgallı çelik kalkan
            for s_ in (-1, 1):
                raw_box(XT + 0.02, y + s_ * 0.45, ZT + 0.88, 0.03, 0.62, 0.62, MAT["steelplate"], bev=0.004)
            raw_box(XT + 0.02, y, ZT + 0.88, 0.03, 0.3, 0.2, MAT["steelplate"]); raw_box(XT + 0.02, y, ZT + 1.34, 0.03, 0.3, 0.16, MAT["steelplate"])
    bulbs((-8.9, 6.8, ZT + 2.4), (-5.4, 7.6, ZT + 1.7), 0.35, 3)
    raw_box(-5.4, 7.6, ZT, 0.09, 0.09, 1.75, T)
    # tuğla ve malzeme paletleri
    for (x, y) in ((-7.9, 7.2), (-8.4, -6.9)):
        raw_box(x, y, ZT, 0.9, 0.7, 0.12, T)
        for l in range(3 if ST == 1 else 2):
            for j in range(4):
                for i in range(3):
                    if l == 2 and R.random() < 0.4:
                        continue
                    raw_box(x - 0.3 + i * 0.29, y - 0.24 + j * 0.16, ZT + 0.12 + l * 0.09, 0.26, 0.13, 0.08, MAT["brick"], rz=R.uniform(-0.05, 0.05))
    if ST < 2:
        return
    # ---------------- 2: duvarlar örüldü; ikmal tezgâhı, anten, su deposu, ikinci ışıldak
    raw_box(-2.95, 8.1, 0.46, 0.62, 1.5, 0.05, T)       # sandıklardan tezgâh, üstünde telsiz ve ilaç
    gm("medical_box", -3.0, 8.4, 0.51, rot=0.2, ground=False); gm("metal_toolbox", -2.9, 7.95, 0.51, rot=1.4, ground=False)
    x, y = -8.2, -7.6              # telsiz direği
    tube("mast", [(x, y, ZT), (x, y, ZT + 4.2)], 0.035, MAT["steel2"])
    for k in range(4):
        raw_box(x, y, ZT + 2.4 + k * 0.45, 0.9 - k * 0.15, 0.02, 0.02, MAT["steel2"], rz=0.3)
    for (gx, gy) in ((-6.0, -8.2), (-9.4, -6.2)):
        tube("guy", [(x, y, ZT + 3.6), (gx, gy, ZT)], 0.005, MAT["cable"])
    cylinder("tank", m(-4.95), m(-8.1), m(0.45), m(0.5), m(1.1), MAT["green2"], 28)
    raw_box(-4.95, -8.1, 0, 1.0, 1.0, 0.45, T)
    gm("steel_frame_shelves_01", -8.75, 5.4, ZT, rot=math.pi / 2, scale=0.075, ground=False)
    for (x, y, r_) in ((-4.95, 1.0, 0.1), (-4.9, 0.95, 0.5)):
        gm("old_military_crate", x, y, 0.92 if r_ > 0.3 else 0.46, rot=r_, ground=False, part="_a$")
    for y in (-8.2, -6.4, 3.45, 7.7):       # duvar üstü beton başlık
        pass
    raw_box(XT - 0.12, (-8.9 - 1.15) / 2, ZT + 0.86, 0.4, 7.7, 0.08, MAT["conc"], bev=0.02)
    raw_box(XT - 0.12, (3.05 + 7.9) / 2, ZT + 0.86, 0.4, 4.8, 0.08, MAT["conc"], bev=0.02)
    razor_wire([(XT + 0.12, -8.6, ZT + 0.75), (XT + 0.12, -1.3, ZT + 0.75)], 0.17, MAT["steel2"], 7)
    razor_wire([(XT + 0.12, 3.2, ZT + 0.75), (XT + 0.12, 7.8, ZT + 0.75)], 0.17, MAT["steel2"], 8)
    # yeni duvar yamaları: istinat duvarında harç izi taze tuğla
    for (x, z, w, h) in ((-9.4, 0.5, 1.1, 0.9), (-6.4, 1.15, 1.0, 0.8)):
        raw_box(x, 8.0, z, w, 0.04, h, MAT["newbrick"])
    if ST < 3:
        return
    # ---------------- 3: kale — çelik kaplama, projektörler, ışıklı pencereler
    for ang in (75, 98, 120):
        for zz in (ZT + 0.15, ZT + 1.75, ZT + 3.35):
            radial(ang, zz, 0.72, 1.5, MAT["steelplate"], 0.05, 0.03)
            for q in (0.08, 1.36):
                for w in (-0.28, 0.28):
                    a = math.radians(ang)
                    cyl_obj("rivet", WX + (WR + 0.085) * math.cos(a) - math.sin(a) * w, WY + (WR + 0.085) * math.sin(a) + math.cos(a) * w, zz + q, 0.025, 0.02, MAT["steel2"], "y", 8)
    for k in range(5):             # istinat duvarının önünde çelik levha perde
        raw_box(-10.4 + k * 1.02, 8.12, 0.1, 0.98, 0.05, 1.75, MAT["steelplate"], bev=0.005, ry=R.uniform(-0.004, 0.004))
        raw_box(-10.4 + k * 1.02 + 0.5, 8.16, 0.0, 0.08, 0.07, 1.95, MAT["rust2"])
    LIGHTS.append((m(-7.5), m(4.4), m(ZT + 2.6), (1.0, 0.85, 0.65), 110, "lamp"))      # terasın ampul dizisi
    for (x, y, z) in ((-5.75, -8.2, ZT + 0.9), (-5.75, 7.55, ZT + 0.9)):       # projektör direkleri
        tube("fmast", [(x, y, ZT), (x, y, ZT + 2.6)], 0.04, MAT["steel2"])
        for s_ in (-1, 1):
            pass
        flood_head(MAT, gm, x, y, ZT + 2.45)
        G["FLOODS"].append((x + 0.3, y, ZT + 2.6))
    gm("portable_generator", -8.5, -6.0, ZT, rot=0.3, ground=False)
    for k in range(4):
        gm("Barrel_01", -4.4 + (k % 2) * 0.62, -8.3 + (k // 2) * 0.62 + 0.3, 0.0, rot=k * 1.3, ground=False)


def mg_tower(x, y, z, MAT, BAGS, R, gm):
    """Kalas iskeletli makineli tüfek kulesi: çapraz payandalar, sac ve torba göğüslük, merdiven, projektör."""
    h, T = 1.02, MAT["timber"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube("leg", [(x + sx * (h + 0.16), y + sy * (h + 0.16), -0.1), (x + sx * h, y + sy * h, z + (0.95 if sx < 0 else 0.8))], 0.075, T, res=1, bez=False)
    for zz in (0.75, 1.75, z - 0.18):
        for s in (-1, 1):
            q = h + 0.12 * (1 - zz / z)
            raw_box(x, y + s * q, zz, 2 * q + 0.3, 0.07, 0.13, T, ry=R.uniform(-0.03, 0.03))
            raw_box(x + s * q, y, zz, 0.07, 2 * q + 0.3, 0.13, T)
    for s in (-1, 1):
        for (za, zb) in ((0.15, 1.7), (1.8, z - 0.2)):
            tube("brace", [(x - h, y + s * (h + 0.1), za), (x + h, y + s * (h + 0.06), zb)], 0.04, T, res=1, bez=False)
            tube("brace", [(x + h, y + s * (h + 0.1), za), (x - h, y + s * (h + 0.06), zb)], 0.04, T, res=1, bez=False)
    k = -h - 0.18
    while k < h + 0.18:
        raw_box(x, y + k, z - 0.06, 2.5 + R.uniform(-0.08, 0.14), 0.17, 0.05, T, ry=R.uniform(-0.008, 0.008), bev=0.006)
        k += 0.185
    # göğüslük: önde (doğu) sac + torba, yanlarda torba; arka açık
    put(corrugated("shield", 2.3, 0.62, MAT["tin"], 0.016, 0.08, 0.05, 0.06, 5, tear=0.05), x + h + 0.14, y, z - 0.1, math.pi / 2, 0.0, 0.02)
    put(corrugated("shield_s", 1.5, 0.5, MAT["tin"], 0.016, 0.08, 0.03, 0.06, 6, tear=0.05), x + 0.3, y + h + 0.2, z - 0.12, 0.05, 0.0, -0.03)
    sandbag_wall(x + h - 0.02, y, z, 2.1, 4, math.pi / 2, BAGS, 301)
    sandbag_wall(x + 0.25, y + h - 0.02, z, 1.5, 2, 0.0, BAGS, 302)
    sandbag_wall(x + 0.1, y - h + 0.02, z, 1.7, 4, 0.0, BAGS, 303)
    # merdiven ve malzeme
    for s in (-1, 1):
        tube("ladder", [(x - h - 0.55, y + 0.35 + s * 0.2, 0.0), (x - h - 0.1, y + 0.35 + s * 0.2, z + 0.75)], 0.032, T, res=1, bez=False)
    for k in range(9):
        t = (k + 0.7) / 10
        raw_box(x - h - 0.55 + 0.45 * t, y + 0.35, (z + 0.75) * t, 0.04, 0.44, 0.04, T)
    gm("ammo_box", x - 0.7, y - 0.55, z, rot=0.4); gm("ammo_box", x - 0.75, y + 0.65, z, rot=1.2)
    tube("tmast", [(x + 1.02, y + 0.98, z - 0.4), (x + 1.04, y + 0.96, z + 1.95)], 0.03, MAT["steel2"], bez=False)      # kule ışıldağı
    flood_head(MAT, gm, x + 1.04, y + 0.94, z + 1.95, -0.1)
    sandbag_wall(x + h + 0.35, y, 0.0, 2.4, 2, math.pi / 2, BAGS, 304)
    tarp("camo", [(x - h, y - h - 0.05, z + 0.95), (x + h, y - h - 0.05, z + 0.8), (x + h + 0.1, y - h - 0.25, z - 0.1), (x - h, y - h - 0.25, z + 0.0)], MAT["tarp"], 0.0, 12)
