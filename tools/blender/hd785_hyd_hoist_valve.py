"""Komatsu HD785-7 — клапан подъёма кузова 701-37-27000 на верху гидробака: H0100-011003…006 (рис. 353–356).

Таблица — docs/measure/hyd_hoist_valve.md. Источники: мануал SRU05913-00 стр. 236 (PDF 236, 9JS07614: виды, Z, разрезы A-A и B-B, моменты),
стр. 237 (порты, пружины), рис. 353–356, 369, 370 (положение и сторона). Масштаб листа 1:6,5 (3,634 пкс/мм при 600 т/д): фланцы P, A, B, T — 1½" код 61
(35,7 × 69,9), пружины в сборе 61 / 45,2 / 60 / 86 мм. Прежние 1,68 пкс/мм при 300 т/д (24.12.2026) — на 8 % мало.

Оси клапана, мм: u — вдоль золотника от торца корпуса со стаканом 45420 (порт PA) к длинному стакану 45430; v — от грани портов P / A / B к плите бака;
w — поперёк от оси золотника к порту T и разгрузочному клапану. На машине (рис. 356): u — вперёд, v — вниз, w — наружу (левый борт).
Числа с листа записаны пикселями вырезок 600 т/д (функции U, WA, W1, V2, W3, UB, WB): вырезки A-A, виды сверху, сбоку, снизу — ×0,75; B-B и Z — ×1,1.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
from hd785_tanks import HT, HV  # noqa: E402

K, KB, AV = 2.7254, 3.997, 67.1                                   # пкс вырезки на мм; высота оси золотника над гранью портов
U = lambda x: (x - 383) / K
WA = lambda y: (329 - y) / K                                      # разрез A-A
W1 = lambda y: (y - 400) / K                                      # вид со стороны бака
V2 = lambda y: (630 - y) / K                                      # вид сбоку
W3 = lambda y: (440 - y) / K                                      # вид на порты
WF = 104.9                                                        # грань порта T
UB, WB = (lambda x: (x - 72.3) / 4.008), (lambda y: (y - 1040) / KB + WF)      # разрез B-B
L, JV, VT, VM = 266.0, 131.7, 202.2, 212.8                        # длина корпуса золотника; стык корпусов; верх корпуса 69131; подошвы лап
CK = -59.6                                                        # w оси обратного клапана и канала P
P_P, P_A, P_B, P_T = (50.5, -53.6), (135.4, -11.9), (211.3, -11.9), (59.5, 171.3)      # порты (u, w), T — (u, v)
C61 = (69.9, 35.7)                                                # 1½" код 61
C1, C2 = (35.9, -53.7), (59.7, 52.4)                              # проходы в корпус 69131: P → разгрузочный клапан, слив → T
DM = ((154.1, 4.4), (194.8, 4.4))                                 # два гнезда под кольца B3030 на стыке (вид со стороны бака, штрих): назначение НЕТ ДАННЫХ
RL = (174.5, 171.3)                                               # ось разгрузочного клапана (u, v)
EARS = [tuple(h) for h in HV["ears"]]                             # лапы: 3 болта в плиту бака
B14 = [(14.3, -90.6), (56.5, -17.2)]                              # болты 21 M14 × 95
B12 = [(120.3, -34.9), (228.2, -34.9), (19.8, 66.4), (131.4, 59.4), (217.6, 59.4)]      # болты 19 M12 × 90
F1_14, F1_12 = [(-87.8, 96.9), (-87.8, 45.1)], [(10.3, 116.4), (49.0, 43.3)]            # болты стакана 1 (w, v): 7 — M14, 6 — M12
F4 = [(-50.8, 100.9), (-69.1, 33.5), (25.5, 110.9), (39.3, 34.5), (-25.8, 22.0)]        # болты 13 стакана 4 (w, v)
SEAT = 198.4                                                      # цековка под шайбы болтов 19 / 21
EU, EV, EW = np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, -1.0]), np.array([1.0, 0.0, 0.0])      # оси клапана в осях Blender
O = np.array([HV["x0"], -HV["z0"], HT["y1"] + HV["top"] + VM]) / 1000.0
PA, PB = (-92.5, 26.4), (358.9, 17.2)                             # торцы портов управления (u, v), w = 0


def W(u, v, w):
    """Локальные мм → Blender, м."""
    return O + (u * EU + v * EV + w * EW) / 1000.0


def machine(u, v, w):
    """Локальные мм → оси машины (x влево, y вверх, z вперёд), м."""
    p = W(u, v, w)
    return (float(p[0]), float(p[2]), float(-p[1]))


def rbox(u, w, v, lo, hi, r):
    q = [np.abs(a - (l + h) / 2) - ((h - l) / 2 - r) for a, l, h in zip((u, w, v), lo, hi)]
    return np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def cu(u, w, v, wc, vc, R, a, b):
    return np.maximum(np.hypot(w - wc, v - vc) - R, np.maximum(a - u, u - b))


def cw(u, w, v, uc, vc, R, a, b):
    return np.maximum(np.hypot(u - uc, v - vc) - R, np.maximum(a - w, w - b))


def cv(u, w, v, uc, wc, R, a, b):
    return np.maximum(np.hypot(u - uc, w - wc) - R, np.maximum(a - v, v - b))


def rcyl(t, rr, h, R, q):
    x, y = np.abs(t) - h + q, rr - R + q
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - q


def capsule(P, a, b, R):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * d), axis=1) - R


OUT_A = [(383, 600), (460, 600), (512, 573), (735, 573), (758, 599), (955, 599), (975, 586), (1108, 586), (1108, 105), (910, 105), (897, 130), (725, 130), (645, 108), (620, 103), (432, 103),
         (398, 125), (390, 162), (383, 162)]                      # корпус золотника в плане, A-A
PAD = [(383, 710), (612, 710), (655, 684), (705, 697), (740, 690), (748, 660), (749, 625), (770, 610), (1025, 610), (1051, 585), (1051, 362), (1025, 336), (612, 336), (584, 362), (584, 405),
       (560, 433), (440, 433), (395, 470), (383, 500)]            # площадка портов
GAL = [(481, 290), (481, 240), (492, 205), (515, 175), (545, 160), (590, 157), (660, 168), (730, 181), (990, 181), (1025, 190), (1050, 215), (1062, 250), (1062, 290), (1010, 290), (1010, 245),
       (1003, 227), (985, 218), (705, 218), (692, 225), (687, 245), (687, 290), (628, 290), (628, 245), (620, 225), (600, 216), (545, 216), (525, 222), (513, 240), (513, 290)]      # канал слива
GRV = [(453, 513, 25.0), (540, 604, 26.4), (637, 687, 26.0), (714, 783, 25.7), (808, 851, 25.7), (877, 981, 25.7), (1010, 1062, 26.0)]      # кольцевые камеры золотника
CP = SD.poly2d


def body_field(P):
    """Корпус золотника 1 (рис. 354): литьё с полостями; P: (u, w, v), мм."""
    u, w, v = P[:, 0], P[:, 1], P[:, 2]; Q = np.stack([u, w], 1); r = np.hypot(w, v - AV)
    d = SD.extrude(CP(Q, [(U(x) + (-1.5 if x == 383 else 1.5 if x == 1108 else 0), WA(y)) for x, y in OUT_A]), v, 22.0, JV + 1.5, 6.0)
    d = SD.smin(d, SD.extrude(CP(Q, [(U(x) + (-1.5 if x == 383 else 0), W3(y)) for x, y in PAD]), v, -1.5, 40.0, 0.0), 7.0)
    d = SD.smin(d, rbox(u, w, v, (222.0, -62.0, 12.8), (L + 1.5, 54.0, 50.0), 7.0), 8.0)
    d = SD.smax(d, -np.maximum(230.0 - u, 122.0 - v), 6.0)                                                                                    # срез у стыка справа (вид сбоку)
    c = np.full(u.shape, 1e9)
    for x0, x1, R in GRV:
        c = np.minimum(c, rcyl(u - (U(x0) + U(x1)) / 2, r, (U(x1) - U(x0)) / 2, R, 4.0))
    c = SD.smin(c, SD.extrude(CP(Q, [(U(x), WA(y)) for x, y in GAL]), v, AV - 16.0, AV + 16.0, 6.0), 3.0)                                      # слив: камеры 1, 3, 7 → T (глубина по v — ОЦЕНКА)
    c = SD.smin(c, cu(u, w, v, CK, AV, 14.4, -9.0, U(809.3)), 3.0)                                                                             # канал P вдоль корпуса
    for x0, x1 in ((543, 600), (809, 850)):                                                                                                 # P → камера 2; обратный клапан → камера 5
        c = SD.smin(c, rbox(u, w, v, (U(x0), CK, AV - 13.0), (U(x1), -8.0, AV + 13.0), 6.0), 3.0)
    c = SD.smin(c, rcyl(u - U(828), np.hypot(w - CK, v - AV), 9.4, 24.0, 4.0), 2.0)
    c = SD.smin(c, cv(u, w, v, *P_P, 19.0, -9.0, 60.0), 3.0)
    c = SD.smin(c, np.minimum(cv(u, w, v, *P_A, 17.5, -9.0, 32.0), capsule(P, (P_A[0], P_A[1], 24.0), (134.2, -6.0, 56.0), 11.3)), 3.0)
    c = SD.smin(c, np.minimum(cv(u, w, v, *P_B, 17.5, -9.0, 32.0), capsule(P, (P_B[0], P_B[1], 24.0), (204.0, -6.0, 56.0), 11.8)), 3.0)
    c = SD.smin(c, cv(u, w, v, C1[0], C1[1], 14.4, AV, JV + 9.0), 3.0)
    c = SD.smin(c, cv(u, w, v, C2[0], C2[1], 19.5, AV, JV + 9.0), 3.0)
    return SD.smax(d, -c, 1.5)


def body_cuts():
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); n = lambda a: tuple(-q for q in a); h = lambda u, w, v, a, r, dp, *ri: ((u, w, v), a, r, dp) + ri
    B = [((-9.0, -115.0, -9.0), (0.0, 100.0, 145.0)), ((L, -115.0, -9.0), (L + 9.0, 100.0, 145.0)), ((-9.0, -115.0, -9.0), (L + 9.0, 100.0, 0.0)), ((-9.0, -115.0, JV), (L + 9.0, 100.0, JV + 9.0))]
    H = [h(0, 0, AV, X, 20.05, L), h(0, 0, AV, X, 37.9, 4.2), h(L, 0, AV, n(X), 35.3, 11.2), h(0, CK, AV, X, 17.9, U(433)), h(L, CK, AV, n(X), 19.85, L - U(803))]
    H += [h(P_P[0] + i * C61[0] / 2, P_P[1] + k * C61[1] / 2, 0, Z, 5.1, 24.0) for i in (-1, 1) for k in (-1, 1)]
    H += [h(p[0] + i * C61[1] / 2, p[1] + k * C61[0] / 2, 0, Z, 5.1, 24.0) for p in (P_A, P_B) for i in (-1, 1) for k in (-1, 1)]
    H += [h(P_P[0], P_P[1], 0, Z, 20.0, 14.0)] + [h(p[0], p[1], 0, Z, 19.0, 13.63) for p in (P_A, P_B)]
    H += [h(0, w, v, X, 6.0, 26.0) for w, v in F1_14] + [h(0, w, v, X, 5.1, 26.0) for w, v in F1_12] + [h(L, w, v, n(X), 5.1, 24.0) for w, v in F4]
    H += [h(u, w, JV, n(Z), 6.0, 27.0) for u, w in B14] + [h(u, w, JV, n(Z), 5.1, 26.0) for u, w in B12]
    H += [h(*C1, JV, n(Z), 18.3, 12.0), h(*C2, JV, n(Z), 20.5, 12.0)] + [h(*q, JV, n(Z), 27.6, 2.7, 23.6) for q in (C1, C2)]
    H += [h(*q, JV, n(Z), 13.2, 24.0) for q in DM] + [h(*q, JV, n(Z), 18.6, 2.7, 14.6) for q in DM]
    H += [h(L, 49.2, AV, n(X), 8.0, 11.5), h(L, 49.2, AV, n(X), 7.2, L - U(1000))]                                                            # пробка 14 (PT 3/8) — технологическое сверление в канал слива
    return B + H


OUT_B = [(117, 1046), (117, 930), (97, 895), (97, 500), (63, 405), (63, 250), (72, 215), (92, 198), (130, 190), (152, 178), (160, 152), (271, 152), (272, 205), (290, 245), (545, 415), (575, 426),
         (740, 426), (785, 390), (940, 125), (987, 102), (1034, 152), (1041, 260), (1041, 500), (1001, 550), (1001, 850), (985, 900), (940, 945), (932, 970), (932, 1046)]      # корпус 69131 в плане, B-B
CHT = [(222, 1000), (222, 815), (240, 770), (275, 742), (311, 738), (490, 703), (870, 703), (888, 720), (888, 930), (872, 951), (668, 951), (655, 935), (655, 835), (640, 813), (600, 797),
       (570, 803), (470, 855), (430, 885), (405, 940), (403, 1000)]                                                                          # слив: вокруг разгрузочного клапана → T
P1 = [(216, 408), (312, 404), (489, 570), (540, 583), (826, 583)]; P1B = [(216, 437), (330, 437), (377, 463)]                                                                # P → разгрузочный клапан


def house_field(P):
    """Корпус 701-31-69131 (рис. 353): плита с тремя лапами, приливы над каналами; P: (u, w, v), мм."""
    u, w, v = P[:, 0], P[:, 1], P[:, 2]; Q = np.stack([u, w], 1)
    d = SD.extrude(CP(Q, [(UB(x), WB(y)) for x, y in OUT_B]), v, JV - 1.5, VT, 5.0)
    d = SD.smin(d, rcyl(w - 43.0, np.hypot(u - RL[0], v - RL[1]), 73.0, 39.3, 8.0), 4.0)
    d = SD.smin(d, rcyl(w - 73.0, np.hypot(u - P_T[0], v - P_T[1]), 43.0, 37.5, 12.0), 4.0)
    for a, b in EARS:
        d = SD.smin(d, cv(u, w, v, a, b, 13.7, JV - 1.5, VM + 1.5), 5.0)
    d = np.maximum(d, JV - 1.5 - v)
    c = SD.extrude(CP(Q, [(UB(x), WB(y)) for x, y in CHT]), v, P_T[1] - 20.5, P_T[1] + 20.5, 7.0)
    c = SD.smin(c, cw(u, w, v, *P_T, 22.0, 78.0, WF + 9.0), 3.0); c = SD.smin(c, cv(u, w, v, *C2, 20.2, JV - 9.0, P_T[1]), 3.0)
    k = np.minimum(cv(u, w, v, *C1, 18.0, JV - 9.0, P_T[1]), capsule(P, (*C1, P_T[1] - 2.0), (*C1, P_T[1] - 1.0), 17.0))
    for path in (P1, P1B):                                                                                                                  # у прохода канал шире: нижняя кромка на разрезе прямая
        q = [(UB(x), WB(y), P_T[1]) for x, y in path]
        for a, b in zip(q, q[1:]):
            k = SD.smin(k, capsule(P, a, b, 12.3), 2.0)
    c = np.minimum(np.minimum(c, k), cw(u, w, v, *RL, 15.0, WB(583), WF + 9.0))
    return SD.smax(d, -c, 1.5)


def house_cuts():
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); n = lambda a: tuple(-q for q in a); h = lambda u, w, v, a, r, dp, *ri: ((u, w, v), a, r, dp) + ri
    B = [((-20.0, -140.0, JV - 9.0), (260.0, 120.0, JV)), ((-20.0, -140.0, VM), (260.0, 120.0, VM + 9.0)), ((-20.0, WF, JV - 9.0), (260.0, WF + 15.0, VM + 9.0))]
    H = [h(RL[0], WF, RL[1], n(Y), 19.3, 102.4), h(RL[0], WF, RL[1], n(Y), 21.5, 40.0), h(RL[0], WF, RL[1], n(Y), 25.3, 22.8), h(RL[0], WF, RL[1], n(Y), 28.6, 3.0)]
    H += [h(P_T[0], WF, P_T[1], n(Y), 22.5, 14.0)] + [h(P_T[0] + i * C61[0] / 2, WF, P_T[1] + k * C61[1] / 2, n(Y), 5.1, 24.0) for i in (-1, 1) for k in (-1, 1)]
    H += [h(149.6, -62.0, RL[1], Y, 17.0, 13.6), h(149.6, -62.0, RL[1], Y, 13.2, 16.4), h(149.6, -62.0, RL[1], Y, 11.3, 52.0)]                 # пробка 6 (M24)
    H += [h(*q, VM + 6.0, n(Z), 17.0, VM + 6.0 - SEAT) for q in B14] + [h(*q, VM + 6.0, n(Z), 7.5, 95.0) for q in B14]
    H += [h(*q, VM + 6.0, n(Z), 15.0, VM + 6.0 - SEAT) for q in B12] + [h(*q, VM + 6.0, n(Z), 6.75, 95.0) for q in B12 + EARS]
    return B + H


def build(coll, M):
    """Клапан в сборе: 82 детали каталога рис. 353–356 + внутренние детали разгрузочного клапана (без своих номеров)."""
    import bpy
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_hyd_lib as H
    import hd785_wheel as HW
    out = []; ST, FE, RB = 7850.0, 7200.0, 1250.0; BU = "plastic" if "plastic" in M else "rubber"; CAST = "steel_light" if "steel_light" in M else "steel"
    F3, F4_, F5, F6 = "H0100-011003", "H0100-011004", "H0100-011005", "H0100-011006"
    V3 = lambda p: Vector(tuple(float(c) for c in p)); Ew = np.stack([EU, EW, EV], 1); CKQ, AX = (AV, CK), (AV, 0.0)

    def ob(fig, tag, pn, bm, mat, rho, sub=False):
        HW._fig(fig); nm = "hyd_hv_%s" % tag; o = HF._obj(coll, M, nm, bm, mat, rho, True); o = HW._mark(o, nm, pn, o["mass"]); o["sub"] = bool(sub); out.append(o); return o

    ax = lambda s: {"u": EU, "v": EV, "w": EW}[s[-1]] * (-1.0 if s[0] == "-" else 1.0)

    def rev(p, axis, prof, n=64, closed=False, bm=None):
        a = ax(axis); r1 = EW if axis[-1] != "w" else EU; return PP.loft(bm or bmesh.new(), W(*p), a, r1, np.cross(a, r1), prof, n, closed)
    revu = lambda prof, q, n=64, closed=False, bm=None: rev((0.0, q[0], q[1]), "u", prof, n, closed, bm)                                       # q = (v, w), prof [(u, ρ)]
    px = lambda prof: [(U(x), r) for x, r in prof]

    def oring(fig, tag, pn, c, axis, Rc, ra, rb):
        a = ax(axis); r1 = EW if axis[-1] != "w" else EU; r2 = np.cross(a, r1); C = W(*c)
        return ob(fig, tag, pn, PP.sweep(bmesh.new(), [C + Rc / 1e3 * (math.cos(t) * r1 + math.sin(t) * r2) for t in np.linspace(0, 2 * math.pi, 120, endpoint=False)], a, PP.ell_sec(ra, rb, 14), closed=True), "rubber", RB)

    def coil(q, Rm, r, u0, u1, n, m=12):
        """Пружина сжатия: u0 / u1 — торцы, крайние витки поджаты и подшлифованы не показаны."""
        u0, u1 = u0 + r, u1 - r; e = 2.15 * r; T = np.linspace(0, 1, int(n * 30) + 1); pts = []
        for t in T:
            k = t * n; x = u0 + e * k if k <= 1 else u1 - e * (n - k) if k >= n - 1 else u0 + e + (u1 - u0 - 2 * e) * (k - 1) / (n - 2)
            pts.append(W(x, q[0] + Rm * math.cos(2 * math.pi * k), q[1] + Rm * math.sin(2 * math.pi * k)))
        return PP.sweep(bmesh.new(), pts, EU, PP.circ_sec(r, m), closed=False)

    def bolt(fig, tag, pn, seat, axis, d, Lb):
        bm = bmesh.new(); FST.bolt(bm, V3(W(*seat)), V3(-ax(axis)), d / 1e3, Lb / 1e3); return ob(fig, tag, pn, bm, "zinc", ST)

    def socket(fig, tag, pn, seat, axis, d, Lb):
        """Винт с внутренним шестигранником 01252: головка 1,5 d × d."""
        bm = bmesh.new(); a = -ax(axis); s = W(*seat); FST.stud(bm, V3(s - a * Lb / 1e3), V3(a), d / 1e3, (Lb - 0.02) / 1e3); e = np.cross(a, EW if axis[-1] != "w" else EU); f = np.cross(a, e)
        q = bmesh.new(); PP.loft(q, s, a, e, f, [(0.0, 0.0), (0.0, 0.75 * d - 0.6), (0.6, 0.75 * d), (d - 0.8, 0.75 * d), (d, 0.75 * d - 0.8), (d, 0.0)], 40, False)
        c = bmesh.new(); hx = [(d * 0.43 / math.cos(math.pi / 6) * math.cos(math.pi / 3 * i), d * 0.43 / math.cos(math.pi / 6) * math.sin(math.pi / 3 * i)) for i in range(6)]
        lo, hi = ([c.verts.new(V3(s + a * t * d / 1e3 + (e * x + f * y) / 1e3)) for x, y in hx] for t in (0.5, 1.2)); c.faces.new(lo[::-1]); c.faces.new(hi); [c.faces.new((lo[i], lo[(i + 1) % 6], hi[(i + 1) % 6], hi[i])) for i in range(6)]
        for b in (q, c): bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        SD.bool_bm(q, c); c.free(); me = bpy.data.meshes.new("t"); q.to_mesh(me); q.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); return ob(fig, tag, pn, bm, "steel", ST)

    def washer(fig, tag, pn, p0, axis, ri, ro, t):
        bm = bmesh.new(); FST.ring_washer(bm, V3(W(*p0)), V3(-ax(axis)), ri / 1e3, ro / 1e3, t / 1e3); return ob(fig, tag, pn, bm, "zinc", ST)

    def plug(fig, tag, pn, face, out_, d, Lt, AF, hh):
        bm = bmesh.new(); a = ax(out_); f = W(*face); FST.stud(bm, V3(f - a * Lt / 1e3), V3(a), d / 1e3, (Lt - 0.02) / 1e3)
        FST.hex_body(bm, V3(f), V3(a), AF / 1.5e3, hh / 1e3, chamfer_top=True, chamfer_bot=False); return ob(fig, tag, pn, bm, "zinc", ST)

    def field_ob(fig, tag, pn, fn, lo, hi, step, mat="steel", rho=ST):
        G = SD.Grid(O, Ew, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3); P = G.P * 1e3; return ob(fig, tag, pn, G.mesh(fn(P[:, 0], P[:, 1], P[:, 2]) / 1e3), mat, rho)

    def cast(fig, tag, pn, field, cuts, lo, hi, step):
        X, F = SD.cast_np(field, np.array(lo) / 1e3, np.array(hi) / 1e3, step / 1e3, log=pn, ang=0)
        X, F, g = SD.cut_manifold(X, F, [(np.array(h[0], float) / 1e3, np.array(h[1], float) / 1e3) if len(h) == 2 else (np.array(h[0], float) / 1e3, h[1]) + tuple(z / 1e3 for z in h[2:]) for h in cuts], log=pn)
        X, F = SD.refine_cast(X, F, field, log=pn); me = bpy.data.meshes.new("c"); me.from_pydata((X @ Ew.T + O).tolist(), [], F.tolist()); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        o = ob(fig, tag, pn, bm, CAST, FE); SD.field_normals(o.data, field, lambda A: (A - O) @ Ew, log=pn); o["genus"] = int(g); return o

    def cut_m(bm, c):
        """Вычитание решателем MANIFOLD: EXACT рвал сетку на полярных торцах (24.12.2026: 12 / 26 / 25 незамкнутых рёбер)."""
        ms = []
        for b in (bm, c):
            bmesh.ops.triangulate(b, faces=b.faces[:]); me = bpy.data.meshes.new("t"); b.to_mesh(me); q = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(q); ms.append(q)
        m = ms[0].modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "MANIFOLD"; m.object = ms[1]
        new = bpy.data.meshes.new_from_object(ms[0].evaluated_get(bpy.context.evaluated_depsgraph_get())); v0 = bm.calc_volume(); bm.clear(); bm.from_mesh(new); v1 = bm.calc_volume()
        assert 0.5 * abs(v0) < abs(v1) < abs(v0), ("вырез не сработал", v0, v1)
        for q in ms: me = q.data; bpy.data.objects.remove(q, do_unlink=True); bpy.data.meshes.remove(me)
        bpy.data.meshes.remove(new)

    def sub(bm, *cs):
        for c in cs:
            bmesh.ops.recalc_face_normals(c, faces=c.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); cut_m(bm, c); c.free()
        return bm
    # ------------------------------------------------------------ корпуса
    cast(F4_, "body1", "(701-32-55000)", body_field, body_cuts(), (-6.0, -106.0, -6.0), (L + 6.0, 90.0, JV + 6.0), 1.2)
    cast(F3, "housing1", "701-31-69131", house_field, house_cuts(), (-9.0, -137.0, JV - 6.0), (249.0, WF + 8.0, VM + 6.0), 1.2)
    # ------------------------------------------------------------ золотник 2 (A-A): пояса Ø40 с канавками, шейки, конусы дросселирования, пазы на кромках
    R = 19.98; g5 = lambda x0, n: [q for k in range(n) for q in ((x0 + 11 * k, R), (x0 + 11 * k, R - 0.8), (x0 + 11 * k + 3, R - 0.8), (x0 + 11 * k + 3, R))]
    sp = [(410, 0.0), (408, 3.5), (343, 3.5), (343, R - 0.8), (346, R), (481, R), (489, R - 3), (525, 11.4), (546, 11.4), (549, 13), (549, R)] + [(560, R), (571, R), (571, 16), (583, 11.4), (597, 11.4), (603, 12), (634, R - 1), (637, R)] + g5(642, 5) + \
         [(704, R), (706, R), (714, 12.3), (782, 12.3), (788, R), (804, R)] + g5(810, 4) + [(858, R), (866, 12.3), (1000, 12.3), (1004, R)] + g5(1008, 3) + [(1142, R), (1145, R - 1), (1145, 3.1), (1088, 3.1), (1086, 0.0)]
    bm = revu(px(sp), AX, 72, False)
    cs = []
    for xa, xb in ((689, 704), (783, 804), (858, 877), (1002, 1012)):                                                                        # полукруглые дросселирующие пазы на кромках поясов
        for s in (-1, 1):
            c = bmesh.new(); xm = xb if xa in (689, 1002) and xa == 689 else (xa if xa in (858, 1002) else xb); PP.loft(c, W(U(xm), AV + s * 15.5, 0.0), EV * s, EU, np.cross(EV * s, EU), [(0.0, 0.0), (0.0, 4.4), (6.0, 4.4), (6.0, 0.0)], 20, False); cs.append(c)
    c = bmesh.new(); PP.loft(c, W(U(1118), AV, 12.0), EW, EU, np.cross(EW, EU), [(0.0, 0.0), (0.0, 2.8), (10.0, 2.8), (10.0, 0.0)], 20, False); cs.append(c)
    ob(F4_, "spool2", "(701-32-55000)", sub(bm, *cs), "steel", ST)
    ob(F4_, "pin3", "(701-32-55000)", rev((U(1118), AV, 12.2), "w", [(0.0, 0.0), (0.0, 2.3), (0.45, 2.75), (10.8, 2.75), (11.25, 2.3), (11.25, 0.0)], 28), "steel", ST)
    # ------------------------------------------------------------ правая сторона: стакан 4, втулка 5, пружины 7 / 9 / 10, тарелка 8, фланец 11
    P4 = [(470, 640), (470, 770), (500, 805), (735, 808), (748, 835), (780, 850), (812, 838), (832, 812), (985, 812), (1008, 755), (1008, 610), (925, 455), (890, 436), (640, 436), (622, 420), (605, 405), (577, 399), (545, 410), (530, 430), (510, 500)]
    q4 = [(-(x - 677) / KB, AV + (625 - y) / KB) for x, y in P4]

    def case4(u, w, v):
        r = np.hypot(w, v - AV); Q = np.stack([w, v], 1); e = U(1513)
        d = SD.smax(CP(Q, q4), np.maximum(L - u, u - (L + 19.8)), 2.0); d = SD.smin(d, np.maximum(r - 42.6, np.maximum(L + 8.0 - u, u - e)), 5.0)
        for a, b, x0 in ((42.7, 0.0, 1372), (-42.7, 0.0, 1372), (0.0, 42.7, 1422), (0.0, -42.7, 1422)):                                          # приливы под болты 14 / 15
            d = SD.smin(d, np.maximum(np.hypot(w - a, v - AV - b) - 9.2, np.maximum(U(x0) - u, u - e)), 6.0)
        d = SD.smin(d, SD.extrude(CP(np.stack([u, w], 1), [(L + 12.0, -66.0), (L + 30.0, -64.6), (337.0, -41.0), (337.0, -36.0), (L + 12.0, -36.0)]), v, 61.7, 72.5, 1.5), 4.0)      # ребро
        d = SD.smin(d, np.maximum(np.hypot(u - PB[0], w) - 11.9, np.maximum(PB[1] - v, v - 45.0)), 4.0)
        d = np.minimum(d, np.maximum(r - 32.2, np.maximum(L - 10.8 - u, u - L - 1.0)))
        d = np.maximum(d, u - e)                                                                                                            # сглаживание не выходит за торец
        R_ = np.select([u < U(1152), u < U(1263), u < U(1455)], [24.2, 21.8, 30.0], 32.6); d = np.maximum(d, -np.maximum(r - R_, u - e - 1.0))
        d = np.maximum(d, -np.maximum(np.hypot(u - PB[0], w) - 6.4, v - 45.0)); d = np.maximum(d, -np.maximum(np.hypot(u - PB[0], w) - 8.7 + np.maximum(v - PB[1], 0.0), v - PB[1] - 2.0))
        for a, b in F4:
            rr = np.hypot(w - a, v - b); d = np.maximum(d, -np.minimum(rr - 6.7, np.maximum(rr - 10.4, L + 16.6 - u)))
        for a, b, x0 in ((42.7, 0.0, 1383), (-42.7, 0.0, 1383), (0.0, 42.7, 1440), (0.0, -42.7, 1440)):
            d = np.maximum(d, -np.maximum(np.hypot(w - a, v - AV - b) - 3.45, U(x0) - u))
        return d
    field_ob(F4_, "case4", "701-32-45430", case4, (L - 12.0, -86.0, 8.0), (U(1513) + 1.0, 55.0, 126.0), 0.9, CAST, FE)
    bm = revu(px([(1082, 20.25), (1082, 23.9), (1150, 23.9), (1150, 10.0), (1146, 10.0), (1146, 20.25)]), AX, 64, True)
    c = bmesh.new(); vs = [c.verts.new(V3(W(U(x), AV + y, z))) for x in (1070, 1127) for y in (-3.0, 3.0) for z in (15.0, 26.0)]                 # паз под штифт 3 (рис. 354)
    [c.faces.new([vs[i] for i in f]) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    ob(F4_, "retainer5", "701-32-45460", sub(bm, c), "steel", ST)
    oring(F4_, "oring6", "07000-B2065", (L - 2.0, AV, 0.0), "u", 33.75, 1.5, 1.5)
    ob(F4_, "spring7", "701-32-45480", coil(AX, 17.1, 3.4, U(1150.3), U(1274.7), 5.5), "steel", ST)
    ob(F4_, "retainer8", "701-32-45570", revu(px([(1157, 3.0), (1157, 7.8), (1159, 8.4), (1275, 8.4), (1275, 21.2), (1287, 21.2), (1287, 29.4), (1308, 29.4), (1308, 26.7), (1298, 26.7), (1298, 18.2), (1288, 18.2), (1288, 3.0)]), AX, 64, True), "steel", ST)
    ob(F4_, "spring9", "701-32-45490", coil(AX, 14.1, 3.4, U(1288.3), U(1522), 9.0), "steel", ST)
    ob(F4_, "spring10", "701-32-45510", coil(AX, 22.4, 3.6, U(1298.3), U(1463), 5.5), "steel", ST)
    bm = revu(px([(1463, 18.4), (1463, 32.0), (1465, 32.5), (1472, 32.5), (1472, 29.7), (1484, 29.7), (1484, 32.5), (1513.2, 32.5), (1513.2, 51.4), (1515, 52.1), (1552, 52.1), (1555, 51.0), (1555, 6.3), (1522.2, 6.3), (1522.2, 18.4)]), AX, 72, True); cs = []
    for a, b in ((42.7, 0.0), (-42.7, 0.0), (0.0, 42.7), (0.0, -42.7)):
        c = bmesh.new(); PP.loft(c, W(U(1505), AV + b, a), EU, EW, np.cross(EU, EW), [(0.0, 0.0), (0.0, 4.5), (30.0, 4.5), (30.0, 0.0)], 24, False); cs.append(c)
    ob(F4_, "flange11", "701-32-45450", sub(bm, *cs), CAST, FE)
    oring(F4_, "oring12", "07000-B2060", (U(1478), AV, 0.0), "u", 31.15, 1.6, 1.42)
    for a, b in F4:
        socket(F4_, "sbolt13", "01252-61235", (L + 16.6, b, a), "-u", 12.0, 35.0)
    for a, b, pn, Lb, t in ((42.7, 0.0, "01016-50850", 50.0, "bolt14"), (-42.7, 0.0, "01016-50850", 50.0, "bolt14"), (0.0, 42.7, "01010-80830", 30.0, "bolt15"), (0.0, -42.7, "01010-80830", 30.0, "bolt15")):
        washer(F4_, "washer16", "01643-30823", (U(1555), AV + b, a), "-u", 4.3, 8.5, 1.6); bolt(F4_, t, pn, (U(1555) + 1.6, AV + b, a), "-u", 8.0, Lb)
    # ------------------------------------------------------------ левая сторона: стакан 1, тарелка 2, пружины 4 / 5
    P1_ = [(190, 505), (190, 740), (215, 777), (520, 795), (680, 795), (800, 785), (835, 772), (852, 745), (852, 622), (842, 610), (790, 610), (778, 590), (745, 530), (700, 480), (692, 440), (680, 405), (641, 383), (600, 398), (560, 440), (520, 455), (235, 455), (205, 475)]
    q1 = [((x - 600) / KB, AV + (632 - y) / KB) for x, y in P1_]

    def case1(u, w, v):
        r = np.hypot(w, v - AV); Q = np.stack([w, v], 1)
        d = SD.smax(CP(Q, q1), np.maximum(-24.6 - u, u), 2.0); d = SD.smin(d, SD.smax(r - 40.6, np.maximum(U(144) - u, u + 8.0), 3.0), 5.0); d = SD.smin(d, SD.smax(r - 21.0, np.maximum(U(69) - u, u - U(150)), 1.5), 3.0)
        d = SD.smin(d, SD.extrude(CP(np.stack([u, w], 1), [(-57.0, -39.0), (-22.0, -77.0), (-14.0, -77.0), (-14.0, -36.0), (-57.0, -36.0)]), v, AV - 7.6, AV + 7.6, 1.5), 4.0)
        d = SD.smin(d, np.maximum(np.maximum(np.hypot(u - PA[0], w) - 15.8, PA[1] - v), v - 60.0), 3.0)
        d = np.minimum(d, np.maximum(r - 34.7, np.maximum(-1.0 - u, u - 3.9)))
        R_ = np.where(u < U(171), 13.0, 32.7); d = np.maximum(d, -np.maximum(r - R_, U(101) - u)); d = np.maximum(d, -np.maximum(r - 6.4, u - U(110))); d = np.maximum(d, -np.maximum(np.maximum(r - 8.7 + np.maximum(u - U(69), 0.0), u - U(69) - 2.0), -1e9))
        a = np.hypot(u - PA[0], w); d = np.maximum(d, -np.maximum(a - 6.4, v - 62.0)); d = np.maximum(d, -np.maximum(a - 8.7 + np.maximum(v - PA[1], 0.0), v - PA[1] - 2.0))
        for q, rh, rc in ((F1_14, 7.6, 12.0), (F1_12, 6.7, 10.4)):
            for b, c in q:
                rr = np.hypot(w - b, v - c); d = np.maximum(d, -np.minimum(rr - rh, np.maximum(rr - rc, u + 19.3)))
        return d
    field_ob(F5, "case1", "701-32-45420", case1, (U(69) - 1.0, -105.0, 22.0), (5.0, 66.0, 132.0), 0.9, CAST, FE)
    ob(F5, "retainer2", "709-14-12570", revu(px([(133, 3.5), (133, 10.2), (135, 11.0), (305, 11.0), (305, 20.2), (336, 20.2), (336, 31.8), (342.6, 31.8), (342.6, 3.5)]), AX, 64, True), "steel", ST)
    oring(F5, "oring3", "07000-B2070", (1.9, AV, 0.0), "u", 36.28, 1.55, 1.5)
    ob(F5, "spring4", "701-32-45520", coil(AX, 14.7, 3.3, U(181.5), U(304.7), 5.5), "steel", ST)
    ob(F5, "spring5", "701-32-45530", coil(AX, 26.0, 4.4, U(171.3), U(335.7), 5.0), "steel", ST)
    for a, b in F1_12:
        socket(F5, "sbolt6", "01252-61240", (-19.3, b, a), "u", 12.0, 40.0)
    for a, b in F1_14:
        socket(F5, "sbolt7", "01252-61440", (-19.3, b, a), "u", 14.0, 40.0)
    # ------------------------------------------------------------ обратный клапан 8 с пружиной 9, седло-упор 10, пробки
    bm = revu(px([(798, 0.0), (798, 9.0), (803.05, 14.3), (817.7, 19.7), (931, 19.7), (931, 13.6), (865, 13.6), (865, 0.0)]), CKQ, 64); cs = []
    for k in range(4):                                                                                                                      # сверления в полость пружины
        t = math.pi / 4 + k * math.pi / 2; a = math.cos(t) * EV + math.sin(t) * EW; c = bmesh.new(); PP.loft(c, W(U(872), *CKQ) + a * 0.008, a, EU, np.cross(a, EU), [(0.0, 0.0), (0.0, 2.0), (16.0, 2.0), (16.0, 0.0)], 16, False); cs.append(c)
    ob(F5, "valve8", "701-33-31120", sub(bm, *cs), "steel", ST)
    ob(F5, "spring9", "701-33-31130", coil(CKQ, 11.8, 1.5, U(865.3), U(992.7), 7.0, 10), "steel", ST)
    ob(F5, "seat10", "701-33-31150", revu(px([(993, 0.0), (993, 13.6), (934, 13.6), (934, 19.7), (1072, 19.7), (1072, 17.0), (1085, 17.0), (1085, 19.7), (1105, 19.7), (1107.8, 18.9), (1107.8, 4.3), (1068, 4.3), (1062, 0.0)]), CKQ, 64), "steel", ST)
    oring(F5, "oring11", "07000-B3034", (U(1078.5), *CKQ), "u", 18.45, 1.75, 1.42)
    ob(F5, "plug12", "701-32-45540", revu(px([(424, 0.0), (418, 4.3), (383.2, 4.3), (383.2, 17.0), (386, 17.75), (403, 17.75), (403, 15.0), (416, 15.0), (416, 17.75), (433, 17.75), (433, 0.0)]), CKQ, 56), "steel", ST)
    oring(F5, "oring13", "07000-B3029", (U(409.5), *CKQ), "u", 16.45, 1.75, 1.42)
    bm = bmesh.new(); FST.stud(bm, V3(W(L - 10.8, AV, 49.2)), V3(EU), 0.0164, 0.0106, socket=0.007); ob(F5, "plug14", "07043-00312", bm, "steel", ST)
    plug(F5, "plug15", "07040-11409", (U(69), AV, 0.0), "-u", 14.0, 11.0, 22.0, 6.6); plug(F5, "plug15", "07040-11409", (U(1555), AV, 0.0), "u", 14.0, 11.0, 22.0, 6.6)
    oring(F5, "oring16", "07002-61423", (U(69) + 0.75, AV, 0.0), "u", 6.95, 0.72, 0.62); oring(F5, "oring16", "07002-61423", (U(1555) - 0.75, AV, 0.0), "u", 6.95, 0.72, 0.62)
    for q in (C1, C2):
        oring(F5, "oring17", "07000-B3048", (q[0], JV - 1.38, q[1]), "v", 25.6, 1.34, 1.85)
    for q in DM:
        oring(F5, "oring18", "07000-B3030", (q[0], JV - 1.38, q[1]), "v", 16.6, 1.34, 1.85)
    for q in B12:
        washer(F5, "washer20", "01643-31232", (q[0], SEAT, q[1]), "-v", 6.5, 12.0, 3.0); bolt(F5, "bolt19", "01010-81290", (q[0], SEAT + 3.0, q[1]), "-v", 12.0, 90.0)
    for q in B14:
        washer(F5, "washer22", "01643-31445", (q[0], SEAT, q[1]), "-v", 7.5, 14.0, 3.5); bolt(F5, "bolt21", "01010-81495", (q[0], SEAT + 3.5, q[1]), "-v", 14.0, 95.0)
    # ------------------------------------------------------------ разгрузочный клапан 709-10-59800 (B-B): корпус и внутренности; t — внутрь от грани T
    rw = lambda prof, n=64, closed=False: rev((RL[0], RL[1], WF), "-w", prof, n, closed); rp = lambda t: (RL[0], RL[1], WF - t)
    bm = rw([(-29.0, 17.0), (-29.0, 19.0), (-15.5, 19.0), (-15.5, 26.4), (-4.6, 26.4), (-4.6, 31.4), (0.0, 31.4), (0.0, 24.0), (4.0, 24.0), (20.0, 24.0), (22.9, 21.2), (39.5, 21.2), (40.5, 19.2), (89.0, 19.2), (89.0, 16.0), (96.0, 16.0),
             (96.0, 19.2), (99.0, 19.2), (99.8, 18.4), (99.8, 14.3), (26.0, 14.3), (26.0, 17.0)], 72, True); cs = []
    for k in range(3):                                                                                                                      # 6 окон слива Ø10
        t = math.radians(60 * k + 30); a = math.cos(t) * EU + math.sin(t) * EV; c = bmesh.new(); PP.loft(c, W(RL[0], RL[1], WF - 62.0) - a * 0.026, a, EW, np.cross(a, EW), [(0.0, 0.0), (0.0, 5.0), (52.0, 5.0), (52.0, 0.0)], 24, False); cs.append(c)
    bm = sub(bm, *cs); FST.hex_body(bm, V3(W(RL[0], RL[1], WF + 15.0)), V3(-EW), 0.0545 / 1.5, 0.0104, chamfer_top=False, chamfer_bot=True, bore=0.0171)
    FST.threaded_sleeve(bm, V3(W(RL[0], RL[1], WF - 4.2)), V3(-EW), 0.0155, 0.052, 0.0015, 0.0235, external=True); ob(F3, "relief2", "709-10-59800", bm, "steel", ST); pn = "(709-10-59800)"

    def wcoil(Rm, r, t0, t1, n):
        T = np.linspace(0, 1, int(n * 30) + 1); return PP.sweep(bmesh.new(), [W(RL[0] + Rm * math.cos(2 * math.pi * n * t), RL[1] + Rm * math.sin(2 * math.pi * n * t), WF - (t0 + (t1 - t0) * t)) for t in T], EW, PP.circ_sec(r, 10), closed=False)
    ob(F3, "relief_poppet", pn, rw([(99.8, 0.8), (99.8, 12.8), (97.8, 14.2), (42.5, 14.2), (42.5, 9.4), (76.0, 9.4), (76.0, 0.8)], 48, True), "steel", ST, True)
    ob(F3, "relief_spring", pn, wcoil(7.8, 1.2, 43.5, 74.7, 10), "steel", ST, True)
    ob(F3, "relief_seat", pn, rw([(26.2, 6.0), (26.2, 14.2), (42.0, 14.2), (42.0, 5.0), (33.0, 5.0), (31.0, 2.5), (29.0, 2.5)], 48, True), "steel", ST, True)
    ob(F3, "relief_pilot", pn, rw([(-6.0, 0.0), (-6.0, 2.2), (17.5, 2.2), (17.5, 5.6), (20.0, 5.6), (30.8, 0.8), (30.8, 0.0)], 32), "steel", ST, True)
    ob(F3, "relief_pilot_spring", pn, wcoil(3.9, 0.85, -4.0, 16.6, 9), "steel", ST, True)
    bm = rw([(-29.4, 6.9), (-29.4, 16.2), (-28.4, 16.9), (25.9, 16.9), (25.9, 6.2), (-7.0, 6.2), (-7.0, 6.9)], 48, True); ob(F3, "relief_sleeve", pn, bm, "steel", ST, True)
    ob(F3, "relief_screw", pn, rw([(-42.6, 0.0), (-42.6, 5.4), (-41.1, 6.7), (-7.2, 6.7), (-7.2, 2.4), (-14.0, 2.4), (-14.0, 0.0)], 40), "steel", ST, True)
    bm = bmesh.new(); FST.hex_body(bm, V3(W(RL[0], RL[1], WF + 29.42)), V3(EW), 0.022 / 1.5, 0.0074, chamfer_top=True, chamfer_bot=True, bore=0.00675); ob(F3, "relief_locknut", pn, bm, "zinc", ST, True)
    oring(F3, "oring3", "07000-B3032", rp(91.4), "w", 17.65, 1.75, 1.55); ob(F3, "backup4", "(701-31-86000)", rw([(93.5, 16.05), (95.8, 16.05), (95.8, 19.25), (93.5, 19.25)], 64, True), BU, 1400.0); oring(F3, "oring5", "07002-65234", rp(1.45), "w", 26.35, 1.35, 1.9)
    plug(F3, "plug6", "700-22-11370", (149.6, RL[1], -48.4), "-w", 24.0, 26.0, 27.0, 9.0); oring(F3, "oring7", "07002-62434", (149.6, RL[1], -47.0), "w", 11.9, 1.3, 1.1)
    # ------------------------------------------------------------ крепление и угольники портов PA / PB (рис. 356)
    for q in EARS:
        washer(F6, "washer2", "01643-31232", (q[0], JV, q[1]), "v", 6.5, 12.0, 3.0); bolt(F6, "bolt1", "01011-81210", (q[0], JV - 3.0, q[1]), "v", 12.0, 110.0)
    H.mats(M)
    for u, v in (PA, PB):
        p = Vector(machine(u, v, 0.0)); up = Vector((0, 1, 0)); o, e, a = H.elbow(coll, M, F6, "02782-10210", p, up, Vector((0, 0, -1)), 2, "07002-61423", tag="hyd_hv_elbow3")
        out.extend([o, H.boss_ring(coll, M, F6, "07002-61423", p, up), H.orfs_ring(coll, M, F6, "02896-61008", e, a, 2)])
    return out


CATALOG_QTY = 7 + 25 + 38 + 12                                    # рис. 353 / 354 / 355 / 356
