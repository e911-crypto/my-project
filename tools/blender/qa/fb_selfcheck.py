"""Зазоры трубок топливных блоков (hd785_fuelblock) до деталей своего узла: корпус блока со штуцерами (env_m), хомуты и кронштейны
(clamp_prims), концы чужих трубок. Монтажный лист их не считает (всё узла — «своё»). Запуск: python3 fb_selfcheck.py <side ±1>.
Ложементы хомутов дают −r (посадка), уши в своих портах — отрицательные значения у конца трубки."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ["NORENDER"] = "1"
import bpy  # noqa
import numpy as np
from mathutils import Vector
import hd785_fuelblock as F
import hd785_turbo_oil as HTO
s = int(sys.argv[-1])
specs = F.tube_specs(s); cyl_all = F._tube_cyls(s); prims = F.clamp_prims(s)
ends = {}
for k, pn, r, ri, pts, ea, eb in specs:
    ends[k] = [ea, eb]
def cyl_of(end):
    kind, c, ax = end
    return (c, ax, F.EYE_RO, -(F.EYE_T / 2 + 1.5), F.EYE_T / 2 + 1.5 + 10.0) if kind == "eye" else (c, ax, 14.0 if (s < 0) else 11.0, -12.0 if s > 0 else -10.0, 8.0 if s > 0 else 10.0)
for k, pn, r, ri, pts, ea, eb in specs:
    R = np.array([np.array(v) * 1000.0 for v in HTO._round([Vector(p) / 1000.0 for p in pts], 0.020, 6)])
    P = np.concatenate([np.linspace(a, b, 12, endpoint=False) for a, b in zip(R[:-1], R[1:])] + [R[-1:]])
    P = P[6:-6]                                                   # без самых концов (вход в своё ухо / гайку)
    res = {}
    res["корпус блока"] = F.env_m(P, s) - r
    for tag, pn2, kind, prm in prims:
        d = (F._box(P, prm[0], prm[1], 1.0) if kind == "box" else F._cyl(P, *prm)) - r
        res[tag] = np.minimum(res.get(tag, 1e9), d)
    for k2, en in ends.items():
        if k2 == k: continue
        for e in en:
            d = F._cyl(P, *cyl_of(e)) - r
            res["конец " + k2] = np.minimum(res.get("конец " + k2, 1e9), d)
    out = sorted(((float(v.min()), n, tuple(np.round(P[int(v.argmin())]).astype(int))) for n, v in res.items()))[:5]
    print("трубка", k, [(round(a, 1), n, p) for a, n, p in out])
