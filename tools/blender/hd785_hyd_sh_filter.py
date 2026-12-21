"""Насос рулевого и подъёма → фильтры ВД — H3410-036007 (рис. 396), 41 позиция.

Таблица размеров и источники — docs/measure/hyd_steer_hoist.md (разделы «Main Frame Bracket», «Фильтр ВД», «Рис. 396 — сборка»).
Схема по рис. 396 (сверено при увеличении 20.12.2026):
  кронштейны 14 (561-87-85160) и 15 (561-87-85170) — гнутые полосы: вертикальная полка с 3 отверстиями под болты 35 на кронштейне
  рамы 561-84-82820, длинная консоль НАД плитой 16; плита 16 (561-87-85151) подвешена под консолями болтами 17 снизу в приварные
  гайки; фильтры 5 (581-91-19110) висят под плитой на U-болтах 9 (гайки 13 с шайбами 12 сверху плиты); вход фильтра — торец головки
  (рукава 1 / 4 с коленами, полуфланцы 3, болты 10), выход — торец стакана: блоки 19 / 22 стяжными болтами 20 / 23; на верхнем порту
  блоков — полуфланцы 33 с болтами 10 (рукава группы H0100-011017 — следующий узел); реле давления 25 на блоке 22 под крышкой 27;
  кронштейн 34 под плитой — клипса 30 жгута реле, хомут 26.
  Фильтр (деталь A): головка с наружной резьбой, кольцо 6 и защитное 7 на хвостовике, элемент 8, стакан с внутренней резьбой.
  На насосе: проставки 37 (07373-31400) с кольцами 41 на напорных портах носителей, головки рукавов — полуфланцы 38, болты 39.
Рукава 1 (561-87-81920) и 4 (561-87-81912) — колена 90° на обоих концах по komatsu.com; длины в сборе по каталогу 1150 / 1260 мм,
  в модели 703 / 880 мм — укорочены по указанию заказчика 21.12 (аккуратная трасса без петель, ОТКЛОНЕНИЕ ОТ КАТАЛОГА); конструкция
  4SH −24 компактная (ОЦЕНКА): форма — hd785_hose.solve_rod (упругий стержень: EI, вес с маслом, заделка по оси колена).
Место фильтров — по схеме 9JY03222 (X 0,66…0,93, Y −1,22…−1,48, ±0,1 м) над левым лонжероном; колена у фильтров — вверх (рис. 396:
  рукава входят в головки сверху). Перебор (hyd_steer_hoist.md, «Раскладка рукавов»): фильтры снаружи (X 1,10 / 1,24, колена внутрь) —
  рукава проходят друг сквозь друга (оси в 9…30 мм); снаружи с коленами вверх (X 0,94 / 1,08) — полки кронштейнов 14 / 15 в фильтре.
  Принято по схеме: зазор между рукавами 140 мм, НО радиус изгиба 142 мм меньше MBR 280 (ОЦЕНКА класса рукава) — НЕ ПОДТВЕРЖДЕНО.
Мир — оси сцены самосвала (м): X — влево (наружу левого борта), Y — назад, Z — вверх.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
import hd785_hose as HS  # noqa: E402

FIG = "H3410-036007"
# ---------------------------------------------------------------- таблица (hyd_steer_hoist.md, «Рис. 396 — сборка»), мир, м
X_MFB = 0.920                                              # наружная грань кронштейна рамы 561-84-82820 (лучи в сцене, Z 1,54…1,84)
X_LIP, Z_LIP = 0.950, (1.845, 1.870)                       # верхняя полка кронштейна рамы выступает до X 0,950
PIN14 = (-1.380, 1.701)                                    # штифт рамы 04020-01842 (Y, Z): Ø18, выступает до X 0,950 — фиксирует 14
X_UP = 0.962                                               # отогнутая верхняя часть полок 14 / 15 (мимо полки рамы, зазор 3 мм)
Z_JOG = (1.800, 1.840)                                     # отгиб полок 14 / 15
Y_MFB, Z_MFB = (-1.40, -1.07), (1.53, 1.87)
M20_MFB = [(-1.08, 1.60), (-1.08, 1.80), (-1.32, 1.60), (-1.32, 1.80)]   # болты M20 кронштейна рамы (Y, Z) — не занимать
F_D, F_L = 0.113, 0.243                                    # фильтр 581-91-19110 (9JY04138: 1,40 пкс/мм)
F_X = (0.715, 0.865)                                       # оси фильтров k = 0 / 1 (схема 9JY03222: X 0,66…0,93); шаг 150 —
                                                           # шайбы соседних U-болтов (Ø21) расходятся на 5,4 мм
F_Y0 = -1.48                                               # торец головки (вход), схема 9JY03222: Y −1,48
F_Z = 2.015                                                # ось фильтров: лонжерон за Y −1,50 поднимается 12,5° (RAIL_TOP: 1,943
                                                           # у торца стакана Y −1,237, 1,959 у конца блока) — низ блока на 11 мм выше
PL = dict(x=(0.635, 0.947), y=(-1.475, -1.245), z=(F_Z + F_D / 2, F_Z + F_D / 2 + 0.009))   # плита 16, t 9 (ОЦЕНКА)
BR_Y = {14: -1.374, 15: -1.272}                            # оси кронштейнов 14 / 15 (полоса 45 мм) — между болтами M20 рамы
BR_W, BR_T = 45.0, 9.0                                     # полоса кронштейна, мм (ОЦЕНКА по рис. 396)
BR_X1 = 0.645                                              # конец консолей (консоль от полки на раме внутрь, над плитой)
BR_Z0 = 1.60                                               # низ полки на кронштейне рамы
B35_Z = {14: (1.625, 1.660, 1.775), 15: (1.640, 1.710, 1.780)}   # болты 35 (у 14 — мимо штифта Z 1,70)
B17_X = (0.655, 0.79, 0.93)                                # болты 17 (в приварные гайки консоли): головки под плитой — мимо
                                                           # фильтров (снаружи, между ними)
UB_Y = (-1.460, -1.320)                                    # U-болты 9 (на воротнике головки и на стакане)
UB_R = F_D / 2 + 0.005 + 0.0003                            # средняя линия U-болта M10
BLK_L = {0: 70.0, 1: 75.0}                                 # блоки 19 / 22 вдоль оси, мм (ОЦЕНКА по болтам M12×90 / ×95)
BLK_HX, BLK_Z = 48.0, (-45.0, 50.0)                        # блок: ±48 по X, −45…+50 по Z от оси фильтра (ОЦЕНКА)
HOSE_SPEC = ("4SH-C", 24)
HOSE_L_CAT = (1.150, 1.260)                                # длина в сборе 561-87-81920 / 81912 по каталогу (komatsu.com)
HOSE_L = (0.703, 0.880)                                    # ОТКЛОНЕНИЕ ОТ КАТАЛОГА по указанию заказчика 21.12: укорочены под
                                                           # аккуратную трассу (с каталожной длиной лишние 0,45 / 0,38 м — петли)
FIT_DROP, FIT_LEN = 0.070, 0.100                           # колено 90° фланцевое 1½": вынос от фланца, стебель до начала гибкой части
HEAD_R, HEAD_T = 30.15, 14.2                               # головка SAE J518 код 61 1½": Ø60,3 × 14,2
SF_H, SF_GAP = 23.4, 1.0                                   # полуфланец 07371-31465: высота над стыком, зазор до порта
S1, S2 = 35.7, 69.9                                        # шаг отверстий код 61 1½" (короткий / длинный)
OR_A = (23.8, 3.5)                                         # кольцо 07000-A3048 / B3048: внутр. R, сечение (ОЦЕНКА)
PORTS = [(225.0, "carrier1"), (453.0, "carrier2")]          # напорные порты насоса (p, мм) — hd785_pto_pumps (car1/car2 pm)
SPACER_T = 12.0                                            # проставка 07373-31400 (по стопке болта 39 M12×50: 11,4 мм в насос)
HOSE_DIR = {0: ((-7.6,), (30.0,)), 1: ((16.0,), (30.0,))}   # колено у насоса: угол от +X к +Y; у фильтра: от −X вверх (90° — вверх)
# 21.12 (заказчик, IMG_2620: «шланги страшно торчат», «если нужно — укороти, главное эстетично и аккуратно»): было 30° / 0° у насоса,
# 90° (вверх) у фильтров и длины по каталогу — петли-«свечки» до Z 2,33 / 2,39, R 134 / 148 мм. Перебор поворотов и длин
# (hd785_hose.solve_rod): колено у насоса — точно на свой фильтр, у фильтра — 30° вверх к насосу, длина по плавной трассе:
# рукава почти прямые, верх Z 2,14 / 2,16, R 150 / 265 мм (MBR 280 — у рукава 1 не выполняется, ОЦЕНКА класса).
STATE = os.path.join(HERE, "data", "hyd_sh_filter_hoses.json")


def pump_port(k):
    """Точка и нормаль напорного порта k (мир); длинный шаг отверстий — вдоль r насоса (Т15)."""
    pm, _ = PORTS[k]
    O, ep, eq, er = PP.frame("sh")
    return PP.W("sh", pm, 116.0, 39.0), eq


def _orth(d, n):
    d = np.asarray(d, float) - np.dot(d, n) * np.asarray(n, float)
    return d / np.linalg.norm(d)


def hose_dirs(k):
    a = math.radians(HOSE_DIR[k][0][0])
    b = math.radians(HOSE_DIR[k][1][0])
    return (math.cos(a), math.sin(a), 0.0), (-math.cos(b), 0.0, math.sin(b))


def ends_variant(k, dp, df, inlet="front"):
    """Концы гибкой части рукава k: колена 90° на насосе (выход dp) и на входном торце фильтра (выход df).
    Направления ортогонализуются к нормали фланца (колено ровно 90°)."""
    P, n = pump_port(k)
    dp = _orth(dp, n)
    A = P + n * (SPACER_T / 1000.0 + FIT_DROP) + dp * FIT_LEN
    if inlet == "front":
        C, nf = np.array([F_X[k], F_Y0, F_Z]), np.array([0.0, -1.0, 0.0])
    else:
        C, nf = np.array([F_X[k], F_Y0 + F_L, F_Z]), np.array([0.0, 1.0, 0.0])
    df = _orth(df, nf)
    B = C + nf * FIT_DROP + df * FIT_LEN
    return A, dp, B, df


def solve_final(write=True, log=print):
    """Рукава 1 / 4 при принятых направлениях колен — без соседей (зазоры — по монтажному листу)."""
    spec = HS.Spec(*HOSE_SPEC)
    res = {"spec": spec.props(), "hoses": []}
    for k, pn in enumerate(("561-87-81920", "561-87-81912")):
        dp, df = hose_dirs(k)
        A, dA, B, dB = ends_variant(k, dp, df)
        L = HOSE_L[k] - 2 * (FIT_DROP + FIT_LEN)
        X, rep = HS.solve_rod(A, dA, B, dB, L, spec, ds=0.012, iters=400)
        log("рукав %s: хорда %.3f, гибкая часть %.3f м, R мин %.0f мм (MBR %.0f), ошибка конца %.2f мм" % (
            pn, np.linalg.norm(B - A), L, rep["min_bend_R_m"] * 1000, spec.mbr * 1000, rep["end_err_mm"]))
        res["hoses"].append({"pn": pn, "L": L, "pts": X.tolist(), "report": {k_: v for k_, v in rep.items() if np.isscalar(v)},
                             "A": A.tolist(), "dA": dA.tolist(), "B": B.tolist(), "dB": dB.tolist()})
    if write:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump(res, open(STATE, "w"), ensure_ascii=False, indent=1)
    return res


# ---------------------------------------------------------------- огибающая для монтажного листа
def _seg_env(P, pts, r):
    d = np.full(len(P), 1e9)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, SD.capsule(P, a, b, r))
    return d


def _box_env(P, lo, hi, r=0.002):
    lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
    return SD.box(P, (lo + hi) / 2, (hi - lo) / 2, r)


def _obox(P, C, E, half, r=0.002):
    """Повёрнутый брус: центр C, оси — столбцы E (мир), полуразмеры half (м)."""
    return SD.box((P - np.asarray(C, float)) @ np.asarray(E, float), (0.0, 0.0, 0.0), half, r)


def fitting_pts(P, n, d):
    """Средняя линия колена: головка → прямой участок над полуфланцем → гиб → стебель (м)."""
    P, n, d = (np.asarray(v, float) for v in (P, n, d))
    h0 = (SF_H + 1.0) / 1000.0
    Rb = FIT_DROP - h0
    pts = [P, P + n * h0]
    for t in np.linspace(0, math.pi / 2, 13)[1:]:
        pts.append(P + n * (h0 + Rb * math.sin(t)) + d * (Rb - Rb * math.cos(t)))
    pts.append(P + n * FIT_DROP + d * 0.140)
    return np.array(pts)


def env_world(Wp):
    d = _box_env(Wp, (PL["x"][0], PL["y"][0], PL["z"][0]), (PL["x"][1], PL["y"][1], PL["z"][1]))
    for k, x in enumerate(F_X):
        d = np.minimum(d, SD.capsule(Wp, (x, F_Y0, F_Z), (x, F_Y0 + F_L, F_Z), F_D / 2 + 0.001))
        y0 = F_Y0 + F_L
        d = np.minimum(d, _box_env(Wp, (x - BLK_HX / 1e3, y0, F_Z + BLK_Z[0] / 1e3), (x + BLK_HX / 1e3, y0 + BLK_L[k] / 1e3, F_Z + BLK_Z[1] / 1e3 + 0.030)))
        for yu in UB_Y:
            d = np.minimum(d, _box_env(Wp, (x - UB_R - 0.011, yu - 0.011, F_Z - UB_R - 0.005), (x + UB_R + 0.011, yu + 0.011, PL["z"][1] + 0.020)))
    for b, yc in BR_Y.items():
        d = np.minimum(d, _box_env(Wp, (X_MFB, yc - BR_W / 2e3, BR_Z0), (X_MFB + BR_T / 1e3, yc + BR_W / 2e3, Z_JOG[0])))
        d = np.minimum(d, _box_env(Wp, (X_UP - BR_T / 1e3, yc - BR_W / 2e3, Z_JOG[1]), (X_UP, yc + BR_W / 2e3, PL["z"][1] + 0.085)))
        d = np.minimum(d, _box_env(Wp, (X_UP, yc - BR_W / 2e3, PL["z"][1]), (BR_X1, yc + BR_W / 2e3, PL["z"][1] + 0.080)))
    d = np.minimum(d, _box_env(Wp, (B17_X[1] - 0.012, BR_Y[15] - 0.0185, PL["z"][0] - 0.105), (B17_X[1] + 0.012, BR_Y[15] + 0.090, PL["z"][0])))  # 34, клипса
    xs = F_X[1] + BLK_HX / 1e3
    d = np.minimum(d, _box_env(Wp, (xs, F_Y0 + F_L + 0.010, F_Z - 0.045), (xs + 0.062, F_Y0 + F_L + 0.065, F_Z + 0.045)))   # реле + крышка
    if os.path.exists(STATE):
        S = json.load(open(STATE))
        spec = HS.Spec(*HOSE_SPEC)
        for k, h in enumerate(S["hoses"]):
            d = np.minimum(d, _seg_env(Wp, np.array(h["pts"]), spec.OD / 2 + 0.003))
            P, n = pump_port(k)
            P = P + n * SPACER_T / 1000.0
            d = np.minimum(d, _seg_env(Wp, fitting_pts(P, n, h["dA"]), 0.030))
            O_, ep, eq, er = PP.frame("sh")                    # проставка ±50 × ±29, полуфланцы ±47,5 × ±31, головки болтов до +35 мм
            d = np.minimum(d, _obox(Wp, P + n * (SF_H + 9.0 - SPACER_T) / 2000.0, np.stack([n, er, ep], 1),
                                    ((SF_H + 9.0 + SPACER_T) / 2000.0, 0.0505, 0.0315)))
            C = np.array([F_X[k], F_Y0, F_Z])
            d = np.minimum(d, _seg_env(Wp, fitting_pts(C, (0.0, -1.0, 0.0), h["dB"]), 0.030))
    return d


def env_m(P):
    Wp = np.stack([P[:, 2] / 1e3, P[:, 0] / 1e3 - 3.11, P[:, 1] / 1e3 + 1.7], 1)
    return env_world(Wp) * 1000.0


def draw_spec(side=1):
    return {"title": "Насос рулевого и подъёма → фильтры ВД, H3410-036007 (рис. 396): фильтры, плита, кронштейны, рукава 1 / 4",
            "zone": ((1200.0, 2150.0), (-80.0, 800.0), (120.0, 1450.0)),
            "env": env_m, "x_sec": 1650.0, "front_right": False, "self": ("hyd_sh_",),
            "contacts": {"bracket@561-84-82820": "полки кронштейнов 14 / 15 на кронштейне рамы (стык, болты 35)",
                         "pto_pump_sh_": "проставки 37 на напорных портах носителей (стык)"},
            "moving": {}}


# ================================================================ построение (Blender)
def build(coll, M):
    """Все 41 позиция рис. 396 → коллекция coll; возвращает список объектов. Детали-части одной позиции (слои рукава, муфты,
    колена, стакан фильтра) помечены sub = True: число основных объектов = числу штук по каталогу."""
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    HW._fig(FIG)
    out = []
    RHO_ST, RHO_FE, RHO_RB, RHO_PL = 7850.0, 7200.0, 1250.0, 950.0
    V3 = lambda p: Vector(tuple(float(c) for c in p))
    ex, ey, ez = np.eye(3)

    def ob(tag, pn, bm, mat, rho, sub=False):
        nm = "hyd_sh_%s" % tag
        o = HF._obj(coll, M, nm, bm, mat, rho, True)
        o = HW._mark(o, nm, pn, o["mass"])
        o["sub"] = bool(sub)
        out.append(o)
        return o

    def basis(a):
        a = np.asarray(a, float) / np.linalg.norm(a)
        r = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(a, r); u /= np.linalg.norm(u)
        return a, u, np.cross(a, u)

    def cast(O, ea, eb, ec, lo, hi, step, fn):
        """Поле в локальных осях (ea, eb, ec), мм → сетка (мир)."""
        E = np.stack([ea, eb, ec], 1)
        G = SD.Grid(np.asarray(O, float), E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
        P = G.P * 1000.0
        return G.mesh(fn(P[:, 0], P[:, 1], P[:, 2]) / 1e3)

    def rev(O, a, prof, nseg=96, closed=True, bm=None):
        a, u, v = basis(a)
        return PP.loft(bm or bmesh.new(), O, a, u, v, prof, nseg, closed)

    def rbox2(x, y, hx, hy, r):
        qx, qy = np.abs(x) - (hx - r), np.abs(y) - (hy - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def slab(d2, z, z0, z1, r=0.0):
        return SD.extrude(d2, z, z0, z1, r)

    def holes2(x, y, pts, R):
        d = np.full(x.shape, 1e9)
        for (hx, hy) in pts:
            d = np.minimum(d, np.hypot(x - hx, y - hy) - R)
        return d

    def bolt(tag, pn, seat, a, d, L):
        """Болт: опорный торец головки в seat, стержень вдоль a (м)."""
        bm = bmesh.new()
        FST.bolt(bm, V3(seat), V3(-np.asarray(a, float)), d, L)
        return ob(tag, pn, bm, "zinc", RHO_ST)

    def washer(tag, pn, p0, a, ri, ro, t):
        bm = bmesh.new()
        FST.ring_washer(bm, V3(p0), V3(a), ri, ro, t)
        return ob(tag, pn, bm, "zinc", RHO_ST)

    def oring(tag, pn, C, a, Rc, ra, rb, sub=False):
        """Кольцо: центр C, ось a, радиус средней линии Rc (м); сечение ra радиально, rb вдоль оси (мм)."""
        a, u, v = basis(a)
        pts = [C + Rc * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, 144, endpoint=False)]
        return ob(tag, pn, PP.sweep(bmesh.new(), pts, a, PP.ell_sec(ra, rb, 16), closed=True), "rubber", RHO_RB, sub)

    def pattern(l_ax, s_ax):
        """4 отверстия код 61 1½": длинный шаг по l_ax, короткий по s_ax (векторы, м на мм)."""
        return [(sl * S2 / 2, ss * S1 / 2) for sl in (-1, 1) for ss in (-1, 1)]

    # ------------------------------------------------------------ полуфланцы и болты на порту
    def split_flange(tag, pn, P, n, l, s, half, sub=False):
        """Полуфланец код 61 1½": стык на P (порт), нормаль n, длинная ось l; half = ±1 — сторона по s. Выточка под головку
        Ø60,9 до высоты головки, проход трубы R 21,5, 2 отверстия Ø13,5."""
        n, l, s = (np.asarray(v, float) for v in (n, l, s))
        z0, z1 = SF_GAP, SF_H

        def f(z, x, y):
            ys = y * half
            d = slab(rbox2(x, ys - 15.75, 47.5, 15.25, 7.0), z, z0, z1, 1.5)
            d = np.maximum(d, -(np.hypot(x, y) - 21.5))
            d = np.maximum(d, -np.maximum(np.hypot(x, y) - (HEAD_R + 0.3), z - HEAD_T))
            for sl in (-1, 1):
                d = np.maximum(d, -(np.hypot(x - sl * S2 / 2, ys - S1 / 2) - 6.75))
            return d
        return ob(tag, pn, cast(P, n, l, s, (z0 - 1, -50, -32), (z1 + 1, 50, 32), 0.6, f), "steel", RHO_ST, sub)

    def flange_set(key, P, n, l, s, pn_fl, pn_b, L_b, pn_w, n_fl):
        """Пара полуфланцев + 4 болта с шайбами на порту P (головка между ними)."""
        n, l, s = (np.asarray(v, float) for v in (n, l, s))
        for i, hf in enumerate((-1, 1)):
            split_flange("%s_flange%d" % (key, i), pn_fl, P, n, l, s, hf)
        for sl in (-1, 1):
            for ss in (-1, 1):
                q = P + (l * sl * S2 / 2 + s * ss * S1 / 2) / 1000.0
                washer("%s_washer" % key, pn_w, q + n * SF_H / 1000.0, n, 0.0065, 0.012, 0.0032)
                bolt("%s_bolt" % key, pn_b, q + n * (SF_H + 3.2) / 1000.0, -n, 0.012, L_b)

    # ------------------------------------------------------------ колено рукава (головка, гиб, буртик, ниппель)
    def fitting(tag, pn, P, n, d):
        n, d = np.asarray(n, float), np.asarray(d, float)
        bm = bmesh.new()
        # головка: торец с канавкой кольца 2, буртик под полуфланец, проход Ø32
        g0, g1 = OR_A[0] - 0.2, OR_A[0] + OR_A[1] + 0.3
        rev(P, n, [(0.0, 16.0), (0.0, g0), (2.6, g0), (2.6, g1), (0.0, g1), (0.0, HEAD_R - 0.8), (0.8, HEAD_R), (HEAD_T - 0.8, HEAD_R),
                   (HEAD_T, HEAD_R - 0.8), (HEAD_T, 21.0), (HEAD_T + 0.01, 16.0)], 96, True, bm)
        X = fitting_pts(P, n, d)[1:-1]
        X = np.vstack([P + n * (HEAD_T + 0.01) / 1000.0, X, X[-1] + d * 0.0164])
        HS.tube_layer(bm, X, 0.016, 0.021, 48)
        c0 = X[-1]
        rev(c0, d, [(0.0, 16.0), (0.0, 26.0), (1.0, 28.0), (8.0, 28.0), (8.0, 16.0)], 48, True, bm)          # буртик под муфту
        rev(c0 + d * 0.008, d, [(0.0, 16.0), (0.0, 19.0), (66.0, 19.0), (70.0, 17.5), (70.0, 16.0)], 48, True, bm)   # ниппель в рукав
        return ob(tag, pn, bm, "steel", RHO_ST, True)

    def hose(k, pn, pts, dA, dB, PA, nA, PB, nB):
        spec = HS.Spec(*HOSE_SPEC)
        X = np.asarray(pts, float)
        dA, dB = np.asarray(dA, float), np.asarray(dB, float)
        # гладкая средняя линия: шаг 8 мм по длине дуги (кубический сплайн)
        from scipy.interpolate import CubicSpline
        sc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
        cs = CubicSpline(sc, X, axis=0)
        Xs = cs(np.linspace(0, sc[-1], int(sc[-1] / 0.008) + 1))
        Xs = np.vstack([Xs[0] - dA * 0.025, Xs, Xs[-1] - dB * 0.025])        # внутри муфт
        for nm, bm, mat, rho in HS.hose_layers(Xs, spec, nseg=40):
            ob("hose%d_%s" % (k, nm), pn, bm, mat, rho, nm != "cover")
        for e, (P, d) in enumerate(((Xs[0], dA), (Xs[-1], dB))):
            bm = bmesh.new()
            HS.ferrule(bm, P - d * 0.005, d, spec, L=0.075)                   # от буртика колена (стебель 70 мм) на 75 мм
            ob("hose%d_ferrule%d" % (k, e), pn, bm, "steel", RHO_ST, True)
        # защитная спираль (рис. 396 — навивка по рукавам): полоса 12 × 2 мм, шаг 30 мм, от 0,15 м от муфт (у коротких — 0,09)
        L = sc[-1]
        s0 = 0.15 if L > 0.7 else 0.09                                         # у коротких рукавов — сразу за муфтой 75 мм
        s_ = np.linspace(s0, L - s0, int((L - 2 * s0) / 0.0008))
        C = cs(s_)
        Tf, Nf = HS.frames(C)
        Bf = np.cross(Tf, Nf)
        ph = 2 * math.pi * (s_ - s_[0]) / 0.030
        rr = spec.OD / 2 + 0.0011
        H = C + rr * (np.cos(ph)[:, None] * Nf + np.sin(ph)[:, None] * Bf)
        bm = bmesh.new()
        sec = [(-1.0, -6.0), (1.0, -6.0), (1.0, 6.0), (-1.0, 6.0)]
        rings = []
        for i in range(len(H)):
            rad = (H[i] - C[i]); rad /= np.linalg.norm(rad)
            ax = Tf[i]
            rings.append([bm.verts.new(V3(H[i] + rad * a / 1000.0 + ax * b / 1000.0)) for a, b in sec])
        for i in range(len(rings) - 1):
            for j in range(4):
                bm.faces.new((rings[i][j], rings[i][(j + 1) % 4], rings[i + 1][(j + 1) % 4], rings[i + 1][j]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        ob("hose%d_guard" % k, pn, bm, "plastic", RHO_PL, True)

    # ============================================================ насос: проставки 37, кольца 41, рукава, полуфланцы 38
    S = json.load(open(STATE))
    O, ep, eq, er = PP.frame("sh")
    for k in range(2):
        P0, n = pump_port(k)
        l, s = er, ep                                          # длинный шаг — вдоль r насоса (мир −X), короткий — вдоль p

        def f37(z, x, y):
            d = slab(rbox2(x, y, 50.0, 29.0, 8.0), z, 0.0, SPACER_T, 1.0)
            d = np.maximum(d, -(np.hypot(x, y) - 19.0))
            d = np.maximum(d, -holes2(x, y, pattern(l, s), 6.75))
            d = np.maximum(d, -np.maximum(np.abs(np.hypot(x, y) - (OR_A[0] + OR_A[1] / 2 + 0.05)) - (OR_A[1] + 0.5) / 2, z - 2.6))
            return d
        ob("spacer37_%d" % k, "07373-31400", cast(P0, n, l, s, (-1, -52, -31), (SPACER_T + 1, 52, 31), 0.5, f37), "steel", RHO_ST)
        oring("oring41_%d" % k, "07000-B3048", P0 + n * 0.0013, n, (OR_A[0] + OR_A[1] / 2 + 0.05) / 1000.0, (OR_A[1] + 0.4) / 2, 1.3)
        P1 = P0 + n * SPACER_T / 1000.0
        h = S["hoses"][k]
        pn = h["pn"]
        fitting("hose%d_fitA" % k, pn, P1, n, h["dA"])
        oring("oring2_p%d" % k, "07000-A3048", P1 + n * 0.0013, n, (OR_A[0] + OR_A[1] / 2) / 1000.0, (OR_A[1] + 0.4) / 2, 1.3)
        flange_set("p%d" % k, P1, n, l, s, "07371-31465", "07372-31250", 0.050, "01643-51232", 38)
        C = np.array([F_X[k], F_Y0, F_Z])
        nf = np.array([0.0, -1.0, 0.0])
        fitting("hose%d_fitB" % k, pn, C, nf, h["dB"])
        oring("oring2_f%d" % k, "07000-A3048", C + nf * 0.0013, nf, (OR_A[0] + OR_A[1] / 2) / 1000.0, (OR_A[1] + 0.4) / 2, 1.3)
        flange_set("f%d" % k, C, nf, ex, ez, "07371-31465", "07372-21240", 0.040, "01643-51232", 3)
        hose(k, pn, h["pts"], np.array(h["dA"]), np.array(h["dB"]), P1, n, C, nf)     # основной объект рукава — наружный слой

    # ============================================================ фильтры 5: головка, стакан, элемент 8, кольца 6 / 7
    for k, x in enumerate(F_X):
        O = np.array([x, F_Y0, F_Z])
        A_, X_, Z_ = ey, ex, ez

        def fhead(a, xx, zz):
            r = np.hypot(xx, zz)
            d = SD.extrude(r - 56.5, a, 0.0, 40.0, 1.5)                                        # воротник Ø113, кромки R 1,5
            d = np.minimum(d, np.maximum(r - 46.95, np.maximum(-a + 39.0, a - 62.0)))          # под резьбовую втулку M100 × 2
            d = np.minimum(d, np.maximum(r - 47.4, np.maximum(-a + 61.0, a - 82.0)))           # уплотнительный хвостовик
            d = np.maximum(d, -(np.maximum(r - 19.0, np.maximum(-a - 1, a - 30.0))))            # вход Ø38
            d = np.maximum(d, -(np.maximum(r - 30.0, np.maximum(-a + 29.0, a - 83.0))))          # канал хвостовика
            d = np.maximum(d, -np.maximum(np.abs(r - 46.1) - 1.3, np.maximum(-a + 68.0, a - 74.6)))   # канавка колец 6 / 7
            d = np.maximum(d, -np.maximum(holes2(xx, zz, pattern(None, None), 5.1), np.maximum(-a - 1, a - 22.0)))   # M12 × 22
            return d
        bm = cast(O, A_, X_, Z_, (-1, -58, -58), (84, 58, 58), 0.6, fhead)
        FST.threaded_sleeve(bm, V3(O + A_ * 0.040), V3(A_), 0.022, 0.100, 0.002, 0.0470, external=True, ph=0.0, n=96)
        ob("filter5_%d_head" % k, "581-91-19110", bm, "steel", RHO_FE)

        def fbowl(a, xx, zz):
            r = np.hypot(xx, zz)
            d = SD.extrude(r - 56.5, a, 40.2, 243.0, 1.5)
            d = np.maximum(d, -np.maximum(r - 52.55, np.maximum(-a + 39.0, a - 62.0)))       # под втулку внутренней резьбы
            d = np.maximum(d, -np.maximum(r - 47.6, np.maximum(-a + 61.0, a - 82.0)))         # уплотнение
            d = np.maximum(d, -np.maximum(r - 50.0, np.maximum(-a + 81.0, a - 215.0)))        # полость
            d = np.maximum(d, -np.maximum(r - 19.0, np.maximum(-a + 214.0, a - 244.0)))       # выход Ø38
            d = np.maximum(d, -np.maximum(holes2(xx, zz, pattern(None, None), 5.1), np.maximum(-a + 221.0, a - 244.0)))
            return d
        bm = cast(O, A_, X_, Z_, (39, -58, -58), (244, 58, 58), 0.8, fbowl)
        ph_i = ((40.0 + 1.0 - 40.2) % 2.0) / 1000.0                                          # вершина головки — во впадине стакана
        FST.threaded_sleeve(bm, V3(O + A_ * 0.0402), V3(A_), 0.0216, 0.100, 0.002, 0.0525, external=False, ph=ph_i, n=96)
        ob("filter5_%d_bowl" % k, "581-91-19110", bm, "steel", RHO_FE, True)
        # кольцо 6 и защитное 7 в канавке хвостовика (стакан R 47,6 — дно канавки R 44,8)
        oring("oring6_%d" % k, "07000-52090", O + A_ * 0.0705, A_, 0.04620, 1.38, 1.60)
        ob("backup7_%d" % k, "07001-02090", rev(O + A_ * 0.0730, A_, [(0.0, 44.85), (0.0, 47.5), (1.4, 47.5), (1.4, 44.85)], 144, True),
           "plastic", 2150.0)
        # элемент 8: торцевые крышки, гофрированная штора (48 складок), сетка внутри
        nseg = 384
        th = np.arange(nseg) * 2 * math.pi / nseg
        pleat = 40.5 + 4.0 * np.abs(np.cos(24 * th)) ** 0.7
        bm = bmesh.new()
        rev(O + A_ * 0.0820, A_, [(0.0, 21.0), (0.0, 46.5), (2.0, 46.5), (2.0, 21.0)], 96, True, bm)
        rev(O + A_ * 0.2130, A_, [(0.0, 21.0), (0.0, 46.5), (2.0, 46.5), (2.0, 21.0)], 96, True, bm)
        PP.loft(bm, O + A_ * 0.0840, *basis(A_), [(0.0, pleat), (129.0, pleat), (129.0, 24.0), (0.0, 24.0)], nseg, closed=True)
        rev(O + A_ * 0.0840, A_, [(0.0, 21.0), (0.0, 23.9), (129.0, 23.9), (129.0, 21.0)], 96, True, bm)
        ob("element8_%d" % k, "581-91-19120", bm, "white", 650.0)

        # ======================================================== блок 19 / 22 на торце стакана
        yb = F_Y0 + F_L
        Lb = BLK_L[k]
        Ob = np.array([x, yb, F_Z])
        sw = (k == 1)

        def fblk(a, xx, zz):
            d = SD.box(np.stack([a, xx, zz], 1), (Lb / 2, 0.0, (BLK_Z[0] + BLK_Z[1]) / 2), (Lb / 2, BLK_HX, (BLK_Z[1] - BLK_Z[0]) / 2), 2.5)
            d = np.maximum(d, -np.maximum(np.hypot(xx, zz) - 19.0, np.maximum(-a - 1, a - Lb / 2)))          # вход
            d = np.maximum(d, -np.maximum(np.hypot(a - Lb / 2, xx) - 19.0, np.maximum(-zz, zz - BLK_Z[1] - 1)))  # вверх к порту
            d = np.maximum(d, -holes2(xx, zz, pattern(None, None), 6.75))                                    # стяжные болты
            d = np.maximum(d, -np.maximum(np.abs(np.hypot(xx, zz) - (OR_A[0] + OR_A[1] / 2 + 0.05)) - (OR_A[1] + 0.5) / 2, a - 2.6))
            top = [(Lb / 2 + ss * S1 / 2, sl * S2 / 2) for sl in (-1, 1) for ss in (-1, 1)]
            d = np.maximum(d, -np.maximum(holes2(a, xx, top, 5.1), BLK_Z[1] - 22.0 - zz))                    # M12 порта сверху
            if sw:
                d = np.maximum(d, -np.maximum(np.hypot(a - Lb / 2, zz) - 5.7, BLK_HX - 14.0 - xx))            # порт реле PF1/4
                d = np.maximum(d, -np.maximum(np.hypot(a - Lb / 2, zz) - 2.5, np.maximum(18.0 - xx, xx - BLK_HX + 13)))
                for sz in (-1, 1):
                    d = np.maximum(d, -np.maximum(np.hypot(a - Lb / 2, zz - sz * 33.0) - 4.25, BLK_HX - 18.0 - xx))   # M10 крышки
            return d
        ob(("block19" if k == 0 else "block22"), ("561-87-85180" if k == 0 else "561-87-85221"),
           cast(Ob, A_, X_, Z_, (-1, -50, BLK_Z[0] - 2), (Lb + 1, 50, BLK_Z[1] + 2), 0.6, fblk), "steel", RHO_FE)
        oring("oring2_b%d" % k, "07000-A3048", Ob + A_ * 0.0013, A_, (OR_A[0] + OR_A[1] / 2 + 0.05) / 1000.0, (OR_A[1] + 0.4) / 2, 1.3)
        pnb, pnw = (("01010-81290", "01643-31232") if k == 0 else ("01010-81295", "01643-31232"))
        Lbolt = 0.090 if k == 0 else 0.095
        for (hx, hz) in pattern(None, None):
            q = Ob + ex * hx / 1000.0 + ez * hz / 1000.0
            washer("blk%d_washer" % k, pnw, q + A_ * Lb / 1000.0, A_, 0.0065, 0.012, 0.0023)
            bolt("blk%d_bolt" % k, pnb, q + A_ * (Lb + 2.3) / 1000.0, -A_, 0.012, Lbolt)
        # верхний порт блока: полуфланцы 33 с болтами 10 (головки рукавов H0100-011017 — следующий узел)
        Pt = Ob + A_ * Lb / 2000.0 + ez * BLK_Z[1] / 1000.0
        flange_set("b%d" % k, Pt, ez, ex, A_, "07371-31465", "07372-21240", 0.040, "01643-51232", 33)
        if sw:
            # реле давления 25 (561-06-8A610, ОЦЕНКА формы): резьба PF1/4, шестигранник 22, корпус Ø24, разъём
            Ps = Ob + A_ * Lb / 2000.0 + ex * BLK_HX / 1000.0
            bm = bmesh.new()
            FST.stud(bm, V3(Ps - ex * 0.013), V3(ex), 0.01316, 0.0135)
            FST.hex_body(bm, V3(Ps), V3(ex), 0.022 / 1.5, 0.010)
            rev(Ps + ex * 0.010, ex, [(0.0, 0.1), (0.0, 12.0), (26.0, 12.0), (28.0, 10.0), (28.0, 0.1)], 64, False, bm)
            rev(Ps + ex * 0.038, ex, [(0.0, 0.1), (0.0, 9.0), (20.0, 9.0), (21.0, 8.0), (21.0, 0.1)], 64, False, bm)
            for j in range(4):
                c = Ps + ex * 0.048 + (ey * math.cos(j * math.pi / 2) + ez * math.sin(j * math.pi / 2)) * 0.0091
                rev(c - ex * 0.008, ex, [(0.0, 0.1), (0.0, 1.0), (14.0, 1.0), (14.0, 0.1)], 12, False, bm)
            ob("switch25", "561-06-8A610", bm, "steel", 4500.0)
            # крышка 27 (561-40-85191): шляпа из листа 2,3 над реле, окно Ø22 под разъём, лапы на болтах 28 к блоку
            Oc = Ob + A_ * Lb / 2000.0 + ex * BLK_HX / 1000.0

            def fcov(a, xx, zz):
                ext_ = SD.box(np.stack([a, xx, zz], 1), (0.0, 22.0, 0.0), (14.0, 22.0, 20.0), 1.0)
                inn = SD.box(np.stack([a, xx, zz], 1), (0.0, 20.85, 0.0), (15.0, 20.85, 17.7), 0.5)
                hat = np.maximum(ext_, -inn)
                hat = np.maximum(hat, -np.maximum(np.hypot(a, zz) - 11.0, 40.0 - xx))
                feet = SD.box(np.stack([a, xx, zz], 1), (0.0, 1.15, 0.0), (14.0, 1.15, 40.0), 0.8)
                feet = np.maximum(feet, -SD.box(np.stack([a, xx, zz], 1), (0.0, 1.15, 0.0), (15.0, 2.0, 17.7), 0.2))
                d = np.minimum(hat, feet)
                for sz in (-1, 1):
                    d = np.maximum(d, -np.maximum(np.hypot(a, zz - sz * 33.0) - 5.5, xx - 5.0))
                return d
            ob("cover27", "561-40-85191", cast(Oc, A_, X_, Z_, (-16, -1, -42), (16, 46, 42), 0.4, fcov), "steel", RHO_ST)
            for sz in (-1, 1):
                q = Oc + ez * sz * 0.033 + ex * 0.0023
                washer("washer29", "01643-31032", q, ex, 0.0055, 0.0105, 0.0023)
                bolt("bolt28", "01010-81020", q + ex * 0.0023, -ex, 0.010, 0.020)

    # ============================================================ плита 16
    Op = np.array([PL["x"][0], PL["y"][0], PL["z"][0]])
    wx, wy, tz = (PL["x"][1] - PL["x"][0]) * 1e3, (PL["y"][1] - PL["y"][0]) * 1e3, (PL["z"][1] - PL["z"][0]) * 1e3
    hu = [((fx + sx * UB_R - PL["x"][0]) * 1e3, (yu - PL["y"][0]) * 1e3) for fx in F_X for yu in UB_Y for sx in (-1, 1)]
    h17 = [((xb - PL["x"][0]) * 1e3, (BR_Y[b] + (4.5e-3 if b == 14 else -4.5e-3) - PL["y"][0]) * 1e3) for b in (14, 15) for xb in B17_X]

    def fpl(x, y, z):
        d = slab(rbox2(x - wx / 2, y - wy / 2, wx / 2, wy / 2, 6.0), z, 0.0, tz, 1.0)
        d = np.maximum(d, -holes2(x, y, hu, 5.6))
        d = np.maximum(d, -holes2(x, y, h17, 6.75))
        return d
    ob("plate16", "561-87-85151", cast(Op, ex, ey, ez, (-1, -1, -1), (wx + 1, wy + 1, tz + 1), 0.6, fpl), "steel", RHO_ST)

    # ============================================================ U-болты 9, шайбы 12, гайки 13
    for fx in F_X:
        for yu in UB_Y:
            bm = bmesh.new()
            z_top = PL["z"][1] + 0.0023 + 0.010 + 0.006
            z_th = PL["z"][0] - 0.012
            pts = [(fx - UB_R, yu, z_th)] + [(fx - UB_R * math.cos(t), yu, F_Z - UB_R * math.sin(t)) for t in np.linspace(0, math.pi, 49)] + \
                  [(fx + UB_R, yu, z_th)]
            PP.sweep(bm, [np.array(p) for p in pts], ey, PP.circ_sec(4.95, 20), closed=False)
            for sx in (-1, 1):
                FST.stud(bm, V3((fx + sx * UB_R, yu, z_th - 0.0005)), V3(ez), 0.010, z_top - z_th + 0.0005)
            ob("ubolt9", "22W-62-18810", bm, "zinc", RHO_ST)
            for sx in (-1, 1):
                q = np.array([fx + sx * UB_R, yu, PL["z"][1]])
                washer("washer12", "01643-31032", q, ez, 0.0055, 0.0105, 0.0023)
                bm = bmesh.new()
                FST.ring_washer(bm, V3(q + ez * 0.0023), V3(ez), 0.00505, 0.0105, 0.002)
                FST.nut(bm, V3(q + ez * 0.0043), V3(ez), 0.010, 0.008)
                ob("nut13", "01596-01009", bm, "zinc", RHO_ST)

    # ============================================================ кронштейны 14 / 15 (полка на раме, консоль над плитой)
    zt = PL["z"][1]
    for b, yc in BR_Y.items():
        # местные оси: x — от наружной грани верхней части полки (X 0,962) внутрь машины (−X), y — назад, z — вверх.
        # Полка: нижняя часть на грани кронштейна рамы (X 0,920…0,929, болты 35), отгиб Z 1,80…1,84 наружу мимо верхней полки
        # рамы (X ≤ 0,950), верхняя часть X 0,953…0,962 до консоли.
        Ob_ = np.array([X_UP, yc, BR_Z0])
        web = -1.0 if b == 14 else 1.0                       # ребро консоли — по наружной (от плиты) кромке
        Lx = (X_UP - BR_X1) * 1e3
        zl = (zt - BR_Z0) * 1e3
        xl = (X_UP - X_MFB) * 1e3                            # 42: наружная грань кронштейна рамы в местных x
        zj0, zj1 = (Z_JOG[0] - BR_Z0) * 1e3, (Z_JOG[1] - BR_Z0) * 1e3
        nuts = [((X_UP - xb) * 1e3, -web * 4.5) for xb in B17_X]

        def fbr(x, y, z):
            P3 = np.stack([x, y, z], 1)
            up = SD.box(P3, (BR_T / 2, 0.0, (zj1 + zl + 85.0) / 2), (BR_T / 2, BR_W / 2, (zl + 85.0 - zj1) / 2 + 2.0), 1.5)
            low = SD.box(P3, (xl - BR_T / 2, 0.0, (zj0 + 2.0) / 2), (BR_T / 2, BR_W / 2, (zj0 + 2.0) / 2), 1.5)
            ax_, az_, bx_, bz_ = xl - BR_T / 2, zj0, BR_T / 2, zj1
            ex_, ez_ = bx_ - ax_, bz_ - az_
            tt = np.clip(((x - ax_) * ex_ + (z - az_) * ez_) / (ex_ * ex_ + ez_ * ez_), 0, 1)
            jog = SD.extrude(np.hypot(x - ax_ - tt * ex_, z - az_ - tt * ez_) - BR_T / 2, y, -BR_W / 2, BR_W / 2, 1.0)
            fl = SD.smin(SD.smin(low, jog, 3.0), up, 3.0)
            leg = SD.box(P3, ((BR_T + Lx) / 2, 0.0, zl + BR_T / 2), ((Lx - BR_T) / 2 + 3.0, BR_W / 2, BR_T / 2), 1.5)
            hw = 75.0 - 55.0 * np.clip((x - BR_T) / (Lx - BR_T), 0, 1)
            if b == 14:
                hw = np.where(x > Lx - 25.0, 120.0, hw)                                  # вертикальный ус на конце (рис. 396)
            wb = np.maximum(SD.box(P3, ((BR_T + Lx) / 2, web * (BR_W / 2 - BR_T / 2), zl + 70.0),
                                   ((Lx - BR_T) / 2 + 3.0, BR_T / 2, 70.0), 1.5), z - (zl + BR_T + hw))
            d = SD.smin(SD.smin(fl, leg, 5.0), wb, 4.0)
            d = np.maximum(d, np.where((x > (X_UP - PL["x"][1]) * 1e3 + 0.5) & (z > zl - 20.0), zl - z, -1e9))   # галтели — не в плиту
            for (nx, ny) in nuts:
                d = np.minimum(d, SD.box(P3, (nx, ny, zl + BR_T + 5.0), (9.0, 9.0, 5.0), 1.0))
                d = np.maximum(d, -np.maximum(np.hypot(x - nx, y - ny) - 6.75, z - (zl + BR_T + 0.01)))   # проход в консоли
                d = np.maximum(d, -np.maximum(np.hypot(x - nx, y - ny) - 5.1, z - (zl + BR_T + 10.5)))    # резьба в гайке
            for zb in B35_Z[b]:
                d = np.maximum(d, -(np.hypot(y, z - (zb - BR_Z0) * 1e3) - 6.75))
            if b == 14:                                                                      # под штифт рамы 04020-01842
                d = np.maximum(d, -np.maximum(np.hypot(y - (PIN14[0] - yc) * 1e3, z - (PIN14[1] - BR_Z0) * 1e3) - 9.3, (xl - BR_T - 1.0) - x))
            return d
        ob("bracket%d" % b, "561-87-85160" if b == 14 else "561-87-85170",
           cast(Ob_, -ex, ey, ez, (-1, -BR_W / 2 - 1, -1), (Lx + 4, BR_W / 2 + 1, zl + 135.0), 1.0, fbr), "steel", RHO_ST)
        for zb in B35_Z[b]:
            q = np.array([X_MFB + BR_T / 1e3, yc, zb])
            washer("washer36", "01643-31232", q, ex, 0.0065, 0.012, 0.0023)
            bolt("bolt35", "01010-81230", q + ex * 0.0023, -ex, 0.012, 0.030)
        for (nx, ny) in nuts:
            q = np.array([X_UP - nx / 1e3, yc + ny / 1e3, PL["z"][0]])
            t34 = 0.0032 if (b == 15 and nx == nuts[1][0]) else 0.0                 # болт через кронштейн 34
            washer("washer18", "01643-31232", q - ez * (t34 + 0.0023), ez, 0.0065, 0.012, 0.0023)
            bolt("bolt17", "01010-81230", q - ez * (t34 + 0.0023), ez, 0.012, 0.030)

    # ============================================================ кронштейн 34 (под плитой, клипса 30 жгута реле), хомут 26
    xb, yb_ = B17_X[1], BR_Y[15] - 4.5e-3
    O34 = np.array([xb, yb_, PL["z"][0]])

    def f34(x, y, z):                                        # гнутая полоса t 3,2 (ОЦЕНКА): полка под плитой между фильтрами, стойка
        P3 = np.stack([x, y, z], 1)                          # вниз между фильтрами, лапка назад между блоками 19 / 22
        top = SD.box(P3, (0.0, 1.6, -1.6), (12.0, 15.6, 1.6), 0.6)
        leg = SD.box(P3, (0.0, 15.6, -40.0), (10.0, 1.6, 40.0), 0.6)
        tab = SD.box(P3, (0.0, 42.0, -81.6), (10.0, 28.0, 1.6), 0.6)                   # Y −1,264 … −1,208, Z 1,988…1,991
        d = SD.smin(SD.smin(top, leg, 2.0), tab, 2.0)
        d = np.minimum(d, SD.box(P3, (0.0, 55.0, -76.0), (6.0, 6.0, 4.0), 0.8))        # приварная гайка M10 на лапке
        d = np.maximum(d, -(np.hypot(x, y) - 6.75))
        d = np.maximum(d, -np.maximum(np.hypot(x, y - 55.0) - 5.5, z + 79.8))           # проход Ø11 в лапке
        d = np.maximum(d, -(np.hypot(x, y - 55.0) - 4.25))                              # резьба M10 в гайке
        return np.maximum(d, z)                                                           # не выше низа плиты
    ob("bracket34", "561-61-85591", cast(O34, ex, ey, ez, (-14, -15, -85), (14, 72, 1), 0.4, f34), "steel", RHO_ST)
    Pc = O34 + ey * 0.055 + ez * (-0.0832)                  # низ лапки: клипса 30 снизу, болт 31 снизу в гайку

    def fclip(x, y, z):                                      # клипса 30 (04434-50610): лапка с отверстием и петля R 8,8 из ленты 1,6 × 12
        foot = SD.extrude(rbox2(x - 8.0, y, 16.0, 6.0, 2.0), z, 0.0, 1.6, 0.4)
        foot = np.maximum(foot, -(np.hypot(x, y) - 5.25))
        loop = SD.extrude(np.abs(np.hypot(x - 24.0, z - 9.6) - 8.8) - 0.8, y, -6.0, 6.0, 0.4)
        return np.minimum(foot, loop)
    ob("clip30", "04434-50610", cast(Pc, ey, ex, -ez, (-9, -7, -0.5), (34, 7, 19.5), 0.25, fclip), "zinc", RHO_ST)   # петля назад, вниз
    washer("washer32", "01643-31032", Pc - ez * 0.0016, -ez, 0.0055, 0.0105, 0.0023)
    bolt("bolt31", "01010-81020", Pc - ez * 0.0039, ez, 0.010, 0.020)

    def fband(x, y, z):                                      # хомут 26 (08034-20834): лента 3,6 × 1,2 вокруг верха петли и замок
        ring = SD.extrude(np.abs(rbox2(y, z - 18.4, 6.6, 1.4, 1.0)) - 0.6, x, -1.8, 1.8, 0.3)
        lock = SD.box(np.stack([x, y, z], 1), (0.0, 0.0, 22.6), (2.6, 3.0, 2.4), 0.6)
        return np.minimum(ring, lock)
    ob("band26", "08034-20834", cast(Pc + ey * 0.024, ey, ex, -ez, (-4, -9, 15), (4, 9, 26), 0.2, fband), "plastic", 1140.0)
    return out


def count_main(objs):
    return sum(1 for o in objs if not o.get("sub", False))


CATALOG_QTY = 156          # 41 позиция рис. 396; поз. 6 / 7 / 8 — в каждом из 2 фильтров (входят в сборку 5): 153 + 3
