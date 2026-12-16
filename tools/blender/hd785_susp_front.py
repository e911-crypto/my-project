"""Передняя подвеска Komatsu HD785-7 — каталог F4400-029005 … F4400-029023A (узел suspension_front).

Запуск (сборка одна за раз):
  PYTHONPATH=... python3 tools/blender/hd785_susp_front.py -- <папка_вывода>
Выход: suspension_front.glb и suspension_front.glb.parts.json (ведомость для check_node.py).

Состав — по каталогу (сверка tools/hd785_catalog/check_node.py, узел tools/hd785_catalog/nodes/suspension_front.json).
Рисунки: R (правый борт, x < 0) — 029005 цилиндр, 029006 блок клапанов 1/2, 029007 крышка, 029008 датчик,
029009 смазка 1/2, 029010A рычаг; L (левый борт, x > 0) — 029018 … 029023A (те же роли, 2/2).
Геометрия узла в модели: цилиндры вертикальные, x = ±1,2 м, z = 2,85 м, y = 0 — грунт (как в hd785.py:
front_susp_rod / front_susp_barrel / front_susp_cap: штока y 1,475…2,225, бочка y 2,20…2,90, головка y 2,90…2,98).

ИСТОЧНИКИ:
  [К] каталог HD785-7 (docs/reference/hd785_catalog, zdata.json): состав, номера, количества, сноски.
  [Ф] фото заказчика (docs/reference/hd785_site, 4_right): общий вид, передний мост; узлы под рамой на фото
      не разрешаются — размеры по фото НЕТ ДАННЫХ, положение — по hd785.py.
  [Г] геометрия hd785.py (строки front_susp_*, FZ = 2,85, RX = 1,2).
ОЦЕНКИ (в источниках размера нет; внесены приблизительно, пометка в коде «ОЦЕНКА»):
  — все радиусы и длины деталей кроме габаритов из [Г]; толщины прокладок, колец, шайб;
  — размеры болтов: номер по каталогу не расшифрован, принят ряд M8…M16 (ОЦЕНКА по виду головок);
    хвостовики болтов и штифтов не моделируются (как в модулях двигателя), их масса учтена в ведомости;
  — внутренняя геометрия цилиндра (шток, поршень, гидрозамок) — ОЦЕНКА, видна только снаружи;
  — расположение блоков клапанов, трубок смазки, рычага и тяг — ОЦЕНКА (рисунки каталога без размеров);
  — нет данных: крепление блока 561-86-8A700 (второй клапан, висит под цилиндром), точки присоединения
    трубок (в модели концы не привязаны к узлам соседних узлов), посадка крышки 561-50-83171/83181.
Вес: сталь 7850 кг/м³ (объём × плотность), резина/уплотнения 1150 кг/м³; хвостовики болтов — объём по
длине ОЦЕНКА (учтён в массе, геометрически не строится).

Варианты по серийному номеру (правило «не монтируются вместе»): в рисунке 029005 (R) строки без позиции
«C1» — «Valve» (две строки без номера) и «566-50-11340 Cap» — альтернативы базовой сборки 561-50-8A200 /
561-86-8A700. Базовый вариант моделируется; альтернативы вносятся в skip (узел suspension_front.json).
Одна строка без номера («Valve», позиция 26) моделируется для R; две альтернативные строки с тем же ключом
дают в сверке расхождение 2 — ключ «(без номера) Valve» у check_node.py не различает варианты (сообщено отдельно).
Левый рисунок 029018 вариантов не содержит.
"""
import math
import os
import random
import sys

import bpy  # noqa: F401  (до bmesh: модуль bmesh поставляется с bpy)
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
from mlib import _mesh_obj, _finish  # noqa: E402
import hd785_wheel as HW  # noqa: E402

STEEL, RUBBER = 7850.0, 1150.0
RX, FZ = 1.2, 2.85                       # [Г] цилиндры x = ±1,2, z = 2,85 (hd785.py)

SIDE = {
    'R': dict(sx=-1, cyl='F4400-029005', valve='F4400-029006', cover='F4400-029007', sensor='F4400-029008',
              lube='F4400-029009', lever='F4400-029010A', seal='561-50-82380', pack2='561-50-86120',
              arm='561-40-81121', tube1='561-52-82521', tube2='561-52-82541'),
    'L': dict(sx=+1, cyl='F4400-029018', valve='F4400-029019', cover='F4400-029020', sensor='F4400-029021',
              lube='F4400-029022', lever='F4400-029023A', seal='561-50-82381', pack2='561-50-84650',
              arm='561-40-81111', tube1='561-52-82511', tube2='561-52-82531'),
}

# ОЦЕНКА: размеры крепежа по ряду M8…M16 (головка — круг описанный R, высота h; шайба — wo/wi/wt; хвостовик rs, L)
FAST = {
    'M8':  dict(R=0.0075, h=0.0055, rs=0.0040, L=0.020, wo=0.0085, wi=0.0042, wt=0.0016),
    'M10': dict(R=0.0098, h=0.0064, rs=0.0050, L=0.030, wo=0.0105, wi=0.0055, wt=0.0020),
    'M12': dict(R=0.0110, h=0.0075, rs=0.0060, L=0.040, wo=0.0125, wi=0.0065, wt=0.0025),
    'M14': dict(R=0.0127, h=0.0088, rs=0.0070, L=0.050, wo=0.0145, wi=0.0075, wt=0.0030),
    'M16': dict(R=0.0139, h=0.0100, rs=0.0080, L=0.060, wo=0.0165, wi=0.0085, wt=0.0035),
}
BOLT = {'01011-81425': 'M14', '01010-81225': 'M12', '01010-81030': 'M10', '01010-81020': 'M10',
        '01011-61650': 'M16', '07372-21240': 'M12', '01010-81285': 'M12', '01010-61650': 'M16',
        '01011-63620': 'M12', '01010-81425': 'M14'}
WASH = {'01643-31445': 'M14', '01643-51232': 'M12', '01643-51032': 'M10', '01643-31645': 'M16',
        '01643-31232': 'M12', '01643-31032': 'M10', '569-40-61710': 'M14', '01643-33690': 'M12'}

def _basis(A):
    ref = Vector((0, 1, 0)) if abs(A.y) < 0.9 else Vector((1, 0, 0))
    U = A.cross(ref).normalized()
    return U, A.cross(U)


def _rev(coll, tag, prof, C, A, mat, seg=32):
    """Тело вращения: prof — замкнутый контур [(радиус r, координата t)], вокруг оси через C вдоль A (Godot).
    seg=6 — шестигранник. Точки на оси (r=0) — одна вершина. Координаты пишутся сразу в Blender (B())."""
    A = Vector(A).normalized(); C = Vector(C)
    U, V = _basis(A)
    bm = bmesh.new(); rings = []
    for r, t in prof:
        base = C + A * t
        if r < 1e-9:
            rings.append([bm.verts.new(B(base.x, base.y, base.z))])
            continue
        vs = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            p = base + (U * math.cos(a) + V * math.sin(a)) * r
            vs.append(bm.verts.new(B(p.x, p.y, p.z)))
        rings.append(vs)
    n = len(prof)
    for i in range(n):
        P, Q = rings[i], rings[(i + 1) % n]
        if len(P) == 1 and len(Q) == 1:
            continue
        if len(P) == 1:
            for j in range(len(Q)):
                bm.faces.new([P[0], Q[j], Q[(j + 1) % len(Q)]])
        elif len(Q) == 1:
            for j in range(len(P)):
                bm.faces.new([P[j], P[(j + 1) % len(P)], Q[0]])
        else:
            for j in range(len(P)):
                bm.faces.new([P[j], P[(j + 1) % len(P)], Q[(j + 1) % len(Q)], Q[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_mesh_obj(tag, bm), coll, mat, 0.0, smooth_angle=60.0)


def _vol(o):
    """Объём закрытой сетки (м³) — по граням, локальные координаты (поворот/перенос на объём не влияют)."""
    me = o.data
    V = [v.co for v in me.vertices]
    s = 0.0
    for p in me.polygons:
        idx = p.vertices
        for k in range(1, len(idx) - 1):
            s += V[idx[0]].dot(V[idx[k]].cross(V[idx[k + 1]]))
    return abs(s) / 6.0


def _mk(o, tag, pn, rho=STEEL, extra=0.0):
    """Деталь каталога: имя «метка@номер@рисунок», масса = объём × плотность (+ хвостовик, extra, кг)."""
    return HW._mark(o, tag, pn, _vol(o) * rho + extra)


def _ring(coll, mat, tag, pn, C, A, ro, ri, t0, t1, rho=STEEL, seg=40):
    return _mk(_rev(coll, tag, [(ri, t0), (ro, t0), (ro, t1), (ri, t1)], C, A, mat, seg), tag, pn, rho)


def _torus(coll, mat, tag, pn, C, A, R, r, t0, rho=RUBBER):
    """Кольцо круглого сечения (уплотнение) с осью вдоль A; центр сечения — на расстоянии t0 от C."""
    prof = [(R + r * math.cos(2 * math.pi * k / 12), t0 + r * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    return _mk(_rev(coll, tag, prof, C, A, mat, 24), tag, pn, rho)


def _cyl(coll, mat, tag, pn, C, A, r, t0, t1, seg=24, rho=STEEL):
    return _mk(_rev(coll, tag, [(0, t0), (r, t0), (r, t1), (0, t1)], C, A, mat, seg), tag, pn, rho)


def _fasten(coll, M, pn_b, pn_w, base, A, base_t=0.0):
    """Болт с шайбой: шайба на поверхности base (от неё вдоль A), головка над шайбой. Хвостовик — в массе."""
    A = Vector(A).normalized(); base = Vector(base)
    sz = FAST[BOLT[pn_b]] if pn_b in BOLT else FAST['M10']
    szw = FAST[WASH[pn_w]] if pn_w in WASH else FAST['M10']
    w = _ring(coll, M['steel'], 'washer', pn_w, base, A, szw['wo'], szw['wi'], 0.0, szw['wt'])
    hb = base + A * szw['wt']
    shank = math.pi * sz['rs'] ** 2 * sz['L'] * STEEL
    hd = _rev(coll, 'bolt', [(0, 0.0), (sz['R'], 0.0), (sz['R'], sz['h']), (0, sz['h'])], hb, A, M['steel'], 6)
    _mk(hd, 'bolt', pn_b, extra=shank)
    return w


def _polar(cx, cz, rho, deg):
    a = math.radians(deg)
    return (cx + rho * math.cos(a), cz + rho * math.sin(a))


# ---------------------------------------------------------------- рисунок 029005 / 029018 — цилиндр
def fig_cyl(coll, M, side):
    s = SIDE[side]; sx = s['sx']; HW._fig(s['cyl'])
    ST, RB = M['steel'], M['rubber']
    cx, cz = sx * RX, FZ
    CY = Vector((cx, 0.0, cz)); Y = Vector((0, 1, 0)); OUT = Vector((sx, 0, 0))
    # (1) цилиндр 561-50-8A110: бочка + головка (ОЦЕНКА толщин; габарит бочки и головки — [Г])
    o = _rev(coll, 'cyl_barrel', [(0.19, 2.20), (0.24, 2.20), (0.24, 2.90), (0.27, 2.90), (0.27, 2.98),
                                  (0, 2.98), (0, 2.80), (0.19, 2.80)], CY, Y, M['steel'], 48)
    _mk(o, 'cyl_barrel', '561-50-8A110')
    # (2) шток 561-50-8A131 с поршнем (поршень ОЦЕНКА — внутри бочки, снаружи не виден)
    o = _rev(coll, 'rod', [(0, ROD_END), (0.13, ROD_END), (0.13, 2.70), (0.16, 2.70), (0.16, 2.75), (0, 2.75)],
             CY, Y, ST, 40)
    _mk(o, 'rod', '561-50-8A131')
    # (3) упор 561-50-81410 — кольцо на штоке под фланцем
    _ring(coll, ST, 'stopper', '561-50-81410', CY, Y, 0.16, 0.13, 2.05, 2.10)
    # (4) фланец 561-50-81140 — низ бочки, отверстие под гайку/уплотнения
    _ring(coll, ST, 'flange', '561-50-81140', CY, Y, 0.27, 0.16, 2.12, 2.20)
    # (5) пробка 07043-00108 — на боковине бочки
    o = cyl(coll, 'plug', 0.012, 0.03, (cx + sx * 0.255, 2.75, cz), ST, 'x', 16, 0.0)
    _mk(o, 'plug', '07043-00108')
    # (6) втулка-держатель 561-50-8A150 — в низу бочки
    _ring(coll, ST, 'retainer', '561-50-8A150', CY, Y, 0.188, 0.155, 2.20, 2.26)
    # (7) кольцо 07000-55240 — у фланца
    _torus(coll, RB, 'oring', '07000-55240', CY, Y, 0.255, 0.0045, 2.2045)
    # (8) кольцо защитное 07001-05240 — над уплотнением фланца
    _ring(coll, RB, 'backup', '07001-05240', CY, Y, 0.2625, 0.2495, 2.209, 2.2135, rho=RUBBER)
    # (9) кольцо 07000-55240 — на поршне
    _torus(coll, RB, 'oring', '07000-55240', CY, Y, 0.17, 0.005, 2.735)
    # (10, 11) болты 01011-81425 ×15 и шайбы 01643-31445 ×15 — по окружности фланца, снизу
    for k in range(15):
        px, pz = _polar(cx, cz, 0.245, 360.0 * k / 15)
        _fasten(coll, M, '01011-81425', '01643-31445', (px, 2.12, pz), (0, -1, 0))
    # (12) втулка направляющая 561-50-81340 — внутри бочки, на штоке, над поршнем (ОЦЕНКА положения; в гнезде фланца — манжеты)
    _ring(coll, ST, 'bushing', '561-50-81340', CY, Y, 0.15, 0.13, 2.60, 2.65)
    # (13) кольцо опорное 561-50-81320 — на поршне
    _ring(coll, ST, 'wearring', '561-50-81320', CY, Y, 0.18, 0.16, 2.70, 2.73)
    # (14) втулки направляющие 561-50-82331 ×2 — в проёме фланца
    _ring(coll, ST, 'bushing', '561-50-82331', CY, Y, 0.155, 0.13, 2.12, 2.135)
    _ring(coll, ST, 'bushing', '561-50-82331', CY, Y, 0.155, 0.13, 2.15, 2.165)
    # (15) манжета 561-50-86110 — между втулками
    _ring(coll, RB, 'packing', '561-50-86110', CY, Y, 0.155, 0.13, 2.135, 2.15, rho=RUBBER)
    # (17) манжета 561-50-86120 (L: 561-50-84650) — ОЦЕНКА расположения
    _ring(coll, RB, 'packing', s['pack2'], CY, Y, 0.155, 0.13, 2.165, 2.18, rho=RUBBER)
    # (16) пыльник 561-50-82380 (L: 561-50-82381) — верх проёма фланца
    _ring(coll, RB, 'dustseal', s['seal'], CY, Y, 0.155, 0.13, 2.18, 2.195, rho=RUBBER)
    # (18) кольца 07000-52080 ×2 — на головке, под посадкой крышки
    _torus(coll, RB, 'oring', '07000-52080', CY, Y, 0.10, 0.0035, 2.9835)
    _torus(coll, RB, 'oring', '07000-52080', CY, Y, 0.125, 0.0035, 2.9835)
    # (19) втулка проушины 561-50-62310 — на конце ШТОКА (по рисунку 029005 поз. 19 у верхней проушины штока);
    # до поворота — нижний конец штока, после поворота — верх (крепление к раме штифтом 12)
    _ring(coll, ST, 'bushing', '561-50-62310', CY, Y, 0.065, 0.045, ROD_END - 0.055, ROD_END)
    # (20) стопорные кольца 04071-00130 ×2 — на штоке ниже упора
    _ring(coll, ST, 'snapring', '04071-00130', CY, Y, 0.15, 0.13, 1.94, 1.955)
    _ring(coll, ST, 'snapring', '04071-00130', CY, Y, 0.15, 0.13, 1.98, 1.995)
    # (21) трубка 561-50-61321 — от пробки к клапанному блоку
    tb = tube(coll, 'tube', [(cx + sx * 0.2805, 2.75, cz), (cx + sx * 0.34, 2.75, cz + 0.10),
                             (cx + sx * 0.34, 2.56, cz + 0.26)], 0.009, ST, 10)
    _mk(tb, 'tube', '561-50-61321')
    # блок клапанов 566-50-21260 / 566-50-11350 / 566-50-41310 (позиции 30, 31, 33) — на боковине бочки
    b = box(coll, 'valve_body', (0.06, 0.16, 0.14), (cx + sx * 0.27, 2.48, cz), ST, bevel=0.0)
    _mk(b, 'valve_body', '566-50-21260')
    b = box(coll, 'valve_gasket', (0.005, 0.16, 0.14), (cx + sx * 0.3025, 2.48, cz), RB, bevel=0.0)
    _mk(b, 'valve_gasket', '566-50-11350', rho=RUBBER)
    b = box(coll, 'valve_plate', (0.03, 0.16, 0.14), (cx + sx * 0.32, 2.48, cz), ST, bevel=0.0)
    _mk(b, 'valve_plate', '566-50-41310')
    # болты 01010-81225 ×2 и шайбы 01643-51232 ×2 — на наружной грани плиты
    _fasten(coll, M, '01010-81225', '01643-51232', (cx + sx * 0.335, 2.43, cz - 0.04), OUT)
    _fasten(coll, M, '01010-81225', '01643-51232', (cx + sx * 0.335, 2.53, cz + 0.04), OUT)
    # кольца 07000-52020 ×2 — на верхней грани блока
    for dz in (-0.045, 0.045):
        _torus(coll, RB, 'oring', '07000-52020', Vector((cx + sx * 0.27, 0, cz + dz)), Y, 0.012, 0.0025, 2.5625)
    # клапан без номера (позиция 26; сноска C1 — поставляется в сборе) — стакан на блоке
    _cyl(coll, ST, 'valve', '(без номера) Valve', Vector((cx + sx * 0.27, 0, cz)), Y, 0.02, 2.56, 2.62)
    # колпачок 561-50-8A220 — на клапане
    _cyl(coll, ST, 'cap', '561-50-8A220', Vector((cx + sx * 0.27, 0, cz)), Y, 0.018, 2.62, 2.64)
    # кольцо 07000-11006 — под колпачком
    _torus(coll, RB, 'oring', '07000-11006', Vector((cx + sx * 0.27, 0, cz)), Y, 0.023, 0.0015, 2.62)
    # сердечник 56E-50-28330 — снизу блока (позиция 27)
    _cyl(coll, ST, 'core', '56E-50-28330', Vector((cx + sx * 0.27, 0, cz - 0.045)), Y, 0.008, 2.36, 2.40)
    # кольца 07000-53045 ×2 и защитные 07001-03045 ×2 — снизу блока
    for dz in (-0.045, 0.045):
        _torus(coll, RB, 'oring', '07000-53045', Vector((cx + sx * 0.27, 0, cz + dz)), Y, 0.012, 0.0025, 2.3975)
        _ring(coll, RB, 'backup', '07001-03045', Vector((cx + sx * 0.27, 0, cz + dz)), Y, 0.0155, 0.0125,
              2.3845, 2.3945, rho=RUBBER)
    # второй клапан 561-86-8A740 (позиция 34) и сердечник 56E-50-28330 (позиция 35) — ниже бочки, ОЦЕНКА
    b = box(coll, 'valve86', (0.06, 0.11, 0.14), (cx + sx * 0.27, 2.065, cz), ST, bevel=0.0)  # верх 2,12 касается низа фланца
    _mk(b, 'valve86', '561-86-8A740')
    _cyl(coll, ST, 'core', '56E-50-28330', Vector((cx + sx * 0.27, 0, cz - 0.045)), Y, 0.008, 1.95, 2.01)  # под блоком 86 (низ 2,01), касается низа
    # крепление блока 561-86-8A700 — НЕТ ДАННЫХ (см. докстринг): блок стоит без крепежа в модели


# ---------------------------------------------------------------- рисунок 029006 / 029019 — блок клапанов 1/2, 2/2
def fig_valve(coll, M, side):
    s = SIDE[side]; sx = s['sx']; HW._fig(s['valve'])
    ST = M['steel']
    cI = Vector((sx * RX + sx * 0.50, 0.0, FZ))       # блок пружин/клапанов — наружу от клапанного блока (ОЦЕНКА; радиус 0,125)
    Y = Vector((0, 1, 0))
    body = [(0.02, 2.29), (0.125, 2.29), (0.125, 2.31), (0.11, 2.31), (0.11, 2.80), (0.02, 2.80)]   # фланец r 0,125: зазор до бочки
    _mk(_rev(coll, 'spring_body', body, cI, Y, ST, 48), 'spring_body', '569-50-81210')
    plates = ['561-50-61331', '569-50-61240', '569-50-61250', '569-50-61260', '569-50-61270',
              '569-50-61340', '569-50-61350', '569-50-61360', '569-50-61370']
    for i, pn in enumerate(plates):
        t0 = 2.80 + i * 0.0095
        _ring(coll, ST, 'spring_plate', pn, cI, Y, 0.10, 0.02, t0, t0 + 0.008)
    # стяжной болт (штифт-болт) 01090-51045 по оси блока; гайка 426-09-11160; шайбы 561-50-61290 ×2
    _cyl(coll, ST, 'reamer_bolt', '01090-51045', cI, Y, 0.0085, 2.25, 2.92)
    _ring(coll, ST, 'washer', '561-50-61290', cI, Y, 0.018, 0.0095, 2.884, 2.887)
    _ring(coll, ST, 'washer', '561-50-61290', cI, Y, 0.018, 0.0095, 2.887, 2.890)
    _ring(coll, ST, 'nut', '426-09-11160', cI, Y, 0.0139, 0.0105, 2.890, 2.910, seg=6)
    # штифты 04020-00514 ×2 — под фланцем, на радиусе 0,085 (по углам 0 и 180)
    for ang in (0.0, 180.0):
        px, pz = _polar(cI.x, cI.z, 0.085, ang)
        _cyl(coll, ST, 'dowel', '04020-00514', Vector((px, 0, pz)), Y, 0.004, 2.27, 2.29, seg=12)
    # болты и шайбы фланца: M10 ×4 (r 0,105; 0/90/180/270), M16 ×4 (r 0,125; 45…315), M12 ×4 (r 0,14) и ×4
    for ang in (0.0, 90.0, 180.0, 270.0):
        px, pz = _polar(cI.x, cI.z, 0.105, ang)
        _fasten(coll, M, '01010-81030', '01643-51032', (px, 2.29, pz), (0, -1, 0))
    for ang in (45.0, 135.0, 225.0, 315.0):
        px, pz = _polar(cI.x, cI.z, 0.115, ang)
        _fasten(coll, M, '01011-61650', '01643-31645', (px, 2.29, pz), (0, -1, 0))
    for ang in (22.5, 112.5, 202.5, 292.5):              # ρ 0,12: между соседними группами (≥22,5°)
        px, pz = _polar(cI.x, cI.z, 0.12, ang)
        _fasten(coll, M, '07372-21240', '01643-51232', (px, 2.29, pz), (0, -1, 0))
    for ang in (67.5, 157.5, 247.5, 337.5):
        px, pz = _polar(cI.x, cI.z, 0.12, ang)
        _fasten(coll, M, '01010-81285', '01643-31232', (px, 2.29, pz), (0, -1, 0))
    # кольцо 07000-52125 — на верхнем торце фланца
    _torus(coll, M['rubber'], 'oring', '07000-52125', Vector((cI.x, 0, cI.z)), Y, 0.12, 0.0025, 2.3125)
    # кронштейн блока 561-50-8A200 — перемычка от бочки (r 0,27) к фланцу блока (r 0,125 на x RX+0,50); в исходной
    # ориентации, поворачивается вместе с узлом; высота 1,95 м после поворота — ниже клапана 566-50-21260 (ОЦЕНКА)
    br = box(coll, 'valve_bracket', (0.14, 0.10, 0.10), (sx * (RX + 0.32), 2.6975, FZ), ST, bevel=0.0)
    _mk(br, 'valve_bracket', '(без номера) Кронштейн блока ОЦЕНКА')
    # трубка 561-50-83310 — от блока к бочке (обход бочки по передней стороне), ОЦЕНКА
    tb = tube(coll, 'tube', [(sx * RX - sx * 0.2515, 2.60, FZ), (sx * RX - sx * 0.2515, 2.60, FZ + 0.27),
                             (sx * RX + sx * 0.27, 2.60, FZ + 0.27)], 0.009, ST, 10)
    _mk(tb, 'tube', '561-50-83310')
    # кольца 07000-53048 и 07000-53045 — вокруг корпуса блока (по стенке, ОЦЕНКА)
    _torus(coll, M['rubber'], 'oring', '07000-53048', Vector((cI.x, 0, cI.z)), Y, 0.1155, 0.0045, 2.55)
    _torus(coll, M['rubber'], 'oring', '07000-53045', Vector((cI.x, 0, cI.z)), Y, 0.1155, 0.0045, 2.42)


# ---------------------------------------------------------------- рисунок 029007 / 029020 — крышка
def fig_cover(coll, M, side):
    s = SIDE[side]; sx = s['sx']; HW._fig(s['cover'])
    ST = M['steel']
    cx, cz = sx * RX, FZ
    # седло 561-50-81190 — на закрытом торце бочки (до поворота — верх, после — низ, у рычага поворотного кулака)
    seat = box(coll, 'seat', (0.36, 0.06, 0.30), (cx, 3.017, cz), ST, bevel=0.0)  # опирается на кольца 07000-52080 (верх 2,987), они на торце бочки (2,98)
    _mk(seat, 'seat', '561-50-81190')
    # крышки 561-50-83171 и 561-50-83181 — на переднем торце бочки (ОЦЕНКА посадки)
    for pn, yc in (('561-50-83171', 2.43), ('561-50-83181', 2.72)):
        c = box(coll, 'cover', (0.20, 0.25, 0.03), (cx, yc, cz + 0.30), ST, bevel=0.0)
        _mk(c, 'cover', pn)
    # болты 01010-81020 ×6 и шайбы 01643-31032 ×6: по 3 на крышку
    for yc in (2.43, 2.72):
        for dx, dy in ((-0.07, -0.09), (0.07, -0.09), (0.0, 0.09)):
            _fasten(coll, M, '01010-81020', '01643-31032', (cx + dx, yc + dy, cz + 0.315), (0, 0, 1))
    # колпачок 09415-03614 — на верхней крышке
    c = cyl(coll, 'cap', 0.02, 0.02, (cx, 2.855, cz + 0.30), ST, 'y', 20, 0.0)
    _mk(c, 'cap', '09415-03614')


# ---------------------------------------------------------------- рисунок 029008 / 029021 — датчик давления
def fig_sensor(coll, M, side):
    s = SIDE[side]; sx = s['sx']; HW._fig(s['sensor'])
    cx, cz = sx * RX, FZ
    C = Vector((cx, 2.48, cz - 0.10)); X = Vector((sx, 0, 0))
    # датчик — на боковине бочки: основание на радиусе 0,2245 (касание бочки по всему основанию, без врезания)
    o = cyl(coll, 'sensor', 0.015, 0.032, (cx + sx * 0.2405, 2.48, cz - 0.10), M['steel'], 'x', 16, 0.0)
    _mk(o, 'sensor', '7861-93-1620')
    _torus(coll, M['rubber'], 'oring', '07000-51009', C, X, 0.0165, 0.0015, 0.2580)
    _torus(coll, M['rubber'], 'oring', '07002-51823', C, X, 0.0165, 0.0015, 0.2550)


# ---------------------------------------------------------------- рисунок 029009 / 029022 — смазка 1/2, 2/2
def fig_lube(coll, M, side):
    s = SIDE[side]; sx = s['sx']; HW._fig(s['lube'])
    ST, RB = M['steel'], M['rubber']
    cx, cz = sx * RX, FZ
    Y = Vector((0, 1, 0)); X = Vector((sx, 0, 0)); Zd = Vector((0, 0, 1))
    xo = cx + sx * 0.66                                  # линия смазки — за блоком пружин (ось +0,50, радиус 0,125; ОЦЕНКА)
    t1 = tube(coll, 'lube_tube', [(xo, 2.95, cz), (xo, 2.10, cz)], 0.006, ST, 8)
    _mk(t1, 'lube_tube', s['tube1'])
    t2 = tube(coll, 'lube_tube', [(xo, 2.07, cz), (xo, 1.66, cz + 0.45)], 0.006, ST, 8)
    _mk(t2, 'lube_tube', s['tube2'])
    _cyl(coll, ST, 'elbow', '421-09-12540', Vector((xo, 0, cz)), Y, 0.012, 2.95, 2.98, seg=6)
    _cyl(coll, ST, 'elbow', '421-09-12540', Vector((xo, 0, cz)), Y, 0.012, 2.07, 2.10, seg=6)
    _cyl(coll, ST, 'connector', '423-09-12110', Vector((xo, 0, cz)), Y, 0.010, 2.98, 3.01, seg=6)
    _cyl(coll, ST, 'connector', '423-09-12110', Vector((xo, 0, cz + 0.45)), Y, 0.011, 1.63, 1.66, seg=6)
    # масленка 423-70-11160 — на трубке, сбоку (ось x)
    o = cyl(coll, 'nipple', 0.005, 0.02, (xo + sx * 0.016, 2.50, cz), ST, 'x', 12, 0.0)
    _mk(o, 'nipple', '423-70-11160')
    # хомуты 04434-50610 ×4 на трубке 1
    for ty in (2.80, 2.55, 2.30, 2.15):
        _ring(coll, ST, 'clip', '04434-50610', Vector((xo, 0, cz)), Y, 0.011, 0.006, ty, ty + 0.012)
    # болты 01010-81020 ×2 с шайбами (хомут трубки) — по обе стороны трубки вдоль z
    _fasten(coll, M, '01010-81020', '01643-31032', (xo, 2.40, cz + 0.006), (0, 0, 1))
    _fasten(coll, M, '01010-81020', '01643-31032', (xo, 2.40, cz - 0.006), (0, 0, -1))
    # шайба 01643-31032 и гайка 01580-11008 — отдельный узел крепления на трубке 2.25 (ОЦЕНКА)
    wt = FAST['M10']['wt']
    _ring(coll, ST, 'washer', '01643-31032', Vector((xo, 2.25, cz + 0.006)), Zd, FAST['M10']['wo'], FAST['M10']['wi'], 0.0, wt)
    _mk(_rev(coll, 'nut', [(0.0, wt), (0.0098, wt), (0.0098, wt + 0.0064), (0.0, wt + 0.0064)],
             Vector((xo, 2.25, cz + 0.006)), Zd, ST, 6), 'nut', '01580-11008')


# ---------------------------------------------------------------- рисунок 029010A / 029023A — рычаг
def fig_lever(coll, M, side):
    s = SIDE[side]; sx = s['sx']; HW._fig(s['lever'])
    ST, RB = M['steel'], M['rubber']
    cx = sx * RX; zc = FZ + 0.45
    X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Zd = Vector((0, 0, 1))
    YB = (1.27, 1.52)                                    # оси отверстий рычага по высоте (ОЦЕНКА)
    lev = box(coll, 'lever', (0.10, 0.36, 0.20), (cx, 1.40, zc), ST, bevel=0.0)
    for yb in YB:
        cut(lev, cyl(coll, 'lever_bore', 0.0305, 0.2, (cx, yb, zc), ST, 'x', 48, 0.0))
    _mk(lev, 'lever', '561-40-81311')
    for yb in YB:
        for t0, t1 in ((-0.05, 0.0), (0.0, 0.05)):       # втулки 561-40-61330 ×4
            _ring(coll, ST, 'bushing', '561-40-61330', Vector((cx, yb, zc)), X, 0.03, 0.02, t0, t1)
        _cyl_pin = _rev(coll, 'pin', [(0, -0.07), (0.0195, -0.07), (0.0195, 0.07), (0, 0.07)],
                        Vector((cx, yb, zc)), X, ST, 24)
        _mk(_cyl_pin, 'pin', '561-40-61531')             # штифты 561-40-61531 ×2
        for t0, t1 in ((0.05, 0.07), (-0.07, -0.05)):    # пыльники 561-40-61631 ×4
            _ring(coll, RB, 'boot', '561-40-61631', Vector((cx, yb, zc)), X, 0.035, 0.021, t0, t1, rho=RUBBER)
        for t0, t1 in ((0.07, 0.085), (-0.085, -0.07)):  # пыльники 561-40-61610 ×4
            _ring(coll, RB, 'boot', '561-40-61610', Vector((cx, yb, zc)), X, 0.035, 0.021, t0, t1, rho=RUBBER)
        if yb == YB[0]:                                  # кольца 07000-B2105 ×2 (на пыльниках одной оси)
            for t0 in (0.0885, -0.0885):
                _torus(coll, RB, 'oring', '07000-B2105', Vector((cx, yb, zc)), X, 0.024, 0.003, t0)
    # ключи 561-40-81170 ×2 на концах штифтов
    for sgn in (1, -1):
        b = box(coll, 'key', (0.012, 0.012, 0.02), (cx + sgn * 0.078, 1.27, zc), ST, bevel=0.0)
        _mk(b, 'key', '561-40-81170')
    # рычаг 561-40-81121 (R) / 561-40-81111 (L): тяга от рычага к балке
    AY = 1.205                                          # ось рычага/кронштейна: верх 1,245 касается низа цапфы кулака (1,247)
    arm = box(coll, 'arm', (0.08, 0.08, 0.50), (cx, AY, FZ + 0.10), ST, bevel=0.0)
    cut(arm, cyl(coll, 'arm_bore', 0.0305, 0.2, (cx, AY, FZ + 0.10), ST, 'x', 48, 0.0))
    _mk(arm, 'arm', s['arm'])
    for t0, t1 in ((-0.04, 0.0), (0.0, 0.04)):           # втулки 07137-06010 ×2
        _ring(coll, ST, 'bushing', '07137-06010', Vector((cx, AY, FZ + 0.10)), X, 0.03, 0.02, t0, t1)
    _mk(_rev(coll, 'pin', [(0, -0.07), (0.0195, -0.07), (0.0195, 0.07), (0, 0.07)],
             Vector((cx, AY, FZ + 0.10)), X, ST, 24), 'pin', '561-40-81510')
    for t0 in (-0.045, 0.045, -0.055, 0.055):             # кольца 07000-B2060 ×4
        _torus(coll, RB, 'oring', '07000-B2060', Vector((cx, AY, FZ + 0.10)), X, 0.024, 0.003, t0)
    _ring(coll, ST, 'snapring', '04071-00210', Vector((cx, AY, FZ + 0.10)), X, 0.03, 0.0195, 0.07, 0.076)
    # держатель 561-40-81150 на рычаге, втулка 561-40-61260 в нём
    h = box(coll, 'holder', (0.12, 0.08, 0.20), (cx, 1.62, zc), ST, bevel=0.0)
    _mk(h, 'holder', '561-40-81150')
    _ring(coll, ST, 'bushing', '561-40-61260', Vector((cx, 0, zc)), Y, 0.035, 0.02, 1.66, 1.70)
    for dx, dz in ((-0.04, -0.06), (0.04, -0.06), (0.0, 0.06)):   # болты 01010-61650 ×3 на держателе
        _fasten(coll, M, '01010-61650', '01643-31645', (cx + dx, 1.66, zc + dz), (0, 1, 0))
    # болты 01010-81425 ×2 и шайбы 569-40-61710 ×2 — с низа рычага
    for dx in (-0.025, 0.025):
        _fasten(coll, M, '01010-81425', '569-40-61710', (cx + dx, 1.22, zc), (0, -1, 0))
    # болты 01011-63620 ×8 и шайбы 01643-33690 ×8 — по двум граням рычага
    for sgn in (1, -1):
        for yy in (1.36, 1.46):
            for dz in (-0.05, 0.05):
                _fasten(coll, M, '01011-63620', '01643-33690', (cx + sgn * 0.05, yy, zc + dz), (sgn, 0, 0))

    # масленки 562-95-13150 ×2 — на передней грани рычага (z = cz + 0,35), на оси рычага y 1,22 (НЕ в fig_lube:
    # группа лубрикации поворачивается с цилиндром, рычаг — нет)
    for yy in (1.20, 1.24):
        o = cyl(coll, 'nipple', 0.005, 0.02, (cx, yy, FZ + 0.36), ST, 'z', 12, 0.0)
        _mk(o, 'nipple', '562-95-13150')
    # колена 561-95-63290 ×2 — у передней грани рычага, ось z (ОЦЕНКА)
    for dx in (-0.03, 0.03):
        _cyl(coll, ST, 'elbow', '561-95-63290', Vector((cx + dx, 1.22, FZ + 0.35)), Zd, 0.011, 0.0, 0.03, seg=6)

HUB_IN = 4.325 / 2 - 0.100                  # внутренняя грань ступицы: центр ступицы − 0,10 м (hd785_front_brakes.py)


# Ориентация цилиндра по рисункам LinkOne (029005, 029001) и мануалу (SRU05954-00, стр. 1842–1843):
# бочка ВНИЗУ, шток ВВЕРХ к раме (проушина с штифтом 12 и болтом 11), низ бочки — 8 болтами (поз. 9) к рычагу
# поворотного кулака (поз. 8, 170 кг), на нём сидит ступица. В модели узел цилиндра строится в исходной ориентации
# (бочка сверху), затем поворачивается на 180° вокруг горизонтальной оси x.
# FLIP_Y0 — ОЦЕНКА: высота оси поворота. Низ седла после поворота = 2·FLIP_Y0 − 3,0475 = 1,73 (ОЦЕНКА высоты кулака).
FLIP_SEAT_BOT_T = 1.60                       # низ седла после поворота = верх кулака — ОЦЕНКА (ступица y 1,345 + шейка)
FLIP_Y0 = (FLIP_SEAT_BOT_T + 3.0475) / 2
ROD_EYE_T = 2.75                             # центр проушины штока после поворота = крепление к раме — ОЦЕНКА по фото 2_left
ROD_END = 2 * FLIP_Y0 - ROD_EYE_T           # нижний (до поворота) торец штока; ход 320 мм — середина хода (мануал/Komatsu AU)
FLIP_SEAT_BOT = 2 * FLIP_Y0 - 3.047           # низ седла 561-50-81190 после поворота (седло y 2,98…3,04 до поворота)
R_HUB_Y = 1.345                              # высота оси ступицы = центр ступицы (hd785_front_brakes.py, R_HUB)
KNUCKLE_FLANGE_TOP = FLIP_SEAT_BOT           # фланец кулака лежит под седлом
KNUCKLE_FLANGE_BOT = KNUCKLE_FLANGE_TOP - 0.06   # толщина фланца — ОЦЕНКА


def _flip_cylinder(objs):
    """Поворот узла цилиндра на 180° вокруг оси x на высоте FLIP_Y0 и глубине FZ. В машинных координатах:
    (x, y, z) → (x, 2·FLIP_Y0 − y, 2·FZ − z). В Blender (x, −z, y) — поворот вокруг оси X, без зеркалирования."""
    pivot = Vector((0.0, -FZ, FLIP_Y0))
    R = Matrix.Translation(pivot) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Translation(-pivot)
    for o in objs:
        o.matrix_world = R @ o.matrix_world


def fig_knuckle(coll, M, side):
    """Рычаг поворотного кулака 561-?/поз. 8 — ОЦЕНКА формы и размеров. Наличие и связи — по мануалу (поз. 8, 9, 11):
    фланец под бочкой, шейка вниз до оси ступицы, горизонтальная цапфа до внутренней грани ступицы (|x| = 2,062),
    8 болтов фланца на радиусе 0,245. Номера болтов и шайб — НЕТ ДАННЫХ (в мануале только количество)."""
    s = SIDE[side]; sx = s['sx']; HW._fig(s['cyl'])
    ST = M['steel']
    # цапфа заходит внутрь подшипника ступицы (561-27-61940, внутренний радиус 0,10 м): радиус 0,098 — посадка с зазором 2 мм
    x_rod, x_hub = sx * RX, sx * (HUB_IN + 0.035)
    tag = '(без номера) Рычаг поворотного кулака ОЦЕНКА'
    fl = cyl(coll, 'knuckle_flange', 0.27, KNUCKLE_FLANGE_TOP - KNUCKLE_FLANGE_BOT,
             (x_rod, (KNUCKLE_FLANGE_TOP + KNUCKLE_FLANGE_BOT) / 2, FZ), ST, 'y', 40, 0.0)
    _mk(fl, 'knuckle_flange', tag)
    neck = cyl(coll, 'knuckle_neck', 0.13, KNUCKLE_FLANGE_BOT - R_HUB_Y, (x_rod, (KNUCKLE_FLANGE_BOT + R_HUB_Y) / 2, FZ),
               ST, 'y', 40, 0.0)
    _mk(neck, 'knuckle_neck', tag)
    stub = cylinder_between(coll, 'knuckle_stub', Vector((sx * (RX + 0.13), R_HUB_Y, FZ)), Vector((x_hub, R_HUB_Y, FZ)), 0.098, ST, 32)
    _mk(stub, 'knuckle_stub', tag)
    for k in range(8):
        px, pz = _polar(x_rod, FZ, 0.245, 360.0 * k / 8)
        _fasten(coll, M, '(без номера) болт 9', '(без номера) шайба 9', (px, KNUCKLE_FLANGE_BOT, pz), (0, -1, 0))


def build_front(coll, M):
    for side in ('R', 'L'):
        before = set(coll.objects)
        fig_cyl(coll, M, side)
        fig_valve(coll, M, side)
        fig_cover(coll, M, side)
        fig_sensor(coll, M, side)
        fig_lube(coll, M, side)
        _flip_cylinder([o for o in coll.objects if o not in before and o.type == 'MESH'])
        fig_knuckle(coll, M, side)
        fig_lever(coll, M, side)
    return coll


# ---------------------------------------------------------------- контроль пересечений (числом)
def _inside(bvh, p, d):
    """Чётность пересечений луча с поверхностью; повтор в той же точке (ребро между двумя гранями) — один раз."""
    n, q, last = 0, p, None
    for _ in range(64):
        loc, _nrm, _idx, _dist = bvh.ray_cast(q, d)
        if loc is None:
            break
        if last is None or (loc - last).length > 1e-6:
            n += 1
            last = loc
        q = loc + d * 1e-5
    return n % 2 == 1


def penetration_report(coll, samples=200, seed=5, min_hits=2):
    """Пары деталей с общим объёмом: случайные точки в пересечении габаритов, проверка «внутри обеих» (лучи).
    Возвращает список (имя_1, имя_2, число_точек, оценка_объёма_м3)."""
    rnd = random.Random(seed)
    d = Vector((0.5773, 0.5774, 0.5772)).normalized()
    items = []
    for o in coll.objects:
        if o.type != 'MESH' or not o.data.vertices:
            continue
        Mw = o.matrix_world
        cs = [Mw @ Vector(c) for c in o.bound_box]
        lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
        hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(Mw)
        items.append((o, lo, hi, BVHTree.FromBMesh(bm)))
        bm.free()
    out = []
    for i in range(len(items)):
        oi, loi, hii, bi = items[i]
        for j in range(i + 1, len(items)):
            oj, loj, hij, bj = items[j]
            lo = Vector((max(loi.x, loj.x), max(loi.y, loj.y), max(loi.z, loj.z)))
            hi = Vector((min(hii.x, hij.x), min(hii.y, hij.y), min(hii.z, hij.z)))
            if min(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) < 1e-4:   # касание граней (допуск 0,1 мм) — не пересечение
                continue
            hits = 0
            for _ in range(samples):
                p = Vector((rnd.uniform(lo.x, hi.x), rnd.uniform(lo.y, hi.y), rnd.uniform(lo.z, hi.z)))
                if _inside(bi, p, d) and _inside(bj, p, d):
                    hits += 1
            if hits >= min_hits:
                vol_box = (hi.x - lo.x) * (hi.y - lo.y) * (hi.z - lo.z)
                out.append((oi.name, oj.name, hits, vol_box * hits / samples))
    return out


if __name__ == '__main__':
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/susp_front'
    os.makedirs(OUT, exist_ok=True)
    reset()
    coll = collection('suspension_front')
    M = std_mats()
    build_front(coll, M)
    pen = penetration_report(coll)
    for a, b, n, v in pen:
        print('ПЕРЕСЕЧЕНИЕ', a, b, n, '%.2e м3' % v)
    print('ПЕРЕСЕЧЕНИЙ:', len(pen))
    export_glb(coll, os.path.join(OUT, 'suspension_front.glb'))
