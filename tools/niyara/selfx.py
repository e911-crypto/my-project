import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
for nm in ("leggings", "top"):
    ob = bpy.data.objects[nm]; m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); V = np.array([v.co[:] for v in m.vertices]); T = [t.vertices[:] for t in m.loop_triangles]
    b = BVHTree.FromPolygons(V.tolist(), T); bad = [(i, j) for i, j in b.overlap(b) if not set(T[i]) & set(T[j])]
    print("%s с толщиной: пересекающихся пар треугольников (не соседних): %d" % (nm, len(bad)))
    if bad: c = np.array([V[list(T[i])].mean(0) for i, _ in bad[:3000]]); print("   где: x %.4f..%.4f, y %.3f..%.3f, z %.3f..%.3f" % (c[:,0].min(), c[:,0].max(), c[:,1].min(), c[:,1].max(), c[:,2].min(), c[:,2].max()))
