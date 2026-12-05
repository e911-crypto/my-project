"""Ноги вместе: каждая нога поворачивается в тазобедренном суставе к средней линии, пока стопы не встанут рядом (без просвета).
python legs_together.py -- src.blend dst.blend [зазор между стопами, мм = 6]"""
import bpy, sys, math, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; GAP = (float(a[2]) if len(a) > 2 else 6.0) * 1e-3
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); W = RL.weights(); J = RL.joints(co)
tot = np.zeros(n); wl = {"L": np.zeros(n), "R": np.zeros(n)}
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[idx] += w
    for sd in "LR":
        if any(k in nm for k in ("thigh", "shin", "foot", "toe", "heel", "knee")) and ("." + sd) in nm: wl[sd][idx] += w
new = co.copy()
for sd, sg in (("L", 1.0), ("R", -1.0)):
    w = wl[sd] / np.maximum(tot, 1e-9); hp = J["thigh.%s_head" % sd]; foot = co[(w > 0.9) & (co[:, 2] < J["shin.%s_tail" % sd][2])]; xin = (foot[:, 0] * sg).min()          # внутренний край стопы
    ang = math.atan2(xin - GAP / 2, hp[2] - foot[:, 2].mean()); c, s_ = math.cos(sg * ang), math.sin(sg * ang); R = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    p = (co - hp) @ R.T + hp; new += w[:, None] * (p - co); print("нога %s: поворот к средней линии %.1f°; внутренний край стопы был в %.0f мм от оси" % (sd, math.degrees(ang), xin * 1e3))
for sd, sg in (("L", 1.0), ("R", -1.0)):                    # бёдра не заходят за среднюю плоскость
    w = wl[sd] / np.maximum(tot, 1e-9); m = (w > 0.5) & (new[:, 0] * sg < 0.001); new[m, 0] = sg * 0.001; print("  у средней плоскости поправлено вершин:", int(m.sum()))
new[:, 2] += co[:, 2].min() - new[:, 2].min()
for v, c_ in zip(me.vertices, new): v.co = c_
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
