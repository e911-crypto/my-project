"""Передний привод SAA12V140E-3 (HD785-7): промежуточные шестерни, картер шестерён, передняя крышка и их детали.

Каталог: A2050-001001 (Idle Gears, рис. 40), A2041-013001 (Front Gear Train Case двигателей 511591-, рисунок 28: переходник 6219-61-8730),
A2040-002001 (Front Cover, рис. 27). Замеры — docs/measure/front_gears_A2050.md; отливки — hd785_gearcase, зубья — hd785_helical.
Схема (не симметрична): коленвал 45 → большие промежуточные 75 → на их ступицах малые 40; левый распредвал — прямо от малой, правый — через
шестерню 5 (45). От малых — приводы ТНВД (48), от правой большой — водяной насос (25) и масляный насос (27). Передаточное (75/45)·(48/40) = 2.
Оси: x назад, y вверх, z влево; числа замеров — мм.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_helical as HE  # noqa: E402

FIG_I, FIG_C, FIG_F = "A2050-001001", "A2041-013001", "A2040-002001"
RHO, RHO_AL, RHO_GK = 7850.0, 2700.0, 1200.0
X = Vector((1, 0, 0))
M_G = HE.MT / 1e3
N_CR, N_BIG, N_SM, N_CAM, N_I5, N_FH, N_FL, N_WP, N_OP = 45, 75, 40, 48, 45, 48, 48, 25, 27
HAND = {"crank": -1, "big": 1, "small": 1, "g5": -1, "cam_R": 1, "cam_L": -1, "fh": -1, "fl": -1, "wp": -1, "op": -1}     # +1 — правый наклон (фото)
XB, X_GK, X_PL, X_JT, X_CV0, X_CV1 = [w / 1e3 for w in (GC.W_BLK, GC.W_GK, GC.W_PL, GC.W_JT, GC.W_CI, GC.W_CF)]
R_TR, X_TR, TR_PCD, R_TRB = 0.0955, X_CV1 - 0.050, 0.082, 0.070               # цапфа передней опоры: наружный R, передний торец, болты, расточка
XR = -672.0                                                                 # сечение, в котором заданы фазы зубьев
# ряды вдоль оси, мм (рис. 40 и 59, фото шестерён; ± 2)
W_SM = (-688.0, -656.0)                                                     # венец малых шестерён 6215-31-6100
W_BIG = {-1: (-720.0, -688.0), 1: (-723.0, -691.0)}                          # венцы больших: справа 6160, слева 6120
W_CRG = (-711.0, -666.0)                                                    # шестерня коленвала 6215-31-1140
W_CAMG = (-673.2, -655.9)                                                   # шестерни распредвалов
W_G5 = (-673.2, -653.2)                                                     # венец шестерни 5


# ------------------------------ оси (y, z), м ------------------------------
def cam_c(s):
    c = HB.cam_center(s); return (c.y, c.z)


def _toward(c0, p, d):
    """Точка на расстоянии d (мм) от оси c0 в сторону замера p (мм)."""
    v = Vector((p[0] / 1e3 - c0[0], p[1] / 1e3 - c0[1])).normalized() * (d / 1e3); return (c0[0] + v.x, c0[1] + v.y)


def _cross(a, ra, b, rb, near):
    """Точка на расстояниях ra, rb (мм) от осей a и b, ближайшая к замеру near (мм)."""
    ra, rb = ra / 1e3, rb / 1e3; dy, dz = b[0] - a[0], b[1] - a[1]; D = math.hypot(dy, dz)
    t = (ra * ra - rb * rb + D * D) / (2 * D); h = math.sqrt(ra * ra - t * t); u, v = (dy / D, dz / D), (-dz / D, dy / D)
    P = [(a[0] + u[0] * t + s * v[0] * h, a[1] + u[1] * t + s * v[1] * h) for s in (1, -1)]
    return min(P, key=lambda p: math.hypot(p[0] - near[0] / 1e3, p[1] - near[1] / 1e3))


_d = lambda a, b: HE.rp(a) + HE.rp(b)


def idler_c(s):
    """Ось больших промежуточных: слева — от коленвала и левого распредвала, справа — по замеру рис. 81 на межосевом с коленвалом."""
    if s > 0: return _cross((0.0, 0.0), _d(N_CR, N_BIG), cam_c(1), _d(N_SM, N_CAM), (132.0, 184.0))
    return _toward((0.0, 0.0), (77.5, -211.2), _d(N_CR, N_BIG))


def idler5_c():
    return _cross(idler_c(-1), _d(N_SM, N_I5), cam_c(-1), _d(N_I5, N_CAM), (203.0, -112.0))


def wpump_c(s=-1):
    return _toward(idler_c(-1), (-73.0, -329.0), _d(N_BIG, N_WP))


def fph_c(s=-1):
    return _toward(idler_c(-1), (64.0, -375.0), _d(N_SM, N_FH))


def fpl_c():
    return _toward(idler_c(1), (21.5, 308.0), _d(N_SM, N_FL))                 # центр расточки фланца на рис. 28


def opump_c():
    return _toward(idler_c(-1), (GC.OP_C[1], GC.OP_C[0]), _d(N_BIG, N_OP))


C13 = (-0.100, 0.360)                                                      # окно под крышку 6219-21-1810 (рис. 28)


def axes_mm():
    A = {"idl_R": idler_c(-1), "idl_L": idler_c(1), "g5": idler5_c(), "wp": wpump_c(), "c13": C13, "fh": fph_c(), "fl": fpl_c()}
    return {k: (v[0] * 1e3, v[1] * 1e3) for k, v in A.items()}


_phase = HE.phase


def phases():
    """Углы центра зуба в сечении XR: коленвал и распредвалы 0, остальные — из зацепления."""
    P = {"crank": 0.0, "cam_L": 0.0, "cam_R": 0.0}; R, L, G5 = idler_c(-1), idler_c(1), idler5_c()
    P["big_R"], P["big_L"] = _phase((0, 0), N_CR, 0.0, R, N_BIG), _phase((0, 0), N_CR, 0.0, L, N_BIG)
    P["small_L"] = _phase(cam_c(1), N_CAM, 0.0, L, N_SM); P["g5"] = _phase(cam_c(-1), N_CAM, 0.0, G5, N_I5)
    P["small_R"] = _phase(G5, N_I5, P["g5"], R, N_SM)
    P["fh"], P["fl"] = _phase(R, N_SM, P["small_R"], fph_c(), N_FH), _phase(L, N_SM, P["small_L"], fpl_c(), N_FL)
    P["wp"], P["op"] = _phase(R, N_BIG, P["big_R"], wpump_c(), N_WP), _phase(R, N_BIG, P["big_R"], opump_c(), N_OP)
    return P


# ------------------------------ болты валов и отверстия блока ------------------------------
D12 = {-1: Vector((0.0, 0.93, -0.37)).normalized(), 1: Vector((0.0, 0.95, 0.32)).normalized()}       # линия двух болтов вала 12 (рис. 81)
S12, S7 = 0.016, 0.0155
R_POCK, D_POCK = 0.03025, 0.0105                                            # гнёзда под пояски валов 12 и 7 в торце блока (рис. 81)


def block_holes():
    """Отверстия в переднем торце блока: (точка на торце, радиус, глубина)."""
    P = lambda z, y: Vector((XB, y / 1e3, z / 1e3))
    out = [(P(z, y), 0.0061, 0.022) for z, y in GC.CASE_BOLTS] + [(P(z, y), 0.0061, 0.024) for z, y in GC.THRU130[:5] + GC.THRU145 + GC.PADB]
    for s in (1, -1):
        c = Vector((XB, *idler_c(s))); out += [(c, R_POCK, D_POCK)] + [(c + D12[s] * d, 0.0061, 0.034) for d in (-S12, S12)]
    c = Vector((XB, *idler5_c())); out += [(c, R_POCK, D_POCK)] + [(c + Vector((0, d, 0)), 0.0061, 0.037) for d in (-S7, S7)]
    return out


# ------------------------------ построение ------------------------------
def solid_rev(bm, p, a, prof, seg=48):
    """Сплошное тело вращения без осевого канала: prof — [(r, t)] от оси до оси, крайние точки r > 0 закрываются дисками (м)."""
    a = Vector(a).normalized(); u, v = HF._perp(a); p = Vector(p)
    R = [[bm.verts.new(HF._bl(p + a * t + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)) for k in range(seg)] for r, t in prof]
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
    for A, B in zip(R, R[1:]):
        for k in range(seg): bm.faces.new((A[k], B[k], B[(k + 1) % seg], A[(k + 1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _drill_bm(bm, holes, seg=24):
    """Отверстия решателем MANIFOLD: [((x, y, z) мм, ось внутрь, r, глубина)]."""
    c = bmesh.new()
    for p, a, r, L in holes: GC.cyl_dir(c, p, a, r, L, seg)
    return GC.bool_mf(GC._norm(bm), GC._norm(c))


def build_gears(coll, M, put):
    """Промежуточные шестерни A2050-001001."""
    HW._fig(FIG_I); PH = phases(); mm = lambda c: (c[0] * 1e3, c[1] * 1e3); rnd = HE.rnd
    for s, pn, side in ((-1, "6215-31-6160", "R"), (1, "6215-31-6120", "L")):
        c = mm(idler_c(s)); xf, xb = W_BIG[s]; P = lambda x, r=0.0, a=0.0: (x, c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))
        hf, rh, w0, w1 = (-712.5, 67.0, -709.0, -699.0) if s < 0 else (-718.5, 65.7, -712.0, -702.0)              # торец ступицы, её радиус, диск
        # вал 6215-31-6431: поясок Ø60 в блоке, фланец Ø86 у торца блока, шейка Ø55
        bm = bmesh.new(); solid_rev(bm, Vector(P(-621.5)) / 1e3, -X, [(.029, 0), (.030, .001), (.030, .010), (.042, .010), (.043, .011), (.043, .031), (.042, .032), (.0275, .032), (.0275, .0815), (.0265, .0825)], 56)
        _drill_bm(bm, [(Vector((-704.0, *c)) + D12[s] * d, X, 6.6, 90.0) for d in (-16.0, 16.0)] + [((-679.0, c[0], c[1] + 27.5), (0, 0, -1), 3.0, 27.0)])
        put("idler_shaft", "6215-31-6431", bm)
        for x0 in (-656.0, -704.0):                                          # упорные подшипники 6215-31-6131: бронзовое кольцо с восемью канавками
            bm = bmesh.new(); HF._tube(bm, Vector(P(x0 + 0.05)) / 1e3, X, .028, .0430, .0024, 48); k = bmesh.new()
            for i in range(8):
                a = math.radians(45 * i + 11.0); q = [(27.0, -1.6), (44.5, -1.6), (44.5, 1.6), (27.0, 1.6)]
                z = [(c[1] + r * math.sin(a) + t * math.cos(a), c[0] + r * math.cos(a) - t * math.sin(a)) for r, t in q]
                f = 1 if x0 > -700 else -1; xa = x0 + 0.05 + (2.4 if f > 0 else 0.0)                # канавки — к вращающейся ступице
                HF._prism_zy(k, HF._ccw([(z_ / 1e3, y_ / 1e3) for z_, y_ in z]), (xa - 0.8) / 1e3, (xa + 0.8) / 1e3)
            put("idler_thrust", "6215-31-6131", GC.bool_mf(GC._norm(bm), GC._norm(k)), "bronze", 8800.0)
        # малая шестерня: ступица R 43,5 центрирует большую; шесть резьбовых М10 и штифт
        ph = PH["small_" + side]; xs, xe = W_SM
        bm = HE.gear(N_SM, HAND["small"], ph, XR, xs, xe, c, [(62.9, xs), (62.9, xs + .5), (43.5, xs + .5), (43.5, -700.5), (42.5, -701.5), (32.0, -701.5), (31.0, -700.5), (31.0, xe - 1), (32.0, xe), (66.0, xe)])
        A6 = [30.0 + 60.0 * k for k in range(6)]; AD = 60.0
        _drill_bm(bm, [(P(xs + .5, 54.5, a), X, 4.4, 40.0) for a in A6] + [(P(xs + .5, 54.5, AD), X, 5.0, 11.0)], 20)
        put("idler_gear_small", "(без номера) Gear", bm)
        bm = bmesh.new(); HF._tube(bm, Vector(P(-700.5)) / 1e3, X, .02755, .03095, .044, 48); put("idler_bushing", "6212-31-6130", _oil(bm, c, -679.0), "bronze", 8800.0)
        # большая шестерня: обод, диск, ступица; три круглых окна, шесть болтов и штифт
        rs = -687.7
        body = rnd([(128.0, xf), (115.6, w0), (rh, w0), (rh, hf), (44.6, hf), (43.6, hf + 1), (43.6, rs), (62.6, rs), (rh, w1), (115.6, w1), (128.0, xb)], {1: 5.0, 2: 3.0, 9: 5.0})
        bm = HE.gear(N_BIG, HAND["big"], PH["big_" + side], XR, xf, xb, c, body, 120)
        _drill_bm(bm, [(P(hf, 54.5, a), X, 5.5, 60.0) for a in A6] + [(P(rs, 54.5, AD), -X, 5.0, 11.0)] + [(P(w0, 86.0, 90 + 120 * k), X, 14.8, 40.0) for k in range(3)], 28)
        put("idler_gear", pn, bm)
        for a in A6:
            bm = bmesh.new(); HF._bolt(bm, Vector(P(hf, 54.5, a)) / 1e3, -X, .010, .040); put("idler_gear_bolt", "01010-81040", bm)
        bm = bmesh.new(); solid_rev(bm, Vector(P(rs - 10.0, 54.5, AD)) / 1e3, X, [(.0043, 0), (.00495, .001), (.00495, .019), (.0043, .020)], 20); put("idler_gear_dowel", "6127-21-1260", bm)
        # пластина 6215-31-6470 и два болта 01011-81210 через вал в блок
        bm = bmesh.new(); solid_rev(bm, Vector(P(-704.0)) / 1e3, -X, [(.031, 0), (.031, .007), (.030, .008)], 48)
        _drill_bm(bm, [(Vector((-712.0, *c)) + D12[s] * d, X, 6.6, 12.0) for d in (-16.0, 16.0)]); put("idler_plate", "6215-31-6470", bm)
        for d in (-16.0, 16.0):
            bm = bmesh.new(); HF._bolt(bm, (Vector((-712.0, *c)) + D12[s] * d) / 1e3, -X, .012, .110); put("idler_shaft_bolt", "01011-81210", bm)
    # шестерня 5 (сборка 6215-31-6500) между малой правой и правым распредвалом
    c = mm(idler5_c()); P = lambda x, dy=0.0, dz=0.0: Vector((x, c[0] + dy, c[1] + dz)); xf, xb = W_G5
    bm = bmesh.new(); solid_rev(bm, P(-621.5) / 1e3, -X, [(.029, 0), (.030, .001), (.030, .010), (.038, .010), (.039, .011), (.039, .015), (.028, .015), (.028, .051), (.027, .052)], 48)
    _drill_bm(bm, [(P(-673.5, d), X, 6.6, 60.0) for d in (-15.5, 15.5)] + [((-655.0, c[0], c[1] + 28.0), (0, 0, -1), 3.0, 27.0)]); put("idler5_shaft", "6215-31-6420", bm)
    body = rnd([(72.8, xf), (64.7, xf + 5.5), (41.0, xf + 5.5), (41.0, xf), (32.5, xf), (31.5, xf + 1), (31.5, -637.7), (32.5, -636.7), (41.0, -636.7), (41.0, xb - 5.5), (64.7, xb - 5.5), (72.8, xb)], {1: 3.0, 2: 2.0, 9: 2.0, 10: 3.0})
    bm = HE.gear(N_I5, HAND["g5"], PH["g5"], XR, xf, xb, c, body); k = bmesh.new()
    for i in range(4):                                                       # масляные канавки на торцах ступицы (рис. 40)
        a = math.radians(45 + 90 * i); q = [(29.0, -2.0), (43.0, -2.0), (43.0, 2.0), (29.0, 2.0)]
        z = HF._ccw([((c[1] + r * math.sin(a) + t * math.cos(a)) / 1e3, (c[0] + r * math.cos(a) - t * math.sin(a)) / 1e3) for r, t in q])
        for x0 in (xf, -636.7): HF._prism_zy(k, z, (x0 - 1.5) / 1e3, (x0 + 1.5) / 1e3)
    put("idler5_gear", "(без номера) Gear", GC.bool_mf(GC._norm(bm), GC._norm(k)))
    bm = bmesh.new(); HF._tube(bm, P(-672.7) / 1e3, X, .02805, .03145, .0355, 48); put("idler5_bushing", "6215-31-6150", _oil(bm, c, -655.0), "bronze", 8800.0)
    bm = bmesh.new(); solid_rev(bm, P(-673.5) / 1e3, -X, [(.036, 0), (.036, .0042), (.0352, .005)], 40)
    _drill_bm(bm, [(P(-678.5, d), X, 6.6, 9.0) for d in (-15.5, 15.5)]); put("idler5_plate", "6215-31-6460", bm)
    for d in (-15.5, 15.5):
        bm = bmesh.new(); HF._bolt(bm, P(-678.5, d) / 1e3, -X, .012, .080); put("idler5_bolt", "01010-81280", bm)


def _oil(bm, c, x):
    """Отверстие смазки во втулке."""
    return _drill_bm(bm, [((x, c[0], c[1] + 40.0), (0, 0, -1), 3.0, 25.0)], 16)


def _gasket(coll, M, put, tag, pn, poly, holes, x0, x1, rb, clip=None):
    """Плоская прокладка: контур + проушины вокруг отверстий − отверстия."""
    from shapely.geometry import Point, Polygon
    g = Polygon(poly).buffer(0); used = [h for h in holes if g.distance(Point(h[:2])) < rb]
    for z, y, r in used: g = g.union(Point(z, y).buffer(max(rb, r + 4.5), 10))
    g = g.buffer(3.0, 6).buffer(-6.0, 6).buffer(3.0, 6)
    if clip: g = g.intersection(Polygon(clip))
    for z, y, r in used: g = g.difference(Point(z, y).buffer(r, 6))
    g = max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g
    bm = bmesh.new(); f = lambda L: [(p[0] / 1e3, p[1] / 1e3) for p in list(L.simplify(0.05).coords)[:-1]]
    HF._prism_zy(bm, HF._ccw(f(g.exterior)), x0, x1, [HF._ccw(f(h))[::-1] for h in g.interiors]); put(tag, pn, bm, "rubber", RHO_GK, False)
    return len(used)


def build_castings(coll, M, put):
    """Картер A2041 и крышка A2040: отливки, прокладки, крепёж, штифты, заглушки."""
    Z = lambda x, z, y: Vector((x, y, z)) / 1e3; ax = axes_mm(); H = lambda L, r: [(z, y, r) for z, y in L]
    HW._fig(FIG_C)
    put("gearcase", "6219-21-3110", GC.cached("case", ax), "steel_light", RHO_AL)
    n = _gasket(coll, M, put, "gearcase_gasket", "6215-21-3821", GC.GK24, H(GC.CASE_BOLTS + GC.THRU130 + GC.THRU145 + GC.PADB, 6.8) + H(GC.DOWEL, 7.0), X_GK, XB, 11.0)
    print("прокладка 24: отверстий", n)
    for z, y in GC.CASE_BOLTS:
        bm = bmesh.new(); HF._bolt(bm, Z(GC.W_PL - 1.5, z, y), -X, .012, .030); put("gearcase_bolt", "01010-81230", bm)
    cup = lambda p, a: _cup(p, a)
    for k, t in (("fh", GC.FH_PLUG), ("fl", GC.FL_PLUG)):                     # заглушки 23: известны места двух из десяти
        z, y = GC.ring_pt(ax[k], t); put("gearcase_plug_exp", "07046-11816", cup(Z(GC.W_PL - 7.4, z, y), -X), "steel")
    for s, y in GC.PLUG26:
        p = Vector((GC.X_26, y, (GC.Z_SIDE if s > 0 else GC.Z_SIDE_R) - s * 1.0)) / 1e3; a = Vector((0, 0, s))
        bm = plug14(p, a); put("gearcase_plug", "6215-81-9510", bm)
        bm = bmesh.new(); HF._oring(bm, p - a * .0011, a, .0141, .0010); put("gearcase_plug_oring", "6215-81-9710", bm, "rubber", RHO_GK)
    HW._fig(FIG_F)
    put("frontcover", "6219-21-3210", GC.cached("cover"), "steel_light", RHO_AL)
    n = _gasket(coll, M, put, "frontcover_gasket", "6215-21-3811", GC.BAND, H([h for h in GC.HOLES if h not in GC.DOWEL], 6.8) + H(GC.DOWEL, 7.2), GC.W_JC / 1e3, X_JT, 12.5, GC.FACE)
    print("прокладка 3: отверстий", n, "из", len(GC.HOLES))
    # в отверстии THRU145 (389; 266) стоит болт 25 кронштейна фильтра ОЖ (рис. 120), болта 01011-81245 здесь нет
    for L, pn, len_, w in ((GC.B130 + GC.PADB, "01011-81230", .130, GC.W_CF - 2.0), (GC.B90, "01010-81290", .090, GC.W_BAR - 4.0), (GC.B75, "01010-81275", .075, GC.W_CF - 2.0)):
        for z, y in L:
            bm = bmesh.new(); HF._bolt(bm, Z(w, z, y), -X, .012, len_); put("frontcover_bolt", pn, bm)
    for z, y in GC.DOWEL:
        bm = bmesh.new(); solid_rev(bm, Z(GC.W_JC - 16.5, z, y), X, [(.0060, 0), (.0070, .0015), (.0070, .0325), (.0060, .034)], 24); put("frontcover_dowel", "04020-01434", bm)
    for z, y in [q for q in GC.PLUG2 if min(math.hypot(q[0] - s[0], q[1] - s[1]) for s in GC.TENS_S) > 12.0]: put("frontcover_plug_exp", "07046-11816", _cup(Z(GC.W_CF + 1.5, z, y), -X))


def plug14(p, a, L=0.0118):
    """Пробка 6215-81-9510: M14 × 1,5, буртик Ø18,5 × 4,4 с шестигранным гнездом (фото детали); p — плоскость под буртиком, a — наружу."""
    bm = bmesh.new(); solid_rev(bm, p, a, [(.0060, -L), (.0070, .001 - L), (.0070, 0.0), (.0086, 0.0), (.00925, .0006), (.00925, .0036), (.0085, .0044)], 40)
    c = bmesh.new(); solid_rev(c, p - a * .0045, a, [(.0046, 0.0), (.0046, .012)], 6); GC.bool_mf(GC._norm(bm), GC._norm(c)); return bm


def _cup(p, a):
    """Заглушка 07046-11816: выпуклый диск Ø18 × 1,6; p — дно гнезда, a — наружу."""
    bm = bmesh.new(); solid_rev(bm, p, a, [(.0015, .0012), (.0060, .0006), (.00895, 0), (.00895, .0016), (.0060, .0022), (.0015, .0028)], 24); return bm


def build_small(coll, M, put):
    """Сальник, крышки 9, 12, 13, указатель, кронштейны, переходник (рис. 28)."""
    import hd785_sdf as SD
    HW._fig(FIG_C); hull = lambda L, n=28: [(p[0] / 1e3, p[1] / 1e3) for p in SD.hull_circles(L, n)]; Z = lambda x, z, y: Vector((x, y, z)) / 1e3
    circ = lambda z, y, r, n=20, f=0.1: [(z / 1e3 + r / 1e3 * math.cos(f - 2 * math.pi * k / n), y / 1e3 + r / 1e3 * math.sin(f - 2 * math.pi * k / n)) for k in range(n)]
    washer = lambda tag, pn, p, a, d=.012: (lambda b: (HF._tube(b, p, a, d / 2 + .0005, .012 if d == .012 else .010, .0025, 28), put(tag, pn, b)))(bmesh.new())
    w = GC.W_CF - 50.0                                                       # передний торец цапфы
    bm = bmesh.new(); HF._rev(bm, Z(w + 2.0, 0, 0), X, [(r / 1e3, t / 1e3) for r, t in ((69.95, 1), (69.95, 32), (69, 33), (63, 33), (63, 26), (57.5, 24), (55.05, 20), (57, 14), (61.5, 3), (62, 0), (69, 0))], 72)
    put("front_seal", "6245-21-3121", bm, "rubber", 2300.0)
    bm = bmesh.new(); HF._rev(bm, Z(w, 0, 0), -X, [(r / 1e3, t / 1e3) for r, t in ((67, 0), (95.4, 0), (97, .6), (102.4, 8.2), (104, 9), (118, 9), (118, 13.5), (103, 13.5), (101, 12.8), (95.5, 5.2), (94, 4.5), (67, 4.5))], 96)
    T = [(82.0 * math.sin(math.radians(60 * k)), 82.0 * math.cos(math.radians(60 * k))) for k in range(6)]                     # (y, z) — как в отливке крышки
    _drill_bm(bm, [((w - 4.5, y, z), X, 6.7, 10.0) for y, z in T]); put("trunnion_cover", "6219-21-3510", bm)
    for y, z in T:
        washer("trunnion_washer", "01643-31232", Z(w - 4.5, z, y), -X)
        bm = bmesh.new(); HF._bolt(bm, Z(w - 7.0, z, y), -X, .012, .025); put("trunnion_bolt", "01010-81225", bm)
    # крышка 12 со своими болтами: 4 длинных сквозь крышку в картер, один глухой
    B12 = GC.B85 + [GC.B15]; w = GC.W_CF - 6.0
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(hull([(z, y, 13.5) for z, y in B12])), (w - 8.0) / 1e3, w / 1e3, [circ(z, y, 6.8) for z, y in B12]); put("gearcase_cover12", "6215-21-1850", bm, "steel", RHO, False)
    for z, y in B12:
        L, pn = (.025, "01010-81225") if (z, y) == GC.B15 else (.085, "01010-81285"); bm = bmesh.new(); HF._bolt(bm, Z(w - 8.0, z, y), -X, .012, L); put("gearcase_cover12_bolt", pn, bm)
    # указатель 6: треугольный лист 3 мм, остриё — к оси коленвала
    (za, ya), (zb, yb) = GC.PTR_B; w = GC.W_CF - 4.0
    poly = HF._ccw([((za + a) / 1e3, (ya + b) / 1e3) for a, b in ((-12, 3), (-4, 11), (10, 14), (32, -35), (28, -40), (-44, -73), (-45, -72))])
    bm = bmesh.new(); HF._prism_zy(bm, poly, (w - 3.0) / 1e3, w / 1e3, [circ(z, y, 3.3, 14) for z, y in GC.PTR_B]); put("timing_pointer", "6215-21-3350", bm, "steel", RHO, False)
    for z, y in GC.PTR_B:
        bm = bmesh.new(); HF._bolt(bm, Z(w - 4.2, z, y), -X, .006, .0095); solid = bmesh.new(); HF._tube(solid, Z(w - 3.0, z, y), -X, .0025, .0068, .0012, 20)
        put("timing_pointer_bolt", "01435-00610", _join(bm, solid))
    # крышка 13 — с тыльной стороны картера: поясок с кольцом 07000-72100 в окне Ø105, два болта
    cy, cz = C13[0] * 1e3, C13[1] * 1e3; E = ((272.0, -88.0), (444.0, -109.0)); w = GC.W_GK
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(hull([(cz, cy, 60.0)] + [(z, y, 13.0) for z, y in E], 40)), w / 1e3, (w + 9.0) / 1e3, [circ(z, y, 6.8) for z, y in E])
    b2 = bmesh.new(); solid_rev(b2, Z(w + 4.0, cz, cy), -X, [(r / 1e3, t / 1e3) for r, t in ((52.3, 0), (52.3, 8.6), (50.0, 8.6), (50.0, 12.8), (52.3, 12.8), (52.3, 18.0), (51.3, 19.0))], 72)
    put("gearcase_cover13", "6219-21-1810", GC.bool_mf(GC._norm(bm), GC._norm(b2), "UNION"), "steel", RHO, False)
    bm = bmesh.new(); HF._oring(bm, Z(w - 6.7, cz, cy), X, .0998, .00135); put("gearcase_cover13_oring", "07000-72100", bm, "rubber", RHO_GK)
    (z1, y1), (z2, y2) = E
    washer("gearcase_cover13_washer", "01643-31232", Z(w + 9.0, z1, y1), X); washer("gearcase_cover13_washer", "01643-31232", Z(w + 13.0, z2, y2), X)
    bm = bmesh.new(); HF._bolt(bm, Z(w + 11.5, z1, y1), X, .012, .030); put("gearcase_cover13_bolt", "01010-81230", bm)
    bm = bmesh.new(); HF._bolt(bm, Z(w + 15.5, z2, y2), X, .012, .035); put("gearcase_cover13_bolt", "01010-81235", bm)
    # кронштейн 17 под наружным болтом: уголок 54 × 41 × 32 из листа 4 мм, гиб R 6 (форма — рис. 28)
    x0, zi, zo = w + 9.0, z2 - 16.0, z2 + 38.0; arc = lambda c, r, a0, a1, n=6: [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    prof = [(zi, x0)] + arc((zo - 6, x0 + 6), 6.0, -90, 0) + [(zo, x0 + 41.0), (zo - 4, x0 + 41.0)] + arc((zo - 6, x0 + 6), 2.0, 0, -90) + [(zi, x0 + 4.0)]
    bm = bmesh.new(); HF._prism_uv(bm, Vector((0, (y2 - 16.0) / 1e3, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)), [(a / 1e3, b / 1e3) for a, b in prof], .032)
    _drill_bm(bm, [((x0 + 4.0, y2, z2), -X, 6.8, 8.0), ((x0 + 27.0, y2, zo), (0, 0, -1), 5.5, 8.0)]); put("gearcase_bracket17", "6215-51-5870", bm, "steel", RHO, False)
    # переходник 6219-61-8730 на левой выемке картера и крышки, прокладка 2, кронштейн 3 под нижним передним болтом
    import hd785_engine_plate as EPL
    import hd785_cabin_base as CB
    sc = EPL.SC; xf = GC.W_CF + 10.0; O = Vector((xf / 1e3 - .012 * sc, .357 + .013 * sc, GC.Z_SIDE / 1e3)); t = .001
    f = CB.Fr(O + Vector((0, 0, t)), (1, 0, 0), (0, 1, 0)); EPL.build_adapter(coll, M, f)
    fl = f.sub(EPL.LAB[0], EPL.LAB[1], EPL.AT); EPL.build_label(coll, M, fl); HW._fig(FIG_C)
    x1 = GC.W_BLK - 10.5; q = [(xf, 357.0), (x1, 357.0), (x1, 218.0), (xf, 218.0)]; m = 9.0
    o = [(xf - m, 357 + m), (x1 + m, 357 + m), (x1 + m, 218 - m), (xf - m, 218 - m)]; i = [(xf + 6, 351), (x1 - 6, 351), (x1 - 6, 224), (xf + 6, 224)]
    U, V, N = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); g = lambda L: [(a / 1e3, b / 1e3) for a, b in L]
    import hd785_ext_lib as XL
    r4 = lambda L, r: XL.rpoly(g(L), r, 5)
    ii = []
    for k, (a, b) in enumerate(i):                                           # внутренний угол скошен вокруг отверстия болта
        sx, sy = (1 if k in (0, 3) else -1), (-1 if k in (0, 1) else 1); cs = [(a + sx * 11.0, b), (a, b + sy * 11.0)]; ii += cs if k in (1, 3) else cs[::-1]
    bm = bmesh.new(); HF._prism_uv(bm, Vector((0, 0, GC.Z_SIDE / 1e3)), U, V, N, HF._ccw(r4(o, .009)), t, [HF._ccw(g(ii))[::-1]] + [[(a / 1e3 + .0053 * math.cos(-k * math.pi / 8 + .1), b / 1e3 + .0053 * math.sin(-k * math.pi / 8 + .1)) for k in range(16)] for a, b in q])
    put("adapter_gasket", "6215-81-6190", bm, "rubber", RHO_GK, False)
    zf = GC.Z_SIDE / 1e3 + t + EPL.AT; p = Vector((xf / 1e3, .218, zf))
    bm = bmesh.new(); HF._prism_uv(bm, p, U, V, N, HF._ccw(XL.rpoly([(-.012, -.013), (.012, -.013), (.012, .042), (-.012, .042)], .003, 4)), .003,
                                   [[(r * math.cos(-k * math.pi / 8 + .1), y0 + r * math.sin(-k * math.pi / 8 + .1)) for k in range(16)] for y0, r in ((0.0, .0055), (.028, .0046))])
    b2 = bmesh.new(); HF._tube(b2, p + Vector((0, .028, .003)), N, .0044, .0078, .010, 28); put("adapter_bracket", "426-06-11570", _join(bm, b2), "steel", RHO, False)
    washer("adapter_washer", "01643-31032", p + N * .003, N, .010)
    bm = bmesh.new(); HF._bolt(bm, p + N * .0055, N, .010, .030); put("adapter_bolt", "01010-81030", bm)


def _join(a, b):
    import bpy
    me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); a.from_mesh(me); bpy.data.meshes.remove(me); return a


def build_geartrain(coll, M, parts=("gears", "castings", "small")):
    def put(tag, pn, bm, mat="steel", rho=RHO, smooth=True):
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth); return HW._mark(o, tag, pn, o["mass"])
    for k, fn in (("gears", build_gears), ("castings", build_castings), ("small", build_small)):
        if k in parts: fn(coll, M, put)
    return coll
