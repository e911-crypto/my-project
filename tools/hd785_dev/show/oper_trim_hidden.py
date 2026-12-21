"""Оптимизация 3, грани (решение заказчика 21.12.2026: «в эксплуатационной копии убирается геометрия, спрятанная внутри других
деталей — резьба в отверстиях и т. п.; в полной — нет»). Только для эксплуатационной копии.

  python3 oper_trim_hidden.py <show_oper.blend>            (файл перезаписывается; копию — заранее)

Крепёж и пальцы (метка детали: bolt / stud / screw / pin): у каждой вершины лучи поперёк оси детали в 8 сторон; вершина скрыта,
если все 8 лучей упираются в ДРУГИЕ детали ближе GAP мм (стержень и резьба в отверстии, в гайке, в проушине). Грань удаляется,
если скрыты все её вершины. Видимые части (головка, конец болта за гайкой, кромка у входа в отверстие) остаются — у них лучи
уходят наружу. Общая сетка (оптимизация 1) правится один раз: удаляются только грани, скрытые во ВСЕХ деталях на этой сетке.
Ось детали — главная ось разброса вершин (крепёж вытянут вдоль оси). Журнал: TRIM <сетка> <деталей> <граней было → стало>."""
import os
import re
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

dst = [a for a in sys.argv if a.endswith(".blend")][-1]
GAP = float(os.environ.get("GAP", "3.0")) / 1000.0
TAG = re.compile(r"(^|_)(bolt|stud|screw|pin)(\d|_|$)")
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=dst)
dg = bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()

objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.users_collection]
box = {}
for o in objs:
    W = [o.matrix_world @ Vector(c) for c in o.bound_box]
    box[o.name] = (np.array([min(p[i] for p in W) for i in range(3)]), np.array([max(p[i] for p in W) for i in range(3)]))
names = np.array([o.name for o in objs]); LO = np.array([box[n][0] for n in names]); HI = np.array([box[n][1] for n in names])
byname = {o.name: o for o in objs}
cands = [o for o in objs if TAG.search(re.sub(r"\.\d+$", "", o.name.split("@")[0]))]
users = {}
for o in cands:
    users.setdefault(o.data.name, []).append(o)
print("TRIM деталей-кандидатов %d, сеток %d" % (len(cands), len(users)), flush=True)

_tree = {}


def tree(o):
    t = _tree.get(o.name)
    if t is None:
        t = BVHTree.FromObject(o, dg)                # дерево в осях детали
        _tree[o.name] = (t, o.matrix_world.inverted(), o.matrix_world.to_3x3().inverted())
        t = _tree[o.name]
    return t


def axis_dirs(me):
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); P = co.reshape(-1, 3)
    c = P.mean(0); _u, _s, Vt = np.linalg.svd(P - c, full_matrices=False)
    a = Vt[0]; b = Vt[1]; cc = np.cross(a, b)
    return P, [np.cos(k * np.pi / 4) * b + np.sin(k * np.pi / 4) * cc for k in range(8)]


faces_before = faces_after = 0
nmesh = 0
for mname, us in users.items():
    me = bpy.data.meshes[mname]
    P, dirs = axis_dirs(me)
    hidden_all = None
    for o in us:
        M = np.array(o.matrix_world); Pw = P @ M[:3, :3].T + M[:3, 3]; Dw = [M[:3, :3] @ d for d in dirs]
        Dw = [d / np.linalg.norm(d) for d in Dw]
        lo, hi = box[o.name]
        nb = [byname[n] for n in names[np.all((HI >= lo - GAP) & (LO <= hi + GAP), axis=1)] if n != o.name]
        trees = [tree(n) for n in nb]
        hid = np.zeros(len(Pw), bool)
        if trees:
            for i, p in enumerate(Pw):
                ok = True
                for d in Dw:
                    hit = False
                    for t, Mi, Mi3 in trees:
                        pl = Mi @ Vector(p); dl = (Mi3 @ Vector(d)); s = dl.length
                        h = t.ray_cast(pl + dl * (1e-6 / s), dl / s, GAP * s)
                        if h[0] is not None:
                            hit = True; break
                    if not hit:
                        ok = False; break
                hid[i] = ok
        hidden_all = hid if hidden_all is None else (hidden_all & hid)
        if not hidden_all.any():
            break
    faces_before += len(me.polygons)
    if hidden_all is None or not hidden_all.any():
        faces_after += len(me.polygons)
        continue
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    kill = [f for f in bm.faces if all(hidden_all[v.index] for v in f.verts)]
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me); nmesh += 1
    bm.free()
    faces_after += len(me.polygons)
    if kill:
        print("TRIM %-56s деталей %3d, граней %6d → %6d" % (us[0].name[:56], len(us), len(me.polygons) + len(kill), len(me.polygons)), flush=True)
print("TRIM итог: сеток изменено %d; граней крепежа %d → %d (%.0f с)" % (nmesh, faces_before, faces_after, time.time() - t0), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=dst)
print("SAVED", dst)
