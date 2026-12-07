import bpy, sys, numpy as np
from scipy.spatial import cKDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
bpy.ops.wm.open_mainfile(filepath=S + "reom/V23pose.blend"); o = bpy.data.objects["cm_reom"]; me = o.data
co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co); W = RL.weights()
def wsum(keys):
    w = np.zeros(n)
    for nm, (idx, ww) in W.items():
        if nm.startswith(tuple("DEF-" + k for k in keys)): w[idx] += ww
    return w
tot = wsum(("",)); w_leg = wsum(("thigh", "shin")) / np.maximum(tot, 1e-9); w_arm = wsum(("upper_arm", "forearm", "hand", "palm", "f_", "thumb")) / np.maximum(tot, 1e-9)
sb = o.modifiers["sub"]; sb.levels = sb.render_levels; dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh()
V = np.array([v.co[:] for v in em.vertices]); N = np.array([v.normal[:] for v in em.vertices]); pm = np.array([p.material_index for p in em.polygons]); pv = [p.vertices[:] for p in em.polygons]
print("eval verts", len(V), "polys", len(pv), "poly sizes", set(len(p) for p in pv))
vm = np.zeros(len(V), int) - 1
for p, m in zip(pv, pm): vm[list(p)] = np.maximum(vm[list(p)], m)
kd = cKDTree(co); d, i = kd.query(V, 4); ww = 1 / (d + 1e-4); ww /= ww.sum(1)[:, None]; wa = (w_arm[i] * ww).sum(1); wl = (w_leg[i] * ww).sum(1)
skin = (vm >= 4) & (vm <= 6); ax = np.abs(V[:, 0])
for k in ("spine_tail", "spine.003_tail", "thigh.L_head", "upper_arm.L_head", "upper_arm.L_tail", "spine_head", "spine.001_tail", "spine.002_tail"): print(k, np.round(J[k], 3))
# пах
c = skin & (ax < 0.02) & (V[:, 2] < J["thigh.L_head"][2]) & (V[:, 2] > J["thigh.L_head"][2] - 0.25) & (wl < 0.55); zc = V[c][:, 2].min(); print("zc (w_leg<0.55)", round(zc, 4), "y at zc", np.round(V[c][np.argmin(V[c][:, 2])], 3))
for dz in (0.03, 0.02, 0.01, 0.005, 0.0, -0.005, -0.01, -0.02, -0.03, -0.05):
    s = skin & (np.abs(V[:, 2] - (zc + dz)) < 0.003) & (V[:, 0] > 0) & (ax < 0.08)
    if s.sum(): print("  z=zc%+.3f: min x of right-side skin %.1f мм (n=%d), w_leg at min %.2f" % (dz, V[s][:, 0].min() * 1e3, s.sum(), wl[s][np.argmin(V[s][:, 0])]))
# линия груди
z_nb = J["spine.003_tail"][2]; t = (vm == 4) & (wa < 0.2) & (V[:, 2] > zc + 0.22) & (V[:, 2] < z_nb - 0.04); k = np.argmin(V[t][:, 1]); zb2 = V[t][k, 2]; print("bust apex", np.round(V[t][k], 3))
xo = J["upper_arm.L_head"][0] - 0.010; xi = xo - 0.038; xc = (xo + xi) / 2
s = skin & (np.abs(ax - xc) < 0.005) & (V[:, 2] > z_nb - 0.08); k = np.argmax(V[s][:, 2]); z_sh = V[s][k, 2]; print("strap x out/in %.3f/%.3f; shoulder top at strap centre" % (xo, xi), np.round(V[s][k], 3), "w_arm", round(wa[s][k], 2)); L = z_sh - zc; print("L=%.3f" % L)
for xx in (xi, xc, xo, xo + 0.01):
    s = skin & (np.abs(ax - xx) < 0.004) & (V[:, 2] > z_nb - 0.08); k = np.argmax(V[s][:, 2]); print("   x=%.3f top z=%.3f y=%.3f w_arm=%.2f" % (xx, V[s][k, 2], V[s][k, 1], wa[s][k]))
for f, nm in ((0.29, "низ выреза спины"), (0.485, "низ топа"), (0.594, "верх трусов"), (0.736, "бок выреза ноги")): print("  %s: z=%.3f" % (nm, z_sh - f * L))
# подмышка
bl = skin & (wa > 0.35) & (wa < 0.65) & (V[:, 0] > 0); print("armpit (min z of blend ring) z=%.3f at" % V[bl][:, 2].min(), np.round(V[bl][np.argmin(V[bl][:, 2])], 3))
# талия: полуширина туловища по высоте
print("полуширина туловища (w_arm<0.3) и толщина по высоте:")
for z in np.arange(zc - 0.02, z_sh, 0.03):
    s = skin & (np.abs(V[:, 2] - z) < 0.006) & (wa < 0.3)
    if s.sum(): print("   z=%.3f (f=%.3f): |x|max=%.3f  y %.3f..%.3f; y at xmax %.3f" % (z, (z_sh - z) / L, ax[s].max(), V[s][:, 1].min(), V[s][:, 1].max(), V[s][np.argmax(ax[s]), 1]))
# пупок: самая вдавленная центральная точка живота
s = skin & (ax < 0.006) & (V[:, 1] < J["spine_tail"][1]) & (V[:, 2] > zc + 0.12) & (V[:, 2] < zb2 - 0.08); P = V[s]; o_ = np.argsort(P[:, 2]); P = P[o_]
from numpy.polynomial import polynomial as pl
cf = pl.polyfit(P[:, 2], P[:, 1], 5); dv = P[:, 1] - pl.polyval(P[:, 2], cf); print("пупок z=%.3f (вдавлен на %.1f мм от сглаженной линии живота)" % (P[np.argmax(dv), 2], dv.max() * 1e3))
# ягодицы: профиль сзади
for dz in (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18):
    s = skin & (np.abs(V[:, 2] - (zc + dz)) < 0.004) & (V[:, 1] > J["spine_tail"][1]) & (wa < 0.3)
    if not s.sum(): continue
    P = V[s]; cen = P[np.abs(P[:, 0]) < 0.006]; k = np.argmax(P[:, 1]); print("  зад z=zc%+.2f: y_max=%.3f при |x|=%.3f; y по центру=%.3f; глубина складки %.1f мм" % (dz, P[k, 1], abs(P[k, 0]), cen[:, 1].max() if len(cen) else np.nan, (P[k, 1] - (cen[:, 1].max() if len(cen) else np.nan)) * 1e3))
ed = np.array([e.vertices[:] for e in em.edges]); el = np.linalg.norm(V[ed[:, 0]] - V[ed[:, 1]], axis=1); tor = skin[ed[:, 0]] & (V[ed[:, 0], 2] > zc) & (V[ed[:, 0], 2] < z_sh) & (wa[ed[:, 0]] < 0.3); print("длина рёбер на туловище: медиана %.1f мм, 95%% %.1f мм, макс %.1f мм" % (np.median(el[tor]) * 1e3, np.percentile(el[tor], 95) * 1e3, el[tor].max() * 1e3))
