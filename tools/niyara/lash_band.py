"""Тёмность полосы ресниц: фото против модели (кадр eye_view): средняя яркость и доля тёмных пикселей в полосах снаружи контура
(верх: 0..BU px, низ: 1..BL px фото), по третям века. python lash_band.py ev.png"""
import sys, json, numpy as np
from PIL import Image
from matplotlib.path import Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; CJ = json.load(open(S + "reom/eye_contour.json"))
allp = np.concatenate([np.array(v["up"] + v["lo"]) for v in CJ.values()]); x0, y0 = allp.min(0) - 14; x1, y1 = allp.max(0) + 14
im = np.asarray(Image.open(S + sys.argv[1]).convert("L")).astype(np.float32) / 255; W = im.shape[1]; H = (im.shape[0] - 8) // 2; k = W / (x1 - x0)
halves = {"фото": im[:H], "модель": im[H + 8:H + 8 + H]}
yy, xx = np.mgrid[0:H, 0:W]; P = np.c_[xx.ravel() / k + x0, yy.ravel() / k + y0]
for key, v in CJ.items():
    U = np.array(v["up"]); L = np.array(v["lo"]); poly = np.r_[U, L[::-1]]; cen = poly.mean(0)
    def grow(d): return Path(cen + (poly - cen) * (1 + d / np.linalg.norm(poly - cen, axis=1, keepdims=True))).contains_points(P).reshape(H, W)
    g0 = grow(0); g6 = grow(8); g1 = grow(1)
    yc = np.interp(P[:, 0], U[:, 0], U[:, 1]).reshape(H, W); upper = (P[:, 1].reshape(H, W) < yc)
    xs = P[:, 0].reshape(H, W); thirds = np.linspace(U[0, 0], U[-1, 0], 4)
    for nm, band in (("верх 0-8px", g6 & ~g0 & upper), ("низ 1-8px", g6 & ~g1 & ~upper)):
        row = []
        for t in range(3):
            m = band & (xs >= thirds[t]) & (xs < thirds[t + 1])
            row.append(" / ".join("%.3f" % halves[h][m].mean() for h in ("фото", "модель")))
        print("глаз %s, %s — яркость фото/модель по третям (слева направо): %s" % ("её правый" if key == "-1" else "её левый", nm, " | ".join(row)))
