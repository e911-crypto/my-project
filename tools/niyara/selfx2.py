import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); dg = bpy.context.evaluated_depsgraph_get()
for nm in ("leggings", "top"):
    ob = bpy.data.objects[nm]
    for solid in (False, True):
        for md in ob.modifiers: md.show_viewport = solid
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); V = np.array([v.co[:] for v in m.vertices]); T = [t.vertices[:] for t in m.loop_triangles]
        b = BVHTree.FromPolygons(V.tolist(), T); bad = [(i, j) for i, j in b.overlap(b) if not set(T[i]) & set(T[j])]
        print("%s %s: пар %d" % (nm, "с толщиной" if solid else "без толщины", len(bad)))
        if bad:
            c = np.array([V[list(T[i])].mean(0) for i, _ in bad]); 
            for k, nmk, st in ((0, "x", 0.02), (2, "z", 0.02), (1, "y", 0.02)):
                q = np.round(c[:, k] / st) * st; u, n = np.unique(q, return_counts=True); print("   ", nmk, " ".join("%.2f:%d" % (x, y) for x, y in zip(u, n)))
