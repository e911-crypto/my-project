import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "reom/V23pose.blend"); o = bpy.data.objects["cm_reom"]
o.modifiers["sub"].levels = 3; dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); nv = len(em.vertices)
V = np.empty(nv * 3, np.float32); em.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); zc = 0.800
xs = np.arange(0.0, 0.135, 0.01)
for dz in (0.0, 0.02, 0.04, 0.06, 0.09, 0.12, 0.16, 0.20, 0.24):
    s = (np.abs(V[:, 2] - (zc + dz)) < 0.004) & (V[:, 1] > 0.06) & (np.abs(V[:, 0]) < 0.14); P = V[s]; r = []
    for x0 in xs:
        q = np.abs(np.abs(P[:, 0]) - x0) < 0.004; r.append("%3.0f" % (P[q][:, 1].max() * 1e3) if q.sum() else "  -")
    print("z=пах%+4.0f: y сзади (мм) по |x|=0..130 через 10: " % (dz * 1e3) + " ".join(r))
