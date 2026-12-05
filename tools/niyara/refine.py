"""Уточнение контура лица, челюсти и подбородка «по кадру»: модель снята из ракурсов трёх анфасов, расхождение разметки
кадра модели и изображения (после совмещения по внутренним чертам) переводится в миллиметры и гасится гладким полем.
Внутренние черты (глаза, нос, губы) закреплены. python refine.py -- src.blend verdir dst.blend [усиление]"""
import bpy, json, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; gain = float(a[3]) if len(a) > 3 else 0.7
ov = json.load(open(S + "landmarks.json"))["_oval"]; oval = sorted({i for e in ov for i in e})
SET = sorted(set(oval) | {148, 176, 149, 150, 136, 172, 377, 400, 378, 379, 365, 397, 175, 199, 200, 152, 171, 396, 208, 428, 32, 262, 140, 369, 170, 395, 211, 431, 135, 364, 138, 367, 169, 394, 210, 430, 192, 416, 213, 433, 214, 434, 215, 435, 177, 401, 147, 376, 137, 366, 227, 447, 116, 345, 34, 264, 143, 372})
inner = np.ones(468, bool); inner[SET] = False
D = json.load(open(S + "ref/landmarks.json")); mm = 0.40 / 1024
def simil(X, Y, w):
    xm, ym = (X * w[:, None]).sum(0) / w.sum(), (Y * w[:, None]).sum(0) / w.sum(); Xc, Yc = X - xm, Y - ym
    a_ = ((Xc * Yc).sum(1) * w).sum(); b = ((Xc[:, 0] * Yc[:, 1] - Xc[:, 1] * Yc[:, 0]) * w).sum(); n = ((Xc ** 2).sum(1) * w).sum()
    return Xc @ (np.array([[a_, -b], [b, a_]]) / n).T + ym
acc = np.zeros((468, 3)); cnt = 0
for i, k in enumerate(("face0.png", "face1.png", "face2.png")):
    r = D[k]; ph = np.array(r["lm"])[:468, :2] * [r["w"], r["h"]]; q = json.load(open(os.path.join(a[1], "v%d.json" % i)))["front.png"]; mo = np.array(q["lm"])[:468, :2] * [q["w"], q["h"]]
    A = simil(ph, mo, inner.astype(float)); res = (A - mo) * mm; cam = np.load(os.path.join(a[1], "v%d_cam.npy" % i)); X, Y = cam[1], cam[2]
    acc += res[:, 0:1] * X[None] - res[:, 1:2] * Y[None]; cnt += 1
Dv = acc / cnt; Dv[inner] = 0.0
print("контур/челюсть: расхождение до правки — среднее %.2f мм, макс %.2f мм" % (np.linalg.norm(Dv[SET], axis=1).mean() * 1e3, np.linalg.norm(Dv[SET], axis=1).max() * 1e3))
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices])
mat = np.zeros(len(co), int) - 1
for p in me.polygons:
    for vi in p.vertices: mat[vi] = p.material_index
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy"); Dq = Dv[qi] * gain
def field(X, sig=0.016, reg=0.3):
    out = np.zeros_like(X)
    for a_ in range(0, len(X), 4000):
        d2 = ((X[a_:a_ + 4000, None, :] - Qc[None]) ** 2).sum(-1); W = np.exp(-d2 / (2 * sig * sig)); out[a_:a_ + 4000] = (W @ Dq) / (W.sum(1, keepdims=True) + reg)
    return out
hv = np.nonzero((co[:, 2] > 1.45) & (mat > 2))[0]; mv = field(co[hv]); co[hv] += mv; Qn = Qc + field(Qc)
print("сдвинуто вершин: среднее %.2f мм, макс %.2f мм" % (np.linalg.norm(mv, axis=1).mean() * 1e3, np.linalg.norm(mv, axis=1).max() * 1e3))
for v, c in zip(me.vertices, co): v.co = c
np.save(S + "reom/Qc.npy", Qn)
bpy.ops.wm.save_as_mainfile(filepath=a[2])
