"""Komatsu HD785-7 — общая библиотека наружных деталей (кабина, палуба L.H., лестницы, зеркала, надписи), 22.12.2026.

Оси машины: x — влево (+), y — вверх от грунта, z — вперёд; Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Чертёж габаритов Komatsu (docs/reference/HD785-7_brochure_komatsu.pdf, стр. 14 — векторный, снят в 3600 dpi):
  вид сбоку  — ZS(px), YS(py): 390,3 пкс/м (проверка: 9750 − 7070 = 2680 мм = 1045,5 пкс), ось переднего моста z 2,85 = пкс 1022;
  вид спереди — XF(px), YF(py): 236,8 пкс/м (проверка: 5480 мм = 1297 пкс), ось машины = пкс 806,5;
  вид сверху — XT(py), ZT(px): 241,1 пкс/м (5480 мм = 1321 пкс).
Точность ±5 мм (толщина линий чертежа ≈ 20 мм, берётся середина).

Окраска деталей этой библиотеки — свои материалы на детали (o["own_paint"] = 1): жёлтый и чёрный на одной детали, стекло, надписи;
paint_lib.spec такие детали не перекрашивает.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as F  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_frame import _bl  # noqa: E402

STEEL, GLASS, RUBBER, ALU, FOAM = 7850.0, 2500.0, 1150.0, 2700.0, 60.0
ZS = lambda px: 2.85 + (1022.0 - px) / 390.3
YS = lambda py: 5.05 - (py - 78.5) / 390.3
XF = lambda px: (px - 806.5) / 236.8
YF = lambda py: 5.05 - (py - 47.5) / 236.8
XT = lambda py: (py - 807.5) / 241.1
ZT = lambda px: 4.463 - (px - 243.0) / 241.1
V = Vector
EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))

COL = {  # имя: (цвет линейный, шероховатость, металличность) — палитра paint_lib по фото заказчика
    "ext_yellow": ((0.62, 0.325, 0.010), 0.42, 0.0), "ext_black": ((0.016, 0.016, 0.015), 0.42, 0.0), "ext_rail": ((0.018, 0.020, 0.023), 0.38, 0.0),
    "ext_rubber": ((0.012, 0.012, 0.012), 0.75, 0.0), "ext_grey": ((0.10, 0.10, 0.11), 0.5, 0.0), "ext_steel": ((0.42, 0.43, 0.44), 0.35, 0.8),
    "ext_brass": ((0.23, 0.13, 0.045), 0.45, 0.7), "ext_plate_mark": ((0.56, 0.54, 0.50), 0.42, 0.35), "ext_label_black": ((0.010, 0.010, 0.011), 0.24, 0.0), "ext_zinc": ((0.55, 0.55, 0.52), 0.45, 0.6), "ext_mirror": ((0.82, 0.84, 0.85), 0.03, 1.0), "ext_blue": ((0.018, 0.040, 0.32), 0.4, 0.0),
    "ext_white": ((0.80, 0.80, 0.78), 0.4, 0.0), "ext_glass": ((0.010, 0.022, 0.024), 0.03, 0.0), "ext_frit": ((0.006, 0.006, 0.007), 0.06, 0.0),
    "ext_fabric": ((0.035, 0.035, 0.040), 0.9, 0.0), "ext_trim": ((0.13, 0.13, 0.125), 0.7, 0.0), "ext_red": ((0.45, 0.012, 0.010), 0.35, 0.0), "ext_red_orange": ((0.50, 0.040, 0.014), 0.18, 0.0),
    "ext_amber": ((0.85, 0.30, 0.02), 0.25, 0.0), "ext_label": ((0.75, 0.74, 0.70), 0.5, 0.0), "ext_lab_yellow": ((0.52, 0.31, 0.004), 0.45, 0.0), "ext_lab_red": ((0.24, 0.006, 0.006), 0.45, 0.0),
    "ext_amber_lens": ((0.90, 0.22, 0.012), 0.10, 0.0), "ext_amber_globe": ((0.95, 0.34, 0.015), 0.12, 0.0), "ext_led": ((0.72, 0.75, 0.78), 0.08, 0.35), "ext_lamp_yellow": ((0.72, 0.58, 0.16), 0.12, 0.25),
}


def mats(M):
    """Добавить наружные материалы в словарь M (общие для файла по имени)."""
    for n, (c, r, m) in COL.items():
        if n in M:
            continue
        mt = bpy.data.materials.get(n)
        if mt is None:
            mt = bpy.data.materials.new(n); mt.use_nodes = True
            p = mt.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = (*c, 1.0); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m
            if n == "ext_amber_lens":
                p.inputs["Transmission Weight"].default_value = 0.55; p.inputs["IOR"].default_value = 1.35; p.inputs["Emission Color"].default_value = (0.9, 0.16, 0.0, 1.0); p.inputs["Emission Strength"].default_value = 0.10
            if n == "ext_amber_globe":                              # тонкий прозрачный колпак маяка: цветная прозрачность + блик (виден отражатель)
                nt = mt.node_tree; tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (1.0, 0.62, 0.17, 1.0); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.16
                nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(p.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL").inputs[0])
            if n == "ext_glass":
                p.inputs["Alpha"].default_value = 0.42            # тонированное стекло: для игры — прозрачность, в photo_view — своё стекло
        M[n] = mt
    return M


# ------------------------------------------------------------------ контуры
def area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def ccw(p):
    return list(p) if area(p) > 0 else list(p)[::-1]


def clean(p, d=2e-5):
    q = []
    for a in p:
        if not q or math.hypot(a[0] - q[-1][0], a[1] - q[-1][1]) > d:
            q.append((a[0], a[1]))
    while len(q) > 2 and math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) <= d:
        q.pop()
    return q


def rpoly(pts, r, n=6):
    """Скруглить углы ломаной: r — радиус или список радиусов по углам."""
    m = len(pts); out = []
    for i in range(m):
        a, b, c = V((*pts[i - 1], 0)), V((*pts[i], 0)), V((*pts[(i + 1) % m], 0))
        ri = r[i] if isinstance(r, (list, tuple)) else r
        d1, d2 = (a - b), (c - b); l1, l2 = d1.length, d2.length; d1.normalize(); d2.normalize()
        ang = d1.angle(d2)
        if ri <= 1e-6 or abs(math.pi - ang) < 1e-3:
            out.append((b.x, b.y)); continue
        t = min(ri / math.tan(ang / 2), 0.49 * l1, 0.49 * l2); rr = t * math.tan(ang / 2)
        cc = b + (d1 + d2).normalized() * (rr / math.sin(ang / 2))
        p0, p1 = b + d1 * t - cc, b + d2 * t - cc
        w = p0.angle(p1); k = max(2, int(math.ceil(n * w / (math.pi / 2) - 1e-3))); nrm = p0.cross(p1).z
        for j in range(k + 1):
            q = w * j / k * (1 if nrm > 0 else -1)
            out.append((cc.x + p0.x * math.cos(q) - p0.y * math.sin(q), cc.y + p0.x * math.sin(q) + p0.y * math.cos(q)))
    return clean(out)


def offset(p, d):
    """Эквидистанта замкнутого контура (против часовой): d > 0 — внутрь."""
    p = ccw(clean(p)); n = len(p); out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        e1 = (b[0] - a[0], b[1] - a[1]); e2 = (c[0] - b[0], c[1] - b[1]); l1 = math.hypot(*e1); l2 = math.hypot(*e2)
        n1 = (-e1[1] / l1, e1[0] / l1); n2 = (-e2[1] / l2, e2[0] / l2)
        k = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        k = max(k, 0.25)
        out.append((b[0] + (n1[0] + n2[0]) * d / k, b[1] + (n1[1] + n2[1]) * d / k))
    return out


def circ(cu, cv, r, n=24):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def stadium(cu, cv, L, W, ang=0.0, n=6):
    r = W / 2; a = (L - W) / 2; p = []
    for s, b0 in ((1, -math.pi / 2), (-1, math.pi / 2)):
        for k in range(n + 1):
            t = b0 + math.pi * k / n; p.append((s * a + r * math.cos(t), r * math.sin(t)))
    c, q = math.cos(ang), math.sin(ang)
    return [(cu + x * c - y * q, cv + x * q + y * c) for x, y in p]


def rect(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ------------------------------------------------------------------ тела
def plate(bm, o, eu, ev, en, poly, h, holes=(), r=0.0025, nr=2):
    """Лист: контур poly [(u, v)] с отверстиями holes в плоскости (o; eu, ev), толщина h вдоль en, кромки скруглены радиусом r
    (одно замкнутое тело: кольца по толщине + торцы с триангуляцией)."""
    from mathutils.geometry import tessellate_polygon
    o, eu, ev, en = V(o), V(eu), V(ev), V(en)
    rings = [ccw(clean(poly))] + [ccw(clean(q)) for q in holes]
    r = min(r, 0.45 * h)
    prof = [(r * (1 - math.sin(math.pi / 2 * k / nr)), r * (1 - math.cos(math.pi / 2 * k / nr))) for k in range(nr + 1)] if r > 1e-6 else [(0.0, 0.0)]
    prof = prof + [(d, h - w) for d, w in prof[::-1]]                                   # (отступ внутрь, высота)
    layers = []
    for d, w in prof:
        lay = []
        for j, c in enumerate(rings):
            q = offset(c, d if j == 0 else -d) if abs(d) > 1e-9 else c
            lay.append([bm.verts.new(_bl(o + eu * a + ev * b + en * w)) for a, b in q])
        layers.append(lay)
    fs = []
    for i in range(len(layers) - 1):
        for j in range(len(rings)):
            A, B = layers[i][j], layers[i + 1][j]; m = len(A)
            for k in range(m):
                l = (k + 1) % m; fs.append(bm.faces.new((A[k], A[l], B[l], B[k]) if j == 0 else (A[l], A[k], B[k], B[l])))
    for lay, top in ((layers[0], False), (layers[-1], True)):
        d = prof[0][0]
        P = [offset(c, d if j == 0 else -d) if d > 1e-9 else c for j, c in enumerate(rings)]
        vs = [v for q in lay for v in q]
        for a, b, c in tessellate_polygon([[V((x, y, 0.0)) for x, y in q] for q in P]):
            t = (vs[a], vs[b], vs[c])
            try:
                fs.append(bm.faces.new(t if top else t[::-1]))
            except ValueError:
                pass
    return fs


def tube(bm, pts, r, bend=0.08, seg=20):
    import hd785_deck as DK
    return DK.pipe(bm, pts, r, bend, seg)


def bar(bm, p0, p1, ex, w, h, r=0.01, n0=None, n1=None, seg=4):
    """Профиль w × h со скруглёнными углами вдоль p0→p1; ex — направление ширины; n0, n1 — нормали плоскостей среза торцов."""
    p0, p1 = V(p0), V(p1); d = (p1 - p0).normalized(); ex = V(ex); ex = (ex - d * ex.dot(d)).normalized(); ey = d.cross(ex)
    sec = rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, seg)
    n0 = V(n0) if n0 is not None else d; n1 = V(n1) if n1 is not None else d
    rg = []
    for p, n in ((p0, n0), (p1, n1)):
        lay = []
        for a, b in sec:
            q = p + ex * a + ey * b; q = q - d * ((q - p).dot(n) / d.dot(n)); lay.append(bm.verts.new(_bl(q)))
        rg.append(lay)
    m = len(sec)
    for k in range(m):
        l = (k + 1) % m; bm.faces.new((rg[0][k], rg[0][l], rg[1][l], rg[1][k]))
    bm.faces.new(rg[0][::-1]); bm.faces.new(rg[1])


def polyhedron(bm, pts, faces):
    vs = [bm.verts.new(_bl(p)) for p in pts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return vs


def rev(bm, p, a, prof, seg=32):
    F._rev(bm, V(p), V(a), prof, seg)


def bevel_edges(bm, pick, off, seg=4):
    """Скруглить рёбра, для которых pick(p0, p1) (машинные координаты концов) истинно."""
    mc = lambda v: V((v.co.x, v.co.z, -v.co.y))
    es = [e for e in bm.edges if pick(mc(e.verts[0]), mc(e.verts[1]))]
    if es:
        bmesh.ops.bevel(bm, geom=es, offset=off, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    return len(es)


def boolean(bm, cutter, op='DIFFERENCE'):
    import hd785_sdf as SD
    for q in (bm, cutter):
        bmesh.ops.recalc_face_normals(q, faces=q.faces[:])
    v0 = bm.calc_volume(signed=False); SD.bool_bm(bm, cutter, op); cutter.free()
    v1 = bm.calc_volume(signed=False)
    if v1 < 0.10 * v0:
        raise RuntimeError("булево испортило тело: %.5f -> %.5f" % (v0, v1))
    return bm


def obj(coll, M, tag, pn, fig, bm, mat, rho=STEEL, smooth=30.0):
    """Объект детали: mat — имя материала или список (индексы граней уже назначены). Масса — по объёму."""
    ml = [mat] if isinstance(mat, str) else list(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    vol = F._volume(bm); lim = math.radians(smooth)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < lim and e.link_faces[0].material_index == e.link_faces[1].material_index
    n = "%s@%s@%s" % (tag, pn, fig); me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    for m in ml:
        me.materials.append(M[m])
    o = bpy.data.objects.new(n, me); o["mass"] = float(abs(vol) * rho); o["own_paint"] = 1; coll.objects.link(o)
    weighted_normals(o)
    return o


def weighted_normals(o):
    """Нормали с весом по площади граней: плоский лист остаётся плоским, скругление кромки не «заваливает» блик на всю грань."""
    m = o.modifiers.new("wn", 'WEIGHTED_NORMAL'); m.weight = 100; m.keep_sharp = True; m.mode = 'FACE_AREA'
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; n = old.name; o.data = me; bpy.data.meshes.remove(old); me.name = n


# ------------------------------------------------------------------ подвижные детали
def joint(o, node, kind=None, pivot=None, axis=None, lo=0.0, hi=0.0, func="", parent=None, detents=None, unit=None):
    """Кинематика детали для игры и показа (указание заказчика 22.12.2026: все ручки, механизмы, переключатели работают).
    node — имя подвижного звена; детали одного звена двигаются вместе. У звена один раз задаются: kind ("rot" — поворот, "lin" — ход),
    pivot (м, оси машины), axis, lo…hi (градусы или м), detents — фиксированные положения {имя: значение}, func — что делает орган,
    parent — звено, вместе с которым движется это звено (дверь → стекло). Начало координат детали переносится в точку pivot."""
    o["node"] = node
    if parent:
        o["node_parent"] = parent
    if kind:
        a = V(axis).normalized()
        o["joint"] = json.dumps({"node": node, "kind": kind, "pivot": [round(float(q), 5) for q in pivot], "axis": [round(float(q), 5) for q in a], "min": lo, "max": hi,
                                 "unit": unit or ("deg" if kind == "rot" else "m"), "detents": detents or {}, "func": func, "parent": parent or ""}, ensure_ascii=False)
    if pivot is not None:
        from mathutils import Matrix
        q = _bl(pivot); o.data.transform(Matrix.Translation(-q)); o.matrix_basis = Matrix.Translation(q)
    return o


def pose(objs, values):
    """Поставить звенья в положения values = {node: значение} (для кадров и проверки хода). Порядок — от родителя к ребёнку."""
    from mathutils import Matrix
    J = {}; mem = {}
    for o in objs:
        if o.get("node"):
            mem.setdefault(o["node"], []).append(o)
        if o.get("joint"):
            j = json.loads(o["joint"]); J[j["node"]] = j
    def mat(n):
        if n not in J:
            return Matrix.Identity(4)
        j = J[n]; v = values.get(n, 0.0); a = _bl(j["axis"]); q = _bl(j["pivot"])
        m = Matrix.Translation(q) @ Matrix.Rotation(math.radians(v), 4, a) @ Matrix.Translation(-q) if j["kind"] == "rot" else Matrix.Translation(a * v)
        return mat(j["parent"]) @ m if j["parent"] else m
    for n, L in mem.items():
        m = mat(n)
        for o in L:
            o.matrix_world = m @ o.matrix_world


def two_tone(bm, segs, fn):
    """Разрезать сетку плоскостями вдоль отрезков (z, y) границы краски и назначить грани: fn(p) → индекс материала (p — центр грани)."""
    for (z0, y0), (z1, y1) in segs:
        n = _bl((0.0, z1 - z0, -(y1 - y0))); n.normalize()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=_bl((0.0, y0, z0)), plane_no=n)
    for f in bm.faces:
        c = f.calc_center_median(); f.material_index = fn(V((c.x, c.z, -c.y)))


# ------------------------------------------------------------------ крепёж, надписи
def bolt(coll, M, fig, bpn, wpn, d, L, p, a, wt=0.003):
    """Болт с шайбой (p — опорная поверхность, a — наружу); цвет — цинк по общим правилам палитры."""
    from hd785_front_support import bolt_w
    return bolt_w(coll, M, fig, bpn, wpn, d, L, V(p), V(a), wt, 2 * d)


_LOGO = {}


def logo(bm, name, o, eu, ev, en, width, h=0.0004):
    """Надпись по контурам букв чертежа Komatsu (data/hd785_logos.json): ширина width, базовая линия — v 0, толщина плёнки h."""
    if not _LOGO:
        _LOGO.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "hd785_logos.json"), encoding="utf-8")))
    for L in _LOGO[name]:
        plate(bm, o, eu, ev, en, [(a * width, b * width) for a, b in L["outer"]], h, [[(a * width, b * width) for a, b in q] for q in L["holes"]], r=0.0)


def finish(bm, d=1e-6):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d)
    return bm


# ------------------------------------------------------------------ гнутый лист, поддон с перфорацией, решётка, хомут (палуба и лестницы)
def path2(pts, rad, n=5):
    """Линия гиба (плоская ломаная) с дугами радиуса rad: список (s, a, b, угол касательной) — для bent()."""
    m = len(pts); out = []; s = 0.0
    def add(a, b, w):
        nonlocal s
        if out:
            s += math.hypot(a - out[-1][1], b - out[-1][2])
        out.append((s, a, b, w))
    ang = [math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]) for i in range(m - 1)]
    for i in range(1, m - 1):                                    # развернуть углы без скачков
        while ang[i] - ang[i - 1] > math.pi:
            ang[i] -= 2 * math.pi
        while ang[i] - ang[i - 1] < -math.pi:
            ang[i] += 2 * math.pi
    add(pts[0][0], pts[0][1], ang[0])
    for i in range(1, m - 1):
        q = ang[i] - ang[i - 1]; r = rad[i - 1] if isinstance(rad, (list, tuple)) else rad
        if abs(q) < 1e-4 or r <= 1e-6:
            add(pts[i][0], pts[i][1], ang[i - 1]); add(pts[i][0], pts[i][1], ang[i]); continue
        l1 = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); l2 = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        t = min(r * math.tan(abs(q) / 2), 0.499 * l1 if i > 1 else 0.98 * l1, 0.499 * l2 if i < m - 2 else 0.98 * l2); r = t / math.tan(abs(q) / 2)
        a0, b0 = pts[i][0] - t * math.cos(ang[i - 1]), pts[i][1] - t * math.sin(ang[i - 1])
        sg = 1 if q > 0 else -1; ca, cb = a0 - sg * r * math.sin(ang[i - 1]), b0 + sg * r * math.cos(ang[i - 1])
        k = max(2, int(math.ceil(n * abs(q) / (math.pi / 2))))
        for j in range(k + 1):
            w = ang[i - 1] + q * j / k; add(ca + sg * r * math.sin(w), cb - sg * r * math.cos(w), w)
    add(pts[-1][0], pts[-1][1], ang[-1])
    return out


def bent(bm, poly, holes, t, P, place, r=0.0015):
    """Гнутый лист: плоская заготовка poly [(s, v)] с отверстиями holes, толщина t, согнута по линии P = path2(...);
    place(a, b, v) — точка машины. Толщина — влево от хода линии (угол касательной + 90°)."""
    tmp = bmesh.new(); plate(tmp, (0, 0, 0), EX, EY, EZ, poly, t, holes, r)
    s0, s1 = min(q[0] for q in poly), max(q[0] for q in poly); cut = []
    for i, (s, a, b, w) in enumerate(P):
        bend = (i > 0 and abs(w - P[i - 1][3]) > 1e-4) or (i < len(P) - 1 and abs(w - P[i + 1][3]) > 1e-4)
        if bend and s0 + 1e-5 < s < s1 - 1e-5 and (not cut or s - cut[-1] > 1e-6):
            cut.append(s)
    for s in cut:
        bmesh.ops.bisect_plane(tmp, geom=tmp.verts[:] + tmp.edges[:] + tmp.faces[:], dist=1e-7, plane_co=(s, 0, 0), plane_no=(1, 0, 0))
    def at(s):
        if s <= P[0][0]:
            q = P[0]; d = s - q[0]; return q[1] + d * math.cos(q[3]), q[2] + d * math.sin(q[3]), q[3]
        for i in range(1, len(P)):
            if s <= P[i][0] + 1e-9 and P[i][0] - P[i - 1][0] > 1e-9:
                p, q = P[i - 1], P[i]; k = (s - p[0]) / (q[0] - p[0])
                return p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k, p[3] + (q[3] - p[3]) * k
        q = P[-1]; d = s - q[0]; return q[1] + d * math.cos(q[3]), q[2] + d * math.sin(q[3]), q[3]
    mp = {}
    for v in tmp.verts:
        s, h, u = v.co.x, -v.co.y, v.co.z                       # _bl: X = x, Y = −z, Z = y
        a, b, w = at(s); mp[v] = bm.verts.new(_bl(V(place(a - h * math.sin(w), b + h * math.cos(w), u))))
    for f in tmp.faces:
        bm.faces.new([mp[v] for v in f.verts])
    tmp.free()


def perf(poly, r, du, dv, margin, keep=(), a0=0.0, seg=8, org=None):
    """Отверстия перфорации радиуса r в шахматном порядке: шаг du вдоль ряда, dv между рядами, поле margin от контура;
    keep — зоны без отверстий [(u0, v0, u1, v1)]; a0 — угол рядов."""
    poly = ccw(clean(poly)); n = len(poly); c, s = math.cos(a0), math.sin(a0)
    R = [(x * c + y * s, -x * s + y * c) for x, y in poly]
    u0, u1, v0, v1 = min(p[0] for p in R), max(p[0] for p in R), min(p[1] for p in R), max(p[1] for p in R)
    out = []; nv = int((v1 - v0 - 2 * margin) / dv); vs = (v0 + v1 - nv * dv) / 2; nu = int((u1 - u0 - 2 * margin) / du); us = (u0 + u1 - nu * du) / 2
    for j in range(nv + 1):
        for i in range(-1, nu + 2):
            u, v = us + i * du + (0.5 * du if j % 2 else 0.0), vs + j * dv; x, y = u * c - v * s, u * s + v * c
            ok = all(((poly[(k + 1) % n][0] - poly[k][0]) * (y - poly[k][1]) - (poly[(k + 1) % n][1] - poly[k][1]) * (x - poly[k][0]))
                     / math.hypot(poly[(k + 1) % n][0] - poly[k][0], poly[(k + 1) % n][1] - poly[k][1]) > margin
                     or not _near(poly[k], poly[(k + 1) % n], (x, y), margin) for k in range(n)) and _inside(poly, (x, y))
            if ok and not any(a - r < x < b2 + r and b - r < y < d + r for a, b, b2, d in keep):
                out.append(circ(x, y, r, seg))
    return out


def _near(a, b, p, d):
    e = (b[0] - a[0], b[1] - a[1]); l2 = e[0] ** 2 + e[1] ** 2; t = max(0.0, min(1.0, ((p[0] - a[0]) * e[0] + (p[1] - a[1]) * e[1]) / l2))
    return math.hypot(p[0] - a[0] - t * e[0], p[1] - a[1] - t * e[1]) < d


def _inside(poly, p):
    c = False
    for k in range(len(poly)):
        (x0, y0), (x1, y1) = poly[k - 1], poly[k]
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            c = not c
    return c


def pan(bm, poly, y0, y1, t, holes=(), R=0.008, nr=4, rc=0.012, place=None, lip=0.0):
    """Штампованный поддон (платформа, ступень): верхний лист с перфорацией holes и борта вниз y1 → y0 одним замкнутым телом,
    кромка верха скруглена R, углы в плане rc; poly — [(x, z)] машины (или place(u, v, y) — своё положение);
    lip — высота выштампованного буртика вокруг отверстий (нескользящий настил)."""
    place = place or (lambda u, v, y: V((u, y, v)))
    P = ccw(rpoly(poly, rc, 4)); hs = [ccw(clean(q)) for q in holes]; ri = R - t; prof = []
    for k in range(nr + 1):
        a = math.pi / 2 * k / nr; prof.append((R * (1 - math.sin(a)), y1 - R * (1 - math.cos(a))))
    prof += [(0.0, y0), (t, y0)]
    for k in range(nr, -1, -1):
        a = math.pi / 2 * k / nr; prof.append((t + ri * (1 - math.sin(a)), y1 - t - ri * (1 - math.cos(a))))
    rg = []
    for d, y in prof:
        if R > rc and d > 1e-9:                                      # отбортовка круглее угла: смещённая дуга вывернулась бы (24.12.2026, верх облицовки: 88 рёбер с 4 гранями) — смещается острый контур, угол скругляется остатком
            q = ccw(rpoly(offset(poly, d), max(rc - d, 0.002), 4))
        else:
            q = offset(P, d) if d > 1e-9 else P
        assert len(q) == len(P), ("контур отбортовки", len(q), len(P))
        rg.append([bm.verts.new(_bl(place(a, b, y))) for a, b in q])
    m = len(P)
    for i in range(len(rg) - 1):
        for k in range(m):
            l = (k + 1) % m; bm.faces.new((rg[i][k], rg[i][l], rg[i + 1][l], rg[i + 1][k]))
    _skin(bm, ccw(rpoly(offset(poly, R), 0.002, 4)) if R > rc else offset(P, R), rg[0], rg[-1], hs, y1, t, lip, place)


def _skin(bm, q, top, bot, hs, y1, t, lip, place):
    """Верх и низ настила с отверстиями: q — контур, top / bot — готовые вершины контура сверху и снизу."""
    from mathutils.geometry import tessellate_polygon
    w = 0.0032; big = [offset(h, -w) if lip else h for h in hs]; T_ = []                        # граница плоского поля вокруг буртика
    mk = lambda L, y: [[bm.verts.new(_bl(place(a, b, y))) for a, b in h] for h in L]
    A = mk(big, y1); B = mk(hs, y1 - t)
    for ring, hv, L in ((top, A, big), (bot, B, hs)):
        vs = list(ring) + [v for h in hv for v in h]
        for a, b, c in tessellate_polygon([[V((x, z, 0.0)) for x, z in k] for k in [q] + L]):
            bm.faces.new((vs[a], vs[b], vs[c]))
    seq = [A] + ([mk([offset(h, -0.0012) for h in hs], y1 + lip), mk(hs, y1 + lip * 0.8)] if lip else []) + [B]
    for U, W in zip(seq[:-1], seq[1:]):
        for u, x in zip(U, W):
            for k in range(len(u)):
                l = (k + 1) % len(u); bm.faces.new((u[k], u[l], x[l], x[k]))


def floor(bm, poly, y1, t, holes=(), lip=0.0, place=None):
    """Плоский настил без бортов: контур poly [(x, z)], верх y1, толщина t, отверстия с буртиком lip."""
    place = place or (lambda u, v, y: V((u, y, v))); P = ccw(clean(poly)); hs = [ccw(clean(q)) for q in holes]
    top = [bm.verts.new(_bl(place(a, b, y1))) for a, b in P]; bot = [bm.verts.new(_bl(place(a, b, y1 - t))) for a, b in P]; m = len(P)
    for k in range(m):
        l = (k + 1) % m; bm.faces.new((top[k], top[l], bot[l], bot[k]))
    _skin(bm, P, top, bot, hs, y1, t, lip, place)


def boxv(bm, o, ex, ey, ez, lx, ly, lz):
    """Брусок с рёбрами lx·ex, ly·ey, lz·ez от угла o."""
    o, ex, ey, ez = V(o), V(ex) * lx, V(ey) * ly, V(ez) * lz
    c = [o, o + ex, o + ex + ey, o + ey]; vs = [bm.verts.new(_bl(p)) for p in c + [p + ez for p in c]]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f])


def grating(bm, o, eu, en, L, D, H, nx=4, ny=2, t=0.004):
    """Ступень 569-54-8A550: решётка nx × ny ячеек, продольные полосы с зубчатым верхом, торцевые планки 6 мм с резьбой под болты;
    o — задний левый верхний угол, eu — вдоль длины L, en — вперёд (глубина D), H — высота."""
    o, eu, en = V(o), V(eu), V(en); up = EY; k = max(1, int(L / 0.010)); p = L / k
    for j in range(ny + 1):
        c = [(0.0, -H), (L, -H)] + [q for i in range(k, 0, -1) for q in ((i * p - 0.001, -0.004), (i * p - 0.004, 0.0), (i * p - 0.007, 0.0), (i * p - 0.0095, -0.004))] + [(0.0, -0.004)]
        plate(bm, o + en * ((D - t) * j / ny), eu, up, en, c, t, r=0.0)
    for i in range(1, nx):
        boxv(bm, o + eu * (L * i / nx - t / 2) + en * (t * 0.5) - up * (H * 0.92), eu, en, up, t, D - t, H * 0.92 - 0.005)
    for e in (0, 1):
        boxv(bm, o + eu * (e * (L - 0.008)) - up * H, eu, en, up, 0.008, D, H - 0.004)


def clamp(coll, M, fig, c, n, r=0.017, y=None, mat="ext_yellow", pn="561-54-61910", bolts=("01010-81635", "01643-31645"), grip=0.0):
    """Хомут стойки поручня 561-54-61910: штамповка с жёлобом под трубу Ø34 и двумя полками 144 × 71 мм (замер IMG_1612), два болта М16×35.
    c — точка оси стойки на середине хомута, n — наружу от борта (горизонтально); борт касается трубы."""
    c, n = V(c), V(n).normalized(); up = EY; e = up.cross(n).normalized(); t = 0.005; w = 0.071; hl = 0.072
    base = c - n * r                                              # плоскость борта на оси стойки; линия гиба — поверхность к борту и трубе, толщина наружу
    q = r + 0.0003
    P = path2([(-hl, 0.0), (-q, 0.0), (-q, 2 * q), (q, 2 * q), (q, 0.0), (hl, 0.0)], [0.003, q - 1e-5, q - 1e-5, 0.003], 8); S = P[-1][0]
    bm = bmesh.new()
    bent(bm, rpoly([(0, -w / 2), (S, -w / 2), (S, w / 2), (0, w / 2)], 0.014, 4), [circ(z, 0.0, 0.00875, 16) for z in (hl - 0.0512, S - (hl - 0.0512))], t, P,
         lambda a, b, v: base + e * a + n * b + up * v)
    o = obj(coll, M, "clamp", pn, fig, bm, mat)
    out = [o]
    for s in (-1, 1):
        out += bolt(coll, M, fig, bolts[0], bolts[1], 0.016, 0.035, base + e * (s * 0.0512) + n * t, n)
    return out


def nut_w(coll, M, fig, npn, wpn, d, p, a, t=None, wt=0.0025):
    """Шайба и гайка на плоскости p, ось a — наружу."""
    p, a = V(p), V(a).normalized(); out = []
    if wpn:
        bm = bmesh.new(); FST.ring_washer(bm, p, a, d / 2 + 0.0005, d, wt, conv=_bl); out.append(F._obj(coll, M, "washer@%s@%s" % (wpn, fig), bm, "zinc", STEEL, True)); p = p + a * wt
    bm = bmesh.new(); FST.nut(bm, p, a, d, t or 0.8 * d, conv=_bl); out.append(F._obj(coll, M, "nut@%s@%s" % (npn, fig), bm, "zinc", STEEL, True))
    return out
