"""Выпускные коллекторы двигателя SAA12V140E-3 (HD785-7) — рис. A1510-004001 «Exhaust Manifold».

Состав по каталогу (детали на самих коллекторах): центральные секции 6215-11-5172 R.H. (1) и 6215-11-5182 L.H. (2),
концевые секции 6215-11-5111 ×2 (3) и 6215-11-5131 ×2 (4), прокладки окон 6218-11-5880 ×12 (5), болты 01020-11095 ×48 (6)
с проставками 6215-11-5720 ×48 (7), пробки 6215-11-5920 ×2 (8), шпильки турбокомпрессоров 6151-11-8550 ×4 (9),
датчики температуры газа 6219-11-8810 ×2 (10, на правом) и 6219-11-8820 ×2 (11, на левом).
Жгут датчиков с кронштейнами и скобами (поз. 12–46) — отдельный этап, здесь не построен.

Построено по рисунку и фото (komatsu.com, 6215-11-5111 и 6215-11-5131 — по 10 ракурсов):
  • коллекторы стоят в развале, на выпускных окнах головок со стороны развала;
  • каждый ряд — три секции по два окна: концевая — центральная — концевая; детали 3 и 4 одинаковы на обоих рядах;
  • труба ≈Ø67 идёт вплотную за фланцами; фланец окна ≈72×106 с 4 отверстиями по углам, окно ≈46×62;
    болты М10×95 с трубчатыми проставками 45 мм опираются на тыльную сторону фланца (фото: цековки на фланце);
  • концевая секция (фото): ниппель с буртом со стороны центра, торцевое окно — через колено трубы,
    продольное ребро по оси трубы от бурта до дальнего фланца, по три пояса резьбовых бобышек поперёк трубы (по две в поясе);
  • центральная (рис. поз. 1, 2): раструбы с обоих концов под ниппели, два окна, высокая горловина (площадка ≈110 мм
    над осью трубы), площадка турбокомпрессора с двумя окнами и 4 отверстиями; у R.H. площадка горизонтальна и передняя
    кромка горловины вертикальна, у L.H. площадка наклонена вместе с рядом, от раструба к ней — длинный скат;
    пробка 8 — на переднем торце горловины под площадкой, два датчика — в приливах под свесом площадки со стороны развала.
Размеры — ОЦЕНКА по фото и рисунку (чертежей нет); привязка к окнам головок — по hd785_head (EX_*).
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

FIG = "A1510-004001"
RHO_ST, RHO_CI = 7850.0, 7200.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ZE = -HH.HZ - 0.010                     # плоскость фланца выпускного окна головки (местная z)
T_G = 0.0015                            # прокладка 6218-11-5880
T_FL = 0.014                            # фланец секции
D_FB = T_G + T_FL                       # тыльная плоскость фланца (опора проставок)
# труба (фото 6215-11-5111/5131 на komatsu.com: труба ≈Ø67 вплотную за фланцами, между фланцами — продольное ребро)
D_C, R_O, R_I = 0.058, 0.0335, 0.0275   # ось трубы (глубина от плоскости фланца), наружный и внутренний радиусы
YC = HH.EX_Y
FU, FV = HH.EX_FL                       # полуразмеры фланца (по x, по y)
BX = HH.EX_BOLTS[2][0] - HH.EX_X        # болты окна от его центра
BY = HH.EX_BOLTS[1][1] - HH.EX_Y
TU, TV = 0.030, 0.034                   # горловина окна между фланцем и трубой (полуразмеры)
L_SP, R_SP, RI_SP = 0.045, 0.007, 0.0053  # проставка 6215-11-5720 (стоит на тыльной стороне фланца, вдоль трубы)
BOLT_D, BOLT_L = 0.010, 0.095           # болт 01020-11095 (М10×95)
R_HOLE = 0.0055
RBE = R_O + 0.003                       # радиус колена к торцевому окну концевой секции (фото: колено «впритык»)
# резьбовые бобышки концевых секций (фото: поперёк трубы, по две на поясе — у фланца и у оси трубы; резьба на торцах)
R_POST, L_POST, D_POST = 0.009, 0.060, (0.022, 0.042)
# скользящее соединение: ниппель концевой секции с буртом, раструб центральной (от плоскости стыка m)
R_SPG, R_COL, L_IN = 0.0355, 0.0425, 0.032
R_BELL, RI_BELL, L_BELL = 0.046, 0.0365, 0.045
# центральная секция: горловина и площадка турбокомпрессора (рис. A1510, поз. 1, 2)
N_UP = Vector((0.0, 1.0, 0.0))          # нормаль площадки L.H.: по оси цилиндров ряда (рис.: поз. 2 наклонена вместе с рядом);
H_VEC = Vector((0.0, 0.0, 1.0))         #   у R.H. (поз. 1) площадка по рисунку горизонтальна — см. _bank
H_PAD, T_PAD = 0.110, 0.014             # от оси трубы до низа площадки (рис.: высокая горловина ≈ 2 диаметра трубы над ней), толщина
PU, PV = 0.064, 0.044                   # полуразмеры площадки
PAD_HOLES = [(su * 0.051, sv * 0.033) for su in (-1, 1) for sv in (-1, 1)]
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


def _elbow(bm, c, t0, n, rb, r0, r1, k=12, seg=32, ext=0.0):
    """Колено: дуга радиуса rb от точки c с касательной t0 до касательной n (90°), сечение — круг r0→r1; ext — продление концов."""
    c, t0, n = Vector(c), Vector(t0).normalized(), Vector(n).normalized()
    ctr = c + n * rb
    w = t0.cross(n).normalized()
    rings = []
    for j in range(-1, k + 2):
        a = max(0.0, min(1.0, j / k)) * math.pi / 2
        p = ctr - n * rb * math.cos(a) + t0 * rb * math.sin(a)
        tg = t0 * math.cos(a) + n * math.sin(a)
        if j < 0: p = p - tg * ext
        if j > k: p = p + tg * ext
        r = r0 + (r1 - r0) * max(0.0, min(1.0, j / k))
        e1 = w; e2 = tg.cross(w).normalized()
        rings.append([bm.verts.new(HF._bl(p + (e1 * math.cos(2 * math.pi * i / seg) + e2 * math.sin(2 * math.pi * i / seg)) * r)) for i in range(seg)])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def _rr(u0, u1, v0, v1, r, n=4):
    """Скруглённый прямоугольник [(u, v)] против часовой."""
    pts = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return pts


def _win(cu, cv):
    wx, wy, wc = HH.EX_WIN
    return [(cu - wx + wc, cv - wy), (cu + wx - wc, cv - wy), (cu + wx, cv - wy + wc), (cu + wx, cv + wy - wc),
            (cu + wx - wc, cv + wy), (cu - wx + wc, cv + wy), (cu - wx, cv + wy - wc), (cu - wx, cv - wy + wc)]


def _ax(u):
    return Vector((u, YC, _zd(D_C)))


def _pipe(bm, path, r, seg=40):
    """Труба по ломаной в плоскости x–z (y постоянна): path — [(Vector, касательная)], сечение — круг r."""
    rings = []
    for p, t in path:
        t = Vector(t).normalized(); e2 = t.cross(Y).normalized()
        rings.append([bm.verts.new(HF._bl(p + (Y * math.cos(2 * math.pi * i / seg) + e2 * math.sin(2 * math.pi * i / seg)) * r)) for i in range(seg)])
    _skin(bm, rings)


def _skin(bm, rings):
    n = len(rings[0])
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def _arc_path(p0, t0, n, rb, k=14):
    """Дуга 90° от p0 (касательная t0) до касательной n."""
    ctr = p0 + n * rb
    out = []
    for j in range(1, k + 1):
        a = math.pi / 2 * j / k
        out.append((ctr - n * rb * math.cos(a) + t0 * rb * math.sin(a), t0 * math.cos(a) + n * math.sin(a)))
    return out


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

    def pcut(b, qs, depth=D_C):                                        # окна и отверстия болтов
        for c in qs:
            HF._prism_uv(b, (0, 0, _zd(-0.002)), X, Y, -Z, HF._ccw(_win(c, YC)), depth + 0.002)
            for su in (-1, 1):
                for sv in (-1, 1):
                    HB._solid_cyl(b, Vector((c + su * BX, YC + sv * BY, _zd(-0.002))), -Z, R_HOLE, D_FB + 0.004, 12)

    def finish(o, pn, tag):
        HB._weld(o); _seal(o); o["mass"] = float(HB._vol(o) * RHO_CI); HW._mark(o, tag, pn, o["mass"]); out.append(o)

    # ---------- концевые секции 4 (6215-11-5131) и 3 (6215-11-5111): ниппель к центру, торцевое окно — через колено
    def end_section(qa, qb, m, pn, tag):
        e = 1.0 if qb > qa else -1.0                                   # от стыка к глухому концу
        ex = X * e
        def path(r_end_d, u_start):
            pts = [(P3(u_start, D_C), ex)]
            ub = qb - e * RBE
            pts.append((P3(ub, D_C), ex))
            pts += _arc_path(P3(ub, D_C), ex, Z, RBE)                  # к головке (+z)
            pts.append((P3(qb, r_end_d), Z))
            return pts
        b = _new(); _pipe(b, path(D_FB - 0.002, m + e * 0.008), R_O)
        o = HF._obj(coll, M, tag, b, "steel", RHO_CI, False)
        st = [qa - e * 0.054, qa + e * 0.050, qb - e * 0.046]          # пояса резьбовых бобышек (фото)
        def add(b):
            HF._rev(b, P3(m + e * 0.016, D_C), -ex, [(HF.TINY, 0), (0.030, 0), (0.030, 0.005), (R_COL, 0.005), (R_COL, 0.010), (R_SPG, 0.010),
                                                    (R_SPG, 0.016 + L_IN - 0.003), (R_SPG - 0.002, 0.016 + L_IN), (HF.TINY, 0.016 + L_IN)], 48)
            ports(b, (qa,)); ports(b, (qb,), False); web(b, min(qa, qb), max(qa, qb))
            u1 = m + e * 0.010; HF._box(b, min(u1, qa), max(u1, qa), YC - 0.004, YC + 0.004, _zd(D_C), _zd(D_FB - 0.001))   # ребро от бурта (фото)
            for u in st:
                for d in D_POST:
                    HB._solid_cyl(b, Vector((u, YC - L_POST, _zd(d))), Y, R_POST, 2 * L_POST, 24)
        _op(o, add, "UNION")
        def cut(b):
            pts = [(P3(m - e * (L_IN + 0.006), D_C), ex)] + path(D_FB + 0.004, 0)[1:]
            _pipe(b, pts, R_I)
            pcut(b, (qa,)); pcut(b, (qb,), D_FB + 0.008)
            for u in st:
                for d in D_POST:
                    for sy in (-1, 1):
                        HB._solid_cyl(b, Vector((u, YC + sy * (L_POST + 0.002), _zd(d))), -sy * Y, 0.0034, 0.016, 12)
        _op(o, cut, "DIFFERENCE")
        finish(o, pn, tag)

    end_section(q[1], q[0], ma, "6215-11-5131", "exhaust_manifold_end4")
    end_section(q[4], q[5], mb, "6215-11-5111", "exhaust_manifold_end3")

    # ---------- центральная секция: раструбы с двух концов, два окна, высокая горловина, площадка турбокомпрессора
    pn_c, tag_c = ("6215-11-5172", "exhaust_manifold_center_rh") if s > 0 else ("6215-11-5182", "exhaust_manifold_center_lh")
    u0 = ma - 0.002; L = mb - ma + 0.004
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
            HB._solid_cyl(b, p - sdir * 0.012, -sdir, 0.0085, 0.033, 24)
    _op(sc, add, "UNION")
    def cut(b):
        HB._solid_cyl(b, P3(ma + L_IN + 0.002, D_C), X, R_I, mb - ma - 2 * L_IN - 0.004, 40)
        for m, e in ((ma, -1), (mb, 1)):
            HB._solid_cyl(b, P3(m + e * 0.004, D_C), -e * X, RI_BELL, L_IN + 0.008, 48)
        loft(b, 0.0, H_PAD + 0.002, T_W)
        for sg in (-1, 1):                                             # два окна площадки (двухзаходная турбина)
            c0, c1 = (up - 0.045, up - 0.005) if sg < 0 else (up + 0.005, up + 0.045)
            HF._prism_uv(b, po - nu * 0.004, X, hv, nu, HF._ccw(_rr(c0, c1, -0.024, 0.024, 0.010)), T_PAD + 0.008)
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
                b = _new(); HF._tube(b, p, -Z, RI_SP, R_SP, L_SP, 24); P("exhaust_spacer", "6215-11-5720", b)
                b = _new(); HF._bolt(b, p - Z * L_SP, -Z, BOLT_D, BOLT_L); P("exhaust_bolt", "01020-11095", b)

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
    for o in out:
        o.matrix_world = Mx
    return out


def build_exhaust(coll, M):
    HW._fig(FIG)
    return _bank(coll, M, +1) + _bank(coll, M, -1)
