"""Масляный насос 6219-51-1000, корпус 1: герметичность полости и род (число сквозных отверстий) по полю расстояний.

Запуск (bpy, scipy, skimage): python3 oilpump_leak_genus.py [шаг_мм=1.0]
- герметичность: воксели тела case_field; штатные отверстия закрыты заглушками (крышка 8 — по контуру cover2d до w 14,5,
  фланец всасывания до w W_PORT+1 по R_PORT+3, втулка 2 спереди); полость должна быть отдельной компонентой воздуха,
  пути к краю сетки нет (26-связность, skimage MCP);
- MINWALL — наименьшее расстояние от воздуха полости до наружного воздуха, мм;
- род тела = 1 − χ (skimage euler_number), ожидаемо 8 (docs/measure/oil_pump_6219-51-1000.md, «Проверки корпуса 1»);
- SWEEP — χ сечения u ≤ U: скачок на −1 показывает, где замыкается каждое сквозное отверстие (поиск лишних).
"""
import os
import sys

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy  # noqa: E402,F401
import hd785_oilpump as OP  # noqa: E402
from skimage.graph import MCP_Geometric  # noqa: E402
from skimage.measure import euler_number  # noqa: E402

st = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
u = np.arange(-125, 245, st); v = np.arange(-90, 160, st); w = np.arange(-5, 95, st)
U, V, W = np.meshgrid(u, v, w, indexing="ij")
P = np.c_[U.ravel(), V.ravel(), W.ravel()] / 1000
F = OP.case_field(P).reshape(U.shape)
sol = F < 0
air = ~sol
C2 = OP.cover2d(P).reshape(U.shape)
cp = lambda c: np.hypot(U - c[0], V - c[1])  # noqa: E731
air &= ~((W < OP.W_CH0 + 0.5) & (W > -1) & (C2 < 0.001))
air &= ~((W < OP.W_PORT + 1.0) & (cp(OP.PORT) < OP.R_PORT + 3))
air &= ~((W > OP.W_FRONT - 2) & (cp(OP.GC[0]) < OP.R_BU + 1))
lab, n = nd.label(air)
out = lab[0, 0, 0]
seed = (np.searchsorted(u, OP.GC[1][0]), np.searchsorted(v, OP.GC[1][1]), np.searchsorted(w, 40))
cost = np.where(air, 1.0, np.inf)
cum, _ = MCP_Geometric(cost).find_costs([seed])
B = np.zeros_like(air); B[0] = B[-1] = B[:, 0] = B[:, -1] = B[:, :, 0] = B[:, :, -1] = True
leak = bool(np.isfinite(np.where(B & air, cum, np.inf)).any())
cav = air & (lab != out)
d = nd.distance_transform_edt(lab != out) * st
print("LEAK", leak, "cavity_separate", lab[seed] != out, "MINWALL mm %.2f" % float(d[cav].min()) if cav.any() else "-")
sol_g = sol[:, :, np.searchsorted(w, 0):]
print("GENUS", 1 - euler_number(sol_g, connectivity=1), "ожидаемо 8")
prev = None
for k in range(2, len(u) + 1):
    e = euler_number(sol_g[:k], connectivity=1)
    if e != prev:
        print("SWEEP u <= %.1f chi %d" % (u[k - 1], e)); prev = e
