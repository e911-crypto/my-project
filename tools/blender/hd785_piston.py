"""Поршни, пальцы и шатуны двигателя SAA12V140E-3 — каталог A2350-001001 «Piston and Connecting Rod» (рисунок 61).

Состав по каталогу (на 12 цилиндров): поршень 6219-31-2110 ×12 (поз. 1), палец 6211-31-2410 ×12 (2), стопорное кольцо
04065-05220 ×24 (3), кольца верхнее / второе / маслосъёмное ×12 (4–6, комплект 6261-31-2030); шатун правый 6215-31-3110 ×6 (7)
и левый ×6 (13), крышки (8, 14), втулка 6261-31-3140 ×12 (9, 15), болты 6215-31-3310 ×48 (10, 16), штифты 02400-10413 ×24
(11, 17), шайбы 6215-31-3330 ×48 (12, 18), вкладыши нижней головки ×24 (19). Ремонтные размеры вкладышей не строятся.

Построено по рисунку 61:
  * поршень — тело вращения с камерой сгорания в днище, тремя канавками колец, бобышками пальца, плоскими выборками у
    отверстий пальца и вырезом внизу юбки (вырез проходит над форсункой охлаждения 6219-21-1950 в НМТ);
  * кольца разрезные (замок), маслосъёмное — с проточкой по наружной поверхности;
  * палец полый, держится двумя стопорными кольцами в канавках бобышек;
  * шатун двутаврового сечения, верхняя головка с втулкой и масляным отверстием, нижняя — с прямым разъёмом;
  * крышка на четырёх болтах снизу (по два на сторону) с шайбами и двумя штифтами в плоскости разъёма;
  * два шатуна стоят рядом на одной шатунной шейке (ряд sgn = +1 — правые, сдвинут на +STAGGER/2).

Кинематика: колено j под углом hd785_crank.PIN_ANG[j], ось ряда под углом ±V/2; каждый поршень стоит в своём положении
s = R·cos φ + √(L² − R²·sin² φ), шатун наклонён по линии «шатунная шейка — палец» (а не все в ВМТ).

[М] диаметр цилиндра 140, ход 165. Ø пальца 52 — по стопорному кольцу 04065-05220 (кольцо для отверстия 52).
ОЦЕНКА: длина шатуна 277 мм (плоскость блока 455 = кривошип 82,5 + шатун + высота поршня над пальцем 95 + недоход 0,5),
высота поршня 150, размеры колец, головок, болты М12, штифты Ø6, материал поршня — алюминиевый сплав.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_crank as HCR  # noqa: E402
import hd785_engine_geom as G  # noqa: E402

FIG = "A2350-001001"
RHO_ST, RHO_AL, RHO_BZ = 7850.0, 2700.0, 8800.0
R_CRANK = HCR.R_CRANK
H_COMP = 0.085                      # от оси пальца до днища (ОЦЕНКА: при 95 мм бобышки поршня в нижней точке задевали противовес R 184)
L_ROD = G.L_DECK - R_CRANK - H_COMP - 0.0005
H_SKIRT = 0.055                     # от оси пальца до низа юбки
R_PISTON = 0.0694                   # гильза Ø140, зазор
R_RING = 0.0697
R_GROOVE = 0.0637
GROOVES = ((0.040, 0.044), (0.053, 0.056), (0.065, 0.068))    # маслосъёмное, второе, верхнее (от оси пальца)
R_PP, R_PP_IN, L_PP = 0.026, 0.012, 0.112                     # палец Ø52
R_BE = HCR.R_PIN + 0.003            # расточка нижней головки (вкладыш 3 мм)
R_SE, R_SE_OUT = 0.0301, 0.042      # расточка и наружный радиус верхней головки
W_BE, W_SE, W_SH = 0.0425, 0.040, 0.030                        # ширина нижней и верхней головок, стержня
BOLT_Z, BOLT_X, BOLT_D = 0.064, 0.0106, 0.012      # 23.12.2026: BOLT_X 13 → 10,6 — головки двух М12 и шайбы Ø21 в ширине шатуна 42,5 (было: шайба на 3,7 мм за торцом, в соседнем шатуне)
CAP_SEAT = 0.040                    # опорная плоскость головок болтов ниже разъёма
GAP = 0.0001
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
_C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # двигатель → Blender


def piston_s(j, sgn):
    """Расстояние от оси коленвала до оси пальца цилиндра j ряда sgn вдоль оси ряда."""
    phi = HCR.PIN_ANG[j] - sgn * HB.ALPHA
    return R_CRANK * math.cos(phi) + math.sqrt(L_ROD ** 2 - (R_CRANK * math.sin(phi)) ** 2)


def _new(coll, M, tag, bm, mat="steel", rho=RHO_ST, smooth=True):
    return HF._obj(coll, M, tag, bm, mat, rho, smooth)


def _close(o):
    """Закрыть щели длиной в сотые доли мм на стыке вырезов юбки (слияние вершин ближе 0,02 мм и заделка контура)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    e = [q for q in bm.edges if q.is_boundary]
    if e:
        bmesh.ops.holes_fill(bm, edges=e, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()


def _cut(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm)


def _add(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm, "UNION")


def _gap_ring(coll, M, tag, prof, y0):
    """Разрезное кольцо: профиль [(r, t)] вокруг оси поршня, замок 0,8 мм."""
    bm = bmesh.new(); HF._rev(bm, (0, y0, 0), Y, prof, 64)
    o = _new(coll, M, tag, bm)
    _cut(o, lambda b: HF._box(b, -0.0004, 0.0004, y0 - 0.01, y0 + 0.02, 0.05, 0.08))
    return o


def _templates(coll, M):
    """Детали одного цилиндра в местных осях: x — ось пальца, y — ось детали, начало — ось пальца (поршень) или ось
    шатунной шейки (шатун)."""
    T = {}
    # --- поршень
    prof = [(HF.TINY, 0.050), (0.050, 0.050), (0.058, 0.035), (0.058, -H_SKIRT), (R_PISTON, -H_SKIRT)]
    for g0, g1 in GROOVES:
        prof += [(R_PISTON, g0), (R_GROOVE, g0), (R_GROOVE, g1), (R_PISTON, g1)]
    prof += [(R_PISTON, H_COMP - 0.002), (R_PISTON - 0.002, H_COMP), (0.046, H_COMP), (0.044, H_COMP - 0.016), (0.030, H_COMP - 0.019), (HF.TINY, H_COMP - 0.009)]
    bm = bmesh.new(); HF._rev(bm, (0, 0, 0), Y, prof, 64)
    p = _new(coll, M, "piston", bm, "steel_light", RHO_AL)
    _add(p, lambda b: [HF._cyl(b, (sx * 0.021, 0, 0), X * sx, 0.037, 0.0375, 40) for sx in (1, -1)])                # бобышки пальца до x 58,5: углы на R 69,2 (было 61,5 и R 71,8 — за зеркалом гильзы, испытание движением 23.12.2026)
    _cut(p, lambda b: HB._solid_cyl(b, (-0.09, 0, 0), X, R_PP + 0.0001, 0.18, 48))                                   # отверстие пальца
    _cut(p, lambda b: [HF._tube(b, (sx * 0.0565, 0, 0), X * sx, R_PP - 0.001, R_PP + 0.0016, 0.0022, 48) for sx in (1, -1)])   # канавки стопорных колец
    # каждая выборка — отдельным вычитанием: пересекающиеся коробки в одном резце давали пустую сетку поршня (23.12.2026)
    for sx in (1, -1):
        _cut(p, lambda b: HF._box(b, min(sx * 0.062, sx * 0.09), max(sx * 0.062, sx * 0.09), -0.040, 0.040, -0.046, 0.046))      # плоские выборки у пальца
    for sz in (1, -1):
        _cut(p, lambda b: HF._box(b, -0.0221, 0.0221, -H_SKIRT - 0.01, -0.018, min(sz * 0.048, sz * 0.09), max(sz * 0.048, sz * 0.09)))   # вырезы юбки над форсункой
        _cut(p, lambda b: HF._box(b, 0.0215 if sz > 0 else -0.091, 0.091 if sz > 0 else -0.0215, -H_SKIRT - 0.012, -0.0365, -0.0905, 0.0907))   # юбка у щёк коленвала: противовес R 184 + 3 мм в нижней точке
    def pockets(b):
        for k in range(4):                                                                                           # выточки под клапаны
            a = math.radians(45 + 90 * k)
            HB._solid_cyl(b, (0.052 * math.cos(a), H_COMP - 0.0015, 0.052 * math.sin(a)), Y, 0.015, 0.01, 24)
    _cut(p, pockets); _close(p)
    if len(p.data.vertices) < 500 or HB._vol(p) < 3e-4:
        raise RuntimeError("поршень: сетка пуста после вырезов (%d вершин, %.1f см³)" % (len(p.data.vertices), HB._vol(p) * 1e6))
    T["piston"] = (p, "6219-31-2110", "P")
    # --- кольца
    (o0, o1), (s0, s1), (t0, t1) = GROOVES
    e = 0.0001
    T["ring_top"] = (_gap_ring(coll, M, "ring_top", [(0.0645, 0), (R_RING, 0), (R_RING, t1 - t0 - 2 * e), (0.0645, t1 - t0 - 2 * e)], t0 + e), "(без номера) Ring, Top", "P")
    T["ring_second"] = (_gap_ring(coll, M, "ring_second", [(0.0645, 0), (R_RING, 0), (R_RING, s1 - s0 - 2 * e), (0.0645, s1 - s0 - 2 * e)], s0 + e), "(без номера) Ring, Second", "P")
    h = o1 - o0 - 2 * e
    T["ring_oil"] = (_gap_ring(coll, M, "ring_oil", [(0.0645, 0), (R_RING, 0), (R_RING, h * 0.3), (R_RING - 0.0012, h * 0.3), (R_RING - 0.0012, h * 0.7),
                                                     (R_RING, h * 0.7), (R_RING, h), (0.0645, h)], o0 + e), "(без номера) Ring, Oil", "P")
    # --- палец и стопорные кольца
    bm = bmesh.new(); HF._rev(bm, (-L_PP / 2, 0, 0), X, [(R_PP_IN, 0), (R_PP - 0.001, 0), (R_PP, 0.001), (R_PP, L_PP - 0.001), (R_PP - 0.001, L_PP), (R_PP_IN, L_PP)], 48)
    T["piston_pin"] = (_new(coll, M, "piston_pin", bm), "6211-31-2410", "P")
    for sx in (1, -1):
        bm = bmesh.new(); HF._tube(bm, (sx * 0.0567, 0, 0), X * sx, R_PP - 0.0025, R_PP + 0.0014, 0.0018, 48)
        o = _new(coll, M, "snap_ring", bm)
        _cut(o, lambda b: HF._box(b, -0.09, 0.09, 0.015, 0.04, -0.003, 0.003))
        T["snap_ring%d" % sx] = (o, "04065-05220", "P")
    # --- шатун
    L = L_ROD
    right = [(0.082, GAP), (0.082, 0.045), (0.052, 0.060), (0.026, 0.092), (0.019, L - 0.052)]
    arc = [(R_SE_OUT * math.cos(math.radians(t)), L + R_SE_OUT * math.sin(math.radians(t))) for t in range(-55, 236, 10)]
    poly = right + arc + [(-z, y) for z, y in right[::-1]]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(poly), -W_SH / 2, W_SH / 2)
    rod = _new(coll, M, "rod", bm, smooth=False)
    big = right[:3] + [(0.036, 0.082), (-0.036, 0.082)] + [(-z, y) for z, y in right[:3][::-1]]
    _add(rod, lambda b: HF._prism_zy(b, HF._ccw(big), -W_BE / 2, W_BE / 2))
    _add(rod, lambda b: HB._solid_cyl(b, (-W_SE / 2, L, 0), X, R_SE_OUT, W_SE, 48))
    def rcuts(b):
        HB._solid_cyl(b, (-0.05, 0, 0), X, R_BE, 0.10, 64)
        HB._solid_cyl(b, (-0.05, L, 0), X, R_SE, 0.10, 48)
        pocket = [(0.013, 0.104), (0.0105, L - 0.060), (-0.0105, L - 0.060), (-0.013, 0.104)]
        for sx in (1, -1):
            HF._prism_zy(b, HF._ccw(pocket), min(sx * 0.006, sx * 0.03), max(sx * 0.006, sx * 0.03))                  # двутавр
            for sz in (1, -1):
                HB._solid_cyl(b, (sx * BOLT_X, -0.002, sz * BOLT_Z), Y, BOLT_D / 2 + 0.0001, 0.040, 16)
        for sz in (1, -1):
            HB._solid_cyl(b, (0, -0.002, sz * BOLT_Z), Y, 0.0031, 0.009, 12)
    _cut(rod, rcuts)
    _cut(rod, lambda b: HB._solid_cyl(b, (0, L + R_SE_OUT + 0.002, 0), -Y, 0.003, 0.016, 12))                        # масляное отверстие верхней головки
    T["rod"] = (rod, None, "R")
    # --- крышка нижней головки
    half = [(0.0, -GAP), (0.082, -GAP), (0.082, -CAP_SEAT), (0.050, -CAP_SEAT), (0.042, -0.072), (0.0, -0.072)]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(half), -W_BE / 2, W_BE / 2)
    cap = _new(coll, M, "rod_big_end", bm, smooth=False)
    _add(cap, lambda b: HF._prism_zy(b, HF._ccw([(-z, y) for z, y in half]), -W_BE / 2, W_BE / 2))
    def ccuts(b):
        HB._solid_cyl(b, (-0.05, 0, 0), X, R_BE, 0.10, 64)
        for sz in (1, -1):
            for sx in (1, -1):
                HB._solid_cyl(b, (sx * BOLT_X, 0.002, sz * BOLT_Z), -Y, BOLT_D / 2 + 0.0005, 0.05, 16)
            HB._solid_cyl(b, (0, 0.002, sz * BOLT_Z), -Y, 0.0031, 0.009, 12)
    _cut(cap, ccuts)
    T["rod_big_end"] = (cap, None, "R")
    # --- втулка верхней головки (бронза), вкладыши нижней
    bm = bmesh.new(); HF._tube(bm, (-W_SE / 2, L, 0), X, R_PP + 0.0002, R_SE - 0.0001, W_SE, 48)
    bush = _new(coll, M, "rod_bushing", bm, "bronze", RHO_BZ)
    _cut(bush, lambda b: HB._solid_cyl(b, (0, L + R_SE + 0.002, 0), -Y, 0.003, 0.008, 12))
    T["rod_bushing"] = (bush, "6261-31-3140", "R")
    for k, (a0, a1) in enumerate(((-math.pi / 2, math.pi / 2), (math.pi / 2, 3 * math.pi / 2))):
        bm = bmesh.new(); HCR._arc_shell(bm, -0.018, 0.018, HCR.R_PIN + 0.0002, R_BE - 0.0001, a0 + 0.003, a1 - 0.003, 32)
        o = _new(coll, M, "rod_metal", bm)
        _cut(o, lambda b: HB._solid_cyl(b, (0, (R_BE + 0.002) * (1 if k == 0 else -1), 0), Y * (-1 if k == 0 else 1), 0.003, 0.008, 12))
        T["rod_metal%d" % k] = (o, "(без номера) Metal,Standard", "R")
    # --- болты, шайбы, штифты
    for sx in (1, -1):
        for sz in (1, -1):
            base = Vector((sx * BOLT_X, -CAP_SEAT, sz * BOLT_Z))
            bm = bmesh.new(); HF._rev(bm, base, -Y, [(0.0063, 0), (0.0101, 0), (0.0105, 0.0004), (0.0105, 0.0026), (0.0101, 0.003), (0.0063, 0.003)], 40)
            T["rod_washer%d%d" % (sx, sz)] = (_new(coll, M, "rod_washer", bm), "6215-31-3330", "R")
            bm = bmesh.new(); HF._bolt(bm, base - Y * 0.003, -Y, BOLT_D, 0.003 + CAP_SEAT + 0.034)
            T["rod_bolt%d%d" % (sx, sz)] = (_new(coll, M, "rod_bolt", bm), "6215-31-3310", "R")
    for sz in (1, -1):
        bm = bmesh.new(); HF._cyl(bm, (0, -0.0065, sz * BOLT_Z), Y, 0.003, 0.013, 12)
        T["rod_dowel%d" % sz] = (_new(coll, M, "rod_dowel", bm), "02400-10413", "R")
    return T


def build_piston(coll, M):
    HW._fig(FIG)
    tmp = bpy.data.collections.new("_piston_tmp"); bpy.context.scene.collection.children.link(tmp)
    T = _templates(tmp, M)
    rho = {"piston": RHO_AL, "rod_bushing": RHO_BZ}
    for sgn in (1, -1):
        rh = sgn > 0
        beta = sgn * HB.ALPHA
        for j in range(HB.NBANK):
            x = HB.bank_x(j, sgn); s = piston_s(j, sgn); th = HCR.PIN_ANG[j]
            S = Vector((x, s * math.cos(beta), s * math.sin(beta)))
            Bc = Vector((x, R_CRANK * math.cos(th), R_CRANK * math.sin(th)))
            gam = math.atan2(S.z - Bc.z, S.y - Bc.y)
            MP = _C @ Matrix.Translation(S) @ Matrix.Rotation(beta, 4, 'X') @ _C.inverted()
            MR = _C @ Matrix.Translation(Bc) @ Matrix.Rotation(gam, 4, 'X') @ _C.inverted()
            for key, (t, pn, frame) in T.items():
                o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o)
                o.matrix_world = MP if frame == "P" else MR
                tag = t.name.split(".")[0]
                if tag == "rod":
                    pn = "6215-31-3110" if rh else "(без номера) Rod, Connecting,L.H."
                elif tag == "rod_big_end":
                    pn = "(без номера) Cap,R.H." if rh else "(без номера) Cap"
                HW._mark(o, tag, pn, HB._vol(t) * rho.get(tag, RHO_ST))
    for t, pn, frame in T.values():
        bpy.data.objects.remove(t, do_unlink=True)
    bpy.data.collections.remove(tmp)
    return coll
