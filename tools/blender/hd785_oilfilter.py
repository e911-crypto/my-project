"""Фильтр масла SAA12V140E-3 (HD785-7): головка с 4 патронами A3110-003001A (рис. 67), трубы и соединители A3110-003002 (рис. 68),
плита 6219-11-8620 с планками на правом впускном коллекторе A1310-002002 поз. 12–15, 19, 20, 24–26 (рис. 3).

Источники и таблица размеров: docs/measure/oil_cooler_filter_A3310_A3110.md (раздел «Фильтр масла, версия 23.12.2026»).
Оси двигателя, мм: x вдоль коленвала (перёд = −x), y вверх, z вбок (правый борт — −z); w — расстояние наружу.

Место узла (23.12.2026): вид справа мануала (PDF стр. 328) — патроны x −527 / −387 / −247 / −108, болты 21 y 738, 22 y 694; тем же местам
отвечают резьбы плиты 12 на рис. 3 (шаг 70 / 140 / 140 / 139 мм, ряды через 43 мм). Было: на 122 мм впереди и 168 мм ниже — под прежнюю раму.
Детали на стенке блока заданы в осях рисунка при плоскости |z| 232 и сдвигаются вдоль взгляда изометрии на Q = Z_RH − 232 по x, y и |z|.
Соединитель 8: порты труб (321,5; 257) и (248,5; 257) — вид справа; масштаб рис. 68 k 0,57 (шаг портов 73, проушины рейки 338); привалка труб |z| 422 ± 8 —
по длине труб; рейка R.H. крепится к двум его приливам (рис. 68, hd785_fuel_rails.eye_seats). Впереди x 165 литьё лежит внутри рейки, |z| ≤ 405.
"""
import math
import os
import sys

import bmesh
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG_H, FIG_P, FIG_M = "A3110-003001A", "A3110-003002", "A1310-002002"
# ---------------- плита 12 (рис. 3): масштаб 0,371 пкс/мм по пяти резьбам головки, невязка с видом справа ≤ 1 мм ----------------
HB_Z = -585.0                                     # опорная плоскость головки: порты труб на виде сзади |z| 630 / 677 и рис. 67 (w 45 / 92)
T_BL, PL_T = 19.0, 12.0                           # планки 13 / 14 и плита 12 (рис. 3: 19 и 12 мм)
PL_Z = (HB_Z + T_BL + PL_T, HB_Z + T_BL)          # плита 12: внутренняя |z| 554 и наружная 566
PL_OUT = [(-546, 493), (-546, 763), (-474, 878), (-178, 876), (-16, 757), (-16, 682), (-60, 680), (-98, 662), (-122, 640), (-140, 612), (-160, 575), (-206, 494)]
PL_HOLE = ((-371.0, 592.0), 47.5)
B19 = [(x, y) for x in (-449.0, -362.0, -184.0) for y in (863.0, 785.0)]                                                   # ×6 — в патрубок 6219-11-6410
B20 = [(-449.0, 601.0), (-287.0, 601.0), (-216.0, 603.0), (-527.0, 508.0), (-449.0, 507.0), (-362.0, 509.0), (-287.0, 507.0), (-216.0, 509.0)]  # ×8 — в коллектор
B20_BR = (-287.0, 601.0)                          # этот болт 20 — в кронштейн 6219-11-8610
PL_TAP = [(-309.0, 844.0), (-309.0, 785.0), (-160.0, 788.0), (-424.0, 786.0)]                                             # резьбы кронштейна 21 (два) и чужих групп
P24 = (-524.0, 703.0)                                                                                                     # болт 25 кронштейна 24 — изнутри
PAD_Z = {508.0: 536.0, 601.0: 505.0}              # приливы коллектора под болты 20: |z| дна прилива по рядам (стенка |z| 544 / 513)
# ---------------- головка 1 (рис. 67, k 0,555) ----------------
ST_X = [-527.0, -387.0, -247.0, -108.0]
ST_W = 79.0                                       # ось патронов: |z| 664
Y_TOP, PAD_B = 755.0, 632.5                       # верх стенки и привалочная плоскость переходников 10
AD_FL, AD_RF = (PAD_B - 15.0, PAD_B), 64.0        # переходник 10 Ø128 (рис. 67; было Ø148 — соседние перекрывались на 8 мм при шаге 140)
CT_R, CT_H, CT_SEAM_R = 59.2, 330.0, 59.45        # патрон 600-211-1341: низ y 285 (вид справа 283…285)
CT_TOP = AD_FL[0] - 2.5
CT_GASKET = (51.0, 57.4, AD_FL[0] - 6.5, AD_FL[0])
NIP = (41.0, 47.4, 11.5)
B13_Y = AD_FL[0] - 11.5                           # седло болтов 13 — торец хвостовика: 50 = 26,5 + 23,5 в головке (ОЦЕНКА)
INLET_R, B13_R = 30.5, 30.5                       # окна подвода ×4 и болты 13 ×4 на одном радиусе внутри хвостовика M95 — ОЦЕНКА
LABEL_PHI = (-25.0, 78.0, 180.0, -118.0)
LABEL_Y = (CT_TOP - 216.5, CT_TOP - 96.5)
BV_Y, BV_W = 703.0, 125.0                         # бобышки перепускных клапанов: ось и торец
B21 = [(x, 738.0) for x in (-527.0, -457.0, -317.0, -178.0, -38.0)]
B22 = [(x, 694.0) for x in (-457.0, -317.0, -178.0, -38.0)]
L21, L22 = 80.0, 120.0                            # 01435-01080 = 80, 01436-01020 = 120 (рис. 67: торец 22 на 48 мм дальше 21)
G_BL = T_BL + PL_T                                # 23.12.2026: болт = прилив головки + планка 19 + плита 12 на всю толщину (резьба 12 мм, было 5); высота приливов 49 / 89 — ОЦЕНКА из длины болта
G_IN, G_OUT = (29.0, 715.0, 11.5), (62.0, 664.0, 12.0)   # галереи (w, y, r): по кольцам 7 на рис. 67 (центры через 33 и 48 мм)
X_FR = -600.0                                     # передний торец (вид справа)
CV_B = [(12.0, 743.0), (10.0, 678.0), (89.0, 640.0), (72.0, 702.0)]                                                       # болты 8 крышки 6 (w, y)
CV_C = [(12.0, 743.0, 12.0), (10.0, 678.0, 10.0), (89.0, 640.0, 11.0), (72.0, 702.0, 11.0), (62.0, 664.0, 30.0), (29.0, 715.0, 30.0)]
T_CV, CV_BOSS = 18.0, 8.0
P14_R = 6.0                                       # пробка 14 6215-81-9520
P18_R = 6.0                                       # канал пробки 18 6215-81-9510 M14 × 1,5
# порты труб 15 / 16: x 66 / 19, |z| 630 / 677 (виды справа и сзади); фланец y 598…634
TB_PORT = [(66.0, 45.0), (19.0, 92.0)]
Y_FL, T_HFL = 598.0, 36.0
B24P = [(108.0, 28.5), (-23.0, 108.5)]            # болты 24 кронштейнов 23 через плиту 20 (рис. 68), (x, w)
B22P = (60.0, 93.0)                               # болт 22 плиты 20: рис. 68 (58; 92) ± 3
TB_R, TB_T, SL_R = 21.35, 2.8, 25.0               # труба Ø42,7 (виды справа и сзади 42…43 мм), гильза верхнего конца Ø50 (рис. 68)
# ---------------- детали на стенке R.H. — оси рисунка 68 / 67 при плоскости |z| 232 ----------------
Q = HB.Z_RH * 1e3 - 232.0                         # сдвиг вдоль взгляда изометрии
W0 = 232.0
C1_B7 = [(85.0, -120.0), (5.0, -120.0), (-77.0, -120.0), (79.0, -74.0), (15.0, -74.0), (-69.0, -73.0)]
W_FL1 = 288.0                                     # наружная грань нижнего фланца: M10 × 80 = 56 + прокладка 1 + крышка 8 + 15 в блоке
C1_WIN = [(45.0, -97.0), (-37.0, -98.0)]          # окна под крышкой 5
C1_PORT = [((52.0, 81.0), 16.0), ((-37.0, -98.0), 16.0)]    # окна блока с кольцами 3; третье — W1. Второе — под окном крышки 5 (ОЦЕНКА): окно (−60; −20) рис. 18 — масло передней крышки охладителя
W1 = (6.0, 150.0)                                 # верхнее окно блока: рис. 18 (36; 180) вдоль взгляда до обработанной плоскости |z| 232
C1_S = (66.0, -107.0)                             # малое окно с кольцом 2
PB, PA = (6.0, 150.0), (26.0, 104.0)              # порты b и a: b — прямо над окном W1 (рис. 68), место a — ОЦЕНКА (между крышками охладителей)
W_AB, T9 = 312.0, 36.0                            # грань портов a / b (ОЦЕНКА); проставка 9 — рис. 68: 36…40 мм
B12 = [(-19.0, 165.0), (47.0, 165.0), (41.0, 133.0), (3.0, 96.0), (22.0, 72.0)]                                            # болты 12 ×5 сквозь соединитель 1 в блок: два у b, три у a
W_L12 = [367.0, 367.0, 359.0, 359.0, 359.0]       # площадки головок: рис. 68 |z| 395 / 379 ± 8; M10 × 150 → в блоке 15 / 23 мм
W_T0 = 402.0                                      # привалка фланцев труб: |z| 422
PC = (90.0, 124.0)                                # порт головки задней крышки охладителя (hd785_oilcooler), |z| 274
BC = [((126.0, 128.0), 35.0, 23.0, "bolt13p", "01435-01035"), ((119.0, 163.0), 95.0, 28.0, "bolt14", "01435-01095"), ((67.0, 146.0), 125.0, 58.0, "bolt4", "01436-01025")]
W_C = W0 + 42.0                                   # площадка головки крышки
C8_IN = [(301.5, 237.0), (228.5, 237.0)]          # порты труб 15 и 16
FLB = (35.5, 21.0)                                # болты 17 фланцев: лист стр. 328 (213; 236), (284; 278), (286; 236), (357; 278)
C8_X, W_F8 = 347.0, 377.0                         # задний торец с пробкой 27 (рис. 68: 367; 225; 382) и лицо корпуса под рейкой
C8_D = [(24.2, 194.6), (84.0, 175.7)]             # приливы с пробками на лице (линии рис. 68)
C8_T = (326.0, 189.0)                             # резьба в нижнем заднем углу плиты портов (рис. 68)
V_B = [(81.0, -149.0), (81.0, -206.0), (-77.0, -148.0), (-77.0, -206.0)]                                                   # болты 35 клапана
V_X, V_Y, V_W = (-90.0, 94.0), (-219.0, -135.5), (232.0, 304.0)
V_P = [((-49.0, -161.0), 14.0), ((27.0, -167.0), 14.0), ((-9.0, -185.0), 10.0), ((67.0, -179.0), 8.0)]                      # окна с кольцами 36 ×3 и 37
V_BORE = [((-165.5), 268.0, 8.0), ((-187.0), 268.0, 9.5)]                                                                 # (y, |z|, r): плунжеры 25 и 27
V_GR = (20.0, 25.0)                                # канавки колец 32 / 33 от торца, вразбежку и мимо болтов 35
V_B31 = [(-158.0, 290.0), (-196.0, 290.0), (-196.0, 246.0)]


def zw(w):
    """w наружу от опорной плоскости головки → машинное z."""
    return HB_Z - w


def up(x, y, w):
    """Точка рисунка 67 / 68 на стенке блока (x, y, |z| при плоскости 232) → машинные мм."""
    return (x + Q, y + Q, -(w + Q))


def _box(P, lo, hi, r=2.0):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return SD.box(P, (lo + hi) / 2, (hi - lo) / 2, r)


def _cyl_y(P, c, r, y0, y1):
    rad = np.hypot(P[:, 0] - c[0], P[:, 2] - c[1])
    return np.maximum(rad - r, np.maximum(y0 - P[:, 1], P[:, 1] - y1))


def _cyl_z(P, c, r, z0, z1):
    rad = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
    lo, hi = min(z0, z1), max(z0, z1)
    return np.maximum(rad - r, np.maximum(lo - P[:, 2], P[:, 2] - hi))


def _cyl_x(P, c, r, x0, x1):
    rad = np.hypot(P[:, 1] - c[0], P[:, 2] - c[1])
    return np.maximum(rad - r, np.maximum(x0 - P[:, 0], P[:, 0] - x1))


def _ring_groove(P, c, R, axis, a0, a1, h=1.3):
    """Кольцевая канавка (тор-прямоугольник) радиуса R ± h между a0…a1 по оси axis ('x', 'y', 'z')."""
    i = "xyz".index(axis); oth = [k for k in range(3) if k != i]
    rad = np.hypot(P[:, oth[0]] - c[0], P[:, oth[1]] - c[1])
    return np.maximum(np.abs(rad - R) - h, np.maximum(min(a0, a1) - P[:, i], P[:, i] - max(a0, a1)))


_YS = np.arange(-0.10, 0.27, 0.002); _ZS = np.array([HB.side_z(float(y)) for y in _YS]) * 1e3


def bank(y):
    """|z| стенки блока на высоте y (машинные мм)."""
    return np.interp(y, _YS * 1e3, _ZS)


def _hull(c):
    return SD.hull_circles([tuple(q) for q in c], 40)


def _ext(P, circles, a, b, r=2.0, plane="xy"):
    """Призма по выпуклой оболочке окружностей; plane: xy → вдоль w = −z, zy → вдоль x (контур в (w, y) от плоскости головки), xz → вдоль y."""
    if plane == "xy":
        return SD.extrude(SD.poly2d(P[:, :2], _hull(circles)), -P[:, 2], a, b, r)
    if plane == "wy":
        return SD.extrude(SD.poly2d(np.stack([HB_Z - P[:, 2], P[:, 1]], 1), _hull(circles)), P[:, 0], a, b, r)
    return SD.extrude(SD.poly2d(np.stack([P[:, 0], HB_Z - P[:, 2]], 1), _hull(circles)), P[:, 1], a, b, r)


def tube_paths():
    """Оси труб 15 / 16 (машинные мм): верх из гнезда головки вниз, наклон вдоль борта, спуск внутрь к соединителю 8, вход во фланец по нормали."""
    e = [up(*C8_IN[0], W_T0), up(*C8_IN[1], W_T0)]
    z15, z16 = zw(TB_PORT[0][1]), zw(TB_PORT[1][1])
    a = [(66.0, Y_FL + 30.0, z15), (66.0, 508.0, z15), (112.0, 490.0, z15), (262.0, 472.0, z15 + 2.0), (e[0][0], 430.0, z15 + 15.0), (e[0][0], e[0][1], -556.0), (e[0][0], e[0][1], e[0][2])]
    b = [(19.0, Y_FL + 30.0, z16), (19.0, 482.0, z16), (62.0, 457.0, z16), (192.0, 435.0, z16 + 5.0), (e[1][0], 400.0, z16 + 17.0), (e[1][0], e[1][1], -600.0), (e[1][0], e[1][1], e[1][2])]
    return [a, b]


def tube_axis(k):
    import hd785_turbo_oil as HTO
    from mathutils import Vector
    return HTO._round([Vector(p) / 1e3 for p in tube_paths()[k]], 0.045, 10)


def _pad(o, bolts, tag):
    """Приливы (литьё, ОЦЕНКА формы) от стенки до плиты 12 под болты 20 и резьба M10 (сверло Ø8,5 × 20)."""
    import bpy
    from mathutils import Vector
    import hd785_frame as HF
    bm = bmesh.new(); bm.from_mesh(o.data); v0 = abs(bm.calc_volume()); add = 0.0
    for k, (bx, by) in enumerate(bolts):
        zi = min(PAD_Z[min(PAD_Z, key=lambda q: abs(q - by))], 527.0); h = -PL_Z[0] - zi; s = (32.0 + 0.1 * k, h, 30.0 + 0.1 * k); c = (bx, zi + h / 2, by)
        q = bmesh.new(); bmesh.ops.create_cube(q, size=1.0)
        for v in q.verts:
            v.co = Vector([(c[i] + v.co[i] * s[i]) / 1e3 for i in range(3)])
        bmesh.ops.bevel(q, geom=[e for e in q.edges if abs((e.verts[0].co - e.verts[1].co).normalized().y) > 0.9], offset=0.008, segments=5, profile=0.5, affect="EDGES")
        q.transform(o.matrix_basis.inverted()); add += abs(q.calc_volume()); SD.bool_bm(bm, q, "UNION"); q.free()
    for d in (3e-7, 1e-6, 3e-6):
        if all(e.is_manifold for e in bm.edges):
            break
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d); bmesh.ops.dissolve_degenerate(bm, dist=d, edges=bm.edges[:])
    n = sum(not e.is_manifold for e in bm.edges); v1 = abs(bm.calc_volume())
    assert n == 0 and v0 < v1 < v0 + add, "%s: незамкнутых рёбер %d, объём %.1f -> %.1f см³" % (tag, n, v0 * 1e6, v1 * 1e6)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    HF._drill(o, [(Vector((bx / 1e3, by / 1e3, PL_Z[0] / 1e3)), (0, 0, 1), 0.00425, 0.020) for bx, by in bolts])
    o["mpad"] = 1


def patch_manifold(o):
    """Приливы правого коллектора 6219-11-4210 под болты 20 плиты 12 (рис. 3): x, y по рисунку, вылет до |z| 554, внутрь до 527 — отверстие до 534 глухое, в полость
    наддува не выходит. Болт у (−287; 601) ввёрнут в кронштейн 6219-11-8610, который стоит на этом месте снаружи коллектора, — см. requests()."""
    _pad(o, [q for q in B20 if q != B20_BR], "приливы коллектора")


def head_f(P):
    """Головка 6219-51-6111 по рис. 67: стенка w 0…42 со скосом сзади, брус галерей, станции с куполами и рёбрами, бобышки клапанов и болтов,
    два вертикальных патрубка труб с общим фланцем внизу сзади."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; w = HB_Z - z; Qxy = P[:, :2]; Qwy = np.stack([w, y], 1)
    wall = [(X_FR, 646.0), (X_FR, Y_TOP), (-25.0, Y_TOP), (100.0, 664.0), (100.0, 640.0), (40.0, 632.0), (-40.0, 640.0)]
    d = SD.extrude(SD.poly2d(Qxy, wall), w, 0.0, 42.0, 4.0)
    prof = [(0.0, 650.0), (0.0, 745.0), (42.0, 745.0), (52.0, 724.0), (72.0, 690.0), (84.0, 676.0), (84.0, 648.0), (74.0, 644.0)]
    d = SD.smin(d, SD.extrude(SD.poly2d(Qwy, prof), x, X_FR + 4.0, 10.0, 6.0), 6.0)
    d = SD.smin(d, _ext(P, [(a, b, r + 0.5) for a, b, r in CV_C], X_FR, X_FR + 24.0, 2.0, "wy"), 8.0)       # передний фланец под крышку 6
    for xs in ST_X:
        zc = zw(ST_W)
        s = SD.cyl(P, (xs, 0, zc), 1, 62.0, PAD_B, PAD_B + 13.0, 2.5)                                       # фланец станции
        r = np.hypot(x - xs, z - zc)
        s = SD.smin(s, np.maximum((r - np.maximum(54.0 - 0.75 * (y - PAD_B - 10.0), 19.0)) * 0.8, np.maximum(PAD_B + 4.0 - y, y - (PAD_B + 66.0))), 8.0)      # купол
        s = SD.smin(s, SD.cyl(P, (xs, BV_Y, 0), 2, 22.5, zw(BV_W), zw(30.0), 2.0), 9.0)                      # бобышка клапана
        for sx in (-17.0, 17.0):                                                                             # два ребра от бобышки к фланцу
            s = SD.smin(s, SD.extrude(SD.poly2d(Qwy, [(96.0, 640.0), (138.0, 640.0), (118.0, 694.0), (96.0, 700.0)]), x, xs + sx - 2.5, xs + sx + 2.5, 1.0), 3.0)
        d = SD.smin(d, s, 7.0)
    for B, L, r in ((B21, L21 - G_BL, 12.0), (B22, L22 - G_BL, 12.0)):
        for bx, by in B:
            d = SD.smin(d, SD.cyl(P, (bx, by, 0), 2, r, zw(L), zw(2.0), 1.5), 5.0)
    for (px, pw), yt in zip(TB_PORT, (690.0, 692.0)):                                                        # патрубки труб
        d = SD.smin(d, SD.cyl(P, (px, 0, zw(pw)), 1, 31.0, Y_FL + 4.0, yt, 5.0), 8.0)
    for a, b in (((-17.0, G_IN[1], zw(G_IN[0])), (66.0, 658.0, zw(45.0))), ((-22.0, G_OUT[1], zw(G_OUT[0])), (19.0, 664.0, zw(92.0)))):   # перемычки галерей к патрубкам
        d = SD.smin(d, SD.capsule(P, a, b, 19.0), 7.0)
    d = SD.smin(d, _ext(P, [(66.0, 45.0, 41.0), (19.0, 92.0, 41.0), (*B24P[0], 14.0), (*B24P[1], 14.0)], Y_FL, Y_FL + T_HFL, 3.0, "xw"), 6.0)
    d = np.maximum(d, np.maximum(-w, Y_FL - y))                                                              # опорная плоскость и низ фланца
    cut = [_cyl_x(P, (G_IN[1], zw(G_IN[0])), G_IN[2], X_FR - 2.0, -15.0), np.maximum(_cyl_x(P, (G_OUT[1], zw(G_OUT[0])), G_OUT[2], X_FR - 2.0, -20.0), np.max([28.0 - np.maximum(np.abs(x - xs), (y - 660.0) + 28.0) for xs in ST_X], 0)),
           SD.capsule(P, (-17.0, G_IN[1], zw(G_IN[0])), (66.0, 654.0, zw(45.0)), G_IN[2]), SD.capsule(P, (-22.0, G_OUT[1], zw(G_OUT[0])), (19.0, 662.0, zw(92.0)), G_OUT[2])]
    for gw, gy, _ in (G_IN, G_OUT):
        cut.append(_ring_groove(P, (gy, zw(gw)), 24.0, "x", X_FR - 1.0, X_FR + 3.2, 1.6))
    for px, pw in TB_PORT:
        cut += [_cyl_y(P, (px, zw(pw)), 31.3, Y_FL - 2.0, Y_FL + 12.0), _cyl_y(P, (px, zw(pw)), SL_R + 0.5, Y_FL - 2.0, Y_FL + 32.0), _cyl_y(P, (px, zw(pw)), 17.0, Y_FL, 664.0)]
    cut.append(_cyl_y(P, (TB_PORT[1][0], zw(TB_PORT[1][1])), P18_R, 660.0, 700.0))                            # канал пробки 18 — сверху патрубка трубы 16
    for bx, bw in B24P + [B22P]:
        cut.append(_cyl_y(P, (bx, zw(bw)), 4.25, Y_FL - 2.0, Y_FL + 24.0))
    for xs in ST_X:
        zc = zw(ST_W)
        cut += [_cyl_y(P, (xs, zc), 20.4, PAD_B - 2.0, PAD_B + 26.0), _cyl_y(P, (xs, zc), 12.0, PAD_B, BV_Y),   # гнездо хвостовика 10 и отвод к клапану и галерее
                _cyl_y(P, (xs, zw(41.0)), 5.5, PAD_B + 0.5, G_IN[1]),                                         # подвод из галереи к кольцевой канавке
                np.maximum(np.abs(np.hypot(x - xs, z - zc) - 33.5) - 7.0, np.maximum(PAD_B - 2.0 - y, y - PAD_B - 6.0)),
                _ring_groove(P, (xs, zc), 55.0, "y", PAD_B - 1.0, PAD_B + 3.2, 1.6),
                _cyl_z(P, (xs, BV_Y), 14.2, zw(BV_W) - 2.0, zw(BV_W) + 22.0), _cyl_z(P, (xs, BV_Y), 11.0, zw(BV_W) + 20.0, zw(52.0)),
                _cyl_z(P, (xs, BV_Y + 3.0), 6.0, zw(54.0), zw(G_IN[0]))]
        for k in range(4):
            a = math.radians(45.0 + 90.0 * k)
            cut.append(_cyl_y(P, (xs + B13_R * math.cos(a), zc + B13_R * math.sin(a)), 3.4, PAD_B - 2.0, B13_Y + 51.0))
    for B, L in ((B21, L21), (B22, L22)):
        for bx, by in B:
            cut += [_cyl_z(P, (bx, by), 5.6, zw(L), 1e3), _cyl_z(P, (bx, by), 11.5, zw(L + 40.0), zw(L - G_BL))]   # отверстие и место под головку
    for bw, by in CV_B:
        cut.append(_cyl_x(P, (by, zw(bw)), 4.25, X_FR - 2.0, X_FR + 18.0))
    for xs in ST_X: cut.append(np.maximum(np.hypot(x - xs, z - zw(ST_W)) - 66.0, y - PAD_B))                  # привалочные плоскости переходников: без наплыва сглаживания
    return np.maximum(np.maximum(d, X_FR - x), -np.min(cut, 0))


def cover6_f(P):
    """Крышка 6219-51-5950 (рис. 67): фланец по контуру торца, два прилива с пробками 16, верхний прилив пробки 14, болты 8."""
    x0, x1 = X_FR - T_CV, X_FR
    d = _ext(P, CV_C, x0, x1, 2.5, "wy")
    for gw, gy, _ in (G_IN, G_OUT):
        d = SD.smin(d, _cyl_x(P, (gy, zw(gw)), 19.0, x0 - CV_BOSS, x1 - 1.0), 3.0)
    d = SD.smin(d, _box(P, (x0 + 1.0, 728.0, zw(48.0)), (x1 - 1.0, 762.0, zw(24.0)), 4.0), 3.0)
    d = np.maximum(d, P[:, 0] - x1)
    cut = [_cyl_x(P, (gy, zw(gw)), 9.5, x0 - CV_BOSS - 2.0, x1 + 2.0) for gw, gy, _ in (G_IN, G_OUT)]
    cut += [_cyl_x(P, (by, zw(bw)), 5.6, x0 - 20.0, x1 + 2.0) for bw, by in CV_B] + [_cyl_x(P, (by, zw(bw)), 11.0, x0 - 20.0, x0) for bw, by in CV_B]
    cut.append(_cyl_y(P, ((x0 + x1) / 2, zw(36.0)), P14_R, G_IN[1], 764.0))
    return np.maximum(d, -np.min(cut, 0))


def _w(P):
    """Машинные точки → оси рисунка 68: (x, y, |z| при плоскости 232)."""
    return np.stack([P[:, 0] - Q, P[:, 1] - Q, -P[:, 2] - Q], 1)


def _pr(U, circles, a, b, r=2.0):
    return SD.extrude(SD.poly2d(U[:, :2], _hull(circles)), U[:, 2], a, b, r)


def _cu(U, c, r, a, b, e=0.0):
    return SD.cyl(U, (*c, 0), 2, r, a, b, e)


def _groove(U, c, r, w):
    """Канавка кольца на привалочной грани |z| = w (наружу): радиус оси r, полуширина 2,2, глубина 2,6."""
    return np.maximum(np.abs(np.hypot(U[:, 0] - c[0], U[:, 1] - c[1]) - r) - 2.2, np.maximum(w - 1.0 - U[:, 2], U[:, 2] - w - 2.6))


def conn1_f(P):
    """Соединитель 6219-51-5110 (рис. 68 поз. 1): нижний фланец под крышкой 5, стойка к окну (52; 81), порт a между крышками
    охладителей и порт b над окном W1; болты 12 проходят насквозь в блок."""
    U = _w(P); t = U[:, 2]
    d = _pr(U, [(*q, 12.0) for q in C1_B7], W0, W_FL1, 3.0)
    d = SD.smin(d, _pr(U, [(60.0, -72.0, 30.0), (56.0, 40.0, 24.0), (52.0, 81.0, 24.0)], W0, 292.0, 5.0), 10.0)
    d = SD.smin(d, _pr(U, [(56.0, 74.0, 22.0), (*PA, 22.0)], 262.0, W_AB, 4.0), 10.0)
    d = SD.smin(d, _pr(U, [(*PA, 22.5)] + [(*q, 11.0) for q in B12[2:]], 290.0, W_AB, 2.0), 6.0)
    d = SD.smin(d, _pr(U, [(*PB, 25.0), (*B12[0], 11.0), (*B12[1], 11.0)], W0, W_AB, 3.0), 8.0)
    d = SD.smin(d, _pr(U, [(*PB, 18.0), (*PA, 18.0)], 240.0, 300.0, 4.0), 8.0)
    for q in B12: d = SD.smin(d, _cu(U, q, 10.0, W0, W_AB, 2.0), 4.0)
    d = np.maximum(d, np.maximum(W0 - t, t - W_AB))
    cut = [_cu(U, C1_PORT[0][0], 14.0, W0 - 2, 285.0), SD.capsule(U, (52.0, 81.0, 285.0), (*PA, 290.0), 12.0), _cu(U, PA, 15.0, 290.0, W_AB + 2),
           SD.capsule(U, (52.0, 81.0, 262.0), (48.0, -66.0, 262.0), 13.0), SD.capsule(U, (48.0, -66.0, 262.0), (*C1_WIN[0], 262.0), 13.0), _cu(U, C1_WIN[0], 17.0, 262.0, W_FL1 + 2),
           _cu(U, PB, 14.0, W0 - 2, W_AB + 2),
           _cu(U, C1_PORT[1][0], 14.0, W0 - 2, 264.0), _cu(U, C1_WIN[1], 17.0, 262.0, W_FL1 + 2),
           _cu(U, C1_S, 6.0, W0 - 2, 256.0), SD.capsule(U, (*C1_S, 256.0), (45.0, -100.0, 262.0), 5.0)]
    cut += [_groove(U, C1_PORT[0][0], 21.0, W0), _groove(U, C1_PORT[1][0], 21.0, W0), _groove(U, C1_S, 9.5, W0), _groove(U, W1, 21.0, W0)]
    cut += [_cu(U, q, 5.6, W0 - 2, W_FL1 + 2) for q in C1_B7] + [_cu(U, q, 5.6, W0 - 2, W_AB + 2) for q in B12]
    cut.append(np.maximum(SD.poly2d(U[:, :2], _hull([(*q, 13.0) for q in C1_B7])), W_FL1 - t))                                 # место прокладки 6, крышки 5 и головок болтов 7
    cut.append(np.maximum(SD.poly2d(U[:, :2], _hull([(119.0, 163.0, 15.5), (67.0, 146.0, 19.8), (126.0, 128.0, 15.5), (96.0, 90.0, 14.5), (*PC, 30.5)])), t - W_C - 1.5))   # головка задней крышки охладителя
    cut.append(np.maximum(SD.poly2d(U[:, :2], [(68.0, 162.0), (52.0, 155.0), (52.0, 125.0), (71.0, 97.0), (82.0, 77.0), (90.0, 5.0), (114.0, -8.0), (150.0, -8.0), (150.0, 162.0)]) - 3.0, t - W0 - 21.0))      # фланец той же крышки
    cut.append(np.maximum(np.minimum(SD.poly2d(U[:, :2], _hull([(BC[2][0][0], BC[2][0][1], 13.0), (*PC, 15.5)])), np.hypot(U[:, 0] - PC[0], U[:, 1] - PC[1]) - 24.5), W_C - t))      # фланец соединителя 8 на ней
    cut.append(np.maximum(SD.poly2d(U[:, :2], _hull([(-20.0, 113.0, 14.5), (-7.0, 103.0, 4.0), (-24.0, 76.0, 15.5), (-21.0, -18.0, 15.5)])), t - 306.0))                                     # задние ушки передней крышки с болтами 9
    return np.maximum(d, -np.min(cut, 0))


def spacer9_f(P):
    U = _w(P)
    d = _pr(U, [(*PA, 22.5)] + [(*q, 11.0) for q in B12[2:]], W_AB, W_AB + T9, 1.5)
    return np.maximum(d, -np.min([_cu(U, PA, 15.0, W_AB - 2, W_AB + T9 + 2)] + [_cu(U, q, 5.6, W_AB - 2, W_AB + T9 + 2) for q in B12[2:]], 0))


def eyes():
    """Привалочные точки проушин правой рейки 6219-71-1220 в осях рисунка: (x, y), |z|."""
    import hd785_fuel_rails as HFR
    return [((float(p[0]) - Q, float(p[1]) - Q), -float(p[2]) - Q) for p, _ in HFR.eye_seats(-1)]


def conn8_f(P):
    """Соединитель 6219-51-5100 (рис. 68 поз. 8): балка вдоль x с двумя каналами, плита портов труб 15 / 16, короб с верхней пробкой, ножки к портам b и a
    (через проставку 9) и к головке задней крышки охладителя, передний рычаг и задний прилив под болты рейки."""
    U = _w(P); t = U[:, 2]; W_A = W_AB + T9; (ef, wf), (er, wr) = eyes()
    d = SD.box(U, ((40.0 + C8_X) / 2, 221.0, 358.5), ((C8_X - 40.0) / 2, 35.0, 18.5), 13.0)                                    # балка каналов
    d = SD.smin(d, SD.box(U, ((205.0 + C8_X) / 2, 224.0, 368.0), ((C8_X - 205.0) / 2, 38.0, 30.0), 10.0), 6.0)                  # задний короб
    d = SD.smin(d, _pr(U, [(q[0], q[1] + 3.0, 34.0) for q in C8_IN] + [(q[0] + s * FLB[0], q[1] + s * FLB[1], 12.0) for q in C8_IN for s in (-1, 1)], 380.0, W_T0, 2.0), 5.0)                                    # плита портов труб
    d = SD.smin(d, _pr(U, [(*C8_T, 11.0), (C8_T[0], 216.0, 14.0)], 380.0, W_T0, 2.0), 5.0)                                      # нижний задний угол с резьбой: чья — на рис. 68 не показано
    d = SD.smin(d, SD.box(U, (58.0, 224.0, 356.5), (25.0, 32.0, 20.5), 6.0), 4.0)                                               # передний короб с верхней пробкой
    d = SD.smin(d, _pr(U, [(*PB, 22.0), (54.0, 230.0, 24.0)], 334.0, W_F8, 5.0), 8.0)                                           # ножка b
    d = SD.smin(d, _pr(U, [(*B12[0], 12.0), (*PB, 25.0), (*B12[1], 12.0)], W_AB, W_L12[0], 3.0), 5.0)
    d = SD.smin(d, _pr(U, [(93.0, 205.0, 22.0), (*PC, 22.0)], 330.0, W_F8, 5.0), 8.0)                                           # ножка к крышке охладителя
    d = SD.smin(d, _cu(U, PC, 23.0, W_C, 362.0, 2.0), 8.0)
    d = SD.smin(d, np.minimum(_pr(U, [(*PC, 19.0), (60.0, 102.0, 18.0)], W_A, W_F8, 4.0), _pr(U, [(60.0, 102.0, 18.0), (*PA, 19.0)], W_A, W_F8, 4.0)), 6.0)      # перемычка к порту a
    d = SD.smin(d, _pr(U, [(*PA, 22.5)] + [(*q, 11.5) for q in B12[2:]], W_A, W_L12[2], 2.0), 4.0)
    for (q, L, h, _, _) in BC: d = SD.smin(d, _pr(U, [(*q, 11.5), (*PC, 14.0)], W_C, W_C + min(h, 28.0), 2.0), 4.0)
    d = np.minimum(d, _cu(U, BC[2][0], 11.0, W_C, W_C + BC[2][2], 1.0))
    for q in C8_D: d = SD.smin(d, _cu(U, q, 21.0, 352.0, W_F8 + 7.0, 2.0), 4.0)                                                 # круглые приливы с пробками
    arm = SD.smin(_pr(U, [(*ef, 13.0), (-8.0, 172.0, 26.0)], 357.0, 366.0, 1.5), _cu(U, ef, 15.0, wf - 36.0, wf, 1.5), 6.0)       # передний рычаг: стенка, прилив, рёбра по кромкам
    for a, b in (((ef[0] - 2.0, ef[1] + 10.0), (-12.0, 194.0)), ((ef[0] + 3.0, ef[1] - 10.0), (-6.0, 150.0))): arm = SD.smin(arm, SD.capsule(U, (*a, 364.0), (*b, 362.0), 6.5), 4.0)
    d = SD.smin(d, np.maximum(arm, t - wf), 8.0)
    d = SD.smin(d, SD.smin(_cu(U, er, 15.0, wr - 52.0, wr, 1.5), _pr(U, [(*er, 9.0), (er[0], 200.0, 14.0)], 342.0, 372.0, 3.0), 8.0), 8.0)                     # задний прилив с косынкой
    d = np.maximum(d, W_C - t)
    sp = np.maximum(SD.poly2d(U[:, :2], _hull([(*PA, 23.5)] + [(*q, 12.0) for q in B12[2:]])), t - W_A)                          # место проставки 9 и соединителя 1
    cut = [sp, np.maximum(np.minimum(np.hypot(U[:, 0] - 56.0, U[:, 1] - 74.0) - 24.0, 1e3), t - W_AB - 1.5),
           _cu(U, C8_IN[1], 16.0, 358.0, W_T0 + 2), SD.capsule(U, (*C8_IN[1], 358.0), (54.0, 232.0, 358.0), 13.0), SD.capsule(U, (54.0, 232.0, 358.0), (*PB, 352.0), 13.0), _cu(U, PB, 15.0, W_AB - 2, 352.0),
           _cu(U, C8_IN[0], 16.0, 358.0, W_T0 + 2), SD.capsule(U, (*C8_IN[0], 358.0), (C8_IN[0][0], 205.0, 358.0), 11.0), SD.capsule(U, (C8_X + 5, 205.0, 358.0), (93.0, 205.0, 358.0), 11.0),
           SD.capsule(U, (93.0, 205.0, 358.0), (93.0, 140.0, 358.0), 10.5), SD.capsule(U, (93.0, 140.0, 358.0), (*PC, 356.0), 10.5), _cu(U, PC, 15.0, W_C - 2, 358.0),
           SD.capsule(U, (*PC, 362.0), (60.0, 102.0, 362.0), 10.0), SD.capsule(U, (60.0, 102.0, 362.0), (30.0, 104.0, 362.0), 10.0), _cu(U, (30.0, 104.0), 10.0, W_A - 2, 362.0), _cu(U, PA, 15.0, W_A - 2, 353.0)]
    cut += [_groove(U, PB, 21.0, W_AB), _groove(U, PC, 18.6, W_C)]
    for q, w in zip(B12, W_L12): cut += [_cu(U, q, 5.6, W_AB - 2, w + 2), _cu(U, q, 11.0, w, 500.0)]
    for (q, L, h, _, _) in BC: cut += [_cu(U, q, 5.6, W_C - 2, W_C + h + 2), _cu(U, q, 11.0, W_C + h, 500.0)]
    cut += [_cu(U, (q[0] + s * FLB[0], q[1] + s * FLB[1]), 4.25, W_T0 - 21.0, W_T0 + 2) for q in C8_IN for s in (-1, 1)]
    cut += [_cu(U, q, 4.6, 360.0, W_F8 + 9.0) for q in C8_D] + [_cu(U, C8_T, 4.25, W_T0 - 18.0, W_T0 + 2)]
    cut += [_cyl_y(P, (54.0 + Q, -(357.0 + Q)), 4.6, 232.0 + Q, 260.0 + Q), _cyl_y(P, (180.0 + Q, -(358.0 + Q)), 4.6, 180.0 + Q, 205.0 + Q)]
    cut += [_cu(U, ef, 5.1, wf - 32.0, wf + 2), _cu(U, er, 5.1, wr - 34.0, wr + 2)]                                              # резьба M12 болтов рейки 6217-71-5251
    return np.maximum(d, -np.min(cut, 0))


def valve_f(P):
    """Корпус 6215-51-5511 клапана 6215-51-5601 (рис. 67 поз. 23): расточки плунжеров 25 / 27 открыты вперёд, окна в блок, болты 35."""
    U = _w(P)
    d = SD.box(U, ((V_X[0] + V_X[1]) / 2, (V_Y[0] + V_Y[1]) / 2, (V_W[0] + V_W[1]) / 2), ((V_X[1] - V_X[0]) / 2, (V_Y[1] - V_Y[0]) / 2, (V_W[1] - V_W[0]) / 2), 4.0)
    cut = []
    for q in V_B: cut += [_cu(U, q, 5.6, V_W[0] - 2, V_W[1] + 2)]
    for (yy, ww, r), gx in zip(V_BORE, V_GR): cut += [SD.cyl(U, (0, yy, ww), 0, r, V_X[0] - 2, 78.0), np.maximum(np.abs(np.hypot(U[:, 1] - yy, U[:, 2] - ww) - r - 0.7) - 1.0, np.abs(U[:, 0] - V_X[0] - gx) - 1.6)]
    for c, r in V_P: cut += [_cu(U, c, r - 2.0 if r > 9 else r, V_W[0] - 2, 262.0), _groove(U, c, r + 4.2 if r > 9 else 9.6, V_W[0])]
    cut += [SD.cyl(U, (0, a, b), 0, 3.4, V_X[0] - 2, V_X[0] + 12.0) for a, b in V_B31]
    return np.maximum(d, -np.min(cut, 0))


def block_holes():
    """Отверстия блока (машинные м): (точка на стенке, ось внутрь, r, глубина): резьба болтов 7, 12 и 35, окна соединителя 1 и клапана 6215-51-5601."""
    from mathutils import Vector
    V = lambda p: Vector([c / 1e3 for c in p]); inw = Vector((0, 0, 1))
    out = [(V(up(*q, W0)), inw, 0.00425, 0.020) for q in C1_B7] + [(V(up(*q, W0)), inw, 0.00425, 0.022) for q in V_B]
    out += [(V(up(*q, W0)), inw, 0.00425, (150.0 - (w - W0) + 4.0) / 1e3) for q, w in zip(B12, W_L12)]
    out += [(V(up(*c, W0)), inw, r / 1e3, 0.014) for c, r in C1_PORT] + [(V(up(*C1_S, W0)), inw, 0.006, 0.012)]
    out += [(V(up(*c, W0)), inw, r / 1e3, 0.014) for c, r in V_P]
    return out + [(V(up(*W1, W0)), inw, 0.014, 0.040)]


def block_pads():
    """Площадки стенки R.H. под соединитель 1 и клапан 23: [(контур [(x, y)] м, |z| плоскости)] — прилив до плоскости и срез всего, что выше неё."""
    top = _hull([(*PB, 27.0), (*B12[0], 13.0), (*B12[1], 13.0), (56.0, 74.0, 24.0), (*B12[3], 11.0)])
    low = _hull([(*q, 13.0) for q in C1_B7] + [(52.0, 78.0, 25.0)] + [(*q, 12.0) for q in V_B])
    return [([((x + Q) / 1e3, (y + Q) / 1e3) for x, y in c], HB.Z_RH) for c in (top, low)]


def requests():
    """Заявка hd785_eng_req.apply: прилив до |z| 554 и сквозная резьба M10 под болт 20 в кронштейне 6219-11-8610 (ось НАРУЖУ: точка заявки должна лежать в габарите детали).
    Резьба остальных болтов 20 — patch_manifold. Болты 19 без заявок: у патрубка 6219-11-6410 под ними нет площадки (hd785_intake)."""
    import hd785_eng_lib as EL
    EL.REQ.append(dict(fig=FIG_M, host="6219-11-8610", p=[B20_BR[0], B20_BR[1], -536.0], a=[0.0, 0.0, -1.0], r=4.25, depth=18.5, note="резьба M10 под болт 20 плиты 12", boss=[13.0, 18.0]))


def label_png(path):
    """Печать патрона 600-211-1341 по фото komatsu.com (600-211-1341_PB-JPG-01…08): белым по чёрному — метка, KOMATSU, значок
    масленки с каплей, OIL FILTER, номер; по бокам (±75°) — значок установки патрона. Развёртка 360° × полоса LABEL_Y, 11 пкс/мм."""
    from PIL import Image, ImageDraw, ImageFont
    W, Hh = 4096, 1320
    k = W / (2 * math.pi * CT_R)                                                 # пкс/мм по окружности
    im = Image.new("RGBA", (W, Hh), (255, 255, 255, 0)); dr = ImageDraw.Draw(im)
    fdir = "/usr/share/fonts/opentype/inter/"
    font = lambda name, h: ImageFont.truetype(fdir + name, int(h * k / 0.72))
    row = lambda y: (350.0 - y) * Hh / 120.0                                     # высоты строк — в полосе 230…350 мм фото патрона, от места фильтра на двигателе не зависят
    cx = W / 2
    def text(s, y, h, f, sp=0.0):
        ft = font(f, h); w = sum(dr.textlength(ch, font=ft) for ch in s) + sp * k * (len(s) - 1)
        x = cx - w / 2
        for ch in s:
            dr.text((x, row(y)), ch, font=ft, fill=(255, 255, 255, 255), anchor="lm"); x += dr.textlength(ch, font=ft) + sp * k
    dr.rectangle((cx - 0.8 * k, row(339.5), cx + 0.8 * k, row(335.5)), fill=(255, 255, 255, 255))          # метка
    text("KOMATSU", 318.0, 7.2, "InterDisplay-Bold.otf", 0.4)
    c = (cx, row(293.0)); r = 4.2 * k                                                                            # значок: масленка с каплей
    dr.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=(255, 255, 255, 255), width=int(0.7 * k))
    dr.polygon([(c[0], c[1] - 2.4 * k), (c[0] - 1.6 * k, c[1] + 0.8 * k), (c[0] + 1.6 * k, c[1] + 0.8 * k)], fill=(255, 255, 255, 255))
    dr.ellipse((c[0] - 1.6 * k, c[1] - 0.4 * k, c[0] + 1.6 * k, c[1] + 2.4 * k), fill=(255, 255, 255, 255))
    dr.line((c[0] - 4.5 * k, c[1] + 6.0 * k, c[0] + 4.5 * k, c[1] + 6.0 * k), fill=(255, 255, 255, 255), width=int(0.6 * k))
    text("OIL  FILTER", 270.0, 4.4, "Inter-SemiBold.otf", 0.5)
    text("600-211-1341", 257.5, 4.2, "Inter-Bold.otf", 0.2)
    for sg in (-1, 1):                                                                                           # значки установки ±75°
        ux = cx + sg * (75.0 / 360.0) * W
        dr.rounded_rectangle((ux - 3.5 * k, row(300.0), ux + 3.5 * k, row(288.0)), radius=int(1.2 * k), outline=(255, 255, 255, 255), width=int(0.5 * k))
        dr.arc((ux - 4.0 * k, row(308.0) - 2.0 * k, ux + 4.0 * k, row(308.0) + 2.0 * k), 200, 340, fill=(255, 255, 255, 255), width=int(0.5 * k))
        dr.ellipse((ux - 0.8 * k, row(316.5) - 0.8 * k, ux + 0.8 * k, row(316.5) + 0.8 * k), fill=(255, 255, 255, 255))
        ft = font("Inter-SemiBold.otf", 2.0)
        dr.text((ux, row(283.0)), "3/4~1", font=ft, fill=(255, 255, 255, 255), anchor="mm")
    im.save(path)
    return path


def _label(coll, M, xs, zc, B, rev, ob, phi0=0.0):
    """Слой печати 0,04 мм на патроне: кольцо R CT_R … CT_R + 0,04 в полосе LABEL_Y, развёртка (u — угол от наружной стороны −z,
    v — высота), материал — белая краска с прозрачностью по картинке label_png (картинка упаковывается в .blend)."""
    import bpy
    import bmesh
    import tempfile
    bm = bmesh.new()
    rev(bm, (xs, LABEL_Y[0], zc), (0, 1, 0), [(CT_R + 0.01, 0.0), (CT_R + 0.05, 0.0), (CT_R + 0.05, LABEL_Y[1] - LABEL_Y[0]), (CT_R + 0.01, LABEL_Y[1] - LABEL_Y[0])], 192, True)
    o = ob("cartridge20_label", "600-211-1341", bm, "steel", 1200.0)
    me = o.data
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        us = []
        for li in poly.loop_indices:
            co = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            mx, my, mz = co.x * 1e3, co.z * 1e3, -co.y * 1e3                          # Blender → машинные мм
            phi = (math.atan2(mx - xs, -(mz - zc)) - phi0 + math.pi) % (2 * math.pi) - math.pi     # от середины надписи
            us.append((li, 0.5 - phi / (2 * math.pi), (my - LABEL_Y[0]) / (LABEL_Y[1] - LABEL_Y[0])))   # снаружи текст слева направо
        if max(u for _, u, _ in us) - min(u for _, u, _ in us) > 0.5:
            us = [(li, u + 1.0 if u < 0.5 else u, v) for li, u, v in us]
        for li, u, v in us:
            uv.data[li].uv = (u, min(max(v, 0.0), 1.0))
    mat = bpy.data.materials.get("label_600-211-1341")
    if mat is None:
        img = bpy.data.images.load(label_png(os.path.join(tempfile.gettempdir(), "label_600-211-1341.png"))); img.pack()
        mat = bpy.data.materials.new("label_600-211-1341"); mat.use_nodes = True; nt = mat.node_tree
        bs = nt.nodes["Principled BSDF"]; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
        bs.inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1.0); bs.inputs["Roughness"].default_value = 0.25
        nt.links.new(tx.outputs["Alpha"], bs.inputs["Alpha"])
        try:
            mat.blend_method = "HASHED"
        except (AttributeError, TypeError):
            pass
    me.materials.clear(); me.materials.append(mat)
    return o


def build(coll, M):
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_wheel as HW
    import hd785_frame as HF
    import hd785_fuelpump_in as HPI
    import hd785_turbo_oil as HTO
    B = lambda x, y, z: HF._bl(Vector((x / 1e3, y / 1e3, z / 1e3)))
    D = lambda x, y, z: HF._bl(Vector((x, y, z))).normalized()
    E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T                # столбцы: машинные x, y, z → Blender
    V3 = lambda x, y, z: Vector((x / 1e3, y / 1e3, z / 1e3))

    def ob(tag, pn, bm, mat="steel", rho=7850.0):
        return HPI._obj(coll, M, "of_" + tag, pn, bm, mat, rho)

    def sdf(lo, hi, step, fn):
        G = SD.Grid((0.0, 0.0, 0.0), E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
        return G.mesh_fn(fn, 1e3)

    def sdw(lo, hi, step, fn):                                               # то же, границы в осях рисунка 68
        a, b = up(*lo), up(*hi); return sdf((a[0], a[1], b[2]), (b[0], b[1], a[2]), step, fn)

    def rev(bm, c, a, prof, seg=40, closed=False):
        HPI._rev(bm, B(*c), D(*a), prof, seg, closed)

    def bolt(tag, pn, p, a, d, L):
        bm = bmesh.new(); FST.bolt(bm, V3(*p), Vector(a), d / 1e3, L / 1e3, conv=HF._bl); ob(tag, pn, bm, "zinc")

    def washer(tag, pn, p, a, ri, ro, t, mat="zinc"):
        bm = bmesh.new(); FST.ring_washer(bm, V3(*p), Vector(a), ri / 1e3, ro / 1e3, t / 1e3, conv=HF._bl); ob(tag, pn, bm, mat)

    def plug(tag, pn, p, a, d, lt, lh, collar=None):
        """Пробка: опорная грань p, ось наружу a, резьба d × lt внутрь, буртик (Ø, t), головка lh."""
        a = Vector(a); bm = bmesh.new(); FST.hex_plug(bm, V3(*p) - a * (lt / 1e3), a, d / 1.5 / 1e3, lt / 0.6 / 1e3, conv=HF._bl) if collar is None else None
        if collar:
            FST.stud(bm, V3(*p) - a * (lt / 1e3), a, d / 1e3, (lt + 0.4) / 1e3, conv=HF._bl)
            rev(bm, p, a, [(0, 0), (collar[0] / 2, 0), (collar[0] / 2, collar[1]), (0, collar[1])], 40)
            FST.hex_body(bm, V3(*p) + a * ((collar[1] - 0.2) / 1e3), a, 0.0113, lh / 1e3, chamfer_top=True, chamfer_bot=False, conv=HF._bl)
        ob(tag, pn, bm, "zinc")

    def oring(tag, pn, c, a, Rr, r):
        bm = bmesh.new(); HPI._torus(bm, B(*c), D(*a), Rr, r, 48, 10); ob(tag, pn, bm, "rubber", 1200.0)

    OUTW = (0, 0, -1); RHO_CI, RHO_RB, RHO_PP = 7200.0, 1200.0, 900.0; zc = zw(ST_W); xy = lambda t, a, b: B(a, b, t)
    # ---------------- плита 12, планки 13 / 14, кронштейн 24 (рис. 3) ----------------
    HW._fig(FIG_M)
    pins = [(-485.0, 726.0)] + [(x, 716.0) for x in (-317.0, -178.0, -38.0)]
    holes = [PL_HOLE] + [(q, 5.6) for q in B19 + B20] + [(q, 4.25) for q in B21 + B22] + [(q, 4.25) for q in PL_TAP + [P24]] + [(q, 2.45) for q in pins]
    bm = bmesh.new(); HPI._plate(bm, xy, PL_Z[0], PL_Z[1], PL_OUT, holes); ob("plate12", "6219-11-8620", bm)
    tri = _hull([(-527.0, 738.0, 15.0), (-457.0, 738.0, 15.0), (-457.0, 694.0, 15.0)])
    for k, (px, py) in enumerate(pins):
        th = [B21[0], B21[1], B22[0]] if k == 0 else [B21[k + 1], B22[k]]
        cont = tri if k == 0 else [(px - 18.0, 676.0), (px + 18.0, 676.0), (px + 18.0, 753.0), (px - 18.0, 753.0)]
        bm = bmesh.new(); HPI._plate(bm, xy, PL_Z[1], HB_Z, cont, [(q, 4.25) for q in th] + [((px, py), 2.45)])
        ob("plate13" if k == 0 else "plate14", "6219-11-8630" if k == 0 else "6219-11-8640", bm)
        bm = bmesh.new(); rev(bm, (px, py, PL_Z[0]), OUTW, [(1.4, 0), (2.4, 0), (2.4, 24.0), (1.4, 24.0)], 20, True); ob("pin15", "04025-00524", bm)
    for q in B19: bolt("bolt19", "01435-01025", (*q, PL_Z[1]), OUTW, 10.0, 25.0)
    for q in B20: bolt("bolt20", "01435-01030", (*q, PL_Z[1]), OUTW, 10.0, 30.0)
    bm = bmesh.new()                                                          # кронштейн 24: уголок на внутренней стороне плиты (форма — ОЦЕНКА по рис. 3)
    HPI._plate(bm, xy, PL_Z[0], PL_Z[0] + 3.0, [(P24[0] - 12, 690.0), (P24[0] + 12, 690.0), (P24[0] + 12, 718.0), (P24[0] - 12, 718.0)], [(P24, 5.6)])
    HPI._plate(bm, lambda t, a, b: B(a, t, b), 690.0, 693.0, [(P24[0] - 12, PL_Z[0] + 2.9), (P24[0] + 12, PL_Z[0] + 2.9), (P24[0] + 12, PL_Z[0] + 24.0), (P24[0] - 12, PL_Z[0] + 24.0)], [((P24[0], PL_Z[0] + 14.0), 4.5)])
    ob("bracket24", "6215-51-5870", bm)
    washer("washer26", "01643-31032", (*P24, PL_Z[0] + 3.0), (0, 0, 1), 5.5, 10.0, 2.5); bolt("bolt25", "01010-81025", (*P24, PL_Z[0] + 5.5), (0, 0, 1), 10.0, 25.0)
    # ---------------- головка 1, крышка 6, перепускные клапаны, пробки (рис. 67) ----------------
    HW._fig(FIG_H)
    ob("head1", "6219-51-6111", sdf((X_FR - 6, Y_FL - 6, zw(150.0)), (118.0, 766.0, HB_Z + 4.0), 1.5, head_f), "steel", RHO_CI)
    x0 = X_FR - T_CV
    ob("cover6", "6219-51-5950", sdf((x0 - CV_BOSS - 4, 624.0, zw(108.0)), (X_FR + 1, 768.0, HB_Z + 4.0), 0.8, cover6_f), "steel", RHO_CI)
    for gw, gy, _ in (G_IN, G_OUT):
        oring("oring7", "07000-E3045", (X_FR + 1.2, gy, zw(gw)), (1, 0, 0), 24.0, 1.2)
        oring("oring17", "6215-81-9730", (x0 - CV_BOSS - 1.0, gy, zw(gw)), (1, 0, 0), 11.2, 1.0); plug("plug16", "6215-81-9530", (x0 - CV_BOSS, gy, zw(gw)), (-1, 0, 0), 19.0, 14.4, 9.6)
    for bw, by in CV_B:
        washer("washer9", "01640-21016", (x0, by, zw(bw)), (-1, 0, 0), 5.5, 10.0, 2.5); bolt("bolt8", "01010-81035", (x0 - 2.5, by, zw(bw)), (-1, 0, 0), 10.0, 35.0)
    xl = (x0 + X_FR) / 2
    oring("oring15", "6215-81-9720", (xl, 763.0, zw(36.0)), (0, 1, 0), 7.6, 0.9); plug("plug14", "6215-81-9520", (xl, 762.0, zw(36.0)), (0, 1, 0), 12.0, 12.0, 8.0)
    p18 = (TB_PORT[1][0], 692.0, zw(TB_PORT[1][1]))                          # пробка 18 M14 × 1,5 с буртиком Ø18,5 × 4,4 — сверху патрубка трубы 16 (рис. 67)
    oring("oring19", "6215-81-9710", (p18[0], p18[1] + 0.9, p18[2]), (0, 1, 0), 8.0, 0.9); plug("plug18", "6215-81-9510", (p18[0], p18[1] + 1.6, p18[2]), (0, 1, 0), 14.0, 12.0, 7.0, (18.5, 4.4))
    for xs in ST_X:                                                           # перепускные клапаны: пробка 2, шайба 3, пружина 4, тарелка 5
        washer("washer3", "07005-03016", (xs, BV_Y, zw(BV_W)), OUTW, 15.2, 20.0, 2.0, "bronze"); plug("plug2", "6216-51-6420", (xs, BV_Y, zw(BV_W + 2.0)), OUTW, 30.0, 18.0, 12.0)
        bm = bmesh.new(); HPI._helix(bm, B(xs, BV_Y, zw(BV_W - 17.0)), D(0, 0, 1), 0.0075, 0.0009, 0.047, 7.0); ob("spring4", "600-211-1870", bm, "steel")
        bm = bmesh.new(); rev(bm, (xs, BV_Y, zw(60.0)), (0, 0, 1), [(0, 0), (9.8, 0), (9.8, 3.5), (7.0, 6.5), (0, 6.5)], 28); ob("packing5", "6162-53-5450", bm, "rubber", RHO_RB)
    # ---------------- переходники 10, кольца 11 / 12, болты 13, патроны 20 ----------------
    for xs in ST_X:
        circ = lambda Rr, n=64: [(Rr * math.cos(2 * math.pi * j / n), Rr * math.sin(2 * math.pi * j / n)) for j in range(n)]
        ring = lambda Rr, r, n, a0=0.5: [((Rr * math.cos(2 * math.pi * (j + a0) / n), Rr * math.sin(2 * math.pi * (j + a0) / n)), r) for j in range(n)]
        pxz = lambda t, a, b: B(xs + a, t, zc + b)
        bm = bmesh.new()                                                      # переходник 10: 4 окна подвода и 4 отверстия болтов 13 внутри хвостовика M95, ступица
        HPI._plate(bm, pxz, AD_FL[0], AD_FL[1], circ(AD_RF), [((0.0, 0.0), 12.0)] + ring(INLET_R, 7.5, 4, 0.0) + ring(B13_R, 4.5, 4))
        HPI._plate(bm, pxz, B13_Y, AD_FL[0] + 0.2, circ(NIP[0] + 0.2), [((0.0, 0.0), 12.2)] + ring(INLET_R, 7.6, 4, 0.0) + ring(B13_R, 4.6, 4))
        rev(bm, (xs, AD_FL[0], zc), (0, 1, 0), [(12.0, -28.5), (19.5, -28.5), (19.5, 0.2), (12.0, 0.2)], 48, True)
        rev(bm, (xs, AD_FL[0], zc), (0, 1, 0), [(12.0, 14.8), (20.0, 14.8), (20.0, 26.0), (18.6, 26.0), (18.6, 29.5), (20.0, 29.5), (20.0, 39.0), (12.0, 39.0)], 48, True)
        FST.threaded_sleeve(bm, V3(xs, AD_FL[0] - NIP[2], zc), Vector((0, 1, 0)), (NIP[2] + 0.2) / 1e3, 0.095, 0.0025, NIP[0] / 1e3, external=True, ph=0.0, n=72, conv=HF._bl)
        ob("adapter10", "6261-51-5121", bm, "steel", RHO_CI)
        oring("oring11", "07000-72105", (xs, PAD_B + 0.7, zc), (0, 1, 0), 55.0, 1.0); oring("oring12", "07000-72040", (xs, AD_FL[0] + 27.75, zc), (0, 1, 0), 19.7, 0.9)
        for k in range(4):
            a = math.radians(45.0 + 90.0 * k); bolt("bolt13", "01435-00850", (xs + B13_R * math.cos(a), B13_Y, zc + B13_R * math.sin(a)), (0, -1, 0), 8.0, 50.0)
        # патрон 600-211-1341 (фото komatsu.com): стакан 0,8 с завальцованным швом, крышка с резьбой M95 и 8 окнами подвода, кольцо в
        # загибе шва, штора, концевые крышки, центральная труба, антидренажный клапан; печать — отдельный слой (label)
        yb = CT_TOP - CT_H
        bm = bmesh.new()
        rev(bm, (xs, yb, zc), (0, 1, 0), [(0.5, 0.0), (49.0, 0.0), (56.8, 1.5), (CT_R, 8.0), (CT_R, CT_H - 9.0), (CT_SEAM_R, CT_H - 8.0), (CT_SEAM_R, CT_H - 1.3),
                                          (58.9, CT_H), (58.0, CT_H - 0.2), (57.6, CT_H - 1.5), (57.6, CT_H - 5.0), (CT_R - 0.8, CT_H - 5.0),
                                          (CT_R - 0.8, 8.3), (56.5, 2.3), (49.0, 0.8), (0.5, 0.8)], 96, True)
        ob("cartridge20", "600-211-1341", bm, "steel")
        bm = bmesh.new()
        HPI._plate(bm, pxz, CT_TOP - 25.0, CT_TOP - 22.0, circ(54.0), [((0.0, 0.0), 19.6)] + ring(INLET_R + 1.0, 5.0, 8))
        rev(bm, (xs, CT_TOP - 25.0, zc), (0, 1, 0), [(50.4, 0.0), (58.3, 0.0), (58.3, 20.5), (50.4, 20.5)], 96, True)
        # внутренняя резьба M95 × 2,5 ступицы крышки (было: проволочная спираль): от диска до верха шва, фаза — вершина хвостовика
        # переходника во впадине (хвостовик от y AD_FL − 11,5, ступица от CT_TOP − 9,5: сдвиг 1,75 мм по модулю шага)
        y_h = CT_TOP - 9.5; ph_h = ((AD_FL[0] - NIP[2]) + 1.25 - y_h) % 2.5
        FST.threaded_sleeve(bm, V3(xs, y_h, zc), Vector((0, 1, 0)), (CT_TOP - 0.3 - y_h) / 1e3, 0.095, 0.0025, 50.5 / 1e3,
                            external=False, ph=ph_h / 1e3, n=72, conv=HF._bl)
        ob("cartridge20_base", "600-211-1341", bm, "steel")
        g = CT_GASKET
        bm = bmesh.new(); rev(bm, (xs, g[2], zc), (0, 1, 0), [(g[0], 0.0), (g[1], 0.0), (g[1], g[3] - g[2]), (g[0], g[3] - g[2])], 96, True)
        ob("cartridge20_gasket", "600-211-1341", bm, "rubber", RHO_RB)
        star = [((55.0 if j % 2 == 0 else 34.0) * math.cos(math.pi * j / 48), (55.0 if j % 2 == 0 else 34.0) * math.sin(math.pi * j / 48)) for j in range(96)]
        bm = bmesh.new(); HPI._plate(bm, pxz, yb + 18.0, CT_TOP - 36.0, star, [((0.0, 0.0), 30.0)])
        ob("cartridge20_media", "600-211-1341", bm, "paper" if "paper" in M else "rubber", RHO_PP)
        for y0, ri in ((yb + 13.0, 28.0), (CT_TOP - 36.0, 19.7)):
            bm = bmesh.new(); rev(bm, (xs, y0, zc), (0, 1, 0), [(ri, 0.0), (56.0, 0.0), (56.0, 5.0), (ri, 5.0)], 64, True); ob("cartridge20_endcap", "600-211-1341", bm, "steel")
        bm = bmesh.new(); rev(bm, (xs, yb + 18.0, zc), (0, 1, 0), [(28.0, 0.0), (29.5, 0.0), (29.5, CT_TOP - 36.0 - yb - 18.0), (28.0, CT_TOP - 36.0 - yb - 18.0)], 32, True)
        ob("cartridge20_tube", "600-211-1341", bm, "steel")
        bm = bmesh.new(); rev(bm, (xs, CT_TOP - 26.6, zc), (0, 1, 0), [(26.0, 0.0), (46.0, 0.0), (46.0, 1.5), (26.0, 1.5)], 64, True)
        ob("cartridge20_valve", "600-211-1341", bm, "rubber", RHO_RB)
        _label(coll, M, xs, zc, B, rev, ob, math.radians(LABEL_PHI[ST_X.index(xs)]))
    for q in B21: bolt("bolt21", "01435-01080", (*q, zw(L21 - G_BL)), OUTW, 10.0, L21)
    for q in B22: bolt("bolt22", "01436-01020", (*q, zw(L22 - G_BL)), OUTW, 10.0, L22)
    # ---------------- клапан 6215-51-5601 на стенке блока под соединителем 1 ----------------
    ob("valve_body23", "6215-51-5511", sdw((V_X[0] - 4, V_Y[0] - 4, V_W[0] - 1), (V_X[1] + 4, V_Y[1] + 4, V_W[1] + 4), 1.0, valve_f), "steel", RHO_CI)
    xf = V_X[0] + Q; FW = (-1, 0, 0); BK = (1, 0, 0); u = lambda yy, ww: (yy + Q, -(ww + Q))
    bm = bmesh.new(); c24 = [u(yy, ww) for yy, ww in SD.hull_circles([(*q, 8.0) for q in V_B31] + [(-160.0, 262.0, 9.0)], 20)]
    HPI._plate(bm, lambda t, a, b: B(t, a, b), xf, xf - 4.0, c24, [(u(*q), 4.5) for q in V_B31]); ob("valve_cover24", "6215-51-5540", bm)
    for q in V_B31: bolt("valve_bolt31", "01010-80812", (xf - 4.0, *u(*q)), FW, 8.0, 12.0)
    for k, (yy, ww, r) in enumerate(V_BORE):
        c = u(yy, ww); g = r - 0.06
        bm = bmesh.new(); rev(bm, (xf + 0.3, *c), BK, [(0, 0), (g, 0), (g, V_GR[k] - 2.1), (r - 1.4, V_GR[k] - 2.1), (r - 1.4, V_GR[k] + 1.5), (g, V_GR[k] + 1.5), (g, 30.0), (0, 30.0)], 32); ob("valve_plug29" if k == 0 else "valve_plug30", ("6215-51-5571", "6215-51-5591")[k], bm)
        oring("valve_oring32" if k == 0 else "valve_oring33", ("07000-72018", "07000-73022")[k], (xf + V_GR[k], *c), BK, r + 0.2, 1.2)
        xs0 = xf + 30.5
        if k == 1:
            bm = bmesh.new(); rev(bm, (xs0, *c), BK, [(0, 0), (g - 0.3, 0), (g - 0.3, 1.0), (0, 1.0)], 32); ob("shim34", "11T-27-11190", bm); xs0 += 1.0
        bm = bmesh.new(); HPI._helix(bm, B(xs0 + 1.2, *c), D(1, 0, 0), (r - 2.4) / 1e3, (0.0011, 0.0013)[k], 0.062, 8.0); ob(("spring26", "spring28")[k], ("6215-51-5560", "6215-51-1791")[k], bm)
        bm = bmesh.new(); prof = [(0, 0), (g, 0), (g, 30.0), (4.0, 30.0), (4.0, 52.0), (g, 52.0), (g, 66.0), (0, 66.0)] if k == 0 else [(0, 0), (g, 0), (g, 44.0), (g - 1.0, 45.0), (0, 45.0)]
        rev(bm, (xs0 + 66.0, *c), BK, prof, 36); ob(("valve25", "valve27")[k], ("6215-51-5550", "6215-51-1730")[k], bm)
    for q in V_B: bolt("valve_bolt35", "01010-81090", up(*q, V_W[1]), OUTW, 10.0, 90.0)
    for c, r in V_P:
        oring("oring36" if r > 9 else "oring37", "07000-73038" if r > 9 else "07000-72018", up(*c, V_W[0] + 1.3), (0, 0, 1), r + 4.2 if r > 9 else 9.6, 1.4)
    # ---------------- соединители 1 и 8, проставка 9, крышка 5 (рис. 68) ----------------
    HW._fig(FIG_P)
    ob("connector1", "6219-51-5110", sdw((-94.0, -137.0, 230.0), (113.0, 182.0, W_AB + 3.0), 1.2, conn1_f), "steel", RHO_CI)
    for c, _ in C1_PORT: oring("oring3", "07000-73042", up(*c, W0 + 1.3), (0, 0, 1), 21.0, 1.4)
    oring("oring3", "07000-73042", up(*W1, W0 + 1.3), (0, 0, 1), 21.0, 1.4)
    oring("oring2", "07000-72018", up(*C1_S, W0 + 1.3), (0, 0, 1), 9.5, 1.3)
    c5 = [up(x, y, 0)[:2] for x, y in _hull([(*q, 12.0) for q in C1_B7])]; h5 = [(up(*q, 0)[:2], 5.6) for q in C1_B7]
    zf = -(W_FL1 + Q)
    bm = bmesh.new(); HPI._plate(bm, xy, zf, zf - 1.0, c5, h5 + [(up(*q, 0)[:2], 17.5) for q in C1_WIN]); ob("gasket6", "6215-51-5490", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, xy, zf - 1.0, zf - 9.0, c5, h5); ob("cover5", "6215-51-5481", bm)
    for q in C1_B7: bolt("bolt7", "01010-81080", up(*q, W_FL1 + 9.0), OUTW, 10.0, 80.0)
    ob("spacer9", "6219-51-5150", sdw((-14.0, 58.0, W_AB - 1.0), (60.0, 148.0, W_AB + T9 + 1.0), 1.0, spacer9_f), "steel", RHO_CI)
    for w in (W_AB + 0.2, W_AB + T9 + 0.2): oring("oring11p", "07000-73040", up(*PA, w), (0, 0, 1), 19.0, 0.2)
    oring("oring11p", "07000-73040", up(*PC, W_C + 1.3), (0, 0, 1), 18.6, 1.4); oring("oring10", "07000-73045", up(*PB, W_AB + 1.3), (0, 0, 1), 21.0, 1.4)
    ob("connector8", "6219-51-5100", sdw((-128.0, 58.0, W_C - 1.0), (352.0, 283.0, W_T0 + 3.0), 1.2, conn8_f), "steel", RHO_CI)
    for q, w in zip(B12, W_L12): bolt("bolt12", "01436-01050", up(*q, w), OUTW, 10.0, 150.0)
    for q, L, h, tag, pn in BC: bolt(tag, pn, up(*q, W_C + h), OUTW, 10.0, L)
    for p, a in (((*C8_D[0], W_F8 + 7.5), OUTW), ((*C8_D[1], W_F8 + 7.5), OUTW), ((54.0, 256.5, 357.0), (0, 1, 0)), ((180.0, 185.5, 358.0), (0, -1, 0))):
        m = Vector([c / 1e3 for c in up(*p)]); e = Vector(a); bm = bmesh.new(); FST.stud(bm, m - e * 0.0105, e, 0.0098, 0.0105, conv=HF._bl, socket=0.004); ob("taper_plug", "07043-70108", bm, "zinc")
    pe = up(C8_X, 205.0, 358.0)
    oring("oring28", "07002-22034", (pe[0] + 1.0, pe[1], pe[2]), (1, 0, 0), 14.0, 1.0); plug("plug27", "07040-12012", (pe[0], pe[1], pe[2]), (1, 0, 0), 22.0, 13.0, 10.0)
    # ---------------- трубы 15 / 16, плита 20, втулки 21, скобы 25 с кронштейнами 23 ----------------
    pl20 = [(x, zw(w)) for x, w in _hull([(66.0, 45.0, 41.0), (19.0, 92.0, 41.0), (*B24P[0], 14.0), (*B24P[1], 14.0)])]
    bm = bmesh.new(); HPI._plate(bm, lambda t, a, b: B(a, t, b), Y_FL - 8.0, Y_FL, pl20, [((x, zw(w)), 27.5) for x, w in TB_PORT] + [((x, zw(w)), 5.6) for x, w in B24P + [B22P]])
    ob("plate20", "6215-51-5650", bm); bolt("bolt22p", "01435-01025", (B22P[0], Y_FL - 8.0, zw(B22P[1])), (0, -1, 0), 10.0, 25.0)
    for k, (px, pw) in enumerate(TB_PORT):
        z0 = zw(pw); e = up(*C8_IN[k], W_T0); pts = tube_axis(k)
        bm = bmesh.new(); HTO._pipe(bm, pts, TB_R / 1e3, (TB_R - TB_T) / 1e3, 32)
        rev(bm, (px, Y_FL - 32.0, z0), (0, 1, 0), [(TB_R - 0.3, 0), (SL_R - 1.0, 0), (SL_R, 1.5), (SL_R, 40.0), (SL_R - 1.4, 40.0), (SL_R - 1.4, 44.0), (SL_R, 44.0), (SL_R, 61.0), (SL_R - 1.0, 62.0), (TB_R - 0.3, 62.0)], 48, True)
        fl = _hull([(e[0], e[1], 28.0)] + [(e[0] + s * FLB[0], e[1] + s * FLB[1], 11.0) for s in (-1, 1)])
        HPI._plate(bm, xy, e[2], e[2] - 12.0, fl, [((e[0], e[1]), TB_R - 0.5)] + [((e[0] + s * FLB[0], e[1] + s * FLB[1]), 5.6) for s in (-1, 1)])
        ob("tube15" if k == 0 else "tube16", "6219-51-5810" if k == 0 else "6219-51-5820", bm)
        oring("oring18", "07000-73045", (e[0], e[1], e[2] - 0.2), (0, 0, 1), 23.0, 0.2)                      # канавка фланца не моделирована
        for s in (-1, 1): bolt("bolt17", "01010-81030", (e[0] + s * FLB[0], e[1] + s * FLB[1], e[2] - 12.0), OUTW, 10.0, 30.0)
        oring("oring19p", "6219-51-5610", (px, Y_FL + 10.0, z0), (0, 1, 0), SL_R - 0.1, 0.55)
        bm = bmesh.new(); rev(bm, (px, Y_FL, z0), (0, 1, 0), [(SL_R + 0.6, 0), (31.0, 0), (31.0, 11.8), (SL_R + 0.6, 11.8)], 48, True); ob("grommet21", "6219-51-5620", bm, "rubber", RHO_RB)
        # кронштейн 23 на болте 24 (M10 × 55 = 27 + плита 20 + 20 в головке) и две половины скобы 25 на болте 26
        bx, bz = B24P[k][0], zw(B24P[k][1]); y0, y1 = Y_FL - 35.0, Y_FL - 8.0; ym = 0.5 * (y0 + y1) - 2.0; rb = SL_R + 1.0
        if k == 0:                                                           # ушки вдоль +x, болт 26 внутрь
            z26 = z0 + 1.0; q26 = (bx - 9.0, ym)
            f23 = lambda P: np.maximum(_box(P, (bx - 15.0, y0, z26 + 1.0), (bx + 14.0, y1, bz + 14.0), 2.0), -np.minimum(_cyl_y(P, (bx, bz), 5.6, y0 - 2, y1 + 2), _cyl_z(P, q26, 3.4, z26 - 2, z26 + 20.0)))
            lo, hi = (bx - 18, y0 - 3, z26 - 2), (bx + 17, y1 + 3, bz + 17)
        else:                                                                # ушки наружу (−z), болт 26 вперёд
            q26 = (ym, z0 - 36.0); xf6 = px - 1.0
            f23 = lambda P: np.maximum(np.minimum(_box(P, (bx - 14.0, y0, bz - 24.0), (bx + 14.0, y1, bz + 13.0), 2.0), _box(P, (bx - 6.0, y0, bz - 34.0), (xf6 - 1.0, y1, z0 - 28.0), 2.0)),
                                       -np.minimum(_cyl_y(P, (bx, bz), 5.6, y0 - 2, y1 + 2), _cyl_x(P, q26, 3.4, xf6 - 22.0, xf6 + 2)))
            lo, hi = (bx - 17, y0 - 3, bz - 37), (xf6 + 2, y1 + 3, bz + 16)
        ob("bracket23", "6219-51-5830", sdf(lo, hi, 0.8, f23)); bolt("bolt24", "01435-01055", (bx, y0, bz), (0, -1, 0), 10.0, 55.0)
        for h in (0, 1):                                                     # половины скобы: полукольцо и ушко, лента 2 × 16
            sg = 1.0 if h else -1.0

            def f25(P, k=k, sg=sg, px=px, z0=z0, ym=ym, rb=rb):
                a, b = (P[:, 0] - px, P[:, 2] - z0) if k == 0 else (-(P[:, 2] - z0), P[:, 0] - px)
                r = np.hypot(a, b); arc = np.maximum(np.abs(r - rb - 0.1) - 1.0, 0.05 - sg * b)
                L0 = 50.0 if k == 0 else 45.0
                ear = np.maximum(np.abs(sg * b - 1.05) - 1.0, np.maximum(rb - 0.8 - a, a - L0))
                hole = np.hypot(a - ((bx - 9.0 - px) if k == 0 else 36.0), P[:, 1] - ym) - 4.5
                return np.maximum(np.maximum(np.minimum(arc, ear), np.abs(P[:, 1] - ym) - 8.0), -hole)
            m = rb + 28.0
            ob("clamp25", "6165-61-6791", sdf((px - m, ym - 10, z0 - m), (px + m, ym + 10, z0 + m), 0.6, f25), "zinc")
        if k == 0: bolt("bolt26", "01435-00820", (*q26, z0 - 2.1), OUTW, 8.0, 20.0)
        else: bolt("bolt26", "01435-00820", (px + 2.1, *q26), (1, 0, 0), 8.0, 20.0)
    requests()
    return coll


build_oilfilter = build
