"""Ухо по кадру в повороте: контур уха модели (проекция в камеру кадра) совмещается с контуром уха на кадре
(маска кожи за краем лица): масштаб по ширине и высоте и сдвиг в плоскости кадра. Меняются только вершины раковины.
python ear_fit3.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices])
Qc = np.load(S + "reom/Qc.npy"); qi = np.load(S + "reom/Qidx.npy"); P = np.load(S + "reom/P478.npy")
L3 = json.load(open(S + "ref/landmarks.json"))["face3.png"]; lm3 = np.array(L3["lm"])[:, :2] * [L3["w"] * 4, L3["h"] * 4]
pp3 = lm3[qi]; left = P[qi, 0] < P[1, 0]; wl = np.abs(pp3[left, 0] - lm3[1, 0]).mean(); wr = np.abs(pp3[~left, 0] - lm3[1, 0]).mean(); near = left if wl > wr else ~left; side = -1 if wl > wr else 1
A3, *_ = np.linalg.lstsq(np.c_[Qc[near], np.ones(near.sum())], pp3[near], rcond=None)
RES3 = pp3[near] - np.c_[Qc[near], np.ones(near.sum())] @ A3; Qn = Qc[near]
def pr(X, sig=0.012):                                       # та же проекция, что и у текстуры: аффинная + гладкая поправка по точкам лица
    X = np.asarray(X); out = np.c_[X, np.ones(len(X))] @ A3; d2 = ((X[:, None, :] - Qn[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * sig * sig)); return out + (Wt @ RES3) / (Wt.sum(1, keepdims=True) + 0.05)
GV = np.load(S + "nw/views_G.npy"); tb = lambda v: np.array([v[0], -v[2], v[1]]); X3, Y3 = tb(GV[3][0]), tb(GV[3][1]); mpp = 1.0 / np.linalg.norm(A3[:3, 0])      # метров на пиксель (×4)
# ухо на кадре: кожа снаружи от края лица (точки овала лица на ближней стороне)
sk = np.load(S + "ref/seg3_skin.npy"); lab, n = ndi.label(sk); nose = lm3[1].astype(int); sk = lab == lab[nose[1], nose[0]]
edge_ids = [127, 234, 93, 132] if side < 0 else [356, 454, 323, 361]; E = lm3[edge_ids]; img_side = -1 if E[:, 0].mean() < lm3[1, 0] else 1      # ухо на кадре слева или справа от лица
H, W = sk.shape; yy, xx = np.mgrid[0:H, 0:W]; xe = np.interp(yy[:, 0], E[:, 1], E[:, 0])
ear = sk & ((xx - xe[:, None]) * img_side > 2) & (yy > E[:, 1].min() - 0.5 * (E[:, 1].max() - E[:, 1].min())) & (yy < E[:, 1].max() + 0.3 * (E[:, 1].max() - E[:, 1].min()))
lab2, n2 = ndi.label(ear); ear = lab2 == (1 + np.argmax(ndi.sum(ear, lab2, range(1, n2 + 1)))); ys, xs = np.nonzero(ear)
bx = np.array([xs.min(), xs.max(), ys.min(), ys.max()], float)
# ухо модели
Wt = RL.weights(); sd = "R" if side < 0 else "L"; w = np.zeros(len(co))
for nm, (idx, ww) in Wt.items():
    if nm.startswith("DEF-ear.%s" % sd): w[idx] += ww
core = w > 0.5; uv = pr(co[core]); bm = np.array([uv[:, 0].min(), uv[:, 0].max(), uv[:, 1].min(), uv[:, 1].max()])
print("ухо на кадре: %.1f × %.1f мм (ширина × высота в проекции); ухо модели: %.1f × %.1f мм" % ((bx[1] - bx[0]) * mpp * 1e3, (bx[3] - bx[2]) * mpp * 1e3, (bm[1] - bm[0]) * mpp * 1e3, (bm[3] - bm[2]) * mpp * 1e3))
sx = (bx[1] - bx[0]) / (bm[1] - bm[0]); sy = (bx[3] - bx[2]) / (bm[3] - bm[2]); sx = float(np.clip(sx, 0.7, 1.5)); sy = float(np.clip(sy, 0.8, 1.3))
inner_m = bm[1] if img_side < 0 else bm[0]; inner_p = bx[1] if img_side < 0 else bx[0]            # край уха у лица
allv = np.nonzero(w > 0.02)[0]; uva = pr(co[allv]); du = (inner_p + (uva[:, 0] - inner_m) * sx) - uva[:, 0]; dv = (bx[2] + (uva[:, 1] - bm[2]) * sy) - uva[:, 1]
k = np.clip((w[allv] - 0.02) / 0.45, 0, 1); k = k * k * (3 - 2 * k)
co[allv] += (np.outer(du, X3) - np.outer(dv, Y3)) * mpp * k[:, None]
uv = pr(co[core]); bm2 = np.array([uv[:, 0].min(), uv[:, 0].max(), uv[:, 1].min(), uv[:, 1].max()])
print("после подгонки: ухо модели %.1f × %.1f мм; сдвиг краёв от кадра: слева %.1f, справа %.1f, сверху %.1f, снизу %.1f мм" % ((bm2[1] - bm2[0]) * mpp * 1e3, (bm2[3] - bm2[2]) * mpp * 1e3, *((bm2 - bx) * mpp * 1e3)))
# второе ухо — зеркально (на кадрах его не видно)
other = "L" if sd == "R" else "R"; w2 = np.zeros(len(co))
for nm, (idx, ww) in Wt.items():
    if nm.startswith("DEF-ear.%s" % other): w2[idx] += ww
from mathutils.kdtree import KDTree
kd = KDTree(len(allv))
for j, i in enumerate(allv): kd.insert(co[i] * [-1, 1, 1], j)
kd.balance(); co_ref = np.array([v.co[:] for v in me.vertices])
for i in np.nonzero(w2 > 0.02)[0]:
    _, j, d_ = kd.find(co_ref[i]); 
    if d_ < 0.02:
        src = allv[j]; delta = (co[src] - co_ref[src]) * [-1, 1, 1]; kk = np.clip((w2[i] - 0.02) / 0.45, 0, 1); co[i] = co_ref[i] + delta * kk * kk * (3 - 2 * kk)
for v, c in zip(me.vertices, co): v.co = c
bpy.ops.wm.save_as_mainfile(filepath=a[1])
