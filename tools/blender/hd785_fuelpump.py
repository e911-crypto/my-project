"""Насосы высокого давления SAA12V140E-3 (HD785-7): место на двигателе, поле отливки корпусов привода, насосы с муфтой и болтами.

Каталог: A4080-001001 (рис. 89: корпус 6219-71-3100 — R.H., 6219-71-3200 — L.H.; сами детали привода строит hd785_eng_pumpdrive),
A4010-001003 / 001006 (рис. 75 / 77: насосы 6219-71-1101 L.H. и 6219-71-1201 R.H., болты 01010-81035). Трубки насос → рейка — hd785_eng_injection.
Размеры, источники и точность — docs/measure/fuel_system_A4.md, раздел «Приводы ТНВД, перемер рис. 89» (масштаб 0,568 пкс/мм по кольцу G100).

Система привода (мм): a — назад от задней плоскости картера шестерён, b — наружу от оси привода, c — вверх.
Оси приводов, числа зубьев и фазы — hd785_geartrain (косозубые 48 × 3,75, задний ряд, от малых промежуточных: 0,5 оборота коленвала);
места болтов фланцев — hd785_gearcase (рис. 28). Оба насоса стоят плунжерами вверх (рис. 77, 86). Перемычки 6217-71-5910 (рис. 77 поз. 4,
по одной на насос) — между клапаном 19 и винтом 21 задней грани подкачивающего насоса (рис. 74, 75), строит hd785_eng_pumpdrive.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402

FIG_P = {"fh": "A4010-001006", "fl": "A4010-001003"}
RHO_ST, RHO_CI, RHO_AL, RHO_RB = 7850.0, 7200.0, 2700.0, 1200.0
R_PILOT = 52.4                         # поясок в расточке картера Ø105, кольцо G100 в канавке Ø100
GEAR_A = (-54.0, -24.0)                # венец 30 мм в плоскости малых промежуточных (W −688…−656)
SPEC = {
    "fh": {"c": HG.fph_c(-1), "s": -1, "N": HG.N_FH, "gear_a": GEAR_A, "nose": -10.0, "L": 250.0, "t0": 20.0, "t1": 28.0, "r_tube": 37.6, "r_rear": 45.0, "a_step": 145.0, "seat": 14.0,
           "bolt": ("01010-81230", 12.0, 30.0, None), "housing": "6219-71-3100", "gear": "6265-71-3310", "shaft": "6266-71-3120", "oring": "07000-72100", "pump": "6219-71-1201", "rot": 20.0},
    "fl": {"c": HG.fpl_c(), "s": 1, "N": HG.N_FL, "gear_a": GEAR_A, "nose": -26.5, "L": 142.0, "t0": 19.0, "t1": 28.0, "r_tube": 54.0, "r_rear": 54.0, "a_step": 70.0, "seat": 16.0,
           "bolt": ("01010-81035", 10.0, 35.0, ("01643-31032", 2.0)), "housing": "6219-71-3200", "gear": "6265-71-3320", "shaft": "6265-71-3220", "oring": "6219-71-3280", "pump": "6219-71-1101", "rot": 20.0},
}
# Болты 18 / 37 на рис. 89 заходят ИЗНУТРИ картера (отверстия в стенке, резьба во фланце). Картер hd785_gearcase построен с глухой резьбой сзади,
# поэтому пока False: болт сзади через фланец, под головкой seat мм. Изменится картер — поставить True.
BOLTS_IN = False
# Углы болтов фланца R.H.: рис. 89 (118, 38, 292, 261°) и рис. 28 (125, 34, 286, 262°) — средние. Отверстие рис. 28 на 331°, R 72 — болт 22 водяного насоса
# (рис. 103), а не привода: на рис. 89 у фланца 6219-71-3100 там кромка без ушка. В hd785_gearcase.FH_ANG пока 330 вместо 289.
FH_BOLTS = (120.0, 258.0, 289.0, 38.0)


def ang_bc(key, t, r):
    """Точка (b, c) по углу рис. 28 / 89: от +z двигателя (влево) к верху."""
    return SPEC[key]["s"] * r * math.cos(math.radians(t)), r * math.sin(math.radians(t))


OIL = tuple(ang_bc("fh", *q) for q in ((104.0, 76.0), (GC.FH_PLUG, GC.R_FL)))      # масляные отверстия фланца R.H. с кольцами 17
PIN = {"fh": ang_bc("fh", 78.0, 63.0), "fl": ang_bc("fl", 135.0, 66.0)}            # штифты 3 / 25
EARS = {"fh": ((45.5, 80.0), (2.0, 96.0)), "fl": ((77.0, 70.0), (33.0, 92.0))}         # два отверстия верхнего уха заднего фланца (рис. 89; R.H. — под кронштейн 6219-71-4340, рис. 86)
T_EAR = 18.0
PLUGS = {"fh": ((12.0, (0.0, 1.0), 97.0), (109.0, (0.0, 1.0), 67.0)), "fl": ((84.0, (0.5, 0.866), 64.0),)}     # пробки 4 (×2) и 26: a, направление (b, c), торец бобышки
OIL_A = {"fh": (152.0, (-0.61, 0.792), 53.0), "fl": (98.0, (1.0, 0.0), 62.0)}      # болт 21 / 39 с шайбой: a, направление, торец
PORT_L = (34.0, 62.0)                                                               # L.H.: верхняя бобышка входа масла (трубка 6219-71-5830, рис. 87)


class Frame:
    """Система привода: точки (a, b, c) мм → Blender."""

    def __init__(self, key):
        sp = SPEC[key]; cy, cz = sp["c"]; self.s = sp["s"]
        self.O = np.array([HG.X_GK, -cz, cy])
        self.E = np.array([[1.0, 0.0, 0.0], [0.0, 1.0 if cz < 0 else -1.0, 0.0], [0.0, 0.0, 1.0]]).T      # столбцы: a, b, c в Blender

    def P(self, a, b=0.0, c=0.0):
        return Vector(self.O + self.E @ (np.array([a, b, c], float) / 1000.0))

    def D(self, v):
        return Vector(self.E @ np.array(v, float)).normalized()


def _obj(coll, M, tag, pn, bm, mat, rho):
    o = HF._obj(coll, M, tag, bm, mat, rho, True)
    return HW._mark(o, tag, pn, o["mass"])


def _rev(bm, c, a, prof, seg=40, closed=False):
    """Тело вращения в Blender: профиль [(r, t)] мм вокруг оси через c вдоль a."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    rings = [[bm.verts.new(c + a * (t / 1000.0) + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * (max(r, 0.05) / 1000.0)) for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _ring(bm, c, a, ri, ro, t0, t1, ch=0.4, seg=48):
    _rev(bm, c, a, [(ri + ch, t0), (ro - ch, t0), (ro, t0 + ch), (ro, t1 - ch), (ro - ch, t1), (ri + ch, t1), (ri, t1 - ch), (ri, t0 + ch)], seg, True)


def _cy(Q, ax, c, R, h0, h1, r=0.0):
    return SD.cyl(Q, c, ax, R, h0, h1, r)


def flange_bc(key):
    """Болты фланца корпуса на картере (b, c) мм (рис. 89 и 28)."""
    return [ang_bc(key, t, GC.R_FL) for t in (FH_BOLTS if key == "fh" else GC.FL_ANG)]


def housing_field(Q, key):
    """Отливка корпуса привода (a, b, c) без механической обработки: припуск 1 мм на торцах, 1,6 мм на пояске."""
    sp = SPEC[key]; L, fh = sp["L"], key == "fh"; a, q2 = Q[:, 0], Q[:, 1:]; ax = lambda R, h0, h1, r=1.0: _cy(Q, 0, (0, 0, 0), R, h0, h1, r)
    # фланец картера — охватывающая бобышек (рис. 77, 89), фланец насоса — бобышки 6 болтов, верхнее ухо
    c0 = [(0.0, 0.0, 58.0)] + [(b, c, 13.5) for b, c in flange_bc(key)] + [(*PIN[key], 9.0)]
    c0 += [(*OIL[0], 16.5), (*OIL[1], 16.5), (0.0, 80.0, 13.0)] if fh else [(*ang_bc("fl", GC.FL_PLUG, GC.R_FL), 13.5)]
    d = SD.extrude(SD.poly2d(q2, SD.hull_circles(c0, 48)), a, -1.0, sp["t0"], 2.0)
    c1 = [(0.0, 0.0, 66.0)] + [(b, c, 13.0) for b, c in HPI.pump_bolts_bc(sp["rot"])] + [(b, c, 12.0) for b, c in B7]
    e = SD.extrude(SD.poly2d(q2, SD.hull_circles(c1, 48)), a, L - sp["t1"], L + 1.0, 2.5)
    u = SD.hull_circles([(b, c, 13.0) for b, c in EARS[key]] + ([(38.0, 34.0, 16.0), (-22.0, 40.0, 16.0)] if fh else [(58.0, 14.0, 16.0), (-4.0, 48.0, 16.0)]), 32)
    e = SD.smin(e, SD.extrude(SD.poly2d(q2, u), a, L - T_EAR, L + 1.0, 2.0), 4.0)
    d = np.minimum(d, e); d = SD.smin(d, ax(sp["r_tube"], 0.0, sp["a_step"] + 6.0), 9.0); d = SD.smin(d, ax(sp["r_rear"], sp["a_step"], L, 2.0), 7.0)
    if fh:                                                                                  # масляный канал: от бобышки пробки у фланца к бобышке над задней втулкой
        d = SD.smin(d, SD.capsule(Q, (12.0, 0.0, 66.0), (109.0, 0.0, 44.0), 10.0), 5.0)
    for x, u, h in PLUGS[key] + (OIL_A[key],):
        d = SD.smin(d, fcap(Q, (x, u[0] * 30.0, u[1] * 30.0), (x, u[0] * (h + 1.0), u[1] * (h + 1.0)), 12.5 if (x, u, h) != OIL_A[key] else 10.5, 1.0), 4.0)
    if not fh:
        d = SD.smin(d, fcap(Q, (PORT_L[0], 0.0, 30.0), (PORT_L[0], 0.0, PORT_L[1] + 1.0), 10.5, 1.0), 4.0)
    for b, c in flange_bc(key):                                                             # место под головки болтов и ключ
        d = np.maximum(d, -_cy(Q, 0, (0, b, c), 12.6 if fh else 11.6, (sp["t0"] if BOLTS_IN else sp["seat"]) + 0.6, L - sp["t1"] - 6.0, 1.0))
    d = np.minimum(d, ax(R_PILOT + 1.6, -11.0, 3.0))
    return np.minimum(d, ax(50.5, sp["nose"] - 1.0, 3.0)) if not fh else d


def fcap(Q, p, q, R, r=1.0):
    """Поле цилиндра от p до q (a, b, c), мм."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); w = (q - p) / L; v = Q - p; t = v @ w; e = np.stack([np.linalg.norm(v - t[:, None] * w, axis=1) - R + r, np.abs(t - L / 2) - L / 2 + r], 1)
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - r


B7 = [(62.0 * math.cos(math.radians(q)), 62.0 * math.sin(math.radians(q))) for q in (253.0 - SPEC["fh"]["rot"], 287.0 - SPEC["fh"]["rot"])]      # болты 7 рис. 77 с проставками: у низа насоса, мимо его корпуса (ОЦЕНКА места)


def build_fuel_pumps(coll, M):
    """Насосы в сборе с внутренними деталями, гайка муфты, болты с шайбами. Корпус привода, вал, шестерня и муфты — hd785_eng_pumpdrive.build."""
    for key in ("fh", "fl"):
        sp = SPEC[key]; F = Frame(key); X = Vector((1, 0, 0)); L = sp["L"]; HW._fig(FIG_P[key]); HPI.build(coll, M, key, F, L, sp["rot"]); HW._fig(FIG_P[key])
        bm = bmesh.new(); FST.nut(bm, F.P(L - 41.0), -X, 0.012, 0.008); _obj(coll, M, "fuel_pump_nut", "6219-71-3150", bm, "zinc", RHO_ST)
        for b, c in HPI.pump_bolts_bc(sp["rot"]):
            base = F.P(L + 12.0, b, c); bm = bmesh.new(); FST.ring_washer(bm, base, X, 0.0055, 0.010, 0.002); _obj(coll, M, "fuel_pump_washer", "01643-31032", bm, "zinc", RHO_ST)
            bm = bmesh.new(); FST.bolt(bm, base + X * 0.002, X, 0.010, 0.035 if key == "fh" else 0.030); _obj(coll, M, "fuel_pump_bolt", "01010-81035" if key == "fh" else "(в сборе насоса L.H.)", bm, "zinc", RHO_ST)
    return coll


EYE_T, EYE_RO = 13.0, 11.0                    # ухо банджо трубки: толщина 13, наружный R 11 (между шайбами 1,5)


def feed_eye(P):
    """Ухо трубки 14 (R.H.) / 15 (L.H.) на клапане перелива 19: рис. 74, 75 — задняя грань подкачивающего насоса, снаружи от уха перемычки 6217-71-5910."""
    b, a = HPI.feed_ports(P)["19"]; return (b + a * ((2 * HPI.T_W + HPI.T_LINK + HPI.T_EYE / 2) / 1000.0), a, 6.2)


def link_ends(key):
    """Центры ушей перемычки 6217-71-5910 (рис. 77 поз. 4) на клапане 19 и винте 21, ось."""
    sp = SPEC[key]; q = HPI.feed_ports(HPI.PF(Frame(key), sp["L"], sp["rot"])); d = (HPI.T_W + HPI.T_LINK / 2) / 1000.0; return [q[k][0] + q[k][1] * d for k in ("19", "21")], q["19"][1]


def pump_eyes(key):
    """Места ушей трубок A4110 на насосе (Blender): {имя: (центр, ось наружу от грани, R отверстия)} — клапан 27, клапан перелива
    подкачивающего насоса, винты-банджо 29 / 31 (hd785_fuelpump_in, рис. 76). Имена — по МЕСТУ: «screw29» — передняя наружная бобышка (в ней клапан 27 М12:
    шайба, проставка 24, шайба, ухо трубки 15 R.H. / 16 L.H., шайба — ухо на 14,5 мм дальше от грани), «valve27» — внутренняя задняя (в ней винт 29 М12)."""
    sp = SPEC[key]; P = HPI.PF(Frame(key), sp["L"], sp["rot"])
    return {"valve27": (P.p(100.0, -44.0, 112.0), -P.V, 6.2), "feed_valve": feed_eye(P),
            "screw29": (P.p(30.0, 44.0, 112.0), P.V, 6.2), "screw31": (P.p(100.0, 44.0, 112.0), P.V, 5.2), "U": P.U, "W": P.W}


def delivery_tips(key):
    """Концы штуцеров нагнетательных клапанов насоса (Blender) и направление их оси."""
    sp = SPEC[key]; P = HPI.PF(Frame(key), sp["L"], sp["rot"])
    d = [HPI.delivery(P, k) for k in range(2)]
    return [x[2] for x in d], d[0][1]


def _pipe(bm, pts, ro, ri, seg=14):
    P = [Vector(p) for p in pts]; n = len(P)
    tg = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    u = Vector((1, 0, 0)) if abs(tg[0].x) < 0.9 else Vector((0, 1, 0))
    Ro, Ri = [], []
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized(); v = tg[i].cross(u)
        cs = [(math.cos(2 * math.pi * j / seg), math.sin(2 * math.pi * j / seg)) for j in range(seg)]
        Ro.append([bm.verts.new(P[i] + (u * c + v * s_) * ro) for c, s_ in cs]); Ri.append([bm.verts.new(P[i] + (u * c + v * s_) * ri) for c, s_ in cs])
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((Ro[i][j], Ro[i][k], Ro[i + 1][k], Ro[i + 1][j])); bm.faces.new((Ri[i][j], Ri[i + 1][j], Ri[i + 1][k], Ri[i][k]))
    for j in range(seg):
        k = (j + 1) % seg
        bm.faces.new((Ro[0][j], Ri[0][j], Ri[0][k], Ro[0][k])); bm.faces.new((Ro[-1][j], Ro[-1][k], Ri[-1][k], Ri[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _torus(bm, c, a, R, r, seg=56, n=14):
    _rev(bm, c, a, [(R + r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)], seg, True)
