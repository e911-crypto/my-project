"""Естественное положение плеч (без сведения лопаток): плечевой пояс и руки смещаются вперёд и чуть вниз, лопаточная
область спины слегка округляется. python shoulders_relax.py -- src.blend dst.blend [вперёд, мм = 20] [вниз, мм = 6]"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; FW = (float(a[2]) if len(a) > 2 else 20.0) * 1e-3; DN = (float(a[3]) if len(a) > 3 else 6.0) * 1e-3
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); W = RL.weights()
tot = np.zeros(n); w = np.zeros(n)
for nm, (idx, ww) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[idx] += ww
    if any(k in nm for k in ("shoulder", "upper_arm", "forearm", "hand", "palm", "f_", "thumb")): w[idx] += ww
w /= np.maximum(tot, 1e-9)
nb = [[] for _ in range(n)]
for e in me.edges: i, j = e.vertices; nb[i].append(j); nb[j].append(i)
for _ in range(4): w = np.array([0.5 * w[i] + 0.5 * np.mean(w[nb[i]]) if nb[i] else w[i] for i in range(n)])       # плавный переход на грудь и спину
co[:, 1] -= FW * w; co[:, 2] -= DN * w; co[:, 0] -= np.sign(co[:, 0]) * 0.25 * FW * w
for v, c in zip(me.vertices, co): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("плечи: вперёд %.0f мм, вниз %.0f мм, внутрь %.0f мм (наибольший сдвиг вершины %.1f мм)" % (FW * 1e3, DN * 1e3, 0.25 * FW * 1e3, FW * 1e3 * w.max()))
