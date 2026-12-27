"""Ortak Blender yardımcıları: sahne, düğüm malzemeleri, geometri, izometrik kamera, render ve derinlik.
Oyun dünyası Godot piksel biriminde (PX piksel = 1 m); x sağ-aşağı, y sol-aşağı, z yukarı.
"""
import bpy, bmesh, json, math, random, sys, os, time, zlib, struct
import numpy as np
from mathutils import Vector, Matrix

PX = float(os.environ.get("SONTREN_PX", "40"))
M = 1.0 / PX
ROT = math.radians(float(os.environ.get("SONTREN_ROT", "-30")))   # sahne yerel ekseni -> dünya dönüşü (daha yandan bakış)
ELEV = math.radians(35.0)
CE, SE = math.cos(ELEV), math.sin(ELEV)
A = 1.0 / math.sqrt(2.0)
rnd = random.Random(7)
DMIN, DMAX = -3000.0, 3000.0
C = (0.0, 0.0)


def g2b(x, y, z=0.0):
    return Vector((x * M, -y * M, z * M))


def vlen(x, y):
    return math.hypot(x, y)


# ------------------------------------------------------------------ sahne
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 2
sc.cycles.transparent_max_bounces = 4
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
col = sc.collection


def link(obj, coll=None):
    (coll or col).objects.link(obj)
    return obj


def new_obj(name, mesh, coll=None):
    o = bpy.data.objects.new(name, mesh)
    return link(o, coll)


props_coll = bpy.data.collections.new("props"); col.children.link(props_coll)
ground_coll = bpy.data.collections.new("ground"); col.children.link(ground_coll)
night_coll = bpy.data.collections.new("night"); col.children.link(night_coll)


# ------------------------------------------------------------------ malzemeler
class MB:
    """Küçük düğüm yardımcısı."""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.n = self.nt.nodes
        self.l = self.nt.links
        self.bsdf = self.n["Principled BSDF"]
        self.out = self.n["Material Output"]

    def node(self, t, **kw):
        nd = self.n.new(t)
        for k, v in kw.items():
            if k.startswith("i_"):
                key = k[2:].replace("_", " ")
                nd.inputs[key].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def link(self, a, b):
        self.l.new(a, b)

    def pos(self):
        return self.node("ShaderNodeNewGeometry").outputs["Position"]

    def noise(self, vec, scale, detail=6.0, rough=0.6):
        nd = self.node("ShaderNodeTexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough)
        if vec is not None:
            self.link(vec, nd.inputs["Vector"])
        return nd.outputs["Fac"]

    def ramp(self, fac, stops):
        nd = self.node("ShaderNodeValToRGB")
        cr = nd.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (c[0], c[1], c[2], 1.0)
        self.link(fac, nd.inputs["Fac"])
        return nd.outputs["Color"]

    def mix(self, fac, a, b):
        nd = self.node("ShaderNodeMix", data_type="RGBA")
        if isinstance(fac, float):
            nd.inputs[0].default_value = fac
        else:
            self.link(fac, nd.inputs[0])
        for i, v in ((6, a), (7, b)):
            if isinstance(v, (tuple, list)):
                nd.inputs[i].default_value = (v[0], v[1], v[2], 1.0)
            else:
                self.link(v, nd.inputs[i])
        return nd.outputs[2]

    def math(self, op, a, b=None):
        nd = self.node("ShaderNodeMath", operation=op)
        for i, v in ((0, a), (1, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                self.link(v, nd.inputs[i])
        return nd.outputs[0]

    def bump(self, h, strength=0.3, dist=0.05):
        nd = self.node("ShaderNodeBump", i_Strength=strength, i_Distance=dist)
        self.link(h, nd.inputs["Height"])
        self.link(nd.outputs["Normal"], self.bsdf.inputs["Normal"])

    def set(self, key, v):
        if isinstance(v, (tuple, list)):
            self.bsdf.inputs[key].default_value = (v[0], v[1], v[2], 1.0) if len(v) == 3 else v
        elif isinstance(v, (int, float)):
            self.bsdf.inputs[key].default_value = v
        else:
            self.link(v, self.bsdf.inputs[key])

    def objinfo(self):
        return self.node("ShaderNodeObjectInfo")

    def brick(self, vec, scale, w, h, c1, c2, mortar, msize=0.015, offset=0.5):
        nd = self.node("ShaderNodeTexBrick", offset=offset, i_Scale=scale, i_Brick_Width=w, i_Row_Height=h,
                       i_Mortar_Size=msize, i_Color1=(*c1, 1), i_Color2=(*c2, 1), i_Mortar=(*mortar, 1))
        nd.inputs["Mortar Smooth"].default_value = 0.2
        if vec is not None:
            self.link(vec, nd.inputs["Vector"])
        return nd


NIGHT_EMIT = []   # (node input, day value, night value)


def night_emit(inp, day, night):
    NIGHT_EMIT.append((inp, day, night))
    inp.default_value = day


def mat_asphalt():
    b = MB("asphalt")
    p = b.pos()
    base = b.ramp(b.noise(p, 1.4), [(0.3, (0.055, 0.055, 0.058)), (0.7, (0.10, 0.10, 0.10))])
    patches = b.ramp(b.noise(p, 0.12, 3), [(0.55, (0, 0, 0)), (0.62, (1, 1, 1))])
    patched = b.mix(patches, base, (0.035, 0.035, 0.037))
    stains = b.ramp(b.noise(p, 0.35, 4), [(0.66, (0, 0, 0)), (0.7, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", stains, 0.7), patched, (0.02, 0.018, 0.016))
    blood = b.ramp(b.noise(p, 0.6, 8, 0.7), [(0.74, (0, 0, 0)), (0.76, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", blood, 0.8), col, (0.09, 0.01, 0.008))
    vor = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=1.3)
    b.link(p, vor.inputs["Vector"])
    crack = b.ramp(vor.outputs["Distance"], [(0.0, (0, 0, 0)), (0.025, (1, 1, 1))])
    col = b.mix(crack, (0.015, 0.015, 0.015), col)
    b.set("Base Color", col)
    b.set("Roughness", 0.88)
    b.bump(b.math("ADD", b.noise(p, 40, 2), b.math("MULTIPLY", crack, 0.5)), 0.25, 0.02)
    return b.mat


def mat_street():
    """Şehir sokakları: eskimiş, yamalı, lekeli asfalt; kenarlarda toz ve kum."""
    b = MB("street")
    p = b.pos()
    base = b.ramp(b.noise(p, 0.9, 6), [(0.3, (0.075, 0.074, 0.072)), (0.7, (0.13, 0.125, 0.118))])
    dust = b.ramp(b.noise(p, 0.18, 4), [(0.5, (0, 0, 0)), (0.75, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", dust, 0.6), base, (0.27, 0.25, 0.21))
    patches = b.ramp(b.noise(p, 0.1, 3), [(0.58, (0, 0, 0)), (0.62, (1, 1, 1))])
    col = b.mix(patches, col, (0.045, 0.045, 0.047))
    oil = b.ramp(b.noise(p, 0.5, 5), [(0.7, (0, 0, 0)), (0.74, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", oil, 0.8), col, (0.025, 0.022, 0.02))
    vor = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=0.9)
    b.link(p, vor.inputs["Vector"])
    crack = b.ramp(vor.outputs["Distance"], [(0.0, (0, 0, 0)), (0.02, (1, 1, 1))])
    col = b.mix(crack, (0.02, 0.02, 0.02), col)
    b.set("Base Color", col)
    b.set("Roughness", 0.9)
    b.bump(b.math("ADD", b.noise(p, 45, 2), b.math("MULTIPLY", crack, 0.5)), 0.3, 0.02)
    return b.mat


def mat_rooftiles():
    """Kiremit çatı: sıra sıra kiremit, renk farkı, kir ve yosun."""
    b = MB("rooftiles")
    p = b.pos()
    oi = b.objinfo()
    br = b.brick(p, 6.0, 0.35, 0.18, (0.5, 0.17, 0.08), (0.42, 0.13, 0.06), (0.2, 0.08, 0.04), 0.03, 0.5)
    col = b.mix(b.math("MULTIPLY", b.noise(p, 1.5, 6), 0.5), br.outputs["Color"], (0.25, 0.2, 0.16))
    col = b.mix(b.math("MULTIPLY", oi.outputs["Random"], 0.3), col, (0.32, 0.12, 0.06))
    b.set("Base Color", col)
    b.set("Roughness", 0.75)
    b.bump(b.math("MULTIPLY", br.outputs["Fac"], -1.0), 0.6, 0.03)
    return b.mat


def mat_tiles(name, c1, c2, mortar, scale=2.2, w=0.5, h=0.5, rough=0.8, dirt=0.25):
    b = MB(name)
    p = b.pos()
    br = b.brick(p, scale, w, h, c1, c2, mortar, 0.02, 0.0)
    dirt_f = b.math("MULTIPLY", b.noise(p, 0.5, 4), dirt)
    col = b.mix(dirt_f, br.outputs["Color"], (0.12, 0.11, 0.09))
    b.set("Base Color", col)
    b.set("Roughness", rough)
    b.bump(b.math("ADD", b.math("MULTIPLY", br.outputs["Fac"], -1.0), b.math("MULTIPLY", b.noise(p, 30, 2), 0.3)), 0.4, 0.02)
    return b.mat


def mat_grass():
    b = MB("grass")
    p = b.pos()
    g = b.ramp(b.noise(p, 3.5, 8, 0.65), [(0.35, (0.045, 0.085, 0.02)), (0.65, (0.11, 0.16, 0.04))])
    dry = b.ramp(b.noise(p, 0.45, 4), [(0.55, (0, 0, 0)), (0.75, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", dry, 0.85), g, (0.26, 0.22, 0.09))
    dirt = b.ramp(b.noise(p, 1.1, 5), [(0.68, (0, 0, 0)), (0.74, (1, 1, 1))])
    col = b.mix(dirt, col, (0.16, 0.12, 0.08))
    b.set("Base Color", col)
    b.set("Roughness", 0.95)
    b.bump(b.noise(p, 90, 3), 0.6, 0.02)
    return b.mat


def cyl_coords(b):
    """Silindirik yüzeyde taş dizileri için (yay uzunluğu, yükseklik) koordinatı."""
    p = b.pos()
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(p, sep.inputs[0])
    ang = b.math("ARCTAN2", sep.outputs[1], sep.outputs[0])
    rr = b.node("ShaderNodeVectorMath", operation="LENGTH")
    comb0 = b.node("ShaderNodeCombineXYZ")
    b.link(sep.outputs[0], comb0.inputs[0]); b.link(sep.outputs[1], comb0.inputs[1])
    b.link(comb0.outputs[0], rr.inputs[0])
    arc = b.math("MULTIPLY", ang, rr.outputs["Value"])
    comb = b.node("ShaderNodeCombineXYZ")
    b.link(arc, comb.inputs[0]); b.link(sep.outputs[2], comb.inputs[1])
    # düz duvarlarda (merdiven yanları) da düzgün görünsün diye x+y eklenir
    return comb.outputs[0]


def mat_stone(name, c1, c2, scale=1.6):
    b = MB(name)
    v = cyl_coords(b)
    br = b.brick(v, scale, 0.9, 0.42, c1, c2, (0.33, 0.31, 0.27), 0.025, 0.5)
    b.link(v, br.inputs["Vector"])
    p = b.pos()
    var = b.noise(p, 3.0, 6)
    col = b.mix(b.math("MULTIPLY", var, 0.35), br.outputs["Color"], (0.3, 0.27, 0.22))
    moss = b.ramp(b.noise(p, 1.5, 6), [(0.62, (0, 0, 0)), (0.7, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", moss, 0.5), col, (0.12, 0.14, 0.07))
    stain = b.ramp(b.noise(p, 0.8, 3), [(0.6, (0, 0, 0)), (0.8, (1, 1, 1))])
    col = b.mix(b.math("MULTIPLY", stain, 0.4), col, (0.08, 0.075, 0.065))
    b.set("Base Color", col)
    b.set("Roughness", 0.85)
    b.bump(b.math("ADD", b.math("MULTIPLY", br.outputs["Fac"], -1.0), b.math("MULTIPLY", b.noise(p, 12, 4), 0.5)), 0.6, 0.04)
    return b.mat


def mat_simple(name, color, rough=0.6, metal=0.0, noise_amt=0.15, nscale=6.0, bump=0.0):
    b = MB(name)
    p = b.pos()
    if noise_amt > 0:
        col = b.mix(b.math("MULTIPLY", b.noise(p, nscale, 6), noise_amt), color, (color[0] * 0.5, color[1] * 0.5, color[2] * 0.5))
        b.set("Base Color", col)
    else:
        b.set("Base Color", color)
    b.set("Roughness", rough)
    b.set("Metallic", metal)
    if bump > 0:
        b.bump(b.noise(p, 25, 4), bump, 0.01)
    return b.mat


def mat_objcolor(name, rough=0.5, metal=0.0, coat=0.0, dirt=0.3):
    """Rengi objenin 'color' özelliğinden alan paylaşılan malzeme (arabalar, yapraklar...)."""
    b = MB(name)
    oi = b.objinfo()
    p = b.pos()
    d = b.math("MULTIPLY", b.noise(p, 4.0, 6), dirt)
    rust = b.ramp(b.noise(p, 2.5, 8), [(0.6, (0, 0, 0)), (0.68, (1, 1, 1))])
    col = b.mix(d, oi.outputs["Color"], (0.12, 0.1, 0.08))
    col = b.mix(b.math("MULTIPLY", rust, dirt * 1.4), col, (0.22, 0.09, 0.03))
    b.set("Base Color", col)
    b.set("Roughness", rough)
    b.set("Metallic", metal)
    b.set("Coat Weight", coat)
    return b.mat


def mat_leaves():
    b = MB("leaves")
    oi = b.objinfo()
    p = b.pos()
    n1 = b.noise(p, 6.0, 8, 0.7)
    light = b.mix(0.5, oi.outputs["Color"], (0.35, 0.42, 0.12))
    col = b.mix(n1, b.mix(0.55, oi.outputs["Color"], (0.0, 0.0, 0.0)), light)
    vor = b.node("ShaderNodeTexVoronoi", i_Scale=9.0)
    b.link(p, vor.inputs["Vector"])
    col = b.mix(b.math("MULTIPLY", vor.outputs["Distance"], 0.8), col, (0.01, 0.02, 0.005))
    b.set("Base Color", col)
    b.set("Roughness", 0.75)
    b.set("Subsurface Weight", 0.08)
    b.bump(b.math("ADD", vor.outputs["Distance"], b.math("MULTIPLY", n1, 0.5)), 0.8, 0.15)
    return b.mat


def mat_building():
    """Apartman cephesi: sıva, kat bantları, pencereler (bazıları gece yanıyor), dükkân kepenkleri, çatı."""
    b = MB("building")
    oi = b.objinfo()
    p = b.pos()
    geo = b.node("ShaderNodeNewGeometry")
    sep = b.node("ShaderNodeSeparateXYZ"); b.link(p, sep.inputs[0])
    nsep = b.node("ShaderNodeSeparateXYZ"); b.link(geo.outputs["Normal"], nsep.inputs[0])
    nx = b.math("ABSOLUTE", nsep.outputs[0])
    is_x = b.math("GREATER_THAN", nx, 0.5)
    # cephe boyunca koordinat: x'e bakan yüzde Y, diğerlerinde X
    t = b.node("ShaderNodeMix", data_type="FLOAT")
    b.link(is_x, t.inputs[0]); b.link(sep.outputs[0], t.inputs[2]); b.link(sep.outputs[1], t.inputs[3])
    t = t.outputs[0]
    # bina tabanı objenin konumu: yerel z
    tc = b.node("ShaderNodeTexCoord")
    lsep = b.node("ShaderNodeSeparateXYZ"); b.link(tc.outputs["Object"], lsep.inputs[0])
    z = lsep.outputs[2]
    fz = b.math("FRACT", b.math("DIVIDE", z, 3.0))
    floor_i = b.math("FLOOR", b.math("DIVIDE", z, 3.0))
    fx = b.math("FRACT", b.math("DIVIDE", t, 2.7))
    col_i = b.math("FLOOR", b.math("DIVIDE", t, 2.7))
    winx = b.math("MULTIPLY", b.math("GREATER_THAN", fx, 0.22), b.math("LESS_THAN", fx, 0.78))
    winz = b.math("MULTIPLY", b.math("GREATER_THAN", fz, 0.3), b.math("LESS_THAN", fz, 0.82))
    ground_floor = b.math("LESS_THAN", floor_i, 0.5)
    win = b.math("MULTIPLY", winx, winz)
    shop = b.math("MULTIPLY", ground_floor, b.math("MULTIPLY", b.math("GREATER_THAN", fz, 0.05), b.math("LESS_THAN", fz, 0.78)))
    win = b.math("MULTIPLY", win, b.math("SUBTRACT", 1.0, ground_floor))
    # pencere başına rastgele değer
    cid = b.node("ShaderNodeCombineXYZ")
    b.link(col_i, cid.inputs[0]); b.link(floor_i, cid.inputs[1]); b.link(oi.outputs["Random"], cid.inputs[2])
    wn = b.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    b.link(cid.outputs[0], wn.inputs["Vector"])
    rv = wn.outputs["Value"]
    plaster = b.mix(b.math("MULTIPLY", b.noise(p, 2.0, 6), 0.35), oi.outputs["Color"], (0.3, 0.27, 0.22))
    grime = b.math("MULTIPLY", b.math("SUBTRACT", 1.0, b.math("MINIMUM", b.math("DIVIDE", z, 6.0), 1.0)), 0.35)
    plaster = b.mix(grime, plaster, (0.18, 0.16, 0.13))
    band = b.math("LESS_THAN", fz, 0.06)
    plaster = b.mix(b.math("MULTIPLY", band, 0.5), plaster, (0.5, 0.48, 0.44))
    glass = b.mix(rv, (0.03, 0.035, 0.045), (0.11, 0.12, 0.13))
    broken = b.math("GREATER_THAN", rv, 0.9)
    glass = b.mix(broken, glass, (0.01, 0.01, 0.01))
    frame_col = b.mix(win, plaster, glass)
    shutter = b.mix(b.math("GREATER_THAN", rv, 0.6), (0.35, 0.36, 0.37), (0.04, 0.04, 0.04))
    facade = b.mix(shop, frame_col, shutter)
    # çatı (üst yüz)
    roof = b.mix(b.noise(p, 3.0, 6), (0.33, 0.32, 0.3), (0.45, 0.44, 0.41))
    nz = b.math("GREATER_THAN", nsep.outputs[2], 0.5)
    colr = b.mix(nz, facade, roof)
    b.set("Base Color", colr)
    rough = b.node("ShaderNodeMix", data_type="FLOAT")
    b.link(win, rough.inputs[0]); rough.inputs[2].default_value = 0.85; rough.inputs[3].default_value = 0.12
    b.set("Roughness", rough.outputs[0])
    # gece yanan pencereler
    lit = b.math("MULTIPLY", win, b.math("LESS_THAN", rv, 0.13))
    lit = b.math("MULTIPLY", lit, b.math("SUBTRACT", 1.0, nz))
    b.set("Emission Color", b.mix(rv, (1.0, 0.62, 0.3), (1.0, 0.8, 0.55)))
    em = b.node("ShaderNodeMath", operation="MULTIPLY")
    b.link(lit, em.inputs[0])
    night_emit(em.inputs[1], 0.0, 6.0)
    b.set("Emission Strength", em.outputs[0])
    b.bump(b.math("ADD", b.math("MULTIPLY", win, -0.3), b.math("MULTIPLY", b.noise(p, 20, 3), 0.2)), 0.5, 0.05)
    return b.mat


def mat_emit(name, color, day, night):
    b = MB(name)
    b.set("Base Color", color)
    b.set("Emission Color", color)
    night_emit(b.bsdf.inputs["Emission Strength"], day, night)
    return b.mat


def mat_fire():
    b = MB("fire")
    p = b.pos()
    f = b.ramp(b.noise(p, 6.0, 4), [(0.3, (1.0, 0.25, 0.03)), (0.7, (1.0, 0.75, 0.25))])
    b.set("Base Color", (0.1, 0.05, 0.02))
    b.set("Emission Color", f)
    night_emit(b.bsdf.inputs["Emission Strength"], 6.0, 14.0)
    return b.mat


# ------------------------------------------------------------------ geometri yardımcıları
def mesh_from(name, verts, faces, mat, coll=None, smooth=False, mats=None, face_mats=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for m in (mats or [mat]):
        me.materials.append(m)
    if face_mats:
        for poly, mi in zip(me.polygons, face_mats):
            poly.material_index = mi
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return new_obj(name, me, coll or props_coll)


def box(name, cx, cy, z0, sx, sy, sz, rot, mat, coll=None, bevel=0.0):
    """Godot px cinsinden merkez/boyut, rot radyan (Godot açısı)."""
    hx, hy = sx * 0.5, sy * 0.5
    cs, sn = math.cos(rot), math.sin(rot)
    vs = []
    for z in (z0, z0 + sz):
        for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            x = cx + lx * cs - ly * sn
            y = cy + lx * sn + ly * cs
            vs.append(tuple(g2b(x, y, z)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_from(name, vs, faces, mat, coll)
    if bevel > 0:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = 2
    return o


def cylinder(name, cx, cy, z0, r, h, mat, verts=16, coll=None, r_top=None, cap=True):
    r_top = r if r_top is None else r_top
    vs, faces = [], []
    for i in range(verts):
        a = 2 * math.pi * i / verts
        vs.append(tuple(g2b(cx + math.cos(a) * r, cy + math.sin(a) * r, z0)))
        vs.append(tuple(g2b(cx + math.cos(a) * r_top, cy + math.sin(a) * r_top, z0 + h)))
    for i in range(verts):
        j = (i + 1) % verts
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    if cap:
        faces.append(tuple(2 * i + 1 for i in range(verts)))
        faces.append(tuple(2 * i for i in reversed(range(verts))))
    o = mesh_from(name, vs, faces, mat, coll, smooth=True)
    return o


def annulus(name, r0, r1, z, mat, segs=256, coll=None):
    vs, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        vs.append(tuple(g2b(C[0] + math.cos(a) * r0, C[1] + math.sin(a) * r0, z)))
        vs.append(tuple(g2b(C[0] + math.cos(a) * r1, C[1] + math.sin(a) * r1, z)))
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    return mesh_from(name, vs, faces, mat, coll or ground_coll)


def disk_cyl(name, r, z, mat_top, mat_side, segs=256):
    """Tepe kademesi: üst yüzey + yan istinat duvarı (sokaktan / alt kademeden yukarı)."""
    vs, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        vs.append(tuple(g2b(C[0] + math.cos(a) * r, C[1] + math.sin(a) * r, -2)))
        vs.append(tuple(g2b(C[0] + math.cos(a) * r, C[1] + math.sin(a) * r, z)))
    fm = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1)); fm.append(1)
    faces.append(tuple(2 * i + 1 for i in range(segs))); fm.append(0)
    return mesh_from(name, vs, faces, mat_top, ground_coll, mats=[mat_top, mat_side], face_mats=fm)


def strip(name, ax, ay, bx, by, w, z, mat, coll=None):
    dx, dy = bx - ax, by - ay
    l = vlen(dx, dy)
    nx, ny = -dy / l * w * 0.5, dx / l * w * 0.5
    vs = [tuple(g2b(ax + nx, ay + ny, z)), tuple(g2b(bx + nx, by + ny, z)),
          tuple(g2b(bx - nx, by - ny, z)), tuple(g2b(ax - nx, ay - ny, z))]
    return mesh_from(name, vs, [(0, 1, 2, 3)], mat, coll or ground_coll)




# ------------------------------------------------------------------ izometrik kamera
def setup_camera(sx0, sy0, w_px, h_px, scale):
    """Ekran dikdörtgeni (oyun pikseli) [sx0, sx0+w] x [sy0, sy0+h]; görüntü w*scale x h*scale."""
    cam_x = Vector((A, A, 0))
    cam_z = Vector((CE * A, -CE * A, SE))
    cam_y = cam_z.cross(cam_x)
    scx, scy = sx0 + w_px / 2, sy0 + h_px / 2
    uu, vv = scx, scy / SE
    gx, gy = (uu + vv) * A, (vv - uu) * A
    cd = bpy.data.cameras.new("cam"); cd.type = "ORTHO"
    cd.sensor_fit = "HORIZONTAL"; cd.ortho_scale = w_px * M
    cd.clip_start = 0.1; cd.clip_end = 2000
    cam = link(bpy.data.objects.new("cam", cd))
    rotm = Matrix((cam_x, cam_y, cam_z)).transposed()
    cam.matrix_world = Matrix.Translation(g2b(gx, gy, 0) + cam_z * 600.0) @ rotm.to_4x4()
    sc.camera = cam
    sc.render.resolution_x = int(round(w_px * scale))
    sc.render.resolution_y = int(round(h_px * scale))
    sc.render.resolution_percentage = 100
    return {"elev_deg": 35.0, "rot_deg": math.degrees(ROT), "sx0": sx0, "sy0": sy0, "width": w_px, "height": h_px, "scale": scale,
            "dmin": DMIN, "dmax": DMAX, "px_per_m": PX}


def rot_xy(x, y):
    c, s_ = math.cos(ROT), math.sin(ROT)
    return x * c - y * s_, x * s_ + y * c


def apply_rotation(lib=True):
    """Yerel koordinatta kurulmuş her şeyi dünya dönüşüyle döndür (Blender'da z ekseni etrafında -ROT).
    lib=False: model kitaplığı kendi içinde bir kez daha dönmez; modelin açısı ve eğimi yazıldığı gibi kalır."""
    pivot = bpy.data.objects.new("scene_root", None)
    link(pivot)
    for ob in list(bpy.data.objects if lib else sc.collection.all_objects):
        if ob is pivot or ob.type == "CAMERA" or ob.parent is not None or ob.data is not None and ob.type == "LIGHT" and ob.data.type == "SUN":
            continue
        ob.parent = pivot
    pivot.rotation_euler = (0, 0, -ROT)
    # kitaplıktaki modeller de döndü: parça dayanağı onlarla dönmezse model yerinden kayar
    for lb, _ in _LIB.values() if lib else ():
        old = Vector(lb.instance_offset)
        lb.instance_offset = Matrix.Rotation(-ROT, 3, "Z") @ old
        if os.environ.get("LIB_DEBUG") and (Vector(lb.instance_offset) - old).length > 0.04:
            print("KITAPLIK", lb.name, "%.2f m" % (Vector(lb.instance_offset) - old).length)
    bpy.context.view_layer.update()


def project(x, y, z):
    """Yerel sahne noktası -> ekran (oyun pikseli)."""
    x, y = rot_xy(x, y)
    u = (x - y) * A
    v = (x + y) * A
    return (u, v * SE - z * CE)


def render(path, samples):
    sc.cycles.samples = samples
    sc.render.filepath = path
    t = time.time()
    print("RENDER START", os.path.basename(path), samples, flush=True)
    bpy.ops.render.render(write_still=True)
    print("RENDER", os.path.basename(path), "%.1fs" % (time.time() - t), flush=True)


def depth_material():
    b = MB("depthcode")
    p = b.pos()
    k = (-CE * A * PX / (DMAX - DMIN), CE * A * PX / (DMAX - DMIN), -SE * PX / (DMAX - DMIN))
    dot = b.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    b.link(p, dot.inputs[0]); dot.inputs[1].default_value = k
    val = b.math("ADD", dot.outputs["Value"], -DMIN / (DMAX - DMIN))
    em = b.node("ShaderNodeEmission")
    comb = b.node("ShaderNodeCombineXYZ")
    b.link(val, comb.inputs[0]); b.link(val, comb.inputs[1]); b.link(val, comb.inputs[2])
    b.link(comb.outputs[0], em.inputs["Color"])
    b.link(em.outputs[0], b.out.inputs["Surface"])
    return b.mat


def write_png16(path, arr):
    """arr: 0..1 float (H, W). R=yüksek bayt, G=düşük bayt, B=0."""
    v = np.clip(np.round(arr * 65535.0), 0, 65535).astype(np.uint32)
    hi = (v >> 8).astype(np.uint8); lo = (v & 255).astype(np.uint8)
    h, w = arr.shape
    rgb = np.zeros((h, w, 3), np.uint8); rgb[..., 0] = hi; rgb[..., 1] = lo
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def render_depth(name, hide_props, out_dir):
    vl = sc.view_layers[0]
    vl.material_override = depth_material()
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.01
    sc.render.film_transparent = False
    old_world = sc.world
    wb = bpy.data.worlds.new("black"); wb.use_nodes = True; wb.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    sc.world = wb
    hidden = []
    if hide_props:
        for ob in props_coll.all_objects:
            if ob is not None and not ob.hide_render:
                ob.hide_render = True; hidden.append(ob)
    for ob in list(night_coll.all_objects) + list(bpy.data.collections["stains"].all_objects if "stains" in bpy.data.collections else []):
        if ob is not None:
            ob.hide_render = True
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    exr = os.path.join(out_dir, name + ".exr")
    render(exr, 1)
    img = bpy.data.images.load(exr)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    arr = px.reshape(img.size[1], img.size[0], 4)[::-1, :, 0]
    write_png16(os.path.join(out_dir, name + ".png"), arr)
    os.remove(exr)
    for ob in hidden:
        ob.hide_render = False
    vl.material_override = None
    sc.world = old_world
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.use_denoising = True
    sc.cycles.filter_width = 1.5
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"




# ------------------------------------------------------------------ ortak gündüz ışığı (harita, karakter ve parça renderları aynı ışıkla yapılır)
def setup_day_light(energy=4.4, elev_deg=42.0, du=0.85, dv=0.5, exposure=-1.5):
    sun_data = bpy.data.lights.new("sun_day", "SUN")
    sun = link(bpy.data.objects.new("sun_day", sun_data))
    u_hat = Vector((A, A, 0)); v_hat = Vector((A, -A, 0))
    sun_dir = (du * u_hat + dv * v_hat).normalized()
    el = math.radians(elev_deg)
    to_sun = Vector((sun_dir.x * math.cos(el), sun_dir.y * math.cos(el), math.sin(el)))
    sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()
    sun.data.energy = energy; sun.data.color = (1.0, 0.87, 0.72); sun.data.angle = math.radians(1.5)
    world = bpy.data.worlds.new("world_day"); sc.world = world; world.use_nodes = True
    wn = world.node_tree.nodes
    sky = wn.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
    sky.sun_elevation = el; sky.sun_rotation = math.atan2(to_sun.y, to_sun.x) - math.pi / 2
    world.node_tree.links.new(sky.outputs[0], wn["Background"].inputs["Color"])
    wn["Background"].inputs["Strength"].default_value = 0.16
    sc.view_settings.exposure = exposure
    return sun


# ------------------------------------------------------------------ taranmış (Poly Haven CC0) dokular
TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")


def has_tex(asset):
    return os.path.exists(os.path.join(TEX_DIR, asset, "diff.jpg"))


TEX_FIX = {}      # doku -> (ton kayması, doygunluk, parlaklık): sahne kurucusu taranmış dokunun çiğ rengini düzeltir


def _tex_layer(b, vec_src, asset, size_m, tint=(1.0, 1.0, 1.0), rot=0.0):
    """Bir taranmış dokunun renk, pürüzlülük ve yükseklik çıkışları (kutu izdüşümü, metre ölçekli)."""
    mp = b.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / size_m, 1.0 / size_m, 1.0 / size_m)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, rot)
    b.link(vec_src, mp.inputs["Vector"])

    def img(short, color):
        fn = os.path.join(TEX_DIR, asset, short + ".jpg")
        if not os.path.exists(fn):
            fn = fn[:-4] + ".png"
        im = bpy.data.images.load(fn, check_existing=True)
        if not color:
            im.colorspace_settings.name = "Non-Color"
        nd = b.node("ShaderNodeTexImage", projection="BOX", projection_blend=0.25)
        nd.image = im
        b.link(mp.outputs["Vector"], nd.inputs["Vector"])
        return nd.outputs["Color"]

    src = img("diff", True)
    if asset in TEX_FIX:
        hs = b.node("ShaderNodeHueSaturation")
        for k, q in zip(("Hue", "Saturation", "Value"), TEX_FIX[asset]):
            hs.inputs[k].default_value = q
        b.link(src, hs.inputs["Color"]); src = hs.outputs[0]
    col = b.mix(1.0, src, tint)
    col.node.blend_type = "MULTIPLY"
    rough = img("rough", False)
    dname = next((f[:-4] for f in ("disp.jpg", "disp.png") if os.path.exists(os.path.join(TEX_DIR, asset, f))), None)
    h = img(dname, False) if dname else img("diff", True)
    return {"col": col, "rough": rough, "h": h}


def _obj_vec(b):
    """Yerleşim (döndürme öncesi) koordinatı: sahne nesneleri orijinde, köşeleri dünya konumunda kurulu."""
    return b.node("ShaderNodeTexCoord").outputs["Object"]


def _grime(b, vec, col, grime):
    if grime <= 0:
        return col
    g = b.noise(vec, 0.35, 4.0, 0.55)
    gm = b.ramp(g, [(0.3, (1, 1, 1)), (0.75, (0.55, 0.5, 0.45))])
    out = b.mix(grime, col, gm)
    out.node.blend_type = "MULTIPLY"
    return out


def mat_pbr(name, asset, size_m=2.0, tint=(1.0, 1.0, 1.0), grime=0.25, rough_mul=1.0, normal=1.0, metal=0.0, rot=0.0):
    """Taranmış doku: renk, pürüzlülük ve yükseklik (bump); kutu izdüşümü (duvar da zemin de olur).
    Döşeme tekrarı belli olmasın diye büyük ölçekli kir/ton değişimi eklenir."""
    return mat_layered(name, (asset, size_m, tint), [], grime=grime, rough_mul=rough_mul, normal=normal, metal=metal, rot=rot) \
        if has_tex(asset) else mat_simple(name, tuple(c * 0.5 for c in tint), 0.7)


def _spot_mask(b, vec, spots):
    """spots: [(x_px, y_px, r_m, strength)] yerleşim pikseli; kenarı gürültüyle bozulmuş yumuşak lekeler."""
    acc = None
    warp = b.math("MULTIPLY", b.math("SUBTRACT", b.noise(vec, 0.9, 5.0, 0.6), 0.5), 0.9)
    flat = b.node("ShaderNodeVectorMath", operation="MULTIPLY")
    b.link(vec, flat.inputs[0]); flat.inputs[1].default_value = (1.0, 1.0, 0.0)
    for (x, y, r, k) in spots:
        c = g2b(x, y, 0)
        vm = b.node("ShaderNodeVectorMath", operation="DISTANCE")
        b.link(flat.outputs[0], vm.inputs[0]); vm.inputs[1].default_value = (c.x, c.y, 0.0)
        d = b.math("ADD", b.math("DIVIDE", vm.outputs["Value"], r), warp)
        mr = b.node("ShaderNodeMapRange", i_From_Min=1.0, i_From_Max=0.35)
        b.link(d, mr.inputs[0])
        m_ = b.math("MULTIPLY", mr.outputs[0], k)
        acc = m_ if acc is None else b.math("MAXIMUM", acc, m_)
    return acc


def mat_layered(name, base, layers, grime=0.25, rough_mul=1.0, normal=1.0, metal=0.0, rot=0.0, puddles=None, cracks=None):
    """Taban doku + maskeli katmanlar (yanık, moloz, yaprak, çamur...).
    base: (asset, size_m, tint)
    layers: dict listesi: asset, size, tint, ve maske: scale (gürültü ölçeği 1/m), lo/hi (eşik), cavity (çukurlara toplanma),
            spots [(x_px, y_px, r_m, k)] (yerel lekeler, ör. yanık), amount (genel çarpan), bump (katman kabartma çarpanı)
    puddles: (scale, lo, hi) su birikintisi maskesi: düz, koyu, parlak."""
    b = MB(name)
    vec = _obj_vec(b)
    asset, size_m, tint = base
    L = _tex_layer(b, vec, asset, size_m, tint, rot)
    col, rough, h = L["col"], L["rough"], L["h"]
    col = _grime(b, vec, col, grime)
    rough = b.math("MULTIPLY", rough, rough_mul)
    for ly in layers:
        if not has_tex(ly["asset"]):
            continue
        T = _tex_layer(b, vec, ly["asset"], ly.get("size", 2.0), ly.get("tint", (1, 1, 1)), ly.get("rot", 0.3))
        mask = None
        if ly.get("scale"):
            n = b.noise(vec, ly["scale"], 5.0, 0.62)
            if ly.get("cavity"):
                n = b.math("ADD", n, b.math("MULTIPLY", b.math("SUBTRACT", 0.5, h), ly["cavity"]))
            mr = b.node("ShaderNodeMapRange", i_From_Min=ly.get("lo", 0.55), i_From_Max=ly.get("hi", 0.7))
            b.link(n, mr.inputs[0])
            mask = mr.outputs[0]
        if ly.get("spots"):
            sm = _spot_mask(b, vec, ly["spots"])
            mask = sm if mask is None else b.math("MAXIMUM", mask, sm)
        if mask is None:
            continue
        # katmanın kendi yüksekliği kenarı kırsın: taneli, doğal geçiş
        mask = b.math("MINIMUM", b.math("MULTIPLY", mask, b.math("ADD", 0.55, b.math("MULTIPLY", T["h"], 0.9))), 1.0)
        mask = b.math("MULTIPLY", mask, ly.get("amount", 1.0))
        col = b.mix(mask, col, T["col"])
        rn = b.node("ShaderNodeMix", data_type="FLOAT")
        b.link(mask, rn.inputs[0]); b.link(rough, rn.inputs[2]); b.link(T["rough"], rn.inputs[3])
        rough = rn.outputs[0]
        hn = b.node("ShaderNodeMix", data_type="FLOAT")
        b.link(mask, hn.inputs[0]); b.link(h, hn.inputs[2])
        b.link(b.math("ADD", b.math("MULTIPLY", T["h"], ly.get("bump", 1.0)), 0.15), hn.inputs[3])
        h = hn.outputs[0]
    # çatlak ağı: [(ölçek 1/m, genişlik m, bölge eşiği)] gürültüyle bükülmüş Voronoi kenarları; içi koyu ve çökük
    for (cs, cw, lim) in (cracks or []):
        nz = b.node("ShaderNodeTexNoise", i_Scale=cs * 2.6, i_Detail=5.0, i_Roughness=0.65)
        b.link(vec, nz.inputs["Vector"])
        off = b.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
        b.link(nz.outputs["Color"], off.inputs[0]); off.inputs[1].default_value = (0.42 / cs,) * 3; b.link(vec, off.inputs[2])
        flat = b.node("ShaderNodeVectorMath", operation="MULTIPLY"); b.link(off.outputs[0], flat.inputs[0]); flat.inputs[1].default_value = (1, 1, 0.0)
        vo = b.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=cs)
        b.link(flat.outputs[0], vo.inputs["Vector"])
        wn_ = b.math("MULTIPLY", b.noise(vec, cs * 1.7, 3.0, 0.6), 2.0 * cw * cs)            # genişlik yer yer incelir
        cm = b.math("SUBTRACT", 1.0, b.math("DIVIDE", vo.outputs[0], b.math("MAXIMUM", wn_, 1e-4)))
        cm = b.math("MAXIMUM", b.math("MINIMUM", b.math("MULTIPLY", cm, 2.0), 1.0), 0.0)
        if lim > 0:
            zr = b.node("ShaderNodeMapRange", i_From_Min=lim, i_From_Max=lim + 0.05)
            b.link(b.noise(vec, 0.33 + cs * 0.03, 4.0, 0.6), zr.inputs[0])
            cm = b.math("MULTIPLY", cm, zr.outputs[0])
        col = b.mix(b.math("MULTIPLY", cm, 0.86), col, (0.006, 0.0055, 0.005))
        h = b.math("SUBTRACT", h, b.math("MULTIPLY", cm, 0.9))
    if puddles:
        ps, plo, phi = puddles
        pn = b.math("ADD", b.noise(vec, ps, 3.0, 0.5), b.math("MULTIPLY", b.math("SUBTRACT", 0.5, h), 0.35))
        pm = b.node("ShaderNodeMapRange", i_From_Min=plo, i_From_Max=phi)
        b.link(pn, pm.inputs[0])
        wet = b.node("ShaderNodeMapRange", i_From_Min=plo - 0.08, i_From_Max=plo)
        b.link(pn, wet.inputs[0])
        col = b.mix(b.math("MULTIPLY", wet.outputs[0], 0.45), col, (0.0, 0.0, 0.0))     # ıslak kenar koyulaşır
        col = b.mix(pm.outputs[0], col, (0.026, 0.022, 0.017))     # bulanık su
        rough = b.math("MULTIPLY", rough, b.math("SUBTRACT", 1.0, b.math("MULTIPLY", wet.outputs[0], 0.86)))
        h = b.math("MULTIPLY", h, b.math("SUBTRACT", 1.0, pm.outputs[0]))     # su yüzeyi düz
    b.set("Base Color", col)
    b.set("Roughness", b.math("MINIMUM", rough, 1.0))
    b.set("Metallic", metal)
    b.bump(h, 0.6 * normal, 0.012)
    return b.mat


# ------------------------------------------------------------------ taranmış 3B modeller (Poly Haven glTF)
MODEL_DIR = os.path.join(TEX_DIR, "models")
_LIB = {}
_IMPORTED = {}
_LIB_ROOT = None


def has_model(name):
    return os.path.exists(os.path.join(MODEL_DIR, name, name + ".gltf"))


def _import_model(name):
    global _LIB_ROOT
    if name in _IMPORTED:
        return _IMPORTED[name]
    if _LIB_ROOT is None:
        _LIB_ROOT = bpy.data.collections.new("model_library")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODEL_DIR, name, name + ".gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
    _fix_alpha(name, new)
    bpy.context.view_layer.update()
    _IMPORTED[name] = new
    return new


def _fix_alpha(name, objs):
    """glTF jpg dokusunda alfa yok: Poly Haven'ın ayrı alfa haritasını (ör. *_wire_alpha_1k.jpg) Alpha girişine bağla."""
    tdir = os.path.join(MODEL_DIR, name, "textures")
    if not os.path.isdir(tdir):
        return
    alphas = [f for f in os.listdir(tdir) if "_alpha_" in f.lower()]
    dry = next((f for f in os.listdir(tdir) if "_dry_diff_" in f), None)
    done = set()
    for o in objs:
        for ms in o.material_slots:
            mt = ms.material
            if mt is None or mt.name in done or not mt.use_nodes:
                continue
            done.add(mt.name)
            bsdf = next((n for n in mt.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            if bsdf is None:
                continue
            if dry and bsdf.inputs["Base Color"].is_linked:       # bakımsız şehir: kurumuş ot rengi
                bn = bsdf.inputs["Base Color"].links[0].from_node
                if bn.bl_idname == "ShaderNodeTexImage":
                    bn.image = bpy.data.images.load(os.path.join(tdir, dry), check_existing=True)
            if not bsdf.inputs["Alpha"].is_linked:
                continue
            src = bsdf.inputs["Alpha"].links[0].from_node
            suffix = mt.name[len(name):].strip("_")          # ör. "wire"
            pick = next((f for f in alphas if suffix and ("_%s_alpha_" % suffix) in f), None) or \
                next((f for f in alphas if f.lower().startswith(name.lower() + "_alpha_")), None)
            if pick is None:
                continue
            im = bpy.data.images.load(os.path.join(tdir, pick), check_existing=True)
            im.colorspace_settings.name = "Non-Color"
            tn = mt.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = im
            if src.bl_idname == "ShaderNodeTexImage" and src.inputs["Vector"].is_linked:
                mt.node_tree.links.new(src.inputs["Vector"].links[0].from_socket, tn.inputs["Vector"])
            mt.node_tree.links.new(tn.outputs["Color"], bsdf.inputs["Alpha"])


def model_lib(name, part=None):
    """Modeli bir kez içe aktarır; part (düzenli ifade) verilirse yalnız adı eşleşen parçalar.
    Sahne dışı bir koleksiyon döner; tabanı orta-altta olacak şekilde ofsetlenir."""
    import re
    key = (name, part)
    if key in _LIB:
        return _LIB[key]
    objs = _import_model(name)
    sel = [o for o in objs if part is None or re.search(part, o.name)]
    lib = bpy.data.collections.new("lib_%s_%s" % (name, part or "all"))
    _LIB_ROOT.children.link(lib)
    for o in sel:
        lib.objects.link(o)
    pts = [o.matrix_world @ Vector(c) for o in sel if o.type == "MESH" for c in o.bound_box]
    if not pts:
        raise ValueError("model parçası yok: %s / %s" % (name, part))
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    lib.instance_offset = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    _LIB[key] = (lib, hi - lo)
    return _LIB[key]


def model_size(name, part=None):
    """Modelin metre cinsinden (x, y, z) boyutu (Blender ekseni)."""
    return model_lib(name, part)[1]


def place_model(name, x, y, z=0.0, rot=0.0, scale=1.0, coll=None, tilt=(0.0, 0.0), sink=0.0, part=None):
    """Godot px konumuna model yerleştirir. rot: Godot açısı (radyan); tilt: devrik/eğik durması için (x, y) radyan;
    sink: zemine gömülme (metre); part: modelin yalnız adı eşleşen parçaları (düzenli ifade)."""
    if not has_model(name):
        return None
    lib, _ = model_lib(name, part)
    inst = bpy.data.objects.new(name, None)
    inst.instance_type = "COLLECTION"
    inst.instance_collection = lib
    link(inst, coll or props_coll)
    inst.location = g2b(x, y, z) - Vector((0, 0, sink))
    inst.rotation_euler = (tilt[0], tilt[1], -rot)
    inst.scale = (scale, scale, scale)
    return inst
