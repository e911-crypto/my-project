"""Симметрия ушей и задней части головы (лицо не трогается): вершина -> среднее с зеркальной парой, вес плавный.
python sym_head.py -- in.blend out.blend   (env Y0, Y1 — по базовой сетке: от щёк к затылку)"""
import bpy, sys, os, numpy as np
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
pair = np.load(S + "reom/mirror_pair.npy")
bpy.ops.wm.open_mainfile(filepath="/home/user/ext/CharMorph-db/characters/reom/char.blend")
b = np.array([v.co[:] for v in [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) == 8434][0].data.vertices])
bpy.ops.wm.open_mainfile(filepath=S + a[0]); me = bpy.data.objects["cm_reom"].data
c = np.array([v.co[:] for v in me.vertices]); n = len(c)
sm = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
ew = np.zeros(n)
for nm, (i, w) in RL.weights().items():
    if nm.startswith("DEF-ear"): ew[i] += w
w = np.maximum(sm(b[:, 1], E("Y0", 0.0), E("Y1", 0.04)), np.clip(ew * 3, 0, 1)) * sm(b[:, 2], 1.40, 1.46)
ed = np.array([e.vertices[:] for e in me.edges]); A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (n, n)).tocsr(); dg = np.asarray(A.sum(1)).ravel()
for _ in range(int(E("SMI", 15))): w = 0.5 * w + 0.5 * (A @ w) / np.maximum(dg, 1)
w = np.maximum(w, w[pair])
m = c[pair].copy(); m[:, 0] *= -1; avg = (c + m) / 2; avg[np.abs(b[:, 0]) < 1e-4, 0] = c[np.abs(b[:, 0]) < 1e-4, 0] * 0
new = c + w[:, None] * (avg - c)
d0 = np.linalg.norm(c - m, axis=1); m2 = new[pair].copy(); m2[:, 0] *= -1; d1 = np.linalg.norm(new - m2, axis=1); hz = b[:, 2] > 1.45
print("асимметрия головы (зона): было макс %.1f мм, сред %.1f; стало макс %.1f, сред %.1f; сдвиг макс %.1f мм" % (d0[hz & (w > .5)].max() * 1e3, d0[hz & (w > .5)].mean() * 1e3, d1[hz & (w > .5)].max() * 1e3, d1[hz & (w > .5)].mean() * 1e3, np.linalg.norm(new - c, axis=1).max() * 1e3))
for i, v in enumerate(me.vertices): v.co = new[i]
me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
