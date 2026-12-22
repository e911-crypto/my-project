# -*- coding: utf-8 -*-
"""Главная рама HD785-7 J3100-118001, версия 3 (22.12.2026): литые башни, хвост и нижние кронштейны, короба лонжеронов с уступом, поперечина на своём месте.

Размеры — только из hd785_frame_dims.py (источники и точность там же), вывод — docs/measure/frame_audit.md. Прежний модуль hd785_frame.py не меняется: его
позиции каталога строит закрытая копия с новыми координатами (_base), сварную раму — weldment() этого модуля.

Литьё — поле расстояний (hd785_sdf, mesh_fn), каждая отливка — замкнутое тело со своей полостью; короба и балки — листы со швами на стыках.
Оси машины: x — влево, y — вверх, z — вперёд; отливки строятся для левого борта и зеркалятся.

ОЦЕНКА: толщины стенок литья (28…32 мм), круглые окна башни (место ±30 мм), стенка нижней поперечной трубы, раскладка отверстий фланцев J3210.
НЕ ПОСТРОЕНО: малые круглые площадки на внутренних стенках башен (рис. 440, 8…9 шт., назначение не установлено), планки с рядами отверстий, скобы под жгуты.

Запуск проб: python3 hd785_frame_v3.py probe | build <out.blend>"""
import importlib.util
import math
import os
import sys

import bpy  # noqa: F401
import bmesh
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hd785_frame_dims as D  # noqa: E402
import hd785_sdf as SD  # noqa: E402

STEEL = 7850.0
_B = None
_EX = None
COARSE = float(os.environ.get("V3_GRID", "1"))        # > 1 — грубая сетка отливок: быстрый прогон всего сценария, не для сдачи


def _base():
    """Закрытая копия hd785_frame под новые размеры: общий модуль для других не меняется."""
    global _B
    if _B is None:
        sp = importlib.util.spec_from_file_location("hd785_frame_v3_base", os.path.join(HERE, "hd785_frame.py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        m.XI, m.XO, m.RX, m.RT = D.RAIL_R_XI, D.RAIL_R_XO, D.RAIL_R_X, D.RAIL_W
        m.RAIL_TOP, m.RAIL_BOT = D.rail_top, D.rail_bot
        m.ROD_F, m.ROD_A, m.ARM_F, m.SUSP_T, m.HOIST_BOT = D.ROD_F, D.ROD_A, D.ARM_F, D.SUSP_T, D.HOIST_BOT
        m.BRACKETS = [(n, s, (1.505 if z > 3.0 else (D.rail_top(z) + D.rail_bot(z)) / 2), z, h, w) for n, s, y, z, h, w in m.BRACKETS]
        m._weldment = weldment; m.susp_top_parts = susp_top_parts; old = m._obj
        m._obj = lambda coll, M, name, bm, mat, rho, smooth: old(coll, M, name, bm, mat, rho, smooth) if "@" in name else _weld_obj(coll, M, name, bm, mat, rho); _B = m
    return _B


def _weld_obj(coll, M, name, bm, mat, rho):
    """Сварная рама: нормали оболочек уже верны (у полостей — внутрь); общий _obj разворачивал их наружу, и пустота шла в массу как металл (+3,6 т)."""
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M[mat]); me.set_sharp_from_angle(angle=math.radians(35.0)); o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o["mass"] = float(_signed_volume(me) * rho); return o


def _signed_volume(me):
    n = len(me.vertices); C = np.empty(n * 3); me.vertices.foreach_get("co", C); C = C.reshape(-1, 3); me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    return float(np.einsum("ij,ij->i", C[T[:, 0]], np.cross(C[T[:, 1]], C[T[:, 2]])).sum() / 6.0)


# ================================================================ поля
def ext_x(P, poly, x0, x1, r=0.0): return SD.extrude(SD.poly2d(P[:, [2, 1]], poly), P[:, 0], x0, x1, r)
def ext_z(P, poly, z0, z1, r=0.0): return SD.extrude(SD.poly2d(P[:, :2], poly), P[:, 2], z0, z1, r)
def cx(P, z, y, R, x0, x1, r=0.0): return SD.cyl(P, (0.0, y, z), 0, R, x0, x1, r)
def cz(P, x, y, R, z0, z1, r=0.0): return SD.cyl(P, (x, y, 0.0), 2, R, z0, z1, r)
def step(t): t = np.clip(t, 0.0, 1.0); return t * t * (3 - 2 * t)
def arc(z, y, R, a0, a1, n=10): return [(z + R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), y + R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


# ---------------------------------------------------------------- башня
T_CAST = 0.018                             # стенка литья башни — ОЦЕНКА, подобрана по массе рамы
T_TAIL, T_BELLY = 0.026, 0.024             # стенки хвостовой отливки и «живота» — ОЦЕНКА, по массе рамы (были 30 и 28 мм)
FORK_IN, FORK_Z = 0.045, (2.698, 2.914)    # вилка верхней опоры: прорезь ±45 мм ([190] план: проушина штока 84 мм), наружные грани
UP = [(2.345, 2.100), (2.345, 2.250), (2.325, 2.350), (2.260, 2.450), (2.250, 2.470), (2.250, 3.200), (2.880, 3.200), (2.880, 2.900), (2.930, 2.174), (2.930, 2.100)]
SBOX = [(1.812, 2.710), (2.150, 2.530), (2.260, 2.450), (2.378, 2.450), (2.378, 3.200), (1.812, 3.200)]
LOW = [(1.746, 1.397), (1.755, 1.446), (1.852, 1.978), (2.130, 1.978), (2.200, 1.984), (2.270, 2.010), (2.315, 2.050), (2.340, 2.100), (2.345, 2.180), (2.932, 2.180), (2.935, 2.116), (2.962, 2.072), (2.998, 1.970), (3.050, 1.882),
       (3.130, 1.812), (3.222, 1.738), (3.222, 1.332), (3.180, 1.318), (3.107, 1.302), (3.050, 1.250), (3.015, 1.170), (3.000, 1.080), (3.000, 0.813), (2.900, 0.813), (2.778, 0.832), (2.744, 0.835), (2.738, 1.100),
       (2.690, 1.220), (2.615, 1.335), (2.530, 1.378), (1.870, 1.378)]              # нижняя отливка сбоку: низ впереди дугой переходит в переднюю щеку проушины B, сзади — в заднюю ([190] сбоку, [441])
ARM = [(0.950, 2.945), (1.051, 2.945), (1.539, 2.762), (1.553, 2.735), (1.553, 2.600), (1.525, 2.545), (1.470, 2.525), (1.320, 2.512), (1.218, 2.492), (1.169, 2.470), (1.120, 2.427), (1.0935, 2.375),
       (1.072, 2.320), (1.040, 2.257), (0.950, 2.257)]                                              # консоль спереди (x, y). [190]
_xc, _R = 0.522, D.TOWER_NICHE_R
_q = [math.radians(a) for a in range(0, 91, 10)]
HEAD_XZ = [(D.TOWER_HEAD_X, 2.250), (D.TOWER_HEAD_X, 2.640)] + [(_xc + _R * math.sin(a), 2.826 - _R * math.cos(a)) for a in _q] + [(0.800, 2.826), (0.800, 2.250)]     # ниша в плане
HEAD_XY = [(D.TOWER_HEAD_X, 3.200), (D.TOWER_HEAD_X, 2.930)] + [(_xc + _R * math.sin(a), 2.744 + _R * math.cos(a)) for a in _q] + [(0.800, 2.744), (0.800, 3.200)]     # ниша спереди
LUG_CLIP = [(0.30, 0.70), (0.775, 0.805)] + [(0.775 + 0.058 * math.cos(math.radians(a)), 0.871 + 0.058 * math.sin(math.radians(a))) for a in range(-90, 1, 15)] + [(0.835, 1.100), (0.848, 1.200), (0.858, 1.350),
            (1.200, 1.500), (1.200, 2.400), (0.30, 2.400)]                                         # щёки проушины B спереди: наружная кромка продолжает кромку отливки ([441], IMG_2669)
_bx, _by, _bz = D.LOWER_B; _sb = D.STEER_BOX
ROOT = list(D.STEER_ROOT) + [(0.660, 1.520), (0.660, _sb["y"][0] + 0.012), (0.594, _sb["y"][0]), (_sb["xb"], _sb["y"][0])]
EYE = [(_bx + 0.115 * math.cos(math.radians(a)), _by + 0.115 * math.sin(math.radians(a))) for a in range(90, 228, 8)] + [(0.6275, 0.845), (0.6275, 0.60), (1.10, 0.60), (1.10, 1.40), (0.856, 1.185)]   # карман под ухо А-рычага: стенка за ухом — низ y 0,803, ступень на 85 мм ниже оси (B-B)


def smaxk(a, b, k):
    """Скругление ребра с радиусом, меняющимся от точки к точке."""
    h = np.clip(0.5 - 0.5 * (b - a) / k, 0.0, 1.0); return b * (1 - h) + a * h + k * h * (1 - h)


def _plane(P, A, B_, C):
    n = np.cross(np.subtract(B_, A), np.subtract(C, A)); n = n * np.sign(n[1]) / np.linalg.norm(n); return (P - np.asarray(A)) @ n


def tower_top(P):
    """Верх башни: площадка, скат вперёд, скат к консоли и скошенный треугольник A-B-C (отметка IMG_2666), впадина между скатами — галтель. Площадка — отдельно: боковая коробка скосом не режется (ступенька 50 мм у угла B, [208], [190])."""
    A, B_, C = D.TOWER_FACET; S = D.TOWER_SLOPE; y, z = P[:, 1], P[:, 2]
    side = _plane(P, A, C, (C[0], C[1], C[2] + 0.3)); tri = _plane(P, A, B_, C)
    fr = _plane(P, (0, S[0][1], S[0][0]), (1, S[0][1], S[0][0]), (0, S[1][1], S[1][0])); f2 = _plane(P, (0, S[1][1], S[1][0]), (1, S[1][1], S[1][0]), (0, S[2][1], S[2][0]))
    return SD.smax(SD.smax(SD.smin(side, tri, 0.060), fr, 0.020), f2, 0.020)


def steer_fan(P):
    """Место гильзы цилиндра поворота в задней стенке рукава (как в коробке рычага, hd785_steer_front)."""
    x, y, z = P.T; xp, zp = _sb["pin"]; h = np.abs(y - _sb["y_link"]) - 0.074
    s3 = np.maximum(np.hypot(x - xp, z - zp) - 0.132, h); fan = SD.poly2d(np.c_[x, z], [(xp, zp + 0.02), (xp + 0.02, zp - 0.02), (0.70, zp + 0.115), (0.70, zp - 0.3), (xp, zp - 0.3)]) - 0.050
    return SD.smax(np.minimum(s3, np.maximum(fan, h)), x - 0.602, 0.010)


def tower_out(y, z):
    """Наружная стенка нижней отливки: сзади — плоскость лонжерона, впереди — контур спереди [190], между ними грани с рёбрами по [208]."""
    col = np.interp(y, *zip(*D.TOWER_LOW_OUT)); a, b = D.RAIL_R_XO, D.RAIL_F_XO
    zs = [z0 + k * (y - y0) for z0, y0, k in D.TOWER_FACETS] + [np.full_like(y, 3.222)]; xs = [np.full_like(y, a), a + (col - a) * np.interp(y, [1.24, 1.42, 1.70, 2.087], [1.00, 0.60, 0.30, 0.96]), col, col, np.full_like(y, b)]
    xo = np.where(z < zs[0], a, b)
    for q0, q1, x0, x1 in zip(zs, zs[1:], xs, xs[1:]): u = np.clip((z - q0) / (q1 - q0), 0, 1); xo = np.where((z >= q0) & (z < q1), x0 + (x1 - x0) * u, xo)
    return xo


def steer_corner(P):
    """Нижний передний угол рукава: у стыка с коробкой R 135 (торец коробки на рис. 514), к щеке B сходит до R 30."""
    x, y, z = P.T; r = _sb["r_fb"] + (0.030 - _sb["r_fb"]) * step((x - 0.420) / 0.150); a, b = z - _sb["z"][1] + r, _sb["y"][0] + r - y
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def tower_solid(P, right):
    x, y, z = P.T; bx, by, back = D.TOWER_BLOCK; ya, yb = D.TOWER_SEAM; F0, F1, F2 = D.TOWER_FRONT
    xi = np.interp(y, [yb, 2.456], [D.TOWER_XI_SEAM, D.TOWER_XI])
    neck = lambda xc, r: np.minimum(np.hypot(x - xc, y - yb) - r, np.maximum(y - yb, xc - r - x))                                    # вогнутая галтель к поясу под боковой стенкой и консолью ([190])
    f = SD.smax(SD.smax(SD.poly2d(P[:, [2, 1]], UP), xi - x, 0.045), x - D.TOWER_XO, 0.025); f = SD.smax(f, -neck(D.TOWER_XO + 0.015, 0.072), 0.008)
    f = SD.smin(f, SD.smax(SD.poly2d(P[:, [0, 2]], HEAD_XZ), SD.poly2d(P[:, :2], HEAD_XY), 0.035), 0.008)                             # голова с нишей у поперечины
    zf, zb = F0 + F2 * (y - F1), np.interp(y, *zip(*back[::-1])); w = np.clip((x - 1.06) / 0.36, 0, 1); zmx = zf + (FORK_Z[1] - 0.004 - zf) * w; zmn = zb + (FORK_Z[0] - zb) * w; sl = np.maximum(z - zmx, zmn - z)
    f = SD.smin(f, SD.smax(SD.smax(SD.smax(np.maximum(sl, ya + 0.02 - y), x - bx, 0.020), -neck(bx + 0.015, 0.078), 0.008), 0.85 - x, 0.0), 0.012)                              # корень консоли на наружной стенке
    f = SD.smax(f, tower_top(P), 0.030)
    f = SD.smin(f, smaxk(SD.poly2d(P[:, :2], ARM), sl, 0.025 + 0.048 * step((y - 2.60) / 0.10)), 0.030)                               # консоль: верхние кромки R ≈ 73 мм, нижние — 25
    f = SD.smin(f, SD.smin(ext_x(P, SBOX, D.SIDE_BOX[0], D.SIDE_BOX[1] if right else D.FL_L_X - D.FL_T, 0.010), SD.box(P, (0.89, 2.90, 2.318), (D.TOWER_XO - 0.89, 0.35, 0.068), 0.010), 0.0), 0.012)   # боковая коробка и её передняя стенка z 2,386
    f = SD.smax(f, y - D.TOWER_TOP, 0.020)
    xo = tower_out(y, z); xr = D.RAIL_R_XI + (D.RAIL_F_XI - D.RAIL_R_XI) * step((z - 2.70) / 0.522)
    xl = xr + (D.TOWER_XI_SEAM - xr) * np.clip((y - 1.73) / (ya - 1.73), 0, 1) ** 2 * step((z - 2.20) / 0.15)                        # от пояса к лонжерону — пологая вогнутая дуга
    kr = 0.013 + (1.16 * D.TOWER_LOW_R - 0.013) * step((2.085 - y) / 0.04) * step((y - 1.28) / 0.06) * step((z - 2.80) / 0.10)      # передняя наружная кромка R 31
    low = SD.smax(SD.smax(smaxk(SD.poly2d(P[:, [2, 1]], LOW), x - xo, kr), xl - x, 0.010), SD.poly2d(P[:, :2], LUG_CLIP), 0.015)
    low = np.minimum(low, np.maximum(low - 0.006, np.abs(y - 0.5 * (ya + yb)) - 0.5 * (yb - ya)))                                  # пояс у стыка верхней и нижней отливок
    z0, z1 = _sb["z"]; zr = 3.000 + (z1 - 3.000) * step((y - np.interp(x, [0.400, 0.517, 0.655, 0.770], [0.780, 0.905, 1.054, 1.070])) / 0.060)     # низ передней стенки рукава — в плоскости щеки B, выше уступ 28 мм (рис. 440, 441)
    root = SD.smax(SD.poly2d(P[:, :2], ROOT), np.maximum(z - zr, z0 - z), 0.030); root = SD.smax(root, steer_corner(P), 0.006)                                                       # рукав к коробке рычага (рис. 515)
    return SD.smin(SD.smin(f, low, 0.012), root, 0.030)


def tower_fn(right):
    ax, ay, az = D.SUSP_A
    slot = [(ax + 0.30, ay + 0.02)] + [(ax + 0.114 * math.cos(math.radians(a)), ay + 0.114 * math.sin(math.radians(a))) for a in range(20, 181, 10)] + [(ax - 0.114, ay - 0.40), (ax + 0.30, ay - 0.40)]
    L = D.LUG_B; bo = D.BUSH_61160[3] + 0.0001; z0, z1 = _sb["z"]; y0, y1 = _sb["y"]

    def fn(P):
        x, y, z = P.T; s = tower_solid(P, right)
        pocket = SD.extrude(SD.poly2d(P[:, :2], EYE), z - _bz, -L["rear"][0], L["front"][0], 0.010); fan = np.maximum(steer_fan(P), 0.016 - pocket)
        cav = np.maximum(s + np.interp(x, [1.02, 1.10], [T_CAST, 0.030]), x - 1.290)                               # полость заходит в консоль до вилки, стенка там 30 мм — ОЦЕНКА; проушина B сплошная
        cav = np.maximum(np.maximum(np.maximum(cav, 0.024 - pocket), 0.026 - fan), np.minimum(1.210 - y, x - 0.580))
        out = s
        for bz, by, br, bh in D.TOWER_BOSSES:                                                                      # круглые приливы на наружной стенке
            xs = D.TOWER_XO if by > 2.2 else float(tower_out(np.array([by]), np.array([bz]))[0])
            xt = bh if bh > 0.5 else xs + bh; boss = np.maximum(np.hypot(z - bz, y - by) - br, np.maximum(xs - 0.018 - x, x - xt)); out = np.where(x > 0.75, np.minimum(out, boss), out)
        end = np.maximum(np.maximum(SD.box(P, (_sb["xb"], 0.5 * (y0 + y1), 0.5 * (z0 + z1)), (0.022, 0.5 * (y1 - y0) - 0.024, 0.5 * (z1 - z0) - 0.024), 0.0), -1.0), 0.022 - fan); end = np.maximum(end, steer_corner(P) + 0.024)     # открытый торец рукава у коробки
        f = np.maximum(np.maximum(out, -cav), -end)
        f = SD.smax(SD.smax(f, -pocket, 0.012), -fan, 0.004)
        for a, c in ((_bz + L["boss"], _bz + 0.100), (_bz - 0.100, _bz - L["boss"])): f = SD.smin(f, cz(P, _bx, _by, L["boss_r"], a, c, 0.003), 0.010)    # бобышки щёк B
        f = np.maximum(f, -SD.box(P, (_bx, 0.5 * (0.798 + 0.976), 3.0002 + 0.030), (0.0465, 0.089, 0.030), 0.002))                        # место под флажок пальца B: x ±39,5, y 0,805…0,969, z от 3,0005 — прилегает к лицу проушины z 3,000
        f = np.minimum(f, cz(P, _bx, _by + D.PIN_BOLTS["B"], D.PIN_BOSS_R, _bz + L["front"][1] - 0.020, _bz + D.PIN_BOSS["B"]))                # прилив стопорного болта пальца B
        f = np.maximum(f, -cz(P, _bx, _by, bo, 2.60, 3.10))
        f = SD.smax(f, -ext_z(P, slot, az - FORK_IN, az + FORK_IN, 0.012), 0.004)                                  # прорезь под проушину штока
        f = SD.smin(f, cz(P, ax - D.PIN_BOLTS["A"], ay, 0.024, FORK_Z[1] - 0.030, FORK_Z[1] + 0.010, 0.002), 0.004)      # площадка под флажок пальца A
        f = np.minimum(f, cz(P, ax - D.PIN_BOLTS["A"], ay, D.PIN_BOSS_R, FORK_Z[1] - 0.020, D.PIN_BOSS["A"]))                    # прилив стопорного болта
        f = np.maximum(f, -cz(P, ax, ay, 0.0403, 2.55, 3.05))                                                      # расточка под палец 561-40-81540
        for wz, wy in D.TOWER_WIN: f = np.maximum(f, -cx(P, wz, wy, D.TOWER_WIN_R, 0.40, 0.760))
        if right:                                                                                                  # труба выпуска: внутренняя стенка коробки и проход в вынос
            ey, ez = D.EXH_AXIS
            f = np.maximum(f, -cx(P, ez, ey, D.EXH_HOLE_R, 0.60, 0.74)); f = np.maximum(f, -SD.box(P, (1.03, 2.960, 2.0305), (0.040, 0.128, 0.150), 0.010))
        else:
            f = np.maximum(f, -SD.box(P, (1.00, D.FL_YC, D.FL_ZC), (0.040, 0.116, 0.111), 0.050))                   # окно фланца L.H.
        return f
    return fn


# ---------------------------------------------------------------- хвостовая отливка
_pz, _py = D.PIV[2], D.PIV[1]; _lz, _ly = D.LOCK_PIN[1], D.LOCK_PIN[0]
TAIL = list(D.TAIL_TOP) + arc(_pz, _py, 0.088, 70, 185) + \
       [(-2.712, 2.750), (-2.712, 2.620), (-2.760, 2.510), (-2.850, 2.415)] + arc(_lz, _ly, 0.084, 130, 275) + [(-2.700, 2.180), (-2.400, 2.140), (-2.280, 2.112), (-2.240, 2.135), (-1.610, 2.020)]


def tail_fn(P):
    x, y, z = P.T; tz, ty, r1, r0 = D.CROSS_TUBE; sx, sy, sz = D.SUSP_T
    w = step((z + 1.95) / 0.40); xa, xb = D.HORN_X[0] + (D.RAIL_R_XI - D.HORN_X[0]) * w, D.HORN_X[1] + (D.RAIL_R_XO - D.HORN_X[1]) * w
    s = SD.smax(SD.smax(SD.poly2d(P[:, [2, 1]], TAIL), x - xb, 0.012), xa - x, 0.012)
    s = SD.smin(s, cx(P, tz, ty, r1, 0.400, 0.640, 0.004), 0.110); s = SD.smin(s, cx(P, tz, ty, r1, 0.60, 0.800, 0.006), 0.010)      # раструб к поперечной трубе, кольцо снаружи
    boss = np.maximum(cx(P, sz, sy, 0.105, D.SUSP_BOSS_X[0], D.SUSP_BOSS_X[1], 0.008), -9.0); s = SD.smin(s, boss, 0.015)
    s = SD.smin(s, cx(P, _pz, _py, 0.086, D.HORN_X[0], D.HORN_X[1], 0.002), 0.004)
    pk = [(sz + 0.1116, 1.80), (sz + 0.1116, 2.440)] + [(sz + 0.0616 + 0.05 * math.cos(math.radians(a)), 2.440 + 0.05 * math.sin(math.radians(a))) for a in range(15, 91, 15)] + [(-3.10, 2.490), (-3.10, 1.80)]
    pocket = ext_x(P, pk, D.TAIL_POCKET[0], D.TAIL_POCKET[1], 0.010)
    keep = [cx(P, tz, ty, r0, 0.3, 0.9), cx(P, _pz, _py, 0.055, 0.5, 0.9), cx(P, -2.475, 2.631, 0.0595, 0.5, 0.9)]
    cav = np.maximum(s + T_TAIL, T_TAIL + 0.002 - pocket)
    for k in keep: cav = np.maximum(cav, 0.028 - k)
    f = np.maximum(s, -cav); f = np.maximum(f, -pocket)
    inner = np.minimum(cx(P, sz, sy, 0.070, D.TAIL_POCKET[0] - 0.02, sx - D.SUSP_BOSS_IN), cx(P, sz, sy, 0.070, sx + D.SUSP_BOSS_IN, D.TAIL_POCKET[1] + 0.02)); f = np.minimum(f, inner)
    for k in keep: f = np.maximum(f, -k)
    f = np.maximum(f, -cx(P, sz, sy, 0.0535, 0.5, 0.9)); return np.maximum(f, -cx(P, _lz, _ly, 0.031, 0.5, 0.9))


# ---------------------------------------------------------------- «живот»: шарнир нижнего рычага и опора цилиндра подъёма
_az, _ay = D.ARM_F[2], D.ARM_F[1]; _hz, _hy = D.HOIST_BOT[2], D.HOIST_BOT[1]
BELLY = [(0.626, D.rail_bot(0.626) + 0.006), (0.0, D.rail_bot(0.0) + 0.006), (-0.750, D.rail_bot(-0.750) + 0.006)] + [(z, D.rail_bot(z) + 0.006 if y is None else y) for z, y in D.BELLY_REAR] + [(-0.738, 1.600), (-0.738, 1.313), (-0.745, 1.180)] + arc(_az, _ay, 0.128, 160, 262, 8) + arc(_hz, _hy, 0.190, 235, 318, 8) + list(D.BELLY_FRONT)[::-1]
HOIST_X = (0.745, D.HOIST_FACE)          # гнездо бобышки 561-46-61390: дно и лицо, |x|


def belly_fn(P):
    x, y, z = P.T; c = D.ARM_F[0]
    s = ext_x(P, BELLY, D.RAIL_R_XI, D.RAIL_R_XO, 0.012)
    s = SD.smin(s, cx(P, _hz, _hy, 0.150, 0.740, HOIST_X[1], 0.006), 0.008)                                     # кольцо вокруг гнезда (рис. 440, деталь D)
    s = SD.smin(s, cx(P, _az, _ay, 0.100, c - D.ARM_CHEEK[1], c + D.ARM_CHEEK[1], 0.006), 0.010)
    s = SD.smin(s, cx(P, _az, _ay + D.PIN_81211[2], D.FLAG_BOSS[0], c + 0.05, c + D.FLAG_BOSS[1], 0.003), 0.006)   # прилив болта флажка
    tz, ty, t1, t0, tx = D.LOW_TUBE; s = SD.smin(s, cx(P, tz, ty, t1, tx, 0.640, 0.003), 0.090)                    # раструб к нижней поперечной трубе
    bore = cx(P, tz, ty, t0, 0.30, 0.600)
    pk = [(_az + 0.135 * math.cos(math.radians(a)), _ay + 0.135 * math.sin(math.radians(a))) for a in range(-90, 91, 10)] + [(-1.20, _ay + 0.135), (-1.20, _ay - 0.60), (_az, _ay - 0.60)]
    pocket = ext_x(P, pk, c - D.ARM_CHEEK[0], c + D.ARM_CHEEK[0], 0.010)
    cav = np.maximum(np.maximum(s + T_BELLY, 0.026 - pocket), 0.030 - cx(P, _hz, _hy, 0.0702, HOIST_X[0], 1.1)); cav = np.maximum(cav, 0.028 - bore)
    f = np.maximum(np.maximum(np.maximum(s, -cav), -pocket), -bore); f = np.maximum(f, -cx(P, _az, _ay, 0.0535, 0.4, 1.0))
    return np.maximum(f, -cx(P, _hz, _hy, 0.0702, HOIST_X[0], 1.1))


# ---------------------------------------------------------------- проушины A-рычага B и C (оси пальца — вдоль w)
def lug_body(key="C", sx=1):
    """Проушина A-рычага C по разрезу стр. 160: два листа с бобышками на лонжероне. +w — вперёд-наружу. Проушина B отлита с башней (tower_fn)."""
    c = D.LOWER_C; a_ = math.radians(D.LUG_C_ANG); w = Vector((math.sin(a_), 0, math.cos(a_))); v = Vector((0, 1, 0)); u = v.cross(w)
    E = np.array([list(u), list(v), list(w)]).T; top = D.rail_f_bot(c[2]) + 0.035 - c[1]
    L = D.LUG_C; pl = SD.hull_circles([(0, 0, 0.082), (-0.075, top - 0.01, 0.010), (0.075, top - 0.01, 0.010)]); Y2 = [(L["plate"], 1), (L["plate"], -1)]; br, bo, hw = L["boss_r"], L["boss"], 0.085

    def fn(P):
        q = SD.poly2d(P[:, :2], pl); f = None
        for (a, b), sg in Y2:
            g = SD.extrude(q, P[:, 2] * sg, a, b, 0.005); h = SD.cyl(P * [1, 1, sg], (0, 0, 0), 2, br, bo[0], min(bo[1], b + 0.011), 0.003); g = SD.smin(g, h, 0.008); f = g if f is None else np.minimum(f, g)
        f = SD.smin(f, SD.box(P, (0, top - 0.018, 0.5 * (Y2[0][0][1] - Y2[1][0][1])), (hw, 0.018, 0.5 * (Y2[0][0][1] + Y2[1][0][1])), 0.004), 0.030)
        f = np.minimum(f, SD.cyl(P, (0, D.PIN_BOLTS[key], 0), 2, D.PIN_BOSS_R, Y2[0][0][1] - 0.020, D.PIN_BOSS[key]))                # прилив стопорного болта
        return np.maximum(f, -SD.cyl(P, (0, 0, 0), 2, D.BUSH_61160[3] + 0.0001, -0.3, 0.3))
    return SD.Grid(c, E, (-0.1100371, -0.1400371, -0.1500371), (0.11, top + 0.01, 0.16), 0.004).mesh_fn(fn), c, u, w, D.PIN_BOSS[key]


# ================================================================ сетки: перевод, зеркало, проверка
STAT = []


def genus(bm):
    """[(род, объём м³)] по оболочкам и число незамкнутых рёбер."""
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); par = np.arange(len(bm.verts))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in bm.edges:
        a, b = find(e.verts[0].index), find(e.verts[1].index)
        if a != b: par[a] = b
    r = np.array([find(i) for i in range(len(par))]); V = {}; E = {}; F = {}; W = {}
    for k in r: V[k] = V.get(k, 0) + 1
    for e in bm.edges: k = r[e.verts[0].index]; E[k] = E.get(k, 0) + 1
    for f in bm.faces:
        k = r[f.verts[0].index]; F[k] = F.get(k, 0) + 1; p = [v.co for v in f.verts]
        for i in range(1, len(p) - 1): W[k] = W.get(k, 0.0) + p[0].dot(p[i].cross(p[i + 1])) / 6.0
    return sorted(((1 - (V[k] - E[k] + F[k]) // 2, W[k]) for k in V), key=lambda q: -abs(q[1])), sum(1 for e in bm.edges if len(e.link_faces) != 2)


def hole_cyl(p, a, r, L):
    """Резец глухого отверстия глубиной L от точки p вдоль a (машинные оси), начало на 3 мм снаружи. SD._cyl_bm строит цилиндр от СЕРЕДИНЫ: до 22.12.2026 отверстия были вдвое мельче."""
    a = Vector(a).normalized(); b = _base(); return SD._cyl_bm(b._bl(Vector(p) + a * ((L - 0.003) / 2)), b._bl(a), r, L + 0.003, 20)


def spot_face(p, a, ri, ro, h):
    """Резец-кольцо: чистовая площадка под флажок пальца вокруг прилива стопорного болта (поле с шагом 4…5 мм размывает угол между приливом и площадкой)."""
    c = bmesh.new(); _base()._tube(c, Vector(p), Vector(a).normalized(), ri, ro, h, 32); bmesh.ops.recalc_face_normals(c, faces=c.faces[:]); return c


def put(bm, body, sx, tag, want=None, drill=(), spot=()):
    """Отливка (машинные оси, левый борт) → в общую сетку: зеркало, перевод в Blender, сверловка (точка, ось внутрь, r, глубина) в машинных осях борта, проверка."""
    b = _base()
    if sx < 0:
        for v in body.verts: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(body, faces=body.faces[:])
    for v in body.verts: v.co = b._bl(v.co)
    g0, o0 = genus(body); V0 = sum(w for _, w in g0)
    if drill:
        cut = bmesh.new()                                                                       # все отверстия отливки — одним булевым вычитанием (по одному — минуты)
        for p, a, r, L in drill:
            c = hole_cyl(p, a, r, L); m_ = bpy.data.meshes.new("cut"); c.to_mesh(m_); c.free(); cut.from_mesh(m_); bpy.data.meshes.remove(m_)
        for q in spot: c = spot_face(*q); m_ = bpy.data.meshes.new("cut"); c.to_mesh(m_); c.free(); cut.from_mesh(m_); bpy.data.meshes.remove(m_)
        _bool_once(body, cut); cut.free()
    g, o = genus(body); V = sum(w for _, w in g); STAT.append((tag, sx, [q[0] for q in g], want, o, V))
    print("  %-10s %+d: род %s (ожидалось %s), открытых рёбер %d, объём %.4f → %.4f м³, вершин %d" % (tag, sx, [q[0] for q in g], want, o, V0, V, len(body.verts)), flush=True)
    me = bpy.data.meshes.new("tmp"); body.to_mesh(me); body.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def _bool_once(bm, cutter):
    """EXACT-вычитание непересекающихся резцов без проверки самопересечений (SD.bool_bm с use_self на 145 тыс. вершин — минуты на отверстие)."""
    ms = []; os_ = []
    for k, q in enumerate((bm, cutter)):
        me = bpy.data.meshes.new("b%d" % k); q.to_mesh(me); o = bpy.data.objects.new("b%d" % k, me); bpy.context.scene.collection.objects.link(o); ms.append(me); os_.append(o)
    m = os_[0].modifiers.new("b", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.use_self = False; m.object = os_[1]
    new = bpy.data.meshes.new_from_object(os_[0].evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(new)
    for o in os_: bpy.data.objects.remove(o, do_unlink=True)
    for me in ms + [new]: bpy.data.meshes.remove(me)


def grid(fn, lo, hi, h):
    """Отливка по полю; закрытые полости — нормалями внутрь (mesh() разворачивает все оболочки наружу, и полость считалась бы металлом)."""
    lo = tuple(q - 3.71e-5 for q in lo)                                                          # узлы не на плоскостях детали: иначе вырожденные грани и открытые рёбра
    bm = SD.Grid((0, 0, 0), np.eye(3), lo, hi, h * COARSE).mesh_fn(fn); bm.verts.ensure_lookup_table(); seen = set(); sh = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); isl = []
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                q = e.other_vert(a)
                if q.index not in seen: seen.add(q.index); st.append(q)
        sh.append(isl)
    sh.sort(key=len, reverse=True); big = np.array([v.co[:] for v in sh[0]]); lo_, hi_ = big.min(0), big.max(0); kill = []
    for isl in sh[1:]:
        q = np.array([v.co[:] for v in isl]); fs = list({f for v in isl for f in v.link_faces})
        if len(isl) < 200: kill += isl; continue                                               # крошка сетки (< 200 вершин) — не деталь
        assert (q.min(0) >= lo_).all() and (q.max(0) <= hi_).all(), "отдельное тело в отливке"
        bmesh.ops.reverse_faces(bm, faces=fs)
    if kill: bmesh.ops.delete(bm, geom=kill, context='VERTS')
    return bm


def tower(right): return grid(tower_fn(right), (_sb["xb"] - 0.012, 0.79, 1.74), (1.57, 3.15, 3.24), 0.009)
def tail(): return grid(tail_fn, (0.39, 2.00, -2.93), (0.82, 2.98, -1.49), 0.006)
def belly(): return grid(belly_fn, (0.375, 0.78, -0.96), (0.83, 1.93, 0.66), 0.006)


# ================================================================ листовые части
def cached(tag, mk):
    """Отливка из кэша V3_CACHE (файл по хэшу кода и шага сетки) или счёт; build_all.sh считает отливки параллельно до сборки."""
    import hashlib
    d = os.environ.get("V3_CACHE")
    if not d: return mk()
    h = hashlib.sha1(b"".join(open(os.path.join(HERE, q), "rb").read() for q in ("hd785_frame_v3.py", "hd785_frame_dims.py", "hd785_sdf.py")) + os.environ.get("V3_GRID", "").encode()).hexdigest()[:12]
    p = os.path.join(d, "%s_%s.npz" % (tag, h)); m = bmesh.new()
    if not os.path.exists(p):
        m = mk(); m.verts.index_update(); os.makedirs(d, exist_ok=True); V = np.array([v.co[:] for v in m.verts]); F = [[v.index for v in f.verts] for f in m.faces]
        np.savez(p, V=V, F=np.array([q + [-1] * (4 - len(q)) for q in F], np.int32)); return m
    q = np.load(p); vs = [m.verts.new(v) for v in q["V"]]
    for f in q["F"]: m.faces.new([vs[i] for i in f if i >= 0])
    m.normal_update(); return m


def bead(bm, pts, leg=0.010):
    b = _base(); t = bmesh.new(); SD.bead(t, pts, leg, pitch=0.020, seg=8)
    for v in t.verts: v.co = b._bl(v.co)
    me = bpy.data.meshes.new("tmp"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def rails(bm, sx):
    b = _base(); X = lambda a, c: sorted((sx * a, sx * c)); W = D.WALL; TP = D.TOP_PLATE; t, u = D.rail_top, D.rail_bot
    # ---- сзади: от стыка с башней (верх z 1,852, низ 1,755) до хвостовой отливки (верх −1,51, низ −1,61)
    zt0, zb0, zt1, zb1 = 1.852, 1.755, D.CASTING_Z, -1.610; xi, xo = D.RAIL_R_XI, D.RAIL_R_XO
    side = [(zb0, u(zb0)), (zt0, t(zt0)), (zt1, t(zt1)), (zb1, u(zb1)), (-0.75, u(-0.75))]
    thr = [b._circ(z, y, 0.0105, 16)[::-1] for z, y in list(D.TXF_BOLTS[:2]) + list(D.TANK_L if sx > 0 else D.TANK_R)]                       # сквозные под болты поз. 9 (нижние два идут под лонжероном)
    b._prism_zy(bm, b._ccw(side), *X(xi, xi + W), thr + [b._circ(z, y, 0.00875, 16)[::-1] for z, y in TXR_BOLTS] + [b._circ(*TXR_DOWEL, 0.0091, 16)[::-1]]); b._prism_zy(bm, b._ccw(side), *X(xo - W, xo), thr)
    e = 0.0004; k = lambda z, d: (z, t(z) - d)
    b._prism_zy(bm, b._ccw([k(zt0 - 0.002, 0), k(zt1 + 0.002, 0), k(zt1 + 0.002 - 0.007, TP), k(zt0 - 0.002 - 0.007, TP)]), *X(xi + W - e, xo - W + e))
    b._prism_zy(bm, b._ccw([(zb0 + 0.002, u(zb0)), (-0.75, u(-0.75)), (zb1 + 0.002, u(zb1)), (zb1 + 0.006, u(zb1) + W), (-0.75, u(-0.75) + W), (zb0 + 0.006, u(zb0) + W)]), *X(xi + W - e, xo - W + e))
    for x in (xi + W, xo - W):                                                                # швы полок с боковинами
        bead(bm, [Vector((sx * x, t(z) - TP, z)) for z in (zt0 - 0.05, zt1 + 0.05)]); bead(bm, [Vector((sx * x, u(z), z)) for z in (zb0 - 0.02, -0.75, zb1 + 0.02)])   # верх — изнутри: на полку ложатся подушки кузова
    for x in (xi, xo):                                                                        # стыковые швы с литьём
        bead(bm, [Vector((sx * x, u(zb0) + 0.01, zb0)), Vector((sx * x, t(zt0) - 0.01, zt0))]); bead(bm, [Vector((sx * x, u(zb1) + 0.01, zb1)), Vector((sx * x, t(zt1) - 0.01, zt1))])
    # ---- короб под лонжероном от «живота» до вилки тяги ([208], [441], рис. 440)
    lb = list(D.LOW_BOX); z0, z1 = lb[0][0], lb[-1][0]; side = lb + [(z1, u(z1)), (-0.9165, u(-0.9165))]
    b._prism_zy(bm, b._ccw(side), *X(xi, xi + W)); b._prism_zy(bm, b._ccw(side), *X(xo - W, xo)); b._prism_zy(bm, b._ccw(lb + [(z, y + W) for z, y in lb[::-1]]), *X(xi + W - e, xo - W + e))
    for x in (xi + W, xo - W): bead(bm, [Vector((sx * x, y, z)) for z, y in lb[:1] + lb[1:]])
    for x in (xi, xo):
        bead(bm, [Vector((sx * x, u(z), z)) for z in (-0.93, z1 + 0.01)]); bead(bm, [Vector((sx * x, lb[-1][1] + 0.01, z1)), Vector((sx * x, u(z1) - 0.01, z1))]); bead(bm, [Vector((sx * x, lb[0][1] + 0.012, z0 + 0.002)), Vector((sx * x, u(-0.92) - 0.012, -0.918))])
    # ---- спереди: от башни (z 3,222) до задней грани бампера
    za, zb = D.Z_STEP_F, D.BUMPER_ZM; t, u = D.rail_f_top, D.rail_f_bot; xi, xo = D.RAIL_F_XI, D.RAIL_F_XO
    side = [(za, u(za)), (za, t(za)), (zb, t(zb)), (zb, u(zb))]
    b._prism_zy(bm, b._ccw(side), *X(xi, xi + W)); b._prism_zy(bm, b._ccw(side), *X(xo - W, xo))
    for f, d in ((t, -W), (u, W)): b._prism_zy(bm, b._ccw([(za + 0.002, f(za)), (zb - 0.002, f(zb)), (zb - 0.002, f(zb) + d), (za + 0.002, f(za) + d)]), *X(xi + W - e, xo - W + e))
    for x in (xi + W, xo - W):
        for f in (t, u): bead(bm, [Vector((sx * x, f(z), z)) for z in (za + 0.02, zb - 0.02)])
    for x in (xi, xo): bead(bm, [Vector((sx * x, u(za) + 0.01, za)), Vector((sx * x, t(za) - 0.01, za))])


def crossbeam(bm):
    b = _base(); s = b._ccw(D.CROSS_SEC); w = D.CROSS_X + 0.004
    b._prism_zy(bm, s, -w, w, [b._offset_zy(s, D.WALL)[::-1]])
    for sx in (1, -1): bead(bm, [Vector((sx * D.CROSS_X, y, z)) for z, y in s + s[:1]], 0.010)


def flanges(bm):
    """Фланцы задних опор палубы J3210: раскладка отверстий прежняя (под болты опор), место — новое."""
    b = _base(); zc, yc, h = D.FL_ZC, D.FL_YC, D.FL_HALF
    hs = [(zc + dz, yc + dy) for dz in (-0.17, -0.102, -0.034, 0.034, 0.102, 0.17) for dy in (-0.185, 0.185)] + [(zc + dz, yc + dy) for dz in (-0.185, 0.185) for dy in (-0.09, 0.0, 0.09)]
    win = [(zc + p * 0.062 - 0.050 * math.cos(a), yc + q * 0.066 + 0.050 * math.sin(a)) for p, q, a0 in ((-1, -1, -90), (-1, 1, 0), (1, 1, 90), (1, -1, 180)) for a in np.radians(np.linspace(a0, a0 + 90, 9))]    # окно 0,224 × 0,232 с углами R 50 ([190] сбоку)
    sq = [(zc - h, yc - h), (zc + h, yc - h), (zc + h, yc + h), (zc - h, yc + h)]
    b._prism_zy(bm, sq, D.FL_L_X - D.FL_T, D.FL_L_X, [win] + [b._circ(a, c, 0.0105, 12)[::-1] for a, c in hs])
    bead(bm, [Vector((D.FL_L_X - D.FL_T, y, z)) for z, y in sq + sq[:1]], 0.009)
    # вынос R.H.: короб из четырёх листов и фланец «П» (низ открыт под трубу выпуска)
    x0, x1, z0, z1 = D.ARM_R; y0, y1 = D.ARM_R_Y; t = 0.016; e = 0.0004; xf = D.FL_R_X
    b._box(bm, xf + D.FL_T - 0.001, x0 + 0.006, y1 - t, y1, z0, z1); b._box(bm, xf + D.FL_T - 0.001, x0 + 0.006, y0, y0 + t, z0, z1)
    for za in (z0, z1 - t): b._box(bm, xf + D.FL_T - 0.001, x0 + 0.006, y0 + t - e, y1 - t + e, za, za + t)
    hs7 = [(zc + dz, yc + dy) for dz, dy in ((-0.17, 0.185), (0.0, 0.185), (0.17, 0.185), (-0.185, 0.0), (0.185, 0.0), (-0.17, -0.185), (0.17, -0.185))]
    pw, pt = 0.125, 3.075
    pi = [(zc - h, yc - h), (zc - pw, yc - h), (zc - pw, pt), (zc + pw, pt), (zc + pw, yc - h), (zc + h, yc - h), (zc + h, yc + h), (zc - h, yc + h)]
    b._prism_zy(bm, pi, xf, xf + D.FL_T, [b._circ(a, c, 0.00775, 12)[::-1] for a, c in hs7])
    for x in (x0, xf + D.FL_T): bead(bm, [Vector((x, y, z)) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1), (y0, z0))], 0.008)


def arm_tabs(bm):
    """Две гнутые скобы на плече R.H. (рис. 637, 444): верхняя полка с двумя отверстиями, загиб по краю R 18, косынки по торцам, шов по стенке."""
    b = _base(); t = 0.012; ro, ri = 0.018, 0.006; e = 0.0004
    for x0, x1, zw, z1, y, lip, side, holes, dh, dn in (D.ARM_TAB_F, D.ARM_TAB_R):
        s = 1 if z1 > zw else -1; q = np.radians(np.linspace(90, 0, 7)); zc, yc = z1 - s * ro, y - ro
        pr = [(zw - s * 0.004, y)] + [(zc + s * ro * math.cos(a), yc + ro * math.sin(a)) for a in q] + [(z1, y - lip), (z1 - s * t, y - lip)] + [(zc + s * ri * math.cos(a), yc + ri * math.sin(a)) for a in q[::-1]] + [(zw - s * 0.004, y - t)]
        k = bmesh.new(); b._prism_zy(k, b._ccw(pr), x0, x1); bmesh.ops.recalc_face_normals(k, faces=k.faces[:]); v0 = k.calc_volume()
        for hx, hz in holes:
            c = bmesh.new(); b._rev(c, (hx, y - 0.05, hz), (0, 1, 0), [(0.0, 0.0), (dh / 2, 0.0), (dh / 2, 0.1), (0.0, 0.1)], 24); bmesh.ops.remove_doubles(c, verts=c.verts[:], dist=1e-7); bmesh.ops.recalc_face_normals(c, faces=c.faces[:]); k = SD.bool_bm(k, c, "DIFFERENCE") or k
        v1 = k.calc_volume(); assert abs((v0 - v1) - 2 * math.pi * dh ** 2 / 4 * t) < 0.05 * (v0 - v1), ("скоба: отверстия", v0, v1)
        m = bpy.data.meshes.new("tab"); k.to_mesh(m); k.free(); bm.from_mesh(m); bpy.data.meshes.remove(m)
        for xa in (x0 + e, x1 - 0.010 - e): b._prism_zy(bm, b._ccw([(zw - s * 0.004, y - t + e), (z1 - s * (t - e), y - t + e), (z1 - s * (t - e), y - lip), (zw - s * 0.004, y - side)]), xa, xa + 0.010)
        if dn:
            for hx, hz in holes: b._tube(bm, (hx, y - t + e, hz), (0.0, -1.0, 0.0), dn / 2, 0.0165, 0.018 + e, 24)      # приварные гайки М20
        bead(bm, [Vector(p) for p in ((x0, y - side, zw), (x0, y, zw), (x1, y, zw), (x1, y - side, zw))], 0.006)


def loft(bm, A, B):
    """Тело между двумя контурами из одинакового числа точек (x, y, z); нормали наружу — по знаку объёма."""
    b = _base(); va, vb = [bm.verts.new(b._bl(p)) for p in A], [bm.verts.new(b._bl(p)) for p in B]; n = len(A)
    fs = [bm.faces.new(va[::-1]), bm.faces.new(vb)] + [bm.faces.new((va[i], va[(i + 1) % n], vb[(i + 1) % n], vb[i])) for i in range(n)]
    fs = bmesh.ops.triangulate(bm, faces=fs)["faces"]
    if sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in fs) < 0: bmesh.ops.reverse_faces(bm, faces=fs)


def post(bm, sx):
    """Передняя стойка: стенка вперёд, полки глубиной по post_rear_z, голова под болты J3220; R.H. — задний лист, блок клапана слива, бобышки (рис. 193)."""
    import hd785_front_support as FS
    b = _base(); X = lambda a, c: sorted((sx * a, sx * c)); t = 0.012; xi, xo, yt = D.POST_XI, D.POST_XO, D.POST_TOP; y0 = 1.345; fz, rz = D.post_front_z, lambda y: D.post_rear_z(y, sx); rows = FS.bolt_rows(sx)
    yh, th = D.HEAD_FLOOR[sx], D.HEAD_T; hb = list(D.HEAD_BACK)[:-1] + [(D.HEAD_BACK[-1][0], yh)]; zh = lambda y: float(np.interp(y, [q[1] for q in hb], [q[0] for q in hb])); two = D.FLANGE_L2 if sx > 0 else []
    low = [(fz(y0), y0), (rz(y0), y0), (rz(2.25), 2.25)]
    hn = list(D.HEAD_BACK_IN)[:-1]; inn = low + [(rz(2.36), 2.36)] + hn + ([(4.290, yh)] if sx > 0 else [(4.290, 2.945), (4.334, 3.000), (4.334, yt)]) + [(fz(yh if sx > 0 else yt), yh if sx > 0 else yt)]       # внутренняя полка: у R.H. — до верха стойки
    out = low + [(rz(2.36), 2.36)] + hb + [(fz(yh), yh)]                                                                          # наружная: голова по фланцу опоры J3220
    pz, py, pr = D.HEAD_PORT; port = b._circ(pz, py, pr, 32)[::-1]
    hi = [b._circ(z, y, 0.0051, 16)[::-1] for z, y in b.BR12_HOLES]
    if sx < 0: hi += [b._circ(z, y, 0.0051, 16)[::-1] for z, y in D.POST_R_HOLES] + [[(D.POST_R_OVAL[0] + 0.018 * math.cos(a), D.POST_R_OVAL[1] + 0.030 * math.sin(a)) for a in np.linspace(0, -2 * math.pi, 24, endpoint=False)]]
    if sx < 0: hi += [b._circ(z, y, 0.00875, 16)[::-1] for z, y in D.BLOCK_R_HOLES]
    b._prism_zy(bm, b._ccw(inn), *X(xi, xi + t), hi)
    b._prism_zy(bm, b._ccw(out), *X(xo - t, xo), [b._circ(z, y, 0.012, 16)[::-1] for z, y in list(rows) + two] + [port])
    # передняя стенка: у L.H. верх вырезан под вязкую опору кабины, у R.H. — во всю ширину до верха
    ev = Vector((0.0, 1.0, D.POST_F[1])).normalized(); ew = Vector((0.0, -ev.z, ev.y)); a0, a1 = xi + t, xo - t; Lv = lambda y: (y - y0) / ev.y
    web = [(a0, 0.0), (a1, 0.0), (a1, Lv(yh)), (D.HEAD_NOTCH[-1][0], Lv(yt))] + [(x, Lv(yt if y is None else y)) for x, y in D.HEAD_NOTCH[::-1][1:]] + [(a0, Lv(yt))] if sx > 0 else [(a0, 0.0), (a1, 0.0), (a1, Lv(yt)), (a0, Lv(yt))]
    wh = [b._circ(x, Lv(y), 0.007, 16)[::-1] for x, y in D.WEB_HOLES] + ([[(1.30, 0.25), (1.30, 0.55), (1.44, 0.55), (1.44, 0.25)]] if sx < 0 else [])
    if sx < 0: web = [(-p, q) for p, q in web][::-1]; wh = [[(-p, q) for p, q in r][::-1] for r in wh]
    b._prism_uv(bm, Vector((0.0, y0, fz(y0))) - ew * t, (1, 0, 0), ev, ew, web, t, wh)
    # голова — пустотелая (окно Ø100 в наружной стенке, рис. 441 / 449): усиление с резьбой М22 (Ø19,3 × 40) у наружной полки, задний лист, горизонтальный лист
    wz = lambda y: fz(y) - t - 0.0005; tb = 0.022; hd = hb[:-1] + [(4.290, yh - th - 0.0003), (wz(yh - th), yh - th - 0.0003), (wz(2.392), 2.392)]
    b._prism_zy(bm, b._ccw(hd), *X(xo - t - 0.040, xo - t), [b._circ(z, y, 0.00965, 16)[::-1] for z, y in list(rows) + two] + [port])
    loft(bm, *[[(sx * x, y, z) for z, y in q + [(z + tb, y) for z, y in q[::-1]]] for x, q in ((a0 - 0.0004, hn + [(4.290, yh - th - 0.0003)]), (xo - t - 0.0396, hb[:-1] + [(4.290, yh - th - 0.0003)]))])   # задний лист: скос у внутренней полки положе, чем у наружной
    if sx < 0:
        for x, y in D.HEAD_CLIPS: b._tube(bm, (x, y, zh(y) + 0.002), (0.0, 0.0, -1.0), 0.0042, 0.010, 0.017, 24)
    zr, zf = 4.290, fz(yh) - t - 0.0005; mx, my_, mz = D.CAB_MOUNT; m20 = [(mx + p, mz + q) for p in (-0.066, 0.066) for q in (-0.064, 0.064)]; bk = 0.030 if sx < 0 else 0.0
    hc = [b._circ(mx, mz, 0.065, 40)[::-1]] + [b._circ(x, z, 0.00875, 16)[::-1] for x, z in m20] if sx > 0 else []
    pl = [(sx * (a0 + bk + 0.0003), zr), (sx * (a1 - 0.0003), zr), (sx * (a1 - 0.0003), zf), (sx * (a0 + bk + 0.0003), zf)][::sx]; b._prism_xz(bm, pl, yh - th, yh, hc)
    if sx > 0:
        for x, z in m20: b._tube(bm, (x, yh - th + 0.0003, z), (0.0, -1.0, 0.0), 0.00875, 0.021, 0.022, 24)                      # приварные бобышки под резьбу М20 — ОЦЕНКА
    else:                                                                                                                        # площадки под болты М20 платформы палубы и плита с 6 резьбами
        b._prism_zy(bm, b._ccw(D.BLOCK_R), *X(a0 - 0.0004, a0 + bk), [b._circ(z, y, 0.00875, 16)[::-1] for z, y in D.BLOCK_R_HOLES])
        for (p0, p1, z0, hx, hz), lo in ((D.PAD_R_IN, a0 + bk - 0.0004), (D.PAD_R_OUT, None)):
            p0 = lo if lo else p0; zt = fz(yt) - t - 0.0005; b._prism_xz(bm, [(-p0, z0), (-p1, z0), (-p1, zt), (-p0, zt)][::-1], yt - 0.020, yt, [b._circ(-hx, hz, 0.00875, 16)[::-1]]); b._tube(bm, (-hx, yt - 0.0197, hz), (0.0, -1.0, 0.0), 0.00875, 0.019, 0.016, 24)
        p0, p1, z0 = D.PAD_R_OUT[:3]; b._box(bm, -p1, -p0, yh - 0.0004, yt - 0.0197, z0, z0 + 0.012); wq = [(z0 + 0.0117, yh - 0.0004), (fz(yh) - t, yh - 0.0004), (fz(yt - 0.02) - t, yt - 0.0197), (z0 + 0.0117, yt - 0.0197)]; b._prism_zy(bm, b._ccw(wq), *X(p1 - 0.012, p1))
        bead(bm, [Vector((-p1, yh, z0)), Vector((-p0, yh, z0))], 0.006); bead(bm, [Vector((-p1, yh, z)) for z in (z0 + 0.01, fz(yh) - t - 0.01)], 0.006)
    for x in (a0 + bk, a1): bead(bm, [Vector((sx * x, yh, z)) for z in (zr + 0.02, zf - 0.01)], 0.006)
    bead(bm, [Vector((sx * x, yh - 0.004, zr)) for x in (a0 + 0.01, a1 - 0.01)], 0.006)
    for x in (a0, a1): bead(bm, [Vector((sx * x, y, fz(y) - t)) for y in (y0 + 0.02, 2.36)], 0.006)
    if sx < 0:                                                                                # задний лист и детали рис. 193
        ya, yb = D.POST_R_BACK; kr = D.POST_R[-1][1]; er = Vector((0.0, 1.0, kr)).normalized(); en = Vector((0.0, kr, -1.0)).normalized(); Lb = (yb - ya) / er.y - 0.035; O = lambda x, y: Vector((x, y, rz(y)))
        b._prism_uv(bm, O(0.0, ya) - en * 0.010, (1, 0, 0), er, en, [(-a1, 0.0), (-a0, 0.0), (-a0, Lb), (-a1, Lb)], 0.010, [])
        for x, y in D.POST_R_BACK_BOSSES: b._tube(bm, O(x, y) - en * 0.0005, en, 0.0042, 0.011, 0.016, 24); bead(bm, [O(x, y) + (Vector((1, 0, 0)) * math.cos(a) + er * math.sin(a)) * 0.011 for a in np.linspace(0, 2 * math.pi, 17)], 0.003)
        x, y, wd, hg, dp = D.DRAIN_BOSS; blk = bmesh.new(); c = O(x, y); q = [c + Vector((1, 0, 0)) * p * wd / 2 + er * s * hg / 2 + en * d for d in (-0.0005, dp) for p, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; vs = [blk.verts.new(b._bl(p)) for p in q]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): blk.faces.new([vs[i] for i in f])
        bmesh.ops.recalc_face_normals(blk, faces=blk.faces[:]); v0 = blk.calc_volume()
        for p, a, L in ((c + er * hg / 2 + en * dp * 0.55, -er, 0.034), (c + en * dp, -en, 0.026)):   # резьбы ниппеля (сверху) и клапана (сзади), каналы сходятся
            k = hole_cyl(p, a, 0.0058, L); SD.bool_bm(blk, k); k.free()
        print("  блок клапана слива: объём %.1f → %.1f см³" % (v0 * 1e6, blk.calc_volume() * 1e6)); me = bpy.data.meshes.new("tmp"); blk.to_mesh(me); blk.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        bead(bm, [c + Vector((1, 0, 0)) * p * wd / 2 + er * s * hg / 2 for p, s in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], 0.005)


def brace(bm, sx):
    b = _base(); T, Q = D.BRACE_T, D.BRACE_P; p0, p1 = Vector((sx * Q[0], Q[1], Q[2])), Vector((sx * T[0], T[1], T[2] - 0.05)); F0, F1, F2 = D.TOWER_FRONT; zt = lambda y: F0 + F2 * (y - F1)      # торец у башни — по её наклонной передней грани
    b._tube_cut(bm, p0, p1, 0.083, D.BRACE_R, ((0.0, 2.717, 4.287), Vector((0.0, 0.0, 1.0))), ((0.0, T[1], zt(T[1]) - 0.003), Vector((0.0, -F2, 1.0))), 40)
    for zs in (lambda y: 4.290, zt):
        x = T[0] + (Q[0] - T[0]) * (zs(T[1]) - T[2]) / (Q[2] - T[2]); bead(bm, [Vector((sx * x + D.BRACE_R * 1.02 * math.cos(a), T[1] + D.BRACE_R * math.sin(a), zs(T[1] + D.BRACE_R * math.sin(a)))) for a in np.linspace(0, 2 * math.pi, 41)], 0.008)


def fork_fn(P):
    """Литьё под лонжероном: вилка верхней тяги, средняя стенка с аркой, прилив и упор моста. Борт L.H.; d — вдоль тяги от моста к раме, n — вдоль пальца наружу."""
    x, y, z = P.T; xf, yf, zf = D.ROD_F; q = math.hypot(xf - D.ROD_A[0], zf - D.ROD_A[2]); c, s_ = (xf - D.ROD_A[0]) / q, (zf - D.ROD_A[2]) / q
    d = (x - xf) * c + (z - zf) * s_; n = (x - xf) * s_ - (z - zf) * c; Y = y - yf; top = np.where(z <= -0.75, 2.013 - 0.1963 * (z + 1.5), 2.0) + 0.006; R = D.FORK_EYE_R; k0, k1 = D.FORK_CHEEK
    xi, xo = D.RAIL_R_XI, D.RAIL_R_XO; tp = 0.2                                                   # верх срезается по низу лонжерона
    at = lambda n_, d_: (xf + s_ * n_ + c * d_, zf - c * n_ + s_ * d_)
    wall = 0.144; plan = [(xi, -1.43), (xi, -1.450), (0.618, -1.470), at(-0.140, 0.071), at(-0.112, 0.055), at(-k1, 0.030), at(-k1, 0.0), at(k1, 0.0), at(k1, wall), at(-0.006, wall), at(-0.030, 0.153), (xo - 0.002, -1.490), (xo, -1.470), (xo, -1.43)]
    ledge = y - (D.FORK_LEDGE + (wall - d) * 1.10)
    zb, yb = zip(*sorted(D.LOW_BOX)); low = np.interp(z, zb, yb)
    front = SD.smax(SD.poly2d(np.c_[x, z], plan), low - y, 0.012)                                 # короб перед вилкой с передней стенкой кармана
    rib = lambda sg: SD.extrude(np.minimum(SD.poly2d(np.c_[d, Y], CHEEK_OUT if sg > 0 else CHEEK_IN), np.hypot(d, Y) - R), sg * n, k0, k1, 0.006)
    f = SD.smin(SD.smin(rib(1), rib(-1), 0.0), front, 0.016)
    f = np.maximum(f, np.minimum(ledge, x - xo))                                                  # за лонжероном стенка кончается уступом [441]
    hub = SD.extrude(np.hypot(d, Y) - 0.069, np.abs(n), 0.0525, 0.0995, 0.003); f = SD.smin(f, hub, 0.008)
    f = SD.smin(f, SD.extrude(np.hypot(d, Y + D.PIN_81211[2]) - D.FLAG_BOSS[0], -n, 0.07, D.FLAG_BOSS[1], 0.003), 0.006)       # прилив болта флажка на внутренней щеке
    zy = np.c_[z, y]; web = SD.extrude(SD.poly2d(zy, list(D.FORK_WEB) + [(-1.99, 2.30), (-1.720, 2.30), (-1.720, 1.900)]), x, *D.FORK_WEB_X, 0.004)
    arch = SD.extrude(SD.poly2d(zy, list(D.FORK_ARCH) + [(-1.99, 2.30), (-1.700, 2.30)]), x, D.FORK_WEB_X[0], xo, 0.004)
    g = SD.smin(web, arch, 0.022)
    hx = np.interp(y, (1.85, 2.10), D.STOP_BLOCK_HX); blk = SD.smax(SD.poly2d(zy, D.STOP_BLOCK), (np.abs(x - D.RAIL_R_X) - hx) * 0.99, 0.014)
    core = np.maximum(np.maximum(np.abs(x - D.RAIL_R_X) - hx + 0.030, SD.poly2d(zy, D.STOP_BLOCK) + 0.030), 1.900 - y)              # полость прилива, открыта вверх под лонжерон — ОЦЕНКА
    flange = SD.extrude(np.maximum(np.abs(z + 1.830) - 0.385, np.maximum(top - 0.026 - y, y - top)), x, xi, xo, 0.0)                   # верхний лист 20 мм: вторая линия под низом лонжерона [208]
    g = SD.smin(SD.smin(g, blk, 0.020), flange, 0.014); f = SD.smin(f, g, 0.018)
    f = np.maximum(f, -core); sx_, sz_, sr, sb = D.STOP_PIN
    pin = SD.cyl(P, (sx_, 0, sz_), 1, sr, sb, 1.900, 0.010); f = SD.smin(f, pin, 0.006)
    cav = SD.smax(SD.smax(np.abs(n) - k0, d - D.FORK_CAV, 0.022), y - (top - 0.026), 0.012); cav = np.maximum(cav, -d - 0.180)
    box = np.maximum(np.maximum(SD.poly2d(np.c_[x, z], plan[:-1] + [(xo, -1.30), (xi, -1.30)]) + 0.022, 0.024 - np.maximum(np.abs(n) - k0, d - D.FORK_CAV)), low + 0.022 - y)   # полость короба, открыта вперёд и вверх
    cav = SD.smax(cav, -hub, 0.016); cav = np.maximum(cav, np.minimum(ledge, x - xo) + 0.022)                                          # бобышки щёк внутрь кармана остаются; крыша кармана за лонжероном
    f = np.maximum(np.maximum(f, -cav), -box); f = np.maximum(f, y - top); f = np.maximum(f, z + 1.4315)
    return np.maximum(f, -SD.extrude(np.hypot(d, Y) - 0.0535, n, -0.2, 0.2))


CHEEK_OUT = SD.hull_circles([(0.0, 0.0, 0.05), (-0.126, 0.03, 0.010), (0.134, -0.058, 0.010), (0.134, 0.050, 0.010), (0.030, 0.24, 0.010), (-0.126, 0.24, 0.010)])   # (d, y от оси)
CHEEK_IN = SD.hull_circles([(0.0, 0.0, 0.05), (-0.126, 0.02, 0.010), (0.080, -0.05, 0.010), (0.080, 0.24, 0.010), (-0.100, 0.24, 0.010)])


def fork(): return grid(fork_fn, (0.52, 1.66, -2.25), (0.90, 2.18, -1.425), 0.0045)


def rod_bracket(bm, sx):
    xf, yf, zf = D.ROD_F; q = math.hypot(xf - D.ROD_A[0], zf - D.ROD_A[2]); c, s_ = (xf - D.ROD_A[0]) / q, (zf - D.ROD_A[2]) / q; h = -D.FLAG_BOSS[1]
    p = Vector((sx * (xf + s_ * h), yf - D.PIN_81211[2], zf - c * h)); put(bm, cached("fork", fork), sx, "вилка", [2], [(p, Vector((sx * s_, 0.0, -c)), 0.0060, 0.030)])
    for x in (D.RAIL_R_XI, D.RAIL_R_XO): bead(bm, [Vector((sx * x, D.rail_bot(z), z)) for z in (-1.46, -2.20)], 0.010)
    for z, a, e in ((-2.215, D.RAIL_R_XI + 0.01, D.RAIL_R_XO - 0.01),): bead(bm, [Vector((sx * x, D.rail_bot(z), z)) for x in (a, e)], 0.010)


def low_tube(bm):
    """Нижняя поперечная труба под задним карданом, соосная пальцу подъёма: между раструбами отливок «живота»."""
    b = _base(); z, y, r1, r0, xs = D.LOW_TUBE
    b._tube(bm, (-xs - 0.0015, y, z), Vector((1.0, 0.0, 0.0)), r0, r1, 2 * xs + 0.003, 64)
    for sx in (1, -1): bead(bm, [Vector((sx * xs, y + r1 * math.cos(a), z + r1 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 61)], 0.008)


def pedestals(bm, sx):
    b = _base(); x0, x1, y0, y1, z0, z1 = D.RAIL_F_XO - 0.002, D.POST_XI + 0.002, 1.270, 1.378, 4.42, D.BUMPER_ZM; W = D.WALL
    b._prism_xz(bm, [(sx * x0, z0), (sx * x1, z0), (sx * x1, z1), (sx * x0, z1)][::sx], y1 - W, y1, [b._circ(sx * p, q, 0.0072, 16)[::-1] for p, q in b.PED_HOLES])
    b._box(bm, *sorted((sx * x0, sx * x1)), y0, y0 + W, z0, z1); b._box(bm, *sorted((sx * (x1 - W), sx * x1)), y0 + W - 0.0004, y1 - W + 0.0004, z0, z1); b._box(bm, *sorted((sx * x0, sx * (x1 - W + 0.0004))), y0 + W - 0.0004, y1 - W + 0.0004, z0, z0 + W)


def rear_mount_frame(sx):
    """Полка задней опоры двигателя (поз. 1 / 2): отверстия подушек — hd785_mounts.REAR. Возвращает (z середины, y верха полки, места 6 болтов и штифта (z, y))."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    S = MT.REAR; xc = sum(q for q, _ in S["h"]) / 2; p = EP.matrix() @ Vector((xc, 0.0, MT.shelf_top(S))) if False else None
    ca, sa = math.cos(EP.ALPHA), math.sin(EP.ALPHA); ys = EP.Y0 + MT.shelf_top(S) * ca - xc * sa; zc = EP.Z0 - xc * ca - MT.shelf_top(S) * sa
    return zc, ys, [(zc + d, ys + 0.105) for d in (-0.095, -0.032, 0.032, 0.095)] + [(zc - 0.095, ys - 0.110), (zc + 0.095, ys - 0.110)], (zc, ys + 0.060)


TXR_BOLTS = [(D.TX_REAR[0] + d, y) for y in (1.800, 1.900) for d in (-0.120, -0.040, 0.040, 0.120)]      # 8 болтов поз. 12 в стенке лонжерона (низ его здесь 1,714): раскладка — ОЦЕНКА
TXR_DOWEL = (D.TX_REAR[0], 1.850)


def engine_front_bracket(bm, sx):
    """Сварной кронштейн передней опоры двигателя на внутренней стенке лонжерона (рис. 440 / 441): форма и место — hd785_mounts."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    t = MT._bracket(MT.FRONT, sx, D.RAIL_F_XI); t.transform(EP.matrix()); me = bpy.data.meshes.new("tmp"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def brackets_118002():
    """8 кронштейнов, болты, гайки, шайбы и штифты рис. 442 → [(номер, сетка)]."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    b = _base(); out = []; e = 0.0003
    def bolt(num, wnum, P, a, d, L, tw=0.004, w=True):
        a = Vector(a); P = Vector(P)
        if w: m = bmesh.new(); b._washer(m, P, a, d, tw); out.append((wnum, m))
        m = bmesh.new(); b._bolt(m, P + a * (tw if w else 0.0), a, d, L); out.append((num, m))
    for s in (1, -1):
        X = lambda a, c: sorted((s * a, s * c)); ax = Vector((s, 0, 0)); xi, xo = D.RAIL_R_XI, D.RAIL_R_XO
        # ---- поз. 1 / 2: полка с двумя отверстиями, плита к башне, 6 болтов поз. 14, штифт поз. 13
        zc, ys, hs, dw = rear_mount_frame(s); t = 0.020; m = MT._bracket(MT.REAR, s, xi - t); m.transform(EP.matrix())
        pl = [(zc - 0.130, ys - 0.150), (zc + 0.130, ys - 0.150), (zc + 0.130, ys + 0.140), (zc - 0.130, ys + 0.140)]
        b._prism_zy(m, pl, *X(xi - t - e, xi - e), [b._circ(z, y, 0.0105, 16)[::-1] for z, y in hs] + [b._circ(*dw, 0.0092, 16)[::-1]]); out.append(("561-84-82820" if s > 0 else "561-46-82490", m))
        for z, y in hs: bolt("01010-82050", "01643-32060", (s * (xi - t - e), y, z), -ax, 0.020, 0.050 - 0.004)
        m = bmesh.new(); b._cyl(m, (s * (xi - t - 0.001), dw[1], dw[0]), ax, 0.009, 0.040); out.append(("04020-01842", m))
        # ---- поз. 3 / 4: плита на лонжероне, вниз — ложемент подушки 569-14-41130 (Ø180) с двумя рёбрами
        z, y = D.TX_REAR; R = 0.0905; m = bmesh.new(); t = 0.020
        b._prism_zy(m, [(z - 0.150, y - 0.140), (z + 0.150, y - 0.140), (z + 0.150, 1.940), (z - 0.150, 1.940)], *X(xi - t - e, xi - e), [b._circ(q, v, 0.0105, 16)[::-1] for q, v in TXR_BOLTS] + [b._circ(*TXR_DOWEL, 0.0092, 16)[::-1]])
        seat = [(z - 0.130, y - 0.140), (z + 0.130, y - 0.140), (z + 0.130, y)] + arc(z, y, R, 0, -180, 24) + [(z - 0.130, y)]; b._prism_zy(m, b._ccw(seat), *X(0.440, xi - t))
        for zz in (z - 0.150, z + 0.130): b._prism_uv(m, (0, 0, zz), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(s * 0.450, y - 0.139), (s * (xi - t), y - 0.139), (s * (xi - t), y + 0.230), (s * 0.540, y + 0.020), (s * 0.450, y + 0.0)][::s], 0.0202)
        out.append(("561-46-82552" if s > 0 else "561-46-82561", m))
        for q, v in TXR_BOLTS: bolt("01010-82055", "01643-32060", (s * (xi - t - e), v, q), -ax, 0.020, 0.055 - 0.004)
        m = bmesh.new(); b._cyl(m, (s * (xi - t - 0.001), TXR_DOWEL[1], TXR_DOWEL[0]), ax, 0.009, 0.040); out.append(("04020-01842", m))
        # ---- поз. 5 + 7 / 6 + 8: две плиты по обе стороны лонжерона, 4 длинных болта поз. 9 с гайками изнутри
        ti, to = D.TXF_T; F4 = D.TXF_BOLTS; zf, yf = D.TX_FRONT; ol = [(1.385, 1.405), (1.420, 1.330), (1.715, 1.330), (1.655, 1.765), (1.425, 1.785), (1.385, 1.750)]; hh = [b._circ(q, v, 0.0105, 16)[::-1] for q, v in F4]
        hp = [b._circ(D.HP_PLANK[0], v, 0.0051, 16)[::-1] for v in D.HP_PLANK[1]] if s > 0 else []
        m = bmesh.new(); b._prism_zy(m, b._ccw(ol), *X(xi - ti - e, xi - e), hh + hp); q = D.TX_FRONT_X; ys_ = yf - 0.075      # внутренняя: полка под головку траверсы, две косынки
        b._box(m, *X(q - 0.095, xi - ti), ys_ - 0.022, ys_, zf - 0.090, zf + 0.090)
        for zz in (zf - 0.090, zf + 0.072): b._prism_uv(m, (0, 0, zz), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(s * (q - 0.085), ys_ - 0.0216), (s * (xi - ti), ys_ - 0.0216), (s * (xi - ti), ys_ - 0.120), (s * (xi - ti - 0.020), ys_ - 0.120)][::-s], 0.018)
        out.append(("561-46-82512" if s > 0 else "561-46-82522", m))
        m = bmesh.new(); b._prism_zy(m, b._ccw(ol), *X(xo + e, xo + to + e), hh + hp + [[(1.500, 1.480), (1.610, 1.475), (1.580, 1.650), (1.500, 1.655)][::-1]]); out.append(("561-84-82850" if s > 0 else "561-46-82532", m))
        for z, y in F4:
            bolt("561-46-62570", None, (s * (xo + to + e), y, z), ax, 0.020, xo - xi + to + ti + 0.034, w=False)
            n0 = Vector((s * (xi - ti - e), y, z)); m = bmesh.new(); b._washer(m, n0, -ax, 0.020, 0.004); out.append(("01643-32060", m)); m = bmesh.new(); b._nut(m, n0 - ax * 0.004, -ax, 0.020); out.append(("01580-12016", m))
    # поз. 18 / 19: болт М10 кронштейна поз. 1 — в плиту, у верхней кромки (место — ОЦЕНКА)
    zc, ys, hs, dw = rear_mount_frame(1); bolt("01010-81016", "01643-31032", (D.RAIL_R_XI - 0.0203, ys + 0.060, zc + 0.070), (-1, 0, 0), 0.010, 0.016, 0.0025)
    return out


def exhaust_post(bm):
    """Приварная стойка на задней грани поперечины под кронштейн 10 тройника выпуска (ОЦЕНКА: на листах не видна): плита 60 × 105 × 16 с резьбой М12 ×2, две щеки."""
    b = _base(); x, z, ys = D.EXH_BR10; zb = D.CROSS_SEC[0][0] + 0.003; xa, xb = x - 0.030, x + 0.030; y0, y1 = ys[1] - 0.028, ys[0] + 0.0275
    b._prism_uv(bm, (0.0, 0.0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(xa, y0), (xb, y0), (xb, y1), (xa, y1)], 0.016, [b._circ(x, y, 0.0051, 16)[::-1] for y in ys])
    for q in (xa, xb - 0.010): b._box(bm, q, q + 0.010, y0, y1, z + 0.0156, zb)
    for q in (xa, xb): bead(bm, [Vector((q, y0 + 0.004, D.CROSS_SEC[0][0])), Vector((q, y1 - 0.004, D.CROSS_SEC[0][0]))], 0.006)


def hood_pads(bm):
    b = _base(); x0, x1, z0, z1 = D.HOOD_PAD
    for s in (1, -1):
        hs = [b._circ(x, z, 0.0051, 16)[::-1] for x, z in D.HOOD_STUDS if x * s > 0]; off = 0.0 if s < 0 else 0.022
        b._prism_xz(bm, [(s * (x0 + off), z0), (s * (x1 + off), z0), (s * (x1 + off), z1), (s * (x0 + off), z1)][::s], D.TOWER_TOP - 0.004, D.HOOD_PAD_Y, hs)


def _exterior():
    """Закрытая копия hd785_exterior (балка бампера): полуширина — из файла чисел, общий модуль не трогается."""
    global _EX
    if _EX is None:
        sp = importlib.util.spec_from_file_location("hd785_frame_v3_ext", os.path.join(HERE, "hd785_exterior.py")); _EX = importlib.util.module_from_spec(sp); _EX.D = D; sp.loader.exec_module(_EX); _EX.BHW = D.BUMPER_HW
    return _EX


def bumper(bm):
    """Балка бампера и её швы: торцевые щёки с гнутой полосой, полоса с листами коробов, задние листы, подошвы стоек."""
    E = _exterior(); E.bumper(bm, zm=D.BUMPER_ZM + 0.012, xi=D.POST_XI); t = 0.012; zm = D.BUMPER_ZM + t; y0, y1, zf, z0, r = E.BY0, E.BY1, E.BZ, 4.500, 0.034; hw = D.BUMPER_HW - t; yb = 1.345
    arc = lambda cy, cz, a0, a1: [(cy + r * math.sin(a), cz + r * math.cos(a)) for a in np.linspace(a0, a1, 7)]
    cap = [(y1, z0 + 0.004)] + arc(y1 - r, zf - r, math.pi / 2, 0.0) + arc(y0 + r, zf - r, 0.0, -math.pi / 2) + [(y0, z0 + 0.004)]
    for sx in (1, -1):
        bead(bm, [Vector((sx * hw, y, z)) for y, z in cap], 0.004); bead(bm, [Vector((sx * hw, y, z0)) for y in (y0 + 0.004, y1 - 0.004)], 0.004)
        for y in (y0, y1): bead(bm, [Vector((sx * x, y, zm)) for x in (D.POST_XI + 0.004, hw - 0.004)], 0.004)
        xi, xo, zr, zp = D.POST_XI, D.POST_XO, D.post_rear_z(yb, sx), D.post_front_z(yb); bead(bm, [Vector((sx * x, yb, z)) for x, z in ((xi, zr + 0.01), (xi, zp), (xo, zp), (xo, zr + 0.01))], 0.007)
    for y in (y0, y1): bead(bm, [Vector((x, y, zm)) for x in (-D.POST_XI + 0.006, D.POST_XI - 0.006)], 0.004)


def weldment(bm):
    b = _base(); del STAT[:]
    tz, ty, r1, r0 = D.CROSS_TUBE; sx_, sy, sz = D.SUSP_T
    for sx in (1, -1):
        zc, ys, hs, dw = rear_mount_frame(sx); ax = Vector((sx, 0, 0)); fr = Vector((0, 0, -1))
        td = [(Vector((sx * 0.598, y, z)), ax, r, 0.034) for (z, y), r in [(h, 0.00875) for h in hs] + [(dw, 0.0091)]] + [(Vector((sx * (D.SUSP_A[0] - D.PIN_BOLTS["A"]), D.SUSP_A[1], D.PIN_BOSS["A"])), fr, 0.0060, 0.030), (Vector((sx * _bx, _by + D.PIN_BOLTS["B"], _bz + D.PIN_BOSS["B"])), fr, 0.0060, 0.030)]
        if sx < 0: td += [(Vector((D.EXH_BR2[0] + 0.002, y, D.EXH_BR2[1])), ax, 0.0051, 0.032) for y in D.EXH_BR2[2]]                      # кронштейн 2 тройника: резьба М12
        put(bm, cached("tower_R" if sx < 0 else "tower_L", lambda: tower(sx < 0)), sx, "башня", [8 + 9] if sx < 0 else [7 + 7], td,
            [(Vector((sx * (D.SUSP_A[0] - D.PIN_BOLTS["A"]), D.SUSP_A[1], FORK_Z[1] + 0.0102)), -fr, D.PIN_BOSS_R, 0.0225, 0.022), (Vector((sx * _bx, _by + D.PIN_BOLTS["B"], _bz + D.LUG_B["front"][1] + 0.0002)), -fr, D.PIN_BOSS_R, 0.0245, 0.022)])          # R 18,5 оставлял бортик сетки 3 мм у подножия прилива
        put(bm, cached("tail", tail), sx, "хвост", None, [(Vector((sx * D.SUSP_BOSS_X[0], sy + 0.085, sz)), ax, 0.0060, 0.030)])
        q = D.TANK_SHORT["L" if sx > 0 else "R"]
        put(bm, cached("belly", belly), sx, "живот", None, [(Vector((sx * D.RAIL_R_XO, q[1], q[0])), -ax, 0.00875, 0.040), (Vector((sx * (D.ARM_F[0] + D.FLAG_BOSS[1]), _ay + D.PIN_81211[2], _az)), -ax, 0.0060, 0.030)])
        for key in ("C",):
            m_, c, u, w, face = lug_body(key); p = Vector(c) + w * face + Vector((0, D.PIN_BOLTS[key], 0)); wm = Vector((sx * w.x, 0, w.z))
            put(bm, m_, sx, "ухо " + key, [2], [(Vector((sx * p.x, p.y, p.z)), -wm, 0.0060, 0.030)])
        engine_front_bracket(bm, sx)
        rod_bracket(bm, sx); rails(bm, sx); post(bm, sx); brace(bm, sx); pedestals(bm, sx)
    crossbeam(bm); exhaust_post(bm); flanges(bm); arm_tabs(bm); low_tube(bm); hood_pads(bm); bumper(bm)
    b._tube(bm, (-0.4015, ty, tz), Vector((1.0, 0.0, 0.0)), r0, r1, 0.803, 64)
    for sx in (1, -1): bead(bm, [Vector((sx * 0.4015, ty + r1 * math.cos(a), tz + r1 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 61)], 0.008)


# ================================================================ позиции каталога на новых местах
def susp_top_parts(sx):
    """Верхний палец цилиндра задней подвески: втулки 561-52-8A180 длиной 64 мм ([204] F-F), палец 238 мм, флажок изнутри."""
    b = _base(); x, y, z = D.SUSP_T; ax = Vector((float(sx), 0.0, 0.0)); i, o = D.SUSP_BUSH
    out = b.pin_parts((sx * (D.SUSP_BOSS_X[0] - 0.009), y, z), ax, 0.231, (0, 1, 0), "01010-81425", 0.025)
    for q in (x - o, x + i):
        bm = bmesh.new(); b._tube(bm, (sx * q, y, z), ax, b.R_PIN, 0.0535, o - i, 40); out.append(("561-52-8A180", bm))
    return out


def build_frame(coll, M):
    """Вся группа 118001…003: сварная рама v3 и 195 позиций каталога; количества проверяет код прежнего модуля."""
    b = _base(); _exterior(); objs = b.build_frame(coll, M)
    def move(o, dx): o.data.transform(__import__("mathutils").Matrix.Translation((dx, 0, 0)))
    def remesh(o, bm): bm.to_mesh(o.data); bm.free(); o["mass"] = float(b._volume_of(o) * STEEL)
    x, y, z = D.ARM_F; k = D.ARM_CHEEK; n81170 = {}; n81150 = {}; br9 = {}; bush = []; old = {}; seal = {}
    REPL = {"561-84-82820", "561-46-82490", "561-46-82552", "561-46-82561", "561-46-82512", "561-46-82522", "561-84-82850", "561-46-82532", "561-46-62570", "01643-32060", "01580-12016", "01010-82055", "04020-01842", "01010-82050", "01010-81016", "01643-31032"}
    for o in objs:
        num = o.name.split("@")[1] if "@" in o.name else ""; c = sum((v.co for v in o.data.vertices), Vector()) / max(1, len(o.data.vertices)); s = 1.0 if c.x > 0 else -1.0; mz, my = -c.y, c.z
        if num == "561-46-61390":                                                                                                          # конус рис. 440 / 441: гнездо в раме, воротник, конус, цапфа Ø81,2 под проушину
            hx = HOIST_X; bm = bmesh.new(); b._rev(bm, (s * hx[0], _hy, _hz), (s, 0, 0), [(b.TINY, 0), (0.0700, 0), (0.0700, hx[1] - hx[0]), (0.0950, hx[1] - hx[0] + 0.0003), (0.0950, 0.073), (0.0560, 0.195), (0.0560, 0.2000), (0.0406, 0.2000), (0.0406, 0.369), (0.012, 0.369), (0.012, 0.344), (b.TINY, 0.344)], 48)
            remesh(o, bm); b._drill(o, [((s * 1.114, _hy, _hz + q), (-s, 0, 0), 0.0082, 0.034) for q in (-0.024, 0.024)])
        elif num == "568-46-11472": bm = bmesh.new(); b._tube(bm, (s * (D.HORN_X[0] + 0.009), _py, _pz), (s, 0, 0), b.R_PIN, 0.055, D.HORN_X[1] - D.HORN_X[0] - 0.018, 40); remesh(o, bm)
        elif num == "07145-10090":                                                                                                         # уплотнения — в расточке, торец на 0,3 мм глубже торца рога
            i = seal.get(s, 0); seal[s] = i + 1; bm = bmesh.new(); b._tube(bm, (s * (D.HORN_X[1] - 0.0083 if i else D.HORN_X[0] + 0.0003), _py, _pz), (s, 0, 0), b.R_PIN, 0.055, 0.008, 40); rho = b.RUBBER; bm.to_mesh(o.data); bm.free(); o["mass"] = float(b._volume_of(o) * rho)
        elif num in ("568-46-11421", "04080-08018", "04081-08016", "01010-81640"): move(o, -0.170 * s)                         # опора цилиндра подъёма: ось 1,20 → 1,03
        elif num in ("561-52-81211", "569-40-61710", "01010-81430") and (abs(mz - z) < 0.20 and abs(my - y) < 0.20 or abs(mz - D.ROD_F[2]) < 0.20 and abs(my - D.ROD_F[1]) < 0.20):          # пальцы нижнего рычага (флажок снаружи, вверх) и верхней тяги (изнутри, вниз)
            arm = abs(mz - z) < 0.20; q0, q1, qb = D.PIN_81211; c0 = Vector((s * x, y, z)) if arm else Vector((s * D.ROD_F[0], D.ROD_F[1], D.ROD_F[2])); w_ = Vector((s, 0, 0)) if arm else -b.rod_axes(s)[1]
            remesh(o, dict(b.pin_parts(c0 + w_ * q0, -w_, q0 + q1, (0, 1 if arm else -1, 0), "01010-81430", 0.030, qb))[num])
        elif num == "561-52-81170":                                                                                                         # втулки щёк: 47 мм
            arm = abs(mz - z) < 0.12; key = (s, arm); i = n81170.get(key, 0); n81170[key] = i + 1; bm = bmesh.new()
            if arm: b._tube(bm, (s * (x + (k[0] if i else -k[1])), y, z), Vector((s, 0, 0)), b.R_PIN, 0.0535, k[1] - k[0], 40)
            else: d, n = b.rod_axes(s); b._tube(bm, Vector((s * D.ROD_F[0], D.ROD_F[1], D.ROD_F[2])) + n * (k[0] if i else -k[1]), n, b.R_PIN, 0.0535, k[1] - k[0], 40)
            remesh(o, bm)
        elif num == "561-52-81150":                                                                                                         # распорки между ухом (±42,7) и щекой (±52)
            arm = abs(mz - z) < 0.12; key = (s, arm); i = n81150.get(key, 0); n81150[key] = i + 1; bm = bmesh.new(); q = D.SPACER_81150[0]; L = D.SPACER_81150[1] - q
            if arm: b._tube(bm, (s * (x + (q if i else -q - L)), y, z), Vector((s, 0, 0)), b.R_PIN + 0.0002, 0.058, L, 40)
            else: d, n = b.rod_axes(s); b._tube(bm, Vector((s * D.ROD_F[0], D.ROD_F[1], D.ROD_F[2])) + n * (q if i else -q - L), n, b.R_PIN + 0.0002, 0.058, L, 40)
            remesh(o, bm)
        elif num in ("561-46-81980", "01643-31232", "01010-81230"): br9.setdefault(num, []).append(o)
        elif num == "561-40-61160": bush.append(o)
        elif num in REPL and "J3100-118002" in o.name: old.setdefault(num, []).append(o)
    lo, hi, ri, ro = D.BUSH_61160; k_ = 0                                                                                             # втулки проушин B и C — на осях D.LOWER_B / LOWER_C
    for s in (1, -1):
        for c, a_ in ((D.LOWER_B, 0.0), (D.LOWER_C, math.radians(D.LUG_C_ANG))):
            w = Vector((s * math.sin(a_), 0, math.cos(a_)))
            for q in (lo, -hi): bm = bmesh.new(); b._tube(bm, Vector((s * c[0], c[1], c[2])) + w * q, w, ri, ro, hi - lo, 40); remesh(bush[k_], bm); k_ += 1
    new = {}
    for num, bm in brackets_118002(): new.setdefault(num, []).append(bm)
    assert {n: len(v) for n, v in new.items()} == {n: len(v) for n, v in old.items()}, "количества рис. 442: %s / %s" % ({n: len(v) for n, v in new.items()}, {n: len(v) for n, v in old.items()})
    for num, ms in new.items():
        for o, bm in zip(old[num], ms): bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); remesh(o, bm)
    hs = D.BR9_HOLES; yt = D.ARM_R_Y[1]; o = br9["561-46-81980"][0]; bm = bmesh.new(); b._prism_xz(bm, [(-1.46, 1.880), (-1.18, 1.880), (-1.18, 2.005), (-1.46, 2.005)][::-1], yt, yt + 0.030, [b._circ(p, q, 0.0062, 12)[::-1] for p, q in hs]); remesh(o, bm)
    for (p, q), w, t in zip(hs, br9["01643-31232"], br9["01010-81230"]):                       # кронштейн 9 на верхе выноса, 4 болта М12
        bm = bmesh.new(); b._washer(bm, (p, yt + 0.030, q), (0, 1, 0), 0.012, 0.0025); remesh(w, bm); bm = bmesh.new(); b._bolt(bm, (p, yt + 0.0325, q), (0, 1, 0), 0.012, 0.030); remesh(t, bm)
    return objs


if __name__ == "__main__":
    import time
    t0 = time.time(); os.environ["NORENDER"] = "1"; what = sys.argv[1] if len(sys.argv) > 1 else "probe"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if what == "probe":                                                                        # дешёвая проба: каждая отливка один раз, габарит, род, объём
        for tag, mk in (("башня L", lambda: tower(False)), ("башня R", lambda: tower(True)), ("хвост", tail), ("живот", belly), ("вилка", fork), ("ухо C", lambda: lug_body("C")[0])):
            if len(sys.argv) > 2 and tag not in sys.argv[2:]: continue
            m = mk(); P = np.array([v.co[:] for v in m.verts]); g, o = genus(m)
            print("%-8s x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f | род %s | открытых %d | %.4f м³ = %.0f кг | вершин %d | %.0f c" % (tag, *np.c_[P.min(0), P.max(0)].ravel(), [q[0] for q in g], o, sum(w for _, w in g), STEEL * sum(w for _, w in g), len(P), time.time() - t0), flush=True); m.free()
    elif what == "cast": tag = sys.argv[2]; cached(tag, {"tower_L": lambda: tower(False), "tower_R": lambda: tower(True), "tail": tail, "belly": belly, "fork": fork}[tag]); print("отливка %s | %.0f c" % (tag, time.time() - t0))
    else:
        from mlib import collection, std_mats
        objs = build_frame(collection("frame"), std_mats()); w = [o for o in objs if "@" not in o.name][0]; w.name = "frame_v3"
        vol = _signed_volume(w.data); leaf = sum(o["mass"] for o in objs if o is not w)
        print("сварная рама: %.4f м³ = %.0f кг; позиции %d шт. %.0f кг; вместе %.0f кг при 9194 по мануалу | %.0f c" % (vol, vol * STEEL, len(objs) - 1, leaf, vol * STEEL + leaf, time.time() - t0))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2]))
