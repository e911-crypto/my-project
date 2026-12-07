"""Форма головы фигуры = выверенная по снимкам ИИ модель головы (абсолютный перенос вершин, та же топология): голова
целиком, к основанию шеи плавно сходит к фигуре. python head_abs.py -- figure.blend dst.blend  (env HB — модель головы)"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
def co(f): bpy.ops.wm.open_mainfile(filepath=S + f); return np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices])
B = co(os.environ.get("HB", "reom/fitT.blend")); bpy.ops.wm.open_mainfile(filepath=a[0]); me = bpy.data.objects["cm_reom"].data; F = np.array([v.co[:] for v in me.vertices])
zt = B[:, 2].max(); band = (B[:, 2] < zt - 0.10) & (B[:, 2] > zt - 0.18); t = np.median(F[band] - B[band], 0)
W0, W1 = float(os.environ.get("W0", 0.30)), float(os.environ.get("W1", 0.24)); w = np.clip((B[:, 2] - (zt - W0)) / (W0 - W1), 0, 1); w = w * w * (3 - 2 * w); new = F + w[:, None] * (B + t - F)
for v, c in zip(me.vertices, new): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1]); d = np.linalg.norm(new - F, axis=1)
print("голова фигуры приведена к выверенной модели: сдвиг фигуры %s мм; изменено вершин %d, наибольшая правка %.1f мм" % (np.round(t * 1e3, 1), int((d > 2e-4).sum()), d.max() * 1e3))
