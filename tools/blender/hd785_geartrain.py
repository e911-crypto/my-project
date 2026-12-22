"""Передний привод SAA12V140E-3 (HD785-7): промежуточные шестерни, картер шестерён, передняя крышка.

Каталог: A2050-001001 (Idle Gears), A2041-003001 (Front Gear Train Case: картер 6219-21-3110, прокладка, болты, заглушки, сальник),
A2040-002001 (Front Cover).
Схема (рис. A2050): шестерня коленвала (z 36) → большая промежуточная (z 72, передний ряд) → на её ступице малая (z 36, задний ряд)
→ шестерня распредвала (z 36). Передаточное 2 : 1. Числа зубьев и размеры — ОЦЕНКА (в каталоге их нет).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG_I, FIG_C, FIG_F = "A2050-001001", "A2041-003001", "A2040-002001"
RHO, RHO_AL = 7850.0, 2700.0
X = Vector((1, 0, 0))
M_G = 0.004
XB = -HB.X_HALF                         # передний торец блока
X_GK = XB - 0.001                       # прокладка картера
X_PL = X_GK - 0.010                     # передняя плоскость задней стенки картера
X_JT = -0.690                           # стык картер — крышка
X_CV0, X_CV1 = -0.738, -0.746           # передняя стенка крышки (внутр., наружн.)
X_TR, R_TR = X_CV1 - 0.050, 0.082       # цапфа передней опоры: передний торец и радиус
TR_PCD = 0.074
C12 = (-0.070, 0.274)                   # крышка 6215-21-1850: центр окна (y, z)
B14 = [(0.242, -0.045), (0.306, -0.045), (0.306, -0.095), (0.242, -0.095)]   # 4 длинных болта 01010-81285 (z, y)
B15 = (0.274, -0.036)                   # короткий болт 01010-81225
X_C12 = X_CV1 - 0.006                   # привалочная плоскость крышки 12 (прилив крышки)
PTR = [(0.160, -0.022), (0.176, -0.008)]  # болты указателя (z, y)
XA0, XA1 = -0.737, -0.709               # передний ряд: шестерня коленвала + большие промежуточные; в плоскости шестерни 5
                                        # маслонасоса (−0,737…−0,716) перед его корпусом: корпус насоса (w ≤ 89) ближе 77 мм к оси
                                        # коленвала, ряд не может стоять над ним (hd785_oilpump [Т41]); было −0,716…−0,688 — ОЦЕНКА
XB0, XB1 = -0.683, -0.6548              # задний ряд: малые шестерни + шестерни распредвалов
N_BIG, N_SM, N_I5 = 72, 36, 40
WALL = 0.016
# «уши» по верхним углам, пониженная середина (рис. A2040/A2041). 22.12.2026: масштаб рис. 28 по прокладке 24 (= ширина торца блока 0,69 м):
# середина 0,29…0,31, уши 0,35…0,43 над осью коленвала; было 0,390 / 0,445 — над серединой не помещался корпус термостатов (рис. 101, 114)
ZW, YB, YT, Y_MID = 0.345, HB.Y_BOT, 0.405, 0.318
HALF = [(ZW, YB), (ZW, 0.365), (0.330, YT), (0.270, YT + 0.0003), (0.190, Y_MID)]
CUT = [(0.120, YB), (0.1204, 0.050), (0.085, 0.095), (-0.085, 0.0954), (-0.1208, 0.0504), (-0.1202, YB + 0.0004)]
_MIR = lambda z, y: (-z * 1.0003, y + (0.0004 if y == YB else 0.0))


def cam_c(s):
    c = HB.cam_center(s); return (c.y, c.z)


def idler_c(s):
    """Ось большой промежуточной (y, z): зацепление с шестернёй коленвала и (малым венцом) с шестернёй распредвала."""
    cy, cz = cam_c(1)
    d1 = (36 + N_BIG) * M_G / 2; d2 = (36 + N_SM) * M_G / 2; D = math.hypot(cy, cz)
    a = math.atan2(cz, cy); ph = math.acos((d1 * d1 + D * D - d2 * d2) / (2 * d1 * D))
    return (d1 * math.cos(a + ph), s * d1 * math.sin(a + ph))


def idler5_c():
    # 22.12.2026: рис. 40 — ось 7 шестерни 5 у середины картера, ниже верхней кромки (z −0,09, y 0,22 по масштабу осей 12); зацепление с малой
    # промежуточной правой стороны; было: над распредвалом (y 0,356, z −0,195) — выше кромки картера
    cy, cz = idler_c(-1); d = (N_SM + N_I5) * M_G / 2
    return (cy + d * 0.600, cz + d * 0.800)


def _phase(cA, NA, phA, cB, NB):
    """Фаза венца B, зацепленного с венцом A (угол от +y к +z)."""
    th = math.atan2(cB[1] - cA[1], cB[0] - cA[0]); pA, pB = 2 * math.pi / NA, 2 * math.pi / NB
    aA = math.remainder(phA - th, pA)
    return th + math.pi - aA * NA / NB + pB / 2


def _inset(P, t):
    n = len(P); out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = P[i - 1], P[i], P[(i + 1) % n]
        d1 = Vector((bx - ax, by - ay)).normalized(); d2 = Vector((cx - bx, cy - by)).normalized()
        n1 = Vector((-d1.y, d1.x)); n2 = Vector((-d2.y, d2.x)); m = (n1 + n2).normalized()
        k = t / max(m.dot(n1), 0.35)
        out.append((bx + m.x * k, by + m.y * k))
    return out


def outline():
    return HF._ccw(HALF + [_MIR(z, y) for z, y in HALF[::-1]])


def plate_outline():
    """П-образная задняя стенка картера: наружный контур с вырезом под носок коленвала (рис. A2041)."""
    o = HALF + [_MIR(z, y) for z, y in HALF[::-1]]
    return HF._ccw(o[:0] + [CUT[0]] + o + CUT[::-1][:-1])


def _new(coll, M, tag, bm, mat="steel", smooth=True):
    return HF._obj(coll, M, tag, bm, mat, RHO, smooth)


def _cut(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm)


def _add(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm, "UNION")


def HF_hull(circles, n=24):
    import hd785_sdf as SD
    return [tuple(p) for p in SD.hull_circles(circles, n)]


def _cylx(b, x0, x1, c, r, seg=24):
    HB._solid_cyl(b, (min(x0, x1), c[0], c[1]), X, r, abs(x1 - x0), seg)


# --- приливы под водяной насос 6219-61-1150 (справа, −z) и крышку 6219-21-1810 (слева, +z): рис. A2041 поз. 13, 16, A5010 рис. 103
Z_WP, N_WP = 0.360, 25                  # ось насоса по ширине (корпус насоса обходит рёбра блока |z| 0,279); шестерня 6215-61-1160 (z 25, m 4 — ОЦЕНКА по фото)
R_LI, R_LO, R_LB = 0.058, 0.080, 0.069  # полость (вершины зубьев R 54 + 4), наружный радиус прилива, окружность болтов крышки
R_WB, R_WC, D_WC = 0.0503, 0.0560, 0.0046   # расточка под поясок Ø100, цековка под кольцо 07000-72100
EAR_R, EAR_A = 0.094, (20.0, -40.0)     # ушки болтов 22 (01011-81210, M12 × 110) на задней стенке, угол от «наружу» к «вверх»
LOBE_A = (-70.0, -10.0, 50.0)           # болты крышки по приливу


def wpump_c(s=-1):
    """Ось водяного насоса (y, z): зацепление шестерни 4 с большой промежуточной стороны s; s = +1 — зеркальное окно под крышку 13."""
    iy, iz = idler_c(s); d = (N_BIG + N_WP) * M_G / 2; dz = Z_WP - abs(iz)
    return (iy - math.sqrt(d * d - dz * dz), s * Z_WP)


N_FL, N_FH = 48, 50                     # шестерни приводов топливных насосов: 6265-71-3320 (L.H.) и 6265-71-3310 (R.H.), ОЦЕНКА по рис. 89
Z_FL = 0.400                            # ось привода насоса L.H. по ширине (слева внизу)
Y_FH = 0.284                            # высота оси привода насоса R.H. (справа вверху) и зеркального окна под крышку 6219-21-1810


def fpl_c():
    """Ось привода топливного насоса L.H. (y, z): шестерня z 48 от большой промежуточной левой стороны (передний ряд)."""
    iy, iz = idler_c(1); d = (N_BIG + N_FL) * M_G / 2; dz = Z_FL - iz
    return (iy - math.sqrt(d * d - dz * dz), Z_FL)


def fph_c(s=-1):
    """Ось привода топливного насоса R.H. (y, z): шестерня z 50 от шестерни правого распредвала (задний ряд); s = +1 — зеркальное окно."""
    cy, cz = cam_c(s); d = (36 + N_FH) * M_G / 2; dy = Y_FH - cy
    return (Y_FH, cz + s * math.sqrt(d * d - dy * dy))


def lobes():
    """Приливы картера и крышки: (центр (y, z), радиус полости, наружный радиус, сторона s, обозначение)."""
    rl, rh = N_FL * M_G / 2 + M_G + 0.004, N_FH * M_G / 2 + M_G + 0.004
    return [(wpump_c(-1), R_LI, R_LO, -1, "wp"), (fpl_c(), rl, rl + 0.016, 1, "fl"), (fph_c(-1), rh, rh + 0.016, -1, "fh"), (fph_c(1), rh, rh + 0.016, 1, "c13")]


def lobe_xy(lb, ang, r=None):
    """Точка (z, y) на приливе: угол от направления «наружу» к «вверх»."""
    (cy, cz), ri, ro, s, _ = lb; a = math.radians(ang); r = (ri + ro) / 2 if r is None else r
    return (cz + s * r * math.cos(a), cy + r * math.sin(a))


LOBE_ANG = {"wp": LOBE_A, "fl": (-70.0, -10.0, 50.0), "fh": (-60.0, 0.0, 60.0), "c13": (-60.0, 0.0, 60.0)}
PLUG_ANG = {"wp": (22.0, 78.0), "fl": (22.0, 78.0), "fh": (-32.0, 28.0, 83.0), "c13": (-32.0, 28.0, 83.0)}   # не кратно 5°: ось сверления не через вершину прилива
FLANGE_R = 0.066                        # окружность болтов фланцев корпусов приводов (ОЦЕНКА)


def lobe_pt(s, ang, r):
    y0, z0 = wpump_c(s); a = math.radians(ang)
    return (z0 + s * r * math.cos(a), y0 + r * math.sin(a))          # (z, y)


# нижние болты и штифты — по левой лапе переднего торца блока на рис. 81 (замер 22.12.2026, было |z| 0,245 / 0,255); нижний взят у самого низа (y −0,166 на рисунке), второй снизу (y −0,106) занят ушком C маслонасоса; третий опущен с y 0,056 на 0,034: на рисунке он
# под малой промежуточной шестернёй модели (место шестерни — ОЦЕНКА)
CASE_BOLTS = [(s * z, y) for s in (1, -1) for z, y in ((0.197, -0.160), (0.189, -0.015), (0.195, 0.034), (0.275, 0.345), (0.116, 0.288), (0.160, 0.288))] + [(0.055, 0.235)]
LONG_BOLTS = [(s * z, y) for s in (1, -1) for z, y in ((0.337, -0.120), (0.3366, 0.3417), (0.1753, Y_MID - 0.0084))] \
    + [lobe_xy(lb, a) for lb in lobes() for a in LOBE_ANG[lb[4]]] + [(0.0, Y_MID - 0.008)]
SHORT_BOLTS = [(0.353, -0.105), (-0.353, -0.050)] + [(0.314, YT + 0.008), (-0.314, YT + 0.008), (0.075, Y_MID + 0.008)]
DOWELS = [(0.337, -0.088), (-0.337, -0.088)]


BLOCK_DOWELS = [(0.190, -0.060), (-0.190, -0.060)]
BLOCK_PLUGS = [(0.170, 0.030), (-0.170, 0.030), (0.0, 0.284)]


def block_holes():
    """Резьбовые отверстия в переднем торце блока: (точка на торце, радиус, глубина)."""
    out = [(Vector((XB, y, z)), 0.0061, 0.022) for z, y in CASE_BOLTS]
    for s in (1, -1):
        iy, iz = idler_c(s)
        out += [(Vector((XB, iy + d, iz)), 0.0061, 0.024) for d in (-0.013, 0.013)]
    iy, iz = idler5_c()
    out += [(Vector((XB, iy + d, iz)), 0.0061, 0.030) for d in (-0.011, 0.011)]
    return out


def build_geartrain(coll, M):
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    gear = lambda tag, pn, N, c, ph, x0, x1, rb: HW._ring_prism(coll, M, tag, pn, HW._gear_profile(N, N * M_G / 2, M_G, phase=ph), HW._circle(rb, 48),
                                                              x0, x1, cy=-c[1], cz=c[0], mat=M["steel"])
    # ================= промежуточные шестерни (A2050-001001)
    HW._fig(FIG_I)
    for s, pn_big in ((1, "6215-31-6160"), (-1, "6215-31-6120")):
        c = idler_c(s); P = lambda x, dy=0.0, dz=0.0: Vector((x, c[0] + dy, c[1] + dz))
        ph_big = _phase((0.0, 0.0), 36, 0.0, c, N_BIG); ph_sm = _phase(cam_c(s), 36, 0.0, c, N_SM)
        R_J, R_BU, R_HUB = 0.032, 0.036, 0.050
        PCD = [(0.0585 * math.cos(math.radians(30 + 60 * k)), 0.0585 * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
        # вал 6215-31-6431: фланец к стенке картера, шейка, два сквозных отверстия под болты
        Ls = X_PL - (XA0 - 0.003)
        bm = bmesh.new(); HF._rev(bm, P(X_PL + 0.010), -X, [(HF.TINY, 0), (0.0200, 0), (0.0200, 0.010), (0.0450, 0.010), (0.0450, 0.014), (R_J, 0.014), (R_J, 0.010 + Ls), (HF.TINY, 0.010 + Ls)], 40)
        sh = _new(coll, M, "idler_shaft", bm)
        HF._drill(sh, [(P(XA0 - 0.003, d), X, 0.0063, 0.12) for d in (-0.013, 0.013)])
        ob("idler_shaft", "6215-31-6431", sh)
        # упорные шайбы 6215-31-6131 (за малой шестернёй и перед ступицей)
        for x0 in (X_PL - 0.0042 - 0.003, XA0 - 0.003 + 0.0002):
            bm = bmesh.new(); HF._tube(bm, P(x0), X, R_J + 0.0003, 0.0460, 0.0028, 32)
            ob("idler_thrust", "6215-31-6131", _new(coll, M, "idler_thrust", bm, "bronze"))
        # малая шестерня со ступицей (сборка 6215-31-6100) и втулка 6212-31-6130
        g3 = gear("idler_gear_small", "(без номера) Gear", N_SM, c, ph_sm, XB0, XB1, R_BU)
        _add(g3, lambda b: HF._tube(b, P(XA0), X, R_BU, R_HUB, XB0 - XA0 + 0.002, 48))
        HF._drill(g3, [(P(XB0 - 0.002, dy, dz), X, 0.0052, 0.04) for dy, dz in PCD] + [(P(XB0 - 0.002, 0.0585, 0.0), X, 0.0051, 0.010)])
        ob("idler_gear_small", "(без номера) Gear", g3)
        bm = bmesh.new(); HF._tube(bm, P(XA0 + 0.0002), X, R_J + 0.0002, R_BU, XB1 - XA0 - 0.0004, 40)
        ob("idler_bushing", "6212-31-6130", _new(coll, M, "idler_bushing", bm, "bronze"))
        # большая шестерня: венец, диск, 3 окна, 6 болтов 01010-81040 и штифт 6127-21-1260 к малой
        g1 = gear("idler_gear", pn_big, N_BIG, c, ph_big, XA0, XB0 - 0.0002, R_HUB + 0.0003)
        if os.environ.get("GT_DBG"): print("G1a", len(g1.data.vertices))
        _cut(g1, lambda b: HF._tube(b, P(XA0 - 0.002), X, 0.0760, 0.1265, 0.011, 56))
        _cut(g1, lambda b: HF._tube(b, P(XA1 + 0.00003), X, 0.0764, 0.170, XB0 - XA1 + 0.001, 56))   # венец только в переднем ряду, за ним — ступица R 0,076
        _cut(g1, lambda b: HF._tube(b, P(XB0 - 0.0095), X, 0.0800, 0.1268, 0.006, 56))
        if os.environ.get("GT_DBG"): print("G1b", len(g1.data.vertices))
        HF._drill(g1, [(P(XA0 - 0.002, dy, dz), X, 0.0055, 0.040) for dy, dz in PCD] + [(P(XB0 - 0.010, 0.0585, 0.0), X, 0.0051, 0.012)]
                  + [(P(XA0 - 0.004, 0.101 * math.cos(math.radians(90 + 120 * k)), 0.101 * math.sin(math.radians(90 + 120 * k))), X, 0.018, 0.045) for k in range(3)])
        if os.environ.get("GT_DBG"): print("G1c", len(g1.data.vertices))
        HB._weld(g1)
        ob("idler_gear", pn_big, g1)
        for dy, dz in PCD:
            bm = bmesh.new(); HF._bolt(bm, P(XA0, dy, dz), -X, 0.010, 0.045)
            ob("idler_gear_bolt", "01010-81040", _new(coll, M, "idler_gear_bolt", bm))
        bm = bmesh.new(); HF._cyl(bm, P(XB0 - 0.008, 0.0585, 0.0), X, 0.0050, 0.016, 12)
        ob("idler_gear_dowel", "6127-21-1260", _new(coll, M, "idler_gear_dowel", bm))
        # пластина 6215-31-6470 и 2 болта 01011-81210 через вал в блок
        bm = bmesh.new(); HF._cyl(bm, P(XA0 - 0.009), X, 0.040, 0.006, 32)
        pl = _new(coll, M, "idler_plate", bm); HF._drill(pl, [(P(XA0 - 0.010, d), X, 0.0065, 0.01) for d in (-0.013, 0.013)])
        ob("idler_plate", "6215-31-6470", pl)
        for d in (-0.013, 0.013):
            bm = bmesh.new(); HF._bolt(bm, P(XA0 - 0.009, d), -X, 0.012, XB + 0.022 - (XA0 - 0.009))
            ob("idler_shaft_bolt", "01011-81210", _new(coll, M, "idler_shaft_bolt", bm))
    # малая промежуточная 6215-31-6500 (привод навесных агрегатов, левый ряд — положение ОЦЕНКА): шестерня, втулка, вал, пластина, 2 болта
    c = idler5_c(); P = lambda x, dy=0.0, dz=0.0: Vector((x, c[0] + dy, c[1] + dz))
    g5 = gear("idler5_gear", "(без номера) Gear", N_I5, c, _phase(idler_c(-1), N_SM, _phase(cam_c(-1), 36, 0.0, idler_c(-1), N_SM), c, N_I5), XB0, XB1, 0.030)
    ob("idler5_gear", "(без номера) Gear", g5)
    bm = bmesh.new(); HF._tube(bm, P(XB0 + 0.0002), X, 0.0262, 0.030, XB1 - XB0 - 0.0004, 32)
    ob("idler5_bushing", "6215-31-6150", _new(coll, M, "idler5_bushing", bm, "bronze"))
    bm = bmesh.new(); HF._rev(bm, P(X_PL), -X, [(HF.TINY, 0), (0.030, 0), (0.030, X_PL - XB1 - 0.0003), (0.026, X_PL - XB1 - 0.0003), (0.026, X_PL - XB0 + 0.0003), (HF.TINY, X_PL - XB0 + 0.0003)], 32)
    sh = _new(coll, M, "idler5_shaft", bm); HF._drill(sh, [(P(XB0 - 0.001, d), X, 0.0063, 0.06) for d in (-0.011, 0.011)])
    ob("idler5_shaft", "6215-31-6420", sh)
    bm = bmesh.new(); HF._cyl(bm, P(XB0 - 0.0065), X, 0.036, 0.006, 32)
    pl = _new(coll, M, "idler5_plate", bm); HF._drill(pl, [(P(XB0 - 0.008, d), X, 0.0065, 0.01) for d in (-0.011, 0.011)])
    ob("idler5_plate", "6215-31-6460", pl)
    for d in (-0.011, 0.011):
        bm = bmesh.new(); HF._bolt(bm, P(XB0 - 0.0065, d), -X, 0.012, 0.080)
        ob("idler5_bolt", "01010-81280", _new(coll, M, "idler5_bolt", bm))
    # ================= картер шестерён (A2041-003001): прокладка, картер, болты к блоку, заглушки, сальник
    HW._fig(FIG_C)
    out = outline(); pout = plate_outline(); inn = _inset(out, WALL)[::-1]
    circ = lambda c, r, n=32: [(c[1] + r * math.cos(2 * math.pi * k / n), c[0] + r * math.sin(2 * math.pi * k / n)) for k in range(n)][::-1]
    def cam_win(c, n=24):                                # окно под упорную пластину распредвала (вертикальный овал) — не шире блока
        hb, r = HB.CAM_PLATE_B + 0.006, 0.040; P = []
        for k in range(n + 1): t = math.pi * k / n; P.append((c[1] + r * math.cos(t), c[0] + hb + r * math.sin(t)))
        for k in range(n + 1): t = math.pi + math.pi * k / n; P.append((c[1] + r * math.cos(t), c[0] - hb + r * math.sin(t)))
        sg = 1 if c[1] > 0 else -1                       # окно не выходит за боковую стенку блока (иначе видна полость шестерён)
        P = [(sg * min(sg * z, HB.side_z(y) - 0.004), y) for z, y in P]
        return P[::-1]
    cam_holes = [cam_win(cam_c(s)) for s in (1, -1)]
    def plate_holes(r_extra=0.0):
        hs = list(cam_holes)
        for s in (1, -1):
            hs.append(circ(idler_c(s), 0.0203 + r_extra, 24))
        if r_extra: hs.append(circ(idler5_c(), 0.020, 24))          # болты 01010-81280 оси 6215-31-6420 проходят прокладку в блок
        if r_extra: hs += [circ((y, z), 0.018, 20) for z, y in BLOCK_PLUGS] + [circ((y, z), 0.0066, 12) for z, y in BLOCK_DOWELS]
        return hs
    bm = bmesh.new(); HF._prism_zy(bm, pout, XB - 0.001, XB, plate_holes(0.02))
    gk = _new(coll, M, "gearcase_gasket", bm, "rubber", False)
    import hd785_oilpump as HOP, hd785_pan as HPN          # маслонасос 6219-51-1000 (рис. 66) проходит сквозь заднюю стенку и днище
    HB._boolean(gk, HOP.env_bm("outer", 3.0))
    for lb in lobes():                                   # у насоса, приводов и крышки 13 прокладки нет: их фланцы лежат на стенке картера
        _cut(gk, lambda b, lb=lb: _cylx(b, XB - 0.002, XB + 0.001, lb[0], lb[2] + 0.009, 48))
    ob("gearcase_gasket", "6215-21-3821", gk, HB._vol(gk) * 1200)
    pan_taps = [(x, z) for x, z in HPN.B9 if x < XB - 0.001]          # болты поддона 01010-81035 в днища картера и крышки (M10)
    bm = bmesh.new(); HF._prism_zy(bm, out, X_JT, X_GK)
    case = _new(coll, M, "gearcase", bm, "steel_light", False)
    LB = lobes()
    for lb in LB:                                                                                       # приливы: водяной насос, приводы топливных насосов, крышка 13
        _add(case, lambda b, lb=lb: _cylx(b, X_JT, X_GK, lb[0], lb[2], 72))
    _add(case, lambda b: [HB._solid_cyl(b, (X_GK - 0.015, y, z), X, 0.013, 0.015, 24) for z, y in [lobe_pt(-1, a, EAR_R) for a in EAR_A]])   # ушки болтов 22
    _cut(case, lambda b: HF._prism_zy(b, HF._ccw(inn), X_JT - 0.01, X_PL))                              # полость шестерён
    for lb in LB:
        _cut(case, lambda b, lb=lb: _cylx(b, X_JT - 0.01, X_PL, lb[0], lb[1], 60))
    flange_pts = {lb[4]: [lobe_xy(lb, 45.0 + 90.0 * k, FLANGE_R) for k in range(4)] for lb in LB if lb[4] in ("fl", "fh")}
    _add(case, lambda b: [HB._solid_cyl(b, (X_PL - (0.010 if tag == "fl" else 0.006), y, z), X, 0.011, (0.010 if tag == "fl" else 0.006) + 0.0005, 20)
                          for tag, pts in flange_pts.items() for z, y in pts])                           # бобышки под резьбу болтов фланцев приводов
    for lb in LB:
        _cut(case, lambda b, lb=lb: _cylx(b, X_PL - 0.012, X_GK + 0.003, lb[0], R_WB, 56))
        _cut(case, lambda b, lb=lb: _cylx(b, X_GK - D_WC, X_GK + 0.003, lb[0], R_WC, 52))
    for h in plate_holes():                                                                             # окна стенки: распредвалы, валы (по одному — надёжнее)
        _cut(case, lambda b: HF._prism_zy(b, HF._ccw(h), X_PL - 0.003, X_GK + 0.003))
    _cut(case, lambda b: HF._prism_zy(b, HF._ccw([(z, y if y > YB + 0.01 else YB - 0.02) for z, y in CUT]), X_JT - 0.012, X_GK + 0.004))   # вырез под носок
    if os.environ.get("GT_DBG"): print("CASE", len(case.data.vertices), HB._vol(case))
    def lugs(b, x0, x1):
        for z, y in SHORT_BOLTS:
            if abs(z) > 0.34:
                HF._box(b, x0, x1, y - 0.012, y + 0.012, min(z - 0.010, z + 0.010) if z < 0 else ZW - 0.001, -ZW + 0.001 if z < 0 else z + 0.010)
            else:
                HF._box(b, x0, x1, (YT if abs(z) > 0.17 else Y_MID) - 0.001, y + 0.010, z - 0.012, z + 0.012)
    _add(case, lambda b: lugs(b, X_JT, X_JT + 0.020))
    if os.environ.get("GT_DBG"): print("CASE_L", len(case.data.vertices), HB._vol(case))
    holes = [(Vector((X_PL, y, z)), X, 0.0065, 0.02) for z, y in CASE_BOLTS]
    holes += [(Vector((X_JT, y, z)), X, 0.0061, 0.040 if (z, y) in LONG_BOLTS else 0.030) for z, y in LONG_BOLTS + SHORT_BOLTS]
    holes += [(Vector((X_JT, y, z)), X, 0.0061, 0.024) for z, y in B14]
    holes += [(Vector((X_GK, y, z)), -X, 0.0063, 0.012) for z, y in BLOCK_DOWELS]            # штифты 6127-21-1160 блока
    holes += [(Vector((X_GK, y, z)), -X, 0.0160, 0.012) for z, y in BLOCK_PLUGS]             # окна над пробками 6215-81-9510 в торце блока
    holes += [(Vector((X_JT, y, z)), X, 0.0070, 0.0172) for z, y in DOWELS]
    holes += [(Vector((x, YB, z)), Vector((0, 1, 0)), 0.0052, 0.0185) for x, z in pan_taps if x >= X_JT]   # резьба M10 как в блоке (r 5,2), сквозь днище 16 мм
    for s in (1, -1):
        iy, iz = idler_c(s)
        holes += [(Vector((X_PL, iy + d, iz)), X, 0.0065, 0.02) for d in (-0.013, 0.013)]
    iy, iz = idler5_c()
    holes += [(Vector((X_PL, iy + d, iz)), X, 0.0065, 0.02) for d in (-0.011, 0.011)]
    xm = (X_JT + X_PL) / 2
    def lobe_plug(lb, x, ang):                           # заглушка в стенке прилива, по радиусу от его оси
        z, y = lobe_xy(lb, ang, lb[2]); n = Vector((0, math.sin(math.radians(ang)), lb[3] * math.cos(math.radians(ang))))
        return (Vector((x, y, z)), n)
    PLUG_E = [lobe_plug(lb, xm, a) for lb in LB for a in PLUG_ANG[lb[4]]]                  # 10 по каталогу
    holes += [(p, -n, 0.0091, 0.0105) for p, n in PLUG_E]
    holes += [(Vector((X_GK - 0.016, y, z)), X, 0.0066, 0.019) for z, y in [lobe_pt(-1, a, EAR_R) for a in EAR_A]]       # болты 22 насоса
    holes += [(Vector((X_GK, y, z)), -X, 0.0052, 0.026) for z, y in [lobe_xy(LB[3], a) for a in (100.0, -80.0)]]            # M12 крышки 13
    holes += [(Vector((X_GK, y, z)), -X, 0.0052, 0.0155) for z, y in flange_pts["fh"]] + [(Vector((X_GK, y, z)), -X, 0.00425, 0.0195) for z, y in flange_pts["fl"]]   # болты корпусов приводов
    PLUG_T = [(-0.284, YT), (-0.040, Y_MID), (0.040, Y_MID), (0.284, YT)]
    holes += [(Vector(((X_JT + X_PL) / 2, yt, z)), Vector((0, -1, 0)), 0.0089, 0.011) for z, yt in PLUG_T]
    def crib(b):                                         # бобышки вокруг отверстий распредвалов и рёбра стенки (рис. A2041)
        for s in (1, -1):
            c = cam_c(s); [HF._box(b, X_PL - 0.005, X_PL + 0.0005, c[0] - 0.070, c[0] + 0.070, c[1] + d - 0.003, c[1] + d + 0.003) for d in (-0.047, 0.047)]
            HF._box(b, X_PL - 0.005, X_PL + 0.0005, -0.130, 0.060, min(s * 0.150, s * 0.158), max(s * 0.150, s * 0.158))
        HF._box(b, X_PL - 0.005, X_PL + 0.0005, 0.262, 0.270, -0.100, 0.100)
    _add(case, crib)
    _add(case, lambda b: [HB._solid_cyl(b, (X_JT, y, z), X, 0.012, X_PL - X_JT + 0.001, 20) for z, y in B14])            # стойки под болты 01010-81285
    if os.environ.get("GT_DBG"): print("CASE_C", len(case.data.vertices), HB._vol(case))
    HF._drill(case, holes)
    HB._boolean(case, HOP.env_bm("outer", 3.0))                       # проём под насос: задняя стенка и днище (открыт в поддон)
    if os.environ.get("GT_DBG"): print("CASE2", len(case.data.vertices), HB._vol(case))
    ob("gearcase", "6219-21-3110", case, HB._vol(case) * RHO_AL)
    cup = lambda b, p, a, r: HF._rev(b, Vector(p) - Vector(a) * 0.0102, a, [(HF.TINY, 0), (r, 0), (r, 0.010), (r - 0.002, 0.010), (r - 0.002, 0.002), (HF.TINY, 0.002)], 20)
    for p, n in PLUG_E:
        bm = bmesh.new(); cup(bm, p, n, 0.0090)
        ob("gearcase_plug_exp", "07046-11816", _new(coll, M, "gearcase_plug_exp", bm))
    for z, yt in PLUG_T:
        p = Vector(((X_JT + X_PL) / 2, yt, z))
        bm = bmesh.new(); HF._rev(bm, p, (0, 1, 0), [(HF.TINY, -0.0105), (0.0088, -0.0105), (0.0088, 0.0025), (0.012, 0.0025), (0.012, 0.0085), (HF.TINY, 0.0085)], 16)
        ob("gearcase_plug", "6215-81-9510", _new(coll, M, "gearcase_plug", bm))
        bm = bmesh.new(); HF._oring(bm, p + Vector((0, 0.00125, 0)), (0, 1, 0), 0.0178, 0.00125)
        ob("gearcase_plug_oring", "6215-81-9710", _new(coll, M, "gearcase_plug_oring", bm, "rubber"), 0.001)
    for z, y in CASE_BOLTS:
        bm = bmesh.new(); HF._bolt(bm, (X_PL, y, z), -X, 0.012, 0.030)
        ob("gearcase_bolt", "01010-81230", _new(coll, M, "gearcase_bolt", bm))
    # ================= передняя крышка (A2040-002001): прокладка, крышка, болты, штифты, заглушки; сальник 6245-21-3121
    HW._fig(FIG_F)
    bolt_h = lambda L, r=0.0068, n=14: [circ((y, z), r, n) for z, y in L]
    lug_poly = lambda: None
    bm = bmesh.new(); HF._prism_zy(bm, out, X_JT - 0.001, X_JT, [inn])
    gk = _new(coll, M, "frontcover_gasket", bm, "rubber", False)
    for lb in LB:
        _add(gk, lambda b, lb=lb: _cylx(b, X_JT - 0.001, X_JT, lb[0], lb[2], 72))
    _cut(gk, lambda b: HF._prism_zy(b, HF._ccw(inn), X_JT - 0.002, X_JT + 0.001))
    for lb in LB:
        _cut(gk, lambda b, lb=lb: _cylx(b, X_JT - 0.002, X_JT + 0.001, lb[0], lb[1], 60))
    _cut(gk, lambda b: [HB._solid_cyl(b, (X_JT - 0.002, y, z), X, 0.0068 if (z, y) not in DOWELS else 0.0072, 0.004, 14) for z, y in LONG_BOLTS + DOWELS])
    HB._boolean(gk, HOP.env_bm("outer", 3.0))
    ob("frontcover_gasket", "6215-21-3811", gk, HB._vol(gk) * 1200)
    XJ = X_JT - 0.001
    bm = bmesh.new(); HF._prism_zy(bm, out, X_CV1, X_CV0)
    cov = _new(coll, M, "frontcover", bm, "steel_light", False)
    _add(cov, lambda b: HF._prism_zy(b, out, X_CV0 - 0.0005, XJ, [inn]))
    _add(cov, lambda b: lugs(b, XJ - 0.012, XJ))
    for lb in LB:
        _add(cov, lambda b, lb=lb: _cylx(b, X_CV1 + 0.00003, XJ - 0.00002, lb[0], lb[2] + (0.00004 if lb[3] < 0 else 0.0), 72))
    _cut(cov, lambda b: HF._prism_zy(b, HF._ccw(inn), X_CV0, XJ + 0.002))                  # прилив не перекрывает общую полость (венец промежуточной)
    def bosses(b):                                       # прилив сальника, верхние угловые приливы приводов, рёбра (рис. A2040)
        HF._tube(b, (X_TR, 0, 0), X, 0.060, R_TR, X_CV1 - X_TR + 0.0005, 64)        # цапфа передней опоры (рис. A2250)
        for s in (1, -1):
            HF._box(b, X_CV1 - 0.012, X_CV1 + 0.0005, 0.3033, 0.3897, min(s * 0.255, s * 0.335), max(s * 0.255, s * 0.335))
            HF._box(b, X_CV1 - 0.006, X_CV1 + 0.0005, -0.130, -0.020, min(s * 0.215, s * 0.320), max(s * 0.215, s * 0.320))
    _add(cov, bosses)
    pa = HOP.L2W(HOP.mm(0, 0, 0)); PA = (pa.z, -pa.y)                 # ось насоса (y, z)
    _add(cov, lambda b: _cylx(b, -(-HOP.XC + (HOP.W_G5[2] + 3.0 + 6.0) / 1000.0), X_CV1 + 0.0005, PA, 0.033, 48))   # прилив под ступицу шестерни 5 (ОЦЕНКА)
    def ribs(b):                                         # литые рамки-рёбра и бобышки болтов на лицевой стенке (рис. A2040)
        fr = lambda z0, z1, y0, y1, t=0.007: HF._prism_zy(b, HF._ccw([(z0, y0), (z1, y0), (z1, y1), (z0, y1)]), X_CV1 - 0.005, X_CV1 + 0.0005,
                                                           [[(z0 + t, y0 + t), (z0 + t, y1 - t), (z1 - t, y1 - t), (z1 - t, y0 + t)]])
        fr(-0.315, -0.105, -0.010, 0.135); fr(0.105, 0.315, 0.020, 0.150); fr(-0.200, 0.200, 0.185, 0.215); fr(-0.090, 0.090, 0.2283, 0.2917)
        for z, y in LONG_BOLTS:
            HB._solid_cyl(b, (X_CV1 - 0.004, y, z), X, 0.0125, 0.0045, 20)
    _add(cov, ribs)
    for s in (1, -1):                                   # приливы под пластины осей 6215-31-6470 и головки болтов шестерни (ряд A у стенки, ОЦЕНКА)
        _add(cov, lambda b, s=s: _cylx(b, X_CV1 - 0.018, X_CV1 + 0.0005, idler_c(s), 0.078, 64))
    _add(cov, lambda b: [HB._solid_cyl(b, (X_CV0 - 0.001, y, z), X, 0.012, XJ - X_CV0 + 0.001, 20) for z, y in B14])      # стойки длинных болтов крышки 12
    def cuts(b):
        _cylx(b, X_TR - 0.01, X_CV0 + 0.01, (0, 0), 0.0655, 60)          # 60 граней: вершины не совпадают с трубой цапфы (64) — было 6 открытых рёбер
        for k in range(6):                               # резьба M12 болтов 01011-81230/81245 цапфы (в общем вырезе: сверловкой после
            a = math.radians(30 + 60 * k)                # выреза огибающей насоса в одном отверстии оставались 2 «крышки», nm 18)
            _cylx(b, X_TR - 0.002, X_TR + 0.024, (TR_PCD * math.cos(a), TR_PCD * math.sin(a)), 0.0061, 16)
        _cylx(b, X_CV1 - 0.02, X_CV0 + 0.01, C12, 0.020, 32)                                 # окно под крышкой 6215-21-1850
        for s in (1, -1):
            HF._prism_zy(b, HF._ccw([(s * 0.266, 0.380), (s * 0.324, 0.3803), (s * 0.2952, 0.312)]), X_CV1 - 0.02, X_CV1 - 0.004)
    _cut(cov, cuts)
    for s in (1, -1):
        _cut(cov, lambda b, s=s: _cylx(b, X_CV1 - 0.015, X_CV0 + 0.002, idler_c(s), 0.072, 64))
    for lb in LB:
        _cut(cov, lambda b, lb=lb: _cylx(b, X_CV0 - 0.00004, XJ + 0.002, lb[0], lb[1] + (0.00003 if lb[3] < 0 else 0.0), 60))
    _add(cov, lambda b: _cylx(b, X_CV1 - 0.0095, X_CV1 + 0.0005, fpl_c(), 0.032, 48))                  # колпак над гайкой шестерни привода насоса L.H.
    _cut(cov, lambda b: _cylx(b, X_CV1 - 0.0055, X_CV0 + 0.001, fpl_c(), 0.024, 40))
    HB._boolean(cov, HOP.env_bm("outer", 3.0))                        # проём под насос и шестерню 5 в днище, карман ступицы в приливе
    holes = [(Vector((X_CV1 - 0.006, y, z)), X, 0.0066, 0.08) for z, y in LONG_BOLTS]
    holes += [(Vector((XJ - 0.013, y, z)), X, 0.0066, 0.02) for z, y in SHORT_BOLTS]
    holes += [(Vector((X_C12, y, z)), X, 0.0066, XJ - X_C12 + 0.002) for z, y in B14] + [(Vector((X_C12, B15[1], B15[0])), X, 0.0061, 0.016)]
    holes += [(Vector((X_CV1, y, z)), X, 0.0031, 0.010) for z, y in PTR]
    holes += [(Vector((XJ + 0.001, y, z)), -X, 0.0070, 0.0172) for z, y in DOWELS]
    holes += [(Vector((x, YB, z)), Vector((0, 1, 0)), 0.0052, 0.0185) for x, z in pan_taps if x < X_JT]
    xf = (X_CV0 + XJ) / 2
    PLUG_F = [lobe_plug(lb, xf, a) for lb in LB for a in ((22.0,) if lb[4] in ("wp", "fl") else (-32.0, 28.0))]
    holes += [(p, -n, 0.0091, 0.0105) for p, n in PLUG_F]
    holes += [(Vector(((X_CV0 + XJ) / 2, Y_MID, 0.030)), Vector((0, -1, 0)), 0.0091, 0.0105)]
    HF._drill(cov, holes)
    bm = bmesh.new(); bm.from_mesh(cov.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(cov.data); bm.free()   # двойные вершины на кромке расточки цапфы (6 открытых рёбер)
    ob("frontcover", "6219-21-3210", cov, HB._vol(cov) * RHO_AL)
    for p, n in PLUG_F:
        bm = bmesh.new(); cup(bm, p, n, 0.0090)
        ob("frontcover_plug_exp", "07046-11816", _new(coll, M, "frontcover_plug_exp", bm))
    bm = bmesh.new(); cup(bm, ((X_CV0 + XJ) / 2, Y_MID, 0.030), (0, 1, 0), 0.0090)
    ob("frontcover_plug_exp", "07046-11816", _new(coll, M, "frontcover_plug_exp", bm))
    for k, (z, y) in enumerate(LONG_BOLTS):
        L, pn = (0.090, "01010-81290") if (abs(z), y) == (0.337, -0.120) or z == 0.0 else (0.075, "01010-81275")
        bm = bmesh.new(); HF._bolt(bm, (X_CV1 - 0.004, y, z), -X, 0.012, L + 0.004)
        ob("frontcover_bolt", pn, _new(coll, M, "frontcover_bolt", bm))
    for k, (z, y) in enumerate(SHORT_BOLTS):
        L, pn = (0.045, "01011-81245") if abs(z) < 0.1 else (0.030, "01011-81230")
        bm = bmesh.new(); HF._bolt(bm, (XJ - 0.012, y, z), -X, 0.012, L)
        ob("frontcover_bolt", pn, _new(coll, M, "frontcover_bolt", bm))
    for z, y in DOWELS:
        bm = bmesh.new(); HF._cyl(bm, (X_JT - 0.017, y, z), X, 0.0070, 0.034, 16)
        ob("frontcover_dowel", "04020-01434", _new(coll, M, "frontcover_dowel", bm))
    HW._fig(FIG_C)
    bm = bmesh.new(); HF._rev(bm, (X_TR + 0.0005, 0, 0), X, [(0.0503, 0), (0.0654, 0), (0.0654, 0.012), (0.0600, 0.012), (0.0600, 0.003), (0.0540, 0.003), (0.0503, 0.009)], 64)
    ob("front_seal", "6245-21-3121", _new(coll, M, "front_seal", bm, "rubber"), 0.15)
    # крышка-кольцо цапфы 6219-21-3510 + 6 болтов 01010-81225 с шайбами 01643-31232
    tr = [(TR_PCD * math.cos(math.radians(30 + 60 * k)), TR_PCD * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    bm = bmesh.new(); HF._tube(bm, (X_TR, 0, 0), -X, 0.0600, 0.1000, 0.006, 64)
    rt = _new(coll, M, "trunnion_cover", bm); HF._drill(rt, [(Vector((X_TR - 0.006, y, z)), X, 0.0066, 0.006) for y, z in tr])
    ob("trunnion_cover", "6219-21-3510", rt)
    for y, z in tr:
        bm = bmesh.new(); HF._tube(bm, (X_TR - 0.006, y, z), -X, 0.0063, 0.0110, 0.0025, 16)
        ob("trunnion_washer", "01643-31232", _new(coll, M, "trunnion_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (X_TR - 0.0085, y, z), -X, 0.012, 0.025)
        ob("trunnion_bolt", "01010-81225", _new(coll, M, "trunnion_bolt", bm))
    # крышка 6219-21-1810 окна слева вверху (+z, зеркально приводу топливного насоса R.H.: тот же поясок Ø100) с кольцом 07000-72100, болты 01010-81230 / 81235, шайбы 01643-31232
    cy, cz = LB[3][0]; ce = [lobe_xy(LB[3], a) for a in (100.0, -80.0)]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(HF_hull([(cz, cy, 0.064)] + [(z, y, 0.015) for z, y in ce])), X_GK, X_GK + 0.009, [circ((y, z), 0.0068, 14) for z, y in ce])
    HF._rev(bm, (X_GK + 0.0001, cy, cz), -X, [(HF.TINY, 0), (R_WB - 0.0004, 0), (R_WB - 0.0004, 0.007), (HF.TINY, 0.007)], 48)
    ob("gearcase_cover13", "6219-21-1810", _new(coll, M, "gearcase_cover13", bm, "steel", False))
    bm = bmesh.new(); HF._oring(bm, (X_GK - 0.0023, cy, cz), X, 2 * R_WB + 0.0002, 0.00225)
    ob("gearcase_cover13_oring", "07000-72100", _new(coll, M, "gearcase_cover13_oring", bm, "rubber"), 0.004)
    for (z, y), L, pn in zip(ce, (0.030, 0.035), ("01010-81230", "01010-81235")):
        bm = bmesh.new(); HF._tube(bm, (X_GK + 0.009, y, z), X, 0.0065, 0.0120, 0.0025, 24)
        ob("gearcase_cover13_washer", "01643-31232", _new(coll, M, "gearcase_cover13_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (X_GK + 0.0115, y, z), X, 0.012, 0.030)
        ob("gearcase_cover13_bolt", pn, _new(coll, M, "gearcase_cover13_bolt", bm))
    # крышка 6215-21-1850 (пятиугольная) + 4 болта 01010-81285 + болт 01010-81225
    p12 = HF._ccw([(0.228, -0.110), (0.320, -0.1103), (0.3203, -0.030), (0.290, -0.022), (0.258, -0.0223), (0.2283, -0.030)])
    bm = bmesh.new(); HF._prism_zy(bm, p12, X_C12 - 0.006, X_C12, [circ((y, z), 0.0068, 14) for z, y in B14 + [B15]])
    ob("gearcase_cover12", "6215-21-1850", _new(coll, M, "gearcase_cover12", bm, "steel", False))
    for z, y in B14:
        bm = bmesh.new(); HF._bolt(bm, (X_C12 - 0.006, y, z), -X, 0.012, 0.085)
        ob("gearcase_cover12_bolt", "01010-81285", _new(coll, M, "gearcase_cover12_bolt", bm))
    bm = bmesh.new(); HF._bolt(bm, (X_C12 - 0.006, B15[1], B15[0]), -X, 0.012, 0.025)
    ob("gearcase_cover12_bolt", "01010-81225", _new(coll, M, "gearcase_cover12_bolt", bm))
    # указатель ВМТ 6215-21-3350 + 2 болта 01435-00610: основание на крышке, стрелка к ободу демпфера
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw([(0.150, -0.030), (0.186, -0.0303), (0.1863, 0.002), (0.150, 0.0023)]), X_CV1 - 0.002, X_CV1, [circ((y, z), 0.0034, 10) for z, y in PTR])
    HF._prism_zy(bm, HF._ccw([(0.186, -0.0195), (0.1995, -0.0198), (0.1998, -0.0045), (0.186, -0.0048)]), X_CV1 - 0.002, X_CV1)
    HF._prism_zy(bm, HF._ccw([(0.1975, -0.020), (0.1995, -0.0203), (0.1998, -0.004), (0.1975, -0.0043)]), X_CV1 - 0.089, X_CV1 - 0.002)
    ob("timing_pointer", "6215-21-3350", _new(coll, M, "timing_pointer", bm, "steel", False))
    for z, y in PTR:
        bm = bmesh.new(); HF._rev(bm, (X_CV1 - 0.002, y, z), -X, [(HF.TINY, 0), (0.007, 0), (0.007, 0.0012), (HF.TINY, 0.0012)], 16); HF._bolt(bm, (X_CV1 - 0.003, y, z), -X, 0.006, 0.010)
        ob("timing_pointer_bolt", "01435-00610", _new(coll, M, "timing_pointer_bolt", bm))
    return coll
