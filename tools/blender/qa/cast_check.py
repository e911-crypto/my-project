"""Проверка литого тела концевой секции (hd785_exhaust_cast) по сетке SDF, без Blender:
род поверхности (Эйлер по сетке marching cubes), число тел, герметичность полости (заглушки на окна и торец ниппеля),
минимальная стенка (сумма расстояний до полости и до наружного воздуха), масса.
Запуск: PYTHONPATH=<scikit-image> python3 cast_check.py   — ожидается: род 10, тел 1, SEALED, стенка ≥ 5 мм."""
import os, sys
import numpy as np
from scipy import ndimage as nd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hd785_exhaust_cast as C

vt, fc = C.mesh()
E = set()
for a, b in ((0, 1), (1, 2), (2, 0)):
    E |= set(map(tuple, np.sort(fc[:, [a, b]], 1)))
chi = len(vt) - len(E) + len(fc)
us, ys, ds = C.grid()
V = C.sample()[0]; I = C.sample(C.inner)[0]
sol = V < 0
lab, ncomp = nd.label(sol)
U, Yy, D = np.meshgrid(us, ys, ds, indexing="ij")
cap = (np.abs(D - C.T_G) < 1.0) & (np.abs(Yy) < C.FV) & ((np.abs(U) < C.FU) | (np.abs(U - C.PITCH) < C.FU))
cap |= (np.abs(U - C.NOSE) < 1.0) & (np.hypot(Yy, D - C.DC) < C.R_SPG + 1)
la, _ = nd.label(~sol & ~cap)
seed = la[np.argmin(np.abs(us - 100)), np.argmin(np.abs(ys)), np.argmin(np.abs(ds - C.DC))]
border = set(np.unique(np.concatenate([la[0].ravel(), la[-1].ravel(), la[:, 0].ravel(), la[:, -1].ravel(), la[:, :, 0].ravel(), la[:, :, -1].ravel()])))
cav = (I <= 0) & ~sol
th = (nd.distance_transform_edt(~cav) + nd.distance_transform_edt(~(~sol & ~cav))) * C.H
m = sol & (nd.distance_transform_edt(~cav) * C.H <= C.H * 1.01) & (U > C.NOSE + 4) & (D > C.T_G + 4)
print("род %d (ожидается 10: 8 отверстий болтов + 3 выхода полости − 1)" % ((2 - chi) // 2))
print("тел %d" % ncomp)
print("полость", "LEAK" if seed in border else "SEALED")
print("стенка: мин %.2f, 1%% %.2f, медиана %.2f мм" % (th[m].min(), np.percentile(th[m], 1), np.median(th[m])))
print("масса %.2f кг (чугун 7200 кг/м³)" % (sol.sum() * C.H ** 3 * 1e-9 * 7200))
