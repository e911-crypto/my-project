"""Komatsu HD785-7 — крылья за передними колёсами: M3210-016001 (L.H., рис. 675) и M3210-016002 (R.H., рис. 677), 24.12.2026.

Размеры — docs/measure/exterior_guards.md, раздел «Крылья за передними колёсами»: чертёж габаритов брошюры (вид сбоку и спереди) и рис. 675 / 677
(279 пкс/м). Оси машины: x — влево (+), y — вверх, z — вперёд. Правое крыло — отдельная деталь: полка выше и уже, ребро спереди глубже.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

GFL, GFR = "M3210-016001", "M3210-016002"
T = 0.0045                                                            # листы крыла — ОЦЕНКА
XO, XI, XR = 2.605, 1.322, 1.0965                                     # наружный край, внутренний край полки, внутренний край планки
XM = {1: 1.958, -1: 1.9643}                                           # среднее ребро (рис. 675 / 677, линия ребро — скат)
RIB_M = {1: ((1.844, 3.0542), (1.0975, 2.073)), -1: ((1.815, 3.047), (1.0975, 2.070))}      # среднее ребро: нижняя кромка от низа отгиба (L.H.) / от угла передней кромки (R.H.)
RIB_N = (3.081, 1.681)                                                # R.H.: вырез сверху под скобу опоры — ребро ниже листа скобы (y) до её конца (z). Рис. 677: передняя кромка ребра отвесная, z 1,815, не доходит до отгиба
LO = (1.079, 2.116)                                                   # низ ската, тыльная грань (z, y)
SHELF = {1: (3.077, 1.881, 1.638, 0.023), -1: (3.124, 1.846, 1.667, 0.027)}     # верх полки y, перёд z, гиб z, отгиб вниз
RIB_O = ((1.766, 2.887), (1.096, 2.073), (1.086, 2.070), (1.0792, 2.077))       # наружное ребро: нижняя кромка (z, y)
RIB_I = {1: (1.800, 2.985), -1: (1.758, 2.9725)}                      # внутреннее ребро: излом нижней кромки; дальше — прямая до RIB_E
RIB_E = ((1.0975, 2.070), (1.086, 2.067), (1.0792, 2.077))            # низ внутреннего и среднего; среднее — прямая от низа отгиба полки (рис. 675, 677)
XRR = {1: 1.0965, -1: 1.117}                                          # внутренний конец планки: у R.H. на 20 мм короче фартука (наложение на рис. 677)
RIB_F = {1: (2.960, 3.024), -1: (2.936, 3.0275)}                      # низ передней кромки: наружное, внутреннее / среднее
RAIL = (1.079, 1.073, 2.065, 2.115)                                   # планка 50 × 6: z перёд, z зад, низ, верх
RZ = {1: 1.0778, -1: RAIL[0]}                                         # лицо нижней кромки под болты: L.H. — отогнутый край листа ската (рис. 675: линии стыка нет), R.H. — планка
FLAP = (1.073, 1.068, 0.871, 2.119)                                   # фартук: z, z, низ, верх
STRIP = (1.068, 1.0635, 2.071, 2.109)                                 # полоса 561-54-61541
YB = 2.090                                                            # ось 9 болтов
XB = (2.577, 2.386, 2.195, 2.004, 1.813, 1.622, 1.431, 1.282, 1.133)
TAB_X, TAB_Z, TAB_Y = FD.FENDER_TAB_X, FD.FENDER_TAB_Z, FD.FENDER_TAB_Y       # болты к скобам опор и верх скоб = низ отгиба полки (общие с hd785_deck и рамой)
LAMP = ((1.259, 2.427), (0.923, 2.310), (1.023, 2.165), (1.086, 2.128))         # кожух фары (z, y): верх у ската, нос, низ проёма, низ у ската
LD = 0.066                                                            # отверстие Ø50 под заглушку 2: от низа ската
LX, LW, LF = 2.501, 0.060, 0.103                                      # середина кожуха, до наружной грани стенки, до края отбортовки
LB = ((0.083, 0.078), (0.083, 0.228))                                 # болты кожуха фары: ± по x, от низа ската
PAD = {1: (0.150, 0.414, 0.690), -1: (0.209, 0.470, 0.735)}           # двойные опоры: от верха ската вдоль него
PX, PD, PH = 2.552, 0.018, 0.008                                      # середина опоры, ± до отверстий, высота


class Fr:
    """Плоскость ската: at(x, d) — точка тыльной грани в d от низа вверх; n — к колесу (вниз-вперёд), u — вверх по скату."""

    def __init__(s, side):
        s.s = side; s.fig = GFL if side > 0 else GFR; s.pn = "561-54-8A511" if side > 0 else "561-54-8A171"
        s.yt, s.zf, s.zb, s.lip = SHELF[side]; d = V((0, s.yt - LO[1], s.zb - LO[0])); s.L = d.length; s.u = d.normalized(); s.n = V((0, -s.u.z, s.u.y))

    def P(s, x, y, z):
        return V((s.s * x, y, z))

    def at(s, x, d, h=0.0):
        return V((s.s * x, LO[1], LO[0])) + s.u * d + s.n * h


def side_plate(bm, f, x, d, pts, t=T, holes=(), r=0.0008):
    """Лист в плоскости x = const, контур pts [(z, y)], толщина t в сторону d (±1 — наружу / внутрь машины)."""
    X.plate(bm, f.P(x, 0, 0), EZ, EY, EX * (f.s * d), pts, t, holes, r=r)


def boss(bm, p, a, R, r, h, seg=28):
    """Приварная бобышка с резьбовым отверстием: p — у листа, a — от листа; ножка — шов катетом 3 мм."""
    H.lathe(bm, p, a, [(r, 0.0002), (R + 0.003, 0.0002), (R, 0.0032), (R, h - 0.0008), (R - 0.0008, h), (r + 0.0006, h), (r, h - 0.0006)], seg, closed=True)


def bead(bm, a, b, n1, n2, k=0.004):
    """Угловой шов катетом k: от a до b, n1 и n2 — нормали двух листов (в сторону шва)."""
    a, b, n1, n2 = V(a), V(b), V(n1), V(n2); t = (b - a).normalized(); e = 0.0002
    pts = [(-e, -e), (k, -e)] + [(k * (1 - math.sin(q)) * 0.62 + k * 0.38 * math.cos(q), k * (1 - math.cos(q)) * 0.62 + k * 0.38 * math.sin(q)) for q in (0.4, 0.8, 1.17)] + [(-e, k)]
    X.plate(bm, a, n1, n2, t, pts, (b - a).length, r=0.0004)


def fender(f):
    """Крыло: полка со скатом (один гнутый лист), отгиб спереди, три ребра, планка, бобышки, опоры."""
    bm = bmesh.new(); s = f.s; hs = []; R = 0.008
    ln = [(f.zf, f.yt), (f.zb, f.yt), LO]; Q = path2(ln, R, 5); S = S0 = Q[-1][0]; tz = lambda z: f.zf - z                       # развёртка: s от переднего края полки
    if s > 0:                                                         # край листа отогнут вниз, R 30: развёртка дальше низа ската
        zv = RZ[s] - T; LV = V((0, LO[1] - (LO[0] - zv) * f.u.y / f.u.z, zv)); Q = path2([(f.zf, f.yt), (f.zb, f.yt), (LV.z, LV.y), (zv, RAIL[2])], [R, 0.030], 5); S = Q[-1][0]
        k = max(i for i, q in enumerate(Q) if q[2] > LV.y + 0.0065); S0 = Q[k][0] + (V((0, Q[k][2], Q[k][1])) - f.at(0, 0)).dot(f.u)
    Ls = lambda d: S0 - d                                             # d — от низа ската
    for x in TAB_X[s]:
        hs += [circ(tz(z), s * x, 0.0065, 16) for z in TAB_Z[s]]
    if s > 0:
        hs.append(circ(tz(1.672), s * 2.5655, 0.0125, 24))
    hs.append(circ(Ls(0.31), s * 2.5565, 0.0125, 24)); hs.append(circ(Ls(LD), s * LX, 0.025, 32))
    hs += [circ(Ls(d), s * (LX + q * dx), 0.007, 16) for dx, d in LB for q in (1, -1)]
    hs += [circ(S0 - f.L + d, s * (PX + q * PD), 0.0053, 16) for d in PAD[s] for q in (1, -1)]       # точки у опор на рис. 675 / 677 — сквозные
    lo, hi = sorted((s * XI, s * XO))
    # path2 идёт назад и вниз: слева от хода — низ листа (к колесу)
    hs += [circ(S - (YB - RAIL[2]), s * x, 0.0068, 18) for x in XB] if s > 0 else []
    sk = S - (RAIL[3] - RAIL[2]) + 0.0005; pol = rpoly([(0, XI), (sk, XI), (sk, XR), (S, XR), (S, XO), (0, XO)], [0, 0, 0.004, 0.012, 0.012, 0], 4) if s > 0 else rect(0, lo, S, hi)
    X.bent(bm, pol, hs, T, Q, lambda a, b, v: V((v, b, a)), r=0.0008)
    e = 0.0002; yb = f.yt - T + e
    X.plate(bm, f.P(XO - 0.0005, 0, f.zf), EX * -s, EY, -EZ, rect(0, f.yt - f.lip, XO - XI - 0.001, yb), T, r=0.0008)          # отгиб переднего края
    # рёбра: наружное вровень с краем, среднее, внутреннее вровень с краем
    q = f.at(0, 0.0, T - e); zs = lambda y: q.z + (y - q.y) * f.u.z / f.u.y                                        # линия нижней грани ската
    yl = f.yt - f.lip + e; xm = XM[s] + T / 2
    for x, d, low, yf in ((XO - e, -1, RIB_O, RIB_F[s][0]), (xm, -1, RIB_M[s] + RIB_E[1:], RIB_M[s][0][1]), (XI + e, 1, (RIB_I[s],) + RIB_E, RIB_F[s][1])):
        low = [(RZ[s] + e if abs(z - 1.0792) < 1e-6 else z, y) for z, y in low]; mid = x == xm; zf = f.zf - T + e if mid else f.zf - e; up = [(zs(2.1165), 2.1165), (zs(yb), yb)]
        pts = [(zf, yb), (zf, yf)] + list(low) + up; rr = [0, 0.002 if mid else 0.004, 0.0 if mid else 0.05, 0.004, 0.002, 0, 0, 0]
        if mid and s < 0:
            pts = [(RIB_N[1], yb), (RIB_N[1], RIB_N[0]), (low[0][0], RIB_N[0])] + list(low) + up; rr = [0, 0.010, 0.003, 0.004, 0.004, 0.002, 0, 0, 0]
        hol = [circ(z, f.yt - 0.128, 0.0053, 16) for z in (f.zf - 0.034, f.zf - 0.218)] if s < 0 and d < 0 and not mid else []
        side_plate(bm, f, x, d, rpoly(pts, rr[:len(pts)], 5), holes=hol)
        for dd in ((-1, 1) if mid else (d,)):             # швы: ребро — скат, ребро — полка
            xs = x + (d * T if dd == d else 0.0); n1 = EX * (s * dd)
            a, b = f.at(0, 0.055, T), f.at(0, f.L - 0.022, T); a.x = b.x = s * xs
            bead(bm, a, b, n1, f.n); bead(bm, f.P(xs, f.yt - T, min(f.zb + 0.020, RIB_N[1] - 0.012) if mid else f.zb + 0.020), f.P(xs, f.yt - T, RIB_N[1] - 0.001 if mid and s < 0 else f.zf - T - 0.002), n1, -EY)
    if s < 0:
        X.plate(bm, f.P(XO, 0, RAIL[0]), EX * -s, EY, -EZ, rpoly([(0, RAIL[2]), (XO - XRR[s], RAIL[2]), (XO - XRR[s], RAIL[3]), (0, RAIL[3])], [0.012, 0.012, 0.004, 0.004], 4), RAIL[0] - RAIL[1],
                [circ(XO - x, YB, 0.0068, 18) for x in XB], r=0.0008)     # планка
        bead(bm, f.P(XO - 0.004, RAIL[3], RAIL[0]), f.P(XI + 0.004, RAIL[3], RAIL[0]), EY, -f.n, 0.004)
    for x in TAB_X[s]:                                                # бобышки М12 под полкой: от листа до верха скобы
        for z in TAB_Z[s]:
            boss(bm, f.P(x, f.yt - T, z), -EY, 0.0095, 0.0052, f.yt - T - TAB_Y[s])
    if s > 0:                                                         # гильза под две заглушки
        H.lathe(bm, f.P(2.5655, f.yt - T, 1.672), -EY, [(0.0125, 0.0002), (0.0185, 0.0002), (0.0158, 0.003), (0.0158, 0.0365), (0.0152, 0.037), (0.0131, 0.037), (0.0125, 0.0364)], 32, closed=True)
    for d in PAD[s]:                                                  # двойные опоры М10
        c = f.at(PX, f.L - d, T - e); X.plate(bm, c, EX, f.u, f.n, rpoly(rect(-0.033, -0.013, 0.033, 0.013), 0.0125, 6), PH, [circ(q * PD, 0, 0.0043, 16) for q in (1, -1)], r=0.0008)
    if s < 0:                                                         # бобышки кожуха 15 на наружном ребре и три на внутреннем
        for z in (f.zf - 0.034, f.zf - 0.218):
            boss(bm, f.P(XO - T, f.yt - 0.128, z), EX * -s, 0.009, 0.0043, 0.015)
        for dy in (0.189, 0.441, 0.693):
            y = f.yt - dy; boss(bm, f.P(XI, y, zs(y) + 0.033), EX * -s, 0.009, 0.0043, 0.012)
    return bm


def lamp_cover(f):
    """Кожух фары 561-86-8A990: две стенки с отбортовками к скату, крыша, кронштейн фары, приварные гайки М12."""
    bm = bmesh.new(); s = f.s; t = 0.003; e = 0.0002; g = 0.0004; nb = -f.n; k = t + g - e
    A, TT, C, B = [V((0, y, z)) for z, y in LAMP]; pol = [A + nb * k, TT, C, B + nb * k]
    for q in (1, -1):                                                 # стенка с отверстием под заглушку Ø25 и отбортовка наружу
        x = LX + q * LW; c = (1.030 + 0.019, 2.213 + 0.026)
        side_plate(bm, f, x, -q, rpoly([(p.z, p.y) for p in pol], [0.002, 0.006, 0.006, 0.004], 4), t, [circ(c[0], c[1], 0.0125, 24)])
        o = f.at(LX + q * (LW - t), 0.014, -g)
        X.plate(bm, o, EX * (s * q), f.u, nb, rpoly([(0, 0), (LF - LW + t, 0), (LF - LW + t, 0.345), (0, 0.345)], [0, 0.010, 0.010, 0], 4), t, [circ(LB[0][0] - LW + t, d - 0.014, 0.007, 16) for _, d in LB], r=0.0008)
        for _, d in LB:
            FST.nut(bm, f.at(LX + q * LB[0][0], d, -g - t + 0.0001), nb, 0.012, 0.010, conv=_bl)
    a, b = A + nb * k, TT; v = (b - a); L = v.length; v.normalize(); nn = V((0, -v.z, v.y)); nn = nn if nn.y < 0 else -nn
    X.plate(bm, f.P(LX - LW + t - e, a.y, a.z), EX * s, v, nn, rect(0, 0, 2 * (LW - t + e), L), t, r=0.0006)                      # крыша между стенками
    c, ax, up = lamp_axes(f); m = c - up * (0.056 + 0.016 + 0.0002)    # кронштейн: полка под фарой и отгибы к стенкам
    X.plate(bm, V((f.s * (LX - LW + t - e), m.y, m.z)) - ax * 0.034, EX * s, ax, -up, rpoly(rect(0, 0, 2 * (LW - t + e), 0.068), [0.006] * 4, 3), 0.004, [circ(LW - t + e, 0.034, 0.0055, 18)], r=0.0008)
    for x, q in ((LX - LW + t - e, 1), (LX + LW - t + e, -1)):
        X.plate(bm, V((f.s * x, m.y, m.z)) - ax * 0.030 - up * 0.0038, ax, -up, EX * (s * q), rpoly(rect(0, 0, 0.060, 0.022), [0, 0.005, 0.005, 0], 3), 0.003, r=0.0006)
    return bm


def lamp_axes(f):
    """Фара: середина корпуса, направление света (в проём кожуха, назад-вниз), вверх поперёк света."""
    TT, C = [V((0, y, z)) for z, y in (LAMP[1], LAMP[2])]; up = (TT - C).normalized(); ax = V((0, up.z, -up.y)); ax = ax if ax.z < 0 else -ax
    c = (TT + C) / 2 - ax * 0.040 - up * 0.004; c.x = f.s * LX
    return c, ax, up


def lamp(coll, M, f):
    """Фара 562-06-3A330: корпус 112 × 112 с рёбрами охлаждения, ножка со шпилькой М10, 9 линз."""
    out = []; c, ax, up = lamp_axes(f); ex = EX * f.s; hw = 0.054; bm = bmesh.new()
    X.plate(bm, c - ax * 0.030, ex, up, ax, rpoly(rect(-hw, -hw, hw, hw), 0.010, 4), 0.046, r=0.004)
    for k in range(6):
        X.plate(bm, c - ax * 0.056 + ex * (-0.045 + k * 0.018 - 0.0015), up, ax, ex, rpoly(rect(-0.046, 0.0, 0.046, 0.027), 0.006, 3), 0.003, r=0.0008)
    X.rev(bm, c - up * (hw - 0.001), -up, [(0.0, 0.0), (0.012, 0.0), (0.012, 0.019), (0.0049, 0.0192), (0.0049, 0.043), (0.0042, 0.044), (0.0, 0.044)], 20)
    m = c - up * (0.056 + 0.016 + 0.0043); FST.nut(bm, m, -up, 0.010, 0.008, conv=_bl)
    X.rev(bm, c - ax * 0.0345 - up * 0.020, -ax, [(0.0, 0.0), (0.009, 0.0), (0.009, 0.030), (0.0065, 0.034), (0.0, 0.034)], 16)                 # ввод жгута
    out.append(X.obj(coll, M, "side_lamp", "562-06-3A330", f.fig, bm, "ext_black", 2700.0)); bm = bmesh.new()
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            X.rev(bm, c + ax * 0.0162 + ex * (i * 0.032) + up * (j * 0.032), ax, [(0.0, 0.0), (0.0145, 0.0), (0.0140, 0.0035), (0.006, 0.0050), (0.0, 0.0050)], 18)
    out.append(X.obj(coll, M, "side_lamp_lens", "562-06-3A330", f.fig, bm, "ext_led", 1200.0))
    # жгут 561-84-86180: короткий, с двумя разъёмами (рис. 675); стяжка 08034-20519 — ОЦЕНКА укладки
    a = c - ax * 0.068 - up * 0.020; d = a - ax * 0.035 + f.u * 0.030; bm = bmesh.new()                                     # от ввода назад и вверх вдоль ската, к отверстию Ø25
    pts = [(1 - w) ** 3 * a + 3 * w * (1 - w) ** 2 * (a - ax * 0.030) + 3 * w * w * (1 - w) * (d - f.u * 0.030) + w ** 3 * d for w in [q / 24 for q in range(25)]]
    H.solid(bm, pts, 0.004, 14)
    X.plate(bm, d - f.u * 0.0004 - ex * 0.011 - f.n * 0.008, ex, f.n, f.u, rpoly(rect(0, 0, 0.022, 0.016), 0.003, 3), 0.032, r=0.001)
    out.append(X.obj(coll, M, "lamp_harness", "561-84-86180", f.fig, bm, "ext_rubber", 1400.0)); k = 12; g = (pts[k + 1] - pts[k - 1]).normalized(); bm = bmesh.new()
    X.rev(bm, pts[k] - g * 0.0024, g, [(0.0042, 0.0), (0.0056, 0.0), (0.0056, 0.0048), (0.0042, 0.0048), (0.0042, 0.0)], 20)
    out.append(X.obj(coll, M, "band", "08034-20519", f.fig, bm, "ext_rubber", 1100.0))
    return out


def plug(coll, M, f, pn, p, a, big, t=T):
    """Заглушка в отверстие листа толщиной t: p — на поверхности со стороны шляпки, a — от листа наружу."""
    r, rf = (0.0249, 0.030) if big else (0.0124, 0.0158); h = 0.003 if big else 0.0022; k = 0.0052 if t >= T else 0.0024; bm = bmesh.new()      # k — вылет за лист: в кожухе до фары 3 мм
    X.rev(bm, V(p) + V(a) * 0.0002, a, [(0.0, h), (rf - 0.0012, h), (rf, h - 0.0010), (rf, 0.0), (r, 0.0), (r, -t - 0.0004), (r + 0.0008, -t - 0.0012), (r - 0.0008, -t - k), (r - 0.0028, -t - k), (r - 0.0028, -0.0004), (0.0, -0.0004)], 32)
    return X.obj(coll, M, "cap", pn, f.fig, bm, "ext_rubber", 1150.0)


def cover14(coll, M, f):
    """Кожух жгута 561-85-81150 / 81160: лист 2 мм — полка с 3 отверстиями на внутренних отверстиях опор, жёлоб к наружному краю."""
    t = 0.002; s = f.s; ds = PAD[s]; out = []; x0 = PX - PD; h0 = T + PH; d1 = f.L - ds[0] + 0.022; d0 = d1 - 0.710      # рис. 675 / 677: 22 мм выше верхнего отверстия, длина 0,69…0,73 м
    ln = [(x0 - 0.015, h0 + 0.0004), (x0 + 0.0135, h0 + 0.0004), (x0 + 0.0155, h0 + 0.0195), (XO - 0.014, h0 + 0.0195), (XO - 0.0095, T + 0.002)]      # сечение (|x|, от тыльной грани ската)
    Q = path2(ln, 0.003, 4); S = Q[-1][0]; bm = bmesh.new()
    X.bent(bm, rpoly(rect(0, d0, S, d1), [0.006, 0.002, 0.002, 0.006], 3), [circ(0.015, f.L - d, 0.0055, 16) for d in ds], t, Q, lambda a, b, v: f.at(a, v, b), r=0.0004)
    pn = "561-85-81150" if s > 0 else "561-85-81160"; out.append(X.obj(coll, M, "fender_harness_cover", pn, f.fig, bm, "ext_black"))
    for d in ds:
        out += X.bolt(coll, M, f.fig, "01010-81020", "01643-31032", 0.010, 0.020, f.at(x0, f.L - d, h0 + 0.0004 + t), f.n, 0.002)
        c = f.at(PX + PD + 0.0165, f.L - d, h0 + H.pclip_h(0.004, 0.0016))                                                   # клипса жгута Ø8, болт М10 × 16
        o, p, n = H.pclip(coll, M, f.fig, "04434-50810", c, f.u * s, -EX * s, 0.004, 0.020, 0.0016, 0.0165, 0.0053, side=1); out.append(o); assert n.dot(f.n) > 0.99, n
        out += X.bolt(coll, M, f.fig, "01010-81016", "01643-31032", 0.010, 0.016, p, f.n, 0.002)
    return out


def cover15(coll, M, f):
    """Кожух 561-85-81170 (R.H.): планка 236 × 61 на двух бобышках наружного ребра (рис. 677: спереди 37 мм за отверстие, сзади 15, вниз 43, вверх 18), верхний край отогнут к ребру."""
    t = 0.002; s = f.s; y = f.yt - 0.128; x = XO - T - 0.0152; z0, z1 = f.zf - 0.034, f.zf - 0.218; out = []; bm = bmesh.new()
    Q = path2([(x, y - 0.043), (x, y + 0.018), (x + 0.012, y + 0.022)], 0.003, 4); S = Q[-1][0]; za, zb = z1 - 0.015, z0 + 0.0365
    X.bent(bm, rpoly(rect(0, za, S, zb), [0.004] * 4, 3), [circ(0.043, z, 0.0055, 16) for z in (z0, z1)], t, Q, lambda a, b, v: f.P(a, b, v), r=0.0004)
    out.append(X.obj(coll, M, "fender_side_cover", "561-85-81170", f.fig, bm, "ext_black"))
    for z in (z0, z1):
        out += X.bolt(coll, M, f.fig, "01010-81020", "01643-31032", 0.010, 0.020, f.P(x - t - 0.0002, y, z), EX * -s, 0.002)
    return out


def build(coll, M, s):
    M = dict(H.mats(M)); f = Fr(s); out = [X.obj(coll, M, "fender", f.pn, f.fig, fender(f), "ext_black")]
    g = 0.0002; hol = lambda r: [circ(XO - x, YB, r, 18) for x in XB]
    pl = lambda z0, z1, y0, y1, r, rc, k=0.0008: (lambda bm: (X.plate(bm, f.P(XO, 0, z0 - g), EX * -s, EY, -EZ, rpoly([(0, y0), (XO - XR, y0), (XO - XR, y1), (0, y1)], rc, 4), z0 - z1 - g, hol(r), r=k), bm)[1])(bmesh.new())
    out.append(X.obj(coll, M, "fender_flap", "561-54-87410" if s > 0 else "561-54-87420", f.fig, pl(FLAP[0], FLAP[1], FLAP[2], FLAP[3], 0.0068, 0.003, 0.0010), "ext_rubber", 1200.0))
    bm = pl(STRIP[0], STRIP[1], STRIP[2], STRIP[3], 0.0068, 0.004)
    for x in XB:
        FST.nut(bm, f.P(x, YB, STRIP[1] + 0.0001), -EZ, 0.012, 0.010, conv=_bl)
    out.append(X.obj(coll, M, "fender_strip", "561-54-61541", f.fig, bm, "ext_black"))
    for x in XB:
        out += X.bolt(coll, M, f.fig, "01010-81230", "01643-31232", 0.012, 0.030, f.P(x, YB, RZ[s]), EZ, 0.0025)
    out.append(X.obj(coll, M, "fender_lamp_cover", "561-86-8A990", f.fig, lamp_cover(f), "ext_black")); out += lamp(coll, M, f)
    for dx, d in LB:
        for q in (1, -1):
            out += X.bolt(coll, M, f.fig, "01010-81220", "01643-31232", 0.012, 0.020, f.at(LX + q * dx, d, T), f.n, 0.0025)
    c = (1.030 + 0.019, 2.213 + 0.026)
    out += [plug(coll, M, f, "09415-02512", f.P(LX + q * LW, c[1], c[0]), EX * (s * q), False, 0.003) for q in (1, -1)]
    out.append(plug(coll, M, f, "09415-02512", f.at(2.5565, 0.31), -f.n, False)); out.append(plug(coll, M, f, "09415-05016", f.at(LX, LD), -f.n, True))
    if s > 0:
        out.append(plug(coll, M, f, "09415-02512", f.P(2.5655, f.yt, 1.672), EY, False)); out.append(plug(coll, M, f, "09415-02512", f.P(2.5655, f.yt - T - 0.037, 1.672), -EY, False, 0.003))
    out += cover14(coll, M, f)
    if s < 0:
        out += cover15(coll, M, f)
    for x in TAB_X[s]:                                                # к скобам опор — снизу
        for z in TAB_Z[s]:
            out += X.bolt(coll, M, f.fig, "01010-81230", "01643-31232", 0.012, 0.030, f.P(x, TAB_Y[s] - 0.0122, z), -EY, 0.0025)
    return out
