"""Komatsu HD785-7 — задняя панель: фонари E0302-021001 (кронштейн) и E0302-010002 (фонари, фары заднего хода, зуммер), болты
E0302-010003, камера заднего вида (W3155-002001), инжекторы автосмазки W3122-010005 (балка, 2 блока по 9, рукава), таблички на цилиндрах подвески.

Источники: рис. 236, 237, 240, 520, 742; фото IMG_1620 (камера восстановлена по раме v3). Перенос на раму v3 и «было → стало» —
docs/measure/rear_panel.md. Числа рамы — hd785_frame_dims (FD).
Оси машины: x — влево (+), y — вверх, z — вперёд; задняя сторона — (−z).
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame as F  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

GB, GL, GI, GM, GG = "E0302-021001", "E0302-010002", "W3122-010005", "W3155-002001", "E0302-010003"
XW = FD.HORN_X[0]                                                      # внутренняя грань рога, |x|
# --- плита 561-86-82713 (рис. 236 в масштабе 1208 пкс/м, место — рис. 240 и IMG_1620)
YP, TP, ZP0, ZP1, XP = 2.370, 0.0032, -2.351, -2.516, 0.565            # верх, толщина, передний и задний край, полудлина
CUS = (0.533, -2.427)                                                  # подушки 565-03-11270 (x, z)
KEY = (0.181, -0.002, -0.184, -0.356)                                  # ключевые отверстия: круг z −2,387, конец паза −2,419
REV_X = (KEY[0], KEY[3])                                               # фары заднего хода стоят в крайних (рис. 237)
LX, LYC, LW, LH = (0.3625, 0.1955, 0.0, -0.1955, -0.3625), YP - 0.129, 0.158, 0.147      # фонари: центры x, высота центра, ширина, высота
LBOLT, ZLB = (0.431, 0.279, 0.127, 0.056, -0.056, -0.127, -0.279, -0.431), (-2.468, -2.4325)      # болты М8×25: задний ряд занят, передний свободен
ZF = -2.489                                                            # лицо кронштейнов фонарей
ALX, ALZ, ALH, ALD = -0.185, -2.381, 0.080, 0.0767                     # зуммер: центр x, ось болтов z, высота, полушаг болтов
CAM = 0.005                                                            # камера
TOPB = ((0.095, -2.4395), (0.095, -2.4945), (-0.0915, -2.4395), (-0.0915, -2.4945), (-0.176, -2.4955), (-0.236, -2.4955))      # бобышки на верху плиты
# --- площадки рамы и кронштейны
PADY, ZPAD, PADW, XLEG = (2.294, 2.234), -2.436, 0.030, 0.589          # две площадки 30 × 30 на борт (рис. 240, 742); |x| лица площадки
GND = ((2.292, -2.404), (2.244, -2.407))                               # бобышки М10 на левом роге (рис. 240)
# --- балка и инжекторы (рис. 742, IMG_1620; Lincoln SL-V)
BY0, BY1, ZB, XB = 1.966, 2.056, -2.327, 0.543                         # балка 561-95-83141: низ, верх, задняя грань стенки, полудлина
BHX, BHM, ZBH = (0.520, 0.475), (-0.164, -0.210), ZB + 0.028           # отверстия полки: концы, стойка 12; их z
INJ, PT, YM, MZ = (0.261, -0.2585), 0.032, 2.020, 0.035                # центры блоков, шаг, ось крепления коллектора, глубина коллектора
ML = 9 * PT + 0.010                                                    # длина коллектора 298
ZMC, ZBF = ZB - 0.0002 - MZ / 2, ZB - 0.0352                           # ось коллектора; задняя грань корпусов инжекторов
YO, ZE = YM - 0.054, ZBF - 0.0160                                      # выход инжектора; ось угольника 561-95-63250
SR_R = 0.1523                                                          # таблички: по корпусу цилиндра 8B111 (замер лучами 0,1519)
R_ = -EZ                                                               # наружу (назад)


def rr(w, h, r, cx=0.0, cy=0.0, n=5):
    """Прямоугольник со скруглёнными углами; число точек постоянно (для сечений переменной формы)."""
    return [(cx + sx * (w / 2 - r) + r * math.cos(math.radians(a0 + 90.0 * k / n)), cy + sy * (h / 2 - r) + r * math.sin(math.radians(a0 + 90.0 * k / n)))
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for k in range(n + 1)]


def loops(bm, L):
    """Замкнутая оболочка из колец L (одинаковое число точек), кольцо последнее — первое."""
    n = len(L[0])
    for A, B in zip(L, L[1:] + L[:1]):
        for k in range(n):
            bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))


def weld_ring(bm, c, eu, ev, en, w, h, r, leg):
    """Угловой шов по периметру прямоугольника w × h на плоскости (c; eu, ev), нормаль en."""
    def ring(d, t):
        return [bm.verts.new(_bl(V(c) + V(eu) * a + V(ev) * b + V(en) * t)) for a, b in rr(w + 2 * d, h + 2 * d, r + d, n=4)]
    loops(bm, [ring(-0.0003, 0.0001), ring(leg, 0.0001), ring(leg * 0.42, leg * 0.42), ring(-0.0003, leg)])


def spline(pts, t0, t1, ds=0.006):
    """Кубический сплайн с заданными касательными на концах (форма упругой линии через точки закрепления)."""
    P = np.array([list(p) for p in pts], float); h = np.linalg.norm(np.diff(P, axis=0), axis=1); n = len(P)
    A = np.eye(n); b = np.zeros((n, 3)); b[0] = np.array(t0, float) / np.linalg.norm(t0); b[-1] = np.array(t1, float) / np.linalg.norm(t1)
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]
        b[i] = 3 * (h[i] * (P[i] - P[i - 1]) / h[i - 1] + h[i - 1] * (P[i + 1] - P[i]) / h[i])
    m = np.linalg.solve(A, b); out = [P[0]]
    for i in range(n - 1):
        k = max(3, int(math.ceil(h[i] / ds)))
        for t in np.arange(1, k + 1) / k:
            out.append((2 * t ** 3 - 3 * t ** 2 + 1) * P[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * P[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])
    return np.array(out)


def bend_r(P):
    """Наименьший радиус изгиба линии."""
    a, b = P[1:-1] - P[:-2], P[2:] - P[1:-1]; la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
    w = np.arccos(np.clip((a * b).sum(1) / la / lb, -1, 1)); return float(((la + lb) / 2 / np.maximum(w, 1e-9)).min())


def sweep(bm, P, ro, ri=0.0, seg=14):
    """Рукав по точкам P: наружный радиус ro, внутренний ri (0 — сплошной)."""
    P = [V(p) for p in P]; m = len(P); T = [(P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized() for i in range(m)]
    N = T[0].orthogonal().normalized(); O, I = [], []
    for i in range(m):
        N = (N - T[i] * N.dot(T[i])).normalized(); B = T[i].cross(N); d = [N * math.cos(2 * math.pi * k / seg) + B * math.sin(2 * math.pi * k / seg) for k in range(seg)]
        O.append([bm.verts.new(_bl(P[i] + q * ro)) for q in d])
        if ri > 0:
            I.append([bm.verts.new(_bl(P[i] + q * ri)) for q in d])
    if ri > 0:
        loops(bm, O + I[::-1]); return
    for A, C in zip(O[:-1], O[1:]):
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], C[(k + 1) % seg], C[k]))
    bm.faces.new(O[0]); bm.faces.new(O[-1][::-1])


def keyhole(x):
    a0 = math.asin(0.0056 / 0.0175)
    return ([(x + 0.0175 * math.cos(q), -2.387 + 0.0175 * math.sin(q)) for q in [-math.pi / 2 + a0 + (2 * math.pi - 2 * a0) * k / 24 for k in range(25)]]
            + [(x + 0.0056 * math.cos(q), -2.419 + 0.0056 * math.sin(q)) for q in [math.pi + math.pi * k / 8 for k in range(9)]])


def bracket(coll, M):
    """Плита 1 на двух подушках 2, кронштейны 5, площадки рамы и бобышки М10 провода массы."""
    out = []; bm = bmesh.new(); yb = YP - TP
    holes = [circ(s * CUS[0], CUS[1], 0.0056, 14) for s in (1, -1)] + [keyhole(x) for x in KEY]
    holes += [circ(x, ALZ, 0.0056, 14) for x in (0.077, -0.077, ALX + ALD, ALX - ALD)] + [circ(x, z, 0.0046, 12) for x in LBOLT for z in ZLB]
    X.plate(bm, (0, yb, 0), EX, EZ, EY, rpoly(rect(-XP, ZP1 + 0.001, XP, ZP0 - 0.001), 0.004, 3), TP, holes, r=0.001)
    for z, s in ((ZP0, -1), (ZP1, 1)):
        X.plate(bm, (0, YP - 0.0165, z), EX, EY, EZ * s, rect(-XP + 0.002, 0.0, XP - 0.002, 0.0160), TP, r=0.001)
    for x, z in TOPB:                                                  # бобышки на верху плиты (резьба М10)
        X.rev(bm, (x, YP - 0.0002, z), EY, [(0.0043, 0.0), (0.0115, 0.0), (0.0115, 0.0155), (0.0110, 0.0162), (0.0043, 0.0162)], 24)
    for x, z, *_ in HB:                                                # бобышки снизу под скобы жгута
        X.rev(bm, (x, yb + 0.0002, z), -EY, [(0.0043, 0.0), (0.0090, 0.0), (0.0090, 0.0142), (0.0043, 0.0142)], 20)
    for x in (0.077, -0.077, ALX + ALD, ALX - ALD):                    # приварные гайки болтов зуммера
        FST.nut(bm, V((x, yb + 0.0002, ALZ)), -EY, 0.010, 0.008, conv=_bl)
    out.append(X.obj(coll, M, "lamp_plate", "561-86-82713", GB, bm, "ext_black"))
    ys = yb - 0.0420                                                   # верх полки кронштейна
    for s in (1, -1):
        sx = V((s, 0, 0))
        for y in PADY:                                                 # площадка рамы: квадрат с резьбой М14 и швом
            bm = bmesh.new(); X.plate(bm, (min(s * XLEG, s * XW), 0, 0), EZ, EY, EX, rr(PADW, PADW, 0.003, ZPAD, y, 3), XW - XLEG, [circ(ZPAD, y, 0.0060, 18)], r=0.001)
            weld_ring(bm, (s * XW, y, ZPAD), EZ, EY, -sx, PADW, PADW, 0.003, 0.0048); out.append(X.obj(coll, M, "frame_pads", "561-46-8A001", "J3100-118001", bm, "ext_black"))
        bm = bmesh.new(); xi = XLEG - 0.006; zc = CUS[1]               # кронштейн 5: полка под подушку, узкая ножка к площадкам
        P = X.path2([(CUS[0] - 0.031, ys - 0.006), (xi, ys - 0.006), (xi, PADY[1] - 0.015)], 0.006, 6); S = P[-1][0]
        s1 = xi - 0.006 - (CUS[0] - 0.031) + 0.0094; zl = ZPAD - zc
        poly = rpoly([(0.025, 0.052), (0.0, 0.027), (0.001, -0.025), (0.025, -0.049), (s1, -0.049), (s1 + 0.001, zl - 0.016), (S, zl - 0.016), (S, zl + 0.016), (s1 + 0.001, zl + 0.016), (s1, 0.045)],
                     [0.005, 0.005, 0.005, 0.005, 0.004, 0.022, 0.004, 0.004, 0.028, 0.004], 6)
        X.bent(bm, poly, [circ(0.031, a, 0.0046, 14) for a in (0.040, -0.040)] + [circ(S - (y - PADY[1] + 0.015), zl, 0.0075, 16) for y in PADY], 0.006, P,
               lambda a, b, v, s=s: V((s * a, b, zc + v)), r=0.0012)
        out.append(X.obj(coll, M, "lamp_bracket", "561-06-82720", GB, bm, "ext_black"))
        c = V((s * CUS[0], ys, CUS[1])); bm = bmesh.new()              # подушка: фланец-ромб вдоль z, резина, шпилька М10
        X.plate(bm, c, EX, EZ, EY, rpoly([(-0.010, 0.051), (0.010, 0.051), (0.0215, 0.010), (0.0215, -0.010), (0.010, -0.051), (-0.010, -0.051), (-0.0215, -0.010), (-0.0215, 0.010)], 0.006, 3), 0.003, [circ(0.0, b, 0.0046, 12) for b in (0.040, -0.040)], r=0.0008)
        X.rev(bm, c + EY * 0.0028, EY, [(0.0, 0.0), (0.0185, 0.0), (0.0195, 0.004), (0.0180, 0.018), (0.0195, 0.034), (0.0185, 0.0390), (0.0, 0.0390)], 28)
        out.append(X.obj(coll, M, "cushion", "565-03-11270", GB, bm, "ext_rubber", 1300.0))
        bm = bmesh.new(); FST.stud(bm, c + EY * 0.0420, EY, 0.010, 0.022, conv=_bl); out.append(X.obj(coll, M, "cushion_stud", "565-03-11270", GB, bm, "ext_zinc"))
        out += X.nut_w(coll, M, GB, "01580-11008", "01643-31032", 0.010, V((c.x, YP + 0.0001, c.z)), EY, 0.008)
        for b in (0.040, -0.040):
            q = c + EZ * b
            out += X.bolt(coll, M, GB, "01010-80825", "01643-30823", 0.008, 0.025, q + EY * 0.0031, EY, 0.0016)
            out += X.nut_w(coll, M, GB, "01580-10806", "01643-30823", 0.008, q - EY * 0.0061, -EY, 0.0065, 0.0016)
    for k, (y, z) in enumerate(GND):                                   # бобышки М10 левого рога: провод массы жгута — верхняя
        bm = bmesh.new(); X.rev(bm, (XW, y, z), -EX, [(0.0043, 0.0), (0.0100, 0.0), (0.0100, 0.0155), (0.0095, 0.0160), (0.0043, 0.0160)], 24)
        out.append(X.obj(coll, M, "frame_boss", "561-46-8A001", "J3100-118001", bm, "ext_black"))
    out += X.bolt(coll, M, GG, "01010-81016", "01643-31032", 0.010, 0.016, (XW - 0.0160 - 0.0014, *GND[0]), -EX, 0.002)
    return out


def lamp_set(coll, M, xs, pn, cols, bolts):
    """Кронштейн фонарей (полка под плитой, лицо, щёки) и фонари 158 × 147 с линзами."""
    out = []; xa, xb = max(xs) + LW / 2 + 0.0045, min(xs) - LW / 2 - 0.0045; ytop = YP - TP - 0.0004; bm = bmesh.new()
    X.plate(bm, (0, ytop - 0.0025, 0), EX, EZ, EY, rpoly(rect(xb, ZF + 0.001, xa, ZF + 0.040), 0.003, 3), 0.0025, [circ(x, ZLB[0], 0.0046, 12) for x in bolts]
            + ([circ(bolts[1] + d, ZLB[0], 0.0046, 12) for d in (-0.112, 0.112)] if len(bolts) == 3 else []), r=0.0006)
    X.plate(bm, (0, 0, ZF), EX, EY, EZ, rpoly(rect(xb, LYC - LH / 2 - 0.006, xa, ytop - 0.0004), 0.004, 3), 0.0025, [circ(x, LYC, 0.018, 20) for x in xs]
            + [circ(x, ytop - 0.018, 0.0040, 12) for x in ([xa - 0.016, xb + 0.016] + ([(xa + xb) / 2] if len(xs) > 1 else []))], r=0.0006)
    for x, d in ((xa, -1), (xb, 1)):
        X.plate(bm, (x + (0 if d > 0 else -0.0025), 0, 0), EZ, EY, EX, [(ZF + 0.001, ytop - 0.001), (ZF + 0.001, LYC - LH / 2 - 0.004), (ZF + 0.022, LYC - LH / 2 - 0.004), (ZF + 0.038, ytop - 0.001)], 0.0025, r=0.0006)
    out.append(X.obj(coll, M, "lamp_case", pn, GL, bm, "ext_black"))
    for x, (col, lpn, refl) in zip(xs, cols):
        o = V((x, LYC, ZF - 0.0002)); bm = bmesh.new()                 # корпус-чаша: дно с отверстием провода, стенка 3 мм, глубина 24; патроны ламп
        X.plate(bm, o, -EX, EY, R_, rr(LW, LH, 0.024), 0.003, [circ(0.0, 0.0, 0.0075, 16)], r=0.001)
        X.plate(bm, o + R_ * 0.0028, -EX, EY, R_, rr(LW, LH, 0.024), 0.0212, [rr(LW - 0.006, LH - 0.006, 0.021)], r=0.001)
        bulbs = ((-0.034, "08105-12420"), (0.034, "08102-02403")) if col == "ext_amber_lens" else ((0.0, "08104-12420"),)
        for a, bpn in bulbs:
            X.boxv(bm, o + V((a - 0.010, -0.030, 0)) + R_ * 0.0245, EX, EY, EZ, 0.020, 0.010, 0.022)
        out.append(X.obj(coll, M, "lamp_base", pn, GL, bm, "ext_black", 1200.0))
        for a, bpn in bulbs:                                           # лампа: цоколь BA15 и колба, ось вертикально
            q = o + V((a, -0.0198, 0)) + R_ * 0.0142; k = 0.62 if bpn == "08102-02403" else 1.0; bm = bmesh.new(); X.rev(bm, q, EY, [(0.0, 0.0), (0.0074 * k, 0.0), (0.0074 * k, 0.012), (0.0, 0.012)], 18)
            out.append(X.obj(coll, M, "bulb_cap", bpn, GL, bm, "ext_steel")); bm = bmesh.new()
            X.rev(bm, q + EY * 0.0122, EY, [(0.0, 0.0), (0.0070 * k, 0.0), (0.0102 * k, 0.010 * k), (0.0108 * k, 0.018 * k), (0.0088 * k, 0.026 * k), (0.0045 * k, 0.0305 * k), (0.0, 0.0318 * k)], 20)
            out.append(X.obj(coll, M, "bulb_glass", bpn, GL, bm, "ext_led", 2500.0))
        bm = bmesh.new()                                               # линза-крышка: цельный лист 3 мм со ступенчатым ободком (рис. 237)
        X.plate(bm, o + R_ * 0.0242, -EX, EY, R_, rr(LW - 0.001, LH - 0.001, 0.0235), 0.0095, [rr(LW - 0.008, LH - 0.008, 0.020)], r=0.0035, nr=4)
        X.plate(bm, o + R_ * 0.0290, -EX, EY, R_, rr(LW - 0.007, LH - 0.007, 0.0205), 0.0030, r=0.0008)
        X.plate(bm, o + R_ * 0.0318, -EX, EY, R_, rr(LW - 0.015, LH - 0.015, 0.0170), 0.0012, [rr(LW - 0.020, LH - 0.020, 0.0145)], r=0.0005)
        if refl:                                                       # катафот
            X.plate(bm, o + R_ * 0.0318 - EX * (0.030 * refl), -EX, EY, R_, rr(0.058, 0.072, 0.004, n=3), 0.0016, r=0.0008)
        out.append(X.obj(coll, M, "lamp_lens", lpn, GL, bm, col, 1200.0))
    for x in bolts:
        out += X.bolt(coll, M, GL, "01010-80825", "01643-30823", 0.008, 0.025, V((x, YP + 0.0001, ZLB[0])), EY, 0.0016)
        out += X.nut_w(coll, M, GL, "01580-10806", "01643-30823", 0.008, V((x, ytop - 0.0026, ZLB[0])), -EY, 0.0065, 0.0016)
    return out


def reverse_lamp(coll, M, x):
    """Фара заднего хода 421-06-23350: корпус-раструб 125 × 98, стекло 421-06-23320, лапа и шпилька М10 в ключевом отверстии плиты."""
    out = []; y = YP + 0.065; o = V((x, y, -2.462)); bm = bmesh.new()
    L = []
    for w, h, r, d in ((0.070, 0.056, 0.012, 0.082), (0.082, 0.066, 0.014, 0.076), (0.119, 0.092, 0.012, 0.026), (0.125, 0.098, 0.014, 0.020), (0.125, 0.098, 0.014, 0.003), (0.119, 0.092, 0.012, 0.0), (0.107, 0.080, 0.009, 0.0), (0.106, 0.079, 0.009, 0.004)):
        L.append([bm.verts.new(_bl(o + EX * a + EY * b + EZ * d)) for a, b in rr(w, h, r)])
    bm.faces.new(L[0]); bm.faces.new(L[-1][::-1]); n = len(L[0])
    for a, b in zip(L[:-1], L[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    X.boxv(bm, o + V((-0.016, -0.0648, 0.028)), EX, EY, EZ, 0.032, 0.005, 0.030)
    for a in (-0.0205, 0.0165):
        X.boxv(bm, o + V((a, -0.0648, 0.028)), EX, EY, EZ, 0.004, 0.0255, 0.030)
    out.append(X.obj(coll, M, "lamp_reverse", "421-06-23350", GL, bm, "ext_black", 1200.0))
    bm = bmesh.new(); X.plate(bm, o + EZ * 0.0036, -EX, EY, R_, rr(0.1055, 0.0785, 0.0085), 0.0025, r=0.0008)
    for k in range(12):
        X.plate(bm, o + EZ * 0.0012 - EX * (-0.044 + 0.008 * k), -EX, EY, R_, rr(0.0062, 0.066, 0.002, n=2), 0.0008, r=0.0004)
    out.append(X.obj(coll, M, "lamp_glass", "421-06-23320", GL, bm, "ext_led", 2500.0))
    bm = bmesh.new(); FST.stud(bm, V((x, YP - 0.0150, -2.419)), EY, 0.010, 0.0152, conv=_bl); out.append(X.obj(coll, M, "lamp_stud", "421-06-23350", GL, bm, "ext_zinc"))
    return out


# --- бобышки снизу плиты под болты М10×16 жгута (рис. 237): x, z, куда смотрит петля скобы, радиус петли, номер, пружинная скоба 19 (сторона язычка)
HB = ((0.492, -2.422, "z", 0.0026, "04434-50510", -1), (0.234, -2.394, "z", 0.0110, "04434-52210", 1), (0.152, -2.423, None, 0.0, "08053-01510", 0),
      (-0.025, -2.393, "z", 0.0050, "04434-51010", -1), (-0.202, -2.394, "z", 0.0085, "04434-51710", -1), (-0.204, -2.422, None, 0.0, "08053-01510", 0),
      (-0.461, -2.423, "x", 0.0040, "04434-50810", 0), (-0.460, -2.500, "x", 0.0040, "04434-50810", 1))
YB0 = YP - TP - 0.0141                                                 # низ бобышек


def clip_axis(h):
    """Центр петли скобы жгута."""
    x, z, a, r = h[:4]; off = 0.015 + r
    return V((x - (off if a == "x" else 0.0), YB0 - 0.0012 - r, z + (off if a == "z" else 0.0)))


def flat_clip(bm, p, sgn):
    """Пружинная скоба разъёма 08053-01510 / 08193-21012: лапка 24 × 24 с отверстием, уступ и язычок вдоль x."""
    P = X.path2([(-0.012, 0.0), (0.0135, 0.0), (0.0175, 0.0045), (0.040, 0.0045)], 0.0025, 3); S = P[-1][0]
    X.bent(bm, rpoly([(0.0, -0.0115), (0.0235, -0.0115), (0.0245, -0.0065), (S, -0.0065), (S, 0.0065), (0.0245, 0.0065), (0.0235, 0.0115), (0.0, 0.0115)], [0.002, 0.002, 0, 0.003, 0.003, 0, 0.002, 0.002], 3),
           [circ(0.012, 0.0, 0.0053, 14)], 0.0012, P, lambda a, b, v: V(p) + EX * (sgn * a) - EY * b + EZ * v, r=0.0003)


def harness(coll, M):
    """Жгут 561-84-86130 под плитой: ствол в скобах 13–17, разъёмы на скобах 18, 19, отводы к фонарям, фарам, зуммеру; провод массы — к левому рогу."""
    import hd785_front_support as FS
    out = []
    for h in HB:
        x, z, a, r, pn, side = h; q = V((x, YB0 - 0.0001, z))
        if a:
            bm = bmesh.new(); FS.p_clip(bm, q, -EY, EZ if a == "z" else -EX, r, off=0.015 + r); out.append(X.obj(coll, M, "clip", pn, GL, bm, "ext_zinc")); q = q - EY * 0.0013
        if side or not a:
            bm = bmesh.new(); flat_clip(bm, q, side or -1); out.append(X.obj(coll, M, "clip", pn if not a else "08193-21012", GL, bm, "ext_zinc")); q = q - EY * 0.0013
        out += X.bolt(coll, M, GL, "01010-81016", "01643-31032", 0.010, 0.016, q, -EY, 0.002)
    C = [clip_axis(h) if h[2] else None for h in HB]; bm = bmesh.new()
    trunk = spline([C[1] + EX * 0.030, C[1], C[3], C[4]], -EX, -EX); sweep(bm, trunk, 0.0046)
    tail = spline([C[4] + EX * 0.004, C[4] - EX * 0.020, V((-0.360, C[6].y, -2.374)), V((-0.456, C[6].y, -2.384)), C[6] + EZ * 0.008, C[6] - EZ * 0.008, C[7] + EZ * 0.008, C[7] - EZ * 0.008, V((-0.487, 2.340, -2.530)), V((-0.500, 2.332, -2.556))], -EX, (-0.4, -0.2, -0.9)); sweep(bm, tail, 0.0036)
    for k in (1, 4):                                                   # обмотка в скобах 13 и 14
        X.rev(bm, C[k] + EX * 0.013, -EX, [(0.0, 0.0), (HB[k][3] - 0.0004, 0.0), (HB[k][3] - 0.0004, 0.026), (0.0, 0.026)], 20)
    t = lambda x: V(trunk[int(np.abs(trunk[:, 0] - x).argmin())]) if x > C[4].x else V(tail[int(np.abs(tail[:, 0] - x).argmin())])
    for x, dx in zip(LX, (0.0, -0.030, 0.030, 0.030, 0.030)):          # к фонарям — сквозь отверстие лица кронштейна в корпус
        a = t(min(x + dx, 0.258)); X.tube(bm, [a, V((x + 0.6 * (a.x - x), 2.325, -2.405)), V((x, LYC + 0.030, -2.455)), V((x, LYC, -2.462)), V((x, LYC, ZF - 0.0002))], 0.0032, 0.03, 10)
    for x in REV_X:                                                    # к фарам — сквозь круг ключевого отверстия
        a = t(x + 0.030); X.tube(bm, [a, V((x + 0.006, YP - 0.026, -2.386)), V((x, YP + 0.008, -2.386)), V((x, YP + 0.032, -2.366)), V((x, YP + 0.065, -2.365)), V((x, YP + 0.065, -2.3799))], 0.0030, 0.012, 10)
    for d in (-0.010, 0.010):                                          # к зажимам зуммера: под передним бортом плиты
        a = t(-0.110 + d); X.tube(bm, [a, V((-0.125 + d, YP - 0.0245, -2.350)), V((-0.130 + d, YP - 0.010, -2.3375)), V((-0.133 + d, YP + 0.034, -2.3375)), V((-0.133 + d, YP + 0.034, ALZ + 0.0318))], 0.0018, 0.012, 8)
    g = V((XW - 0.0160 - 0.0007, *GND[0]))                             # провод массы: наконечник под болтом М10×16 (рис. 240 поз. 3)
    sweep(bm, spline([C[1] + EX * 0.012 - EZ * 0.003, V((0.380, C[0].y - 0.004, -2.385)), C[0] - EX * 0.008, C[0] + EX * 0.008, V((0.533, 2.3475, -2.386)), V((0.575, 2.340, -2.374)), V((0.5955, 2.322, -2.378)), g + (EY * 0.013 + EZ * 0.010).normalized() * 0.0219], EX, (0.0, -0.8, -0.6)), 0.0022, seg=10)
    out.append(X.obj(coll, M, "harness", "561-84-86130", GL, bm, "ext_rubber", 1500.0)); bm = bmesh.new()
    u = (EY * 0.013 + EZ * 0.010).normalized(); w = u.cross(EX); q0 = math.asin(0.0028 / 0.0095)      # кольцо с язычком, гильза — за краем бобышки и шайбы
    X.plate(bm, g + EX * 0.0006, u, w, -EX, [(0.0095 * math.cos(q), 0.0095 * math.sin(q)) for q in np.linspace(q0, 2 * math.pi - q0, 24)] + [(0.0120, -0.0028), (0.0120, 0.0028)], 0.0012, [circ(0.0, 0.0, 0.0053, 16)], r=0.0003)
    X.rev(bm, g + u * 0.0108, u, [(0.0, 0.0), (0.0030, 0.0), (0.0030, 0.0110), (0.0, 0.0110)], 12); out.append(X.obj(coll, M, "terminal", "561-84-86130", GL, bm, "ext_zinc")); bm = bmesh.new()
    for x, z, a, r, pn, side in HB[1:6]:                               # разъёмы под язычками скоб
        sd = side or -1; y = YB0 - 0.0001 - 0.0012 - 0.0045 - (0.0013 if a else 0.0); xm = x + sd * 0.0375
        X.plate(bm, (xm, y - 0.0145, z), EX, EZ, EY, rr(0.040, 0.0185, 0.0025, n=3), 0.0143, r=0.0012); X.boxv(bm, (xm - 0.007, y - 0.0175, z - 0.005), EX, EY, EZ, 0.014, 0.0035, 0.010)
    e, d = V(tail[-1]), (V(tail[-1]) - V(tail[-2])).normalized(); u = d.cross(EY).normalized(); w = u.cross(d)
    X.plate(bm, e + d * 0.0002, u, w, d, rr(0.021, 0.017, 0.0025, n=3), 0.042, r=0.0012)
    out.append(X.obj(coll, M, "connector", "561-84-86130", GL, bm, "ext_black", 1300.0)); bm = bmesh.new()
    k = int(np.abs(tail[:, 0] + 0.300).argmin()); q, d = V(tail[k]), (V(tail[k + 1]) - V(tail[k])).normalized()
    X.rev(bm, q, d, [(0.0037, 0.0), (0.0050, 0.0), (0.0050, 0.0045), (0.0037, 0.0045)], 20); out.append(X.obj(coll, M, "band", "08034-20414", GL, bm, "ext_black", 1200.0))
    return out


def alarm_camera(coll, M):
    """Зуммер 08164-B0000 (форма и болты — рис. 237) и камера на четырёх бобышках плиты (номер камеры и её скобы — НЕТ ДАННЫХ, вид — IMG_1620)."""
    out = []; h = ALH; o = V((ALX, YP + 0.0002, ALZ)); bm = bmesh.new()
    X.plate(bm, o, EX, EZ, EY, rpoly([(-0.062, 0.0316), (0.062, 0.0316), (0.0865, 0.005), (0.0865, -0.007), (0.066, -0.0634), (-0.066, -0.0634), (-0.0865, -0.007), (-0.0865, 0.005)], 0.005, 3), h,
            [circ(d, 0.0, 0.0055, 14) for d in (-ALD, ALD)], r=0.003, nr=3)
    out.append(X.obj(coll, M, "alarm", "08164-B0000", GL, bm, "ext_black", 1300.0))
    f = o + EY * h / 2 - EZ * 0.0634; bm = bmesh.new(); X.plate(bm, f + R_ * 0.0002, -EX, EY, R_, rr(0.122, h - 0.010, 0.003), 0.002, r=0.0008)
    for i in range(7):                                                 # сетка излучателя
        for j in range(7):
            if (i - 3) ** 2 + (j - 3) ** 2 < 11:
                X.rev(bm, f + EY * 0.0055 * (j - 3) - EX * 0.0055 * (i - 3) + R_ * 0.0021, R_, [(0.0, 0.0), (0.0018, 0.0), (0.0016, 0.0006), (0.0, 0.0006)], 8)
    out.append(X.obj(coll, M, "alarm_face", "08164-B0000", GL, bm, "ext_grey", 1300.0))
    for d in (-ALD, ALD):
        out += X.bolt(coll, M, GL, "01010-81095", "01643-31032", 0.010, 0.095, o + V((d, h + 0.0001, 0.0)), EY, 0.002)
    c = V((CAM, YP + 0.079, -2.469)); yb = YP + 0.0161; bm = bmesh.new()       # скоба: основание на бобышках плиты, щёки
    X.plate(bm, (0, yb, 0), EX, EZ, EY, rpoly(rect(-0.1030, -2.5075, 0.1065, -2.4275), 0.006, 3), 0.004, [circ(x, z, 0.0056, 14) for x, z in TOPB[:4]], r=0.001)
    for s in (-0.050, 0.046):
        X.plate(bm, (CAM + s, 0, 0), EZ, EY, EX, rpoly([(-2.480, yb + 0.003), (-2.430, yb + 0.003), (-2.430, c.y + 0.017), (-2.462, c.y + 0.017)], [0, 0, 0.012, 0.012], 4), 0.004, r=0.001)
    X.plate(bm, c + EZ * 0.075, -EX, EY, R_, rr(0.082, 0.062, 0.008), 0.080, r=0.004, nr=3)
    for d in (-1, 1):
        X.rev(bm, c + V((d * 0.0405, 0, 0.028)), V((d, 0, 0)), [(0.0, 0.0), (0.008, 0.0), (0.008, 0.0145), (0.0, 0.0145)], 14)
    X.plate(bm, c + EY * 0.033 + EZ * 0.045, EX, EZ, EY, rect(-0.044, -0.070, 0.044, 0.030), 0.002, r=0.0006)
    X.tube(bm, [c + EZ * 0.074, c + V((0.006, -0.004, 0.092)), V((CAM + 0.018, YP + 0.030, -2.372)), V((CAM + 0.026, YP + 0.008, -2.374)), V((CAM + 0.034, YP + 0.008, -2.374))], 0.0028, 0.02, 10)
    X.plate(bm, (CAM + 0.045, YP + 0.0003, -2.374), EX, EZ, EY, rr(0.030, 0.016, 0.002, n=2), 0.014, r=0.001)
    out.append(X.obj(coll, M, "camera", "НЕТ ДАННЫХ", GM, bm, "ext_black", 1800.0))
    bm = bmesh.new(); X.plate(bm, c + R_ * 0.0052, -EX, EY, R_, rr(0.060, 0.044, 0.006), 0.0025, [rr(0.040, 0.025, 0.003)], r=0.0008)
    out.append(X.obj(coll, M, "camera_frame", "НЕТ ДАННЫХ", GM, bm, "ext_label", 1200.0))
    bm = bmesh.new(); X.plate(bm, c + R_ * 0.0051, -EX, EY, R_, rr(0.0394, 0.0244, 0.003), 0.0008, r=0.0003); X.rev(bm, c + R_ * 0.0059, R_, [(0.0, 0.0), (0.0085, 0.0), (0.007, 0.002), (0.0, 0.0032)], 20)
    out.append(X.obj(coll, M, "camera_lens", "НЕТ ДАННЫХ", GM, bm, "ext_glass", 2500.0))
    for x, z in TOPB[:4]:
        out += X.bolt(coll, M, GM, "НЕТ ДАННЫХ", "НЕТ ДАННЫХ", 0.010, 0.016, (x, yb + 0.0041, z), EY, 0.002)
    return out


# --- рукава инжекторов: номера от наружного края к середине (autogrease_W3122.md, п. 5.3, 5.4)
HPN = {1: ("561-95-83490", "561-95-83510", "561-95-83520"), -1: ("561-95-83650", "561-95-83640", "561-95-83630")}
BPN = ("561-95-83530", "561-95-83540", "561-95-83551", "561-95-83560", "561-95-83570", "561-95-83570")
ANG = (0.0, 60.0, -60.0, -120.0, 120.0, 180.0)                         # места шести рукавов на входе в оплётку 35; скрутка пучка 180° к выходу
HCL = (2.230, -2.653)                                                  # отверстие скобы рукава 29 / 34 на роге (рис. 742) — ОЦЕНКА ± 30 мм
HCA = math.radians(50.0)                                                # наклон рукава в этой скобе назад — ОЦЕНКА по ходу рукава на IMG_1620
XH = FD.SUSP_BOSS_X[0]                                                 # грань рога под этой скобой
SPL = {1: 0.030, -1: 0.060}                                            # дистанции 120-54-42430 и 6164-91-6290
LINK_TILT = math.radians(12.0)                                         # перемычка 16 отклонена назад от картера моста — ОЦЕНКА


def hose_lines():
    """Оси рукавов: [(номер, борт, место, точки, радиус)] и оси оплёток {борт: точки}."""
    out, sl = [], {}; y0 = YO + 0.0208 + 0.031
    for s, xc in ((1, INJ[0]), (-1, INJ[1])):
        xs = [xc + s * (4 - i) * PT for i in range(9)]; xb = s * (abs(xc) - 0.050)
        C = spline([(xb, 2.150, -2.340), (xb, 2.178, -2.290), (xb, 2.160, -2.225), (xb, 2.112, -2.165), (xb, 2.078, -2.105)], (0, 0.80, 0.60), (0, -0.50, 0.87)); sl[s] = C
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; tw = np.linspace(0.0, math.pi, len(C))
        for j, a in enumerate(ANG):
            i = 3 + j; q = math.radians(a) + tw; B = np.stack([T[:, 0] * 0, -T[:, 2], T[:, 1]], 1); Q = C + 0.0105 * (np.stack([s * np.cos(q), q * 0, q * 0], 1) + B * np.sin(q)[:, None])
            A = spline([(xs[i], y0, ZE), Q[0]], EY, Q[1] - Q[0]); e, te = Q[-1], Q[-1] - Q[-2]
            if j == 0:
                E = spline([e, *EX36(s)], te, -EY)
            elif j == 2:
                E = spline([e, *EX38(s)], te, -EY)
            elif j == 3:
                E = spline([e, *EX39(s)], te, -EY)
            else:
                E = spline([e, *EXR(s, {1: 0, 4: 1, 5: 2}[j])], te, EY)
            out.append((BPN[j], s, i, np.vstack([A, Q[1:], E[1:]]), 0.0050))
        xk = XH - SPL[s] - 0.0012 - 0.0051; td = V((0.0, math.cos(HCA), -math.sin(HCA))); c = V((s * xk, HCL[0] - 0.0201 * math.sin(HCA), HCL[1] - 0.0201 * math.cos(HCA))); x0 = xs[0]
        # крайний рукав — к кузову: круто вверх за фонарь (IMG_1620), к скобе на роге под пальцем подвески, затем вверх к шарниру
        out.append((HPN[s][0], s, 0, spline([(x0, y0, ZE), (x0 + s * 0.020, 2.099, -2.388), (x0 + s * 0.047, 2.153, -2.412), (x0 + s * 0.100, 2.196, -2.520), c - td * 0.008, c + td * 0.008, (s * xk, 2.370, -2.675), (s * xk, 2.500, -2.592), (s * xk, 2.640, -2.490)], EY, (0, 0.80, 0.60)), 0.0050))
        for i, xk, dx, dz in ((1, 0.588, 0.0, 0.0), (2, 0.575, -0.0125, 0.007)):      # рядом отвесно вверх (IMG_1620), перед плитой фонарей и над поперечной трубой
            x1 = xs[1] + s * (0.002 + dx)
            out.append((HPN[s][i], s, i, spline([(xs[i], y0, ZE), (x1, 2.105, -2.356 + dz), (x1 + s * 0.006, 2.165, -2.344 + dz), (s * (0.520 - 0.019 * (i - 1)), 2.330, -2.322 + dz / 2), (s * xk, 2.480, -2.272), (s * xk, 2.602, -2.130), (s * xk, 2.637, -2.000), (s * xk, 2.606, -1.880), (s * xk, 2.548, -1.822)], EY, (0, -0.72, 0.69)), 0.0050))
    x = INJ[1] - ML / 2 - 0.0235
    out.append(("02765-00348", -1, 9, spline([(x, YM + 0.0826, ZMC), (x - 0.028, 2.180, -2.322), (-0.520, 2.310, -2.284), (-0.5555, 2.480, -2.240), (-0.5555, 2.612, -2.115), (-0.5555, 2.650, -2.000), (-0.5555, 2.615, -1.872), (-0.5555, 2.555, -1.815)], EY, (0, -0.72, 0.69)), 0.0090))
    return out, sl


def EX36(s):
    """К угольнику верхней штанги на картере моста (F3500-011021B)."""
    return [(s * 0.190, 2.030, -2.030), (s * 0.183, 1.9445, -1.994)]


def EX38(s):
    """К угольнику нижней штанги на кронштейне 561-52-81450."""
    return [(s * 0.268, 2.034, -2.030), (s * 0.370, 2.008, -2.032), (s * 0.500, 1.920, -2.068), (s * 0.600, 1.706, -2.096)]


def EX39(s):
    return [(s * 0.272, 2.040, -2.052), (s * 0.370, 2.012, -2.062), (s * 0.490, 1.915, -2.110), (s * 0.545, 1.790, -2.170)]


def EXR(s, k):
    """К блоку смазки на роге (рис. 520): блока в раме v3 нет, конец — у внутренней грани лонжерона, ОЦЕНКА."""
    return [(s * 0.300, 2.075 - 0.004 * k, -2.004 - 0.015 * k), (s * 0.470, 2.095, -1.915 - 0.015 * k), (s * 0.580, 2.190, -1.810 - 0.015 * k)]


def grease_hoses(coll, M):
    out = []; L, sl = hose_lines()
    for pn, s, i, P, r in L:
        bm = bmesh.new(); sweep(bm, P, r, 0.6 * r, 14)
        if i < 9:                                                      # наконечник у угольника инжектора
            X.rev(bm, V(P[0]) - EY * 0.0308, EY, [(0.0, 0.0), (0.0045, 0.0), (0.0045, 0.0020), (0.0063, 0.0030), (0.0063, 0.0310), (0.0055, 0.0340), (0.0, 0.0340)], 14)
        else:                                                          # накидная гайка и муфта подвода
            face_seal_end(bm, V(P[0]) - EY * 0.0360, EY)
        if i in (3, 5):                                                # наконечник у моста
            X.rev(bm, V(P[-1]) - EY * 0.0385, EY, [(0.0, 0.0), (0.0048, 0.0), (0.0048, 0.0235), (0.0063, 0.0245), (0.0063, 0.0400), (0.0055, 0.0420), (0.0, 0.0420)], 14)
        out.append(X.obj(coll, M, "grease_hose", pn, GI, bm, "ext_rubber", 1400.0))
    for s, C in sl.items():                                            # оплётка сборки 35: спиральная навивка
        bm = bmesh.new(); C = np.array(C)[2:-2]; sweep(bm, C, 0.0172, 0.0157, 24)
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; W = []
        Lc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        for l in np.arange(0.004, Lc[-1] - 0.004, 0.0016):
            p = np.array([np.interp(l, Lc, C[:, k]) for k in range(3)]); t = np.array([np.interp(l, Lc, T[:, k]) for k in range(3)]); q = 2 * math.pi * l / 0.022
            W.append(p + 0.0172 * (np.array([1.0, 0, 0]) * math.cos(q) + np.array([0, -t[2], t[1]]) * math.sin(q)))
        sweep(bm, W, 0.0011, seg=6)
        out.append(X.obj(coll, M, "hose_sleeve", "НЕТ ДАННЫХ", GI, bm, "ext_rubber", 1000.0))
    import hd785_front_support as FS
    for s in (1, -1):                                                  # скоба рукава 29 / 34 на дистанции
        n = V((-s, 0, 0)); p = V((s * XH, *HCL)); h = SPL[s]; a = ("120-54-42430", "01010-81050", 0.050) if s > 0 else ("6164-91-6290", "01010-81080", 0.080)
        bm = bmesh.new(); X.rev(bm, p + n * 0.0001, n, [(0.0056, 0.0), (0.0095, 0.0), (0.0095, h - 0.0002), (0.0056, h - 0.0002)], 20); out.append(X.obj(coll, M, "spacer", a[0], GI, bm, "ext_zinc"))
        bm = bmesh.new(); FS.p_clip(bm, p + n * h, n, V((0.0, -math.sin(HCA), -math.cos(HCA))), 0.0051, off=0.0201); out.append(X.obj(coll, M, "clip", "04434-51010", GI, bm, "ext_zinc"))
        out += X.bolt(coll, M, GI, a[1], "01643-31032", 0.010, a[2], p + n * (h + 0.0013), n, 0.002)
    return out


def face_seal_end(bm, p, d):
    """Конец рукава 02765: накидная гайка на штуцере и обжимная муфта; p — торец уплотнения, d — вдоль рукава."""
    u = d.orthogonal().normalized(); X.plate(bm, p - d * 0.0120, u, d.cross(u), d, circ(0.0, 0.0, 0.0135, 6), 0.0190, [circ(0.0, 0.0, 0.0091, 20)], r=0.0008)
    X.rev(bm, p, d, [(0.0, 0.0), (0.0080, 0.0), (0.0080, 0.0075), (0.0108, 0.0085), (0.0108, 0.0380), (0.0095, 0.0400), (0.0, 0.0400)], 18)


def injectors(coll, M):
    """Балка 4 на кронштейнах 5 (справа), 6 (слева), стойка 12, два блока 561-95-83030 по 9 инжекторов, перемычка 16, рукава."""
    out = []; bm = bmesh.new(); t = 0.006; zf = ZB + 0.050; ms = [x + d for x in INJ for d in (-3.5 * PT, 3.5 * PT)]
    X.plate(bm, (0, 0, ZB), EX, EY, EZ, rpoly(rect(-XB, BY0, XB, BY1), 0.004, 3), t, [circ(x, YM, 0.0046, 12) for x in ms], r=0.0015)
    X.plate(bm, (0, BY1 - t, 0), EX, EZ, EY, rect(-XB, ZB + t - 0.0005, XB, zf), t, [circ(s * a, ZBH, 0.0068, 12) for s in (1, -1) for a in BHX] + [circ(x, ZBH, 0.0056, 12) for x in BHM], r=0.0015)
    X.plate(bm, (0, BY0, 0), EX, EZ, EY, rect(-XB, ZB + t - 0.0005, XB, zf - 0.010), t, r=0.0015)
    for x in ms:
        FST.nut(bm, V((x, YM, ZB + t - 0.0002)), EZ, 0.008, 0.0065, conv=_bl)
    for x in BHM:
        FST.nut(bm, V((x, BY1 - t + 0.0002, ZBH)), -EY, 0.010, 0.008, conv=_bl)
    out.append(X.obj(coll, M, "inj_beam", "561-95-83141", GI, bm, "ext_black"))
    th = 0.009; xw = XLEG - 0.006 - th; yt, yf = PADY[0] + 0.017, BY1 - t - 0.0002; xe = 0.460
    for s, pn in ((-1, "561-95-83151"), (1, "561-95-83161")):          # кронштейн: отвесная щека у рога, внизу лапа под полку балки
        bm = bmesh.new(); P = X.path2([(xw, yt), (xw, yf), (xe, yf)], 0.008, 6); S = P[-1][0]; sb = S - (xw - 0.008 - xe); sy = lambda y: yt - y
        poly = rpoly([(0.0, 0.018), (sy(2.220), 0.018), (sy(2.177), 0.033), (sy(2.133), 0.164), (sb, 0.166), (S - 0.014, 0.166), (S, 0.152), (S, 0.117), (sb + 0.004, 0.117), (sb - 0.013, 0.107), (sy(2.084), 0.094), (sy(2.116), -0.012), (sy(2.133), -0.0205), (0.0, -0.0205)],
                     [0.006, 0.030, 0.020, 0.012, 0.0, 0.003, 0.003, 0.003, 0.003, 0.004, 0.012, 0.015, 0.015, 0.006], 5)
        X.bent(bm, poly, [circ(sy(y), 0.0, 0.0075, 16) for y in PADY] + [circ(S - (a - xe), ZBH - ZPAD, 0.0068, 14) for a in BHX], th, P, lambda a, b, v, s=s: V((s * a, b, ZPAD + v)), r=0.0012)
        for a in BHX:
            FST.nut(bm, V((s * a, yf - th + 0.0002, ZBH)), -EY, 0.012, 0.010, conv=_bl)
        out.append(X.obj(coll, M, "inj_bracket", pn, GI, bm, "ext_black"))
        for a in BHX:
            out += X.bolt(coll, M, GI, "01010-81230", "01643-31232", 0.012, 0.030, (s * a, BY1 + 0.0001, ZBH), EY)
        for y in PADY:                                                 # М14×35: шайба, щека 9, ножка кронштейна фонарей 6, площадка рамы
            out += X.bolt(coll, M, GI, "01010-81435", "01643-31445", 0.014, 0.035, (s * (xw - 0.0001), y, ZPAD), V((-s, 0, 0)))
    bm = bmesh.new(); yt, xp = BY1 + 0.0002, -0.3460                   # стойка 12: лапа вдоль балки, полоса 41 × 405, косынка
    X.plate(bm, (0, yt, 0), EX, EZ, EY, rpoly(rect(xp, ZBH - 0.0205, -0.150, ZBH + 0.0205), [0.001, 0.008, 0.008, 0.001], 3), 0.006, [circ(x, ZBH, 0.0056, 12) for x in BHM], r=0.001)
    X.plate(bm, (xp, 0, 0), EZ, EY, EX, rpoly([(ZBH - 0.0205, yt + 0.003), (ZBH + 0.0205, yt + 0.003), (ZBH + 0.0205, yt + 0.405), (ZBH - 0.0205, yt + 0.405)], [0, 0, 0.0200, 0.0200], 8), 0.006, [circ(ZBH, yt + 0.385, 0.0056, 14)], r=0.001)
    g0, g1, gy, gh = xp + 0.0058, -0.236, yt + 0.0058, 0.335
    X.plate(bm, (0, 0, ZBH - 0.003), EX, EY, EZ, [(g0, gy + 0.012), (g0 + 0.012, gy), (g1, gy), (g1, gy + 0.010), (g0 + 0.008, gy + gh), (g0, gy + gh)], 0.006, r=0.001)
    for z in (ZBH - 0.003, ZBH + 0.003):                               # швы косынки
        X.tube(bm, [V((g0 + 0.014, gy, z)), V((g1 + 0.001, gy, z))], 0.0025, 0.0, 8); X.tube(bm, [V((g0, gy + 0.014, z)), V((g0, gy + gh - 0.002, z))], 0.0025, 0.0, 8)
    for x in (xp - 0.0002, xp + 0.0060):
        X.tube(bm, [V((x, yt + 0.006, ZBH - 0.018)), V((x, yt + 0.006, ZBH - (0.004 if x > xp else -0.018)))], 0.0025, 0.0, 8)
    out.append(X.obj(coll, M, "inj_stay", "561-95-83180", GI, bm, "ext_black"))
    for x in BHM:
        out += X.bolt(coll, M, GI, "01010-81025", "01643-31032", 0.010, 0.025, (x, yt + 0.0061, ZBH), EY, 0.002)
    # --- блоки инжекторов
    for xc in INJ:
        bm = bmesh.new(); X.plate(bm, (xc, YM, ZB - 0.0002), -EX, EY, R_, rr(ML, 0.035, 0.002, n=2), MZ, [circ(d, 0.0, 0.0046, 12) for d in (-3.5 * PT, 3.5 * PT)], r=0.0015)
        out.append(X.obj(coll, M, "inj_block", "561-95-83030", GI, bm, "ext_zinc", 7200.0))
        for x in (xc - 3.5 * PT, xc + 3.5 * PT):
            out += X.bolt(coll, M, GI, "01010-80850", "01643-30823", 0.008, 0.050, (x, YM, ZB - 0.0003 - MZ), R_, 0.0016)
        for k in range(9):
            x = xc + (4 - k) * PT; z1 = ZB - 0.0035; ya, ym, yl = YM - 0.0176, 1.9345, 1.882; bm = bmesh.new()
            for y0, y1, w in ((ym, ya, 0.0290), (yl, ym - 0.0006, 0.0280)):                                                                   # корпус: верх с выходом, низ
                X.plate(bm, (x, 0, z1), -EX, EY, R_, rpoly(rect(-w / 2, y0, w / 2, y1), 0.002, 3), 0.0200, r=0.0012)
                X.plate(bm, (x, 0, z1 - 0.0199), -EX, EY, R_, rpoly(rect(-w / 2, y0, w / 2, y1), 0.002, 3), z1 - 0.0199 - ZBF, [circ(0.0, YO, 0.0050, 14)] if y0 == ym else [], r=0.0012)
            X.plate(bm, (x, 0, z1 - 0.002), -EX, EY, R_, rect(-0.0130, ym - 0.0008, 0.0130, ym + 0.0002), 0.0260, r=0.0)
            X.rev(bm, V((x, YM + 0.0176, ZMC)), EY, [(0.0, 0.0), (0.0122, 0.0), (0.0122, 0.0150), (0.0112, 0.0165), (0.0070, 0.0165), (0.0070, 0.0204), (0.0, 0.0204)], 6)      # гайка крепления к коллектору
            X.rev(bm, V((x, yl + 0.0003, ZMC)), -EY, [(0.0, 0.0), (0.0110, 0.0), (0.0110, 0.012), (0.0088, 0.014), (0.0088, 0.032), (0.0062, 0.036), (0.0062, 0.044), (0.0045, 0.0463), (0.0, 0.0463)], 16)      # регулировочная гайка и колпачок
            X.rev(bm, V((x, YO - 0.019, ZBF + 0.0002)), R_, [(0.0, 0.0), (0.0042, 0.0), (0.0042, 0.0040), (0.0027, 0.0050), (0.0027, 0.0080), (0.0033, 0.0095), (0.0020, 0.0115), (0.0, 0.0115)], 12)      # маслёнка проверки
            out.append(X.obj(coll, M, "injector", "561-95-83070", GI, bm, "ext_zinc", 7200.0))
            bm = bmesh.new(); X.rev(bm, V((x, YO, ZBF + 0.0080)), R_, [(0.0, 0.0), (0.0048, 0.0), (0.0048, 0.0082), (0.0068, 0.0082), (0.0068, 0.0168), (0.0, 0.0168)], 12)
            out.append(X.obj(coll, M, "inj_nipple", "561-95-83370", GI, bm, "ext_zinc", 7600.0))
            bm = bmesh.new(); X.plate(bm, (x, YO, ZE + 0.0070), -EX, EY, R_, rr(0.014, 0.014, 0.003, n=2), 0.0140, r=0.001)
            X.rev(bm, V((x, YO + 0.0068, ZE)), EY, [(0.0, 0.0), (0.0060, 0.0), (0.0060, 0.0035), (0.0080, 0.0045), (0.0080, 0.0135), (0.0, 0.0138)], 6)
            out.append(X.obj(coll, M, "inj_elbow", "561-95-63250", GI, bm, "ext_zinc", 7600.0))
    out += grease_hoses(coll, M)
    # --- угольники 7, соединители 8, пробка 9, перемычка 16 с кольцами 15
    dn = V((0.0, -math.cos(LINK_TILT), -math.sin(LINK_TILT))); E = []
    for x, s, d in ((INJ[0] - ML / 2, -1, dn), (INJ[1] + ML / 2, 1, dn), (INJ[1] - ML / 2, -1, EY)):
        c = V((x + s * 0.0235, YM, ZMC)); a = V((s, 0, 0)); u = a.cross(d).normalized(); bm = bmesh.new()
        X.rev(bm, V((x, YM, ZMC)) + a * 0.0001, a, [(0.0, 0.0), (0.0095, 0.0), (0.0095, 0.0135), (0.0, 0.0135)], 16)
        X.plate(bm, c - u * 0.0110, a, d, u, rr(0.022, 0.022, 0.003, n=3), 0.0220, r=0.0015)
        X.rev(bm, c + d * 0.0108, d, [(0.0, 0.0), (0.0122, 0.0), (0.0122, 0.0110), (0.0112, 0.0117), (0.0, 0.0117)], 6); out.append(X.obj(coll, M, "elbow", "561-95-83850", GI, bm, "ext_zinc", 7600.0))
        bm = bmesh.new(); X.rev(bm, c + d * 0.0226, d, [(0.0, 0.0), (0.0128, 0.0), (0.0128, 0.0090), (0.0089, 0.0105), (0.0089, 0.0222), (0.0, 0.0222)], 6 * 4); out.append(X.obj(coll, M, "connector", "561-95-83830", GI, bm, "ext_zinc", 7600.0))
        E.append(c + d * 0.0466)
        if d is not EY:
            bm = bmesh.new(); X.rev(bm, c + d * 0.0449, d, [(0.0046, 0.0), (0.0064, 0.0), (0.0064, 0.0016), (0.0046, 0.0016)], 24); out.append(X.obj(coll, M, "oring", "02896-51009", GI, bm, "ext_rubber", 1300.0))
    bm = bmesh.new(); X.rev(bm, V((INJ[0] + ML / 2 + 0.0001, YM, ZMC)), EX, [(0.0, 0.0), (0.0110, 0.0), (0.0110, 0.0075), (0.0100, 0.0085), (0.0, 0.0085)], 6); out.append(X.obj(coll, M, "plug", "581-96-19590", GI, bm, "ext_zinc", 7600.0))
    bm = bmesh.new(); rq = (E[0].x - E[1].x) / 2; st = (0.400 - math.pi * rq) / 2; m = V(((E[0].x + E[1].x) / 2, E[0].y, E[0].z)) + dn * st      # длина 400 мм (02765-00304)
    sweep(bm, [E[0] + dn * 0.036] + [m + EX * rq * math.cos(q) + dn * rq * math.sin(q) for q in [math.pi * k / 28 for k in range(29)]] + [E[1] + dn * 0.036], 0.0090, 0.0050, 18)
    for e in E[:2]:
        face_seal_end(bm, e, dn)
    out.append(X.obj(coll, M, "inj_link", "02765-00304", GI, bm, "ext_rubber", 1500.0))
    return out


def susp_labels(coll, M):
    """Таблички на корпусах цилиндров задней подвески: белая (давление азота) и жёлтая (осторожно, высокое давление) — IMG_1620, IMG_1593."""
    import hd785_susp_rear as SR
    out = []; R = SR_R; T0 = V((SR.XC, SR.EYE_TOP[0], SR.EYE_TOP[1])); B0 = V((SR.XB, SR.EYE_BOT[0], SR.EYE_BOT[1])); ax = (B0 - T0).normalized()
    for s in (1, -1):
        base = lambda y, th, r, s=s: V((s * (T0.x + ax.x * (T0.y - y) / -ax.y), y, T0.z + ax.z * (T0.y - y) / -ax.y)) + V((-s * math.sin(th) * r, 0, -math.cos(th) * r))
        rng = ((-3, 44, 45, 78) if s > 0 else (12, 57, 58, 78)); y0, y1, yy0 = 1.845, 1.968, 1.800      # IMG_1620, z −2,72

        def patch(bm, a0, a1, ya, yb, r, th=0.0006, n=16):
            g = []
            for rr_ in (r, r + th):
                g.append([[bm.verts.new(_bl(base(ya + (yb - ya) * j, math.radians(a0 + (a1 - a0) * i / n), rr_))) for i in range(n + 1)] for j in (0, 1)])
            fs = []
            for i in range(n):
                fs += [(g[0][0][i], g[0][0][i + 1], g[0][1][i + 1], g[0][1][i]), (g[1][0][i + 1], g[1][0][i], g[1][1][i], g[1][1][i + 1]),
                       (g[0][0][i + 1], g[0][0][i], g[1][0][i], g[1][0][i + 1]), (g[0][1][i], g[0][1][i + 1], g[1][1][i + 1], g[1][1][i])]
            fs += [(g[0][0][0], g[0][1][0], g[1][1][0], g[1][0][0]), (g[0][1][n], g[0][0][n], g[1][0][n], g[1][1][n])]
            for f in fs:
                bm.faces.new(f)
        bm = bmesh.new(); patch(bm, rng[0], rng[1], y0, y1, R); out.append(X.obj(coll, M, "label", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_label", 1200.0))
        bm = bmesh.new(); patch(bm, rng[2], rng[3], yy0, y1, R); out.append(X.obj(coll, M, "label_yellow", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_label_y", 1200.0))
        bm = bmesh.new()
        for k in range(7):                                             # строки текста (условно) и треугольник
            patch(bm, rng[0] + 4, rng[1] - (4 if k % 3 else 16), y0 + 0.014 + 0.016 * k, y0 + 0.0175 + 0.016 * k, R + 0.0006, 0.0002, 10)
        w = rng[3] - rng[2]
        for k in range(8):
            patch(bm, rng[2] + w * (0.18 + 0.32 * k / 8), rng[3] - w * (0.18 + 0.32 * k / 8), y1 - 0.052 + 0.005 * k, y1 - 0.0475 + 0.005 * k, R + 0.0006, 0.0002, 6)
        for k in range(5):
            patch(bm, rng[2] + w * 0.15, rng[3] - w * 0.15, yy0 + 0.014 + 0.013 * k, yy0 + 0.018 + 0.013 * k, R + 0.0006, 0.0002, 6)
        out.append(X.obj(coll, M, "label_text", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_black", 1200.0))
    return out


def build_rear_panel(coll, M):
    X.COL.setdefault("ext_red_lens", ((0.36, 0.006, 0.009), 0.08, 0.0)); X.COL.setdefault("ext_label_y", ((0.80, 0.45, 0.02), 0.45, 0.0)); X.mats(M); n0 = len(coll.objects)
    bracket(coll, M); a, r = ("ext_amber_lens", "566-06-14350", 0), ("ext_red_lens", "566-06-14340", 0)
    lamp_set(coll, M, LX[:2], "56B-06-15630", (a, r[:2] + (-1,)), LBOLT[:3]); lamp_set(coll, M, LX[2:3], "566-06-6D330", (("ext_red_lens", "566-06-14360", 0),), LBOLT[3:5])
    lamp_set(coll, M, LX[3:], "56B-06-15620", (r[:2] + (1,), a), LBOLT[5:])
    for x in REV_X:
        reverse_lamp(coll, M, x)
    alarm_camera(coll, M); harness(coll, M); injectors(coll, M); susp_labels(coll, M)
    return list(coll.objects)[n0:]
