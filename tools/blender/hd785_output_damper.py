"""Демпфер «Выходной вал» HD785-7 (модуль hd785_output_damper.py; не путать с hd785_damper.py — гаситель крутильных колебаний A2330 на носке коленвала) —
каталог B0000-015002 (рис. 154, 34 строки, сборка 561-01-74008).

22.12.2026: построен заново по чертежу A4H11302 (SRU05908-00, раздел 10, стр. 4, PDF 90): вид Z сзади, разрез A-A, вид со стороны маховика;
таблица — docs/measure/damper_B0000-015002.md, раздел «Версия 2». Масштаб 0,48779 мм/пкс (кадр 600 dpi × 1500/…): фланец картера SAE 0
Ø711,2 = 729 пкс в радиусе, болты на Ø679,45 = 696 пкс; проверка — подшипник Ø170 (351 пкс → 171), вал Ø95 (193 → 94).
Было (18.12): прямые бруски вместо фасонных лучей, малые резиновые прокладки ничего не касались, фланец 8 прикручен к маховику (а к нему —
фланец корпуса 5 болтами 30), 18 крышек окон одним кольцом радиально (по виду Z — 12 снаружи и 6 внутри, поперёк радиуса), выход на 32 мм дальше.

Назначение: установлен у маховика двигателя, гасит крутильные колебания от неравномерности крутящего момента; момент: маховик → болты 30 →
наружный корпус 5 (упоры) → резиновые прокладки 6 / 7 → внутренний корпус 1 (крестовина) → шлицы → вал 12 → передний ведущий вал F3210.
Система координат — модуль двигателя: x — ось коленвала назад, y — вверх, z — влево (машинные), u = x − X_R (задняя плоскость фланца картера маховика).
Крепёж (моменты по чертежу): болты 32 М12 крышки к картеру 98–123 Нм; болты 28 М8 крышек окон 14,7–34 Нм; болты 10 М14 157–196 Нм;
пробки 14,7–19,6 Нм; сапуны 2,9–5,9 (18, на горловине) / 5,9–11,8 Нм (25, на крышке 26).
Если ослабнут болты 32 — крышка с подшипниками смещается относительно картера, вал бьёт, текут уплотнения 15/16; если резиновые прокладки
6/7 сжаты ниже предела (таблица мануала: L 81 / 67 мм при Lo 90 / 75) — растёт крутильная вибрация, удары в трансмиссии.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_housing as HH  # noqa: E402
import hd785_flywheel as HFW  # noqa: E402

FIG = "B0000-015002"
ST, RB, CI = 7850.0, 1150.0, 7200.0
X = Vector((1, 0, 0))
X_R = HH.X_R                                  # u = 0: задняя плоскость картера маховика = привалочная плоскость крышки 20
U_FW = HFW.XR + HFW.T_REAR - X_R              # задняя плоскость обода маховика = передняя плоскость фланца корпуса 5 (−0,0156, x 717)
U_OUT = 0.2902                                # торец выходного фланца вала 12 (x 90)
X_OUT = X_R + U_OUT                           # для переднего вала (hd785_shafts.Z_E)
K_H = (0.0442, 0.0858)                        # отверстия выходного фланца под крышки крестовины: ±поперёк, ±вдоль лапы (вид Z)
R_BRG_O, R_BRG_I = 0.085, 0.0475              # подшипник 13: Ø170 × Ø95 (таблица мануала)
R_SEAL = 0.0575                               # шейка под уплотнение Ø115 (таблица мануала, п. 5)
R_BC32 = HH.REAR_R                            # болты 32: Ø679,45 (SAE 0)
R_FW_B, N_FW, A_FW = HFW.R_RIM, HFW.N_RIM, HFW.A_RIM      # болты 30 к ободу маховика: R 0,2441, 12 шт. с 18,8°
R_BORE, R_BODY = 0.1952, 0.2241               # наружный корпус 5: расточка под прокладки, наружный радиус
D_BIG, D_SMALL = 0.100, 0.075                 # прокладки по чертежу; в таблице мануала Lo 90 / 75 — большая расходится, см. таблицу размеров
R_BIG, R_SMALL = 0.1444, 0.1588               # радиусы центров прокладок
A_STOP, A_ARM = 64.0, 26.0                    # упоры корпуса 5 и лучи крестовины 1 (градусы от верха, шаг 90°); большие прокладки 0°, малые 45°
R_WIN = ((0.2488, 12, 30.0), (0.1717, 6, 60.0))     # крышки окон: радиус, число, шаг


def xu(u):
    return X_R + u


def P(u, y=0.0, z=0.0):
    return Vector((xu(u), y, z))


def _ring(bm, u0, u1, r0, r1, seg=64):
    HF._rev(bm, P(u0), X, [(r0, 0.0), (r1, 0.0), (r1, u1 - u0), (r0, u1 - u0)], seg)


def _polar(r, a):
    return r * math.cos(a), r * math.sin(a)          # (y, z) машинные: угол от верха (+y) к +z (влево)


def _bm(fn):
    b = bmesh.new()
    fn(b)
    return b


def _union(ob, bms):
    """Литая деталь из нескольких тел — объединение в одну сетку (EXACT), масса по объёму."""
    import hd785_tx_housing as HTH
    rho = ob["mass"] / max(HB._vol(ob), 1e-12)
    HTH.union_into(ob, bms)
    ob["mass"] = float(HB._vol(ob) * rho)
    return ob


def _arc(c, r, a0, a1, n):
    """Дуга: точки (r-ось, t-ось) вокруг c от угла a0 до a1 (рад)."""
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def _loc(pts, a):
    """Точки (радиально, поперёк) в секторе с углом a → (z, y) для _prism_zy."""
    c, s = math.cos(a), math.sin(a)
    return [(r * s + t * c, r * c - t * s) for r, t in pts]


def _clean(poly):
    out = []
    for p in poly:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-5:
            out.append(p)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-5:
        out.pop()
    return out


def _outer_poly():
    """Внутренний контур корпуса 5: расточка R_BORE с 4 упорами; бока упоров плавно переходят в расточку по радиусу прокладок."""
    pts, hs, hb = [], 0.0, 0.0
    ds = math.radians(A_STOP - 45.0)                              # малая прокладка — перед упором (угол меньше), большая — за ним
    db = math.radians(90.0 - A_STOP)
    cs = (R_SMALL * math.cos(ds), -R_SMALL * math.sin(ds)); cb = (R_BIG * math.cos(db), R_BIG * math.sin(db))
    hs = -cs[1] - D_SMALL / 2; hb = cb[1] - D_BIG / 2             # полутолщина упора у прокладок (0,0142 / 0,0133)
    RT, rt = 0.0911, 0.008                                        # вершина упора и её скругление
    for k in range(4):
        a = math.radians(A_STOP + 90.0 * k)
        loc = []
        # от расточки по дуге вокруг малой прокладки (в точке радиального касания) к боковой грани упора
        loc += _arc(cs, D_SMALL / 2, -ds, math.pi / 2, 14)
        loc += _arc((RT + rt, -hs + rt), rt, -math.pi / 2, -math.pi, 5)
        loc += _arc((RT + rt, hb - rt), rt, math.pi, math.pi / 2, 5)
        loc += _arc(cb, D_BIG / 2, -math.pi / 2, db, 16)
        pts += _loc(loc, a)
        # расточка до следующего упора
        a0 = a + db + 1e-3; a1 = a + math.pi / 2 - ds - 1e-3
        n = 10
        for i in range(1, n):
            t = a0 + (a1 - a0) * i / n
            pts.append((R_BORE * math.sin(t), R_BORE * math.cos(t)))
    return _clean(pts)


def _spider_poly():
    """Крестовина 1: ступица R 0,0856 с 4 радиальными лучами толщиной 28 мм (вершина R 0,188), впадины по радиусам 45 и 37 мм."""
    RH, RT, h, rt = 0.0856, 0.188, 0.0138, 0.010
    fb, fs = 0.045, 0.037                                        # радиусы впадин: со стороны большой и малой прокладок
    pts = []
    ab = math.asin((fb + h) / (RH + fb)); as_ = math.asin((fs + h) / (RH + fs))
    for k in range(4):
        a = math.radians(A_ARM + 90.0 * k)                       # большая прокладка (0°) — перед лучом (угол меньше), малая (45°) — за ним
        cb = ((RH + fb) * math.cos(ab), -(RH + fb) * math.sin(ab)); cs = ((RH + fs) * math.cos(as_), (RH + fs) * math.sin(as_))
        loc = _arc(cb, fb, math.pi - ab, math.pi / 2, 10)
        loc += _arc((RT - rt, -h + rt), rt, -math.pi / 2, 0.0, 5) + _arc((RT - rt, h - rt), rt, 0.0, math.pi / 2, 5)
        loc += _arc(cs, fs, -math.pi / 2, -math.pi + as_, 10)
        pts += _loc(loc, a)
        a0 = a + as_; a1 = a + math.pi / 2 - ab
        for i in range(1, 8):
            t = a0 + (a1 - a0) * i / 8
            pts.append((RH * math.sin(t), RH * math.cos(t)))
    return _clean(pts)


def _circle(r, n, c=(0.0, 0.0), rev=False):
    q = [(c[0] + r * math.sin(2 * math.pi * k / n), c[1] + r * math.cos(2 * math.pi * k / n)) for k in range(n)]
    return q[::-1] if rev else q


def _rect_t(rc, a, w, h, ch):
    """Прямоугольник w (поперёк радиуса) × h (по радиусу) со срезанными углами ch, центр на R rc под углом a → (z, y)."""
    p = [(-h / 2, -w / 2 + ch), (-h / 2, w / 2 - ch), (-h / 2 + ch, w / 2), (h / 2 - ch, w / 2), (h / 2, w / 2 - ch), (h / 2, -w / 2 + ch), (h / 2 - ch, -w / 2), (-h / 2 + ch, -w / 2)]
    return _loc([(rc + r, t) for r, t in p], a)


def _prism(bm, poly, u0, u1, holes=()):
    HF._prism_zy(bm, HF._ccw(poly), xu(u0), xu(u1), holes=[HF._ccw(h)[::-1] for h in holes])


def _cut(ob, bms):
    """Вычесть замкнутые тела из детали (EXACT, по одному модификатору на тело), масса по объёму."""
    import bpy
    v0 = HB._vol(ob); rho = ob["mass"] / max(v0, 1e-12); tmp = []
    for k, bm in enumerate(bms):
        me = bpy.data.meshes.new("c%d" % k); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("c%d" % k, me); o.matrix_world = ob.matrix_world.copy(); bpy.context.scene.collection.objects.link(o); tmp.append(o)
        m = ob.modifiers.new("c%d" % k, 'BOOLEAN'); m.operation, m.solver, m.object = 'DIFFERENCE', 'EXACT', o
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    ob.data = me
    for o in tmp:
        bpy.data.objects.remove(o, do_unlink=True)
    v1 = HB._vol(ob)
    if not 0.4 * v0 < v1 <= v0 * 1.0001:
        raise RuntimeError("булево вычитание испортило %s: %.6f -> %.6f м³" % (ob.name, v0, v1))
    ob["mass"] = float(v1 * rho)
    return ob


def build_damper(coll, M):
    HW._fig(FIG)
    out = []

    def put(tag, pn, bm, mat="steel", rho=ST, smooth=True):
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth)
        HW._mark(o, tag, pn, HB._vol(o) * rho)
        out.append(o)
        return o

    def screw(pn, wpn, u, y, z, d, L, tw, a=X):
        """Шайба на плоскости u и болт; a — наружу (к головке)."""
        bm = bmesh.new(); HF._washer(bm, P(u, y, z), a, d, tw); put("damper_washer", wpn, bm)
        bm = bmesh.new(); HF._bolt(bm, P(u, y, z) + a * tw, a, d, L); put("damper_bolt", pn, bm, smooth=False)

    deg = math.radians
    # --- 20 крышка 561-01-71153: фланец SAE 0, пилот, колокол, задняя стенка, горловина подшипников с масляной полостью
    prof = [(0.0905, 0.0888), (0.0905, 0.0951), (R_BRG_O, 0.0951), (R_BRG_O, 0.1270), (0.0930, 0.1270), (0.0930, 0.1825), (R_BRG_O, 0.1825), (R_BRG_O, 0.2150),
            (0.0817, 0.2150), (0.0817, 0.2475),                                                    # расточки: кольцо 17, подшипник, полость, подшипник, уплотнение 16
            (0.0830, 0.2475), (0.1010, 0.2255), (0.1160, 0.1720), (0.1185, 0.1640), (0.1190, 0.1230), (0.1265, 0.1080), (0.1420, 0.0951),  # горловина снаружи
            (0.2950, 0.0951), (0.2950, 0.1000), (0.3168, 0.1000), (0.3168, 0.0190), (0.3212, 0.0146), (0.3556, 0.0146), (0.3556, 0.0),     # стенка, пояс бобышек, колокол, фланец
            (0.32385, 0.0), (0.32385, -0.0078), (0.3158, -0.0078), (0.3130, 0.0090), (0.2988, 0.0150), (0.2988, 0.0700), (0.2900, 0.0860), (0.2800, 0.0888),
            (0.1300, 0.0888), (0.1010, 0.0700), (0.0960, 0.0620), (0.0850, 0.0620), (0.0850, 0.0780), (0.0905, 0.0790)]                    # внутри: стенка, губа под уплотнение 15
    bm = bmesh.new(); HF._rev(bm, P(0.0), X, prof + [prof[0]], 160)
    cov = put("damper_cover", "561-01-71153", bm, "steel", CI)
    ribs = [_bm(lambda b, k=k: _rib(b, deg(30.0 + 60.0 * k))) for k in range(6)]                   # 6 рёбер горловина — стенка (вид Z: парные линии, толщина 14 мм)
    boss = [_bm(lambda b, k=k: HF._cyl(b, P(0.080, *_polar(0.3012, math.pi / 2 * k + 0.0031)), X, 0.0122, 0.0205, 30)) for k in range(4)]      # 4 резьбовые бобышки
    lobe = [_bm(lambda b, s=s: HF._cyl(b, P(0.100, *_polar(0.1133, s * math.pi / 3)), X, 0.0170, 0.0650, 32)) for s in (1, -1)]       # приливы пробок 23
    drain = [_bm(lambda b: HF._cyl(b, P(0.152, -0.100, 0.0), Vector((0, -1, 0)), 0.0160, 0.0200, 32)),
             _bm(lambda b: HF._cyl(b, P(0.152, 0.100, 0.0), Vector((0, 1, 0)), 0.0140, 0.0200, 32))]                                    # приливы пробки 21 (снизу) и сапуна 18 (сверху)
    _union(cov, ribs + boss + lobe + drain)
    win = []
    for rc, n, st in R_WIN:
        for k in range(n):
            win.append(_bm(lambda b, rc=rc, k=k, st=st: _prism(b, _rect_t(rc, deg(st * k), 0.083, 0.034, 0.008), 0.060, 0.120)))
    notch = _bm(lambda b: HF._cyl(b, P(-0.02, -0.3557, 0.0007), X, 0.0146, 0.050, 30))
    _cut(cov, win); _cut(cov, [notch])
    _cut(cov, [_bm(lambda b, s=s: HF._cyl(b, P(0.1650, *_polar(0.1133, s * math.pi / 3)), X, 0.0114, 0.0800, 28)) for s in (1, -1)])          # цековки под пробки 23
    dl = [(P(0.0147, *_polar(R_BC32, 2 * math.pi * (k + 0.5) / 16)), -X, 0.0066, 0.030) for k in range(16)]
    dl += [(P(0.0147, *_polar(R_BC32, s * deg(95.0))), -X, 0.0043, 0.030) for s in (-1,)] + [(P(0.0147, *_polar(R_BC32, deg(85.0))), -X, 0.0043, 0.030)]    # отжимные М10
    dl += [(P(0.1006, *_polar(0.3012, math.pi / 2 * k)), -X, 0.0051, 0.026) for k in range(4)]                       # резьба М12 бобышек
    dl += [(P(0.152, -0.1205, 0.0), Vector((0, 1, 0)), 0.0058, 0.034), (P(0.152, 0.1205, 0.0), Vector((0, -1, 0)), 0.0046, 0.034)]     # пробка 21, сапун 18 — в масляную полость
    dl += [(P(0.1651, *_polar(0.1133, s * math.pi / 3)), -X, 0.0038, 0.020) for s in (1, -1)]
    # --- 26 крышка 561-01-71250 (верхняя наружная, с сапуном 25) и 27 крышки 561-01-71240 ×17; болты 28 ×54, шайбы 29
    for rc, n, st in R_WIN:
        for k in range(n):
            a = deg(st * k); top = rc > 0.2 and k == 0
            c, s = math.cos(a), math.sin(a)
            loc = [(rc + 0.0149, 0.0497), (rc - 0.0149, 0.0497), (rc, -0.0497)]                     # два болта с одного конца, один — с другого (вид Z)
            hs = [_circle(0.0045, 12, _loc([q], a)[0]) for q in loc] + ([_circle(0.0060, 16, _loc([(rc, 0.0)], a)[0])] if top else [])
            bm = bmesh.new(); _prism(bm, _rect_t(rc, a, 0.1195, 0.0537, 0.006), 0.0951, 0.0983, hs)
            put("damper_window_cover", "561-01-71250" if top else "561-01-71240", bm, smooth=False)
            for q in loc:
                z, y = _loc([q], a)[0]
                screw("01010-80816", "01643-30823", 0.0983, y, z, 0.008, 0.016, 0.002)
                dl.append((P(0.0952, y, z), -X, 0.0034, 0.012))
    HF._drill(cov, dl)
    for k in range(16):
        y, z = _polar(R_BC32, 2 * math.pi * (k + 0.5) / 16)
        screw("01010-81250", "01643-31232", 0.0146, y, z, 0.012, 0.050, 0.003)
    # --- 5 наружный корпус 561-01-72140: кольцо R 0,1952…0,2241 с 4 упорами между прокладками и фланец R 0,2588 к маховику
    U0, U1 = -0.0424, 0.0473                                                                      # торцы корпуса (x 588…772)
    U_FL1 = U_FW + 0.0180
    bm = bmesh.new(); _prism(bm, _circle(R_BODY, 160), U0, U1, [_outer_poly()])
    body = put("damper_body_outer", "561-01-72140", bm)
    _union(body, [_bm(lambda b: _ring(b, U_FW, U_FL1, 0.2100, 0.2588, 154))])
    # --- 1 внутренний корпус 561-01-72651 (крестовина) со ступицей и шлицевым отверстием
    bm = bmesh.new(); _prism(bm, _spider_poly(), U0 + 0.0005, U1 - 0.0005)
    inner = put("damper_body_inner", "561-01-72651", bm)
    _union(inner, [_bm(lambda b: HF._rev(b, P(0.0), X, [(0.0, -0.0545), (0.0700, -0.0545), (0.0700, 0.0595), (0.0612, 0.0600), (0.0612, 0.0875), (0.0, 0.0875)], 90))])
    # расточка под крышку 3 и кольцо 4 спереди (Ø103), шлицы — в разделе вала
    spl = _spline(0.0485, 0.0508, 36)
    _cut(inner, [_bm(lambda b: _prism(b, _spline(0.0488, 0.0511, 36), -0.0600, 0.0900))])
    _cut(inner, [_bm(lambda b: HF._cyl(b, P(-0.060), X, 0.0515, 0.0252, 96)), _bm(lambda b: HF._rev(b, P(-0.0515), X, [(0.04, 0.0), (0.0540, 0.0), (0.0540, 0.0032), (0.04, 0.0032)], 96))])
    # --- 8 фланцы 561-01-62161 ×2 по торцам корпуса 5: держат прокладки; болты 10 М14×35 ×24 с шайбами 11, штифты 9 ×4
    b10 = [(0.2085, a) for a in (3.8, 33.9, 93.8, 123.9, 183.8, 213.9, 273.8, 303.9)] + [(0.1747, a) for a in (63.9, 153.9, 243.9, 333.9)]
    pins = [(0.2085, 18.8), (0.2085, 198.8)]
    for side, u in ((-1, U0 - 0.0125), (1, U1)):
        hs = [_circle(0.0075, 24, _loc([(r, 0.0)], deg(a))[0]) for r, a in b10] + [_circle(0.0040, 16, _loc([(r, 0.0)], deg(a))[0]) for r, a in pins]
        bm = bmesh.new(); _prism(bm, _circle(0.2241, 160), u, u + 0.0125, [_circle(0.0710, 96)] + hs)
        put("damper_flange", "561-01-62161", bm)
        for r, a in b10:
            y, z = _polar(r, deg(a)); screw("01010-61435", "01643-31445", U0 - 0.0125 if side < 0 else U1 + 0.0125, y, z, 0.014, 0.035, 0.003, X * side)
        for r, a in pins:
            y, z = _polar(r, deg(a)); c = (U0 - 0.0090) if side < 0 else U1 - 0.0110
            bm = bmesh.new(); HF._cyl(bm, P(c, y, z), X, 0.0040, 0.0200, 16); put("damper_dowel", "04020-00820", bm)
    db = [(P((U0 - 1e-4) if s < 0 else (U1 + 1e-4), *_polar(r, deg(a))), -X * s, 0.0061, 0.026) for s in (-1, 1) for r, a in b10]
    db += [(P((U0 - 1e-4) if s < 0 else (U1 + 1e-4), *_polar(r, deg(a))), -X * s, 0.0040, 0.0117) for s in (-1, 1) for r, a in pins]
    db += [(P(U_FL1 + 1e-4, *_polar(R_FW_B, deg(A_FW + 30.0 * k))), -X, 0.0066, 0.030) for k in range(N_FW)]
    db += [(P(U_FL1 + 1e-4, *_polar(R_FW_B, deg(26.25 + 180.0 * k))), -X, 0.0051, 0.030) for k in range(2)]                              # 2 отжимных отверстия М12
    for i in range(0, len(db), 12):
        HF._drill(body, db[i:i + 12])
    for k in range(N_FW):                                                                        # болты 30 М12×40 к ободу маховика, шайбы 31
        y, z = _polar(R_FW_B, deg(A_FW + 30.0 * k)); screw("01010-61240", "01643-31232", U_FL1, y, z, 0.012, 0.040, 0.003)
    # --- 6 / 7 резиновые прокладки: ролики с фасками; по рис. 154 поз. 7 — большая, поз. 6 — малая
    for k in range(4):
        for pn, d, rc, a in (("561-01-72420", D_BIG, R_BIG, 90.0 * k), ("561-01-62410", D_SMALL, R_SMALL, 45.0 + 90.0 * k)):
            y, z = _polar(rc, deg(a)); L = U1 - U0 - 0.0006; f = 0.014 if d > 0.09 else 0.011; r = d / 2 - 0.0002
            pr = [(0.0, 0.0), (r - f, 0.0), (r - 0.4 * f, 0.18 * f), (r - 0.12 * f, 0.45 * f), (r, f), (r, L - f), (r - 0.12 * f, L - 0.45 * f), (r - 0.4 * f, L - 0.18 * f), (r - f, L), (0.0, L)]
            bm = bmesh.new(); HF._rev(bm, P(U0 + 0.0003, y, z), X, pr, 56); put("damper_rubber", pn, bm, "rubber", RB)
    # --- 12 вал 561-01-71140: шлицы, шейка Ø95 подшипников, шейка Ø115 уплотнения 16, выходной фланец-лапа под крышки крестовины
    R_IN = 0.0474
    bm = bmesh.new(); HF._rev(bm, P(0.0), X, [(0.0, -0.0350), (0.0450, -0.0350), (R_IN, -0.0326), (R_IN, 0.0868), (0.0455, 0.0868), (0.0455, 0.0900), (R_BRG_I, 0.0900), (R_BRG_I, 0.2190),
                                                (R_SEAL, 0.2190), (R_SEAL, 0.2561), (0.0740, 0.2600), (0.1050, 0.2690), (0.1180, 0.2760), (0.1180, U_OUT), (0.0, U_OUT)], 96)
    shaft = put("damper_shaft", "561-01-71140", bm)
    _union(shaft, [_bm(lambda b: _prism(b, spl, -0.0300, 0.0800))])
    # фланец обрезан по ширине лапы 122 мм (вид Z)
    side = [_bm(lambda b, s=s: _prism(b, [(s * 0.061, -0.13), (s * 0.13, -0.13), (s * 0.13, 0.13), (s * 0.061, 0.13)], 0.2580, U_OUT + 0.004)) for s in (1, -1)]
    _cut(shaft, side)
    keys = [_bm(lambda b, s=s: _prism(b, [(-0.061, s * 0.0650), (0.061, s * 0.0650), (0.061, s * 0.0960), (0.030, s * 0.1115), (-0.030, s * 0.1115), (-0.061, s * 0.0960)], U_OUT - 0.001, U_OUT + 0.0100)) for s in (1, -1)]
    # посадочные лапы под крышки: выступ 10 мм с поперечным пазом шириной 25 мм (вид Z, x 52…90 разреза)
    _union(shaft, keys)
    _cut(shaft, [_bm(lambda b, s=s: _prism(b, [(-0.0125, s * 0.0600), (0.0125, s * 0.0600), (0.0125, s * 0.1250), (-0.0125, s * 0.1250)], U_OUT, U_OUT + 0.020)) for s in (1, -1)])
    HF._drill(shaft, [(P(-0.0351), X, 0.0149, 0.1970), (P(0.155, 0.0580, 0.0), Vector((0, -1, 0)), 0.0050, 0.050), (P(U_OUT + 0.0001), -X, 0.0051, 0.030)]
              + [(P(U_OUT + 0.0105, sy * K_H[1], sz * K_H[0]), -X, 0.0088, 0.045) for sy in (1, -1) for sz in (1, -1)])
    # --- 13 подшипники 561-01-71640 ×2 (6219: 95 × 170 × 32): кольца, 11 шариков, уплотнительные шайбы
    for u0 in (0.0951, 0.1827):
        _bearing(put, u0)
    bm = bmesh.new(); HF._rev(bm, P(0.0), X, [(R_BRG_I, 0.1272), (0.0590, 0.1272), (0.0620, 0.1400), (0.0620, 0.1700), (0.0590, 0.1826), (R_BRG_I, 0.1826), (R_BRG_I, 0.1272)], 64)
    sp = put("damper_spacer", "427-12-11262", bm); HF._drill(sp, [(P(0.155, 0.0640, 0.0), Vector((0, -1, 0)), 0.0050, 0.020)])
    # --- 2 втулка 427-12-11223 на хвостовике ступицы, 15 уплотнение 427-12-11343 по ней, 16 уплотнение 427-12-11353 по шейке Ø115
    bm = bmesh.new(); _ring(bm, 0.0600, 0.0870, 0.0612, 0.0705, 96); put("damper_spacer", "427-12-11223", bm)
    _seal(put, "427-12-11343", 0.0625, 0.0775, 0.0705, 0.0850, 1); _seal(put, "427-12-11353", 0.2200, 0.2350, R_SEAL, 0.0817, 1)
    # --- 17 кольцо 04071-00170 (в канавке Ø181 расточки), 19 кольцо 04064-09530 (на валу) — перед передним подшипником
    bm = bmesh.new(); _snap(bm, 0.0890, 0.0949, 0.0785, 0.0903, 0.35); put("damper_snap", "04071-00170", bm)
    bm = bmesh.new(); _snap(bm, 0.0870, 0.0898, 0.0457, 0.0545, 0.35); put("damper_snap", "04064-09530", bm)
    # --- 3 крышка 561-01-71370 и 4 кольцо 04065-01030 — передний торец ступицы (закрывает шлицы)
    bm = bmesh.new(); HF._rev(bm, P(0.0), X, [(0.0, -0.0485), (0.0400, -0.0485), (0.0430, -0.0480), (0.0513, -0.0480), (0.0513, -0.0355), (0.0, -0.0355)], 96); put("damper_cap", "561-01-71370", bm)
    bm = bmesh.new(); _snap(bm, -0.0513, -0.0483, 0.0445, 0.0538, 0.30); put("damper_snap", "04065-01030", bm)
    # --- сапуны 18 07030-01030 (горловина сверху), 25 07030-00252 (на крышке 26); пробка 21 + кольцо 22 (снизу горловины); пробки 23 + кольца 24 (задний торец горловины, ±60°)
    for pn, u, y, a, r, L in (("07030-01030", 0.152, 0.1200, Vector((0, 1, 0)), 0.0060, 0.024),):
        bm = bmesh.new(); HF._rev(bm, P(u, y, 0.0), a, [(0.0, -0.010), (0.0044, -0.010), (0.0044, 0.0), (0.0062, 0.0), (0.0062, 0.0060), (0.0040, 0.0070), (0.0040, 0.0100), (0.0064, 0.0120), (0.0078, 0.0140),
                                                              (0.0078, 0.0220), (0.0060, L), (0.0, L)], 24); put("damper_breather", pn, bm, "zinc")
    bm = bmesh.new(); HF._rev(bm, P(0.0983, R_WIN[0][0], 0.0), X, [(0.0, -0.0080), (0.0058, -0.0080), (0.0058, 0.0), (0.0130, 0.0), (0.0130, 0.0150), (0.0100, 0.0160), (0.0100, 0.0200), (0.0170, 0.0220), (0.0190, 0.0260),
                                                                   (0.0190, 0.0480), (0.0160, 0.0540), (0.0090, 0.0560), (0.0090, 0.0620), (0.0, 0.0620)], 40); put("damper_breather", "07030-00252", bm, "zinc")
    import hd785_fastener as FST
    for tag, pn, opn, c, a, d, t in ([("damper_plug", "07040-11209", "07002-11223", P(0.152, -0.1200, 0.0), Vector((0, -1, 0)), 0.012, 0.009)]
                                     + [("damper_plug", "07040-10807", "07002-10823", P(0.1650, *_polar(0.1133, s * math.pi / 3)), X, 0.008, 0.007) for s in (1, -1)]):
        bm = bmesh.new(); HF._tube(bm, c, a, d / 2 + 0.0004, d / 2 + 0.0024, 0.0019, 32)
        put("damper_oring", opn, bm, "rubber", RB)
        bm = bmesh.new(); FST.bolt(bm, c + a * 0.0020, a, d, 0.012 if d > 0.01 else 0.010, conv=HF._bl); put(tag, pn, bm, "zinc", smooth=False)
    return out


def _rib(bm, a):
    """Ребро толщиной 14 мм между горловиной и задней стенкой крышки, срез от R 0,154 у стенки к верху горловины."""
    c, s = math.cos(a), math.sin(a); t = (-s, c)
    pr = [(0.112, 0.094), (0.156, 0.094), (0.152, 0.099), (0.128, 0.130), (0.1175, 0.158), (0.112, 0.158)]
    f = lambda q, r: (r * c + q * t[0], r * s + q * t[1])
    A = [bm.verts.new(HF._bl(P(u, *f(-0.007, r)))) for r, u in pr]; B = [bm.verts.new(HF._bl(P(u, *f(0.007, r)))) for r, u in pr]
    bm.faces.new(A[::-1]); bm.faces.new(B)
    for i in range(len(pr)):
        j = (i + 1) % len(pr); bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _spline(r0, r1, n):
    """Контур шлицев: n трапециевидных зубьев r0…r1 (ОЦЕНКА числа; на разрезе видны впадины x 545…740)."""
    q = []
    for k in range(n):
        for da, r in ((-0.30, r0), (-0.19, r1), (0.19, r1), (0.30, r0)):
            a = 2 * math.pi * (k + da) / n; q.append((r * math.sin(a), r * math.cos(a)))
    return q


def _bearing(put, u0, nb=11, rb=0.0135):
    """6219: внутреннее и наружное кольца с желобами, шарики, защитные шайбы — одна деталь каталога."""
    rm = (R_BRG_O + R_BRG_I) / 2; w = 0.0318; c = w / 2; rg = rb * 1.03
    ri, ro = R_BRG_I + 0.0095, R_BRG_O - 0.0095
    ai = math.acos((rm - ri) / rg); n = 8
    gi = [(rm - rg * math.cos(ai - 2 * ai * i / n), c + rg * math.sin(ai - 2 * ai * i / n)) for i in range(n + 1)]
    go = [(rm + rg * math.cos(ai - 2 * ai * i / n), c - rg * math.sin(ai - 2 * ai * i / n)) for i in range(n + 1)]
    bm = bmesh.new()
    pi = [(R_BRG_I, 0.0), (R_BRG_I, w), (ri, w)] + gi + [(ri, 0.0)]
    po = [(R_BRG_O, 0.0), (ro, 0.0)] + [(r, t) for r, t in reversed([(r, w - t) for r, t in reversed(go)])] + [(ro, w), (R_BRG_O, w)]
    HF._rev(bm, P(u0), X, pi + [pi[0]], 72); HF._rev(bm, P(u0), X, po + [po[0]], 72)
    for k in range(nb):
        y, z = _polar(rm, 2 * math.pi * k / nb); m = 10
        HF._rev(bm, P(u0 + c, y, z), X, [(rb * 0.99 * math.sin(math.pi * i / m), -rb * 0.99 * math.cos(math.pi * i / m)) for i in range(m + 1)], 20)
    put("damper_bearing", "561-01-71640", bm, "steel_light")


def _seal(put, pn, u0, u1, ri, ro, s):
    """Манжета: стальной каркас в резине, рабочая кромка на валу, пружина."""
    w = u1 - u0
    pr = [(ro, 0.0), (ro, w), (ro - 0.003, w), (ro - 0.003, 0.0035), (ri + 0.0042, 0.0035), (ri + 0.0042, 0.45 * w), (ri + 0.0050, 0.75 * w), (ri + 0.0032, 0.80 * w), (ri + 0.0001, 0.62 * w), (ri + 0.0016, 0.30 * w), (ri + 0.0016, 0.0)]
    bm = bmesh.new(); HF._rev(bm, P(u0), X, pr + [pr[0]], 96); put("damper_seal", pn, bm, "rubber", RB)


def _snap(bm, u0, u1, r0, r1, gap):
    """Стопорное кольцо с разрезом gap (рад) и ушками-отверстиями не показаны (ОЦЕНКА формы ушек)."""
    n = 60; q = [(r1 * math.sin(gap / 2 + (2 * math.pi - gap) * i / n), r1 * math.cos(gap / 2 + (2 * math.pi - gap) * i / n)) for i in range(n + 1)]
    q += [(r0 * math.sin(gap / 2 + (2 * math.pi - gap) * i / n), r0 * math.cos(gap / 2 + (2 * math.pi - gap) * i / n)) for i in range(n, -1, -1)]
    _prism(bm, q, u0, u1)
