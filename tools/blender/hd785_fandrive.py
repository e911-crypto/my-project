"""Привод вентилятора SAA12V140E-3 (HD785-7): A5060-003001 (рис. 114), вентилятор A5030-001001 (рис. 112), ремни A5050-003001
(рис. 113), натяжной шкив A5080-004001 (рис. 116). Таблица: docs/measure/fan_drive_A5060.md.

Оси — машинные мм двигателя (x вдоль коленвала, перёд = −x; y вверх от оси коленвала; z вбок, правый ряд — −z).
Вал-кронштейн 1 — 7 болтами 15 на наружном торце корпуса термостатов (hd785_thermostat.fan_mount), ось вентилятора y 520, z 0.
Шкивы в одной плоскости ремней BELT_X (hd785_damper.BELT_X): коленвал Ø182, натяжной Ø154, вентилятор Ø398 (расчётные, Shop Manual
12V140E-3). Натяжной шкив на ведомой (правой) ветви — место подобрано под длину ремня 2032 (5 ремней, мануал SRU05928 разд. 30 стр. 35).
Вентилятор 600-645-7450 — по чертежу qa/fan_drawing.py (модуль hd785_fan, таблица docs/measure/fan_600-645-7450.md), Ø1560 — ОЦЕНКА ±10 %.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_damper as HD  # noqa: E402
import hd785_thermostat as HTH  # noqa: E402
import hd785_fan as HFN  # noqa: E402

FIG_D, FIG_F, FIG_B, FIG_T = "A5060-003001", "A5030-001001", "A5050-003001", "A5080-004001"
RHO_ST, RHO_CI, RHO_RB, RHO_PP, RHO_PA = 7850.0, 7200.0, 1200.0, 1150.0, 1360.0   # PA66-GF30 — перо вентилятора
BX = [x * 1000.0 for x in HD.BELT_X]               # плоскости ремней (мм)
XC = sum(BX) / len(BX)                             # средняя плоскость −916
AX = (HTH.Y0 * 1000.0 + HTH.FAN_C, 0.0)            # ось вентилятора (y, z) = (433, 0): фото side_filters, fan_drive_A5060.md «Высота оси»
R_CR, R_TP, R_FN = 91.0, 77.0, 199.0               # расчётные радиусы шкивов
TP = (200.0, -328.0)                               # ось натяжного шкива (y, z): ремень 2032,5 при оси вентилятора 433 (петля-треугольник, рис. 113) — ОЦЕНКА
X_HF = HTH.X_F * 1000.0 - HTH.L_A                  # передние полки корпуса термостатов −757,5 (22.12.2026: корпус переобмерен, было −809,5)
# ---- вал-кронштейн 1 6215-61-3610
BR_T = 25.0                                        # плита
BR_X = (X_HF - BR_T, X_HF)
# Концы вала и прилива заданы местом, а не толщиной плиты: плоскости ремней (шкив коленвала) и вентилятора (кольцо кожуха радиатора) не сдвигаются,
# когда меняется глубина корпуса термостатов. Длина прилива 66 — по остатку; рис. 114 в масштабе подшипника 6313 даёт 102 — ОЦЕНКА, расхождение в
# docs/measure/thermostat_A1730.md («НЕ СХОДИТСЯ»).
SH_R, SH_X = 32.5, (-991.5, BR_X[0])              # вал Ø65 (подшипник 6313) — до торца с держателем 5
BOSS_R, BOSS_X = 55.0, (-848.5, BR_X[0])          # заплечик вала под манжету 7
BIG_R, BIG_X = 77.5, (-840.0, BR_X[0])            # прилив Ø155 на плите (рис. 114: 111 пкс при Ø140 подшипника = 100 пкс)
GR_X = -812.0                                     # маслёнка 9 и пробка 8 на приливе
# ---- корпус 2, подшипники 3, проставка 4
BRG = ((BOSS_X[0] - 6.0 - 33.0, BOSS_X[0] - 6.0), (SH_X[0] + 5.0, SH_X[0] + 38.0))   # подшипники 6313 (x0, x1), B = 33
C2 = {"bore": 70.0, "body": 100.0, "thick": 122.0, "fl": 131.0, "rfl": 170.0}
# передний фланец корпуса 2 и проставка 10 — лепестковые (рис. 114): цилиндр R 113 + 6 приливов R 19 у болтов 2 (габарит R 131);
# фото side_filters: цилиндр между ступицей и шкивом 0,54 R шкива (≈ R 111), рис. 114: 0,65 Ø шкива (≈ R 133) — ОЦЕНКА
LOBE_R0, LOBE_R = 113.0, 19.0
C2_X = (SH_X[0] + 3.0, BOSS_X[0] - 2.0)            # корпус 2 по x: от торца вала до прилива
C2_FL = (C2_X[0] - 20.0, C2_X[0])                  # передний фланец под проставку 10 и вентилятор
C2_RFL = (BX[0] + 10.0, BX[0] + 22.0)               # задний фланец под шкив 13 (болты 14)
C2_TK = (C2_X[0], BX[2] + 2.0)                     # толстая часть (резьба болтов 2 вентилятора)
# ---- шкив 13, проставка 10, вентилятор
PUL_RIM = (BX[-1] - 12.0, BX[0] + 12.0)            # обод с 5 ручьями
PUL_WEB = (C2_RFL[0] - 12.0, C2_RFL[0])            # диск шкива на заднем фланце корпуса 2
B14_R, B2_R = 150.0, HFN.R_BOLT                    # окружности болтов 14 (шкив) и 2 (вентилятор, Т4: Ø224 на осях спиц)
SP10 = (C2_FL[0] - 80.0, C2_FL[0])                 # проставка 10: 115 (болт 2) − 2,5 (шайба 3) − 8 (ступица) − 24,5 (резьба 2d) = 80 (ОЦЕНКА по длине болта)
FAN_HUB = (SP10[0] - HFN.T_SP, SP10[0])            # пластина ступицы вентилятора (Т6)
FAN_R = 730.0                                      # Т1 (22.12.2026: было 780) радиус габарита вентилятора (план пера hd785_fan; ОЦЕНКА ±10 %)
FAN_AX = (-79.0, 62.0)                             # осевой размах лопастей от середины ступицы (чертёж qa/fan_drawing.py)
# ---- натяжной шкив (рис. 116)
FC_X = -746.0                                      # торец передней крышки 6219-21-3210 в зоне натяжного шкива (лучи по модели: x −746 при y 0…400, z −450…0); было −796 — плита вала 21 и кронштейн 32 висели в 50 мм
PIV = (278.0, -224.0)                              # ось вала 21 / рычага 1 (y, z): рычаг 130 мм (рис. 116: 117 пкс при Ø шкива 3 135 пкс) — ОЦЕНКА
SH21_PL = (FC_X - 25.0, FC_X)                       # плита вала 21 на передней крышке (болты 22 M12 × 160 ×2, 24 M12 × 45 ×2)
LEV_X = (BX[0] + 14.0, BX[0] + 34.0)                # рычаг 1 за плоскостью ремней
BR32 = (18.0, -304.0)                              # кронштейн 32 тяги 26 на передней крышке (y, z) — ОЦЕНКА (вслед за рычагом)


def belt_path(n_arc=40):
    """Петля ремня (y, z) по расчётным окружностям: коленвал → натяжной → вентилятор (обход), точки и наружные нормали."""
    circ = [(0.0, 0.0, R_CR), (TP[0], TP[1], R_TP), (AX[0], AX[1], R_FN)]
    nrm = []
    for i in range(3):
        (y1, z1, r1), (y2, z2, r2) = circ[i], circ[(i + 1) % 3]
        dy, dz = y2 - y1, z2 - z1; d = math.hypot(dy, dz); a = math.atan2(dz, dy); b = math.asin((r1 - r2) / d)
        nrm.append(a + b)
    pts = []
    for i in range(3):
        y, z, r = circ[i]
        a0 = nrm[i - 1]; a1 = nrm[i]; da = (a1 - a0) % (2 * math.pi)
        m = max(4, int(n_arc * da / math.pi))
        for k in range(m + 1):
            a = a0 + da * k / m - math.pi / 2
            pts.append(((y + r * math.cos(a), z + r * math.sin(a)), (math.cos(a), math.sin(a))))
    return pts


def belt_length():
    p = [q for q, _ in belt_path(400)]
    return sum(math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]) for i in range(len(p)))


def pulley_prof(R_top, xs, x0, x1, r_web0, web):
    """Профиль (r, t) обода с ручьями по оси −x от x1: t = x1 − x."""
    t = lambda x: x1 - x
    pr = [(r_web0, t(web[1])), (R_top - 18.0, t(web[1])), (R_top - 18.0, t(x1)), (R_top, t(x1))]
    pr += [(r / 1000.0 * 1000.0, tt) for r, tt in [(q[0] * 1000.0, q[1] * 1000.0) for q in HD.v_grooves(R_top / 1000.0, [x / 1000.0 for x in xs], lambda x: (x1 / 1000.0) - x)]]
    pr += [(R_top, t(x0)), (R_top - 18.0, t(x0)), (R_top - 18.0, t(web[0])), (r_web0, t(web[0]))]
    return pr


def env_m(P):
    """Поле формы узла (машинные мм) для монтажного листа."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ry = np.hypot(y - AX[0], z - AX[1])
    cyl = lambda r, x0, x1: np.maximum(ry - r, np.maximum(x0 - x, x - x1))
    d = SD.box(P, ((BR_X[0] + BR_X[1]) / 2, 565.0, 0.0), (BR_T / 2, 95.0, 150.0), 3.0)                 # плита кронштейна 1
    d = np.minimum(d, SD.box(P, ((BR_X[0] + BR_X[1]) / 2, (AX[0] - 72.0 + 500.0) / 2, 0.0), (BR_T / 2, (500.0 - AX[0] + 72.0) / 2, 82.0), 3.0))   # нижний прилив
    d = np.minimum(d, cyl(BOSS_R, BOSS_X[0], BOSS_X[1]))
    d = np.minimum(d, cyl(C2["thick"], C2_X[0], C2_X[1]))                                            # корпус 2
    d = np.minimum(d, cyl(C2["rfl"], C2_RFL[0], C2_RFL[1]))
    d = np.minimum(d, cyl(C2["fl"], C2_FL[0], C2_FL[1]))
    d = np.minimum(d, cyl(R_FN + 6.0, PUL_RIM[0], PUL_RIM[1]))                                       # шкив 13
    d = np.minimum(d, cyl(C2["fl"], SP10[0], SP10[1]))
    d = np.minimum(d, cyl(HFN.R_HUB + 40.0, FAN_HUB[0] - 12.0, FAN_HUB[1]))                          # ступица и болты 2
    xh = (FAN_HUB[0] + FAN_HUB[1]) / 2
    d = np.minimum(d, np.maximum(np.abs(ry - (FAN_R + 165.0) / 2) - (FAN_R - 165.0) / 2, np.maximum(xh + FAN_AX[0] - x, x - xh - FAN_AX[1])))   # спицы и лопасти (огибающая)
    rt = np.hypot(y - TP[0], z - TP[1])
    d = np.minimum(d, np.maximum(rt - (R_TP + 6.0), np.maximum(PUL_RIM[0] - x, x - PUL_RIM[1])))     # натяжной шкив
    d = np.minimum(d, SD.capsule(P, (LEV_X[1] - 10.0, PIV[0], PIV[1]), (LEV_X[1] - 10.0, TP[0], TP[1]), 28.0))   # рычаг 1
    d = np.minimum(d, SD.box(P, ((SH21_PL[0] + SH21_PL[1]) / 2, PIV[0], PIV[1]), (12.5, 55.0, 55.0), 3.0))   # плита вала 21
    d = np.minimum(d, SD.capsule(P, (LEV_X[1] - 10.0, PIV[0] - 60.0, PIV[1] - 30.0), (FC_X - 30.0, BR32[0], BR32[1]), 12.0))   # тяга 26
    d = np.minimum(d, SD.box(P, (FC_X - 20.0, BR32[0], BR32[1]), (20.0, 35.0, 35.0), 3.0))           # кронштейн 32
    for (py, pz), _ in belt_path(16)[::2]:                                                           # ремни (огибающая 5 шт.)
        d = np.minimum(d, SD.box(P, (XC, py, pz), (40.0, 10.0, 10.0), 0.0))
    return d


def draw_spec(side=1):
    return {"title": "Привод вентилятора A5060, вентилятор A5030, ремни A5050, натяжной шкив A5080 — перед двигателя",
            "zone": ((-1250.0, -600.0), (-320.0, 1360.0), (-840.0, 840.0)),
            "env": env_m, "x_sec": XC, "front_right": True, "self": ("fan_",),
            "contacts": {"thermo_housing": "плита кронштейна 1 на торце корпуса термостатов (стык, болты 15)",
                         "frontcover": "плита вала 21 и кронштейн 32 на передней крышке (стык)", "crank_pulley": "ремни в ручьях шкива коленвала"},
            "moving": {}}


def build(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_wheel as HW
    import hd785_frame as HF
    import hd785_fuelpump_in as HPI
    B = lambda x, y, z: HF._bl(Vector((x / 1e3, y / 1e3, z / 1e3)))
    E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T
    V3 = lambda x, y, z: Vector((x / 1e3, y / 1e3, z / 1e3))
    XN = Vector((-1, 0, 0))

    def ob(tag, pn, bm, mat="steel", rho=RHO_ST):
        return HPI._obj(coll, M, "fan_" + tag, pn, bm, mat, rho)

    def sdf(lo, hi, step, fn):
        G = SD.Grid((0.0, 0.0, 0.0), E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
        return G.mesh_fn(fn, 1e3)

    def rev(c, prof, seg=64, closed=True):
        bm = bmesh.new(); HPI._rev(bm, B(*c), HF._bl(XN), prof, seg, closed); return bm

    def bolt(tag, pn, p, a, d, L):
        bm = bmesh.new(); FST.bolt(bm, V3(*p), Vector(a), d, L, conv=HF._bl); ob(tag, pn, bm, "zinc")

    def washer(tag, pn, p, a, ri, ro, t):
        bm = bmesh.new(); FST.ring_washer(bm, V3(*p), Vector(a), ri, ro, t, conv=HF._bl); ob(tag, pn, bm, "zinc")

    ring = lambda R, n, ph=0.0: [(AX[0] + R * math.cos(2 * math.pi * k / n + ph), AX[1] + R * math.sin(2 * math.pi * k / n + ph)) for k in range(n)]
    ax_t = lambda x: BR_X[1] - x                                                   # t вдоль −x от торца корпуса термостатов
    C0 = (BR_X[1], AX[0], AX[1])
    # ======== A5060: вал-кронштейн 1, корпус 2, подшипники 3, проставка 4, держатель 5, манжета 7, пробка 8, маслёнка 9, проставка 10,
    # клапан 11, прокладка 12, шкив 13, болты 14, 15
    HW._fig(FIG_D)
    _, br15 = HTH.fan_mount()

    def bracket_f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        y0 = HTH.Y0 * 1000.0                                                    # рис. 114: плита-«домик» 312 × 368 по полкам корпуса, верх R 30 с отверстием Ø40
        out = SD.hull_circles([(0.0, y0 + 338.0, 30.0)] + [(sz * 154.0, y0 + h, 2.0) for sz in (1, -1) for h in (4.0, 181.0)], 40)
        plate = SD.extrude(SD.poly2d(np.c_[z, y], out), x, BR_X[0], BR_X[1], 2.0)
        ry = np.hypot(y - AX[0], z - AX[1])
        boss = np.maximum(ry - BOSS_R, np.maximum(BOSS_X[0] - x, x - BOSS_X[1] - 1.0))
        shaft = np.maximum(ry - SH_R, np.maximum(SH_X[0] - x, x - BOSS_X[0] + 1.0))
        big = np.maximum(ry - BIG_R, np.maximum(BIG_X[0] - x, x - BIG_X[1] - 1.0))
        d = SD.smin(SD.smin(SD.smin(plate, big, 8.0), boss, 2.0), shaft, 2.0)
        cut = [np.maximum(np.hypot(y - (HTH.Y0 * 1e3 + c), z + b) - 6.6, np.maximum(BR_X[0] - 1.0 - x, x - BR_X[1] - 1.0)) for b, c in HTH.BR15]
        cut.append(np.maximum(np.hypot(y - (y0 + 310.0), z) - 20.0, np.maximum(BR_X[0] - 1.0 - x, x - BR_X[1] - 1.0)))          # ушко (рым)
        cut += [np.maximum(np.hypot(y - AX[0], z - AX[1] - s * 18.0) - 6.0, np.maximum(SH_X[0] - 1.0 - x, x - SH_X[0] - 28.0)) for s in (1, -1)]   # резьба M14 болтов 6
        cut.append(np.maximum(np.hypot(x - GR_X, z) - 3.4, np.maximum(AX[0] - 4.0 - y, y - AX[0] - BIG_R - 1.0)))   # канал смазки от маслёнки 9
        cut.append(np.maximum(np.hypot(y - AX[0], z - AX[1]) - 3.0, np.maximum(BRG[0][0] + 10.0 - x, x - GR_X)))   # осевой канал к подшипникам
        cut.append(np.maximum(np.hypot(x - GR_X, y - AX[0]) - 2.9, np.maximum(-(BIG_R + 1.0) - (z - AX[1]), z - AX[1] + BIG_R - 13.0)))   # гнездо пробки 8
        return np.maximum(d, -HTH._mn(*cut))
    ob("bracket1", "6215-61-3610", sdf((SH_X[0] - 3, HTH.Y0 * 1e3 + 0.5, -158), (BR_X[1] + 2, HTH.Y0 * 1e3 + 370.0, 158), 1.6, bracket_f), "steel", RHO_CI)
    for p in br15:                                                             # болты 15 M12 × 40 с шайбой (25 плита + 2,5 шайба + 12,5 в резьбе)
        bolt("bolt15", "01010-81240", (BR_X[0] - 2.5, p.y * 1e3, p.z * 1e3), (-1, 0, 0), 0.012, 0.040)
        washer("washer15", "01643-31232", (BR_X[0], p.y * 1e3, p.z * 1e3), (-1, 0, 0), 0.0065, 0.0115, 0.0025)
    bm = bmesh.new(); FST.hex_plug(bm, V3(GR_X, AX[0] + BIG_R - 2.0, AX[1]), Vector((0, 1, 0)), 0.0055, 0.014, conv=HF._bl); ob("grease9", "07020-00000", bm, "zinc")
    bm = bmesh.new(); FST.hex_plug(bm, V3(GR_X, AX[0], AX[1] - BIG_R + 2.0), Vector((0, 0, -1)), 0.0045, 0.012, conv=HF._bl); ob("plug8", "07043-00211", bm, "zinc")
    # подшипники 6313 (65 × 140 × 33): наружное, внутреннее кольца и 8 шариков Ø 23,8
    for x0, x1 in BRG:
        xm = (x0 + x1) / 2
        ob("bearing3", "06340-06313", rev((x1, *AX), [(56.0, 0), (70.0, 0), (70.0, x1 - x0), (56.0, x1 - x0)]))
        ob("bearing3_inner", "06340-06313", rev((x1, *AX), [(SH_R, 0), (44.0, 0), (44.0, x1 - x0), (SH_R, x1 - x0)]))
        for k in range(8):
            a = 2 * math.pi * k / 8
            bm = bmesh.new(); HPI._rev(bm, B(xm, AX[0] + 50.0 * math.cos(a), AX[1] + 50.0 * math.sin(a)), HF._bl(XN), [(0.1, -11.9), (8.4, -8.4), (11.9, 0), (8.4, 8.4), (0.1, 11.9)], 20, False)
            ob("bearing3_ball", "06340-06313", bm)
    ob("spacer4", "6215-61-3330", rev((BRG[0][0], *AX), [(SH_R, 0), (40.0, 0), (40.0, BRG[0][0] - BRG[1][1]), (SH_R, BRG[0][0] - BRG[1][1])]))
    hx0 = SH_X[0]
    ob("holder5", "04080-06515", rev((hx0, *AX), [(0.5, 0), (46.0, 0), (46.0, 8.0), (0.5, 8.0)]))
    for s in (1, -1):
        bolt("bolt6", "01010-61435", (hx0 - 8.0, AX[0], AX[1] + s * 18.0), (-1, 0, 0), 0.014, 0.035)
    ob("seal7", "07012-00110", rev((BOSS_X[0] + 1.0, *AX), [(BOSS_R, 0), (C2["body"] - 22.0, 0), (C2["body"] - 22.0, 6.0), (BOSS_R, 6.0)]), "rubber", RHO_RB)

    def lobed(P):
        """Лепестковый контур (рис. 114): цилиндр R 113 и 6 приливов R 19 у болтов 2, галтели R 8."""
        y, z = P[:, 1], P[:, 2]
        d = np.hypot(y - AX[0], z - AX[1]) - LOBE_R0
        for py, pz in ring(B2_R, 6):
            d = SD.smin(d, np.hypot(y - py, z - pz) - LOBE_R, 8.0)
        return d

    def case_f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        ry = np.hypot(y - AX[0], z - AX[1])
        seg = lambda r, a, b: np.maximum(ry - r, np.maximum(a - x, x - b))
        d = seg(C2["body"], C2_X[0], C2_X[1])
        d = SD.smin(d, seg(C2["thick"], C2_TK[0], C2_TK[1]), 6.0)
        d = SD.smin(d, np.maximum(lobed(P), np.maximum(C2_FL[0] - x, x - C2_FL[1])), 4.0)
        d = SD.smin(d, seg(C2["rfl"], C2_RFL[0], C2_RFL[1]), 5.0)
        cut = [np.maximum(ry - C2["bore"], np.maximum(BRG[1][0] - 0.5 - x, x - BRG[0][1] - 0.5)),
               np.maximum(ry - (BOSS_R + 1.0), np.maximum(C2_X[1] - 8.0 - x, x - C2_X[1] - 2.0)),                 # проход вала
               np.maximum(ry - (C2["body"] - 21.95), np.maximum(BOSS_X[0] - 5.05 - x, x - C2_X[1] - 2.0)),            # гнездо манжеты 7 (22.12.2026: не было — манжета сидела в металле)
               np.maximum(ry - 46.0, np.maximum(C2_FL[0] - 2.0 - x, x - BRG[1][0] + 0.5))]                        # передний торец: держатель 5
        for py, pz in ring(B2_R, 6):
            cut.append(np.maximum(np.hypot(y - py, z - pz) - 5.1, np.maximum(C2_FL[0] - 2.0 - x, x - C2_FL[0] - 75.0)))   # резьба болтов 2
        for py, pz in ring(B14_R, 6, math.pi / 6):
            cut.append(np.maximum(np.hypot(y - py, z - pz) - 5.1, np.maximum(C2_RFL[0] - 1.0 - x, x - C2_RFL[1] + 2.0)))  # резьба болтов 14
        cut.append(np.maximum(np.hypot(x - (C2_RFL[1] + 8.0), z) - 4.0, np.maximum(AX[0] + 40.0 - y, y - AX[0] - C2["body"] - 2.0)))   # клапан 11
        return np.maximum(d, -np.min(cut, 0))
    ob("case2", "6215-61-3320", sdf((C2_FL[0] - 2, AX[0] - C2["rfl"] - 2, -C2["rfl"] - 2), (C2_X[1] + 2, AX[0] + C2["rfl"] + 2, C2["rfl"] + 2), 1.5, case_f), "steel", RHO_CI)
    bm = bmesh.new(); FST.hex_plug(bm, V3(C2_RFL[1] + 8.0, AX[0] + C2["body"] - 6.0, AX[1]), Vector((0, 1, 0)), 0.0055, 0.016, conv=HF._bl); ob("relief11", "07029-00000", bm, "zinc")
    # шкив 13: обод с 5 ручьями, диск на заднем фланце корпуса 2; прокладка 12; болты 14
    prof = pulley_prof(R_FN + 6.0, BX, PUL_RIM[0], PUL_RIM[1], C2["bore"] + 25.0, PUL_WEB)
    bm = bmesh.new(); HPI._rev(bm, B(PUL_RIM[1], *AX), HF._bl(XN), prof, 96, True); pul = ob("pulley13", "6219-61-3710", bm, "steel", RHO_CI)
    HF._drill(pul, [(V3(PUL_WEB[0], py, pz), (1, 0, 0), 0.0066, 0.014) for py, pz in ring(B14_R, 6, math.pi / 6)])
    ob("gasket12", "6165-61-3271", rev((PUL_WEB[1] + 1.0, *AX), [(C2["bore"] + 25.0, 0), (C2["rfl"] - 2.0, 0), (C2["rfl"] - 2.0, 1.0), (C2["bore"] + 25.0, 1.0)]), "rubber", RHO_RB)
    for py, pz in ring(B14_R, 6, math.pi / 6):
        bolt("bolt14", "01010-81235", (PUL_WEB[0] - 2.5, py, pz), (-1, 0, 0), 0.012, 0.035)
        washer("washer14", "01643-31232", (PUL_WEB[0], py, pz), (-1, 0, 0), 0.0065, 0.0115, 0.0025)
    # проставка 10
    def spacer_f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        ry = np.hypot(y - AX[0], z - AX[1])
        d = np.maximum(lobed(P), np.maximum(SP10[0] - x, x - SP10[1]))
        d = SD.smin(d, np.maximum(ry - (HFN.R_BORE - 0.5), np.maximum(SP10[0] - 5.0 - x, x - SP10[0] - 1.0)), 1.5)   # центрирующий поясок
        cut = [np.maximum(ry - 50.0, np.maximum(SP10[0] - 7.0 - x, x - SP10[1] - 1.0))]
        cut += [np.maximum(np.hypot(y - py, z - pz) - 6.6, np.maximum(SP10[0] - 7.0 - x, x - SP10[1] - 1.0)) for py, pz in ring(B2_R, 6)]
        return np.maximum(d, -np.min(cut, 0))
    ob("spacer10", "6219-61-3110", sdf((SP10[0] - 6, AX[0] - C2["fl"] - 2, -C2["fl"] - 2), (SP10[1] + 1, AX[0] + C2["fl"] + 2, C2["fl"] + 2), 1.2, spacer_f), "steel", RHO_CI)
    # ======== A5030: вентилятор 600-645-7450 (рис. 112) по чертежу qa/fan_drawing.py и модулю hd785_fan (таблица Т1…Т20):
    # спайдер с закрученными спицами, 6 лопастей с гнездом, перфорированные вставки, накладки, 48 заклёпок; болты 2 с шайбами 3
    HW._fig(FIG_F)
    from skimage.measure import marching_cubes
    from functools import reduce
    _mx = lambda arrs: reduce(np.maximum, arrs)
    FF = HFN.field()
    X_HM = (FAN_HUB[0] + FAN_HUB[1]) / 2
    X_M = HFN.x_mean(X_HM)
    to_bl = lambda P: np.c_[P[:, 0], -P[:, 2], P[:, 1]] / 1e3

    def mc_mesh(vol, org, sp, mapper):
        vol[0], vol[-1] = 1.0, 1.0
        vol[:, 0], vol[:, -1], vol[:, :, 0], vol[:, :, -1] = 1.0, 1.0, 1.0, 1.0
        vs, fs, _, _ = marching_cubes(vol, 0.0, spacing=sp)
        Wv = to_bl(mapper(vs + np.array(org)))
        bm = bmesh.new()
        bv = [bm.verts.new(Vector(p)) for p in Wv]
        for f in fs:
            try:
                bm.faces.new((bv[f[0]], bv[f[2]], bv[f[1]]))
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm

    def copy_bm(bm0, k):
        """Повернуть копию сетки лопасти 0 на лопасть k вокруг оси вентилятора (Blender: ось ∥ X через (−AX1, AX0))."""
        bm = bm0.copy()
        th = 2 * math.pi * k / HFN.N_BL
        c, s_ = math.cos(th), math.sin(th)
        oy, oz = -AX[1] / 1e3, AX[0] / 1e3                     # Blender Y = −z, Z = y
        for v in bm.verts:
            yy, zz = v.co.z - oz, -(v.co.y - oy)               # машинные (y, z) от оси
            yn, zn = yy * c - zz * s_, yy * s_ + zz * c
            v.co.y, v.co.z = oy - zn, oz + yn
        return bm
    # спайдер: плоская пластина (u, v, nf) → закрутка спиц (Т5–Т8)
    hs = 1.5
    gu = np.arange(-HFN.L - 12.0, HFN.L + 12.0 + hs, hs)
    gn = np.arange(-HFN.T_SP / 2 - 1.5, HFN.T_SP / 2 + 1.6, 1.0)
    UU, VV = np.meshgrid(gu, gu, indexing="ij")
    d2 = HFN.spider_d2(UU, VV)
    vol = np.maximum(d2[:, :, None], np.abs(gn)[None, None, :] - HFN.T_SP / 2)
    sp_map = lambda q: HFN.spider_map(q[:, 0], q[:, 1], q[:, 2], X_HM, AX)
    ob("spider", "600-645-7450", mc_mesh(vol, (gu[0], gu[0], gn[0]), (hs, hs, 1.0), sp_map), "steel", RHO_ST)
    # лопасть 0 в параметрах (x', y', n), затем копии
    bx = np.arange(HFN.X_ROOT - 12.0, 800.0, 1.5); by = np.arange(-185.0, 312.0, 1.5); bn = np.arange(-13.2, 11.5, 0.6)
    XB, YB = np.meshgrid(bx, by, indexing="ij")
    dpl = FF.sample(FF.d_pl, XB, YB); nf = FF.sample(FF.nf, XB, YB); nb = FF.sample(FF.nb, XB, YB); dins = FF.sample(FF.d_ins, XB, YB)
    holes = np.min([np.hypot(XB - xr, YB - yr) - HFN.RIV_D / 2 - 0.1 for xr, yr in HFN.rivets()], 0)
    N3 = bn[None, None, :]
    vol = _mx([dpl[:, :, None], nf[:, :, None] - N3, N3 - nb[:, :, None]])
    slot = np.maximum(dins[:, :, None], np.abs(N3) - HFN.INS_T / 2 - 0.05)
    vol = np.maximum(np.maximum(vol, -slot), -holes[:, :, None])
    bl_map = lambda q: HFN.to_machine(0, q[:, 0], q[:, 1], q[:, 2], X_M, AX, FF)
    blade0 = mc_mesh(vol, (bx[0], by[0], bn[0]), (1.5, 1.5, 0.6), bl_map)
    # вставка (Т15): перфорированная пластина δ2, рамка 16 вокруг спицы без отверстий
    ix = np.arange(HFN.X_ROOT - 6.0, HFN.L + HFN.RIM + HFN.INS_OFF + 6.0, 0.5); iy = np.arange(-135.0, 140.0, 0.5); inn = np.arange(-1.8, 1.81, 0.4)
    XI, YI = np.meshgrid(ix, iy, indexing="ij")
    di = FF.sample(FF.d_ins, XI, YI); dpk = FF.d_pocket(XI, YI)
    perf = np.where((dpk > 4.0) & (di < -4.0), HFN.hex_holes(XI, YI), 99.0)
    hol_i = np.min([np.hypot(XI - xr, YI - yr) - HFN.RIV_D / 2 - 0.1 for xr, yr in HFN.rivets()], 0)
    voli = _mx([di[:, :, None], np.abs(inn)[None, None, :] - HFN.INS_T / 2, -perf[:, :, None], -hol_i[:, :, None]])
    ins0 = mc_mesh(voli, (ix[0], iy[0], inn[0]), (0.5, 0.5, 0.4), bl_map)
    # накладка сзади (Т16)
    sx = np.arange(HFN.STRAP[1] - 4.0, HFN.STRAP[2] + 4.0, 0.75); sy = np.arange(-45.0, 50.0, 0.75); sn = np.arange(HFN.N_BOSS[1] - 1.2, HFN.N_BOSS[1] + HFN.STRAP[3] + 1.2, 0.4)
    XS_, YS_ = np.meshgrid(sx, sy, indexing="ij")
    ds = HFN.rbox(XS_, YS_, HFN.STRAP[1], HFN.STRAP[2], HFN.yp(HFN.STRAP[0] / 2) - HFN.yp(0.0), 15.0, HFN.yp(0.0))
    hol_s = np.min([np.hypot(XS_ - xr, YS_ - yr) - HFN.RIV_D / 2 - 0.1 for xr, yr in HFN.rivets()], 0)
    vols = _mx([ds[:, :, None], HFN.N_BOSS[1] - sn[None, None, :], sn[None, None, :] - HFN.N_BOSS[1] - HFN.STRAP[3], -hol_s[:, :, None]])
    str0 = mc_mesh(vols, (sx[0], sy[0], sn[0]), (0.75, 0.75, 0.4), bl_map)
    for k in range(HFN.N_BL):
        ob("blade", "600-645-7450", copy_bm(blade0, k), "plastic" if "plastic" in M else "rubber", RHO_PA)
        ob("insert", "600-645-7450", copy_bm(ins0, k), "zinc", RHO_ST)
        ob("strap", "600-645-7450", copy_bm(str0, k), "zinc", RHO_ST)
        for xr, yr in HFN.rivets():                                                   # заклёпки (Т11): головка спереди, замыкающая сзади
            c0 = HFN.to_machine(k, np.array([xr]), np.array([yr]), np.array([HFN.N_SP[0]]), X_M, AX, FF)[0]
            c1 = HFN.to_machine(k, np.array([xr]), np.array([yr]), np.array([HFN.N_SP[0] + 1.0]), X_M, AX, FF)[0]
            L_sh = HFN.N_BOSS[1] + HFN.STRAP[3] - HFN.N_SP[0]
            bm = bmesh.new(); HPI._rev(bm, B(*c0), HF._bl(Vector(c1 - c0)),
                                     [(0.1, -HFN.RIV_HT), (3.6, -3.5), (5.6, -2.3), (HFN.RIV_HD / 2, 0.0), (HFN.RIV_D / 2, 0.0), (HFN.RIV_D / 2, L_sh),
                                      (6.0, L_sh), (6.0, L_sh + 1.6), (4.6, L_sh + 2.8), (0.1, L_sh + 3.2)], 16, False)
            ob("rivet", "600-645-7450", bm)
    blade0.free(); ins0.free(); str0.free()
    for py, pz in ring(B2_R, 6):
        washer("washer3", "01643-31232", (FAN_HUB[0], py, pz), (-1, 0, 0), 0.0065, 0.0115, 0.0025)
        bolt("bolt2", "01011-81215", (FAN_HUB[0] - 2.5, py, pz), (-1, 0, 0), 0.012, 0.115)
    # ======== A5050: ремни 6215-61-3690 ×5 (профиль A 13 × 8: наружу от расчётной линии 3, внутрь 5)
    HW._fig(FIG_B)
    path = belt_path(48)
    for xb in BX:
        bm = bmesh.new(); rings = []
        for (py, pz), (ny, nz) in path:
            sec = [(6.5, 3.0), (-6.5, 3.0), (-3.6, -5.0), (3.6, -5.0)]
            rings.append([bm.verts.new(B(xb + sx, py + ny * sn, pz + nz * sn)) for sx, sn in sec])
        for i in range(len(rings)):
            a_, b_ = rings[i - 1], rings[i]
            for k in range(4):
                bm.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        ob("vbelt", "6215-61-3690", bm, "rubber", RHO_RB)
    # ======== A5080: натяжной шкив (вал 21 с плитой, рычаг 1 на игольчатых подшипниках 16, шкив 3 на подшипниках 6308, тяга 26)
    HW._fig(FIG_T)
    t_prof = pulley_prof(R_TP + 6.0, BX, PUL_RIM[0], PUL_RIM[1], 45.0, (BX[2] - 6.0, BX[2] + 6.0))
    bm = bmesh.new(); HPI._rev(bm, B(PUL_RIM[1], *TP), HF._bl(XN), t_prof, 64, True); ob("tp_pulley3", "6215-61-4750", bm, "steel")
    for x0 in (PUL_RIM[1] - 30.0, PUL_RIM[0] + 7.0):                          # подшипники 6308 (40 × 90 × 23)
        ob("tp_bearing4", "06330-06308", rev((x0, *TP), [(20.0, 0), (45.0, 0), (45.0, 23.0), (20.0, 23.0)]))
    ob("tp_cover10", "6215-61-4720", rev((PUL_RIM[0] + 7.0, *TP), [(0.5, 0), (47.0, 0), (47.0, 10.0), (0.5, 10.0)]))
    bm = bmesh.new(); FST.hex_plug(bm, V3(PUL_RIM[0] - 3.0, *TP), Vector((-1, 0, 0)), 0.0055, 0.014, conv=HF._bl); ob("tp_grease14", "07020-00000", bm, "zinc")

    def lever_f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        arm = SD.capsule(P, ((LEV_X[0] + LEV_X[1]) / 2, PIV[0], PIV[1]), ((LEV_X[0] + LEV_X[1]) / 2, TP[0], TP[1]), 26.0)
        arm = np.maximum(arm, np.maximum(LEV_X[0] - x, x - LEV_X[1]))
        hubp = np.maximum(np.hypot(y - PIV[0], z - PIV[1]) - 42.0, np.maximum(LEV_X[0] - 6.0 - x, x - SH21_PL[0] + 2.0))
        hubt = np.maximum(np.hypot(y - TP[0], z - TP[1]) - 22.0, np.maximum(PUL_RIM[0] + 2.0 - x, x - LEV_X[1]))   # ось шкива 3 (Ø40)
        tail = SD.capsule(P, ((LEV_X[0] + LEV_X[1]) / 2, PIV[0], PIV[1]), ((LEV_X[0] + LEV_X[1]) / 2, PIV[0] - 60.0, PIV[1] - 30.0), 16.0)
        tail = np.maximum(tail, np.maximum(LEV_X[0] - x, x - LEV_X[1]))
        d = SD.smin(SD.smin(SD.smin(arm, hubp, 8.0), hubt, 6.0), tail, 6.0)
        cut = [np.maximum(np.hypot(y - PIV[0], z - PIV[1]) - 30.0, np.maximum(LEV_X[0] - 8.0 - x, x - SH21_PL[0] + 4.0)),     # втулка на вал 21
               np.maximum(np.hypot(y - (PIV[0] - 60.0), z - (PIV[1] - 30.0)) - 6.5, np.maximum(LEV_X[0] - 1.0 - x, x - LEV_X[1] - 1.0))]   # палец тяги
        return np.maximum(d, -np.min(cut, 0))
    ob("tp_lever1", "6215-61-4740", sdf((PUL_RIM[0], min(TP[0], PIV[0]) - 90, min(TP[1], PIV[1]) - 50), (SH21_PL[0], max(TP[0], PIV[0]) + 50, max(TP[1], PIV[1]) + 50), 1.5, lever_f), "steel", RHO_CI)
    for x0 in (LEV_X[0] - 6.0, SH21_PL[0] - 22.0):                             # игольчатые подшипники 16 и обойма 17
        ob("tp_needle16", "6127-61-3910", rev((x0 + 16.0, *PIV), [(25.0, 0), (30.0, 0), (30.0, 16.0), (25.0, 16.0)]))
    ob("tp_race17", "6127-61-3920", rev((SH21_PL[0] - 2.0, *PIV), [(20.0, 0), (25.0, 0), (25.0, SH21_PL[0] - 2.0 - (LEV_X[0] - 6.0)), (20.0, SH21_PL[0] - 2.0 - (LEV_X[0] - 6.0))]))

    def sh21_f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        pl = SD.box(P, ((SH21_PL[0] + SH21_PL[1]) / 2, PIV[0], PIV[1]), (12.5, 55.0, 55.0), 4.0)
        st = np.maximum(np.hypot(y - PIV[0], z - PIV[1]) - 20.0, np.maximum(LEV_X[0] - 10.0 - x, x - SH21_PL[0] + 1.0))
        d = SD.smin(pl, st, 3.0)
        cut = [np.maximum(np.hypot(y - (PIV[0] + sy * 38.0), z - (PIV[1] + sz * 38.0)) - 6.6, np.maximum(SH21_PL[0] - 1.0 - x, x - SH21_PL[1] - 1.0)) for sy in (1, -1) for sz in (1, -1)]
        return np.maximum(d, -np.min(cut, 0))
    ob("tp_shaft21", "6219-61-3820", sdf((LEV_X[0] - 12, PIV[0] - 60, PIV[1] - 60), (SH21_PL[1] + 1, PIV[0] + 60, PIV[1] + 60), 1.2, sh21_f), "steel")
    for (sy, sz), (pn, L) in zip([(1, 1), (-1, -1), (1, -1), (-1, 1)], [("01011-81260", 0.160), ("01011-81260", 0.160), ("01010-81245", 0.045), ("01010-81245", 0.045)]):
        p = (SH21_PL[0] - 2.5, PIV[0] + sy * 38.0, PIV[1] + sz * 38.0)
        washer("tp_washer23", "01643-31232", (SH21_PL[0], p[1], p[2]), (-1, 0, 0), 0.0065, 0.0115, 0.0025)
        bolt("tp_bolt22" if L > 0.1 else "tp_bolt24", pn, p, (-1, 0, 0), 0.012, L)
    ob("tp_plate20", "6215-61-3840", rev((LEV_X[0] - 6.0, *PIV), [(0.5, 0), (34.0, 0), (34.0, 6.0), (0.5, 6.0)]))
    for s in (1, -1):
        bolt("tp_bolt19", "01435-01020", (LEV_X[0] - 12.0, PIV[0], PIV[1] + s * 12.0), (-1, 0, 0), 0.010, 0.020)
    # тяга 26 с пружиной 15 к кронштейну 32
    pa = Vector(((LEV_X[0] + LEV_X[1]) / 2, PIV[0] - 60.0, PIV[1] - 30.0)); pb = Vector((FC_X - 30.0, BR32[0], BR32[1]))
    bm = bmesh.new(); HF._rev(bm, V3(*pa), HF._bl((pb - pa).normalized()), [(0.0001, 0), (0.008, 0), (0.008, (pb - pa).length / 1e3 + 0.025), (0.0001, (pb - pa).length / 1e3 + 0.025)], 20)
    ob("tp_rod26", "6219-81-2210", bm)
    mid = pa + (pb - pa) * 0.55
    bm = bmesh.new(); HPI._helix(bm, HF._bl(V3(*mid)), HF._bl((pb - pa).normalized()), 0.016, 0.0028, 0.090, 9.0); ob("tp_spring15", "6215-61-3480", bm)
    for k, t in enumerate((0.0, 0.012)):
        bm = bmesh.new(); FST.nut(bm, V3(*(pb + (pb - pa).normalized() * (8.0 + t * 1000.0))), (pb - pa).normalized(), 0.024, conv=HF._bl); ob("tp_nut29", "01580-02419", bm, "zinc")

    def br32_f(P):
        d = SD.box(P, (FC_X - 20.0, BR32[0], BR32[1]), (20.0, 35.0, 35.0), 4.0)
        d = np.maximum(d, -SD.box(P, (FC_X - 26.0, BR32[0] + 8.0, BR32[1]), (16.0, 20.0, 40.0), 2.0))
        cut = [np.maximum(np.hypot(P[:, 1] - BR32[0] + 20.0, P[:, 2] - BR32[1] - sz * 22.0) - 6.6, np.maximum(FC_X - 40.0 - P[:, 0], P[:, 0] - FC_X - 1.0)) for sz in (1, -1)]
        cut.append(SD.capsule(P, tuple(pa), tuple(pb + (pb - pa).normalized() * 30.0), 9.0))
        return np.maximum(d, -np.min(cut, 0))
    ob("tp_bracket32", "6219-81-2230", sdf((FC_X - 42, BR32[0] - 38, BR32[1] - 38), (FC_X + 1, BR32[0] + 38, BR32[1] + 38), 1.2, br32_f), "steel")
    for sz, (pn, L) in zip((1, -1), (("01010-81245", 0.045), ("01011-81205", 0.105))):
        bolt("tp_bolt33", pn, (FC_X - 42.5, BR32[0] - 20.0, BR32[1] + sz * 22.0), (-1, 0, 0), 0.012, L)
    return coll
