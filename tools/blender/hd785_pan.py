"""Поддон SAA12V140E-3 (HD785-7) — каталог A2110-009001 «Engine Oil Pan» (рис. 43).

Сверху вниз под нижней плоскостью блока: прокладка 6215-21-5811, плита 6215-21-5121 (с окнами слива), прокладка 6215-21-5820,
поддон 6215-21-5210 (глубокая часть сзади, скос и мелкая часть спереди — ОЦЕНКА стороны по планкам 3, 4 на рисунке).
Планки 6215-21-5130 (1) и 6215-21-5140 (2) закрывают вырез картера шестерён над плитой.
Болты: 01010-81035 ×40 (фланец поддона → блок), 01010-81025 ×26 с шайбами 01643-31032 (плита → блок и планки),
01435-01020 ×2 (плита → перегородки блока). Пробки 02720-41616 ×4, крышка 6215-21-5160 с 2 болтами и шайбами,
клапан слива 6693-22-5600 (корпус, клапан 6693-22-5620, пробка 07040-02412, штифт 04020-00514, кольцо 07000-73028, 2 болта, 2 шайбы).
Размеры и места пробок, крышки, клапана — ОЦЕНКА по рисунку.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG = "A2110-009001"
RHO = 7850.0
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
Y0 = HB.Y_BOT                                   # нижняя плоскость блока
Y_G5, Y_PL, Y_G6, Y_FL = Y0 - 0.001, Y0 - 0.009, Y0 - 0.010, Y0 - 0.018      # низ прокладки 5, плиты, прокладки 6, фланца
PX0, PX1, PZ = -0.746, HB.X_HALF, 0.290         # плита: от передней крышки до заднего торца блока
FX, FZ = 0.625, 0.265                           # фланец поддона
WX, WZ, T = 0.590, 0.230, 0.006                 # стенки поддона и толщина листа
Y_DEEP, Y_SH = -0.515, -0.300
PROF = [(-WX, Y_FL + 0.003), (-WX, Y_SH), (-0.420, Y_SH - 0.0003), (-0.200, Y_DEEP), (WX, Y_DEEP - 0.0003), (WX, Y_FL + 0.0033)]
PROF_IN = [(-WX + T, Y0 + 0.02), (-WX + T, Y_SH + T), (-0.4225, Y_SH + T - 0.0003), (-0.2025, Y_DEEP + T), (WX - T, Y_DEEP + T - 0.0003), (WX - T, Y0 + 0.0203)]
B9 = [(-0.5625 + 0.075 * k, s * 0.2475) for s in (1, -1) for k in range(16)] + [(sx * 0.6075, sz * z) for sx in (1, -1) for sz in (1, -1) for z in (0.160, 0.220)]
B7 = [(-0.600 + 0.120 * j, s * 0.2775) for s in (1, -1) for j in range(11)]
B7_BAR = [(-0.664, z) for z in (-0.090, -0.035, 0.035, 0.090)]
B10 = [(-0.190, 0.160), (0.190, 0.160)]
BARS = [("6215-21-5130", -0.058, 0.058), ("6215-21-5140", -0.118, -0.062), ("6215-21-5140", 0.062, 0.118)]
BAR_X, BAR_H = (-0.688, -0.640), 0.012
WINDOWS = [(-0.330, 0.0), (0.0, -0.020), (0.330, 0.0)]
PLUGS_END = [(-0.420, -0.120), (-0.470, -0.120)]          # (y, z) на задней стенке
PLUGS_SIDE = [(0.400, -0.420), (0.400, -0.470)]            # (x, y) на стенке −z
COVER = (-0.222, 0.080)                                    # (y, z) на задней стенке
VALVE = (0.100, -0.470)                                    # (x, y) на стенке −z


def block_holes():
    """Резьбовые отверстия в нижней плоскости блока: (точка, радиус, глубина), ось вверх."""
    out = [(Vector((x, Y0, z)), 0.0052, 0.020) for x, z in B9 + B7]
    return out + [(Vector((x, Y0, z)), 0.0052, 0.014) for x, z in B10]


def _circ(c, r, n=12):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] - r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _obround(c, L, W, n=10):
    r = W / 2; a = L / 2 - r; P = []
    for k in range(n + 1): t = -math.pi / 2 + math.pi * k / n; P.append((c[0] + a + r * math.cos(t), c[1] + r * math.sin(t)))
    for k in range(n + 1): t = math.pi / 2 + math.pi * k / n; P.append((c[0] - a + r * math.cos(t), c[1] + r * math.sin(t)))
    return P[::-1]


def _rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1 + 0.0003, z1), (x0, z1 + 0.0003)]


def _slab(bm, y_top, t, poly, holes=()):
    """Горизонтальная плита: контур (x, z), верх на y_top, толщина t вниз."""
    HF._prism_uv(bm, (0, y_top, 0), X, Z, -Y, poly, t, holes)


def build_pan(coll, M):
    HW._fig(FIG)
    new = lambda tag, bm, mat="steel", smooth=True: HF._obj(coll, M, tag, bm, mat, RHO, smooth)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    cut = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b)))(bmesh.new())
    add = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b, "UNION")))(bmesh.new())
    D = lambda t, o: os.environ.get("GT_DBG") and print("PAN", t, len(o.data.vertices), round(HB._vol(o), 5))
    hl = lambda L, r: [_circ(p, r) for p in L]
    # прокладка 6215-21-5811 (блок — плита)
    bm = bmesh.new(); _slab(bm, Y0, 0.001, _rect(PX0, PX1, -PZ, PZ), [_rect(-0.690, 0.585, -0.215, 0.215)[::-1]] + hl(B9 + B7, 0.0056))
    g5 = new("pan_gasket_upper", bm, "rubber", False); D("g5", g5)
    ob("pan_gasket_upper", "6215-21-5811", g5, HB._vol(g5) * 1200)
    # плита 6215-21-5121
    bm = bmesh.new(); _slab(bm, Y_G5, Y_G5 - Y_PL, _rect(PX0, PX1, -PZ, PZ), hl(B9 + B7 + B7_BAR + B10, 0.0055) + [_obround(c, 0.240, 0.120) for c in WINDOWS]
                            + [_circ(c, 0.018, 20) for c in ((-0.165, -0.130), (0.165, -0.130))])
    pl = new("pan_under_plate", bm, "steel", False); D("plate", pl)
    ob("pan_under_plate", "6215-21-5121", pl)
    # прокладка 6215-21-5820 (плита — поддон)
    bm = bmesh.new(); _slab(bm, Y_PL, 0.001, _rect(-FX, FX, -FZ, FZ), [_rect(-WX + T, WX - T, -WZ + T, WZ - T)[::-1]] + hl(B9, 0.0056))
    g6 = new("pan_gasket_lower", bm, "rubber", False); D("g6", g6)
    ob("pan_gasket_lower", "6215-21-5820", g6, HB._vol(g6) * 1200)
    # планки 6215-21-5130 / -5140 в вырезе картера шестерён
    for pn, z0, z1 in BARS:
        bm = bmesh.new(); _slab(bm, Y_G5 + BAR_H, BAR_H, _rect(BAR_X[0], BAR_X[1], z0, z1), hl([p for p in B7_BAR if z0 < p[1] < z1], 0.0052))
        ob("pan_bar", pn, new("pan_bar", bm, "steel", False))
    # поддон 6215-21-5210
    bm = bmesh.new(); HF._prism_uv(bm, (0, 0, -WZ), X, Y, Z, HF._ccw(PROF), 2 * WZ)
    pan = new("pan", bm, "steel", False); D("body", pan)
    def weld(b):                                            # фланец, бобышки пробок, площадка клапана
        HF._box(b, -FX, FX, Y_FL, Y_G6, -FZ, FZ)
        for y, z in PLUGS_END: HB._solid_cyl(b, (WX - 0.002, y, z), X, 0.024, 0.014, 24)
        for x, y in PLUGS_SIDE: HB._solid_cyl(b, (x, y, -WZ + 0.002), -Z, 0.024, 0.014, 24)
        HF._prism_uv(b, (VALVE[0], VALVE[1], -WZ + 0.002), X, Y, -Z, _obround((0, 0), 0.100, 0.050)[::-1], 0.014)
    add(pan, weld); D("weld", pan)
    cut(pan, lambda b: HF._prism_uv(b, (0, 0, -WZ + T), X, Y, Z, HF._ccw(PROF_IN), 2 * (WZ - T))); D("cavity", pan)
    add(pan, lambda b: HF._tube(b, (0.500, Y_FL - 0.008, WZ - T - 0.012), -Y, 0.010, 0.013, 0.270, 20)); D("tube", pan)     # направляющая труба щупа
    holes = [(Vector((x, Y_G6, z)), -Y, 0.0055, 0.0085) for x, z in B9]
    holes += [(Vector((WX + 0.012, y, z)), -X, 0.0105, 0.020) for y, z in PLUGS_END]
    holes += [(Vector((x, y, -WZ - 0.012)), Z, 0.0105, 0.020) for x, y in PLUGS_SIDE]
    holes += [(Vector((WX, COVER[0], COVER[1] + d)), -X, 0.0052, 0.008) for d in (-0.030, 0.030)] + [(Vector((WX, COVER[0], COVER[1])), -X, 0.0075, 0.008)]
    vz = -WZ - 0.012
    holes += [(Vector((VALVE[0], VALVE[1], vz)), Z, 0.0110, 0.020), (Vector((VALVE[0], VALVE[1], vz)), Z, 0.0178, 0.0032)]
    holes += [(Vector((VALVE[0] + d, VALVE[1], vz)), Z, 0.0052, 0.013) for d in (-0.035, 0.035)]
    holes += [(Vector((VALVE[0] + 0.019, VALVE[1] + 0.017, vz)), Z, 0.0026, 0.0072)]
    HF._drill(pan, holes[:-5]); HF._drill(pan, holes[-5:-4] + holes[-3:]); HF._drill(pan, holes[-4:-3]); D("holes", pan)
    ob("pan", "6215-21-5210", pan)
    # крепёж
    for x, z in B9:
        bm = bmesh.new(); HF._bolt(bm, (x, Y_FL, z), -Y, 0.010, 0.035)
        ob("pan_bolt", "01010-81035", new("pan_bolt", bm))
    for x, z in B7 + B7_BAR:
        bm = bmesh.new(); HF._tube(bm, (x, Y_PL, z), -Y, 0.0053, 0.0100, 0.002, 16)
        ob("pan_plate_washer", "01643-31032", new("pan_plate_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (x, Y_PL - 0.002, z), -Y, 0.010, 0.025)
        ob("pan_plate_bolt", "01010-81025", new("pan_plate_bolt", bm))
    for x, z in B10:
        bm = bmesh.new(); HF._rev(bm, (x, Y_PL, z), -Y, [(HF.TINY, 0), (0.011, 0), (0.011, 0.002), (HF.TINY, 0.002)], 20); HF._bolt(bm, (x, Y_PL - 0.0015, z), -Y, 0.010, 0.0215)
        ob("pan_flange_bolt", "01435-01020", new("pan_flange_bolt", bm))
    # пробки 02720-41616
    plug = lambda b, p, a: HF._rev(b, Vector(p), a, [(HF.TINY, -0.016), (0.0104, -0.016), (0.0104, 0.0), (0.0150, 0.0), (0.0150, 0.010), (HF.TINY, 0.010)], 6)
    for y, z in PLUGS_END:
        bm = bmesh.new(); plug(bm, (WX + 0.012, y, z), X); ob("pan_plug", "02720-41616", new("pan_plug", bm))
    for x, y in PLUGS_SIDE:
        bm = bmesh.new(); plug(bm, (x, y, -WZ - 0.012), -Z); ob("pan_plug", "02720-41616", new("pan_plug", bm))
    # крышка 6215-21-5160 + 2 болта 01010-81025 + 2 шайбы
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw([(COVER[1] - 0.045, COVER[0] - 0.018), (COVER[1] + 0.045, COVER[0] - 0.0183), (COVER[1] + 0.0453, COVER[0] + 0.018), (COVER[1] - 0.045, COVER[0] + 0.0183)]),
                               WX, WX + 0.004, [[(COVER[1] + d + q[0], COVER[0] + q[1]) for q in _circ((0, 0), 0.0055)] for d in (-0.030, 0.030)])
    ob("pan_cover", "6215-21-5160", new("pan_cover", bm, "steel", False))
    for d in (-0.030, 0.030):
        bm = bmesh.new(); HF._tube(bm, (WX + 0.004, COVER[0], COVER[1] + d), X, 0.0053, 0.0100, 0.002, 16)
        ob("pan_cover_washer", "01643-31032", new("pan_cover_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (WX + 0.006, COVER[0], COVER[1] + d), X, 0.010, 0.025)
        ob("pan_cover_bolt", "01010-81025", new("pan_cover_bolt", bm))
    # клапан слива 6693-22-5600
    V = lambda dz, dx=0.0, dy=0.0: Vector((VALVE[0] + dx, VALVE[1] + dy, vz - dz))
    bm = bmesh.new(); HF._prism_uv(bm, V(0.0), X, Y, -Z, _obround((0, 0), 0.100, 0.050)[::-1], 0.012,
                                   [_circ((0, 0), 0.0090, 20)[::-1]] + [_circ((d, 0), 0.0055)[::-1] for d in (-0.035, 0.035)])
    body = new("pan_valve_body", bm, "steel", False)
    add(body, lambda b: HF._rev(b, V(0.0115), -Z, [(0.0092, 0), (0.0160, 0), (0.0160, 0.030), (0.0122, 0.030), (0.0122, 0.018), (0.0092, 0.018)], 24))
    HF._drill(body, [(V(-0.0001, 0.019, 0.017), -Z, 0.0026, 0.0072)])
    ob("pan_valve_body", "(без номера) Body", body)
    bm = bmesh.new(); HF._rev(bm, V(-0.030), -Z, [(HF.TINY, 0), (0.0060, 0), (0.0088, 0.004), (0.0088, 0.058), (HF.TINY, 0.058)], 20)
    ob("pan_valve", "6693-22-5620", new("pan_valve", bm), None)
    bm = bmesh.new(); HF._rev(bm, V(0.0415), -Z, [(HF.TINY, -0.011), (0.0120, -0.011), (0.0120, 0.0), (0.0165, 0.0), (0.0165, 0.009), (HF.TINY, 0.009)], 6)
    ob("pan_valve_plug", "07040-02412", new("pan_valve_plug", bm))
    bm = bmesh.new(); HF._cyl(bm, V(-0.007, 0.019, 0.017), -Z, 0.0025, 0.014, 10)
    ob("pan_valve_pin", "04020-00514", new("pan_valve_pin", bm))
    bm = bmesh.new(); HF._oring(bm, V(-0.0015), -Z, 0.0286, 0.0015)
    ob("pan_valve_oring", "07000-73028", new("pan_valve_oring", bm, "rubber"), 0.002)
    for d in (-0.035, 0.035):
        bm = bmesh.new(); HF._tube(bm, V(0.012, d), -Z, 0.0053, 0.0100, 0.002, 16)
        ob("pan_valve_washer", "01643-31032", new("pan_valve_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, V(0.014, d), -Z, 0.010, 0.025)
        ob("pan_valve_bolt", "01010-81025", new("pan_valve_bolt", bm))
    return coll
