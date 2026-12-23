"""Коленчатый вал двигателя SAA12V140E-3 — каталог A2310-001001 «Crankshaft» (рисунок 59).

Состав по каталогу (стандартные размеры): коленвал (поз. 1, без номера, в сборе 6219-31-1100), шестерня 6215-31-1140 (2),
шпонка 04010-00728 (3), вкладыши коренные №1, 2, 3, 5, 6, 7 — верхние ×6 (4) и нижние ×6 (5), №4 — верхний (6) и нижний (7),
упорные полукольца ×3 (8). Ремонтные размеры вкладышей (0,25–1,00 мм) — альтернативы, не строятся.

23.12.2026 — построено заново по замеру рисунка 59 (таблица docs/measure/crankshaft_A2310.md): точная изометрия, 0,4558 пкс/мм (шаг шеек
199 мм), окружности подобраны по пикселям (tools/hd785_dev/engine/hough59.py). Было: шейки Ø123 / Ø90, противовес R 130, щека 20, носок Ø100,
прямозубая шестерня z 36 — ОЦЕНКИ; колена 2…5 стояли зеркально порядку работы.
  * коренные Ø150 × 60 между щёк, шатунные Ø100 × 91,5, щека 23,75 мм; противовес R 184 только у колен 1, 3, 4, 6 (8 щёк из 12) и
    смещён от плоскости колена: центр 150° у колен 1, 6 и 330° у колен 3, 4 (рис. 59: 146° и 329°; внутренний момент половины вала от колен 0 / 240 / 120° уравновешивается парой 150° / 330°), у колен 2 и 5 щека — обойма R 95, бурты у щёк R 90,5 и R 58, галтели;
  * колена (от +y к левому борту +z): 1 и 6 — 0°, 2 и 5 — 240°, 3 и 4 — 120°; вращение +y → +z (по часовой спереди) — порядок работы
    шильдика R1-L1-R5-L5-R3-L3-R6-L6-R2-L2-R4-L4;
  * носок Ø110 с 6 резьбами М20 на R 38 (30° + 60°k), штифтом Ø10 на R 42 сверху и центральным отверстием; посадка шестерни Ø125, уступ Ø142,6;
  * задний фланец Ø182 длиной 65 (бурт Ø187 × 8), 10 резьб М20 и штифт 04020-01228 — ОЦЕНКА (на рис. 59 торец не виден);
  * масло: поперечное сверление каждой коренной шейки под 64° и косые каналы от него к шатунным (по два на шейку, 35° от колена).
ОЦЕНКА: радиусы галтелей, фаски, Ø каналов 8 мм, глубины резьб.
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
import hd785_engine_geom as G  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_helical as HE  # noqa: E402
import hd785_ext_lib as X  # noqa: E402

FIG = "A2310-001001"
RHO = 7850.0
PITCH = G.PITCH
MAIN_X = HB.MAIN_X
PIN_X = [(MAIN_X[j] + MAIN_X[j + 1]) / 2 for j in range(6)]
PIN_ANG = [math.radians(a) for a in (0, 240, 120, 120, 240, 0)]
R_CRANK = G.STROKE / 2
SHELL_T = 0.0035
R_MAIN = HB.R_SADDLE - SHELL_T          # 0,075
R_PIN = 0.050
MAIN_L = 0.060                          # между щеками
PIN_L = 0.0915                          # два шатуна по 43 мм
WEB_T = (PITCH - MAIN_L - PIN_L) / 2    # 23,75 мм
R_CW, R_WEB0 = 0.182, 0.095            # противовес: подбор по пикселям рис. 59 — 182 ± 1 (было 184 ± 3); щека без противовеса (колена 2 и 5)
CW = (1, 0, -1, -1, 0, 1)               # сторона противовеса в осях колена (+1 — к +z при колене вверх), 0 — нет
R_COL_M, R_COL_P, H_COL = 0.0905, 0.058, 0.002      # шлифованные бурты щёк у коренной и шатунной шеек
SHELL_W = 0.048
X_NOSE = -0.7797                        # передний торец носка
X_SEAT, X_STEP, X_J1 = -0.705, -0.666, -0.623       # начало посадки шестерни, уступ (упор шестерни), начало шейки 1
R_NOSE, R_SEAT, R_STEP = 0.055, 0.0625, 0.0713
X_GEAR0, X_GEAR1 = (v / 1e3 for v in HG.W_CRG)      # шестерня: задний торец на уступе
X_FL0 = HB.X_HALF + HB.TH_T + 0.0003    # задний фланец: упорный торец
X_REAR = 0.7000                         # привалочная плоскость маховика
R_FLANGE, R_FL_COL = 0.091, 0.0935
FW_PCD_R, FW_BOLT_R, FW_N = 0.060, 0.0102, 10
NOSE_PCD_R, NOSE_BOLT_R, NOSE_PH = 0.038, 0.0089, math.pi / 6       # М20 (сверло 17,5)
DOWEL_R, DOWEL_A = 0.042, 0.0           # штифт шкива 04020-01024
KEY_W, KEY_D, KEY_H, KEY_IN = 0.007, 0.028, 0.011, 0.008    # 04010-00728: сегментная шпонка 7 × Ø28 × 11 (JIS B 1301), в валу 8 мм
X_KEY = (X_GEAR0 + X_GEAR1) / 2
A_MAIN, A_PIN, R_OIL = math.radians(64), math.radians(35), 0.004     # масляные отверстия
# половина контура щеки (z, y) для колена вверх: головка у шатунной шейки, талия, плечи противовеса (рис. 59, передняя щека 1)
WEB = [(0.030, 0.143), (0.041, 0.139), (0.052, 0.127), (0.060, 0.109), (0.067, 0.080), (0.071, 0.050), (0.078, 0.025), (0.090, 0.014), (0.105, 0.010),
       (0.146, -0.008), (0.160, -0.024), (0.169, -0.045), (0.172, -0.066)]
WEB_B = [(0.030, 0.143), (0.041, 0.139), (0.052, 0.127), (0.060, 0.109), (0.067, 0.080), (0.071, 0.050), (0.080, 0.020), (0.087, -0.015), (0.084, -0.048),
         (0.073, -0.078), (0.059, -0.108), (0.043, -0.158), (0.034, -0.172), (0.020, -0.1829)]      # другая сторона той же щеки: противовес кончается за осью
WEB0 = [(0.020, 0.140), (0.036, 0.130), (0.049, 0.116), (0.0575, 0.098), (0.0605, 0.082), (0.067, 0.066), (0.0755, 0.042), (0.084, 0.018), (0.090, -0.010), (0.0885, -0.0345)]
Y_BEV, T_BEV = 0.127, 0.010             # скос головки щеки со стороны коренной шейки: на лице до y 127, полная высота с 10 мм


def pin_center(j):
    """(y, z) оси шатунной шейки j."""
    return R_CRANK * math.cos(PIN_ANG[j]), R_CRANK * math.sin(PIN_ANG[j])


def _web_poly(cw=1):
    """Контур щеки (z, y) для колена вверх, против часовой: cw = ±1 — сторона противовеса, 0 — без него."""
    A, B, R = (WEB, WEB_B, R_CW) if cw else (WEB0, WEB0, R_WEB0); a0, a1 = math.atan2(A[-1][0], -A[-1][1]), -math.atan2(B[-1][0], -B[-1][1]); n = 40
    low = [(R * math.sin(a0 + (a1 - a0) * k / n), -R * math.cos(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    L = A[:-1] + low + [(-z, y) for z, y in B[:-1][::-1]]
    return HF._ccw(X.clean([(-z, y) for z, y in L] if cw < 0 else L))


def _web(bm, x_main, x_pin, ang, cw=1):
    """Щека между плоскостями x_main (к коренной шейке) и x_pin: слои контура с фасками 1,5 мм и скосом головки."""
    P0 = _web_poly(cw); s = 1 if x_pin > x_main else -1; T = abs(x_pin - x_main); c, q = math.cos(ang), math.sin(ang); f = 0.0015
    def lay(d, off, top):
        L = X.offset(P0, off) if off else P0
        return [bm.verts.new(HF._bl(Vector((x_main + s * d, y * c - z * q, y * q + z * c)))) for z, y in ((z, min(y, top)) for z, y in L)]
    H = 0.143
    R = [lay(0.0, f, Y_BEV - f), lay(f, 0.0, Y_BEV), lay(T_BEV, 0.0, H), lay(T - f, 0.0, H), lay(T, f, H - f)]
    for A, B in zip(R, R[1:]):
        for i in range(len(A)):
            k = (i + 1) % len(A)
            if len({A[i], A[k], B[k], B[i]}) == 4: bm.faces.new((A[i], A[k], B[k], B[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])


def _fil(r0, t0, r1, sgn, rad, n=5):
    """Галтель от шейки (r0) к бурту: точки (r, t); t0 — плоскость бурта, sgn +1 — бурт в сторону +t."""
    return [(r0 + rad - rad * math.cos(math.pi / 2 * k / n), t0 - sgn * rad + sgn * rad * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)] + [(r1, t0)]


def _arc_shell(bm, x0, x1, ri, ro, a0, a1, n=24):
    """Полукольцо: угол от +y к +z, a0…a1 (рад)."""
    def P(x, r, a):
        return bm.verts.new(HF._bl(Vector((x, r * math.cos(a), r * math.sin(a)))))
    R = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        R.append((P(x0, ri, a), P(x0, ro, a), P(x1, ro, a), P(x1, ri, a)))
    for k in range(n):
        A, B = R[k], R[k + 1]
        for q in range(4):
            bm.faces.new((A[q], A[(q + 1) % 4], B[(q + 1) % 4], B[q]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])


def build_crank(coll, M):
    HW._fig(FIG)
    EX = Vector((1, 0, 0)); e = 0.004; fm, fp = 0.0045, 0.0045         # e — заход шеек в щёки; галтели
    bm = bmesh.new()
    for j, x in enumerate(MAIN_X):
        f, b = x - MAIN_L / 2, x + MAIN_L / 2                           # плоскости щёк
        cf = _fil(R_MAIN, f + H_COL, R_COL_M, -1, fm)[::-1]; cb = _fil(R_MAIN, b - H_COL, R_COL_M, 1, fm)
        pr = [(R_COL_M, f - e)] + cf + cb + [(R_COL_M, b + e)]
        if j == 0:
            pr = [(R_NOSE - 0.002, X_NOSE), (R_NOSE, X_NOSE + 0.002), (R_NOSE, X_SEAT), (R_SEAT - 0.0015, X_SEAT), (R_SEAT, X_SEAT + 0.0015), (R_SEAT, X_STEP),
                  (R_STEP - 0.001, X_STEP), (R_STEP, X_STEP + 0.001), (R_STEP, X_J1), (R_MAIN - 0.001, X_J1), (R_MAIN, X_J1 + 0.001)] + cb + [(R_COL_M, b + e)]
        if j == 6:
            f7 = MAIN_X[6] - HB.BULK_T / 2 - HB.TH_T - 0.0003            # бурт упорного полукольца
            pr = [(R_COL_M, f - e)] + _fil(R_MAIN, f7, R_COL_M, -1, fm)[::-1] + _fil(R_MAIN, X_FL0, R_FL_COL - 0.001, 1, fm) + \
                 [(R_FL_COL, X_FL0 + 0.001), (R_FL_COL, X_FL0 + 0.0075), (R_FLANGE, X_FL0 + 0.0085), (R_FLANGE, X_REAR - 0.002), (R_FLANGE - 0.002, X_REAR)]
        x0 = pr[0][1]; HG.solid_rev(bm, (x0, 0, 0), (1, 0, 0), [(r, t - x0) for r, t in pr], 96)
    for j, x in enumerate(PIN_X):
        f, b = x - PIN_L / 2, x + PIN_L / 2; y, z = pin_center(j)
        pr = [(R_COL_P, f - e)] + _fil(R_PIN, f + H_COL, R_COL_P, -1, fp)[::-1] + _fil(R_PIN, b - H_COL, R_COL_P, 1, fp) + [(R_COL_P, b + e)]
        HG.solid_rev(bm, (f - e, y, z), (1, 0, 0), [(r, t - f + e) for r, t in pr], 80)
    w = bmesh.new()
    for j, x in enumerate(PIN_X):
        _web(w, MAIN_X[j] + MAIN_L / 2, x - PIN_L / 2, PIN_ANG[j], CW[j]); _web(w, MAIN_X[j + 1] - MAIN_L / 2, x + PIN_L / 2, PIN_ANG[j], CW[j])
    v0 = GC._vol(GC._norm(bm)); GC.bool_mf(bm, GC._norm(w), "UNION"); v1 = GC._vol(bm)
    # --- сверления: фланец (10 + штифт), носок (6 + штифт + центр), масло
    c = []; mm = lambda p: tuple(v * 1e3 for v in p); pc = lambda r, a: (r * math.cos(a), r * math.sin(a))
    c += [(mm((X_REAR + 0.002, *pc(FW_PCD_R, 2 * math.pi * k / FW_N))), (-1, 0, 0), FW_BOLT_R * 1e3, 42.0) for k in range(FW_N)]
    c.append((mm((X_REAR + 0.002, *pc(FW_PCD_R, math.pi / FW_N))), (-1, 0, 0), 6.1, 16.0))
    c += [(mm((X_NOSE - 0.002, *pc(NOSE_PCD_R, NOSE_PH + math.pi / 3 * k))), (1, 0, 0), NOSE_BOLT_R * 1e3, 47.0) for k in range(6)]
    c += [(mm((X_NOSE - 0.002, *pc(DOWEL_R, DOWEL_A))), (1, 0, 0), 5.05, 14.5), (mm((X_NOSE - 0.002, 0, 0)), (1, 0, 0), 8.0, 32.0)]
    for x in MAIN_X:
        y, z = pc(R_MAIN + 0.003, A_MAIN); c.append((mm((x, y, z)), (0, -math.cos(A_MAIN), -math.sin(A_MAIN)), R_OIL * 1e3, 2 * (R_MAIN + 0.003) * 1e3))
    for j, x in enumerate(PIN_X):
        y, z = pin_center(j); dy, dz = pc(R_PIN, PIN_ANG[j] + A_PIN)
        for s in (-1, 1):                                                 # косой канал: от шатунной шейки к оси коренной
            A = Vector((x + s * G.STAGGER / 2, y + dy, z + dz)); D = Vector((x + s * PITCH / 2, 0, 0)) - A; u = D.normalized()
            c.append((mm(A - u * 0.006), tuple(u), R_OIL * 1e3, (D.length + 0.006) * 1e3))
    HG._drill_bm(bm, c, 24); v2 = GC._vol(bm)
    k = bmesh.new(); yk = R_SEAT - KEY_IN + KEY_D / 2                      # паз сегментной шпонки
    HG.solid_rev(k, (X_KEY, yk, -KEY_W / 2 - 1e-5), (0, 0, 1), [(KEY_D / 2 + 5e-5, 0), (KEY_D / 2 + 5e-5, KEY_W + 2e-5)], 64); GC.bool_mf(bm, GC._norm(k)); v3 = GC._vol(bm)
    print("коленвал, л: шейки %.3f + щёки → %.3f, сверления → %.3f, паз → %.4f" % tuple(v * 1e3 for v in (v0, v1, v2, v3)))
    crank = HF._obj(coll, M, "crankshaft", bm, "steel", RHO, True)
    HW._mark(crank, "crankshaft", "(без номера) Crankshaft", v3 * RHO)
    # --- шестерня 6215-31-1140 (поз. 2): косозубая левая z 45, паз под шпонку; шпонка 04010-00728 (поз. 3)
    (xa, xb), rb = HG.W_CRG, R_SEAT * 1e3 + 0.02
    g = HE.gear(45, HG.HAND["crank"], HG.phases()["crank"], HG.XR, xa, xb, (0.0, 0.0), HE.ring_body(rb, xa, xb, HE.rp(45) - 9.0, 2.0))
    k = bmesh.new(); GC.slab(k, -KEY_W * 5e2 - 0.02, KEY_W * 5e2 + 0.02, rb - 4.0, rb + 3.3, xa - 5.0, xb + 5.0); GC.bool_mf(GC._norm(g), GC._norm(k)); vg = GC._vol(g)
    o = HF._obj(coll, M, "crank_gear", g, "steel", RHO, True); HW._mark(o, "crank_gear", "6215-31-1140", vg * RHO)
    bm = bmesh.new(); R = KEY_D / 2; t1 = math.acos((R - KEY_H) / R)       # сегмент: низ — дуга, верх — плоскость на 3 мм выше посадки
    arc = [(X_KEY + R * math.sin(t), yk - R * math.cos(t)) for t in [-t1 + 2 * t1 * q / 32 for q in range(33)]]
    vs = [[bm.verts.new(HF._bl(Vector((x, y, z)))) for x, y in arc] for z in (-KEY_W / 2, KEY_W / 2)]
    for q in range(33): r = (q + 1) % 33; bm.faces.new((vs[0][q], vs[0][r], vs[1][r], vs[1][q]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[1]); HB._part(coll, M, "crank_key", "04010-00728", bm, smooth=False)
    # --- коренные вкладыши: верхние в постели блока (канавка + 2 отверстия), нижние в крышках
    g = 0.0002
    for j, x in enumerate(MAIN_X):
        up, lo = (("main_shell_upper", "main_shell_lower") if j != 3 else ("main4_shell_upper", "main4_shell_lower"))
        bm = bmesh.new(); _arc_shell(bm, x - SHELL_W / 2, x + SHELL_W / 2, R_MAIN + g, HB.R_SADDLE - 0.0001, -math.pi / 2 + 0.003, math.pi / 2 - 0.003, 32)
        c = bmesh.new(); _arc_shell(c, x - 0.004, x + 0.004, R_MAIN - 0.002, R_MAIN + 0.0015, -math.radians(70), math.radians(70), 48); GC.bool_mf(GC._norm(bm), GC._norm(c))
        ro = HB.R_SADDLE + 0.001
        HG._drill_bm(bm, [((x * 1e3, ro * math.cos(a) * 1e3, ro * math.sin(a) * 1e3), (0, -math.cos(a), -math.sin(a)), 3.4, 6.0) for a in (0.0, math.radians(43))])
        HB._part(coll, M, up, "(без номера) Metal,Upper, Standard", bm)
        bm = bmesh.new(); _arc_shell(bm, x - SHELL_W / 2, x + SHELL_W / 2, R_MAIN + g, HB.R_SADDLE - 0.0001, math.pi / 2 + 0.003, 3 * math.pi / 2 - 0.003, 32)
        HB._part(coll, M, lo, "(без номера) Metal,Lower, Standard", bm)
    # --- упорные полукольца (поз. 8) ×3 у опоры №7, каждое с двумя отверстиями под штифты
    xf = MAIN_X[6] - HB.BULK_T / 2
    for x0, a0, a1, in_cap, face in ((HB.X_HALF, -math.pi / 2, math.pi / 2, False, 1), (HB.X_HALF, math.pi / 2, 3 * math.pi / 2, True, 1),
                                     (xf - HB.TH_T, math.pi / 2, 3 * math.pi / 2, True, -1)):
        bm = bmesh.new(); _arc_shell(bm, x0, x0 + HB.TH_T, HB.TH_RI, HB.TH_RO, a0 + 0.004, a1 - 0.004, 32)
        GC._norm(bm); HG._drill_bm(bm, [(tuple(v * 1e3 for v in Vector(p) - Vector(a) * 0.002), tuple(a), 4.1, HB.TH_T * 1e3 + 4.0) for p, a, c in HB.thrust_pins() if c == in_cap and (a.x > 0) == (face > 0)])
        HB._part(coll, M, "thrust_metal", "(без номера) Metal,Standard", bm)
    return coll
