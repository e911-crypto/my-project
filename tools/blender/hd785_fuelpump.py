"""Приводы и насосы высокого давления SAA12V140E-3 (HD785-7).

Каталог: A4080-001001 (рис. 89: привод с корпусом 6219-71-3100 — R.H., с корпусом 6219-71-3200 — L.H.), A4010-001003 / 001006
(установка насосов 6219-71-1101 L.H. и 6219-71-1201 R.H.: шпонка, муфта 6219-71-3140, гайка 6219-71-3150, болты 01010-81035).
Компоновка и замеры: docs/measure/fuel_system_A4.md («План приводов и насосов»). Размеры корпусов и насосов — ОЦЕНКА по
масштабу рис. 89 (кольцо 07000-72100 = 1,17 мм/пкс).

Система привода (мм): a — назад от задней плоскости картера шестерён, b — наружу от оси привода, c — вверх.
  R.H.: ось y 0,290, z −0,415 — шестерня 6265-71-3310 (z 50) в заднем ряду от шестерни правого распредвала: 0,36 оборотов коленвала;
        насос довёрнут головками наружу на 50° (под коробом впускного коллектора, мимо трубок высокого давления).
  L.H.: ось y 0,032, z +0,400 — шестерня 6265-71-3320 (z 48) в переднем ряду от большой промежуточной: 0,75 оборотов коленвала.
Не построено: шпонки 04010-00519, штифт 6553-71-3720, трубки 6217-71-5910, болты 6934-72-3980 / 6217-71-5251 с проставками,
кронштейны насосов A4040, внутренние детали насосов (рис. 73, 74, 76) — насос показан корпусом.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402

FIG_D = "A4080-001001"
FIG_S = "A4050-002004"
FIG_P = {"fh": "A4010-001006", "fl": "A4010-001003"}
RHO_ST, RHO_CI, RHO_AL, RHO_RB = 7850.0, 7200.0, 2700.0, 1200.0
R_PILOT = 50.1                         # поясок Ø100 в расточке картера Ø100,6
SPEC = {
    "fh": {"c": HG.fph_c(-1), "s": -1, "N": HG.N_FH, "gear_a": (-45.5, -22.5), "nose": -10.0, "L": 150.0, "r_tube": 40.0, "bolt": ("01010-81230", 12.0, 30.0, None),
           "housing": "6219-71-3100 (поз. 1)", "k_oil": 0.75, "gear": "6265-71-3310", "shaft": "6266-71-3120", "oring": "07000-72100", "pump": "6219-71-1201", "rot": 50.0,
           "mesh": "cam"},
    "fl": {"c": HG.fpl_c(), "s": 1, "N": HG.N_FL, "gear_a": (-99.5, -71.5), "nose": -62.0, "L": 82.0, "r_tube": 45.0, "bolt": ("01010-81035", 10.0, 35.0, ("01643-31032", 2.0)),
           "housing": "6219-71-3200 (поз. 23)", "k_oil": 0.45, "gear": "6265-71-3320", "shaft": "6265-71-3220", "oring": "6219-71-3280", "pump": "6219-71-1101", "rot": 0.0,
           "mesh": "idler"},
}
T_FL = 14.0                            # фланец корпуса привода на картере
L_PUMP = 210.0                         # длина корпуса насоса (ОЦЕНКА)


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
    """Болты фланца корпуса на картере (b, c) мм — те же точки, что резьба в hd785_geartrain (FLANGE_R, 45° + 90°·k)."""
    R = HG.FLANGE_R * 1000.0
    return [(R * math.cos(math.radians(45 + 90 * k)), R * math.sin(math.radians(45 + 90 * k))) for k in range(4)]




def housing_field(Q, key):
    sp = SPEC[key]; L = sp["L"]; rt = sp["r_tube"]
    a = Q[:, 0]; r = np.hypot(Q[:, 1], Q[:, 2])
    d = _cy(Q, 0, (0, 0, 0), 78.0, 0.0, T_FL, 2.0)
    for b, c in flange_bc(key):
        d = SD.smin(d, _cy(Q, 0, (0, b, c), 13.0, 0.0, T_FL, 2.0), 4.0)
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), rt, 0.0, L, 2.0), 8.0)
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), 76.0, L - 12.0, L, 2.0), 8.0)
    d = SD.smin(d, _cy(Q, 0, (0, 0, 0), 49.0, L - 26.0, L, 2.0), 8.0)                       # пояс под крышку подшипника насоса                      # задний фланец под насос
    d = SD.smin(d, _cy(Q, 2, (L * sp["k_oil"], 0.0, 0), 11.0, 0.0, rt + 12.0, 2.0), 5.0)          # бобышка подвода масла (болт 21 / 39)
    d = np.maximum(d, np.maximum(-a, a - L))                                               # плоскости стыков: картер и насос
    d = np.maximum(d, -np.maximum(np.maximum(T_FL - a, (rt + 9.0) - r), a - (L - 30.0)))   # опорная плоскость под головки болтов фланца
    if key == "fh":                                                                        # срез угла у трубок высокого давления правого ряда
        d = np.maximum(d, -np.maximum(SD.box(Q, (150.0, -70.0, 86.0), (130.0, 50.0, 50.0), 6.0), 20.0 - a))
    d = np.minimum(d, _cy(Q, 0, (0, 0, 0), min(rt, R_PILOT), sp["nose"], 2.0, 1.0))        # носок в полости картера
    d = np.minimum(d, _cy(Q, 0, (0, 0, 0), R_PILOT, -10.0, 2.0))                           # поясок в расточке картера
    cav = np.minimum(_cy(Q, 0, (0, 0, 0), 25.2, sp["nose"] - 5.0, L - 74.0), _cy(Q, 0, (0, 0, 0), 32.0, L - 75.0, L + 5.0))
    cav = np.minimum(cav, _cy(Q, 0, (0, 0, 0), 41.0, L - 17.5, L + 5.0))                      # под крышку подшипника насоса Ø78   # расточка под втулки и муфту
    cav = np.minimum(cav, _cy(Q, 2, (L * sp["k_oil"], 0.0, 0), 4.0, 0.0, rt + 20.0))
    hs = [_cy(Q, 0, (0, b, c), sp["bolt"][1] / 2 + 0.6, -2.0, T_FL + 5.0) for b, c in flange_bc(key)]
    hs += [_cy(Q, 0, (0, b, c), 4.25, L - 13.0, L + 5.0) for b, c in HPI.pump_bolts_bc(sp["rot"])]
    return SD.smax(d, -np.min([cav] + hs, 0), 0.8)


def build_fuel_pumps(coll, M):
    for key in ("fh", "fl"):
        sp = SPEC[key]; F = Frame(key); X = Vector((1, 0, 0)); L = sp["L"]
        HW._fig(FIG_D)
        G = SD.Grid(F.O, F.E, np.array([sp["nose"] - 4.0, -92.0, -92.0]) / 1000.0, np.array([L + 3.0, 92.0, 92.0]) / 1000.0, 0.0015)
        _obj(coll, M, "fuel_drive_housing", sp["housing"], G.mesh(housing_field(G.P * 1000.0, key) / 1000.0), "steel", RHO_CI)
        # ---- вал, втулки, шестерня, гайка с шайбой, упорная пластина, муфта
        g0, g1 = sp["gear_a"]
        bm = bmesh.new()
        _rev(bm, F.P(0), X, [(0, g0 - 12.0), (9.0, g0 - 12.0), (10.0, g0 - 11.0), (10.0, g0), (17.5, g0), (17.5, g1), (17.5, g1 + 0.1), (22.0, g1 + 2.0), (22.0, L - 73.5),
                             (16.8, L - 72.5), (16.8, L - 54.0), (0, L - 54.0)], 40)
        _obj(coll, M, "fuel_drive_shaft", sp["shaft"], bm, "steel_light", RHO_ST)
        for a0 in (sp["nose"] + 6.0, L - 104.0):
            bm = bmesh.new(); _ring(bm, F.P(0), X, 22.05, 25.1, a0, a0 + 30.0, 0.5)
            _obj(coll, M, "fuel_drive_bushing", "6210-21-1790", bm, "bronze", 8800.0)
        if sp["mesh"] == "cam":
            ph = HG._phase(HG.cam_c(-1), 36, 0.0, sp["c"], sp["N"])
        else:
            ci = HG.idler_c(1)
            ph = HG._phase(ci, HG.N_BIG, HG._phase((0.0, 0.0), 36, 0.0, ci, HG.N_BIG), sp["c"], sp["N"])
        HW._ring_prism(coll, M, "fuel_drive_gear", sp["gear"], HW._gear_profile(sp["N"], sp["N"] * HG.M_G / 2, HG.M_G, phase=ph), HW._circle(0.0176, 48),
                       HG.X_GK + g0 / 1000.0, HG.X_GK + g1 / 1000.0, cy=-sp["c"][1], cz=sp["c"][0], mat=M["steel"])
        bm = bmesh.new(); FST.ring_washer(bm, F.P(g0 - 3.0), X, 0.0105, 0.021, 0.003)
        _obj(coll, M, "fuel_drive_washer", "205-25-71270", bm, "zinc", RHO_ST)
        bm = bmesh.new(); FST.nut(bm, F.P(g0 - 3.0), -X, 0.020, 0.008)
        _obj(coll, M, "fuel_drive_nut", "6265-71-9580", bm, "zinc", RHO_ST)
        bm = bmesh.new(); _ring(bm, F.P(0), X, 17.0, 30.0, L - 72.0, L - 18.0, 0.6)            # муфта: втулка со шлицами между валом привода и валом насоса
        _obj(coll, M, "fuel_drive_coupling", "6266-71-3130" if key == "fh" else "6266-71-3230", bm, "steel", RHO_ST)
        bm = bmesh.new(); _torus(bm, F.P(-2.3), X, 52.5, 2.2)
        _obj(coll, M, "fuel_drive_oring", sp["oring"], bm, "rubber", RHO_RB)
        pn, d, Lb, ws = sp["bolt"]
        for b, c in flange_bc(key):
            base = F.P(T_FL, b, c)
            if ws:
                bm = bmesh.new(); FST.ring_washer(bm, base, X, d / 2000.0 + 0.0005, d / 1000.0, ws[1] / 1000.0)
                _obj(coll, M, "fuel_drive_washer_fl", ws[0], bm, "zinc", RHO_ST)
                base = base + X * (ws[1] / 1000.0)
            bm = bmesh.new(); FST.bolt(bm, base, X, d / 1000.0, Lb / 1000.0)
            _obj(coll, M, "fuel_drive_bolt", pn, bm, "zinc", RHO_ST)
        p_oil = F.P(L * sp["k_oil"], 0.0, sp["r_tube"] + 12.0)
        bm = bmesh.new(); FST.ring_washer(bm, p_oil, Vector((0, 0, 1)), 0.0045, 0.008, 0.0015)
        _obj(coll, M, "fuel_drive_seal_washer", "07005-00612", bm, "bronze", 8800.0)
        bm = bmesh.new(); FST.bolt(bm, p_oil + Vector((0, 0, 0.0015)), Vector((0, 0, 1)), 0.008, 0.014)
        _obj(coll, M, "fuel_drive_oil_bolt", "6219-71-3170", bm, "zinc", RHO_ST)
        # ---- насос: корпус, муфта на валу насоса, гайка, 6 болтов с шайбами
        HW._fig(FIG_P[key])
        HPI.build(coll, M, key, F, L, sp["rot"])                                 # насос в сборе с внутренними деталями
        HW._fig(FIG_P[key])
        bm = bmesh.new(); _rev(bm, F.P(0), X, [(6.65, L - 40.0), (16.8, L - 40.0), (16.8, L - 19.0), (8.5, L - 19.0)], 40, True)   # муфта на конусе вала насоса
        _obj(coll, M, "fuel_pump_coupling", "6219-71-3140", bm, "steel", RHO_ST)
        bm = bmesh.new(); FST.nut(bm, F.P(L - 41.0), -X, 0.012, 0.008)
        _obj(coll, M, "fuel_pump_nut", "6219-71-3150", bm, "zinc", RHO_ST)
        for b, c in HPI.pump_bolts_bc(sp["rot"]):
            base = F.P(L + 12.0, b, c)
            bm = bmesh.new(); FST.ring_washer(bm, base, X, 0.0055, 0.010, 0.002)
            _obj(coll, M, "fuel_pump_washer", "01643-31032", bm, "zinc", RHO_ST)
            bm = bmesh.new(); FST.bolt(bm, base + X * 0.002, X, 0.010, 0.035 if key == "fh" else 0.030)
            _obj(coll, M, "fuel_pump_bolt", "01010-81035" if key == "fh" else "(в сборе насоса L.H.)", bm, "zinc", RHO_ST)
    if os.environ.get("FUEL_SUPPLY_TUBES", "1") == "1":
        build_supply_tubes(coll, M)
    return coll


EYE_T, EYE_RO = 13.0, 11.0                    # ухо банджо трубки: толщина 13, наружный R 11 (между шайбами 1,5)


def pump_eyes(key):
    """Места ушей трубок A4110 на насосе (Blender): {имя: (центр, ось наружу от грани, R отверстия)} — клапан 27, клапан перелива
    подкачивающего насоса, винты-банджо 29 / 31 (hd785_fuelpump_in, рис. 76)."""
    sp = SPEC[key]; P = HPI.PF(Frame(key), sp["L"], sp["rot"])
    return {"valve27": (P.p(100.0, -44.0, 112.0), -P.V, 6.2), "feed_valve": (P.p(136.0, -40.0, 80.0), -P.V, 6.2),
            "screw29": (P.p(30.0, 44.0, 112.0), P.V, 5.2), "screw31": (P.p(100.0, 44.0, 112.0), P.V, 5.2), "U": P.U, "W": P.W}


def delivery_tips(key):
    """Концы штуцеров нагнетательных клапанов насоса (Blender) и направление их оси."""
    sp = SPEC[key]; P = HPI.PF(Frame(key), sp["L"], sp["rot"])
    d = [HPI.delivery(P, k) for k in range(2)]
    return [x[2] for x in d], d[0][1]


# Трассы трубок насос → рейка (20.12.2026, указание заказчика: «прижать компактнее к ДВС с двух сторон»). Машинные м.
# Было: справа — наружу до z −0,60 и наискось через зону фильтра масла, слева — вдоль борта на z 0,48…0,49 (на 0,13 м снаружи рейки).
# R.H.: от штуцеров вниз между корпусом насоса (z ≥ −0,532) и патронами фильтра (внутренний край z −0,589) — дорожка z −0,566,
#       за подкачивающим насосом (x > −0,323) внутрь под коллектором (низ y 0,314) на z −0,430 — снаружи спусков трубок форсунок
#       (z ≤ −0,410), вдоль блока к рейке. Две трубки одна над другой (y 0,272 / 0,286).
# L.H.: от штуцеров назад над держателями клапанов (y ≤ 0,204, z ≤ 0,461) на z 0,482 / 0,470, за корпусом насоса (x > −0,433)
#       внутрь на z 0,425 — под дорожкой трубок форсунок (низ y 0,234), y 0,212 / 0,224.
# Места — ОЦЕНКА по замерам модели (рис. A4050-002004 даёт состав, не трассу); хомуты поз. 3–37 не построены.
SUP = {"fh": {"y": (0.272, 0.286), "zo": (-0.566, -0.566), "xi": -0.290, "zl": -0.430},
       "fl": {"y": (0.212, 0.224), "zo": (0.482, 0.470), "xi": -0.400, "zl": 0.425}}
SUP_R, SUP_NUT = 0.004, (0.0127, 0.016)       # трубка Ø8 × 2; накидная гайка S 12,7, высота 16 (18 на рейке)


def supply_path(key, k):
    """Ломаная трубки k (0 — передний штуцер насоса → передний штуцер рейки) в координатах Blender, концы — на торцах штуцеров."""
    import hd785_fuel_hp as HFU
    s = SPEC[key]["s"]; tips, ax = delivery_tips(key); t = tips[k]; top = HFU.rail_inlets(s)[k]
    bl = lambda x, y, z: HF._bl(Vector((x, y, z)))
    sp = SUP[key]; y = sp["y"][k]; zo = sp["zo"][k]; xi, zl = sp["xi"], sp["zl"]
    p1 = t + ax * 0.010                                                     # прямой участок за гайкой
    x1 = p1.x
    head = [t, p1, bl(x1 + (0.0 if key == "fh" else 0.030), y, zo), bl(xi, y, zo), bl(xi + 0.030, y, zl)]
    if key == "fh":      # справа над дорожкой трубок форсунок (y 0,237, z −0,367…−0,407) на своей высоте, затем вертикально к штуцеру
        tail = [bl(top.x - 0.030, y, zl), bl(top.x, y, top.z), bl(top.x, top.y + 0.001, top.z)]
    else:                # слева дорожка ниже трубок форсунок (верх трубки 0,228 < 0,234) — косой спуск к штуцеру
        tail = [bl(top.x - 0.030, y, zl), bl(top.x, y, top.z + s * 0.025), bl(top.x, top.y + 0.012, top.z), bl(top.x, top.y + 0.001, top.z)]
    return head + tail, ax, top


def build_supply_tubes(coll, M):
    """Трубки высокого давления насос → рейка (рис. A4050-002004 поз. 1, 2): по две на сторону, трассы — supply_path."""
    import hd785_turbo_oil as HTO
    HW._fig(FIG_S)
    for key, pn in (("fh", "6219-71-5121"), ("fl", "6219-71-5141")):
        for k in range(2):
            pts, ax, top = supply_path(key, k); t = pts[0]
            bm = bmesh.new()
            _pipe(bm, HTO._round(pts, 0.022, 6), SUP_R, 0.002)
            FST.hex_body(bm, t - ax * 0.010, ax, SUP_NUT[0], SUP_NUT[1], bore=0.0072)            # накидные гайки на штуцере насоса и рейки
            FST.hex_body(bm, top - Vector((0, 0.012, 0)), Vector((0, 1, 0)), SUP_NUT[0], 0.018, bore=0.0072, conv=HF._bl)
            _obj(coll, M, "fuel_supply_tube", pn, bm, "steel", RHO_ST)
    return coll


def draw_spec(side=-1):
    """Монтажный лист трубок насос → рейка (qa/install_drawing_m.py): поле трубок и гаек в машинных мм; справа соседом
    строится фильтр масла (его ещё нет в сцене)."""
    import hd785_turbo_oil as HTO
    key = "fh" if side < 0 else "fl"
    mm = lambda b: np.array([b.x, b.z, -b.y]) * 1000.0
    caps = []
    for k in range(2):
        pts, ax, top = supply_path(key, k)
        R = [mm(p) for p in HTO._round(pts, 0.022, 6)]
        caps += [(a, b, SUP_R * 1000.0) for a, b in zip(R[:-1], R[1:])]
        ta = np.array([ax.x, ax.z, -ax.y])
        caps.append((mm(pts[0]) - ta * 10.0, mm(pts[0]) + ta * 6.0, 7.3))
        caps.append((mm(top) - np.array([0, 12.0, 0]), mm(top) + np.array([0, 6.0, 0]), 7.3))

    def env(P):
        return np.min([SD.capsule(P, a, b, r) for a, b, r in caps], 0)
    zone = ((-580.0, 420.0), (130.0, 420.0), (-640.0, -300.0)) if side < 0 else ((-580.0, 420.0), (100.0, 300.0), (300.0, 540.0))
    return {"title": "Трубки насос → рейка %s (A4050-002004 поз. %s) — %s борт" % ("6219-71-5121" if side < 0 else "6219-71-5141",
                                                                                 "1" if side < 0 else "2", "ПРАВЫЙ" if side < 0 else "ЛЕВЫЙ"),
            "zone": zone, "env": env, "x_sec": -300.0 if side < 0 else -410.0, "front_right": True,
            "self": ("fuel_supply_tube",),
            "self_lines": [("трубка %d" % (k + 1), [tuple(mm(p)) for p in HTO._round(supply_path(key, k)[0], 0.022, 6)], SUP_R * 1000.0) for k in range(2)],
            "contacts": {"fuel_pump_delivery": "гайка на штуцере насоса", "fuel_pump_oring_delivery": "гайка на штуцере насоса",
                         "fuel_rail": "гайка на штуцере рейки"},
            "extra": [("hd785_oilfilter", "build")] if side < 0 else []}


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
