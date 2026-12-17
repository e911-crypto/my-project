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
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_head as HH  # noqa: E402

FIG = "A1310-002001"
RHO_ST, RHO_AL, RHO_RB = 7850.0, 2700.0, 1500.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ZF = HH.Z_INF                           # привалочная плоскость фланца головки (местная z)
T_G = 0.0015                            # прокладка окна
D_FL = 0.018                            # фланец с горловиной (от прокладки до короба)
D_LO, D_UP, D_HI = 0.069, 0.084, 0.104  # торцы бобышек под болты 85 / 100 / 120 мм
DL = 0.015                              # вынос короба наружу относительно колена (козырёк патрубка, рис. A1310)
DC, YC = 0.012, 0.117                   # центр гиба колена (глубина, высота)
YL0, YT = 0.113, 0.228                  # низ и верх короба
PORT_DX = (HH.IN_X0 + HH.IN_X1) / 2     # центр окна относительно центра головки
Y_SEAT = 0.252                          # площадка подогревателя
T_HEAT = 0.016
Y_CON0 = Y_SEAT + 0.002 + T_HEAT + 0.002
Y_CON1 = Y_CON0 + 0.064
D_S0, D_S1 = DL + 0.0185, DL + 0.0805               # площадка по глубине
TUBE_R, TUBE_Y, TUBE_D = 0.030, Y_CON0 + 0.036, DL + 0.050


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


def _cut(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm)


def _add(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm, "UNION")


def _bank(coll, M, sgn):
    s = 1 if sgn > 0 else -1
    Mx = HH.head_matrix(sgn, 0)
    out = []

    def P(tag, pn, bm, mat="steel", rho=RHO_ST, smooth=True):
        o = HB._part(coll, M, tag, pn, bm, mat, rho, smooth); out.append(o); return o

    xs = [PORT_DX + s * i * HB.PITCH for i in range(6)]                 # центры окон
    xa, xb = min(xs) - 0.0753, max(xs) + 0.0753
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
    log = [(DL + d, y) for d, y in [(0.015, YL0 + 0.003), (0.018, YL0), (0.080, YL0), (0.083, YL0 + 0.003), (0.083, YT - 0.004), (0.079, YT), (0.019, YT), (0.015, YT - 0.004)]]
    bm = bmesh.new(); HF._prism_zy(bm, _zy(log), xa, xb)
    man = HF._obj(coll, M, "intake_manifold", bm, "steel_light", RHO_AL, False)
    fl = HH.IN_FL
    _add(man, lambda b: [_bx(b, xc - PORT_DX + fl[0], xc - PORT_DX + fl[1], fl[2], fl[3], _D(D_FL), _D(T_G)) for xc in xs])      # фланцы окон
    elb = [(0.010, YC - 0.084)] + arc(0.084, -90, 0) + [(DC + 0.084, YC + 0.003), (DC + 0.020, YC + 0.003)] + arc(0.020, 0, -90) + [(0.010, YC - 0.020)]
    _add(man, lambda b: [HF._prism_zy(b, _zy(elb), xc - 0.034, xc + 0.034) for xc in xs])                                         # колена
    web = [(0.010, 0.024), (0.058, 0.024), (D_LO - 0.003, 0.034), (D_LO - 0.003, 0.060), (0.081, 0.092), (0.081, YL0 + 0.003), (DL + 0.017, YL0 + 0.003), (0.010, 0.107)]
    _add(man, lambda b: [HF._prism_zy(b, _zy(web), bx - 0.007, bx + 0.007) for bx, by, face, L in bolts if by < 0.06])           # рёбра-стойки под болты
    def posts(b):                                                       # стойки на стенках короба и перемычка над парой болтов окна
        for bx, by, face, L in bolts:
            if by < 0.06: continue
            _bx(b, bx - 0.008, bx + 0.008, YL0 + 0.001, YT + 0.008, _D(DL + 0.082), _D(DL + 0.087))
            _bx(b, bx - 0.008, bx + 0.008, YL0 + 0.001, YT + 0.008, _D(DL + 0.011), _D(DL + 0.016))
        for xc in xs:
            hx = xc - PORT_DX
            _bx(b, hx + 0.006 - 0.0075, hx + 0.084 + 0.0075, YT - 0.002, YT + 0.0075, _D(DL + 0.0115), _D(DL + 0.0865))
    _add(man, posts)
    cav = [(DL + 0.021, YL0 + 0.010), (DL + 0.077, YL0 + 0.010), (DL + 0.077, YT - 0.006), (DL + 0.021, YT - 0.006)]
    _cut(man, lambda b: HF._prism_zy(b, _zy(cav), xa + 0.012, xb - 0.012))
    duct = [(T_G - 0.001, YC - 0.079)] + arc(0.079, -90, 0) + [(DC + 0.079, YC + 0.008), (DC + 0.025, YC + 0.008)] + arc(0.025, 0, -90) + [(T_G - 0.001, YC - 0.025)]
    _cut(man, lambda b: [HF._prism_zy(b, _zy(duct), xc - 0.030, xc + 0.030) for xc in xs])                                        # каналы окон
    _add(man, lambda b: [HB._solid_cyl(b, (bx, by, _D(0.010)), Z, 0.011, face - 0.010, 20) for bx, by, face, L in bolts])           # бобышки болтов
    _add(man, lambda b: _bx(b, xm - 0.056, xm + 0.056, YT - 0.003, Y_SEAT, _D(D_S1), _D(D_S0)))                                  # площадка подогревателя
    _cut(man, lambda b: [_bx(b, xm + k * 0.003, xm + k * 0.040, YT - 0.010, Y_SEAT + 0.002, _D(DL + 0.070), _D(DL + 0.030)) for k in (-1, 1)])
    for bx, by, face, L in bolts:
        HF._drill(man, [(Vector((bx, by, _D(face))), -Z, 0.0056, face + 0.004)])
    cb = [(xm - e * 0.047, DL + 0.026), (xm - e * 0.047, DL + 0.074)]             # болты 6162-13-6530 (поз. 18)
    HF._drill(man, [(Vector((x, Y_SEAT, _D(d))), -Y, 0.0052, 0.011) for x, d in cb])
    # пробки: передний торец и наружная стенка у заднего конца (поз. 13), низ короба (поз. 11); у правого сзади — окно под пластину (поз. 8)
    p13 = [(Vector((x_front, 0.170, _D(DL + 0.050))), X if x_front == xa else -X), (Vector((x_rear + e * 0.075, 0.151, _D(DL + 0.083))), -Z)]
    for p, a in p13:
        HF._drill(man, [(p, a, 0.0108, 0.009)])
    p11 = (Vector((xs[1] + s * HB.PITCH / 2, YL0, _D(DL + 0.050))), Y)
    HF._drill(man, [(p11[0], p11[1], 0.0086, 0.008)])
    ax_r = -X if x_rear == xb else X                                     # ось внутрь от заднего торца
    pb = [(dy, DL + dd) for dy in (0.131, 0.209) for dd in (0.030, 0.068)]    # болты пластины
    if sgn > 0:
        _cut(man, lambda b: _bx(b, x_rear, x_rear + ax_r.x * 0.013, 0.150, 0.190, _D(DL + 0.058), _D(DL + 0.040)))
        HF._drill(man, [(Vector((x_rear, dy, _D(dd))), ax_r, 0.0052, 0.009) for dy, dd in pb])
    HB._weld(man)
    man["mass"] = float(HB._vol(man) * RHO_AL)
    HW._mark(man, "intake_manifold", "6219-11-4210" if sgn > 0 else "6219-11-4310", man["mass"]); out.append(man)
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
    # ---------- пробки
    for p, a in p13:
        bm = bmesh.new(); HF._bolt(bm, p - a * 0.0024, -a, 0.020, 0.0089); P("intake_plug", "6215-81-9520", bm)
        bm = bmesh.new(); HF._oring(bm, p - a * 0.0012, -a, 0.0206, 0.0011); P("intake_plug_oring", "6215-81-9720", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HF._bolt(bm, p11[0] - p11[1] * 0.0022, -p11[1], 0.016, 0.0095); P("intake_plug_s", "6215-81-9510", bm)
    bm = bmesh.new(); HF._oring(bm, p11[0] - p11[1] * 0.0011, -p11[1], 0.0164, 0.0011); P("intake_plug_s_oring", "6215-81-9710", bm, "rubber", RHO_RB)
    # ---------- пластина заднего торца правого коллектора (поз. 8–10)
    if sgn > 0:
        ex = -ax_r                                                       # наружу от торца
        yz = [(0.119, DL + 0.018), (0.221, DL + 0.018), (0.221, DL + 0.080), (0.119, DL + 0.080)]
        hs = [[(_D(dd) + 0.0056 * math.cos(2 * math.pi * k / 12), dy + 0.0056 * math.sin(2 * math.pi * k / 12)) for k in range(12)] for dy, dd in pb]
        def plate(x0, x1, holes):
            bm = bmesh.new(); HF._prism_zy(bm, HF._ccw([(_D(d), y) for y, d in yz]), min(x0, x1), max(x0, x1), [HF._ccw(h)[::-1] for h in holes]); return bm
        P("intake_plate_gasket", "6216-11-8220", plate(x_rear, x_rear + ex.x * 0.0015, hs), "black", RHO_RB, False)
        P("intake_plate", "6216-11-8210", plate(x_rear + ex.x * 0.0015, x_rear + ex.x * 0.0075, hs), "steel", RHO_ST, False)
        for dy, dd in pb:
            bm = bmesh.new(); HF._bolt(bm, (x_rear + ex.x * 0.0075, dy, _D(dd)), ex, 0.010, 0.025); P("intake_plate_bolt", "01010-81025", bm)
    # ---------- подогреватель, прокладки, патрубок
    frame = _rect(xm - 0.056, xm + 0.056, D_S0, D_S1)
    win = [_rect(xm - 0.040, xm - 0.003, DL + 0.030, DL + 0.070)[::-1], _rect(xm + 0.003, xm + 0.040, DL + 0.030, DL + 0.070)[::-1]]
    bh = [[(x + 0.0056 * math.cos(2 * math.pi * k / 12), d - 0.0056 * math.sin(2 * math.pi * k / 12)) for k in range(12)] for x, d in cb]
    def fr(y0, y1, extra=()):
        bm = bmesh.new(); _yslab(bm, y0, y1, frame, win + bh + list(extra)); return bm
    P("heater_gasket", "6211-11-4821", fr(Y_SEAT, Y_SEAT + 0.002), "black", RHO_RB, False)
    ht = HF._obj(coll, M, "air_heater", fr(Y_SEAT + 0.002, Y_SEAT + 0.002 + T_HEAT), "steel", RHO_ST, False)
    _add(ht, lambda b: [_bx(b, xm + k - 0.0012, xm + k + 0.0012, Y_SEAT + 0.005, Y_SEAT + T_HEAT - 0.001,
                                _D(DL + 0.0705), _D(DL + 0.0295)) for k in (-0.031, -0.0215, -0.012, 0.012, 0.0215, 0.031)])                            # ленточные нагревательные элементы в окне
    ht["mass"] = float(HB._vol(ht) * RHO_ST); HW._mark(ht, "air_heater", "600-815-4280", ht["mass"]); out.append(ht)
    P("heater_gasket", "6211-11-4821", fr(Y_CON0 - 0.002, Y_CON0), "black", RHO_RB, False)
    bm = bmesh.new(); _yslab(bm, Y_CON0, Y_CON0 + 0.012, frame)                                        # фланец патрубка
    con = HF._obj(coll, M, "intake_connector", bm, "steel_light", RHO_AL, False)
    x0b, x1b = xm - 0.048, xm + 0.048
    _add(con, lambda b: _bx(b, x0b, x1b, Y_CON0 + 0.010, Y_CON1, _D(DL + 0.078), _D(DL + 0.022)))             # короб над подогревателем
    xt0, xt1 = xm + e * 0.020, xm + e * 0.190
    _add(con, lambda b: HB._solid_cyl(b, (min(xt0, xt1), TUBE_Y, _D(TUBE_D)), X, TUBE_R + 0.004, abs(xt1 - xt0), 40))   # круглый выход вперёд
    _add(con, lambda b: HF._tube(b, (xt1 - e * 0.022, TUBE_Y, _D(TUBE_D)), X * e, TUBE_R + 0.0035, TUBE_R + 0.0075, 0.006, 40))  # буртик под шланг
    HB._weld(con)
    for xl in (0.085, 0.135):                                           # приливы-ушки на трубе (рис. A1310, поз. 15)
        for k in (-1, 1):
            _add(con, lambda b: _bx(b, xm + e * xl - 0.005, xm + e * xl + 0.005, TUBE_Y - 0.0085, TUBE_Y + 0.0085,
                                    _D(TUBE_D + k * (TUBE_R + 0.0012)), _D(TUBE_D + k * (TUBE_R + 0.016))))
    _add(con, lambda b: [HB._solid_cyl(b, (x, Y_CON0 + 0.010, _D(d)), Y, 0.010, Y_CON1 - Y_CON0 - 0.010, 16) for x, d in cb])       # бобышки длинных болтов
    _cut(con, lambda b: _bx(b, xm - 0.040, xm + 0.040, Y_CON0 - 0.002, Y_CON1 - 0.007, _D(DL + 0.070), _D(DL + 0.030)))
    _cut(con, lambda b: HB._solid_cyl(b, (min(xm + e * 0.030, xt1 + e * 0.002), TUBE_Y, _D(TUBE_D)), X, TUBE_R, abs(xt1 + e * 0.002 - xm - e * 0.030), 40))
    for x, d in cb:
        HF._drill(con, [(Vector((x, Y_CON1, _D(d))), -Y, 0.0056, Y_CON1 - Y_CON0 + 0.004)])
    p20 = [(Vector((xm - e * 0.048, Y_CON0 + 0.040, _D(DL + 0.050))), X * e), (Vector((xm + e * 0.005, Y_CON1, _D(DL + 0.050))), -Y)]
    for p, a in p20:
        HF._drill(con, [(p, a, 0.0050, 0.006)])
    HB._weld(con)
    con["mass"] = float(HB._vol(con) * RHO_AL); HW._mark(con, "intake_connector", "6219-11-6410", con["mass"]); out.append(con)
    for p, a in p20:
        bm = bmesh.new(); HF._bolt(bm, p, -a, 0.009, 0.0055); P("connector_plug", "07042-70108", bm)
    for x, d in cb:
        bm = bmesh.new(); HF._tube(bm, (x, Y_CON1, _D(d)), Y, 0.0054, 0.010, 0.002, 16); P("connector_washer", "01643-31032", bm, "zinc")
        bm = bmesh.new(); HF._bolt(bm, (x, Y_CON1 + 0.002, _D(d)), Y, 0.010, Y_CON1 + 0.002 - (Y_SEAT - 0.010)); P("connector_bolt", "6162-13-6530", bm)
    for o in out:
        o.matrix_world = Mx
    return out


def build_intake(coll, M):
    HW._fig(FIG)
    return _bank(coll, M, +1) + _bank(coll, M, -1)
