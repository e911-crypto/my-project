"""Ноги толще: сечения бедра и голени расширяются от оси кости (бедро сильнее, к колену и щиколотке — меньше), к средней линии —
слабее, чтобы ноги не входили друг в друга; выше тазобедренного сустава форма не меняется. python leg_thick.py -- src dst [бедро %] [голень %]"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; KT = (float(a[2]) if len(a) > 2 else 15) / 100; KC = (float(a[3]) if len(a) > 3 else 12) / 100
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co); W = RL.weights()
tot = np.zeros(n); wl = {"L": np.zeros(n), "R": np.zeros(n)}
for nm, (i, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[i] += w
    for sd in ("L", "R"):
        if any(k in nm for k in ("thigh", "shin")) and ("." + sd) in nm: wl[sd][i] += w
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
def girth(P, z, sd):
    m = (np.abs(P[:, 2] - z) < 0.015) & (np.abs(P[:, 0]) < 0.25) & (P[:, 0] * (1 if sd == "L" else -1) > 0.0); pts = P[m][:, :2]
    if len(pts) < 6: return 0
    from scipy.spatial import ConvexHull
    h = ConvexHull(pts); v = pts[h.vertices]; return float(np.linalg.norm(np.roll(v, -1, 0) - v, axis=1).sum())
new = co.copy()
for sd, sx in (("L", 1.0), ("R", -1.0)):
    w = wl[sd] / np.maximum(tot, 1e-9); hip, knee, ank = J["thigh.%s_head" % sd], J["thigh.%s_tail" % sd], J["shin.%s_tail" % sd]
    for A, B, k0, k1, k2, isth in ((hip, knee, KT * 0.6, KT, KT * 0.55, True), (knee, ank, KT * 0.55, KC, 0.0, False)):
        ax = B - A; L = np.linalg.norm(ax); u = ax / L; t = ((co - A) @ u) / L; sel = (t >= (-0.15 if isth else 0.0)) & (t <= 1.0) & (w > 0.05)
        if not isth: sel &= co[:, 2] < knee[2]
        else: sel &= co[:, 2] >= knee[2]
        P = A + np.outer(np.clip(t, 0, 1), ax); r = co - P
        f = np.where(t < 0.5, k0 + (k1 - k0) * sm(t, 0.0, 0.5), k1 + (k2 - k1) * sm(t, 0.5, 1.0))
        if isth: f = f * sm(co[:, 2], hip[2] + 0.02, hip[2] - 0.06)          # над суставом — без изменений
        inward = np.clip(-(r[:, 0] * sx) / (np.linalg.norm(r, axis=1) + 1e-9), 0, 1); f = f * (1 - 0.65 * inward)          # к средней линии — слабее
        d = r * (f * w)[:, None]; new[sel] += d[sel]
    m_ = (wl[sd] / np.maximum(tot, 1e-9) > 0.5) & (new[:, 0] * sx < 0.0015) & (new[:, 2] < J["thigh.L_head"][2]); new[m_, 0] = sx * 0.0015
zt, zk, zc = (J["thigh.L_head"][2] - 0.12), J["thigh.L_tail"][2] + 0.05, (J["thigh.L_tail"][2] + J["shin.L_tail"][2]) / 2 + 0.05
for nm_, z in (("бедро у ягодичной складки", zt), ("над коленом", zk), ("икра", zc)): print("обхват %s: %.0f → %.0f мм" % (nm_, girth(co, z, "L") * 1e3, girth(new, z, "L") * 1e3))
for v, c in zip(me.vertices, new): v.co = c
print("наибольший сдвиг %.1f мм" % (np.linalg.norm(new - co, axis=1).max() * 1e3)); me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
