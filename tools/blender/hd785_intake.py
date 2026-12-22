"""Впускные коллекторы двигателя SAA12V140E-3 (HD785-7) — рис. A1310-002001 «Air Intake Manifold (Intake Manifold)».

Состав по каталогу: коллектор левый 6219-11-4310 (1) и правый 6219-11-4210 (2), прокладки окон 6210-11-4811 ×12 (3),
болты 01011-81085 ×24 (4), 01011-81000 ×16 (5), 01011-81020 ×8 (6) с шайбами 01643-31032 ×48 (7), пластина 6216-11-8210 (8)
с прокладкой 6216-11-8220 (9) на 4 болтах 01010-81025 (10), пробки 6215-81-9510 ×2 (11) с кольцами 6215-81-9710 (12),
пробки 6215-81-9520 ×4 (13) с кольцами 6215-81-9720 (14), патрубки-соединители 6219-11-6410 ×2 (15), подогреватели воздуха
600-815-4280 ×2 (16), прокладки 6211-11-4821 ×4 (17), болты 6162-13-6530 ×4 (18) с шайбами 01643-31032 ×4 (19),
пробки 07042-70108 ×4 (20).

Построено по рисунку: коллекторы стоят с наружных сторон рядов (болты заходят снаружи), каждый — литой короб вдоль ряда с шестью прямоугольными фланцами
к впускным окнам головок; болты окон проходят сквозь короб снаружи (длины 85/100/120 мм — три высоты бобышек);
сверху посередине — площадка, на ней прокладка, подогреватель, прокладка и патрубок с круглым выходом вперёд.
Геометрия строится в местных осях ряда (как головка: x вдоль двигателя, y вдоль оси цилиндра, z наружу от развала).
Все размеры — ОЦЕНКА по рисунку (чертежей нет); привязка к окнам головок — по hd785_head.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_head as HH  # noqa: E402
import hd785_exhaust_pipe as EP  # noqa: E402

FIG = "A1310-002001"
FIG2 = "A1310-002002"                    # соединения и датчики — детали, стоящие на самих коллекторах
RHO_ST, RHO_AL, RHO_RB = 7850.0, 2700.0, 1500.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ZF = HH.Z_INF                           # привалочная плоскость фланца головки (местная z)
T_G = 0.0015                            # прокладка окна
D_FL = 0.018                            # фланец с горловиной (от прокладки до короба)
D_LO, D_UP, D_HI = 0.069, 0.084, 0.104  # торцы бобышек под болты 85 / 100 / 120 мм
W = 0.040                               # добавка глубины короба (пропорции рис. A1310: короб по глубине ≈ диаметру трубы патрубка)
HS = 0.105                              # полудлина площадки подогревателя (два окна, поз. 16–17)
DL = 0.015                              # вынос короба наружу относительно колена (козырёк патрубка, рис. A1310)
DC, YC = 0.012, 0.117                   # центр гиба колена (глубина, высота)
YL0, YT = 0.113, 0.228                  # низ и верх короба
# 22.12.2026: короб смещён относительно ног. Рис. A1310-002001 (3,204 мм/пкс) и A1310-002002 (2,585 мм/пкс по шагу ног 190 мм): длина короба 1057…1071 мм,
# вынос за центр крайней ноги ≈ 22 мм с одной стороны и ≈ 95 мм с другой (±15). Было по 75,3 с обеих сторон (1101 мм): передний торец левого стоял на
# x −479 и подпирал переднее отверстие кронштейна 6219-71-5480, которое на рис. A4050-002002 висит перед торцом (для него и нужен кронштейн поз. 4)
OVER_S, OVER_L = 0.022, 0.095
PORT_DX = (HH.IN_X0 + HH.IN_X1) / 2     # центр окна относительно центра головки
Y_SEAT = YT + 0.060                          # площадка подогревателя
T_HEAT = 0.016
Y_CON0 = Y_SEAT + 0.002 + T_HEAT + 0.002
Y_CON1 = Y_CON0 + 0.150
D_S0, D_S1 = DL + 0.0185, DL + 0.0805 + W               # площадка по глубине
OUT_E = (-0.560, 0.772, 0.527)          # торец выхода в осях двигателя: назад, вверх, вбок (hd785_chargeair.E_INT)
TUBE_R, TUBE_Y, TUBE_D = 0.0475, Y_CON0 + 0.070, DL + 0.050 + W / 2
# 22.12.2026: выход Ø103 (было Ø88) — на него надевается колено / рукав C0120-009003 (566-02-6E151 / 6E141, наружный Ø113 по
# komatsu.com, внутренний 103); ось выше на 12 мм (было +0,058): рукав Ø113 иначе ложился на верх коллектора (зазор 0 у правого)


def _D(d):
    """Местная z точки на расстоянии d от привалочной плоскости наружу от ряда."""
    return ZF + d


def _zy(pts):
    return HF._ccw([(_D(d), y) for d, y in pts])


def _rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _circ(cx, cy, r, n=14):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy - r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _slab(bm, d0, d1, poly, holes=()):
    """Пластина в плоскости (x, y) между глубинами d0 и d1."""
    HF._prism_uv(bm, (0, 0, _D(d0)), X, Y, Z, HF._ccw(poly), d1 - d0, [HF._ccw(h)[::-1] for h in holes])


def _yslab(bm, y0, y1, poly, holes=()):
    """Пластина в плоскости (x, d) между высотами y0 и y1; poly — [(x, d)]."""
    HF._prism_uv(bm, (0, y0, 0), Z, X, Y, HF._ccw([(_D(d), x) for x, d in poly]), y1 - y0, [HF._ccw([(_D(d), x) for x, d in h])[::-1] for h in holes])


def _bx(bm, x0, x1, y0, y1, z0, z1):
    HF._box(bm, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1))


def _cut(o, fn, rot=None):
    bm = bmesh.new(); fn(bm)
    if rot is not None: bm.transform(rot)
    HB._boolean(o, bm)


def _add(o, fn, rot=None):
    bm = bmesh.new(); fn(bm)
    if rot is not None: bm.transform(rot)
    HB._boolean(o, bm, "UNION")


TILT = HB.ALPHA                         # короб стоит вертикально: довёрнут относительно ряда на угол развала (рис. A1310-002002)
_PIV = Vector((0.0, YC, ZF + DC))        # ось доворота — центр гиба колена
_R = Matrix.Translation(_PIV) @ Matrix.Rotation(-TILT, 4, "X") @ Matrix.Translation(-_PIV)       # в местных осях ряда
_B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                           # местные оси -> оси Blender (как HF._bl)
_RB = _B @ _R @ _B.inverted()


def _rp(p):
    return _R @ Vector(p)


def _ra(a):
    return _R.to_3x3() @ Vector(a)


def _rot2(pts):
    c, sn = math.cos(TILT), math.sin(TILT)
    return [(DC + (d - DC) * c - (y - YC) * sn, YC + (d - DC) * sn + (y - YC) * c) for d, y in pts]


def _bank(coll, M, sgn):
    s = 1 if sgn > 0 else -1
    Mx = HH.head_matrix(sgn, 0)
    out = []

    def P(tag, pn, bm, mat="steel", rho=RHO_ST, smooth=True):
        o = HB._part(coll, M, tag, pn, bm, mat, rho, smooth); out.append(o); return o

    xs = [PORT_DX + s * i * HB.PITCH for i in range(6)]                 # центры окон
    xa, xb = min(xs) - OVER_S, max(xs) + OVER_L                        # короткий вынос: спереди у левого, сзади у правого (отливки повёрнуты на 180°)
    xm = (xs[2] + xs[3]) / 2                                            # площадка подогревателя — между 3-м и 4-м окном
    e = -s                                                              # местное направление «вперёд по двигателю»
    x_rear = xb if s > 0 else xa
    x_front = xa if s > 0 else xb
    bolts = []                                                          # (x, y, торец бобышки, длина)
    for i, xc in enumerate(xs):
        hx = xc - PORT_DX
        for bx, by in HH.IN_BOLTS:
            if by < 0.06: face, L = D_LO, 0.085
            elif i in (0, 5): face, L = D_HI, 0.120
            else: face, L = D_UP, 0.100
            bolts.append((hx + bx, by, face, L))
    # ---------- отливка коллектора (форма по рис. A1310: колена к окнам, короб над ними, стойки болтов, перемычки, площадка)
    def arc(r, a0, a1, n=10):
        return [(DC + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), YC + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    log = [(DL + d, y) for d, y in [(0.015, YL0 + 0.003), (0.018, YL0), (0.080 + W, YL0), (0.083 + W, YL0 + 0.003), (0.083 + W, YT - 0.004), (0.079 + W, YT), (0.019, YT), (0.015, YT - 0.004)]]
    bm = bmesh.new(); HF._prism_zy(bm, _zy(log), xa, xb); bm.transform(_RB)
    man = HF._obj(coll, M, "intake_manifold", bm, "steel_light", RHO_AL, False)
    fl = HH.IN_FL
    _add(man, lambda b: [_bx(b, xc - PORT_DX + fl[0], xc - PORT_DX + fl[1], fl[2], fl[3], _D(D_FL), _D(T_G)) for xc in xs])      # фланцы окон
    TD = math.degrees(TILT)
    elb = [(0.010, YC - 0.084)] + arc(0.084, -90, TD) + _rot2([(DC + 0.084, YC + 0.003), (DC + 0.020, YC + 0.003)]) + arc(0.020, TD, -90) + [(0.010, YC - 0.020)]
    _add(man, lambda b: [HF._prism_zy(b, _zy(elb), xc - 0.034, xc + 0.034) for xc in xs])                                         # колена
    web = [(0.010, 0.024), (0.058, 0.024), (D_LO - 0.003, 0.034), (D_LO - 0.003, 0.060), (0.081, 0.092), (0.081, 0.150), (0.035, 0.127), (0.010, 0.107)]
    _add(man, lambda b: [HF._prism_zy(b, _zy(web), bx - 0.007, bx + 0.007) for bx, by, face, L in bolts if by < 0.06])           # рёбра-стойки под болты
    def posts(b):                                                       # стойки на стенках короба и перемычка над парой болтов окна
        for bx, by, face, L in bolts:
            if by < 0.06 or not xa + 0.009 < bx < xb - 0.009: continue                # болт перед торцом короба — только на ноге, стойки там нет
            _bx(b, bx - 0.008, bx + 0.008, YL0 + 0.001, YT + 0.008, _D(DL + 0.082 + W), _D(DL + 0.087 + W))
            _bx(b, bx - 0.008, bx + 0.008, YL0 + 0.001, YT + 0.008, _D(DL + 0.011), _D(DL + 0.016))
        for xc in xs:
            hx = xc - PORT_DX
            _bx(b, max(hx + 0.006 - 0.0075, xa + 0.002), min(hx + 0.084 + 0.0075, xb - 0.002), YT - 0.002, YT + 0.0075, _D(DL + 0.0115), _D(DL + 0.0865 + W))
    _add(man, posts, _RB)
    cav = [(DL + 0.021, YL0 + 0.010), (DL + 0.077 + W, YL0 + 0.010), (DL + 0.077 + W, YT - 0.006), (DL + 0.021, YT - 0.006)]
    _cut(man, lambda b: HF._prism_zy(b, _zy(cav), xa + 0.012, xb - 0.012), _RB)
    duct = [(T_G - 0.001, YC - 0.079)] + arc(0.079, -90, TD) + _rot2([(DC + 0.079, YC + 0.008), (DC + 0.025, YC + 0.008)]) + arc(0.025, TD, -90) + [(T_G - 0.001, YC - 0.025)]
    _cut(man, lambda b: [HF._prism_zy(b, _zy(duct), xc - 0.030, xc + 0.030) for xc in xs])                                        # каналы окон
    _add(man, lambda b: [HB._solid_cyl(b, (bx, by, _D(0.010)), Z, 0.011, face - 0.010, 20) for bx, by, face, L in bolts])           # бобышки болтов
    _add(man, lambda b: _bx(b, xm - HS, xm + HS, YT - 0.003, Y_SEAT, _D(D_S1), _D(D_S0)), _RB)                             # площадка подогревателя
    _cut(man, lambda b: [_bx(b, xm + k * 0.004, xm + k * (HS - 0.016), YT - 0.010, Y_SEAT + 0.002, _D(DL + 0.070 + W), _D(DL + 0.030)) for k in (-1, 1)], _RB)
    for bx, by, face, L in bolts:
        HF._drill(man, [(Vector((bx, by, _D(face))), -Z, 0.0056, face + 0.004)])
    cb = [(xm - e * (HS - 0.008), DL + 0.026), (xm - e * (HS - 0.008), DL + 0.074 + W)]             # болты 6162-13-6530 (поз. 18)
    HF._drill(man, [(_rp((x, Y_SEAT, _D(d))), _ra(-Y), 0.0052, 0.011) for x, d in cb])
    # пробки: передний торец и наружная стенка у заднего конца (поз. 13), низ короба (поз. 11); у правого сзади — окно под пластину (поз. 8)
    p13 = [(Vector((x_front, 0.170, _D(DL + 0.050 + W / 2))), X if x_front == xa else -X), (Vector((x_rear + e * 0.075, 0.151, _D(DL + 0.083 + W))), -Z)]
    for p, a in p13:
        HF._drill(man, [(_rp(p), _ra(a), 0.0108, 0.009)])
    p11 = (Vector((xs[1] + s * HB.PITCH / 2, YL0, _D(DL + 0.050 + W / 2))), Y)
    HF._drill(man, [(_rp(p11[0]), _ra(p11[1]), 0.0086, 0.008)])
    ax_r = -X if x_rear == xb else X                                     # ось внутрь от заднего торца
    pb = [(dy, DL + dd) for dy in (0.127, 0.177) for dd in (0.038, 0.100)]    # болты площадки заднего торца (прокладка 6216-11-8220 — одна на оба)
    _cut(man, lambda b: _bx(b, x_rear, x_rear + ax_r.x * 0.013, 0.137, 0.167, _D(DL + 0.088), _D(DL + 0.050)), _RB)
    HF._drill(man, [(_rp((x_rear, dy, _D(dd))), _ra(ax_r), 0.0052, 0.010) for dy, dd in pb])
    xbr = xs[1]                                                         # кронштейн 6219-11-8610 (рис. 002002, поз. 6/9) — на перемычке второго окна, сбоку от трубы
    br_x = (-0.041, -0.015, 0.015, 0.041) if sgn > 0 else (-0.041, 0.015, 0.041)
    YB, d_br = YT + 0.0155, DL + 0.058 + W
    _add(man, lambda b: [HB._solid_cyl(b, (xbr + k, YT - 0.001, _D(d_br)), Y, 0.011, YB - YT + 0.001, 20) for k in br_x], _RB)
    HF._drill(man, [(_rp((xbr + k, YB, _D(d_br))), _ra(-Y), 0.0052, 0.019) for k in br_x])
    p35 = Vector((x_rear, 0.150, _D(DL + 0.137)))                       # датчик температуры (рис. 002002, поз. 35) — в задней стенке левого, сбоку от блока
    if sgn < 0:
        HF._drill(man, [(_rp(p35), _ra(ax_r), 0.0072, 0.014)])
    HB._weld(man)
    man["mass"] = float(HB._vol(man) * RHO_AL)
    # sgn > 0 — ряд +z (L.H.): 6219-11-4310 (поз. 1, Manifold L.H.); sgn < 0 — R.H.: 6219-11-4210 (поз. 2). До 20.12.2026 номера были перепутаны
    HW._mark(man, "intake_manifold", "6219-11-4310" if sgn > 0 else "6219-11-4210", man["mass"]); out.append(man)
    # ---------- прокладки окон, болты, шайбы
    for xc in xs:
        hx = xc - PORT_DX
        bm = bmesh.new()
        _slab(bm, 0.00005, T_G - 0.00005, _rect(hx + fl[0], hx + fl[1], fl[2], fl[3]),
              [_rect(xc - 0.030, xc + 0.030, HH.IN_Y0, HH.IN_Y1)[::-1]] + [_circ(hx + bx, by, 0.0056) for bx, by in HH.IN_BOLTS])
        P("intake_gasket", "6210-11-4811", bm, "black", RHO_RB, False)
    for bx, by, face, L in bolts:
        bm = bmesh.new(); HF._tube(bm, (bx, by, _D(face)), Z, 0.0054, 0.010, 0.002, 16)
        P("intake_washer", "01643-31032", bm, "zinc")
        bm = bmesh.new(); HF._bolt(bm, (bx, by, _D(face + 0.002)), Z, 0.010, L)
        P("intake_bolt", {0.085: "01011-81085", 0.100: "01011-81000", 0.120: "01011-81020"}[L], bm)
    n_log = len(out)                                                    # дальше — детали на коробе (стоят в его осях)
    # ---------- пробки
    for p, a in p13:
        bm = bmesh.new(); HF._bolt(bm, p - a * 0.0024, -a, 0.020, 0.0089); P("intake_plug", "6215-81-9520", bm)
        bm = bmesh.new(); HF._oring(bm, p - a * 0.0012, -a, 0.0206, 0.0011); P("intake_plug_oring", "6215-81-9720", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HF._bolt(bm, p11[0] - p11[1] * 0.0022, -p11[1], 0.016, 0.0095); P("intake_plug_s", "6215-81-9510", bm)
    bm = bmesh.new(); HF._oring(bm, p11[0] - p11[1] * 0.0011, -p11[1], 0.0164, 0.0011); P("intake_plug_s_oring", "6215-81-9710", bm, "rubber", RHO_RB)
    # ---------- пластина заднего торца правого коллектора (поз. 8–10)
    ex = -ax_r                                                           # наружу от торца
    yz = [(0.119, DL + 0.030), (0.185, DL + 0.030), (0.185, DL + 0.108), (0.119, DL + 0.108)]
    hs = [[(_D(dd) + 0.0056 * math.cos(2 * math.pi * k / 12), dy + 0.0056 * math.sin(2 * math.pi * k / 12)) for k in range(12)] for dy, dd in pb]
    def plate(x0, x1, holes):
        bm = bmesh.new(); HF._prism_zy(bm, HF._ccw([(_D(d), y) for y, d in yz]), min(x0, x1), max(x0, x1), [HF._ccw(h)[::-1] for h in holes]); return bm
    if sgn > 0:
        P("intake_plate_gasket", "6216-11-8220", plate(x_rear, x_rear + ex.x * 0.0015, hs), "black", RHO_RB, False)
        P("intake_plate", "6216-11-8210", plate(x_rear + ex.x * 0.0015, x_rear + ex.x * 0.0075, hs), "steel", RHO_ST, False)
        for dy, dd in pb:
            bm = bmesh.new(); HF._bolt(bm, (x_rear + ex.x * 0.0075, dy, _D(dd)), ex, 0.010, 0.025); P("intake_plate_bolt", "01010-81025", bm)
    # ---------- подогреватель, прокладки, патрубок
    frame = _rect(xm - HS, xm + HS, D_S0, D_S1)
    win = [_rect(xm - (HS - 0.016), xm - 0.004, DL + 0.030, DL + 0.070 + W)[::-1], _rect(xm + 0.004, xm + HS - 0.016, DL + 0.030, DL + 0.070 + W)[::-1]]
    bh = [[(x + 0.0056 * math.cos(2 * math.pi * k / 12), d - 0.0056 * math.sin(2 * math.pi * k / 12)) for k in range(12)] for x, d in cb]
    def fr(y0, y1, extra=()):
        bm = bmesh.new(); _yslab(bm, y0, y1, frame, win + bh + list(extra)); return bm
    P("heater_gasket", "6211-11-4821", fr(Y_SEAT, Y_SEAT + 0.002), "black", RHO_RB, False)
    ht = HF._obj(coll, M, "air_heater", fr(Y_SEAT + 0.002, Y_SEAT + 0.002 + T_HEAT), "steel", RHO_ST, False)
    _add(ht, lambda b: [_bx(b, xm + k - 0.0012, xm + k + 0.0012, Y_SEAT + 0.005, Y_SEAT + T_HEAT - 0.001,
                                _D(DL + 0.0705 + W), _D(DL + 0.0295)) for k in (-0.076, -0.058, -0.040, -0.022, 0.022, 0.040, 0.058, 0.076)])                            # ленточные нагревательные элементы в окне
    ht["mass"] = float(HB._vol(ht) * RHO_ST); HW._mark(ht, "air_heater", "600-815-4280", ht["mass"]); out.append(ht)
    P("heater_gasket", "6211-11-4821", fr(Y_CON0 - 0.002, Y_CON0), "black", RHO_RB, False)
    bm = bmesh.new(); _yslab(bm, Y_CON0, Y_CON0 + 0.012, frame)                                        # фланец патрубка
    con = HF._obj(coll, M, "intake_connector", bm, "steel_light", RHO_AL, False)
    x0b, x1b = xm - (HS - 0.008), xm + HS - 0.008
    _add(con, lambda b: _bx(b, x0b, x1b, Y_CON0 + 0.010, Y_CON1, _D(DL + 0.078 + W), _D(DL + 0.022)))             # короб над подогревателем
    ym = (Y_CON0 + Y_CON1) / 2 + 0.030                                   # поясок и рёбра короба патрубка (рис. A1310, поз. 15)
    _add(con, lambda b: _bx(b, x0b - 0.004, x1b + 0.004, ym - 0.005, ym + 0.005, _D(DL + 0.082 + W), _D(DL + 0.018)))
    _add(con, lambda b: [_bx(b, xr - 0.004, xr + 0.004, Y_CON0 + 0.011, Y_CON1 - 0.001, _D(DL + 0.0815 + W), _D(DL + 0.0185)) for xr in (xm - 0.045, xm + 0.045)])
    # выход вперёд (22.12.2026): труба Ø103 продолжена к передку головок S-гибом наружу-вверх — торец OUT_E по CWH13058 (рукав / колено C0120)
    # и фото двигателя (side_filters, side_pump); было: прямой отрезок 0,2 м, торец x −0,23 / −0,38 м вместо −0,56
    xt0 = xm + e * 0.020
    W2 = Mx @ _RB; Wi = W2.inverted()
    def loc(p):                                                          # точка двигателя (назад, вверх, влево) -> местные (x, y, z)
        q = Wi @ Vector((p[0], -p[2], p[1])); return Vector((q.x, q.z, -q.y))
    def locv(p):
        q = Wi.to_3x3() @ Vector((p[0], -p[2], p[1])); return Vector((q.x, q.z, -q.y))
    pe, ae = loc((OUT_E[0], OUT_E[1], s * OUT_E[2])), locv((-1.0, 0.0, 0.0)).normalized()
    p1 = Vector((xm + e * (HS + 0.140), TUBE_Y, _D(TUBE_D)))
    path = EP.fillet([Vector((xt0, TUBE_Y, _D(TUBE_D))), p1, pe - ae * 0.100, pe], 0.22, 16, 0.012)
    path_in = EP.fillet([Vector((xm + e * 0.030, TUBE_Y, _D(TUBE_D))), p1, pe - ae * 0.100, pe + ae * 0.002], 0.22, 16, 0.012)
    _add(con, lambda b: EP.sweep_solid(b, path, EP.circle(TUBE_R + 0.004, 40)))
    _add(con, lambda b: HF._tube(b, pe - ae * 0.022, ae, TUBE_R + 0.0035, TUBE_R + 0.0075, 0.006, 40))  # буртик под шланг
    import hd785_chargeair as CA
    pc21, pn21, pd21 = CA.pad21()[s]                                      # прилив под кронштейн 21 (болты 22)
    c21, n21, d21, a21 = loc(pc21), locv(pn21).normalized(), locv(pd21).normalized(), locv((1.0, 0.0, 0.0)).normalized()
    _add(con, lambda b: HF._prism_uv(b, c21 - n21 * 0.030, a21, d21, n21, [(-0.033, -0.014), (0.033, -0.014), (0.033, 0.014), (-0.033, 0.014)], 0.030))
    HB._weld(con)
    for xl in (HS + 0.060, HS + 0.125):                                           # приливы-ушки на трубе (рис. A1310, поз. 15)
        for k in (-1, 1):
            _add(con, lambda b: _bx(b, xm + e * xl - 0.005, xm + e * xl + 0.005, TUBE_Y - 0.0085, TUBE_Y + 0.0085,
                                    _D(TUBE_D + k * (TUBE_R + 0.0012)), _D(TUBE_D + k * (TUBE_R + 0.016))))
    _add(con, lambda b: [HB._solid_cyl(b, (x, Y_CON0 + 0.010, _D(d)), Y, 0.010, Y_CON1 - Y_CON0 - 0.010, 16) for x, d in cb])       # бобышки длинных болтов
    _cut(con, lambda b: _bx(b, xm - (HS - 0.016), xm + HS - 0.016, Y_CON0 - 0.002, Y_CON1 - 0.007, _D(DL + 0.070 + W), _D(DL + 0.030)))
    _cut(con, lambda b: EP.sweep_solid(b, path_in, EP.circle(TUBE_R, 40)))
    HF._drill(con, [(c21 + a21 * k, -n21, 0.0051, 0.026) for k in (-0.021, 0.021)])
    for x, d in cb:
        HF._drill(con, [(Vector((x, Y_CON1, _D(d))), -Y, 0.0056, Y_CON1 - Y_CON0 + 0.004)])
    p20 = [(Vector((xm - e * (HS - 0.008), Y_CON0 + 0.050, _D(DL + 0.050 + W / 2))), X * e), (Vector((xm + e * 0.005, Y_CON1, _D(DL + 0.050 + W / 2))), -Y)]
    for p, a in p20:
        HF._drill(con, [(p, a, 0.0050, 0.006)])
    HB._weld(con)
    con["mass"] = float(HB._vol(con) * RHO_AL); HW._mark(con, "intake_connector", "6219-11-6410", con["mass"]); out.append(con)
    for p, a in p20:
        bm = bmesh.new(); HF._bolt(bm, p, -a, 0.009, 0.0055); P("connector_plug", "07042-70108", bm)
    for x, d in cb:
        bm = bmesh.new(); HF._tube(bm, (x, Y_CON1, _D(d)), Y, 0.0054, 0.010, 0.002, 16); P("connector_washer", "01643-31032", bm, "zinc")
        bm = bmesh.new(); HF._bolt(bm, (x, Y_CON1 + 0.002, _D(d)), Y, 0.010, Y_CON1 + 0.002 - (Y_SEAT - 0.010)); P("connector_bolt", "6162-13-6530", bm)
    # ---------- рис. A1310-002002: кронштейн 6219-11-8610, у левого — блок датчиков 6219-81-8880 с датчиками давления и температуры
    HW._fig(FIG2)
    a0, a1 = DL + 0.040 + W, DL + 0.0825 + W                          # полка у наружной кромки короба — со стороны головки мешает крышка (ОЦЕНКА)
    bm = bmesh.new(); HF._prism_zy(bm, _zy([(a0, YB), (a1, YB), (a1, YB + 0.080), (a1 - 0.008, YB + 0.080), (a1 - 0.008, YB + 0.010), (a0, YB + 0.010)]), xbr - 0.054, xbr + 0.054)
    br = HF._obj(coll, M, "intake_bracket", bm, "steel", RHO_ST, False)
    xg = xbr if sgn > 0 else xbr - 0.013
    _add(br, lambda b: HF._prism_zy(b, _zy([(a1 - 0.007, YB + 0.009), (a0 + 0.002, YB + 0.009), (a1 - 0.007, YB + 0.070)]), xg - 0.003, xg + 0.003))       # косынка
    HF._drill(br, [(Vector((xbr + k, YB + 0.010, _D(d_br))), -Y, 0.0056, 0.010) for k in br_x])
    HF._drill(br, [(Vector((xbr + k, YB + 0.055, _D(a1))), -Z, 0.0056, 0.008) for k in (-0.034, 0.034)])
    HB._weld(br); br["mass"] = float(HB._vol(br) * RHO_ST); HW._mark(br, "intake_bracket", "6219-11-8610", br["mass"]); out.append(br)
    for k in br_x:
        bm = bmesh.new(); HF._tube(bm, (xbr + k, YB + 0.010, _D(d_br)), Y, 0.0054, 0.010, 0.002, 16); P("intake_bracket_washer", "01643-31032", bm, "zinc")
        bm = bmesh.new(); HF._bolt(bm, (xbr + k, YB + 0.012, _D(d_br)), Y, 0.010, 0.030); P("intake_bracket_bolt", "01010-81030", bm)
    if sgn < 0:
        xf = lambda t: x_rear + ex.x * t                                 # расстояние от заднего торца наружу
        P("sensor_block_gasket", "6216-11-8220", plate(xf(0), xf(0.0015), hs), "black", RHO_RB, False)
        blk = HF._obj(coll, M, "sensor_block", plate(xf(0.0015), xf(0.0195), [hs[0], hs[3]]), "steel_light", RHO_AL, False)
        y33, d33 = pb[1]
        _add(blk, lambda b: HB._solid_cyl(b, (min(xf(0.018), xf(0.0345)), y33, _D(d33)), X, 0.011, 0.0165, 20))                    # бобышка длинного болта
        HF._drill(blk, [(Vector((xf(0.0345), y33, _D(d33))), ax_r, 0.0056, 0.033)])
        _cut(blk, lambda b: _bx(b, xf(0.001), xf(0.0115), 0.137, 0.167, _D(DL + 0.088), _D(DL + 0.050)))                            # полость к окну коллектора
        ps = Vector((xf(0.0105), 0.185, _D(DL + 0.069)))                                                                            # гнездо датчика давления сверху
        HF._drill(blk, [(ps, -Y, 0.0040, 0.020)]); HF._drill(blk, [(ps, -Y, 0.0058, 0.0025)])
        HF._drill(blk, [(ps + Z * k, -Y, 0.0027, 0.013) for k in (-0.012, 0.012)])
        HB._weld(blk); blk["mass"] = float(HB._vol(blk) * RHO_AL); HW._mark(blk, "sensor_block", "6219-81-8880", blk["mass"]); out.append(blk)
        for i_, (dy, dd) in enumerate(pb):
            if i_ in (0, 3):
                bm = bmesh.new(); HF._tube(bm, (xf(0.0195), dy, _D(dd)), ex, 0.0054, 0.010, 0.002, 16); P("sensor_block_washer", "01643-31032", bm, "zinc")
                bm = bmesh.new(); HF._bolt(bm, (xf(0.0215), dy, _D(dd)), ex, 0.010, 0.030); P("sensor_block_bolt", "01010-81030", bm)
        bm = bmesh.new(); HF._tube(bm, (xf(0.0345), y33, _D(d33)), ex, 0.0054, 0.010, 0.002, 16); P("sensor_block_washer", "01643-31032", bm, "zinc")
        bm = bmesh.new(); HF._bolt(bm, (xf(0.0365), y33, _D(d33)), ex, 0.010, 0.045); P("sensor_block_bolt_l", "01010-81045", bm)
        # датчик давления 6261-81-2700: фланец на двух болтах M6, корпус с разъёмом, шток в гнезде, кольцо 6261-81-2720
        bm = bmesh.new(); _yslab(bm, 0.185, 0.189, _rect(ps.x - 0.008, ps.x + 0.008, DL + 0.069 - 0.019, DL + 0.069 + 0.019),
                                 [_circ(ps.x, DL + 0.069 + k, 0.0033, 12) for k in (-0.012, 0.012)])
        sp = HF._obj(coll, M, "pressure_sensor", bm, "black", 1400.0, False)
        _add(sp, lambda b: HB._solid_cyl(b, ps + Y * 0.0035, Y, 0.0075, 0.022, 20))
        _add(sp, lambda b: _bx(b, ps.x - 0.006, ps.x + 0.006, 0.197, 0.209, ps.z + 0.005, ps.z + 0.028))                             # разъём
        _add(sp, lambda b: HB._solid_cyl(b, ps - Y * 0.009, Y, 0.0037, 0.0095, 16))
        HB._weld(sp); sp["mass"] = float(HB._vol(sp) * 1400.0); HW._mark(sp, "pressure_sensor", "6261-81-2700", sp["mass"]); out.append(sp)
        bm = bmesh.new(); HF._oring(bm, ps - Y * 0.0009, Y, 0.0078, 0.0008); P("pressure_sensor_oring", "6261-81-2720", bm, "rubber", RHO_RB)
        for k in (-0.012, 0.012):
            bm = bmesh.new(); HF._bolt(bm, ps + Z * k + Y * 0.004, Y, 0.006, 0.016); P("pressure_sensor_bolt", "01435-00616", bm)
        # датчик температуры 6560-61-7300 в задней стенке коллектора, кольцо 6735-21-1930
        bm = bmesh.new()                                                 # резьбовая часть M14 в стенке, шестигранник 22, корпус с разъёмом наружу
        HF._rev(bm, p35 - ex * 0.0155, ex, [(HF.TINY, 0), (0.0068, 0), (0.0068, 0.0177), (0.0078, 0.0177), (0.0078, 0.0505), (0.0060, 0.0525), (HF.TINY, 0.0525)], 20)
        st = HF._obj(coll, M, "temperature_sensor", bm, "bronze", 8500.0, True)
        hx6 = [(0.0127 * math.cos(math.pi / 3 * k), 0.0127 * math.sin(math.pi / 3 * k)) for k in range(6)]
        _add(st, lambda b: HF._prism_uv(b, p35 + ex * 0.0022, Y, Z if ex.x > 0 else -Z, ex, HF._ccw(hx6), 0.0110))
        HB._weld(st); st["mass"] = float(HB._vol(st) * 8500.0); HW._mark(st, "temperature_sensor", "6560-61-7300", st["mass"]); out.append(st)
        bm = bmesh.new(); HF._oring(bm, p35 + ex * 0.0011, ex, 0.0144, 0.0011); P("temperature_sensor_oring", "6735-21-1930", bm, "rubber", RHO_RB)
    HW._fig(FIG)
    for i, o in enumerate(out):
        o.matrix_world = Mx @ _RB if i >= n_log else Mx
    return out


def build_intake(coll, M):
    HW._fig(FIG)
    out = _bank(coll, M, +1) + _bank(coll, M, -1)
    import hd785_oilfilter as HOF                                       # приливы правого коллектора под болты 19 / 20 плиты 12 (рис. 3)
    man = next(o for o in out if o.name.startswith("intake_manifold@6219-11-4210"))
    HOF.patch_manifold(man)
    man["mass"] = float(HB._vol(man) * RHO_AL)
    return out
