"""Блок цилиндров двигателя KOMATSU SAA12V140E-3 (HD785-7): V-образный блок на 12 цилиндров с гильзами, крышками
коренных подшипников и мелкими деталями. Каталог LinkOne, рисунок A2010-001001 (Cylinder Block, 32 строки) [К].
Диаметр × ход 140 × 165 мм — мануал стр. 81 [М]. Блок — один на машину.

ОЦЕНКИ (нет данных в источниках, см. узел engine_block.json):
  V_DEG 60° (угол между рядами), PITCH 0,170 м, L_DECK 0,750 м — те же, что в hd785_engine.py;
  размеры блока (ширина ряда 0,30 м, низ ряда 0,20 м от оси коленвала), крышки коренных, мелкие детали.
Картер (масляный поддон) и крышки распредвала — отдельные рисунки, здесь не моделируются.
Ряды строятся в своих координатах и поворачиваются на ±V/2 вокруг оси коленвала; крышки коренных — общие,
в системе блока. Расточки вырезаются булевой операцией, гильзы — полые, сидят в расточках.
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
L_BOT = 0.300                        # низ ряда от оси коленвала (вдоль оси ряда), ОЦЕНКА: ниже ряды пересекаются
BANK_W = 0.30                        # ширина ряда блока, ОЦЕНКА
BORE_R = 0.070                       # радиус расточки: диаметр 140 мм [М]
LINER_OUT_R = BORE_R                 # гильза садится в расточку без зазора
LINER_IN_R = 0.063                   # внутренний радиус гильзы, ОЦЕНКА (толщина стенки 7 мм)
CAM_JOURNAL_R = 0.0255               # отверстие втулки распредвала: шейка 0,025 м + зазор 0,5 мм (ОЦЕНКА)
# 7 шеек распредвала — в промежутках между кулачковыми группами цилиндров (шаг 0,17 м), концы — у торцов (ОЦЕНКА)
CAM_JOURNAL_X = [-0.55, -0.34, -0.17, 0.0, 0.17, 0.34, 0.55]
RHO_CI, RHO_ST, RHO_RB = 7200.0, 7850.0, 1150.0
# доля металла в объёме картера (полости и рубашки охлаждения), ОЦЕНКА: подобрана так, чтобы построенный ДВС
# без навесного весил не больше 3400 кг (мануал, стр. 1687) при головках по 30 кг (стр. 1666)
BLOCK_FILL = 0.773
FIG = "A2010-001001"
NBANK = 6
ALPHA = math.radians(V_DEG / 2.0)
HEIGHT = L_DECK - L_BOT


def _cyl_m(r, h, rho=RHO_ST):
    return math.pi * r * r * h * rho


def _tube_m(ro, ri, h, rho=RHO_ST):
    return math.pi * (ro * ro - ri * ri) * h * rho


def _bank_box(coll, M):
    """Ряд блока: брус с 6 расточками (булев вырез) в своей системе (ось цилиндров — Godot Y, начало — ось коленвала)."""
    length = (NBANK - 1) * PITCH + 0.37      # торцы рядов = x ±0,61, как у картера и передней крышки (стык проверен)
    bank = box(coll, "cylinder_block", (length, HEIGHT, BANK_W), (0.0, L_BOT + HEIGHT / 2, 0.0), M["steel"], bevel=0.01)
    for i in range(NBANK):
        x = (i - (NBANK - 1) / 2.0) * PITCH
        bore = cyl(coll, "bore", BORE_R, HEIGHT, (x, L_BOT + 0.01 + HEIGHT / 2, 0.0), M["steel"], 'y', 32, 0.0)
        cut(bank, bore)                                  # cut() сам удаляет инструмент; дно расточки 1 см — опора
    return bank, length


SMALL_TAGS = {"camshaft_bushing", "plug_expansion", "plug", "o_ring", "pin_dowel", "metal_thrust_pin",
              "seal_crevice", "o_ring_center", "o_ring_lower"}


def _snap_small(coll, block):
    """Прикрепление мелких деталей: для каждой детали берётся ближайшая к блоку вершина; деталь сдвигается так,
    чтобы эта вершина касалась поверхности блока (зазор 0,3 мм) по направлению от поверхности к вершине."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    block.data.calc_loop_triangles()
    verts = [block.matrix_world @ v.co for v in block.data.vertices]
    tris = [tuple(t.vertices) for t in block.data.loop_triangles]
    tree = BVHTree.FromPolygons(verts, tris, all_triangles=True)
    snapped = 0
    for o in [x for x in coll.objects if x.type == 'MESH' and x.name.split('@')[0] in SMALL_TAGS]:
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        best = None
        for p_ in pts:
            loc, nrm, idx, d = tree.find_nearest(p_)
            if loc is not None and d is not None and (best is None or d < best[0]):
                best = (d, p_, loc, nrm)
        if best is None or best[0] > 0.2:
            continue
        d, v, loc, nrm = best
        n = v - loc
        n = n.normalized() if n.length > 1e-6 else nrm.normalized()
        target = loc + n * 0.0003
        o.matrix_world = Matrix.Translation(target - v) @ o.matrix_world
        snapped += 1
    return snapped


def _slot_list():
    """Места мелких деталей на двух боковых гранях ряда: (x, y, z-знак); по 33 места на грань."""
    out = []
    for zs in (1, -1):
        for y in (0.30, 0.45, 0.60):
            for k in range(11):
                out.append(((k - 5) * 0.11, y, zs))
    return out


def build_block(coll, M):
    ST, RB = M["steel"], M["rubber"]
    HW._fig(FIG)
    banks = []
    for sgn in (1, -1):
        bank, length = _bank_box(coll, M)
        rot = Matrix.Rotation(sgn * ALPHA, 4, 'X')
        bank.matrix_world = rot @ bank.matrix_world
        banks.append(bank)
        rot_parts = []
        # гильзы (6 на ряд, всего 12): полые
        for i in range(NBANK):
            x = (i - (NBANK - 1) / 2.0) * PITCH
            lh = HEIGHT - 0.01
            lc = L_BOT + 0.01 + lh / 2
            o = cyl(coll, "liner", LINER_OUT_R, lh, (x, lc, 0.0), ST, 'y', 32, 0.0)
            inner = cyl(coll, "liner_bore", LINER_IN_R, lh + 0.02, (x, lc, 0.0), ST, 'y', 32, 0.0)
            cut(o, inner)
            HW._mark(o, "liner", "6211-22-2220", _tube_m(LINER_OUT_R, LINER_IN_R, lh))
            rot_parts.append(o)
        # форсунки охлаждения поршней (6 на ряд, всего 12) с болтами 01437-01025 и шайбами 01643-51032
        for i in range(NBANK):
            x = (i - (NBANK - 1) / 2.0) * PITCH
            o = cyl(coll, "nozzle", 0.008, 0.06, (x, L_BOT + 0.01 + 0.03, 0.0), ST, 'y', 12, 0.0)
            HW._mark(o, "nozzle", "6219-21-1950", _cyl_m(0.008, 0.06)); rot_parts.append(o)
            o = cyl(coll, "nozzle_washer", 0.0105, 0.002, (x, L_BOT - 0.001, 0.0), ST, 'y', 16, 0.0)
            HW._mark(o, "nozzle_washer", "01643-51032", _cyl_m(0.0105, 0.002)); rot_parts.append(o)
            o = cyl(coll, "nozzle_bolt", 0.0085, 0.010, (x, L_BOT - 0.007, 0.0), ST, 'y', 6, 0.0)
            HW._mark(o, "nozzle_bolt", "01437-01025", _cyl_m(0.0085, 0.010) * 0.83); rot_parts.append(o)
        # мелкие детали на боковых гранях ряда: распределяются между рядами (нечётное — в ряд A)
        slots = _slot_list()
        share = {"A": sgn > 0}
        items = [
            ("camshaft_bushing", "6210-21-1491", 14, 0.034, 0.020, ST, RHO_ST),
            ("plug_expansion", "6210-81-9210", 12, 0.012, 0.010, ST, RHO_ST),
            ("plug", "6215-81-9510", 18, 0.010, 0.010, ST, RHO_ST),
            ("o_ring", "6215-81-9710", 18, 0.0105, 0.002, RB, RHO_RB),
            ("plug", "07046-44016", 2, 0.009, 0.010, ST, RHO_ST),
            ("plug", "07046-42010", 1, 0.009, 0.010, ST, RHO_ST),
            ("plug", "07046-42516", 2, 0.009, 0.010, ST, RHO_ST),
            ("pin_dowel", "04020-00820", 24, 0.0045, 0.010, ST, RHO_ST),
            ("pin_dowel", "04020-01434", 2, 0.0045, 0.010, ST, RHO_ST),
            ("pin_dowel", "6127-21-1160", 2, 0.0045, 0.010, ST, RHO_ST),
            ("metal_thrust_pin", "6210-21-1390", 6, 0.005, 0.012, ST, RHO_ST),
            ("plug", "6215-81-9520", 3, 0.009, 0.010, ST, RHO_ST),
            ("o_ring", "6215-81-9720", 3, 0.0105, 0.002, RB, RHO_RB),
            ("plug", "6215-81-9540", 1, 0.009, 0.010, ST, RHO_ST),
            ("o_ring", "6215-81-9740", 1, 0.0105, 0.002, RB, RHO_RB),
            ("seal_crevice", "6210-21-2270", 12, 0.0075, 0.003, RB, RHO_RB),
            ("o_ring_center", "6210-21-2240", 12, 0.0105, 0.003, RB, RHO_RB),
            ("o_ring_lower", "6210-21-2230", 12, 0.0105, 0.003, RB, RHO_RB),
        ]
        si, cb = 0, 0
        for tag, pn, n, r, L, mat, rho in items:
            k = (n + 1) // 2 if share["A"] else n // 2       # в ряд A — ceil, в ряд B — floor
            for _ in range(k):
                if tag == "camshaft_bushing":
                    # втулки распредвала: ось вдоль X, высота 0,40 м, снаружи грани ряда (касание), сторона sgn —
                    # одинаково для обоих рядов (симметрия относительно оси картера); 7 мест на ряд, без торцов ряда
                    x, y, zs = CAM_JOURNAL_X[cb], 0.40, sgn
                    cb += 1
                    # кольцо: наружный радиус r, отверстие CAM_JOURNAL_R (без булевой операции)
                    o = HW._ring_prism(coll, M, tag, pn, HW._circle(r, 24), HW._circle(CAM_JOURNAL_R, 16),
                                       x - L / 2, x + L / 2, cy=-zs * (BANK_W / 2 + r), cz=y, mat=mat)
                    rot_parts.append(o)
                    continue
                x, y, zs = slots[si % len(slots)]
                si += 1
                if tag in ("seal_crevice", "o_ring_center", "o_ring_lower"):
                    pos = (x, y, zs * (BANK_W / 2 + 0.002))
                else:
                    pos = (x, y, zs * (BANK_W / 2 + L / 2))
                o = cyl(coll, tag, r, L, pos, mat, 'z', 10, 0.0)
                HW._mark(o, tag, pn, _cyl_m(r, L, rho)); rot_parts.append(o)
        # поворот деталей ряда на его угол
        for o in rot_parts:
            o.matrix_world = rot @ o.matrix_world
        banks_parts = rot_parts

    # блок целиком (один объект на машину): оба ряда соединяются; масса — объём ряда за вычетом расточек × чугун
    # картерная часть под рядами: соединяет ряды с крышками коренных подшипников (y −0,10 … 0,185 м от оси коленвала)
    cc_len = 2 * (3 * PITCH + 0.10)
    cc_h, cc_w = 0.285, 0.26
    crankcase = box(coll, "cylinder_block", (cc_len, cc_h, cc_w), (0.0, -0.10 + cc_h / 2, 0.0), M["steel"], bevel=0.01)
    banks.append(crankcase)
    block = join(coll, "cylinder_block", banks)
    vol = 2 * (length * HEIGHT * BANK_W - NBANK * math.pi * BORE_R * BORE_R * HEIGHT) + cc_len * cc_h * cc_w
    HW._mark(block, "cylinder_block", "(без номера) Block, Cylinder", vol * RHO_CI * BLOCK_FILL)
    _snap_small(coll, block)
    _snap_small(coll, block)                       # второй проход: убирает остаточные зазоры в 1–2 мм

    # крышки коренных подшипников (7) и болты (14), шайбы (14), штифты (2): в системе блока (под коленвалом)
    main_x = [(j - 3) * PITCH for j in range(7)]
    cap_pn = ["6215-99-4160", "6215-99-4160", "6215-99-4160", "6215-99-4170", "6215-99-4160", "6215-99-4160", "6215-99-4180"]
    for j, x in enumerate(main_x):
        o = box(coll, "main_cap", (0.10, 0.08, 0.22), (x, -0.14, 0.0), ST, bevel=0.005)
        HW._mark(o, "main_cap", cap_pn[j], 0.10 * 0.08 * 0.22 * RHO_ST)
        for z in (-0.11, 0.11):
            # шайба касается низа крышки (−0,18 м), болт свисает от шайбы вниз
            o = cyl(coll, "main_washer", 0.0128, 0.003, (x, -0.1815, z), ST, 'y', 16, 0.0)
            HW._mark(o, "main_washer", "01643-32460", _cyl_m(0.0128, 0.003))
            o = cyl(coll, "main_bolt", 0.0105, 0.04, (x, -0.203, z), ST, 'y', 6, 0.0)
            HW._mark(o, "main_bolt", "6215-21-1710", _cyl_m(0.0105, 0.04) * 0.83)
    for x, z in ((main_x[0], 0.115), (main_x[0], -0.115)):
        o = cyl(coll, "cap_dowel", 0.0045, 0.010, (x, -0.13, z), ST, 'z', 10, 0.0)
        HW._mark(o, "cap_dowel", "04020-00820", _cyl_m(0.0045, 0.010))
    return coll
