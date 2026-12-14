"""Централизованная система смазки (ЦСС, Auto-greasing) HD785-7 — узел greasing.

Запуск (сборка одна за раз; соседние детали для проверки пересечений — из GLB шасси, см. greasing/run.py):
  PYTHONPATH=... python3 tools/blender/hd785_greasing.py -- <папка_вывода>
Выход: greasing.glb и greasing.glb.parts.json (ведомость для tools/hd785_catalog/check_node.py).

Состав — по каталогу: каждая конечная позиция рисунка (сборки-родители — не детали) — отдельный объект
«метка@номер@рисунок», количество объектов = количество по каталогу. Рисунки (позиции / объекты):
  L3100-086009 (насос 1/2, рисунок 645): 39 / 80; L3100-086010 (насос 2/2, рисунок 647): 48 / 83;
  L3100-086011 (приборы у бака и крепление на площадке, рисунок 648): 27 / 96; J3710-002001 (трубопроводы смазки
  с автосмазкой, рисунок 520): 14 / 52; F3500-011021B (смазка заднего моста, рисунок 318): 11 / 28; J3630-009003
  (смазка рулевой тяги, рисунок 516): 24 / 71; K0200-318060 (контроллер автосмазки в кабине, рисунок 584): 23 / 65.
  Итого 186 позиций, 475 объектов, масса ≈ 55 кг (объём × плотность).
Смазка передней оси F4400-029009 / F4400-029022 — строится в hd785_susp_front.py (fig_lube) и здесь не дублируется.

ИСТОЧНИКИ
  [К] каталог HD785-7 (zdata.json): состав, номера, количества, сноски; рисунки 645, 647, 648, 520, 318, 516, 584.
  [М] Shop Manual HD785-7, SRU05914-00, раздел 10 «Система централизованной смазки»: нагнетатель — бак с 27 кг
      консистентной смазки NLGI 2, двигатель 24 В, 0,37 кВт, 260 см³/мин, давление 0…34,5 МПа, −40…65 °C;
      форсунки-коллекторы на трёх сторонах машины (справа, слева, сзади), порция 0,25…1,31 см³; контроллер 24 В
      (21…30 В), ток 100 мА, кнопка ручного включения, реле времени. Схема линий: R1…R16, L1…L20 (длины в мм).
  [Г] геометрия hd785.py: кабина x 1,14…2,71, z 2,165…4,36, пол кабины y = 3,295 (DECK + 0,07); площадка —
      настил (верх y = 3,245), перила y 3,70 / 4,20, x −2,75…3,18, z 1,87…4,48; рама x = ±0,78 (толщина 0,22);
      передние цилиндры x = ±1,2, z = 2,85; передняя балка y 1,3…1,7, z 2,6…3,1; рулевая тяга y 1,25, z 2,40, r 0,06;
      задние цилиндры x = ±0,6, z = −2,72 (проушины y = 0,98 и 1,95); мост (0; 1,345; −2,10), кожух r 0,42.
  [Ф] фото заказчика (docs/reference/hd785_site): белая ёмкость на площадке у кабины (4_right_IMG_1619.jpg) — это
      бак ЦСС; насос с двигателем — на крышке бака. Размеры бака по фото — ОЦЕНКА (Ø 0,27 м, высота 0,56 м:
      объём ≈ 32 л, что соответствует 27 кг смазки при плотности около 0,9 кг/л).
  [Ст] стандарты крепежа и шайб (ISO 4017, ISO 4032, DIN 125, DIN 127) — размеры по номерам Komatsu: последние
      5 цифр номера (тип, диаметр, длина): 01010-81020 — болт М10×20; 01580-11008 — гайка М10×8; 01643-31032 — шайба
      М10 (DIN 125). Номера с префиксом LI (Lincoln) не расшифрованы — ОЦЕНКА (М8×16, шайбы М8).

ОЦЕНКИ (в источниках размера нет; в коде помечено «ОЦЕНКА»):
  — размеры колец, фитингов, клипс, демпферов, прокладок, масленок, штуцеров, корпуса контроллера и реле;
  — внутренность насоса (шестерни, валы, подшипники, крышки) — видна только в разрезе, размеры ОЦЕНКА;
  — трассы трубок и шлангов по раме, мосту и рулевой тяге — по рисункам каталога; точки присоединения привязаны
    к узлам соседей (см. ROUTE); точное место трасс — ОЦЕНКА;
  — расположение мелких позиций (крепёж, клипсы, колена) — по зонам у своего узла; поштучно по рисункам не сверено;
  — контроллер в кабине: место по рисунку 584 (рамка у заднего борта кабины) — ОЦЕНКА; трасса жгута — ОЦЕНКА;
  — стержни болтов под головкой не строятся (как в модулях подвесок): их масса учтена полностью по номеру,
    геометрически моделируются головка и участок выхода из детали (0,004 м).

ВЕС (кг) = объём × плотность: металл (сталь, фитинги, трубки, крепёж) — 7850 кг/м³; резина, шланги, кольца,
прокладки, демпферы — 1150 кг/м³; корпуса из неметалла (бак, корпус контроллера, реле) — 1200 кг/м³ (указание задания).
Масса смазки в баке (27 кг) в ведомость не входит.

ВАРИАНТЫ (сноски каталога и рисунки)
  — насос: рисунки L3100-086009/086010/086011 — «Extreme Cold Area Specification (-40 deg C), For Russia»
    (название по каталогу); подтверждение по серийному номеру заказчика — НЕТ ДАННЫХ;
  — контроллер: моделируется K0200-318060 («Cab and Cab Floor Group», 561-95-84350). Остальные варианты
    (K0200-296059, -348058, -323059, -362060, -366060, -367061) отличаются номером контроллера 561-95-84351 и
    группой кабины — по фото не определяются (НЕТ ДАННЫХ, нужен серийный номер или комплектация заказчика);
  — строка «(561-07-87350) Bracket» (кронштейн вспомогательного сиденья, рисунки 815/885) — не относится к ЦСС
    (skip в greasing.json).

НАЗНАЧЕНИЕ позиций — см. PURPOSE (по названию позиции, [М] и [К]).
"""
import math
import os
import re
import sys

import bpy  # noqa: F401  (до bmesh: модуль bmesh поставляется с bpy)
import bmesh  # noqa: E402
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
from mlib import _mesh_obj, _finish, join  # noqa: E402

STEEL, RUBBER, PLASTIC = 7850.0, 1150.0, 1200.0
FIG = [""]
MAT = {}
UP = (0.0, 1.0, 0.0)


def _fig(no):
    FIG[0] = no


def _mats(M):
    MAT.update(steel=M["steel"], steel_l=M["steel_light"], zinc=M["zinc"], black=M["black"], white=M["white"],
               hose=M["hose"], rubber=M["rubber"])


# ------------------------------------------------------------------ геометрия (координаты Godot: x, y вверх, z вперёд)
def _volume(o):
    Mw = o.matrix_world
    V = [Mw @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol)


def _ortho(u):
    u = Vector(u).normalized()
    ref = Vector((1, 0, 0)) if abs(u.x) < 0.9 else Vector((0, 1, 0))
    e1 = u.cross(ref).normalized()
    e2 = u.cross(e1).normalized()
    return e1, e2


def _add(p, d, t):
    return Vector(p) + Vector(d).normalized() * t


def _solid(coll, mat, prof, p0, p1, seg=20, name="part"):
    """Тело вращения по профилю prof = [(r, t)]: t ∈ [0,1] вдоль отрезка p0→p1, r = 0 — вершина на оси.
    Замкнутый профиль даёт сплошное тело: цилиндр, кольцо, шестигранник (seg=6)."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    u = (p1 - p0).normalized()
    e1, e2 = _ortho(u)
    bm = bmesh.new()
    rings = []
    for (r, t) in prof:
        c = p0 + u * (t * L)
        if r <= 0.0:
            rings.append(bm.verts.new(B(*c)))
        else:
            vs = []
            for j in range(seg):
                a = 2 * math.pi * j / seg
                q = c + (e1 * math.cos(a) + e2 * math.sin(a)) * r
                vs.append(bm.verts.new(B(*q)))
            rings.append(vs)
    n = len(prof)
    for i in range(n):
        A, C = rings[i], rings[(i + 1) % n]
        a_ax = isinstance(A, bmesh.types.BMVert)
        c_ax = isinstance(C, bmesh.types.BMVert)
        if a_ax and c_ax:
            continue
        if a_ax:
            for j in range(seg):
                bm.faces.new((A, C[(j + 1) % seg], C[j]))
        elif c_ax:
            for j in range(seg):
                bm.faces.new((A[j], A[(j + 1) % seg], C))
        else:
            for j in range(seg):
                jn = (j + 1) % seg
                bm.faces.new((A[j], A[jn], C[jn], C[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_mesh_obj(name, bm), coll, mat, 0.0, 2, smooth_angle=35.0)


def _cyl_s(coll, mat, p0, p1, r, seg=16, name="cyl"):
    return _solid(coll, mat, [(0, 0), (r, 0), (r, 1), (0, 1)], p0, p1, seg, name)


def _ring_s(coll, mat, p0, p1, ri, ro, seg=24, name="ring"):
    return _solid(coll, mat, [(ri, 0), (ro, 0), (ro, 1), (ri, 1)], p0, p1, seg, name)


def _hex_s(coll, mat, p0, p1, af, name="hex"):
    """Шестигранник с размером «под ключ» af (м): радиус описанной окружности af/√3."""
    R = af / math.sqrt(3)
    return _solid(coll, mat, [(0, 0), (R, 0), (R, 1), (0, 1)], p0, p1, 6, name)


def _part(coll, tag, pn, pieces, rho, extra_mass=0.0):
    """Одна позиция каталога = один объект. Масса = сумма объёмов компонентов × плотность (+ полный стержень крепежа)."""
    m = sum(_volume(p) for p in pieces) * rho + extra_mass
    o = pieces[0] if len(pieces) == 1 else join(coll, "tmp", pieces)
    o.name = "%s@%s@%s" % (tag, pn, FIG[0])
    o["mass"] = float(round(m, 6))
    return o


# ------------------------------------------------------------------ размеры по номерам Komatsu [Ст]
HEX_AF = {6: 0.010, 8: 0.013, 10: 0.016, 12: 0.018, 16: 0.024}          # ISO 4017 «под ключ»
HEX_K = {6: 0.004, 8: 0.0053, 10: 0.0064, 12: 0.0075, 16: 0.010}        # высота головки ISO 4017
NUT_M = {6: 0.005, 8: 0.0065, 10: 0.008, 12: 0.010, 16: 0.013}          # ISO 4032 высота
WASH = {6: (0.0064, 0.012, 0.0016), 8: (0.0084, 0.016, 0.0016), 10: (0.0105, 0.020, 0.0020),
        12: (0.0130, 0.024, 0.0025), 16: (0.0170, 0.030, 0.0030)}       # DIN 125: ID, OD, t
LOCK = {6: (0.0062, 0.0120, 0.0018), 8: (0.0082, 0.0140, 0.0020), 10: (0.0102, 0.0170, 0.0025),
        12: (0.0122, 0.0200, 0.0030)}                                    # DIN 127 (ОЦЕНКА по размеру болта)


def _dia_len(pn):
    """Komatsu: последние 5 цифр — (диаметр 2 цифры)(длина 2 цифры). Для LI-номеров и прочих — ОЦЕНКА М8×16."""
    s = pn.split("-")[-1]
    if len(s) == 5 and s.isdigit() and int(s[1:3]) in HEX_AF:
        return int(s[1:3]), int(s[3:5]) / 1000.0
    return 8, 0.016


# ------------------------------------------------------------------ сборщики позиций (каждый возвращает (детали, плотность, доп. масса))
def b_fastener(coll, pn, head_kind, p, d):
    """Болт (шестигранная головка) или винт с внутренним шестигранником (цилиндрическая головка)."""
    dia, L = _dia_len(pn)
    k = HEX_K[dia]
    if head_kind == "socket":
        head = _cyl_s(coll, MAT["steel"], p, _add(p, d, k * 0.9), dia * 0.85 / 1000.0, 24, "head")
    else:
        head = _hex_s(coll, MAT["steel"], p, _add(p, d, k), HEX_AF[dia], "head")
    shank = _cyl_s(coll, MAT["steel"], _add(p, d, k * (0.9 if head_kind == "socket" else 1.0)),
                   _add(p, d, k + 0.004), dia / 2000.0, 12, "shank")
    extra = math.pi * (dia / 2000.0) ** 2 * max(0.0, L - 0.004) * STEEL       # стержень без геометрии (масса по номеру)
    return [head, shank], STEEL, extra


def b_nut(coll, pn, p, d):
    dia, _ = _dia_len(pn)
    return [_hex_s(coll, MAT["steel"], p, _add(p, d, NUT_M[dia]), HEX_AF[dia], "nut")], STEEL, 0.0


def b_washer(coll, pn, p, d, lock=False):
    dia, _ = _dia_len(pn)
    if lock:
        ID, OD, t = LOCK.get(dia, LOCK[8])
    else:
        ID, OD, t = WASH.get(dia, WASH[8])
    return [_ring_s(coll, MAT["steel"], p, _add(p, d, t), ID / 2, OD / 2, 24, "washer")], STEEL, 0.0


def b_disc(coll, p, d, r, t, mat, rho, name="disc"):
    return [_cyl_s(coll, mat, p, _add(p, d, t), r, 28, name)], rho, 0.0


def b_gasket(coll, p, d, ro=0.020, ri=0.011, t=0.0015):
    return [_ring_s(coll, MAT["rubber"], p, _add(p, d, t), ri, ro, 24, "gasket")], RUBBER, 0.0


def b_oring(coll, p, d):
    return [_ring_s(coll, MAT["rubber"], p, _add(p, d, 0.0025), 0.0072, 0.0095, 20, "oring")], RUBBER, 0.0


def b_snapring(coll, p, d):
    return [_ring_s(coll, MAT["steel"], p, _add(p, d, 0.0012), 0.0095, 0.0115, 24, "snapring")], STEEL, 0.0


def b_clip(coll, p, d):
    """Хомут трубки: кольцо вокруг трубки (ось — по трассе), Ø 7 мм трубка внутри."""
    return [_ring_s(coll, MAT["steel"], _add(p, d, -0.003), _add(p, d, 0.003), 0.0105, 0.0125, 24, "clip")], STEEL, 0.0


def b_cushion(coll, p, d):
    return [_ring_s(coll, MAT["rubber"], _add(p, d, -0.004), _add(p, d, 0.004), 0.0045, 0.0140, 24, "cushion")], RUBBER, 0.0


def b_spacer(coll, p, d):
    return [_ring_s(coll, MAT["steel"], _add(p, d, -0.006), _add(p, d, 0.006), 0.0045, 0.0080, 20, "spacer")], STEEL, 0.0


def b_shim(coll, p, d):
    return [_ring_s(coll, MAT["steel"], p, _add(p, d, 0.001), 0.0060, 0.0120, 24, "shim")], STEEL, 0.0


def b_fitting(coll, p, d, kind):
    """Колено (отвод 90°), коннектор, адаптер, тройник, масленка, штуцер: шестигранный корпус «под ключ» 17 мм
    с патрубком; для колена — второй патрубок под 90°; для масленки — шаровая головка; тройник — два патрубка."""
    parts = [_hex_s(coll, MAT["zinc"], p, _add(p, d, 0.022), 0.017, "fitting"),
             _cyl_s(coll, MAT["zinc"], _add(p, d, 0.022), _add(p, d, 0.034), 0.0045, 12, "stub")]
    if kind == "elbow":
        side = Vector(d).cross(Vector(UP))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        parts.append(_cyl_s(coll, MAT["zinc"], p, _add(p, side, 0.018), 0.0045, 12, "leg"))
    elif kind == "tee":
        e1, e2 = _ortho(d)
        parts.append(_cyl_s(coll, MAT["zinc"], p, _add(p, e1, 0.018), 0.0045, 12, "leg"))
        parts.append(_cyl_s(coll, MAT["zinc"], p, _add(p, e1, -0.018), 0.0045, 12, "leg"))
    elif kind == "nipple":
        parts.append(_solid(coll, MAT["zinc"], [(0, 0), (0.0045, 0), (0.0045, 1), (0, 1)],
                            _add(p, d, 0.034), _add(p, d, 0.046), 12, "ball"))
    return parts, STEEL, 0.0


def b_plug(coll, p, d):
    return [_hex_s(coll, MAT["steel"], p, _add(p, d, 0.010), 0.014, "plug")], STEEL, 0.0


def b_box(coll, p, size, mat, rho, name="box", bevel=0.003):
    return [box(coll, name, size, p, mat, bevel=bevel)], rho, 0.0


def b_tank(coll, p):
    """Бак ЦСС (ОЦЕНКА по фото и [М]): пустотелый цилиндр Ø 0,27 × 0,56 м, стенка 8 мм, дно и верхнее кольцо."""
    r, rin, H = 0.135, 0.127, 0.56
    parts = [_ring_s(coll, MAT["white"], p, _add(p, UP, H), rin, r, 40, "tank_wall"),
             _cyl_s(coll, MAT["white"], p, _add(p, UP, 0.008), r, 40, "tank_bottom"),
             _ring_s(coll, MAT["white"], _add(p, UP, H - 0.012), _add(p, UP, H), rin, r, 40, "tank_rim")]
    return parts, PLASTIC, 0.0


def b_motor(coll, p, d):
    """Электродвигатель насоса (рисунок 647 поз. 26): цилиндр Ø 0,07 × 0,12 м (ОЦЕНКА) и 6 рёбер охлаждения."""
    a, b = _add(p, d, -0.06), _add(p, d, 0.06)
    parts = [_cyl_s(coll, MAT["black"], a, b, 0.035, 32, "motor")]
    for k in range(6):
        t0 = -0.05 + k * 0.018
        parts.append(_ring_s(coll, MAT["black"], _add(p, d, t0), _add(p, d, t0 + 0.004), 0.030, 0.042, 32, "fin"))
    return parts, STEEL, 0.0


def b_pumpbody(coll, p):
    """Корпус насоса (рисунок 647 поз. 45): блок 0,13×0,08×0,10 м с фланцем и бобышкой (ОЦЕНКА)."""
    parts = [box(coll, "pump_body", (0.13, 0.08, 0.10), p, MAT["black"], bevel=0.008),
             _cyl_s(coll, MAT["black"], _add(p, UP, 0.04), _add(p, UP, 0.07), 0.028, 24, "boss")]
    return parts, STEEL, 0.0


def b_follower(coll, p):
    return [_cyl_s(coll, MAT["steel"], _add(p, UP, -0.008), _add(p, UP, 0.012), 0.115, 32, "follower")], STEEL, 0.0


def b_gauge(coll, p, d):
    """Манометр / датчик давления (ОЦЕНКА Ø 0,06 м): корпус и штуцер."""
    return [_cyl_s(coll, MAT["steel"], p, _add(p, d, 0.022), 0.030, 28, "gauge"),
            _cyl_s(coll, MAT["zinc"], _add(p, d, 0.022), _add(p, d, 0.040), 0.0075, 14, "gstub")], STEEL, 0.0


def b_valve(coll, p, d):
    """Клапан (ОЦЕНКА): цилиндр Ø 0,026 м и шестигранник под ключ 20 мм."""
    return [_cyl_s(coll, MAT["steel"], p, _add(p, d, 0.050), 0.013, 24, "valve"),
            _hex_s(coll, MAT["steel"], _add(p, d, 0.050), _add(p, d, 0.060), 0.020, "valvehex")], STEEL, 0.0


def b_switch(coll, p, d):
    return [_cyl_s(coll, MAT["steel"], p, _add(p, d, 0.040), 0.018, 24, "switch")], STEEL, 0.0


def b_conduit(coll, p, d):
    return [_cyl_s(coll, MAT["black"], p, _add(p, d, 0.060), 0.0055, 16, "conduit")], STEEL, 0.0


def b_eye(coll, p, d):
    """Болт с ушком (ОЦЕНКА М10): кольцо ушка Ø 0,024 м и стержень."""
    return [_ring_s(coll, MAT["steel"], p, _add(p, d, 0.006), 0.008, 0.012, 24, "eye"),
            _cyl_s(coll, MAT["steel"], _add(p, d, 0.006), _add(p, d, 0.024), 0.005, 12, "eyeshank")], STEEL, 0.0


def b_sleeve(coll, p, d):
    return [_ring_s(coll, MAT["steel"], p, _add(p, d, 0.012), 0.0070, 0.0100, 20, "sleeve")], STEEL, 0.0


def b_bearing(coll, p, d):
    return [_ring_s(coll, MAT["steel"], p, _add(p, d, 0.012), 0.010, 0.020, 28, "bearing")], STEEL, 0.0


def b_shaft(coll, p, d, L=0.07, r=0.006):
    return [_cyl_s(coll, MAT["steel"], _add(p, d, -L / 2), _add(p, d, L / 2), r, 16, "shaft")], STEEL, 0.0


def b_gearset(coll, p, d):
    """Шестерённый узел (рисунок 647 поз. 23): две шестерни Ø 0,040 × 0,030 м в зацеплении (ОЦЕНКА)."""
    e1, _ = _ortho(d)
    pa = _add(p, e1, -0.0195)
    pb = _add(p, e1, 0.0195)
    parts = [_cyl_s(coll, MAT["steel"], _add(pa, d, -0.015), _add(pa, d, 0.015), 0.020, 24, "gear_a"),
             _cyl_s(coll, MAT["steel"], _add(pb, d, -0.015), _add(pb, d, 0.015), 0.020, 24, "gear_b")]
    return parts, STEEL, 0.0


def b_controller(coll, p):
    """Контроллер автосмазки (пластик, рисунок 584 поз. 1): корпус 0,20×0,09×0,15 м (ОЦЕНКА)."""
    return [box(coll, "ctrl_body", (0.20, 0.09, 0.15), p, MAT["black"], bevel=0.008)], PLASTIC, 0.0


def b_route(coll, pts, nm):
    """Трубка / шланг / жгут по трассе (ROUTE)."""
    n = nm.lower()
    if n.startswith("hose"):
        return [tube(coll, "hose", pts, 0.0055, MAT["hose"], seg=10)], RUBBER, 0.0
    if n.startswith("wiring"):
        return [tube(coll, "harness", pts, 0.0045, MAT["hose"], seg=8)], RUBBER, 0.0
    if n.startswith("dipstick"):
        return [tube(coll, "dipstick", pts, 0.003, MAT["steel"], seg=8)], STEEL, 0.0
    return [tube(coll, "line", pts, 0.0035, MAT["steel_l"], seg=8)], STEEL, 0.0


# ------------------------------------------------------------------ точки и трассы (Godot, м)
DECK = 3.20                             # палуба (hd785.py: DECK = 3,20; плита y 3,08…3,20)
DECK_TOP = DECK + 0.02                  # верх настила (hd785.py: deck_tread y 3,20…3,22)
TX, TZ = -1.25, 2.38                    # центр бака: свободная зона площадки между ящиком (x ≤ −1,85) и глушителем
#                                         (x ≥ −0,65), z 2,0…2,75; воздухозаборник — выше (y ≥ 3,39). Положение ОЦЕНКА по фото 4_right
TR, TH = 0.135, 0.56                    # радиус и высота бака (ОЦЕНКА)
TY0 = DECK_TOP                          # низ бака — на настиле
TT = TY0 + TH                           # верх бака
PLAT_Y = DECK_TOP + 0.0135              # ось трубок по площадке (трубка Ø 7 мм и хомут 25 мм над настилом)
PB = TT + 0.02                          # основание насоса на крышке бака
H_CENTER = PB + 0.04                    # центр корпуса насоса

PLAT_L = [(TX, PLAT_Y, TZ - TR), (TX, PLAT_Y, 2.05), (-2.60, PLAT_Y, 2.05)]   # трасса на левый край (за ящиком)
PLAT_R = [(TX, PLAT_Y, 2.05), (-1.10, PLAT_Y, 2.00), (1.10, PLAT_Y, 2.00)]    # трасса вдоль заднего края к кабине
FRAME_T = {
    "fT1": [(-0.93, 1.66, 0.25), (-0.93, 1.66, 2.05)],
    "fT2": [(0.93, 1.66, 0.25), (0.93, 1.66, 2.05)],
    "fT3": [(-0.93, 1.95, 0.90), (-0.93, 1.95, 1.90)],
    "fT4": [(0.93, 1.95, 0.90), (0.93, 1.95, 1.90)],
    "fT5": [(-0.93, 1.30, 0.50), (-0.93, 1.30, 1.50)],
    "fT6": [(0.93, 1.30, 0.50), (0.93, 1.30, 1.50)],
}
ROUTE = {
    "pump_pipe": [(TX + 0.03, 3.90, TZ + 0.02), (TX + 0.12, 3.90, TZ + 0.02), (TX + 0.12, 3.86, TZ + 0.10)],
    "pump_tube5": [(TX - 0.07, 3.91, TZ - 0.03), (TX - 0.14, 3.91, TZ - 0.03), (TX - 0.14, 3.87, TZ - 0.10)],
    "pump_suction": [(TX - 0.02, TT - 0.01, TZ + 0.04), (TX - 0.02, TY0 + 0.02, TZ + 0.04)],
    "pump_harness": [(TX + 0.06, 3.99, TZ), (TX + 0.22, 3.99, TZ), (TX + 0.25, 3.40, TZ + 0.05), (TX + 0.25, PLAT_Y, TZ + 0.10)],
    "hose_a": [(TX + 0.142, PLAT_Y, TZ - 0.05), (TX + 0.142, PLAT_Y, 2.02)],
    "hose_b": [(TX + 0.160, PLAT_Y, TZ - 0.05), (TX + 0.160, PLAT_Y, 2.02)],
    "hose_face": [(TX - 0.142, PLAT_Y, TZ - 0.05), (TX - 0.142, PLAT_Y, 2.03)],
    "fT1": FRAME_T["fT1"], "fT2": FRAME_T["fT2"], "fT3": FRAME_T["fT3"],
    "fT4": FRAME_T["fT4"], "fT5": FRAME_T["fT5"], "fT6": FRAME_T["fT6"],
    "rT1": [(-0.78, 1.80, -2.10), (-0.84, 1.86, -2.10)],
    "rT2": [(0.78, 1.80, -2.10), (0.84, 1.86, -2.10)],
    "sT1": [(-1.30, 1.12, 2.40), (-0.98, 1.12, 2.40)],
    "sT2": [(0.98, 1.12, 2.40), (1.30, 1.12, 2.40)],
    "sT3": [(-1.30, 1.12, 2.30), (-0.98, 1.12, 2.30)],
    "sT4": [(0.98, 1.12, 2.30), (1.30, 1.12, 2.30)],
    "sT5": [(-0.60, 1.12, 2.35), (0.60, 1.12, 2.35)],
    "sH1": [(0.05, 1.335, 2.40), (0.05, 1.12, 2.40), (0.90, 1.12, 2.40)],
    "sH2": [(-0.05, 1.335, 2.40), (-0.05, 1.12, 2.40), (-0.90, 1.12, 2.40)],
    "cab_harness": [(1.36, 4.17, 2.36), (1.36, 3.42, 2.36), (1.36, 3.32, 2.40), (1.85, 3.32, 2.40)],
}
DIST = {   # трассы, по которым распределяются хомуты, демпферы, крепёж: список отдельных ломаных (не склеенных)
    "plat": [PLAT_L, PLAT_R],
    "frame": [FRAME_T[k] for k in ("fT1", "fT2", "fT3", "fT4", "fT5", "fT6")],
    "rear": [ROUTE["rT1"], ROUTE["rT2"]],
    "steer": [ROUTE[k] for k in ("sT1", "sT2", "sT3", "sT4", "sT5")],
    "cab": [ROUTE["cab_harness"]],
}


def _polyline_slots(polys, n):
    """n точек, равномерно по суммарной длине отдельных ломаных; возвращает (точка, касательная)."""
    segs = []
    for pts in polys:
        for a, b in zip(pts[:-1], pts[1:]):
            segs.append((Vector(a), Vector(b)))
    lens = [(b - a).length for a, b in segs]
    L = sum(lens)
    out = []
    for k in range(n):
        s = (k + 0.5) * L / n
        for i, ((a, b), l) in enumerate(zip(segs, lens)):
            if s <= l or i == len(segs) - 1:
                t = min(1.0, s / l) if l > 0 else 0.0
                out.append((tuple(a + (b - a) * t), tuple((b - a).normalized())))
                break
            s -= l
    return out


def _ring_slots(c, R, n, normal, e1=(1, 0, 0), e2=(0, 0, 1)):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / max(1, n) + 0.3
        q = Vector(c) + (Vector(e1) * math.cos(a) + Vector(e2) * math.sin(a)) * R
        out.append((tuple(q), tuple(normal)))
    return out


def _cycle(pts, n, d):
    return [(pts[k % len(pts)], d) for k in range(n)]


def _zone(key, n):
    """Места для n позиций зоны key: список (точка, направление)."""
    if key == "lid":
        return _ring_slots((TX, TT, TZ), 0.112, n, UP)
    if key == "lid_c":
        return [((TX, TT, TZ), UP)] * n
    if key == "housing":
        return _ring_slots((TX, H_CENTER + 0.04, TZ), 0.045, n, UP)
    if key == "housing_pt":
        return [((TX, H_CENTER, TZ), UP)] * n
    if key == "inner":
        return [((TX, H_CENTER, TZ), (1, 0, 0))] * n
    if key == "motor":
        return [((TX, H_CENTER + 0.08, TZ), (1, 0, 0))] * n
    if key == "pump_side":
        return _cycle([(TX + 0.12, PB + 0.02, TZ - 0.04), (TX + 0.12, PB + 0.02, TZ + 0.02),
                       (TX + 0.10, PB + 0.06, TZ + 0.07), (TX - 0.10, PB + 0.06, TZ - 0.09)], n, (1, 0, 0))
    if key == "tank_wall":
        return [((TX + (TR + 0.012) * math.cos(2 * math.pi * k / max(1, n)), TY0 + TH / 2,
                  TZ + (TR + 0.012) * math.sin(2 * math.pi * k / max(1, n))),
                 (math.cos(2 * math.pi * k / max(1, n)), 0, math.sin(2 * math.pi * k / max(1, n)))) for k in range(n)]
    if key == "tank":
        return [((TX, TY0, TZ), UP)] * n
    if key == "follower":
        return [((TX, TY0 + 0.40, TZ), UP)] * n
    if key == "mani":
        pts = [(-0.93, 1.66, 0.25), (-0.93, 1.95, 0.90), (-0.93, 1.30, 0.50),
               (0.93, 1.66, 0.25), (0.93, 1.95, 0.90), (0.93, 1.30, 0.50)]
        return [((pts[k % 6][0], pts[k % 6][1], pts[k % 6][2] + 0.012 * (k // 6)), (0, 1, 0)) for k in range(n)]
    if key == "ends":
        return _cycle([(-1.20, 1.75, 2.10), (1.20, 1.75, 2.10), (-1.25, 1.90, 2.10), (1.25, 1.90, 2.10),
                       (-0.93, 1.30, 1.50), (0.93, 1.30, 1.50)], n, UP)
    if key == "frame_mid":                       # масленки у рамы: наружу от рамы (левая — −x, правая — +x)
        sides = [((-0.93, 1.66, 1.20), (-1, 0, 0)), ((0.93, 1.66, 1.20), (1, 0, 0))]
        return [sides[k % 2] for k in range(n)]
    if key == "rear_mani":
        return _cycle([(-0.78, 1.80, -2.10), (0.78, 1.80, -2.10)], n, UP)
    if key == "rear_brk":
        pts = []
        for cx in (-0.78, 0.78):
            for k in range(4):
                a = 2 * math.pi * k / 4
                pts.append((cx + 0.03 * math.cos(a), 1.78, -2.10 + 0.03 * math.sin(a)))
        return _cycle(pts, n, UP)
    if key == "rear_pins":
        # нижние пины — наружу от цилиндра; верхние — у внешней кромки лонжерона (x 0,89), между лонжероном и колесом
        # (колесо с x 0,93), патрубок направлен к колесу (зазор ≈ 7 мм)
        pts = [(-0.86, 0.98, -2.72), (0.86, 0.98, -2.72), (-0.905, 1.95, -2.72), (0.905, 1.95, -2.72),
               (-0.60, 1.95, -2.52), (0.60, 1.95, -2.52)]
        dirs = [(-1, 0, 0), (1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 0, 1), (0, 0, 1)]
        return [(pts[k % 6], dirs[k % 6]) for k in range(n)]
    if key == "steer_plate":
        return [((0.0, 1.345, 2.40), UP)] * n
    if key == "steer_ring":
        return _ring_slots((0.0, 1.345, 2.40), 0.040, n, UP)
    if key == "steer_joint":
        return _cycle([(-1.42, 1.34, 2.40), (-1.20, 1.34, 2.40), (-0.80, 1.34, 2.40), (-0.40, 1.34, 2.40),
                       (0.40, 1.34, 2.40), (0.80, 1.34, 2.40), (1.20, 1.34, 2.40), (1.42, 1.34, 2.40)], n, UP)
    if key == "cab_ctrl":
        return [((1.36, 4.27, 2.355), (0, 0, 1))] * n
    if key == "cab_ring":
        return _ring_slots((1.36, 4.27, 2.43), 0.07, n, (0, 0, 1), (1, 0, 0), (0, 1, 0))
    if key == "cab_panel":
        return [((1.36, 4.45, 2.31), (0, 0, 1))] * n
    if key == "cab_end":
        return [((1.36, 4.17, 2.355), UP)] * n
    raise KeyError(key)


# ------------------------------------------------------------------ ведомость: (номер, название, количество, зона)
# зона: ключ _zone; 'rt:<трасса>' — распределено по трассе DIST; 'r:<трасса>' — одна трубка/шланг по ROUTE.
BOM = {
    "L3100-086009": [   # насос 1/2 (рисунок 645)
        ("LI66220", "Washer, Lock", 8, "lid"), ("LI50015", "Bolt", 6, "lid"), ("LI10160", "Elbow", 1, "pump_side"),
        ("LI12989", "Adapter", 1, "pump_side"), ("LI276853", "Tube", 1, "r:pump_tube5"),
        ("LI50034", "Screw, Hexagon Socket Head", 2, "housing"), ("LI270723", "Bracket", 2, "tank_wall"),
        ("LI50016", "Bolt", 4, "tank_wall"), ("LI66246", "Washer, Lock", 6, "lid"), ("LI51026", "Nut", 4, "lid"),
        ("LI272717", "Tee", 1, "pump_side"), ("LI31010", "Gasket", 1, "housing"), ("LI12538", "Nut", 1, "housing"),
        ("LI277728", "Screw", 4, "housing"), ("LI66186", "Washer, Lock", 4, "housing"), ("LI277406", "Gasket", 1, "housing"),
        ("LI249355", "Gasket", 1, "housing"), ("LI67007", "Plug", 1, "pump_side"), ("LI51005", "Nut", 2, "lid"),
        ("LI276300", "Bolt, Eye", 2, "lid"), ("LI274540", "Gasket", 1, "lid"), ("LI277681", "Cover", 1, "housing_pt"),
        ("LI68991", "Washer, Lock", 5, "lid"), ("LI50088", "Screw", 5, "lid"), ("LI85489", "Follower Assembly", 1, "follower"),
        ("561-95-84620", "Gauge Assembly", 1, "pump_side"), ("561-95-84630", "Valve Assembly, Unload", 1, "pump_side"),
        ("561-95-84640", "Pipe", 1, "r:pump_pipe"), ("561-95-8A510", "Cover", 1, "lid_c"),
        ("561-95-8A520", "Tank Assembly", 1, "tank"), ("561-95-8A630", "Plug", 1, "tank_wall"),
        ("561-95-8A640", "Plug", 1, "tank_wall"), ("561-95-84720", "Hose", 1, "r:hose_a"),
        ("561-95-84730", "Hose", 1, "r:hose_b"), ("561-95-84760", "Adapter", 1, "pump_side"),
        ("561-95-84770", "Valve", 1, "pump_side"), ("561-95-8A550", "Elbow", 1, "pump_side"),
        ("561-95-84790", "Nipple", 1, "pump_side"), ("561-95-84820", "Fitting", 1, "pump_side"),
    ],
    "L3100-086010": [   # насос 2/2 (рисунок 647): позиции внутри корпуса — зона inner
        ("LI270633", "Screw", 6, "housing"), ("LI252986", "Gasket", 6, "housing"), ("LI275009", "Cover", 1, "housing_pt"),
        ("LI275369", "Dipstick", 1, "pump_side"), ("LI275015", "O-ring", 1, "inner"), ("LI270630", "Gasket", 1, "housing"),
        ("LI270619", "Nut", 2, "pump_side"), ("LI270719", "O-ring", 2, "inner"), ("LI249838", "O-ring", 2, "inner"),
        ("LI249837", "Washer", 2, "inner"), ("LI272567", "O-ring", 1, "inner"), ("LI272548", "Shaft", 1, "inner"),
        ("LI272560", "Key, Woodruff", 1, "inner"), ("LI272561", "Ring, Snap", 1, "inner"), ("LI272556", "Bearing", 1, "inner"),
        ("LI272554", "Seal", 1, "inner"), ("LI272546", "Shaft", 1, "inner"), ("LI51304", "Nut", 3, "housing"),
        ("LI272541", "Housing", 1, "inner"), ("LI272544", "O-ring", 1, "inner"), ("LI272566", "Washer", 4, "housing"),
        ("LI272564", "Screw", 4, "housing"), ("LI272663", "Gear Set", 1, "inner"), ("LI272574", "Screw", 4, "housing"),
        ("LI272709", "Coupling", 1, "inner"), ("LI272545", "Motor", 1, "motor"), ("LI50051", "Screw", 3, "housing"),
        ("LI272569", "Washer, Lock", 3, "housing"), ("LI270674", "Bearing", 1, "inner"), ("LI249839", "O-ring", 1, "inner"),
        ("LI270652", "Washer", 1, "inner"), ("LI34431", "O-ring", 1, "inner"), ("LI275190", "Tube", 1, "r:pump_suction"),
        ("LI276279", "Spacer", 1, "inner"), ("(без номера)", "Bushing", 1, "inner"), ("LI270707", "Plug", 1, "pump_side"),
        ("LI270705", "Ring", 1, "inner"), ("LI272555", "Bearing", 1, "inner"), ("LI272562", "Ring, Snap", 1, "inner"),
        ("LI272563", "Ring, Snap", 1, "inner"), ("LI272559", "O-ring", 1, "inner"), ("LI272549", "Cover", 1, "housing"),
        ("LI66051", "Washer, Lock", 4, "housing"), ("LI272557", "Screw", 4, "housing"),
        ("LI272540", "Housing Assembly", 1, "housing_pt"), ("561-95-8A540", "Valve Assembly, Vent", 1, "pump_side"),
        ("561-95-8A560", "Gasket", 1, "pump_side"), ("561-95-8A670", "Wiring Harness", 1, "r:pump_harness"),
    ],
    "L3100-086011": [   # приборы у бака и крепление линий на площадке (рисунок 648)
        ("561-95-83190", "Bracket", 1, "tank_wall"), ("427-S95-2420", "Switch", 1, "pump_side"),
        ("08017-A0702", "Conduit", 1, "pump_side"), ("427-S95-2160", "Nipple", 1, "tank_wall"),
        ("427-S95-2410", "Gauge, Pressure", 1, "tank_wall"), ("561-95-83820", "Connector", 3, "tank_wall"),
        ("02767-004A7", "Hose, Face Seal Type", 1, "r:hose_face"), ("426-35-11590", "Bracket", 1, "rt:plat"),
        ("04434-52711", "Clip", 2, "rt:plat"), ("07095-20420", "Cushion", 2, "rt:plat"),
        ("01010-81025", "Bolt", 1, "rt:plat"), ("01643-31032", "Washer", 1, "rt:plat"),
        ("561-95-83220", "Bracket", 1, "rt:plat"), ("561-95-8A580", "Bracket", 1, "rt:plat"),
        ("04434-50810", "Clip", 1, "rt:plat"), ("01010-81020", "Bolt", 1, "rt:plat"), ("01643-31032", "Washer", 1, "rt:plat"),
        ("02896-21012", "O-ring", 2, "tank_wall"), ("426-06-11570", "Bracket", 1, "rt:plat"),
        ("08193-21012", "Clip", 1, "rt:plat"), ("04434-50810", "Clip", 1, "rt:plat"), ("01010-81020", "Bolt", 1, "rt:plat"),
        ("01643-31032", "Washer", 1, "rt:plat"), ("01010-81025", "Bolt", 4, "rt:plat"), ("01643-31032", "Washer", 4, "rt:plat"),
        ("04434-52711", "Clip", 6, "rt:plat"), ("07095-30420", "Cushion", 6, "rt:plat"), ("561-43-43390", "Spacer", 1, "rt:plat"),
        ("01010-81085", "Bolt", 1, "rt:plat"), ("01643-31032", "Washer", 1, "rt:plat"), ("154-06-34790", "Spacer", 7, "rt:plat"),
        ("01010-81075", "Bolt", 7, "rt:plat"), ("01643-31032", "Washer", 7, "rt:plat"), ("04434-51210", "Clip", 9, "rt:plat"),
        ("01010-81020", "Bolt", 1, "rt:plat"), ("01643-31032", "Washer", 1, "rt:plat"), ("01010-81095", "Bolt", 6, "rt:plat"),
        ("01643-31032", "Washer", 6, "rt:plat"), ("08193-20010", "Clip", 1, "rt:plat"),
    ],
    "J3710-002001": [   # трубопроводы смазки с автосмазкой (рисунок 520)
        ("421-09-12540", "Elbow", 6, "mani"), ("423-09-12110", "Connector", 6, "mani"),
        ("561-52-82571", "Tube", 1, "r:fT1"), ("561-52-82812", "Tube", 1, "r:fT2"), ("561-52-82582", "Tube", 1, "r:fT3"),
        ("561-52-82632", "Tube", 1, "r:fT4"), ("561-52-82642", "Tube", 1, "r:fT5"), ("561-52-82832", "Tube", 1, "r:fT6"),
        ("01010-80816", "Bolt", 6, "rt:frame"), ("01643-30823", "Washer", 6, "rt:frame"), ("04434-50608", "Clip", 6, "rt:frame"),
        ("561-95-63290", "Elbow", 6, "ends"), ("423-70-11160", "Nipple", 2, "frame_mid"), ("561-95-63290", "Elbow", 2, "ends"),
        ("07042-20108", "Plug", 2, "mani"), ("561-95-63290", "Elbow", 4, "ends"),
    ],
    "F3500-011021B": [  # смазка заднего моста с автосмазкой (рисунок 318)
        ("421-09-12540", "Elbow", 2, "rear_mani"), ("423-09-12110", "Connector", 2, "rear_mani"),
        ("561-52-81450", "Bracket", 2, "rear_brk"), ("561-52-81460", "Tube", 1, "r:rT1"),
        ("561-52-81470", "Tube", 1, "r:rT2"), ("561-95-63290", "Elbow", 6, "rear_pins"),
        ("01010-81230", "Bolt", 4, "rear_brk"), ("01643-31232", "Washer", 4, "rear_brk"),
        ("01010-80816", "Bolt", 2, "rt:rear"), ("01643-30823", "Washer", 2, "rt:rear"), ("04434-50608", "Clip", 2, "rt:rear"),
    ],
    "J3630-009003": [   # смазка рулевой тяги (рисунок 516)
        ("19M-60-15330", "Elbow", 2, "steer_joint"), ("234-60-22672", "Elbow", 2, "steer_joint"),
        ("425-46-14130", "Plate", 1, "steer_plate"), ("562-95-13150", "Nipple", 2, "steer_joint"),
        ("01010-81020", "Bolt", 1, "steer_ring"), ("01643-31032", "Washer", 1, "steer_ring"),
        ("01010-81025", "Bolt", 1, "steer_ring"), ("01643-31032", "Washer", 1, "steer_ring"),
        ("07109-20208", "Hose, Taper Seal Type", 1, "r:sH1"), ("07109-20208", "Hose, Taper Seal Type", 1, "r:sH2"),
        ("04434-51810", "Clip", 2, "rt:steer"),
        ("562-95-13150", "Nipple", 4, "steer_joint"), ("561-95-63290", "Elbow", 6, "steer_joint"),
        ("423-70-11160", "Nipple", 2, "steer_joint"), ("561-84-81780", "Joint", 1, "steer_joint"),
        ("561-95-63290", "Elbow", 5, "steer_joint"), ("423-70-11160", "Nipple", 2, "steer_joint"),
        ("423-09-12110", "Connector", 5, "steer_joint"), ("569-52-62130", "Clip", 1, "rt:steer"),
        ("561-52-62590", "Clip", 1, "rt:steer"), ("01580-11008", "Nut", 1, "steer_ring"),
        ("01010-81020", "Bolt", 1, "steer_ring"), ("01643-31032", "Washer", 1, "steer_ring"),
        ("561-88-82452", "Tube", 1, "r:sT1"), ("561-88-82462", "Tube", 1, "r:sT2"), ("561-88-82472", "Tube", 1, "r:sT3"),
        ("561-88-82482", "Tube", 1, "r:sT4"), ("561-88-82492", "Tube", 1, "r:sT5"),
        ("421-09-12540", "Elbow", 5, "steer_joint"), ("562-95-13150", "Nipple", 3, "steer_joint"),
        ("01010-81240", "Bolt", 2, "steer_ring"), ("01643-31232", "Washer", 2, "steer_ring"),
        ("569-52-62130", "Clip", 1, "rt:steer"), ("561-52-62590", "Clip", 2, "rt:steer"),
        ("01010-81020", "Bolt", 1, "steer_ring"), ("01643-31032", "Washer", 1, "steer_ring"),
        ("01010-81025", "Bolt", 2, "steer_ring"), ("01643-31032", "Washer", 2, "steer_ring"),
    ],
    "K0200-318060": [   # контроллер автосмазки в кабине (рисунок 584), вариант «Cab and Cab Floor Group»
        ("561-95-84350", "Controller", 1, "cab_ctrl"), ("01245-00616", "Screw", 4, "cab_ring"),
        ("01643-70623", "Washer", 8, "cab_ring"), ("01580-10605", "Nut", 4, "cab_ring"),
        ("561-95-84370", "Switch Assembly", 1, "cab_panel"), ("419-15-17151", "Shim,T=1.0mm", 2, "cab_panel"),
        ("561-95-84390", "Bracket", 1, "cab_ctrl"), ("01010-80620", "Bolt", 2, "cab_ring"),
        ("01643-30623", "Washer", 2, "cab_ring"), ("561-95-84382", "Wiring Harness", 1, "r:cab_harness"),
        ("01010-81016", "Bolt", 1, "cab_ring"), ("01643-31032", "Washer", 1, "cab_ring"),
        ("08053-01510", "Clip", 1, "rt:cab"), ("569-06-61960", "Relay", 1, "cab_panel"),
        ("08053-00910", "Clip", 1, "rt:cab"), ("01245-01020", "Screw", 1, "cab_panel"),
        ("01643-71032", "Washer", 2, "cab_panel"), ("20T-54-78140", "Nut", 1, "cab_panel"),
        ("08034-20823", "Band", 25, "rt:cab"), ("08037-11425", "Grommet", 1, "cab_end"),
        ("08034-20519", "Band", 1, "rt:cab"), ("08193-20010", "Clip", 1, "rt:cab"),
        ("01010-81016", "Bolt", 1, "cab_ring"), ("01643-31032", "Washer", 1, "cab_ring"),
    ],
}

# Назначение по названию позиции (ведомость, [М] и [К]).
PURPOSE = [
    ("Pump Assembly", "нагнетатель: создаёт давление смазки до 34,5 МПа и подаёт её в линии"),
    ("Tank Assembly", "бак: хранит консистентную смазку NLGI 2 (до 27 кг)"),
    ("Follower Assembly", "поршень-поплавок в баке: прижимает смазку к насосу без воздуха"),
    ("Gauge", "манометр: контроль давления в линии нагнетания"),
    ("Valve Assembly, Unload", "разгрузочный клапан: сбрасывает давление после цикла"),
    ("Valve Assembly, Vent", "воздушный клапан: выпуск воздуха из насоса"),
    ("Valve", "клапан линии: открывает и закрывает подачу в контур"),
    ("Switch", "реле/датчик давления: сигнал контроллеру о давлении в линии"),
    ("Controller", "контроллер: таймер цикла, ручной вызов смазки, индикация неисправности"),
    ("Relay", "реле: включение электродвигателя насоса"),
    ("Motor", "электродвигатель насоса 24 В, 0,37 кВт"),
    ("Gear Set", "шестерённый узел насоса: создаёт поток смазки"),
    ("Hose", "шланг высокого давления: гибкое соединение линии"),
    ("Tube", "трубка: линия подачи смазки к точке"),
    ("Wiring Harness", "жгут: питание насоса, датчиков и контроллера"),
    ("Nipple", "масленка или штуцер: точка смазки шарнира либо вход в линию"),
    ("Connector", "коннектор: соединение трубки с распределителем (форсункой)"),
    ("Elbow", "колено: поворот линии на 90°"),
    ("Adapter", "переходник: согласование резьбы линий"),
    ("Tee", "тройник: разветвление линии"),
    ("Plug", "заглушка: закрывает неиспользуемое отверстие"),
    ("Clip", "хомут: крепление линии к раме и платформе"),
    ("Cushion", "демпфер: гасит вибрацию линии"),
    ("Spacer", "распорка: выдерживает зазор линии от рамы"),
    ("Bracket", "кронштейн: крепление узла на раме, баке или площадке"),
    ("Plate", "плита: основание распределителя смазки"),
    ("Joint", "шарнир линии: соединение трубки с подвижным звеном"),
    ("Bolt", "болт: затяжка узла (моменты не моделируются)"),
    ("Nut", "гайка: фиксация болта"),
    ("Washer", "шайба: распределяет усилие затяжки"),
    ("Screw", "винт: крепление крышки или детали"),
    ("Gasket", "прокладка: уплотняет разъём"),
    ("O-ring", "кольцо уплотнительное: герметизирует соединение"),
    ("Seal", "манжета: уплотняет вал"),
    ("Bearing", "подшипник: опора вала"),
    ("Shaft", "вал: передаёт вращение"),
    ("Cover", "крышка: закрывает полость"),
    ("Housing", "корпус: вмещает шестерни и вал"),
    ("Dipstick", "щуп: контроль уровня смазки"),
    ("Cushion", "демпфер: гасит вибрацию линии"),
]


def purpose(name):
    n = name.lstrip("•").strip()
    for k, v in sorted(PURPOSE, key=lambda kv: -len(kv[0])):
        if n.lower().startswith(k.lower()):
            return v
    return "вспомогательная деталь узла"


def _build_one(coll, nm, pn, p, d, zone):
    n = nm.lower()
    if n.startswith("bolt, eye"):
        return b_eye(coll, p, d)
    if n.startswith("bolt"):
        return b_fastener(coll, pn, "bolt", p, d)
    if n.startswith("screw, hexagon socket"):
        return b_fastener(coll, pn, "socket", p, d)
    if n.startswith("screw"):
        return b_fastener(coll, pn, "bolt", p, d)
    if n.startswith("washer, lock"):
        return b_washer(coll, pn, p, d, lock=True)
    if n.startswith("washer"):
        return b_washer(coll, pn, p, d)
    if n.startswith("nut"):
        return b_nut(coll, pn, p, d)
    if n.startswith("gasket"):
        return b_gasket(coll, p, d)
    if n.startswith("o-ring"):
        return b_oring(coll, p, d)
    if n.startswith("ring, snap"):
        return b_snapring(coll, p, d)
    if n.startswith("ring"):
        return b_snapring(coll, p, d)
    if n.startswith("clip") or n.startswith("band"):
        return b_clip(coll, p, d)
    if n.startswith("cushion"):
        return b_cushion(coll, p, d)
    if n.startswith("spacer"):
        return b_spacer(coll, p, d)
    if n.startswith("shim"):
        return b_shim(coll, p, d)
    if n.startswith("bracket"):
        return b_box(coll, p, (0.06, 0.012, 0.04), MAT["black"], STEEL, "bracket", 0.003)
    if n.startswith("plate"):
        return b_box(coll, p, (0.12, 0.030, 0.10), MAT["black"], STEEL, "plate", 0.004)
    if n.startswith("cover"):
        r = TR + 0.004 if zone == "lid_c" else 0.050
        return b_disc(coll, p, d, r, 0.008, MAT["steel"], STEEL, "cover")
    if n.startswith("plug"):
        return b_plug(coll, p, d)
    if n.startswith("elbow"):
        return b_fitting(coll, p, d, "elbow")
    if n.startswith("tee"):
        return b_fitting(coll, p, d, "tee")
    if n.startswith("nipple"):
        return b_fitting(coll, p, d, "nipple")
    if n.startswith(("connector", "adapter", "fitting", "joint")):
        return b_fitting(coll, p, d, "fitting")
    if n.startswith("valve"):
        return b_valve(coll, p, d)
    if n.startswith("gauge"):
        return b_gauge(coll, p, d)
    if n.startswith("switch") and "assembly" in n:
        return b_switch(coll, p, d)
    if n.startswith("switch"):
        return b_switch(coll, p, d)
    if n.startswith("controller"):
        return b_controller(coll, p)
    if n.startswith("relay"):
        return b_box(coll, p, (0.05, 0.04, 0.05), MAT["black"], PLASTIC, "relay", 0.004)
    if n.startswith("tank"):
        return b_tank(coll, p)
    if n.startswith("follower"):
        return b_follower(coll, p)
    if n.startswith("motor"):
        return b_motor(coll, p, d)
    if n.startswith("housing assembly") or n == "housing":
        return b_pumpbody(coll, p) if n.startswith("housing assembly") else b_box(coll, p, (0.05, 0.05, 0.05), MAT["black"], STEEL, "housing", 0.004)
    if n.startswith("gear set"):
        return b_gearset(coll, p, d)
    if n.startswith("shaft"):
        return b_shaft(coll, p, d)
    if n.startswith("bearing"):
        return b_bearing(coll, p, d)
    if n.startswith("coupling"):
        return b_shaft(coll, p, d, L=0.035, r=0.012)
    if n.startswith("key"):
        return b_box(coll, p, (0.004, 0.004, 0.012), MAT["steel"], STEEL, "key", 0.0005)
    if n.startswith("dipstick"):
        return b_route(coll, [tuple(p), tuple(_add(p, UP, 0.13))], "dipstick")
    if n.startswith("bushing"):
        return b_sleeve(coll, p, d)
    if n.startswith("seal"):
        return b_oring(coll, p, d)
    if n.startswith("grommet"):
        return b_gasket(coll, p, d, ro=0.012, ri=0.006, t=0.008)
    if n.startswith("conduit"):
        return b_conduit(coll, p, d)
    return b_box(coll, p, (0.02, 0.02, 0.02), MAT["steel"], STEEL, "misc", 0.002)


def _allocate(rows):
    """Места для каждой зоны на всё её количество позиций: зоны rt:<трасса> — точки по трассе."""
    need = {}
    for pn, nm, qty, zone in rows:
        if zone.startswith("r:"):
            continue
        key = zone[3:] if zone.startswith("rt:") else zone
        need[key] = need.get(key, 0) + qty
    slots = {}
    for key, n in need.items():
        slots[key] = _polyline_slots(DIST[key], n) if key in DIST else _zone(key, n)
    return slots


def build_fig(coll, fig, rows):
    _fig(fig)
    slots = _allocate(rows)
    cursor = {k: 0 for k in slots}
    for pn, nm, qty, zone in rows:
        pn_out = "(без номера) %s" % nm if pn == "(без номера)" else pn
        tag = re.sub(r"[^a-z0-9]+", "_", nm.lower()).strip("_")
        for _ in range(qty):
            if zone.startswith("r:"):
                rname = zone[2:]
                pieces, rho, extra = b_route(coll, ROUTE[rname], nm)
                _part(coll, tag, pn_out, pieces, rho, extra)
                continue
            key = zone[3:] if zone.startswith("rt:") else zone
            i = cursor[key]
            cursor[key] += 1
            p, d = slots[key][i]
            if zone.startswith("rt:") and key == "plat" and nm.lower().startswith(("bolt", "washer", "nut")):
                p, d = (p[0], DECK_TOP + 0.02, p[2]), UP          # крепёж площадки — на настиле
            elif zone.startswith("rt:") and nm.lower().startswith(("bolt", "washer", "nut")):
                d = UP
            pieces, rho, extra = _build_one(coll, nm, pn, p, d, zone)
            _part(coll, tag, pn_out, pieces, rho, extra)


def build_greasing(coll, M):
    """Строит все позиции узла greasing в коллекцию coll: каждая позиция каталога — свой объект."""
    _mats(M)
    for fig, rows in BOM.items():
        build_fig(coll, fig, rows)
    return coll


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/hd785_greasing"
    os.makedirs(out, exist_ok=True)
    reset()
    M = std_mats()
    C = collection("greasing")
    build_greasing(C, M)
    export_glb(C, os.path.join(out, "greasing.glb"))
    print("GREASING OK", len([o for o in C.objects if "@" in o.name]))
