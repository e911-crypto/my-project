"""Картер маховика — каталог A2210-003001 «Flywheel Housing» (рисунок 56, id 56).

Состав (сверка check_node.py, 52 объекта на 21 позицию): картер 6219-21-4210 ×1, прокладка 6215-21-4810 ×1,
болты 01010-61865 ×14 и шайбы 01643-31845 ×14, пробка сливная 07040-13316 ×1 и уплотнение 07002-23334 ×1,
уплотнение заднее 6219-21-4261 ×1, пробка 6136-51-4140 ×1 и шайба 07005-02216 ×1, датчик 6261-81-2902 (сборка:
датчик «без номера» ×1 и уплотнение 6271-81-9220 ×1), болт 01010-80820 ×1 и шайба 01643-30823 ×1, сборка шестерни
6162-23-4500 (корпус «без номера», вал «без номера», шестерня «без номера», пружина 565-62-11320, стопорный штифт
6162-23-4531, пылезащитное уплотнение 07016-00306), прокладка 6162-23-4941 ×1, болты 01010-81030 ×3, шайбы 01643-31032 ×3.

Геометрия (ОЦЕНКА по фото машины заказчика и рисунку каталога): картер — кольцо наружным радиусом 0,33 м, стенка
0,02 м, фланец к блоку у торца x = 0,61; внутри — венец маховика (радиус вершин 0,305 м). Низ картера срезан по
плоскости поддона y = −0,19 (фото: нижняя кромка картера на уровне поддона). Датчик оборотов на верхней стенке,
шестерня — на боковом приливе картера; сливная пробка — на нижнем приливе. Массы — объём × 7850 кг/м³
(прокладка — 1150 кг/м³), измерены по геометрии модели.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

FIG = "A2210-003001"
STEEL_RHO = 7850.0
RUBBER_RHO = 1150.0

X_BLK = 0.610               # торец блока
R_OUT = 0.330               # наружный радиус картера
R_FL_IN = 0.290             # фланец: внутренний радиус
R_SH_IN = 0.310             # стенка: внутренний радиус (венец — до 0,305)
R_PL_IN = 0.100             # заднее окно: радиус под уплотнение
X_FL0, X_SH0, X_PL0, X_REAR = 0.612, 0.632, 0.750, 0.770
Y_PAN = -0.190              # плоскость поддона: низ картера
X_SENS = 0.680              # датчик оборотов — под венцом маховика
X_TOP = 0.735               # пробка верхняя
X_DRAIN = 0.755             # сливная пробка — на нижнем приливе заднего окна
X_CASE = 0.710              # шестерня — боковой прилив


def _vol_mass(o, rho=STEEL_RHO):
    V = [o.matrix_world @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol) * rho


def _bottom_cut(coll, M):
    # всё ниже плоскости поддона, кроме заднего прилива (его строим отдельно)
    return box(coll, "housing_bottom_cut", (0.60, 0.40, 1.20), (0.80, Y_PAN - 0.20, 0.0), M["steel"], bevel=0.0)


def _ring_x(coll, M, name, r_out, r_in, x0, x1, rho=STEEL_RHO, bottom=True):
    """Кольцо вдоль X от x0 до x1; низ срезан по поддону (если bottom)."""
    ST = M["steel"]
    o = cyl(coll, name, r_out, x1 - x0, ((x0 + x1) / 2, 0.0, 0.0), ST, 'x', 96, 0.0)
    cut(o, cyl(coll, name + "_hole", r_in, (x1 - x0) + 0.04, ((x0 + x1) / 2, 0.0, 0.0), ST, 'x', 64, 0.0))
    if bottom:
        cut(o, _bottom_cut(coll, M))
    return o


def build_housing(coll, M):
    ST, RB = M["steel"], M["rubber"]
    HW._fig(FIG)

    # --- прокладка картера к блоку (6215-21-4810): тонкое кольцо, низ срезан
    gasket = _ring_x(coll, M, "housing_gasket", R_OUT, R_FL_IN, X_BLK, X_FL0, rho=RUBBER_RHO)
    gasket.data.materials.clear(); gasket.data.materials.append(RB)
    HW._mark(gasket, "gasket", "6215-21-4810", _vol_mass(gasket, RUBBER_RHO))

    # --- фланец (к блоку): кольцо, низ срезан
    flange = _ring_x(coll, M, "housing_flange", R_OUT, R_FL_IN, X_FL0, X_SH0)
    # --- стенка картера: вокруг венца, низ срезан, отверстие датчика сверху
    shell = _ring_x(coll, M, "housing_shell", R_OUT, R_SH_IN, X_SH0, X_PL0)
    cut(shell, cyl(coll, "sensor_hole", 0.0085, 0.11, (X_SENS, 0.305, 0.0), ST, 'y', 16, 0.0))
    # --- заднее окно (фланец под уплотнение)
    plate = _ring_x(coll, M, "housing_plate", R_OUT, R_PL_IN, X_PL0, X_REAR)
    # --- приливы: боковой (под шестерню) и нижний (под сливную пробку)
    boss_side = box(coll, "housing_boss_side", (0.080, 0.150, 0.050), (X_CASE, 0.025, 0.345), ST, bevel=0.0)
    boss_drain = box(coll, "housing_boss_drain", (0.030, 0.030, 0.120), (X_DRAIN, Y_PAN - 0.015, 0.0), ST, bevel=0.0)
    housing = join(coll, "housing", [flange, shell, plate, boss_side, boss_drain])
    HW._mark(housing, "housing", "6219-21-4210", _vol_mass(housing))

    # --- болты фланца (14) и шайбы (14): на окружности R 0,298, головки внутри картера
    rb = 0.298
    for k in range(14):
        a = math.radians(-120.0 + k * 240.0 / 13.0)
        y, z = rb * math.cos(a), rb * math.sin(a)
        w = cyl(coll, "flange_washer", 0.0105, 0.002, (0.633, y, z), ST, 'x', 16, 0.0)
        cut(w, cyl(coll, "flange_washer_hole", 0.0055, 0.01, (0.633, y, z), ST, 'x', 12, 0.0))
        HW._mark(w, "flange_washer", "01643-31845", _vol_mass(w))
        b = cyl(coll, "flange_bolt", 0.0085, 0.008, (0.638, y, z), ST, 'x', 6, 0.0)
        HW._mark(b, "flange_bolt", "01010-61865", _vol_mass(b))

    # --- уплотнение заднее (6219-21-4261): кольцо в заднем окне, выступает назад
    seal = cyl(coll, "rear_seal", 0.100, 0.012, (X_REAR + 0.006, 0.0, 0.0), ST, 'x', 64, 0.0)
    cut(seal, cyl(coll, "rear_seal_hole", 0.075, 0.02, (X_REAR + 0.006, 0.0, 0.0), ST, 'x', 48, 0.0))
    HW._mark(seal, "rear_seal", "6219-21-4261", _vol_mass(seal, RUBBER_RHO))

    # --- датчик оборотов (сборка 6261-81-2902): датчик «без номера» + уплотнение 6271-81-9220
    s_body = cyl(coll, "sensor_body", 0.0075, 0.026, (X_SENS, 0.319, 0.0), ST, 'y', 16, 0.0)
    s_head = cyl(coll, "sensor_head", 0.0125, 0.018, (X_SENS, 0.341, 0.0), ST, 'y', 16, 0.0)
    sensor = join(coll, "sensor", [s_body, s_head])
    HW._mark(sensor, "sensor", "(без номера) Sensor", _vol_mass(sensor))
    s_ring = cyl(coll, "sensor_oring", 0.011, 0.0015, (X_SENS, 0.33075, 0.0), RB, 'y', 16, 0.0)
    cut(s_ring, cyl(coll, "sensor_oring_hole", 0.0080, 0.01, (X_SENS, 0.33075, 0.0), RB, 'y', 12, 0.0))
    HW._mark(s_ring, "sensor_oring", "6271-81-9220", _vol_mass(s_ring, RUBBER_RHO))
    # болт и шайба датчика — на верхней стенке, в стороне от головки датчика
    sw = cyl(coll, "sensor_washer", 0.0105, 0.002, (0.712, 0.331, 0.0), ST, 'y', 16, 0.0)
    HW._mark(sw, "sensor_washer", "01643-30823", _vol_mass(sw))
    sb = cyl(coll, "sensor_bolt", 0.0085, 0.008, (0.712, 0.336, 0.0), ST, 'y', 6, 0.0)
    HW._mark(sb, "sensor_bolt", "01010-80820", _vol_mass(sb))

    # --- верхняя пробка 6136-51-4140 и шайба 07005-02216
    tw = cyl(coll, "top_washer", 0.0105, 0.002, (X_TOP, 0.331, 0.0), ST, 'y', 16, 0.0)
    cut(tw, cyl(coll, "top_washer_hole", 0.005, 0.01, (X_TOP, 0.331, 0.0), ST, 'y', 12, 0.0))
    HW._mark(tw, "top_washer", "07005-02216", _vol_mass(tw))
    tp = cyl(coll, "top_plug", 0.010, 0.018, (X_TOP, 0.341, 0.0), ST, 'y', 6, 0.0)
    HW._mark(tp, "top_plug", "6136-51-4140", _vol_mass(tp))

    # --- сливная пробка 07040-13316 и уплотнение 07002-23334 (на нижнем приливе)
    # низ прилива — y = Y_PAN − 0,03 = −0,22; уплотнение −0,222…−0,220; пробка −0,242…−0,222
    dp = cyl(coll, "drain_plug", 0.011, 0.020, (X_DRAIN, -0.232, 0.0), ST, 'y', 16, 0.0)
    HW._mark(dp, "drain_plug", "07040-13316", _vol_mass(dp))
    do = cyl(coll, "drain_oring", 0.0145, 0.002, (X_DRAIN, -0.221, 0.0), RB, 'y', 16, 0.0)
    cut(do, cyl(coll, "drain_oring_hole", 0.0115, 0.01, (X_DRAIN, -0.221, 0.0), RB, 'y', 12, 0.0))
    HW._mark(do, "drain_oring", "07002-23334", _vol_mass(do, RUBBER_RHO))

    # --- шестерня-узел (сборка 6162-23-4500): корпус, вал, шестерня, пружина, штифт, пылезащита
    case = box(coll, "gear_case", (0.060, 0.110, 0.028), (X_CASE, 0.025, 0.386), ST, bevel=0.0)
    HW._mark(case, "gear_case", "(без номера) Case", _vol_mass(case))
    cg = box(coll, "gear_case_gasket", (0.060, 0.110, 0.002), (X_CASE, 0.025, 0.371), RB, bevel=0.0)
    HW._mark(cg, "gear_case_gasket", "6162-23-4941", _vol_mass(cg, RUBBER_RHO))
    shaft = cyl(coll, "gear_shaft", 0.008, 0.052, (X_CASE, 0.025, 0.426), ST, 'z', 16, 0.0)
    cut(shaft, cyl(coll, "gear_shaft_pinhole", 0.0025, 0.04, (X_CASE, 0.025, 0.446), ST, 'x', 8, 0.0))
    HW._mark(shaft, "gear_shaft", "(без номера) Shaft", _vol_mass(shaft))
    seal_d = cyl(coll, "gear_dust_seal", 0.012, 0.006, (X_CASE, 0.025, 0.403), RB, 'z', 16, 0.0)
    cut(seal_d, cyl(coll, "gear_dust_seal_hole", 0.0085, 0.01, (X_CASE, 0.025, 0.403), RB, 'z', 12, 0.0))
    HW._mark(seal_d, "gear_dust_seal", "07016-00306", _vol_mass(seal_d, RUBBER_RHO))
    spring = cyl(coll, "gear_spring", 0.0115, 0.020, (X_CASE, 0.025, 0.416), ST, 'z', 16, 0.0)
    cut(spring, cyl(coll, "gear_spring_hole", 0.0085, 0.03, (X_CASE, 0.025, 0.416), ST, 'z', 12, 0.0))
    HW._mark(spring, "gear_spring", "565-62-11320", _vol_mass(spring))
    gear = cyl(coll, "gear_wheel", 0.030, 0.012, (X_CASE, 0.025, 0.432), ST, 'z', 32, 0.0)
    cut(gear, cyl(coll, "gear_wheel_hole", 0.0085, 0.02, (X_CASE, 0.025, 0.432), ST, 'z', 12, 0.0))
    HW._mark(gear, "gear_wheel", "(без номера) Gear", _vol_mass(gear))
    pin = cyl(coll, "gear_snap_pin", 0.0023, 0.024, (X_CASE, 0.025, 0.446), ST, 'x', 8, 0.0)
    HW._mark(pin, "gear_snap_pin", "6162-23-4531", _vol_mass(pin))
    # болты шестерни: 3 штуки с шайбами (шайбы на верхней грани корпуса)
    for (bx, by) in ((0.690, -0.020), (0.730, -0.020), (0.710, 0.070)):
        cw = cyl(coll, "gear_case_washer", 0.0105, 0.002, (bx, by, 0.401), ST, 'z', 16, 0.0)
        HW._mark(cw, "gear_case_washer", "01643-31032", _vol_mass(cw))
        ch = cyl(coll, "gear_case_bolt", 0.0085, 0.010, (bx, by, 0.407), ST, 'z', 6, 0.0)
        HW._mark(ch, "gear_case_bolt", "01010-81030", _vol_mass(ch))
    return coll
