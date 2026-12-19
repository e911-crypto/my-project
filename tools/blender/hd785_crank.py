"""Коленчатый вал двигателя SAA12V140E-3 — каталог A2310-001001 «Crankshaft» (рисунок 59).

Состав по каталогу (стандартные размеры): коленвал (поз. 1, без номера, в сборе 6219-31-1100), шестерня 6215-31-1140 (2),
шпонка 04010-00728 (3), вкладыши коренные №1, 2, 3, 5, 6, 7 — верхние ×6 (4) и нижние ×6 (5), №4 — верхний (6) и нижний (7),
упорные полукольца ×3 (8). Ремонтные размеры вкладышей (0,25–1,00 мм) — альтернативы, не строятся.

Построено по рисунку 59 и геометрии блока (hd785_block / hd785_engine_geom):
  * 7 коренных шеек на перегородках блока (шаг 0,190), 6 шатунных между ними — на каждой два шатуна рядом (V12);
  * 12 щёк с противовесами (на рисунке щёки овальные, с тяжёлой стороной против шатунной шейки);
  * колена под 120°: шейки 1 и 6 — 0°, 2 и 5 — 120°, 3 и 4 — 240° (порядок рядной шестёрки; на рисунке видны три плоскости);
  * носок с посадкой шестерни, шпонкой и торцом с 6 резьбовыми отверстиями и центральным (рисунок 59, поз. 1);
  * задний фланец под маховик: 10 резьбовых отверстий (болты 01050-32060 ×10 рис. A2230) и отверстие штифта 04020-01228;
  * верхние вкладыши (в блоке) — с масляной канавкой и двумя отверстиями, нижние (в крышках) — гладкие, как на рисунке;
  * упорные полукольца у задней опоры №7: верхнее на заднем торце блока, два нижних на торцах крышки 6215-99-4180,
    каждое на двух штифтах 6210-21-1390 (штифты — позиция блока).

[М] ход 165 мм → радиус кривошипа 82,5 мм. ОЦЕНКА (документа с размерами шеек нет): коренная шейка Ø123, шатунная Ø90,
вкладыш 3,5 мм, щека 20 мм, противовес R130, шестерня z = 36, m = 4 (на рисунке наружный диаметр ≈ 1,15 диаметра коренной шейки).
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

FIG = "A2310-001001"
RHO = 7850.0
PITCH = G.PITCH
MAIN_X = HB.MAIN_X
PIN_X = [(MAIN_X[j] + MAIN_X[j + 1]) / 2 for j in range(6)]
PIN_ANG = [math.radians(a) for a in (0, 120, 240, 240, 120, 0)]
R_CRANK = G.STROKE / 2
SHELL_T = 0.0035
R_MAIN = HB.R_SADDLE - SHELL_T          # 0,0615
R_PIN = 0.045
MAIN_L = HB.BULK_T + 0.002              # шейка длиннее перегородки на 1 мм с каждой стороны
PIN_L = PITCH - MAIN_L - 2 * 0.020      # 0,106: два шатуна по 0,0525 + зазоры
WEB_T = 0.020
R_CW, R_WEB_PIN = 0.130, 0.068          # противовес и скругление щеки у шатунной шейки
SHELL_W = 0.038
X_WALL_F = -HB.X_HALF                   # передний торец блока
X_GEAR0, X_GEAR1 = -0.737, -0.7125      # шестерня на носке, ОЦЕНКА: в плоскости шестерни 5 маслонасоса и ряда A промежуточных,
                                        # перед корпусом насоса (hd785_oilpump [Т41]); было −0,716…−0,655
X_NOSE_ST = -0.655                      # уступ носка R 0,050 → 0,058 (прежнее место, за корпусом насоса)
X_NOSE = -0.775                         # передний торец носка
R_NOSE_IN, R_NOSE = 0.058, 0.050
X_FL0 = HB.X_HALF + HB.TH_T + 0.0003    # задний фланец: упорный торец
X_REAR = X_FL0 + 0.050                  # привалочная плоскость маховика
R_FLANGE = HB.TH_RO
FW_PCD_R, FW_BOLT_R, FW_N = 0.060, 0.0102, 10
NOSE_PCD_R, NOSE_BOLT_R = 0.030, 0.007
GEAR_N, GEAR_M = 36, 0.004
KEY_W, KEY_L, KEY_H = 0.007, 0.028, 0.009   # 04010-00728: шпонка 7 × 28


def pin_center(j):
    """(y, z) оси шатунной шейки j."""
    return R_CRANK * math.cos(PIN_ANG[j]), R_CRANK * math.sin(PIN_ANG[j])


def _web_poly(ang):
    """Контур щеки (z, y): противовес R_CW против шейки, скругление R_WEB_PIN вокруг шатунной шейки."""
    pts = []
    for k in range(25):
        t = math.radians(-80 + 160 * k / 24)
        pts.append((R_CRANK + R_WEB_PIN * math.cos(t), R_WEB_PIN * math.sin(t)))
    for k in range(33):
        t = math.radians(112 + 136 * k / 32)
        pts.append((R_CW * math.cos(t), R_CW * math.sin(t)))
    c, s = math.cos(ang), math.sin(ang)
    return [(u * s + v * c, u * c - v * s) for u, v in pts]          # u — к шейке: y = u·cos, z = u·sin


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


def _cut_box(o, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); HF._box(bm, x0, x1, y0, y1, z0, z1); HB._boolean(o, bm)


def build_crank(coll, M):
    HW._fig(FIG)
    X = Vector((1, 0, 0))
    # --- коленвал: шейки, носок и фланец — одно тело, щёки присоединяются булевым объединением
    bm = bmesh.new(); e = 0.002                                        # шейки заходят в щёки на 2 мм
    for j, x in enumerate(MAIN_X):
        x0 = x - MAIN_L / 2 - e
        x1 = x + MAIN_L / 2 + e
        if j == 0:
            x0 = X_WALL_F - 0.004
        if j == 6:
            x0, x1 = MAIN_X[6] - HB.BULK_T / 2 - HB.TH_T - 0.0003 - e, X_FL0
        HF._cyl(bm, (x0, 0, 0), X, R_MAIN, x1 - x0, 64)
    for j, x in enumerate(PIN_X):
        y, z = pin_center(j)
        HF._cyl(bm, (x - PIN_L / 2 - e, y, z), X, R_PIN, PIN_L + 2 * e, 48)
    crank = HF._obj(coll, M, "crankshaft", bm, "steel", RHO, True)
    bm = bmesh.new()
    for j, x in enumerate(PIN_X):
        poly = HF._ccw(_web_poly(PIN_ANG[j]))
        xa0, xa1 = MAIN_X[j] + MAIN_L / 2, x - PIN_L / 2
        xb0, xb1 = x + PIN_L / 2, MAIN_X[j + 1] - MAIN_L / 2
        if j == 5:
            xb1 = MAIN_X[6] - HB.BULK_T / 2 - HB.TH_T - 0.0003         # перед задней опорой — упорное полукольцо
        HF._prism_zy(bm, poly, xa0, xa1); HF._prism_zy(bm, poly, xb0, xb1)
    HB._boolean(crank, bm, "UNION"); bm = bmesh.new()                # щёки и концы вала — отдельными проходами
    HF._rev(bm, (X_NOSE, 0, 0), X, [(HF.TINY, 0.0), (R_NOSE - 0.002, 0.0), (R_NOSE, 0.002), (R_NOSE, X_NOSE_ST - X_NOSE),
                                     (R_NOSE_IN, X_NOSE_ST - X_NOSE), (R_NOSE_IN, X_WALL_F - 0.004 - X_NOSE + e), (HF.TINY, X_WALL_F - 0.004 - X_NOSE + e)], 64)
    HF._rev(bm, (X_FL0 - e, 0, 0), X, [(HF.TINY, 0.0), (R_MAIN, 0.0), (R_MAIN, e), (R_FLANGE, e), (R_FLANGE, X_REAR - X_FL0 + e - 0.002),
                                        (R_FLANGE - 0.002, X_REAR - X_FL0 + e), (HF.TINY, X_REAR - X_FL0 + e)], 64)
    HB._boolean(crank, bm, "UNION")
    # отверстия: фланец маховика (10 + штифт), торец носка (6 + центр), масляные сверления шеек, паз шпонки
    holes = [(Vector((X_REAR, FW_PCD_R * math.cos(2 * math.pi * k / FW_N), FW_PCD_R * math.sin(2 * math.pi * k / FW_N))), -X, FW_BOLT_R, 0.040) for k in range(FW_N)]
    holes.append((Vector((X_REAR, FW_PCD_R * math.cos(math.pi / FW_N), FW_PCD_R * math.sin(math.pi / FW_N))), -X, 0.0061, 0.014))
    holes += [(Vector((X_NOSE, NOSE_PCD_R * math.cos(2 * math.pi * k / 6), NOSE_PCD_R * math.sin(2 * math.pi * k / 6))), X, NOSE_BOLT_R, 0.035) for k in range(6)]
    holes.append((Vector((X_NOSE, 0, 0)), X, 0.008, 0.030))
    import hd785_damper as HD
    p_, r_, d_ = HD.nose_dowel()            # штифт шкива 04020-01024
    for x in MAIN_X:
        holes.append((Vector((x, R_MAIN, 0)), Vector((0, -1, 0)), 0.004, 0.030))
    for j, x in enumerate(PIN_X):
        y, z = pin_center(j); t = PIN_ANG[j] + math.radians(10); u = Vector((0, math.cos(t), math.sin(t)))
        for dx in (-0.030, 0.030):
            holes.append((Vector((x + dx, y, z)) + u * R_PIN, -u, 0.004, 0.030))
    HF._drill(crank, holes)
    HF._drill(crank, [(p_, X, r_, d_)])                                    # отдельным проходом (иначе булева операция рвёт сетку)
    kx0, kx1 = (X_GEAR0 + X_GEAR1 - KEY_L) / 2, (X_GEAR0 + X_GEAR1 + KEY_L) / 2
    ky0 = R_NOSE - (KEY_H - 0.003)
    _cut_box(crank, kx0 - 0.0001, kx1 + 0.0001, ky0 - 0.0001, R_NOSE + 0.01, -KEY_W / 2 - 0.0001, KEY_W / 2 + 0.0001)
    HB._weld(crank)
    for p in crank.data.polygons:
        p.use_smooth = False
    HW._mark(crank, "crankshaft", "(без номера) Crankshaft", HB._vol(crank) * RHO)
    # --- шестерня 6215-31-1140 (поз. 2) с пазом под шпонку, шпонка 04010-00728 (поз. 3)
    rp = GEAR_N * GEAR_M / 2
    gear = HW._ring_prism(coll, M, "crank_gear", "6215-31-1140", HW._gear_profile(GEAR_N, rp, GEAR_M), HW._circle(R_NOSE + 0.0004, 64),
                          X_GEAR0, X_GEAR1 - 0.0002, mat=M["steel"])
    _cut_box(gear, X_GEAR0 - 0.01, X_GEAR1 + 0.01, R_NOSE - 0.002, R_NOSE + 0.0032, -KEY_W / 2 - 0.0001, KEY_W / 2 + 0.0001)
    gear["mass"] = float(HB._vol(gear) * RHO)
    bm = bmesh.new(); HF._box(bm, kx0, kx1, ky0, ky0 + KEY_H, -KEY_W / 2, KEY_W / 2); HB._part(coll, M, "crank_key", "04010-00728", bm, smooth=False)
    # --- коренные вкладыши: верхние в постели блока (канавка + 2 отверстия), нижние в крышках
    g = 0.0002
    for j, x in enumerate(MAIN_X):
        up, lo = (("main_shell_upper", "main_shell_lower") if j != 3 else ("main4_shell_upper", "main4_shell_lower"))
        bm = bmesh.new(); _arc_shell(bm, x - SHELL_W / 2, x + SHELL_W / 2, R_MAIN + g, HB.R_SADDLE - 0.0001, -math.pi / 2 + 0.003, math.pi / 2 - 0.003, 32)
        o = HB._part(coll, M, up, "(без номера) Metal,Upper, Standard", bm)
        cut = bmesh.new(); _arc_shell(cut, x - 0.004, x + 0.004, R_MAIN, R_MAIN + 0.0015, -math.radians(70), math.radians(70), 24); HB._boolean(o, cut)
        HF._drill(o, [(Vector((x, (HB.R_SADDLE + 0.001) * math.cos(a), (HB.R_SADDLE + 0.001) * math.sin(a))), -Vector((0, math.cos(a), math.sin(a))), 0.004, 0.006)
                      for a in (math.radians(-35), math.radians(35))])
        o["mass"] = float(HB._vol(o) * RHO)
        bm = bmesh.new(); _arc_shell(bm, x - SHELL_W / 2, x + SHELL_W / 2, R_MAIN + g, HB.R_SADDLE - 0.0001, math.pi / 2 + 0.003, 3 * math.pi / 2 - 0.003, 32)
        HB._part(coll, M, lo, "(без номера) Metal,Lower, Standard", bm)
    # --- упорные полукольца (поз. 8) ×3 у опоры №7, каждое с двумя отверстиями под штифты
    xf = MAIN_X[6] - HB.BULK_T / 2
    for x0, a0, a1, in_cap, face in ((HB.X_HALF, -math.pi / 2, math.pi / 2, False, 1), (HB.X_HALF, math.pi / 2, 3 * math.pi / 2, True, 1),
                                     (xf - HB.TH_T, math.pi / 2, 3 * math.pi / 2, True, -1)):
        bm = bmesh.new(); _arc_shell(bm, x0, x0 + HB.TH_T, HB.TH_RI, HB.TH_RO, a0 + 0.004, a1 - 0.004, 32)
        o = HB._part(coll, M, "thrust_metal", "(без номера) Metal,Standard", bm)
        HF._drill(o, [(p, a, 0.0041, HB.TH_T) for p, a, c in HB.thrust_pins() if c == in_cap and (a.x > 0) == (face > 0)])
        o["mass"] = float(HB._vol(o) * RHO)
    return coll
