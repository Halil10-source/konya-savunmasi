"""Son Tren: Haydarpaşa — gündüz üssü renderları (gar arkasındaki kamp + adım adım onarılan tren).

  base   durağan kamp (tren yok): base.png, base_d.png (derinlik), ground.png (yalnız zemin derinliği)
  step   trenin k. adımı (0..24): yalnız değişen bölge kırpılır -> t00.png .. t24.png (saydam kenarlı) + t00_d.png derinlik
  loco   kalkış sahnesi için ayrı tren katmanı: loco.png, loco_d.png, loco.json
  nav    yürünebilir alan ızgarası, kişi durakları, etkin noktalar: back.json (render yok)

Kullanım: python build_back.py --out DIR --only nav,base,depth,step --steps 0,1,...,24,L [--samples 48] [--lock KİLİT]
          (var olan çıktılar atlanır; ara dosyalar _*.json, assemble_back.py bunlardan back.json üretir)
Önizleme: --scale 1 --samples 12 --crop x,y,w,h (oyun pikseli) --parts kogus,fire --name ad
"""
import sys, os, argparse, json, math, struct, zlib, fcntl
os.environ.setdefault("SONTREN_ROT", "-24")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import geo, camp
import numpy as np

VIEW = (-750.0, -330.0, 1500.0, 660.0)      # harita dikdörtgeni (oyun pikseli)

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--only", default="base")
ap.add_argument("--step", type=int, default=0)
ap.add_argument("--scale", type=float, default=2.0)
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--crop", default="")
ap.add_argument("--parts", default="all")
ap.add_argument("--name", default="")
ap.add_argument("--steps", default="", help="virgüllü adım listesi (üretim)")
ap.add_argument("--lock", default="", help="paylaşılan render kilidi dosyası (iş başına alınır)")
ap.add_argument("--city", default="haydarpasa")
ap.add_argument("--full", action="store_true", help="artımlı çizim yok: adımın bütün kutusu çizilir")
args = ap.parse_args(sys.argv[1:])
LAST = 24                     # trenin son hali
if args.city != "haydarpasa":
    import importlib
    CITY = importlib.import_module("camp_" + args.city)
    CITY.apply(); LAST = CITY.LAST
args_hdr = float(os.environ.get("ST_HDR", "0.0"))
os.makedirs(args.out, exist_ok=True)
only = args.only.split(",")


def _sky_image():
    """HDRI'nin kendi güneşi kırpılır: ışığı sahnenin güneşi verir, gökyüzü yalnız dolgu ve su yansımasıdır."""
    src = bpy.data.images.load(os.path.join(TEX_DIR, "hdri", "kloppenheim_04.hdr")); w, h = src.size
    a = np.array(src.pixels[:], np.float32); a = np.minimum(a, 1.1)
    im = bpy.data.images.new("sky_clip", w, h, float_buffer=True); im.pixels.foreach_set(a); im.pack()
    return im


def light():
    """Alçak ikindi güneşi (sağ önden, bulut arasından) + soluk kapalı gökyüzü (HDRI, doygunluğu kısılmış)."""
    sun = setup_day_light(energy=5.2, elev_deg=32, du=0.62, dv=0.78, exposure=-0.1)
    sun.data.color = (1.0, 0.76, 0.52); sun.data.angle = math.radians(3.2)
    nt = sc.world.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = args_hdr
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = _sky_image()
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.55
    tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.0
    tint.inputs[7].default_value = (0.95, 0.98, 1.06, 1)
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], hs.inputs["Color"])
    nt.links.new(hs.outputs[0], tint.inputs[6]); nt.links.new(tint.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 2.6


def set_crop(crop):
    """crop: oyun pikselinde (x, y, w, h); render sınırı."""
    x, y, w, h = crop
    X, Y, W, HH = VIEW
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    # çeyrek piksel pay: kesirli yuvarlama kırpımı bir satır büyütmesin/kaydırmasın
    ex, ey = 0.25 / sc.render.resolution_x, 0.25 / sc.render.resolution_y
    sc.render.border_min_x = max(0.0, (x - X) / W + ex); sc.render.border_max_x = min(1.0, (x - X + w) / W + ex)
    sc.render.border_max_y = min(1.0, 1 - (y - Y) / HH + ey); sc.render.border_min_y = max(0.0, 1 - (y - Y + h) / HH + ey)


# ------------------------------------------------------------------ yürünebilir alan (ışın taraması)
CELL = 0.25
NX0, NY0, NW, NH = -18.0, -12.6, 152, 116       # ızgara başlangıcı (m) ve boyu


def nav_scan(H, box=None):
    """Hücre başına 9 dikey ışın: 0.3 m'den yüksek, 1.95 m'den alçak her şey engeldir. box: (i0, j0, i1, j1)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    i0, j0, i1, j1 = box or (0, 0, NW, NH)
    out = np.zeros((NH, NW), bool)
    hide = [o for o in ground_coll.all_objects if o.name.startswith(("grass", "weed", "nettle"))] if box is None else []
    for o in hide:
        o.hide_set(True) if o.name in bpy.context.view_layer.objects else None
    down = Vector((0, 0, -1))
    for j in range(j0, j1):
        for i in range(i0, i1):
            hit = False
            for a in (0.16, 0.5, 0.84):
                for b_ in (0.16, 0.5, 0.84):
                    x, y = NX0 + (i + a) * CELL, NY0 + (j + b_) * CELL
                    gz = H(x, y)
                    ok, loc, nrm, idx, ob, mt = sc.ray_cast(dg, Vector((x, -y, gz + 1.95)), down, distance=1.65)
                    if ok and not ob.name.startswith(("grass", "weed", "nettle", "terrain", "shrub")):
                        hit = True; break
                if hit:
                    break
            out[j, i] = hit
    return out


def nav_cost(H):
    """Yol çamuru ucuz, avlu normal, balast ve ot pahalı: '1'..'4'."""
    paths = [camp.smooth_path(p) for (p, w, d) in camp.PATHS]
    c = np.full((NH, NW), 3)
    for j in range(NH):
        for i in range(NW):
            x, y = NX0 + (i + 0.5) * CELL, NY0 + (j + 0.5) * CELL
            d = min(min(math.hypot(x - q[0], y - q[1]) for q in p) for p in paths)
            v = 1 if d < 0.6 else (2 if d < 1.2 else 3)
            if math.hypot((x - camp.YARDS[0][0]) / camp.YARDS[0][2], (y - camp.YARDS[0][1]) / camp.YARDS[0][3]) < 1.0:
                v = min(v, 2)
            if min(abs(y - camp.T1), abs(y - camp.T2)) < 1.5 and d > 0.7:
                v = 4
            c[j, i] = v
    return c


# ------------------------------------------------------------------ kat hesapları
def load_img(path):
    im = bpy.data.images.load(path); w, h = im.size
    a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, im.channels)[::-1]; bpy.data.images.remove(im)
    return a


def blur(a, r):
    """Kutu bulanıklığı x2 (numpy)."""
    for _ in range(2):
        for ax in (0, 1):
            c = np.cumsum(np.concatenate([np.repeat(a.take([0], ax), r + 1, ax), a, np.repeat(a.take([-1], ax), r, ax)], ax), ax)
            n = a.shape[ax]
            a = (c.take(np.arange(2 * r + 1, 2 * r + 1 + n), ax) - c.take(np.arange(0, n), ax)) / (2 * r + 1)
    return a


def write_png8(path, a):
    """a: uint8 (H, W, 3|4)."""
    h, w, n = a.shape
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[n], 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


class Lock:
    """Render kilidi: iş başına alınır, bırakılınca diğer işler sıraya girer."""
    def __enter__(self):
        self.f = None
        if args.lock:
            self.f = open(args.lock, "a"); fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        if self.f:
            fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()


def clear_objs(before):
    for o in [o for o in bpy.data.objects if o not in before and o.type != "CAMERA"]:
        bpy.data.objects.remove(o, do_unlink=True)
    for me in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(me)


def obj_box(o, d):
    """Nesnenin ve yere düşen gölgesinin ekran kutusu (oyun pikseli). Işık: etki çevresi."""
    if o.type == "LIGHT":
        p = o.matrix_world.translation; r = 1.6
        pts = [p + Vector((i, j, l)) * r for i in (-1, 1) for j in (-1, 1) for l in (-1, 1)]
    else:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    us, vs = [], []
    for p in pts:
        q = p + d * (max(0.0, p.z) / -d.z)
        for (w, z) in ((p, p.z), (q, 0.0)):
            x, y = w.x / M, -w.y / M
            us.append((x - y) * A); vs.append((x + y) * A * SE - z / M * CE)
    return (min(us), min(vs), max(us), max(vs))


def new_parts(before):
    """Adımda eklenen parçalar: imza (biçim, yer, yüzey) -> ekran kutusu."""
    bpy.context.view_layer.update()
    sun = next(o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN")
    d = (sun.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    out = {}
    for o in bpy.data.objects:
        if o in before or o.hide_render or o.type not in ("MESH", "LIGHT", "FONT", "CURVE") or (o.type == "MESH" and not o.data.vertices):
            continue
        h = [o.type, tuple(round(v, 3) for r in o.matrix_world for v in r)]
        if o.type == "MESH":
            v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v)
            mi = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", mi)
            h += [zlib.crc32(np.round(v, 3).tobytes()), zlib.crc32(mi.tobytes())]
        elif o.type == "LIGHT":
            h += [round(o.data.energy, 3), tuple(round(c, 3) for c in o.data.color)]
        else:
            h += [str(getattr(o.data, "body", "")), round(getattr(o.data, "bevel_depth", 0.0), 4)]
        h += [tuple(m.name if m else "" for m in getattr(o.data, "materials", []) or [])]
        h += [tuple((m.type, round(getattr(m, "width", 0.0), 4), round(getattr(m, "thickness", 0.0), 4)) for m in o.modifiers)]
        out[str(h)] = obj_box(o, d)
    return out


def fit_box(boxes, pad=16):
    """Kutuların birleşimi: görüşe kırpılmış, 4'ün katı."""
    X, Y, W, HH = VIEW
    x0, y0 = max(X, min(b[0] for b in boxes) - pad), max(Y, min(b[1] for b in boxes) - pad)
    x1, y1 = min(X + W, max(b[2] for b in boxes) + pad), min(Y + HH, max(b[3] for b in boxes) + pad)
    x0, y0 = X + math.floor((x0 - X) / 4) * 4, Y + math.floor((y0 - Y) / 4) * 4
    return (x0, y0, math.ceil((x1 - x0) / 4) * 4, math.ceil((y1 - y0) / 4) * 4)


def split_boxes(boxes, extra=9000.0):
    """Değişen parçaları az alan kaplayan birkaç kutuda toplar. extra: ayrı bir render'ın sabit bedeli (px²)."""
    X, Y, W, HH = VIEW
    R = [fit_box([b], 12) for b in boxes if b[2] > X and b[3] > Y and b[0] < X + W and b[1] < Y + HH]
    B = np.array([(x, y, x + w, y + h) for x, y, w, h in R], np.float64).reshape(-1, 4)
    while len(B) > 1:
        ar = (B[:, 2] - B[:, 0]) * (B[:, 3] - B[:, 1])
        lo = np.minimum(B[:, None, :2], B[None, :, :2]); hi = np.maximum(B[:, None, 2:], B[None, :, 2:])
        g = (hi - lo).prod(-1) - ar[:, None] - ar[None, :]
        g[np.triu_indices(len(B))] = np.inf          # j < i
        i, j = np.unravel_index(np.argmin(g), g.shape)
        if g[i, j] > extra:
            break
        u = np.concatenate([lo[i, j], hi[i, j]]); B = np.vstack([np.delete(B, (i, j), 0), u])
    R = [(x0, y0, x1 - x0, y1 - y0) for x0, y0, x1, y1 in B.tolist()]
    return R


def step_box(before, pad=16):
    """Sonradan eklenen bütün parçaların ve gölgelerinin ekran kutusu."""
    return fit_box(list(new_parts(before).values()), pad)


def fast():
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    sc.render.use_persistent_data = False
    sc.render.threads_mode = "AUTO"


def rotate_new(before):
    """apply_rotation() sonrasında eklenen köksüz nesneler aynı sahne köküne bağlanır."""
    root = bpy.data.objects["scene_root"]
    for o in list(bpy.data.objects):
        if o not in before and o.parent is None and o.type != "CAMERA":       # kamera köke bağlanırsa sahneyle döner
            o.parent = root
    bpy.context.view_layer.update()


fast()
if "preview" in only:
    H = camp.build(args.parts)
    if "step" in only:
        import train
        train.build(args.step, camp)
    light(); apply_rotation()
    setup_camera(*VIEW, args.scale)
    if args.crop:
        set_crop([float(v) for v in args.crop.split(",")])
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
    render(os.path.join(args.out, args.name or "prev") + ".jpg", args.samples)
    sys.exit()

if "sheet" in only:         # bütün adımların küçük önizlemesi (tek süreç)
    import train
    H = camp.build(args.parts); light(); apply_rotation(); setup_camera(*VIEW, args.scale)
    sc.render.use_persistent_data = True
    before = set(bpy.data.objects); set_crop([float(v) for v in args.crop.split(",")])
    sc.render.image_settings.file_format = "JPEG"
    for k in [int(v) for v in args.steps.split(",")]:
        camp.FXP[:] = []; train.PROPS[:] = []
        train.build(k, camp); rotate_new(before)
        render(os.path.join(args.out, "s%02d.jpg" % k), args.samples); clear_objs(before)
    sys.exit()

if "boxes" in only:         # render yok: her adımda değişen yerin büyüklüğü
    import train
    H = camp.build(args.parts); light(); apply_rotation(); setup_camera(*VIEW, args.scale)
    before = set(bpy.data.objects); prev = None
    for k in range(LAST + 1):
        camp.FXP[:] = []; train.PROPS[:] = []
        train.build(k, camp); rotate_new(before); q = new_parts(before)
        full = fit_box(list(q.values()))
        if prev is not None:
            ch = [q[i] for i in q if i not in prev] + [prev[i] for i in prev if i not in q]
            b = fit_box(ch); R = split_boxes(ch); ar = sum(r[2] * r[3] for r in R)
            print("DEGISEN", k, "parca", len(ch), "/", len(q), "tek kutu %.2f" % (b[2] * b[3] / (full[2] * full[3])), "bolunmus %.2f" % (ar / (full[2] * full[3])), "kutu", len(R), int(ar), flush=True)
        prev = q; clear_objs(before)
    sys.exit()

# ---- asıl üretim
H = camp.build("all")
base_fx = list(camp.FXP)
if "nav" in only:
    solid = nav_scan(H); cost = nav_cost(H)
    rows = ["".join("#" if solid[j, i] else str(cost[j, i]) for i in range(NW)) for j in range(NH)]
    json.dump({"cell": CELL, "x0": NX0, "y0": NY0, "w": NW, "h": NH, "rows": rows}, open(os.path.join(args.out, "_nav.json"), "w"))
    json.dump({"fx": base_fx, "spots": camp.spots(H), "lay": camp.LAY}, open(os.path.join(args.out, "_camp.json"), "w"), ensure_ascii=False)
    print("nav", int(solid.sum()), flush=True)
    if only == ["nav"]:
        sys.exit()
steps = [-1 if v == "L" else int(v) for v in args.steps.split(",") if v != ""]       # L: kalkış katmanı
# tren katmanlarının ızgarası sahne dönmeden taranır
import train
before = set(bpy.data.objects)
i0, j0, i1, j1 = 0, int((2.6 - NY0) / CELL), NW, int((9.4 - NY0) / CELL)
for k in steps:
    if k < 0 or os.path.exists(os.path.join(args.out, "_t%02d.json" % k)):
        continue
    camp.FXP[:] = []; train.PROPS[:] = []
    train.build(k, camp)
    sol = nav_scan(H, (i0, j0, i1, j1))
    cells = [int(j * NW + i) for j in range(j0, j1) for i in range(i0, i1) if sol[j, i]]
    json.dump({"fx": list(camp.FXP), "cells": cells, "work": train.work(k)}, open(os.path.join(args.out, "_t%02d.json" % k), "w"), ensure_ascii=False)
    print("tren", k, len(cells), flush=True)
    clear_objs(before)
light(); apply_rotation(); setup_camera(*VIEW, args.scale)
sc.render.image_settings.file_format = "PNG"
OUTF = lambda n: os.path.join(args.out, n)
if "base" in only and not os.path.exists(OUTF("base.png")):
    with Lock():
        render(OUTF("base.png"), int(args.samples * 1.4))
if "depth" in only and not os.path.exists(OUTF("base_d.png")):
    with Lock():
        render_depth("base_d", False, args.out); render_depth("ground", True, args.out)
before = set(bpy.data.objects)
sc.render.use_persistent_data = True       # durağan sahne bellekte kalır, adımlar arası yalnız tren eşitlenir


def px_box(box):
    S_ = args.scale
    return int(round((box[0] - VIEW[0]) * S_)), int(round((box[1] - VIEW[1]) * S_)), int(round(box[2] * S_)), int(round(box[3] * S_))


def whole(k):
    """Bitmiş bir adımın bütün görüntüsü (renk 0..1, derinlik 8 bit) ve kırpımı."""
    a = load_img(OUTF("base.png"))[..., :3].copy(); d = np.round(load_img(OUTF("base_d.png"))[..., :3] * 255).astype(np.uint8)
    X, Y, w, h = json.load(open(OUTF("_t%02d.json" % k)))["crop"]
    t = load_img(OUTF("t%02d.png" % k)); al = t[..., 3:4]
    a[Y:Y + h, X:X + w] = a[Y:Y + h, X:X + w] * (1 - al) + t[..., :3] * al
    d[Y:Y + h, X:X + w] = np.round(load_img(OUTF("t%02d_d.png" % k))[..., :3] * 255).astype(np.uint8)
    return a, d, [X, Y, w, h]


def paste_soft(a, r, X, Y, ramp=16.0):
    """r kutusunu a'ya kenarları yumuşatarak yerleştirir (görüş sınırındaki kenarlar sert kalır)."""
    h, w = r.shape[:2]; H_, W_ = a.shape[:2]; i, j = np.arange(w) + 0.5, np.arange(h) + 0.5; big = 1e9
    fx_ = np.minimum(i if X > 0 else big, (w - i) if X + w < W_ else big) / ramp; fy_ = np.minimum(j if Y > 0 else big, (h - j) if Y + h < H_ else big) / ramp
    m = np.clip(np.minimum(np.broadcast_to(fx_, (w,))[None, :], np.broadcast_to(fy_, (h,))[:, None]), 0, 1)[..., None]
    a[Y:Y + h, X:X + w] = a[Y:Y + h, X:X + w] * (1 - m) + r * m


def step_layer(k, name):
    """k. adımın farkı: saydam kenarlı renk katmanı + aynı kırpımda derinlik.
    Önceki adım hazırsa yalnız değişen parçaların (ve gölgelerinin) kutuları çizilip onun üstüne konur."""
    t0 = time.time(); prev = None
    if k > 0 and os.path.exists(OUTF("t%02d.png" % (k - 1))) and not args.full:
        camp.FXP[:] = []; train.PROPS[:] = []
        train.build(k - 1, camp); rotate_new(before); prev = new_parts(before); clear_objs(before)
    camp.FXP[:] = []; train.PROPS[:] = []
    train.build(k, camp); rotate_new(before); now = new_parts(before)
    if prev is None:
        A_, D_, reg = load_img(OUTF("base.png"))[..., :3].copy(), np.round(load_img(OUTF("base_d.png"))[..., :3] * 255).astype(np.uint8), None
        boxes = [fit_box(list(now.values()))]; dbox = boxes[0]
    else:
        A_, D_, reg = whole(k - 1)
        ch = [now[i] for i in now if i not in prev] + [prev[i] for i in prev if i not in now]
        boxes = split_boxes(ch); dbox = fit_box(ch)
    print("KUTU", k, "artimli" if prev is not None else "tam", len(boxes), int(sum(b[2] * b[3] for b in boxes)), flush=True)
    tmp = OUTF("_tmp_%s.png" % name)
    for b in boxes:
        set_crop(b); render(tmp, args.samples); r = load_img(tmp)[..., :3]; X, Y, w, h = px_box(b)
        if r.shape[:2] != (h, w):
            raise SystemExit("KIRPIM %s beklenen %s" % (r.shape, (h, w)))
        if prev is None:
            A_[Y:Y + h, X:X + w] = r
        else:
            paste_soft(A_, r, X, Y)
        os.remove(tmp)
    set_crop(dbox); render_depth("_tmpd_" + name, False, args.out)
    X, Y, w, h = px_box(dbox)
    D_[Y:Y + h, X:X + w] = np.round(load_img(OUTF("_tmpd_%s.png" % name))[..., :3] * 255).astype(np.uint8); os.remove(OUTF("_tmpd_%s.png" % name))
    R = [px_box(b) for b in boxes] + [px_box(dbox)] + ([reg] if reg else [])
    X, Y = min(r[0] for r in R), min(r[1] for r in R); w, h = max(r[0] + r[2] for r in R) - X, max(r[1] + r[3] for r in R) - Y
    a, d8 = A_[Y:Y + h, X:X + w], D_[Y:Y + h, X:X + w]
    b_ = load_img(OUTF("base.png"))[Y:Y + h, X:X + w, :3]
    bd = np.round(load_img(OUTF("base_d.png"))[Y:Y + h, X:X + w, :3] * 255).astype(np.uint8)
    dv = lambda q: q[..., 0].astype(np.int32) * 256 + q[..., 1]
    diff = blur(np.abs(a - b_).max(-1), 2) > 0.022
    diff |= np.abs(dv(d8) - dv(bd)) > 60
    m_ = blur(diff.astype(np.float32), 4) > 0.10
    al = np.clip(blur(blur(m_.astype(np.float32), 5) > 0.02, 5).astype(np.float32) * 1.15, 0, 1)
    ys, xs = np.where(al > 0.004)
    y0, y1 = max(0, ys.min() // 4 * 4), min(h, (ys.max() // 4 + 1) * 4); x0, x1 = max(0, xs.min() // 4 * 4), min(w, (xs.max() // 4 + 1) * 4)
    out = np.dstack([np.round(np.clip(a, 0, 1) * 255), np.round(al * 255)]).astype(np.uint8)[y0:y1, x0:x1]
    write_png8(OUTF(name + "_d.png"), np.ascontiguousarray(d8[y0:y1, x0:x1]))
    J = json.load(open(OUTF("_t%02d.json" % k))); J["crop"] = [int(X + x0), int(Y + y0), int(x1 - x0), int(y1 - y0)]
    json.dump(J, open(OUTF("_t%02d.json" % k), "w"), ensure_ascii=False)
    write_png8(OUTF(name + ".png"), out)         # en son: varlığı adımın bittiğini gösterir
    print("KATMAN", name, J["crop"], "toplam %.0fs" % (time.time() - t0), flush=True)
    clear_objs(before)


def loco_layer():
    """Kalkış katmanı: yalnız 24. adım treni; yer gölge yakalayıcı, gerisi gizli. Sonunda sahne eski haline döner.
    Son vagonun ekran dışında kalan ucu da çizilsin diye görüş soldan genişletilir (kırpım x'i eksi olabilir)."""
    global VIEW
    view0 = VIEW; VIEW = (VIEW[0] - 300.0, VIEW[1], VIEW[2] + 300.0, VIEW[3]); setup_camera(*VIEW, args.scale)
    camp.FXP[:] = []; train.PROPS[:] = []
    train.build(24, camp, with_props=False); rotate_new(before)
    hid = [o for o in before if not o.hide_render and (o.type in ("MESH", "CURVE", "FONT") and o.name != "terrain" or o.type == "LIGHT" and o.data.type != "SUN")]
    for o in hid:
        o.hide_render = True
    # gölge düz bir levhaya düşer: arazinin kendi kabartısı trenle birlikte kayan lekeler bırakır
    box = step_box(before)
    ter = bpy.data.objects["terrain"]; ter.hide_render = True
    from geo import Geo
    g = Geo("catcher", camp.MAT["dark"]); g.box(-4.0, camp.T1, 0.05, 90.0, 40.0, 0.04); g.flush(); rotate_new(before)
    cat = [o for o in bpy.data.objects if o not in before and o.name.startswith("catcher")]
    for o in cat:
        o.is_shadow_catcher = True
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"
    set_crop(box)
    render(OUTF("_loco.png"), args.samples)
    a = load_img(OUTF("_loco.png")); os.remove(OUTF("_loco.png"))
    # gölge levhasının çok hafif örtüsü atılır, kırpım kenarı yumuşatılır (tren kayarken kenar çizgisi görünmesin)
    hh, ww = a.shape[:2]; ed = 14.0 * args.scale
    fx_ = np.minimum(np.arange(ww) + 0.5, ww - np.arange(ww) - 0.5) / ed; fy_ = np.minimum(np.arange(hh) + 0.5, hh - np.arange(hh) - 0.5) / ed
    a = a.copy(); a[..., 3] = np.clip((a[..., 3] - 0.05) / 0.95, 0, 1) * np.clip(np.minimum(fx_[None, :], fy_[:, None]), 0, 1)
    for o in cat:
        o.hide_render = True
    render_depth("_loco_d", False, args.out)
    d = np.round(load_img(OUTF("_loco_d.png"))[..., :3] * 255).astype(np.uint8); os.remove(OUTF("_loco_d.png"))
    ys, xs = np.where(a[..., 3] > 0.02); h, w = a.shape[:2]
    y0, y1 = ys.min() // 4 * 4, min(h, (ys.max() // 4 + 1) * 4); x0, x1 = xs.min() // 4 * 4, min(w, (xs.max() // 4 + 1) * 4)
    write_png8(OUTF("loco.png"), np.ascontiguousarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)[y0:y1, x0:x1]))
    write_png8(OUTF("loco_d.png"), np.ascontiguousarray(d[y0:y1, x0:x1]))
    VIEW = view0; setup_camera(*VIEW, args.scale)
    X, Y = int(round((box[0] - VIEW[0]) * args.scale)), int(round((box[1] - VIEW[1]) * args.scale))
    json.dump({"crop": [X + int(x0), Y + int(y0), int(x1 - x0), int(y1 - y0)], "y": camp.T1, "rail_z": train.RZ, "chimney": [8.75, camp.T1, train.RZ + train.ZB + train.RB + 0.62],
               "cocks": [8.7, camp.T1 + 1.2, train.RZ + 0.5], "valve": [3.7, camp.T1, train.RZ + train.ZB + 1.2]}, open(OUTF("loco.json"), "w"))
    print("KATMAN loco", flush=True)
    for o in hid:
        o.hide_render = False
    ter.hide_render = False
    sc.render.film_transparent = False; sc.render.image_settings.color_mode = "RGB"
    clear_objs(before)


for k in steps:
    if k < 0:
        if not os.path.exists(OUTF("loco.png")):
            with Lock():
                loco_layer()
    elif "step" in only and not os.path.exists(OUTF("t%02d.png" % k)):
        with Lock():
            step_layer(k, "t%02d" % k)
