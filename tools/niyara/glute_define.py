"""Чёткий контур каждой ягодицы: глубже межъягодичная складка по всей высоте, ясная поперечная складка под каждой ягодицей,
каждая ягодица — отдельный круглый объём (сдвиги по нормали, плавные). python glute_define.py -- src dst (env: CLEFT, FOLD, ROUND — мм)"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E_ = lambda k, d: float(os.environ.get(k, d)) * 1e-3
CLEFT, FOLD, ROUND = E_("CLEFT", 9), E_("FOLD", 8), E_("ROUND", 6)
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); me.update(); N = np.array([v.normal[:] for v in me.vertices])
J = RL.joints(co); zh = float(J["thigh.L_head"][2]); yc = float(J["spine_head"][1]); W = RL.weights(); wa = np.zeros(n); tot = np.zeros(n)
for nm, (i, w) in W.items():
    if nm.startswith("DEF-"):
        tot[i] += w
        if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[i] += w
body = (wa / np.maximum(tot, 1e-9)) < 0.1; back = np.clip(N[:, 1], 0, 1) ** 0.5 * (co[:, 1] > yc); ax = np.abs(co[:, 0]); dz = co[:, 2] - zh
g = lambda x, s: np.exp(-(x / s) ** 2); sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
cleft = -CLEFT * g(ax, 0.012) * sm(dz, -0.17, -0.12) * (1 - sm(dz, 0.08, 0.13))                                  # межъягодичная складка
zf = -0.125 - 0.025 * (ax / 0.12) ** 2; fold = -FOLD * g(dz - zf, 0.011) * sm(ax, 0.010, 0.025) * (1 - sm(ax, float(__import__('os').environ.get('FOLDX', 0.15)), float(__import__('os').environ.get('FOLDX', 0.15)) + 0.04))          # складка под ягодицей
rnd = ROUND * g(np.hypot((ax - 0.075) / 0.055, (dz + 0.055) / 0.06), 1.0)                                         # круглый объём каждой ягодицы
d = (cleft + fold + rnd) * back * body; new = co + N * d[:, None]
for v, c in zip(me.vertices, new): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("контур ягодиц: сдвиги от %+.1f до %+.1f мм" % (d.min() * 1e3, d.max() * 1e3))
