"""Поддон SAA12V140E-3 (HD785-7) — каталог A2110-009001 «Engine Oil Pan» (рис. 43).

Сверху вниз под нижней плоскостью блока: прокладка 6215-21-5811, плита 6215-21-5121 (с окнами слива), прокладка 6215-21-5820,
поддон 6215-21-5210. Сторона глубокой части (18.12.2026, было: «сзади, по планкам 3, 4» — ошибка оценки): по рис. 53 (A2110-009004)
маслозаборник идёт к насосу со стороны глубокой части, по рис. 43 с этой стороны поддон, прокладка 6 и плита 2 заподлицо, а насос
6219-51-1000 по рис. 66 стоит на переднем торце блока и висит ниже его низа — значит глубокая часть спереди и охватывает насос.
Длина поддона по прокладке 6 — 0,68 длины плиты 2 (рис. 43: 460 / 675 пкс по длинной кромке), плита — от передней крышки до заднего
торца блока; за поддоном плита сплошная, на ней планки 6215-21-5130 (1) и 6215-21-5140 (2) с резьбой под болты 7 (место — ОЦЕНКА:
рис. 43 даёт ≈ 0,7 длины плиты от глубокого конца, между крышками коренных №5 и №6).
Болты: 01010-81035 ×40 (фланец поддона → блок), 01010-81025 ×26 с шайбами 01643-31032 (плита → блок и планки),
01435-01020 ×2 (плита → перегородки блока). Пробки 02720-41616 ×4, крышка 6215-21-5160 с 2 болтами и шайбами,
клапан слива 6693-22-5600 (корпус, клапан 6693-22-5620, пробка 07040-02412, штифт 04020-00514, кольцо 07000-73028, 2 болта, 2 шайбы).
22.12.2026: ширина, глубина, места пробок и клапана слива — по мануалу стр. 328 (виды двигателя C4H15020) и рис. 43, таблица docs/measure/eng_pan_A2110.md.
Место крышки 6215-21-5160 — ОЦЕНКА.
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
PX0, PX1, PZ = -0.746, HB.X_HALF, HB.Z_RAIL         # плита: от передней крышки до заднего торца блока
FX0, FX1, FZ = PX0, PX0 + 0.68 * (PX1 - PX0), PZ     # фланец поддона: спереди заподлицо с плитой, длина 0,68 плиты (рис. 43)
WX0, WX1, WZ, T = -0.717, FX1 - 0.012, 0.204, 0.006     # стенки поддона (передняя — перед насосом и за кронштейном 561-01-81211)
Y_DEEP, Y_SH, Y_END = -0.724, Y_FL - 0.246, Y_FL - 0.030     # дно; перелом; задний край под фланцем (было: дно −0,515)
X_D1, X_S0 = -0.176, -0.099                      # конец глубокой части, начало мелкой (рис. 43: скос в задней трети)
PROF = [(WX0, Y_FL + 0.003), (WX0, Y_DEEP), (X_D1, Y_DEEP - 0.0003), (X_S0, Y_SH), (WX1, Y_END), (WX1, Y_FL + 0.0033)]
PROF_IN = [(WX0 + T, Y0 + 0.02), (WX0 + T, Y_DEEP + T), (X_D1 - 0.0050, Y_DEEP + T - 0.0003), (X_S0 - 0.0045, Y_SH + T * 1.3), (WX1 - T, Y_END + T * 1.3), (WX1 - T, Y0 + 0.0203)]
_NS = 16
B9 = ([(FX0 + 0.0215 + (FX1 - FX0 - 0.043) * k / (_NS - 1), s * (FZ - 0.0145)) for s in (1, -1) for k in range(_NS)]
      + [(FX0 + 0.0175, sz * z) for sz in (1, -1) for z in (0.140, 0.180)]
      + [(FX1 - 0.0175, sz * z) for sz in (1, -1) for z in (0.120, 0.165)])     # задний торец фланца — под картером
# коленвала: болты в резьбу плиты 5121 (в блоке там нет металла), z 0,205 — в проёме прокладки 5811 с зазором 5 мм (ОЦЕНКА)
OPEN5811 = (-0.690, 0.592, HB.Z_CAV - 0.002)                # проём прокладки 5811 под картером коленвала (x0, x1, полуширина)
_in_open = lambda x, z, r=0.0: OPEN5811[0] - r < x < OPEN5811[1] + r and abs(z) < OPEN5811[2] + r
B7 = [(FX1 + 0.020 + 0.048 * j, s * (PZ - 0.0145)) for s in (1, -1) for j in range(9)] + [(PX1 - 0.0175, s * z) for s in (1, -1) for z in (0.140, 0.180)]      # за поддоном: борта и задний край
BARS = [("6215-21-5130", -0.058, 0.058), ("6215-21-5140", -0.118, -0.062), ("6215-21-5140", 0.062, 0.118)]
BAR_X, BAR_H = (0.261, 0.309), 0.012           # между крышками №5 (до 0,211) и №6 (от 0,359), ОЦЕНКА
B7_BAR = [(0.285, z) for z in (-0.090, -0.035, 0.035, 0.090)]
B10 = [(-0.190, 0.160), (0.190, 0.160)]
WINDOWS = [(-0.500, 0.0), (-0.240, -0.020), (0.020, 0.0015)]   # 3-е окно на 1,5 мм в сторону: прямые кромки окон 1 и 3 не на одной линии (EXACT, ОЦЕНКА)
# стр. 328: по два гнезда на КАЖДОЙ боковой стенке (на рис. 43 правые показаны штрихом, пробки разнесены вправо наружу); было: два на передней стенке, два на правой
PLUGS = [(s, -0.633, y) for s in (1, -1) for y in (-0.543, -0.657)]    # (борт, x, y)
COVER = (-0.300, 0.080)                                    # (y, z) на передней стенке, ниже кронштейна 561-01-81211 (ОЦЕНКА высоты)
VALVE = (-0.330, -0.694)                                   # (x, y) на стенке L.H. (+z): рис. 43, стр. 328; было на правой
DIP = (-0.323, WZ - T - 0.012)                             # направляющая щупа (x, z)


def block_holes():
    """Резьбовые отверстия в нижней плоскости блока: (точка, радиус, глубина), ось вверх."""
    out = [(Vector((x, Y0, z)), 0.0052, 0.020) for x, z in B9 + B7]
    return out + [(Vector((x, Y0, z)), 0.0052, 0.014) for x, z in B10]


def _circ(c, r, n=12, ph=0.0):
    # ph — поворот многоугольника: у соседних отверстий разный, чтобы их вершины не лежали на одной прямой (EXACT-булево
    # выбрасывает вырожденные треугольники вдоль такой прямой — открытые рёбра у прокладки 5811 и плиты 5121)
    return [(c[0] + r * math.cos(2 * math.pi * k / n + ph), c[1] - r * math.sin(2 * math.pi * k / n + ph)) for k in range(n)]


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


def _tri(bm):
    """Плиты с отверстиями — треугольниками до булевых вырезов огибающей насоса (иначе EXACT оставляет открытые рёбра у отверстий)."""
    bmesh.ops.triangulate(bm, faces=list(bm.faces)); return bm


def build_pan(coll, M):
    HW._fig(FIG)
    new = lambda tag, bm, mat="steel", smooth=True: HF._obj(coll, M, tag, _tri(bm), mat, RHO, smooth)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    cut = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b)))(bmesh.new())
    add = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b, "UNION")))(bmesh.new())
    D = lambda t, o: os.environ.get("GT_DBG") and print("PAN", t, len(o.data.vertices), round(HB._vol(o), 5))
    hl = lambda L, r: [_circ(p, r, 12, 0.0917 * i) for i, p in enumerate(L)]
    # прокладка 6215-21-5811 (блок — плита)
    import hd785_oilpump as HOP                         # окно под маслонасос 6219-51-1000 и шестерню 5: вырез огибающей насоса (+3 мм)
    bm = bmesh.new(); _slab(bm, Y0, 0.001, _rect(PX0, PX1, -PZ, PZ), [_rect(OPEN5811[0], OPEN5811[1], -OPEN5811[2], OPEN5811[2])[::-1]]
                                  + hl([p for p in B9 + B7 if not _in_open(*p, 0.0066)], 0.0056))
    g5 = new("pan_gasket_upper", bm, "rubber", False); HB._boolean(g5, HOP.env_bm("outer", 3.0)); HB._boolean(g5, HOP.valve_env_bm(3.0)); D("g5", g5)
    ob("pan_gasket_upper", "6215-21-5811", g5, HB._vol(g5) * 1200)
    # плита 6215-21-5121
    bm = bmesh.new(); _slab(bm, Y_G5, Y_G5 - Y_PL, _rect(PX0, PX1, -PZ, PZ), hl(B9 + B7 + B7_BAR + B10, 0.0055) + [_obround(c, 0.240, 0.120) for c in WINDOWS]
                            + [_circ(c, 0.018, 20, ph) for c, ph in (((-0.165, -0.130), 0.05), ((0.165, -0.130), 0.13))])
    pl = new("pan_under_plate", bm, "steel", False); HB._boolean(pl, HOP.env_bm("outer", 3.0)); HB._boolean(pl, HOP.valve_env_bm(3.0)); D("plate", pl)
    ob("pan_under_plate", "6215-21-5121", pl)
    # прокладка 6215-21-5820 (плита — поддон)
    bm = bmesh.new(); _slab(bm, Y_PL, 0.001, _rect(FX0, FX1, -FZ, FZ), [_rect(WX0 + T, WX1 - T, -WZ + T, WZ - T)[::-1]] + hl(B9, 0.0056))
    g6 = new("pan_gasket_lower", bm, "rubber", False); D("g6", g6)
    ob("pan_gasket_lower", "6215-21-5820", g6, HB._vol(g6) * 1200)
    # планки 6215-21-5130 / -5140 на сплошной части плиты (резьба M10 под болты 7), место ОЦЕНКА
    for pn, z0, z1 in BARS:
        bm = bmesh.new(); _slab(bm, Y_G5 + BAR_H, BAR_H, _rect(BAR_X[0], BAR_X[1], z0, z1), hl([p for p in B7_BAR if z0 < p[1] < z1], 0.0052))
        ob("pan_bar", pn, new("pan_bar", bm, "steel", False))
    # поддон 6215-21-5210
    bm = bmesh.new(); HF._prism_uv(bm, (0, 0, -WZ), X, Y, Z, HF._ccw(PROF), 2 * WZ)
    pan = new("pan", bm, "steel", False); D("body", pan)
    def weld(b):                                            # фланец, бобышки пробок, площадка клапана
        HF._box(b, FX0, FX1, Y_FL, Y_G6, -FZ, FZ)
        for s, x, y in PLUGS: HB._solid_cyl(b, (x, y, s * (WZ - 0.002)), Z * s, 0.024, 0.020, 24)
        HF._prism_uv(b, (VALVE[0], VALVE[1], WZ - 0.002), X, Y, Z, _obround((0, 0), 0.100, 0.050)[::-1], 0.020)
    add(pan, weld); D("weld", pan)
    cut(pan, lambda b: HF._prism_uv(b, (0, 0, -WZ + T), X, Y, Z, HF._ccw(PROF_IN), 2 * (WZ - T))); D("cavity", pan)
    add(pan, lambda b: HF._tube(b, (DIP[0], Y_FL - 0.008, DIP[1]), -Y, 0.010, 0.013, 0.270, 20)); D("tube", pan)     # направляющая труба щупа
    holes = [(Vector((x, Y_G6, z)), -Y, 0.0055, 0.0085) for x, z in B9]
    holes += [(Vector((x, y, s * (WZ + 0.018))), -Z * s, 0.0105, 0.026) for s, x, y in PLUGS]
    holes += [(Vector((WX0, COVER[0], COVER[1] + d)), X, 0.0052, 0.008) for d in (-0.030, 0.030)] + [(Vector((WX0, COVER[0], COVER[1])), X, 0.0075, 0.008)]
    vz = WZ + 0.018
    holes += [(Vector((VALVE[0], VALVE[1], vz)), -Z, 0.0110, 0.026), (Vector((VALVE[0], VALVE[1], vz)), -Z, 0.0178, 0.0032)]
    holes += [(Vector((VALVE[0] + d, VALVE[1], vz)), -Z, 0.0052, 0.015) for d in (-0.035, 0.035)]
    holes += [(Vector((VALVE[0] + 0.019, VALVE[1] + 0.017, vz)), -Z, 0.0026, 0.0072)]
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
    for s, x, y in PLUGS:
        bm = bmesh.new(); plug(bm, (x, y, s * (WZ + 0.018)), Z * s); ob("pan_plug", "02720-41616", new("pan_plug", bm))
    # крышка 6215-21-5160 + 2 болта 01010-81025 + 2 шайбы
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw([(COVER[1] - 0.045, COVER[0] - 0.018), (COVER[1] + 0.045, COVER[0] - 0.0183), (COVER[1] + 0.0453, COVER[0] + 0.018), (COVER[1] - 0.045, COVER[0] + 0.0183)]),
                               WX0 - 0.004, WX0, [[(COVER[1] + d + q[0], COVER[0] + q[1]) for q in _circ((0, 0), 0.0055)] for d in (-0.030, 0.030)])
    ob("pan_cover", "6215-21-5160", new("pan_cover", bm, "steel", False))
    for d in (-0.030, 0.030):
        bm = bmesh.new(); HF._tube(bm, (WX0 - 0.004, COVER[0], COVER[1] + d), -X, 0.0053, 0.0100, 0.002, 16)
        ob("pan_cover_washer", "01643-31032", new("pan_cover_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (WX0 - 0.006, COVER[0], COVER[1] + d), -X, 0.010, 0.025)
        ob("pan_cover_bolt", "01010-81025", new("pan_cover_bolt", bm))
    # клапан слива 6693-22-5600
    V = lambda dz, dx=0.0, dy=0.0: Vector((VALVE[0] + dx, VALVE[1] + dy, vz + dz))
    bm = bmesh.new(); HF._prism_uv(bm, V(0.0), X, Y, Z, _obround((0, 0), 0.100, 0.050)[::-1], 0.012,
                                   [_circ((0, 0), 0.0090, 20)[::-1]] + [_circ((d, 0), 0.0055)[::-1] for d in (-0.035, 0.035)])
    body = new("pan_valve_body", bm, "steel", False)
    add(body, lambda b: HF._rev(b, V(0.0115), Z, [(0.0092, 0), (0.0160, 0), (0.0160, 0.030), (0.0122, 0.030), (0.0122, 0.018), (0.0092, 0.018)], 24))
    HF._drill(body, [(V(-0.0001, 0.019, 0.017), Z, 0.0026, 0.0072)])
    ob("pan_valve_body", "(без номера) Body", body)
    bm = bmesh.new(); HF._rev(bm, V(-0.030), Z, [(HF.TINY, 0), (0.0060, 0), (0.0088, 0.004), (0.0088, 0.058), (HF.TINY, 0.058)], 20)
    ob("pan_valve", "6693-22-5620", new("pan_valve", bm), None)
    bm = bmesh.new(); HF._rev(bm, V(0.0415), Z, [(HF.TINY, -0.011), (0.0120, -0.011), (0.0120, 0.0), (0.0165, 0.0), (0.0165, 0.009), (HF.TINY, 0.009)], 6)
    ob("pan_valve_plug", "07040-02412", new("pan_valve_plug", bm))
    bm = bmesh.new(); HF._cyl(bm, V(-0.007, 0.019, 0.017), Z, 0.0025, 0.014, 10)
    ob("pan_valve_pin", "04020-00514", new("pan_valve_pin", bm))
    bm = bmesh.new(); HF._oring(bm, V(-0.0015), Z, 0.0286, 0.0015)
    ob("pan_valve_oring", "07000-73028", new("pan_valve_oring", bm, "rubber"), 0.002)
    for d in (-0.035, 0.035):
        bm = bmesh.new(); HF._tube(bm, V(0.012, d), Z, 0.0053, 0.0100, 0.002, 16)
        ob("pan_valve_washer", "01643-31032", new("pan_valve_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, V(0.014, d), Z, 0.010, 0.025)
        ob("pan_valve_bolt", "01010-81025", new("pan_valve_bolt", bm))
    return coll
