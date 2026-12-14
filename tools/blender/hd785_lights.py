"""Освещение Komatsu HD785-7 (узел lights): фары и фонари передних кронштейнов, противотуманка, маячок, задний фонарный
блок с сигналом заднего хода, боковые фонари (крышки и жгуты), фонарь моторного отсека, фонари счётчика нагрузки.

Состав — по каталогу HD785-7 (tools/hd785_catalog/nodes/lights.json, поле bom: номер детали, название, количество по
каталогу с учётом сборки). Каждая позиция-лист — отдельный объект «название@номер@рисунок», количество — по каталогу
(сверка: tools/hd785_catalog/check_node.py). Корпуса сборок с подпозициями (23B-06-42460, 421-06-23350, 561-86-87410 и
др.) — геометрия без номера: номер сборки в ведомости не ставится, состав сборки — её подпозиции.

Выбор варианта (по фото заказчика docs/reference/hd785_site/1_front_IMG_1618.jpg, 3_rear_IMG_1620.jpg):
  — передние фары: вариант LED (J3220-111001 левый борт, J3220-111010 правый): под каждой прямоугольной фарой два
    LED-блока и янтарный габаритный фонарь на наружном крае. Варианты галоген/HID (J3220-080xxx, 061xxx, 104xxx, 105xxx)
    не моделируются: на фото не видны (HID-вариант с рабочей фарой 21T-06-33980 не совпадает по LED-блокам).
  — задние фонари: E0302-022002 (LED: три красных и два янтарных фонаря в ряд, два белых фонаря заднего хода и сигнал
    заднего хода по центру — на фото именно так). Рисунки E0302-010001…010003, 021001, 021002 — другие варианты, не
    моделируются (вместе с 022002 дали бы двойной набор фонарей).

Размеры: болты и шайбы — по коду номера каталога (01010-DDLL: Ø DD мм, длина LL мм; 01643-DD…: шайба Ø DD мм;
01580-DDTT: гайка Ø DD мм, толщина TT мм). Остальные размеры — ОЦЕНКА по фото и рисункам (в координатах Godot,
метры). Положения крупных узлов (фары, маячок, фонари счётчика нагрузки, задний фонарный блок) — по фото; положения
крепежа, жгутов и мелких деталей — ОЦЕНКА (НЕТ ДАННЫХ: трассировка жгутов по рисунку не видна).

Плотность: сталь 7850, пластик и резина 1150, корпуса ламп 1200, стекло ламп 2500 (кг/м³). Листовые кронштейны — лист
толщиной 4–6 мм, корпуса ламп и колпаки — оболочки со стенкой 3 мм (масса по стенке, не по сплошному объёму).

Ограничения и интеграция:
  — старые фонари в hd785.py (lights_housing / lights_lens у передних крыльев, lights_tail_* у задней перекладины,
    cab_beacon на левом борту) при сборке модели удаляются: их заменяет этот узел (по фото маячок — на правом борту);
  — круглые детали (лампы, колпак маячка, лампочки) — цилиндры и сферы, без вращения профиля; корпуса ламп — упрощённые
    (коробка-оболочка с линзой), решётка LED и рефлектор рисунка каталога не воспроизведены;
  — проводка и разъёмы — по составу каталога; схемы электрики мануала (Shop Manual, раздел «Diagrams») здесь не сверены:
    НЕТ ДАННЫХ — трасса жгутов и цепи питания ламп ожидают сверки;
  — положения фар, фонаря заднего хода и задних фонарей — по фото; маячок, фонари счётчика нагрузки, боковые фонари
    и фонарь моторного отсека — ОЦЕНКА (на фото не видны или видны частично), НЕТ ДАННЫХ у заказчика.
Система координат Godot: x — левый борт (+), y — вверх, z — вперёд; mlib.B() переводит в Blender.
"""
import json, math, os, re
import bpy, bmesh
from mathutils import Matrix
from mlib import *
import mlib

HERE = os.path.dirname(os.path.abspath(__file__))
NODE = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'tools', 'hd785_catalog', 'nodes', 'lights.json')

DEN = {'steel': 7850.0, 'plastic': 1150.0, 'housing': 1200.0, 'glass': 2500.0}
ALIGN = {'y': Matrix.Identity(4), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'z': Matrix.Rotation(math.pi / 2, 4, 'X')}
AX = {'x': (1.0, 0.0, 0.0), 'y': (0.0, 1.0, 0.0), 'z': (0.0, 0.0, 1.0)}


def _at(p, ax, t):
    return (p[0] + AX[ax][0] * t, p[1] + AX[ax][1] * t, p[2] + AX[ax][2] * t)


def _perim(cx, cy, hx, hy, z, n):
    """n точек по периметру прямоугольника в плоскости XY (высота z) — крепёж на плоском листе."""
    per = 4 * hx + 4 * hy
    out = []
    for i in range(n):
        s = per * i / n
        if s < 2 * hx:
            out.append((cx - hx + s, cy - hy, z))
        elif s < 2 * hx + 2 * hy:
            out.append((cx + hx, cy - hy + (s - 2 * hx), z))
        elif s < 4 * hx + 2 * hy:
            out.append((cx + hx - (s - 2 * hx - 2 * hy), cy + hy, z))
        else:
            out.append((cx - hx, cy + hy - (s - 4 * hx - 2 * hy), z))
    return out


def _polyline(pts, step):
    """Точки вдоль ломаной с шагом step (трассировка жгута, клипсы по жгуту)."""
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        n = max(1, int(L / step))
        for i in range(n):
            t = i / n
            out.append(tuple(a[j] + (b[j] - a[j]) * t for j in range(3)))
    out.append(pts[-1])
    return out


def _volume(o):
    me = o.data
    Mx = o.matrix_world
    vol = 0.0
    for poly in me.polygons:
        vs = [Mx @ me.vertices[i].co for i in poly.vertices]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    return abs(vol)


def _fin(coll, name, prims, dens=None):
    prims = [p for p in prims if p is not None]
    o = join(coll, name, prims) if len(prims) > 1 else prims[0]
    o.name = name
    if dens:
        o["mass"] = round(_volume(o) * dens, 5)
    return o


def _box(coll, pos, size, mat):
    return box(coll, "p", size, pos, mat, bevel=min(0.01, 0.3 * min(size)))


def _cyl(coll, pos, r, L, mat, axis='z', seg=16):
    return cyl(coll, "p", r, L, pos, mat, axis, seg, 0.0)


WALL = 0.003


def _shell(coll, pos, size, mat, t=WALL):
    """Коробка с толщиной стенки t (корпус ламп, колпаки): наружный объём минус внутренний."""
    outer = _box(coll, pos, size, mat)
    inner = _box(coll, pos, (size[0] - 2 * t, size[1] - 2 * t, size[2] - 2 * t), mat)
    cut(outer, inner)
    return outer


def _shell_cyl(coll, pos, r, L, mat, axis='z', t=WALL):
    outer = _cyl(coll, pos, r, L, mat, axis, 24)
    inner = _cyl(coll, pos, r - t, L - 2 * t, mat, axis, 24)
    cut(outer, inner)
    return outer


def _shell_sphere(coll, pos, r, mat, scale, t=WALL):
    outer = mlib.sphere(coll, "p", r, pos, mat, scale, 24)
    inner = mlib.sphere(coll, "p", r - t, pos, mat, scale, 24)
    cut(outer, inner)
    return outer


def _ring(coll, pos, r_in, r_out, t, mat, axis='z', seg=20):
    bm = bmesh.new()

    def circ(r, z):
        return [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
                for i in range(seg)]
    ot, ob, it, ib = circ(r_out, t / 2), circ(r_out, -t / 2), circ(r_in, t / 2), circ(r_in, -t / 2)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((ot[i], ot[j], ob[j], ob[i]))
        bm.faces.new((it[i], ib[i], ib[j], it[j]))
        bm.faces.new((ot[i], it[i], it[j], ot[j]))
        bm.faces.new((ob[i], ob[j], ib[j], ib[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mlib._mesh_obj("p", bm)
    o.matrix_world = Matrix.Translation(B(*pos)) @ ALIGN[axis]
    return mlib._finish(o, coll, mat, 0.0, smooth_angle=60.0)


def _tube(coll, pts, r, mat):
    return tube(coll, "p", pts, r, mat, seg=8)


GREEN = None


def _lens_mat(M, name):
    n = name.lower()
    if 'orange' in n or 'amber' in n:
        return M['amber']
    if 'red' in n:
        return M['tail']
    if 'green' in n:
        return GREEN
    return M['light']


def _dims(pn):
    """Ø и длина/толщина по номеру детали каталога Komatsu: 01010-DDLL (болт), 01643-DD.. (шайба), 01580-DDTT (гайка)."""
    s = pn.split('-')[1] if '-' in pn else ''
    try:
        return int(s[1:3]) / 1000.0, int(s[3:5]) / 1000.0
    except ValueError:
        return 0.008, 0.02


def _kind(name):
    n = name.lower()
    for key, k in (('bolt', 'bolt'), ('washer', 'washer'), ('nut', 'nut'), ('clip', 'clip'), ('band', 'band'),
                   ('cushion', 'cushion'), ('viscous', 'cushion'), ('spacer', 'spacer'), ('cap', 'cap'),
                   ('grommet', 'grommet'), ('wiring harness', 'harness'), ('lamp', 'lamp'), ('lens', 'lens'),
                   ('bulb', 'bulb'), ('globe', 'globe'), ('alarm', 'alarm'), ('support', 'plate'),
                   ('plate', 'plate'), ('cover', 'plate'), ('bracket', 'plate'), ('step', 'plate'),
                   ('tube', 'tube'), ('elbow', 'tube'), ('nipple', 'tube')):
        if n.startswith(key) or (key == 'wiring harness' and key in n):
            return k
    return 'small'


def _watt(name):
    m = re.search(r'(\d+)\s*(?:/\d+)?\s*watt', name.lower())
    return int(m.group(1)) if m else 10


# ---------------- построение одного экземпляра (тип геометрии — по названию детали) ----------------
def build_item(coll, M, label, pn, kind, pos, sp, named, face):
    """Один экземпляр детали. sp — параметры (размер, цвет линзы, направление, трасса)."""
    tag = label if not named else label
    dens = None
    prims = []
    if kind == 'bolt':
        d, L = _dims(pn)
        h = 0.7 * d
        prims = [_cyl(coll, _at(pos, 'z', face * h / 2), 0.95 * d, h, M['steel'], 'z', 6),
                 _cyl(coll, _at(pos, 'z', -face * 0.0025), d / 2, 0.005, M['steel'], 'z', 12)]
        dens = DEN['steel']
    elif kind == 'washer':
        d, _ = _dims(pn)
        t = 0.2 * d
        prims = [_ring(coll, _at(pos, 'z', face * t / 2), 0.53 * d, d, t, M['steel_light'], 'z')]
        dens = DEN['steel']
    elif kind == 'nut':
        d, t = _dims(pn)
        prims = [_cyl(coll, _at(pos, 'z', face * t / 2), 0.95 * d, t, M['zinc'], 'z', 6)]   # гайка на торце листа
        dens = DEN['steel']
    elif kind == 'clip':
        prims = [_box(coll, pos, (0.014, 0.008, 0.012), M['black'])]
        dens = DEN['plastic']
    elif kind == 'band':
        prims = [_ring(coll, pos, 0.015, 0.017, 0.004, M['hose'], 'y')]
        dens = DEN['plastic']
    elif kind == 'cushion':
        prims = [_cyl(coll, _at(pos, 'z', face * 0.006), 0.016, 0.012, M['rubber'], 'z', 16)]   # подушка на листе
        dens = DEN['plastic']
    elif kind == 'spacer':
        prims = [_cyl(coll, _at(pos, 'z', face * 0.012), 0.008, 0.012, M['steel'], 'z', 12)]   # стойка от листа наружу
        dens = DEN['steel']
    elif kind == 'cap':
        prims = [_cyl(coll, pos, 0.011, 0.008, M['black'], 'z', 14)]
        dens = DEN['plastic']
    elif kind == 'grommet':
        prims = [_ring(coll, pos, 0.006, 0.012, 0.006, M['rubber'], 'z')]
        dens = DEN['plastic']
    elif kind == 'harness':
        prims = [_tube(coll, sp['pts'], 0.0065, M['hose'])]
        dens = DEN['plastic']
    elif kind == 'lamp':
        size = sp.get('size', (0.20, 0.14, 0.12))
        fc = sp.get('face', face)
        lens_mat = sp.get('lens', M['light'])
        if sp.get('shape') == 'round':
            r = sp.get('r', 0.09)
            ax = sp.get('axis', 'z')
            L = size[1] if ax == 'y' else size[2]
            body = _shell_cyl(coll, pos, r, L, M['black'], ax)
            lens = None
            if lens_mat is not None:
                lens = _cyl(coll, _at(pos, ax, fc * (L / 2 + 0.005)), r * 0.92, 0.01, lens_mat, ax, 24)
            prims = [body, lens]
        else:
            body = _shell(coll, pos, size, M['black'])
            lens = _box(coll, _at(pos, 'z', fc * (size[2] / 2 + 0.004)), (size[0] * 0.82, size[1] * 0.82, 0.008), lens_mat)
            prims = [body, lens]
        dens = DEN['housing'] if named else None
    elif kind == 'lens':
        prims = [_box(coll, pos, sp.get('size', (0.08, 0.07, 0.012)), sp.get('lens', M['light']))]
        dens = DEN['plastic']
    elif kind == 'bulb':
        w = _watt(label)
        r = {3: 0.007, 5: 0.008, 12: 0.010, 25: 0.011, 35: 0.012, 70: 0.018}.get(w, 0.010)
        prims = [_cyl(coll, pos, r, 2.2 * r, M['light'], 'z', 12)]
        dens = DEN['glass']
    elif kind == 'globe':
        prims = [_shell_sphere(coll, pos, 0.09, M['amber'], (1.0, 1.0, 0.9))]
        dens = DEN['plastic']
    elif kind == 'alarm':
        prims = [_box(coll, pos, (0.12, 0.08, 0.06), M['black'])]
        dens = DEN['housing']
    elif kind == 'plate':
        size = sp.get('size', (0.20, 0.10, 0.03))
        if min(size) <= 0.008:
            prims = [_box(coll, pos, size, M['steel'])]
        else:
            prims = [_shell(coll, pos, size, M['steel'])]
        dens = DEN['steel']
    elif kind == 'tube':
        prims = [_cyl(coll, pos, 0.006, 0.03, M['steel'], 'x', 10)]
        dens = DEN['steel']
    else:
        prims = [_box(coll, pos, (0.02, 0.015, 0.015), M['black'])]
        dens = DEN['plastic']
    name = "%s@%s@%s" % (label, pn, sp['fig']) if named else label
    return _fin(coll, name, prims, dens if named else None)


# ---------------- раскладка по рисункам: главные узлы по фото, мелкий крепёж и жгуты — по рядам ----------------
def _front(sx, fig):
    X = sx * 2.20
    fast = _perim(X, 2.62, 0.31, 0.36, 4.606, 40)
    route = _polyline([(sx * 2.52, 2.98, 4.70), (sx * 2.56, 2.66, 4.70), (sx * 2.52, 2.30, 4.70),
                       (sx * 2.46, 2.02, 4.66), (sx * 2.30, 1.90, 4.62)], 0.035)
    grid = [(sx * (2.80 + 0.07 * (i % 3)), 2.25 + 0.07 * (i // 3), 4.72) for i in range(12)]
    main = {
        # несущий лист (Support / Plate / Bracket) — по фото: на переднем торце крыла, под палубой
        '561-85-8B310': [dict(pos=(X, 2.62, 4.603), size=(0.62, 0.72, 0.006))],
        '561-85-81130': [dict(pos=(X, 2.62, 4.603), size=(0.62, 0.72, 0.006))],
        '561-54-87560': [dict(pos=(X, 2.62, 4.603), size=(0.62, 0.72, 0.006))],
        '569-54-81391': [dict(pos=(sx * 2.20, 2.98, 4.70), size=(0.30, 0.02, 0.16))],
        '561-54-86910': [dict(pos=(sx * 2.45, 2.92, 4.66), size=(0.18, 0.08, 0.10))],
        '561-54-86920': [dict(pos=(sx * 2.45, 2.92, 4.66), size=(0.18, 0.08, 0.10))],
        '561-86-8A970': [dict(pos=(sx * 2.02, 2.28, 4.66), size=(0.20, 0.06, 0.10))],
        '561-86-8A980': [dict(pos=(sx * 2.02, 2.28, 4.66), size=(0.20, 0.06, 0.10))],
        '561-86-8A950': [dict(pos=(X, 2.56, 4.609), size=(0.42, 0.52, 0.006))],
        '561-86-8A960': [dict(pos=(X, 2.56, 4.609), size=(0.42, 0.52, 0.006))],
        '561-86-8A920': [dict(pos=(X, 2.56, 4.609), size=(0.42, 0.52, 0.006))],
        '561-85-81310': [dict(pos=(sx * 2.40, 2.00, 4.62), size=(0.16, 0.14, 0.05))],
        '561-85-81360': [dict(pos=(sx * 2.20, 2.00, 4.60), size=(0.24, 0.10, 0.05))],
        '561-54-8H141': [dict(pos=(sx * 2.20, 2.15, 4.62), size=(0.12, 0.10, 0.06))],
        '09679-0200A': [dict(pos=(sx * 2.30, 2.60, 4.31), size=(0.04, 0.03, 0.002))],
        # фары: прямоугольная (561-06-83380) и LED (561-06-83370) — по фото, одна над другой
        '561-06-83380': [dict(pos=(X, 2.80, 4.68), size=(0.26, 0.18, 0.14), lens=M_LIGHT[0], face=1)],
        '561-06-83370': [dict(pos=(X, 2.47, 4.66), size=(0.18, 0.14, 0.10), lens=M_LIGHT[0], face=1)],
        # габаритно-поворотный янтарный фонарь (23B-06-42460) — сборка: корпус без номера + подпозиции
        '23B-06-42460': [dict(pos=(sx * 2.48, 2.46, 4.646), size=(0.10, 0.09, 0.08), lens=M_AMBER[0], face=1)],
        '41G-06-13210': [dict(pos=(sx * 2.48, 2.46, 4.696), size=(0.08, 0.07, 0.012), lens=M_AMBER[0])],
        '41G-06-13220': [dict(pos=(sx * 2.48, 2.46, 4.606), size=(0.08, 0.07, 0.012), lens=M_AMBER[0])],
        '41G-06-13230': [dict(pos=(sx * 2.48, 2.46, 4.65))],
        '08105-12420': [dict(pos=(sx * 2.50, 2.46, 4.65))],
        # противотуманка 22T-06-24110 (круглая по сборке 22T-06-24110 «Lamp»), только в варианте правого борта
        '22T-06-24110': [dict(pos=(sx * 2.40, 2.00, 4.68), shape='round', r=0.09, size=(0.10, 0.10, 0.07), lens=M_LIGHT[0], face=1)],
        '421-06-23330': [dict(pos=(sx * 2.40, 2.00, 4.66))],
        '561-84-86160': [dict(pts=[(sx * 2.10, 2.94, 4.68), (sx * 2.30, 2.60, 4.70), (sx * 2.42, 2.25, 4.70), (sx * 2.46, 1.98, 4.66)])],
        '561-84-86450': [dict(pts=[(sx * 2.05, 2.90, 4.68), (sx * 2.10, 2.20, 4.66), (sx * 2.10, 1.90, 4.62)])],
        '561-84-86170': [dict(pts=[(sx * 2.06, 2.92, 4.68), (sx * 2.26, 2.60, 4.70), (sx * 2.40, 2.26, 4.70), (sx * 2.44, 1.96, 4.64)])],
        '561-84-86440': [dict(pts=[(sx * 2.00, 2.90, 4.68), (sx * 2.12, 2.40, 4.68), (sx * 2.18, 1.92, 4.64)])],
    }
    return dict(sx=sx, fig=fig, face=1, fast=fast, route=route, grid=grid, main=main)


def _rear(fig):
    fast = _perim(0.0, 2.10, 0.575, 0.125, -3.442, 40)
    route = _polyline([(-0.56, 1.82, -3.47), (0.0, 1.78, -3.47), (0.56, 1.82, -3.47)], 0.035)
    grid = [(-0.45 + 0.1 * (i % 10), 1.66, -3.50) for i in range(12)]
    lamp = lambda x, lens: dict(pos=(x, 2.30, -3.475), size=(0.14, 0.14, 0.07), lens=lens, face=-1)
    main = {
        '421-06-23350': [lamp(-0.46, M_LIGHT[0]), lamp(0.46, M_LIGHT[0])],
        '421-06-23320': [dict(pos=(-0.46, 2.30, -3.51), size=(0.11, 0.11, 0.01), lens=M_LIGHT[0]),
                         dict(pos=(0.46, 2.30, -3.51), size=(0.11, 0.11, 0.01), lens=M_LIGHT[0])],
        '421-06-23330': [dict(pos=(-0.46, 2.30, -3.48)), dict(pos=(0.46, 2.30, -3.48))],
        '561-06-85620': [dict(pos=(x, 2.10, -3.475), size=(0.19, 0.14, 0.07), lens=M_TAIL[0], face=-1) for x in (-0.24, 0.0, 0.24)],
        '561-06-85630': [dict(pos=(x, 2.10, -3.475), size=(0.19, 0.14, 0.07), lens=M_AMBER[0], face=-1) for x in (-0.48, 0.48)],
        '561-06-85660': [dict(pos=(0.0, 2.10, -3.44), size=(1.15, 0.25, 0.004))],
        '08164-B0000': [dict(pos=(0.0, 2.30, -3.475))],
        '561-84-86291': [dict(pts=[(-0.56, 1.82, -3.47), (-0.2, 1.74, -3.47), (0.0, 1.70, -3.47)])],
        '561-84-8A130': [dict(pts=[(0.56, 1.82, -3.47), (0.2, 1.74, -3.47), (0.0, 1.70, -3.47)])],
    }
    return dict(sx=0, fig=fig, face=-1, fast=fast, route=route, grid=grid, main=main)


M_LIGHT = [None]
M_TAIL = [None]
M_AMBER = [None]


def _beacon(fig):
    X, Y, Z = -2.95, 3.25, 4.50
    fast = _perim(X, 3.12, 0.08, 0.06, 4.58, 20)
    route = _polyline([(X, 3.45, 4.62), (X, 3.00, 4.62)], 0.035)
    grid = [(X + 0.08 * (i % 3), 2.9 - 0.06 * (i // 3), 4.6) for i in range(8)]
    main = {
        '08154-12400': [dict(pos=(X, Y, Z), shape='round', r=0.10, size=(0.10, 0.16, 0.10), lens=None, face=1, axis='y')],
        '08154-10003': [dict(pos=(X, 3.40, Z))],
        '08103-02460': [dict(pos=(X, Y, Z))],
        '561-85-81340': [dict(pos=(X, 3.12, Z), size=(0.16, 0.12, 0.16))],
        '561-85-81350': [dict(pos=(X, 3.04, Z), size=(0.20, 0.05, 0.20))],
    }
    return dict(sx=-1, fig=fig, face=1, fast=fast, route=route, grid=grid, main=main)


def _engine(fig):
    X, Y, Z = 0.0, 2.75, 4.28
    fast = _perim(X, Y, 0.10, 0.04, 4.295, 12)
    route = _polyline([(-0.20, 2.72, 4.33), (0.0, 2.62, 4.31), (0.20, 2.50, 4.31)], 0.03)
    grid = [(0.25 + 0.06 * (i % 3), 2.55 + 0.05 * (i // 3), 4.31) for i in range(8)]
    main = {
        '561-85-81471': [dict(pos=(X, Y, Z), size=(0.20, 0.08, 0.03))],
        '421-06-23350': [dict(pos=(X, Y, 4.35), size=(0.20, 0.12, 0.10), lens=M_LIGHT[0], face=1)],
        '561-85-81490': [dict(pts=[(-0.20, 2.72, 4.33), (0.0, 2.62, 4.31), (0.20, 2.50, 4.31)])],
    }
    return dict(sx=0, fig=fig, face=1, fast=fast, route=route, grid=grid, main=main)


def _payload(sx, fig):
    X, Y, Z = sx * 2.95, 3.85, 4.52
    fast = _perim(X, Y, 0.17, 0.15, 4.57, 40)
    route = _polyline([(X, 3.55, 4.52), (X, 3.20, 4.50), (X, 2.90, 4.50)], 0.035)
    grid = [(X + 0.06 * (i % 3), 3.05 - 0.06 * (i // 3), 4.45) for i in range(12)]
    lens_row = [(M_LIGHT[0], 3.97, 'green'), (M_AMBER[0], 3.85, 'amber'), (M_TAIL[0], 3.73, 'red')]
    main = {
        '561-86-8A200': [dict(pos=(X, Y, Z), size=(0.34, 0.30, 0.10))],
        '561-86-8A110': [dict(pos=(X, Y, Z), size=(0.34, 0.30, 0.10))],
        '561-86-8A320': [dict(pos=(X, Y, 4.575), size=(0.30, 0.26, 0.03))],
        '561-86-8A330': [dict(pos=(X, Y, 4.575), size=(0.30, 0.26, 0.03))],
        '569-86-87321': [dict(pos=(X, Y, 4.575), size=(0.30, 0.26, 0.03))],
        '561-86-87410': [dict(pos=(X, y, 4.61), size=(0.12, 0.08, 0.06), lens=GREEN, face=1) for (_, y, _) in lens_row[:1]],
        '561-86-87420': [dict(pos=(X, 3.85, 4.61), size=(0.12, 0.08, 0.06), lens=M_AMBER[0], face=1)],
        '561-86-87430': [dict(pos=(X, 3.73, 4.61), size=(0.12, 0.08, 0.06), lens=M_TAIL[0], face=1)],
        '08110-12410': [dict(pos=(X, 3.97, 4.60)), dict(pos=(X, 3.85, 4.60)), dict(pos=(X, 3.73, 4.60))],
        '561-86-8A340': [dict(pos=(X, 3.55, 4.55), size=(0.30, 0.10, 0.06))],
        '561-86-8A350': [dict(pos=(X, 3.55, 4.55), size=(0.30, 0.10, 0.06))],
        '08037-02512': [dict(pos=(X, 3.50, 4.60))],
        '561-84-86140': [dict(pts=[(X, 3.55, 4.52), (X, 3.20, 4.50), (X, 2.90, 4.50)])],
        '561-84-86150': [dict(pts=[(X, 3.55, 4.52), (X, 3.20, 4.50), (X, 2.90, 4.50)])],
    }
    return dict(sx=sx, fig=fig, face=1, fast=fast, route=route, grid=grid, main=main)


def _covers(fig):
    if fig == 'E0350-001001':
        X, Y, Z = 2.90, 1.60, 0.80
        fast = _perim(X, Y, 0.15, 0.06, Z + 0.02, 12)
        route = _polyline([(X, 1.70, 0.90), (X + 0.02, 1.50, 0.60), (X, 1.30, 0.30)], 0.035)
        main = {'561-85-81180': [dict(pos=(X, Y, Z), size=(0.30, 0.12, 0.04))]}
    elif fig == 'E0350-002001':
        X, Y, Z = -0.40, 3.65, 2.66
        fast = _perim(X, Y, 0.15, 0.20, Z + 0.02, 12)
        route = _polyline([(X, 3.92, Z + 0.02), (X, 3.38, Z + 0.02)], 0.035)
        main = {'561-84-81250': [dict(pos=(X, 3.92, Z), size=(0.28, 0.12, 0.04))],
                '561-84-84250': [dict(pos=(X, 3.38, Z), size=(0.28, 0.12, 0.04))]}
    else:
        X, Y, Z = 2.90, 1.60, 0.80
        fast = _perim(X, Y, 0.15, 0.06, Z + 0.02, 12)
        route = _polyline([(X, 1.70, 0.90), (X + 0.02, 1.50, 0.60), (X, 1.30, 0.30)], 0.035)
        main = {'561-85-81211': [dict(pts=[(X, 1.70, 0.90), (X + 0.02, 1.50, 0.60), (X, 1.30, 0.30)])],
                '561-85-81220': [dict(pts=[(X + 0.05, 1.70, 0.90), (X + 0.06, 1.50, 0.60), (X + 0.05, 1.30, 0.30)])]}
    return dict(sx=0, fig=fig, face=1, fast=fast, route=route, grid=[(X, Y + 0.2, Z)] * 4, main=main)


def _cfg(fig, M):
    global GREEN
    GREEN = mlib.mat("lens_green", (0.05, 0.45, 0.12), 0.2, 0.0, emission=(0.1, 0.8, 0.2))
    M_LIGHT[0], M_TAIL[0], M_AMBER[0] = M['light'], M['tail'], M['amber']
    if fig == 'J3220-111001':
        c = _front(1, fig)
    elif fig == 'J3220-111010':
        c = _front(-1, fig)
    elif fig == 'E0302-022002':
        c = _rear(fig)
    elif fig == 'E0340-001001':
        c = _beacon(fig)
    elif fig == 'E0370-002001':
        c = _engine(fig)
    elif fig == 'E0820-004001':
        c = _payload(-1, fig)
    elif fig == 'E0820-004002':
        c = _payload(1, fig)
    else:
        c = _covers(fig)
    return c


def build_lights(coll, M):
    """Строит все позиции узла: главные узлы — по раскладке рисунка (c['main']), остальные — по пулам крепежа,
    жгутов и мелких деталей. Каждый экземпляр строки bom создаётся ровно total раз (сверка — check_node.py)."""
    node = json.load(open(NODE, encoding='utf-8'))
    byfig = {}
    for r in node['bom']:
        byfig.setdefault(r['fig'], []).append(r)
    for fig in node['figs']:
        c = _cfg(fig, M)
        cnt = {'fast': 0, 'route': 0, 'grid': 0}
        mcnt = {}
        for r in byfig[fig]:
            kind = _kind(r['name'])
            pn = r['pn']
            for _ in range(r['total']):
                k = mcnt.get(pn, 0)
                mcnt[pn] = k + 1
                ms = c['main'].get(pn, [])
                if k < len(ms):
                    sp = dict(ms[k])
                    sp['fig'] = fig
                    if 'pts' in sp:
                        build_item(coll, M, r['name'], pn, 'harness', None, sp, r['leaf'], c['face'])
                    else:
                        pos = sp.pop('pos')
                        build_item(coll, M, r['name'], pn, kind, pos, sp, r['leaf'], sp.get('face', c['face']))
                    continue
                # мелкий крепёж, клипсы и жгуты — по пулам (ОЦЕНКА положения)
                if kind in ('bolt', 'washer', 'nut', 'cushion', 'spacer', 'grommet'):
                    pool, key = c['fast'], 'fast'
                elif kind in ('clip', 'band', 'cap'):
                    pool, key = (c['route'] or c['fast']), 'route'
                else:
                    pool, key = (c['grid'] or c['fast']), 'grid'
                pos = pool[cnt[key] % len(pool)]
                cnt[key] += 1
                build_item(coll, M, r['name'], pn, kind, pos, {'fig': fig}, r['leaf'], c['face'])
    return node


if __name__ == '__main__':
    import sys
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_lights'
    os.makedirs(out, exist_ok=True)
    reset()
    M = std_mats()
    coll = collection("lights")
    build_lights(coll, M)
    export_glb(coll, os.path.join(out, "hd785_lights.glb"))
