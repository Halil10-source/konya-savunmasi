"""MakeHuman (CC0) verisinden gerçek oranlı, iskeletli insan gövdesi kurar.

MPFB2 eklentisinin kodu kullanılmaz; yalnızca verisi (tex/mh, bkz. fetch_mh.sh) okunur:
  base.obj (hm08 taban gövde + yardımcı katmanlar + eklem küpleri), macrodetails hedefleri,
  rig.game_engine.json (kemik başı/kuyruğu = eklem küplerinin ortalaması) ve ağırlıklar.

Koordinatlar: OBJ y-yukarı desimetre -> Blender (x, -z, y) * 0.1 metre. Gövde -Y yönüne bakar.
"""
import bpy, bmesh, gzip, json, math, os
from mathutils import Vector, Matrix, Quaternion, Euler

MH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", "mh")
_BASE = None
_TCACHE = {}


def _load_base():
    global _BASE
    if _BASE is not None:
        return _BASE
    vs, uvs, faces, groups = [], [], [], {}
    g = None
    with open(os.path.join(MH, "base.obj")) as f:
        for line in f:
            if line.startswith("v "):
                p = line.split(); vs.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("vt "):
                p = line.split(); uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("g "):
                g = line.split()[1]
            elif line.startswith("f "):
                idx = []; tix = []
                for tok in line.split()[1:]:
                    a = tok.split("/")
                    idx.append(int(a[0]) - 1)
                    tix.append(int(a[1]) - 1 if len(a) > 1 and a[1] else -1)
                faces.append((idx, tix, g))
                groups.setdefault(g, []).append(len(faces) - 1)
    _BASE = {"v": vs, "uv": uvs, "f": faces, "g": groups}
    return _BASE


def _target(rel):
    if rel in _TCACHE:
        return _TCACHE[rel]
    out = []
    p = os.path.join(MH, "targets", rel)
    with gzip.open(p, "rt") as f:
        for line in f:
            s = line.split()
            if len(s) == 4 and not line.startswith("#"):
                out.append((int(s[0]), float(s[1]), float(s[2]), float(s[3])))
    _TCACHE[rel] = out
    return out


def _split3(x, lo, mid, hi):
    """0..1 değeri -> {lo: w, mid: w, hi: w} (0.5 = orta)."""
    if x < 0.5:
        return {lo: 1 - 2 * x, mid: 2 * x}
    return {mid: 2 - 2 * x, hi: 2 * x - 1}


def macro_targets(gender=1.0, age=0.5, muscle=0.5, weight=0.5, height=0.5, prop=0.5, race=None):
    """MakeHuman makro karışımı -> [(hedef_yolu, ağırlık)]."""
    race = race or {"caucasian": 1.0}
    gw = {"female": 1 - gender, "male": gender}
    if age < 0.5:
        aw = {"child": 1 - (age - 0.1875) / 0.3125, "young": (age - 0.1875) / 0.3125}
    else:
        aw = {"young": 1 - (age - 0.5) * 2, "old": (age - 0.5) * 2}
    mw = _split3(muscle, "minmuscle", "averagemuscle", "maxmuscle")
    ww = _split3(weight, "minweight", "averageweight", "maxweight")
    hw = {"minheight": max(0, 1 - 2 * height), "maxheight": max(0, 2 * height - 1)}
    out = []
    for gk, gv in gw.items():
        for ak, av in aw.items():
            if gv * av <= 1e-4:
                continue
            for rk, rv in race.items():
                out.append(("macrodetails/%s-%s-%s.target.gz" % (rk, gk, ak), rv * gv * av))
            for mk, mv in mw.items():
                for wk, wv in ww.items():
                    base = gv * av * mv * wv
                    if base <= 1e-4:
                        continue
                    out.append(("macrodetails/universal-%s-%s-%s-%s.target.gz" % (gk, ak, mk, wk), base))
                    for hk, hv in hw.items():
                        if hv > 1e-4:
                            out.append(("macrodetails/height/%s-%s-%s-%s-%s.target.gz" % (gk, ak, mk, wk, hk), base * hv))
                    if ak != "baby" and prop > 0.5:
                        out.append(("macrodetails/proportions/%s-%s-%s-%s-idealproportions.target.gz" % (gk, ak, mk, wk), base * (prop - 0.5) * 2))
    return [(t, w) for t, w in out if w > 1e-4]


def _to_b(v):
    return Vector((v[0] * 0.1, -v[2] * 0.1, v[1] * 0.1))


class Human:
    """Gövde mesh'i + game_engine iskeleti. `extra` = [(hedef_yolu, ağırlık)] ek şekil hedefleri."""

    def __init__(self, name="human", gender=1.0, age=0.5, muscle=0.5, weight=0.5, height=0.5, prop=0.5,
                 race=None, extra=(), keep=("body",), collection=None, arms_down=0.0):
        B = _load_base()
        co = [list(v) for v in B["v"]]
        for rel, w in macro_targets(gender, age, muscle, weight, height, prop, race) + list(extra):
            for i, dx, dy, dz in _target(rel):
                c = co[i]; c[0] += dx * w; c[1] += dy * w; c[2] += dz * w
        self.co = [_to_b(c) for c in co]
        # eklem noktaları
        self.joints = {}
        for g, fl in B["g"].items():
            if g.startswith("joint-"):
                ids = {i for fi in fl for i in B["f"][fi][0]}
                self.joints[g] = sum((self.co[i] for i in ids), Vector()) / len(ids)
        ground = self.joints["joint-ground"].z
        lowest = min(self.co[i].z for fi in B["g"]["body"] for i in B["f"][fi][0])
        self.dz = -lowest
        for c in self.co:
            c.z += self.dz
        for k in self.joints:
            self.joints[k].z += self.dz
        self.coll = collection or bpy.context.scene.collection
        self.name = name
        self.arm = self._make_rig()
        if arms_down:
            self._rerest(arms_down)
        self.meshes = {}
        for k in keep:
            self.meshes[k] = self.make_mesh(k, [k] if isinstance(k, str) else k)

    def _rerest(self, deg):
        """Kolları A-pozundan aşağı indirip bunu yeni dinlenme pozu yap (dirsek/bilek eksenleri doğal kalsın)."""
        B = _load_base()
        self.rot("upperarm_l", y=deg); self.rot("upperarm_r", y=-deg)
        self.rot("clavicle_l", y=deg * 0.12); self.rot("clavicle_r", y=-deg * 0.12)
        tmp = self.make_mesh("tmp_all", list(B["g"].keys()))
        bpy.context.view_layer.update()
        ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        idx = [0] * len(me.vertices); tmp.data.attributes["mh_index"].data.foreach_get("value", idx)
        for k, v in enumerate(me.vertices):
            self.co[idx[k]] = v.co.copy()
        ev.to_mesh_clear()
        bpy.data.objects.remove(tmp, do_unlink=True)
        for g, fl in B["g"].items():
            if g.startswith("joint-"):
                ids = {i for fi in fl for i in B["f"][fi][0]}
                self.joints[g] = sum((self.co[i] for i in ids), Vector()) / len(ids)
        ad = self.arm.data
        bpy.data.objects.remove(self.arm, do_unlink=True); bpy.data.armatures.remove(ad)
        self.arm = self._make_rig()

    # -- iskelet --
    def _end(self, info):
        if info["strategy"] == "CUBE":
            return self.joints[info["cube_name"]].copy()
        ids = info["vertex_indices"]
        return sum((self.co[i] for i in ids), Vector()) / len(ids)

    def _make_rig(self):
        rig = json.load(open(os.path.join(MH, "rig.game_engine.json")))
        ad = bpy.data.armatures.new(self.name + "_rig")
        ob = bpy.data.objects.new(self.name + "_rig", ad)
        self.coll.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        ebs = {}
        for bn, d in rig.items():
            eb = ad.edit_bones.new(bn)
            eb.head = self._end(d["head"]); eb.tail = self._end(d["tail"])
            if (eb.tail - eb.head).length < 1e-4:
                eb.tail = eb.head + Vector((0, 0, 0.05))
            eb.roll = d.get("roll", 0.0)
            ebs[bn] = eb
        for bn, d in rig.items():
            if d["parent"]:
                ebs[bn].parent = ebs[d["parent"]]
                ebs[bn].use_connect = bool(d.get("use_connect")) and (ebs[bn].head - ebs[d["parent"]].tail).length < 1e-4
        # Root: zeminde, yukarı bakan küçük kemik (yerleştirme için)
        r = ebs["Root"]; r.head = Vector((0, 0, 0)); r.tail = Vector((0, 0.15, 0)); r.roll = 0
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in ob.pose.bones:
            pb.rotation_mode = "QUATERNION"
        self.rest = {b.name: b.matrix_local.to_3x3().copy() for b in ad.bones}
        return ob

    # -- mesh --
    def make_mesh(self, name, groups, weights=True, offset=0.0, mats=None, face_filter=None):
        """İstenen OBJ gruplarından (body, helper-tights, helper-skirt, helper-hair...) iskelete bağlı mesh.
        face_filter(ids) -> bool: özgün vertex indeksleriyle yüz seçimi."""
        B = _load_base()
        fids = [fi for g in groups for fi in B["g"].get(g, [])]
        if face_filter is not None:
            fids = [fi for fi in fids if face_filter(B["f"][fi][0])]
        used = sorted({i for fi in fids for i in B["f"][fi][0]})
        remap = {o: n for n, o in enumerate(used)}
        me = bpy.data.meshes.new(self.name + "_" + name)
        me.from_pydata([self.co[i] for i in used], [], [[remap[i] for i in B["f"][fi][0]] for fi in fids])
        uvl = me.uv_layers.new(name="UV")
        k = 0
        for fi in fids:
            for t in B["f"][fi][1]:
                uvl.data[k].uv = B["uv"][t] if t >= 0 else (0, 0)
                k += 1
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new(self.name + "_" + name, me)
        self.coll.objects.link(ob)
        ob["mh_index"] = 1
        # özgün indeks (ağırlık ve seçim için)
        attr = me.attributes.new("mh_index", "INT", "POINT")
        attr.data.foreach_set("value", used)
        if offset:
            me.update()
            nrm = [v.normal.copy() for v in me.vertices]
            for v, n in zip(me.vertices, nrm):
                v.co += n * offset
        rest = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        for k2, v in enumerate(me.vertices):
            rest.data[k2].vector = v.co
        if weights:
            self._weights(ob, remap)
            mod = ob.modifiers.new("arm", "ARMATURE"); mod.object = self.arm
        ob.parent = self.arm
        for m in (mats or []):
            me.materials.append(m)
        return ob

    def _weights(self, ob, remap):
        if not hasattr(self, "_W"):
            self._W = json.load(open(os.path.join(MH, "weights.game_engine.json")))["weights"]
        for bn, lst in self._W.items():
            vg = None
            for i, w in lst:
                j = remap.get(i)
                if j is None:
                    continue
                if vg is None:
                    vg = ob.vertex_groups.new(name=bn)
                vg.add([j], w, "REPLACE")

    def dominant_bone(self):
        """özgün vertex indeksi -> en ağır kemik adı."""
        if not hasattr(self, "_W"):
            self._W = json.load(open(os.path.join(MH, "weights.game_engine.json")))["weights"]
        best = {}
        for bn, lst in self._W.items():
            for i, w in lst:
                if w > best.get(i, ("", 0))[1]:
                    best[i] = (bn, w)
        return {i: b for i, (b, w) in best.items()}

    # -- poz --
    def reset_pose(self):
        for pb in self.arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)

    def rot(self, bone, x=0.0, y=0.0, z=0.0, order="XYZ"):
        """Kemiği iskelet dinlenme eksenlerinde (X yan, Y geri, Z yukarı; gövde -Y'ye bakar) derece cinsinden döndür."""
        R = Euler((math.radians(x), math.radians(y), math.radians(z)), order).to_matrix()
        M = self.rest[bone]
        q = (M.inverted() @ R @ M).to_quaternion()
        pb = self.arm.pose.bones[bone]
        pb.rotation_quaternion = q @ pb.rotation_quaternion

    def move(self, bone, dx=0.0, dy=0.0, dz=0.0):
        """Kemiği iskelet uzayında kaydır (metre)."""
        M = self.rest[bone]
        pb = self.arm.pose.bones[bone]
        pb.location = Vector(pb.location) + M.inverted() @ Vector((dx, dy, dz))

    def bone_head(self, bone):
        return self.arm.matrix_world @ self.arm.pose.bones[bone].head

    def height(self):
        return self.joints["joint-head-2"].z
