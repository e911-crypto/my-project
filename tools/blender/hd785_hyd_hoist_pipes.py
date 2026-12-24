"""Трубы клапана подъёма кузова и возврата в гидробак: рис. 369 (H0100-011019), 370 (H0100-011020, часть), 371 (H0100-011021A, без рукава 4).

Таблица трасс и источников — docs/measure/hyd_hoist_piping.md: три вида стр. 220 мануала (600 точек/дюйм) и изометрии рис. 369–371.
Порты берутся из модулей клапанов и бака, точки трасс — из таблицы. Оси машины, м: x — влево, y — вверх, z — вперёд.
Рис. 370 поз. 10–16 и 26–33 — в hd785_hyd_cooler_pipes. Не построено (нет соседей): рис. 370 поз. 7–12 у клапана рулевого и 34–36, рис. 371 поз. 4.
"""
import math
import os
import sys

import bpy  # noqa: F401
import bmesh
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_ext_lib as X  # noqa: E402
import hd785_hyd_accum as AC  # noqa: E402
import hd785_hyd_demand as DV  # noqa: E402
import hd785_hyd_hoist_valve as HV  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_tanks as TK  # noqa: E402

V = Vector; EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); mm = 1e-3
F9, F0, F1 = "H0100-011019", "H0100-011020", "H0100-011021A"
_dm = lambda u, w: (lambda p: V((float(p[0]), float(p[2]), float(-p[1]))))(DV.W(u, 0.0, w))
P_, A_, B_ = (V(HV.machine(q[0], 0, q[1])) for q in (HV.P_P, HV.P_A, HV.P_B)); T_ = V(HV.machine(HV.P_T[0], HV.P_T[1], HV.WF))
C_ = _dm(DV.PORT_C[0], DV.PORT_C[1]); FP = _dm(DV.PORT_F[0], DV.PORT_F[1])
C15, C20 = (0.0699, 0.0357), (0.0778, 0.0429)            # шаги отверстий фланцев SAE код 61: 1½" и 2"
OCT = (0.098, 0.077, *C15); OC = (0.0270, 0.0133)        # восьмигранный фланец 1½": габарит, шаги; скосы [стр. 220: вид сбоку 98, прямой участок 44, вид спереди 77]
OCF = (0.094, 0.075, *C15); OCFC = (0.0250, 0.0150)    # нижний фланец 84162 на порту F [рис. 371: прямые участки 44 и 49, скосы в сумме 38…40]
OCT2 = (0.103, 0.092, *C20); OC2 = (0.0325, 0.0165)      # то же 2" [стр. 220, вид сверху: 4 ребра; рис. 371]
HAX = 0.0355                                             # ось трубы над плоскостью порта у колодок [рис. 369]
R42, I42 = 0.02135, 0.01635                              # труба Ø42,7 × 5 — стенка ОЦЕНКА (линия подъёма, высокое давление)
R48, I48 = 0.0243, 0.0211                                # Ø48,6 × 3,2 — стенка ОЦЕНКА (слив)
R60, I60 = 0.03025, 0.0264                               # Ø60,5 — как патрубок фильтра возврата (hd785_tanks.RF)
R27, I27 = 0.0136, 0.0101                                # Ø27,2 × 3,5 — стенка ОЦЕНКА

# ---------------------------------------------------------------- трассы [таблица «Трассы»]
_q, _qa = TK.return_pipe_end(); NOZ, NAX = V((_q.x, _q.z, -_q.y)), V((_qa.x, _qa.z, -_qa.y)).normalized()
Z8 = 0.4860                                              # плоскость средней части 8A631
Z8R, Z8F = 0.4370, 0.5350                                # задняя и передняя грани колодки 8A631
T83211 = [P_ + EY * HAX, V((1.2165, P_.y + HAX, P_.z)), V((1.2165, P_.y + HAX, 0.3125)), V((C_.x, 2.0570, C_.z)), C_]; R83211 = [0.060, 0.075, 0.085]
T83241 = [B_ + EY * HAX, V((B_.x, B_.y + HAX, 0.2850)), V((0.9590, 2.2650, 0.4130)), V((1.1020, 2.2650, 1.1680)), V((1.1020, 1.2875, 1.1680)), V((0.8460, 1.2625, 1.1170)), V((0.8460, 1.2625, 0.9445))]
R83241 = [0.060, 0.075, 0.075, 0.085, 0.060]
ZCL = TK.HT["z0"] * mm - TK.CLB[2] * mm - 0.0178 - AC.TH_CL                       # ось 8A340 у хомута: торец прилива бака, половина хомута
T8340 = [A_, V((A_.x, 2.3500, A_.z)), V((1.1329, 2.3500, -0.0540)), V((1.1950, 2.0105, ZCL)), V((1.1950, 1.8290, ZCL))]; R8340 = [0.055, 0.050, 0.045]
_lo = NOZ + NAX * ((Z8 - NOZ.z) / NAX.z)                 # нижний узел 8A631 — на оси патрубка фильтра возврата
N_UP, N_LO = V((1.2350, 2.1900, Z8)), _lo
_s = N_LO - N_UP; ES = _s.normalized(); NS = V((-ES.y, ES.x, 0)); NS = NS if NS.x > 0 else -NS
BC = N_UP + ES * ((T_.y - N_UP.y) / ES.y)                # центр колодки 8A631 — на высоте порта T
_f = V((FP.x, N_UP.y, FP.z)); DJ = (N_UP - _f).normalized(); JO = _f + DJ * 0.1770             # стык 84162 / 8A631
T84162 = [FP, _f, JO]; T8631 = [JO, N_UP, N_LO]
T8610 = [T_, V((BC.x, T_.y, T_.z)), V((BC.x, T_.y, Z8R))]
CLP = dict(y=TK.CLB[1] * mm, dx=TK.CLB[0] * mm - 1.1950, R=0.0178, end=0.0485)    # хомут 22 на 8A340: высота, вынос болта, радиус втулки
PAD = V((TK.PAD[0] * mm, (TK.HT["y1"] + TK.PAD[2]) * mm, TK.PAD[1] * mm)); PZ = TK.PAD[3] * mm                              # площадка крыши под 83720, полушаг болтов
LUG = dict(z=(0.4610, Z8F), n=(-0.0520, -0.0270), h=0.0100, zb=(0.4790, 0.5100), nb=-0.0395)    # прилив 8A631 под 83720
E8 = (-0.0470, 0.0530)                                   # колодка 8A631 вдоль скоса


def clearance_axes():
    """Оси труб для проверок: [(имя, точки, радиус)]."""
    return [("83211", H.polyline(T83211, R83211), R42), ("83241", H.polyline(T83241, R83241), R42), ("8A340", H.polyline(T8340, R8340), R27),
            ("84162", H.polyline(T84162, 0.060), R48), ("8A631", H.polyline(T8631, 0.060), R48), ("8A610", H.polyline(T8610, 0.060), R48)]


# ---------------------------------------------------------------- тела
def block(q, P, A, B, C, field, lo, hi, holes, step=1.5, mat="hyd_tube"):
    """Литая колодка: поле field(a, b, c), мм, в осях A, B, C от точки P; holes — [(точка мм, ось (a, b, c), r мм, глубина мм)]. Возвращает род."""
    Xp, Fc = SD.cast_np(lambda Q: field(Q[:, 0], Q[:, 1], Q[:, 2]), np.array(lo) * mm - 0.0371e-3, np.array(hi) * mm, step * mm)
    Xp, Fc, g = SD.cut_manifold(Xp, Fc, [(tuple(np.array(p, float) * mm), tuple(np.array(a, float) / np.linalg.norm(a)), r * mm, d * mm) for p, a, r, d in holes])[:3]
    bm = q.add(mat); W = np.array(P[:]) + np.asarray(Xp) @ np.array([A[:], B[:], C[:]]); vs = [bm.verts.new(H._bl(V(p))) for p in W]
    for f in Fc:
        bm.faces.new([vs[i] for i in f])
    return g


def _box(a, b, c, la, lb, lc, r):
    """Брус la × lb × lc (пары границ, мм) со скруглением r."""
    P = np.stack([a, b, c], 1); L = np.array([la, lb, lc], float); return SD.box(P, L.mean(1), (L[:, 1] - L[:, 0]) / 2, r)


def _vbox(a, b, c, la, lb, lc, R, r):
    """Брус с вертикальными (вдоль c) рёбрами радиуса R и кромками торцов r, мм."""
    x, y = np.abs(a - (la[0] + la[1]) / 2) - ((la[1] - la[0]) / 2 - R), np.abs(b - (lb[0] + lb[1]) / 2) - ((lb[1] - lb[0]) / 2 - R)
    return SD.extrude(np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - R, c, lc[0], lc[1], r)


def port_holes(sa, sb, h, r=6.75):
    return [((i * sa / mm / 2, k * sb / mm / 2, h + 20.0), (0, 0, -1), r, h + 40.0) for i in (-1, 1) for k in (-1, 1)]


def ring_cut(bm, P, n, R, wr, dp):
    """Канавка под кольцо сечением 2·wr на привалочной плоскости (P, n — внутрь детали): средний радиус R."""
    e, f = H.perp(V(n)); P = V(P) + e * 7.3e-6 + f * 4.1e-6                 # сдвиг 8 мкм: вершины резца не на рёбрах сетки фланца (иначе EXACT рвёт сетку)
    H.cut(bm, [H.lathe(bmesh.new(), P, n, [(R - 1.30 * wr, -0.001), (R + 1.30 * wr, -0.001), (R + 1.30 * wr, dp), (R - 1.30 * wr, dp)], 64, True)])


def seal(coll, M, fig, pn, P, n):
    """Кольцо 07000-B..: внутренний Ø и сечение — по номеру (07000-B3045 → 44,7 × 3,5; B2060 → 59,6 × 5,7); лежит в канавке, 0,05 мм от плоскости соседа."""
    d = float(pn[-2:]) - 0.3; w = {"3": 3.5, "2": 5.7}[pn[-4]]; r = w * 0.42                      # поджато на 16 %
    return H.oring(coll, M, fig, pn, V(P) + V(n) * (r * mm + 0.00005), n, (d + w) / 2 * mm, r * mm), (d + w) / 2 * mm, r * mm


def ring_dims(pn):
    d = float(pn[-2:]) - 0.3; w = {"3": 3.5, "2": 5.7}[pn[-4]]; return (d + w) / 2 * mm, w * 0.42 * mm


def weld(q, p, a, r, leg=0.005):
    """Кольцевой угловой шов трубы r на плоскости (p, нормаль a вдоль трубы)."""
    e, f = H.perp(a); SD.bead(q.add("hyd_tube"), [H._bl(V(p) + (e * math.cos(t) + f * math.sin(t)) * r) for t in np.linspace(0, 2 * math.pi, 49)], leg * 0.72, 0.0055, 0.08, 10)


def flange(q, P, n, l, la, lb, sa, sb, t, bore, rd=0.012, tap=False, ring=None, cham=(0.009, 0.009), bev=0.0010):
    """Плоский фланец: плоскость стыка P, n — в сторону своей трубы, l — длинная ось; la × lb, шаги sa × sb, толщина t; cham — скосы углов вдоль длинной и короткой стороны."""
    n, l = V(n).normalized(), V(l); l = (l - n * l.dot(n)).normalized(); s = n.cross(l).normalized(); a, b = la / 2, lb / 2; c, d = cham
    bm = q.add("hyd_tube"); X.plate(bm, P, l, s, n, X.rpoly([(-a, -b + d), (-a + c, -b), (a - c, -b), (a, -b + d), (a, b - d), (a - c, b), (-a + c, b), (-a, b - d)], 0.003, 3), t,
                                    [X.circ(0, 0, bore, 48)] + [X.circ(i * sa / 2, k * sb / 2, 0.0051 if tap else 0.00675, 24) for i in (-1, 1) for k in (-1, 1)], r=bev)
    if ring:
        R, wr = ring_dims(ring); ring_cut(bm, P, n, R, wr, 2 * wr + 0.0001)
    return [P + n * t + l * (i * sa / 2) + s * (k * sb / 2) for i in (-1, 1) for k in (-1, 1)]


def rod(bm, p, a, r, L, seg=24):
    H.lathe(bm, p, a, [(0, 0), (r - 0.0004, 0), (r, 0.0004), (r, L - 0.0004), (r - 0.0004, L), (0, L)], seg, False)


def tube(q, pts, ro, ri, seg=36):
    H.pipe(q.add("hyd_tube"), pts, ro, ri, seg)


def _trim(pts, a=0.0, b=0.0):
    """Укоротить ломаную с начала на a и с конца на b (м) — по прямым концам."""
    p = [V(x) for x in pts]; p[0] = p[0] + (p[1] - p[0]).normalized() * a; p[-1] = p[-1] + (p[-2] - p[-1]).normalized() * b; return p


def boss(q, c, a, r0, L, pn7=None, ro=0.017, deep=0.0):
    """Бобышка на трубе: c — точка оси трубы, a — направление, r0 — радиус трубы, L — высота торца от оси; гнездо pn7. Возвращает торец."""
    a = V(a).normalized(); bm = q.add("hyd_tube"); s = r0 * 0.86; H.lathe(bm, V(c) + a * s, a, [(0, 0), (ro, 0), (ro, L - s - 0.001), (ro - 0.001, L - s), (0, L - s)], 40, False); P = V(c) + a * L
    H.cut(bm, [H.port_cut(P, a, pn7, L - s + 0.002)] if pn7 else [H.cyl(P + a * 0.001, -a, 0.0081, L - s + 0.003, 32)]); weld(q, V(c) + a * (r0 + 0.0005), a, ro, 0.004); return P


# ---------------------------------------------------------------- колодки с боковым выходом
def side_block(q, P, long, up, out, ring, ro, ri, h=55.0, sz=(94.0, 62.0), ex=45.0, extra=None, holes=()):
    """Колодка на порту 1½" код 61: P — порт, long — длинный шаг, up — нормаль порта, out — выход трубы; ex — торец бобышки выхода от оси порта, мм."""
    A, C = V(long).normalized(), V(up).normalized(); B = C.cross(A).normalized(); o = np.array([V(out).dot(A), V(out).dot(B), 0.0]); hx = HAX / mm; rb = ro / mm + 7.5
    def field(a, b, c):
        f = _vbox(a, b, c, (-sz[0] / 2, sz[0] / 2), (-sz[1] / 2, sz[1] / 2), (-6.0, h), 14.0, 2.0); Q = np.stack([a, b, c], 1)
        t = Q @ o; k = np.linalg.norm(np.stack([a, b, c - hx], 1) - t[:, None] * o, axis=1) - rb; k = np.maximum(k, np.maximum(-rb * 0.6 - t, t - ex)); f = SD.smin(f, k, 5.0)
        if extra:
            f = extra(f, a, b, c)
        return SD.smax(f, -c, 0.0)
    m = max(sz) / 2 + 4.0; ea = [min(-m, o[0] * ex - 4), max(m, o[0] * ex + 4)]; eb = [min(-m, o[1] * ex - 4), max(m, o[1] * ex + 4)]
    g = block(q, P, A, B, C, field, (ea[0], eb[0], -3.0), (ea[1], eb[1], hx + rb + 26.0), port_holes(*C15, h) + [((0, 0, -10.0), (0, 0, 1), ri / mm + 1.6, 10.0 + hx), ((0, 0, hx), tuple(o), ri / mm + 0.02, ex + 20.0)] + list(holes))
    R, wr = ring_dims(ring); ring_cut(q.p[-1][0], P, C, R, wr, 2 * wr + 0.0001)
    s = C.cross(A); return [P + C * (h * mm) + A * (i * C15[0] / 2) + s * (k * C15[1] / 2) for i in (-1, 1) for k in (-1, 1)], P + C * HAX + V(out) * (ex * mm), g


# ---------------------------------------------------------------- сборка
def bolts(coll, M, fig, bpn, wpn, L, seats, n, wt=0.0032):
    out = []
    for p in seats:
        out += X.bolt(coll, M, fig, bpn, wpn, 0.012, L, p, V(n), wt)
    return out


def b369(coll, M):
    out = []; q = H.Part(coll, M, "pipe", "561-61-83211", F9); s, pe, _ = side_block(q, P_, EZ, EY, EX, "07000-B3045", R42, I42)
    pts = H.polyline([pe - EX * 0.0004] + T83211[1:-1] + [C_ + EY * 0.0215], R83211, 10); tube(q, pts, R42, I42); weld(q, pe, EX, R42)
    c = flange(q, C_, EY, EZ, 0.108, 0.077, C20[0], C20[1], 0.022, I42 + 0.0004, ring="07000-B2060", cham=(0.0105, 0.0105)); weld(q, C_ + EY * 0.022, EY, R42); out.append(q.done())
    out += [seal(coll, M, F9, "07000-B3045", P_, EY)[0], seal(coll, M, F9, "07000-B2060", C_, EY)[0]]
    return out + bolts(coll, M, F9, "01010-81275", "01643-31232", 0.075, s, EY) + bolts(coll, M, F9, "01010-81240", "01643-31232", 0.040, c, EY)


def drain_boss():
    """Бобышка нижнего фланца трубы 83241 под штуцер 32: (точка оси трубы, направление наружу)."""
    d6 = (T83241[-1] - T83241[-2]).normalized(); return T83241[-1] - d6 * 0.0510, (EX - d6 * EX.dot(d6)).normalized()


def drain_union():
    """Торец уплотнения штуцера 32 (02781-0021D) и его ось — сюда приходит колено рукава 33 (hd785_hyd_cooler_pipes)."""
    cb, ox = drain_boss(); od, _, S, _, _, Lt = H.ORFS[2]; h = 0.42 * max(H.HEXB[14], S - 3.0); return cb + ox * (0.0350 + (h + Lt + 1.0) * mm), ox


def b370(coll, M):
    out = []; q = H.Part(coll, M, "pipe", "561-61-83241", F0); s, pe, _ = side_block(q, B_, EX, EY, EZ, "07000-B3045", R42, I42, ex=47.0)
    d6 = (T83241[-1] - T83241[-2]).normalized(); T = [pe - EZ * 0.0004] + T83241[1:]; tube(q, H.polyline(_trim(T, 0, 0.0195), R83241, 10), R42, I42); weld(q, pe, EZ, R42)
    flange(q, T83241[-1], -d6, EX, *OCT, 0.020, I42 + 0.0004, tap=True, cham=OC); weld(q, T83241[-1] - d6 * 0.020, -d6, R42)      # плоскость под полуфланцы рукава 34 (резьба М12)
    cb, ox = drain_boss()
    pu = boss(q, cb, ox, R42, 0.0350, "07002-61423", 0.0145); pp = boss(q, cb, -ox, R42, 0.033, "07002-61023", 0.0110); out.append(q.done())
    o, pe_, _ = H.union(coll, M, F0, "02781-0021D", pu, ox, 2, "07002-61423"); assert (pe_ - drain_union()[0]).length < 1e-6; out += [o, H.boss_ring(coll, M, F0, "07002-61423", pu, ox), seal(coll, M, F0, "07000-B3045", B_, EY)[0]]
    out += [H.plug_hex(coll, M, F0, "07040-11007", pp, -ox, "07002-61023", 14.0), H.boss_ring(coll, M, F0, "07002-61023", pp, -ox)] + bolts(coll, M, F0, "01010-81275", "01643-31232", 0.075, s, EY)
    # 8A340: фланец на A, торцевое уплотнение 06 внизу
    q = H.Part(coll, M, "pipe", "561-61-8A340", F0); c = flange(q, A_, EY, EX, 0.094, 0.064, C15[0], C15[1], 0.022, I27 + 0.0004, ring="07000-B3048"); weld(q, A_ + EY * 0.022, EY, R27, 0.0045)
    P = T8340[-1]; dn = -EY; tube(q, H.polyline(_trim(T8340, 0.0215, 0.0390), R8340, 10), R27, I27)
    H.orfs_face(q.add("hyd_zinc"), P, dn, 6, 0.0); H.hexa(q.add("hyd_zinc"), P + EY * 0.0169, EY, 0.036, 0.0215, bore=I27); H.lathe(q.add("hyd_zinc"), P + EY * 0.0380, EY, H.ring(0.0172, 0.0, 0.0140, I27 + 0.0002, 0.001)); out.append(q.done())
    out += [H.orfs_ring(coll, M, F0, "02896-61018", P, dn, 6), seal(coll, M, F0, "07000-B3048", A_, EY)[0]] + bolts(coll, M, F0, "01010-81240", "01643-31232", 0.040, c, EY)
    cc = V((P.x, CLP["y"], P.z)); k = CLP["dx"]
    for g in (1, -1):
        out.append(AC.block_clamp(coll, M, F0, "07094-10518", cc, EY, EZ * g, EX, (0.0,), CLP["R"], CLP["end"], k))
    out.append(H.cushion(coll, M, F0, "07095-10526", cc, EY, 2 * R27 + 0.0001, AC.W_CL, CLP["R"] - R27 - 0.00015)); rt = CLP["R"] + AC.TH_CL
    return out + X.bolt(coll, M, F0, "01010-81270", "01643-31232", 0.012, 0.070, cc + EX * k - EZ * rt, -EZ, 0.0032)


def coupling(coll, M, m=None, NAX=NAX, u=None, F1=F1):
    """Муфта 07332-12000 на трубах Ø60,5 [стр. 220, три вида]: длина 104, хомуты через 72, пояс Ø87 × 16 со скатами до 32, болт под 45° сверху-изнутри
    в 51 мм от оси, шарнир напротив (R 58), гребень корпуса Ø74 посередине. Внутреннее сечение (раструб, клиновая прокладка) — ОЦЕНКА."""
    m = m or NOZ + NAX * 0.0053; out = []; u = u or V((-1, 1, 0)); u = (u - NAX * u.dot(NAX)).normalized(); t = u.cross(NAX).normalized(); t = t if t.x + 1e-3 * t.y > 0 else -t; k = lambda L: [(r * mm, z * mm) for r, z in L]
    q = H.Part(coll, M, "coupling", "07332-12000", F1); h = [(37.0, 0.8), (36.6, 3.0), (34.0, 16.0), (34.0, 24.0), (39.5, 30.0), (39.5, 31.5), (31.0, 31.5)]
    H.lathe(q.add("hyd_zinc"), m, NAX, k(h + [(r, -z) for r, z in reversed(h)]), 72, True); out.append(q.done())
    for s in (-1, 1):
        c = m + NAX * (s * 0.036); a = NAX * s
        q = H.Part(coll, M, "gasket", "07332-52000", F1); H.lathe(q.add("hyd_rubber", H.RUBBER), c, a, k([(30.32, -4.4), (30.32, 13.6), (36.8, 13.6), (40.8, 6.3), (40.8, -4.4)]), 72, True); out.append(q.done())
        q = H.Part(coll, M, "clamp", "07332-62000", F1); bm = q.add("hyd_zinc")
        H.lathe(bm, c, a, k([(34.3, -16.0), (36.2, -16.0), (43.5, -8.0), (43.5, 8.0), (38.5, 16.0), (31.2, 16.0), (31.2, 13.8), (37.0, 13.8), (41.0, 6.5), (41.0, -5.7), (34.3, -13.0)]), 72, True)
        g = bmesh.new(); X.plate(g, c + u * 0.0290 - a * 0.020, t, u, a, [(-0.0020, 0), (0.0020, 0), (0.0020, 0.030), (-0.0020, 0.030)], 0.040, [], r=0.0); H.cut(bm, [g])      # разрез ленты у болта
        for e in (1, -1):                                                                                          # ушки 17 мм с отверстием под болт М10
            X.plate(q.add("hyd_zinc"), c + t * (e * 0.0022), u, a, t * e, X.rpoly([(0.0424, -0.0090), (0.0610, -0.0090), (0.0610, 0.0090), (0.0424, 0.0090)], [0.0005, 0.0085, 0.0085, 0.0005], 6), 0.0165, [X.circ(0.0513, 0.0, 0.0053, 24)], r=0.0008)
        X.plate(q.add("hyd_zinc"), c - a * 0.0095, t, u, a, X.rpoly([(-0.0215, -0.0580), (0.0215, -0.0580), (0.0215, -0.0424), (-0.0215, -0.0424)], [0.0080, 0.0080, 0.0005, 0.0005], 6), 0.019, [X.circ(0.0, -0.0500, 0.0042, 20)], r=0.0010)
        rod(q.add("hyd_zinc"), c - u * 0.0500 - a * 0.0115, a, 0.0041, 0.023); b = c + u * 0.0513
        H.lathe(q.add("hyd_zinc"), b + t * 0.0188, t, k([(0, 0), (8.0, 0), (8.0, 9.4), (7.4, 10.0), (4.6, 10.0), (4.4, 5.0), (0, 5.0)]), 28, False); rod(q.add("hyd_zinc"), b + t * 0.0189, -t, 0.0050, 0.0560); H.hexa(q.add("hyd_zinc"), b - t * 0.0188, -t, 0.017, 0.0084, bore=0.0049); out.append(q.done())
    return out


def bracket_83720(coll, M):
    """Кронштейн 10: лист 6 мм на площадке крыши, загиб вдоль нормали скоса к приливу колодки 8A631."""
    t = 0.006; r = 0.009; y = PAD.y; fp = BC + ES * (E8[0] - LUG["h"]); f0 = fp - ES * t                                   # fp + NS·k — опорная плоскость прилива, f0 + NS·k — наружная грань листа
    k0 = (y + t - f0.y) / NS.y; xb = f0.x + NS.x * k0                                                     # точка гиба на верхней грани горизонтальной части
    x0 = PAD.x - 0.0215; top = -0.0265; line = [(x0, y + t), (xb, y + t), (f0.x + NS.x * top, f0.y + NS.y * top)]
    P = X.path2(line, r, 8); S = P[-1][0]; za, zb = PAD.z - 0.0295, PAD.z + 0.0295; zc, zd = LUG["zb"][0] - 0.0150, LUG["zb"][1] + 0.0150; bend = xb - x0
    hs = [X.circ(PAD.x - x0, z, 0.00675, 24) for z in (PAD.z - PZ, PAD.z + PZ)] + [X.circ(S - (top - LUG["nb"]), z, 0.00675, 24) for z in LUG["zb"]]
    # толщина — вправо от хода линии: верх листа — линия, лист ниже (к площадке) и со стороны прилива
    bm = bmesh.new(); X.bent(bm, X.rpoly([(0, za), (bend - 0.004, za), (bend + 0.018, zc), (S, zc), (S, zd), (bend + 0.018, zd), (bend - 0.004, zb), (0, zb)], [0.008, 0.02, 0.02, 0.008, 0.008, 0.02, 0.02, 0.008], 4), hs, t, [(s, -a, b, math.pi - g) for s, a, b, g in P], lambda a, b, v: V((-a, b, v)), r=0.0008)
    o = X.obj(coll, M, "bracket", "561-61-83720", F1, bm, "hyd_tube"); fl = [V((PAD.x, y + t, z)) for z in (PAD.z - PZ, PAD.z + PZ)]; lg = [f0 + NS * LUG["nb"] + EZ * (z - f0.z) for z in LUG["zb"]]
    return [o] + bolts(coll, M, F1, "01010-81230", "01643-31232", 0.030, fl, EY) + bolts(coll, M, F1, "01010-81230", "01643-31232", 0.030, lg, -ES)


def b371(coll, M):
    out = []; EL, OR, FR = "02782-10628", "07002-62434", "02896-61018"
    def el(P, a, d):
        o, Pe, ax = H.elbow(coll, M, F1, EL, P, a, d, 6, OR, H=0.036); return [o, H.boss_ring(coll, M, F1, OR, P, a), H.orfs_ring(coll, M, F1, FR, Pe, ax, 6)]
    # 84162
    q = H.Part(coll, M, "pipe", "561-61-84162", F1); c = flange(q, FP, EY, EZ, *OCF, 0.0225, I48 + 0.0004, ring="07000-B3048", cham=OCFC); weld(q, FP + EY * 0.0225, EY, R48)
    tube(q, H.polyline(_trim(T84162, 0.0220, 0.0220), 0.060, 10), R48, I48); j = flange(q, JO, -DJ, EY, *OCT, 0.0225, I48 + 0.0004, ring="07000-B3048", cham=OC); weld(q, JO - DJ * 0.0225, -DJ, R48)
    od = (EX - DJ * EX.dot(DJ)).normalized(); pe = boss(q, JO - DJ * 0.0685, od, R48, 0.0520, OR, 0.0180); out.append(q.done()); out += el(pe, od, EZ)
    out += [seal(coll, M, F1, "07000-B3048", FP, EY)[0], seal(coll, M, F1, "07000-B3048", JO, -DJ)[0]] + bolts(coll, M, F1, "07372-21245", "01643-51232", 0.045, c, EY, 0.0025) + bolts(coll, M, F1, "07372-21245", "01643-51232", 0.045, j, -DJ, 0.0025)
    # 8A631: фланец с резьбой, труба Ø48,6, колодка, труба Ø60,5 до муфты
    q = H.Part(coll, M, "pipe", "561-61-8A631", F1); flange(q, JO, DJ, EY, *OCT, 0.0225, I48 + 0.0004, tap=True, cham=OC); weld(q, JO + DJ * 0.0225, DJ, R48)
    top, bot = BC + ES * E8[0], BC + ES * E8[1]; tube(q, H.polyline(_trim([JO, N_UP, top + ES * 0.0004], 0.0220), 0.060, 10), R48, I48); weld(q, top, -ES, R48)
    tube(q, H.polyline([bot - ES * 0.0004, N_LO, NOZ + NAX * 0.0330], 0.060, 10), R60, I60); weld(q, bot, ES, R60)
    zc = (Z8R + Z8F) / 2; bz = (Z8R - Z8) / mm, (Z8F - Z8) / mm; lz = [(z - Z8) / mm for z in LUG["z"]]; ln = [v / mm for v in LUG["n"]]; e0, e1 = E8[0] / mm, E8[1] / mm; OQ = V((BC.x, BC.y, Z8))
    fld = lambda a, b, cc: SD.smin(_box(a, b, cc, (-52.0, 52.0), (e0, e1), bz, 2.5), _box(a, b, cc, ln, (e0 - LUG["h"] / mm, e0 + 20.0), lz, 2.5), 3.0)
    hol = [((0, e0 - 20, 0), (0, 1, 0), I48 / mm + 0.02, 20 - e0 + 5), ((0, e1 + 10, 0), (0, -1, 0), I60 / mm + 0.02, e1 + 10), ((0, 0, bz[0] - 5), (0, 0, 1), I48 / mm + 2.0, 5 - bz[0])]
    hol += [((i * C20[0] / mm / 2, k * C20[1] / mm / 2, bz[0] - 5), (0, 0, 1), 5.1, 33.0) for i in (-1, 1) for k in (-1, 1)] + [((LUG["nb"] / mm, e0 - LUG["h"] / mm - 5, (z - Z8) / mm), (0, 1, 0), 5.1, 33.0) for z in LUG["zb"]]
    hol += [((a, 39.0, bz[1] + 5), (0, 0, -1), 5.1, 25.0) for a in (-37.6, 30.4)]                                   # 2 отверстия на передней грани (рис. 371, стр. 220): что крепится — НЕТ ДАННЫХ
    w7 = (24 / 2 - 0.55 * 1.5 * 0.62); hol += [((57.0, 3.0, 0), (-1, 0, 0), 23.0, 6.0), ((57.0, 3.0, 0), (-1, 0, 0), 13.75, 8.4), ((57.0, 3.0, 0), (-1, 0, 0), w7, 5.0 + 34.0)]
    block(q, OQ, NS, ES, EZ, fld, (-55.0, e0 - 16.0, bz[0] - 3.0), (55.0, e1 + 3.0, bz[1] + 3.0), hol); out.append(None)
    vb = -NAX; cb = N_LO + vb * 0.0750; ub = (EY - vb * EY.dot(vb)).normalized(); boss(q, cb, ub, R60, 0.0580, None, 0.0140); out[-1] = q.done()                             # бобышка нижнего участка — что ввёрнуто, НЕТ ДАННЫХ
    pe = OQ + NS * 0.0510 + ES * 0.0030; out += el(pe, NS, EZ); out += coupling(coll, M) + bracket_83720(coll, M)
    # 8A610
    q = H.Part(coll, M, "pipe", "561-61-8A610", F1)
    s, pe2, _ = side_block8(q); jr = V((BC.x, T_.y, Z8R)); tube(q, H.polyline([pe2 - EX * 0.0004, T8610[1], jr - EZ * 0.0275], 0.060, 10), R48, I48); weld(q, pe2, EX, R48)
    fl = flange(q, jr, -EZ, NS, *OCT2, 0.028, I48 + 0.0004, ring="07000-B2060", cham=OC2); weld(q, jr - EZ * 0.028, -EZ, R48); out.append(q.done())
    out += el(T_ + EX * 0.0300 + EY * 0.0500, EY, EZ) + [seal(coll, M, F1, "07000-B3048", T_, EX)[0], seal(coll, M, F1, "07000-B2060", jr, -EZ)[0]]
    return out + bolts(coll, M, F1, "01010-81280", "01643-51232", 0.080, s, EX, 0.0025) + bolts(coll, M, F1, "07372-21250", "01643-51232", 0.050, fl, -EZ, 0.0025)


def side_block8(q):
    """Колодка 8A610 на порту T: 60 мм вдоль x (болты М12 × 80), 98 вдоль z, +51 / −29 от оси, фаски 9 мм [стр. 220, виды сбоку и сверху]; труба выходит по оси порта; гнездо угольника сверху."""
    f = lambda a, b, c: SD.smax(SD.smax(_box(a, b, c, (-49.0, 49.0), (-29.0, 51.0), (-6.0, 60.0), 2.5), (np.abs(a) + b - 91.0) / 2 ** .5, 2.0), -c, 0.0); w7 = 12 - 0.55 * 1.5 * 0.62        # a — z, b — y, c — x
    hol = port_holes(*C15, 60.0) + [((0, 0, -10.0), (0, 0, 1), I48 / mm + 0.02, 90.0), ((0, 56.0, 30.0), (0, -1, 0), 23.0, 6.0), ((0, 56.0, 30.0), (0, -1, 0), 13.75, 8.4), ((0, 56.0, 30.0), (0, -1, 0), w7, 47.0)]
    block(q, T_, EZ, EY, EX, f, (-52.0, -32.0, -3.0), (52.0, 54.0, 63.0), hol); R, wr = ring_dims("07000-B3048"); ring_cut(q.p[-1][0], T_, EX, R, wr, 2 * wr + 0.0001)
    return [T_ + EX * 0.060 + EZ * (i * C15[0] / 2) + EY * (k * C15[1] / 2) for i in (-1, 1) for k in (-1, 1)], T_ + EX * 0.060, 0


CATALOG_QTY = {F9: 19, F0: 70, F1: 63}     # по графе «кол-во» рис. 369, 370, 371; построено 19, 30, 62 (список недостающих — docs/measure/hyd_hoist_piping.md)


def build(coll, M):
    H.mats(M); return b369(coll, M) + b370(coll, M) + b371(coll, M)
