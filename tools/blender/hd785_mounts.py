"""Опоры двигателя HD785-7 — каталог B0100-001001 «Engine Mounting» и Shop Manual SRU05949-00, стр. 31 (снятие/установка).

Состав по каталогу (сверка check_node по узлу engine_mounting.json, 28 штук):
  подушка 569-01-81130 ×4 (поз. 1; в мануале — передняя монтажная резиновая прокладка 42);
  шайба 01643-31845 ×4 (поз. 2); болт 01011-81810 ×4 (поз. 3);
  пластина 561-01-81140 ×2 (поз. 4, рама спереди);
  подушка 287-01-18340 ×4 (поз. 5; в мануале — задняя прокладка 44);
  пластина 561-01-61141 ×2 (поз. 6, рама сзади);
  шайба 01643-31845 ×4 (поз. 7); болт 01011-81810 ×4 (поз. 8).

Расположение по мануалу (стр. 31): передний болт (41) с прокладкой (42) — над передним кронштейном картера;
задний болт (43) с прокладкой (44) — на заднем боковом кронштейне картера маховика.
ОЦЕНКА (в источниках чисел нет): высоты подушек, толщины пластин, точки на раме; высоты взяты так, чтобы подушка
опиралась на кронштейн двигателя и на пластину рамы без зазоров (см. геометрию ниже).

Геометрия (система самосвала, Godot): y — высота, z — вперёд, x — левый борт.
  передний кронштейн двигателя: центр z 1,729, y 1,475, нижняя грань y 1,430, ширина по x ±0,11 (hd785_frontsupport, PL/BR);
  задние кронштейны: z 0,320, x ±0,39, верхняя грань y 1,750;
  поперечина рамы под передней подушкой: верх y 1,300 (см. hd785.py, frame_cross z = 2,0).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlib as ML  # noqa: E402
from mlib import *  # noqa: F401,F403,E402

FIG = "B0100-001001"
RHO_STEEL, RHO_RUBBER = 7850.0, 1150.0

# ---- геометрия ----
FRONT_BRACKET_BOTTOM = 1.430        # низ переднего кронштейна двигателя
FRAME_CROSS_TOP = 1.300             # верх поперечины рамы под передней подушкой
FRONT_Z = 1.729
FRONT_X = (-0.09, 0.09)             # две подушки на каждый из двух пятен
FRONT_CUSHION_H = FRONT_BRACKET_BOTTOM - FRAME_CROSS_TOP - 0.02   # подушка + пластина = 0,13 м
REAR_Z = 0.320
REAR_X = (0.39, -0.39)              # задние кронштейны на картере маховика
REAR_BRACKET_TOP = 1.750
REAR_CUSHION_H = 0.100


def _mass_of(o, rho):
    me = o.data; Mx = o.matrix_world; vol = 0.0
    for p in me.polygons:
        vs = [Mx @ me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    return float(abs(vol) * rho)


def _name(o, tag, pn, rho):
    o.name = "%s@%s@%s" % (tag, pn, FIG)
    o["mass"] = _mass_of(o, rho)
    return o


def _cushion(coll, M, tag, pn, x, y0, z, h):
    """Подушка — тело вращения вокруг вертикальной оси; осевое отверстие под болт (boolean)."""
    # профиль в долях высоты: фланец внизу, резиновая «бочка» с перетяжкой, фланец наверху
    prof = [(0.0, 0.0), (0.045, 0.0), (0.045, 0.16 * h), (0.032, 0.30 * h), (0.028, 0.50 * h),
            (0.032, 0.70 * h), (0.040, 0.85 * h), (0.040, h), (0.0, h)]
    o = revolve(coll, "cushion", prof, (x, y0, z), M["rubber"], seg=40, rot=(0, 0, math.pi / 2))
    hole = cyl(coll, "cushion_hole", 0.0095, h + 0.02, (x, y0 + h / 2, z), M["steel"], 'y', 16, 0.0)
    cut(o, hole)
    return _name(o, tag, pn, RHO_RUBBER)


def _plate(coll, M, tag, pn, size, pos):
    """Пластина с двумя отверстиями под болт (boolean)."""
    o = box(coll, "plate", size, pos, M["steel"], bevel=0.003)
    for dx in (-0.35, 0.35):
        h = cyl(coll, "plate_hole", 0.0095, size[1] + 0.02, (pos[0] + dx * size[0], pos[1], pos[2]), M["steel"], 'y', 16, 0.0)
        cut(o, h)
    return _name(o, tag, pn, RHO_STEEL)


def _bolt(coll, M, tag, pn, x, y_head, z):
    """Болт с шестигранной головкой (6-гранная призма), видимая часть над кронштейном."""
    head = cyl(coll, "bolt_head", 0.0175, 0.012, (x, y_head + 0.006, z), M["steel"], 'y', 6, 0.0)
    _name(head, tag, pn, RHO_STEEL)
    return head


def _washer(coll, M, tag, pn, x, y, z):
    w = cyl(coll, "washer", 0.0165, 0.003, (x, y + 0.0015, z), M["steel"], 'y', 24, 0.0)
    cut(w, cyl(coll, "washer_hole", 0.0095, 0.006, (x, y + 0.0015, z), M["steel"], 'y', 16, 0.0))
    return _name(w, tag, pn, RHO_STEEL)


def build_engine_mounts(coll, M):
    # передние: подушки (569-01-81130 ×4) на пластинах рамы (561-01-81140 ×2) под кронштейном двигателя
    plate_y0 = FRAME_CROSS_TOP
    for sx in (-1, 1):
        px = sx * 0.09
        _plate(coll, M, "front_plate", "561-01-81140", (0.10, 0.02, 0.24), (px, plate_y0 + 0.01, FRONT_Z))
    for x in FRONT_X:
        for dz in (-0.05, 0.05):
            _cushion(coll, M, "front_cushion", "569-01-81130", x, plate_y0 + 0.02, FRONT_Z + dz, FRONT_CUSHION_H)
            _washer(coll, M, "front_washer", "01643-31845", x, FRONT_BRACKET_BOTTOM + 0.0, FRONT_Z + dz)
            _bolt(coll, M, "front_bolt", "01011-81810", x, FRONT_BRACKET_BOTTOM + 0.045, FRONT_Z + dz)
    # задние: подушки (287-01-18340 ×4) на пластинах рамы (561-01-61141 ×2) над задними кронштейнами
    for sx in (-1, 1):
        cx = sx * 0.39
        _plate(coll, M, "rear_plate", "561-01-61141", (0.28, 0.02, 0.14), (sx * 0.53, REAR_BRACKET_TOP + REAR_CUSHION_H + 0.01, REAR_Z))
    for sx in (-1, 1):
        for dz in (-0.05, 0.05):
            _cushion(coll, M, "rear_cushion", "287-01-18340", sx * 0.39, REAR_BRACKET_TOP, REAR_Z + dz, REAR_CUSHION_H)
            _washer(coll, M, "rear_washer", "01643-31845", sx * 0.39, REAR_BRACKET_TOP + REAR_CUSHION_H, REAR_Z + dz)
            _bolt(coll, M, "rear_bolt", "01011-81810", sx * 0.39, REAR_BRACKET_TOP + REAR_CUSHION_H + 0.02, REAR_Z + dz)
