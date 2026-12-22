"""Komatsu HD785-7 — крепление генератора A6010-008002 (рис. 128): кронштейны 20, 24, 25, 30, 37, тяга 8 с плитой 10, щитки 16 (A6030) и 35, ремень 42, провод массы 17.
Собирает на место генератор (hd785_el_alternator.build_unit) и привод A6030-002001 (drive_unit).

Размеры — docs/measure/el_alternator.md, «Крепление»: рис. 128 при 540 пкс/м (проверено на кронштейне 20: три точки, невязка 0,1 пкс), фото изготовителя 6219-81-2240
(виды 05, 07, 09, 10; 2,67 и 3,33 пкс/мм), фото 6219-81-6280. Кронштейн 20 — литьё (поле расстояний), остальные — гнутый лист и сварка.
Местная система кронштейна 20: (x, y, z), мм — от передней кромки шарнирной бобышки назад, от оси шарнира вверх и к середине двигателя.
Место привода на передней крышке — DRV; вся группа следует за ним. Заявки на резьбы в крышке и стенке двигателя — docs/measure/el_requests.md.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_alternator as AL  # noqa: E402
import hd785_el_lib as E  # noqa: E402
import hd785_engine_pose as EP  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_sdf as SD  # noqa: E402
from hd785_el_lib import new, obj  # noqa: E402
from hd785_el_starter import Fr  # noqa: E402
from hd785_ext_lib import circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G, GD = "A6010-008002", "A6030-002001"
X_CV = -0.746                                                          # передняя плоскость передней крышки (hd785_geartrain.X_CV1), оси двигателя
DRV = (0.235, -0.372)                                                  # ось привода 6266-21-3400 (y, z): рис. 130 с раздельными масштабами 477 / 406 пкс/м и рис. 128 (0,239; −0,366); ±15 мм
XH = -45.25                                                            # шарнир: перёд бобышки от плоскости крышки, мм (ремень в передних ручьях обоих шкивов)
HZ = 139.5                                                             # шарнир внутрь от оси привода: пластина 24 прилегает к наружной стенке крышки (−99,7 мм от оси привода)
R1, R2, LB = 90.0, 54.0, 1295.0                                        # шкивы Ø180 / Ø108, наружная длина ремня 04120-31951
CC = 0.25 * ((LB - math.pi * (R1 + R2)) + math.sqrt((LB - math.pi * (R1 + R2)) ** 2 - 8 * (R1 - R2) ** 2))      # межосевое 420,6 мм
AZ, AY = -95.0, 70.0                                                   # ось генератора от шарнира (линия ушей наклонена на 36,4°, рис. 128)
HY = math.sqrt(CC ** 2 - (HZ + AZ) ** 2) - AY                          # шарнир вверх от оси привода
B1 = (-249.0, 41.0)                                                    # палец тяги 8 (z, y)
PAD = ((-178.0, -116.0), (38.0, 100.0), 82.0)                          # 4 отверстия привалочных площадок (y; x), штифты 23 (x)
TOP = ((-219.0, 42.0), (-219.0, 98.0), (-156.0, 98.0), (-156.0, -24.0))  # 4 болта к кронштейну 24 (z, x)
ZP, ZO = 16.0, -262.0                                                  # плоскость площадок к двигателю; наружная грань под кронштейн 25
YT, YB = -51.0, -70.0                                                  # верх и низ плиты
P24 = ((-17.0, -180.0), (69.0, -180.0), (69.0, -324.0), (-17.0, -324.0))  # отверстия пластины 24 (x, y): верхние — болты 31, нижние — болты 28


def L_(x, y, z):
    """Точка местной системы кронштейна 20 → машина."""
    return V(EP.pt(X_CV + (XH + x) * 0.001, DRV[0] + (HY + y) * 0.001, DRV[1] + (HZ + z) * 0.001))


ex, ey, ez = V(EP.vec(1, 0, 0)), V(EP.vec(0, 1, 0)), V(EP.vec(0, 0, 1))
MM = 0.001


def cz(bm, x, y, z, R, L, ax, seg=26):
    E.cyl(bm, L_(x, y, z), ax, R * MM, L * MM, seg)


def grid(lo, hi, step):
    o = _bl(L_(0, 0, 0)); e = [_bl(q) for q in (ex, ey, ez)]; g = SD.Grid([o.x, o.y, o.z], [[e[j][i] for j in range(3)] for i in range(3)], [q * MM for q in lo], [q * MM for q in hi], step * MM)
    g.lo = g.lo - 3.71e-5; g.ax = [g.lo[i] + g.step * np.arange(g.n[i]) for i in range(3)]; return g


def cc(P, ax, a, b, R, h0, h1):
    """Цилиндр-резец вдоль оси ax: (a, b) — остальные две координаты по порядку."""
    i, j = [k for k in range(3) if k != ax]; return np.maximum(np.hypot(P[:, i] - a, P[:, j] - b) - R, np.maximum(h0 - P[:, ax], P[:, ax] - h1))


def bracket20(coll, M):
    sm = SD.smin
    wall = [(-262, -72), (-262, 30), (-262, 44), (-252, 55), (-240, 52), (-233, 40), (-233, 22), (-236, 6), (-231, -12), (-222, -28), (-206, -41), (-184, -51), (-184, -72)]
    low = [(-262, -72), (-262, 20), (-240, 20), (-233, 2), (-228, -14), (-216, -32), (-200, -44), (-184, -51), (-184, -72)]
    def fn(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]; Q = P[:, [2, 1]]
        d = SD.box(P, (55.5, -60.5, -118.0), (55.5, 9.5, 132.0), 3.0)                                             # плита
        d = sm(d, SD.box(P, (37.5, -60.5, -199.0), (73.5, 9.5, 61.0), 3.0), 14.0)                               # передний выступ наружной части
        d = sm(d, SD.box(P, (55.5, -120.0, 2.0), (55.5, 72.0, 12.0), 3.0), 38.0)                                 # привалочная стенка к двигателю
        g = SD.extrude(SD.poly2d(Q, [(-66, -66), (6, -66), (6, -188), (-10, -188)]), x, 93.0, 110.0, 3.0); d = sm(d, g, 10.0)      # задняя косынка (фото 10)
        d = sm(d, SD.box(P, (55.5, -28.0, 0.0), (55.5, 28.0, 13.5), 4.0), 12.0); d = sm(d, SD.cyl(P, (0, 0, 0), 0, 15.0, 0.0, 111.0, 1.0), 4.0)              # шарнирная бобышка на всю длину
        d = sm(d, SD.extrude(SD.poly2d(Q, wall), x, -36.0, 2.0, 3.0), 10.0); d = sm(d, SD.extrude(SD.poly2d(Q, low), x, -4.0, 45.0, 4.0), 8.0)
        d = sm(d, SD.cyl(P, (0, B1[1], B1[0]), 0, 14.0, -36.5, 3.0, 0.8), 3.0); d = sm(d, SD.cyl(P, (0, -16.5, -248.0), 0, 14.0, -36.5, 45.5, 0.8), 3.0)
        d = sm(d, SD.box(P, (76.0, -52.0, -249.0), (35.5, 20.0, 13.0), 4.0), 8.0); d = sm(d, SD.cyl(P, (0, -55.0, -240.0), 0, 12.5, 80.0, 114.0, 0.8), 4.0)      # задний прилив и бобышка провода массы
        for a, b in TOP:
            d = sm(d, SD.cyl(P, (b, 0, a), 1, 12.5, YB, YT + 2.0, 0.6), 2.0)
        for yy in PAD[0]:
            d = np.minimum(d, SD.box(P, (68.0, yy, 10.0), (43.0, 13.0, 6.0), 1.2))
        cut = [cc(P, 0, 0, 0, 6.6, -5, 120), cc(P, 0, B1[1], B1[0], 6.6, -45, 12), cc(P, 0, -16.5, -248.0, 5.15, -45, 55), cc(P, 0, -55.0, -240.0, 5.15, 90.0, 120.0)]
        for yy in PAD[0]:
            cut += [cc(P, 2, xx, yy, 5.5, -20, 30) for xx in PAD[1]] + [cc(P, 2, xx, yy, 12.0, -60, -1.0) for xx in PAD[1]] + [cc(P, 2, PAD[2], yy, 4.0, 1.0, 30)]
        cut += [cc(P, 1, b, a, 5.5, -90, -30) for a, b in TOP] + [cc(P, 1, b, a, 12.0, YT + 2.0, YT + 45.0) for a, b in TOP] + [cc(P, 2, xx, 14.0, 5.15, -270, -238.0) for xx in (-25.0, 13.5)]
        cut += [z - ZO, np.maximum(y - YB, z + 120.0), np.maximum(x, -60.0 - z), 114.0 - x]                 # точные плоскости: наружная грань, низ плиты под кронштейн 24, перёд шарнира, зад прилива
        return np.maximum(d, -np.minimum.reduce(cut))
    bm = grid((-40, -195, -266), (118, 60, 20), 1.25).mesh_fn(fn, 1e3); return obj(coll, M, "alt_bracket20", "6219-81-2240", G, bm, "el_gunmetal", 7200.0)


def bracket25(coll, M):
    """Кронштейн щитка: круглая бобышка с резьбой М12 вдоль оси двигателя, стенка и лапа на двух болтах 26 (рис. 128, увеличение 5×)."""
    sm = SD.smin; web = [(-124, 90), (-80, 70), (-52, 40), (-39, 10), (-39, 1), (27, 1), (27, 30), (14, 70), (0, 94), (-20, 100)]
    def fn(P):
        Q = P[:, :2]; d = SD.cyl(P, (0, GH[1], GH[0]), 0, 13.0, XB, 0.0, 1.0); d = sm(d, SD.extrude(SD.poly2d(Q, web), P[:, 2], GH[0] - 6.0, GH[0] + 6.0, 2.0), 8.0)
        d = sm(d, SD.extrude(SD.poly2d(Q, [(a, b + 14.0) for a, b in X.stadium(-5.75, 0.0, 66.0, 26.0)]), P[:, 2], ZO - 13.0, ZO + 1.0, 1.0), 5.0)
        cut = [cc(P, 0, GH[1], GH[0], 6.15, XB - 5, XB + 34), ZO - 0.05 - P[:, 2]]
        for xx in (-25.0, 13.5):
            cut += [cc(P, 2, xx, 14.0, 5.5, -320, -250), cc(P, 2, xx, 14.0, 11.5, -320, ZO - 13.0)]
        return np.maximum(d, -np.minimum.reduce(cut))
    bm = grid((XB - 4, -4, -294), (32, 110, -258), 1.0).mesh_fn(fn, 1e3); return obj(coll, M, "alt_bracket25", "6219-81-2270", G, bm, "el_gunmetal", 7200.0)


GH, XB = (-276.0, 94.0), -164.0                                        # верхнее отверстие щитка 35 = бобышка кронштейна 25 (z, y) и её передний торец
G2 = (-298.0, -175.0)                                                  # нижнее отверстие щитка = лапка кронштейна 30
TG = 2.3                                                               # лист щитка
C35 = [(-165, 1), (71, 96), (81, 59), (51, 2), (30, -59), (13, -123), (2, -193), (2, -267), (7, -319), (16, -369), (73, -509), (38.5, -542), (-203, -185), (-220, -156), (-224.5, -112), (-218, -72), (-203, -40), (-182, -13)]   # контур щитка 35 от GH (z, y)
TE, NO = np.array((57.0, -140.0)) / 151.16, np.array((-140.0, -57.0)) / 151.16      # прямой низ правой кромки: направление вниз и нормаль наружу
S38, S40 = (77.0, 106.0), 140.0                                        # болты 38 и 40 вдоль кромки от точки (16; −369)


def pz(bm, x, poly, h, holes=(), r=0.6):
    """Лист поперёк оси двигателя: контур [(z, y)], от x назад на h."""
    X.plate(bm, L_(x, 0, 0), ez, ey, -ex if h < 0 else ex, [(a * MM, b * MM) for a, b in poly], abs(h) * MM, [[(a * MM, b * MM) for a, b in q] for q in holes], r=r * MM)


def nutw(bm, x, y, z, a, d, h):
    FST.nut(bm, L_(x, y, z), a, d, h, conv=_bl)


def bracket24(coll, M):
    """Кронштейн 24: горизонтальная полка под плитой кронштейна 20 и пластина к наружной стенке крышки (11 мм), вилка и упор снаружи."""
    bm = new(); t = 11.0
    X.plate(bm, L_(0, YB - 0.05, 0), ez, ex, -ey, [(a * MM, b * MM) for a, b in rpoly([(-250, -48), (-137, -48), (-137, 106), (-250, 106)], [1, 8, 8, 1], 4)], t * MM, [[(q[0] * MM, q[1] * MM) for q in circ(a, b, 5.15, 20)] for a, b in TOP], r=0.0010)
    X.plate(bm, L_(0, 0, -250), ex, ey, ez, [(a * MM, b * MM) for a, b in rpoly([(-48, YB - 0.05), (-97, -125), (-97, -236), (-63, -382), (84, -383), (84, -100), (106, -90), (106, YB - 0.05)], [1, 10, 10, 6, 6, 10, 6, 1], 4)], t * MM, [[(q[0] * MM, q[1] * MM) for q in circ(a, b, 5.5, 20)] for a, b in P24], r=0.0010)
    E.sweep(bm, [L_(-46, YB - t, -239), L_(104, YB - t, -239)], 0.0045, 0.0, 8)                                        # шов полки
    for x0 in (-96.0, -54.0):                                            # вилка из двух ушек с приварной гайкой
        pz(bm, x0, rpoly([(-292, -246), (-249.8, -252), (-249.8, -206), (-292, -212)], [12, 1, 1, 12], 5), 8.0, [circ(-274, -229, 5.5, 18)])
    nutw(bm, -96.1, -229, -274, -ex, 0.010, 0.008); X.plate(bm, L_(-72, -372, -250.2), ex, ey, -ez, [(a * MM, b * MM) for a, b in rpoly(rect(0, 0, 28, 24), 3, 3)], 0.0100, r=0.0008)
    return obj(coll, M, "alt_bracket24", "6219-81-2250", G, bm, "ext_black")


def bracket30(coll, M):
    t = 6.0; q = path2([(XB + t, -326.0), (XB + t, -244.0), (-100.0, -256.0), (70.0, -256.0)], [10.0, 16.0], 6); S = q[-1][0]; bm = new()
    X.bent(bm, [(a * MM, b * MM) for a, b in rpoly(rect(0, -22, S, 22), 5, 4)], [[(a * MM, b * MM) for a, b in circ(-298.0 + 326.0, 5.0, 6.15, 20)]] + [[(a * MM, b * MM) for a, b in circ(S - (70.0 - xx), 0.0, 5.5, 20)] for xx in (P24[0][0], P24[1][0])], t * MM, [(p[0] * MM, p[1] * MM, p[2] * MM, p[3]) for p in q], lambda a, b, v: L_(a / MM, -180.0 + v / MM, b / MM), r=0.0006)
    nutw(bm, XB + t + 0.05, G2[1], G2[0], ex, 0.012, 0.010); return obj(coll, M, "alt_bracket30", "6219-81-2280", G, bm, "ext_black")


def cover35(coll, M):
    """Щиток ремня 35: лист 2,3 мм с отбортовкой назад по верху и наружной кромке; внизу по внутренней кромке — отбортовка с гайками под брусок 37."""
    c = [(a + GH[0], b + GH[1]) for a, b in C35]; P = X.clean(rpoly(c, [10, 5, 5, 30, 60, 60, 60, 60, 60, 40, 5, 14, 60, 30, 30, 30, 30, 20], 6), 0.05)[::-1]; n = len(P); bm = new()
    near = lambda q: min(range(n), key=lambda i: math.hypot(P[i][0] - q[0], P[i][1] - q[1])); k = near(c[1]); k1 = near(c[11]); O, I = [], []
    pz(bm, XB - 0.05, P, -TG, [circ(*GH, 7.0, 24), circ(*G2, 7.0, 24)], r=0.4)
    while True:                                                          # обход против часовой: верх → наружная кромка → низ; внутрь листа — влево от хода
        a, b = V((*P[k - 1], 0)), V((*P[(k + 1) % n], 0)); d = (b - a).normalized(); O.append(P[k]); I.append((P[k][0] - d.y * TG, P[k][1] + d.x * TG))
        if k == k1:
            break
        k = (k + 1) % n
    pz(bm, XB - 0.3, O + I[::-1], 64.0, r=0.3); q0 = np.array((GH[0] + 16.0, GH[1] - 369.0)); a, b = q0 + TE * 3.0, q0 + TE * 144.0
    e1 = ez * float(TE[0]) + ey * float(TE[1]); n1 = ez * float(NO[0]) + ey * float(NO[1]); hs = [[(q[0] * MM, q[1] * MM) for q in circ(27.0, s_ - 3.0, 5.5, 18)] for s_ in S38]
    X.plate(bm, L_(XB - 0.3, a[1], a[0]), ex, e1, n1, [(u * MM, v * MM) for u, v in rpoly([(0, 0), (30, 22), (54, 50), (54, 141), (0, 141)], [0.3, 8, 6, 6, 0.3], 4)], TG * MM, hs, r=0.0003)
    for s_ in S38:
        c_ = q0 + TE * s_; FST.nut(bm, L_(XB - 0.3 + 27.0, c_[1], c_[0]) - n1 * 0.0001, -n1, 0.010, 0.008, conv=_bl)
    return obj(coll, M, "alt_belt_guard", "6219-81-6832", G, bm, "ext_black"), q0, e1, n1


def belt(coll, M, s0):
    """Ремень 42 04120-31951: ширина 19 мм, высота 12,5, зубчатая внутренняя сторона (шаг 10 мм); верх ремня — на наружном радиусе шкивов."""
    A, B = V((0.0, 0.0)), V((HY + AY, HZ + AZ)); d = (B - A).normalized(); C = (B - A).length; m = V((-d.y, d.x)); g = math.asin((R1 - R2) / C); pts = []
    dirv = lambda t: d * math.cos(t) + m * math.sin(t); a0 = math.pi / 2 - g                                       # точки касания: угол от линии центров
    for c, R, t0, t1 in ((A, R1, a0, 2 * math.pi - a0), (B, R2, -a0, a0)):
        N = int(R * abs(t1 - t0) / 2.5); pts += [(c + dirv(t0 + (t1 - t0) * k / N) * R, dirv(t0 + (t1 - t0) * k / N)) for k in range(N + 1)]
    Q = []; m_ = len(pts)
    for i in range(m_):
        (p, u), (q, w) = pts[i], pts[(i + 1) % m_]; L = (q - p).length; N = max(1, int(round(L / 2.5))); Q += [(p + (q - p) * k / N, (u + (w - u) * k / N).normalized()) for k in range(N)]
    n = len(Q); Lp = sum((Q[(i + 1) % n][0] - Q[i][0]).length for i in range(n)); bm = new(); RG = []; org = L_(0, -HY, -HZ); x0 = s0 - XH
    for i, (p, u) in enumerate(Q):
        h = 12.5 if (i % 4) < 2 else 9.0; hw = lambda t: 9.5 - t * 0.325; F_ = lambda t, x: org + ex * ((x0 + x) * MM) + ey * ((p.x - u.x * t) * MM) + ez * ((p.y - u.y * t) * MM); RG.append([bm.verts.new(_bl(F_(t, x))) for t, x in ((0.6, -hw(0)), (0.0, -hw(0) + 0.8), (0.0, hw(0) - 0.8), (0.6, hw(0)), (h, hw(h)), (h, -hw(h)))])
    for i in range(n):
        a, b = RG[i], RG[(i + 1) % n]
        for j in range(6):
            bm.faces.new((a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]))
    o = obj(coll, M, "alt_belt", "04120-31951", G, bm, "ext_rubber", 1250.0); o["len_out_mm"] = round(Lp, 1); X.joint(o, "alternator_belt", "belt", L_(0, 0, 0), ex, 0.0, 1.0, "Ремень привода генератора 1295 мм"); return o


def shield16(coll, M, F):
    """Щиток вентилятора 6219-81-9110 (рис. 130 поз. 16): полукольцо со стороны середины двигателя, обод назад, лапы под шарнирный и натяжной болты."""
    s0, t = -22.3, 1.6; bm = new(); ar = lambda R, a0, a1, n: [(R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    pol = [(106.0, -13.0), (124.0, -13.0), (131.0, -5.0)] + ar(131.0, 0.5, 158.0, 44) + [(-104.0, 36.0)] + ar(61.0, 150.0, 22.0, 30) + [(95.0, 8.0)]
    AL.pn_(bm, F, s0, pol, t, [circ(118.0, 0.0, 5.5, 20)], r=0.3); rim = ar(131.0, 8.0, 158.0, 44) + ar(131.0 - t, 158.0, 8.0, 44); AL.pn_(bm, F, s0 + 0.3, rim, 26.0, r=0.3)
    AL.pn_(bm, F, -1.4, rpoly([(-104.0, -13.0), (-104.0, 36.0), (-121.0, 36.0), (-131.0, 10.0), (-131.0, -13.0)], [0.3, 0.3, 8, 10, 10], 5), t, [circ(-118.0, 0.0, 6.5, 22)], r=0.3)
    X.plate(bm, F.p(s0, -104.0, -8.0), F.a, F.v, -F.u, rpoly(rect(0.0, 0.0, 0.0225, 0.0440), [0.0003, 0.0003, 0.0003, 0.004], 3), t * MM, r=0.0003)
    return obj(coll, M, "alt_fan_guard", "6219-81-9110", GD, bm, "ext_black")


def build_alternator(coll, M):
    """Генератор с приводом, ремнём, кронштейнами и щитками на месте (оси двигателя → машина)."""
    E.mats(M); n0 = len(coll.objects); up = (AY / 118.0, AZ / 118.0); norm = math.hypot(*up); up = (up[0] / norm, up[1] / norm)
    FD_ = Fr(L_(-XH, -HY, -HZ), ex, ey); F = Fr(L_(-19.5, AY, AZ), ex, ey * up[0] + ez * up[1]); AL.LUGE = 1000 * max(0.0012, 0.16 * E.AWG[30][0]) + 0.1
    AL.drive_unit(coll, M, FD_); AL.build_unit(coll, M, F); AL.LUGE = 0.0; belt(coll, M, AL.S_DP[0])
    bracket20(coll, M); bracket24(coll, M); bracket25(coll, M); bracket30(coll, M); gd, q0, e1, n1 = cover35(coll, M); shield16(coll, M, F); B = lambda *a: E.bolt(coll, M, G, *a)
    b10, b12 = "01643-31032", "01643-31232"
    # болты 21 (8 шт.): 4 — кронштейн 20 к двигателю, 4 — к полке кронштейна 24; штифты 23
    for y in PAD[0]:
        for x in PAD[1]:
            B("01010-81035", b10, 0.010, 0.035, L_(x, y, -1.05), -ez)
        bm = new(); E.turn(bm, L_(PAD[2], y, 4.0), ez, [(0, 0), (0.0034, 0), (0.0040, 0.0008), (0.0040, 0.0192), (0.0034, 0.0200), (0, 0.0200)], 24); obj(coll, M, "alt_dowel", "04020-00820", G, bm, "el_steel")
    for z, x in TOP:
        B("01010-81035", b10, 0.010, 0.035, L_(x, YT + 2.05, z), ey)
    for x in (-25.0, 13.5):
        B("01010-81035", b10, 0.010, 0.035, L_(x, 14.0, ZO - 13.05), -ez)
    for x, y in P24[:2]:
        B("01010-81040", b10, 0.010, 0.040, L_(x, y, -256.05), -ez)
    for x, y in P24[2:]:
        B("01010-81030", b10, 0.010, 0.030, L_(x, y, -250.05), -ez)
    for z, y in (GH, G2):                                                # болты 33 щитка с большими шайбами 34
        B("01010-81230", "419-43-17920", 0.012, 0.030, L_(XB - TG - 0.1, y, z), -ex, 0.0030)
    # шарнир: болт 1 с шайбой 2 через щиток, оба уха генератора и кронштейн 20 в гайку пластины 16; натяжение: болт 3, плита 10, тяга 8
    B("6217-81-6840", "01640-21323", 0.012, 0.175, F.p(-1.5, -118.0), -ex, 0.0023); q = F.p(158.3, -118.0); bm = new()
    X.plate(bm, q, ey, ez, ex, rpoly(rect(-0.0222, -0.016, 0.0145, 0.016), [0.0004, 0.006, 0.006, 0.0004], 4), 0.0030, [circ(0, 0, 0.0065, 20)], r=0.0004); X.plate(bm, q - ey * 0.0192, ez, ex, -ey, rpoly(rect(-0.016, -0.0120, 0.016, 0.0030), [0.004, 0.004, 0.0003, 0.0003], 3), 0.0030, r=0.0004)
    FST.nut(bm, q + ex * 0.00295, ex, 0.012, 0.0100, conv=_bl); obj(coll, M, "alt_nut_plate16", "6261-81-6890", G, bm, "ext_zinc")
    ear = np.array((AY + 118.0 * up[0], AZ + 118.0 * up[1])); b1 = np.array((B1[1], B1[0])); d = ear - b1; D = np.linalg.norm(d); a = math.atan2(d[1], d[0]) - math.asin(21.0 / D); r_ = np.array((math.cos(a), math.sin(a))); qd = np.array((-r_[1], r_[0])); LR = math.sqrt(D * D - 21.0 ** 2)
    rv, qv = ey * float(r_[0]) + ez * float(r_[1]), ey * float(qd[0]) + ez * float(qd[1]); xr = 13.1; o = L_(xr, B1[1], B1[0]); bm = new()
    E.turn(bm, o - ex * 0.0100, ex, [(0.0093, 0.0), (0.0150, 0.0), (0.0160, 0.0010), (0.0160, 0.0190), (0.0150, 0.0200), (0.0093, 0.0200)], 36); E.turn(bm, o + rv * 0.0150, rv, [(0, 0), (0.0080, 0.0), (0.0070, 0.0100), (0.0070, 0.0300), (0, 0.0300)], 28); FST.stud(bm, o + rv * 0.0448, rv, 0.014, 0.1050, conv=_bl); rod = obj(coll, M, "alt_rod", "6219-81-9240", G, bm, "zinc")
    bm = new(); E.pipe(bm, o - ex * 0.0098, ex, 0.0092, 0.0063, 0.0207, 26, 0.0004); obj(coll, M, "alt_pin", "6215-81-6150", G, bm, "zinc")
    B("01010-81285", b12, 0.012, 0.085, L_(-36.6, B1[1], B1[0]), -ex); X.nut_w(coll, M, G, "01580-11210", b12, 0.012, o + ex * 0.0110, ex, 0.0100)
    c = o + rv * (LR * MM); bm = new(); X.plate(bm, c - ex * 0.0130, qv, rv, ex, rpoly(rect(-0.0130, -0.0120, 0.0330, 0.0120), 0.002, 3), 0.0260, [circ(0.0210, 0.0, 0.0054, 20)], r=0.0008); cu = new(); E.cyl(cu, c - rv * 0.0200, rv, 0.0075, 0.0400, 28); X.boolean(bm, cu); obj(coll, M, "alt_adjust_plate", "6215-81-6141", G, bm, "zinc")
    bm = new(); E.pipe(bm, c - rv * 0.0171, rv, 0.0125, 0.0074, 0.0050, 28, 0.0005); obj(coll, M, "alt_rod_spacer", "6136-21-6650", G, bm, "zinc")
    for k in (0, 1):
        bm = new(); FST.nut(bm, c - rv * 0.0172 if k == 0 else c + rv * 0.0121, -rv if k == 0 else rv, 0.014, 0.0110, conv=_bl); obj(coll, M, "alt_rod_nut", "01580-11411", G, bm, "zinc")
    pe = F.p(0.0, 118.0); bm = new(); E.pipe(bm, F.p(-20.6, 118.0), ex, 0.0092, 0.0063, 0.0207, 26, 0.0004); obj(coll, M, "alt_pin", "6215-81-6150", G, bm, "zinc")
    bm = new(); FST.bolt(bm, pe + ex * 0.0457, ex, 0.010, 0.0850, conv=_bl); obj(coll, M, "alt_adjust_bolt", "6215-81-6180", G, bm, "zinc"); X.nut_w(coll, M, G, "01580-01008", b10, 0.010, F.p(-22.4, 118.0), -ex, 0.0080, 0.0020)
    # низ щитка: брусок 37 на болте 40 с втулкой 36, болты 38 через брусок в гайки отбортовки
    P_ = lambda s_, w: q0 + TE * s_ + NO * w; w0 = TG + 0.1; bm = new(); x1, x2 = XB + 14.0, XB + 40.0; a = P_(63.0, w0); hs = [[(q_[0] * MM, q_[1] * MM) for q_ in circ(27.0 - 14.0 - 0.3, s_ - 63.0, 5.5, 18)] for s_ in S38]
    X.plate(bm, L_(x1, a[1], a[0]), ex, e1, n1, [(u * MM, v * MM) for u, v in rpoly(rect(0, 0, 26.0, 92.0), 3, 3)], 0.0400, hs, r=0.0010); c4 = P_(S40, w0 + 20.0); cu = new(); E.cyl(cu, L_(x1 - 5, c4[1], c4[0]), ex, 0.0066, 0.0400, 24); X.boolean(bm, cu); obj(coll, M, "alt_guard_bracket37", "6219-81-6860", G, bm, "el_gunmetal")
    for s_ in S38:
        q_ = P_(s_, w0 + 40.05); B("01010-81055", b10, 0.010, 0.055, L_(XB - 0.3 + 27.0, q_[1], q_[0]), n1)
    B("01011-81270", b12, 0.012, 0.170, L_(x1 - 0.05, c4[1], c4[0]), -ex); bm = new(); E.pipe(bm, L_(x2 + 0.05, c4[1], c4[0]), ex, 0.0125, 0.0066, 0.1000, 28, 0.0006); obj(coll, M, "alt_guard_spacer", "6219-81-6870", G, bm, "zinc")
    # провод массы 17: от болта «массы» генератора к заднему приливу кронштейна 20, на концах чехлы 08030-04010
    g = F.p(146.05, *AL.GND42); h = L_(114.05, -55.0, -240.0); dg = -ey * 0.45 + ez * 0.89; dh = ez + ey * 0.02
    E.cable(coll, M, G, "6219-81-8170", 30, [L_(146, 1, 29), L_(152, -33, 12), L_(149, -50, -60), L_(142, -55, -150)], (g, ex, dg, 0.0066), (h, ex, dh, 0.0116), "el_blk", tag="alt_ground_wire", k=0.40); B("01010-81020", b10, 0.010, 0.020, h + ex * (AL.LUGE * MM), ex)
    return list(coll.objects)[n0:]
