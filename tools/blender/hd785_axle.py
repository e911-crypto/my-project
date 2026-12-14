"""Задний мост, картер дифференциала — каталог F3500-011001 «Rear Axle (Differential) (1/3)».

Система координат: центр оси моста — начало; X — влево (вдоль моста), Y — вверх (от оси колёс), Z — вперёд.
Положение моста в машине — игровая модель: ось моста на z = REAR_Z = −2,10 м, высота ступицы R = 1,345 м
(game/scripts/models/hd785.gd). Модель экспортируется в координатах моста, в машине ставится в (0, R, REAR_Z).

Состав (сверка check_node.py): картер «без номера» ×1, крышки «без номера» ×2, болты 01011-63080 ×8 и шайбы
01643-33080 ×8 (крышка), штифты 04020-01842 ×4, шайбы 01643-31645 ×4, замки 561-22-61150 ×2, болты 01010-61640 ×4,
гайки 585-22-21140 ×2.

Геометрия (ОЦЕНКА по фото заднего моста машины заказчика, docs/reference/hd785_site/3_rear_IMG_1620.jpg):
картер — цилиндр вдоль Z радиусом 0,24 м, длиной 0,30 м, центр ниже оси на 0,10 м (чёрный картер под кузовом,
выпуклость назад). Крышки — 0,22 м, толщина 0,04 м; болты и штифты крепления крышки — по окружности 0,19 м.
Замки — на верхней грани картера, по бокам. Массы — объём × 7850 кг/м³.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

FIG = "F3500-011001"
STEEL_RHO = 7850.0

Y_C = -0.10                 # центр картера ниже оси колёс (ОЦЕНКА)
R_CASE = 0.24               # радиус картера
Z0, Z1 = -0.25, 0.05        # картер вдоль Z: задняя и передняя грани
R_CAP = 0.22                # радиус крышки
R_BOLT = 0.19               # окружность крепления крышки


def _vol_mass(o, rho=STEEL_RHO):
    V = [o.matrix_world @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol) * rho


def build_diff_case(coll, M):
    ST = M["steel"]
    HW._fig(FIG)
    zc = (Z0 + Z1) / 2
    # --- картер «без номера» (Case): цилиндр вдоль Z с отверстиями под штифты
    case = cyl(coll, "diff_case", R_CASE, Z1 - Z0, (0.0, Y_C, zc), ST, 'z', 48, 0.0)
    pins_pos = [(R_BOLT * math.cos(math.radians(22.5 + 90 * k)), R_BOLT * math.sin(math.radians(22.5 + 90 * k)))
                for k in range(4)]
    for px, py in pins_pos:
        cut(case, cyl(coll, "diff_case_pinhole", 0.0045, 0.12, (px, Y_C + py, -0.20), ST, 'z', 12, 0.0))
    HW._mark(case, "diff_case", "(без номера) Case", _vol_mass(case))

    # --- крышки «без номера» (Cap) ×2: задняя с болтами, передняя — глухая
    cap_r = cyl(coll, "diff_cap_rear", R_CAP, 0.04, (0.0, Y_C, Z0 - 0.02), ST, 'z', 48, 0.0)
    for px, py in pins_pos:
        cut(cap_r, cyl(coll, "diff_cap_rear_pinhole", 0.0045, 0.12, (px, Y_C + py, Z0 - 0.02), ST, 'z', 12, 0.0))
    HW._mark(cap_r, "diff_cap", "(без номера) Cap", _vol_mass(cap_r))
    cap_f = cyl(coll, "diff_cap_front", R_CAP, 0.04, (0.0, Y_C, Z1 + 0.02), ST, 'z', 48, 0.0)
    HW._mark(cap_f, "diff_cap", "(без номера) Cap", _vol_mass(cap_f))

    # --- болты крышки 01011-63080 ×8 и шайбы 01643-33080 ×8 (по окружности, головки назад)
    zb = Z0 - 0.04                              # задняя грань крышки
    for k in range(8):
        a = math.radians(k * 45.0)
        bx, by = R_BOLT * 0.9 * math.cos(a), Y_C + R_BOLT * 0.9 * math.sin(a)
        w = cyl(coll, "diff_cap_washer", 0.0105, 0.002, (bx, by, zb - 0.001), ST, 'z', 16, 0.0)
        HW._mark(w, "diff_cap_washer", "01643-33080", _vol_mass(w))
        b = cyl(coll, "diff_cap_bolt", 0.0085, 0.008, (bx, by, zb - 0.006), ST, 'z', 6, 0.0)
        HW._mark(b, "diff_cap_bolt", "01011-63080", _vol_mass(b))

    # --- штифты 04020-01842 ×4 (в отверстиях картера и крышки)
    for px, py in pins_pos:
        pn_ = cyl(coll, "diff_dowel", 0.0045, 0.05, (px, Y_C + py, -0.20), ST, 'z', 12, 0.0)
        HW._mark(pn_, "diff_dowel", "04020-01842", _vol_mass(pn_))

    # --- замки 561-22-61150 ×2 на верхней грани картера, по бокам; болты 01010-61640 ×4, шайбы 01643-31645 ×4,
    #     гайки 585-22-21140 ×2
    top = Y_C + R_CASE
    for sx in (-1, 1):
        lock = box(coll, "diff_lock", (0.04, 0.02, 0.04), (sx * 0.12, top + 0.01, -0.12), ST, bevel=0.0)
        HW._mark(lock, "diff_lock", "561-22-61150", _vol_mass(lock))
        for (bx, bz) in ((sx * 0.11, -0.14), (sx * 0.13, -0.10)):
            w = cyl(coll, "diff_lock_washer", 0.0105, 0.002, (bx, top + 0.021, bz), ST, 'y', 16, 0.0)
            HW._mark(w, "diff_lock_washer", "01643-31645", _vol_mass(w))
            b = cyl(coll, "diff_lock_bolt", 0.0085, 0.008, (bx, top + 0.026, bz), ST, 'y', 6, 0.0)
            HW._mark(b, "diff_lock_bolt", "01010-61640", _vol_mass(b))
        nut = cyl(coll, "diff_lock_nut", 0.011, 0.010, (sx * 0.151, top + 0.01, -0.12), ST, 'y', 6, 0.0)
        HW._mark(nut, "diff_lock_nut", "585-22-21140", _vol_mass(nut))
    return coll
