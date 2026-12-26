# raycast.py <dx,dy,dz> <x,y,z> … -- <glb…>: первое попадание луча (узел, материал, точка, нормаль); dn=<сдвиг по высоте>
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree; from mathutils import Vector
sys.path.insert(0, "/tmp/claude-0/s/718508550657/scratchpad/m48/tools_py"); from wind_lib import load
a = sys.argv[1:]; i = a.index("--"); d = Vector([float(q) for q in a[0].split(",")]).normalized(); P = [Vector([float(q) for q in s.split(",")]) for s in a[1:i]]; dn = float(([q[3:] for q in a if q.startswith("dn=")] or [0])[0]); V, F, L, n = [], [], [], 0
for f in [q for q in a[i + 1:] if q.endswith(".glb")]:
    for nm, mt, p, N, I in load(f): V.append(p + [0, dn, 0]); F.append(I + n); L += [(nm, mt)] * len(I); n += len(p)
b = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
for p in P:
    o, r = p, []
    for _ in range(5):
        h = b.ray_cast(o, d)
        if h[0] is None: break
        r.append("%s/%s (%.3f %.3f %.3f) n(%.2f %.2f %.2f)" % (*L[h[2]], *h[0], *h[1])); o = h[0] + d * 1e-4
    print(tuple(round(q, 3) for q in p), "|", " ; ".join(r))
