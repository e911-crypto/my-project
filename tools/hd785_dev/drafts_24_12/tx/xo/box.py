# детали сцены, чьи грани попадают в короб (машинные оси)
import bpy, sys, numpy as np
f, cols, bx = sys.argv[1], sys.argv[2].split(","), [float(q) for q in sys.argv[3].split(",")]
with bpy.data.libraries.load(f, link=False) as (a, b):
    b.collections = [c for c in a.collections if c in cols]
for c in b.collections:
    for o in c.all_objects:
        if o.type != "MESH": continue
        me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        m = np.array(o.matrix_basis); v = v @ m[:3, :3].T + m[:3, 3]; v = np.c_[v[:, 0], v[:, 2], -v[:, 1]]
        lo, hi = np.array(bx[0::2]), np.array(bx[1::2])
        if (v.max(0) < lo).any() or (v.min(0) > hi).any(): continue
        t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", t); t = v[t.reshape(-1, 3)]
        k = ((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)
        if k.any():
            q = np.clip(t[k].reshape(-1, 3), lo, hi); print("%-60s" % o.name[:60], np.round(q.min(0), 3), np.round(q.max(0), 3), c.name)
