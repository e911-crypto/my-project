"""Распределительный клапан рулевого управления (demand valve) 702-21-02700 на кронштейне гидробака.

Группы каталога: H0100-011007…011009 (рис. 357–359, клапан с внутренними деталями), H0100-011010 (рис. 360, крепление).
Таблица размеров и источники — docs/measure/hyd_demand_valve.md (мануал SRU05913-00 стр. 227–229: виды, разрезы, пружины, моменты).

Оси клапана (мм): u — вдоль золотника от торца корпуса со стороны крышки 3 (u = 0) к пробке 4 (u = L); v — от грани портов
C / E / F / D / G (v = 0) вглубь корпуса к подошвам лап (v = VB); w — от грани портов A / B (w = 0) к противоположной (w = WB).
На машине (рис. 360, 367–369): грань портов C / E / F — вверх, порты A / B — к лонжерону (−X), корпус пружины — вперёд (−Y):
u → +Y, v → −Z, w → +X (тройка (u, w, v) правая). Клапан стоит лапами на консоли бака 561-60-81141 (лист 9 мм, верх Z 1,700),
3 болта M12 × 30 снизу; место — по отверстиям консоли (hd785_tanks.BR3["hv"]).
Мир — оси сцены самосвала (м): X — влево, Y — назад, Z — вверх.

ПЕРЕСТРОЕН 23.12.2026. Стр. 227 снята в масштабе 1:5 (2,362 пкс/мм), стр. 228 — 1:4 (2,953 пкс/мм). Проверка: порты A / B / C — 2" код 61
(42,9 × 77,8), E / F — 1½" код 61 (35,7 × 69,9), D — ¾" код 61 (22,2 × 47,6), головка болта M12 — 21,9 мм по углам; длина корпуса на обоих
листах 300 мм. Прежний модуль: 2,50 и 3,10 пкс/мм (по пружине) — всё на 5 % мало, корпус брусом без лап, порт D открыт, дроссель поз. 1
рис. 359 — гильзой в корпусе вместо второго штуцера блока LS.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
from hd785_tanks import BR3  # noqa: E402

# ---------------------------------------------------------------- таблица (docs/measure/hyd_demand_valve.md), мм
L, VB, WB = 300.0, 156.2, 251.5               # корпус 1: длина u, от грани портов до подошв лап, высота w (стр. 227 и 228)
V_BACK = 140.0                                # тыльная грань корпуса (лапы выступают на 16,2)
AX = (89.3, 112.0)                            # ось золотника (v, w)
R_SP = 20.0                                   # расточка золотника Ø40 (07002-64234 на пробке 4 — M42)
CHK = (AX[0], 43.5)                           # обратный клапан (поз. 10–14): ось (v, w), расточка Ø30, посадка пробки Ø36
RLF = (AX[0], 212.8)                          # разгрузочный клапан 709-10-56500: ось (v, w), резьба M52 (кольцо 07002-65234)
PLG3 = (AX[0], 186.8)                         # пробка 20 (мануал «3»): ось (v, w), посадка Ø40
ORF = (AX[0], 168.3)                          # канал с пробкой 07040-11209 (M12): ось (v, w), Ø10,5 до нижней полости u 103
PORT_AB = {"A": (54.5, AX[0]), "B": (165.5, AX[0])}           # грань w = 0 (стр. 227 и B-B)
CODE61_20 = (42.9, 77.8, 12.0)                                 # 2" код 61: короткий × длинный шаг, M12
PORT_C = (105.0, AX[1], 44.0)                                  # 2" код 61, длинный шаг вдоль u
PORT_E = (190.0, 199.0, 34.0, 69.9, 35.7, 12.0)                # 1½" код 61
PORT_F = (60.0, 210.0, 28.0, 69.9, 35.7, 12.0)                 # 1½" код 61, слив
PORT_D = (221.5, AX[1], 16.0, 22.2, 47.6, 8.0)                 # ¾" код 61, закрыт глухой головкой 23 (07378-10600)
LS = (16.6, 162.0)                                             # штуцеры блока LS: u обоих; w первого — на оси золотника, второго — 162
BLK31 = dict(u=(0.8, 33.0), w=(88.5, 178.0), h=22.3, cut=4.5)  # блок LS 702-21-26180 (вид C, A-A); торец w 178 со скосами 4,5
V_LS = -11.4                                                   # канал блока LS (ось v), Ø8,7 под резьбу M10 пробки 32 (A-A)
COVER = dict(t=37.5, a=64.7, b=43.4, a2=29.6, b2=34.9, bv=48.5, bw=22.2)   # крышка 3: полуразмеры (v, w), скосы углов от (29,6; 43,4) до (64,7; 34,9)
HOUS = dict(R=30.1, R2=28.5, u2=-49.0, Ri=21.5, Rb=25.6, ub=-22.0, end=-158.8, bot=-138.0)   # корпус пружины (B-B, C-C)
SPCH = dict(R=26.0, u1=27.5)                                   # расточка под пружину в корпусе клапана
STOP = dict(R=13.0, u0=-76.5, r=10.5, u1=-63.0)                # упор хода золотника
SPRING = dict(D=39.8, d=6.5, u=(-138.0, 24.0), n=17)           # пружина золотника 702-21-26141 (стр. 229: Ø40, 155 мм; на разрезе 162)
PLATE15 = dict(a=94.0, b=37.8, t=19.3, bv=35.1)                # планки 15 702-13-41320 (вид Z), болты 16 M12
FOOT = dict(u=(26.3, 264.2), w=(34.7, 214.6), h=20.2)          # 4 лапы 40 × 40 (виды A, B, Z и слева): центры
MOUNT = [(FOOT["u"][0], FOOT["w"][0]), (FOOT["u"][0], FOOT["w"][1]), (FOOT["u"][1], FOOT["w"][1])]     # M12 в трёх лапах (рис. 360)
FACE = 0.0                                                     # привалочная плоскость портов C / E / F / D / G
# площадка портов в плане (u, w) — вид спереди стр. 227
PLAT = [(-1.0, 62.5), (68.0, 62.5), (76.0, 58.8), (85.0, 55.3), (95.0, 53.0), (105.0, 52.3), (115.0, 53.0), (128.0, 56.8), (145.0, 64.0), (162.0, 71.5), (168.0, 76.0), (173.0, 83.0),
        (178.0, 87.0), (186.0, 89.0), (194.0, 87.5), (201.0, 83.0), (209.0, 78.8), (236.0, 78.8), (244.0, 84.0), (247.3, 96.0), (247.3, 128.0), (244.0, 139.0), (237.0, 146.5),
        (234.3, 154.0), (235.5, 162.0), (241.0, 168.5), (245.5, 175.0), (247.0, 183.0), (247.0, 217.0), (245.0, 225.0), (239.5, 231.0), (215.5, 246.5), (211.0, 248.5),
        (170.0, 248.5), (165.0, 246.0), (143.0, 232.5), (133.0, 228.6), (126.0, 228.0), (118.0, 229.0), (110.0, 233.5), (101.0, 240.3), (75.0, 247.5), (60.0, 250.3),
        (45.0, 248.0), (20.0, 240.5), (13.5, 235.5), (11.0, 228.0), (11.0, 196.0), (8.5, 189.5), (3.0, 186.6), (-1.0, 186.6)]
# площадка портов A / B в плане (u, |v − AX v|) — вид сверху стр. 227, симметрична
PADAB = [(6.0, 0.0), (17.0, 44.0), (21.0, 52.0), (27.0, 57.5), (34.0, 59.7), (76.5, 59.7), (84.5, 56.5), (89.0, 50.0), (93.0, 43.5), (99.0, 41.0), (122.0, 41.0), (128.0, 44.0), (134.0, 52.5),
         (141.0, 57.5), (149.0, 59.7), (188.0, 59.7), (195.0, 57.0), (200.0, 51.0), (204.0, 42.0), (213.0, 0.0)]
# место на машине
X_AB = BR3["hv"][0][0] / 1000.0 - FOOT["w"][0] / 1000.0        # грань портов A / B (w = 0)
Y_U0 = -BR3["hv"][0][1] / 1000.0 - FOOT["u"][0] / 1000.0       # торец u = 0 (крышка 3 — впереди)
Z_TOP = BR3["y"] / 1000.0 + VB / 1000.0                        # грань C / E (v = 0); лапы — на верху консоли
EU, EV, EW = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, -1.0]), np.array([1.0, 0.0, 0.0])
O = np.array([X_AB, Y_U0, Z_TOP])
assert abs((BR3["hv"][1][0] - BR3["hv"][0][0]) - (FOOT["w"][1] - FOOT["w"][0])) < 0.2 and abs((BR3["hv"][1][1] - BR3["hv"][2][1]) - (FOOT["u"][1] - FOOT["u"][0])) < 0.2, "отверстия консоли бака не по лапам клапана"


def W(u, v, w):
    """Локальные мм → мир, м."""
    return O + (u * EU + v * EV + w * EW) / 1000.0


def rbox(x, y, z, lo, hi, r):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    h = [(b - a) / 2 - r for a, b in zip(lo, hi)]
    qx, qy, qz = np.abs(x - c[0]) - h[0], np.abs(y - c[1]) - h[1], np.abs(z - c[2]) - h[2]
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r


def cyl_u(u, v, w, vc, wc, R, u0, u1):
    return np.maximum(np.hypot(v - vc, w - wc) - R, np.maximum(u0 - u, u - u1))


def cyl_v(u, v, w, uc, wc, R, v0, v1):
    return np.maximum(np.hypot(u - uc, w - wc) - R, np.maximum(v0 - v, v - v1))


def cyl_w(u, v, w, uc, vc, R, w0, w1):
    return np.maximum(np.hypot(u - uc, v - vc) - R, np.maximum(w0 - w, w - w1))


def _capsule(u, v, w, a0, a1, R):
    """Капсула (цилиндр со сферическими концами) от a0 до a1 (u, v, w мм)."""
    P = np.stack([u, v, w], 1)
    A, B = np.asarray(a0, float), np.asarray(a1, float)
    ab = B - A
    t = np.clip(((P - A) @ ab) / (ab @ ab), 0.0, 1.0)
    return np.linalg.norm(P - (A + t[:, None] * ab), axis=1) - R


def body_field(P):
    """Литьё корпуса с литыми полостями (P: (u, w, v) мм, правая тройка). Расточки, резьбы и плоскости — body_cuts()."""
    u, w, v = P[:, 0], P[:, 1], P[:, 2]
    Q = np.stack([u, w], 1); a = np.abs(v - AX[0])
    ex = SD.extrude
    core = rbox(u, w, v, (-1.5, 19.5, 35.0), (L + 1.5, 213.0, V_BACK), 6.0)
    ends = np.minimum(rbox(u, w, v, (196.0, 3.5, 35.0), (L + 1.5, 62.0, V_BACK), 6.0), rbox(u, w, v, (196.0, 160.0, 35.0), (L + 1.5, 233.6, V_BACK), 8.0))
    low = ex(SD.poly2d(Q, [(-1.5, 200.0), (L + 1.5, 200.0), (L + 1.5, 233.6), (284.0, 233.6), (211.0, WB), (-1.5, WB)]), v, 49.5, V_BACK, 6.0)      # низ со скосом (вид спереди, B-B)
    low = np.minimum(low, rbox(u, w, v, (62.0, 200.0, 25.0), (171.0, WB, 70.0), 6.0))                                                  # ступень под площадкой (вид снизу)
    plat = ex(SD.poly2d(Q, PLAT), v, -1.5, 60.0, 0.0)
    pq = [(x, y) for x, y in PADAB] + [(x, -y) for x, y in PADAB[-2:0:-1]]
    pad = ex(SD.poly2d(np.stack([u, v - AX[0]], 1), pq), w, -1.5, 42.0, 0.0)
    web = rbox(u, w, v, (5.6, 19.5, 35.0), (40.0, 80.0, V_BACK), 6.0)
    back = rbox(u, w, v, (-1.5, 60.0, 100.0), (43.0, 188.0, 152.6), 11.0)                                                                # утолщение под крышкой 3 (C-C)
    d = SD.smin(core, ends, 8.0); d = SD.smin(d, low, 8.0); d = SD.smin(d, web, 6.0); d = SD.smin(d, back, 10.0)
    d = SD.smin(d, plat, 7.0); d = SD.smin(d, pad, 7.0)
    for fu in FOOT["u"]:
        for fw in FOOT["w"]:
            h = FOOT["h"]; d = SD.smin(d, rbox(u, w, v, (fu - h, fw - h, 120.0), (fu + h, fw + h, VB + 1.5), 4.0), 8.0)
    # правый торец: середина утоплена с боков (вид Z: v 55…124 между w 62 и 165), переход R 14
    d = SD.smax(d, -np.maximum(np.maximum(284.0 - u, np.abs(w - 113.5) - 51.0), 34.8 - np.abs(v - 89.5)), 16.0)
    d = SD.smax(d, -np.maximum(247.5 - u, v - 35.0), 6.0)                                                                                # за площадкой портов грань на v 35 (C-C)
    d = SD.smax(d, -np.maximum(np.maximum(u - 5.6, w - 52.0), -np.minimum(u + 40.0, w + 40.0)), 9.0)                                     # левый торец выше площадки — на u 5,6
    # ---- литые полости (B-B; глубина по v — ОЦЕНКА, по каналам C-C)
    c = np.full(u.shape, 1e9)
    for g0, g1, r in ((43.5, 65.5, 26.0), (82.5, 128.0, 26.0), (154.5, 176.5, 26.0), (202.5, 239.5, 26.0)):                              # кольцевые камеры золотника
        c = np.minimum(c, _rcyl(u - (g0 + g1) / 2, np.hypot(v - AX[0], w - AX[1]), (g1 - g0) / 2, r, 5.0))
    for uc, _ in PORT_AB.values():                                                                                                        # A / B: карман Ø40 у грани, канал Ø22
        c = SD.smin(c, _rcyl(w - 14.0, np.hypot(u - uc, v - AX[0]), 4.2, 20.0, 3.5), 2.0)
        c = SD.smin(c, np.maximum(np.hypot(u - uc, v - AX[0]) - 11.0, np.maximum(10.0 - w, w - AX[1])), 4.0)
    c = SD.smin(c, np.maximum(np.hypot(w - CHK[1], v - CHK[0]) - 11.0, np.maximum(54.0 - u, u - 137.5)), 4.0)                             # A → обратный клапан
    c = SD.smin(c, np.maximum(np.hypot(u - PORT_C[0], w - PORT_C[1]) - 22.4, np.maximum(4.0 - v, v - AX[0])), 4.0)                        # C
    pock = ex(SD.poly2d(Q, [(202.5, 118.0), (239.5, 118.0), (240.0, 143.0), (260.5, 167.0), (260.5, 212.5), (241.5, 212.5), (241.5, 167.0), (212.0, 139.0), (202.5, 137.0)]), v, 73.0, 105.6, 5.0)
    gal = np.minimum(rbox(u, w, v, (103.0, 167.0, 71.0), (124.0, 231.0, 107.6), 6.0), rbox(u, w, v, (112.0, 214.0, 75.0), (190.0, 231.0, 103.6), 6.0))
    gal = SD.smin(gal, ex(SD.poly2d(Q, [(168.5, 175.0), (216.0, 175.0), (216.0, 200.0), (199.0, 221.5), (185.0, 231.0), (168.5, 231.0)]), v, 71.0, 107.6, 6.0), 5.0)
    gal = SD.smin(gal, rbox(u, w, v, (205.0, 175.5, 77.0), (238.0, 198.5, 101.6), 6.0), 5.0)
    c = np.minimum(c, SD.smin(pock, gal, 5.0))
    c = SD.smin(c, np.maximum(np.hypot(u - PORT_E[0], w - PORT_E[1]) - 17.0, np.maximum(4.0 - v, v - 85.0)), 4.0)                         # E → нижняя полость
    c = SD.smin(c, np.maximum(np.hypot(u - PORT_F[0], w - PORT_F[1]) - 14.0, np.maximum(4.0 - v, v - 80.0)), 4.0)                         # F → камера разгрузочного клапана
    c = np.minimum(c, _rcyl(u - 46.0, np.hypot(v - RLF[0], w - RLF[1]), 32.0, 25.4, 6.0))                                                 # камера разгрузочного клапана u 14…78
    c = SD.smin(c, _rcyl(u - 31.0, np.hypot(v - RLF[0], w - RLF[1]), 5.0, 29.0, 3.0), 2.0)
    # каналы портов — насквозь до грани (на 1 мм уже расточки): иначе полости — отдельные внутренние оболочки, и отливка берёт только наружную
    for uc, vc in PORT_AB.values():
        c = np.minimum(c, np.maximum(np.hypot(u - uc, v - vc) - 16.0, np.maximum(-9.0 - w, w - 14.0)))
    for uc, wc, rc, v1 in ((PORT_C[0], PORT_C[1], 21.0, 20.0), (PORT_E[0], PORT_E[1], 16.0, 20.0), (PORT_F[0], PORT_F[1], 13.0, 20.0), (PORT_D[0], PORT_D[1], 7.0, 75.0)):
        c = np.minimum(c, np.maximum(np.hypot(u - uc, w - wc) - rc, np.maximum(-9.0 - v, v - v1)))
    return SD.smax(d, -c, 1.5)


def _rcyl(t, rr, h, R, q):
    """Цилиндр полудлины h и радиуса R со скруглением q (t — вдоль оси от середины, rr — радиус)."""
    x, y = np.abs(t) - h + q, rr - R + q
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - q


def body_cuts():
    """Обработка: плоскости, расточки, резьбы — для SD.cut_manifold в осях сетки (u, w, v), мм."""
    U, Wd, Vd = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    B = [((-9.0, 40.0, -9.0), (0.0, 262.0, 170.0)), ((L, -9.0, -9.0), (L + 9.0, 262.0, 170.0)), ((-9.0, 40.0, -9.0), (262.0, 262.0, 0.0)), ((-9.0, -9.0, 20.0), (230.0, 0.0, 170.0)),
         ((-9.0, -9.0, VB), (L + 9.0, 262.0, VB + 9.0))]
    c = lambda uu, ww, vv, a, r, dp: ((uu, ww, vv), a, r, dp)
    av, aw = AX
    R = lambda q, u0, r, dp: c(u0, q[1], q[0], U, r, dp)
    E = lambda q, dp, r: c(L, q[1], q[0], (-1, 0, 0), r, dp)
    H = [R(AX, 0.0, R_SP, L), R(AX, 0.0, SPCH["R"], SPCH["u1"]), R(AX, 0.0, 29.0, 5.8), E(AX, 26.0, 20.6), E(AX, 3.2, 23.4)]
    H += [E(CHK, 153.0, 15.0), E(CHK, 162.5, 12.5), E(CHK, 49.0, 18.0), E(PLG3, 64.0, 20.0)]
    H += [R(RLF, 0.0, 25.2, 20.0), R(RLF, 0.0, 28.6, 3.0), R(RLF, 70.0, 18.6, 40.0), R(ORF, 0.0, 5.4, 108.0), R(ORF, 0.0, 7.2, 1.7)]
    for uc, vc in PORT_AB.values():
        H.append(c(uc, 0.0, vc, Wd, 17.0, 13.0))
        H += [c(uc + i * CODE61_20[0] / 2, 0.0, vc + k * CODE61_20[1] / 2, Wd, 5.1, 24.0) for i in (-1, 1) for k in (-1, 1)]
    H.append(c(PORT_C[0], PORT_C[1], 0.0, Vd, PORT_C[2] / 2, 12.0))
    H += [c(PORT_C[0] + i * CODE61_20[1] / 2, PORT_C[1] + k * CODE61_20[0] / 2, 0.0, Vd, 5.1, 24.0) for i in (-1, 1) for k in (-1, 1)]
    for (uc, wc, dia, s1, s2, thr), dp in ((PORT_E, 12.0), (PORT_F, 12.0), (PORT_D, 70.0)):
        H.append(c(uc, wc, 0.0, Vd, dia / 2, dp))
        H += [c(uc + i * s1 / 2, wc + k * s2 / 2, 0.0, Vd, 0.425 * thr, 24.0 if thr > 10 else 19.0) for i in (-1, 1) for k in (-1, 1)]
    H += [c(LS[0], aw, 0.0, Vd, 7.2, 72.0), c(LS[0], aw, 0.0, Vd, 7.9, 15.0), c(LS[0], LS[1], 0.0, Vd, 7.9, 23.0)]
    d = np.array([0.0, ORF[1] - LS[1], ORF[0] - 22.0]); H.append(((LS[0], LS[1], 22.0), tuple(d / np.linalg.norm(d)), 3.0, float(np.linalg.norm(d))))      # канал LS к сверлению дросселя (A-A)
    H += [c(0.0, aw + k * COVER["bw"], av + i * COVER["bv"], U, 7.75, 32.0) for i in (-1, 1) for k in (-1, 1)]
    H += [c(L, q[1], av + i * PLATE15["bv"], (-1, 0, 0), 5.1, 26.0) for q in (CHK, PLG3) for i in (-1, 1)]
    H += [c(uc, wc, VB, (0, 0, -1), 5.1, 22.0) for uc, wc in MOUNT]
    # чистовые проходы поверх литья: пояса между камерами шире расточки (B-B: u 65,5…68, 128…131, 145…184, 200…203)
    return B + H


def body_sdf(u, w, v):
    """Поле готового корпуса (литьё минус обработка), мм — для проверки полостей и герметичности (qa/valve_seal_genus.py)."""
    P = np.stack([u, w, v], 1).astype(float); d = body_field(P)
    for h in body_cuts():
        if len(h) == 2:
            lo, hi = np.array(h[0], float), np.array(h[1], float); c = np.abs(P - (lo + hi) / 2) - (hi - lo) / 2; d = np.maximum(d, -c.max(1)); continue
        p, a = np.array(h[0], float), np.array(h[1], float); a = a / np.linalg.norm(a); t = (P - p) @ a
        d = np.maximum(d, -np.maximum(np.linalg.norm(P - p - t[:, None] * a, axis=1) - h[2], np.maximum(-1.0 - t, t - h[3])))
    return d


def env_world(Wp):
    """Огибающая клапана для монтажного листа (мир, м): корпус, крышка с корпусом пружины, разгрузочный клапан, блок LS со штуцерами,
    планки 15, пробка 4, головка 23."""
    Lc = (Wp - O) * 1000.0
    u, v, w = Lc @ EU, Lc @ EV, Lc @ EW
    d = rbox(u, v, w, (0.0, 0.0, 0.0), (L, VB, WB), 4.0)
    d = np.minimum(d, rbox(u, v, w, (-COVER["t"] - 17.0, AX[0] - COVER["a"], AX[1] - COVER["b"]), (0.0, AX[0] + COVER["a"], AX[1] + COVER["b"]), 4.0))
    d = np.minimum(d, cyl_u(u, v, w, AX[0], AX[1], HOUS["R"] + 1.0, HOUS["end"], 0.0))
    d = np.minimum(d, cyl_u(u, v, w, RLF[0], RLF[1], 32.0, -75.0, 0.0))
    d = np.minimum(d, rbox(u, v, w, (BLK31["u"][0], -52.5, BLK31["w"][0]), (BLK31["u"][1], 0.0, BLK31["w"][1]), 2.0))
    for wc in (CHK[1], PLG3[1]):
        d = np.minimum(d, rbox(u, v, w, (L, AX[0] - PLATE15["a"] / 2, wc - PLATE15["b"] / 2), (L + PLATE15["t"] + 11.5, AX[0] + PLATE15["a"] / 2, wc + PLATE15["b"] / 2), 2.0))
    d = np.minimum(d, cyl_u(u, v, w, AX[0], AX[1], 25.0, L, L + 14.5))
    d = np.minimum(d, rbox(u, v, w, (195.5, -23.0, 79.5), (247.5, 0.0, 144.5), 3.0))
    for uc, wc in MOUNT:                                               # болты крепления под листом кронштейна (лист 9 мм)
        d = np.minimum(d, cyl_v(u, v, w, uc, wc, 12.0, VB + 9.0, VB + 9.0 + 3.2 + 8.5))
    return d / 1000.0


# ================================================================ построение (Blender)
def build(coll, M):
    import bpy
    import bmesh
    from mathutils import Vector
    import hd785_eng_lib as EL
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    out = []
    RHO_ST, RHO_FE, RHO_RB = 7850.0, 7200.0, 1250.0
    BU = "plastic" if "plastic" in M else "rubber"
    V3 = lambda p: Vector(tuple(float(c) for c in p))

    def ob(fig, tag, pn, bm, mat, rho, sub=False):
        HW._fig(fig)
        nm = "hyd_dv_%s" % tag
        o = HF._obj(coll, M, nm, bm, mat, rho, True)
        o = HW._mark(o, nm, pn, o["mass"])
        o["sub"] = bool(sub)
        out.append(o)
        return o

    def axis_vec(axis):
        return {"u": EU, "v": EV, "w": EW}[axis[-1]] * (-1.0 if axis.startswith("-") else 1.0)

    def rev(c_u, c_v, c_w, axis, prof, nseg=64, closed=False, bm=None):
        """Тело вращения: ось вдоль axis ('u' / 'v' / 'w', знак — направление) через (u, v, w); prof [(t мм, ρ мм)]."""
        a = axis_vec(axis)
        r1 = EW if axis[-1] != "w" else EU
        return PP.loft(bm or bmesh.new(), W(c_u, c_v, c_w), a, r1, np.cross(a, r1), prof, nseg, closed)

    def revu(prof, q, nseg=64, closed=False, bm=None):
        """Тело вращения вокруг оси q = (v, w), параллельной u: prof [(u, ρ)] в координатах корпуса."""
        return rev(0.0, q[0], q[1], "u", prof, nseg, closed, bm)

    def oring(fig, tag, pn, c, axis, Rc, ra, rb):
        a = axis_vec(axis)
        r1 = EW if axis[-1] != "w" else EU
        r2 = np.cross(a, r1)
        C = W(*c)
        pts = [C + Rc / 1000.0 * (math.cos(t) * r1 + math.sin(t) * r2) for t in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
        return ob(fig, tag, pn, PP.sweep(bmesh.new(), pts, a, PP.ell_sec(ra, rb, 14), closed=True), "rubber", RHO_RB)

    def coil(q, Rm, r, u0, u1, n, m=12):
        """Пружина сжатия вокруг оси q: средний радиус Rm, пруток r, центры крайних витков u0 / u1; крайние витки поджаты."""
        P, T = [], np.linspace(0.0, 1.0, int(n * 30) + 1); e = 1.0 / n; p = 2.15 * r
        for t in T:
            k = t * n; x = u0 + p * k if k <= 1 else u1 - p * (n - k) if k >= n - 1 else u0 + p + (u1 - u0 - 2 * p) * (k - 1) / (n - 2)
            P.append(W(x, q[0] + Rm * math.cos(2 * math.pi * k), q[1] + Rm * math.sin(2 * math.pi * k)))
        return PP.sweep(bmesh.new(), P, EU, PP.circ_sec(r, m), closed=False)

    def bolt(fig, tag, pn, seat, axis, d, Lb):
        """Головка у seat (локальные мм), стержень — вдоль axis (в деталь)."""
        bm = bmesh.new()
        FST.bolt(bm, V3(W(*seat)), V3(-axis_vec(axis)), d / 1000.0, Lb / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def washer(fig, tag, pn, p0, axis, ri, ro, t):
        """Шайба от p0 (на поверхности детали) наружу — против axis (axis — в деталь)."""
        bm = bmesh.new()
        FST.ring_washer(bm, V3(W(*p0)), V3(-axis_vec(axis)), ri / 1000.0, ro / 1000.0, t / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def plug(fig, tag, pn, face, axis_out, d, Lt, AF, h):
        """Пробка с шестигранником: face — плоскость под головкой, резьба d × Lt внутрь, головка под ключ AF высотой h наружу."""
        bm = bmesh.new(); a = axis_vec(axis_out); f = W(*face)
        FST.stud(bm, V3(f - a * Lt / 1e3), V3(a), d / 1e3, (Lt - 0.02) / 1e3)
        FST.hex_body(bm, V3(f), V3(a), AF / 1.5e3, h / 1e3, chamfer_top=True, chamfer_bot=False)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def field_ob(fig, tag, pn, fn, lo, hi, step, mat="steel", rho=RHO_ST, sub=False):
        """Деталь по полю fn(u, w, v) мм в осях корпуса."""
        G = SD.Grid(O, Ew, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3); P = G.P * 1000.0
        return ob(fig, tag, pn, G.mesh(fn(P[:, 0], P[:, 1], P[:, 2]) / 1e3), mat, rho, sub)

    F7, F8, F9, F10 = "H0100-011007", "H0100-011008", "H0100-011009", "H0100-011010"
    Ew = np.stack([EU, EW, EV], 1)                                  # (u, w, v) — правая тройка
    # ------------------------------------------------------------ корпус 1: литьё полем расстояний, обработка резцами
    X, F = SD.cast_np(body_field, np.array((-6.0, -6.0, -6.0)) / 1e3, np.array((L + 6.0, WB + 6.0, VB + 6.0)) / 1e3, 1.2e-3, log="клапан 702-21-02700", ang=0)
    X, F, gen = SD.cut_manifold(X, F, [(np.array(h[0], float) / 1e3, np.array(h[1], float) / 1e3) if len(h) == 2 else
                                       (np.array(h[0], float) / 1e3, h[1]) + tuple(z / 1e3 for z in h[2:]) for h in body_cuts()], log="клапан 702-21-02700")
    X, F = SD.refine_cast(X, F, body_field, log="клапан 702-21-02700")
    me = bpy.data.meshes.new("dv"); me.from_pydata((X @ Ew.T + O).tolist(), [], F.tolist()); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    o = ob(F7, "body1", "702-21-02700", bm, "steel_light" if "steel_light" in M else "steel", RHO_FE)
    SD.field_normals(o.data, body_field, lambda A: (A - O) @ Ew, log="клапан"); o["genus"] = int(gen)
    # ------------------------------------------------------------ золотник 2 (B-B): шток Ø26, пояса Ø39,9 с 11 канавками, 3 окна-паза, глухое отверстие справа
    sp = [(-48.5, 0.0), (-48.5, 12.0), (-47.5, 13.0), (24.3, 13.0), (24.3, 19.95)]
    for k in range(11):
        g = 28.0 + 3.6 * k; sp += [(g, 19.95), (g, 19.1), (g + 0.9, 19.1), (g + 0.9, 19.95)]
    sp += [(82.5, 19.95), (84.0, 18.6), (84.0, 14.0), (85.0, 13.0), (127.0, 13.0), (128.0, 14.0), (128.0, 19.95), (154.0, 19.95), (154.0, 14.0), (155.0, 13.0), (212.5, 13.0),
           (213.5, 14.0), (213.5, 19.95), (235.0, 19.95), (235.0, 17.0), (253.0, 17.0), (253.0, 19.95)] + \
        [q for k in range(5) for q in ((255.0 + 3.6 * k, 19.95), (255.0 + 3.6 * k, 19.1), (255.9 + 3.6 * k, 19.1), (255.9 + 3.6 * k, 19.95))] + \
        [(273.0, 19.95), (274.0, 19.0), (274.0, 12.6), (244.0, 12.6), (236.7, 0.0)]
    bm = revu(sp, AX, 72)
    for u0, u1 in ((69.0, 84.0), (136.0, 154.0), (207.0, 225.0)):                        # пазы 12 мм насквозь по v
        r, n = 6.0, 12; ct = [(u1 - r + r * math.cos(t), r * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n)] + \
            [(u0 + r + r * math.cos(t), r * math.sin(t)) for t in np.linspace(math.pi / 2, 1.5 * math.pi, n)]
        c = bmesh.new(); A, B = ([c.verts.new(W(x, AX[0] + s * 26.0, AX[1] + y)) for x, y in ct] for s in (-1, 1)); c.faces.new(A); c.faces.new(B[::-1])
        for i in range(len(ct)):
            j = (i + 1) % len(ct); c.faces.new((A[i], B[i], B[j], A[j]))
        bmesh.ops.recalc_face_normals(c, faces=c.faces[:]); SD.bool_bm(bm, c); c.free()
    c = bmesh.new(); PP.loft(c, W(247.0, AX[0], AX[1]), EW, EU, np.cross(EW, EU), [(0.0, 0.0), (0.0, 1.0), (22.0, 1.0), (22.0, 0.0)], 12, False)          # дроссельное отверстие Ø2 (C-C)
    bmesh.ops.recalc_face_normals(c, faces=c.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); SD.bool_bm(bm, c); c.free()
    ob(F7, "spool2", "(702-21-02700)", bm, "steel", RHO_ST)
    ob(F7, "spring6", "702-21-26141", coil(AX, (SPRING["D"] - SPRING["d"]) / 2, SPRING["d"] / 2 - 0.03, SPRING["u"][0] + SPRING["d"] / 2, SPRING["u"][1] - SPRING["d"] / 2, SPRING["n"]), "steel", RHO_ST)

    # ------------------------------------------------------------ крышка 3 со стаканом пружины и упором
    def cover(u, w, v):
        a, b = np.abs(v - AX[0]), np.abs(w - AX[1]); r = np.hypot(a, b); C = COVER; H = HOUS
        n = np.array([C["b"] - C["b2"], C["a"] - C["a2"]]); n = n / np.hypot(*n)                                    # длинные кромки со скосом к углам
        pl = np.maximum(np.maximum(a - C["a"], b - C["b"]), (a - C["a"]) * n[0] + (b - C["b2"]) * n[1])
        d = SD.smax(pl, np.maximum(-C["t"] - u, u), 1.5)
        tube = np.maximum(np.where(u < H["u2"], r - H["R"], r - H["R2"]), np.maximum(H["end"] - u, u + 20.0))
        d = SD.smin(d, tube, 1.5)
        d = np.minimum(d, np.maximum(np.hypot(r - H["R"] + 1.0, u + 146.2) - 3.4, -r + 20.0))                        # валик у днища (B-B)
        cav = np.maximum(r - np.where(u < H["ub"], H["Ri"], H["Rb"]), np.maximum(H["bot"] - u, u - 1.0))
        d = np.maximum(d, -cav)
        S_ = STOP; rr = np.where(u < S_["u0"], S_["R"], S_["R"] - (u - S_["u0"]) * (S_["R"] - S_["r"]) / (S_["u1"] - S_["u0"]))
        d = np.minimum(d, np.maximum(r - rr, np.maximum(H["bot"] - 1.0 - u, u - S_["u1"])))
        for i in (-1, 1):
            for k in (-1, 1):
                d = np.maximum(d, -(np.hypot(v - AX[0] - i * C["bv"], w - AX[1] - k * C["bw"]) - 9.5))
        return np.maximum(d, -np.maximum(np.abs(r - 36.0) - 1.5, -2.0 - u))                                         # канавка кольца 9
    field_ob(F7, "cover3", "702-21-26380", cover, (HOUS["end"] - 1.5, AX[1] - 46.0, AX[0] - 67.0), (1.0, AX[1] + 46.0, AX[0] + 67.0), 0.7)
    oring(F7, "oring9", "07000-B2070", (-1.0, AX[0], AX[1]), "u", 36.0, 1.35, 1.0)
    for a in (-1, 1):
        for b in (-1, 1):
            p = (-COVER["t"], AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"])
            washer(F7, "swasher8", "01602-21854", p, "u", 9.25, 14.7, 4.5)
            bolt(F7, "bolt7", "01010-61865", (p[0] - 4.5, p[1], p[2]), "u", 18.0, 65.0)
    # ------------------------------------------------------------ пробка 4 с кольцом 5 (M42 × 1,5; 181–240 Н·м)
    bm = revu([(276.0, 0.0), (276.0, 18.5), (277.0, 19.0), (L, 19.0), (L, 24.0), (L + 0.6, 24.7), (L + 2.2, 24.7), (L + 2.2, 0.0)], AX, 64)
    FST.threaded_sleeve(bm, V3(W(276.5, *AX)), V3(EU), 0.0200, 0.042, 0.0015, 0.0185, external=True)
    FST.hex_body(bm, V3(W(L + 2.0, *AX)), V3(EU), 0.041 / 1.5, 0.012, chamfer_top=True, chamfer_bot=False)
    ob(F7, "plug4", "281-64-14450", bm, "steel", RHO_ST)
    oring(F7, "oring5", "07002-64234", (L - 1.55, AX[0], AX[1]), "u", 20.45, 1.35, 1.35)
    # ------------------------------------------------------------ обратный клапан: тарелка 10, пружина 11, пробка 12, кольца 13 / 14 (B-B)
    ob(F7, "poppet10", "702-13-46290", revu([(142.0, 0.0), (142.0, 6.8), (147.0, 12.45), (149.2, 14.85), (152.5, 14.85), (156.0, 9.5), (160.0, 7.0), (165.0, 6.2), (170.0, 7.0), (174.0, 9.5), (178.0, 14.85),
       (220.0, 14.85), (220.0, 11.6), (188.0, 11.6), (188.0, 0.0)], CHK, 64), "steel", RHO_ST)
    ob(F7, "spring11", "701-30-67130", coil(CHK, 10.0, 1.2, 189.25, 212.7, 7.5, 10), "steel", RHO_ST)
    bm = revu([(259.0, 0.0), (254.0, 5.0), (214.0, 5.0), (214.0, 11.2), (232.0, 11.2), (232.0, 14.7), (251.5, 14.7), (251.5, 17.8), (273.0, 17.8), (273.0, 15.2),
               (279.5, 15.2), (279.5, 17.8), (L - 0.8, 17.8), (L, 17.0), (L, 3.4), (285.0, 3.4), (282.0, 0.0)], CHK, 64)
    ob(F7, "plug12", "702-21-26390", bm, "steel", RHO_ST)
    oring(F7, "oring13", "07000-B3030", (274.8, *CHK), "u", 16.6, 1.65, 1.35)
    ob(F7, "backup14", "07001-03030", revu([(277.0, 15.25), (279.3, 15.25), (279.3, 17.9), (277.0, 17.9)], CHK, 64, True), BU, 1400.0)
    # пробка 20 (мануал «3») с кольцами 21 / 22
    ob(F7, "plug20", "702-13-41160", revu([(256.5, 0.0), (256.5, 11.0), (261.5, 11.0), (261.5, 19.0), (262.3, 19.8), (286.0, 19.8), (286.0, 17.1), (292.5, 17.1), (292.5, 19.8), (L - 0.8, 19.8), (L, 19.0), (L, 3.4), (285.0, 3.4), (282.0, 0.0)],
       PLG3, 64), "steel", RHO_ST)
    oring(F7, "oring21", "07000-B3034", (287.8, *PLG3), "u", 18.55, 1.65, 1.4)
    ob(F7, "backup22", "07001-03034", revu([(290.0, 17.15), (292.3, 17.15), (292.3, 19.9), (290.0, 19.9)], PLG3, 64, True), BU, 1400.0)
    # планки 15 ×2, болты 16 M12 × 40 (×4) с шайбами 17, болты 18 M8 × 30 (×2) с шайбами 19 — в пробки 12 / 20
    for i, wc in enumerate((CHK[1], PLG3[1])):
        def plate(u, w, v, wc=wc):
            d = rbox(u, v, w, (L, AX[0] - PLATE15["a"] / 2, wc - PLATE15["b"] / 2), (L + PLATE15["t"], AX[0] + PLATE15["a"] / 2, wc + PLATE15["b"] / 2), 1.2)
            for a, r in ((-PLATE15["bv"], 6.75), (0.0, 4.5), (PLATE15["bv"], 6.75)):
                d = np.maximum(d, r - np.hypot(v - AX[0] - a, w - wc))
            return d
        t = L + PLATE15["t"]
        field_ob(F7, "plate15_%d" % i, "702-13-41320", plate, (L - 1.0, wc - 21.0, AX[0] - 49.0), (t + 1.0, wc + 21.0, AX[0] + 49.0), 0.6)
        for a in (-1, 1):
            p = (t, AX[0] + a * PLATE15["bv"], wc)
            washer(F7, "swasher17", "01602-21236", p, "-u", 6.2, 10.6, 3.1)
            bolt(F7, "bolt16", "01010-81240", (t + 3.1, p[1], p[2]), "-u", 12.0, 40.0)
        washer(F7, "swasher19", "01602-20825", (t, AX[0], wc), "-u", 4.2, 7.3, 2.0)
        bolt(F7, "bolt18", "01010-80830", (t + 2.0, AX[0], wc), "-u", 8.0, 30.0)
    # ------------------------------------------------------------ порт D: глухая головка 23 с кольцом 24, разъёмные фланцы 25, болты 26, шайбы 27
    ud, wd = PORT_D[0], PORT_D[1]
    ob(F7, "head23", "07378-10600", rev(ud, FACE, wd, "-v", [(0.0, 0.0), (0.0, 12.3), (2.7, 12.3), (2.7, 16.0), (0.0, 16.0), (0.0, 18.4), (0.6, 19.05), (6.1, 19.05), (6.7, 18.4), (6.7, 0.0)], 64), "steel", RHO_ST)
    oring(F7, "oring24", "07000-B3025", (ud, FACE - 1.35, wd), "-v", 14.15, 1.8, 1.35)
    for i, hs in enumerate((-1, 1)):                  # половины фланца: стык поперёк w, болты вдоль w с шагом 47,6
        def flange(u, w, v, hs=hs):
            x, y, h = (u - ud) * hs, w - wd, -v; rr = np.hypot(x, y)
            pl = SD.poly2d(np.stack([x, y], 1), [(0.3, -32.5), (17.0, -32.5), (25.8, -22.0), (25.8, 22.0), (17.0, 32.5), (0.3, 32.5)])       # план половины со срезами углов (вид C)
            d = SD.smax(pl, np.maximum(0.5 - h, h - 15.0), 1.2)
            d = np.maximum(d, -np.maximum(rr - 19.4, h - 6.8)); d = np.maximum(d, 16.0 - rr)
            for b in (-1, 1):
                d = np.maximum(d, 4.5 - np.hypot(x - PORT_D[3] / 2, y - b * PORT_D[4] / 2))
            return d
        field_ob(F7, "sflange25_%d" % i, "07371-30638", flange, (ud - 27.0, wd - 34.0, -16.0), (ud + 27.0, wd + 34.0, 0.5), 0.5)
    for a in (-1, 1):
        for b in (-1, 1):
            p = (ud + a * PORT_D[3] / 2, FACE - 15.0, wd + b * PORT_D[4] / 2)
            washer(F7, "swasher27", "01602-20825", p, "v", 4.2, 7.3, 2.0)
            bolt(F7, "bolt26", "01010-80830", (p[0], p[1] - 2.0, p[2]), "v", 8.0, 30.0)
    # ------------------------------------------------------------ блок LS 31, штуцеры-дроссели 28 и H0100-011009 поз. 1, пробки 29 / 32, кольца B2018 ×4 на гранях блока
    B3 = BLK31; hb = B3["h"]

    def block(u, w, v):
        c = B3["cut"]; (u0, u1), (w0, w1) = B3["u"], B3["w"]
        d = SD.smax(SD.poly2d(np.stack([u, w], 1), [(u0, w0), (u1, w0), (u1, w1 - c), (u1 - c, w1), (u0 + c, w1), (u0, w1 - c)]), np.maximum(-hb - v, v), 1.0)
        for wc in (AX[1], LS[1]):
            r = np.hypot(u - LS[0], w - wc); d = np.maximum(d, -np.minimum(r - 8.3, np.maximum(r - 11.3, 2.0 - np.minimum(v + hb, -v))))    # проход штуцера и гнёзда колец
            d = np.maximum(d, -(np.hypot(np.maximum(r - 7.0, 0.0), v - V_LS) - 5.4))                                                 # кольцевая проточка против канала
        r = np.hypot(u - LS[0], v - V_LS)
        return np.maximum(d, -np.minimum(np.maximum(r - 4.35, w - LS[1]), np.maximum(r - 6.2, w - w0 - 1.6)))
    field_ob(F7, "block31", "702-21-26180", block, (B3["u"][0] - 1.0, B3["w"][0] - 1.0, -hb - 1.0), (B3["u"][1] + 1.0, B3["w"][1] + 1.0, 1.0), 0.5)

    def fitting(fig, tag, pn, wc, blind):
        """Штуцер-дроссель: резьба M16 × 1,5 в корпусе, шейка с проточкой против канала блока, шестигранник 27 над блоком; дроссель Ø2."""
        t = lambda v: 14.8 - v                                                     # от внутреннего торца наружу (−v); размеры — разрез A-A
        ot = [(0.0, 6.4), (0.6, 7.0), (t(0.5), 7.0), (t(0.5), 7.9), (t(-hb), 7.9), (t(-hb), 12.6), (t(-hb) + 3.0, 12.6)]
        noz = [(t(-8.0), 6.2), (t(-8.0), 5.0), (t(2.0), 5.0), (t(4.2), 1.0), (t(11.5), 1.0), (t(11.5), 5.5), (0.0, 5.5)]
        if blind:                                                                  # сверху завальцован (B 28): полость v −25…−8
            bm = rev(LS[0], 14.8, wc, "-v", [(t(-25.0), 0.0), (t(-25.0), 6.2)] + noz + ot + [(t(-hb) + 3.0, 0.0)], 40)
            FST.hex_body(bm, V3(W(LS[0], -25.28, wc)), V3(-EV), 0.018, 0.0200, chamfer_top=True, chamfer_bot=False)
        else:                                                                      # сквозной, сверху резьба M14 под пробку 29
            e = t(-45.5); bm = rev(LS[0], 14.8, wc, "-v", ot + [(e - 0.1, 12.6), (e - 0.1, 7.7), (e - 1.6, 7.7), (e - 1.6, 6.05), (t(-24.0), 6.05)] + noz, 40, True)
            FST.hex_body(bm, V3(W(LS[0], -hb - 0.02, wc)), V3(-EV), 0.018, 0.0231, chamfer_top=True, chamfer_bot=False, bore=0.0122)
        FST.threaded_sleeve(bm, V3(W(LS[0], 14.0, wc)), V3(-EV), 0.0132, 0.016, 0.0015, 0.0066, external=True)
        c = bmesh.new(); PP.loft(c, W(LS[0], V_LS, wc - 9.0), EW, EU, np.cross(EW, EU), [(0.0, 0.0), (0.0, 2.7), (18.0, 2.7), (18.0, 0.0)], 20, False)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(c, faces=c.faces[:]); SD.bool_bm(bm, c); c.free()
        ob(fig, tag, pn, bm, "steel", RHO_ST)
    fitting(F7, "orifice28", "702-21-26151", AX[1], True)
    fitting(F9, "orifice1", "702-21-26162", LS[1], False)
    for i, (wc, v0) in enumerate(((AX[1], -1.0), (AX[1], -hb + 1.0), (LS[1], -1.0), (LS[1], -hb + 1.0))):
        oring(F9, "oring2_%d" % i, "07000-B2018", (LS[0], v0, wc), "v", 9.8, 1.35, 0.98)
    plug(F7, "plug29", "07040-11409", (LS[0], -45.5, LS[1]), "-v", 14.0, 11.0, 22.0, 6.5)
    oring(F7, "oring30", "07002-61423", (LS[0], -44.75, LS[1]), "-v", 6.85, 0.75, 0.7)
    plug(F7, "plug32", "07040-11007", (LS[0], V_LS, B3["w"][0]), "-w", 10.0, 9.5, 17.0, 5.0)
    oring(F7, "oring33", "07002-61023", (LS[0], V_LS, B3["w"][0] + 0.75), "w", 5.45, 0.75, 0.7)
    # ------------------------------------------------------------ разгрузочный клапан 709-10-56500 (B-B): корпус; внутренние детали — без своих номеров в каталоге
    bm = revu([(-48.0, 17.0), (-48.0, 20.0), (-28.5, 20.0), (-28.5, 26.4), (-5.0, 26.4), (-5.0, 31.4), (0.0, 31.4), (0.0, 24.0), (4.0, 24.0), (20.0, 24.0), (22.0, 21.0), (80.0, 21.0), (84.0, 18.45), (92.0, 18.45), (92.0, 16.0), (98.5, 16.0),
               (98.5, 18.45), (101.5, 18.45), (102.0, 17.9), (102.0, 14.3), (26.0, 14.3), (26.0, 17.0)], RLF, 72, True)
    #                                                                                   6 окон слива Ø10 (u 66)
    for k in range(3):
        g = math.radians(60 * k + 30); a = math.cos(g) * EV + math.sin(g) * EW; b = np.cross(EU, a)
        q = bmesh.new(); PP.loft(q, W(66.0, *RLF) - a * 0.026, a, EU, np.cross(a, EU), [(0.0, 0.0), (0.0, 5.0), (52.0, 5.0), (52.0, 0.0)], 24, False)
        bmesh.ops.recalc_face_normals(q, faces=q.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); SD.bool_bm(bm, q); q.free(); EL.open_edges(bm)
    FST.hex_body(bm, V3(W(-49.0, *RLF)), V3(EU), 0.050 / 1.5, 0.0207, chamfer_top=False, chamfer_bot=True, bore=0.0171)
    FST.threaded_sleeve(bm, V3(W(4.2, *RLF)), V3(EU), 0.0155, 0.052, 0.0015, 0.0235, external=True)
    ob(F8, "relief1", "709-10-56500", bm, "steel", RHO_ST)
    pn = "(709-10-56500)"
    ob(F8, "relief_poppet", pn, revu([(102.0, 0.8), (102.0, 12.8), (99.8, 14.2), (99.0, 14.2), (80.0, 14.2), (42.5, 14.2), (42.5, 9.4), (78.0, 9.4), (78.0, 0.8)], RLF, 48, True), "steel", RHO_ST, True)
    ob(F8, "relief_spring", pn, coil(RLF, 7.8, 1.2, 43.5, 76.7, 10, 10), "steel", RHO_ST, True)
    ob(F8, "relief_seat", pn, revu([(26.2, 6.0), (26.2, 14.2), (42.0, 14.2), (42.0, 5.0), (33.0, 5.0), (31.0, 2.5), (29.0, 2.5)], RLF, 48, True), "steel", RHO_ST, True)
    ob(F8, "relief_pilot", pn, revu([(-18.0, 0.0), (-18.0, 2.2), (17.5, 2.2), (17.5, 5.6), (20.0, 5.6), (30.8, 0.8), (30.8, 0.0)], RLF, 32), "steel", RHO_ST, True)
    ob(F8, "relief_pilot_spring", pn, coil(RLF, 3.9, 0.85, -8.0, 16.6, 11, 8), "steel", RHO_ST, True)
    bm = revu([(-59.0, 6.9), (-59.0, 16.2), (-58.0, 16.9), (25.9, 16.9), (25.9, 6.2), (-9.5, 6.2), (-9.5, 6.9)], RLF, 48, True)          # втулка регулировочного винта
    ob(F8, "relief_sleeve", pn, bm, "steel", RHO_ST, True)
    bm = revu([(-73.0, 0.0), (-73.0, 5.4), (-71.5, 6.7), (-9.8, 6.7), (-9.8, 2.4), (-24.0, 2.4), (-24.0, 0.0)], RLF, 40)
    q = bmesh.new(); P8 = [q.verts.new(W(x, RLF[0] + y, RLF[1] + z)) for x in (-75.0, -70.5) for y in (-9.0, 9.0) for z in (-0.8, 0.8)]                    # шлиц 1,6 мм
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        q.faces.new([P8[k] for k in f])
    bmesh.ops.recalc_face_normals(q, faces=q.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); SD.bool_bm(bm, q); q.free()
    ob(F8, "relief_screw", pn, bm, "steel", RHO_ST, True)
    bm = bmesh.new(); FST.hex_body(bm, V3(W(-59.02, *RLF)), V3(-EU), 0.020 / 1.5, 0.0108, chamfer_top=True, chamfer_bot=True, bore=0.00675)
    ob(F8, "relief_locknut", pn, bm, "zinc", RHO_ST, True)
    oring(F8, "oring2", "07000-B3032", (93.9, *RLF), "u", 17.35, 1.65, 1.3)
    ob(F8, "backup3", "07001-03032", revu([(96.0, 16.05), (98.3, 16.05), (98.3, 18.5), (96.0, 18.5)], RLF, 64, True), BU, 1400.0)
    oring(F8, "oring4", "07002-65234", (1.5, *RLF), "u", 26.3, 1.35, 1.9)
    # ------------------------------------------------------------ пробка 07040-11209 с кольцом (H0100-011009): сверление LS → нижняя полость
    plug(F9, "plug3", "07040-11209", (0.0, *ORF), "-u", 12.0, 14.5, 19.0, 7.0)
    oring(F9, "oring4", "07002-61223", (0.85, *ORF), "u", 6.6, 0.8, 0.55)
    # ------------------------------------------------------------ крепление: болты M12 × 30 снизу через лист кронштейна, шайбы (H0100-011010)
    for uc, wc in MOUNT:
        washer(F10, "washer2", "01643-31232", (uc, VB + BR3["t"], wc), "-v", 6.5, 12.0, 3.2)   # под листом кронштейна (axis — в лист, вверх)
        bolt(F10, "bolt1", "01010-81230", (uc, VB + BR3["t"] + 3.2, wc), "-v", 12.0, 30.0)
    return out


def bracket_holes():
    """Проходные отверстия Ø13,5 под болты крепления в листе кронштейна бака: [(точка на верхней грани, ось вниз, r, глубина)] в мире, м."""
    return [(W(uc, VB, wc), np.array([0.0, 0.0, -1.0]), 0.00675, 0.012) for uc, wc in MOUNT]


def count_main(objs):
    return sum(1 for o in objs if not o.get("sub"))


CATALOG_QTY = 55 + 4 + 7 + 6    # H0100-011007 (33 строки, 55 шт.), 011008 (4), 011009 (7), 011010 (6) = 72


def seal_caps(u, v, w):
    """Заглушки штатных отверстий корпуса для проверки герметичности (мм, поле < 0 — заглушка): пластины 4 мм на торцах u = 0 / L
    (крышка 3, пробки 4 / 12 / 20, разгрузочный клапан, пробка дросселя), на грани портов C / E / F / D и блока LS (v = 0)
    и на грани A / B (w = 0) — только в пределах граней корпуса, наружный воздух вокруг остаётся связным."""
    inU, inV, inW = np.maximum(-u, u - L), np.maximum(-v, v - VB), np.maximum(-w, w - WB)
    d = np.full(u.shape, 1e9)
    d = np.minimum(d, np.maximum(np.maximum(u - 1.0, -u - 3.0), np.maximum(inV, inW)))
    d = np.minimum(d, np.maximum(np.maximum(L - 1.0 - u, u - L - 3.0), np.maximum(inV, inW)))
    d = np.minimum(d, np.maximum(np.maximum(v - 0.5, -v - 3.0), np.maximum(inU, inW)))
    d = np.minimum(d, np.maximum(np.maximum(w - 0.5, -w - 3.0), np.maximum(inU, inV)))
    return d
