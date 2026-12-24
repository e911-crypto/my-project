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
            t = 2 * math.pi * i / m; x = ((t * n / (2 * math.pi) + 0.5) % 1.0 - 0.5) * 2 * math.pi * rm / n; h = math.sqrt(max(0.0, (rb + 0.6) ** 2 - x * x)) if abs(x) < rb else 0.0
            h = max(h * 0.86 if h * 0.86 < rb * 0.86 else rb * 0.86, 0.05); y0 = s * h if abs(x) < rb * 0.995 else s * 0.05; wd = 0.22 * rb
            sp = max(0.0, 1.0 - (x / (rb + 0.6)) ** 2) ** 0.5; y0 = s * max(0.05, (rb + 0.6) * sp)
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
        for a in C.COVER_B + [C.COVER_X]:
            q = C.polar(R_CB, s * a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 19.8, np.maximum(1033.0 - u, u - 1069.8)), 6.0)
    o = np.maximum(o, np.where(r > 109.9, np.maximum(1033.0 - u, np.where(r > 112.0, u - 1069.8, -99.0)), -99.0))            # лепестки вровень с плоскостями крышки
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


W_COV = C.W_COVER                                         # привалочная плоскость крышек канала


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
    L.cut(c, [(pt(61.8, 0, 993.7), U, 3.21, 9.5)])
    x = bmesh.new(); L.cyl(x, (990.0, 0, 0), U, 76.0, 30.0, 120); L.boolean(bm, x, "DIFFERENCE"); L.boolean(bm, c, "UNION"); k.ob("tx_speed_gear", ND, bm)
    bm = bmesh.new(); FST.pin(bm, mv(pt(61.8, 0, 980.4)), dv(U), 0.0032, 0.0205, conv=HF._bl); k.ob("pin", ND, bm)
    bearing(k, "(110×200×38, НЕТ ДАННЫХ)", 1022.0, 110.0, 200.0, 38.0, 13.0, 10, "tx_bearing_out")
    # крышка, кольцо, манжета, пыльник
    bm = C.mesh(cover_field, (1019, -156, -156), (1093, 156, 156), 1.6); n = C.main_shell(bm); print("крышка: оболочки", n[:3])
    L.cut(bm, [(pt(R_CB, s * a, 1032.0), U, 8.75, 40.0) for s in (1, -1) for a in C.COVER_B] + [(pt(R_CB, s * C.COVER_X, 1032.0), U, L.TAP[16], 40.0) for s in (1, -1)], 32); k.ob("tx_out_cover", ND, bm, "steel", C.CAST)
    q = L.rpoly([(1033.0, 110.0), (1033.0, 117.55), (1025.45, 110.0)], 1.1, 6); bm = bmesh.new(); L.rev(bm, (0, 0, 0), U, [(r, u) for u, r in q], 160); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # кольцо Ø5,7, сжатое в треугольной канавке
    k.ob("oring", "(219,3×5,7, НЕТ ДАННЫХ)", bm, "rubber", L.RB)
    bm = bmesh.new(); L.rev(bm, (0, 0, 0), U, [(67.5, 1066.6), (79.9, 1066.6), (79.9, 1085.8), (77.2, 1085.8), (77.2, 1069.4), (71.0, 1069.4), (69.2, 1074.0), (69.6, 1079.2), (67.4, 1081.0), (65.05, 1077.2), (66.4, 1072.6), (65.7, 1067.6)], 96); k.ob("tx_out_seal", ND, bm, "rubber", L.RB)
    bm = bmesh.new(); L.rev(bm, (0, 0, 0), U, [(R_DUST, 1091.0), (R_DUST, 1094.5), (80.9, 1099.0), (91.0, 1099.0), (91.0, 1084.2), (89.0, 1084.2), (89.0, 1096.6), (82.0, 1096.6), (82.0, 1091.0)], 96); k.ob("tx_dust_seal", ND, bm, "steel")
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
    parts267(k)
    return k


def parts267(k):
    """Рис. 267: втулки 27 / 28 / 29 с кольцами 25 / 26, кольца площадки 15, 17, 18, 21, пробки 2 / 3 с болтами 4 и шайбами 5 в перегородке."""
    UP = V(0, 1, 0)
    for (u, w), pn, vb in zip(SLEEVES, ("561-15-41330", "569-15-31310", "569-15-31310", "561-15-71330", "561-15-71330"), (234.6, 257.0, 257.0, 267.6, 267.6)):
        g2 = vb + 5.6; g1 = 295.9 if vb > 260 else 294.1                                                  # канавки колец Ø22 (нижняя) и Ø25 (верхняя), ширина 4,7 (разрез)
        pr = [(8.75, vb), (12.9, vb), (13.95, vb + 1.0), (13.95, g2 - 2.35), (11.0, g2 - 2.35), (11.0, g2 + 2.35), (13.95, g2 + 2.35), (13.95, 288.0), (15.5, 288.5), (15.5, g1 - 2.35), (12.5, g1 - 2.35), (12.5, g1 + 2.35), (15.5, g1 + 2.35), (15.5, 302.0), (14.5, 303.0),
              (10.0, 303.0), (10.0, 283.4), (8.75, 282.1)]
        bm = bmesh.new(); L.rev(bm, (u, 0, w), UP, pr, 72); k.ob("oil_sleeve", pn, bm, "steel")
        k.oring("07000-73025", V(u, g1, w), UP, 14.03, 1.53); k.oring("07000-73022", V(u, g2, w), UP, 12.5, 1.5)
    bm = bmesh.new(); FST.pin(bm, mv((D.U_CASE[0] - 14.0, *DOWEL)), dv(U), 0.007, 0.034, conv=HF._bl); k.ob("pin", "04020-01434", bm)
    ell = lambda r, u, a, b: [(r + b * math.cos(t), u + a * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]                    # большие кольца стыков, сжатые в углах расточек (разрез 9JB04221)
    for pn, q in (("569-15-59110", ell(266.25, D.U_CASE[0] + 2.7, 2.68, 4.2)), ("198-22-69640", ell(321.75, D.U_CASE[1] - 2.5, 2.48, 3.2))):
        bm = bmesh.new(); L.rev(bm, (0, 0, 0), U, q, 240); k.ob("oring", pn, bm, "rubber", L.RB)
    k.oring("07000-73045", V(D.U_CASE[1] - 1.37, C.GAL[0], C.GAL[1]), U, 23.9, 1.37)
    f = C.V_PAD - 1.37
    for u, w in SLEEVES + [(290.0, -40.0), (290.0, 49.0)]:
        k.oring("07000-73045", V(u, f, w), UP, 23.9, 1.37)
    for u, w in DRAINS + [(181.6, 2.6)]:
        k.oring("07000-73032", V(u, f, w), UP, 17.5, 1.37)
    k.oring("07000-72020", V(162.0, C.V_PAD - 0.9, 122.0), UP, 11.2, 0.9)
    for v, w in C.PLUG:
        p = V(0, v, w); rub = lambda a, b: [(15.6, a), (18.0, a + 0.6), (18.0, b - 0.6), (15.6, b)]
        # 2: ступица r 10 с отверстием Ø9, кольцевая выборка со стороны головки болта, привулканизированный обод; 3: зеркально, резьба М8
        for pn, tag, u0, s in (("567-15-41270", "core_plug_front", 275.6, 1.0), ("567-15-41280", "core_plug_rear", 308.4, -1.0)):
            X = V(s, 0, 0); q = p + V(u0, 0, 0); d = 3.4 if s > 0 else 0.4; ri = 4.5 if s > 0 else 3.4
            bm = bmesh.new(); L.rev(bm, q, X, [(ri, d), (10.0, d), (10.3, 6.8), (15.0, 6.8), (15.0, 0.3), (15.55, 0.3), (15.55, 8.9), (ri, 8.9)], 64); k.ob(tag, pn, bm, "steel")
            bm = bmesh.new(); L.rev(bm, q, X, rub(0.3, 8.9), 64); k.ob(tag + "_rim", pn, bm, "rubber", L.RB)
        k.bolt("01010-80835", p + V(279.0, 0, 0), (-1, 0, 0), "01643-30823")


def case_holes():
    """Отверстия корпуса 561-15-81031 под детали этого модуля: [(точка, ось внутрь, r, глубина)]."""
    h = [(pt(C.R_REAR_B, a, 831.0), (-1, 0, 0), L.TAP[18], 38.0) for a in C.A_REAR] + [(V(831.0, -344.0, 0), (-1, 0, 0), 10.02, 30.0)]
    for s in (1, -1):
        h += [(V(C.EYE[0], C.EYE[2], s * C.EYE[1]), (0, -1, 0), 13.25, 52.0), (V(C.LUG_F[0], C.LUG_F[2], s * C.LUG_F[1]), (0, -1, 0), 13.25, 46.0)]
    for s in (1, -1):                                                                      # обработанные площадки приливов
        h += [(V(C.LUG_F[0], C.LUG_F[2] + 18.0, s * C.LUG_F[1]), (0, -1, 0), 20.5, 18.0), (V(C.EYE[0], C.EYE[2] + 6.0, s * C.EYE[1]), (0, -1, 0), 33.5, 6.0)]
    for uc, vc in C.COVERS:
        h += [(V(uc, vc, W_COV), (0, 0, -1), 30.8, 2.0, 26.55)]                               # канавка кольца 07000-72055
        h += [(V(uc, vc + s * 39.5, W_COV), (0, 0, -1), L.TAP[10], 27.0) for s in (1, -1)]
    F0 = D.U_CASE[0]
    h += [(pt(r, a, F0), (1, 0, 0), 7.02, 20.5) for r, a in D.PIN2]                          # штифты 2 рис. 261 04020-01434: на рисунке — позади плиты 71181, входят в корпус
    h += [(V(F0, v, w), (1, 0, 0), ro, dp, ri) for v, w, ri, ro, dp in ((-305.2, 0.0, 27.2, 30.7, 2.75), (266.0, 120.0, 15.6, 19.9, 2.75), (-94.0, 279.0, 18.6, 23.0, 2.75), (0.0, -288.0, 9.6, 12.6, 1.85))]      # кольца 16, 20, 23, 17 рис. 267
    return h + [(pt(Rb, a, F0), (1, 0, 0), L.TAP[16], 34.0) for Rb, a in C.F_BOLT]


def blind(p, a, r, d, end=3.0):
    """Глубина глухой резьбы: не больше d и не ближе end мм к полости (по полю отливки)."""
    T = np.arange(1.0, d + end + 0.1, 0.5); x, y, _ = L.frame(np.array(a, float)); m = np.full(len(T), -1e3)
    for k in np.arange(0, 2 * math.pi, math.pi / 4):
        m = np.maximum(m, C.case_field(np.array(p, float) + T[:, None] * np.array(a, float) + r * (math.cos(k) * np.array(x) + math.sin(k) * np.array(y))))
    out = np.where(m > 0)[0]; dd = d if not len(out) else min(d, T[out[0]] - end)
    if dd < 16:
        print("РЕЗЬБА мелкая", np.round(p, 1), "глубина %.1f" % dd, flush=True)
    return dd


DOWEL = D.PIN11                                                                  # штифт 11 04020-01434 на переднем торце: v, w (рис. 267, ±2)
BOLT24 = D.BOLT24                                               # резьба М10 под болты 24 01010-81020 (рис. 267; второе отверстие было принято за масляный порт r 13,5)
SLEEVES = [(115.5, -17.0), (499.0, 4.0), (597.0, 4.0), (648.0, -24.0), (648.0, 33.0)]          # H, 3, 2, 1, R
DRAINS = [(142.0, -54.0), (206.0, -30.0), (257.0, -1.0), (320.0, 12.0), (401.0, 1.0), (501.0, -43.0), (589.0, -42.0), (642.0, -72.0), (502.0, 53.0), (606.0, 55.0)]     # сливы клапанов 1…8 и сапун ×2


def mill_case():
    """Механообработка корпуса, не связанная с деталями этого модуля: торцы и площадки (брусья), расточки, отверстия площадок клапанов
    (docs/measure/tx_ctrl.md, разделы 4 и 7), бобышек, косынок и фланца поддона (раздел 8). Глубины — ОЦЕНКА."""
    a, b = D.U_CASE; T = L.TAP[10]; dn = (0, -1, 0)
    h = [((a - 6, -480, -480), (a, 480, 480)), ((b, -480, -480), (b + 6, 480, 480)), ((-20, C.V_FOOT - 8, -480), (815, C.V_FOOT, 480)),
         ((55, C.V_PAD, -130), (700, C.V_PAD + 9, 180)), ((170, -209.5, C.W_VPAD), (300, -42, C.W_VPAD + 40)), ((299, -208.0, C.W_VPAD), (333.0, -42, C.W_VPAD + 40)), ((299, -240.5, 324.0), (331.5, -207.9, C.W_VPAD + 40)), ((331, -158.0, C.W_VPAD), (345.5, -42, C.W_VPAD + 40))]
    h += [(V(a, 0, 0), U, D.R_FRONT, 25.4), (V(b, 0, 0), (-1, 0, 0), 325.0, 5.0), (V(b, 0, 0), (-1, 0, 0), 318.5, 19.0)]
    pad = lambda u, w, r, d: (V(u, C.V_PAD, w), dn, r, d)
    ri = lambda u: float(C.r_out(np.array([u]))[0]) - C.T_WALL
    thru = lambda u, w, r: pad(u, w, r, C.V_PAD - math.sqrt(min(ri(u - r), ri(u + r)) ** 2 - (abs(w) + r) ** 2) + 4.0)                       # до полости корпуса
    for u, w in SLEEVES:                 # расточка Ø31 под бурт втулок поз. 27 / 28 / 29, вокруг — кольцевая канавка 07000-73045 (разрез 9JB04221: r 20,4…25,4, глубина 2,7)
        h += [(*pad(u, w, 25.5, 2.75), 20.7), thru(u, w, 15.6)]
    # кольца площадки по выноскам рис. 267 (u + w по горизонтали, расхождение ≤ 3 мм): 21 — 07000-73045 ×7 (H, блокировка, 4, 3, 2, 1, R), 15 — 07000-73032 ×10 (сливы и сапун), 18 — L, 17 — вход к фильтру;
    # гнёзда по JIS B 2401: сечение 3,5 → глубина 2,75; 2,4 → 1,8. Ø40 сливов на рис. 267 — это гнездо кольца, сам канал Ø30 (ОЦЕНКА)
    h += [q for u, w in DRAINS for q in (thru(u, w, 15.0), pad(u, w, 19.5, 2.75))]
    h += [q for u, w, r, d, rg, dg in ((181.6, 2.6, 14.0, 34.0, 19.5, 2.75), (162.0, 122.0, 9.0, 28.0, 12.5, 1.8)) for q in (pad(u, w, r, d), pad(u, w, rg, dg))]
    h += [q for w in (-40.0, 49.0) for q in ((*pad(290.0, w, 25.5, 2.75), 20.7), pad(290.0, w, 14.0, 5.0))]                       # порты в каналы перегородки: Ø28, кольцевая канавка (разрез)
    h += [pad(u, w, T, 24.0) for u, w in zip((103.3, 82.0, 296.8, 227.2, 340.3, 447.7, 521.6, 545.5, 671.2, 671.2, 551.6, 671.2, 170.7, 93.8), (-70, 9.6, -81.3, 66.1, 38.7, 9.6, -67.8, -26.5, -84.3, 6.1, 72.2, 72.2, 152.2, 87.8))]
    vp = lambda u, v, r, d, w=C.W_VPAD: (V(u, v, w), (0, 0, -1), r, d)                                          # площадка клапана 561-15-74030
    h += [vp(293.0, -94.6, 16.5, 38.0), vp(294.0, -163.7, 13.0, 20.0), vp(216.8, -133.7, 4.25, 58.0), vp(326.8, -133.7, 4.25, 58.0), vp(316.5, -219.0, T, 24.0, 324.0)]
    h += [vp(u, v, T, 24.0) for u, v in ((312.8, -65.0), (205.3, -190.4), (315.8, -190.4))] + [vp(u, v, T, 22.0, 349.0) for u, v in ((466.0, -57.0), (508.0, -79.0))]
    def face(q, a, r):                                                                                             # подрезка торца бобышки: до верха металла отливки над гранью (рёбра, галтели), не меньше 4 мм
        x, y, _ = L.frame(np.array(a, float)); T_ = np.arange(0.5, 30.0, 0.5); n = np.zeros(len(T_), bool); q = np.array(q, float)
        for g in (0.0, 0.5, 0.8, 0.97):
            for t in np.radians(np.arange(0, 360, 20)) if g else (0.0,):
                n |= C.case_field(q - T_[:, None] * np.array(a) + g * r * (math.cos(t) * np.array(x) + math.sin(t) * np.array(y))) < 0
        gap = np.nonzero(~n)[0]; H = max(4.0, (T_[gap[0]] if len(gap) else 30.0) + 1.0)
        if H > 6:
            print("ПОДРЕЗКА (%.0f, %.0f, %.0f): %.1f мм" % (*q, H))
        return (tuple(q - H * np.array(a)), a, r, H)

    for u, v, wf, rb, rh, dp in C.BOSS:
        a_ = (0, 0, -1 if wf > 0 else 1); h += [face(V(u, v, wf), a_, rb + 1.6), (V(u, v, wf), a_, rh, dp if rh > 5 else blind(V(u, v, wf), a_, rh, dp))]
    h += [((366.0, -10.0, 297.6), (471.0, 25.0, 312.0)), (V(47.0, 0, -303.0), (0, 0, 1), 8.3, 2.2)]                    # ребро под полкой крышки 19 — ниже её плоскости w 298 (ОЦЕНКА); гнездо кольца 17M-22-47820
    h += [(V(D.U_CASE[0], 0, -288.0), U, 9.0, 38.0)] + [(V(D.U_CASE[0], v, w), U, T, 18.0) for v, w in BOLT24]               # порт Ø18 под кольцо 17 07000-72020 (рис. 267) → угольник 25 на u 47; резьба болтов 24
    h += [(V(268.0, v, w), U, 18.05, 48.0) for v, w in C.PLUG]                                                   # отверстия пар пробок 567-15-41270 / 41280 в перегородке
    for q, a_, rb in [(V(u, -279.0, 394.3), (0, 0, -1), 20.0) for u in C.EARS[:2]] + [(V(C.EARS[2], -279.0, 394.3), (0, 0, -1), 14.6)] + [(V(u, v, -120.0), (0, 0, 1), 13.6) for u, v in C.PAD_CLIP] + [(V(*C.POST[:3]), (0, 0, -1), 14.6)] + [(V(*q), dn, 14.6) for q in C.TOP_EYE]:
        h += [face(q, a_, rb), (q, a_, T, 40.0 if q[2] == C.POST[2] else 24.0)]
    # перегородка: расточка и торец под обойму 71270, 6 болтов 01010-81030, подводы масла L / 4 от каналов перегородки
    h += [(V(270.0, 0, 0), U, C.R_WEB, 32.0), (V(262.0, 0, 0), U, 165.0, C.U_WEB_IN[0] - 262.0)] + [(pt(D.R_CAGE_BOLT, q, 275.0), U, 5.5, 30.0) for q in D.CAGE_B] + [(pt(*D.CAGE_PIN, 275.0), U, 5.02, 30.0)]
    h += [(V(C.SEAT_P[0] - 0.5, 0, 0), U, C.SEAT_P[2] + 0.04, C.SEAT_P[1] - C.SEAT_P[0] + 0.5)]                  # посадка плиты 71160: чистовая расточка (литой поясок входил в плиту на 0,31 мм)
    h += [(V(292.0, 178.0, w), dn, 6.5, 178.0 - math.sqrt(C.R_WEB ** 2 - w * w) + 6.0) for w, _ in C.FEED]
    h += [(V(270.0, math.sqrt(117.5 ** 2 - 1600.0), -40.0), U, 5.0, 22.0)]                                       # осевое сверление Ø10 подвода L на r 117,5 в обойму 71270 (разрез); угол — по каналу L, ОЦЕНКА
    h += [(V(b, C.GAL[0], C.GAL[1]), (-1, 0, 0), 25.5, 2.75, 20.7)]                                              # канавка кольца 22 07000-73045 у заднего конца канала
    h += [(V(a, 0, 0), U, 270.5, 5.4, 255.0), (V(a, *DOWEL), U, 7.0, 20.0)]      # канавка кольца 30, штифт 11 04020-01434 (один: рис. 267)
    return h + [(V(u, C.V_FOOT, w), (0, 1, 0), T, 17.0) for u, w in D.PAN_B]                                       # фланец поддона: 40 × М10


def pierced(field, holes):
    """Сколько стенок отверстия проходят насквозь (для ожидаемого рода): по полю отливки вдоль оси и четырёх образующих на 0,7 r."""
    n = 0; bad = []
    for h in holes:
        if len(h) == 2 or len(h) > 4 or h[2] > 60:
            continue
        a = np.array(h[1], float); x, y, _ = L.frame(a); T = np.arange(-3.0, h[3] + 0.01, 0.5); c = []
        for q in [(0, 0)] + [(0.7 * h[2] * math.cos(k), 0.7 * h[2] * math.sin(k)) for k in (0.3, 1.87, 3.44, 5.01)]:
            f = field(np.array(h[0], float) + T[:, None] * a + q[0] * np.array(x) + q[1] * np.array(y)) < 0; c.append(int((f[:-1] & ~f[1:]).sum()))
        n += c[0]
        if len(set(c)) > 1:
            bad.append((tuple(np.round(h[0], 1)), h[2], c))
    return n, bad


def rear_holes():
    """Отверстия заднего корпуса: проходные под 16 болтов с цековкой, штифт, резьба крышки и кронштейна датчика."""
    h = [(pt(C.R_REAR_B, a, 830.0), U, 9.5, 30.0) for a in C.A_REAR] + [(pt(C.R_REAR_B, a, q), (-1, 0, 0), 18.5, q - SEAT) for a in C.A_REAR for q in ((985.0 if 75 < abs(a) < 100 else 875.0),)]          # у боковых опор цековка идёт сквозь прилив (вид S)
    h += [((820.0, -400.0, -400.0), (831.0, 400.0, 400.0)), ((1033.0, -160.0, -160.0), (1042.0, 160.0, 160.0))]       # торцы стыка и крышки: припуск ST снят фрезой
    h += [(V(830.0, -344.0, 0), U, 10.02, 30.0)] + [(pt(R_CB, s * a, 1033.0), (-1, 0, 0), L.TAP[16], 38.0) for s in (1, -1) for a in C.COVER_B]
    import hd785_tx_inner as IN                                                                     # места — у деталей рис. 260 / 266
    h += [(pt(294.0, a, 831.0), U, L.TAP[16], 32.0) for a in IN.B22] + [(pt(294.0, a, 831.0), U, 10.02, 26.0) for a in (154.0, -26.5)] + [(pt(290.0, 60.0 * q, 831.0), U, 9.78, 23.0) for q in range(6)]
    for s in (1, -1):                                                                              # задние опоры: лицо |w| 368, 7 болтов 01010-81655 и штифт 04020-01842 (виды K, S; рис. 273)
        h.append(((835.0, -97.0, 368.0), (985.0, 128.0, 380.0)) if s > 0 else ((835.0, -97.0, -380.0), (985.0, 128.0, -368.0)))
        h += [(V(u, v, s * 368.0), (0, 0, -s), *((9.02, 26.0) if q == 1 else (L.TAP[16], 42.0))) for q, (u, v) in enumerate(C.MOUNT_B)]
    h += [(V(u0, 0, 0), U, rb, u1 - u0) for u0, u1, rb in C.BORES]                                  # расточки под подшипник 6028, шестерню датчика и крышку
    return h + [(V(943.5, 246.0, w), (-1, 0, 0), 13.0, 4.0) for w in (-55.0, 57.0)] + [(V(939.5, 246.0, w), (-1, 0, 0), L.TAP[10], 24.0) for w in (-55.0, 57.0)] + [(V(881.0, 271.0, 110.0), (-1, 0, 0), L.TAP[10], 24.0), (V(1000.0, 136.5, 0), (0, -1, 0), 19.0, 4.0), ((981.0, 192.0, -37.0), (984.0, 218.0, 13.0)), (V(981.0, 205.0, -24.0), (-1, 0, 0), L.TAP[10], 24.0)]                 # ушко скобы 28 поз. рис. 272


# (метка, номер, поле, рамка, отверстия, ожидаемый род): род = проёмы отливки + сквозные отверстия, см. docs/measure/tx_case_81031.md
def uvw(X):
    """Оси сетки (u, −w, v) → оси поля (u, v, w)."""
    return np.stack([X[:, 0], X[:, 2], -X[:, 1]], 1)


def castings(coll, M, step=2.5, extra=(), extra_rear=(), genus=(None, None)):
    """Корпус 561-15-81031 и задний корпус с отверстиями. extra — отверстия других модулей [(точка, ось внутрь, r, глубина)], мм."""
    k = L.K(coll, M, FIG); res = []
    for tag, pn, f, b, h, g0 in (("tx_case", C.PN, C.case_field, C.CASE_BOX, mill_case() + case_holes() + list(extra), genus[0]), ("tx_rear_case", C.PN_R, C.rear_field, C.REAR_BOX, rear_holes() + list(extra_rear), genus[1])):
        X, F = SD.cast_np(f, (np.array(b[0], float) - 0.0371) / 1e3, np.array(b[1], float) / 1e3, step / 1e3, log=tag, ang=0)
        X, F, g = SD.cut_manifold(X, F, [(np.array(q[0], float) / 1e3, np.array(q[1], float) / 1e3) if len(q) == 2 else (np.array(q[0], float) / 1e3, q[1]) + tuple(z / 1e3 for z in q[2:]) for q in h], log=tag)
        if g0 is not None and g != g0:
            raise RuntimeError("%s: род %s вместо %s" % (tag, g, g0))
        X, F = SD.refine_cast(X, F, f, log=tag)
        me = bpy.data.meshes.new(tag); me.from_pydata(X @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), [], F); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me); res.append(k.ob(tag, pn, bm, "steel", C.CAST)); SD.field_normals(res[-1].data, f, uvw, log=tag)
    return res
