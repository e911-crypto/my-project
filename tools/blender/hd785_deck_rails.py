"""Komatsu HD785-7 — правая палуба: поручни L3100-086007 (рис. 642), зеркала L3320-003001A (рис. 655), обзорное зеркало L3310, маяк E0340-001001
(рис. 241), мачта KOMTRAX — по фото заказчика IMG_1612 / IMG_1591 / IMG_2642 (22.12.2026).

Было (hd785_deck.handrails): трубы Ø 42,7, передний поручень на 0,115 м выше и в z 4,64, зеркал, маяка и мачты не было.
Замеры — docs/measure/deck_R_rails.md (лучи двух камер, расхождение 0…30 мм). Оси машины: x — влево (+), y — вверх, z — вперёд.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_cab_step as CS  # noqa: E402
import hd785_deck as DK  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G, GM, GB, GR = "L3100-086007", "L3320-003001A", "E0340-001001", "L3310-005001A"
RR = DK.RP
XP, ZPF, P = DK.XP, DK.ZPF, DK.POSTS
YT, YM, YL = 4.180, 3.680, 3.290                                     # боковой поручень: верх, середина, нижний (между стойками 3 и 4) [«Боковой 81754»]
YFT, YFM = 4.065, 3.562                                              # передний 81784: верх, середина (IMG_1612 × IMG_1591: 4,059…4,077; 3,559) [«Передний 81784»]
XN, XE = DK.G1_X                                                     # узел с косынками x −2,243, правый конец −1,690
YP0, YC = 3.026, 3.060


def rail(coll, M, pn, bm, r=RR):
    o = X.obj(coll, M, "guard", pn, G, bm, "ext_rail"); o["mass"] = float(o["mass"] * (1 - ((r - 0.0032) / r) ** 2)); return o


def ear(bm, p, n, e, w0=0.030, w1=0.022, h=0.044, t=0.007):
    """Плоская лапка стыка с отверстием Ø13 в p; n — нормаль, e — от отверстия к трубе."""
    e = V(e).normalized(); n = V(n).normalized(); q = V(p) - n * (t / 2); u = e.cross(EY)
    X.plate(bm, q if u.dot(n) > 0 else q + n * t, e, EY, u, rpoly(rect(-w1, -h / 2, w0, h / 2), 0.011, 4), t, [circ(0, 0, 0.0065, 14)], r=0.001)


def joint(coll, M, p, n, grip, fig=G):
    n = V(n).normalized(); q = V(p) + n * (grip / 2)
    return X.bolt(coll, M, fig, "01010-81245", "01643-31232", 0.012, 0.045, q, n) + X.nut_w(coll, M, fig, "01580-11210", "01643-31232", 0.012, V(p) - n * (grip / 2), -n)


def handrails(coll, M):
    out = []; T = lambda bm, pts, b=0.085: X.tube(bm, pts, RR, b)
    z4, z3, z2, z1 = P                                                # z4 — задняя, z1 — передняя стойка
    # 561-54-81754: верх со скосом к задней стойке (рис. 642), середина, нижний ряд у передней пары
    bm = bmesh.new()
    T(bm, [(XP, YP0, z1), (XP, YT, z1), (XP, YT, z4 + 0.30), (XP, 3.80, z4), (XP, YP0, z4)])
    for z in (z3, z2):
        T(bm, [(XP, YP0, z), (XP, YT, z)])
    T(bm, [(XP, YM, z1), (XP, YM, z4)]); T(bm, [(XP, YL, z1), (XP, YL, z2)])
    jf = [V((XP, y, z1 + 0.050)) for y in (YFT, YFM)]; jr = V((XP, 3.745, z4 - 0.050))                  # стык заднего поручня — на прямом участке стойки под изгибом (IMG_1619: болт y 3,765, z 2,375; было y 3,86 — выше изгиба, лапа не доставала до трубы: заказчик, IMG_2654)
    for p in jf:
        ear(bm, p - EX * 0.0038, EX, -EZ, 0.050)
    ear(bm, jr - EX * 0.0038, EX, EZ, 0.052)
    jb = V((XP + 0.052, 3.86, z1))                                    # скоба раскоса 13 (рис. 642 поз. 14)
    for q in (-0.0075, 0.0075):
        ear(bm, jb + EZ * q, EZ, -EX, 0.050, 0.020, 0.075, 0.004)
    out.append(rail(coll, M, "561-54-81754", bm))
    # 561-54-81784: петли от боковой стойки к переду, узел с косынками, пластина обзорного зеркала
    bm = bmesh.new(); zc = z1 + 0.085
    T(bm, [(XP, YFT, zc), (XP, YFT, ZPF), (XE, YFT, ZPF), (XE, YP0, ZPF)], 0.10)
    T(bm, [(XP, YFM, zc), (XP, YFM, ZPF), (XE, YFM, ZPF)], 0.10)
    T(bm, [(XN, YP0, ZPF), (XN, YFT, ZPF)])
    for p in jf:
        ear(bm, p + EX * 0.0038, EX, EZ, 0.046)
    for sx in (-1, 1):                                                # косынки узла — вогнутые, лист 6 мм (IMG_1612, рис. 642)
        for sy in (-1, 1):
            a = 0.115; c = [(0.0, 0.0), (a, 0.0)] + [(a - a * math.sin(math.pi / 2 * k / 8) * 0.90, a - a * math.cos(math.pi / 2 * k / 8) * 0.90) for k in range(9)] + [(0.0, a)]
            X.plate(bm, V((XN, YFM, ZPF - 0.003)), EX * sx, EY * sy, EZ, c, 0.006, r=0.001)
        c = [(0.0, 0.0), (0.075, 0.0)] + [(0.075 - 0.068 * math.sin(math.pi / 2 * k / 6), 0.075 - 0.068 * math.cos(math.pi / 2 * k / 6)) for k in range(7)] + [(0.0, 0.075)]
        X.plate(bm, V((XN, YFT, ZPF - 0.003)), EX * sx, -EY, EZ, c, 0.006, r=0.001)
    yp = 3.700; X.plate(bm, V((XN, yp, ZPF + RR - 0.004)), EX, EY, EZ, rpoly(rect(-0.022, 0, 0.058, 0.190), [0.008, 0.012, 0.030, 0.008], 3), 0.006, [circ(q, w, 0.0055, 12) for q in (0.008, 0.044) for w in (0.045, 0.110)], r=0.001)
    out.append(rail(coll, M, "561-54-81784", bm))
    # 561-54-81792: задний — от стойки 4 вниз к лапе на настиле
    bm = bmesh.new(); fx, fz = DK.G3_FOOT
    T(bm, [(XP, 3.745, z4 - 0.085), (XP + 0.004, 3.748, fz - 0.043), (-2.60, 3.711, fz - 0.010), (-2.40, 3.653, fz), (fx, 3.460, fz), (fx, DK.DECK_T + 0.006, fz)], 0.10)   # наклон по U-скобам крышки 6 (рис. 637, 642)
    ear(bm, jr + EX * 0.0038, EX, -EZ, 0.046)
    X.plate(bm, (fx, DK.DECK_T + 0.0003, fz), EZ, EX, EY, rpoly(rect(-0.040, -0.065, 0.040, 0.065), 0.012, 4), 0.010, [circ(0, q, 0.0065, 12) for q in (-0.040, 0.040)], r=0.0015)
    out.append(rail(coll, M, "561-54-81792", bm))
    for p in jf:
        out += joint(coll, M, p, -EX, 0.0146)
    out += joint(coll, M, jr, -EX, 0.0146)
    # раскос 561-54-86981: труба Ø27, плоский верх, литая лапа с рёбрами на 4 болтах; втулка 6143-11-5630 в скобе
    bm = bmesh.new(); bx, bz = DK.BR_FOOT; ft = V((bx, DK.DECK_T, bz)); X.tube(bm, [jb + V((0.0, -0.035, 0.0)), jb + V((0.03, -0.18, 0.0)), ft + EY * 0.02], 0.0136, 0.10)
    ear(bm, jb, EZ, -EY, 0.05, 0.020, 0.040, 0.010) if False else X.plate(bm, jb - EZ * 0.005, EX, EY, EZ, rpoly(rect(-0.018, -0.050, 0.018, 0.020), 0.010, 4), 0.010, [circ(0, 0, 0.0065, 14)], r=0.001)
    X.plate(bm, ft + EY * 0.0003, EZ, EX, EY, rpoly(rect(-0.055, -0.055, 0.055, 0.055), 0.022, 4), 0.010, [circ(a, b, 0.0065, 12) for a in (-0.035, 0.035) for b in (-0.035, 0.035)], r=0.0015)
    for k in range(4):
        d = V((math.cos(math.pi / 2 * k), 0, math.sin(math.pi / 2 * k))); X.plate(bm, ft + EY * 0.010 - d.cross(EY) * 0.0025, d, EY, d.cross(EY), [(0.004, 0.0), (0.050, 0.0), (0.044, 0.008), (0.014, 0.095), (0.004, 0.100)], 0.005, r=0.0008)
    out.append(rail(coll, M, "561-54-86981", bm, 0.0136))
    out += joint(coll, M, jb, EZ, 0.0195)
    for a in (-0.035, 0.035):
        for b in (-0.035, 0.035):
            out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, ft + V((b, 0.0103, a)), EY)
    for q in (-0.040, 0.040):
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (fx + q, DK.DECK_T + 0.0103, fz), EY)
    for c, n in clamps():
        out += X.clamp(coll, M, G, c, n)
    return out


def clamps():
    return [(V((XP, YC, z)), -EX) for z in P] + [(V((x, YC, ZPF)), EZ) for x in (XN, XE)]


# ================================================================ зеркала L.H. ×2 на стойке z 4,0
def mirrors_rh(coll, M):
    """Два зеркала 561-54-8A611: скобы 87120 (к поручню, U-скобы 07283-33442) и 67131 (к зеркалу); центры (−3,16; 3,965; 4,00) и (−3,155; 3,450; 4,07)."""
    out = []
    for c, za, ys in ((V((-3.150, 3.960, 3.985)), P[2] + 0.255, (4.180, 3.680)), (V((-3.150, 3.455, 4.045)), P[2] + 0.325, (3.680, 3.290))):
        n = V((0.40, -0.04, -0.915)); L, ax, v, H, yb = CS.mirror_unit(coll, M, GM, c, n, pn="561-54-8A611"); out += L
        # скоба 7 (67131): П-образная от оси зеркала к точке x −2,93
        d = V((XP - 0.02 - ax.x, 0, za - ax.z)); Lh = d.length; d.normalize(); e = d.cross(EY).normalized(); y0, y1 = ax.y - 0.262, ax.y + 0.256; m = Lh * 0.50
        Q = path2([(-0.028, y0), (m, y0), (m, y1), (-0.028, y1)], 0.022, 6); S = Q[-1][0]; bm = bmesh.new()
        X.bent(bm, rpoly(rect(0, -0.032, S, 0.032), 0.012, 4), [circ(0.028, 0, 0.0085, 16), circ(S - 0.028, 0, 0.0085, 16)] + [circ(S / 2 + q, 0, 0.0085 if q < 0 else 0.0055, 14) for q in (-0.09, 0.09)], -0.008 if False else 0.008, Q,
               lambda a, b, q: V((ax.x, 0, ax.z)) + d * a + EY * b + e * q)
        out.append(X.obj(coll, M, "mirror_stay", "561-95-88390", GM, bm, "ext_black"))
        # скоба 1 (87120): от скобы 7 к верхней и средней трубам поручня
        yy0, yy1 = ys[1] - RR - 0.009, ys[0] - RR - 0.009; m2 = m + 0.0085; far = Lh + 0.055
        Q2 = path2([(far, yy1), (m2, yy1), (m2, yy0), (far, yy0)], 0.022, 6); S2 = Q2[-1][0]; ym = (y0 + y1) / 2; bm = bmesh.new()
        s_mid = lambda y: (far - m2) + (yy1 - y) - 2 * 0.022 + 0.022 * math.pi / 2 if False else (far - m2 - 0.022) + 0.022 * math.pi / 2 + (yy1 - 0.022 - y)
        X.bent(bm, rpoly(rect(0, -0.032, S2, 0.032), 0.012, 4), [circ(s_mid(ym + q), 0, 0.0085 if q > 0 else 0.0055, 14) for q in (-0.09, 0.09)] + [circ(s, q, 0.0055, 12) for s in (0.038, S2 - 0.038) for q in (-0.022, 0.022)], 0.008, Q2,
               lambda a, b, q: V((ax.x, 0, ax.z)) + d * a + EY * b + e * q)
        out.append(X.obj(coll, M, "mirror_stay", "561-54-87120", GM, bm, "ext_black"))
        o_ = V((ax.x, 0, ax.z)) + d * (m2 + 0.008)
        out += X.bolt(coll, M, GM, "01010-81640", "01643-31645", 0.016, 0.040, o_ + EY * (ym + 0.09), d) + X.nut_w(coll, M, GM, "01580-11613", "01643-31645", 0.016, o_ - d * 0.0165 + EY * (ym + 0.09), -d, 0.013)
        out += X.bolt(coll, M, GM, "01010-81035", "01643-31032", 0.010, 0.035, o_ + EY * (ym - 0.09), d) + X.nut_w(coll, M, GM, "01597-01009", "01643-31032", 0.010, o_ - d * 0.0165 + EY * (ym - 0.09), -d)
        for y, yy in ((ys[0], yy1), (ys[1], yy0)):                    # U-скобы на горизонтальных трубах
            q = V((XP, y, ax.z + (d.z / d.x) * (XP - ax.x) if abs(d.x) > 1e-3 else za)); out += CS.u_clip(coll, M, GM, q, -EY, EZ, "07283-33442", RR + 0.009 + (0.0085 if False else 0.0))
        for s, y in ((-1, y0), (1, y1)):
            out += X.nut_w(coll, M, GM, "01580-11613", "01643-31645", 0.016, V((ax.x, y, ax.z)), EY * s, 0.010)
    return out


def round_mirror(coll, M):
    """Обзорное зеркало L3310 на пластине узла: центр (−2,13; 3,85; 4,77), стекло к водителю и вниз (IMG_1612, IMG_1591, IMG_2642)."""
    c = V((-2.137, 3.855, 4.790)); n = V((0.976, -0.150, 0.160)).normalized(); h = c - n * 0.090   # эллипсы IMG_1612 и IMG_1591 (mirfit); было (0,93; −0,36; 0,01)
    a = V((XN + 0.026, 3.800, ZPF + RR + 0.002)); out = []
    out += CS.round_mirror(coll, M, GR, c, n, [h + n * 0.004, h - n * 0.03, a + EZ * 0.05 + EY * 0.05, a + EY * 0.02 + EZ * 0.010], [h - EY * 0.01, a + EZ * 0.030 - EY * 0.10, a + EZ * 0.012 - EY * 0.075], [], stay_pn="561-54-81871", pn="23W-P86-2890")
    bm = bmesh.new(); X.plate(bm, V((XN, 3.700, ZPF + RR + 0.0022)), EX, EY, EZ, rpoly(rect(-0.006, 0.022, 0.060, 0.135), 0.008, 3), 0.006, [circ(q, w, 0.0055, 12) for q in (0.008, 0.044) for w in (0.045, 0.110)], r=0.001)
    out.append(X.obj(coll, M, "mirror_stay", "561-54-81871", GR, bm, "ext_black"))
    for q in (0.008, 0.044):
        for w in (0.045, 0.110):
            p = V((XN + q, 3.700 + w, ZPF + RR)); out += X.bolt(coll, M, GR, "01010-81025", "01643-31032", 0.010, 0.025, p + EZ * 0.0082, EZ) + X.nut_w(coll, M, GR, "01597-01009", "01643-31032", 0.010, p - EZ * 0.004, -EZ)
    return out


# ================================================================ маяк E0340 и мачта
def beacon(coll, M):
    """Маяк 08154-12400: купол Ø118 × 0,135, основание, кронштейн 561-85-81340 на настиле у переднего угла, козырёк 561-85-81350 (рис. 241)."""
    out = []; c = V((-2.780, 3.262, 4.425)); bm = bmesh.new()
    X.rev(bm, c, EY, [(0.0, -0.060), (0.066, -0.060), (0.070, -0.056), (0.072, -0.004), (0.080, 0.0), (0.080, 0.012), (0.076, 0.014), (0.0, 0.014)], 48)
    for k in range(3):
        a = math.radians(30 + 120 * k); d = V((math.cos(a), 0, math.sin(a))); X.plate(bm, c - EY * 0.0585 + d * 0.050, d, d.cross(EY) * -1, d.cross(d.cross(EY) * -1), rpoly(rect(-0.012, -0.010, 0.022, 0.010), 0.009, 4), 0.008 if False else 0.008, r=0.0015)
    out.append(X.obj(coll, M, "beacon_base", "08154-12400", GB, bm, "ext_black", 1300.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0145, EY, [(0.0715, 0.0), (0.0745, 0.0), (0.0745, 0.030), (0.0735, 0.034), (0.0735, 0.038), (0.0705, 0.134), (0.065, 0.148), (0.052, 0.155), (0.0, 0.158), (0.0, 0.155), (0.050, 0.152), (0.062, 0.146), (0.0675, 0.133), (0.0705, 0.038)], 56)
    for k in range(40):                                               # вертикальное рифление нижнего пояса рассеивателя
        a = 2 * math.pi * k / 32; d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * 0.018 + d * 0.0737 - d.cross(EY) * 0.0015, d, EY, d.cross(EY), 0.0022, 0.026, 0.003)
    out.append(X.obj(coll, M, "beacon_globe", "08154-10003", GB, bm, "ext_amber_lens", 1200.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0145, EY, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.045), (0.012, 0.052), (0.012, 0.085), (0.008, 0.095), (0.0, 0.097)], 24)      # цоколь и лампа 08110
    n_ = 14; prof = [(0.040 * math.sin(math.radians(-70 + 140 * i / n_)), 0.036 * (1 - math.cos(math.radians(-70 + 140 * i / n_)))) for i in range(n_ + 1)]                 # вращающийся отражатель — параболическая пластина
    X.plate(bm, c + EY * 0.050 + V((-0.045, 0, 0)), EZ, EX, EY, [(a, b) for a, b in prof] + [(a, b - 0.002) for a, b in prof[::-1]], 0.085, r=0.0)
    out.append(X.obj(coll, M, "beacon_reflector", "08154-12400", GB, bm, "ext_steel", 1300.0))
    # кронштейн 2: Z-образная скоба: лапа на настиле, стенка 90 мм, круглая полка
    z0 = c.z; yb = DK.DECK_T; ys = c.y - 0.0600; bm = bmesh.new(); xi = -2.655
    Q = path2([(xi + 0.050, yb + 0.0002), (xi, yb + 0.0002), (xi, ys - 0.0060), (c.x - 0.075, ys - 0.0060)], 0.010, 5); S = Q[-1][0]; R = 0.075; sc = S - 0.075
    ctr = [(0.0, -0.075), (sc, -0.075)] + [(sc + R * math.sin(math.pi * k / 16), -R * math.cos(math.pi * k / 16)) for k in range(1, 16)] + [(sc, 0.075), (0.0, 0.075)]
    X.bent(bm, ctr, [circ(0.025, q, 0.0055, 12) for q in (-0.050, 0.050)] + [circ(sc, 0.0, 0.030, 24)] + [circ(0.045 + 0.055, q, 0.0055, 12) for q in (-0.050, 0.050)], -0.006 if False else 0.006, Q, lambda a, b, q: V((a, b, z0 + q)))
    out.append(X.obj(coll, M, "beacon_bracket", "561-85-81340", GB, bm, "ext_black"))
    for q in (-0.050, 0.050):
        out += X.bolt(coll, M, GB, "01010-81020", "01643-31032", 0.010, 0.020, (xi + 0.025, yb + 0.0062, z0 + q), EY)
    # козырёк 5: стенка у маяка со стороны кабины и полукруглый верх
    Q = path2([(xi + 0.0002, yb + 0.060), (xi + 0.0002, c.y + 0.180), (c.x - 0.080, c.y + 0.180)], 0.012, 5); S = Q[-1][0]; sc = S - 0.080
    ctr = [(0.0, -0.075), (sc, -0.080)] + [(sc + 0.080 * math.sin(math.pi * k / 16), -0.080 * math.cos(math.pi * k / 16)) for k in range(1, 16)] + [(sc, 0.080), (0.0, 0.075)]
    bm = bmesh.new(); X.bent(bm, ctr, [circ(0.034, q, 0.0055, 12) for q in (-0.050, 0.050)], 0.003, Q, lambda a, b, q: V((a + 0.0035, b, z0 + q)))
    out.append(X.obj(coll, M, "beacon_cover", "561-85-81350", GB, bm, "ext_black"))
    return out


def mast(coll, M):
    """Мачта антенны (без номера в просмотренных группах; GEN00119 стр. 116): труба Ø48,6, y 3,045…5,075, пластина 190 × 190, два хомута на поручне, опора на борту."""
    out = []; x, z = -2.550, ZPF + RR + 0.034; r = 0.0243; fig = "KOMTRAX"
    bm = bmesh.new(); X.tube(bm, [(x, 3.035, z), (x, 5.070, z)], r, 0.0, 28)
    X.plate(bm, (x, 5.070, z), EZ, EX, EY, rpoly(rect(-0.095, -0.095, 0.095, 0.095), 0.008, 3), 0.006, [circ(a, b, 0.0055, 12) for a in (-0.06, 0.06) for b in (-0.06, 0.06)], r=0.001)
    out.append(X.obj(coll, M, "mast", "(без номера) Antenna mast", fig, bm, "ext_rail"))
    # опора: уголок на переднем борту платформы, полка под торец трубы
    bm = bmesh.new(); f = DK.ZFD; Q = path2([(f + 0.0002, 3.092), (f + 0.0002, 3.026), (f + 0.110, 3.026)], 0.010, 5); S = Q[-1][0]
    X.bent(bm, rpoly(rect(0, -0.085, S, 0.085), 0.010, 3), [circ(0.032, q - x, 0.0065, 12) for q in DK.MAST_B], 0.006, Q, lambda a, b, q: V((x + q, b, a)))
    out.append(X.obj(coll, M, "mast_foot", "(без номера) Antenna mast", fig, bm, "ext_black"))
    for q in DK.MAST_B:
        out += X.bolt(coll, M, fig, "01010-81225", "01643-31232", 0.012, 0.025, (q, 3.060, f + 0.0062), EZ)
    for y in (YFT, YFM):                                              # хомуты: пластина на трубе поручня (4 болта) и лента вокруг мачты
        bm = bmesh.new(); X.plate(bm, (x, y, ZPF + RR + 0.0003), EX, EY, EZ, rpoly(rect(-0.095, -0.032, 0.095, 0.032), 0.008, 3), 0.008, [circ(s * q, w, 0.0055, 12) for s in (-1, 1) for q in (0.048, 0.076) for w in (-0.021, 0.021)], r=0.0012)
        out.append(X.obj(coll, M, "mast_plate", "(без номера) Antenna mast", fig, bm, "ext_black")); bm = bmesh.new()
        X.rev(bm, V((x, y - 0.010, z)), EY, [(r + 0.0004, 0.0), (r + 0.0045, 0.0), (r + 0.0050, 0.0005), (r + 0.0050, 0.0195), (r + 0.0045, 0.020), (r + 0.0004, 0.020)], 36)
        out.append(X.obj(coll, M, "mast_band", "(без номера) Antenna mast", fig, bm, "ext_zinc"))
        bm = bmesh.new(); X.plate(bm, (x, y, ZPF - RR - 0.0063), EX, EY, EZ, rpoly(rect(-0.095, -0.032, 0.095, 0.032), 0.008, 3), 0.006, [circ(s * q, w, 0.0055, 12) for s in (-1, 1) for q in (0.048, 0.076) for w in (-0.021, 0.021)], r=0.0012)
        out.append(X.obj(coll, M, "mast_plate", "(без номера) Antenna mast", fig, bm, "ext_black"))
        for s in (-1, 1):
            for w in (-0.021, 0.021):
                p = V((x + s * 0.076, y + w * 1.0, ZPF + RR + 0.0083)); out += X.bolt(coll, M, fig, "01010-81060", "01643-31032", 0.010, 0.060, p, EZ) + X.nut_w(coll, M, fig, "01597-01009", "01643-31032", 0.010, V((p.x, p.y, ZPF - RR - 0.0063)), -EZ)
    # кабель антенны по мачте
    bm = bmesh.new(); X.tube(bm, [(x + 0.03, 5.066, z - 0.02), (x - 0.040, 4.96, z + 0.02), (x - 0.036, 4.60, z), (x - 0.030, 4.10, z), (x - 0.034, 3.70, z), (x - 0.032, 3.20, z), (x - 0.06, 3.115, z - 0.06), (x - 0.02, 3.108, DK.ZFD - 0.06)], 0.0045, 0.06, 10)
    out.append(X.obj(coll, M, "mast_cable", "(без номера) Antenna mast", fig, bm, "ext_rubber", 1300.0))
    return out


def build_deck_rails(coll, M):
    X.mats(M); n0 = len(coll.objects)
    handrails(coll, M); mirrors_rh(coll, M); round_mirror(coll, M); beacon(coll, M); mast(coll, M)
    return list(coll.objects)[n0:]
