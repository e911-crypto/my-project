"""Шильдик двигателя на левом впускном коллекторе: замена сдвинутых деталей A1310 и установка 600-023-2140 с 4 винтами в файл двигателя или самосвала.

python3 install_nameplate.py <вход.blend> <man_new.blend> <выход.blend>
man_new.blend — левый ряд hd785_intake._bank(+1), переведённый матрицей hd785_engine_pose. Меняются только детали, у которых место отличается больше 0,3 мм."""
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.optimize import linear_sum_assignment

import hd785_ext_lib as XL

MT = {"engine_nameplate": "ext_black", "engine_nameplate_stripe": "ext_red", "engine_nameplate_mark": "ext_plate_mark", "engine_nameplate_screw": "ext_steel"}


def W(o):
    a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)


def tree(o):
    me = o.data; return BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])


bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); vl = bpy.context.view_layer; vl.update()
key = lambda o: tuple(o.name.split("@")[:2]); n0 = len(bpy.data.objects)
with bpy.data.libraries.load(sys.argv[2]) as (s, d):
    d.objects = list(s.objects)
new = d.objects; names = set(key(o) for o in new); have = {}
for o in bpy.data.objects:
    if o.type == "MESH" and o.users_collection and key(o) in names:
        have.setdefault(key(o), []).append((o, W(o).mean(0)))
col = have[("intake_manifold", "6219-11-4310")][0][0].users_collection[0]
for o in new:
    col.objects.link(o)
vl.update(); M = {}; XL.mats(M); put, pair = [], {}
for k in names:                                                             # одинаковые детали — общее сопоставление по наименьшей сумме расстояний
    a = [o for o in new if key(o) == k and k in have]
    if a:
        D = np.array([[np.linalg.norm(W(o).mean(0) - h[1]) for h in have[k]] for o in a]); i, j = linear_sum_assignment(D)
        for u, v in zip(i, j):
            pair[a[u]] = (have[k][v][0], D[u, v])
for o in new:
    tag = o.name.split("@")[0]
    if tag in MT:
        o.data.materials.clear(); o.data.materials.append(M[MT[tag]]); o["coll"] = col.name; put.append(o); continue
    q, m = pair[o]
    if m > 0.0003 or tag == "intake_manifold":
        nm = q.name; ms = list(q.data.materials); pr = {k: q[k] for k in q.keys() if k != "mass"}; bpy.data.objects.remove(q); o.name = nm; o.data.materials.clear()
        for m in ms:
            o.data.materials.append(m)
        for k, v in pr.items():
            o[k] = v
        put.append(o)
    else:
        bpy.data.objects.remove(o)
vl.update(); wp = {o: W(o) for o in put}; mine = set(put); n = 0
for o in list(bpy.data.objects):
    if o.type != "MESH" or o in mine or not len(o.data.vertices):
        continue
    c = np.array([(o.matrix_world @ Vector(q))[:] for q in o.bound_box]); lo, hi = c.min(0), c.max(0); t = None
    for p in put:
        w = wp[p]
        if (lo < w.max(0) + 0.001).all() and (hi > w.min(0) - 0.001).all():
            t = t or tree(o); r = tree(p).overlap(t)
            if r:
                n += 1; print("касание: %-44s × %-44s граней %d" % (p.name[:44], o.name[:44], len(r)))
print("переставлено и добавлено", len(put), "| деталей", n0, "->", len(bpy.data.objects), "| касаний", n)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[3])
