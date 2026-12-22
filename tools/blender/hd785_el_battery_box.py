"""Komatsu HD785-7 — отсек аккумуляторных батарей и задний капот E0100 (22.12.2026): рис. 217 (батареи, кабели), 218 (крепление), 219 (ящик),
220 (реле), 221 (автоматы и предохранители), 222 (задний капот), 223 (сапун), 227 (принадлежности).

Исполнение: −40 °C с выключателем массы — E0100-077001 / 077006, остальные рисунки общие (034002…034005, 034007, 034011).
Размеры — docs/measure/el_battery_box.md: снято с изометрий каталога (рис. 219 — 367 пкс/м, рис. 222 — 368 пкс/м, невязка 1…5 мм),
место на машине — GEN00119-01 стр. 61 (вид сбоку 477 пкс/м), стр. 140 (вид сверху), фото IMG_1621.
Местная система ящика: U — от стенки реле (R.H.) к левому борту, W — от передней кромки назад, H — вверх от низа пола.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402
from hd785_el_lib import EX, EY, EZ, new, obj  # noqa: E402
from hd785_ext_lib import circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G1, G2, G3, G4, G5, G6, G7, G11 = "E0100-077001", "E0100-034002", "E0100-034003", "E0100-034004", "E0100-034005", "E0100-077006", "E0100-034007", "E0100-034011"
YF = FD.HOOD_PAD_Y                                                     # посадка шпилек кронштейнов на башнях портала y 3,150 (GEN00119 стр. 26 и 57; было 3,207 — по старой раме)
HYT = 3.411                                                            # верх заднего капота = верх моторного капота (hd785_guards.HY); фото IMG_1621, верх облицовки 3,408
SH = 0.2065                                                            # высота кронштейна 8 до полки (рис. 222: 76 пкс / 368); полка на 0,054 ниже верха капота (стр. 57: 0,040…0,052)
HX0, HZF, HL, HW = -0.759, 2.950, 1.866, 0.794                         # капот: край R.H., передняя кромка, длина, ширина (рис. 222, стр. 140)
BX0, BZF, BY0 = -0.694, 2.838, 3.4906                                   # начало местной системы ящика (рис. 219 ↔ 222: общие болты каналов)
BL, BW, BH, T = 1.568, 0.675, 0.327, 0.0032                            # ящик: длина, ширина, высота стенок, лист
UW, WW, UP = EX, -EZ, EY                                               # орты местной системы
PAIR = (0.531, 1.188)                                                  # середины пар батарей = уголки 8
BLX, BWX = 0.521, 0.278                                                # батарея 190H52 (JIS D 5301, H52): длина, ширина; корпус 220, с клеммами 270 мм
BW0, BBOT = 0.0625, T + 0.0065                                         # перед батареи по W (вплотную к полке уголка 8); низ батареи (на полосах 12)
WF, WR = 0.0480, 0.6170                                                # плоскости передних и задних тяг крепления (за задними — проход кабелей у стенки)
RW = (0.094, 0.232, 0.415, 0.556); RH = 0.150                          # реле: места по W и высота бобышек (рис. 219, 8 бобышек)
SLOTS = ((0.051, 0.163), (0.722, 0.838), (1.392, 1.501))               # пазы пола под языки крышки 4
BR = (0.142, 1.336)                                                    # капот: болты к кронштейнам 8 по U
CH = (0.2490, 0.9260, 1.5555)                                           # каналы капота (середины по U)


def P(u, h, w):
    return V((BX0 + u, BY0 + h, BZF - w))


def HP(u, h, w):
    return V((HX0 + u, HYT + h, HZF - w))


def pl(bm, o, eu, ev, en, poly, h, holes=(), r=0.0006):
    X.plate(bm, o, eu, ev, en, poly, h, holes, r=r)


# ================================================================ ящик 561-84-8A470
WALLB = ((0.154, 0.206), (0.463, 0.270), (0.317, 0.115), (0.185, 0.063), (0.592, 0.115), (0.865, 0.273), (0.867, 0.116), (1.247, 0.274))   # бобышки М10 задней стенки (U, H)
WALLH = ((0.223, 0.197), (0.223, 0.136), (0.223, 0.076), (0.141, 0.040))                                             # отверстия Ø45 под втулки 14
WALLG = (1.405, 0.263)                                                 # отверстие Ø33 под втулку 13
ENDB = ((0.656, 0.200), (0.625, 0.066), (0.341, 0.182), (0.341, 0.0506), (0.483, 0.0515), (0.159, 0.050))            # бобышки М10 стенки реле (W, H)
HNG = (0.131, 0.7805, 1.432)                                           # петли 561-54-81470 (середина по U), болты через 47 мм
MB = [(u, w) for u in (0.184, 0.861, 1.4905) for w in (0.162, 0.534)]  # 6 болтов к каналам капота
POST = ((0.186, 0.197), (0.189, 0.468))                                # стойки М10 на полу под жгут и кабель
FR = ((0.085, 0.257), (0.182, 0.259)); FE = ((0.288, 0.256), (0.339, 0.256))      # болты кронштейнов 1 и 9


def case(coll, M):
    out = []; bm = new(); D = BW - T
    # пол с пазами, отверстиями под болты каналов (Ø36 — под ключ, опора — нижняя накладка), проходы жгутов
    pol = rect(T, 0.0, BL - T, D)
    hs = [circ(u, w, 0.018, 20) for u, w in MB] + [X.stadium((a + b) / 2, 0.0245, b - a + 0.008, 0.009) for a, b in SLOTS]
    hs += [circ(u, 0.030, 0.0068, 12) for c in PAIR for u in (c - 0.055, c + 0.055)] + [circ(0.180, 0.612, 0.0225, 20), circ(1.408, 0.625, 0.0165, 20)]
    pl(bm, P(0, 0, 0), UW, WW, UP, pol, T, hs)
    for u, w in MB:                                                      # накладки под головки болтов
        pl(bm, P(u, -0.0045, w), UW, WW, UP, circ(0, 0, 0.028, 24), 0.0044, [circ(0, 0, 0.0068, 16)])
    pl(bm, P(0.0, -0.012, 0.0), UW, UP, WW, rect(0.0, 0.0, BL, 0.012), T)     # передняя отбортовка пола вниз (двойная линия рис. 219)
    for c in PAIR:
        for u in (c - 0.055, c + 0.055):
            FST.nut(bm, _p(P(u, -0.0001, 0.030)), -EY, 0.012, 0.010, conv=_bl)
    # задняя стенка
    hs = [circ(u, h, 0.0225, 24) for u, h in WALLH] + [circ(*WALLG, 0.0165, 20)] + [circ(u, h, 0.0055, 12) for u, h in FR] + [circ(u, h, 0.0052, 12) for u, h in WALLB]
    hs += [circ(u + d, 0.303, 0.0034, 10) for u in HNG for d in (-0.047, 0.0, 0.047)]
    pl(bm, P(0, 0, D), UW, UP, WW, rect(0.0, 0.0, BL, BH), T, hs)
    pl(bm, P(0, BH - T, D - 0.014), UW, WW, UP, rect(T, 0.0, BL - T, 0.0142), T)
    for u, h in WALLB:
        E.boss(bm, P(u, h, D), -WW, 0.012, 0.0105, 0.010)
    for u in (0.679, 0.968):
        FST.nut(bm, _p(P(u, 0.014, D)), -WW, 0.010, 0.008, conv=_bl)
    # торцевые стенки
    for s, u in ((0, 0.0), (1, BL - T)):
        hs = [circ(w, h, 0.0046, 12) for w in RW for w in (w - 0.060, w + 0.060) for h in (RH,)] + [circ(w, h, 0.0052, 12) for w, h in ENDB] + [circ(w, h, 0.0055, 12) for w, h in FE] if s == 0 else [circ(w, h, 0.0055, 12) for w, h in ((0.526, 0.071), (0.568, 0.071))]
        pl(bm, P(u, 0, 0), WW, UP, UW, rect(0.0, 0.0, D + 0.0002, BH), T, hs)
        i = 1 if s == 0 else -1; u1 = T if s == 0 else BL - T
        pl(bm, P(u1 - i * 0.0002, 0.0032, 0.0), UW * i, UP, WW, rpoly(rect(0, 0, 0.026, BH - 0.0032), [0.0004, 0.004, 0.004, 0.0004], 3), T, [circ(0.0135, h, 0.0068, 12) for h in (0.039, 0.295)])   # фланец под крышку 4
        for h in (0.039, 0.295):
            FST.nut(bm, _p(P(u1 + i * 0.0133, 0.0032 + h, T)), WW, 0.012, 0.010, conv=_bl)
        pl(bm, P(u1 - i * 0.0002, BH - T, T), UW * i, WW, UP, rect(0, 0, 0.012, D - T), T)
        o0 = P(0.0 if s == 0 else BL, 0.178, 0.156); e = -UW if s == 0 else UW                                                       # вилка защёлки 5
        for dw in (-0.0205, 0.0175):
            pl(bm, o0 + WW * dw, e, UP, WW, rpoly([(-0.0003, -0.0175), (0.036, -0.0175), (0.036, 0.006), (-0.0003, 0.016)], [0.0003, 0.006, 0.010, 0.0003], 4), 0.003, [circ(0.0255, -0.004, 0.0042, 14)])
        pl(bm, o0 + WW * -0.0205 - UP * 0.0175, e, WW, UP, rect(0.0, 0.0, 0.034, 0.041), 0.003)
        for w in (0.156, 0.528):                                         # ножки с отверстием под пробку 416-54-21710
            pl(bm, P(0.0 if s == 0 else BL, -0.026, w) - UW * (0 if s == 0 else T), WW, UP, UW, rpoly(rect(-0.022, 0.0, 0.022, 0.0262), [0.008, 0.008, 0.0004, 0.0004], 4), T, [circ(0.0, 0.012, 0.0056, 14)])
    for w, h in ENDB:
        E.boss(bm, P(T, h, w), UW, 0.012, 0.0105, 0.010)
    for w in RW:
        for d in (-0.060, 0.060):
            E.boss(bm, P(T, RH, w + d), UW, 0.010, 0.0085, 0.008)
    for u, w in POST:
        E.boss(bm, P(u, T, w), UP, 0.050, 0.0090, 0.010, depth=0.025)
    pl(bm, P(T - 0.0002, 0.2655, 0.620), WW, UW, UP, rpoly(rect(-0.013, 0.0, 0.013, 0.028), [0.0004, 0.0004, 0.006, 0.006], 4), 0.0023, [circ(0.0, 0.016, 0.0033, 10)])   # полка предохранителя 22
    FST.nut(bm, _p(P(T + 0.0158, 0.2656, 0.620)), -UP, 0.006, 0.0045, conv=_bl)
    out.append(obj(coll, M, "battery_case", "561-84-8A470", G3, bm, "ext_yellow"))
    # уголки: 2 задних приварены к ящику, 2 передних — поз. 8 на болтах
    for c in PAIR:
        for front in (True, False):
            bm = new(); w0 = 0.0555 if front else 0.6240; hh = [(-0.075, 0.034), (-0.026, 0.022), (0.0, 0.037), (0.0, 0.017), (0.026, 0.022), (0.075, 0.034)]
            pl(bm, P(c, T + 0.0001, w0), UW, UP, WW, rpoly([(-0.092, 0.0), (0.092, 0.0), (0.092, 0.036), (0.050, 0.052), (-0.050, 0.052), (-0.092, 0.036)], [0.0004, 0.0004, 0.008, 0.012, 0.012, 0.008], 4), 0.0045, [circ(a, b, 0.0060, 14) for a, b in hh])
            if front:
                pl(bm, P(c, T + 0.0001, 0.0060), UW, WW, UP, rpoly(rect(-0.092, 0.0, 0.092, 0.0497), [0.010, 0.010, 0.0004, 0.0004], 4), 0.0045, [circ(d, 0.024, 0.0068, 14) for d in (-0.055, 0.055)])
                out.append(obj(coll, M, "battery_angle", "561-54-81481", G3, bm, "ext_black"))
                for d in (-0.055, 0.055):
                    out += E.bolt(coll, M, G3, "01010-81225", "01643-31232", 0.012, 0.025, P(c + d, T + 0.0046, 0.030), UP)
            else:
                pl(bm, P(c, T + 0.0001, 0.5870), UW, WW, UP, rpoly(rect(-0.092, 0.0, 0.092, 0.0372), [0.008, 0.008, 0.0004, 0.0004], 4), 0.0045)
                out.append(obj(coll, M, "battery_angle_rear", "561-84-8A470", G3, bm, "ext_yellow"))
    # крышка 4: лист со ступенькой, 3 языка в пазы пола
    bm = new(); t = 0.0023; Q = path2([(-0.0005, 0.0150), (-0.0005, 0.2060), (-0.0155, 0.2150), (-0.0155, 0.2620), (-0.0005, 0.2710), (-0.0005, 0.3190)], [0.006, 0.006, 0.006, 0.006], 4); S = Q[-1][0]; s2 = S - (0.3190 - 0.2982)
    ey = [(0.039 + 0.0032, 0), (0.295 + 0.0032, 0)]; hs = []
    X.bent(bm, rpoly(rect(0, 0.0045, S, BL - 0.0045), 0.004, 3), [circ(q, u, 0.0068, 14) for q in (0.0422 - 0.015, s2) for u in (T + 0.0133, BL - T - 0.0133)], t, Q, lambda a, b, v: P(v, b, a), r=0.0005)
    for a, b in SLOTS:
        q = path2([(-0.0018, 0.0300), (-0.0018, 0.0125), (0.0245, 0.0125), (0.0245, -0.0140)], [0.006, 0.006], 5); s = q[-1][0]
        X.bent(bm, rpoly(rect(0, a + 0.004, s, b - 0.004), 0.004, 3), [], t, q, lambda x, y, v: P(v, y, x), r=0.0005)
    out.append(obj(coll, M, "battery_cover_front", "561-54-81660", G3, bm, "ext_yellow"))
    for u in (T + 0.0133, BL - T - 0.0133):
        out += E.bolt(coll, M, G3, "01010-81225", "01643-31232", 0.012, 0.025, P(u, 0.0422, -0.0029), -WW) + E.bolt(coll, M, G3, "01010-81225", "01643-31232", 0.012, 0.025, P(u, 0.2982, -0.0029), -WW)
    for u, w in MB:
        out += E.bolt(coll, M, G3, "01010-81225", "01643-31232", 0.012, 0.025, P(u, 0.0, w), UP)
    for u, h in WALLH[:4]:
        out.append(E.grommet(coll, M, G3, "08037-03614", P(u, h, D), WW, 0.0225, T, 0.0125))
    out.append(E.grommet(coll, M, G3, "08037-02512", P(WALLG[0], WALLG[1], D), WW, 0.0165, T, 0.0065)); out.append(E.grommet(coll, M, G3, "08037-02512", P(1.408, 0, 0.625), UP, 0.0165, T, 0.0065))
    # полосы 12 под батареями
    for c in PAIR:
        for d in (-BWX / 2, BWX / 2):
            for e in (-0.0725, 0.0725):
                bm = new(); E.box(bm, P(c + d + e, T + 0.0033, BW0 + BLX / 2), UW, WW, UP, 0.0235, 0.500, 0.0064, 0.0015); out.append(obj(coll, M, "battery_cushion", "08007-23549", G3, bm, "ext_rubber", 1200.0))
    # утеплители 18, 19, 16
    bm = new(); tf = 0.010; u0, u1, hb, ht = 0.268, 1.539, 0.013, 0.2945; q = [(u0, hb)]
    for a in (0.394, 0.679, 0.968):
        q += [(a - 0.012, hb), (a - 0.012, hb + 0.014), (a + 0.012, hb + 0.014), (a + 0.012, hb)]
    pol = q + [(u1, hb), (u1, 0.2350), (1.297, 0.2350), (1.297, ht), (u0, ht)]
    pol = [(a, max(b, 0.058) if False else b) for a, b in pol]; hs = [circ(u, h, 0.0135, 16) for u, h in WALLB if u > u0 + 0.02 and h > 0.05 and not (u > 1.297 and h > 0.22)] + [circ(0.925, 0.273, 0.0135, 16)]
    pl(bm, P(0, 0, D - 0.0003 - tf), UW, UP, WW, pol, tf, hs, r=0.001); out.append(obj(coll, M, "insulation_rear", "561-84-86331", G3, bm, "el_foam", 60.0)); bm = new()
    pol = [(0.026, 0.006), (0.648, 0.006), (0.648, 0.222), (0.318, 0.222), (0.318, 0.230), (0.648, 0.230), (0.648, 0.305), (0.026, 0.305)]
    pl(bm, P(BL - T - 0.0003 - tf, 0, 0), WW, UP, UW, pol, tf, [circ(w, h, 0.012, 14) for w, h in ((0.526, 0.071), (0.568, 0.071))][:0] + [X.stadium(0.547, 0.071, 0.072, 0.026)], r=0.001); out.append(obj(coll, M, "insulation_side", "561-84-86340", G3, bm, "el_foam", 60.0)); bm = new()
    pl(bm, P(0, 0, T + 0.0098), UW, UP, WW, rect(0.050, 0.060, 1.517, 0.300), tf, r=0.001); out.append(obj(coll, M, "insulation_front", "561-84-86310", G3, bm, "el_foam", 60.0))
    # пробки ножек (рис. 227 поз. 5)
    for s in (0, 1):
        for w in (0.156, 0.528):
            bm = new(); e = -UW if s == 0 else UW; E.turn(bm, P(0.0 if s == 0 else BL, -0.014, w) + e * 0.0001, e, [(0, -0.0085), (0.0050, -0.0085), (0.0061, -0.0062), (0.0054, -0.0036), (0.0054, 0.0), (0.0095, 0.0), (0.0085, 0.0028), (0, 0.0034)], 20); out.append(obj(coll, M, "plug", "416-54-21710", G11, bm, "ext_rubber", 1150.0))
    return out


def _p(p):
    return V(p)


# ================================================================ крышка ящика (в составе 561-84-8A470), петли, защёлки, упор
def lid(coll, M):
    """Крышка на трёх петлях сзади: отбортовка 30 мм, усилитель, ручка на передней кромке; защёлки 09450-00000 по торцам; упор 569-54-61480 слева."""
    out = []; L = []; bm = new(); t = 0.0023; yt = BH + 0.0065; g = 0.0050; a0, a1, b0, b1 = -g - t, BL + g + t, -0.0235, BW - 0.0002
    pl(bm, P(0, yt, 0), UW, WW, UP, rect(a0, b0, a1, b1), t)
    pl(bm, P(0, yt - 0.030, b0), UW, UP, WW, rect(a0, 0.0, a1, 0.0302), t)
    for u in (a0, a1 - t):
        pl(bm, P(u, yt - 0.030, b0), WW, UP, UW, rpoly(rect(t - 0.0002, 0.0, b1 - b0, 0.0302), [0.0004, 0.010, 0.0004, 0.0004], 4), t)
    q = path2([(0.300, yt - 0.0003), (0.311, yt - 0.0003), (0.311, yt - 0.014), (0.339, yt - 0.014), (0.339, yt - 0.0003), (0.350, yt - 0.0003)], [0.002] * 4, 3); s = q[-1][0]    # усилитель-шляпа между утеплителями 16 и 17
    X.bent(bm, rect(0, 0.020, s, BL - 0.020), [], 0.0016, [(a, b, c, d) for a, b, c, d in q], lambda a, b, v: P(v, b - 0.0018, a), r=0.0002)
    for u in (0.535, 1.033):                                             # лапки ручки
        pl(bm, P(u - 0.014, yt - 0.026, b0 - 0.0030), UW, UP, WW, rpoly(rect(0, 0, 0.028, 0.022), 0.004, 3), 0.0032)
    X.tube(bm, [P(0.535, yt - 0.015, b0 - 0.0015), P(0.535, yt - 0.015, b0 - 0.046), P(1.033, yt - 0.015, b0 - 0.046), P(1.033, yt - 0.015, b0 - 0.0015)], 0.006, 0.020, 14)
    for s_ in (0, 1):                                                    # зацепы защёлок: вилка с прорезью под шейку
        e = -UW if s_ == 0 else UW; o0 = P(a0 if s_ == 0 else a1, 0.2875, 0.156)
        pl(bm, o0, e, WW, UP, [(-0.0003, -0.021), (0.036, -0.021), (0.036, -0.0085), (0.0100, -0.0085), (0.0100, 0.0085), (0.036, 0.0085), (0.036, 0.021), (-0.0003, 0.021)], 0.0045)
        pl(bm, o0 + UP * 0.0002, WW, UP, e, rpoly(rect(-0.021, 0.0, 0.021, 0.0350), [0.0004, 0.0004, 0.006, 0.006], 3), 0.0030)
        for d in (-0.021, 0.018):
            pl(bm, o0 + WW * d, e, UP, WW, [(0.0, 0.0040), (0.026, 0.0040), (0.0, 0.0280)], 0.003)
    pl(bm, P(BL - 0.024, yt - 0.052, 0.236), WW, UP, UW, rpoly(rect(0.0, 0.0, 0.150, 0.0518), [0.008, 0.008, 0.0004, 0.0004], 4), 0.0023, [X.stadium(0.075, 0.016, 0.112, 0.0095)])   # планка с прорезью под упор 9
    L.append(obj(coll, M, "battery_lid", "561-84-8A470", G3, bm, "ext_yellow"))
    for pn, w0, w1 in (("561-84-86310", 0.006, 0.296), ("561-84-86320", 0.354, 0.644)):
        bm = new(); pl(bm, P(0, yt - 0.0103, 0), UW, WW, UP, rect(0.050, w0, 1.517, w1), 0.010, r=0.001); L.append(obj(coll, M, "insulation_lid", pn, G3, bm, "el_foam", 60.0))
    for u in (a0 + t + 0.0002, a1 - t - 0.0046):
        bm = new(); E.box(bm, P(u + 0.0022, yt - 0.0235, 0.330), WW, UP, UW, 0.600, 0.0120, 0.0044, 0.001); L.append(obj(coll, M, "lid_seal", "566-54-8A940", G3, bm, "ext_rubber", 300.0))
    # петли: карта на стенке (3 винта-заклёпки), карта на крышке, ось
    hy, hw = BH + 0.0085, BW + 0.0082
    for u in HNG:
        ba, bb = new(), new()
        pl(ba, P(u, 0, BW + 0.0001), UW, UP, WW, rpoly(rect(-0.066, 0.287, 0.066, hy - 0.0066), 0.003, 3), 0.0028, [circ(d, 0.303, 0.0034, 10) for d in (-0.047, 0.0, 0.047)])
        pl(bb, P(u, yt + t + 0.0001, 0), UW, WW, UP, rpoly(rect(-0.066, BW - 0.030, 0.066, hw - 0.0066), 0.003, 3), 0.0028)
        for k, (a, b) in enumerate(((-0.066, -0.0402), (-0.0398, -0.0132), (-0.0128, 0.0128), (0.0132, 0.0398), (0.0402, 0.066))):
            E.pipe(ba if k % 2 == 0 else bb, P(u + a, hy, hw), UW, 0.0062, 0.0032, b - a, 16)
            if k % 2 == 0:                                               # язычки карт к своим звеньям
                pl(ba, P(u + a, hy - 0.0068, BW + 0.0001), UW, UP, WW, rect(0, 0, b - a, 0.0060), 0.0028)
            else:
                pl(bb, P(u + a, yt + t + 0.0001, hw - 0.0068), UW, WW, UP, rect(0, 0, b - a, 0.0033), 0.0028)
        E.cyl(ba, P(u - 0.0672, hy, hw), UW, 0.0030, 0.1344, 14, 0.0005)
        for d in (-0.047, 0.0, 0.047):                                   # заклёпки карты: видны изнутри (рис. 219)
            E.turn(ba, P(u + d, 0.303, BW - T - 0.0030), WW, [(0, 0), (0.0045, 0.0), (0.0060, 0.0014), (0.0060, 0.0029), (0.0032, 0.0029), (0.0032, 0.0092), (0.0055, 0.0092), (0.0040, 0.0118), (0, 0.0122)], 14)
        out.append(obj(coll, M, "battery_lid_hinge", "561-54-81470", G3, ba, "ext_yellow")); L.append(obj(coll, M, "battery_lid_hinge_leaf", "561-54-81470", G3, bb, "ext_yellow"))
    for o in L:
        X.joint(o, "battery_lid", "rot", P(0, hy, hw), -EX, 0.0, 62.0, "Крышка ящика батарей: 0 — закрыта, 62° — открыта, держит упор 569-54-61480")
    # защёлки: резиновая тяга, палец 09450-00002, шплинт
    for s_ in (0, 1):
        e = -UW if s_ == 0 else UW; q = P(0.0 if s_ == 0 else BL, 0.174, 0.156) + e * 0.0255
        out += catcher(coll, M, G3, q, UP, e, WW, 0.1325, "battery_latch_%s" % ("L" if s_ else "R"), "Защёлка крышки ящика батарей")
    # упор 9: нижний конец в проушине стенки (сзади слева), верхний — в прорези планки крышки
    bm = new(); a = P(BL - T - 0.040, 0.262, 0.520); pl(bm, P(BL - T - 0.0440, 0.247, 0.508), WW, UP, UW, rpoly(rect(0, 0, 0.026, 0.030), 0.006, 3), 0.0032, [circ(0.012, 0.015, 0.0048, 14)]); X.boxv(bm, P(BL - T - 0.0440, 0.247, 0.5335), UW, UP, WW, 0.0338, 0.030, 0.0032)
    out.append(obj(coll, M, "stay_lug", "561-84-8A470", G3, bm, "ext_yellow")); bm = new(); b = P(BL - 0.0405, yt - 0.036, 0.262)
    ax = UW; X.tube(bm, [a - ax * 0.0140, a + ax * 0.0060 - ax * 0.0130 + ax * 0.0, ] if False else [a + ax * 0.0100, a - ax * 0.0090, b - ax * 0.0060, b + ax * 0.0260], 0.0042, 0.010, 12); out.append(obj(coll, M, "lid_stay", "569-54-61480", G3, bm, "ext_zinc"))
    for c in (V((P(BL - T - 0.0407, 0, 0).x, a.y, a.z)), V((P(BL - 0.0216, 0, 0).x, b.y, b.z))):
        bm = new(); FST.ring_washer(bm, _p(c), ax, 0.0050, 0.010, 0.002, conv=_bl); out.append(obj(coll, M, "washer", "01643-31032", G3, bm, "zinc"))
        out.append(cotter(coll, M, G3, "04050-13020", c + ax * 0.0040, UP, WW, 0.0014, 0.014))
    return out + L


def cotter(coll, M, fig, pn, p, a, side, r, L):
    """Шплинт: два полукруглых усика (общий прут, согнутый кольцом), концы разведены."""
    a, s = V(a).normalized(), V(side).normalized(); bm = new(); R = 2.1 * r; q = [p - a * (L * 0.62) + s * (3.0 * r), p - a * (L * 0.50) + s * r * 0.55, p + a * (L * 0.42) + s * r * 0.55]
    ring = [p + a * (L * 0.42 + R + R * math.sin(t)) + s * (R * math.cos(t)) for t in [-1.05 + (2 * 1.05 + math.pi) * k / 10 for k in range(11)]]
    q2 = [p + a * (L * 0.42) - s * r * 0.55, p - a * (L * 0.50) - s * r * 0.55, p - a * (L * 0.62) - s * (3.0 * r)]
    E.sweep(bm, E.thin(q + ring + q2), r * 0.52, 0.0, 8); return obj(coll, M, "cotter_pin", pn, fig, bm, "ext_zinc")


def catcher(coll, M, fig, q, up, out_, side, L, node, func):
    """Резиновая защёлка 09450-00000 по фото изготовителя: проушина 31 мм, лента, шар Ø28, Т-ручка 60 мм; палец 09450-00002 со шплинтом. q — ось пальца."""
    out = []; up, e, s = V(up), V(out_), V(side); bm = new()
    E.pipe(bm, q - s * 0.0155, s, 0.0085, 0.0042, 0.031, 24, 0.001)
    sec = [(0.0075, 0.0150, 0.0050), (0.022, 0.0125, 0.0046), (0.055, 0.0100, 0.0043), (0.095, 0.0080, 0.0042), (L - 0.012, 0.0072, 0.0048)]; rg = []
    for h, wx, wy in sec:
        rg.append([bm.verts.new(_bl(q + up * h + s * (wx * _sg(math.cos(t))) + e * (wy * _sg(math.sin(t))))) for t in [2 * math.pi * k / 20 for k in range(20)]])
    for A, B in zip(rg, rg[1:]):
        for k in range(20):
            bm.faces.new((A[k], A[(k + 1) % 20], B[(k + 1) % 20], B[k]))
    bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1])
    E.turn(bm, q + up * (L - 0.0140), up, [(0, 0), (0.0070, 0.0014)] + [(0.0140 * math.sin(t), 0.0140 - 0.0140 * math.cos(t)) for t in [0.9 + 1.45 * k / 8 for k in range(9)]] + [(0.0068, 0.0262), (0.0072, 0.0330), (0, 0.0332)], 24)
    A = [q + up * (L + 0.0245 - 0.0055 * (k / 6) ** 2 * 1.4) + s * (0.0300 * k / 6) for k in range(-6, 7)]; E.sweep(bm, A, 0.0058, 0.0, 12)
    for g in (-1, 1):
        E.turn(bm, A[0 if g < 0 else -1] - s * (g * 0.0040), s * g, [(0, 0), (0.0058, 0.0), (0.0064, 0.0045), (0.0045, 0.0085), (0, 0.0098)], 14)
    c = obj(coll, M, "catcher", "09450-00000", fig, bm, "ext_rubber", 1150.0); X.joint(c, node, "rot", q, s, 0.0, 95.0 if e.dot(up.cross(s)) >= 0 else -95.0, func + ": 0 — застёгнута, крайнее — снята с зацепа"); out.append(c); bm = new()
    E.turn(bm, q - s * 0.0262, s, [(0, 0), (0.0060, 0), (0.0070, 0.001), (0.0070, 0.0050), (0.0040, 0.0050), (0.0040, 0.0500), (0.0034, 0.0508), (0, 0.0508)], 20); out.append(obj(coll, M, "catcher_pin", "09450-00002", fig, bm, "ext_zinc"))
    out.append(cotter(coll, M, fig, "04050-11610", q + s * 0.0226 - up * 0.0, up, e, 0.0010, 0.012)); return out


def _sg(v, k=0.62):
    return math.copysign(abs(v) ** k, v)


# ================================================================ батареи 08003-3190H
def terminals(c):
    """Место выводов по W — у заднего торца батареи (рис. 217)."""
    w = BW0 + BLX - 0.052
    return w


def batteries(coll, M):
    """4 батареи 12 В 200 А·ч: корпус с перегородками, крышка с ручками и 6 пробками, 6 банок (блоки пластин, мостики, перемычки), электролит, выводы."""
    out = []; hc, ht, tw = 0.220, 0.2300, 0.0045
    for ip, c in enumerate(PAIR):
        for k, s in enumerate((-1, 1)):
            u0 = c + (s - 1) / 2 * BWX + 0.0006; u1 = u0 + BWX - 0.0012; uc = (u0 + u1) / 2; w0, w1 = BW0, BW0 + BLX; y0 = BBOT; mir = 1; bat = "battery%d" % (2 * ip + k + 1)
            # корпус: стенки, дно, 5 перегородок — одно тело (плита с карманами)
            bm = new(); cw = (BLX - tw * 7) / 6; cells = [(w0 + tw + i * (cw + tw), w0 + tw + i * (cw + tw) + cw) for i in range(6)]
            pl(bm, P(0, y0, 0), UW, WW, UP, rpoly(rect(u0, w0, u1, w1), 0.006, 4), tw, r=0.001); hs = [rpoly(rect(u0 + tw, a, u1 - tw, b), 0.002, 2) for a, b in cells]
            pl(bm, P(0, y0 + tw - 0.0001, 0), UW, WW, UP, rpoly(rect(u0, w0, u1, w1), 0.006, 4), hc - tw, hs, r=0.0004)
            for q in (w0 - 0.0016, w1):
                for d in (0.055, 0.110, 0.165):
                    pl(bm, P(u0 + 0.018, y0 + d, q - 0.0002), UW, UP, WW, rect(0, 0, BWX - 0.037, 0.0020), 0.0018)
            out.append(_n(obj(coll, M, "battery_case_plastic", "08003-3190H", G1, bm, "el_case", E.PP), bat))
            # крышка: плоская часть с отверстиями горловин, ручки по торцам, буртики выводов
            bm = new(); vents = [(u0 + (0.100 if i % 2 == 0 else 0.164), (a + b) / 2) for i, (a, b) in enumerate(cells)]; wt = terminals(c); tp = [(uc + mir * -0.078, wt, 1), (uc + mir * 0.078, wt, -1)]
            pl(bm, P(0, y0 + hc + 0.0002, 0), UW, WW, UP, rpoly(rect(u0 - 0.0004, w0 - 0.0014, u1 + 0.0004, w1 + 0.0014), 0.007, 4), 0.010, [circ(a, b, 0.0132, 20) for a, b in vents] + [circ(a, b, 0.0112, 18) for a, b, _ in tp], r=0.002)
            for a, b, _ in tp:
                E.pipe(bm, P(a, y0 + hc + 0.0100, b), UP, 0.0165, 0.0112, 0.0060, 24, 0.0008)
            for q, dq in ((w0 + 0.0045, 1), (w1 - 0.0045, -1)):
                X.tube(bm, [P(uc - 0.050, y0 + hc + 0.0080, q), P(uc - 0.050, y0 + hc + 0.0440, q), P(uc + 0.050, y0 + hc + 0.0440, q), P(uc + 0.050, y0 + hc + 0.0080, q)], 0.0060, 0.014, 12)
            out.append(_n(obj(coll, M, "battery_top", "08003-3190H", G1, bm, "el_lid", E.PP), bat))
            for a, b in vents:                                            # пробки с газоотводом
                bm = new(); E.turn(bm, P(a, y0 + hc - 0.0080, b), UP, [(0, 0.0), (0.0085, 0.0), (0.0105, 0.0020), (0.0105, 0.0175), (0.0127, 0.0175 + 0.0010), (0.0127 + 0.0046, 0.0190), (0.0173, 0.0275), (0.0155, 0.0295), (0.0030, 0.0295), (0.0015, 0.0290), (0, 0.0290)], 24, None, None); out.append(_n(obj(coll, M, "battery_vent_plug", "08003-3190H", G1, bm, "el_lid", E.PP), bat))
            # банки
            bp, bn, bs, bl, ba = new(), new(), new(), new(), new(); np_, h0, h1 = 13, y0 + tw + 0.008, y0 + 0.170; tpv, tnv = 0.0021, 0.0016; nn = np_ + 1
            for i, (a, b) in enumerate(cells):
                pit = (cw - 0.004 - tnv) / (2 * np_); st = a + 0.002; flip = 1 if (i % 2 == 0) == (mir > 0) else -1; up_, un_ = uc + flip * 0.060, uc - flip * 0.060
                for j in range(nn):
                    X.boxv(bn, P(u0 + 0.0085, h0, st + 2 * j * pit), UW, UP, WW, BWX - 0.0185, h1 - h0, tnv)
                    X.boxv(bn, P(un_ - 0.010, h1 - 0.0002, st + 2 * j * pit), UW, UP, WW, 0.020, 0.0132, tnv)
                for j in range(np_):
                    w_ = st + (2 * j + 1) * pit; X.boxv(bp, P(u0 + 0.0085, h0, w_), UW, UP, WW, BWX - 0.0185, h1 - h0, tpv - 0.0006); X.boxv(bp, P(up_ - 0.010, h1 - 0.0002, w_), UW, UP, WW, 0.020, 0.0132, tpv - 0.0006)
                for j in range(2 * np_):
                    g0 = st + j * pit + (tnv if j % 2 == 0 else tpv - 0.0006); X.boxv(bs, P(u0 + 0.0055, h0 - 0.0030, g0 + 0.0001), UW, UP, WW, BWX - 0.0125, h1 - h0 + 0.0055, max(0.0004, pit - (tnv if j % 2 == 0 else tpv - 0.0006) - 0.0002))
                for u_ in (up_, un_):                                    # мостики пластин
                    X.boxv(bl, P(u_ - 0.0115, h1 + 0.0128, a + 0.0010), UW, UP, WW, 0.023, 0.010, cw - 0.0020)
                if i < 5:                                                # перемычка через перегородку: «плюс» банки к «минусу» следующей
                    f2 = 1 if ((i + 1) % 2 == 0) == (mir > 0) else -1; un2 = uc - f2 * 0.060
                    X.boxv(bl, P(up_ - 0.009, h1 + 0.0226, b - 0.012), UW, UP, WW, 0.018, 0.0100, 0.0115); X.boxv(bl, P(un2 - 0.009, h1 + 0.0226, cells[i + 1][0] + 0.0005), UW, UP, WW, 0.018, 0.0100, 0.0115)
                X.boxv(ba, P(u0 + tw + 0.0002, y0 + tw + 0.0002, a + 0.0002), UW, UP, WW, BWX - 0.0012 - 2 * tw - 0.0004, h1 + 0.015 - y0 - tw, cw - 0.0004)
            for tg, b_, mt, rho in (("battery_plates_pos", bp, "el_plate_pos", 9000.0 * 0.62), ("battery_plates_neg", bn, "el_plate_neg", 9000.0 * 0.58), ("battery_separators", bs, "el_sep", 400.0), ("battery_straps", bl, "el_lead", E.LEAD)):
                out.append(_n(obj(coll, M, tg, "08003-3190H", G1, b_, mt, rho), bat))
            o = _n(obj(coll, M, "battery_electrolyte", "08003-3190H", G1, ba, "el_acid", E.ACID * 0.55), bat); o.hide_render = True; o["note"] = "Электролит 1,28 г/см³ (+20 °C, полный заряд); объём — между пластинами; на кадрах скрыт"; out.append(o)
            for a, b, sg in tp:                                          # выводы: конус JIS D (плюс Ø19,5…17,9 / минус Ø17,9…16,3 мм, высота 17)
                bm = new(); r0 = 0.00975 if sg > 0 else 0.00895; hb_ = h1 + 0.0231; E.turn(bm, P(a, hb_, b), UP, [(0, 0), (0.0100, 0.0), (0.0100, y0 + hc + 0.0162 - hb_), (r0, y0 + hc + 0.0165 - hb_), (r0 - 0.0008, y0 + hc + 0.0325 - hb_), (r0 - 0.0018, y0 + hc + 0.0335 - hb_), (0, y0 + hc + 0.0335 - hb_)], 28)
                out.append(_n(obj(coll, M, "battery_post_%s" % ("pos" if sg > 0 else "neg"), "08003-3190H", G1, bm, "el_lead", E.LEAD), bat))
                out += terminal(coll, M, a, y0 + hc + 0.0163, b, sg, r0, bat)
    return out


def _n(o, bat):
    o["battery"] = bat; return o


def terminal(coll, M, u, h, w, sg, r0, bat):
    """Клемма 08000-00020 (+) / 08000-00021 (−): латунное разрезное кольцо под конус, стяжной болт М8, шпилька М10 вверх под наконечник кабеля."""
    pn = "08000-00020" if sg > 0 else "08000-00021"; out = []; bm = new(); c = P(u, h, w); d = -WW if False else WW * -1.0; N = 26; gap = 0.18
    ro = r0 + 0.0052; ri = r0 + 0.0001; an = [-math.pi / 2 + gap + (2 * math.pi - 2 * gap) * k / N for k in range(N + 1)]
    pol = [(ro * math.cos(t), ro * math.sin(t)) for t in an] + [(ri * math.cos(t), ri * math.sin(t)) for t in an[::-1]]
    pl(bm, c, UW, WW, UP, pol, 0.0145, r=0.0008)
    for s in (-1, 1):                                                    # щёки стяжки спереди
        x0 = s * 0.0022; pl(bm, c + UW * (x0 if s > 0 else x0 - 0.0062) + UP * 0.0005, -WW, UP, UW, rpoly(rect(ro - 0.0025, 0.0, ro + 0.0170, 0.0135), 0.003, 3), 0.0062, [circ(ro + 0.0090, 0.0068, 0.0043, 14)])
    pl(bm, c + WW * (ro - 0.0012), UW, WW, UP, rpoly(rect(-0.0115, 0.0, 0.0115, 0.0255), [0.0004, 0.0004, 0.008, 0.008], 4), 0.0145, r=0.0008)
    out.append(_n(obj(coll, M, "battery_terminal", pn, G1, bm, "el_brass", 8500.0), bat)); bm = new(); q = c - WW * (ro + 0.0090) + UP * 0.0073
    FST.bolt(bm, _p(q - UW * 0.0085), -UW, 0.008, 0.026, conv=_bl); FST.nut(bm, _p(q + UW * 0.0085), UW, 0.008, 0.0065, conv=_bl); out.append(_n(obj(coll, M, "battery_terminal_bolt", pn, G1, bm, "zinc"), bat)); bm = new()
    s0 = stud_c(u, h, w, r0); FST.stud(bm, _p(s0 - UP * 0.0002), UP, 0.010, 0.0200, conv=_bl); out.append(_n(obj(coll, M, "battery_terminal_stud", pn, G1, bm, "zinc"), bat)); bm = new()
    FST.nut(bm, _p(s0 + UP * 0.0052), UP, 0.010, 0.0080, conv=_bl); out.append(_n(obj(coll, M, "battery_terminal_nut", pn, G1, bm, "zinc"), bat)); return out


def stud_c(u, h, w, r0):
    """Ось шпильки М10 на клемме (верх площадки)."""
    return P(u, h + 0.0145, w + (r0 + 0.0052 - 0.0012) + 0.0135)


def post(i, sg):
    """Опорная точка наконечника на клемме батареи i (0…3): sg +1 / −1."""
    c = PAIR[i // 2]; s = -1 if i % 2 == 0 else 1; mir = 1; u0 = c + (s - 1) / 2 * BWX + 0.0006; uc = u0 + (BWX - 0.0012) / 2; r0 = 0.00975 if sg > 0 else 0.00895
    return stud_c(uc + mir * (-0.078 if sg > 0 else 0.078), BBOT + 0.220 + 0.0163, terminals(c), r0)


# ================================================================ крепление батарей (рис. 218)
def stay(coll, M):
    """Балка 281-06-14170 над стыком пары на двух вертикальных тягах 14161 и держатели 421-06-11221 по наружным кромкам на косых тягах 565-56-12440."""
    out = []; top = BBOT + 0.2302 + 0.0004
    for c in PAIR:
        yb = top + 0.0010; w0, w1 = 0.0340, 0.6310; bm = new(); q = path2([(-0.034, 0.030), (-0.027, 0.0), (0.027, 0.0), (0.034, 0.030)], [0.005, 0.005], 4); s = q[-1][0]
        n0 = len(bm.verts); X.bent(bm, [(0.0, w0 + 0.052), (0.028, w0), (s - 0.028, w0), (s, w0 + 0.052), (s, w1 - 0.052), (s - 0.028, w1), (0.028, w1), (0.0, w1 - 0.052)], [circ(s / 2, w, 0.0056, 14) for w in (WF, WR)], 0.0032, q, lambda a, b, v: P(c + a, yb + b, v), r=0.0006)
        for a, b in ((0.205, 0.120),):                                   # приварной вкладыш жёлоба (рис. 218)
            pl(bm, P(c, yb + 0.0033, a), UW, WW, UP, rect(-0.0225, 0, 0.0225, b), 0.0030)
        E.pipe(bm, P(c, yb + 0.0033, 0.430), UP, 0.0110, 0.0052, 0.016, 20, 0.0008)
        out.append(obj(coll, M, "battery_clamp", "281-06-14170", G2, bm, "ext_black"))
        for w, sg in ((WF, 1), (WR, -1)):
            out += hook(coll, M, "281-06-14161", P(c, T + 0.037, w), P(c, yb + 0.0033, w), WW * (0.0125 if sg > 0 else 0.0165), 0.030, "01643-31032", "01580-11008")
        for s_ in (-1, 1):
            ue = c + s_ * (BWX - 0.004); ang = math.atan2(0.215, 0.232); dr = (UW * (s_ * math.cos(ang)) + UP * math.sin(ang)).normalized(); nn = (UW * (s_ * -math.sin(ang)) + UP * math.cos(ang)).normalized()
            # держатель: уголок полками вниз-наружу по верхней кромке корпуса, лапки на торцах перпендикулярны тягам
            bm = new(); e0 = P(ue + s_ * 0.0075, top + 0.0010, 0.0); L0, L1 = 0.0360, 0.6290
            pl(bm, e0 + WW * 0.0572, -UW * s_, WW, UP, rect(0.0, 0.0, 0.030, 0.5310), 0.0030); pl(bm, e0 + WW * 0.0572 + UP * 0.0030, WW, -UP, UW * s_, rect(0.0, 0.0, 0.5310, 0.030), 0.0030)
            for w, a in ((L0, 1), (L1 - 0.034, -1)):
                b0 = P(c + s_ * 0.026, T + 0.022, WF if a > 0 else WR); lt = ((e0 - b0).dot(UP) + 0.004) / dr.dot(UP); cc = b0 + dr * lt; cc = V((cc.x, cc.y, P(0, 0, WF if a > 0 else WR).z))
                pl(bm, cc, WW, nn, dr, rpoly(rect(-0.013 if a > 0 else -0.0318, -0.022, 0.0122 if a > 0 else 0.0083, 0.017), 0.004, 3), 0.0045, [circ(0.0, 0.0, 0.0056, 14)])
                pl(bm, e0 + WW * (0.0604 if a > 0 else 0.5850) - UP * 0.027, UW * s_, UP, WW * -1 if a > 0 else WW, [(-0.020, 0.030), (0.0032, 0.030), (0.0230, 0.0), (0.0, 0.0)], 0.0032)
            for w, sg in ((WF, 1), (WR, -1)):
                b0 = P(c + s_ * 0.026, T + 0.022, w); lt = ((e0 - b0).dot(UP) + 0.004) / dr.dot(UP); hook_top = b0 + dr * (lt + 0.0046)
                out += hook(coll, M, "565-56-12440", b0 - dr * 0.0, hook_top, WW * (0.0125 if sg > 0 else 0.0165), 0.030, "01643-31032", "01580-11008")
            out.append(obj(coll, M, "battery_holder", "421-06-11221", G2, bm, "ext_black"))
    return out


def hook(coll, M, pn, b, t, he, ext, wpn, npn):
    """Тяга с крюком: ось b → t (опорная плоскость шайбы), крюк от b в сторону he сквозь отверстие уголка; резьба М10, шайба, 2 гайки."""
    out = []; b, t = V(b), V(t); d = (t - b).normalized(); L = (t - b).length; bm = new(); Lt = 0.045; r = 0.0048
    q = E.fillet([b + he - d * 0.0001 + d * 0.0, b, t + d * (ext - Lt)], 0.0085, 7); E.sweep(bm, q, r, 0.0, 14); out.append(obj(coll, M, "battery_rod", pn, G2, bm, "ext_zinc")); bm = new()
    FST.stud(bm, _p(t + d * (ext - Lt + 0.0001)), d, 0.010, Lt, conv=_bl); out.append(obj(coll, M, "battery_rod_thread", pn, G2, bm, "zinc")); bm = new()
    FST.ring_washer(bm, _p(t + d * 0.0001), d, 0.0058, 0.010, 0.002, conv=_bl); out.append(obj(coll, M, "washer", wpn, G2, bm, "zinc"))
    for k in range(2):
        bm = new(); FST.nut(bm, _p(t + d * (0.0023 + 0.0083 * k)), d, 0.010, 0.0080, conv=_bl); out.append(obj(coll, M, "nut", npn, G2, bm, "zinc"))
    return out


# ================================================================ реле (рис. 220)
STACK = {(3, 1): 1, (0, -1): 1}                                        # выводы реле с двумя наконечниками: второй — кабель от батареи
RD = {(3, 1): (UW * 0.10 + WW * 0.99).normalized(), (0, -1): (UW * 0.70 - WW * 0.71).normalized()}       # направление кабеля от батареи на этих выводах
LT = 0.0024                                                            # толщина наконечника 100 мм²


def relay_one(coll, M, i):
    """Реле Mitsuba RC20-014 по фото изготовителя (08088-70000 — батареи, 08088-50000 — аварийного рулевого): силовые выводы вверх, катушка вниз."""
    pn = "08088-70000" if i >= 2 else "08088-50000"; out = []; w = RW[i]; o0 = P(T + 0.010, RH, w); e, f, a = WW, UW, UP; node = "relay%d" % (i + 1)
    N = lambda o: (o.__setitem__("relay", node), o)[1]; Q = lambda x, y, z: o0 + e * x + a * y + f * z                    # x — вдоль стенки, y — вверх по оси, z — от стенки
    # скоба: полки с резиновыми подушками у стенки, полка под катушку выше на 15 мм
    bm = new(); t = 0.0020; q = path2([(-0.0685, 0.0030), (-0.0440, 0.0030), (-0.0370, 0.0180), (0.0370, 0.0180), (0.0440, 0.0030), (0.0685, 0.0030)], [0.004] * 4, 4); S = q[-1][0]
    pol = [(0.0, -0.013), (0.012, -0.0365), (S - 0.012, -0.0365), (S, -0.013), (S, 0.013), (S - 0.012, 0.0365), (0.012, 0.0365), (0.0, 0.013)]
    hs = [circ(S / 2 + d, 0.0, 0.0022, 10) for d in (-0.0305, 0.0305)]; sl = 0.0092
    pol = [(0.0, -0.013), (0.012, -0.0365), (S - 0.012, -0.0365), (S, -0.013), (S, -sl)] + [(S - 0.0085 - sl * math.sin(k), -sl * math.cos(k)) for k in [math.pi * j / 10 for j in range(11)]] + [(S, sl), (S, 0.013), (S - 0.012, 0.0365), (0.012, 0.0365), (0.0, 0.013), (0.0, sl)] + [(0.0085 + sl * math.sin(k), sl * math.cos(k)) for k in [math.pi * j / 10 for j in range(11)]] + [(0.0, -sl)]
    X.bent(bm, X.clean(pol, 1e-4), hs, t, q, lambda x, y, v: Q(x, v, y), r=0.0004); out.append(N(obj(coll, M, "relay_bracket", pn, G4, bm, "el_zincy")))
    for s in (-1, 1):                                                    # подушки-вилки
        bm = new(); ro, rs = 0.0145, 0.0046; pts = [(0.0125, -ro * 0.80), (0.0125, -rs)] + [(-rs * math.sin(k), -rs * math.cos(k)) for k in [math.pi * j / 10 for j in range(11)]] + [(0.0125, rs), (0.0125, ro * 0.80)] + [(-ro * math.cos(k) * 0.93 if False else -ro * math.sin(k), ro * math.cos(k)) for k in [0.60 + (math.pi - 1.2) * j / 12 for j in range(13)]]
        for z0, z1, k in ((0.0002, 0.0029, 1.0), (0.0051, 0.0078, 0.92)):
            X.plate(bm, Q(s * 0.060, 0, z0), e * s, a, f, [(x * (k if x < 0 else 1), y * k if abs(y) > rs + 1e-6 else y) for x, y in pts], z1 - z0, r=0.0006)
        pn2 = [(0.0104, -0.0089), (0.0104, -rs)] + [(-rs * math.sin(k), -rs * math.cos(k)) for k in [math.pi * j / 10 for j in range(11)]] + [(0.0104, rs), (0.0104, 0.0089)] + [(-0.0089 * math.sin(k), 0.0089 * math.cos(k)) for k in [math.pi * j / 12 for j in range(13)]]
        X.plate(bm, Q(s * 0.060, 0, 0.0028), e * s, a, f, X.clean(pn2, 1e-4), 0.0024, r=0.0); out.append(N(obj(coll, M, "relay_pad", pn, G4, bm, "ext_rubber", 1200.0)))
    # магнитопровод (стакан Ø54) с ложементом на заклёпках, контактная головка и крышка катушки, выводы, внутренние детали
    zc = 0.0205 + 0.0275; c0 = Q(0, -0.024, zc); bm = new(); R = 0.0270
    E.turn(bm, c0, a, [(R - 0.0016, 0.0), (R, 0.0), (R, 0.0520), (R - 0.0016, 0.0520)], 44); out.append(N(obj(coll, M, "relay_yoke", pn, G4, bm, "el_zincw"))); bm = new()
    X.plate(bm, Q(0, -0.0175, 0.0202), e, a, f, rpoly(rect(-0.0365, 0.0, 0.0365, 0.036), 0.004, 3), 0.0016, [circ(d, 0.0175, 0.0021, 10) for d in (-0.0305, 0.0305)], r=0.0004)
    for d in (-0.0305, 0.0305):
        E.turn(bm, Q(d, 0, 0.0160), f, [(0, 0), (0.0034, 0.0), (0.0034, 0.0018), (0.0020, 0.0019), (0.0020, 0.0060), (0.0034, 0.0060), (0.0026, 0.0078), (0, 0.0080)], 14)
    out.append(N(obj(coll, M, "relay_saddle", pn, G4, bm, "el_zincw"))); bm = new()
    E.turn(bm, c0 + a * 0.0005, a, [(0.0085, 0.0), (0.0240, 0.0), (0.0240, 0.0015), (0.0225, 0.0015), (0.0225, 0.0400), (0.0240, 0.0400), (0.0240, 0.0415), (0.0085, 0.0415)], 36); out.append(N(obj(coll, M, "relay_coil", pn, G4, bm, "el_enamel", E.COPPER))); bm = new()
    E.cyl(bm, c0 + a * 0.0010, a, 0.0080, 0.0180, 24, 0.0005); out.append(N(obj(coll, M, "relay_core", pn, G4, bm, "el_steel"))); bm = new()
    E.turn(bm, c0 + a * 0.0235, a, [(0, 0), (0.0076, 0), (0.0080, 0.0004), (0.0080, 0.0180), (0.0030, 0.0181), (0.0030, 0.0300), (0, 0.0300)], 24); pg = N(obj(coll, M, "relay_plunger", pn, G4, bm, "el_steel")); out.append(pg); bm = new()
    E.spring(bm, c0 + a * 0.0193, a, 0.0050, 0.0004, 0.0042, 3.0, 14, 6); out.append(N(obj(coll, M, "relay_spring", pn, G4, bm, "el_steel"))); bm = new()
    E.box(bm, c0 + a * 0.0548, e, f, a, 0.0320, 0.0100, 0.0024, 0.002);
    for d in (-0.0125, 0.0125):
        E.cyl(bm, c0 + a * 0.0559 + e * d, a, 0.0038, 0.0018, 16, 0.0003)
    mc = N(obj(coll, M, "relay_contact_bridge", pn, G4, bm, "el_copper", 8900.0)); out.append(mc)
    for o in (pg, mc):
        X.joint(o, node, "lin", c0, a, 0.0, 0.0035, "Реле %s: 0 — контакты разомкнуты, 3,5 мм — замкнуты" % ("батареи" if i >= 2 else "аварийного рулевого"))
    bm = new(); hc = 0.0600                                              # головка: стакан с перегородкой и «домиком» над выводами
    E.turn(bm, c0 + a * 0.0480, a, [(0.0240, 0.0022), (R - 0.0018, 0.0022), (R - 0.0018, 0.0042), (R - 0.0008, 0.0043), (R - 0.0008, 0.0230), (0.0240, 0.0230)], 40)
    X.plate(bm, c0 + a * 0.0705, e, f, a, rpoly([(-0.0305, -0.0145), (-0.0205, -0.0235), (0.0205, -0.0235), (0.0305, -0.0145), (0.0305, 0.0125), (0.0195, 0.0245), (-0.0195, 0.0245), (-0.0305, 0.0125)], 0.002, 3), 0.0200, [rpoly(rect(d - 0.0085, -0.0050, d + 0.0085, 0.0050), 0.001, 2) for d in (-0.0170, 0.0170)], r=0.0012)
    E.box(bm, c0 + a * 0.0755 + f * 0.0265, e, f, a, 0.0030, 0.0075, 0.0450, 0.0010); out.append(N(obj(coll, M, "relay_head", pn, G4, bm, "el_blk", 1500.0))); bm = new()
    E.turn(bm, c0 - a * 0.0180, a, [(0, 0), (0.0205, 0.0), (0.0225, 0.0020), (0.0225, 0.0100), (R - 0.0008, 0.0110), (R - 0.0008, 0.0178), (0.0, 0.0178)], 40)
    E.box(bm, c0 - a * 0.0142 + f * 0.0230, e, f, a, 0.0028, 0.0090, 0.0260, 0.0010); out.append(N(obj(coll, M, "relay_base", pn, G4, bm, "el_blk", 1500.0)))
    for d in (-1, 1):                                                    # медные силовые шины: из окна вверх, полка 90°, болт М8
        bm = new(); x = d * 0.0170; qq = path2([(0.0, 0.0590), (0.0, 0.0980), (0.0200, 0.0980)], [0.0040], 5); s = qq[-1][0]
        X.bent(bm, rpoly(rect(0.0, x - 0.0065, s, x + 0.0065), 0.002, 3), [circ(s - 0.0085, x, 0.0043, 14)], 0.0024, qq, lambda b, y, v: c0 + e * v + a * y + f * (b + 0.0012), r=0.0004)
        E.cyl(bm, c0 + e * (d * 0.0125) + a * 0.0594 + f * 0.0, a, 0.0040, 0.0040, 16) if False else None
        out.append(N(obj(coll, M, "relay_busbar", pn, G4, bm, "el_copper", 8900.0))); bm = new(); q0 = busbar(i, d); st = 0.0026 * STACK.get((i, d), 0)
        FST.nut(bm, _p(q0 - a * 0.0025), -a, 0.008, 0.0065, conv=_bl); out.append(N(obj(coll, M, "relay_terminal_nut", pn, G4, bm, "zinc")))
        bm = new(); FST.ring_washer(bm, _p(q0 + a * (0.0028 + st)), a, 0.0043, 0.0085, 0.0018, conv=_bl); out.append(N(obj(coll, M, "relay_terminal_washer", pn, G4, bm, "zinc"))); bm = new(); FST.bolt(bm, _p(q0 + a * (0.0047 + st)), a, 0.008, 0.0120 + st, conv=_bl); out.append(N(obj(coll, M, "relay_terminal_bolt", pn, G4, bm, "zinc")))
        bm = new(); q1 = coil(i, d); X.plate(bm, q1, e, a, f, rpoly(rect(-0.0045, -0.0055, 0.0045, 0.0092), 0.0015, 3), 0.0008, [circ(0, 0, 0.0022, 12)], r=0.0002); FST.bolt(bm, _p(q1 + f * 0.0018), f, 0.004, 0.0070, conv=_bl); out.append(N(obj(coll, M, "relay_coil_terminal", pn, G4, bm, "el_brass", 8500.0)))
    bm = new(); arc = [(R + 0.0002) * 1.0, 0.34]                          # этикетка на цилиндре
    vs = [[bm.verts.new(_bl(c0 + a * h + e * ((R + q) * math.sin(t)) + f * ((R + q) * math.cos(t)))) for t in [-0.42 + 0.84 * k / 10 for k in range(11)]] for h, q in ((0.0140, 0.0001), (0.0140, 0.0003), (0.0360, 0.0003), (0.0360, 0.0001))]
    for r_ in range(4):
        A, B = vs[r_], vs[(r_ + 1) % 4]
        for k in range(10):
            bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
    bm.faces.new([vs[r_][0] for r_ in range(4)][::-1]); bm.faces.new([vs[r_][-1] for r_ in range(4)]); out.append(N(obj(coll, M, "relay_label", pn, G4, bm, "el_green" if i >= 2 else "el_blue", 1200.0)))
    for d in (-0.060, 0.060):
        out += E.bolt(coll, M, G4, "01010-80825", "01643-30823", 0.008, 0.025, Q(d, 0, 0.0079), f)
    return out


def busbar(i, d):
    """Верх полки силовой шины реле i (0…3 от передней кромки назад), d −1 / +1 — вывод ближе к передней / задней кромке."""
    o0 = P(T + 0.010, RH, RW[i]); return o0 + WW * (d * 0.0170) + UP * (-0.024 + 0.0980 + 0.0024) + UW * (0.0480 + 0.0012 + 0.0200 - 0.0085)


def coil(i, d):
    o0 = P(T + 0.010, RH, RW[i]); return o0 + WW * (d * 0.0185) + UP * (-0.024 - 0.0275) + UW * (0.0480 + 0.0040)


def relays(coll, M):
    out = []
    for i in range(4):
        out += relay_one(coll, M, i)
    for i, j, pc, ps, pcap in ((2, 3, "08028-75011", "08038-10035", 5), (0, 1, "08028-75011", "08038-10035", 11)):      # перемычки пар реле и колпачки
        for d in (-1, 1):                                                # нижняя перемычка — передние выводы, верхняя — задние (рис. 220)
            a, b = busbar(i, d) + UP * 0.0002, busbar(j, d) + UP * 0.0002; da, db = (UW * 0.80 + WW * 0.60).normalized(), (UW - WW * 0.05).normalized()
            via = [a + UW * 0.082 + WW * 0.050 - UP * 0.034, b + UW * 0.085 - WW * 0.030 - UP * 0.028] if d < 0 else [a + UW * 0.090 + WW * 0.050 + UP * 0.004, b + UW * 0.095 - WW * 0.020 + UP * 0.004]
            out += E.cable(coll, M, G4, pc, 100, via, (a, UP, da, 0.0084), (b, UP, db, 0.0084), "el_blk", tag="relay_link", k=0.36)
            for k_, q, dd in ((i, a, da), (j, b, db)):
                st = STACK.get((k_, d), 0); out.append(E.boot(coll, M, G4, ps, q, UP, dd, 0.0155, 0.0290 + 0.0026 * st, 100, 0.014, "el_blk", wall=0.0013, d2=RD[(k_, d)] if st else None))
        for k in (i, j):
            for d in (-1, 1):
                q = coil(k, d); bm = new(); E.turn(bm, q - UW * 0.0040, UW, [(0.0074, 0.0), (0.0084, 0.0), (0.0084, 0.0100), (0.0055, 0.0135), (0, 0.0138), (0, 0.0126), (0.0048, 0.0124), (0.0074, 0.0092)], 18); E.pipe(bm, q + UW * 0.0030 - UP * 0.0076, -UP, 0.0034, 0.0024, 0.0110, 14); out.append(obj(coll, M, "coil_cap", "08038-10519", G4, bm, "el_blk", 1150.0))
    # кабель 13 (1750 мм, 100 мм²): батарея 2 «+» → реле аварийного рулевого, вдоль задней стенки и пола
    return out


# ================================================================ автоматы и предохранители (рис. 221)
BKW = 0.3135; BKH = 0.3030                                             # кронштейн 9: середина по W, верх полки
BK = (("198-06-62830", 30, 0.055, 0.0265), ("421-06-11440", 80, 0.055, -0.0265), ("21T-06-33190", 60, 0.125, 0.0265), ("421-06-11440", 80, 0.125, -0.0265))   # (номер, А, U, смещение W)


def breaker_t(k, s):
    """Шпилька М6 автомата k (s −1 / +1 по U): низ корпуса."""
    _, _, u, dw = BK[k]; return P(u + s * 0.0125, BKH - 0.0023 - 0.0353, BKW + dw)


def breakers(coll, M):
    out = []; bm = new(); t = 0.0023                                      # кронштейн 9: полка, отбортовка к стенке реле и усиливающий борт
    hs = [circ(u, dw, 0.0085, 18) for _, _, u, dw in BK] + [circ(u + s * 0.0, dw + 0.0, 0.0033, 8) for _, _, u, dw in BK for s in (1,)][:0] + [circ(u + a, dw + b, 0.0034, 10) for _, _, u, dw in BK for a, b in ((-0.0175, 0.0135), (0.0175, -0.0135))]
    pl(bm, P(T + 0.0001, BKH - t, BKW), UW, WW, UP, rpoly(rect(0.0, -0.056, 0.170, 0.056), [0.0004, 0.006, 0.006, 0.0004], 3), t, [[(a - T - 0.0001, b) for a, b in h] for h in hs])
    pl(bm, P(T + 0.0001, BKH - 0.0640, BKW), WW, UP, UW, rpoly(rect(-0.056, 0.0, 0.056, 0.0640 - 0.0002), [0.006, 0.006, 0.0004, 0.0004], 3), t, [circ(w - BKW, h - BKH + 0.064, 0.0055, 14) for w, h in FE])
    for w, h in FE:
        FST.nut(bm, _p(P(T + 0.0001 + t, h, w)), UW, 0.010, 0.0080, conv=_bl)
    for s in (-1, 1):
        w = BKW + s * 0.056 - (t if s > 0 else 0); pl(bm, P(T + 0.0001, 0, w), UW, UP, WW, [(0.0, BKH - 0.034), (0.030, BKH - 0.018), (0.170, BKH - 0.010), (0.170, BKH - 0.0003), (0.0, BKH - 0.0003)], t)
    out.append(obj(coll, M, "breaker_bracket", "561-06-82691", G5, bm, "ext_black"))
    for w, h in FE:                                                      # болты 10 снаружи сквозь стенку в приварные гайки кронштейна
        out += E.bolt(coll, M, G5, "01010-81020", "01643-31032", 0.010, 0.020, P(0.0, h, w), -UW)
    for k, (pn, amp, u, dw) in enumerate(BK):
        c = P(u, BKH - t, BKW + dw); bm = new()
        X.plate(bm, c - UP * 0.0002, UW, WW, -UP, rpoly([(-0.0235, 0.0060), (-0.0235, 0.0200), (-0.0110, 0.0200), (-0.0110, 0.0120), (0.0235, 0.0120), (0.0235, -0.0060), (0.0235, -0.0200), (0.0110, -0.0200), (0.0110, -0.0120), (-0.0235, -0.0120)] if False else rect(-0.0235, -0.0190, 0.0235, 0.0190), 0.0035, 3), 0.0020, [circ(-0.0175, 0.0135, 0.0033, 10), circ(0.0175, -0.0135, 0.0033, 10), circ(0, 0, 0.0060, 16)], r=0.0004)
        out.append(obj(coll, M, "breaker_plate", pn, G5, bm, "el_zincw")); bm = new()
        X.plate(bm, c - UP * 0.0023, UW, WW, -UP, rpoly(rect(-0.0225, -0.0125, 0.0225, 0.0125) if False else [(-0.0110, -0.0180), (0.0100, -0.0180), (0.0100, -0.0085), (0.0225, -0.0085), (0.0225, 0.0085), (0.0110, 0.0085), (0.0110, 0.0180), (-0.0100, 0.0180), (-0.0100, 0.0085), (-0.0225, 0.0085), (-0.0225, -0.0085), (-0.0110, -0.0085)], 0.0015, 2), 0.0290, r=0.0008)
        E.pipe(bm, c - UP * 0.0010, UP, 0.0058, 0.0044, 0.0110, 18, 0.0004); out.append(obj(coll, M, "breaker_body", pn, G5, bm, "el_blk", 1500.0)); bm = new()
        E.turn(bm, c + UP * 0.0010, UP, [(0, 0), (0.0040, 0), (0.0040, 0.0118), (0.0033, 0.0126), (0, 0.0128)], 18); bt = obj(coll, M, "breaker_button", pn, G5, bm, "el_red" if amp >= 80 else "ext_white", 1300.0)
        X.joint(bt, "breaker%d" % (k + 1), "lin", c, UP, 0.0, 0.0055, "Автомат %d А: 0 — включён, 5,5 мм — сработал (кнопка вышла)" % amp); out.append(bt); bm = new()
        for s in (-1, 1):
            FST.stud(bm, _p(breaker_t(k, s) + UP * 0.0002), -UP, 0.006, 0.0135, conv=_bl); E.cyl(bm, breaker_t(k, s) + UP * 0.0001, UP, 0.0048, 0.0038, 16)
        out.append(obj(coll, M, "breaker_stud", pn, G5, bm, "zinc")); bm = new()
        for s in (-1, 1):
            FST.nut(bm, _p(breaker_t(k, s) - UP * (0.0052 if True else 0)), -UP, 0.006, 0.0048, conv=_bl)
        out.append(obj(coll, M, "breaker_nut", pn, G5, bm, "zinc")); bm = new()
        for a, b in ((-0.0175, 0.0135), (0.0175, -0.0135)):
            FST.nut(bm, _p(c + UW * a + WW * b - UP * 0.0023), -UP, 0.006, 0.0050, conv=_bl)
        out.append(obj(coll, M, "breaker_mount_nut", pn, G5, bm, "zinc"))
        for a, b in ((-0.0175, 0.0135), (0.0175, -0.0135)):
            out += E.bolt(coll, M, G5, "01010-80616", "01643-30623", 0.006, 0.016, P(u, BKH, BKW + dw) + UW * a + WW * b, UP)
    # кабели 17…20 между автоматами и колпачки 21
    J = (("561-84-86360", 20, (1, 1), (3, -1)), ("561-84-86390", 20, (1, -1), (0, -1)), ("08028-77015", 15, (0, 1), (2, -1)), ("561-84-86350", 15, (2, 1), (3, 1)))
    capped = set()
    for pn, sq, (i, si), (j, sj) in J:
        a, b = breaker_t(i, si) - UP * 0.0002, breaker_t(j, sj) - UP * 0.0002; L = (b - a).length; d = (b - a).normalized()
        if abs(d.x) > 0.9:                                               # соседние шпильки ряда: петля наружу от ряда
            e1 = WW if a.z < P(0, 0, BKW).z else -WW; da = db = e1; via = [(a + b) / 2 + e1 * 0.044]
        else:
            da, db = d, -d; via = [(a + b) / 2 - UP * E.lug_off(sq)]
        out += E.cable(coll, M, G5, pn, sq, via, (a, -UP, da, 0.0064), (b, -UP, db, 0.0064), "el_red", tag="breaker_link", k=0.45)
        for q, dd in ((a, da), (b, db)):
            out.append(E.boot(coll, M, G5, "08038-12027", q, -UP, dd, 0.0095, 0.0170, sq, 0.008, "el_blk", wall=0.0011))
    out += fuses(coll, M); return out


FU = ((0.1335, 0.5835), (0.1335, 0.6225))                             # держатели предохранителей 4: середина (U, W) на полке 1, длинной стороной вдоль U
FUH = 0.2720                                                           # низ полки кронштейна 1


def fuse_t(k, s):
    """Шпилька М8 держателя k (0, 1), вывод s −1 / +1 по U: опорная плоскость наконечника."""
    u, w = FU[k]; return P(u + s * 0.0250, FUH + 0.0023 + 0.0168, w)


def fuses(coll, M):
    """Кронштейн 561-06-85680 на задней стенке, 2 держателя 561-06-81520 с плавкими вставками 200 А (ленточный нагреватель впуска), блок 23 (15 А)."""
    out = []; bm = new(); t = 0.0023; D = BW - T
    pl(bm, P(0, FUH, 0), UW, WW, UP, rpoly([(0.070, 0.594), (0.104, 0.549), (0.197, 0.549), (0.197, D - 0.0001), (0.070, D - 0.0001)], [0.006, 0.006, 0.006, 0.0004, 0.0004], 3), t, [circ(u + s * 0.0405, w, 0.0033, 10) for u, w in FU for s in (-1, 1)] + [circ(0.1820, 0.5575, 0.0033, 10)])
    pl(bm, P(0, 0, D - 0.0001 - t), UW, UP, WW, rpoly(rect(0.070, 0.2400, 0.197, FUH + 0.0002), [0.006, 0.006, 0.0004, 0.0004], 3), t, [circ(u, h, 0.0055, 14) for u, h in FR])
    for u, h in FR:
        FST.nut(bm, _p(P(u, h, D - 0.0001 - t)), -WW, 0.010, 0.0080, conv=_bl)
    for u, w in FU:
        for s in (-1, 1):
            FST.nut(bm, _p(P(u + s * 0.0405, FUH + 0.0001, w)), -UP, 0.006, 0.0045, conv=_bl)
    FST.nut(bm, _p(P(0.1820, FUH + 0.0001, 0.5575)), -UP, 0.006, 0.0045, conv=_bl)
    out.append(obj(coll, M, "fuse_bracket", "561-06-85680", G5, bm, "ext_black"))
    for u, h in FR:
        out += E.bolt(coll, M, G5, "01010-81020", "01643-31032", 0.010, 0.020, P(u, h, BW), WW)
    y = FUH + t
    for k, (u, w) in enumerate(FU):
        bm = new(); X.plate(bm, P(u, y + 0.0001, w), UW, WW, UP, rpoly(rect(-0.0475, -0.0170, 0.0475, 0.0170), 0.003, 3), 0.0100, [circ(s * 0.0405, 0, 0.0032, 12) for s in (-1, 1)] + [circ(s * 0.0250, 0, 0.0041, 14) for s in (-1, 1)], r=0.0008)
        for s in (-1, 1):
            X.plate(bm, P(u + s * 0.0250, y + 0.0099, w), UW, WW, UP, rpoly(rect(-0.0075, -0.0110, 0.0075, 0.0110), 0.001, 2), 0.0049, [circ(0, 0, 0.0041, 14)], r=0.0004)
        out.append(obj(coll, M, "fuse_holder", "561-06-81520", G5, bm, "el_blk", 1500.0)); bm = new(); zf = y + 0.0151     # вставка: ушки, лента с перемычкой и корпус
        for s in (-1, 1):
            FST.stud(bm, _p(P(u + s * 0.0250, y + 0.0006, w)), UP, 0.008, 0.0320, conv=_bl)
        out.append(obj(coll, M, "fuse_stud", "561-06-81520", G5, bm, "zinc")); bm = new()
        for s in (-1, 1):
            X.plate(bm, P(u + s * 0.0250, zf, w), UW, WW, UP, rpoly(rect(-0.0100, -0.0080, 0.0100, 0.0080), 0.003, 3), 0.0016, [circ(0, 0, 0.0043, 14)], r=0.0003)
        X.plate(bm, P(u, zf + 0.0004, w), WW, UW, UP, [(-0.0065, -0.0152), (0.0065, -0.0152), (0.0025, -0.0040), (0.0025, 0.0040), (0.0065, 0.0152), (-0.0065, 0.0152), (-0.0025, 0.0040), (-0.0025, -0.0040)], 0.0008, r=0.0)
        out.append(obj(coll, M, "fuse_element", "561-06-81610", G5, bm, "el_tin", 8600.0)); bm = new()
        for z0, h in ((-0.0032, 0.0032), (0.0017, 0.0050)):
            E.box(bm, P(u, zf + z0 + h / 2, w), UW, WW, UP, 0.0260, 0.0180, h, 0.002)
        o = obj(coll, M, "fuse_body", "561-06-81610", G5, bm, "el_red", 1600.0); o["amp"] = 200; out.append(o); bm = new()
        for s in (-1, 1):
            z1 = zf + (0.0017 + (0.0026 if s < 0 else 0.0)); FST.ring_washer(bm, _p(P(u + s * 0.0250, z1, w)), UP, 0.0043, 0.0080, 0.0014, conv=_bl); FST.nut(bm, _p(P(u + s * 0.0250, z1 + 0.0015, w)), UP, 0.008, 0.0065, conv=_bl)
        out.append(obj(coll, M, "fuse_nut", "561-06-81520", G5, bm, "zinc")); bm = new()
        for s in (-1, 1):                                                # крышка держателя: борта вдоль U, торцы открыты под кабель
            pl(bm, P(u, y + 0.0102, w + (0.0148 if s > 0 else -0.0166)), UW, UP, WW, rect(-0.0358, 0.0, 0.0358, 0.0270), 0.0018)
        pl(bm, P(u, y + 0.0370, w), UW, WW, UP, rpoly(rect(-0.0358, -0.0166, 0.0358, 0.0166), 0.002, 3), 0.0018)
        out.append(obj(coll, M, "fuse_cover", "561-06-81520", G5, bm, "el_blk", 1200.0))
        for s in (-1, 1):
            out += E.bolt(coll, M, G5, "01023-70614", None, 0.006, 0.014, P(u + s * 0.0405, y + 0.0102, w), UP)
    # блоки плавких предохранителей 22 (аварийное рулевое, 10 А по схеме) и 23 (15 А, 08041-01500)
    for pn, fpn, amp, o0, eu, ew, tag in (("425-06-11310", "425-06-11320", 10, P(T + 0.0158, 0.2655 + 0.0023, 0.620), WW, UW, "fuse22"), ("561-06-85710", "08041-01500", 15, P(0.1820, y, 0.5575), UW, WW, "fuse23")):
        up = UP; bm = new()
        f = ew if tag == "fuse22" else -ew; g = f.cross(up)
        X.plate(bm, o0 + up * 0.0002, f, g, up, rpoly(rect(-0.0065, -0.0070, 0.0125, 0.0070), 0.003, 3), 0.0022, [circ(0, 0, 0.0033, 12)], r=0.0004); X.plate(bm, o0 + f * 0.0215 - up * 0.0090, f, g, up, rpoly(rect(-0.00925, -0.0120, 0.00925, 0.0120), 0.002, 3), 0.0280, [rect(-0.0032, -0.0097, 0.0032, 0.0097)], r=0.0006)
        out.append(obj(coll, M, "fuse_socket", pn, G5, bm, "el_blk", 1300.0)); bm = new(); E.box(bm, o0 + f * 0.0215 + up * 0.0225, f, g, up, 0.0060, 0.0190, 0.0125, 0.0010)
        for s in (-1, 1):
            E.box(bm, o0 + f * 0.0215 + g * (s * 0.0058) + up * 0.0100, f, g, up, 0.0007, 0.0052, 0.0190)
        q = obj(coll, M, "fuse_blade", fpn, G5, bm, "el_red" if amp == 10 else "el_blue", 1500.0); q["amp"] = amp; out.append(q); bm = new()
        pl(bm, o0 + f * 0.0110 + up * 0.0325, f, g, up, rpoly(rect(0.0, -0.0120, 0.0210, 0.0120), 0.002, 3), 0.0016);
        for s in (-1, 1):
            pl(bm, o0 + f * 0.0110 + g * (0.0121 if s > 0 else -0.0135) + up * 0.0150, f, up, g, rect(0.004, 0.0, 0.017, 0.0190), 0.0014)
        out.append(obj(coll, M, "fuse_retainer", "425-06-11330", G5, bm, "el_grey", 1200.0)); out += E.bolt(coll, M, G5, "01023-20616", None, 0.006, 0.016, o0 + up * 0.0025, up)
    return out


# ================================================================ кабели 077001 и жгут 561-84-86110
def cables(coll, M):
    """Батареи 1-2 и 3-4 последовательно (24 В), две ветви параллельно (схема 2/4, лист 1906): 2 — перемычка «+1 → −2», 3 — плюс, 4 — масса, 5 — к реле."""
    out = []; D = BW - T; yk = 0.0004; H = 0.0102
    def hang(i, sg, dz=0.0):
        return post(i, sg) + UP * dz
    red, blk = "el_red", "el_blk"
    n = -WW; bw = D - 0.0121; d = WW                                     # торцы бобышек задней стенки; наконечники смотрят назад
    # 2: перемычки соседних батарей пары (200 мм): «−» первой батареи → «+» второй, дугой над тягой
    for i in (0, 2):
        a, b = hang(i, -1), hang(i + 1, 1); m = (a + b) / 2 + WW * 0.078 + UP * 0.026
        out += E.cable(coll, M, G1, "08028-75020", 100, [m], (a, UP, d, 0.0104), (b, UP, d, 0.0104), blk, tag="battery_link", k=0.48); out += caps(coll, M, a, d, -1) + caps(coll, M, b, d, 1)
    up_ = 1 if n.cross(UW).y > 0 else -1

    def cl(u, h, side, dw=0.0, fig=G1):
        """Хомут 04434-52511 с изолятором 566-06-41290 на бобышке (U, H): центр кабеля."""
        o, c = E.clip(coll, M, fig, "04434-52511", P(u, h, bw - dw), n, UW, 0.0125, side, None); out.extend(o); out.append(E.cushion(coll, M, fig, "566-06-41290", c, UW, 0.0125, 0.0109)); return c
    # 3: «+» батарей 1 и 3 (800 мм) низом за тягами; 4: «−» батарей 2 и 4 (800 мм), через кабель 3 — верхом
    a, b = hang(0, 1, 0.0026), hang(2, 1, 0.0026); c1 = cl(0.463, 0.270, -up_); c2 = cl(0.865, 0.273, up_, 0.0047)
    out += E.cable(coll, M, G1, "08028-75080", 100, E.thru(c1, UW) + E.thru(c2, UW), (a, UP, d, 0.0104), (b, UP, d, 0.0104), red, tag="battery_bus_pos", k=0.34); out += caps(coll, M, a, d, 1, d2=-UW) + caps(coll, M, b, d, 1, d2=-UW)
    a4, b4 = hang(1, -1), hang(3, -1); c3 = cl(0.925, 0.273, -up_, 0.0047); c4 = cl(1.247, 0.274, -up_)
    out += E.cable(coll, M, G1, "08028-55080", 100, [P(0.785, 0.2640, 0.6340)] + E.thru(c3, UW, 0.022) + E.thru(c4, UW, 0.022), (a4, UP, d, 0.0104), (b4, UP, d, 0.0104), blk, tag="battery_bus_neg", k=0.27)
    for q in (a4, b4):
        out += caps(coll, M, q, d, -1, "424-09-12530")
    bm = new(); pl(bm, P(0, 0, bw - 0.0046), UW, UP, WW, rpoly(rect(0.850, 0.258, 0.940, 0.288), 0.008, 4), 0.0045, [circ(0.865, 0.273, 0.0055, 14), circ(0.925, 0.273, 0.0055, 14)]); FST.nut(bm, _p(P(0.925, 0.273, bw)), WW, 0.010, 0.0080, conv=_bl); out.append(obj(coll, M, "clip_plate", "418-01-21120", G1, bm, "ext_zinc"))
    for u, h, L, dw in ((0.463, 0.270, 0.016, 0.0), (1.247, 0.274, 0.016, 0.0), (0.865, 0.273, 0.020, 0.0047), (0.925, 0.273, 0.020, 0.0047), (0.154, 0.206, 0.016, 0.0)):
        out += E.bolt(coll, M, G1, "01010-810%d" % round(L * 1000), "01643-31032", 0.010, L, P(u, h, bw - 0.0025 - dw), -WW)
    # 5: «+» батареи 1 → реле батареи (600 мм)
    a5 = hang(0, 1); b5 = busbar(3, 1) + UP * 0.0028; c5 = cl(0.154, 0.206, up_)
    out += E.cable(coll, M, G1, "08028-75060", 100, [P(0.226, 0.2600, 0.5920)] + E.thru(c5, -UW, 0.021), (a5, UP, -UW, 0.0104), (b5, UP, RD[(3, 1)], 0.0084), red, tag="battery_cable", k=0.36)
    # 034004 поз. 13: «+» батареи 3 → реле аварийного рулевого (1750 мм): по задней стенке и по стойкам пола
    a6 = hang(2, 1); b6 = busbar(0, -1) + UP * 0.0028; w1, w2, w3 = cl(0.867, 0.116, up_, 0.0, G4), cl(0.592, 0.115, up_, 0.0, G4), cl(0.317, 0.115, up_, 0.0, G4); fl = []
    for k, (u, w) in enumerate(POST[::-1]):                              # стойки: хомуты сверху
        o, c = E.clip(coll, M, G4, "04434-52511", P(u, T + 0.0501, w), UP, WW, 0.0125, 1 if UP.cross(WW).x > 0 else -1, None); out += o; out.append(E.cushion(coll, M, G4, "566-06-41290", c, WW, 0.0125, 0.0109)); fl.append(c)
    out += E.cable(coll, M, G4, "08028-75175", 100, [P(0.886, 0.240, 0.582), P(0.893, 0.180, 0.622)] + E.thru(w1, -UW, 0.024) + E.thru(w2, -UW, 0.024) + E.thru(w3, -UW, 0.024) + E.thru(fl[0], -WW) + E.thru(fl[1], -WW) + [P(0.196, 0.130, 0.085)], (a6, UP, -UW, 0.0104), (b6, UP, RD[(0, -1)], 0.0084), red, tag="steer_relay_cable", k=0.34)
    for u, h in ((0.867, 0.116), (0.592, 0.115), (0.317, 0.115)):
        out += E.bolt(coll, M, G4, "01010-81016", "01643-31032", 0.010, 0.016, P(u, h, bw - 0.0025), -WW)
    return out


def caps(coll, M, q, d, sg, pn=None, sq=100, d2=None):
    """Колпачок клеммы батареи: 56B-06-11210 (+, красный) / 56B-06-11220 (−, чёрный) / 424-09-12530."""
    pn = pn or ("56B-06-11220" if sg > 0 else "56B-06-11210"); return [E.boot(coll, M, G1, pn, q, UP, d, 0.0180, 0.0310, sq, 0.020, "el_red" if sg > 0 else "el_blk", wall=0.0016, z0=0.0002 if d2 is None else -0.0022, d2=d2)]


# ================================================================ жгут отсека 561-84-86110 (рис. 217 поз. 16…26)
def box_harness(coll, M):
    """Жгут отсека: разъём BT_M (6 конт.), провода катушек реле 53…61, предохранитель CN-EMPR; хомуты на бобышках стенки реле, кронштейн 24 на стойке."""
    out = []; ue = T + 0.0121; pn = "561-84-86110"; r = 0.0058; dn = -1                                                           # петли хомутов — вниз
    def cl(cpn, w, h, rc, bolt=("01010-81016", "01643-31032")):
        o, c = E.clip(coll, M, G1, cpn, P(ue, h, w), UW, WW, rc, dn, bolt); out.extend(o); return c
    k1 = cl("04434-50810", 0.159, 0.050, 0.0040); k2 = cl("04434-51210", 0.341, 0.0506, 0.0060); k3 = cl("04434-51210", 0.483, 0.0515, 0.0060); k4 = cl("04434-50810", 0.625, 0.066, 0.0040)
    P2 = E.fillet([k2 - WW * 0.075, k2 - WW * 0.012, k3 + WW * 0.012, k3 + WW * 0.060], 0.03); out += E.harness(coll, M, G1, pn, P2, r, "box_harness")
    a, b = P2[0], P2[-1]; con, q = E.connector(coll, M, G1, pn, P(0.090, 0.022, 0.0525), (UW * 0.9 - WW * 0.44), UP, 6, True, tag="connector_BT_M"); out += con
    out += E.harness(coll, M, G1, pn, E.spline([a - WW * 0.0004] + E.thru(k1, -WW, 0.010) + [P(0.084, 0.022, 0.053)], -WW, (UW * 0.9 - WW * 0.44), 9), 0.0038, "box_harness_front")
    # ветвь вверх к предохранителю 22 (CN-EMPR, 10 А)
    o, k5 = E.clip(coll, M, G1, "04434-50810", P(ue, 0.200, 0.656), UW, UP, 0.0040, 1 if UW.cross(UP).z > 0 else -1); out += o
    out += E.harness(coll, M, G1, pn, E.spline([b + WW * 0.0004] + E.thru(k4, WW, 0.010) + E.thru(k5, UP, 0.010) + [P(T + 0.0158 + 0.0215, 0.2520, 0.6250)], WW, (UP * 0.9 + UW * 0.3), 9), 0.0038, "box_harness_rear")
    # провода катушек: «−» чёрные (000DQ…DT), «+» белый 914A (аварийное рулевое) и розовый 105A (батарея)
    for i in range(4):
        for d in (-1, 1):
            t_, e, dd = E.ring_term(coll, M, G1, pn, coil(i, d) + UW * 0.0009, UW, -UP, 0.0043, "coil_ring"); out.append(t_); c0 = V((P2[0].x, k2.y, e.z)); z0 = min(max(c0.z - 0.0 , P2[-1].z + 0.004), P2[0].z - 0.004); st = V((P(T + 0.0190, 0, 0).x, k2.y + r + 0.0006, z0 + d * 0.0026))
            col = "el_blk" if d < 0 else ("ext_white" if i < 2 else "el_red"); out += E.wire(coll, M, G1, pn, E.spline([e, (e + st) / 2 + UW * 0.004, st], dd, -UP, 7), 1.25, col, "coil_wire")
    # кронштейн 24 на задней стойке, хомут 22 — вывод жгута; хомут разъёма 18
    u, w = POST[1]; bm = new(); q = path2([(-0.0062, 0.0), (0.013, 0.0), (0.013, 0.046)], [0.004], 4); S = q[-1][0]; top = T + 0.0501 + 0.0025
    X.bent(bm, rpoly(rect(0, -0.0100, S, 0.0100), 0.003, 3), [circ(0.0062, 0.0, 0.0055, 14), circ(S - 0.011, 0.0, 0.0055, 14)], 0.0032, q, lambda a_, b_, v: P(u - a_, top + b_, w + v), r=0.0004); FST.nut(bm, _p(P(u - 0.013 + 0.0032, top + 0.035, w)), UW, 0.010, 0.0080, conv=_bl)
    out.append(obj(coll, M, "harness_bracket", "431-03-11150", G1, bm, "ext_black")); out += E.bolt(coll, M, G1, "01010-81025", "01643-31032", 0.010, 0.025, P(u, top + 0.0032, w), UP)
    out += E.bolt(coll, M, G1, "01010-81016", "01643-31032", 0.010, 0.016, P(POST[0][0], T + 0.0526, POST[0][1]), UP)
    o, k6 = E.clip(coll, M, G1, "04434-51010", P(u - 0.0131, top + 0.035, w), -UW, WW, 0.0050, 1 if (-UW).cross(WW).y > 0 else -1); out += o
    out += E.harness(coll, M, G1, pn, E.spline([V((P2[0].x + 0.0062, k2.y, P(0, 0, 0.420).z))] + E.thru(k6, WW, 0.011) + [P(0.150, 0.060, 0.575), P(0.180, 0.0160, 0.6120), P(0.180, -0.0120, 0.6120), P(0.180, -0.035, 0.6120)], UW, -UP, 9), 0.0046, "box_harness_out")
    out.append(E.grommet(coll, M, G3, "08037-03614", P(0.180, 0, 0.612), UP, 0.0225, T, 0.0052))
    return out


# ================================================================ задний капот (рис. 222) и сапун (рис. 223)
POSTB = ((0.002, 0.020), (0.002, 0.115), (0.038, 0.061))               # гайки задней стойки кронштейна 8: смещение по U, высота от низа


def rear_hood(coll, M):
    """Капот 561-54-8A370 на двух кронштейнах 561-54-86562; каналы под ящик, люк 561-54-86770, балка 561-89-86164 на пластинах 82222 / 82232."""
    out = []; bm = new(); t = T; tw = 0.0525; ho = [(-0.0002, -0.0002)]
    nt = [((0.482, 0.0), (0.501, 0.128), (0.547, 0.128), (0.578, 0.0)), ((0.960, 0.0), (0.970, 0.128), (1.016, 0.128), (1.053, 0.0))]                    # вырезы под защёлки моторного капота
    pol = [(0.0, 0.0)] + [q for n in nt for q in n] + [(HL, 0.0), (HL, HW), (0.0, HW)]
    op = rpoly(rect(1.645, 0.392, 1.813, 0.698), 0.030, 5); hh = [(u, w) for u in BR for w in (0.212, 0.7625)]
    lid4 = [(1.6215, 0.382), (1.6225, 0.710), (1.8245, 0.711), (1.8235, 0.383)]
    pl(bm, HP(0, -t, 0), UW, WW, UP, pol, t, [op] + [circ(u, w, 0.018, 20) for u, w in hh] + [circ(u, w, 0.0052, 12) for u, w in lid4] + [circ(1.124, 0.711, 0.0052, 12)])
    fr = [0.0, 0.482, 0.578, 0.960, 1.053, HL]
    hs = HYT - YF - SH - 0.0004                                          # глубина стаканов под болты 2: дно лежит на полке кронштейна
    for u, w in hh:                                                      # верхнее отверстие Ø36 — под ключ и заглушку 4; форма стакана — ОЦЕНКА, глубина — по стр. 57
        E.turn(bm, HP(u, -hs, w), UP, [(0.0068, 0.0), (0.0270, 0.0), (0.0270, hs - t + 0.0002), (0.0240, hs - t + 0.0002), (0.0240, 0.0045), (0.0068, 0.0045)], 30)
    for a, b in zip(fr[::2], fr[1::2]):
        pl(bm, HP(0, -tw, 0.0), UW, UP, WW, rect(a, 0.0, b, tw - t + 0.0002), t)
    for (a, _), (c, d), (e, _), (g, _) in nt:
        for x0, x1 in ((a, c), (g, e)):
            q0, q1 = HP(x0, -0.060, 0.0), HP(x1, -0.060, d); f = (q1 - q0).normalized(); L = (q1 - q0).length; nn = f.cross(UP); nn = nn if nn.dot(HP((a + g) / 2, -0.060, d / 2) - q0) < 0 else -nn; pl(bm, q0, f, UP, nn, rect(0.0, 0.0, L, 0.060 - t + 0.0002), t)
        pl(bm, HP(c - 0.0002, -0.1330, d), UW, UP, WW, rect(0.0, 0.0, e - c + 0.0004, 0.1330 - t + 0.0002), t); um = (c + e) / 2
        for du in (-0.0205, 0.0175):
            pl(bm, HP(um + du, -0.1290, d - 0.0345), WW, UP, UW, rpoly([(0.0, 0.0), (0.0347, 0.0), (0.0347, 0.036), (0.0, 0.022)], [0.006, 0.0004, 0.0004, 0.008], 4), 0.003, [circ(0.0125, 0.0115, 0.0042, 14)])
    pl(bm, HP(0, -0.0460, HW - t), UW, UP, WW, rect(0.0, 0.0, HL, 0.0460 - t + 0.0002), t, [circ(u, 0.021, 0.0052, 12) for u in (1.722, 1.843)])
    for u in (0.0, HL - t):
        pl(bm, HP(u, -0.0460, t), WW, UP, UW, rect(-0.0002, 0.0, HW - 2 * t + 0.0002, 0.0460 - t + 0.0002), t)
    for u, w in lid4 + [(1.124, 0.711)]:
        FST.nut(bm, _p(HP(u, -t - 0.0001, w)), -UP, 0.010, 0.0080, conv=_bl)
    for u in (1.722, 1.843):
        E.boss(bm, HP(u, -0.025, HW - 0.0002), WW, 0.016, 0.0105, 0.010)
    hc = 0.0750                                                          # каналы 75 × 75 с болтами ящика и откидными пятами сзади
    for u in CH:
        pl(bm, HP(u, hc - t, 0), UW, WW, UP, rect(-0.0375, 0.150, 0.0375, 0.700), t, [circ(0.0, w, 0.0068, 14) for w in (0.274, 0.646)])
        for s in (-1, 1):
            pl(bm, HP(u + s * 0.0375 - (t if s > 0 else 0), 0.0, 0), WW, UP, UW, [(0.150, -0.0002), (0.700, -0.0002), (0.784, -0.0002), (0.784, 0.012), (0.700, hc - t + 0.0002), (0.150, hc - t + 0.0002)], t)
        for w in (0.274, 0.646):
            FST.nut(bm, _p(HP(u, hc - t - 0.0001, w)), -UP, 0.012, 0.0100, conv=_bl)
    out.append(obj(coll, M, "rear_hood", "561-54-8A370", G6, bm, "ext_yellow"))
    # люк 9
    bm = new(); pl(bm, HP(0, 0.0002, 0), UW, WW, UP, rpoly([(1.603, 0.364), (1.845, 0.364), (1.845, 0.730), (1.603, 0.730)], 0.018, 4), t, [circ(u, w, 0.0056, 14) for u, w in lid4]); out.append(obj(coll, M, "rear_hood_platform", "561-54-86770", G6, bm, "ext_yellow"))
    for u, w in lid4:
        out += E.bolt(coll, M, G6, "01010-81020", "01643-31032", 0.010, 0.020, HP(u, t + 0.0002, w), UP)
    # защёлки в вырезах
    for k, n in enumerate(nt):
        um = (n[1][0] + n[2][0]) / 2; q = HP(um, -0.1175, 0.128 - 0.0345 + 0.0125); out += catcher(coll, M, G6, q, UP, -WW, UW, 0.1130, "hood_latch_%d" % (k + 1), "Защёлка моторного капота на заднем капоте")
    # кронштейны 8
    hb = SH - 0.0002; tb = 0.006
    for k, u in enumerate(BR):
        bm = new(); yb = YF + 0.0002; B = lambda du, h, dw: V((HX0 + u + du, yb + h, HZF - 0.212 - dw))
        pl(bm, B(0, hb - tb, 0), UW, WW, UP, rpoly(rect(-0.046, -0.287, 0.049, 0.030), [0.004] * 4, 2), tb, [circ(0, 0, 0.0068, 14), circ(0, -0.250, 0.0068, 14)])
        pl(bm, B(0, 0, 0.0245), UW, UP, WW, rpoly(rect(-0.046, 0.0, 0.056, hb - tb + 0.0002), 0.003, 2), tb)                                       # передняя стойка
        pl(bm, B(-0.0400, 0, 0), WW, UP, UW, [(-0.284, hb - tb + 0.0002), (-0.284, hb - 0.026), (0.0247, 0.0), (0.0247, hb - tb + 0.0002)], tb, [circ(-0.0035, 0.110, 0.0068, 14), circ(-0.0035, 0.079, 0.0068, 14)])      # косынка под полкой
        w0, w1 = 0.0300, 0.5700; hr = 0.155                              # рельс-швеллер: стенка, нижняя и верхняя полки
        pl(bm, B(-0.0400, 0, 0), WW, UP, UW, rect(w0, 0.0, w1, hr), tb)
        for h in (0.0, hr - tb):
            pl(bm, B(-0.0342, h, 0), UW, WW, UP, rect(0.0, w0, 0.0750, w1), tb, [circ(0.0342 + 0.0335, w, 0.0068 if h == 0.0 else 0.0130, 16) for w in (0.2215, 0.4240)])
        pl(bm, B(-0.0420, 0, w1 - 0.0002), UW, UP, WW, rpoly(rect(0.0, 0.0, 0.0880, hb - tb + 0.0002), [0.003, 0.003, 0.003, 0.003], 2), tb, [circ(0.0420 + a, h, 0.0068, 14) for a, h in POSTB])   # задняя стойка
        pl(bm, B(0, hb - tb, 0), UW, WW, UP, [(-0.042, 0.515), (0.030, 0.515), (0.046, 0.531), (0.046, w1 + tb - 0.0002), (-0.042, w1 + tb - 0.0002)], tb, [circ(0, 0.5505, 0.0068, 14)])
        q = [(w1, hb - tb + 0.0002), (0.515, hb - tb + 0.0002)] + [(0.515 - 0.055 * (1 - math.cos(a)), hr - 0.0002 + (hb - tb - hr) * (1 - math.sin(a))) for a in [math.pi / 2 * j / 8 for j in range(1, 9)]] + [(w1, hr - 0.0002)]
        pl(bm, B(-0.0400, 0, 0), WW, UP, UW, q, tb)
        for dw in (0.0, -0.250):
            FST.nut(bm, _p(B(0, hb - tb - 0.0001, dw)), -UP, 0.012, 0.0100, conv=_bl)
        FST.nut(bm, _p(B(0, hb - tb - 0.0001, 0.5505)), -UP, 0.012, 0.0100, conv=_bl)
        for h in (0.110, 0.079):
            FST.nut(bm, _p(B(-0.0339, h, -0.0035)), UW, 0.012, 0.0100, conv=_bl)
        for a, h in POSTB:
            FST.nut(bm, _p(B(a, h, w1 - 0.0003)), -WW, 0.012, 0.0100, conv=_bl)
        out.append(obj(coll, M, "hood_bracket", "561-54-86562", G6, bm, "ext_black"))
        for dw in (0.0, 0.5505):                                         # болты 2 (4 шт.) сквозь отверстия Ø36 капота на полку кронштейна — через шайбу-накладку капота
            q = B(0, hb + 0.0046, dw); out += E.bolt(coll, M, G6, "01010-81225", "01643-31232", 0.012, 0.025, q + UP * 0.0001, UP)
            bm = new(); c = V((q.x, HYT + 0.0002, q.z)); E.turn(bm, c, UP, [(0, 0.0), (0.0230, 0.0), (0.0230, 0.0012), (0.0195, 0.0042), (0, 0.0046)], 26)
            E.pipe(bm, c - UP * (t - 0.0001), UP, 0.0178, 0.0160, t, 26); out.append(obj(coll, M, "hood_cap", "09415-03614", G6, bm, "ext_rubber", 1150.0))
        for dw in (0.2215, 0.4240):                                      # шпильки 01124-51230 в раму портала (рис. 227 поз. 2…4)
            q = B(0.0335, 0, dw); bm = new(); FST.stud(bm, _p(q - UP * 0.0140), UP, 0.012, 0.0400, conv=_bl); out.append(obj(coll, M, "stud", "01124-51230", G11, bm, "zinc")); out += X.nut_w(coll, M, G11, "01580-11210", "01643-31232", 0.012, q + UP * (tb + 0.0002), UP, 0.0100)
    bm = new(); E.box(bm, V((HX0 + HL + 0.0112, HYT - 0.030, HZF - HW / 2)), EZ, EY, EX, HW * 0.93, 0.030, 0.022, 0.003); out.append(obj(coll, M, "hood_seal", "561-54-86570", G11, bm, "ext_rubber", 500.0))
    return out


def rear_beam(coll, M):
    """Балка 561-89-86164 на пластинах 561-89-82222 (L.H.) и 561-89-82232 (R.H.) за кронштейнами капота (рис. 222 поз. 12…16)."""
    out = []; tb = 0.006; zr = HZF - 0.212 - 0.5700 - tb - 0.0002; tp = 0.0080; Y0 = YF + 0.0002 + 0.115; o14 = V((HX0 + BR[0] + 0.002, Y0, zr)); o13 = V((HX0 + BR[1] + 0.002, Y0, zr))
    p14 = [(-0.012, 0.021), (0.003, 0.028), (0.063, 0.028), (0.082, -0.127), (0.107, -0.153), (0.132, -0.162), (0.132, -0.222), (0.010, -0.229), (-0.012, -0.169)]
    p13 = [(-0.063, 0.028), (0.021, 0.028), (0.021, -0.214), (-0.019, -0.303), (-0.070, -0.298), (-0.088, -0.215), (-0.126, -0.217), (-0.129, -0.159), (-0.073, -0.126)]
    for o, pol, sg, pn, tag in ((o14, p14, 1, "561-89-82232", "beam_plate_R"), (o13, p13, -1, "561-89-82222", "beam_plate_L")):
        bm = new(); pl(bm, o, UW, UP, WW, rpoly(pol, 0.010, 4), tp, [circ(0, h, 0.0068, 14) for h in (0.0, -0.095)] + [circ(sg * 0.110, h, 0.0068, 14) for h in (-0.173, -0.211)] + ([circ(-0.006, h, 0.0052, 12) for h in (-0.150, -0.235)] if sg < 0 else []))
        if sg < 0:
            for h in (-0.150, -0.235):
                E.boss(bm, o + UW * -0.006 + UP * h + WW * (tp - 0.0002), WW, 0.018, 0.0105, 0.010)
        out.append(obj(coll, M, tag, pn, G6, bm, "ext_black"))
        for h in (0.0, -0.095):
            out += E.bolt(coll, M, G6, "01010-61235", "01643-31232", 0.012, 0.035, o + UP * h + WW * (tp + 0.0001), WW)
        for h in (-0.173, -0.211):
            out += E.bolt(coll, M, G6, "01010-61235", "01643-31232", 0.012, 0.035, o + UW * (sg * 0.110) + UP * h - WW * 0.0001, -WW)
    xs = [o14.x + 0.110, o13.x - 0.110]; x0, x1 = xs[0] - 0.040, xs[1] + 0.040; zb = zr - tp - 0.0002; yt = Y0 - 0.173 + 0.017; ht = 0.126; tt = 0.0045; bm = new()
    q = path2([(0.055, yt), (0.0, yt), (0.0, yt - ht), (0.055, yt - ht)], [0.012, 0.012], 5); S = q[-1][0]; g = lambda y: 0.055 - 0.0052 + (yt - y); big = [x0 + (x1 - x0) * f for f in (0.42, 0.63, 0.85)]
    X.bent(bm, rpoly(rect(0, x0, S, x1), 0.008, 3), [circ(g(Y0 + h), x, 0.0068, 14) for x in xs for h in (-0.173, -0.211)] + [circ(g(yt - ht * 0.45), x, 0.0375, 28) for x in big] + [circ(0.028, x0 + (x1 - x0) * f, 0.0068, 14) for f in (0.05, 0.30, 0.60, 0.92)], tt, q, lambda a, b, v: V((v, b, zb - tt - a)) if False else V((v, b, zb - a)), r=0.0006)
    for x in xs:
        for h in (-0.173, -0.211):
            FST.nut(bm, V((x, Y0 + h, zb - tt - 0.0001)), -EZ, 0.012, 0.0100, conv=_bl)
    out.append(obj(coll, M, "rear_beam", "561-89-86164", G6, bm, "ext_black")); return out


def breather(coll, M):
    """Сапун E0100-034007 на левом торце ящика: угольник 561-16-81480, переходник, сапун 07030-00252, штуцер 07836-00817 с втулкой и гайкой."""
    out = []; c = P(BL, 0.071, 0.547); bm = new(); e = UW
    pl(bm, c + e * 0.0001 - UP * 0.0, WW, UP, e, X.stadium(0.0, 0.0, 0.070, 0.026), 0.0090, [circ(s * 0.021, 0.0, 0.0056, 14) for s in (-1, 1)], r=0.001)
    b0 = c + e * 0.0088 + UP * 0.0150; X.plate(bm, b0 + UP * 0.0, WW, UP, e, rpoly(rect(-0.0200, 0.0, 0.0200, 0.0500), 0.003, 3), 0.0400, r=0.001); X.plate(bm, c + e * 0.0088, WW, UP, e, rpoly(rect(-0.0100, -0.0040, 0.0100, 0.0160), 0.002, 2), 0.0350, r=0.001)
    out.append(obj(coll, M, "breather_joint", "561-16-81480", G7, bm, "ext_steel"))
    for s in (-1, 1):
        out += E.bolt(coll, M, G7, "01010-81025", "01643-31032", 0.010, 0.025, c + e * 0.0092 + WW * (s * 0.021), e)
        bm = new(); FST.nut(bm, _p(P(BL - T - 0.0001, 0.071, 0.547 + s * 0.021)), -UW, 0.010, 0.0080, conv=_bl); out.append(obj(coll, M, "weld_nut", "561-84-8A470", G3, bm, "ext_yellow"))
    t0 = b0 + e * 0.0200 + UP * 0.0502; bm = new(); FST.hex_body(bm, _p(t0), UP, 0.0160, 0.0090, conv=_bl); out.append(obj(coll, M, "breather_adapter", "07326-10302", G7, bm, "ext_steel")); bm = new()
    E.turn(bm, t0 + UP * 0.0092, UP, [(0, 0), (0.0080, 0.0), (0.0080, 0.0060), (0.0195, 0.0062), (0.0210, 0.0080), (0.0210, 0.0290), (0.0185, 0.0390), (0.0110, 0.0470), (0, 0.0475)], 30); FST.hex_body(bm, _p(t0 + UP * 0.0560), UP, 0.0113, 0.0080, conv=_bl); out.append(obj(coll, M, "breather", "07030-00252", G7, bm, "ext_steel")); q = b0 + WW * 0.0202 + UP * 0.030 + e * 0.020; bm = new()
    FST.hex_body(bm, _p(q), WW, 0.0113, 0.0075, conv=_bl); E.turn(bm, q + WW * 0.0074, WW, [(0.0028, 0.0), (0.0066, 0.0), (0.0066, 0.0110), (0.0052, 0.0135), (0.0028, 0.0135)], 20); out.append(obj(coll, M, "breather_connector", "07836-00817", G7, bm, "el_brass", 8500.0)); bm = new()
    E.pipe(bm, q + WW * 0.0225, WW, 0.0048, 0.0041, 0.0060, 18, 0.0003); out.append(obj(coll, M, "sleeve", "07831-00813", G7, bm, "el_brass", 8500.0)); bm = new()
    E.turn(bm, q + WW * 0.0100, WW, [(0.0078, 0.0), (0.0110, 0.0), (0.0110, 0.0150), (0.0060, 0.0190), (0.0060, 0.0172), (0.0078, 0.0142)], 6); out.append(obj(coll, M, "sleeve_nut", "07832-00817", G7, bm, "el_brass", 8500.0)); return out


def build_battery_box(coll, M):
    """Отсек батарей с задним капотом целиком."""
    E.mats(M); n0 = len(coll.objects)
    for f in (case, lid, batteries, stay, relays, breakers, cables, box_harness, rear_hood, rear_beam, breather):
        f(coll, M)
    return list(coll.objects)[n0:]
