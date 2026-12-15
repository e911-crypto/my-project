# -*- coding: utf-8 -*-
"""Кабина HD785-7, часть 4: СБОРКА САЛОНА — место и вид деталей частей 1–3 (hd785_cab_body, hd785_cab_dash,
hd785_cab_controls) по рисункам каталога и фото салона из брошюры Komatsu.

ЗАЧЕМ. Части 1–3 строят каждую позицию каталога (номер, количество, вес — сверка check_node.py), но раскладывали их
«полочно» по полу, дверям и потолку, а руль, колонка и спинка сиденья стояли не на своих местах (руль над подушкой,
спинка в 0,7 м за подушкой, сиденье инструктора позади водительского). Эта часть ставит видимые детали салона на места
и придаёт им вид по источникам, а мелкие позиции (крепёж, уплотнения, кронштейны, жгуты, внутренние детали узлов)
убирает внутрь узла, к которому они относятся, — в закрытую полость (каркас панели, короб консоли, тумбы сидений,
полость двери, пространство над обивкой потолка, полость за задней обшивкой). Состав и количество не меняются:
меняются только место, форма и (по новому объёму) вес позиций, перечисленных в SHOW.

ТОЧКА ВХОДА: fit(coll, M) — после build_cab_body, build_cab_dash, build_cab_controls (hd785.py).
Система координат — Godot (как в частях 1–3): x влево (борт кабины +), y вверх, z вперёд; перевод в Blender — mlib.B.

ИСТОЧНИКИ
  [Б] брошюра Komatsu HD785-7, стр. 7 (audit/salon/ref p7-000, p7-001): салон — светло-серые пластиковые панели;
      щиток приборов с круглыми шкалами под козырьком за рулём; слева от щитка — блок клавиш (2 ряда); справа — блок
      клавиш (верхний ряд: клавиша, прикуриватель; средний ряд — 6 мест), правее — проём дисплея и две вертикальные
      клавиши; на верху панели — двойная решётка по центру и одиночная справа; справа — крышка с надписью KOMATSU
      и под ней открытая полка; в центральной консоли — пульт кондиционера, ниже — радио; слева от пульта — замок
      зажигания; под правой частью панели — чёрная крышка с косыми жалюзи; руль — три спицы (две вверху, одна внизу),
      большая центральная накладка; колонка — светло-серый кожух у руля и чёрная стойка до пола; педали — две,
      чёрные, рифлёные, напольные (тормоз — слева, акселератор — справа от тормоза); консоль между сиденьями —
      спереди рычаг переключения передач с кулисой, сзади короб-подлокотник с крышкой; сиденье оператора — тёмная
      ткань, высокая спинка, подголовник; сиденье инструктора — светло-серое; пол — чёрный рифлёный коврик;
      обшивка дверей — светло-серая с подлокотником и ручкой.
  [К] каталог LinkOne K0200 (zdata.json; рисунки 296028 «Dashboard 1/2» — стальной каркас панели 561-86-88210 на раме
      пола, 6 болтов к раме; 296029 «Dashboard 2/2» — крышки: 1 (56B-54-15912) лицевая с проёмами щитка и клавиш,
      2 пепельница, 3 (561-54-15920) рамка правой части с проёмами крышки и полки, 4 (56B-54-15972) крышка, 5
      (56B-54-15932) верхняя крышка с козырьком щитка и решёткой 6, 7 (56B-54-15942) верхняя правая с решёткой 8,
      9 (569-54-85951) левая торцевая, 10 (569-54-85961) правая торцевая, 14 решётка (20Y-979-2161) двойная;
      296004A/296007 обшивка дверей — 7 (561-54-84124 / 561-54-84523) панель с подлокотником, 15 ручка, 8 карман,
      11/12 решётка с заслонкой, 22 (561-54-84271) накладка порога; 296044 консоль — 1 стальной короб 561-54-85210,
      5 кожух 56B-54-15622 (низкая передняя часть с кулисой, высокая задняя — подлокотник), 9 крышка 56B-54-15631
      на петлях 10, 29 пластина кулисы, 25–27 рычаг, рукоятка, кнопка, 37/39 клавиши на уступе; 296047 сиденье
      инструктора — 4 тумба 561-07-87740 на раме пола, 8 короб 561-07-87350 в проёме тумбы, 11 пластина 561-54-85730,
      1 складное сиденье 561-57-81300, 20 ремень; 296046 задняя обшивка — 1 панель 561-06-86113, 15 левая панель
      561-06-86123, 12/22 съёмные крышки люков 561-06-86151 / 561-06-86160 с барашками; 296036/296037 колонка, кожухи
      561-40-85371/85381, стойка 56E-40-23360, кронштейн 56E-40-23351, руль 56B-40-13110, кнопка 56B-40-13150,
      переключатели колонки 561-06-86703).
  [И] игра game/scripts/sim/haul_truck.gd, TRAINER_SEAT: центр руля (2,21; 3,99; 3,68), вектор «вверх» в плоскости
      руля (0; 0,79; 0,62), радиус обода 0,21; бедро сиденья инструктора (1,47; 3,71; 3,24); пол 3,28 — посадка
      персонажей в игре, ось сиденья оператора совпадает с осью руля x 2,21.
  [Р] каркас кабины (hd785_cab_body.py): CX0 1,14; CX1 2,71; CZ0 2,165; CZ1 4,36; пол 3,27; лобовое стекло — низ
      (z 4,252; y 3,72), верх (3,996; 4,52); задняя стенка — плоскость заднего стекла z = 2,2685 + 0,383·(y − 3,27);
      двери z 3,13…3,82, y 3,40…4,52, обвязка 50 мм; крыша — рельсы y 4,60…4,685, листы 4,685.

ОЦЕНКИ (размеров в источниках нет): все размеры и толщины крышек (пластик 3 мм), каркаса панели и тумб (сталь 2 мм),
форма профиля панели (по брошюре), положения клавиш (по брошюре), сиденья — размеры по типу (подушка 0,47 × 0,49 м,
спинка 0,48 × 0,58 м), наклон спинки 12°, ход колонки — нет.

РАСХОЖДЕНИЯ И ОТКРЫТЫЕ ВОПРОСЫ (НЕТ ДАННЫХ):
  – проём дисплея справа от блока клавиш: на фото [Б] экран; позиция каталога в рисунках кабины не найдена — проём
    оставлен тёмным, прибор не ставится;
  – слева от колонки на фото [Б] плоская площадка с точками (подставка для ноги?) и красная деталь — в рисунках
    кабины не найдены, не моделируются;
  – тормозной клапан 561-43-86130 (с педалью) стоит в нише для ног, его штуцеры, кольца и шланги (296021–296023)
    пока остаются под палубой (часть 3) — трасса тормозных трубок по схеме мануала не снята;
  – точные места крепежа (болты, винты, шайбы), кронштейнов и жгутов: рисунки разнесённые, координат нет — эти
    позиции убраны внутрь своего узла (полости CAV), снаружи не видны; при разборке в игре снимаются вместе с узлом;
  – рычаг управления разгрузкой — на консоли со стороны оператора, впереди подлокотника (по фото p7-000), сторона
    в каталоге не указана.

ПРОВЕРКА (15.12.2026, стенд: части 1–4 в пустой сцене, пересечения треугольников BVH по всем объектам салона):
  детали салона между собой и с каркасом — 0 пар (было 90 до переработки); остаются 15 пар каркаса кабины части 1
  со стёклами, табличками, листами крыши и корпусами дверей — касания по кромкам проёмов (глубина 0 мм); для пары
  «каркас × корпус двери» тест «внутри/снаружи» даёт 4 и 473 мм, но он ненадёжен на перекрывающихся коробах каркаса —
  НЕ РАЗОБРАНО (часть 1, не в этом модуле). Мелких позиций в полостях 1494; не поместившиеся в полость своего узла
  ушли в соседнюю (печать CAB_FIT: «в соседнюю полость»), в основном детали дверей (полость двери 4 см) — за заднюю
  обшивку; это ОЦЕНКА размещения, а не место на машине.

ВЕС: позиции SHOW — объём новой формы × плотность (сталь 7850, пластик 1200, резина 1150, пенополиуретан 40 кг/м³ —
ОЦЕНКА); остальные позиции — вес частей 1–3 без изменений (переносятся целиком).
"""
import math
import re

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import mlib
from mlib import B

STEEL, PLASTIC, RUBBER, FOAM, GLASS = 7850.0, 1200.0, 1150.0, 40.0, 2500.0
FL = 3.27
CX0, CX1, CZ0, CZ1 = 1.14, 2.71, 2.165, 4.36
EPS = 0.0005                 # зазор посадки «на поверхность» (м)
T = 0.003                    # пластиковая крышка, м — ОЦЕНКА
TS = 0.002                   # стальной лист каркаса/тумбы, м — ОЦЕНКА

# ---- посадка [И]
OX = 2.21                    # ось руля и сиденья оператора
AX = 1.47                    # ось сиденья инструктора
HUB = Vector((2.21, 3.99, 3.68))
_U = Vector((0.0, 0.79, 0.62)).normalized()      # «вверх» в плоскости руля
NW = Vector((0.0, _U.z, -_U.y))                   # ось колонки, к водителю (перпендикуляр плоскости руля)
WR = 0.205                   # радиус осевой линии обода (игра: 0,21 — по наружной кромке)

# ---- панель приборов: профиль (z, y) [Б]; каркас 561-86-88210 [К]
DFR = dict(x0=1.176, x1=2.676, y0=FL + EPS, y1=3.70, z0=4.08, z1=4.345)
TOP0 = [(4.232, 3.738), (4.12, 3.785), (4.00, 3.825), (3.95, 3.836), (3.928, 3.826), (3.922, 3.80)]
HOOD0 = [(4.232, 3.738), (4.15, 3.83), (4.09, 3.925), (4.03, 3.962), (3.985, 3.966), (3.966, 3.956), (3.961, 3.935)]
FACE0 = [(3.92221, 3.798), (3.948, 3.545), (3.956, 3.53), (3.966, 3.522), (4.074, 3.522)]   # верх — на 2 мм ниже кромки верхней крышки
X_L = (2.42, 2.682)          # левое крыло (блок клавиш слева от щитка)
X_O = (2.00, 2.42)           # ниша колонки и щиток (оператор); козырёк — над ней
X_C = (1.62, 2.00)           # центр: блок клавиш, проём дисплея
X_R = (1.172, 1.6195)        # правая часть: крышка, полка
X_ST = (1.64, 1.92)          # центральная стойка до пола (пульт кондиционера, радио)
Z_REC = 4.035                # плоскость ниши колонки
ZST = 3.957                  # лицевая плита центральной стойки (z 3,957…3,960)

# ---- консоль [К 296044, Б]
CON_X = (1.715, 1.945)
CON_P = [(3.06, FL + EPS), (3.944, FL + EPS), (3.944, 3.36), (3.62, 3.36), (3.56, 3.56), (3.42, 3.56), (3.42, 3.78),
         (3.06, 3.78)]        # силуэт (z, y): низкий перед (кулиса), уступ с клавишами, средняя площадка, короб-подлокотник

# ---- полости для мелких позиций (Godot, x0..x1, y0..y1, z0..z1) — внутри закрытых оболочек узлов
CAV = {
    "DASH": (1.722, DFR["x1"] - TS - 0.002, FL + EPS + TS + 0.002, DFR["y1"] - TS - 0.002, DFR["z0"] + TS + 0.002, DFR["z1"] - TS - 0.002),
    "ACU": (1.207, 1.703, 3.297, 3.653, 4.107, 4.318),
    "CONS": (1.733, 1.927, FL + EPS + T + 0.001 + TS + 0.001, 3.536, 3.083, 3.542),
    "CONS_HI": (1.731, 1.929, 3.546, 3.762, 3.076, 3.404),
    "CONS_LO": (1.733, 1.927, FL + EPS + T + 0.001 + TS + 0.001, 3.328, 3.55, 3.917),
    "OPS": (OX - 0.19, OX + 0.19, 3.31, 3.435, 3.06, 3.48),
    "AUX": (1.262, 1.678, FL + EPS + TS + 0.002, 3.436, 3.044, 3.476),
    "DOOR_L": (2.6625, 2.7045, 3.4325, 3.7435, 3.1625, 3.7995),
    "DOOR_R": (1.1455, 1.1875, 3.4325, 3.7435, 3.1625, 3.7995),
    "ROOF": (1.17, 2.68, 4.636, 4.682, 2.84, 3.93),
    "REAR_LO": (1.19, 2.66, FL + 0.004, 3.445, 2.342, 2.516),
    "REAR_HI": (1.19, 2.66, 3.449, 3.682, 2.431, 2.516),
}

# рисунок → полость для его мелких позиций (крепёж, уплотнения, кронштейны, жгуты, внутренние детали)
FIG_CAV = {
    "K0200-296002A": "DOOR_L", "K0200-296003": "DOOR_L", "K0200-296004A": "DOOR_L",
    "K0200-296005": "DOOR_R", "K0200-296006": "DOOR_R", "K0200-296007": "DOOR_R",
    "K0200-296008": "REAR_LO", "K0200-296009": "ROOF", "K0200-296010": "ROOF", "K0200-296011": "DASH",
    "K0200-296012": "ROOF", "K0200-296013": "ROOF", "K0200-296014": "ROOF", "K0200-296016": "REAR_LO",
    "K0200-296017": "ROOF", "K0200-296018": "REAR_LO",
    "K0200-296024": "ACU", "K0200-296025": "ACU", "K0200-296026": "DASH", "K0200-296027": "AUX",
    "K0200-296028": "DASH", "K0200-296029": "DASH", "K0200-296030": "DASH", "K0200-296031": "DASH",
    "K0200-296032": "DASH", "K0200-296033": "DASH", "K0200-296034": "DASH", "K0200-296035": "DASH",
    "K0200-296036": "DASH", "K0200-296037": "DASH", "K0200-296039A": "OPS", "K0200-296040": "OPS",
    "K0200-296041": "CONS", "K0200-296042": "CONS", "K0200-296043": "CONS", "K0200-296044": "CONS",
    "K0200-296045": "REAR_LO", "K0200-296046": "REAR_LO", "K0200-296047": "AUX", "K0200-296020": "DASH",
    "K0200-296019": "DASH",
}
# позиции, которые остаются как есть (места и вид частей 1–3): каркас, стёкла, листы крыши, наружные детали
KEEP = {("K0200-296001", "(без номера) Cab Body Assembly"), ("K0200-296009", "569-95-82311"),
        ("K0200-296009", "569-54-8A171"), ("K0200-296009", "561-54-83151"), ("K0200-296009", "561-54-83161"),
        ("K0200-296002A", "569-54-84311"), ("K0200-296002A", "561-54-84283"), ("K0200-296005", "56E-54-24333"),
        ("K0200-296005", "56E-54-24343"), ("K0200-296012", "561-54-85810"), ("K0200-296012", "561-54-85821"),
        ("K0200-296015", "09690-P0900"), ("K0200-296038", "56B-93-11260"), ("K0200-296002A", "14X-911-1330"),
        ("K0200-296005", "14X-911-1330")}
KEEP_FIGS = {"K0200-296021", "K0200-296022", "K0200-296023"}      # тормозные клапаны и шланги под палубой (часть 3)


# ================================================================ геометрия (координаты Godot)
def _vol(bm):
    v = 0.0
    for f in bm.faces:
        p = [x.co for x in f.verts]
        for i in range(1, len(p) - 1):
            v += p[0].dot(p[i].cross(p[i + 1])) / 6.0
    return abs(v)


def _area(r):
    return sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r))) / 2.0


def fillet(pts, r, n=6, closed=False):
    """Скругление углов ломаной (u, v): каждый внутренний угол — квадратичная кривая Безье с касанием на расстоянии
    до r (не больше 0,45 длины прилегающих отрезков)."""
    P = [Vector(p) for p in pts]
    m = len(P)
    out = []
    rng = range(m) if closed else range(m)
    for i in rng:
        if not closed and (i == 0 or i == m - 1):
            out.append(P[i])
            continue
        a, p, c = P[i - 1], P[i], P[(i + 1) % m]
        la, lc = (p - a).length, (c - p).length
        if la < 1e-9 or lc < 1e-9:
            out.append(p)
            continue
        da, dc = (p - a) / la, (c - p) / lc
        if abs(da.x * dc.y - da.y * dc.x) < 1e-4:
            out.append(p)
            continue
        ang = math.acos(max(-1.0, min(1.0, -da.dot(dc))))
        t = min(r / max(math.tan(ang / 2), 1e-3), 0.45 * la, 0.45 * lc)
        A, C = p - da * t, p + dc * t
        for k in range(n + 1):
            s = k / n
            out.append(A * (1 - s) ** 2 + p * 2 * (1 - s) * s + C * s * s)
    return [(q.x, q.y) for q in out]


def resample(pts, n):
    """Ломаная → n точек, равномерно по длине."""
    P = [Vector(p) for p in pts]
    L = [0.0]
    for i in range(1, len(P)):
        L.append(L[-1] + (P[i] - P[i - 1]).length)
    out = []
    for k in range(n):
        s = L[-1] * k / (n - 1)
        j = max(1, min(len(P) - 1, next((i for i in range(1, len(L)) if L[i] >= s - 1e-12), len(L) - 1)))
        t = (s - L[j - 1]) / max(L[j] - L[j - 1], 1e-12)
        q = P[j - 1].lerp(P[j], t)
        out.append((q.x, q.y))
    return out


def offset_poly(poly, d):
    """Смещение замкнутого многоугольника внутрь на d (митра; для малых d)."""
    P = [Vector(p) for p in poly]
    if _area(poly) < 0:
        P = P[::-1]
    m = len(P)
    out = []
    for i in range(m):
        a, p, c = P[i - 1], P[i], P[(i + 1) % m]
        d1 = (p - a).normalized()
        d2 = (c - p).normalized()
        n1 = Vector((-d1.y, d1.x))
        n2 = Vector((-d2.y, d2.x))
        nm = (n1 + n2)
        if nm.length < 1e-9:
            nm = n1
        nm.normalize()
        out.append(p + nm * (d / max(nm.dot(n1), 0.35)))
    return [(q.x, q.y) for q in out]


def _frame(o, U, V, W):
    return Vector(o), Vector(U).normalized(), Vector(V).normalized(), Vector(W).normalized()


def _mesh_from(verts, faces):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def s_prism(outer, holes, fr, d0, d1):
    """Многоугольник (с отверстиями) в плоскости (U, V) рамки fr = (o, U, V, W), выдавленный по W от d0 до d1."""
    o, U, V, W = fr
    rings = [list(outer)] + [list(h) for h in (holes or [])]
    if _area(rings[0]) < 0:
        rings[0] = rings[0][::-1]
    for i in range(1, len(rings)):
        if _area(rings[i]) > 0:
            rings[i] = rings[i][::-1]
    pts = [p for r in rings for p in r]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in r] for r in rings])
    bm = bmesh.new()
    P = [o + U * u + V * v for u, v in pts]
    a = [bm.verts.new(p + W * d0) for p in P]
    b = [bm.verts.new(p + W * d1) for p in P]
    for i, j, k in tris:
        bm.faces.new((a[k], a[j], a[i]))
        bm.faces.new((b[i], b[j], b[k]))
    s = 0
    for r in rings:
        m = len(r)
        for k in range(m):
            i, j = s + k, s + (k + 1) % m
            try:
                bm.faces.new((a[i], a[j], b[j], b[i]))
            except ValueError:
                pass
        s += m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


FX = ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0))     # (z, y) → выдавливание по x
FZ = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))     # (x, y) → по z
FY = ((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))     # (x, z) → по y


def s_px(poly_zy, x0, x1, holes=None):
    return s_prism(poly_zy, holes, _frame(*FX), x0, x1)


def s_pz(poly_xy, z0, z1, holes=None):
    return s_prism(poly_xy, holes, _frame(*FZ), z0, z1)


def s_py(poly_xz, y0, y1, holes=None):
    return s_prism(poly_xz, holes, _frame(*FY), y0, y1)


def ribbon(line, t, side=1):
    """Открытая ломаная (u, v) → многоугольник толщиной t (смещение влево по ходу · side) — тонкая отливка."""
    n = len(line)
    off = []
    for i in range(n):
        a = Vector(line[max(i - 1, 0)])
        b = Vector(line[min(i + 1, n - 1)])
        d = (b - a).normalized()
        nl = Vector((-d.y, d.x)) * side
        if 0 < i < n - 1:
            d1 = (Vector(line[i]) - Vector(line[i - 1])).normalized()
            d2 = (Vector(line[i + 1]) - Vector(line[i])).normalized()
            n1 = Vector((-d1.y, d1.x)) * side
            m = (n1 + Vector((-d2.y, d2.x)) * side).normalized()
            nl = m / max(m.dot(n1), 0.3)
        off.append(Vector(line[i]) + nl * t)
    return [tuple(p) for p in line] + [tuple(p) for p in off[::-1]]


def s_loft_x(sections):
    """Тело по сечениям [(x, многоугольник (z, y))] с одинаковым числом вершин: боковые грани между соседними
    сечениями, торцы — первое и последнее сечение."""
    m = len(sections[0][1])
    verts, faces = [], []
    for x, poly in sections:
        verts += [Vector((x, y, z)) for z, y in poly]
    for k in range(len(sections) - 1):
        a, b = k * m, (k + 1) * m
        for i in range(m):
            j = (i + 1) % m
            faces.append((a + i, a + j, b + j, b + i))
    for k in (0, len(sections) - 1):
        poly = sections[k][1]
        for tri in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in poly]]):
            faces.append(tuple(k * m + t for t in tri))
    return _mesh_from(verts, faces)


def s_round_extrude(poly_zy, x0, x1, r, n=5):
    """Многоугольник (z, y), выдавленный по x со скруглёнными боковыми рёбрами радиуса r (сечения со смещением внутрь)."""
    secs = []
    for k in range(n + 1):
        a = math.pi / 2 * k / n
        secs.append((x0 + r * (1 - math.sin(a)), offset_poly(poly_zy, r * (1 - math.cos(a)))))
    for k in range(n, -1, -1):
        a = math.pi / 2 * k / n
        secs.append((x1 - r * (1 - math.sin(a)), offset_poly(poly_zy, r * (1 - math.cos(a)))))
    secs.sort(key=lambda s: s[0])
    out = [secs[0]]
    for s in secs[1:]:
        if s[0] - out[-1][0] > 1e-6:
            out.append(s)
    return s_loft_x(out)


def s_hollow(outer_bm, inner_bm):
    """Оболочка: наружная поверхность и внутренняя с обратными гранями (объём = наружный − внутренний)."""
    bmesh.ops.reverse_faces(inner_bm, faces=inner_bm.faces)
    vm = {}
    for v in inner_bm.verts:
        vm[v] = outer_bm.verts.new(v.co)
    for f in inner_bm.faces:
        try:
            outer_bm.faces.new([vm[v] for v in f.verts])
        except ValueError:
            pass
    inner_bm.free()
    outer_bm.normal_update()
    return outer_bm


def s_box(c, s):
    c = Vector(c)
    h = Vector(s) / 2
    return s_px([(c.z - h.z, c.y - h.y), (c.z + h.z, c.y - h.y), (c.z + h.z, c.y + h.y), (c.z - h.z, c.y + h.y)],
                c.x - h.x, c.x + h.x)


def s_b(x0, x1, y0, y1, z0, z1):
    return s_box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


def s_rbox(c, s, r, seg=4):
    bm = s_box(c, s)
    r = min(r, min(s) / 2 - 1e-4)
    if r > 1e-4:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=r, segments=seg, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def s_shell(x0, x1, y0, y1, z0, z1, t, open_top=False, skip=()):
    """Тонкостенный короб: стенки толщины t внутрь габарита; плиты не пересекаются. skip — стенки без листа
    ('x0', 'x1', 'z0', 'z1'); open_top — без верха."""
    yt = y1 - (0 if open_top else t)
    out = [s_b(x0, x1, y0, y0 + t, z0, z1)]
    if "x0" not in skip:
        out.append(s_b(x0, x0 + t, y0 + t, yt, z0, z1))
    if "x1" not in skip:
        out.append(s_b(x1 - t, x1, y0 + t, yt, z0, z1))
    xa = x0 if "x0" in skip else x0 + t
    xb = x1 if "x1" in skip else x1 - t
    if "z0" not in skip:
        out.append(s_b(xa, xb, y0 + t, yt, z0, z0 + t))
    if "z1" not in skip:
        out.append(s_b(xa, xb, y0 + t, yt, z1 - t, z1))
    if not open_top:
        out.append(s_b(x0, x1, y1 - t, y1, z0, z1))
    return out


def s_rev(c, a, prof, seg=32):
    """Тело вращения: замкнутый профиль [(r, s)] вдоль оси a от точки c."""
    a = Vector(a).normalized()
    h = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = a.cross(h).normalized()
    w = a.cross(u).normalized()
    c = Vector(c)
    bm = bmesh.new()
    rings = []
    for r, s in prof:
        r = max(r, 1e-4)
        rings.append([bm.verts.new(c + a * s + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r)
                      for k in range(seg)])
    for i in range(len(prof)):
        A, Bq = rings[i], rings[(i + 1) % len(prof)]
        for k in range(seg):
            try:
                bm.faces.new((A[k], A[(k + 1) % seg], Bq[(k + 1) % seg], Bq[k]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def s_cyl(p0, p1, r, seg=32):
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    return s_rev(p0, p1 - p0, [(0, 0), (r, 0), (r, L), (0, L)], seg)


def s_tube(p0, p1, ro, ri, seg=32):
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    return s_rev(p0, p1 - p0, [(ri, 0), (ro, 0), (ro, L), (ri, L)], seg)


def s_torus(c, a, R, r, n1=96, n2=20):
    a = Vector(a).normalized()
    h = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = a.cross(h).normalized()
    w = a.cross(u).normalized()
    c = Vector(c)
    g = []
    verts, faces = [], []
    for i in range(n1):
        th = 2 * math.pi * i / n1
        rd = u * math.cos(th) + w * math.sin(th)
        for j in range(n2):
            ph = 2 * math.pi * j / n2
            verts.append(c + rd * (R + r * math.cos(ph)) + a * (r * 1.12 * math.sin(ph)))
    for i in range(n1):
        for j in range(n2):
            i1, j1 = (i + 1) % n1, (j + 1) % n2
            faces.append((i * n2 + j, i * n2 + j1, i1 * n2 + j1, i1 * n2 + j))
    return _mesh_from(verts, faces)


def s_hull_box(c, U, V, W, su, sv, sw, r=0.0):
    """Короб в произвольной рамке (центр c, оси U, V, W, полные размеры); r — скругление рёбер."""
    bm = s_rbox((0, 0, 0), (su, sv, sw), r) if r > 0 else s_box((0, 0, 0), (su, sv, sw))
    m = Matrix((tuple(Vector(U).normalized()) + (0,), tuple(Vector(V).normalized()) + (0,),
                tuple(Vector(W).normalized()) + (0,), (0, 0, 0, 1))).transposed()
    m.translation = Vector(c)
    bm.transform(m)
    return bm


def s_pillow(c, U, V, W, a, b, h, rh, bump=None, n=5.0, M=72, K=9, KR=7, rb=0.004):
    """Подушка (сиденье, спинка, подголовник, крышка): план — суперэллипс с полуосями a (по U) и b (по W),
    показатель n (скруглённый прямоугольник); высота h по V от основания c; верхняя кромка скруглена радиусом rh
    (по плану и по высоте), нижняя — rb. bump(u, w) — добавка к высоте (валики, поясничный упор). Замкнутая сетка."""
    c = Vector(c)
    U, V, W = Vector(U).normalized(), Vector(V).normalized(), Vector(W).normalized()
    bump = bump or (lambda u, w: 0.0)

    def edge(phi):
        cs, sn = math.cos(phi), math.sin(phi)
        return Vector((a * math.copysign(abs(cs) ** (2 / n), cs), b * math.copysign(abs(sn) ** (2 / n), sn)))

    def P(u, w, y):
        return c + U * u + W * w + V * y

    verts, faces = [], []
    H0 = h + bump(0.0, 0.0)
    verts.append(P(0, 0, H0))                                  # центр верха
    rings = []
    E = [edge(2 * math.pi * j / M) for j in range(M)]
    for k in range(1, K + 1):                                  # верх до начала скругления
        s = k / K
        ring = []
        for e in E:
            L = e.length
            q = e * (s * max(L - rh, 0.0) / L)
            ring.append(P(q.x, q.y, h + bump(q.x, q.y)))
        rings.append(ring)
    for k in range(1, KR + 1):                                 # скругление верхней кромки
        al = math.pi / 2 * k / KR
        ring = []
        for e in E:
            L = e.length
            q = e * ((L - rh + rh * math.sin(al)) / L)
            hb = h + bump(q.x, q.y)
            ring.append(P(q.x, q.y, hb - rh + rh * math.cos(al)))
        rings.append(ring)
    ring = []
    for e in E:                                                # боковина вниз, низ со скруглением rb
        L = e.length
        ring.append(P(e.x, e.y, rb))
    rings.append(ring)
    ring = []
    for e in E:
        L = e.length
        q = e * ((L - rb) / L)
        ring.append(P(q.x, q.y, 0.0))
    rings.append(ring)
    base = 1
    for ring in rings:
        verts += ring
    for j in range(M):                                         # веер центра
        faces.append((0, base + j, base + (j + 1) % M))
    for k in range(len(rings) - 1):
        a0, b0 = base + k * M, base + (k + 1) * M
        for j in range(M):
            j1 = (j + 1) % M
            faces.append((a0 + j, b0 + j, b0 + j1, a0 + j1))
    verts.append(P(0, 0, 0.0))                                 # центр низа
    cb = len(verts) - 1
    last = base + (len(rings) - 1) * M
    for j in range(M):
        faces.append((cb, last + (j + 1) % M, last + j))
    return _mesh_from(verts, faces)


def s_pillow_skin(c, U, V, W, a, b, h, rh, t, bump=None, **kw):
    """Чехол толщины t: наружная подушка минус внутренняя (меньше на t по плану, по верху и по низу)."""
    V = Vector(V).normalized()
    outer = s_pillow(c, U, V, W, a, b, h, rh, bump, **kw)
    inner = s_pillow(Vector(c) + V * t, U, V, W, a - t, b - t, h - 2 * t, max(rh - t, 0.004), bump, **kw)
    return s_hollow(outer, inner)


def s_loft(stations):
    """Тело по сечениям [(центр, ось U, ось V, многоугольник (u, v))] с одинаковым числом вершин; торцы закрыты."""
    m = len(stations[0][3])
    verts, faces = [], []
    for c, U, V, poly in stations:
        c, U, V = Vector(c), Vector(U).normalized(), Vector(V).normalized()
        verts += [c + U * u + V * v for u, v in poly]
    for k in range(len(stations) - 1):
        a, b = k * m, (k + 1) * m
        for i in range(m):
            j = (i + 1) % m
            faces.append((a + i, a + j, b + j, b + i))
    for k in (0, len(stations) - 1):
        for tri in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in stations[k][3]]]):
            faces.append(tuple(k * m + t for t in tri))
    return _mesh_from(verts, faces)


def rrect(w, h, r, n=4):
    """Скруглённый прямоугольник w × h (центр в 0), радиус r, n точек на дугу."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def s_grid(G, close_u=False):
    """Поверхность-решётка G[i][j] → грани (без толщины)."""
    nu, nv = len(G), len(G[0])
    verts = [p for row in G for p in row]
    faces = []
    for i in range(nu - (0 if close_u else 1)):
        i1 = (i + 1) % nu
        for j in range(nv - 1):
            faces.append((i * nv + j, i1 * nv + j, i1 * nv + j + 1, i * nv + j + 1))
    return verts, faces


# ================================================================ объекты сцены
class _Mats:
    def __init__(self, M):
        self.M = dict(M)
        add = {
            "trim": ("cab_plastic_grey", (0.42, 0.43, 0.43), 0.62),        # светло-серый пластик салона [Б]
            "dark": ("cab_plastic_dark", (0.03, 0.03, 0.032), 0.55),
            "fab_d": ("cab_fabric_grey", (0.055, 0.058, 0.062), 0.97),     # ткань сиденья оператора [Б]
            "fab_l": ("cab_fabric_light", (0.36, 0.37, 0.37), 0.95),      # ткань сиденья инструктора [Б]
            "lcd": ("cab_lcd", (0.01, 0.012, 0.016), 0.12),
            "dial": ("cab_dial", (0.80, 0.80, 0.78), 0.4),
            "red": ("cab_red", (0.65, 0.06, 0.04), 0.5),
            "liner": ("cab_headliner", (0.48, 0.48, 0.46), 0.95),
            "floor": ("cab_floor_mat", (0.022, 0.022, 0.024), 0.8),         # чёрный рифлёный коврик пола [Б]
        }
        for k, (nm, col, rough) in add.items():
            self.M.setdefault(k, mlib.mat(nm, col, rough))

    def __getitem__(self, k):
        return self.M[k]


RHO = {"steel": STEEL, "black": RUBBER, "rubber": RUBBER, "trim": PLASTIC, "dark": PLASTIC, "fab_d": PLASTIC,
       "fab_l": PLASTIC, "lcd": GLASS, "dial": PLASTIC, "red": PLASTIC, "liner": PLASTIC, "glass": GLASS, "floor": RUBBER,
       "foam": FOAM, "foam_l": FOAM, "steel_light": STEEL, "chrome": STEEL}
MAT_OF = {"foam": "fab_d", "foam_l": "fab_l"}          # пенополиуретан внутри чехла — цвет ткани (не виден)


class Part:
    """Новая форма позиции: список (bmesh в Godot, материал, плотность)."""

    def __init__(self):
        self.s = []

    def add(self, bms, mat, rho=None):
        if isinstance(bms, bmesh.types.BMesh):
            bms = [bms]
        for b in bms:
            self.s.append((b, mat, RHO[mat] if rho is None else rho))
        return self


def _key(o):
    p = o.name.split("@")
    if len(p) < 3:
        return None
    return re.sub(r"\.\d{3}$", "", p[2]), p[1]


def _gbb(o):
    """Габарит объекта в координатах Godot: (lo, hi)."""
    mw = o.matrix_world
    vs = [mw @ v.co for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.z for v in vs), -max(v.y for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.z for v in vs), -min(v.y for v in vs)))
    return lo, hi


def _put(o, part, MT):
    """Заменить сетку объекта новой формой; вес = Σ объём × плотность. Гладкое затенение, острые рёбра > 40°."""
    bm = bmesh.new()
    mats, mass = [], 0.0
    for b, mk, rho in part.s:
        mass += _vol(b) * rho
        mname = MAT_OF.get(mk, mk)
        if mname not in mats:
            mats.append(mname)
        mi = mats.index(mname)
        vm = {}
        for v in b.verts:
            vm[v] = bm.verts.new(B(v.co.x, v.co.y, v.co.z))
        for f in b.faces:
            try:
                nf = bm.faces.new([vm[v] for v in f.verts])
                nf.material_index = mi
            except ValueError:
                pass
        b.free()
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(40):
            e.smooth = False
    me = bpy.data.meshes.new(o.name)
    bm.to_mesh(me)
    bm.free()
    for mk in mats:
        me.materials.append(MT[mk])
    old = o.data
    o.data = me
    o.matrix_world = Matrix.Identity(4)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    o["mass"] = float(mass)
    o["fit"] = "hd785_cab_fit: место и форма по [Б]/[К] (ОЦЕНКА размеров)"


def _move(o, fn):
    """Перенести вершины объекта функцией fn(Godot Vector) → Godot Vector (матрица объекта — единичная)."""
    mw = o.matrix_world.copy()
    me = o.data
    for v in me.vertices:
        w = mw @ v.co
        g = fn(Vector((w.x, w.z, -w.y)))
        v.co = mw.inverted() @ B(g.x, g.y, g.z)
    me.update()


# ================================================================ панель приборов
TOPF = fillet(TOP0, 0.025, 8)
HOODF = fillet(HOOD0, 0.03, 8)
FACEF = fillet(FACE0, 0.012, 6)
NPROF = 64
TOPR, HOODR = resample(TOPF, NPROF), resample(HOODF, NPROF)
N_FACE = Vector((0, -0.102, -1)).normalized()       # нормаль лицевой крышки (к кабине)
T_FACE = Vector((0, 1, -0.102)).normalized()        # касательная вдоль лицевой крышки вверх


def face_z(y):
    """Лицевая поверхность (первый, прямой отрезок FACE0): z при данном y."""
    return 3.922 + (3.80 - y) * (3.948 - 3.922) / (3.80 - 3.545)


def top_at(z):
    """Верхняя поверхность TOPF при данном z: точка y и касательная (0, dy, dz) к кабине."""
    for i in range(len(TOPF) - 1):
        (za, ya), (zb, yb) = TOPF[i], TOPF[i + 1]
        if min(za, zb) - 1e-9 <= z <= max(za, zb) + 1e-9 and abs(zb - za) > 1e-9:
            t = (z - za) / (zb - za)
            d = Vector((0, yb - ya, zb - za)).normalized()
            return ya + t * (yb - ya), d
    raise ValueError(z)


def _bump_x(x):
    """Козырёк щитка: 0 вне X_O, 1 в середине; плавный подъём на 5 см у краёв ниши."""
    a0, a1, b1, b0 = X_O[0], X_O[0] + 0.05, X_O[1] - 0.05, X_O[1]
    if x <= a0 or x >= b0:
        return 0.0
    if a1 <= x <= b1:
        return 1.0
    s = (x - a0) / (a1 - a0) if x < a1 else (b0 - x) / (b0 - b1)
    return 0.5 - 0.5 * math.cos(math.pi * s)


def _on_face(x, y, w, h, depth, r=None):
    """Деталь на лицевой поверхности: короб в рамке поверхности, зазор 0,5 мм."""
    c = Vector((x, y, face_z(y))) + N_FACE * (0.0005 + depth / 2)
    return s_hull_box(c, (1, 0, 0), T_FACE, N_FACE, w, h, depth, min(w, h) * 0.15 if r is None else r)


def _arange(a, b, s):
    n = int(round((b - a) / s))
    return [a + (b - a) * k / n for k in range(n + 1)]


def dash_parts():
    """Панель приборов [К 296028/296029, Б]. Возвращает {(рисунок, номер): [Part, …]} по количеству."""
    P = {}
    f28, f29 = "K0200-296028", "K0200-296029"
    d = DFR
    # каркас 561-86-88210 — стальной короб на раме пола (рисунок — короб с проёмами; проёмы не моделируются)
    P[(f28, "561-86-88210")] = [Part().add(s_shell(d["x0"], d["x1"], d["y0"], d["y1"], d["z0"], d["z1"], TS), "steel")]
    # верхняя крышка 5 (56B-54-15932): одна отливка от центра до левого края; над щитком — козырёк (переход 5 см)
    xs = sorted(set([round(v, 5) for v in _arange(1.62, X_L[1], 0.02) + _arange(X_O[0], X_O[0] + 0.05, 0.005)
                     + _arange(X_O[1] - 0.05, X_O[1], 0.005)]))
    secs = []
    for x in xs:
        b = _bump_x(x)
        line = [(za + (zh - za) * b, ya + (yh - ya) * b) for (za, ya), (zh, yh) in zip(TOPR, HOODR)]
        secs.append((x, ribbon(line, T, side=1)))
    P[(f29, "56B-54-15932")] = [Part().add(s_loft_x(secs), "trim")]
    # верхняя правая крышка 7 (56B-54-15942)
    P[(f29, "56B-54-15942")] = [Part().add(s_px(ribbon(TOPR, T, side=1), X_R[0], X_R[1]), "trim")]
    # лицевая крышка 1 (56B-54-15912): левое крыло, центр, ниша колонки со стенками, центральная стойка до пола
    c1 = Part()
    pf = ribbon(FACEF, T, side=1)
    c1.add(s_px(pf, X_L[0], X_L[1]), "trim")
    c1.add(s_px(pf, X_C[0], X_C[1]), "trim")
    rec = fillet([(Z_REC, 3.695), (Z_REC, 3.522), (4.074, 3.522)], 0.012, 6)
    c1.add(s_px(ribbon(rec, T, side=1), X_O[0] + 0.004, X_O[1] - 0.004), "trim")
    wall = [(face_z(3.7975), 3.7975)] + [p for p in FACEF if 3.5255 < p[1] < 3.7975] + [(Z_REC + 0.003, 3.5255),
                                                                                        (Z_REC + 0.003, 3.7975)]
    for xa in (X_O[0] + 0.0005, X_O[1] - 0.0035):
        c1.add(s_px(wall, xa, xa + 0.003), "trim")
    hole = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    circ = lambda cx, cy, r: [(cx + r * math.cos(2 * math.pi * k / 32), cy + r * math.sin(2 * math.pi * k / 32)) for k in range(32)]
    c1.add(s_pz(hole(X_ST[0], FL + EPS, X_ST[1], 3.5215), ZST, ZST + 0.003,
                holes=[hole(1.6645, 3.4395, 1.8555, 3.4905), hole(1.6845, 3.3675, 1.8655, 3.4125), circ(1.895, 3.475, 0.0125)]), "trim")
    for xa in (X_ST[0] - 0.003, X_ST[1]):
        c1.add(s_px(hole(ZST, FL + EPS, 4.074, 3.5195), xa, xa + 0.003), "trim")
    # проём дисплея справа от блока клавиш [Б]: прибор в рисунках кабины не найден (НЕТ ДАННЫХ) — тёмная ниша крышки
    cdisp = Vector((1.693, 3.700, face_z(3.700))) + N_FACE * 0.0045
    c1.add(s_hull_box(cdisp, (1, 0, 0), T_FACE, N_FACE, 0.120, 0.150, 0.008, 0.004), "dark")
    c1.add(s_hull_box(cdisp + N_FACE * 0.0042, (1, 0, 0), T_FACE, N_FACE, 0.104, 0.128, 0.0005, 0.0002), "lcd")
    P[(f29, "56B-54-15912")] = [c1]
    # рамка правой части 3 (561-54-15920) с проёмом полки; крышка 4 (56B-54-15972) — над полкой
    c3 = Part()
    c3.add(s_px(ribbon([(face_z(3.798), 3.798), (face_z(3.575), 3.575)], T, 1), X_R[0], X_R[1]), "trim")
    low = fillet([(face_z(3.47), 3.47), (face_z(3.455), 3.455), (4.074, 3.452)], 0.006, 4)
    c3.add(s_px(ribbon(low, T, 1), X_R[0], X_R[1]), "trim")
    for xa, xb in ((X_R[0], 1.222), (1.568, X_R[1])):
        c3.add(s_px(ribbon([(face_z(3.575), 3.575), (face_z(3.47), 3.47)], T, 1), xa, xb), "trim")
    c3.add(s_b(1.2225, 1.5675, 3.4735, 3.4765, 3.958, 4.069), "trim")            # дно полки
    c3.add(s_b(1.2225, 1.5675, 3.4765, 3.5715, 4.066, 4.069), "trim")            # задняя стенка
    c3.add(s_b(1.2225, 1.5675, 3.5715, 3.5745, 3.953, 4.069), "trim")            # потолок
    for xa in (1.2225, 1.5645):
        c3.add(s_b(xa, xa + 0.003, 3.4765, 3.5715, 3.958, 4.066), "trim")
    P[(f29, "561-54-15920")] = [c3]
    cl = Vector((1.3965, 3.695, face_z(3.695))) + N_FACE * 0.0085
    lid = Part().add(s_hull_box(cl, (1, 0, 0), T_FACE, N_FACE, 0.398, 0.196, 0.016, 0.006), "trim")
    lid.add(s_hull_box(cl + N_FACE * 0.0085 + T_FACE * 0.072, (1, 0, 0), T_FACE, N_FACE, 0.19, 0.013, 0.0012, 0.0005), "dark")
    P[(f29, "56B-54-15972")] = [lid]
    # торцевые крышки 9 (569-54-85951) слева и 10 (569-54-85961) справа: контур профиля панели
    endp = list(FACEF) + [(4.074, 3.40), (4.345, 3.40), (4.345, 3.704), (4.236, 3.709)] + list(TOPF[:-1])
    P[(f29, "569-54-85951")] = [Part().add(s_px(endp, X_L[1] + 0.0005, X_L[1] + 0.0035), "trim")]
    P[(f29, "569-54-85961")] = [Part().add(s_px(endp, X_R[0] - 0.0035, X_R[0] - 0.0005), "trim")]
    # решётки на верхней поверхности (z 4,05, лицом вверх): 6 и 8 (22U-979-2381), 14 (20Y-979-2161) двойная
    def grille(x0, x1, zc=4.05):
        y, t3 = top_at(zc)
        n3 = Vector((0, -t3.z, t3.y)).normalized()
        if n3.y < 0:
            n3 = -n3
        c = Vector(((x0 + x1) / 2, y, zc))
        g = Part()
        g.add(s_hull_box(c + n3 * 0.002, (1, 0, 0), t3, n3, x1 - x0, 0.050, 0.003, 0.0012), "trim")
        for k in range(8):
            q = c + n3 * 0.0045 + t3 * (-0.0185 + k * 0.0053)
            g.add(s_hull_box(q, (1, 0, 0), t3, n3, x1 - x0 - 0.012, 0.0022, 0.002, 0.0006), "dark")
        return g
    P[(f29, "22U-979-2381")] = [grille(2.50, 2.64), grille(1.25, 1.42)]
    g14 = grille(1.70, 1.835)
    g14.s += grille(1.845, 1.98).s
    P[(f29, "20Y-979-2161")] = [g14]
    # пепельница 2 — под проёмом дисплея (рисунок 296029: в нижней правой части крышки 1)
    P[(f29, "YMGT169-00170A")] = [Part().add(_on_face(1.695, 3.585, 0.07, 0.03, 0.007, 0.004), "dark")]
    return P


def switch_parts():
    """Клавиши и приборы панели [К 296032, 296035, 296026, 296031; Б]."""
    P = {}
    f = "K0200-296032"
    def rock(x, y):
        p = Part().add(_on_face(x, y, 0.024, 0.042, 0.004, 0.002), "dark")
        c = Vector((x, y, face_z(y))) + N_FACE * 0.0045
        p.add(s_hull_box(c + N_FACE * 0.003, (1, 0, 0), T_FACE + N_FACE * 0.18, N_FACE, 0.018, 0.032, 0.005, 0.0015), "dark")
        p.add(s_hull_box(c + N_FACE * 0.0058 + T_FACE * 0.009, (1, 0, 0), T_FACE, N_FACE, 0.008, 0.004, 0.0006, 0.0002), "dial")
        return p
    cap = lambda x, y: Part().add(_on_face(x, y, 0.024, 0.042, 0.003, 0.002), "dark")
    # левый блок [Б]: 3 ряда × 4 места; 6 клавиш 23W-05-15850, 2 клавиши 15860, 3 заглушки 56B-06-16761 (296034)
    left = [(2.475 + 0.048 * i, y) for y in (3.745, 3.69, 3.635) for i in range(4)]
    P[(f, "23W-05-15850")] = [rock(*p) for p in left[:6]] + [rock(1.955, 3.755)]
    P[(f, "23W-05-15860")] = [rock(*p) for p in left[6:8]]
    P[("K0200-296034", "56B-06-16761")] = [cap(*p) for p in left[8:11]]
    P[("K0200-296033", "23W-05-15850")] = [rock(1.80, 3.755)]                 # обогрев стекла (296033)
    P[(f, "23W-05-15870")] = [rock(1.770, 3.735), rock(1.770, 3.680)]          # справа от проёма дисплея [Б]
    P[(f, "56B-06-16761")] = [cap(x, 3.688) for x in (1.905, 1.86, 1.815)]
    em = Part().add(_on_face(1.955, 3.688, 0.028, 0.046, 0.006, 0.002), "dark")
    em.add(_on_face(1.955, 3.703, 0.020, 0.012, 0.011, 0.002), "red")
    P[(f, "568-95-11361")] = [em]
    def knob(x, y, r, L, mat):
        p0 = Vector((x, y, face_z(y))) + N_FACE * 0.0005
        return s_rev(p0, N_FACE, [(0, 0), (r, 0), (r, L * 0.8), (r * 0.85, L), (0, L)], 40)
    lit = Part().add(knob(1.905, 3.755, 0.017, 0.006, "dark"), "dark")
    p0 = Vector((1.905, 3.755, face_z(3.755))) + N_FACE * 0.0065
    lit.add(s_rev(p0, N_FACE, [(0, 0), (0.012, 0), (0.012, 0.004), (0, 0.0045)], 40), "red")
    P[(f, "20Y-06-23472")] = [lit]
    P[(f, "569-06-61711")] = [Part().add(knob(1.85, 3.755, 0.011, 0.018, "dark"), "dark")]
    # замок зажигания 08086-40000 (сквозь плиту стойки) и втулка 56B-06-16810 — слева от пульта [Б]
    kz = ZST - 0.0005
    key = Part().add(s_cyl((1.895, 3.475, kz + 0.035), (1.895, 3.475, kz - 0.012), 0.0118, 40), "steel")
    key.add(s_hull_box((1.895, 3.475, kz - 0.022), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.004, 0.024, 0.02, 0.0015), "steel")
    P[(f, "08086-40000")] = [key]
    P[(f, "56B-06-16810")] = [Part().add(s_tube((1.895, 3.475, kz), (1.895, 3.475, kz - 0.006), 0.021, 0.0125, 48), "dark")]
    # щиток приборов 7831-46-7056 (296035): в нише под козырьком, лицом к водителю
    mon = Part()
    c0 = Vector((2.21, 3.80, 4.058))
    n = Vector((0, 0.25, -1)).normalized()
    t = Vector((0, 1, 0.25)).normalized()
    mon.add(s_hull_box(c0 + n * 0.012, (1, 0, 0), t, n, 0.29, 0.19, 0.035, 0.012), "dark")
    mon.add(s_hull_box(c0 - n * 0.020, (1, 0, 0), t, n, 0.26, 0.17, 0.030, 0.006), "dark")
    for (dx, dy, r) in ((-0.045, 0.008, 0.056), (0.075, 0.03, 0.034), (0.075, -0.045, 0.027), (-0.118, 0.032, 0.028)):
        p = c0 + Vector((dx, 0, 0)) + t * dy + n * 0.0295
        mon.add(s_cyl(p, p + n * 0.0015, r * 0.92, 64), "dial")
        mon.add(s_tube(p, p + n * 0.005, r, r * 0.92, 64), "trim")
        for k in range(11):                                  # деления шкалы
            ang = math.radians(225 - 27 * k)
            dv = Vector((math.cos(ang), 0, 0)) + t * math.sin(ang)
            mon.add(s_hull_box(p + n * 0.0018 + dv * r * 0.78, dv, dv.cross(n), n, r * 0.16, 0.0012, 0.0006), "dark")
        ang = math.radians(150)
        dv = Vector((math.cos(ang), 0, 0)) + t * math.sin(ang)
        mon.add(s_hull_box(p + n * 0.0025 + dv * r * 0.33, dv, dv.cross(n), n, r * 0.7, 0.0022, 0.0008), "red")
        mon.add(s_cyl(p + n * 0.0015, p + n * 0.0045, r * 0.08, 20), "dark")
    for k in range(6):
        p = c0 + Vector((-0.10 + 0.04 * k, 0, 0)) + t * (-0.075) + n * 0.0295
        mon.add(s_hull_box(p + n * 0.001, (1, 0, 0), t, n, 0.028, 0.014, 0.002, 0.0008), "lcd")
    P[("K0200-296035", "7831-46-7056")] = [mon]
    # пульт кондиционера 561-07-81142 (296026) и радио 56D-06-37130 (296031) — сквозь проёмы плиты стойки [Б]
    pz = ZST - 0.0005
    ac = Part().add(s_hull_box((1.76, 3.465, pz - 0.006), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.205, 0.058, 0.012, 0.003), "dark")
    ac.add(s_b(1.715, 1.805, 3.456, 3.478, pz - 0.0135, pz - 0.0118), "lcd")
    for k in range(4):
        for xb in (1.680, 1.825):
            q = Vector((xb + 0.012 * (k % 2), 3.452 + 0.012 * (k // 2), pz - 0.012))
            ac.add(s_cyl(q, q - Vector((0, 0, 0.004)), 0.0045, 24), "trim")
    ac.add(s_b(1.665, 1.855, 3.44, 3.49, pz - 0.001, pz + 0.09), "dark")
    P[("K0200-296026", "561-07-81142")] = [ac]
    rd = Part().add(s_hull_box((1.775, 3.39, pz - 0.005), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.18, 0.050, 0.010, 0.003), "dark")
    rd.add(s_b(1.73, 1.82, 3.385, 3.402, pz - 0.0115, pz - 0.0098), "lcd")
    for xb in (1.705, 1.845):
        q = Vector((xb, 3.39, pz - 0.010))
        rd.add(s_cyl(q, q - Vector((0, 0, 0.008)), 0.008, 32), "dark")
    rd.add(s_b(1.685, 1.865, 3.368, 3.412, pz - 0.001, pz + 0.105), "steel")
    P[("K0200-296031", "56D-06-37130")] = [rd]
    return P


# ================================================================ рулевая колонка и руль
def _box_shell_frame(c, U, V, W, su, sv, sw, t, skip=(), holes=None):
    """Тонкостенный короб в рамке (U, V, W). skip — грани без листа ((ось, знак)); holes — {(ось, знак): r}:
    круглое отверстие по центру грани."""
    U, V, W = Vector(U).normalized(), Vector(V).normalized(), Vector(W).normalized()
    ax = (U, V, W)
    S = (su, sv, sw)
    holes = holes or {}
    out = []
    for a in range(3):
        for sg in (-1, 1):
            if (a, sg) in skip:
                continue
            o = [i for i in range(3) if i != a]
            dims = [S[o[0]], S[o[1]]]
            if a >= 1:
                dims[0] -= 2 * t
            if a == 2:
                dims[1] -= 2 * t
            cc = Vector(c) + ax[a] * (sg * (S[a] / 2 - t / 2))
            outer = [(-dims[0] / 2, -dims[1] / 2), (dims[0] / 2, -dims[1] / 2), (dims[0] / 2, dims[1] / 2), (-dims[0] / 2, dims[1] / 2)]
            hl = []
            if (a, sg) in holes:
                r = holes[(a, sg)]
                hl = [[(r * math.cos(2 * math.pi * k / 32), r * math.sin(2 * math.pi * k / 32)) for k in range(32)]]
            out.append(s_prism(outer, hl, (cc - ax[a] * (t / 2), ax[o[0]], ax[o[1]], ax[a]), 0, t))
    return out


def _tube_shell(p0, p1, U, V, su, sv, t):
    """Прямоугольная труба (без торцов) от p0 до p1, сечение su × sv в осях U, V."""
    p0, p1 = Vector(p0), Vector(p1)
    W = (p1 - p0).normalized()
    L = (p1 - p0).length
    c = (p0 + p1) / 2
    U, V = Vector(U).normalized(), Vector(V).normalized()
    return [s_hull_box(c + V * (sv / 2 - t / 2), U, V, W, su, t, L), s_hull_box(c - V * (sv / 2 - t / 2), U, V, W, su, t, L),
            s_hull_box(c + U * (su / 2 - t / 2), U, V, W, t, sv - 2 * t, L), s_hull_box(c - U * (su / 2 - t / 2), U, V, W, t, sv - 2 * t, L)]


def _ring_box(c, U, V, W, su, sv, sw, rin):
    """Короб su × sv (по U, V) толщиной sw по W с круглым отверстием rin по оси W (корпус вокруг колонки)."""
    k = 48
    hole = [(rin * math.cos(2 * math.pi * i / k), rin * math.sin(2 * math.pi * i / k)) for i in range(k)]
    outer = fillet([(-su / 2, -sv / 2), (su / 2, -sv / 2), (su / 2, sv / 2), (-su / 2, sv / 2)], 0.012, 5, closed=True)
    o = Vector(c) - Vector(W).normalized() * (sw / 2)
    return s_prism(outer, [hole], (o, Vector(U).normalized(), Vector(V).normalized(), Vector(W).normalized()), 0, sw)


PV = HUB - NW * 0.30                                       # шарнир наклона колонки
SHAFT0, SHAFT1 = Vector((OX, FL + EPS + T + 0.0095, 3.93)), PV - _U * 0.0425   # вал стойки: от основания к головке


def steering_parts():
    """Колонка, руль, переключатели колонки [К 296036/296037; Б; И]."""
    P = {}
    f6, f7 = "K0200-296036", "K0200-296037"
    e1 = Vector((1, 0, 0))
    up = _U
    # стойка колонки: кожух 56E-40-23360 (чёрный, сверху отверстие под вал) и кронштейн 56E-40-23351
    zq = SHAFT0.z + (SHAFT1.z - SHAFT0.z) * (3.70 - SHAFT0.y) / (SHAFT1.y - SHAFT0.y)
    ped = Part().add(s_shell(OX - 0.06, OX + 0.06, FL + EPS, 3.70, 3.86, 3.99, T, open_top=True), "dark")
    ped.add(s_py([(OX - 0.06, 3.86), (OX + 0.06, 3.86), (OX + 0.06, 3.99), (OX - 0.06, 3.99)], 3.70 - T, 3.70,
                 holes=[[(OX + 0.023 * math.cos(2 * math.pi * k / 32), zq + 0.023 * math.sin(2 * math.pi * k / 32)) for k in range(32)]]), "dark")
    P[(f6, "56E-40-23360")] = [ped]
    br = Part().add(s_b(OX - 0.05, OX + 0.05, FL + EPS + T + 0.001, FL + EPS + T + 0.007, 3.87, 3.98), "steel")
    for sx in (-1, 1):
        br.add(s_b(OX + sx * 0.045 - 0.003, OX + sx * 0.045 + 0.003, FL + EPS + T + 0.007, 3.69, 3.87, 3.98), "steel")
    P[(f6, "56E-40-23351")] = [br]
    col = Part()
    col.add(s_cyl(SHAFT0, SHAFT1, 0.018, 32), "steel")
    col.add(s_hull_box(PV, e1, up, NW, 0.085, 0.085, 0.085, 0.01), "steel")
    col.add(s_cyl(PV + NW * 0.043, HUB - NW * 0.106, 0.028, 40), "steel")
    P[(f6, "569-40-83300")] = [col]
    # кожухи колонки: нижний 561-40-85381 (снизу открыт — проход вала, сверху отверстие под трубу), верхний 561-40-85371
    P[(f6, "561-40-85381")] = [Part().add(_box_shell_frame(PV - NW * 0.005, e1, up, NW, 0.13, 0.125, 0.115, T,
                                                           skip=((1, -1),), holes={(2, 1): 0.031}), "trim")]
    P[(f6, "561-40-85371")] = [Part().add(_tube_shell(PV + NW * 0.0545, HUB - NW * 0.172, e1, up, 0.105, 0.095, T), "trim")]
    cb = HUB - NW * 0.1425
    P[(f7, "561-06-8670301")] = [Part().add(_ring_box(cb - NW * 0.012, e1, up, NW, 0.16, 0.10, 0.024, 0.031), "trim")]
    P[(f7, "561-06-8670302")] = [Part().add(_ring_box(cb + NW * 0.0125, e1, up, NW, 0.16, 0.10, 0.023, 0.031), "trim")]
    def stalk(sx):
        a = cb + e1 * sx * 0.0825
        b = cb + e1 * sx * 0.19 - up * 0.02
        return [s_cyl(a, b, 0.006, 24), s_rev(b, b - a, [(0, 0), (0.011, 0.0), (0.012, 0.02), (0.009, 0.034), (0, 0.036)], 24)]
    P[(f7, "56B-06-16711")] = [Part().add(stalk(1), "dark")]                 # поворотники — слева
    P[(f7, "56B-06-16730")] = [Part().add(stalk(-1), "dark")]                # рычаг — справа
    # руль 56B-40-13110: обод, три спицы (две вверху, одна внизу — [Б]), чаша ступицы
    wh = Part().add(s_torus(HUB, NW, WR, 0.0165, 128, 24), "dark")
    for ang in (math.radians(28), math.radians(152), math.radians(270)):
        dvec = e1 * math.cos(ang) + up * math.sin(ang)
        side = dvec.cross(NW).normalized()
        wide = 0.030 if ang > math.pi else 0.022
        a, b = HUB + dvec * 0.074 - NW * 0.024, HUB + dvec * (WR - 0.010) - NW * 0.002
        sts = []
        for k in range(13):                                              # спица сужается к ободу (плавно)
            sk = k / 12
            w = wide * (1 - 0.35 * sk)
            sts.append((a.lerp(b, sk), side, NW, rrect(w, 0.011, 0.0045, 4)))
        wh.add(s_loft(sts), "dark")
    wh.add(s_rev(HUB - NW * 0.046, NW, [(0.072, 0), (0.082, 0), (0.085, 0.03), (0.080, 0.042), (0.072, 0.042)], 64), "dark")
    P[(f7, "56B-40-13110")] = [wh]
    P[(f7, "56B-40-13150")] = [Part().add(s_rev(HUB - NW * 0.0035, NW, [(0, 0), (0.077, 0), (0.078, 0.006), (0.073, 0.017),
                                                                     (0.052, 0.029), (0.0, 0.033)], 64), "trim")]
    return P


def _horn_hub():
    """Ступица руля (сборка «Horn Kit», без номера): от верхней трубы колонки к чаше руля."""
    return [s_cyl(HUB - NW * 0.1055, HUB - NW * 0.047, 0.035, 40)]


# ================================================================ педали
def _pad(x0, x1, y0, z0, y1, z1, ribs=True):
    a, b = Vector(((x0 + x1) / 2, y0, z0)), Vector(((x0 + x1) / 2, y1, z1))
    L = (b - a).length
    dn = (b - a).normalized()
    n = Vector((0, dn.z, -dn.y))                     # нормаль к водителю
    out = [s_hull_box((a + b) / 2 + n * 0.006, (1, 0, 0), dn, n, x1 - x0, L, 0.012, 0.004)]
    if ribs:
        for k in range(11):
            q = a + dn * (0.018 + k * (L - 0.036) / 10) + n * 0.0135
            out.append(s_hull_box(q, (1, 0, 0), dn, n, x1 - x0 - 0.010, 0.0055, 0.003, 0.0012))
    return out


ACC_X = 1.993                                        # ось педали акселератора (правее тормоза, у консоли)


def pedal_parts():
    """Педали [К 296019/296020/296021; Б]: напольные, рифлёные; тормоз слева, акселератор справа от него."""
    P = {}
    v = Part().add(s_rbox((2.0875, FL + EPS + 0.03, 4.0), (0.085, 0.06, 0.125), 0.006), "steel")
    v.add(_pad(2.045, 2.13, FL + 0.068, 3.938, 3.485, 4.032), "rubber")
    P[("K0200-296021", "561-43-86130")] = [v]
    P[("K0200-296020", "42C-54-22330")] = [Part().add(s_b(ACC_X - 0.045, ACC_X + 0.045, FL + EPS, FL + EPS + 0.005, 3.925, 4.065), "steel")]
    P[("K0200-296019", "702-16-73960")] = [Part().add(_pad(ACC_X - 0.035, ACC_X + 0.035, FL + 0.074, 3.945, 3.475, 4.035), "rubber")]
    return P


def _pad_backing():
    a, b = Vector((ACC_X, FL + 0.074, 3.945)), Vector((ACC_X, 3.475, 4.035))
    dn = (b - a).normalized()
    n = Vector((0, dn.z, -dn.y))
    return [s_rbox((ACC_X, FL + EPS + 0.006 + 0.028, 3.995), (0.065, 0.056, 0.11), 0.006),
            s_hull_box((a + b) / 2 - n * 0.004, (1, 0, 0), dn, n, 0.066, (b - a).length, 0.006)]


# ================================================================ сиденья
def _bolster(a, b, side=0.03, front=0.012, dip=0.006, lumbar=0.0):
    """Добавка высоты подушки: боковые валики, передний валик, прогиб в середине, поясничный упор."""
    def f(u, w):
        su = min(abs(u) / a, 1.0)
        sw = w / b
        s = side * (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (su - 0.55) / 0.3))))
        s += front * (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (sw - 0.45) / 0.4))))
        s -= dip * max(0.0, 1 - (su / 0.6) ** 2) * max(0.0, 1 - (sw / 0.8) ** 2)
        s += lumbar * math.exp(-((sw + 0.35) / 0.25) ** 2) * max(0.0, 1 - (su / 0.7) ** 2)
        return s
    return f


SEAT_Z = (3.04, 3.53)                                # подушка оператора по z (передняя кромка 3,53)
BACK_Q = Vector((OX, 3.52, 3.04))                    # шарнир спинки
BACK_W = Vector((0, math.cos(math.radians(12)), -math.sin(math.radians(12))))
BACK_N = Vector((0, math.sin(math.radians(12)), math.cos(math.radians(12))))


def seat_op_parts():
    """Сиденье оператора 569-57-81114 [К 296039A; Б; И]: 16 позиций набора, каждая — своя деталь."""
    P = {}
    f = "K0200-296039A"
    z0, z1 = SEAT_Z
    zc = (z0 + z1) / 2
    e1, up, fw = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    P[(f, "AS201327")] = [Part().add([s_rbox((OX + sx * 0.17, FL + EPS + 0.0145, 3.27), (0.04, 0.029, 0.52), 0.004)
                                      for sx in (-1, 1)], "steel")]
    boot = Part().add(s_shell(OX - 0.20, OX + 0.20, FL + 0.0305, 3.442, 3.05, 3.49, 0.003), "rubber")
    for yr in (3.318, 3.418):                                            # гофры чехла подвески
        boot.add(s_py([(OX - 0.2045, 3.0455), (OX + 0.2045, 3.0455), (OX + 0.2045, 3.4945), (OX - 0.2045, 3.4945)],
                      yr, yr + 0.006, holes=[[(OX - 0.2005, 3.0495), (OX + 0.2005, 3.0495), (OX + 0.2005, 3.4905), (OX - 0.2005, 3.4905)]]), "rubber")
    P[(f, "AS187946")] = [boot]
    P[(f, "AS187944")] = [Part().add(s_b(OX - 0.205, OX + 0.205, 3.4425, 3.4535, 3.045, 3.495), "steel")]
    P[(f, "AS182907")] = [Part().add(s_shell(OX - 0.232, OX + 0.232, 3.454, 3.494, z0, z1, 0.002, open_top=True), "steel")]
    cb = Vector((OX, 3.4965, zc))
    bmp = _bolster(0.234, 0.245, side=0.032, front=0.014, dip=0.008)
    P[(f, "AS157146")] = [Part().add(s_pillow_skin(cb, e1, up, fw, 0.234, 0.245, 0.105, 0.036, 0.002, bmp), "fab_d")]
    P[(f, "AS157154")] = [Part().add(s_pillow(cb + up * 0.003, e1, up, fw, 0.231, 0.242, 0.0985, 0.032, bmp), "foam")]
    # спинка: наклон 12° назад; основание подушки спинки — на опорной плите (набор AS163938)
    cbk = BACK_Q + BACK_W * 0.39 - BACK_N * 0.1155
    bmb = _bolster(0.228, 0.29, side=0.040, front=0.0, dip=0.004, lumbar=0.014)
    P[(f, "AS182908")] = [Part().add(s_pillow_skin(cbk, e1, BACK_N, BACK_W, 0.228, 0.29, 0.112, 0.036, 0.002, bmb), "fab_d")]
    P[(f, "AS157143")] = [Part().add(s_pillow(cbk + BACK_N * 0.003, e1, BACK_N, BACK_W, 0.225, 0.287, 0.1055, 0.032, bmb), "foam")]
    P[(f, "AS163938")] = [Part().add(s_hull_box(BACK_Q + BACK_W * 0.39 - BACK_N * 0.122, e1, BACK_W, BACK_N, 0.44, 0.56, 0.012, 0.004), "steel")]
    chr_ = BACK_Q + BACK_W * 0.775 - BACK_N * 0.10
    P[(f, "AS197031")] = [Part().add(s_pillow(chr_, e1, BACK_N, BACK_W, 0.14, 0.085, 0.09, 0.03, _bolster(0.14, 0.085, 0.008, 0, 0)), "fab_d")]
    P[(f, "AS187947")] = [Part().add(s_rev(Vector((OX + 0.2365, 3.55, 3.10)), e1, [(0, 0), (0.016, 0), (0.017, 0.016), (0.012, 0.024), (0, 0.025)], 32), "dark")]
    P[(f, "AS160438")] = [Part().add(s_rev(Vector((OX, 3.37, 3.4905)), fw, [(0, 0), (0.024, 0), (0.024, 0.022), (0.02, 0.03), (0, 0.031)], 40), "dark")]
    P[(f, "AS165989")] = [Part().add([s_cyl((OX - 0.16, 3.425, 3.515), (OX + 0.16, 3.425, 3.515), 0.007, 24),
                                      s_rbox((OX + 0.17, 3.425, 3.515), (0.03, 0.016, 0.018), 0.006)], "steel")]
    belt = Part().add(s_rbox((OX + 0.262, 3.66, 3.02), (0.028, 0.08, 0.05), 0.008), "dark")
    belt.add(s_rbox((OX - 0.252, 3.59, 3.10), (0.02, 0.05, 0.035), 0.006), "dark")
    belt.add(s_b(OX - 0.255, OX - 0.249, 3.615, 3.64, 3.093, 3.107), "steel")
    P[("K0200-296040", "56B-57-11122")] = [belt]
    return P


def seat_aux_parts():
    """Сиденье инструктора [К 296047; Б; И]: тумба 561-07-87740, складное сиденье 561-57-81300, ремень."""
    P = {}
    f = "K0200-296047"
    x0, x1, z0, z1 = AX - 0.215, AX + 0.215, 3.04, 3.48
    e1, up, fw = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    P[(f, "561-07-87740")] = [Part().add(s_shell(x0 + 0.003, x1 - 0.003, FL + EPS, 3.44, z0, z1, TS), "steel")]
    st = Part()
    st.add(s_b(x0, x1, 3.4405, 3.452, z0 - 0.005, z1 + 0.005), "steel")
    st.add(s_pillow(Vector((AX, 3.4525, (z0 + z1) / 2)), e1, up, fw, 0.212, 0.225, 0.095, 0.03,
                    _bolster(0.212, 0.225, 0.012, 0.008, 0.004)), "foam_l")
    q = Vector((AX, 3.57, z0 + 0.005))
    W = Vector((0, math.cos(math.radians(10)), -math.sin(math.radians(10))))
    N = Vector((0, math.sin(math.radians(10)), math.cos(math.radians(10))))
    st.add(s_pillow(q + W * 0.33 - N * 0.095, e1, N, W, 0.205, 0.25, 0.085, 0.03, _bolster(0.205, 0.25, 0.015, 0, 0.003, 0.006)), "foam_l")
    for sx in (-1, 1):
        st.add(s_hull_box(q + W * 0.04 - N * 0.05 + Vector((sx * 0.218, 0, 0)), e1, W, N, 0.006, 0.12, 0.05, 0.002), "steel")
    P[(f, "561-57-81300")] = [st]
    belt = Part().add(s_rbox((x0 - 0.02, 3.55, z0 + 0.05), (0.028, 0.07, 0.05), 0.007), "dark")
    belt.add(s_rbox((x1 + 0.012, 3.56, z0 + 0.06), (0.02, 0.045, 0.03), 0.005), "dark")
    P[(f, "09409-70000")] = [belt]
    return P


# ================================================================ консоль
def console_parts():
    """Консоль 296044 [К; Б]: стальной короб 561-54-85210, литой кожух 56B-54-15622 (скруглённые рёбра), крышка
    подлокотника 56B-54-15631, пластина кулисы, рычаг; клавиши на уступе; рычаг разгрузки (296041–296043)."""
    P = {}
    f = "K0200-296044"
    poly = fillet(CON_P, 0.012, 6, closed=True)
    outer = s_round_extrude(poly, CON_X[0], CON_X[1], 0.012, 5)
    inner = s_round_extrude(offset_poly(poly, T), CON_X[0] + T, CON_X[1] - T, 0.009, 5)
    P[(f, "56B-54-15622")] = [Part().add(s_hollow(outer, inner), "trim")]
    # стальной короб 1 (рисунок 296044): высокая задняя часть (под подлокотником и площадкой) и низкая передняя (под кулисой)
    P[(f, "561-54-85210")] = [Part().add(s_shell(1.73, 1.93, FL + EPS + T + 0.001, 3.54, 3.08, 3.545, TS, open_top=True) +
                                         s_shell(1.73, 1.93, FL + EPS + T + 0.001, 3.33, 3.547, 3.92, TS, open_top=True), "steel")]
    P[(f, "56B-54-15631")] = [Part().add(s_pillow(Vector((1.83, 3.7805, 3.24)), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.1155, 0.172, 0.048, 0.022,
                                                  _bolster(0.1155, 0.172, 0.0, 0.0, -0.004)), "trim")]
    gate = Part().add(s_py([(1.78, 3.66), (1.88, 3.66), (1.88, 3.86), (1.78, 3.86)], 3.3605, 3.3645,
                           holes=[[(1.823, 3.69), (1.837, 3.69), (1.837, 3.83), (1.823, 3.83)]]), "dark")
    for k in range(5):
        gate.add(s_b(1.845, 1.868, 3.3645, 3.3652, 3.70 + 0.03 * k, 3.705 + 0.03 * k), "trim")
    P[(f, "569-06-86750")] = [gate]
    lev = Part().add(s_cyl((1.83, 3.365, 3.76), (1.83, 3.565, 3.75), 0.0065, 24), "steel")
    lev.add(s_rev(Vector((1.83, 3.565, 3.75)), (0, 1, -0.15), [(0, 0), (0.017, 0), (0.024, 0.04), (0.026, 0.09), (0.018, 0.11), (0, 0.112)], 40), "dark")
    P[(f, "569-06-86741")] = [lev]
    rc = Vector((0, 3.46, 3.59))
    dr = Vector((0, 0.20, -0.06)).normalized()
    nr = Vector((0, 0.06, 0.20)).normalized()
    sw = lambda x, mat: Part().add(s_hull_box(rc + Vector((x, 0, 0)) + nr * 0.0045, (1, 0, 0), dr, nr, 0.026, 0.044, 0.008, 0.003), mat)
    P[(f, "426-56-21490")] = [sw(1.775, "dark")]
    P[(f, "56B-06-16771")] = [sw(1.885, "red")]
    xd, zd = 1.90, 3.49
    sq = lambda h: [(xd - h, zd - h), (xd + h, zd - h), (xd + h, zd + h), (xd - h, zd + h)]
    P[("K0200-296041", "569-43-82210")] = [Part().add(s_py([(xd - 0.028, zd - 0.035), (xd + 0.028, zd - 0.035), (xd + 0.028, zd + 0.035),
                                                              (xd - 0.028, zd + 0.035)], 3.5605, 3.5645, holes=[sq(0.008)]), "dark")]
    P[("K0200-296042", "702-16-54920")] = [Part().add(s_tube((xd, 3.565, zd), (xd, 3.571, zd), 0.018, 0.0085), "steel")]
    P[("K0200-296042", "702-16-54641")] = [Part().add(s_rev(Vector((xd, 3.5715, zd)), (0, 1, 0),
                                                            [(0.0085, 0), (0.017, 0), (0.0155, 0.01), (0.012, 0.03), (0.0085, 0.055),
                                                             (0.0065, 0.055), (0.0065, 0.002)], 32), "rubber")]
    P[("K0200-296043", "23S-43-51212")] = [Part().add(s_rev(Vector((xd, 3.8005, zd)), (0, 1, 0),
                                                            [(0, 0), (0.012, 0), (0.019, 0.025), (0.015, 0.05), (0, 0.052)], 40), "dark")]
    return P


def _dump_stem():
    """Стержень рычага разгрузки (сборка 702-16-02190, без номера): от кольца над площадкой консоли до рукоятки."""
    return [s_cyl((1.90, 3.566, 3.49), (1.90, 3.80, 3.49), 0.006, 24)]


# ================================================================ двери
def door_parts(side):
    """Обшивка двери [К 296004A (L) / 296007 (R); Б]: панель с подлокотником, ручка, карман, решётка, накладка порога,
    внутренняя ручка замка (296003 / 296006)."""
    P = {}
    sx = 1 if side == "L" else -1
    xin = CX1 - 0.05 if side == "L" else CX0 + 0.05         # внутренняя грань обвязки двери
    X = lambda d: xin - sx * d                                # d — от обвязки внутрь кабины
    f = "K0200-296004A" if side == "L" else "K0200-296007"
    num = "561-54-84124" if side == "L" else "561-54-84523"
    z0, z1, y0, y1 = 3.135, 3.815, 3.405, 3.772
    prof_d = fillet([(0.0005, y0), (0.012, y0 + 0.01), (0.013, 3.60), (0.060, 3.62), (0.066, 3.64), (0.066, 3.652),
                     (0.058, 3.663), (0.025, 3.670), (0.018, 3.70), (0.016, y1 - 0.01), (0.0005, y1)], 0.008, 5)
    prof_xy = ribbon([(X(dd), y) for dd, y in prof_d], T, side=(1 if side == "L" else -1))
    # торцы панели скруглены: сечения по z со смещением профиля к обвязке у краёв
    secs = []
    for zz, k in ((z0, 1.0), (z0 + 0.004, 0.55), (z0 + 0.012, 0.15), (z0 + 0.02, 0.0), (z1 - 0.02, 0.0), (z1 - 0.012, 0.15),
                  (z1 - 0.004, 0.55), (z1, 1.0)):
        pr = [(X(dd * (1 - k) + 0.0005 * k), y) for dd, y in prof_d]
        secs.append((zz, ribbon(pr, T, side=(1 if side == "L" else -1))))
    m = len(secs[0][1])
    verts, faces = [], []
    for zz, poly in secs:
        verts += [Vector((x, y, zz)) for x, y in poly]
    for k in range(len(secs) - 1):
        a, b = k * m, (k + 1) * m
        for i in range(m):
            j = (i + 1) % m
            faces.append((a + i, a + j, b + j, b + i))
    for k in (0, len(secs) - 1):
        for tri in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in secs[k][1]]]):
            faces.append(tuple(k * m + t for t in tri))
    P[(f, num)] = [Part().add(_mesh_from(verts, faces), "trim")]
    ya = 3.735
    P[(f, "361-54-21150")] = [Part().add([s_cyl((X(0.0205), ya, 3.40), (X(0.046), ya, 3.40), 0.007, 24),
                                          s_cyl((X(0.0205), ya, 3.62), (X(0.046), ya, 3.62), 0.007, 24),
                                          s_cyl((X(0.046), ya, 3.393), (X(0.046), ya, 3.627), 0.0095, 32)], "dark")]
    hnum = "421-56-11550" if side == "L" else "421-56-11730"
    hfig = "K0200-296003" if side == "L" else "K0200-296006"
    P[(hfig, hnum)] = [Part().add([s_rbox((X(0.045), 3.6765, 3.74), (0.03, 0.009, 0.06), 0.003)], "dark")]
    if side == "L":
        P[(f, "56E-54-24470")] = [Part().add(s_shell(min(X(0.0175), X(0.05)), max(X(0.0175), X(0.05)), 3.44, 3.53, 3.22, 3.52, T, open_top=True), "trim")]
        gfr = Part()
        gfr.add(s_rbox((X(0.019), 3.475, 3.68), (0.006, 0.05, 0.11), 0.0025), "dark")
        P[(f, "(без номера) Grille")] = [gfr]
        sh = Part()
        for k in range(6):
            sh.add(s_rbox((X(0.0235), 3.457 + 0.0072 * k, 3.68), (0.002, 0.003, 0.098), 0.0008), "dark")
        P[(f, "(без номера) Shutter Assembly")] = [sh]
    sill = Part().add([s_b(min(X(-0.045), X(0.012)), max(X(-0.045), X(0.012)), FL + EPS, FL + EPS + 0.003, 3.14, 3.81),
                       s_b(min(X(0.009), X(0.012)), max(X(0.009), X(0.012)), FL + EPS + 0.003, FL + 0.05, 3.14, 3.81)], "dark")
    P[(f, "561-54-84271")] = [sill]
    return P


# ================================================================ потолок, задняя стенка, кондиционер
def roof_parts():
    """Обивка потолка 561-54-85241 (296014) и плафоны, динамики, козырёк (296013) [К; Б]."""
    P = {}
    P[("K0200-296014", "561-54-85241")] = [Part().add(s_rbox((1.925, 4.627, 3.3775), (1.514, 0.012, 1.155), 0.005), "liner")]
    lamp = Part().add(s_rbox((1.925, 4.6115, 3.45), (0.16, 0.018, 0.07), 0.006), "trim")
    lamp.add(s_rbox((1.925, 4.6015, 3.45), (0.11, 0.003, 0.044), 0.001), "dial")
    P[("K0200-296013", "421-06-26210")] = [lamp]
    P[("K0200-296013", "56B-06-16790")] = [Part().add(s_rbox((1.925, 4.6135, 2.92), (0.10, 0.014, 0.06), 0.005), "trim")]
    def spk(x):
        p = Part().add(s_cyl((x, 4.6205, 3.10), (x, 4.6135, 3.10), 0.07, 64), "dark")
        for k in range(6):
            p.add(s_tube((x, 4.6135, 3.10), (x, 4.6125, 3.10), 0.012 + 0.009 * k + 0.003, 0.012 + 0.009 * k, 48), "trim")
        return p
    P[("K0200-296013", "20Y-53-12221")] = [spk(1.35), spk(2.50)]
    P[("K0200-296013", "56B-54-13391")] = [Part().add(s_rbox((2.21, 4.607, 3.88), (0.45, 0.022, 0.15), 0.008), "trim")]
    return P


def rear_parts():
    """Задняя обшивка 296046 [К]: панель 561-06-86113 (правая и средняя), 561-06-86123 (левая), крышки люков."""
    P = {}
    f = "K0200-296046"
    zv, yk = 2.52, 3.685
    zw = lambda y: 2.2685 + 0.383 * (y - FL)

    def panel(xa, xb):
        return [s_b(xa, xb, FL + EPS, yk, zv, zv + T),
                s_px(ribbon([(zv + T, yk), (zw(3.86) + 0.035, 3.86)], T, side=1), xa, xb)]
    P[(f, "561-06-86113")] = [Part().add(panel(1.17, 2.24), "trim")]
    P[(f, "561-06-86123")] = [Part().add(panel(2.245, 2.68), "trim")]
    for num, xc, w in (("561-06-86151", 1.62, 0.32), ("561-06-86160", 2.45, 0.24)):
        p = Part().add(s_rbox((xc, 3.45, zv + T + 0.004), (w, 0.20, 0.006), 0.003), "trim")
        P[(f, num)] = [p]
    return P


def acu_parts():
    """Корпус блока кондиционера (296024, Case AN51150-12610/12620) — две половины в каркасе панели справа."""
    P = {}
    f = "K0200-296024"
    P[(f, "AN51150-12610")] = [Part().add(s_shell(1.198, 1.4545, 3.288, 3.662, 4.098, 4.327, T, skip=("x1",)), "dark")]
    P[(f, "AN51150-12620")] = [Part().add(s_shell(1.4555, 1.712, 3.288, 3.662, 4.098, 4.327, T, skip=("x0",)), "dark")]
    box = Part().add(s_shell(1.20, 1.60, FL + EPS, 3.445, 3.968, 4.075, T), "dark")
    for k2 in range(10):
        box.add(s_hull_box((1.40, 3.292 + 0.0145 * k2, 3.958), (1, 0, 0), (0, 0.6, -0.8), (0, 0.8, 0.6), 0.36, 0.012, 0.0025, 0.0008), "dark")
    P[("K0200-296026", "561-07-85510")] = [box]
    return P


# сборки с дочерними строками (по правилу check_node — вне ведомости): корпус строится объектом без номера
CONTAINER = {("K0200-296029", "56B-54-15912"): "крышка лицевая (сборка с пепельницей)",
             ("K0200-296029", "56B-54-15932"): "крышка верхняя (сборка с решёткой 6)",
             ("K0200-296029", "56B-54-15942"): "крышка верхняя правая (сборка с решёткой 8)",
             ("K0200-296026", "561-07-85510"): "коробка рециркуляции (сборка с петлями)",
             ("K0200-296044", "569-06-86750"): "пластина кулисы (сборка с пружиной и лампой)",
             ("K0200-296013", "421-06-26210"): "плафон (сборка: стёкла, лампы)",
             ("K0200-296013", "56B-06-16790"): "плафон задний (сборка: лампы)"}

SHOW_BUILDERS = (dash_parts, switch_parts, steering_parts, pedal_parts, seat_op_parts, seat_aux_parts, console_parts,
                 lambda: door_parts("L"), lambda: door_parts("R"), roof_parts, rear_parts, acu_parts)
SHOW_BODY = {"body_pedal": (_pad_backing, "steel"), "body_dump_lever": (_dump_stem, "steel"),
             "body_horn_hub": (_horn_hub, "dark")}       # корпуса-контейнеры без номера (часть 3)


# ================================================================ укладка мелких позиций в полости
def _rot_to(o, perm):
    """Повернуть деталь вокруг центра габарита так, чтобы её ось perm[i] легла вдоль оси i (поворот, без отражения)."""
    if list(perm) == [0, 1, 2]:
        return
    lo, hi = _gbb(o)
    c = (lo + hi) / 2
    R = Matrix(([0.0] * 3, [0.0] * 3, [0.0] * 3))
    for i in range(3):
        R[i][perm[i]] = 1.0
    if R.determinant() < 0:
        R[0] = -R[0]
    _move(o, lambda g: R @ (g - c) + c)


class _Packer:
    """Укладка в полость: слои вдоль самой короткой оси полости, в слое — ряды вдоль средней, в ряду — детали вдоль
    длинной; каждая деталь ложится длинной стороной вдоль длинной оси полости. Первое подходящее место (по всем
    начатым слоям и рядам). Зазор между габаритами деталей gap."""

    def __init__(self, cav, gap=0.003):
        lo = Vector((cav[0], cav[2], cav[4]))
        hi = Vector((cav[1], cav[3], cav[5]))
        self.lo, self.ext = lo, hi - lo
        self.ax = sorted(range(3), key=lambda i: -self.ext[i])          # длинная, средняя, короткая
        self.gap = gap
        self.layers = []                                                  # [низ, высота, [ряды: [низ, глубина, курсор]]]
        self.top = 0.0

    def fit_dims(self, s):
        d = sorted(s, reverse=True)
        return d, all(d[k] <= self.ext[self.ax[k]] + 1e-9 for k in range(3))

    def place(self, o):
        lo, hi = _gbb(o)
        s = hi - lo
        d, ok = self.fit_dims(s)
        if not ok:
            return False
        L, Wd, H = d                                                      # вдоль длинной, средней, короткой осей
        E = [self.ext[a] for a in self.ax]
        g = self.gap
        spot = None
        for ly in self.layers:
            if H > ly[1] + 1e-9:
                continue
            for row in ly[2]:
                if Wd <= row[1] + 1e-9 and row[2] + L <= E[0] + 1e-9:
                    spot = (row[2], row[0], ly[0])
                    row[2] += L + g
                    break
            if spot:
                break
            used = (ly[2][-1][0] + ly[2][-1][1] + g) if ly[2] else 0.0
            if used + Wd <= E[1] + 1e-9:
                ly[2].append([used, Wd, L + g])
                spot = (0.0, used, ly[0])
                break
        if spot is None:
            if self.top + H > E[2] + 1e-9:
                return False
            self.layers.append([self.top, H, [[0.0, Wd, L + g]]])
            spot = (0.0, 0.0, self.top)
            self.top += H + g
        # поворот: ось детали с размером L → ax[0], Wd → ax[1], H → ax[2]
        order = sorted(range(3), key=lambda i: -s[i])
        perm = [0, 0, 0]
        for k in range(3):
            perm[self.ax[k]] = order[k]
        _rot_to(o, perm)
        lo2, hi2 = _gbb(o)
        tgt = Vector(self.lo)
        for k in range(3):
            tgt[self.ax[k]] += spot[k]
        dv = tgt - lo2
        _move(o, lambda q, dv=dv: q + dv)
        return True


FALLBACK = {"CONS": ["CONS_HI", "CONS_LO", "DASH", "REAR_LO", "ROOF"], "CONS_LO": ["CONS_HI", "DASH", "REAR_LO"], "ACU": ["DASH", "REAR_LO", "AUX", "OPS"], "DASH": ["ROOF", "REAR_LO", "REAR_HI"], "DOOR_L": ["REAR_LO", "ROOF", "DASH"],
            "DOOR_R": ["REAR_LO", "ROOF", "DASH"], "AUX": ["REAR_LO", "DASH", "ROOF"], "CONS_HI": ["DASH", "REAR_LO", "ROOF"],
            "OPS": ["REAR_LO", "DASH", "ROOF"], "REAR_LO": ["REAR_HI", "ROOF", "DASH"], "REAR_HI": ["ROOF", "DASH"],
            "ROOF": ["REAR_HI", "DASH"]}


def _vkey(o):
    lo, hi = _gbb(o)
    d = sorted(hi - lo, reverse=True)
    return (-d[2], -d[1], -d[0])


def _stow_all(groups):
    """Укладка всех групп: сначала каждая группа в свою полость, затем остаток — в полости из FALLBACK."""
    packers = {c: _Packer(CAV[c]) for c in CAV}
    moved = {}
    rest = {}
    for cav, os_ in groups.items():
        for o in sorted(os_, key=_vkey):
            if not packers[cav].place(o):
                rest.setdefault(cav, []).append(o)
    left = []
    for cav, os_ in rest.items():
        for o in os_:
            for fb in FALLBACK.get(cav, []):
                if packers[fb].place(o):
                    moved.setdefault((cav, fb), []).append(o.name)
                    break
            else:
                left.append(o)
    return moved, left


# ================================================================ кабина: коврик пола и тёмная окраска изнутри
def _cab_body_look(cab, MT):
    """Каркас K0200-296001 (одна позиция): верх пола — чёрный рифлёный коврик [Б], внутренние грани стенок — тёмные.
    Коврик в каталоге отдельной позицией не найден — окраска грани пола, геометрия и вес каркаса не меняются."""
    me = cab.data
    names = [m.name for m in me.materials]
    for mk in ("floor", "dark"):
        if MT[mk].name not in names:
            me.materials.append(MT[mk])
    names = [m.name for m in me.materials]
    i_rub, i_dark = names.index(MT["floor"].name), names.index(MT["dark"].name)
    mw = cab.matrix_world
    cen = Vector(((CX0 + CX1) / 2, 3.9, 3.2))
    for p in me.polygons:
        c = mw @ p.center
        g = Vector((c.x, c.z, -c.y))
        n = (mw.to_3x3() @ p.normal).normalized()
        gn = Vector((n.x, n.z, -n.y))
        inside = CX0 + 0.001 < g.x < CX1 - 0.001 and FL - 0.001 < g.y < 4.69 and CZ0 < g.z < CZ1
        if not inside:
            continue
        if abs(g.y - FL) < 0.0015 and gn.y > 0.9:
            p.material_index = i_rub
        elif gn.dot((cen - g).normalized()) > 0.2 and g.y > FL + 0.002:
            p.material_index = i_dark


def _door_body_look(door, MT):
    """Корпус двери (сборка без номера, часть 1): обвязка и рамка окна изнутри кабины — тёмные [Б], снаружи — жёлтые."""
    me = door.data
    if MT["dark"].name not in [m.name for m in me.materials]:
        me.materials.append(MT["dark"])
    i_dark = [m.name for m in me.materials].index(MT["dark"].name)
    mw = door.matrix_world
    sgn = -1.0 if "L" in door.name.split()[2] else 1.0          # внутрь кабины: для левой двери −x, для правой +x
    for p in me.polygons:
        n = (mw.to_3x3() @ p.normal).normalized()
        if n.x * sgn > 0.5 or abs(n.x) < 0.5:
            c = mw @ p.center
            if (sgn < 0 and c.x < CX1 - 0.0025) or (sgn > 0 and c.x > CX0 + 0.0025):
                p.material_index = i_dark


# ================================================================ точка входа
def fit(coll, M):
    MT = _Mats(M)

    def _ours(o):
        """Объект кабины (серия K0200-296, корпуса сборок частей 1–4, стойки части 3); остальные узлы машины не трогаются."""
        k = _key(o)
        if k:
            return k[0].startswith("K0200-296")
        return o.name.startswith(("body_", "body ", "корпус двери", "(без номера) Support"))
    objs = [o for o in coll.all_objects if o.type == "MESH" and _ours(o)]
    by = {}
    for o in objs:
        k = _key(o)
        if k:
            by.setdefault(k, []).append(o)
    shown = set()
    rep = {"show": 0, "stow": 0, "keep": 0}
    # 1) видимые позиции: новая форма и место
    for bld in SHOW_BUILDERS:
        for key, parts in bld().items():
            os_ = sorted(by.get(key, []), key=lambda o: o.name)
            if not os_ and key in CONTAINER:
                for i in range(len(parts)):
                    nm = "body %s %s" % (CONTAINER[key], key[1])
                    o = bpy.data.objects.new(nm, bpy.data.meshes.new(nm))
                    coll.objects.link(o)
                    os_.append(o)
            if len(os_) != len(parts):
                raise RuntimeError("SHOW %s: в сцене %d объектов, форм %d" % (key, len(os_), len(parts)))
            for o, p in zip(os_, parts):
                _put(o, p, MT)
                shown.add(o.name)
                rep["show"] += 1
    for nm, (fn, mk) in SHOW_BODY.items():
        o = bpy.data.objects.get(nm)
        if o:
            _put(o, Part().add(fn(), mk), MT)
            shown.add(o.name)
    # 2) стойки под палубой у деталей, которые переносятся в кабину, — удалить (часть 3: «Support Rod»)
    rods = [o for o in objs if o.name.startswith("(без номера) Support Rod")]
    moved_fp = []
    for o in objs:
        k = _key(o)
        if not k or o.name in shown or k[0] in KEEP_FIGS or k in KEEP:
            continue
        lo, hi = _gbb(o)
        if hi.y < 3.10:                                       # висит под палубой
            moved_fp.append((lo, hi))
    kill = []
    for r in rods:
        lo, hi = _gbb(r)
        c = (lo + hi) / 2
        if any(a.x - 1e-4 <= c.x <= b.x + 1e-4 and a.z - 1e-4 <= c.z <= b.z + 1e-4 and abs(lo.y - b.y) < 0.002 for a, b in moved_fp):
            kill.append(r)
    for r in kill:
        bpy.data.objects.remove(r, do_unlink=True)
    sup = bpy.data.objects.get("(без номера) Support Bracket — ОЦЕНКА (рычаги переключателей колонки)")
    if sup:
        bpy.data.objects.remove(sup, do_unlink=True)
    # 3) мелкие позиции — в полость своего узла
    groups = {}
    for o in [o for o in coll.all_objects if o.type == "MESH" and _ours(o)]:
        k = _key(o)
        if not k or o.name in shown:
            continue
        if k in KEEP or k[0] in KEEP_FIGS:
            rep["keep"] += 1
            continue
        cav = FIG_CAV.get(k[0])
        if cav is None:
            rep["keep"] += 1
            continue
        groups.setdefault(cav, []).append(o)
    moved, left = _stow_all(groups)
    rep["stow"] = sum(len(g) for g in groups.values()) - len(left)
    if left:
        raise RuntimeError("полости переполнены: %d позиций (%s)" % (len(left), ", ".join(o.name for o in left[:12])))
    rep["moved"] = {"%s→%s" % k: len(v) for k, v in moved.items()}
    cab = bpy.data.objects.get("cab@(без номера) Cab Body Assembly@K0200-296001")
    if cab:
        _cab_body_look(cab, MT)
    for o in [o for o in coll.all_objects if o.type == "MESH" and o.name.startswith("корпус двери")]:
        _door_body_look(o, MT)
    print("CAB_FIT: в место %d, в полости %d (%s), в соседнюю полость %s, без изменений %d, стоек удалено %d" %
          (rep["show"], rep["stow"], ", ".join("%s %d" % (c, len(g)) for c, g in sorted(groups.items())), rep["moved"],
           rep["keep"], len(kill)))
    return rep
