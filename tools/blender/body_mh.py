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
    morphs = [("asian-%s-young" % sex, 0.5), ("caucasian-%s-young" % sex, 0.5)]
    if fem: morphs.append(("universal-female-young-averagemuscle-minweight", 0.35))     # женщины стройнее
    for nm, w in morphs:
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
    # привязка головы по фото: центр черепа на высоте зрачков; шея модели головы на 2,9 см позади этой точки —
    # ставим её точно на ось шеи тела (середина между суставами шеи и головы)
    eye = (J["l-eye"] + J["r-eye"]) * 0.5
    anchor = Vector((0.0, (J["neck"].y + J["head"].y) * 0.5 - 0.029, eye.z))
    R.add("eyes", anchor, anchor + Vector((0, -0.05, 0)), "head")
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

def _palm_to_thigh(ao, sd, sg, back=0.30):
    """Ладонь к бедру: кисть поворачивается вокруг своей оси так, чтобы линия костяшек (мизинец → указательный) смотрела
    вперёд, с естественным разворотом ладони чуть назад (back, рад.); большой палец впереди."""
    bpy.context.view_layer.update()
    pb = ao.pose.bones["hand." + sd]
    ax = (pb.tail - pb.head).normalized()
    across = ao.pose.bones["index1." + sd].head - ao.pose.bones["pinky1." + sd].head
    a = (across - ax * across.dot(ax)).normalized()
    tgt = Matrix.Rotation(-sg * back, 3, ax) @ Vector((0, -1, 0))
    tgt = (tgt - ax * tgt.dot(ax)).normalized()
    ang = a.angle(tgt); sgn = 1.0 if a.cross(tgt).dot(ax) > 0 else -1.0
    M = pb.matrix.copy(); R = Matrix.Rotation(ang * sgn, 3, ax)
    newM = (R @ M.to_3x3()).to_4x4(); newM.translation = M.translation
    pb.matrix = newM
    bpy.context.view_layer.update()

def _hip_x(objs, z0=0.6, z1=0.95):
    """Наибольшая полуширина таза/бёдер (по облегающей оболочке) на высоте кистей."""
    m = 0.0
    for o in objs:
        if o.name != "mh_tights": continue
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
        for v in me.vertices:
            if z0 < v.co.z < z1: m = max(m, abs(v.co.x))
        ev.to_mesh_clear()
    return m

def to_game_rest(ao, objs, fem):
    """Ноги — прямо (бедро, колено, щиколотка по body.LEG_X); руки — вдоль тела: плечо почти вертикально, предплечье
    с углом отведения в локте (кисть снаружи бёдер), ладони к бёдрам, большой палец вперёд. Деформация по весам
    художника запекается в сетки, поза становится позой покоя."""
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="POSE")
    # ноги — прямо (сначала), затем руки: плечо почти вертикально, предплечье — с «углом отведения» в локте так, чтобы
    # кисть шла снаружи бёдер с зазором 1,2 см от брюк (у женщин бёдра шире — угол больше)
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        H = ao.pose.bones["thigh." + sd].head.copy()
        K = Vector((sg * B.LEG_X[fem][1], H.y, ao.pose.bones["shin." + sd].head.z)); A = Vector((sg * B.LEG_X[fem][2], H.y, ao.pose.bones["foot." + sd].head.z))
        _aim(ao, "thigh." + sd, K - H); _aim(ao, "shin." + sd, A - ao.pose.bones["shin." + sd].head)
    bpy.context.view_layer.update()
    hip = _hip_x(objs) + 0.022 + 0.012                                     # брюки + зазор
    up_deg = 6.0 if fem else 5.0
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        d = Vector((sg * math.sin(math.radians(up_deg)), 0, -math.cos(math.radians(up_deg))))
        _aim(ao, "upperarm." + sd, d)
        bpy.context.view_layer.update()
        E = ao.pose.bones["forearm." + sd].head
        Lf = ao.pose.bones["forearm." + sd].length + ao.pose.bones["hand." + sd].length * 0.6
        need = (hip + 0.014 - abs(E.x)) / max(0.05, Lf)
        a = math.degrees(math.asin(max(-0.9, min(0.9, need))))
        a = max(a, 12.0 if fem else 8.0); a = min(a, 24.0)
        df = Vector((sg * math.sin(math.radians(a)), 0, -math.cos(math.radians(a))))
        _aim(ao, "forearm." + sd, df); _aim(ao, "hand." + sd, df)
        _palm_to_thigh(ao, sd, sg)
        print("РУКА", sd, "плечо %.0f°, предплечье %.0f° от вертикали, бёдра с брюками %.3f м" % (up_deg, a, hip))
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

# ------------------------------------------------------------------ спецодежда по оболочке
from mathutils.bvhtree import BVHTree

def _w(dw, gi, names): return sum(dw.get(gi[n], 0.0) for n in names)

def tights_dense(tights, levels=2):
    """Оболочка с подразбиением Катмулла–Кларка (веса костей интерполируются) — гладкая плотная основа одежды."""
    sb = tights.modifiers.new("sub", "SUBSURF"); sb.levels = levels; sb.render_levels = levels
    tights.modifiers.move(len(tights.modifiers) - 1, 0)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(tights.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    tights.modifiers.remove(sb)
    return me

def garment(me, rig, fem, J):
    """Из плотной оболочки — куртка и брюки: свобода посадки по нормали, прямой силуэт (куртка не облегает талию,
    брюки прямые от колена), складки ткани. Возвращает (куртка bmesh, брюки bmesh, служебные данные)."""
    gi = {b: i for i, b in enumerate(rig.order)}
    ARM = ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]; HAND = ["hand.L", "hand.R"] + [n for n in rig.order if n[:-2] in
           ("thumb1", "thumb2", "thumb3", "index1", "index2", "index3", "middle1", "middle2", "middle3", "ring1", "ring2", "ring3", "pinky1", "pinky2", "pinky3")]
    LEG = ["thigh.L", "thigh.R", "shin.L", "shin.R"]; FOOT = ["foot.L", "foot.R", "toe.L", "toe.R"]
    hem = HEM[fem]; top_tr = TR_TOP[fem]
    out = {}
    for part in ("jacket", "trousers"):
        bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.verify()
        bm.normal_update()
        kill = []
        for f in bm.faces:
            c = f.calc_center_median(); dw = [v[dl] for v in f.verts]
            hand = sum(_w(d, gi, HAND) for d in dw) / len(dw); arm = sum(_w(d, gi, ARM) for d in dw) / len(dw)
            foot = sum(_w(d, gi, FOOT) for d in dw) / len(dw)
            if part == "jacket": bad = hand > 0.25 or (c.z < hem and arm < 0.5) or c.z > J["neck"].z + 0.005
            else: bad = arm > 0.3 or hand > 0.1 or c.z > top_tr or c.z < 0.085 or foot > 0.35
            if bad: kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.normal_update()
        # свобода посадки (м): куртка — утеплённая, брюки — свободные
        for v in bm.verts:
            d = v[dl]; arm = _w(d, gi, ARM); leg = _w(d, gi, LEG); z = v.co.z
            if part == "jacket":
                e = 0.016 if arm > 0.5 else 0.024 + 0.006 * max(0.0, v.normal.y)     # спина свободнее (пройма, движение)
            else:
                seat = B.sm(0.70, 0.80, z) * (1.0 - B.sm(0.96, 1.0, z)) * max(0.0, v.normal.y)   # сиденье — облегает
                e = (0.019 + 0.004 * B.sm(0.5, 0.2, z) - 0.012 * seat) * (1.0 - 0.55 * B.sm(top_tr - 0.1, top_tr - 0.025, z))   # сиденье — плотная посадка (≈7 мм); у пояса — к телу
            v.co = v.co + v.normal * e
        # ткань не облегает рельеф тела: сглаживание (края — подол, манжеты, горловина — на месте)
        inner = [v for v in bm.verts if not v.is_boundary]
        for _ in range(4 if part == "trousers" else 6):
            bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        # прямой силуэт: куртка ниже груди не уже груди (по углам), брюки ниже колена не уже колена
        if part == "jacket":
            NB = 72; sl = [0.0] * NB
            for v in bm.verts:
                if _w(v[dl], gi, ARM) > 0.4: continue
                z = v.co.z; ph = math.atan2(-v.co.y, v.co.x); k = int((ph + math.pi) / (2 * math.pi) * NB) % NB
                if 1.24 < z < 1.34: sl[k] = max(sl[k], Vector((v.co.x, v.co.y)).length)
            sl = _circ_smooth(sl, 3)
            for v in bm.verts:
                if _w(v[dl], gi, ARM) > 0.4: continue
                z = v.co.z
                if z >= 1.28: continue
                ph = math.atan2(-v.co.y, v.co.x)
                rmin = _circ_at(sl, ph) * (0.965 - 0.08 * (1.28 - z)) * (0.97 if fem else 1.0)
                r = Vector((v.co.x, v.co.y)).length
                if r < rmin and r > 1e-4:
                    t = B.sm(1.28, 1.16, z); nr = lerp_(r, rmin, t); v.co.x *= nr / r; v.co.y *= nr / r
        else:
            for sd, sg in (("L", 1.0), ("R", -1.0)):
                Hp = J[("l" if sg > 0 else "r") + "-upper-leg"]; gr = {}
                for v in bm.verts:
                    if v.co.x * sg <= 0.0: continue
                    if 0.80 < v.co.z < 0.90 and v.co.y > Hp.y:
                        k2 = int(max(0.0, min(0.999, (v.co.x * sg) / 0.2)) * 10)
                        gr[k2] = max(gr.get(k2, -1.0), v.co.y)
                for v in bm.verts:
                    if v.co.x * sg <= 0.0 or not (0.56 < v.co.z <= 0.86) or v.co.y <= Hp.y: continue
                    k2 = int(max(0.0, min(0.999, (v.co.x * sg) / 0.2)) * 10)
                    if k2 in gr:
                        t = B.sm(0.56, 0.84, v.co.z) * 0.15   # плотная посадка: ткань едва сглаживает подъягодичную складку
                        tgt = lerp_(v.co.y, gr[k2] - 0.02 * (0.86 - v.co.z) / 0.3, t)
                        if tgt > v.co.y: v.co.y = tgt
                Kn = J[("l" if sg > 0 else "r") + "-knee"]; NK = 48; kr = [0.0] * NK
                for v in bm.verts:
                    if _w(v[dl], gi, ["thigh." + sd, "shin." + sd]) < 0.5: continue
                    if abs(v.co.z - Kn.z) < 0.03:
                        ph = math.atan2(-(v.co.y - Kn.y), v.co.x - Kn.x); k = int((ph + math.pi) / (2 * math.pi) * NK) % NK
                        kr[k] = max(kr[k], Vector((v.co.x - Kn.x, v.co.y - Kn.y)).length)
                kr = _circ_smooth(kr, 3)
                for v in bm.verts:
                    if _w(v[dl], gi, ["shin." + sd]) < 0.5 or v.co.z > Kn.z: continue
                    ph = math.atan2(-(v.co.y - Kn.y), v.co.x - Kn.x)
                    # ось голени смещается к щиколотке — радиус считаем от оси на высоте вершины
                    An = J[("l" if sg > 0 else "r") + "-ankle"]; t = (Kn.z - v.co.z) / max(0.01, Kn.z - An.z)
                    ax = Kn.lerp(An, max(0.0, min(1.0, t)))
                    rel = Vector((v.co.x - ax.x, v.co.y - ax.y)); r = rel.length; rmin = _circ_at(kr, ph) * 0.93
                    if r < rmin and r > 1e-4: rel *= rmin / r; v.co.x = ax.x + rel.x; v.co.y = ax.y + rel.y
        inner = [v for v in bm.verts if not v.is_boundary]
        for _ in range(3): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        # ровные края
        for v in bm.verts:
            if not v.is_boundary: continue
            d = v[dl]; arm = _w(d, gi, ARM)
            if part == "jacket":
                if arm > 0.4:
                    sg = 1.0 if v.co.x > 0 else -1.0; s_ = "l" if sg > 0 else "r"
                    El, Wr = J[s_ + "-elbow"], J[s_ + "-hand"]; dd = (Wr - El).normalized(); L = (Wr - El).length - 0.012
                    v.co = v.co + dd * (L - (v.co - El).dot(dd))                         # манжета — поперёк руки
                elif v.co.z > 1.2:
                    front = max(0.0, -v.co.y / max(0.01, Vector((v.co.x, v.co.y)).length))
                    v.co.z = J["neck"].z - 0.03 - 0.025 * front * front                   # горловина: спереди ниже
                else: v.co.z = hem                                                          # подол
            else:
                v.co.z = 0.085 if v.co.z < 0.5 else top_tr
        bm.normal_update()
        # складки ткани
        for v in bm.verts:
            d = v[dl]; p = v.co
            if part == "jacket":
                aw = _w(d, gi, ARM)
                if aw > 0.5:
                    sg = 1.0 if p.x > 0 else -1.0; s_ = "l" if sg > 0 else "r"
                    Sh, El = J[s_ + "-shoulder"], J[s_ + "-elbow"]; dd = Vector((sg * math.sin(math.radians(B.ARM_DEG)), 0, -math.cos(math.radians(B.ARM_DEG))))
                    up = _w(d, gi, ["upperarm.L", "upperarm.R"]) >= _w(d, gi, ["forearm.L", "forearm.R"])
                    base = Sh if up else El; s1 = (p - base).dot(dd) + (0.03 if up else 0.0)
                    rel = p - base - dd * (p - base).dot(dd); th = math.atan2(-rel.y, rel.x)
                    off = B.fold_sleeve(sg, 1.0 + sg, up)(s1, th, p)
                else: off = B.fold_torso(p) * 0.45 * B.sm(J["neck"].z - 0.03, J["neck"].z - 0.10, p.z)
                off *= 0.55 if aw > 0.5 else 1.0
            else:
                sg = 1.0 if p.x > 0 else -1.0; s_ = "l" if sg > 0 else "r"
                Hp, An = J[s_ + "-upper-leg"], J[s_ + "-ankle"]; t = (Hp.z - p.z) / max(0.01, Hp.z - An.z)
                ax = Hp.lerp(An, max(0.0, min(1.0, t))); th = math.atan2(-(p.y - ax.y), p.x - ax.x)
                off = B.fold_leg(sg, 3.0 + sg)(0.0, th, p) * 0.6 if p.z < 0.98 else 0.0
            v.co = v.co + v.normal * off
        bm.normal_update()
        out[part] = bm
    return out["jacket"], out["trousers"]

HEM = {False: 0.885, True: 1.12}         # подгиб куртки: у женщин укороченная куртка (до нижних рёбер)
TR_TOP = {False: 0.985, True: 1.17}      # верх брюк: у женщин высокая талия (пояс уходит под куртку на 5 см)
def lerp_(a, b, t): return a + (b - a) * t
def _circ_smooth(a, it):
    """Пустые сектора — от соседей, затем сглаживание по кругу (без ступенек между секторами)."""
    n = len(a); a = list(a)
    for _ in range(n):
        if all(x > 0 for x in a): break
        a = [a[i] if a[i] > 0 else max(a[(i - 1) % n], a[(i + 1) % n]) for i in range(n)]
    for _ in range(it): a = [(a[(i - 1) % n] + 2 * a[i] + a[(i + 1) % n]) / 4 for i in range(n)]
    return a
def _circ_at(a, ph):
    n = len(a); f = (ph + math.pi) / (2 * math.pi) * n - 0.5; i = int(math.floor(f)); t = f - i
    return a[i % n] * (1 - t) + a[(i + 1) % n] * t

def boots_mh(body, rig, J, fem):
    """Рабочие ботинки по анатомической стопе: объём над стопой (свобода 1,1 см), подносок, подъём, голенище до 0,2 м;
    подошва 3 см с каблуком и выемкой под сводом, рант. Материалы: верх — m_boot, подошва — m_sole."""
    gi = {b: i for i, b in enumerate(rig.order)}; FOOT = ["foot.L", "foot.R", "toe.L", "toe.R"]
    bm = bmesh.new(); bm.from_mesh(body.data); dl = bm.verts.layers.deform.verify()
    kill = [f for f in bm.faces if f.calc_center_median().z > 0.2 or sum(_w(v[dl], gi, ["hand.L", "hand.R", "forearm.L", "forearm.R"]) for v in f.verts) > 0.5]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        sg = 1.0 if v.co.x > 0 else -1.0; An = J[("l" if sg > 0 else "r") + "-ankle"]
        fwd = max(0.0, An.y - 0.06 - v.co.y)                            # насколько вершина впереди подъёма
        v.co = v.co + v.normal * (0.011 + 0.006 * B.sm(0.0, 0.08, fwd))
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(12): bmesh.ops.smooth_vert(bm, verts=inner, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for v in bm.verts:
        sg = 1.0 if v.co.x > 0 else -1.0; An = J[("l" if sg > 0 else "r") + "-ankle"]
        fwd = An.y - v.co.y
        if fwd > 0.09 and v.co.z > 0.03: v.co.z += 0.010 * B.sm(0.09, 0.2, fwd) * B.sm(0.03, 0.06, v.co.z)   # объёмный подносок
        if v.co.z < 0.03: v.co.z = 0.03                                 # стелька — по верху подошвы
        if v.is_boundary: v.co.z = 0.2
    for f in bm.faces: f.material_index = B.mi("m_boot")
    bm.normal_update()
    # подошва: низ ботинка выдавливается вниз до земли, по краю — рант 4 мм
    bottom = [f for f in bm.faces if f.normal.z < -0.6 and f.calc_center_median().z < 0.034]
    if bottom:
        ex = bmesh.ops.extrude_face_region(bm, geom=bottom)
        nv = [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]
        for v in nv:
            sg = 1.0 if v.co.x > 0 else -1.0; An = J[("l" if sg > 0 else "r") + "-ankle"]
            fwd = An.y - v.co.y
            arch = B.sm(0.02, 0.05, fwd) * (1.0 - B.sm(0.08, 0.12, fwd))   # выемка под сводом: каблук отделён
            v.co.z = 0.0 + 0.007 * arch
            c = Vector((An.x, An.y - 0.07, 0.0)); d = Vector((v.co.x - c.x, v.co.y - c.y, 0.0))
            if d.length > 1e-6: v.co += d.normalized() * 0.004
        for f in bm.faces:
            if any(v in nv for v in f.verts): f.material_index = B.mi("m_sole")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    boundary_rim(bm, 0.004)
    return bm

def zones(bm, part, kind, fem, rig, J):
    """Цветовые зоны ткани по месту (как у образцов спецодежды заказчика): подгиб, воротник, манжеты, полосы, кокетка."""
    gi = {b: i for i, b in enumerate(rig.order)}; dl = bm.verts.layers.deform.verify()
    mi = B.mi
    for f in bm.faces:
        c = f.calc_center_median(); dw = [v[dl] for v in f.verts]
        arm = sum(_w(d, gi, ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]) for d in dw) / len(dw)
        m = mi("m_main")
        if part == "jacket" and False:
            if arm > 0.5:
                sg = 1.0 if c.x > 0 else -1.0; s_ = "l" if sg > 0 else "r"
                El, Wr = J[s_ + "-elbow"], J[s_ + "-hand"]; dd = (Wr - El).normalized(); s1 = (c - El).dot(dd); L = (Wr - El).length
                if L - 0.028 < s1: m = mi("m_zone") if kind == "itr" else mi("m_main")              # манжета
                elif 0.10 < s1 < 0.14: m = mi("m_reflect")                                         # полоса на предплечье
                elif kind == "itr" and -0.20 < s1 < -0.16: m = mi("m_reflect")                    # полоса на плече (ИТР)
            else:
                z = c.z
                if kind == "itr":
                    if z < 0.885 + 0.07: m = mi("m_zone")                                          # жёлтый подгиб
                else:
                    if 1.425 < z < 1.46: m = mi("m_reflect")
                    elif 1.46 <= z < 1.55: m = mi("m_zone")                                        # оранжевая кокетка
        f.material_index = m

def boundary_rim(bm, depth=0.0045, mat=None):
    """Толщина ткани по открытым краям (подол, манжеты, низ брюк, горловина): край заворачивается внутрь."""
    bm.normal_update()
    edges = [e for e in bm.edges if e.is_boundary]
    vmap = {}
    for e in edges:
        for v in e.verts:
            if v in vmap: continue
            nv = bm.verts.new(v.co - v.normal * depth); vmap[v] = nv
            for k, w in v[bm.verts.layers.deform.verify()].items(): nv[bm.verts.layers.deform.verify()][k] = w
    for e in edges:
        a, b = e.verts; f0 = e.link_faces[0]
        try: f = bm.faces.new((b, a, vmap[a], vmap[b]))
        except ValueError: continue
        f.material_index = f0.material_index if mat is None else mat; f.smooth = True
        if f.normal.dot(f0.normal) < -0.5: f.normal_flip()

def collar(bm, J, kind, h=0.045):
    """Стоячий воротник: верхний край горловины выдавлен вверх и чуть наружу."""
    dl = bm.verts.layers.deform.verify(); bm.normal_update()
    top = [e for e in bm.edges if e.is_boundary and min(v.co.z for v in e.verts) > J["neck"].z - 0.09]
    # край горловины у сетки одежды MakeHuman идёт зубцами (по высоте и радиусу) — воротник из него выходил «гофрированным».
    # Край сглаживается: высота и удаление от оси шеи — среднее по соседям в секторе ±17°; верх воротника — ровный овал.
    ny = J["neck"].y
    bv = list({v for e in top for v in e.verts})
    data = [(v, math.atan2(v.co.x, -(v.co.y - ny)), math.hypot(v.co.x, v.co.y - ny), v.co.z) for v in bv]
    smoothed = {}
    for v, a, r, z in data:
        ws = zs = rs = 0.0
        for v2, a2, r2, z2 in data:
            da = abs((a2 - a + math.pi) % (2 * math.pi) - math.pi)
            if da < 0.30: w = 1.0 - da / 0.30; ws += w; zs += w * z2; rs += w * r2
        smoothed[v] = (zs / ws, rs / ws, a)
    for v, (zz, rr, a) in smoothed.items():
        v.co = Vector((math.sin(a) * rr, ny - math.cos(a) * rr, zz))
    vmap = {}
    for e in top:
        for v in e.verts:
            if v in vmap: continue
            zz, rr, a = smoothed[v]
            top_z = J["neck"].z + h - 0.012
            nv = bm.verts.new(Vector((math.sin(a) * (rr + 0.004), ny - math.cos(a) * (rr + 0.004), top_z)))
            for k, w in v[dl].items(): nv[dl][k] = w
            nv[dl][rig_index_cache["neck"]] = 0.5
            vmap[v] = nv
    made = []
    for e in top:
        a, b = e.verts
        try: f = bm.faces.new((a, b, vmap[b], vmap[a]))
        except ValueError: continue
        f.material_index = B.mi("m_zone") if kind == "itr" else B.mi("m_main"); f.smooth = True; made.append(f)
    bm.normal_update()
    for f in made:                                   # нормаль воротника — наружу от оси шеи
        c = f.calc_center_median(); out = Vector((c.x, c.y - J["neck"].y, 0.0))
        if f.normal.dot(out) < 0: f.normal_flip()
    # развёртка воротника (в метрах: по окружности и по высоте) — без неё касательные для карты нормалей ткани
    # вырождались, и каждая полоска воротника затенялась по-своему («гофре»)
    uvl = bm.loops.layers.uv.active
    if uvl is not None:
        for f in made:
            for lp in f.loops:
                v = lp.vert; a = math.atan2(v.co.x, -(v.co.y - ny))
                lp[uvl].uv = (a * 0.065, v.co.z)
rig_index_cache = {}

def hands_bm(body, rig):
    """Кисти из анатомической модели: всё, что весит на кисть и пальцы, плюс запас предплечья под манжету."""
    gi = {b: i for i, b in enumerate(rig.order)}
    HAND = [n for n in rig.order if n.startswith(("hand.", "thumb", "index", "middle", "ring", "pinky"))]
    bm = bmesh.new(); bm.from_mesh(body.data); dl = bm.verts.layers.deform.verify()
    kill = [f for f in bm.faces if sum(_w(v[dl], gi, HAND) + 0.6 * _w(v[dl], gi, ["forearm.L", "forearm.R"]) * (1.0 if v.co.z < 0.92 else 0.0) for v in f.verts) / len(f.verts) < 0.3]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    for f in bm.faces: f.material_index = B.mi("m_skin")
    return bm

def _foot_dims(body, rig, sg):
    """Размеры стопы по анатомической модели: пятка, кончик пальцев, ширина (м)."""
    vs = [v.co for v in body.data.vertices if v.co.z < 0.09 and v.co.x * sg > 0.02]
    return max(v.y for v in vs), min(v.y for v in vs), max(v.x * sg for v in vs) - min(v.x * sg for v in vs), sum(v.x for v in vs) / len(vs)

def _stitch(M, bvh, pts, out, bone, offs=(0.0,), r=0.00045):
    """Строчка по поверхности ботинка: точки линии проецируются на кожу (луч снаружи), нитка — тонкий валик; offs — смещения
    параллельных рядов (двойная строчка) поперёк линии."""
    for off in offs:
        line = []
        for i, p_ in enumerate(pts):
            a = Vector(pts[max(0, i - 1)]); c = Vector(pts[min(len(pts) - 1, i + 1)]); tg = (c - a).normalized()
            o = Vector(out(p_)); side = tg.cross(o).normalized()
            q = Vector(p_) + side * off
            h = bvh.ray_cast(q + o * 0.03, -o, 0.06)
            if h[0] is not None: line.append(h[0] + h[1] * 0.0004 * (1 if h[1].dot(o) > 0 else -1))
        if len(line) >= 2: B.tube(M, line, [(r, r, r, 0)] * len(line), [{bone: 1.0}] * len(line), B.mi("m_stitch"), seg=4)

def boots_massive(M, body, rig, J, fem):
    """Защитный ботинок по образцу заказчика (средняя высота, чёрная зернистая кожа): объёмный верх с высоким скруглённым
    подноском и резиновым бампером, голенище с двойным мягким кантом и серой подкладкой, язычок, задник; контрастная двойная
    строчка по швам; пять пар D-образных петель и шнурок крест-накрест; двухцветная подошва — чёрная промежуточная,
    серая подмётка с грунтозацепами, каблук, выемка под сводом, загиб носка. Без надписей и логотипов."""
    mi = B.mi
    for sd, sg, s_ in (("L", 1.0, "l"), ("R", -1.0, "r")):
        heel, toe, fw, cx = _foot_dims(body, rig, sg)
        An = J[s_ + "-ankle"]
        y0 = heel + 0.014; y1 = toe - 0.022; Lb = y0 - y1; W = fw + 0.026 - (0.003 if fem else 0.0)
        zin = lambda s: B.lerp(0.042, 0.030, B.sm(0.25, 0.62, s))          # стелька: каблук выше носка на 12 мм
        def wf(s):
            pts = [(0.0, 0.66), (0.07, 0.84), (0.22, 0.88), (0.45, 0.94), (0.66, 1.0), (0.8, 0.98), (0.9, 0.88), (0.96, 0.7), (1.0, 0.36)]
            for (a, va), (b, vb) in zip(pts, pts[1:]):
                if s <= b: return W / 2 * B.lerp(va, vb, B.sm(a, b, s))
            return W / 2 * 0.36
        def zt(s):
            pts = [(0.0, 0.112), (0.18, 0.118), (0.36, 0.124), (0.5, 0.114), (0.6, 0.106), (0.7, 0.090), (0.8, 0.081), (0.9, 0.078), (0.95, 0.068), (1.0, 0.046)]   # по силуэту образца
            for (a, va), (b, vb) in zip(pts, pts[1:]):
                if s <= b: return B.lerp(va, vb, B.sm(a, b, s))
            return 0.05
        def wt(s):
            return {"foot." + sd: 1.0} if s < 0.62 else {"foot." + sd: 1.0 - 0.6 * B.sm(0.62, 0.8, s), "toe." + sd: 0.6 * B.sm(0.62, 0.8, s)}
        NS = 34; SEG = 40; rings = []
        for i in range(NS + 1):
            s = i / NS; y = y0 - Lb * s; hw = wf(s); top = zt(s); z0 = zin(s); ring = []
            for k in range(SEG):
                th = 2 * math.pi * k / SEG; cs, sn = math.cos(th), math.sin(th)
                x = cx + hw * B.sp(cs, 3.0)
                z = z0 + (top - z0) * (0.5 + 0.5 * B.sp(sn, 2.2)) if sn > 0 else z0 + (top - z0) * 0.5 * (1.0 + B.sp(sn, 7.0))
                p_ = Vector((x, y, z))
                bump = s > 0.8 and z < z0 + 0.03 + 0.012 * B.sm(0.8, 0.97, s)   # резиновый бампер на носке — чуть выступает
                if bump: p_ += Vector((B.sp(cs, 3.0) * 0.0012, -0.0016 * B.sm(0.85, 1.0, s), 0.0))
                ring.append(M.vert(p_, wt(s)))
            rings.append(ring)
        up_faces = []
        for i in range(NS):
            for k in range(SEG):
                cz = (rings[i][k].co.z + rings[i + 1][k].co.z) * 0.5; s_c = (i + 0.5) / NS
                mat = mi("m_sole") if (s_c > 0.8 and cz < zin(s_c) + 0.03 + 0.012 * B.sm(0.8, 0.97, s_c)) else mi("m_boot")
                f = M.face((rings[i][k], rings[i][(k + 1) % SEG], rings[i + 1][(k + 1) % SEG], rings[i + 1][k]), mat,
                           ((k / SEG * 0.32, i / NS * 0.32), ((k + 1) / SEG * 0.32, i / NS * 0.32), ((k + 1) / SEG * 0.32, (i + 1) / NS * 0.32), (k / SEG * 0.32, (i + 1) / NS * 0.32)))
                if f: up_faces.append(f)
        for ring, w_ in ((rings[0], wt(0.0)), (rings[-1], wt(1.0))):
            c = M.vert(sum((Vector(v.co) for v in ring), Vector()) / SEG, w_)
            for k in range(SEG):
                f = M.face((ring[k], ring[(k + 1) % SEG], c), mi("m_boot"))
                if f: up_faces.append(f)
        bmesh.ops.recalc_face_normals(M.bm, faces=up_faces)
        ctr = Vector((cx, y0 - Lb * 0.5, 0.06))
        fm = up_faces[len(up_faces) // 3]
        if fm.normal.dot(fm.calc_center_median() - ctr) < 0: bmesh.ops.reverse_faces(M.bm, faces=up_faces)
        # голенище (средняя высота) и двойной мягкий кант
        cy = An.y + 0.010
        zs = [0.07, 0.095, 0.12, 0.14]
        rad = [(0.055, 0.062, 0.066, 0.0), (0.051, 0.058, 0.062, 0.0), (0.049, 0.056, 0.059, 0.0), (0.050, 0.057, 0.060, 0.0)]
        if fem: rad = [(a * 0.93, b * 0.93, c * 0.93, d) for a, b, c, d in rad]
        wts = [{"foot." + sd: 1.0}, {"foot." + sd: 0.6, "shin." + sd: 0.4}, {"shin." + sd: 1.0}, {"shin." + sd: 1.0}]
        B.tube(M, [Vector((An.x, cy, z)) for z in zs], rad, wts, mi("m_boot"), seg=40)
        r_ = rad[-1]
        def ring_at(z, grow, n=28):
            pts = []
            for k in range(n):
                th = 2 * math.pi * k / n; sn = math.sin(th)
                pts.append(Vector((An.x + (r_[0] + grow) * math.cos(th), cy - ((r_[1] if sn > 0 else r_[2]) + grow) * sn, z)))
            return pts + [pts[0]]
        for z, rr, gr in ((0.148, 0.0105, 0.004), (0.168, 0.0095, 0.001)):
            pts = ring_at(z, gr)
            B.tube(M, pts, [(rr, rr, rr, 0)] * len(pts), [{"shin." + sd: 1.0}] * len(pts), mi("m_boot"), seg=12)
        pts = ring_at(0.176, -0.006)
        B.tube(M, pts, [(0.004, 0.004, 0.004, 0)] * len(pts), [{"shin." + sd: 1.0}] * len(pts), mi("m_lining"), seg=8)   # серая подкладка
        # язычок
        tq = [Vector((An.x, cy - 0.06, 0.182)), Vector((An.x, cy - 0.066, 0.15)), Vector((An.x, An.y - 0.035, 0.122)), Vector((An.x, An.y - 0.075, 0.106))]
        B.tube(M, tq, [(0.024, 0.006, 0.004, 0)] * 4, [{"shin." + sd: 1.0}, {"shin." + sd: 0.5, "foot." + sd: 0.5}, {"foot." + sd: 1.0}, {"foot." + sd: 1.0}], mi("m_boot"), seg=12, cap=(True, True))
        # задник
        # (верх задника — ниже нижней полосы брюк и вплотную к голенищу: раньше плоский край на 12 см прорезал брюки сзади)
        B.tube(M, [Vector((cx, y0 - 0.003, 0.045)), Vector((cx, y0 + 0.002, 0.08)), Vector((An.x, cy + 0.057, 0.103))],
               [(0.032, 0.0032, 0.0032, 0)] * 3, [{"foot." + sd: 1.0}] * 2 + [{"foot." + sd: 0.6, "shin." + sd: 0.4}], mi("m_boot"), seg=10, cap=(True, True))
        # подошва: промежуточная (чёрная) и подмётка (серая) с каблуком, выемкой под сводом и загибом носка
        NP = 44
        def zb(s):
            return 0.010 * B.sm(0.27, 0.31, s) * (1.0 - B.sm(0.45, 0.50, s)) + 0.014 * B.sm(0.86, 1.0, s)   # выемка под сводом и загиб носка — по образцу
        outline = [(i / NP, y0 + 0.005 - (Lb + 0.01) * (i / NP), wf(i / NP) + 0.007) for i in range(NP + 1)]
        def slab(zlo, zhi, mat, inset=0.0):
            vt = []; vb = []
            for s, y, hw in outline:
                hw2 = hw - inset
                vt.append((M.vert(Vector((cx - hw2, y, zhi(s))), wt(s)), M.vert(Vector((cx + hw2, y, zhi(s))), wt(s))))
                vb.append((M.vert(Vector((cx - hw2 + 0.0015, y, zlo(s))), wt(s)), M.vert(Vector((cx + hw2 - 0.0015, y, zlo(s))), wt(s))))
            fs = []
            for i in range(NP):
                for f in (M.face((vt[i][0], vt[i][1], vt[i + 1][1], vt[i + 1][0]), mat), M.face((vb[i][1], vb[i][0], vb[i + 1][0], vb[i + 1][1]), mat),
                          M.face((vt[i][0], vt[i + 1][0], vb[i + 1][0], vb[i][0]), mat), M.face((vt[i][1], vb[i][1], vb[i + 1][1], vt[i + 1][1]), mat)):
                    if f: fs.append(f)
            for j in (0, NP):
                f = M.face((vt[j][0], vt[j][1], vb[j][1], vb[j][0]), mat)
                if f: fs.append(f)
            bmesh.ops.recalc_face_normals(M.bm, faces=fs)
        slab(lambda s: zb(s) + 0.012, lambda s: zin(s) + 0.001, mi("m_sole"))
        slab(zb, lambda s: zb(s) + 0.0125, mi("m_sole2"), inset=0.0008)
        # грунтозацепы по боковине подмётки (каблук и носок), шаг 1,3 см
        for i in range(1, NP, 2):
            s, y, hw = outline[i]
            if 0.28 < s < 0.49: continue
            for side in (-1.0, 1.0):
                p_ = Vector((cx + side * (hw + 0.0012), y, zb(s) + 0.006))
                B.tube(M, [p_ - Vector((0, 0.0045, 0)), p_ + Vector((0, 0.0045, 0))], [(0.0022, 0.0055, 0.0055, 0)] * 2, [wt(s)] * 2, mi("m_sole2"), seg=6, cap=(True, True))
        # строчка (контрастная, двойная) по швам верха
        M.bm.normal_update(); M.bm.verts.index_update()
        bvh = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in up_faces])
        out_side = lambda p_: Vector((1.0 if p_[0] > cx else -1.0, 0.0, 0.25)).normalized()
        out_up = lambda p_: Vector((0.0, -0.3, 1.0)).normalized()
        for side in (-1.0, 1.0):
            # шов союзки и берца: от шнуровки вниз к подошве (по образцу — двойной/тройной)
            pts = [Vector((cx + side * wf(0.5) * f, y0 - Lb * (0.5 + 0.04 * (1 - f)), B.lerp(zt(0.5) - 0.004, zin(0.5) + 0.012, f))) for f in [i / 10 for i in range(11)]]
            _stitch(M, bvh, pts, out_side, "foot." + sd, offs=(-0.0028, 0.0, 0.0028))
            # верхний край берца: от шнуровки назад к пятке
            pts = [Vector((cx + side * wf(s) * 0.92, y0 - Lb * s, B.lerp(0.098, 0.075, (0.46 - s) / 0.4))) for s in [0.46 - i * 0.04 for i in range(11)]]
            _stitch(M, bvh, pts, out_side, "foot." + sd, offs=(0.0, 0.0028))
        # шов подноска поперёк носка
        pts = [Vector((cx + wf(0.74) * 0.95 * math.cos(a), y0 - Lb * (0.74 - 0.03 * math.sin(a)), zt(0.74) - 0.008 + 0.006 * math.sin(a))) for a in [math.pi * i / 16 for i in range(17)]]
        _stitch(M, bvh, pts, lambda p_: Vector((p_[0] - cx, -0.6, 0.8)).normalized(), "toe." + sd, offs=(0.0, 0.0026))
        # D-петли и шнурок крест-накрест
        eyes = []
        for i in range(5):
            f = i / 4.0
            y = B.lerp(y0 - Lb * 0.47, cy - 0.052, f); z = B.lerp(0.098, 0.158, f); dx = B.lerp(0.02, 0.027, f)
            eyes.append((Vector((cx * (1 - f) + An.x * f - dx, y, z)), Vector((cx * (1 - f) + An.x * f + dx, y, z))))
        for a, b in eyes:
            for q in (a, b):
                ring = [q + Vector((0.0045 * math.cos(t_), -0.002, 0.0045 * math.sin(t_))) for t_ in [2 * math.pi * k / 10 for k in range(11)]]
                B.tube(M, ring, [(0.0011, 0.0011, 0.0011, 0)] * len(ring), [{"foot." + sd: 1.0}] * len(ring), mi("m_metal"), seg=6)
        for i in range(len(eyes) - 1):
            a0, b0 = eyes[i]; a1, b1 = eyes[i + 1]
            for p_, q_ in ((a0, b1), (b0, a1)):
                lift = Vector((0, -0.006, 0.002))
                B.tube(M, [p_ + lift * 0.5, (p_ + q_) / 2 + lift * 1.3, q_ + lift * 0.5], [(0.0018, 0.0018, 0.0018, 0)] * 3, [{"foot." + sd: 1.0}] * 3, mi("m_lace"), seg=6, cap=(True, True))

def _eig3(C):
    """Собственные векторы симметричной 3×3 (степенной метод с исчерпанием) — главные оси облака точек."""
    import copy
    A = [[C[i][j] for j in range(3)] for i in range(3)]; out = []
    for _ in range(3):
        v = Vector((0.577, 0.577, 0.577)) if not out else Vector((0.31, -0.72, 0.62))
        for _ in range(60):
            w = Vector((sum(A[i][j] * v[j] for j in range(3)) for i in range(3)))
            for _, u in out: w -= u * w.dot(u)
            if w.length < 1e-12: break
            v = w.normalized()
        lam = sum(v[i] * sum(A[i][j] * v[j] for j in range(3)) for i in range(3))
        out.append((lam, v.copy()))
    return out

NAIL_DBG = []
def nails(M, rig, J, fem):
    """Ногти — часть поверхности пальца (как в моделях больших игр): тыльная сторона ногтевой фаланги мельчится сеткой
    (≈0,5 мм), грани внутри контура ногтя (реальные размеры, скруглённое основание, сужение к нему) получают материалы
    ногтя, лунки и свободного края; пластина приподнята на 0,3 мм, у основания — валик кутикулы. Без накладок и зазоров."""
    M.bm.normal_update()
    gi = {b: i for i, b in enumerate(rig.order)}
    k_ = 0.9 if fem else 1.0
    SIZE = {"thumb": (0.0140, 0.0125), "index": (0.0108, 0.0104), "middle": (0.0114, 0.0110), "ring": (0.0106, 0.0102), "pinky": (0.0088, 0.0088)}
    skin_i = B.mi("m_skin")
    for sd, sg in (("L", 1.0), ("R", -1.0)):
        hb_ = rig.bones["hand." + sd]; hdir = (Vector(hb_[1]) - Vector(hb_[0])).normalized()
        across = (Vector(rig.bones["index1." + sd][0]) - Vector(rig.bones["pinky1." + sd][0])).normalized()
        dors_hand = across.cross(hdir).normalized() * sg
        for nm, (Wd, L) in SIZE.items():
            Wd *= k_; L *= k_
            b3 = "%s3.%s" % (nm, sd)
            j3 = Vector(rig.bones[b3][0]); j4 = Vector(rig.bones[b3][1])
            vs = [v for v in M.bm.verts if v[M.dl].get(gi[b3], 0.0) > 0.5 and any(f.material_index == skin_i for f in v.link_faces)]
            if len(vs) < 12: continue
            fv = [v.co.copy() for v in vs]; cen = sum(fv, Vector()) / len(fv)
            C = [[0.0] * 3 for _ in range(3)]
            for p_ in fv:
                d_ = p_ - cen
                for a_ in range(3):
                    for c2 in range(3): C[a_][c2] += d_[a_] * d_[c2]
            t = _eig3(C)[0][1].normalized()
            if t.dot(j4 - j3) < 0: t = -t
            dv = (across * 0.8 + dors_hand * 0.6).normalized() if nm == "thumb" else dors_hand
            n = (dv - t * dv.dot(t)).normalized(); b = t.cross(n).normalized()
            s_tip = max((p_ - cen).dot(t) for p_ in fv); s1 = s_tip - 0.0005           # свободный край — у самого кончика
            band = [p_ for p_ in fv if s_tip - 0.014 <= (p_ - cen).dot(t) <= s_tip]
            bs = [(p_ - cen).dot(b) for p_ in band] or [0.0]; bc = (min(bs) + max(bs)) * 0.5
            # ложе ногтя: по профилю тыла по средней линии ищем складку у основания (впадина перед валиком кожи)
            b2n = "%s2.%s" % (nm, sd)
            near = [f for f in M.bm.faces if f.material_index == skin_i and any(v[M.dl].get(gi[b3], 0.0) + v[M.dl].get(gi[b2n], 0.0) > 0.4 for v in f.verts)]
            M.bm.verts.index_update()
            bvh_f = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in near])
            prof = []
            sv = s_tip - 0.002
            while sv > s_tip - 0.026:
                h = bvh_f.ray_cast(cen + t * sv + b * bc + n * 0.03, -n, 0.06)
                if h[0] is not None: prof.append((sv, (h[0] - cen).dot(n)))
                sv -= 0.00025
            s0 = s1 - L * 1.3
            if len(prof) > 20:
                sm_ = [(prof[i][0], sum(q[1] for q in prof[max(0, i - 2):i + 3]) / len(prof[max(0, i - 2):i + 3])) for i in range(len(prof))]
                best = None
                for i in range(6, len(sm_) - 6):
                    sv_, hv_ = sm_[i]
                    if not (s_tip - 0.022 < sv_ < s_tip - 0.008): continue
                    dip = min(sm_[i - 6][1], sm_[i + 6][1]) - hv_                       # глубина впадины складки
                    if dip > 0.00012 and (best is None or dip > best[1]): best = (sv_, dip)
                if best: s0 = best[0] + 0.0003
            L = s1 - s0
            # грани тыла ногтевой фаланги в зоне ногтя — мельче (два деления)
            reg = [f for f in M.bm.faces if f.material_index == skin_i and (f.calc_center_median() - cen).dot(n) > -0.001
                   and s0 - 0.003 < (f.calc_center_median() - cen).dot(t) < s_tip + 0.001 and abs((f.calc_center_median() - cen).dot(b) - bc) < Wd * 0.6 + 0.002]
            edges = list({e for f in reg for e in f.edges})
            if edges: bmesh.ops.subdivide_edges(M.bm, edges=edges, cuts=3, use_grid_fill=True, smooth=0.0)
            M.bm.normal_update()
            def inside(p_):
                sv = (p_ - cen).dot(t); x = (p_ - cen).dot(b) - bc; hv = (p_ - cen).dot(n)
                if hv < 0.0: return None
                v_ = (sv - s0) / L
                if v_ < -0.12 or v_ > 1.0: return None
                wv = Wd * (0.82 + 0.18 * B.sm(0.0, 0.35, v_)) * 0.5
                if abs(x) > wv: return None
                sb = s0 + 0.0015 * (x / max(1e-6, wv)) ** 2                        # скруглённое основание
                if sv < sb: return None
                return ((sv - sb) / max(1e-6, s1 - sb), x / wv)
            moved = set()
            for f in M.bm.faces:
                if f.material_index != skin_i: continue
                c = f.calc_center_median()
                if (c - cen).dot(t) < s0 - 0.004 or (c - cen).dot(t) > s_tip + 0.001: continue
                r = inside(c)
                if r is None: continue
                v_, u_ = r
                f.material_index = B.mi("m_nail_tip") if v_ > 0.9 else (B.mi("m_lunula") if v_ < 0.2 * (1.0 - u_ * u_) + 0.03 else B.mi("m_nail"))
                for v in f.verts:
                    if v in moved: continue
                    moved.add(v)
            for v in moved:                                                          # пластина над кожей; к краям — плавно
                r = inside(v.co)
                edge = 0.0 if r is None else min(1.0, (1.0 - abs(r[1])) * 6.0, max(0.0, r[0]) * 8.0 + 0.3)
                v.co = v.co + v.normal * (0.0003 * edge)
            # валик кутикулы у основания
            cp = []
            for i in range(9):
                u = -1.0 + 2.0 * i / 8; wv = Wd * 0.82 * 0.5; x = u * wv
                sv = s0 + 0.0015 * u * u - 0.0004
                a = cen + t * sv + b * (bc + x)
                best = min(fv, key=lambda q: (q - a).length_squared - 4.0 * (q - cen).dot(n) * 1e-4)
                h = max(0.0, (best - cen).dot(n))
                cp.append(cen + t * sv + b * (bc + x) + n * (h + 0.0002))
            B.tube(M, cp, [(0.0006, 0.0006, 0.0006, 0)] * len(cp), [{b3: 1.0}] * len(cp), skin_i, seg=6)
            if fem:                                   # наращённый ноготь: миндалевидное продолжение пластины за кончик
                ext = {"thumb": 0.0070, "index": 0.0075, "middle": 0.0080, "ring": 0.0075, "pinky": 0.0065}[nm]
                sA = s1 - 0.0025
                hA = bvh_f.ray_cast(cen + t * sA + b * bc + n * 0.03, -n, 0.06)
                if hA[0] is not None:
                    pA = hA[0] + n * 0.0003; nA = n
                    NU2, NV2 = 8, 7; top = []; bot = []
                    for jv in range(NV2 + 1):
                        v_ = jv / NV2; row_t = []; row_b = []
                        L2 = 0.0025 + ext
                        for iu in range(NU2 + 1):
                            u = -1.0 + 2.0 * iu / NU2
                            wv = Wd * 0.5 * (0.95 - 0.28 * v_ ** 1.6)                          # мягкий миндаль
                            sag = (0.0012 + 0.0006 * v_) * u * u                         # поперечная выпуклость (C-изгиб)
                            drop = 0.0016 * v_ ** 2                                    # лёгкий загиб к краю
                            tipr = 1.0 - 0.55 * (1.0 - math.sqrt(max(0.0, 1.0 - u * u))) * B.sm(0.7, 1.0, v_)   # скруглённый (не острый) край
                            pt = pA + t * (L2 * v_ * tipr) + b * (u * wv) - nA * (sag + drop)
                            row_t.append(M.vert(pt, {b3: 1.0})); row_b.append(M.vert(pt - nA * 0.0006, {b3: 1.0}))
                        top.append(row_t); bot.append(row_b)
                    fs = []
                    for jv in range(NV2):
                        for iu in range(NU2):
                            mat = B.mi("m_nail_tip") if jv >= NV2 - 3 else B.mi("m_nail")
                            for f in (M.face((top[jv][iu], top[jv][iu + 1], top[jv + 1][iu + 1], top[jv + 1][iu]), mat),
                                      M.face((bot[jv][iu + 1], bot[jv][iu], bot[jv + 1][iu], bot[jv + 1][iu + 1]), mat)):
                                if f: fs.append(f)
                    for jv in range(NV2):
                        for iu in (0, NU2):
                            f = M.face((top[jv][iu], top[jv + 1][iu], bot[jv + 1][iu], bot[jv][iu]), B.mi("m_nail"))
                            if f: fs.append(f)
                    for iu in range(NU2):
                        f = M.face((top[NV2][iu], bot[NV2][iu], bot[NV2][iu + 1], top[NV2][iu + 1]), B.mi("m_nail_tip"))
                        if f: fs.append(f)
                    bmesh.ops.recalc_face_normals(M.bm, faces=fs)
            NAIL_DBG.append((nm, sd, cen + t * s0, cen + t * s1, n.copy(), 0.0))
            print("НОГОТЬ", nm, sd, "граней ногтя", len(moved), "длина по ложу %.1f ширина %.1f мм" % (L * 1000, Wd * 1000), ("+ наращивание" if fem else ""))

def _trouser_details(M, rig, J, kind, fem):
    """Детали брюк по образцам: ИТР — две световозвращающие полосы на голени, чёрные наколенники, карго-карманы с жёлтым
    клапаном; рабочие — одна полоса и наколенники в цвет ткани. Детали ложатся по поверхности брюк (луч к оси ноги)."""
    M.bm.normal_update(); M.bm.verts.index_update(); gi = {b: i for i, b in enumerate(rig.order)}
    for sd, sg, s_ in (("L", 1.0, "l"), ("R", -1.0, "r")):
        legs = [f for f in M.bm.faces if f.material_index != B.mi("m_skin") and f.calc_center_median().x * sg > 0.0
                and 0.08 < f.calc_center_median().z < 0.98 and sum(_w(v[M.dl], gi, ["thigh." + sd, "shin." + sd]) for v in f.verts) / len(f.verts) > 0.4
                and f.material_index not in (B.mi("m_boot"), B.mi("m_sole"), B.mi("m_lace"))]
        bvh = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in legs])
        Hp, Kn, An = J[s_ + "-upper-leg"], J[s_ + "-knee"], J[s_ + "-ankle"]
        def axis(z, Hp=Hp, Kn=Kn, An=An):
            if z >= Kn.z: return Kn.lerp(Hp, (z - Kn.z) / max(0.01, Hp.z - Kn.z))
            return An.lerp(Kn, max(0.0, (z - An.z) / max(0.01, Kn.z - An.z)))
        LS = surf_ray(bvh, lambda z: Vector((axis(z).x, axis(z).y, z)), 0.13)
        def lw(z, sd=sd):
            if z > 0.93: return {"thigh." + sd: 0.6, "pelvis": 0.4}
            if z > Kn.z + 0.05: return {"thigh." + sd: 1.0}
            if z > Kn.z - 0.03: t = (Kn.z + 0.05 - z) / 0.08; return {"thigh." + sd: 1 - t * 0.5, "shin." + sd: t * 0.5}
            return {"shin." + sd: 1.0}
        if fem and sd == "L":                       # пояс завышенных брюк — лента по верху (видна под короткой курткой)
            tr_f = [f for f in M.bm.faces if f.material_index == B.mi("m_main") and TR_TOP[fem] - 0.07 < f.calc_center_median().z < TR_TOP[fem] + 0.002
                    and sum(_w(v[M.dl], gi, ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]) for v in f.verts) < 0.3]
            if tr_f:
                bvh_w = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in tr_f])
                WS = surf_ray(bvh_w, lambda z: Vector((0.0, J["pelvis"].y, z)), 0.5)
                B.surf_patch(M, WS, lambda z: {"pelvis": 1.0}, TR_TOP[fem] - 0.045, TR_TOP[fem] - 0.004, 0.0, 2 * math.pi, "m_main", 0.0025, nz=2, nt=72)
        LS_ok = surf_ray_ok(bvh, lambda z: Vector((axis(z).x, axis(z).y, z)), 0.13, faces=legs, dl=M.dl, names=rig.order)   # полосы, наколенник, карманы — сетка ≈5–6 мм, веса ткани под ними
        bands = ((0.115, 0.165), (0.215, 0.265)) if kind == "itr" else ((0.235, 0.29),)
        for za, zb in bands: dense_patch(M, LS_ok, lw, za, zb, 0.0, 2 * math.pi, "m_reflect", 0.0036, step=0.006, r_est=0.07)
        kz = Kn.z
        dense_patch(M, LS_ok, lw, kz - 0.09, kz + 0.09, math.pi / 2 - 0.9, math.pi / 2 + 0.9, "m_sole" if kind == "itr" else "m_main", 0.0032, step=0.005, r_est=0.075)
        if kind == "itr":
            o_ = 0.0 if sg > 0 else math.pi
            dense_patch(M, LS_ok, lw, 0.775, 0.835, o_ - 0.46, o_ + 0.46, "m_zone", 0.004, step=0.005, r_est=0.08)
            dense_patch(M, LS_ok, lw, 0.64, 0.775, o_ - 0.42, o_ + 0.42, "m_main", 0.0032, step=0.005, r_est=0.08)

def _bands(M, rig, J, kind, fem, bvh_t, yc):
    """Ленты с ровными краями (накладки по поверхности): подгиб куртки ИТР (жёлтый), кокетка и полоса рабочей куртки,
    световозвращающие полосы и манжеты рукавов."""
    hem = HEM[fem]
    S = surf_ray(bvh_t, yc, 0.6); W = B.torso_w
    if kind == "itr": pass                                       # подгиб ИТР — разрезом куртки (см. выше)
    else:
        B.surf_patch(M, S, W, 1.425, 1.46, 0.0, 2 * math.pi, "m_reflect", 0.003, nz=2, nt=96)
        B.surf_patch(M, S, W, 1.46, 1.545, 0.0, 2 * math.pi, "m_zone", 0.0026, nz=4, nt=96)
    M.bm.normal_update(); M.bm.verts.index_update(); gi = {b: i for i, b in enumerate(rig.order)}
    for sd, sg, s_ in (("L", 1.0, "l"), ("R", -1.0, "r")):
        Sh, El, Wr = J[s_ + "-shoulder"], J[s_ + "-elbow"], J[s_ + "-hand"]
        arm = [f for f in M.bm.faces if f.material_index in (B.mi("m_main"), B.mi("m_zone"), B.mi("m_reflect")) and f.calc_center_median().x * sg > 0
               and sum(_w(v[M.dl], gi, ["upperarm." + sd, "forearm." + sd]) for v in f.verts) / len(f.verts) > 0.5]
        bvh_a = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in arm])
        for seg, A, Bp, bone in (("fore", El, Wr, "forearm." + sd), ("up", Sh, El, "upperarm." + sd)):
            dd = (Bp - A).normalized(); u = Vector((1, 0, 0)); u = (u - dd * u.dot(dd)).normalized(); v_ = Vector((0, -1, 0)); v_ = (v_ - dd * v_.dot(dd)).normalized()
            def surf(z, th, A=A, dd=dd, u=u, v_=v_):
                c = A + dd * z; d = u * math.cos(th) + v_ * math.sin(th)
                h = bvh_a.ray_cast(c + d * 0.2, -d, 0.3)
                if h[0] is None: return c + d * 0.06, d
                return h[0], (h[1] if h[1].dot(d) > 0 else -h[1])
            wf = lambda z, bone=bone: {bone: 1.0}
            L = (Bp - A).length
            if seg == "fore":
                B.surf_patch(M, surf, wf, 0.10, 0.14, 0.0, 2 * math.pi, "m_reflect", 0.0034, nz=3, nt=64)
                Le = L - 0.012                                              # край рукава (подрезан на 12 мм до запястья)
                B.surf_patch(M, surf, wf, Le - 0.03, Le - 0.002, 0.0, 2 * math.pi, "m_zone" if kind == "itr" else "m_main", 0.0025, nz=2, nt=48)
            elif kind == "itr":
                B.surf_patch(M, surf, wf, L - 0.20, L - 0.16, 0.0, 2 * math.pi, "m_reflect", 0.0034, nz=3, nt=64)

def mh_cloth_weights(M, rig, J, fem, jacket_faces=0):
    """Цвет вершин для шейдера ткани (как body.cloth_weights, по суставам анатомической модели): R — подвижность
    (низ куртки, низ брючин, манжеты), G — заломы у локтей, B — у колен, A — в паху. Жёсткие материалы — 0.
    Мягкие ткани: доля веса у костей живота и ягодиц (грудь — по весам художника MakeHuman)."""
    gi = {b: i for i, b in enumerate(rig.order)}
    hard = {B.mi(m) for m in ("m_skin", "m_nail", "m_lunula", "m_nail_tip", "m_helmet", "m_helmet_in", "m_boot", "m_sole", "m_sole2", "m_lace",
                               "m_metal", "m_stitch", "m_lining", "m_logo_bg", "m_logo_fg")}
    hem = HEM[fem]
    elbows = [J["l-elbow"], J["r-elbow"]]; knees = [J["l-knee"], J["r-knee"]]
    hips = [Vector((sg * 0.09, J["pelvis"].y - 0.07, J["l-upper-leg"].z)) for sg in (1.0, -1.0)]
    # мягкие ткани: живот и ягодицы
    zones = [("soft_belly", Vector((0, J["spine-3"].y - 0.12, J["spine-3"].z + 0.02)), Vector((0.12, 0.08, 0.08)), 0.25, lambda c: c.y < J["spine-3"].y - 0.03),
             ("soft_glute.L", J["l-upper-leg"] + Vector((0.0, 0.11, -0.03)), Vector((0.08, 0.07, 0.08)), 0.4, lambda c: c.y > J["pelvis"].y + 0.02 and c.x > -0.01),
             ("soft_glute.R", J["r-upper-leg"] + Vector((0.0, 0.11, -0.03)), Vector((0.08, 0.07, 0.08)), 0.4, lambda c: c.y > J["pelvis"].y + 0.02 and c.x < 0.01)]
    for v in M.bm.verts:
        if any(f.material_index in hard for f in v.link_faces): continue
        dw = v[M.dl]; c = v.co
        for nm, ctr, rr, wmax, ok in zones:
            if not ok(c): continue
            q = Vector(((c.x - ctr.x) / rr.x, (c.y - ctr.y) / rr.y, (c.z - ctr.z) / rr.z)).length_squared
            w = wmax * math.exp(-q)
            if w < 0.01: continue
            for k in list(dw.keys()): dw[k] = dw[k] * (1.0 - w)
            dw[gi[nm]] = dw.get(gi[nm], 0.0) + w
    cl = M.bm.loops.layers.color.new("Col")
    M.bm.faces.ensure_lookup_table()
    jk_set = set(range(jacket_faces))
    for fi, f in enumerate(M.bm.faces):
        rigid = f.material_index in hard
        for lp in f.loops:
            co = lp.vert.co
            if rigid: lp[cl] = (0.0, 0.0, 0.0, 0.0); continue
            dw = lp.vert[M.dl]
            arm_w = sum(dw.get(gi[b], 0.0) for b in ("forearm.L", "forearm.R", "upperarm.L", "upperarm.R"))
            leg_w = sum(dw.get(gi[b], 0.0) for b in ("shin.L", "shin.R", "thigh.L", "thigh.R"))
            z = co.z
            if arm_w > 0.5: r = 0.28 * sum(dw.get(gi[b], 0.0) for b in ("forearm.L", "forearm.R"))
            elif leg_w > 0.5 and z < 0.84: r = 0.75 * B.sm(0.58, 0.1, z)
            elif z >= hem - 0.005: r = max((1.0 - B.sm(hem + 0.02, hem + 0.16, z)), 0.22 * (1.0 if co.y > J["spine-2"].y else 0.0) * (1.0 - B.sm(1.3, 1.42, z)))
            else: r = 0.0
            g = max(math.exp(-((co - e).length / 0.065) ** 2) for e in elbows) if arm_w > 0.3 else 0.0
            b = max(math.exp(-((co - k).length / 0.075) ** 2) for k in knees) if leg_w > 0.3 else 0.0
            a = max(math.exp(-((co - h).length / 0.09) ** 2) for h in hips) * 0.5
            if fi in jk_set and arm_w < 0.3:          # передний низ куртки: при сгибе в тазобедренных ложится на бёдра (шейдер)
                fr = max(0.0, min(1.0, (J["pelvis"].y - co.y) / 0.08))
                a = 0.5 + 0.5 * fr * (1.0 - B.sm(hem, hem + 0.20, z))
            lp[cl] = (min(1.0, r), g, b, a)

def _laces(M, rig, J, fem):
    """Шнуровка по подъёму: пять поперечных стяжек и петли, по поверхности ботинка (луч сверху)."""
    M.bm.normal_update(); M.bm.verts.index_update()
    boots = [f for f in M.bm.faces if f.material_index == B.mi("m_boot")]
    bvh = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in boots])
    for sd, s_ in (("L", "l"), ("R", "r")):
        An = J[s_ + "-ankle"]
        for i in range(5):
            y = An.y - 0.03 - i * 0.021
            pts = []
            for dx in (-0.024, 0.024):
                hit = bvh.ray_cast(Vector((An.x + dx, y, 0.3)), Vector((0, 0, -1)), 0.4)
                if hit[0] is not None: pts.append(hit[0] + Vector((0, 0, 0.0025)))
            if len(pts) == 2:
                B.tube(M, pts, [(0.0028, 0.0028, 0.0028, 0)] * 2, [{"foot." + sd: 1.0}] * 2, B.mi("m_lace"), seg=6, cap=(True, True))

def surf_ray(bvh, center_fn, rmax):
    """Поверхность для накладных деталей (карманы, клапаны, полосы, логотип): луч снаружи к оси — точка и нормаль на одежде."""
    def surf(z, th):
        c = center_fn(z); d = Vector((math.cos(th), -math.sin(th), 0.0))
        o = c + d * rmax; hit = bvh.ray_cast(o, -d, rmax * 1.5)
        if hit[0] is None:                       # промах у кромки — ближайшая точка поверхности (без «улёта» вершин)
            hit = bvh.find_nearest(c + d * 0.3)
            if hit[0] is None: return c + d * 0.12, d
        n = hit[1] if hit[1].dot(d) > 0 else -hit[1]
        return hit[0], n
    return surf

def _seat_folds(tr, J, amp=0.0015):
    """Мягкие складки ткани брюк под сиденьем (у всех одинаковые): при стойке саржа собирается в пологую ложбину по линии
    под ягодицей с невысоким валиком по краям; линия поднимается к наружной стороне бедра. Глубина ≈1,5 мм."""
    tr.normal_update(); n = 0
    for v in tr.verts:
        sg = 1.0 if v.co.x > 0 else -1.0
        hip = J["l-upper-leg"] if sg > 0 else J["r-upper-leg"]
        xo = (v.co.x - hip.x) * sg                                   # наружу от оси бедра
        if abs(xo) > 0.11 or v.co.y < hip.y: continue               # только сзади
        by = B.sm(hip.y, hip.y + 0.06, v.co.y)
        zc = hip.z - 0.08 + 0.035 * max(0.0, min(1.0, (xo + 0.03) / 0.12)) ** 2
        u = (v.co.z - zc) / 0.016
        if abs(u) > 4.0: continue
        g = math.exp(-(xo / 0.075) ** 2)
        d = -amp * math.exp(-u * u * 0.5) * math.cos(1.9 * u) * g * by
        if abs(d) > 1e-6: v.co += v.normal * d; n += 1
    print("складки под сиденьем:", n, "вершин")

def _jacket_off_thighs(M, rig, J, n_jk, n_tr, keep_j=0.3, keep_t=0.25):
    """Низ куртки висит от таза: у вершин куртки доля костей бёдер (до 40 % у подола спереди — от оболочки MakeHuman)
    снижена до 30 %, остальное — тазу; у пояса брюк (выше тазобедренного сустава) — до 25 %. Иначе при сгибе ног подол
    гнулся вместе с бёдрами, и верх брюк проступал сквозь жёлтый подгиб."""
    gi = {b: i for i, b in enumerate(rig.order)}; pel = gi["pelvis"]; th = [gi["thigh.L"], gi["thigh.R"]]
    M.bm.faces.ensure_lookup_table()
    zj = J["l-upper-leg"].z
    for rng, keep, zmin in ((range(0, n_jk), keep_j, -1.0), (range(n_jk, n_jk + n_tr), keep_t, zj - 0.01)):
        vs = {v for i in rng for v in M.bm.faces[i].verts}
        for v in vs:
            if v.co.z < zmin: continue
            dw = v[M.dl]
            for k in th:
                if k in dw:
                    w = dw[k]; dw[k] = w * keep; dw[pel] = dw.get(pel, 0.0) + w * (1.0 - keep)

def _trousers_over_boots(M, J):
    """Брючины и полосы на них — поверх ботинка: точка ткани ближе 5 мм к ботинку (или внутри него) выталкивается наружу
    от оси голени (кант голенища и задник больше не проступают сквозь брюки)."""
    boot_m = {B.mi(m) for m in ("m_boot", "m_lining", "m_sole", "m_sole2", "m_lace", "m_metal", "m_stitch")}
    cloth_m = {B.mi(m) for m in ("m_main", "m_zone", "m_reflect", "m_yoke")}
    M.bm.normal_update(); M.bm.verts.index_update()
    bf = [f for f in M.bm.faces if f.material_index in boot_m]
    bvh = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in bf])
    moved = 0
    for v in M.bm.verts:
        if v.co.z > 0.26 or v.co.z < 0.03: continue
        mats = {f.material_index for f in v.link_faces}
        if not (mats & cloth_m) or (mats & boot_m): continue
        hit = bvh.find_nearest(v.co, 0.04)
        if hit[0] is None: continue
        an = J["l-ankle"] if v.co.x > 0 else J["r-ankle"]
        out = Vector((hit[0].x - an.x, hit[0].y - an.y, 0.0))
        if out.length < 1e-6: continue
        out.normalize(); d = (v.co - hit[0]).dot(out)
        if d < 0.005: v.co += out * (0.005 - d); moved += 1
    print("брюки поверх ботинок: сдвинуто", moved, "вершин")

def surf_ray_ok(bvh, center_fn, rmax, faces=None, dl=None, names=None):
    """Как surf_ray, но промах и скользящее попадание (край ткани, плечо) — None: такие точки в накладку не берутся.
    С faces/dl/names — ещё и веса костей ткани под точкой (по вершинам попавшей грани, ближе — весомее): накладка гнётся
    вместе с тканью (наколенник на сгибе колена, кокетка при поднятых руках), а не по упрощённой формуле от высоты."""
    def surf(z, th):
        c = center_fn(z); d = Vector((math.cos(th), -math.sin(th), 0.0))
        hit = bvh.ray_cast(c + d * rmax, -d, rmax * 1.5)
        if hit[0] is None: return None
        n = hit[1] if hit[1].dot(d) > 0 else -hit[1]
        if n.dot(d) < 0.3: return None
        if faces is None: return hit[0], n
        f = faces[hit[2]]; acc = {}
        for v in f.verts:
            k = 1.0 / ((v.co - hit[0]).length + 1e-4)
            for g, w in v[dl].items(): acc[g] = acc.get(g, 0.0) + w * k
        sm_ = sum(acc.values()) or 1.0
        return hit[0], n, {names[g]: w / sm_ for g, w in acc.items() if w / sm_ > 0.003}
    return surf

def dense_patch(M, surf_ok, wfun, z0, z1, t0, t1, mat, lift=0.003, step=0.0065, r_est=0.17, min_lift=0.0032):
    """Накладка (кокетка, вставка, карман, полоса) с шагом ≈6 мм: повторяет складки ткани, поэтому ткань куртки не прорезает
    её насквозь (раньше сетка 5×16 срезала изгибы спины — зелёные пятна на жёлтой кокетке). Столбец идёт вверх, пока луч
    попадает в куртку «в лоб»; верхняя кромка сглаживается (без рваных кусков у плеч). Каждая грань — лицом наружу."""
    lift = max(lift, min_lift)
    nz = max(2, math.ceil((z1 - z0) / step)); nt = max(2, math.ceil(abs(t1 - t0) * r_est / step))
    ths = [B.lerp(t0, t1, j / nt) for j in range(nt + 1)]
    ztop = []
    for th in ths:
        zt = z0 - 1.0
        for i in range(nz + 1):
            z = B.lerp(z0, z1, i / nz)
            if surf_ok(z, th) is None: break
            zt = z
        ztop.append(zt)
    k = 3
    zmin = [min(ztop[max(0, j - k): j + k + 1]) for j in range(len(ztop))]
    zsm = [sum(zmin[max(0, j - k): j + k + 1]) / len(zmin[max(0, j - k): j + k + 1]) for j in range(len(zmin))]
    cols = []
    for j, th in enumerate(ths):
        zt = min(zsm[j], ztop[j])
        if zt < z0 + 2 * step: cols.append(None); continue
        smp = [surf_ok(B.lerp(z0, zt, i / nz), th) for i in range(nz + 1)]
        if any(r is None for r in smp): cols.append(None); continue
        cols.append([(M.vert(r[0] + r[1] * lift, r[2] if len(r) > 2 else wfun(B.lerp(z0, zt, i / nz))), r[1]) for i, r in enumerate(smp)])
    faces = []
    for j in range(nt):
        a, b = cols[j], cols[j + 1]
        if a is None or b is None: continue
        for i in range(nz):
            q = (a[i][0], b[i][0], b[i + 1][0], a[i + 1][0])
            f = M.face(q, B.mi(mat), [((w.co.x - w.co.y) * 0.7071, w.co.z) for w in q])
            if f is None: continue
            f.normal_update()
            if f.normal.dot(a[i][1] + b[i + 1][1]) < 0: f.normal_flip()
            faces.append(f)
    return faces

# ------------------------------------------------------------------ предпросмотр (Workbench)
EXTRA_CAMS = []
def preview(path, objs):
    sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"; sc.render.resolution_x = 900; sc.render.resolution_y = 1100
    sc.display.shading.show_specular_highlight = False          # предпросмотр без студийного блеска (ткань матовая)
    sc.display.shading.show_backface_culling = True             # как в игре: вывернутые наизнанку детали не видны
    w = bpy.data.worlds.new("w"); w.color = (0.42, 0.45, 0.5); sc.world = w   # светлый фон — видны тёмные ботинки
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 55
    cams = (("front", (0.0, -4.6, 1.0), (0, 0, 0.93)), ("side", (4.6, 0.0, 1.0), (0, 0, 0.93)), ("back", (0.0, 4.6, 1.0), (0, 0, 0.93)),
                        ("hand", (0.55, -0.55, 0.85), (0.22, 0, 0.75)), ("upper", (0.9, -1.6, 1.4), (0.05, 0, 1.3)),
                        ("boot", (0.42, -0.55, 0.16), (0.1, -0.06, 0.07)), ("legs", (0.6, -1.5, 0.6), (0.0, 0, 0.45)),
                        ("bootside", (0.75, -0.05, 0.12), (0.1, -0.05, 0.07)),
                        ("legsback", (0.0, 1.05, 0.30), (0.0, 0.0, 0.17)), ("upback", (0.0, 1.25, 1.50), (0.0, 0.0, 1.38)),
                        ("waistback", (0.0, 1.1, 1.0), (0.0, 0.0, 0.93))) + tuple(EXTRA_CAMS)
    if "--handcams" in sys.argv: cams = tuple(c for c in cams if c[0].startswith("h_"))
    for nm, pos, tg in cams:
        hd_ = bpy.data.objects.get("handdbg")
        if hd_ is not None: hd_.hide_render = not (nm.startswith("h_") or nm.startswith("nails"))
        cam.location = pos; cam.rotation_euler = (Vector(tg) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = path.replace(".png", "_%s.png" % nm); bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sexes = [a for a in args if a in ("male", "female")] or ["male", "female"]
    kinds = [a for a in args if a in ("itr", "work")] or ["itr", "work"]
    for sex in sexes:
        for kind in kinds:
            fem = sex == "female"
            bpy.ops.wm.read_factory_settings(use_empty=True); B.make_materials()
            if kind == "work":
                for nm, col in (("m_main", (0.11, 0.17, 0.42)), ("m_yoke", (0.11, 0.17, 0.42)), ("m_zone", (0.97, 0.48, 0.12))):
                    B.MATERIALS[nm].node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*B.lin(col), 1.0)
            P, VT, F, groups, J0, k = shaped(fem)
            rig = build_rig(J0, fem); ao = make_armature(rig); W = game_weights()
            rig_index_cache.clear(); rig_index_cache.update({b: i for i, b in enumerate(rig.order)})
            body = make_obj("mh_body", P, VT, F, {"body"}, W, rig, ao)
            tights = make_obj("mh_tights", P, VT, F, {"helper-tights"}, W, rig, ao, uv=False)
            to_game_rest(ao, [body, tights], fem)
            # суставы в позе покоя игры (из костей)
            J = dict(J0)
            for sd, s_ in (("L", "l"), ("R", "r")):
                for bn, jn in (("upperarm", "shoulder"), ("forearm", "elbow"), ("hand", "hand"), ("thigh", "upper-leg"), ("shin", "knee"), ("foot", "ankle")):
                    J[s_ + "-" + jn] = ao.data.bones[bn + "." + sd].head_local.copy()
            # пересобрать Rig из позы покоя (для деталей body.py: кисти, ботинки, каска)
            for nm in rig.order:
                h, t, par = rig.bones[nm]; bb = ao.data.bones[nm]; rig.bones[nm] = (bb.head_local.copy(), bb.tail_local.copy(), par)
            dense = tights_dense(tights, 2)
            jk, tr = garment(dense, rig, fem, J)
            _seat_folds(tr, J)
            # верх брюк — строго внутри куртки (под подгибом), зазор 5 мм: сглаживание ткани не даёт им проступить
            jk.normal_update(); bvh_j = BVHTree.FromBMesh(jk); moved_tr = 0
            for v in tr.verts:
                if v.co.z < HEM[fem] - 0.03: continue
                hit = bvh_j.find_nearest(v.co)
                if hit[0] is None: continue
                nrm = hit[1]; d_ = (v.co - hit[0]).dot(nrm)
                if d_ > -0.005: v.co = v.co - nrm * (d_ + 0.005); moved_tr += 1
            tr.normal_update()
            print("брюки убраны под куртку:", moved_tr, "вершин")
            # подол куртки — ровный горизонтальный срез (раньше край шёл по граням и сзади, над ложбинкой между ягодицами,
            # провисал жёлтым «языком» на брюки)
            gi_h = {b: i for i, b in enumerate(rig.order)}; dl_h = jk.verts.layers.deform.verify()
            armw = lambda f: sum(_w(v[dl_h], gi_h, ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]) for v in f.verts) / len(f.verts)
            tors_h = [f for f in jk.faces if armw(f) < 0.4]
            bmesh.ops.bisect_plane(jk, geom=list({v for f in tors_h for v in f.verts}) + list({e for f in tors_h for e in f.edges}) + tors_h,
                                   plane_co=(0, 0, HEM[fem]), plane_no=(0, 0, 1))
            cut_h = [f for f in jk.faces if f.calc_center_median().z < HEM[fem] and armw(f) < 0.4]
            bmesh.ops.delete(jk, geom=cut_h, context="FACES")
            bmesh.ops.delete(jk, geom=[v for v in jk.verts if not v.link_faces], context="VERTS")
            print("подол: ровный срез, убрано граней", len(cut_h))
            zones(jk, "jacket", kind, fem, rig, J); zones(tr, "trousers", kind, fem, rig, J)
            if kind == "itr":                                         # жёлтый подгиб ИТР: ровный разрез куртки на высоте ленты
                gi_ = {b: i for i, b in enumerate(rig.order)}; dlj = jk.verts.layers.deform.verify()
                tors_f = [f for f in jk.faces if sum(_w(v[dlj], gi_, ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]) for v in f.verts) / len(f.verts) < 0.4]
                geom = list({v for f in tors_f for v in f.verts}) + list({e for f in tors_f for e in f.edges}) + tors_f
                bmesh.ops.bisect_plane(jk, geom=geom, plane_co=(0, 0, HEM[fem] + 0.068), plane_no=(0, 0, 1))
                for f in jk.faces:
                    c_ = f.calc_center_median()
                    if c_.z < HEM[fem] + 0.068 and sum(_w(v[dlj], gi_, ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]) for v in f.verts) / len(f.verts) < 0.4:
                        f.material_index = B.mi("m_zone")
            collar(jk, J, kind); boundary_rim(jk); boundary_rim(tr)
            M = B.Mesh("body", rig)
            n_jk = len(jk.faces); n_tr = len(tr.faces)
            for part in (jk, tr, hands_bm(body, rig)):
                me2 = bpy.data.meshes.new("tmp"); part.to_mesh(me2); part.free(); M.bm.from_mesh(me2)
            M.dl = M.bm.verts.layers.deform.verify(); M.uvl = M.bm.loops.layers.uv.verify()
            # накладные детали по поверхности новой одежды (лучом к оси корпуса/ноги)
            M.bm.normal_update()
            gi = {b: i for i, b in enumerate(rig.order)}
            M.bm.faces.ensure_lookup_table()
            tors = [M.bm.faces[i] for i in range(n_jk) if M.bm.faces[i].calc_center_median().z > 0.86 and
                    sum(_w(v[M.dl], gi, ["upperarm.L", "upperarm.R", "forearm.L", "forearm.R"]) for v in M.bm.faces[i].verts) / len(M.bm.faces[i].verts) < 0.3]
            bvh_t = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in tors]) if (M.bm.verts.index_update() or True) else None
            yc = lambda z: Vector((0.0, J["spine-2"].y if z > 1.15 else J["pelvis"].y, z))
            _sr = surf_ray(bvh_t, yc, 0.6); _hz = HEM[fem] + 0.075                  # детали — выше ленты подгиба
            _sr_ok = surf_ray_ok(bvh_t, yc, 0.6, faces=tors, dl=M.dl, names=rig.order)
            B.torso_surf = lambda fem_, bw_, e=0.0: _sr
            _orig_patch = B.surf_patch
            def _clip_patch(M_, surf_, wf_, z0, z1, t0, t1, mat, lift=0.003, nz=6, nt=12):   # ниже подгиба — обрезается, а не сплющивается
                if z1 <= _hz: return
                if surf_ is _sr: return dense_patch(M_, _sr_ok, wf_, max(z0, _hz), z1, t0, t1, mat, lift)
                return _orig_patch(M_, surf_, wf_, max(z0, _hz), z1, t0, t1, mat, lift, nz, nt)
            B.surf_patch = _clip_patch
            if kind == "itr": B.jacket_itr_details(M, fem, 1.0)
            else: B.jacket_work_details(M, fem, 1.0)
            B.add_logo(M, fem, kind, 1.0)
            B.surf_patch = _orig_patch
            _trouser_details(M, rig, J, kind, fem)
            _bands(M, rig, J, kind, fem, bvh_t, yc)
            nv0 = len(M.bm.verts); B.helmet(M, fem)
            M.bm.verts.ensure_lookup_table()
            dy = Vector(rig.bones["eyes"][0]).y                         # каска — по привязке головы (была рассчитана на y = 0)
            for i in range(nv0, len(M.bm.verts)): M.bm.verts[i].co.y += dy
            boots_massive(M, body, rig, J, fem)
            _trousers_over_boots(M, J)
            nails(M, rig, J, fem)
            _jacket_off_thighs(M, rig, J, n_jk, n_tr)
            mh_cloth_weights(M, rig, J, fem, jacket_faces=n_jk)
            print("ГОТОВО", sex, kind, "вершин", len(M.bm.verts), "граней", len(M.bm.faces))
            if "--preview" in sys.argv:            # отдельная кисть для крупного плана ногтей (без перекрытия одеждой)
                hc = Vector(rig.bones["middle2.L"][0]); hb = M.bm.copy()
                keep = {B.mi(m_) for m_ in ("m_skin", "m_nail", "m_lunula", "m_nail_tip")}
                bmesh.ops.delete(hb, geom=[f for f in hb.faces if (f.calc_center_median() - hc).length > 0.13 or f.material_index not in keep], context="FACES")
                hme = bpy.data.meshes.new("handdbg"); hb.to_mesh(hme); hb.free()
                for m_ in B.MATS: hme.materials.append(B.MATERIALS[m_])
                hobj = bpy.data.objects.new("handdbg", hme); bpy.context.scene.collection.objects.link(hobj); hobj.location = (3.0, 0, 0)
                sb_ = hobj.modifiers.new("s", "SUBSURF"); sb_.levels = 1; sb_.render_levels = 1
            for o in (body, tights): bpy.data.objects.remove(o)
            M.finish(ao, subsurf=1)
            if "--preview" in sys.argv:
                tip = Vector(rig.bones["middle3.L"][1]); hd_ = Vector(rig.bones["hand.L"][0])
                off3 = Vector((3.0, 0, 0))
                dm = [d for d in NAIL_DBG if d[0] == "middle" and d[1] == "L"][0]; c_ = dm[2].lerp(dm[3], 0.6) + off3
                di = [d for d in NAIL_DBG if d[0] == "thumb" and d[1] == "L"][0]; ci = di[2].lerp(di[3], 0.6) + off3
                hc3 = Vector(rig.bones["middle1.L"][0]) + off3
                hcen = sum((Vector(rig.bones["%s3.L" % f_][1]) for f_ in ("index", "middle", "ring", "pinky")), Vector()) / 4 + off3 + Vector((0, 0, 0.02))
                if "--handcams" in sys.argv:
                    EXTRA_CAMS[:] = [("h_out", tuple(hcen + Vector((0.2, 0, 0))), tuple(hcen)), ("h_in", tuple(hcen + Vector((-0.2, 0, 0))), tuple(hcen)),
                                     ("h_front", tuple(hcen + Vector((0, -0.2, 0))), tuple(hcen)), ("h_back", tuple(hcen + Vector((0, 0.2, 0))), tuple(hcen)),
                                     ("h_below", tuple(hcen + Vector((0.08, -0.06, -0.18))), tuple(hcen))]
                else: EXTRA_CAMS[:] = []
                EXTRA_CAMS[len(EXTRA_CAMS):] = [("nails", tuple(c_ + dm[4] * 0.07), tuple(c_)),
                                 ("nails2", tuple(ci + di[4] * 0.07), tuple(ci)),
                                 ("nailsall", tuple(hc3 + dm[4] * 0.16 + Vector((0, 0, -0.02))), tuple(hc3 + Vector((0, 0, -0.04)))),
                                 ("handfull", tuple(hd_ + Vector((0.25, -0.12, -0.05))), tuple(hd_ + Vector((0.0, 0.0, -0.08))))]
                B.MATERIALS["m_boot"].diffuse_color = (0.13, 0.13, 0.14, 1.0); B.MATERIALS["m_sole"].diffuse_color = (0.06, 0.06, 0.06, 1.0)
                if fem:
                    for m_ in ("m_nail", "m_lunula"): B.MATERIALS[m_].diffuse_color = (0.55, 0.02, 0.05, 1.0)
                    B.MATERIALS["m_nail_tip"].diffuse_color = (0.55, 0.02, 0.05, 1.0)
                preview(os.path.join(HERE, "../../shots/faces/mh_%s_%s.png" % (sex, kind)), [bpy.data.objects["body"]])
            else:
                os.makedirs(B.OUT, exist_ok=True); path = os.path.join(B.OUT, "%s_%s.glb" % (sex, kind))
                bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, export_yup=True, export_skins=True,
                                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_active_vertex_color_when_no_material=True)
                print("ЭКСПОРТ", path, os.path.getsize(path) // 1024, "КБ")
                bo = bpy.data.objects["body"]                          # облегчённая копия для дальних планов (без сглаживания)
                for md in bo.modifiers:
                    if md.type == "SUBSURF": md.levels = 0; md.render_levels = 0
                lp = os.path.join(B.OUT, "%s_%s_lod.glb" % (sex, kind))
                bpy.ops.export_scene.gltf(filepath=lp, export_format="GLB", export_apply=True, export_yup=True, export_skins=True,
                                          export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_active_vertex_color_when_no_material=True)
                print("ЭКСПОРТ", lp, os.path.getsize(lp) // 1024, "КБ")
