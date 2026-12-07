"""Лицо по лысым снимкам ИИ: опорные точки лица (MediaPipe, 478) со всех кадров → 3D-положения точек (триангуляция
по ортографическим камерам, камеры уточняются по тем же точкам), сдвиг сетки лица к ним плавным полем (по каркасу,
с обратной связью по плотной поверхности). Печатает расхождение точек по кадрам (мм) до/после.
python face_fit_bald.py -- src dst  (env ITERS, SIG — радиус поля, м)"""
import bpy, sys, os, json, numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E_ = lambda k, d: float(os.environ.get(k, d))
LM = json.load(open(S + "ref3/landmarks.json")); Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy"))
OVAL = {10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109}
wq = np.array([0.3 if k in OVAL else 1.0 for k in qi])
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
def dense():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); em = o.evaluated_get(dg).to_mesh(); V = np.array([v.co[:] for v in em.vertices]); o.evaluated_get(dg).to_mesh_clear(); return V
D0 = dense(); qv = cKDTree(D0).query(Qc)[1]          # точки разметки → вершины плотной поверхности (топология постоянна)
def axes(c):
    yaw, pit, rol = c[:3]; cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
def proj(P, c): X, Y, Z = axes(c); return np.c_[P @ X * c[3] + c[4], -(P @ Y) * c[3] + c[5]]
FR = [k[:-4] for k in sorted(LM) if k[:-4] not in os.environ.get("SKIPF", "b3panel_0").split(",")]
PX = {f: np.array(LM[f + ".png"]["lm"])[:, :2] * [LM[f + ".png"]["w"], LM[f + ".png"]["h"]] for f in FR}
def fitcam(P, f, c0=None):
    pp = PX[f][qi]; best = None; inits = [c0] if c0 is not None else [[y, p, 0, LM[f + ".png"]["w"] * 4.0, pp[:, 0].mean(), pp[:, 1].mean()] for y in np.radians(np.arange(-80, 81, 20)) for p in np.radians((-30, 0, 30))]
    for c in inits:
        r = least_squares(lambda c_: ((proj(P, c_) - pp) * wq[:, None]).ravel(), c, loss="soft_l1", f_scale=3.0)
        if best is None or r.cost < best.cost: best = r
    return best.x
def report(P, cams, tag):
    out = []
    for f in FR:
        e = np.linalg.norm(proj(P, cams[f]) - PX[f][qi], axis=1)[wq > 0.5] * 1e3 / abs(cams[f][3]); out.append("%s %.2f" % (f, e.mean()))
    print("%s — расхождение точек лица, мм: %s" % (tag, "; ".join(out)))
co = np.array([v.co[:] for v in me.vertices]); mi = np.zeros(len(co), int)
for p in me.polygons:
    for v in p.vertices: mi[v] = max(mi[v], p.material_index)
P = D0[qv]; cams = {f: fitcam(P, f) for f in FR}; report(P, cams, "до")
SIG = E_("SIG", 0.012)
for it in range(int(E_("ITERS", 4))):
    # триангуляция: P_j = argmin Σ_f |proj_f(P) − lm_f|² + λ|P − P_cur|²
    T = np.zeros_like(P); lam = E_("LAM", 0.05)
    for j in range(len(P)):
        A = []; b = []
        for f in FR:
            X, Y, Z = axes(cams[f]); s = cams[f][3]; u, v = PX[f][qi[j]]; A += [X * s, -Y * s]; b += [u - cams[f][4], v - cams[f][5]]
        A = np.array(A); b = np.array(b); sc = np.mean([abs(cams[f][3]) for f in FR])
        T[j] = np.linalg.solve(A.T @ A + (lam * sc) ** 2 * np.eye(3), A.T @ b + (lam * sc) ** 2 * P[j])
    dP = T - P; dP -= dP.mean(0)             # общий сдвиг — дело камер
    for _ in range(3):
        cur = dense()[qv]; need = (T - T.mean(0) + cur.mean(0)) - cur
        hd = (mi == 3) | (mi <= 2); dd = np.linalg.norm(co[:, None, :] - cur[None, :, :], axis=2) if False else None
        tr = cKDTree(cur); d_, j_ = tr.query(co, k=12, distance_upper_bound=4 * SIG); w = np.where(np.isfinite(d_), np.exp(-(d_ / SIG) ** 2), 0) * wq[np.minimum(j_, len(qi) - 1)]
        jj = np.minimum(j_, len(qi) - 1); disp = (w[..., None] * need[jj]).sum(1) / np.maximum(w.sum(1), 1e-9)[:, None]; conf = np.clip(w.max(1) * 1.5, 0, 1) * hd
        co = co + disp * conf[:, None] * 1.3
        for v, c in zip(me.vertices, co): v.co = c
        me.update()
    P = dense()[qv]; cams = {f: fitcam(P, f, cams[f]) for f in FR}; report(P, cams, "проход %d" % (it + 1))
json.dump({f: cams[f].tolist() for f in FR}, open(S + "reom/face_cams.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=a[1])
