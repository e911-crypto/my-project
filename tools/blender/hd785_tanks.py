"""Топливный бак (D0100) и гидробак (H0100) Komatsu HD785-7 с креплением к раме.

Каталог: D0100-016001A (рис. 197), D0100-016002 (рис. 198), D0100-016007 (рис. 204), M3310-003001A (рис. 678) — топливный бак
561-04-81118 на правом борту; H0100-011001B (рис. 351), H0100-011026, H0100-011029A (рис. 379) — гидробак 561-84-8A561 на левом
борту. Размеры, источники и допущения: docs/measure/tanks_fuel_hydraulic.md (строки Б1…Б5, Г1…Г4).
Баки строятся сразу в осях сцены шасси (Blender: X = x машины, Y = −z, Z = y от грунта); точка входа — build_tanks(coll, M).

Как держится бак (для механика): бак висит на двух цапфах Ø80 в ложементах кронштейнов, прикрученных сквозь лонжерон; цапфу
прижимает крышка на двух болтах M20. Снизу бак упирается в резиновые подушки нижнего кронштейна — они гасят раскачивание.
Если ослабли болты крышки ложемента — цапфа стучит и разбивает ложемент; если разрушена нижняя подушка — бак качается на цапфах,
рвёт шланги и трубки.
Не построено в этом проходе: трубопроводы, клапаны и фильтры на гидробаке (рис. 353–381), топливные трубопроводы D0200,
клапан быстрой заправки (рис. 200), сливной кран (рис. 197, деталь A).
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402

RHO_ST, RHO_RB = 7850.0, 1200.0
X_RAIL_O, X_RAIL_I = HF.XO, HF.XI                  # наружная и внутренняя стенки лонжерона (0,89 / 0,67)
# ---- топливный бак [Б2…Б5] (мм): x — модуль расстояния от оси машины, знак борта задаётся s
FT = dict(s=-1, x0=1000.0, x1=1870.0, z0=-120.0, z1=1080.0, y0=860.0, y1=2160.0, t=6.0, r=40.0,
          trun=((-120.0, 2000.0, -1), (1080.0, 1800.0, 1)))        # цапфы: (z стенки, y оси, направление по z)
# ---- гидробак: размеры по мануалу SRU05913-00 стр. 220 (разрез A-A, виды спереди, сверху, сбоку; 2,1 мм/пкс) —
#      docs/measure/hydtank_audit_p220.md. Было 19.12 по изометриям: 0,50 × 0,57 × 1,23 м; стало 0,70 × 0,65 × 0,96 м.
HT = dict(s=1, x0=1000.0, x1=1700.0, z0=-120.0, z1=530.0, y0=970.0, y1=1930.0, t=6.0, r=30.0,
          trun=((-120.0, 1885.0, -1), (530.0, 1790.0, 1)))    # цапфы: передняя — рис. 351 (Z 1,79); задняя — ОЦЕНКА: гнездо ложемента над
                                                              # кронштейном цилиндра подъёма (верх Z 1,809, frame_hoist_bracket)
# Бак 19.12.2026, по которому 19.12 просверлены отверстия в лонжероне под сквозные болты ложементов (frame_weldment["tank_holes"]):
# плиты ложементов и их болты остаются на этих отверстиях, переносится только консоль с гнездом под цапфу.
HT_FRAME = dict(HT, x1=1500.0, z1=450.0, y1=2200.0, trun=((-120.0, 1960.0, -1), (450.0, 1900.0, 1)))
R_TR, L_TR = 40.0, 90.0                            # [Б4] цапфа Ø80 × 90


class _F:
    """Оси машины (x, z, y) мм → Blender; интерфейс p(), как у hd785_fuelpump_in.PF, для его помощников."""
    U, V, W = Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))

    @staticmethod
    def p(x, z=0.0, y=0.0):
        return Vector((x / 1000.0, -z / 1000.0, y / 1000.0))


P = _F()
X, Zf, Yu = P.U, P.V, P.W                           # x машины, z вперёд, y вверх — в Blender


def _obj(coll, M, tag, pn, bm, mat="steel", rho=RHO_ST, mass=None):
    o = HPI._obj(coll, M, tag, pn, bm, mat, rho)
    if mass is not None:
        o["mass"] = float(mass)
    return o


def _rrect(x0, x1, z0, z1, r, n=6):
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0.0), (x0 + r, z1 - r, 90.0), (x0 + r, z0 + r, 180.0), (x1 - r, z0 + r, 270.0)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def _prism(bm, poly, y0, y1, inv=False):
    """Призма: контур poly [(x, z)] мм, по высоте y0…y1. inv — грани наизнанку (поверхность полости)."""
    A = [bm.verts.new(P.p(x, z, y0)) for x, z in poly]; B = [bm.verts.new(P.p(x, z, y1)) for x, z in poly]
    n = len(poly); F = []
    for k in range(n):
        j = (k + 1) % n
        F.append(bm.faces.new((A[k], A[j], B[j], B[k])))
    F.append(bm.faces.new(A[::-1])); F.append(bm.faces.new(B))
    if inv:
        bmesh.ops.reverse_faces(bm, faces=F)


def _box(bm, x0, x1, z0, z1, y0, y1):
    _prism(bm, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1)


def _shell(bm, T, chamfer=None):
    """Сварной корпус бака: наружная оболочка и полость (стенка t). chamfer = (dx, dy) — скос верхней наружной кромки (гидробак)."""
    s = T["s"]; xa, xb = sorted((s * T["x0"], s * T["x1"])); t = T["t"]
    out = _rrect(xa, xb, T["z0"], T["z1"], T["r"]); inn = _rrect(xa + t, xb - t, T["z0"] + t, T["z1"] - t, max(T["r"] - t, 4.0))
    if chamfer is None:
        _prism(bm, out, T["y0"], T["y1"]); _prism(bm, inn, T["y0"] + t, T["y1"] - t, True)
        return
    dx, dy = chamfer; xo = s * T["x1"]                 # наружная стенка скошена в верхней части: профиль в плоскости x–y, выдавлен по z
    for (o, z0, z1, y0, y1, xi_, xo_) in ((0.0, T["z0"], T["z1"], T["y0"], T["y1"], s * T["x0"], xo),
                                         (t, T["z0"] + t, T["z1"] - t, T["y0"] + t, T["y1"] - t, s * (T["x0"] + t), s * (T["x1"] - t))):
        prof = [(xi_, y0), (xo_, y0), (xo_, y1 - dy), (xo_ - s * dx, y1), (xi_, y1)]
        A = [bm.verts.new(P.p(x, z0, y)) for x, y in prof]; B = [bm.verts.new(P.p(x, z1, y)) for x, y in prof]
        n = len(prof)
        F = []
        for k in range(n):
            j = (k + 1) % n
            F.append(bm.faces.new((A[k], A[j], B[j], B[k])))
        F.append(bm.faces.new(A[::-1])); F.append(bm.faces.new(B))
        if o:
            bmesh.ops.reverse_faces(bm, faces=F)


def _groove(bm, c, a, ri, ro, t0, t1):
    """Канавка под уплотнительное кольцо: вычитание кольца ri…ro (мм) на глубину t0…t1 вдоль a."""
    cut = bmesh.new(); HPI._ring(cut, c, a, ri, ro, t0, t1, 0.0); bmesh.ops.recalc_face_normals(cut, faces=cut.faces[:])
    SD.bool_bm(bm, cut); cut.free()


def _eye(bm, x, z, y, ax_z=True):
    """Рым: пластина 16 мм с отверстием Ø50, приварена к крыше."""
    pts = []
    for k in range(13):
        a = math.pi * k / 12
        pts.append((45.0 * math.cos(a), 55.0 + 45.0 * math.sin(a)))
    outl = [(45.0, 0.0)] + pts + [(-45.0, 0.0)]
    pt = (lambda t_, a, b: P.p(x + t_, z + a, y - 2.0 + b)) if ax_z else (lambda t_, a, b: P.p(x + a, z + t_, y - 2.0 + b))
    HPI._plate(bm, pt, -8.0, 8.0, outl, [((0.0, 55.0), 25.0)], 24)


def _tank_common(coll, M, T, tag, pn, fig, chamfer=None, mass=None, holes=(), extra=None, disc=None, eyes=None, baffles=None):
    """Корпус бака с цапфами (фланец-усилитель + палец), рымами и внутренними перегородками.
    disc — радиус круглой усилительной плиты цапфы (гидробак, рис. 351); без него — плита-«капля» до крыши (топливный бак, рис. 197).
    eyes — [(x, z, ax_z)] рымов на крыше; без него — 4 рыма по углам. baffles — [(z, верх, [(x, y, r) окон])]; без него — 2 на трети длины."""
    HW._fig(fig); s = T["s"]
    bm = bmesh.new(); _shell(bm, T, chamfer)
    for c, a, r, L in holes:                           # люки и резьбовые отверстия в стенках: (центр, ось, r мм, длина мм), до приварных деталей
        cut = SD._cyl_bm(c, a, r / 1000.0, L / 1000.0, 32); SD.bool_bm(bm, cut); cut.free()
    chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    print("TANK_SHELL %s: отверстий %d, хи %d (ожидаемо %d), non-manifold %d" % (tag, len(holes), chi, 4 - 2 * len(holes), nm))
    xm = _tr_x(T)
    for zf, yt, dz in T["trun"]:                       # цапфа: усилительная пластина 12 мм и палец Ø80 × 90 с фаской
        c = P.p(xm, zf, yt); a = Zf * dz
        if disc:                                       # круглая плита вокруг пальца (рис. 351); disc — радиус или (задняя, передняя)
            rd = disc[0 if dz < 0 else 1] if isinstance(disc, tuple) else disc
            outl = [(rd * math.cos(2 * math.pi * i / 48), min(rd * math.sin(2 * math.pi * i / 48), T["y1"] - yt - 2.0)) for i in range(48)]   # срез по крыше
        else:                                          # плита-«капля» от крыши вниз вокруг пальца (рис. 197): низ R 62, верх 260 мм у крыши
            outl = [(-130.0, T["y1"] - yt - 8.0), (-62.0 * 0.92, -62.0 * 0.39)] + [(62.0 * math.cos(math.radians(al)), 62.0 * math.sin(math.radians(al))) for al in range(-150, -29, 15)] + \
                   [(62.0 * 0.92, -62.0 * 0.39), (130.0, T["y1"] - yt - 8.0)]
        HPI._plate(bm, lambda t_, q, b, zf=zf, yt=yt, dz=dz: P.p(xm + q * dz * s, zf + dz * t_, yt + b), 0.0, 12.0, outl, [], 8)
        HPI._rev(bm, c, a, [(0, 12.0), (R_TR + 6.0, 12.0), (R_TR, 18.0), (R_TR, L_TR - 4.0), (R_TR - 4.0, L_TR), (0, L_TR)], 40)
    ins = 90.0
    if eyes is None:
        eyes = [(ex, ez, True) for ex, ez in ((T["x0"] + ins, T["z0"] + ins), (T["x1"] - ins - (chamfer[0] if chamfer else 0.0), T["z0"] + ins),
                                              (T["x0"] + ins, T["z1"] - ins), (T["x1"] - ins - (chamfer[0] if chamfer else 0.0), T["z1"] - ins))]
    for ex, ez, axz in eyes:
        _eye(bm, s * ex, ez, T["y1"], axz)
    t = T["t"]                                         # перегородки-успокоители с окнами
    if baffles is None:                                # ОЦЕНКА: рисунка внутреннего устройства нет
        baffles = []
        for k in (1, 2):
            hi = T["y1"] - t - 60.0 - (chamfer[1] if chamfer else 0.0)
            xc = (T["x0"] + T["x1"]) / 2
            baffles.append((T["z0"] + (T["z1"] - T["z0"]) * k / 3.0, hi, [(xc, T["y0"] + 300.0, 90.0), (xc, (T["y0"] + T["y1"]) / 2 + 150.0, 90.0)]))
    for zb, hi, wins in baffles:
        xa, xb = sorted((s * (T["x0"] + t - 0.5), s * (T["x1"] - t + 0.5)))
        outl = [(xa, T["y0"] + t + 40.0), (xb, T["y0"] + t + 40.0), (xb, hi), (xa, hi)]
        HPI._plate(bm, lambda t_, a, b, zb=zb: P.p(a, zb + t_, b), -2.0, 2.0, outl, [((s * wx, wy), wr) for wx, wy, wr in wins], 24)
    if extra:
        extra(bm)                                      # приварные бобышки, планки, площадки — в составе бака
    return _obj(coll, M, tag, pn, bm, "black", RHO_ST, mass)


def _merge(bm, part):
    me = bpy.data.meshes.new("tmp_part"); part.to_mesh(me); part.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def _tr_x(T):
    """Ось цапф: у внутренней (к раме) кромки бака (рис. 197: палец у края стенки) — 110 мм от внутренней стенки."""
    return T["s"] * (T["x0"] + 110.0)


HOIST_Z, HOIST_TOP = (-160.0, -125.0), 90.0          # щека кронштейна цилиндра подъёма по z и её верх над низом лонжерона (hd785_hoist, рис. 204)
HOIST_HOLES = []                                    # отверстия в кронштейне цилиндра подъёма под болты нижней опоры бака
FRAME_HOLES = []                                    # отверстия в стенках лонжерона под крепёж баков: (точка, ось, r, глубина), машинные оси, м


def _saddle_plate(T, k):
    """Плита ложемента на стенке лонжерона для цапфы k бака T: (z середины, низ, верх), мм."""
    zf, yt, dz = T["trun"][k]
    zc = zf + dz * (L_TR / 2 + 18.0)
    y_top, y_bot = HF.RAIL_TOP(zc / 1000.0) * 1000.0, HF.RAIL_BOT(zc / 1000.0) * 1000.0
    yb0, yb1 = max(y_bot + 30.0, yt - 300.0), min(y_top - 20.0, yt + 70.0)
    if zc - 110.0 < HOIST_Z[1] and zc + 110.0 > HOIST_Z[0]:                            # плита ложемента — над верхом кронштейна цилиндра подъёма (рис. 204)
        yb0 = max(yb0, HF.RAIL_BOT(HOIST_Z[1] / 1000.0) * 1000.0 + HOIST_TOP + 8.0); yb1 = min(y_top - 20.0, max(yb1, yb0 + 250.0))
    return zc, yb0, yb1


def _saddle(coll, M, T, k, pn_br, pn_cap, pn_bolt_cap, d_cap, n_through, pn_plate, tag, short_bolt=None, plate_at=None, notch=None):
    """Кронштейн-ложемент на наружной стенке лонжерона (плита 20 мм, консоль с U-образным гнездом под цапфу, 2 косынки),
    прижимная планка на 2 болтах сверху, сквозные болты 561-46-62570 с гайками и планкой внутри лонжерона. k — номер цапфы.
    plate_at = (z, низ, верх) — плита и сквозные болты на уже просверленных отверстиях лонжерона; консоль идёт к цапфе.
    notch = (по z, по высоте) — вырез угла внутренней планки (z max, низ), мм: обход кронштейна опоры КПП внутри рамы."""
    s = T["s"]; zf, yt, dz = T["trun"][k]
    xm = _tr_x(T); zc = zf + dz * (L_TR / 2 + 18.0)                                   # середина ложемента по длине цапфы
    xr = s * X_RAIL_O * 1000.0; R = R_TR + 0.3
    zp, yb0, yb1 = plate_at if plate_at else _saddle_plate(T, k)
    hs = [(zp - 68.0, yb1 - 45.0), (zp + 68.0, yb1 - 45.0), (zp - 68.0, yb0 + 45.0)][:n_through]    # болты по углам плиты, вне консоли (z ±30)
    sh = (zp + 68.0, yb0 + 45.0) if short_bolt else None
    za, zb = min(zp - 110.0, zc - 40.0), max(zp + 110.0, zc + 40.0)
    bm = bmesh.new()
    HPI._plate(bm, lambda t_, a, b: P.p(xr + s * t_, a, b), 0.0, 20.0, [(za, yb0), (zb, yb0), (zb, yb1), (za, yb1)],
               [(h, 11.0) for h in hs] + ([(sh, 11.0)] if sh else []), 20)                # плита на стенке лонжерона с отверстиями
    seat = bmesh.new()                                                                # консоль с U-образным гнездом: контур в плоскости x–y, выдавлен по z на 60 мм
    q = lambda dq: xm + s * dq
    top = yt + R + 1.0
    if yb0 + 10.0 > yt - 80.0:                                                        # цапфа ниже низа плиты: консоль спускается от плиты к гнезду
        outl = [(xr + s * 19.5, yb0 + 10.0), (q(-78.0), yt - 70.0), (q(78.0), yt - 70.0), (q(78.0), top), (q(R), top)] + \
               [(q(R * math.cos(-math.pi * i / 16)), yt + R * math.sin(-math.pi * i / 16)) for i in range(17)] + \
               [(q(-R), top), (q(-78.0), top), (xr + s * 19.5, min(yb1 - 5.0, top + 60.0))]
    else:
        outl = [(xr + s * 19.5, yb0 + 10.0), (q(78.0), yt - 70.0), (q(78.0), top), (q(R), top)] + \
               [(q(R * math.cos(-math.pi * i / 16)), yt + R * math.sin(-math.pi * i / 16)) for i in range(17)] + [(q(-R), top), (q(-78.0), top), (xr + s * 19.5, min(top, yb1 - 5.0))]
    HPI._plate(seat, lambda t_, a, b: P.p(a, zc + t_, b), -30.0, 30.0, outl, [], 8)
    for sg in (1, -1):                                                                # резьба M под болты прижимной планки
        SD.bool_bm(seat, SD._cyl_bm(P.p(q(sg * 60.0), zc, top - 20.0), Yu, (d_cap / 2 - 0.9) / 1000.0, 0.060, 20))
    _merge(bm, seat)
    _obj(coll, M, tag + "_bracket", pn_br, bm, "black")
    bm = bmesh.new()                                                                  # прижимная планка 156 × 60 × 22 с двумя отверстиями
    HPI._plate(bm, lambda t_, a, b: P.p(a, b, top + 0.2 + t_), 0.0, 22.0, sorted([(q(-78.0), zc - 30.0), (q(78.0), zc - 30.0)]) + sorted([(q(-78.0), zc + 30.0), (q(78.0), zc + 30.0)], reverse=True),
               [((q(sg * 60.0), zc), d_cap / 2 + 1.0) for sg in (1, -1)], 20)
    _obj(coll, M, tag + "_cap", pn_cap, bm, "black")
    for sg in (1, -1):                                                                # 2 болта с шайбами: сверху через планку в резьбу консоли
        b0 = P.p(q(sg * 60.0), zc, top + 22.2)
        bm = bmesh.new(); FST.ring_washer(bm, b0, Yu, d_cap / 2000.0 + 0.0005, d_cap / 1000.0 * 0.92, 0.004); _obj(coll, M, tag + "_washer", "01643-32060" if d_cap > 18 else "01643-31645", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 + Yu * 0.004, Yu, d_cap / 1000.0, (0.090 if d_cap > 18 else 0.075) - 0.040 + 0.012); _obj(coll, M, tag + "_bolt_cap", pn_bolt_cap, bm, "zinc")
    xi = s * X_RAIL_I * 1000.0
    for hz, hy in hs:                                                                 # сквозной болт: головка снаружи на плите, гайка с шайбой на планке внутри
        b0 = P.p(xr + s * 20.0, hz, hy)
        bm = bmesh.new(); FST.bolt(bm, b0, X * s, 0.020, 0.290); _obj(coll, M, tag + "_bolt_through", "561-46-62570", bm, "zinc")
        n0 = P.p(xi - s * 16.0, hz, hy)
        bm = bmesh.new(); FST.ring_washer(bm, n0, -X * s, 0.0105, 0.0185, 0.004); _obj(coll, M, tag + "_washer", "01643-32060", bm, "zinc")
        bm = bmesh.new(); FST.nut(bm, n0 - X * s * 0.004, -X * s, 0.020); _obj(coll, M, tag + "_nut", "01580-12016", bm, "zinc")
        FRAME_HOLES.append((Vector((xr / 1000.0, hy / 1000.0, hz / 1000.0)), Vector((-s, 0, 0)), 0.0105, (X_RAIL_O - X_RAIL_I) + 0.004))
    bm = bmesh.new()                                                                  # планка внутри лонжерона под гайки
    zz = [h[0] for h in hs]; yy = [h[1] for h in hs]
    za_, zb_, ya_, yb_ = min(zz) - 40.0, max(zz) + 40.0, min(yy) - 40.0, max(yy) + 40.0
    pin = [(za_, ya_)] + ([(zb_ - notch[0], ya_), (zb_ - notch[0], ya_ + notch[1]), (zb_, ya_ + notch[1])] if notch else [(zb_, ya_)]) + [(zb_, yb_), (za_, yb_)]
    HPI._plate(bm, lambda t_, a, b: P.p(xi - s * t_, a, b), 0.0, 16.0, pin,
               [(h, 11.0) for h in hs], 20)
    _obj(coll, M, tag + "_plate_in", pn_plate, bm, "black")
    if sh:                                                                            # короткий болт M20 × 65 в резьбу стенки лонжерона
        b0 = P.p(xr + s * 20.0, sh[0], sh[1])
        bm = bmesh.new(); FST.ring_washer(bm, b0, X * s, 0.0105, 0.0185, 0.004); _obj(coll, M, tag + "_washer", "01643-32060", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 + X * s * 0.004, X * s, 0.020, 0.065); _obj(coll, M, tag + "_bolt_short", short_bolt, bm, "zinc")
        FRAME_HOLES.append((Vector((xr / 1000.0, sh[1] / 1000.0, sh[0] / 1000.0)), Vector((-s, 0, 0)), 0.0091, 0.045))


def _fitting(bm, c, a, st, bore, n=24):
    """Штуцер / корпус крана одной замкнутой оболочкой: st = [(t мм, r мм, шестигранник?)] вдоль a от c, сквозной канал bore."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)

    def ring(t, r, hx):
        out = []
        for k in range(n):
            th = 2 * math.pi * k / n
            rr = r * math.cos(math.pi / 6) / math.cos((th % (math.pi / 3)) - math.pi / 6) if hx else r
            out.append(bm.verts.new(c + a * (t / 1000.0) + (u * math.cos(th) + v * math.sin(th)) * (rr / 1000.0)))
        return out
    O = [ring(t, r, h) for t, r, h in st]; I = [ring(st[0][0], bore, False), ring(st[-1][0], bore, False)]
    F = []
    for A, B in list(zip(O[:-1], O[1:])) + [(I[1], I[0]), (I[0], O[0]), (O[-1], I[1])]:
        for k in range(n):
            F.append(bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k])))
    bmesh.ops.recalc_face_normals(bm, faces=F)


def _hexfit(coll, M, tag, pn, c, a, L, d, bore, mat="zinc"):
    """Штуцер-ниппель: резьба d на L/3 в бобышку, шестигранник, наружная резьба."""
    bm = bmesh.new(); _fitting(bm, c, a, [(-L * 0.3, d / 2, False), (0.0, d / 2, False), (0.0, d * 0.82, True), (L * 0.3, d * 0.82, True), (L * 0.3, d / 2, False), (L * 0.7, d / 2, False)], bore)
    return _obj(coll, M, tag, pn, bm, mat)


def _ball_valve(coll, M, tag, pn, c, a, up, d=22.0):
    """Шаровой кран с рукояткой: корпус-шестигранник 80 мм вдоль a от c, рукоятка вдоль корпуса (открыт)."""
    bm = bmesh.new(); _fitting(bm, c, a, [(0.0, d * 0.75, True), (22.0, d * 0.75, True), (22.0, d * 0.95, False), (58.0, d * 0.95, False), (58.0, d * 0.75, True), (80.0, d * 0.75, True)], d * 0.36)
    a = Vector(a).normalized(); up = Vector(up).normalized(); w = a.cross(up)
    c0 = Vector(c) + a * 0.040 + up * (d * 0.95 / 1000.0)
    vs = [bm.verts.new(c0 + a * (q0 / 1000.0) + up * (q1 / 1000.0) + w * (q2 / 1000.0)) for q0 in (-9.0, 75.0) for q1 in (0.0, 9.0) for q2 in (-8.0, 8.0)]
    F = [bm.faces.new([vs[i] for i in f]) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    bmesh.ops.recalc_face_normals(bm, faces=F)
    return _obj(coll, M, tag, pn, bm, "zinc")


def _elbow(coll, M, tag, pn, c, a, b, d=22.0, mat="zinc"):
    """Угольник 90°: вход вдоль a от c (резьба в сопряжённую деталь), выход вдоль b."""
    import hd785_turbo_oil as HTO
    a = Vector(a).normalized(); b = Vector(b).normalized(); c = Vector(c)
    bm = bmesh.new(); HPI_pipe(bm, HTO._round([c, c + a * 0.030, c + a * 0.030 + b * 0.034], 0.012, 6), d / 2000.0, d * 0.36 / 1000.0)
    return _obj(coll, M, tag, pn, bm, mat)


def _oring(coll, M, tag, pn, c, a, R, r=1.0):
    bm = bmesh.new(); HPI._torus(bm, c, a, R, r); return _obj(coll, M, tag, pn, bm, "rubber", RHO_RB)


def _mbolt(coll, M, tag, pnb, pnw, base, a, d, L, tw=2.0):
    """Болт с шайбой: base — точка на опорной поверхности, a — наружу от неё."""
    a = Vector(a).normalized()
    bm = bmesh.new(); FST.ring_washer(bm, base, a, d / 2000.0 + 0.0005, d / 1000.0, tw / 1000.0); _obj(coll, M, tag + "_washer", pnw, bm, "zinc")
    bm = bmesh.new(); FST.bolt(bm, base + a * (tw / 1000.0), a, d / 1000.0, L / 1000.0); _obj(coll, M, tag + "_bolt", pnb, bm, "zinc")


def build_fuel_tank(coll, M):
    """Топливный бак по рис. 197 (бак, сливной кран, датчик), 198 (горловина, донные крышки, поддон), 199 (заборный кран),
    200 (сапун, быстрая заправка), 202 (штуцеры, клипсы, защитная планка), 204 (крепление), 678 (лестница).
    Места деталей на стенках сняты с рисунков в изометрии (docs/measure/tanks_fuel_hydraulic.md, строки Б6…Б20)."""
    import hd785_turbo_oil as HTO
    T = FT; s = T["s"]; xo = s * T["x1"]; xi = s * T["x0"]; N = X * s; Rr = -Zf            # N — наружу от борта, Rr — назад
    z0, y0, y1 = T["z0"], T["y0"], T["y1"]
    gz, gy = 220.0, 1471.0                                                            # [Б6] порт датчика уровня на наружной стенке
    qz, qy = 852.0, 1242.0                                                            # [Б7] круглая площадка Ø300 быстрой заправки
    cf = P.p(s * (T["x1"] - 135.0), z0 + 210.0, y1 - 4.0); af = (Yu * 0.94 + N * 0.34).normalized()   # [Б8] горловина у заднего наружного угла
    vx, vz = s * 1440.0, z0 + 156.0                                                   # [Б9] сапун на крыше
    px, pz = s * 1333.0, 598.0                                                        # [Б10] пробка и кронштейн на крыше
    dz_, dy_ = z0 + 60.0, 1290.0                                                      # [Б11] сливной кран: наружная стенка у заднего угла
    sx_, sy_ = s * 1600.0, 1000.0                                                     # [Б12] заборный кран: задняя стенка (ОЦЕНКА места)
    UN = ((s * 1540.0, 1690.0, 13.0, "02781-00315", "02896-61018", 8.0), (s * 1461.0, 1523.0, 16.0, "02781-00422", "02896-61012", 10.0))   # [Б13] штуцеры на задней стенке
    CL = [(s * 1287.0, 1250.0), (s * 1409.0, 1250.0), (s * 1548.0, 1250.0), (s * 1766.0, 1250.0), (s * 1766.0, 1100.0)]                   # [Б14] клипсы
    BAR = [(s * 1180.0, 1388.0), (s * 1450.0, 1388.0), (s * 1800.0, 1388.0)]          # [Б15] бобышки защитной планки на задней стенке
    PL = ((s * 1576.0, 629.0), (s * 1641.0, z0 + 140.0))                              # [Б16] донные люки
    xg, zg = s * (T["x0"] + 190.0), z0 + 150.0                                        # поддон-защита под задним внутренним углом (рис. 198)
    LZ, LY = (168.0, 599.0), (1310.0, 1895.0)                                         # [Б17] планки лестницы на наружной стенке
    mz, my = z0 + 313.0, y0 + 146.0                                                   # [Б18] площадка нижней опоры на внутренней стенке
    H = [(cf, af, 48.3, 80.0), (P.p(xo, gz, gy), X, 15.0, 30.0), (P.p(vx, vz, y1), Yu, 21.0, 30.0), (P.p(px, pz, y1), Yu, 6.0, 30.0),
         (P.p(xo, qz - 70.0, qy + 80.0), X, 12.0, 30.0), (P.p(xo, dz_, dy_), X, 8.0, 30.0), (P.p(sx_, z0, sy_), Zf, 10.0, 30.0)]
    H += [(P.p(xo, gz + sa * 26.0, gy + sb * 26.0), X, 2.5, 30.0) for sa in (1, -1) for sb in (1, -1)]
    H += [(P.p(ux, z0, uy), Zf, bo, 30.0) for ux, uy, d_, pn, po, bo in UN]
    for cx, cz in PL:
        H.append((P.p(cx, cz, y0), Yu, 80.0, 30.0))
        H += [(P.p(cx + 105.0 * math.cos(math.radians(60 * i)), cz + 105.0 * math.sin(math.radians(60 * i)), y0), Yu, 4.25, 30.0) for i in range(6)]

    def extra(bm):
        R = HPI._ring
        R(bm, P.p(xo, gz, gy), N, 60.0, 67.0, -0.3, 25.0, 1.0)                        # кольцо-ограждение датчика
        HPI._plate(bm, lambda t_, a, b: P.p(xo + s * t_, qz + a, qy + b), -0.3, 12.0, [(150.0 * math.cos(2 * math.pi * i / 48), 150.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                   [((-70.0, 80.0), 12.0)], 20)                                       # площадка Ø300 с резьбой под ниппель быстрой заправки
        R(bm, P.p(vx, vz, y1), Yu, 21.0, 36.0, -0.3, 12.0, 1.0)                       # бобышка сапуна
        R(bm, P.p(px, pz, y1), Yu, 6.0, 12.0, -0.3, 20.0, 1.0)                        # бобышка пробки
        for dq in (-28.0, 28.0):
            R(bm, P.p(px, pz + dq, y1), Yu, 4.25, 9.0, -0.3, 35.0, 1.0)               # стойки M10 кронштейна
        R(bm, P.p(xo, dz_, dy_), N, 8.0, 18.0, -0.3, 22.0, 1.0)                       # бобышка сливного крана
        R(bm, P.p(sx_, z0, sy_), Rr, 10.0, 22.0, -0.3, 25.0, 1.0)                     # бобышка заборного крана
        for a_, b_ in ((-45.0, 90.0), (45.0, 90.0), (-45.0, -90.0), (45.0, -90.0)):
            R(bm, P.p(sx_ + a_, z0, sy_ + b_), Rr, 5.1, 10.0, -0.3, 18.0, 1.0)        # бобышки M12 кожуха крана
        for ux, uy, d_, pn, po, bo in UN:
            R(bm, P.p(ux, z0, uy), Rr, bo, bo + 12.0, -0.3, 25.0, 1.0)
        for cx, cy in CL:
            R(bm, P.p(cx, z0, cy), Rr, 4.25, 9.0, -0.3, 20.0, 1.0)
        for cx, cy in BAR:
            R(bm, P.p(cx, z0, cy), Rr, 4.25, 9.0, -0.3, 50.0, 1.0)
        R(bm, P.p(xo, z0 + 200.0, 1388.0), N, 4.25, 9.0, -0.3, 50.0, 1.0)             # бобышка планки на наружной стенке
        for sx2, sz2 in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            R(bm, P.p(xg + sx2 * 120.0, zg + sz2 * 80.0, y0), -Yu, 5.1, 12.0, -0.3, 89.9, 1.0)   # бобышки M12 поддона-защиты
        for yy in LY:                                                                 # 4 резьбовые планки лестницы 30 × 140 × 20
            for zq in LZ:
                HPI._plate(bm, lambda t_, a, b, zq=zq, yy=yy: P.p(xo + s * t_, zq + a, yy + b), -0.3, 20.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)],
                           [((0.0, q), 5.1) for q in (-45.0, 0.0, 45.0)], 16)
        HPI._plate(bm, lambda t_, a, b: P.p(xi - s * t_, mz + a, my + b), -0.3, 28.0, [(-110.0, -50.0), (110.0, -50.0), (110.0, 50.0), (-110.0, 50.0)],
                   [((sa * 70.0, sb * 25.0), 7.1) for sa in (1, -1) for sb in (1, -1)], 16)   # площадка нижней опоры с резьбой M16 × 4 (рис. 198)

    _tank_common(coll, M, T, "fueltank", "561-04-81118", "D0100-016001A", mass=495.0, holes=H, extra=extra)
    # ---- рис. 198: горловина 4, 5, донные крышки 6–9, поддон-защита 1–3
    HW._fig("D0100-016002")
    bm = bmesh.new(); HPI._rev(bm, cf, af, [(42.0, 0.0), (48.0, 0.0), (48.0, 96.0), (55.0, 100.0), (55.0, 112.0), (42.0, 112.0)], 32, True)
    _obj(coll, M, "fueltank_filler_neck", "(горловина, в сборе 561-04-81118)", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, cf, af, [(38.0, -180.0), (41.0, -180.0), (41.0, 108.0), (38.0, 108.0)], 28, True); HPI._rev(bm, cf, af, [(0, -184.0), (41.0, -184.0), (41.0, -180.2), (0, -180.2)], 28)
    _obj(coll, M, "fueltank_strainer", "07056-18422", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cf, af, [(0, 112.5), (62.0, 112.5), (62.0, 138.0), (50.0, 150.0), (0, 150.0)], 12)
    _obj(coll, M, "fueltank_cap", "19M-04-11220", bm, "black")
    bm = bmesh.new(); HPI._ring(bm, cf, af, 42.0, 56.0, 112.05, 112.45, 0.05); _obj(coll, M, "fueltank_cap_gasket", "07050-21202", bm, "rubber", RHO_RB)
    for cx, cz in PL:
        cq = P.p(cx, cz, y0)
        bm = bmesh.new(); HPI._plate(bm, lambda t_, aa, b, cx=cx, cz=cz: P.p(cx + aa, cz + b, y0 - 10.0 + t_), 0.0, 10.0,
                                     [(125.0 * math.cos(2 * math.pi * i / 48), 125.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                     [((105.0 * math.cos(math.radians(60 * i)), 105.0 * math.sin(math.radians(60 * i))), 5.5) for i in range(6)], 16)
        _groove(bm, cq, -Yu, 90.4, 93.6, -1.0, 2.9)
        _obj(coll, M, "fueltank_bottom_plate", "428-04-11120", bm, "black")
        _oring(coll, M, "fueltank_oring", "07000-55200", cq - Yu * 0.00145, Yu, 92.0, 1.4)
        for i in range(6):
            _mbolt(coll, M, "fueltank_plate", "01010-81025", "01643-31032", P.p(cx + 105.0 * math.cos(math.radians(60 * i)), cz + 105.0 * math.sin(math.radians(60 * i)), y0 - 10.0), -Yu, 10.0, 25.0)
    bm = bmesh.new()
    HPI._plate(bm, lambda t_, a, b: P.p(xg + a, zg + b, y0 - 94.0 + t_), 0.0, 4.0, [(-150.0, -110.0), (150.0, -110.0), (150.0, 110.0), (-150.0, 110.0)],
               [((sx2 * 120.0, sz2 * 80.0), 6.6) for sx2 in (1, -1) for sz2 in (1, -1)], 16)
    for (x0_, x1_, z0_, z1_) in ((xg - 150.0, xg - 146.0, zg - 110.0, zg + 110.0), (xg + 146.0, xg + 150.0, zg - 110.0, zg + 110.0),
                                 (xg - 145.9, xg + 145.9, zg - 110.0, zg - 106.0), (xg - 145.9, xg + 145.9, zg + 106.0, zg + 110.0)):
        _box(bm, x0_, x1_, z0_, z1_, y0 - 89.9, y0 - 0.2)
    _obj(coll, M, "fueltank_guard", "561-89-81410", bm, "black")
    for sx2, sz2 in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        _mbolt(coll, M, "fueltank_guard", "01010-81225", "01643-31232", P.p(xg + sx2 * 120.0, zg + sz2 * 80.0, y0 - 94.0), -Yu, 12.0, 25.0, 2.5)
    # ---- рис. 197: датчик 8 с двумя поплавками, указатель 9, прокладка 10, винты 12; сливной кран (деталь A): угольник 2, кран 3, ниппель 4, шланг 6, хомут 7
    HW._fig("D0100-016001A")
    pt = lambda t_, a, b: P.p(xo + s * t_, gz + a, gy + b)
    bm = bmesh.new(); HPI._plate(bm, pt, 0.0, 1.5, [(-35.0, -35.0), (35.0, -35.0), (35.0, 35.0), (-35.0, 35.0)], [((0.0, 0.0), 14.2)] + [((sa * 26.0, sb * 26.0), 3.4) for sa in (1, -1) for sb in (1, -1)], 16)
    _obj(coll, M, "fueltank_gasket", "561-04-81410", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, pt, 1.5, 9.5, [(-35.0, -35.0), (35.0, -35.0), (35.0, 35.0), (-35.0, 35.0)], [((0.0, 0.0), 14.0)] + [((sa * 26.0, sb * 26.0), 3.4) for sa in (1, -1) for sb in (1, -1)], 16)
    HPI._rev(bm, P.p(xo, gz, gy), -N, [(0, -9.5), (14.0, -9.5), (14.0, 75.0), (0, 75.0)], 16)                       # корпус датчика сквозь фланец внутрь бака
    cr = P.p(xo, gz, gy) - N * 0.068                                                  # вертикальный шток с двумя поплавками (рис. 197)
    HPI._rev(bm, cr, Yu, [(0, -380.0), (4.0, -380.0), (4.0, -7.1), (0, -7.1)], 12); HPI._rev(bm, cr, Yu, [(0, 7.1), (4.0, 7.1), (4.0, 380.0), (0, 380.0)], 12)
    _obj(coll, M, "fueltank_level_sensor", "561-06-8A960", bm, "zinc")
    for q in (-355.0, 355.0):
        bm = bmesh.new(); HPI._ring(bm, cr, Yu, 4.1, 22.0, q - 25.0, q + 25.0, 3.0); _obj(coll, M, "fueltank_level_float", "(поплавок, в сборе 561-06-8A960)", bm, "black", 600.0)
    bm = bmesh.new(); HPI._rev(bm, P.p(xo, gz, gy), N, [(0, 9.6), (30.0, 9.6), (30.0, 30.0), (24.0, 34.0), (0, 34.0)], 32)
    _obj(coll, M, "fueltank_gauge", "561-06-8A950", bm, "black")
    for sa in (1, -1):
        for sb in (1, -1):
            b0 = P.p(xo + s * 9.5, gz + sa * 26.0, gy + sb * 26.0)
            bm = bmesh.new(); FST.ring_washer(bm, b0, N, 0.0032, 0.006, 0.0012); _obj(coll, M, "fueltank_washer", "01602-20619", bm, "zinc")
            bm = bmesh.new(); HPI._cap_screw(bm, b0 + N * 0.0012, N, 6.0, 20.0); _obj(coll, M, "fueltank_screw", "01252-70620", bm, "zinc")
    d0 = P.p(xo, dz_, dy_) + N * 0.022                                                # торец бобышки сливного крана
    _elbow(coll, M, "fueltank_drain_elbow", "561-04-82130", d0, N, -Yu)
    _oring(coll, M, "fueltank_oring", "07002-62034", d0, N, 9.5)
    v0 = d0 + N * 0.030 - Yu * 0.034
    _ball_valve(coll, M, "fueltank_drain_valve", "561-04-82121", v0, -Yu, N)
    _oring(coll, M, "fueltank_oring", "07002-62034", v0, Yu, 9.5); _oring(coll, M, "fueltank_oring", "07002-62034", v0 - Yu * 0.080, Yu, 9.5)
    n0 = v0 - Yu * 0.080
    bm = bmesh.new(); _fitting(bm, n0, -Yu, [(0.0, 16.0, True), (12.0, 16.0, True), (12.0, 9.5, False), (45.0, 9.5, False)], 6.0); _obj(coll, M, "fueltank_drain_nipple", "14X-04-21650", bm, "zinc")
    h0 = n0 - Yu * 0.014
    bm = bmesh.new(); HPI_pipe(bm, HTO._round([h0, h0 - Yu * 0.16, h0 - Yu * 0.16 - Zf * 0.12], 0.05, 8), 0.0135, 0.0096); _obj(coll, M, "fueltank_drain_hose", "22T-01-21160", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._ring(bm, h0 - Yu * 0.012, -Yu, 13.6, 15.2, 0.0, 10.0, 0.3); _obj(coll, M, "fueltank_drain_clamp", "07281-00197", bm, "zinc")
    # ---- рис. 199: заборный кран — ниппель 3, кран 2, угольник 1, кольца 4, кожух 5 на 4 болтах
    HW._fig("D0100-016003")
    s0 = P.p(sx_, z0, sy_) + Rr * 0.025
    _hexfit(coll, M, "fueltank_suction_nipple", "56B-43-17370", s0, Rr, 40.0, 20.0, 7.0)
    _oring(coll, M, "fueltank_oring", "07002-62034", s0, Rr, 11.5)
    s1 = s0 + Rr * 0.028
    _ball_valve(coll, M, "fueltank_suction_valve", "561-04-82121", s1, Rr, Yu)
    s2 = s1 + Rr * 0.080
    _elbow(coll, M, "fueltank_suction_elbow", "561-04-82130", s2, Rr, -N)
    bm = bmesh.new()                                                                  # кожух: П-образный лист 3 мм с лапками на 4 бобышках
    yk0, yk1, zk = sy_ - 70.0, sy_ + 70.0, z0 - 185.0
    for (xa, xb, za, zb, ya, yb) in ((sx_ - 60.0, sx_ + 60.0, zk, zk + 3.0, yk0, yk1), (sx_ - 60.0, sx_ + 60.0, zk + 3.0, z0 - 21.0, yk1 - 3.0, yk1), (sx_ - 60.0, sx_ + 60.0, zk + 3.0, z0 - 21.0, yk0, yk0 + 3.0)):
        _box(bm, xa, xb, za, zb, ya, yb)
    HPI._plate(bm, lambda t_, a, b: P.p(sx_ + a, z0 - 21.0 + t_, sy_ + b), 0.0, 3.0, [(-60.0, 70.0), (60.0, 70.0), (60.0, 108.0), (-60.0, 108.0)], [((-45.0, 90.0), 6.6), ((45.0, 90.0), 6.6)], 12)
    HPI._plate(bm, lambda t_, a, b: P.p(sx_ + a, z0 - 21.0 + t_, sy_ + b), 0.0, 3.0, [(-60.0, -108.0), (60.0, -108.0), (60.0, -70.0), (-60.0, -70.0)], [((-45.0, -90.0), 6.6), ((45.0, -90.0), 6.6)], 12)
    _obj(coll, M, "fueltank_suction_cover", "561-04-81271", bm, "black")
    for a_, b_ in ((-45.0, 90.0), (45.0, 90.0), (-45.0, -90.0), (45.0, -90.0)):
        _mbolt(coll, M, "fueltank_suction_cover", "01010-81220", "01643-31232", P.p(sx_ + a_, z0 - 21.0, sy_ + b_), Rr, 12.0, 20.0, 2.5)
    # ---- рис. 200: сапун 1 на крыше, пробка 2, кронштейн 5 на 2 болтах, ниппель быстрой заправки 3 с колпачком 4
    HW._fig("D0100-016004A")
    v_ = P.p(vx, vz, y1 + 12.0)
    bm = bmesh.new(); _fitting(bm, v_, Yu, [(-30.0, 20.5, False), (0.0, 20.5, False), (0.0, 32.0, True), (16.0, 32.0, True), (16.0, 27.0, False), (95.0, 27.0, False), (95.0, 34.0, False), (135.0, 34.0, False), (140.0, 28.0, False)], 8.0)
    _obj(coll, M, "fueltank_vent", "21T-04-31130", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, v_, Yu, [(0, 140.2), (20.0, 140.2), (20.0, 150.0), (0, 150.0)], 6); _obj(coll, M, "fueltank_vent_cap", "21T-04-31170", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, P.p(px, pz, y1 + 20.0), Yu, [(0, -14.0), (5.9, -14.0), (5.9, 0.1), (11.0, 0.1), (11.0, 9.0), (0, 9.0)], 6); _obj(coll, M, "fueltank_plug", "07042-70312", bm, "zinc")
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(px + a, pz + b, y1 + 35.0 + t_), 0.0, 3.0, [(-30.0, -45.0), (45.0, -45.0), (45.0, 45.0), (-30.0, 45.0)], [((0.0, -28.0), 5.5), ((0.0, 28.0), 5.5)], 12)
    _box(bm, px + 42.0, px + 45.0, pz - 45.0, pz + 45.0, y1 + 5.0, y1 + 34.9); _obj(coll, M, "fueltank_plug_cover", "561-04-83110", bm, "black")
    for dq in (-28.0, 28.0):
        _mbolt(coll, M, "fueltank_plug_cover", "01010-81020", "01643-31032", P.p(px, pz + dq, y1 + 38.0), Yu, 10.0, 20.0)
    q0 = P.p(xo, qz - 70.0, qy + 80.0) + N * 0.012
    bm = bmesh.new(); _fitting(bm, q0, N, [(-12.0, 11.8, False), (0.0, 11.8, False), (0.0, 22.0, True), (14.0, 22.0, True), (14.0, 15.0, False), (48.0, 15.0, False), (48.0, 18.0, False), (60.0, 18.0, False)], 8.0)
    _obj(coll, M, "fueltank_quick_nipple", "561-98-8A120", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, q0, N, [(0, 61.0), (18.5, 61.0), (18.5, 30.0), (24.0, 30.0), (24.0, 68.0), (0, 68.0)], 24); _obj(coll, M, "fueltank_quick_cap", "561-98-8A130", bm, "black")
    # ---- рис. 202: штуцеры 8, 11 с кольцами, 5 клипс на болтах, защитная планка 1 на 4 болтах
    HW._fig("D0100-016006")
    for ux, uy, d_, pn, po, bo in UN:
        u0 = P.p(ux, z0, uy) + Rr * 0.025
        _hexfit(coll, M, "fueltank_union", pn, u0, Rr, 42.0, 2 * bo + 1.8, bo - 2.0)
        _oring(coll, M, "fueltank_oring", "07002-62034", u0, Rr, bo + 4.0); _oring(coll, M, "fueltank_oring", po, u0 + Rr * 0.0294, Rr, bo + 1.0)
    for cx, cy in CL:
        c0 = P.p(cx, z0, cy) + Rr * 0.020
        bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b, cx=cx, cy=cy: P.p(cx + a, z0 - 20.0 - t_, cy + b), 0.0, 1.6, [(-10.0, -10.0), (10.0, -10.0), (10.0, 14.0), (-10.0, 14.0)], [((0.0, 0.0), 5.5)], 12)
        HPI._ring(bm, P.p(cx - 8.0, z0 - 30.0, cy + 24.0), X, 8.0, 9.6, 0.0, 16.0, 0.2)
        _obj(coll, M, "fueltank_clip", "04434-50610", bm, "zinc")
        _mbolt(coll, M, "fueltank_clip", "01010-81016", "01643-31032", c0 + Rr * 0.0016, Rr, 10.0, 16.0)
    bm = bmesh.new()                                                                  # планка-уголок 60 × 60 × 4 вдоль задней стенки с заходом на наружную
    xa, xb = sorted((s * 1150.0, xo + s * 54.0))
    _box(bm, xa, xb, z0 - 54.0, z0 - 50.0, 1358.0, 1418.0); _box(bm, xa, xb, z0 - 110.0, z0 - 54.1, 1358.0, 1362.0)
    HPI._plate(bm, lambda t_, a, b: P.p(xo + s * (50.0 + t_), a, b), 0.0, 4.0, [(z0 - 49.9, 1358.0), (z0 + 240.0, 1358.0), (z0 + 240.0, 1418.0), (z0 - 49.9, 1418.0)], [((z0 + 200.0, 1388.0), 5.5)], 12)
    cut = bmesh.new()
    for cx, cy in BAR:
        me_ = SD._cyl_bm(P.p(cx, z0 - 52.0, cy), Zf, 0.0055, 0.02, 16); _merge(cut, me_)
    SD.bool_bm(bm, cut); cut.free()
    _obj(coll, M, "fueltank_pipe_cover", "561-04-81322", bm, "black")
    for cx, cy in BAR:
        _mbolt(coll, M, "fueltank_pipe_cover", "01010-81020", "01643-31032", P.p(cx, z0 - 54.0, cy), Rr, 10.0, 20.0)
    _mbolt(coll, M, "fueltank_pipe_cover", "01010-81020", "01643-31032", P.p(xo + s * 54.0, z0 + 200.0, 1388.0), N, 10.0, 20.0)
    # ---- рис. 204: ложементы цапф, нижняя опора на кронштейне цилиндра подъёма
    HW._fig("D0100-016007")
    _saddle(coll, M, T, 1, "561-04-81120", "561-04-81160", "01010-62090", 20.0, 2, "561-04-81230", "fueltank")
    _saddle(coll, M, T, 0, "561-04-81131", "561-04-81160", "01010-62090", 20.0, 3, "561-04-81221", "fueltank", short_bolt="01010-82065",
            notch=(160.0, 90.0))   # правый кронштейн опоры КПП frame_tx_bracket_rear: |X| 0,44…0,67, Y ≤ 0,229, Z ≤ 1,901 (21.12)
    zh = HOIST_Z[1]                                                                   # передняя грань кронштейна цилиндра подъёма
    xb_ = s * 925.0; yb_ = (my - 30.0, my + 30.0)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(a, zh + t_, b), 0.0, 10.0, sorted([(s * 995.0, my - 65.0), (s * 895.0, my - 65.0)]) + sorted([(s * 995.0, my + 65.0), (s * 895.0, my + 65.0)], reverse=True),
                                 [((xb_, q), 9.6) for q in yb_], 16)
    _obj(coll, M, "fueltank_lower_plate", "561-04-81251", bm, "black")
    bm = bmesh.new()                                                                  # кронштейн 11: фланец к кронштейну цилиндра, плечо вдоль бака к площадке, ребро
    HPI._plate(bm, lambda t_, a, b: P.p(a, zh + 10.0 + t_, b), 0.0, 16.0, sorted([(s * 995.0, my - 65.0), (s * 895.0, my - 65.0)]) + sorted([(s * 995.0, my + 65.0), (s * 895.0, my + 65.0)], reverse=True),
               [((xb_, q), 9.6) for q in yb_], 16)
    HPI._plate(bm, lambda t_, a, b: P.p(xi - s * (28.0 + t_), a, b), 0.0, 16.0, [(zh + 26.1, my - 50.0), (mz + 110.0, my - 50.0), (mz + 110.0, my + 50.0), (zh + 26.1, my + 50.0)],
               [((mz + sa * 70.0, my + sb * 25.0), 8.6) for sa in (1, -1) for sb in (1, -1)], 16)
    _obj(coll, M, "fueltank_lower_bracket", "561-04-81241", bm, "black")
    for sa in (1, -1):
        for sb in (1, -1):
            _mbolt(coll, M, "fueltank_lower", "01010-61645", "01643-31645", P.p(xi - s * 44.0, mz + sa * 70.0, my + sb * 25.0), -N, 16.0, 45.0, 3.0)
    for q in yb_:                                                                     # болты 15 сквозь подушки 12, фланец, плиту 13 в кронштейн цилиндра подъёма
        b0 = P.p(xb_, zh + 26.0, q)
        bm = bmesh.new(); HPI._ring(bm, b0, Zf, 9.3, 26.0, 0.1, 20.0, 2.0); _obj(coll, M, "fueltank_cushion", "287-01-18340", bm, "rubber", RHO_RB)
        _mbolt(coll, M, "fueltank_lower_frame", "01011-81800", "01643-31845", b0 + Zf * 0.020, Zf, 18.0, 100.0, 3.0)
        HOIST_HOLES.append((Vector((xb_ / 1000.0, q / 1000.0, zh / 1000.0)), Vector((0, 0, -1)), 0.0081, 0.040))
    # ---- лестница (рис. 678): дуга из трубы Ø34 на 4 лапах, две ступени
    HW._fig("M3310-003001A")
    xl = xo + s * 110.0; yl0, yl1 = y0 - 330.0, LY[1] + 200.0
    bm = bmesh.new()
    HPI_pipe(bm, HTO._round([P.p(xl, LZ[0], yl0), P.p(xl, LZ[0], yl1), P.p(xl, LZ[1], yl1), P.p(xl, LZ[1], yl0)], 0.09, 8), 0.017, 0.0135)
    for yy in LY:
        for zq in LZ:
            HPI._plate(bm, lambda t_, a, b, zq=zq, yy=yy: P.p(xo + s * (20.0 + t_), zq + a, yy + b), 0.0, 8.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)],
                       [((0.0, q), 6.6) for q in (-45.0, 0.0, 45.0)], 16)
            xa, xb = sorted((xo + s * 27.5, xl - s * 16.0))
            for dq in (-22.5, 22.5):
                _box(bm, xa, xb, zq - 14.0, zq + 14.0, yy + dq - 5.0, yy + dq + 5.0)
    for yy in (y0 - 300.0, y0 + 60.0):                                                # ступени (просечной лист упрощён до плиты)
        xa, xb = sorted((xl - s * 20.0, xl + s * 110.0)); _box(bm, xa, xb, LZ[0] + 18.0, LZ[1] - 18.0, yy, yy + 30.0)
    _obj(coll, M, "fueltank_ladder", "561-54-8A984", bm, "black")
    for yy in LY:
        for zq in LZ:
            for q in (-45.0, 0.0, 45.0):
                _mbolt(coll, M, "fueltank_ladder", "01010-D1230", "01643-71232", P.p(xo + s * 28.0, zq, yy + q), N, 12.0, 30.0, 2.5)


def HPI_pipe(bm, pts, ro, ri, seg=16):
    import hd785_fuelpump as HFP
    HFP._pipe(bm, pts, ro, ri, seg)


FU = dict(R=100.0, Ri=96.0, H=550.0, lug=(120.0, 400.0), lug_t=26.0, holes=(150.0, 260.0, 370.0), el=(42.0, 75.0, 30.0, 480.0),
          head=[(-112.0, -112.0), (87.0, -112.0), (112.0, -87.0), (112.0, 57.0), (57.0, 112.0), (-112.0, 112.0)],
          bolts=[(-95.0, 95.0), (85.0, -92.0)])
# head — фланец корпуса и крышка 10 в плане (a — наружу от бака по X, b — вперёд): квадрат 224 × 224 со срезанными наружными
# углами (передний 55 мм, задний 25 мм — у болта); bolts — 2 болта 11 по диагонали: передний внутренний и задний наружный углы (наложение на вид сверху стр. 220: головка
# X 1,581…1,806 при оси X 1,694; болты (−96; +96) и (+86; −90) мм от оси, ±5).
# Фильтр поз. 5 стр. 220 (561-60-80201): корпус Ø200 (вид спереди 97 пкс × 2,1), низ Z 1,20, верх пробки Z 1,80 (виды сбоку и спереди);
# головки — вид сверху: X 1,585…1,83, Y −1,03…−0,81 / −0,79…−0,57; лапа на корпусе Z 1,32…1,60
# (вид спереди); элемент 07063-51210 — длина 450, Ø150 (komatsu.com). Остальное — ОЦЕНКА по рис. 352.


def _filter_unit(coll, M, tag, c, cover_pn, case_pn, plate_x, s):
    """Фильтр гидробака 561-60-80201 (рис. 352): корпус 4 с фланцем и лапой, сетчатый стакан 5, элемент 6, клапан 7, пружина 8,
    кольцо 9, крышка 10 на 2 болтах 11 с шайбами 12, пробка 13. c — центр дна корпуса (Blender, м); ось вверх. Размеры — FU."""
    R, Ri, H = FU["R"], FU["Ri"], FU["H"]
    head = [(s * a, b) for a, b in FU["head"]]; head = head if s > 0 else head[::-1]
    bl = [(s * a, b) for a, b in FU["bolts"]]
    bm = bmesh.new()
    HPI._rev(bm, c, Yu, [(Ri, 6.0), (Ri, H), (R, H), (R, 0.0), (30.0, 0.0), (30.0, -40.0), (24.0, -40.0), (24.0, 6.0)], 48, True)
    HPI._plate(bm, lambda t_, a, b: c + X * (a / 1000.0) + Zf * (b / 1000.0) + Yu * ((H + t_) / 1000.0), 0.0, 16.0, head, [((0.0, 0.0), Ri)] + [(q, 6.0) for q in bl], 48)
    cx = c.x * 1000.0; cz = -c.y * 1000.0; cy = c.z * 1000.0
    xa, xb = sorted((plate_x, cx - s * (R - 2.0)))                                    # лапа к вертикальной плите полки бака, резьба M12 × 3
    HPI._plate(bm, lambda t_, a, b: P.p(xa + t_, cz + a, cy + b), 0.0, xb - xa, [(-30.0, FU["lug"][0]), (30.0, FU["lug"][0]), (30.0, FU["lug"][1]), (-30.0, FU["lug"][1])],
               [((0.0, q), 5.1) for q in FU["holes"]], 12)
    _obj(coll, M, tag + "_case", case_pn, bm, "black")
    bm = bmesh.new(); HPI._rev(bm, c, Yu, [(0, 18.0), (70.0, 18.0), (70.0, 28.0), (30.0, 28.0), (30.0, 150.0), (0, 150.0)], 32); _obj(coll, M, tag + "_strainer", "56B-60-17120", bm, "zinc")
    e0, e1_, ea, eb = FU["el"]
    bm = bmesh.new(); HPI._rev(bm, c, Yu, [(e0, ea), (e1_, ea), (e1_, eb), (e0, eb)], 40, True); _obj(coll, M, tag + "_element", "07063-51210", bm, "bronze", 900.0)
    bm = bmesh.new(); HPI._rev(bm, c, Yu, [(0, eb + 1.0), (e1_ - 2.0, eb + 1.0), (e1_ - 2.0, eb + 12.0), (20.0, eb + 12.0), (20.0, eb + 30.0), (0, eb + 30.0)], 40); _obj(coll, M, tag + "_valve", "07069-15560", bm, "zinc")
    bm = bmesh.new(); HPI._helix(bm, c + Yu * ((eb + 12.1) / 1000.0), Yu, 0.050, 0.003, (H + 15.9 - eb - 12.1) / 1000.0, 3.5); _obj(coll, M, tag + "_spring", "07069-34080", bm, "steel")   # от тарелки клапана до крышки
    ct = c + Yu * ((H + 16.0) / 1000.0)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: ct + X * (a / 1000.0) + Zf * (b / 1000.0) + Yu * (t_ / 1000.0), 0.0, 14.0,
                                 head, [((0.0, 0.0), 4.4)] + [(q, 7.6) for q in bl], 16)
    _groove(bm, ct, Yu, Ri + 1.0, Ri + 4.2, -1.0, 2.9)
    _obj(coll, M, tag + "_cover", cover_pn, bm, "black")
    _oring(coll, M, tag + "_oring", "07000-F5190", ct + Yu * 0.00145, Yu, Ri + 2.6, 1.4)
    for qa, qb in bl:
        _mbolt(coll, M, tag + "_cover", "01010-81440", "01643-31445", ct + X * (qa / 1000.0) + Zf * (qb / 1000.0) + Yu * 0.014, Yu, 14.0, 40.0, 3.0)
    bm = bmesh.new(); HPI._rev(bm, ct, Yu, [(0, 2.0), (4.3, 2.0), (4.3, 14.1), (9.0, 14.1), (9.0, 22.0), (0, 22.0)], 6); _obj(coll, M, tag + "_plug", "07042-80108", bm, "zinc")
    for q in FU["holes"]:                                                             # болты 14 с шайбами 15 через вертикальную плиту в лапу корпуса
        _mbolt(coll, M, tag + "_mount", "01010-81235", "01643-31232", P.p(plate_x - s * 12.0, cz, cy + q), -X * s, 12.0, 35.0, 2.5)


def build_hyd_tank(coll, M):
    """Гидробак по рис. 351 (бак, фильтр-сетка под шестигранной крышкой, сапун, указатель, донная крышка с подогревателями, сливной
    клапан), 352 (заливной фильтр, кронштейны, два фильтра 561-60-80201 с внутренними деталями, угольники), 376 (крышка заливной
    горловины), 379 (крепление). Вид рисунков — спереди-снаружи: левая грань рисунка — передняя стенка бака, правая — наружная."""
    T = HT; s = T["s"]; xo = s * T["x1"]; xi = s * T["x0"]; N = X * s; Fr = Zf
    z0, z1, y0, y1 = T["z0"], T["z1"], T["y0"], T["y1"]; zm = (z0 + z1) / 2
    # Места — по стр. 220 (docs/measure/hydtank_audit_p220.md, «Места деталей бака»), z = −Y машины, мм.
    ch = (230.0, 255.0)                                                               # скос верхней наружной кромки: разрез A-A 229 × 256 (300 dpi, 2,1 мм/пкс)
    cq = (s * 1190.0, 390.0)                                                          # крышка с сапуном поз. 6: вид сверху X 1,19, Y −0,39
    n = (N * ch[1] + Yu * ch[0]).normalized(); e1 = n.cross(Zf).normalized()
    cs = P.p(s * (T["x1"] - ch[0] / 2), 0.0, y1 - ch[1] / 2)                          # фильтр поз. 1 на скосе: разрез A-A по Y 0 идёт через его ось
    cr_ = cs + Zf * 0.260                                                             # патрубок у крышки фильтра: вид сбоку Y −0,30…−0,22
    cb = (s * 1360.0, 315.0); gy = y0 + 460.0                                         # донная крышка: вид сбоку Y −0,43…−0,20; щуп поз. 3: Z 1,43
    Lc = math.hypot(*ch); fb = P.p(s * (T["x1"] - 60.0 * ch[0] / Lc), 450.0, y1 - ch[1] + 60.0 * ch[1] / Lc); NK = 80.0   # горловина поз. 2 на скосе в 60 мм от нижнего края: Y −0,45; патрубок 80 — ОЦЕНКА
    dzv, dyv = 50.0, y0 + 45.0                                                        # сливной клапан поз. 4 (деталь C рис. 351): Y −0,05
    PB = [(s * bx, bz) for bx in (1070.0, 1360.0) for bz in (-50.0, 250.0)]           # 4 бобышки кронштейна 561-60-81130: вид сверху X 1,07 / 1,36, Y +0,05 / −0,25
    EL = ((s * 1380.0, 1870.0, 6.0, "02783-10210", "07002-61423", "02896-61008", 18.0), (s * 1400.0, 1690.0, 8.0, "02783-10315", "07002-62034", "02896-61009", 24.0))   # круглые бобышки рис. 351
    ysh = y0 + 430.0; xpl = s * 1558.0                                                # полка: вид спереди стр. 220 Z 1,37 (рис. 351: 1,39); вертикальная плита
    FZ = (z1 + 138.0, z1 + 390.0); fxc = xpl + s * (12.0 + FU["lug_t"] + FU["R"] - 2.0)   # оси фильтров: Y −0,668 / −0,92 (наложение на вид сверху)
    ZB3 = (720.0, 1010.0, 750.0)                                                      # кронштейн 561-60-81141 с клапаном рулевого — на месте 19.12 (клапан в сцене)
    mz, my = z0 + 200.0, y0 + 100.0                                                   # площадка нижней опоры на внутренней стенке
    H = [(P.p(cq[0], cq[1], y1), Yu, 55.0, 30.0), (P.p(cb[0], cb[1], y0), Yu, 55.0, 30.0), (cs, n, 70.0, 40.0), (cr_, n, 34.0, 40.0),
         (P.p(xo, zm + 10.0, gy), X, 24.5, 30.0), (fb, n, 28.3, 30.0), (P.p(xo, dzv, dyv), X, 8.0, 30.0)]
    for cc, yy in ((cq, y1), (cb, y0)):
        H += [(P.p(cc[0] + 78.0 * math.cos(math.radians(60 * i + 30)), cc[1] + 78.0 * math.sin(math.radians(60 * i + 30)), yy), Yu, 5.1, 30.0) for i in range(6)]
    H += [(cs + Zf * (sg * 0.088), n, 6.0, 40.0) for sg in (1, -1)]
    H += [(P.p(bx, bz, y1), Yu, 5.1, 30.0) for bx, bz in PB]
    H += [(P.p(xo, dzv + q, dyv), X, 4.25, 30.0) for q in (-32.0, 32.0)]
    H += [(P.p(ex, z1, ey), Zf, bo, 30.0) for ex, ey, bo, *_ in EL]

    def extra(bm):
        R = HPI._ring
        R(bm, cr_, n, 34.0, 40.0, -0.3, 80.0, 1.0)                                    # патрубок на скошенной грани
        R(bm, fb, n, 28.3, 40.0, -0.3, NK, 1.0)                                       # горловина заливная на скосе
        for bx, bz in PB:
            R(bm, P.p(bx, bz, y1), Yu, 5.1, 12.0, -0.3, 23.0, 1.0)
        for ex, ey, bo, *_ in EL:
            R(bm, P.p(ex, z1, ey), Fr, bo, bo + 12.0, -0.3, 25.0, 1.0)
        xa, xb = sorted((xi + s * 10.0, xpl))                                         # полка 12 мм с окнами под трубы и резьбой M12 × 2
        HPI._plate(bm, lambda t_, a, b: P.p(a, b, ysh + t_), 0.0, 12.0, [(xa, z1 - 0.3), (xb, z1 - 0.3), (xb, 860.0), (xa, 860.0)],   # передний край — как 19.12: болты клапана рулевого под кронштейном 3 — за ним
                   [((s * 1100.0, 560.0), 22.0), ((s * 1220.0, 650.0), 22.0), ((s * 1080.0, ZB3[2]), 5.1), ((s * 1250.0, ZB3[2]), 5.1)], 20)
        xa, xb = sorted((xpl, xpl + s * 12.0))                                        # вертикальная плита Z 1,15…1,62 (рис. 351, лапы фильтров Z 1,32…1,60)
        cy = 1200.0
        HPI._plate(bm, lambda t_, a, b: P.p(xa + t_, a, b), 0.0, 12.0, [(z1 - 0.3, 1150.0), (z1 + 440.0, 1150.0), (z1 + 440.0, 1620.0), (z1 - 0.3, 1620.0)],
                   [((fz_, cy + q), 6.6) for fz_ in FZ for q in FU["holes"]] + [((z1 + 270.0, 1270.0), 22.0)], 16)
        for bx, by in ((s * 1110.0, 1510.0), (s * 1300.0, 1520.0)):                   # 2 планки под клипсы на передней стенке (рис. 351: X 1,11 / 1,30, Z 1,51)
            HPI._plate(bm, lambda t_, a, b, bx=bx, by=by: P.p(bx + a, z1 + t_, by + b), -0.3, 20.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)], [((0.0, q), 4.25) for q in (-45.0, 45.0)], 12)
        for bx, by in ((s * 1305.0, 1820.0), (s * 1437.0, 1827.0)):                   # 2 бобышки с двумя отверстиями M10 у верха передней стенки (рис. 351) — размер ОЦЕНКА
            HPI._plate(bm, lambda t_, a, b, bx=bx, by=by: P.p(bx + a, z1 + t_, by + b), -0.3, 25.0, [(-30.0, -14.0), (30.0, -14.0), (30.0, 14.0), (-30.0, 14.0)], [((q, 0.0), 4.25) for q in (-16.0, 16.0)], 12)
        HPI._plate(bm, lambda t_, a, b: P.p(xi - s * t_, mz + a, my + b), -0.3, 34.0, [(-110.0, -50.0), (110.0, -50.0), (110.0, 50.0), (-110.0, 50.0)],
                   [((sa * 70.0, sb * 25.0), 9.1) for sa in (1, -1) for sb in (1, -1)], 16)   # площадка нижней опоры, резьба M20 × 4

    # рымы по рис. 351: передний внутренний и задний наружный углы крыши, плоскость — вдоль борта; задний — вне кронштейна 81130
    eyes = [(1050.0, z1 - 50.0, True), (1430.0, z0 + 90.0, True)]
    # перегородки (ОЦЕНКА; разрез A-A показывает перегородку с окнами за плоскостью Y 0): вне накладки порта всасывания (Y −0,245…−0,065),
    # подогревателей (Y −0,33…−0,30) и фильтра поз. 1 (задняя — ниже его конца, Z ≤ 1,47)
    baffles = [(-60.0, 1470.0, [(1200.0, 1240.0, 90.0), (1500.0, 1240.0, 90.0)]),
               (280.0, y1 - T["t"] - 60.0 - ch[1], [(1350.0, 1200.0, 90.0), (1350.0, y1 - T["t"] - 60.0 - ch[1] - 150.0, 90.0)])]
    _tank_common(coll, M, T, "hydtank", "561-84-8A561", "H0100-011001B", chamfer=ch, holes=H, extra=extra, disc=(70.0, 100.0), eyes=eyes, baffles=baffles)
    # ---- рис. 351: крышка 16 с сапуном 13–15, кольцо 17, 6 болтов 18 с шайбами 19
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(cq[0] + a, cq[1] + b, y1 + t_), 0.0, 12.0,
                                 [(95.0 * math.cos(2 * math.pi * i / 48), 95.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                 [((0.0, 0.0), 14.0)] + [((78.0 * math.cos(math.radians(60 * i + 30)), 78.0 * math.sin(math.radians(60 * i + 30))), 6.6) for i in range(6)], 16)
    c0 = P.p(cq[0], cq[1], y1)
    _groove(bm, c0, Yu, 64.4, 67.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_cover_top", "569-60-81131", bm, "black")
    _oring(coll, M, "hydtank_oring", "07000-B2140", c0 + Yu * 0.00145, Yu, 66.0, 1.4)
    bm = bmesh.new(); HPI._rev(bm, c0, Yu, [(0, -20.0), (13.5, -20.0), (13.5, 12.1), (22.0, 12.1), (22.0, 24.0), (16.0, 26.0), (16.0, 40.0), (0, 40.0)], 6)
    _obj(coll, M, "hydtank_breather", "566-60-15362", bm, "zinc")
    bm = bmesh.new(); HPI._ring(bm, c0, Yu, 16.5, 30.0, 27.0, 52.0, 1.0); _obj(coll, M, "hydtank_breather_element", "421-60-35170", bm, "bronze")
    bm = bmesh.new(); HPI._rev(bm, c0, Yu, [(0, 58.0), (31.0, 58.0), (31.0, 26.5), (36.0, 26.5), (36.0, 58.0), (30.0, 64.0), (0, 64.0)], 32)
    _obj(coll, M, "hydtank_breather_cover", "421-60-35180", bm, "black")
    for i in range(6):
        _mbolt(coll, M, "hydtank_cover", "01010-81230", "01643-31232", P.p(cq[0] + 78.0 * math.cos(math.radians(60 * i + 30)), cq[1] + 78.0 * math.sin(math.radians(60 * i + 30)), y1 + 12.0), Yu, 12.0, 30.0, 2.5)
    # ---- фильтр-сетка 2 с элементом 3, клапан 4, пружина 5, крышка 6, кольцо 7, болты 8; на крышке (деталь A) пробка 12, штуцер прокачки 11, колпачок 10
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: cs + n * (t_ / 1000.0) + Zf * (a / 1000.0) + e1 * (b / 1000.0), 0.0, 14.0,
                                 [(105.0 * math.cos(math.radians(60 * i)), 105.0 * math.sin(math.radians(60 * i))) for i in range(6)], [((sg * 88.0, 0.0), 7.6) for sg in (1, -1)], 16)
    _groove(bm, cs, n, 74.4, 77.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_strainer_cover", "561-60-81150", bm, "black")
    _oring(coll, M, "hydtank_oring", "07000-B5190", cs + n * 0.00145, n, 76.0, 1.4)
    bm = bmesh.new(); HPI._rev(bm, cs, n, [(52.0, -380.0), (62.0, -380.0), (62.0, -40.0), (52.0, -40.0)], 32, True); _obj(coll, M, "hydtank_element", "569-60-88210", bm, "bronze", 900.0)
    bm = bmesh.new(); HPI._rev(bm, cs, n, [(0, -400.0), (66.0, -400.0), (66.0, -381.0), (30.0, -381.0), (30.0, -36.0), (66.0, -36.0), (66.0, -20.0), (0, -20.0)], 32); _obj(coll, M, "hydtank_strainer", "56B-60-17120", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cs, n, [(0, -19.8), (26.0, -19.8), (26.0, -12.0), (12.0, -12.0), (12.0, -3.0), (0, -3.0)], 24); _obj(coll, M, "hydtank_bypass_valve", "208-60-71160", bm, "zinc")
    bm = bmesh.new(); HPI._helix(bm, cs - n * 0.0165, n, 0.030, 0.0025, 0.0125, 2.5); _obj(coll, M, "hydtank_spring", "07069-34075", bm, "steel")
    for sg in (1, -1):
        _mbolt(coll, M, "hydtank_strainer", "01010-81440", "01643-31445", cs + Zf * (sg * 0.088) + n * 0.014, n, 14.0, 40.0, 3.0)
    cbl = cs + e1 * 0.045 + n * 0.014
    bm = bmesh.new(); HPI._rev(bm, cbl, n, [(0, 0.1), (11.0, 0.1), (11.0, 16.0), (0, 16.0)], 6); _obj(coll, M, "hydtank_bleed_plug", "581-32-12140", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cbl, n, [(0, 16.1), (5.0, 16.1), (5.0, 30.0), (0, 30.0)], 12); _obj(coll, M, "hydtank_bleeder", "566-32-11431", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cbl, n, [(0, 30.1), (5.1, 30.1), (5.1, 22.0), (7.0, 22.0), (7.0, 33.0), (0, 33.0)], 12); _obj(coll, M, "hydtank_bleeder_cap", "232-32-11350", bm, "rubber", RHO_RB)
    # ---- указатель уровня 20 с кольцом 21; донная крышка 22, кольцо 17, подогреватели 23 с хомутами 24, болты 18
    bm = bmesh.new(); HPI._rev(bm, P.p(xo, zm + 10.0, gy), N, [(0, -12.0), (24.0, -12.0), (24.0, 2.5), (34.0, 2.5), (34.0, 14.0), (22.0, 14.0), (22.0, 9.0), (0, 9.0)], 32)
    _obj(coll, M, "hydtank_gauge", "561-60-62530", bm, "zinc")
    _oring(coll, M, "hydtank_oring", "07002-65234", P.p(xo + s * 1.2, zm + 10.0, gy), N, 28.0, 1.2)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(cb[0] + a, cb[1] + b, y0 - 12.0 + t_), 0.0, 12.0,
                                 [(95.0 * math.cos(2 * math.pi * i / 48), 95.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                 [((sg * 30.0, 0.0), 11.0) for sg in (1, -1)] + [((78.0 * math.cos(math.radians(60 * i + 30)), 78.0 * math.sin(math.radians(60 * i + 30))), 6.6) for i in range(6)], 16)
    _groove(bm, P.p(cb[0], cb[1], y0), -Yu, 64.4, 67.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_cover_bottom", "561-84-83410", bm, "black")
    _oring(coll, M, "hydtank_oring", "07000-B2140", P.p(cb[0], cb[1], y0 - 1.45), Yu, 66.0, 1.4)
    for sg in (1, -1):
        ch_ = P.p(cb[0] + sg * 30.0, cb[1], y0)
        bm = bmesh.new(); HPI._rev(bm, ch_, Yu, [(0, -70.0), (13.0, -70.0), (13.0, -40.0), (10.9, -38.0), (10.9, 260.0), (0, 260.0)], 6); _obj(coll, M, "hydtank_heater", "600-815-9640", bm, "zinc")
        bm = bmesh.new(); HPI._ring(bm, ch_, Yu, 13.1, 14.6, -66.0, -56.0, 0.3); _obj(coll, M, "hydtank_heater_band", "08034-20834", bm, "zinc")
    for i in range(6):
        _mbolt(coll, M, "hydtank_cover", "01010-81230", "01643-31232", P.p(cb[0] + 78.0 * math.cos(math.radians(60 * i + 30)), cb[1] + 78.0 * math.sin(math.radians(60 * i + 30)), y0 - 12.0), -Yu, 12.0, 30.0, 2.5)
    # ---- сливной клапан 6693-22-5600 (деталь C): корпус 25, клапан 26, пробка 27, штифт 28, кольцо 29, 2 болта 30 с шайбами 31
    cd = P.p(xo, dzv, dyv)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(xo + s * t_, dzv + a, dyv + b), 0.0, 12.0, [(46.0 * math.cos(2 * math.pi * i / 32), 22.0 * math.sin(2 * math.pi * i / 32)) for i in range(32)],
                                 [((0.0, 0.0), 8.0), ((-32.0, 0.0), 5.5), ((32.0, 0.0), 5.5)], 16)
    _fitting(bm, cd, N, [(12.0, 16.0, False), (52.0, 16.0, False)], 8.0)
    _obj(coll, M, "hydtank_drain_body", "6693-22-5600", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cd, N, [(0, 52.1), (13.0, 52.1), (13.0, 66.0), (0, 66.0)], 6); _obj(coll, M, "hydtank_drain_valve", "6693-22-5620", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cd + N * 0.032, -Yu, [(0, 16.1), (8.0, 16.1), (8.0, 26.0), (0, 26.0)], 6); _obj(coll, M, "hydtank_drain_plug", "07040-02412", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cd + N * 0.032, Yu, [(0, 16.05), (2.5, 16.05), (2.5, 30.0), (0, 30.0)], 10); _obj(coll, M, "hydtank_drain_dowel", "04020-00514", bm, "steel")
    _oring(coll, M, "hydtank_oring", "07000-B3028", cd, N, 14.0)
    for q in (-32.0, 32.0):
        _mbolt(coll, M, "hydtank_drain", "01010-81025", "01643-31032", P.p(xo + s * 12.0, dzv + q, dyv), N, 10.0, 25.0)
    # ---- рис. 352 / 376: заливной фильтр 1 и крышка горловины, кронштейны 2 и 3, два фильтра, угольники 16 и 19
    HW._fig("H0100-011002")
    cfl = fb                                                                          # горловина на скосе: ось — нормаль скоса, торец патрубка на NK
    bm = bmesh.new(); HPI._rev(bm, cfl, n, [(24.0, NK - 180.0), (27.0, NK - 180.0), (27.0, NK - 0.2), (24.0, NK - 0.2)], 28, True)
    HPI._rev(bm, cfl, n, [(0, NK - 183.5), (27.0, NK - 183.5), (27.0, NK - 180.2), (0, NK - 180.2)], 28)
    _obj(coll, M, "hydtank_filler_strainer", "07056-10045", bm, "zinc")
    bm = bmesh.new(); HPI._ring(bm, cfl, n, 29.0, 39.0, NK, NK + 0.3, 0.02); _obj(coll, M, "hydtank_cap_gasket", "07051-00005", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._rev(bm, cfl, n, [(0, NK + 0.4), (42.0, NK + 0.4), (42.0, NK + 22.0), (32.0, NK + 28.0), (0, NK + 28.0)], 8); _obj(coll, M, "hydtank_cap", "07092-01000", bm, "black")
    xs = sorted(b[0] for b in PB); zs = sorted(b[1] for b in PB)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(a, b, y1 + 23.0 + t_), 0.0, 10.0, [(xs[0] - 20.0, zs[0] - 20.0), (xs[-1] + 20.0, zs[0] - 20.0), (xs[-1] + 20.0, zs[-1] + 20.0), (xs[0] - 20.0, zs[-1] + 20.0)],   # A-A: лист 10 мм на 23 мм над крышей
                                 [((bx, bz), 6.6) for bx, bz in PB], 16)
    _obj(coll, M, "hydtank_bracket_top", "561-60-81130", bm, "black")
    for bx, bz in PB:
        _mbolt(coll, M, "hydtank_bracket_top", "01010-81230", "01643-31232", P.p(bx, bz, y1 + 33.0), Yu, 12.0, 30.0, 2.5)
    bm = bmesh.new()                                                                  # кронштейн 3: лист 9 мм на полке, вынос вперёд, ребро
    HPI._plate(bm, lambda t_, a, b: P.p(a, b, ysh + 12.0 + t_), 0.0, 9.0, sorted([(s * 1030.0, ZB3[0]), (s * 1300.0, ZB3[0])]) + sorted([(s * 1030.0, ZB3[1]), (s * 1300.0, ZB3[1])], reverse=True),
               [((s * 1080.0, ZB3[2]), 6.6), ((s * 1250.0, ZB3[2]), 6.6)], 16)
    _obj(coll, M, "hydtank_bracket_front", "561-60-81141", bm, "black")
    for bx in (s * 1080.0, s * 1250.0):
        _mbolt(coll, M, "hydtank_bracket_front", "01010-81235", "01643-31232", P.p(bx, ZB3[2], ysh + 21.0), Yu, 12.0, 35.0, 2.5)
    for k, fz_ in enumerate(FZ):
        _filter_unit(coll, M, "hydtank_filter", P.p(fxc, fz_, 1200.0), "561-60-81210", "561-60-81511" if k == 0 else "561-60-81510", xpl + s * 12.0, s)
    for ex, ey, bo, pn, po1, po2, d_ in EL:
        e0 = P.p(ex, z1, ey) + Fr * 0.025
        _elbow(coll, M, "hydtank_elbow", pn, e0, Fr, -Yu, d_)
        _oring(coll, M, "hydtank_oring", po1, e0, Fr, bo + 3.0); _oring(coll, M, "hydtank_oring", po2, e0 + Fr * 0.030 - Yu * 0.034, Yu, bo + 1.0)
    # ---- рис. 379: ложементы 8 и 12 с крышками 15, планки 9 и 13; нижняя опора: кронштейн 1, подушка 2, плита 5, болт 7, 4 болта 4
    HW._fig("H0100-011029A")
    _saddle(coll, M, T, 1, "561-60-81361", "561-60-81610", "01010-81675", 16.0, 2, "561-60-81320", "hydtank", plate_at=_saddle_plate(HT_FRAME, 1))
    _saddle(coll, M, T, 0, "561-60-81330", "561-60-81610", "01010-81675", 16.0, 3, "561-60-81312", "hydtank", short_bolt="01010-82065", plate_at=_saddle_plate(HT_FRAME, 0), notch=(160.0, 90.0))   # кронштейн опоры КПП frame_tx_bracket_rear: Y ≤ 0,229, Z ≤ 1,901
    zh = HOIST_Z[1]; xb_ = s * 925.0
    outl = sorted([(s * 995.0, my - 50.0), (s * 895.0, my - 50.0)]) + sorted([(s * 995.0, my + 50.0), (s * 895.0, my + 50.0)], reverse=True)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(a, zh + t_, b), 0.0, 10.0, outl, [((xb_, my), 9.6)], 16); _obj(coll, M, "hydtank_lower_plate", "566-54-21920", bm, "black")
    bm = bmesh.new()
    HPI._plate(bm, lambda t_, a, b: P.p(a, zh + 10.0 + t_, b), 0.0, 16.0, outl, [((xb_, my), 9.6)], 16)
    HPI._plate(bm, lambda t_, a, b: P.p(xi - s * (34.0 + t_), a, b), 0.0, 16.0, [(zh + 26.1, my - 50.0), (mz + 110.0, my - 50.0), (mz + 110.0, my + 50.0), (zh + 26.1, my + 50.0)],
               [((mz + sa * 70.0, my + sb * 25.0), 10.6) for sa in (1, -1) for sb in (1, -1)], 16)
    _obj(coll, M, "hydtank_lower_bracket", "561-60-81370", bm, "black")
    for sa in (1, -1):
        for sb in (1, -1):
            _mbolt(coll, M, "hydtank_lower", "01010-82050", "01643-32060", P.p(xi - s * 50.0, mz + sa * 70.0, my + sb * 25.0), -N, 20.0, 50.0, 3.0)
    b0 = P.p(xb_, zh + 26.0, my)
    bm = bmesh.new(); HPI._ring(bm, b0, Zf, 9.3, 26.0, 0.1, 20.0, 2.0); _obj(coll, M, "hydtank_cushion", "569-01-81130", bm, "rubber", RHO_RB)
    _mbolt(coll, M, "hydtank_lower_frame", "01010-81895", "01643-31845", b0 + Zf * 0.020, Zf, 18.0, 95.0, 3.0)
    HOIST_HOLES.append((Vector((xb_ / 1000.0, my / 1000.0, zh / 1000.0)), Vector((0, 0, -1)), 0.0081, 0.040))


def build_tanks(coll, M):
    build_fuel_tank(coll, M); build_hyd_tank(coll, M)
    return coll
