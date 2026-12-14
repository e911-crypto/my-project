"""Поддон двигателя SAA12V140E-3 — каталог A2110-009001 «Engine Oil Pan (Oil Pan)» (рисунок 43).

Состав по каталогу (сверка check_node.py, 119 объектов): поддон 6215-21-5210 ×1; плита под картером
6215-21-5121 ×1; планки 6215-21-5130 ×1 и 6215-21-5140 ×2; прокладки 6215-21-5811 ×1 и 6215-21-5820 ×1;
болты 01010-81025 ×26 (поз. 7) с шайбами 01643-31032 ×26 (поз. 8); болты 01010-81035 ×40 (поз. 9);
болты 01435-01020 ×2 (поз. 10); пробки 02720-41616 ×4 (поз. 11); крышка 6215-21-5160 ×1 (поз. 12);
болты 01010-81025 ×2 (поз. 13) с шайбами 01643-31032 ×2 (поз. 14); клапанный узел: корпус (без номера),
клапан 6693-22-5620, пробка 07040-02412, штифт 04020-00514, кольцо 07000-73028; болты 01010-81025 ×2 и шайбы
01643-31032 ×2 (поз. 20, 21).

Стыковка: плоскость нижних граней крышек коренных подшипников блока — y = −0,18 м (hd785_block.py: крышки
y −0,18…−0,10). Под крышками по порядку сверху вниз: прокладка 6215-21-5811, плита 6215-21-5121,
прокладка 6215-21-5820; фланец поддона — ниже (y −0,190…−0,196). Планки 6215-21-5130 и 6215-21-5140 подвешены
к нижней прокладке внутри поддона. Крепёж — по периметру фланца, головки снаружи под фланцем (ОЦЕНКА: направление
затяжки на рисунке не показано, принято по общей схеме поддонов).

ОЦЕНКА (по рисунку, масштаб: длина картера 1,22 м): размеры поддона 1,15 × 0,22 × 0,23 м; толщина листа 6 мм;
диаметры и длины крепежа, пробок и клапана. Места пробок 11, крышки 12 и клапанного узла 15–21 — ОЦЕНКА по рисунку.
Хвостовики болтов в картере не моделируются (резьба в отливке); массы — полных крепёжных деталей.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

FIG = "A2110-009001"
STEEL_RHO, RUBBER_RHO = 7850.0, 1150.0
Y_CAP = -0.18                   # низ крышек коренных подшипников (hd785_block.py)
# поддон: внешние размеры, толщина листа, верх фланца
LO_X, LO_Z, LO_H, T = 1.15, 0.23, 0.22, 0.006
Y_FL = -0.190                   # верх фланца (ниже прокладки 6215-21-5820)
FL_X, FL_Z, FL_T = 1.22, 0.33, 0.006   # фланец: наружный размер
Y_BOT = Y_FL - LO_H             # низ поддона
# положения периметра крепежа (середина поля фланца между стенкой и краем)
PX, PZ = (LO_X / 2 + FL_X / 2) / 2, (LO_Z / 2 + FL_Z / 2) / 2    # середина поля фланца (x, z): 0,5925 и 0,14
N_PERIM = 68                    # по периметру: болты 7 (26), болты 10 (2, торцы), болты 9 (40)


def _perimeter(n, ax, az):
    """n точек, равномерно по прямоугольнику с полуосями ax, az (по периметру, от угла (ax, -az))."""
    segs = [((ax, -az), (ax, az)), ((ax, az), (-ax, az)), ((-ax, az), (-ax, -az)), ((-ax, -az), (ax, -az))]
    lens = [math.dist(a, b) for a, b in segs]
    total = sum(lens)
    out = []
    for k in range(n):
        s = total * k / n
        for (a, b), L in zip(segs, lens):
            if s <= L + 1e-12:
                t = s / L if L else 0.0
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                break
            s -= L
    return out


def _shell_mass():
    outer = LO_X * LO_Z * LO_H
    inner = (LO_X - 2 * T) * (LO_Z - 2 * T) * (LO_H - T)
    return (outer - inner) * STEEL_RHO + (FL_X * FL_Z - (LO_X - 2 * T) * (LO_Z - 2 * T)) * FL_T * STEEL_RHO


def _bolt(coll, name, pn, x, y, z, axis, length, rr, mat, mass):
    o = cyl(coll, name, rr, length, (x, y, z), mat, axis, 6, 0.0)
    return HW._mark(o, name, pn, mass)


def build_pan(coll, M):
    ST, RB, BK = M["steel"], M["rubber"], M["black"]
    HW._fig(FIG)
    # --- прокладки и плита под картером (верхняя часть стыка)
    g5 = box(coll, "gasket_upper", (1.20, 0.002, 0.30), (0.0, Y_CAP - 0.001, 0.0), RB, bevel=0.001)
    HW._mark(g5, "gasket_upper", "6215-21-5811", 1.20 * 0.002 * 0.30 * RUBBER_RHO)
    pl = box(coll, "plate_under", (1.16, 0.006, 0.26), (0.0, Y_CAP - 0.005, 0.0), ST, bevel=0.001)
    HW._mark(pl, "plate_under", "6215-21-5121", 1.16 * 0.006 * 0.26 * STEEL_RHO)
    g6 = box(coll, "gasket_lower", (1.14, 0.002, 0.24), (0.0, Y_FL + 0.001, 0.0), RB, bevel=0.001)
    HW._mark(g6, "gasket_lower", "6215-21-5820", 1.14 * 0.002 * 0.24 * RUBBER_RHO)
    # --- планки внутри поддона (подвешены к нижней прокладке; касаются её)
    yb = Y_FL - 0.005
    b3 = box(coll, "plate_strap", (0.20, 0.010, 0.04), (0.0, yb, 0.0), ST, bevel=0.001)
    HW._mark(b3, "plate_strap", "6215-21-5130", 0.20 * 0.010 * 0.04 * STEEL_RHO)
    for sx in (-1, 1):
        b4 = box(coll, "plate_strap", (0.12, 0.010, 0.04), (sx * 0.25, yb, 0.0), ST, bevel=0.001)
        HW._mark(b4, "plate_strap", "6215-21-5140", 0.12 * 0.010 * 0.04 * STEEL_RHO)
    # --- поддон: оболочка (открыта сверху) и фланец
    body = box(coll, "pan_body", (LO_X, LO_H, LO_Z), (0.0, Y_BOT + LO_H / 2, 0.0), ST, bevel=0.004)
    inner = box(coll, "pan_inner", (LO_X - 2 * T, LO_H - T + 0.02, LO_Z - 2 * T),
                (0.0, (Y_BOT + T + Y_FL + 0.02) / 2, 0.0), ST, bevel=0.0)
    cut(body, inner)
    fl = box(coll, "pan_flange", (FL_X, FL_T, FL_Z), (0.0, Y_FL - FL_T / 2, 0.0), ST, bevel=0.001)
    fl_open = box(coll, "pan_flange_open", (LO_X - 2 * T, FL_T + 0.02, LO_Z - 2 * T), (0.0, Y_FL - FL_T / 2, 0.0), ST, bevel=0.0)
    cut(fl, fl_open)
    pan = join(coll, "pan", [body, fl])
    HW._mark(pan, "pan", "6215-21-5210", _shell_mass())
    # --- болты 7 (26) с шайбами 8 и болты 9 (40) — по периметру фланца, головки под фланцем
    spots = _perimeter(N_PERIM, PX, PZ)
    y_head_top = Y_FL - FL_T           # низ фланца
    for k, (x, z) in enumerate(spots[:26]):
        w = cyl(coll, "washer_pan", 0.0105, 0.002, (x, y_head_top - 0.001, z), ST, 'y', 16, 0.0)
        cut(w, cyl(coll, "washer_pan_hole", 0.0055, 0.01, (x, y_head_top - 0.001, z), ST, 'y', 12, 0.0))
        HW._mark(w, "washer_pan", "01643-31032", math.pi * (0.0105 ** 2 - 0.0055 ** 2) * 0.002 * STEEL_RHO)
        _bolt(coll, "bolt_pan", "01010-81025", x, y_head_top - 0.002 - 0.0035, z, 'y', 0.007, 0.0085, ST,
              math.pi * 0.005 ** 2 * 0.025 * STEEL_RHO * 0.83)
    for (x, z) in spots[28:]:
        _bolt(coll, "bolt_pan", "01010-81035", x, y_head_top - 0.004, z, 'y', 0.008, 0.0085, ST,
              math.pi * 0.005 ** 2 * 0.035 * STEEL_RHO * 0.83)
    for (x, z) in spots[26:28]:
        _bolt(coll, "bolt_pan_end", "01435-01020", x, y_head_top - 0.004, z, 'y', 0.008, 0.0085, ST,
              math.pi * 0.004 ** 2 * 0.020 * STEEL_RHO * 0.83)
    # --- пробки (4) на боковых стенках, по две с каждой стороны
    for sx in (-1, 1):
        for sz in (-1, 1):
            pg = cyl(coll, "plug_pan", 0.011, 0.012, (sx * 0.35, -0.25, sz * (LO_Z / 2 + 0.006)), BK, 'z', 12, 0.0)
            HW._mark(pg, "plug_pan", "02720-41616", math.pi * 0.011 ** 2 * 0.012 * STEEL_RHO * 0.5)
    # --- крышка на торце (6215-21-5160) и два болта с шайбами
    cov = box(coll, "cover_pan", (0.006, 0.08, 0.10), (LO_X / 2 + 0.003, -0.28, 0.0), ST, bevel=0.002)
    HW._mark(cov, "cover_pan", "6215-21-5160", 0.006 * 0.08 * 0.10 * STEEL_RHO)
    for dz in (-0.03, 0.03):
        wx = LO_X / 2 + 0.006
        w = cyl(coll, "washer_cover", 0.0105, 0.002, (wx + 0.001, -0.28 + 0.0, dz), ST, 'x', 16, 0.0)
        cut(w, cyl(coll, "washer_cover_hole", 0.0055, 0.01, (wx + 0.001, -0.28, dz), ST, 'x', 12, 0.0))
        HW._mark(w, "washer_cover", "01643-31032", math.pi * (0.0105 ** 2 - 0.0055 ** 2) * 0.002 * STEEL_RHO)
        _bolt(coll, "bolt_cover", "01010-81025", wx + 0.005, -0.28, dz, 'x', 0.006, 0.0085, ST,
              math.pi * 0.005 ** 2 * 0.025 * STEEL_RHO * 0.83)
    # --- клапанный узел (сбоку, у нижней кромки): корпус, клапан, пробка, штифт, кольцо, два болта с шайбами
    vx, vy, vz0 = 0.35, -0.36, LO_Z / 2          # vz0 — наружная грань стенки поддона (z)
    vb = vz0 + 0.002                              # основание корпуса клапана (над кольцом)
    body_v = cyl(coll, "valve_body", 0.018, 0.030, (vx, vy, vb + 0.015), BK, 'z', 24, 0.0)
    cut(body_v, cyl(coll, "valve_body_hole", 0.006, 0.05, (vx, vy, vb + 0.015), BK, 'z', 16, 0.0))
    HW._mark(body_v, "(без номера) Body", "(без номера) Body", math.pi * 0.018 ** 2 * 0.030 * 2700.0 * 0.5)
    valve = cyl(coll, "valve_spool", 0.005, 0.025, (vx, vy, vb + 0.0125), BK, 'z', 16, 0.0)
    HW._mark(valve, "valve_spool", "6693-22-5620", math.pi * 0.005 ** 2 * 0.025 * STEEL_RHO)
    plug_v = cyl(coll, "valve_plug", 0.009, 0.008, (vx, vy, vb + 0.034), ST, 'z', 6, 0.0)
    HW._mark(plug_v, "valve_plug", "07040-02412", math.pi * 0.009 ** 2 * 0.008 * STEEL_RHO * 0.83)
    dowel = cyl(coll, "valve_dowel", 0.0045, 0.010, (vx + 0.03, vy, vz0 + 0.005), ST, 'z', 12, 0.0)
    HW._mark(dowel, "valve_dowel", "04020-00514", math.pi * 0.0045 ** 2 * 0.010 * STEEL_RHO)
    oring = cyl(coll, "valve_oring", 0.0165, 0.002, (vx, vy, vz0 + 0.001), RB, 'z', 24, 0.0)
    cut(oring, cyl(coll, "valve_oring_hole", 0.0075, 0.01, (vx, vy, vz0 + 0.001), RB, 'z', 16, 0.0))
    HW._mark(oring, "valve_oring", "07000-73028", math.pi * (0.0165 ** 2 - 0.0075 ** 2) * 0.002 * RUBBER_RHO)
    for dy in (-0.03, 0.03):
        # крепёж корпуса — в стенку поддона, шайба и головка стоят на её наружной грани (опора — стенка)
        w = cyl(coll, "washer_valve", 0.0105, 0.002, (vx, vy + dy, vz0 + 0.001), ST, 'z', 16, 0.0)
        cut(w, cyl(coll, "washer_valve_hole", 0.0055, 0.01, (vx, vy + dy, vz0 + 0.001), ST, 'z', 12, 0.0))
        HW._mark(w, "washer_valve", "01643-31032", math.pi * (0.0105 ** 2 - 0.0055 ** 2) * 0.002 * STEEL_RHO)
        _bolt(coll, "bolt_valve", "01010-81025", vx, vy + dy, vz0 + 0.002 + 0.0035, 'z', 0.007, 0.0085, ST,
              math.pi * 0.005 ** 2 * 0.025 * STEEL_RHO * 0.83)
    return coll
