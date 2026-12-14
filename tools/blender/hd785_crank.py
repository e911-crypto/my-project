"""Коленчатый вал двигателя SAA12V140E-3 — каталог A2310-001001 «Crankshaft Assembly» (рисунок 59).

Состав по каталогу (стандартные размеры, сверка check_node.py): коленвал (без номера, поз. 1), шестерня коленвала
6215-31-1140 ×1 (поз. 2), шпонка 04010-00728 ×1 (поз. 3), вкладыши коренные верхние — по 6 (поз. 4) и 1 (№4),
коренные нижние — по 6 (поз. 5) и 1 (№4), упорные вкладыши 3 (поз. 8). Ремонтные (undersize 0,25–1,00 мм) варианты
вкладышей — альтернативы, в модели не строятся (skip узла). Заголовки сборок (6219-31-1100, 6215-21-8000, 6215-21-8011,
6215-21-8021, 6215-21-8050) — не детали.

Расположение — по рисунку 59 и схеме блока: ось вала — ось X (Godot), 7 коренных шеек с шагом 0,17 м (как у крышек
коренных подшипников блока), 6 шатунных шеек между ними, щёки (противовесы не моделируются). Шестерня и шпонка — на
переднем конце вала (за передним корпусом). Вкладыши — полукольца: верхние (y ≥ 0) в постели блока, нижние (y < 0) в крышках.

ОЦЕНКА (масштаб: диаметр расточки 0,140 м): коренная шейка Ø100 мм, шатунная Ø80 мм, толщина вкладыша 3 мм, толщина
упорного вкладыша 3 мм, ширина вкладыша 35 мм; шестерня — 60 зубьев, модуль 0,004 м (число зубьев на рисунке не
считается, оценка). Постелей и картера, опирающих вкладыши, в блоке нет: картер в модели сплошной — стык вкладышей с
блоком не проверяется (отмечено в отчёте). Массы — объёма × плотность стали.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import mlib  # noqa: E402
import hd785_wheel as HW  # noqa: E402

FIG = "A2310-001001"
STEEL_RHO = 7850.0
PITCH = 0.17
MAIN_X = [(j - 3) * PITCH for j in range(7)]           # 7 коренных шеек: x = −0,51 … +0,51
PIN_X = [(MAIN_X[j] + MAIN_X[j + 1]) / 2 for j in range(6)]   # 6 шатунных шеек между коренными
R_MAIN, R_PIN, R_CRANK = 0.050, 0.040, 0.080           # радиусы шеек и кривошипа (ОЦЕНКА)
R_SHELL_OUT = R_MAIN + 0.003                           # вкладыш: толщина 3 мм
SHELL_W = 0.035
X_NOSE = -0.70                                         # шестерня за передним корпусом (ОЦЕНКА)
GEAR_N, GEAR_M = 60, 0.004
TWO_PI = 2 * math.pi


def _cylm(r, h):
    return math.pi * r * r * h * STEEL_RHO


def _c_prism(coll, name, pn, x0, x1, ro, ri, a0, a1, mat, mass):
    """Призма с C-образным сечением (полукольцо): внешняя дуга a0→a1 и внутренняя дуга a1→a0, в плоскости (y, z).
    y = r·cos(a), z = r·sin(a): верхние вкладыши — a ∈ [−π/2, π/2] (y ≥ 0)."""
    n = 16
    outer = [(ro * math.cos(a0 + (a1 - a0) * i / n), ro * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    inner = [(ri * math.cos(a1 - (a1 - a0) * i / n), ri * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)]
    poly = outer + inner
    bm = bmesh.new()
    V0 = [bm.verts.new(Vector((x0, y, z))) for y, z in poly]
    V1 = [bm.verts.new(Vector((x1, y, z))) for y, z in poly]
    m = len(poly)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((V0[i], V0[j], V1[j], V1[i]))
    try:
        bm.faces.new(V0)
        bm.faces.new(list(reversed(V1)))
    except ValueError:
        pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mlib._finish(mlib._mesh_obj(name, bm), coll, mat, 0, smooth_angle=30)
    return HW._mark(obj, name, pn, mass)


def build_crank(coll, M):
    ST = M["steel"]
    HW._fig(FIG)
    # --- коленвал (без номера): коренные шейки, шатунные шейки, щёки; одна деталь каталога
    parts = []
    x_end = MAIN_X[-1] + 0.12
    for x in MAIN_X:
        parts.append(cyl(coll, "crank_main", R_MAIN, 0.10, (x, 0.0, 0.0), ST, 'x', 32, 0.0))
    for j, x in enumerate(PIN_X):
        a = (j % 2) * math.pi                             # шатунные шейки в двух плоскостях (ОЦЕНКА)
        y, z = R_CRANK * math.cos(a), R_CRANK * math.sin(a)
        parts.append(cyl(coll, "crank_pin", R_PIN, 0.08, (x, y, z), ST, 'x', 32, 0.0))
        web = box(coll, "crank_web", (0.03, 0.20, 0.10), (x, y / 2, z / 2), ST, bevel=0.003)
        parts.append(web)
    parts.append(cyl(coll, "crank_nose", 0.060, 0.18, ((X_NOSE + MAIN_X[0] - 0.10) / 2, 0.0, 0.0), ST, 'x', 32, 0.0))
    crank = join(coll, "(без номера) Crankshaft", parts)
    m_crank = (len(MAIN_X) * _cylm(R_MAIN, 0.10) + len(PIN_X) * _cylm(R_PIN, 0.08)
               + len(PIN_X) * 0.03 * 0.20 * 0.10 * STEEL_RHO + _cylm(0.060, 0.18))   # шейки, щёки, носок — по объёму
    HW._mark(crank, "(без номера) Crankshaft", "(без номера) Crankshaft", m_crank)
    # --- шестерня коленвала (60 зубьев, профиль как у колёс редуктора) на переднем конце
    rp = GEAR_N * GEAR_M / 2
    outer = HW._gear_profile(GEAR_N, rp, GEAR_M, internal=False)
    gear = HW._ring_prism(coll, M, "crank_gear", "6215-31-1140", outer, HW._circle(0.060, 48),
                          X_NOSE, X_NOSE + 0.045, cy=0.0, cz=0.0, mat=ST)
    # --- шпонка в пазу носка
    key = box(coll, "crank_key", (0.040, 0.010, 0.010), (X_NOSE + 0.020, 0.060, 0.0), ST, bevel=0.0005)
    HW._mark(key, "crank_key", "04010-00728", 0.040 * 0.010 * 0.010 * STEEL_RHO)
    # --- коренные вкладыши: по 6 верхних и 6 нижних (без центрального), центральный №4 — 1 верхний и 1 нижний
    mains_wo4 = [j for j in range(7) if j != 3]
    for j in mains_wo4:
        x = MAIN_X[j]
        _c_prism(coll, "main_shell_upper", "(без номера) Metal,Upper, Standard", x - SHELL_W / 2, x + SHELL_W / 2,
                 R_SHELL_OUT, R_MAIN, -math.pi / 2, math.pi / 2, ST, _shell_mass(R_SHELL_OUT, R_MAIN, SHELL_W))
        _c_prism(coll, "main_shell_lower", "(без номера) Metal,Lower, Standard", x - SHELL_W / 2, x + SHELL_W / 2,
                 R_SHELL_OUT, R_MAIN, math.pi / 2, 3 * math.pi / 2, ST, _shell_mass(R_SHELL_OUT, R_MAIN, SHELL_W))
    x4 = MAIN_X[3]
    _c_prism(coll, "main4_shell_upper", "(без номера) Metal,Upper, Standard", x4 - SHELL_W / 2, x4 + SHELL_W / 2,
             R_SHELL_OUT, R_MAIN, -math.pi / 2, math.pi / 2, ST, _shell_mass(R_SHELL_OUT, R_MAIN, SHELL_W))
    _c_prism(coll, "main4_shell_lower", "(без номера) Metal,Lower, Standard", x4 - SHELL_W / 2, x4 + SHELL_W / 2,
             R_SHELL_OUT, R_MAIN, math.pi / 2, 3 * math.pi / 2, ST, _shell_mass(R_SHELL_OUT, R_MAIN, SHELL_W))
    # --- упорные вкладыши (3) по бокам коренной шейки №4: два верхних и один нижний (ОЦЕНКА расположения)
    tw = 0.003
    for xt, (a0, a1), in ((x4 - SHELL_W / 2 - tw, (-math.pi / 2, math.pi / 2)), (x4 + SHELL_W / 2, (-math.pi / 2, math.pi / 2)),
                          (x4 + SHELL_W / 2 + tw, (math.pi / 2, 3 * math.pi / 2))):
        _c_prism(coll, "thrust_shell", "(без номера) Metal,Standard", xt, xt + tw, R_SHELL_OUT + 0.012, R_MAIN, a0, a1, ST,
                 _shell_mass(R_SHELL_OUT + 0.012, R_MAIN, tw))
    return coll


def _shell_mass(ro, ri, w):
    return math.pi * (ro * ro - ri * ri) * w * 0.5 * STEEL_RHO
