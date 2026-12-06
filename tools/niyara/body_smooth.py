"""Сглаживание формы таза и бёдер (без «угловатости» от правок формы): сглаживание Таубина (без усадки) только в зоне ягодиц,
бёдер и низа спины; плотность сетки при отображении — subsurf 3. python body_smooth.py -- src dst [итераций=12]"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; IT = int(a[2]) if len(a) > 2 else 12
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co); zh = float(J["thigh.L_head"][2])
nb = [[] for _ in range(n)]
for e in me.edges: i, j = e.vertices; nb[i].append(j); nb[j].append(i)
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
W = RL.weights(); wa = np.zeros(n); tot = np.zeros(n)
for nm, (i, w) in W.items():
    if nm.startswith("DEF-"):
        tot[i] += w
        if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[i] += w
mi = np.zeros(n, int)
for p in me.polygons:
    for v in p.vertices: mi[v] = max(mi[v], p.material_index)
w = sm(co[:, 2], zh - 0.42, zh - 0.30) * (1 - sm(co[:, 2], zh + 0.12, zh + 0.20)) * ((wa / np.maximum(tot, 1e-9)) < 0.1) * (mi >= 4)
yc = float(J["spine_head"][1]); ax = np.abs(co[:, 0]); dz = co[:, 2] - zh
keep = np.exp(-(ax / 0.022) ** 2) * (co[:, 1] > yc) * sm(dz, -0.20, -0.14) * (1 - sm(dz, 0.05, 0.10))   # межъягодичная складка не сглаживается
w = w * (1 - keep)
P = co.copy(); deg = np.array([max(1, len(x)) for x in nb])
def lap(P): return np.array([P[x].mean(0) if x else P[i] for i, x in enumerate(nb)]) - P
for it in range(IT):
    P = P + (0.5 * w)[:, None] * lap(P); P = P - (0.53 * w)[:, None] * lap(P)
d = np.linalg.norm(P - co, axis=1); print("сглаживание таза и бёдер: вершин %d, сдвиг средний %.2f мм, наибольший %.1f мм" % (int((w > 0.05).sum()), d[w > 0.05].mean() * 1e3, d.max() * 1e3))
for v, c in zip(me.vertices, P): v.co = c
for md in o.modifiers:
    if md.type == 'SUBSURF': md.levels = max(md.levels, 3); md.render_levels = max(md.render_levels, 3)
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
