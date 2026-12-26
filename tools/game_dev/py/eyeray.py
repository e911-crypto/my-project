# eyeray.py <вид: ex,ey,ez,pitch°,fov верт.,W,H> px,py … -- <glb…> [dn=] : что видно в точке кадра (вид с места водителя, yaw 0), до 6 попаданий по лучу
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree; from mathutils import Vector
sys.path.insert(0, "/tmp/claude-0/s/718508550657/scratchpad/m48/tools_py"); from wind_lib import load
a = sys.argv[1:]; i = a.index("--"); ex, ey, ez, pt, fv, W, H = [float(q) for q in a[0].split(",")]; V, F, L, n = [], [], [], 0
for f in [q for q in a[i + 1:] if q.endswith(".glb")]:
    for nm, mt, p, N, I in load(f): V.append(p); F.append(I + n); L += [(nm, mt)] * len(I); n += len(p)
b = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist()); k = np.tan(np.radians(fv / 2)) * 2 / H; c, s = np.cos(np.radians(pt)), np.sin(np.radians(pt))
for q in a[1:i]:
    x, y = [float(v) for v in q.split(",")]; u, v = (W / 2 - x) * k, (H / 2 - y) * k; d = Vector((u, s + v * c, c - v * s)).normalized(); o, r = Vector((ex, ey, ez)), []
    for _ in range(6):
        h = b.ray_cast(o, d)
        if h[0] is None: break
        r.append("%s/%s (%.3f %.3f %.3f)%s" % (*L[h[2]], *h[0], "" if h[1].dot(d) < 0 else "'")); o = h[0] + d * 1e-4
    print(q, "|", " ; ".join(r))
