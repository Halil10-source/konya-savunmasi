"""Ekip ekranı portreleri: göz hizasından, silahı göğsünde bel üstü. build_humans.py --portraits ile çalışır;
çıktı OUT/raw/portraits/<sayfa>.png (tools/pack_sheets.py --portraits hepsini tek küçük atlasa toplar)."""
import math, os

PORTR = 176          # kare (piksel)


def run_portraits(only):
    global cam_x, cam_y, cam_z
    out = os.path.join(RAW, "portraits"); os.makedirs(out, exist_ok=True)
    old = (cam_x, cam_y, cam_z)
    az = math.radians(-45); el = math.radians(9)
    cam_z = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))); cam_x = Vector((-math.sin(az), math.cos(az), 0)); cam_y = cam_z.cross(cam_x)
    P = {"pel.dz": -0.02, "pel.z": 8, "spine_01.x": 4, "spine_02.x": 3, "spine_03.x": 2, "spine_03.z": 5, "head.look": 1, "gaze.p": 4, "gaze.w": -10, "gaze.r": -3, "neck_01.x": 2,
         "fl.x": -0.1, "fl.y": -0.05, "fr.x": -0.1, "fr.y": 0.12, "gun.x": 0.12, "gun.y": -0.1, "gun.z": -0.27, "gun.p": 26, "gun.w": 50, "gun.r": -12,
         "rh.grip": 1, "lh.fore": 1, "rh.out": 0.4, "lh.out": 0.1}
    for name, spec in SPECS.items():
        f = os.path.join(out, name + ".png")
        if spec.get("zombie") or spec.get("work") or (only and name not in only) or (os.path.exists(f) and not os.environ.get("FORCE")):
            continue
        ch = make_char(name, spec)
        B = bake(ch, P, Matrix(), True, 0.0)
        # çapayı (karenin %50, %78'i) göğsün altına taşı: baş ve silah kareye oturur
        for ob in B.coll.objects:
            ob.location.z -= 1.2 * ch.k
        bpy.context.view_layer.update()
        px = PORTR / 0.74
        r = render_cells([(B, math.radians(45 - 18 - 0))], PORTR, px, ("color",), max(args.samples, 40))
        a = np.clip(r["color"][0], 0, 1)
        im = bpy.data.images.new("p", PORTR, PORTR, alpha=True)
        im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).astype(np.float32).ravel())
        im.filepath_raw = f; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
        free(B)
        print("CHAR portre", name, flush=True)
    cam_x, cam_y, cam_z = old
