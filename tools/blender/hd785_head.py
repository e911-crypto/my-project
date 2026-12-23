"""Головки цилиндров и крышки головок двигателя SAA12V140E-3 — каталог A1010-001001A «Cylinder Head» (рисунок 0) и A1110-001001 «Cylinder Head Cover»
(рисунок 1). 12 отдельных головок 6266-11-1100, по одной на цилиндр; правый ряд — та же деталь, развёрнутая на 180°.

Версия 2 (23.12.2026): форма и места — по настоящим деталям, а не «коробка». Оси головки: x вдоль коленвала, h от плоскости блока вверх, z наружу от развала.
Источники (таблица docs/measure/head_valvetrain_A1010_A2411.md):
 [П] прокладка 6210-17-1814 — 10 фото komatsu.com, совместный расчёт камер: отверстия, болты R 98,2;
 [Н] фото низа и верха головки 6D140E-2 / SA6D140E-2 (та же прокладка): контур низа, сёдла клапанов на круге R 43,6, направляющие, резьбы, заглушки;
 [А] рис. 65 деталь A и рис. 0: контур борта, камера, уровни (масштаб исправлен ×1,047: прежние размеры сняты при ошибочном шаге 190);
 [К] фото крышки 6217-11-8100: контур, прокладка, ушки, рёбра, высоты по трём видам (СКО 11 пкс ≈ 2 мм);
 [Ф] фото клапанов, пружин, тарелок, направляющих, болтов, траверсы 6210-41-5601 — пропорции к стержню Ø10, шагу клапанов 61,7 и резьбам.
[М] масса головки в сборе 30 кг (мануал, стр. 1666) — для сверки: масса отливки считается по её объёму.
ОЦЕНКА: форма каналов и водяной рубашки внутри, глубины резьб, место винта траверсы, места колец 6210-11-1940. НЕТ ДАННЫХ и потому не построено:
места 5 из 13 заглушек 6162-13-1150 (видны 4 на переднем боку и 4 на дне камеры) и второе место пробки 708-21-12541.
"""
import hashlib
import json
import math
import os
import sys
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import mlib  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_ext_lib as X_  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_fastener as FST  # noqa: E402

FIG_HEAD, FIG_COVER = "A1010-001001A", "A1110-001001"
RHO_ST, RHO_CI, RHO_RB, RHO_AL = 7850.0, 7200.0, 1150.0, 2700.0
HEAD_ASSY_MASS = 30.0
C = json.load(open(os.path.join(_HERE, "data", "head_6266-11-1100.json"), encoding="utf8"))
G = 0.0012                                               # прокладка головки
HT, H_FL, H_LOW = 0.1399, 0.1047, 0.1023                 # борт под крышкой; дно клапанной камеры; уровень коротких болтов [А], разница болтов 37,6 [Ф]
EX_Z, Z_INF, HZ = 0.115, 0.1735, 0.115                   # привалочные плоскости: выпуск (z = −EX_Z), впуск (z = +Z_INF); HZ — край головки к развалу
VALVES = [("ex", -0.0430, -0.0002), ("ex", 0.0013, -0.0436), ("in", 0.0002, 0.0432), ("in", 0.0432, 0.0004)]                       # [Н]
VDIM = {"in": (0.0232, 0.0262, 0.0282), "ex": (0.0220, 0.0250, 0.0270)}                        # радиусы: горло седла, тарелка, вставка [Н], [Ф]
R_STEM, L_VALVE = 0.0050, 0.1675
Y_FACE, Y_TIP = 0.0022, 0.0022 + L_VALVE                 # низ тарелки и торец стержня
R_GUIDE, Y_GUIDE0, Y_GUIDE1 = 0.0085, 0.0500, 0.1220     # направляющая Ø17 × 72 [Ф]
Y_RET = Y_TIP - 0.0090                                   # низ тарелки пружины
GUIDES = {"ex": (-0.0219, -0.0219), "in": (0.0217, 0.0220)}                                    # штифты траверс [Н]
R_PIN, Y_PIN = 0.0055, 0.1560
# Прижим форсунки 6217-71-1161 [Ф: фото 01, 05, 09; 0,1625 мм/пкс — по пазу под лыски форсунки 21,4 и отверстию Ø12 под M10]: оси t — от форсунки к болту (биссектриса между пружинами), w — поперёк.
# Контур в плане повторяет пружины с зазором ≈ 2,5 мм, хвостовик стоит на дне камеры, стенка с болтом уходит ниже дна — под неё углубление.
CL_K = 0.1625 / 0.1706                                   # пересчёт масштаба: числа ниже сняты при 0,1706
CL_E, CL_N, CL_T = (0.7206, -0.6934), (0.6934, 0.7206), 30.2 * CL_K
CLAMP = (CL_E[0] * CL_T / 1e3, CL_E[1] * CL_T / 1e3)     # болт 01437-01070; рис. 65, деталь A: (20,7; −22,0) — расхождение 2,0 мм
CL_PLAN = [(-12.5, 21.5), (-9.4, 22.4), (-6.6, 23.7), (-4.0, 24.1), (4.3, 24.3), (7.0, 23.7), (9.7, 21.9), (12.5, 18.9), (15.2, 15.9), (17.9, 13.6), (20.6, 12.0), (23.4, 10.7),
           (26.1, 10.0), (28.8, 9.5), (47.9, 9.4), (50.7, 9.6), (53.4, 10.3), (67.0, 10.4), (69.8, 10.0), (72.6, 7.5)]
CL_PAD = 109.8                                           # буртик форсунки, на нём лежит вилка
CL_H0 = CL_PAD + 14.0 * CL_K                              # верх вилки
CL_LOW = [(-12.5, -7.0), (-8.0, -8.9), (-3.9, -13.9), (0.2, -19.1), (4.3, -24.0), (8.4, -29.2), (12.5, -36.4), (16.5, -43.0), (20.6, -46.0), (37.0, -46.0), (41.1, -42.2), (45.2, -30.0),
          (49.3, -23.6), (52.0, -19.05), (60.0, -19.05), (65.7, -14.9), (72.6, -9.5)]
CL_TOP = [(-12.5, -7.0), (-8.0, -4.5), (-3.9, 0.0), (6.0, 1.5), (16.5, 4.8), (24.7, 4.3), (30.2, 3.8), (37.0, 3.2), (41.0, 1.7), (45.0, 0.2), (57.5, -0.9), (72.6, -0.4)]
CL_PLAN, CL_LOW, CL_TOP = ([(a * CL_K, b * CL_K) for a, b in L] for L in (CL_PLAN, CL_LOW, CL_TOP))
CL_LOW = [(a, H_FL * 1e3 + 0.03 - CL_H0) if abs(b + 19.05 * CL_K) < 1e-6 else (a, b) for a, b in CL_LOW]      # пятка — ровно на дне камеры (по фото 0,2 мм выше)
PUSH = HB.PUSH
EX_X, EX_Y = -0.0240, 0.0528                             # середина выпускного окна [А], рис. 6, выемка низа [Н]
EX_K = 199.0 / 190.0                                     # фото коллектора 6215-11-5111 было отмасштабировано по старому шагу цилиндров 190; шаг 199 → все размеры ×1,047
EX_FL = (0.0365 * EX_K, 0.0525 * EX_K)                   # полуразмеры площадки под фланец коллектора 76 × 110
EX_WIN = (0.0265 * EX_K, 0.0305 * EX_K, 0.015 * EX_K)    # окно 55,5 × 64, R 16
EX_BOLTS = [(EX_X + sx * 0.0221 * EX_K, EX_Y + sy * 0.04075 * EX_K) for sx in (-1, 1) for sy in (-1, 1)]    # резьба M10, шаг 46,3 × 85,4 (фото 5111-10: 46,4 × 85,7)
IN_X0, IN_X1, IN_Y0, IN_Y1 = -0.0225, 0.0560, 0.0283, 0.0828                                   # впускное окно [А] ×1,047, прокладка 6210-11-4811
IN_FL = (-0.0368, 0.0695, 0.0030, 0.1040)                # фланец впуска: x [Н], h [А]
IN_BOLTS = [(-0.0220, 0.0133), (0.0560, 0.0133), (-0.0220, 0.0953), (0.0560, 0.0950)]
SMALL_BOLT = (0.0156, 0.1625)                            # болт 01438-01020: головка в колодце сквозь впускной фланец, резьба в блоке [П], рис. 0
WATER = [(58.7, -95.5, 9.4), (70.2, -67.6, 5.4), (-53.7, 81.6, 5.1), (-34.7, -91.0, 5.0), (43.5, 87.4, 5.2)]                      # [П], [Н]: x, z, r
PLUG_R = 0.0101
PLUGS_TOP = [(34.1, 56.9), (-34.6, 35.8), (59.1, -27.7), (-31.2, -53.1)]                       # [Н]
PLUGS_FRONT = [(-1.0, 78.0, (-1, 0)), (-45.5, 28.0, (-1, 0)), (74.6, 24.0, (-0.855, 0.518)), (74.6, 61.0, (-0.855, 0.518))]        # (z, h, нормаль стенки x–z): фото бока w2_6, рис. 0
WALL_J, DECK_J, TOP_J, WALL_P = 11.0, 16.0, 88.0, 7.0          # рубашка, мм: стенка наружу, верх нижней плиты, низ верхней, стенка каналов и колонн — подобраны по массе [М], ОЦЕНКА
RIM_M10 = [(-55.4, 92.0), (-52.7, 26.9), (39.6, 96.3), (-55.7, 161.7), (-29.7, 161.8), (39.9, -92.7), (71.5, -83.2)]               # борт [А], [Н]
TAPER_P, STOCK_P = (0.0550, 0.1220, 0.1260), (-0.0505, 0.0820, 0.1680)                         # пробки 8 и 9 (x, h, z): рис. 0 по линиям привязки, h пробки 8 — ОЦЕНКА ±8
PANEL_H = 50.0                                           # низ выступающей стенки борта, мм (рис. 0 и 65: 45…56)
RIM_PINS = [(-58.2, 80.0), (30.6, 86.3), (30.5, 106.0)]
COVER_EARS = [(-70.5, -33.7), (-5.6, 154.6), (60.9, -64.3)]                                    # сквозные ушки [К]
COVER_BOSS = (-74.0, 135.0)                              # четвёртое ушко — глухая бобышка с резьбой под кронштейны других рисунков [К]
EAR_H, BOSS_H, COV_H = 41.0, 46.0, 95.0                  # высоты над бортом [К]; крыша: по фото 90 ± 3, по головкам болтов стойки (h 228,3) и ходу коромысел — не ниже 95 (ОЦЕНКА)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
_C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
_E = np.array([[1, 0, 0], [0, -1, 0], [0, 0, 1]], float)                                       # столбцы сетки: x, z, h → Blender
CH_ARM = 0.120                                           # ось бокового штуцера форсунки (hd785_fuel_hp.H_ARM)


# ------------------------------ отливка: поле, мм, точки (x, z, h) ------------------------------
_TAB = {}
C["clamp"] = [tuple(CL_E[k] * t + CL_N[k] * w for k in (0, 1)) for t, w in CL_PLAN + [(t, -w) for t, w in CL_PLAN[::-1]]]
ROUND = {"clamp": 2.0, "cover_out": 9.0, "seal_in": 9.0, "seal_out": 9.0, "bottom": 5.0, "top": 5.0, "chamber": 5.0}                           # литые радиусы контуров, мм (ОЦЕНКА по фото)


def _poly(name, P2):
    """Расстояние до контура с литыми радиусами — из таблицы с шагом 0,5 мм (билинейно): в десятки раз быстрее прямого счёта."""
    if name not in _TAB:
        u, v = np.arange(-125.0, 125.01, 0.5), np.arange(-140.0, 195.01, 0.5); U, V = np.meshgrid(u, v, indexing="ij")
        _TAB[name] = SD.poly2d(np.stack([U.ravel(), V.ravel()], 1), X_.rpoly(X_.ccw([tuple(q) for q in C[name]]), ROUND[name], 4)).reshape(U.shape)
    T = _TAB[name]; a = np.clip((P2[:, 0] + 125.0) * 2, 0, T.shape[0] - 1.001); b = np.clip((P2[:, 1] + 140.0) * 2, 0, T.shape[1] - 1.001); i, j = a.astype(int), b.astype(int); a -= i; b -= j
    return (1 - a) * ((1 - b) * T[i, j] + b * T[i, j + 1]) + a * ((1 - b) * T[i + 1, j] + b * T[i + 1, j + 1])


def _cap(Q, pts, r, k):
    """Канал: цепочка капсул шириной 2r и высотой 2r / k (поле в осях, сжатых по высоте)."""
    q = Q * np.array([1.0, 1.0, k]); p = [np.array(a, float) * np.array([1.0, 1.0, k]) for a in pts]; d = None
    for a, b in zip(p[:-1], p[1:]):
        e = SD.capsule(q, a, b, r); d = e if d is None else SD.smin(d, e, 6.0)
    return d


def _ports(Q):
    """Впуск и выпуск: от окон фланцев к горлам сёдел; между ветвями — стенки у трубки штанги, болтов и колодца форсунки."""
    v = {k: [] for k in ("in", "ex")}
    for kind, x, z in VALVES: v[kind].append((x * 1e3, z * 1e3))
    x0, x1, y0, y1 = (1e3 * a for a in (IN_X0, IN_X1, IN_Y0, IN_Y1))
    win = SD.box(Q, ((x0 + x1) / 2, 170.0, (y0 + y1) / 2), ((x1 - x0) / 2, 18.0, (y1 - y0) / 2), 10.0)
    a, b = v["in"]; hc = (y0 + y1) / 2
    left = _cap(Q, [(-11, 162, hc), (-10, 128, hc), (-3, 92, 53), (*a[:1], a[1] + 4, 45), (*a, 24)], 11.0, 0.55)
    right = _cap(Q, [(40, 162, hc), (43, 128, hc), (38, 92, 54), (41, 45, 50), (b[0], b[1] + 6, 43), (*b, 24)], 15.0, 0.62)
    inn = SD.smin(win, SD.smin(left, right, 5.0), 6.0); inn = SD.smax(inn, -(np.hypot(Q[:, 0] - 15.6, Q[:, 1] - 162.5) - 15.0), 3.0)
    ex, ey = EX_X * 1e3, EX_Y * 1e3; w = SD.box(Q, (ex, -112.0, ey), (EX_WIN[0] * 1e3, 14.0, EX_WIN[1] * 1e3), 13.0)
    c, d = v["ex"]
    out = SD.smin(w, SD.smin(_cap(Q, [(-29, -104, ey), (-36, -62, 52), (c[0], c[1] - 12, 45), (*c, 24)], 16.0, 0.62),
                             _cap(Q, [(-19, -104, ey), (-8, -72, 51), (d[0], d[1] - 3, 45), (*d, 24)], 16.0, 0.62), 6.0), 7.0)
    for kind, x, z in VALVES:
        t = SD.cyl(Q, (x * 1e3, z * 1e3, 0), 2, VDIM[kind][0] * 1e3 - 1.0, -10.0, 34.0, 4.0)
        if kind == "in": inn = SD.smin(inn, t, 5.0)
        else: out = SD.smin(out, t, 5.0)
    return inn, out


def _columns(Q):
    """Что проходит через отливку сверху вниз и требует стенки: (расстояние до оси отверстия − r)."""
    xy = Q[:, :2]; d = np.full(len(Q), 1e3)
    for (x, z), r in [((q[0] * 1e3, q[1] * 1e3), 8.8) for q in HB.HEAD_BOLTS] + [((0.0, 0.0), 11.9), ((HB.HEAD_PIPE[0] * 1e3, HB.HEAD_PIPE[1] * 1e3), 12.6)]:
        d = np.minimum(d, np.hypot(xy[:, 0] - x, xy[:, 1] - z) - r)
    px, pz = PUSH[1][0] * 1e3, PUSH[1][1] * 1e3
    return np.minimum(d, np.hypot(xy[:, 0] - px, np.maximum(np.abs(xy[:, 1] - pz) - 4.0, 0.0)) - 8.5)


def _dir_arm():
    a = Vector((-0.683, 0.0, 0.730)); return a.normalized()                                    # боковой штуцер форсунки: между направляющей и клапанами


def head_field(Q):
    x, z, h = Q[:, 0], Q[:, 1], Q[:, 2]; P2 = Q[:, :2]
    low = SD.extrude(_poly("bottom", P2) - 0.0, h, -8.0, H_LOW * 1e3 + 1.0, 3.0)
    rim = np.minimum(_poly("top", P2), _poly("seal_out", P2) - 0.5)              # борт несёт всю прокладку крышки; бобышка COVER_BOSS свисает за борт
    top = SD.smin(SD.extrude(rim, h, PANEL_H, HT * 1e3 + 8.0, 3.0), SD.extrude(np.maximum(rim, _poly("bottom", P2) - 3.0 + 3.5 * np.clip((z - 88.0) / 8.0, 0, 1) * (x < 0)), h, -8.0, PANEL_H + 10.0, 3.0), 4.0)      # выступ борта начинается с h ≈ 50 (рис. 0, 65)
    x0, x1, y0, y1 = (1e3 * a for a in IN_FL)
    d = SD.smin(low, top, 5.0)
    d = SD.smin(d, SD.box(Q, ((x0 + x1) / 2, 150.0, (y0 + y1) / 2), ((x1 - x0) / 2, 30.0, (y1 - y0) / 2), 4.0), 5.0)
    d = SD.smin(d, SD.box(Q, (EX_X * 1e3, -101.0, EX_Y * 1e3 + 2.0), (EX_FL[0] * 1e3, 20.0, EX_FL[1] * 1e3 + 2.0), 6.0), 5.0)
    d = SD.smin(d, SD.cyl(Q, (71.5, -83.2, 0), 2, 9.5, 40.0, HT * 1e3 + 8.0, 2.0), 6.0); d = SD.smin(d, SD.cyl(Q, (39.9, -92.7, 0), 2, 9.5, 40.0, HT * 1e3 + 8.0, 2.0), 6.0)
    # выемка низа под выпускным фланцем [Н]
    d = SD.smax(d, -SD.extrude(SD.poly2d(P2, [(-34.1, -130), (-34.1, -115.3), (-22.5, -99.2), (-18.7, -97.9), (-14.7, -100.4), (-13.1, -105.2), (-12.6, -115.4), (-12.6, -130)]), h, -20.0, 9.0, 2.0), 1.5)
    # клапанная камера: внутри уплотнения крышки, болт №6 — на приливе дна
    cav = np.maximum(_poly("chamber", P2) - 0.8, _poly("seal_in", P2) + 1.8)
    d = SD.smax(d, -SD.extrude(cav, h, H_FL * 1e3 + 0.6, 170.0, 4.0), 2.0)
    col = _columns(Q)
    d = np.where(h < H_FL * 1e3 + 5.0, SD.smin(d, np.maximum(col - 5.0, np.maximum(h - H_LOW * 1e3 - 1.0, -h - 8.0)), 3.0), d)
    # углубление под стенку прижима форсунки; вокруг колодца остаётся стакан R 15,3
    t = x * CL_E[0] + z * CL_E[1]; rec = np.maximum(_poly("clamp", P2) - 0.6, np.maximum(CL_H0 - 1.5 + np.interp(t, *zip(*CL_LOW)) - h, t - 51.0)); rec = SD.smax(rec, 15.3 - np.hypot(x, z), 1.0)
    d = SD.smax(d, -rec, 1.5)
    # каналы, со стенкой ≥ 4 мм к болтам, трубке и штанге
    inn, out = _ports(Q); wall = 4.0 - col
    d = SD.smax(d, -SD.smax(inn, wall, 2.0), 2.0); d = SD.smax(d, -SD.smax(out, wall, 2.0), 2.0)
    # водяная рубашка (ОЦЕНКА формы): стенки — WALL_J, WALL_P
    j = np.maximum(_poly("bottom", P2) + WALL_J, np.maximum(z - 100.0, -z - 113.0 + WALL_J)); j = SD.extrude(j, h, DECK_J, TOP_J, 6.0)
    g = np.full(len(Q), 1e3)
    for kind, vx, vz in VALVES:
        r = np.hypot(x - vx * 1e3, z - vz * 1e3); g = np.minimum(g, np.maximum(r - VDIM[kind][2] * 1e3, h - 30.0)); g = np.minimum(g, r - R_GUIDE * 1e3)
    for q in GUIDES.values(): g = np.minimum(g, np.maximum(np.hypot(x - q[0] * 1e3, z - q[1] * 1e3) - 5.5, 80.0 - h))
    g = np.minimum(g, np.minimum(rec, np.maximum(np.hypot(x - CLAMP[0] * 1e3, z - CLAMP[1] * 1e3) - 5.0, 54.0 - h)))
    for q in EX_BOLTS: g = np.minimum(g, np.maximum(np.hypot(x - q[0] * 1e3, h - q[1] * 1e3) - 5.0, z + 92.0))
    g = np.minimum(g, np.minimum(col, np.minimum(inn, out))); j = SD.smax(j, WALL_P - g, 4.0)
    d = SD.smax(d, -j, 2.0)
    # туннель бокового штуцера форсунки и бобышка Ø14 под ним (рис. 0, деталь A)
    b = np.array([-80.4, 82.2, 84.6]); q = np.array([-0.955, 0.297, 0.0]); d = SD.smin(d, SD.capsule(Q, b - q * 9.0, b - q * 4.0, 7.0), 4.0)
    return d


def _drill(bm, holes, seg=32):
    c = bmesh.new()
    for p, a, r, L in holes: GC.cyl_dir(c, p, a, r, L, seg)
    return GC.bool_mf(bm, GC._norm(c))


def _slab(bm, x0, x1, z0, z1, h0, h1):
    """Плита резца, мм (x, z, h)."""
    V = [bm.verts.new((x / 1e3, -z / 1e3, h / 1e3)) for x in (x0, x1) for z in (z0, z1) for h in (h0, h1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([V[i] for i in f])


def head_holes():
    """Механическая обработка: [(точка (x, h, z) мм, ось внутрь, r, глубина)] сквозные и глухие отверстия головки."""
    dn, up, H = -Y, Y, []; g = G * 1e3; top = HT * 1e3
    for k, (x, z) in enumerate(HB.HEAD_BOLTS):
        x, z = x * 1e3, z * 1e3; h = top if k < 3 else H_LOW * 1e3
        H += [((x, h, z), dn, 8.8, h + 4.0)] + ([] if k < 3 else [((x, h + 30.0, z), dn, 16.5, 30.0)])
    H += [((0, 0, 0), up, 4.7, 17.5), ((0, top, 0), dn, 15.5, top - 97.2), ((0, 100.0, 0), dn, 11.9, 34.0), ((0, 68.0, 0), dn, 10.9, 52.3)]          # колодец форсунки [Ф 6219-11-3100]: буртик Ø29,4, пояс колец Ø23,7, гайка Ø21,2, седло шайбы h 15,7
    a = _dir_arm(); H.append((tuple(a * 45.0 + Vector((0, CH_ARM * 1e3, 0))), a, 9.55, 100.0)); H.append((tuple(a * 160.0 + Vector((0, CH_ARM * 1e3, 0))), -a, 12.5, 54.0))              # расточка Ø19,1 под гильзу трубки с кольцом 07000-E2015 (Ø14,8 × 2,4)
    px, pz = HB.HEAD_PIPE[0] * 1e3, HB.HEAD_PIPE[1] * 1e3; H += [((px, 0, pz), up, 12.55, 86.0), ((px, top, pz), dn, 9.4, top - 80.0)]
    for x, z, r in WATER: H.append(((x, 0, z), up, r, DECK_J + 4.0))
    for x, z in HB.HEAD_DOWELS: H.append(((x * 1e3, 0, z * 1e3), up, 4.0, 12.0))
    H += [((SMALL_BOLT[0] * 1e3, 104.0, SMALL_BOLT[1] * 1e3), dn, 9.8, 92.0), ((SMALL_BOLT[0] * 1e3, 14.0, SMALL_BOLT[1] * 1e3), dn, 5.4, 18.0)]
    for kind, x, z in VALVES:
        x, z = x * 1e3, z * 1e3; rp, rv, ro = (1e3 * q for q in VDIM[kind])
        H += [((x, 0, z), up, ro + 0.6, 3.0), ((x, 0, z), up, ro + 0.02, 11.0), ((x, H_FL * 1e3 + 4.0, z), dn, R_GUIDE * 1e3 + 0.02, 70.0), ((x, H_FL * 1e3 + 3.0, z), dn, 20.6, 3.0), ((x, top, z), dn, 20.0, top - H_FL * 1e3 - 1.0)]
    for x, z in GUIDES.values(): H.append(((x * 1e3, H_FL * 1e3 + 2.0, z * 1e3), dn, R_PIN * 1e3 + 0.02, 22.0))
    H.append(((CLAMP[0] * 1e3, 80.0, CLAMP[1] * 1e3), dn, 4.25, 23.0))
    for x, z in PLUGS_TOP: H.append(((x, H_FL * 1e3 + 3.0, z), dn, PLUG_R * 1e3 + 0.02, 18.0))
    for z, h, n in PLUGS_FRONT:
        p, a = Vector((front_x(z), h, z)), Vector((-n[0], 0, -n[1])).normalized(); H += [(tuple(p - a * 6.0), a, 12.0, 7.0), (tuple(p), a, PLUG_R * 1e3 + 0.02, 14.0)]
    n = Vector((0.862, 0, -0.506)); o = Vector((-67.9, 110.0, 117.0))                         # ниша ввода жгута форсунки Ø42 × 6,5 с отверстиями Ø18,6 и Ø6,4 (рис. 65 деталь A)
    H += [(tuple(o - n * 4.0), n, 21.0, 10.5), (tuple(Vector((-64.9, 124.0, 122.3)) + n * 6.5), n, 9.3, 12.0), (tuple(Vector((-71.4, 115.0, 111.1)) + n * 6.5), n, 3.2, 12.0)]
    H += [((-84.2, 84.6, 83.4), Vector((0.955, 0, -0.297)), 3.4, 14.0), (tuple(1e3 * q for q in TAPER_P), -X, 4.3, 22.0), (tuple(1e3 * q for q in STOCK_P), -Z, 3.4, 16.0)]
    for k, (x, z) in enumerate(RIM_M10): H.append(((x, top, z), dn, 5.1 if k in (1, 2) else 4.25, 34.0 if k == 0 else 22.0))      # болты 20, 21 — М12 (фото головки: R 5,4), 19 — М10 × 106,6
    for x, z in RIM_PINS: H.append(((x, top, z), dn, 2.52, 8.0))      # штифты 04020-00514: Ø5 × 14
    for x, z in COVER_EARS: H.append(((x, top, z), dn, 3.4, 20.0))
    for x, h in EX_BOLTS: H.append(((x * 1e3, h * 1e3, -EX_Z * 1e3), Z, 4.25, 16.0))
    for x, h in IN_BOLTS: H.append(((x * 1e3, h * 1e3, Z_INF * 1e3), -Z, 4.25, 20.0))
    return H


def front_x(z):
    """x передней кромки контура низа на данном z (мм)."""
    P = C["bottom"]; q = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(P, P[1:] + P[:1]) if (a[1] - z) * (b[1] - z) <= 0 and a[1] != b[1]]
    return min(q)


def _orient(bm, fn, small=1.5e-5):
    """Замкнутые полости после recalc_face_normals смотрят наизнанку (объём складывается вместо вычитания): грани каждой оболочки — по полю; оболочки мельче small, м³, удаляются."""
    for g in SD_islands(bm):
        F = list({f for v in g for f in v.link_faces}); f = F[len(F) // 2]; c, n = f.calc_center_median(), f.normal; q = [np.array([[p.x, -p.y, p.z]]) * 1e3 for p in (c + n * 6e-4, c - n * 6e-4)]
        if fn(q[0])[0] < fn(q[1])[0]: bmesh.ops.reverse_faces(bm, faces=F)
        t = np.array([[tuple(v.co) for v in f.verts] for f in F]); v = abs(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)
        if v < small: bmesh.ops.delete(bm, geom=g, context="VERTS")
    return bm


def build_casting(step=2.0):
    """Отливка головки: поле расстояний → обработанные плоскости → отверстия. Возвращает (bmesh, объёмы по этапам)."""
    g = SD.Grid((0, 0, 0), _E, (-0.106, -0.124, -0.010), (0.106, 0.183, 0.150), step / 1e3); bm = _orient(g.mesh_fn(head_field, 1e3), head_field); V = [GC._vol(bm)]
    c = bmesh.new()
    for q in ((-150, 150, -200, 220, -40, G * 1e3), (-150, 150, -200, 220, HT * 1e3, 200), (-150, 150, Z_INF * 1e3, 230, -30, 190), (-150, 150, -200, -EX_Z * 1e3, -30, 190)): _slab(c, *q)
    GC.bool_mf(bm, GC._norm(c)); V.append(GC._vol(bm))
    _drill(bm, head_holes()); c = bmesh.new()                                                  # овальный колодец штанги выпуска
    x, z = PUSH[1][0] * 1e3, PUSH[1][1] * 1e3; P = [(x + 8.5 * math.cos(t), z + (4.0 if math.sin(t) >= 0 else -4.0) + 8.5 * math.sin(t)) for t in (2 * math.pi * (k + 0.5) / 40 for k in range(40))]
    a = [c.verts.new((u / 1e3, -v / 1e3, -0.004)) for u, v in P]; b = [c.verts.new((u / 1e3, -v / 1e3, 0.150)) for u, v in P]; c.faces.new(a); c.faces.new(b[::-1])
    for k in range(40): c.faces.new((a[k], b[k], b[(k + 1) % 40], a[(k + 1) % 40]))
    GC.bool_mf(bm, GC._norm(c)); V.append(GC._vol(bm)); return bm, V


# ------------------------------ крышка: поле, h от борта ------------------------------
def _roof(Q, t=0.0):
    """Крыша: плоскость и две литые фаски — к развалу (z) и назад (x) [К]; t — отступ внутрь."""
    x, z, h = Q[:, 0], Q[:, 1], Q[:, 2]; f1 = np.array([-30.0, 64.0]) / math.hypot(30, 64); f2 = np.array([32.0, 59.0]) / math.hypot(32, 59)
    a = h - COV_H; b = (z + 12.0) * f1[0] + (h - COV_H) * f1[1]; c = (x - 25.0) * f2[0] + (h - COV_H) * f2[1]
    return SD.smax(SD.smax(a, b, 1.5), c, 1.5) + t


def cover_field(Q):
    P2, h = Q[:, :2], Q[:, 2]; gi = _poly("seal_in", P2); out = _poly("cover_out", P2)
    body = SD.smax(np.maximum(gi - 0.6, -h), _roof(Q), 4.0); d = SD.smin(body, SD.extrude(out, h, 0.0, 13.0, 1.5), 4.0)
    for x, z in COVER_EARS: d = SD.smin(d, SD.cyl(Q, (x, z, 0), 2, 10.0, 0.0, EAR_H, 1.5), 5.0)
    d = SD.smin(d, SD.cyl(Q, (*COVER_BOSS, 0), 2, 10.0, 0.0, BOSS_H, 1.5), 5.0)
    cav = SD.smax(np.minimum(gi + 3.6, np.hypot(P2[:, 0] - RIM_M10[2][0], P2[:, 1] - RIM_M10[2][1]) - 13.8), _roof(Q, 3.6), 5.0);      # у шайбы болта вала коромысел — выемка
    rib = np.full(len(Q), 1e3)
    for a, b in C["ribs"]:
        a, b = np.array(a), np.array(b); w = P2 - a; e = b - a; t = np.clip((w @ e) / (e @ e), 0, 1); rib = np.minimum(rib, np.linalg.norm(w - t[:, None] * e, axis=1) - 1.6)
    for k, b in enumerate(C["bosses"]): rib = np.minimum(rib, np.hypot(P2[:, 0] - b[0], P2[:, 1] - b[1]) - (6.0 if k == 9 else 4.6))
    cav = SD.smax(cav, -np.maximum(rib, -_roof(Q, 6.6)), 2.0)                                  # рёбра и бобышки на потолке высотой 3 мм
    d = SD.smax(d, -cav, 1.0)
    for x, z in HB.HEAD_BOLTS[:3]: d = SD.smax(d, 15.7 - np.hypot(P2[:, 0] - x * 1e3, P2[:, 1] - z * 1e3), 1.0)              # проход шайб и головок болтов головки
    return d


def build_cover(step=1.5):
    g = SD.Grid((0, 0, HT), _E, (-0.092, -0.084, -0.004), (0.092, 0.172, 0.099), step / 1e3); bm = g.mesh_fn(cover_field, 1e3); t = HT * 1e3
    c = bmesh.new(); _slab(c, -150, 150, -200, 220, t - 30, t + 0.02); GC.bool_mf(bm, GC._norm(c)); V = [GC._vol(bm)]
    c = bmesh.new(); _ring(c, C["seal_out"], C["seal_in"], t - 3.0, t + 4.6); GC.bool_mf(bm, GC._norm(c))                                         # канавка прокладки
    _drill(bm, [((x, t + EAR_H + 1, z), -Y, 4.6, EAR_H + 5) for x, z in COVER_EARS] + [((COVER_BOSS[0], t + BOSS_H, COVER_BOSS[1]), -Y, 3.40, 22.0)]); V.append(GC._vol(bm)); return bm, V


def _ring(bm, po, pi, h0, h1):
    """Кольцевая призма между двумя контурами (мм, x–z) на высотах h0…h1: стенки — квадратами, торцы — точной триангуляцией."""
    from mathutils.geometry import tessellate_polygon
    po, pi = (X_.rpoly(X_.ccw([tuple(q) for q in p]), 9.0, 4) for p in (po, pi)); T = tessellate_polygon([[Vector((*p, 0)) for p in po], [Vector((*p, 0)) for p in pi]])
    L = [[bm.verts.new((x / 1e3, -z / 1e3, h / 1e3)) for x, z in list(po) + list(pi)] for h in (h0, h1)]
    for t in T:
        for v in L: bm.faces.new([v[i] for i in t])
    for o, m in ((0, len(po)), (len(po), len(pi))):
        for k in range(m): bm.faces.new((L[0][o + k], L[0][o + (k + 1) % m], L[1][o + (k + 1) % m], L[1][o + k]))


# ------------------------------ траверса 6210-41-5620 ------------------------------
def crosshead_field(Q):
    """Местные оси: u вдоль клапанов, w поперёк, h от площадки под носок вниз (отрицательно), мм; фото 5620-07/-09 (0,159 мм/пкс)."""
    u, h = Q[:, 0], Q[:, 2]
    d = np.minimum(SD.cyl(Q, (-30.85, 0, 0), 2, 9.0, -20.9, 0.0, 1.2), np.maximum(SD.cyl(Q, (30.85, 0, 0), 2, 9.0, -20.9, 0.0, 1.2), (u - 14.0) * 0.4 + h * 0.917))
    d = SD.smin(d, SD.box(Q, (0, 0, -9.7), (30.0, 5.5, 6.2), 2.0), 3.0); d = SD.smin(d, SD.box(Q, (0, 0, -7.0), (11.7, 8.0, 7.0), 1.5), 3.0)
    return SD.smin(d, SD.cyl(Q, (0, 0, 0), 2, 7.9, -61.0, -5.0, 1.0), 5.0)


def _crosshead(kind):
    a, b = [Vector((x, 0, z)) for k, x, z in VALVES if k == kind]; c = Vector((GUIDES[kind][0], 0, GUIDES[kind][1])); e = (b - a).normalized(); return c, e


Y_PAD = Y_TIP + 0.0143                                   # площадка под носок: торцы клапанов в гнёздах приливов на 8 мм


# ------------------------------ сетки из запаса ------------------------------
def cached(kind):
    """Сетка отливки ("head"), крышки ("cover") или траверсы ("cross") из папки HD785_CACHE, если код не менялся; иначе строится."""
    h = hashlib.sha256()
    for f in ("hd785_head.py", "hd785_sdf.py", "data/head_6266-11-1100.json"): h.update(open(os.path.join(_HERE, f), "rb").read())
    h.update(repr((HB.HEAD_BOLTS, HB.HEAD_DOWELS, HB.HEAD_PIPE, HB.PUSH)).encode())
    d = os.environ.get("HD785_CACHE") or os.path.join(tempfile.gettempdir(), "hd785_cache"); os.makedirs(d, exist_ok=True)
    fn = os.path.join(d, "hh_%s_%s.npz" % (kind, h.hexdigest()[:16])); bm = bmesh.new()
    if not os.path.exists(fn):
        if kind == "cross":
            b = SD.Grid((0, 0, 0), _E, (-0.041, -0.010, -0.062), (0.041, 0.010, 0.001), 0.0008).mesh_fn(crosshead_field, 1e3)
            _drill(b, [((0, -61.0, 0), Y, 5.55, 52.0), ((-30.85, -22.3, 0), Y, 5.5, 8.0), ((-30.85, 0, 0), -Y, 4.25, 25.0), ((30.85, -22.3, 0), Y, 5.5, 8.0)]); V = [GC._vol(b)]
        else: b, V = build_casting() if kind == "head" else build_cover()
        print("отливка", kind, "объёмы, л:", ["%.4f" % (v * 1e3) for v in V], flush=True); bmesh.ops.triangulate(b, faces=b.faces); b.verts.index_update()
        vv = np.array([v.co for v in b.verts], np.float64); ff = np.array([[v.index for v in q.verts] for q in b.faces], np.int32); b.free()
        _, inv, cnt = np.unique(np.sort(ff, axis=1), axis=0, return_inverse=True, return_counts=True)
        if (cnt > 2).any(): raise RuntimeError("отливка %s: грань повторена больше двух раз" % kind)
        np.savez_compressed(fn, v=vv, f=ff[cnt[inv.ravel()] == 1])
    z = np.load(fn); vv, ff = z["v"], z["f"]; vs = {i: bm.verts.new(vv[i]) for i in np.unique(ff).tolist()}       # массивы читаются один раз
    for q in ff.tolist(): bm.faces.new([vs[i] for i in q])
    return bm


# ------------------------------ детали ------------------------------
def _new(coll, M, tag, bm, mat="steel", rho=RHO_ST, smooth=True):
    return HF._obj(coll, M, tag, bm, mat, rho, smooth)


def _hexnut(bm, base, a, ri, af, h):
    HF._rev(bm, base, a, [(ri, 0), (af / math.sqrt(3), 0), (af / math.sqrt(3), h), (ri, h)], 6)


def _bolt12(bm, p, d, L, hh, df, dh):
    """Болт головки с 12-гранной головкой и фланцем (фото 6217-11-1610 / 1620): p — опорная плоскость, стержень вниз на L."""
    p = Vector(p); HG.solid_rev(bm, p, Y, [(df / 2 - 0.0008, 0), (df / 2, 0.0008), (df / 2, 0.0040), (dh / 2 + 0.0014, 0.0078), (dh / 2 - 0.001, 0.0080)], 48)
    n = 24; pr = [(dh / 2 if k % 2 == 0 else dh / 2 * 0.92) for k in range(n)]; y0, y1 = 0.0078, hh
    R = [[bm.verts.new(HF._bl(p + Vector((r * s * math.cos(2 * math.pi * k / n), y, r * s * math.sin(2 * math.pi * k / n))))) for k, r in enumerate(pr)] for y, s in ((y0, 1), (y1 - 0.0015, 1), (y1, 0.9))]
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
    for A, B in zip(R, R[1:]):
        for k in range(n): bm.faces.new((A[k], B[k], B[(k + 1) % n], A[(k + 1) % n]))
    t = bmesh.new(); HF._bolt(t, p, Y, d, L); t.verts.ensure_lookup_table()                     # стержень с резьбой — от общего болта, без его головки
    isl = SD_islands(t); keep = min(isl, key=lambda g: min(v.co.z for v in g)); bmesh.ops.delete(t, geom=[v for g in isl if g is not keep for v in g], context="VERTS")
    me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def SD_islands(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, g = [v], []; seen.add(v)
        while st:
            a = st.pop(); g.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        out.append(g)
    return out


def _spring(coll, M, tag, x, z, y0, y1, R, w, turns):
    """Пружина с поджатыми опорными витками."""
    n = int(turns * 28); a, b = y0 + w, y1 - w; e = 1.0; pts = []
    for k in range(n + 1):
        t = turns * k / n; s = 0.0 if t < e else 1.0 if t > turns - e else (t - e) / (turns - 2 * e); q = w * 2.02
        y = a + min(t, e) * q * 0.5 + s * (b - a - q) + max(t - turns + e, 0.0) * q * 0.5; pts.append((x + R * math.cos(2 * math.pi * t), y, z + R * math.sin(2 * math.pi * t)))
    o = mlib.tube(coll, tag, pts, w, M["steel"], seg=10); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); o["mass"] = float(HB._vol(o) * RHO_ST); return o


def _gasket(bm):
    from shapely.geometry import Polygon, Point
    p = Polygon(X_.rpoly([(x, z) for x, z in C["gasket"]], 2.0, 3)).difference(Point(0, 0).buffer(75.7, 48))
    H = [(x * 1e3, z * 1e3, 9.1) for x, z in HB.HEAD_BOLTS] + [(HB.HEAD_PIPE[0] * 1e3, HB.HEAD_PIPE[1] * 1e3, 16.5), (*(1e3 * q for q in SMALL_BOLT), 5.0), (62.8, 96.5, 4.7), (50.7, 110.7, 3.5), (-55.6, -90.1, 4.2)]
    H += [(x, z, r + 0.9) for x, z, r in WATER]
    for x, z, r in H: p = p.difference(Point(x, z).buffer(r, 12))
    for q in _oil_ports(): p = p.difference(q)
    _flat(bm, p, 0.0, G)


def _oil_ports():
    """Овальное окно штанги и дуговой паз прокладки (фото 6210-17-1814): контуры, мм."""
    from shapely.geometry import Point, LineString
    from shapely.affinity import scale, translate
    return translate(scale(Point(0, 0).buffer(12.9, 16), 1.0, 17.2 / 12.9), -36.0, 127.1), LineString([(5.4 + 16.5 * t, 96.0 - 1.4 * abs(t) ** 2) for t in (-1, -.5, 0, .5, 1)]).buffer(6.15, 8)


def _flat(bm, p, h0, h1):
    """Пластина с отверстиями (shapely, x–z, мм) между высотами h0 и h1, м."""
    from mathutils.geometry import tessellate_polygon
    p = max(p.geoms, key=lambda q: q.area) if p.geom_type != "Polygon" else p; R = [list(p.exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in p.interiors]
    T = tessellate_polygon([[Vector((*q, 0)) for q in r] for r in R]); F = [q for r in R for q in r]; L = [[bm.verts.new((x / 1e3, -z / 1e3, h)) for x, z in F] for h in (h0, h1)]; o = 0
    for t in T:
        for v in L: bm.faces.new([v[i] for i in t])
    for r in R:
        m = len(r)
        for k in range(m): bm.faces.new((L[0][o + k], L[0][o + (k + 1) % m], L[1][o + (k + 1) % m], L[1][o + k]))
        o += m


def _templates(coll, M):
    T = []; add = lambda o, pn, fig=FIG_HEAD: T.append((o, pn, fig)); mv = lambda k: T[-1][0].__setitem__("mv", k)
    def rev(tag, pn, p, prof, seg=48, mat="steel", rho=RHO_ST, solid=False, fig=FIG_HEAD):
        bm = bmesh.new(); (HG.solid_rev if solid else HF._rev)(bm, Vector(p), Y, [(r / 1e3, t / 1e3) for r, t in prof], seg); add(_new(coll, M, tag, bm, mat, rho), pn, fig)
    add(_new(coll, M, "head_body", cached("head"), "steel", RHO_CI), "(без номера) Head")
    g = G * 1e3; fl = H_FL
    for kind, vx, vz in VALVES:
        rp, rv, ro = (1e3 * q for q in VDIM[kind]); P = lambda y: (vx, y, vz)
        rev("valve_insert", "6216-11-1330" if kind == "in" else "6217-11-1321", P(0), [(rv + 0.35, 3.0), (ro - 0.6, 3.0), (ro, 3.6), (ro, 10.9), (rp, 10.9), (rp, 4.35 + rv - rp), (rv + 0.35, 4.0)], 64)
        f, tip = 0.0, L_VALVE * 1e3; rs = R_STEM * 1e3
        prof = [(rv - 0.4, f), (rv, f + 0.4), (rv, f + 2.1), (rp - 0.6, f + 2.1 + rv - rp + 0.6)] + [(rs + (rp - 0.6 - rs) * math.exp(-t / 6.5), f + 2.7 + rv - rp + t) for t in (1.5, 3, 5, 7.5, 11, 15, 20, 27)]
        prof += [(rs, f + 40), (rs, tip - 11.0), (rs - 0.9, tip - 10.4), (rs - 0.9, tip - 8.2), (rs, tip - 7.6), (rs, tip - 0.8), (rs - 0.8, tip)]
        rev("valve", "6217-41-4110" if kind == "in" else "6215-41-4220", P(Y_FACE), prof, 48, solid=True); mv(kind)
        r = R_GUIDE * 1e3; q0, q1 = Y_GUIDE0 * 1e3, Y_GUIDE1 * 1e3
        rev("valve_guide", "6266-16-1440", P(0), [(5.03, q0), (r - 1, q0), (r, q0 + 1), (r, q1 - 10.5), (6.8, q1 - 10), (6.8, q1 - 5.6), (6.1, q1 - 5.2), (6.1, q1 - 4.0), (6.8, q1 - 3.6), (6.8, q1 - 0.8), (6.2, q1), (5.03, q1)], 32)
        rev("spring_seat_lower", "6217-41-4531", P(fl), [(8.7, 0), (20.0, 0), (20.0, 2.6), (19.6, 3.0), (15.0, 3.0), (15.0, 4.3), (10.7, 4.3), (10.7, 6.0), (8.7, 6.0)], 48)
        rev("stem_seal", "6217-41-4540", P(Y_GUIDE1 - 0.0100), [(6.85, 0), (9.7, 0), (9.7, 10.0), (8.6, 11.5), (8.2, 14.0), (7.2, 15.0), (5.05, 15.0), (5.05, 12.5), (6.0, 11.0), (6.0, 10.2), (6.85, 10.2)], 36, "rubber", RHO_RB)
        for R_, w, n, pn, tag, a, b in ((17.3, 2.15, 7.5, "6210-41-4430", "valve_spring_outer", fl + 0.0031, Y_RET - 0.0001), (12.2, 1.35, 10.0, "6210-41-4440", "valve_spring_inner", fl + 0.0044, Y_RET - 0.0026)):
            add(_spring(coll, M, tag, vx, vz, a, b, R_ / 1e3, w / 1e3, n), pn); T[-1][0]["spr"] = kind
        rev("spring_seat_upper", "6210-41-4510", P(Y_RET), [(7.2, 2.0), (6.05, -10.6), (10.0, -10.6), (10.7, -9.9), (10.7, -2.5), (15.0, -2.5), (15.0, 0), (20.0, 0), (20.0, 1.6), (19.6, 2.0)], 48); mv(kind)
        for s in (0, 1):                                 # сухари: половины конуса с буртиком в канавке стержня
            bm = bmesh.new(); n = 12; y0 = Y_RET - 0.0098; y1 = Y_RET + 0.0018; gy = Y_TIP - 0.0094; ring = []; ra = lambda y: 0.00600 + (y - y0) * (0.00115 / 0.0126)
            for k in range(n + 1):
                a = math.pi * s + 0.06 + (math.pi - 0.12) * k / n; pr = [(0.00503, y0), (ra(y0), y0), (ra(y1), y1), (0.00503, y1), (0.00503, gy + 0.0010), (0.00415, gy + 0.0008), (0.00415, gy - 0.0008), (0.00503, gy - 0.0010)]
                ring.append([bm.verts.new(HF._bl(Vector((vx + r * math.cos(a), y, vz + r * math.sin(a))))) for r, y in pr])
            for k in range(n):
                for q in range(8): bm.faces.new((ring[k][q], ring[k][(q + 1) % 8], ring[k + 1][(q + 1) % 8], ring[k + 1][q]))
            bm.faces.new(ring[0][::-1]); bm.faces.new(ring[-1]); add(_new(coll, M, "valve_cotter", bm), "6136-41-4520"); mv(kind)
    for kind in ("ex", "in"):                            # траверса со штифтом, винтом и контргайкой (сторона винта — ОЦЕНКА)
        c, e = _crosshead(kind); f = e.cross(Y); m = Matrix(((e.x, f.x, 0, c.x), (-e.z, -f.z, 0, -c.z), (0, 0, 1, Y_PAD), (0, 0, 0, 1)))      # Blender: u, w, h
        if m.to_3x3().determinant() < 0: m = Matrix(((e.x, -f.x, 0, c.x), (-e.z, f.z, 0, -c.z), (0, 0, 1, Y_PAD), (0, 0, 0, 1)))
        p = (c.x, 0, c.z); y0 = H_FL * 1e3 - 19.5; y1 = Y_PIN * 1e3
        rev("guide_crosshead", "6210-11-1140", p, [(4.8, y0), (5.5, y0 + 0.8), (5.5, y1 - 1.2), (4.3, y1)], 32, solid=True)
        bm = cached("cross"); bm.transform(m); add(_new(coll, M, "crosshead", bm), "6210-41-5620"); mv(kind); s = c - e * 0.03085
        bm = bmesh.new(); t = Y_PAD - 0.0143; HF._bolt(bm, (s.x, Y_PAD + 0.0120, s.z), Y, 0.010, Y_PAD + 0.0120 - t); bm.verts.ensure_lookup_table()
        isl = SD_islands(bm); keep = min(isl, key=lambda q: min(v.co.z for v in q)); bmesh.ops.delete(bm, geom=[v for q in isl if q is not keep for v in q], context="VERTS")
        add(_new(coll, M, "crosshead_screw", bm), "6210-41-5641"); mv(kind)
        bm = bmesh.new(); _hexnut(bm, (s.x, Y_PAD, s.z), Y, 0.0050, 0.017, 0.0085); add(_new(coll, M, "crosshead_nut", bm), "6162-43-5630"); mv(kind)
    cup = [(10.1, -1.0), (10.1, 5.0), (8.9, 6.0), (7.0, 6.0), (7.0, 4.6), (8.3, 4.6), (8.7, 4.0), (8.7, -1.0)]; r = PLUG_R * 1e3
    def cupb(p, a):                                      # заглушка-стакан Ø20,2 × 6 дном наружу (фото 6162-13-1150)
        bm = bmesh.new(); HG.solid_rev(bm, Vector(p) / 1e3, a, [(q / 1e3, t / 1e3) for q, t in [(r - 1.8, -1.6), (r - 1.6, -6.0), (r, -6.0), (r, -1.2), (r - 1.2, 0.0), (0.4, 0.0)]], 40); return bm
    for x, z in PLUGS_TOP: add(_new(coll, M, "plug_expansion", cupb((x, H_FL * 1e3 - 1.0, z), Y)), "6162-13-1150")
    for z, h, n in PLUGS_FRONT: a = Vector((n[0], 0, n[1])).normalized(); add(_new(coll, M, "plug_expansion", cupb(Vector((front_x(z), h, z)) - a * 1.0, a)), "6162-13-1150")
    for tag, pn, p, a, d in (("plug_taper", "07043-70108", TAPER_P, X, 0.0097), ("plug_stocking", "708-21-12541", STOCK_P, Z, 0.0080)):       # второе место пробки 9 — НЕТ ДАННЫХ
        bm = bmesh.new(); FST.stud(bm, Vector(p) - a * 0.0110, a, d, 0.0100, conv=HF._bl, socket=0.0045); add(_new(coll, M, tag, bm), pn)
    px, pz = HB.HEAD_PIPE
    rev("pipe", "6210-11-1150", (px, 0, pz), [(10.6, -7.8), (12.5, -7.8), (12.5, 12.0), (11.4, 14.0), (11.4, 72.0), (12.5, 74.0), (12.5, 85.0), (10.6, 85.0)], 40)
    bm = bmesh.new(); HF._oring(bm, (px, -0.00137, pz), Y, 0.0252, 0.00135); add(_new(coll, M, "pipe_oring", bm, "rubber", RHO_RB), "07000-73025")
    bm = bmesh.new(); _gasket(bm); add(_new(coll, M, "gasket_head", bm, "steel_light", RHO_ST, False), "6210-17-1814")
    W4 = WATER[1:]
    for pn, tag, L in (("6210-11-1962", "grommet_water", [(*WATER[0][:2], 9.6, 10.25)]), ("6210-11-1952", "grommet_water", [(x, z, q + 0.45, q + 0.88) for x, z, q in W4]), ("6210-11-1940", "grommet_water", [(x, z, q, q + 0.43) for x, z, q in W4]),
                       ("6210-11-1831", "grommet_oil", [(px * 1e3, pz * 1e3, 13.5, 16.45)])):
        for x, z, a, b in L: rev(tag, pn, (x / 1e3, 0, z / 1e3), [(a, 0.02), (b, 0.02), (b, g - 0.02), (a, g - 0.02)], 36, "rubber", RHO_RB)
    for (tag, pn, w), q in zip((("grommet_oil", "6210-11-1820", 2.9), ("grommet_oil", "6210-11-1840", 2.0)), _oil_ports()):              # какое из двух колец в каком окне — ОЦЕНКА
        bm = bmesh.new(); _flat(bm, q.buffer(-0.03).difference(q.buffer(-w)), 0.00002, G - 0.00002); add(_new(coll, M, tag, bm, "rubber", RHO_RB, False), pn)
    for k, (lx, lz) in enumerate(HB.HEAD_BOLTS):         # 1610: длина под головкой 206,7, 1620: 169 [Ф]; шайба 5 мм
        y = HT if k < 3 else H_LOW; rev("head_washer", "01643-51645", (lx, y, lz), [(8.6, 0), (14.6, 0), (15.0, 0.4), (15.0, 4.6), (14.6, 5.0), (8.6, 5.0)], 36)
        bm = bmesh.new(); _bolt12(bm, (lx, y + 0.005, lz), 0.016, 0.2067 if k < 3 else 0.1690, 0.0220, 0.0287, 0.0200); add(_new(coll, M, "head_bolt", bm), "6217-11-1610" if k < 3 else "6217-11-1620")
    bm = bmesh.new(); HF._bolt(bm, (SMALL_BOLT[0], 0.0120, SMALL_BOLT[1]), Y, 0.010, 0.020); add(_new(coll, M, "head_bolt_small", bm), "01438-01020")
    bm = bmesh.new(); _ring(bm, X_.offset(C["seal_out"], 0.15), X_.offset(C["seal_in"], -0.15), HT * 1e3, HT * 1e3 + 4.5); add(_new(coll, M, "cover_gasket", bm, "rubber", RHO_RB, False), "6217-11-8830", FIG_COVER)
    add(_new(coll, M, "head_cover", cached("cover"), "steel_light", RHO_AL), "6217-11-8110", FIG_COVER); ears = []
    for x, z in COVER_EARS: bm = bmesh.new(); HF._bolt(bm, (x / 1e3, HT + EAR_H / 1e3, z / 1e3), Y, 0.008, 0.055); ears.append(_new(coll, M, "cover_bolt", bm))
    return T, ears


def head_matrix(sgn, i):
    """Матрица «местные оси головки → двигатель» (в осях Blender)."""
    return HB.deck_matrix(sgn, i)


# по каталогу болтов 01435-00855 — 32 на 36 сквозных ушек: 4 места заняты длинными болтами кронштейнов других рисунков (какие именно — ОЦЕНКА)
EAR_TAKEN = {(1, 1), (1, 4), (-1, 1), (-1, 4)}
ASSY = ("head_body", "valve", "spring_seat", "stem_seal", "guide_crosshead", "crosshead", "plug_", "pipe")          # состав для сверки с массой [М]


def build_heads(coll, M, lifts=None, only=None):
    """12 головок; only — список (ряд, номер) для пробы; lifts — подъёмы клапанов по распредвалу."""
    tmp = bpy.data.collections.new("_head_tmp"); bpy.context.scene.collection.children.link(tmp); T, ears = _templates(tmp, M); sub = sum(float(o["mass"]) for o, pn, fig in T if o.name.split(".")[0].startswith(ASSY))
    print("головка в сборе (поз. 1–18, траверсы): %.2f кг, по мануалу %.0f; отливка %.2f" % (sub, HEAD_ASSY_MASS, float(T[0][0]["mass"])))
    for sgn in (1, -1):
        for i in range(HB.NBANK):
            if only and (sgn, i) not in only: continue
            m = head_matrix(sgn, i)
            for t, pn, fig in T:
                o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = m
                if lifts and "mv" in t.keys(): o.matrix_world = m @ Matrix.Translation((0, 0, -lifts[(sgn, i, t["mv"])]))          # клапан, тарелка, сухари, траверса — вниз
                elif lifts and "spr" in t.keys():        # пружина сжимается от нижней тарелки
                    y0 = H_FL + 0.0031; f = 1.0 - lifts[(sgn, i, t["spr"])] / (Y_RET - y0); o.matrix_world = m @ Matrix.Translation((0, 0, y0)) @ Matrix.Diagonal((1, 1, f, 1)) @ Matrix.Translation((0, 0, -y0))
                tag = t.name.split(".")[0]; HW._fig(fig); HW._mark(o, tag, pn, float(t["mass"]))
            HW._fig(FIG_COVER)
            for k, t in enumerate(ears):
                if k == 2 and (sgn, i) in EAR_TAKEN: continue
                o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = m; HW._mark(o, "cover_bolt", "01435-00855", float(t["mass"]))
    for t in [q[0] for q in T] + ears: bpy.data.objects.remove(t, do_unlink=True)
    bpy.data.collections.remove(tmp); return coll
