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
  • концевая секция — литое тело hd785_exhaust_cast (SDF → marching cubes): фланцы 73×105×18,5 с окнами 53×61 R15
    и 4 отверстиями (шаг 44,2×81,5), труба-овал 58×72 на глубине 44,5 от фланца, колено 90° прямо в дальнее окно,
    три пары стоек Ø22,5 (резьба на торцах +y — крепление экрана A1570), ниппель Ø65,5 с буртом Ø85; полость — эквидистанта
    со стенкой 6 мм и воронки окон; 5131 — зеркальная 5111 (ОЦЕНКА: компоновка сверена по фото 5131, размеры не наложены);
  • болты М10×95 с проставками 58 мм (ОЦЕНКА) опираются на тыльную сторону фланца;
  • центральная (рис. поз. 1, 2; фото нет — ОЦЕНКА): раструбы под ниппели, два окна (воронкой, как у концевых), высокая
    горловина (площадка ≈110 мм над осью трубы), площадка турбокомпрессора с двумя окнами и 4 отверстиями; у R.H. площадка
    горизонтальна и передняя кромка горловины вертикальна, у L.H. площадка наклонена вместе с рядом; пробка 8 — на переднем
    торце горловины под площадкой, два датчика — в приливах под свесом площадки со стороны развала.
Сравнение рисунка с моделью: рисунок показан с L.H. стороны сверху спереди, модель для сверки рендерится с той же
стороны и отражается по горизонтали (оси модели двигателя: перёд −x, ряд R.H. — +z).
Местные оси ряда — как у головки: x вдоль двигателя, y вдоль оси цилиндра, z наружу от развала; d — глубина от плоскости
фланца головки в сторону развала.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_head as HH  # noqa: E402
import hd785_exhaust_cast as CAST  # noqa: E402

FIG = "A1510-004001"
RHO_ST, RHO_CI = 7850.0, 7200.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ZE = -HH.HZ - 0.010                     # плоскость фланца выпускного окна головки (местная z)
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
L_SP, R_SP, RI_SP = 0.058, 0.007, 0.0053  # проставка 6215-11-5720: таблица «Проставка ≈58» (ОЦЕНКА), опора — тыльная сторона фланца
BOLT_D, BOLT_L = 0.010, 0.095           # болт 01020-11095 (М10×95)
R_HOLE = 0.0055
# скользящее соединение (от плоскости стыка m = середина между окнами): ниппель концевой секции Ø65,5 с буртом Ø85
# (таблица), торец ниппеля заходит за m на L_IN; раструб центральной секции начинается за m на BELL0 (зазор 4 мм до бурта)
R_SPG, R_COL = CAST.R_SPG / 1000, CAST.R_COL / 1000
L_IN = -(HB.PITCH / 2 + CAST.NOSE / 1000)              # 0,013
BELL0 = HB.PITCH / 2 + CAST.COLF / 1000 - 0.004       # 0,014
R_BELL, RI_BELL, L_BELL = 0.042, 0.0335, 0.045          # раструб: зазор по ниппелю 0,75 мм — ОЦЕНКА
# центральная секция: горловина и площадка турбокомпрессора (рис. A1510, поз. 1, 2)
N_UP = Vector((0.0, 1.0, 0.0))          # нормаль площадки L.H.: по оси цилиндров ряда (рис.: поз. 2 наклонена вместе с рядом);
H_VEC = Vector((0.0, 0.0, 1.0))         #   у R.H. (поз. 1) площадка по рисунку горизонтальна — см. _bank
H_PAD, T_PAD = 0.110, 0.014             # от оси трубы до низа площадки (рис.: высокая горловина ≈ 2 диаметра трубы над ней), толщина
# площадка — под входной фланец турбины 6505-61-4370 (docs/measure/turbo_KTR110L…: фланец 148 × 101, отверстия 113,6 × 74,
# окна 38,5 × 63 с шагом 47,2 вдоль оси турбины = вдоль трубы). Было 128 × 88, отверстия 102 × 66 (ОЦЕНКА без фото).
PU, PV = 0.074, 0.0505                  # полуразмеры площадки
PAD_HOLES = [(su * 0.0568, sv * 0.037) for su in (-1, 1) for sv in (-1, 1)]
TURBO_PADS = {}                         # sgn → (центр верха площадки, X·f, nu, hv, матрица ряда): для hd785_turbo.build_turbos
STUD_R, STUD_L, STUD_IN = 0.006, 0.070, T_PAD
NA, NB, NRC = 0.034, 0.028, 0.020       # горловина: полудлина (вдоль трубы), полуширина, радиус углов сечения
RF, RR, RS, RT = 0.050, 0.012, 0.008, 0.020   # галтели: передняя (колено), задняя, боковые у трубы, расширение под площадкой
GX, GZ = 0.018, 0.0105                 # расширение горловины под площадкой
T_W = 0.007                             # стенка горловины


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


def _funnel(bm, c):
    """Полость окна центральной секции: окно 53×61 до d = 5 мм, сужение по y до ±16 к d = 20, далее до оси трубы
    (как в отливке концевой — hd785_exhaust_cast.funnel): вырез не выходит за стенку трубы."""
    rings = []
    hx = CAST.WU / 1000
    for d, hy in ((-2.0, CAST.WV), (5.0, CAST.WV), (20.0, 16.0), (D_C * 1000, 16.0)):
        r = min(CAST.WR, hy - 1.0) / 1000
        rings.append([bm.verts.new(HF._bl((u, YC + v, _zd(d / 1000)))) for u, v in _rr(c - hx, c + hx, -hy / 1000, hy / 1000, r)])
    _skin(bm, rings)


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


def _ax(u):
    return Vector((u, YC, _zd(D_C)))


def _skin(bm, rings):
    n = len(rings[0])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def _fil(r, h, hc):
    """Вогнутая галтель радиуса r: вылет при высоте h, касание стенки на hc, основание на hc − r."""
    d = hc - h
    if d <= 0: return 0.0
    if d >= r: return r
    return r - math.sqrt(r * r - d * d)


def _bank(coll, M, sgn):
    s = 1 if sgn > 0 else -1
    Mx = HH.head_matrix(sgn, 0)
    out = []

    def P(tag, pn, bm, mat="steel", rho=RHO_ST, smooth=True):
        o = HB._part(coll, M, tag, pn, bm, mat, rho, smooth); out.append(o); return o

    q = sorted(HH.EX_X + s * i * HB.PITCH for i in range(6))           # окна по возрастанию местной x
    ma, mb = (q[1] + q[2]) / 2, (q[3] + q[4]) / 2                      # скользящие соединения
    f = -s                                                             # «вперёд по двигателю» в местной x
    um = (q[2] + q[3]) / 2
    if s > 0:                                                          # рис. A1510 поз. 1 (R.H.): площадка горизонтальна (по вертикали двигателя)
        ca, sa = math.cos(HB.ALPHA), math.sin(HB.ALPHA)
        nu, hv = Vector((0.0, ca, -sa)), Vector((0.0, sa, ca))
        rf = 0.022                                                     # рис.: передняя кромка горловины вертикальна, галтель малая
    else:                                                              # поз. 2 (L.H.): площадка наклонена вместе с рядом
        nu, hv = N_UP, H_VEC
        rf = RF                                                        # рис.: от раструба к площадке — длинный скат

    def P3(u, d):
        return Vector((u, YC, _zd(d)))

    def ports(b, qs, throat=True):                                     # фланец окна и горловина до трубы
        for c in qs:
            HF._prism_uv(b, (0, 0, _zd(T_G)), X, Y, -Z, HF._ccw(_rr(c - FU, c + FU, YC - FV, YC + FV, 0.006)), T_FL)
            if throat: HF._prism_uv(b, (0, 0, _zd(D_FB - 0.001)), X, Y, -Z, HF._ccw(_rr(c - TU, c + TU, YC - TV, YC + TV, 0.010)), D_C - 0.016 - D_FB + 0.001)   # до середины стенки трубы, не выходя наружу

    def web(b, c0, c1):                                                # продольное ребро между фланцами (фото: по оси трубы со стороны фланцев)
        HF._box(b, c0 + FU - 0.002, c1 - FU + 0.002, YC - 0.004, YC + 0.004, _zd(D_C), _zd(D_FB - 0.001))

    def pcut(b, qs):                                                   # окна (воронкой) и отверстия болтов
        for c in qs:
            _funnel(b, c)
            for su in (-1, 1):
                for sv in (-1, 1):
                    HB._solid_cyl(b, Vector((c + su * BX, YC + sv * BY, _zd(-0.002))), -Z, R_HOLE, D_FB + 0.004, 12)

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

    # ---------- центральная секция: раструбы с двух концов, два окна, высокая горловина, площадка турбокомпрессора
    pn_c, tag_c = ("6215-11-5172", "exhaust_manifold_center_rh") if s > 0 else ("6215-11-5182", "exhaust_manifold_center_lh")
    u0 = ma - BELL0; L = mb - ma + 2 * BELL0
    b = _new(); HF._rev(b, P3(u0, D_C), X, [(HF.TINY, 0), (R_BELL - 0.002, 0), (R_BELL, 0.002), (R_BELL, L_BELL), (R_O, L_BELL + 0.010),
                                            (R_O, L - L_BELL - 0.010), (R_BELL, L - L_BELL), (R_BELL, L - 0.002), (R_BELL - 0.002, L), (HF.TINY, L)], 48)
    sc = HF._obj(coll, M, tag_c, b, "steel", RHO_CI, False)
    up = um - f * 0.020                                                # центр площадки (рис.: на 13–27 мм назад от середины окон)
    ax0 = P3(up, D_C)                                                  # ось трубы под горловиной
    def at(w, h, z):                                                   # точка: w — вперёд по двигателю от центра горловины, h — по оси цилиндров, z — наружу
        return ax0 + X * (f * w) + nu * h + hv * z
    h0 = 0.030
    def ring(h, t):                                                    # сечение горловины на высоте h (t — стенка внутрь)
        rt = max(0.0, h - (H_PAD - RT)) / RT
        g = 1.0 - math.sqrt(max(0.0, 1.0 - min(1.0, rt) ** 2))
        if t == 0:
            wf = NA + _fil(rf, h, h0 + rf) + GX * g
            wr = NA + _fil(RR, h, h0 + RR) + GX * g
            ro = R_O - 0.0008                                          # боковая галтель к цилиндру трубы (чуть утоплена в трубу)
            zc = NB + RS; hc = math.sqrt(max(0.0, (ro + RS) ** 2 - zc * zc)); ht = hc * ro / (ro + RS)
            if h < ht:
                zl = math.sqrt(max(1e-8, (ro - 0.0004) ** 2 - h * h))
            else:
                zl = NB + GZ * g + _fil(RS, h, hc)
        else:
            hh = max(h, R_I - 0.002)
            wf = NA - t + _fil(rf + t, hh, h0 + rf) + GX * g
            wr = NA - t + _fil(RR + t, hh, h0 + RR) + GX * g
            zl = NB - t + GZ * g
        rc = min(NRC - t, zl - 0.002)
        return [at(w, h, z) for w, z in _rr(-wr, wf, -zl, zl, rc, 4)]
    def loft(b, h_lo, h_hi, t):
        hs, h = [], h_lo
        while h < h_hi - 1e-6:
            hs.append(h); h += 0.001 if h < 0.040 else (0.004 if h < H_PAD - RT - 0.004 else 0.002)
        hs.append(h_hi)
        _skin(b, [[b.verts.new(HF._bl(p)) for p in ring(h, t)] for h in hs])
    po = P3(0.0, D_C) + nu * H_PAD                                   # низ площадки (x задаётся отдельно)
    hp = H_PAD - 0.025                                                 # пробка 8 — на переднем торце горловины под площадкой (рис.)
    pp = at(NA - 0.004, hp, 0.0)
    dp = X * f
    sdir = (nu * 0.8 + hv * 0.6).normalized()                     # датчики снизу под свесом площадки со стороны развала, под углом в горловину (ОЦЕНКА)
    ps = [at(w, H_PAD - 0.015, -0.012) for w in (0.022, -0.023)]
    def add(b):
        ports(b, (q[2], q[3])); web(b, q[2], q[3])
        loft(b, 0.006, H_PAD + 0.001, 0.0)
        HF._prism_uv(b, po, X, hv, nu, HF._ccw(_rr(up - PU, up + PU, -PV, PV, 0.010)), T_PAD)
        HB._solid_cyl(b, pp, dp, 0.0125, 0.010, 32)
        for p in ps:
            HB._solid_cyl(b, p + sdir * 0.006, -sdir, 0.0085, 0.051, 24)    # прилив датчика от самой горловины: отверстие не выходит в воздух
    _op(sc, add, "UNION")
    def cut(b):
        HB._solid_cyl(b, P3(u0 + L_BELL - 0.006, D_C), X, R_I, L - 2 * L_BELL + 0.012, 40)
        for m, e in ((ma, -1), (mb, 1)):                               # расточка раструба на 42 мм (ниппель заходит на 27)
            HB._solid_cyl(b, P3(m + e * (BELL0 + 0.004), D_C), -e * X, RI_BELL, 0.046, 48)
        loft(b, 0.0, H_PAD + 0.002, T_W)
        for sg in (-1, 1):                                             # два окна площадки (двухзаходная турбина)
            c0, c1 = (up - 0.04285, up - 0.00435) if sg < 0 else (up + 0.00435, up + 0.04285)
            # окно начинается у низа площадки: ниже неё горловина уже и вырез вскрыл бы её стенку
            HF._prism_uv(b, po - nu * 0.0005, X, hv, nu, HF._ccw(_rr(c0, c1, -0.0315, 0.0315, 0.012)), T_PAD + 0.0045)
        for hu, hw in PAD_HOLES:
            HB._solid_cyl(b, po + X * (up + hu) + hv * hw + nu * (T_PAD + 0.002), -nu, 0.0065, T_PAD + 0.006, 16)
        HB._solid_cyl(b, pp + dp * 0.010, -dp, 0.008, 0.018, 20)
        for p in ps:
            HB._solid_cyl(b, p + sdir * 0.004, -sdir, 0.0065, 0.050, 16)
        pcut(b, (q[2], q[3]))
    _op(sc, cut, "DIFFERENCE")
    finish(sc, pn_c, tag_c)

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

    # ---------- шпильки турбокомпрессора (две на площадку, по диагонали — ОЦЕНКА), пробка, датчики
    for hu, hw in PAD_HOLES[0::3]:
        p = po + X * (up + hu) + hv * hw + nu * (T_PAD - STUD_IN + 0.0005)
        b = _new(); HF._rev(b, p, nu, [(HF.TINY, 0), (STUD_R - 0.0005, 0), (STUD_R, 0.001), (STUD_R, STUD_L - 0.001), (STUD_R - 0.0005, STUD_L), (HF.TINY, STUD_L)], 16)
        P("turbo_stud", "6151-11-8550", b)
    b = _new(); pf = pp + dp * 0.010                                   # торец прилива пробки
    HF._rev(b, pf - dp * 0.0115, dp, [(HF.TINY, 0), (0.0078, 0), (0.0078, 0.012), (0.0125, 0.012), (0.0125, 0.0145), (HF.TINY, 0.0145)], 20)
    HF._rev(b, pf + dp * 0.0032, dp, [(HF.TINY, 0), (0.0127, 0), (0.0127, 0.009), (HF.TINY, 0.009)], 6)
    P("exhaust_plug", "6215-11-5920", b)
    pn_s = "6219-11-8810" if s > 0 else "6219-11-8820"
    for p0s in ps:
        ds = -sdir
        p = p0s - sdir * 0.045                                         # торец прилива
        b = _new()
        HF._rev(b, p - ds * 0.030, ds, [(HF.TINY, 0), (0.0030, 0), (0.0030, 0.012), (0.0063, 0.012), (0.0063, 0.0295), (HF.TINY, 0.0295)], 16)
        HF._rev(b, p + ds * 0.0002, ds, [(HF.TINY, 0), (0.0110, 0), (0.0110, 0.010), (HF.TINY, 0.010)], 6)
        HF._rev(b, p + ds * 0.0105, ds, [(HF.TINY, 0), (0.0080, 0), (0.0080, 0.022), (0.0040, 0.026), (0.0040, 0.036), (HF.TINY, 0.036)], 16)   # длина корпуса — ОЦЕНКА
        P("exhaust_temp_sensor", pn_s, b)
    TURBO_PADS[s] = (po + X * up + nu * T_PAD, X, nu, hv, Mx)
    for o in out:
        o.matrix_world = Mx
    return out


def build_exhaust(coll, M):
    HW._fig(FIG)
    return _bank(coll, M, +1) + _bank(coll, M, -1)
