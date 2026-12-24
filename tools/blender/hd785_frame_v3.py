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
LOW = [(D.RAIL_FL[2], D.rail_web(D.RAIL_FL[2]) - D.RAIL_FL[3]), (D.RAIL_FL[1], D.rail_web(D.RAIL_FL[1])), (1.852, 1.9705), (1.950, 1.966), (2.130, 1.966), (2.200, 1.972), (2.270, 1.995), (2.315, 2.038), (2.340, 2.092), (2.345, 2.180), (2.932, 2.180), (2.935, 2.116), (2.962, 2.072), (2.998, 1.970), (3.050, 1.882),
       (3.077, 1.853), (3.103, 1.812), (3.129, 1.784), (3.160, 1.760), (3.200, 1.738), (3.222, 1.730), (3.222, 1.2847), (3.180, 1.284), (3.107, 1.276), (3.050, 1.236), (3.015, 1.165), (3.000, 1.080), (3.000, 0.813), (2.900, 0.813), (2.778, 0.832), (2.744, 0.835), (2.740, 1.100),
       (2.733, 1.180), (2.718, 1.245), (2.700, 1.277), (2.680, 1.297), (2.655, 1.315), (2.620, 1.333), (2.585, 1.345), (2.540, 1.350), (1.870, D.TOWER_LOW_Y)]              # нижняя отливка сбоку: низ впереди дугой переходит в переднюю щеку проушины B, сзади — в заднюю ([190] сбоку, [441]); галтель к верху лонжерона z 3,08…3,22 — рис. 664 наложением (привязка по 6 отверстиям BLOCK_R, невязка 0,7 пкс), была выше на 25…35 мм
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
    zs = [z0 + k * (y - y0) for z0, y0, k in D.TOWER_FACETS] + [np.full_like(y, 3.222)]; z1 = zs[1]; back = np.interp(y, [1.24, 1.42, 1.70, 2.087], [1.00, 0.60, 0.30, 0.0]); up = np.interp(y, [1.70, 2.087], [0.0, 1.0])
    xs = [np.full_like(y, a), np.maximum(a, a + (col - a) * back + up * (col - a - D.TOWER_BELT[1] * (D.TOWER_BELT[0] - z1))), col, col - D.TOWER_BELT[2] * step((y - 2.000) / 0.087), np.full_like(y, b)]
    xo = np.where(z < zs[0], a, b)
    for q0, q1, x0, x1 in zip(zs, zs[1:], xs, xs[1:]): u = np.clip((z - q0) / (q1 - q0), 0, 1); xo = np.where((z >= q0) & (z < q1), x0 + (x1 - x0) * u, xo)
    return xo


def steer_corner(P):
    """Нижний передний угол рукава: у стыка с коробкой R 135 (торец коробки на рис. 514), к щеке B сходит до R 30."""
    x, y, z = P.T; r = _sb["r_fb"] + (0.030 - _sb["r_fb"]) * step((x - 0.420) / 0.150); a, b = z - _sb["z"][1] + r, _sb["y"][0] + r - y
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def tower_solid(P, right):
    x, y, z = P.T; bx, by, back = D.TOWER_BLOCK; ya, yb = D.TOWER_SEAM; F0, F1, F2 = D.TOWER_FRONT; XL0, YL0, YL1 = D.TOWER_XO_LOW
    xi = np.interp(y, [yb, 2.456], [D.TOWER_XI_SEAM, D.TOWER_XI])
    tp = D.TOWER_BELT[1] * np.clip(D.TOWER_BELT[0] - z, 0.0, 0.32); XL = XL0 - tp; YL = YL0 - (YL0 - 2.210) * np.clip(tp / 0.050, 0.0, 1.0)      # стенка над поясом сужается назад вместе с поясом
    neck = lambda xc, r: np.minimum(np.hypot(x - xc, y - yb) - r, np.maximum(y - yb, xc - r - x))                                    # вогнутая галтель к поясу под боковой стенкой и консолью ([190])
    f = SD.smax(SD.smax(SD.poly2d(P[:, [2, 1]], UP), xi - x, 0.045), x - (XL + (D.TOWER_XO - XL) * step((y - YL) / (YL1 - YL))), 0.025); f = SD.smax(f, -neck(XL + 0.015, 0.042), 0.008)
    f = SD.smin(f, SD.smax(SD.poly2d(P[:, [0, 2]], HEAD_XZ), SD.poly2d(P[:, :2], HEAD_XY), 0.035), 0.008)                             # голова с нишей у поперечины
    zf, zb = F0 + F2 * (y - F1), np.interp(y, *zip(*back[::-1])); w = np.clip((x - 1.06) / 0.36, 0, 1); zmx = zf + (FORK_Z[1] - 0.004 - zf) * w; zmn = zb + (FORK_Z[0] - zb) * w; sl = np.maximum(z - zmx, zmn - z)
    f = SD.smin(f, SD.smax(SD.smax(SD.smax(np.maximum(sl, ya + 0.02 - y), x - bx, 0.020), -neck(bx + 0.015, 0.078), 0.008), 0.85 - x, 0.0), 0.012)                              # корень консоли на наружной стенке
    f = SD.smax(f, tower_top(P), 0.030)
    f = SD.smin(f, smaxk(SD.poly2d(P[:, :2], ARM), sl, 0.025 + 0.048 * step((y - 2.60) / 0.10)), 0.030)                               # консоль: верхние кромки R ≈ 73 мм, нижние — 25
    f = SD.smin(f, SD.smin(ext_x(P, SBOX, D.SIDE_BOX[0], D.SIDE_BOX[1] if right else D.FL_L_X - D.FL_T, 0.010), SD.box(P, (0.89, 2.90, 2.318), (D.TOWER_XO - 0.89, 0.35, 0.068), 0.010), 0.0), 0.012)   # боковая коробка и её передняя стенка z 2,386
    f = SD.smax(f, y - D.TOWER_TOP, 0.020)
    xo = tower_out(y, z); xr = D.RAIL_R_XI + (D.RAIL_F_XI - D.RAIL_R_XI) * step((z - 2.70) / 0.522)
    xl = xr + (D.TOWER_XI_SEAM + 0.006 - xr) * np.clip((y - 1.73) / (ya - 1.73), 0, 1) ** 2 * step((z - 2.20) / 0.15)                        # от пояса к лонжерону — пологая вогнутая дуга
    kr = 0.013 + (1.16 * D.TOWER_LOW_R - 0.013) * step((2.085 - y) / 0.04) * step((y - 1.28) / 0.06) * step((z - 2.80) / 0.10)      # передняя наружная кромка R 31
    ke = step((z - 1.86) / 0.10) * step((y - 1.85) / 0.05) * (1 - step((z - 2.55) / 0.10)); kr = kr + (1.16 * D.TOWER_EDGE_R - 0.013) * ke                                    # верхние кромки отливки за башней
    low = SD.smax(smaxk(smaxk(SD.poly2d(P[:, [2, 1]], LOW), x - xo, kr), xl - x, 0.010 + (1.16 * D.TOWER_EDGE_R - 0.010) * ke), SD.poly2d(P[:, :2], LUG_CLIP), 0.015)
    low = SD.smin(low, SD.smax(low - 0.006, np.abs(y - 0.5 * (ya + yb)) - 0.5 * (yb - ya), 0.007), 0.007)                                  # пояс у стыка верхней и нижней отливок; кромки R 7: острые давали зубцы на сетке 3 мм (видно на кадрах 24.12.2026)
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
        for bz, by, br, bh in D.TOWER_BOSSES + D.acc_bosses(-1 if right else 1):                                                                      # круглые приливы на наружной стенке
            xs = D.TOWER_XO if by > 2.2 else float(tower_out(np.array([by]), np.array([bz]))[0])
            xt = bh if bh > 0.5 else xs + bh; boss = np.maximum(SD.smax(np.hypot(z - bz, y - by) - br, x - xt, 0.007), xs - 0.080 - x); out = np.where(x > 0.71, SD.smin(out, boss, 0.018), out)     # начало на 80 мм глубже стенки (лишнее снимает полость): было 18, на наклонной стенке задний край торчал «ушком» (24.12.2026)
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
        if right:                                                                                                  # прилив и бобышка клипсы кабеля датчика стойки (рис. 346)
            q = D.CLIP_PAD_R; ov = np.hypot(x - np.clip(x, q["xb"], q["xa"]), y - q["y"]) - q["r"]
            f = SD.smin(f, SD.smax(ov, np.maximum(z - q["z"], FORK_Z[1] - 0.020 - z), 0.003), 0.005); f = SD.smin(f, cz(P, q["xa"], q["y"], q["br"], FORK_Z[1] - 0.020, q["ze"], 0.0015), 0.003)
        f = np.maximum(f, -cz(P, ax, ay, 0.0403, 2.55, 3.05))                                                      # расточка под палец 561-40-81540
        for wz, wy in D.TOWER_WIN: f = np.maximum(f, -cx(P, wz, wy, D.TOWER_WIN_R, 0.40, 0.760))
        if right:                                                                                                  # труба выпуска: внутренняя стенка коробки и проход в вынос
            ey, ez = D.EXH_AXIS
            f = np.maximum(f, -cx(P, ez, ey, D.EXH_HOLE_R, 0.60, 0.74)); f = np.maximum(f, -SD.box(P, (1.03, 2.952, 2.0305), (0.040, 0.136, 0.150), 0.010))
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
BELLY = [(0.626, D.rail_web(0.626) + 0.006), (0.0, D.rail_bot(0.0) + 0.006), (-0.750, D.rail_bot(-0.750) + 0.006)] + [(z, D.rail_bot(z) + 0.006 if y is None else y) for z, y in D.BELLY_REAR] + [(-0.738, 1.600), (-0.738, 1.313), (-0.745, 1.180)] + arc(_az, _ay, 0.128, 160, 262, 8) + arc(_hz, _hy, 0.190, 235, 318, 8) + list(D.BELLY_FRONT)[::-1]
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
        for cs in ([hole_cyl(*q) for q in drill], [spot_face(*q) for q in spot]):              # отверстия — одним вычитанием, чистовые площадки — вторым; EXACT на сетке со слитыми гранями рвал башню (24.12.2026: 1445 открытых рёбер)
            if not cs: continue
            cut = bmesh.new()
            for c in cs:
                assert abs(c.calc_volume(signed=True)) > 0
                if c.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(c, faces=c.faces[:])
                m_ = bpy.data.meshes.new("cut"); c.to_mesh(m_); c.free(); cut.from_mesh(m_); bpy.data.meshes.remove(m_)
            v0, vc = body.calc_volume(signed=True), cut.calc_volume(signed=True); _bool_once(body, cut); cut.free(); v1 = body.calc_volume(signed=True)
            assert v0 - 1.02 * vc < v1 <= v0, ("сверловка отливки", tag, sx, v0, v1, vc)
    g, o = genus(body); V = sum(w for _, w in g); STAT.append((tag, sx, [q[0] for q in g], want, o, V))
    print("  %-10s %+d: род %s (ожидалось %s), открытых рёбер %d, объём %.4f → %.4f м³, вершин %d" % (tag, sx, [q[0] for q in g], want, o, V0, V, len(body.verts)), flush=True)
    assert o == 0 and (want is None or [q[0] for q in g] == want), ("отливка после сверловки", tag, sx, [q[0] for q in g], want, o)      # раньше брак только печатался, и рама считалась собранной
    me = bpy.data.meshes.new("tmp"); body.to_mesh(me); body.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def _bool_once(bm, cutter):
    """Вычитание непересекающихся резцов решателем MANIFOLD (обе сетки замкнуты)."""
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    ms = []; os_ = []
    for k, q in enumerate((bm, cutter)):
        me = bpy.data.meshes.new("b%d" % k); q.to_mesh(me); o = bpy.data.objects.new("b%d" % k, me); bpy.context.scene.collection.objects.link(o); ms.append(me); os_.append(o)
    m = os_[0].modifiers.new("b", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'MANIFOLD'; m.object = os_[1]
    new = bpy.data.meshes.new_from_object(os_[0].evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(new)
    for o in os_: bpy.data.objects.remove(o, do_unlink=True)
    for me in ms + [new]: bpy.data.meshes.remove(me)


ARM_TAP = [((D.FL_R_X + D.FL_T - 0.0105, y, z), (1, 0, 0), 0.00775, 0.0277) for z, y in D.FLR_HOLES]   # концы болтов М18 фланца R.H. — в листах выноса и валике за фланцем


def tapped(bm, fn, holes):
    """Сварная часть fn(…) из отдельных оболочек → bm; отверстия (точка, ось внутрь, r, глубина) — вычитанием в каждой задетой оболочке, с проверкой объёма."""
    tmp = bmesh.new(); fn(tmp); tmp.verts.ensure_lookup_table(); tmp.verts.index_update(); seen = [False] * len(tmp.verts); b = _base(); n = 0
    cut = []
    for p, a, r, L in holes: c = hole_cyl(p, a, r, L); q = np.array([v.co[:] for v in c.verts]); cut.append((c, q.min(0), q.max(0), math.pi * r * r * L, [False]))
    for v0 in tmp.verts:
        if seen[v0.index]: continue
        st = [v0]; seen[v0.index] = True; isl = []
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                w = e.other_vert(a)
                if not seen[w.index]: seen[w.index] = True; st.append(w)
        q = np.array([v.co[:] for v in isl]); lo, hi = q.min(0), q.max(0); k = bmesh.new(); mp = {v: k.verts.new(v.co) for v in isl}
        for f in {f for v in isl for f in v.link_faces}: k.faces.new([mp[v] for v in f.verts]).smooth = f.smooth
        for c, l, h, V, hit in cut:
            if (h < lo).any() or (l > hi).any(): continue
            v_ = k.calc_volume(); SD.bool_bm(k, c); bmesh.ops.remove_doubles(k, verts=k.verts[:], dist=2e-5); bmesh.ops.dissolve_degenerate(k, edges=k.edges[:], dist=1e-6); d = abs(v_) - abs(k.calc_volume())
            assert -1e-7 < d < V * 1.05 + 2.5e-7, ("сверловка оболочки", fn.__name__, v_, d, V)
            if d > 1e-8: hit[0] = True; n += 1
        me = bpy.data.meshes.new("tmp"); k.to_mesh(me); k.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    print("  %s: резьб %d, оболочек просверлено %d, без металла %d" % (fn.__name__, len(cut), n, sum(1 for c in cut if not c[4][0])), flush=True)
    for c in cut: c[0].free()
    tmp.free()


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


def tower(right):
    """Башня: шаг 5 мм, вершины сажаются на поле, лишние грани сливаются (≤ 0,05 мм). До 24.12.2026 — 9 мм без посадки: основания бобышек были рваными."""
    f = tower_fn(right); e = 3.71e-5; X, F = SD.cast_np(lambda P: f(np.asarray(P, float) / 1e3) * 1e3, (_sb["xb"] - 0.012 - e, 0.79 - e, 1.74 - e), (1.57, 3.15, 3.24), 0.005 * COARSE, log="башня %s" % "LR"[right])
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in X.tolist()]
    for a, b, c in F.tolist(): bm.faces.new((vs[a], vs[b], vs[c]))
    bm.normal_update(); assert bm.calc_volume(signed=True) > 0, "башня вывернута"
    return bm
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
    w0, (f0, f1, f2, ft), v = D.rail_web(zb0), D.RAIL_FL, D.rail_web; zk = (-0.915, -0.75)      # w0 — низ стенок у башни; дальше полка 41 мм во всю ширину
    side = [(zb0, w0), (zt0, t(zt0)), (zt1, t(zt1)), (zb1, u(zb1))] + [(z, u(z)) for z in zk]
    thr = [b._circ(z, y, 0.0105, 16)[::-1] for z, y in list(D.TXF_BOLTS[:2]) + list(D.TANK_L if sx > 0 else D.TANK_R)]                       # сквозные под болты поз. 9 (нижние два идут под лонжероном)
    b._prism_zy(bm, b._ccw(side), *X(xi, xi + W), thr); b._prism_zy(bm, b._ccw(side), *X(xo - W, xo), thr)
    e = 0.0004; k = lambda z, d: (z, t(z) - d)
    b._prism_zy(bm, b._ccw([k(zt0 - 0.002, 0), k(zt1 + 0.002, 0), k(zt1 + 0.002 - 0.007, TP), k(zt0 - 0.002 - 0.007, TP)]), *X(xi + W - e, xo - W + e))
    b._prism_zy(bm, b._ccw([(f0, v(f0))] + [(z, u(z)) for z in zk[::-1]] + [(zb1 + 0.002, u(zb1)), (zb1 + 0.006, u(zb1) + W)] + [(z, u(z) + W) for z in zk] + [(f0, v(f0) + W)]), *X(xi + W - e, xo - W + e))
    e2 = 0.0004; b._prism_zy(bm, b._ccw([(f0 + 0.0004, v(f0) + e2), (f1, v(f1) + e2), (f2, v(f2) - ft), (f0 + 0.0004, v(f0) - ft)]), *X(xi, xo))                    # нижняя полка от «живота» до башни
    for x in (xi + W, xo - W):                                                                # швы полок с боковинами
        bead(bm, [Vector((sx * x, t(z) - TP, z)) for z in (zt0 - 0.05, zt1 + 0.05)]); bead(bm, [Vector((sx * x, u(z), z)) for z in (-0.75, -0.915, zb1 + 0.02)])   # верх — изнутри: на полку ложатся подушки кузова
    for x in (xi, xo):                                                                        # стыковые швы с литьём
        bead(bm, [Vector((sx * x, v(f1) - 0.008, f1 - 0.003)), Vector((sx * x, v(f2) - ft + 0.008, f2 + 0.003))]); bead(bm, [Vector((sx * x, v(z), z)) for z in (0.800, f1 - 0.02)], 0.003)      # полка вровень со стенками: шов зачищен, до z 0,79 на нём лежит кронштейн гидробака
        bead(bm, [Vector((sx * x, w0 + 0.01, zb0)), Vector((sx * x, t(zt0) - 0.01, zt0))]); bead(bm, [Vector((sx * x, u(zb1) + 0.01, zb1)), Vector((sx * x, t(zt1) - 0.01, zt1))])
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
    rail_ears(bm, sx)


def rail_ears(bm, sx):
    """Ушки щитков моторного отсека на верхней полке переднего лонжерона (рис. 664, 441): гнутая полоса — лапа на полке внутрь и стенка вверх, приварная гайка М12 изнутри."""
    import hd785_ext_lib as XL
    b = _base(); E = D.RAIL_EAR; g = (D.rail_f_top(1.0) - D.rail_f_top(0.0)); n = Vector((0.0, 1.0, -g)).normalized(); e = Vector((0.0, g, 1.0)).normalized(); q = Vector((-sx, 0.0, 0.0)); P = XL.path2([(0.0, E["H"]), (0.0, 0.0), (E["L"], 0.0)], [0.009], 6); S = P[-1][0]; w = E["w"] / 2
    for zb in D.RAIL_EARS:
        z0 = zb - E["h"] * n.z; O = Vector((sx * E["x"], D.rail_f_top(z0), z0)) - n * 0.0003
        k = bmesh.new(); XL.bent(k, XL.rpoly([(0.0, -w), (S, -w), (S, w), (0.0, w)], [0.012, 0.012, 0.012, 0.012], 5), [XL.circ(E["H"] - E["h"], 0.0, 0.0068, 20), XL.circ(S - 0.022, 0.0, 0.0065, 20)], E["t"], P, lambda a, c, v, O=O: O + q * a + n * c + e * v, r=0.0008)
        if k.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(k, faces=k.faces[:])
        me = bpy.data.meshes.new("tmp"); k.to_mesh(me); k.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        b._nut(bm, O + n * (E["h"] + 0.0003) + q * (E["t"] - 0.0003), q, 0.012, 0.010)
        xi = E["x"] - D.RAIL_F_XO + 0.004
        for s in (-1, 1): bead(bm, [O + q * a + e * (s * w) + n * 0.0003 for a in (xi, E["L"] - 0.012)], 0.005)
        bead(bm, [O + q * E["L"] + e * v + n * 0.0003 for v in (-w + 0.012, w - 0.012)], 0.005)


def harness_mounts(bm):
    """Опоры главного жгута на левом борту (рис. 230): проушина с двумя М12 на верхней полке, бобышки М12 и М14 под лотки на внутренней стенке лонжерона, бобышки кронштейна 7."""
    import hd785_ext_lib as XL
    import hd785_fastener as FST
    b = _base(); L = D.HARN_LUG; X_ = Vector((1.0, 0.0, 0.0)); xc = sum(L["x"]) / 2; h = L["w"] / 2; yb = L["y"] - 0.031
    k = bmesh.new(); XL.plate(k, (0, 0, L["z"]), XL.EX, XL.EY, XL.EZ, XL.rpoly([(xc - h, yb - 0.0003), (xc + h, yb - 0.0003), (xc + h, L["top"]), (xc - h, L["top"])], [0.0005, 0.0005, 0.014, 0.014], 5), L["t"], [XL.circ(x, L["y"], 0.0066, 20) for x in L["x"]])
    if k.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(k, faces=k.faces[:])
    me = bpy.data.meshes.new("tmp"); k.to_mesh(me); k.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    for x in L["x"]: b._nut(bm, Vector((x, L["y"], L["z"] + L["t"] - 0.0003)), Vector((0, 0, 1)), 0.012, 0.010)
    for z in (L["z"], L["z"] + L["t"]): bead(bm, [Vector((xc + s * (h - 0.004), yb, z)) for s in (-1, 1)], 0.005)
    def boss(x0, x1, z, y, r, R, leg=0.005):                                     # трубка-бобышка от стенки x0 к плоскости x1, шов у стенки
        s = 1.0 if x1 > x0 else -1.0; b._tube(bm, (x0 - 0.001 * s, y, z), X_ * s, r, R, abs(x1 - x0) + 0.001, 28); bead(bm, [Vector((x0, y + R * math.cos(a), z + R * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 21)], leg)
    xi = D.RAIL_R_XI; boss(xi, D.HARN_X, *D.HARN_M12, 0.0051, 0.014); boss(0.613, D.HARN_X, *D.HARN_M14, 0.0060, 0.016)
    q = D.HARN_BR7; boss(q["nut"][0] + 0.001, q["nut"][1], *q["p"][0], 0.0051, 0.0135, 0.004); boss(q["wall"], q["x"], *q["p"][1], 0.0051, 0.0175); boss(0.6940, q["xl"], *q["lip"], 0.0051, 0.0140, 0.003)


def crossbeam(bm):
    b = _base(); s = b._ccw(D.CROSS_SEC); w = D.CROSS_X + 0.004
    b._prism_zy(bm, s, -w, w, [b._offset_zy(s, D.WALL)[::-1]])
    for sx in (1, -1): bead(bm, [Vector((sx * D.CROSS_X, y, z)) for z, y in s + s[:1]], 0.010)


def flanges(bm):
    """Фланцы задних опор палубы J3210: раскладка отверстий прежняя (под болты опор), место — новое."""
    import hd785_ext_lib as XL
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
    b._prism_zy(bm, XL.rpoly([p[:2] for p in D.FLR_PTS], [p[2] for p in D.FLR_PTS], 6), xf, xf + D.FL_T, [b._circ(a, c, 0.0079, 12)[::-1] for a, c in D.FLR_HOLES])      # Ø на 0,3 мм больше резьбы ARM_TAP: резец не режет фланец по касательной
    for x in (x0, xf + D.FL_T): bead(bm, [Vector((x, y, z)) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1), (y0, z0))], 0.008)


def arm_tabs(bm):
    """Две скобы на плече R.H. (рис. 637, 444, 441) — та же форма, что у скоб опоры 81795: лист 12 мм, загибы R 18 по боковым кромкам, отгиб к стенке; шов по стенке."""
    import hd785_deck as DK
    for x0, x1, zw, z1, y, holes, dh, nut in (D.ARM_TAB_F, D.ARM_TAB_R):
        DK.tab81795(bm, x0, x1, zw, z1, y, holes, dh, nut)
        bead(bm, [Vector(p) for p in ((x0, y - 0.030, zw), (x0, y - 0.018, zw), (x0 + 0.005, y - 0.005, zw), (x0 + 0.018, y, zw), (x1 - 0.018, y, zw), (x1 - 0.005, y - 0.005, zw), (x1, y - 0.018, zw), (x1, y - 0.077, zw))], 0.006)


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
    if sx < 0: hi += [b._circ(z, y, 0.0069, 16)[::-1] for z, y in D.BLOCK_R_HOLES]
    b._prism_zy(bm, b._ccw(inn), *X(xi, xi + t), hi)
    b._prism_zy(bm, b._ccw(out), *X(xo - t, xo), [b._circ(z, y, 0.012, 16)[::-1] for z, y in list(rows) + two] + [port] + ([b._circ(z, y, 0.0051, 16)[::-1] for z, y in D.POST_M12_R] if sx < 0 else []))
    # передняя стенка: у L.H. верх вырезан под вязкую опору кабины, у R.H. — во всю ширину до верха
    ev = Vector((0.0, 1.0, D.POST_F[1])).normalized(); ew = Vector((0.0, -ev.z, ev.y)); a0, a1 = xi + t, xo - t; Lv = lambda y: (y - y0) / ev.y
    web = [(a0, 0.0), (a1, 0.0), (a1, Lv(yh)), (D.HEAD_NOTCH[-1][0], Lv(yt))] + [(x, Lv(yt if y is None else y)) for x, y in D.HEAD_NOTCH[::-1][1:]] + [(a0, Lv(yt))] if sx > 0 else [(a0, 0.0), (a1, 0.0), (a1, Lv(yt)), (a0, Lv(yt))]
    w0, w1, w2, w3 = D.WEB_WIN_R; wh = [b._circ(x, Lv(y), 0.0051, 16)[::-1] for x, y in D.WEB_M12[sx]] + ([[(w0, Lv(w2)), (w0, Lv(w3)), (w1, Lv(w3)), (w1, Lv(w2))]] if sx < 0 else [b._circ(x, Lv(y), 0.0042, 16)[::-1] for x, y in D.WEB_M10[:1]])
    if sx < 0: web = [(-p, q) for p, q in web][::-1]; wh = [[(-p, q) for p, q in r][::-1] for r in wh]
    b._prism_uv(bm, Vector((0.0, y0, fz(y0))) - ew * t, (1, 0, 0), ev, ew, web, t, wh)
    # голова — пустотелая (окно Ø100 в наружной стенке, рис. 441 / 449): усиление с резьбой М22 (Ø19,3 × 40) у наружной полки, задний лист, горизонтальный лист
    wz = lambda y: fz(y) - t - 0.0005; tb = 0.022; hd = hb[:-1] + [(4.290, yh - th - 0.0003), (wz(yh - th), yh - th - 0.0003), (wz(2.392), 2.392)]
    def post_head_pad(m): b._prism_zy(m, b._ccw(hd), *X(xo - t - 0.040, xo - t), [b._circ(z, y, 0.00965, 16)[::-1] for z, y in list(rows) + two] + [port])
    qt = [Vector((sx * x, y0, fz(y0))) + ev * Lv(y) - ew * (t - 0.001) for x, y in D.WEB_M12[sx] if xo - t - 0.047 < x < xo - t and y > 2.40]                 # болты крышки / трапа против усиления: конец болта — в нём
    tapped(bm, post_head_pad, [(q, -ew, 0.0053, 0.018) for q in qt])
    def post_head_rear(m): loft(m, *[[(sx * x, y, z) for z, y in q + [(z + tb, y) for z, y in q[::-1]]] for x, q in ((a0 - 0.0004, hn + [(4.290, yh - th - 0.0003)]), (xo - t - 0.0396, hb[:-1] + [(4.290, yh - th - 0.0003)]))])
    tapped(bm, post_head_rear, [((-(a0 - 0.002), y, z), (-1.0, 0.0, 0.0), 0.0069, 0.046) for z, y in D.BLOCK_R_HOLES if z < 4.35 and y < yh - th] if sx < 0 else [])   # задний лист: скос у внутренней полки положе, чем у наружной
    if sx < 0:
        for x, y in D.HEAD_CLIPS: b._tube(bm, (x, y, zh(y) + 0.002), (0.0, 0.0, -1.0), 0.0042, 0.010, 0.002 + D.HEAD_CLIP_L, 24)
    zr, zf = 4.290, fz(yh) - t - 0.0005; mx, my_, mz = D.CAB_MOUNT; m20 = [(mx + p, mz + q) for p in (-0.066, 0.066) for q in (-0.064, 0.064)]; bk = 0.030 if sx < 0 else 0.0
    hc = [b._circ(mx, mz, 0.065, 40)[::-1]] + [b._circ(x, z, 0.00875, 16)[::-1] for x, z in m20] + [b._circ(x, z, 0.0069, 16)[::-1] for x, z in D.HEAD_M16_L] if sx > 0 else []
    pl = [(sx * (a0 + bk + 0.0003), zr), (sx * (a1 - 0.0003), zr), (sx * (a1 - 0.0003), zf), (sx * (a0 + bk + 0.0003), zf)][::sx]; b._prism_xz(bm, pl, yh - th, yh, hc)
    if sx > 0:
        for x, z in m20: b._tube(bm, (x, yh - th + 0.0003, z), (0.0, -1.0, 0.0), 0.00875, 0.021, 0.022, 24)                      # приварные бобышки под резьбу М20 — ОЦЕНКА
    else:                                                                                                                        # площадки под болты М20 платформы палубы и плита с 6 резьбами
        b._prism_zy(bm, b._ccw(D.BLOCK_R), *X(a0 - 0.0004, a0 + bk), [b._circ(z, y, 0.0069, 16)[::-1] for z, y in D.BLOCK_R_HOLES])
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
        for p, a, L, rh in ((c + er * hg / 2 + en * dp * 0.55, -er, 0.034, D.DRAIN_HOLES[0]), (c + en * dp, -en, 0.026, D.DRAIN_HOLES[1])):   # резьбы ниппеля (сверху) и клапана (сзади), каналы сходятся
            k = hole_cyl(p, a, rh, L); SD.bool_bm(blk, k); k.free()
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
    """Короб между лонжероном и стойкой; на его верхнем листе, вровень с бампером, — площадка пьедестала (4 M16, выемка по центру) и планка под лапу облицовки (2 M16), рис. 184 вид A.
    До 24.12.2026 был один лист на y 1,378 до самого бампера: боковина облицовки входила в него на 8,6 мм."""
    b = _base(); x0, x1, y0, y1, z0, z1 = D.RAIL_F_XO - 0.002, D.POST_XI + 0.002, 1.270, D.PED_SHEET_Y, 4.42, D.BUMPER_ZM; W = D.WALL; P, G = D.PED_PAD, D.GUARD_STRIP
    hole = lambda x, z, r=0.0072, n=16: b._circ(sx * x, z, r, n)[::-1]
    b._prism_xz(bm, [(sx * x0, z0), (sx * x1, z0), (sx * x1, z1), (sx * x0, z1)][::sx], y1 - W, y1, [hole(G["hx"], G["hz"][0])])
    u, v, c = P["w"] / 2, P["l"] / 2, P["c"]; pad = [(P["x"] + p, P["z"] + q) for p, q in ((-u, c - v), (c - u, -v), (u - c, -v), (u, c - v), (u, v - c), (u - c, v), (c - u, v), (-u, v - c))]
    b._prism_xz(bm, [(sx * p, q) for p, q in pad][::sx], y1 - 0.0004, P["top"], [hole(P["x"] + i * P["px"], P["z"] + j * P["pz"]) for i in (-1, 1) for j in (-1, 1)] + [hole(P["x"], P["z"], P["r"], 40)])
    (g0, g1), (h0, h1) = G["x"], G["z"]; st = [(g0, h0), (g1, h0), (g1, h1), (g0, h1)]
    b._prism_xz(bm, [(sx * p, q) for p, q in st][::sx], y1 - 0.0004, G["top"], [hole(G["hx"], q) for q in G["hz"]])
    for ring, leg in ((pad, 0.006), (st, 0.005)): bead(bm, [Vector((sx * p, y1, q)) for p, q in ring + ring[:1]], leg)
    b._box(bm, *sorted((sx * x0, sx * x1)), y0, y0 + W, z0, z1); b._box(bm, *sorted((sx * (x1 - W), sx * x1)), y0 + W - 0.0004, y1 - W + 0.0004, z0, z1); b._box(bm, *sorted((sx * x0, sx * (x1 - W + 0.0004))), y0 + W - 0.0004, y1 - W + 0.0004, z0, z0 + W)


# ---- места болтов кронштейнов рис. 442: снято с площадок на раме (калибровка рисунка — docs/measure/frame_audit.md), ±10 мм
PAD_T, SH = 0.016, 0.010                                                                                         # привалочные площадки на стенке: рис. 442, дуга конца 14,9 ± 1,3 мм, верхняя кромка 15,9 мм (было 0,006, ОЦЕНКА); SH — поправка мест по y и z от этого же выноса
ENG_UP = [(2.298 + SH + k * 0.0648, 1.825 + SH - k * 0.0648 * 0.169) for k in (-2, -1, 0, 1, 2)]                            # верхний ряд поз. 1 / 2: средний — штифт 13, четыре — болты 14
ENG_LOW = [(2.209 + SH, 1.596 + SH), (2.309 + SH, 1.578 + SH)]
TXR_UP = [(z + SH, y + SH) for z, y in ((-0.100, 1.700), (0.0015, 1.681), (0.100, 1.665), (0.198, 1.648))]                                       # 8 болтов поз. 12 кронштейнов 3 / 4
TXR_LOW = [(z + SH, y + SH) for z, y in ((-0.143, 1.453), (-0.073, 1.440), (0.055, 1.417), (0.135, 1.398))]
TXR_BOLTS = TXR_UP + TXR_LOW; TXR_DOWEL = (0.091 + SH, 1.615 + SH)


def rear_mount_frame(sx):
    """Крепёж задней опоры двигателя (поз. 1 / 2) на башне: (6 болтов поз. 14, штифт поз. 13)."""
    return ENG_UP[:2] + ENG_UP[3:] + ENG_LOW, ENG_UP[2]


def stadium(pts, r, n=8):
    """Контур «овала» радиуса r вокруг цепочки точек (z, y), ход против часовой."""
    (z0, y0), (z1, y1) = pts[0], pts[-1]; a = math.atan2(y1 - y0, z1 - z0); q = [a - math.pi / 2 + math.pi * k / n for k in range(n + 1)]
    return [(z1 + r * math.cos(t), y1 + r * math.sin(t)) for t in q] + [(z0 - r * math.cos(t), y0 - r * math.sin(t)) for t in q]


def bracket_pads(bm, sx):
    """Привалочные площадки рамы под кронштейны поз. 1 / 2 и 3 / 4 (рис. 442): овалы вокруг рядов болтов, у КПП — с приливом под штифт."""
    b = _base(); xi = D.RAIL_R_XI; X = sorted((sx * (xi - PAD_T), sx * (xi + 0.012))); c = lambda P, r: [b._circ(z, y, r, 16)[::-1] for z, y in P]
    b._prism_zy(bm, stadium(ENG_UP, 0.030), *X, c(ENG_UP[:2] + ENG_UP[3:], 0.00875) + c([ENG_UP[2]], 0.0091)); b._prism_zy(bm, stadium(ENG_LOW, 0.028), *X, c(ENG_LOW, 0.00875))
    b._prism_zy(bm, stadium(TXR_LOW, 0.028), *X, c(TXR_LOW, 0.00875))
    q = arc(*TXR_UP[0], 0.030, 80, 260) + [(0.035 + SH, 1.647 + SH), (0.056 + SH, 1.628 + SH)] + arc(*TXR_DOWEL, 0.028, 200, 315) + arc(*TXR_UP[-1], 0.030, -100, 80); b._prism_zy(bm, q, *X, c(TXR_UP, 0.00875) + c([TXR_DOWEL], 0.0091))


def engine_front_bracket(bm, sx):
    """Кронштейн передней опоры двигателя на внутренней стенке лонжерона, рис. 440 / 441 (docs/measure/engine_mounts_B0100.md): полка под подушки 569-01-81130 между двумя
    вертикальными стенками 16 мм; задняя стенка внизу загнута вперёд в дно, перёд между полкой и дном открыт. Места подушек — hd785_mounts.FRONT и поза двигателя, форма ±20 мм.
    22.12.2026: была полка с двумя косынками снизу (hd785_mounts._bracket) — с рис. 441 при увеличении не сверялась."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    import hd785_ext_lib as XL
    out_bm, bm = bm, bmesh.new(); b = _base(); S = MT.FRONT; f = lambda q: EP.matrix() @ Vector((q[0], q[1], MT.shelf_top(S))); P = lambda q: Vector((q.x, q.z, -q.y))
    a, c = P(f(S["h"][0])), P(f(S["h"][1])); a, c = (a, c) if a.z > c.z else (c, a); v = (a - c).normalized(); v = Vector((0.0, v.y, v.z)).normalized(); n = Vector((0.0, v.z, -v.y))
    xh = abs(a.x); xi = D.RAIL_F_XI + 0.0004; xe = 0.517; t = 0.016; zf, zr = a.z + 0.093, c.z - 0.083                                  # лицо передней и зад задней стенки
    ys = lambda z: a.y + (z - a.z) * v.y / v.z; yb = D.rail_f_bot(zf) - 0.006; ytop = lambda z: D.rail_f_top(z) - 0.034; xb = 0.594; s = float(sx)

    def wall(z, low):                                                                                                                      # контур стенки (x, y): верх 35 мм у лонжерона, вогнутая дуга к полке
        y = ys(z); c1 = [(0.566 + 0.070 * math.sin(q), y + 0.002 + 0.046 * (1 - math.cos(q))) for q in np.linspace(math.pi / 2, 0.0, 9)]
        return [(xi, ytop(z)), (0.636, ytop(z))] + c1 + [(xe + 0.008, y + 0.0015), (xe, y - 0.006)] + low(y)
    front = wall(zf, lambda y: [(xe, y - 0.040)] + [(xe + 0.077 * (1 - math.cos(q)), y - 0.045 - 0.052 * math.sin(q)) for q in np.linspace(0.12, math.pi / 2, 8)] + [(xb, yb + 0.006), (xb + 0.006, yb), (xi, yb)])
    rear = wall(zr, lambda y: [(xe, y - 0.028)] + [(xe + 0.077 * (1 - math.cos(q)), y - 0.030 - 0.130 * math.sin(q)) for q in np.linspace(0.10, math.pi / 2, 9)] + [(xi, y - 0.160)])
    X_ = lambda q: XL.clean([(s * x, y) for x, y in q], 0.0008)
    XL.plate(bm, (0, 0, zf - t), (1, 0, 0), (0, 1, 0), (0, 0, 1), XL.ccw(X_(front)), t, r=0.0018)
    XL.plate(bm, (0, 0, zr), (1, 0, 0), (0, 1, 0), (0, 0, 1), XL.ccw(X_(rear)), t, r=0.0018)
    # низ задней стенки: гиб R 85 вперёд и дно до передней стенки
    yr = ys(zr) - 0.160; R_ = min(0.085, yr - yb - 0.010); out = [(zr, yr + 0.0004)] + [(zr + R_ - R_ * math.cos(q), yb + R_ - R_ * math.sin(q)) for q in np.linspace(0.0, math.pi / 2, 10)] + [(zf - t + 0.0004, yb)]
    inn = [(zr + t, yr + 0.0004)] + [(zr + R_ - (R_ - t) * math.cos(q), yb + R_ - (R_ - t) * math.sin(q)) for q in np.linspace(0.0, math.pi / 2, 10)] + [(zf - t + 0.0004, yb + t)]
    b._prism_zy(bm, b._ccw(out + inn[::-1]), *sorted((s * xb, s * xi)))
    # полка: между стенками, верх — плоскость под фланцами подушек
    o = Vector((s * xi, ys(zr + t - 0.0004), zr + t - 0.0004)); L = (zf - t + 0.0004 - o.z) / v.z; h = [(xi - xh, (q.z - o.z) / v.z) for q in (a, c)]
    XL.plate(bm, o, (-s, 0, 0), v, -n, [(0.0, 0.0), (xi - xe - 0.001, 0.0), (xi - xe - 0.001, L), (0.0, L)], MT.T_BR, [XL.circ(u_, w_, MT.R_LO + 0.0006, 40) for u_, w_ in h])
    # швы: стенки и дно к лонжерону, полка к стенкам и лонжерону
    V_ = lambda x, y, z: Vector((s * x, y, z)); g = xi - 0.0004
    for z0, y0 in ((zf, yb), (zf - t, yb + t), (zr, yr), (zr + t, yr)): bead(bm, [V_(g, y0 + 0.004, z0), V_(g, ytop(z0) - 0.003, z0)], 0.007)
    bead(bm, [V_(g, y, z) for z, y in out[1:]], 0.007)
    for z0 in (zr + t, zf - t):
        bead(bm, [V_(x, ys(z0), z0) for x in (xe + 0.010, g - 0.006)], 0.006); bead(bm, [V_(x, ys(z0) - MT.T_BR / v.z, z0) for x in (xe + 0.010, g - 0.006)], 0.005)
    bead(bm, [V_(g, ys(z), z) for z in (zr + t + 0.004, zf - t - 0.004)], 0.007); bead(bm, [V_(x, yb + t, zf - t) for x in (xb + 0.006, g - 0.006)], 0.006)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free(); out_bm.from_mesh(me); bpy.data.meshes.remove(me)      # у левого борта листы ложились наизнанку


def tow_hook(bm, sx):
    """Буксирный крюк под передним концом лонжерона (рис. 441, стр. 159 и 208; в каталоге отдельной позиции нет — часть сварной рамы): лист 32 мм, зев назад, отверстие Ø73.
    Контур снят со стр. 159 (257 пкс/м, поправка листа −23,5 мм), сверен со стр. 208; место по x — рис. 441: внутренняя грань |x| 0,728 ± 0,01. Крюк L.H. на рис. 441 закрыт — поставлен зеркально (ОЦЕНКА)."""
    import hd785_ext_lib as XL
    q = [(4.645, None), (4.641, 1.072), (4.560, 0.9865), (4.538, 0.9725), (4.505, 0.968), (4.420, 0.9725), (4.373, 0.9835), (4.340, 1.0125), (4.3265, 1.040), (4.3300, 1.0525), (4.3460, 1.0570), (4.378, 1.0420), (4.404, 1.0310),
         (4.4240, 1.0350), (4.4370, 1.0500), (4.4385, 1.0680), (4.4270, 1.0850), (4.392, 1.1010), (4.3585, 1.1160), (4.3550, None)]
    q = [(z, D.rail_f_bot(z) + 0.0006 if y is None else y) for z, y in q]; x0 = 0.728; t = 0.032
    XL.plate(bm, (x0 + t if sx > 0 else -x0, 0, 0), (0, 0, 1), (0, 1, 0), (-1, 0, 0), XL.ccw(q), t, [XL.circ(4.5115, 1.0496, 0.0365, 40)], r=0.004)
    for x in (x0, x0 + t): bead(bm, [Vector((sx * x, D.rail_f_bot(z), z)) for z in (4.640, 4.360)], 0.009)


def eng_shelf(s):
    """Плоскость полки задней опоры двигателя: (o — верх полки у листа посередине между подушками, u внутрь, v вперёд вдоль полки, n вверх, вылет). Места подушек — hd785_mounts.REAR
    и поза двигателя hd785_engine_pose."""
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    S = MT.REAR; f = lambda q: EP.matrix() @ Vector((q[0], q[1], MT.shelf_top(S))); a, b_ = f(S["h"][1]), f(S["h"][0]); p, q = Vector((0, a.z, -a.y)), Vector((0, b_.z, -b_.y))
    v = (q - p).normalized(); xw = D.RAIL_R_XI - PAD_T - 0.0003 - 0.020; m = (p + q) / 2
    return Vector((s * xw, m.y, m.z)), Vector((-s, 0, 0)), v, Vector((0, v.z, -v.y)), xw - 0.4345


def eng_rear_bracket(s):
    """Поз. 1 / 2 рис. 442 (561-84-82820 / 561-46-82490): лист 20 мм к площадкам башни, задний край загнут внутрь (R 45), передний фланец — по наклонной линии, полка под подушки 287-01-18340."""
    import hd785_mounts as MT
    import hd785_ext_lib as XL
    b = _base(); m = bmesh.new(); t = 0.020; xf = D.RAIL_R_XI - PAD_T - 0.0003; z0 = 2.546 + SH; o, u, v, n, W = eng_shelf(s); S = MT.REAR
    P = XL.path2([(0.0, 0.0), (0.441, 0.0), (0.441, 0.145)], 0.045, 6); L = P[-1][0]; sb = L - 0.100
    top = lambda q: 1.795 + 0.2069 * min(q, 0.396) + 0.15 * max(0.0, min(q, sb) - 0.396)
    # передний фланец — тот же лист, согнутый по наклонной линии d (23.12.2026, два зеркальных изображения рис. 442, точность ±6 мм): точка листа (a внутрь, b вниз вдоль d, c назад от лица)
    d = Vector((0, 1.540 - 1.765, -0.143)).normalized(); nf = Vector((0, -d.z, d.y)); of = Vector((s * (xf - 0.0004), 1.765 + SH, z0)); Rb = 0.045; BT, BL = (-0.015, -0.006), (0.308, 0.286)
    Tg = lambda q: (z0 - (of + nf * (Rb - 0.0004) + d * q).z, (of + nf * (Rb - 0.0004) + d * q).y - SH)
    out = [Tg(BT[0]), Tg(BL[0]), (0.396, 1.571), (sb, 1.612), (L - 0.024, 1.650), (L, 1.672)] + [(L - 0.030 + 0.030 * math.cos(a), top(sb) - 0.030 + 0.030 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(sb, top(sb)), (0.396, top(0.396))]
    if s > 0:                                                                                      # поз. 1: задний край загнут по НАКЛОННОЙ линии (верх на 49 мм дальше назад, чем низ), отгиб 129 мм — левый вид рис. 442
        dr = Vector((0, 1.574 - 1.910, 2.115 - 2.066)).normalized(); nr = Vector((0, dr.z, -dr.y)); orr = Vector((s * (xf - 0.0004), 1.910, 2.066)); RT, RL = (0.0166, 0.010), (0.330, 0.291)
        Tr = lambda q: (z0 - (orr + nr * (Rb - 0.0004) + dr * q).z, (orr + nr * (Rb - 0.0004) + dr * q).y - SH)
        out = [Tg(BT[0]), Tg(BL[0]), Tr(RL[0]), Tr(RT[0]), (0.396, top(0.396))]; P = [(0.0, 0.0, 0.0, 0.0), (0.6, 0.6, 0.0, 0.0)]
    hs, dw = rear_mount_frame(s); XL.bent(m, [(q, y + SH) for q, y in out], [XL.circ(z0 - z, y, 0.0105, 20) for z, y in hs] + [XL.circ(z0 - dw[0], dw[1], 0.0092, 20)], t, P, lambda a, c, w: (s * (xf - c), w, z0 - a), 0.0015)
    bmesh.ops.recalc_face_normals(m, faces=m.faces[:])                                         # зеркальная укладка листа выворачивает грани
    def roll(o_, d_, n_, T_, L_):                                                                      # гиб боковины во фланец: наружный радиус как у заднего края поз. 2
        cb = Vector((s * xf, o_.y, o_.z)) + Vector((-s, 0, 0)) * Rb + n_ * Rb; ring = []
        for q in np.linspace(0.0, math.pi / 2, 9):
            w = q / (math.pi / 2); e = Vector((s, 0, 0)) * math.cos(q) - n_ * math.sin(q)
            ring.append([m.verts.new(b._bl(cb + e * r_ + d_ * (g[0] + (g[1] - g[0]) * w))) for r_, g in ((Rb, T_), (Rb, L_), (Rb - t, L_), (Rb - t, T_))])
        for p, q in zip(ring, ring[1:]):
            for k in range(4): m.faces.new([p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]])
        m.faces.new(ring[0]); m.faces.new(ring[-1][::-1]); rv = {q for g in ring for q in g}; bmesh.ops.recalc_face_normals(m, faces=[f for f in m.faces if f.verts[0] in rv])
    roll(of, d, nf, BT, BL)
    if s > 0:
        roll(orr, dr, nr, RT, RL)
        b._prism_uv(m, orr, (-s, 0, 0), dr, nr, [(Rb - 0.0008, RT[1])] + [(0.099 + 0.030 * math.sin(a), 0.040 - 0.030 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(0.129, 0.230), (0.105, 0.253), (Rb - 0.0008, RL[1])], t)
    b._prism_uv(m, of, (-s, 0, 0), d, nf, [(Rb - 0.0008, BT[1]), (0.100, -0.006), (0.122, 0.0), (0.141, 0.0114), (0.154, 0.029), (0.161, 0.0525), (0.163, 0.082), (0.118, 0.1735), (0.094, 0.222), (0.076, 0.258), (0.066, 0.274), (0.056, 0.283), (Rb - 0.0008, BL[1])], t)
    h2 = (EPM(S["h"][0]) - EPM(S["h"][1])).length / 2; xh = abs(o.x) - S["h"][0][1]; r = 0.030
    vf = (z0 - (1.765 + SH - o.y) * d.z / d.y - 0.0235 - o.z) / v.z; vr = -(o.z - (2.1168 if s > 0 else z0 - 0.441 + t)) / v.z - 0.0005
    c = lambda x, y, a0: [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 90, 6)]
    pl = [(-0.0005, vr + 0.026), (0.0075, vr + 0.0075), (0.026, vr)] + c(W - r, vr + r, -90) + c(W - r, vf - r, 0) + [(-0.0005, vf)]
    b._prism_uv(m, o, u, v, -n, pl, MT.T_BR, [b._circ(xh, q, MT.R_LO + 0.0006, 40)[::-1] for q in (-h2, h2)])
    f = lambda x, w, k=0.0: o + u * x + v * w - n * k
    bead(m, [f(0, vr + 0.03), f(0, vf - 0.004)], 0.008); bead(m, [f(0.028, vr), f(W - 0.012, vr)], 0.007); bead(m, [f(0.006, vf), f(W - 0.012, vf)], 0.007)
    bead(m, [f(0, vr + 0.03, MT.T_BR), f(0, vf - 0.012, MT.T_BR)], 0.007)
    # ребро под внутренним краем полки: полоса от переднего фланца назад, у z 2,37 — ушко с пазом (рис. 442, поз. 2; за край полки не выступает — торец полки на рисунке не перекрыт); толщина и паз ОЦЕНКА
    yb = lambda z: o.y + (z - o.z) * v.y / v.z - MT.T_BR / v.z + 0.0004; zf = lambda y: (of + nf * (t - 0.0004) + d * ((of.y + nf.y * t - y) / -d.y)).z; X = sorted((s * 0.4365, s * 0.4495)); ra = 0.010
    c = lambda z, y, a0: [(z + ra * math.cos(math.radians(a)), y + ra * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 90, 5)]
    b._prism_zy(m, b._ccw(c(2.3227 + ra, 1.634 + ra, 180) + c(2.4160 - ra, 1.634 + ra, 270) + [(2.4160, 1.674), (zf(1.674), 1.674), (zf(1.6965), 1.6965), (zf(1.6965), yb(zf(1.6965))), (2.3227, yb(2.3227))]), *X, [stadium([(2.350, 1.660), (2.380, 1.660)], 0.007)[::-1]])
    bead(m, [Vector((s * 0.4495, yb(z) - 0.0004, z)) for z in (2.3267, 2.462)], 0.003)                                  # изнутри рядом головки болтов 01010-62050 опоры: шов только снаружи
    if s > 0:                                                                                      # приварыш под болт поз. 18 — у переднего внутреннего угла полки, перед передним фланцем, ось вдоль полки (рис. 442: болт заходит спереди); размеры ОЦЕНКА
        p, e_ = boss18(o, u, v, n, W, of, nf); b._prism_uv(m, p - v * 0.0265, n, u, v, [(0.0125 * math.cos(q), 0.0125 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 24, endpoint=False)], 0.0265, [b._circ(0, 0, 0.0042, 16)[::-1]])
        bead(m, e_, 0.005)
    return m


def boss18(o, u, v, n, W, of, nf):
    """Торец приварыша болта поз. 18 (рис. 442) и линия шва вокруг него на переднем фланце."""
    A = o + u * (W - 0.0165) - n * 0.0115; w = (of - A).dot(nf) / v.dot(nf); P = A + v * (w + 0.0165)
    ring = []
    for q in np.linspace(0, 2 * math.pi, 25):
        r = A + n * (0.0125 * math.cos(q)) + u * (0.0125 * math.sin(q)); ring.append(r + v * ((of - r).dot(nf) / v.dot(nf)))
    return P, ring


def EPM(q):
    import hd785_mounts as MT
    import hd785_engine_pose as EP
    return EP.matrix() @ Vector((q[0], q[1], MT.shelf_top(MT.REAR)))


def _ribs(b, m, s, xw, zs, tg, polys):
    """Косынки кронштейна: многоугольники (вылет от листа внутрь, y), толщина вдоль z."""
    for z, q in zip(zs, polys): b._prism_uv(m, (s * xw, 0, z), (-s, 0, 0), (0, 1, 0), (0, 0, 1), q, tg)


def tx_rear_bracket(s):
    """Поз. 3 / 4 рис. 442 (561-46-82552 / 82561) — задняя опора КПП: плита 20 мм, полка с вырезом под кольцо хомута 561-16-62131 (на ней ушки хомута, рис. 273), две косынки, колодка с 2 резьбами."""
    b = _base(); m = bmesh.new(); t = 0.020; e = 0.0004; xf = D.RAIL_R_XI - PAD_T - 0.0003; xw = xf - t; X = sorted((s * xw, s * xf)); za, ya = D.TX_REAR; k = za - 0.101; xc = xw - D.TX_REAR_X; xe = xc + 0.044
    ol = [(-0.165, 1.424), (0.125, 1.362), (0.150, 1.362), (0.283, 1.440), (0.283, 1.645), (0.255, 1.674), (-0.108, 1.738), (-0.124, 1.728), (-0.172, 1.445)]
    ol = [(q + SH, v + SH) for q, v in ol]; b._prism_zy(m, ol, *X, [b._circ(q, v, 0.0105, 16)[::-1] for q, v in TXR_BOLTS] + [b._circ(*TXR_DOWEL, 0.0092, 16)[::-1], stadium([(0.046 + SH, 1.562 + SH), (0.168 + SH, 1.562 + SH)], 0.026)[::-1]])
    z0, z1, z2, z3 = k - 0.050, k - 0.030, k + 0.235, k + 0.255; w = 0.071; tp1, tp2 = 1.675 + SH, 1.648 + SH; g = lambda tp: [(-e, 1.442 + SH), (0.030, 1.440 + SH), (xe + 0.003, ya - 0.037), (xe + 0.003, ya + 0.036), (0.024, tp), (-e, tp)]
    _ribs(b, m, s, xw, (z0, z2), 0.020, (g(tp1), g(tp2)))
    sh = [(-e, z1 - e), (xe, z1 - e), (xe, za - w), (0.060, za - w), (0.042, za - w + 0.018), (0.042, za + w - 0.018), (0.060, za + w), (xe, za + w), (xe, z2 + e), (-e, z2 + e)]
    b._prism_uv(m, (s * xw, ya, 0.0), (-s, 0, 0), (0, 0, 1), (0, -1, 0), sh, 0.025, [b._circ(x, za + q, 0.0090, 16)[::-1] for q in (-0.0865, 0.0865) for x in (xc - 0.020, xc + 0.020)])
    q = lambda x, y, z: Vector((s * (xw - x), y, z))
    for y, l in ((ya, 0.008), (ya - 0.025, 0.007)): bead(m, [q(0, y, z1 + 0.004), q(0, y, z2 - 0.004)], l); bead(m, [q(0.006, y, z1), q(xe - 0.007, y, z1)], l - 0.001); bead(m, [q(0.006, y, z2), q(xe - 0.007, y, z2)], l - 0.001)
    for z, tp in ((z0, tp1), (z3, tp2)): bead(m, [q(0, 1.446 + SH, z), q(0, tp - 0.006, z)], 0.007)
    for z, tp in ((z1, tp1), (z2, tp2)): bead(m, [q(0, ya + 0.006, z), q(0, tp - 0.006, z)], 0.007)
    b._prism_uv(m, q(0.045, 0, z3 - e), (-s, 0, 0), (0, 1, 0), (0, 0, 1), [(0.0, 1.462 + SH), (0.035, 1.462 + SH), (0.035, 1.522 + SH), (0.0, 1.522 + SH)], 0.020, [b._circ(0.0175, y, 0.0042, 16)[::-1] for y in (1.477 + SH, 1.507 + SH)])
    return m


def _strip_poly(cont, y0, y1):
    """Нижняя полоса плиты: часть контура cont ниже линии от (задний край, y0) до (передний край, y1)."""
    za, zb = min(p[0] for p in cont), max(p[0] for p in cont); f = lambda z: y0 + (y1 - y0) * (z - za) / (zb - za); out = []
    for p, q in zip(cont, cont[1:] + cont[:1]):
        a, c = p[1] - f(p[0]), q[1] - f(q[0])
        if a <= 0: out.append(p)
        if a * c < 0: k = a / (a - c); out.append((p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])))
    return out


def tx_front_bracket(s):
    """Поз. 5 / 6 рис. 442 (561-46-82512 / 82522) — внутренняя плита передней опоры КПП: окна, полка с вырезом под палец головки 515-50-11731 (2 болта сверху, рис. 273), косынки, проушина снизу;
    на L.H. — планка с тремя М12 на задней кромке (рис. 396)."""
    b = _base(); m = bmesh.new(); ti = D.TXF_T[0]; e = 0.0004; dz, dy = D.TXF_SH; sh_ = lambda P: [(z + dz, y + dy) for z, y in P]; xf = D.RAIL_R_XI - D.TXF_BOSS[1] - 0.0003; xw = xf - ti; X = sorted((s * xw, s * xf)); zf, yf = D.TX_FRONT; ys = yf - 0.017; xc = xw - D.TX_FRONT_X; xe = xc + 0.027; ol = list(D.TXF_IN)
    def rr(z0, z1, y0, y1, r=0.018): return [(cz_ + r * math.cos(math.radians(a)), cy_ + r * math.sin(math.radians(a))) for cz_, cy_, a0 in ((z1 - r, y1 - r, 0), (z0 + r, y1 - r, 90), (z0 + r, y0 + r, 180), (z1 - r, y0 + r, 270)) for a in range(a0, a0 + 91, 18)]
    b._prism_zy(m, b._ccw(ol), *X, [b._circ(z, y, 0.0105, 16)[::-1] for z, y in D.TXF_BOLTS] + [sh_(rr(1.420, 1.533, 1.604, 1.665))[::-1], sh_(rr(1.420, 1.533, 1.474, 1.526))[::-1]])
    b._prism_zy(m, b._ccw(_strip_poly(ol, *D.TXF_STRIP)), *sorted((s * (xf - e), s * (xf + D.TXF_BOSS[1]))), [b._circ(z, y, 0.0105, 16)[::-1] for z, y in D.TXF_BOLTS[2:]])      # полоса со стороны лонжерона под его низом
    for z, y in D.TXF_BOLTS[:2]: b._prism_zy(m, b._circ(z, y, D.TXF_BOSS[0], 40), *sorted((s * (xf - e), s * (xf + D.TXF_BOSS[1]))), [b._circ(z, y, 0.0105, 16)[::-1]])
    z0, z1, z2, z3 = (z + dz for z in (1.350, 1.368, 1.593, 1.611)); g = [(-e, 1.477 + dy), (xe + 0.007, ys - 0.016), (xe + 0.007, ys + 0.046), (0.016, 1.728 + dy), (-e, 1.728 + dy)]; _ribs(b, m, s, xw, (z0, z2), 0.018, (g, g)); w = 0.036; nb = xw - 0.5405
    sh = [(-e, z1 - e), (xe, z1 - e), (xe, zf - w), (nb + 0.006, zf - w), (nb, zf - w + 0.006), (nb, zf + w - 0.006), (nb + 0.006, zf + w), (xe, zf + w), (xe, z2 + e), (-e, z2 + e)]
    b._prism_uv(m, (s * xw, ys, 0.0), (-s, 0, 0), (0, 0, 1), (0, -1, 0), sh, 0.022, [b._circ(xc, zf + q, 0.0095, 16)[::-1] for q in (-0.056, 0.056)])
    q = lambda x, y, z: Vector((s * (xw - x), y, z))
    for y in (ys, ys - 0.022): bead(m, [q(0, y, z1 + 0.004), q(0, y, z2 - 0.004)], 0.007); bead(m, [q(0.006, y, z1), q(xe - 0.006, y, z1)], 0.006); bead(m, [q(0.006, y, z2), q(xe - 0.006, y, z2)], 0.006)
    bead(m, [q(0, 1.482 + dy, z0), q(0, 1.724 + dy, z0)], 0.004); bead(m, [q(0, 1.482 + dy, z3), q(0, 1.724 + dy, z3)], 0.004)
    for z in (z1, z2): bead(m, [q(0, ys + 0.006, z), q(0, 1.722 + dy, z)], 0.006)
    # проушина под плитой: 14 мм, отверстие Ø30 — вид сбоку 9JY03181 (±3 мм), по толщине — заподлицо с полосой (рис. 396)
    b._prism_zy(m, b._ccw(sh_([(1.478, 1.403), (1.4765, 1.325), (1.466, 1.314), (1.439, 1.3095), (1.386, 1.318), (1.370, 1.327), (1.368, 1.352), (1.375, 1.388), (1.3805, 1.418)])), *sorted((s * (xf - 0.007), s * (xf + 0.007))), [b._circ(1.4196 + dz, 1.345 + dy, 0.015, 24)[::-1]])
    for x in (0.0375, 0.0225): bead(m, [Vector((s * (xw + x), 1.3995 + dy, 1.473 + dz)), Vector((s * (xw + x), 1.4135 + dy, 1.386 + dz))], 0.004)
    if s < 0: b._prism_uv(m, q(0.086, 0, z0 - 0.018), (-s, 0, 0), (0, 1, 0), (0, 0, 1), [(0.0, ys - 0.010), (0.032, ys - 0.010), (0.032, ys + 0.040), (0.0, ys + 0.040)], 0.0184, [b._circ(0.016, ys + 0.015, 0.0042, 16)[::-1]])      # R.H.: приварыш на задней косынке (рис. 442 поз. 6)
    else: b._prism_uv(m, q(0.038, 1.521 + dy, z3 - e), (-s, 0, 0), (0, 1, 0), (0, 0, 1), b._circ(0.0, 0.0, 0.014, 28), 0.016, [b._circ(0.0, 0.0, 0.0042, 16)[::-1]])      # L.H.: круглый приварыш на передней косынке (рис. 396, рис. 442 поз. 5)
    if s > 0:                                                                                # планка под кронштейн 14: изнутри на 3 мм дальше плиты
        x0 = D.HP_X[14]; hz = D.HP_PLANK[14][0][0]; b._prism_zy(m, [(hz - 0.019, 1.484 + dy), (1.346 + dz + e, 1.484 + dy), (1.346 + dz + e, 1.614 + dy), (hz - 0.019, 1.614 + dy)], x0, x0 + 0.018, [b._circ(z, y, 0.0051, 16)[::-1] for z, y in D.HP_PLANK[14]])
        bead(m, [Vector((x0 + 0.018, 1.488 + dy, 1.346 + dz)), Vector((x0 + 0.018, 1.610 + dy, 1.346 + dz))], 0.005)
    return m


def tx_front_outer(s):
    """Поз. 7 / 8 рис. 442 (561-84-82850 / 561-46-82532) — наружная плита: трапеция с окном, приливы и полоса к лонжерону, упоры головок нижних болтов (рис. 396). L.H.: планка с тремя М12 сзади (кронштейн 15
    фильтров ВД), планка с двумя М12 спереди и площадка с четырьмя М12 вверху (рис. 442; что к ним крепится — НЕТ ДАННЫХ); R.H.: два М12 у задней кромки."""
    b = _base(); m = bmesh.new(); e = 0.0004; x0 = D.RAIL_R_XO + D.TXF_BOSS[1] + 0.0003; x1 = x0 + D.TXF_T[1]; ol = list(D.TXF_OUT); X = lambda a, c: sorted((s * a, s * c)); C = lambda z, y, r=0.0105: b._circ(z, y, r, 16)[::-1]; T = 0.0051; dz, dy = D.TXF_SH; sh_ = lambda P: [(z + dz, y + dy) for z, y in P]
    b._prism_zy(m, b._ccw(ol), *X(x0, x1), [C(z, y) for z, y in D.TXF_BOLTS] + [b._ccw(list(D.TXF_WIN))[::-1]] + ([] if s > 0 else [C(1.396 + dz, 1.644 + dy, T), C(1.396 + dz, 1.536 + dy, T)]))
    b._prism_zy(m, b._ccw(_strip_poly(ol, *D.TXF_STRIP)), *X(x0 + e, x0 - D.TXF_BOSS[1]), [C(z, y) for z, y in D.TXF_BOLTS[2:]])
    for z, y in D.TXF_BOLTS[:2]: b._prism_zy(m, b._circ(z, y, D.TXF_BOSS[0], 40), *X(x0 + e, x0 - D.TXF_BOSS[1]), [C(z, y)])
    for (z, y), k in zip(D.TXF_BOLTS[2:], (1, -1)): zz = sorted((z + k * 0.0155, z + k * 0.0245)); b._prism_zy(m, b._ccw([(zz[0], y - 0.015), (zz[1], y - 0.015), (zz[1], y + 0.015), (zz[0], y + 0.015)]), *X(x1 - e, x1 + 0.010))   # упор от проворота головки
    if s > 0:
        xp = D.HP_X[15]; b._prism_zy(m, b._ccw(sh_([(1.319, 1.484), (1.3518, 1.484), (1.3652, 1.614), (1.329, 1.614)])), xp - 0.018, xp, [C(z, y, T) for z, y in D.HP_PLANK[15]]); bead(m, [Vector((x1, 1.488 + dy, 1.3515 + dz)), Vector((x1, 1.610 + dy, 1.3645 + dz))], 0.0025)
        b._prism_zy(m, b._ccw(sh_([(1.6075, 1.606), (1.638, 1.606), (1.627, 1.707), (1.5965, 1.707)])), x1 - 0.012, x1 + 0.017, [C(1.621 + dz, 1.623 + dy, T), C(1.6135 + dz, 1.690 + dy, T)]); bead(m, [Vector((x1, 1.610 + dy, 1.6085 + dz)), Vector((x1, 1.703 + dy, 1.5975 + dz))], 0.006)
        b._prism_zy(m, sh_([(1.444, 1.684), (1.520, 1.684), (1.520, 1.754), (1.444, 1.760)]), x1 - e, x1 + 0.020, [C(1.482 + dz + p, y + dy, T) for p in (-0.026, 0.026) for y in (1.705, 1.740)])
        for za, zb, y in ((1.448, 1.516, 1.684),): bead(m, [Vector((x1, y + dy, za + dz)), Vector((x1, y + dy, zb + dz))], 0.005)
        for z in (1.444, 1.520): bead(m, [Vector((x1, 1.688 + dy, z + dz)), Vector((x1, 1.750 + dy, z + dz))], 0.005)
    return m


def tank_low(sx):
    """Резьбы нижних опор баков в наклонной грани «живота» (hd785_tanks.low_bolts): гидробак L.H. — М20, топливный R.H. — М16."""
    import hd785_tanks as TK
    P, n = TK.low_bolts("h" if sx > 0 else "f"); r = 0.00875 if sx > 0 else 0.0069
    return [(Vector((sx * x / 1000.0, y / 1000.0, z / 1000.0)), Vector((0, -n[1], -n[0])), r, 0.045) for x, z, y in P]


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
        # ---- поз. 1 / 2: гнутый лист к башне (задний край загнут внутрь, передний фланец по наклонной линии), полка под две подушки, проушина
        hs, dw = rear_mount_frame(s); m = eng_rear_bracket(s); xf = xi - PAD_T - e; t = 0.020; out.append(("561-84-82820" if s > 0 else "561-46-82490", m))
        for z, y in hs: bolt("01010-82050", "01643-32060", (s * (xf - t), y, z), -ax, 0.020, 0.050 - 0.004)
        m = bmesh.new(); b._cyl(m, (s * (xf - t - 0.001), dw[1], dw[0]), ax, 0.009, 0.040); out.append(("04020-01842", m))
        # ---- поз. 3 / 4: плита, полка с вырезом под кольцо хомута 561-16-62131 (рис. 273), две косынки
        out.append(("561-46-82552" if s > 0 else "561-46-82561", tx_rear_bracket(s)))
        for q, v in TXR_BOLTS: bolt("01010-82055", "01643-32060", (s * (xf - t), v, q), -ax, 0.020, 0.055 - 0.004)
        m = bmesh.new(); b._cyl(m, (s * (xf - t - 0.001), TXR_DOWEL[1], TXR_DOWEL[0]), ax, 0.009, 0.040); out.append(("04020-01842", m))
        # ---- поз. 5 + 7 / 6 + 8: две плиты по обе стороны лонжерона, 4 длинных болта поз. 9 с гайками изнутри
        ti, to = D.TXF_T; bs = D.TXF_BOSS[1]; out.append(("561-46-82512" if s > 0 else "561-46-82522", tx_front_bracket(s))); out.append(("561-84-82850" if s > 0 else "561-46-82532", tx_front_outer(s)))
        for z, y in D.TXF_BOLTS:                                                                 # длина болта 561-46-62570 по рис. 442 — 281 ± 6 мм; пакет 183 + 2 × 38 + шайба 4 + гайка 18
            bolt("561-46-62570", None, (s * (xo + bs + to + e), y, z), ax, 0.020, xo - xi + 2 * bs + to + ti + 0.026, w=False)
            n0 = Vector((s * (xi - ti - bs - e), y, z)); m = bmesh.new(); b._washer(m, n0, -ax, 0.020, 0.004); out.append(("01643-32060", m)); m = bmesh.new(); b._nut(m, n0 - ax * 0.004, -ax, 0.020); out.append(("01580-12016", m))
    # поз. 18 / 19: болт М10 вдоль машины в приварыш на внутреннем крае полки поз. 1 (рис. 442: ось — назад; место ±20 мм)
    o, u, v, n, W = eng_shelf(1); xf = D.RAIL_R_XI - PAD_T - 0.0003; d = Vector((0, 1.540 - 1.765, -0.143)).normalized()
    P, _ = boss18(o, u, v, n, W, Vector((xf - 0.0004, 1.765 + SH, 2.546 + SH)), Vector((0, -d.z, d.y))); bolt("01010-81016", "01643-31032", P + v * 0.0002, v, 0.010, 0.016, 0.0025)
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
    E = _exterior(); E.bumper(bm, zm=D.BUMPER_ZM + 0.012, z0=D.BUMPER_Z[0], xi=D.POST_XI); t = 0.012; zm = D.BUMPER_ZM + t; y0, y1, zf, z0, r = E.BY0, E.BY1, E.BZ, D.BUMPER_Z[0], 0.034; hw = D.BUMPER_HW - t; yb = 1.345
    arc = lambda cy, cz, a0, a1: [(cy + r * math.sin(a), cz + r * math.cos(a)) for a in np.linspace(a0, a1, 7)]
    cap = [(y1, z0 + 0.004)] + arc(y1 - r, zf - r, math.pi / 2, 0.0) + arc(y0 + r, zf - r, 0.0, -math.pi / 2) + [(y0, z0 + 0.004)]
    for sx in (1, -1):
        bead(bm, [Vector((sx * hw, y, z)) for y, z in cap], 0.004); bead(bm, [Vector((sx * hw, y, z0)) for y in (y0 + 0.004, y1 - 0.004)], 0.004)
        for y in (y0, y1): bead(bm, [Vector((sx * x, y, zm)) for x in (D.POST_XI + 0.004, hw - 0.004)], 0.004)
        xi, xo, zr, zp = D.POST_XI, D.POST_XO, D.post_rear_z(yb, sx), D.post_front_z(yb); bead(bm, [Vector((sx * x, yb, z)) for x, z in ((xi, zr + 0.01), (xi, zp), (xo, zp), (xo, zr + 0.01))], 0.007)
    for y in (y0, y1): bead(bm, [Vector((x, y, zm)) for x in (-D.POST_XI + 0.006, D.POST_XI - 0.006)], 0.004)
    import hd785_fastener as FST
    for x, y in D.BUMPER_M16: FST.nut(bm, Vector((x, y, zf - t - 0.0002)), Vector((0, 0, -1)), 0.016, 0.013, conv=_base()._bl)      # приварные гайки М16 под ступени J3240 — ОЦЕНКА (гаек в группе J3240 нет)


def tower_put(bm, sx):
    """Башня одного борта со сверловкой → в общую сетку (отдельно — для правки рамы готовой сцены)."""
    hs, dw = rear_mount_frame(sx); ax = Vector((sx, 0, 0)); fr = Vector((0, 0, -1))
    td = [(Vector((sx * 0.598, y, z)), ax, r, 0.034) for (z, y), r in [(h, 0.00875) for h in hs] + [(dw, 0.0091)]] + [(Vector((sx * (D.SUSP_A[0] - D.PIN_BOLTS["A"]), D.SUSP_A[1], D.PIN_BOSS["A"])), fr, 0.0060, 0.030), (Vector((sx * _bx, _by + D.PIN_BOLTS["B"], _bz + D.PIN_BOSS["B"])), fr, 0.0060, 0.030)]
    td += [(Vector((sx * (xt + 0.002), y, z)), -ax, 0.0051, 0.030) for z, y, _, xt in D.acc_bosses(sx)]                                      # M12 под лапы кронштейнов аккумуляторов H3530
    if sx > 0: td += [(Vector((sx * (D.TOWER_XO + h + 0.002), y, z)), -ax, 0.0051, 0.034) for z, y, _, h in D.TOWER_BOSSES[:4]]                      # М12 под кронштейн жгутов 561-06-82811 (рис. 230)
    if sx > 0: q = D.HARN_BR7; td += [(Vector((q["x"] - 0.002, q["p"][0][1], q["p"][0][0])), ax, 0.0051, 0.024), (Vector((0.6917, q["lip"][1], q["lip"][0])), ax, 0.0051, 0.015)]                # кронштейн 7 жгута (рис. 230): сквозь стенку коробки в гнездо, глухое М12 у пояса
    if sx < 0: td += [(Vector((D.EXH_BR2[0] + 0.002, y, D.EXH_BR2[1])), ax, 0.0051, 0.032) for y in D.EXH_BR2[2]] + [(Vector((-0.902, y, z)), ax * -1.0, 0.0051, 0.056) for y, z in D.TOWER_M12_R] + [(Vector((-D.CLIP_PAD_R["xa"], D.CLIP_PAD_R["y"], D.CLIP_PAD_R["ze"])), fr, 0.0042, 0.028)]      # кронштейн 2 тройника: резьба М12; клипса датчика — М10
    put(bm, cached("tower_R" if sx < 0 else "tower_L", lambda: tower(sx < 0)), sx, "башня", [8 + 9] if sx < 0 else [7 + 8], td,
        [(Vector((sx * (D.SUSP_A[0] - D.PIN_BOLTS["A"]), D.SUSP_A[1], FORK_Z[1] + 0.0102)), -fr, D.PIN_BOSS_R, 0.0225, 0.022), (Vector((sx * _bx, _by + D.PIN_BOLTS["B"], _bz + D.LUG_B["front"][1] + 0.0002)), -fr, D.PIN_BOSS_R, 0.0245, 0.022)])          # R 18,5 оставлял бортик сетки 3 мм у подножия прилива


def weldment(bm):
    b = _base(); del STAT[:]
    tz, ty, r1, r0 = D.CROSS_TUBE; sx_, sy, sz = D.SUSP_T
    for sx in (1, -1):
        hs, dw = rear_mount_frame(sx); ax = Vector((sx, 0, 0)); fr = Vector((0, 0, -1))
        tower_put(bm, sx)
        put(bm, cached("tail", tail), sx, "хвост", None, [(Vector((sx * D.SUSP_BOSS_X[0], sy + 0.085 * D.SUSP_FLAG[0], sz + 0.085 * D.SUSP_FLAG[1])), ax, 0.0060, 0.030), (Vector((sx * D.SUSP_BOSS_X[0], *D.HORN_M10)), ax, 0.0042, 0.032)])
        if sx < 0:
            for y, z in D.HORN_BOSS_R: b._tube(bm, (-D.HORN_X[0] - 0.002, y, z), (1.0, 0.0, 0.0), 0.0042, 0.014, 0.014, 24); bead(bm, [Vector((-D.HORN_X[0], y + 0.014 * math.cos(a), z + 0.014 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 17)], 0.003)
        q = D.TANK_SHORT["L" if sx > 0 else "R"]
        put(bm, cached("belly", belly), sx, "живот", None, [(Vector((sx * D.RAIL_R_XO, q[1], q[0])), -ax, 0.00875, 0.040), (Vector((sx * (D.ARM_F[0] + D.FLAG_BOSS[1]), _ay + D.PIN_81211[2], _az)), -ax, 0.0060, 0.030)]
            + [(Vector((sx * 0.598, y, z)), ax, r, 0.040) for (z, y), r in [(h, 0.00875) for h in TXR_BOLTS] + [(TXR_DOWEL, 0.0091)]] + tank_low(sx))
        for key in ("C",):
            m_, c, u, w, face = lug_body(key); p = Vector(c) + w * face + Vector((0, D.PIN_BOLTS[key], 0)); wm = Vector((sx * w.x, 0, w.z))
            put(bm, m_, sx, "ухо " + key, [2], [(Vector((sx * p.x, p.y, p.z)), -wm, 0.0060, 0.030)])
        engine_front_bracket(bm, sx); tow_hook(bm, sx); bracket_pads(bm, sx)
        rod_bracket(bm, sx); rails(bm, sx); post(bm, sx); brace(bm, sx); pedestals(bm, sx)
    harness_mounts(bm); crossbeam(bm); exhaust_post(bm); tapped(bm, flanges, ARM_TAP); arm_tabs(bm); low_tube(bm); hood_pads(bm); tapped(bm, bumper, [((x, y, _exterior().BZ + 0.001), (0, 0, -1), 0.0086, 0.0131) for x, y in D.BUMPER_M16] + [((x, _exterior().BY0 - 0.001, z), (0, 1, 0), 0.0066, 0.0131) for x, z in D.BUMPER_M12])
    b._tube(bm, (-0.4015, ty, tz), Vector((1.0, 0.0, 0.0)), r0, r1, 0.803, 64)
    for sx in (1, -1): bead(bm, [Vector((sx * 0.4015, ty + r1 * math.cos(a), tz + r1 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 61)], 0.008)


# ================================================================ позиции каталога на новых местах
def susp_top_parts(sx):
    """Верхний палец цилиндра задней подвески: втулки 561-52-8A180 длиной 64 мм ([204] F-F), палец 238 мм, флажок изнутри."""
    b = _base(); x, y, z = D.SUSP_T; ax = Vector((float(sx), 0.0, 0.0)); i, o = D.SUSP_BUSH
    out = b.pin_parts((sx * (D.SUSP_BOSS_X[0] - 0.009), y, z), ax, 0.231, (0, *D.SUSP_FLAG), "01010-81425", 0.025)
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
            hx = HOIST_X; bm = bmesh.new(); b._rev(bm, (s * hx[0], _hy, _hz), (s, 0, 0), [(b.TINY, 0), (0.0665, 0), (0.0700, 0.0035), (0.0700, hx[1] - hx[0]), (0.0950, hx[1] - hx[0] + 0.0003), (0.0950, 0.073), (0.0560, 0.195), (0.0560, 0.2000), (0.0406, 0.2000), (0.0406, 0.369), (0.012, 0.369), (0.012, 0.344), (b.TINY, 0.344)], 48)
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
