"""Распределительные валы двигателя SAA12V140E-3 — каталог A2410-001001 «Camshaft» (рисунок 63).

Состав по каталогу (сверка check_node.py, 12 объектов): вал правый (без номера, поз. 1), шестерня 6215-41-1130 (поз. 2,
правая), шпонка 04010-00725 (поз. 3), упорная пластина 6210-41-1131 (поз. 4); вал левый (без номера, поз. 5), шестерня
6210-41-1120 (поз. 6), шпонка 04010-00725 (поз. 7), упорная пластина 6210-41-1131 (поз. 8); болты 01437-01220 ×4 (поз. 9).
Заголовки сборок 6215-41-1100 и 6215-41-1200 — не детали.

Расположение — по рисунку 63: каждый ряд — свой распределительный вал, ось параллельна оси коленвала, вал над клапанами
головок (высота оси 0,26 м над палубой блока, в системе ряда); на каждый цилиндр — 4 кулачка (впускные и выпускные
клапаны). Шестерня привода — на переднем конце вала у передней крышки; упорная пластина с болтами — у шестерни.

ОЦЕНКА: диаметр вала 0,05 м, кулачки — выступ 0,015 м (радиус основания 0,02 м), шестерня 60 зубьев (модуль 0,004 м),
толщина пластины 0,008 м, болты M10. Опорные втулки и отверстия в головках не моделируются: вал проходит через стенки
крышек головок — пересечение с головками отмечено в отчёте. Массы — объём × плотность стали.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
from mathutils import Matrix  # noqa: E402

FIG = "A2410-001001"
STEEL_RHO = 7850.0
Y_CAM = 0.40                     # ось распредвала в системе ряда: высота втулок блока (hd785_block.py, 0,40 м)
Z_CAM = HB.BANK_W / 2 + 0.034    # ось снаружи грани ряда: радиус втулки 0,034 м (hd785_block.py)
R_SHAFT = 0.025
R_LOBE_BASE, LOBE_H = 0.020, 0.015
X_FRONT = -0.809                  # шестерня привода — перед передней гранью корпуса шестерён (x −0,779), ОЦЕНКА
X_PLATE0 = -0.643                # упорная пластина — у передней грани крышки (x −0,635), ОЦЕНКА
X0, X1 = X_FRONT, 0.56                  # вал: от шестерни до задней шейки (x 0,55) + 10 мм, ОЦЕНКА
GEAR_N, GEAR_M = 60, 0.004


def _cylm(r, h):
    return math.pi * r * r * h * STEEL_RHO


def _shaft_cam(coll, M, sgn, rh):
    """Один распредвал (ряд sgn): вал, кулачки по 4 на цилиндр, шестерня, шпонка, упорная пластина, два болта."""
    ST = M["steel"]
    HW._fig(FIG)
    parts = [cyl(coll, "camshaft", R_SHAFT, X1 - X0, ((X0 + X1) / 2, Y_CAM, 0.0), ST, 'x', 24, 0.0)]
    for i in range(HB.NBANK):
        xc = (i - (HB.NBANK - 1) / 2.0) * HB.PITCH
        for k, (dx, ang) in enumerate(((-0.030, 0.0), (-0.010, math.pi), (0.010, 0.0), (0.030, math.pi))):
            # кулачок: эллипсоидный выступ, ориентированный по углу (впуск/выпуск — ОЦЕНКА)
            yy = Y_CAM + (R_LOBE_BASE + LOBE_H / 2) * (1.0 if ang == 0.0 else -1.0)
            parts.append(cyl(coll, "camshaft_lobe", R_LOBE_BASE + 0.005, 0.012, (xc + dx, yy, 0.0), ST, 'x', 16, 0.0))
    cam = join(coll, "camshaft", parts)
    made = [cam]
    if rh:
        HW._mark(cam, "(без номера) Camshaft,R.H.", "(без номера) Camshaft,R.H.", _cylm(R_SHAFT, X1 - X0) * 1.4)
    else:
        HW._mark(cam, "(без номера) Camshaft,L.H", "(без номера) Camshaft,L.H", _cylm(R_SHAFT, X1 - X0) * 1.4)
    # шестерня привода: 60 зубьев (профиль колёс редуктора), на переднем конце вала
    rp = GEAR_N * GEAR_M / 2
    outer = HW._gear_profile(GEAR_N, rp, GEAR_M, internal=False)
    gpn = "6215-41-1130" if rh else "6210-41-1120"
    gear = HW._ring_prism(coll, M, "cam_gear", gpn, outer, HW._circle(R_SHAFT + 0.006, 32),
                          X_FRONT, X_FRONT + 0.030, cy=0.0, cz=Y_CAM, mat=ST)
    made.append(gear)
    # шпонка Вудраффа в пазу вала у шестерни
    # ключ лежит в зазоре между валом (r 0,025) и ступицей шестерни (r 0,031): касается обоих
    key = box(coll, "cam_key", (0.012, 0.006, 0.006), (X_FRONT + 0.015, Y_CAM + R_SHAFT + 0.003, 0.0), ST, bevel=0.0005)
    HW._mark(key, "cam_key", "04010-00725", 0.012 * 0.006 * 0.006 * STEEL_RHO)
    made.append(key)
    # упорная пластина у шестерни (перед головкой), с отверстием под вал
    # пластина — кольцо 8 мм, прилегает к передней грани крышки (x −0,643…−0,635), отверстие 0,0255 под вал
    plate = HW._ring_prism(coll, M, "cam_thrust_plate", "6210-41-1131", HW._circle(0.035, 24), HW._circle(R_SHAFT + 0.0005, 16),
                           X_PLATE0, X_PLATE0 + 0.008, cy=0.0, cz=Y_CAM, mat=ST)
    made.append(plate)
    # два болта пластины (головки снаружи пластины, у передней стороны)
    for dy in (-0.0345, 0.0345):
        b = cyl(coll, "cam_bolt", 0.0085, 0.008, (X_PLATE0 - 0.004, Y_CAM + dy, 0.0), ST, 'x', 6, 0.0)
        HW._mark(b, "cam_bolt", "01437-01220", _cylm(0.005, 0.022) * 0.83)
        made.append(b)
    # смещение оси на грань ряда (в системе ряда, до поворота): симметрично для обоих рядов
    shift = Matrix.Translation(B(0.0, 0.0, sgn * Z_CAM))
    for o in made:
        o.matrix_world = shift @ o.matrix_world
    # поворот ряда (как у поршней и головок): каждый объект этого распредвала — в системе своего ряда
    rot = Matrix.Rotation(sgn * HB.ALPHA, 4, 'X')
    for o in made:
        o.matrix_world = rot @ o.matrix_world
    return made


def build_camshaft(coll, M):
    _shaft_cam(coll, M, +1, True)
    _shaft_cam(coll, M, -1, False)
    return coll
