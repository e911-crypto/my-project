"""Выпускные коллекторы двигателя SAA12V140E-3 (HD785-7) — рис. A1510-004001 «Exhaust Manifold».

Состав по каталогу (детали на самих коллекторах): центральные секции 6215-11-5172 R.H. (1) и 6215-11-5182 L.H. (2),
концевые секции 6215-11-5111 ×2 (3) и 6215-11-5131 ×2 (4), прокладки окон 6218-11-5880 ×12 (5), болты 01020-11095 ×48 (6)
с проставками 6215-11-5720 ×48 (7), пробки 6215-11-5920 ×2 (8), шпильки турбокомпрессоров 6151-11-8550 ×4 (9),
датчики температуры газа 6219-11-8810 ×2 (10, на правом) и 6219-11-8820 ×2 (11, на левом).
Жгут датчиков с кронштейнами и скобами (поз. 12–46) — отдельный этап, здесь не построен.

Построено по рисунку и фото (komatsu.com, 6215-11-5111 и 6215-11-5131 — по 10 ракурсов); размеры —
docs/measure/exhaust_end_6215-11-5111.md:
  • коллекторы стоят в развале, на выпускных окнах головок со стороны развала;
  • каждый ряд — три секции по два окна: концевая — центральная — концевая;
  • концевая секция — литое тело hd785_exhaust_cast (SDF → marching cubes): фланцы 76×110×19,4 с окнами 55,5×64 R16
    и 4 отверстиями (шаг 46,3×85,4), труба-овал 61×75 на глубине 46,6 от фланца, колено 90° прямо в дальнее окно,
    три пары стоек Ø23,6 (резьба на торцах +y — крепление экрана A1570), ниппель Ø68,6 с буртом Ø89; полость — эквидистанта
    со стенкой 6 мм и воронки окон; 5131 — зеркальная 5111 (ОЦЕНКА: компоновка сверена по фото 5131, размеры не наложены);
  • болты М10×95 с проставками Ø19,6 × 60 мм опираются на тыльную сторону фланца;
  • центральные секции — литьё hd785_exhaust_center (фото нет; форма — рис. 6, место площадок — лист мануала стр. 328, вдоль двигателя — ОЦЕНКА).
Борта: s = +1 (+z) — L.H., s = −1 — R.H. (до 23.12.2026 были перепутаны). Размеры с фото — по шагу цилиндров 199 (было 190, все на 4,7 % меньше).
Местные оси ряда — как у головки: x вдоль двигателя, y вдоль оси цилиндра, z наружу от развала; d — глубина от плоскости
фланца головки в сторону развала.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_head as HH  # noqa: E402
import hd785_exhaust_cast as CAST  # noqa: E402
import hd785_exhaust_center as CEN  # noqa: E402

FIG = "A1510-004001"
RHO_ST, RHO_CI = 7850.0, 7200.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ZE = -HH.EX_Z                     # плоскость фланца выпускного окна головки (местная z)
T_G = 0.0015                            # прокладка 6218-11-5880
T_FL = CAST.T_FL / 1000                 # фланец секции (docs/measure/exhaust_end_6215-11-5111.md: «Толщина фланца ≈18,5»)
D_FB = T_G + T_FL                       # тыльная плоскость фланца (опора проставок)
# ось трубы — таблица «Ось трубы ≈44,5»; труба центральной секции круглая Ø60 / Ø48 — ОЦЕНКА (фото 5172/5182 нет)
D_C, R_O, R_I = CAST.DC / 1000, 0.030, 0.024
YC = HH.EX_Y
FU, FV = HH.EX_FL                       # полуразмеры фланца (по x, по y)
BX = HH.EX_BOLTS[2][0] - HH.EX_X        # болты окна от его центра
BY = HH.EX_BOLTS[1][1] - HH.EX_Y
TU, TV = 0.0335, 0.034                  # горловина окна центральной секции между фланцем и трубой (полуразмеры)
L_SP, R_SP, RI_SP = 0.060, 0.0098, 0.0054  # проставка 6215-11-5720 по фото: Ø19,5…20, длина ≈60, отверстие Ø10,8; опора — тыльная сторона фланца
BOLT_D, BOLT_L = 0.010, 0.095           # болт 01020-11095 (М10×95)
R_HOLE = CAST.BR / 1000
# скользящее соединение (от плоскости стыка m = середина между окнами): ниппель концевой секции Ø65,5 с буртом Ø85
# (таблица), торец ниппеля заходит за m на L_IN; раструб центральной секции начинается за m на BELL0 (зазор 4 мм до бурта)
R_SPG, R_COL = CAST.R_SPG / 1000, CAST.R_COL / 1000
L_IN = -(HB.PITCH / 2 + CAST.NOSE / 1000)              # 0,013
BELL0 = HB.PITCH / 2 + CAST.COLF / 1000 - 0.004       # 0,014
T_PAD = CEN.T_PAD / 1000
TURBO_PADS = {}                         # sgn → (центр верха площадки, X, нормаль, поперёк, единичная матрица) в осях двигателя: для hd785_turbo.build_turbos
STUD_R, STUD_L, STUD_IN = 0.006, 0.046, 0.014   # длина: площадка 14 + прокладка 1,5 + фланец 14 + гайка 12 + выход резьбы — ОЦЕНКА (при 70 шпилька входила в улитку на 3,5 мм)


def _zd(d):
    return ZE - d


def _new():
    return bmesh.new()


def _op(o, fn, op):
    """Булева операция с резаком из нескольких перекрывающихся тел (EXACT с самопересечением)."""
    b = bmesh.new(); fn(b)
    bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    me = bpy.data.meshes.new("cutter"); b.to_mesh(me); b.free()
    t = bpy.data.objects.new("cutter", me); bpy.context.scene.collection.objects.link(t)
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = op; m.solver = "EXACT"; m.object = t; m.use_self = True
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.remove(m); old = o.data; o.data = new; bpy.data.meshes.remove(old)
    bpy.data.objects.remove(t, do_unlink=True); bpy.data.meshes.remove(me)
    HB._weld(o)


def _seal(o):
    """Заделать мелкие щели, оставшиеся после булевых операций (рёбра-границы длиной в доли мм)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    bd = [e for e in bm.edges if e.is_boundary]
    if bd:
        bmesh.ops.holes_fill(bm, edges=bd, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free()


def _rr(u0, u1, v0, v1, r, n=4):
    """Скруглённый прямоугольник [(u, v)] против часовой."""
    pts = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return pts


def _win(cu, cv):
    wx, wy, wr = HH.EX_WIN
    return _rr(cu - wx, cu + wx, cv - wy, cv + wy, wr)


_CAST = {}


def _cast_end():
    """Сетка отливки концевой секции (канонические оси, м): SDF → marching cubes → прореживание. Считается один раз."""
    if "v" not in _CAST:
        import numpy as np
        V, F = CAST.mesh()
        me = bpy.data.meshes.new("cast_tmp")
        me.from_pydata((V / 1000.0).tolist(), [], F.tolist())
        o = bpy.data.objects.new("cast_tmp", me); bpy.context.scene.collection.objects.link(o)
        m = o.modifiers.new("dec", "DECIMATE"); m.ratio = 0.10; m.use_collapse_triangulate = True
        new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        _CAST["v"] = [tuple(v.co) for v in new.vertices]
        _CAST["f"] = [tuple(p.vertices) for p in new.polygons]
        bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me); bpy.data.meshes.remove(new)
    return _CAST["v"], _CAST["f"]


def _bank(coll, M, sgn):
    s = 1 if sgn > 0 else -1
    Mx = HH.head_matrix(sgn, 0)
    out, world = [], []

    def P(tag, pn, bm, mat="steel", rho=RHO_ST, smooth=True):
        o = HB._part(coll, M, tag, pn, bm, mat, rho, smooth); out.append(o); return o

    q = sorted(HH.EX_X + s * i * HB.PITCH for i in range(6))           # окна по возрастанию местной x
    ma, mb = (q[1] + q[2]) / 2, (q[3] + q[4]) / 2                      # скользящие соединения
    def finish(o, pn, tag):
        HB._weld(o); _seal(o); o["mass"] = float(HB._vol(o) * RHO_CI); HW._mark(o, tag, pn, o["mass"]); out.append(o)

    # ---------- концевые секции 4 (6215-11-5131) и 3 (6215-11-5111): литое тело из hd785_exhaust_cast
    #   (ниппель с буртом к центру, труба-овал, купол над дальним окном, 3 пояса бобышек, полость со стенкой 6 мм)
    def end_section(qa, qb, m, pn, tag):
        e = 1.0 if qb > qa else -1.0                                   # от окна у стыка к глухому концу
        V, F = _cast_end()
        b = _new()
        vs = [b.verts.new(HF._bl((qa + e * u, YC + y, _zd(d)))) for u, y, d in V]
        for f_ in F:
            b.faces.new([vs[i] for i in (f_ if e > 0 else f_[::-1])])
        o = HF._obj(coll, M, tag, b, "steel", RHO_CI, True)
        finish(o, pn, tag)

    end_section(q[1], q[0], ma, "6215-11-5131", "exhaust_manifold_end4")
    end_section(q[4], q[5], mb, "6215-11-5111", "exhaust_manifold_end3")

    # ---------- центральная секция: литьё hd785_exhaust_center (в осях двигателя)
    pn_c, tag_c = ("6215-11-5182", "exhaust_manifold_center_lh") if s > 0 else ("6215-11-5172", "exhaust_manifold_center_rh")
    b, cf, feat = CEN.build(s)
    sc = HF._obj(coll, M, tag_c, b, "steel", RHO_CI, True)
    sc["mass"] = float(HB._vol(sc) * RHO_CI); HW._mark(sc, tag_c, pn_c, sc["mass"]); world.append(sc)

    # ---------- прокладки, болты с проставками
    for c in q:
        hs = [[(c + su * BX + R_HOLE * math.cos(math.pi / 6 * k), YC + sv * BY + R_HOLE * math.sin(math.pi / 6 * k)) for k in range(12)][::-1]
              for su in (-1, 1) for sv in (-1, 1)]
        b = _new(); HF._prism_uv(b, (0, 0, ZE), X, Y, -Z, HF._ccw(_rr(c - FU, c + FU, YC - FV, YC + FV, 0.006)), T_G - 0.0001,
                                 holes=[HF._ccw(_win(c, YC))[::-1]] + hs)
        P("exhaust_gasket", "6218-11-5880", b, "black", 1800.0, False)
        for su in (-1, 1):
            for sv in (-1, 1):
                p = Vector((c + su * BX, YC + sv * BY, _zd(D_FB)))
                b = _new(); HF._tube(b, p, -Z, RI_SP, R_SP, L_SP, 24); P("exhaust_spacer", "6215-11-5720", b, smooth=False)
                b = _new(); HF._bolt(b, p - Z * L_SP, -Z, BOLT_D, BOLT_L); P("exhaust_bolt", "01020-11095", b, smooth=False)   # плоское затенение: на гладком низкополигональном стержне болт выглядел изогнутым

    # ---------- шпильки турбокомпрессора (две на площадку, по диагонали — ОЦЕНКА), пробка, датчики — в осях двигателя
    v3 = lambda a: Vector([float(k) for k in a]) / 1000.0
    nu, hv, pc = Vector([float(k) for k in cf["n"]]), Vector([float(k) for k in cf["h"]]), v3(cf["c"])

    def W(tag, pn, bm):
        o = HB._part(coll, M, tag, pn, bm, "steel", RHO_ST, True); world.append(o)
    for hu, hw in CEN.PAD_HOLES[0::3]:
        p = pc + X * (hu / 1000) + hv * (hw / 1000) + nu * (0.0005 - T_PAD)
        b = _new(); HF._rev(b, p, nu, [(HF.TINY, 0), (STUD_R - 0.0005, 0), (STUD_R, 0.001), (STUD_R, STUD_L - 0.001), (STUD_R - 0.0005, STUD_L), (HF.TINY, STUD_L)], 24)
        W("turbo_stud", "6151-11-8550", b)
    dp = Vector([float(k) for k in feat["dir"]])
    b = _new(); pf = v3(feat["plug"]) + dp * 0.011                     # торец прилива пробки
    HF._rev(b, pf - dp * 0.0115, dp, [(HF.TINY, 0), (0.0078, 0), (0.0078, 0.012), (0.0125, 0.012), (0.0125, 0.0145), (HF.TINY, 0.0145)], 24)
    HF._rev(b, pf + dp * 0.0032, dp, [(HF.TINY, 0), (0.0127, 0), (0.0127, 0.009), (HF.TINY, 0.009)], 6)
    W("exhaust_plug", "6215-11-5920", b)
    for p0 in feat["sens"]:
        p = v3(p0) + dp * 0.011                                         # торец прилива датчика
        b = _new()
        lt = 0.006 if s > 0 else 0.012                                   # щуп: у 8820 короче (канал под датчиком мельче) — ОЦЕНКА
        HF._rev(b, p - dp * (0.018 + lt), dp, [(HF.TINY, 0), (0.0030, 0), (0.0030, lt), (0.0058, lt), (0.0058, lt + 0.0175), (HF.TINY, lt + 0.0175)], 24)
        HF._rev(b, p + dp * 0.0002, dp, [(HF.TINY, 0), (0.0110, 0), (0.0110, 0.010), (HF.TINY, 0.010)], 6)
        HF._rev(b, p + dp * 0.0105, dp, [(HF.TINY, 0), (0.0080, 0), (0.0080, 0.022), (0.0045, 0.026), (HF.TINY, 0.026)], 24)   # длина корпуса — ОЦЕНКА; резиновый хвостовик 10 мм — sensor_boot в hd785_eng_exhsens
        W("exhaust_temp_sensor", "6219-11-8820" if s > 0 else "6219-11-8810", b)
    TURBO_PADS[s] = (pc, X, nu, hv, Matrix.Identity(4))                 # оси двигателя
    for o in out:
        o.matrix_world = Mx
    return out + world


def build_exhaust(coll, M):
    HW._fig(FIG)
    return _bank(coll, M, +1) + _bank(coll, M, -1)
