"""Komatsu HD785-7 — крепление генератора A6010-004002 (рис. 124): кронштейн 20 на полке 23 и уголке 25, тяга 8 с плитой 10, полоса 31, щитки 39 и
16 (A6030), ремень 44, провод массы 17. Собирает на место генератор (hd785_el_alternator.build_unit) и привод A6030-002001 (drive_unit).

Размеры и источники — docs/measure/alternator_A6010-004002.md. Детали строятся в осях двигателя (мм: x назад, y вверх, z к левому борту) и ставятся
матрицей hd785_engine_pose; заявки на резьбы (hd785_eng_lib.REQ) — в осях двигателя. Местная система кронштейна 20: от болта h4 на верху плиты.
"""
import math
import os
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_alternator as AL  # noqa: E402
import hd785_el_lib as E  # noqa: E402
import hd785_eng_lib as L  # noqa: E402
import hd785_engine_pose as EP  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_sdf as SD  # noqa: E402
from hd785_el_lib import new, obj  # noqa: E402
from hd785_el_starter import Fr  # noqa: E402
from hd785_ext_lib import circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G, GD = "A6010-004002", "A6030-002001"
MM = 0.001
X_CV = -741.0                                                          # передняя плоскость передней крышки (hd785_gearcase.W_CF)
DRV = (217.9, -389.0)                                                  # ось привода 6266-21-3400 (y, z) — окно передней крышки (hd785_gearcase.ALT_C)
Z_SIDE, Z_TH = -495.8, -179.0                                          # правый борт картера и крышки; правая грань корпуса термостатов
A = np.array((-731.0, 357.0, Z_SIDE - 1.0))                            # верхний передний болт прокладки 24 на внутренней грани пластины 23
H4 = np.array((-774.25, A[1] + 150.0 + 12.7, Z_TH - 39.0 - 137.0))     # болт h4 на верху плиты кронштейна 20 (x — среднее трёх источников, ±6)
H20 = ((0.0, 0.0), (122.5, 0.0), (122.5, -62.5), (65.0, -63.0), (0.0, 137.0), (122.5, 137.0))      # отверстия плиты (x, z): 4 к полке 23, 2 к уголку 25
D20 = ((0.0, 111.0), (122.5, 111.0))                                   # штифты 30
HNG, TUB = (62.5, 162.2), (128.7, -128.2)                              # шарнир и труба щитка (y, z)
PIN = (103.4, -89.4)                                                   # болт 6 тяги (y, z)
R1, R2, CC = 90.0, 54.0, 455.0                                         # шкивы Ø180 / Ø108; межосевое по рис. 124 (± 9; ремень 1295 — номинал)
P25 = ((49.8, 118.1), (-58.2, -121.0), 97.6)                           # стенка уголка 25: болты 21 (x; y) и штифты (x) от h5 на верху полки
XT = -164.5                                                            # перёд лапки полосы 31 от A
YT, ZT = 12.6, -15.4                                                   # гайка лапки от A (z — от наружной грани полосы)
T23, T31 = 11.0, 9.8
hq = lambda x, y, z: H4 + np.array((x, y, z))
ex, ey, ez = V(EP.vec(1, 0, 0)), V(EP.vec(0, 1, 0)), V(EP.vec(0, 0, 1))
EX, EY, EZ = np.eye(3)
xyz = lambda x, yz: np.array((x, yz[0], yz[1]))


def mp(*p):
    """Точка осей двигателя (мм) → машина."""
    q = p[0] if len(p) == 1 else p; return V(EP.pt(q[0] * MM, q[1] * MM, q[2] * MM))


# положение генератора: шарнир и угол линии ушей из межосевого ремня
HG = hq(19.0, *HNG); _d = (HG[1] - DRV[0], HG[2] - DRV[1]); _D = math.hypot(*_d)
PHI = math.asin((CC ** 2 - _D ** 2 - 118.0 ** 2) / (236.0 * _D)) + math.atan2(_d[1], _d[0])
UP = np.array((0.0, math.sin(PHI), -math.cos(PHI))); VP = np.cross(EX, UP)
F0 = HG - EX * 19.5 + UP * 118.0                                       # центр генератора на передней плоскости передней крышки


def cc(P, ax, a, b, R, h0, h1):
    """Цилиндр-резец вдоль оси ax: (a, b) — остальные две координаты по порядку."""
    i, j = [k for k in range(3) if k != ax]; return np.maximum(np.hypot(P[:, i] - a, P[:, j] - b) - R, np.maximum(h0 - P[:, ax], P[:, ax] - h1))


def arc(c, R, a0, a1, n=8):
    return [(c[0] + R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def band(Q, line, w):
    """Поле полосы шириной w вдоль ломаной (плоское)."""
    d = np.full(len(Q), 1e9); line = np.array(line, float)
    for a, b in zip(line[:-1], line[1:]):
        e = b - a; t = np.clip(((Q - a) @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(Q - a - t[:, None] * e, axis=1))
    return d - w / 2


def bracket20(k):
    """Сварной кронштейн 20 по фото: плита с отогнутой стенкой, шарнирная труба на двух косынках «Г», ребро «Г», стойка с трубой щитка, втулка, брусок массы."""
    sm = SD.smin
    sec = [(-102.5, -12.7)] + arc((147.0, 17.3), 30.0, -90, 0) + [(177.0, 53.0), (164.3, 53.0)] + arc((147.0, 17.3), 17.3, 0, -90) + [(-102.5, 0.0)]
    wall = [(-14, -20), (136, -20), (136, 7.5), (129, 15), (123.6, 26.6), (117, 41), (114, 58), (26.2, 58), (24.5, 48), (20, 36), (12, 25), (0, 18.5), (-14, 16.5)]
    fg = [(-20, 90.0), (15.2, 90.0)] + arc((15.2, 110.0), 20.0, -90, 0)[1:] + [(35.2, 156.0)]
    rg = [(142, 92.5), (120.0, 92.5)] + arc((120.0, 112.5), 20.0, -90, -180)[1:] + [(100.0, 156.0)]
    lr = [(142, 27.2), (57.5, 27.2)] + arc((57.5, 6.2), 21.0, 90, 180)[1:] + [(36.5, -125.0)]
    gy = [(78, -3), (78, 14.3), (109.5, 14.3), (139, 62), (152, 62), (152, -3)]; ly = [(40, -3), (40, 14.3), (-9, 14.3), (-81, 78), (-111, 78), (-114.5, 22), (-102, -3)]
    up = [(-24, -3), (-25.5, 18), (-46, 49), (-70, 78), (-76.3, 91), (-76, 120), (-117, 147), (-146, 122), (-139.5, 108), (-129, 86), (-117, 61), (-107, 30), (-103, -3)]
    rb = [(-13.5, -3), (-13, 41), (-14, 85), (-18, 95), (-25, 102), (-35, 106.5), (-36, 122), (9, 122), (9, -3)]
    def fn(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]; S = P[:, [2, 1]]; T = P[:, [0, 2]]
        d = np.maximum(SD.extrude(SD.poly2d(S, sec), x, -14.0, 136.0, 1.0), SD.poly2d(P[:, :2], wall))
        d = sm(d, SD.cyl(P, (0, *HNG), 0, 14.0, 19.0, 123.4, 0.8), 5.0); lim = np.maximum(-14.0 - x, x - 136.0)
        for ln in (fg, rg):
            d = sm(d, np.maximum(np.maximum(band(T, ln, 10.0), SD.poly2d(S, gy)), lim), 6.0)
        d = sm(d, np.maximum(np.maximum(band(T, lr, 12.4), SD.poly2d(S, ly)), lim), 6.0)
        u = np.minimum(SD.poly2d(S, up), np.hypot(z - TUB[1], y - TUB[0]) - 20.0); d = sm(d, SD.extrude(u, x, 7.1, 19.1, 1.0), 6.0)
        w = np.where(y > 44.5, (z + 90.5 + 0.4477 * (y - 44.5)) * 0.913, z + 90.5); d = sm(d, np.maximum(np.abs(w) - 5.0, SD.poly2d(P[:, :2], rb)), 5.0)
        d = sm(d, SD.cyl(P, (0, *TUB), 0, 14.25, -121.2, 24.5, 1.0), 5.0); d = sm(d, SD.cyl(P, (0, 44.5, -90.5), 0, 10.5, -16.5, 52.7, 0.8), 4.0)
        d = sm(d, SD.box(P, (132.85, 11.8, -91.6), (8.85, 11.8, 12.0), 0.8), 3.0)
        cut = [cc(P, 1, a, b, 6.5, -40, 60 if b < 100 else 25) for a, b in H20] + [cc(P, 1, a, b, 4.03, -40, 20) for a, b in D20]
        cut += [cc(P, 0, *HNG, 6.6, 0, 140), cc(P, 0, *TUB, 5.1, -140, -87.0), cc(P, 0, 44.5, -90.5, 6.25, -30, 60), cc(P, 0, *PIN, 6.6, 0, 27.5), cc(P, 0, 11.8, -91.6, 4.25, 119.0, 160)]
        cut += [y - 200.0, -12.7 - y, 19.0 - x + 1e3 * (np.hypot(y - HNG[0], z - HNG[1]) > 20)]                    # ровный низ плиты
        return np.maximum(d, -np.minimum.reduce(cut[:-3] + [np.maximum(y + 12.7, z - 147.0)]))
    return k.ob("alt_bracket20", "6219-81-6810", L.sdf((-125, -16, -152), (146, 156, 181), 1.25, fn, H4), "el_gunmetal")


def sat(line, rad, a, b):
    """Развёртка: длина s до точки, ближайшей к (a, b), по линии гиба."""
    P = X.path2([tuple(q) for q in line], list(rad), 5); best = (1e9, 0)
    for p, q in zip(P[:-1], P[1:]):
        e = np.array((q[1] - p[1], q[2] - p[2])); n = e @ e
        if n > 1e-9:
            t = float(np.clip(((a - p[1]) * e[0] + (b - p[2]) * e[1]) / n, 0, 1)); d = math.hypot(p[1] + e[0] * t - a, p[2] + e[1] * t - b); best = min(best, (d, p[0] + (q[0] - p[0]) * t))
    return best[1]


def wnut(bm, p, a, d, h):
    FST.nut(bm, L.mv(p), L.dv(a), d * MM, h * MM, conv=HF._bl)


def bracket25(k):
    """Уголок 25: гнутый лист 12 мм, полка под плитой 20 с приварными гайками, стенка к корпусу термостатов со срезанным передним низом."""
    o = hq(0.0, -12.7, 137.0); ln, rd = [(39.0, -134.5), (39.0, 0.0), (-40.5, 0.0)], [25.0]; S = lambda a, b: sat(ln, rd, a, b); bm = bmesh.new()
    out = [(0.0, 30.0), (0.0, 131.0), (S(39, -30), 131.0), (S(10, 0), 134.0), (S(-40.5, 0), 134.0), (S(-40.5, 0), -14.0), (S(10, 0), -14.0), (S(39, -49), -14.0), (2.5, 29.0)]
    hs = [(S(39, y), -x, 5.5) for x in P25[0] for y in P25[1]] + [(S(39, y), -P25[2], 4.02) for y in P25[1]] + [(S(0, 0), -x, 5.5) for x in (0.0, 122.5)] + [(S(-26.0, 0), -x, 4.02) for x in (0.0, 122.5)]
    L.strip(bm, ln, rd, 0, 12.0, o, EZ, EY, -EX, hs, outline=L.rpoly([(s, -x) for s, x in out], [2, 5, 1, 1, 6, 6, 1, 8, 2], 4), r=0.8, n=8)
    for x in (0.0, 122.5):
        wnut(bm, o + EX * x - EY * 12.02, -EY, 10, 8.0)
    k.ob("alt_bracket25", "6219-81-6190", bm, "el_gunmetal")
    for x, y in [(x, y) for x in P25[0] for y in P25[1]]:
        k.bolt("01010-81030", o + (x, y, 26.95), -EZ, w="01643-31032", into="thermo_housing@6219-11-6110", grip=12.05)
    for y in P25[1]:
        p = o + (P25[2], y, 39.0); k.need("thermo_housing@6219-11-6110", p, EZ, 4.0, 11.0, "штифт 04020-00820"); dowel(k, p - EZ * 10.0, EZ)


def dowel(k, p, a):
    bm = bmesh.new(); L.rev(bm, p, a, [(0, 0), (3.4, 0), (4.0, 0.8), (4.0, 19.2), (3.4, 20.0), (0, 20.0)], 24, False); k.ob("alt_dowel", "04020-00820", bm, "el_steel")


def bracket23(k):
    """Пластина 23: стенка на прокладке 24, два гиба, полка под плитой 20; снаружи вилка с гайкой и упор."""
    ln, rd = [(158.0, 150.0), (31.8, 150.0), (-T23, 47.0), (-T23, -206.5)], [20.0, 25.0]; S = lambda a, b: sat(ln, rd, a, b); bm = bmesh.new(); e = S(-T23, -206.5); h = H4 - A
    out = [(0, 101.0), (S(31.8, 150), 101.0), (e, 100.5), (e, -33.0), (S(-T23, -67), -56.0), (S(31.8, 150), -56.0), (0, -56.0)]
    hs = [(S(h[2] + z, 150), -(h[0] + x), 5.5) for x, z in H20[:4]] + [(S(-T23, y), -x, 5.5) for x, y in ((0, 0), (89, 0), (0, -139), (89, -139), (81, -95), (-3, -95), (-24, -186.5))] + [(S(-T23, -181.0), -83.0, 12.8)]      # окно над пробкой 6215-81-9510 картера шестерён (−648; 176)
    L.strip(bm, ln, rd, 0, T23, A, EZ, EY, -EX, hs, outline=L.rpoly([(s, -x) for s, x in out], [6, 1, 4, 4, 12, 1, 6], 4), r=0.8, n=8)
    for x, z in H20[:4]:
        wnut(bm, A + (h[0] + x, 150.0 - T23 - 0.02, h[2] + z), -EY, 10, 8.0)
    ear = L.rpoly([(-T23 + 0.3, -26.0), (-T23 + 0.3, -70.0), (-89.0, -87.0), (-89.0, -44.0)], [0.3, 0.3, 14, 14], 6)
    for x0 in (-52.0, -10.0):                                            # вилка: ушки 8 мм, отверстия под М10
        L.plate(bm, A + EX * (x0 + 8.0), EZ, EY, -EX, ear, 8.0, [(-65.0, -62.0, 5.5)], 0.6)
    wnut(bm, A + (-52.02, -62.0, -65.0), -EX, 10, 8.0); L.plate(bm, A + (-22.0, -184.0, -T23 + 0.3), EX, EY, -EZ, L.rpoly([(-14, -16), (14, -16), (14, 16), (-14, 16)], 2, 3), 20.0, r=0.8)
    k.ob("alt_bracket23", "6219-81-6661", bm, "el_gunmetal")
    # прокладка 24: рамка 1 мм вокруг четырёх болтов
    bm = bmesh.new(); L.plate(bm, A, EX, EY, EZ, L.rpoly([(-9, -148), (98, -148), (98, 9), (-9, 9)], 9, 6), 0.98, [(0, 0, 5.3), (89, 0, 5.3), (0, -139, 5.3), (89, -139, 5.3), [(6, -20), (6, -119), (20, -133), (69, -133), (83, -119), (83, -20), (69, -6), (20, -6)]], 0.1)
    k.ob("alt_gasket24", "6215-81-6190", bm, "ext_rubber", 1800.0)


def strip31(k):
    """Полоса 31: на двух верхних болтах пластины 23, впереди уход внутрь и лапка наружу с приварной гайкой М12 под щиток."""
    ln, rd = [(103.1, 0.0), (-75.0, 0.0), (XT, 0.3 * (-75.0 - XT)), (XT, -41.4)], [22.0, 25.0]; S = lambda a, b: sat(ln, rd, a, b); bm = bmesh.new(); m = 10.15; o = A + (0, m, -T23 - 0.02)
    L.strip(bm, ln, rd, 46.3, T31, o, EX, EZ, -EY, [(S(0, 0), m, 6.5), (S(89.0, 0), m, 6.5), (S(XT, ZT - T31), m - YT, 6.75)], ends=(3.0, 3.0), r=0.8, n=8); p = A + (XT + T31 + 0.02, YT, -T23 - T31 + ZT); wnut(bm, p, EX, 12, 10.0)
    k.ob("alt_strip31", "6219-81-6840", bm, "el_gunmetal"); return p - EX * (T31 + 0.02)


# контур щитка 39 по рис. 124 (z, y) от верхнего отверстия: верх → внутренняя кромка вниз → низ → наружная кромка вверх (по часовой)
C39 = [(-154.4, 15.9), (-126.2, 25.2), (-67.8, 43.8), (9.4, 68.5), (77.2, 91.0), (81.0, 79.0), (82.9, 66.9), (80.0, 52.4), (69.7, 34.2), (58.4, 15.5), (43.3, -14.9), (29.2, -44.8), (19.8, -72.3), (9.4, -100.3), (2.8, -126.5),
       (-2.8, -152.1), (-8.5, -177.8), (-11.3, -202.1), (-13.0, -225.4), (-14.1, -249.2), (-14.1, -272.0), (-13.4, -294.4), (-11.6, -316.7), (-9.0, -337.7), (-6.0, -359.6), (-1.9, -380.1), (2.8, -400.5), (7.5, -421.0), (39.5, -496.4),
       (44.3, -516.9), (48.0, -537.3), (49.0, -552.0), (5.6, -550.8), (-1.9, -539.9), (-12.2, -522.3), (-33.9, -487.4), (-97.9, -382.4), (-161.0, -276.9), (-205.3, -207.7), (-214.7, -189.6), (-226.0, -172.4), (-233.5, -153.3), (-238.2, -132.8),
       (-240.8, -120.2), (-240.4, -107.7), (-238.4, -93.7), (-235.4, -79.2), (-230.7, -63.8), (-222.2, -46.5), (-210.9, -27.8), (-192.1, -5.3), (-173.3, 7.3)]
I_TR, I_BR, I_F0, I_F1 = 4, 31, 22, 29                                 # правый верхний угол, правый нижний угол, начало и конец внутренней отбортовки
TG = 2.3                                                               # лист щитка
TE = np.array((75.4, -32.0)); TE = np.array((0.0, -TE[0], -TE[1])) / np.linalg.norm(TE); NO = np.cross(EX, TE)      # прямой участок отбортовки вниз; внутрь щитка (наружу от двигателя)
N1 = np.array((14.8, -438.4))                                          # верхняя гайка отбортовки (z, y) на кромке
S42, S38 = (0.0, 29.3), 47.3                                           # болты 42 и болт 38 вдоль кромки от верхней гайки
B41 = (22.0, 78.0, 32.1)                                               # брусок 41: вдоль оси двигателя, вдоль кромки, поперёк
E38 = (122.2, -481.6)                                                  # отверстие крышки (y, z), куда ведёт линия «e» болта 38 (место болта 01010-81275; площадка под ним 2 мм)


def rim(bm, pts, dep, x0, t=TG):
    """Отбортовка листа: вдоль точек pts [(z, y)] (внутрь — вправо от хода), глубина dep назад от плоскости x0; pts — в осях двигателя."""
    P = np.array(pts, float); D = np.diff(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; N = np.stack([D[:, 1], -D[:, 0]], 1); R = []; v = lambda x, q: bm.verts.new(L.bl((x, q[1], q[0])))
    for i, p in enumerate(P):
        a, b = N[max(i - 1, 0)], N[min(i, len(N) - 1)]; q = p + (a + b) / (1.0 + a @ b) * t; R.append([v(x0, p), v(x0 + dep[i], p), v(x0 + dep[i], q), v(x0, q)])
    for a, b in zip(R[:-1], R[1:]):
        for j in range(4):
            bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def join(bm, other):
    me = bpy.data.meshes.new("t"); other.to_mesh(me); other.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def cover39(k, xb, lug):
    """Щиток ремня 39: лист с отбортовкой назад по верху, наружной кромке и низу; внизу по внутренней кромке — отбортовка с гайками под брусок 41."""
    # Щиток висит на двух болтах: контур рисунка повёрнут вокруг верхнего отверстия до совпадения нижнего с лапкой 31. Низ подтянут к болту 38,
    # который стоит в отверстии крышки по линии «e» (ОЦЕНКА: низ на ≈ 50 мм в стороне от контура рис. 124, отбортовка у гаек 86 мм вместо 44).
    T = hq(0.0, *TUB); lo = (lug[2] - T[2], lug[1] - T[1]); dl = math.atan2(62.1, 275.0) - math.atan2(-lo[0], -lo[1]); cs, sn = math.cos(dl), math.sin(dl); rt = lambda q: np.array((q[0] * cs - q[1] * sn, q[1] * cs + q[0] * sn))
    te = rt((TE[2], TE[1])); te = np.array((0.0, te[1], te[0])); no = np.cross(EX, te); x2 = X_CV - 2.02 - 72.02; x1 = x2 - B41[0]
    p0 = np.array((x1 + B41[0] / 2, *E38)) - te * S38 - no * (TG + 0.05 + 18.1); sh = np.array((p0[2] - T[2], p0[1] - T[1])) - rt(N1); ya, yb, yc, yd = lo[1], rt(C39[27])[1], rt(C39[I_BR + 14])[1], rt(C39[I_BR + 1])[1]
    fw = lambda i_, q: q + sh * float(np.clip((ya - q[1]) / (ya - yb) if i_ <= I_BR else (yc - q[1]) / (yc - yd), 0, 1)); c = [tuple(fw(i_, rt(q)) + (T[2], T[1])) for i_, q in enumerate(C39)]; bm = bmesh.new()
    half = lambda q, n: [(q[0] + T[2] + n[0] * 2.8 + a * n[1] + b * n[0], q[1] + T[1] + n[1] * 2.8 - a * n[0] + b * n[1]) for a, b in arc((0, 0), 12.0, 0, 180, 12)]
    L.plate(bm, (xb, 0, 0), EZ, EY, -EX, c, TG, [(T[2], T[1], 7.0), (lug[2], lug[1], 7.0), half(rt((-143.1, 18.6)), rt((0.31, -0.95))), half(rt((-219.5, -181.0)), rt((0.84, 0.55)))], 0.4)
    b = bmesh.new(); q = [c[i % len(c)] for i in range(I_BR, len(c) + I_TR + 1)][::1]; rim(b, q, [68.0] * len(q), xb - 0.3); join(bm, b)
    b = bmesh.new(); q = c[I_F0:I_F1 + 1]; dp = np.interp([y for _, y in C39[I_F0:I_F1 + 1]], (-517.0, -496.4, -421.0, -375.0, -316.7), (66.0, 86.0, 86.0, 50.0, 1.5)); rim(b, q, dp, xb - 0.3)
    L.cut(b, [(p0 + te * s - no * 4.0, no, 5.5, 12.0) for s in S42], 20); join(bm, b)
    for s in S42:
        wnut(bm, p0 + te * s - no * 0.02, -no, 10, 8.0)
    k.ob("alt_belt_guard", "6219-81-6832", bm, "ext_black")
    # болты 34 и 35 с широкими шайбами 36
    for p, pn, ln in ((T, "01010-81230", 30.0), (lug, "01010-81225", 25.0)):
        q = np.array((xb - TG - 0.05, p[1], p[2])); ring(k, "419-43-17920", q, -EX, 6.5, 19.0, 3.0); k.bolt(pn, q - EX * 3.02, -EX)
    # брусок 41 на болтах 42, втулка 40 между ним и крышкой
    bm = bmesh.new(); o = np.array((x1, p0[1], p0[2])) + te * -13.3 + no * (TG + 0.05)
    L.plate(bm, o, EX, te, no, [(0, 0), (B41[0], 0), (B41[0], B41[1]), (0, B41[1])], B41[2], [(B41[0] / 2, s + 13.3, 6.1) for s in S42], 0.6); c8 = p0 + te * S38 + no * (TG + 0.05 + 18.1); c8[0] = x1
    L.cut(bm, [(c8 - EX, EX, 7.3, B41[0] + 2.0)], 32); k.ob("alt_guard_block41", "6219-81-6860", bm, "el_gunmetal")
    for s in S42:
        k.bolt("01010-81055", p0 + te * s + no * (TG + 0.1 + B41[2]), no, w="01643-31032")
    k.spacer("6219-81-6870", c8 + EX * (B41[0] + 0.02), EX, 7.25, 15.0, 72.0, "alt_guard_spacer40", "zinc")
    # болт 38 проходит крышку и входит в резьбу картера шестерён вместо болта крышки 01010-81275: конец x −670,3 против −668,0
    k.bolt("01011-81270", c8, -EX, w="01643-31232"); print("низ щитка: сдвиг от контура рисунка z %.1f y %.1f, поворот %.2f°, отбортовка от оси шкива %.1f" % (*sh, math.degrees(dl), (p0 - np.array((p0[0], *DRV))) @ no)); return c8, x2 + 72.02


def ring(k, pn, p, a, ri, ro, t):
    bm = bmesh.new(); FST.ring_washer(bm, L.mv(p), L.dv(a), ri * MM, ro * MM, t * MM, conv=HF._bl); k.ob("washer", pn, bm, "zinc")


def rod(k):
    """Натяжение: болт 6 в стойке, втулка 13, тяга 8, плита 10 на болте 3, гайки 9, втулка 14."""
    P = hq(19.12, *PIN); k.bolt("01010-81260", hq(7.08, *PIN), -EX); k.spacer("6215-81-6150", P, EX, 6.3, 11.2, 27.8, "alt_pin13", "zinc"); k.nut("01580-11210", P + EX * 27.82, EX, w="01643-31232")
    e = F0 + UP * 118.0; O = P + EX * 13.9; d = np.array((e[1] - O[1], e[2] - O[2])); D = np.linalg.norm(d); a = math.atan2(d[1], d[0]) - math.asin(17.0 / D); LR = math.sqrt(D * D - 289.0)
    r = np.array((0.0, math.cos(a), math.sin(a))); q = np.array((0.0, -r[2], r[1]))
    def fn(Q):
        s, h = Q[:, 1], np.hypot(Q[:, 0], Q[:, 2]); eye = SD.cyl(Q, (0, 0, 0), 0, 19.7, -11.0, 11.0, 2.5)
        n = np.maximum((h - np.interp(s, (0, 18, 27, 38, 46), (13.0, 13.0, 10.2, 8.9, 8.0))) * 0.94, np.maximum(-s, s - 46.0)); return np.maximum(SD.smin(eye, n, 5.0), -(np.hypot(s, Q[:, 2]) - 11.3))
    bm = L.sdf((-13, -21, -21), (13, 48, 21), 0.9, fn, O, np.stack([EX, r, np.cross(EX, r)], 1)); FST.stud(bm, L.mv(O + r * 45.5), L.dv(r), 14 * MM, 159.5 * MM, conv=HF._bl); k.ob("alt_rod", "6215-81-6131", bm, "zinc")
    c = O + r * LR; c[0] = F0[0] + 19.4 + 14.0; pl = [(-13, -12), (28, -12), (33, -3.5), (33, 3.5), (28, 12), (-13, 12)]
    def blk(Q):
        d = SD.extrude(SD.poly2d(Q[:, 1:], pl), Q[:, 0], -14.0, 14.0, 1.1); return np.maximum(d, -np.minimum(np.hypot(Q[:, 0], Q[:, 1]) - 7.5, np.hypot(Q[:, 1] - 17.0, Q[:, 2]) - 5.75))
    bm = L.sdf((-16, -15, -14), (16, 35, 14), 0.8, blk, c, np.stack([EX, q, r], 1))
    k.ob("alt_adjust_plate", "6215-81-6141", bm, "zinc"); k.nut("01580-11411", c + r * 12.02, r); k.nut("01580-11411", c - r * 39.06, -r); k.spacer("6130-22-3940", c - r * 12.02, -r, 7.5, 14.0, 27.0, "alt_rod_spacer14", "zinc")
    # болт 3 через плиту 10, ухо генератора, втулку 15 и щиток вентилятора; гайка 4 спереди
    f = lambda s: e + EX * s; bm = bmesh.new(); FST.bolt(bm, L.mv(f(47.45)), L.dv(EX), 10 * MM, 100 * MM, conv=HF._bl); k.ob("alt_adjust_bolt", "6215-81-6180", bm, "zinc")
    k.spacer("6164-11-5590", f(0.45), -EX, 5.4, 10.5, 27.0, "alt_ear_spacer15", "zinc"); k.nut("01580-01008", f(S16 - 0.05), -EX, w="01643-31032"); print("тяга 8: угол ушей %.1f°, ось — плита 10 %.1f мм, выход резьбы за гайку %.1f" % (math.degrees(PHI), LR, 205.0 - LR - 23.0))


S16 = -28.25                                                           # плоскость щитка вентилятора от передней крышки генератора: втулка 15 длиной 27


def hinge(k):
    """Шарнир: болт 1 с шайбами 2 и 7, пластина-гайка 16 (трапеция с отогнутыми боками охватывает заднюю лапу генератора)."""
    c = F0 - UP * 118.0; k.washer("01643-31232", c - EX * 1.45, -EX); ring(k, "01640-21323", c - EX * 4.67, -EX, 6.3, 10.6, 2.3)
    bm = bmesh.new(); FST.bolt(bm, L.mv(c - EX * 6.99), L.dv(-EX), 12 * MM, 175 * MM, conv=HF._bl); k.ob("alt_hinge_bolt", "6217-81-6840", bm, "zinc")
    pl = [(9.0, -32.5), (9.0, 32.5), (-14.3, 21.0), (-14.3, -21.0)]; pi = [(30.0, -39.8), (30.0, 39.8), (-40.0, 5.3), (-40.0, -5.3)]
    def fn(Q):
        d = SD.extrude(SD.poly2d(Q[:, 1:], pl), Q[:, 0], -12.0, 3.0, 2.2); return np.maximum(np.maximum(d, -np.maximum(SD.poly2d(Q[:, 1:], pi), Q[:, 0])), -(np.hypot(Q[:, 1], Q[:, 2]) - 6.5))
    o = c + EX * 158.3; bm = L.sdf((-14, -17, -35), (5, 12, 35), 0.8, fn, o, np.stack([EX, UP, VP], 1)); wnut(bm, o + EX * 2.95, EX, 12, 10.0); k.ob("alt_nut_plate16", "6261-81-6890", bm, "el_yellow" if "el_yellow" in k.M else "zinc")


def belt(coll, M, s0, s1):
    """Ремень 44 04120-31951: ширина 19 мм, высота 12,5, зубчатая внутренняя сторона (шаг 10 мм); верх ремня — на наружном радиусе шкивов."""
    A_, B = V((0.0, 0.0)), V((F0[1] - DRV[0], F0[2] - DRV[1])); d = (B - A_).normalized(); C = (B - A_).length; m = V((-d.y, d.x)); g = math.asin((R1 - R2) / C); pts = []
    dirv = lambda t: d * math.cos(t) + m * math.sin(t); a0 = math.pi / 2 - g                                       # точки касания: угол от линии центров
    for c, R, t0, t1 in ((A_, R1, a0, 2 * math.pi - a0), (B, R2, -a0, a0)):
        N = int(R * abs(t1 - t0) / 2.5); pts += [(c + dirv(t0 + (t1 - t0) * k / N) * R, dirv(t0 + (t1 - t0) * k / N)) for k in range(N + 1)]
    Q = []; m_ = len(pts)
    for i in range(m_):
        (p, u), (q, w) = pts[i], pts[(i + 1) % m_]; L = (q - p).length; N = max(1, int(round(L / 2.5))); Q += [(p + (q - p) * k / N, (u + (w - u) * k / N).normalized()) for k in range(N)]
    n = len(Q); Lp = sum((Q[(i + 1) % n][0] - Q[i][0]).length for i in range(n)); bm = new(); RG = []; org = mp(X_CV, *DRV)
    for i, (p, u) in enumerate(Q):
        h = 12.5 if (i % 4) < 2 else 9.0; hw = lambda t: 9.5 - t * 0.325; x0 = s0 + (s1 - s0) * max(0.0, min(1.0, p.dot(d) / C)); F_ = lambda t, x: org + ex * ((x0 + x) * MM) + ey * ((p.x - u.x * t) * MM) + ez * ((p.y - u.y * t) * MM); RG.append([bm.verts.new(_bl(F_(t, x))) for t, x in ((0.6, -hw(0)), (0.0, -hw(0) + 0.8), (0.0, hw(0) - 0.8), (0.6, hw(0)), (h, hw(h)), (h, -hw(h)))])
    for i in range(n):
        a, b = RG[i], RG[(i + 1) % n]
        for j in range(6):
            bm.faces.new((a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]))
    o = obj(coll, M, "alt_belt", "04120-31951", G, bm, "ext_rubber", 1250.0); o["len_out_mm"] = round(Lp, 1); X.joint(o, "alternator_belt", "belt", mp(HG), ex, 0.0, 1.0, "Ремень привода генератора 1295 мм"); return o


def shield16(coll, M, F):
    """Щиток вентилятора 6219-81-9110 (рис. 130 поз. 16): полукольцо со стороны середины двигателя, обод назад, лапы под шарнирный и натяжной болты."""
    s0, t = S16, 1.6; bm = new(); ar = lambda R, a0, a1, n: [(R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    pol = [(106.0, -13.0), (124.0, -13.0), (131.0, -5.0)] + ar(131.0, 0.5, 158.0, 44) + [(-104.0, 36.0)] + ar(61.0, 150.0, 22.0, 30) + [(95.0, 8.0)]
    AL.pn_(bm, F, s0, pol, t, [circ(118.0, 0.0, 5.5, 20)], r=0.3); rim = ar(131.0, 8.0, 158.0, 44) + ar(131.0 - t, 158.0, 8.0, 44); AL.pn_(bm, F, s0 + 0.3, rim, 26.0, r=0.3)
    AL.pn_(bm, F, -1.4, rpoly([(-104.0, -13.0), (-104.0, 36.0), (-121.0, 36.0), (-131.0, 10.0), (-131.0, -13.0)], [0.3, 0.3, 8, 10, 10], 5), t, [circ(-118.0, 0.0, 6.5, 22)], r=0.3)
    X.plate(bm, F.p(s0, -104.0, -8.0), F.a, F.v, -F.u, rpoly(rect(0.0, 0.0, (-S16 + 0.2) * MM, 0.0440), [0.0003, 0.0003, 0.0003, 0.004], 3), t * MM, r=0.0003)
    return obj(coll, M, "alt_fan_guard", "6219-81-9110", GD, bm, "ext_black")


def mend(obs):
    """Винты генератора: вырожденные грани, из-за которых на ребре сходятся 4 грани, убрать — объём тот же."""
    for o in obs:
        b = bmesh.new(); b.from_mesh(o.data); q = [e for e in b.edges if len(e.link_faces) > 2]
        if q:
            bmesh.ops.dissolve_degenerate(b, dist=1e-7, edges=b.edges[:]); b.to_mesh(o.data)
        b.free()


def build_alternator(coll, M):
    """Генератор с приводом, ремнём, кронштейнами и щитками на месте (оси двигателя → машина)."""
    E.mats(M); n0 = len(coll.objects); FD_ = Fr(mp(X_CV, *DRV), ex, ey); F = Fr(mp(F0), ex, ey * float(UP[1]) + ez * float(UP[2])); AL.LUGE = 1000 * max(0.0012, 0.16 * E.AWG[30][0]) + 0.1
    AL.drive_unit(coll, M, FD_); AL.build_unit(coll, M, F); mend(list(coll.objects)[n0:]); AL.LUGE = 0.0; belt(coll, M, AL.S_DP[1], F0[0] + AL.S_AP[0] - X_CV); shield16(coll, M, F)
    n1 = len(coll.objects); k = L.K(coll, M, G); k.M = M; bracket20(k); bracket25(k); bracket23(k); lug = strip31(k); rod(k); hinge(k)
    xb = float(hq(-121.2, 0, 0)[0]) - 0.02; c8, xf = cover39(k, xb, lug); print("щиток: труба 20 x %.1f, лапка 31 x %.1f; болт 38 y %.1f z %.1f, торец прилива x %.1f" % (xb, lug[0], c8[1], c8[2], xf))
    w = "01643-31032"; go, gc = "frontcover@6219-21-3210", "gearcase@6219-21-3110"
    for x, z in H20:                                                     # болты 26 через плиту 20 в приварные гайки полок 23 и 25
        k.bolt("01010-81035", hq(x, 0.02, z), EY, w=w)
    for x, z in D20:
        dowel(k, hq(x, -22.0, z), EY)
    for x, host in ((0.0, go), (89.0, gc)):                              # 32 — через полосу 31, пластину 23 и прокладку 24; 28 — нижние
        k.bolt("01010-81040", A + (x, 0.0, -T23 - T31 - 0.04), -EZ, w=w, into=host, grip=T23 + T31 + 1.04, boss=(10.0, 42.0)); k.bolt("01010-81030", A + (x, -139.0, -T23 - 0.02), -EZ, w=w, into=host, grip=T23 + 1.02, boss=(10.0, 20.0))
    MT = EP.matrix()
    for o in list(coll.objects)[n1:]:                                    # оси двигателя → машина
        o.matrix_world = MT @ o.matrix_world
    # провод массы 17: от болта «массы» генератора назад и вниз петлёй к бруску кронштейна 20; наконечники 08030-04010 (трасса — ОЦЕНКА)
    g = F.p(146.05, *AL.GND42); h = mp(hq(141.75, 11.8, -91.6)); d = VP * 0.9325 - UP * 0.3612; dg = ey * float(d[1]) + ez * float(d[2]); dh = ez + ey * 0.02; q = lambda *a: mp(HG + np.array(a)); n2 = len(coll.objects)
    E.cable(coll, M, G, "6219-81-8170", 30, [q(196.5, -9.2, 56.4), q(178.9, -34.3, 17.6), q(171.6, -34.2, -9.4)], (g, ex, dg, 0.0066), (h, ex, dh, 0.0116), "el_blk", tag="alt_ground_wire", k=0.49)
    for o in list(coll.objects)[n2:]:
        if o.name.startswith("cable_lug@"):
            o.name = "alt_ground_lug@08030-04010@" + G
    E.bolt(coll, M, G, "01010-81020", w, 0.010, 0.020, h + ex * ((1000 * max(0.0012, 0.16 * E.AWG[30][0]) + 0.1) * MM), ex)
    return list(coll.objects)[n0:]
