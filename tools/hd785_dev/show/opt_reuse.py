"""Готовые оптимизированные сетки из прошлой сцены (22.12.2026): python3 opt_reuse.py <новая.blend> <прежняя.blend> [коллекция=blk]

После пересборки двигателя отливки снова тяжёлые, хотя большинство не изменилось, а оптимизация (opt_meshes) идёт часами. Для каждой детали новой
сцены с сеткой ≥ MIN_FACES ищется деталь с тем же именем в прежней; обе переводятся в оси двигателя (новая — hd785_engine_pose.matrix(), прежняя —
OLD=old: old_matrix(), OLD=new: matrix()). Вершины новой → поверхность прежней и обратно ≤ TOL мм (по умолчанию 0,07: допуск оптимизации 0,05 +
зерно) — берётся прежняя сетка; иначе деталь остаётся (изменилась) и печатается для opt_split. Файл новой сцены перезаписывается."""
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import hd785_engine_pose as EP  # noqa: E402

new, old = sys.argv[1:3]; coll = sys.argv[3] if len(sys.argv) > 3 else "blk"; MIN = int(os.environ.get("MIN_FACES", "40000")); TOL = float(os.environ.get("TOL", "0.07")) / 1000; t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=new); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections[coll]; big = {o.name: o for o in C.objects if o.type == 'MESH' and len(o.data.polygons) >= MIN}
with bpy.data.libraries.load(old, link=False) as (s, d):
    want = [n for n in s.objects if n in big]; d.objects = list(want)
L = dict(zip(want, d.objects)); TN = EP.matrix(); TO = EP.old_matrix() if os.environ.get("OLD", "old") == "old" else TN; rng = np.random.default_rng(1)


def pts(me, m):
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); a = np.array(m); return V @ a[:3, :3].T + a[:3, 3]


def tree(P, me):
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); return BVHTree.FromPolygons([Vector(p) for p in P], t.reshape(-1, 3).tolist(), all_triangles=True)


def dev(P, t, n):
    Q = P if len(P) <= n else P[rng.choice(len(P), n, replace=False)]; w = 0.0
    for p in Q:
        w = max(w, t.find_nearest(Vector(p))[3]); 
        if w > TOL:
            return w
    return w


done = {}; f0 = f1 = 0; keep = []; M = {m.name: m for m in bpy.data.materials}
for n, o in sorted(big.items(), key=lambda q: -len(q[1].data.polygons)):
    q = L.get(n)
    if o.data.name in done:
        r = done[o.data.name]                                                 # общая сетка нескольких деталей: у каждой своё положение
        if r is None:
            continue
        me, X = r; o.matrix_world = o.matrix_world @ X; o.data = me; continue
    if q is None or len(q.data.polygons) > 0.9 * len(o.data.polygons):
        keep.append(o); done[o.data.name] = None; continue
    A = TN.inverted() @ o.matrix_world; B = TO.inverted() @ q.matrix_basis; PA, PB = pts(o.data, A), pts(q.data, B)
    if np.abs(PA.min(0) - PB.min(0)).max() > 3 * TOL or np.abs(PA.max(0) - PB.max(0)).max() > 3 * TOL:
        keep.append(o); done[o.data.name] = None; continue
    w = dev(PB, tree(PA, o.data), 20000); w = w if w > TOL else max(w, dev(PA, tree(PB, q.data), 12000))
    if w > TOL:
        keep.append(o); done[o.data.name] = None; continue
    a, b = len(o.data.polygons), len(q.data.polygons); k = o.data.name; me = q.data; X = A.inverted() @ B
    for i, m in enumerate(o.data.materials):
        if i < len(me.materials):
            me.materials[i] = m
    o.data = me; o.matrix_world = o.matrix_world @ X; done[k] = (me, X); f0 += a; f1 += b
    print("REUSE %-46s %7d → %6d  %.3f мм" % (n[:46], a, b, w * 1000), flush=True)
bpy.data.batch_remove([q for q in L.values() if q]); bpy.data.batch_remove([m for m in bpy.data.meshes if m.users == 0])
print("взято из прежней: %.2f → %.2f млн граней; осталось тяжёлых %d (%.2f млн): %s" % (f0 / 1e6, f1 / 1e6, len(keep), sum(len(o.data.polygons) for o in keep) / 1e6, ", ".join("%s %d" % (o.name.split("@")[0], len(o.data.polygons)) for o in keep[:60])))
bpy.ops.wm.save_as_mainfile(filepath=new); print("SAVED %.0f с" % (time.time() - t0))
