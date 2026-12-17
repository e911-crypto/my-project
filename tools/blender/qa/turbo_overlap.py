"""Турбокомпрессор (hd785_turbo.PARTS): пересечения тел попарно на общей сетке (объём общих вокселей, мм³) и зазоры < 0.
Запуск: PYTHONPATH=<numpy> python3 turbo_overlap.py [шаг, мм = 0.6]. Посадки (болт в резьбе и т. п.) перечислены в FITS."""
import os, sys, itertools
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hd785_turbo as TB
h = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6
FITS = {("housing_turbine", "bolts"), ("housing_blower", "screws"),
        ("pin_dowel", "bearing_thrust"), ("pin_dowel", "housing_center")}   # резьба М10 в корпусе турбины, винты таблички в приливе
parts = TB.PARTS
bad = 0
for (a, b) in itertools.combinations(range(len(parts)), 2):
    A, Bq = parts[a], parts[b]
    ba, bb = A[4], Bq[4]
    lo = [max(ba[i], bb[i]) for i in (0, 2, 4)]; hi = [min(ba[i], bb[i]) for i in (1, 3, 5)]
    if any(l >= u for l, u in zip(lo, hi)): continue
    ps, qs, ts = (np.arange(l, u + h, h, dtype=np.float32) for l, u in zip(lo, hi))
    Q, T = np.meshgrid(qs, ts, indexing="ij"); n = 0; dmin = 0.0; where = None
    for i in range(0, len(ps), 24):
        P = ps[i:i + 24][:, None, None]
        va, vb = A[2](P, Q[None], T[None]), Bq[2](P, Q[None], T[None])
        m = (va < -0.15) & (vb < -0.15)                       # глубже 0,15 мм в обе детали
        if m.any():
            n += int(m.sum()); d = np.maximum(va, vb)[m].min()
            if d < dmin:
                dmin = float(d); k = np.argwhere(m & (np.maximum(va, vb) == d))[0]; where = (float(ps[i + k[0]]), float(qs[k[1]]), float(ts[k[2]]))
    if n:
        fit = (A[0], Bq[0]) in FITS or (Bq[0], A[0]) in FITS
        bad += 0 if fit else 1
        print("%-16s × %-16s %8.0f мм³, глубина %.1f мм у p %.0f q %.0f t %.0f %s" % (A[0], Bq[0], n * h ** 3, -dmin, *where, "(посадка)" if fit else "✗"))
print("ИТОГО пересечений (кроме посадок):", bad)
