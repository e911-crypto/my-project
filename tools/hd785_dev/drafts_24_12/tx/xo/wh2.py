# места касаний: рамка точек пересечения граней двух деталей в машинных осях
import bpy, os, sys, numpy as np
from mathutils.bvhtree import BVHTree
R = os.environ["R"]; P = [a.split("~") for a in sys.argv[2:]]; W = {n for p in P for n in p}
with bpy.data.libraries.load(sys.argv[1]) as (a, b): b.objects = [n for n in a.objects if n in W]
O = {o.name: o for o in b.objects}
def T(o): return [o.matrix_basis @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
for a, b in P:
    Va, Fa = T(O[a]); Vb, Fb = T(O[b]); q = BVHTree.FromPolygons(Va, Fa).overlap(BVHTree.FromPolygons(Vb, Fb))
    A = np.array([Va[i][:] for f, _ in q for i in Fa[f]]); B = np.array([Vb[i][:] for _, f in q for i in Fb[f]])
    if not len(A): print(a, "~", b, "нет"); continue
    lo = np.maximum(A.min(0), B.min(0)); hi = np.minimum(A.max(0), B.max(0))
    print("%s ~ %s: пар %d  x %.4f…%.4f  y %.4f…%.4f  z %.4f…%.4f" % (a, b, len(q), lo[0], hi[0], lo[2], hi[2], -hi[1], -lo[1]))
    for nm, V in ((a, Va), (b, Vb)):
        V = np.array([v[:] for v in V]); 
        if len(V) < 1500: print("     рамка", nm[:34], "x %.4f…%.4f y %.4f…%.4f z %.4f…%.4f" % (V[:, 0].min(), V[:, 0].max(), V[:, 2].min(), V[:, 2].max(), -V[:, 1].max(), -V[:, 1].min()))
