"""Проверка позы числом: ткань лосин/топа относительно тела (знаковое расстояние до плотной поверхности; «внутри» — по лучу
чётности), и ткань левой ноги против ткани правой (сближение ближе 1 мм у внутренней стороны бёдер). python check_pose.py -- f.blend"""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
def ev(nm, mods=True):
    ob = bpy.data.objects[nm]; m = ob.evaluated_get(dg).to_mesh() if mods else ob.data; V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); m.calc_loop_triangles()
    T = np.empty(len(m.loop_triangles) * 3, int); m.loop_triangles.foreach_get("vertices", T); return V.reshape(-1, 3), T.reshape(-1, 3)
VB, TB = ev("cm_reom"); bvh = BVHTree.FromPolygons(VB.tolist(), TB.tolist())
for nm in ("leggings", "top"):
    X, _ = ev(nm, mods=False); sd = np.empty(len(X)); far = 0
    for i, x in enumerate(X):
        r = bvh.find_nearest(Vector(x))
        sd[i] = (Vector(x) - r[0]).dot(r[1]) if r[0] is not None else 1.0
    # глубоко внутри (нормаль ближайшей точки может обмануть) — проверка лучом: нечётное число пересечений = внутри
    cand = np.nonzero(sd < 0.002)[0]; inside = 0
    for i in cand:
        p = Vector(X[i]); n_ = 0; d_ = Vector((0.0, 0.0, 1.0)); q = p
        for _ in range(50):
            h = bvh.ray_cast(q + d_ * 1e-6, d_)
            if h[0] is None: break
            n_ += 1; q = h[0]
        inside += n_ % 2
    print("%s: вершин %d; ближе 0,3 мм к коже %d; со знаком < 0 %d; внутри тела по лучу %d (мин %.2f мм)" % (nm, len(X), int((sd < 0.0003).sum()), int((sd < 0).sum()), inside, sd.min() * 1e3))
X, T = ev("leggings", mods=False); L = X[:, 0] > 0.0; inn = np.abs(X[:, 0]) < 0.06
kL = cKDTree(X[L & inn]); d, _ = kL.query(X[~L & inn]); print("лосины: сближение ткани левой и правой ноги у внутренней стороны — ближе 1 мм: %d вершин, ближе 0,3 мм: %d (мин %.2f мм)" % (int((d < 0.001).sum()), int((d < 0.0003).sum()), d.min() * 1e3))
