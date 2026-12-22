"""Komatsu HD785-7 — наклонная лестница J3240 (рис. 475, 476, 477, 483), крышки и трап R.H. J3220-101009 / 101012 (рис. 461, 470), 22.12.2026.

Исполнение заказчика по фото IMG_1612, IMG_1591, IMG_1618 (в брошюре 2024 года трап длиннее и положе): размеры — docs/measure/stairway_J3240.md,
сняты пересечением лучей двух калиброванных камер (расхождение 2…16 мм), форма деталей — рисунки каталога.
Оси машины: x — влево (+), y — вверх, z — вперёд.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, path2, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G1, G2, G9 = "J3240-006001", "J3240-007002", "J3240-006009"
H1, H2 = "J3220-101009", "J3220-101012"
RR = 0.017
ZF, ZR = 5.700, 5.070                                               # передняя / задняя плоскость лестницы [«Плоскости лестницы»]
ZP = ZF + RR                                                        # ось стоек поручней на передней плоскости
# ---- верхняя коробка 561-89-86933
BX = dict(x0=1.095, x1=1.490, x2=1.680, zc=5.500, y0=2.495, y1=2.905, yf=2.800, zs=5.090, y2=2.950, y3=3.008, zr=4.570)
# ---- косоур 561-89-86911: верхняя кромка y − x = 1,815, нижняя 1,610 (отверстия Ø76 на y − x 1,712)
KU, KL = 1.815, 1.610
HL = [(0.969, 2.681), (0.539, 2.249), (0.102, 1.823), (-0.083, 1.630)]
XE = 1.087                                                          # торец лестницы (плита 8 мм к коробке)
DY = (2.800 - 1.500) / 6                                            # подъём ступени 0,2167
# ---- нижняя площадка 561-89-86920
PL = [(-1.086, 5.005), (-0.236, 5.005), (-0.236, ZF), (-0.640, ZF), (-1.086, 5.470)]
PY0, PY1, PYR = 1.140, 1.264, 1.495                                  # низ борта, пол, верх подступенка
PE = V((0.8887, 0.0, 0.4585)); PN = V((-0.4585, 0.0, 0.8887))        # вдоль переднего скоса площадки и наружу
T = 0.0045
HR, HU, HV = 0.008, 0.040, 0.035                                    # перфорация как у палубы (IMG_1585, IMG_1591)
LIP = 0.0022                                                       # буртик вокруг отверстий — нескользящий настил (IMG_1591: рельеф пола площадки)


def rail(coll, M, pn, fig, bm, r=RR):
    o = X.obj(coll, M, "guard", pn, fig, bm, "ext_rail"); k = 1 - ((r - 0.0032) / r) ** 2; o["mass"] = float(o["mass"] * k)
    return o


def holes_cut(bm, L):
    """Проходные отверстия: L — [(p, n, d, глубина)], сверлятся одной операцией."""
    cut = bmesh.new()
    for p, n, d, dp in L:
        X.rev(cut, V(p) + V(n) * 0.012, -V(n), [(0.0, 0.0), (d / 2, 0.0), (d / 2, dp + 0.012), (0.0, dp + 0.012)], 18)
    X.boolean(bm, cut)


def grip(poly, a0=0.0, m=0.020, keep=()):
    return X.perf(poly, HR, HU, HV, m, keep, a0=a0, seg=10)


# ================================================================ 561-89-86933 — верхняя коробка
def upper_box(coll, M):
    b = BX; bm = bmesh.new(); t = 0.006
    # борт: перед — скос — боковая стенка (одна гнутая полоса); верх боковой поднимается у второй ступени
    pts = [(b["x0"], ZF), (b["x1"], ZF), (b["x2"], b["zc"]), (b["x2"], b["zr"])]; P = path2(pts, 0.012, 4); S = P[-1][0]; h = b["y1"] - b["y0"]
    sz = S - (b["zs"] + 0.03 - b["zr"]); sb = S - 0.11
    cl = [(1.229, 0), (1.598, 1), (5.170, 2)]                          # хомуты поручня: перед, скос, бок
    hs = []
    def sp(x, z):                                                    # длина по развёртке для точки борта
        best = min(range(1, len(P)), key=lambda i: abs((x - P[i - 1][1]) * (P[i][2] - P[i - 1][2]) - (z - P[i - 1][2]) * (P[i][1] - P[i - 1][1])) / max(1e-9, math.hypot(P[i][1] - P[i - 1][1], P[i][2] - P[i - 1][2]))
                   + (0 if min(P[i][1], P[i - 1][1]) - 1e-3 <= x <= max(P[i][1], P[i - 1][1]) + 1e-3 and min(P[i][2], P[i - 1][2]) - 1e-3 <= z <= max(P[i][2], P[i - 1][2]) + 1e-3 else 9))
        return P[best - 1][0] + math.hypot(x - P[best - 1][1], z - P[best - 1][2])
    for c, n in box_clamps():
        e = EY.cross(n).normalized(); q = c - n * RR
        for s in (-1, 1):
            w = q + e * (s * 0.0512); hs.append(circ(sp(w.x, w.z), c.y - b["y0"], 0.009, 16))
    ctr = rpoly([(0, 0), (sb, 0), (S, b["y3"] - b["y0"] - 0.20), (S, b["y3"] - b["y0"]), (sz + 0.03, b["y3"] - b["y0"]), (sz, h), (0, h)], [0.012, 0.03, 0.01, 0.01, 0.03, 0.03, 0.012], 4)
    X.bent(bm, ctr, hs, -t if False else t, P, lambda a, d, v: V((a, b["y0"] + v, d)))
    # полы: нижний (вровень с лестницей) и верхний, подступенок с зубчатой кромкой
    i = 0.0062
    lo = [(b["x0"], b["zs"]), (b["x2"] - i, b["zs"]), (b["x2"] - i, b["zc"] - 0.002), (b["x1"] - 0.002, ZF - i), (b["x0"], ZF - i)]
    X.floor(bm, lo, b["yf"], T, grip(lo, math.pi / 2), LIP)
    xh = b["x0"] + 0.030                                             # над решёткой радиатора — отступ внутрь
    up = [(xh, b["zr"] + 0.012), (b["x2"] - i, b["zr"] + 0.012), (b["x2"] - i, b["zs"] + 0.012), (xh, b["zs"] + 0.012)]
    X.floor(bm, up, b["y2"], T, grip(up, math.pi / 2, keep=[(x - 0.045, z - 0.045, x + 0.045, z + 0.045) for x, z in PADS]), LIP)
    X.plate(bm, (0, 0, b["zs"]), EX, EY, EZ, X.rect(b["x0"], b["yf"] - 0.030, b["x2"] - i, b["y2"] - T), T, r=0.0)                                   # подступенок
    X.plate(bm, (0, 0, b["zs"] + 0.012), EX, EY, EZ, X.rect(xh, b["y2"] - 0.030, b["x2"] - i, b["y2"]), T, r=0.0)                                    # отбортовка носка
    # поперечные рёбра под полами и внутренний лист x0 с 6 отверстиями под болты лестницы (рис. 475 поз. 14)
    for z in (5.25, 5.48):
        X.boxv(bm, (b["x0"] + 0.007, b["yf"] - T - 0.06, z), EX, EY, EZ, b["x2"] - b["x0"] - 0.018, 0.06, 0.006)
    X.plate(bm, (b["x0"], 0, 0), EZ, EY, EX, X.rect(4.985, 2.560, ZF - i, b["yf"] - T), t, [circ(z, y, 0.007, 14) for y, z in LBOLT], r=0.001)
    for y, z in LBOLT:
        FST.nut(bm, V((b["x0"] + t, y, z)), EX, 0.012, 0.010, conv=_bl)
    for x in (1.300, 1.520):                                          # усилители под верхней ступенью над подушками
        X.boxv(bm, (x, b["y2"] - T - 0.05, b["zr"] + 0.02), EX, EY, EZ, 0.006, 0.05, b["zs"] - b["zr"] - 0.02)
    # нижний кронштейн подкоса: две щеки и наклонное дно ⊥ подкосу (IMG_1612)
    a, d = STRUT; ax = (V(a) - V(d)).normalized(); q = V(a) - ax * 0.0
    u = EX; w = ax.cross(u).normalized()
    if w.z > 0:
        w = -w
    X.plate(bm, q - ax * 0.005, u, w, u.cross(w), rpoly(X.rect(-0.078, -0.075, 0.078, 0.105), 0.008, 3), 0.010 * (1 if u.cross(w).dot(ax) > 0 else -1) if False else 0.010, [circ(0, 0, 0.021, 24)], r=0.001)
    for sx in (-0.078, 0.070):
        p = [(q + w * -0.075), (q + w * 0.105)]
        zy = [(p[0].z, p[0].y), (p[1].z, p[1].y), (p[1].z, b["y0"] + 0.10), (ZF - 0.004, b["y0"] + 0.10), (ZF - 0.004, b["y0"] + 0.002)]
        X.plate(bm, (q.x + sx, 0, 0), EZ, EY, EX, rpoly(zy, 0.006, 2), 0.008, r=0.0012)
    # хомутики 07283 к планке 561-89-86810 (рис. 475 поз. 2): две шпильки на передней кромке верхней ступени
    o = X.obj(coll, M, "step_upper", "561-89-86933", G1, bm, "ext_yellow"); out = [o]
    # 561-89-86810 — планка по стыку с палубой, 2 болта М10×25
    bm = bmesh.new(); zq = 4.722
    X.plate(bm, (0, 0, zq), EX, EY, EZ, rpoly(X.rect(1.135, 2.972, 1.655, 3.014), 0.008, 3), 0.004, [circ(x, 2.988, 0.0055, 12) for x in (1.165, 1.625)], r=0.001)
    out.append(X.obj(coll, M, "plate", "561-89-86810", G1, bm, "ext_yellow"))
    for x in (1.165, 1.625):
        out += X.bolt(coll, M, G1, "01010-81025", "01643-31032", 0.010, 0.025, (x, 2.988, zq + 0.004), EZ)
    return out


PADS = ((1.225, 4.640), (1.425, 4.640))                               # подушки 566-54-12212 на полках стойки рамы (рис. 461) — z ОЦЕНКА
Y_PAD = 2.900                                                       # верх полки рамы
LBOLT = [(y, z) for y in (2.625, 2.735) for z in (5.150, 5.385, 5.620)]
STRUT = ((1.390, 2.372, 5.560), (1.405, 1.560, 5.022))                # оси подушек подкоса: верх, низ (IMG_1612 × IMG_1585) [«Подкос»]


def box_clamps():
    cn = V((0.7241, 0, 0.6897)).normalized()                         # наружу от скоса (1,49; 5,70) → (1,68; 5,50)
    m = V((1.592, 2.756, 5.592)) + cn * RR
    return [(V((1.223, 2.752, ZP)), EZ), (m, cn), (V((BX["x2"] + RR, 2.752, 5.150)), EX)]


def box_rail(coll, M):
    """561-89-86961: 3 стойки, верх 3,765, середина 3,295, задняя петля; лапки поручня лестницы и пластина зеркала."""
    out = []; bm = bmesh.new(); (c0, n0), (c1, n1), (c2, n2) = box_clamps(); y0, yt, ym = 2.722, 3.765, 3.295; zb = 4.985
    R = lambda pts, b=0.085: X.tube(bm, pts, RR, b)
    k = 0.075                                                        # излом у скоса
    A = (1.500 + 0.006, ZP); B = (BX["x2"] + RR, 5.500 + 0.006)
    R([(c0.x, y0, ZP), (c0.x, yt, ZP), (A[0], yt, A[1]), (B[0], yt, B[1]), (B[0], yt, zb), (B[0], ym, zb), (B[0], ym, B[1]), (A[0], ym, A[1]), (c0.x, ym, ZP)])
    R([(c1.x, y0, c1.z), (c1.x, yt, c1.z)]); R([(c2.x, y0, c2.z), (c2.x, yt, c2.z)])
    for y in (3.700, 3.300):                                          # ушки под концы поручня 86950 (болт поз. 5)
        X.plate(bm, V((c0.x - 0.050, y, ZP - 0.003)), EX, EY, EZ, rpoly(X.rect(-0.020, -0.022, 0.050, 0.022), 0.010, 3), 0.006, [circ(0, 0, 0.0065, 14)], r=0.001)
    out.append(rail(coll, M, "561-89-86961", G1, bm))
    for c, n in box_clamps():
        out += X.clamp(coll, M, G1, c, n)
    return out


# ================================================================ 561-89-86911 — лестница
def ladder(coll, M):
    bm = bmesh.new(); t = 0.006
    c = rpoly([(XE, 2.651), (XE, 2.800), (0.985, 2.800), (-0.212, 1.603), (-0.212, 1.354), (-0.013, 1.354), (-0.013, 1.597), (1.041, 2.651)], [0.003, 0.003, 0.02, 0.02, 0.008, 0.008, 0.02, 0.02], 4)
    for z, s in ((ZF - t, -1), (ZR, 1)):
        f = 1 if s < 0 else -1
        X.plate(bm, (0, 0, z), EX, EY, EZ, c, t, [circ(a, b, 0.038, 32) for a, b in HL] + ([circ(-0.112 + q * 0.0512, 1.412, 0.009, 14) for q in (-1, 1)] + [circ(x + q * 0.0512, y, 0.009, 14) for x, y in SC for q in (-1, 1)] if s < 0 else []))
        zi = z if s < 0 else z + t                                    # полки 35 мм внутрь лестницы (рис. 475, вид Z; IMG_1591)
        for (x0, y0), (x1, y1), sg in (((-0.205, 1.609), (0.982, 2.796), -1), ((-0.006, 1.603), (1.036, 2.645), 1)):
            d = V((x1 - x0, y1 - y0, 0)); L = d.length; d.normalize(); n = V((d.y, -d.x, 0)) if sg < 0 else V((-d.y, d.x, 0))
            X.boxv(bm, V((x0, y0, zi)) + n * 0.0004, d, n, EZ * s, L, 0.006, 0.035)
    # глубина ступени 0,228 (IMG_1612: за нижней кромкой косоура выступает ≈ 0,035 м; было 0,262 — выступало 0,07)
    # ступени: 5 промежуточных, верхняя вровень с коробкой, нижняя — вровень с подступенком площадки
    zi0, zi1 = ZR + t, ZF - t
    for k in range(1, 6):
        y = 2.800 - k * DY; x0 = y - KU + 0.012; tr = [(x0, zi0 + 0.0005), (x0 + 0.228, zi0 + 0.0005), (x0 + 0.228, zi1 - 0.0005), (x0, zi1 - 0.0005)]
        X.pan(bm, tr, y - 0.032, y, T, grip(tr, math.pi / 2, 0.024), R=0.007, nr=3, rc=0.0095, lip=LIP)
    tr = [(0.915, zi0 + 0.0005), (XE - 0.008, zi0 + 0.0005), (XE - 0.008, zi1 - 0.0005), (0.915, zi1 - 0.0005)]
    X.pan(bm, tr, 2.762, 2.7995, T, grip(tr, math.pi / 2, 0.022), R=0.007, nr=3, rc=0.0095, lip=LIP)
    tr = [(-0.212, zi0 + 0.0005), (0.050, zi0 + 0.0005), (0.050, zi1 - 0.0005), (-0.212, zi1 - 0.0005)]
    X.pan(bm, tr, 1.462, 1.4995, T, grip(tr, math.pi / 2, 0.022, keep=[(x - 0.026, z - 0.026, x + 0.026, z + 0.026) for x, z in LOWP]) + [circ(x, z, 0.0185, 24) for x, z in LOWP], R=0.007, nr=3, rc=0.0095, lip=LIP)
    # верхняя торцевая плита (6 болтов к коробке) и нижняя опорная плита (2 подушки)
    X.plate(bm, (XE - 0.008 + 0.0, 0, 0), EZ, EY, EX, X.rect(ZR + 0.0005, 2.560, ZF - 0.0005, 2.760), 0.0155, [circ(z, y, 0.007, 14) for y, z in LBOLT], r=0.0015)
    X.plate(bm, (0, 1.354, 0), EX, EZ, EY, X.rect(-0.211, zi0, -0.014, zi1), 0.010, [circ(x, z, 0.0105, 16) for x, z in LOWP], r=0.0015)
    X.plate(bm, (-0.020, 0, 0), EZ, EY, EX, X.rect(zi0, 1.364, zi1, 1.460), 0.006, r=0.001)                                                      # задняя стенка опоры
    for x, y in SC:
        for q in (-1, 1):
            FST.nut(bm, V((x + q * 0.0512, y, ZF - t)), -EZ, 0.016, 0.013, conv=_bl)
    for q in (-1, 1):
        FST.nut(bm, V((-0.112 + q * 0.0512, 1.412, ZF - t)), -EZ, 0.016, 0.013, conv=_bl)
    out = [X.obj(coll, M, "ladder", "561-89-86911", G1, bm, "ext_yellow")]
    for y, z in LBOLT:
        out += X.bolt(coll, M, G1, "01010-81235", "01643-31232", 0.012, 0.035, (XE - 0.008, y, z), -EX)
    return out


SC = [(0.319, 2.030), (0.750, 2.461)]                                 # хомуты стоек поручня на косоуре (IMG_1612)
LOWP = [(-0.112, 5.190), (-0.112, 5.580)]                             # болты нижних подушек, z — рис. 476, ОЦЕНКА


def ladder_rail(coll, M):
    """561-89-86950: низ у (−0,112; 1,412), излом, вертикаль x −0,276 до 2,46, наклон 45°, горизонтальный конец к стойке коробки; средний ряд."""
    out = []; bm = bmesh.new(); R = lambda pts, b=0.085: X.tube(bm, pts, RR, b); xe = 1.223 - 0.050; z = ZP
    zt = 0.0125                                                      # перед ушками стойки коробки
    R([(-0.112, 1.384, z), (-0.112, 1.500, z), (-0.276, 1.850, z), (-0.276, 2.463, z), (0.961, 3.700, z), (xe - 0.040, 3.700, z)], 0.075)
    R([(-0.276, 1.975, z), (1.049, 3.300, z), (xe - 0.040, 3.300, z)], 0.075)
    for x, y in SC:
        R([(x, y - 0.030, z), (x, x + 2.739, z)])
    for y in (3.700, 3.300):
        X.plate(bm, (xe, y, z + 0.0032), EX, EY, EZ, rpoly(X.rect(-0.052, -0.021, 0.022, 0.021), 0.012, 4), 0.006, [circ(0, 0, 0.0065, 14)], r=0.001)
    out.append(rail(coll, M, "561-89-86950", G2, bm))
    for x, y in [(-0.112, 1.412)] + SC:
        out += X.clamp(coll, M, G2, (x, y, z), EZ)
    for y in (3.700, 3.300):
        out += X.bolt(coll, M, G2, "01010-81245", "01643-31232", 0.012, 0.045, (xe, y, z + 0.0092), EZ)
        out += X.nut_w(coll, M, G2, "01580-11210", "01643-31232", 0.012, (xe, y, z - 0.003), -EZ)
    return out


# ================================================================ подушки и подкос
def cushion_set(coll, M, fig, p, a, plate_t, top_gap, bolt=None):
    """Узел подушки: p — верх несущей плиты толщиной plate_t, a — ось вверх к прикреплённой детали; две подушки 566-54-12212, втулка 21910, шайбы-тарелки 21920."""
    out = []; p, a = V(p), V(a).normalized(); h, r = 0.022, 0.032
    prof = [(0.0145, 0.0), (r - 0.004, 0.0), (r, 0.004), (r, h - 0.004), (r - 0.004, h), (0.0145, h)]
    for q, d in ((p, a), (p - a * plate_t, -a)):
        bm = bmesh.new(); X.rev(bm, q + d * 0.0002, d, prof, 32); out.append(X.obj(coll, M, "cushion", "566-54-12212", fig, bm, "ext_rubber", 1150.0))
        bm = bmesh.new(); X.rev(bm, q + d * (h + 0.0004), d, [(0.0108, 0.0), (0.036, 0.0), (0.0365, 0.0005), (0.0365, 0.004), (0.036, 0.0045), (0.0108, 0.0045)], 32); out.append(X.obj(coll, M, "plate_round", "566-54-21920", fig, bm, "ext_zinc"))
    L = 2 * h + plate_t; bm = bmesh.new(); X.rev(bm, p + a * h, -a, [(0.0106, 0.0), (0.0142, 0.0), (0.0142, L), (0.0106, L)], 24); out.append(X.obj(coll, M, "bushing", "566-54-21910", fig, bm, "ext_zinc"))
    return out, h + 0.0050


def mounts(coll, M):
    out = []
    # верх: 2 болта М20×150 сверху через верхнюю ступень (рис. 475 поз. 8, 11), подушки на полках рамы
    for x, z in PADS:
        L, g = cushion_set(coll, M, G1, (x, Y_PAD, z), EY, 0.012, 0); out += L
        out += X.bolt(coll, M, G1, "01011-82015", None, 0.020, 0.150, (x, BX["y2"] + 0.0062, z), EY)
        bm = bmesh.new(); X.plate(bm, (x, BX["y2"], z), EX, EZ, EY, rpoly(X.rect(-0.022, -0.022, 0.022, 0.022), 0.005, 3), 0.006, [circ(0, 0, 0.0105, 16)], r=0.001); out.append(X.obj(coll, M, "plate_lock", "566-54-21931", G1, bm, "ext_zinc"))
        # проставка от тарелки верхней подушки до листа ступени
        bm = bmesh.new(); X.rev(bm, V((x, Y_PAD + g, z)), EY, [(0.0108, 0.0), (0.020, 0.0), (0.020, BX["y2"] - T - Y_PAD - g), (0.0108, BX["y2"] - T - Y_PAD - g)], 24); out.append(X.obj(coll, M, "step_upper_boss", "561-89-86933", G1, bm, "ext_yellow"))
        out += X.nut_w(coll, M, G1, "01580-12016", "01643-32060", 0.020, (x, Y_PAD - 0.012 - g, z), -EY)
    # низ лестницы: 2 болта сверху через опорную плиту, подушки на полке площадки 86920
    for x, z in LOWP:
        L, g = cushion_set(coll, M, G1, (x, Y_TAB, z), EY, 0.010, 0); out += L
        bm = bmesh.new(); X.plate(bm, (x, 1.364, z), EX, EZ, EY, rpoly(X.rect(-0.022, -0.022, 0.022, 0.022), 0.005, 3), 0.006, [circ(0, 0, 0.0105, 16)], r=0.001); out.append(X.obj(coll, M, "plate_lock", "566-54-21931", G1, bm, "ext_zinc"))
        out += X.bolt(coll, M, G1, "01011-82015", None, 0.020, 0.150, (x, 1.3702, z), EY)
        out += X.nut_w(coll, M, G1, "01580-12016", "01643-32060", 0.020, (x, Y_TAB - 0.010 - g, z), -EY)
        bm = bmesh.new(); X.rev(bm, V((x, 1.4985, z)), EY, [(0.0, -0.010), (0.0165, -0.010), (0.0180, -0.006), (0.0180, 0.001), (0.0225, 0.001), (0.0225, 0.003), (0.020, 0.0045), (0.0, 0.0045)], 28)
        out.append(X.obj(coll, M, "cap", "09415-03614", G1, bm, "ext_rubber", 1150.0))
    # подкос 561-89-6A970
    a, d = V(STRUT[0]), V(STRUT[1]); ax = (a - d).normalized(); L0 = (a - d).length
    bm = bmesh.new()
    X.rev(bm, d - ax * 0.078, ax, [(0.0, 0.0), (0.0092, 0.0), (0.0100, 0.0015), (0.0100, 0.155), (0.0105, 0.160), (0.0105, 0.205), (0.022, 0.215), (0.0243, 0.222), (0.0243, L0 + 0.156 - 0.222), (0.022, L0 + 0.156 - 0.215),
                                 (0.0105, L0 + 0.156 - 0.205), (0.0105, L0 + 0.156 - 0.160), (0.0100, L0 + 0.156 - 0.155), (0.0100, L0 + 0.156 - 0.0015), (0.0092, L0 + 0.156), (0.0, L0 + 0.156)], 32)
    out.append(X.obj(coll, M, "rod", "561-89-6A970", G1, bm, "ext_yellow"))
    for p, s, npn in ((a, 1, "01597-02016"), (d, -1, "01597-02016")):
        t = 0.010; o = p + ax * (t / 2); L, g = cushion_set(coll, M, G1, o, ax, t, 0); out += L
        out += X.nut_w(coll, M, G1, npn, "01643-32060", 0.020, o + ax * g if s > 0 else o - ax * (t + g), ax * s)
        q = o - ax * (t + g) if s > 0 else o + ax * g
        L2 = X.nut_w(coll, M, G1, "01583-12012", "01643-32060", 0.020, q, -ax * s, 0.012); out += L2
        bm = bmesh.new(); FST.nut(bm, q - ax * s * 0.0150, -ax * s, 0.020, 0.012, conv=_bl); out.append(X.F._obj(coll, M, "nut@01583-12012@%s" % G1, bm, "zinc", X.STEEL, True))
    return out


Y_TAB = 1.3265                                                      # верх полки площадки под подушками


# ================================================================ 561-89-86920 — нижняя площадка
def lower_platform(coll, M):
    bm = bmesh.new(); t = 0.006; x9 = -0.3045
    fl = [(-1.081, 5.010), (x9, 5.010), (x9, ZF - 0.0065), (-0.6415, ZF - 0.0065), (-1.080, 5.4675)]
    X.floor(bm, fl, PY1, T, grip(fl, 0.0, 0.018), LIP)
    # борт: левая сторона — скос — перед до подступенка; снизу слева дуга к бамперу (IMG_1591)
    P = path2([(-1.086, 5.005), (-1.086, 5.470), (-0.640, ZF), (-0.236, ZF)], 0.012, 4); S = P[-1][0]; h = PYR - PY0; sr = S - 0.078
    arc = [(0.10 + 0.30 * k / 12, -0.012 + 0.030 * math.sin(math.pi * k / 12)) for k in range(13)]
    ctr = [(0, -0.055), (0.05, -0.050)] + arc + [(0.465, 0.0), (S, 0.0), (S, h), (sr, h), (sr, PY1 - PY0), (0, PY1 - PY0)]
    hs = []
    def sp(p):
        best, bd = 0, 9
        for i in range(1, len(P)):
            a, b = V((P[i - 1][1], P[i - 1][2], 0)), V((P[i][1], P[i][2], 0)); e = b - a
            if e.length < 1e-6: continue
            k = max(0, min(1, (V((p.x, p.z, 0)) - a).dot(e) / e.length_squared)); q = (a + e * k - V((p.x, p.z, 0))).length
            if q < bd: bd, best = q, P[i - 1][0] + k * e.length
        return best
    for c, n in plat_clamps():
        e = EY.cross(n).normalized(); q = c - n * RR
        for s in (-1, 1):
            hs.append(circ(sp(q + e * (s * 0.0512)), c.y - PY0, 0.009, 16))
    for q in STEP_B:
        hs.append(circ(sp(q), q.y - PY0, 0.007, 14))
    for z in (5.185, 5.315):
        hs.append(circ(sp(V((-1.086, 0, z))), PLATE_Y - PY0, 0.0055, 12))
    X.bent(bm, ctr, hs, t, [(s, a, b, w) for s, a, b, w in P], lambda a, b, v: V((a, PY0 + v, b)))
    # зубчатая кромка пола по скосу (IMG_1591)
    p0 = V((-1.086, 0, 5.470)) + PN * 0.0004; k = 34; w = 0.44 / k
    cc = [(0.0, -0.022), (0.44, -0.022)] + [q for i in range(k, 0, -1) for q in ((i * w - 0.001, -0.002), (i * w - 0.004, 0.002), (i * w - 0.009, 0.002), (i * w - 0.012, -0.002))]
    X.plate(bm, p0 + PE * 0.03 + EY * PY1, PE, EY, PE.cross(EY), cc, 0.004, r=0.0)
    # подступенок с перфорированной полкой
    X.plate(bm, (-0.3045, 0, 0), EZ, EY, EX, X.rect(5.006, PY1 - 0.03, ZF - 0.0065, PYR - T), t, r=0.0)
    lp = [(-0.312, 5.006), (-0.236, 5.006), (-0.236, ZF - 0.0065), (-0.312, ZF - 0.0065)]
    X.plate(bm, (0, PYR - T, 0), EX, EZ, EY, lp, T, X.perf(lp, HR, HU, HV, 0.014, a0=math.pi / 2, seg=10), r=0.001)
    # полка под подушки лестницы, щёки и задний лист к бамперу (6 болтов М16×35)
    tab = rpoly([(-0.300, 5.006), (-0.020, 5.006), (-0.020, 5.330), (-0.060, 5.385), (-0.020, 5.440), (-0.020, ZF - 0.0065), (-0.300, ZF - 0.0065)], [0.0, 0.01, 0.02, 0.03, 0.02, 0.01, 0.0], 4)
    X.plate(bm, (0, Y_TAB - 0.010, 0), EX, EZ, EY, tab, 0.010, [circ(x, z, 0.0148, 24) for x, z in LOWP], r=0.0015)
    for z in (5.030, 5.385, ZF - 0.0125):
        X.plate(bm, (0, 0, z), EX, EY, EZ, [(-0.2985, PY0 - 0.018), (-0.232, PY0 - 0.018), (-0.100, 1.180), (-0.022, Y_TAB - 0.012), (-0.2985, Y_TAB - 0.012)], t, r=0.0)
    X.plate(bm, (0, 0, 5.0002), EX, EY, EZ, rpoly(X.rect(-1.078, 1.115, -0.108, 1.255), 0.006, 2), 0.010, [circ(x, y, 0.009, 14) for x, y in BUMP_B], r=0.001)
    for x in (-0.86, -0.60, -0.42):                                    # рёбра под полом
        X.boxv(bm, (x, PY1 - T - 0.06, 5.0105), EX, EY, EZ, 0.006, 0.06, 0.40 if x < -0.7 else 0.675)
    for c, n in plat_clamps():
        e = EY.cross(n).normalized(); q = c - n * (RR + t)
        for s in (-1, 1):
            FST.nut(bm, q + e * (s * 0.0512), -n, 0.016, 0.013, conv=_bl)
    for q in STEP_B:
        FST.nut(bm, q - PN * t, -PN, 0.012, 0.010, conv=_bl)
    out = [X.obj(coll, M, "step_lower", "561-89-86920", G2, bm, "ext_yellow")]
    for i, (x, y) in enumerate(BUMP_B):
        out += X.bolt(coll, M, G9 if i < 2 else G2, "01010-81635", "01643-31645", 0.016, 0.035, (x, y, 5.0102), EZ)
    # 561-89-85990 — крышка на левом борту, 2 болта М10×25 (рис. 476 поз. 12)
    bm = bmesh.new(); X.plate(bm, (-1.0862, 0, 0), EZ, EY, -EX, rpoly(X.rect(5.160, PLATE_Y - 0.095, 5.340, PLATE_Y + 0.018), 0.012, 3), 0.003, [circ(z, PLATE_Y, 0.0055, 12) for z in (5.185, 5.315)], r=0.0008)
    out.append(X.obj(coll, M, "plate", "561-89-85990", G2, bm, "ext_yellow"))
    for z in (5.185, 5.315):
        out += X.bolt(coll, M, G2, "01010-81025", "01643-31032", 0.010, 0.025, (-1.0892, PLATE_Y, z), -EX)
    return out


PLATE_Y = 1.232
BUMP_B = [(-1.020, 1.180), (-0.800, 1.180), (-0.690, 1.180), (-0.520, 1.180), (-0.350, 1.180), (-0.160, 1.180)]
Q0 = V((-1.086, 1.175, 5.470))
STEP_W, STEP_A = 0.390, 0.058
STEP_B = [Q0 + PE * a for a in (0.100, 0.160, 0.346, 0.406)]           # болты гуськов подвесной ступени на скосе (IMG_1591: 2 + 2)


def plat_clamps():
    return [(V((-0.514, 1.190, ZP)), EZ), (V((-0.344, 1.190, ZP)), EZ), (V((-1.086 - RR, 1.190, 5.380)), -EX), (V((-1.086 - RR, 1.190, 5.100)), -EX)]


def platform_rails(coll, M):
    out = []; R = lambda bm, pts, b=0.07: X.tube(bm, pts, RR, b)
    x = -1.086 - RR; bm = bmesh.new()                                 # 561-89-86970: дуга у бампера, верх 2,235, перемычка (рис. 476 поз. 15)
    R(bm, [(x, 1.160, 5.100), (x, 1.330, 5.100), (x, 1.470, 5.175), (x, 2.235, 5.175), (x, 2.235, 5.475), (x, 1.470, 5.475), (x, 1.330, 5.380), (x, 1.160, 5.380)])
    out.append(rail(coll, M, "561-89-86970", G2, bm))
    bm = bmesh.new(); z = ZP                                          # 561-89-86991: стойка с изломом, вторая нога, конец у стойки поручня лестницы
    R(bm, [(-0.514, 1.160, z), (-0.514, 1.290, z), (-0.582, 1.450, z), (-0.582, 2.270, z), (-0.296, 2.270, z)], 0.06)
    R(bm, [(-0.582, 1.500, z), (-0.420, 1.500, z), (-0.344, 1.290, z), (-0.344, 1.160, z)], 0.07)
    out.append(rail(coll, M, "561-89-86991", G2, bm))
    for c, n in plat_clamps():
        out += X.clamp(coll, M, G2, c, n)
    return out


# ================================================================ подвесные ступени
def hanging_step(coll, M, fig, o, e, n, y0, y1, y2, W, pns, D=0.120, g0=0.002):
    """Подвесная ступень (561-54-88201 / 561-54-8A430): гуськи pns[0] / pns[1] (лист 8 мм), резиновые щёки pns[2], решётки 569-54-8A550.
    o — точка плоскости крепления (левый край), e — вдоль, n — наружу; y0 — болты гуськов, y1 / y2 — верх верхней и нижней решёток, W — ширина по наружным сторонам щёк."""
    o, e, n = V(o), V(e), V(n); out = []; H = 0.045; t = 0.008; tr = 0.010; dc = 0.058                                 # g0 — зазор от плоскости крепления до решётки, dc — ось щеки по выносу
    at = lambda a, y, d: V((o.x, 0, o.z)) + e * a + n * d + EY * y
    L = W - 2 * (t + tr)
    for s, pn in ((0, pns[0]), (1, pns[1])):
        a0 = 0.0 if s == 0 else W; sg = 1 if s == 0 else -1
        # щека гуська: плоскость (n, y); от борта вперёд и вниз; отгиб лежит на борту под болты
        w = 0.075; top = y0 + 0.036; cx = dc + w / 2; r = 0.070
        prof = [(t, y0 - 0.036), (t, top), (cx, top), (cx, y1 - H - 0.012), (dc - w / 2, y1 - H - 0.012), (dc - w / 2, y0 - 0.036)]
        bm = bmesh.new()
        X.plate(bm, at(a0, 0, 0), n, EY, n.cross(EY), rpoly(prof, [0.0, 0.0, r, 0.006, 0.006, 0.035], 7), t if n.cross(EY).dot(e) * sg > 0 else t, [circ(dc + q, y1 - H / 2, 0.0055, 12) for q in (-0.022, 0.022)], r=0.0012) \
            if n.cross(EY).dot(e) * sg > 0 else X.plate(bm, at(a0, 0, 0) + e * (sg * t), n, EY, n.cross(EY), rpoly(prof, [0.0, 0.0, r, 0.006, 0.006, 0.035], 7), t, [circ(dc + q, y1 - H / 2, 0.0055, 12) for q in (-0.022, 0.022)], r=0.0012)
        ta = [(0.0, y0 - 0.036), (0.124, y0 - 0.036), (0.124, y0 + 0.036), (0.0, y0 + 0.036)]
        hh = [circ(q, y0, 0.007, 14) for q in TB]
        X.plate(bm, at(a0, 0, 0.0002), e * sg, EY, (e * sg).cross(EY) if (e * sg).cross(EY).dot(n) > 0 else (e * sg).cross(EY), rpoly(ta, [0.0, 0.018, 0.018, 0.0], 4), t, hh, r=0.0012) if (e * sg).cross(EY).dot(n) > 0 \
            else X.plate(bm, at(a0, 0, 0.0002 + t), e * sg, EY, (e * sg).cross(EY), rpoly(ta, [0.0, 0.018, 0.018, 0.0], 4), t, hh, r=0.0012)
        out.append(X.obj(coll, M, "step_bracket", pn, fig, bm, "ext_black"))
        for q in TB:
            out += X.bolt(coll, M, fig, "01010-81235", "01643-31232", 0.012, 0.035, at(a0 + sg * q, y0, t + 0.0002), n)
        # резиновая щека между решётками
        ai = a0 + sg * t; bm = bmesh.new(); ex = n.cross(EY); of = 0.0 if ex.dot(e) * sg > 0 else tr
        X.plate(bm, at(ai + sg * of, 0, 0), n, EY, ex, rpoly(X.rect(dc - 0.0375, y2 - H - 0.004, dc + 0.0375, y1 + 0.002), 0.004, 2), tr, [circ(dc + q, y - H / 2, 0.0055, 12) for q in (-0.022, 0.022) for y in (y1, y2)], r=0.0015)
        out.append(X.obj(coll, M, "step_rubber", pns[2], fig, bm, "ext_rubber", 1200.0))
        # нижние накладки 428-T86-1650 и болты
        bm = bmesh.new(); of = 0.0 if ex.dot(-e) * sg > 0 else 0.004
        X.plate(bm, at(ai - sg * of, 0, 0), n, EY, ex, rpoly(X.rect(dc - 0.036, y2 - H + 0.004, dc + 0.036, y2 - 0.004), 0.004, 2), 0.004, [circ(dc + q, y2 - H / 2, 0.0055, 12) for q in (-0.022, 0.022)], r=0.0008)
        out.append(X.obj(coll, M, "step_plate", "428-T86-1650", fig, bm, "ext_black"))
        for q in (-0.022, 0.022):
            out += X.bolt(coll, M, fig, "01010-81045", "01643-31032", 0.010, 0.045, at(a0, y1 - H / 2, dc + q), -e * sg)
            out += X.bolt(coll, M, fig, "01010-81040", "01643-31032", 0.010, 0.040, at(ai - sg * 0.004, y2 - H / 2, dc + q), -e * sg)
            for y in (y1, y2):                                         # проставки 8A590 в резине
                bm = bmesh.new(); X.rev(bm, at(ai, y - H / 2, dc + q), e * sg, [(0.0051, 0.0002), (0.0054, 0.0002), (0.0054, tr - 0.0002), (0.0051, tr - 0.0002)], 16); out.append(X.obj(coll, M, "spacer", "569-54-8A590", fig, bm, "ext_zinc"))
    for y in (y1, y2):
        bm = bmesh.new(); X.grating(bm, at(t + tr, y, g0), e, n, L, D, H); cut = bmesh.new()
        for a in (t + tr - 0.001, t + tr + L + 0.001):
            for q in (-0.022, 0.022):
                s = 1 if a < 0.1 else -1; X.rev(cut, at(a, y - H / 2, dc + q), e * s, [(0.0, 0.0), (0.0043, 0.0), (0.0043, 0.012), (0.0, 0.012)], 12)
        X.boolean(bm, cut); o_ = X.obj(coll, M, "step_grating", "569-54-8A550", fig, bm, "ext_black"); out.append(o_)
    for o_ in out:                                                    # крепёж боковин окрашен чёрным (IMG_1591)
        if o_.name.split("@")[0] in ("bolt", "washer") and "01010-810" in o_.name or o_.name.startswith("washer@01643-31032"):
            o_.data.materials.clear(); o_.data.materials.append(M["ext_black"]); o_["own_paint"] = 1
    return out


TB = (0.042, 0.102)                                                 # болты лапки от наружного края щеки (IMG_1612, IMG_1591)


# ================================================================ трап и крышки R.H., крышки L.H.
KC = (4.870 - 4.486) / (3.100 - 1.345)                                # лицо стойки рамы (hd785_frame: 4,87 при y 1,345 → 4,486 при 3,10); крышка R.H. по IMG_1612 × IMG_1591: 4,885 при 1,33, 4,697 при 2,22
zC = lambda y: 4.8712 - KC * (y - 1.345)
NC = V((0, KC, 1.0)).normalized(); UC = V((0, 1.0, -KC)).normalized(); K = UC.y
zL = lambda y: 4.775 + 0.160 * (3.050 - y)                             # ось перил трапа R.H. (4 точки, расхождение 6…11 мм)


def cover(coll, M, pn, fig, poly, holes, win, bolts, bpn="01010-81225", tag="cover"):
    """Крышка — лист 3,2 мм по наклонной грани стойки, контур (x, y) машины; отбортовка 20 мм назад по бокам."""
    t = 0.0032; y0 = 2.0; o = V((0, y0, zC(y0))) + NC * 0.0006; bm = bmesh.new(); f = lambda P: [(x, (y - y0) / K) for x, y in P]
    X.plate(bm, o, EX, UC, NC, f(rpoly(poly, 0.010, 3)), t, [f(circ(x, y, 0.007, 14)) for x, y in bolts] + [f(w) for w in win], r=0.001)
    out = [X.obj(coll, M, tag, pn, fig, bm, "ext_yellow")]
    for x, y in bolts:
        out += X.bolt(coll, M, fig, bpn, "01643-31232" if "812" in bpn else "01643-31032", 0.012 if "812" in bpn else 0.010, 0.025 if "812" in bpn else 0.030, V((x, y, zC(y))) + NC * (0.0006 + t), NC)
    return out


def covers(coll, M):
    out = []
    # R.H. 561-54-86625: низ x −1,712…−1,163 → по мерке ширины 0,55 м; сверху уже (уступ у опоры фар, рис. 470)
    lo = [(-1.674, 1.334), (-1.125, 1.334), (-1.125, 3.005), (-1.440, 3.005), (-1.440, 2.352), (-1.658, 2.352)]   # край x −1,674 / −1,658, низ y 1,33 — IMG_1612 × IMG_1591 (было −1,690, 1,362)
    win = rpoly(X.rect(-1.330, 1.520, -1.215, 1.800), 0.010, 3)
    out += cover(coll, M, "561-54-86625", H2, lo, None, [win], [(-1.560, 1.420), (-1.165, 1.420), (-1.560, 2.240), (-1.160, 2.240), (-1.390, 2.850), (-1.160, 2.850)])
    bm = bmesh.new(); y0 = 1.500; o = V((0, y0, zC(y0))) - NC * 0.0026                       # крышка окна рамы за вырезом (IMG_1591: лист и болт в окне)
    X.plate(bm, o, EX, UC, NC, X.rect(-1.345, 0.0, -1.200, 0.32), 0.003, r=0.0); out.append(X.obj(coll, M, "cover_window", "(без номера) window plate", H2, bm, "ext_yellow"))
    # L.H. 561-89-85950: x 1,085…1,545, y 1,362…2,340, окно под опору подкоса (рис. 461)
    lo = [(1.095, 1.362), (1.560, 1.362), (1.560, 2.340), (1.095, 2.340)]; win = rpoly(X.rect(1.308, 1.386, 1.506, 1.672), 0.008, 3)
    out += cover(coll, M, "561-89-85950", H1, lo, None, [win], [(1.150, 1.415), (1.527, 1.415), (1.180, 2.200), (1.460, 2.200)])
    # L.H. 561-89-85960 с уступом под полки лестницы и пластина 569-54-81391
    lo = [(1.108, 2.352), (1.440, 2.352), (1.440, 3.000), (1.108, 3.000)]
    win = rpoly(X.rect(1.130, 2.700, 1.425, 2.985), 0.012, 3)
    out += cover(coll, M, "561-89-85960", H1, lo, None, [win], [(1.150, 2.420), (1.400, 2.420)])
    return out


def rh_ladder(coll, M):
    """561-54-8B370: две петли из труб Ø34 (перила и тетива), 5 ступеней с перфорацией, 4 лапы; шаг ступеней 0,335 (IMG_1612 × IMG_1591)."""
    bm = bmesh.new(); R = lambda pts, b=0.07: X.tube(bm, pts, RR, b)
    f0, f1 = 0.0, -0.088                                              # перила — линия zL, тетива на 88 мм позади (ступени z 4,726 при y 2,74 … 4,935 при 1,41)
    xl, xr = -1.630, -1.185; YT = 3.050; YB = 1.402
    zf = lambda y, d: zL(y) + d
    for x, s in ((xl, 1), (xr, -1)):
        xi = x + s * 0.026                                            # тетива чуть ближе к середине
        R([(x, YT, 4.632), (x, YT, zf(YT, f0)), (x, YB, zf(YB, f0)), (xi, YB, zf(YB, f1)), (xi, 2.985, zf(2.985, f1))], 0.085)
        R([(xi, 2.985, zf(2.985, f1)), (xi, YT - 0.002, zf(YT, f1 + 0.003))], 0.0)
        for y in (2.600, 1.470):                                       # лапы к стойке: труба и пластина с болтом М12×35
            R([(xi, y, zf(y, f1)), (xi + s * 0.045, y, zC(y) + 0.014)], 0.0)
            p = V((xi + s * 0.060, y, zC(y))) + NC * 0.0042
            X.plate(bm, p, EX, UC, NC, rpoly(X.rect(-0.034, -0.026, 0.046, 0.026), 0.010, 3), 0.008, [circ(0.024 * s if False else 0.026, 0, 0.007, 14)], r=0.001)
    for k in range(5):
        y = 2.740 - 0.335 * k; z0, z1 = zf(y, -0.150), zf(y, -0.024)
        tr = [(xl + 0.012, z0), (xr - 0.012, z0), (xr - 0.012, z1), (xl + 0.012, z1)]
        X.pan(bm, tr, y - 0.028, y, 0.004, X.perf(tr, 0.0095, 0.045, 0.045, 0.022, seg=12), R=0.006, nr=3, rc=0.0085, lip=LIP)
    out = [X.obj(coll, M, "ladder_rh", "561-54-8B370", H2, bm, "ext_yellow")]
    for x, s in ((xl, 1), (xr, -1)):
        for y in (2.600, 1.470):
            out += X.bolt(coll, M, H2, "01010-81235", "01643-31232", 0.012, 0.035, V((x + s * 0.026 + s * 0.060 + 0.026, y, zC(y))) + NC * 0.0123, NC)
    return out


def bumper_steps(coll, M):
    """R.H.: 561-54-8A810 под бампером и подвесная ступень 561-54-8A430 (рис. 470 поз. 7–21)."""
    out = []; bm = bmesh.new(); y1 = 1.099; z0, z1 = 4.800, 5.105; x0, x1 = -1.600, -1.150; BS = [-1.585 + q for q in TB] + [-1.585 + 0.420 - q for q in TB]
    c = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    X.pan(bm, c, y1 - 0.062, y1 - 0.0005, 0.005, grip([(x0, 4.99), (x1, 4.99), (x1, z1), (x0, z1)], 0.0, 0.020) + [circ(x, z, 0.007, 14) for x in (-1.52, -1.23) for z in (4.850, 4.955)], R=0.008, nr=3, rc=0.012, lip=LIP)
    holes_cut(bm, [((x, 1.066, z1), EZ, 0.014, 0.006) for x in BS])
    for x in BS:
        FST.nut(bm, V((x, 1.066, z1 - 0.005)), -EZ, 0.012, 0.010, conv=_bl)
    out.append(X.obj(coll, M, "step", "561-54-8A810", H2, bm, "ext_black"))
    for x in (-1.52, -1.23):
        for z in (4.850, 4.955):
            out += X.bolt(coll, M, H2, "01010-81225", "01643-31232", 0.012, 0.025, (x, y1 - 0.0055, z), -EY)
    out += hanging_step(coll, M, H2, (-1.585, 0, z1), EX, EZ, 1.066, 0.915, 0.545, 0.420, ("561-54-8A570", "561-54-8A560", "561-54-8A530"))
    return out


def frame_pads(coll, M):
    """Полки стойки рамы L.H. под подушки верхней коробки и опора подкоса (рис. 461, штрих) — часть рамы; ставятся с патчем рамы."""
    bm = bmesh.new()
    for x, z in PADS:
        z0 = zC(Y_PAD) + 0.0
        P = path2([(Y_PAD - 0.075, 4.712), (Y_PAD, 4.712), (Y_PAD, zC(Y_PAD) - 0.004)], 0.016, 5); S = P[-1][0]
        # гнутый лист: передняя отбортовка вниз, верхняя полка к стойке
        X.bent(bm, X.rect(0, -0.085, S, 0.085), [circ(0.075 - 0.032 + 0.016 * math.pi / 2 + (4.712 - 0.016 - z), 0.0, 0.0148, 20)], 0.012, P, lambda a, b, v: V((x + v, a, b)), r=0.001)
    d = V(STRUT[1]); ax = (V(STRUT[0]) - d).normalized(); u = EX; w = u.cross(ax).normalized()
    X.plate(bm, d - ax * 0.005, u, w, u.cross(w) if u.cross(w).dot(ax) > 0 else ax, rpoly(X.rect(-0.080, -0.060, 0.080, 0.060), 0.006, 2), 0.010, [circ(0, 0, 0.0148, 24)], r=0.001)
    for sx in (-0.088, 0.080):                                        # щёки короба вокруг гнезда (IMG_1612: чёрная ниша y 1,39…1,67)
        X.plate(bm, (d.x + sx, 0, 0), EZ, EY, EX, [(zC(1.392) - 0.004, 1.392), (zC(1.392) + 0.115, 1.392), (zC(1.392) + 0.115, 1.500), (zC(1.665) + 0.045, 1.665), (zC(1.665) - 0.004, 1.665)], 0.008, r=0.0)
    X.boxv(bm, (d.x - 0.080, 1.392, zC(1.392) - 0.004), EX, EY, EZ, 0.160, 0.008, 0.117)
    return [X.obj(coll, M, "frame_pads", "561-46-8A001", "J3100-118001", bm, "ext_black")]


def box_mirror(coll, M):
    """Круглое зеркало 569-54-8C330 на стойке 561-89-8A780 (рис. 475 поз. 34–39): центр (1,24; 3,60; 6,13) — IMG_1612 × IMG_1591."""
    import hd785_cab_step as CS
    p = V((1.223, 0, ZP)); c = V((1.240, 3.640, 6.120)); n = V((-0.995, -0.080, -0.050)).normalized(); h = c - n * 0.090; d = EZ; e = -EX   # IMG_1612: диск стоит ребром к камере (mirfit −0,999; 0,03; −0,01); было −0,93; −0,30; −0,21
    a = V((p.x, 3.640, p.z)) + d * (RR + 0.013); b = V((p.x, 3.470, p.z)) + d * (RR + 0.013)
    return CS.round_mirror(coll, M, G1, c, n, [h + n * 0.004, h + EY * 0.030 - n * 0.05, a + d * 0.05, a], [a + d * 0.16 + EY * 0.020, b + d * 0.02, b],
                           [((p.x, 3.615, p.z), d, e), ((p.x, 3.500, p.z), d, e)], stay_pn="561-89-8A780")


def build_stairway(coll, M):
    X.mats(M); n0 = len(coll.objects)
    upper_box(coll, M); box_rail(coll, M); ladder(coll, M); ladder_rail(coll, M); mounts(coll, M); lower_platform(coll, M); platform_rails(coll, M)
    hanging_step(coll, M, G2, Q0 + PE * STEP_A, PE, PN, Q0.y, 0.915, 0.545, STEP_W, ("561-54-88210", "561-54-88220", "561-54-8A540"))
    box_mirror(coll, M); covers(coll, M); rh_ladder(coll, M); bumper_steps(coll, M)
    return list(coll.objects)[n0:]


def build_with_pads(coll, M):
    build_stairway(coll, M); frame_pads(coll, M)
