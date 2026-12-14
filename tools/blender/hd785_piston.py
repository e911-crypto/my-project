"""Поршни, пальцы и шатуны двигателя SAA12V140E-3 — каталог A2350-001001 «Piston and Connecting Rod» (рисунок 61).

Состав по каталогу (сверка check_node.py, 264 объекта на 12 цилиндров): поршень 6219-31-2110 ×12 (поз. 1), палец
6211-31-2410 ×12 (поз. 2), стопорное кольцо 04065-05220 ×24 (поз. 3), поршневые кольца верхнее / второе / маслосъёмное
(без номера) по 12 (поз. 4–6); шатун правый 6215-31-3110 ×6 (поз. 7) с крышкой (без номера, поз. 8), втулкой 6261-31-3140
(поз. 9), болтами 6215-31-3310 ×4 (поз. 10), штифтами 02400-10413 ×2 (поз. 11), шайбами 6215-31-3330 ×4 (поз. 12);
шатун левый (без номера, поз. 13) ×6 с крышкой (поз. 14), втулкой 6261-31-3140, болтами, штифтами, шайбами (поз. 15–18);
вкладыши нижней головки «Metal, Standard» по 2 на шатун (поз. 19). Заголовки сборок и ремонтные размеры — в skip узла.

Расположение — по схеме блока: правый ряд (sgn = +1) — 6 шатунов правых, левый ряд (sgn = −1) — левых; каждый поршень
в своей расточке (гильза 0,063 м — поршень 0,062 м). Ось поршневого пальца — ось X, поршень движется по оси цилиндра.

ОЦЕНКА: ход поршня 0,19 м (радиус кривошипа 0,095 м), длина шатуна 0,525 м — подобрана так, чтобы поршень в ВМТ
был на высоте 0,62 м от оси коленвала (верх блока 0,75 м), по каталогу размеров нет. Все шатуны в одном положении
кривошипа (ВМТ) — упрощение. Размеры колец, пальцев, крышек и болтов — оценка по масштабу (Ø расточки 0,140 м).
Картер блока в модели сплошной: шатуны внутри него — пересечение с блоком, отмечено в отчёте.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_crank as HCR  # noqa: E402
from mathutils import Matrix  # noqa: E402

FIG = "A2350-001001"
STEEL_RHO, RUBBER_RHO = 7850.0, 1150.0
R_CRANK = 0.095                     # радиус кривошипа (ход 0,19 м), ОЦЕНКА
L_ROD = 0.525                       # длина шатуна, ОЦЕНКА
Y_PP = R_CRANK + L_ROD              # высота оси пальца в ВМТ (0,62 м от оси коленвала)
R_PISTON = 0.062                    # поршень: радиус (гильза 0,063)
H_PISTON = 0.120                    # высота поршня, ОЦЕНКА
Y_CROWN = Y_PP + 0.060              # верх поршня (днище)
R_PIN, L_PIN = 0.016, 0.126         # палец: радиус и длина (концы входят в стопорные кольца)
R_BIG = 0.047                       # головка шатуна (внешний радиус), ОЦЕНКА
R_BIG_IN = 0.0435                   # внутренний радиус постели головки (вкладыш 3,5 мм внутри неё)
W_BIG = 0.030                       # ширина головки
X_CAP_OFF = 0.0                     # крышка — на той же оси
TOP_BANK = "bank"


def _cylm(r, h, rho=STEEL_RHO):
    return math.pi * r * r * h * rho


def _ring_y(coll, name, pn, ro, ri, h, x, y, z, mat, rho=STEEL_RHO, axis='y'):
    o = cyl(coll, name, ro, h, (x, y, z), mat, axis, 32, 0.0)
    cut(o, cyl(coll, name + "_hole", ri, h + 0.02, (x, y, z), mat, axis, 24, 0.0))
    return HW._mark(o, name, pn, math.pi * (ro * ro - ri * ri) * h * rho)


def _part(coll, name, pn, r, h, x, y, z, axis, mat, mass, seg=24):
    o = cyl(coll, name, r, h, (x, y, z), mat, axis, seg, 0.0)
    return HW._mark(o, name, pn, mass)


def _bank_objects(coll, M, sgn, rh):
    """Шесть цилиндров одного ряда: поршни, пальцы, кольца, шатуны. rh = True — правый ряд (шатуны 'R.H'), иначе 'L.H'."""
    ST, RB = M["steel"], M["rubber"]
    made = []
    rod_pn = "6215-31-3110" if rh else None
    rod_name = "Rod, Connecting,R.H." if rh else "Rod, Connecting,L.H."
    cap_name = "Cap,R.H." if rh else "Cap"
    for i in range(HB.NBANK):
        x = (i - (HB.NBANK - 1) / 2.0) * HB.PITCH
        # поршень и палец (палец — ось X, в бобышках поршня)
        pst = _part(coll, "piston", "6219-31-2110", R_PISTON, H_PISTON, x, Y_CROWN - H_PISTON / 2, 0.0, 'y', ST,
                    _cylm(R_PISTON, H_PISTON))
        cut(pst, cyl(coll, "piston_pin_hole", 0.022, 0.2, (x, Y_PP, 0.0), ST, 'x', 24, 0.0))   # расточка под втулку пальца
        cut(pst, cyl(coll, "piston_rod_channel", 0.030, 0.070, (x, Y_PP - 0.035, 0.0), ST, 'y', 24, 0.0))   # канал под шатун
        made.append(pst)
        pin = _part(coll, "piston_pin", "6211-31-2410", R_PIN, L_PIN, x, Y_PP, 0.0, 'x', ST, _cylm(R_PIN, L_PIN))
        made.append(pin)
        for sx in (-1, 1):                                   # стопорные кольца у торцов пальца
            made.append(_ring_y(coll, "snap_ring", "04065-05220", 0.0200, 0.0160, 0.002, x + sx * (L_PIN / 2 + 0.0015), Y_PP, 0.0, ST, axis='x'))
        for gy, pn_nm, name in ((Y_CROWN - 0.005, "(без номера) Ring, Top", "ring_top"),
                                (Y_CROWN - 0.020, "(без номера) Ring, Second", "ring_second"),
                                (Y_CROWN - 0.035, "(без номера) Ring, Oil", "ring_oil")):
            made.append(_ring_y(coll, name, pn_nm, R_PISTON + 0.0008, R_PISTON, 0.003, x, gy, 0.0, RB, RUBBER_RHO))
        # шатун: стержень от кривошипа до пальца; головка у кривошипной шейки; крышка; втулка в поршневой головке
        y_bot, y_top = R_CRANK + R_BIG, Y_PP - 0.022          # стержень: от наружного радиуса головки до втулки пальца
        rod = _part(coll, "rod", rod_pn or "(без номера) " + rod_name, 0.020, y_top - y_bot, x, (y_bot + y_top) / 2, 0.0, 'y', ST,
                    _cylm(0.020, y_top - y_bot))
        made.append(rod)
        xb = x + (-0.035 if rh else 0.035)                  # два шатуна на одной шейке — рядом по оси X
        big = _ring_y(coll, "rod_big_end", "(без номера) " + cap_name, R_BIG, R_BIG_IN, W_BIG, xb, R_CRANK, 0.0, ST, axis='x')
        made.append(big)
        bush = _ring_y(coll, "rod_bushing", "6261-31-3140", 0.022, R_PIN, L_PIN * 0.98, x, Y_PP, 0.0, ST, axis='x')
        made.append(bush)
        # вкладыши нижней головки: два полукольца (половины постели) вокруг кривошипной шейки
        for a0, a1 in ((0.0, math.pi), (math.pi, 2 * math.pi)):
            sh = HCR._c_prism(coll, "rod_metal", "(без номера) Metal,Standard", xb - W_BIG * 0.45, xb + W_BIG * 0.45,
                              R_BIG_IN, R_PIN, a0, a1, ST, _cylm(R_BIG_IN, W_BIG * 0.9) * 0.5)
            sh.matrix_world = Matrix.Translation((0.0, R_CRANK, 0.0)) @ sh.matrix_world
            made.append(sh)
        # болты крышки (4), штифты (2), шайбы (4) — по периметру головки
        for k, (bx, bz) in enumerate(((0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0))):
            ang = math.radians((60, 110, 160, 200)[k])        # вне сектора стержня (±35°) и соседнего ряда
            yy = R_CRANK + (R_BIG + 0.0095) * math.cos(ang)      # шайба (r 9,5 мм) касается головки
            zz = (R_BIG + 0.0095) * math.sin(ang)
            made.append(_part(coll, "rod_bolt", "6215-31-3310", 0.0055, 0.030, xb, yy, zz, 'x', ST,
                              _cylm(0.005, 0.030)))
            made.append(_ring_y(coll, "rod_washer", "6215-31-3330", 0.0095, 0.0055, 0.002, xb, yy, zz, ST,
                                axis='x'))
        for k in range(2):
            ang = math.radians((85, 180)[k])                  # штифты — вне сектора стержня и соседнего ряда
            yy = R_CRANK + (R_BIG + 0.0045) * math.cos(ang)      # штифт касается головки
            zz = (R_BIG + 0.0045) * math.sin(ang)
            made.append(_part(coll, "rod_dowel", "02400-10413", 0.0045, 0.010, xb + 0.006 * (k - 0.5), yy, zz, 'x', ST,
                              _cylm(0.0045, 0.010)))
    # поворот ряда (как у головок и крышек)
    rot = Matrix.Rotation(sgn * HB.ALPHA, 4, 'X')
    for o in made:
        o.matrix_world = rot @ o.matrix_world
    return made


def build_piston(coll, M):
    HW._fig(FIG)
    _bank_objects(coll, M, +1, True)      # правый ряд
    _bank_objects(coll, M, -1, False)     # левый ряд
    return coll
