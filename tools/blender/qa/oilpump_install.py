"""Установка масляного насоса 6219-51-1000 и клапана 6219-51-2700 в двигателе (шаг 4):
1) пересечения каждой детали насоса/клапана (имя начинается с oilpump_) со всеми деталями двигателя: по парам с перекрытием
   габаритов — точки сетки (шаг H, по умолчанию 1,5 мм) в общем габарите, «внутри» по голосованию лучей в 4 направлениях (≥3 из 4)
   для обеих деталей. EXACT-булево здесь врёт (корпус × шестерня коленвала: булево 0,16 см³, точки 5,74 см³). Печать пар > 0,01 см³;
2) сетка изменённых соседей: non-manifold и граничные рёбра, эйлерова характеристика (род = 1 − χ/2 для одного тела);
3) касание: для каждой детали насоса — ближайшее расстояние до чужой детали (висящая, если > 1 мм).
Запуск: [PARTS=префиксы,через,запятую] python3 oilpump_install.py <eng.blend> [подстроки соседей через запятую]"""
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=args[0])
NB = (args[1].split(',') if len(args) > 1 else
      ['block', 'gearcase', 'frontcover', 'gasket', 'underplate', 'plate', 'pan', 'bar', 'crank_gear', 'front_support'])

ms = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons)]
import os
PREF = tuple(os.environ.get('PARTS', 'oilpump_').split(','))      # PARTS=idler,crank_gear,frontcover,pan — проверка изменённых соседей
P = [o for o in ms if o.name.startswith(PREF)]
E = [o for o in ms if o not in P]


def box(o):
    b = [o.matrix_world @ Vector(x) for x in o.bound_box]
    return [min(v[i] for v in b) for i in range(3)], [max(v[i] for v in b) for i in range(3)]


def inter(a, b):
    cc = a.copy(); cc.data = a.data.copy(); bpy.context.scene.collection.objects.link(cc)
    m = cc.modifiers.new('b', 'BOOLEAN'); m.operation = 'INTERSECT'; m.solver = 'EXACT'; m.object = b
    me = cc.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); v = abs(bm.calc_volume()); bm.free()
    bpy.data.objects.remove(cc, do_unlink=True)
    return v


import numpy as np
DIRS = [Vector(d).normalized() for d in ((1, 0.0123, 0.0071), (-1, 0.013, -0.006), (0.011, -0.007, 1), (0.009, 1, 0.004))]
H = 0.0015


def _par(t, p, d):
    n = 0; q = Vector(p)
    for _ in range(64):
        hit = t.ray_cast(q, d)
        if hit[0] is None:
            break
        n += 1; q = hit[0] + d * 1e-6
    return n % 2


def inside(t, p):
    return sum(_par(t, p, d) for d in DIRS) >= 3


def vote(ta, tb, lo, hi):
    """Объём (м³): шаг H, но не мельче, чем нужно для ≤ 150 000 точек в общем габарите."""
    v = max(1e-12, np.prod([hi[i] - lo[i] for i in range(3)]))
    h = max(H, (v / 150000.0) ** (1 / 3))
    xs = [np.arange(lo[i] + h / 2, hi[i], h) for i in range(3)]
    n = 0
    for x in xs[0]:
        for y in xs[1]:
            for z in xs[2]:
                p = Vector((x, y, z))
                if not _par(ta, p, DIRS[0]) and not _par(ta, p, DIRS[2]):
                    continue
                if inside(ta, p) and inside(tb, p):
                    n += 1
    return n * h ** 3


def bvh(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    t = BVHTree.FromBMesh(bm); vs = [v.co.copy() for v in bm.verts]; bm.free()
    return t, vs


print('pump parts', len(P), 'engine parts', len(E), flush=True)
BE = {o.name: box(o) for o in E}
tot = 0
TB = {}
for p in P:
    lo, hi = box(p); tp = bvh(p)[0]
    for o in E:
        l2, h2 = BE[o.name]
        if all(hi[i] > l2[i] - 1e-4 and lo[i] < h2[i] + 1e-4 for i in range(3)):
            if o.name not in TB:
                TB[o.name] = bvh(o)[0]
            v = vote(tp, TB[o.name], [max(lo[i], l2[i]) for i in range(3)], [min(hi[i], h2[i]) for i in range(3)]) * 1e6
            if v > 1e-2:
                tot += 1
                print('X %-50s %-50s %.3f cm3' % (p.name[:50], o.name[:50], v), flush=True)
print('PAIRS', tot, flush=True)

print('--- сетка соседей и деталей насоса', flush=True)
for o in ms:
    if not (o in P or any(k in o.name.lower() for k in NB)):
        continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bd = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
    bm.free()
    print('M %-55s nm %d bd %d chi %d' % (o.name[:55], nm, bd, chi), flush=True)

print('--- касание (висящие)', flush=True)
TE = {}
for p in P:
    tp, vp = bvh(p); lo, hi = box(p); best = (9.0, '')
    for o in E:
        l2, h2 = BE[o.name]
        if not all(hi[i] > l2[i] - 0.005 and lo[i] < h2[i] + 0.005 for i in range(3)):
            continue
        if o.name not in TE:
            TE[o.name] = bvh(o)
        to = TE[o.name][0]
        for v in vp[::max(1, len(vp) // 400)]:
            r = to.find_nearest(v)
            if r[0] is not None and r[3] < best[0]:
                best = (r[3], o.name)
    for q in P:
        if q is p:
            continue
        tq, _ = bvh(q) if q.name not in TE else TE[q.name]
        TE.setdefault(q.name, (tq, []))
        for v in vp[::max(1, len(vp) // 400)]:
            r = tq.find_nearest(v)
            if r[0] is not None and r[3] < best[0]:
                best = (r[3], q.name)
    print('T %-50s %.2f mm  %s%s' % (p.name[:50], best[0] * 1000, best[1][:40], '  ВИСИТ' if best[0] > 0.001 else ''), flush=True)
print('DONE')
