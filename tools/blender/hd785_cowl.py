"""Komatsu HD785-7 — облицовка радиатора M3110-028001 (рис. 659), вторая версия, 22.12.2026: по фото заказчика IMG_1612 / IMG_1591.

Было (hd785_grille.py): чёрный верх без жёлтой накладки, гладкие «трубы» вместо фасок, буквы шрифтом DejaVu, поручень на 0,38 м ниже.
Стало: жёлтая накладка верха с перегибом на переднюю кромку и боковины, чёрные стойки с фаской 75 × 80 мм, решётка с пятью двойными полосами
через 0,275 м и сеткой 64 × 28,3 мм (БПФ по выпрямленному IMG_1612), буквы KOMATSU по контурам чертежа (0,613 м), 10 кнопок шторки на стойках, бортики 87850 / 87860, поручень 81763.
Замеры — docs/measure/cowl_M3110.md (пересечение лучей двух камер, расхождение 1…10 мм). Оси машины: x — влево (+), y — вверх, z — вперёд.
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
import hd785_frame_dims as FD  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G = "M3110-028001"
ZF, XO, XC, ZC = 4.960, 1.080, 1.005, 4.885                          # лицо, наружная ширина, фаска стойки [«Стойки»]
Y0, YC, YT = FD.GUARD_STRIP["top"] + 0.0062, 3.250, 3.395                                    # верх 3,395 — CAD [С]; горловины радиатора 3,370 и кромка щитка 3,406 под ним; по фото 3,365 — видимая кромка скругления R 40, не плоскость; низ (над прокладками 16), низ и верх жёлтой накладки [«Накладка»]
ZR = 4.370                                                          # задняя кромка верха (рис. 659: глубина 0,59 м)
TG = 0.0035
XG, YG0, YG1 = 0.955, 1.3625, 3.246                                  # решётка 21 [«Решётка»]
BARS = [(q - 0.012, q + 0.012) for q in (2.860, 2.585, 2.307, 2.034, 1.758)]                     # ряд сетки внутри двойной полосы (низ, верх)
SB, ST = 0.028, 0.021                                               # нижняя полоса пары (с гофром) и верхняя (плоская)
STUD_F = [(s * 0.990, y) for s in (-1, 1) for y in (3.190, 2.786, 2.384, 1.976, 1.567)]           # кнопки 12 на стойках
STUD_G = [(-0.683, 3.183), (-0.364, 3.183), (0.361, 3.183), (0.680, 3.183), (-0.163, 3.079), (0.157, 3.079)] + [(x, 1.427) for x in (-0.941, -0.572, -0.190, 0.190, 0.572, 0.941)]
BOLT_G = [(s * 0.9385, y) for s in (-1, 1) for y in (2.630, 2.082, 1.496)]                          # болты 23 решётки
LOGO_X, LOGO_Y, LOGO_W = -0.306, 3.113, 0.613
FOOT_X, FOOT_Z, FOOT_BX, FOOT_BZ = FD.GUARD_STRIP["hx"], FD.GUARD_STRIP["hz"], FD.GUARD_STRIP["x"], FD.GUARD_STRIP["z"]     # лапа и прокладки 16 — по планке рамы (рис. 184 вид A, рис. 659); было x 1,058, z 4,895 / 4,935 на бампере, без источника
RR = 0.017


def guard(coll, M):
    """561-84-8B320: накладка верха, две стойки с фаской и боковиной, нижняя перемычка, лапы; жёлтый / чёрный по линии на боковине (IMG_1591)."""
    bm = bmesh.new(); mark = []
    plan = [(-XO, ZR), (-XO, ZC), (-XC, ZF), (XC, ZF), (XO, ZC), (XO, ZR)]
    x0, z0, x1, z1 = HATCH; c = 0.074                                  # углы проёма срезаны ушками под болты 3 (рис. 659)
    hatch = [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]
    nuts = [(x, z, 0.010) for x, z in HATCH_B] + [(q.x, q.z, 0.010) for q in board_bolts()] + [(q.x, q.z, 0.012) for q in rail_bolts()]     # приварные гайки под верхом: в листе 3,5 мм болту М10 / М12 не за что держаться — ОЦЕНКА (до 24.12.2026 18 болтов стояли в сплошном листе)
    top_h = [hatch] + [circ(x, z, d / 2 + 0.0005, 14) for x, z, d in nuts] + [circ(x, z, 0.019, 24) for x, z in CAP_B]
    X.pan(bm, plan, YC, YT, TG, top_h, R=0.040, nr=6, rc=0.018)
    # задняя кромка: отгиб 40 мм, а не во всю высоту борта — под ней проходят трубы 82111 / 82121 с кронштейнами (верх 3,30), справа — тройник 81340 (рис. 193; было до |x| 1,030)
    ct = bmesh.new(); X.boxv(ct, (-1.068, YC - 0.010, ZR - 0.010), EX, EY, EZ, 2.136, YT - 0.0437 - YC + 0.010, 0.0305); X.boolean(bm, ct)
    n_top = len(bm.faces)
    for s in (-1, 1):
        q = 0.0 if s > 0 else TG; e = q * math.tan(math.pi / 8)          # толщина листа ложится влево от пути: у правого борта путь — по внутренней грани (до 24.12.2026 правая боковина и стойка стояли на 3,5 мм снаружи)
        pts = [(s * (XO - q), ZR), (s * (XO - q), ZC - e), (s * (XC - e), ZF - q), (s * 0.925, ZF - q)]; P = path2(pts, 0.012, 4); S = P[-1][0]
        # задняя кромка — рис. 659 (177,6 пкс/м по высоте стойки 1,887): излом у y 2,78…2,68, ниже 2,29 — отвесно z 4,645 (было 4,72). Косой участок идёт вдоль ноги стойки капота 561-46-81681 (рис. 663,
        # 215 пкс/м по шагу болтов лапы): по двум рисункам они перекрылись бы на 8 мм (z 4,409 против передней грани ноги 4,417 у y 3,12; точность каждого чтения ±15) — кромка на косом участке взята на 13…18 мм впереди чтения, просвет до ноги 11 мм — ОЦЕНКА
        c = [(0.274, Y0), (S, Y0), (S, YC + 0.012), (0.016, YC + 0.012), (0.034, 3.200), (0.155, 2.780), (0.195, 2.683), (0.271, 2.290)]
        inset = 0.0036                                                # стойка входит под накладку
        X.bent(bm, rpoly(c, 0.012, 3), [circ(S - (abs(x) - 0.925), y, h, 14) for x, y, h in [(x, y, 0.0062) for x, y in STUD_F + STUD_G if abs(x) > 0.93] + [(x, y, 0.0065) for x, y in BOLT_G + BOLT_T] if x * s > 0], TG * (1 if s < 0 else 1), P,
               (lambda a, b, v: V((a, v, b))) if s < 0 else (lambda a, b, v: V((a, v, b))), r=0.0008)
        # внутренний отгиб стойки за решёткой и лапа с прокладками
        X.boxv(bm, (s * 0.925 - (TG if s > 0 else 0), Y0, 4.922), EX, EY, EZ, TG, YC - Y0, ZF - 4.922 - TG)   # до рамы охладителей 22 (z 4,918)
        X.plate(bm, (0, Y0, 0), EX, EZ, EY, [(p, q) for a, b_ in [sorted((s * FOOT_BX[0], s * (XO - TG + 0.0004)))] for p, q in ((a, FOOT_BZ[0]), (b_, FOOT_BZ[0]), (b_, FOOT_BZ[1]), (a, FOOT_BZ[1]))],
                0.012, [circ(s * FOOT_X, z, 0.0085, 16) for z in FOOT_Z], r=0.001)
    for x, z, d in nuts:
        FST.nut(bm, V((x, YT - TG + 0.0002, z)), -EY, d, 0.8 * d, conv=_bl)
    for x, y in BOLT_G + BOLT_T:                                      # гайки болтов 23 решётки на стойках
        FST.nut(bm, V((x, y, ZF - TG + 0.0002)), -EZ, 0.012, 0.0096, conv=_bl)
    # нижняя и верхняя перемычки за решёткой (рис. 659), полка болтов 17 на кронштейне радиатора
    X.boxv(bm, (-0.930, Y0, 4.925), EX, EY, EZ, 1.860, 0.045, 0.030); X.boxv(bm, (-0.915, 3.205, 4.925), EX, EY, EZ, 1.830, 0.045, 0.030)
    # полка болтов 17: подворот заднего отгиба над передними язычками балки 561-46-81681 (y 3,348). Поперечной «диафрагмы» z 4,560 на рис. 659 нет — удалена 24.12.2026;
    # штриховой контур под верхом (z 4,62 → 4,74, углы под 45°, обход люка) лежит в плоскости листа: толщина и назначение — НЕТ ДАННЫХ, не построен
    X.plate(bm, (0, Y_LEDGE, 0), EX, EZ, EY, rect(-0.900, ZR + 0.0005, 0.820, 4.470), 0.0032, [circ(x, z, 0.0070, 16) for x, z in CAP_B], r=0.0006)
    for f in bm.faces:
        f.material_index = 1
    line = ((ZC + 0.02, 3.252), (4.513, 3.015))                       # граница краски на боковине (IMG_1591: 4 точки)
    n = _bl((0.0, line[1][0] - line[0][0], -(line[1][1] - line[0][1]))); n.normalize(); co = _bl((0.0, line[0][1], line[0][0]))
    side = [f for f in bm.faces if abs(f.calc_center_median().x) > XO - 0.006]
    ge = side + list({e for f in side for e in f.edges}) + list({v for f in side for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=ge, dist=1e-6, plane_co=co, plane_no=n)
    for f in bm.faces:
        q = f.calc_center_median(); y, z = q.z, -q.y
        lim = line[0][1] + (z - line[0][0]) * (line[1][1] - line[0][1]) / (line[1][0] - line[0][0])
        up = y > YC - 1e-4 and (y > YC + 0.0125 or abs(q.x) > 0.9 or True)
        if y > YC + 1e-4 or (abs(q.x) > XO - 0.006 and y > lim and z < ZC + 0.02):
            f.material_index = 0
    o = X.obj(coll, M, "guard", "561-84-8B320", G, bm, ["ext_yellow", "ext_black"])
    return [o]


# люк над горловинами радиатора (x −0,353 / −0,226, z 4,78), рис. 659 при 180 пкс/м: крышка 0,382 × 0,182, её передняя кромка — на 42 мм позади гиба верха, в одном ряду с передними болтами поручня 20 и бортика 7
# (точки 4,873…4,878). Было 4,677…4,847: болты люка попадали в верхний щиток радиатора (z 4,690…4,697), а бортик 7 с болтами стоял на крышке (24.12.2026). Место ±15 мм — ОЦЕНКА
COVER = (-0.473, 4.703, -0.088, 4.885)
HATCH = (COVER[0] + 0.010, COVER[1] + 0.010, COVER[2] - 0.010, COVER[3] - 0.010)
HATCH_B = [(x, z) for x in (COVER[0] + 0.0295, COVER[2] - 0.0295) for z in (COVER[1] + 0.0295, COVER[3] - 0.0295)]
Y_LEDGE = 3.3483                                                      # низ полки = верх язычков балки капота + 0,3 мм (форма полки — ОЦЕНКА)
BOLT_T = [(s * 0.9385, 3.209) for s in (-1, 1)]                       # верхние болты 23 под заглушками 25 (рис. 659); x — в ряду остальных болтов
CAP_B = [(-0.790, 4.435), (-0.050, 4.435), (0.710, 4.435)]              # заглушки 19 над болтами 17: рис. 659 — в ряд у задней кромки


def mesh_panel(bm, x0, x1, y0, y1, z, px=0.0637, py=0.0283, w=0.0050, tabs=()):
    """Сетка-перфорация: вертикальные и горизонтальные перемычки 5 мм с шагом 64 × 28,3 мм (IMG_1612); вертикальные утоплены на 0,3 мм."""
    nx = max(1, round((x1 - x0) / px)); ny = max(1, round((y1 - y0) / py))
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx; yt = min([y1] + [c for a, b, c in tabs if a - w / 2 < x < b + w / 2])
        X.boxv(bm, (x - w / 2, y0 - 0.001, z + 0.0003), EX, EY, EZ, w, yt - y0 + 0.002, 0.0026)
    for j in range(1, ny):
        y = y0 + (y1 - y0) * j / ny; X.boxv(bm, (x0 - 0.001, y - w / 2, z), EX, EY, EZ, x1 - x0 + 0.002, w, 0.0032)


def grille(coll, M):
    """561-84-81830: лист с окнами, пять двойных полос-гофров, сетка; верхняя полоса с двумя окнами по бокам букв, нижний глухой лист."""
    bm = bmesh.new(); z = ZF + 0.0004; t = 0.0035; xm = 0.922
    win = [rect(-0.9255, 3.1165, -0.416, 3.1715), rect(0.416, 3.1165, 0.9255, 3.1715)]
    ys = []                                                          # поля сетки: между верхней полосой, парами и нижним листом
    hi = 3.0905
    for a, b in BARS:
        ys.append((b + ST, hi)); hi = a - SB
    ys.append((1.487, hi))
    # язычки под кнопки у нижней кромки верхней полосы (IMG_1612: 33 × 30 мм под буквами K / A и U; рис. 659 — вырез шторки); до 24.12.2026 кнопки стояли на сетке
    tabs = [(x - 0.0165, x + 0.0165, 3.0610) for x, y in STUD_G if abs(y - 3.079) < 1e-6]; assert len(tabs) == 2
    a0, b0 = ys[0]; top = [(-xm, a0), (xm, a0), (xm, b0)]
    for u0, u1, v in sorted(tabs, reverse=True):
        top += [(u1, b0), (u1, v), (u0, v), (u0, b0)]
    win += [top + [(-xm, b0)]] + [rect(-xm, a, xm, b) for a, b in ys[1:]] + [rect(-xm, a, xm, b) for a, b in BARS]
    X.plate(bm, (0, 0, z), EX, EY, EZ, rect(-XG, YG0, XG, YG1), t, win + [circ(x, y, 0.0062, 14) for x, y in STUD_G] + [circ(x, y, 0.007, 14) for x, y in BOLT_G] + [circ(x, y, 0.0185, 24) for x, y in BOLT_T], r=0.0009)
    for x0, y0, x1, y1 in ((-0.9255, 3.1165, -0.416, 3.1715), (0.416, 3.1165, 0.9255, 3.1715)):
        mesh_panel(bm, x0, x1, y0, y1, z)
    for k, (a, b) in enumerate(ys):
        mesh_panel(bm, -xm, xm, a, b, z, tabs=tabs if k == 0 else ())
    for a, b in BARS:
        mesh_panel(bm, -xm, xm, a, b, z)
        c = rpoly([(0.0, 0.0), (0.024, 0.0), (0.010, 0.0110), (0.0, 0.0110)], [0.0, 0.0, 0.004, 0.003], 3)              # гофр нижней полосы: уступ 11 мм (тень под полосой на IMG_1612)
        X.plate(bm, (-0.948, a - SB + 0.001, z + t - 0.0003), EY, EZ, EX, c, 1.896, r=0.0010)
    X.plate(bm, (-0.948, 3.0915, z + t - 0.0003), EY, EZ, EX, rpoly([(0.0, 0.0), (0.016, 0.0), (0.008, 0.0090), (0.0, 0.0090)], [0, 0, 0.003, 0.003], 3), 1.896, r=0.0010)
    o = X.obj(coll, M, "grille", "561-84-81830", G, bm, "ext_black", smooth=35.0); out = [o]
    # табличка 22 и буквы
    bm = bmesh.new(); X.plate(bm, (0, 0, z + t), EX, EY, EZ, rpoly(rect(-0.334, 3.110, 0.334, 3.240), 0.004, 2), 0.0012, r=0.0004); out.append(X.obj(coll, M, "plate_logo", "09693-00630", G, bm, "ext_black"))
    bm = bmesh.new(); X.logo(bm, "KOMATSU", (LOGO_X, LOGO_Y, z + t + 0.0012), EX, EY, EZ, LOGO_W, 0.0008); out.append(X.obj(coll, M, "letters", "09693-00630", G, bm, "ext_white", 1400.0))
    return out


def snap(coll, M, x, y, z, tb=TG):
    """Кнопка 409-03-19130 шторки радиатора: овальная головка поперёк, гайка с шайбой 01602-20720 сзади."""
    out = []; bm = bmesh.new(); p = V((x, y, z))
    X.rev(bm, p, EZ, [(0.0, 0.0), (0.0090, 0.0), (0.0090, 0.0022), (0.0050, 0.0030), (0.0050, 0.0085), (0.0, 0.0085)], 20)
    X.rev(bm, p - EZ * 0.016, EZ, [(0.0, 0.0), (0.0050, 0.0), (0.0050, 0.0162), (0.0, 0.0162)], 16)
    X.plate(bm, p + EZ * 0.0080, EX, EY, EZ, X.stadium(0, 0, 0.022, 0.0085, math.pi / 2, 6), 0.0055, r=0.002, nr=3)
    out.append(X.obj(coll, M, "snap", "409-03-19130", G, bm, "ext_zinc"))
    bm = bmesh.new(); FST.ring_washer(bm, p - EZ * tb, -EZ, 0.0053, 0.0092, 0.0018, conv=_bl); out.append(X.F._obj(coll, M, "washer@01602-20720@%s" % G, bm, "zinc", X.STEEL, True))
    bm = bmesh.new(); FST.nut(bm, p - EZ * (tb + 0.0018), -EZ, 0.010, 0.006, conv=_bl); out.append(X.F._obj(coll, M, "nut_snap@409-03-19130@%s" % G, bm, "zinc", X.STEEL, True))
    return out


def fasteners(coll, M):
    out = []; zg = ZF + 0.0004 + 0.0035
    for x, y in STUD_F:
        out += snap(coll, M, x, y, ZF)
    for x, y in STUD_G:
        out += snap(coll, M, x, y, zg, TG if abs(x) < 0.93 else 2 * TG + 0.0004)        # крайние кнопки нижнего ряда — сквозь решётку и стойку
    for x, y in BOLT_G:
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (x, y, zg), EZ)
    for x, y in BOLT_T:                                               # верхние болты 23: головка в отверстии Ø37 решётки, на стойке; снаружи заглушка 25
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (x, y, ZF), EZ)
        bm = bmesh.new(); X.rev(bm, V((x, y, zg)), EZ, [(0.0, 0.0068), (0.0165, 0.0068), (0.0165, -0.0030), (0.0183, -0.0030), (0.0183, 0.0002), (0.0225, 0.0002), (0.0225, 0.0025), (0.0195, 0.0085), (0.0, 0.0095)], 28); out.append(X.obj(coll, M, "cap", "09415-03614", G, bm, "ext_rubber", 1150.0))
    for x, z in CAP_B:                                                # болты 17 через полку в приварные гайки язычков балки капота (hd785_guards)
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (x, Y_LEDGE + 0.0033, z), EY)
    for x, z in CAP_B:                                                # заглушки 19 на верху
        bm = bmesh.new(); X.rev(bm, V((x, YT, z)), EY, [(0.0, -0.008), (0.0165, -0.008), (0.0185, -0.004), (0.0185, 0.0), (0.0228, 0.0), (0.0228, 0.002), (0.020, 0.0035), (0.0, 0.0035)], 28); out.append(X.obj(coll, M, "cap", "09415-03614", G, bm, "ext_rubber", 1150.0))
    # крышка люка 2, болты 3 с заглушками 5
    bm = bmesh.new(); X.plate(bm, (0, YT + 0.0004, 0), EX, EZ, EY, rpoly(rect(*COVER), 0.012, 4), 0.0032, [circ(x, z, 0.0055, 12) for x, z in HATCH_B], r=0.001); out.append(X.obj(coll, M, "cover", "561-54-81150", G, bm, "ext_yellow"))
    for x, z in HATCH_B:
        out += X.bolt(coll, M, G, "01010-81020", "01643-31032", 0.010, 0.020, (x, YT + 0.0036, z), EY)
        bm = bmesh.new(); X.rev(bm, V((x, YT + 0.0036 + 0.0021, z)), EY, [(0.0, 0.0070), (0.0100, 0.0070), (0.0100, 0.0), (0.0122, 0.0), (0.0122, 0.0070), (0.0100, 0.0090), (0.0, 0.0095)], 24); out.append(X.obj(coll, M, "cap", "09415-02512", G, bm, "ext_rubber", 1150.0))   # заглушка 5 — колпачок на головке болта, форма ОЦЕНКА
    for s in (-1, 1):                                                 # лапы: 2 болта М16×40 и 6 прокладок
        for z in FOOT_Z:
            out += X.bolt(coll, M, G, "01010-81640", "01643-31645", 0.016, 0.040, (s * FOOT_X, Y0 + 0.012, z), EY)
        for k in range(6):
            bm = bmesh.new(); X.plate(bm, (0, Y0 - 0.0061 + 0.001 * k, 0), EX, EZ, EY, [(p, q) for a, b_ in [sorted((s * FOOT_BX[0], s * FOOT_BX[1]))] for p, q in ((a, FOOT_BZ[0]), (b_, FOOT_BZ[0]), (b_, FOOT_BZ[1]), (a, FOOT_BZ[1]))], 0.00095,
                                      [circ(s * FOOT_X, z, 0.0085, 16) for z in FOOT_Z], r=0.0); out.append(X.obj(coll, M, "shim", "561-54-81142", G, bm, "ext_zinc"))
    return out


ZB = 4.906                                                          # лицо бортиков: болты в ряду переднего края люка (рис. 659); по фото было 4,850
BOARDS = (("561-54-87860", [(-1.012, 4.560), (-1.012, 4.735), (-0.888, ZB), (-0.006, ZB)], (0.150, 0.758, 1.216)), ("561-54-87850", [(0.006, ZB), (0.904, ZB)], (0.06, 0.45, 0.84)))


def board_feet(pts, feet, t=0.0035):
    """Лапки бортика: (точка, вдоль, внутрь) по расстояниям вдоль листа."""
    P = path2(pts, 0.014, 4); out = []
    for s in feet:
        i = next(i for i in range(1, len(P)) if P[i][0] >= s); k = (s - P[i - 1][0]) / max(1e-9, P[i][0] - P[i - 1][0]); w = P[i][3]
        out.append((V((P[i - 1][1] + (P[i][1] - P[i - 1][1]) * k, YT, P[i - 1][2] + (P[i][2] - P[i - 1][2]) * k)), V((math.cos(w), 0, math.sin(w))), V((math.sin(w), 0, -math.cos(w)))))
    return P, out


def board_bolts(t=0.0035):
    return [p + EY * 0.0042 + n * (0.027 - t * 0.5) for _, pts, feet in BOARDS for p, e, n in board_feet(pts, feet)[1]]


def boards(coll, M):
    """Бортики 561-54-87860 (R.H., с загнутым концом) и 87850 (L.H.): лицо z 4,906, y 3,399…3,492, скос верхнего угла у концов."""
    out = []; t = 0.0035; y0, y1 = YT + 0.004, YT + 0.097
    for pn, pts, feet in BOARDS:
        P, FT = board_feet(pts, feet); S = P[-1][0]; bm = bmesh.new(); h = y1 - y0
        if pn.endswith("60"):
            c = [(0, 0), (S, 0), (S, h), (0.150, h), (0.110, h - 0.045), (0.010, h - 0.045), (0, h - 0.055)]
        else:
            c = [(0, 0), (S, 0), (S, h - 0.055), (S - 0.055, h), (0, h)]
        X.bent(bm, c, (), t, P, lambda a, b, v: V((a, y0 + v, b)))
        for p, e, n in FT:
            X.plate(bm, p + EY * 0.0002 - n * (t * 0.5), e, n, EY, rpoly([(-0.024, 0), (0.024, 0), (0.024, 0.046), (-0.024, 0.046)], [0, 0, 0.008, 0.008], 3), 0.004, [circ(0, 0.027, 0.0055, 12)], r=0.0008)
        out.append(X.obj(coll, M, "plate", pn, G, bm, "ext_black"))
        for p, e, n in FT:
            out += X.bolt(coll, M, G, "01010-81025", "01643-31032", 0.010, 0.025, p + EY * 0.0042 + n * (0.027 - t * 0.5), EY)
    return out


HR = dict(z=4.878, x=0.605, yt=4.352, ym=3.885, xl=-0.980, zl=4.590, xr=0.986, zr=4.768)                # поручень 20 (IMG_1612 × IMG_1591); z передних стоек — рис. 659, ряд переднего края люка (по фото выходило 4,810: ОЦЕНКА ±15 мм)


def rail_feet():
    h = HR
    return [(h["xl"], h["zl"], EZ), (-h["x"], h["z"], EX), (h["x"], h["z"], EX), (h["xr"] + 0.014, h["zr"], EZ)]


def rail_bolts():
    return [V((x, YT + 0.0082, z)) + e * q for x, z, e in rail_feet() for q in (-0.043, 0.043)]


def handrail(coll, M):
    """561-54-81763: передние стойки x ±0,605, справа поворот назад к стойке (−0,98; 4,59), слева вертикаль x 0,986; лапы на болтах 10."""
    h = HR; bm = bmesh.new(); R = lambda pts, b=0.085: X.tube(bm, pts, RR, b); yb = YT + 0.008; out = []
    R([(h["xl"], yb, h["zl"]), (h["xl"], h["yt"], h["zl"]), (-0.790, h["yt"], h["z"]), (h["xr"], h["yt"], h["z"]), (h["xr"], 3.800, h["z"]), (h["xr"] + 0.014, yb, h["zr"])])
    for x in (-h["x"], h["x"]):
        R([(x, yb, h["z"]), (x, h["yt"], h["z"])])
    R([(h["xl"], h["ym"], h["zl"]), (-0.790, h["ym"], h["z"]), (h["xr"], h["ym"], h["z"])])
    feet = rail_feet()
    for x, z, e in feet:
        n = e.cross(EY); X.plate(bm, (x, YT + 0.0002, z), e, -n, e.cross(-n), rpoly(rect(-0.062, -0.026, 0.062, 0.026), 0.010, 3), 0.008 * (1 if e.cross(-n).y > 0 else -1) if False else 0.008, [circ(q, 0, 0.007, 14) for q in (-0.043, 0.043)], r=0.001) \
            if e.cross(-n).y > 0 else X.plate(bm, (x, YT + 0.0002, z), e, n, EY, rpoly(rect(-0.062, -0.026, 0.062, 0.026), 0.010, 3), 0.008, [circ(q, 0, 0.007, 14) for q in (-0.043, 0.043)], r=0.001)
    o = X.obj(coll, M, "guard", "561-54-81763", G, bm, "ext_rail"); o["mass"] = float(o["mass"] * (1 - ((RR - 0.0032) / RR) ** 2)); out.append(o)
    for p in rail_bolts():
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, p, EY)
    return out


def build_cowl(coll, M):
    M = dict(X.mats(M)); M["ext_yellow"] = M["yellow"]; n0 = len(coll.objects)       # одна жёлтая краска с палубой и опорой
    guard(coll, M); grille(coll, M); fasteners(coll, M); boards(coll, M); handrail(coll, M)
    return list(coll.objects)[n0:]
