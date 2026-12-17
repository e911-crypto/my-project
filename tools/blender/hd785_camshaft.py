"""Распределительные валы двигателя SAA12V140E-3 — каталог A2410-001001 «Camshaft» (рисунок 63).

Состав по каталогу: вал правый (поз. 1, без номера, сборка 6215-41-1100), шестерня 6215-41-1130 (2), шпонка 04010-00725 (3),
упорная пластина 6210-41-1131 (4); вал левый (5, сборка 6215-41-1200), шестерня 6210-41-1120 (6), шпонка (7), пластина (8);
болты 01437-01220 ×4 (9) — по два на пластину.

По рисунку 63 валы стоят В БЛОКЕ (по одному на ряд, с наружной стороны ряда) и вставляются спереди: ось — в канале блока
(hd785_block.cam_center), 7 опорных шеек во втулках 6210-21-1491, между шейками — по два кулачка на цилиндр (впуск и выпуск;
толкателей 6210-41-2320 — 24, рис. A2411-001001). Передняя шейка широкая; за ней шейка под овальную упорную пластину
(прикручена двумя болтами к переднему торцу блока), затем посадка шестерни со шпонкой. Шестерня — с четырьмя окнами
(через них доступ к болтам пластины) и ступицей, которая держит вал от осевого смещения о пластину.

ОЦЕНКА: шейка Ø59,6 (втулка Ø60), вершина кулачка не выше шейки (вал проходит сквозь втулки при установке), подъём 8,5 мм,
углы кулачков — половина угла колена ± 55°; шестерня z = 36, m = 4 (на рисунке Ø ≈ 2,4 Ø шейки); болты М12 × 20 по номеру.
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
import hd785_crank as HCR  # noqa: E402

FIG = "A2410-001001"
RHO = 7850.0
R_J = HB.CAM_R - 0.004 - 0.0002          # шейка во втулке (втулка: внутр. радиус CAM_R − 4 мм)
R_CORE, R_BASE, LIFT, LOBE_W = 0.018, 0.021, 0.0085, 0.020
LOBES = (('ex', -0.016, 55.0, 0.0085), ('in', -0.038, -55.0, 0.0032))      # клапан, смещение от оси цилиндра (в осях головки), фаза, подъём (ОЦЕНКА)
XF = -HB.X_HALF                          # передний торец блока
PLATE_T = 0.006
R_NECK, R_SEAT = 0.0238, 0.020
X_SEAT0 = -0.688
X_G0, X_G1 = -0.683, -0.653              # венец шестерни
X_HUB1 = XF - PLATE_T - 0.0004           # торец ступицы у пластины
X_END = HB.X_HALF - 0.012                # задний торец вала (перед заглушкой канала)
GEAR_N, GEAR_M = 36, 0.004
KEY_W, KEY_L, KEY_H = 0.007, 0.022, 0.008
X = Vector((1, 0, 0))


def _lobe_poly(cy, cz, ang, LIFT=LIFT):
    """Профиль кулачка (z, y) вокруг оси (cy, cz): базовая окружность + вершина под углом ang (от +y к +z)."""
    pts = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        d = (t - ang + math.pi) % (2 * math.pi) - math.pi
        r = R_BASE + LIFT * math.exp(-(d / 0.50) ** 2)
        pts.append((cz + r * math.sin(t), cy + r * math.cos(t)))
    return pts


def _one(coll, M, sgn, rh):
    c = HB.cam_center(sgn); cy, cz = c.y, c.z
    P = lambda x: Vector((x, cy, cz))
    # --- вал: шейки и ступени — тело вращения, кулачки — призмы (объединение)
    prof = [(HF.TINY, X_SEAT0), (R_SEAT - 0.001, X_SEAT0), (R_SEAT, X_SEAT0 + 0.001), (R_SEAT, XF - PLATE_T - 0.0003), (R_NECK, XF - PLATE_T - 0.0003),
            (R_NECK, XF + 0.0005), (R_J, XF + 0.0005), (R_J, HB.MAIN_X[0] + 0.020)]
    for j in range(1, 7):
        x = HB.MAIN_X[j]
        prof += [(R_CORE, HB.MAIN_X[j - 1] + 0.020), (R_CORE, x - 0.020), (R_J, x - 0.020), (R_J, x + 0.020)]
    prof += [(R_CORE, HB.MAIN_X[6] + 0.020), (R_CORE, X_END), (HF.TINY, X_END)]
    bm = bmesh.new(); HF._rev(bm, (0, cy, cz), X, prof, 48)
    cam = HF._obj(coll, M, "camshaft", bm, "steel", RHO, True)
    bm = bmesh.new()
    for i in range(HB.NBANK):
        base = (HCR.PIN_ANG[i] - sgn * HB.ALPHA) / 2
        for kind, dx, da, lift in LOBES:
            x = HB.bank_x(i, sgn) + sgn * dx
            HF._prism_zy(bm, HF._ccw(_lobe_poly(cy, cz, base + math.radians(da), lift)), x - LOBE_W / 2, x + LOBE_W / 2)
    HB._boolean(cam, bm, "UNION")
    kx0, kx1 = (X_G0 + X_G1 - KEY_L) / 2, (X_G0 + X_G1 + KEY_L) / 2
    ky0 = cy + R_SEAT - (KEY_H - 0.003)
    bm = bmesh.new(); HF._box(bm, kx0 - 0.0001, kx1 + 0.0001, ky0 - 0.0001, cy + R_SEAT + 0.01, cz - KEY_W / 2 - 0.0001, cz + KEY_W / 2 + 0.0001); HB._boolean(cam, bm)
    nm = "(без номера) Camshaft,R.H." if rh else "(без номера) Camshaft,L.H"
    HW._mark(cam, "camshaft", nm, HB._vol(cam) * RHO)
    # --- шестерня с окнами и ступицей, паз под шпонку
    gear = HW._ring_prism(coll, M, "cam_gear", "6215-41-1130" if rh else "6210-41-1120", HW._gear_profile(GEAR_N, GEAR_N * GEAR_M / 2, GEAR_M),
                          HW._circle(R_SEAT + 0.0004, 48), X_G0, X_G1, cy=-cz, cz=cy, mat=M["steel"])
    bm = bmesh.new(); HF._tube(bm, P(X_G1 - 0.003), X, R_SEAT + 0.0004, 0.0287, X_HUB1 - X_G1 + 0.003, 40); HB._boolean(gear, bm, "UNION")
    HF._drill(gear, [(P(X_G0) + Vector((0, 0.044 * math.cos(a), 0.044 * math.sin(a))), X, 0.0125, X_G1 - X_G0)
                     for a in (math.radians(41 + 90 * k) for k in range(4))])
    bm = bmesh.new(); HF._box(bm, X_G0 - 0.01, X_HUB1 + 0.01, cy + R_SEAT - 0.002, cy + R_SEAT + 0.0032, cz - KEY_W / 2 - 0.0001, cz + KEY_W / 2 + 0.0001); HB._boolean(gear, bm)
    gear["mass"] = float(HB._vol(gear) * RHO)
    bm = bmesh.new(); HF._box(bm, kx0, kx1, ky0, ky0 + KEY_H, cz - KEY_W / 2, cz + KEY_W / 2); HB._part(coll, M, "cam_key", "04010-00725", bm, smooth=False)
    # --- упорная пластина (овал с тремя отверстиями) и два болта в передний торец блока
    b = HB.CAM_PLATE_B
    out = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        yy, zz = 0.036 * math.cos(t), 0.036 * math.sin(t)
        r_ear = 0.014
        for s in (1, -1):                                   # ушки болтов сверху и снизу
            ey, ez = s * b + r_ear * math.cos(t), r_ear * math.sin(t)
            if s * math.cos(t) > 0 and abs(ey) > abs(yy):
                yy, zz = ey, ez
        zc = cz + zz; sg = 1 if cz > 0 else -1
        out.append((sg * min(sg * zc, HB.side_z(cy + yy) - 0.007), cy + yy))   # пластина лежит на торце блока, за стенку не выходит
    hole = lambda y0, r: [(cz + r * math.sin(-2 * math.pi * k / 24), y0 + r * math.cos(2 * math.pi * k / 24)) for k in range(24)]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(out), XF - PLATE_T, XF - 0.0001, holes=[hole(cy, R_NECK + 0.0007), hole(cy + b, 0.0065), hole(cy - b, 0.0065)])
    HB._part(coll, M, "cam_thrust_plate", "6210-41-1131", bm, smooth=False)
    for s in (1, -1):
        bm = bmesh.new(); HF._bolt(bm, Vector((XF - PLATE_T, cy + s * b, cz)), -X, 0.012, PLATE_T + 0.014)
        HB._part(coll, M, "cam_bolt", "01437-01220", bm)


def build_camshaft(coll, M):
    HW._fig(FIG)
    _one(coll, M, +1, True)
    _one(coll, M, -1, False)
    return coll
