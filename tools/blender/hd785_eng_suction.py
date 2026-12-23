"""Трубка всасывания масла и подогреватели поддона A2110-010004 (рис. 54), 23.12.2026.

Оси двигателя, мм: x назад, y вверх, z к левому борту. Масштаб рис. 54: k = 1,093 пкс/мм на увеличенном виде по трубе Ø65.
Снято с рисунка: труба прямая 111 мм от фланца, спуск, стакан сверху в середину короба сетки; короб 82 (вдоль x) × 50 × 196,
труба в 83 мм от правого торца; левая торцевая пластина длиннее короба (127) и выше его на 30 мм, в ней паз в 103,5 мм от переда
и 17 мм над коробом; кронштейн 4: полка 72 × 67 с отверстием в 58 мм от гиба и 23 от кромки, нога 444, паз в 62 мм от низа,
отбортовка 19. Подогреватель 11: фото 600-815-9640 (стержень Ø29 × 145, резьба R1, шестигранник, белая гильза, кабель со штекером).
ОЦЕНКА: стенки, сетка дна, наклон трубы к левому борту (порт насоса z −113, короб z −76…120: на рисунке труба идёт без наклона);
кронштейн повёрнут на болте 5 на 90° против рисунка — иначе болт 7, показанный вдоль z, не проходит сквозь паз ноги."""
import math

import bmesh
import numpy as np

import hd785_eng_lib as L
import hd785_frame as HF
import hd785_oilpump as OP
import hd785_pan as HPN
from hd785_eng_lib import K, V, nrm, pipe, fillet, rev, cut, rpoly, fcyl

FIG = "A2110-010004"
X_, Y_, Z_ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
FST = L.FST
RT, WALL = 32.5, 2.3                                                      # труба Ø65
T_FL = 12.0                                                               # фланец
H5 = V(-199.0, -196.0, 174.0)                                             # болт 5: низ блока у перегородки №3 (отверстие плиты 5121)
YP = -205.0                                                               # низ плиты поддона 5121
T_BR, R10, T10 = 4.5, 17.0, 11.0                                          # лист кронштейна, шайба 10 (сквозь отверстие плиты)
Z_LEG = H5[2] - 58.0                                                      # плоскость ноги со стороны короба
Y_TOP5 = H5[1] - T10                                                      # верх полки кронштейна
P7 = V(H5[0] + 8.5, Y_TOP5 - 444.0 + 62.0, Z_LEG)                         # болт 7
BX0, BY1 = P7[0] - 103.5, P7[1] - 17.0                                    # перед и верх короба
BZ1 = Z_LEG - 3.0; BZ0 = BZ1 - 193.0                                      # левая пластина 3 мм снаружи короба
B_L, B_H, B_T = 82.0, 50.0, 2.5
PX, PZ = BX0 + 41.0, BZ0 + 83.0                                           # ось трубы в коробе


def _eng(p):
    return V(p.x, p.z, -p.y) * 1e3


def port():
    """Центр порта насоса и два резьбовых отверстия фланца (мм)."""
    return _eng(OP.L2W(OP.mm(*OP.PORT, OP.W_PORT))), [_eng(OP.L2W(OP.mm(*e, OP.W_PORT))) for e in OP.EARS]


def axis():
    c, _ = port()
    return [c, c + X_ * 85.0, V(PX, BY1 + 64.0, PZ), V(PX, BY1, PZ)]


def _un(bm, k):
    L.boolean(bm, k, "UNION"); k.free(); return bm


def _box(bm, x0, x1, y0, y1, z0, z1, r=1.2):
    return L.plate(bm, V(0, 0, z0), X_, Y_, Z_, rpoly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r), z1 - z0, (), 0.3)


def tube_body():
    c, ears = port(); P = axis(); y0 = BY1 - B_H
    bm = bmesh.new(); ax = fillet(P, 72.0, 7.0)
    pipe(bm, [ax[0] + X_ * 0.6] + ax[1:-1] + [ax[-1] - Y_ * 6.0], RT, 0.0, 48)
    q = lambda e: (float((e - c) @ Z_), float((e - c) @ Y_))                                       # контур фланца (z, y); нормаль −x: Z × Y = −X
    fl = L.SD.hull_circles([(0, 0, 45.5)] + [(*q(e), 13.0) for e in ears], 40)
    k = bmesh.new(); L.plate(k, c + X_ * T_FL, Z_, Y_, -X_, fl, T_FL, (), 0.8); _un(bm, k)
    k = bmesh.new(); L.torus(k, c + X_ * (T_FL + 0.4), X_, RT + 0.6, 4.0, 48, 12); _un(bm, k)            # шов трубы на фланце
    k = bmesh.new(); _box(k, BX0, BX0 + B_L, y0, BY1, BZ0 + 1.0, BZ1 - 1.0, 4.0); _un(bm, k)
    k = bmesh.new(); _box(k, BX0 - 2.0, BX0 + B_L + 2.0, y0 - 0.6, y0 + 10.0, BZ0 + 0.7, BZ1 - 0.7); _un(bm, k)    # рамка сетки
    k = bmesh.new(); L.torus(k, V(PX, BY1 + 0.4, PZ), Y_, RT + 0.6, 4.0, 48, 12); _un(bm, k)                         # шов стакана
    k = bmesh.new(); L.plate(k, V(BX0, BY1, BZ0), X_, Y_, Z_, rpoly([(-8, -B_H - 1), (B_L + 6, -B_H - 1), (B_L + 6, 6), (-8, 6)], 6.0), 3.0, (), 0.4); _un(bm, k)
    lp = rpoly([(-0.7, -B_H - 1.3), (100, -B_H - 1.3), (127, -26), (127, 30), (40, 32), (-0.7, 0.7)], [2, 4, 4, 6, 6, 2])
    k = bmesh.new(); L.plate(k, V(BX0, BY1, BZ1), X_, Y_, Z_, lp, 3.0, [_slot(103.5, 17.0, 7.0, 5.6)], 0.4); _un(bm, k)
    # полость: канал трубы и короб
    k = bmesh.new(); pipe(k, [ax[0] - X_ * 2.0] + ax[1:-1] + [ax[-1] - Y_ * 9.0], RT - WALL, 0.0, 48); L.boolean(bm, k, "DIFFERENCE"); k.free()
    k = bmesh.new(); _box(k, BX0 + B_T, BX0 + B_L - B_T, y0 + 2.0, BY1 - B_T, BZ0 + 3.0 + 0.4, BZ1 - 0.4, 2.0); L.boolean(bm, k, "DIFFERENCE"); k.free()
    # отверстия фланца, канавка кольца, сетка дна
    cut(bm, [(e + X_ * T_FL, -X_, 6.6, T_FL + 1.0) for e in ears])
    L.cut_rev(bm, c, X_, [(39.4, -1.0), (43.4, -1.0), (43.4, 2.4), (39.4, 2.4)], 64)
    h = [(V(BX0 + 9.0 + 8.0 * i + (4.0 if j % 2 else 0.0), y0 - 0.6, BZ0 + 11.0 + 7.4 * j), Y_, 2.7, 4.2) for j in range(24) for i in range(9 if j % 2 == 0 else 8)]
    return cut(bm, h, 12)


def _slot(u, v, a, r, n=10):
    P = [(u + a / 2 + r * math.cos(t), v + r * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n + 1)]
    return P + [(u - a / 2 + r * math.cos(t), v + r * math.sin(t)) for t in np.linspace(math.pi / 2, 1.5 * math.pi, n + 1)]


def bracket(k):
    """6215-51-6241: полка под болт 5, нога с пазом, отбортовка вдоль ноги."""
    x0, x1 = H5[0] - 33.5, H5[0] + 33.5; yb = Y_TOP5 - 444.0; zi = Z_LEG
    bm = bmesh.new(); xm = 0.5 * (x0 + x1); s = 72.0 + 444.0
    # линия гиба: по полке от свободной кромки к ноге, вниз; толщина — внутрь угла
    S = L.strip(bm, [(72.0, 0.0), (0.0, 0.0), (0.0, -444.0)], 6.0, x1 - x0, T_BR, V(xm, Y_TOP5, zi), Z_, Y_, X_, holes=(), ends=(3.0, 3.0))
    cut(bm, [(V(H5[0], Y_TOP5 + 1.0, H5[2]), -Y_, 5.6, T_BR + 2.0)])
    q = bmesh.new(); L.plate(q, V(P7[0], P7[1], zi - 1.0), X_, Y_, Z_, _slot_v(0, 0, 12.0, 5.6), T_BR + 2.0, (), 0.0); L.boolean(bm, q, "DIFFERENCE"); q.free()
    q = bmesh.new(); L.plate(q, V(x1 - T_BR, 0, 0), Z_, Y_, -X_, rpoly([(zi + 0.6, yb + 70.0), (zi + 19.0, yb + 82.0), (zi + 19.0, Y_TOP5 - 30.0), (zi + 0.6, Y_TOP5 - 18.0)], [0.5, 5, 5, 0.5]), T_BR, (), 0.4)
    bmesh.ops.translate(q, verts=q.verts, vec=HF._bl(L.mv((T_BR - 0.05, 0, 0)))); _un(bm, q)
    k.ob("bracket4", "6215-51-6241", bm)


def _slot_v(u, v, a, r, n=10):
    P = [(u + r * math.cos(t), v + a / 2 + r * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]
    return P + [(u + r * math.cos(t), v - a / 2 + r * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, n + 1)]


def heater(k, sb, p):
    """600-815-9640 от лица бобышки p наружу (нормаль sb·z): стержень внутрь, резьба R1, буртик, шестигранник, гильза."""
    a = Z_ * sb; bm = bmesh.new()
    rev(bm, p, a, [(0, -145.0), (13.0, -145.0), (14.5, -143.5), (14.5, -20.0), (15.4, -19.0), (16.3, 1.0), (16.3, 3.0), (23.0, 3.2), (24.0, 4.0), (24.0, 7.0), (0, 7.0)], 48, False)
    FST.hex_body(bm, L.mv(p + a * 7.02), L.dv(a), 0.0335, 0.015, conv=HF._bl)
    rev(bm, p + a * 22.05, a, [(0, 0), (21.0, 0), (21.0, 4.0), (17.0, 6.0), (0, 6.0)], 48, False)
    k.ob("heater11", "600-815-9640", bm)
    bm = bmesh.new(); rev(bm, p + a * 28.1, a, [(0, 0), (15.5, 0), (15.5, 20.0), (11.0, 24.0), (9.0, 38.0), (6.0, 40.0), (0, 40.0)], 36, False); k.ob("heater11_sleeve", "600-815-9640", bm, "plastic", L.PL)
    return p + a * 68.0


def harness(k, sb, tips):
    """Кабели двух подогревателей борта сходятся и идут к сдвоенному штекеру (рис. 54); трасса ОЦЕНКА: вдоль стенки поддона назад."""
    a = Z_ * sb; m = 0.5 * (tips[0] + tips[1]) + X_ * 45.0 - a * 6.0
    for i, t in enumerate(tips):
        o = Y_ * (3.4 if i == 0 else -3.4); pts = [t, t + a * 16.0, V(m[0] - 20.0, t[1], (t + a * 16.0)[2]), m + o * 1.0 + a * 0.0, m + X_ * 95.0 + o]
        P = fillet([pts[0], pts[1], pts[1] + X_ * 26.0, m + X_ * 22.0 + o, pts[4]], [13.0, 14.0, 14.0]); P = L.flex(P, (), 22.0, rmin=18.0); bm = bmesh.new(); pipe(bm, P, 3.2, 0.0, 14); k.ob("heater11_cable", "600-815-9640", bm, "rubber", L.RB)
        e = P[-1]; bm = bmesh.new(); _box(bm, e[0] - 1.0, e[0] + 26.0, *((e[1], e[1] + 11.0) if i == 0 else (e[1] - 11.0, e[1])), e[2] - 8.5, e[2] + 8.5, 1.5)
        k.ob("heater11_connector", "600-815-9640", bm, "black", L.PL)


def build(coll, M):
    k = K(coll, M, FIG, "su_"); c, ears = port()
    k.ob("tube1", "6215-51-6362", tube_body())
    k.oring("07000-E2080", c + X_ * 1.35, X_, 41.4, 1.5)
    for e in ears:
        k.bolt("01010-81235", e + X_ * T_FL, X_)
    bracket(k)
    # шайба 10 сквозь отверстие плиты 5121 до блока, болт 5 с шайбой 6 снизу
    k.spacer("6141-25-3770", H5, -Y_, 5.5, R10, T10, "washer10")
    k.bolt("01010-81030", V(H5[0], Y_TOP5 - T_BR, H5[2]), -Y_, "01643-31032", into="cylinder_block", grip=T10 + T_BR)
    k.need("pan_under_plate", V(H5[0], YP, H5[2]), Y_, 18.0, 10.0, "проход шайбы 6141-25-3770")
    # болт 7: головка с левого борта; втулка 9 — нога кронштейна — пластина короба — втулка 9 — гайка 8
    k.spacer("6110-23-6490", V(P7[0], P7[1], Z_LEG + T_BR), Z_, 5.4, 10.5, 5.0, "spacer9"); k.spacer("6110-23-6490", V(P7[0], P7[1], Z_LEG - 3.0), -Z_, 5.4, 10.5, 5.0, "spacer9")
    k.bolt("01010-81030", V(P7[0], P7[1], Z_LEG + T_BR + 5.0), Z_); k.nut("01580-01008", V(P7[0], P7[1], Z_LEG - 8.0), -Z_)
    for sb in (1, -1):
        tips = [heater(k, sb, V(x * 1e3, y * 1e3, s * (HPN.WZ * 1e3 + 18.0))) for s, x, y in HPN.PLUGS if s == sb]
        harness(k, sb, tips)
    return coll
