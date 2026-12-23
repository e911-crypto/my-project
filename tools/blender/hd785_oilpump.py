"""Масляный насос 6219-51-1000 и перепускной клапан 6219-51-2700 — каталог A3010-001001 «Engine Oil Pump» (рис. 66).

Таблица размеров: docs/measure/oil_pump_6219-51-1000.md (строки [Т…] в комментариях ниже).
Форма корпуса 1 — визуальная оболочка по 10 фото Komatsu 6219-51-1000_01…10 (калибровка камер, IoU 0,87…0,93),
файл data/oilpump_6219-51-1000_hull.npz (воксели 2 мм, система насоса u, v, w в мм). Точные поверхности (расточки, торцы,
отверстия) режутся в поле расстояний: сетки из поля — без булевых операций (правило CLAUDE.md).

Система насоса [Т1]: начало на оси ведущего вала в задней плоскости крышки 8; w — по оси к шестерне 5 (вперёд по двигателю),
u — к всасывающему фланцу, v — вверх на виде 05. Установка на двигатель [Т40…Т44] — ОЦЕНКА (см. таблицу):
X = XC − w, Y = YD + (−u cos α + v sin α), Z = ZD + (u sin α + v cos α) (Blender, м).

Состав (рис. 66): 1 корпус и 2 втулка (PML150-08400), 3 шестерня и 4 вал ведущие (PML154-09500), 5 шестерня привода PML124-06600,
6 шестерни и 7 втулки ведомые ×2 (PML156-07700), 8 крышка, 9 втулка, 10 оси ×2, 11 кольцо (PML152-07400), 12 болты PMMF140227 ×5,
13 болты 01437-01245 ×2, 14 болт 01437-01280, 15 кольцо 07000-E3050; клапан 6219-51-2700: 16 корпус, 17 пробка 6219-51-2740,
18 клапан 6219-51-2730, 19 пружина 6219-51-2750, 20 прокладка 6215-51-1780, 21 болты 01437-01030 ×2, 22 болт 01437-01060.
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
import hd785_block as HB  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_geartrain as HG  # noqa: E402

FIG = "A3010-001001"
RHO_CI, RHO_ST, RHO_BR, RHO_RB = 7200.0, 7850.0, 8800.0, 1150.0
HULL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "oilpump_6219-51-1000_hull.npz")

# ---------------- установка на двигатель [Т40…Т44] (ОЦЕНКА: фото двигателя в сборе нет) ----------------
KS = 3.75 / 4.0                                # масштаб литья: шестерня 5 z 27 — модуль 3,75 вместо 4 (все размеры с фото были отложены от m 4)
D_REC = 0.004                                  # выточка торца блока под ушки насоса (ОЦЕНКА: торец вала должен не доставать до передней крышки; отверстия ушек сходятся ±8 мм)
XC = HG.X_GK + 0.001 + D_REC + 0.010 * KS              # начало системы насоса: опорные торцы ушек (w 10) — на торце блока
AL = math.radians(-70.0)                       # поворот насоса: отверстия ушек по рис. 66 и 81 (z; y): C (−206;−175), B (−229;−29), A (−149;−34), ±6 мм
YD, ZD = -HG.opump_c()[1], HG.opump_c()[0]     # ось привода — от правой большой промежуточной (hd785_geartrain)
CA, SA = math.cos(AL), math.sin(AL)
O = np.array([XC, YD, ZD])
E = np.array([[0.0, -CA, SA], [0.0, SA, CA], [-1.0, 0.0, 0.0]]).T      # столбцы: оси u, v, w в Blender

# ---------------- размеры [Т…], мм ----------------
Z_G, M_G = 12, 4.0                             # [Т10] z12, m 4,0 × KS 0,9375 = 3,75 (как шестерни двигателя); фото 03: край корпуса 82,5 = 48 + 28,6 + стенка 6; было m 4,4 — камера без стенки, головка болта B в шестерне
RP = Z_G * M_G / 2                             # 24
W_CH0, W_CH1 = 14.0, 64.5                      # [Т11] камера шестерён: стык крышка/корпус — передняя стенка
W_G0, W_G1 = 14.25, 64.25                      # [Т12] торцы шестерён (зазор 0,25)
R_CH = 28.6                                    # [Т13] расточка камеры (вершина зуба 28,0)
ANG_D = (17.0, 181.0)                          # [Т14] ведомые: углы по торцам осей на фото 01 (Pd1, Pd2)
GC = [(0.0, 0.0)] + [(2 * RP * math.cos(math.radians(a)), 2 * RP * math.sin(math.radians(a))) for a in ANG_D]
R_SH4, R_SH10 = 14.0, 11.0                     # [Т15] ведущий вал Ø28, оси Ø22 (ОЦЕНКА)
R_BU = 17.0                                    # [Т16] наружный радиус втулок 2, 9; втулки 7 — внутри шестерён: R 11…14
W_SH4 = (-3.0, 120.0)                          # [Т17] ведущий вал: торец в камере выхода — торец ступицы шестерни 5
W_SH10N = 67.0                                 # конец оси 10 под ободом промежуточной (корпус там кончается на w 69,5), ОЦЕНКА
W_SH10 = (3.0, 79.0)                           # [Т18] оси 10: запрессованы в крышку (w 3…14), конец в глухом отверстии корпуса
W_BU2, W_BU9 = (66.0, 88.0), (0.5, 13.5)       # [Т19] втулки 2 (корпус) и 9 (крышка)
W_FRONT = 89.0                                 # [Т20] передний торец корпуса
G5_N, G5_M = HG.N_OP, 4.0                           # [Т21] шестерня 5: z27, Ø116 по вершинам
W_G5 = (89.5, 110.5, 120.0)                    # [Т22] венец 89,5…110,5, ступица до 120 (торец вала)
R_HUB5 = 24.0                                  # [Т23] ступица шестерни 5 (ОЦЕНКА)
LUGS = {"A": (-68.0, 71.5), "B": (-93.5, -8.3), "C": (62.9, -39.4)}    # [Т30] ушки крепления
W_LUG0, W_LUG_AB, W_LUG_C = 10.0, 38.0, 78.0  # [Т31] опорные торцы ушек; передние торцы A/B; площадка головки C
R_LUG, R_LUG_H = 14.0, 6.75                    # [Т32] ушко Ø28, отверстие Ø13,5 под M12
CB = [(6.8, 56.6), (102.0, 21.5), (-76.5, 25.5), (37.4, -30.3), (-23.8, -42.3)]   # [Т33] болты 12 крышки (№3 отодвинут на 3,2 мм от оси ведомой 2: стенка 3 мм до камеры, ОЦЕНКА)
R_CB_H, R_CB_T, CB_DEPTH = 5.5, 4.25, 20.0     # отверстие Ø11 в крышке, Ø8,5 под резьбу M10 в корпусе, глубина
PORT = (172.0, 30.0)                           # [Т34] всасывающий фланец: центр, Ø80
R_PORT, W_PORT = 40.0, 5.8                     # [Т35] плоскость фланца w 5,8
EARS = [(207.0, 92.0), (146.0, -26.7)]         # [Т36] резьбовые отверстия фланца (M12, рис. 54)
R_BOSS, W_BOSS = 33.25 / KS, -33.0                  # [Т37] выходной прилив крышки Ø66,5, торец w −33 (фото −36 ±2; −33 — зазор 0,5 до шайбы болта крышки №1, ОЦЕНКА)
R_RING_O, R_RING_I, W_RING = 27.75 / KS, 22.0 / KS, (-33.0, -6.0)     # [Т38] кольцо 11: Ø55,5/Ø44, заподлицо с торцом прилива (фото 09), длина 30 — ОЦЕНКА
W_OR = -29.0                                   # [Т39] кольцо 07000-E3050 в канавке кольца 11
WALL = 8.0                                     # стенка литья у полостей (ОЦЕНКА)


def L2W(p):
    """Точка насоса (u, v, w) в метрах → Blender."""
    return Vector(O + E @ (np.asarray(p, float) * KS))


def L2W0(p):
    """То же без масштаба KS — для стандартного крепежа (точка уже умножена на KS)."""
    return Vector(O + E @ np.asarray(p, float))


def mm(*a):
    return np.array(a, float) / 1000.0


def to_machine(u, v):
    """Центр (u, v) мм → машинные (y, z) для фаз зацепления (hd785_geartrain._phase)."""
    p = L2W(mm(u, v, 0.0))
    return (p.z, -p.y)


def _mark(o, tag, pn, mass=None):
    return HW._mark(o, tag, pn, o["mass"] if mass is None else mass)


def _obj(coll, M, tag, pn, bm, mat, rho):
    o = HF._obj(coll, M, tag, bm, mat, rho, True)
    return HW._mark(o, tag, pn, o["mass"])


def _rev(bm, c, a, prof, seg=48):
    """Тело вращения в системе насоса: профиль [(r, t)] в метрах вокруг оси через c вдоль a."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    rings = []
    for r, t in prof:
        rr = max(r, 1e-4)
        rings.append([bm.verts.new(L2W(c + a * t + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * rr)) for k in range(seg)])
    for A, B in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _ring_body(bm, c, a, ri, ro, t0, t1, ch=0.0004, seg=64):
    """Полое тело вращения (кольцо) с фасками: собирается как замкнутая труба."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    prof = [(ri + ch, t0), (ro - ch, t0), (ro, t0 + ch), (ro, t1 - ch), (ro - ch, t1), (ri + ch, t1), (ri, t1 - ch), (ri, t0 + ch)]
    rings = [[bm.verts.new(L2W(c + a * t + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)) for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


# ======================= поле визуальной оболочки =======================
_HULL = {}


def hull_field(P):
    """Знаковое расстояние до оболочки по фото (м); P — локальные точки (м). Оболочка вырезана по силуэтам,
    расширенным на 6 пкс (≈ 2 мм) — поэтому поле смещено внутрь на 1,5 мм [Т2]."""
    from scipy import ndimage as nd
    if "sd" not in _HULL:
        d = np.load(HULL)
        sh = tuple(int(x) for x in d["shape"]); st = float(d["step"]); lo = d["lo"].astype(float)
        occ = np.unpackbits(d["bits"])[:int(np.prod(sh))].reshape(sh).astype(bool)
        occ = np.pad(occ, 6)
        lo = lo - 6 * st
        sd = np.where(occ, -(nd.distance_transform_edt(occ) - 0.5), nd.distance_transform_edt(~occ) - 0.5) * st
        sig = float(os.environ.get("OP_HULL_SIGMA", "3.0"))
        sm = nd.gaussian_filter(sd, sig)
        if os.environ.get("OP_HULL_COMP", "1") == "1":
            # сглаживание сжимает выпуклые места: смещение уровня так, чтобы объём оболочки остался прежним [Т2]
            n0 = int(occ.sum()); lo_o, hi_o = -3.0 * st, 3.0 * st
            for _ in range(30):
                mid = 0.5 * (lo_o + hi_o)
                if int((sm < mid).sum()) < n0:
                    lo_o = mid
                else:
                    hi_o = mid
            sm = sm - 0.5 * (lo_o + hi_o)
        _HULL.update(sd=sm, lo=lo, st=st)
    idx = ((P * 1000.0 - _HULL["lo"]) / _HULL["st"]).T
    return nd.map_coordinates(_HULL["sd"], idx, order=int(os.environ.get("OP_HULL_ORDER", "3")), mode="nearest") / 1000.0 + 0.0015


def _circ(P, c, R):
    return np.hypot(P[:, 0] - c[0] / 1000, P[:, 1] - c[1] / 1000) - R / 1000


def _wslab(P, w0, w1):
    return np.maximum(w0 / 1000 - P[:, 2], P[:, 2] - w1 / 1000)


def _ext(d2, P, w0, w1, r=0.0):
    return SD.extrude(d2, P[:, 2], w0 / 1000, w1 / 1000, r / 1000)


def _cyl_w(P, c, R, w0, w1, r=0.0):
    return SD.cyl(P, (c[0] / 1000, c[1] / 1000, 0), 2, R / 1000, w0 / 1000, w1 / 1000, r / 1000)


def chamber2d(P, grow=0.0):
    return np.min([_circ(P, c, R_CH + grow) for c in GC], 0)


def cover2d(P):
    """Контур крышки 8 и стыка корпуса [Т24]: оболочка окружностей вокруг шестерён (стенка 7 мм) и бобышек болтов R 9,5."""
    poly = SD.hull_circles([(c[0], c[1], R_CH + 7.0) for c in GC] + [(b[0], b[1], 9.5) for b in CB], 24)
    d = SD.poly2d(P[:, :2] * 1000.0, poly) / 1000.0
    ch = chamber2d(P, 4.0)                                         # камера шестерён + поясок уплотнения 4 мм всегда под крышкой
    for c in LUGS.values():                                       # вырез под ушки: опорный торец ушка не перекрывается крышкой
        d = np.maximum(d, np.minimum(-_circ(P, c, R_LUG + 4.0), ch))
    return d


W_IDL = 69.5                                   # передний торец корпуса у ушек A, B — на ≈16 мм ниже торца у шестерни 5 (фото 10): там проходит обод большой промежуточной


def _idler_cut(P):
    """Место обода большой промежуточной (R 144,4 + 2,6 мм) перед стенкой корпуса w 69,5."""
    q = np.linalg.inv(E * KS) @ (np.array([XC, -HG.idler_c(-1)[1], HG.idler_c(-1)[0]]) - O)
    return np.maximum(np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]) - 0.147 / KS, W_IDL / 1000.0 - P[:, 2])


def case_solid(P, H=None):
    """Тело корпуса 1 без полостей (для огибающей и для case_field)."""
    w = P[:, 2]
    H = hull_field(P) if H is None else H
    C2 = cover2d(P)
    F = H.copy()
    F = np.maximum(F, np.maximum(W_CH0 / 1000 - w, w - W_FRONT / 1000))
    F = SD.smin(F, _ext(C2, P, W_CH0, W_CH1 + 6.0, 2.0), 0.004)            # стенка камеры не тоньше 9 мм (только по длине камеры)
    F = SD.smin(F, _cyl_w(P, GC[0], R_BU + 9.0, W_CH1 - 4, W_FRONT, 1.5), 0.004)        # прилив втулки 2 до переднего торца
    for c in GC[1:]:
        F = SD.smin(F, _cyl_w(P, c, R_SH10 + 6.5, W_CH1 - 4, W_SH10[1] + 5, 1.5), 0.004)  # приливы глухих отверстий осей
    for k, c in LUGS.items():                                    # ушки: опорный торец w 12 [Т31]
        F = SD.smin(F, _cyl_w(P, c, R_LUG, W_LUG0, W_LUG_AB if k != "C" else W_LUG_C, 1.0), 0.003)
    F = np.maximum(F, -np.maximum(C2 - 0.0005, w - W_CH0 / 1000))      # ушко B над камерой: ниже стыка w 14 там крышка
    fl = SD.poly2d(P[:, :2] * 1000.0, SD.hull_circles([(PORT[0], PORT[1], R_PORT + 8.0)] + [(e[0], e[1], 11.0) for e in EARS], 32)) / 1000.0
    F = SD.smin(F, _ext(fl, P, W_PORT, W_PORT + 10.0, 1.5), 0.004)          # плоская плита фланца всасывания 10 мм [Т35]
    F = np.maximum(F, w - W_FRONT / 1000)                                  # сглаживание SD.smin выпучивало торец на 1 мм — венец шестерни 5 тёр корпус (23.12.2026)
    return np.maximum(F, -_idler_cut(P))


def _wsh(c):
    """Конец оси 10 (w, мм) у ведомой шестерни с центром c."""
    q = np.linalg.inv(E * KS) @ (np.array([XC, -HG.idler_c(-1)[1], HG.idler_c(-1)[0]]) - O) * 1e3
    return W_SH10N if math.hypot(c[0] - q[0], c[1] - q[1]) < 147.0 / KS + R_SH10 + 6.5 else W_SH10[1]


def case_field(P):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]
    H = hull_field(P)
    F = case_solid(P, H)
    # ---- полости и расточки (вычитанием в поле)
    cav = []
    cav.append(_ext(chamber2d(P), P, W_CH0 - 1, W_CH1))                            # камера шестерён [Т11, Т13]
    cav.append(_cyl_w(P, GC[0], R_BU, W_CH1 - 1, W_FRONT + 1))                     # расточка втулки 2
    for c in GC[1:]:
        cav.append(_cyl_w(P, c, R_SH10 + 0.3, W_CH1 - 1, _wsh(c) + 0.7))          # глухие отверстия осей 10
    for k, c in LUGS.items():
        cav.append(_cyl_w(P, c, R_LUG_H, W_LUG0 - 1, W_FRONT + 2))
    cav.append(_cyl_w(P, LUGS["C"], 12.0, W_LUG_C, W_FRONT + 2))                   # цековка под головку болта 14
    wall_keep = _ext(chamber2d(P, 7.0), P, 0, W_FRONT)                             # стенка камеры шестерён не трогается
    for k in ("A", "B"):                                                           # колодцы под головки болтов 13 (литьё, фото 06)
        cav.append(np.maximum(_cyl_w(P, LUGS[k], 13.0, W_LUG_AB, W_FRONT + 30, 1.5), -wall_keep))
    for b in CB:
        cav.append(_cyl_w(P, b, R_CB_T, W_CH0 - 1, W_CH0 + CB_DEPTH))              # резьба M10 болтов крышки
    for e in EARS:
        cav.append(_cyl_w(P, e, 5.1 / KS, W_PORT - 1, W_PORT + 27))               # резьба M12 фланца трубы: болты 01010-81235 (рис. 54)
    inner = H + WALL / 1000                                           # отступ стенки литья от наружной поверхности
    keep = [_cyl_w(P, GC[0], R_BU + 5, 0, 200), *[_cyl_w(P, c, R_SH10 + 5.3, 0, 200) for c in GC[1:]],
            *[_cyl_w(P, c, R_LUG_H + 5, 0, 200) for c in LUGS.values()], *[_cyl_w(P, b, R_CB_T + 5, 0, W_CH0 + CB_DEPTH + 5) for b in CB],     # бобышки резьбы — по глубине, не колонной
            *[_cyl_w(P, e, 5.1 / KS + 5, 0, 200) for e in EARS], _cyl_w(P, LUGS["C"], 17.0, 0, 200), *[_cyl_w(P, LUGS[k], 13.0 + 5.0, 0, 200) for k in ("A", "B")],
            _ext(chamber2d(P, 6.0), P, 0, W_CH1 + 5.5)]
    keep = np.min(keep, 0)
    # всасывание (ОЦЕНКА, разреза нет): купол над шестернями + плита в передней стенке + окна к впадинам на стороне выхода зубьев из зацепления
    dome = np.maximum(inner, np.maximum(_wslab(P, 20, 81), 0.034 - v))
    arm = np.maximum(inner, _wslab(P, 22, 81)); arm = np.maximum(arm, 0.085 - u)
    # плита всасывания в передней стенке — только там, где она ведёт к окнам: верх (v > 18) и коридор u −36…−22 к окну ведомой 2
    # между колонной втулки 2 (R 22) и колонной оси 10 (R 16,3) — без кольца вокруг бобышек (ОЦЕНКА, разреза нет)
    foot = np.minimum(0.018 - v, np.maximum(np.maximum(-0.036 - u, u + 0.022), (CUSP_S[1][1] - 8.0) / 1000 - v))
    plen = np.maximum(np.maximum(inner, _wslab(P, 70, 81)), foot)
    suc = np.maximum(np.min([dome, arm, plen], 0), -keep)
    suc = np.minimum(suc, _cyl_w(P, PORT, R_PORT, W_PORT - 1, W_PORT + 11))      # отверстие фланца Ø80 сквозь плиту
    suc = np.minimum(suc, np.maximum(_cyl_w(P, PORT, R_PORT, W_PORT + 10, 40), H + 0.005))   # дальше — не ближе 5 мм к наружной стенке
    for cu in CUSP_S:
        suc = np.minimum(suc, _cyl_w(P, cu, 8.0, W_CH1 - 0.5, 72))                # окна плиты → камера (от потолка камеры: не подрезать перемычку между лунками)
    cav.append(suc)
    return np.maximum(F, -np.min(cav, 0))


def _cusps():
    """Точки пересечения окружностей камеры между ведущей и ведомыми: (впадина выше/ниже по ходу вращения)."""
    out = []
    for c in GC[1:]:
        mx, my = c[0] / 2, c[1] / 2; d = math.hypot(c[0], c[1]) / 2; h = math.sqrt(R_CH ** 2 - d ** 2)
        nx, ny = -c[1] / (2 * d), c[0] / (2 * d)
        out.append(((mx + h * nx, my + h * ny), (mx - h * nx, my - h * ny)))
    return out


# Направление: коленвал по часовой (вид спереди) → шестерня 5 и ведущая 3 против часовой в (u, v) [Т25].
# У ведущей против часовой зуб в зацеплении с ведомой под углом φ движется по (−sin φ, cos φ): впадина «впереди» по ходу — всасывание.
_C = _cusps()
CUSP_S = [_C[0][0], _C[1][0]]          # всасывание: ведомая 1 — верхняя впадина, ведомая 2 — нижняя (φ 181°: левая нормаль вниз)
CUSP_D = [_C[0][1], _C[1][1]]          # нагнетание


def cover_solid(P):
    F = _ext(cover2d(P), P, 0.0, W_CH0, 2.0)
    return SD.smin(F, _cyl_w(P, GC[0], R_BOSS, W_BOSS, 1.0, 1.5), 0.005)          # выходной прилив [Т37]


def cover_field(P):
    w = P[:, 2]
    F = cover_solid(P)
    cav = [_cyl_w(P, GC[0], R_BU, -1.0, W_CH0 + 1)]                                # втулка 9
    for c in GC[1:]:
        cav.append(_cyl_w(P, c, R_SH10, W_SH10[0], W_CH0 + 1))                     # посадка осей 10
    cav.append(_cyl_w(P, GC[0], R_RING_O, W_BOSS - 1, W_RING[1]))                  # гнездо кольца 11
    cav.append(_cyl_w(P, GC[0], 26.0, W_RING[1] - 0.5, -1.0))                      # камера выхода
    for b in CB:
        cav.append(_cyl_w(P, b, R_CB_H, -1, W_CH0 + 1))
    # нагнетание: карман на торце камеры от впадины к оси, серповидные окна r 19…25 в камеру выхода (ОЦЕНКА)
    ang = np.arctan2(P[:, 1], P[:, 0]); rr = np.hypot(P[:, 0], P[:, 1])
    for cu in CUSP_D:
        a0 = math.atan2(cu[1], cu[0])
        da = np.abs(np.angle(np.exp(1j * (ang - a0))))
        cres = np.maximum(np.maximum(0.019 - rr, rr - 0.025), (da - math.radians(35)) * 0.022)
        cav.append(np.maximum(cres, _wslab(P, -2, 10.5)))
        k = 21.0 / math.hypot(*cu)
        cav.append(np.maximum(SD.capsule(np.c_[P[:, :2], np.zeros(len(P))], mm(*cu, 0), mm(cu[0] * k, cu[1] * k, 0), 0.0055), _wslab(P, 10, W_CH0 + 1)))
    return np.maximum(F, -np.min(cav, 0))


# ======================= огибающие для вырезов в соседних деталях =======================
ENV_LO, ENV_HI = (-125, -90, -40), (245, 160, 132)          # габарит насоса в сборе в системе (u, v, w), мм


def env_field(P, c_mm=3.0, w_min=-1e3):
    """Огибающая насоса в сборе: корпус, крышка с приливом, шестерня 5 со ступицей, головки болтов; раздвинута на c_mm.
    w_min отсекает часть со стороны блока (для деталей перед торцом блока)."""
    F = np.minimum(case_solid(P), cover_solid(P))
    F = np.minimum(F, _cyl_w(P, GC[0], G5_N * G5_M / 2 + G5_M, W_G5[0], W_G5[1]))         # венец шестерни 5 по вершинам
    F = np.minimum(F, _cyl_w(P, GC[0], R_HUB5, W_G5[0], W_G5[2]))
    for k, c in LUGS.items():
        w_h = W_LUG_AB if k != "C" else W_LUG_C
        F = np.minimum(F, _cyl_w(P, c, 12.0, w_h - 1, w_h + 10.0))                      # фланцевые головки 13, 14
    for b in CB:
        F = np.minimum(F, _cyl_w(P, b, 10.0, -9.5, 0.5))                                 # фланцевые головки 12 (со стороны блока)
    F = F - c_mm / 1000.0
    return np.maximum(F, w_min / 1000.0 - P[:, 2])


def block_cut_field(P):
    """Выточка в переднем торце блока: крышка 8 (w 0…10) с зазором 0,5 мм, головки болтов 12 (карманы Ø22 на 10 мм),
    посадочная расточка прилива Ø66,5 по посадке до торца прилива w −33 [Т40, Т37], фланец всасывания (w 5,8…10,5) [Т35]."""
    F = _ext(cover2d(P), P, -0.5, 10.5, 0.0) - 0.0024
    seat = np.min([_cyl_w(P, c, R_LUG + 5.0, -60.0, W_LUG0) for c in LUGS.values()], 0)          # опорные площадки ушек w 10
    F = np.minimum(F, np.maximum(np.maximum(case_solid(P) - 0.002, np.maximum(P[:, 2] - 0.0105 - D_REC / KS, -0.0005 - P[:, 2])), -seat))   # фланец всасывания (w 5,8…) в выточке [Т35]
    F = np.minimum(F, _cyl_w(P, GC[0], R_BOSS, W_BOSS, 0.5))
    for b in CB:
        F = np.minimum(F, _cyl_w(P, b, 11.0, -10.0, 0.5))
    return F


_ENV = {}


def env_bm(kind="outer", c_mm=3.0, w_min=-1e3, step=2.0):
    """Сетка огибающей (Blender) для булевых вырезов в соседних деталях; kind: "outer" — насос в сборе, "block" — выточка блока.
    Поле считается один раз на набор параметров (кэш вершин и граней)."""
    key = (kind, c_mm, w_min, step)
    if key not in _ENV:
        G = _grid(ENV_LO, ENV_HI, step)
        F = env_field(G.P, c_mm, w_min) if kind == "outer" else block_cut_field(G.P)
        bm = G.mesh(F)
        _ENV[key] = ([tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    V, Fc = _ENV[key]
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in Fc:
        bm.faces.new([vs[i] for i in f])
    return bm


def section_box(y0, y1, c_mm=3.0):
    """Габарит сечения огибающей в слое машинной высоты y0…y1: (x0, x1, z0, z1) в машинных координатах."""
    bm = env_bm("outer", c_mm)
    P = np.array([tuple(v.co) for v in bm.verts]); bm.free()
    P = P[(P[:, 2] >= y0) & (P[:, 2] <= y1)]
    return float(P[:, 0].min()), float(P[:, 0].max()), float(-P[:, 1].max()), float(-P[:, 1].min())


def lug_tap_holes():
    """Резьбовые отверстия M12 в торце блока под болты 13, 14 (машинные координаты): (точка на торце, ось внутрь блока, r, глубина)."""
    out = []
    for k, c in LUGS.items():
        p = L2W(mm(*c, W_LUG0))
        out.append((Vector((p.x, p.z, -p.y)), Vector((1, 0, 0)), 0.0051, 0.026 if k != "C" else 0.030))
    return out


def _grid(lo, hi, step):
    return SD.Grid(O, E * KS, mm(*lo), mm(*hi), step / 1000.0)


def _sdf_part(coll, M, tag, pn, field, lo, hi, step, mat, rho):
    G = _grid(lo, hi, step)
    bm = G.mesh(field(G.P))
    return _obj(coll, M, tag, pn, bm, mat, rho)


# ======================= шестерни, валы, втулки =======================
def _gear(coll, M, tag, pn, N, m, c_uv, ph, w0, w1, r_in):
    cy_m = to_machine(*c_uv)
    p = L2W(mm(c_uv[0], c_uv[1], 0))
    o = HW._ring_prism(coll, M, tag, pn, HW._gear_profile(N, N * m * KS / 2000.0, m * KS / 1000.0, phase=ph), HW._circle(r_in * KS / 1000.0, 64),
                       XC - w1 * KS / 1000.0, XC - w0 * KS / 1000.0, cy=p.y, cz=p.z, mat=M["steel"])
    return o


def phases():
    """Фазы зацепления: шестерня 5 — с шестернёй коленвала (фаза 0, центр 0); ведомые — с ведущей 3 (фаза 0)."""
    c5 = to_machine(*GC[0])
    ph5 = HG.phases()["op"]
    ph6 = [HG._phase(c5, Z_G, 0.0, to_machine(*c), Z_G) for c in GC[1:]]
    return ph5, ph6


def build_pump(coll, M):
    HW._fig(FIG)
    A = Vector((0, 0, 1))                       # ось w в системе насоса
    # ---- корпус 1, крышка 8 (поле расстояний)
    case = _sdf_part(coll, M, "oilpump_case", "PML150-08400", case_field, (-112, -76, 3), (232, 148, 92), 1.2, "steel_light", RHO_CI)
    cover = _sdf_part(coll, M, "oilpump_cover", "PML152-07400", cover_field, (-98, -58, -38), (116, 76, 16), 0.9, "steel_light", RHO_CI)
    # ---- шестерни
    ph5, ph6 = phases()
    _gear(coll, M, "oilpump_gear_drive", "PML154-09500", Z_G, M_G, GC[0], 0.0, W_G0, W_G1, R_SH4)
    for c, ph in zip(GC[1:], ph6):
        _gear(coll, M, "oilpump_gear_driven", "PML156-07700", Z_G, M_G, c, ph, W_G0, W_G1, R_SH4)
    xf, xb = (XC * 1e3 - W_G5[1] * KS, XC * 1e3 - W_G5[0] * KS); r4 = R_SH4 * KS
    g5 = _obj(coll, M, "oilpump_drive_gear", "PML124-06600", HG.HE.gear(G5_N, HG.HAND["op"], ph5, HG.XR, xf, xb, tuple(q * 1e3 for q in to_machine(*GC[0])),
              [(42.0, xf), (40.5, xf + 2.5), (24.0, xf + 2.5), (24.0, xf + 0.5), (r4 + 1.0, xf + 0.5), (r4, xf + 1.5), (r4, xb - 1.0), (r4 + 1.0, xb), (42.0, xb)]), "steel", RHO_ST)
    bm = bmesh.new()
    _ring_body(bm, mm(0, 0, 0), A, R_SH4 / 1000, R_HUB5 / 1000, W_G5[1] / 1000 - 0.0004, W_G5[2] / 1000, 0.0008)
    from hd785_block import _boolean, _vol
    _boolean(g5, bm, "UNION"); g5["mass"] = _vol(g5) * RHO_ST
    # ---- валы, втулки
    bm = bmesh.new()
    _rev(bm, mm(0, 0, 0), A, [(1e-4, W_SH4[0] / 1000), (R_SH4 / 1000 - 0.0008, W_SH4[0] / 1000), (R_SH4 / 1000, W_SH4[0] / 1000 + 0.0008),
                              (R_SH4 / 1000, W_SH4[1] / 1000 - 0.0008), (R_SH4 / 1000 - 0.0008, W_SH4[1] / 1000), (1e-4, W_SH4[1] / 1000)], 48)
    _obj(coll, M, "oilpump_shaft_drive", "PML154-09500", bm, "steel_light", RHO_ST)
    for c in GC[1:]:
        bm = bmesh.new()
        _rev(bm, mm(*c, 0), A, [(1e-4, W_SH10[0] / 1000), (R_SH10 / 1000 - 0.0006, W_SH10[0] / 1000), (R_SH10 / 1000, W_SH10[0] / 1000 + 0.0006),
                                (R_SH10 / 1000, _wsh(c) / 1000 - 0.0006), (R_SH10 / 1000 - 0.0006, _wsh(c) / 1000), (1e-4, _wsh(c) / 1000)], 40)
        _obj(coll, M, "oilpump_shaft_driven", "PML152-07400", bm, "steel_light", RHO_ST)
        bm = bmesh.new(); _ring_body(bm, mm(*c, 0), A, R_SH10 / 1000, R_SH4 / 1000, W_G0 / 1000, W_G1 / 1000, 0.0003)
        _obj(coll, M, "oilpump_bushing_driven", "PML156-07700", bm, "bronze", RHO_BR)
    for tag, pn, (w0, w1) in (("oilpump_bushing_case", "PML150-08400", W_BU2), ("oilpump_bushing_cover", "PML152-07400", W_BU9)):
        bm = bmesh.new(); _ring_body(bm, mm(0, 0, 0), A, R_SH4 / 1000, R_BU / 1000, w0 / 1000, w1 / 1000, 0.0003)
        _obj(coll, M, tag, pn, bm, "bronze", RHO_BR)
    # ---- кольцо 11 с канавкой, O-ring 15
    bm = bmesh.new()
    r0, r1 = R_RING_I / 1000, R_RING_O / 1000; t0, t1 = W_RING[0] / 1000, W_RING[1] / 1000; g0, g1, rg = (W_OR - 2.0) / 1000, (W_OR + 2.0) / 1000, 0.0248 / KS
    prof = [(r0 + 0.0005, t0), (r1 - 0.0008, t0), (r1, t0 + 0.0008), (r1, g0), (rg, g0), (rg, g1), (r1, g1), (r1, t1 - 0.0005), (r1 - 0.0005, t1),
            (r0 + 0.0005, t1), (r0, t1 - 0.0005), (r0, t0 + 0.0005)]
    _rev_closed(bm, mm(0, 0, 0), A, prof, 64)
    _obj(coll, M, "oilpump_ring", "PML152-07400", bm, "steel_light", RHO_ST)
    bm = bmesh.new()
    cs = 0.0016 / KS; Rc = rg + cs
    _rev_closed(bm, mm(0, 0, 0), A, [(Rc + cs * math.cos(2 * math.pi * i / 16), W_OR / 1000 + cs * math.sin(2 * math.pi * i / 16)) for i in range(16)], 48)
    _obj(coll, M, "oilpump_oring", "07000-E3050", bm, "rubber", RHO_RB)
    # ---- болты
    conv = L2W0
    for b in CB:                                                   # 12: M10 × 27 с фланцем, головкой к блоку (−w) [Т33]
        bm = bmesh.new(); FST.bolt(bm, mm(*b, 0) * KS - mm(0, 0, 1.5), Vector((0, 0, -1)), 0.010, 0.0285, conv=conv)
        _flange(bm, mm(*b, 0), Vector((0, 0, -1)), 0.010 / KS)
        _obj(coll, M, "oilpump_cover_bolt", "PMMF140227", bm, "steel", RHO_ST)
    for k, c in LUGS.items():                                     # 13: M12 × 45 (A, B), 14: M12 × 80 (C) — головкой вперёд [Т31]
        w_h, L, pn = (W_LUG_AB, 0.045, "01437-01245") if k != "C" else (W_LUG_C, 0.080, "01437-01280")
        bm = bmesh.new(); FST.bolt(bm, mm(*c, w_h) * KS + mm(0, 0, 1.8), Vector((0, 0, 1)), 0.012, L + 0.0018, conv=conv)
        _flange(bm, mm(*c, w_h), Vector((0, 0, 1)), 0.012 / KS)
        _obj(coll, M, "oilpump_bolt", pn, bm, "steel", RHO_ST)
    build_valve(coll, M)
    return case, cover


# ======================= клапан 6219-51-2700 (поз. 16…22) =======================
# Система клапана (a, b, c), мм [Т50]: a — по оси расточки от передней кромки коробки к пробке 17, b — поперёк (к оси двигателя),
# c — вниз от привалочной плоскости (c = 0 — плоскость прокладки 20 к низу блока).
# 23.12.2026: форма и место перестроены по рис. 66 и фото 2700_01…04 (было: сплошное «седло», болты почти в одну линию): корпус — открытая
# вверх коробка с тремя болтами треугольником под приливом блока R.H. у кармана насоса; масло идёт из выхода насоса прямо в коробку.
# Место: рис. 66 (k 0,715; болт 22 на x + z = −716), поперёк — между трубой всасывания и стенкой поддона, ±10 — ОЦЕНКА [Т58].
V_X, V_Z0, V_Y = -0.601, -0.165, HB.Y_BOT - 0.0008
OV = np.array([V_X, -V_Z0, V_Y])                                              # Blender: X = x, Y = −z, Z = y
EV = np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]]).T      # столбцы: a → назад, b → к оси двигателя (+z), c → вниз
VR_CYL, VA_CYL, VC_AX = 30.5, (82.0, 196.0), 33.0     # [Т51] цилиндр Ø61…63, ось на 33 мм ниже плоскости (фото 2700_01 с поправкой на наклон 33°; рис. 66 — 30…33)
V_EARS = [(16.0, 19.0), (90.5, 29.0)]                 # [Т53] болты 21 (M10 × 30): передний и задний углы со стороны коленвала (рис. 66, фото 04)
V_H3 = (69.0, -20.0, 46.0)                            # [Т53] болт 22 (M10 × 60) у стенки поддона, цековка Ø21 до c 46
VC_EAR = 17.0                                         # опорная плоскость болтов 21
V_PLAN = [(69.0, -20.0, 11.5), (90.5, 29.0, 14.0), (16.0, 19.0, 13.0), (9.0, -22.5, 9.0)]      # контур привалочной плоскости (окружности углов)
VC_TOP, VC_LOW = 64.0, 24.0                           # высота коробки у болта 22 и у ушек
VR_BORE, VA_BORE = 20.0, (100.0, 186.0)               # [Т54] расточка клапана Ø40
VR_THR, VA_THR = 24.0, (186.0, 196.0)                 # [Т54] резьба пробки M48 (ОЦЕНКА)
VR_SEAT = 14.4                                        # [Т55] проход из коробки к клапану по его носку Ø28
V_DRAIN = (150.0, 7.0)                                # [Т55] слив Ø14 вниз в поддон (открывается при ходе клапана > 30 мм)
V_PORT = (44.0, -11.0, 12.0)                          # проход масла из прилива блока в коробку (a, b, r)


def V2W(p):
    """Точка клапана (a, b, c) в метрах → Blender."""
    return Vector(OV + EV @ np.asarray(p, float))


def v_machine(a, b, c=0.0):
    p = V2W(mm(a, b, c)); return Vector((p.x, p.z, -p.y))


def _vbox(P, a0, a1, b0, b1, c0, c1, r=0.0):
    return SD.box(P, mm((a0 + a1) / 2, (b0 + b1) / 2, (c0 + c1) / 2), mm((a1 - a0) / 2, (b1 - b0) / 2, (c1 - c0) / 2), r / 1000)


def _vcyl(P, axis, c, R, h0, h1, r=0.0):
    cc = [0.0, 0.0, 0.0]; oth = [i for i in range(3) if i != axis]
    cc[oth[0]], cc[oth[1]] = c[0] / 1000, c[1] / 1000
    return SD.cyl(P, cc, axis, R / 1000, h0 / 1000, h1 / 1000, r / 1000)


def _vplan(P, g=0.0):
    """Поле контура привалочной плоскости (м), g — отступ внутрь, мм."""
    c = V_PLAN + [(98.0, -8.0, 9.0)]
    poly = HF._ccw(SD.hull_circles(c, 32)); return SD.poly2d(P[:, :2] * 1000.0, poly) / 1000.0 + g / 1000.0


def _vslope(P, g=0.0):
    """Скосы коробки (фото 01, 04): к переднему торцу и к ушкам; положительно — ниже (снаружи) скоса."""
    a, b, c = (P[:, k] * 1000.0 for k in range(3))
    f1 = (c - (VC_TOP - 0.68 * (57.0 - a))) / math.hypot(1, 0.68); f2 = (c - (VC_TOP - 1.35 * (b + 6.0))) / math.hypot(1, 1.35)
    return SD.smax(SD.smax(f1, f2, 4.0), c - VC_TOP, 3.0) / 1000.0 + g / 1000.0


def valve_solid(P):
    c = P[:, 2]
    plan = _vplan(P)
    base = SD.smax(plan, c - VC_LOW / 1000.0, 0.003)
    box = SD.smax(SD.smax(plan, _vslope(P), 0.004), P[:, 0] - 0.104, 0.003)
    F = SD.smin(base, box, 0.004)
    F = SD.smin(F, _vcyl(P, 0, (0.0, VC_AX), VR_CYL, VA_CYL[0], VA_CYL[1], 1.5), 0.004)
    return np.maximum(F, -c)                # привалочная плоскость c = 0 — обработанная, скругления smin не выходят за неё


def _vpocket(P):
    """Полость коробки: стенка 7,5, колонны болтов остаются."""
    q = SD.smax(SD.smax(_vplan(P, 7.5), _vslope(P, 7.5), 0.004), P[:, 0] - 0.090, 0.002)
    for (a, b), r in [(e, 11.5) for e in V_EARS] + [(V_H3[:2], 14.5)]:
        q = SD.smax(q, -_vcyl(P, 2, (a, b), r, -20.0, 90.0), 0.003)
    return q


def valve_field(P):
    F = valve_solid(P)
    cav = [_vpocket(P),
           _vcyl(P, 0, (0.0, VC_AX), VR_BORE, VA_BORE[0], VA_BORE[1] + 0.5),
           _vcyl(P, 0, (0.0, VC_AX), VR_THR, VA_THR[0] - 0.5, VA_THR[1] + 1.0),
           _vcyl(P, 0, (0.0, VC_AX), VR_SEAT, 76.0, VA_BORE[0] + 1.0),
           _vcyl(P, 2, (V_DRAIN[0], 0.0), V_DRAIN[1], VC_AX, VC_AX + VR_CYL + 3.0)]
    for ea, eb in V_EARS:
        cav += [_vcyl(P, 2, (ea, eb), 5.5, -1.0, 40.0), _vcyl(P, 2, (ea, eb), 10.8, VC_EAR, 90.0)]
    cav += [_vcyl(P, 2, V_H3[:2], 5.5, -1.0, 90.0), _vcyl(P, 2, V_H3[:2], 10.8, V_H3[2], 90.0)]
    return np.maximum(F, -np.min(cav, 0))


def valve_env_bm(c_mm=3.0):
    """Огибающая клапана с головками болтов (Blender) для окон плиты и прокладки поддона."""
    key = ("valve", c_mm)
    if key not in _ENV:
        G = SD.Grid(OV, EV, mm(-16, -60, -6), mm(216, 60, 90), 0.002)
        P = G.P
        F = valve_solid(P)
        for ea, eb in V_EARS:
            F = np.minimum(F, _vcyl(P, 2, (ea, eb), 10.0, VC_EAR, VC_EAR + 10.0))
        F = np.minimum(F, _vcyl(P, 0, (0.0, VC_AX), 28.5, VA_CYL[1] - 1, 211.0))
        bm = G.mesh(F - c_mm / 1000.0)
        _ENV[key] = ([tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    V, Fc = _ENV[key]
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in Fc:
        bm.faces.new([vs[i] for i in f])
    return bm


def _gasket20_bm(t=0.0008, st=0.25):
    """Прокладка 20 (рис. 66): рамка по контуру коробки с окном полости и тремя отверстиями, призма 0,8 мм."""
    from skimage.measure import find_contours
    A, B = np.meshgrid(np.arange(-8, 116, st), np.arange(-44, 52, st), indexing="ij")
    P = np.stack([A.ravel(), B.ravel(), np.full(A.size, 0.4)], 1) / 1000.0

    def iso(f):
        c = max(find_contours(f.reshape(A.shape), 0.0), key=len); c = c[:-1] if np.allclose(c[0], c[-1]) else c
        return HF._ccw([((-8 + q[0] * st) / 1000, (-44 + q[1] * st) / 1000) for q in c[::3]])
    outer = iso(_vplan(P)); inner = iso(_vpocket(P) + 0.0005)[::-1]
    circ = lambda cc, r, n=20: [((cc[0] + r * math.cos(-2 * math.pi * k / n)) / 1000, (cc[1] + r * math.sin(-2 * math.pi * k / n)) / 1000) for k in range(n)]
    holes = [circ(e, 5.5) for e in V_EARS] + [circ(V_H3[:2], 5.5), inner]
    bm = bmesh.new()
    HF._prism_uv(bm, (V_X, V_Y, V_Z0), (1, 0, 0), (0, 0, 1), (0, -1, 0), outer, -t, holes)
    return bm


def valve_tap_holes():
    """Резьба M10 под болты 21, 22 в низу блока (машинные): (точка, ось вверх, r, глубина)."""
    return [(v_machine(a, b, 0.0), Vector((0, 1, 0)), 0.0042, 0.024) for a, b in V_EARS + [V_H3[:2]]]


def block_channels():
    """Литой канал блока (ОЦЕНКА [Т59]): от расточки выхода насоса назад внутрь прилива и вниз в коробку клапана.
    (начало, ось, r, длина) — машинные координаты для hd785_block._solid_cyl."""
    q = v_machine(V_PORT[0], V_PORT[1], 0.0); pa = L2W(mm(0, 0, W_BOSS + 2.0)); x0, y0, z0 = pa.x, pa.z, -pa.y; r = V_PORT[2] / 1000
    return [(Vector((x0, y0, z0 + 0.004)), Vector((1, 0, 0)), r, q.x - x0 + r), (Vector((q.x, V_Y - 0.002, q.z)), Vector((0, 1, 0)), r, y0 - V_Y + 0.004),
            (Vector((q.x, y0, min(z0, q.z))), Vector((0, 0, 1)), r, abs(z0 - q.z) + 0.002)]


def block_pad():
    """Прилив блока под клапан и канал (рис. 66: короб у кармана насоса, x −594…−491, внутренний край z −138): список коробок
    ((x0, x1), (y0, y1), (z0, z1)) и радиус свободного круга коленвала — вычитается в hd785_block. У крышки коренного №1 край z −128,5."""
    y = (HB.Y_BOT, -0.070)
    return [((-0.600, -0.570), y, (-0.2125, -0.1285)), ((-0.572, -0.488), y, (-0.2125, -0.120))], 0.1925


def _vrev(bm, c, prof, seg=48):
    """Тело вращения вокруг оси клапана (a) — профиль [(r, a)] в мм, ось на (b, c) = c."""
    rings = []
    for r, a in prof:
        rr = max(r, 0.1)
        rings.append([bm.verts.new(V2W(mm(a, c[0] + rr * math.cos(2 * math.pi * k / seg), c[1] + rr * math.sin(2 * math.pi * k / seg)))) for k in range(seg)])
    for A, B in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def build_valve(coll, M):
    HW._fig(FIG)
    G = SD.Grid(OV, EV, mm(-4, -50, -2), mm(214, 50, 80), 0.0009)
    _obj(coll, M, "oilpump_valve_body", "6219-51-2700", G.mesh(valve_field(G.P)), "steel_light", RHO_CI)
    _obj(coll, M, "oilpump_valve_gasket", "6215-51-1780", _gasket20_bm(), "rubber", 1500.0)
    # 18 клапан: носок Ø28 к входу, поясок Ø40, стакан под пружину, 4 боковых отверстия [Т56]
    ax = (0.0, VC_AX)
    bm = bmesh.new()
    _vrev(bm, ax, [(0.1, 93.0), (13.0, 93.0), (14.0, 94.0), (14.0, 112.0), (19.4, 113.0), (19.9, 114.0), (19.9, 179.0), (19.4, 180.0),
                   (15.0, 180.0), (15.0, 126.0), (0.1, 126.0)], 64)
    pl = _obj(coll, M, "oilpump_valve_plunger", "6219-51-2730", bm, "steel", RHO_ST)
    bmh = bmesh.new()
    for k in range(4):
        t = math.pi / 2 * k + math.pi / 4
        p0 = V2W(mm(168.0, ax[0] + 12 * math.cos(t), ax[1] + 12 * math.sin(t))); p1 = V2W(mm(168.0, ax[0] + 24 * math.cos(t), ax[1] + 24 * math.sin(t)))
        d = (p1 - p0).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); n = 12
        A_ = [bmh.verts.new(p0 + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * 0.003) for i in range(n)]
        B_ = [bmh.verts.new(p1 + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * 0.003) for i in range(n)]
        bmh.faces.new(A_[::-1]); bmh.faces.new(B_)
        for i in range(n):
            bmh.faces.new((A_[i], A_[(i + 1) % n], B_[(i + 1) % n], B_[i]))
    from hd785_block import _boolean, _vol
    _boolean(pl, bmh); pl["mass"] = _vol(pl) * RHO_ST
    # 19 пружина: проволока Ø4,5, средний Ø23, 8 витков, от дна стакана (a 126) до пробки (a 186) [Т57]
    bm = bmesh.new(); n_t, seg, rw, Rm = 8.0, 12, 2.25, 11.5
    a0, a1 = 126.0 + rw, 186.0 - rw; N = int(n_t * 36)
    rings = []
    for i in range(N + 1):
        t = i / N; ang = 2 * math.pi * n_t * t; aa = a0 + (a1 - a0) * t
        cen = np.array([aa, ax[0] + Rm * math.cos(ang), ax[1] + Rm * math.sin(ang)])
        tan = np.array([(a1 - a0) / (2 * math.pi * n_t), -Rm * math.sin(ang), Rm * math.cos(ang)]); tan /= np.linalg.norm(tan)
        nr = np.array([0.0, math.cos(ang), math.sin(ang)]); bn = np.cross(tan, nr)
        rings.append([bm.verts.new(V2W(mm(*(cen + rw * (nr * math.cos(2 * math.pi * j / seg) + bn * math.sin(2 * math.pi * j / seg)))))) for j in range(seg)])
    for A_, B_ in zip(rings[:-1], rings[1:]):
        for j in range(seg):
            bm.faces.new((A_[j], A_[(j + 1) % seg], B_[(j + 1) % seg], B_[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _obj(coll, M, "oilpump_valve_spring", "6219-51-2750", bm, "steel", RHO_ST)
    # 17 пробка M48: резьбовая часть в корпусе, головка Ø57 с шестигранным гнездом S 22 [Т57]
    bm = bmesh.new()
    _vrev(bm, ax, [(0.1, VA_THR[0]), (VR_THR - 0.6, VA_THR[0]), (VR_THR - 0.1, VA_THR[0] + 0.5), (VR_THR - 0.1, VA_THR[1]), (28.5, VA_THR[1]),
                   (28.5, 210.0), (27.5, 211.0), (0.1, 211.0)], 64)
    pg = _obj(coll, M, "oilpump_valve_plug", "6219-51-2740", bm, "steel", RHO_ST)
    bmh = bmesh.new(); hx = [bmh.verts.new(V2W(mm(a, ax[0] + 12.7 * math.cos(math.pi / 3 * k), ax[1] + 12.7 * math.sin(math.pi / 3 * k)))) for a in (201.0, 212.0) for k in range(6)]
    bmh.faces.new(hx[:6][::-1]); bmh.faces.new(hx[6:])
    for k in range(6):
        bmh.faces.new((hx[k], hx[(k + 1) % 6], hx[6 + (k + 1) % 6], hx[6 + k]))
    _boolean(pg, bmh); pg["mass"] = _vol(pg) * RHO_ST
    # болты 21 (M10 × 30) ×2 через ушки, 22 (M10 × 60) через седло — головкой вниз, фланцевые [Т53]
    for (ea, eb) in V_EARS:
        bm = bmesh.new(); FST.bolt(bm, mm(ea, eb, VC_EAR + 1.5), Vector((0, 0, 1)), 0.010, 0.0315, conv=V2W)
        _vflange(bm, mm(ea, eb, VC_EAR), 0.010)
        _obj(coll, M, "oilpump_valve_bolt", "01437-01030", bm, "steel", RHO_ST)
    bm = bmesh.new(); FST.bolt(bm, mm(V_H3[0], V_H3[1], V_H3[2] + 1.5), Vector((0, 0, 1)), 0.010, 0.0615, conv=V2W)
    _vflange(bm, mm(V_H3[0], V_H3[1], V_H3[2]), 0.010)
    _obj(coll, M, "oilpump_valve_bolt", "01437-01060", bm, "steel", RHO_ST)


def _vflange(bm, base, d):
    t = 0.15 * d; seg = 48; c = np.asarray(base)
    prof = [(d / 2 + 0.0004, 0.0), (d - 0.0006, 0.0), (d, 0.0006), (d, t), (d / 2 + 0.0004, t)]
    rings = [[bm.verts.new(V2W(c + np.array([r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), h]))) for k in range(seg)] for r, h in prof]
    n = len(rings)
    for i in range(n):
        A_, B_ = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A_[k], A_[(k + 1) % seg], B_[(k + 1) % seg], B_[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _rev_closed(bm, c, a, prof, seg=48):
    """Замкнутое кольцевое тело вращения по замкнутому профилю [(r, t)] (м)."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    rings = [[bm.verts.new(L2W(c + a * t + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r)) for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _flange(bm, base, a, d):
    """Фланец под головкой болта 01437 (шайба-бурт): Ø 2 d, толщина 0,15 d, от base вдоль +a под шестигранником (ОЦЕНКА)."""
    t = 0.15 * d
    _rev_closed(bm, Vector(base), a, [(d / 2 + 0.0004, 0.0), (d - 0.0006, 0.0), (d, 0.0006), (d, t), (d / 2 + 0.0004, t)], 48)
