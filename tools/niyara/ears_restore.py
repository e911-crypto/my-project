"""Уши — исходной формы (из модели до подгонки свода): вершины уха берутся из src0, сдвинутые вместе с окружающей кожей головы
(средний сдвиг соседних не-ушных вершин), переход по весу кости уха. python ears_restore.py -- src0.blend cur.blend dst.blend"""
import bpy, sys, numpy as np
from scipy.spatial import cKDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]
def co(f): bpy.ops.wm.open_mainfile(filepath=S + f); return np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices])
A = co(a[0]); bpy.ops.wm.open_mainfile(filepath=S + a[1]); me = bpy.data.objects["cm_reom"].data; B = np.array([v.co[:] for v in me.vertices])
ew = np.zeros(len(A))
for nm, (i, w) in RL.weights().items():
    if nm.startswith("DEF-ear"): ew[i] += w
ew = np.clip(ew, 0, 1); ear = ew > 0.05; ring = (~ear) & (cKDTree(A[ear]).query(A, k=1)[0] < 0.02)
new = B.copy()
for side in (1, -1):
    e = ear & (np.sign(A[:, 0]) == side); r = ring & (np.sign(A[:, 0]) == side); t = (B[r] - A[r]).mean(0)
    w = np.clip(ew[e] * 1.5, 0, 1)[:, None]; new[e] = B[e] * (1 - w) + (A[e] + t) * w
    print("ухо %s: вершин %d, сдвиг вместе с головой %s мм, правка формы до %.1f мм" % ("левое" if side > 0 else "правое", e.sum(), np.round(t * 1e3, 1), np.linalg.norm(new[e] - B[e], axis=1).max() * 1e3))
for v, c in zip(me.vertices, new): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[2])
