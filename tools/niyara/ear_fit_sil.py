"""Уши по снимкам ИИ: для каждого уха — подобие (масштаб, отклонение от головы, сдвиг) вокруг корня уха, подбор по силуэтам
кадров спереди/сзади (там ухо выходит за контур головы): 1 − IoU в окне вокруг уха. python ear_fit_sil.py -- src dst"""
import bpy, sys, os, json, math, numpy as np
from scipy import ndimage as ndi
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; CB = json.load(open(S + "ref3/cams.json")); FR = os.environ.get("FR", "b4panelA_0,b3panel_1,b34L,b4panelA_3").split(",")
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; C = np.array([v.co[:] for v in me.vertices])
dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); em.calc_loop_triangles(); D = np.array([v.co[:] for v in em.vertices]); T = np.array([t.vertices[:] for t in em.loop_triangles])
ew = np.zeros(len(C))
for nm, (i, w) in RL.weights().items():
    if nm.startswith("DEF-ear"): ew[i] += w
ew = np.clip(ew * 1.4, 0, 1); dn, dj = cKDTree(C).query(D, k=4); dw = (ew[dj] / (dn + 1e-4)).sum(1) / (1 / (dn + 1e-4)).sum(1)     # вес уха на плотной сетке
zt = D[:, 2].max(); headT = T[(D[T][:, :, 2].min(1) > zt - 0.28)]
masks = {f: ndi.binary_fill_holes(np.load(S + "ref3/seg_%s_prob.npy" % f).astype(np.float32)[0] < 0.5) for f in FR}
def xf(P, piv, p, side):
    s, yaw, tx, ty, tz = p; a_ = side * yaw; R = np.array([[math.cos(a_), -math.sin(a_), 0], [math.sin(a_), math.cos(a_), 0], [0, 0, 1]])
    return (P - piv) @ R.T * s + piv + np.array([side * tx, ty, tz])
def apply(P, ws, params):
    Q = P.copy()
    for side, p in params.items():
        m = (np.sign(P[:, 0]) == side) & (ws > 0.01); piv = PIV[side]; Q[m] = P[m] + ws[m, None] * (xf(P[m], piv, p, side) - P[m])
    return Q
PIV = {}
for side in (1, -1):
    m = (np.sign(D[:, 0]) == side) & (dw > 0.05) & (dw < 0.4); PIV[side] = D[m].mean(0)
def cost_side(side, p):
    Q = apply(D, dw, {side: p}); tot = 0; n = 0
    for f in FR:
        cb = CB[f]; X, Y = np.array(cb["X"]), np.array(cb["Y"]); s_ = cb["s"]; uv = np.c_[Q @ X * s_ + cb["tx"], -(Q @ Y) * s_ + cb["ty"]]; H, W = masks[f].shape
        e = (np.sign(D[:, 0]) == side) & (dw > 0.3); ue = uv[e]
        if (Q[e] @ np.array(cb["Z"]) ).mean() is None: continue
        x0, y0 = ue.min(0) - 0.015 * s_; x1, y1 = ue.max(0) + 0.015 * s_; x0, y0 = max(0, int(x0)), max(0, int(y0)); x1, y1 = min(W, int(x1)), min(H, int(y1))
        if x1 - x0 < 5 or y1 - y0 < 5: continue
        im = Image.new("L", (x1 - x0, y1 - y0), 0); dr = ImageDraw.Draw(im); sel = headT[((uv[headT][:, :, 0].max(1) > x0) & (uv[headT][:, :, 0].min(1) < x1) & (uv[headT][:, :, 1].max(1) > y0) & (uv[headT][:, :, 1].min(1) < y1))]
        for t in sel: dr.polygon([(uv[i, 0] - x0, uv[i, 1] - y0) for i in t], fill=255)
        mm = np.asarray(im) > 0; pm = masks[f][y0:y1, x0:x1]; un = (mm | pm).sum()
        if un > 50: tot += 1 - (mm & pm).sum() / un; n += 1
    return tot / max(n, 1)
best = {}
pen = lambda p: 0.02 * (max(0, abs(math.degrees(p[1])) - 15) + 1e3 * max(0, np.abs(p[2:]).max() - 0.005) + 20 * max(0, abs(p[0] - 1) - 0.15))
cj = lambda p: (cost_side(1, p) + cost_side(-1, p)) / 2 + pen(p)          # оба уха одинаково (симметрично) — устойчиво к шуму силуэтов
p0 = np.array([1.0, 0.0, 0.0, 0.0, 0.0]); c0 = cj(p0); st = np.array([0.05, 0.08, 0.002, 0.002, 0.002]); sim = np.vstack([p0] + [p0 + np.eye(5)[i] * st[i] for i in range(5)])
r = minimize(cj, p0, method="Nelder-Mead", options={"maxiter": 500, "initial_simplex": sim}); p = r.x
p[0] = np.clip(p[0], 0.85, 1.15); p[1] = np.clip(p[1], -0.26, 0.26); p[2:] = np.clip(p[2:], -0.005, 0.005); best = {1: p, -1: p}
print("уши (симметрично): несовпадение силуэта %.1f %% → %.1f %%; масштаб %.2f, отклонение %+.1f°, сдвиг %s мм" % (100 * c0, 100 * cj(p), p[0], math.degrees(p[1]), np.round(p[2:] * 1e3, 1)))
# на каркас
PIVc = {}
for side in (1, -1):
    m = (np.sign(C[:, 0]) == side) & (ew > 0.05) & (ew < 0.4); PIVc[side] = C[m].mean(0)
PIV = PIVc; newC = apply(C, ew, best)
for v, c in zip(me.vertices, newC): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
