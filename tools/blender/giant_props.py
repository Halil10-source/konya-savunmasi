"""Devlerin sahaya düşen parçaları: vinç kancası, zincir (döşenen şerit), kopan hoparlör -> assets/fx/{hook,chain,horn}.png
Çalıştır: build_humans.py --sheets --props --out KLASÖR (oyun pikselinin iki katı çözünürlük)."""


def _dup(objs, M):
    """Nesnelerin son hâli, M ile taşınmış yeni nesneler olarak."""
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        n = bpy.data.objects.new("prop", me); n.matrix_world = M @ (Matrix() if o.parent is None and "hk" in o.name else o.matrix_world)
        sc.collection.objects.link(n); out.append(n)
    return out


def _shot(objs, W, H, ppm, center, path):
    """Kamera düzleminde W x H piksel; center: karenin ortası (kamera ekseninde metre)."""
    rot = Matrix((cam_x, cam_y, cam_z)).transposed()
    cam.data.ortho_scale = max(W, H) / ppm; cam.data.sensor_fit = "AUTO"; cam.data.clip_end = 200
    cam.matrix_world = Matrix.Translation(cam_z * 60.0 + cam_x * center[0] + cam_y * center[1]) @ rot.to_4x4()
    sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
    keep = set(objs)
    old = {o: o.hide_render for o in sc.objects if o.type in ("MESH", "CURVE", "EMPTY", "ARMATURE") and o not in keep}
    for o in old:
        o.hide_render = True
    pass_setup("color", 64)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o, h in old.items():
        o.hide_render = h
    for o in objs:
        bpy.data.objects.remove(o)


def _span(objs, ax):
    v = [(o.matrix_world @ p.co).dot(ax) for o in objs for p in o.data.vertices]
    return min(v), max(v)


PPM = 80.0
FLAT = Matrix((cam_z, cam_y, -cam_x)).transposed().to_4x4()      # parçanın -Z'si ekranda sağa, yan yüzü kameraya
ch = Char2("boss_hook", SPECS["boss_hook"])
s_ = SPECS["boss_hook"].get("scale", 1.0) * 1.32
S_ = Matrix.Diagonal((s_, s_, s_, 1))
for o in list(ch.hk) + list(ch.swing):
    o.hide_render = False; o.matrix_world = Matrix()
bpy.context.view_layer.update()
obs = _dup(ch.hk, FLAT @ S_)
x0, x1 = _span(obs, cam_x); y0, y1 = _span(obs, cam_y)
W = int(math.ceil((x1 - x0) * PPM)) + 6; H = 2 * int(math.ceil(max(-y0, y1) * PPM)) + 6
_shot(obs, W, H, PPM, ((x0 + x1) / 2, 0.0), os.path.join(args.out, "hook.png"))
print("HOOK", W, H, "%.3f %.3f %.3f %.3f" % (x0, x1, y0, y1), flush=True)
# zincir: iki halkalık adım, yatayda dikişsiz
st = 0.052 * s_; n_ = 8
obs = []
for i in range(-2, n_ + 2):
    obs += _dup([ch.swing[i % 2]], FLAT @ Matrix.Translation((0, 0, -st * i)) @ S_)
W = 64; ppm = W / (st * n_)
_shot(obs, W, 16, ppm, (st * n_ / 2 + 0.03 * s_, 0.0), os.path.join(args.out, "chain.png"))
print("CHAIN", W, 16, "ppm %.1f, kalınlık %.3f m" % (ppm, 16 / ppm), flush=True)
for o in list(ch.objs):
    o.hide_render = True
c2 = Char2("boss_horn", SPECS["boss_horn"])
hs = [o for o in c2.objs if o.get("code", 0) == 243]
bpy.context.view_layer.update()
raw = _dup(hs, Matrix())
P_ = np.array([(o.matrix_world @ p.co)[:] for o in raw for p in o.data.vertices])
c_ = P_.mean(0); u_, sv_, vt_ = np.linalg.svd(P_ - c_, full_matrices=False)
print("HORN n", len(raw), "genişlikler", (P_ - c_).dot(vt_.T).ptp(0) if hasattr(P_, "ptp") else np.ptp((P_ - c_).dot(vt_.T), 0), flush=True)
# hoparlör: eksen (en uzun yön) ekranda sağa, ağzı biraz kameraya dönük
a_ = Vector(vt_[0]); wide = [(Vector(p) - Vector(c_)).cross(a_).length * (1 if (Vector(p) - Vector(c_)).dot(a_) > 0 else -1) for p in P_]
if sum(sorted(wide)[-20:]) < -sum(sorted(wide)[:20]):      # ağız geniş olan uçta
    a_ = -a_
b_ = a_.orthogonal().normalized(); d_ = a_.cross(b_)
B_ = Matrix((a_, b_, d_)).to_4x4()                          # hoparlör -> kendi ekseni x
tx = (cam_x * math.cos(0.6) + cam_z * math.sin(0.6)); ty = cam_y; tz = tx.cross(ty)
F_ = Matrix((tx, ty, tz)).transposed().to_4x4()
k_ = SPECS["boss_horn"].get("scale", 1.0)
obs = _dup(hs, F_ @ Matrix.Diagonal((k_, k_, k_, 1)) @ B_ @ Matrix.Translation(-Vector(c_)))
x0, x1 = _span(obs, cam_x); y0, y1 = _span(obs, cam_y)
W = int(math.ceil((x1 - x0) * PPM)) + 6; H = int(math.ceil((y1 - y0) * PPM)) + 6
_shot(obs, W, H, PPM, ((x0 + x1) / 2, (y0 + y1) / 2), os.path.join(args.out, "horn.png"))
print("HORN", W, H, flush=True)
