"""Клапанный привод SAA12V140E-3 (HD785-7): рычаги-толкатели с роликами на осях в блоке, штанги, коромысла на осях
со стойками на головках, крышки толкателей.

Каталог: A2411-001001 (Cam Follower), A2411-001002 (Rocker Arm), A2060-002001 (Cam Follower Cover).
Геометрия — в осях головки (x вдоль коленвала, y от плоскости ряда вверх, z наружу от развала); размеры — ОЦЕНКА по рисункам.
Положение каждого рычага, штанги и коромысла считается от профиля своего кулачка: ролик лежит на кулачке,
штанга жёсткая, коромысло поворачивается, клапаны опускаются на рассчитанный ход (lifts → hd785_head.build_heads).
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
import hd785_camshaft as HCAM  # noqa: E402
import hd785_head as HH  # noqa: E402

FIG_F, FIG_R, FIG_C = "A2411-001001", "A2411-001002", "A2060-002001"
RHO = 7850.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
HT = HH.HT
CAM = (HB.CAM_L - HB.L_DECK, HB.CAM_OFF)                 # ось распредвала (y, z)
P = HB.FW_P                                              # ось рычагов толкателей (y, z)
RR = 0.016                                               # радиус ролика
RC0 = (-0.094, 0.100)                                    # центр ролика на базовой окружности кулачка
B0 = (RC0[0] + 0.0305, 0.097)                            # центр нижней сферы штанги
RS = 0.011                                               # радиус оси толкателей (стопорные кольца 04064-02212 — вал Ø22)
S = (0.212, 0.068)                                       # ось коромысел (y, z)
T0 = (0.2005, 0.097)                                     # центр шаровой головки регулировочного винта
LP = T0[0] - B0[0]                                       # длина штанги между центрами сфер
LX = {"in": HB.PUSH[0][0], "ex": HB.PUSH[1][0]}      # рис. A2411-001002: выпускное коромысло 7 длинное (носок к развалу), впускное 1 короткое
NOSE = {"in": 0.032, "ex": -0.032}


def _rot(v, c, th):
    """Поворот точки (y, z) вокруг c на th (от +y к +z)."""
    y, z = v[0] - c[0], v[1] - c[1]
    return (c[0] + y * math.cos(th) - z * math.sin(th), c[1] + y * math.sin(th) + z * math.cos(th))


def _lobe_local(sgn, i, kind):
    """Профиль кулачка в осях головки [(y, z)]."""
    c = HB.cam_center(sgn)
    k, dx, da, lift = [q for q in HCAM.LOBES if q[0] == kind][0]
    base = (HCR.PIN_ANG[i] - sgn * HB.ALPHA) / 2
    out = []
    for ze, ye in HCAM._lobe_poly(c.y, c.z, base + math.radians(da), lift):
        u = sgn * ze
        out.append((ye * HB.CA + u * HB.SA - HB.L_DECK, u * HB.CA - ye * HB.SA))
    return out


def _seg_d(p, a, b):
    ay, az = a; by, bz = b; vy, vz = by - ay, bz - az
    t = max(0.0, min(1.0, ((p[0] - ay) * vy + (p[1] - az) * vz) / (vy * vy + vz * vz)))
    return math.hypot(p[0] - ay - t * vy, p[1] - az - t * vz)


def solve(sgn, i, kind):
    """Углы рычага и коромысла и ход клапана для кулачка (ряд, цилиндр, клапан)."""
    poly = _lobe_local(sgn, i, kind)
    f = lambda th: min(_seg_d(_rot(RC0, P, th), poly[k - 1], poly[k]) for k in range(len(poly))) - RR - 0.0001
    th = 0.0
    if f(0.0) < 0:
        lo, hi = 0.0, 0.0
        while f(hi) < 0:
            hi += 0.01
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
        th = hi if hi > 0.012 else 0.0                 # на базовой окружности клапан закрыт (тепловой зазор не моделируется)
    B = _rot(B0, P, th)
    g = lambda ps: math.hypot(_rot(T0, S, ps)[0] - B[0], _rot(T0, S, ps)[1] - B[1]) - LP
    ps = 0.0
    if abs(g(0.0)) > 1e-7:
        sg = -1.0                                         # подъём штанги: T уходит вверх, поворот от +z к +y
        lo, hi = 0.0, 0.0
        while g(sg * hi) < 0:
            hi += 0.005
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if g(sg * mid) < 0 else (lo, mid)
        ps = sg * hi
    T = _rot(T0, S, ps)
    n0 = (0.190 + 0.008, NOSE[kind])                      # центр скругления носка коромысла
    lift = n0[0] - _rot(n0, S, ps)[0]
    return th, ps, B, T, max(lift, 0.0)


def _new(coll, M, tag, bm, mat="steel", smooth=True):
    return HF._obj(coll, M, tag, bm, mat, RHO, smooth)


def _zy_prism(bm, poly_yz, x0, x1):
    HF._prism_zy(bm, HF._ccw([(z, y) for y, z in poly_yz]), x0, x1)


def _hull(c0, r0, c1, r1, n=14):
    """Выпуклый контур вокруг двух окружностей [(y, z)]."""
    d = math.atan2(c1[1] - c0[1], c1[0] - c0[0]); L = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
    b = math.acos((r0 - r1) / L)
    pts = [(c0[0] + r0 * math.cos(d + b + (2 * math.pi - 2 * b) * k / n), c0[1] + r0 * math.sin(d + b + (2 * math.pi - 2 * b) * k / n)) for k in range(n + 1)]
    pts += [(c1[0] + r1 * math.cos(d - b + 2 * b * k / n), c1[1] + r1 * math.sin(d - b + 2 * b * k / n)) for k in range(n + 1)]
    return pts


def _templates(coll, M):
    T = {}
    def add(key, o, pn, fig):
        T.setdefault(key, []).append((o, pn, fig))
    py, pz = P
    # ---------- ось толкателей 6210-41-2400: вал Ø22 с лысками на концах, шарик-заглушка, 2 болта, 2 штифта, 4 стопорных кольца
    bm = bmesh.new(); HF._cyl(bm, (HB.FW_X[1] - 0.0005, py, pz), X, RS, HB.FW_X[2] - HB.FW_X[1] + 0.001, 32)
    sh = _new(coll, M, "follower_shaft", bm)
    def flats(b):
        for k in (0, 1):
            HF._box(b, HB.FW_X[2 * k] + 0.0006, HB.FW_X[2 * k + 1] - 0.0006, py - RS, py + RS, HB.FW_PAD[k], pz + RS)
    HB._boolean(sh, (lambda b: (flats(b), b)[1])(bmesh.new()), "UNION")
    def holes(b):
        for k, xc in enumerate(((HB.FW_X[0] + HB.FW_X[1]) / 2, (HB.FW_X[2] + HB.FW_X[3]) / 2)):
            HB._solid_cyl(b, (xc - 0.003, py, pz + RS + 0.002), -Z, 0.0042, 0.05, 12)
            HB._solid_cyl(b, (xc + 0.006, py, HB.FW_PAD[k] - 0.002), Z, 0.0031, 0.0075, 12)
        HB._solid_cyl(b, (HB.FW_X[3] + 0.002, py + 0.004, pz + 0.004), -X, 0.0033, 0.008, 12)
    HB._boolean(sh, (lambda b: (holes(b), b)[1])(bmesh.new()))
    sh["mass"] = float(HB._vol(sh) * RHO); add("shaft", sh, "(без номера) Shaft", FIG_F)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0032)
    bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(Vector((HB.FW_X[3] - 0.0034, py + 0.004, pz + 0.004))))
    add("shaft", _new(coll, M, "follower_shaft_ball", bm), "6150-81-8420", FIG_F)
    for k, xc in enumerate(((HB.FW_X[0] + HB.FW_X[1]) / 2, (HB.FW_X[2] + HB.FW_X[3]) / 2)):
        bm = bmesh.new(); HF._bolt(bm, (xc - 0.003, py, pz + RS), Z, 0.008, pz + RS - HB.FW_PAD[k] + 0.020)
        add("shaft", _new(coll, M, "follower_shaft_bolt", bm), "6210-41-2450", FIG_F)
        bm = bmesh.new(); HF._cyl(bm, (xc + 0.006, py, HB.FW_PAD[k] - 0.005), Z, 0.0030, 0.010, 12)
        add("shaft", _new(coll, M, "follower_shaft_dowel", bm), "6210-41-2431", FIG_F)
    for kind in ("ex", "in"):
        for sx in (-1, 1):
            bm = bmesh.new(); HF._tube(bm, (LX[kind] + sx * 0.0092 - (0.0012 if sx < 0 else 0.0), py, pz), X, RS, 0.0140, 0.0012, 24)
            add("shaft", _new(coll, M, "follower_snap_ring", bm), "04064-02212", FIG_F)
    # ---------- рычаг толкателя 6210-41-2320: рычаг, гнездо штанги, ролик, палец ролика
    for kind in ("ex", "in"):
        xc = LX[kind]
        circ = lambda c, r: [(c[0] + r * math.cos(2 * math.pi * k / 28), c[1] + r * math.sin(2 * math.pi * k / 28)) for k in range(28)]
        bm = bmesh.new(); _zy_prism(bm, circ(P, 0.0170), xc - 0.009, xc + 0.009)
        lv = _new(coll, M, "follower_lever", bm, smooth=False)
        HB._boolean(lv, (lambda b: (_zy_prism(b, circ(RC0, 0.0130), xc - 0.009, xc + 0.009), b)[1])(bmesh.new()), "UNION")
        d = Vector((RC0[0] - P[0], RC0[1] - P[1])).normalized(); nn = Vector((-d.y, d.x))
        if nn.dot(Vector((P[0] - CAM[0], P[1] - CAM[1]))) < 0:
            nn = -nn                                      # изгиб рычага — от кулачка (рис. A2411-001001: рычаг дугой над распредвалом)
        q = lambda c, t: (c[0] + nn.x * t, c[1] + nn.y * t)
        beam = [q(P, 0.004), q(RC0, 0.003), q(RC0, 0.0125), q(P, 0.0165)]
        HB._boolean(lv, (lambda b: (_zy_prism(b, beam, xc - 0.0088, xc + 0.0088), b)[1])(bmesh.new()), "UNION")
        HB._boolean(lv, (lambda b: (HB._solid_cyl(b, (xc, RC0[0] + 0.0080, B0[1]), Y, 0.0100, 0.0220, 20), b)[1])(bmesh.new()), "UNION")
        HB._boolean(lv, (lambda b: (HB._solid_cyl(b, (xc - 0.02, py, pz), X, RS + 0.0002, 0.04, 32), b)[1])(bmesh.new()))
        HB._boolean(lv, (lambda b: (HB._solid_cyl(b, (xc - 0.0052, RC0[0], RC0[1]), X, 0.0168, 0.0104, 32), b)[1])(bmesh.new()))
        HB._boolean(lv, (lambda b: (HB._solid_cyl(b, (xc - 0.02, RC0[0], RC0[1]), X, 0.0061, 0.04, 20), b)[1])(bmesh.new()))
        HB._boolean(lv, (lambda b: (HB._solid_cyl(b, (xc, RC0[0] + 0.0220, B0[1]), Y, 0.0071, 0.02, 20), b)[1])(bmesh.new()))
        lv["mass"] = float(HB._vol(lv) * RHO); add(kind + "_lever", lv, "(без номера) Lever", FIG_F)
        bm = bmesh.new(); HF._rev(bm, (xc, RC0[0] + 0.0220, B0[1]), Y, [(HF.TINY, 0), (0.0070, 0), (0.0070, 0.0080), (0.0055, 0.0080), (0.0035, 0.0052), (HF.TINY, 0.0046)], 20)
        add(kind + "_lever", _new(coll, M, "follower_socket", bm), "(без номера) Socket", FIG_F)
        bm = bmesh.new(); HF._tube(bm, (xc - 0.005, RC0[0], RC0[1]), X, 0.0061, RR, 0.010, 32)
        add(kind + "_lever", _new(coll, M, "follower_roller", bm), "(без номера) Roller,Cam", FIG_F)
        bm = bmesh.new(); HF._cyl(bm, (xc - 0.009, RC0[0], RC0[1]), X, 0.0060, 0.018, 20)
        add(kind + "_lever", _new(coll, M, "follower_roller_pin", bm), "(без номера) Pin,Roller", FIG_F)
        # ---------- штанга 6210-41-3120: нижняя сфера, стержень, верхняя чашка
        bm = bmesh.new()
        prof = [(HF.TINY, -0.0060)] + [(0.0060 * math.sin(math.radians(a)), -0.0060 * math.cos(math.radians(a))) for a in range(15, 136, 15)]
        prof += [(0.0050, 0.0080), (0.0050, LP - 0.0140), (0.0078, LP - 0.0090), (0.0078, LP - 0.0020), (0.0050, LP - 0.0020), (0.0030, LP - 0.0050), (HF.TINY, LP - 0.0056)]
        HF._rev(bm, (xc, B0[0], B0[1]), Y, prof, 16)
        add(kind + "_rod", _new(coll, M, "push_rod", bm), "6210-41-3120", FIG_F)
        # ---------- коромысло: рычаг, втулка, регулировочный винт, гайка, шарик (и заклёпка у впускного)
        sy, sz = S
        nz = NOSE[kind]
        plan = [(xc - 0.008, sz - 0.012), (xc + 0.008, sz - 0.012), (xc + 0.0075, sz - 0.029), (0.006, nz + 0.005), (0.006, nz - 0.006), (-0.006, nz - 0.006), (xc - 0.008, sz - 0.028)] if kind == "in" else \
               [(xc - 0.008, sz - 0.012), (xc + 0.008, sz - 0.012), (0.006, nz - 0.006), (-0.006, nz - 0.006)]
        bm = bmesh.new(); HF._tube(bm, (xc - 0.008, sy, sz), X, 0.0126, 0.0170, 0.016, 32)
        HF._box(bm, xc - 0.006, xc + 0.006, sy - 0.006, sy + 0.008, sz + 0.0150, T0[1] + 0.009)                  # плечо к штанге
        ra = _new(coll, M, "rocker_arm", bm, smooth=False)
        def nose(b):
            HF._prism_uv(b, (0, sy - 0.008, 0), Z, X, Y, HF._ccw([(z, x) for x, z in plan]), 0.016)
            HF._box(b, -0.0058, 0.0058, 0.190, sy - 0.0079, nz - 0.0058, nz + 0.0058)
        HB._boolean(ra, (lambda b: (nose(b), b)[1])(bmesh.new()), "UNION")
        def rcut(b):
            HB._solid_cyl(b, (xc - 0.02, sy, sz), X, 0.0126, 0.04, 32)
            HB._solid_cyl(b, (xc, sy - 0.02, T0[1]), Y, 0.0041, 0.05, 12)
        HB._boolean(ra, (lambda b: (rcut(b), b)[1])(bmesh.new()))
        HB._boolean(ra, (lambda b: (HB._solid_cyl(b, (xc, sy + 0.0185, sz), -Y, 0.0016, 0.004, 8), b)[1])(bmesh.new()))
        ra["mass"] = float(HB._vol(ra) * RHO)
        add(kind + "_rocker", ra, "(без номера) Arm,Intake" if kind == "in" else "(без номера) Arm,Exhaust", FIG_R)
        bm = bmesh.new(); HF._tube(bm, (xc - 0.008, sy, sz), X, 0.0112, 0.0125, 0.016, 32)
        add(kind + "_rocker", _new(coll, M, "rocker_bushing", bm, "bronze"), "6261-41-5420" if kind == "in" else "6261-41-5520", FIG_R)
        bm = bmesh.new()
        prof = [(HF.TINY, -0.0050)] + [(0.0050 * math.sin(math.radians(a)), -0.0050 * math.cos(math.radians(a))) for a in range(20, 121, 20)]
        prof += [(0.0040, 0.0040), (0.0040, 0.0330), (HF.TINY, 0.0330)]
        HF._rev(bm, (xc, T0[0], T0[1]), Y, prof, 12)
        add(kind + "_rocker", _new(coll, M, "rocker_screw", bm), "6217-41-5550", FIG_R)
        bm = bmesh.new(); HH._hexnut(bm, (xc, sy + 0.008, T0[1]), Y, 0.0040, 0.014, 0.007)
        add(kind + "_rocker", _new(coll, M, "rocker_nut", bm), "01582-01008", FIG_R)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0015)
        bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(Vector((xc, sy + 0.0166, sz))))
        add(kind + "_rocker", _new(coll, M, "rocker_ball", bm), "04260-00317", FIG_R)
        if kind == "in":                                  # заклёпка 3 — на носке впускного коромысла 1 (рис. A2411-001002)
            HB._boolean(ra, (lambda b: (HB._solid_cyl(b, (0.0, sy + 0.01, nz), -Y, 0.0021, 0.006, 8), b)[1])(bmesh.new()))
            bm = bmesh.new(); HF._rev(bm, (0.0, sy + 0.008, nz), Y, [(HF.TINY, -0.004), (0.0020, -0.004), (0.0020, 0.0), (0.0035, 0.0), (0.0025, 0.0015), (HF.TINY, 0.0018)], 10)
            add(kind + "_rocker", _new(coll, M, "rocker_rivet", bm), "6162-43-5340", FIG_R)
    # ---------- ось коромысел 6934-42-5300, стойка 6261-41-5530, втулка-кольцо 6210-41-5440, проставка 6217-41-5540, болты, штифты
    sy, sz = S
    xa, xb = LX["ex"] - 0.0082, 0.006                    # цилиндрическая часть оси
    xf0 = xa - 0.012                                     # лыска под болт 6217-81-8311
    bm = bmesh.new(); HF._cyl(bm, (xa - 0.0005, sy, sz), X, 0.0110, xb - xa + 0.0005, 32)
    rs = _new(coll, M, "rocker_shaft", bm)
    HB._boolean(rs, (lambda b: (HF._box(b, xf0, xa, sy - 0.009, sy + 0.009, sz - 0.011, sz + 0.011), b)[1])(bmesh.new()), "UNION")
    def rsh(b):
        HB._solid_cyl(b, ((xf0 + xa) / 2, sy + 0.02, sz), -Y, 0.0042, 0.04, 12)
        HB._solid_cyl(b, (xb + 0.002, sy, sz), -X, 0.0033, 0.009, 12)
    HB._boolean(rs, (lambda b: (rsh(b), b)[1])(bmesh.new()))
    rs["mass"] = float(HB._vol(rs) * RHO); add("head", rs, "(без номера) Shaft", FIG_R)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0032)
    bmesh.ops.translate(bm, verts=bm.verts, vec=HF._bl(Vector((xb - 0.0036, sy, sz))))
    add("head", _new(coll, M, "rocker_shaft_ball", bm), "04260-00635", FIG_R)
    bm = bmesh.new(); HF._tube(bm, (LX["ex"] + 0.0081, sy, sz), X, 0.0111, 0.0150, LX["in"] - LX["ex"] - 0.0162, 24)
    add("head", _new(coll, M, "rocker_collar", bm), "6210-41-5440", FIG_R)
    xs = (xf0 + xa) / 2
    bm = bmesh.new(); HF._box(bm, xf0, xa, HT, sy - 0.009, sz - 0.014, sz + 0.014)
    sp = _new(coll, M, "rocker_spacer", bm, smooth=False)
    def spc(b):
        HB._solid_cyl(b, (xs, HT - 0.01, sz), Y, 0.0043, 0.12, 12)
        for dz in (-0.010, 0.010):
            HB._solid_cyl(b, (xs, HT - 0.002, sz + dz), Y, 0.0026, 0.009, 10)
    HB._boolean(sp, (lambda b: (spc(b), b)[1])(bmesh.new()))
    sp["mass"] = float(HB._vol(sp) * RHO); add("head", sp, "6217-41-5540", FIG_R)
    for dz in (-0.010, 0.010):
        bm = bmesh.new(); HF._cyl(bm, (xs, HT - 0.007, sz + dz), Y, 0.0025, 0.014, 10)
        add("head", _new(coll, M, "rocker_dowel", bm), "04020-00514", FIG_R)
    bm = bmesh.new(); HF._rev(bm, (xs, sy + 0.009, sz), Y, [(0.0045, 0), (0.0085, 0), (0.0085, 0.002), (0.0045, 0.002)], 16)
    add("head", _new(coll, M, "rocker_washer", bm), "01643-51232", FIG_R)
    bm = bmesh.new(); HF._bolt(bm, (xs, sy + 0.011, sz), Y, 0.008, sy + 0.011 - HT + 0.018)
    add("head", _new(coll, M, "rocker_shaft_bolt", bm), "6217-81-8311", FIG_R)
    bx0, bx1 = LX["in"] + 0.0082, xb
    prof = [(HT, sz - 0.028), (HT, sz + 0.028), (sy, sz + 0.028), (sy, sz + 0.0150)]
    prof += [(sy + 0.016 * math.sin(math.radians(a)), sz + 0.016 * math.cos(math.radians(a))) for a in range(20, 161, 20)]
    prof += [(sy, sz - 0.0150), (sy, sz - 0.028)]
    bm = bmesh.new(); _zy_prism(bm, prof, bx0, bx1)
    br = _new(coll, M, "rocker_bracket", bm, smooth=False)
    xm = (bx0 + bx1) / 2
    def brc(b):
        HB._solid_cyl(b, (bx0 - 0.01, sy, sz), X, 0.0111, 0.04, 32)
        for dz in (-0.021, 0.021):
            HB._solid_cyl(b, (xm, HT - 0.01, sz + dz), Y, 0.0043, 0.12, 12)
    HB._boolean(br, (lambda b: (brc(b), b)[1])(bmesh.new()))
    HB._boolean(br, (lambda b: (HB._solid_cyl(b, (xm, HT - 0.002, sz), Y, 0.0026, 0.009, 10), b)[1])(bmesh.new()))
    br["mass"] = float(HB._vol(br) * RHO); add("head", br, "6261-41-5530", FIG_R)
    bm = bmesh.new(); HF._cyl(bm, (xm, HT - 0.007, sz), Y, 0.0025, 0.014, 10)
    add("head", _new(coll, M, "rocker_dowel", bm), "04020-00514", FIG_R)
    for dz, pn, dl in ((-0.021, "6217-41-5570", 0.020), (0.021, "6217-41-5560", 0.016)):
        bm = bmesh.new(); HF._bolt(bm, (xm, sy, sz + dz), Y, 0.008, sy - HT + dl)
        add("head", _new(coll, M, "rocker_bracket_bolt", bm), pn, FIG_R)
    return T


def head_holes():
    """Отверстия в головке под болты и штифты стоек коромысел: (x, z, r, глубина)."""
    sy, sz = S
    xa = LX["ex"] - 0.0082; xs = xa - 0.006; xm = (LX["in"] + 0.0082 + 0.006) / 2
    out = [(xs, sz, 0.0041, 0.020), (xm, sz - 0.021, 0.0041, 0.022), (xm, sz + 0.021, 0.0041, 0.018), (xm, sz, 0.0026, 0.0075)]
    out += [(xs, sz + dz, 0.0026, 0.0075) for dz in (-0.010, 0.010)]
    return out


def lifts():
    return {(sgn, i, kind): solve(sgn, i, kind)[4] for sgn in (1, -1) for i in range(HB.NBANK) for kind in ("ex", "in")}


def _bl(v):
    return HF._bl(Vector((0.0, v[0], v[1])))


def build_valvetrain(coll, M):
    tmp = bpy.data.collections.new("_vt_tmp"); bpy.context.scene.collection.children.link(tmp)
    T = _templates(tmp, M)
    Rx = lambda c, th: Matrix.Translation(_bl(c)) @ Matrix.Rotation(th, 4, 'X') @ Matrix.Translation(-_bl(c))
    for sgn in (1, -1):
        for i in range(HB.NBANK):
            m = HB.deck_matrix(sgn, i)
            def put(key, mm):
                for t, pn, fig in T[key]:
                    o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = mm
                    HW._fig(fig); HW._mark(o, t.name.split(".")[0], pn, float(t["mass"]))
            put("shaft", m); put("head", m)
            for kind in ("ex", "in"):
                th, ps, B, Tp, lift = solve(sgn, i, kind)
                put(kind + "_lever", m @ Rx(P, th))
                put(kind + "_rocker", m @ Rx(S, ps))
                dl = math.atan2(Tp[1] - B[1], Tp[0] - B[0])
                put(kind + "_rod", m @ Matrix.Translation(_bl(B)) @ Matrix.Rotation(dl, 4, 'X') @ Matrix.Translation(-_bl(B0)))
    for key in T:
        for t, pn, fig in T[key]:
            bpy.data.objects.remove(t, do_unlink=True)
    bpy.data.collections.remove(tmp)
    # ---------- крышки толкателей 6215-21-6420, прокладки 6215-21-6431, болты 6215-21-6450 (на вертикальной стенке блока)
    HW._fig(FIG_C)
    for sgn in (1, -1):
        zw = HB.wall_z()
        for i in range(HB.NBANK):
            x0, x1 = HB.fcover_x(sgn, i); y0, y1 = HB.FC_Y
            zz = lambda a, b: (min(sgn * a, sgn * b), max(sgn * a, sgn * b))
            def frame(b, za, zb, inset):
                HF._box(b, x0 + inset, x1 - inset, y0 + inset, y1 - inset, *zz(za, zb))
            bm = bmesh.new(); frame(bm, zw, zw + 0.001, 0.0)
            g = _new(coll, M, "follower_cover_gasket", bm, "rubber", False)
            HB._boolean(g, (lambda b: (frame(b, zw - 0.01, zw + 0.01, 0.016), b)[1])(bmesh.new()))
            HB._boolean(g, (lambda b: ([HB._solid_cyl(b, p + Vector((0, 0, sgn * 0.005)), (0, 0, -sgn), 0.0045, 0.02, 12) for p in HB.fcover_bolts(sgn, i)], b)[1])(bmesh.new()))
            HW._mark(g, "follower_cover_gasket", "6215-21-6431", HB._vol(g) * 1200.0)
            bm = bmesh.new(); frame(bm, zw + 0.001, zw + 0.007, 0.0)
            c = _new(coll, M, "follower_cover", bm, "steel_light", False)
            def dome(b):
                frame(b, zw + 0.0069, zw + 0.036, 0.012)
                for k in (1, 2):                          # рёбра жёсткости (рис. A2060)
                    xr = x0 + (x1 - x0) * k / 3
                    HF._box(b, xr - 0.003, xr + 0.003, y0 + 0.012, y1 - 0.012, *zz(zw + 0.0359, zw + 0.040))
            HB._boolean(c, (lambda b: (dome(b), b)[1])(bmesh.new()), "UNION")
            HB._boolean(c, (lambda b: (frame(b, zw - 0.01, zw + 0.032, 0.016), b)[1])(bmesh.new()))
            HB._boolean(c, (lambda b: ([HB._solid_cyl(b, p + Vector((0, 0, sgn * 0.02)), (0, 0, -sgn), 0.0045, 0.04, 12) for p in HB.fcover_bolts(sgn, i)], b)[1])(bmesh.new()))
            HW._mark(c, "follower_cover", "6215-21-6420", HB._vol(c) * 2700.0)
            for p in HB.fcover_bolts(sgn, i):
                bm = bmesh.new(); HF._bolt(bm, p + Vector((0, 0, sgn * 0.007)), Vector((0, 0, sgn)), 0.008, 0.007 + 0.013)
                HW._mark(_new(coll, M, "follower_cover_bolt", bm), "follower_cover_bolt", "6215-21-6450", 0.02)
    return coll
