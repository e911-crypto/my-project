"""Подгонка головы готовой модели под 3D-точки лица с изображения (468 точек MediaPipe): гладкое поле смещений,
затухающее к затылку и шее; глазные яблоки не деформируются (сдвигаются целиком). Печатает остаток в мм."""
import bpy, json, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + os.environ.get("SRC", "reom/base.blend"))
o = bpy.data.objects["cm_reom"]; me = o.data
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh()
bvh = BVHTree.FromPolygons([v.co[:] for v in ev.vertices], [p.vertices[:] for p in ev.polygons])
L = json.load(open(S + os.environ.get("LM", "reom/lm_front.json")))["front.png"]; lm = np.array(L["lm"]); OS = 0.34
Q = np.zeros((478, 3)); ok = np.zeros(478, bool)
for i in range(478):
    x = (lm[i, 0] - 0.5) * OS; z = 1.70 - (lm[i, 1] - 0.5) * OS
    h = bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
    if h[0] is not None: Q[i] = h[0]; ok[i] = True
print("точек на модели:", ok.sum())
V0 = np.load(S + "nw/face_V478.npy")                       # лицо с изображения: X вправо на портрете, −Y к зрителю, Z вверх, зрачки в нуле, м
ipd_m = np.linalg.norm(Q[473] - Q[468]); s = ipd_m / np.linalg.norm(V0[473] - V0[468])
T = (Q[468] + Q[473]) / 2 - s * (V0[468] + V0[473]) / 2
sel = [10, 151, 9, 8, 168, 6, 50, 280, 205, 425, 116, 345, 67, 297, 109, 338, 36, 266]
T[1] += np.median([Q[i, 1] - (s * V0[i, 1] + T[1]) for i in sel])
P = s * V0 + T
print("масштаб %.3f (зрачки модели %.1f мм), сдвиг" % (s, ipd_m * 1e3), T.round(4))
co = np.array([v.co[:] for v in me.vertices]); co0 = co.copy()
mat = np.zeros(len(co), int) - 1
for p in me.polygons:
    for vi in p.vertices: mat[vi] = p.material_index
eye = mat <= 2
idx = np.arange(468)[ok[:468]]
def field(X, Qs, D, sig=0.018, reg=1.0):
    out = np.zeros_like(X)
    for a in range(0, len(X), 4000):
        d2 = ((X[a:a + 4000, None, :] - Qs[None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * sig * sig))
        out[a:a + 4000] = (W @ D) / (W.sum(1, keepdims=True) + reg)
    return out
Qc = Q[idx].copy(); hv = np.nonzero((co[:, 2] > 1.45) & ~eye)[0]
for it in range(int(os.environ.get("ITERS", 6))):
    D = P[idx] - Qc; nd = np.linalg.norm(D, axis=1)
    print("итерация %d: остаток мм — средний %.2f, p90 %.2f, макс %.2f" % (it, nd.mean() * 1e3, np.percentile(nd, 90) * 1e3, nd.max() * 1e3))
    sig = 0.02 if it < 2 else (0.012 if it < 4 else 0.008); reg = 1.0 if it < 2 else 0.5
    co[hv] += field(co[hv], Qc, D, sig, reg); Qc = Qc + field(Qc, Qc, D, sig, reg)
D = P[idx] - Qc; nd = np.linalg.norm(D, axis=1); print("итог: остаток мм — средний %.2f, p90 %.2f, макс %.2f" % (nd.mean() * 1e3, np.percentile(nd, 90) * 1e3, nd.max() * 1e3))
# глазные яблоки: каждое — целиком в зрачок с изображения
for sg, li in ((-1, 468), (1, 473)):
    m = eye & (co0[:, 0] * sg > 0); c = co0[m].mean(0); d = P[li] - Q[li]; co[m] += [d[0], 0.0, d[2]]
for v, c in zip(me.vertices, co): v.co = c
mv = np.linalg.norm(co - co0, axis=1); print("смещения вершин головы мм: среднее %.1f, макс %.1f" % (mv[hv].mean() * 1e3, mv.max() * 1e3))
np.save(S + "reom/P478.npy", P); json.dump({"s": float(s), "T": T.tolist()}, open(S + "reom/fit.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=S + os.environ.get("DST", "reom/fit.blend"))
