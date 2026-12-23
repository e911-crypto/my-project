"""Зазоры трасс до соседей: clr.py <модуль:функция → {имя: (точки мм, радиус)}> <узел.blend> …  Печатает по каждой трассе наименьшие зазоры."""
import sys, importlib, bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
m, f = sys.argv[1].split(":"); T = getattr(importlib.import_module(m), f)()
lo = np.min([np.min(p, 0) for p, r in T.values()], 0) - 30; hi = np.max([np.max(p, 0) for p, r in T.values()], 0) + 30
B = []
for fn in sys.argv[2:]:
    with bpy.data.libraries.load(fn) as (s, d): d.objects = list(s.objects)
    L = [o for o in d.objects if o and o.type == "MESH"]
    for o in L: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    for o in L:
        P = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3); M = np.array(o.matrix_world); P = (P @ M[:3, :3].T + M[:3, 3]) * 1e3; P = np.c_[P[:, 0], P[:, 2], -P[:, 1]]
        if (P.min(0) > hi).any() or (P.max(0) < lo).any(): continue
        B.append((o.name, P.min(0), P.max(0), BVHTree.FromPolygons([tuple(q) for q in P], [tuple(p.vertices) for p in o.data.polygons])))
print("соседей", len(B))
for n, (p, r) in T.items():
    p = np.array(p, float); q = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        k = max(1, int(np.linalg.norm(b - a) / 4)); q += [a + (b - a) * (i + 1) / k for i in range(k)]
    res = []
    for on, l, h, t in B:
        best = (99, None)
        for c in q:
            if (c < l - 25).any() or (c > h + 25).any(): continue
            g = t.find_nearest(Vector(c), 25 + r)
            if g[0] is not None and g[3] - r < best[0]: best = (g[3] - r, c.round(0))
        if best[0] < 8: res.append((round(best[0], 1), on[:44], best[1].tolist()))
    print(n, "длина", round(sum(np.linalg.norm(np.diff(np.array(q), axis=0), axis=1))), sorted(res)[:9])
