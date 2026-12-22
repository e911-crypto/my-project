"""Komatsu HD785-7 — задняя панель (22.12.2026): фонари E0302-021001 (кронштейн) и E0302-010002 (фонари, фары заднего хода, зуммер), камера
заднего вида (жгут W3155-002001), инжекторы автосмазки W3122-010005 (балка, 2 блока по 9, рукава), таблички на цилиндрах задней подвески.

Источники: рис. 236, 237, 742, 757; фото IMG_1620 (камера c20) и IMG_1593 (c93). Масштаб в зоне рамы сверен по табличкам и цилиндрам; размеры и
места — docs/measure/rear_panel.md. Было: сзади между цилиндрами подвески пусто (ни одного фонаря).
Оси машины: x — влево (+), y — вверх, z — вперёд; задняя сторона — (−z).
"""
import math
import os
import sys

import bmesh
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame as F  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

GB, GL, GI, GM = "E0302-021001", "E0302-010002", "W3122-010005", "W3155-002001"
YP, TP, ZP0, ZP1, XP = 2.280, 0.0032, -2.385, -2.545, 0.575            # плита 561-86-82713: верх, толщина, передний и задний край, полудлина
XPAD, ZPAD, YPAD = 0.645, (-2.470, -2.240), (2.095, 2.340)             # приварные площадки рамы 25 мм с резьбой М14 (внутренняя грань рогов x 0,67) — ОЦЕНКА
LX, LYC, LW, LH = (0.347, 0.187, -0.005, -0.187, -0.347), 2.185, 0.152, 0.142      # фонари: центры x, высота центра, ширина, высота
ZF = -2.556                                                            # лицо кронштейнов фонарей
CUS = (0.555, -2.425)                                                  # подушки 565-03-11270 (x, z)
BY0, BY1, ZB = 1.945, 2.015, -2.360                                    # балка 561-95-83141: низ, верх, задняя грань стенки
INJ = (0.250, -0.259)                                                  # центры блоков инжекторов (x)
R_ = -EZ                                                               # наружу (назад)


def rr(w, h, r, cx=0.0, cy=0.0, n=5):
    """Прямоугольник со скруглёнными углами; число точек постоянно (для сечений переменной формы)."""
    return [(cx + sx * (w / 2 - r) + r * math.cos(math.radians(a0 + 90.0 * k / n)), cy + sy * (h / 2 - r) + r * math.sin(math.radians(a0 + 90.0 * k / n)))
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for k in range(n + 1)]


def bracket(coll, M):
    """Плита 1 на двух подушках 2, кронштейны 5 и площадки рамы."""
    out = []; bm = bmesh.new()
    holes = [circ(s * CUS[0], CUS[1], 0.0056, 14) for s in (1, -1)]
    for x in REV_X:                                                    # ключевые отверстия под разъём и шпильку фары
        holes.append(rpoly([(x - 0.016, -2.470), (x + 0.016, -2.470), (x + 0.016, -2.438), (x + 0.0056, -2.428), (x + 0.0056, -2.418), (x - 0.0056, -2.418), (x - 0.0056, -2.428), (x - 0.016, -2.438)], 0.004, 3))
    holes += [circ(ALM[0] + d, -2.460, 0.0056, 12) for d in (-0.046, 0.046)] + [circ(CAM + d, -2.440, 0.0046, 12) for d in (-0.040, 0.040)]
    holes += [circ(x, -2.505, 0.0046, 12) for x in LBOLT]
    X.plate(bm, (0, YP - TP, 0), EX, EZ, EY, rpoly(rect(-XP, ZP1 + 0.001, XP, ZP0 - 0.001), 0.004, 3), TP, holes, r=0.001)
    for z, s in ((ZP0, -1), (ZP1, 1)):
        X.plate(bm, (0, YP - 0.0165, z), EX, EY, EZ * s, rect(-XP + 0.002, 0.0, XP - 0.002, 0.0160), TP, r=0.001)
    out.append(X.obj(coll, M, "lamp_plate", "561-86-82713", GB, bm, "ext_black"))
    yb = YP - TP - 0.042
    for s in (1, -1):
        sx = V((s, 0, 0)); bm = bmesh.new()
        X.plate(bm, (s * (XPAD + 0.0125), 0, 0), EZ, EY, EX, rpoly(rect(ZPAD[0], YPAD[0], ZPAD[1], YPAD[1]), 0.012, 4), 0.0,) if False else None
        X.plate(bm, (min(s * XPAD, s * 0.6705), 0, 0), EZ, EY, EX, rpoly(rect(ZPAD[0], YPAD[0], ZPAD[1], YPAD[1]), 0.012, 4), 0.0255,
                [circ(-2.425, y, 0.0060, 14) for y in (2.120, 2.166)] + [circ(-2.290, y, 0.0060, 14) for y in (2.235, 2.305)], r=0.002)
        out.append(X.obj(coll, M, "frame_pads", "561-46-8A001", "J3100-118001", bm, "ext_black"))
        bm = bmesh.new()                                               # кронштейн 5
        X.plate(bm, (0, yb - 0.006, 0), EX, EZ, EY, rpoly([(s * 0.500, -2.378), (s * (XPAD - 0.0002), -2.378), (s * (XPAD - 0.0002), -2.472), (s * 0.530, -2.472), (s * 0.500, -2.450)], 0.004, 3), 0.006,
                [circ(s * (CUS[0] + a), CUS[1] + b, 0.0046, 12) for a, b in ((-0.027, 0.020), (0.027, -0.020))], r=0.001)
        X.plate(bm, (min(s * (XPAD - 0.0062), s * (XPAD - 0.0002)), 0, 0), EZ, EY, EX, rpoly([(-2.455, yb - 0.003), (-2.448, YPAD[0] + 0.004), (-2.402, YPAD[0] + 0.004), (-2.395, yb - 0.003)], [0.0, 0.02, 0.02, 0.0], 5), 0.006,
                [circ(-2.425, y, 0.0075, 14) for y in (2.120, 2.166)], r=0.001)
        out.append(X.obj(coll, M, "lamp_bracket", "561-06-82720", GB, bm, "ext_black"))
        for y in (2.120, 2.166):
            out += X.bolt(coll, M, "E0302-010003", "01010-81425", "01643-31445", 0.014, 0.025, (s * (XPAD - 0.0062), y, -2.425), -sx)
        c = V((s * CUS[0], yb, CUS[1])); bm = bmesh.new()               # подушка: фланец-ромб, резина, шпилька М10
        X.plate(bm, c, EX, EZ, EY, rpoly([(-0.040, 0.012), (-0.040, 0.030), (-0.010, 0.030), (0.040, -0.012), (0.040, -0.030), (0.010, -0.030)], 0.006, 3), 0.003, [circ(a, b, 0.0046, 12) for a, b in ((-0.027, 0.020), (0.027, -0.020))], r=0.0008)
        X.rev(bm, c + EY * 0.0028, EY, [(0.0, 0.0), (0.0185, 0.0), (0.0195, 0.004), (0.0180, 0.018), (0.0195, 0.034), (0.0185, 0.0390), (0.0, 0.0390)], 28)
        out.append(X.obj(coll, M, "cushion", "565-03-11270", GB, bm, "ext_rubber", 1300.0))
        bm = bmesh.new(); FST.stud(bm, c + EY * 0.0410, EY, 0.010, 0.022, conv=_bl); out.append(X.obj(coll, M, "cushion_stud", "565-03-11270", GB, bm, "ext_zinc"))
        out += X.nut_w(coll, M, GB, "01580-11008", "01643-31032", 0.010, V((c.x, YP + 0.0001, c.z)), EY, 0.008)
        for a, b in ((-0.027, 0.020), (0.027, -0.020)):
            q = c + EX * a + EZ * b
            out += X.bolt(coll, M, GB, "01010-80825", "01643-30823", 0.008, 0.025, q + EY * 0.0031, EY, 0.0016)
            out += X.nut_w(coll, M, GB, "01580-10806", "01643-30823", 0.008, q - EY * 0.0061, -EY, 0.0065, 0.0016)
    return out


REV_X, ALM, CAM = (0.178, -0.345), (-0.190, 0.120), 0.012               # фары заднего хода, зуммер (x, ширина), камера
LBOLT = (0.395, 0.267, 0.140, 0.045, -0.055, -0.140, -0.267, -0.395)    # 8 болтов М8×25 кронштейнов фонарей


def lamp_set(coll, M, xs, pn, cols, bolts):
    """Кронштейн фонарей (полка под плитой, лицо, щёки) и фонари 152 × 142 с линзами."""
    out = []; xa, xb = max(xs) + LW / 2 + 0.006, min(xs) - LW / 2 - 0.006; ytop = YP - TP - 0.0004; bm = bmesh.new()
    X.plate(bm, (0, ytop - 0.0025, 0), EX, EZ, EY, rpoly(rect(xb, ZF + 0.001, xa, -2.478), 0.003, 3), 0.0025, [circ(x, -2.505, 0.0046, 12) for x in bolts], r=0.0006)
    X.plate(bm, (0, 0, ZF), EX, EY, EZ, rpoly(rect(xb, LYC - LH / 2 - 0.006, xa, ytop - 0.0004), 0.004, 3), 0.0025, [circ(x, LYC, 0.018, 20) for x in xs], r=0.0006)
    for x, d in ((xa, -1), (xb, 1)):
        X.plate(bm, (x + (0 if d > 0 else -0.0025), 0, 0), EZ, EY, EX, [(ZF + 0.001, ytop - 0.001), (ZF + 0.001, LYC - LH / 2 - 0.004), (ZF + 0.022, LYC - LH / 2 - 0.004), (-2.480, ytop - 0.001)], 0.0025, r=0.0006)
    out.append(X.obj(coll, M, "lamp_case", pn, GL, bm, "ext_black"))
    for x, (col, lpn, refl) in zip(xs, cols):
        o = V((x, LYC, ZF - 0.0002)); bm = bmesh.new()                 # корпус-чаша: дно с отверстием провода, стенка 3 мм, глубина 24; патроны ламп
        X.plate(bm, o, -EX, EY, R_, rr(LW, LH, 0.024), 0.003, [circ(0.0, 0.0, 0.0075, 16)], r=0.001)
        X.plate(bm, o + R_ * 0.0028, -EX, EY, R_, rr(LW, LH, 0.024), 0.0212, [rr(LW - 0.006, LH - 0.006, 0.021)], r=0.001)
        bulbs = ((-0.034, "08105-12420"), (0.034, "08102-02403")) if col == "ext_amber_lens" else ((0.0, "08104-12420"),)
        for a, bpn in bulbs:
            X.boxv(bm, o + V((a - 0.010, -0.030, 0)) + R_ * 0.0245, EX, EY, EZ, 0.020, 0.010, 0.022)
        out.append(X.obj(coll, M, "lamp_base", pn, GL, bm, "ext_black", 1200.0))
        for a, bpn in bulbs:                                           # лампа: цоколь BA15 и колба, ось вертикально
            q = o + V((a, -0.0198, 0)) + R_ * 0.0125; k = 0.62 if bpn == "08102-02403" else 1.0; bm = bmesh.new(); X.rev(bm, q, EY, [(0.0, 0.0), (0.0074 * k, 0.0), (0.0074 * k, 0.012), (0.0, 0.012)], 18)
            out.append(X.obj(coll, M, "bulb_cap", bpn, GL, bm, "ext_steel")); bm = bmesh.new()
            X.rev(bm, q + EY * 0.0122, EY, [(0.0, 0.0), (0.0070 * k, 0.0), (0.0102 * k, 0.010 * k), (0.0108 * k, 0.018 * k), (0.0088 * k, 0.026 * k), (0.0045 * k, 0.0305 * k), (0.0, 0.0318 * k)], 20)
            out.append(X.obj(coll, M, "bulb_glass", bpn, GL, bm, "ext_led", 2500.0))
        bm = bmesh.new()                                               # линза-крышка: лист 2,5 мм с бортиком, валик по краю, горизонтальный стык
        X.plate(bm, o + R_ * 0.0242, -EX, EY, R_, rr(LW - 0.001, LH - 0.001, 0.0235), 0.0095, [rr(LW - 0.008, LH - 0.008, 0.020)], r=0.0035, nr=4)
        for y0, y1 in ((-LH / 2 + 0.0035, -0.0004), (0.0004, LH / 2 - 0.0035)):
            X.plate(bm, o + R_ * 0.0305, -EX, EY, R_, rpoly(rect(-LW / 2 + 0.0035, y0, LW / 2 - 0.0035, y1), [0.020, 0.020, 0.0005, 0.0005] if y0 < -0.01 else [0.0005, 0.0005, 0.020, 0.020], 5), 0.0025, r=0.0008)
        for k in range(9):                                             # вертикальное рифление
            X.plate(bm, o + R_ * 0.0328 - EX * (-0.052 + 0.013 * k), -EX, EY, R_, rr(0.0105, LH - 0.036, 0.003, n=3), 0.0008, r=0.0004)
        if refl:                                                       # катафот
            X.plate(bm, o + R_ * 0.0329 - EX * (0.030 * refl), -EX, EY, R_, rr(0.058, 0.072, 0.004, n=3), 0.0016, r=0.0008)
        out.append(X.obj(coll, M, "lamp_lens", lpn, GL, bm, col, 1200.0))
    for x in bolts:
        out += X.bolt(coll, M, GL, "01010-80825", "01643-30823", 0.008, 0.025, V((x, YP + 0.0001, -2.505)), EY, 0.0016)
        out += X.nut_w(coll, M, GL, "01580-10806", "01643-30823", 0.008, V((x, ytop - 0.0026, -2.505)), -EY, 0.0065, 0.0016)
    return out


def reverse_lamp(coll, M, x):
    """Фара заднего хода 421-06-23350: корпус-раструб 125 × 98, стекло 421-06-23320, лапа и шпилька М10 в ключевом отверстии плиты."""
    out = []; y = YP + 0.037 + 0.049; o = V((x, y, -2.532)); bm = bmesh.new()
    L = []
    for w, h, r, d in ((0.070, 0.056, 0.012, 0.082), (0.082, 0.066, 0.014, 0.076), (0.119, 0.092, 0.012, 0.026), (0.125, 0.098, 0.014, 0.020), (0.125, 0.098, 0.014, 0.003), (0.119, 0.092, 0.012, 0.0), (0.107, 0.080, 0.009, 0.0), (0.106, 0.079, 0.009, 0.004)):
        L.append([bm.verts.new(_bl(o + EX * a + EY * b + EZ * d)) for a, b in rr(w, h, r)])
    bm.faces.new(L[0]); bm.faces.new(L[-1][::-1]); n = len(L[0])
    for a, b in zip(L[:-1], L[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    X.boxv(bm, o + V((-0.016, -0.0865, 0.028)), EX, EY, EZ, 0.032, 0.005, 0.030)
    for a in (-0.0205, 0.0165):
        X.boxv(bm, o + V((a, -0.0865, 0.028)), EX, EY, EZ, 0.004, 0.047, 0.030)
    out.append(X.obj(coll, M, "lamp_reverse", "421-06-23350", GL, bm, "ext_black", 1200.0))
    bm = bmesh.new(); X.plate(bm, o + EZ * 0.0036, -EX, EY, R_, rr(0.1055, 0.0785, 0.0085), 0.0025, r=0.0008)
    for k in range(12):
        X.plate(bm, o + EZ * 0.0012 - EX * (-0.044 + 0.008 * k), -EX, EY, R_, rr(0.0062, 0.066, 0.002, n=2), 0.0008, r=0.0004)
    out.append(X.obj(coll, M, "lamp_glass", "421-06-23320", GL, bm, "ext_led", 2500.0))
    bm = bmesh.new(); FST.stud(bm, V((x, y - 0.0865, -2.423 - 0.066)) if False else V((x, YP + 0.0002, -2.489)), EY, 0.010, 0.012, conv=_bl); out.append(X.obj(coll, M, "lamp_stud", "421-06-23350", GL, bm, "ext_zinc"))
    return out


HB_X = (0.460, 0.300, 0.235, 0.095, -0.062, -0.112, -0.268, -0.435)      # бобышки с резьбой М10 на плите под хомуты жгута (x), z −2,410


def harness(coll, M):
    """Жгут 561-84-86130 под плитой: ствол на 8 точках (хомуты 13–19, болты 20 снизу в бобышки плиты), отводы к фонарям, фарам, зуммеру, разъёмы."""
    import hd785_front_support as FS
    out = []; zb = -2.410; yb = YP - TP; bm = bmesh.new()
    for x in HB_X:
        X.rev(bm, V((x, YP - 0.0003, zb)), EY, [(0.0043, 0.0), (0.0090, 0.0), (0.0090, 0.0140), (0.0043, 0.0140)], 20)
    out.append(X.obj(coll, M, "lamp_plate_boss", "561-86-82713", GB, bm, "ext_black"))
    pns = ("04434-50510", "04434-52210", "08053-01510", "04434-51010", "04434-51710", "08053-01510", "04434-50810", "04434-50810"); yc = yb - 0.0014 - 0.0072; zc = zb - 0.022
    for k, (x, pn) in enumerate(zip(HB_X, pns)):
        bm = bmesh.new(); FS.p_clip(bm, V((x, yb - 0.0002, zb)), -EY, -EZ, 0.0070); out.append(X.obj(coll, M, "clip", pn, GL, bm, "ext_zinc"))
        out += X.bolt(coll, M, GL, "01010-81016", "01643-31032", 0.010, 0.016, V((x, yb - 0.0016, zb)), -EY)
    bm = bmesh.new(); X.tube(bm, [V((0.500, yc, zc)), V((-0.470, yc, zc)), V((-0.560, yc - 0.015, zc + 0.030)), V((-0.600, 2.330, -2.300)), V((-0.600, 2.600, -2.140)), V((-0.600, 2.606, -1.800))], 0.0062, 0.06, 14)
    for x in LX:                                                       # к фонарям — сквозь отверстие лица кронштейна в корпус
        X.tube(bm, [V((x + 0.030, yc, zc)), V((x + 0.030, yc - 0.040, -2.452)), V((x, LYC, -2.500)), V((x, LYC, ZF - 0.010))], 0.0036, 0.03, 10)
    for x in REV_X:
        X.tube(bm, [V((x + 0.024, yc, zc)), V((x + 0.010, yc - 0.010, -2.450)), V((x + 0.008, YP + 0.010, -2.455)), V((x, YP + 0.070, -2.466)), V((x, YP + 0.086, -2.452))], 0.0034, 0.02, 10)
    X.tube(bm, [V((ALM[0] + 0.030, yc, zc)), V((ALM[0] + 0.030, YP - 0.030, -2.395)), V((ALM[0] + 0.030, YP + 0.040, -2.372)), V((ALM[0] + 0.030, YP + 0.052, -2.412))], 0.0030, 0.02, 10)
    X.tube(bm, [V((CAM + 0.040, yc, zc)), V((CAM + 0.040, YP - 0.030, -2.372)), V((CAM, YP + 0.060, -2.372)), V((CAM, YP + 0.078, -2.420))], 0.0028, 0.02, 10)
    out.append(X.obj(coll, M, "harness", "561-84-86130", GL, bm, "ext_rubber", 1500.0)); bm = bmesh.new()
    for x in (0.415, 0.150, -0.330):                                   # разъёмы на стволе
        X.plate(bm, V((x, yc - 0.0085, zc - 0.0100)), EX, EZ, EY, rr(0.046, 0.021, 0.003, 0.0, 0.0105, n=3), 0.017, r=0.0015); X.boxv(bm, V((x - 0.008, yc - 0.0115, zc - 0.006)), EX, EY, EZ, 0.016, 0.004, 0.012)
    out.append(X.obj(coll, M, "connector", "561-84-86130", GL, bm, "ext_black", 1300.0)); bm = bmesh.new()
    X.rev(bm, V((-0.360, yc, zc)), -EX, [(0.0063, 0.0), (0.0076, 0.0), (0.0076, 0.0045), (0.0063, 0.0045)], 20); out.append(X.obj(coll, M, "band", "08034-20414", GL, bm, "ext_black", 1200.0))
    return out


def alarm_camera(coll, M):
    out = []; x, w = ALM; o = V((x, YP + 0.0002, -2.500)); h = 0.104; bm = bmesh.new()
    X.plate(bm, o, EX, EZ, EY, rpoly([(-w / 2, 0.0), (w / 2, 0.0), (w / 2, 0.058), (w / 2 - 0.022, 0.082), (-w / 2 + 0.022, 0.082), (-w / 2, 0.058)], 0.004, 3), h,
            [circ(d, 0.040, 0.0052, 12) for d in (-0.046, 0.046)], r=0.003, nr=3)
    out.append(X.obj(coll, M, "alarm", "08164-B0000", GL, bm, "ext_black", 1300.0))
    bm = bmesh.new(); X.plate(bm, o + EY * h / 2 + R_ * 0.0002, -EX, EY, R_, rr(w - 0.010, h - 0.010, 0.003), 0.002, r=0.0008)
    for i in range(5):
        for j in range(5):
            if abs(i - 2) + abs(j - 2) < 4:
                X.rev(bm, o + EY * (h / 2 + 0.006 * (j - 2)) - EX * 0.006 * (i - 2) + R_ * 0.0021, R_, [(0.0, 0.0), (0.0018, 0.0), (0.0016, 0.0006), (0.0, 0.0006)], 8)
    out.append(X.obj(coll, M, "alarm_face", "08164-B0000", GL, bm, "ext_grey", 1300.0))
    for d in (-0.046, 0.046):
        out += X.bolt(coll, M, GL, "01010-81095", "01643-31032", 0.010, 0.095, o + V((d, h + 0.0001, 0.040)), EY)
    c = V((CAM, YP + 0.078, -2.500)); bm = bmesh.new()                  # камера: скоба, корпус, бленда, объектив (номер — НЕТ ДАННЫХ, по фото)
    X.boxv(bm, (CAM - 0.050, YP + 0.0002, -2.470), EX, EY, EZ, 0.100, 0.004, 0.055)
    for s in (-0.050, 0.046):
        X.plate(bm, (CAM + s, 0, 0), EZ, EY, EX, rpoly([(-2.470, YP + 0.001), (-2.415, YP + 0.001), (-2.425, YP + 0.095), (-2.460, YP + 0.095)], [0, 0, 0.012, 0.012], 4), 0.004, r=0.001)
    X.plate(bm, c + EZ * 0.075, -EX, EY, R_, rr(0.082, 0.062, 0.008), 0.080, r=0.004, nr=3)
    for d in (-1, 1):
        X.rev(bm, c + V((d * 0.041, 0, 0.055)), V((d, 0, 0)), [(0.0, 0.0), (0.008, 0.0), (0.008, 0.0045), (0.0, 0.0045)], 14)
    X.plate(bm, c + EY * 0.033 + EZ * 0.045, EX, EZ, EY, rect(-0.044, -0.070, 0.044, 0.030), 0.002, r=0.0006)
    out.append(X.obj(coll, M, "camera", "НЕТ ДАННЫХ", GM, bm, "ext_black", 1800.0))
    bm = bmesh.new(); X.plate(bm, c + R_ * 0.0052, -EX, EY, R_, rr(0.060, 0.044, 0.006), 0.0025, [rr(0.040, 0.025, 0.003)], r=0.0008)
    out.append(X.obj(coll, M, "camera_frame", "НЕТ ДАННЫХ", GM, bm, "ext_label", 1200.0))
    bm = bmesh.new(); X.plate(bm, c + R_ * 0.0051, -EX, EY, R_, rr(0.0405, 0.0255, 0.003), 0.0008, r=0.0003); X.rev(bm, c + R_ * 0.0059, R_, [(0.0, 0.0), (0.0085, 0.0), (0.007, 0.002), (0.0, 0.0032)], 20)
    out.append(X.obj(coll, M, "camera_lens", "НЕТ ДАННЫХ", GM, bm, "ext_glass", 2500.0))
    for d in (-0.040, 0.040):
        out += X.bolt(coll, M, GM, "01010-80816", "01643-30823", 0.008, 0.016, V((CAM + d, YP + 0.0044, -2.440)), EY, 0.0016) if False else []
    return out


def injectors(coll, M):
    """Балка 4 на кронштейнах 5, 6 и 12, два блока 561-95-83030 по 9 инжекторов, рукава."""
    out = []; bm = bmesh.new(); t = 0.006; XB = 0.585; zf = ZB + 0.050
    ms = [x + d for x in INJ for d in (-0.112, 0.112)]
    X.plate(bm, (0, 0, ZB), EX, EY, EZ, rpoly(rect(-XB, BY0, XB, BY1), 0.004, 3), t, [circ(x, 1.992, 0.0046, 12) for x in ms], r=0.0015)
    X.plate(bm, (0, BY1 - t, 0), EX, EZ, EY, rect(-XB, ZB + t - 0.0005, XB, zf), t, [circ(s * a, ZB + 0.028, 0.0068, 12) for s in (1, -1) for a in (0.535, 0.570)] + [circ(d, ZB + 0.028, 0.0056, 12) for d in (-0.020, 0.020)], r=0.0015)
    X.plate(bm, (0, BY0, 0), EX, EZ, EY, rect(-XB, ZB + t - 0.0005, XB, zf - 0.020), t, r=0.0015)
    for x in ms:
        FST.nut(bm, V((x, 1.992, ZB + t - 0.0002)), EZ, 0.008, 0.0065, conv=_bl)
    for s in (1, -1):
        for a in (0.535, 0.570):
            FST.nut(bm, V((s * a, BY1 - t + 0.0002, ZB + 0.028)), -EY, 0.012, 0.010, conv=_bl)
    for d in (-0.020, 0.020):
        FST.nut(bm, V((d, BY1 - t + 0.0002, ZB + 0.028)), -EY, 0.010, 0.008, conv=_bl)
    out.append(X.obj(coll, M, "inj_beam", "561-95-83141", GI, bm, "ext_black"))
    for s, pn in ((1, "561-95-83151"), (-1, "561-95-83161")):           # полоса 45 × 8, гнутая: лапа — подъём наружу — полка к раме
        bm = bmesh.new(); th = 0.008; xa = XPAD - 0.0002
        P = [(0.518, BY1 + th + 0.0002), (0.592, BY1 + th + 0.0002), (xa - th, 2.110), (xa - th, 2.330)]
        Q = X.path2(P, 0.012, 5); S = Q[-1][0]; zc = -2.290
        ends = [sum(math.dist(P[i], P[i + 1]) for i in range(k)) for k in range(4)]
        hs = [circ(0.535 - 0.518, ZB + 0.028 - zc, 0.0068, 12), circ(0.570 - 0.518, ZB + 0.028 - zc, 0.0068, 12)] + [circ(S - (2.330 - y), 0.0, 0.0078, 14) for y in (2.235, 2.305)]
        w0, w1 = ZB + 0.004 - zc, 0.022
        X.bent(bm, rpoly([(0, w0), (S, -0.022), (S, w1), (0, w1)], 0.004, 3), hs, th, Q, lambda a, b, v, s=s: V((s * a, b, zc + v)), r=0.0015)
        out.append(X.obj(coll, M, "inj_bracket", pn, GI, bm, "ext_black"))
        for a in (0.535, 0.570):
            out += X.bolt(coll, M, GI, "01010-81230", "01643-31232", 0.012, 0.030, (s * a, BY1 + th + 0.0003, ZB + 0.028), EY)
        for y in (2.235, 2.305):
            out += X.bolt(coll, M, GI, "01010-81435", "01643-31445", 0.014, 0.035, (s * (xa - th), y, zc), V((-s, 0, 0)))
    bm = bmesh.new()                                                   # стойка 12: лапа на балке, лист вверх к поперечной трубе рамы, косынка
    X.plate(bm, (0, BY1 + 0.0002, 0), EX, EZ, EY, rpoly(rect(-0.040, ZB + 0.010, 0.040, ZB + 0.050), 0.004, 3), 0.006, [circ(d, ZB + 0.028, 0.0056, 12) for d in (-0.020, 0.020)], r=0.001)
    X.plate(bm, (0, 0, ZB + 0.044), EX, EY, EZ, rpoly([(-0.040, BY1 + 0.004), (0.040, BY1 + 0.004), (0.022, 2.400), (-0.022, 2.400)], [0, 0, 0.018, 0.018], 5), 0.006, [circ(0.0, 2.376, 0.0056, 14)], r=0.001)
    out.append(X.obj(coll, M, "inj_stay", "561-95-83180", GI, bm, "ext_black"))
    for d in (-0.020, 0.020):
        out += X.bolt(coll, M, GI, "01010-81025", "01643-31032", 0.010, 0.025, (d, BY1 + 0.0063, ZB + 0.028), EY)
    zt = -2.1955; bm = bmesh.new(); zz = ZB + 0.0502                       # дистанция 52 до приварной бобышки трубы, болт 53 М10×80
    X.rev(bm, (0, 2.376, zz), EZ, [(0.0056, 0.0), (0.0095, 0.0), (0.0095, 0.045), (0.0056, 0.045)], 18); out.append(X.obj(coll, M, "spacer", "6164-91-6290", GI, bm, "ext_zinc"))
    bm = bmesh.new(); X.rev(bm, (0, 2.376, zz + 0.0452), EZ, [(0.0043, 0.0), (0.013, 0.0), (0.013, zt - zz - 0.0452 + 0.004), (0.0043, zt - zz - 0.0452 + 0.004)], 20); out.append(X.obj(coll, M, "frame_pads", "561-46-8A001", "J3100-118001", bm, "ext_black"))
    out += X.bolt(coll, M, GI, "01010-81080", "01643-31032", 0.010, 0.080, (0, 2.376, ZB + 0.0438), R_)
    # --- блоки инжекторов
    pt = 0.0305; top = []
    for xc in INJ:
        bm = bmesh.new(); mz = 0.036
        X.plate(bm, (xc, 1.992, ZB - 0.0002), -EX, EY, R_, rr(9 * pt + 0.006, 0.034, 0.002, n=2), mz, [circ(d, 0.0, 0.0046, 12) for d in (-0.112, 0.112)], r=0.002)
        out.append(X.obj(coll, M, "inj_block", "561-95-83030", GI, bm, "ext_zinc", 7200.0))
        for x in (xc - 0.112, xc + 0.112):
            out += X.bolt(coll, M, GI, "01010-80850", "01643-30823", 0.008, 0.050, (x, 1.992, ZB - 0.0002 - mz - 0.0002), R_, 0.0016)
        bm = bmesh.new(); be = bmesh.new()
        for k in range(9):
            p = V((xc + (k - 4) * pt, 0, ZB - 0.0192))
            X.plate(bm, V((p.x, 1.868, p.z + 0.0135)), -EX, EY, R_, rpoly(rect(-0.0135, 0.0, 0.0135, 0.1068), 0.003, 3), 0.027, r=0.002)                    # корпус
            X.rev(bm, V((p.x, 1.8685, p.z)), -EY, [(0.0, 0.0), (0.0105, 0.0), (0.0105, 0.012), (0.0085, 0.014), (0.0085, 0.030), (0.0060, 0.034), (0.0060, 0.044), (0.0045, 0.047), (0.0, 0.047)], 16)   # регулировочная гайка и колпачок
            for yy in (1.905, 1.940):
                X.rev(bm, V((p.x, yy, p.z - 0.0134)), R_, [(0.0, 0.0), (0.0055, 0.0), (0.0050, 0.0025), (0.0, 0.0025)], 12)                                     # пробки каналов
            X.rev(bm, V((p.x, 2.0088, p.z)), EY, [(0.0, 0.0), (0.0100, 0.0), (0.0100, 0.008), (0.0070, 0.010), (0.0070, 0.014), (0.0, 0.014)], 6)                 # гнездо
            q = V((p.x, 2.0226, p.z)); X.rev(be, q, EY, [(0.0, 0.0), (0.0072, 0.0), (0.0072, 0.010), (0.0060, 0.012), (0.0060, 0.020), (0.0042, 0.022), (0.0042, 0.030), (0.0, 0.030)], 12)
            top.append((xc, k, q + EY * 0.030))
        out.append(X.obj(coll, M, "injector", "561-95-83070", GI, bm, "ext_zinc", 7200.0)); out.append(X.obj(coll, M, "inj_elbow", "561-95-63250", GI, be, "ext_zinc", 7200.0))
    # --- рукава к точкам смазки: по 6 в оплётку 35, наружные 3 — отдельным пучком вдоль рога рамы
    for xc in INJ:
        s = 1 if xc > 0 else -1; bm = bmesh.new(); cb, co = V((xc - s * 0.045, 2.150, -2.318)), V((xc + s * 0.185, 2.165, -2.312)); m = [t_ for t_ in top if t_[0] == xc]
        m.sort(key=lambda t_: s * t_[2].x)                                # от середины машины наружу
        for i, (_, k, q) in enumerate(m):
            c = cb if i < 6 else co; j = i if i < 6 else i - 6; a = 2 * math.pi * j / (6 if i < 6 else 3); r0 = 0.0092 if i < 6 else 0.0056
            e = c + EX * (r0 * math.cos(a)) + EZ * (r0 * math.sin(a))
            X.tube(bm, [q - EY * 0.004, q + EY * 0.030, e - EY * 0.045, e, e + EY * 0.030], 0.0045, 0.05, 10)
        out.append(X.obj(coll, M, "grease_hose", "561-95-83570", GI, bm, "ext_rubber", 1400.0))
        bm = bmesh.new(); X.tube(bm, [cb + EY * 0.012, V((cb.x, 2.420, -2.262)), V((cb.x, 2.612, -2.110)), V((cb.x, 2.612, -1.780))], 0.0165, 0.10, 18)
        X.tube(bm, [co + EY * 0.012, V((s * 0.600, 2.330, -2.200)), V((s * 0.640, 2.600, -2.120)), V((s * 0.640, 2.612, -1.780))], 0.0125, 0.08, 16)
        out.append(X.obj(coll, M, "hose_sleeve", "НЕТ ДАННЫХ", GI, bm, "ext_rubber", 1000.0))
    # --- перемычка 16 между блоками и подвод
    bm = bmesh.new(); bh = bmesh.new(); xi = (INJ[0] - 4.5 * pt - 0.003, INJ[1] + 4.5 * pt + 0.003); zc = ZB - 0.0182
    for x, s in ((xi[0], -1), (xi[1], 1)):
        X.rev(bm, V((x, 1.992, zc)), V((s, 0, 0)), [(0.0, 0.0), (0.009, 0.0), (0.009, 0.010), (0.012, 0.010), (0.012, 0.024), (0.0, 0.024)], 6)
        X.rev(bm, V((x + s * 0.0235, 2.001, zc)), -EY, [(0.0, 0.0), (0.011, 0.0), (0.011, 0.022), (0.0085, 0.024), (0.0085, 0.034), (0.0125, 0.036), (0.0125, 0.052), (0.009, 0.054), (0.009, 0.078), (0.0, 0.078)], 12)
    xa, xb = xi[0] - 0.0235, xi[1] + 0.0235
    rq = (xa - xb) / 2; X.tube(bh, [V((xa, 1.930, zc))] + [V(((xa + xb) / 2 + rq * math.cos(q), 1.885 - 0.95 * rq * math.sin(q), zc)) for q in [math.pi * k / 12 for k in range(13)]] + [V((xb, 1.930, zc))], 0.0085, 0.02, 16)
    x = INJ[1] - 4.5 * pt - 0.003
    X.rev(bm, V((x, 1.992, zc)), V((-1, 0, 0)), [(0.0, 0.0), (0.009, 0.0), (0.009, 0.010), (0.012, 0.010), (0.012, 0.024), (0.0, 0.024)], 6)
    X.rev(bm, V((x - 0.0235, 1.983, zc)), EY, [(0.0, 0.0), (0.011, 0.0), (0.011, 0.022), (0.0085, 0.024), (0.0085, 0.034), (0.0125, 0.036), (0.0125, 0.052), (0.009, 0.054), (0.009, 0.078), (0.0, 0.078)], 12)
    X.tube(bh, [V((x - 0.0235, 2.055, zc)), V((x - 0.0235, 2.130, zc)), V((-0.500, 2.200, -2.300)), V((-0.560, 2.440, -2.250)), V((-0.560, 2.612, -2.100)), V((-0.560, 2.612, -1.780))], 0.0075, 0.06, 14)
    X.rev(bm, V((INJ[0] + 4.5 * pt + 0.003, 1.992, zc)), EX, [(0.0, 0.0), (0.009, 0.0), (0.009, 0.008), (0.0, 0.008)], 6)                                     # пробка 9
    out.append(X.obj(coll, M, "inj_fittings", "561-95-83850", GI, bm, "ext_zinc", 7600.0)); out.append(X.obj(coll, M, "inj_link", "02765-00304", GI, bh, "ext_rubber", 1500.0))
    return out


def susp_labels(coll, M):
    """Таблички на корпусах цилиндров задней подвески: белая (давление азота) и жёлтая (осторожно, высокое давление) — IMG_1620, IMG_1593."""
    import hd785_susp_rear as SR
    from mathutils.geometry import tessellate_polygon  # noqa: F401
    out = []; R = SR_R; T0 = V((SR.XC, SR.EYE_TOP[0], SR.EYE_TOP[1])); B0 = V((SR.XB, SR.EYE_BOT[0], SR.EYE_BOT[1])); ax = (B0 - T0).normalized()
    for s in (1, -1):
        base = lambda y, th, r, s=s: V((s * (T0.x + ax.x * (T0.y - y) / -ax.y), y, T0.z + ax.z * (T0.y - y) / -ax.y)) + V((-s * math.sin(th) * r, 0, -math.cos(th) * r))
        rng = ((-3, 44, 45, 78) if s > 0 else (12, 57, 58, 78)); y0, y1, yy0 = 1.755, 1.885, 1.715

        def patch(bm, a0, a1, ya, yb, r, th=0.0006, n=16):
            g = []
            for rr_ in (r, r + th):
                g.append([[bm.verts.new(_bl(base(ya + (yb - ya) * j, math.radians(a0 + (a1 - a0) * i / n), rr_))) for i in range(n + 1)] for j in (0, 1)])
            fs = []
            for i in range(n):
                fs += [(g[0][0][i], g[0][0][i + 1], g[0][1][i + 1], g[0][1][i]), (g[1][0][i + 1], g[1][0][i], g[1][1][i], g[1][1][i + 1]),
                       (g[0][0][i + 1], g[0][0][i], g[1][0][i], g[1][0][i + 1]), (g[0][1][i], g[0][1][i + 1], g[1][1][i + 1], g[1][1][i])]
            fs += [(g[0][0][0], g[0][1][0], g[1][1][0], g[1][0][0]), (g[0][1][n], g[0][0][n], g[1][0][n], g[1][1][n])]
            for f in fs:
                bm.faces.new(f)
        bm = bmesh.new(); patch(bm, rng[0], rng[1], y0, y1, R); out.append(X.obj(coll, M, "label", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_label", 1200.0))
        bm = bmesh.new(); patch(bm, rng[2], rng[3], yy0, y1, R); out.append(X.obj(coll, M, "label_yellow", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_label_y", 1200.0))
        bm = bmesh.new()
        for k in range(7):                                             # строки текста (условно) и треугольник
            patch(bm, rng[0] + 4, rng[1] - (4 if k % 3 else 16), y0 + 0.014 + 0.016 * k, y0 + 0.0175 + 0.016 * k, R + 0.0006, 0.0002, 10)
        w = rng[3] - rng[2]
        for k in range(8):
            patch(bm, rng[2] + w * (0.18 + 0.32 * k / 8), rng[3] - w * (0.18 + 0.32 * k / 8), y1 - 0.052 + 0.005 * k, y1 - 0.0475 + 0.005 * k, R + 0.0006, 0.0002, 6)
        for k in range(5):
            patch(bm, rng[2] + w * 0.15, rng[3] - w * 0.15, yy0 + 0.014 + 0.013 * k, yy0 + 0.018 + 0.013 * k, R + 0.0006, 0.0002, 6)
        out.append(X.obj(coll, M, "label_text", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_black", 1200.0))
    return out


SR_R = 0.147


def build_rear_panel(coll, M):
    X.COL.setdefault("ext_red_lens", ((0.36, 0.006, 0.009), 0.08, 0.0)); X.COL.setdefault("ext_label_y", ((0.80, 0.45, 0.02), 0.45, 0.0)); X.mats(M); n0 = len(coll.objects)
    bracket(coll, M); a, r = ("ext_amber_lens", "566-06-14350", 0), ("ext_red_lens", "566-06-14340", 0)
    lamp_set(coll, M, LX[:2], "56B-06-15630", (a, r[:2] + (-1,)), LBOLT[:3]); lamp_set(coll, M, LX[2:3], "566-06-6D330", (("ext_red_lens", "566-06-14360", 0),), LBOLT[3:5])
    lamp_set(coll, M, LX[3:], "56B-06-15620", (r[:2] + (1,), a), LBOLT[5:])
    for x in REV_X:
        reverse_lamp(coll, M, x)
    alarm_camera(coll, M); harness(coll, M); injectors(coll, M); susp_labels(coll, M)
    return list(coll.objects)[n0:]
