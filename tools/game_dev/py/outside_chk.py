# что из шасси и салона торчит сквозь кузов: точка, из которой видно небо почти во все стороны, а выше уровня порога быть не должна
# outside_chk.py <кузов.glb> <что проверять.glb…> [y=0.70]
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree; from mathutils import Vector
sys.path.insert(0, "/tmp/claude-0/s/718508550657/scratchpad/m48/tools_py")
from wind_lib import load
A = [a for a in sys.argv[1:] if a.endswith(".glb")]; Y = float(([a[2:] for a in sys.argv if a.startswith("y=")] or [.70])[0])
V = []; F = []; n = 0
for nm, mt, P, N, I in load(A[0]): V.append(P); F.append(I + n); n += len(P)
bv = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
g = (1 + 5 ** .5) / 2; D = []
for i in range(60): z = 1 - (i + .5) / 60 * 1.05; r = max(0, 1 - z * z) ** .5; a = 2 * np.pi * i / g; D.append(Vector((r * np.cos(a), z, r * np.sin(a))))
for f in A[1:]:
    R = {}
    for nm, mt, P, N, I in load(f):
        Q = np.unique(np.round(P[P[:, 1] > Y], 2), axis=0)
        for q in Q:
            o = Vector(q); free = sum(bv.ray_cast(o + d * .002, d)[0] is None for d in D)
            if free > 33: R.setdefault((nm, mt), []).append((free, *q))
    print(f.split("models/")[-1], "— видно снаружи:", len(R))
    for k, L in sorted(R.items(), key=lambda t: -len(t[1]))[:14]: L = np.array(L); print("   %-12s %-9s точек %4d, x %.2f…%.2f y %.2f…%.2f z %.2f…%.2f, неба до %d %%" % (*k, len(L), L[:, 1].min(), L[:, 1].max(), L[:, 2].min(), L[:, 2].max(), L[:, 3].min(), L[:, 3].max(), L[:, 0].max() / .6))
