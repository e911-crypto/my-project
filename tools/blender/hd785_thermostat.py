"""Термостаты и корпус термостатов SAA12V140E-3 (HD785-7), каталог A1730-001001 (рис. 101).

Место (пересмотр 20.12.2026, docs/measure/thermostat_A1730.md «Пересмотр места»): корпус 6219-11-6110 стоит на ПЕРЕДНЕМ торце блока
в развале, над картером шестерён — на его наружный торец крепится кронштейн-вал 6215-61-3610 привода вентилятора (рис. 114, 7 болтов
01010-81240); вентилятор и натяжной шкив — спереди (рис. 116, фото двигателя, мануал SRU05949 разд. 50 стр. 22 и 33). 19.12 корпус стоял
на заднем торце — ошибка: там окно блока под выход воды к перепускной трубе 6219-61-7420 (рис. 107; рис. 108 — та же труба другой
серии крепится к окну блока 6 болтами). На окне заднего торца — плита-переходник с площадкой трубы 14 (штрих на рис. 107, номер в
группах каталога не найден — ОЦЕНКА формы и номера).

Площадка переднего торца развала (рис. 101: штриховая площадка «Cylinder Block» под прокладку 12) в модели блока отсутствовала (блок
спереди кончался на y 0,461) — добавляется к блоку объединением (patch_block_front), размеры — ОЦЕНКА.

Система корпуса (мм): a — вперёд от переднего торца блока (x −0,6365), b — поперёк двигателя (+ к левому ряду), c — вверх от y 0,465.
Система плиты-переходника: a — назад от заднего торца блока (x +0,6365), b — та же, c — вверх от y 0,360.
Работа: вода из блока → нижняя камера → стояки → камера под термостатами. Термостаты закрыты: вода уходит через окно задней плиты в
трубу 14 на всасывание насоса (малый круг). Открыты: через термостаты в кожух 9 и трубы отвода к радиатору.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402

FIG = "A1730-001001"
RHO_ST, RHO_CI, RHO_RB, RHO_CU = 7850.0, 7200.0, 1200.0, 8900.0
X_F = -HB.X_HALF                                  # передний торец блока
Y0 = 0.465                                        # низ корпуса: над картером шестерён и передней крышкой (верх y 0,463) — ОЦЕНКА
Y0R = 0.360                                       # задний торец: окно блока под плиту-переходник (верх картера маховика 0,362)
L_B, L_A, L_C = 205.0, 173.0, 188.0               # [Т1] корпус 410 × 172 × 188
G_B, G_C = 174.5, (9.0, 72.0)                     # [Т2] прокладка 12: 349 × 63 (длина 13,75 дюйма — komatsu.com 6215-11-6810)
BOLT10 = [(b, c) for c in (16.0, 62.0) for b in (-150.0, -75.0, 0.0, 75.0, 150.0)] + [(-166.0, 39.0), (166.0, 39.0)]   # [Т3] 12 болтов M12 × 120
A_SEAT = 87.0                                     # ось ряда термостатов по a
B_TH = (-130.0, -52.0, 26.0)                      # [Т4] оси термостатов (шаг 78)
END4 = [(65.0, 80.0), (109.0, 80.0), (65.0, 140.0), (109.0, 140.0)]                         # торец b −L_B: пробки 14 × 2, пробка 16, ниппель 17 (a, c) — рис. 101
RISERS = [(-112.0, 22.0), (-37.0, 22.0), (37.0, 22.0), (112.0, 22.0)]                        # стояки между болтами 10: (центр b, полуширина)
BOLT1 = [(30.0, 196.0), (144.0, 196.0)]           # болты 1 (a, b) у левого конца
BOLT6 = [(51.0, 200.0), (123.0, 200.0), (87.0, 252.0)]   # болты 6 плиты 4 (a, c)
C_CASE = (189.0, 259.0)                           # [Т7] кожух 9 по высоте
WINDOWS = (-130.0, -95.0, -60.0, -25.0, 10.0, 45.0, 125.0)   # окна воды Ø27 в торце блока по b (ряд на c 40,5) — ОЦЕНКА формы окна
# ---- кронштейн вентилятора (рис. 114) на наружном торце корпуса (a = L_A)
FAN_C = -32.0                                     # ось вентилятора y 0,433: фото side_filters (низ ремней на коленвале 2,58 R шкива от оси), fan_drive_A5060.md; было 520 по длине ремня — ошибка
BR15 = [(-130.0, 172.0), (-65.0, 172.0), (0.0, 172.0), (65.0, 172.0), (130.0, 172.0), (-112.0, 88.0), (112.0, 88.0)]   # болты 15 (b, c) — ОЦЕНКА
# ---- площадка развала блока под прокладку 12 (рис. 101, штрих): a −36…0 (x −0,6365…−0,6005; торцы головок −0,596 / −0,543)
WALL_A, WALL_B, WALL_C = (-36.0, 0.0), 190.0, (-12.0, 85.0)
# ---- плита-переходник на заднем торце (штрих рис. 107): за прокладкой 1,5, толщина 25; площадка трубы 14 — на задней грани
RP_A, RP_B, RP_C = (1.5, 46.5), 184.0, (5.0, 160.0)          # толщина 45: канал 16 со стороны блока, цековки 13 сзади; резьба болтов 16 — 36
PAD = (75.0, 105.0)                               # центр площадки трубы 14 (b, c от y 0,360): болты 16 на b 35 / 115 — между болтами плиты
                                                  # (b 0 / 75 / 150) на ≥ 35 мм; фланец 100 × 100 — c 55…155; болты 16 M12 × 50: 14,5 + 35,5 в плите
PAD_B = [(PAD[0] + sb * 40.0, PAD[1] + sc * 40.0) for sb in (1, -1) for sc in (1, -1)]     # болты 16 (b, c)
RP_CHAN = ((-145.0, 140.0), (26.0, 52.0))          # канал плиты над окнами блока (b, c), глубина 16 — ниже отверстий болтов ряда c 62 (55,4)
RP_RISE = ((45.0, 65.0), (40.0, 90.0))             # подвод из канала к порту трубы 14 — между болтами (0, 62) и (75, 62)
RP_CB = (12.5, 13.0)                               # цековки под головки болтов плиты (R, глубина): болты под фланцем трубы 14


def _frame(front=True):
    P = HPI.PF.__new__(HPI.PF)
    if front:
        P.O = np.array([X_F, 0.0, Y0]); P.U = Vector((-1, 0, 0))
    else:
        P.O = np.array([HB.X_HALF, 0.0, Y0R]); P.U = Vector((1, 0, 0))
    P.V = Vector((0, -1, 0)); P.W = Vector((0, 0, 1))
    P.E = np.array([P.U, P.V, P.W]).T; P.rot = 0.0
    return P


def fan_mount():
    """Ось вентилятора и центры болтов 15 на наружном торце корпуса (машинные м): (точка оси на торце, [(x, y, z)])."""
    x = X_F - L_A / 1000.0
    return Vector((x, Y0 + FAN_C / 1000.0, 0.0)), [Vector((x, Y0 + c / 1000.0, b / 1000.0)) for b, c in BR15]


def pad_machine():
    """Центр площадки трубы 14 (машинные x, y, z) — задняя грань плиты-переходника, нормаль +x; болты 16 (z, y)."""
    return Vector((HB.X_HALF + RP_A[1] / 1000.0, Y0R + PAD[1] / 1000.0, PAD[0] / 1000.0)), [(b / 1000.0, Y0R + c / 1000.0) for b, c in PAD_B]


def block_holes():
    """Резьба болтов плиты-переходника и окна воды на ЗАДНЕМ торце блока (машинные): (точка, ось внутрь, r, глубина).
    Передние отверстия (болты 10 корпуса термостатов) сверлятся в площадке развала после её объединения с блоком: patch_block_front."""
    fw = Vector((-1, 0, 0)); x = HB.X_HALF
    out = [(Vector((x, Y0R + c / 1000.0, b / 1000.0)), fw, 0.0051, 0.026) for b, c in BOLT10]
    out += [(Vector((x, Y0R + 0.0405, b / 1000.0)), fw, 0.0135, 0.030) for b in WINDOWS]
    return out


def front_holes():
    fw = Vector((1, 0, 0))
    out = [(Vector((X_F, Y0 + c / 1000.0, b / 1000.0)), fw, 0.0051, 0.026) for b, c in BOLT10]
    out += [(Vector((X_F, Y0 + 0.0405, b / 1000.0)), fw, 0.0135, 0.025) for b in WINDOWS]   # окна — глухие 25 мм: канал к рубашке не смоделирован (ОЦЕНКА)
    return out


def wall_f(Q):
    """Площадка развала (часть блока) в системе корпуса, мм."""
    return SD.box(Q, ((WALL_A[0] + WALL_A[1]) / 2, 0.0, (WALL_C[0] + WALL_C[1]) / 2), ((WALL_A[1] - WALL_A[0]) / 2, WALL_B, (WALL_C[1] - WALL_C[0]) / 2), 3.0)


def patch_block_front(o):
    """Объединить площадку развала с блоком (EXACT) и просверлить отверстия болтов 10 и окна; объём до / после — для проверки."""
    import bpy
    import hd785_frame as HF
    P = _frame(True)
    v0 = HB._vol(o)
    bm = P.mesh((WALL_A[0] - 4, -WALL_B - 4, WALL_C[0] - 4), (WALL_A[1] + 1, WALL_B + 4, WALL_C[1] + 4), 1.5, wall_f)
    me = bpy.data.meshes.new("wall"); bm.to_mesh(me); bm.free()
    t = bpy.data.objects.new("wall", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("wall", "BOOLEAN"); m.operation = "UNION"; m.solver = "EXACT"; m.object = t
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    v1 = HB._vol(o)
    rho = o["mass"] / v0 if o.get("mass") else 7200.0
    HF._drill(o, front_holes())
    v2 = HB._vol(o); o["mass"] = float(v2 * rho); o["front_wall"] = 1
    return v0, v1, v2


def housing_f(Q):
    a, b, c = Q[:, 0], Q[:, 1], Q[:, 2]
    d = SD.box(Q, (87.0, 0.0, 94.0), (86.0, L_B, 94.0), 6.0)                                    # один короб 410 × 172 × 188 (рис. 101)
    d = np.maximum(d, 1.0 - a)
    cav = [SD.box(Q, (35.0, -35.0, 40.5), (36.0, 115.0, 14.5), 3.0), SD.box(Q, (35.0, 125.0, 40.5), (36.0, 25.0, 14.5), 3.0),
           SD.box(Q, (87.0, 0.0, 128.0), (70.0, 185.0, 30.0), 8.0), SD.box(Q, (87.0, 145.0, 175.0), (11.0, 25.0, 20.0), 10.0)]
    cav += [SD.box(Q, (45.0, rb, 75.0), (25.0, hw, 35.0), 4.0) for rb, hw in RISERS]
    for bk in B_TH:
        cav += [HPI._cy(Q, 2, (A_SEAT, bk, 0), 32.5, 150.0, L_C + 2.0), HPI._cy(Q, 2, (A_SEAT, bk, 0), 36.0, 184.0, L_C + 2.0)]
    cav += [HPI._cy(Q, 1, (ea, 0, ec), 6.0, -L_B - 2.0, -183.0) for ea, ec in END4]
    cav += [HPI._cy(Q, 1, (pa, 0, 174.0), 3.0, -L_B - 2.0, -190.0) for pa in (65.0, 109.0)]       # пробки 13 — два отверстия над бобышкой (рис. 101)
    cav += [HPI._cy(Q, 0, (0, bb, cc), 6.6, -1.0, 98.0) for bb, cc in BOLT10]
    cav += [HPI._cy(Q, 0, (0, bb, cc), 15.0, 96.0, L_A + 2.0) for bb, cc in BOLT10]            # карманы под головки болтов 10 (на рис. 101 — литые ниши, форма ниш — ОЦЕНКА)
    cav += [HPI._cy(Q, 2, (ba, bb, 0), 4.3, 144.0, L_C + 2.0) for ba, bb in BOLT1]
    cav += [HPI._cy(Q, 0, (0, bb, cc), 5.1, L_A - 30.0, L_A + 2.0) for bb, cc in BR15]           # резьба M12 болтов 15 кронштейна вентилятора
    return SD.smax(d, -np.min(cav, 0), 0.5)


def case_f(Q):
    a, b, c = Q[:, 0], Q[:, 1], Q[:, 2]
    d = SD.box(Q, (87.0, 0.0, 224.0), (75.0, L_B, 35.0), 8.0)
    for bo in (-91.0, 30.0):
        d = np.minimum(d, SD.box(Q, (A_SEAT, bo, 262.0), (45.0, 45.0, 6.0), 3.0))               # фланцы отвода 90 × 90
    d = np.maximum(d, C_CASE[0] - c)
    cav = [SD.box(Q, (87.0, 0.0, 216.0), (63.0, 185.0, 30.0), 6.0), HPI._cy(Q, 1, (87.0, 0, 220.0), 20.0, -L_B - 2.0, -180.0)]
    cav += [HPI._cy(Q, 2, (A_SEAT, bo, 0), 30.0, 240.0, 270.0) for bo in (-91.0, 30.0)]
    cav += [HPI._cy(Q, 2, (A_SEAT + sa * 34.0, bo + sb * 34.0, 0), 4.3, 250.0, 270.0) for bo in (-91.0, 30.0) for sa in (1, -1) for sb in (1, -1)]
    cav += [HPI._cy(Q, 2, (ba, bb, 0), 5.5, 180.0, 262.0) for ba, bb in BOLT1]
    cav += [HPI._cy(Q, 1, (ba, 0, bc), 4.3, -L_B - 2.0, -188.0) for ba, bc in BOLT6]
    cav += [HPI._cy(Q, 2, (30.0, 150.0, 0), 3.4, 245.0, 262.0)]
    return SD.smax(d, -np.min(cav, 0), 0.5)


def rear_plate_f(Q):
    """Плита-переходник (система задней плиты): короб, канал над окнами блока, порт трубы 14, отверстия и цековки болтов."""
    d = SD.box(Q, ((RP_A[0] + RP_A[1]) / 2, 0.0, (RP_C[0] + RP_C[1]) / 2), ((RP_A[1] - RP_A[0]) / 2, RP_B, (RP_C[1] - RP_C[0]) / 2), 4.0)
    (b0, b1), (c0, c1) = RP_CHAN
    cav = [SD.box(Q, (RP_A[0] + 7.5, (b0 + b1) / 2, (c0 + c1) / 2), (8.5, (b1 - b0) / 2, (c1 - c0) / 2), 3.0),
           SD.box(Q, (RP_A[0] + 9.0, (RP_RISE[0][0] + RP_RISE[0][1]) / 2, (RP_RISE[1][0] + RP_RISE[1][1]) / 2),
                  (8.0, (RP_RISE[0][1] - RP_RISE[0][0]) / 2, (RP_RISE[1][1] - RP_RISE[1][0]) / 2), 3.0),
           HPI._cy(Q, 0, (0, PAD[0], PAD[1]), 23.0, RP_A[0] + 10.0, RP_A[1] + 2.0)]                # порт трубы 14 из подвода
    cav += [HPI._cy(Q, 0, (0, bb, cc), 6.6, RP_A[0] - 1.0, RP_A[1] + 2.0) for bb, cc in BOLT10]
    cav += [HPI._cy(Q, 0, (0, bb, cc), RP_CB[0], RP_A[1] - RP_CB[1], RP_A[1] + 2.0) for bb, cc in BOLT10]
    cav += [HPI._cy(Q, 0, (0, bb, cc), 5.1, RP_A[1] - 37.0, RP_A[1] + 2.0) for bb, cc in PAD_B]   # резьба M12 болтов 16 трубы 14 (37 мм)
    return SD.smax(d, -np.min(cav, 0), 0.5)


def env_m(P):
    """Поле формы узла (машинные мм) для монтажного листа: площадка развала, корпус с кожухом и фланцами, торцевые пробки и датчик,
    болты 15 кронштейна; сзади — плита-переходник и фланец трубы 14."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    xf, xr = X_F * 1e3, HB.X_HALF * 1e3
    bx = lambda lo, hi, r=3.0: SD.box(P, (np.array(lo) + np.array(hi)) / 2, (np.array(hi) - np.array(lo)) / 2, r)
    y0, y0r = Y0 * 1e3, Y0R * 1e3
    d = bx((xf - L_A, y0, -L_B), (xf, y0 + L_C, L_B), 6.0)                                         # корпус 8
    d = np.minimum(d, bx((xf - 162.0, y0 + C_CASE[0], -L_B), (xf - 12.0, y0 + C_CASE[1], L_B), 8.0))   # кожух 9
    for bo in (-91.0, 30.0):
        d = np.minimum(d, bx((xf - A_SEAT - 45.0, y0 + 256.0, bo - 45.0), (xf - A_SEAT + 45.0, y0 + 268.0, bo + 45.0)))
    d = np.minimum(d, bx((xf - 133.0, y0 + 191.0, -L_B - 9.0), (xf - 41.0, y0 + 259.0, -L_B)))      # плита 4 на торце кожуха
    d = np.minimum(d, bx((xf - 125.0, y0 + 60.0, -L_B - 45.0), (xf - 50.0, y0 + 160.0, -L_B)))      # пробки 14 / 16, ниппель 17, датчик 19
    d = np.minimum(d, bx((xf, y0 + WALL_C[0], -WALL_B), (xf - WALL_A[0], y0 + WALL_C[1], WALL_B)))   # площадка развала (часть блока): x −636,5…−600,5
    for bb, cc in BR15:                                                                            # головки болтов 15 (кронштейн — в модуле привода)
        d = np.minimum(d, HPI._cy(P, 0, (0.0, y0 + cc, bb), 9.0, xf - L_A - 34.0, xf - L_A - 25.0))
    d = np.minimum(d, bx((xr + RP_A[0] - 1.5, y0r + RP_C[0], -RP_B), (xr + RP_A[1], y0r + RP_C[1], RP_B), 4.0))   # плита-переходник
    d = np.minimum(d, bx((xr + RP_A[1], y0r + PAD[1] - 50.0, PAD[0] - 50.0), (xr + RP_A[1] + 13.0, y0r + PAD[1] + 50.0, PAD[0] + 50.0)))   # фланец трубы 14
    return d


def draw_spec(side=1):
    return {"title": "Корпус термостатов A1730-001001 — ПЕРЕДНИЙ торец блока; плита-переходник трубы 14 на заднем торце (ОЦЕНКА)",
            "zone": ((-900.0, 760.0), (300.0, 800.0), (-300.0, 300.0)),
            "env": env_m, "x_sec": -720.0, "front_right": True,
            "self": ("thermo_", "wcr_"),
            "contacts": {"cylinder_block": "площадка развала — часть блока; плита-переходник на заднем торце (стык)",
                         "gearcase": "низ корпуса над картером шестерён (верх y 0,463)", "frontcover": "низ корпуса над передней крышкой (верх y 0,463)"},
            "moving": {"wp_tube14": "труба 14 пересобирается к площадке плиты-переходника", "wp_gasket15": "прокладка 15 — с трубой 14",
                       "wp_bolt16": "болты 16 — с трубой 14", "wp_tube18": "труба 18 пересобирается", "wp_coupling": "муфта 19 — с трубой 14"}}


def build(coll, M):
    P = _frame(True); HW._fig(FIG)
    U, V, W = P.U, P.V, P.W
    ob = lambda tag, pn, bm, mat="steel", rho=RHO_ST: HPI._obj(coll, M, "thermo_" + tag, pn, bm, mat, rho)
    circ = lambda c, r, n=28: [(c[0] + r * math.cos(-2 * math.pi * k / n + 0.07), c[1] + r * math.sin(-2 * math.pi * k / n + 0.07)) for k in range(n)]
    rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    # ---- прокладка 12, корпус 8, болты 10 с шайбами 11
    bm = bmesh.new()
    HPI._plate(bm, lambda t, x, y: P.p(t, x, y), 0.0, 1.0, rect(-G_B, G_B, G_C[0], G_C[1]),
               [rect(-150.0, 80.0, 26.0, 55.0)[::-1], rect(100.0, 150.0, 26.0, 55.0)[::-1]] + [(q, 6.6) for q in BOLT10])
    ob("gasket12", "6215-11-6810", bm, "rubber", RHO_RB)
    ob("housing", "6219-11-6110", P.mesh((0, -L_B - 1, -1), (L_A + 1, L_B + 1, L_C + 1), 1.2, housing_f), "steel", RHO_CI)
    for bb, cc in BOLT10:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(96.0, bb, cc), U, 0.0065, 0.0115, 0.0025); ob("washer11", "01643-31232", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, P.p(98.5, bb, cc), U, 0.012, 0.120); ob("bolt10", "01011-81220", bm, "zinc")
    # ---- термостаты 20 с уплотнениями 21, прокладка 3, кожух 9
    for bk in B_TH:
        C = P.p(A_SEAT, bk, 0)
        bm = bmesh.new()
        HPI._rev(bm, C, W, [(0, 150.0), (20.0, 150.0), (20.0, 152.0), (4.0, 152.0), (4.0, 160.0), (10.0, 160.0), (10.0, 181.0), (29.0, 184.0), (35.0, 184.0), (35.0, 187.4), (29.0, 187.4),
                            (24.0, 196.0), (22.0, 210.0), (8.0, 214.0), (0, 214.0)], 40)
        HPI._helix(bm, P.p(A_SEAT, bk, 154.0), W, 0.023, 0.0015, 0.027, 5.0)
        ob("thermostat", "600-421-6630", bm, "bronze", RHO_CU)
        bm = bmesh.new(); HPI._ring(bm, C, W, 29.5, 35.5, 187.5, 190.0, 0.4); ob("seal21", "6162-13-6440", bm, "rubber", RHO_RB)
    bm = bmesh.new()
    HPI._plate(bm, lambda t, x, y: P.p(x, y, t), 188.0, 189.0, rect(12.0, 162.0, -L_B, L_B),
               [circ((A_SEAT, bk), 36.5) for bk in B_TH] + [rect(76.0, 98.0, 120.0, 170.0)[::-1]] + [(q, 5.5) for q in BOLT1])
    ob("gasket3", "6215-11-6820", bm, "rubber", RHO_RB)
    ob("case", "6215-11-6120", P.mesh((11, -L_B - 1, C_CASE[0] - 1), (163, L_B + 1, 270), 1.2, case_f), "steel", RHO_CI)
    for ba, bb in BOLT1:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(ba, bb, C_CASE[1]), W, 0.0055, 0.010, 0.002); ob("washer2", "01643-31032", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, P.p(ba, bb, C_CASE[1] + 2.0), W, 0.010, 0.115); ob("bolt1", "01011-81015", bm, "zinc")
    bm = bmesh.new(); FST.hex_plug(bm, P.p(30.0, 150.0, 249.0), W, 0.0045, 0.016); ob("plug7", "02720-40204", bm, "zinc")
    # ---- плита 4 с прокладкой 5 и болтами 6 на торце кожуха (b −L_B)
    sq = rect(41.0, 133.0, 191.0, 259.0)
    bm = bmesh.new(); HPI._plate(bm, lambda t, x, y: P.p(x, t, y), -L_B - 1.0, -L_B, sq, [circ((87.0, 220.0), 20.0)] + [(q, 5.5) for q in BOLT6]); ob("gasket5", "6215-11-6831", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, lambda t, x, y: P.p(x, t, y), -L_B - 9.0, -L_B - 1.0, sq, [(q, 5.5) for q in BOLT6]); ob("plate4", "6215-11-6150", bm, "steel")
    for ba, bc in BOLT6:
        bm = bmesh.new(); FST.bolt(bm, P.p(ba, -L_B - 9.0, bc), -V, 0.010, 0.025); ob("bolt6", "01010-81025", bm, "zinc")
    # ---- торец b −L_B (рис. 101): пробки 13 × 2 сверху; на бобышке — пробки 14 × 2 с шайбами 15, пробка 16, ниппель 17 с шайбой 18 и датчик 19
    for pa in (65.0, 109.0):
        bm = bmesh.new(); FST.hex_plug(bm, P.p(pa, -L_B + 12.0, 174.0), -V, 0.0045, 0.016); ob("plug13", "07043-A0415", bm, "zinc")
    for ea, ec in END4[:2]:
        bm = bmesh.new(); FST.ring_washer(bm, P.p(ea, -L_B, ec), -V, 0.0072, 0.011, 0.0015); ob("washer15", "07005-01412", bm, "bronze", RHO_CU)
        bm = bmesh.new(); FST.hex_plug(bm, P.p(ea, -L_B + 12.0, ec), -V, 0.00933, 0.0225); ob("plug14", "07040-11409", bm, "zinc")
    ea, ec = END4[2]
    bm = bmesh.new(); FST.hex_plug(bm, P.p(ea, -L_B + 12.0, ec), -V, 0.0093, 0.020); ob("plug16", "287-35-11470", bm, "zinc")
    ea, ec = END4[3]; N0 = P.p(ea, 0.0, ec)
    bm = bmesh.new(); FST.ring_washer(bm, P.p(ea, -L_B, ec), -V, 0.0082, 0.012, 0.0015); ob("washer18", "07005-01612", bm, "bronze", RHO_CU)
    bm = bmesh.new(); HPI._rev(bm, N0, -V, [(5.0, L_B - 12.0), (7.0, L_B - 12.0), (7.0, L_B + 1.5), (12.5, L_B + 1.5), (12.5, L_B + 11.5), (5.0, L_B + 11.5)], 6, True)
    ob("nipple17", "6219-61-8510", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, N0, -V, [(0, L_B - 30.0), (3.5, L_B - 30.0), (3.5, L_B - 10.0), (4.9, L_B - 9.0), (4.9, L_B + 11.6), (9.0, L_B + 11.6), (9.0, L_B + 18.0),
                                          (7.0, L_B + 18.0), (7.0, L_B + 40.0), (0, L_B + 40.0)], 24)
    ob("sensor19", "6261-81-6901", bm, "plastic" if "plastic" in M else "zinc")
    blk = next((o for o in coll.objects if o.name.startswith("cylinder_block") and not o.get("front_wall")), None)
    if blk is not None:                                                       # полная сборка: площадка развала и отверстия спереди
        patch_block_front(blk)
    return coll


def build_rear(coll, M):
    """Плита-переходник на окне заднего торца блока (штрих рис. 107; номер не установлен), прокладка, 12 болтов в цековках."""
    P = _frame(False); U = P.U
    ob = lambda tag, pn, bm, mat="steel", rho=RHO_ST: HPI._obj(coll, M, "wcr_" + tag, pn, bm, mat, rho)
    rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    (b0, b1), (c0, c1) = RP_CHAN
    bm = bmesh.new()
    HPI._plate(bm, lambda t, x, y: P.p(t, x, y), 0.0, RP_A[0], rect(-RP_B, RP_B, RP_C[0], RP_C[1]),
               [rect(b0, b1, c0, c1)[::-1]] + [(q, 6.6) for q in BOLT10])
    ob("gasket", "(номер не установлен — штрих рис. 107)", bm, "rubber", RHO_RB)
    ob("plate", "(номер не установлен — штрих рис. 107)", P.mesh((RP_A[0] - 1, -RP_B - 1, RP_C[0] - 1), (RP_A[1] + 1, RP_B + 1, RP_C[1] + 1), 1.2, rear_plate_f), "steel", RHO_CI)
    for bb, cc in BOLT10:                                                     # M12 × 55: 33,5 под головкой (с прокладкой) + 21,5 в резьбе — ОЦЕНКА номера
        bm = bmesh.new(); FST.bolt(bm, P.p(RP_A[1] - RP_CB[1], bb, cc), U, 0.012, 0.055); ob("bolt", "01010-81255 (ОЦЕНКА)", bm, "zinc")
    return coll


build_thermostat = build
