"""Yol savaşı renderları için ortak çekim: kapalı gökyüzü (yönsüz) altında renk + kamera uzayı normali. Işığı oyundaki
gölgelendirici verir (shaders/ride_*.gdshader): şafak, akşam ve gece aynı çizimden çıkar.

Eksenler (metre): x trenin arkasına doğru (ekranda tam sağa), y kameraya, z yukarı. Sahne dönüşü −45: raylar ekranda yataydır."""
import os
os.environ["SONTREN_ROT"] = "-45"
from common import *
import OpenEXR
from PIL import Image

TOP = [None]


def sky(strength=1.75):
    """Yumuşak kubbe: tepesi parlak, ufku loş; gölge yönü yoktur, oyuklar kararır."""
    w = bpy.data.worlds.new("dome"); w.use_nodes = True; sc.world = w
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[2], rp.inputs[0])
    cr = rp.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = (0.42, 0.42, 0.43, 1); cr.elements[1].position = 0.9; cr.elements[1].color = (1.05, 1.06, 1.08, 1)
    nt.links.new(rp.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = strength
    sc.view_settings.exposure = 0.0


def fast():
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    sc.render.threads_mode = "AUTO"
    sc.view_layers[0].use_pass_normal = True


def camera(box, scale):
    """box: oyun pikselinde (u0, v0, u1, v1)."""
    if sc.camera:
        bpy.data.objects.remove(sc.camera)
    return setup_camera(box[0], box[1], float(box[2] - box[0]), float(box[3] - box[1]), scale)


CX = Vector((A, A, 0)); CZ = Vector((CE * A, -CE * A, SE)); CY = CZ.cross(CX)


def _exr(path):
    f = OpenEXR.File(path, separate_channels=True)
    ch = {}
    for part in f.parts:
        for k, c in part.channels.items():
            ch[k] = np.array(c.pixels, np.float32)
    return ch


def shoot(name, out, samples, transparent=True, normal=True, index=False):
    """Geçerli kamerayla çeker: OUT/name.png (RGBA) ve OUT/name_n.png (RG normal, B: 255)."""
    sc.render.film_transparent = transparent
    sc.cycles.samples = samples
    t = time.time(); print("RENDER START", name, flush=True)
    bpy.ops.render.render(write_still=False)
    rr = bpy.data.images["Render Result"]; st = sc.render.image_settings
    st.file_format = "PNG"; st.color_mode = "RGBA" if transparent else "RGB"; st.color_depth = "8"
    rr.save_render(os.path.join(out, name + ".png"))
    if normal:
        if hasattr(st, "media_type"):       # Blender 5: çok katmanlı EXR ayrı bir ortam türü
            st.media_type = "MULTI_LAYER_IMAGE"
        st.file_format = "OPEN_EXR_MULTILAYER"; st.color_depth = "16"
        p = os.path.join(out, name + "_tmp.exr"); rr.save_render(p)
        if hasattr(st, "media_type"):
            st.media_type = "IMAGE"
        ch = _exr(p); os.remove(p)
        key = {k.split(".")[-1]: k for k in ch if ".Normal." in k}
        n = np.stack([ch[key[a]] for a in "XYZ"], -1)
        l = np.linalg.norm(n, axis=-1, keepdims=True); n = n / np.maximum(l, 1e-4)
        c = np.stack([n @ np.array(CX), n @ np.array(CY)], -1)
        c[l[..., 0] < 0.05] = 0.0
        im = np.full(c.shape[:2] + (3,), 255, np.uint8); im[..., :2] = np.clip(np.round((c * 0.5 + 0.5) * 255), 0, 255)
        Image.fromarray(im).save(os.path.join(out, name + "_n.png"))
        if index:
            k = next(q for q in ch if "Index" in q or "IndexOB" in q)
            Image.fromarray(((ch[k] > 0.5) * 255).astype(np.uint8)).save(os.path.join(out, name + "_m.png"))
    print("RENDER", name, "%.1fs" % (time.time() - t), flush=True)


def sun_dir(d=(-0.80, -0.42, 0.52)):
    """Güneşe giden yön, yerel eksende (x sağ, y kameraya, z yukarı): sol arkadan, alçak."""
    c, s = math.cos(-ROT), math.sin(-ROT)
    v = Vector((d[0], -d[1], d[2])).normalized()
    return Vector((v.x * c - v.y * s, v.x * s + v.y * c, v.z))


def shadow(name, out, objs, plane, samples=48, soft=2.0):
    """objs'nin plane üzerine düşen güneş gölgesi: OUT/name_s.png (L)."""
    sd = bpy.data.lights.new("shsun", "SUN"); sd.energy = 4.0; sd.angle = math.radians(soft)
    so = bpy.data.objects.new("shsun", sd); link(so); so.rotation_euler = sun_dir().to_track_quat("Z", "Y").to_euler()
    old = sc.world; w = bpy.data.worlds.new("shw"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1); sc.world = w
    plane.hide_render = False; plane.is_shadow_catcher = True
    vis = [o for o in objs if o.visible_camera]
    for o in vis:
        o.visible_camera = False
    sc.render.film_transparent = True; sc.cycles.samples = samples
    bpy.ops.render.render(write_still=False)
    st = sc.render.image_settings; st.file_format = "PNG"; st.color_mode = "RGBA"; st.color_depth = "8"
    p = os.path.join(out, name + "_tmp.png"); bpy.data.images["Render Result"].save_render(p)
    Image.fromarray(np.array(Image.open(p))[..., 3]).save(os.path.join(out, name + "_s.png")); os.remove(p)
    for o in vis:
        o.visible_camera = True
    plane.is_shadow_catcher = False; plane.hide_render = True
    sc.world = old; bpy.data.objects.remove(so)


def ground_plane(z=0.0, half=60.0):
    me = bpy.data.meshes.new("gplane"); me.from_pydata([(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)], [], [(0, 1, 2, 3)])
    me.materials.append(mat_simple("gplane", (0.18, 0.17, 0.16), 0.95, noise_amt=0.0))
    o = new_obj("gplane", me, ground_coll); o.hide_render = True
    return o


def turn():
    """common.apply_rotation gibi, ama model kitaplığına dokunmaz (orada modeller kendi içinde bir kez daha dönüyordu): açı ve eğim yazıldığı gibi kalır."""
    pivot = bpy.data.objects.new("scene_root", None); link(pivot)
    for ob in list(sc.collection.all_objects):
        if ob is pivot or ob.type == "CAMERA" or ob.parent is not None:
            continue
        ob.parent = pivot
    pivot.rotation_euler = (0, 0, -ROT)
    bpy.context.view_layer.update()
    return pivot
