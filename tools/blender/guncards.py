"""Silahhane kartlarındaki silah resimleri: assets/ui/guns/<silah>.png (392x132, saydam).
Yandan hafif dörtte üç açı. Gövdeler gerçek profil kesitinden çıkarılır; kenarlarda çıplak metal, oluklarda kir.
Oyundaki tasarımlarla aynı aile (build_humans.py GUNS), yakın plan için ayrıca ayrıntılı.
  python guncards.py --out assets/ui/guns [--only rifle,smg] [--samples 48]"""
import argparse, math, os, random
import bpy
from mathutils import Vector, Matrix

ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--only", default=""); ap.add_argument("--samples", type=int, default=48)
args = ap.parse_args()
W, H, SS = 392, 132, 2
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = args.samples; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
sc.render.film_transparent = True; sc.render.resolution_x = W * SS; sc.render.resolution_y = H * SS
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.9

# ------------------------------------------------------------------ malzemeler
M = {}


def mat(name, col, rough, metal, edge=None, edge_k=1.0, grain=None, dirt=0.5, bump=0.12, scale=60.0, coat=0.0):
    """edge: köşede açığa çıkan renk; grain: ahşap damarı (koyu renk)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); tc = N.new("ShaderNodeTexCoord")
    def noise(sc_, det=5.0, vec=None, rough_=0.6):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc_; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rough_
        L.new(vec or tc.outputs["Object"], n.inputs["Vector"]); return n.outputs["Fac"]
    def math_(op, a, c=None, d=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, c, d)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    def ss(x, a, c):
        n = N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; L.new(x, n.inputs["Value"])
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = c; return n.outputs[0]
    def mix(f, a, c):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"
        fs, A_, B_ = n.inputs[0], n.inputs[6], n.inputs[7]
        L.new(f, fs) if not isinstance(f, (int, float)) else setattr(fs, "default_value", f)
        for q, s_ in ((a, A_), (c, B_)):
            if isinstance(q, tuple): s_.default_value = (*q, 1)
            else: L.new(q, s_)
        return n.outputs[2]
    c = tuple(col)
    fine = noise(scale, 6.0); big = noise(scale * 0.18, 4.0)
    h = fine
    base = mix(math_("MULTIPLY", big, 0.55), c, tuple(q * 0.55 for q in c))
    if grain:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 16.0, 16.0); L.new(tc.outputs["Object"], mp.inputs["Vector"])
        w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"; w.inputs["Scale"].default_value = 1.9; w.inputs["Distortion"].default_value = 7.0
        w.inputs["Detail"].default_value = 5.0; w.inputs["Detail Scale"].default_value = 1.6; L.new(mp.outputs[0], w.inputs["Vector"])
        g = w.outputs["Fac"]
        pore = noise(9.0, 8.0, mp.outputs[0])
        base = mix(math_("MULTIPLY", g, 0.75), c, tuple(grain)); base = mix(math_("MULTIPLY", ss(pore, 0.55, 0.75), 0.6), base, tuple(q * 0.45 for q in grain))
        h = math_("ADD", math_("MULTIPLY", g, 0.5), pore)
    if edge:
        bv = N.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = 0.0032
        dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L.new(bv.outputs[0], dt.inputs[0]); L.new(geo.outputs["Normal"], dt.inputs[1])
        e = math_("SUBTRACT", 1.0, dt.outputs["Value"])
        e = math_("MULTIPLY", ss(math_("ADD", math_("MULTIPLY", e, 4.2), math_("MULTIPLY", math_("SUBTRACT", fine, 0.5), 1.1)), 0.12, 0.40), edge_k, clamp=True)
        # serpme çizik ve dökülme
        chip = ss(noise(scale * 1.3, 8.0, None, 0.78), 0.605, 0.655)
        e = math_("MAXIMUM", e, math_("MULTIPLY", chip, 0.55 * edge_k))
        base = mix(e, base, tuple(edge))
        r_ = math_("ADD", rough, math_("MULTIPLY", math_("SUBTRACT", fine, 0.5), 0.35)); r_ = math_("SUBTRACT", r_, math_("MULTIPLY", e, 0.12 if metal > 0.4 else -0.1), clamp=True)
        L.new(r_, b.inputs["Roughness"])
    else:
        L.new(math_("ADD", rough, math_("MULTIPLY", math_("SUBTRACT", fine, 0.5), 0.3), clamp=True), b.inputs["Roughness"])
    if dirt:
        ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 6; ao.inputs["Distance"].default_value = 0.022
        dk = math_("MULTIPLY", math_("SUBTRACT", 1.0, ss(ao.outputs["AO"], 0.35, 0.95)), dirt)
        base = mix(dk, base, (0.028, 0.021, 0.014))
        rust = math_("MULTIPLY", ss(big, 0.50, 0.68), 0.7 * dirt if metal > 0.4 else 0.0)
        base = mix(rust, base, (0.15, 0.062, 0.022))
    L.new(base, b.inputs["Base Color"]); b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.25
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.0012
    L.new(h, bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    M[name] = m


mat("steel", (0.045, 0.047, 0.052), 0.40, 0.85, edge=(0.42, 0.40, 0.37))
mat("worn", (0.16, 0.155, 0.145), 0.42, 0.9, edge=(0.55, 0.52, 0.48))
mat("paint", (0.058, 0.064, 0.036), 0.66, 0.42, edge=(0.23, 0.205, 0.175), edge_k=1.0, dirt=0.9, scale=45.0)
mat("poly", (0.022, 0.022, 0.023), 0.55, 0.0, edge=(0.075, 0.073, 0.07), edge_k=0.8, bump=0.35, scale=140.0)
mat("wood", (0.118, 0.046, 0.017), 0.46, 0.0, edge=(0.27, 0.155, 0.078), edge_k=0.85, grain=(0.030, 0.0105, 0.004), dirt=0.85, coat=0.18)
mat("wood2", (0.105, 0.058, 0.028), 0.62, 0.0, edge=(0.24, 0.155, 0.09), edge_k=0.95, grain=(0.030, 0.015, 0.007), dirt=0.85)
mat("brass", (0.52, 0.33, 0.10), 0.32, 1.0, edge=(0.75, 0.55, 0.25))
mat("red", (0.32, 0.022, 0.014), 0.5, 0.0, edge=(0.4, 0.14, 0.1), edge_k=0.5)
mat("cloth", (0.105, 0.088, 0.058), 0.95, 0.0, dirt=0.8, bump=0.9, scale=220.0)
mat("tape", (0.012, 0.012, 0.012), 0.6, 0.0, dirt=0.2, bump=0.3, scale=90.0)
mat("tank", (0.135, 0.020, 0.011), 0.55, 0.45, edge=(0.17, 0.11, 0.075), edge_k=1.0, dirt=1.0, scale=26.0)
mat("glass", (0.02, 0.05, 0.09), 0.04, 0.2, dirt=0.0, bump=0.0, coat=1.0)
mat("bore", (0.002, 0.002, 0.002), 1.0, 0.0, dirt=0.0, bump=0.0)

PARTS = []


def _ob(me, mt):
    ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob); me.materials.append(M[mt]); PARTS.append(ob); return ob


def _round(pts):
    """(x, z[, yarıçap]) köşe listesi -> yuvarlatılmış çokgen"""
    n = len(pts); out = []
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0.0
        c = Vector(p[:2])
        if r <= 0: out.append(c); continue
        a = Vector(pts[i - 1][:2]) - c; b = Vector(pts[(i + 1) % n][:2]) - c
        t = min(r, a.length * 0.49, b.length * 0.49); a = c + a.normalized() * t; b = c + b.normalized() * t
        for k in range(7):
            u = k / 6; out.append(a * (1 - u) ** 2 + c * 2 * u * (1 - u) + b * u * u)
    return out


def prof(pts, yh, mt, bevel=0.0035, y=0.0, seg=3):
    """Yan kesitten gövde: x ileri, z yukarı; yh yarım kalınlık."""
    q = _round(pts); n = len(q)
    if sum(q[i - 1].x * q[i].y - q[i].x * q[i - 1].y for i in range(n)) < 0: q.reverse()
    V = [(p.x, y - yh, p.y) for p in q] + [(p.x, y + yh, p.y) for p in q]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new("p"); me.from_pydata(V, [], F); me.update(); ob = _ob(me, mt)
    if bevel:
        m = ob.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(35); m.use_clamp_overlap = True
        m.harden_normals = False
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    w = ob.modifiers.new("w", "WEIGHTED_NORMAL"); w.keep_sharp = False
    return ob


def box(x0, x1, z0, z1, yh, mt, bevel=0.0025, y=0.0):
    return prof([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], yh, mt, bevel, y)


def lathe(prs, mt, z=0.0, y=0.0, n=40, axis="x", at=0.0):
    """(boy, yarıçap) kesitinden dönel parça"""
    V = []; F = []; k = len(prs)
    for i in range(n):
        a = 2 * math.pi * i / n
        for x, r in prs: V.append((x, r * math.cos(a), r * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        for q in range(k - 1): F.append((i * k + q, j * k + q, j * k + q + 1, i * k + q + 1))
    F.append(tuple(i * k for i in range(n))[::-1]); F.append(tuple(i * k + k - 1 for i in range(n)))
    me = bpy.data.meshes.new("l"); me.from_pydata(V, [], F); me.update(); ob = _ob(me, mt)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    m = ob.modifiers.new("e", "EDGE_SPLIT"); m.split_angle = math.radians(32)
    if axis == "z": ob.matrix_world = Matrix.Translation((at, y, z)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    elif axis == "y": ob.matrix_world = Matrix.Translation((at, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    else: ob.matrix_world = Matrix.Translation((0, y, z))
    return ob


def tube(x0, x1, z, r, mt, y=0.0, lip=0.0):
    ob = lathe([(x0, r), (x1, r)], mt, z, y)
    return ob


def wire(pts, r, mt, y=0.0):
    cu = bpy.data.curves.new("w", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
    for p, q in zip(sp.points, pts): p.co = (q[0], (q[2] if len(q) > 2 else 0.0) + y, q[1], 1)
    ob = bpy.data.objects.new("w", cu); sc.collection.objects.link(ob); cu.materials.append(M[mt]); PARTS.append(ob); return ob


def pins(L_, yh, r=0.0035, mt="worn"):
    for x, z in L_: lathe([(-yh - 0.0015, r * 0.8), (-yh - 0.0008, r), (yh, r)], mt, z=z, axis="y", at=x, n=16)


def guard(x0, x1, z0, z1, t=0.0042):
    """tetik korkuluğu + tetik"""
    prof([(x0, z0), (x0, z1, 0.02), (x1, z1, 0.022), (x1, z0), (x1 - t, z0), (x1 - t, z1 + t, 0.018), (x0 + t, z1 + t, 0.016), (x0 + t, z0)], 0.0075, "steel", 0.0012)
    xm = x0 + (x1 - x0) * 0.45
    prof([(xm - 0.004, z0), (xm + 0.006, z0), (xm + 0.007, z0 - 0.012, 0.006), (xm + 0.013, z1 + 0.010), (xm + 0.008, z1 + 0.009), (xm, z0 - 0.014, 0.006)], 0.0035, "worn", 0.001)


def wrap(x0, x1, z0, z1, yh, mt="cloth", n=5, tilt=0.35):
    """üst üste binen bez/bant sargısı"""
    w = (x1 - x0) / n; r = random.Random(int(x0 * 1e4))
    for i in range(n):
        a = x0 + i * w; o = r.uniform(0.0004, 0.0024); s = tilt * (z1 - z0)
        prof([(a - 0.002, z0 - o), (a + w * 1.25, z0 - o), (a + w * 1.25 + s, z1 + o), (a + s - 0.002, z1 + o)], yh + o, mt, 0.0035)


# ------------------------------------------------------------------ silahlar (x: namlu +, z: yukarı)
def rifle():
    prof([(-0.02, -0.022), (0.255, -0.022), (0.255, 0.012), (0.24, 0.018), (-0.02, 0.018)], 0.0165, "steel")
    prof([(-0.018, 0.016), (0.215, 0.016), (0.215, 0.036, 0.008), (0.19, 0.043, 0.01), (0.01, 0.043, 0.02), (-0.018, 0.028, 0.01)], 0.0155, "steel", 0.006)
    for x in (0.03, 0.062, 0.094, 0.126, 0.158): box(x, x + 0.006, 0.028, 0.0445, 0.0145, "steel", 0.002)
    box(0.205, 0.262, 0.018, 0.046, 0.013, "steel"); prof([(0.196, 0.046), (0.262, 0.046), (0.262, 0.052), (0.206, 0.062, 0.004), (0.198, 0.062)], 0.008, "steel", 0.0015)
    prof([(0.09, 0.005), (0.205, 0.005), (0.205, 0.012), (0.16, 0.013), (0.09, 0.013)], 0.0008, "bore", 0, y=-0.0165)
    prof([(0.075, 0.006), (0.09, 0.006), (0.09, 0.014), (0.075, 0.014)], 0.012, "worn", 0.002, y=-0.022)
    prof([(0.0, 0.0), (0.085, -0.004), (0.10, -0.010, 0.004), (0.085, -0.012), (0.0, -0.010, 0.004)], 0.0015, "worn", 0.0008, y=-0.0185)
    lathe([(0, 0.006), (0.003, 0.006)], "worn", z=-0.004, axis="y", at=0.004, y=-0.021, n=20)
    # ahşap el kundağı, gaz borusu
    prof([(0.262, -0.024, 0.006), (0.40, -0.022, 0.01), (0.415, -0.012), (0.415, 0.012), (0.262, 0.014)], 0.0185, "wood", 0.009, seg=5)
    prof([(0.268, 0.020), (0.405, 0.020), (0.405, 0.040, 0.006), (0.30, 0.044, 0.02), (0.268, 0.042, 0.004)], 0.0155, "wood", 0.009, seg=5)
    for x in (0.31, 0.345, 0.38): box(x, x + 0.018, -0.0065, -0.002, 0.0192, "bore", 0.001)
    box(0.412, 0.436, -0.018, 0.034, 0.0165, "steel")
    tube(0.40, 0.60, 0.004, 0.0085, "steel"); tube(0.43, 0.515, 0.031, 0.0085, "steel")
    prof([(0.497, 0.0), (0.53, 0.0), (0.53, 0.018), (0.515, 0.040), (0.497, 0.040)], 0.0105, "steel")
    prof([(0.585, -0.008), (0.622, -0.008), (0.618, 0.03), (0.612, 0.062, 0.005), (0.594, 0.062, 0.005), (0.590, 0.03)], 0.010, "steel"); lathe([(0, 0.0125), (0.010, 0.0125)], "steel", z=0.056, y=0, at=0, n=24).matrix_world = Matrix.Translation((0.598, 0, 0.056))
    tube(0.62, 0.655, 0.004, 0.0085, "steel"); lathe([(0.652, 0.0115), (0.70, 0.0125), (0.703, 0.011)], "worn", z=0.004); lathe([(0.7032, 0.006), (0.7036, 0.006)], "bore", z=0.004)
    for x in (0.664, 0.680): box(x, x + 0.006, 0.0, 0.009, 0.0128, "bore", 0.0005)
    tube(0.41, 0.605, -0.012, 0.0028, "worn")
    # şarjör: kavisli, kaburgalı
    c = [(0.150, -0.022), (0.212, -0.022), (0.222, -0.075), (0.243, -0.128), (0.272, -0.176), (0.222, -0.206), (0.186, -0.150), (0.163, -0.090)]
    prof([(0.150, -0.02), (0.212, -0.02), (0.219, -0.075, 0.03), (0.242, -0.130, 0.03), (0.276, -0.178), (0.226, -0.208), (0.184, -0.146, 0.04), (0.160, -0.085, 0.04)], 0.0125, "worn", 0.003)
    for k in (0.28, 0.5, 0.72):
        a = [Vector(c[0]).lerp(Vector(c[1]), k), Vector(c[7]).lerp(Vector(c[2]), k), Vector(c[6]).lerp(Vector(c[3]), k), Vector(c[5]).lerp(Vector(c[4]), k)]
        wire([(p.x, p.y) for p in a], 0.0028, "worn", y=-0.0118)
    prof([(0.219, -0.200), (0.279, -0.166), (0.283, -0.174), (0.224, -0.213)], 0.0145, "steel", 0.002)
    guard(0.075, 0.147, -0.022, -0.058)
    prof([(0.022, -0.020), (0.062, -0.020), (0.052, -0.045, 0.01), (0.028, -0.108, 0.008), (-0.006, -0.100, 0.008), (0.010, -0.050, 0.02)], 0.0145, "wood", 0.007, seg=5)
    # dipçik
    prof([(-0.018, 0.016), (-0.018, -0.020), (-0.10, -0.040, 0.03), (-0.262, -0.098, 0.006), (-0.270, 0.004, 0.006), (-0.09, 0.014, 0.04)], 0.017, "wood", 0.009, seg=5)
    prof([(-0.262, -0.100), (-0.272, -0.098), (-0.280, 0.006), (-0.270, 0.006)], 0.0165, "steel", 0.002)
    wrap(-0.175, -0.10, -0.056, 0.010, 0.0178, n=6, tilt=-0.1)
    wire([(-0.21, -0.085, -0.018), (-0.12, -0.115, -0.024), (0.05, -0.150, -0.03), (0.24, -0.120, -0.03), (0.38, -0.055, -0.022), (0.424, -0.020, -0.018)], 0.0038, "cloth")
    pins([(0.03, -0.012), (0.066, -0.013), (0.235, -0.012), (0.245, 0.006)], 0.0165)


def shotgun():
    prof([(-0.03, -0.028), (0.175, -0.028), (0.185, -0.018, 0.006), (0.185, 0.030), (0.03, 0.030), (-0.03, 0.010, 0.03)], 0.0175, "steel", 0.005)
    prof([(0.065, 0.002), (0.155, 0.002), (0.155, 0.018), (0.065, 0.018)], 0.0006, "worn", 0, y=-0.0178)
    tube(0.18, 0.70, 0.018, 0.0118, "steel"); lathe([(0.7001, 0.0088), (0.7006, 0.0088)], "bore", z=0.018)
    tube(0.18, 0.575, -0.010, 0.0118, "steel"); lathe([(0.572, 0.0135), (0.60, 0.0135), (0.606, 0.011), (0.612, 0.004)], "worn", z=-0.010)
    prof([(0.55, -0.024), (0.572, -0.024), (0.572, 0.032), (0.55, 0.032)], 0.0145, "steel", 0.004)
    lathe([(0, 0.0022), (0.007, 0.003), (0.010, 0.001)], "brass", z=0.030, axis="z", at=0.685, n=16)
    # pompa: oluklu ahşap
    prof([(0.30, -0.032, 0.010), (0.47, -0.032, 0.012), (0.478, 0.006, 0.006), (0.292, 0.006, 0.006)], 0.0215, "wood", 0.010, seg=5)
    for i in range(9): box(0.318 + i * 0.016, 0.323 + i * 0.016, -0.030, 0.002, 0.0222, "bore", 0.001)
    prof([(-0.028, 0.012), (-0.03, -0.028), (-0.05, -0.030), (-0.085, -0.085, 0.02), (-0.118, -0.088, 0.015), (-0.115, -0.052, 0.03), (-0.355, -0.125, 0.006), (-0.362, -0.004, 0.006), (-0.12, 0.004, 0.08)], 0.018, "wood", 0.010, seg=5)
    prof([(-0.354, -0.127), (-0.372, -0.124), (-0.380, -0.002), (-0.361, -0.002)], 0.0175, "poly", 0.004)
    guard(-0.012, 0.072, -0.028, -0.066)
    # gövde yanında fişeklik
    box(0.018, 0.166, -0.022, -0.004, 0.0015, "cloth", 0.001, y=-0.019)
    for i in range(6):
        x = 0.030 + i * 0.0245
        lathe([(-0.030, 0.0088), (0.012, 0.0088)], "red", z=0.0, axis="z", at=x, y=-0.028, n=24); lathe([(-0.042, 0.0098), (-0.039, 0.0098), (-0.0385, 0.009), (-0.029, 0.009)], "brass", z=0.0, axis="z", at=x, y=-0.028, n=24)
    box(0.018, 0.166, -0.017, -0.006, 0.0014, "cloth", 0.001, y=-0.0375)
    wrap(-0.245, -0.165, -0.088, 0.000, 0.0185, "tape", 5, -0.05)
    pins([(0.0, -0.016), (0.165, -0.016)], 0.0175)


def smg():
    tube(-0.085, 0.175, 0.012, 0.0195, "steel"); lathe([(-0.096, 0.012), (-0.092, 0.0195), (-0.084, 0.0205), (-0.078, 0.0205)], "worn", z=0.012)
    prof([(-0.07, -0.028), (0.125, -0.028), (0.135, -0.010), (0.135, 0.010), (-0.07, 0.010)], 0.0165, "steel", 0.003)
    box(0.02, 0.10, 0.012, 0.024, 0.0006, "bore", 0, y=-0.0192); box(-0.06, 0.02, 0.016, 0.022, 0.0006, "bore", 0, y=-0.0196)
    lathe([(0, 0.0045), (0.018, 0.0045), (0.020, 0.0065), (0.028, 0.0065)], "worn", z=0.019, axis="y", at=-0.01, y=-0.046, n=20)
    # delikli namlu kılıfı
    tube(0.17, 0.315, 0.012, 0.0175, "steel"); lathe([(0.312, 0.0195), (0.322, 0.0195)], "worn", z=0.012); lathe([(0.32, 0.0085), (0.365, 0.0085), (0.368, 0.0075)], "worn", z=0.012); lathe([(0.3682, 0.005), (0.3686, 0.005)], "bore", z=0.012)
    for i in range(6):
        for zz, yy in ((0.012, -0.0177), (0.0255, -0.0113), (-0.0015, -0.0113)): lathe([(0, 0.0045), (0.0008, 0.0045)], "bore", z=zz, axis="y", at=0.19 + i * 0.021 + (0.0105 if zz != 0.012 else 0), y=yy - 0.0009, n=16)
    prof([(0.296, 0.028), (0.306, 0.028), (0.304, 0.050, 0.003), (0.298, 0.050, 0.003)], 0.003, "steel", 0.001); prof([(-0.052, 0.030), (-0.024, 0.030), (-0.030, 0.048, 0.003), (-0.046, 0.048, 0.003)], 0.008, "steel", 0.0015)
    # şarjör yuvası ve düz şarjör
    prof([(0.092, -0.010), (0.140, -0.010), (0.138, -0.062), (0.090, -0.062)], 0.0155, "steel", 0.003)
    prof([(0.096, -0.060), (0.133, -0.060), (0.128, -0.232), (0.091, -0.232)], 0.0115, "worn", 0.003); prof([(0.088, -0.228), (0.131, -0.228), (0.131, -0.238), (0.088, -0.238)], 0.0135, "steel", 0.002)
    for k in range(5): lathe([(0, 0.0032), (0.0006, 0.0032)], "bore", z=-0.085 - k * 0.028, axis="y", at=0.111 - k * 0.0008, y=-0.0122, n=14)
    wrap(0.088, 0.128, -0.168, -0.128, 0.0125, "tape", 2, 0.0)
    guard(0.0, 0.074, -0.028, -0.064)
    prof([(-0.052, -0.026), (-0.008, -0.026), (-0.016, -0.050, 0.01), (-0.034, -0.116, 0.008), (-0.070, -0.108, 0.008), (-0.058, -0.056, 0.02)], 0.0145, "poly", 0.006)
    for k in range(6): box(-0.060 - k * 0.0022, -0.024 - k * 0.0022, -0.058 - k * 0.008, -0.0555 - k * 0.008, 0.0150, "poly", 0.0008)
    # tel dipçik
    for y in (-0.014, 0.014):
        wire([(-0.09, 0.004, y), (-0.12, 0.004, y), (-0.24, -0.002, y), (-0.325, -0.006, y), (-0.333, -0.010, y)], 0.0042, "steel")
        wire([(-0.075, -0.024, y), (-0.12, -0.028, y), (-0.26, -0.060, y), (-0.325, -0.082, y), (-0.333, -0.084, y)], 0.0042, "steel")
    prof([(-0.328, -0.096, 0.006), (-0.344, -0.094, 0.006), (-0.346, 0.010, 0.006), (-0.330, 0.010, 0.006)], 0.020, "poly", 0.004)
    wrap(-0.24, -0.15, -0.006, 0.010, 0.0185, "cloth", 6, 0.0)
    pins([(-0.055, -0.016), (0.012, -0.016), (0.082, -0.018)], 0.0165)


def sniper():
    # tek parça ceviz kundak
    prof([(0.50, -0.030, 0.012), (0.515, -0.012, 0.01), (0.49, 0.000), (-0.045, 0.000), (-0.07, -0.004, 0.02), (-0.105, -0.022, 0.03), (-0.135, -0.014, 0.02), (-0.16, 0.026, 0.02), (-0.33, 0.026, 0.02), (-0.355, 0.004, 0.02), (-0.41, 0.002, 0.005),
          (-0.405, -0.132, 0.006), (-0.36, -0.130, 0.02), (-0.20, -0.075, 0.05), (-0.135, -0.105, 0.03), (-0.095, -0.098, 0.02), (-0.070, -0.045, 0.03), (0.06, -0.044, 0.02), (0.20, -0.036, 0.03)], 0.020, "wood", 0.010, seg=5)
    prof([(-0.404, -0.134), (-0.424, -0.130), (-0.428, 0.002), (-0.409, 0.002)], 0.0195, "poly", 0.004)
    prof([(-0.06, -0.006), (0.175, -0.006), (0.185, 0.004), (0.185, 0.022, 0.006), (-0.04, 0.022, 0.01), (-0.06, 0.012, 0.01)], 0.0165, "steel", 0.006)
    lathe([(0.18, 0.0135), (0.24, 0.0125), (0.34, 0.0100), (0.76, 0.0085)], "steel", z=0.010); lathe([(0.75, 0.0125), (0.82, 0.0125), (0.823, 0.0105)], "worn", z=0.010); lathe([(0.8232, 0.0055), (0.8236, 0.0055)], "bore", z=0.010)
    for x in (0.763, 0.782, 0.801): box(x, x + 0.007, 0.004, 0.016, 0.0128, "bore", 0.0005)
    # sürgü
    tube(-0.085, -0.02, 0.010, 0.0085, "worn"); lathe([(-0.098, 0.004), (-0.094, 0.0085), (-0.084, 0.0085)], "worn", z=0.010)
    wire([(-0.035, 0.008, -0.014), (-0.036, -0.004, -0.030), (-0.040, -0.022, -0.044), (-0.042, -0.032, -0.050)], 0.0048, "worn")
    s = bpy.data.meshes.new("s"); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.0105); bm.to_mesh(s); s.polygons.foreach_set("use_smooth", [True] * len(s.polygons)); _ob(s, "worn").matrix_world = Matrix.Translation((-0.043, -0.052, -0.037))
    # dürbün
    lathe([(-0.10, 0.0185), (-0.095, 0.0205), (-0.045, 0.0205), (-0.02, 0.0135), (0.115, 0.0135), (0.15, 0.022), (0.205, 0.024), (0.212, 0.0225)], "steel", z=0.062); lathe([(-0.1012, 0.016), (-0.1006, 0.016)], "glass", z=0.062); lathe([(0.2122, 0.020), (0.2128, 0.020)], "glass", z=0.062)
    lathe([(0, 0.0125), (0.018, 0.0125), (0.020, 0.0115)], "steel", z=0.072, axis="z", at=0.045, n=28); lathe([(0, 0.0115), (0.014, 0.0115)], "steel", z=0.062, axis="y", at=0.045, y=-0.027, n=28)
    for x in (0.0, 0.092): box(x, x + 0.016, 0.018, 0.062, 0.010, "steel", 0.002); lathe([(x - 0.001, 0.0165), (x + 0.017, 0.0165)], "steel", z=0.062)
    wrap(0.118, 0.198, 0.040, 0.086, 0.0245, "cloth", 5, 0.0)
    guard(-0.045, 0.028, -0.042, -0.076); prof([(0.035, -0.040), (0.11, -0.038), (0.108, -0.062, 0.004), (0.038, -0.066, 0.004)], 0.0125, "steel", 0.003)
    # çatal ayak (katlı)
    for y in (-0.013, 0.013): wire([(0.47, -0.036, y), (0.40, -0.046, y * 1.2), (0.25, -0.062, y * 1.5)], 0.0052, "steel"); lathe([(0.228, 0.0075), (0.252, 0.0075)], "poly", z=-0.0625, y=y * 1.55)
    box(0.455, 0.485, -0.046, -0.026, 0.016, "steel")
    wrap(0.28, 0.43, -0.036, 0.004, 0.0212, "cloth", 9, 0.25)
    # yanaklıkta fişekler
    box(-0.31, -0.19, -0.018, 0.010, 0.001, "cloth", 0.0008, y=-0.021)
    for i in range(5): lathe([(-0.034, 0.0052), (-0.004, 0.0052), (0.003, 0.0034), (0.010, 0.0034), (0.020, 0.0006)], "brass", z=0.006, axis="z", at=-0.30 + i * 0.0245, y=-0.0265, n=20)
    box(-0.31, -0.19, -0.012, 0.000, 0.001, "cloth", 0.0008, y=-0.032)


def lmg():
    prof([(-0.10, -0.034), (0.22, -0.034), (0.225, -0.02), (0.225, 0.020), (-0.10, 0.020)], 0.0215, "steel", 0.0035)
    prof([(-0.095, 0.018), (0.175, 0.018), (0.170, 0.044, 0.006), (-0.075, 0.044, 0.012), (-0.095, 0.034, 0.008)], 0.020, "steel", 0.005)
    for x in (-0.03, 0.0, 0.03, 0.06): box(x, x + 0.012, 0.040, 0.0465, 0.012, "steel", 0.0015)
    lathe([(0.22, 0.0150), (0.36, 0.0140), (0.37, 0.0115), (0.72, 0.0105)], "steel", z=0.006)
    for i in range(8): lathe([(0.245 + i * 0.0135, 0.0172), (0.250 + i * 0.0135, 0.0172)], "steel", z=0.006)
    lathe([(0.71, 0.0125), (0.73, 0.0145), (0.80, 0.0185), (0.803, 0.0165)], "worn", z=0.006); lathe([(0.8032, 0.0085), (0.8036, 0.0085)], "bore", z=0.006)
    for a in (0.738, 0.758, 0.778): box(a, a + 0.010, 0.002, 0.010, 0.0185, "bore", 0.0005)
    tube(0.22, 0.56, -0.022, 0.0085, "steel"); prof([(0.535, -0.032), (0.565, -0.032), (0.565, 0.018), (0.535, 0.018)], 0.0125, "steel", 0.003)
    prof([(0.23, -0.040, 0.006), (0.375, -0.038, 0.008), (0.375, -0.012), (0.23, -0.012)], 0.021, "poly", 0.006)
    for i in range(6): box(0.245 + i * 0.021, 0.252 + i * 0.021, -0.036, -0.016, 0.0216, "bore", 0.001)
    prof([(0.665, 0.012), (0.685, 0.012), (0.680, 0.052, 0.003), (0.670, 0.052, 0.003)], 0.004, "steel", 0.001)
    # taşıma kulpu
    wire([(0.235, 0.020), (0.236, 0.060), (0.244, 0.072)], 0.005, "steel"); wire([(0.244, 0.074), (0.30, 0.080), (0.365, 0.078)], 0.0095, "wood2")
    # mühimmat kutusu ve şerit
    prof([(0.01, -0.046, 0.004), (0.135, -0.046, 0.004), (0.135, -0.155, 0.006), (0.01, -0.155, 0.006)], 0.040, "paint", 0.004, y=-0.012)
    prof([(0.006, -0.040), (0.139, -0.040), (0.139, -0.054), (0.006, -0.054)], 0.0425, "paint", 0.003, y=-0.012)
    prof([(0.055, -0.066), (0.09, -0.066), (0.088, -0.094, 0.003), (0.057, -0.094, 0.003)], 0.003, "worn", 0.001, y=-0.0535)
    for z_ in (-0.105, -0.135): box(0.014, 0.131, z_, z_ + 0.005, 0.0408, "paint", 0.002, y=-0.0125)
    for i in range(7):
        z_ = -0.030 + i * 0.0088; y_ = -0.050 + 0.0035 * abs(i - 2) - 0.0006 * i * i
        lathe([(0.028, 0.0052), (0.078, 0.0052), (0.086, 0.0036), (0.096, 0.0036), (0.110, 0.0006)], "brass", z=z_, y=y_ + 0.004, n=18)
        box(0.040, 0.066, z_ - 0.0056, z_ + 0.0056, 0.0056, "steel", 0.002, y=y_ + 0.004)
    guard(-0.055, 0.008, -0.034, -0.072)
    prof([(-0.098, -0.032), (-0.052, -0.032), (-0.062, -0.058, 0.01), (-0.078, -0.128, 0.008), (-0.114, -0.120, 0.008), (-0.103, -0.060, 0.02)], 0.0155, "poly", 0.006)
    prof([(-0.10, 0.018, 0.004), (-0.10, -0.030), (-0.20, -0.040, 0.03), (-0.385, -0.104, 0.006), (-0.392, 0.014, 0.006)], 0.0195, "wood2", 0.009, seg=5)
    prof([(-0.384, -0.106), (-0.402, -0.103), (-0.410, 0.016), (-0.391, 0.016)], 0.019, "steel", 0.003)
    for y in (-0.018, 0.018): wire([(0.585, -0.010, y * 0.6), (0.575, -0.05, y * 1.1), (0.548, -0.165, y * 2.4)], 0.0058, "steel"); wire([(0.548, -0.165, y * 2.4), (0.540, -0.178, y * 2.5), (0.560, -0.180, y * 2.5)], 0.0065, "poly")
    box(0.572, 0.600, -0.016, 0.010, 0.016, "steel")
    wrap(-0.30, -0.22, -0.074, 0.016, 0.0205, "tape", 5, -0.05)
    pins([(-0.085, -0.022), (-0.02, -0.024), (0.20, -0.024), (0.205, 0.008)], 0.0215)


def glauncher():
    prof([(-0.08, -0.030), (0.06, -0.030), (0.06, 0.044, 0.006), (-0.05, 0.044, 0.015), (-0.08, 0.020, 0.01)], 0.020, "paint", 0.004)
    # altılı tambur
    lathe([(0.062, 0.040), (0.066, 0.0525), (0.178, 0.0525), (0.182, 0.040)], "worn", z=-0.006, n=60)
    for i in range(6):
        a = math.radians(i * 60 + 30); lathe([(0.075, 0.0085), (0.170, 0.0085)], "steel", z=-0.006 + 0.0500 * math.sin(a), y=0.0500 * math.cos(a), n=20)
        b = math.radians(i * 60); lathe([(0.1822, 0.0165), (0.1828, 0.0165)], "bore", z=-0.006 + 0.034 * math.sin(b), y=0.034 * math.cos(b), n=24)
        lathe([(0.0560, 0.0155), (0.0620, 0.0155)], "brass", z=-0.006 + 0.034 * math.sin(b), y=0.034 * math.cos(b), n=24)
    prof([(0.055, 0.040), (0.20, 0.040), (0.20, 0.056, 0.004), (0.055, 0.056, 0.004)], 0.012, "steel", 0.003); prof([(0.182, -0.050, 0.01), (0.206, -0.046, 0.01), (0.206, 0.056), (0.182, 0.056)], 0.024, "paint", 0.005)
    # kalın namlu
    lathe([(0.20, 0.0275), (0.215, 0.0265), (0.44, 0.0265), (0.443, 0.029), (0.462, 0.029), (0.465, 0.027)], "steel", z=0.022, n=48); lathe([(0.4652, 0.0205), (0.4658, 0.0205)], "bore", z=0.022, n=40)
    for x in (0.235, 0.255, 0.275): lathe([(x, 0.0282), (x + 0.008, 0.0282)], "steel", z=0.022, n=48)
    prof([(0.245, -0.005), (0.395, -0.005), (0.395, -0.020, 0.006), (0.245, -0.020, 0.006)], 0.0165, "poly", 0.004)
    prof([(0.30, -0.018), (0.336, -0.018), (0.332, -0.112, 0.010), (0.302, -0.112, 0.010)], 0.0150, "poly", 0.007)
    for k in range(6): box(0.300, 0.336, -0.040 - k * 0.011, -0.036 - k * 0.011, 0.0156, "poly", 0.001)
    # yaprak nişangâh
    prof([(0.115, 0.054), (0.150, 0.054), (0.146, 0.108, 0.004), (0.124, 0.108, 0.004)], 0.0022, "steel", 0.001, y=-0.009); prof([(0.115, 0.054), (0.150, 0.054), (0.150, 0.062), (0.115, 0.062)], 0.013, "worn", 0.002)
    prof([(0.425, 0.046), (0.440, 0.046), (0.436, 0.070, 0.003), (0.429, 0.070, 0.003)], 0.003, "steel", 0.001)
    guard(-0.032, 0.040, -0.030, -0.068)
    prof([(-0.078, -0.028), (-0.032, -0.028), (-0.042, -0.054, 0.01), (-0.058, -0.124, 0.008), (-0.094, -0.116, 0.008), (-0.083, -0.056, 0.02)], 0.0155, "poly", 0.006)
    tube(-0.24, -0.075, 0.018, 0.0125, "steel"); prof([(-0.20, 0.036, 0.008), (-0.315, 0.036, 0.008), (-0.318, -0.098, 0.008), (-0.292, -0.098, 0.008), (-0.255, -0.020, 0.03), (-0.20, -0.008, 0.01)], 0.0175, "poly", 0.007)
    prof([(-0.316, 0.036), (-0.334, 0.034, 0.004), (-0.336, -0.098, 0.004), (-0.317, -0.100)], 0.019, "tape", 0.004)
    # kayışta yedek bombalar
    for i in range(3):
        x = -0.225 + i * 0.052; lathe([(-0.030, 0.0165), (0.018, 0.0165), (0.030, 0.015), (0.044, 0.007), (0.048, 0.002)], "brass" if i == 1 else "paint", z=-0.075, axis="z", at=x, y=-0.045, n=28); lathe([(-0.040, 0.0180), (-0.036, 0.0180), (-0.035, 0.0165), (-0.028, 0.0165)], "brass", z=-0.075, axis="z", at=x, y=-0.045, n=28); lathe([(-0.018, 0.0182), (0.006, 0.0182)], "cloth", z=-0.075, axis="z", at=x, y=-0.045, n=28)
    wire([(-0.25, 0.0, -0.03), (-0.245, -0.05, -0.052), (-0.17, -0.082, -0.066), (-0.10, -0.075, -0.055), (-0.07, -0.02, -0.03)], 0.005, "cloth")
    pins([(-0.065, -0.018), (-0.045, 0.030), (0.045, 0.030), (0.045, -0.018)], 0.020)


def flame():
    # iki tüp, kemer; hortum; ucu pilot alevli lans
    for k, (y, z) in enumerate(((-0.028, -0.030), (0.045, 0.030))):
        lathe([(-0.405, 0.004), (-0.402, 0.030), (-0.385, 0.052), (-0.36, 0.060), (-0.115, 0.060), (-0.09, 0.052), (-0.073, 0.030), (-0.070, 0.012)], "tank", z=z, y=y, n=56)
        for x in (-0.335, -0.145): lathe([(x - 0.008, 0.0618), (x + 0.008, 0.0618)], "steel", z=z, y=y, n=56)
        lathe([(-0.072, 0.012), (-0.050, 0.012), (-0.049, 0.016), (-0.036, 0.016)], "brass", z=z, y=y, n=28)
    lathe([(0, 0.016), (0.006, 0.0185), (0.010, 0.0185)], "worn", z=0.012, axis="z", at=-0.045, y=-0.028, n=28)
    box(-0.30, -0.18, -0.045, -0.015, 0.0012, "worn", 0.001, y=-0.0885); box(-0.285, -0.195, -0.034, -0.026, 0.0014, "red", 0.0006, y=-0.0895)
    wire([(-0.04, -0.030, -0.028), (0.0, -0.036, -0.040), (0.03, -0.105, -0.050), (0.09, -0.125, -0.045), (0.14, -0.085, -0.030), (0.150, -0.030, -0.010), (0.165, -0.004, 0.0)], 0.0095, "poly")
    for x, z in ((-0.030, -0.030), (0.157, -0.012)): lathe([(x - 0.007, 0.0125), (x + 0.007, 0.0125)], "brass", z=z, y=-0.028 if x < 0 else -0.004, n=24)
    prof([(0.14, -0.018, 0.004), (0.30, -0.018, 0.004), (0.30, 0.030, 0.006), (0.14, 0.030, 0.006)], 0.0175, "paint", 0.004)
    tube(0.29, 0.665, 0.010, 0.0115, "steel"); lathe([(0.60, 0.0125), (0.66, 0.0150), (0.705, 0.0225), (0.722, 0.0225), (0.724, 0.020)], "worn", z=0.010, n=40); lathe([(0.7242, 0.0145), (0.7248, 0.0145)], "bore", z=0.010, n=32)
    for i in range(7): lathe([(0.42 + i * 0.019, 0.0175), (0.426 + i * 0.019, 0.0175)], "steel", z=0.010, n=32)
    # pilot borusu ve kıvılcım çakmağı
    wire([(0.30, -0.010, -0.006), (0.40, -0.020, -0.008), (0.62, -0.022, -0.008), (0.690, -0.018, -0.006), (0.715, -0.010, -0.004)], 0.0042, "brass"); lathe([(0.705, 0.007), (0.735, 0.0085)], "worn", z=-0.014, y=-0.004, n=20)
    lathe([(-0.05, 0.0155), (0.028, 0.0155), (0.034, 0.010), (0.040, 0.006)], "tank", z=-0.066, axis="z", at=0.355, y=-0.010, n=32); lathe([(0.038, 0.006), (0.056, 0.006)], "brass", z=-0.066, axis="z", at=0.355, y=-0.010, n=20)
    wrap(0.315, 0.405, -0.006, 0.026, 0.0150, "cloth", 7, 0.1)
    prof([(0.165, -0.016), (0.205, -0.016), (0.196, -0.040, 0.01), (0.176, -0.108, 0.008), (0.142, -0.100, 0.008), (0.156, -0.045, 0.02)], 0.0150, "wood2", 0.006)
    guard(0.205, 0.275, -0.018, -0.056)
    lathe([(0, 0.0165), (0.012, 0.0165), (0.013, 0.0150)], "worn", z=0.034, axis="y", at=0.235, y=-0.030, n=32); lathe([(0, 0.0125), (0.001, 0.0125)], "brass", z=0.034, axis="y", at=0.235, y=-0.0312, n=32)
    wire([(0.150, 0.028, 0.0), (0.145, 0.062, 0.0), (0.175, 0.070, 0.0), (0.280, 0.066, 0.0), (0.288, 0.028, 0.0)], 0.0055, "steel")


GUNS = {f.__name__: f for f in (rifle, shotgun, smg, sniper, lmg, glauncher, flame)}


def light(kind, d, e, col, size=0.6):
    li = bpy.data.lights.new("l", "AREA"); li.energy = e; li.color = col; li.size = size
    if kind: li.shape = "RECTANGLE"; li.size = size * 2.4; li.size_y = size * 0.35
    ob = bpy.data.objects.new("l", li); sc.collection.objects.link(ob); d = Vector(d); ob.location = d; ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return ob


light(True, (0.5, -1.0, 1.35), 26, (1.0, 0.90, 0.76)); light(True, (-1.2, -0.5, 0.5), 9, (1.0, 0.62, 0.34)); light(True, (0.9, 1.1, 0.7), 24, (0.62, 0.78, 1.0)); light(True, (0.2, -1.5, -0.6), 5, (0.7, 0.8, 1.0))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.42, 0.5, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; sc.camera = cam
R = Matrix.Rotation(math.radians(-11), 3, "Z") @ Matrix.Rotation(math.radians(90 - 9), 3, "X")
os.makedirs(args.out, exist_ok=True)
for n, f in GUNS.items():
    if args.only and n not in args.only.split(","): continue
    for ob in PARTS: bpy.data.objects.remove(ob, do_unlink=True)
    PARTS.clear(); f(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); Ri = R.transposed(); P_ = []
    for ob in PARTS:
        e = ob.evaluated_get(dg); P_ += [Ri @ (ob.matrix_world @ v.co) for v in e.to_mesh().vertices]; e.to_mesh_clear()
    x0, x1 = min(p.x for p in P_), max(p.x for p in P_); y0, y1 = min(p.y for p in P_), max(p.y for p in P_)
    cam.data.ortho_scale = max((x1 - x0) / 0.965, (y1 - y0) / 0.94 * W / H)
    cam.matrix_world = Matrix.Translation(R @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 3.0))) @ R.to_4x4()
    p = os.path.join(args.out, n + ".png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); im.scale(W, H); im.filepath_raw = p; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
    print("SILAH", n, round(cam.data.ortho_scale, 3), flush=True)
