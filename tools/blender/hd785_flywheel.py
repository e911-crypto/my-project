"""Маховик SAA12V140E-3 (HD785-7) — каталог A2230-001001 «Flywheel» (рис. 57).

Сборка 6219-31-4100: маховик (поз. 1, без номера), венец 6645-31-1321 (поз. 2), 10 болтов 01050-32060 (M20×60) с шайбами
6127-11-1620 к фланцу коленвала, штифт 04020-01228 (Ø12×28).
Форма по рисунку: чашеобразный барабан — венец у двигателя, ступица утоплена, задний обод с резьбовыми отверстиями привода
гидротрансформатора. Размеры — ОЦЕНКА (в каталоге их нет); число зубьев венца 144, модуль 4 — ОЦЕНКА.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_crank as HC  # noqa: E402

FIG = "A2230-001001"
RHO = 7850.0
X = Vector((1, 0, 0))
XR = HC.X_REAR                           # привалочная плоскость фланца коленвала
N_RING, M_RING = 144, 0.004
R_SEAT = 0.268                           # посадка венца
T_RING0, T_RING1 = -0.010, 0.022         # венец вдоль оси (от XR)
# 22.12.2026: задняя плоскость обода — на 15,6 мм внутри плоскости картера маховика (чертёж A4H11302, x 717 против 685, 0,48779 мм/пкс): T_REAR
# 0,103. Было 0,047 (18.12, плоскость картера спутана с торцом пилота крышки, а торец обода — с головками болтов), до 18.12 — 0,100.
# К ободу 12 болтами 30 М12 (R 0,2441, с 18,8° через 30°) крепится фланец корпуса 5 демпфера; 2 отверстия М12 под 26,25° / 206,25° — отжимные/штифты.
# Выточка обода R 0,233 — под корпус демпфера R 0,2241. Диск — по тому же разрезу (x 852…905).
# 23.12.2026: 0,0917 = (905 − 717) пкс × 0,48779 от торца фланца коленвала (было «0,800 − 0,0156 − XR» — от места картера в модели; после переноса фланца на 0,700 обод стал на 7 мм тоньше)
T_HUB, T_REAR = 0.030, 0.0917
R_RIM, N_RIM, A_RIM = 0.2441, 12, 18.8
PROFILE = [(0.035, 0), (0.200, 0), (0.200, T_RING0), (R_SEAT, T_RING0), (R_SEAT, T_RING1), (0.276, T_RING1), (0.276, T_REAR),
           (0.233, T_REAR), (0.233, 0.056), (0.228, 0.046), (0.218, 0.040), (0.110, 0.032), (0.110, T_HUB), (0.035, T_HUB)]
R_TIP = N_RING * M_RING / 2 + M_RING


def _pcd(k, n=HC.FW_N, r=HC.FW_PCD_R, ph=0.0):
    a = 2 * math.pi * k / n + ph
    return r * math.cos(a), r * math.sin(a)


def build_flywheel(coll, M):
    HW._fig(FIG)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    bm = bmesh.new(); HF._rev(bm, (XR, 0, 0), X, PROFILE, 96)
    fw = HF._obj(coll, M, "flywheel", bm, "steel", RHO, True)
    holes = [(Vector((XR + T_HUB, *_pcd(k))), -X, 0.0105, T_HUB + 0.002) for k in range(HC.FW_N)]
    holes.append((Vector((XR, *_pcd(0, ph=math.pi / HC.FW_N))), X, 0.0061, 0.0145))
    holes += [(Vector((XR + T_REAR, *_pcd(k, N_RIM, R_RIM, math.radians(A_RIM)))), -X, 0.0052, 0.030) for k in range(N_RIM)]
    HF._drill(fw, holes)
    ob("flywheel", "(без номера) Flywheel", fw)
    prof = HW._gear_profile(N_RING, N_RING * M_RING / 2, M_RING)       # венец — призма с корректной тесселяцией торцов (без прорех у зубьев)
    outer = HF._ccw([(r * math.sin(a), r * math.cos(a)) for r, a in prof])
    hole = HF._ccw([((R_SEAT + 0.0001) * math.sin(2 * math.pi * k / 96), (R_SEAT + 0.0001) * math.cos(2 * math.pi * k / 96)) for k in range(96)])[::-1]
    bm = bmesh.new(); HF._prism_zy(bm, outer, XR + T_RING0, XR + T_RING1 - 0.0002, holes=[hole])
    ring = HF._obj(coll, M, "flywheel_ring", bm, "steel", RHO, False)
    ob("flywheel_ring", "6645-31-1321", ring)
    for k in range(HC.FW_N):
        y, z = _pcd(k)
        bm = bmesh.new(); HF._tube(bm, (XR + T_HUB, y, z), X, 0.0105, 0.0170, 0.004, 20)
        ob("flywheel_washer", "6127-11-1620", HF._obj(coll, M, "flywheel_washer", bm, "steel", RHO, True))
        bm = bmesh.new(); HF._bolt(bm, (XR + T_HUB + 0.004, y, z), X, 0.020, 0.064)
        ob("flywheel_bolt", "01050-32060", HF._obj(coll, M, "flywheel_bolt", bm, "steel", RHO, True))
    y, z = _pcd(0, ph=math.pi / HC.FW_N)
    bm = bmesh.new(); HF._cyl(bm, (XR - 0.014, y, z), X, 0.0060, 0.028, 16)
    ob("flywheel_dowel", "04020-01228", HF._obj(coll, M, "flywheel_dowel", bm, "steel", RHO, True))
    return coll
