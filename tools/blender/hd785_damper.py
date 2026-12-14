"""Гаситель колебаний коленвала и шкив привода двигателя SAA12V140E-3 — каталоги A2330-001001 «Vibration Damper» (рисунок 60)
и A2370-001001 «Crank Pulley» (рисунок 62).

Состав по каталогу (сверка check_node.py): гаситель 6215-31-8200 ×1 (поз. 1), болты 01010-81235 ×12 (поз. 2),
шайбы 01643-31232 ×12 (поз. 3), штифт 04020-01024 ×1 (поз. 4); шкив 6215-31-1530 ×1 (поз. 1), болты 6162-33-5321 ×6 (поз. 2),
штифт 04020-01024 ×1 (поз. 3).

Расположение — по рисункам 60 и 62: гаситель насажен на носок коленвала, стоит на наружной грани корпуса шестерён
(x = X_NOSE = −0,779 м, та же плоскость, что у картера шестерён); болты его ступицы идут от носка, головки — на передней
грани гасителя по окружности r = 0,06 м. Шкив — на передней грани гасителя, кольцом вокруг ступицы, крепится шестью
болтами на окружности r = 0,10 м.

ОЦЕНКА (по рисунку и масштабу, диаметр расточки 0,140 м): диаметр гасителя 0,24 м, толщина 0,07 м, ступица Ø80 мм;
шкив Ø0,28 м, толщина 0,04 м; диаметры и длины крепежа; конкретное расположение штифтов.
Хвостовики болтов в ступице не моделируются; массы — полных деталей.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

FIG_DAMPER, FIG_PULLEY = "A2330-001001", "A2370-001001"
X_NOSE = -0.779                   # наружная грань корпуса шестерён (опора гасителя), ОЦЕНКА
T_DAMP = 0.070                    # толщина гасителя
R_DAMP, R_HUB = 0.175, 0.040      # наружный радиус гасителя и радиус ступицы: подобран под «шкив и демпфер в сборе 75 кг» (мануал, стр. 1689)
R_BOLT_D = 0.060                  # окружность болтов ступицы
N_BOLT_D = 12
T_PULL = 0.040                    # толщина шкива
R_PULL_IN, R_PULL_OUT = 0.075, 0.175  # наружный радиус шкива — из суммы «шкив и демпфер 75 кг» (мануал, стр. 1689)
R_BOLT_P = 0.100
N_BOLT_P = 6
STEEL_RHO = 7850.0


def _cylm(r, h, hexa=False):
    return math.pi * r * r * h * STEEL_RHO * (0.83 if hexa else 1.0)


def build_damper(coll, M):
    """Гаситель: ступица с диском. Спереди (x меньше) — головки болтов с шайбами, сзади — опора на корпус."""
    ST = M["steel"]
    HW._fig(FIG_DAMPER)
    x1 = X_NOSE                     # задняя грань (к корпусу)
    x0 = X_NOSE - T_DAMP            # передняя грань
    HW._ring_prism(coll, M, "damper_body", "6215-31-8200", HW._circle(R_DAMP, 96), HW._circle(R_HUB, 48), x0, x1,
                   cy=0.0, cz=0.0, mat=ST)
    for k in range(N_BOLT_D):
        a = 2 * math.pi * k / N_BOLT_D
        y, z = R_BOLT_D * math.cos(a), R_BOLT_D * math.sin(a)
        w = cyl(coll, "damper_washer", 0.0105, 0.002, (x0 - 0.001, y, z), ST, 'x', 16, 0.0)
        cut(w, cyl(coll, "damper_washer_hole", 0.0055, 0.01, (x0 - 0.001, y, z), ST, 'x', 12, 0.0))
        HW._mark(w, "damper_washer", "01643-31232", math.pi * (0.0105 ** 2 - 0.0055 ** 2) * 0.002 * STEEL_RHO)
        b = cyl(coll, "damper_bolt", 0.0085, 0.0075, (x0 - 0.002 - 0.00375, y, z), ST, 'x', 6, 0.0)
        HW._mark(b, "damper_bolt", "01010-81235", _cylm(0.006, 0.035, hexa=True))
    a = math.pi / N_BOLT_D
    pin = cyl(coll, "damper_pin", 0.0045, 0.012, (x0 + 0.006, R_BOLT_D * math.cos(a), R_BOLT_D * math.sin(a)), ST, 'x', 12, 0.0)
    HW._mark(pin, "damper_pin", "04020-01024", _cylm(0.0045, 0.012))
    return coll


def build_pulley(coll, M):
    """Шкив: кольцо на передней грани гасителя; крепится шестью болтами на окружности r = 0,10 м."""
    ST = M["steel"]
    HW._fig(FIG_PULLEY)
    x1 = X_NOSE - T_DAMP            # задняя грань шкива — на передней грани гасителя
    x0 = x1 - T_PULL                # передняя грань шкива (наружу, к −x)
    HW._ring_prism(coll, M, "pulley_body", "6215-31-1530", HW._circle(R_PULL_OUT, 96), HW._circle(R_PULL_IN, 48), x0, x1,
                   cy=0.0, cz=0.0, mat=ST)
    for k in range(N_BOLT_P):
        a = 2 * math.pi * k / N_BOLT_P + math.pi / N_BOLT_P
        y, z = R_BOLT_P * math.cos(a), R_BOLT_P * math.sin(a)
        b = cyl(coll, "pulley_bolt", 0.0085, 0.008, (x0 - 0.004, y, z), ST, 'x', 6, 0.0)
        HW._mark(b, "pulley_bolt", "6162-33-5321", _cylm(0.005, 0.030, hexa=True))
    pin = cyl(coll, "pulley_pin", 0.0045, 0.010, (x0 + 0.005, R_PULL_IN + 0.02, 0.0), ST, 'x', 12, 0.0)
    HW._mark(pin, "pulley_pin", "04020-01024", _cylm(0.0045, 0.010))
    return coll
