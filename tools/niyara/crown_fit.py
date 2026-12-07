"""Свод черепа по анфасу (снимок ИИ b4panelA_0): по каждой строке выше бровей — левый и правый край головы на снимке и
у модели (камера кадра); вершины свода сдвигаются по x так, чтобы края совпали (отдельно слева и справа — убирает
вмятину на виске), верх головы — по высоте макушки на снимке. python crown_fit.py -- src dst"""
import bpy, sys, os, json, numpy as np
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
FR = os.environ.get("FRAME", "b4panelA_0"); cb = json.load(open(S + "ref3/cams.json"))[FR]; X, Y = np.array(cb["X"]), np.array(cb["Y"]); s = cb["s"]
pr = np.load(S + "ref3/seg_%s_prob.npy" % FR).astype(np.float32); fg = ndi.binary_fill_holes(ndi.binary_opening(pr[0] < 0.5, iterations=2))
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); zbrow = Qc[[qi.index(105), qi.index(334)], 2].mean()
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices])
def dense():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); em = o.evaluated_get(dg).to_mesh(); V = np.array([v.co[:] for v in em.vertices]); o.evaluated_get(dg).to_mesh_clear(); return V
proj = lambda P: (P @ X * s + cb["tx"], -(P @ Y) * s + cb["ty"])
def edges(V):
    u, v = proj(V); hd = V[:, 2] > zbrow - 0.01; vb = v[hd & (np.abs(V[:, 2] - zbrow) < 0.004)].mean(); top = v[hd].min(); rows = np.arange(int(top) + 2, int(vb)); L = []; R = []; Lp = []; Rp = []
    for r in rows:
        m = hd & (np.abs(v - r) < 1.5)
        if m.sum() < 3: L.append(np.nan); R.append(np.nan)
        else: L.append(u[m].min()); R.append(u[m].max())
        c = np.nonzero(fg[r])[0]
        if len(c) and not np.isnan(L[-1]):
            lab, nl = ndi.label(fg[r]); mid = int((L[-1] + R[-1]) / 2); k = lab[mid] if 0 <= mid < len(lab) else 0     # отрезок строки, содержащий середину головы модели
            cc = np.nonzero(lab == k)[0] if k > 0 else c; lp, rp = cc.min(), cc.max()
            Lp.append(lp if abs(lp - L[-1]) < 0.025 * s else np.nan); Rp.append(rp if abs(rp - R[-1]) < 0.025 * s else np.nan)
        else: Lp.append(np.nan); Rp.append(np.nan)
    return rows, np.array(L), np.array(R), np.array(Lp), np.array(Rp), top, vb
for it in range(int(E("ITERS", 3))):
    V = dense(); rows, L, R, Lp, Rp, top, vb = edges(V); ptop = np.nonzero(fg[:, int((np.nanmean(L) + np.nanmean(R)) / 2)])[0].min()
    dl = np.nan_to_num((L - Lp) / s); dr = np.nan_to_num((Rp - R) / s); dl[:3] = dl[3]; dr[:3] = dr[3]        # >0: модели не хватает (край снимка дальше)
    if it == 0: print("   строки (сверху вниз), мм: слева", np.round(dl[::8] * 1e3, 1).tolist(), "справа", np.round(dr[::8] * 1e3, 1).tolist())
    dl = ndi.gaussian_filter1d(dl, 6); dr = ndi.gaussian_filter1d(dr, 6); dl = np.clip(dl, -0.012, 0.012); dr = np.clip(dr, -0.012, 0.012)
    print("проход %d: край слева %+.1f/|%.1f| мм, справа %+.1f/|%.1f| мм, макушка %+.1f мм" % (it, dl.mean() * 1e3, np.abs(dl).mean() * 1e3, dr.mean() * 1e3, np.abs(dr).mean() * 1e3, (top - ptop) / s * 1e3))
    uc, vc = proj(co); hd = co[:, 2] > zbrow - 0.01
    ri = np.clip(np.round(vc - rows[0]).astype(int), 0, len(rows) - 1); xc = np.median(co[hd, 0]); side = co[:, 0] < xc
    # сдвиг по x пропорционально удалённости от середины (край — полностью, середина — нет); на стороне камеры X ≈ (1,0,0)
    fx = np.clip(np.abs(co[:, 0] - xc) / 0.075, 0, 1) ** 1.5; wb = np.clip((co[:, 2] - (zbrow - 0.01)) / 0.02, 0, 1)
    sx = np.where(side, -dl[ri], dr[ri]) * np.sign(X[0]); co[:, 0] += sx * fx * wb * hd * 0.9
    dz = (top - ptop) / s; wz = np.clip((co[:, 2] - zbrow) / (co[:, 2].max() - zbrow), 0, 1); co[:, 2] += dz * wz * hd * 0.9 * (abs(dz) < 0.02)
    for vv, c in zip(me.vertices, co): vv.co = c
    me.update()
V = dense(); rows, L, R, Lp, Rp, top, vb = edges(V); print("итог: край слева |%.1f| мм, справа |%.1f| мм" % (np.nanmean(np.abs(L - Lp)) / s * 1e3, np.nanmean(np.abs(Rp - R)) / s * 1e3))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
