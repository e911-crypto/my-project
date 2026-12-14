"""Головка блока цилиндров двигателя KOMATSU SAA12V140E-3 (HD785-7): 12 головок в сборе и крышки головок.

Состав и количество на машину — каталог LinkOne, рисунки A1010-001001A (головка, 49 строк) и A1110-001001 (крышка,
4 строки) [К]. Диаметр × ход 140 × 165 мм, 12 цилиндров, V-образный — мануал стр. 81 (спецификация) [М].
Масса головки в сборе 30 кг — мануал стр. 1666 [М]: тело головки подбирается так, чтобы сумма по головке была 30 кг.

ОЦЕНКИ (источники не дали значения, см. узел engine_head.json):
  V_DEG    — угол между рядами 60° (не подтверждён: в мануале и каталоге угла нет);
  PITCH    — шаг цилиндров вдоль оси коленвала 0,170 м;
  L_DECK   — расстояние от оси коленвала до плоскости головки 0,750 м;
  размеры головки и расположение клапанов, пружин, болтов, пробок и крышки.
Альтернативные (ремонтные) позиции в модель не входят — перечислены в skip узла.
Внутренние детали головки (клапаны, направляющие, седла) касаются сплошного тела головки: пересечения видны
в отчёте скрипта проверки, а не скрыты.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix  # noqa: E402
from mlib import *  # noqa: F401,F403,E402
import hd785_wheel as HW  # noqa: E402

V_DEG = 60.0
PITCH = 0.170
L_DECK = 0.750
HEAD_L, HEAD_W, HEAD_H = 0.170, 0.240, 0.230        # ОЦЕНКА: длина вдоль коленвала, ширина, высота головки
HEAD_MASS = 30.0                                     # кг, мануал стр. 1666
RHO_ST, RHO_RB = 7850.0, 1150.0
NHEAD_BANK = 6                                       # головок на ряд; 2 ряда = 12
VALVE_XZ = {"intake": [(-0.035, -0.05), (0.035, -0.05)], "exhaust": [(-0.035, 0.05), (0.035, 0.05)]}
BOLTS = [(-0.06, -0.095), (0.0, -0.105), (0.06, -0.095), (-0.06, 0.095), (0.0, 0.105), (0.06, 0.095), (0.0, 0.0)]
COVER_BOLTS_3 = [(-0.06, 0.0), (0.06, 0.0), (0.0, 0.085)]    # крышка: 3 болта (8 крышек)
COVER_BOLTS_2 = [(-0.06, 0.0), (0.06, 0.0)]                  # крышка: 2 болта (4 крышки) — 8·3 + 4·2 = 32
FIG_HEAD, FIG_COVER = "A1010-001001A", "A1110-001001"


def _cyl_mass(r, h, rho=RHO_ST):
    return math.pi * r * r * h * rho


def _ring_mass(R, r, rho=RHO_ST):
    return 2 * math.pi * math.pi * R * r * r * rho


def _box_mass(sx, sy, sz, rho=RHO_ST):
    return sx * sy * sz * rho


def _ring_tube(coll, tag, pn, R, r, xc, y, zc, mat, rho=RHO_ST):
    """Кольцо (тор) в горизонтальной плоскости — седло, вставка, уплотнение; масса тора."""
    pts = [(xc + R * math.cos(2 * math.pi * k / 16), y, zc + R * math.sin(2 * math.pi * k / 16)) for k in range(17)]
    obj = tube(coll, tag, pts, r, mat, seg=6)
    HW._mark(obj, tag, pn, _ring_mass(R, r, rho))
    return obj


def _spring(coll, tag, pn, R, wire, xc, y0, zc, mat, turns=5, pitch=0.0055):
    """Пружина клапана — спираль (труба по винтовой линии); масса = длина провода × сечение × плотность."""
    pts = []
    for k in range(turns * 16 + 1):
        t = 2 * math.pi * k / 16
        pts.append((xc + R * math.cos(t), y0 + pitch * k / 16, zc + R * math.sin(t)))
    obj = tube(coll, tag, pts, wire, mat, seg=6)
    L_wire = turns * math.sqrt((2 * math.pi * R) ** 2 + pitch ** 2)
    HW._mark(obj, tag, pn, math.pi * wire * wire * L_wire * RHO_ST)
    return obj, math.pi * wire * wire * L_wire * RHO_ST


def _build_head_local(coll, M):
    """Одна головка в локальных координатах: основание на плоскости блока (y = 0), ось цилиндра — Godot Y.
    Возвращает (объекты, масса прочего — для калибровки тела головки под 30 кг, объекты крышки)."""
    ST, RB = M["steel"], M["rubber"]
    made, others = [], 0.0
    HW._fig(FIG_HEAD)

    # клапаны: 2 впускных и 2 выпускных; стержень + тарелка — одна позиция каталога на клапан
    for kind, pn in (("intake", "6217-41-4110"), ("exhaust", "6215-41-4220")):
        for x, z in VALVE_XZ[kind]:
            stem = cyl(coll, "valve", 0.0075, 0.32, (x, 0.14, z), ST, 'y', 12, 0.0)
            disk = cyl(coll, "valve", 0.024, 0.004, (x, -0.002, z), ST, 'y', 16, 0.0)
            o = join(coll, "valve", [stem, disk])
            m = _cyl_mass(0.0075, 0.32) + _cyl_mass(0.024, 0.004)
            HW._mark(o, "valve", pn, m); others += m; made.append(o)

    # пружины клапанов: внутренняя 6210-41-4440 и наружная 6210-41-4430 — по одной на клапан
    for kind in ("intake", "exhaust"):
        for x, z in VALVE_XZ[kind]:
            for R, wire, pn in ((0.012, 0.0013, "6210-41-4440"), (0.018, 0.0016, "6210-41-4430")):
                o, m = _spring(coll, "valve_spring", pn, R, wire, x, 0.232, z, ST)
                others += m; made.append(o)

    # вставки клапанов (впуск 6216-11-1330, выпуск 6217-11-1321), нижнее и верхнее седло пружины, уплотнение стержня
    for kind, pn in (("intake", "6216-11-1330"), ("exhaust", "6217-11-1321")):
        for x, z in VALVE_XZ[kind]:
            o = _ring_tube(coll, "valve_insert", pn, 0.0225, 0.003, x, 0.003, z, ST)
            others += _ring_mass(0.0225, 0.003); made.append(o)
    for kind in ("intake", "exhaust"):
        for x, z in VALVE_XZ[kind]:
            o = _ring_tube(coll, "spring_seat", "6217-41-4531", 0.0175, 0.002, x, 0.226, z, ST)
            others += _ring_mass(0.0175, 0.002); made.append(o)
            o = _ring_tube(coll, "spring_seat", "6210-41-4510", 0.0175, 0.002, x, 0.282, z, ST)
            others += _ring_mass(0.0175, 0.002); made.append(o)
            o = _ring_tube(coll, "stem_seal", "6217-41-4540", 0.0095, 0.002, x, 0.035, z, RB, RHO_RB)
            others += _ring_mass(0.0095, 0.002, RHO_RB); made.append(o)

    # направляющие клапанов (4): корпус с отверстием под стержень — масса с вычетом стержня
    for kind in ("intake", "exhaust"):
        for x, z in VALVE_XZ[kind]:
            m = _cyl_mass(0.0115, 0.10) - _cyl_mass(0.0075, 0.10)
            o = cyl(coll, "valve_guide", 0.0115, 0.10, (x, 0.04, z), ST, 'y', 16, 0.0)
            HW._mark(o, "valve_guide", "6266-16-1440", m); others += m; made.append(o)

    # сухари (8): по два на клапан у верхнего торца стержня
    for kind in ("intake", "exhaust"):
        for x, z in VALVE_XZ[kind]:
            for dx in (-0.005, 0.005):
                o = cyl(coll, "cotter", 0.003, 0.006, (x + dx, 0.305, z), ST, 'y', 10, 0.0)
                HW._mark(o, "cotter", "6136-41-4520", _cyl_mass(0.003, 0.006)); others += _cyl_mass(0.003, 0.006); made.append(o)

    # траверсы клапанов (2 шт.): направляющая, траверса, винт, контргайка — по одной на каждую из двух позиций
    for z in (-0.05, 0.05):
        o = cyl(coll, "guide_crosshead", 0.010, 0.02, (-0.09, 0.240, z), ST, 'y', 12, 0.0)
        HW._mark(o, "guide_crosshead", "6210-11-1140", _cyl_mass(0.010, 0.02)); others += _cyl_mass(0.010, 0.02); made.append(o)
        o = box(coll, "crosshead", (0.05, 0.012, 0.02), (0.0, 0.318, z), ST, bevel=0.002)
        m = _box_mass(0.05, 0.012, 0.02); HW._mark(o, "crosshead", "6210-41-5620", m); others += m; made.append(o)
        o = cyl(coll, "screw", 0.004, 0.0085, (0.0, 0.3283, z), ST, 'y', 10, 0.0)
        HW._mark(o, "screw", "6210-41-5641", _cyl_mass(0.004, 0.0085)); others += _cyl_mass(0.004, 0.0085); made.append(o)
        o = cyl(coll, "lock_nut", 0.007, 0.006, (0.0, 0.3305, z), ST, 'y', 6, 0.0)
        m = _cyl_mass(0.007, 0.006); HW._mark(o, "lock_nut", "6162-43-5630", m); others += m; made.append(o)

    # пробки расширения (13): 8 на грани +Z, 4 на грани −Z, 1 на грани +X; конусная пробка, 2 пробки-заглушки, трубка
    pos_z_plus = [(x, y) for y in (0.05, 0.10, 0.15, 0.20) for x in (-0.05, 0.05)]           # 8 позиций
    pos_z_minus = [(-0.05, 0.05), (0.05, 0.05), (-0.05, 0.20), (0.05, 0.20)]                  # 4 позиции
    for x, y in pos_z_plus:
        o = cyl(coll, "plug_expansion", 0.012, 0.010, (x, y, 0.125), ST, 'z', 12, 0.0)
        HW._mark(o, "plug_expansion", "6162-13-1150", _cyl_mass(0.012, 0.010)); others += _cyl_mass(0.012, 0.010); made.append(o)
    for x, y in pos_z_minus:
        o = cyl(coll, "plug_expansion", 0.012, 0.010, (x, y, -0.125), ST, 'z', 12, 0.0)
        HW._mark(o, "plug_expansion", "6162-13-1150", _cyl_mass(0.012, 0.010)); others += _cyl_mass(0.012, 0.010); made.append(o)
    o = cyl(coll, "plug_expansion", 0.012, 0.010, (0.090, 0.12, 0.0), ST, 'x', 12, 0.0)
    HW._mark(o, "plug_expansion", "6162-13-1150", _cyl_mass(0.012, 0.010)); others += _cyl_mass(0.012, 0.010); made.append(o)
    o = cyl(coll, "plug_taper", 0.010, 0.012, (-0.091, 0.12, 0.0), ST, 'x', 12, 0.0)
    HW._mark(o, "plug_taper", "07043-70108", _cyl_mass(0.010, 0.012)); others += _cyl_mass(0.010, 0.012); made.append(o)
    for y in (0.05, 0.20):
        o = cyl(coll, "plug_stocking", 0.008, 0.010, (-0.090, y, 0.0), ST, 'x', 10, 0.0)
        HW._mark(o, "plug_stocking", "708-21-12541", _cyl_mass(0.008, 0.010)); others += _cyl_mass(0.008, 0.010); made.append(o)
    m = math.pi * 0.008 ** 2 * 0.14 * RHO_ST
    o = tube(coll, "pipe", [(-0.07, 0.08, 0.14), (0.07, 0.08, 0.14)], 0.008, ST, seg=8)
    HW._mark(o, "pipe", "6210-11-1150", m); others += m; made.append(o)
    o = _ring_tube(coll, "pipe_oring", "07000-73025", 0.009, 0.0016, 0.07, 0.08, 0.14, RB, RHO_RB)
    others += _ring_mass(0.009, 0.0016, RHO_RB); made.append(o)

    # болты головки (7): 3 + 3 + 1 (поз. 6–8 рисунка мануала DAD00043); шайбы — 6 (01643-51645); без стержней в теле
    for i, (x, z) in enumerate(BOLTS):
        pn = "6217-11-1610" if i < 3 else ("6217-11-1620" if i < 6 else "01438-01020")
        if i < 6:
            o = cyl(coll, "washer", 0.0105, 0.003, (x, 0.2315, z), ST, 'y', 16, 0.0)
            HW._mark(o, "washer", "01643-51645", _cyl_mass(0.0105, 0.003)); others += _cyl_mass(0.0105, 0.003); made.append(o)
        o = cyl(coll, "bolt", 0.0085, 0.010, (x, 0.2385, z), ST, 'y', 6, 0.0)
        HW._mark(o, "bolt", pn, _cyl_mass(0.0085, 0.010)); others += _cyl_mass(0.0085, 0.010); made.append(o)

    # прокладка головка–блок (6210-17-1814): рамка на нижней плоскости головки, 2 мм, каучук
    frame_low = [((0.160, 0.002, 0.008), (0.0, -0.001, 0.104)), ((0.160, 0.002, 0.008), (0.0, -0.001, -0.104)),
                 ((0.008, 0.002, 0.200), (0.076, -0.001, 0.0)), ((0.008, 0.002, 0.200), (-0.076, -0.001, 0.0))]
    fm = sum(_box_mass(*s, rho=RHO_RB) for s, _ in frame_low)
    fparts = [box(coll, "gasket_head", s, p, RB, bevel=0.0005) for s, p in frame_low]
    fg = join(coll, "gasket_head", fparts)
    HW._mark(fg, "gasket_head", "6210-17-1814", fm); others += fm; made.append(fg)
    # уплотнения блока: 9 водяных на нижней плоскости (сетка 3×3, не на клапанах и не на рамке прокладки)
    grid = [(x, z) for z in (-0.085, 0.0, 0.085) for x in (-0.06, 0.0, 0.06)]
    water_pn = ["6210-11-1962"] + ["6210-11-1952"] * 4 + ["6210-11-1940"] * 4
    for (x, z), pn in zip(grid, water_pn):
        m = _cyl_mass(0.010, 0.006, RHO_RB)
        o = cyl(coll, "grommet_water", 0.010, 0.006, (x, -0.003, z), RB, 'y', 12, 0.0)
        HW._mark(o, "grommet_water", pn, m); others += m; made.append(o)
    # уплотнения масляные (3): на боковых гранях головки, по одному каждого номера
    for (x, y, z), axis, pn in (((0.087, 0.05, 0.07), 'x', "6210-11-1820"), ((0.087, 0.16, -0.07), 'x', "6210-11-1831"),
                                ((-0.087, 0.16, 0.07), 'x', "6210-11-1840")):
        m = _cyl_mass(0.010, 0.008, RHO_RB)
        o = cyl(coll, "grommet_oil", 0.010, 0.008, (x, y, z), RB, axis, 12, 0.0)
        HW._mark(o, "grommet_oil", pn, m); others += m; made.append(o)

    # прокладка головки (6217-11-8830) — рамка по периметру (не на болтах); высота 3 мм
    HW._fig(FIG_COVER)
    cover_parts = []
    frame = [((0.160, 0.003, 0.008), (0.0, 0.2315, 0.104)), ((0.160, 0.003, 0.008), (0.0, 0.2315, -0.104)),
             ((0.008, 0.003, 0.200), (0.076, 0.2315, 0.0)), ((0.008, 0.003, 0.200), (-0.076, 0.2315, 0.0))]
    gm = sum(_box_mass(*s) for s, _ in frame)
    gasket_parts = [box(coll, "gasket", s, p, RB, bevel=0.0005) for s, p in frame]
    g = join(coll, "gasket", gasket_parts)
    HW._mark(g, "gasket", "6217-11-8830", gm * RHO_RB / RHO_ST)
    cover_parts.append(g)

    # крышка головки (6217-11-8110): стенки и верх, высота 0,10 м над прокладкой; сверху — 2 или 3 болта
    walls = [((0.006, 0.100, 0.228), (0.081, 0.2815, 0.0)), ((0.006, 0.100, 0.228), (-0.081, 0.2815, 0.0)),
             ((0.168, 0.100, 0.006), (0.0, 0.2815, 0.114)), ((0.168, 0.100, 0.006), (0.0, 0.2815, -0.114)),
             ((0.168, 0.006, 0.228), (0.0, 0.3345, 0.0))]   # длина 0,168: сверху без щелей (шаг цилиндров 0,170)
    cm = sum(_box_mass(*s) for s, _ in walls)
    cover_objs = [box(coll, "cover", s, p, ST, bevel=0.002) for s, p in walls]
    c = join(coll, "cover", cover_objs)
    HW._mark(c, "cover", "6217-11-8110", cm)
    cover_parts.append(c)
    HW._fig(FIG_HEAD)
    return made, others, cover_parts


def _cover_bolts(coll, M, idx):
    """Болты крышки (01435-00855): 3 на крышку у первых 8, 2 — у остальных 4 (распределение — оценка)."""
    HW._fig(FIG_COVER)
    out = []
    pts = COVER_BOLTS_3 if idx < 8 else COVER_BOLTS_2
    for x, z in pts:
        o = cyl(coll, "cover_bolt", 0.0085, 0.010, (x, 0.3385 + 0.005, z), M["steel"], 'y', 6, 0.0)
        HW._mark(o, "cover_bolt", "01435-00855", _cyl_mass(0.0085, 0.010, ) * 0.83)
        out.append(o)
    HW._fig(FIG_HEAD)
    return out


def _head_body(coll, M):
    """Корпус головки по рисунку 0 (A1010-001001A): ступенчатый контур — нижняя часть полной ширины, верхняя уже
    и короче; боковые приливы на обеих длинных гранях; прямоугольное окно на торце со стороны коленвала.
    Размеры — ОЦЕНКА по рисунку (масштаб: диаметр расточки 0,140 м); ось цилиндра — Godot Y, основание y = 0."""
    ST = M["steel"]
    H1 = 0.14                                                  # высота нижней (полной) части
    low = box(coll, "head_body", (HEAD_L, H1, HEAD_W), (0.0, H1 / 2, 0.0), ST, bevel=0.006)
    up = box(coll, "head_body", (HEAD_L * 0.85, HEAD_H - H1, HEAD_W * 0.80), (0.0, H1 + (HEAD_H - H1) / 2, 0.0), ST, bevel=0.006)
    bosses = []
    for sz in (-1, 1):
        for sx in (-1, 1):
            bosses.append(box(coll, "head_body", (0.036, 0.070, 0.022), (sx * 0.040, 0.085, sz * (HEAD_W / 2 + 0.008)), ST, bevel=0.002))
    body = join(coll, "head_body", [low, up] + bosses)
    win = box(coll, "head_window", (0.030, 0.050, 0.070), (HEAD_L / 2, 0.075, 0.0), ST, bevel=0.0)
    cut(body, win)
    return body


def build_engine_heads(coll, M):
    """Все 12 головок (два ряда по 6), каждая переносится в своё место на блоке. Крышки — с болтами."""
    alpha = math.radians(V_DEG / 2.0)
    idx = 0
    for sgn in (1, -1):
        for i in range(NHEAD_BANK):
            x = (i - (NHEAD_BANK - 1) / 2.0) * PITCH
            made, others, cover_parts = _build_head_local(coll, M)
            HW._fig(FIG_HEAD)
            body = _head_body(coll, M)
            # калибровка: головка в сборе (корпус + крышка + мелочь) = 30 кг (мануал, стр. 1666)
            cover_m = sum(float(o.get("mass", 0.0)) for o in cover_parts)
            HW._mark(body, "head_body", "(без номера) Head", max(HEAD_MASS - others - cover_m, 1.0))
            made.append(body)
            bolts = _cover_bolts(coll, M, idx)
            all_objs = made + cover_parts + bolts
            Rr = Matrix.Rotation(sgn * alpha, 4, 'X')
            T = Matrix.Translation(B(x, L_DECK * math.cos(alpha), sgn * L_DECK * math.sin(alpha)))
            for o in all_objs:
                o.matrix_world = T @ Rr @ o.matrix_world
            idx += 1
    return coll
