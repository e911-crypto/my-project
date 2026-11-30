"""Анатомические тела на основе базовой модели MakeHuman (CC0, tools/blender/mh): выверенная сетка человека с правильной
топологией кистей, стоп, плеч, локтей; морфы пола (смесь азиатского и европейского типа), веса скелета, сделанные художниками.
Скелет строится по центрам суставов модели и называется так же, как в body.py (игра работает без изменений), руки и ноги
переводятся из A-позы MakeHuman в позу покоя игры (руки вдоль тела, ноги прямо). Спецодежда шьётся по облегающей оболочке
модели (helper-tights): свобода посадки, прямой силуэт куртки и брюк, складки, зоны цвета, толщина кромок, воротник.
Запуск: PYTHONPATH=<bpy> python3 body_mh.py [male|female] [--preview]  →  game/assets/bodies/<пол>_<вид>.glb
Оси Blender: X — влево у персонажа (+X — сторона L), −Y — вперёд (лицо), Z — вверх; линия зрачков 1,74 м."""
import sys, os, math, gzip, json
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body as B

MH = os.path.join(HERE, "mh")
EYE = 1.74

# ------------------------------------------------------------------ исходные данные MakeHuman
def load_obj():
    V = []; VT = []; F = []; cur = None
    with gzip.open(os.path.join(MH, "base.obj.gz"), "rt") as f:
        for ln in f:
            if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith("vt "): VT.append([float(x) for x in ln.split()[1:3]])
            elif ln.startswith("g "): cur = ln.split()[1]
            elif ln.startswith("f "):
                cs = []
                for t in ln.split()[1:]:
                    p = t.split("/"); cs.append((int(p[0]) - 1, int(p[1]) - 1 if len(p) > 1 and p[1] else -1))
                F.append((cur, cs))
    return V, VT, F

def load_target(name):
    d = {}
    with gzip.open(os.path.join(MH, name + ".target.gz"), "rt") as f:
        for ln in f:
            if not ln.strip() or ln[0] == "#": continue
            p = ln.split(); d[int(p[0])] = (float(p[1]), float(p[2]), float(p[3]))
    return d

def shaped(fem):
    """Вершины в метрах (оси Blender), с морфом пола: 50 % азиатский + 50 % европейский тип, молодой взрослый."""
    V, VT, F = load_obj()
    sex = "female" if fem else "male"
    for nm, w in (("asian-%s-young" % sex, 0.5), ("caucasian-%s-young" % sex, 0.5)):
        for i, d in load_target(nm).items():
            V[i][0] += d[0] * w; V[i][1] += d[1] * w; V[i][2] += d[2] * w
    P = [Vector((x * 0.1, -z * 0.1, y * 0.1)) for x, y, z in V]
    groups = {}
    for g, cs in F:
        s = groups.setdefault(g, set())
        for vi, _ in cs: s.add(vi)
    ground = min(P[i].z for i in groups["body"])
    eye = sum((P[i] for i in groups["joint-l-eye"]), Vector()) / len(groups["joint-l-eye"])
    k = EYE / (eye.z - ground)
    P = [Vector((p.x * k, p.y * k, (p.z - ground) * k)) for p in P]
    J = {g[6:]: sum((P[i] for i in ids), Vector()) / len(ids) for g, ids in groups.items() if g.startswith("joint-")}
    return P, VT, F, groups, J, k

# ------------------------------------------------------------------ скелет игры по суставам модели
def build_rig(J, fem):
    R = B.Rig()
    pel, sp3, sp2, nk, hd = J["pelvis"], J["spine-3"], J["spine-2"], J["neck"], J["head"]
    up = Vector((0, 0, 1))
    R.add("pelvis", pel, sp3, None)
    R.add("spine", sp3, sp2, "pelvis")
    R.add("chest", sp2, nk, "spine")
    R.add("neck", nk, hd, "chest")
    R.add("head", hd, hd + up * 0.26, "neck")
    chest_c = (J.get("l-clavicle", sp2) + J.get("r-clavicle", sp2)) * 0.5
    R.add("soft_chest", Vector((0, chest_c.y - 0.10, sp2.z + 0.06)), Vector((0, chest_c.y - 0.15, sp2.z + 0.06)), "chest")
    R.add("soft_belly", Vector((0, sp3.y - 0.10, sp3.z + 0.02)), Vector((0, sp3.y - 0.15, sp3.z + 0.02)), "spine")
    for sd, s in (("L", "l"), ("R", "r")):
        Sh, El, Wr, Mc = J[s + "-shoulder"], J[s + "-elbow"], J[s + "-hand"], J[s + "-finger-3-1"]
        R.add("upperarm." + sd, Sh, El, "chest"); R.add("forearm." + sd, El, Wr, "upperarm." + sd); R.add("hand." + sd, Wr, Mc, "forearm." + sd)
        for fi, nm in ((2, "index"), (3, "middle"), (4, "ring"), (5, "pinky"), (1, "thumb")):
            prev = "hand." + sd
            for j in range(1, 4):
                a = J["%s-finger-%d-%d" % (s, fi, j)]; b = J["%s-finger-%d-%d" % (s, fi, j + 1)]
                R.add("%s%d.%s" % (nm, j, sd), a, b, prev); prev = "%s%d.%s" % (nm, j, sd)
        Hp, Kn, An, Ft = J[s + "-upper-leg"], J[s + "-knee"], J[s + "-ankle"], J[s + "-foot-2"]
        R.add("thigh." + sd, Hp, Kn, "pelvis"); R.add("shin." + sd, Kn, An, "thigh." + sd)
        R.add("foot." + sd, An, Ft, "shin." + sd); R.add("toe." + sd, Ft, Ft + Vector((0, -0.07, 0)), "foot." + sd)
        R.add("soft_glute." + sd, Hp + Vector((0, 0.085, -0.02)), Hp + Vector((0, 0.135, -0.02)), "pelvis")
    return R

FACE = {"jaw", "eye.L", "eye.R"}
def map_bone(mb):
    """Кость MakeHuman → кость(и) игры с долями."""
    sd = mb[-1] if mb[-2:] in (".L", ".R") else ""
    base = mb[:-2] if sd else mb
    if base in ("root", "spine05", "pelvis"): return {"pelvis": 1.0}
    if base in ("spine04", "spine03"): return {"spine": 1.0}
    if base in ("spine02", "spine01", "clavicle"): return {"chest": 1.0}
    if base == "shoulder01": return {"chest": 0.45, "upperarm." + sd: 0.55}
    if base == "breast": return {"soft_chest": 0.6, "chest": 0.4}
    if base.startswith("neck"): return {"neck": 1.0}
    if base in ("upperarm01", "upperarm02"): return {"upperarm." + sd: 1.0}
    if base in ("lowerarm01", "lowerarm02"): return {"forearm." + sd: 1.0}
    if base == "wrist" or base.startswith("metacarpal"): return {"hand." + sd: 1.0}
    if base.startswith("finger"):
        f, j = base[6:].split("-"); nm = {"1": "thumb", "2": "index", "3": "middle", "4": "ring", "5": "pinky"}[f]
        return {"%s%s.%s" % (nm, j, sd): 1.0}
    if base in ("upperleg01", "upperleg02"): return {"thigh." + sd: 1.0}
    if base in ("lowerleg01", "lowerleg02"): return {"shin." + sd: 1.0}
    if base == "foot": return {"foot." + sd: 1.0}
    if base.startswith("toe"): return {"toe." + sd: 1.0}
    return {"head": 1.0}                       # голова, лицо, язык, глаза — голова игры (лицо — отдельная модель)

def game_weights():
    W = json.load(gzip.open(os.path.join(MH, "default_weights.mhw.gz"), "rt"))["weights"]
    out = {}
    for mb, lst in W.items():
        m = map_bone(mb)
        for vi, w in lst:
            d = out.setdefault(vi, {})
            for gb, k in m.items(): d[gb] = d.get(gb, 0.0) + w * k
    for vi, d in out.items():
        s = sum(d.values())
        if s > 0: out[vi] = {b: w / s for b, w in d.items() if w / s > 0.002}
    return out

# ------------------------------------------------------------------ сборка объекта Blender из групп базовой сетки
def make_obj(name, P, VT, F, groups_wanted, W, rig, arm_obj, uv=True):
    """Меш из граней групп groups_wanted; вершины — с весами игры. Возвращает объект и соответствие индексов."""
    bm = bmesh.new(); dl = bm.verts.layers.deform.verify(); uvl = bm.loops.layers.uv.verify()
    gi = {b: i for i, b in enumerate(rig.order)}
    remap = {}
    for g, cs in F:
        if g not in groups_wanted: continue
        vs = []
        for vi, ti in cs:
            if vi not in remap:
                v = bm.verts.new(P[vi]); remap[vi] = v
                for b, w in W.get(vi, {"pelvis": 1.0}).items(): v[dl][gi[b]] = w
            vs.append(remap[vi])
        if len(set(vs)) < 3: continue
        try: f = bm.faces.new(vs)
        except ValueError: continue
        f.smooth = True
        if uv:
            for lp, (vi, ti) in zip(f.loops, cs):
                if ti >= 0: lp[uvl].uv = VT[ti]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for b in rig.order: o.vertex_groups.new(name=b)
    o.parent = arm_obj; md = o.modifiers.new("Armature", "ARMATURE"); md.object = arm_obj
    return o

def make_armature(rig):
    arm = bpy.data.armatures.new("Armature"); ao = bpy.data.objects.new("Armature", arm); bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT")
    for name in rig.order:
        h, t, par = rig.bones[name]; b = arm.edit_bones.new(name); b.head = h; b.tail = t
        if par: b.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ao

# ------------------------------------------------------------------ перевод в позу покоя игры (руки вдоль тела, ноги прямо)
def _aim(ao, bname, target_dir, roll_up=None):
    """Повернуть кость так, чтобы её ось смотрела по target_dir (в осях арматуры); при roll_up — подкрутить вокруг оси,
    чтобы локальная ось Z кости смотрела как можно ближе к roll_up (ориентация ладони)."""
    pb = ao.pose.bones[bname]
    bpy.context.view_layer.update()
    M = pb.matrix.copy()                       # поза кости в осях арматуры
    cur = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(target_dir.normalized())
    R = q.to_matrix()
    if roll_up is not None:
        z_now = (R @ M.to_3x3() @ Vector((0, 0, 1)))
        ax = target_dir.normalized()
        a = z_now - ax * z_now.dot(ax); b = roll_up - ax * roll_up.dot(ax)
        if a.length > 1e-6 and b.length > 1e-6:
            ang = a.normalized().angle(b.normalized()); sgn = 1.0 if a.cross(b).dot(ax) > 0 else -1.0
            R = Matrix.Rotation(ang * sgn, 3, ax) @ R
    newM = (R @ M.to_3x3()).to_4x4(); newM.translation = M.translation
    pb.matrix = newM
    bpy.context.view_layer.update()

def to_game_rest(ao, objs, fem):
    """Руки — вниз (4° от вертикали, как в body.py), ладони к бёдрам, большой палец вперёд; ноги — прямо (бедро, колено,
    щиколотка по body.LEG_X). Деформация по весам художника запекается в сетки, поза становится позой покоя."""
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="POSE")
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        d = Vector((sg * math.sin(math.radians(B.ARM_DEG)), 0, -math.cos(math.radians(B.ARM_DEG))))
        _aim(ao, "upperarm." + sd, d); _aim(ao, "forearm." + sd, d)
        _aim(ao, "hand." + sd, d, roll_up=Vector((0, -1, 0)))
        H = ao.pose.bones["thigh." + sd].head.copy()
        K = Vector((sg * B.LEG_X[fem][1], H.y, None or 0.0)); A = Vector((sg * B.LEG_X[fem][2], H.y, 0.0))
        kz = ao.pose.bones["shin." + sd].head.z; az = ao.pose.bones["foot." + sd].head.z
        K.z = kz; A.z = az
        _aim(ao, "thigh." + sd, K - H); _aim(ao, "shin." + sd, A - ao.pose.bones["shin." + sd].head)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:                             # запечь деформацию в сетку
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        co = [v.co.copy() for v in me.vertices]; ev.to_mesh_clear()
        for v, c in zip(o.data.vertices, co): v.co = c
    heads = {pb.name: (pb.head.copy(), pb.tail.copy()) for pb in ao.pose.bones}
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in ao.data.edit_bones:              # поза → поза покоя (без поворота кости вокруг оси — валик остаётся)
        h, t = heads[eb.name]; eb.head = h; eb.tail = t
    bpy.ops.object.mode_set(mode="POSE")
    for pb in ao.pose.bones: pb.matrix_basis = Matrix.Identity(4)
    bpy.ops.object.mode_set(mode="OBJECT")

# ------------------------------------------------------------------ предпросмотр (Workbench)
def preview(path, objs):
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "OBJECT"; sc.render.resolution_x = 900; sc.render.resolution_y = 1100
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 55
    for nm, pos, tg in (("front", (0.0, -4.6, 1.0), (0, 0, 0.93)), ("side", (4.6, 0.0, 1.0), (0, 0, 0.93)), ("back", (0.0, 4.6, 1.0), (0, 0, 0.93)),
                        ("hand", (0.55, -0.55, 0.85), (0.22, 0, 0.75)), ("upper", (0.9, -1.6, 1.4), (0.05, 0, 1.3))):
        cam.location = pos; cam.rotation_euler = (Vector(tg) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = path.replace(".png", "_%s.png" % nm); bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sexes = [a for a in args if a in ("male", "female")] or ["male", "female"]
    for sex in sexes:
        fem = sex == "female"
        bpy.ops.wm.read_factory_settings(use_empty=True); B.make_materials()
        P, VT, F, groups, J, k = shaped(fem)
        rig = build_rig(J, fem); ao = make_armature(rig); W = game_weights()
        body = make_obj("mh_body", P, VT, F, {"body"}, W, rig, ao)
        tights = make_obj("mh_tights", P, VT, F, {"helper-tights"}, W, rig, ao)
        to_game_rest(ao, [body, tights], fem)
        zs = [v.co.z for v in body.data.vertices]
        print("ГОТОВО", sex, "рост %.3f м" % max(zs), "масштаб %.4f" % k, "вершин тела", len(body.data.vertices), "оболочки", len(tights.data.vertices))
        if "--preview" in sys.argv:
            tights.color = (0.2, 0.45, 0.35, 1.0); body.color = (0.85, 0.66, 0.55, 1.0)
            preview(os.path.join(HERE, "../../shots/faces/mh_%s.png" % sex), [body, tights])
