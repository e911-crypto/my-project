import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["body_hunter"]; n = len(o.data.vertices)
wa = np.zeros(n)
for v in o.data.vertices:
    for g in v.groups:
        nm = o.vertex_groups[g.group].name
        if any(nm.startswith(p) for p in ("DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")): wa[v.index] += g.weight
co = np.array([v.co[:] for v in o.data.vertices]); A = wa > 0.6
pA = [p.vertices[:] for p in o.data.polygons if all(A[i] for i in p.vertices) and co[list(p.vertices), 2].mean() < 1.25]
pB = [p.vertices[:] for p in o.data.polygons if not any(A[i] for i in p.vertices)]
print("пересечений рук с телом: %d" % len(BVHTree.FromPolygons(co.tolist(), pA).overlap(BVHTree.FromPolygons(co.tolist(), pB))))
ov = BVHTree.FromPolygons(co.tolist(), pA).overlap(BVHTree.FromPolygons(co.tolist(), pB)); print("высоты пересечений рук:", sorted(set(round(float(np.mean(co[list(pA[i]), 2])), 2) for i, j in ov))[:40])
print("x пересечений:", sorted(set(round(float(np.mean(co[list(pB[j]), 0])), 2) for i, j in ov))[:40])
