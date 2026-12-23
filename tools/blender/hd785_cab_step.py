"""Komatsu HD785-7 — левая палуба у кабины K3110 (рис. 617, 619, 621, 622, 625) с поручнями, бортиками и зеркалами L.H., 22.12.2026.

Исполнение заказчика (фото IMG_1612, IMG_1585, IMG_1591, IMG_1618): передняя и боковая платформы, приставная ступень 561-95-88350 с бортом,
поручни с петлёй вокруг зеркала. Размеры — docs/measure/cab_step_K3110.md: контур — рис. 617 / 621 (масштаб по стыкам с кабиной) и вид сверху
чертежа; высоты и поручни — пересечение лучей двух калиброванных фото. Все детали крепятся к раме пола кабины (рис. 625).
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

G1, G2, G3, G4, G5 = "K3110-007001", "K3110-010002", "K3110-010003", "K3110-007004A", "K3110-005005"
YT, YB, T = 3.10, 3.02, 0.0045                                       # верх / низ платформ [«Высота платформ»], лист 4,5 мм — ОЦЕНКА
RR = 0.017                                                          # трубы поручней Ø34 (IMG_1612: 26,7…35 мм) [«Труба поручня»]
FS = [(1.12, 4.463), (2.697, 4.463), (2.697, 4.878), (1.715, 4.878), (1.670, 4.717), (1.12, 4.717)]          # 561-89-86940 [«Контур 86940»]
SS = [(2.703, 2.56), (2.881, 2.56), (3.134, 2.93), (3.134, 4.677), (2.881, 4.878), (2.703, 4.878)]           # 561-54-8A711 [«Контур 8A711»]
ST = [(3.139, 4.115), (3.490, 3.890), (3.490, 3.700), (3.139, 3.440)]                                        # 561-95-88350 [«Контур 88350»]
YS0, YS1 = 3.070, 3.165                                             # пол / верх борта приставной ступени (IMG_1612: 3,071…3,169; x 3,49)
HOLE = (0.008, 0.040, 0.035)                                        # перфорация Ø16, треугольная сетка 40 мм (IMG_1585, 429 отверстий) [«Перфорация»]
CE = V((0.7830, 0.0, -0.6220)); CN = V((0.6220, 0.0, 0.7830))        # вдоль переднего скоса и наружу от него
PC = V((2.995, 0.0, 4.7874)) + CN * RR                              # угловая стойка 86715 [«Угловая стойка»]
XS = 3.134 + RR                                                     # ось стоек по боковой кромке
Z2, Z3, Z4 = 4.268, 3.333, 3.027                                     # стойки по боковой кромке (отверстия рис. 619) [«Стойки 86715 / 86722»]
P1X, P2X, ZF = 1.785, 2.297, 4.878 + RR                             # стойки 85880 [«Стойки 85880»]
YTOP, YMID, YLOW, YP0, YC = 4.20, 3.65, 3.49, 3.026, 3.06             # верх, середина у угла, нижняя петля, низ труб, середина хомутов


def pan_part(coll, M, tag, pn, fig, poly, ribs, skirt, keep=()):
    """Платформа: поддон с перфорацией, снизу рёбра-полосы; skirt — [(x, y, z, нормаль наружу, d)] отверстия в бортах с приварными гайками."""
    bm = bmesh.new(); r, du, dv = HOLE
    X.pan(bm, poly, YB, YT, T, X.perf(poly, r, du, dv, 0.028, keep, a0=math.pi / 2 if tag == "step_side" else 0.0, seg=10), lip=0.0018)
    for (x0, z0), (x1, z1), h in ribs:
        d = V((x1 - x0, 0, z1 - z0)); L = d.length; d.normalize(); n = V((d.z, 0, -d.x))
        X.boxv(bm, V((x0, YT - T - h, z0)) - n * 0.003, d, EY, n, L, h, 0.006)
    if skirt:
        cut = bmesh.new()
        for x, y, z, n, d in skirt:
            X.rev(cut, V((x, y, z)) + V(n) * 0.01, -V(n), [(0.0, 0.0), (d / 2 + 0.001, 0.0), (d / 2 + 0.001, 0.02), (0.0, 0.02)], 16)
        X.boolean(bm, cut)
        for x, y, z, n, d in skirt:
            FST.nut(bm, V((x, y, z)) - V(n) * T, -V(n), d, 0.8 * d, conv=_bl)
    return X.obj(coll, M, tag, pn, fig, bm, "ext_yellow")


def clamps():
    """Хомуты: (ось стойки, нормаль наружу, рисунок)."""
    return [(V((P1X, YC, ZF)), EZ, G1), (V((P2X, YC, ZF)), EZ, G1), (V((PC.x, YC, PC.z)), CN, G2), (V((XS, YC, Z2)), EX, G2), (V((XS, YC, Z3)), EX, G2), (V((XS, YC, Z4)), EX, G2)]


def _cl_holes(sel):
    out = []
    for c, n, f in clamps():
        if sel(c, n):
            e = EY.cross(n).normalized(); b = c - n * RR
            for s in (-1, 1):
                p = b + e * (s * 0.0512); out.append((p.x, p.y, p.z, n, 0.016))
    return out


def platforms(coll, M):
    # 561-89-86940 — передняя: 12 болтов М12×30 к нижнему краю передка кабины (рис. 625 поз. 7), стык с боковой — поз. 3
    ribs = [((x, 4.470), (x, 4.870 if x > 1.72 else 4.710), 0.055) for x in (1.40, 1.73, 2.06, 2.47)]      # крайнее — мимо щитка крышки VHMS 8A460 (x 2,338…2,438), было 2,39
    sk = _cl_holes(lambda c, n: n == EZ)
    out = [pan_part(coll, M, "step_front", "561-89-86940", G1, FS, ribs, sk)]
    ribs = [((2.710, z), (3.128, z), 0.055) for z in (2.98, 3.24, 3.52, 3.80, 4.08, 4.36, 4.64)]
    sk = _cl_holes(lambda c, n: n != EZ) + [(3.134, y, z, EX, 0.012) for z in (4.140, 3.415) for y in (3.040, 3.080)]
    out.append(pan_part(coll, M, "step_side", "561-54-8A711", G2, SS, ribs, sk))
    return out


def sub_step(coll, M):
    """561-95-88350 — приставная ступень: пол с перфорацией вровень с нижней кромкой, борт 150 мм (IMG_1585: пол виден вровень с низом борта)."""
    bm = bmesh.new(); r, du, dv = HOLE; t = 0.0045; poly = X.ccw(ST)
    X.floor(bm, rpoly(poly, 0.010, 3), YS0 + t, t, X.perf(poly, r, du, dv, 0.020, a0=math.pi / 2, seg=10), lip=0.0018)
    fl = 0.055                                                       # полки к борту платформы (по 2 болта М12×30)
    pts = [(3.1345 + t, 4.115 + fl), (3.1345 + t, 4.115), (3.490, 3.890), (3.490, 3.700), (3.1345 + t, 3.440), (3.1345 + t, 3.440 - fl)]
    P = path2(pts, [0.008, 0.012, 0.012, 0.008], 4); S = P[-1][0]; h = YS1 - YS0
    hs = [circ(q, v, 0.007, 14) for q in (0.030, S - 0.030) for v in (-0.025, 0.015)] + [circ(q, 0.068, 0.006, 12) for q in (0.20, 0.42, 0.60, S - 0.25)]
    X.bent(bm, rpoly([(0, -0.045), (fl + 0.004, -0.045), (fl + 0.012, 0.0), (S - fl - 0.012, 0.0), (S - fl - 0.004, -0.045), (S, -0.045), (S, 0.035), (S - fl + 0.004, 0.040), (S - fl - 0.012, h), (fl + 0.012, h), (fl - 0.004, 0.040), (0, 0.035)], 0.006, 3), hs, t, P,
           lambda a, b, v: V((a, YS0 + v, b)))
    o = X.obj(coll, M, "step_sub", "561-95-88350", G2, bm, "ext_black"); out = [o]
    for z in (4.140, 3.415):
        for y in (3.045, 3.085):
            out += X.bolt(coll, M, G2, "01010-81230", "01643-31232", 0.012, 0.030, (3.1345 + t, y, z), EX)
    return out


def toe_guards(coll, M):
    """Бортики 561-54-87840 (передний), 87830 (передний угол), 561-95-88360 (задний угол): полоса 95 мм, лапки внутрь, болты М10 сверху."""
    out = []; t = 0.0045; H = 0.095; y0 = YT + 0.0005
    for pn, fig, pts, feet in (("561-54-87840", G1, [(2.690, 4.862), (1.770, 4.862)], (0.04, 0.46, 0.88)),
                               ("561-54-87830", G3, [(3.118, 4.190), (3.118, 4.669), (2.875, 4.862), (2.716, 4.862)], (0.06, 0.625, 0.90)),
                               ("561-95-88360", G3, [(2.735, 2.576), (2.873, 2.576), (3.118, 2.935), (3.118, 3.275)], (0.05, 0.36, 0.86))):
        P = path2(pts, 0.012, 4); S = P[-1][0]; bm = bmesh.new()
        c = [(0, 0.004), (S, 0.004), (S, H), (0, H)]
        if pn == "561-54-87830":                                      # вырез под пластину огнетушителя (рис. 621)
            c = [(0, 0.004), (S, 0.004), (S, H), (0.715, H), (0.695, H - 0.034), (0.595, H - 0.034), (0.575, H), (0, H)]
        X.bent(bm, rpoly(c, 0.004, 2), (), t, P, lambda a, b, v: V((a, y0 + v, b)))
        fb = []
        for s in feet:
            for i in range(1, len(P)):
                if P[i][0] >= s:
                    k = (s - P[i - 1][0]) / (P[i][0] - P[i - 1][0]); a = P[i - 1][1] + (P[i][1] - P[i - 1][1]) * k; b = P[i - 1][2] + (P[i][2] - P[i - 1][2]) * k; w = P[i][3]; break
            d = V((math.cos(w), 0, math.sin(w))); n = V((-math.sin(w), 0, math.cos(w)))    # n — внутрь палубы (толщина туда же)
            X.plate(bm, V((a, y0, b)) + n * (t * 0.5), d, n, EY, rpoly([(-0.022, 0), (0.022, 0), (0.022, 0.042), (-0.022, 0.042)], [0, 0, 0.008, 0.008], 3), t, [circ(0, 0.024, 0.0055, 14)], r=0.0008)
            fb.append(V((a, y0 + t, b)) + n * (t * 0.5 + 0.024))
        out.append(X.obj(coll, M, "toe_guard", pn, fig, bm, "ext_black"))
        for p in fb:
            out += X.bolt(coll, M, fig, "01010-81020", "01643-31032", 0.010, 0.020, p, EY)
    return out


def tab(bm, p, n, e, w=0.034, h=0.05, d=0.013):
    """Плоская лапка стыка: пластина 6 мм с отверстием в точке p (плоскость ⊥ n, вдоль e от трубы)."""
    X.plate(bm, V(p) - V(n) * 0.003, V(e), EY, V(e).cross(EY), rpoly(X.rect(-w, -h / 2, w * 0.7, h / 2), 0.010, 3), 0.006, [circ(0, 0, d / 2, 14)], r=0.001)


def handrails(coll, M):
    out = []
    R = lambda bm, pts, b=0.075: X.tube(bm, pts, RR, b)
    # 561-89-85880: наклонный передний (IMG_1612: излом (1,79; 3,69), конец у угловой стойки y 4,03)
    bm = bmesh.new(); ye = 4.035; q = V((PC.x - 0.050, ye, PC.z))
    R(bm, [(P1X, YP0, ZF), (P1X, 3.690, ZF), (2.80, 3.690 + (ye - 3.690) * (2.80 - P1X) / (q.x - 0.06 - P1X), ZF), (q.x - 0.045, ye, q.z)], 0.05)
    k = (P2X - P1X) / (q.x - 0.06 - P1X); R(bm, [(P2X, YP0, ZF), (P2X, 3.690 + (ye - 3.690) * k, ZF)])
    X.plate(bm, V((q.x, ye, q.z)) - EZ * 0.003, EX, EY, EZ, rpoly(X.rect(-0.055, -0.021, 0.022, 0.021), 0.012, 4), 0.006, [circ(0, 0, 0.0065, 14)], r=0.001)
    out.append(rail(coll, M, "561-89-85880", G1, bm))
    jp = V((q.x, ye, q.z)); 
    # 561-54-86715: угловая стойка, верх, стойка 2, верхняя и нижняя петли вокруг приставной ступени и зеркала
    bm = bmesh.new(); c = (PC.x, PC.z); s1 = (XS, 4.640)
    loop = [(XS, 4.205), (3.470, 3.930), (3.470, 3.690), (XS, 3.395)]
    top = [(c[0], YP0, c[1]), (c[0], YTOP, c[1]), (s1[0], YTOP, s1[1])] + [(a, YTOP, b) for a, b in loop] + [(XS, YTOP, Z3 + 0.045)]
    R(bm, top, 0.085)
    R(bm, [(XS, YP0, Z2), (XS, YTOP, Z2)])
    R(bm, [(c[0], YMID, c[1]), (s1[0], YMID, s1[1]), (XS, YMID, Z2)])
    R(bm, [(XS, YLOW, Z2)] + [(a, YLOW, b) for a, b in loop] + [(XS, YLOW, Z3 + 0.045)], 0.085)
    for y in (YTOP, YLOW):                                            # плоские концы петель: лапка к стойке 86722, болт поз. 12
        X.plate(bm, V((XS - 0.003, y, Z3 + 0.050)), EZ, EY, EX, rpoly(X.rect(-0.022, -0.020, 0.020, 0.020), 0.010, 3), 0.006, [circ(0, 0, 0.0065, 14)], r=0.001)
    # ушко под конец 85880
    X.plate(bm, jp + EZ * 0.0032, EX, EY, EZ, rpoly(X.rect(-0.022, -0.024, 0.048, 0.024), 0.010, 3), 0.006, [circ(0, 0, 0.0065, 14)], r=0.001)
    # пластины огнетушителя: верхняя с 4 отверстиями М6 (поз. 6, 7) и нижняя с двумя лапками (рис. 619)
    ei = -CE; pi = V((c[0], 0, c[1])) - CN * (RR + 0.003)
    X.plate(bm, pi + EY * 3.70 - CN * 0.003, ei, EY, ei.cross(EY), rpoly(X.rect(-0.055, 0, 0.055, 0.115), 0.012, 3), 0.004, [circ(a, b, 0.0035, 10) for a in (-0.038, 0.038) for b in (0.030, 0.085)], r=0.0008)
    X.plate(bm, pi + EY * 3.235 - CN * 0.003, ei, EY, ei.cross(EY), rpoly(X.rect(-0.055, 0, 0.055, 0.190), 0.006, 3), 0.004, [circ(a, b, 0.0035, 10) for a in (-0.040, 0.040) for b in (0.020, 0.170)], r=0.0008)
    for y in (3.28, 3.39, 3.73, 3.79):
        X.boxv(bm, V((c[0], y, c[1])) - CN * (RR + 0.0035) - ei * 0.012, ei, EY, CN, 0.024, 0.014, 0.012)
    out.append(rail(coll, M, "561-54-86715", G2, bm))
    # 561-54-86722: задний — стойки 3 и 4, угол у заднего скоса, лапа на 2 болтах к заднему борту
    bm = bmesh.new(); f = V((2.795, 0, 2.56 - 0.006)); r5 = (2.862, 2.545)
    R(bm, [(XS, YP0, Z3), (XS, YTOP, Z3), (XS, YTOP, 2.945), (r5[0] + 0.012, YTOP, 2.555), (r5[0], 3.95, r5[1]), (r5[0], 3.16, r5[1] - 0.004), (f.x + 0.02, 3.068, 2.533)], 0.085)
    R(bm, [(XS, YP0, Z4), (XS, YTOP, Z4)])
    R(bm, [(XS, YMID, Z3), (XS, YMID, 2.945), (r5[0], YMID, r5[1])], 0.085)
    X.plate(bm, V((f.x, 3.06, 2.5595)), EX, EY, EX.cross(EY) * -1, rpoly(X.rect(-0.062, -0.026, 0.062, 0.026), 0.012, 3), 0.008, [circ(a, 0, 0.009, 14) for a in (-0.042, 0.042)], r=0.001)
    for y in (YTOP, YLOW):
        X.plate(bm, V((XS + 0.0032, y, Z3 + 0.050)), EZ, EY, EX, rpoly(X.rect(-0.040, -0.020, 0.020, 0.020), 0.010, 3), 0.006, [circ(0, 0, 0.0065, 14)], r=0.001)
    out.append(rail(coll, M, "561-54-86722", G2, bm))
    for a in (-0.042, 0.042):
        out += X.bolt(coll, M, G2, "01010-81635", "01643-31645", 0.016, 0.035, (f.x + a, 3.06, 2.5515), -EZ)
    for y in (YTOP, YLOW):
        out += X.bolt(coll, M, G2, "01010-81245", "01643-31232", 0.012, 0.045, (XS + 0.0092, y, Z3 + 0.050), EX)
        out += X.nut_w(coll, M, G2, "01580-11210", "01643-31232", 0.012, (XS - 0.003, y, Z3 + 0.050), -EX)
    out += X.bolt(coll, M, G5, "01010-81245", "01643-31232", 0.012, 0.045, jp + EZ * 0.0092, EZ)
    out += X.nut_w(coll, M, G5, "01580-11210", "01643-31232", 0.012, jp - EZ * 0.003, -EZ)
    for c_, n_, f_ in clamps():
        out += X.clamp(coll, M, f_, c_, n_)
    return out


def rail(coll, M, pn, fig, bm):
    o = X.obj(coll, M, "guard", pn, fig, bm, "ext_rail"); k = 1 - ((RR - 0.0032) / RR) ** 2; o["mass"] = float(o["mass"] * k)
    return o


def mount_bolts(coll, M):
    """K3110-005005: 12 болтов М12×30 передней платформы к кабине (изнутри борта), стык платформ, бобышки кабины под боковую платформу."""
    out = []
    for i in range(12):
        x = 1.185 + i * 0.1275
        out += X.bolt(coll, M, G5, "01010-81230", "01643-31232", 0.012, 0.030, (x, 3.066, 4.463 + T), EZ)
    for y, z in ((3.045, 4.83), (3.045, 4.60)):
        out += X.bolt(coll, M, G5, "01010-81230", "01643-31232", 0.012, 0.030, (2.703 + T, y, z), EX)
    for z in (2.86, 3.36, 3.92):
        for d in (-0.035, 0.035):
            out += X.bolt(coll, M, G5, "01010-81225", "01643-31232", 0.012, 0.025, (2.703 + T, 3.066, z + d), EX)
    return out


# ------------------------------------------------------------------ зеркала
def mirror_unit(coll, M, fig, c, nm, pn="561-54-8A610", w=0.300, h=0.460, bracket="561-54-8A150", cover="569-54-87140", Hc=0.405):
    """Зеркало 561-54-8A610 (стекло 581-06-16431, корпус 581-06-16442) в кожухе 569-54-87140 с планкой 561-54-8A150: c — центр, nm — куда смотрит стекло."""
    c, n = V(c), V(nm).normalized(); u = EY.cross(n).normalized(); v = n.cross(u).normalized(); out = []
    if v.y < 0:
        u, v = -u, -v
    ctr = rpoly(X.rect(-w / 2, -h / 2, w / 2, h / 2), 0.055, 7)
    bm = bmesh.new()                                                # корпус: чаша с закруглённой спинкой и ребром по периметру
    rg = []
    for d, z in ((0.004, 0.012), (0.0, 0.008), (0.0, -0.012), (0.006, -0.026), (0.020, -0.036), (0.034, -0.0405), (0.046, -0.042)):
        rg.append([bm.verts.new(_bl(c + u * a + v * b + n * z)) for a, b in X.offset(ctr, d)])
    inn = [[bm.verts.new(_bl(c + u * a + v * b + n * z)) for a, b in X.offset(ctr, d)] for d, z in ((0.010, 0.012), (0.011, 0.004))]
    L = rg[::-1] + inn; m = len(ctr)
    for A, B in zip(L[:-1], L[1:]):
        for k in range(m):
            l = (k + 1) % m; bm.faces.new((A[k], A[l], B[l], B[k]))
    bm.faces.new(L[0]); bm.faces.new(L[-1][::-1])
    # спинка: накладка с двумя рёбрами под ось (рис. 622 поз. 1)
    X.plate(bm, c - n * 0.046, u, v, u.cross(v), rpoly(X.rect(-0.034, -0.105, 0.034, 0.105), 0.012, 4), 0.006, r=0.0015)
    for a in (-0.030, 0.024):
        X.boxv(bm, c - n * 0.066 + u * a - v * 0.10, u, v, n, 0.006, 0.20, 0.022)
    o = X.obj(coll, M, "mirror_body", "581-06-16442", fig, bm, "ext_black", 1100.0); out.append(o)
    bm = bmesh.new(); X.plate(bm, c + n * 0.0045, u, v, u.cross(v) if u.cross(v).dot(n) > 0 else n, X.offset(ctr, 0.0115), 0.004, r=0.0008)
    out.append(X.obj(coll, M, "mirror_glass", "581-06-16431", fig, bm, "ext_mirror", 2500.0))
    # ось: шпилька М16 по высоте за спинкой, гайки сверху и снизу
    ax = c - n * 0.060; H = h / 2 + 0.058
    bm = bmesh.new(); X.rev(bm, ax - v * H, v, [(0.0, 0.0), (0.0068, 0.0), (0.0078, 0.0015), (0.0078, 2 * H - 0.0015), (0.0068, 2 * H), (0.0, 2 * H)], 20)
    out.append(X.obj(coll, M, "mirror_axis", pn, fig, bm, "ext_black"))
    # кожух 87140: лента 180 мм вокруг верха и боков (рис. 622 поз. 6), толщина 2 мм
    W, D = w + 0.055, 0.150; yb = h / 2 + 0.014 - Hc           # кожух короче зеркала: низ зеркала виден под планкой (IMG_1612)
    P = path2([(-W / 2, yb), (-W / 2, yb + Hc), (W / 2, yb + Hc), (W / 2, yb)], 0.075, 8); S = P[-1][0]
    bm = bmesh.new(); X.bent(bm, X.rect(0, -0.105, S, D - 0.105), [circ(S / 2, -0.060, 0.009, 14), circ(0.022, -0.060, 0.0055, 12), circ(S - 0.022, -0.060, 0.0055, 12)], 0.002, P,
                             lambda a, b, q: c + u * a + v * b + n * q, r=0.0)
    out.append(X.obj(coll, M, "mirror_cover", cover, fig, bm, "ext_black"))
    # планка 8A150 снизу: корытце между концами кожуха
    P = path2([(-0.0165, 0.030), (-0.0165, 0.0), (0.0165, 0.0), (0.0165, 0.030)], 0.004, 3); S2 = P[-1][0]; L2 = W - 0.006
    bm = bmesh.new(); o0 = c + v * (yb + 0.006) - n * 0.060
    X.bent(bm, X.rect(0, -L2 / 2, S2, L2 / 2), [circ(S2 / 2, 0, 0.009, 14)], 0.003, P, lambda a, b, q: o0 + n * a + v * b + u * q, r=0.0)
    for s in (-1, 1):
        X.plate(bm, o0 + u * (s * L2 / 2 + (0.004 if s < 0 else 0.0)), n, v, -u, X.rect(-0.0160, 0.0, 0.0160, 0.032), 0.004, [circ(0.0, 0.016, 0.0055, 12)], r=0.0)
        FST.nut(bm, o0 + u * (s * (L2 / 2 - 0.0038)) + v * 0.016, u * -s, 0.010, 0.008, conv=_bl)      # приварная гайка М10 под болт кожуха: было — болт в сплошном торце без резьбы (22.12.2026)
    out.append(X.obj(coll, M, "mirror_plate", bracket, fig, bm, "ext_black"))
    for s in (-1, 1):
        out += X.bolt(coll, M, fig, "01010-81020", "01643-31032", 0.010, 0.020, c + u * (s * (W / 2 + 0.0)) + v * (yb + 0.022) - n * 0.060, u * s)
    return out, ax, v, H, yb


def mirror_lh(coll, M):
    """K3110-007004A: скоба 561-54-87111 (П-образная, на стойке 2 двумя U-скобами) и зеркало; центр (3,523; 3,97; 4,17) — IMG_1612 × IMG_1585."""
    out = []; c = V((3.505, 3.930, 4.190)); n = V((-0.42, -0.05, -0.90))
    L, ax, v, H, yb = mirror_unit(coll, M, G4, c, n); out += L
    # скоба: лист 8 мм, ширина 90; ось зеркала — в отверстиях концов
    a0 = V((XS, 0, Z2)); d = V((ax.x, 0, ax.z)) - a0; Lh = d.length; d.normalize(); e = d.cross(EY).normalized(); up = V(v); y0, y1 = ax.y - 0.262, ax.y + 0.256
    P = path2([(Lh + 0.028, y0), (RR + 0.004, y0), (RR + 0.004, y1), (Lh + 0.028, y1)], 0.022, 6); S = P[-1][0]; hw = 0.045
    hs = [circ(0.028, 0.0, 0.0085, 16), circ(S - 0.028, 0.0, 0.0085, 16)]; mid = S / 2
    for yy in (3.80, 4.05):
        s = (Lh + 0.028 - RR - 0.004) + (yy - y0) - 2 * 0.022 + 2 * 0.022 * math.pi / 4
        hs += [circ(s, q, 0.0055, 12) for q in (-0.0225, 0.0225)]
    bm = bmesh.new()
    X.bent(bm, rpoly(X.rect(0, -hw, S, hw), 0.012, 4), hs, 0.008, P, lambda a, b, q: V((a0.x, 0, a0.z)) + d * a + EY * b + e * q)
    out.append(X.obj(coll, M, "mirror_stay", "561-54-87111", G4, bm, "ext_black"))
    for yy in (3.80, 4.05):
        out += u_clip(coll, M, G4, V((a0.x, yy, a0.z)), d, e, "07283-33442", RR + 0.012)
    for s, y in ((-1, y0), (1, y1)):                                 # гайки оси М16 у концов скобы
        for q, a in ((0.004 if s < 0 else -0.004, 1), (0.0, 1)):
            pass
        p = V((ax.x, y + (0.0 if s < 0 else -0.008), ax.z)) + EY * (0.008 if s < 0 else 0.0)
        out += X.nut_w(coll, M, G4, "01580-11613", "01643-31645", 0.016, V((ax.x, y - 0.0 if s < 0 else y + 0.0, ax.z)), EY * s, 0.010)
    return out


def u_clip(coll, M, fig, c, d, e, pn, reach, r=RR, dr=0.005, seat=None):
    """U-скоба вокруг трубы (c — центр, d — к детали, e — поперёк в плоскости скобы), гайки М10 01597-01009 с шайбами 01643-31032."""
    out = []; q = r + dr; pts = [c + d * (reach + 0.024) - e * q]
    pts += [c - e * (q * math.cos(math.pi * k / 10)) - d * (q * math.sin(math.pi * k / 10)) for k in range(11)] + [c + d * (reach + 0.024) + e * q]
    bm = bmesh.new(); X.tube(bm, pts, dr, 0.0, 12); out.append(X.obj(coll, M, "clip", pn, fig, bm, "ext_zinc"))
    for s in (-1, 1):
        out += X.nut_w(coll, M, fig, "01597-01009", "01643-31032", 0.010, c + e * (s * q) + d * reach, d, 0.008)
    return out


def round_mirror(coll, M, fig, c, nm, stay_pts, brace, clips, stay_pn="561-54-8A890", pn="569-54-8C330", R=0.145, br=0.008):
    """Круглое зеркало обзора под машиной 569-54-8C330 Ø290: выпуклое стекло, чаша, шарнир; стойка — труба Ø22 с раскосом, 2 U-скобы 07283-32236."""
    c, n = V(c), V(nm).normalized(); out = []; bm = bmesh.new()
    f = 0.030; Rs = (R * R + f * f) / (2 * f)                        # сфера стекла
    a = [math.asin(R * 0.965 / Rs) * k / 10 for k in range(11)]
    X.rev(bm, c, n, [(0.0, 0.0)] + [(R * 0.965, 0.0)] + [(Rs * math.sin(q), Rs * math.cos(q) - Rs * math.cos(a[-1]) + 0.001) for q in a[::-1]], 48)
    out.append(X.obj(coll, M, "mirror_round_glass", pn, fig, bm, "ext_mirror", 2500.0))
    bm = bmesh.new()
    X.rev(bm, c, n, [(0.0, -0.046), (0.030, -0.046), (0.034, -0.040), (0.060, -0.036), (0.100, -0.026), (0.130, -0.012), (R, -0.004), (R + 0.003, 0.0), (R + 0.003, 0.006), (R - 0.001, 0.008),
                     (R - 0.004, 0.005), (R - 0.004, -0.0005), (0.0, -0.0005)], 48)
    X.rev(bm, c - n * 0.044, -n, [(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.0215, 0.020), (0.024, 0.032), (0.0215, 0.044), (0.014, 0.052), (0.0, 0.053)], 24)      # шаровой шарнир
    out.append(X.obj(coll, M, "mirror_round_body", pn, fig, bm, "ext_black", 1100.0))
    bm = bmesh.new(); X.tube(bm, stay_pts, 0.011, 0.05, 14)
    if brace:
        X.tube(bm, brace, br, 0.03, 12)
    out.append(X.obj(coll, M, "mirror_stay", stay_pn, fig, bm, "ext_black"))
    for cc, d, e in clips:
        out += u_clip(coll, M, fig, V(cc), V(d), V(e), "07283-32236", RR + 0.026, dr=0.005)
    return out


def under_mirror_lh(coll, M):
    """L3310-003001 (561-54-8AA02) на угловой стойке: центр (2,87; 3,84; 5,05) — IMG_1612 × IMG_1585 (расхождение 62 мм — ОЦЕНКА по z)."""
    c = V((2.86, 3.84, 5.05)); n = V((-0.95, -0.20, -0.25)).normalized(); h = c - n * 0.090; d = V((h.x - PC.x, 0, h.z - PC.z)).normalized(); e = d.cross(EY).normalized()
    a = V((PC.x, 3.79, PC.z)) + d * (RR + 0.013); b = V((PC.x, 3.56, PC.z)) + d * (RR + 0.013)
    out = round_mirror(coll, M, "L3310-003001", c, n, [h + n * 0.004, h - n * 0.03, a + d * 0.03, a, b + d * 0.0], [a + d * 0.10 + EY * 0.012, b + EY * 0.03 + d * 0.012, b + EY * 0.01],
                       [((PC.x, 3.755, PC.z), d, e), ((PC.x, 3.60, PC.z), d, e)])
    return out


def antenna(coll, M):
    """Штыревая антенна радио на угловой стойке (IMG_1585: y 3,75…4,45) — номера в просмотренных группах нет, ОЦЕНКА."""
    p = V((PC.x, 0, PC.z)) - CE * 0.032 + CN * 0.01; bm = bmesh.new()
    X.rev(bm, p + EY * 3.70, EY, [(0.0, 0.0), (0.010, 0.0), (0.010, 0.05), (0.006, 0.07), (0.0022, 0.09), (0.0014, 0.74), (0.0026, 0.742), (0.0026, 0.748), (0.0, 0.749)], 12)
    X.boxv(bm, p + EY * 3.705 - CN * 0.012, CE, EY, CN, 0.030, 0.020, 0.024)
    return [X.obj(coll, M, "antenna", "(без номера) Radio antenna", "K3110", bm, "ext_black")]


def harness(coll, M):
    """Жгут 561-95-88310 обогрева зеркала и антенны: гофра Ø13 вниз по угловой стойке и под платформу (IMG_1612, IMG_1585)."""
    p = V((PC.x, 0, PC.z)) + CE * 0.038 + CN * 0.004; bm = bmesh.new()
    X.tube(bm, [p + EY * 3.62, p + EY * 3.20, p + EY * 3.05 + CN * 0.030, p + EY * 2.985 + CN * 0.030, p + EY * 2.975 - CN * 0.12,
                V((2.690, 2.985, 4.625)), V((2.605, 3.048, 4.618)), V((2.555, 3.048, 4.575)), V((2.550, 3.048, 4.505)), V((2.55, 2.995, 4.50))], 0.0065, 0.05, 12)      # поверх крышки VHMS и пластины 81391 внутри поддона, затем вниз за лицевой лист (было — сквозь лист)
    out = [X.obj(coll, M, "harness", "561-95-88310", "L3320-003003", bm, "ext_rubber", 1300.0)]
    bm = bmesh.new(); q0 = V((PC.x, 0, PC.z)) + CE * (RR + 0.004)      # короб жгута вдоль стойки: швеллер 34 × 18, y 3,24…4,17 (IMG_1612, IMG_1585) — без номера, ОЦЕНКА
    P = path2([(0.0, 0.018), (0.0, 0.0), (0.034, 0.0), (0.034, 0.018)], 0.003, 3)
    X.bent(bm, X.rect(0, 3.24, P[-1][0], 4.17), (), 0.0025, P, lambda a, b, v: q0 + CE * a + CN * (b - 0.006) + EY * v, r=0.0)
    out.append(X.obj(coll, M, "harness_cover", "(без номера) Harness cover", "L3320-003003", bm, "ext_black"))
    for y in (3.30, 3.48, 3.60):
        bm = bmesh.new(); X.rev(bm, V((PC.x, y, PC.z)) + CE * 0.014, EY, [(0.0255, 0.0), (0.0268, 0.0), (0.0268, 0.005), (0.0255, 0.005)], 28)
        out.append(X.obj(coll, M, "band", "08034-20519", "L3320-003003", bm, "ext_rubber", 1100.0))
    return out


def build_cab_step(coll, M):
    X.mats(M); n0 = len(coll.objects)
    platforms(coll, M); sub_step(coll, M); toe_guards(coll, M); handrails(coll, M); mount_bolts(coll, M)
    mirror_lh(coll, M); under_mirror_lh(coll, M); antenna(coll, M); harness(coll, M)
    return list(coll.objects)[n0:]
