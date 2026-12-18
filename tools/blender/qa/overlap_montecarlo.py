# Объём пересечения пары выборкой точек (луч, чётность) — независимая проверка, когда EXACT-булева даёт сбой на совпадающих гранях
# (признак: объём больше габарита детали или 2V/S в десятки мм). BLEND=<.blend> PAIRS="a|b;c|d" python3 overlap_montecarlo.py
import bpy, bmesh, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
def tree(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t
def inside(t, p):
    n = 0; q = Vector(p); d = Vector((0.5773, 0.5774, 0.5775))
    while True:
        h = t.ray_cast(q, d)
        if h[0] is None: break
        n += 1; q = h[0] + d * 1e-7
    return n % 2 == 1
for pr in os.environ["PAIRS"].split(";"):
    a, b = pr.split("|"); A, B = bpy.data.objects[a], bpy.data.objects[b]
    bb = [A.matrix_world @ Vector(c) for c in A.bound_box] + [B.matrix_world @ Vector(c) for c in B.bound_box]
    lo = np.max([np.min([[v.x, v.y, v.z] for v in bb[:8]], 0), np.min([[v.x, v.y, v.z] for v in bb[8:]], 0)], 0)
    hi = np.min([np.max([[v.x, v.y, v.z] for v in bb[:8]], 0), np.max([[v.x, v.y, v.z] for v in bb[8:]], 0)], 0)
    if np.any(hi <= lo): print("MC", a, "нет пересечения габаритов"); continue
    ta, tb = tree(A), tree(B); rng = np.random.default_rng(1); N = 40000; k = 0
    for p in rng.uniform(lo, hi, (N, 3)):
        if inside(ta, p) and inside(tb, p): k += 1
    print("MC %s × %s: %.1f мм³ (%d/%d точек, объём габарита %.0f мм³)" % (a[:32], b[:32], k / N * np.prod(hi - lo) * 1e9, k, N, np.prod(hi - lo) * 1e9))
