"""Головки цилиндров и крышки головок двигателя SAA12V140E-3 — каталог A1010-001001A «Cylinder Head» (рисунок 0)
и A1110-001001 «Cylinder Head Cover» (рисунок 1). 12 отдельных головок (по одной на цилиндр).

На головку (рис. 0): головка (1), сёдла-вставки впуск 6216-11-1330 ×2 (2) и выпуск 6217-11-1321 ×2 (3), направляющие
клапанов 6266-16-1440 ×4 (4), трубка 6210-11-1150 (5) с O-ring 07000-73025 (6), заглушки 6162-13-1150 ×13 (7), пробка
07043-70108 (8), пробки 708-21-12541 ×2 (9), направляющие траверс 6210-11-1140 ×2 (10), пружины наружная 6210-41-4430
и внутренняя 6210-41-4440 ×4 (11, 12), тарелки верхние 6210-41-4510 ×4 (13), клапаны выпуск 6215-41-4220 ×2 (14) и впуск
6217-41-4110 ×2 (15), опоры пружин 6217-41-4531 ×4 (16), колпачки 6217-41-4540 ×4 (17), сухари 6136-41-4520 ×8 (18),
прокладка 6210-17-1814 (19), кольца масляные 6210-11-1820/-1831/-1840 (20–22), водяные 6210-11-1962 ×1, -1952 ×4,
-1940 ×4 (23–25), болты 6217-11-1610 ×3 (26) и 6217-11-1620 ×3 (27), шайбы 01643-51645 ×6 (28), болт 01438-01020 (29),
траверсы 6210-41-5620 ×2 (30) с винтом 6210-41-5641 (31) и контргайкой 6162-43-5630 (32).
Крышка (рис. 1): крышка 6217-11-8110, прокладка 6217-11-8830, болты 01435-00855 — 32 на двигатель: у каждой крышки три
ушка, четыре места из 36 заняты длинными болтами кронштейнов других рисунков (на рис. 1 показаны штриховой линией).

Построено по рисункам: 4 клапана вокруг центрального колодца форсунки (впускные и выпускные), впускное окно прямоугольное СНАРУЖИ ряда со сдвигом к торцу (как на рис. 0 и у коллектора A1210),
выпускное — круглое со стороны развала; два колодца штанг толкателей снаружи (распредвал в блоке с наружной стороны ряда);
клапаны с сёдлами, направляющими, колпачками, двумя пружинами, тарелками и сухарями; траверса на паре клапанов
на направляющем штифте, с регулировочным винтом и контргайкой; камера клапанного механизма закрыта крышкой на прокладке.
Головки левого ряда развёрнуты на 180° (одна деталь на оба ряда).

[М] масса головки в сборе 30 кг (мануал, стр. 1666): масса отливки = 30 кг − детали сборки 6266-11-1100 (поз. 2–9).
ОЦЕНКА (размеров в источниках нет): высота головки 120, клапаны Ø45/41, подъём не моделируется, болты М16, места болтов,
заглушек, колец и трубки — по рисунку качественно. Каналы впуска/выпуска внутри головки не моделируются (глухие окна).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlib  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG_HEAD, FIG_COVER = "A1010-001001A", "A1110-001001"
RHO_ST, RHO_CI, RHO_RB, RHO_AL = 7850.0, 7200.0, 1150.0, 2700.0
HEAD_ASSY_MASS = 30.0
G = 0.0012                           # толщина прокладки головки
H = 0.120                            # высота головки
HT = G + H                           # верхняя плоскость головки
HX, HZ = 0.0945, HB.BANK_W / 2       # полудлина и полуширина головки
VALVES = [("ex", -0.030, -0.032), ("ex", 0.030, -0.032), ("in", -0.030, 0.032), ("in", 0.030, 0.032)]   # выпуск — к развалу (окно на −HZ, рис. A1510), впуск — снаружи (рис. A1310)
VDIM = {"in": (0.021, 0.0225, 0.0255), "ex": (0.019, 0.0205, 0.0235)}      # канал, тарелка, вставка (радиусы)
R_STEM, Y_TIP = 0.0045, 0.180
Y_GUIDE0, Y_GUIDE1 = 0.056, 0.140
Y_RET = 0.164                        # низ верхней тарелки пружины
PUSH = HB.PUSH                                     # колодцы штанг (hd785 A2411)
R_PUSH = 0.0085
EX_X, EX_Y, EX_R = 0.045, 0.067, 0.020   # окно ближе к середине: резьбы болтов коллектора (≈35 мм) обходят заглушку 6162-13-1150 верха (ОЦЕНКА)
EX_FL = (0.0365, 0.0525)                                  # полуразмеры площадки под фланец коллектора 73×105 (docs/measure/exhaust_end_6215-11-5111.md)
EX_WIN = (0.0265, 0.0305, 0.015)                          # окно фланца коллектора и прокладки 53×61, R15 (та же таблица); в головке окно круглое Ø40 (рис. A1010)
EX_BOLTS = [(EX_X + sx * 0.0221, EX_Y + sy * 0.04075) for sx in (-1, 1) for sy in (-1, 1)]   # 4 резьбы М10 болтов 01020-11095: шаг 44,2×81,5 по фланцу коллектора (рис. A1010 размеров не даёт)
IN_X0, IN_X1, IN_Y0, IN_Y1 = 0.015, 0.075, 0.038, 0.092
IN_FL = (-0.004, 0.0935, 0.022, 0.106)                  # фланец впускного окна (x0, x1, y0, y1) под прокладку 6210-11-4811
IN_BOLTS = [(0.006, 0.030), (0.084, 0.030), (0.006, 0.100), (0.084, 0.100)]   # 4 болта М10 коллектора на окно (рис. A1310)
IN_OUT = 0.028                                           # вылет впускного патрубка за наружную грань головки (рис. A1010: коробчатый патрубок в углу)
Z_INF = HB.BANK_W / 2 + IN_OUT                           # привалочная плоскость впускного фланца — снаружи ряда (рис. A1310: коллекторы снаружи)
SMALL_BOLT = (0.050, -0.100)
RIM = (-0.066, 0.066, -0.078, HZ)    # камера клапанного механизма: x0, x1, z0, z1 (наружный контур бурта)
RIM_T, RIM_H = 0.007, 0.012
COVER_EARS = [(0.076, 0.0), (-0.076, 0.0), (-0.030, -0.088)]
Y_COVER_TOP = 0.262
PLUGS_END = [(sx * HX, 0.060, z) for sx in (1, -1) for z in (-0.035, 0.0, 0.035)]
PLUGS_OUT = [(-0.072, 0.030), (-0.072, 0.058)]
PLUGS_IN = [(-0.035, 0.060), (-0.070, 0.060)]
PLUGS_TOP = [(-0.083, -0.100), (-0.050, -0.098), (0.083, -0.100)]
GROM_W4a = [(0.046, 0.100), (-0.086, 0.020), (0.045, -0.090), (-0.045, -0.090)]
GROM_W4b = [(0.084, 0.052), (-0.084, 0.052), (0.084, -0.052), (-0.084, -0.052)]
GROM = ([("grommet_water", "6210-11-1962", (0.030, -0.104))] + [("grommet_water", "6210-11-1952", q) for q in GROM_W4a]
        + [("grommet_water", "6210-11-1940", q) for q in GROM_W4b]
        + [("grommet_oil", "6210-11-1820", (-0.030, -0.104)), ("grommet_oil", "6210-11-1831", (0.066, 0.101)), ("grommet_oil", "6210-11-1840", (-0.066, 0.101))])
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
_C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def _rrect(x0, x1, z0, z1, r, n=5):
    """Скруглённый прямоугольник в плоскости (u = z, v = x), против часовой стрелки для оси +y."""
    out = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x1 - r, z0 + r, 90), (x0 + r, z0 + r, 180), (x0 + r, z1 - r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cz + r * math.cos(a), cx + r * math.sin(a)))
    return out


Y_LOW, Z_STEP, X_STEP = G + 0.106, -0.086, -0.016      # ступень над впускным патрубком (рис. A1010: патрубок ниже верхней плоскости)


def yt(x, z):
    """Высота верхней плоскости головки в точке (x, z)."""
    return HT


def _rim(t=0.0):
    """Фигурный контур бурта клапанной камеры (рис. A1110: волнистый, с выемками под болты головки и ушки крышки); t — отступ внутрь."""
    half = [(0.046, RIM[2]), (0.0632, RIM[2] + 0.012), (0.0640, -0.052), (0.0880, -0.044), (0.0886, -0.016), (0.0648, -0.010), (0.0652, 0.010),
            (0.0874, 0.016), (0.0868, 0.044), (0.0660, 0.052), (0.0666, RIM[3] - 0.012), (0.052, RIM[3])]
    pts = half + [(-x * 1.004, z) for x, z in half[::-1]]
    P = HF._ccw([(z, x) for x, z in pts]); n = len(P); out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = P[i - 1], P[i], P[(i + 1) % n]
        d1 = Vector((bx - ax, by - ay)).normalized(); d2 = Vector((cx - bx, cy - by)).normalized()
        n1 = Vector((-d1.y, d1.x)); n2 = Vector((-d2.y, d2.x)); m = (n1 + n2).normalized()
        k = t / max(m.dot(n1), 0.35)
        out.append((bx + m.x * k, by + m.y * k))
    return out


def _circ(x, z, r, n=20):
    """Отверстие (по часовой) в плоскости (u = z, v = x)."""
    return [(z + r * math.cos(2 * math.pi * k / n), x + r * math.sin(2 * math.pi * k / n)) for k in range(n)][::-1]


def _plate(bm, poly, y0, y1, holes=()):
    HF._prism_uv(bm, (0, y0, 0), Z, X, Y, poly, y1 - y0, holes)


def _loft(bm, pa, ya, pb, yb):
    """Усечённая «пирамида» между двумя контурами с одинаковым числом точек (плоскость u = z, v = x)."""
    n = len(pa)
    va = [bm.verts.new(HF._bl((x, ya, z))) for z, x in pa]; vb = [bm.verts.new(HF._bl((x, yb, z))) for z, x in pb]
    for i in range(n):
        bm.faces.new((va[i], va[(i + 1) % n], vb[(i + 1) % n])); bm.faces.new((va[i], vb[(i + 1) % n], vb[i]))
    from mathutils.geometry import tessellate_polygon
    for vs, poly in ((va, pa), (vb, pb)):                # вогнутые торцы — корректная тесселяция
        for t in tessellate_polygon([[Vector((u, v, 0.0)) for u, v in poly]]):
            bm.faces.new([vs[k] for k in t])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _new(coll, M, tag, bm, mat="steel", rho=RHO_ST, smooth=True):
    return HF._obj(coll, M, tag, bm, mat, rho, smooth)


def _cut(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm)


def _add(o, fn):
    bm = bmesh.new(); fn(bm); HB._boolean(o, bm, "UNION")


def _vcyl(bm, x, z, y0, y1, r, seg=20):
    HB._solid_cyl(bm, (x, y0, z), Y, r, y1 - y0, seg)


def _hexnut(bm, base, a, ri, af, h):
    HF._rev(bm, base, a, [(ri, 0), (af / math.sqrt(3), 0), (af / math.sqrt(3), h), (ri, h)], 6)


def _templates(coll, M):
    T = []                                              # (объект, номер, рисунок)
    add = lambda o, pn, fig=FIG_HEAD: T.append((o, pn, fig))
    # ---------- отливка головки
    out = HF._ccw(_rrect(-HX, HX, -HZ, HZ, 0.010, 2))
    bm = bmesh.new(); _plate(bm, out, G, HT)
    head = _new(coll, M, "head_body", bm, "steel", RHO_CI, False)
    rim_o = _rim()
    rim_i = _rim(RIM_T)[::-1]
    def bosses(b):
        _plate(b, rim_o, HT - 0.001, HT + RIM_H, [rim_i])                                   # бурт камеры клапанного механизма
        HF._box(b, IN_FL[0], IN_FL[1], IN_FL[2], IN_FL[3], HZ - 0.005, Z_INF)             # впускной патрубок: ниже верхней плоскости, снаружи ряда, рядом с колодцами штанг
        HF._box(b, EX_X - EX_FL[0], EX_X + EX_FL[0], EX_Y - EX_FL[1], EX_Y + EX_FL[1], -HZ - 0.010, -HZ + 0.005)           # фланец выпускного окна — со стороны развала
    _add(head, bosses)
    def through(b):                                     # вертикальные сквозные: болты, колодцы форсунки и штанг, клапаны
        for lx, lz in HB.HEAD_BOLTS:
            _vcyl(b, lx, lz, 0.0, HT + 0.02, 0.0088)
        _vcyl(b, 0, 0, 0.0, HT + 0.02, 0.012, 24)
        for lx, lz in PUSH:
            _vcyl(b, lx, lz, 0.0, HT + 0.02, R_PUSH)
        for kind, vx, vz in VALVES:
            rp, rv, ro = VDIM[kind]
            HF._rev(b, (vx, G - 0.002, vz), Y, [(HF.TINY, 0), (ro + 0.0001, 0), (ro + 0.0001, 0.010), (rp, 0.010), (rp, 0.042), (0.0081, 0.052),
                                                 (0.0081, H + 0.02), (HF.TINY, H + 0.02)], 32)
    _cut(head, through)
    def side(b):                                        # окна и отверстия на боковых гранях
        HF._box(b, IN_X0, IN_X1, IN_Y0, IN_Y1, HZ - 0.002, Z_INF + 0.02)
        HB._solid_cyl(b, (EX_X, EX_Y, -HZ - 0.02), Z, EX_R, 0.048, 32)                     # выпускное окно — круглое Ø40 (рис. A1010)
        for px, py, pz in PLUGS_END:
            HB._solid_cyl(b, (px + (0.002 if px > 0 else -0.002), py, pz), -X if px > 0 else X, 0.0111, 0.014, 20)
        for px, py in PLUGS_OUT:
            HB._solid_cyl(b, (px, py, HZ + 0.002), -Z, 0.0111, 0.014, 20)
        for px, py in PLUGS_IN:
            HB._solid_cyl(b, (px, py, -HZ - 0.002), Z, 0.0111, 0.014, 20)
        HB._solid_cyl(b, (0.087, 0.030, -HZ - 0.002), Z, 0.0050, 0.014, 12)                  # пробка 07043-70108
        HB._solid_cyl(b, (-0.084, 0.088, HZ + 0.002), -Z, 0.0061, 0.014, 12)                 # пробки 708-21-12541
        HB._solid_cyl(b, (-0.035, 0.095, -HZ - 0.002), Z, 0.0061, 0.014, 12)
        import hd785_fuel_hp as HFU                         # туннель бокового штуцера форсунки и резьба болта прижима (рис. A1010, A4210)
        for p_, a_, r_, L_ in HFU.head_cuts():
            HB._solid_cyl(b, p_, a_, r_, L_, 24)
    _cut(head, side)
    def cored(b):                                       # литые круглые окна на торцах и отверстия фланца впуска (рис. A1010)
        for sx in (1, -1):
            for pz in (-0.075, 0.075):
                HB._solid_cyl(b, (sx * (HX + 0.002), 0.036, pz), (-sx, 0, 0), 0.019, 0.005, 28)
        for fx, fy in EX_BOLTS:                         # резьба М10 под болты выпускного коллектора
            HB._solid_cyl(b, (fx, fy, -HZ - 0.012), Z, 0.0052, 0.040, 12)   # ввёртывание ≈17 мм: болт 95 − проставка 58 − фланец 18,5 − прокладка 1,5 (ОЦЕНКА по проставке); сверление 28 мм
        for fx, fy in IN_BOLTS:                         # резьба М10 под болты впускного коллектора
            HB._solid_cyl(b, (fx, fy, Z_INF + 0.002), -Z, 0.0052, 0.018, 12)
    _cut(head, cored)
    def blind(b):                                       # глухие сверху и снизу
        for px, pz in PLUGS_TOP:
            _vcyl(b, px, pz, yt(px, pz) - 0.012, yt(px, pz) + 0.002, 0.0111)
        _vcyl(b, SMALL_BOLT[0], SMALL_BOLT[1], yt(*SMALL_BOLT) - 0.016, yt(*SMALL_BOLT) + 0.002, 0.0051, 12)
        for ex, ez in COVER_EARS:
            _vcyl(b, ex, ez, HT - 0.022, HT + 0.002, 0.0041, 12)
        for vz in (-0.032, 0.032):
            _vcyl(b, 0, vz, HT - 0.020, HT + 0.002, 0.0050, 12)                              # под штифты траверс
        for lx, lz in HB.HEAD_DOWELS:
            _vcyl(b, lx, lz, G - 0.002, G + 0.0105, 0.0041, 12)
        _vcyl(b, HB.HEAD_PIPE[0], HB.HEAD_PIPE[1], G - 0.002, G + 0.0200, 0.0152, 24)
    _cut(head, blind)
    import hd785_valvetrain as HV
    _cut(head, lambda b: [_vcyl(b, hx, hz, HT - dep, HT + 0.002, r, 12) for hx, hz, r, dep in HV.head_holes()])   # стойки коромысел
    _cut(head, lambda b: HF._tube(b, (HB.HEAD_PIPE[0], G + 0.0085, HB.HEAD_PIPE[1]), Y, 0.0150, 0.0178, 0.0030, 24))     # канавка O-ring трубки
    add(head, "(без номера) Head")
    # ---------- клапаны и их детали
    for kind, vx, vz in VALVES:
        rp, rv, ro = VDIM[kind]
        P = lambda y: (vx, y, vz)
        bm = bmesh.new(); HF._rev(bm, P(G), Y, [(rv + 0.0003, 0), (ro, 0), (ro, 0.008), (rp, 0.008), (rp, 0.0052), (rv + 0.0003, 0.0052)], 32)
        add(_new(coll, M, "valve_insert", bm), "6216-11-1330" if kind == "in" else "6217-11-1321")
        tip = Y_TIP - G
        bm = bmesh.new(); HF._rev(bm, P(G), Y, [(HF.TINY, 0.0008), (rv, 0.0008), (rv, 0.0046), (rp - 0.001, 0.0050), (R_STEM, 0.030), (R_STEM, tip - 0.001),
                                                 (R_STEM - 0.001, tip), (HF.TINY, tip)], 32)
        add(_new(coll, M, "valve", bm), "6217-41-4110" if kind == "in" else "6215-41-4220"); T[-1][0]["mv"] = kind
        bm = bmesh.new(); HF._tube(bm, P(Y_GUIDE0), Y, R_STEM + 0.0002, 0.0080, Y_GUIDE1 - Y_GUIDE0, 20)
        add(_new(coll, M, "valve_guide", bm), "6266-16-1440")
        bm = bmesh.new(); HF._rev(bm, P(HT), Y, [(0.0083, 0), (0.0205, 0), (0.0205, 0.002), (0.0083, 0.002)], 32)
        add(_new(coll, M, "spring_seat_lower", bm), "6217-41-4531")
        bm = bmesh.new(); HF._rev(bm, P(Y_GUIDE1 - 0.010), Y, [(0.0082, 0), (0.0105, 0), (0.0105, 0.014), (R_STEM + 0.0002, 0.014), (R_STEM + 0.0002, 0.0102), (0.0082, 0.0102)], 20)
        add(_new(coll, M, "stem_seal", bm, "rubber", RHO_RB), "6217-41-4540")
        for R, wire, turns, pn, tag in ((0.0175, 0.0019, 5.5, "6210-41-4430", "valve_spring_outer"), (0.0125, 0.0014, 7.5, "6210-41-4440", "valve_spring_inner")):
            y0, y1 = HT + 0.002 + wire + 0.0002, Y_RET - wire - 0.0002
            n = int(turns * 20)
            pts = [(vx + R * math.cos(2 * math.pi * k / 20), y0 + (y1 - y0) * k / n, vz + R * math.sin(2 * math.pi * k / 20)) for k in range(n + 1)]
            o = mlib.tube(coll, tag, pts, wire, M["steel"], seg=8)
            o["mass"] = float(HB._vol(o) * RHO_ST); add(o, pn); o["spr"] = kind
        bm = bmesh.new(); HF._rev(bm, P(Y_RET), Y, [(0.0062, 0), (0.0205, 0), (0.0205, 0.003), (0.0100, 0.003), (0.0100, 0.007), (0.0062, 0.007)], 32)
        add(_new(coll, M, "spring_seat_upper", bm), "6210-41-4510"); T[-1][0]["mv"] = kind
        for s in (0, 1):                                # сухари: два полукольца вокруг стержня
            bm = bmesh.new()
            n = 10
            ring = []
            for k in range(n + 1):
                a = math.pi * s + 0.12 + (math.pi - 0.24) * k / n
                c_, s_ = math.cos(a), math.sin(a)
                ring.append([bm.verts.new(HF._bl(Vector((vx + r * c_, y, vz + r * s_)))) for r, y in ((R_STEM + 0.0001, Y_RET), (0.0061, Y_RET), (0.0061, Y_RET + 0.008), (R_STEM + 0.0001, Y_RET + 0.008))])
            for k in range(n):
                for q in range(4):
                    bm.faces.new((ring[k][q], ring[k][(q + 1) % 4], ring[k + 1][(q + 1) % 4], ring[k + 1][q]))
            bm.faces.new(ring[0][::-1]); bm.faces.new(ring[-1])
            add(_new(coll, M, "valve_cotter", bm), "6136-41-4520"); T[-1][0]["mv"] = kind
    # ---------- траверсы: штифт-направляющая, траверса, винт, контргайка
    for vz in (-0.032, 0.032):
        bm = bmesh.new(); HF._cyl(bm, (0, HT - 0.0198, vz), Y, 0.0049, 0.1655 - HT + 0.0198, 16)
        add(_new(coll, M, "guide_crosshead", bm), "6210-11-1140")
        bm = bmesh.new(); HF._box(bm, -0.038, 0.038, Y_TIP, Y_TIP + 0.010, vz - 0.008, vz + 0.008)
        ch = _new(coll, M, "crosshead", bm, smooth=False)
        _add(ch, lambda b: HB._solid_cyl(b, (0, 0.158, vz), Y, 0.009, Y_TIP - 0.158 + 0.001, 20))
        _cut(ch, lambda b: (HB._solid_cyl(b, (0, 0.156, vz), Y, 0.0052, 0.0215, 16), HB._solid_cyl(b, (0.030, Y_TIP - 0.002, vz), Y, 0.0041, 0.02, 12)))
        ch["mass"] = float(HB._vol(ch) * RHO_ST); add(ch, "6210-41-5620"); ch["mv"] = "ex" if vz < 0 else "in"
        bm = bmesh.new(); HF._cyl(bm, (0.030, Y_TIP, vz), Y, 0.0040, 0.019, 12)
        add(_new(coll, M, "crosshead_screw", bm), "6210-41-5641"); T[-1][0]["mv"] = "ex" if vz < 0 else "in"
        bm = bmesh.new(); _hexnut(bm, (0.030, Y_TIP + 0.010, vz), Y, 0.0040, 0.012, 0.006)
        add(_new(coll, M, "crosshead_nut", bm), "6162-43-5630"); T[-1][0]["mv"] = "ex" if vz < 0 else "in"
    # ---------- заглушки, пробки, трубка с кольцом
    cup = lambda b, p, a, r: HF._rev(b, Vector(p) - Vector(a) * 0.011, a, [(HF.TINY, 0), (r, 0), (r, 0.010), (r - 0.002, 0.010), (r - 0.002, 0.002), (HF.TINY, 0.002)], 20)
    for px, py, pz in PLUGS_END:
        bm = bmesh.new(); cup(bm, (px, py, pz), X if px > 0 else -X, 0.0109); add(_new(coll, M, "plug_expansion", bm), "6162-13-1150")
    for px, py in PLUGS_OUT:
        bm = bmesh.new(); cup(bm, (px, py, HZ), Z, 0.0109); add(_new(coll, M, "plug_expansion", bm), "6162-13-1150")
    for px, py in PLUGS_IN:
        bm = bmesh.new(); cup(bm, (px, py, -HZ), -Z, 0.0109); add(_new(coll, M, "plug_expansion", bm), "6162-13-1150")
    for px, pz in PLUGS_TOP:
        bm = bmesh.new(); cup(bm, (px, yt(px, pz), pz), Y, 0.0109); add(_new(coll, M, "plug_expansion", bm), "6162-13-1150")
    def plug(p, a, r, pn, tag):
        bm = bmesh.new(); HF._cyl(bm, Vector(p) - Vector(a) * 0.0118, a, r, 0.0118, 12)
        HF._rev(bm, p, a, [(HF.TINY, 0), (r * 1.5, 0), (r * 1.5, 0.005), (HF.TINY, 0.005)], 6)
        add(_new(coll, M, tag, bm), pn)
    plug((0.087, 0.030, -HZ), -Z, 0.0049, "07043-70108", "plug_taper")
    plug((-0.084, 0.088, HZ), Z, 0.0060, "708-21-12541", "plug_stocking")
    plug((-0.035, 0.095, -HZ), -Z, 0.0060, "708-21-12541", "plug_stocking")
    px, pz = HB.HEAD_PIPE
    bm = bmesh.new(); HF._tube(bm, (px, -0.0200, pz), Y, 0.0120, 0.0150, 0.0395, 24); add(_new(coll, M, "pipe", bm), "6210-11-1150")
    bm = bmesh.new(); HF._oring(bm, (px, G + 0.0100, pz), Y, 0.0301, 0.00125); add(_new(coll, M, "pipe_oring", bm, "rubber", RHO_RB), "07000-73025")
    # ---------- прокладка головки с кольцами
    holes = [_circ(0, 0, 0.074, 48)] + [_circ(lx, lz, 0.0095) for lx, lz in HB.HEAD_BOLTS] + [_circ(lx, lz, 0.0046, 12) for lx, lz in HB.HEAD_DOWELS]
    holes += [_circ(lx, lz, R_PUSH + 0.001) for lx, lz in PUSH] + [_circ(px, pz, 0.0156)] + [_circ(q[0], q[1], 0.0072, 12) for _, _, q in GROM]
    bm = bmesh.new(); _plate(bm, out, 0.0, G, holes)
    add(_new(coll, M, "gasket_head", bm, "steel_light", RHO_ST, False), "6210-17-1814")
    for tag, pn, (gx, gz) in GROM:
        bm = bmesh.new(); HF._tube(bm, (gx, 0.0, gz), Y, 0.0040, 0.0070, G, 16); add(_new(coll, M, tag, bm, "rubber", RHO_RB), pn)
    # ---------- болты головки, шайбы, малый болт
    for k, (lx, lz) in enumerate(HB.HEAD_BOLTS):
        bm = bmesh.new(); HF._rev(bm, (lx, yt(lx, lz), lz), Y, [(0.0085, 0), (0.013, 0), (0.013, 0.004), (0.0085, 0.004)], 20)
        add(_new(coll, M, "head_washer", bm), "01643-51645")
        L = 0.004 + yt(lx, lz) + (0.040 if k < 3 else 0.030)
        bm = bmesh.new(); HF._bolt(bm, (lx, yt(lx, lz) + 0.004, lz), Y, 0.016, L)
        add(_new(coll, M, "head_bolt", bm), "6217-11-1610" if k < 3 else "6217-11-1620")
    bm = bmesh.new(); HF._bolt(bm, (SMALL_BOLT[0], yt(*SMALL_BOLT), SMALL_BOLT[1]), Y, 0.010, 0.015); add(_new(coll, M, "head_bolt_small", bm), "01438-01020")
    # ---------- крышка, прокладка крышки, болты
    bm = bmesh.new(); _plate(bm, rim_o, HT + RIM_H, HT + RIM_H + 0.002, [rim_i])
    add(_new(coll, M, "cover_gasket", bm, "rubber", RHO_RB, False), "6217-11-8830", FIG_COVER)
    yc0 = HT + RIM_H + 0.002
    bm = bmesh.new(); _plate(bm, rim_o, yc0, 0.2565)            # стенки крышки до верха камеры (сплошной колпак, без щели)
    cov = _new(coll, M, "head_cover", bm, "steel_light", RHO_AL, False)
    _add(cov, lambda b: _loft(b, _rim(0.0004), 0.2560, _rim(0.006), Y_COVER_TOP + 0.002))   # плавный скос верхней кромки (рис. A1110), без ступеней
    def ear_add(b):                                     # ушки: стойка на плоскости головки снаружи бурта + перемычка к стенке крышки
        for ex, ez in COVER_EARS:
            _vcyl(b, ex, ez, HT, HT + 0.035, 0.008, 16)
    _add(cov, ear_add)
    def web_add(b):
        for ex, ez in COVER_EARS:
            if abs(ex) > 0.06:
                HF._box(b, min(ex, ex * 0.84), max(ex, ex * 0.84), yc0, HT + 0.035, ez - 0.006, ez + 0.006)
            else:
                HF._box(b, ex - 0.006, ex + 0.006, yc0, HT + 0.035, ez, ez + 0.012)
    _add(cov, web_add)
    cav = _rim(0.004)
    _cut(cov, lambda b: _plate(b, cav, yc0 - 0.01, 0.246))
    _cut(cov, lambda b: [_vcyl(b, ex, ez, HT - 0.01, HT + 0.05, 0.0045, 12) for ex, ez in COVER_EARS])
    cov["mass"] = float(HB._vol(cov) * RHO_AL); add(cov, "6217-11-8110", FIG_COVER)
    ears = []
    for ex, ez in COVER_EARS:
        bm = bmesh.new(); HF._bolt(bm, (ex, HT + 0.035, ez), Y, 0.008, 0.055)
        ears.append(_new(coll, M, "cover_bolt", bm))
    return T, ears


def head_matrix(sgn, i):
    """Матрица «местные оси головки → двигатель» (в осях Blender)."""
    c = HB.bank_pt(sgn, HB.L_DECK, 0.0, HB.bank_x(i, sgn))
    m = Matrix.Translation(c) @ Matrix.Rotation(sgn * HB.ALPHA, 4, 'X')
    if sgn < 0:
        m = m @ Matrix.Rotation(math.pi, 4, 'Y')
    return _C @ m @ _C.inverted()


# четыре места болтов крышек заняты длинными болтами кронштейнов (рис. 1, штриховые) — третье ушко у этих головок, ОЦЕНКА
EAR_TAKEN = {(1, 1), (1, 4), (-1, 1), (-1, 4)}


def build_heads(coll, M, lifts=None):
    tmp = bpy.data.collections.new("_head_tmp"); bpy.context.scene.collection.children.link(tmp)
    T, ears = _templates(tmp, M)
    # масса отливки: сборка 6266-11-1100 = 30 кг [М] минус вставки, направляющие, трубка, заглушки и пробки
    sub = sum(float(o["mass"]) for o, pn, fig in T if pn.split("-")[0] in ("6216", "6217", "6266", "6162", "07043", "708") and fig == FIG_HEAD
              and o.name.split(".")[0] in ("valve_insert", "valve_guide", "plug_expansion", "plug_taper", "plug_stocking")) + sum(
              float(o["mass"]) for o, pn, fig in T if o.name.split(".")[0] in ("pipe", "pipe_oring"))
    for sgn in (1, -1):
        for i in range(HB.NBANK):
            m = head_matrix(sgn, i)
            for t, pn, fig in T:
                o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = m
                if lifts and "mv" in t.keys():          # ход клапана: клапан, тарелка, сухари, траверса опускаются
                    o.matrix_world = m @ Matrix.Translation((0, 0, -lifts[(sgn, i, t["mv"])]))
                elif lifts and "spr" in t.keys():       # пружина сжимается от нижней тарелки
                    y0 = HT + 0.002; f = 1.0 - lifts[(sgn, i, t["spr"])] / (Y_RET - y0)
                    o.matrix_world = m @ Matrix.Translation((0, 0, y0)) @ Matrix.Diagonal((1, 1, f, 1)) @ Matrix.Translation((0, 0, -y0))
                tag = t.name.split(".")[0]
                HW._fig(fig)
                HW._mark(o, tag, pn, (HEAD_ASSY_MASS - sub) if tag == "head_body" else float(t["mass"]))
            HW._fig(FIG_COVER)
            for k, t in enumerate(ears):
                if k == 2 and (sgn, i) in EAR_TAKEN:
                    continue
                o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = m
                HW._mark(o, "cover_bolt", "01435-00855", float(t["mass"]))
    for t in [q[0] for q in T] + ears:
        bpy.data.objects.remove(t, do_unlink=True)
    bpy.data.collections.remove(tmp)
    return coll
