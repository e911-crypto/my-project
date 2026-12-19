"""Термостаты и корпус термостатов SAA12V140E-3 (HD785-7), каталог A1730-001001 (рис. 101).

Корпус 6219-11-6110 стоит на прямоугольном окне заднего торца блока (рис. 107, 23, 101), над картером маховика; на его правом торце —
площадка на 4 болта под фланец перепускной трубы 6219-61-7420 (рис. 107 поз. 14–17). Сверху — кожух 6215-11-6120 с двумя фланцами
отвода к радиатору (трубы 6215-11-6180 / 6190, рис. 110 — не построены). Размеры: docs/measure/thermostat_A1730.md.

Система (мм): a — назад от заднего торца блока, b — поперёк двигателя (+ к левому ряду), c — вверх от y = 0,360.
Работа: вода из блока → нижняя камера → стояки → камера под термостатами. Термостат закрыт: вода уходит через торцевое окно в трубу 14
на всасывание насоса (малый круг). Открыт: через термостат в кожух и трубы отвода к радиатору, нижняя тарелка термостата перекрывает перепуск.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402

FIG = "A1730-001001"
RHO_ST, RHO_CI, RHO_RB, RHO_CU = 7850.0, 7200.0, 1200.0, 8900.0
Y0 = 0.360                                        # [Т8] низ корпуса: верх картера маховика (y 0,362)
L_B, L_A, L_C = 205.0, 173.0, 188.0               # [Т1] корпус 410 × 172 × 188
G_B, G_C = 174.5, (9.0, 72.0)                     # [Т2] прокладка 12: 349 × 63 (длина 13,75 дюйма — komatsu.com 6215-11-6810)
BOLT10 = [(b, c) for c in (16.0, 62.0) for b in (-150.0, -75.0, 0.0, 75.0, 150.0)] + [(-166.0, 39.0), (166.0, 39.0)]   # [Т3] 12 болтов M12 × 120
A_SEAT = 87.0                                     # ось ряда термостатов по a
B_TH = (-130.0, -52.0, 26.0)                      # [Т4] оси термостатов (шаг 78), у правого торца
PAD = (120.0, 128.0)                              # [Т6] площадка трубы 14 на ЗАДНЕЙ грани (рис. 107: фланец, прокладка 15 и болты 16 собраны вдоль оси
                                                  # коленвала, слева по виду сзади): центр (b, c); положение по b — ОЦЕНКА
PAD_B = [(PAD[0] + sb * 40.0, PAD[1] + sc * 40.0) for sb in (1, -1) for sc in (1, -1)]     # болты 16 (b, c)
END4 = [(65.0, 80.0), (109.0, 80.0), (65.0, 140.0), (109.0, 140.0)]                         # правый торец: пробки 14 × 2, пробка 16, ниппель 17 (a, c) — рис. 101
RISERS = [(-112.0, 22.0), (-37.0, 22.0), (37.0, 22.0), (112.0, 22.0)]                        # стояки между болтами 10: (центр b, полуширина)
BOLT1 = [(30.0, 196.0), (144.0, 196.0)]           # болты 1 (a, b) у левого конца
BOLT6 = [(51.0, 200.0), (123.0, 200.0), (87.0, 252.0)]   # болты 6 плиты 4 (a, c)
C_CASE = (189.0, 259.0)                           # [Т7] кожух 9 по высоте


def _frame():
    P = HPI.PF.__new__(HPI.PF)
    P.O = np.array([HB.X_HALF, 0.0, Y0]); P.U = Vector((1, 0, 0)); P.V = Vector((0, -1, 0)); P.W = Vector((0, 0, 1))
    P.E = np.array([P.U, P.V, P.W]).T; P.rot = 0.0
    return P


def pad_machine():
    """Центр площадки трубы 14 (машинные x, y, z) — задняя грань корпуса, нормаль +x; болты 16 (z, y)."""
    return Vector((HB.X_HALF + L_A / 1000.0, Y0 + PAD[1] / 1000.0, PAD[0] / 1000.0)), [(b / 1000.0, Y0 + c / 1000.0) for b, c in PAD_B]


def block_holes():
    """Резьба болтов 10 и окна воды на заднем торце блока (машинные координаты): (точка, ось внутрь, r, глубина)."""
    fw = Vector((-1, 0, 0)); x = HB.X_HALF
    out = [(Vector((x, Y0 + c / 1000.0, b / 1000.0)), fw, 0.0051, 0.026) for b, c in BOLT10]
    out += [(Vector((x, Y0 + 0.0405, b / 1000.0)), fw, 0.0135, 0.030) for b in (-130.0, -95.0, -60.0, -25.0, 10.0, 45.0, 125.0)]   # окна воды (ряд сверлений Ø27 — ОЦЕНКА формы окна)
    return out


def housing_f(Q):
    a, b, c = Q[:, 0], Q[:, 1], Q[:, 2]
    d = SD.box(Q, (87.0, 0.0, 94.0), (86.0, L_B, 94.0), 6.0)                                    # один короб 410 × 172 × 188 (рис. 101)
    d = np.maximum(d, 1.0 - a)
    cav = [SD.box(Q, (35.0, -35.0, 40.5), (36.0, 115.0, 14.5), 3.0), SD.box(Q, (35.0, 125.0, 40.5), (36.0, 25.0, 14.5), 3.0),
           SD.box(Q, (87.0, 0.0, 128.0), (70.0, 185.0, 30.0), 8.0), SD.box(Q, (87.0, 145.0, 175.0), (11.0, 25.0, 20.0), 10.0),
           HPI._cy(Q, 0, (0, PAD[0], PAD[1]), 23.0, 150.0, L_A + 2.0)]                         # окно перепуска к трубе 14
    cav += [SD.box(Q, (45.0, rb, 75.0), (25.0, hw, 35.0), 4.0) for rb, hw in RISERS]
    for bk in B_TH:
        cav += [HPI._cy(Q, 2, (A_SEAT, bk, 0), 32.5, 150.0, L_C + 2.0), HPI._cy(Q, 2, (A_SEAT, bk, 0), 36.0, 184.0, L_C + 2.0)]
    cav += [HPI._cy(Q, 0, (0, pb, pc), 5.1, L_A - 40.0, L_A + 2.0) for pb, pc in PAD_B]
    cav += [HPI._cy(Q, 1, (ea, 0, ec), 6.0, -L_B - 2.0, -183.0) for ea, ec in END4]
    cav += [HPI._cy(Q, 1, (pa, 0, 174.0), 3.0, -L_B - 2.0, -190.0) for pa in (65.0, 109.0)]       # пробки 13 — два отверстия над бобышкой (рис. 101)
    cav += [HPI._cy(Q, 0, (0, bb, cc), 6.6, -1.0, 98.0) for bb, cc in BOLT10]
    cav += [HPI._cy(Q, 0, (0, bb, cc), 15.0, 96.0, L_A + 2.0) for bb, cc in BOLT10]            # карманы под головки болтов 10 (на рис. 101 — литые ниши, форма ниш — ОЦЕНКА)
    cav += [HPI._cy(Q, 2, (ba, bb, 0), 4.3, 144.0, L_C + 2.0) for ba, bb in BOLT1]
    return SD.smax(d, -np.min(cav, 0), 0.5)


def case_f(Q):
    a, b, c = Q[:, 0], Q[:, 1], Q[:, 2]
    d = SD.box(Q, (87.0, 0.0, 224.0), (75.0, L_B, 35.0), 8.0)
    for bo in (-91.0, 30.0):
        d = np.minimum(d, SD.box(Q, (A_SEAT, bo, 262.0), (45.0, 45.0, 6.0), 3.0))               # фланцы отвода 90 × 90
    d = np.maximum(d, C_CASE[0] - c)
    cav = [SD.box(Q, (87.0, 0.0, 216.0), (63.0, 185.0, 30.0), 6.0), HPI._cy(Q, 1, (87.0, 0, 220.0), 20.0, -L_B - 2.0, -180.0)]
    cav += [HPI._cy(Q, 2, (A_SEAT, bo, 0), 30.0, 240.0, 270.0) for bo in (-91.0, 30.0)]
    cav += [HPI._cy(Q, 2, (A_SEAT + sa * 34.0, bo + sb * 34.0, 0), 4.3, 250.0, 270.0) for bo in (-91.0, 30.0) for sa in (1, -1) for sb in (1, -1)]
    cav += [HPI._cy(Q, 2, (ba, bb, 0), 5.5, 180.0, 262.0) for ba, bb in BOLT1]
    cav += [HPI._cy(Q, 1, (ba, 0, bc), 4.3, -L_B - 2.0, -188.0) for ba, bc in BOLT6]
    cav += [HPI._cy(Q, 2, (30.0, 150.0, 0), 3.4, 245.0, 262.0)]
    return SD.smax(d, -np.min(cav, 0), 0.5)


def build(coll, M):
    P = _frame(); HW._fig(FIG)
    U, V, W = P.U, P.V, P.W
    ob = lambda tag, pn, bm, mat="steel", rho=RHO_ST: HPI._obj(coll, M, "thermo_" + tag, pn, bm, mat, rho)
    circ = lambda c, r, n=28: [(c[0] + r * math.cos(-2 * math.pi * k / n + 0.07), c[1] + r * math.sin(-2 * math.pi * k / n + 0.07)) for k in range(n)]
    rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    # ---- прокладка 12, корпус 8, болты 10 с шайбами 11
    bm = bmesh.new()
    HPI._plate(bm, lambda t, x, y: P.p(t, x, y), 0.0, 1.0, rect(-G_B, G_B, G_C[0], G_C[1]),
               [rect(-150.0, 80.0, 26.0, 55.0)[::-1], rect(100.0, 150.0, 26.0, 55.0)[::-1]] + [(q, 6.6) for q in BOLT10])
    ob("gasket12", "6215-11-6810", bm, "rubber", RHO_RB)
    ob("housing", "6219-11-6110", P.mesh((0, -L_B - 1, -1), (L_A + 1, L_B + 1, L_C + 1), 1.2, housing_f), "steel", RHO_CI)
    for bb, cc in BOLT10:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(96.0, bb, cc), U, 0.0065, 0.0115, 0.0025); ob("washer11", "01643-31232", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, P.p(98.5, bb, cc), U, 0.012, 0.120); ob("bolt10", "01011-81220", bm, "zinc")
    # ---- термостаты 20 с уплотнениями 21, прокладка 3, кожух 9
    for bk in B_TH:
        C = P.p(A_SEAT, bk, 0)
        bm = bmesh.new()
        HPI._rev(bm, C, W, [(0, 150.0), (20.0, 150.0), (20.0, 152.0), (4.0, 152.0), (4.0, 160.0), (10.0, 160.0), (10.0, 181.0), (29.0, 184.0), (35.0, 184.0), (35.0, 187.4), (29.0, 187.4),
                            (24.0, 196.0), (22.0, 210.0), (8.0, 214.0), (0, 214.0)], 40)
        HPI._helix(bm, P.p(A_SEAT, bk, 154.0), W, 0.023, 0.0015, 0.027, 5.0)
        ob("thermostat", "600-421-6630", bm, "bronze", RHO_CU)
        bm = bmesh.new(); HPI._ring(bm, C, W, 29.5, 35.5, 187.5, 190.0, 0.4); ob("seal21", "6162-13-6440", bm, "rubber", RHO_RB)
    bm = bmesh.new()
    HPI._plate(bm, lambda t, x, y: P.p(x, y, t), 188.0, 189.0, rect(12.0, 162.0, -L_B, L_B),
               [circ((A_SEAT, bk), 36.5) for bk in B_TH] + [rect(76.0, 98.0, 120.0, 170.0)[::-1]] + [(q, 5.5) for q in BOLT1])
    ob("gasket3", "6215-11-6820", bm, "rubber", RHO_RB)
    ob("case", "6215-11-6120", P.mesh((11, -L_B - 1, C_CASE[0] - 1), (163, L_B + 1, 270), 1.2, case_f), "steel", RHO_CI)
    for ba, bb in BOLT1:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(ba, bb, C_CASE[1]), W, 0.0055, 0.010, 0.002); ob("washer2", "01643-31032", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, P.p(ba, bb, C_CASE[1] + 2.0), W, 0.010, 0.115); ob("bolt1", "01011-81015", bm, "zinc")
    bm = bmesh.new(); FST.hex_plug(bm, P.p(30.0, 150.0, 249.0), W, 0.0045, 0.016); ob("plug7", "02720-40204", bm, "zinc")
    # ---- плита 4 с прокладкой 5 и болтами 6 на правом торце кожуха
    sq = rect(41.0, 133.0, 191.0, 259.0)
    bm = bmesh.new(); HPI._plate(bm, lambda t, x, y: P.p(x, t, y), -L_B - 1.0, -L_B, sq, [circ((87.0, 220.0), 20.0)] + [(q, 5.5) for q in BOLT6]); ob("gasket5", "6215-11-6831", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, lambda t, x, y: P.p(x, t, y), -L_B - 9.0, -L_B - 1.0, sq, [(q, 5.5) for q in BOLT6]); ob("plate4", "6215-11-6150", bm, "steel")
    for ba, bc in BOLT6:
        bm = bmesh.new(); FST.bolt(bm, P.p(ba, -L_B - 9.0, bc), -V, 0.010, 0.025); ob("bolt6", "01010-81025", bm, "zinc")
    # ---- правый торец (рис. 101): пробки 13 × 2 сверху; на бобышке — пробки 14 × 2 с шайбами 15, пробка 16, ниппель 17 с шайбой 18 и датчик 19
    for pa in (65.0, 109.0):
        bm = bmesh.new(); FST.hex_plug(bm, P.p(pa, -L_B + 12.0, 174.0), -V, 0.0045, 0.016); ob("plug13", "07043-A0415", bm, "zinc")
    for ea, ec in END4[:2]:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(ea, -L_B, ec), -V, 0.0072, 0.011, 0.0015); ob("washer15", "07005-01412", bm, "bronze", RHO_CU)
        bm = bmesh.new(); FST.hex_plug(bm, P.p(ea, -L_B + 12.0, ec), -V, 0.00933, 0.0225); ob("plug14", "07040-11409", bm, "zinc")
    ea, ec = END4[2]
    bm = bmesh.new(); FST.hex_plug(bm, P.p(ea, -L_B + 12.0, ec), -V, 0.0093, 0.020); ob("plug16", "287-35-11470", bm, "zinc")
    ea, ec = END4[3]; N0 = P.p(ea, 0.0, ec)
    bm = bmesh.new(); FST.ring_washer(bm, P.p(ea, -L_B, ec), -V, 0.0082, 0.012, 0.0015); ob("washer18", "07005-01612", bm, "bronze", RHO_CU)
    bm = bmesh.new(); HPI._rev(bm, N0, -V, [(5.0, L_B - 12.0), (7.0, L_B - 12.0), (7.0, L_B + 1.5), (12.5, L_B + 1.5), (12.5, L_B + 11.5), (5.0, L_B + 11.5)], 6, True)
    ob("nipple17", "6219-61-8510", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, N0, -V, [(0, L_B - 30.0), (3.5, L_B - 30.0), (3.5, L_B - 10.0), (4.9, L_B - 9.0), (4.9, L_B + 11.6), (9.0, L_B + 11.6), (9.0, L_B + 18.0),
                                          (7.0, L_B + 18.0), (7.0, L_B + 40.0), (0, L_B + 40.0)], 24)
    ob("sensor19", "6261-81-6901", bm, "plastic" if "plastic" in M else "zinc")
    return coll

build_thermostat = build
