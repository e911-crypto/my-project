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
YT, YM, YL = 4.180, 3.690, 3.200                                     # боковой поручень: верх, середина, нижний (между стойками 3 и 4) [«Боковой 81754»]
YFT, YFM = 4.065, 3.562                                              # передний 81784: верх, середина (IMG_1612 × IMG_1591: 4,059…4,077; 3,559) [«Передний 81784»]
XN, XE = DK.G1_X                                                     # узел с косынками x −2,243, правый конец −1,690
YP0, YC = 3.026, 3.060
RM_Y = (3.662, 3.768)                                                # две U-скобы обзорного зеркала по высоте
JB2 = 0.034                                                          # шаг двух болтов раскоса по высоте (IMG_1591: 40 пкс при 1200 пкс/м)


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
    for q in (-0.0075, 0.0075):                                       # два болта друг над другом: рис. 642 поз. 14 — 2 шт., IMG_1591 (было один)
        X.plate(bm, jb + EZ * (q + 0.002), -EX, EY, -EZ, rpoly(rect(-0.020, -0.028, 0.050, 0.062), 0.011, 4), 0.004, [circ(0, w, 0.0065, 14) for w in (0.0, JB2)], r=0.001)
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
    o = V((XN + 0.003, 0, ZPF + RR - 0.004))                          # пластина обзорного зеркала: в плоскости вдоль машины, вперёд от стойки (рис. 653, IMG_1591); было — поперёк
    X.plate(bm, o, EZ, EY, -EX, [(0.0, 3.535), (0.020, 3.560), (0.084, 3.655), (0.088, 3.670), (0.088, 3.826), (0.080, 3.835), (0.0, 3.835)], 0.006, [circ(0.049 + a, b, 0.0055, 12) for a in (-0.016, 0.016) for b in RM_Y], r=0.001)
    X.plate(bm, o + V((-0.0005, 3.829, 0)), EZ, -EX, EZ.cross(-EX), rpoly(rect(0.0, 0.0, 0.088, 0.034), [0.002, 0.002, 0.018, 0.010], 4), 0.006, r=0.001)      # загнутый верх пластины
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
    X.plate(bm, jb - EZ * 0.005, EX, EY, EZ, rpoly(rect(-0.018, -0.050, 0.018, 0.054), 0.010, 4), 0.010, [circ(0, w, 0.0065, 14) for w in (0.0, JB2)], r=0.001)
    X.plate(bm, ft + EY * 0.0003, EZ, EX, EY, rpoly(rect(-0.055, -0.055, 0.055, 0.055), 0.022, 4), 0.010, [circ(a, b, 0.0065, 12) for a in (-0.034, 0.034) for b in (-0.040, 0.040)], r=0.0015)
    for k in range(4):
        d = V((math.cos(math.pi / 2 * k), 0, math.sin(math.pi / 2 * k))); X.plate(bm, ft + EY * 0.010 - d.cross(EY) * 0.0025, d, EY, d.cross(EY), [(0.004, 0.0), (0.050, 0.0), (0.044, 0.008), (0.014, 0.095), (0.004, 0.100)], 0.005, r=0.0008)
    out.append(rail(coll, M, "561-54-86981", bm, 0.0136))
    for w in (0.0, JB2):
        out += joint(coll, M, jb + EY * w, EZ, 0.0195)
    for a in (-0.034, 0.034):
        for b in (-0.040, 0.040):
            out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, ft + V((b, 0.0103, a)), EY)
    for q in (-0.040, 0.040):
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (fx + q, DK.DECK_T + 0.0103, fz), EY)
    for c, n in clamps():
        out += X.clamp(coll, M, G, c, n)
    return out


def clamps():
    return [(V((XP, YC, z)), -EX) for z in P] + [(V((x, YC, ZPF)), EZ) for x in (XN, XE)]


# ================================================================ зеркала на боковом поручне (рис. 655), z 4,1
def mirrors_rh(coll, M):
    """Два зеркала 561-54-8A611 (рис. 655): скобы 87120 (к трубам поручня, U-скобы 07283-33442) и 88390 (к зеркалу). Оси — IMG_1612 × IMG_1591 с поправкой
    по палубе: (−3,157; 4,12); стёкла повёрнуты к водителю на 42° / 34°. Было: 24°, кожух 0,355 × 0,405, U-скобы вдоль трубы (сквозь неё)."""
    out = []; hs = (YT - YM) / 2 - RR - 0.0005; q0 = RR + 0.005
    # верхний узел стоит на 0,07 м дальше назад нижнего (оба фото); нижний — против выреза планки 87920 под U-скобу, z 4,253 (рис. 643)
    for ym, n, az, zr in (((YT + YM) / 2, V((0.665, 0.0, -0.747)), 4.065, 4.175), ((YM + YL) / 2, V((0.565, 0.0, -0.825)), 4.130, 4.253)):
        A = V((-3.157, 0, az)); d = V((XP - A.x, 0, zr - A.z)); Lr = d.length; d.normalize(); e = d.cross(EY).normalized()
        leg = [(Lr + s * q0 * d.x, s * q0 * e.x) for s in (-1, 1)]                                   # ноги U-скобы: поперёк трубы, в осях листа
        ax0 = A + EY * ym; L, ax, v, H, yb = CS.mirror_unit(coll, M, GM, ax0 + n.normalized() * 0.060 - EY * 0.011, n, pn="561-54-8A611", w=0.240, h=0.400, Hc=0.362); out += L
        y0, y1 = ym - hs, ym + hs; m = Lr * 0.50; m2 = m + 0.0005; far = Lr + 0.060                   # скоба 7 (88390) — к зеркалу, скоба 1 (87120) — к трубам, спинками друг к другу
        Q = path2([(-0.028, y0), (m, y0), (m, y1), (-0.028, y1)], 0.022, 6); S = Q[-1][0]; bm = bmesh.new()
        X.bent(bm, rpoly(rect(0, -0.032, S, 0.032), 0.012, 4), [circ(0.028, 0, 0.0085, 16), circ(S - 0.028, 0, 0.0085, 16)] + [circ(S / 2 + q, 0, 0.0085 if q > 0 else 0.0055, 14) for q in (-0.09, 0.09)], 0.008, Q,
               lambda a, b, q: V((A.x, 0, A.z)) + d * a + EY * b + e * q)
        out.append(X.obj(coll, M, "mirror_stay", "561-95-88390", GM, bm, "ext_black"))
        Q2 = path2([(far, y1), (m2, y1), (m2, y0), (far, y0)], 0.022, 6); S2 = Q2[-1][0]; bm = bmesh.new()
        X.bent(bm, rpoly(rect(0, -0.032, S2, 0.032), 0.012, 4), [circ(S2 / 2 - q, 0, 0.0085 if q > 0 else 0.0055, 14) for q in (-0.09, 0.09)] + [circ(s, w, 0.0055, 12) for a, w in leg for s in (far - a, S2 - far + a)], 0.008, Q2,
               lambda a, b, q: V((A.x, 0, A.z)) + d * a + EY * b + e * q)
        out.append(X.obj(coll, M, "mirror_stay", "561-54-87120", GM, bm, "ext_black"))
        o_ = V((A.x, 0, A.z)) + d * (m2 + 0.0082); b_ = V((A.x, 0, A.z)) + d * (m - 0.0082)
        out += X.bolt(coll, M, GM, "01010-81640", "01643-31645", 0.016, 0.040, o_ + EY * (ym + 0.09), d) + X.nut_w(coll, M, GM, "01580-11613", "01643-31645", 0.016, b_ + EY * (ym + 0.09), -d, 0.013)
        out += X.bolt(coll, M, GM, "01010-81035", "01643-31032", 0.010, 0.035, o_ + EY * (ym - 0.09), d) + X.nut_w(coll, M, GM, "01597-01009", "01643-31032", 0.010, b_ + EY * (ym - 0.09), -d)
        for y, s in ((ym + YT / 2 - YM / 2, -1), (ym - YT / 2 + YM / 2, 1)):                           # верхний конец скобы — под трубой, нижний — на трубе
            out += CS.u_clip(coll, M, GM, V((XP, y, zr)), EY * s, EX, "07283-33442", RR + 0.0088)
        for s, y in ((-1, y0), (1, y1)):
            out += X.nut_w(coll, M, GM, "01580-11613", "01643-31645", 0.016, V((A.x, y + s * 0.0002, A.z)), EY * s, 0.010)
    return out


def round_mirror(coll, M):
    """Обзорное зеркало L3310 (рис. 653): стойка-треугольник 81871 — нога в двух U-скобах на пластине узла, прямая труба к шарниру, перемычка (IMG_1591). Стекло к водителю:
    центр (−2,153; 3,852; 4,81), Ø 270, IMG_1612 — эллипс 21,5 × 65 пкс; наклон — ОЦЕНКА: шарнир шаровой, на двух фото зеркало повёрнуто по-разному."""
    c = V((-2.153, 3.852, 4.810)); n = V((0.970, -0.060, -0.220)).normalized(); h = c - n * 0.074; out = []; xt = XN + 0.003 + 0.017; zt = ZPF + RR + 0.045
    lo = V((xt, 3.607, zt + 0.010)); k = (3.809 - lo.y) / (h.y - lo.y)
    out += CS.round_mirror(coll, M, GR, c, n, [lo, h - (h - lo).normalized() * 0.0235], [V((xt, 3.622, zt)), V((xt, 3.812, zt)), lo + (h - lo) * k], [], stay_pn="561-54-81871", pn="23W-P86-2890", br=0.011, R=0.135)
    for y in RM_Y:
        out += CS.u_clip(coll, M, GR, V((xt, y, zt)), -EX, EZ, "07283-32236", 0.0232, r=0.011)
        a = [(0.0112 * math.sin(math.radians(q)), 0.017 - 0.0112 * math.cos(math.radians(q))) for q in range(66, -67, -11)]      # седло 07283-52232 под трубу
        bm = bmesh.new(); X.plate(bm, V((XN + 0.0031, y - 0.010, zt)), EZ, EX, EY, [(-0.0102, 0.0), (0.0102, 0.0)] + a, 0.020, r=0.0)
        out.append(X.obj(coll, M, "clip_seat", "07283-52232", GR, bm, "ext_zinc"))
    return out


# ================================================================ маяк E0340 и мачта
def beacon(coll, M):
    """Маяк 08154-12400 (рис. 241): колпак Ø138 × 0,143 со скруглённым верхом, основание Ø160, кронштейн 81340 на литой площадке палубы (4 болта), козырёк 81350.
    Место — площадка рис. 638 (z 4,46) и IMG_1612 × IMG_1591. Было: z 4,425, 2 болта в листе. Короб под полкой спереди — по IMG_1591 / 1612, номера в каталоге нет."""
    out = []; c = V((-2.793, 3.2320, 4.484)); bm = bmesh.new()             # низ колпака; было 3,277 на высоком стакане — по обоим фото колпак сидит прямо на полке
    X.rev(bm, c, EY, [(0.0, -0.0150), (0.080, -0.0150), (0.084, -0.012), (0.084, -0.001), (0.080, 0.0), (0.0, 0.0)], 48)
    for a in (35, 155, 275):                                               # три ушка колпака с винтами
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))); X.boxv(bm, c - EY * 0.012 + d * 0.080 - d.cross(EY) * 0.007, d, EY, d.cross(EY), 0.014, 0.010, 0.014)
    out.append(X.obj(coll, M, "beacon_base", "08154-12400", GB, bm, "ext_black", 1300.0))
    bm = bmesh.new()                                                  # белая табличка на пояске основания, к передне-правому углу
    for k in range(-4, 5):
        a = math.radians(121 + 6 * k); d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * -0.0115 + d * 0.0839 + d.cross(EY) * -0.0044, d, EY, d.cross(EY), 0.0006, 0.010, 0.0088)
    out.append(X.obj(coll, M, "beacon_label", "08154-12400", GB, bm, "ext_label", 1300.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0003, EY, [(0.0775, 0.0), (0.0800, 0.0), (0.0800, 0.030), (0.0770, 0.034), (0.0745, 0.038), (0.0655, 0.140), (0.0620, 0.154), (0.0520, 0.164), (0.0, 0.1680), (0.0, 0.1655), (0.0510, 0.1615), (0.0598, 0.1525), (0.0630, 0.139), (0.0720, 0.038)], 56)
    for k in range(48):                                               # вертикальное рифление нижнего пояса рассеивателя
        a = 2 * math.pi * k / 48; d = V((math.cos(a), 0, math.sin(a))); X.boxv(bm, c + EY * 0.003 + d * 0.0793 - d.cross(EY) * 0.0015, d, EY, d.cross(EY), 0.0022, 0.026, 0.003)
    out.append(X.obj(coll, M, "beacon_globe", "08154-10003", GB, bm, "ext_amber_globe", 1200.0))
    bm = bmesh.new(); X.rev(bm, c + EY * 0.0003, EY, [(0.0, 0.0), (0.034, 0.0), (0.034, 0.030), (0.014, 0.038), (0.012, 0.080), (0.008, 0.092), (0.0, 0.095)], 24)      # цоколь и лампа 08103-02460
    n_ = 14; prof = [(0.046 * math.sin(math.radians(-75 + 150 * i / n_)), 0.040 * (1 - math.cos(math.radians(-75 + 150 * i / n_)))) for i in range(n_ + 1)]                 # вращающийся отражатель — параболическая пластина
    X.plate(bm, c + EY * 0.046 + V((-0.030, 0, -0.024)), V((0.62, 0, -0.78)), V((0.78, 0, 0.62)), EY, [(a, b) for a, b in prof] + [(a, b - 0.002) for a, b in prof[::-1]], 0.092, r=0.0)
    out.append(X.obj(coll, M, "beacon_reflector", "08154-12400", GB, bm, "ext_steel", 1300.0))
    # кронштейн 2: лапа на площадке (4 болта), стенка по внутренней стороне планки 87920, полка с круглым концом наружу
    z0 = c.z; yf = DK.DECK_T + DK.BCN_T + 0.0002; ys = c.y - 0.0152; bm = bmesh.new(); xw = -2.6900; R = 0.080
    Q = path2([(-2.605, yf), (xw, yf), (xw, ys - 0.006), (c.x - R, ys - 0.006)], 0.006, 5)
    S = Q[-1][0]; sc = S - R; zb_ = [z - z0 for z in (4.4040, 4.5160)]
    ctr = [(0.0, zb_[0]), (sc, -R)] + [(sc + R * math.sin(math.pi * k / 16), -R * math.cos(math.pi * k / 16)) for k in range(1, 16)] + [(sc, R), (0.150, R), (0.130, zb_[1]), (0.0, zb_[1])]
    X.bent(bm, ctr, [circ(-2.605 - x, z - z0, 0.0055, 12) for x, z in DK.BCN_B] + [circ(sc, 0.0, 0.030, 24)], -0.006, Q, lambda a, b, q: V((a, b, z0 + q)))
    out.append(X.obj(coll, M, "beacon_bracket", "561-85-81340", GB, bm, "ext_black"))
    for x, z in DK.BCN_B:
        out += X.bolt(coll, M, GB, "01010-81020", "01643-31032", 0.010, 0.020, (x, yf + 0.0062, z), EY)
    # козырёк 5: стенка с передней отбортовкой и полукруглый верх; 2 болта М10×25 в приварные гайки стенки кронштейна
    xi = xw + 0.0063; yt = 3.449; zf = 4.5400; bm = bmesh.new()
    Q = path2([(xi, yf + 0.030), (xi, yt), (c.x - 0.080, yt)], 0.010, 5); S = Q[-1][0]; sc = S - 0.080; hr = 0.080
    ctr = [(0.0, -0.070), (0.16, -0.070), (0.24, -hr), (sc, -hr)] + [(sc + hr * math.sin(math.pi * k / 16), -hr * math.cos(math.pi * k / 16)) for k in range(1, 16)] + [(sc, hr), (S - 0.205, hr), (S - 0.215, zf - z0), (0.0, zf - z0)]
    X.bent(bm, ctr, [circ(0.020, z - z0, 0.0055, 12) for z in (4.440, 4.505)], -0.003, Q, lambda a, b, q: V((a, b, z0 + q)))
    X.plate(bm, V((xi + 0.0005, yf + 0.030, zf - 0.003)), EX, EY, EZ, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.235), (0.018, 0.262), (0.0, 0.262)], 0.003, r=0.0005)
    out.append(X.obj(coll, M, "beacon_cover", "561-85-81350", GB, bm, "ext_black"))
    for z in (4.440, 4.505):
        out += X.bolt(coll, M, GB, "01010-81025", "01643-31032", 0.010, 0.025, (xi + 0.0032, yf + 0.050, z), EX)
    # короб под полкой: передняя стенка до внутренней стороны, дно и наружный торец — снаружи планки 87920
    bm = bmesh.new(); xo, xt, yb = -2.823, -2.7165, 3.155; yu = ys - 0.0064
    X.plate(bm, V((0, 0, 4.5495)), EX, EY, EZ, [(xo, yb), (xt, yb), (xt, 3.176), (-2.6990, 3.176), (-2.6990, yu), (xo, yu)], 0.003, [circ(-2.7260, 3.194, 0.0055, 14)], r=0.0006)
    X.plate(bm, V((xo, yb, 0)), EZ, EY, EX, [(4.4180, 0.0), (4.5497, 0.0), (4.5497, yu - yb), (4.4180, yu - yb)], 0.003, r=0.0006)
    X.plate(bm, V((0, yb, 0)), EX, EZ, EY * -1, [(xo + 0.0002, 4.4180), (xt, 4.4180), (xt, 4.5497), (xo + 0.0002, 4.5497)], 0.003, r=0.0006)
    out.append(X.obj(coll, M, "beacon_box", "НЕТ ДАННЫХ", GB, bm, "ext_black"))
    out += X.bolt(coll, M, GB, "01010-81016", "01643-31032", 0.010, 0.016, (-2.7260, 3.194, 4.5527), EZ)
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
    for q in DK.CLB_X:                                                 # колодки по бокам опоры (IMG_1591, IMG_1612): 40 × 72, вынос 38 мм, по 2 болта М10; назначение и номер — НЕТ ДАННЫХ
        bm = bmesh.new(); X.plate(bm, (q, 3.0615, f + 0.0002), EX, EY, EZ, rpoly(rect(-0.020, -0.036, 0.020, 0.036), 0.004, 3), 0.038, [circ(0.0, w - 3.0615, 0.0055, 16) for w in DK.CLB_Y], r=0.0015)
        out.append(X.obj(coll, M, "clamp_block", "НЕТ ДАННЫХ", fig, bm, "ext_yellow"))
        for w in DK.CLB_Y: out += X.bolt(coll, M, fig, "01010-81055", "01643-31032", 0.010, 0.050, (q, w, f + 0.0384), EZ)
    for q in DK.MAST_B:
        out += X.bolt(coll, M, fig, "01010-81225", "01643-31232", 0.012, 0.025, (q, 3.060, f + 0.0062), EZ)
    for y in (YFT, YFM):                                              # хомуты: пластина на трубе поручня (4 болта) и лента вокруг мачты
        bm = bmesh.new(); X.plate(bm, (x, y, ZPF + RR + 0.0003), EX, EY, EZ, rpoly(rect(-0.095, -0.032, 0.095, 0.032), 0.008, 3), 0.008, [circ(s * q, w, 0.0055, 12) for s in (-1, 1) for q in (0.048, 0.076) for w in (-0.021, 0.021)], r=0.0012)
        out.append(X.obj(coll, M, "mast_plate", "(без номера) Antenna mast", fig, bm, "ext_black")); bm = bmesh.new()
        X.rev(bm, V((x, y + 0.0335, z)), EY, [(r + 0.0004, 0.0), (r + 0.0045, 0.0), (r + 0.0050, 0.0005), (r + 0.0050, 0.0195), (r + 0.0045, 0.020), (r + 0.0004, 0.020)], 36)
        out.append(X.obj(coll, M, "mast_band", "(без номера) Antenna mast", fig, bm, "ext_zinc"))
        bm = bmesh.new(); X.plate(bm, (x, y, ZPF - RR - 0.0063), EX, EY, EZ, rpoly(rect(-0.095, -0.032, 0.095, 0.032), 0.008, 3), 0.006, [circ(s * q, w, 0.0055, 12) for s in (-1, 1) for q in (0.048, 0.076) for w in (-0.021, 0.021)], r=0.0012)
        out.append(X.obj(coll, M, "mast_plate", "(без номера) Antenna mast", fig, bm, "ext_black"))
        for s in (-1, 1):
            for w in (-0.021, 0.021):
                p = V((x + s * 0.076, y + w * 1.0, ZPF + RR + 0.0083)); out += X.bolt(coll, M, fig, "01010-81060", "01643-31032", 0.010, 0.060, p, EZ) + X.nut_w(coll, M, fig, "01597-01009", "01643-31032", 0.010, V((p.x, p.y, ZPF - RR - 0.0063)), -EZ)
    # кабель антенны по мачте
    bm = bmesh.new(); X.tube(bm, [(x + 0.03, 5.066, z - 0.02), (x - 0.040, 4.96, z + 0.02), (x - 0.0365, 4.60, z), (x - 0.0365, 4.10, z), (x - 0.0365, 3.70, z), (x - 0.033, 3.20, z), (x - 0.06, 3.115, z - 0.06), (x - 0.02, 3.108, DK.ZFD - 0.06)], 0.0045, 0.06, 10)
    out.append(X.obj(coll, M, "mast_cable", "(без номера) Antenna mast", fig, bm, "ext_rubber", 1300.0))
    return out


def build_deck_rails(coll, M):
    X.mats(M); n0 = len(coll.objects)
    handrails(coll, M); mirrors_rh(coll, M); round_mirror(coll, M); beacon(coll, M); mast(coll, M)
    return list(coll.objects)[n0:]
