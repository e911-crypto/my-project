"""Локальное сглаживание тела у стенок межъягодичной впадины (место защемления после морфов): несколько итераций Лапласа
с плавным весом, только в зоне x ≈ ±0,03, z 0,80–0,87, сзади. python body_cleft_smooth.py -- src.blend dst.blend"""
import bpy, sys, os, numpy as np, scipy.sparse as sp
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
print("модификаторы:", [m.type for m in o.modifiers], "ключи формы:", me.shape_keys is not None, "матрица единичная:", o.matrix_world.is_identity if hasattr(o.matrix_world, "is_identity") else None)
co = np.array([v.co[:] for v in me.vertices]); n = len(co); E = np.array([e.vertices[:] for e in me.edges])
A = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr(); M = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
g = lambda x, c, s: np.exp(-((x - c) / s) ** 2)
w = g(np.abs(co[:, 0]), 0.032, float(os.environ.get("SX", 0.022))) * g(co[:, 2], 0.835, float(os.environ.get("SZ", 0.030))) * (co[:, 1] > 0.07)
w = np.clip(w * 1.6, 0, 1) * (1 - np.exp(-(co[:, 0] / 0.012) ** 2)); CAP = float(os.environ.get("CAP", 0.004)); it = int(os.environ.get("IT", 6)); P = co.copy()
for _ in range(it):
    d = M @ P - P; P += 0.5 * w[:, None] * d            # Лаплас
    d = M @ P - P; P -= 0.53 * w[:, None] * d           # шаг Таубина — без усадки объёма
dP = P - co; dd = np.linalg.norm(dP, axis=1); P = co + dP * np.minimum(1, CAP / np.maximum(dd, 1e-12))[:, None]; print("сглажено вершин (вес > 0.05): %d; сдвиг до %.2f мм (без ограничения %.2f)" % (int((w > 0.05).sum()), np.linalg.norm(P - co, axis=1).max() * 1e3, dd.max() * 1e3))
for v, c in zip(me.vertices, P): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
