"""Насос рулевого и подъёма → фильтры ВД — H3410-036007 (рис. 396), 41 позиция.

Таблица размеров и источники — docs/measure/hyd_steer_hoist.md («Места узлов», «Рис. 396 — сборка 2»).
Версия 2 (22.12.2026). Было: фильтры вдоль машины НАД лонжероном (масштаб листа 9JY03222 принят 226 вместо 243,8 пкс/м), рукава укорочены до 703 / 880 мм.
Стало по 9JY03222 в плане и сбоку и по рис. 396: фильтры ПОПЕРЁК машины ПОД левым лонжероном, вход изнутри, блоки 19 / 22 снаружи.
  кронштейны 14 (561-87-85160, изнутри лонжерона) и 15 (561-87-85170, снаружи) — вертикальные косынки назад от планок «Main Frame Bracket»
  (3 болта 35), снизу приварены бобышки с резьбой; к ним снизу 4 болтами 17 подтянута плита 16 (561-87-85151); фильтры 5 (581-91-19110) висят
  под плитой на U-болтах 9 (гайки 13 с шайбами 12 сверху); вход — торец головки (рукава 1 / 4, полуфланцы 3, болты 10), выход — торец стакана:
  блоки 22 (задний, реле 25 под крышкой 27 на наружной грани) и 19 (передний) стяжными болтами 23 / 20; на верхних портах — полуфланцы 33;
  кронштейн 34 — под площадкой у передней кромки плиты на двух болтах 17; клипса 30 с хомутом 26 — на крышке 27.
  Фильтр (деталь A): головка с наружной резьбой, кольцо 6 и защитное 7 на хвостовике, элемент 8, стакан с внутренней резьбой.
  На насосе: проставки 37 (07373-31400) с кольцами 41 на напорных портах, головки рукавов — полуфланцы 38, болты 39.
Рукава 1 (561-87-81920, задний порт → задний фильтр) и 4 (561-87-81912, передний → передний) — колена 90° на обоих концах, длины по каталогу
  1150 / 1260 мм (до оси торца головки, SAE J517); форма — hd785_hose.solve_rod. Место насоса берётся из hd785_pto_pumps: агрегат ГТР + КПП в модели
  короче настоящего на 9 % (docs/measure/tx_position_check.md), после его правки рукава пересчитать: python3 hd785_hyd_sh_filter.py solve.
Мир — оси сцены самосвала (м): X — влево (наружу левого борта), Y — назад, Z — вверх.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402,F401 — раньше bmesh (hd785_sdf), иначе «solve» из командной строки не запускается
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402
import hd785_hose as HS  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402

FIG = "H3410-036007"
# ---------------------------------------------------------------- таблица (hyd_steer_hoist.md, «Рис. 396 — сборка»), мир, м
X_RI, X_RO = FD.RAIL_R_XI, FD.RAIL_R_XO                    # грани левого лонжерона (рама v3)
F_D, F_L = 0.113, 0.243                                    # фильтр 581-91-19110 (9JY04138: 1,40 пкс/мм)
# Узел стоит ПАРАЛЛЕЛЬНО низу лонжерона, с наклоном 9,5° (задний край выше). Рис. 396 (0,454 пкс/мм): кромка плиты 16 поднимается к заднему краю на 0,18, низ кронштейнов 15 / 14 — на 0,165 / 0,22,
# лонжерон — 0,168; план 9JY03222: между гайками U-болта 121 мм = 123 · cos. До 23.12.2026 плита стояла горизонтально и на 0,08 м ниже: высота y 1,372 снята с листа, где низ лонжерона 1,487 (у рамы 1,565).
# Детали узла строятся в «ровных» осях (x, Y, Z), затем поворачиваются вокруг оси заднего фильтра (A_Y, F_Z): LV — в мир, LI — обратно.
TILT = math.atan((FD.rail_web(1.0) - FD.rail_web(1.3)) / 0.3)
_CT, _ST = math.cos(TILT), math.sin(TILT)
A_Y = -1.036                                               # ось заднего фильтра: порт блока в плане 1,040 (верх блока +50 мм) и гайки 1,0525 (+80 мм) за вычетом наклона; ±5 мм
F_Y = (A_Y, A_Y - 0.137 / _CT)                             # передний: порт 1,178, гайки 1,1885 → 1,173
F_X0 = X_RO + 0.024 - F_L                                  # торец головки (вход) x 0,569; выход x 0,812: порт блока в плане x 0,847, ±5 мм
F_Z = 1.407                                                # ось заднего фильтра: стр. 220 — верх переднего блока y 1,432 (на 50 мм выше оси, передний ниже заднего на 25); 9JY03222 — верх блоков 1,447 / 1,42; низ полки лонжерона 1,500, ±8 мм. Было 1,451


def _lp(Y, h):
    """Точка плана Y на высоте h над осью фильтров → Y в ровных осях узла."""
    return A_Y + (Y - A_Y + h * _ST) / _CT


def LV(p):
    """Ровные оси узла → мир (поворот на TILT вокруг оси заднего фильтра)."""
    p = np.asarray(p, float); y, z = p[..., 1] - A_Y, p[..., 2] - F_Z
    return np.stack([p[..., 0], A_Y + y * _CT - z * _ST, F_Z + y * _ST + z * _CT], -1)


def LI(p):
    """Мир → ровные оси узла."""
    p = np.asarray(p, float); y, z = p[..., 1] - A_Y, p[..., 2] - F_Z
    return np.stack([p[..., 0], A_Y + y * _CT + z * _ST, F_Z - y * _ST + z * _CT], -1)


PL = dict(x=(X_RI - 0.005, X_RO + 0.007), y=(_lp(-1.302, 0.061), _lp(-0.950, 0.061)), z=(F_Z + F_D / 2, F_Z + F_D / 2 + 0.009))   # плита 16 в плане ±5 мм; t 9 — ОЦЕНКА
B17 = {14: (X_RI + 0.010, (_lp(-0.985, 0.061), _lp(-1.265, 0.061))), 15: (X_RO - 0.008, (_lp(-0.985, 0.061), _lp(-1.265, 0.061)))}   # болты 17 в плане: x, (y…), ±5 мм
UB_X = {0: (0.677, 0.747), 1: (0.648, 0.718)}              # U-болты 9 по x (в плане; у соседних фильтров — вразбежку), ±5 мм
UB_R = F_D / 2 + 0.005 + 0.0003                            # средняя линия U-болта M10; между гайками в плане 121 мм (здесь 123)
SW = 0                                                     # реле 25 — на блоке 22, он на заднем фильтре (рис. 396)
BLK_L = {0: 75.0, 1: 70.0}                                 # блоки 22 / 19 вдоль оси, мм (болты M12×95 / ×90)
BLK_HX, BLK_Z = 48.0, (-45.0, 50.0)                        # блок: ±48 вдоль машины, −45…+50 по высоте (ОЦЕНКА)
# кронштейны 14 / 15 — на приварных планках плит 561-46-82512 / 561-84-82850 рамы («Main Frame Bracket», рис. 396; hd785_frame_dims.HP_X, HP_PLANK): плоскость прилегания и направление болтов 35 (в планку)
TAB = {14: (FD.HP_X[14], +1.0), 15: (FD.HP_X[15], -1.0)}
TAB_H = {b: LI([(FD.HP_X[b], -z, y) for z, y in FD.HP_PLANK[b]]) for b in (14, 15)}      # три отверстия снизу вверх, ровные оси
WEB = {14: X_RI - 0.0125, 15: X_RO + 0.0085}               # середина косынки: в 8 мм от боковых граней лонжерона
BR_T = 9.0                                                 # толщина косынки, мм (ОЦЕНКА)
HOSE_SPEC = ("4SH-C", 24)
HOSE_L = HOSE_L_CAT = (1.150, 1.260)                       # длина в сборе 561-87-81920 / 81912 по каталогу (komatsu.com), до оси торца головки
FIT_DROP, FIT_LEN = 0.100, 0.100                           # колено 90° фланцевое 1½": вынос оси от торца (9JY03222: 0,09…0,11), стебель до рукава
HEAD_R, HEAD_T = 30.15, 14.2                               # головка SAE J518 код 61 1½": Ø60,3 × 14,2
SF_H, SF_GAP = 23.4, 1.0                                   # полуфланец 07371-31465: высота над стыком, зазор до порта
S1, S2 = 35.7, 69.9                                        # шаг отверстий код 61 1½" (короткий / длинный)
OR_A = (23.8, 3.5)                                         # кольцо 07000-A3048 / B3048: внутр. R, сечение (ОЦЕНКА)
PORTS = [(225.0, "carrier1"), (453.0, "carrier2")]          # напорные порты насоса (p, мм) — hd785_pto_pumps (car1/car2 pm)
SPACER_T = 12.0                                            # проставка 07373-31400 (по стопке болта 39 M12×50: 11,4 мм в насос)
A_PUMP = (20.0, 30.0, 40.0, 50.0, 60.0)                    # угол колена у насоса от +X к +Y — перебор (на листе ≈ 47°); у фильтра колено вверх
STATE = os.path.join(HERE, "data", "hyd_sh_filter_hoses.json")


def pump_port(k):
    """Точка и нормаль напорного порта k (мир); длинный шаг отверстий — вдоль r насоса (Т15)."""
    pm, _ = PORTS[k]
    O, ep, eq, er = PP.frame("sh")
    return PP.W("sh", pm, 116.0, 39.0), eq


def _orth(d, n):
    d = np.asarray(d, float) - np.dot(d, n) * np.asarray(n, float)
    return d / np.linalg.norm(d)


def inlet_l(k):
    """Входной торец фильтра k и его нормаль (внутрь машины) — ровные оси узла."""
    return np.array([F_X0, F_Y[k], F_Z]), np.array([-1.0, 0.0, 0.0])


def inlet(k):
    """То же в мире."""
    C, n = inlet_l(k)
    return LV(C), n


def ends(k, a_deg):
    """Концы гибкой части рукава k: колено на насосе под углом a, на фильтре — вверх (рис. 396)."""
    P, n = pump_port(k)
    a = math.radians(a_deg)
    dp = _orth((math.cos(a), math.sin(a), 0.0), n)
    C, nf = inlet(k)
    df = np.array([0.0, 0.0, 1.0])
    return P + n * (SPACER_T / 1000.0 + FIT_DROP) + dp * FIT_LEN, dp, C + nf * FIT_DROP + df * FIT_LEN, df


def solve_final(write=True, log=print):
    """Рукава 1 / 4 при каталожной длине: угол колена у насоса — с наибольшим радиусом изгиба, между рукавами ≥ OD + 8 мм."""
    spec = HS.Spec(*HOSE_SPEC)
    cand = {0: [], 1: []}
    for k in (0, 1):
        for a in A_PUMP:
            A, dA, B, dB = ends(k, a)
            L = HOSE_L[k] - 2 * FIT_LEN
            if L < np.linalg.norm(B - A) * 1.01:
                continue
            X, rep = HS.solve_rod(A, dA, B, dB, L, spec, ds=0.02, iters=300)
            if rep["end_err_mm"] < 2.0:
                cand[k].append((rep["min_bend_R_m"], a, X, rep, A, dA, B, dB))
    best = None
    for c0 in cand[0]:
        for c1 in cand[1]:
            gap = np.linalg.norm(c0[2][:, None] - c1[2][None], axis=2).min() - spec.OD
            q = min(c0[0], c1[0], 0.35) + (0 if gap > 0.008 else -1)
            if best is None or q > best[0]:
                best = (q, gap, (c0, c1))
    res = {"spec": spec.props(), "gap": best[1], "hoses": []}
    for k, pn in enumerate(("561-87-81920", "561-87-81912")):
        R, a, X, rep, A, dA, B, dB = best[2][k]
        log("рукав %s: L %.0f мм, хорда %.3f, R мин %.0f мм (MBR %.0f), угол у насоса %.0f°, ошибка конца %.2f мм, верх %.3f" % (
            pn, HOSE_L[k] * 1000, np.linalg.norm(B - A), R * 1000, spec.mbr * 1000, a, rep["end_err_mm"], X[:, 2].max()))
        res["hoses"].append({"pn": pn, "L": HOSE_L[k], "a": a, "pts": X.tolist(), "report": {k_: v for k_, v in rep.items() if np.isscalar(v)},
                             "A": A.tolist(), "dA": dA.tolist(), "B": B.tolist(), "dB": dB.tolist()})
    log("между рукавами %.0f мм" % (best[1] * 1000))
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
    """Огибающая узла для листа зазоров (мир, м)."""
    Lp = LI(Wp)
    d = _box_env(Lp, (PL["x"][0], PL["y"][0], PL["z"][0]), (PL["x"][1], PL["y"][1], PL["z"][1] + 0.019))
    for k, y in enumerate(F_Y):
        d = np.minimum(d, SD.capsule(Lp, (F_X0, y, F_Z), (F_X0 + F_L, y, F_Z), F_D / 2 + 0.001))
        x1 = F_X0 + F_L
        d = np.minimum(d, _box_env(Lp, (x1, y - BLK_HX / 1e3, F_Z + BLK_Z[0] / 1e3), (x1 + BLK_L[k] / 1e3 + 0.012, y + BLK_HX / 1e3, F_Z + BLK_Z[1] / 1e3 + 0.036)))
        d = np.minimum(d, _box_env(Lp, (F_X0 - 0.036, y - 0.048, F_Z - 0.032), (F_X0, y + 0.048, F_Z + 0.032)))
    for b, xw in WEB.items():
        d = np.minimum(d, _box_env(Lp, (xw - 0.0045, TAB_H[b][0][1], PL["z"][1]), (xw + 0.0045, PL["y"][1], PL["z"][1] + 0.14)))
        xt, s = TAB[b]
        d = np.minimum(d, _box_env(Lp, (xt - s * 0.022, TAB_H[b][0][1] - 0.02, TAB_H[b][0][2] - 0.02), (xt, TAB_H[b][2][1] + 0.02, TAB_H[b][2][2] + 0.02)))
    if os.path.exists(STATE):
        S = json.load(open(STATE))
        spec = HS.Spec(*HOSE_SPEC)
        for k, h in enumerate(S["hoses"]):
            d = np.minimum(d, _seg_env(Wp, np.array(h["pts"]), spec.OD / 2 + 0.003))
            P, n = pump_port(k)
            d = np.minimum(d, _seg_env(Wp, fitting_pts(P + n * SPACER_T / 1000.0, n, h["dA"]), 0.030))
            C, nf = inlet(k)
            d = np.minimum(d, _seg_env(Wp, fitting_pts(C, nf, h["dB"]), 0.030))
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

    from mathutils import Matrix
    grp = [False]
    TM = Matrix.Translation((0, A_Y, F_Z)) @ Matrix.Rotation(TILT, 4, "X") @ Matrix.Translation((0, -A_Y, -F_Z))
    lvd = lambda v: np.array([v[0], v[1] * _CT - v[2] * _ST, v[1] * _ST + v[2] * _CT])      # направление → мир

    def ob(tag, pn, bm, mat, rho, sub=False):
        nm = "hyd_sh_%s" % tag
        if grp[0]:
            bm.transform(TM)                                   # ровные оси узла → мир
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
        C, nf = inlet(k)
        fitting("hose%d_fitB" % k, pn, C, nf, h["dB"])
        oring("oring2_f%d" % k, "07000-A3048", C + nf * 0.0013, nf, (OR_A[0] + OR_A[1] / 2) / 1000.0, (OR_A[1] + 0.4) / 2, 1.3)
        flange_set("f%d" % k, C, nf, lvd(-ey), lvd(ez), "07371-31465", "07372-21240", 0.040, "01643-51232", 3)
        hose(k, pn, h["pts"], np.array(h["dA"]), np.array(h["dB"]), P1, n, C, nf)     # основной объект рукава — наружный слой

    # ============================================================ фильтры 5: головка, стакан, элемент 8, кольца 6 / 7
    grp[0] = True                                               # отсюда всё — в ровных осях узла
    A_, X_, Z_ = ex, -ey, ez                                    # ось фильтра — наружу, X_ — вперёд по машине
    for k in range(2):
        O, _ = inlet_l(k)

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
        Lb = BLK_L[k]
        Ob = O + A_ * F_L
        sw = (k == SW)

        def fblk(a, xx, zz):
            d = SD.box(np.stack([a, xx, zz], 1), (Lb / 2, 0.0, (BLK_Z[0] + BLK_Z[1]) / 2), (Lb / 2, BLK_HX, (BLK_Z[1] - BLK_Z[0]) / 2), 2.5)
            d = np.maximum(d, -np.maximum(np.hypot(xx, zz) - 19.0, np.maximum(-a - 1, a - Lb / 2)))          # вход
            d = np.maximum(d, -np.maximum(np.hypot(a - Lb / 2, xx) - 19.0, np.maximum(-zz, zz - BLK_Z[1] - 1)))  # вверх к порту
            d = np.maximum(d, -holes2(xx, zz, pattern(None, None), 6.75))                                    # стяжные болты
            d = np.maximum(d, -np.maximum(np.abs(np.hypot(xx, zz) - (OR_A[0] + OR_A[1] / 2 + 0.05)) - (OR_A[1] + 0.5) / 2, a - 2.6))
            top = [(Lb / 2 + ss * S1 / 2, sl * S2 / 2) for sl in (-1, 1) for ss in (-1, 1)]
            d = np.maximum(d, -np.maximum(holes2(a, xx, top, 5.1), BLK_Z[1] - 22.0 - zz))                    # M12 порта сверху
            if sw:
                d = np.maximum(d, -np.maximum(np.hypot(xx, zz) - 5.7, Lb - 14.0 - a))                        # порт реле PF1/4 — на наружной грани
                d = np.maximum(d, -np.maximum(np.hypot(xx, zz) - 2.5, np.maximum(Lb / 2 + 17.0 - a, a - Lb + 13)))   # канал к проходу
                for sz in (-1, 1):
                    d = np.maximum(d, -np.maximum(np.hypot(xx - sz * 14.0, zz - sz * 33.0) - 4.25, Lb - 18.0 - a))   # M10 крышки: по диагонали, до прохода Ø38 — 6,7 мм
            return d
        ob(("block22" if sw else "block19"), ("561-87-85221" if sw else "561-87-85180"),
           cast(Ob, A_, X_, Z_, (-1, -50, BLK_Z[0] - 2), (Lb + 1, 50, BLK_Z[1] + 2), 0.6, fblk), "steel", RHO_FE)
        oring("oring2_b%d" % k, "07000-A3048", Ob + A_ * 0.0013, A_, (OR_A[0] + OR_A[1] / 2 + 0.05) / 1000.0, (OR_A[1] + 0.4) / 2, 1.3)
        pnb, pnw = (("01010-81295", "01643-31232") if sw else ("01010-81290", "01643-31232"))
        Lbolt = 0.095 if sw else 0.090
        for (hx, hz) in pattern(None, None):
            q = Ob + X_ * hx / 1000.0 + ez * hz / 1000.0
            washer("blk%d_washer" % k, pnw, q + A_ * Lb / 1000.0, A_, 0.0065, 0.012, 0.0023)
            bolt("blk%d_bolt" % k, pnb, q + A_ * (Lb + 2.3) / 1000.0, -A_, 0.012, Lbolt)
        # верхний порт блока: полуфланцы 33 с болтами 10 (головки рукавов H0100-011017 — следующий узел)
        Pt = Ob + A_ * Lb / 2000.0 + ez * BLK_Z[1] / 1000.0
        flange_set("b%d" % k, Pt, ez, X_, A_, "07371-31465", "07372-21240", 0.040, "01643-51232", 33)
        if sw:
            # реле давления 25 (561-06-8A610, ОЦЕНКА формы): резьба PF1/4, шестигранник 22, корпус Ø24, разъём
            Ps = Ob + A_ * Lb / 1000.0
            bm = bmesh.new()
            FST.stud(bm, V3(Ps - A_ * 0.013), V3(A_), 0.01316, 0.0135)
            FST.hex_body(bm, V3(Ps), V3(A_), 0.022 / 1.5, 0.010)
            rev(Ps + A_ * 0.010, A_, [(0.0, 0.1), (0.0, 12.0), (26.0, 12.0), (28.0, 10.0), (28.0, 0.1)], 64, False, bm)
            rev(Ps + A_ * 0.038, A_, [(0.0, 0.1), (0.0, 9.0), (20.0, 9.0), (21.0, 8.0), (21.0, 0.1)], 64, False, bm)
            for j in range(4):
                c = Ps + A_ * 0.048 + (X_ * math.cos(j * math.pi / 2) + ez * math.sin(j * math.pi / 2)) * 0.0091
                rev(c - A_ * 0.008, A_, [(0.0, 0.1), (0.0, 1.0), (14.0, 1.0), (14.0, 0.1)], 12, False, bm)
            ob("switch25", "561-06-8A610", bm, "steel", 4500.0)
            # крышка 27 (561-40-85191): шляпа из листа 2,3 над реле, окно Ø22 под разъём, лапы на болтах 28 к блоку
            Oc = Ob + A_ * Lb / 1000.0

            def fcov(a, xx, zz):
                ext_ = SD.box(np.stack([a, xx, zz], 1), (0.0, 22.0, 0.0), (14.0, 22.0, 20.0), 1.0)
                inn = SD.box(np.stack([a, xx, zz], 1), (0.0, 20.85, 0.0), (15.0, 20.85, 17.7), 0.5)
                hat = np.maximum(ext_, -inn)
                hat = np.maximum(hat, -np.maximum(np.hypot(a, zz) - 11.0, 40.0 - xx))
                feet = SD.box(np.stack([a, xx, zz], 1), (0.0, 1.15, 0.0), (14.0, 1.15, 40.0), 0.8)
                feet = np.maximum(feet, -SD.box(np.stack([a, xx, zz], 1), (0.0, 1.15, 0.0), (15.0, 2.0, 17.7), 0.2))
                for sz in (-1, 1):
                    feet = np.minimum(feet, SD.extrude(np.hypot(a + sz * 14.0, zz - sz * 33.0) - 9.0, xx, 0.0, 2.3, 0.6))
                d = np.minimum(hat, feet)
                for sz in (-1, 1):
                    d = np.maximum(d, -np.maximum(np.hypot(a + sz * 14.0, zz - sz * 33.0) - 5.5, xx - 5.0))
                # бобышка M10 клипсы 30 на стенке крышки сверху (рис. 396: выноска 30 → 27; место — ОЦЕНКА)
                d = np.minimum(d, SD.box(np.stack([a, xx, zz], 1), (0.0, 33.0, 24.5), (7.5, 7.5, 5.0), 0.8))
                d = np.maximum(d, -np.maximum(np.hypot(a, xx - 33.0) - 4.25, np.maximum(18.6 - zz, zz - 30.0)))
                return d
            ob("cover27", "561-40-85191", cast(Oc, -X_, A_, Z_, (-25, -1, -44), (25, 46, 44), 0.4, fcov), "steel", RHO_ST)
            for sz in (-1, 1):
                q = Oc + ez * sz * 0.033 + X_ * sz * 0.014 + A_ * 0.0023
                washer("washer29", "01643-31032", q, A_, 0.0055, 0.0105, 0.0023)
                bolt("bolt28", "01010-81020", q + A_ * 0.0023, -A_, 0.010, 0.020)

            Pc = Oc + A_ * 0.033 + ez * 0.0295                       # верх бобышки: клипса 30, болт 31 сверху
    # ============================================================ плита 16 с площадкой под кронштейн 34
    zp0, zp1 = PL["z"]
    Op = np.array([PL["x"][0], PL["y"][0], zp0])
    wx, wy, tz = (PL["x"][1] - PL["x"][0]) * 1e3, (PL["y"][1] - PL["y"][0]) * 1e3, (zp1 - zp0) * 1e3
    ub = [(xu, F_Y[k]) for k in range(2) for xu in UB_X[k]]
    hu = [((xu - PL["x"][0]) * 1e3, (yk + s * UB_R - PL["y"][0]) * 1e3) for xu, yk in ub for s in (-1, 1)]
    h17 = [((B17[b][0] - PL["x"][0]) * 1e3, (yb - PL["y"][0]) * 1e3) for b in (14, 15) for yb in B17[b][1]]
    x34 = [((q - PL["x"][0]) * 1e3) for q in (0.660, 0.695)]      # два болта 17 кронштейна 34; в плане он у передней кромки, x 0,64…0,715
    T34, W34 = 16.0, 30.0                                        # площадка 34 под плитой: толщина, вынос вперёд за кромку, мм (рис. 396; размеры — ОЦЕНКА)

    def fpl(x, y, z):
        d = slab(rbox2(x - wx / 2, y - wy / 2, wx / 2, wy / 2, 6.0), z, 0.0, tz, 1.0)
        pad = slab(rbox2(x - (x34[0] + x34[1]) / 2, y + W34 / 2 - 8.0, 35.0, W34 / 2 + 8.0, 4.0), z, -T34 + tz, tz - 0.2, 1.0)
        d = SD.smin(d, pad, 1.0)
        d = np.maximum(d, -holes2(x, y, hu, 5.6))
        d = np.maximum(d, -holes2(x, y, h17, 6.75))
        d = np.maximum(d, -np.maximum(holes2(x, y, [(q, -W34 / 2) for q in x34], 5.1), -1e9))
        return d
    ob("plate16", "561-87-85151", cast(Op, ex, ey, ez, (-1, -W34 - 2, -T34 + tz - 1), (wx + 1, wy + 1, tz + 1), 0.6, fpl), "steel", RHO_ST)

    # ============================================================ U-болты 9, шайбы 12, гайки 13
    for xu, yk in ub:
        bm = bmesh.new()
        z_top = zp1 + 0.0023 + 0.010 + 0.004
        z_th = zp0 - 0.012
        pts = [(xu, yk - UB_R, z_th)] + [(xu, yk - UB_R * math.cos(q), F_Z - UB_R * math.sin(q)) for q in np.linspace(0, math.pi, 49)] + [(xu, yk + UB_R, z_th)]
        PP.sweep(bm, [np.array(q) for q in pts], ex, PP.circ_sec(4.95, 20), closed=False)
        for s in (-1, 1):
            FST.stud(bm, V3((xu, yk + s * UB_R, z_th - 0.0005)), V3(ez), 0.010, z_top - z_th + 0.0005)
        ob("ubolt9", "22W-62-18810", bm, "zinc", RHO_ST)
        for s in (-1, 1):
            q = np.array([xu, yk + s * UB_R, zp1])
            washer("washer12", "01643-31032", q, ez, 0.0055, 0.0105, 0.0023)
            bm = bmesh.new()
            FST.ring_washer(bm, V3(q + ez * 0.0023), V3(ez), 0.00505, 0.0105, 0.002)
            FST.nut(bm, V3(q + ez * 0.0043), V3(ez), 0.010, 0.008)
            ob("nut13", "01596-01009", bm, "zinc", RHO_ST)

    # ============================================================ кронштейны 14 / 15: косынка вдоль боковой грани лонжерона, полка на планке рамы
    HB = 16.0                                                    # высота приварной бобышки с резьбой M12 (рис. 396: кубик под косынкой)
    E0 = {14: 14.5, 15: 16.0}                                    # от ряда болтов 35 до переднего края полки (рис. 396 ≈ 18; у 14 край не доходит до косынки плиты рамы, z 1,350)
    for b, xw in WEB.items():
        xt, s = TAB[b]                                           # s — направление болта 35 в планку
        xf = (xt - xw) * 1e3 - s * BR_T / 2                      # середина полки относительно косынки
        H = TAB_H[b]; Y0 = min(q[1] for q in H) - 0.018; Ob_ = np.array([xw, Y0, zp1]); LY = (PL["y"][1] - 0.004 - Y0) * 1e3
        hp = [np.array([(q[1] - Y0) * 1e3, (q[2] - zp1) * 1e3]) for q in H]
        ud = (hp[2] - hp[0]) / np.linalg.norm(hp[2] - hp[0]); vd = np.array([ud[1], -ud[0]])            # вдоль ряда вверх; назад поперёк ряда
        pt = lambda h, u, v: tuple(h + ud * u + vd * v)
        body = [pt(hp[0], -20.0, -E0[b]), pt(hp[2], 18.0, -E0[b]), pt(hp[2], 18.0, 62.0), (LY, 40.0), (LY, 0.1), (hp[0][0] + 44.0, 0.1), pt(hp[0], -20.0, 26.0)]       # высота сзади 40, низ косынки — по плите 16 (рис. 396)
        xb = (B17[b][0] - xw) * 1e3
        nuts = [(xb, (yb - Y0) * 1e3) for yb in B17[b][1]]

        def fbr(x, y, z):
            Q = np.stack([y, z], 1)
            v_ = (y - hp[0][0]) * vd[0] + (z - hp[0][1]) * vd[1]
            jt = np.clip((v_ - 24.0) / 31.0, 0, 1)               # отгиб 24…55 мм за рядом болтов (рис. 396: 25…56)
            jog = jt * jt * (3 - 2 * jt)
            xc = xf * (1 - jog)                                  # средняя поверхность: полка → отгиб → косынка
            d = np.maximum(np.abs(x - xc) / np.sqrt(1.0 + (xf * 6.0 * jt * (1 - jt) / 31.0) ** 2) - BR_T / 2, SD.poly2d(Q, body))
            for (nx, ny) in nuts:                                # бобышка приварена к косынке снизу
                lo, hi = sorted((0.0, nx + math.copysign(12.0, nx)))
                d = SD.smin(d, SD.box(np.stack([x, y, z], 1), ((lo + hi) / 2, ny, HB / 2 + 0.1), ((hi - lo) / 2, 13.0, HB / 2), 1.0), 1.5)
                d = np.maximum(d, -np.maximum(np.hypot(x - nx, y - ny) - 5.1, z - HB - 1.0))
            for hy, hz in hp:
                d = np.maximum(d, -np.maximum(np.hypot(y - hy, z - hz) - 6.75, np.abs(x - xf) - 12.0))
            if b == 14:                                          # стойка на заднем конце с двумя крючками под хомуты (рис. 396)
                d = SD.smin(d, SD.box(np.stack([x, y, z], 1), (0.0, LY - 12.0, 130.0), (4.0, 12.0, 90.0), 1.0), 2.0)
                for z_ in (212.0,):
                    d = np.maximum(d, -SD.box(np.stack([x, y, z], 1), (0.0, LY - 12.0, z_), (6.0, 4.0, 14.0), 0.5))
            return np.maximum(d, 0.1 - z)                         # не ниже верха плиты
        ob("bracket%d" % b, "561-87-85160" if b == 14 else "561-87-85170",
           cast(Ob_, ex, ey, ez, (min(-6, xf - 6, xb - 14), -1, -1), (max(6, xf + 6, xb + 14), LY + 1, 224), 1.0, fbr), "steel", RHO_ST)
        for h_ in H:
            q = np.array(h_) - ex * s * BR_T / 1e3
            washer("washer36", "01643-31232", q, -s * ex, 0.0065, 0.012, 0.0023)
            bolt("bolt35", "01010-81230", q - ex * s * 0.0023, s * ex, 0.012, 0.030)
        for yb in B17[b][1]:
            q = np.array([B17[b][0], yb, zp0])
            washer("washer18", "01643-31232", q - ez * 0.0023, ez, 0.0065, 0.012, 0.0023)
            bolt("bolt17", "01010-81230", q - ez * 0.0023, ez, 0.012, 0.030)

    # ============================================================ кронштейн 34 под площадкой плиты, болты 17
    O34 = np.array([PL["x"][0] + (x34[0] + x34[1]) / 2e3, PL["y"][0] - W34 / 2e3, zp1 - T34 / 1e3])

    def f34(x, y, z):                                            # гнутый лист t 3,2: полка с двумя пазами, отгиб вниз и язык наружу (рис. 396; размеры — ОЦЕНКА)
        P3 = np.stack([x, y, z], 1)
        top = SD.box(P3, (0.0, 0.0, -1.6), (34.0, 14.0, 1.6), 0.6)
        leg = SD.box(P3, (32.4, 0.0, -14.0), (1.6, 14.0, 14.0), 0.6)
        tab = SD.box(P3, (58.0, -8.0, -26.4), (27.0, 6.0, 1.6), 0.6)
        d = SD.smin(SD.smin(top, leg, 2.0), tab, 2.0)
        for q in (-17.5, 17.5):
            d = np.maximum(d, -np.maximum(SD.capsule(np.stack([x, y, 0 * z], 1), (q, -2.5, 0.0), (q, 2.5, 0.0), 6.75), np.abs(z + 1.6) - 4.0))
        return np.maximum(d, z)
    ob("bracket34", "561-61-85591", cast(O34, ex, ey, ez, (-36, -16, -30), (87, 16, 1), 0.4, f34), "steel", RHO_ST)
    for q34 in (-0.0175, 0.0175):
        q = O34 + ex * q34 - ez * 0.0032
        washer("washer18", "01643-31232", q - ez * 0.0023, ez, 0.0065, 0.012, 0.0023)
        bolt("bolt17", "01010-81230", q - ez * 0.0023, ez, 0.012, 0.030)

    # ============================================================ клипса 30 на крышке 27, болт 31 с шайбой 32, хомут 26
    def fclip(x, y, z):                                          # клипса 30 (04434-50610): лапка с отверстием и петля R 8,8 из ленты 1,6 × 12
        foot = SD.extrude(rbox2(x - 8.0, y, 16.0, 6.0, 2.0), z, 0.0, 1.6, 0.4)
        foot = np.maximum(foot, -(np.hypot(x, y) - 5.25))
        loop = SD.extrude(np.abs(np.hypot(x - 24.0, z - 9.6) - 8.8) - 0.8, y, -6.0, 6.0, 0.4)
        return np.minimum(foot, loop)
    ob("clip30", "04434-50610", cast(Pc, ex, ey, ez, (-9, -7, -0.5), (34, 7, 19.5), 0.25, fclip), "zinc", RHO_ST)
    washer("washer32", "01643-31032", Pc + ez * 0.0016, ez, 0.0055, 0.0105, 0.0023)
    bolt("bolt31", "01010-81020", Pc + ez * 0.0039, -ez, 0.010, 0.020)

    def fband(x, y, z):                                          # хомут 26 (08034-20834): лента 3,6 × 1,2 вокруг верха петли и замок
        ring = SD.extrude(np.abs(rbox2(y, z - 18.4, 6.6, 1.4, 1.0)) - 0.6, x, -1.8, 1.8, 0.3)
        lock = SD.box(np.stack([x, y, z], 1), (0.0, 0.0, 22.6), (2.6, 3.0, 2.4), 0.6)
        return np.minimum(ring, lock)
    ob("band26", "08034-20834", cast(Pc + ex * 0.024, ex, ey, ez, (-4, -9, 15), (4, 9, 26), 0.2, fband), "plastic", 1140.0)
    return out


def count_main(objs):
    return sum(1 for o in objs if not o.get("sub", False))


CATALOG_QTY = 156          # 41 позиция рис. 396; поз. 6 / 7 / 8 — в каждом из 2 фильтров (входят в сборку 5): 153 + 3


if __name__ == "__main__" and sys.argv[1:2] == ["solve"]:
    solve_final()
