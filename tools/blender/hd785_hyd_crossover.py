"""Komatsu HD785-7 — уравнительный (перепускной) клапан рулевого 561-60-82100 с рукавами к цилиндрам поворота.

Каталог: H3410-036005 (рис. 394 — клапан), H3410-036006 (рис. 395 — кронштейн, рукава, фланцы), H3410-036002 / 036004 (рис. 391 / 393 —
фланцы рукавов на трубках цилиндров), позиции 2, 28–36 рис. 390 / 392 (H3410-036001 / 003) — трубки цилиндров (build_cyl_tubes, см. ниже).
Мануал: SRU05913 стр. 225 (9JY03226 — виды и разрез A-A), стр. 208 (9JY03222 — место), момент клапанов 93–123 Н·м.
Таблица размеров и источники — docs/measure/hyd_H3410_crossover.md (Т1…Т30). Оси машины: x — влево, y — вверх, z — вперёд; метры.

Корпус: s — вдоль оси предохранительных клапанов (вперёд, z), d — от левой грани (+x) внутрь, h — вверх от низа.
Каналы: A (s 34,8) и B (s 104,9) — сквозные Ø21 от грани к грани (A1–A2, B1–B2), PA / PB — сверху Ø26 в свои каналы; предохранительный
клапан у PA–B стоит на передней грани (d 37,8), у PB–A — на задней (d 81,7): вход — через седло 3, выход — окна втулки 2 в кольцевую камеру.

Трубки цилиндров в существующем модуле hd785_steer_cyl стоят на ПЕРЕДНЕЙ стороне цилиндра и кончаются накладкой на хомутах вокруг гильзы
Ø122 — по рис. 390 / 391 и 9JY03222 они на ЗАДНЕЙ стороне, кончаются фланцами вверх, а скобы 33 (под трубу Ø27) держат трубки на плите 31.
Модуль не менялся; правильные трубки строит build_cyl_tubes(coll, M) — ставить их вместо старых вместе с переносом бобышек гильзы назад.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402

V = Vector
F5, F6, F2, F4 = "H3410-036005", "H3410-036006", "H3410-036002", "H3410-036004"
mm = 1e-3
EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
# ------------------------------------------------ таблица (docs/measure/hyd_H3410_crossover.md)
BS, BD, BH = 139.7, 119.0, 61.6                     # Т1 корпус: s × d × h, 9JY03226 (1,639 пкс/мм по шагу болтов 47,6 мм)
SA, SB = 34.8, 104.9                                # Т2 каналы A и B по s
DA, DB = 37.8, 81.7                                 # Т3 оси PA (и клапана на передней грани), PB (и клапана на задней)
R_AB, R_P = 10.5, 13.0                              # Т4 каналы Ø21, порты PA / PB Ø26
MNT = (17.7, 104.3)                                 # Т5 отверстия крепления M12 снизу: d, при s = 70,2, глубина 28
SM = 70.2
XC, ZC = 0.003, 2.842                               # Т6 место: рис. 395 (подушки кронштейна относительно болтов 1) и план 9JY03222 относительно пальцев цилиндров (z 2,647)
Y_CROSS = 1.103                                     # Т7 верх коробки рычага (hd785_steer_front: Y_LINK + H1)
H_BOSS, T_BR, H_BLK = 0.025, 0.009, 0.028           # Т8 бобышки коробки (hd785_steer_front.HYD_BOSS), лист кронштейна, подушки под корпус — рис. 395, 0,345 пкс/мм
D_CB, T_SH = 0.0135, 0.010                          # цековка подушки снизу под головку болта 11 (r) и полка под ней — ОЦЕНКА по длине болта M12×30
Y0 = Y_CROSS + H_BOSS + T_BR + H_BLK                # низ корпуса
RV = "(706-73-85600)"


def W(s, d, h):
    """Точка корпуса (мм) → машина."""
    return V((XC + (BD / 2 - d) * mm, Y0 + h * mm, ZC + (s - BS / 2) * mm))


def relief_axis(k):
    """k = 0 — клапан на передней грани (вход PA, слив в B), 1 — на задней (вход PB, слив в A): точка на грани и ось наружу."""
    return (W(BS, DA, BH / 2), EZ) if k == 0 else (W(0, DB, BH / 2), -EZ)


def side_port(side, k):
    """Порт рукава: side ±1 (левая / правая грань), k = 0 — канал A (задний), 1 — B (передний)."""
    s = (SA, SB)[k]
    return W(s, 0 if side > 0 else BD, BH / 2), EX * side


def build_valve(coll, M):
    """Рис. 394: корпус 561-60-62110, два клапана 706-73-85600 с внутренними деталями."""
    out = []; H.mats(M); bm = bmesh.new(); hy = BH / 2
    X.plate(bm, W(0, BD, 0), EX, EZ, EY, [(0, 0), (BD * mm, 0), (BD * mm, BS * mm), (0, BS * mm)], BH * mm, r=0.0008)
    c = []
    for s in (SA, SB):
        c.append(H.cyl(W(s, -2, hy), -EX, R_AB * mm, (BD + 4) * mm, 40))                                        # каналы A и B насквозь
    c.append(H.cyl(W(SA, DA, BH + 2), -EY, R_P * mm, (BH / 2 + 2) * mm, 40)); c.append(H.cyl(W(SB, DB, BH + 2), -EY, R_P * mm, (BH / 2 + 2.1) * mm, 40))
    for k in (0, 1):
        P, a = relief_axis(k)                                                                                    # гнездо клапана: фаска под кольцо 13, резьба M24, расточка, камера, гнездо седла, канал к порту
        prof = [(0, 1), (13.9, 1), (13.9, 0), (12.3, -2.4), (11.45, -2.6), (11.45, -16.0), (11.2, -16.5), (11.2, -24.3), (15.0, -24.3), (15.0, -45.3), (10.2, -45.3), (10.2, -62.6), (6.0, -62.6), (6.0, -71.0 - 0.2 * k), (0, -71.0 - 0.2 * k)]
        c.append(H.lathe(bmesh.new(), P, a, [(r * mm, t * mm) for r, t in prof], 44, False))
    for side in (1, -1):
        for s in (SA, SB):
            for ds in (-23.8, 23.8):
                for dh in (-11.1, 11.1):
                    c.append(H.cyl(W(s + ds, -1 if side > 0 else BD + 1, hy + dh), -EX * side, 3.4 * mm, 17 * mm, 18))   # M8 под болты 6
    for s, d in ((SA, DA), (SB, DB)):
        for ds in (-26.2, 26.2):
            for dd in (-13.1, 13.1):
                c.append(H.cyl(W(s + ds, d + dd, BH + 1), -EY, 4.25 * mm, 21 * mm, 18))                           # M10 под фланцы трубок PA / PB (H3410-036018 поз. 10)
    for d in MNT:
        c.append(H.cyl(W(SM, d, -1), EY, 5.1 * mm, 29 * mm, 20))
    H.cut(bm, c); out.append(X.obj(coll, M, "crossover_body", "561-60-62110", F5, bm, "hyd_cast", 7200.0, 25.0))
    for k in (0, 1):
        out += relief(coll, M, k)
    return out


def relief(coll, M, k):
    """Клапан 706-73-85600: координата u — от грани корпуса наружу, мм (9JY03226, разрез A-A; пропорции — фото komatsu.com)."""
    P, a = relief_axis(k); out = []; L = lambda prof: [(r * mm, t * mm) for r, t in prof]
    def part(tag, prof, mat="hyd_steel", closed=None, extra=None, rho=7850.0):
        q = H.Part(coll, M, tag, RV, F5); bm = q.add(mat, rho); H.lathe(bm, P, a, L(prof), 40, closed)
        if extra:
            extra(bm, q)
        out.append(q.done()); return out[-1]
    # 2 — втулка: хвостовик Ø19 с окнами, резьба M24×1,5, буртик Ø30,7, шестигранник 27
    q = H.Part(coll, M, "sleeve2", RV, F5); bm = q.add("hyd_steel")
    H.lathe(bm, P, a, L([(6.55, -49.6), (8.9, -49.6), (9.5, -49.0), (9.5, -15.6), (10.6, -15.4), (10.6, 0.05), (14.8, 0.05), (15.35, 0.6), (15.35, 14.0), (13.0, 14.6), (13.0, 14.7), (6.95, 14.7), (6.95, -8.0), (6.55, -8.4)]), 40, True)
    H.cut(bm, [H.cyl(P + a * (-35.0) * mm - u * 0.012, u, 3.0 * mm, 0.024, 20) for u in H.perp(a)] + [H.cyl(P + a * (-19.0) * mm, H.perp(a)[0], 1.0 * mm, 0.012, 12)])
    H.thread(q.add("hyd_steel"), P - a * 14.6 * mm, a, 11.6 * mm, 24 * mm, 1.5 * mm, 10.6 * mm)
    H.hexa(q.add("hyd_steel"), P + a * 14.65 * mm, a, 27 * mm, 7.2 * mm, bore=6.95 * mm); out.append(q.done())
    # 3 — седло: ввёрнуто в хвостовик втулки, канал Ø8, канавка под кольцо 11 и шайбы 12
    part("seat3", [(4.0, -62.0), (9.0, -62.0), (9.9, -61.2), (9.9, -59.6), (8.05, -59.6), (8.05, -53.6), (9.9, -53.6), (9.9, -49.75), (6.45, -49.75), (6.45, -42.2), (5.7, -41.0), (4.0, -42.4)], closed=True)
    # 4 — клапан: стакан с отверстием-жиклёром, конус на седле
    part("poppet4", [(0.6, -43.05), (3.3, -43.05), (6.35, -40.05), (6.4, -39.4), (6.4, -19.5), (4.6, -19.5), (4.6, -36.0), (0.6, -36.0)], closed=True)
    # 5 — поршенёк внутри клапана, хвостовик — в пружину
    part("piston5", [(0, -35.2), (2.2, -35.2), (4.4, -34.6), (4.4, -26.0), (2.3, -25.4), (2.3, -12.5), (0, -12.0)], closed=False)
    # 6 — пружина Ø10 × 1,5
    q = H.Part(coll, M, "spring6", RV, F5); u, v = H.perp(a); n = 7.0; pts = []
    for i in range(int(n * 24) + 1):
        w = 2 * math.pi * i / 24; tt = -19.2 + 0.8 + (16.9 - 1.6) * min(1, max(0, (i / 24 - 0.75) / (n - 1.5))); pts.append(P + a * tt * mm + (u * math.cos(w) + v * math.sin(w)) * 4.95 * mm)
    H.solid(q.add("hyd_wire"), pts, 0.75 * mm, 10); out.append(q.done())
    # 7 — регулировочный винт M14×1,5 со шлицем, стержень, канавка колец 8 / 9
    q = H.Part(coll, M, "screw7", RV, F5); bm = q.add("hyd_steel")
    H.lathe(bm, P, a, L([(0, -11.4), (2.6, -11.4), (2.6, -2.2), (6.8, -2.0), (6.8, 1.2), (4.7, 1.2), (4.7, 5.0), (6.8, 5.0), (6.8, 8.0), (0, 8.0)]), 36, False)
    X.FST.stud(bm, P + a * 8.0 * mm, a, 13.7 * mm, 23.5 * mm, conv=H._bl)
    H.cut(bm, [_slot(P + a * 31.6 * mm, a)]); out.append(q.done())
    out.append(H.oring(coll, M, F5, RV, P + a * 2.5 * mm, a, 5.75 * mm, 1.0 * mm, "oring8")); q = H.Part(coll, M, "backup9", RV, F5)
    H.lathe(q.add("hyd_plastic", 2150.0), P, a, L([(4.75, 3.7), (6.75, 3.7), (6.75, 4.9), (4.75, 4.9)]), 36, True); out.append(q.done())
    # 10 — контргайка (момент корпуса клапана 93–123 Н·м)
    q = H.Part(coll, M, "nut10", RV, F5); H.hexa(q.add("hyd_steel"), P + a * 21.9 * mm, a, 24 * mm, 8.0 * mm, bore=7.1 * mm); out.append(q.done())
    # 11, 12, 13 — кольцо 07000-22016 с двумя защитными шайбами на седле, кольцо 07002-22434 под буртиком
    out.append(H.oring(coll, M, F5, "07000-22016", P - a * 56.6 * mm, a, 9.15 * mm, 1.05 * mm))
    for t0 in (-59.5, -55.0):
        q = H.Part(coll, M, "backup12", RV, F5); H.lathe(q.add("hyd_plastic", 2150.0), P, a, L([(8.1, t0), (10.15, t0), (10.15, t0 + 1.35), (8.1, t0 + 1.35)]), 40, True); out.append(q.done())
    out.append(H.oring(coll, M, F5, "07002-22434", P - a * 1.15 * mm, a, 12.05 * mm, 1.15 * mm))
    return out


def _slot(p, a):
    u, v = H.perp(a); bm = bmesh.new(); X.boxv(bm, p - a * 0.003 - u * 0.0011 - v * 0.009, u, v, a, 0.0022, 0.018, 0.006); return bm


# ------------------------------------------------ кронштейн 3 (рис. 395; план снят с изометрии 0,51 пкс/мм, ОЦЕНКА ±10 мм)
ZB = 2.841 - ZC                                      # ось болтов 1 (бобышки коробки ±0,104) от центра клапана
PLAN = [(x * mm, z * mm) for x, z in ((-149, -15), (-138, -25), (21, -23), (68, -94), (77, -100), (150, -100), (155, 28), (139, 44), (-49, 44), (-143, 20))]       # контур листа 3 от оси машины и оси болтов 1 — рис. 395
B1 = [(-0.104, 0.0), (0.104, 0.0)]                   # болты 1 M10×50


def build_bracket(coll, M):
    H.mats(M); out = []; O = V((0.0, Y_CROSS + H_BOSS, ZC + ZB)); mt = [XC + (BD / 2 - d) * mm for d in MNT]; zm = (SM - BS / 2) * mm - ZB
    q = H.Part(coll, M, "bracket", "561-88-86160", F6); bm = q.add("hyd_cast")
    X.plate(bm, O, EX, EZ, EY, X.rpoly(X.ccw(PLAN), 0.010, 4), T_BR, [X.circ(x, z, 0.0055, 20) for x, z in B1] + [X.circ(x, zm, D_CB, 28) for x in mt] + [X.circ(-0.135, 0.002, 0.0055, 20), X.circ(0.131, -0.085, 0.0055, 20), X.circ(0.086, 0.029, 0.0035, 12)], r=0.0008)
    for x in mt:                                                                                                  # подушки 34 × 34 × 28 под корпус, снизу цековка под болт 11
        sq = X.rpoly([(x - 0.017, zm - 0.017), (x + 0.017, zm - 0.017), (x + 0.017, zm + 0.017), (x - 0.017, zm + 0.017)], 0.002, 2); b2 = q.add("hyd_cast")
        X.plate(b2, O + EY * T_BR, EX, EZ, EY, sq, H_BLK, [X.circ(x, zm, 0.0068, 20)], r=0.0006)
        H.cut(b2, [H.cyl(O + EX * x + EZ * zm + EY * (T_BR - 0.001), EY, D_CB, H_BLK - T_SH + 0.001, 28)])
    P = X.path2([(0, 0), (0.0, 0.042), (0.0135, 0.071)], [0.006], 4); S = P[-1][0]                                 # стойка под клипсу у заднего левого угла
    X.bent(q.add("hyd_cast"), X.rpoly([(0, -0.0155), (S, -0.0155), (S, 0.0155), (0, 0.0155)], [0.0005, 0.007, 0.007, 0.0005], 4), [X.circ(S - 0.015, 0, 0.0055, 18)], 0.0045, P, lambda a, b, v: O + EY * (T_BR + b) + EX * (0.0915 + v) + EZ * (-0.0890 - a), r=0.0005)
    H.hexa(q.add("hyd_cast"), O + EY * T_BR + EX * 0.141 + EZ * 0.010, EY, 0.022, 0.020, bore=0.0044); out.append(q.done())
    for x, z in B1:                                                                                              # 1, 2
        out += H.bolt(coll, M, F6, "01010-81050", "01643-31032", 0.010, 0.050, O + EX * x + EZ * z + EY * T_BR, EY)
    for x in mt:                                                                                                  # 11, 12 — снизу в корпус
        out += H.bolt(coll, M, F6, "01010-81230", "01643-31232", 0.012, 0.030, O + EX * x + EZ * zm + EY * (T_BR + H_BLK - T_SH), -EY)
    return out


# ------------------------------------------------ трубки цилиндров: торцы фланцев (рис. 390 / 392 поз. 28, 29)
def cyl_frame(sx):
    """Оси цилиндра поворота (модуль hd785_steer_cyl): палец днища P1, ось A к штоку, U — ось пальцев, B — назад."""
    import hd785_susp_front as HSF
    import hd785_steer_front as HST
    P2 = V(HSF.joints('L' if sx > 0 else 'R')['CYL']); P1 = V((sx * HST.CYL_PIN[0], HST.CYL_Y, HST.CYL_PIN[1])); A = (P2 - P1).normalized()
    U = V(HST.kp_axis(sx)); U = (U - A * A.dot(U)).normalized(); B = A.cross(U) * (-sx); return P1, A, U, B.normalized()


H_TB = 0.108                                        # Т20 вынос оси трубки 28 от оси цилиндра назад — план 9JY03222 (|x| 0,60: z 2,500 при оси цилиндра 2,604), ±8 мм
FL_P = {(1, 0): (0.390, 1.150, 2.450), (1, 1): (0.455, 1.180, 2.470), (-1, 0): (-0.415, 1.165, 2.480), (-1, 1): (-0.475, 1.195, 2.450)}
# Т21 торцы фланцев трубок 29 (k 0) и 28 (k 1): план 9JY03222 (относительно пальцев) × изометрия рис. 395 (0,345 пкс/мм), ±20 мм; длины рукавов по каталогу сходятся при R 0,24…0,35 м
A30 = {1: 45.0, -1: 60.0}                            # Т23 выход угольника 30 от оси цилиндра вверх, ° — направление гайки трубки 29 на рис. 395
PHI = {(1, 0): 0.0, (1, 1): 0.0, (-1, 0): 0.0, (-1, 1): 0.0}   # Т22 поворот колена рукава у цилиндра от «вперёд» к оси машины, °


def cyl_port(sx, k):
    """Торец фланца трубки: k = 0 — трубка 29 (поршневая полость), 1 — 28 (штоковая). Точка, нормаль, станция вдоль оси."""
    P1, A, U, B = cyl_frame(sx); P = V(FL_P[sx, k]); return P, U, (P - P1).dot(A)


def build_cyl_tubes(coll, M):
    """Позиции 2, 28–36 рис. 390 / 392 на задней стороне цилиндров: угольник, трубки с фланцами, плита, скобы, кольца."""
    H.mats(M); out = []; pn = {1: ("H3410-036001", "707-86-68080", "707-86-68090", "02782-1062A", "707-88-02401"), -1: ("H3410-036003", "707-86-68100", "707-86-68110", "02782-10628", "707-88-03690")}
    ro, ri = 0.0136, 0.0098; fl = "07371-30640"
    for sx in (1, -1):
        fig, p28, p29, p30, p31 = pn[sx]; P1, A, U, B = cyl_frame(sx); bp = P1 + A * 0.14 + B * 0.089                 # торец бобышки днища (hd785_steer_cyl: t 0,14, 0,089 от оси)
        q30 = math.radians(A30[sx]); d30 = A * math.cos(q30) + U * math.sin(q30)
        o, Pe, ae = H.elbow(coll, M, fig, p30, bp, B, d30, 6, "07002-52434", H=0.045, L=0.045, tag="elbow"); out.append(o)
        out.append(H.boss_ring(coll, M, fig, "07002-52434", bp, B)); out.append(H.orfs_ring(coll, M, fig, "02896-51018", Pe, ae, 6))
        for k, pnt in ((0, p29), (1, p28)):
            Pf, n, t = cyl_port(sx, k); q = H.Part(coll, M, "steer_tube", pnt, fig)
            if k == 0:
                S0, a0 = Pe, ae
            else:                                                                                                    # бобышка у головки t 0,60: торец ORFS смотрит к днищу
                S0, a0 = P1 + A * 0.555 + B * H_TB, -A
            e = H.swivel(q.add("hyd_zinc"), S0, a0, 6); p0 = S0 + a0 * 0.0003
            if k == 0: pts = [p0, S0 + a0 * (e + 0.012), Pf - U * 0.062, Pf - U * 0.011]; rb = 0.034
            else: pts = [p0, P1 + A * ((0.61 - 0.231) / abs(A.x)) + B * H_TB, Pf - U * 0.100, Pf - U * 0.011]; rb = 0.055      # вдоль гильзы до |x| 0,61, косо вверх и в шейку фланца — рис. 395
            H.pipe(q.add("hyd_tube"), H.polyline(pts, rb, 10), ro, ri)
            sd = B; ld = A.cross(U).normalized()                                                                       # фланец: длинный шаг — поперёк цилиндра
            fb = q.add("hyd_tube"); poly = X.rpoly([(-0.033, -0.026), (0.033, -0.026), (0.033, 0.026), (-0.033, 0.026)], 0.006, 4)
            X.plate(fb, Pf - U * 0.020, ld, U.cross(ld).normalized(), U, poly, 0.020, r=0.0008)
            H.cut(fb, [H.cyl(Pf - U * 0.021, U, ri, 0.023, 28)] + [H.cyl(Pf - U * 0.021 + ld * (i * 0.0238) + U.cross(ld).normalized() * (j * 0.0111), U, 0.00425, 0.023, 18) for i in (-1, 1) for j in (-1, 1)])
            out.append(q.done())
            if k == 1:
                out.append(H.orfs_ring(coll, M, fig, "02896-51018", S0, a0, 6))
        # плита 31 у шеек фланцев (L.H. — с уступом, R.H. — со срезанными углами) и две скобы 33 с гайками 35
        a, b = cyl_port(sx, 0)[0], cyl_port(sx, 1)[0]; w = (b - a); w -= U * w.dot(U); L2 = w.length / 2; e = w.normalized(); nb = U.cross(e).normalized(); nb = nb if nb.dot(B) > 0 else -nb; th = 0.006
        yc = min(a.dot(U), b.dot(U)) - 0.036; mid = (a + b) / 2; mid += U * (yc - mid.dot(U)); s1 = 1.0 if e.cross(U).dot(nb) > 0 else -1.0; ev, uv = e, U * s1
        hs = [X.circ(g * L2 + r * 0.019, 0.0, 0.0055, 18) for g in (-1, 1) for r in (-1, 1)]; bm = bmesh.new(); z1 = L2 + 0.030
        poly = [(-z1, -0.014), (z1, -0.014), (z1, 0.014), (0.004, 0.014), (-0.004, 0.022), (-z1, 0.022)] if sx > 0 else [(-z1, -0.006), (-z1 + 0.012, -0.016), (z1 - 0.012, -0.016), (z1, -0.006), (z1, 0.014), (-z1, 0.014)]
        X.plate(bm, mid + nb * (ro + 0.0002), ev, uv, ev.cross(uv).normalized(), X.rpoly(poly, 0.003, 3), th, hs, r=0.0006)
        if ev.cross(uv).dot(nb) < 0: raise ValueError("плита 31: тройка осей")
        out.append(X.obj(coll, M, "tube_plate", p31, fig, bm, "hyd_tube"))
        for g in (-1, 1):
            c = mid + e * (g * L2); o, ends = H.ubolt(coll, M, fig, "07283-32738", c, U, nb, 0.0272, 0.038, 0.010, 0.034); out.append(o)
            for h in ends:
                out += H.nut(coll, M, fig, "01597-01009", "01643-31032", 0.010, h + nb * (ro + 0.0002 + th), nb)
    return out


# ------------------------------------------------ рукава 7, 8, 9 (рис. 395) и фланцы рис. 391 / 393
HOSES = [(1, 0, "07088-40606", 0.600), (1, 1, "07088-406A7", 0.750), (-1, 0, "07088-40606", 0.600), (-1, 1, "07088-40607", 0.700)]


def build_hoses(coll, M):
    H.mats(M); out = []
    for sx, k, pn, L in HOSES:
        Pv, nv = side_port(sx, k); Pc, nc, _ = cyl_port(sx, k); fig2 = F2 if sx > 0 else F4
        ph = math.radians(PHI[sx, k]); A, B = H.End(Pv, nv, flange="07371-30638"), H.End(Pc, nc, 90, V((-sx * math.sin(ph), 0, math.cos(ph))), flange="07371-30640")
        o, pts, rep = H.hose(coll, M, F6, pn, "xover_%s_%d_%d" % (pn, sx, k), A, B, 6, L); out += o
        for P, n, pf, l, f, b, w, d, Lb, wt in ((Pv, nv, "07371-30638", EZ, F6, "01010-80830", "01643-50823", 0.008, 0.030, 0.0016),
                                                (Pc, nc, "07371-30640", cyl_frame(sx)[1].cross(cyl_frame(sx)[2]).normalized(), fig2, "07372-21035", "01643-51032", 0.010, 0.035, 0.0020)):
            fl, holes = H.split_flange(coll, M, f, pf, P, n, l); out += fl; out.append(H.flange_ring(coll, M, F6, "07000-A3025", P, n, pf))
            for h in holes:
                out += H.bolt(coll, M, f, b, w, d, Lb, h, n, wt)
    return out


def build_crossover(coll, M):
    """H3410-036005 + 036006 + 036002 + 036004."""
    return build_valve(coll, M) + build_bracket(coll, M) + build_hoses(coll, M)
