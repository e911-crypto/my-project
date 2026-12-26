# wbase.py <dump> ex,ey,ez : где основания щёток относительно стекла и что между глазом и основанием
import bpy, sys, struct, numpy as np
from mathutils.bvhtree import BVHTree; from mathutils import Vector
b = open(sys.argv[1], "rb").read(); o = 0; M = []
while o < len(b):
    n = struct.unpack_from("<I", b, o)[0]; nm = b[o + 4:o + 4 + n].decode(); o += 4 + n; v, k = struct.unpack_from("<II", b, o); o += 8
    V = np.frombuffer(b, np.float32, v * 3, o).reshape(-1, 3); o += v * 12; I = np.frombuffer(b, np.int32, k, o).reshape(-1, 3); o += k * 4; M.append((nm, V, I))
e = Vector([float(q) for q in sys.argv[2].split(",")]); R = [m for m in M if "wiper" not in m[0] and "thing_" not in m[0]]; Va, Fa, L, n = [], [], [], 0
for nm, V, I in R: Va.append(V); Fa.append(I + n); L += [nm] * len(I); n += len(V)
t = BVHTree.FromPolygons(np.concatenate(Va).tolist(), np.concatenate(Fa).tolist())
for nm, V, I in M:
    if "wiper" not in nm: continue
    print(nm[-60:], "x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f" % (V[:, 0].min(), V[:, 0].max(), V[:, 1].min(), V[:, 1].max(), V[:, 2].min(), V[:, 2].max()))
    if "base" not in nm: continue
    S = {}
    for p in V[:: max(1, len(V) // 300)]:
        d = Vector(p.tolist()) - e; q, h = e, []; D = d.length; d.normalize()
        while True:
            r = t.ray_cast(q, d, D - (q - e).length - 1e-4)
            if r[0] is None: break
            h.append(L[r[2]].split("/")[-1]); q = r[0] + d * 1e-4
            if len(h) > 5: break
        k = " > ".join(dict.fromkeys(h)) or "НИЧЕГО — в салоне"; S[k] = S.get(k, 0) + 1
    for k, c in sorted(S.items(), key=lambda x: -x[1])[:4]: print("     %4d  %s" % (c, k[-150:]))
    P = Vector(V.mean(0).tolist()); r = t.find_nearest(P); print("     ближайшая деталь:", L[r[2]].split("/")[-1], "%.1f мм" % (r[3] * 1000))
