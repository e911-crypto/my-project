"""Перепривязка точек контура век к краю века MakeHuman: в кадре анфас (орто, как при привязке) сетка лучей вокруг глаза; край века —
граница «кожа впереди / глазное яблоко впереди»; точка века → ближайшая точка этой границы со стороны кожи. Радужка и 415 — без привязки."""
import bpy, sys, numpy as np
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/work"); import mh_lib as MH
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
V0, F = MH.load_base(); N = len(V0); base = V0.copy()
for nm, w in (("universal-female-young-averagemuscle-averageweight", 1.0), ("asian-female-young", 0.5), ("caucasian-female-young", 0.5)):
    base += w * MH.load_target(MH.D + "targets/macrodetails/%s.target.gz" % nm, N)
W = MH.to_world(base); TR = MH.tris(F, ("body",)); TE = MH.tris(F, ("helper-l-eye", "helper-r-eye"))
B = dict(np.load(S + "reom/mh_lm_bind.npz")); L = B["L"]; tri = B["tri"].copy(); bc = B["bc"].copy()
eyeZ = W[np.unique(np.concatenate([np.array(f) for f in F["joint-l-eye"]]))].mean(0); res = 1024; osz = 0.30
bvB = BVHTree.FromPolygons(W.tolist(), TR.tolist()); bvE = BVHTree.FromPolygons(W.tolist(), TE.tolist())
to3 = lambda u, v: ((u / res - 0.5) * osz, (0.5 - v / res) * osz + (eyeZ[2] - 0.03))
EYE = {"L": [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466], "R": [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]}
for side, ids in EYE.items():
    c = L[ids].mean(0); G = 0.25                                                                               # шаг сетки в пикселях рендера
    us = np.arange(c[0] - 70, c[0] + 70, G); vs = np.arange(c[1] - 45, c[1] + 45, G); lab = np.zeros((len(vs), len(us)), np.int8); hit = {}
    for iy, v in enumerate(vs):
        for ix, u in enumerate(us):
            x, z = to3(u, v); o = Vector((x, -1.0, z)); d = Vector((0, 1, 0)); hb = bvB.ray_cast(o, d); he = bvE.ray_cast(o, d)
            db = hb[3] if hb[0] is not None else 9; dE = he[3] if he[0] is not None else 9
            if db < dE - 1e-5: lab[iy, ix] = 1; hit[(iy, ix)] = hb
            elif dE < 9: lab[iy, ix] = 2
    eye = ndi.binary_fill_holes(lab == 2); lb, n = ndi.label(eye); sz = ndi.sum(eye, lb, range(1, n + 1)); eye = lb == 1 + np.argmax(sz)
    rim = (lab == 1) & ndi.binary_dilation(eye) & ~eye; ry, rx = np.where(rim); print("глаз %s: открытая часть %d точек сетки, край века %d" % (side, eye.sum(), len(ry)))
    for i in ids:
        iu, iv = (L[i][0] - us[0]) / G, (L[i][1] - vs[0]) / G; k = np.argmin((rx - iu) ** 2 + (ry - iv) ** 2); hb = hit[(ry[k], rx[k])]
        t_ = TR[hb[2]]; A = W[t_]; p = np.array(hb[0]); v0_, v1_, v2_ = A[1] - A[0], A[2] - A[0], p - A[0]
        d00, d01, d11 = v0_ @ v0_, v0_ @ v1_, v1_ @ v1_; d20, d21 = v2_ @ v0_, v2_ @ v1_; den = d00 * d11 - d01 * d01; b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den
        old = (W[TR[tri[i]]] * bc[i][:, None]).sum(0) if tri[i] >= 0 else np.full(3, np.nan); tri[i] = hb[2]; bc[i] = [1 - b1 - b2, b1, b2]
        print("  %d: сдвиг в кадре %.2f px, глубина %.1f → %.1f мм" % (i, np.hypot(rx[k] - iu, ry[k] - iv) * G, old[1] * 1e3, p[1] * 1e3))
for i in list(range(468, 478)) + [415]: tri[i] = -1
B["tri"] = tri; B["bc"] = bc; np.savez(S + "reom/mh_lm_bind2.npz", **B); print("сохранено reom/mh_lm_bind2.npz")
