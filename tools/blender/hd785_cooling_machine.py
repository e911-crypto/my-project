"""Система охлаждения машины HD785-7 (каталог LinkOne): радиатор 1/2 и 2/2, кронштейны, дефлектор, трубопроводы,
датчик уровня, маслоохладитель тормоза, трубопроводы кондиционера, вентиляторная решётка (C0110-019001…019011)
и трубы охлаждения (C0120-009001…009003). Узел: tools/hd785_catalog/nodes/machine_cooling.json.

Двигательная часть охлаждения (A5010 — насос, A5030 — вентилятор, A5050/A5060 — привод) сюда не входит и не
дублируется: точки стыка с двигателем ENG_OUT / ENG_IN — ОЦЕНКА (НЕТ ДАННЫХ о положении двигателя в шасси).

Система координат Godot (как в hd785.py): x — влево (+), y — вверх, z — вперёд. y = 0 — грунт.

Состав — по каталогу (сверка check_node.py): каждая позиция рисунка — отдельная деталь с номером и количеством;
имя объекта «метка@номер@рисунок», вес — o["mass"] (кг). Родительские строки-сборки (Radiator Assembly, Receiver Kit,
Cover Kit, Coupling) сами в ведомость не входят: их потомки — отдельные детали; корпус муфты (Coupling) — без номера.

Источники размещения:
  • рисунки каталога (ракурс, трассы, места крепления, порядок деталей);
  • фото заказчика docs/reference/hd785_site/1_front_IMG_1618.jpg: решётка на всю ширину ±1,0 м под кабиной;
  • мануал SRU05907-00, раздел 10: радиатор 5 рядов, поверхность 334,8 м²; маслоохладитель гидротрансформатора/тормоза
    16,26 м²; последующий охладитель 85,8 м² (2 шт.); расширительный бачок; датчик уровня в верхнем бачке радиатора;
    конденсатор кондиционера; термостат; ремень вентилятора (SRU05949-00);
  • шасси hd785.py: облицовка grille_body z 4,20…4,80 (заглушка радиатора — пакет стоит внутри неё); капот (hood)
    z ≤ 4,20, |x| ≤ 0,85, y 1,90…3,05; рамные лонжероны x 0,67…0,89 до z 4,50; палуба y 3,08…3,20 при z ≤ 4,48.

ОЦЕНКА (источники не дают размеров): толщины и шаги пакетов, размеры баков и горловин, места крепежа и мелких
деталей, трассы трубопроводов, размеры хомутов, кронштейнов и шайб без номера. НЕТ ДАННЫХ: положение двигателя в шасси,
тормозного маслоохладителя, бачка расширения и кабины кондиционера — трассы до них ведутся по схеме рисунка.

Массы: сталь 7850; резина и шланги 1150; пластик баков 1200 (ОЦЕНКА); алюминиевый пакет 950 кг/м³ (ОЦЕНКА:
алюминий × заполнение пакета); крепёж — по номеру (01010-8DDLL: M DD, длина LL мм; масса полного болта — головка
и стержень, стержень в модель не выводится, как в соседних узлах); гайки — шестигранник минус отверстие.
Формы: круглое — вращением (_rev) и призмами, трубы — гнутые (tube), шестигранники — призма с 6 гранями (cyl seg=6),
коробки — только для плит, баков и коробов.
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
from mlib import _finish, _mesh_obj  # noqa: E402  (служебные функции библиотеки)

STEEL, RUBBER, PLASTIC, PACK = 7850.0, 1150.0, 1200.0, 950.0
FIG = ["?"]
M = {}
TMP = None

ENG_OUT = (0.25, 2.15, 2.05)      # ОЦЕНКА / НЕТ ДАННЫХ: выход воды из двигателя (термостат)
ENG_IN = (-0.25, 2.15, 2.05)      # ОЦЕНКА / НЕТ ДАННЫХ: вход в водяной насос (A5010)
ROUTES = {
    # верхний бачок → двигатель (горячая вода): боковая полоса x ≈ ±1,00 вне рамы (|x| ≤ 0,89), над рамой (y ≥ 2,15)
    "HOT": [(0.92, 3.00, 4.54), (1.00, 2.85, 4.40), (1.00, 2.55, 3.40), (0.98, 2.20, 2.60), (0.60, 2.18, 2.12), ENG_OUT],
    # нижний бачок ← двигатель (охлаждённая вода), зеркально слева
    "COLD": [(-0.92, 1.45, 4.54), (-1.00, 1.55, 4.40), (-1.00, 1.90, 3.40), (-0.98, 2.20, 2.60), (-0.60, 2.18, 2.12), ENG_IN],
    "BYP": [ENG_OUT, (0.50, 2.20, 1.60), (0.45, 1.80, 1.10)],                    # перепуск (ОЦЕНКА)
    "PUMP": [ENG_IN, (-0.10, 2.20, 1.80), (0.05, 1.75, 1.55)],                   # к насосу (ОЦЕНКА)
    "RES": [(-0.95, 2.25, 2.20), (-1.10, 2.50, 1.60), (-1.10, 2.70, 1.10)],      # к бачку расширения (НЕТ ДАННЫХ о месте)
    # к тормозному маслоохладителю: под рамой (y ≤ 0,85 — ниже нижней кромки лонжеронов y 1,0), НЕТ ДАННЫХ о месте
    "BRAKE": [(0.55, 1.10, 4.30), (0.60, 0.85, 3.60), (0.60, 0.85, 2.00), (0.50, 0.85, 0.00), (0.40, 0.85, -0.60)],
    "AC": [(0.80, 2.40, 4.68), (1.05, 2.45, 4.40), (1.05, 2.60, 3.60), (1.05, 2.80, 3.00)],       # конденсатор → ресивер (ОЦЕНКА)
    "CAB": [(-1.05, 2.80, 3.00), (-1.05, 2.90, 3.60), (-1.00, 2.95, 4.20)],
    "TOPL": [(-0.92, 3.00, 4.54), (-1.00, 2.85, 4.40), (-1.00, 2.55, 3.40), (-0.95, 2.30, 2.60)],  # левый верхний ход (ОЦЕНКА)
}


# ================= примитивы =================
def _vol(o):
    """Объём закрытой сетки (м³) по мировым координатам."""
    Mw = o.matrix_world
    V = [Mw @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol)


def _mark(o, tag, pn, rho=STEEL, mass=None):
    """Имя «метка@номер@рисунок», вес в кг: объём × плотность либо явная масса (крепёж)."""
    o.name = "%s@%s@%s" % (tag, pn, FIG[0])
    o["mass"] = float(mass) if mass is not None else _vol(o) * rho
    return o


def _frame(d):
    """Поворот, переводящий локальную ось Z в направление d (координаты Godot)."""
    v = Vector(B(*d))
    if v.length < 1e-9:
        v = Vector((0, 0, 1))
    return Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()


def _unit(d):
    v = Vector(d)
    return tuple(v.normalized()) if v.length > 1e-9 else (0.0, 1.0, 0.0)


def _prism(c, name, n, R, h, pos, d, mat):
    """Призма с n гранями: n = 6 — шестигранник (cyl seg=6), n ≥ 16 — цилиндр; ось d, pos — центр."""
    bm = bmesh.new()
    bot = [bm.verts.new((R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), -h / 2)) for i in range(n)]
    top = [bm.verts.new((v.co.x, v.co.y, h / 2)) for v in bot]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*pos)) @ _frame(d)
    return _finish(obj, c, mat, 0.0, smooth_angle=40)


def _rev(c, name, prof, pos, mat, d, seg=20):
    """Тело вращения замкнутого контура prof = [(r, h)] вокруг оси d (h — вдоль оси, r > 0)."""
    bm = bmesh.new()
    n = len(prof)
    rings = []
    for s in range(seg):
        a = 2 * math.pi * s / seg
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for (r, h) in prof])
    for s in range(seg):
        A, C = rings[s], rings[(s + 1) % seg]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], C[j], C[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*pos)) @ _frame(d)
    return _finish(obj, c, mat, 0.0, smooth_angle=60)


def _ring(c, tag, pn, ro, ri, h, pos, d, mat, rho=STEEL):
    return _mark(_rev(c, "ring", [(ri, -h / 2), (ro, -h / 2), (ro, h / 2), (ri, h / 2)], pos, mat, d), tag, pn, rho)


def _torus(c, tag, pn, R, r, pos, d, mat, rho=RUBBER):
    prof = [(R + r * math.cos(2 * math.pi * k / 10), r * math.sin(2 * math.pi * k / 10)) for k in range(10)]
    return _mark(_rev(c, "oring", prof, pos, mat, d, seg=20), tag, pn, rho)


def _box(c, tag, pn, size, pos, mat, rho=STEEL):
    return _mark(box(c, "plate", size, pos, mat, bevel=0.002), tag, pn, rho)


def _tube(c, tag, pn, pts, r, mat, rho=STEEL, seg=12):
    return _mark(tube(c, "pipe", pts, r, mat, seg=seg), tag, pn, rho)


def _merge(c, objs, mat):
    """Склейка примитивов в одну сетку — одна деталь каталога (баки, пакеты, короба)."""
    verts, faces = [], []
    for o in objs:
        Mw = o.matrix_world
        base = len(verts)
        verts += [tuple(Mw @ v.co) for v in o.data.vertices]
        faces += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new("cool_merged")
    me.from_pydata(verts, [], faces)
    me.update()
    return _finish(bpy.data.objects.new("cool_merged", me), c, mat, 0.0, smooth_angle=50)


def _sector(c, tag, pn, a0, a1, Ro, Ri, pos, h, mat, rho=STEEL):
    """Сектор сетки вентилятора в плоскости z (углы — от оси x к оси y, как на рисунке каталога)."""
    n = 14
    outer = [(Ro * math.cos(math.radians(a0 + (a1 - a0) * k / n)), Ro * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
             for k in range(n + 1)]
    inner = [(Ri * math.cos(math.radians(a1 - (a1 - a0) * k / n)), Ri * math.sin(math.radians(a1 - (a1 - a0) * k / n)))
             for k in range(n + 1)]
    parts = [_extrude(TMP, outer + inner, h, pos, mat)]
    # проволока сетки: 4 радиальные нити и 2 кольцевые дуги
    for k in range(1, 5):
        ang = math.radians(a0 + (a1 - a0) * k / 5)
        p0 = (Ri * math.cos(ang), Ri * math.sin(ang))
        p1 = (Ro * math.cos(ang), Ro * math.sin(ang))
        parts.append(tube(TMP, "wire", [(pos[0] + p0[0], pos[1] + p0[1], pos[2]), (pos[0] + p1[0], pos[1] + p1[1], pos[2])],
                          0.0025, mat, seg=6))
    return _mark(_merge(c, parts, mat), tag, pn, rho)


def _extrude(c, pts2d, h, pos, mat):
    """Плоский контур (x, y) Godot, выдавленный по z на толщину h (центр — pos)."""
    bm = bmesh.new()
    bot = [bm.verts.new((u, v, -h / 2)) for (u, v) in pts2d]
    top = [bm.verts.new((u, v, h / 2)) for (u, v) in pts2d]
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = _mesh_obj("sector", bm)
    obj.matrix_world = Matrix.Translation(B(pos[0], pos[1], pos[2])) @ _frame((0, 0, 1))
    return _finish(obj, c, mat, 0.0, smooth_angle=60)


def packet(c, tag, pn, x0, x1, y0, y1, z0, z1, n, mat, rho=PACK):
    """Пакет теплообменника: n плоских трубок по высоте, пластины между ними, два коробa-бака. Один объект."""
    parts = []
    w = (x1 - x0) / n
    for i in range(n):
        xc = x0 + (i + 0.5) * w
        parts.append(box(TMP, "tube", (w * 0.45, y1 - y0 - 0.06, (z1 - z0) * 0.92), (xc, (y0 + y1) / 2, (z0 + z1) / 2),
                         mat, bevel=0.0))
        parts.append(box(TMP, "fin", (w * 0.95, 0.010, (z1 - z0) * 0.98), (xc + w * 0.2, y0 + 0.03 + 0.25, (z0 + z1) / 2),
                         mat, bevel=0.0))
    parts.append(box(TMP, "hdr", (x1 - x0, 0.03, z1 - z0), ((x0 + x1) / 2, y1 - 0.015, (z0 + z1) / 2), mat, bevel=0.0))
    parts.append(box(TMP, "hdr", (x1 - x0, 0.03, z1 - z0), ((x0 + x1) / 2, y0 + 0.015, (z0 + z1) / 2), mat, bevel=0.0))
    return _mark(_merge(c, parts, mat), tag, pn, rho)


# ================= крепёж =================
OVERRIDE = {                     # номера без шаблона 01010-8DDLL: (диаметр мм, длина мм)
    "01582-12016": (12, 16),     # гайка (ОЦЕНКА: M12)
    "01596-01413": (14, 13),     # гайка фланцевая M14
    "175-54-34170": (12, 0),     # шайба без стандартного номера (ОЦЕНКА: M12)
    "561-03-81230": (12, 0),     # шайба (ОЦЕНКА: M12)
    "01435-01020": (10, 20),
}


def _dims(pn):
    if pn in OVERRIDE:
        return OVERRIDE[pn]
    tok = pn.replace("-", "")[-5:]
    return int(tok[1:3]), int(tok[3:5])


def linsp(a, b, n):
    return [a + (b - a) * k / (n - 1) for k in range(n)] if n > 1 else [(a + b) / 2]


def take(pool, n, name):
    if len(pool) < n:
        raise RuntimeError("мало слотов: %s (%d < %d)" % (name, len(pool), n))
    out = pool[:n]
    del pool[:n]
    return out


def bolt(c, tag, pn, base, d, mat):
    """Болт с шестигранной головкой: основание на поверхности base, d — наружу; вес — полный болт."""
    dia, L = _dims(pn)
    dm = dia / 1000.0
    R, k = 0.866 * dm, 0.8 * dm
    o = _prism(c, "bolt", 6, R, k, tuple(base[i] + d[i] * k / 2 for i in range(3)), d, mat)
    area = 1.5 * math.sqrt(3) * R * R
    return _mark(o, tag, pn, mass=STEEL * (area * k + math.pi * (dm / 2) ** 2 * L / 1000.0))


def nut(c, tag, pn, base, d, mat):
    dia, _ = _dims(pn)
    dm = dia / 1000.0
    R, k = 0.866 * dm, 0.8 * dm
    o = _prism(c, "nut", 6, R, k, tuple(base[i] + d[i] * k / 2 for i in range(3)), d, mat)
    area = 1.5 * math.sqrt(3) * R * R
    return _mark(o, tag, pn, mass=STEEL * (area - math.pi * (dm / 2) ** 2) * k)


def washer(c, tag, pn, base, d, mat, dia=None):
    """Шайба плоская: OD = 2·d, ID = d + 1 мм, толщина 0,2·d."""
    dd = dia if dia is not None else _dims(pn)[0]
    dm = dd / 1000.0
    h = 0.2 * dm
    return _ring(c, tag, pn, dm, (dd + 1) / 2000.0, h, tuple(base[i] + d[i] * h / 2 for i in range(3)), d, mat)


def _thick(pn, dia=None):
    dd = dia if dia is not None else _dims(pn)[0]
    return 0.2 * dd / 1000.0


def stack(c, base, d, items, mat, dia=None):
    """Крепёж в одной точке: items = [('W'|'B'|'N', tag, pn), ...] — последовательно по направлению d от поверхности."""
    cur = tuple(base)
    for kind, tag, pn in items:
        if kind == "W":
            washer(c, tag, pn, cur, d, mat, dia)
            cur = tuple(cur[i] + d[i] * _thick(pn, dia) for i in range(3))
        elif kind == "B":
            bolt(c, tag, pn, cur, d, mat)
            dd = _dims(pn)[0] / 1000.0
            cur = tuple(cur[i] + d[i] * 0.8 * dd for i in range(3))
        elif kind == "N":
            nut(c, tag, pn, cur, d, mat)
            dd = _dims(pn)[0] / 1000.0
            cur = tuple(cur[i] + d[i] * 0.8 * dd for i in range(3))


def fasten(c, slots, items, mat):
    """Крепёж по списку слотов [(base, d)]: на каждом слоте — стек items."""
    for base, d in slots:
        stack(c, base, d, items, mat)


# ================= трассы =================
def _lens(p):
    L = [0.0]
    for a, b in zip(p, p[1:]):
        L.append(L[-1] + math.dist(a, b))
    return L


def _at(p, s):
    L = _lens(p)
    s = max(0.0, min(L[-1], s))
    for i in range(len(p) - 1):
        if s <= L[i + 1] or i == len(p) - 2:
            t = (s - L[i]) / max(L[i + 1] - L[i], 1e-12)
            pos = tuple(p[i][k] + (p[i + 1][k] - p[i][k]) * t for k in range(3))
            return pos, _unit(tuple(p[i + 1][k] - p[i][k] for k in range(3)))


def _sub(p, s0, s1):
    L = _lens(p)
    out = [_at(p, s0)[0]]
    for i in range(1, len(p) - 1):
        if s0 < L[i] < s1:
            out.append(p[i])
    out.append(_at(p, s1)[0])
    return out


def _up_perp(d):
    up = Vector((0, 1, 0))
    if abs(Vector(d).dot(up)) > 0.9:
        up = Vector((1, 0, 0))
    return tuple((up - Vector(d) * up.dot(Vector(d))).normalized())


def route_stations(route, f0, f1, n):
    """n точек на трассе между долями f0…f1: [(pos, tangent)]."""
    tot = _lens(route)[-1]
    return [_at(route, (f0 + (f1 - f0) * (k + 0.5) / n) * tot) for k in range(n)]


def route_slots(route, f0, f1, n, r):
    """Слоты крепежа на трубе: основание на поверхности трубы сверху, d — вверх от трубы."""
    out = []
    for pos, t in route_stations(route, f0, f1, n):
        up = _up_perp(t)
        out.append((tuple(pos[i] + up[i] * (r + 0.003) for i in range(3)), up))
    return out


def pipes(c, tag, pn, route, f0, f1, n, r, mat, rho=RUBBER):
    tot = _lens(route)[-1]
    a0, a1 = f0 * tot, f1 * tot
    step = (a1 - a0) / n
    for k in range(n):
        _tube(c, tag, pn, _sub(route, a0 + k * step, a0 + (k + 1) * step), r, mat, rho)


def clamps(c, tag, pn, route, f0, f1, n, r, mat):
    """Хомут на шланге: кольцо на поверхности шланга, ось вдоль трубы."""
    for pos, t in route_stations(route, f0, f1, n):
        _ring(c, tag, pn, r + 0.003, r, 0.012, pos, t, mat)


def uclips(c, tag, pn, route, f0, f1, n, r, mat):
    """Скоба трубы (проволочная U-скоба) в плоскости, перпендикулярной трубе."""
    for pos, t in route_stations(route, f0, f1, n):
        up = Vector(_up_perp(t))
        side = Vector(t).cross(up).normalized()
        R = r + 0.002
        pts = [tuple(Vector(pos) + up * (R * math.cos(math.pi * k / 8)) + side * (R * math.sin(math.pi * k / 8)))
               for k in range(9)]
        _tube(c, tag, pn, pts, 0.0015, mat, STEEL, seg=6)


def bumps(c, tag, pn, route, f0, f1, n, r, size, mat, rho=STEEL):
    """Прямоугольная деталь (пластина, плита) на трубе, с наружной стороны трубы."""
    for pos, t in route_stations(route, f0, f1, n):
        up = Vector(_up_perp(t))
        p = tuple(Vector(pos) + up * (r + size[1] / 2 + 0.002))
        _box(c, tag, pn, size, p, mat, rho)


def prisms_on(c, tag, pn, route, f0, f1, n, R, h, mat, rho=STEEL):
    for pos, t in route_stations(route, f0, f1, n):
        _mark(_prism(c, "fit", 16, R, h, pos, t, mat), tag, pn, rho)


def rings_on(c, tag, pn, route, f0, f1, n, ro, ri, h, mat, rho=RUBBER):
    for pos, t in route_stations(route, f0, f1, n):
        _ring(c, tag, pn, ro, ri, h, pos, t, mat, rho)


# ================= рисунки =================
def fig_019001(c):
    FIG[0] = "C0110-019001"
    ST, RB, BK = M["steel"], M["rubber"], M["black"]
    # 1-2 опоры радиатора (плиты, x 0,98…1,02)
    for sx, pn in ((1, "561-03-81121"), (-1, "561-03-81131")):
        _box(c, "Support", pn, (0.04, 1.75, 0.18), (sx * 1.00, 2.175, 4.60), ST)
    # 3 кронштейны ×4 на внутренней стороне опор
    for sx in (1, -1):
        for y in (1.70, 2.70):
            _box(c, "Bracket", "561-03-81610", (0.04, 0.12, 0.10), (sx * 0.955, y, 4.60), ST)
    # 4 последующий охладитель ×2 — пакеты перед сердцевиной радиатора
    for sx in (1, -1):
        x0, x1 = sorted((sx * 0.05, sx * 0.90))
        packet(c, "Aftercooler", "561-03-81660", x0, x1, 1.50, 2.98, 4.59, 4.65, 18, M["alu"])
    # 5 распорки ×4 (ОЦЕНКА: кольца на кронштейнах), 6 изоляторы ×4 (резина)
    for sx in (1, -1):
        for y in (1.70, 2.70):
            _ring(c, "Spacer", "21N-03-37960", 0.014, 0.007, 0.02, (sx * 0.955, y, 4.67), (0, 0, 1), ST)
    for sx in (1, -1):
        for y in (1.85, 2.55):
            _ring(c, "Isolator", "198-03-22290", 0.02, 0.008, 0.018, (sx * 0.955, y, 4.52), (0, 0, 1), RB, RUBBER)
    # 7-9 шайба, болт M12×80 и шайба — на наружной стороне опор, по два на сторону
    for sx in (1, -1):
        for y in (1.60, 2.90):
            stack(c, (sx * 1.02, y, 4.60), (sx, 0, 0),
                  [("W", "Washer", "175-54-34170"), ("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81280")], ST, dia=None)
    # 10 кронштейн верхнего бачка ×2
    for sx in (1, -1):
        _box(c, "Bracket", "561-03-81922", (0.04, 0.05, 0.12), (sx * 0.955, 2.95, 4.60), ST)
    # 11-12 болт M12×30 ×6 и шайба — верхняя кромка кожуха (ОЦЕНКА расположения)
    fasten(c, [((x, 3.00, 4.23), (0, 1, 0)) for x in linsp(-0.5, 0.5, 6)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    # 13 кожух вентилятора ×1: плита 1,32 × 1,50 с круглым окном Ø 1,20
    sh = box(c, "shroud", (1.32, 1.50, 0.06), (0, 2.25, 4.23), BK, bevel=0.002)
    cut(sh, cyl(TMP, "shroud_hole", 0.60, 0.2, (0, 2.25, 4.23), BK, "z", 48, 0.0))
    _mark(sh, "Shroud", "561-03-81411", STEEL)
    # 14-15 болт M12×25 ×10 и шайба — боковые кромки кожуха (y ≥ 2,10: выше рамы)
    fasten(c, [((sx * 0.66, y, 4.23), (sx, 0, 0)) for y in linsp(2.10, 2.90, 5) for sx in (1, -1)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81225")], ST)
    # 16 верхний бачок ×1: короб с двумя горловинами
    parts = [box(TMP, "tk", (1.84, 0.09, 0.08), (0, 3.035, 4.54), BK, bevel=0.0)]
    for x in (-0.5, 0.5):
        parts.append(_prism(TMP, "neck", 16, 0.03, 0.045, (x, 3.10, 4.54), (0, 1, 0), BK))
    _mark(_merge(c, parts, BK), "Tank,Upper", "561-03-81110", PLASTIC)
    # 17 поперечная связь ×1: две диагональные трубки перед кожухом (z 4,28)
    parts = [tube(TMP, "stay", [(-0.60, 1.60, 4.28), (0.60, 2.90, 4.28)], 0.012, ST, seg=8),
             tube(TMP, "stay", [(0.60, 1.60, 4.28), (-0.60, 2.90, 4.28)], 0.012, ST, seg=8)]
    _mark(_merge(c, parts, ST), "Stay,Cross", "561-03-81450", STEEL)
    # 18-19 болт M12×30 ×52 и шайба — наружные грани опор, 13 высот × 2 уровня × 2 стороны
    fasten(c, [((sx * 1.02, y, z), (sx, 0, 0)) for sx in (1, -1) for y in linsp(1.40, 2.95, 13) for z in (4.54, 4.66)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    # 20 нижний бачок ×1 с двумя патрубками
    parts = [box(TMP, "tk", (1.84, 0.10, 0.08), (0, 1.45, 4.54), BK, bevel=0.0)]
    for x in (-0.5, 0.5):
        parts.append(_prism(TMP, "boss", 16, 0.03, 0.05, (x, 1.375, 4.54), (0, -1, 0), BK))
    _mark(_merge(c, parts, BK), "Tank", "561-03-81310", PLASTIC)
    # 21-22 пробка ×3 и уплотнение ×3 — низ нижнего бачка
    for x in (-0.3, 0.0, 0.3):
        _mark(_prism(c, "plug", 6, 0.011, 0.012, (x, 1.36, 4.54), (0, -1, 0), ST), "Plug", "07040-11007", STEEL)
        _torus(c, "O-ring", "07002-21023", 0.0105, 0.0022, (x, 1.375, 4.54), (0, -1, 0), RB)
    # 23 крышка радиатора ×2 на горловинах верхнего бачка
    for x in (-0.5, 0.5):
        _mark(_prism(c, "cap", 20, 0.03, 0.03, (x, 3.135, 4.54), (0, 1, 0), BK), "Cap", "17A-03-42990", PLASTIC)
    # 24-27 кронштейн ×1 у нижнего бачка с четырьмя болтами и шайбами; кронштейн верхнего бачка ×1
    _box(c, "Bracket", "561-03-85190", (0.08, 0.06, 0.02), (0.30, 1.30, 4.50), ST)
    fasten(c, [((x, 1.27, z), (0, -1, 0)) for x in (0.26, 0.34) for z in (4.49, 4.51)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    _box(c, "Bracket", "561-03-81622", (0.20, 0.05, 0.03), (-0.60, 3.02, 4.61), ST)
    # 28-29 болт M12×25 ×18 и шайба — передняя грань верхнего бачка
    fasten(c, [((x, 3.02, 4.625), (0, 0, 1)) for x in linsp(-0.88, 0.88, 18)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81225")], ST)
    # 30-31 болт M10×25 ×10 и шайба — передняя грань нижнего бачка
    fasten(c, [((x, 1.45, 4.625), (0, 0, 1)) for x in linsp(-0.85, 0.85, 10)],
           [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81025")], ST)
    return c


def fig_019002(c):
    FIG[0] = "C0110-019002"
    ST, RB, BK = M["steel"], M["rubber"], M["black"]
    # 1-3 сердцевина радиатора: четыре секции по ширине (2 + 1 + 1)
    for (x0, x1) in ((-0.92, -0.46), (0.46, 0.92)):
        packet(c, "Core", "561-03-81634", x0, x1, 1.50, 2.98, 4.50, 4.58, 16, M["alu"])
    packet(c, "Core", "561-03-81654", -0.46, 0.00, 1.50, 2.98, 4.50, 4.58, 16, M["alu"])
    packet(c, "Core", "561-03-81644", 0.00, 0.46, 1.50, 2.98, 4.50, 4.58, 16, M["alu"])
    # 4 прокладки ×2 — между сердцевиной и верхним бачком
    for x in (-0.70, 0.70):
        _box(c, "Packing", "561-03-81670", (0.30, 0.01, 0.07), (x, 2.985, 4.54), RB, RUBBER)
    # 5 уплотнения ×6 — боковые кромки секций; 6 уплотнения ×2 — верхняя кромка
    for sx in (1, -1):
        for y in (1.80, 2.20, 2.60):
            _box(c, "Seal", "561-03-81171", (0.01, 0.09, 0.07), (sx * 0.925, y, 4.54), RB, RUBBER)
    for x in (-0.25, 0.25):
        _box(c, "Seal", "561-03-81180", (0.24, 0.01, 0.07), (x, 2.985, 4.54), RB, RUBBER)
    # 7 кольца уплотнительные ×8 — горловины (4 сверху, 4 снизу)
    for x in linsp(-0.7, 0.7, 4):
        _torus(c, "O-ring", "426-03-31220", 0.016, 0.0025, (x, 3.09, 4.54), (0, 1, 0), RB)
        _torus(c, "O-ring", "426-03-31220", 0.016, 0.0025, (x, 1.39, 4.54), (0, -1, 0), RB)
    # 8 подушки ×4 и 9 подушки ×16 — резиновые, на кронштейнах и опорах
    for sx in (1, -1):
        for y in (1.85, 2.55):
            _ring(c, "Cushion", "561-03-81550", 0.02, 0.008, 0.015, (sx * 0.955, y, 4.67), (0, 0, 1), RB, RUBBER)
    for sx in (1, -1):
        for y in linsp(1.40, 2.95, 8):
            _ring(c, "Cushion", "561-03-81560", 0.02, 0.008, 0.015, (sx * 1.0275, y, 4.60), (sx, 0, 0), RB, RUBBER)
    # 10 втулки ×16 (стальные) — под плитами нижнего бачка
    for x in linsp(-0.85, 0.85, 16):
        _ring(c, "Collar", "561-03-81580", 0.012, 0.006, 0.012, (x, 1.45, 4.585), (0, 0, 1), ST)
    # 11 кронштейны ×8 — по бокам у опор (4 на сторону)
    for sx in (1, -1):
        for y in (1.50, 1.85, 2.25, 2.65):
            _box(c, "Bracket", "561-03-81590", (0.04, 0.06, 0.04), (sx * 0.955, y, 4.47), ST)
    # 12 плиты ×16 — края сердцевины у баков
    for x in linsp(-0.85, 0.85, 8):
        _box(c, "Plate", "207-03-75590", (0.05, 0.005, 0.05), (x, 1.495, 4.54), ST)
        _box(c, "Plate", "207-03-75590", (0.05, 0.005, 0.05), (x, 2.99, 4.54), ST)
    # 13-14 болт M10×25 ×16 и шайба — к плитам (8 снизу, 8 сверху)
    fasten(c, [((x, 1.39, 4.54), (0, -1, 0)) for x in linsp(-0.85, 0.85, 8)] +
           [((x, 3.09, 4.54), (0, 1, 0)) for x in linsp(-0.85, 0.85, 8)],
           [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81025")], ST)
    # 15 болт M10×60 ×16 — кромки кожуха снизу и сверху (без шайбы в каталоге)
    for x in linsp(-0.55, 0.55, 8):
        bolt(c, "Bolt", "01010-81060", (x, 1.50, 4.23), (0, -1, 0), ST)
        bolt(c, "Bolt", "01010-81060", (x, 3.00, 4.23), (0, 1, 0), ST)
    # 16 прокладки ×4 — тонкие, у нижнего и верхнего бачков
    for x in (-0.5, 0.5):
        _box(c, "Gasket", "426-03-37380", (0.10, 0.005, 0.10), (x, 1.505, 4.54), RB, RUBBER)
        _box(c, "Gasket", "426-03-37380", (0.10, 0.005, 0.10), (x, 2.975, 4.54), RB, RUBBER)
    # 17 трубы ×4 — патрубки баков (ОЦЕНКА: 2 сверху, 2 снизу)
    for x in (-0.25, 0.25):
        _tube(c, "Tube", "561-03-81540", [(x, 3.08, 4.54), (x, 3.16, 4.54)], 0.02, ST)
        _tube(c, "Tube", "561-03-81540", [(x, 1.40, 4.54), (x, 1.32, 4.54)], 0.02, ST)
    # 18-19 болт M10×25 ×8 и шайба — фланцы патрубков
    fasten(c, [((x, 3.16, 4.54), (0, 1, 0)) for x in linsp(-0.6, 0.6, 4)] +
           [((x, 1.32, 4.54), (0, -1, 0)) for x in linsp(-0.6, 0.6, 4)],
           [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81025")], ST)
    # 20 шланги ×4 (резина) — от верхнего бачка вверх-назад; 21 хомуты ×16 — по 4 на шланг
    for x in (-0.6, -0.2, 0.2, 0.6):
        a, b = (x, 3.16, 4.54), (x + 0.12, 3.22, 4.54)
        _tube(c, "Hose", "561-03-81530", [a, b], 0.022, M["hose"], RUBBER)
        for k in range(4):
            t = (k + 0.5) / 4
            p = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
            _ring(c, "Clamp", "07299-00070", 0.025, 0.022, 0.012, p, (b[0] - a[0], b[1] - a[1], 0.0), ST)
    # 22 кронштейн ×1 и крепёж 23-24 (болт M12×30 ×6, шайба ×6) под ним
    _box(c, "Bracket", "561-03-85510", (0.10, 0.05, 0.03), (0.60, 1.30, 4.49), ST)
    fasten(c, [((x, 1.27, z), (0, -1, 0)) for x in (0.56, 0.60, 0.64) for z in (4.47, 4.51)][:6],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    # 25 маслоохладитель гидравлического масла ×1 (тормоз) — пакет, справа у сердцевины
    packet(c, "Cooler,Hydraulic Oil", "561-03-81280", 0.02, 0.60, 1.55, 1.95, 4.31, 4.38, 12, M["alu"])
    # 26-27 болт M10×30 ×4 и шайба (51032) — крепление охладителя
    fasten(c, [((0.60, y, z), (1, 0, 0)) for y in (1.65, 1.85) for z in (4.33, 4.36)],
           [("W", "Washer", "01643-51032"), ("B", "Bolt", "01010-81030")], ST)
    # 28 кронштейны ×2 и 29-30 болт M10×40 ×4 с шайбой
    for y in (1.60, 1.90):
        _box(c, "Bracket", "561-03-81242", (0.03, 0.08, 0.08), (0.62, y, 4.345), ST)
    fasten(c, [((0.635, y, z), (1, 0, 0)) for y in (1.60, 1.90) for z in (4.30, 4.39)],
           [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81040")], ST)
    # 31 конденсатор кондиционера ×1 — пакет по всей ширине, перед сердцевиной
    packet(c, "Condenser Assembly", "56E-07-21133", -0.80, 0.80, 1.90, 2.95, 4.66, 4.70, 26, M["alu"])
    # 32-33 болт M8×20 ×4 и шайба — боковые кромки конденсатора
    fasten(c, [((sx * 0.80, y, 4.68), (sx, 0, 0)) for sx in (1, -1) for y in (2.00, 2.90)],
           [("W", "Washer", "01643-30823"), ("B", "Bolt", "01010-80820")], ST)
    # 34 патрубки-колена ×2 (стальные), 35-36 кольца уплотнительные ×2 + ×2
    for sx in (1, -1):
        _tube(c, "Elbow", "02782-10628", [(sx * 0.80, 2.40, 4.68), (sx * 0.92, 2.40, 4.68), (sx * 0.96, 2.36, 4.62)],
              0.012, ST)
        _torus(c, "O-ring", "07002-22434", 0.012, 0.0025, (sx * 0.80, 2.40, 4.68), (sx, 0, 0), RB)
        _torus(c, "O-ring", "02896-21018", 0.012, 0.0025, (sx * 0.96, 2.36, 4.62), (sx, 0, 0), RB)
    # 37-40 кронштейны крепления ×4 (нижние, на раме спереди)
    for x, pn in ((-0.45, "561-03-82760"), (-0.25, "561-03-82770"), (0.25, "561-03-82780"), (0.45, "561-03-82790")):
        _box(c, "Bracket", pn, (0.14, 0.05, 0.05), (x, 1.30, 4.50), ST)
    # 41-42 болт M12×50 ×8 и шайба; 43 уплотнение ×8; 44-45 прокладки-шайбы 0,5 и 1,5 мм
    fasten(c, [((x, 1.24, 4.50), (0, -1, 0)) for x in linsp(-0.5, 0.5, 8)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81250")], ST)
    for x in linsp(-0.5, 0.5, 8):
        _ring(c, "Seal", "561-03-82750", 0.012, 0.006, 0.004, (x, 1.36, 4.50), (0, -1, 0), RB, RUBBER)
    for x in linsp(-0.9, 0.9, 10):
        _ring(c, "Shim,T=0.5mm", "561-03-82240", 0.020, 0.007, 0.0005, (x, 1.395, 4.50), (0, 1, 0), ST)
    for x in linsp(-0.8, 0.8, 5):
        _ring(c, "Shim,T=1.5mm", "561-03-82250", 0.020, 0.007, 0.0015, (x, 1.395, 4.44), (0, 1, 0), ST)
    return c


def fig_019003A(c):
    FIG[0] = "C0110-019003A"
    ST, RB = M["steel"], M["rubber"]
    pts = [(0.78, 1.30, 4.52), (-0.78, 1.30, 4.52)]          # два крепления рамы радиатора к лонжеронам
    for x, y, z in pts:
        _box(c, "Bracket", "561-03-81712", (0.22, 0.08, 0.04), (x, y, z), ST)
    for x, y, z in pts:
        _ring(c, "Cushion", "581-61-21520", 0.03, 0.012, 0.03, (x, y, 4.56), (0, 0, 1), RB, RUBBER)
    # 3 шайбы ×8 (M14), 4 гайки фланцевые ×4 — на подушках
    for k in range(8):
        x, y, _ = pts[k % 2]
        washer(c, "Washer,Flat", "01643-31445", (x + 0.03 * (k // 2) * (1 if x > 0 else -1), y, 4.575), (0, 0, 1), ST)
    for k in range(4):
        x, y, _ = pts[k % 2]
        nut(c, "Nut,Flanged", "01596-01413", (x + 0.03 * (k // 2) * (1 if x > 0 else -1), y, 4.605), (0, 0, 1), ST)
    # 5 шайбы ×4 (561-03-81230, M12) — между гайкой и кронштейном (по 2 на точку)
    for k in range(4):
        x, y, _ = pts[k % 2]
        washer(c, "Washer", "561-03-81230", (x + 0.03 * (k // 2) * (1 if x > 0 else -1), y, 4.625), (0, 0, 1), ST, dia=12)
    # 6 подушки ×8 (резина) — под кронштейном; 7 втулки ×4 — в отверстиях кронштейна
    for k in range(8):
        x, y, _ = pts[k % 2]
        _ring(c, "Cushion", "566-54-12212", 0.025, 0.010, 0.02, (x + 0.03 * (k // 2) * (1 if x > 0 else -1), 1.22, 4.52),
              (0, 0, 1), RB, RUBBER)
    for k in range(4):
        x, y, _ = pts[k % 2]
        _ring(c, "Bushing", "566-54-21910", 0.012, 0.006, 0.03, (x + 0.03 * (k // 2) * (1 if x > 0 else -1), y, 4.515),
              (0, 0, 1), ST)
    # 8 плиты ×8 (пластины 566-54-21920) — к подушкам; 9 шайбы ×8 (M20) и 10 гайки ×12 (M12)
    for k in range(8):
        x, y, _ = pts[k % 2]
        _box(c, "Plate", "566-54-21920", (0.05, 0.005, 0.06), (x + 0.03 * (k // 2) * (1 if x > 0 else -1), 1.245, 4.52), ST)
    for k in range(8):
        x, y, _ = pts[k % 2]
        washer(c, "Washer", "01643-32060", (x + 0.03 * (k // 2) * (1 if x > 0 else -1), 1.34, 4.52), (0, 1, 0), ST)
    for k in range(12):
        x, y, _ = pts[k % 2]
        nut(c, "Nut", "01582-12016", (x + 0.03 * (k // 2) * (1 if x > 0 else -1), 1.37 + 0.0, 4.52), (0, 1, 0), ST)
    # 11 болт M14×80 ×4 — к раме (головки на передней грани рамы, z 4,54)
    for k in range(4):
        x, y, _ = pts[k % 2]
        bolt(c, "Bolt", "01010-81480", (x + 0.03 * (k // 2) * (1 if x > 0 else -1), 1.30, 4.54), (0, 0, 1), ST)
    # 12 кронштейны ×2 (крепление к нижнему бачку, у рамы)
    for x in (-0.62, 0.62):
        _box(c, "Bracket", "561-03-81722", (0.06, 0.10, 0.04), (x, 1.30, 4.52), ST)
    # 13 стяжные штанги ×2 (582-03-13180): вдоль x, от рамы к кронштейну
    for x in (-0.675, 0.675):
        _mark(_prism(c, "rod", 16, 0.010, 0.25, (x, 1.20, 4.62), (1, 0, 0), ST), "Rod", "582-03-13180", STEEL)
    return c


def fig_019004(c):
    FIG[0] = "C0110-019004"
    ST = M["steel"]
    # 12 дефлекторов (пластины): по 6 на стороне, у боковых кромок радиатора (x ±0,93)
    bafs = [("561-03-81813", 1), ("561-03-81741", -1), ("561-03-81843", 1), ("561-03-81853", -1), ("561-03-81861", 1),
            ("561-03-81761", -1), ("561-03-81871", 1), ("561-03-81751", -1), ("561-03-81884", 1), ("561-03-81771", -1),
            ("561-03-81894", 1), ("561-03-81761", -1)]
    ys = linsp(1.60, 2.90, 6)
    for k, (pn, sx) in enumerate(bafs):
        y = ys[k // 2 % 6]
        z = 4.40 if k % 2 == 0 else 4.44
        _box(c, "Baffle", pn, (0.02, 0.22, 0.06), (sx * 0.93, y, z), ST)
    # 12 пар болт+шайба (M10/M12), по строкам каталога: 5,5,2,2,3,2,3,2,3,2,4,2 (всего 35 болтов)
    spec = [(5, "01010-81225", "01643-31232"), (5, "01010-81225", "01643-31232"), (2, "01010-81225", "01643-31232"),
            (2, "01010-81225", "01643-31232"), (3, "01010-81220", "01643-31232"), (2, "01010-81016", "01643-31032"),
            (3, "01010-81220", "01643-31232"), (2, "01010-81016", "01643-31032"), (3, "01010-81220", "01643-31232"),
            (2, "01010-81016", "01643-31032"), (4, "01010-81220", "01643-31232"), (2, "01010-81016", "01643-31032")]
    pool = [((sx * 0.955, y, z), (sx, 0, 0)) for sx in (1, -1) for y in linsp(1.45, 3.05, 18) for z in (4.30,)]
    for n, bp, wp in spec:
        slots = take(pool, n, "019004 bolt")
        fasten(c, slots, [("W", "Washer", wp), ("B", "Bolt", bp)], ST)
    return c


def fig_019005(c):
    FIG[0] = "C0110-019005"
    ST, RB = M["steel"], M["rubber"]
    pipes(c, "Hose", "561-03-83110", ROUTES["HOT"], 0.02, 0.30, 2, 0.022, M["hose"], RUBBER)
    clamps(c, "Clamp, Hose", "07299-00080", ROUTES["HOT"], 0.02, 0.30, 8, 0.022, ST)
    pipes(c, "Tube", "561-03-82111", ROUTES["HOT"], 0.30, 0.55, 1, 0.020, ST)
    pipes(c, "Tube", "561-03-82121", ROUTES["HOT"], 0.55, 0.80, 1, 0.020, ST)
    bumps(c, "Bracket", "561-03-82620", ROUTES["HOT"], 0.30, 0.55, 2, 0.020, (0.05, 0.02, 0.04), ST)
    fasten(c, route_slots(ROUTES["HOT"], 0.30, 0.55, 6, 0.020),
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81225")], ST)
    uclips(c, "Clip", "07283-36155", ROUTES["HOT"], 0.55, 0.80, 8, 0.020, ST)
    slots = route_slots(ROUTES["COLD"], 0.0, 1.0, 21, 0.020)
    for base, d in take(slots, 16, "w16"):
        washer(c, "Washer", "01643-31032", base, d, ST)
    for base, d in take(slots, 5, "w5"):
        washer(c, "Washer", "01643-31032", base, d, ST)
    nslots = route_slots(ROUTES["COLD"], 0.0, 1.0, 20, 0.020)
    for base, d in nslots:
        nut(c, "Nut", "01597-01009", base, d, ST)
    uclips(c, "Clip", "04434-52511", ROUTES["COLD"], 0.0, 1.0, 5, 0.020, ST)
    rings_on(c, "Cushion", "07095-30318", ROUTES["COLD"], 0.0, 1.0, 6, 0.018, 0.010, 0.012, RB)
    pipes(c, "Hose", "561-03-83190", ROUTES["COLD"], 0.0, 1.0, 1, 0.022, M["hose"], RUBBER)
    pipes(c, "Tube", "561-03-82350", ROUTES["PUMP"], 0.0, 1.0, 1, 0.020, ST)
    bumps(c, "Bracket", "561-03-82360", ROUTES["COLD"], 0.30, 0.60, 1, 0.022, (0.05, 0.02, 0.04), ST)
    clamps(c, "Clamp, Hose", "07281-10709", ROUTES["COLD"], 0.0, 1.0, 8, 0.022, ST)
    uclips(c, "Clip", "07283-34949", ROUTES["PUMP"], 0.0, 1.0, 2, 0.020, ST)
    return c


def fig_019006(c):
    FIG[0] = "C0110-019006"
    ST, RB = M["steel"], M["rubber"]
    pipes(c, "Hose", "561-03-83120", ROUTES["COLD"], 0.60, 1.00, 1, 0.022, M["hose"], RUBBER)
    uclips(c, "Clip", "23S-61-12230", ROUTES["COLD"], 0.60, 1.00, 3, 0.022, ST)
    rings_on(c, "Grommet", "561-61-85540", ROUTES["COLD"], 0.60, 1.00, 3, 0.030, 0.022, 0.012, RB)
    pipes(c, "Hose", "09483-10316", ROUTES["BRAKE"], 0.0, 0.5, 1, 0.015, M["hose"], RUBBER)
    pipes(c, "Hose", "09483-10316", ROUTES["BRAKE"], 0.5, 1.0, 1, 0.015, M["hose"], RUBBER)
    clamps(c, "Clamp, Hose", "07281-10197", ROUTES["COLD"], 0.0, 0.6, 8, 0.022, ST)
    bumps(c, "Plate", "569-54-41380", ROUTES["BRAKE"], 0.1, 0.9, 3, 0.015, (0.05, 0.01, 0.04), ST)
    bumps(c, "Bracket", "561-61-84490", ROUTES["BRAKE"], 0.4, 0.6, 1, 0.015, (0.05, 0.02, 0.04), ST)
    uclips(c, "Clip", "04434-52512", ROUTES["BRAKE"], 0.4, 0.6, 1, 0.015, ST)
    clamps(c, "Clamp, Hose", "07281-10167", ROUTES["HOT"], 0.0, 0.5, 8, 0.022, ST)
    uclips(c, "Clip", "04434-52110", ROUTES["HOT"], 0.5, 1.0, 2, 0.022, ST)
    fasten(c, route_slots(ROUTES["HOT"], 0.5, 1.0, 4, 0.022),
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81220")], ST)
    pipes(c, "Hose", "561-03-83130", ROUTES["HOT"], 0.0, 0.5, 1, 0.022, M["hose"], RUBBER)
    pipes(c, "Hose", "09483-10407", ROUTES["TOPL"], 0.0, 1.0, 1, 0.018, M["hose"], RUBBER)
    pipes(c, "Hose", "561-03-83140", ROUTES["TOPL"], 0.5, 1.0, 1, 0.022, M["hose"], RUBBER)
    pipes(c, "Tube", "561-03-81350", ROUTES["PUMP"], 0.0, 1.0, 1, 0.020, ST)
    fasten(c, route_slots(ROUTES["PUMP"], 0.0, 1.0, 4, 0.020),
           [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81020")], ST)
    clamps(c, "Clamp, Hose", "07281-00229", ROUTES["TOPL"], 0.0, 1.0, 4, 0.022, ST)
    return c


def fig_019007(c):
    FIG[0] = "C0110-019007"
    ST = M["steel"]
    pipes(c, "Tube", "561-02-84711", ROUTES["TOPL"], 0.0, 1.0, 1, 0.020, ST)
    pipes(c, "Elbow", "566-02-6E151", ROUTES["HOT"], 0.10, 0.90, 2, 0.020, ST)
    bumps(c, "Bracket", "561-02-84760", ROUTES["TOPL"], 0.2, 0.4, 1, 0.020, (0.06, 0.02, 0.04), ST)
    fasten(c, route_slots(ROUTES["TOPL"], 0.0, 1.0, 16, 0.020),
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81225")], ST)
    uclips(c, "Clip, Pipe", "07283-31079", ROUTES["TOPL"], 0.0, 1.0, 8, 0.020, ST)
    slots = route_slots(ROUTES["TOPL"], 0.0, 1.0, 16, 0.020)
    for base, d in slots:
        washer(c, "Washer", "01643-31232", base, d, ST)
    nslots = route_slots(ROUTES["TOPL"], 0.0, 1.0, 16, 0.020)
    for base, d in nslots:
        nut(c, "Nut", "01597-01211", base, d, ST)
    pipes(c, "Tube", "561-02-84830", ROUTES["HOT"], 0.0, 0.5, 1, 0.020, ST)
    pipes(c, "Hose", "566-02-6E141", ROUTES["COLD"], 0.0, 1.0, 2, 0.025, M["hose"], RUBBER)
    bumps(c, "Bracket", "561-02-84780", ROUTES["HOT"], 0.5, 0.7, 1, 0.020, (0.06, 0.02, 0.04), ST)
    pipes(c, "Tube", "561-02-84721", ROUTES["TOPL"], 0.5, 1.0, 1, 0.020, ST)
    bumps(c, "Bracket", "561-02-84770", ROUTES["TOPL"], 0.3, 0.5, 1, 0.020, (0.06, 0.02, 0.04), ST)
    pipes(c, "Tube", "561-02-84840", ROUTES["RES"], 0.0, 1.0, 1, 0.020, ST)
    bumps(c, "Bracket", "561-02-84790", ROUTES["RES"], 0.3, 0.6, 1, 0.020, (0.06, 0.02, 0.04), ST)
    clamps(c, "Clamp", "569-02-82190", ROUTES["COLD"], 0.0, 1.0, 16, 0.022, ST)
    return c


def fig_019008(c):
    FIG[0] = "C0110-019008"
    ST, RB = M["steel"], M["rubber"]
    _mark(_prism(c, "sensor", 6, 0.022, 0.04, (-0.40, 3.14, 4.54), (0, 1, 0), ST), "Sensor,Level", "7861-93-4520", STEEL)
    _torus(c, "O-ring", "07002-63634", 0.012, 0.0015, (-0.40, 3.12, 4.54), (0, 1, 0), RB)
    _ring(c, "Band", "08034-20519", 0.026, 0.020, 0.010, (-0.40, 3.11, 4.54), (0, 1, 0), ST)
    return c


def fig_019009(c):
    FIG[0] = "C0110-019009"
    ST, RB = M["steel"], M["rubber"]
    # Coupling (07332-12000 ×2): корпус без номера (родительская строка сборки); прокладки и хомуты — детали
    for x in (0.40, 0.46):
        o = _prism(c, "coupling_body", 16, 0.022, 0.05, (x, 1.05, 4.25), (0, 0, 1), ST)
        o.name = "Coupling body (без номера каталога)"          # родительская сборка 07332-12000: не лист
        o["mass"] = float(_vol(o) * STEEL)
    for x in (0.40, 0.46):
        for z in (4.22, 4.28):
            _ring(c, "Gasket", "07332-52000", 0.022, 0.018, 0.004, (x, 1.05, z), (0, 0, 1), RB, RUBBER)
            _ring(c, "Clamp", "07332-62000", 0.026, 0.022, 0.010, (x, 1.05, z), (0, 0, 1), ST)
    pipes(c, "Tube", "561-61-85443", ROUTES["BRAKE"], 0.0, 0.4, 1, 0.020, ST)
    bumps(c, "Bracket", "561-61-84462", ROUTES["BRAKE"], 0.2, 0.4, 1, 0.020, (0.06, 0.02, 0.04), ST)
    fasten(c, route_slots(ROUTES["BRAKE"], 0.0, 0.4, 4, 0.020),
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    uclips(c, "Clip", "07283-36155", ROUTES["BRAKE"], 0.0, 0.4, 2, 0.020, ST)
    fasten(c, route_slots(ROUTES["BRAKE"], 0.4, 0.8, 4, 0.020),
           [("W", "Washer", "01643-31032"), ("N", "Nut", "01597-01009")], ST)
    pipes(c, "Tube", "561-84-81910", ROUTES["BRAKE"], 0.4, 0.8, 1, 0.020, ST)
    bumps(c, "Bracket", "561-61-84454", ROUTES["BRAKE"], 0.5, 0.7, 1, 0.020, (0.06, 0.02, 0.04), ST)
    uclips(c, "Clip, Pipe", "07283-38973", ROUTES["BRAKE"], 0.5, 0.7, 1, 0.020, ST)
    fasten(c, route_slots(ROUTES["BRAKE"], 0.5, 0.7, 2, 0.020),
           [("W", "Washer", "01643-31232"), ("N", "Nut", "01597-01211")], ST)
    rings_on(c, "Collar", "130-43-64260", ROUTES["BRAKE"], 0.0, 0.8, 4, 0.024, 0.020, 0.012, ST, STEEL)
    for pos, t in route_stations_safe(ROUTES["BRAKE"], 0.0, 0.8, 4):
        bolt(c, "Bolt", "01010-81245", tuple(pos[i] + _up_perp(t)[i] * 0.03 for i in range(3)), _up_perp(t), ST)
    _torus(c, "O-ring", "07000-B2100", 0.012, 0.0025, ROUTES["BRAKE"][-1], (0, 0, 1), RB)
    return c


def route_stations_safe(route, f0, f1, n):
    return route_stations(route, f0, f1, n)


def fig_019010(c):
    FIG[0] = "C0110-019010"
    ST, RB = M["steel"], M["rubber"]
    _box(c, "Bracket", "561-07-81412", (0.10, 0.12, 0.04), (-1.12, 2.00, 3.40), ST)
    _mark(_prism(c, "receiver", 20, 0.05, 0.25, (-1.12, 2.10, 3.10), (0, 1, 0), M["black"]), "Receiver,Dryer", "423-07-31571", PLASTIC)
    _box(c, "Bracket", "23S-56-53610", (0.06, 0.10, 0.04), (-1.10, 1.90, 3.10), ST)
    pipes(c, "Hose", "561-07-81351", ROUTES["AC"], 0.0, 1.0, 1, 0.012, M["hose"], RUBBER)
    pipes(c, "Hose", "561-07-81361", ROUTES["CAB"], 0.0, 1.0, 1, 0.012, M["hose"], RUBBER)
    fasten(c, route_slots(ROUTES["AC"], 0.0, 1.0, 2, 0.012), [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81225")], ST)
    fasten(c, route_slots(ROUTES["AC"], 0.0, 1.0, 2, 0.012), [("W", "Washer", "01643-30823"), ("B", "Bolt", "01010-80816")], ST)
    fasten(c, route_slots(ROUTES["CAB"], 0.0, 1.0, 2, 0.012), [("W", "Washer", "01643-30623"), ("B", "Bolt", "01010-80630")], ST)
    uclips(c, "Clip", "04434-52110", ROUTES["AC"], 0.0, 1.0, 2, 0.012, ST)
    rings_on(c, "Cushion", "07095-30314", ROUTES["AC"], 0.0, 1.0, 2, 0.018, 0.010, 0.012, RB)
    rings_on(c, "Collar", "195-979-5190", ROUTES["CAB"], 0.0, 1.0, 1, 0.016, 0.009, 0.012, ST)
    fasten(c, route_slots(ROUTES["CAB"], 0.0, 1.0, 1, 0.012), [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81016")], ST)
    fasten(c, route_slots(ROUTES["CAB"], 0.0, 1.0, 1, 0.012), [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81075")], ST)
    fasten(c, route_slots(ROUTES["TOPL"], 0.0, 1.0, 2, 0.012), [("W", "Washer", "01643-30823"), ("W", "Washer", "01643-30823"),
                                                                ("B", "Bolt", "01010-80825")], ST)
    for base, d in route_slots(ROUTES["TOPL"], 0.0, 1.0, 2, 0.012):
        nut(c, "Nut", "01580-10806", base, d, ST)
    return c


def fig_019011(c):
    FIG[0] = "C0110-019011"
    ST, RB, BK = M["steel"], M["rubber"], M["black"]
    # 1-2 шайба M16 ×8 и болт M16×45 ×8 — кронштейны кожуха; 3-4 болт M12×35 ×4 и шайба
    fasten(c, [((x, 1.24, 4.04), (0, 1, 0)) for x in linsp(-0.5, 0.5, 8)],
           [("W", "Washer", "01643-31645"), ("B", "Bolt", "01010-81645")], ST)
    fasten(c, [((x, 2.00 + 0.0, 4.26), (0, 0, 1)) for x in (-0.30, -0.10, 0.10, 0.30)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81235")], ST)
    # 5-7 секции сетки (кожух): 5 ×2 — верхние квадранты, 6 ×1 — нижний левый, 7 ×1 — нижний правый
    _sector(c, "Cover", "561-03-84111", 0, 90, 0.60, 0.50, (0, 2.25, 4.22), 0.03, ST)
    _sector(c, "Cover", "561-03-84111", 90, 180, 0.60, 0.50, (0, 2.25, 4.22), 0.03, ST)
    _sector(c, "Cover", "561-03-84121", 180, 270, 0.60, 0.50, (0, 2.25, 4.22), 0.03, ST)
    _sector(c, "Cover", "561-03-84131", 270, 360, 0.60, 0.50, (0, 2.25, 4.22), 0.03, ST)
    # 8-9 болт M12×30 ×23 и шайба — по передней грани кожуха вне окна (r > 0,64)
    grid = [(x, y) for x in linsp(-0.62, 0.62, 9) for y in linsp(1.55, 2.95, 9)
            if math.hypot(x, y - 2.25) >= 0.64]
    assert len(grid) >= 23, len(grid)
    fasten(c, [((x, y, 4.26), (0, 0, 1)) for (x, y) in grid[:23]],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    # 10-11 крышки боковые (L.H./R.H.) — пластины по нижним углам кожуха
    _box(c, "Cover,L.H", "561-03-84140", (0.25, 0.10, 0.02), (0.45, 1.52, 4.24), ST)
    _box(c, "Cover,R.H.", "561-03-84152", (0.25, 0.10, 0.02), (-0.45, 1.52, 4.24), ST)
    # 12-13 болт M12×30 ×16 и шайба — по окружности окна (r = 0,60)
    fasten(c, [((0.60 * math.cos(math.radians(22.5 * k)), 2.25 + 0.60 * math.sin(math.radians(22.5 * k)), 4.26), (0, 0, 1))
               for k in range(16)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81230")], ST)
    # 14 крышка ×1 — верхняя накладка кожуха; 15-16 болт M12×25 ×2 и шайба
    _box(c, "Cover", "561-03-84170", (0.9, 0.10, 0.02), (0.0, 3.06, 4.24), ST)
    fasten(c, [((x, 3.11, 4.24), (0, 1, 0)) for x in (-0.35, 0.35)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81225")], ST)
    # 17 дефлектор-полоса ×1 по нижней раме; 18-19 болт M12×20 ×6 и шайба
    _box(c, "Baffle", "561-03-81832", (1.10, 0.04, 0.12), (0.0, 1.22, 4.00), ST)
    fasten(c, [((x, 1.24, 4.00), (0, 1, 0)) for x in linsp(-0.45, 0.45, 6)],
           [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81220")], ST)
    return c


def fig_c0120_009001(c):
    FIG[0] = "C0120-009001"
    ST, RB, BK = M["steel"], M["rubber"], M["black"]
    pipes(c, "Tube", "561-03-82160", ROUTES["BYP"], 0.0, 1.0, 1, 0.020, ST)
    _torus(c, "O-ring", "07000-12120", 0.021, 0.0025, ENG_OUT, (0, 1, 0), RB)
    fasten(c, route_slots(ROUTES["BYP"], 0.0, 1.0, 4, 0.020), [("W", "Washer", "01643-31232"), ("B", "Bolt", "01010-81240")], ST)
    pipes(c, "Hose", "561-03-83160", ROUTES["PUMP"], 0.0, 1.0, 2, 0.022, M["hose"], RUBBER)
    clamps(c, "Clamp, Hose", "07299-00080", ROUTES["PUMP"], 0.0, 1.0, 6, 0.022, ST)
    clamps(c, "Clamp, Hose", "07299-00080", ROUTES["BYP"], 0.0, 1.0, 6, 0.022, ST)
    prisms_on(c, "Valve", "195-03-13540", ROUTES["BYP"], 0.5, 0.5, 1, 0.022, 0.06, ST)
    pipes(c, "Tube", "561-03-62660", ROUTES["RES"], 0.0, 0.5, 1, 0.020, ST)
    clamps(c, "Clamp, Hose", "07280-03223", ROUTES["RES"], 0.0, 0.5, 1, 0.022, ST)
    pipes(c, "Hose", "561-03-83110", ROUTES["RES"], 0.5, 1.0, 1, 0.022, M["hose"], RUBBER)
    pipes(c, "Hose", "561-03-83150", ROUTES["TOPL"], 0.0, 0.5, 1, 0.022, M["hose"], RUBBER)
    clamps(c, "Clamp", "07299-00130", ROUTES["BYP"], 0.0, 1.0, 4, 0.024, ST)
    clamps(c, "Clamp, Hose", "07281-10197", ROUTES["RES"], 0.5, 1.0, 1, 0.022, ST)
    pipes(c, "Tube", "07270-41511", ROUTES["PUMP"], 0.5, 1.0, 1, 0.020, ST)
    clamps(c, "Clamp, Hose", "07281-10197", ROUTES["PUMP"], 0.0, 0.5, 1, 0.022, ST)
    uclips(c, "Clip", "04434-51410", ROUTES["BYP"], 0.0, 1.0, 10, 0.020, ST)
    uclips(c, "Clip", "04434-51810", ROUTES["RES"], 0.0, 1.0, 2, 0.022, ST)
    fasten(c, route_slots(ROUTES["PUMP"], 0.0, 1.0, 11, 0.020), [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81020")], ST)
    prisms_on(c, "Valve", "195-03-13241", ROUTES["COLD"], 0.5, 0.5, 1, 0.022, 0.06, ST)
    pipes(c, "Tube", "561-03-81340", ROUTES["TOPL"], 0.0, 1.0, 1, 0.020, ST)
    pipes(c, "Hose", "561-03-83180", ROUTES["COLD"], 0.0, 0.5, 1, 0.022, M["hose"], RUBBER)
    pipes(c, "Hose", "09483-10332", ROUTES["COLD"], 0.5, 1.0, 1, 0.016, M["hose"], RUBBER)
    prisms_on(c, "Nipple", "561-03-81360", ROUTES["COLD"], 0.45, 0.45, 1, 0.015, 0.04, ST)
    pipes(c, "Hose", "09483-10408", ROUTES["HOT"], 0.0, 0.5, 1, 0.016, M["hose"], RUBBER)
    bumps(c, "Bracket", "431-03-11150", ROUTES["HOT"], 0.3, 0.4, 1, 0.016, (0.06, 0.02, 0.04), ST)
    uclips(c, "Clip", "04434-52110", ROUTES["HOT"], 0.3, 0.5, 1, 0.016, ST)
    clamps(c, "Clamp, Hose", "07281-10167", ROUTES["HOT"], 0.0, 0.5, 4, 0.022, ST)
    clamps(c, "Clamp, Hose", "07281-00229", ROUTES["COLD"], 0.0, 0.5, 4, 0.022, ST)
    rings_on(c, "Collar", "20Y-03-81140", ROUTES["HOT"], 0.5, 0.5, 1, 0.028, 0.022, 0.014, ST, STEEL)
    stk = route_slots(ROUTES["HOT"], 0.5, 0.5, 1, 0.020)
    fasten(c, stk, [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81070")], ST)
    return c


def fig_c0120_009002(c):
    FIG[0] = "C0120-009002"
    ST = M["steel"]
    pipes(c, "Tube", "561-03-82222", ROUTES["BYP"], 0.0, 0.5, 1, 0.020, ST)
    bumps(c, "Bracket", "561-95-82450", ROUTES["BYP"], 0.3, 0.6, 1, 0.020, (0.06, 0.02, 0.04), ST)
    fasten(c, route_slots(ROUTES["BYP"], 0.3, 0.6, 2, 0.020), [("W", "Washer", "01643-31032"), ("B", "Bolt", "01010-81025")], ST)
    uclips(c, "Clip", "07283-36155", ROUTES["BYP"], 0.6, 1.0, 2, 0.020, ST)
    fasten(c, route_slots(ROUTES["BYP"], 0.6, 1.0, 4, 0.020), [("W", "Washer", "01643-31032"), ("N", "Nut", "01597-01009")], ST)
    return c


def fig_c0120_009003(c):
    FIG[0] = "C0120-009003"
    ST = M["steel"]
    pipes(c, "Hose", "566-02-6E141", ROUTES["HOT"], 0.5, 1.0, 2, 0.035, M["hose"], RUBBER)
    clamps(c, "Clamp", "569-02-82190", ROUTES["HOT"], 0.5, 1.0, 16, 0.035, ST)
    pipes(c, "Elbow", "566-02-6E151", ROUTES["COLD"], 0.2, 0.8, 2, 0.035, ST)
    return c


def build_all(coll):
    """Все рисунки системы охлаждения в одну коллекцию (порядок — по номерам каталога)."""
    global TMP
    TMP = bpy.data.collections.new("cool_tmp")
    bpy.context.scene.collection.children.link(TMP)
    M.update(std_mats())
    M["alu"] = mat("aluminium_core", (0.72, 0.73, 0.75), 0.30, 0.9)
    M["hose"] = M["hose"]
    for fn in (fig_019001, fig_019002, fig_019003A, fig_019004, fig_019005, fig_019006, fig_019007, fig_019008,
               fig_019009, fig_019010, fig_019011, fig_c0120_009001, fig_c0120_009002, fig_c0120_009003):
        fn(coll)
    for o in list(TMP.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(TMP)
    TMP = None
    return coll
