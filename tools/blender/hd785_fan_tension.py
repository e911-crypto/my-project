"""Натяжитель ремня вентилятора A5080-004001 (рис. 116, JY018242): плита с валом 21 и кронштейн 32 на передней крышке, рычаг 1, шкив 3, тяга 26.

Замер рис. 116 (масштаб 1,104 пкс/мм на листе ×2, по окну привода генератора; изометрия): отверстия плиты и кронштейна совпали с отверстиями крышки
рис. 27 — плита (−165; −81; 323) и (−81; −262; 269), кронштейн (85; 170; 323) и прилив (168; 158); ось вала 21 — (y 254; z −207), ±8 мм. Плечи рычага:
шкив 150, проушина тяги 160 мм (±12). Место шкива — по длине ремня. Вал 21 короче рисунка на 25 мм: плоскость ремней задана шкивом коленвала (ОЦЕНКА).
Пружина 15 (6215-61-3480) на рисунке не показана — не построена, места нет в источниках. Оси двигателя, мм: x — назад, y — вверх, z — к левому борту."""
import bpy  # noqa: F401
import math

import bmesh
import numpy as np
from mathutils import Vector

import hd785_fastener as FST
import hd785_frame as HF
import hd785_sdf as SD
import hd785_waterpump as HPI

PIV = (254.0, -207.0)                                                  # ось вала 21 (y, z)
A_LOW, A_UP, BEND = 150.0, 160.0, 6.0                                  # плечо шкива, плечо тяги, излом рычага (град)
X_F, T_PL, T_BR = -747.0, 25.0, 25.0                                   # площадка крышки, толщины плиты 21 и основания кронштейна 32
X_STEP, X_HUB = -833.0, -885.0                                         # уступ вала Ø69 / Ø40 и перёд ступицы рычага
XA0, XA1, X_ROD = -870.0, -850.0, -836.0                               # полотно рычага и плоскость тяги
PLATE = [(-182, 336), (-66, 336), (-66, 224), (-150, 137), (-279, 137), (-279, 276), (-250, 288), (-182, 324)]      # контур плиты (z, y)
H22, H24 = [(-165.0, 323.0), (-81.0, 323.0)], [(-81.0, 269.0), (-262.0, 270.0)]
H32 = [(85.0, 322.0), (169.8, 321.9), (168.0, 158.0)]                  # болты 35 (М12 × 160), 36 (М12 × 105), 33 (М12 × 45)
TAB = (196.0, 144.0)                                                   # ухо кронштейна под тягу (y, z)


def solve(belt_len, target, set_tp):
    """Угол рычага (град, от вертикали вниз к −z), при котором длина ремня равна заданной; возвращает ось шкива (y, z) и угол."""
    f = lambda a: (PIV[0] - A_LOW * math.cos(math.radians(a)), PIV[1] - A_LOW * math.sin(math.radians(a)))
    def L(a): set_tp(f(a)); return belt_len() - target
    a0, a1 = -14.0, 12.0; l0, l1 = L(a0), L(a1); assert l0 * l1 < 0, "натяжитель: длина ремня %.0f…%.0f мм мимо %.0f" % (l0, l1, target)
    for _ in range(40):
        a = 0.5 * (a0 + a1); v = L(a)
        if v * l0 > 0: a0, l0 = a, v
        else: a1 = a
    set_tp(f(a)); return f(a), a


def eye(ang):
    """Ось пальца тяги (y, z) на верхнем плече."""
    b = math.radians(ang + BEND); return (PIV[0] + A_UP * math.cos(b), PIV[1] + A_UP * math.sin(b))


def build(ob, sdf, rev, bolt, washer, TP, ang, rim, fan):
    V = lambda x, y, z: Vector((x / 1e3, y / 1e3, z / 1e3)); XN = Vector((-1, 0, 0)); EY = eye(ang); x0r, x1r = rim
    cyl = lambda P, c, r, a, b: np.maximum(np.hypot(P[:, 1] - c[0], P[:, 2] - c[1]) - r, np.maximum(a - P[:, 0], P[:, 0] - b))
    # ---- вал 21 с плитой
    xp = X_F - T_PL

    def f21(P):
        d = SD.extrude(SD.poly2d(P[:, [2, 1]], PLATE) - 0.0, P[:, 0], xp, X_F, 2.0)
        d = SD.smin(d, cyl(P, PIV, 34.5, X_STEP, xp + 4.0), 4.0); d = np.minimum(d, cyl(P, PIV, 19.96, X_HUB - 0.5, X_STEP + 4.0))
        rel = np.maximum(np.abs(P[:, 1] - 162.0) - 19.0, X_F - 3.5 - P[:, 0])                  # выборка над литым валиком масляного паза крышки (HG.SLOT, выступает на 2 мм над площадками)
        cut = [rel] + [cyl(P, (y, z), 6.7, xp - 5, X_F + 5) for z, y in H22 + H24] + [cyl(P, (PIV[0], PIV[1] + s * 10.0), 4.3, X_HUB - 5, X_HUB + 24.0) for s in (1, -1)]
        return np.maximum(d, -np.min(cut, 0))
    ob("tp_shaft21", "6219-61-3820", sdf((X_HUB - 4, 132, -284), (X_F + 3, 341, -61), 1.5, f21), "steel")
    for L, pn, len_, t1, t2 in ((H22, "01011-81260", .160, "tp_washer23", "tp_bolt22"), (H24, "01010-81245", .045, "tp_washer25", "tp_bolt24")):
        for z, y in L:
            washer(t1, "01643-31232", (xp, y, z), (-1, 0, 0), 0.0065, 0.0115, 0.0025); bolt(t2, pn, (xp - 2.5, y, z), (-1, 0, 0), 0.012, len_)
    # ---- рычаг 1: ступица, плечо шкива с осью Ø40, плечо тяги с пальцем Ø26
    xc = x1r + 3.0                                                       # торец буртика за шкивом

    def f1(P):
        x = P[:, 0]; Q = P[:, 1:3]
        arm = np.minimum(SD.hull2(Q, PIV, 34.0, TP, 27.0) if hasattr(SD, "hull2") else SD.poly2d(Q, SD.hull_circles([(*PIV, 34.0), (*TP, 27.0)], 36)), SD.poly2d(Q, SD.hull_circles([(*PIV, 34.0), (*EY, 21.0)], 36)))
        d = SD.extrude(arm, x, XA0, XA1, 3.0)
        rib = np.minimum(SD.capsule(np.c_[np.zeros(len(P)), Q], (0, *PIV), (0, *TP), 7.0), SD.capsule(np.c_[np.zeros(len(P)), Q], (0, *PIV), (0, *EY), 7.0))
        d = SD.smin(d, SD.extrude(rib, x, XA0 - 9.0, XA0 + 6.0, 3.0), 4.0)
        d = np.maximum(d, -cyl(P, TP, 86.0, -2000.0, x1r + 1.5)) if XA0 - 9.0 < x1r + 1.5 else d         # ребро не доходит до шкива 3
        d = np.maximum(d, -cyl(P, fan[0], fan[1] + 4.0, -2000.0, x1r + 1.5))                                      # и до шкива вентилятора 13
        d = SD.smin(d, cyl(P, PIV, 37.5, X_HUB, X_STEP - 1.0), 5.0); d = SD.smin(d, cyl(P, TP, 27.0, XA0, -822.0), 4.0)
        d = SD.smin(d, cyl(P, TP, 29.0, xc - 4.0, XA0 + 4.0), 2.0); d = np.minimum(d, cyl(P, TP, 19.96, x0r + 21.0, XA0 + 6.0)); d = np.minimum(d, cyl(P, EY, 13.0, XA0 + 6.0, X_ROD + 13.5))
        cut = [cyl(P, PIV, 26.0, X_HUB - 5, X_STEP + 9), cyl(P, PIV, 36.5, X_STEP + 0.0, 0.0), cyl(P, EY, 3.4, X_ROD - 6.0, X_ROD + 20.0)]
        cut += [cyl(P, (TP[0] + s * 9.0, TP[1]), 3.4, x0r + 15.0, x0r + 40.0) for s in (1, -1)]
        return np.maximum(d, -np.min(cut, 0))
    lo = [min(PIV[k], TP[k], EY[k]) - 48.0 for k in (0, 1)]; hi = [max(PIV[k], TP[k], EY[k]) + 48.0 for k in (0, 1)]
    ob("tp_lever1", "6215-61-4740", sdf((x0r + 18.0, *lo), (X_ROD + 17.0, *hi), 1.5, f1), "steel", 7250.0)
    L = X_STEP - 1.0 - X_HUB
    for x0 in (X_STEP - 1.0 - 4.5, X_STEP - 1.0 - 4.5 - (L - 25.0) - 0.0):      # игольчатые подшипники 16 и сальники 18
        ob("tp_needle16", "6127-61-3910", rev((x0, *PIV), [(22.55, 0), (25.96, 0), (25.96, 16.0), (22.55, 16.0)]))
    for x0 in (X_STEP - 1.2, X_HUB + 4.2):
        ob("tp_seal18", "06122-04504", rev((x0, *PIV), [(22.55, 0), (25.96, 0), (25.96, 4.0), (22.55, 4.0)]), "rubber", 1300.0)
    ob("tp_race17", "6127-61-3920", rev((X_STEP - 0.1, *PIV), [(20.0, 0), (22.5, 0), (22.5, L - 0.2), (20.0, L - 0.2)]))
    HF._drill(ob("tp_plate20", "6215-61-3840", rev((X_HUB - 0.6, *PIV), [(0.0, 0), (41.0, 0), (42.0, 1.0), (42.0, 6.0), (0.0, 6.0)], 64, False)), [(V(X_HUB - 6.6, PIV[0], PIV[1] + s * 10.0), -XN, 0.0055, 0.0066) for s in (1, -1)])
    for s in (1, -1): bolt("tp_bolt19", "01435-01020", (X_HUB - 6.7, PIV[0], PIV[1] + s * 10.0), (-1, 0, 0), 0.010, 0.020)
    # ---- шкив: подшипники 4, втулка 5, шайба 7 с болтами 8, сальник 9, крышка 10 с кольцом 11, стопорное 12, клапан 13
    ob("tp_seal9", "07012-00065", rev((x1r - 0.5, *TP), [(29.2, 0), (44.9, 0), (44.9, 6.0), (20.1, 6.0), (20.1, 2.0), (29.2, 2.0)]), "rubber", 1300.0)
    b1, b2 = x1r - 7.0, x0r + 46.0
    for x0 in (b1, b2): ob("tp_bearing4", "06330-06308", rev((x0, *TP), [(20.0, 0), (45.0, 0), (45.0, 23.0), (20.0, 23.0)]))
    ob("tp_spacer5", "6215-61-4760", rev((b1 - 23.0, *TP), [(20.05, 0), (25.0, 0), (25.0, b1 - 23.0 - b2), (20.05, b1 - 23.0 - b2)]))
    HF._drill(ob("tp_plate7", "6162-62-3830", rev((x0r + 20.9, *TP), [(0.0, 0), (24.0, 0), (24.0, 5.0), (0.0, 5.0)], 48, False)), [(V(x0r + 15.9, TP[0] + s * 9.0, TP[1]), -XN, 0.0045, 0.0056) for s in (1, -1)])
    for s in (1, -1): bolt("tp_bolt8", "01010-80816", (x0r + 15.9, TP[0] + s * 9.0, TP[1]), (-1, 0, 0), 0.008, 0.016)
    ob("tp_cover10", "6215-61-4720", rev((x0r + 9.0, *TP), [(0.0, 0), (44.9, 0), (44.9, 6.0), (0.0, 6.0)], 64, False))
    ob("tp_ring12", "04065-09030", rev((x0r + 2.9, *TP), [(40.0, 0), (44.9, 0), (44.9, 2.5), (40.0, 2.5)]))
    ob("tp_ring6", "04065-09030", rev((b2 - 23.1, *TP), [(40.0, 0), (44.9, 0), (44.9, 2.5), (40.0, 2.5)]))
    bm = bmesh.new(); FST.hex_plug(bm, V(x0r + 2.9, *TP), XN, 0.0055, 0.010, conv=HF._bl); ob("tp_valve13", "07029-00000", bm, "zinc")
    # ---- тяга 26 (Ø24, 485 мм, резьба со второй половины) с шайбами 27, 28, гайками 29; палец: шайба 31, болт 30
    E, T = Vector((X_ROD, *EY)), Vector((X_ROD, *TAB)); r = (T - E).normalized(); D = (T - E).length

    def f26(P):
        q = P - np.array(E); t = q @ np.array(r); p = np.linalg.norm(q - t[:, None] * np.array(r), axis=1); s = np.abs(q[:, 0])
        d = np.maximum(p - 11.9, np.maximum(20.0 - t, t - 485.0)); e = np.maximum(np.linalg.norm(q[:, 1:3], axis=1) - 28.0, s - 11.5); fl = np.maximum(np.maximum(np.abs(q @ np.array(Vector((0, -r.z, r.y)))) - (24.0 - 0.18 * np.clip(t, 0, 65)), s - 11.5), np.maximum(-t, t - 65.0))
        d = SD.smin(SD.smin(d, fl, 6.0), e, 4.0); return np.maximum(d, -(np.hypot(q[:, 1], q[:, 2]) - 13.2))
    End = E + r * 487.0; lo = [min(E[k], End[k]) - 32.0 for k in range(3)]; hi = [max(E[k], End[k]) + 32.0 for k in range(3)]
    ob("tp_rod26", "6219-81-2210", sdf(lo, hi, 1.5, f26), "steel")
    washer("tp_washer31", "6215-61-4730", (X_ROD + 13.6, *EY), (1, 0, 0), 0.0044, 0.020, 0.004); bolt("tp_bolt30", "01010-80816", (X_ROD + 17.6, *EY), (1, 0, 0), 0.008, 0.016)
    face = D + 11.0
    for tag, pn, t0, ro, h in (("tp_washer27", "6219-81-2220", face, 25.0, 10.0), ("tp_washer28", "01643-32460", face + 10.1, 22.0, 4.0)):
        p = E + r * t0; washer(tag, pn, tuple(p), tuple(r), 0.0125, ro / 1e3, h / 1e3)
    for k in (0, 1):
        bm = bmesh.new(); FST.nut(bm, V(*(E + r * (face + 14.3 + 19.2 * k))), r, 0.024, 0.019, conv=HF._bl); ob("tp_nut29", "01580-02419", bm, "zinc")
    # ---- кронштейн 32: основание на трёх болтах, наклонное ухо под тягу и две косынки
    xb = X_F - T_BR; n = np.array(r); w = np.array((0.0, -r.z, r.y))
    base = SD.hull_circles([(z, y, 15.0) for z, y in H32] + [(100.0, 215.0, 15.0)], 24)

    def f32(P):
        q = P - np.array(T); t = q @ n; s = q @ w; x = P[:, 0]
        d = SD.extrude(SD.poly2d(P[:, [2, 1]], base), x, xb, X_F, 3.0)
        ear = np.maximum(np.maximum(np.abs(t) - 11.0, np.where(x < X_ROD, np.hypot(q[:, 0], s) - 30.0, np.abs(s) - 30.0)), x - (X_F - 8.0)); d = SD.smin(d, ear, 6.0)
        for s0 in (-24.0, 24.0):                                         # косынки от уха к верху основания
            g = np.maximum(np.maximum(np.abs(s - s0) - 6.0, np.maximum(-t - 95.0, t)), np.maximum((xb - x) - (xb - X_ROD) * np.clip(1.0 + t / 95.0, 0, 1), x - (X_F - 8.0))); d = SD.smin(d, g, 5.0)
        cut = [cyl(P, (y, z), 6.7, xb - 90, X_F + 5) if i < 0 else cyl(P, (y, z), 6.7, xb - 5, X_F + 5) for i, (z, y) in enumerate(H32)] + [cyl(P, (y, z), 14.0, xb - 90, xb) for z, y in H32]
        cut.append(np.maximum(np.hypot(q[:, 0], s) - 13.5, np.abs(t) - 160.0) if True else 0)
        return np.maximum(d, -np.min(cut, 0))
    ob("tp_bracket32", "6219-81-2230", sdf((X_ROD - 34, 130, 60), (X_F + 3, 342, 205), 1.5, f32), "steel")
    for (z, y), pn, len_, t in zip(H32, ("01011-81260", "01011-81205", "01010-81245"), (.160, .105, .045), ("35", "36", "33")):
        washer("tp_washer37" if t != "33" else "tp_washer34", "01643-31232", (xb, y, z), (-1, 0, 0), 0.0065, 0.0115, 0.0025); bolt("tp_bolt" + t, pn, (xb - 2.5, y, z), (-1, 0, 0), 0.012, len_)
