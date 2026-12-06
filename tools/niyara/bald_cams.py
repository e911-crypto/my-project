"""Камеры кадров без волос по опорным точкам лица (ортографические): ref3/cams.json"""
import json, numpy as np
from scipy.optimize import least_squares
S = "/tmp/claude-0/s/704453742176/scratchpad/"; LM = json.load(open(S + "ref3/landmarks.json")); Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy"))
OVAL = {10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109}
use = np.array([k not in OVAL for k in qi])
def axes(yaw, pit, rol):
    cy, sy = np.cos(yaw), np.sin(yaw); cp, sp = np.cos(pit), np.sin(pit); cr, sr = np.cos(rol), np.sin(rol)
    Z = np.array([sy * cp, -cy * cp, sp]); X0 = np.array([cy, sy, 0.0]); Y0 = np.cross(Z, X0); return X0 * cr + Y0 * sr, -X0 * sr + Y0 * cr, Z
def proj(P, c): X, Y, Z = axes(c[0], c[1], c[2]); return np.c_[P @ X * c[3] + c[4], -(P @ Y) * c[3] + c[5]]
out = {}
for n in ("b4panelA_0", "bprofR", "bprofL", "b34L", "b4panelA_3", "bbelow1", "bbelow2"):
    D = LM[n + ".png"]; W_, H_ = D["w"], D["h"]; lm = np.array(D["lm"])[:, :2] * [W_, H_]; pp = lm[qi]; best = None
    for y0 in np.radians(np.arange(-80, 81, 20)):
        for p0 in np.radians((-30, 0, 30)):
            r = least_squares(lambda c: (proj(Qc[use], c) - pp[use]).ravel(), [y0, p0, 0.0, W_ * 4.0, lm[1, 0], lm[1, 1]], loss="soft_l1", f_scale=3.0)
            if best is None or r.cost < best.cost: best = r
    c = best.x; X, Y, Z = axes(c[0], c[1], c[2]); res = np.linalg.norm(proj(Qc[use], c) - pp[use], axis=1) * 1e3 / abs(c[3])
    out[n] = {"X": X.tolist(), "Y": Y.tolist(), "Z": Z.tolist(), "s": float(c[3]), "tx": float(c[4]), "ty": float(c[5]), "w": W_, "h": H_}
    print("%s: камера смотрит с направления (%.2f, %.2f, %.2f), %.2f мм/пикс, остаток %.2f мм" % (n, *Z, 1e3 / abs(c[3]), res.mean()))
json.dump(out, open(S + "ref3/cams.json", "w"))
