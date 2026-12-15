# -*- coding: utf-8 -*-
"""Кабина HD785-7, часть 1: каркас (K0200-296001), двери (296002A, 296005), стёкла (296009), пол и подкладка
РЕШЕНИЕ (14.12.2026, 21:5x): ПОЛ кабины — рама 6 мм внутри K0200-296001 (рисунок 296001 показывает пол), верх CAB_FL = 3,27 м.
Позиции 561-54-85890 и 561-54-83851 (рисунок 296012) — НЕ пол, а угловые листы у переднего и правого края;
крыша — листы 561-54-85810 и 561-54-85821 (рисунок 296012, позиции 1 и 2). Вариант кабины — серия 296 (см. ниже).
(296013, 296014), крепления кабины и чехлы опор (K0220-001001…002003) и мелкие детали по каталогу LinkOne.

Каждая позиция каталога — отдельный объект «метка@номер@рисунок» со свойством mass (кг); число объектов по каждому ключу
равно количеству на машину (узел tools/hd785_catalog/nodes/cab_body.json, сверка tools/hd785_catalog/check_node.py).
Сборки с дочерними строками — контейнеры по соглашению check_node. Корпуса дверей (561-54-84115, 561-54-84514) — объекты
без номера, вне ведомости (в модели есть, в весе узла не учитываются). Sash Assembly 56E-54-24812 и Tank Assembly 569-06-61150
отдельным корпусом не моделируются: их состав — дочерние позиции, все они в ведомости. Альтернативные позиции (метка A2) на машину не ставятся вместе
с основной — в модели основная, альтернатива — в узле как пропуск с причиной.

Система координат — как в hd785.py (Godot): x — влево (борт кабины, +), y — вверх от грунта, z — вперёд.
Геометрия строится через mlib.B; кабина ставится в машину без сдвига.

ИСТОЧНИКИ
  [К] каталог LinkOne K0200-296001…296047, K0220-001001…002003 (tools/hd785_catalog, zdata.json): состав и номера.
  [Ч] чертёж docs/reference/hd785_dimensions_komatsu.png: крыша 4695 мм, ширина 5480 мм, высота 5050 мм.
  [Р] hd785.py: CX0 1,14; CX1 2,71; CZ0 2,165; CZ1 4,36; CY1 4,689; палуба DECK 3,20; пол CAB_FL 3,27;
      окна (WINS, cab_glass_f, cab_glass_r) — профили в плоскости (z, y).
  [Ф] фото docs/reference/hd785_site/1_front_IMG_1618.jpg, 2_left_IMG_1621.jpg, 4_right_IMG_1619.jpg — вид и пропорции.
  [М] Shop Manual HD785-7 (scratchpad/manual.txt): кабина в сборе 1585 кг, сиденье оператора 45 кг (таблица масс).
  [Р/К] рисунки каталога K0200-296001 (каркас: 4 стойки, крыша, пол с проёмами, наклонные нижние панели, 4 лапы крепления)
      и K0200-296002A (дверь: рама с окном, петли, стекло, стеклоподъёмник, обшивка).

ОЦЕНКИ (размеров в источниках нет): толщины листов (крыша 4 мм, пол 6 мм, стойки сечением 12 мм × 50 мм), размеры
мелких деталей без номера и по типу (таблица TABLE), длины кабелей и шлангов, положение мелких деталей на поверхностях
(схема по областям, см. PLANE_CFG), петли, лапы крепления, сиденье, накладка крыши.

ВЕС: объём × плотность (сталь 7850, пластик 1200, резина 1150, стекло 2500 кг/м³) — ОЦЕНКА. Крепёж — по номеру Komatsu
(01010-DDLLL: M(DD) × LL мм; 01643 — шайба M(DD); 01594 — гайка M(DD); 01023/01224/01225/01240/01245/01370 — винт M(DD) × LL;
04205/04050 — штифт Ø(DD) × LL). Вес крепежа — по номинальной длине стержня (стержень внутри родительской детали
не моделируется, см. «НЕТ ДАННЫХ»). Масса источника по узлу: кабина в сборе 1585 кг (мануал) — сверка в конце сборки.

НЕТ ДАННЫХ (вопросы заказчику):
  – трассы жгутов, шлангов омывателя, антенного кабеля и проводки кабины (K0200-296010, -296013, -296011): маршрут по схеме
    мануала «Diagrams and drawings» не снимался; модель — прямые отрезки у ближайшей поверхности;
  – петли и замок двери: конструкция, оси и ход не известны — в модели неподвижные;
  – размеры стёкол, накладок и обшивки по каталогу не даны — приняты по профилю hd785.py (ОЦЕНКА);
  – отверстия в родительских деталях (под крепёж, петли, стекло) не моделируются: головка крепежа на поверхности;
  – точные координаты мелких деталей (рисунки разнесённые): размещение по областям, сверка контакта по парам — скриптом.

Подвижные детали (сиденье, рулевая колонка, дверь) — с реальным видом движения, но в модели статичны.

СТЕНКИ И КРЫША (в одной сборке K0200-296001, один объект): борта — лист 3 мм в плоскости борта, внутри рамы,
наружная кромка вровень с листом двери (проёмы: дверь и два боковых окна); лобовой и задний листы 3 мм — в плоскости
лобового и заднего стекла (проёмы под стекло); пол — рама 6 мм, верх = CAB_FL 3,270. Крыша — листы 561-54-85810
(передний) и 561-54-85821 (задний) по рисунку K0200-296012 (позиции 1 и 2 — на крыше). Числа и номера позиций не
меняются; пересечения листов с рамой проверяются скриптом (см. отчёт), сверка с каталогом — check_node.py.
"""
import math
import re

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from mlib import B  # Godot (x, y, z) → Blender (x, -z, y)

RHO = {"steel": 7850.0, "black": 1200.0, "rubber": 1150.0, "glass": 2500.0}
SQ3_2 = math.sqrt(3.0) / 2.0
EPS = 0.0005          # зазор над плоскостью размещения (м): деталь не касается поверхности, z-конфликта нет
GAP = 0.004           # зазор между соседними деталями на одной плоскости (м)

# каркас кабины (hd785.py)
CX0, CX1 = 1.14, 2.71
CZ0, CZ1 = 2.165, 4.36
CY1 = 4.689
DECK = 3.20
CAB_FL = 3.27
CXM = (CX0 + CX1) / 2.0
CW = CX1 - CX0

WALL_T = 0.003        # толщина листов стенок, крыши и пола (мм → м): 3 мм по каталогу (листы K0200-296012/296014)
SIDE_BOT = 3.27       # низ бортов: верх плиты пола (CAB_FL)
SIDE_TOP = 4.5995     # верх бортов: под верхним рельсом борта (y 4.60…4.685), зазор 0,5 мм
ROOF_Y0, ROOF_TOP = 4.685, 4.688   # крыша: листы 3 мм на верхних рельсах (низ 4,685 — верх рельса)
STRUT_TOP = 4.66      # верх осевой линии стоек (сечение 25 мм на концах не выходит выше 4,685)

# профили стёкол в плоскости (z, y) — из hd785.py (WINS, cab_glass_f, cab_glass_r); лобовое и заднее — тоньше (6 и 5 мм)
WIN_REAR_SIDE = [(2.535, 3.78), (3.125, 3.78), (3.125, SIDE_TOP - 0.0005), (2.86, SIDE_TOP - 0.0005)]    # заднее боковое (R.H./L.H.); верх — 0,5 мм ниже листа
WIN_DOOR = [(3.209, 3.776), (3.802, 3.776), (3.802, 4.432), (3.209, 4.432)]   # окно двери
WIN_FRONT_SIDE = [(3.824, 3.779), (4.075, 3.779), (3.876, 4.426), (3.824, 4.426)]   # переднее боковое
WIN_DOOR_GLASS = [(3.2105, 3.7775), (3.8005, 3.7775), (3.8005, 4.4305), (3.2105, 4.4305)]   # стекло в проёме (зазор 1,5 мм)
WIN_FRONT = [(4.252, 3.72), (3.996, 4.52), (3.990, 4.52), (4.246, 3.72)]      # лобовое (толщина 6 мм по z)
WIN_REAR = [(2.51, 3.9), (2.74, 4.5), (2.745, 4.5), (2.515, 3.9)]             # заднее (толщина 5 мм по z)

# дверь: наружный контур (z, y) и проём окна WIN_DOOR; толщина двери 70 мм по x
DOOR_Z0, DOOR_Z1, DOOR_Y0, DOOR_Y1 = 3.13, 3.82, 3.40, 4.52
DOOR_T = 0.07

# дверные зоны: мелкие детали дверей опираются на поверхность (обшивка двери, борт, стекло), а не висят у кромки.
# Плоскость зоны — внутренняя поверхность обшивки (x CX0+3 мм / CX1−3 мм) или кабинная плоскость стекла окна двери
# (WIN_DOOR_GLASS: x CX0+30 мм / CX1−30 мм). Зоны не заходят на раму двери (кромка 30 мм), стойку (z 3,085…3,125),
# стекло заднего бокового окна (y ≥ 3,78) и друг на друга. Размеры зон — по геометрии корпуса двери (_door_body).
def _door_zones(side):
    """Зоны одного борта: u — z, v — y. A — панель под стеклом (обшивка); C — окно (стекло); B — полоса под нижней
    кромкой двери (борт); D — заднее поле борта (борт)."""
    if side == "R":
        x_skin, x_glass, sg = CX0 + WALL_T, CX0 + 0.030, 1
    else:
        x_skin, x_glass, sg = CX1 - WALL_T, CX1 - 0.030, -1
    base = dict(axis=0, sign=sg, ua=2, va=1)
    return {
        "door_%s_A" % side: dict(base, off=x_skin, umin=3.17, umax=3.78, vmin=3.44, vmax=3.74),
        "door_%s_C" % side: dict(base, off=x_glass, umin=3.215, umax=3.795, vmin=3.785, vmax=4.42),
        "door_%s_B" % side: dict(base, off=x_skin, umin=3.13, umax=3.94, vmin=3.30, vmax=3.39),
        "door_%s_D" % side: dict(base, off=x_skin, umin=2.45, umax=3.08, vmin=3.30, vmax=3.74),
        "door_%s_F" % side: dict(base, off=x_skin, umin=3.95, umax=4.26, vmin=3.30, vmax=3.80),
    }


# плоскости, на которых размещаются мелкие детали (ось нормали, смещение, направление, диапазоны (u, v))
PLANE_CFG = {
    "floor": dict(axis=1, off=CAB_FL, sign=1, ua=0, va=2, umin=1.20, umax=2.62, vmin=3.00, vmax=4.20),
    "roof": dict(axis=1, off=4.675, sign=-1, ua=0, va=2, umin=1.20, umax=2.62, vmin=2.86, vmax=3.90),
    "front": dict(axis=2, off=4.29, sign=-1, ua=0, va=1, umin=1.20, umax=2.62, vmin=3.28, vmax=3.68),
    "rear": dict(axis=2, off=CZ0 + 0.025, sign=1, ua=0, va=1, umin=1.20, umax=2.62, vmin=3.28, vmax=3.68),
    "mount": dict(axis=1, off=3.13, sign=-1, ua=0, va=2, umin=1.14, umax=2.71, vmin=2.15, vmax=4.36),
    **_door_zones("L"), **_door_zones("R"),
}
_DZ = {s: ["door_%s_A" % s, "door_%s_C" % s, "door_%s_B" % s, "door_%s_D" % s, "door_%s_F" % s, "floor"] for s in ("L", "R")}
FIG_PLANES = {
    "K0200-296002A": _DZ["L"],
    "K0200-296003": _DZ["L"],
    "K0200-296004A": _DZ["L"],
    "K0200-296005": _DZ["R"],
    "K0200-296006": _DZ["R"],
    "K0200-296007": _DZ["R"],
    "K0200-296008": ["floor"] + _DZ["R"][:-1],
    "K0200-296009": ["front", "roof"],
    "K0200-296010": ["roof", "floor"],
    "K0200-296011": ["front", "floor"],
    "K0200-296012": ["front", "floor"],
    "K0200-296013": ["roof", "floor"],
    "K0200-296014": ["roof"],
    "K0200-296016": ["floor"],
    "K0200-296018": ["rear", "floor"],
    "K0200-296034": ["roof"],
    "K0200-296046": ["rear", "floor"],
    "K0200-296047": ["floor"],
    "K0220-001001": ["mount"],
    "K0220-001002": ["mount"],
    "K0220-001003": ["mount"],
    "K0220-001004": ["mount"],
    "K0220-002003": ["mount"],
}

# ---------- векторы (кортежи float) ----------
def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _len(a):
    return math.sqrt(_dot(a, a))


def _norm(a):
    n = _len(a)
    return (a[0] / n, a[1] / n, a[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _perp(d):
    """Два единичных вектора, перпендикулярных направлению d."""
    d = _norm(d)
    ref = (1.0, 0.0, 0.0) if abs(d[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = _norm(_cross(d, ref))
    return u, _cross(d, u)


def _poly_area(pts):
    """Площадь многоугольника (м²), без знака."""
    n = len(pts)
    return abs(sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))) / 2.0


def _offset_poly(pts, d):
    """Смещение замкнутого многоугольника (u, v) внутрь на d: линии рёбер сдвигаются, вершины — пересечения."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        du, dv = q[0] - p[0], q[1] - p[1]
        L = math.hypot(du, dv)
        nu, nv = -dv / L * sgn, du / L * sgn            # внутренняя нормаль (слева от направления обхода)
        lines.append(((p[0] + nu * d, p[1] + nv * d), (du, dv)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + t * d1[0], p1[1] + t * d1[1]))
    return out


def _clip_y(pts, ylo, yhi):
    """Обрезка многоугольника (z, y) полосой ylo ≤ y ≤ yhi (Sutherland–Hodgman)."""
    def clip(poly, inside, yv):
        out = []
        for i in range(len(poly)):
            cur, prv = poly[i], poly[i - 1]
            if inside(cur):
                if not inside(prv):
                    out.append(_at_y(prv, cur, yv))
                out.append(cur)
            elif inside(prv):
                out.append(_at_y(prv, cur, yv))
        return out
    poly = clip(pts, lambda p: p[1] >= ylo, ylo)
    return clip(poly, lambda p: p[1] <= yhi, yhi)


def _at_y(p, q, yv):
    t = (yv - p[1]) / (q[1] - p[1])
    return (p[0] + t * (q[0] - p[0]), yv)


def _side_outline():
    """Внутренний контур борта (z, y): осевая линия стоек каркаса (как у кабины в hd785.py), смещённая внутрь на 26 мм
    (стойка сечением 50 мм стоит на контуре; борт примыкает к её внутренней грани), обрезанная полосой пола и рельса."""
    centre = [(2.19, 3.264), (4.36, 3.264), (4.36, 3.40), (4.31, 3.71), (3.984, STRUT_TOP), (2.78, STRUT_TOP)]
    return _clip_y(_offset_poly(centre, 0.026), SIDE_BOT, SIDE_TOP)


def _in_poly(pt, poly):
    """Точка внутри многоугольника (лучевой тест); для проверки, что проём целиком внутри борта."""
    x, y = pt
    inside = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i - 1], poly[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


class _Acc:
    """Накопитель геометрии одной детали: bmesh (в координатах Godot) и суммарный объём (м³) по номинальным размерам."""

    def __init__(self):
        self.bm = bmesh.new()
        self.vol = 0.0

    def _ring(self, ra, rb):
        va = [self.bm.verts.new(B(*p)) for p in ra]
        vb = [self.bm.verts.new(B(*p)) for p in rb]
        n = len(va)
        self.bm.faces.new(va)
        self.bm.faces.new(vb[::-1])
        for i in range(n):
            j = (i + 1) % n
            self.bm.faces.new([va[i], va[j], vb[j], vb[i]])

    def prism(self, p0, p1, e1, e2):
        """Параллелепипед с центром линии p0–p1 и полуосями e1, e2 (взаимно перпендикулярны)."""
        cs = ((1, 1), (1, -1), (-1, -1), (-1, 1))
        ra = [_add(p0, _add(_mul(e1, s), _mul(e2, t))) for s, t in cs]
        rb = [_add(p1, _add(_mul(e1, s), _mul(e2, t))) for s, t in cs]
        self._ring(ra, rb)
        n = _norm(_cross(e1, e2))
        self.vol += 4.0 * _len(e1) * _len(e2) * abs(_dot(_sub(p1, p0), n))

    def box(self, x0, x1, y0, y1, z0, z1):
        c = ((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
        self.prism((c[0], c[1], c[2] - (z1 - z0) / 2.0), (c[0], c[1], c[2] + (z1 - z0) / 2.0),
                   ((x1 - x0) / 2.0, 0.0, 0.0), (0.0, (y1 - y0) / 2.0, 0.0))

    def cyl(self, p0, p1, r, seg=10):
        U, V = _perp(_sub(p1, p0))
        ring = [[_add(p, _add(_mul(U, r * math.cos(2 * math.pi * k / seg)), _mul(V, r * math.sin(2 * math.pi * k / seg))))
                 for k in range(seg)] for p in (p0, p1)]
        self._ring(ring[0], ring[1])
        self.vol += math.pi * r * r * _len(_sub(p1, p0))

    def hexp(self, p0, p1, s):
        R = s / math.sqrt(3.0)
        U, V = _perp(_sub(p1, p0))
        ring = [[_add(p, _add(_mul(U, R * math.cos(k * math.pi / 3)), _mul(V, R * math.sin(k * math.pi / 3))))
                 for k in range(6)] for p in (p0, p1)]
        self._ring(ring[0], ring[1])
        self.vol += SQ3_2 * s * s * _len(_sub(p1, p0))

    def zy_poly(self, pts, x0, x1):
        """Выпуклый многоугольник в плоскости (z, y), выдавленный по x от x0 до x1."""
        self._ring([(x0, y, z) for z, y in pts], [(x1, y, z) for z, y in pts])
        n = len(pts)
        area = 0.0
        for i in range(n):
            z1, y1 = pts[i]
            z2, y2 = pts[(i + 1) % n]
            area += z1 * y2 - z2 * y1
        self.vol += abs(area) / 2.0 * abs(x1 - x0)

    def plate(self, origin, U, V, outer, holes, t, side):
        """Лист толщиной t: плоский многоугольник с отверстиями в плоскости origin + U·u + V·v (U, V — ортонормальны,
        координаты (u, v) в метрах). Выдавлен по нормали side·(U×V) на t. Отверстия — проёмы (стекло, дверь)."""
        N = _mul(_cross(U, V), float(side))
        rings = [list(outer)] + [list(h) for h in holes]
        pts = [p for r in rings for p in r]
        tris = tessellate_polygon([[Vector(p) for p in r] for r in rings])
        P = [_add(origin, _add(_mul(U, u), _mul(V, v))) for u, v in pts]
        Q = [_add(p, _mul(N, t)) for p in P]
        vp = [self.bm.verts.new(B(*p)) for p in P]
        vq = [self.bm.verts.new(B(*q)) for q in Q]
        for i, j, k in tris:
            self.bm.faces.new([vp[i], vp[j], vp[k]])
            self.bm.faces.new([vq[k], vq[j], vq[i]])
        s = 0
        for r in rings:
            m = len(r)
            for k in range(m):
                i, j = s + k, s + (k + 1) % m
                self.bm.faces.new([vp[i], vp[j], vq[j], vq[i]])
            s += m
        self.vol += (_poly_area(outer) - sum(_poly_area(h) for h in holes)) * t

    def emit(self, coll, M, name, mat, mass):
        if len(name.encode("utf-8")) > 63:
            raise ValueError("имя объекта длиннее 63 байт: " + name)
        bmesh.ops.recalc_face_normals(self.bm, faces=list(self.bm.faces))
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(M[mat])
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o["mass"] = float(mass)
        return o


# ---------- номинальные размеры мелких деталей ----------
FAM = ("01010", "01023", "01224", "01225", "01240", "01245", "01370", "01584", "01594", "01640", "01643", "04205", "04050")

TABLE = [
    ("lock assembly", "box", (0.08, 0.06, 0.05), "steel", "lock"),
    ("lock", "box", (0.06, 0.05, 0.04), "steel", "lock"),
    ("handle", "box", (0.12, 0.03, 0.03), "steel", "handle"),
    ("knob", "cyl", (0.03, 0.04), "black", "knob"),
    ("hook", "box", (0.03, 0.02, 0.02), "steel", "hook"),
    ("snap", "cyl", (0.02, 0.02), "black", "snap"),
    ("rod", "tube", (0.005, 0.20), "steel", "rod"),
    ("link assembly", "box", (0.10, 0.02, 0.02), "steel", "link"),
    ("regulator", "box", (0.25, 0.20, 0.02), "steel", "regulator"),
    ("striker", "box", (0.04, 0.02, 0.01), "steel", "striker"),
    ("spring, gas", "cyl", (0.02, 0.30), "steel", "gas"),
    ("switch", "box", (0.04, 0.03, 0.03), "black", "switch"),
    ("connector", "box", (0.03, 0.02, 0.02), "black", "connector"),
    ("holder", "box", (0.05, 0.04, 0.02), "black", "holder"),
    ("stopper", "box", (0.02, 0.02, 0.02), "rubber", "stopper"),
    ("cushion", "box", (0.04, 0.03, 0.02), "rubber", "cushion"),
    ("weather strip", "tube", (0.005, 0.30), "rubber", "strip"),
    ("run channel", "box", (0.30, 0.012, 0.010), "rubber", "channel"),
    ("seal", "tube", (0.005, 0.30), "rubber", "seal"),
    ("rubber", "box", (0.04, 0.03, 0.01), "rubber", "rubber"),
    ("rail", "box", (0.30, 0.02, 0.015), "steel", "rail"),
    ("wiper motor", "box", (0.12, 0.10, 0.10), "steel", "motor"),
    ("arm assembly", "box", (0.30, 0.02, 0.02), "steel", "arm"),
    ("blade", "box", (0.50, 0.02, 0.01), "rubber", "blade"),
    ("nozzle", "box", (0.03, 0.02, 0.02), "black", "nozzle"),
    ("hose", "tube", (0.008, 0.30), "rubber", "hose"),
    ("cable", "tube", (0.004, 1.00), "rubber", "cable"),
    ("wiring harness", "tube", (0.012, 0.80), "black", "harness"),
    ("tank", "box", (0.25, 0.15, 0.12), "black", "tank"),
    ("motor and pump", "box", (0.12, 0.08, 0.08), "steel", "pump"),
    ("bracket", "box", (0.10, 0.06, 0.004), "steel", "bracket"),
    ("band", "box", (0.20, 0.02, 0.002), "steel", "band"),
    ("seat belt", "box", (0.60, 0.05, 0.002), "black", "belt"),
    ("speaker", "cyl", (0.10, 0.04), "black", "speaker"),
    ("room lamp", "box", (0.14, 0.05, 0.06), "black", "lamp"),
    ("lens", "box", (0.06, 0.03, 0.02), "black", "lens"),
    ("bulb", "cyl", (0.02, 0.04), "glass", "bulb"),
    ("sunvisor", "box", (0.36, 0.18, 0.03), "black", "sunvisor"),
    ("finisher", "box", (0.30, 0.07, 0.012), "black", "finisher"),
    ("cover", "box", (0.25, 0.12, 0.010), "black", "cover"),
    ("pad", "box", (0.30, 0.20, 0.010), "black", "pad"),
    ("sheet", "box", (0.22, 0.14, 0.0015), "steel", "sheet"),
    ("plate", "box", (0.10, 0.07, 0.003), "steel", "plate"),
    ("glass", "box", (0.30, 0.20, 0.005), "glass", "glass"),
    ("frame", "box", (0.40, 0.25, 0.02), "steel", "frame"),
    ("shutter", "box", (0.20, 0.05, 0.02), "black", "shutter"),
    ("grille", "box", (0.45, 0.25, 0.03), "black", "grille"),
    ("pocket", "box", (0.25, 0.15, 0.04), "black", "pocket"),
    ("stay", "box", (0.25, 0.02, 0.02), "steel", "stay"),
    ("hanger", "box", (0.08, 0.03, 0.01), "steel", "hanger"),
    ("bar", "box", (0.25, 0.02, 0.02), "steel", "bar"),
    ("cap", "cyl", (0.025, 0.012), "black", "cap"),
    ("button", "cyl", (0.012, 0.008), "black", "button"),
    ("spacer", "cyl", (0.02, 0.01), "steel", "spacer"),
    ("shim", "cyl", (0.03, 0.0016), "steel", "shim"),
    ("clip", "box", (0.02, 0.012, 0.008), "black", "clip"),
    ("grommet", "cyl", (0.016, 0.008), "rubber", "grommet"),
    ("decal", "box", (0.30, 0.12, 0.0005), "black", "decal"),
]


def _mk(shape, dims, mat, label, vol=None):
    """Размещаемая деталь: footprint (fu по u, fv по v) и глубина dep по нормали плоскости; номинальный объём vol."""
    if shape == "box":
        a, b, c = dims
        fu, fv, dep, v = a, b, c, a * b * c
    elif shape == "cyl":
        D, L = dims
        fu = fv = D
        dep = L
        v = math.pi * (D / 2.0) ** 2 * L
    elif shape == "hex":
        s, h = dims
        fu = fv = s
        dep = h
        v = SQ3_2 * s * s * h
    else:
        r, L = dims
        fu, fv, dep = L, 2 * r, 2 * r
        v = math.pi * r * r * L
    return {"shape": shape, "dims": dims, "fu": fu, "fv": fv, "dep": dep,
            "vol": v if vol is None else vol, "mat": mat, "label": label}


def _dims_from_pn(pn):
    """Komatsu: 5-значный хвост «abbcc» → (bb мм — диаметр, cc мм — длина) для крепежа семейств FAM."""
    if len(pn) >= 11 and pn[:5] in FAM and pn[5] == "-" and pn[6:11].isdigit():
        s = pn[6:11]
        return int(s[1:3]), int(s[3:5])
    return None


def _fastener(n, pn):
    d, L = _dims_from_pn(pn) or (8, 20)
    dm, Lm = d / 1000.0, L / 1000.0
    if "bolt" in n:
        s, h = 1.5 * dm, 0.7 * dm
        return _mk("hex", (s, h), "steel", "bolt", vol=SQ3_2 * s * s * h + math.pi * (dm / 2) ** 2 * Lm)
    if "washer" in n:
        D, t = 2.2 * dm, 0.2 * dm
        return _mk("cyl", (D, t), "steel", "washer", vol=math.pi * (D * D - dm * dm) / 4.0 * t)
    if "nut" in n:
        s, h = 1.6 * dm, 0.8 * dm
        return _mk("hex", (s, h), "steel", "nut", vol=SQ3_2 * s * s * h - math.pi * (dm / 2) ** 2 * h)
    if "pin" in n:
        return _mk("cyl", (dm, Lm), "steel", "pin")
    if "hexagon" in n:
        s, h = 1.5 * dm, 0.6 * dm
        return _mk("hex", (s, h), "steel", "screw", vol=SQ3_2 * s * s * h + math.pi * (dm / 2) ** 2 * Lm)
    D, h = 1.8 * dm, 0.6 * dm
    return _mk("cyl", (D, h), "steel", "screw", vol=math.pi * (D / 2) ** 2 * h + math.pi * (dm / 2) ** 2 * Lm)


def _spec_for(name, pn):
    n = name.lower()
    if re.search(r"\b(bolt|screw|washer|nut|pin)\b", n):
        return _fastener(n, pn)
    for kw, shape, dims, mat, label in TABLE:
        if kw in n:
            return _mk(shape, dims, mat, label)
    return _mk("box", (0.06, 0.04, 0.02), "steel", "part")


# ---------- размещение на плоскостях ----------
class _Plane:
    def __init__(self, cfg):
        self.__dict__.update(cfg)
        self.u = self.umin
        self.v = self.vmin
        self.rowh = 0.0

    def take(self, fu, fv):
        """Полка: следующая свободная позиция (u, v) для footprint fu × fv; None, если плоскость заполнена или деталь
        длиннее зоны (без этой проверки деталь длиннее зоны уходила бы за её границу umax)."""
        if fu > self.umax - self.umin + 1e-9:
            return None
        if self.u + fu > self.umax + 1e-9:
            self.u = self.umin
            self.v += self.rowh + GAP
            self.rowh = 0.0
        if self.v + fv > self.vmax + 1e-9:
            return None
        p = (self.u, self.v)
        self.u += fu + GAP
        self.rowh = max(self.rowh, fv)
        return p


def _pt(pl, u, v, n):
    c = [0.0, 0.0, 0.0]
    c[pl.ua] = u
    c[pl.va] = v
    c[pl.axis] = n
    return tuple(c)


def _unit(i):
    e = [0.0, 0.0, 0.0]
    e[i] = 1.0
    return tuple(e)


def _emit_item(coll, M, pl, u, v, sp, label, pn, fig):
    a = _Acc()
    s, off = pl.sign, pl.off
    if sp["shape"] == "box":
        fu, fv, dep = sp["fu"], sp["fv"], sp["dep"]
        cu, cv = u + fu / 2.0, v + fv / 2.0
        nm = off + s * (dep / 2.0 + EPS)
        p0 = _pt(pl, cu, cv, nm - s * dep / 2.0)
        p1 = _pt(pl, cu, cv, nm + s * dep / 2.0)
        a.prism(p0, p1, _mul(_unit(pl.ua), fu / 2.0), _mul(_unit(pl.va), fv / 2.0))
    elif sp["shape"] in ("cyl", "hex"):
        fu, dep = sp["fu"], sp["dep"]
        cu, cv = u + fu / 2.0, v + fu / 2.0
        p0 = _pt(pl, cu, cv, off + s * EPS)
        p1 = _pt(pl, cu, cv, off + s * (dep + EPS))
        if sp["shape"] == "cyl":
            a.cyl(p0, p1, fu / 2.0)
        else:
            a.hexp(p0, p1, fu)
    else:
        r = sp["fv"] / 2.0
        L = sp["fu"]
        p0 = _pt(pl, u, v + r, off + s * (r + EPS))
        p1 = _pt(pl, u + L, v + r, off + s * (r + EPS))
        a.cyl(p0, p1, r, seg=8)
    name = "%s@%s@%s" % (sp["label"], pn, fig)
    return a.emit(coll, M, name, sp["mat"], sp["vol"] * RHO[sp["mat"]])


# ---------- крупные детали ----------
def _rect(vf, u0, u1, yb):
    """Контур лобового / заднего листа (u — x, v — вдоль стекла) от высоты yb до верха листа ROOF_Y0 − 2,5 мм
    (наклон нормали даёт ещё 1,1 мм — верх не заходит в крышу). Лист между стойками: x 12 мм от борта."""
    return [(u0, vf(yb)), (u1, vf(yb)), (u1, vf(ROOF_Y0 - 0.0025)), (u0, vf(ROOF_Y0 - 0.0025))]


def _walls(a):
    """Стенки каркаса (3 мм, в одной сборке K0200-296001): борта, лобовая и задняя стенки над нижними панелями.
    Борта — листы в плоскости борта, снаружи вровень с кромкой стоек; проёмы: дверь и два боковых окна.
    Лобовая и задняя — в плоскости стекла (лобовое / заднее), стекло сидит в проёме; тонкий лист снаружи."""
    door = [(DOOR_Z0, DOOR_Y0), (DOOR_Z1, DOOR_Y0), (DOOR_Z1, DOOR_Y1), (DOOR_Z0, DOOR_Y1)]
    side = _side_outline()
    for x_plane, sgn in ((CX1, 1), (CX0, -1)):
        for win in (WIN_REAR_SIDE, WIN_FRONT_SIDE, door):
            assert all(_in_poly(p, side) for p in win), "проём выходит за контур борта"
        a.plate((x_plane, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), side,
                [door, WIN_REAR_SIDE, WIN_FRONT_SIDE], WALL_T, sgn)
    # лобовая стенка: плоскость лобового стекла (наружная кромка WIN_FRONT: y 3,72 → 4,52), наружу — +
    f_o = (0.0, 3.72, 4.252)
    f_v = _norm((0.0, 0.8, -0.256))
    fv = lambda y: (y - 3.72) / f_v[1]
    u0, u1 = CX0 + 0.012, CX1 - 0.012                 # между стойками и рельсами (x 0…12 мм занимают рамы)
    hw = (CW - 0.14) / 2.0
    a.plate(f_o, (1.0, 0.0, 0.0), f_v, _rect(fv, u0, u1, 3.71),
            [[(CXM - hw, 0.0), (CXM + hw, 0.0), (CXM + hw, fv(4.52)), (CXM - hw, fv(4.52))]], WALL_T, 1)
    # задняя стенка: плоскость заднего стекла (наружная кромка WIN_REAR: y 3,9 → 4,5), наружу — −z
    r_v = _norm((0.0, 0.6, 0.23))
    r_o = (0.0, SIDE_BOT, 2.51 + (SIDE_BOT - 3.9) * 0.23 / 0.6)
    rv = lambda y: (y - SIDE_BOT) / r_v[1]
    hw = (CW - 0.40) / 2.0
    a.plate(r_o, (1.0, 0.0, 0.0), r_v, _rect(rv, u0, u1, SIDE_BOT),
            [[(CXM - hw, rv(3.9)), (CXM + hw, rv(3.9)), (CXM + hw, rv(4.5)), (CXM - hw, rv(4.5))]], WALL_T, -1)


def _cab_shell(coll, M):
    """K0200-296001 «Cab Body Assembly» — каркас: пол, пороги, нижние панели спереди и сзади, стойки, рельсы, лапы,
    стенки (борта, лобовая и задняя) — всё одна сборка (одна позиция каталога, один объект)."""
    a = _Acc()
    a.box(CX0, CX1, 3.264, 3.270, CZ0, CZ1)                          # пол (6 мм), верх = CAB_FL
    for x0, x1 in ((CX0, CX0 + 0.012), (CX1 - 0.012, CX1)):
        a.box(x0, x1, 3.20, 3.264, CZ0, CZ1)                         # порог продольный
        a.box(x0, x1, 4.60, 4.685, 2.78, 3.984)                      # верхний рельс борта
        xc, hx = (x0 + x1) / 2.0, (x1 - x0) / 2.0
        p0, p1 = (xc, 3.71, 4.31), (xc, STRUT_TOP, 3.984)            # передняя стойка (наклонная)
        seg = _sub(p1, p0)
        w = _norm((0.0, seg[2], -seg[1]))
        a.prism(p0, p1, (hx, 0.0, 0.0), _mul(w, 0.025))
        p0r, p1r = (xc, 3.264, 2.19), (xc, STRUT_TOP, 2.78)             # задняя стойка (наклонная, как верх задней стенки)
        wr = _norm((0.0, p1r[2] - p0r[2], -(p1r[1] - p0r[1])))
        a.prism(p0r, p1r, (hx, 0.0, 0.0), _mul(wr, 0.025))
        xm = xc + WALL_T if x0 == CX0 else xc - WALL_T                 # средняя стойка — внутри, за листом борта
        a.prism((xm, 3.264, 3.105), (xm, STRUT_TOP, 3.105), (hx, 0.0, 0.0), (0.0, 0.0, 0.02))  # средняя стойка (B)
    a.box(CX0, CX1, 3.20, 3.264, CZ1 - 0.03, CZ1)                    # порог передний
    a.box(CX0, CX1, 3.20, 3.264, CZ0, CZ0 + 0.03)                    # порог задний
    a.box(CX0, CX1, 3.20, 3.71, 4.356, 4.36)                         # передняя нижняя панель (4 мм)
    a.box(CX0, CX1, 3.264, 3.69, CZ0, CZ0 + 0.004)                   # задняя нижняя панель (4 мм)
    for xc in (CX0 + 0.10, CX1 - 0.10):
        for zc in (CZ0 + 0.10, CZ1 - 0.10):
            a.box(xc - 0.06, xc + 0.06, 3.14, 3.20, zc - 0.06, zc + 0.06)   # лапа крепления кабины
    _walls(a)                                                        # борта, лобовая и задняя стенки
    return [a.emit(coll, M, "cab@(без номера) Cab Body Assembly@K0200-296001", "yellow", a.vol * RHO["steel"])]


def _door_body(coll, M, side):
    """Корпус двери (сборка 561-54-84115 / 561-54-84514, с дочерними петлями): геометрия вне ведомости.
    Обвязка контура и окна — рамка 30 мм × 50 мм; наружная обшивка 3 мм между рамками (ОЦЕНКА толщин)."""
    a = _Acc()
    x0, x1 = (CX1 - 0.05, CX1) if side == "L" else (CX0, CX0 + 0.05)
    xs0, xs1 = (CX1 - 0.003, CX1) if side == "L" else (CX0, CX0 + 0.003)
    z0, z1, y0, y1 = DOOR_Z0, DOOR_Z1, DOOR_Y0, DOOR_Y1
    wz0, wz1 = WIN_DOOR[0][0], WIN_DOOR[1][0]
    wy0, wy1 = WIN_DOOR[0][1], WIN_DOOR[2][1]
    w = 0.03
    zA, zB = max(z0, wz0 - w), min(z1, wz1 + w)
    a.box(x0, x1, y0, y0 + w, z0, z1)                 # низ контура
    a.box(x0, x1, y1 - w, y1, z0, z1)                 # верх контура
    a.box(x0, x1, y0 + w, y1 - w, z0, z0 + w)         # задний край
    a.box(x0, x1, y0 + w, y1 - w, max(wz1, z1 - w), z1)   # передний край (между окном и контуром — 18 мм)
    a.box(x0, x1, wy0 - w, wy0, zA, zB)               # обрамление окна: низ
    a.box(x0, x1, wy1, wy1 + w, zA, zB)               # обрамление окна: верх
    a.box(x0, x1, wy0, wy1, zA, wz0)                  # обрамление окна: задний край
    a.box(x0, x1, wy0, wy1, wz1, zB)                  # обрамление окна: передний край
    a.box(xs0, xs1, y0, wy0, z0, z1)                  # обшивка: нижняя панель
    a.box(xs0, xs1, wy1, y1, z0, z1)                  # обшивка: верхняя полоса
    a.box(xs0, xs1, wy0, wy1, z0, wz0)                # обшивка: полоса сзади от окна
    a.box(xs0, xs1, wy0, wy1, wz1, z1)                # обшивка: полоса спереди от окна
    num = "561-54-84115" if side == "L" else "561-54-84514"
    return [a.emit(coll, M, "корпус двери %s %s" % (side, num), "yellow", a.vol * RHO["steel"])]


def _hinges(coll, M, side, fig, pn, q):
    """Петли 14X-911-1330 (2 на дверь): цилиндры по оси y у переднего края двери (ОЦЕНКА положения)."""
    xh = CX1 + 0.012 if side == "L" else CX0 - 0.012       # снаружи борта, касается верхней кромки двери (z 3,82)
    out = []
    for ya in (3.50, 4.20)[:q]:
        a = _Acc()
        a.cyl((xh, ya, DOOR_Z1 + 0.012), (xh, ya + 0.10, DOOR_Z1 + 0.012), 0.012)
        out.append(a.emit(coll, M, "hinge@%s@%s" % (pn, fig), "steel", a.vol * RHO["steel"]))
    return out


def _glass(coll, M, fig, pn, pts, x0, x1):
    a = _Acc()
    a.zy_poly(pts, x0, x1)
    return [a.emit(coll, M, "glass@%s@%s" % (pn, fig), "glass", a.vol * RHO["glass"])]


def _single(coll, M, fig, pn, build):
    a = _Acc()
    build(a)
    return [a.emit(coll, M, "%s@%s@%s" % (build.label, pn, fig), build.mat, a.vol * RHO[build.mat])]


def _pad(a):
    a.box(1.30, 2.52, 4.675, 4.684, 2.85, 3.92)                      # накладка крыши (зазор 1 мм до крыши)


_pad.label, _pad.mat = "pad", "black"


def _cable(a):
    a.cyl((CXM + 0.5, ROOF_TOP + 0.004, 2.85), (CXM + 0.5, ROOF_TOP + 0.004, 3.95), 0.004, seg=8)  # антенный кабель по крыше


def _roof_front(a):
    a.box(CX0, CX1, ROOF_Y0, ROOF_TOP, 3.25, 3.984)                 # лист крыши передний (позиция 561-54-85810)


_roof_front.label, _roof_front.mat = "sheet", "steel"


def _roof_rear(a):
    a.box(CX0, CX1, ROOF_Y0, ROOF_TOP, 2.78, 3.25)                  # лист крыши задний (позиция 561-54-85821)


_roof_rear.label, _roof_rear.mat = "sheet", "steel"


_cable.label, _cable.mat = "cable", "rubber"


def _logo(a):
    a.box(CXM - 0.15, CXM + 0.15, 3.40, 3.46, CZ1, CZ1 + 0.003)      # шильдик KOMATSU на передней панели


_logo.label, _logo.mat = "plate", "steel"


def _decal(a):
    a.box(CX1, CX1 + 0.0005, 3.55, 3.85, 3.00, 3.30)                 # наклейка на наружном борту


_decal.label, _decal.mat = "decal", "black"


def _decal_plate(a):
    a.box(CX1, CX1 + 0.002, 3.40, 3.50, 2.90, 3.00)


_decal_plate.label, _decal_plate.mat = "plate", "steel"


def _seat(a):
    a.box(2.02, 2.23, CAB_FL, 3.40, 2.74, 2.86)                      # стойка основания на полу (ОЦЕНКА размеров)
    a.box(1.90, 2.35, 3.40, 3.50, 2.60, 3.00)                        # подушка вспомогательного сиденья
    a.box(1.90, 2.35, 3.50, 3.85, 2.55, 2.60)                        # спинка (перед задней стенкой, зазор ≥ 6 см)


_seat.label, _seat.mat = "seat", "black"

# (fig, pn) → построитель: количество на машину сверяется по ROWS (число объектов = q)
GLASS = {
    ("K0200-296002A", "569-54-84311"): (WIN_DOOR_GLASS, CX1 - 0.030, CX1 - 0.025),
    ("K0200-296002A", "561-54-84283"): (WIN_FRONT_SIDE, CX1 - WALL_T, CX1),        # в проёме борта, вровень с листом
    ("K0200-296005", "56E-54-24333"): (WIN_DOOR_GLASS, CX0 + 0.025, CX0 + 0.030),
    ("K0200-296005", "56E-54-24343"): (WIN_FRONT_SIDE, CX0, CX0 + WALL_T),
    ("K0200-296009", "561-54-83161"): (WIN_REAR_SIDE, CX1 - WALL_T, CX1),         # L.H. по каталогу
    ("K0200-296009", "561-54-83151"): (WIN_REAR_SIDE, CX0, CX0 + WALL_T),         # R.H. по каталогу
    ("K0200-296009", "569-95-82311"): (WIN_FRONT, CXM - (CW - 0.14) / 2.0, CXM + (CW - 0.14) / 2.0),
    ("K0200-296009", "569-54-8A171"): (WIN_REAR, CXM - (CW - 0.40) / 2.0, CXM + (CW - 0.40) / 2.0),
}


def _explicit(coll, M, fig, pn, q):
    """Крупные детали с собственным положением. Возвращает список объектов или None (деталь мелкая, идёт в размещение)."""
    key = (fig, pn)
    if key in GLASS:
        pts, x0, x1 = GLASS[key]
        return _glass(coll, M, fig, pn, pts, x0, x1)
    if key == ("K0200-296002A", "14X-911-1330"):
        return _hinges(coll, M, "L", fig, pn, q)
    if key == ("K0200-296005", "14X-911-1330"):
        return _hinges(coll, M, "R", fig, pn, q)
    if key == ("K0200-296014", "561-54-85241"):
        return _single(coll, M, fig, pn, _pad)
    if key == ("K0200-296012", "561-54-85810"):
        return _single(coll, M, fig, pn, _roof_front)
    if key == ("K0200-296012", "561-54-85821"):
        return _single(coll, M, fig, pn, _roof_rear)
    if key == ("K0200-296010", "566-07-12151"):
        return _single(coll, M, fig, pn, _cable)
    if key == ("K0200-296015", "09690-P0900"):
        return _single(coll, M, fig, pn, _logo)
    if key == ("K0200-296038", "56B-93-11260"):
        return _single(coll, M, fig, pn, _decal)
    if key == ("K0200-296038", "561-93-81120"):
        return _single(coll, M, fig, pn, _decal_plate)
    if key == ("K0200-296047", "561-57-81300"):
        return _single(coll, M, fig, pn, _seat)
    if key == ("K0200-296001", "(без номера) Cab Body Assembly"):
        return _cab_shell(coll, M)
    return None


def build_cab_body(coll, M):
    """Строит все позиции узла (ROWS): крупные детали — по конструкции, мелкие — по плоскостям. Возвращает объекты."""
    out = []
    out += _door_body(coll, M, "L")          # корпусы дверей — геометрия вне ведомости (сборки-контейнеры)
    out += _door_body(coll, M, "R")
    planes = {k: _Plane(c) for k, c in PLANE_CFG.items()}
    by_fig = {}
    for fig, pn, nm, q in ROWS:
        ex = _explicit(coll, M, fig, pn, q)
        if ex is not None:
            if len(ex) != q:
                raise RuntimeError("число объектов %d != количество %d: %s %s" % (len(ex), q, fig, pn))
            out += ex
            continue
        sp = _spec_for(nm, pn)
        by_fig.setdefault(fig, []).extend([(pn, sp)] * q)
    for fig, items in by_fig.items():
        items.sort(key=lambda t: (-t[1]["fv"], -t[1]["fu"]))
        order = FIG_PLANES.get(fig, ["floor"])
        for pn, sp in items:
            done = False
            for key in order:
                pl = planes[key]
                p = pl.take(sp["fu"], sp["fv"])
                if p is None:
                    continue
                out.append(_emit_item(coll, M, pl, p[0], p[1], sp, sp["label"], pn, fig))
                done = True
                break
            if not done:
                raise RuntimeError("нет места для %s %s (%s)" % (pn, fig, order))
    return out


ROWS = [
    ('K0200-296001', '(без номера) Cab Body Assembly', 'Cab Body Assembly', 1),
    ('K0200-296002A', '14X-911-1330', 'Hinge', 2),
    ('K0200-296002A', '561-54-84132', 'Seal, Door', 1),
    ('K0200-296002A', '56B-54-14352', 'Regulator', 1),
    ('K0200-296002A', '01641-20608', 'Washer', 2),
    ('K0200-296002A', '01584-00605', 'Nut', 2),
    ('K0200-296002A', '01010-80612', 'Bolt', 4),
    ('K0200-296002A', '01643-30623', 'Washer', 4),
    ('K0200-296002A', '56B-54-14370', 'Holder', 1),
    ('K0200-296002A', '569-54-84640', 'Sheet', 1),
    ('K0200-296002A', '01023-60612', 'Screw', 2),
    ('K0200-296002A', '561-54-84140', 'Bar', 1),
    ('K0200-296002A', '01224-40408', 'Screw, Philips Head', 1),
    ('K0200-296002A', '01023-60616', 'Screw', 1),
    ('K0200-296002A', '56B-54-14320', 'Seal', 1),
    ('K0200-296002A', '569-54-84311', 'Glass', 1),
    ('K0200-296002A', '56B-54-14330', 'Seal', 1),
    ('K0200-296002A', '56B-54-14340', 'Seal', 1),
    ('K0200-296002A', '561-54-84283', 'Glass', 1),
    ('K0200-296002A', '561-54-84291', 'Weather Strip', 1),
    ('K0200-296002A', '56D-54-34451', 'Wiring Harness', 1),
    ('K0200-296002A', '08037-01008', 'Grommet', 2),
    ('K0200-296002A', '56D-54-34190', 'Grommet', 1),
    ('K0200-296002A', '08056-00211', 'Connector Body, Male', 1),
    ('K0200-296002A', '08056-00230', 'Holder, Male', 1),
    ('K0200-296002A', '08059-00310', 'Clip', 4),
    ('K0200-296003', '56B-54-14260', 'Handle', 1),
    ('K0200-296003', '01023-60612', 'Screw', 2),
    ('K0200-296003', '427-56-11790', 'Lock Assembly', 1),
    ('K0200-296003', '561-54-84411', 'Bracket', 1),
    ('K0200-296003', '01023-60616', 'Screw', 2),
    ('K0200-296003', '561-54-84251', 'Rod', 1),
    ('K0200-296003', '419-54-16880', 'Knob', 1),
    ('K0200-296003', '421-56-11611', 'Hook', 1),
    ('K0200-296003', '421-56-11550', 'Handle', 1),
    ('K0200-296003', '01245-00616', 'Screw', 2),
    ('K0200-296003', '421-56-11560', 'Cover', 1),
    ('K0200-296003', '421-56-11860', 'Screw', 1),
    ('K0200-296003', '56E-54-24191', 'Bracket', 1),
    ('K0200-296003', '01023-60616', 'Screw', 2),
    ('K0200-296003', '423-56-21230', 'Rod', 1),
    ('K0200-296003', '421-56-11611', 'Hook', 1),
    ('K0200-296003', '56E-54-24292', 'Rod', 1),
    ('K0200-296003', '23S-55-52130', 'Hook', 1),
    ('K0200-296003', '205-54-71830', 'Snap', 1),
    ('K0200-296003', '561-54-84151', 'Lock', 1),
    ('K0200-296003', '01224-70616', 'Screw, Philips Head', 3),
    ('K0200-296003', '205-54-71830', 'Snap', 1),
    ('K0200-296003', '22B-54-16340', 'Snap', 2),
    ('K0200-296003', '421-56-11611', 'Hook', 1),
    ('K0200-296003', '561-54-84431', 'Link Assembly', 1),
    ('K0200-296003', '01023-60616', 'Screw', 2),
    ('K0200-296003', '561-54-84170', 'Rod', 1),
    ('K0200-296003', '421-56-11611', 'Hook', 2),
    ('K0200-296003', '561-54-84161', 'Bracket', 1),
    ('K0200-296003', '01023-60616', 'Screw', 2),
    ('K0200-296003', '561-54-84181', 'Rod', 1),
    ('K0200-296003', '23S-55-52130', 'Hook', 2),
    ('K0200-296004A', '561-54-84220', 'Plate', 1),
    ('K0200-296004A', '01023-60410', 'Screw', 4),
    ('K0200-296004A', '561-54-84230', 'Sheet', 1),
    ('K0200-296004A', '569-54-84690', 'Sheet', 1),
    ('K0200-296004A', '561-54-84241', 'Cover', 1),
    ('K0200-296004A', '01023-60410', 'Screw', 4),
    ('K0200-296004A', '561-54-84124', 'Cover', 1),
    ('K0200-296004A', '56E-54-24470', 'Pocket', 1),
    ('K0200-296004A', '01370-00412', 'Screw', 7),
    ('K0200-296004A', '01640-20408', 'Washer', 7),
    ('K0200-296004A', '(без номера) Grille', 'Grille', 1),
    ('K0200-296004A', '(без номера) Shutter Assembly', 'Shutter Assembly', 1),
    ('K0200-296004A', '01370-00616', 'Screw', 2),
    ('K0200-296004A', '561-54-84650', 'Rubber', 1),
    ('K0200-296004A', '361-54-21150', 'Handle', 1),
    ('K0200-296004A', '01245-00816', 'Screw', 2),
    ('K0200-296004A', '08037-01008', 'Grommet', 1),
    ('K0200-296004A', '01225-70616', 'Screw, Philips Head', 10),
    ('K0200-296004A', '418-926-3490', 'Washer', 10),
    ('K0200-296004A', '56B-54-13340', 'Stopper', 1),
    ('K0200-296004A', '01640-20816', 'Washer', 1),
    ('K0200-296004A', '561-54-84271', 'Cover', 1),
    ('K0200-296004A', '561-54-84770', 'Sheet', 1),
    ('K0200-296004A', '01023-60616', 'Screw', 3),
    ('K0200-296004A', '561-54-84750', 'Sheet', 1),
    ('K0200-296004A', '561-54-84690', 'Sheet', 1),
    ('K0200-296005', '14X-911-1330', 'Hinge', 2),
    ('K0200-296005', '561-54-84532', 'Seal', 1),
    ('K0200-296005', '56E-54-24980', 'Stopper', 2),
    ('K0200-296005', '56E-54-24990', 'Stopper', 2),
    ('K0200-296005', '22M-54-16540', 'Lock Assembly', 1),
    ('K0200-296005', '(без номера) Frame', 'Frame', 1),
    ('K0200-296005', '56E-54-24333', 'Glass', 1),
    ('K0200-296005', '56E-54-24343', 'Glass', 1),
    ('K0200-296005', '56E-54-24373', 'Seal', 1),
    ('K0200-296005', '56E-54-24882', 'Run Channel', 1),
    ('K0200-296005', '56E-54-24892', 'Run Channel', 1),
    ('K0200-296005', '56E-54-24411', 'Seal', 1),
    ('K0200-296005', '56E-54-24421', 'Rail', 1),
    ('K0200-296005', '01224-40408', 'Screw, Philips Head', 2),
    ('K0200-296005', '09415-01008', 'Cap', 1),
    ('K0200-296006', '56B-54-14270', 'Handle', 1),
    ('K0200-296006', '01023-60612', 'Screw', 2),
    ('K0200-296006', '427-56-11790', 'Lock Assembly', 1),
    ('K0200-296006', '561-54-84421', 'Bracket', 1),
    ('K0200-296006', '01023-60616', 'Screw', 2),
    ('K0200-296006', '561-54-84251', 'Rod', 1),
    ('K0200-296006', '419-54-16880', 'Knob', 1),
    ('K0200-296006', '421-56-11611', 'Hook', 1),
    ('K0200-296006', '421-56-11730', 'Handle', 1),
    ('K0200-296006', '01245-00616', 'Screw', 2),
    ('K0200-296006', '421-56-11740', 'Cover', 1),
    ('K0200-296006', '421-56-11860', 'Screw', 1),
    ('K0200-296006', '56D-54-24191', 'Bracket', 1),
    ('K0200-296006', '01023-60616', 'Screw', 2),
    ('K0200-296006', '423-56-21240', 'Rod', 1),
    ('K0200-296006', '421-56-11611', 'Hook', 1),
    ('K0200-296006', '56E-54-24292', 'Rod', 1),
    ('K0200-296006', '23S-55-52130', 'Hook', 1),
    ('K0200-296006', '205-54-71830', 'Snap', 1),
    ('K0200-296006', '561-54-84550', 'Lock', 1),
    ('K0200-296006', '01224-70616', 'Screw, Philips Head', 3),
    ('K0200-296006', '205-54-71830', 'Snap', 1),
    ('K0200-296006', '22B-54-16340', 'Snap', 2),
    ('K0200-296006', '421-56-11611', 'Hook', 1),
    ('K0200-296006', '561-54-84441', 'Link Assembly', 1),
    ('K0200-296006', '01023-60616', 'Screw', 2),
    ('K0200-296006', '561-54-84170', 'Rod', 1),
    ('K0200-296006', '421-56-11611', 'Hook', 2),
    ('K0200-296006', '561-54-84161', 'Bracket', 1),
    ('K0200-296006', '01023-60616', 'Screw', 2),
    ('K0200-296006', '561-54-84181', 'Rod', 1),
    ('K0200-296006', '23S-55-52130', 'Hook', 2),
    ('K0200-296007', '561-54-84230', 'Sheet', 1),
    ('K0200-296007', '561-54-84620', 'Plate', 1),
    ('K0200-296007', '01023-60410', 'Screw', 4),
    ('K0200-296007', '561-54-84630', 'Sheet', 1),
    ('K0200-296007', '569-54-84690', 'Sheet', 1),
    ('K0200-296007', '561-54-84523', 'Cover', 1),
    ('K0200-296007', '361-54-21150', 'Handle', 1),
    ('K0200-296007', '01245-00816', 'Screw', 2),
    ('K0200-296007', '08037-01008', 'Grommet', 1),
    ('K0200-296007', '01225-70616', 'Screw, Philips Head', 7),
    ('K0200-296007', '418-926-3490', 'Washer', 7),
    ('K0200-296007', '56B-54-13340', 'Stopper', 1),
    ('K0200-296007', '01640-20816', 'Washer', 1),
    ('K0200-296007', '561-54-84271', 'Cover', 1),
    ('K0200-296007', '561-54-84770', 'Sheet', 1),
    ('K0200-296007', '01023-60616', 'Screw', 3),
    ('K0200-296007', '09415-02512', 'Cap', 1),
    ('K0200-296008', '01010-81025', 'Bolt', 12),
    ('K0200-296008', '01643-31032', 'Washer', 12),
    ('K0200-296008', '20Y-53-11810', 'Striker', 2),
    ('K0200-296008', '20Y-54-35480', 'Shim,T=1.6mm', 2),
    ('K0200-296008', '01240-00825', 'Screw, Hexagon Socket Head', 4),
    ('K0200-296008', '421-54-15760', 'Washer', 4),
    ('K0200-296008', '426-926-3K40', 'Plate', 2),
    ('K0200-296008', '424-926-3490', 'Switch, Door', 2),
    ('K0200-296008', '419-923-2130', 'Screw', 2),
    ('K0200-296008', '08056-00111', 'Connector Body, Male', 2),
    ('K0200-296008', '08056-00130', 'Holder, Male', 2),
    ('K0200-296008', '421-926-2950', 'Cushion', 2),
    ('K0200-296008', '01023-70416', 'Screw', 2),
    ('K0200-296008', '419-43-17760', 'Washer', 4),
    ('K0200-296008', '561-54-84780', 'Spring, Gas', 2),
    ('K0200-296008', '561-54-84712', 'Plate', 1),
    ('K0200-296008', '561-54-84722', 'Plate', 1),
    ('K0200-296008', '04205-10835', 'Pin', 4),
    ('K0200-296008', '426-925-3981', 'Washer', 8),
    ('K0200-296008', '426-925-3990', 'Spacer', 4),
    ('K0200-296008', '04050-12015', 'Pin, Cotter', 4),
    ('K0200-296009', '569-95-82311', 'Glass', 1),
    ('K0200-296009', '561-54-83240', 'Weather Strip', 1),
    ('K0200-296009', '561-54-83151', 'Glass', 1),
    ('K0200-296009', '561-54-83161', 'Glass', 1),
    ('K0200-296009', '561-54-83180', 'Rubber', 2),
    ('K0200-296009', '569-54-8A171', 'Glass', 1),
    ('K0200-296009', '569-54-8A190', 'Seal', 1),
    ('K0200-296009', '569-54-8A240', 'Weather Strip', 2),
    ('K0200-296009', '08059-00310', 'Clip', 5),
    ('K0200-296009', '04434-51008', 'Clip', 1),
    ('K0200-296009', '01010-80816', 'Bolt', 1),
    ('K0200-296009', '01643-30823', 'Washer', 1),
    ('K0200-296009', '01010-81016', 'Bolt', 2),
    ('K0200-296009', '01643-31032', 'Washer', 2),
    ('K0200-296010', '566-07-12151', 'Cable', 1),
    ('K0200-296010', '561-54-64450', 'Grommet', 1),
    ('K0200-296010', '08037-01008', 'Grommet', 2),
    ('K0200-296011', '56B-54-13220', 'Wiper Motor Assembly', 1),
    ('K0200-296011', '01010-80620', 'Bolt', 4),
    ('K0200-296011', '01643-30623', 'Washer', 4),
    ('K0200-296011', '569-54-83230', 'Arm Assembly', 1),
    ('K0200-296011', '569-54-83240', 'Blade', 1),
    ('K0200-296011', '08053-01510', 'Clip', 1),
    ('K0200-296011', '01010-81016', 'Bolt', 1),
    ('K0200-296011', '01643-31032', 'Washer', 1),
    ('K0200-296011', '22T-55-11630', 'Nozzle Assembly', 1),
    ('K0200-296011', '561-54-83291', 'Hose', 1),
    ('K0200-296011', '08037-01008', 'Grommet', 1),
    ('K0200-296011', '20Y-54-18980', 'Grommet', 1),
    ('K0200-296012', '561-54-85810', 'Sheet', 1),
    ('K0200-296012', '561-54-85821', 'Sheet', 1),
    ('K0200-296012', '561-95-85930', 'Sheet', 1),
    ('K0200-296012', '561-54-85840', 'Sheet', 1),
    ('K0200-296012', '561-54-83851', 'Sheet', 1),
    ('K0200-296012', '561-54-85860', 'Sheet', 1),
    ('K0200-296012', '561-54-85870', 'Sheet', 1),
    ('K0200-296012', '561-54-85980', 'Sheet', 1),
    ('K0200-296012', '561-54-85890', 'Sheet', 1),
    ('K0200-296012', '561-54-85910', 'Sheet', 1),
    ('K0200-296013', '56B-54-13391', 'Sunvisor', 1),
    ('K0200-296013', '01023-70520', 'Screw', 4),
    ('K0200-296013', '56B-54-13C50', 'Plate', 2),
    ('K0200-296013', '01023-70520', 'Screw', 4),
    ('K0200-296013', '205-54-51250', 'Hanger', 1),
    ('K0200-296013', '01224-70412', 'Screw, Philips Head', 2),
    ('K0200-296013', '421-06-26250', 'Lens', 2),
    ('K0200-296013', '421-06-26260', 'Bulb,10watt', 2),
    ('K0200-296013', '419-923-2130', 'Screw', 2),
    ('K0200-296013', '56B-06-16930', 'Bulb,5watt', 2),
    ('K0200-296013', '419-923-2130', 'Screw', 2),
    ('K0200-296013', '20Y-06-42180', 'Speaker', 2),
    ('K0200-296013', '20Y-53-12221', 'Cover', 2),
    ('K0200-296013', '01023-70425', 'Screw', 8),
    ('K0200-296013', '561-54-85230', 'Wiring Harness', 1),
    ('K0200-296013', '01010-80812', 'Bolt', 1),
    ('K0200-296013', '01643-30823', 'Washer', 1),
    ('K0200-296013', '561-54-83491', 'Cover', 1),
    ('K0200-296013', '01225-70616', 'Screw, Philips Head', 3),
    ('K0200-296013', '418-926-3490', 'Washer', 3),
    ('K0200-296013', '561-06-86210', 'Finisher', 1),
    ('K0200-296013', '08053-01510', 'Clip', 1),
    ('K0200-296013', '01010-81016', 'Bolt', 1),
    ('K0200-296013', '01643-31032', 'Washer', 1),
    ('K0200-296013', '04434-51010', 'Clip', 1),
    ('K0200-296013', '561-54-84561', 'Stay', 5),
    ('K0200-296013', '01010-80816', 'Bolt', 10),
    ('K0200-296013', '01643-30823', 'Washer', 10),
    ('K0200-296013', '208-53-12991', 'Holder', 1),
    ('K0200-296013', '208-53-12980', 'Plate', 1),
    ('K0200-296013', '426-925-3890', 'Plate', 1),
    ('K0200-296013', '01023-20616', 'Screw', 2),
    ('K0200-296014', '561-54-85241', 'Pad', 1),
    ('K0200-296014', '561-54-83610', 'Finisher', 2),
    ('K0200-296014', '561-54-83520', 'Plate', 1),
    ('K0200-296014', '561-54-83530', 'Plate', 1),
    ('K0200-296014', '01225-70620', 'Screw, Philips Head', 9),
    ('K0200-296014', '418-926-3490', 'Washer', 9),
    ('K0200-296014', '423-56-21910', 'Button', 26),
    ('K0200-296014', '561-54-83551', 'Cover', 1),
    ('K0200-296014', '561-54-83620', 'Sheet', 1),
    ('K0200-296014', '561-54-83630', 'Sheet', 1),
    ('K0200-296014', '01225-70620', 'Screw, Philips Head', 3),
    ('K0200-296014', '418-926-3490', 'Washer', 3),
    ('K0200-296014', '561-54-83561', 'Cover', 1),
    ('K0200-296014', '561-54-83620', 'Sheet', 1),
    ('K0200-296014', '561-54-83630', 'Sheet', 1),
    ('K0200-296014', '01225-70620', 'Screw, Philips Head', 3),
    ('K0200-296014', '418-926-3490', 'Washer', 3),
    ('K0200-296014', '561-54-85250', 'Cover,L.H', 1),
    ('K0200-296014', '01225-70620', 'Screw, Philips Head', 2),
    ('K0200-296014', '418-926-3490', 'Washer', 2),
    ('K0200-296014', '561-54-85260', 'Cover,R.H.', 1),
    ('K0200-296014', '01225-70620', 'Screw, Philips Head', 2),
    ('K0200-296014', '418-926-3490', 'Washer', 2),
    ('K0200-296014', '09415-02110', 'Cap', 2),
    ('K0200-296015', '09690-P0900', 'Plate, Komatsu Logo', 1),
    ('K0200-296016', 'ND060210-1470', 'Motor and Pump Assembly', 1),
    ('K0200-296016', 'ND060350-1600', 'Tank', 1),
    ('K0200-296016', 'ND060330-0670', 'Bracket', 1),
    ('K0200-296016', 'ND949592-2110', 'Hose', 1),
    ('K0200-296016', '01010-80620', 'Bolt', 2),
    ('K0200-296016', '01643-30623', 'Washer', 2),
    ('K0200-296016', '561-54-81690', 'Bracket', 1),
    ('K0200-296016', '01010-81020', 'Bolt', 4),
    ('K0200-296016', '01643-31032', 'Washer', 4),
    ('K0200-296016', '08034-40521', 'Band', 1),
    ('K0200-296018', '569-40-83310', 'Plate', 1),
    ('K0200-296018', '569-40-83A10', 'Seal', 1),
    ('K0200-296018', '01010-80820', 'Bolt', 2),
    ('K0200-296018', '01643-30823', 'Washer', 2),
    ('K0200-296018', '09415-02520', 'Cap', 1),
    ('K0200-296018', '09415-03614', 'Cap', 1),
    ('K0200-296018', '09415-03620', 'Cap', 1),
    ('K0200-296018', '421-56-21720', 'Cap', 3),
    ('K0200-296018', '01010-81016', 'Bolt', 3),
    ('K0200-296018', '01643-31032', 'Washer', 3),
    ('K0200-296018', '56B-54-13590', 'Grommet', 3),
    ('K0200-296034', '56B-06-16761', 'Cap', 3),
    ('K0200-296038', '56B-93-11260', 'Decal', 1),
    ('K0200-296038', '561-93-81120', 'Plate', 1),
    ('K0200-296046', '561-06-86113', 'Cover', 1),
    ('K0200-296046', '423-54-32340', 'Finisher', 1),
    ('K0200-296046', '423-54-32370', 'Finisher', 1),
    ('K0200-296046', '561-06-86220', 'Finisher', 2),
    ('K0200-296046', '01010-81016', 'Bolt', 3),
    ('K0200-296046', '01643-31032', 'Washer', 3),
    ('K0200-296046', '01245-00612', 'Screw', 4),
    ('K0200-296046', '01643-70623', 'Washer', 4),
    ('K0200-296046', '561-06-86141', 'Cover', 1),
    ('K0200-296046', '01245-00612', 'Screw', 2),
    ('K0200-296046', '01643-70623', 'Washer', 2),
    ('K0200-296046', '561-06-86151', 'Cover', 1),
    ('K0200-296046', '561-06-86252', 'Sheet', 1),
    ('K0200-296046', '561-07-82790', 'Screw', 2),
    ('K0200-296046', '561-06-86123', 'Cover', 1),
    ('K0200-296046', '561-06-86210', 'Finisher', 1),
    ('K0200-296046', '561-06-86230', 'Finisher', 1),
    ('K0200-296046', '01010-81020', 'Bolt', 2),
    ('K0200-296046', '01643-31032', 'Washer', 2),
    ('K0200-296046', '01245-00612', 'Screw', 3),
    ('K0200-296046', '01643-70623', 'Washer', 3),
    ('K0200-296046', '561-06-86160', 'Cover', 1),
    ('K0200-296046', '561-06-86252', 'Sheet', 1),
    ('K0200-296046', '561-07-82790', 'Screw', 2),
    ('K0200-296047', '561-57-81300', 'Seat', 1),
    ('K0200-296047', '01010-81020', 'Bolt', 4),
    ('K0200-296047', '01643-31032', 'Washer', 4),
    ('K0200-296047', '561-07-87350', 'Bracket', 1),
    ('K0200-296047', '423-54-32391', 'Finisher', 1),
    ('K0200-296047', '01010-81020', 'Bolt', 6),
    ('K0200-296047', '01643-31032', 'Washer', 6),
    ('K0200-296047', '561-07-87740', 'Bracket', 1),
    ('K0200-296047', '421-06-32270', 'Seal', 1),
    ('K0200-296047', '01023-70614', 'Screw', 4),
    ('K0200-296047', '561-54-85730', 'Plate', 1),
    ('K0200-296047', '561-54-85790', 'Sheet', 1),
    ('K0200-296047', '01010-81016', 'Bolt', 4),
    ('K0200-296047', '01643-31032', 'Washer', 4),
    ('K0200-296047', '561-54-83440', 'Cover', 1),
    ('K0200-296047', '561-06-86210', 'Finisher', 1),
    ('K0200-296047', '01245-00616', 'Screw', 2),
    ('K0200-296047', '01643-70623', 'Washer', 2),
    ('K0200-296047', '08059-00310', 'Clip', 1),
    ('K0200-296047', '09409-70000', 'Seat Belt', 1),
    ('K0220-001001', '561-54-8H110', 'Bracket', 1),
    ('K0220-001001', '561-54-8H130', 'Rubber', 1),
    ('K0220-001001', '561-54-8H120', 'Bracket', 1),
    ('K0220-001001', '01010-81225', 'Bolt', 3),
    ('K0220-001001', '01643-31232', 'Washer', 3),
    ('K0220-001001', '01010-81225', 'Bolt', 4),
    ('K0220-001001', '01643-31232', 'Washer', 4),
    ('K0220-001002', '561-54-8H210', 'Plate', 1),
    ('K0220-001002', '561-54-8H230', 'Rubber', 1),
    ('K0220-001002', '561-54-8H220', 'Plate', 1),
    ('K0220-001002', '01010-81225', 'Bolt', 4),
    ('K0220-001002', '01643-31232', 'Washer', 4),
    ('K0220-001002', '01594-01210', 'Nut', 3),
    ('K0220-001002', '01010-81220', 'Bolt', 2),
    ('K0220-001002', '01643-31232', 'Washer', 2),
    ('K0220-001003', '561-54-8H410', 'Cover', 1),
    ('K0220-001003', '561-54-8H420', 'Rubber', 1),
    ('K0220-001003', '561-54-8H510', 'Plate', 1),
    ('K0220-001003', '01010-81225', 'Bolt', 2),
    ('K0220-001003', '01643-31232', 'Washer', 2),
    ('K0220-001003', '01594-01210', 'Nut', 2),
    ('K0220-001003', '01010-81220', 'Bolt', 4),
    ('K0220-001003', '01643-31232', 'Washer', 4),
    ('K0220-001003', '01010-81225', 'Bolt', 2),
    ('K0220-001003', '01643-31232', 'Washer', 2),
    ('K0220-001003', '561-54-8H610', 'Cover', 1),
    ('K0220-001003', '561-54-8H620', 'Rubber', 1),
    ('K0220-001003', '561-54-8H630', 'Plate', 1),
    ('K0220-001003', '01010-81225', 'Bolt', 2),
    ('K0220-001003', '01643-31232', 'Washer', 2),
    ('K0220-001003', '01594-01210', 'Nut', 2),
    ('K0220-001003', '01010-81230', 'Bolt', 2),
    ('K0220-001003', '01643-31232', 'Washer', 2),
    ('K0220-001003', '561-54-8H710', 'Cover', 1),
    ('K0220-001003', '561-54-8H620', 'Rubber', 1),
    ('K0220-001003', '561-54-8H630', 'Plate', 1),
    ('K0220-001003', '23S-61-51310', 'Seal', 1),
    ('K0220-001003', '01010-81225', 'Bolt', 2),
    ('K0220-001003', '01643-31232', 'Washer', 2),
    ('K0220-001003', '01594-01210', 'Nut', 2),
    ('K0220-001003', '01010-81265', 'Bolt', 2),
    ('K0220-001003', '01643-31232', 'Washer', 2),
    ('K0220-001004', '561-54-8H310', 'Cover', 1),
    ('K0220-001004', '561-54-8H330', 'Rubber', 1),
    ('K0220-001004', '561-54-8H320', 'Plate', 1),
    ('K0220-001004', '01010-81225', 'Bolt', 2),
    ('K0220-001004', '01643-31232', 'Washer', 2),
    ('K0220-001004', '01594-01210', 'Nut', 2),
    ('K0220-001004', '01010-81220', 'Bolt', 6),
    ('K0220-001004', '01643-31232', 'Washer', 6),
    ('K0220-001004', '561-54-8H910', 'Cover', 1),
    ('K0220-001004', '561-54-8H940', 'Rubber', 1),
    ('K0220-001004', '561-54-8H930', 'Plate', 1),
    ('K0220-001004', '01010-81225', 'Bolt', 2),
    ('K0220-001004', '01643-31232', 'Washer', 2),
    ('K0220-001004', '01594-01210', 'Nut', 2),
    ('K0220-001004', '01010-81220', 'Bolt', 2),
    ('K0220-001004', '01643-31232', 'Washer', 2),
    ('K0220-001004', '561-54-8H920', 'Cover', 1),
    ('K0220-001004', '01010-81220', 'Bolt', 2),
    ('K0220-001004', '01643-31232', 'Washer', 2),
    ('K0220-002003', '561-54-8H160', 'Cover', 1),
    ('K0220-002003', '561-54-8H420', 'Rubber', 1),
    ('K0220-002003', '561-54-8H510', 'Plate', 1),
    ('K0220-002003', '01010-81225', 'Bolt', 2),
    ('K0220-002003', '01643-31232', 'Washer', 2),
    ('K0220-002003', '01594-01210', 'Nut', 2),
    ('K0220-002003', '01010-81220', 'Bolt', 4),
    ('K0220-002003', '01643-31232', 'Washer', 4),
    ('K0220-002003', '561-54-8H610', 'Cover', 1),
    ('K0220-002003', '561-54-8H620', 'Rubber', 1),
    ('K0220-002003', '561-54-8H630', 'Plate', 1),
    ('K0220-002003', '01010-81225', 'Bolt', 2),
    ('K0220-002003', '01643-31232', 'Washer', 2),
    ('K0220-002003', '01594-01210', 'Nut', 2),
    ('K0220-002003', '01010-81230', 'Bolt', 2),
    ('K0220-002003', '01643-31232', 'Washer', 2),
    ('K0220-002003', '561-54-8H710', 'Cover', 1),
    ('K0220-002003', '561-54-8H620', 'Rubber', 1),
    ('K0220-002003', '561-54-8H630', 'Plate', 1),
    ('K0220-002003', '23S-61-51310', 'Seal', 1),
    ('K0220-002003', '01010-81225', 'Bolt', 2),
    ('K0220-002003', '01643-31232', 'Washer', 2),
    ('K0220-002003', '01594-01210', 'Nut', 2),
    ('K0220-002003', '01010-81265', 'Bolt', 2),
    ('K0220-002003', '01643-31232', 'Washer', 2),
]
