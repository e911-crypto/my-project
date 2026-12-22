"""Komatsu HD785-7 — жгут машины E0200: кронштейны и лотки E0200-012003 (рис. 230), главный жгут 561-84-8A124 (рис. 228, 229; трассы — hd785_el_routes, группа E0200).

Масштаб рис. 230 — 149,4 пкс/м (центр фланца J3210 L.H. и поперечная труба: невязка 2 пкс); рис. 228 — 173 пкс/м (гидробак 650 × 700). Наклон жгута на лонжероне по рисунку 0,178,
наклон лонжерона 0,183 — трасса идёт вдоль него. Плоскости рамы — из hd785_frame_dims (рама v3): лоток следует за RAIL_R_XI и rail_top(z).
Размеры — docs/measure/el_harness.md."""
import math
import os
import sys

from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_el_routes as RT  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402
from hd785_el_lib import EX, EY, EZ, new, obj  # noqa: E402
from hd785_ext_lib import circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G = "E0200-012003"
XR = FD.RAIL_R_XI                                                      # внутренняя стенка левого лонжерона — опорная плоскость лотков и скоб жгута
T = 0.0045                                                             # лист лотков (ОЦЕНКА)
DY = 0.245                                                             # ось жгута ниже верха лонжерона (рис. 228: y 1,897 при z 0,915; 2,393 при z −1,87)
Z18, Z21 = (2.02, -0.10), (-0.13, -2.31)                                # лотки 18 (561-06-8A650) и 21 (561-06-82660) вдоль лонжерона


def bolts(coll, M, fig, L):
    for pn, wp, d, l, p, a in L:
        E.bolt(coll, M, fig, pn, wp, d, l, p, a)


def tray(coll, M, pn, tag, z0, z1, up, dn, holes, flanges, tabs=(), low=()):
    """Лоток вдоль внутренней стенки: стенка от rail_top − up до rail_top − dn, полки внутрь машины, отверстия (z, смещение от верха лонжерона, r)."""
    bm = new(); y = FD.rail_top; n = 24; zs = [z0 + (z1 - z0) * k / n for k in range(n + 1)]; x = XR - 0.0002
    X.plate(bm, V((x, 0, 0)), EZ, EY, -EX, [(z, y(z) - up) for z in zs] + ([(z, y(z) - dn) for z in zs[::-1]] if not low else [(z, y(z) - o) for z, o in low]), T, [circ(z, y(z) - o, r, 16) for z, o, r in holes], r=0.0008)
    for o in flanges:                                                    # полка 30 мм
        d = (V((0, y(z1), z1)) - V((0, y(z0), z0))); L = d.length; d.normalize(); e = d.cross(EX).normalized(); X.plate(bm, V((x - T + 0.0004, y(z0) - o, z0)), d, -EX, EX.cross(d).normalized() * -1, [(0, 0), (L, 0), (L - 0.012, 0.030), (0.012, 0.030)], T, r=0.0008)
    for z, o in tabs:                                                    # лапки под скобы
        X.plate(bm, V((x, y(z) - o, z)), EZ, -EY, -EX, rpoly(rect(-0.022, -0.012, 0.022, 0.060), [0.001, 0.001, 0.010, 0.010], 4), T, [circ(0.0, 0.040, 0.0054, 16)], r=0.0008)
    return obj(coll, M, tag, pn, G, bm, "ext_black")


def brackets(coll, M):
    """E0200-012003: кронштейн 1 с крышкой 4 на наружной стенке башни, кронштейн 7 на внутренней, уголок 12, стойка 15, лотки 18 и 21."""
    B, W = "01010-81225", "01643-31232"; y = FD.rail_top; hx = XR - 0.0002 - T
    h18 = [(1.90, 0.150, 0.0068), (0.95, 0.150, 0.0068), (-0.02, 0.150, 0.0068)]; tray(coll, M, "561-06-8A650", "harness_tray", *Z18, 0.100, 0.268, h18, (0.100, 0.268))
    h21 = [(-1.10, 0.130, 0.0068), (-2.28, 0.111, 0.0080)]; tray(coll, M, "561-06-82660", "harness_tray_rear", *Z21, 0.050, 0.165, h21, (0.050,), [(z, 0.166) for z in (-0.75, -1.35)], [(-2.31, 0.140), (-2.235, 0.140), (-2.21, 0.090), (-1.76, 0.090), (-1.70, 0.165), (-0.13, 0.165)])      # у поперечной трубы (верх y 2,570) лоток проходит над ней
    L = [(B, W, 0.012, 0.025, V((hx - 0.0001, y(z) - o, z)), -EX) for z, o, r in h18]; L += [(B, W, 0.012, 0.025, V((hx - 0.0001, y(-1.10) - 0.130, -1.10)), -EX), ("01010-81425", "01643-31445", 0.014, 0.025, V((hx - 0.0001, y(-2.28) - 0.111, -2.28)), -EX)]
    # стойка 15 561-06-82642: соединяет лотки у z −0,115, паз под стяжку
    bm = new(); zc = -0.115; yc = y(zc); X.plate(bm, V((hx - 0.0004, yc, zc)), EZ, EY, -EX, rpoly([(-0.062, -0.090), (0.030, -0.090), (0.062, -0.120), (0.062, -0.330), (-0.030, -0.330), (-0.062, -0.300)], 0.008, 4), T, [circ(-0.040, -0.112, 0.0068, 16), circ(0.045, -0.145, 0.0068, 16), X.stadium(0.0, -0.230, 0.130, 0.012, math.pi / 2)], r=0.0008); obj(coll, M, "harness_post", "561-06-82642", G, bm, "ext_black")
    L += [(B, W, 0.012, 0.025, V((hx - T - 0.0006, yc - 0.112, zc - 0.040)), -EX), (B, W, 0.012, 0.025, V((hx - T - 0.0006, yc - 0.145, zc + 0.045)), -EX)]
    # уголок 12 561-84-83510: на верхней полке лонжерона у начала лотка 18
    bm = new(); z0 = 1.985; y0 = y(z0) + 0.0003; Q = X.path2([(XR + 0.070, y0), (XR - 0.0070, y0), (XR - 0.0070, y0 - 0.095)], [0.008], 5); S = Q[-1][0]; X.bent(bm, rpoly(rect(0, z0 - 0.045, S, z0 + 0.045), 0.010, 3), [circ(0.028, z0 - 0.022, 0.0068, 14), circ(0.028, z0 + 0.022, 0.0068, 14), circ(S - 0.030, z0, 0.0054, 14)], T, Q, lambda a, b, v: V((a, b, v)), r=0.0008); obj(coll, M, "harness_angle", "561-84-83510", G, bm, "ext_black")
    return L


def towers(coll, M):
    """Кронштейн 1 (561-06-82811) с крышкой 4 на наружной стенке левой башни и кронштейн 7 (561-06-82673) на внутренней."""
    B, W = "01010-81220", "01643-31232"; xo, xi = FD.TOWER_XO + 0.0003, FD.TOWER_XI - 0.0003; L = []; bm = new()
    pol = [(2.380, 2.42), (2.576, 2.42), (2.576, 2.66), (2.53, 2.86), (2.47, 2.86), (2.380, 2.70)]; hs = [(2.500, 2.80), (2.415, 2.62), (2.545, 2.62), (2.415, 2.47)]      # лист: контур (z, y) по рис. 230
    X.plate(bm, V((xo, 0, 0)), EZ, EY, EX, rpoly(pol, 0.010, 4), 0.0060, [circ(a, b, 0.0068, 18) for a, b in hs] + [circ(2.48, 2.42 + 0.06 * k, 0.0054, 14) for k in (1, 2, 4)], r=0.0008)
    for z in (2.3805, 2.5695):                                           # боковые полки под крышку 4
        X.plate(bm, V((xo + 0.0055, 2.43, z)), EX, EY, EZ, rpoly(rect(0, 0, 0.075, 0.215), [0.0004, 0.006, 0.006, 0.0004], 3), 0.0060, r=0.0008); X.plate(bm, V((xo + 0.0790, 2.43, z + (0.0055 if z < 2.5 else -0.0225))), EZ, EY, -EX, rect(0, 0, 0.0230, 0.215), 0.0045, [circ(0.0115, b, 0.0054, 14) for b in (0.030, 0.185)], r=0.0006)
        for b in (0.030, 0.185):
            FST.nut(bm, V((xo + 0.0744, 2.43 + b, z + (0.0170 if z < 2.5 else -0.0110))), -EX, 0.010, 0.0080, conv=_bl)
    obj(coll, M, "harness_bracket_tower", "561-06-82811", G, bm, "ext_black"); L += [(B, W, 0.012, 0.020, V((xo + 0.0061, b, a)), EX) for a, b in hs]
    bm = new(); Q = X.path2([(2.372, xo + 0.0793), (2.44, xo + 0.0793), (2.478, xo + 0.0960), (2.516, xo + 0.0793), (2.584, xo + 0.0793)], [0.02, 0.02, 0.02], 4); S = Q[-1][0]; X.bent(bm, rpoly(rect(0, 2.425, S, 2.650), 0.006, 3), [circ(s, b, 0.0054, 14) for s in (0.0255, S - 0.0255) for b in (2.46, 2.615)], 0.0032, Q, lambda a, b, v: V((b, v, a)), r=0.0006); obj(coll, M, "harness_bracket_cover", "561-06-82890", G, bm, "ext_black")
    L += [("01010-81020", "01643-31032", 0.010, 0.020, V((xo + 0.0828, b, z)), EX) for z in (2.3975, 2.5585) for b in (2.46, 2.615)]
    bm = new(); y0, y1 = 2.42, 2.97; pol = [(2.415, y0 + 0.10), (2.47, y0 + 0.10), (2.47, y0), (2.60, y0), (2.60, y1 - 0.03), (2.56, y1), (2.415, y1)]; hs = [(2.45, 2.90), (2.45, 2.72)]; X.plate(bm, V((xi, 0, 0)), EZ, EY, -EX, rpoly(pol, 0.010, 4), 0.0060, [circ(*q, 0.0068, 18) for q in hs] + [circ(2.56, 2.45, 0.0068, 18)], r=0.0008)
    for b in (2.56, 2.78):
        E.boss(bm, V((xi - 0.0059, b, 2.55)), -EX, 0.030, 0.0100, 0.010)
    obj(coll, M, "harness_bracket_inner", "561-06-82673", G, bm, "ext_black"); L += [("01010-81270", W, 0.012, 0.070, V((xi - 0.0061, b, a)), -EX) for a, b in hs] + [("01010-81225", W, 0.012, 0.025, V((xi - 0.0061, 2.45, 2.56)), -EX)]
    return L


def build_harness(coll, M):
    """Кронштейны и главный жгут машины."""
    E.mats(M); n0 = len(coll.objects); bolts(coll, M, G, brackets(coll, M) + towers(coll, M)); RT.build_group(coll, M, "E0200"); return list(coll.objects)[n0:]
