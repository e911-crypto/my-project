"""Ягодицы с нуля по анатомическим пропорциям: задний профиль (на |x| ≈ 8–12 см) приводится к целевому — наибольшая
выпуклость в нижней трети (≈ 14 см над промежностью, при высоте ягодицы ~34 см), плавный переход в поясницу, короткий
подворот к складке под ягодицей. Сдвиги — плавные поля по каркасу, с обратной связью по плотной поверхности (3 итерации).
python glute_anat.py -- src dst   (env TSCALE — доля целевого выступа, LAT — ширина по x)"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
for m in o.modifiers:
    if m.type == 'NODES': m.show_viewport = False
co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co); yc = float(J["spine_head"][1]); W = RL.weights(); wa = np.zeros(n); tot = np.zeros(n)
for nm, (i, w) in W.items():
    if nm.startswith("DEF-"):
        tot[i] += w
        if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[i] += w
body = (wa / np.maximum(tot, 1e-9)) < 0.1
c_ = body & (np.abs(co[:, 0]) < 0.02) & (co[:, 2] < J["thigh.L_head"][2]) & (co[:, 2] > J["thigh.L_head"][2] - 0.30); zc = E("ZC", float(co[c_, 2].min()))
# целевой профиль: z над промежностью → y (мм) на |x| ≈ 10 см; масштаб — по нынешнему наибольшему выступу
ZT = np.array([-0.06, -0.02, 0.0, 0.03, 0.06, 0.10, 0.14, 0.18, 0.22, 0.26, 0.30, 0.34, 0.38, 0.42])
FT = np.array([float(t) for t in os.environ.get('FT', '0,0.06,0.18,0.55,0.80,0.95,1.00,0.96,0.84,0.64,0.42,0.20,0.06,0').split(',')])        # доля выступа ягодицы над «основанием»
def dense():
    dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); V = np.array([v.co[:] for v in em.vertices]); o.evaluated_get(dg).to_mesh_clear(); return V
def prof(V, zs):
    out = []
    for z in zs:
        s = (np.abs(V[:, 2] - z) < 0.006) & (V[:, 1] > yc) & (np.abs(np.abs(V[:, 0]) - 0.10) < 0.02); out.append(V[s, 1].max() if s.any() else np.nan)
    return np.array(out)
zs = zc + np.linspace(-0.06, 0.42, 49); V = dense(); p0 = prof(V, zs); ok = ~np.isnan(p0); p0 = np.interp(zs, zs[ok], p0[ok])
base = np.interp(zs, [zs[0], zs[-1]], [p0[0], p0[-1]]); peak = float((p0 - base).max()) * E("TSCALE", 1.0)
tgt = base + peak * np.interp(zs - zc, ZT, FT)
print("промежность z %.3f; выступ ягодицы над основанием %.0f мм; наибольший сейчас на %.0f см над промежностью → цель 14 см" % (zc, peak * 1e3, (zs[np.argmax(p0 - base)] - zc) * 1e2))
N_ = None; LAT = E("LAT", 0.07); ax = np.abs(co[:, 0])
wx = np.exp(-((ax - 0.10) / LAT) ** 2) * np.where(ax < 0.10, 0.55 + 0.45 * np.clip(ax / 0.10, 0, 1), 1.0)       # к середине (складка) — слабее
me.update(); Nn = np.array([v.normal[:] for v in me.vertices]); back = np.clip(Nn[:, 1], 0, 1) ** 0.5 * (co[:, 1] > yc - 0.01) * body
for it in range(int(E("ITERS", 4))):
    V = dense(); p = prof(V, zs); ok = ~np.isnan(p); p = np.interp(zs, zs[ok], p[ok]); d = tgt - p
    d = np.convolve(np.pad(d, 3, mode="edge"), np.ones(7) / 7, mode="valid")
    dy = np.interp(co[:, 2], zs, d, left=0, right=0) * wx * back * 0.9
    co[:, 1] += dy
    for v, c in zip(me.vertices, co): v.co = c
    me.update(); print("  итерация %d: отклонение профиля от цели — среднее %.1f мм, наибольшее %.1f мм" % (it + 1, np.abs(tgt - p).mean() * 1e3, np.abs(tgt - p).max() * 1e3))
V = dense(); p = prof(V, zs); print("итог: профиль на |x|=10 см (над промежностью, см: мм от оси): " + ", ".join("%d:%.0f" % (round((z - zc) * 100), y * 1e3) for z, y in zip(zs[::4], p[::4])))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
