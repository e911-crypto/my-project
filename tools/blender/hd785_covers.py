"""Крышки толкателей (cam follower cover) двигателя SAA12V140E-3 — каталог A2060-002001 (рисунок 41).

Состав по каталогу (сверка check_node.py): крышка 6215-21-6420 ×12, прокладка 6215-21-6431 ×12,
болт 6215-21-6450 ×49 (вариант 002001; вариант 003001 — 48 болтов).

Расположение — по рисунку 41: крышки стоят на боковых гранях рядов блока, по одной на каждый цилиндр
(6 на ряд), под прокладкой. Место по высоте (y = 0,45 м от оси коленвала) и размеры крышки и прокладки —
ОЦЕНКА по рисунку с привязкой к шагу цилиндров 0,170 м (hd785_block.py). Болты: по четыре в углах фланца
(4 × 12 = 48) и один центральный на первой крышке каждого ряда (49 — распределение ОЦЕНКА: в каталоге
не указано, какой крышке достаётся пятый болт).
Крышка полая: открыта со стороны блока (внутренняя полость 0,020 м). Головка болта — шестигранник, хвостовик
в блоке (резьба) не моделируется; масса — полного болта M10×25 (ОЦЕНКА длины).
Внешняя сторона грани банка — знак локальной z совпадает со знаком ряда (sgn): для ряда +ALPHA это +z,
для −ALPHA — −z (см. направление нормалей в hd785_block.py).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
from mathutils import Matrix  # noqa: E402

FIG = "A2060-002001"
Y_TAPPET = 0.52            # высота оси толкателя от оси коленвала (вдоль оси цилиндра), ОЦЕНКА: выше втулок распредвала (y 0,40)
COVER_W, COVER_H, COVER_T = 0.090, 0.072, 0.024        # крышка: ширина по X, высота по Y, толщина, ОЦЕНКА
GASKET_T = 0.002                                        # прокладка, ОЦЕНКА
WALL = 0.004                                           # стенка крышки, ОЦЕНКА
BOLT_R, BOLT_H, BOLT_L = 0.0085, 0.008, 0.025           # головка M10: радиус и высота, длина болта (оценка)
RHO_CAST = 7200.0                                       # чугун/сталь для крышки, ОЦЕНКА
BOLT_PN, COVER_PN, GASKET_PN = "6215-21-6450", "6215-21-6420", "6215-21-6431"


def _bank_rot(sgn):
    return Matrix.Rotation(sgn * HB.ALPHA, 4, 'X')


def build_covers(coll, M, n_extra_bolt=1):
    """12 крышек (по 6 на ряд) с прокладками и болтами. Координаты — в системе банка, как у hd785_block."""
    ST, RB = M["steel"], M["rubber"]
    HW._fig(FIG)
    zb = HB.BANK_W / 2                                  # внешняя грань банка (локальная |z|)
    for sgn in (1, -1):
        rot = _bank_rot(sgn)
        made = []
        for i in range(HB.NBANK):
            x = (i - (HB.NBANK - 1) / 2.0) * HB.PITCH
            # прокладка: на грани блока
            zg = sgn * (zb + GASKET_T / 2)
            g = box(coll, "cover_gasket", (COVER_W + 0.004, COVER_H + 0.004, GASKET_T), (x, Y_TAPPET, zg), RB, bevel=0.001)
            HW._mark(g, "cover_gasket", GASKET_PN, (COVER_W + 0.004) * (COVER_H + 0.004) * GASKET_T * 1150.0)
            made.append(g)
            # крышка: полая, открыта к блоку
            zc = sgn * (zb + GASKET_T + COVER_T / 2)
            outer = box(coll, "cam_cover", (COVER_W, COVER_H, COVER_T), (x, Y_TAPPET, zc), ST, bevel=0.004)
            # полость открыта к блоку: инструмент начинается на 2 мм у торца блока и уходит внутрь на COVER_T − WALL
            cav_len = COVER_T - WALL + 0.002
            cav_c = zb + GASKET_T + (COVER_T - WALL - 0.002) / 2
            inner = box(coll, "cam_cover_cavity", (COVER_W - 2 * WALL, COVER_H - 2 * WALL, cav_len),
                        (x, Y_TAPPET, sgn * cav_c), ST, bevel=0.0)
            cut(outer, inner)
            m = (COVER_W * COVER_H * COVER_T - (COVER_W - 2 * WALL) * (COVER_H - 2 * WALL) * (COVER_T - WALL)) * RHO_CAST
            HW._mark(outer, "cam_cover", COVER_PN, m)
            made.append(outer)
            # болты: четыре в углах фланца; пятый — центральный на первой крышке ряда
            zh = sgn * (zb + GASKET_T + COVER_T + BOLT_H / 2)
            spots = [(x - COVER_W / 2 + 0.010, Y_TAPPET - COVER_H / 2 + 0.010), (x + COVER_W / 2 - 0.010, Y_TAPPET - COVER_H / 2 + 0.010),
                     (x - COVER_W / 2 + 0.010, Y_TAPPET + COVER_H / 2 - 0.010), (x + COVER_W / 2 - 0.010, Y_TAPPET + COVER_H / 2 - 0.010)]
            if i == 0 and sgn == 1 and n_extra_bolt:
                spots.append((x, Y_TAPPET))
            for bx, by in spots:
                # головка — шестигранник (6 граней) вдоль оси z; масса — полного болта M10 (стержень r = 0,005)
                h = cyl(coll, "cover_bolt", BOLT_R, BOLT_H, (bx, by, zh), ST, 'z', 6, 0.0)
                HW._mark(h, "cover_bolt", BOLT_PN, math.pi * 0.005 * 0.005 * BOLT_L * 7850.0 * 0.83)
                made.append(h)
        for o in made:
            o.matrix_world = rot @ o.matrix_world
    return coll
