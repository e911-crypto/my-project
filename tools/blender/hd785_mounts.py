"""Опоры двигателя HD785-7 — каталог B0100-001001 «Engine Mounting» (рис. 174) и Shop Manual SRU05949-00, стр. 30–31.

Состав по каталогу (28 шт.):
  спереди: подушка 569-01-81130 ×4 (поз. 1), шайба 01643-31845 ×4 (2), болт 01011-81810 ×4 (3), пластина 561-01-81140 ×2 (4);
  сзади:   подушка 287-01-18340 ×4 (поз. 5), пластина 561-01-61141 ×2 (6), шайба 01643-31845 ×4 (7), болт 01011-81810 ×4 (8).
Мануал (стр. 30–31): «крепёжный болт двигателя (передний) (41) и монтажная резиновая прокладка (42); (задний) (43) и (44)»;
момент затяжки крепёжного болта двигателя 343–427 Н·м {35–43,5 кгм}; масса двигателя в сборе 3400 кг.

Расположение (по рисунку 174 и количествам): на каждую из четырёх точек — две подушки рядом на общей пластине с двумя
отверстиями (пластины поз. 4 и 6 на рисунке — с двумя отверстиями; 4 подушки и 4 болта на 2 пластины). Болт с шайбой сверху
проходит кронштейн двигателя и вворачивается в резьбовую втулку подушки (М18×100: кронштейн 20…22 мм + шайба, остальное —
во втулке). Подушка стоит на пластине, пластина — на опоре рамы.
  • спереди: концы балки 561-01-81211 (hd785_frontsupport, A2250-001001) над поперечиной рамы (верх y 1,30);
  • сзади: полки кронштейнов 561-01-61121 на картере маховика над сварными кронштейнами лонжеронов (полка y ≈ 1,51).
ОЦЕНКА (размеров в источниках нет): диаметры и высоты подушек (высота — по зазору между кронштейном двигателя и опорой рамы),
пластины, кронштейны лонжеронов под задние опоры (на рис. 440 закрыты; форма — полка с подкосами, приварена к внутренней
боковине лонжерона).

Оси — самосвал (Godot): x — левый борт, y — вверх, z — вперёд. Двигатель стоит как в game/scripts/sim/haul_truck.gd:
начало — ось коленвала (0; 1,7; 3,11), ось коленвала назад: точка двигателя (x, y, z) → самосвал (z, y + 1,7, 3,11 − x).
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frontsupport as HFS  # noqa: E402
import hd785_housing as HHS  # noqa: E402

FIG = "B0100-001001"
RHO_STEEL, RHO_RUBBER = 7850.0, 1150.0
ENG_O = (0.0, 1.70, 3.11)                    # = haul_truck.gd: ось коленвала. По кинематической схеме SRU05908-00 стр. 2 двигатель
#   спереди, вентилятором к радиатору (радиатор z 4,20…4,80): плоскость вентилятора (hd785_cooling.FAN_X −0,935) — на 0,15 м
#   позади радиатора → z 3,11. Было 0,95: двигатель стоял на месте гидротрансформатора и КПП (ошибка, 18.12.2026).
#   y 1,70. ОТКРЫТЫЙ КОНФЛИКТ (18.12.2026): в зоне z 2,5…2,8 между рулевым рычагом (верх 1,42) и наклонным листом портала рамы
#   под верхней поперечиной (рис. 440; y 2,45 при z 2,80) всего 1,03 м, а двигателю там нужно 1,205 м (поддон 1,185…верх головок 2,39).
#   При y 1,70 поддон пересекает палец D, бобышку и поперечину рычага (оценочные детали: BVH 64 + 128 + 100 пар); при y 1,965
#   головки пересекают лист портала (≈ 14 000 пар). Вперёд двигатель не двигается: вентилятор упирается в радиатор (z 4,2).
UP = Vector((0.0, 1.0, 0.0))


def T(x, y, z):
    """Точка в осях двигателя → оси самосвала."""
    return Vector((z, y + ENG_O[1], ENG_O[2] - x))


# ---- точки опор (из модели кронштейнов двигателя) ----
FRONT_XM = (HFS.FX0 + HFS.FX1) / 2                          # середина балки 561-01-81211 вдоль оси двигателя
FRONT_BRACKET_BOTTOM = -0.265 + ENG_O[1]                    # низ концов балки: 1,435
FRONT_PAD_TOP = -0.245 + ENG_O[1]                           # верх площадок концов балки: 1,455
FRONT_Z = ENG_O[2] - FRONT_XM                               # 1,731
FRAME_CROSS_TOP = 1.300                                     # верх поперечины рамы (hd785_frame.CROSS: z 3,74…4,04)
FP_T = 0.016                                                # пластина 561-01-81140
GAP = 0.0003                                                # зазор между сопрягаемыми гранями (иначе BVH считает касание пересечением)
FRONT_CUSHION_H = FRONT_BRACKET_BOTTOM - FRAME_CROSS_TOP - FP_T - GAP   # 0,119
REAR_SHELF_BOTTOM = -0.085 + ENG_O[1]                       # низ полок кронштейнов 561-01-61121: 1,615
REAR_SHELF_TOP = -0.063 + ENG_O[1]                          # 1,637
REAR_X = HHS.PAD_Z[1] + HFS.REAR_HOLE_OUT                   # отверстия полки поперёк: 0,479
REAR_ZS = tuple(ENG_O[2] - x for x in HFS.REAR_HOLES)       # вдоль самосвала: 0,282 и 0,193
REAR_Z = sum(REAR_ZS) / 2
RP_T = 0.012                                                # пластина 561-01-61141
REAR_CUSHION_H = 0.090                                      # подушка 287-01-18340 — ОЦЕНКА
FRAME_SHELF_TOP = REAR_SHELF_BOTTOM - REAR_CUSHION_H - RP_T - GAP   # верх полки кронштейна лонжерона
FS_T = 0.025                                                # толщина полки кронштейна лонжерона
BOLT_D, BOLT_L = 0.018, 0.100                               # 01011-81810: М18×100
W_T = 0.0045                                                # шайба 01643-31845 (Ø18)


def _rail_bottom(z):
    """Низ лонжерона по контуру hd785_frame.PORTAL (передний участок) или наклонного участка."""
    if 2.20 <= z <= 3.143:
        return 1.350
    if 3.143 < z <= 4.258:
        return 1.350 - 0.099 * (z - 3.143) / (4.258 - 3.143)
    return HF.RAIL_BOT(z)


def _new():
    return bmesh.new()


def _rr(u, v, r, n=4):
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx, cy = sx * (u - r), sy * (v - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _circ(cu, cv, r, n=20):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)][::-1]


def build_engine_mounts(coll, M):
    HW._fig(FIG)
    out = []

    def P(tag, pn, bm, mat="steel", rho=RHO_STEEL, smooth=True):
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth); HW._mark(o, tag, pn, o["mass"]); out.append(o); return o

    def cushion(c, h, r_body, r_plate, pn, tag):
        """Подушка: стальные опорные диски сверху и снизу, резиновая «бочка» между ними, резьбовая втулка по оси."""
        tp = 0.007
        bm = _new(); HF._rev(bm, c + UP * tp, UP, [(0.0125, 0), (r_body, 0), (r_body + 0.004, h * 0.30), (r_body + 0.006, h * 0.50),
                                                   (r_body + 0.004, h * 0.70), (r_body, h - 2 * tp), (0.0125, h - 2 * tp)], 40)
        P(tag, pn, bm, "rubber", RHO_RUBBER)
        bm = _new()
        HF._rev(bm, c, UP, [(0.0125, 0), (r_plate, 0), (r_plate, tp), (0.0125, tp)], 40)
        HF._rev(bm, c + UP * (h - tp), UP, [(BOLT_D / 2 + 0.0002, 0), (r_plate, 0), (r_plate, tp), (BOLT_D / 2 + 0.0002, tp)], 40)
        HF._rev(bm, c + UP * tp, UP, [(BOLT_D / 2 + 0.0002, 0), (0.0125, 0), (0.0125, h - 2 * tp), (BOLT_D / 2 + 0.0002, h - 2 * tp)], 24)
        P(tag + "_steel", pn, bm, "steel")                  # диски и втулка привулканизированы — та же позиция каталога

    def bolt_stack(top, pn_w="01643-31845", pn_b="01011-81810"):
        top = top + UP * GAP
        bm = _new(); HF._tube(bm, top, UP, BOLT_D / 2 + 0.0005, 0.016, W_T, 24); P("engine_mount_washer", pn_w, bm)
        bm = _new(); HF._bolt(bm, top + UP * W_T, UP, BOLT_D, BOLT_L); P("engine_mount_bolt", pn_b, bm, "zinc", RHO_STEEL, False)

    # ---------- спереди: пластина 561-01-81140 на поперечине, по 2 подушки 569-01-81130 под каждым концом балки
    for s in (1, -1):
        xs = [s * zh for zh in HFS.FRONT_HOLES]
        xc = sum(xs) / 2
        bm = _new(); HF._prism_uv(bm, Vector((xc, FRAME_CROSS_TOP, FRONT_Z)), Vector((1, 0, 0)), Vector((0, 0, 1)), UP,
                                  HF._ccw(_rr(0.105, 0.060, 0.008)), FP_T, holes=[_circ(x - xc, 0.0, 0.0105) for x in xs])
        P("engine_mount_front_plate", "561-01-81140", bm, "steel", RHO_STEEL, False)
        for x in xs:
            cushion(Vector((x, FRAME_CROSS_TOP + FP_T, FRONT_Z)), FRONT_CUSHION_H, 0.040, 0.045, "569-01-81130", "engine_mount_front_cushion")
            bolt_stack(Vector((x, FRONT_PAD_TOP, FRONT_Z)))
    # ---------- сзади: сварной кронштейн лонжерона (полка + стенка + 2 косынки), пластина 561-01-61141, по 2 подушки 287-01-18340
    XI = HF.XI
    for s in (1, -1):
        zc = REAR_Z
        rb = _rail_bottom(zc)
        y0 = FRAME_SHELF_TOP - FS_T
        bm = _new()
        xa, xb = sorted((s * (REAR_X - 0.060), s * XI))
        HF._box(bm, xa, xb, y0, FRAME_SHELF_TOP, zc - 0.090, zc + 0.090)                        # полка
        xw = sorted((s * (XI - 0.016), s * XI))
        HF._box(bm, xw[0], xw[1], y0 - 0.080, max(rb + 0.120, FRAME_SHELF_TOP + 0.040), zc - 0.090, zc + 0.090)   # стенка у внутренней боковины лонжерона
        for dz in (-0.080, 0.080):                                                              # косынки под полкой
            HF._prism_uv(bm, Vector((0.0, y0, zc + dz - 0.006)), Vector((s, 0, 0)), UP, Vector((0, 0, 1)),
                         HF._ccw([(REAR_X + 0.010, 0.0), (XI - 0.016, 0.0), (XI - 0.016, -0.080)]), 0.012)
        P("frame_engine_rear_bracket", "(рама) J3100-118001", bm, "steel", RHO_STEEL, False)
        bm = _new(); HF._prism_uv(bm, Vector((s * REAR_X, FRAME_SHELF_TOP, zc)), Vector((1, 0, 0)), Vector((0, 0, 1)), UP,
                                  HF._ccw(_rr(0.050, 0.095, 0.006)), RP_T, holes=[_circ(0.0, z - zc, 0.0105) for z in REAR_ZS])
        P("engine_mount_rear_plate", "561-01-61141", bm, "steel", RHO_STEEL, False)
        for z in REAR_ZS:
            cushion(Vector((s * REAR_X, FRAME_SHELF_TOP + RP_T, z)), REAR_CUSHION_H, 0.033, 0.037, "287-01-18340", "engine_mount_rear_cushion")
            bolt_stack(Vector((s * REAR_X, REAR_SHELF_TOP, z)))
    return out
