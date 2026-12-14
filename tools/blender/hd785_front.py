"""Передняя крышка и корпус шестерён привода двигателя KOMATSU SAA12V140E-3 (HD785-7).

Каталог LinkOne: A2040-002001 (Front Cover, 8 строк) и A2041-003001 (Front Gear Train Case, 27 строк) [К].
Ось коленвала — X; передний торец картера — x = −0,61 м (см. hd785_block.py: картер ±0,61 м по X).
ОЦЕНКИ (нет данных в источниках): размеры крышки и корпуса, места болтов, заглушек, кронштейнов и крышек, толщины
прокладок. Всё, что крепится, касается своей опоры: крышка — к картеру, корпус — к крышке через прокладку,
болты, заглушки и шайбы — к граням крышки и корпуса.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

RHO_ST, RHO_RB = 7850.0, 1150.0
X_BLOCK_FRONT = -0.61                       # передний торец картера (ось X)
COVER_T = 0.025                             # толщина крышки, ОЦЕНКА
X_COVER0 = X_BLOCK_FRONT - COVER_T          # −0,635: передняя грань крышки
COVER_Y = (-0.10, 0.75)                     # крышка закрывает передние торцы рядов до уровня палубы блока (ОЦЕНКА)
COVER_Z = (-0.50, 0.50)
GAP = 0.004                                 # зазор между крышкой и корпусом, перекрыт прокладками и кольцом
CASE_LEN = 0.14                             # длина корпуса вдоль X, ОЦЕНКА
X_CASE_BACK = X_COVER0 - GAP                # −0,639: задняя грань корпуса (к крышке)
X_CASE_FRONT = X_CASE_BACK - CASE_LEN       # −0,779: наружная грань корпуса
CASE_Y = (-0.20, 0.20)                      # корпус на оси коленвала, ОЦЕНКА
CASE_Z = (-0.28, 0.28)
FIG_COVER, FIG_CASE = "A2040-002001", "A2041-003001"
BOX_SITES = [(0.15, -0.20), (0.15, 0.00), (0.15, 0.20), (-0.15, -0.20), (-0.15, 0.00), (-0.15, 0.20), (0.00, 0.25)]


def _box_m(sx, sy, sz, rho=RHO_ST):
    return sx * sy * sz * rho


def _cyl_m(r, h, rho=RHO_ST):
    return math.pi * r * r * h * rho


def _outside_case(y, z, m=0.03):
    return not (CASE_Y[0] - m <= y <= CASE_Y[1] + m and CASE_Z[0] - m <= z <= CASE_Z[1] + m)


def _in_cover(y, z, m=0.02):
    return COVER_Y[0] + m <= y <= COVER_Y[1] - m and COVER_Z[0] + m <= z <= COVER_Z[1] - m


def _cover_sites(n, r, cy, cz, start=0.0):
    """Места на передней грани крышки: окружность радиуса r вне проекции корпуса, с шагом не меньше 0,045 м."""
    out = []
    for k in range(720):
        a = start + 2 * math.pi * k / 720
        y, z = cy + r * math.cos(a), cz + r * math.sin(a)
        if not _in_cover(y, z) or not _outside_case(y, z):
            continue
        if all(math.hypot(y - py, z - pz) >= 0.045 for py, pz in out):
            out.append((y, z))
            if len(out) == n:
                return out
    raise RuntimeError("мест на крышке не хватает: нужно %d, найдено %d" % (n, len(out)))


def _case_sites(n):
    """Места на наружной грани корпуса: сетка 11×15, без мест под коробки и без центра (ось коленвала)."""
    grid = []
    for i in range(11):
        y = CASE_Y[0] + 0.03 + i * (CASE_Y[1] - CASE_Y[0] - 0.06) / 10
        for j in range(15):
            z = CASE_Z[0] + 0.03 + j * (CASE_Z[1] - CASE_Z[0] - 0.06) / 14
            if math.hypot(y, z) < 0.11:
                continue
            if any(math.hypot(y - by, z - bz) < 0.07 for by, bz in BOX_SITES):
                continue
            grid.append((y, z))
    if len(grid) < n:
        raise RuntimeError("мест на корпусе не хватает: нужно %d, есть %d" % (n, len(grid)))
    return grid[:n]


def _bolt(coll, pn, x_face, y, z, mat):
    """Болт: головка 10 мм, касается грани x_face снаружи (к −X)."""
    h = 0.010
    o = cyl(coll, "bolt", 0.0085, h, (x_face - h / 2, y, z), mat, 'x', 6, 0.0)
    HW._mark(o, "bolt", pn, _cyl_m(0.0085, h) * 0.83)
    return o


def _frame(coll, tag, pn, x0, x1, y0, y1, z0, z1, rho, mat):
    """Прокладка-рамка по периметру прямоугольника (y0..y1, z0..z1) толщиной x1−x0 (от x0 до x1)."""
    t = x1 - x0
    xc = (x0 + x1) / 2
    parts = [box(coll, tag, (t, 0.02, z1 - z0), (xc, y0 + 0.01, (z0 + z1) / 2), mat, bevel=0.0003),
             box(coll, tag, (t, 0.02, z1 - z0), (xc, y1 - 0.01, (z0 + z1) / 2), mat, bevel=0.0003),
             box(coll, tag, (t, y1 - y0, 0.02), (xc, (y0 + y1) / 2, z0 + 0.01), mat, bevel=0.0003),
             box(coll, tag, (t, y1 - y0, 0.02), (xc, (y0 + y1) / 2, z1 - 0.01), mat, bevel=0.0003)]
    g = join(coll, tag, parts)
    HW._mark(g, tag, pn, _box_m(t, (y1 - y0), (z1 - z0), rho) - _box_m(t, (y1 - y0) - 0.04, (z1 - z0) - 0.04, rho))
    return g


def build_front(coll, M):
    ST, RB = M["steel"], M["rubber"]
    # --- A2040-002001: крышка (1), прокладка (1), болты 20, заглушки 7, штифты 2
    HW._fig(FIG_COVER)
    ly, lz = COVER_Y[1] - COVER_Y[0], COVER_Z[1] - COVER_Z[0]
    t_cov = COVER_T - 0.001                                          # крышка тоньше на 1 мм: прокладка — между крышкой и картером
    cover = box(coll, "cover_gear_case", (t_cov, ly, lz), ((X_COVER0 + X_BLOCK_FRONT - 0.001) / 2, sum(COVER_Y) / 2, 0.0), ST, bevel=0.003)
    # отверстия под шейки распредвалов (ось X): глобальные координаты оси ряда y 0,2544, z ±0,3594 (hd785_camshaft.py)
    for sgn_c in (1, -1):
        cut(cover, cyl(coll, "cam_bore_cover", 0.0255, 0.10, (X_COVER0 - 0.03, 0.2544, sgn_c * 0.3594), ST, 'x', 24, 0.0))
    HW._mark(cover, "cover_gear_case", "6219-21-3210", _box_m(t_cov, ly, lz))
    # прокладка крышки: рамка 1 мм между крышкой и картером (касается картера)
    _frame(coll, "gasket_cover", "6215-21-3811", X_BLOCK_FRONT - 0.001, X_BLOCK_FRONT, COVER_Y[0], COVER_Y[1], COVER_Z[0], COVER_Z[1], RHO_RB, RB)
    # болты крышки: 20 штук по окружности вне корпуса (радиус 0,48 м от центра крышки)
    bolt_pns = ["01011-81245"] + ["01011-81230"] * 6 + ["01010-81290"] * 3 + ["01010-81275"] * 10
    sites = _cover_sites(len(bolt_pns), 0.48, sum(COVER_Y) / 2, 0.0)
    for (y, z), pn in zip(sites, bolt_pns):
        _bolt(coll, pn, X_COVER0, y, z, ST)
    # заглушки крышки (7): между болтами, внутри окружности 0,30 м
    for y, z in _cover_sites(7, 0.30, sum(COVER_Y) / 2, 0.0, start=0.2):
        o = cyl(coll, "plug_expansion", 0.009, 0.008, (X_COVER0 - 0.004, y, z), ST, 'x', 10, 0.0)
        HW._mark(o, "plug_expansion", "07046-11816", _cyl_m(0.009, 0.008))
    # штифты (2): установочные, в передней грани крышки
    for z in (-0.32, 0.32):
        o = cyl(coll, "dowel", 0.0045, 0.010, (X_COVER0 - 0.005, 0.05, z), ST, 'x', 10, 0.0)
        HW._mark(o, "dowel", "04020-01434", _cyl_m(0.0045, 0.010))

    # --- A2041-003001: корпус шестерён (1), прокладка (1), крышки (3), кронштейны (3), указатель (1),
    # уплотнение (1), кольцо (1), заглушки 10 + 4, кольца 4, болты и шайбы
    HW._fig(FIG_CASE)
    cy_len, cz_len = CASE_Y[1] - CASE_Y[0], CASE_Z[1] - CASE_Z[0]
    # корпус полый: стенки 12 мм, открыт со стороны крышки (внутри — место под шестерни промежуточного вала)
    WALL = 0.012
    case = box(coll, "case_gear_train", (CASE_LEN, cy_len, cz_len), ((X_CASE_FRONT + X_CASE_BACK) / 2, 0.0, 0.0), ST, bevel=0.005)
    inner_x0, inner_x1 = X_CASE_FRONT + WALL, X_CASE_BACK + 0.010          # полость открыта назад (+0,010 за заднюю грань)
    inner_len = inner_x1 - inner_x0
    cutter = box(coll, "cavity", (inner_len, cy_len - 2 * WALL, cz_len - 2 * WALL), ((inner_x0 + inner_x1) / 2, 0.0, 0.0), ST)
    cut(case, cutter)                                                         # cut() сам удаляет инструмент
    HW._mark(case, "case_gear_train", "6219-21-3110",
             _box_m(CASE_LEN, cy_len, cz_len) - _box_m(inner_len - 0.010, cy_len - 2 * WALL, cz_len - 2 * WALL))
    # прокладка корпуса: рамка, заполняет зазор между корпусом и прокладкой крышки
    _frame(coll, "gasket_case", "6215-21-3821", X_CASE_BACK, X_COVER0 - 0.001, CASE_Y[0], CASE_Y[1], CASE_Z[0], CASE_Z[1], RHO_RB, RB)
    # уплотнение переднее: кольцо на оси коленвала, заполняет зазор у центра
    o = cyl(coll, "seal_front", 0.09, GAP, (X_CASE_BACK + GAP / 2, 0.0, 0.0), RB, 'x', 24, 0.0)
    HW._mark(o, "seal_front", "6245-21-3121", _cyl_m(0.09, GAP, RHO_RB) - _cyl_m(0.07, GAP, RHO_RB))
    # коробки на наружной грани корпуса: крышки (3), кронштейны (3), указатель (1) — на своих местах BOX_SITES
    face = X_CASE_FRONT
    boxes = [("cover", "6219-21-3510", (0.02, 0.07, 0.07)), ("cover", "6215-21-1850", (0.02, 0.07, 0.07)),
             ("cover", "6219-21-1810", (0.02, 0.07, 0.07)), ("bracket", "6219-61-8550", (0.03, 0.05, 0.09)),
             ("bracket", "426-06-11570", (0.03, 0.05, 0.09)), ("bracket", "6215-51-5870", (0.03, 0.05, 0.09)),
             ("pointer", "6215-21-3350", (0.01, 0.03, 0.12))]
    for (tag, pn, (sx, sy, sz)), (y, z) in zip(boxes, BOX_SITES):
        o = box(coll, tag, (sx, sy, sz), (face - sx / 2, y, z), ST, bevel=0.002)
        HW._mark(o, tag, pn, _box_m(sx, sy, sz))
    # мелкие позиции на грани корпуса: заглушки (10 + 4), кольца заглушек (4), кольцо 07000-72100 (1), болты, шайбы
    sites = _case_sites(14 + 4 + 1 + 29 + 10)
    si = 0
    for k in range(14):                                              # заглушки: 10 × 07046-11816, 4 × 6215-81-9510
        y, z = sites[si]; si += 1
        pn = "07046-11816" if k < 10 else "6215-81-9510"
        o = cyl(coll, "plug", 0.009, 0.008, (face - 0.004, y, z), ST, 'x', 10, 0.0)
        HW._mark(o, "plug", pn, _cyl_m(0.009, 0.008))
    for k in range(4):                                               # кольца заглушек 6215-81-9710
        y, z = sites[si]; si += 1
        o = cyl(coll, "oring_plug", 0.0095, 0.002, (face - 0.001, y, z), RB, 'x', 12, 0.0)
        HW._mark(o, "oring_plug", "6215-81-9710", _cyl_m(0.0095, 0.002, RHO_RB))
    y, z = sites[si]; si += 1                                        # кольцо 07000-72100
    o = cyl(coll, "oring_case", 0.012, 0.004, (face - 0.002, y, z), RB, 'x', 16, 0.0)
    HW._mark(o, "oring_case", "07000-72100", _cyl_m(0.012, 0.004, RHO_RB))
    for pn, n in (("01010-81030", 1), ("01435-00610", 2), ("01010-81225", 7), ("01010-81285", 4),
                  ("01010-81230", 14), ("01010-81235", 1)):                 # болты корпуса (29)
        for _ in range(n):
            y, z = sites[si]; si += 1
            _bolt(coll, pn, face, y, z, ST)
    # шайбы (10): 01643-31032 ×1, 01643-31232 ×9 — на грани, отдельные места
    for pn, n in (("01643-31032", 1), ("01643-31232", 8)):
        for _ in range(n):
            if si >= len(sites):
                raise RuntimeError("мест на корпусе не хватает под шайбы")
            y, z = sites[si]; si += 1
            o = cyl(coll, "washer", 0.0105, 0.002, (face - 0.001, y, z), ST, 'x', 16, 0.0)
            HW._mark(o, "washer", pn, _cyl_m(0.0105, 0.002))
    # прокладка 6215-81-6190 (A2041): тонкая пластина на центре наружной грани корпуса (касается грани)
    o = box(coll, "gasket_bracket", (0.002, 0.06, 0.06), (face - 0.001, 0.0, 0.0), RB, bevel=0.0003)
    HW._mark(o, "gasket_bracket", "6215-81-6190", 0.002 * 0.06 * 0.06 * RHO_RB)
    return coll
