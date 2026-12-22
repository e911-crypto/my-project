"""Komatsu HD785-7 — кабина снаружи (22.12.2026, заново; прежний hd785_cab_body — плоские листы, в машину не ставится).

Каталог: K0200-296001 корпус (рис. 522), 296002A / 296005 двери L.H. / R.H. (523 / 526), 296009 стёкла (530), 296011 стеклоочиститель (532),
296015 знак KOMATSU 09690-P0900 (536), 296038 HD785. Форма и размеры — чертёж габаритов Komatsu (hd785_ext_lib: ZS/YS сбоку, XF/YF спереди) и
фото заказчика 1_front_IMG_1618, 2_left_IMG_1621, IMG_1612. Таблица — docs/measure/cab_exterior_K0200.md.

Корпус — одно тело: многогранник по чертежу (наклонное лобовое стекло, «нос» с гранью-козырьком, вертикальные борта, наклонный зад),
рёбра скруглены, внутри — полость, проёмы дверей и стёкол прорезаны насквозь. Чёрное / жёлтое — по линии чертежа и фото.
Полость вырезается последней (первой она оставалась отдельной поверхностью и «заливалась»: объём был 3,65 м³); верх пола — 3,136 по рис. 708.
Двери полые: снаружи и внутри лист, между ними — механизмы hd785_cabin_doors. Правая дверь короче левой (рис. 526, 529, 708): низ 3,500, под ней — борт
корпуса; её окно — два раздвижных стекла. Знак KOMATSU — один, на левой двери (рис. 536, кол-во 1).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as E  # noqa: E402
from hd785_ext_lib import ZS, YS, XF, YF, EX, EY, EZ, V, plate, rpoly, circ, stadium, rect, tube, bar, obj  # noqa: E402

G1, GDL, GDR, GGL, GWP, GMK, GDC, GACC = "K0200-296001", "K0200-296002A", "K0200-296005", "K0200-296009", "K0200-296011", "K0200-296015", "K0200-296038", "K0200-296013"
XR, XL = XF(1074), XF(1452.5)                      # борта 1,130 / 2,728
YT, YB = 4.695, 3.130                              # крыша (габарит 4695 мм) и низ облицовки
ZA0, ZB0 = ZS(580), ZS(1050)                       # крыша: перед 3,982, зад 2,778
PA1 = (4.303, 3.640)                               # (z, y) низ плоскости лобового стекла (пояс)
PBOT = (4.444, YB)                                 # низ «носа»
PRB = (ZS(1285), YB)                               # низ заднего наклона 2,176
YCR, ZCR = 3.452, 4.412                            # ребро козырька носа (вид спереди 3,464, вид сбоку 3,401 / z 4,423)
XC0, XC1 = XF(1165), XF(1358)                      # концы ребра козырька (вид спереди)
SIDE = [(ZA0, YT), PA1, PBOT, PRB, (ZB0, YT)]      # контур борта (z, y)
# --- нормали и оси наклонных плоскостей
DF = V((0, PA1[1] - YT, PA1[0] - ZA0)).normalized()        # вниз по лобовому стеклу
NF = EX.cross(DF) * -1.0                                     # наружная нормаль (вперёд-вверх)
if NF.z < 0:
    NF = -NF
DR = V((0, PRB[1] - YT, PRB[0] - ZB0)).normalized()        # вниз по задней стенке
NR = V((0, -DR.z, DR.y)); NR = NR if NR.z < 0 else -NR
LF = V((0, PA1[1] - YT, PA1[0] - ZA0)).length
# --- дверь (z, y): передняя кромка параллельна стойке, ниже пояса вертикальна
DOOR = [(ZS(612), YS(245)), (ZS(493), YS(612)), (ZS(493), 3.165), (ZS(905), 3.165), (ZS(905), YS(245))]
DOOR_R = [DOOR[0], DOOR[1], (DOOR[2][0], 3.500), (DOOR[3][0], 3.500), DOOR[4]]        # правая: рис. 708, вид Y
FLOOR_Y = 3.136                                    # верх листа пола (рис. 708: 3,126…3,132; фото панели: 3,13…3,17)
# вырезы пола (рис. 542, 543, 547): клапаны педалей, колонка, вентилятор и отопление, жгуты — контуры (x, z)
FLOOR_HOLES = [("rect", 2.377, 3.980, 0.076, 0.084), ("rect", 2.066, 3.970, 0.076, 0.084), ("circ", 2.226, 4.085, 0.030, 0.0), ("rect", 1.380, 4.155, 0.105, 0.095), ("rect", 1.560, 4.155, 0.105, 0.095),
               ("rect", 1.4675, 3.946, 0.342, 0.039), ("rect", 1.865, 4.290, 0.257, 0.053), ("rect", 1.2515, 4.175, 0.058, 0.166), ("circ", 2.070, 4.235, 0.022, 0.0), ("circ", 2.560, 4.270, 0.022, 0.0),
               ("circ", 1.285, 2.500, 0.033, 0.0), ("circ", 2.440, 2.420, 0.030, 0.0)]
WIN_L, WIN_R = 0.545, 0.300                        # ход стёкол: левое вниз, правое (заднее) вперёд — ОЦЕНКА по месту в двери и рис. 526
DWIN = [(ZS(630), YS(318)), (ZS(551), YS(576)), (ZS(883), YS(576)), (ZS(883), YS(318))]        # проём стекла двери
ZDIV = ZS(647)                                     # стойка раздвижного стекла
QWIN = [(ZS(921), YS(247)), (ZS(921), YS(580)), (ZS(968), YS(622)), (ZS(1155), YS(580)), (ZS(1024), YS(247))]   # заднее боковое стекло (по кромке)
LINE = [(ZS(400), YS(632.5)), (ZS(455), YS(628)), (ZS(905), YS(592)), (ZS(968), YS(650)), (ZS(1230), YS(592))]     # граница чёрного и жёлтого на борту
WS_U = (XF(1086.5), XF(1437))                      # лобовое стекло по уплотнителю: x
WS_V = ((YT - YF(162)) / -DF.y, (YT - YF(378)) / -DF.y)      # по наклонной плоскости от крыши


WIPER_P = V((XF(1322), YF(413), PA1[0] + (ZCR - PA1[0]) * (PA1[1] - YF(413)) / (PA1[1] - YCR)))      # ось вала стеклоочистителя на козырьке носа


def yline(z):
    for (z0, y0), (z1, y1) in zip(LINE[:-1], LINE[1:]):
        if min(z0, z1) - 1e-6 <= z <= max(z0, z1) + 1e-6:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return LINE[0][1] if z > LINE[0][0] else LINE[-1][1]


def _in(poly, u, v):
    c = False
    for i in range(len(poly)):
        (a, b), (d, e) = poly[i - 1], poly[i]
        if (b > v) != (e > v) and u < (d - a) * (v - b) / (e - b) + a:
            c = not c
    return c


def is_yellow(p):
    """Краска корпуса: борт — ниже линии LINE; нос — грани ниже ребра козырька и угловые косынки; зад, крыша, стойки — чёрные."""
    if p.y > 3.70 or (XR + 0.040 < p.x < XL - 0.040 and _in(E.offset(SIDE, 0.030), p.z, p.y)):       # верх и внутренние стенки
        return 0
    front = p.z > PA1[0] - 0.012 + (PA1[1] - p.y) * (PBOT[0] - PA1[0]) / (PA1[1] - PBOT[1]) and XR + 0.02 < p.x < XL - 0.02
    if front:
        t = (PA1[1] - p.y) / (PA1[1] - YCR)          # козырёк — трапеция: сужается от борта к концам ребра
        return 0 if p.y > YCR - 0.004 and XR + (XC0 - XR) * t < p.x < XL + (XC1 - XL) * t else 1
    zr = ZB0 + (YT - p.y) * (PRB[0] - ZB0) / (YT - PRB[1])
    if p.z < zr + 0.030 and XR + 0.03 < p.x < XL - 0.03:
        return 0
    return 1 if p.y < yline(p.z) else 0


HULL = [(0, 1, 2, 3, 4), (5, 9, 8, 7, 6), (0, 5, 6, 1), (1, 6, 11, 10), (10, 11, 7, 2), (1, 10, 2), (6, 7, 11), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)]


def hull(bm, d=0.0, yb=None):
    """Наружный многогранник (d = 0) или полость (d — отступ стенок, yb — пол)."""
    if d == 0.0:
        P = []
        for x in (XR, XL):
            P += [(x, YT, ZA0), (x, PA1[1], PA1[0]), (x, YB, PBOT[0]), (x, YB, PRB[0]), (x, YT, ZB0)]
        P += [(XC0, YCR, ZCR), (XC1, YCR, ZCR)]
        E.polyhedron(bm, P, HULL)
        return
    q = E.offset(SIDE, d); w = E.offset([SIDE[0], SIDE[1], (ZCR, YCR), SIDE[2], SIDE[3], SIDE[4]], d)      # борт и сечение по носу
    zc, yc = min(w, key=lambda p: (p[0] - ZCR) ** 2 + (p[1] - YCR) ** 2); yl = min(y for _, y in q); q = [(z, yb if y < yl + 0.02 else y) for z, y in q]; P = []
    order = [min(q, key=lambda p: (p[0] - a) ** 2 + (p[1] - b) ** 2) for a, b in SIDE]                        # низ полости — на пол, а не на отступ d
    for x in (XR + d, XL - d):
        P += [(x, y, z) for z, y in order]
    P += [(XC0 + 0.4 * d, yc, zc), (XC1 - 0.4 * d, yc, zc)]
    E.polyhedron(bm, P, HULL)


def through(poly, x0, x1, r, n=6):
    bm = bmesh.new(); plate(bm, (x0, 0, 0), EZ, EY, EX, rpoly(poly, r, n), x1 - x0, r=0.0)
    return bm


def grow(poly, d):
    return E.offset(poly, -d)


def ws_poly(d=0.0, r=0.055, n=8):
    return rpoly(rect(WS_U[0] + d, WS_V[0] + d, WS_U[1] - d, WS_V[1] - d), max(r - d, 0.01), n)


RW_U, RW_V = (XR + 0.115, XL - 0.115), (0.135, 1.02)        # заднее стекло (рис. 530; фото 2_left — на большую часть наклонной стенки), по плоскости DR


def body(coll, M):
    """Cab Body Assembly (рис. 522): корпус."""
    bm = bmesh.new(); hull(bm)
    on = lambda p, z, y: abs(p.z - z) < 2e-3 and abs(p.y - y) < 2e-3
    sx = lambda p: abs(p.x - XR) < 2e-3 or abs(p.x - XL) < 2e-3
    # вертикальные рёбра стоек (перед и зад), кромки крыши — крупный радиус; рёбра носа — малый
    E.bevel_edges(bm, lambda a, b: sx(a) and sx(b) and abs(a.x - b.x) < 1e-4 and (({round(a.y, 2), round(b.y, 2)} == {round(YT, 2), round(PA1[1], 2)}) or ({round(a.y, 2), round(b.y, 2)} == {round(YT, 2), round(YB, 2)} and a.z < 3.0 and b.z < 3.0)), 0.034, 5)
    E.bevel_edges(bm, lambda a, b: a.y > YT - 1e-3 and b.y > YT - 1e-3, 0.024, 4)
    E.bevel_edges(bm, lambda a, b: a.z > 4.25 and b.z > 4.25 and a.y < 3.66 and b.y < 3.66 and not (a.y < YB + 1e-3 and b.y < YB + 1e-3), 0.010, 3)
    # проёмы: двери (зазор 6 мм), боковые задние стёкла, лобовое, заднее, люк воздуховода
    for x0, x1 in ((XL - 0.12, XL + 0.05), (XR - 0.05, XR + 0.12)):
        E.boolean(bm, through(grow(DOOR if x0 > 2.0 else DOOR_R, 0.006), x0, x1, 0.026))
        E.boolean(bm, through(E.offset(QWIN, 0.045), x0, x1, 0.035))
    c = bmesh.new(); plate(c, V((0, YT, ZA0)) - NF * 0.12, EX, DF, NF, ws_poly(), 0.17, r=0.0); E.boolean(bm, c)
    c = bmesh.new(); plate(c, V((0, YT, ZB0)) - NR * 0.12, EX, DR, NR, rpoly(rect(RW_U[0], RW_V[0], RW_U[1], RW_V[1]), 0.06, 8), 0.17, r=0.0); E.boolean(bm, c)
    c = bmesh.new(); E.rev(c, WIPER_P - NF * 0.12, NF, [(0.0, 0.0), (0.014, 0.0), (0.014, 0.20), (0.0, 0.20)], 24); E.boolean(bm, c)      # вал стеклоочистителя
    c = bmesh.new(); plate(c, (XL - HARN_L[1] - 0.0065, HARN_L[0] - 0.0065, 3.090), EX, EY, EZ, rect(0, 0, 0.013, 0.013), 0.070, r=0.0); E.boolean(bm, c)      # жгут левой двери
    c = bmesh.new(); plate(c, (XL - 0.075, HARN_L[0] - 0.0065, 3.090), EX, EY, EZ, rect(0, 0, 0.055, 0.013), 0.013, r=0.0); E.boolean(bm, c)
    dn = V((0, YB - YCR, PBOT[0] - ZCR)).normalized(); nn = V((0, -dn.z, dn.y)); nn = nn if nn.z > 0 else -nn                                        # окно наружного воздуха за люком носа
    c = bmesh.new(); plate(c, V((XF(1214) + 0.030, YCR, ZCR)) - nn * 0.13, EX, -dn, nn, rpoly(rect(0, -0.235, XF(1290) - XF(1214) - 0.060, -0.080), 0.010), 0.15, r=0.0); E.boolean(bm, c)
    for kind, x, z, a, b in FLOOR_HOLES:
        c = bmesh.new(); plate(c, (x, YB - 0.02, z), EX, EZ, EY, circ(0, 0, a, 24) if kind == "circ" else rpoly(rect(-a / 2, -b / 2, a / 2, b / 2), 0.010), 0.06, r=0.0); E.boolean(bm, c)
    inn = bmesh.new(); hull(inn, 0.055, FLOOR_Y); v0 = bm.calc_volume(signed=False); E.boolean(bm, inn)        # полость — последней
    v1 = abs(bm.calc_volume()); bad = sum(1 for e in bm.edges if not e.is_manifold)
    if v1 > 0.2 * v0 or bad:
        raise RuntimeError("корпус кабины: объём %.3f → %.3f м³, незамкнутых рёбер %d" % (v0, v1, bad))
    print("корпус кабины: объём %.3f м³, незамкнутых рёбер 0" % v1)
    E.two_tone(bm, list(zip(LINE[:-1], LINE[1:])), is_yellow)
    bm.normal_update(); mid = E._bl(V((0.5 * (XL + XR), 3.90, 3.40)))
    for f in bm.faces:                                          # внутри кабины — тёмные стенки и пол (фото 2020 и 2022 гг.), жёлтое только снаружи
        q = f.calc_center_median()
        if (mid - q).dot(f.normal) > 0 and XR + 0.050 < q.x < XL - 0.050 and q.z > FLOOR_Y - 0.004:
            f.material_index = 0
    return obj(coll, M, "cab_body", "(без номера) Cab Body Assembly", G1, bm, ["ext_black", "ext_yellow"], 7850.0 * 0.09)        # стенки в сетке — 55 мм, масса — по листу 4…5 мм (ОЦЕНКА)


def roof_details(coll, M):
    """Проушины подъёма ×4 на верхних балках, накладки углов крыши (рис. 522), таблички LIFT (фото 2_left)."""
    out = []; bm = bmesh.new()
    for z in (ZS(658), ZS(965)):
        for x in (XF(1425) - 0.006, XF(1096) - 0.006):
            prof = [(-0.045, 0.0), (0.045, 0.0), (0.022, 0.040)] + [(0.026 * math.cos(math.radians(t)), 0.034 + 0.026 * math.sin(math.radians(t))) for t in range(20, 161, 20)] + [(-0.022, 0.040)]
            plate(bm, (x, YT - 0.002, z), EZ, EY, EX, prof, 0.012, [circ(0.0, 0.034, 0.012, 20)], r=0.002)
    for x, z in ((XL - 0.072, ZA0 - 0.080), (XR + 0.072, ZA0 - 0.080), (XL - 0.072, ZB0 + 0.080), (XR + 0.072, ZB0 + 0.080)):
        plate(bm, (x, YT, z), EX, EZ, EY, rpoly(rect(-0.045, -0.050, 0.045, 0.050), 0.018), 0.005, r=0.002)
    out.append(obj(coll, M, "cab_lift_eye", "(без номера) Cab Body Assembly", G1, bm, "ext_black"))
    return out


def seal_ring(bm, o, eu, ev, en, poly, w_out, w_in, h):
    """Резиновый профиль по контуру: наружу на w_out, внутрь на w_in, выступ h со скруглением."""
    plate(bm, o, eu, ev, en, E.offset(poly, -w_out), h, [E.offset(poly, w_in)], r=min(0.004, h * 0.45), nr=3)


def windshield(coll, M):
    """Лобовое стекло с уплотнителем, нижняя и верхняя ручки, стеклоочиститель (рис. 530, 532; фото 1_front)."""
    out = []; O = V((0, YT, ZA0))
    bm = bmesh.new(); seal_ring(bm, O - NF * 0.018, EX, DF, NF, ws_poly(), 0.010, 0.020, 0.0215)
    out.append(obj(coll, M, "cab_ws_seal", "561-54-84871", GGL, bm, "ext_rubber", E.RUBBER))
    bm = bmesh.new(); plate(bm, O - NF * 0.009, EX, DF, NF, ws_poly(0.004), 0.006, r=0.001)
    out.append(obj(coll, M, "cab_glass_front", "(без номера) Glass, Front", GGL, bm, "ext_glass", E.GLASS))
    # поручни-скобы: над стеклом и под ним (вид спереди 1105…1240, y 148 и 388 пкс), Ø 18, вылет 55 мм
    bm = bmesh.new()
    for yy, xs in ((YF(149), (XF(1108), XF(1238))), (YF(388.5), (XF(1108), XF(1238)))):
        if yy > 4.0:
            p0 = O + DF * ((YT - yy) / -DF.y); n = NF
        else:                                                                     # нижняя — на козырьке носа
            t = (PA1[1] - yy) / (PA1[1] - YCR); p0 = V((0, yy, PA1[0] + (ZCR - PA1[0]) * t)); n = V((0, ZCR - PA1[0], PA1[1] - YCR)).normalized()
        a, b = V((xs[0], p0.y, p0.z)), V((xs[1], p0.y, p0.z))
        tube(bm, [a - n * 0.004, a + n * 0.055, b + n * 0.055, b - n * 0.004], 0.009, 0.030, 16)
        for q in (a, b):
            E.rev(bm, q - n * 0.001, n, [(0.0, 0.0), (0.017, 0.0), (0.017, 0.004), (0.012, 0.008), (0.0, 0.008)], 20)
    out.append(obj(coll, M, "cab_grip_front", "(без номера) Cab Body Assembly", G1, bm, "ext_rail"))
    return out


def wiper(coll, M):
    """Стеклоочиститель лобового стекла (рис. 532): ось на козырьке носа, рычаг, щётка вдоль нижней кромки (вид спереди)."""
    out = []; O = V((0, YT, ZA0))
    nz = V((0, ZCR - PA1[0], PA1[1] - YCR)).normalized()
    onnose = lambda px, py, h: V((XF(px), YF(py), PA1[0] + (ZCR - PA1[0]) * (PA1[1] - YF(py)) / (PA1[1] - YCR))) + nz * h
    onglass = lambda px, py, h: V((XF(px), 0, 0)) + O + DF * ((YT - YF(py)) / -DF.y) + NF * h
    P = WIPER_P
    bm = bmesh.new(); E.rev(bm, P - nz * 0.002, nz, [(0.0, 0.0), (0.024, 0.0), (0.024, 0.010), (0.016, 0.018), (0.016, 0.030), (0.019, 0.032), (0.019, 0.046), (0.012, 0.052), (0.0, 0.052)], 28)
    a = P + nz * 0.040; m = onglass(1262, 384, 0.050); b = onglass(1180, 361.5, 0.034)
    bar(bm, a, m, NF, 0.012, 0.024, 0.004); bar(bm, m - (m - a).normalized() * 0.012, b, NF, 0.008, 0.016, 0.003)
    out.append(obj(coll, M, "cab_wiper_arm", "569-54-84180", GWP, bm, "ext_rail"))
    bm = bmesh.new(); q0, q1 = onglass(1098, 359.5, 0.024), onglass(1255, 357.5, 0.024)
    bar(bm, q0, q1, NF, 0.012, 0.010, 0.003)
    for t in (0.12, 0.37, 0.63, 0.88):
        c = q0.lerp(q1, t); bar(bm, c - NF * 0.012, c + NF * 0.002, (q1 - q0).normalized(), 0.018, 0.008, 0.002)
    bar(bm, q0.lerp(q1, 0.12) + NF * 0.003, q0.lerp(q1, 0.88) + NF * 0.003, NF, 0.005, 0.010, 0.002)
    out.append(obj(coll, M, "cab_wiper_blade", "569-54-84190", GWP, bm, "ext_rail"))
    bm = bmesh.new(); bar(bm, q0 - NF * 0.020, q1 - NF * 0.020, NF, 0.014, 0.005, 0.002)
    out.append(obj(coll, M, "cab_wiper_rubber", "569-54-84190", GWP, bm, "ext_rubber", E.RUBBER))
    # ход щётки: вокруг оси мотора в плоскости стекла; стоянка — внизу (0°), верхнее положение ≈ 95° (ОЦЕНКА по стеклу 1,48 × 0,92 м)
    for k, o in enumerate(out):
        if k == 0:
            E.joint(o, "cab_wiper", "rot", tuple(P), tuple(-NF), 0.0, 95.0, "Стеклоочиститель: прерывисто (INT), медленно (LOW), быстро (HI); выключен — щётка возвращается вниз", None, {"стоянка": 0.0, "верх": 95.0})
        else:
            E.joint(o, "cab_wiper")
    return out


def nose(coll, M):
    """Люк фильтра кондиционера с прорезями на носу, 4 винта (вид спереди 1213…1290 × 412…487; фото: верх чёрный, низ жёлтый)."""
    out = []
    dn = V((0, YB - YCR, PBOT[0] - ZCR)).normalized(); nn = V((0, dn.z * -1, dn.y)); nn = nn if nn.z > 0 else -nn
    nz = V((0, ZCR - PA1[0], PA1[1] - YCR)).normalized(); up = V((0, PA1[1] - YCR, PA1[0] - ZCR)).normalized()
    x0, x1 = XF(1214), XF(1290); C = V((0, YCR, ZCR))
    w = x1 - x0; hh = 0.262
    bm = bmesh.new(); holes = []
    for r in range(4):
        for k in range(3):
            holes.append(stadium(w * (k + 0.5) / 3, -0.078 - 0.034 * r, w / 3 - 0.018, 0.011, 0.0, 5))
    plate(bm, V((x0, YCR, ZCR)) + nn * 0.0005, EX, -dn, nn, rpoly([(0, -hh), (w, -hh), (w, -0.002), (0, -0.002)], [0.016, 0.016, 0.0, 0.0]), 0.0035, holes, r=0.001)
    out.append(obj(coll, M, "cab_nose_hatch", "561-54-8A880", GACC, bm, "ext_yellow"))
    bm = bmesh.new(); plate(bm, V((x0, YCR, ZCR)) + nz * 0.0005, EX, up, nz, rpoly([(0, 0.002), (w, 0.002), (w, 0.062), (0, 0.062)], [0.0, 0.0, 0.016, 0.016]), 0.0035, r=0.001)
    out.append(obj(coll, M, "cab_nose_hatch_top", "561-54-8A880", GACC, bm, "ext_black"))
    bm = bmesh.new(); plate(bm, V((x0, YCR, ZCR)) + nn * 0.0002, EX, -dn, nn, rect(0.02, -0.200, w - 0.02, -0.055), 0.0004, r=0.0)
    out.append(obj(coll, M, "cab_nose_hatch_net", "561-54-8A880", GACC, bm, "ext_rubber", E.RUBBER))
    for x, on_top in ((x0 + 0.018, 1), (x1 - 0.018, 1), (x0 + 0.018, 0), (x1 - 0.018, 0)):
        p, n = (C + up * 0.045 + nz * 0.004, nz) if on_top else (C + dn * (hh - 0.018) + nn * 0.004, nn)
        out += E.bolt(coll, M, GACC, "01010-80616", "01643-30623", 0.006, 0.012, V((x, p.y, p.z)), n, 0.0016)
    # HD785 на козырьке справа по кадру (вид спереди 1320…1398, базовая линия 403)
    t = (PA1[1] - YF(403.2)) / (PA1[1] - YCR); o = V((XF(1320), YF(403.2), PA1[0] + (ZCR - PA1[0]) * t)) + nz * 0.0006; W = XF(1398) - XF(1320)
    for n_, mt in (("HD", "ext_yellow"), ("785", "ext_white")):
        bm = bmesh.new(); E.logo(bm, n_, o, EX, up, nz, W); out.append(obj(coll, M, "cab_mark_hd785_%s" % n_, "561-93-81370", GDC, bm, mt, 1200.0))
    return out


def door(coll, M, s):
    """Дверь (s = +1 левая, −1 правая): полотно с рамкой окна, уплотнитель, стёкла (передняя форточка и сдвижное), стойка, ручка, замок, петли."""
    out = []; fig = GDL if s > 0 else GDR; pn = "561-54-84115" if s > 0 else "561-54-84514"; X0 = XL if s > 0 else XR
    n = EX * s; CT = DOOR if s > 0 else DOOR_R; yb = CT[2][1]
    P = rpoly(CT, 0.022); W = rpoly(DWIN, 0.028)
    bm = bmesh.new(); plate(bm, V((X0, 0, 0)) - n * 0.046, EZ, EY, n, P, 0.0475, [W], r=0.006, nr=3)
    for q, d0, d1 in door_cuts(s):                              # полость, сервисные окна внутреннего листа, щель стекла, зев замка
        c = bmesh.new(); plate(c, V((X0, 0, 0)) - n * d1, EZ, EY, n, q, d1 - d0, r=0.0); E.boolean(bm, c)
    E.two_tone(bm, list(zip(LINE[1:3], LINE[2:4])), lambda p: 1 if p.y < yline(p.z) and abs(p.x - X0) < 0.020 else 0)
    # чаша ручки
    hc = (0.5 * (ZS(552) + ZS(608)), YS(643)); hw, hh = ZS(552) - ZS(608), YS(631) - YS(655)
    c = bmesh.new(); plate(c, V((X0, 0, 0)) - n * 0.022, EZ, EY, n, rpoly(rect(hc[0] - hw / 2 + 0.006, hc[1] - hh / 2 + 0.006, hc[0] + hw / 2 - 0.006, hc[1] + hh / 2 - 0.006), 0.010), 0.05, r=0.0)
    E.boolean(bm, c)
    for f in bm.faces:                                         # после булева индексы граней выреза — чёрные
        q = f.calc_center_median(); p = V((q.x, q.z, -q.y))
        f.material_index = 1 if p.y < yline(p.z) and abs(p.x - X0) < 0.0075 + 1e-4 and not (abs(p.x - X0) > 0.0030 and abs(p.z - hc[0]) < hw / 2 and abs(p.y - hc[1]) < hh / 2) else 0
    out.append(obj(coll, M, "cab_door", pn, fig, bm, ["ext_black", "ext_yellow"], 7850.0 * 0.25))
    # уплотнитель окна, рамка, стойка между стёклами
    bm = bmesh.new(); seal_ring(bm, V((X0, 0, 0)) - n * 0.030, EZ, EY, n, W, 0.006, 0.014, 0.0305)
    if s > 0:                                                   # щель опускного стекла внизу уплотнителя
        c = bmesh.new(); plate(c, V((X0, 0, 0)) - n * 0.0315, EZ, EY, n, rect(DOOR[3][0] + 0.052, DWIN[1][1] - 0.02, ZDIV + 0.014, DWIN[1][1] + 0.0200), 0.0175, r=0.0); E.boolean(bm, c)
    if s > 0:
        bar(bm, V((X0, DWIN[1][1] - 0.002, ZDIV)) - n * 0.018, V((X0, DWIN[0][1] + 0.002, ZDIV)) - n * 0.018, EZ, 0.022, 0.024, 0.004)
    out.append(obj(coll, M, "cab_door_seal", "561-54-84132" if s > 0 else "561-54-84532", fig, bm, "ext_rubber", E.RUBBER))
    g = E.offset(DWIN, 0.004); za = ZDIV + 0.002; zb = ZDIV - 0.002
    ytop, ybot = g[0][1] if g[0][1] > 4 else max(q[1] for q in g), min(q[1] for q in g)
    slant = lambda y: DWIN[0][0] + (DWIN[1][0] - DWIN[0][0]) * (DWIN[0][1] - y) / (DWIN[0][1] - DWIN[1][1]) - 0.005
    if s < 0:                                                   # рис. 526: стык стёкол параллелен передней кромке; переднее — 0,39 ширины окна по низу
        zf = lambda y, k: slant(y) - k * (DWIN[1][0] - DWIN[2][0])
        front = [(zf(ybot, 0.39), ybot), (slant(ybot), ybot), (slant(ytop), ytop), (zf(ytop, 0.39), ytop)]; rear = [(DWIN[2][0] + 0.004, ybot), (zf(ybot, 0.355), ybot), (zf(ytop, 0.355), ytop), (DWIN[2][0] + 0.004, ytop)]
    else:                                                       # опускное стекло — со срезом заднего нижнего угла (рис. 523 поз. 15)
        yg = ybot - 0.020; front = [(za, ybot), (slant(ybot), ybot), (slant(ytop), ytop), (za, ytop)]; rear = [(DWIN[2][0] + 0.004, yg + 0.060), (DWIN[2][0] + 0.040, yg), (zb + 0.012, yg), (zb + 0.012, ytop), (DWIN[2][0] + 0.004, ytop)]
    bm = bmesh.new(); plate(bm, V((X0, 0, 0)) - n * 0.016, EZ, EY, n, front, 0.005, r=0.0008)
    out.append(obj(coll, M, "cab_door_glass_vent", "561-54-84283" if s > 0 else "56E-54-24333", fig, bm, "ext_glass", E.GLASS))
    bm = bmesh.new(); plate(bm, V((X0, 0, 0)) - n * 0.023, EZ, EY, n, rear, 0.005, r=0.0008)
    out.append(obj(coll, M, "cab_door_glass_main", "569-54-84311" if s > 0 else "56E-54-24343", fig, bm, "ext_glass", E.GLASS))
    # ручка: рамка чаши, язычок; личинка замка
    bm = bmesh.new(); R0 = rpoly(rect(hc[0] - hw / 2, hc[1] - hh / 2, hc[0] + hw / 2, hc[1] + hh / 2), 0.012)
    plate(bm, V((X0, 0, 0)) + n * 0.0012, EZ, EY, n, R0, 0.004, [E.offset(R0, 0.009)], r=0.0015)
    plate(bm, V((X0, 0, 0)) - n * 0.0205, EZ, EY, n, E.offset(R0, 0.0065), 0.002, r=0.0)
    E.rev(bm, V((X0, YS(642), ZS(531))) + n * 0.0008, n, [(0.0, 0.0), (0.0125, 0.0), (0.0125, 0.003), (0.0095, 0.0045), (0.0, 0.0045)], 24)
    out.append(obj(coll, M, "cab_door_handle", "561-54-84370" if s > 0 else "561-54-84380", "K0200-296003" if s > 0 else "K0200-296006", bm, "ext_rail"))
    bm = bmesh.new(); plate(bm, V((X0, 0, 0)) - n * 0.008, EZ, EY, n, rpoly(rect(hc[0] - hw / 2 + 0.013, hc[1] - 0.004, hc[0] + hw / 2 - 0.013, hc[1] + hh / 2 - 0.010), 0.004), 0.008, r=0.0025)
    out.append(obj(coll, M, "cab_door_paddle", "561-54-84370" if s > 0 else "561-54-84380", "K0200-296003" if s > 0 else "K0200-296006", bm, "ext_rail"))
    bm = bmesh.new(); E.rev(bm, V((X0, YS(642), ZS(531))) + n * 0.0052, n, [(0.0, 0.0), (0.0065, 0.0), (0.0065, 0.0012), (0.0, 0.0012)], 20)
    out.append(obj(coll, M, "cab_door_key", "561-54-84370" if s > 0 else "561-54-84380", "K0200-296003" if s > 0 else "K0200-296006", bm, "ext_zinc"))
    # притвор: коробка проёма и резиновый уплотнитель за полотном двери (по всему периметру; без него зазор просвечивает)
    bm = bmesh.new(); seal_ring(bm, V((X0, 0, 0)) - n * 0.066, EZ, EY, n, P, 0.016, 0.020, 0.0195)
    out.append(obj(coll, M, "cab_door_weatherstrip", "561-54-84132" if s > 0 else "561-54-84532", fig, bm, "ext_rubber", E.RUBBER))
    # петли 14X-911-1330 ×2 на задней кромке двери (вид сбоку: y 4,43…4,23 и 3,48…3,29)
    zh = ZS(910); fixed = []
    for y0, y1 in ((YS(400), YS(320)), (YS(765), YS(690)) if s > 0 else (yb + 0.050, yb + 0.050 + YS(690) - YS(765))):
        bm = bmesh.new(); m = (y1 - y0) / 3
        for k in range(3):
            E.rev(bm, V((X0, y0 + m * k + 0.001, zh)) + n * 0.013, EY, [(0.0, 0.0), (0.0085, 0.0), (0.0100, 0.0015), (0.0100, m - 0.0035), (0.0085, m - 0.002), (0.0, m - 0.002)], 20)
            sg = 1 if k % 2 == 0 else -1
            plate(bm, V((X0, 0, 0)) + n * 0.0012, EZ, EY, n, rect(*sorted((zh, zh + sg * 0.026))[:1], y0 + m * k + 0.002, sorted((zh, zh + sg * 0.026))[1], y0 + m * (k + 1) - 0.002), 0.006, r=0.0015)
        out.append(obj(coll, M, "cab_door_hinge", "14X-911-1330", fig, bm, "ext_black" if y0 > 4 else "ext_yellow"))
        # створка корпуса — во всю высоту петли, 3 болта M10 × 25 (рис. 529 поз. 1, 2); с дверью не движется
        bm = bmesh.new(); plate(bm, V((X0, 0, 0)) + n * 0.0002, EZ, EY, n, rpoly(rect(zh - 0.056, y0, zh - 0.0265, y1), 0.004), 0.0058, r=0.0015); fixed.append(obj(coll, M, "cab_hinge_leaf", "14X-911-1330", fig, bm, "ext_black" if y0 > 4 else "ext_yellow"))
        for t in (0.17, 0.5, 0.83):
            fixed += E.bolt(coll, M, "K0200-348008", "01010-81025", "01643-31032", 0.010, 0.025, V((X0, y0 + (y1 - y0) * t, zh - 0.0420)) + n * 0.0060, n, 0.0020)
    # KOMATSU 09690-P0900 (900 мм): вид сбоку 527…880 пкс, базовая линия 801
    if s > 0:
        w = ZS(527) - ZS(880); o = V((X0, YS(800.5), ZS(527))) + n * 0.0018
        bm = bmesh.new(); E.logo(bm, "KOMATSU", o, EZ * (-s), EY, n, w)
        out.append(obj(coll, M, "cab_mark_komatsu", "09690-P0900", GMK, bm, "ext_blue", 1200.0))
    # кинематика: дверь на петлях задней кромки открывается наружу-назад на 85°; левое стекло опускается в полость двери подъёмником
    # 56B-54-14352 с электроприводом (рис. 523 поз. 3, 20); правое заднее стекло сдвигается вперёд рукой за замок 22M-54-16540 (рис. 526)
    side = "L" if s > 0 else "R"; nd, ng = "cab_door_" + side, "cab_window_" + side
    first = True
    for o in out:
        t = o.name.split("@")[0]
        if t in ("cab_door_weatherstrip",):
            continue
        if t == "cab_door_glass_main":
            h = WIN_L if s > 0 else WIN_R
            E.joint(o, ng, "lin", (X0, DWIN[1][1], DWIN[2][0]), (0, -1, 0) if s > 0 else (0, 0, 1), 0.0, h, "Стекло двери L.H.: 0 — закрыто, 0,545 м — опущено (стеклоподъёмник)" if s > 0 else "Заднее стекло двери R.H.: отпереть замок и сдвинуть вперёд на 0,3 м", nd,
                    {"закрыто": 0.0, "открыто": h})
        elif t == "cab_door_paddle":
            E.joint(o, "cab_door_paddle_" + side, "rot", (X0 - s * 0.004, hc[1] + hh / 2 - 0.010, hc[0]), (0, 0, s), 0.0, 22.0, "Наружная ручка двери %s: потянуть низ клавиши на себя — замок отпирается; возвратная. Угол 22° — ОЦЕНКА" % ("L.H." if s > 0 else "R.H."), nd, {"отпущена": 0.0, "открыть": 22.0})
        elif t == "cab_door_key":
            E.joint(o, "cab_door_key_" + side, "rot", (X0, YS(642), ZS(531)), (s, 0, 0), -90.0, 90.0, "Личинка замка двери 427-56-11790: поворот ключа — запереть / отпереть. Углы — ОЦЕНКА", nd, {"вынут": 0.0})
        elif t == "cab_door":
            E.joint(o, nd, "rot", (X0 + s * 0.013, 0.0, zh), (0, s, 0), 0.0, 85.0, "Дверь %s: 0 — закрыта, 85° — открыта до упора" % ("L.H." if s > 0 else "R.H."), None, {"закрыта": 0.0, "открыта": 85.0})
        else:
            E.joint(o, nd)
    return out + fixed


REG = (3.3450, 3.4725)                              # ось рычага стеклоподъёмника (z, y)
HARN_L = (3.390, 0.0250)                            # проход жгута левой двери: y, глубина


def door_cuts(s):
    """Вырезы в полотне двери (контур (z, y), глубина от наружной плоскости, м): окна внутреннего листа (рис. 523, 526 поз. 1), щель стекла, зев замка;
    последней — полость под окном (вырезанная первой, она «заливается» следующим вырезом)."""
    yb = (DOOR if s > 0 else DOOR_R)[2][1]; zf = DOOR[1][0]; zr = DOOR[3][0]; yt = DWIN[1][1] - 0.015; k = (DOOR[1][0] - DOOR[0][0]) / (DOOR[0][1] - DOOR[1][1]); z0, y0 = REG
    # окна: наружная ручка, замок, внутренняя ручка; у левой — мотор, направляющая и разъём, у правой — облегчение
    win = [rect(3.922, max(3.560, yb + 0.045), 4.036, 3.690), rect(4.082, 3.545, 4.172, 3.640), rect(3.690, 3.630, 3.780, 3.680)]; A = []
    if s > 0:
        win += [rect(z0 - 0.129, y0 - 0.0365, z0 - 0.059, y0 + 0.0365), rect(3.526, y0 - 0.0185, 3.734, y0 + 0.095), rect(3.227, 3.226, 3.331, 3.332)]
        A += [(rect(zr + 0.052, yt - 0.005, ZDIV + 0.014, DWIN[1][1] + 0.004), 0.0140, 0.0290), (rect(zr - 0.010, HARN_L[0] - 0.0062, zr + 0.020, HARN_L[0] + 0.0062), HARN_L[1] - 0.0062, HARN_L[1] + 0.0062)]
    else:
        win += [rect(3.250, 3.560, 3.330, 3.690), rect(3.420, 3.547, 3.610, 3.690)]
    A += [(rpoly(q, 0.012), 0.0400, 0.0500) for q in win]
    A.append((rect(zf - 0.045, LOCK_Y - 0.011, zf + 0.004, LOCK_Y + 0.011), 0.0140, 0.0500)); e = 0.0045
    A.append((rpoly([(zr + e, yb + e), (zf - e, yb + e), (zf - e, DOOR[1][1] - 0.002), (zf - e - k * (yt - DOOR[1][1] + 0.002), yt), (zr + e, yt)], 0.014), 0.0025, 0.0435))
    return A


LOCK_Y = 3.590                                     # середина замка на передней кромке двери (рис. 524, 527: под изломом кромки)


def rear_windows(coll, M):
    """Вклеенные стёкла: боковые задние (чёрная керамическая кайма + прозрачное поле со скруглёнными углами — фото 2_left) и заднее."""
    out = []
    for X0, s in ((XL, 1), (XR, -1)):
        n = EX * s; P = rpoly(QWIN, 0.012); C = rpoly(E.offset(QWIN, 0.052), [0.040, 0.050, 0.060, 0.050, 0.040] if E.area(QWIN) > 0 else 0.045, 8)
        bm = bmesh.new(); plate(bm, V((X0, 0, 0)) + n * 0.0004, EZ, EY, n, P, 0.0045, [C], r=0.0012)
        out.append(obj(coll, M, "cab_glass_side_frit", "(без номера) Glass, Side", GGL, bm, "ext_frit", E.GLASS))
        bm = bmesh.new(); plate(bm, V((X0, 0, 0)) + n * 0.0004, EZ, EY, n, E.offset(C, 0.0001), 0.0044, r=0.0)
        out.append(obj(coll, M, "cab_glass_side", "(без номера) Glass, Side", GGL, bm, "ext_glass", E.GLASS))
    O = V((0, YT, ZB0)); R0 = rpoly(rect(RW_U[0], RW_V[0], RW_U[1], RW_V[1]), 0.06, 8)
    bm = bmesh.new(); seal_ring(bm, O - NR * 0.018, EX, DR, NR, R0, 0.010, 0.020, 0.0215)
    out.append(obj(coll, M, "cab_rw_seal", "561-54-84881", GGL, bm, "ext_rubber", E.RUBBER))
    bm = bmesh.new(); plate(bm, O - NR * 0.009, EX, DR, NR, E.offset(R0, 0.004), 0.006, r=0.001)
    out.append(obj(coll, M, "cab_glass_rear", "(без номера) Glass, Rear", GGL, bm, "ext_glass", E.GLASS))
    return out


def grips(coll, M):
    """Поручни-скобы на левых стойках: передней (фото 2_left, y 4,16…3,67) и задней (вид сбоку 1085…1190 × 297…490 пкс)."""
    bm = bmesh.new()
    for x in (XL - 0.040,):
        pf = lambda y, h: V((x, y, ZA0 + (YT - y) * (PA1[0] - ZA0) / (YT - PA1[1]))) + NF * h
        tube(bm, [pf(4.150, -0.006), pf(4.180, 0.105), pf(3.700, 0.105), pf(3.665, -0.006)], 0.0125, 0.045, 18)
        pr = lambda y, h: V((x, y, ZB0 + (YT - y) * (PRB[0] - ZB0) / (YT - PRB[1]))) + NR * h
        tube(bm, [pr(4.440, -0.006), pr(4.490, 0.105), pr(4.020, 0.105), pr(3.985, -0.006)], 0.0125, 0.045, 18)
        for q, n in ((pf(4.152, 0.0), NF), (pf(3.667, 0.0), NF), (pr(4.442, 0.0), NR), (pr(3.987, 0.0), NR)):
            E.rev(bm, q - n * 0.001, n, [(0.0, 0.0), (0.022, 0.0), (0.022, 0.004), (0.016, 0.009), (0.0, 0.009)], 20)
    return [obj(coll, M, "cab_grip_side", "(без номера) Cab Body Assembly", G1, bm, "ext_rail")]


def under(coll, M):
    """Низ корпуса (рис. 522): рама-порог под облицовкой, лапы на вязкие опоры (передние и задние), планки крепления палубы 4 + 3."""
    import hd785_front_support as FS
    import hd785_deck as DK
    bm = bmesh.new()
    P = E.offset(SIDE, 0.030); zf, zr = P[2][0] if P[2][0] > 4 else max(q[0] for q in P), min(q[0] for q in P)
    y0, y1 = 3.055, 3.135
    for x in (XR + 0.030, XL - 0.090):
        E.plate(bm, (x, 0, 0), EZ, EY, EX, rect(zr + 0.02, y0, zf - 0.02, y1), 0.060, r=0.004)
    for z in (zf - 0.080, zr + 0.02):
        E.plate(bm, (XR + 0.085, 0, z), EX, EY, EZ, rect(0, y0, XL - XR - 0.170, y1), 0.060, r=0.004)
    out = [obj(coll, M, "cab_floor_frame", "(без номера) Cab Body Assembly", G1, bm, "ext_black", 7850.0 * 0.25)]
    # передние лапы (22.12.2026, раньше не было: зазор 158 мм до опор, опущенных с рамой v3): рис. 522, 172 пкс/м по передней кромке — ширина 0,256, глубина 0,19, низ на 0,136 ниже пола
    # (y 2,919; верх кронштейна опоры 561-54-8H141 — 2,922), середина отверстия Ø103 — 0,078 от переднего края. Малые отверстия — по кронштейну ±80 × ±55 (рис. ±76 × ±40).
    # Перед щёк на рис. уходит назад на 12 мм, здесь 40 — под ступень 561-89-86940 (z 4,463): перед пола по рис. на 25…40 мм впереди модели, см. таблицу. Толщина 12 — ОЦЕНКА (рис. ≈ 10)
    ys, tl = FS.Y_PLT + 0.040 + 0.025 + 0.0002, 0.012; bm = bmesh.new()
    for mx, mz in (FS.POST_MOUNT, FS.PAD[:2]):
        xa, xb, z1 = mx - 0.128, mx + 0.128, mz + 0.0775; z0 = z1 - 0.191
        E.plate(bm, (0, ys, 0), EX, EZ, EY, rect(xa, z0, xb, z1), tl, [E.circ(mx, mz, 0.0515, 40)] + [E.circ(mx + p, mz + q, 0.011, 16) for p in (-0.080, 0.080) for q in (-0.055, 0.055)], r=0.001)
        ck = [(z0, ys + tl - 0.001), (z1, ys + tl - 0.001), (z1 - 0.040, 3.012), (4.442, 3.1295), (4.3860, 3.1295), (4.3860, 3.0560), (4.3260, 3.0560), (z0, 2.990)]
        for x in (xa, xb - tl):
            E.plate(bm, (x, 0, 0), EZ, EY, EX, ck, tl, r=0.001)
    out.append(obj(coll, M, "cab_front_legs", "(без номера) Cab Body Assembly", G1, bm, "ext_black"))
    return out


def build(coll, M):
    E.mats(M); out = [body(coll, M)]
    out += roof_details(coll, M) + windshield(coll, M) + wiper(coll, M) + nose(coll, M) + rear_windows(coll, M) + grips(coll, M) + under(coll, M)
    for s in (1, -1):
        out += door(coll, M, s)
    return out
