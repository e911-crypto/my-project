"""Подгонка головы готовой модели под целевую 3D-форму лица (478 точек, четыре ракурса).
Соответствие «точка разметки → точка поверхности модели» берётся один раз на исходной модели (среднее по трём кадрам разного
масштаба; разброс печатается), дальше эти точки ведутся вместе с деформацией — без повторной разметки по текстуре.
Поле смещений гладкое, затухает к затылку и шее. Глазные яблоки не деформируются: едут вместе с веками."""
import bpy, json, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "reom/base.blend")
o = bpy.data.objects["cm_reom"]; me = o.data
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh()
bvh = BVHTree.FromPolygons([v.co[:] for v in ev.vertices], [p.vertices[:] for p in ev.polygons])
Qs = []
for sc in ("0.30", "0.34", "0.40"):
    lm = np.array(json.load(open(S + "reom/lmb_%s/lm.json" % sc))["front.png"]["lm"]); OS = float(sc); q = np.full((478, 3), np.nan)
    for i in range(478):
        h = bvh.ray_cast(Vector(((lm[i, 0] - 0.5) * OS, -1.0, 1.70 - (lm[i, 1] - 0.5) * OS)), Vector((0, 1, 0)))
        if h[0] is not None: q[i] = h[0]
    Qs.append(q)
Qs = np.array(Qs); Q = np.nanmean(Qs, 0); spread = np.nanmax(np.linalg.norm(Qs - Q[None], axis=2), 0)
print("соответствие на исходной модели: разброс между тремя кадрами — средний %.2f мм, p90 %.2f мм, макс %.2f мм" % (np.nanmean(spread[:468]) * 1e3, np.nanpercentile(spread[:468], 90) * 1e3, np.nanmax(spread[:468]) * 1e3))
ov = json.load(open(S + "landmarks.json"))["_oval"]; oval = sorted({i for e in ov for i in e})
wgt = np.ones(478); wgt[oval] = 0.35                      # контур лица: положение на силуэте определяется хуже
wgt[np.isnan(Q).any(1) | (spread > 0.004)] = 0.0
V0 = np.load(S + os.environ.get("TARGET", "nw/face_V478_mv.npy"))
ipd_m = np.linalg.norm(Q[473] - Q[468]); s = ipd_m / np.linalg.norm(V0[473] - V0[468])
T = (Q[468] + Q[473]) / 2 - s * (V0[468] + V0[473]) / 2
sel = [10, 151, 9, 8, 168, 6, 50, 280, 205, 425, 116, 345, 67, 297, 109, 338, 36, 266]
T[1] += np.median([Q[i, 1] - (s * V0[i, 1] + T[1]) for i in sel])
P = s * V0 + T
print("масштаб %.4f (расстояние между зрачками модели %.2f мм)" % (s, ipd_m * 1e3))
co = np.array([v.co[:] for v in me.vertices]); co0 = co.copy()
mat = np.zeros(len(co), int) - 1
for p in me.polygons:
    for vi in p.vertices: mat[vi] = p.material_index
eye = mat <= 2
idx = np.nonzero(wgt[:468] > 0)[0]; wi = wgt[idx]
far = np.linalg.norm(P[idx] - Q[idx], axis=1) > 0.03
print("отброшено точек: без соответствия/с разбросом %d, с выбросом > 30 мм %d" % (468 - len(idx), far.sum())); idx = idx[~far]; wi = wi[~far]
def field(X, Qs_, D, sig, reg):
    out = np.zeros_like(X)
    for a in range(0, len(X), 4000):
        d2 = ((X[a:a + 4000, None, :] - Qs_[None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * sig * sig)) * wi[None]
        out[a:a + 4000] = (W @ D) / (W.sum(1, keepdims=True) + reg)
    return out
Qc = Q[idx].copy(); hv = np.nonzero((co[:, 2] > 1.45) & ~eye)[0]
sched = [(0.030, 1.0)] * 2 + [(0.020, 0.6)] * 3 + [(0.013, 0.3)] * 5 + [(0.009, 0.15)] * 8 + [(0.0075, 0.08)] * 10
for it, (sig, reg) in enumerate(sched):
    D = P[idx] - Qc
    co[hv] += field(co[hv], Qc, D, sig, reg); Qc = Qc + field(Qc, Qc, D, sig, reg)
    if it in (0, 1, 4, 9, 17, len(sched) - 1):
        nd = np.linalg.norm(P[idx] - Qc, axis=1); print("после шага %2d (σ %.1f мм): остаток — средний %.2f мм, p90 %.2f мм, макс %.2f мм" % (it + 1, sig * 1e3, nd.mean() * 1e3, np.percentile(nd, 90) * 1e3, nd.max() * 1e3))
# глазные яблоки: зрачок — точно в цель в плоскости лица, по глубине — вместе с веками; веки сохраняют исходный зазор до яблока
for sg, li in ((-1, 468), (1, 473)):
    m = eye & (co0[:, 0] * sg > 0); scl = m & (mat == 0); c0 = co0[scl].mean(0); r = np.median(np.linalg.norm(co0[scl] - c0, axis=1))
    near = hv[np.linalg.norm(co0[hv] - c0, axis=1) < 0.019]; dsk = (co[near] - co0[near]).mean(0)
    d = np.array([P[li][0] - Q[li][0], dsk[1], P[li][2] - Q[li][2]]); co[m] += d; c1 = c0 + d
    g0 = np.linalg.norm(co0[hv] - c0, axis=1) - r; lid = hv[g0 < 0.004]; g0l = g0[g0 < 0.004]
    rad = co[lid] - c1; dist = np.linalg.norm(rad, axis=1); g1 = dist - r
    k = np.clip((0.004 - g0l) / 0.0015, 0, 1)                         # ближе 2,5 мм к яблоку — зазор как у исходной модели
    newd = r + g1 * (1 - k) + g0l * k; co[lid] = c1 + rad * (newd / dist)[:, None]
    g2 = np.linalg.norm(co[lid] - c1, axis=1) - r
    print("глаз %s: сдвиг яблока %s мм (радиус %.1f мм); веки: поправлено вершин %d, макс. поправка %.2f мм; мин. зазор веко–яблоко исходный %.2f мм → стал %.2f мм" % ("Л" if sg < 0 else "П", (d * 1e3).round(2), r * 1e3, int((k > 0).sum()), np.abs(newd - dist).max() * 1e3, g0l.min() * 1e3, g2.min() * 1e3))
for v, c in zip(me.vertices, co): v.co = c
np.save(S + "reom/P478.npy", P); np.save(S + "reom/Qc.npy", Qc); np.save(S + "reom/Qidx.npy", idx)
json.dump({"s": float(s), "T": T.tolist()}, open(S + "reom/fit.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=S + "reom/fitA.blend")
