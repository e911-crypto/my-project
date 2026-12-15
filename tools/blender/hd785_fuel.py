"""Топливная система двигателя KOMATSU SAA12V140E-3 (HD785-7): насосы подачи L/R, привод насоса, рампы Common Rail,
форсунки, трубопроводы банков и топливного блока, обратка. Узел engine_fuel.json.

Состав и количество на машину — каталог LinkOne, базовая комплектация (стандартная спецификация), рисунки:
  A4010-001001A … A4010-001009 (насосы подачи L/R с внутренними деталями, рампы Common Rail L/R, крепления);
  A4040-003001 (кронштейн насоса, трубки обратки L/R); A4050-002001 (трубки рампа — форсунка, 12 шт.);
  A4050-002002 (опоры трубок); A4050-002003 (колпаки и крышки трубок); A4050-002004 (трубки насос — рампа);
  A4060-001001 (лубрикатор насоса); A4080-001001 (привод насоса подачи); A4110-007001 (трубопровод правого банка);
  A4110-007002 (трубопровод левого банка); A4210-001001 (форсунки, 12 шт., с клеммами и жгутами);
  A4230-002001 (обратка топлива).
A4110 — трубопроводы (не форсунки: форсунки — A4210). Варианты A4110-003/-004/-005/-008, A4040-002001, A4060-002001 —
низкосортное топливо, биодизель, ранние серии — в модель не входят (см. skip узла).

Состав (количество) по рисункам — точно, проверяется скриптом tools/hd785_catalog/check_node.py. Номера деталей — каталожные.
Вес: известного веса позиций в источниках нет (мануал даёт массу двигателя в сборе) — вес = объём × плотность:
сталь 7850 кг/м³, резина 1150 кг/м³. Все веса — ОЦЕНКА, записаны в ведомость как mass.

ОЦЕНКИ (нет данных в источниках, размеры — по типу детали и номеру крепежа «01010-81025» = Ø10 × 25 мм):
  форма каждой позиции — по типу детали (кольцо, шестигранник, трубка, короб, цилиндр), размеры — ОЦЕНКА;
  хвостовики болтов и штифтов не моделируются (как в hd785_frontsupport.py);
  трубопроводы — отрезки и гнутые трассы ОЦЕНКА: нет координат трасс на рисунке;
  размещение деталей узла: рисунки разнесённые, без координат. Детали собраны в зоны (упаковка по объёмам): внутри
  зоны пересечений между деталями нет (проверка по габаритам). Пересечения с блоком и головками — в отчёте pen_pairs.
  Форсунки ставятся в 12 цилиндров по схеме «6 в правом банке, 6 в левом» (шаг 0,170 м, как в hd785_engine.py).
  Цвет и сторона R.H./L.H. — по знаку z (правый банк — +z); сторона подтверждается заказчиком.

Пересечения, которые модель не снимает (источник — отсутствие посадочных отверстий в других модулях):
  форсунки (тело 0,37 м от поверхности головки) входят в головку и крышку: в модели головки и крышки сплошные,
  посадочные отверстия под форсунки не вырезаны (модуль головки — hd785_engine.py, вне этого узла).

Координаты — как у блока (hd785_block.py): ось коленвала — X, Y вверх, Z поперёк; ряды — ±30° от вертикали,
деки на расстоянии L_DECK = 0,750 м от оси коленвала.
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mlib import *  # noqa: F401,F403,E402
from mlib import _rot_matrix, _finish, _mesh_obj  # noqa: E402
import hd785_wheel as HW  # noqa: E402

L_DECK = 0.750
ALPHA = math.radians(30.0)                  # полуугол V-образного блока (V_DEG 60°)
PITCH = 0.170                               # шаг цилиндров вдоль коленвала (hd785_engine.py)
NHEAD = 6                                   # цилиндров в ряду
INJ_R = 0.0095                              # корпус форсунки, радиус — ОЦЕНКА
INJ_TOP = 0.370                             # верх корпуса форсунки над деком (через головку и крышку), ОЦЕНКА
STACK0 = INJ_TOP                            # стопка деталей над форсункой: первая деталь садится на торец корпуса
RAIL_LY, RAIL_PZ, RAIL_R, RAIL_LEN = 0.22, 0.18, 0.03, 1.20   # рампа: высота, вынос наружу, радиус, длина — ОЦЕНКА
RHO_ST, RHO_RB = 7850.0, 1150.0
RUBBER_MATS = ("rubber", "hose")


class WF:
    """Мировая система (Godot)."""
    rot = (0.0, 0.0, 0.0)

    @staticmethod
    def w(p):
        return (float(p[0]), float(p[1]), float(p[2]))


class BF:
    """Система ряда s (+1 — правый, −1 — левый): ly — вдоль оси цилиндра от деки, pz — вынос наружу от оси ряда."""

    def __init__(self, s):
        self.s = s
        self.rot = (s * ALPHA, 0.0, 0.0)

    def w(self, p):
        s, th = self.s, self.s * ALPHA
        lx, ly, lz = float(p[0]), float(p[1]), self.s * float(p[2])
        y = ly * math.cos(th) - lz * math.sin(th) + L_DECK * math.cos(ALPHA)
        z = ly * math.sin(th) + lz * math.cos(th) + s * L_DECK * math.sin(ALPHA)
        return (lx, y, z)


def _ang(s):
    return s * ALPHA


def _x_of(i):
    """Продольная координата цилиндра i (0…5) в ряду."""
    return (i - (NHEAD - 1) / 2.0) * PITCH


def _vol(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    v = abs(bm.calc_volume())
    bm.free()
    return v


def _annulus(coll, name, c_world, rot, Ro, Ri, h, mat, seg=24):
    """Кольцо (шайба, уплотнение, хомут): призма с отверстием, ось — Godot Y, центр в c_world."""
    bm = bmesh.new()

    def circ(R, y):
        return [bm.verts.new(B(R * math.cos(2 * math.pi * i / seg), y, R * math.sin(2 * math.pi * i / seg)))
                for i in range(seg)]
    ot, ob = circ(Ro, h / 2), circ(Ro, -h / 2)
    it, ib = circ(Ri, h / 2), circ(Ri, -h / 2)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((ot[i], ot[j], ob[j], ob[i]))
        bm.faces.new((it[i], ib[i], ib[j], it[j]))
        bm.faces.new((ot[i], it[i], it[j], ot[j]))
        bm.faces.new((ob[i], ob[j], ib[j], ib[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*c_world)) @ _rot_matrix(rot)
    return _finish(obj, coll, mat, 0.0, 2, smooth_angle=60.0)


def _diam(pn):
    """Диаметр резьбы по 5-значной части номера крепежа: 01010-81025 → Ø10 × 25 мм (ОЦЕНКА по соглашению Komatsu)."""
    m = re.search(r'(\d{5})$', pn or '')
    if not m:
        return 8
    d = int(m.group(1)[1:3])
    return d if 4 <= d <= 24 else 8


AF = {6: 10, 8: 13, 10: 17, 12: 19, 14: 22, 16: 24}


def _hex(d):
    af = AF.get(d, int(round(1.7 * d)))
    return af / 1000.0 / math.sqrt(3.0), 0.6 * d / 1000.0


def shape_of(name, pn):
    """Геометрия по типу детали (словарь). Размеры — ОЦЕНКА по типу; назначение — в поле purpose."""
    n = name.lower().strip()
    d = _diam(pn)
    if n.startswith('o-ring'):
        return dict(k='ringtube', R=0.0115, r=0.0017, mat='rubber', tag='o_ring',
                    purpose='уплотняет стык (кольцо круглого сечения): не даёт течь топлива')
    if n.startswith('seal, oil'):
        return dict(k='ring', Ro=0.030, Ri=0.020, h=0.008, mat='rubber', tag='seal_oil',
                    purpose='уплотняет вал насоса: удерживает топливо внутри корпуса')
    if n.startswith('seal, washer'):
        return dict(k='ring', Ro=0.0075, Ri=0.0045, h=0.0016, mat='rubber', tag='seal_washer',
                    purpose='уплотняет резьбовое соединение (шайба-уплотнение) при затяжке болта')
    if n.startswith('gasket'):
        return dict(k='ring', Ro=0.024, Ri=0.012, h=0.002, mat='rubber', tag='gasket',
                    purpose='уплотняет плоский фланец: не даёт течь топлива')
    if n.startswith('washer'):
        return dict(k='ring', Ro=d / 1000.0, Ri=0.53 * d / 1000.0, h=0.002, mat='steel', tag='washer',
                    purpose='распределяет усилие затяжки болта, защищает поверхность')
    if n.startswith('nut'):
        r, h = _hex(d)
        return dict(k='hex', r=r, h=0.8 * d / 1000.0, mat='steel', tag='nut',
                    purpose='крепит шпильку или болт на резьбе (стягивает соединение)')
    if n.startswith('bolt') or n.startswith('screw'):
        r, h = _hex(d)
        return dict(k='hex', r=r, h=h, mat='steel', tag='bolt',
                    purpose='стягивает и крепит деталь к корпусу или опоре')
    if n.startswith('plug'):
        return dict(k='hex', r=0.0085, h=0.012, mat='steel', tag='plug',
                    purpose='закрывает технологическое отверстие (пробка)')
    if n.startswith('key'):
        return dict(k='box', size=(0.008, 0.008, 0.025), mat='steel', tag='key',
                    purpose='передаёт крутящий момент от вала на ступицу (шпонка)')
    if n.startswith('ring, snap'):
        return dict(k='ring', Ro=0.0135, Ri=0.0105, h=0.0012, mat='steel', tag='ring_snap',
                    purpose='удерживает деталь на валу (стопорное кольцо)')
    if n.startswith('ring'):
        return dict(k='ring', Ro=0.015, Ri=0.011, h=0.003, mat='steel', tag='ring',
                    purpose='фиксирует положение детали в посадке')
    if 'spring' in n:
        return dict(k='helix', R=0.0045, wire=0.0009, L=0.020, turns=5, mat='steel', tag='spring',
                    purpose='создаёт усилие возврата: прижимает клапан или седло')
    if n.startswith('seat'):
        return dict(k='ring', Ro=0.011, Ri=0.006, h=0.004, mat='steel', tag='seat',
                    purpose='опора пружины или клапана, передаёт усилие на корпус')
    if n.startswith('tube'):
        r = 0.0035 if 'injection' in n else 0.0055
        return dict(k='tube', r=r, L=0.18, mat='pipe', tag='tube',
                    purpose='направляет поток топлива под давлением (трубопровод)')
    if n.startswith('hose'):
        return dict(k='tube', r=0.009, L=0.20, mat='hose', tag='hose',
                    purpose='гибкий шланг: направляет топливо и компенсирует вибрацию')
    if 'harness' in n:
        return dict(k='tube', r=0.005, L=0.20, mat='hose', tag='harness',
                    purpose='жгут проводов к форсунке: передаёт управляющий сигнал')
    if n.startswith('clamp'):
        return dict(k='ring', Ro=0.016, Ri=0.0128, h=0.012, mat='steel', tag='clamp',
                    purpose='удерживает трубку на опоре, гасит вибрацию')
    if n.startswith('clip'):
        return dict(k='box', size=(0.02, 0.006, 0.012), mat='steel', tag='clip',
                    purpose='крепит жгут или трубку к корпусу (клипса)')
    if n.startswith('cap'):
        return dict(k='cyl', r=0.009, h=0.012, mat='rubber', tag='cap',
                    purpose='защитный колпак: закрывает штуцер от загрязнения')
    if n.startswith('cover'):
        return dict(k='box', size=(0.04, 0.012, 0.04), mat='steel', tag='cover',
                    purpose='закрывает узел: защищает от загрязнения и брызг')
    if n.startswith('bracket'):
        return dict(k='box', size=(0.07, 0.012, 0.035), mat='steel', tag='bracket',
                    purpose='крепит узел или трубопровод к корпусу (кронштейн)')
    if n.startswith('plate'):
        return dict(k='box', size=(0.03, 0.004, 0.03), mat='steel', tag='plate',
                    purpose='прижимает или перекрывает посадку детали')
    if n.startswith('block'):
        return dict(k='box', size=(0.06, 0.03, 0.04), mat='steel', tag='block',
                    purpose='распределительный блок: соединяет трубопроводы, держит фильтр/датчик')
    if n.startswith('joint'):
        return dict(k='hex', r=0.012, h=0.02, mat='steel', tag='joint',
                    purpose='соединяет трубопроводы (переходная деталь)')
    if n.startswith('union'):
        return dict(k='hex', r=0.012, h=0.03, mat='steel', tag='union',
                    purpose='соединяет две трубки по оси (штуцер-муфта)')
    if n.startswith('collar'):
        return dict(k='ring', Ro=0.010, Ri=0.006, h=0.008, mat='steel', tag='collar',
                    purpose='упор и уплотнение трубки в штуцере (кольцо-кромка)')
    if n.startswith('spacer'):
        return dict(k='ring', Ro=0.009, Ri=0.0065, h=0.015, mat='steel', tag='spacer',
                    purpose='держит зазор между деталями (распорка)')
    if n.startswith('adapter'):
        return dict(k='hex', r=0.011, h=0.03, mat='steel', tag='adapter',
                    purpose='переходник резьбы между трубкой и корпусом')
    if n.startswith('coupling'):
        return dict(k='cyl', r=0.02, h=0.03, mat='steel', tag='coupling',
                    purpose='муфта: передаёт момент от вала к валу')
    if n.startswith('shaft'):
        return dict(k='cyl', r=0.010, h=0.08, mat='steel', tag='shaft',
                    purpose='вал: передаёт вращение от шестерни к приводу насоса')
    if n.startswith('bushing'):
        return dict(k='ring', Ro=0.012, Ri=0.0095, h=0.02, mat='steel', tag='bushing',
                    purpose='подшипник скольжения вала (втулка)')
    if n.startswith('camshaft'):
        return dict(k='cyl', r=0.012, h=0.14, mat='steel', tag='camshaft',
                    purpose='кулачковый вал насоса: открывает плунжер подачи топлива')
    if n.startswith('gear'):
        return dict(k='cyl', r=0.035, h=0.02, mat='steel', tag='gear',
                    purpose='шестерня: передаёт вращение от привода к насосу (зубья не моделируются)')
    if n.startswith('bearing'):
        return dict(k='ring', Ro=0.012, Ri=0.007, h=0.01, mat='steel', tag='bearing',
                    purpose='роликовый подшипник: опора вала')
    if n.startswith('tappet'):
        return dict(k='cyl', r=0.012, h=0.04, mat='steel', tag='tappet',
                    purpose='толкатель: передаёт движение кулачка на плунжер')
    if n.startswith('valve'):
        return dict(k='cyl', r=0.008, h=0.025, mat='steel', tag='valve',
                    purpose='клапан: перекрывает или перепускает поток топлива')
    if 'element' in n or n.startswith('filter'):
        return dict(k='ring', Ro=0.030, Ri=0.012, h=0.05, mat='steel', tag='filter',
                    purpose='фильтрующий элемент: очищает топливо')
    if n.startswith('limiter'):
        return dict(k='hex', r=0.009, h=0.03, mat='steel', tag='limiter',
                    purpose='ограничитель расхода или давления топлива в рампе')
    if n.startswith('sensor'):
        return dict(k='cyl', r=0.011, h=0.03, mat='steel', tag='sensor',
                    purpose='датчик: измеряет давление или температуру топлива, передаёт сигнал блоку')
    if n.startswith('injector'):
        return dict(k='cyl', r=INJ_R, h=INJ_TOP, mat='steel', tag='injector',
                    purpose='форсунка: впрыскивает топливо в камеру сгорания цилиндра')
    if n.startswith('holder'):
        return dict(k='box', size=(0.05, 0.02, 0.05), mat='steel', tag='holder',
                    purpose='держатель форсунки: прижимает форсунку к головке')
    if n.startswith('pump subassembly'):
        return dict(k='cyl', r=0.05, h=0.08, mat='steel', tag='pump_sub',
                    purpose='узел насоса подачи: создаёт давление топлива')
    if n.startswith('case'):
        return dict(k='box', size=(0.12, 0.06, 0.12), mat='steel', tag='case',
                    purpose='корпус: держит внутренние детали насоса')
    if n.startswith('housing') or n.startswith('pump'):
        return dict(k='box', size=(0.16, 0.12, 0.12), mat='steel', tag='housing',
                    purpose='корпус насоса или привода: держит внутренние детали, крепится к блоку')
    return dict(k='box', size=(0.02, 0.02, 0.02), mat='steel', tag='part',
                purpose='деталь узла (уточняется по рисунку)')


def dims_of(sh):
    k = sh['k']
    if k in ('cyl', 'hex'):
        return (2 * sh['r'], sh['h'], 2 * sh['r'])
    if k == 'ring':
        return (2 * sh['Ro'], sh['h'], 2 * sh['Ro'])
    if k == 'box':
        return tuple(sh['size'])
    if k == 'tube':
        return (sh['L'], 2 * sh['r'], 2 * sh['r'])
    if k == 'ringtube':
        return (2 * (sh['R'] + sh['r']), 2 * sh['r'], 2 * (sh['R'] + sh['r']))
    if k == 'helix':
        return (2 * (sh['R'] + sh['wire']), sh['L'], 2 * (sh['R'] + sh['wire']))
    raise ValueError(k)


def _pack(dims, W, D, gap=0.003):
    """Полочная упаковка: слои по высоте (от высоких к низким), внутри слоя — ряды по W вдоль первой оси и
    строки до глубины D. Габариты не пересекаются. Возвращает минимальные углы (x, y, z) каждой детали."""
    order = sorted(range(len(dims)), key=lambda k: -dims[k][1])
    out = [None] * len(dims)
    y, i, n = 0.0, 0, len(order)
    while i < n:
        h = dims[order[i]][1]
        z = 0.0
        while i < n and z <= D:
            x, row_d = 0.0, 0.0
            while i < n:
                k = order[i]
                dx, dy, dz = dims[k]
                if x > 0 and x + dx > W:
                    break
                out[k] = (x, y, z)
                x += dx + gap
                row_d = max(row_d, dz)
                i += 1
            z += row_d + gap
        y += h + gap
    return out


def _emit(coll, fig, pn, name, sh, center, frame, Mats):
    """Одна деталь каталога: центр — в координатах рамы frame; имя «метка@номер@рисунок»."""
    HW._fig(fig)
    tag = sh['tag']
    label = pn if pn else '(без номера) ' + name
    mat = Mats[sh['mat']]
    cw = frame.w(center)
    rot = frame.rot
    k = sh['k']
    if k == 'cyl':
        o = cyl(coll, tag, sh['r'], sh['h'], cw, mat, axis='y', seg=16, bevel=0.0, rot=rot)
    elif k == 'hex':
        o = cyl(coll, tag, sh['r'], sh['h'], cw, mat, axis='y', seg=6, bevel=0.0, rot=rot)
    elif k == 'box':
        o = box(coll, tag, sh['size'], cw, mat, rot=rot, bevel=0.0015)
    elif k == 'ring':
        o = _annulus(coll, tag, cw, rot, sh['Ro'], sh['Ri'], sh['h'], mat)
    elif k == 'ringtube':
        pts = [frame.w((center[0] + sh['R'] * math.cos(2 * math.pi * t / 16), center[1],
                        center[2] + sh['R'] * math.sin(2 * math.pi * t / 16))) for t in range(17)]
        o = tube(coll, tag, pts, sh['r'], mat, seg=6)
    elif k == 'helix':
        pts = []
        for t in range(sh['turns'] * 12 + 1):
            a = 2 * math.pi * t / 12
            yy = center[1] - sh['L'] / 2 + sh['L'] * t / (sh['turns'] * 12)
            pts.append(frame.w((center[0] + sh['R'] * math.cos(a), yy, center[2] + sh['R'] * math.sin(a))))
        o = tube(coll, tag, pts, sh['wire'], mat, seg=6)
    elif k == 'tube':
        e1 = frame.w((center[0] - sh['L'] / 2, center[1], center[2]))
        e2 = frame.w((center[0] + sh['L'] / 2, center[1], center[2]))
        o = tube(coll, tag, [e1, e2], sh['r'], mat, seg=6)
    else:
        raise ValueError(k)
    rho = RHO_RB if sh['mat'] in RUBBER_MATS else RHO_ST
    HW._mark(o, tag, label, _vol(o) * rho)
    o['purpose'] = sh['purpose']
    return o


def _path(coll, fig, pn, name, sh, pts_frame, frame, Mats):
    """Трубка по трассе: точки — в координатах рамы frame (гнутая труба)."""
    HW._fig(fig)
    label = pn if pn else '(без номера) ' + name
    mat = Mats[sh['mat']]
    o = tube(coll, sh['tag'], [frame.w(p) for p in pts_frame], sh['r'], mat, seg=6)
    rho = RHO_RB if sh['mat'] in RUBBER_MATS else RHO_ST
    HW._mark(o, sh['tag'], label, _vol(o) * rho)
    o['purpose'] = sh['purpose']
    return o


ROWS = {
    'A4010-001001A': [
        ('ND094110-0230', 'Housing Assembly', 1),
        ('ND094086-0090', 'O-ring', 4),
        ('ND094140-0040', 'Valve Assembly', 4),
        ('ND094086-0100', 'O-ring', 4),
        ('ND949013-5880', 'Washer', 4),
        ('ND92156-08081', 'Nut', 4),
        ('ND094162-0031', 'Seat, Spring', 2),
        ('ND094164-0030', 'Spring', 2),
        ('ND094165-0031', 'Seat, Spring', 2),
        ('ND094170-0110', 'Tappet Assembly', 2),
        ('ND094191-0590', 'Camshaft', 1),
        ('ND949101-0250', 'Bearing, Roller', 2),
        ('ND094104-0160', 'Cover', 1),
        ('ND949150-3200', 'Seal, Oil', 1),
        ('ND094086-0150', 'O-ring', 1),
        ('ND094092-0010', 'Washer', 4),
        ('ND949044-3320', 'Bolt', 4),
        ('ND094086-0160', 'O-ring', 1),
        ('ND094086-0170', 'O-ring', 1),
        ('ND949140-6310', 'O-ring', 1),
        ('ND90200-06081', 'Washer', 1),
        ('ND90107-06161', 'Bolt', 1),
        ('ND090310-0500', 'Valve Assembly', 1),
        ('ND090222-0070', 'Washer', 5),
        ('ND949180-0310', 'Screw', 1),
        ('ND090222-0120', 'Washer', 2),
        ('ND949180-0060', 'Screw', 1),
        ('ND949018-0350', 'Washer', 1),
        ('ND090317-0480', 'Plug', 1),
        ('ND090207-0100', 'Ring', 1),
        ('ND090244-0010', 'Screw', 1),
        ('ND949010-3020', 'Washer', 1),
        ('ND094086-0210', 'O-ring', 1),
    ],
    'A4010-001002': [
        ('6219-71-1111', 'Pump, Supply', 1),
        ('ND094210-0090', 'Housing Assembly', 1),
        ('ND094231-0060', 'Case', 1),
        ('ND094230-0080', 'Pump Subassembly', 1),
        ('ND094241-0040', 'Plate', 1),
        ('ND094244-0040', 'Plate', 1),
        ('ND094251-0050', 'Cover', 1),
        ('ND094082-0040', 'Screw', 4),
        ('ND094086-0200', 'O-ring', 1),
        ('ND094087-0050', 'Seal, Oil', 1),
        ('ND094205-0060', 'Key', 1),
        ('ND092124-0010', 'Spring,Check Valve', 2),
        ('ND092121-0011', 'Valve,Check', 2),
        ('ND092126-0010', 'Plug,Chamber', 2),
        ('ND092125-0010', 'Gasket', 2),
        ('ND090317-0060', 'Plug', 2),
        ('ND949018-1500', 'Washer,T=1.0mm', 2),
        ('ND949044-3320', 'Bolt', 4),
        ('ND090222-0070', 'Washer', 6),
        ('ND090310-0490', 'Valve,Overflow', 1),
        ('ND092220-0040', 'Filter', 1),
        ('ND092223-0042', 'Screw', 1),
        ('ND949044-3320', 'Bolt', 1),
        ('ND096449-0070', 'Bolt,Socket', 4),
    ],
    'A4010-001003': [
        ('04010-00519', 'Key', 1),
        ('6219-71-3140', 'Coupling', 1),
        ('6219-71-3150', 'Nut', 1),
    ],
    'A4010-001004A': [
        ('ND094110-0270', 'Housing Assembly', 1),
        ('ND094086-0090', 'O-ring', 4),
        ('ND094140-0040', 'Valve Assembly', 4),
        ('ND094086-0100', 'O-ring', 4),
        ('ND949013-5880', 'Washer', 4),
        ('ND92156-08081', 'Nut', 4),
        ('ND094162-0031', 'Seat, Spring', 2),
        ('ND094164-0030', 'Spring', 2),
        ('ND094165-0031', 'Seat, Spring', 2),
        ('ND094170-0110', 'Tappet Assembly', 2),
        ('ND094191-0571', 'Camshaft', 1),
        ('ND949101-0250', 'Bearing, Roller', 2),
        ('ND094104-0160', 'Cover', 1),
        ('ND949150-3200', 'Seal, Oil', 1),
        ('ND094086-0150', 'O-ring', 1),
        ('ND094092-0010', 'Washer', 4),
        ('ND949044-3320', 'Bolt', 4),
        ('ND094086-0160', 'O-ring', 1),
        ('ND094086-0170', 'O-ring', 1),
        ('ND949140-6310', 'O-ring', 1),
        ('ND90200-06081', 'Washer', 1),
        ('ND90107-06161', 'Bolt', 1),
        ('ND090310-0500', 'Valve Assembly', 1),
        ('ND090222-0070', 'Washer', 5),
        ('ND949180-0310', 'Screw', 1),
        ('ND090222-0120', 'Washer', 2),
        ('ND949180-0060', 'Screw', 1),
        ('ND949018-0350', 'Washer', 1),
        ('ND090317-0480', 'Plug', 1),
        ('ND090207-0100', 'Ring', 1),
        ('ND090244-0010', 'Screw', 1),
        ('ND949010-3020', 'Washer', 1),
        ('ND094086-0210', 'O-ring', 1),
    ],
    'A4010-001005': [
        ('6219-71-1121', 'Pump, Supply', 1),
        ('ND094210-0090', 'Housing Assembly', 1),
        ('ND094231-0060', 'Case', 1),
        ('ND094230-0080', 'Pump Subassembly', 1),
        ('ND094241-0040', 'Plate', 1),
        ('ND094244-0040', 'Plate', 1),
        ('ND094251-0050', 'Cover', 1),
        ('ND094082-0040', 'Screw', 4),
        ('ND094086-0200', 'O-ring', 1),
        ('ND094087-0050', 'Seal, Oil', 1),
        ('ND094205-0060', 'Key', 1),
        ('ND092124-0010', 'Spring,Check Valve', 2),
        ('ND092121-0011', 'Valve,Check', 2),
        ('ND092126-0010', 'Plug,Chamber', 2),
        ('ND092125-0010', 'Gasket', 2),
        ('ND090317-0060', 'Plug', 2),
        ('ND949018-1500', 'Washer,T=1.0mm', 2),
        ('ND949044-3320', 'Bolt', 4),
        ('ND090222-0070', 'Washer', 6),
        ('ND090310-0490', 'Valve,Overflow', 1),
        ('ND092220-0040', 'Filter', 1),
        ('ND092223-0042', 'Screw', 1),
        ('ND949044-3320', 'Bolt', 1),
        ('ND096449-0070', 'Bolt,Socket', 4),
    ],
    'A4010-001006': [
        ('04010-00519', 'Key', 1),
        ('6219-71-3140', 'Coupling', 1),
        ('6219-71-3150', 'Nut', 1),
        ('6217-71-5910', 'Tube', 2),
        ('01010-81035', 'Bolt', 6),
        ('01643-31032', 'Washer', 6),
        ('6934-72-3980', 'Bolt', 2),
        ('6151-71-2980', 'Spacer', 2),
        ('6217-71-5251', 'Bolt', 4),
    ],
    'A4010-001007': [
        ('ND095400-0310', 'Limiter Assembly, Fuel Flow', 6),
        ('ND095420-0150', 'Limiter Assembly, Fuel Pressure', 1),
        ('ND499000-6160', 'Sensor Assembly, Pressure', 1),
        ('ND095444-0020', 'Ring', 1),
        ('ND095438-0090', 'Bolt, Joint', 1),
        ('ND949010-2530', 'Gasket', 2),
    ],
    'A4010-001008': [
        ('ND095400-0310', 'Limiter Assembly, Fuel Flow', 6),
        ('ND095420-0150', 'Limiter Assembly, Fuel Pressure', 1),
        ('ND499000-6160', 'Sensor Assembly, Pressure', 1),
        ('ND095444-0020', 'Ring', 1),
        ('ND095438-0090', 'Bolt, Joint', 1),
        ('ND949010-2530', 'Gasket', 2),
    ],
    'A4010-001009': [
        ('6219-71-4410', 'Bracket', 1),
        ('01435-01070', 'Bolt', 4),
    ],
    'A4040-003001': [
        ('6219-71-5570', 'Tube,Fuel Return L.H.', 1),
        ('6934-72-5661', 'Clamp', 2),
        ('6934-72-5660', 'Clamp', 2),
        ('01010-81045', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6219-71-5190', 'Bracket', 1),
        ('01010-81025', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('07206-31014', 'Bolt, Joint', 1),
        ('07005-01412', 'Seal, Washer', 2),
        ('6219-71-5640', 'Tube,Fuel Return R.H', 1),
        ('6219-71-4190', 'Bracket', 1),
        ('6934-72-5661', 'Clamp', 2),
        ('6934-72-5660', 'Clamp', 2),
        ('01010-81045', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('07206-31014', 'Bolt, Joint', 1),
        ('07005-01412', 'Seal, Washer', 2),
        ('6219-71-4380', 'Bracket', 1),
        ('6219-71-4390', 'Bracket', 1),
        ('01435-01030', 'Bolt', 2),
        ('01435-01025', 'Bolt', 2),
        ('01584-01008', 'Nut', 2),
        ('01435-01220', 'Bolt', 2),
        ('6219-71-4480', 'Bracket', 1),
        ('6219-71-4491', 'Bracket', 1),
        ('01435-01025', 'Bolt', 2),
        ('01435-01030', 'Bolt', 2),
        ('01584-01008', 'Nut', 2),
        ('01435-01220', 'Bolt', 2),
    ],
    'A4050-002001': [
        ('6219-71-4111', 'Tube,Injection, No.1, R.H.,Injection, No.1, R.H.', 1),
        ('6219-71-4121', 'Tube,Injection, No.2, R.H.,Injection No.2 R.H.', 1),
        ('6219-71-4131', 'Tube,Injection, No.3, R.H.,Injection No.3 R.H.', 1),
        ('6219-71-4141', 'Tube,Injection, No.4, R.H.,Injection No.4 R.H.', 1),
        ('6219-71-4151', 'Tube,Injection, No.5, R.H.,Injection No.5 R.H.', 1),
        ('6219-71-4161', 'Tube,Injection, No.6, R.H.,Injection No.6 R.H.', 1),
        ('6219-71-4211', 'Tube,Injection, No.1, L.H.,Injection, No.1, L.H', 1),
        ('6219-71-4221', 'Tube,Injection, No.2, L.H.,Injection No.2 L.H.', 1),
        ('6219-71-4231', 'Tube,Injection, No.3, L.H.,Injection No.3 L.H.', 1),
        ('6219-71-4241', 'Tube,Injection, No.4, L.H.,Injection No.4 L.H.', 1),
        ('6219-71-4251', 'Tube,Injection, No.5, L.H.,Injection No.5 L.H.', 1),
        ('6219-71-4261', 'Tube,Injection, No.6, L.H.,Injection No.6 L.H.', 1),
        ('07000-E2015', 'O-ring', 12),
    ],
    'A4050-002002': [
        ('6219-71-5410', 'Bracket', 5),
        ('6219-71-5480', 'Bracket', 1),
        ('01435-00820', 'Bolt, Flanged', 13),
        ('6219-71-8710', 'Bracket', 1),
        ('01010-81025', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6261-71-6670', 'Clamp', 24),
        ('01435-00630', 'Bolt', 12),
        ('6219-71-5420', 'Bracket', 10),
        ('6219-71-5160', 'Bracket', 10),
        ('01435-00820', 'Bolt, Flanged', 20),
        ('6219-71-5451', 'Bracket', 1),
        ('6219-71-5330', 'Bracket', 2),
        ('6219-71-8130', 'Bracket', 1),
        ('6219-71-5430', 'Bracket', 2),
        ('01010-81025', 'Bolt', 4),
        ('01643-31032', 'Washer', 4),
        ('01010-81030', 'Bolt', 2),
        ('01643-31032', 'Washer', 2),
        ('6217-71-6640', 'Clamp', 3),
        ('6217-71-6650', 'Clamp', 5),
        ('01435-00630', 'Bolt', 15),
        ('6217-71-6670', 'Clamp', 12),
        ('6217-71-6660', 'Clamp', 10),
        ('6219-71-4590', 'Bracket', 1),
        ('6219-71-4360', 'Bracket', 1),
        ('01010-80825', 'Bolt', 4),
        ('6130-12-1961', 'Spacer', 4),
        ('6217-71-5261', 'Clamp', 2),
        ('6217-71-5761', 'Clamp', 2),
        ('01435-00635', 'Bolt', 14),
    ],
    'A4050-002003': [
        ('6217-71-9780', 'Cap', 4),
        ('6217-71-9770', 'Cap', 12),
        ('6217-71-9791', 'Cover', 16),
        ('6156-71-9730', 'Clip', 4),
        ('6754-71-5750', 'Clip', 20),
    ],
    'A4050-002004': [
        ('6219-71-5141', 'Tube,Supply, L.H.', 2),
        ('6219-71-5121', 'Tube,Supply R.H', 2),
        ('6219-71-4550', 'Bracket', 1),
        ('01010-81030', 'Bolt', 2),
        ('01643-31032', 'Washer', 2),
        ('6219-71-4470', 'Bracket', 1),
        ('01010-81030', 'Bolt', 2),
        ('01643-31032', 'Washer', 2),
        ('6219-71-4350', 'Bracket', 1),
        ('01010-81025', 'Bolt', 2),
        ('01643-31032', 'Washer', 2),
        ('6219-71-4340', 'Bracket', 1),
        ('01010-81025', 'Bolt', 2),
        ('01643-31032', 'Washer', 2),
        ('6215-71-4921', 'Bolt', 1),
        ('01584-01008', 'Nut', 2),
        ('01643-31032', 'Washer', 2),
        ('6219-71-5490', 'Bracket', 1),
        ('01010-81025', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6219-71-5350', 'Bracket', 1),
        ('01010-81025', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6217-71-5281', 'Bracket', 1),
        ('01435-01025', 'Bolt', 1),
        ('01584-01008', 'Nut', 1),
        ('6217-71-5171', 'Clamp', 2),
        ('6217-71-5211', 'Clamp', 2),
        ('01435-00640', 'Bolt', 4),
        ('01643-30823', 'Washer', 4),
        ('6217-71-6640', 'Clamp', 1),
        ('6217-71-6650', 'Clamp', 1),
        ('01435-00630', 'Bolt', 1),
        ('6166-85-6721', 'Clamp', 2),
        ('01435-00840', 'Bolt', 1),
        ('6217-71-5211', 'Clamp', 4),
        ('01435-00630', 'Bolt', 4),
    ],
    'A4060-001001': [
        ('6219-71-5820', 'Tube', 1),
        ('6219-71-5830', 'Tube', 1),
        ('6219-71-5810', 'Tube', 1),
        ('6934-72-7190', 'Bolt, Joint', 4),
        ('07005-01012', 'Seal, Washer', 8),
        ('6212-65-8860', 'Adapter', 2),
        ('6215-81-9720', 'O-ring', 2),
        ('6219-71-4530', 'Bracket', 1),
        ('01435-01030', 'Bolt', 1),
        ('01584-01008', 'Nut', 1),
        ('6219-71-5360', 'Bracket', 1),
        ('01435-01020', 'Bolt', 1),
        ('6934-72-5661', 'Clamp', 2),
        ('6934-72-5660', 'Clamp', 2),
        ('01435-01040', 'Bolt', 1),
        ('6217-71-6670', 'Clamp', 2),
        ('01435-00635', 'Bolt', 1),
    ],
    'A4080-001001': [
        ('', 'Housing', 1),
        ('6210-21-1790', 'Bushing', 2),
        ('6553-71-3720', 'Shaft', 1),
        ('6215-81-9510', 'Plug', 2),
        ('6215-81-9710', 'O-ring', 2),
        ('6265-71-3310', 'Gear,Injection Drive', 1),
        ('6266-71-3120', 'Shaft', 1),
        ('6265-71-3120', 'Shaft', 1),
        ('6266-71-3130', 'Coupling', 1),
        ('6219-71-3130', 'Coupling', 1),
        ('6219-71-3140', 'Coupling', 1),
        ('6219-71-3150', 'Nut', 1),
        ('205-25-71270', 'Washer', 1),
        ('6265-71-9580', 'Nut', 1),
        ('6219-71-3160', 'Plate', 1),
        ('01252-60820', 'Bolt, Hexagon Socket Head', 3),
        ('01252-30820', 'Bolt, Hexagon Socket Head', 3),
        ('6215-71-3170', 'Washer', 3),
        ('07000-72100', 'O-ring', 1),
        ('07000-72020', 'O-ring', 2),
        ('01010-81230', 'Bolt', 4),
        ('04065-05520', 'Ring, Snap', 2),
        ('04010-00519', 'Key', 1),
        ('04010-00519', 'Key', 2),
        ('6219-71-3170', 'Bolt', 1),
        ('07005-00612', 'Seal, Washer', 1),
        ('', 'Housing', 1),
        ('6210-21-1790', 'Bushing', 2),
        ('6553-71-3720', 'Shaft', 1),
        ('6215-81-9510', 'Plug', 1),
        ('6215-81-9710', 'O-ring', 1),
        ('6265-71-3320', 'Gear', 1),
        ('6265-71-3220', 'Shaft', 1),
        ('205-25-71270', 'Washer', 1),
        ('6265-71-9580', 'Nut', 1),
        ('6219-71-3160', 'Plate', 1),
        ('01252-60820', 'Bolt, Hexagon Socket Head', 3),
        ('01252-30820', 'Bolt, Hexagon Socket Head', 3),
        ('6215-71-3170', 'Washer', 3),
        ('04010-00519', 'Key', 1),
        ('04065-05520', 'Ring, Snap', 1),
        ('01010-81035', 'Bolt', 4),
        ('01643-31032', 'Washer', 4),
        ('6219-71-3170', 'Bolt', 1),
        ('07005-00612', 'Seal, Washer', 1),
        ('6219-71-3280', 'O-ring', 1),
        ('6266-71-3230', 'Coupling', 1),
        ('6219-71-3230', 'Coupling', 1),
    ],
    'A4110-007001': [
        ('6219-71-5580', 'Joint', 1),
        ('02781-00516', 'Union', 1),
        ('07002-62034', 'O-ring', 1),
        ('02781-00420', 'Union', 2),
        ('07002-61823', 'O-ring', 2),
        ('178-03-11610', 'Collar', 3),
        ('01011-81070', 'Bolt', 1),
        ('01011-81065', 'Bolt', 2),
        ('01643-31032', 'Washer', 3),
        ('6219-71-5620', 'Tube', 1),
        ('6934-52-6811', 'Clamp', 2),
        ('01010-81040', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6219-71-5590', 'Tube', 1),
        ('6219-71-5610', 'Tube', 1),
        ('6166-75-6821', 'Clamp', 2),
        ('01010-80845', 'Bolt', 1),
        ('01643-30823', 'Washer', 1),
        ('6219-71-5170', 'Bracket', 1),
        ('01010-81020', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('07206-31014', 'Bolt, Joint', 3),
        ('07005-01412', 'Seal, Washer', 6),
        ('6151-51-8490', 'Spacer', 1),
        ('02781-0031D', 'Union', 1),
        ('07002-61423', 'O-ring', 1),
        ('02781-00422', 'Union', 1),
        ('07002-62034', 'O-ring', 1),
        ('6219-71-5561', 'Hose', 1),
        ('02896-61012', 'O-ring', 1),
    ],
    'A4110-007002': [
        ('6219-71-5510', 'Joint', 1),
        ('6219-71-8160', 'Joint', 1),
        ('02781-00420', 'Union', 2),
        ('07002-61823', 'O-ring', 2),
        ('6219-71-5520', 'Bracket', 1),
        ('6151-51-8490', 'Spacer', 2),
        ('01010-81040', 'Bolt', 3),
        ('01643-31032', 'Washer', 3),
        ('01010-81025', 'Bolt', 3),
        ('01643-31032', 'Washer', 3),
        ('6219-71-5550', 'Tube', 1),
        ('01011-81010', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6221-81-6940', 'Spacer', 1),
        ('6219-71-5530', 'Tube', 1),
        ('6219-71-5540', 'Tube', 1),
        ('01584-00806', 'Nut', 1),
        ('01010-80845', 'Bolt', 1),
        ('01643-30823', 'Washer', 1),
        ('6219-71-5690', 'Bracket', 1),
        ('6166-75-6821', 'Clamp', 2),
        ('07206-31014', 'Bolt, Joint', 3),
        ('07005-01412', 'Seal, Washer', 6),
        ('6151-51-8490', 'Spacer', 1),
        ('02781-0031D', 'Union', 1),
        ('07002-61423', 'O-ring', 1),
        ('01010-81035', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('6934-52-6811', 'Clamp', 2),
        ('6219-71-5851', 'Bracket', 1),
        ('01010-81020', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
    ],
    'A4210-001001': [
        ('6219-71-7110', 'Tube', 2),
        ('6934-72-7190', 'Bolt, Joint', 10),
        ('07005-01012', 'Seal, Washer', 26),
        ('6215-11-6560', 'Bolt, Joint', 2),
        ('6261-81-9280', 'Wiring Harness', 12),
        ('07000-E2018', 'O-ring', 12),
        ('6219-71-5320', 'Plate', 12),
        ('01435-00610', 'Bolt', 12),
        ('6217-71-5340', 'Clamp', 12),
        ('6217-71-1150', 'Clamp', 12),
        ('6217-71-1170', 'Spacer', 12),
        ('01435-00635', 'Bolt', 12),
        ('6217-71-1161', 'Holder', 12),
        ('6261-71-6150', 'Gasket', 12),
        ('6219-11-3100', 'Injector', 12),
        ('01437-01070', 'Bolt', 12),
        ('6219-71-1150', 'O-ring', 24),
        ('6219-71-1160', 'O-ring', 12),
        ('6217-71-1140', 'Washer', 12),
    ],
    'A4230-002001': [
        ('6219-71-8730', 'Tube', 1),
        ('07206-30812', 'Bolt, Joint', 1),
        ('07005-01212', 'Seal, Washer', 2),
        ('6216-11-8220', 'Gasket', 1),
        ('6219-71-8751', 'Block', 1),
        ('01010-81045', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('01010-81030', 'Bolt', 3),
        ('01643-31032', 'Washer', 3),
        ('6156-71-5370', 'Joint', 1),
        ('07206-31014', 'Bolt, Joint', 1),
        ('07005-01412', 'Seal, Washer', 2),
        ('6261-81-6901', 'Sensor, Temperature', 1),
        ('6216-84-9740', 'O-ring', 1),
        ('6219-71-6520', 'Tube', 1),
        ('07206-30812', 'Bolt, Joint', 1),
        ('07005-01212', 'Seal, Washer', 2),
        ('6216-11-8220', 'Gasket', 1),
        ('6219-71-8740', 'Block', 1),
        ('01010-81045', 'Bolt', 1),
        ('01643-31032', 'Washer', 1),
        ('01010-81030', 'Bolt', 3),
        ('01643-31032', 'Washer', 3),
        ('6156-71-5370', 'Joint', 1),
        ('07206-31014', 'Bolt, Joint', 1),
        ('07005-01412', 'Seal, Washer', 2),
        ('6261-81-6901', 'Sensor, Temperature', 1),
        ('6216-84-9740', 'O-ring', 1),
    ],
}


# группы: 'PUMP_L', 'PUMP_R' (насосы с фитингами), 'DRIVE' (привод), 'RET' (обратка), 'RAIL_L', 'RAIL_R' (банки)
PUMP_SIDE = {"A4010-001001A": -1, "A4010-001002": -1, "A4010-001003": -1,
             "A4010-001004A": 1, "A4010-001005": 1, "A4010-001006": 1}
RAIL_SIDE = {"A4010-001007": -1, "A4010-001009": -1, "A4010-001008": 1,
             "A4110-007001": 1, "A4110-007002": -1}
PACK_BOX = {
    'PUMP_L': (WF, (-1.25, 0.05, -0.57), 0.36, 0.35),
    'PUMP_R': (WF, (-1.25, 0.05, 0.22), 0.36, 0.35),
    'DRIVE': (WF, (-1.25, -0.25, -0.25), 0.36, 0.50),
    'RET': (WF, (1.05, 0.20, -0.25), 0.36, 0.50),
    'RAIL_L': ('BF', -1, (-0.62, 0.28, 0.25), 1.24, 0.60),
    'RAIL_R': ('BF', 1, (-0.62, 0.28, 0.25), 1.24, 0.60),
}


def build_fuel(coll, M):
    Mats = {"steel": M["steel"], "rubber": M["rubber"], "pipe": M["steel_light"], "hose": M["hose"]}
    groups = {}
    slot_stack = {}           # (s, i) -> [(fig, pn, name, sh)] — стопка над форсункой
    slot_inj = {}             # (s, i) -> (fig, pn, name, sh) корпус форсунки
    slot_harness = {}
    slot_limiter = {}         # (s, i) -> sh ограничителя на рампе
    inj_tubes = {}            # (s, i) -> (fig, pn, name, sh) трубка рампа — форсунка
    alt = [0]

    def side_alt():
        alt[0] += 1
        return -1 if alt[0] % 2 == 1 else 1

    def slot_of(k):
        return (1, k) if k < NHEAD else (-1, k - NHEAD)

    for fig, rows in ROWS.items():
        for pn, name, q in rows:
            nl = name.lower()
            for k in range(q):
                sh = shape_of(name, pn)
                if fig == "A4210-001001":
                    if nl.startswith('injector'):
                        s, i = slot_of(k)
                        slot_inj[(s, i)] = (fig, pn, name, sh)
                        continue
                    if 'harness' in nl and q == 12:
                        s, i = slot_of(k)
                        slot_harness[(s, i)] = (fig, pn, name, sh)
                        continue
                    if q == 12 or q == 24:
                        s, i = slot_of(k if q == 12 else k // 2)
                        slot_stack.setdefault((s, i), []).append((fig, pn, name, sh))
                        continue
                    groups.setdefault('RAIL_%s' % ('R' if side_alt() > 0 else 'L'), []).append((fig, pn, name, sh))
                    continue
                if fig == "A4050-002001":
                    if 'tube,injection' in nl:
                        m = re.search(r'No\.(\d)', name)
                        side = 1 if 'R.H' in name else -1
                        inj_tubes[(side, int(m.group(1)) - 1)] = (fig, pn, name, sh)
                    else:  # O-ring 07000-E2015 — по одному на трубку
                        s, i = slot_of(k)
                        slot_stack.setdefault((s, i), []).append((fig, pn, name, sh))
                    continue
                if fig in ("A4010-001007", "A4010-001008") and nl.startswith('limiter') and q == 6:
                    s = RAIL_SIDE[fig]
                    slot_limiter[(s, k)] = (fig, pn, name, sh)
                    continue
                if fig in PUMP_SIDE:
                    key = 'PUMP_L' if PUMP_SIDE[fig] < 0 else 'PUMP_R'
                elif fig in RAIL_SIDE:
                    key = 'RAIL_L' if RAIL_SIDE[fig] < 0 else 'RAIL_R'
                elif fig == "A4080-001001":
                    key = 'DRIVE'
                elif fig == "A4230-002001":
                    key = 'RET'
                elif fig == "A4110-007001" or fig == "A4110-007002":
                    key = 'RAIL_L' if RAIL_SIDE[fig] < 0 else 'RAIL_R'
                else:  # A4040-003001, A4050-002004, A4050-002002/003, A4060-001001: по признаку L.H./R.H. или поровну
                    if 'L.H' in name:
                        sd = -1
                    elif 'R.H' in name:
                        sd = 1
                    else:
                        sd = side_alt()
                    if fig == "A4040-003001" or fig == "A4050-002004":
                        key = 'PUMP_L' if sd < 0 else 'PUMP_R'
                    else:
                        key = 'RAIL_L' if sd < 0 else 'RAIL_R'
                groups.setdefault(key, []).append((fig, pn, name, sh))

    # ---- слоты: форсунки, стопки, трубки рампа — форсунка, жгуты, ограничители
    for (s, i), item in sorted(slot_inj.items()):
        fr = BF(s)
        xi = _x_of(i)
        fig, pn, name, sh = item
        _emit(coll, fig, pn, name, sh, (xi, INJ_TOP / 2.0, 0.0), fr, Mats)
        y = STACK0
        for fig2, pn2, name2, sh2 in slot_stack.get((s, i), []):
            cy = y + dims_of(sh2)[1] / 2.0
            _emit(coll, fig2, pn2, name2, sh2, (xi, cy, 0.0), fr, Mats)
            y = cy + dims_of(sh2)[1] / 2.0 + 0.002
        if (s, i) in slot_harness:
            f2, p2, n2, sh2 = slot_harness[(s, i)]
            _path(coll, f2, p2, n2, sh2, [(xi, 0.40, 0.03), (xi, 0.46, 0.08), (xi, 0.52, 0.12)], fr, Mats)
    for (s, i), item in sorted(inj_tubes.items()):
        fr = BF(s)
        xi = _x_of(i)
        fig, pn, name, sh = item
        _path(coll, fig, pn, name, sh, [(xi, RAIL_LY, RAIL_PZ + RAIL_R + 0.0035 + 0.0005), (xi, 0.40, 0.20), (xi, 0.44, 0.10), (xi, 0.36, INJ_R + 0.0035 + 0.0005)], fr, Mats)
    for (s, k), item in sorted(slot_limiter.items()):
        fr = BF(s)
        fig, pn, name, sh = item
        _emit(coll, fig, pn, name, sh, (_x_of(k), RAIL_LY + 0.03 + 0.015, RAIL_PZ), fr, Mats)

    # ---- рампа (неименованная геометрия) и зоны упаковки
    for s in (-1, 1):
        fr = BF(s)
        HW._fig("A4010-001007" if s < 0 else "A4010-001008")
        rail = cyl(coll, "common_rail", RAIL_R, RAIL_LEN, fr.w((0.0, RAIL_LY, RAIL_PZ)), Mats["steel"],
                   axis='x', seg=16, bevel=0.0, rot=fr.rot)
        rail["purpose"] = "рампа Common Rail: общий аккумулятор топлива под высоким давлением (геометрия без номера)"
        rail["mass"] = float(_vol(rail) * RHO_ST)     # вес — объём × сталь (ОЦЕНКА); без номера — вне ведомости каталога

    for key, items in groups.items():
        spec = PACK_BOX[key]
        if spec[0] is WF:
            fr, org, W, D = WF, spec[1], spec[2], spec[3]
        else:
            fr, org, W, D = BF(spec[1]), spec[2], spec[3], spec[4]
        shapes = [it[3] for it in items]
        dims = [dims_of(sh) for sh in shapes]
        pos = _pack(dims, W, D)
        for (fig, pn, name, sh), p, dm in zip(items, pos, dims):
            c = (org[0] + p[0] + dm[0] / 2.0, org[1] + p[1] + dm[1] / 2.0, org[2] + p[2] + dm[2] / 2.0)
            _emit(coll, fig, pn, name, sh, c, fr, Mats)

    return coll
