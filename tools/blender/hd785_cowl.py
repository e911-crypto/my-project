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
from hd785_ext_lib import EX, EY, EZ, circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G = "M3110-028001"
ZF, XO, XC, ZC = 4.960, 1.080, 1.005, 4.885                          # лицо, наружная ширина, фаска стойки [«Стойки»]
Y0, YC, YT = 1.3632, 3.250, 3.395                                    # верх 3,395 — CAD [С]; горловины радиатора 3,370 и кромка щитка 3,406 под ним; по фото 3,365 — видимая кромка скругления R 40, не плоскость; низ (над прокладками 16), низ и верх жёлтой накладки [«Накладка»]
ZR = 4.370                                                          # задняя кромка верха (рис. 659: глубина 0,59 м)
TG = 0.0035
XG, YG0, YG1 = 0.955, 1.3625, 3.246                                  # решётка 21 [«Решётка»]
BARS = [(q - 0.012, q + 0.012) for q in (2.860, 2.585, 2.307, 2.034, 1.758)]                     # ряд сетки внутри двойной полосы (низ, верх)
SB, ST = 0.028, 0.021                                               # нижняя полоса пары (с гофром) и верхняя (плоская)
STUD_F = [(s * 0.990, y) for s in (-1, 1) for y in (3.190, 2.786, 2.384, 1.976, 1.567)]           # кнопки 12 на стойках
STUD_G = [(-0.683, 3.183), (-0.364, 3.183), (0.361, 3.183), (0.680, 3.183), (-0.163, 3.079), (0.157, 3.079)] + [(x, 1.427) for x in (-0.941, -0.572, -0.190, 0.190, 0.572, 0.941)]
BOLT_G = [(s * 0.9385, y) for s in (-1, 1) for y in (2.630, 2.082, 1.496)]                          # болты 23 решётки
LOGO_X, LOGO_Y, LOGO_W = -0.306, 3.113, 0.613
FOOT_X, FOOT_Z = 1.058, (4.895, 4.935)                               # отверстия лап в бампере (hd785_frame.GUARD_FOOT_HOLES)
RR = 0.017


def guard(coll, M):
    """561-84-8B320: накладка верха, две стойки с фаской и боковиной, нижняя перемычка, лапы; жёлтый / чёрный по линии на боковине (IMG_1591)."""
    bm = bmesh.new(); mark = []
    plan = [(-XO, ZR), (-XO, ZC), (-XC, ZF), (XC, ZF), (XO, ZC), (XO, ZR)]
    hatch = rpoly(rect(*HATCH), 0.02, 3)
    top_h = [hatch] + [circ(x, z, 0.0055, 12) for x, z in HATCH_B] + [circ(x, z, 0.019, 24) for x, z in CAP_B]
    X.pan(bm, plan, YC, YT, TG, top_h, R=0.040, nr=6, rc=0.018)
    # задняя кромка: отгиб 40 мм, а не во всю высоту борта — под ней проходят трубы 82111 / 82121 с кронштейнами (верх 3,30)
    ct = bmesh.new(); X.boxv(ct, (-1.030, YC - 0.010, ZR - 0.010), EX, EY, EZ, 2.060, YT - 0.0437 - YC + 0.010, 0.0305); X.boolean(bm, ct)
    n_top = len(bm.faces)
    for s in (-1, 1):
        pts = [(s * XO, ZR), (s * XO, ZC), (s * XC, ZF), (s * 0.925, ZF)]; P = path2(pts, 0.012, 4); S = P[-1][0]
        c = [(0.350, Y0), (S, Y0), (S, YC + 0.012), (0.004, YC + 0.012), (0.004, 3.200), (0.150, 2.710), (0.262, 2.350), (0.300, 2.200), (0.350, 1.420)]     # задняя кромка — рис. 659
        inset = 0.0036                                                # стойка входит под накладку
        X.bent(bm, rpoly(c, 0.012, 3), [circ(S - (abs(x) - 0.925), y, 0.0062, 14) for x, y in STUD_F if x * s > 0], TG * (1 if s < 0 else 1), P,
               (lambda a, b, v: V((a, v, b))) if s < 0 else (lambda a, b, v: V((a, v, b))), r=0.0008)
        # внутренний отгиб стойки за решёткой и лапа с прокладками
        X.boxv(bm, (s * 0.925 - (TG if s > 0 else 0), Y0, 4.922), EX, EY, EZ, TG, YC - Y0, ZF - 4.922 - TG)   # до рамы охладителей 22 (z 4,918)
        X.plate(bm, (0, Y0, 0), EX, EZ, EY, rect(*sorted((s * 0.985, s * 1.075)), 0, 0) if False else [(min(s * 0.985, s * 1.074), 4.868), (max(s * 0.985, s * 1.074), 4.868), (max(s * 0.985, s * 1.074), 4.952 if s < 0 else 4.952), (min(s * 0.985, s * 1.074), 4.952)][:4],
                0.012, [circ(s * FOOT_X, z, 0.0085, 16) for z in FOOT_Z], r=0.001)
    # нижняя и верхняя перемычки за решёткой (рис. 659), полка болтов 17 на кронштейне радиатора
    X.boxv(bm, (-0.930, Y0, 4.925), EX, EY, EZ, 1.860, 0.045, 0.030); X.boxv(bm, (-0.930, 3.205, 4.925), EX, EY, EZ, 1.860, 0.045, 0.030)
    X.boxv(bm, (-1.070, YT - TG - 0.050, 4.560), EX, EY, EZ, 2.140, 0.050, 0.004)                   # диафрагма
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


# люк над горловинами радиатора (x −0,353 / −0,226, z 4,78): рис. 659 — центр (−0,303; 4,762), 0,415 × 0,20 (масштаб 6,3 мм/пкс: верх 2,16 × 0,59 м).
# Было 0,73 × 0,18 у задней кромки (z 4,425…4,605) — горловины под глухим листом (22.12.2026)
HATCH = (-0.485, 4.677, -0.120, 4.847)
HATCH_B = [(-0.505, 4.692), (-0.505, 4.832), (-0.100, 4.692), (-0.100, 4.832)]
CAP_B = [(-0.790, 4.435), (-0.050, 4.435), (0.710, 4.435)]              # заглушки 19 над болтами 17: рис. 659 — в ряд у задней кромки


def mesh_panel(bm, x0, x1, y0, y1, z, px=0.0637, py=0.0283, w=0.0050):
    """Сетка-перфорация: вертикальные и горизонтальные перемычки 5 мм с шагом 64 × 28,3 мм (IMG_1612); вертикальные утоплены на 0,3 мм."""
    nx = max(1, round((x1 - x0) / px)); ny = max(1, round((y1 - y0) / py))
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx; X.boxv(bm, (x - w / 2, y0 - 0.001, z + 0.0003), EX, EY, EZ, w, y1 - y0 + 0.002, 0.0026)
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
    win += [rect(-xm, a, xm, b) for a, b in ys] + [rect(-xm, a, xm, b) for a, b in BARS]
    X.plate(bm, (0, 0, z), EX, EY, EZ, rect(-XG, YG0, XG, YG1), t, win + [circ(x, y, 0.0062, 14) for x, y in STUD_G] + [circ(x, y, 0.007, 14) for x, y in BOLT_G], r=0.0009)
    for x0, y0, x1, y1 in ((-0.9255, 3.1165, -0.416, 3.1715), (0.416, 3.1165, 0.9255, 3.1715)):
        mesh_panel(bm, x0, x1, y0, y1, z)
    for a, b in ys:
        mesh_panel(bm, -xm, xm, a, b, z)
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


def snap(coll, M, x, y, z):
    """Кнопка 409-03-19130 шторки радиатора: овальная головка поперёк, гайка с шайбой 01602-20720 сзади."""
    out = []; bm = bmesh.new(); p = V((x, y, z))
    X.rev(bm, p, EZ, [(0.0, 0.0), (0.0090, 0.0), (0.0090, 0.0022), (0.0050, 0.0030), (0.0050, 0.0085), (0.0, 0.0085)], 20)
    X.rev(bm, p - EZ * 0.016, EZ, [(0.0, 0.0), (0.0050, 0.0), (0.0050, 0.0162), (0.0, 0.0162)], 16)
    X.plate(bm, p + EZ * 0.0080, EX, EY, EZ, X.stadium(0, 0, 0.022, 0.0085, math.pi / 2, 6), 0.0055, r=0.002, nr=3)
    out.append(X.obj(coll, M, "snap", "409-03-19130", G, bm, "ext_zinc"))
    bm = bmesh.new(); FST.ring_washer(bm, p - EZ * TG, -EZ, 0.0053, 0.0092, 0.0018, conv=_bl); out.append(X.F._obj(coll, M, "washer@01602-20720@%s" % G, bm, "zinc", X.STEEL, True))
    bm = bmesh.new(); FST.nut(bm, p - EZ * (TG + 0.0018), -EZ, 0.010, 0.006, conv=_bl); out.append(X.F._obj(coll, M, "nut_snap@409-03-19130@%s" % G, bm, "zinc", X.STEEL, True))
    return out


def fasteners(coll, M):
    out = []; zg = ZF + 0.0004 + 0.0035
    for x, y in STUD_F:
        out += snap(coll, M, x, y, ZF)
    for x, y in STUD_G:
        out += snap(coll, M, x, y, zg)
    for x, y in BOLT_G:
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (x, y, zg), EZ)
    for x, y in ((-0.931, 3.209), (0.931, 3.209)):                     # заглушки 25 на верхних болтах решётки
        out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, (x, y, zg - 0.002), EZ) if False else []
        bm = bmesh.new(); X.rev(bm, V((x, y, zg)), EZ, [(0.0, 0.0), (0.0205, 0.0), (0.0210, 0.0025), (0.0190, 0.0060), (0.012, 0.0080), (0.0, 0.0085)], 28); out.append(X.obj(coll, M, "cap", "09415-03614", G, bm, "ext_rubber", 1150.0))
    for x, z in CAP_B:                                                # заглушки 19 на верху
        bm = bmesh.new(); X.rev(bm, V((x, YT, z)), EY, [(0.0, -0.008), (0.0165, -0.008), (0.0185, -0.004), (0.0185, 0.0), (0.0228, 0.0), (0.0228, 0.002), (0.020, 0.0035), (0.0, 0.0035)], 28); out.append(X.obj(coll, M, "cap", "09415-03614", G, bm, "ext_rubber", 1150.0))
    # крышка люка 2, болты 3 с заглушками 5
    bm = bmesh.new(); X.plate(bm, (0, YT + 0.0004, 0), EX, EZ, EY, rpoly(rect(-0.525, 4.660, -0.080, 4.866), 0.015, 4), 0.0032, [circ(x, z, 0.0055, 12) for x, z in HATCH_B], r=0.001); out.append(X.obj(coll, M, "cover", "561-54-81150", G, bm, "ext_yellow"))
    for x, z in HATCH_B:
        out += X.bolt(coll, M, G, "01010-81020", "01643-31032", 0.010, 0.020, (x, YT + 0.0036, z), EY)
    for s in (-1, 1):                                                 # лапы: 2 болта М16×40 и 6 прокладок
        for z in FOOT_Z:
            out += X.bolt(coll, M, G, "01010-81640", "01643-31645", 0.016, 0.040, (s * FOOT_X, Y0 + 0.012, z), EY)
        for k in range(6):
            bm = bmesh.new(); X.plate(bm, (0, Y0 - 0.0061 + 0.001 * k, 0), EX, EZ, EY, [(min(s * 0.990, s * 1.074), 4.870), (max(s * 0.990, s * 1.074), 4.870), (max(s * 0.990, s * 1.074), 4.950), (min(s * 0.990, s * 1.074), 4.950)], 0.00095,
                                      [circ(s * FOOT_X, z, 0.0085, 16) for z in FOOT_Z], r=0.0); out.append(X.obj(coll, M, "shim", "561-54-81142", G, bm, "ext_zinc"))
    return out


def boards(coll, M):
    """Бортики 561-54-87860 (R.H., с загнутым концом) и 87850 (L.H.): лицо z 4,85, y 3,369…3,462, скос верхнего угла у концов."""
    out = []; t = 0.0035; y0, y1 = YT + 0.004, YT + 0.097; zb = 4.850
    for pn, pts, feet in (("561-54-87860", [(-1.012, 4.560), (-1.012, 4.735), (-0.888, zb), (-0.006, zb)], (0.15, 0.74, 1.12)), ("561-54-87850", [(0.006, zb), (0.904, zb)], (0.06, 0.45, 0.84))):
        P = path2(pts, 0.014, 4); S = P[-1][0]; bm = bmesh.new(); h = y1 - y0
        if pn.endswith("60"):
            c = [(0, 0), (S, 0), (S, h), (0.150, h), (0.110, h - 0.045), (0.010, h - 0.045), (0, h - 0.055)]
        else:
            c = [(0, 0), (S, 0), (S, h - 0.055), (S - 0.055, h), (0, h)]
        X.bent(bm, c, (), t, P, lambda a, b, v: V((a, y0 + v, b - (t if pn.endswith("50") and False else 0))))
        fb = []
        for s in feet:
            for i in range(1, len(P)):
                if P[i][0] >= s:
                    k = (s - P[i - 1][0]) / max(1e-9, P[i][0] - P[i - 1][0]); a = P[i - 1][1] + (P[i][1] - P[i - 1][1]) * k; b = P[i - 1][2] + (P[i][2] - P[i - 1][2]) * k; w = P[i][3]; break
            e = V((math.cos(w), 0, math.sin(w))); n = V((math.sin(w), 0, -math.cos(w)))      # внутрь (к середине / назад)
            X.plate(bm, V((a, YT + 0.0002, b)) - n * (t * 0.5), e, n, EY, rpoly([(-0.024, 0), (0.024, 0), (0.024, 0.046), (-0.024, 0.046)], [0, 0, 0.008, 0.008], 3), 0.004, [circ(0, 0.027, 0.0055, 12)], r=0.0008)
            fb.append(V((a, YT + 0.0042, b)) + n * (0.027 - t * 0.5))
        out.append(X.obj(coll, M, "plate", pn, G, bm, "ext_black"))
        for p in fb:
            out += X.bolt(coll, M, G, "01010-81025", "01643-31032", 0.010, 0.025, p, EY)
    return out


HR = dict(z=4.810, x=0.605, yt=4.352, ym=3.885, xl=-0.980, zl=4.590, xr=0.986, zr=4.768)                # поручень 20 (IMG_1612 × IMG_1591)


def handrail(coll, M):
    """561-54-81763: передние стойки x ±0,605, справа поворот назад к стойке (−0,98; 4,59), слева вертикаль x 0,986; лапы на болтах 10."""
    h = HR; bm = bmesh.new(); R = lambda pts, b=0.085: X.tube(bm, pts, RR, b); yb = YT + 0.008; out = []
    R([(h["xl"], yb, h["zl"]), (h["xl"], h["yt"], h["zl"]), (-0.790, h["yt"], h["z"]), (h["xr"], h["yt"], h["z"]), (h["xr"], 3.800, h["z"]), (h["xr"] + 0.014, yb, h["zr"])])
    for x in (-h["x"], h["x"]):
        R([(x, yb, h["z"]), (x, h["yt"], h["z"])])
    R([(h["xl"], h["ym"], h["zl"]), (-0.790, h["ym"], h["z"]), (h["xr"], h["ym"], h["z"])])
    feet = [(h["xl"], h["zl"], EZ), (-h["x"], h["z"], EX), (h["x"], h["z"], EX), (h["xr"] + 0.014, h["zr"], EZ)]
    for x, z, e in feet:
        n = e.cross(EY); X.plate(bm, (x, YT + 0.0002, z), e, -n, e.cross(-n), rpoly(rect(-0.062, -0.026, 0.062, 0.026), 0.010, 3), 0.008 * (1 if e.cross(-n).y > 0 else -1) if False else 0.008, [circ(q, 0, 0.007, 14) for q in (-0.043, 0.043)], r=0.001) \
            if e.cross(-n).y > 0 else X.plate(bm, (x, YT + 0.0002, z), e, n, EY, rpoly(rect(-0.062, -0.026, 0.062, 0.026), 0.010, 3), 0.008, [circ(q, 0, 0.007, 14) for q in (-0.043, 0.043)], r=0.001)
    o = X.obj(coll, M, "guard", "561-54-81763", G, bm, "ext_rail"); o["mass"] = float(o["mass"] * (1 - ((RR - 0.0032) / RR) ** 2)); out.append(o)
    for x, z, e in feet:
        for q in (-0.043, 0.043):
            out += X.bolt(coll, M, G, "01010-81230", "01643-31232", 0.012, 0.030, V((x, YT + 0.0082, z)) + e * q, EY)
    return out


def build_cowl(coll, M):
    M = dict(X.mats(M)); M["ext_yellow"] = M["yellow"]; n0 = len(coll.objects)       # одна жёлтая краска с палубой и опорой
    guard(coll, M); grille(coll, M); fasteners(coll, M); boards(coll, M); handrail(coll, M)
    return list(coll.objects)[n0:]
