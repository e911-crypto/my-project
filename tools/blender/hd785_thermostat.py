"""Термостат и корпус термостата — каталог A1730-001001 (рисунок 101).

Состав (сверка check_node.py, 55 объектов на 21 позицию): болты 01011-81015 ×2, шайбы 01643-31032 ×2, прокладка
6215-11-6820 ×1, плита 6215-11-6150 ×1, прокладка 6215-11-6831 ×1, болты 01010-81025 ×3, пробка коническая 02720-40204 ×1,
корпус термостата 6219-11-6110 ×1, крышка корпуса 6215-11-6120 ×1, болты 01011-81220 ×12 и шайбы 01643-31232 ×12,
прокладка 6215-11-6810 ×1, пробки 07043-A0415 ×2 и 07040-11409 ×2, шайбы 07005-01412 ×2, пробка 287-35-11470 ×1,
ниппель 6219-61-8510 ×1, шайба 07005-01612 ×1, датчик температуры воды 6261-81-6901 ×1, уплотнение 6216-84-9740 ×1,
термостаты 600-421-6630 ×3, уплотнения термостатов 6162-13-6440 ×3.

Расположение (ОЦЕНКА, на глаз): в верхней точке двигателя, между рядами, у переднего торца. Корпус — блок над
головками, крышка с датчиком сверху, термостаты — внутри корпуса (три гнезда). Размеры корпуса 0,20 × 0,12 × 0,16 м.
Массы — объём × 7850 кг/м³, прокладки и уплотнения — 1150 кг/м³ (по геометрии модели).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

FIG = "A1730-001001"
STEEL_RHO = 7850.0
RUBBER_RHO = 1150.0

X_T = -0.50                 # ось корпуса вдоль X (по ряду), в середине между рядами
Y_T = 0.96                  # высота корпуса (ОЦЕНКА: над головками)
HOUS = (0.20, 0.12, 0.16)   # корпус: x, y, z
CASE = (0.16, 0.06, 0.12)   # крышка корпуса


def _vol_mass(o, rho=STEEL_RHO):
    V = [o.matrix_world @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol) * rho


def build_thermostat(coll, M):
    ST, RB = M["steel"], M["rubber"]
    HW._fig(FIG)
    y_hb = Y_T - HOUS[1] / 2                  # низ корпуса
    y_ht = Y_T + HOUS[1] / 2                  # верх корпуса
    y_ct = y_ht + 0.002 + CASE[1] / 2         # центр крышки (над прокладкой 0,002)
    y_cb = y_ht                               # низ корпуса

    # --- корпус термостата 6219-11-6110: коробка с тремя гнёздами под термостаты (по оси Y)
    house = box(coll, "thermostat_housing", HOUS, (X_T, Y_T, 0.0), ST, bevel=0.004)
    for xo in (-0.055, 0.0, 0.055):
        cut(house, cyl(coll, "thermostat_bore", 0.021, HOUS[1] + 0.04, (X_T + xo, Y_T, 0.0), ST, 'y', 16, 0.0))
    HW._mark(house, "thermostat_housing", "6219-11-6110", _vol_mass(house))

    # --- крышка корпуса 6215-11-6120 с датчиком, на верхней грани
    case = box(coll, "thermostat_case", CASE, (X_T, y_ct, 0.0), ST, bevel=0.004)
    HW._mark(case, "thermostat_case", "6215-11-6120", _vol_mass(case))
    for k in range(12):
        a = 2 * math.pi * k / 12
        bx, bz = X_T + 0.068 * math.cos(a), 0.052 * math.sin(a)
        w = cyl(coll, "case_washer", 0.0105, 0.002, (bx, y_ct + CASE[1] / 2 + 0.001, bz), ST, 'y', 16, 0.0)
        HW._mark(w, "case_washer", "01643-31232", _vol_mass(w))
        b = cyl(coll, "case_bolt", 0.0085, 0.008, (bx, y_ct + CASE[1] / 2 + 0.006, bz), ST, 'y', 6, 0.0)
        HW._mark(b, "case_bolt", "01011-81220", _vol_mass(b))

    # --- термостаты 600-421-6630 ×3 и уплотнения 6162-13-6440 ×3 (в гнёздах, по оси Y)
    for xo in (-0.055, 0.0, 0.055):
        th = cyl(coll, "thermostat", 0.0195, 0.030, (X_T + xo, Y_T, 0.0), ST, 'y', 16, 0.0)
        HW._mark(th, "thermostat", "600-421-6630", _vol_mass(th))
        sl = cyl(coll, "thermostat_seal", 0.0225, 0.002, (X_T + xo, y_hb - 0.001, 0.0), RB, 'y', 16, 0.0)
        cut(sl, cyl(coll, "thermostat_seal_hole", 0.0195, 0.01, (X_T + xo, y_hb - 0.001, 0.0), RB, 'y', 12, 0.0))
        HW._mark(sl, "thermostat_seal", "6162-13-6440", _vol_mass(sl, RUBBER_RHO))

    # --- плита 6215-11-6150 с прокладками 6215-11-6820 и 6215-11-6831 — под корпусом
    plate = box(coll, "thermostat_plate", (0.18, 0.010, 0.14), (X_T, y_hb - 0.010, 0.0), ST, bevel=0.002)
    HW._mark(plate, "thermostat_plate", "6215-11-6150", _vol_mass(plate))
    g1 = box(coll, "thermostat_gasket_a", (0.18, 0.002, 0.14), (X_T, y_hb - 0.016, 0.0), RB, bevel=0.0)
    HW._mark(g1, "thermostat_gasket_a", "6215-11-6820", _vol_mass(g1, RUBBER_RHO))
    g2 = box(coll, "thermostat_gasket_b", (0.18, 0.002, 0.14), (X_T, y_hb - 0.003, 0.0), RB, bevel=0.0)
    HW._mark(g2, "thermostat_gasket_b", "6215-11-6831", _vol_mass(g2, RUBBER_RHO))
    # болты 01011-81015 ×2 (шайбы 01643-31032 ×2) — по концам плиты, в ее плоскости
    for sz in (-1, 1):                      # знак стороны; смещение — sz * 0,085 м
        bb = cyl(coll, "plate_bolt_a", 0.0085, 0.008, (X_T, y_hb - 0.005, sz * 0.085), ST, 'y', 6, 0.0)
        HW._mark(bb, "plate_bolt_a", "01011-81015", _vol_mass(bb))
        bw = cyl(coll, "plate_washer_a", 0.0105, 0.002, (X_T, y_hb - 0.011, sz * 0.085), ST, 'y', 16, 0.0)
        HW._mark(bw, "plate_washer_a", "01643-31032", _vol_mass(bw))
    # болты 01010-81025 ×3 — по боковой стороне корпуса
    for sx in (-0.07, 0.0, 0.07):
        bb = cyl(coll, "housing_bolt", 0.0085, 0.008, (X_T + sx, Y_T - 0.03, 0.084), ST, 'z', 6, 0.0)
        HW._mark(bb, "housing_bolt", "01010-81025", _vol_mass(bb))

    # --- коническая пробка 02720-40204 (на торце корпуса, слева)
    tp = cyl(coll, "taper_plug", 0.011, 0.018, (X_T - HOUS[0] / 2 - 0.009, Y_T, 0.0), ST, 'x', 12, 0.0)
    HW._mark(tp, "taper_plug", "02720-40204", _vol_mass(tp))

    # --- пробки 07043-A0415 ×2 и 07040-11409 ×2 с шайбами 07005-01412 ×2 — на боковых гранях корпуса (z = ±)
    for sz in (-1, 1):
        zc = sz * 0.091                       # наружная плоскость пробки А (шайба — 0,080…0,082)
        zb = sz * 0.089                       # пробка Б — от грани корпуса
        p1 = cyl(coll, "side_plug_a", 0.0095, 0.018, (X_T + 0.045, Y_T, zc), ST, 'z', 12, 0.0)
        HW._mark(p1, "side_plug_a", "07043-A0415", _vol_mass(p1))
        p2 = cyl(coll, "side_plug_b", 0.0095, 0.018, (X_T - 0.045, Y_T, zb), ST, 'z', 12, 0.0)
        HW._mark(p2, "side_plug_b", "07040-11409", _vol_mass(p2))
        sw = cyl(coll, "side_seal_washer", 0.0115, 0.002, (X_T + 0.045, Y_T, sz * 0.081), RB, 'z', 16, 0.0)
        HW._mark(sw, "side_seal_washer", "07005-01412", _vol_mass(sw, RUBBER_RHO))

    # --- пробка 287-35-11470 (на крышке), ниппель 6219-61-8510 (на торце справа) и шайба 07005-01612
    pc = cyl(coll, "case_plug", 0.009, 0.014, (X_T + 0.045, y_ct + CASE[1] / 2 + 0.007, 0.0), ST, 'y', 12, 0.0)
    HW._mark(pc, "case_plug", "287-35-11470", _vol_mass(pc))
    nip = cyl(coll, "nipple", 0.011, 0.022, (X_T + HOUS[0] / 2 + 0.013, Y_T - 0.015, 0.0), ST, 'x', 12, 0.0)
    HW._mark(nip, "nipple", "6219-61-8510", _vol_mass(nip))
    nw = cyl(coll, "nipple_seal_washer", 0.0125, 0.002, (X_T + HOUS[0] / 2 + 0.001, Y_T - 0.015, 0.0), RB, 'x', 16, 0.0)
    cut(nw, cyl(coll, "nipple_seal_hole", 0.011, 0.01, (X_T + HOUS[0] / 2 + 0.001, Y_T - 0.015, 0.0), RB, 'x', 12, 0.0))
    HW._mark(nw, "nipple_seal_washer", "07005-01612", _vol_mass(nw, RUBBER_RHO))

    # --- датчик температуры воды 6261-81-6901 с уплотнением 6216-84-9740 — на крышке, слева
    st = cyl(coll, "temp_sensor", 0.011, 0.030, (X_T - 0.045, y_ct + 0.047, 0.0), ST, 'y', 12, 0.0)
    HW._mark(st, "temp_sensor", "6261-81-6901", _vol_mass(st))
    so = cyl(coll, "temp_sensor_oring", 0.0135, 0.002, (X_T - 0.045, y_ct + CASE[1] / 2 + 0.001, 0.0), RB, 'y', 16, 0.0)
    cut(so, cyl(coll, "temp_sensor_oring_hole", 0.0115, 0.01, (X_T - 0.045, y_ct + CASE[1] / 2 + 0.001, 0.0), RB, 'y', 12, 0.0))
    HW._mark(so, "temp_sensor_oring", "6216-84-9740", _vol_mass(so, RUBBER_RHO))

    # --- прокладка 6215-11-6810 и уплотнение 6162-13-6440 — у крышки (между крышкой и корпусом)
    gc = box(coll, "case_gasket", (CASE[0] - 0.01, 0.002, CASE[2] - 0.01), (X_T, y_cb + 0.001, 0.0), RB, bevel=0.0)
    HW._mark(gc, "case_gasket", "6215-11-6810", _vol_mass(gc, RUBBER_RHO))
    return coll
