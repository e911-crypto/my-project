"""Клапанный привод SAA12V140E-3 — A2411-001001 (рис. 64, толкатели), A2411-001002 (рис. 65, коромысла), A2060-002001 (рис. 41, крышки толкателей). Версия 2.

Размеры — docs/measure/head_valvetrain_A1010_A2411.md. Источники: рис. 64, 65, 41, 81; фото деталей 6210-41-2320 (рычаг), 2400 (вал), 2431, 3120, 5440, 6261-41-5400 / 5500
(коромысла), 6934-42-5300 (вал коромысел), 6217-41-5540, 5550, 5560, 5570, 6217-81-8311, 6215-21-6420 / 6431 / 6450.
Оси головки: x вдоль коленвала, h от плоскости ряда, z наружу. Вал коромысел стоит косо: φ 18,5° (рис. 65), через болт 21 (39,6; 96,3), высота оси 189.
Местные оси узла коромысел: a вдоль вала назад, b вверх, c наружу; начало — ось вала у болта 21.
Положение каждого рычага, штанги и коромысла считается от своего кулачка; ход клапана → hd785_head.build_heads(lifts()).
ОЦЕНКА: ширина полок коромысел 17, отверстия смазки вала, резьба болтов 19 (М10) и 20 (М12), пара отверстий крышки без болтов (боковая), высота горба крышки, болты 2450 (фото нет).
"""
import math
import os
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_ext_lib as X_  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_camshaft as HCAM  # noqa: E402
import hd785_head as HH  # noqa: E402

FIG_F, FIG_R, FIG_C = "A2411-001001", "A2411-001002", "A2060-002001"
RHO, RHO_AL, RHO_RB = 7850.0, 2700.0, 1200.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
KINDS = ("ex", "in")
DX = {"in": HB.PUSH[0][0] * 1e3, "ex": HB.PUSH[1][0] * 1e3}                                       # x штанги, ролика и кулачка
ZR = {"in": HB.PUSH[0][1] * 1e3, "ex": HB.PUSH[1][1] * 1e3}                                       # z штанги в головке
WALL = HB.BANK_OUT * 1e3                                                                          # наружная плоскость ряда
# ---- толкатель (рис. 64, фото 2320), оси головки (h, z), мм
P = tuple(1e3 * q for q in HB.FW_P); U_, V_ = (-0.3717, -0.9284), (0.9284, -0.3717)               # ось вала; u — к ролику, v — от него вверх
CAM = (lambda y, z: (y * HB.CA + z * HB.SA - HB.L_DECK * 1e3, z * HB.CA - y * HB.SA))(*[abs(v) * 1e3 for v in HG.cam_c(1)])
RR, RS = HCAM.R_ROLL, 11.1
_n = Vector((HCAM.RC[0] - CAM[0], HCAM.RC[1] - CAM[1])).normalized() * (HCAM.R_BASE + RR + 0.02); RC0 = (CAM[0] + _n.x, CAM[1] + _n.y)      # ролик на базовой окружности
B0, R_BALL = (-41.8, 126.8), 6.0                                                                  # нижний шар штанги
HUB, SHAFT_X = (-7.1, 19.5), (-72.0, 79.6)                                                        # ступица рычага от плоскости ролика; вал
SNAP = (-44.3, -15.6, 7.3, 35.7)                                                                  # канавки стопорных колец [Ф 2400]
# ---- коромысла (рис. 65, фото 5400 / 5500)
PHI = math.radians(18.5); CP, SP = math.cos(PHI), math.sin(PHI); O = (39.6, 189.0, 96.3)          # ось вала коромысел у болта 21
RSH, R_SCR = 15.0, 5.9                                                                            # вал Ø30, шар винта
HUBS = {"in": (-43.2, -12.4), "ex": (-90.4, -59.7)}; COLLAR = (-59.55, -43.35); BRK = (-106.3, -90.6); SHAFT_A = (-102.0, 8.0)       # по оси a
HUB_R = {"in": 24.5, "ex": 25.5}
Y_T = 184.2                                                                                       # центр шара регулировочного винта
RN = 45.0                                                                                         # радиус рабочей площадки носка
_DATA = {"ex": dict(c=(550.0, 531.0), push=708.0, nose=290.0,
                    top=[(262, 497), (268, 470), (275, 462), (300, 455), (350, 444), (400, 436), (450, 431), (500, 429), (545, 430), (570, 436), (610, 447), (655, 460), (660, 474), (708, 474)],
                    bot=[(708, 531), (690, 537), (655, 548), (600, 560), (550, 560), (480, 560), (455, 558), (420, 541), (380, 527), (340, 519), (318, 518), (262, 520)],
                    pocket=[(362, 482), (370, 470), (400, 463), (450, 453), (505, 451), (517, 457), (505, 470), (490, 490), (480, 497), (430, 496), (385, 493), (366, 489)]),
         "in": dict(c=(552.0, 517.0), push=706.0, nose=295.0,
                    top=[(262, 470), (263, 440), (272, 424), (300, 416), (350, 406), (400, 397), (450, 388), (500, 382), (545, 381), (570, 387), (600, 400), (630, 419), (642, 440), (706, 438)],
                    bot=[(706, 515), (690, 517), (678, 524), (660, 545), (600, 560), (550, 560), (470, 560), (450, 547), (430, 530), (400, 515), (370, 505), (342, 498), (262, 500)],
                    pocket=[(345, 455), (352, 440), (400, 422), (450, 412), (485, 412), (495, 418), (490, 428), (465, 450), (452, 490), (447, 498), (420, 485), (380, 470), (355, 463)])}


def to_local(x, h, z):
    dx, dz = x - O[0], z - O[2]; return dx * CP + dz * SP, h - O[1], -dx * SP + dz * CP


ARM = {}
for _k in KINDS:
    _p, _q = to_local(DX[_k], Y_T, ZR[_k]), to_local(HH.GUIDES[_k][0] * 1e3, HH.Y_PAD * 1e3, HH.GUIDES[_k][1] * 1e3); ARM[_k] = dict(push=_p, nose=_q)       # (a, b, c)
LP = Y_T - B0[0]                                                                                  # штанга: между центрами шаров
VN = HH.Y_PAD * 1e3 + 0.05 - O[1]                                                                 # площадка носка над траверсой, b


def _px(kind, pts):
    """Пиксели фото сбоку → (c, b), мм: масштаб по каждому плечу свой, поворот — до касания носка с траверсой."""
    D, A = _DATA[kind], ARM[kind]; qp, qn = A["push"][2] / (D["push"] - D["c"][0]), -A["nose"][2] / (D["c"][0] - D["nose"]); q = 0.5 * (qp + qn); low = {"ex": 534.0, "in": 522.0}[kind]
    a = (VN - (D["c"][1] - low) * q) / A["nose"][2]
    return [((u - D["c"][0]) * (qp if u > D["c"][0] else qn), (D["c"][1] - v) * q + a * (u - D["c"][0]) * q) for u, v in pts]


# ------------------------------ кинематика ------------------------------
def _rot2(v, c, th):
    y, z = v[0] - c[0], v[1] - c[1]; return c[0] + y * math.cos(th) - z * math.sin(th), c[1] + y * math.sin(th) + z * math.cos(th)


def _rockpt(p, ps):
    """Поворот точки (a, b, c) коромысла на ps вокруг вала (от вверх к наружу)."""
    return p[0], p[1] * math.cos(ps) - p[2] * math.sin(ps), p[1] * math.sin(ps) + p[2] * math.cos(ps)


def _head(p):
    a, b, c = p; return O[0] + a * CP - c * SP, O[1] + b, O[2] + a * SP + c * CP


_T = np.linspace(-math.pi, math.pi, 1441)


def solve(sgn, i, kind, turn=0.0):
    """(угол рычага, угол коромысла, нижний шар (x, h, z), верхний шар, ход траверсы), мм и рад."""
    A = sgn * HCAM.lobe_angle(sgn, i, kind, turn) - HB.ALPHA; r = np.array([HCAM.radius(t - A) for t in _T]); lob = np.stack([CAM[0] + r * np.cos(_T), CAM[1] + r * np.sin(_T)], 1)

    def gap(th):
        c = _rot2(RC0, P, th); return float(np.sqrt(((lob - np.array(c)) ** 2).sum(1)).min()) - RR
    lo, hi = 0.0, 0.0
    if gap(0.0) < 0.0:
        while gap(hi) < 0.0: lo, hi = hi, hi + 0.004
        for _ in range(30):
            m = 0.5 * (lo + hi); lo, hi = (m, hi) if gap(m) < 0 else (lo, m)
    th = hi if hi > 0.004 else 0.0; b = _rot2(B0, P, th); B = (DX[kind], *b); T0 = (ARM[kind]["push"][0], Y_T - O[1], ARM[kind]["push"][2])
    L0 = math.dist(_head(T0), (DX[kind], *B0)); g = lambda ps: math.dist(_head(_rockpt(T0, ps)), B) - L0; ps = 0.0
    if th:
        lo, hi = 0.0, 0.0
        while g(-hi) < 0: lo, hi = hi, hi + 0.004
        for _ in range(30):
            m = 0.5 * (lo + hi); lo, hi = (m, hi) if g(-m) < 0 else (lo, m)
        ps = -hi
    c0 = (0.0, VN + RN, ARM[kind]["nose"][2]); return th, ps, B, _head(_rockpt(T0, ps)), max(0.0, c0[1] - _rockpt(c0, ps)[1])


def lifts(turn=0.0):
    return {(sgn, i, kind): solve(sgn, i, kind, turn)[4] / 1e3 for sgn in (1, -1) for i in range(HB.NBANK) for kind in KINDS}


# ------------------------------ поля расстояний, мм ------------------------------
def _sdf(field, lo, hi, step):
    """Сетка в осях (1, 3, 2): столбцы Q — x (a), z (c), h (b)."""
    return SD.Grid((0, 0, 0), HH._E, [v / 1e3 for v in lo], [v / 1e3 for v in hi], step / 1e3).mesh_fn(field, 1e3)


def _slabs(bm, boxes):
    """Снять металл коробками (x0, x1, h0, h1, z0, z1)."""
    c = bmesh.new()
    for x0, x1, h0, h1, z0, z1 in boxes: HF._box(c, *(v / 1e3 for v in (x0, x1, h0, h1, z0, z1)))
    return GC.bool_mf(bm, GC._norm(c))


def lever_field(Q):
    """Рычаг 6210-41-2320: a — вдоль вала от плоскости ролика, + к ступице; литьё по фото 05, 09, 10."""
    a, z, h = Q[:, 0], Q[:, 1], Q[:, 2]; dy, dz = h - P[0], z - P[1]; u, v = dy * U_[0] + dz * U_[1], dy * V_[0] + dz * V_[1]; L = np.stack([a, u, v], 1); F = np.stack([u, v], 1)
    hub = SD.cyl(L, (0, 0, 0), 0, 15.7, HUB[0], HUB[1], 1.2)
    side = SD.poly2d(F, X_.rpoly(X_.ccw([(-4, -4.5), (60, -8), (70, -2), (68.5, 8), (66, 27), (51, 24), (38, 17), (13, 10.5), (-4, 8)]), 3.0, 4))
    am = np.interp(u, [22.0, 31.0], [-6.7, -15.6]); web = SD.smax(side, np.maximum(a - 15.1, (am - a) * 0.8), 2.0)
    ridge = SD.smax(SD.poly2d(F, X_.rpoly(X_.ccw([(0, 0), (0, 14), (9.6, 17.8), (39.3, 30.8), (47, 34), (50, 10)]), 3.0, 4)), np.abs(a) - 2.85, 2.0)
    boss = SD.cyl(np.stack([a, z - B0[1], h], 1), (0, 0, 0), 2, 11.2, -74.0, B0[0] - 2.4, 1.2); pin = SD.cyl(L, (0, 60, 0), 0, 12.4, -16.7, 20.2, 1.0)
    d = SD.smin(SD.smin(hub, web, 4.0), SD.smin(ridge, boss, 3.0), 3.5); d = SD.smin(d, pin, 2.0)
    slot = np.maximum(np.abs(a) - 8.7, np.minimum(np.hypot(u - 60, v) - 16.5, np.maximum(np.maximum(28.0 - u, v - 17.0), -v - 40.0)))
    return SD.smax(d, -slot, 1.0)


def arm_field(kind):
    """Коромысло: двутавровое плечо по фото сбоку, ступица, прилив винта, закалённая площадка носка; Q = (a, c, b)."""
    A = ARM[kind]; (ap, _, cp), (an, _, cn) = A["push"], A["nose"]; D = _DATA[kind]; g = math.cos(math.atan((ap - an) / (cp - cn)))
    prof = X_.rpoly(X_.ccw(_px(kind, D["top"] + D["bot"])), 2.5, 3); pock = X_.rpoly(X_.ccw(_px(kind, D["pocket"])), 2.5, 3); h0, h1 = HUBS[kind]

    def f(Q):
        a, c, b = Q[:, 0], Q[:, 1], Q[:, 2]; F = np.stack([c, b], 1); w = np.abs((a - (an + (ap - an) * (c - cn) / (cp - cn))) * g); body = SD.smax(SD.poly2d(F, prof), w - 8.5, 2.5)
        body = SD.smax(body, -SD.smax(SD.poly2d(F, pock), 4.6 - w, 2.0), 2.0); hub = SD.cyl(Q, (0, 0, 0), 0, HUB_R[kind], h0 - 2.0, h1 + (0.2 if kind == "in" else 2.0), 0.5); d = SD.smin(body, hub, 5.0)
        d = SD.smin(d, SD.cyl(np.stack([a - ap, c - cp, b], 1), (0, 0, 0), 2, 10.5, 1.5, 22.0, 1.3), 4.0)
        pad = np.maximum(SD.box(np.stack([a - an, c - cn, b], 1), (0, 0, VN + 6.5), (8.0, 11.0, 6.5), 1.6), np.hypot(c - cn, b - VN - RN) - RN)
        return SD.smin(d, pad, 1.5)
    return f


def cover_field(Q):
    """Крышка 6215-21-6420: Q = (x, z − плоскость стенки − прокладка, h); плита 9 мм, горб 20 мм со скосом вниз, карманы верхних болтов, выемки у боковых."""
    x, t, h = Q[:, 0], Q[:, 1], Q[:, 2]; F = np.stack([x, h], 1); fl = SD.smax(SD.poly2d(F, _COV["outer"]), np.maximum(t - 9.0, -t), 1.2)

    def hump(e):
        n1 = np.array([35.0, 20.0]) / math.hypot(35, 20); n2 = np.array([16.0, 20.0]) / math.hypot(16, 20)                       # скос вниз и верхняя стенка (h, t)
        d = np.maximum(t - 29.0, -(h + 100.0) * n1[1] + (t - 9.0) * n1[0]); d = SD.smax(d, (h + 12.5) * n2[1] + (t - 9.0) * n2[0], 4.0)
        d = SD.smax(d, np.maximum(x - 92.0 + 0.16 * (t - 9.0), -x - 83.0 + 0.16 * (t - 9.0)), 6.0)
        for i, (bx, bh, r) in enumerate(HB.FC["holes"]): d = SD.smax(d, (14.5 if abs(bh + 95) < 10 else 13.5) - np.hypot(x - bx, h - bh), 4.0)
        return d + e
    d = SD.smin(fl, hump(0.0), 4.0); return SD.smax(d, -SD.smax(hump(5.5), SD.poly2d(F, _COV["inner"]) + 0.5, 4.0), 1.5)


_COV = {k: X_.rpoly(X_.ccw([tuple(q) for q in HB.FC[k]]), 1.5, 2) for k in ("outer", "inner")}


# ------------------------------ детали-шаблоны ------------------------------
def _templates(coll, M):
    T = {}; L2H = Matrix.Translation(HF._bl(Vector(O)) / 1e3) @ Matrix.Rotation(-PHI, 4, 'Z')

    def add(key, tag, pn, fig, bm, mat="steel", rho=RHO, smooth=True, loc=False):
        if loc: bm.transform(L2H)
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth); o["mass"] = float(HB._vol(o) * rho); T.setdefault(key, []).append((o, tag, pn, fig)); return o
    m = lambda *p: Vector(p) / 1e3; rev = lambda bm, p, a, prof, seg=48: (HG.solid_rev(bm, m(*p), a, [(r / 1e3, t / 1e3) for r, t in prof], seg), bm)[1]
    tube = lambda p, a, prof, seg=48: (lambda b: (HF._rev(b, m(*p), a, [(r / 1e3, t / 1e3) for r, t in prof], seg), b)[1])(bmesh.new())
    # ---- вал толкателей 6210-41-2400: посадочные лыски на плоскости стенки, цековки под болты, 4 канавки, осевой канал с шариком
    x0, x1 = SHAFT_X; pr = [(RS - 1.0, x0), (RS, x0 + 1.0)]
    for g in SNAP: pr += [(RS, g - 0.65), (RS - 0.7, g - 0.65), (RS - 0.7, g + 0.65), (RS, g + 0.65)]
    bm = rev(bmesh.new(), (0, *P), X, pr + [(RS, x1 - 1.0), (RS - 1.0, x1)], 56); GC._norm(bm); f0, f1 = x0 + 25.0, x1 - 30.6
    _slabs(bm, [(x0 - 5, f0, P[0] - 20, P[0] + 20, P[1] - 20, WALL), (f1, x1 + 5, P[0] - 20, P[0] + 20, P[1] - 20, WALL), (x0 - 5, f0, P[0] - 20, P[0] + 20, 193.5, 210), (f1, x1 + 5, P[0] - 20, P[0] + 20, 193.5, 210)]); D = []
    for b in HB.FW_BOLT: D += [((b * 1e3, P[0], 193.5), -Z, 8.7, 5.5), ((b * 1e3, P[0], 193.5), -Z, 5.4, 20.0), ((b * 1e3, P[0], WALL), Z, 6.35, 4.0)]
    D += [((x1, *P), -X, 2.5, 143.0), ((x1, *P), -X, 3.25, 7.0)] + [((x, P[0] + RS, P[1]), -Y, 1.6, RS) for x in (DX["ex"] + 5.6, DX["in"] + 5.6)]
    for q in D: HG._drill_bm(bm, [q], 32)
    add("shaft", "follower_shaft", "(без номера) Shaft", FIG_F, bm)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.0032); bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(m(x1 - 3.6, *P))); add("shaft", "follower_shaft_ball", "6150-81-8420", FIG_F, bm)
    for b in HB.FW_BOLT:
        b *= 1e3; bm = bmesh.new(); FST.stud(bm, m(b, P[0], 188.0), -Z, 0.010, 0.0280, conv=HF._bl); h = rev(bmesh.new(), (b, P[0], 187.95), Z, [(8.2, 0), (8.2, 9.2), (7.4, 10.0)], 40)
        HG._drill_bm(GC._norm(h), [((b, P[0], 198.0), -Z, 4.4, 5.0)], 6); me = bpy.data.meshes.new("t"); h.to_mesh(me); h.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); add("shaft", "follower_shaft_bolt", "6210-41-2450", FIG_F, bm)
        add("shaft", "follower_shaft_dowel", "6210-41-2431", FIG_F, tube((b, P[0], WALL - 3.8), Z, [(5.25, 0), (5.9, 0), (6.3, 0.4), (6.3, 7.2), (5.9, 7.6), (5.25, 7.6)], 36))
    for g in SNAP:                                       # стопорное кольцо 04064-02212: разрезное, с усиками
        bm = bmesh.new(); n = 40; a0 = math.radians(18); rg = []
        for k in range(n + 1):
            t = a0 + (2 * math.pi - 2 * a0) * k / n; ro = 14.0 if 0 < k < n else 15.6; rg.append([bm.verts.new(HF._bl(m(x, P[0] + r * math.cos(t), P[1] + r * math.sin(t)))) for x, r in ((g - 0.55, 10.5), (g + 0.55, 10.5), (g + 0.55, ro), (g - 0.55, ro))])
        for A_, B_ in zip(rg, rg[1:]):
            for j in range(4): bm.faces.new((A_[j], A_[(j + 1) % 4], B_[(j + 1) % 4], B_[j]))
        bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); add("shaft", "follower_snap_ring", "04064-02212", FIG_F, bm, smooth=False)
    # ---- рычаг, гнездо, ролик, палец (в плоскости ролика x = 0), штанга
    lev = _sdf(lever_field, (-18.5, 108, -100), (22, 204, -36), 0.8); bz = B0[1]
    for q in ([((HUB[0] - 6, *P), X, 16.8, 6.0), ((HUB[1] + 6, *P), -X, 16.8, 6.0)], [((HUB[0] - 6, *P), X, RS + 0.03, 40.0)], [((-22, *RC0), X, 6.12, 48.0)], [((0, B0[0] - 2.4, bz), -Y, 8.75, 12.0)], [((HUB[1] - 13.5, P[0] + 17, P[1]), -Y, 1.2, 8.0)]): HG._drill_bm(lev, q, 48)
    soc = tube((0, B0[0], bz), Y, [(0.05, -13.8), (8.2, -13.8), (8.7, -13.2), (8.7, -2.0), (8.0, -1.2), (R_BALL + 0.5, -1.2)] + [((R_BALL + 0.03) * math.sin(t), -(R_BALL + 0.03) * math.cos(t)) for t in (math.radians(q) for q in (78, 64, 50, 36, 24, 12))] + [(0.05, -R_BALL - 0.03)], 40)
    rol = tube((-8.5, *RC0), X, [(6.2, 0.4), (6.6, 0), (RR - 0.8, 0), (RR, 0.8), (RR, 16.2), (RR - 0.8, 17), (6.6, 17), (6.2, 16.6)], 64); pin = rev(bmesh.new(), (-16.7, *RC0), X, [(5.3, 0), (6.1, 0.8), (6.1, 36.1), (5.3, 36.9)], 40)
    ball = [(R_BALL * math.sin(math.radians(t)), -R_BALL * math.cos(math.radians(t))) for t in (4, 15, 28, 42, 56, 70, 82)]; rc = R_SCR + 0.03
    rod = tube((0, B0[0], bz), Y, [(0.05, -R_BALL)] + ball + [(6.0, 2.0), (6.0, LP - 14.0), (7.2, LP - 9.5), (8.75, LP - 5.5), (8.75, LP - 1.2), (8.2, LP - 0.6), (rc, LP - 0.6)] + [(rc * math.sin(math.radians(t)), LP - rc * math.cos(math.radians(t))) for t in (78, 62, 46, 30, 15)] + [(0.05, LP - rc)], 36)
    # ---- верх: коромысла с втулками, винтами, гайками
    nb = {"in": "6261-41-5420", "ex": "6261-41-5520"}
    for kind in KINDS:
        k1, k2, k3 = kind + "_lever", kind + "_rod", kind + "_rocker"; mv = Matrix.Translation((DX[kind] / 1e3, 0, 0))
        for tag, pn, b in (("follower_lever", "(без номера) Lever", lev), ("follower_socket", "(без номера) Socket", soc), ("follower_roller", "(без номера) Roller,Cam", rol), ("follower_roller_pin", "(без номера) Pin,Roller", pin)):
            c = b.copy(); c.transform(mv); add(k1, tag, pn, FIG_F, c)
        c = rod.copy(); c.transform(mv); add(k2, "push_rod", "6210-41-3120", FIG_F, c)
        (ap, _, cp), (an, _, cn) = ARM[kind]["push"], ARM[kind]["nose"]; h0, h1 = HUBS[kind]; R = HUB_R[kind]
        bm = _sdf(arm_field(kind), (min(h0, an - 9, ap - 11) - 3, cn - 13, -R - 1), (max(h1, an + 9, ap + 11) + 3, cp + 12, 34), 1.0)
        _slabs(bm, [(h0 - 20, h0, -40, R + 0.6, -R - 3, R + 3), (h1, h1 + 20, -40, 11.0, -R - 6, R + 6)] if kind == "in" else [(h0 - 20, h0, -40, R + 0.6, -R - 3, R + 6), (h1, h1 + 20, -40, R + 0.6, -R - 3, R + 6), (h0 - 20, -80.3, -40, R + 0.6, 7.7, 40)])
        HG._drill_bm(bm, [((h0 - 12, 0, 0), X, 16.52, h1 - h0 + 24)], 64); HG._drill_bm(bm, [((ap, 40, cp), -Y, 10.4, 18.0)], 40); HG._drill_bm(bm, [((ap, 26, cp), -Y, 4.25, 34.0)], 24); HG._drill_bm(bm, [((ap, 11.0, cp + 10.6), -Z, 1.55, cp + 10.6)], 12)
        HG._drill_bm(bm, [((an, VN - 1, cn), Y, 1.2, 9.0)], 12)
        if kind == "in": HG._drill_bm(bm, [((an, 15.0, cn - 11.0), Z, 2.0, 12.0)], 16)
        add(k3, "rocker_arm", "(без номера) Arm,Intake" if kind == "in" else "(без номера) Arm,Exhaust", FIG_R, bm, loc=True)
        w = h1 - h0; bm = tube((h0, 0, 0), X, [(RSH + 0.03, 0.4), (RSH + 0.5, 0), (16.1, 0), (16.5, 0.4), (16.5, w - 0.4), (16.1, w), (RSH + 0.5, w), (RSH + 0.03, w - 0.4)], 64); GC._norm(bm)
        if kind == "ex": _slabs(bm, [(h0 - 20, -80.3, -40, 40, 7.7, 40)])
        HG._drill_bm(bm, [(((h0 + h1) / 2, 0, 17.5), -Z, 1.6, 5.0)], 12); add(k3, "rocker_bushing", nb[kind], FIG_R, bm, "bronze", 8800.0, loc=True)
        t = Y_T - O[1]; bm = bmesh.new(); FST.stud(bm, m(ap, t + 5.0, cp), Y, 0.010, 0.0323, conv=HF._bl)                     # винт 5550: шар Ø11,8, длина 43,2 [Ф]
        b = rev(bmesh.new(), (ap, t, cp), Y, [(R_SCR * math.sin(math.radians(q)), -R_SCR * math.cos(math.radians(q))) for q in (5, 18, 32, 46, 60, 75, 90, 105, 120)] + [(4.2, 5.2)], 32); me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        add(k3, "rocker_screw", "6217-41-5550", FIG_R, bm, loc=True); bm = bmesh.new(); HH._hexnut(bm, m(ap, 22.0, cp), Y, 0.0050, 0.017, 0.008); add(k3, "rocker_nut", "01582-01008", FIG_R, bm, loc=True)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.00158); bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(m(ap, 11.0, cp + 8.7))); add(k3, "rocker_ball", "04260-00317", FIG_R, bm, loc=True)
        if kind == "in": z0 = _px("in", [(262, 455)])[0][0]; add(k3, "rocker_rivet", "6162-43-5340", FIG_R, rev(bmesh.new(), (an, 15.0, z0), Z, [(1.95, 7.0), (1.95, 0.0), (3.5, 0.0), (3.1, -1.4), (1.8, -2.1)], 20), loc=True)
    for b in (lev, soc, rol, pin, rod): b.free()
    # ---- вал коромысел 6934-42-5300: лыски под болт и на проставке, косой срез, канал с шариком
    a0, a1 = SHAFT_A; bm = rev(bmesh.new(), (0, 0, 0), X, [(RSH - 1, a0), (RSH, a0 + 1), (RSH, a1 - 0.6), (RSH - 0.6, a1)], 72); GC._norm(bm); _slabs(bm, [(-10.4, a1 + 5, 9.5, 20, -20, 20), (-10.4, a1 + 5, -20, -12.4, -20, 20)])
    c = bmesh.new(); HF._prism_xz(c, HF._ccw([(q / 1e3, w / 1e3) for q, w in ((-14.0, -15.6), (12.0, -4.3), (12.0, -25.0), (-14.0, -25.0))]), -0.020, 0.020, []); GC.bool_mf(bm, GC._norm(c))
    for q in [((0, 12, 0), -Y, 6.75, 30.0), ((a0, 0, 0), X, 2.5, 86.0), ((a0, 0, 0), X, 3.25, 7.0)] + [((a, 0, 16), -Z, 1.6, 16.0) for a in (-24, -68, -87)] + [((a, 0, -16), Z, 1.6, 16.0) for a in (-31, -75)]: HG._drill_bm(bm, [q], 24)
    add("head", "rocker_shaft", "(без номера) Shaft", FIG_R, bm, loc=True)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.003175); bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(m(a0 + 3.6, 0, 0))); add("head", "rocker_shaft_ball", "04260-00635", FIG_R, bm, loc=True)
    w = COLLAR[1] - COLLAR[0]; add("head", "rocker_collar", "6210-41-5440", FIG_R, tube((COLLAR[0], 0, 0), X, [(15.15, 0.5), (15.65, 0), (20.4, 0), (21, 0.6), (21, w - 0.6), (20.4, w), (15.65, w), (15.15, w - 0.5)], 64), loc=True)
    base = HH.HT * 1e3 - O[1]; plan = X_.rpoly(X_.ccw([(-10.3, -14.0), (-10.3, 15.3), (12.3, 15.3), (11.5, -4.5)]), [0.8, 0.8, 2.5, 3.0], 3); foot = X_.rpoly(X_.ccw([(-5, base - 3), (-5, base + 23), (-11.5, base + 19.5), (-18.4, base + 9.5), (-19.1, base + 8), (-19.1, base - 3)]), [0.1, 0.1, 1.5, 1.5, 1.0, 0.1], 3)

    def spc(Q):
        a, c, b = Q[:, 0], Q[:, 1], Q[:, 2]; d = SD.smax(SD.poly2d(np.stack([a, c], 1), plan), np.maximum(b + 12.42, base - 3 - b), 0.8)
        return SD.smin(d, SD.smax(SD.poly2d(np.stack([a, b], 1), foot), np.maximum(c - 15.3, -14.0 - c), 1.0), 1.0)
    bm = _sdf(spc, (-20, -15, base - 3.5), (13.5, 16.5, -11), 0.7); _slabs(bm, [(-30, 30, base - 20, base + 0.01, -30, 30)])

    def holes(bm, L):                                    # отверстия в осях головки (x, z, r, h0, глубина вверх)
        for x, z, r, h, dp in L: a, b, c = to_local(x, h, z); HG._drill_bm(bm, [((a, b, c), Y, r, dp)], 28)
    r21, r20, r19 = HH.RIM_M10[2], HH.RIM_M10[1], HH.RIM_M10[0]; t0 = HH.HT * 1e3; pins = HH.RIM_PINS
    holes(bm, [(*r21, 6.75, t0, 60.0)] + [(*q, 2.55, t0, 7.5) for q in pins[1:]]); add("head", "rocker_spacer", "6217-41-5540", FIG_R, bm, loc=True)
    # ---- стойка 6261-41-5530: S-образная в плане, на всю высоту 73,5, расточка сквозь
    b19, b20 = to_local(r19[0], 0, r19[1]), to_local(r20[0], 0, r20[1]); top = base + 73.5; hull = lambda q: X_.ccw(SD.hull_circles(q, 20))
    H1, H2 = hull([(b20[0], b20[2], 10.5), (-93.5, -24.0, 2.9)]), hull([(b19[0], b19[2], 9.5), (-101.8, 10.0, 4.5)])

    VX = next(to_local(x * 1e3, 0, z * 1e3) for k, x, z in HH.VALVES if k == "ex" and x < -0.03)

    def brk(Q):
        a, c, b = Q[:, 0], Q[:, 1], Q[:, 2]; F = np.stack([a, c], 1); d = np.maximum(np.maximum(a - BRK[1], BRK[0] - a), np.maximum(c - 14.0, -26.0 - c)); d = SD.smin(SD.smin(d, SD.poly2d(F, H1), 5.0), SD.poly2d(F, H2), 5.0); d = SD.smax(d, 21.3 - np.hypot(a - VX[0], c - VX[2]), 1.5)      # проход пружины клапана (ОЦЕНКА)
       
        return SD.smax(d, np.maximum(b - top, base - 3 - b), 1.2)
    bm = _sdf(brk, (-122, -49, base - 3.5), (-79, 37.5, top + 1), 1.0); _slabs(bm, [(-150, 0, base - 20, base + 0.01, -60, 60), (BRK[1], -60, -60, 60, -27.0, 14.5)]); HG._drill_bm(bm, [((-130, 0, 0), X, RSH + 0.02, 60.0)], 72)
    holes(bm, [(*r19, 5.5, t0, 90.0), (*r20, 6.75, t0, 90.0), (*pins[0], 2.55, t0, 7.5)]); add("head", "rocker_bracket", "6261-41-5530", FIG_R, bm, rho=7200.0, loc=True)
    for q in pins: add("head", "rocker_dowel", "04020-00514", FIG_R, rev(bmesh.new(), (q[0], t0 - 7.0, q[1]), Y, [(2.0, 0), (2.5, 0.5), (2.5, 13.5), (2.0, 14.0)], 20))
    ring = lambda q, h, r0, r1, w: tube((q[0], h, q[1]), Y, [(r0, 0), (r1, 0), (r1, w), (r0, w)], 40); H = t0 + 73.5
    add("head", "rocker_washer", "01643-51232", FIG_R, ring(r21, O[1] + 9.5, 6.5, 11.8, 2.5))
    for tag, pn, q, h, d, L, hh, df, dh in (("rocker_bracket_bolt", "6217-41-5570", r19, H, 0.010, 0.1066, 0.0106, 0.0155, 0.0118), ("rocker_bracket_bolt", "6217-41-5560", r20, H, 0.012, 0.0943, 0.0129, 0.0182, 0.0141), ("rocker_shaft_bolt", "6217-81-8311", r21, O[1] + 12.0, 0.012, 0.0799, 0.0141, 0.0207, 0.0141)):
        w = 0.0 if q is r21 else 2.0; bm = bmesh.new(); HH._bolt12(bm, m(q[0], h + w + 0.02, q[1]), d, L, hh, df, dh)
        if w: b = ring(q, h + 0.01, d * 500 + 0.3, d * 910, w); me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)      # невыпадающая шайба в сборе с болтом [Ф]
        add("head", tag, pn, FIG_R, bm)
    # ---- крышка толкателей 6215-21-6420, прокладка 6431, 4 болта 6450
    bm = bmesh.new(); from shapely.geometry import Polygon, Point
    p = Polygon(_COV["outer"]).difference(Polygon(_COV["inner"]))
    for x, y, r in HB.FC["holes"]: p = p.difference(Point(x, y).buffer(5.45, 12))
    HG_prism(bm, p, WALL + 0.02, WALL + 0.98); add("cover", "follower_cover_gasket", "6215-21-6431", FIG_C, bm, "rubber", RHO_RB, smooth=False)
    bm = _sdf(cover_field, (-88, -4, -157), (98, 31, -4), 1.2); bm.transform(Matrix.Translation(HF._bl(m(0, 0, WALL + 1.0)))); _slabs(bm, [(-150, 150, -200, 60, WALL - 20, WALL + 1.02)])
    HG._drill_bm(bm, [((x, y, WALL + 60), -Z, 5.45, 80.0) for x, y, r in HB.FC["holes"]], 28); add("cover", "follower_cover", "6215-21-6420", FIG_C, bm, "steel_light", RHO_AL)
    for x, y in HB.fcover_bolts():
        x, y = x * 1e3, y * 1e3; bm = bmesh.new(); FST.stud(bm, m(x, y, WALL + 10.9), -Z, 0.010, 0.0240, conv=HF._bl); FST.hex_body(bm, m(x, y, WALL + 12.4), Z, 0.0098, 0.0082, conv=HF._bl)
        b = tube((x, y, WALL + 10.05), Z, [(0.05, 0), (11.0, 0), (11.0, 1.0), (8.4, 2.6), (0.05, 2.6)], 40); me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); add("cover", "follower_cover_bolt", "6215-21-6450", FIG_C, bm)
    return T


def HG_prism(bm, p, z0, z1):
    """Пластина с отверстиями (shapely, x–h, мм) между плоскостями z0 и z1."""
    from mathutils.geometry import tessellate_polygon
    p = max(p.geoms, key=lambda q: q.area) if p.geom_type != "Polygon" else p; R = [list(p.exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in p.interiors]; T = tessellate_polygon([[Vector((*q, 0)) for q in r] for r in R]); F = [q for r in R for q in r]
    L = [[bm.verts.new(HF._bl(Vector((x, y, z)) / 1e3)) for x, y in F] for z in (z0, z1)]; o = 0
    for t in T:
        for v in L: bm.faces.new([v[i] for i in t])
    for r in R:
        n = len(r)
        for k in range(n): bm.faces.new((L[0][o + k], L[0][o + (k + 1) % n], L[1][o + (k + 1) % n], L[1][o + k]))
        o += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


# ------------------------------ сборка ------------------------------
def build_valvetrain(coll, M, only=None, turn=0.0):
    tmp = bpy.data.collections.new("_vt_tmp"); bpy.context.scene.collection.children.link(tmp); T = _templates(tmp, M); bl = lambda p: HF._bl(Vector(p)) / 1e3
    about = lambda p, th, ax: Matrix.Translation(bl(p)) @ Matrix.Rotation(th, 4, ax) @ Matrix.Translation(-bl(p)); axis = HF._bl(Vector((CP, 0, SP)))
    for sgn in (1, -1):
        for i in range(HB.NBANK):
            if only and (sgn, i) not in only: continue
            m = HB.deck_matrix(sgn, i)

            def put(key, mm):
                for t, tag, pn, fig in T[key]:
                    o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = mm; HW._fig(fig); HW._mark(o, tag, pn, float(t["mass"]))
            for key in ("shaft", "head", "cover"): put(key, m)
            for kind in KINDS:
                th, ps, B, Tp, lift = solve(sgn, i, kind, turn); put(kind + "_lever", m @ about((0, *P), th, X)); put(kind + "_rocker", m @ about(O, ps, axis))
                d = (HF._bl(Vector(Tp)) - HF._bl(Vector(B))).normalized(); q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4(); put(kind + "_rod", m @ Matrix.Translation(bl(B)) @ q @ Matrix.Translation(-bl((DX[kind], *B0))))
    for L in T.values():
        for t, *_ in L: bpy.data.objects.remove(t, do_unlink=True)
    bpy.data.collections.remove(tmp); return coll
