import sys, json, numpy as np
sys.path.insert(0, '/home/user/my-project/tools/blender')
import heads2 as H
H.lip_depth_fix = lambda P, **k: P                          # исходная геометрия MediaPipe (без поправки)
d = json.load(open(sys.argv[1]))
def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def fix(P, dmax, wc_k, up, lo):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    xc = (X[61] + X[291]) / 2; zc = (Z[13] + Z[14]) / 2; hw = abs(X[291] - X[61]) / 2
    dz = Z - zc; ax = np.abs(X - xc)
    wz = np.where(dz > 0.007, 1 - ss(0.007, 0.007 + up, dz), np.where(dz < -0.010, 1 - ss(0.0, 1.0, (-0.010 - dz) / lo), 1.0))
    wx = 1 - ss(0.3 * hw, 1.7 * hw, ax) * 1.0
    wx = np.where(ax <= hw, 1 - (1 - wc_k) * ss(0.3 * hw, hw, ax), wc_k * (1 - ss(hw, 1.7 * hw, ax)))
    w = wz * wx
    prot = (Y[61] + Y[291]) / 2 - Y[0]
    dd = min(dmax, max(0.0, (prot - 0.0135) / max(0.2, 1 - wc_k)))
    Q = P.copy(); Q[:, 1] += dd * w
    return Q, dd
def metrics(P):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]; c = (Y[61] + Y[291]) / 2
    lo = min((14, 15, 16, 17), key=lambda i: Y[i])
    sul = max((18, 200, 199), key=lambda i: Y[i])
    return dict(up=(c - Y[0]) * 1000, low=(c - Y[lo]) * 1000, up_minus_low=(Y[lo] - Y[0]) * 1000, groove=(Y[sul] - Y[lo]) * 1000,
                chin=(Y[152] - Y[lo]) * 1000, chin_vs_sulcus=(Y[sul] - Y[152]) * 1000)
for pid in ('head_b', 'head_a'):
    F = H.Face(pid, d[pid], d['_tess'], d['_oval']); P0 = F.P
    print(pid, 'исходно:', {k: round(v, 1) for k, v in metrics(P0).items()})
    for dmax, wc, up, lo in [(9.5e-3, 0.4, 0.010, 0.026), (9.5e-3, 0.3, 0.010, 0.030), (8e-3, 0.35, 0.009, 0.028)]:
        Q, dd = fix(P0, dmax, wc, up, lo)
        print('   сдвиг %.1f мм, уголки %.0f%%:' % (dd * 1000, wc * 100), {k: round(v, 1) for k, v in metrics(Q).items()})
