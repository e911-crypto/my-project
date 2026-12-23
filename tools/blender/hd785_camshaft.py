"""Распределительные валы двигателя SAA12V140E-3 — каталог A2410-001001 «Camshaft» (рисунок 63). Версия 2, 23.12.2026.

Состав: вал правый (поз. 1, без номера, сборка 6215-41-1100), шестерня 6215-41-1130 (2), шпонка 04010-00725 (3), упорная пластина 6210-41-1131 (4);
вал левый (5, сборка 6215-41-1200), шестерня 6210-41-1120 (6), шпонка (7), пластина (8); болты 01437-01220 ×4 (9).

Источники: рис. 63 (шейки, кулачки, хвостовик), фото 6215-41-1130 (шестерня: 4 круглых окна, ступица, паз) и 6210-41-1131 (пластина; болты в 100,4 мм
друг от друга на рис. 81 → 0,2615 мм/пкс: расточка Ø52, отверстия Ø12,6), hd785_geartrain (оси, зубья, фазы), прокладка головки (места штанг).
Левый вал вращается вместе с коленвалом, правый — навстречу (через шестерню 5, рис. 40). Углы кулачков считаются из порядка работы R1-L1-R5-L5-R3-L3-R6-L6-
R2-L2-R4-L4 (табличка двигателя) и вершин подъёма 110° до / после ВМТ газообмена (ОЦЕНКА: мануал даёт только зазоры 0,35 / 0,57).
ОЦЕНКА: подъём 8,5 (вершина 29,5 — внутри шейки 29,8: вал вынимается сквозь втулки), база R 21, сердцевина R 17,3, толщина пластины 6, диск шестерни 8.
Кулачки стоят под роликами (−36,5 / +15,5 от оси цилиндра); рис. 63 даёт −33 / +15 ± 3.
"""
import math
import os
import sys

import bpy  # noqa: F401
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_helical as HE  # noqa: E402

FIG = "A2410-001001"
RHO = 7850.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
XF = -HB.X_HALF * 1e3                                    # передний торец блока, мм
R_J, R_CORE, R_BASE, LIFT, LOBE_W = 29.8, 17.3, 21.0, 8.5, 18.0
W_J, W_J1 = 40.0, 44.0                                   # ширина шеек (рис. 63)
PLATE_T, R_NECK, R_SEAT = 6.0, 25.6, 22.0
X_NOSE, X_HUB = -675.0, XF - PLATE_T - 0.7               # передний торец вала; торец ступицы у пластины
KEY_X, KEY_D, KEY_W, KEY_TOP = -655.0, 25.0, 7.0, 25.0   # шпонка-сегмент 7 × 25: верх на 3 мм выше вала
LOBES = (("in", HB.PUSH[0][0] * 1e3), ("ex", HB.PUSH[1][0] * 1e3))             # смещение кулачка от оси цилиндра в осях головки
R_ROLL, RC = 14.5, (-80.3, 129.3)                        # ролик толкателя: радиус и центр на базовой окружности (h, z), рис. 64
ORDER = ((-1, 0), (1, 0), (-1, 4), (1, 4), (-1, 2), (1, 2), (-1, 5), (1, 5), (-1, 1), (1, 1), (-1, 3), (1, 3))      # порядок работы (ряд, номер − 1)
PEAK = {"in": 110.0, "ex": -110.0}


def to_engine(sgn, h, z):
    """Точка (h, z) осей головки → (y, z) двигателя, мм."""
    L = HB.L_DECK * 1e3 + h
    return L * HB.CA - z * HB.SA, sgn * (L * HB.SA + z * HB.CA)


def lobe_angle(sgn, i, kind, turn=0.0):
    """Угол вершины кулачка (от +y к +z, рад) при повороте коленвала turn (°) от положения модели."""
    n = ORDER.index((sgn, i)); fire = sgn * HB.V_DEG / 2.0 + 120.0 * (n // 2)
    cy, cz = [v * 1e3 for v in HG.cam_c(sgn)]; ry, rz = to_engine(sgn, *RC)
    return math.atan2(rz - cz, ry - cy) - sgn * math.radians(fire + 360.0 + PEAK[kind] - turn) / 2.0


def radius(d):
    """Радиус профиля кулачка на угле d от вершины."""
    d = math.remainder(d, 2 * math.pi)
    return R_BASE + LIFT * math.exp(-(d / 0.50) ** 2)


def _put(coll, M, tag, pn, bm, mat="steel", smooth=True):
    o = HF._obj(coll, M, tag, bm, mat, RHO, smooth); return HW._mark(o, tag, pn, o["mass"])


def _one(coll, M, sgn):
    rh = sgn < 0; cy, cz = [v * 1e3 for v in HG.cam_c(sgn)]; P = lambda x, r=0.0, a=0.0: (x, cy + r * math.cos(a), cz + r * math.sin(a))
    # --- вал: хвостовик, шейка под пластину, 7 опорных шеек с канавкой, кулачки
    J = [x * 1e3 for x in HB.cam_x(sgn)]; w = [W_J1 / 2] + [W_J / 2] * 6
    prof = [(R_SEAT - 1.5, X_NOSE), (R_SEAT, X_NOSE + 1.5), (R_SEAT, X_HUB - 0.3), (R_NECK, X_HUB - 0.3), (R_NECK, XF + 0.15), (R_J - 1.0, XF + 0.15)]          # бурт позади пластины: осевой зазор 0,17 (был натяг 0,18)
    for x, b in zip(J, w):
        prof += [] if x == J[0] else [(R_CORE, x - b - 4.0), (R_CORE + 4.0, x - b), (R_J - 1.0, x - b)]
        prof += [(R_J, x - b + 1.0), (R_J, x - 2.0), (R_J - 1.5, x - 1.2), (R_J - 1.5, x + 1.2), (R_J, x + 2.0), (R_J, x + b - 1.0), (R_J - 1.0, x + b)]
        prof += [] if x == J[-1] else [(R_CORE + 4.0, x + b), (R_CORE, x + b + 4.0)]
    bm = bmesh.new(); HG.solid_rev(bm, Vector(P(0.0)) / 1e3, X, [(r / 1e3, x / 1e3) for r, x in prof], 72); GC._norm(bm)
    b = bmesh.new()
    for i in range(HB.NBANK):
        for kind, dx in LOBES:
            a0 = lobe_angle(sgn, i, kind); x = HB.bank_x(i, sgn) * 1e3 + sgn * dx
            q = [(cz + radius(t - a0) * math.sin(t), cy + radius(t - a0) * math.cos(t)) for t in (2 * math.pi * k / 120 for k in range(120))]
            HF._prism_zy(b, HF._ccw([(u / 1e3, v / 1e3) for u, v in q]), (x - LOBE_W / 2) / 1e3, (x + LOBE_W / 2) / 1e3)
    GC.bool_mf(bm, GC._norm(b), "UNION")

    def key(q, e):                                       # диск Ø25 с лыской: центр на 1,5 мм выше верха шпонки
        r = KEY_D / 2 + e; yc = cy + KEY_TOP + 1.5; a = math.asin((1.5 - e) / r)
        pts = [(KEY_X + r * math.cos(t), yc + r * math.sin(t)) for t in (math.pi - (-a) + (math.pi - 2 * a) * k / 24 for k in range(25))]
        HF._prism_uv(q, Vector((0, 0, cz - KEY_W / 2 - e)) / 1e3, X, Y, Z, HF._ccw([(u / 1e3, v / 1e3) for u, v in pts]), (KEY_W + 2 * e) / 1e3, [])
    b = bmesh.new(); key(b, 0.03); GC.bool_mf(bm, GC._norm(b))
    HG._drill_bm(bm, [(P(X_NOSE), X, 4.2, 14.0)], 24)
    _put(coll, M, "camshaft", "(без номера) Camshaft,R.H." if rh else "(без номера) Camshaft,L.H", bm)
    bm = bmesh.new(); key(bm, 0.0); _put(coll, M, "cam_key", "04010-00725", bm, smooth=False)
    # --- шестерня: обод, диск 8,3 мм с четырьмя окнами Ø27, ступица, паз под шпонку
    side = "cam_R" if rh else "cam_L"; xf, xb = HG.W_CAMG
    body = HE.rnd([(76.0, xf), (73.0, xf + 5.0), (33.5, xf + 5.0), (32.7, xf), (R_SEAT + 1.0, xf), (R_SEAT + 0.02, xf + 1.0), (R_SEAT + 0.02, X_HUB - 1.0), (R_SEAT + 1.0, X_HUB), (31.7, X_HUB), (32.7, X_HUB - 1.0),
                   (32.7, xb - 4.0), (73.0, xb - 4.0), (76.0, xb)], {1: 3.0, 2: 2.0, 10: 3.0, 11: 3.0})
    bm = HE.gear(HG.N_CAM, HG.HAND[side], HG.phases()[side], HG.XR, xf, xb, (cy, cz), body); by, bz = HB.CAM_PLATE_BOLTS[sgn][0]; a0 = math.atan2(bz * 1e3 - cz, by * 1e3 - cy)
    HG._drill_bm(bm, [(P(xf, 48.5, a0 + math.radians(90 * k)), X, 13.5, 24.0) for k in range(4)], 40)                  # сквозь окна снимаются болты пластины
    b = bmesh.new(); HF._box(b, (xf - 5) / 1e3, (X_HUB + 5) / 1e3, (cy + R_SEAT - 4) / 1e3, (cy + KEY_TOP + 0.25) / 1e3, (cz - KEY_W / 2 - 0.03) / 1e3, (cz + KEY_W / 2 + 0.03) / 1e3); GC.bool_mf(bm, GC._norm(b))
    _put(coll, M, "cam_gear", "6215-41-1130" if rh else "6210-41-1120", bm)
    # --- упорная пластина (фото 6210-41-1131-02) и два болта в торец блока
    from shapely.geometry import Point
    from shapely.ops import unary_union
    B = [(q[1] * 1e3, q[0] * 1e3) for q in HB.CAM_PLATE_BOLTS[sgn]]
    hull = unary_union([Point(cz, cy).buffer(40.0, 32)] + [Point(*q).buffer(15.0, 16) for q in B]).convex_hull; ring = lambda c, r, n: [(c[0] + r * math.sin(-2 * math.pi * k / n), c[1] + r * math.cos(2 * math.pi * k / n)) for k in range(n)]
    m = lambda L: [(u / 1e3, v / 1e3) for u, v in L]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(m(list(hull.exterior.coords)[:-1])), (XF - PLATE_T) / 1e3, (XF - 0.02) / 1e3, holes=[m(ring((cz, cy), 26.0, 64)), m(ring(B[0], 6.3, 28)), m(ring(B[1], 6.3, 28))])
    _put(coll, M, "cam_thrust_plate", "6210-41-1131", bm, smooth=False)
    for z, y in B:
        bm = bmesh.new(); HF._bolt(bm, Vector((XF - PLATE_T, y, z)) / 1e3, -X, 0.012, 0.020); _put(coll, M, "cam_bolt", "01437-01220", bm)


def build_camshaft(coll, M):
    HW._fig(FIG)
    for sgn in (-1, 1): _one(coll, M, sgn)
    return coll
