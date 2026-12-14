"""Заливная горловина масла двигателя SAA12V140E-3 — каталог A2070-001001 «Engine Oil Filler» (рисунок 42).

Состав по каталогу (сверка check_node.py, 17 объектов): крышка 07025-00100 ×1, труба 6215-21-7520 ×1,
уплотнительное кольцо 07000-E3038 ×1, болт 01435-01025 ×1, распорка 417-823-1460 ×1, кронштейн 6219-71-4520 ×1,
U-хомут 07283-34346 ×1, гайка 01597-01009 ×2, шайба 01643-31032 ×2, распорка 6217-11-9690 ×2,
болт 01436-01045 ×2, пластина 6215-21-7260 ×1, болт 01435-01016 ×1.

Расположение — по рисунку 42: труба выходит из наружной грани первого ряда блока у торца (x = 0,44 м), поворачивает
вверх и заканчивается крышкой; кронштейн стоит на двух распорках и одном болте, U-хомут охватывает трубу и
проходит через кронштейн с гайками. Внизу на блоке — пластина с распоркой и болтом (x = −0,44 м).
Система координат — банк ряда +ALPHA (наружная грань z = +BANK_W/2), как в hd785_block.py.

ОЦЕНКА (по рисунку, в масштабе диаметра расточки 0,140 м): диаметр трубы 0,035 м (толщина стенки 3 мм), высота
вертикального участка 0,06 м, горизонтальный участок 0,16 м, крышка диаметром 0,044 м, кронштейн 0,09 × 0,09 × 0,006 м,
размеры крепежа M8/M10 и длины. Положения распорок, пластины и болта на грани — ОЦЕНКА.
Хвостовики болтов и шпилек в блоке не моделируются (резьба в отливке); массы — полных крепёжных деталей.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
from mathutils import Matrix  # noqa: E402

FIG = "A2070-001001"
XA, YA = 0.44, 0.34               # точка выхода трубы из грани блока (x, y), ОЦЕНКА
XP, YP = -0.44, 0.36              # пластина с болтом на противоположном конце, ОЦЕНКА
ZB = HB.BANK_W / 2                # наружная грань банка
PIPE_R, PIPE_T = 0.0175, 0.003    # труба: наружный радиус, толщина стенки (ОЦЕНКА)
H_UP, L_HOR = 0.06, 0.16          # вертикальный и горизонтальный участки трубы (ОЦЕНКА)
CLAMP_R = PIPE_R + 0.004          # радиус хомута по оси трубы (стержень 4 мм) — хомут касается трубы
BR_Y0 = YA + 0.07                 # центр кронштейна по y
BR_Z = ZB + 0.021                 # кронштейн: z от ZB+0.018 до ZB+0.024
STEEL_RHO, RUBBER_RHO, PLASTIC_RHO = 7850.0, 1150.0, 1200.0


def _cylm(r, h, rho=STEEL_RHO, hexa=False):
    return math.pi * r * r * h * rho * (0.83 if hexa else 1.0)


def _ringm(ro, ri, h, rho=STEEL_RHO):
    return math.pi * (ro * ro - ri * ri) * h * rho


def _ring(coll, name, pn, ro, ri, h, x, y, z, mat, rho=STEEL_RHO, axis='z'):
    o = cyl(coll, name, ro, h, (x, y, z), mat, axis, 32, 0.0)
    hole = cyl(coll, name + "_hole", ri, h + 0.02, (x, y, z), mat, axis, 24, 0.0)
    cut(o, hole)
    return HW._mark(o, name, pn, _ringm(ro, ri, h, rho))


def _hex_head(coll, name, pn, r, h, x, y, z, mat, mass):
    o = cyl(coll, name, r, h, (x, y, z), mat, 'z', 6, 0.0)
    return HW._mark(o, name, pn, mass)


def build_filler(coll, M):
    ST, RB, BK = M["steel"], M["rubber"], M["black"]
    HW._fig(FIG)
    made = []
    # --- крышка (пластик): цилиндр вдоль y на конце трубы
    cap = cyl(coll, "oil_cap", 0.022, 0.03, (XA, YA + L_HOR + 0.015, ZB + H_UP), BK, 'y', 24, 0.0)
    made.append(HW._mark(cap, "oil_cap", "07025-00100", _cylm(0.022, 0.03, PLASTIC_RHO)))
    # --- труба: вертикальная часть, поворот, горизонтальная часть (одна деталь каталога)
    pts = [(XA, YA, ZB), (XA, YA, ZB + H_UP), (XA, YA + L_HOR, ZB + H_UP)]
    pipe = tube(coll, "oil_filler_pipe", pts, PIPE_R, ST, seg=16)
    pipe_len = H_UP + L_HOR
    made.append(HW._mark(pipe, "oil_filler_pipe", "6215-21-7520",
                         math.pi * (PIPE_R ** 2 - (PIPE_R - PIPE_T) ** 2) * pipe_len * STEEL_RHO))
    # --- уплотнительное кольцо у основания трубы (в пазу блока; наружу от грани)
    made.append(_ring(coll, "oring_filler", "07000-E3038", PIPE_R + 0.0045, PIPE_R, 0.005, XA, YA, ZB + 0.0025, RB,
                      RUBBER_RHO))
    # --- кронштейн: плита с тремя отверстиями под хомут и два болта
    br = box(coll, "bracket", (0.090, 0.090, 0.006), (XA, BR_Y0, BR_Z), ST, bevel=0.002)
    for hx, hy, hr in ((XA - CLAMP_R, YA + 0.04, 0.0045), (XA + CLAMP_R, YA + 0.04, 0.0045),
                       (XA - 0.034, BR_Y0, 0.0055), (XA + 0.034, BR_Y0, 0.0055), (XA, YA + 0.10, 0.0045)):
        cut(br, cyl(coll, "bracket_hole", hr, 0.02, (hx, hy, BR_Z), ST, 'z', 16, 0.0))
    made.append(HW._mark(br, "bracket", "6219-71-4520", 0.09 * 0.09 * 0.006 * STEEL_RHO - 5 * math.pi * 0.005 ** 2 * 0.006 * STEEL_RHO))
    # --- U-хомут: два конца вниз сквозь кронштейн, дуга над трубой (радиус хомута, сечение 4 мм)
    arc = []
    for i in range(0, 13):
        a = math.pi * i / 12
        arc.append((XA + (CLAMP_R) * math.cos(a), ZB + H_UP + CLAMP_R * math.sin(a)))
    ub = [(XA + CLAMP_R, YA + 0.04, ZB + 0.018)]
    ub += [(x, YA + 0.04, z) for x, z in [(XA + CLAMP_R, ZB + H_UP)]]
    ub += [(x, YA + 0.04, z) for x, z in arc[1:-1]]
    ub += [(XA - CLAMP_R, YA + 0.04, ZB + H_UP), (XA - CLAMP_R, YA + 0.04, ZB + 0.018)]
    clamp = tube(coll, "u_bolt", ub, 0.004, ST, seg=10)
    made.append(HW._mark(clamp, "u_bolt", "07283-34346",
                         math.pi * 0.004 ** 2 * (2 * (H_UP - 0.018) + math.pi * CLAMP_R) * STEEL_RHO))
    # --- гайки (2) и шайбы (2) на концах U-хомута над кронштейном
    for sx in (-1, 1):
        xh = XA + sx * CLAMP_R
        made.append(_ring(coll, "washer", "01643-31032", 0.009, 0.0045, 0.002, xh, YA + 0.04, ZB + 0.025, ST))
        o = cyl(coll, "nut", 0.0095, 0.008, (xh, YA + 0.04, ZB + 0.030), ST, 'z', 6, 0.0)
        cut(o, cyl(coll, "nut_hole", 0.0045, 0.02, (xh, YA + 0.04, ZB + 0.030), ST, 'z', 16, 0.0))
        made.append(HW._mark(o, "nut", "01597-01009", _cylm(0.0095, 0.008, hexa=True) - _cylm(0.0045, 0.008)))
    # --- распорки (2) под болтами кронштейна
    for sx in (-1, 1):
        made.append(_ring(coll, "spacer_bolt", "6217-11-9690", 0.009, 0.0055, 0.018, XA + sx * 0.034, BR_Y0, ZB + 0.009, ST))
    # --- болты кронштейна (2, M10): головки на верхней грани кронштейна
    for sx in (-1, 1):
        made.append(_hex_head(coll, "bolt", "01436-01045", 0.009, 0.006, XA + sx * 0.034, BR_Y0, ZB + 0.027, ST,
                              _cylm(0.005, 0.040, hexa=True)))
    # --- болт кронштейна (1, M8) на третьем отверстии
    made.append(_hex_head(coll, "bolt", "01435-01016", 0.0065, 0.005, XA, YA + 0.10, ZB + 0.0265, ST,
                          _cylm(0.004, 0.025, hexa=True)))
    # --- пластина (1), распорка (1) и болт (1, M8) на противоположном конце блока
    plate = box(coll, "plate_filler", (0.012, 0.010, 0.002), (XP, YP, ZB + 0.001), ST, bevel=0.0005)
    cut(plate, cyl(coll, "plate_hole", 0.0045, 0.01, (XP, YP, ZB + 0.001), ST, 'z', 16, 0.0))
    made.append(HW._mark(plate, "plate_filler", "6215-21-7260", 0.012 * 0.010 * 0.002 * STEEL_RHO))
    made.append(_ring(coll, "spacer_plate", "417-823-1460", 0.0105, 0.0045, 0.006, XP, YP, ZB + 0.005, ST))
    made.append(_hex_head(coll, "bolt_plate", "01435-01025", 0.0065, 0.007, XP, YP, ZB + 0.0115, ST,
                          _cylm(0.004, 0.025, hexa=True)))
    # --- всё — в системе ряда +ALPHA (наружная грань z = +BANK_W/2)
    rot = Matrix.Rotation(HB.ALPHA, 4, 'X')
    for o in made:
        o.matrix_world = rot @ o.matrix_world
    return coll
