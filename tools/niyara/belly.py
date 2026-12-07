"""Живот меньше: передняя стенка живота — внутрь по нормали (гауссиан вокруг точки чуть ниже пупка), бока не трогаются.
python belly.py -- src dst  (env BELLY — мм, BZ — центр от пупка, BSZ/BSX — размах)"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; me.update()
co = np.array([v.co[:] for v in me.vertices]); N = np.array([v.normal[:] for v in me.vertices]); n = len(co); W = RL.weights(); wa = np.zeros(n); tot = np.zeros(n)
for nm, (i, w) in W.items():
    if nm.startswith("DEF-"):
        tot[i] += w
        if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb", "breast")): wa[i] += w
body = (wa / np.maximum(tot, 1e-9)) < 0.1
fr = (np.abs(co[:, 0]) < 0.03) & (co[:, 1] < 0) & (co[:, 2] > 0.95) & (co[:, 2] < E("BZMAX", 1.13)); zn = float(co[fr][np.argmin(co[fr, 1]), 2])      # самая выступающая точка живота спереди
front = np.clip(-N[:, 1], 0, 1) ** 1.2 * (co[:, 1] < 0.02)
d = -E("BELLY", 15) * 1e-3 * np.exp(-(((co[:, 2] - zn - E("BZ", 0.0)) / E("BSZ", 0.09)) ** 2 + (co[:, 0] / E("BSX", 0.11)) ** 2)) * front * body
for v, c in zip(me.vertices, co + N * d[:, None]): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("живот: центр z %.3f, внутрь до %.1f мм" % (zn, -d.min() * 1e3))
