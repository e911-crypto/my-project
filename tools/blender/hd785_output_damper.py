"""Демпфер «Выходной вал» HD785-7 (модуль hd785_output_damper.py; не путать с hd785_damper.py — гаситель крутильных колебаний A2330 на носке коленвала) — каталог B0000-015002 «Engine Related Parts (Damper)» (рис. 154), сборка 561-01-74008.

Назначение (Shop Manual SRU05908-00, раздел 10, стр. 4): установлен у маховика двигателя, гасит крутильные колебания от
неравномерности крутящего момента; передаёт момент маховик → фланцы 8 → наружный корпус 5 → резиновые прокладки 6, 7 →
внутренний корпус 1 (крестовина) → вал 12 → выходной фланец → передний ведущий вал F3210.
Таблица размеров и источники — docs/measure/damper_B0000-015002.md (разрез 9JY03180, 1035 пкс/м; вид Z; каталог).

Система координат — модуль двигателя в координатах Blender (как hd785_flywheel / hd785_housing): x — ось коленвала назад,
y — поперёк, z — вверх. u = x − X_R (задняя плоскость картера маховика 6219-21-4210).
Крепёж (момент по [Z]): болты 32 М12 крышки к картеру маховика 98–123 Нм; болты 28 М8 крышек окон 14,7–34 Нм; болты 10 М14
157–196 Нм; пробки 14,7–19,6 Нм; сапуны 2,9–5,9 / 5,9–11,8 Нм. Размещение болтов 10 / 30 по фланцам — ОЦЕНКА (каталог даёт
только количество: 24 и 12).
Если ослабнут болты 32 — крышка с подшипниками смещается относительно картера, вал бьёт, текут уплотнения 15/16; если
резиновые прокладки 6/7 сжаты ниже предела (81 / 67 мм при Lo 90 / 75) — растёт крутильная вибрация, удары в трансмиссии.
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
ST, RB = 7850.0, 1150.0
X = Vector((1, 0, 0))
X_R = HH.X_R                                  # u = 0: задняя плоскость картера маховика (т. «привалочная плоскость крышки 20»)
U_FW = HFW.XR + HFW.T_REAR - X_R              # задняя плоскость обода маховика (т. «задняя плоскость маховика», −0,063)
U_OUT = 0.322                                 # торец выходного фланца вала 12 (т. «вилка-фланец выхода»)
X_OUT = X_R + U_OUT                           # для переднего вала (hd785_shafts.Z_E)
R_BRG_O, R_BRG_I = 0.085, 0.0475              # подшипник 13: Ø170 × Ø95 (таблица мануала)
R_SEAL = 0.0575                               # шейка под уплотнение Ø115 (таблица мануала, п. 5)
R_BC32 = 0.335                                # болты 32 на фланце крышки (вид Z)
R_FW_B = HFW.R_RIM                            # болты к ободу маховика (резьбовые отверстия обода, hd785_flywheel)


def xu(u):
    return X_R + u


def P(u, y=0.0, z=0.0):
    return Vector((xu(u), y, z))


def _ring(bm, u0, u1, r0, r1, seg=64):
    HF._rev(bm, P(u0), X, [(r0, 0.0), (r1, 0.0), (r1, u1 - u0), (r0, u1 - u0)], seg)


def _polar(r, a):
    return r * math.cos(a), r * math.sin(a)          # (y, z) машинные: угол от верха (+y) к +z


def build_damper(coll, M):
    HW._fig(FIG)
    out = []

    def put(tag, pn, bm, mat="steel", rho=ST, smooth=True):
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth)
        HW._mark(o, tag, pn, HB._vol(o) * rho)
        out.append(o)
        return o

    # --- 20 крышка 561-01-71153: фланец на картере маховика, колокол, задняя стенка, горловина подшипников (т. «крышка 20»)
    bm = bmesh.new()
    prof = [(R_BRG_O, 0.271), (0.116, 0.271), (0.116, 0.106), (0.314, 0.106), (0.314, 0.024), (0.357, 0.024), (0.357, 0.0),
            (0.290, 0.0), (0.290, 0.092), (R_BRG_O, 0.092)]
    HF._rev(bm, P(0.0), X, [(r, u) for r, u in prof] + [prof[0]], 128)
    cov = put("damper_cover", "561-01-71153", bm)
    HF._drill(cov, [(P(0.024, *_polar(R_BC32, 2 * math.pi * (k + 0.5) / 16)), -X, 0.0066, 0.030) for k in range(16)]
              + [(P(0.05, -0.318, 0.0), Vector((0, 1, 0)), 0.008, 0.035)]                   # слив внизу (пробка 21); y — вверх
              + [(P(0.05, 0.0, s * 0.318), Vector((0, 0, -s)), 0.006, 0.035) for s in (1, -1)]  # пробки 23 по бокам
              + [(P(0.19, 0.120, 0.0), Vector((0, -1, 0)), 0.006, 0.045)])                   # сапун 18 сверху
    # болты 32 01010-81250 (М12×50) ×16 и шайбы 33 01643-31232 — на фланце крышки (резьба — в картере маховика, R 0,335)
    for k in range(16):
        y, z = _polar(R_BC32, 2 * math.pi * (k + 0.5) / 16)
        bm = bmesh.new(); HF._washer(bm, P(0.024, y, z), X, 0.012, 0.003); put("damper_washer", "01643-31232", bm)
        bm = bmesh.new(); HF._bolt(bm, P(0.027, y, z), X, 0.012, 0.050); put("damper_bolt", "01010-81250", bm, smooth=False)
    # --- 8 фланцы 561-01-62161 ×2: передний на ободе маховика, задний — на наружном корпусе 5
    u_f1 = U_FW
    bm = bmesh.new(); _ring(bm, u_f1, u_f1 + 0.010, 0.102, 0.260, 96); fl1 = put("damper_flange", "561-01-62161", bm)
    U_BODY0, U_BODY1 = u_f1 + 0.010, 0.058
    bm = bmesh.new(); _ring(bm, U_BODY1, U_BODY1 + 0.017, 0.105, 0.240, 96); fl2 = put("damper_flange", "561-01-62161", bm)
    # --- 5 наружный корпус 561-01-72140: обечайка R 0,200…0,222 и 4 упора между гнёздами прокладок
    bm = bmesh.new(); _ring(bm, U_BODY0, U_BODY1, 0.200, 0.222, 96)
    body = put("damper_body_outer", "561-01-72140", bm)
    _union(body, [_bm(lambda b, k=k: _box_rot(b, math.pi / 2 * k, 0.150, 0.2015, 0.020, -0.045, 0.045)) for k in range(4)])   # упоры (ОЦЕНКА ширины)
    # --- 1 внутренний корпус 561-01-72651 (крестовина): ступица на валу и 4 луча между упорами
    bm = bmesh.new(); _ring(bm, -0.050, 0.050, R_BRG_I, 0.100, 96)
    inner = put("damper_body_inner", "561-01-72651", bm)
    _union(inner, [_bm(lambda b, k=k: _box_rot(b, math.pi / 4 + math.pi / 2 * k, 0.0985, 0.195, 0.030, -0.045, 0.045)) for k in range(4)])   # лучи (ОЦЕНКА ширины)
    # --- 6 / 7 резиновые прокладки 561-01-62410 ×4 (Ø90), 561-01-72420 ×4 (Ø75): цилиндры с осью вдоль вала (разрез 9JY03180,
    #     вид со стороны маховика), по одной с каждой стороны луча; центр — R 0,152, середина зазора луч — упор (ОЦЕНКА положения)
    for k in range(4):
        for side, (pn, d) in ((+1, ("561-01-62410", 0.090)), (-1, ("561-01-72420", 0.075))):
            a_arm = math.pi / 4 + math.pi / 2 * k
            a_mid = a_arm - side * math.radians(23.5)
            y, z = _polar(0.152, a_mid)
            bm = bmesh.new(); HF._rev(bm, Vector((xu(-0.045), y, z)), X, [(0.0, 0.0), (d / 2, 0.0), (d / 2, 0.090), (0.0, 0.090)], 40)
            put("damper_rubber", pn, bm, "rubber", RB)
    # --- 12 вал 561-01-71140: шейка Ø95, шейка уплотнения Ø115, выходной фланец R 0,116 (под крестовину переднего вала)
    bm = bmesh.new()
    HF._rev(bm, P(-0.060), X, [(0.0, 0.0), (R_BRG_I, 0.0), (R_BRG_I, 0.255 + 0.060), (R_SEAL, 0.255 + 0.060), (R_SEAL, 0.285 + 0.060),
                                (0.116, 0.285 + 0.060), (0.116, U_OUT + 0.060), (0.0, U_OUT + 0.060)], 64)
    put("damper_shaft", "561-01-71140", bm)
    # --- 13 подшипники 561-01-71640 ×2, 14 распорная втулка 427-12-11262, 2 втулка 427-12-11223
    for u0 in (0.101, 0.193):
        bm = bmesh.new(); _ring(bm, u0, u0 + 0.034, R_BRG_I, R_BRG_O, 64); put("damper_bearing", "561-01-71640", bm, "steel_light")
    bm = bmesh.new(); _ring(bm, 0.135, 0.193, R_BRG_I, 0.060); put("damper_spacer", "427-12-11262", bm)
    bm = bmesh.new(); _ring(bm, 0.050, 0.101, R_BRG_I, 0.060); put("damper_spacer", "427-12-11223", bm)
    # --- 15, 16 уплотнения 427-12-11343 (у выхода, по шейке Ø115), 427-12-11353 (внутри, у задней стенки)
    bm = bmesh.new(); _ring(bm, 0.255, 0.271, R_SEAL, R_BRG_O); put("damper_seal", "427-12-11343", bm, "rubber", RB)
    bm = bmesh.new(); _ring(bm, 0.092, 0.101, 0.060, R_BRG_O); put("damper_seal", "427-12-11353", bm, "rubber", RB)
    # --- 17 кольцо 04071-00170 (в расточке Ø170), 19 кольцо 04064-09530 (на валу Ø95) — за задним подшипником
    bm = bmesh.new(); _ring(bm, 0.227, 0.231, 0.075, R_BRG_O); put("damper_snap", "04071-00170", bm)
    bm = bmesh.new(); _ring(bm, 0.227, 0.231, R_BRG_I, 0.053); put("damper_snap", "04064-09530", bm)
    # --- 3 крышка 561-01-71370 и 4 кольцо 04065-01030 — на переднем торце ступицы
    bm = bmesh.new(); _ring(bm, -0.058, -0.050, R_BRG_I, 0.095); put("damper_cap", "561-01-71370", bm)
    bm = bmesh.new(); _ring(bm, -0.060, -0.058, R_BRG_I, 0.052); put("damper_snap", "04065-01030", bm)
    # --- 9 штифты 04020-00820 ×4: по 2 на фланец (фланец 1 — в обод маховика, фланец 2 — в наружный корпус)
    dowels = [(u_f1 + 0.004, u_f1 + 0.016, 0.211, 0.0), (u_f1 + 0.004, u_f1 + 0.016, 0.211, math.pi),
              (U_BODY1 - 0.006, U_BODY1 + 0.006, 0.211, math.pi / 2), (U_BODY1 - 0.006, U_BODY1 + 0.006, 0.211, 1.5 * math.pi)]
    for k, (u0, u1, r, ang) in enumerate(dowels):
        y, z = _polar(r, ang)
        bm = bmesh.new(); HF._rev(bm, P(u0, y, z), X, [(0.0, 0.0), (0.004, 0.0), (0.004, u1 - u0), (0.0, u1 - u0)], 12)
        put("damper_dowel", "04020-00820", bm)
    # --- болты 30 01010-61240 (М12) ×12 + шайбы 31 и 10 01010-61435 (М14) ×12 — фланец 1 к ободу маховика (R обода 0,2475)
    #     болты 10 ×12 — фланец 2 к наружному корпусу (R 0,211); шайбы 11 01643-31445
    for k in range(24):
        y, z = _polar(R_FW_B, 2 * math.pi * k / 24)
        pn, d, wpn = ("01010-61240", 0.012, "01643-31232") if k % 2 == 0 else ("01010-61435", 0.014, "01643-31445")
        bm = bmesh.new(); HF._washer(bm, P(u_f1 + 0.010, y, z), X, d, 0.003); put("damper_washer", wpn, bm)
        bm = bmesh.new(); HF._bolt(bm, P(u_f1 + 0.013, y, z), X, d, 0.035); put("damper_bolt", pn, bm, smooth=False)
    for k in range(12):
        y, z = _polar(0.211, 2 * math.pi * (k + 0.5) / 12)
        bm = bmesh.new(); HF._washer(bm, P(U_BODY1 + 0.017, y, z), X, 0.014, 0.003); put("damper_washer", "01643-31445", bm)
        bm = bmesh.new(); HF._bolt(bm, P(U_BODY1 + 0.020, y, z), X, 0.014, 0.035); put("damper_bolt", "01010-61435", bm, smooth=False)
    wall_h = []
    # --- 26 крышка 561-01-71250 (верх) и 27 крышки 561-01-71240 ×17 — окна задней стенки крышки 20 (вид Z), болты 28 ×54 + шайбы 29
    for k in range(18):
        a = 2 * math.pi * k / 18                  # от верха (+y); k = 0 — верхняя крышка 26
        c, s = math.cos(a), math.sin(a)
        bm = bmesh.new(); _plate(bm, a, 0.171, 0.295, 0.028, 0.106, 0.112)
        wc = put("damper_window_cover", "561-01-71250" if k == 0 else "561-01-71240", bm, smooth=False)
        wh = []
        for (r, dt) in ((0.180, 0.0), (0.284, -0.018), (0.284, 0.018)):
            y, z = r * c - dt * s, r * s + dt * c
            wh.append((P(0.1125, y, z), -X, 0.0045, 0.008)); wall_h.append((P(0.106, y, z), -X, 0.0034, 0.012))
            bm = bmesh.new(); HF._washer(bm, P(0.112, y, z), X, 0.008, 0.002); put("damper_washer", "01643-30823", bm)
            bm = bmesh.new(); HF._bolt(bm, P(0.114, y, z), X, 0.008, 0.016); put("damper_bolt", "01010-80816", bm, smooth=False)
        HF._drill(wc, wh)
    # --- сапуны 18 07030-01030 (горловина сверху), 25 07030-00252 (на крышке 26)
    bm = bmesh.new(); HF._rev(bm, P(0.19, 0.116, 0.0), Vector((0, 1, 0)), [(0.0, 0.0), (0.012, 0.0), (0.012, 0.022), (0.0, 0.022)], 16)
    put("damper_breather", "07030-01030", bm)
    y, z = _polar(0.233, 0.0)
    bm = bmesh.new(); HF._rev(bm, P(0.112, y, z), X, [(0.0, 0.0), (0.009, 0.0), (0.009, 0.016), (0.0, 0.016)], 16)
    put("damper_breather", "07030-00252", bm)
    # --- 21 пробка 07040-11209 + 22 O-ring 07002-11223 (слив внизу колокола); 23 пробки 07040-10807 ×2 + 24 O-ring 07002-10823 ×2
    bm = bmesh.new(); HF._rev(bm, P(0.05, -0.314, 0.0), Vector((0, -1, 0)), [(0.0, 0.0), (0.016, 0.0), (0.016, 0.0025), (0.0, 0.0025)], 24)
    put("damper_oring", "07002-11223", bm, "rubber", RB)
    bm = bmesh.new(); HF._rev(bm, P(0.05, -0.3165, 0.0), Vector((0, -1, 0)), [(0.0, 0.0), (0.014, 0.0), (0.014, 0.012), (0.0, 0.012)], 6)
    put("damper_plug", "07040-11209", bm, smooth=False)
    for s in (1, -1):
        bm = bmesh.new(); HF._rev(bm, P(0.05, 0.0, s * 0.314), Vector((0, 0, s)), [(0.0, 0.0), (0.012, 0.0), (0.012, 0.0025), (0.0, 0.0025)], 24)
        put("damper_oring", "07002-10823", bm, "rubber", RB)
        bm = bmesh.new(); HF._rev(bm, P(0.05, 0.0, s * 0.3165), Vector((0, 0, s)), [(0.0, 0.0), (0.010, 0.0), (0.010, 0.010), (0.0, 0.010)], 6)
        put("damper_plug", "07040-10807", bm, smooth=False)
    # отверстия под крепёж: фланец 1 — 24 (болты 30 и 10 к ободу маховика) + 2 штифта; фланец 2 — 12 болтов 10 + 2 штифта;
    # наружный корпус — 12 резьбовых (болты 10) + 4 под штифты; задняя стенка крышки 20 — 54 резьбовых М8 (болты 28)
    dw = lambda d: (P(d[0], *_polar(d[2], d[3])), X, 0.0041, d[1] - d[0])
    HF._drill(fl1, [(P(u_f1 + 0.0105, *_polar(R_FW_B, 2 * math.pi * k / 24)), -X, 0.0075, 0.012) for k in range(24)] + [dw(d) for d in dowels[:2]])
    HF._drill(fl2, [(P(U_BODY1 + 0.0175, *_polar(0.211, 2 * math.pi * (k + 0.5) / 12)), -X, 0.0075, 0.019) for k in range(12)] + [dw(d) for d in dowels[2:]])
    HF._drill(body, [(P(U_BODY1 + 0.0005, *_polar(0.211, 2 * math.pi * (k + 0.5) / 12)), -X, 0.006, 0.030) for k in range(12)] + [dw(d) for d in dowels])
    HF._drill(cov, wall_h)
    return out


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


def _box_rot(bm, a, r0, r1, w, u0, u1):
    """Брусок в радиальном направлении a: r0…r1 × ширина w × u0…u1."""
    c, s = math.cos(a), math.sin(a)
    t = (-s, c)
    pts = []
    for (r, q) in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)):
        pts.append((r * c + q * t[0], r * s + q * t[1]))
    vs0 = [bm.verts.new(HF._bl((xu(u0), y, z))) for y, z in pts]           # машинные координаты → Blender (как HF._rev)
    vs1 = [bm.verts.new(HF._bl((xu(u1), y, z))) for y, z in pts]
    bm.faces.new(vs0[::-1])
    bm.faces.new(vs1)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))


def _plate(bm, a, r0, r1, half_w, u0, u1):
    _box_rot(bm, a, r0, r1, 2 * half_w, u0, u1)
