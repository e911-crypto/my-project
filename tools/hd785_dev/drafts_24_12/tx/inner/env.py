import bpy, os, numpy as np
bpy.ops.wm.open_mainfile(filepath=os.environ["R"] + "/tx/inner/inner.blend"); m = {}; b = np.arange(0, 960, 10)
for o in bpy.data.collections["tx_inner"].objects:
    V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world); V = (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1e3; r = np.hypot(V[:, 1], V[:, 2]); u0, u1 = V[:, 0].min(), V[:, 0].max()
    e = np.array([[f.vertices[0], f.vertices[1]] for f in o.data.edges]); a, c = V[e[:, 0], 0], V[e[:, 1], 0]; rr = np.minimum(r[e[:, 0]], r[e[:, 1]]) if False else np.maximum(r[e[:, 0]], r[e[:, 1]])
    for i in b:
        k = (np.minimum(a, c) < i + 10) & (np.maximum(a, c) > i)
        if k.any():
            x = rr[k].max()
            if x > m.get(i, (0,))[0]: m[i] = (x, o.name.split("@")[1])
p = None
for i in b:
    x = m.get(i); q = (round(x[0], 1), x[1]) if x else None
    if q != p: print(i, q)
    p = q
