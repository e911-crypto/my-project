"""Сглаживание бугров на лбу, висках, щеках и своде (Taubin, без усадки); глаза, веки, нос, губы, уши, брови — не трогаются.
python smooth_face.py -- in.blend out.blend   (env IT — проходы, PROT — сила защиты черт)"""
import bpy, sys, os, numpy as np
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); me = bpy.data.objects["cm_reom"].data; c = np.array([v.co[:] for v in me.vertices]); n = len(c)
pw = np.zeros(n); hw = np.zeros(n)
for nm, (i, w) in RL.weights().items():
    if any(nm.startswith(p) for p in ("DEF-lid", "DEF-eye", "DEF-nose", "DEF-lip", "DEF-ear", "DEF-teeth", "DEF-tongue", "DEF-brow")): pw[i] += w
    if any(nm.startswith(p) for p in ("DEF-forehead", "DEF-temple", "DEF-cheek", "DEF-jaw", "DEF-chin", "DEF-spine.006", "DEF-brow", "DEF-lid", "DEF-eye", "DEF-nose", "DEF-lip", "DEF-ear")): hw[i] += w
ed = np.array([e.vertices[:] for e in me.edges]); A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (n, n)).tocsr(); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
sw = np.clip(hw, 0, 1) * np.clip(1 - E("PROT", 2.5) * pw, 0, 1)
for _ in range(4): sw = 0.5 * sw + 0.5 * (A @ sw) / dg
sw = np.minimum(sw, np.clip(1 - E("PROT", 2.5) * pw, 0, 1)) * E("SW", 1.0)
L = lambda p: (A @ p) / dg[:, None] - p; p = c.copy()
for _ in range(int(E("IT", 30))):
    p = p + 0.5 * sw[:, None] * L(p); p = p - 0.53 * sw[:, None] * L(p)
d = np.linalg.norm(p - c, axis=1); print("сглажено вершин %d, правка сред %.2f мм, макс %.2f мм" % ((sw > 0.05).sum(), d[sw > 0.05].mean() * 1e3, d.max() * 1e3))
for i, v in enumerate(me.vertices): v.co = p[i]
me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
