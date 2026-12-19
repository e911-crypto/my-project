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
# ---- гидробак [Г2, Г3]
HT = dict(s=1, x0=1000.0, x1=1500.0, z0=-150.0, z1=420.0, y0=970.0, y1=2200.0, t=6.0, r=30.0,
          trun=((-150.0, 1960.0, -1), (420.0, 1900.0, 1)))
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


def _tank_common(coll, M, T, tag, pn, fig, chamfer=None, mass=None, holes=()):
    """Корпус бака с цапфами (фланец-усилитель + палец), 4 рымами и внутренними перегородками."""
    HW._fig(fig); s = T["s"]
    bm = bmesh.new(); _shell(bm, T, chamfer)
    for c, a, r, L in holes:                           # люки и резьбовые отверстия в стенках: (центр, ось, r мм, длина мм), до приварных деталей
        cut = SD._cyl_bm(c, a, r / 1000.0, L / 1000.0, 32); SD.bool_bm(bm, cut); cut.free()
    chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    print("TANK_SHELL %s: отверстий %d, хи %d (ожидаемо %d), non-manifold %d" % (tag, len(holes), chi, 4 - 2 * len(holes), nm))
    xm = _tr_x(T)
    for zf, yt, dz in T["trun"]:                       # цапфа: усилительная пластина Ø200 × 12 и палец Ø80 × 90 с фаской
        c = P.p(xm, zf, yt); a = Zf * dz
        HPI._rev(bm, c, a, [(0, -2.0), (100.0, -2.0), (100.0, 10.0), (88.0, 12.0), (R_TR + 6.0, 12.0), (R_TR, 18.0), (R_TR, L_TR - 4.0), (R_TR - 4.0, L_TR), (0, L_TR)], 40)
    ins = 90.0
    for ex, ez in ((T["x0"] + ins, T["z0"] + ins), (T["x1"] - ins - (chamfer[0] if chamfer else 0.0), T["z0"] + ins),
                   (T["x0"] + ins, T["z1"] - ins), (T["x1"] - ins - (chamfer[0] if chamfer else 0.0), T["z1"] - ins)):
        _eye(bm, s * ex, ez, T["y1"])
    t = T["t"]                                         # две перегородки-успокоителя с окнами (ОЦЕНКА: рисунка внутреннего устройства нет)
    for k in (1, 2):
        zb = T["z0"] + (T["z1"] - T["z0"]) * k / 3.0
        xa, xb = sorted((s * (T["x0"] + t - 0.5), s * (T["x1"] - t + 0.5)))
        hi = T["y1"] - t - 60.0 - (chamfer[1] if chamfer else 0.0)
        outl = [(xa, T["y0"] + t + 40.0), (xb, T["y0"] + t + 40.0), (xb, hi), (xa, hi)]
        HPI._plate(bm, lambda t_, a, b, zb=zb: P.p(a, zb + t_, b), -2.0, 2.0, outl,
                   [(((xa + xb) / 2, T["y0"] + 300.0), 90.0), (((xa + xb) / 2, (T["y0"] + T["y1"]) / 2 + 150.0), 90.0)], 24)
    return _obj(coll, M, tag, pn, bm, "black", RHO_ST, mass)


def _merge(bm, part):
    me = bpy.data.meshes.new("tmp_part"); part.to_mesh(me); part.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def _tr_x(T):
    """Ось цапф: у внутренней (к раме) кромки бака (рис. 197: палец у края стенки) — 110 мм от внутренней стенки."""
    return T["s"] * (T["x0"] + 110.0)


FRAME_HOLES = []                                    # отверстия в стенках лонжерона под крепёж баков: (точка, ось, r, глубина), машинные оси, м


def _saddle(coll, M, T, k, pn_br, pn_cap, pn_bolt_cap, d_cap, n_through, pn_plate, tag, short_bolt=None):
    """Кронштейн-ложемент на наружной стенке лонжерона (плита 20 мм, консоль с U-образным гнездом под цапфу, 2 косынки),
    прижимная планка на 2 болтах сверху, сквозные болты 561-46-62570 с гайками и планкой внутри лонжерона. k — номер цапфы."""
    s = T["s"]; zf, yt, dz = T["trun"][k]
    xm = _tr_x(T); zc = zf + dz * (L_TR / 2 + 18.0)                                   # середина ложемента по длине цапфы
    xr = s * X_RAIL_O * 1000.0; R = R_TR + 0.3
    y_top, y_bot = HF.RAIL_TOP(zc / 1000.0) * 1000.0, HF.RAIL_BOT(zc / 1000.0) * 1000.0
    yb0, yb1 = max(y_bot + 30.0, yt - 300.0), min(y_top - 20.0, yt + 70.0)
    hs = [(zc - 68.0, yb1 - 45.0), (zc + 68.0, yb1 - 45.0), (zc - 68.0, yb0 + 45.0)][:n_through]    # болты по углам плиты, вне консоли (z ±30)
    sh = (zc + 68.0, yb0 + 45.0) if short_bolt else None
    bm = bmesh.new()
    HPI._plate(bm, lambda t_, a, b: P.p(xr + s * t_, a, b), 0.0, 20.0, [(zc - 110.0, yb0), (zc + 110.0, yb0), (zc + 110.0, yb1), (zc - 110.0, yb1)],
               [(h, 11.0) for h in hs] + ([(sh, 11.0)] if sh else []), 20)                # плита на стенке лонжерона с отверстиями
    seat = bmesh.new()                                                                # консоль с U-образным гнездом: контур в плоскости x–y, выдавлен по z на 60 мм
    q = lambda dq: xm + s * dq
    top = yt + R + 1.0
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
    HPI._plate(bm, lambda t_, a, b: P.p(xi - s * t_, a, b), 0.0, 16.0, [(min(zz) - 40.0, min(yy) - 40.0), (max(zz) + 40.0, min(yy) - 40.0), (max(zz) + 40.0, max(yy) + 40.0), (min(zz) - 40.0, max(yy) + 40.0)],
               [(h, 11.0) for h in hs], 20)
    _obj(coll, M, tag + "_plate_in", pn_plate, bm, "black")
    if sh:                                                                            # короткий болт M20 × 65 в резьбу стенки лонжерона
        b0 = P.p(xr + s * 20.0, sh[0], sh[1])
        bm = bmesh.new(); FST.ring_washer(bm, b0, X * s, 0.0105, 0.0185, 0.004); _obj(coll, M, tag + "_washer", "01643-32060", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 + X * s * 0.004, X * s, 0.020, 0.065); _obj(coll, M, tag + "_bolt_short", short_bolt, bm, "zinc")
        FRAME_HOLES.append((Vector((xr / 1000.0, sh[1] / 1000.0, sh[0] / 1000.0)), Vector((-s, 0, 0)), 0.0091, 0.045))


def _lower_mount(coll, M, T, tag, pn_br, pn_cush, n_cush, plate, bolts_frame, bolts_tank):
    """Нижний кронштейн с резиновыми подушками под внутренним нижним краем бака: стойка от стенки лонжерона, полка, косынки.
    Форма — ОЦЕНКА (на рис. 204 / 379 кронштейн показан отдельно от рамы). Полка крепится болтами к приварным бобышкам дна бака."""
    s = T["s"]; zc = (T["z0"] + T["z1"]) / 2; xr = s * X_RAIL_O * 1000.0
    yb = HF.RAIL_BOT(zc / 1000.0) * 1000.0; tp = 10.0 if plate else 0.0
    y_seat = T["y0"] - 30.0                                                           # подушки и бобышки 30 мм под дном бака
    pnb, d, L, pnw, nb = bolts_frame
    fh = [(zc + (i - (nb - 1) / 2.0) * 110.0, yb + 70.0) for i in range(nb)]
    bm = bmesh.new()
    HPI._plate(bm, lambda t_, a, b: P.p(xr + s * (tp + t_), a, b), 0.0, 16.0, [(zc - 120.0, y_seat - 16.0), (zc + 120.0, y_seat - 16.0), (zc + 120.0, yb + 140.0), (zc - 120.0, yb + 140.0)],
               [(h, d / 2 + 1.0) for h in fh], 20)                                    # стойка на стенке лонжерона
    pnb2, d2, L2, pnw2, nb2 = bolts_tank
    th = [(s * (T["x0"] + 60.0 + 140.0 * (i // 2)), zc + (i % 2 * 2 - 1) * 60.0) for i in range(nb2)]
    xa, xb = sorted((xr + s * (tp + 15.5), s * (T["x0"] + 240.0)))
    HPI._plate(bm, lambda t_, a, b: P.p(a, b, y_seat - 16.0 + t_), 0.0, 16.0, [(xa, zc - 120.0), (xb, zc - 120.0), (xb, zc + 120.0), (xa, zc + 120.0)], [(h, d2 / 2 + 1.0) for h in th], 20)   # полка
    for sg in (1, -1):
        HPI._plate(bm, lambda t_, a, b, sg=sg: P.p(a, zc + sg * 112.0 + t_, b), -6.0, 6.0,
                   [(xr + s * (tp + 15.5), y_seat - 0.5), (s * (T["x0"] + 235.0), y_seat - 0.5), (xr + s * (tp + 15.5), y_seat + 330.0)], [], 8)
    _obj(coll, M, tag + "_lower_bracket", pn_br, bm, "black")
    for i in range(n_cush):                                                           # подушки между полкой и дном бака
        zq = zc + (i - (n_cush - 1) / 2.0) * 116.0
        bm = bmesh.new(); HPI._rev(bm, P.p(s * (T["x0"] + 130.0), zq, y_seat), Yu, [(0, 0.2), (38.0, 0.2), (42.0, 4.0), (42.0, 26.0), (38.0, 29.8), (0, 29.8)], 32)
        _obj(coll, M, tag + "_cushion", pn_cush, bm, "rubber", RHO_RB)
    if plate:
        bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(xr + s * t_, a, b), 0.0, 10.0, [(zc - 110.0, yb + 20.0), (zc + 110.0, yb + 20.0), (zc + 110.0, yb + 120.0), (zc - 110.0, yb + 120.0)],
                                     [(h, d / 2 + 1.0) for h in fh], 20)
        _obj(coll, M, tag + "_lower_plate", plate, bm, "black")
    for hz, hy in fh:                                                                 # болты стойки в стенку лонжерона
        b0 = P.p(xr + s * (tp + 16.0), hz, hy)
        bm = bmesh.new(); FST.ring_washer(bm, b0, X * s, d / 2000.0 + 0.0005, d / 1000.0 * 0.95, 0.004); _obj(coll, M, tag + "_washer_lower", pnw, bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 + X * s * 0.004, X * s, d / 1000.0, L / 1000.0); _obj(coll, M, tag + "_bolt_lower", pnb, bm, "zinc")
        FRAME_HOLES.append((Vector((xr / 1000.0, hy / 1000.0, hz / 1000.0)), Vector((-s, 0, 0)), d / 2000.0 - 0.0009, L / 1000.0 - (tp + 20.0) / 1000.0 + 0.006))
    for hx, hz in th:                                                                 # болты полки в бобышки дна (снизу вверх) и сами бобышки (в составе бака)
        b0 = P.p(hx, hz, y_seat - 16.0)
        bm = bmesh.new(); FST.ring_washer(bm, b0, -Yu, d2 / 2000.0 + 0.0005, d2 / 1000.0 * 0.95, 0.003); _obj(coll, M, tag + "_washer_lower", pnw2, bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 - Yu * 0.003, -Yu, d2 / 1000.0, L2 / 1000.0); _obj(coll, M, tag + "_bolt_lower", pnb2, bm, "zinc")
        bm = bmesh.new(); HPI._ring(bm, P.p(hx, hz, y_seat), Yu, d2 / 2 - 0.9, d2 / 2 + 12.0, 0.1, 30.0, 1.0); _obj(coll, M, tag + "_boss", "(бобышка дна, в сборе бака)", bm, "black")


def build_fuel_tank(coll, M):
    T = FT; s = T["s"]; xo = s * T["x1"]; xm = s * (T["x0"] + T["x1"]) / 2
    gz, gy = (T["z0"] + T["z1"]) / 2 - 60.0, T["y0"] + 560.0
    xg, zg = s * (T["x0"] + 190.0), T["z0"] + 150.0
    cf = P.p(s * (T["x1"] - 200.0), T["z1"] - 260.0, T["y1"] - 4.0); af = (Yu * 0.94 + X * s * 0.34).normalized()
    H = [(cf, af, 48.3, 80.0), (P.p(xo, gz, gy), X, 15.0, 30.0)]                      # горловина, датчик уровня
    H += [(P.p(xo, gz + sa * 26.0, gy + sb * 26.0), X, 2.5, 30.0) for sa in (1, -1) for sb in (1, -1)]
    for zq in (T["z0"] + 330.0, T["z1"] - 330.0):                                     # донные люки Ø160 и резьба M10 × 6
        H.append((P.p(xm, zq, T["y0"]), Yu, 80.0, 30.0))
        H += [(P.p(xm + 105.0 * math.cos(math.radians(60 * i)), zq + 105.0 * math.sin(math.radians(60 * i)), T["y0"]), Yu, 4.25, 30.0) for i in range(6)]
    _tank_common(coll, M, T, "fueltank", "561-04-81118", "D0100-016001A", mass=495.0, holes=H)
    bm = bmesh.new()                                                                  # бобышки M12 под поддон-защиту (приварены к дну)
    for sx_, sz_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        HPI._ring(bm, P.p(xg + sx_ * 120.0, zg + sz_ * 80.0, T["y0"]), -Yu, 5.1, 12.0, 0.0, 89.9, 1.0)
    _obj(coll, M, "fueltank_guard_boss", "(бобышки поддона, в сборе 561-04-81118)", bm, "black")
    # ---- горловина с сетчатым фильтром и крышкой (рис. 198 поз. 4, 5): на крыше у наружной передней кромки, наклонена наружу
    HW._fig("D0100-016002")
    c = P.p(s * (T["x1"] - 200.0), T["z1"] - 260.0, T["y1"] - 4.0); a = (Yu * 0.94 + X * s * 0.34).normalized()
    bm = bmesh.new(); HPI._rev(bm, c, a, [(42.0, 0.0), (48.0, 0.0), (48.0, 96.0), (55.0, 100.0), (55.0, 112.0), (42.0, 112.0)], 32, True)
    _obj(coll, M, "fueltank_filler_neck", "(горловина, в сборе 561-04-81118)", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, c, a, [(38.0, -180.0), (41.0, -180.0), (41.0, 108.0), (38.0, 108.0)], 28, True); HPI._rev(bm, c, a, [(0, -184.0), (41.0, -184.0), (41.0, -180.2), (0, -180.2)], 28)
    _obj(coll, M, "fueltank_strainer", "07056-18422", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, c, a, [(0, 112.5), (62.0, 112.5), (62.0, 138.0), (50.0, 150.0), (0, 150.0)], 12)
    _obj(coll, M, "fueltank_cap", "19M-04-11220", bm, "black")
    bm = bmesh.new(); HPI._ring(bm, c, a, 42.0, 56.0, 112.05, 112.45, 0.05); _obj(coll, M, "fueltank_cap_gasket", "07050-21202", bm, "rubber", RHO_RB)
    # ---- донные крышки (поз. 6 × 2) с кольцами 7 и болтами 8 × 12, поддон-защита 1 на 4 болтах
    for zq in (T["z0"] + 330.0, T["z1"] - 330.0):
        cq = P.p(xm, zq, T["y0"])
        bm = bmesh.new(); HPI._plate(bm, lambda t_, aa, b, zq=zq: P.p(xm + aa, zq + b, T["y0"] - 10.0 + t_), 0.0, 10.0,
                                     [(125.0 * math.cos(2 * math.pi * i / 48), 125.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                     [((105.0 * math.cos(math.radians(60 * i)), 105.0 * math.sin(math.radians(60 * i))), 5.5) for i in range(6)], 16)
        _groove(bm, cq, -Yu, 90.4, 93.6, -1.0, 2.9)
        _obj(coll, M, "fueltank_bottom_plate", "428-04-11120", bm, "black")
        bm = bmesh.new(); HPI._torus(bm, cq - Yu * 0.00145, Yu, 92.0, 1.4); _obj(coll, M, "fueltank_oring", "07000-55200", bm, "rubber", RHO_RB)
        for i in range(6):
            b0 = P.p(xm + 105.0 * math.cos(math.radians(60 * i)), zq + 105.0 * math.sin(math.radians(60 * i)), T["y0"] - 10.0)
            bm = bmesh.new(); FST.ring_washer(bm, b0, -Yu, 0.0055, 0.010, 0.002); _obj(coll, M, "fueltank_washer", "01643-31032", bm, "zinc")
            bm = bmesh.new(); FST.bolt(bm, b0 - Yu * 0.002, -Yu, 0.010, 0.025); _obj(coll, M, "fueltank_bolt", "01010-81025", bm, "zinc")
    bm = bmesh.new()                                                                  # поддон-защита сливного крана: корытце 300 × 220 × 90 из листа 4 мм
    HPI._plate(bm, lambda t_, a, b: P.p(xg + a, zg + b, T["y0"] - 94.0 + t_), 0.0, 4.0, [(-150.0, -110.0), (150.0, -110.0), (150.0, 110.0), (-150.0, 110.0)],
               [((sx_ * 120.0, sz_ * 80.0), 6.6) for sx_ in (1, -1) for sz_ in (1, -1)], 16)
    for (x0_, x1_, z0_, z1_) in ((xg - 150.0, xg - 146.0, zg - 110.0, zg + 110.0), (xg + 146.0, xg + 150.0, zg - 110.0, zg + 110.0),
                                 (xg - 145.9, xg + 145.9, zg - 110.0, zg - 106.0), (xg - 145.9, xg + 145.9, zg + 106.0, zg + 110.0)):
        _box(bm, x0_, x1_, z0_, z1_, T["y0"] - 89.9, T["y0"] - 0.2)
    _obj(coll, M, "fueltank_guard", "561-89-81410", bm, "black")
    for sx_, sz_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        b0 = P.p(xg + sx_ * 120.0, zg + sz_ * 80.0, T["y0"] - 94.0)
        bm = bmesh.new(); FST.ring_washer(bm, b0, -Yu, 0.0065, 0.012, 0.0025); _obj(coll, M, "fueltank_washer", "01643-31232", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 - Yu * 0.0025, -Yu, 0.012, 0.025); _obj(coll, M, "fueltank_bolt", "01010-81225", bm, "zinc")
    # ---- датчик и указатель уровня на наружной стенке (рис. 197 поз. 8–12): фланец 70 × 70 на 4 винтах M6
    HW._fig("D0100-016001A")
    pt = lambda t_, a, b: P.p(xo + s * t_, gz + a, gy + b)
    bm = bmesh.new(); HPI._plate(bm, pt, 0.0, 1.5, [(-35.0, -35.0), (35.0, -35.0), (35.0, 35.0), (-35.0, 35.0)], [((0.0, 0.0), 18.0)] + [((sa * 26.0, sb * 26.0), 3.4) for sa in (1, -1) for sb in (1, -1)], 16)
    _obj(coll, M, "fueltank_gasket", "561-04-81410", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, pt, 1.5, 9.5, [(-35.0, -35.0), (35.0, -35.0), (35.0, 35.0), (-35.0, 35.0)], [((sa * 26.0, sb * 26.0), 3.4) for sa in (1, -1) for sb in (1, -1)], 16)
    HPI._rev(bm, P.p(xo, gz, gy), X * s, [(0, 9.6), (30.0, 9.6), (30.0, 30.0), (24.0, 34.0), (0, 34.0)], 32)
    _obj(coll, M, "fueltank_gauge", "561-06-8A950", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, P.p(xo, gz, gy), -X * s, [(0, 8.0), (14.0, 8.0), (14.0, 60.0), (6.0, 60.0), (6.0, 700.0), (0, 700.0)], 16)
    _obj(coll, M, "fueltank_level_sensor", "561-06-8A960", bm, "zinc")
    for sa in (1, -1):
        for sb in (1, -1):
            b0 = P.p(xo + s * 9.5, gz + sa * 26.0, gy + sb * 26.0)
            bm = bmesh.new(); FST.ring_washer(bm, b0, X * s, 0.0032, 0.006, 0.0012); _obj(coll, M, "fueltank_washer", "01602-20619", bm, "zinc")
            bm = bmesh.new(); HPI._cap_screw(bm, b0 + X * s * 0.0012, X * s, 6.0, 20.0); _obj(coll, M, "fueltank_screw", "01252-70620", bm, "zinc")
    # ---- крепление (рис. 204)
    HW._fig("D0100-016007")
    _saddle(coll, M, T, 1, "561-04-81120", "561-04-81160", "01010-62090", 20.0, 2, "561-04-81230", "fueltank")
    _saddle(coll, M, T, 0, "561-04-81131", "561-04-81160", "01010-62090", 20.0, 3, "561-04-81221", "fueltank", short_bolt="01010-82065")
    _lower_mount(coll, M, T, "fueltank", "561-04-81241", "287-01-18340", 2, "561-04-81251", ("01011-81800", 18.0, 100.0, "01643-31845", 2), ("01010-61645", 16.0, 45.0, "01643-31645", 4))
    # ---- лестница (рис. 678): дуга из трубы Ø34 на 4 стойках, две ступени из просечного листа
    HW._fig("M3310-003001A")
    import hd785_turbo_oil as HTO
    zl0, zl1 = gz + 110.0, gz + 470.0; xl = xo + s * 110.0; yl0, yl1 = T["y0"] - 330.0, T["y0"] + 1050.0
    ys = (T["y0"] + 250.0, T["y0"] + 850.0)
    bars = bmesh.new()                                                                # 4 резьбовые планки на наружной стенке бака (рис. 197), 30 × 140 × 20
    for yy in ys:
        for zq in (zl0, zl1):
            HPI._plate(bars, lambda t_, a, b, zq=zq, yy=yy: P.p(xo + s * t_, zq + a, yy + b), 0.0, 20.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)],
                       [((0.0, dy_), 5.1) for dy_ in (-45.0, 0.0, 45.0)], 16)
    _obj(coll, M, "fueltank_ladder_bar", "(планки лестницы, в сборе 561-04-81118)", bars, "black")
    bm = bmesh.new()
    path = [P.p(xl, zl0, yl0), P.p(xl, zl0, yl1), P.p(xl, zl1, yl1), P.p(xl, zl1, yl0)]
    HPI_pipe(bm, HTO._round(path, 0.09, 8), 0.017, 0.0135)
    for yy in ys:                                                                     # лапы лестницы: пластина 8 мм на планке и стойка к трубе
        for zq in (zl0, zl1):
            HPI._plate(bm, lambda t_, a, b, zq=zq, yy=yy: P.p(xo + s * (20.0 + t_), zq + a, yy + b), 0.0, 8.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)],
                       [((0.0, dy_), 6.6) for dy_ in (-45.0, 0.0, 45.0)], 16)
            xa, xb = sorted((xo + s * 27.5, xl - s * 16.0))
            for dq in (-22.5, 22.5):                                               # стойки между головками болтов
                _box(bm, xa, xb, zq - 14.0, zq + 14.0, yy + dq - 5.0, yy + dq + 5.0)
    for yy in (T["y0"] - 300.0, T["y0"] + 60.0):                                      # ступени 324 × 130 × 30 (просечной лист упрощён до плиты)
        xa, xb = sorted((xl - s * 20.0, xl + s * 110.0)); _box(bm, xa, xb, zl0 + 18.0, zl1 - 18.0, yy, yy + 30.0)
    _obj(coll, M, "fueltank_ladder", "561-54-8A984", bm, "black")
    for yy in ys:
        for zq in (zl0, zl1):
            for dy_ in (-45.0, 0.0, 45.0):
                b0 = P.p(xo + s * 28.0, zq, yy + dy_)
                bm = bmesh.new(); FST.ring_washer(bm, b0, X * s, 0.0065, 0.012, 0.0025); _obj(coll, M, "fueltank_ladder_washer", "01643-71232", bm, "zinc")
                bm = bmesh.new(); FST.bolt(bm, b0 + X * s * 0.0025, X * s, 0.012, 0.030); _obj(coll, M, "fueltank_ladder_bolt", "01010-D1230", bm, "zinc")


def HPI_pipe(bm, pts, ro, ri, seg=16):
    import hd785_fuelpump as HFP
    HFP._pipe(bm, pts, ro, ri, seg)


def build_hyd_tank(coll, M):
    T = HT; s = T["s"]; xo = s * T["x1"]; xm = s * (T["x0"] + T["x1"]) / 2; zm = (T["z0"] + T["z1"]) / 2
    ch = (150.0, 260.0)                                                               # скос верхней наружной кромки (рис. 351)
    cq = (s * (T["x0"] + 170.0), zm - 60.0)
    n = (X * s * ch[1] + Yu * ch[0]).normalized()                                     # нормаль скошенной грани
    cs = P.p(s * (T["x1"] - ch[0] / 2), zm, T["y1"] - ch[1] / 2)
    cb = (s * (T["x0"] + 360.0), zm); gy = T["y0"] + 330.0
    H = [(P.p(cq[0], cq[1], T["y1"]), Yu, 55.0, 30.0), (P.p(cb[0], cb[1], T["y0"]), Yu, 55.0, 30.0), (cs, n, 70.0, 40.0), (P.p(xo, zm + 10.0, gy), X, 24.5, 30.0)]
    for cc, yy in ((cq, T["y1"]), (cb, T["y0"])):
        H += [(P.p(cc[0] + 78.0 * math.cos(math.radians(60 * i + 30)), cc[1] + 78.0 * math.sin(math.radians(60 * i + 30)), yy), Yu, 5.1, 30.0) for i in range(6)]
    H += [(cs + Zf * (sg * 0.088), n, 6.0, 40.0) for sg in (1, -1)]
    H += [(P.p(s * (T["x0"] + 175.0), zq, T["y1"]), Yu, 28.3, 30.0) for zq in (T["z0"] + 90.0, T["z1"] - 90.0)]   # заливные горловины
    _tank_common(coll, M, T, "hydtank", "561-84-8A561", "H0100-011001B", chamfer=ch, holes=H)
    # ---- круглая крышка 16 с сапуном 13 (элемент 14, колпак 15) на крыше, кольцо 17, 6 болтов 18 с шайбами 19
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(cq[0] + a, cq[1] + b, T["y1"] + t_), 0.0, 12.0,
                                 [(95.0 * math.cos(2 * math.pi * i / 48), 95.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                 [((0.0, 0.0), 14.0)] + [((78.0 * math.cos(math.radians(60 * i + 30)), 78.0 * math.sin(math.radians(60 * i + 30))), 6.6) for i in range(6)], 16)
    c0 = P.p(cq[0], cq[1], T["y1"])
    _groove(bm, c0, Yu, 64.4, 67.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_cover_top", "569-60-81131", bm, "black")
    bm = bmesh.new(); HPI._torus(bm, c0 + Yu * 0.00145, Yu, 66.0, 1.4); _obj(coll, M, "hydtank_oring", "07000-B2140", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._rev(bm, c0, Yu, [(0, -20.0), (13.5, -20.0), (13.5, 12.1), (22.0, 12.1), (22.0, 24.0), (16.0, 26.0), (16.0, 40.0), (0, 40.0)], 6)
    _obj(coll, M, "hydtank_breather", "566-60-15362", bm, "zinc")
    bm = bmesh.new(); HPI._ring(bm, c0, Yu, 16.5, 30.0, 27.0, 52.0, 1.0); _obj(coll, M, "hydtank_breather_element", "421-60-35170", bm, "bronze")
    bm = bmesh.new(); HPI._rev(bm, c0, Yu, [(0, 58.0), (31.0, 58.0), (31.0, 26.5), (36.0, 26.5), (36.0, 58.0), (30.0, 64.0), (0, 64.0)], 32)
    _obj(coll, M, "hydtank_breather_cover", "421-60-35180", bm, "black")
    for i in range(6):
        b0 = P.p(cq[0] + 78.0 * math.cos(math.radians(60 * i + 30)), cq[1] + 78.0 * math.sin(math.radians(60 * i + 30)), T["y1"] + 12.0)
        bm = bmesh.new(); FST.ring_washer(bm, b0, Yu, 0.0065, 0.012, 0.0025); _obj(coll, M, "hydtank_washer", "01643-31232", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 + Yu * 0.0025, Yu, 0.012, 0.030); _obj(coll, M, "hydtank_bolt", "01010-81230", bm, "zinc")
    # ---- сетчатый фильтр 2 с элементом 3 под шестигранной крышкой 6 на скошенной грани (кольцо 7, 2 болта 8)
    e1 = n.cross(Zf).normalized()
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: cs + n * (t_ / 1000.0) + Zf * (a / 1000.0) + e1 * (b / 1000.0), 0.0, 14.0,
                                 [(105.0 * math.cos(math.radians(60 * i)), 105.0 * math.sin(math.radians(60 * i))) for i in range(6)], [((sg * 88.0, 0.0), 7.6) for sg in (1, -1)], 16)
    _groove(bm, cs, n, 74.4, 77.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_strainer_cover", "561-60-81150", bm, "black")
    bm = bmesh.new(); HPI._torus(bm, cs + n * 0.00145, n, 76.0, 1.4); _obj(coll, M, "hydtank_oring", "07000-B5190", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._rev(bm, cs, n, [(52.0, -380.0), (62.0, -380.0), (62.0, -40.0), (52.0, -40.0)], 32, True); _obj(coll, M, "hydtank_element", "569-60-88210", bm, "bronze")
    bm = bmesh.new(); HPI._rev(bm, cs, n, [(0, -400.0), (66.0, -400.0), (66.0, -381.0), (30.0, -381.0), (30.0, -36.0), (66.0, -36.0), (66.0, -20.0), (0, -20.0)], 32); _obj(coll, M, "hydtank_strainer", "56B-60-17120", bm, "zinc")
    bm = bmesh.new(); HPI._helix(bm, cs - n * 0.0165, n, 0.030, 0.0025, 0.0125, 2.5); _obj(coll, M, "hydtank_spring", "07069-34075", bm, "steel")
    for sg in (1, -1):
        b0 = cs + Zf * (sg * 0.088) + n * 0.014
        bm = bmesh.new(); FST.ring_washer(bm, b0, n, 0.0075, 0.014, 0.003); _obj(coll, M, "hydtank_washer", "01643-31445", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 + n * 0.003, n, 0.014, 0.040); _obj(coll, M, "hydtank_bolt", "01010-81440", bm, "zinc")
    # ---- смотровое стекло 20 с кольцом 21 на наружной стенке, заливные крышки 07092-01000 × 2 на крыше
    bm = bmesh.new(); HPI._rev(bm, P.p(xo, zm + 10.0, gy), X * s, [(0, -12.0), (24.0, -12.0), (24.0, 2.5), (34.0, 2.5), (34.0, 14.0), (22.0, 14.0), (22.0, 9.0), (0, 9.0)], 32)
    _obj(coll, M, "hydtank_gauge", "561-60-62530", bm, "zinc")
    bm = bmesh.new(); HPI._torus(bm, P.p(xo + s * 1.2, zm + 10.0, gy), X * s, 28.0, 1.2); _obj(coll, M, "hydtank_oring", "07002-65234", bm, "rubber", RHO_RB)
    for zq in (T["z0"] + 90.0, T["z1"] - 90.0):                                        # между рымами (ОЦЕНКА места)
        bm = bmesh.new(); HPI._rev(bm, P.p(s * (T["x0"] + 175.0), zq, T["y1"]), Yu, [(0, -8.0), (28.0, -8.0), (28.0, 30.0), (40.0, 30.0), (40.0, 52.0), (30.0, 58.0), (0, 58.0)], 24)
        _obj(coll, M, "hydtank_cap", "07092-01000", bm, "black")
    # ---- донная крышка 22 с кольцом 17 и двумя подогревателями 23 (хомуты 24), 6 болтов 18
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(cb[0] + a, cb[1] + b, T["y0"] - 12.0 + t_), 0.0, 12.0,
                                 [(95.0 * math.cos(2 * math.pi * i / 48), 95.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                 [((sg * 30.0, 0.0), 11.0) for sg in (1, -1)] + [((78.0 * math.cos(math.radians(60 * i + 30)), 78.0 * math.sin(math.radians(60 * i + 30))), 6.6) for i in range(6)], 16)
    _groove(bm, P.p(cb[0], cb[1], T["y0"]), -Yu, 64.4, 67.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_cover_bottom", "561-84-83410", bm, "black")
    bm = bmesh.new(); HPI._torus(bm, P.p(cb[0], cb[1], T["y0"] - 1.45), Yu, 66.0, 1.4); _obj(coll, M, "hydtank_oring", "07000-B2140", bm, "rubber", RHO_RB)
    for sg in (1, -1):
        bm = bmesh.new(); HPI._rev(bm, P.p(cb[0] + sg * 30.0, cb[1], T["y0"]), Yu, [(0, -70.0), (13.0, -70.0), (13.0, -40.0), (10.9, -38.0), (10.9, 260.0), (0, 260.0)], 6)
        _obj(coll, M, "hydtank_heater", "600-815-9640", bm, "zinc")
    for i in range(6):
        b0 = P.p(cb[0] + 78.0 * math.cos(math.radians(60 * i + 30)), cb[1] + 78.0 * math.sin(math.radians(60 * i + 30)), T["y0"] - 12.0)
        bm = bmesh.new(); FST.ring_washer(bm, b0, -Yu, 0.0065, 0.012, 0.0025); _obj(coll, M, "hydtank_washer", "01643-31232", bm, "zinc")
        bm = bmesh.new(); FST.bolt(bm, b0 - Yu * 0.0025, -Yu, 0.012, 0.030); _obj(coll, M, "hydtank_bolt", "01010-81230", bm, "zinc")
    # ---- крепление (рис. 379): кронштейны 8 и 12 с крышками 15, планки 9 и 13, нижний кронштейн 1 с подушкой 2
    HW._fig("H0100-011029A")
    _saddle(coll, M, T, 1, "561-60-81361", "561-60-81610", "01010-81675", 16.0, 2, "561-60-81320", "hydtank")
    _saddle(coll, M, T, 0, "561-60-81330", "561-60-81610", "01010-81675", 16.0, 3, "561-60-81312", "hydtank", short_bolt="01010-82065")
    _lower_mount(coll, M, T, "hydtank", "561-60-81370", "569-01-81130", 1, "566-54-21920", ("01010-81895", 18.0, 95.0, "01643-31845", 1), ("01010-82050", 20.0, 50.0, "01643-32060", 4))


def build_tanks(coll, M):
    build_fuel_tank(coll, M); build_hyd_tank(coll, M)
    return coll
