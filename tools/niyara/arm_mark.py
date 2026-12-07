import bpy, sys, json, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["body_hunter"]; me = o.data; n = len(me.vertices)
wa = np.zeros(n)
for v in me.vertices:
    for g in v.groups:
        nm = o.vertex_groups[g.group].name
        if any(nm.startswith(p) for p in ("DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")): wa[v.index] += g.weight
co = np.array([v.co[:] for v in me.vertices]); A = wa > 0.6
iA = [p.index for p in me.polygons if all(A[i] for i in p.vertices) and co[list(p.vertices), 2].mean() < 1.25]
iB = [p.index for p in me.polygons if not any(A[i] for i in p.vertices)]
ov = BVHTree.FromPolygons(co.tolist(), [me.polygons[i].vertices[:] for i in iA]).overlap(BVHTree.FromPolygons(co.tolist(), [me.polygons[i].vertices[:] for i in iB]))
bad = sorted(set([iA[i] for i, j in ov] + [iB[j] for i, j in ov])); json.dump(bad, open(a[0] + ".bad.json", "w"))
for i, j in ov[:6]:
    print("рука", np.round(co[list(me.polygons[iA[i]].vertices)].mean(0), 3), "тело", np.round(co[list(me.polygons[iB[j]].vertices)].mean(0), 3), "w тела", np.round(wa[list(me.polygons[iB[j]].vertices)].max(), 2))
print("пар", len(ov))
