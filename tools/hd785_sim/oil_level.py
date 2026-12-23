"""Объём масла в поддоне по уровню: сечения внутренней полости настоящей детали pan (выгрузка для ролика) → литры. oil_level.py <data> <oil.json>
Полость в сечении — промежутки между внутренними стенками по лучам вдоль Y (чётное число пересечений слева). Уровень для 134 л — мануал, стр. 77."""
import json
import sys

import numpy as np
from shapely.geometry import Polygon
from skimage.measure import find_contours

d, out = sys.argv[1:3]; J = json.load(open(d + "/model.json")); P = np.memmap(d + "/model.bin", np.float32, "r").reshape(-1, 3)
q = [k for k in J if k["lab"] == "pan"]; T = np.concatenate([P[k["off"]:k["off"] + k["n"]] for k in q]).reshape(-1, 3, 3).astype(float); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
H, DZ = 0.0025, 0.005; xs = np.arange(lo[0] - H, hi[0] + 2 * H, H) + 1.37e-5; ys = np.arange(lo[1] - H, hi[1] + 2 * H, H); L, V, z = [], 0.0, lo[2] + .0025137
while z < hi[2] - .002:
    s = T[:, :, 2] - z; s[s == 0] = 1e-9; m = (s.min(1) < 0) & (s.max(1) > 0); A = []
    for t, h in zip(T[m], s[m]):
        p = [t[a][:2] + (t[b][:2] - t[a][:2]) * h[a] / (h[a] - h[b]) for a, b in ((0, 1), (1, 2), (2, 0)) if h[a] * h[b] < 0]; A.append(p[:2])
    A = np.array(A); G = np.zeros((len(xs), len(ys)), bool)
    if len(A):
        a, b = A[:, 0], A[:, 1]
        for i, x in enumerate(xs):
            k = (a[:, 0] - x) * (b[:, 0] - x) < 0; w = np.sort(a[k, 1] + (b[k, 1] - a[k, 1]) * (x - a[k, 0]) / (b[k, 0] - a[k, 0]))
            for j in range(1, len(w) - 1, 2): G[i] |= (ys > w[j]) & (ys < w[j + 1])
    S_ = G.sum() * H * H; V += S_ * DZ * 1e3; C = [Polygon(c).simplify(.6) for c in find_contours(np.pad(G, 1).astype(float), .5) if len(c) > 12]; C = [c for c in C if c.area * H * H > 2e-4]
    L.append(dict(z=round(z, 4), V=round(V, 2), A=round(S_, 4), poly=[[[round(xs[0] + (u - 1) * H, 4), round(ys[0] + (v - 1) * H, 4)] for u, v in list(c.exterior.coords)[:-1]] for c in C])); z += DZ
for l in L[::9]: print("z %.0f мм: полость %.3f м², объём %.1f л, контуров %d" % (l["z"] * 1e3, l["A"], l["V"], len(l["poly"])))
lv = next((l["z"] for l in L if l["V"] >= 134), None); print("уровень для 134 л: z", lv, "; верх поддона", hi[2].round(4), "; полный объём %.1f л" % L[-1]["V"]); json.dump(dict(dz=DZ, layers=L, z134=lv), open(out, "w"))
