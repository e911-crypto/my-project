"""Чёткий пупок: углубление в геометрии там же, где он в исходной сетке (и на текстуре кожи). python navel.py -- src dst [глубина мм=9] [радиус мм=8]"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; DEP = (float(a[2]) if len(a) > 2 else 9.0) * 1e-3; RAD = (float(a[3]) if len(a) > 3 else 8.0) * 1e-3
bpy.ops.wm.open_mainfile(filepath=S + "reom/base.blend"); b = bpy.data.objects["cm_reom"].data; B = np.array([v.co[:] for v in b.vertices]); mat = np.zeros(len(B), int) - 1
for p in b.polygons:
    for v in p.vertices: mat[v] = max(mat[v], p.material_index)
nbr = [[] for _ in B]
for e in b.edges: i, j = e.vertices; nbr[i].append(j); nbr[j].append(i)
cand = np.nonzero((mat == 4) & (np.abs(B[:, 0]) < 0.004) & (B[:, 1] < 0.02) & (B[:, 2] > 0.95) & (B[:, 2] < 1.20))[0]
dent = np.array([B[i, 1] - np.mean([B[j, 1] for j in nbr[i]]) for i in cand]); k = cand[int(np.argmax(dent))]; print("пупок в исходной сетке: вершина %d, высота %.3f м, вдавлен на %.1f мм относительно соседей" % (k, B[k, 2], dent.max() * 1e3))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); c = co[k].copy()
d = np.sqrt(((co[:, 0] - c[0]) / 1.0) ** 2 + ((co[:, 2] - c[2]) / 1.25) ** 2 + ((co[:, 1] - c[1]) / 2.0) ** 2); w = np.exp(-(d / RAD) ** 2); rim = np.exp(-((d - 1.9 * RAD) / (0.8 * RAD)) ** 2) * (d > RAD)
co[:, 1] += DEP * w - 0.0015 * rim                            # ямка внутрь (+Y), лёгкий валик вокруг
for v, cc in zip(me.vertices, co): v.co = cc
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("пупок: глубина %.0f мм, радиус %.0f мм, затронуто вершин %d" % (DEP * 1e3, RAD * 1e3, int((w > 0.05).sum())))
