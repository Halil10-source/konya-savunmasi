"""Yol savaşı renderları. --only train | ground | props | cars (virgüllü), --biome kiyi,bogaz,bozkir,kar
Çıktı OUT/ altında; tools/pack_ride.py bunları assets/scenes/ride'a paketler."""
import sys, os, argparse, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ride_rt import *
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True); ap.add_argument("--only", default="train"); ap.add_argument("--biome", default="kiyi")
ap.add_argument("--scale", type=float, default=2.0); ap.add_argument("--samples", type=int, default=64); ap.add_argument("--box", default="")
ap.add_argument("--names", default=""); ap.add_argument("--pass_", default="all")
a = ap.parse_args(sys.argv[1:]); os.makedirs(a.out, exist_ok=True)
sky(); fast()
BOX = [float(q) for q in a.box.split(",")] if a.box else None
want = lambda k: a.pass_ == "all" or k in a.pass_.split(",")

if a.only == "train":
    import ride_train as RT
    M = RT.build(); GP = ground_plane(0.0)
    lay = RT.layout()
    lights = []
    for l in RT.LAMPS:
        (x, y, z, col_, e, kind) = l[:6]
        if kind == "spot":
            d = bpy.data.lights.new("lp", "SPOT"); d.spot_size = math.radians(l[7]); d.spot_blend = 0.75; d.shadow_soft_size = 0.12
        else:
            d = bpy.data.lights.new("lp", "POINT"); d.shadow_soft_size = 0.6 if kind == "fill" else 0.05
        d.color = col_; d.energy = e * 0.5
        o = bpy.data.objects.new("lp", d); link(o, night_coll); o.location = Vector((x, -y, z))
        if kind == "spot":
            t = l[6]; o.rotation_euler = (o.location - Vector((t[0], -t[1], t[2]))).to_track_quat("Z", "Y").to_euler()
        o.hide_render = True; lights.append(o)
    turn()
    B = BOX or [-600, -230, 60, 70]
    info = camera(B, a.scale); info["box"] = B
    if want("col"):
        shoot("train", a.out, a.samples)
    whl = [o for o in props_coll.all_objects if o.name.startswith("wheelset")]
    if want("wheel"):      # dönen tekerlekler: yalnız alt şerit, 6 kare (jant kolu aralığının altıda biri), hareket bulanıklığıyla
        camera([B[0], -26, 20, 26], a.scale)
        for e in RT.WHEELS:
            e.rotation_mode = "XYZ"
        for k in range(6):
            for i, e in enumerate(RT.WHEELS):
                e.rotation_euler = (0, -(k * math.radians(6) + i * 0.7), 0)
            bpy.context.view_layer.update()
            shoot("wheel%d" % k, a.out, max(24, a.samples // 2), normal=False)
        camera(B, a.scale)
    if want("shadow"):      # gölge kameraya doğru, trenin kutusundan taşar: kendi kutusu var
        SB = [-600, -60, 280, 294]
        camera(SB, 0.9)
        shadow("train", a.out, list(props_coll.all_objects) + [o for o in ground_coll.all_objects if o is not GP], GP, 48, soft=9.0)
        json.dump(SB, open(os.path.join(a.out, "shadow.json"), "w"))
        camera(B, a.scale)
    if want("lamp"):       # yalnız lambaların ışığı: trenin üstünde ve (gri kartta) yerde
        blk = bpy.data.worlds.new("blk"); blk.use_nodes = True; blk.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
        old = sc.world; sc.world = blk
        for o in lights:
            o.hide_render = False
        shoot("train_l", a.out, a.samples, normal=False)
        F = [-600, -360, 1000, 340]
        json.dump({"light": F}, open(os.path.join(a.out, "light.json"), "w"))
        camera(F, 0.25)
        wb = MB("greycard"); wb.set("Base Color", (0.14, 0.14, 0.14)); wb.set("Roughness", 1.0); sc.view_layers[0].material_override = wb.mat
        GP.hide_render = False
        for o in props_coll.all_objects:
            o.visible_camera = False
        sc.render.film_transparent = False; sc.cycles.samples = 96
        st = sc.render.image_settings; st.file_format = "PNG"; st.color_mode = "RGB"; st.color_depth = "16"
        bpy.ops.render.render(write_still=False); bpy.data.images["Render Result"].save_render(os.path.join(a.out, "light.png"))
        for o in props_coll.all_objects:      # güvertedekilerin ışığı: döşemenin, çatının, platformun üstüne düşen
            o.visible_camera = True
        bpy.ops.render.render(write_still=False); bpy.data.images["Render Result"].save_render(os.path.join(a.out, "light_t.png"))
        st.color_depth = "8"; sc.view_layers[0].material_override = None; GP.hide_render = True
        for o in lights:
            o.hide_render = True
        sc.world = old
    if want("depth"):
        F = [-600, -360, 1000, 340]
        info = camera(F, 1.0)
        GP.hide_render = False
        render_depth("depth", False, a.out); render_depth("ground", True, a.out)
        lay["iso"] = info; json.dump(lay, open(os.path.join(a.out, "train.json"), "w"), indent=1)

if a.only == "ground":
    import ride_ground as RG
    for bio in a.biome.split(",")[:1]:
        RG.build(bio)
        B = BOX or [0, -318, 2560, 294]
        camera(B, a.scale); sc.view_layers[0].use_pass_object_index = True
        shoot("g_" + bio, a.out, a.samples, transparent=False, index=True)
print("DONE", flush=True)
