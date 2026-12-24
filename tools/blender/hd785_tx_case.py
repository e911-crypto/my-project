"""Литые корпуса КПП HD785-7: корпус 561-15-81031 (рис. 267) и задний корпус с крышкой (групп F3300-008019/020 в нашей выгрузке каталога нет — номер НЕТ ДАННЫХ).

Поле расстояний, мм, оси узла (u назад, v вверх, w влево); сетка пишется в осях Blender модуля (u, −w, v).
Источники: виды 9JB03529 Y, K, Z, сзади (637 пкс/м), разрез 9JB04221 (1,688 пкс/мм), рис. 267. Таблица: docs/measure/tx_case_81031.md.
Форма: бочка с рёбрами сверху, ниже оси — отвесные стенки, от них наклонная «юбка» к фланцу поддона; внутри одна перегородка (обойма 561-15-71270)."""
import math

import bpy
import bmesh
import numpy as np

import hd785_eng_lib as L
import hd785_sdf as SD
import hd785_tx_dims as D

FIG, FIG_R = "F3300-008018A", "F3300-008018A"
PN, PN_R, PN_C = "561-15-81031", "(задний корпус КПП, НЕТ ДАННЫХ)", "(крышка подшипника выхода КПП, НЕТ ДАННЫХ)"
CAST = 7200.0
T_WALL, RIB, RT = 12.0, 9.5, 4.8                       # стенка, высота ребра, полтолщины ребра
SK = (0.688, 0.7255, 40.2)                             # наклонная стенка юбки: 0,688·|w| + 0,7255·v = c (вид сзади)
V_FOOT, V_RIM, W_FOOT, U_FOOT = -363.0, -344.0, 435.0, (23.0, 751.0)
OPEN = (62.0, 701.0, 392.0)                            # проём поддона: u0, u1, |w|
# рёбра (u середины, v0, v1) по видам: Y — правый борт (w < 0), K — левый (w > 0)
RV = {-1: [(534.5, 183, 300), (479.5, 183, 300), (371, 183, 300), (204.5, 183, 300), (770, 0, 183), (621, 0, 183), (453.5, 0, 183), (250.5, 0, 183),
           (731.5, -182, 0), (534.5, -182, 0), (480.5, -182, 0), (425, -182, 0), (370.5, -182, 0), (203.5, -182, 0)],
      1: [(205.5, 183, 300), (370, 183, 300), (425.5, 183, 300), (480, 183, 300), (533.5, 183, 300), (124, 0, 183), (292.5, 0, 183), (397.5, 0, 183), (618, 0, 183),
          (769.5, 0, 183), (732, -182, 0), (124, -182, 0), (563, -182, 0)]}
RH = (183.0, 0.0, -182.0)                              # продольные рёбра
GUS = [124.5 + 55.0 * k for k in range(11)]            # косынки юбки
# болты стыков: угол от верха, + к левому борту
A_REAR = [12.2, 36.0, 60.0, 82.0, 93.5, 131.8, 150.0, 167.7, -12.2, -36.0, -60.0, -82.0, -93.5, -120.0, -144.0, -168.0]
R_REAR_B = 343.0
F_BOLT = [(285, a) for a in (0, 14.9, -25.2, -50.2, -70.0, -105.8, -125.7, -146.7, 146.7, 127.7)] + [(338, 56.1), (312, 69.4), (310, 85.3), (338, 114.0), (312.8, 165.3), (312.8, -165.3)]
PORTS_F = [((-305.2, 0.0), 22.3, 30.0), ((266.0, 120.0), 13.5, 155.0), ((-94.0, 279.0), 16.5, 12.0)]     # J, H, G: (v, w), r, глубина; G — Ø33 по рис. 267 (было Ø42: кольцу 23 07000-73038 Ø37,7 не на что опереться)
# масло клапана 74030 (рис. 267, вид K): порт G → канал GCH → площадка → клапан → площадка → канал GAL → задний корпус; ось GAL w 315 — по образующим рис. 267
GCH = (-94.0, 283.0, 23.0, 14.0, 300.0)                # передний канал: v, w, наружный r, канал r (ОЦЕНКА), конец u
GAL = (-164.0, 315.0, 25.0, 17.5)                      # задний канал (от площадки клапана до заднего торца): v, w, наружный r (вид K), канал r (ОЦЕНКА)
# под хвостом клапана (u 331…411) канал лежит ниже и ближе к оси: на рис. 267 его нижняя образующая уходит прямо под кромку площадки (w 311, v −205), на видах Z и S наружный край w 311;
# w − v = 480 на всей длине, поэтому на изометрии образующая прямая. Место перехода 405…452 — ОЦЕНКА. Было: прямая труба w 315 до площадки, верх w 340 — входила в клапан на 9,4 мм
GAL_IN = [(294.0, -164.0, 291.0, 13.0), (338.0, -166.0, 288.0, 14.0), (372.0, -194.0, 286.0, 17.5), (405.0, -194.0, 286.0, 17.5), (452.0, -164.0, 315.0, 17.5)]     # канал от отверстия площадки: u, v, w, r
GAL_OUT = [(318.0, -194.0, 286.0, 25.0), (405.0, -194.0, 286.0, 25.0), (452.0, -164.0, 315.0, 25.0)]                                                                 # наружная труба этого участка
R_G22 = 31.5                                           # прилив у заднего конца канала под кольцо 22 07000-73045 (рис. 267: ≈ Ø65); ответная площадка заднего корпуса — ОЦЕНКА
W_COVER = 352.0                                        # привалочная плоскость крышек канала (по двум крышкам рис. 267: 352,2 и 352,2)
COVERS = [(488.0, -165.0), (654.0, -165.0)]            # крышки 3EC-12-61350 (вид K): u, v
SEAT_P = (418.5, 436.5, 280.0)                         # поясок под плиту 561-15-71160: u0, u1, r (разрез)
R_WEB, U_WEB_IN = 107.0, (280.4, 293.9)                # перегородка у обоймы 71270: расточка и торцы (ниже r 182)
WEB_LOW = ([0, 60, 140, 230, 278, 310], [-178, -185, -194, -209, -244, -270])   # нижняя кромка перегородки: |w|, v (разрез, рис. 267)
# Масляные каналы внутри перегородки (разрез 9JB04221: стенки u 275,6…284,5 и 299,5…308,4, между ними канал 15 мм; рис. 267): огибающая [(v, w, r)]. Два верхних — от портов площадки u 290 (воронка Ø28),
# третий — от боковой галереи GCH. Ширина каналов — ОЦЕНКА (площадь порта Ø28 / 15 мм ≈ 41 мм), выход третьего к обойме — НЕТ ДАННЫХ
WEB_CH = [[(306.0, -40.0, 14.0), (262.0, -42.5, 17.0), (193.5, -50.4, 19.0), (174.0, -42.0, 8.0)], [(306.0, 49.0, 14.0), (262.0, 51.5, 17.0), (191.3, 58.5, 19.0), (174.0, 51.0, 8.0)], [(-94.0, 283.0, 14.0), (-95.5, 176.0, 19.0)]]
PLUG = [(193.5, -50.4), (191.3, 58.5), (-95.5, 176.0)]    # литейные отверстия Ø36 под пары пробок 567-15-41270 / 41280 (v, w): r 200 по разрезу, углы −14,6°, 17,0°, 118,5° по осевым линиям рис. 267 (±1°)
FEED = [(-40.0, "L"), (49.0, "4")]                     # подводы масла к обойме 71270 от гнёзд площадки u 290: w
# бобышки стенок: (u, v, лицо w со знаком борта, R бобышки, r отверстия, глубина резьбы) — места по видам K / Y, лица по hd785_tx_ctrl (docs/measure/tx_ctrl.md, раздел 10)
BOSS = [(354.0, 0.0, -308.1, 23.0, 11.25, 62.0), (154.0, 0.0, -297.0, 23.0, 11.25, 62.0), (47.0, 0.0, -303.0, 15.0, 5.3, 14.0)] + [(u, v, w, 12.0, 4.25, 24.0) for u, v, w in (
    (401.0, 176.0, -270.0), (146.5, 176.0, -270.0), (73.9, 78.7, -284.0), (315.0, 32.0, -306.0), (315.0, -30.0, -306.0), (160.0, -29.0, -306.0), (128.0, 100.0, -286.0), (328.0, 75.0, -290.0),
    (290.0, 187.0, 249.0), (519.0, 120.0, 311.5), (93.0, 11.5, 295.0), (93.0, -133.0, 295.0), (205.0, 12.6, 298.0), (392.0, 12.6, 298.0))] + [(273.0, -27.0, 324.0, 14.0, 4.25, 24.0), (371.0, -27.0, 324.0, 14.0, 4.25, 24.0)]
POST = (579.0, 287.0, 165.0, 13.0)                     # стойка под втулку 175-61-17240: u, v, лицо w, R; длина втулки 40 — ОЦЕНКА
TOP_EYE = [(812.0, 357.0, -101.0), (812.0, 357.0, 101.5)]   # приливы скоб на верху заднего фланца: u, лицо v, w
ST = 1.3                                               # припуск отливки на обрабатываемых плоскостях
V_PAD, W_VPAD = 304.0, 311.0                           # плоскости площадок клапанов
# контуры (u, w), (u, v) сняты с рис. 267 (изометрия, 0,4473 пкс/мм; калибровка по приливам 13 / 14 и портам клапана, ±5 мм)
PAD = [(67.0, -86.0), (78.0, 93.0), (163.0, 165.0), (188.0, 150.0), (206.0, 94.0), (686.0, 94.0), (686.0, -107.0), (620.0, -107.0), (586.0, -86.0)]
PAD_CLIP = D.PAD_CLIP
VPAD = [(193.0, -207.0), (193.0, -126.0), (292.0, -49.0), (327.0, -49.0), (327.0, -117.0), (343.0, -127.0), (343.0, -152.0), (329.0, -156.0), (329.0, -238.0), (303.0, -238.0), (297.0, -207.0)]
LUG2 = SD.hull_circles([(466.0, -57.0, 14.0), (508.0, -79.0, 14.0)])          # ушко на два болта над крышкой: ОЦЕНКА вылета
EARS = [179.0, 374.0, 484.0]
EYE = (790.0, 279.0, 276.0)                            # рым-болты: u, |w|, верх прилива
LUG_F = (57.0, 259.0, 209.0)                           # передние приливы под пробки 07049-03038


def polar(R, a):
    return R * math.cos(math.radians(a)), R * math.sin(math.radians(a))      # v, w


def r_out(u):
    """Наружный радиус бочки (|w| отвесной стенки) вдоль u."""
    a = np.interp(u, [0, 292, 415, 690], [275.0, 275.0, 297.0, 297.0]); t = np.clip((u - 690.0) / 38.0, 0, 1); return a + (331.0 - a) * t * t * (3 - 2 * t)


def bx(c, h, r):
    """Поле бруса: c — список координат минус центр, h — полуразмеры."""
    q = [np.abs(a) - b + r for a, b in zip(c, h)]; m = np.maximum.reduce(q); return np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(m, 0) - r


def shape(u, v, aw, R, c, wmax):
    up = np.where(v > 0, np.hypot(v, aw), aw) - R; sk = np.maximum(SK[0] * aw + SK[1] * v - c, aw - wmax)
    return SD.smin(up, sk, 14.0), np.hypot(v, aw) - R                       # с юбкой; круглая бочка (за юбкой)


def chain(u, v, w, pts, g=0.0):
    """Расстояние до цепочки конусов pts (u, v, w, r), утолщённой на g."""
    d = np.full(len(u), 1e3)
    for a, b in zip(pts[:-1], pts[1:]):
        e = np.array(b[:3]) - np.array(a[:3]); s = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1] + (w - a[2]) * e[2]) / float(e @ e), 0, 1)
        d = np.minimum(d, np.sqrt((u - a[0] - s * e[0]) ** 2 + (v - a[1] - s * e[1]) ** 2 + (w - a[2] - s * e[2]) ** 2) - a[3] - s * (b[3] - a[3]) - g)
    return d


def boss_root(uc, vc):
    """|w| корня бобышки: на 20 мм внутрь наружной поверхности стенки."""
    top = float(r_out(np.array([uc]))[0]); return (math.sqrt(top ** 2 - vc ** 2) if vc > 0 else top) - 20.0


def case_field(P, ch=True):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]; aw = np.abs(w); r = np.hypot(v, w); R = r_out(u)
    d, rd = shape(u, v, aw, R, SK[2], 427.0); foot = SD.smax(d, np.maximum(U_FOOT[0] - u, u - 746.0), 4.0); foot = np.maximum(foot, V_FOOT - ST - v)
    barrel = SD.smax(rd, np.maximum(20.0 - u, u - 829.0), 4.0); o = SD.smin(foot, barrel, 10.0)
    # рёбра: слой высотой RIB над стенкой
    d2, rd2 = shape(u, v, aw, R + RIB, SK[2] + RIB, 431.0); lay = np.where(u < 742.0, d2, rd2); lay = SD.smax(lay, np.maximum(V_FOOT - v, u - 815.0), 3.0); rib = np.full(len(u), 1e3)
    for q in RH:
        rib = np.minimum(rib, np.maximum(np.abs(v - q) - RT, u - 800.0))
    for s, li in RV.items():
        m = s * w > 40
        if m.any():
            for uc, v0, v1 in li:
                rib[m] = np.minimum(rib[m], np.maximum(np.abs(u[m] - uc) - RT, np.maximum(v0 - v[m], v[m] - v1)))
    for uc in GUS:
        rib = np.minimum(rib, np.maximum(np.abs(u - uc) - RT, np.maximum(v + 182.0, 60 - aw)))
    o = SD.smin(o, SD.smax(rib, lay, 3.0), 7.0)                                            # кромка ребра скруглена, как у литья
    # фланец поддона, передний и задний фланцы
    o = SD.smin(o, bx([u - 387.0, v - (V_FOOT + V_RIM - ST) / 2, w], (364.0, 9.5 + ST / 2, W_FOOT), 3.0), 6.0)
    ff = np.minimum(r - 304.0, bx([v + 262.0, w], (78.0, 100.0), 22.0)); ff = np.minimum(ff, bx([v - 9.0, w - 260.0], (199.0, 67.0), 30.0)); ff = np.minimum(ff, bx([v + 25.0, w + 240.0], (110.0, 62.0), 30.0))
    o = SD.smin(o, SD.smax(ff, u - 36.6, 4.0), 7.0)
    o = SD.smin(o, SD.smax(r - 362.0, 815.0 - u, 4.0), 8.0)
    # площадка клапанов
    m = (v > 150) & (np.abs(w) < 210); q = np.full(len(u), 1e3); q[m] = SD.extrude(SD.poly2d(np.stack([u[m], w[m]], 1), np.array(PAD, float)), v[m], 170.0, V_PAD + ST + 4.0, 4.0); o = SD.smin(o, q, 8.0)
    for uc, vc in PAD_CLIP:                                                                                                     # бобышки хомутов на правой стенке площадки
        o = SD.smin(o, np.maximum(np.hypot(u - uc, v - vc) - 12.0, np.maximum(-120.0 - ST - w, w + 80.0)), 5.0)
    # приливы болтов стыков
    for a in A_REAR:
        q = polar(R_REAR_B, a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 20.0, np.maximum(791.5 - u, u - 831.0 - ST)), 7.0)
    for Rb, a in F_BOLT:
        q = polar(Rb, a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 17.0, np.maximum(D.U_CASE[0] - ST - u, u - 64.0)), 6.0)
    o = SD.smin(o, bx([u - 780.0, v + 341.0, w], (38.0, 19.5, 9.0), 4.0), 8.0); o = SD.smin(o, np.maximum(np.hypot(v + 344.0, w) - 18.0, np.maximum(788.0 - u, u - 831.0 - ST)), 7.0)
    # приливы рым-болтов и передние
    o = SD.smin(o, bx([u - 788.5, v - 226.0, aw - 266.0], (32.5, 50.0, 50.0), 10.0), 12.0); o = SD.smin(o, bx([u - 57.0, v - 165.0, aw - 257.0], (41.0, 44.0, 37.0), 10.0), 12.0)
    for (vc, wc), rr, dp in PORTS_F[1:]:                                                                                        # металл вокруг каналов передней грани
        o = SD.smin(o, np.maximum(np.hypot(v - vc, w - wc) - rr - 9.0, np.maximum(D.U_CASE[0] - ST - u, u - D.U_CASE[0] - max(dp, 24.0) - 12.0)), 8.0)
    # продольный канал левого борта и его бобышки
    gv, gw, gR, gr = GAL; o = SD.smin(o, np.maximum(np.hypot(v - gv, w - gw) - gR, np.maximum(GAL_IN[-1][0] - u, u - 831.0 - ST)), 8.0)
    o = SD.smin(o, np.maximum(np.hypot(v - gv, w - gw) - R_G22, np.maximum(808.0 - u, u - 831.0 - ST)), 6.0)                       # прилив фланца под кольцо 22
    o = SD.smin(o, np.maximum(np.hypot(v - GCH[0], w - GCH[1]) - GCH[2], np.maximum(20.0 - u, u - GCH[4] - 9.0)), 8.0)
    q = SD.smin(chain(u, v, w, GAL_OUT), chain(u, v, w, GAL_IN, 7.5), 8.0); o = SD.smin(o, SD.smax(q, np.where(u < 414.0, w - W_VPAD, -1e3), 3.0), 6.0)          # металл вокруг входа: под клапаном — не выше площадки
    for uc, vc in COVERS:
        dm = np.minimum(np.hypot(u - uc, v - vc) - 39.5, np.maximum(np.hypot(u - uc, np.abs(v - vc) - 39.5) - 15.0, -1e3)); q = np.abs(v - vc); dm = np.minimum(dm, np.maximum((np.abs(u - uc) - 15.0 - (39.5 - np.minimum(q, 39.5)) * 0.62) * 0.85, q - 39.5))   # ромб под крышку
        o = SD.smin(o, np.maximum(dm, np.maximum(285.0 - w, w - W_COVER)), 6.0)
    m = w > 200; q = np.full(len(u), 1e3); Q = np.stack([u[m], v[m]], 1)                                                       # площадка клапана 561-15-74030, двойное ушко
    q[m] = np.minimum(SD.extrude(SD.poly2d(Q, np.array(VPAD, float)), w[m], 235.0, W_VPAD + ST + 4.0, 4.0), SD.extrude(SD.poly2d(Q, np.array(LUG2, float)), w[m], 270.0, 348.0, 3.5)); o = SD.smin(o, q, 7.0)
    for uc in EARS:                                                                                                             # косынки с отверстием на юбке
        o = SD.smin(o, np.maximum(np.where(v > -279.0, np.hypot(u - uc, v + 279.0), np.abs(u - uc)) - 13.0, np.maximum(np.maximum(w - 394.3 - ST, 300.0 - w), -325.0 - v)), 5.0)
    for uc, vc, wf, rb, _, _ in BOSS:
        s = 1.0 if wf > 0 else -1.0; o = SD.smin(o, np.maximum(np.hypot(u - uc, v - vc) - rb, np.maximum(boss_root(uc, vc) - s * w, s * w - abs(wf) - ST)), 5.0)
    q = np.hypot(u - POST[0], v - POST[1]) - POST[3] - 0.10 * np.clip(POST[2] - w, 0, 90); o = SD.smin(o, np.maximum(q, np.maximum(60.0 - w, w - POST[2] - ST)), 8.0)
    for uc, vf, wc in TOP_EYE:
        o = SD.smin(o, np.maximum(np.hypot(u - uc, w - wc) - 13.0, np.maximum(320.0 - v, v - vf - ST)), 6.0)
    o = SD.smin(o, SD.extrude(SD.poly2d(np.stack([u, v], 1), np.array([(303.0, -209.0), (303.0, -238.0), (329.0, -238.0), (329.0, -209.0)])), w, 270.0, 324.0 + ST, 4.0), 3.0)      # ушко (316,5; −219) под скобу разъёма, лицо 324
    # ---- полость
    Ri = R - T_WALL; ci, ri = shape(u, v, aw, Ri, SK[2] - T_WALL, OPEN[2]); cav = np.minimum(SD.smax(ci, u - np.interp(v, [-245.0, -200.0], [733.0, 690.0]), 8.0), ri); cav = np.maximum(cav, np.maximum(36.6 - u, u - 733.0))     # за u 690 корпус круглый; полость юбки кончается перед масляным каналом (место стенки — ОЦЕНКА)
    cav = SD.smax(cav, np.where(v < V_RIM + 12.0, np.maximum(OPEN[0] - u, np.maximum(u - OPEN[1], aw - OPEN[2])), -1e3), 6.0)
    # перегородка: у обоймы u 280,4…293,9, выше r 173 — 275,6…308,4; снизу проём к поддону; ребро с подводами масла к муфтам L / 4, приливы болтов
    k = np.clip((r - 163.5) / 9.0, 0, 1); k = k * k * (3 - 2 * k); u0, u1 = U_WEB_IN[0] + (D.U_WEB[0] - U_WEB_IN[0]) * k, U_WEB_IN[1] + (D.U_WEB[1] - U_WEB_IN[1]) * k
    web = SD.smax(np.maximum(R_WEB - r, np.abs(u - (u0 + u1) / 2) - (u1 - u0) / 2), np.interp(aw, *WEB_LOW) - v, 8.0)
    for wf, _ in FEED:
        web = SD.smin(web, np.maximum(np.maximum(np.hypot(u - 291.5, w - wf) - 12.0, 281.0 - u), np.maximum(60.0 - v, R_WEB - r)), 6.0)
    cav = SD.smax(cav, -web, 5.0)
    for uc, vc, wf, rb, rh, dp in BOSS:                                                                                         # внутренний прилив: стенка под дном глухой резьбы, не глубже r 276
        if rh < 5.0:
            s = 1.0 if wf > 0 else -1.0; cav = SD.smax(cav, -np.maximum(np.hypot(u - uc, v - vc) - rb - 1.0, np.maximum(max(abs(wf) - 24.0, math.sqrt(276.0 ** 2 - vc ** 2)) - s * w, s * w - abs(wf))), 5.0)
    # поясок плиты 71160 (r 280), под ним стенка до балки пояса поддона
    low = np.maximum(np.maximum(np.abs(u - 424.5) - 4.6, v + 285.0), SEAT_P[2] - r)
    ring = np.maximum(np.maximum(np.abs(u - (SEAT_P[0] + SEAT_P[1]) / 2) - (SEAT_P[1] - SEAT_P[0]) / 2, SEAT_P[2] - r), r - 303.0)
    land = np.maximum(np.maximum(np.abs(u - 420.5) - 15.5, np.abs(r - 291.0) - 11.0), v + 40.0); beam = bx([u - 416.0, v + 357.0, w], (25.0, 6.0, 400.0), 5.0)
    w2 = SD.smin(SD.smin(np.minimum(ring, land), low, 8.0), beam, 10.0); cav = SD.smax(cav, -w2, 4.0)
    cav = np.minimum(cav, np.maximum(ri, np.maximum(690.0 - u, u - 740.0))); cav = np.minimum(cav, np.maximum(r - 321.0, np.maximum(732.0 - u, u - 815.0)))
    cav = np.minimum(cav, np.maximum(r - 317.2, np.maximum(812.6 - u, u - 840.0))); cav = np.minimum(cav, np.maximum(r - 323.7, np.maximum(826.6 - u, u - 840.0)))
    cav = np.minimum(cav, np.maximum(r - D.R_FRONT + 1.2, u - 40.0))
    m = (u > 262.0) & (u < 480.0) & (w > 225.0) & (v < -115.0) & (v > -245.0)                                                      # канал под клапаном выступает в полость юбки: стенка вокруг него остаётся
    if m.any():
        cav[m] = SD.smax(cav[m], -SD.smin(chain(u[m], v[m], w[m], GAL_OUT), chain(u[m], v[m], w[m], GAL_IN, 7.5), 8.0), 4.0)
    o = np.maximum(o, -cav); o = np.maximum(o, V_FOOT - ST - v)
    if not ch:
        return o
    # каналы
    o = np.maximum(o, -chain(u, v, w, GAL_IN))
    o = np.maximum(o, -np.maximum(np.hypot(v - gv, w - gw) - gr, GAL_IN[-1][0] - u)); o = np.maximum(o, -np.maximum(np.hypot(v - GCH[0], w - GCH[1]) - GCH[3], u - GCH[4]))
    m = (np.abs(u - 291.5) < 24.0) & (r > 150.0)
    if m.any():
        um, vm, wm = u[m], v[m], w[m]; Q2 = np.stack([vm, wm], 1); f = np.full(len(um), 1e3)
        for i, c in enumerate(WEB_CH):
            t = np.clip((vm - 270.0) / 34.0, 0, 1.2) if i < 2 else 0.0; f = np.minimum(f, SD.smax(SD.poly2d(Q2, SD.hull_circles(c)), np.abs(um - 292.0 + 2.0 * t) - 7.5 - 6.5 * t, 5.0))
        o[m] = np.maximum(o[m], -f)
    for (vc, wc), rr, dp in PORTS_F:
        o = np.maximum(o, -np.maximum(np.hypot(v - vc, w - wc) - rr, u - D.U_CASE[0] - dp))
    for uc, vc in COVERS:
        o = np.maximum(o, -np.maximum(np.hypot(u - uc, v - vc) - 19.0, 300.0 - w))
    return np.maximum(np.maximum(o, D.U_CASE[0] - ST - u), u - D.U_CASE[1] - ST)


# ------------------------------------------------------------------ задний корпус
OUT_R = [(815, 363.6), (851.8, 363.6), (851.8, 262), (868, 245), (896, 245), (921, 223), (940, 217), (958, 208), (967, 194), (967, 150), (983, 132.5), (1045, 132.5), (1045, 0), (815, 0)]      # торцы 831 и 1033 — с припуском ST, чисто фрезой (hd785_tx_out.rear_holes)
CAV_R = [(820, 234), (897, 234), (897, 204), (937, 204), (953, 189), (953, 0), (820, 0)]
BORES = [(930, 951.2, 142.3), (944.5, 978.0, 105.0), (977.0, 1015.6, 97.0), (1015.0, 1023.0, 93.0), (1022.0, 1034.0, 110.0)]    # r по разрезу: обойма 6028, шестерня датчика, поясок крышки
MOUNT = (911.5, 15.5, 290.0)                           # приливы задних опор: середина u, v, |w|
MOUNT_B = [(964, 105.7), (931, 105.7), (899, 105.7), (869, 81.6), (964, 15.7), (889, -49), (964, -73), (925, -73)]
COVER_B = [39.0, 75.0, 105.0, 150.0]                    # болты крышки сальника по видам S и K (±1°); третий был 113° — угол поделён поровну без замера
COVER_X = 90.0                                         # отверстие в крышке между болтами 75 и 105° (вид S), на обоих бортах; назначение — съёмное, ОЦЕНКА
PAD_T = (903.5, 236.0)                                 # площадка кронштейна датчика вверху


_RP = {}


def round_poly(poly, r):
    """Контур с кромками, скруглёнными радиусом r (сжатие и обратное расширение); стенка у оси остаётся прямой."""
    if (id(poly), r) in _RP:
        return _RP[id(poly), r]
    from shapely.geometry import Polygon
    p = Polygon([(a, b if b > 1e-6 else -20.0) for a, b in poly]).buffer(-r).buffer(r, quad_segs=6); return _RP.setdefault((id(poly), r), np.array(p.exterior.coords[:-1], float))


def rear_field(P):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]; aw = np.abs(w); r = np.hypot(v, w); Q = np.stack([u, r], 1)
    o = SD.poly2d(Q, round_poly(OUT_R, 3.0))
    # спицы ±30° от вертикали и кольцо у болтов
    for a in (30.0, 150.0, -30.0, -150.0):
        sv, sw = polar(1.0, a); t = v * sv + w * sw; n = np.abs(-v * sw + w * sv)
        top = np.interp(t, [130, 200, 250, 300, 318], [985, 968, 905, 878, 852]); o = SD.smin(o, SD.smax(np.maximum(n - 7.0, np.maximum(120.0 - t, np.maximum(t - 318.0, 840.0 - u))), u - top, 3.0), 8.0)
    o = SD.smin(o, np.hypot(np.maximum(np.abs(r - 294.0) - 7.0, 0.0), np.maximum(u - 869.0, 0.0)) - 12.0, 8.0)                      # кольцевой прилив под 22 болта R 293
    o = SD.smin(o, bx([u - 866.0, v + 279.0, w], (22.0, 31.0, 44.0), 5.0), 6.0)                                                   # площадка таблички
    # приливы опор: короб с карманом
    m = bx([u - MOUNT[0], v - MOUNT[1], aw - MOUNT[2]], (70.5, 109.5, 80.0), 8.0); pk = bx([u - 925.0, v - MOUNT[1] + 0.0, aw - 262.0], (66.0, 72.0, 52.0), 16.0)
    o = SD.smin(o, SD.smax(m, -pk, 6.0), 8.0)
    # верхняя площадка кронштейна, прилив датчика, канал смазки к левому борту
    o = SD.smin(o, bx([u - 889.0, v - 230.0, w], (28.0, 29.0, 66.0), 8.0), 10.0); o = SD.smin(o, bx([u - 903.5, v - 248.5, w - 1.0], (36.0, 11.5, 68.5), 6.0), 5.0); o = SD.smin(o, bx([u - 940.0, v - 205.0, w + 12.0], (41.0 + ST, 12.0, 24.0), 4.0), 8.0)      # разрез: площадка v 237…260 до u 939,5, уступ v 193…217 до u 981
    o = SD.smin(o, np.maximum(np.hypot(u - 1000.0, w) - 17.0, np.maximum(v - 132.5 - ST, 100.0 - v)), 6.0)
    o = SD.smin(o, np.maximum(np.hypot(v - GAL[0], w - GAL[1]) - R_G22, np.maximum(831.0 - u, u - 849.0)), 6.0)                     # глухая площадка против канала 25 корпуса (кольцо 22)
    g = np.maximum(np.hypot((u - 983.0) * 0.92, v + 160.0) - 27.0, np.maximum(-58.0 - w, w - GAL[1])); g2 = np.maximum(np.hypot(v + 164.0, w - GAL[1]) - 27.0, np.maximum(840.0 - u, u - 1008.0)); o = SD.smin(o, SD.smin(g, g2, 8.0), 9.0)
    for a in A_REAR:
        q = polar(R_REAR_B, a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 21.0, np.maximum(831.0 - u, u - 851.8)), 5.0)
    for s in (1, -1):
        for a in COVER_B:
            q = polar(131.0, s * a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 15.0, np.maximum(985.0 - u, u - 1033.0)), 5.0)
    # полость и расточки
    cav = SD.poly2d(Q, np.array(CAV_R, float)); o = np.maximum(o, -cav)
    for u0, u1, rb in BORES:
        o = np.maximum(o, -np.maximum(r - rb + 1.2, np.maximum(u0 + 0.6 - u, u - u1 + 0.6)))                            # припуск 1,2 мм: чисто — hd785_tx_out.rear_holes
    o = np.maximum(o, -np.maximum(r - 110.0 - (u - 1025.4), np.maximum(1025.4 - u, u - 1034.0)))                           # фаска под кольцо крышки
    o = np.maximum(o, -np.maximum(np.hypot(v + 160.0, u - 983.0) - 16.0, np.maximum(-40.0 - w, w - GAL[1]))); o = np.maximum(o, -np.maximum(np.hypot(v + 164.0, w - GAL[1]) - GAL[3], u - 990.0))
    o = np.maximum(o, -np.maximum(np.hypot(w, u - 983.0) - 12.0, np.maximum(-160.0 - v, v + 90.0)))                         # канал к подшипникам
    o = np.maximum(o, -np.maximum(np.hypot(u - 1000.0, w) - 11.25, 80.0 - v))                                                    # датчик оборотов M24 × 1,5 — резьба ОЦЕНКА
    return np.maximum(np.maximum(o, D.U_CASE[1] - ST - u), u - 1033.0 - ST)


def mesh(field, lo, hi, step):
    """Сетка поля в осях Blender модуля (u, −w, v), м."""
    G = SD.Grid((0, 0, 0), np.eye(3), (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
    bm = G.mesh_fn(field, 1e3)
    for q in bm.verts:
        x, y, z = q.co; q.co = (x, -z, y)
    bm.normal_update(); return bm


def main_shell(bm):
    """Оставить самую большую связную оболочку + сообщить об остальных (внутренние полости канала допустимы)."""
    bm.verts.ensure_lookup_table(); seen = np.zeros(len(bm.verts), bool); sh = []
    for s in bm.verts:
        if seen[s.index]:
            continue
        st, c = [s], []; seen[s.index] = True
        while st:
            q = st.pop(); c.append(q)
            for e in q.link_edges:
                t = e.other_vert(q)
                if not seen[t.index]:
                    seen[t.index] = True; st.append(t)
        sh.append(c)
    sh.sort(key=len, reverse=True); drop = [q for c in sh[1:] for q in c]; n = [len(c) for c in sh]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
    return n


CASE_BOX, REAR_BOX = ((10, -368, -440), (836, 370, 440)), ((826, -372, -376), (1038, 372, 376))
if __name__ == "__main__":
    import sys, time
    t = time.time(); step = float(sys.argv[1]); out = sys.argv[2]; bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.data.collections.new("tx_case"); bpy.context.scene.collection.children.link(c)
    for tag, f, b in (("tx_case", case_field, CASE_BOX), ("tx_rear_case", rear_field, REAR_BOX)):
        bm = mesh(f, b[0], b[1], step); n = main_shell(bm); me = bpy.data.meshes.new(tag); bm.to_mesh(me); me.shade_smooth() if hasattr(me, "shade_smooth") else None
        V = np.array([q.co[:] for q in bm.verts]) * 1e3; op = sum(len(e.link_faces) != 2 for e in bm.edges); vol = L.vol(bm) if hasattr(L, "vol") else 0
        X_ = len(bm.verts) - len(bm.edges) + len(bm.faces); print("ПРОБА", tag, "оболочки", n[:6], "габарит u/−w/v", V.min(0).round(1), V.max(0).round(1), "открытых", op, "род", 1 - X_ / 2, "грани", len(bm.faces), "%.0f с" % (time.time() - t))
        o = bpy.data.objects.new(tag, me); c.objects.link(o); bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=out)
