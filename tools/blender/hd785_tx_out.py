"""Узел выхода КПП HD785-7: вал с фланцем, подшипник 110 × 200 × 38, разрезное кольцо, шестерня датчика оборотов, крышка с манжетой, крепёж
заднего корпуса, рым-болты и крышки канала (рис. 267).

Группы F3300-008019 / 008020 (задний корпус и выход) в нашей выгрузке каталога отсутствуют: номера деталей выхода — НЕТ ДАННЫХ, размеры — с разреза
9JB04221 (сетка `tx/uv.py`, ± 0,6 мм). Оси узла, мм: u назад, v вверх, w влево; сетки пишутся в осях Blender (u, −w, v)."""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import hd785_couplings as CP
import hd785_eng_lib as L
import hd785_fastener as FST
import hd785_frame as HF
import hd785_sdf as SD
import hd785_tx_case as C
import hd785_tx_dims as D
from hd785_eng_lib import V, bl, db, dv, mv

FIG, ND = "F3300-008018A", "НЕТ ДАННЫХ"
U = (1.0, 0.0, 0.0)
R_CB, R_DUST = 131.6, 78.95                          # болты крышки; шейка под пыльник
Z_SPEED = 60                                          # зубья шестерни датчика — ОЦЕНКА (на разрезе число не указано)
SEAT = 848.2                                          # цековка под шайбы болтов заднего корпуса


def pt(R, a, u):
    v, w = C.polar(R, a); return V(u, v, w)


def bearing(k, pn, u0, d, Do, B, rb, n, tag):
    """Шарикоподшипник: кольца с дорожками, шарики, клёпаный сепаратор — отдельные объекты одной позиции."""
    ri, ro, rm = d / 2, Do / 2, (d + Do) / 4; sh = 0.42 * rb; g = 0.02; hw = math.sqrt((rb + g) ** 2 - (rb + g - sh) ** 2); r1, r2 = rm - rb - g + sh, rm + rb + g - sh; c = 2.0
    arc = lambda s: [(rm + s * math.sqrt((rb + g) ** 2 - t * t), B / 2 + t) for t in np.linspace(-hw, hw, 11)]
    bm = bmesh.new(); L.rev(bm, (u0, 0, 0), U, [(ri, c), (ri + c, 0), (r1, 0)] + arc(-1) + [(r1, B), (ri + c, B), (ri, B - c)], 96); k.ob(tag + "_inner", pn, bm)
    bm = bmesh.new(); L.rev(bm, (u0, 0, 0), U, [(ro, c), (ro - c, 0), (r2, 0)] + arc(1) + [(r2, B), (ro - c, B), (ro, B - c)], 96); k.ob(tag + "_outer", pn, bm)
    bm = bmesh.new(); cs = [pt(rm, 360.0 * i / n, u0 + B / 2) for i in range(n)]
    for q in cs:
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=rb / 1e3, matrix=Matrix.Translation(bl(q)))
    k.ob(tag + "_balls", pn, bm)
    # сепаратор: волнистая лента толщиной 2 мм — огибает шарики, между ними половины сходятся
    for s, nm in ((-1, "a"), (1, "b")):
        bm = bmesh.new(); m = 12 * n; rg = []
        for i in range(m):
            t = 2 * math.pi * i / m; x = ((t * n / (2 * math.pi) + 0.5) % 1.0 - 0.5) * 2 * math.pi * rm / n; h = math.sqrt(max(0.0, (rb + 0.25) ** 2 - x * x)) if abs(x) < rb else 0.0
            h = max(h * 0.86 if h * 0.86 < rb * 0.86 else rb * 0.86, 0.05); y0 = s * h if abs(x) < rb * 0.995 else s * 0.05; wd = 0.22 * rb
            sp = max(0.0, 1.0 - (x / (rb + 0.25)) ** 2) ** 0.5; y0 = s * max(0.05, (rb + 0.25) * sp)
            rg.append([bm.verts.new(bl(V(u0 + B / 2 + y0 + s * o, (rm + z) * math.cos(t), (rm + z) * math.sin(t)))) for z, o in ((-wd, 0.0), (wd, 0.0), (wd, 1.8), (-wd, 1.8))])
        for i in range(m):
            p, q = rg[i], rg[(i + 1) % m]
            for j in range(4):
                bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); k.ob(tag + "_cage_" + nm, pn, bm)


def cover_field(P):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]; r = np.hypot(v, w); Q = np.stack([u, r], 1)
    pr = [(1022.4, 0), (1022.4, 109.95), (1033.0, 109.95), (1033.0, 131.7), (1069.8, 131.7), (1069.8, 109.0), (1072.6, 108.0), (1072.6, 95.0), (1076.5, 91.0), (1083.4, 91.0), (1083.4, 88.6), (1090.4, 88.6), (1090.4, 0)]
    o = SD.poly2d(Q, np.array(pr, float))
    for s in (1, -1):
        for a in C.COVER_B:
            q = C.polar(R_CB, s * a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 19.8, np.maximum(1033.0 - u, u - 1069.8)), 6.0)
    for u0, u1, rb in ((1000, 1060.0, 100.0), (1059, 1063.0, 88.0), (1062, 1067.0, 77.0), (1066.2, 1087.0, 80.0), (1086, 1092.0, 81.5)):
        o = np.maximum(o, -np.maximum(r - rb, np.maximum(u0 - u, u - u1)))
    return np.maximum(np.maximum(o, 1022.4 - u), u - 1090.4)


def thread_eye(k, pn, p):
    """Рым-болт 04530-13045: DIN 580 M30 (кольцо 60 / 108, бурт Ø65), плоскость кольца поперёк агрегата (вид сзади)."""
    p = V(p); R, r = 42.0, 12.0; h = 53.5; bm = bmesh.new(); L.torus(bm, p + V(0, h, 0), U, R, r, 64, 20)
    c = bmesh.new(); L.rev(c, p, (0, 1, 0), [(0, 0), (31.5, 0), (32.5, 1.0), (32.5, 9.0), (27.0, 12.5), (17.0, 17.0), (14.0, 24.0), (0, 24.0)], 48, False); L.boolean(bm, c, "UNION")
    s = bmesh.new(); FST.stud(s, mv(p - V(0, 45.0, 0)), dv((0, 1, 0)), 0.030, 0.0449, conv=HF._bl); me = bpy.data.meshes.new("_s"); s.to_mesh(me); s.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return k.ob("eyebolt", pn, bm)


def diamond(bm, u, v, t, holes):
    """Ромб крышки 3EC-12-61350: круг R 39,5 и два ушка по вертикали (рис. 267)."""
    poly = SD.hull_circles([(0.0, 0.0, 39.5), (0.0, 39.5, 15.0), (0.0, -39.5, 15.0)], 20)
    L.plate(bm, V(u, v, 0.0) + V(0, 0, t[0]), V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), poly, t[1] - t[0], holes, r=0.8)


W_COV = 338.0                                         # привалочная плоскость крышек канала


def build(coll, M, only=None):
    k = L.K(coll, M, FIG)
    # вал выхода с фланцем (готовый, hd785_couplings)
    bm = CP.info("вал выхода КПП", CP.shaft_tx()); T = CP.frame(bl((D.U_FLANGE[1] - 0.4, 0, 0)), db(U), db((0, 0, 1))); bm.transform(T); k.ob("tx_out_shaft", ND, bm)
    # разрезное кольцо: две половины в канавке вала
    for s, nm in ((0.0, "a"), (180.0, "b")):
        bm = bmesh.new(); pr = [(47.2, 1005.4), (50.2, 1002.9), (61.8, 1002.9), (64.9, 1005.9), (64.9, 1018.7), (61.8, 1021.8), (50.2, 1021.8), (47.2, 1018.8)]; n = 36; rg = []
        for i in range(n + 1):
            a = s + 0.35 + 179.3 * i / n; rg.append([bm.verts.new(bl(pt(r, a, u))) for r, u in pr])
        for i in range(n):
            for j in range(8):
                bm.faces.new((rg[i][j], rg[i][(j + 1) % 8], rg[i + 1][(j + 1) % 8], rg[i + 1][j]))
        bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); k.ob("tx_split_ring_" + nm, ND, bm)
    # шестерня датчика оборотов
    g = CP.teeth(Z_SPEED, 85.6, 91.0, 0.56, 0.36); bm = bmesh.new(); L.plate(bm, (996.5, 0, 0), V(0, 1, 0), V(0, 0, 1), V(1, 0, 0), g, 14.0, (), r=0.4)
    c = bmesh.new(); L.rev(c, (0, 0, 0), U, [(55.4, 993.7), (55.4, 1001.4), (65.15, 1001.4), (65.15, 1012.0), (67.5, 1012.0), (72.0, 1010.5), (84.6, 1010.5), (84.6, 996.0), (83.4, 995.4), (83.4, 984.0), (78.3, 984.0), (78.3, 988.6), (70.3, 988.6), (70.3, 993.7)], 120)
    x = bmesh.new(); L.cyl(x, (990.0, 0, 0), U, 76.0, 30.0, 120); L.boolean(bm, x, "DIFFERENCE"); L.boolean(bm, c, "UNION"); k.ob("tx_speed_gear", ND, bm)
    bm = bmesh.new(); FST.pin(bm, mv(pt(61.8, 0, 980.4)), dv(U), 0.0032, 0.0205, conv=HF._bl); k.ob("pin", ND, bm)
    bearing(k, "(110×200×38, НЕТ ДАННЫХ)", 1022.0, 110.0, 200.0, 38.0, 13.0, 10, "tx_bearing_out")
    # крышка, кольцо, манжета, пыльник
    bm = C.mesh(cover_field, (1019, -156, -156), (1093, 156, 156), 1.6); n = C.main_shell(bm); print("крышка: оболочки", n[:3])
    L.cut(bm, [(pt(R_CB, s * a, 1032.0), U, 8.75, 40.0) for s in (1, -1) for a in C.COVER_B], 32); k.ob("tx_out_cover", ND, bm, "steel", C.CAST)
    k.oring("(219,3×5,7, НЕТ ДАННЫХ)", V(1030.1, 0, 0), U, 112.9, 2.8)
    bm = bmesh.new(); L.rev(bm, (0, 0, 0), U, [(67.5, 1066.6), (79.9, 1066.6), (79.9, 1085.8), (77.2, 1085.8), (77.2, 1069.4), (71.0, 1069.4), (69.2, 1074.0), (69.6, 1079.2), (67.4, 1081.0), (65.05, 1077.2), (66.4, 1072.6), (65.7, 1067.6)], 96); k.ob("tx_out_seal", ND, bm, "rubber", L.RB)
    bm = bmesh.new(); L.rev(bm, (0, 0, 0), U, [(R_DUST, 1091.0), (R_DUST, 1099.0), (91.0, 1099.0), (91.0, 1084.2), (89.0, 1084.2), (89.0, 1096.6), (82.0, 1096.6), (82.0, 1091.0)], 96); k.ob("tx_dust_seal", ND, bm, "steel")
    for s in (1, -1):
        for a in C.COVER_B:
            k.bolt("01010-81670", pt(R_CB, s * a, 1069.8), U, "01643-31645")
    # болты и штифт заднего корпуса
    for a in C.A_REAR:
        k.bolt("01010-81850", pt(C.R_REAR_B, a, SEAT), U, "01643-31845")
    bm = bmesh.new(); FST.pin(bm, mv((805.0, -344.0, 0)), dv(U), 0.010, 0.043, conv=HF._bl); k.ob("pin", "566-15-11260", bm)
    # рым-болты, корковые пробки, крышки канала
    for s in (1, -1):
        thread_eye(k, "04530-13045", (C.EYE[0], C.EYE[2], s * C.EYE[1]))
        bm = bmesh.new(); L.rev(bm, (C.LUG_F[0], C.LUG_F[2] - 22.0, s * C.LUG_F[1]), (0, 1, 0), [(0, 0), (12.6, 0), (13.1, 0.6), (13.1, 21.0), (17.6, 22.2), (19.0, 38.0), (15.5, 38.0), (10.0, 6.0), (0, 6.0)], 40, False); k.ob("cork_plug", "07049-03038", bm, "rubber", 240.0)
    for uc, vc in C.COVERS:
        bm = bmesh.new(); diamond(bm, uc, vc, (W_COV, W_COV + 9.0), [(0.0, s * 39.5, 5.5) for s in (1, -1)]); k.ob("cover", "3EC-12-61350", bm)
        k.oring("07000-72055", V(uc, vc, W_COV - 1.25), (0, 0, 1), 28.7, 1.25)
        for s in (1, -1):
            k.bolt("01010-81035", (uc, vc + s * 39.5, W_COV + 9.0), (0, 0, 1), "01643-31032")
    return k


def case_holes():
    """Отверстия корпуса 561-15-81031 под детали этого модуля: [(точка, ось внутрь, r, глубина)]."""
    h = [(pt(C.R_REAR_B, a, 831.0), (-1, 0, 0), L.TAP[18], 38.0) for a in C.A_REAR] + [(V(831.0, -344.0, 0), (-1, 0, 0), 10.02, 30.0)]
    for s in (1, -1):
        h += [(V(C.EYE[0], C.EYE[2], s * C.EYE[1]), (0, -1, 0), 13.25, 52.0), (V(C.LUG_F[0], C.LUG_F[2], s * C.LUG_F[1]), (0, -1, 0), 13.25, 46.0)]
    for uc, vc in C.COVERS:
        h += [(V(uc, vc + s * 39.5, W_COV), (0, 0, -1), L.TAP[10], 27.0) for s in (1, -1)]
    return h + [(pt(Rb, a, D.U_CASE[0]), (1, 0, 0), L.TAP[16], 42.0) for Rb, a in C.F_BOLT]


def rear_holes():
    """Отверстия заднего корпуса: проходные под 16 болтов с цековкой, штифт, резьба крышки и кронштейна датчика."""
    h = [(pt(C.R_REAR_B, a, 830.0), U, 9.5, 30.0) for a in C.A_REAR] + [(pt(C.R_REAR_B, a, q), (-1, 0, 0), 18.5, q - SEAT) for a in C.A_REAR for q in ((985.0 if 75 < abs(a) < 100 else 875.0),)]          # у боковых опор цековка идёт сквозь прилив (вид S)
    h += [(V(830.0, -344.0, 0), U, 10.02, 30.0)] + [(pt(R_CB, s * a, 1033.0), (-1, 0, 0), L.TAP[16], 38.0) for s in (1, -1) for a in C.COVER_B]
    return h + [(V(939.5, 246.0, s * 54.5), (-1, 0, 0), L.TAP[10], 27.0) for s in (1, -1)]
