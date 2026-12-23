"""Литые корпуса КПП HD785-7: корпус 561-15-81031 (рис. 267) и задний корпус с крышкой (групп F3300-008019/020 в нашей выгрузке каталога нет — номер НЕТ ДАННЫХ).

Поле расстояний, мм, оси узла (u назад, v вверх, w влево); сетка пишется в осях Blender модуля (u, −w, v).
Источники: виды 9JB03529 Y, K, Z, сзади (637 пкс/м), разрез 9JB04221 (1,688 пкс/мм), рис. 267. Таблица: docs/measure/tx_case_81031.md.
Форма: бочка с рёбрами сверху, ниже оси — отвесные стенки, от них наклонная «юбка» к фланцу поддона; внутри одна перегородка (обойма 561-15-71270)."""
import math

import bpy
import bmesh
import numpy as np

import hd785_eng_lib as L
import hd785_sdf as SD
import hd785_tx_dims as D

FIG, FIG_R = "F3300-008018A", "F3300-008018A"
PN, PN_R, PN_C = "561-15-81031", "(задний корпус КПП, НЕТ ДАННЫХ)", "(крышка подшипника выхода КПП, НЕТ ДАННЫХ)"
CAST = 7200.0
T_WALL, RIB, RT = 12.0, 9.5, 4.8                       # стенка, высота ребра, полтолщины ребра
SK = (0.688, 0.7255, 40.2)                             # наклонная стенка юбки: 0,688·|w| + 0,7255·v = c (вид сзади)
V_FOOT, V_RIM, W_FOOT, U_FOOT = -363.0, -344.0, 435.0, (23.0, 751.0)
OPEN = (62.0, 701.0, 392.0)                            # проём поддона: u0, u1, |w|
# рёбра (u середины, v0, v1) по видам: Y — правый борт (w < 0), K — левый (w > 0)
RV = {-1: [(534.5, 183, 300), (479.5, 183, 300), (371, 183, 300), (204.5, 183, 300), (770, 0, 183), (621, 0, 183), (453.5, 0, 183), (250.5, 0, 183),
           (731.5, -182, 0), (534.5, -182, 0), (480.5, -182, 0), (425, -182, 0), (370.5, -182, 0), (203.5, -182, 0)],
      1: [(205.5, 183, 300), (370, 183, 300), (425.5, 183, 300), (480, 183, 300), (533.5, 183, 300), (124, 0, 183), (292.5, 0, 183), (397.5, 0, 183), (618, 0, 183),
          (769.5, 0, 183), (732, -182, 0), (124, -182, 0), (563, -182, 0)]}
RH = (183.0, 0.0, -182.0)                              # продольные рёбра
GUS = [124.5 + 55.0 * k for k in range(11)]            # косынки юбки
# болты стыков: угол от верха, + к левому борту
A_REAR = [12.2, 36.0, 60.0, 82.0, 93.5, 131.8, 150.0, 167.7, -12.2, -36.0, -60.0, -82.0, -93.5, -120.0, -144.0, -168.0]
R_REAR_B = 343.0
F_BOLT = [(285, a) for a in (0, 14.9, -25.2, -50.2, -70.0, -105.8, -125.7, -146.7, 146.7, 127.7)] + [(338, 56.1), (312, 69.4), (310, 85.3), (338, 114.0), (312.8, 165.3), (312.8, -165.3)]
PORTS_F = [((-302.0, 0.0), 25.0, 60.0), ((266.0, 120.0), 13.5, 55.0), ((-94.0, 279.0), 21.0, 70.0), ((51.0, -286.0), 13.5, 55.0)]     # J, H, G, левый порт: (v, w), r, глубина
GAL = (-164.0, 300.0, 27.0, 19.0)                      # продольный канал левого борта: v, w, наружный r, канал r
COVERS = [(488.0, -165.0), (654.0, -165.0)]            # крышки 3EC-12-61350 (вид K): u, v
WEB2 = (416.0, 436.5, 171.0, 203.0, 424.0)             # вторая перегородка: торцы u, r проёма, r выточки и её начало (разрез)
SENS = {-1: [(353.0, 0.0), (154.0, 0.0)], 1: [(271.0, -26.0), (369.0, -26.0)]}
CLIP = {-1: [(402.0, 176.0), (146.0, 176.0), (74.0, 78.0)], 1: [(289.0, 186.0), (518.0, 119.0), (92.0, 11.5), (92.0, -133.0), (179.0, -279.0), (374.0, -279.0)]}
EYE = (790.0, 279.0, 276.0)                            # рым-болты: u, |w|, верх прилива
LUG_F = (57.0, 259.0, 209.0)                           # передние приливы под пробки 07049-03038


def polar(R, a):
    return R * math.cos(math.radians(a)), R * math.sin(math.radians(a))      # v, w


def r_out(u):
    """Наружный радиус бочки (|w| отвесной стенки) вдоль u."""
    a = np.interp(u, [0, 292, 415, 690], [275.0, 275.0, 297.0, 297.0]); t = np.clip((u - 690.0) / 38.0, 0, 1); return a + (331.0 - a) * t * t * (3 - 2 * t)


def bx(c, h, r):
    """Поле бруса: c — список координат минус центр, h — полуразмеры."""
    q = [np.abs(a) - b + r for a, b in zip(c, h)]; m = np.maximum.reduce(q); return np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(m, 0) - r


def shape(u, v, aw, R, c, wmax):
    up = np.where(v > 0, np.hypot(v, aw), aw) - R; sk = np.maximum(SK[0] * aw + SK[1] * v - c, aw - wmax)
    return SD.smin(up, sk, 14.0), np.hypot(v, aw) - R                       # с юбкой; круглая бочка (за юбкой)


def case_field(P):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]; aw = np.abs(w); r = np.hypot(v, w); R = r_out(u)
    d, rd = shape(u, v, aw, R, SK[2], 427.0); foot = np.maximum(np.maximum(d, U_FOOT[0] - u), u - 746.0); foot = np.maximum(foot, V_FOOT - v)
    barrel = np.maximum(np.maximum(rd, 20.0 - u), u - 829.0); o = SD.smin(foot, barrel, 10.0)
    # рёбра: слой высотой RIB над стенкой
    d2, rd2 = shape(u, v, aw, R + RIB, SK[2] + RIB, 431.0); lay = np.where(u < 742.0, d2, rd2); lay = np.maximum(lay, np.maximum(V_FOOT - v, u - 815.0)); rib = np.full(len(u), 1e3)
    for q in RH:
        rib = np.minimum(rib, np.maximum(np.abs(v - q) - RT, u - 800.0))
    for s, li in RV.items():
        m = s * w > 40
        if m.any():
            for uc, v0, v1 in li:
                rib[m] = np.minimum(rib[m], np.maximum(np.abs(u[m] - uc) - RT, np.maximum(v0 - v[m], v[m] - v1)))
    for uc in GUS:
        rib = np.minimum(rib, np.maximum(np.abs(u - uc) - RT, np.maximum(v + 182.0, 60 - aw)))
    o = SD.smin(o, np.maximum(rib, lay), 7.0)
    # фланец поддона, передний и задний фланцы
    o = SD.smin(o, bx([u - 387.0, v - (V_FOOT + V_RIM) / 2, w], (364.0, 9.5, W_FOOT), 3.0), 6.0)
    ff = np.minimum(r - 304.0, bx([v + 262.0, w], (78.0, 100.0), 22.0)); ff = np.minimum(ff, bx([v - 9.0, w - 260.0], (199.0, 67.0), 30.0)); ff = np.minimum(ff, bx([v + 25.0, w + 240.0], (110.0, 62.0), 30.0))
    o = SD.smin(o, np.maximum(ff, np.maximum(D.U_CASE[0] - u, u - 36.6)), 7.0)
    o = SD.smin(o, np.maximum(r - 362.0, np.maximum(815.0 - u, u - D.U_CASE[1])), 8.0)
    # площадка клапанов
    o = SD.smin(o, bx([u - 360.5, v - 292.0, w - 28.5], (342.5, 12.0, 136.5), 8.0), 12.0)
    # приливы болтов стыков
    for a in A_REAR:
        q = polar(R_REAR_B, a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 20.0, np.maximum(791.5 - u, u - 831.0)), 7.0)
    for Rb, a in F_BOLT:
        q = polar(Rb, a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 17.0, np.maximum(D.U_CASE[0] - u, u - 64.0)), 6.0)
    o = SD.smin(o, bx([u - 780.0, v + 341.0, w], (38.0, 19.5, 9.0), 4.0), 8.0); o = SD.smin(o, np.maximum(np.hypot(v + 344.0, w) - 18.0, np.maximum(788.0 - u, u - 831.0)), 7.0)
    # приливы рым-болтов и передние
    o = SD.smin(o, bx([u - 788.5, v - 226.0, aw - 266.0], (32.5, 50.0, 50.0), 10.0), 12.0); o = SD.smin(o, bx([u - 57.0, v - 165.0, aw - 257.0], (41.0, 44.0, 37.0), 10.0), 12.0)
    for (vc, wc), rr, dp in PORTS_F[1:]:                                                                                        # металл вокруг каналов передней грани
        o = SD.smin(o, np.maximum(np.hypot(v - vc, w - wc) - rr - 9.0, np.maximum(D.U_CASE[0] - u, u - D.U_CASE[0] - dp - 12.0)), 8.0)
    # продольный канал левого борта и его бобышки
    gv, gw, gR, gr = GAL; o = SD.smin(o, np.maximum(np.hypot(v - gv, w - gw) - gR, np.maximum(20.0 - u, u - 831.0)), 8.0)
    for uc, vc in COVERS:
        dm = np.minimum(np.hypot(u - uc, v - vc) - 39.5, np.maximum(np.hypot(u - uc, np.abs(v - vc) - 39.5) - 15.0, -1e3)); q = np.abs(v - vc); dm = np.minimum(dm, np.maximum((np.abs(u - uc) - 15.0 - (39.5 - np.minimum(q, 39.5)) * 0.62) * 0.85, q - 39.5))   # ромб под крышку
        o = SD.smin(o, np.maximum(dm, np.maximum(285.0 - w, w - 338.0)), 6.0)
    o = SD.smin(o, bx([u - 270.0, v + 100.0, w - 300.0], (112.0, 92.0, 24.0), 10.0), 8.0)                                   # площадка клапана 561-15-74030
    for s, li in SENS.items():
        for uc, vc in li:
            o = SD.smin(o, np.maximum(np.hypot(u - uc, v - vc) - 23.0, np.maximum(250.0 - s * w, s * w - R - 22.0)), 5.0)
    for s, li in CLIP.items():
        for uc, vc in li:
            top = np.interp(uc, [0, 292, 415, 690], [275.0, 275.0, 297.0, 297.0]); h = (math.sqrt(top ** 2 - vc ** 2) if vc > 0 else top) if vc > -200 else (SK[2] - SK[1] * vc) / SK[0]
            o = SD.smin(o, np.maximum(np.hypot(u - uc, v - vc) - 12.0, np.maximum(h - 20.0 - s * w, s * w - h - 20.0)), 4.0)
    # ---- полость
    Ri = R - T_WALL; ci, ri = shape(u, v, aw, Ri, SK[2] - T_WALL, OPEN[2]); cav = np.maximum(ci, np.maximum(36.6 - u, u - 733.0))
    cav = SD.smax(cav, np.where(v < V_RIM + 12.0, np.maximum(OPEN[0] - u, np.maximum(u - OPEN[1], aw - OPEN[2])), -1e3), 6.0)
    web = SD.smax(np.maximum(D.R_WEB - r, np.abs(u - (D.U_WEB[0] + D.U_WEB[1]) / 2) - 7.75), -235.0 - v, 12.0)                 # перегородка
    pad = np.maximum(np.maximum(D.R_WEB - r, r - D.R_WEB_PAD), np.abs(u - 292.0) - 16.0); web = SD.smin(web, pad, 6.0); cav = SD.smax(cav, -web, 6.0)
    # вторая перегородка: к ней стянуты муфты 1 / 2 / 3 (20 болтов на R 257), снизу стенка до пояса поддона
    w2 = np.maximum(np.abs(u - (WEB2[0] + WEB2[1]) / 2) - (WEB2[1] - WEB2[0]) / 2, np.maximum(WEB2[2] - r, r - 292.0))
    low = np.maximum(np.maximum(np.abs(u - 424.5) - 4.6, v + 285.0), 280.0 - r)
    land = np.maximum(np.maximum(np.abs(u - 420.5) - 15.5, np.abs(r - 291.0) - 12.0), v + 40.0); beam = bx([u - 416.0, v + 357.0, w], (25.0, 6.0, 400.0), 5.0)
    w2 = SD.smin(SD.smin(w2, SD.smin(low, land, 8.0), 6.0), beam, 10.0); cav = SD.smax(cav, -w2, 5.0); cav = np.minimum(cav, np.maximum(r - WEB2[3], np.maximum(WEB2[4] - u, u - 440.0)))
    cav = np.minimum(cav, np.maximum(ri, np.maximum(690.0 - u, u - 740.0))); cav = np.minimum(cav, np.maximum(r - 321.0, np.maximum(732.0 - u, u - 815.0)))
    cav = np.minimum(cav, np.maximum(r - 318.5, np.maximum(812.0 - u, u - 840.0))); cav = np.minimum(cav, np.maximum(r - 325.0, np.maximum(826.0 - u, u - 840.0)))
    cav = np.minimum(cav, np.maximum(r - D.R_FRONT, u - 40.0))
    o = np.maximum(o, -cav); o = np.maximum(o, V_FOOT - v)
    # каналы
    o = np.maximum(o, -np.maximum(np.hypot(v - gv, w - gw) - gr, 60.0 - u))
    for (vc, wc), rr, dp in PORTS_F:
        o = np.maximum(o, -np.maximum(np.hypot(v - vc, w - wc) - rr, u - D.U_CASE[0] - dp))
    for uc, vc in COVERS:
        o = np.maximum(o, -np.maximum(np.hypot(u - uc, v - vc) - 19.0, 300.0 - w))
    for uc, vc in COVERS:                                                                                                         # канавка кольца 07000-72055
        o = np.maximum(o, -np.maximum(np.abs(np.hypot(u - uc, v - vc) - 28.7) - 2.1, 335.5 - w))
    return np.maximum(np.maximum(o, D.U_CASE[0] - u), u - D.U_CASE[1])


# ------------------------------------------------------------------ задний корпус
OUT_R = [(831, 363.6), (851.8, 363.6), (851.8, 262), (868, 245), (896, 245), (921, 223), (940, 217), (958, 208), (967, 194), (967, 150), (983, 132.5), (1033, 132.5), (1033, 0), (831, 0)]
CAV_R = [(820, 234), (897, 234), (897, 204), (937, 204), (953, 189), (953, 0), (820, 0)]
BORES = [(930, 951.2, 142.3), (944.5, 978.0, 105.0), (977.0, 1015.6, 97.0), (1015.0, 1023.0, 93.0), (1022.0, 1034.0, 110.0)]    # r по разрезу: обойма 6028, шестерня датчика, поясок крышки
MOUNT = (911.5, 15.5, 290.0)                           # приливы задних опор: середина u, v, |w|
MOUNT_B = [(964, 105.7), (931, 105.7), (899, 105.7), (869, 81.6), (964, 15.7), (889, -49), (964, -73), (925, -73)]
COVER_B = [39.0, 76.0, 113.0, 150.0]
PAD_T = (903.5, 236.0)                                 # площадка кронштейна датчика вверху


def rear_field(P):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]; aw = np.abs(w); r = np.hypot(v, w); Q = np.stack([u, r], 1)
    o = SD.poly2d(Q, np.array(OUT_R, float))
    # спицы ±30° от вертикали и кольцо у болтов
    for a in (30.0, 150.0, -30.0, -150.0):
        sv, sw = polar(1.0, a); t = v * sv + w * sw; n = np.abs(-v * sw + w * sv)
        top = np.interp(t, [130, 200, 250, 300, 318], [985, 968, 905, 878, 852]); o = SD.smin(o, np.maximum(np.maximum(n - 7.0, u - top), np.maximum(120.0 - t, np.maximum(t - 318.0, 840.0 - u))), 8.0)
    o = SD.smin(o, np.hypot(np.maximum(np.abs(r - 294.0) - 7.0, 0.0), np.maximum(u - 869.0, 0.0)) - 12.0, 8.0)                      # кольцевой прилив под 22 болта R 293
    o = SD.smin(o, bx([u - 866.0, v + 279.0, w], (22.0, 31.0, 44.0), 5.0), 6.0)                                                   # площадка таблички
    # приливы опор: короб с карманом
    m = bx([u - MOUNT[0], v - MOUNT[1], aw - MOUNT[2]], (70.5, 109.5, 80.0), 8.0); pk = bx([u - 925.0, v - MOUNT[1] + 0.0, aw - 262.0], (66.0, 72.0, 52.0), 16.0)
    o = SD.smin(o, SD.smax(m, -pk, 6.0), 8.0)
    # верхняя площадка кронштейна, прилив датчика, канал смазки к левому борту
    o = SD.smin(o, bx([u - 903.5, v - 236.0, w], (36.0, 23.4, 62.0), 8.0), 10.0); o = SD.smin(o, bx([u - 950.0, v - 180.0, w], (31.0, 37.0, 24.0), 8.0), 10.0)
    o = SD.smin(o, np.maximum(np.hypot(u - 1000.0, w) - 24.0, np.maximum(v - 140.0, 100.0 - v)), 6.0)
    g = np.maximum(np.hypot((u - 983.0) * 0.92, v + 160.0) - 27.0, np.maximum(-58.0 - w, w - 300.0)); g2 = np.maximum(np.hypot(v + 164.0, w - 300.0) - 27.0, np.maximum(840.0 - u, u - 1008.0)); o = SD.smin(o, SD.smin(g, g2, 8.0), 9.0)
    for a in A_REAR:
        q = polar(R_REAR_B, a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 21.0, np.maximum(831.0 - u, u - 851.8)), 5.0)
    for s in (1, -1):
        for a in COVER_B:
            q = polar(131.0, s * a); o = SD.smin(o, np.maximum(np.hypot(v - q[0], w - q[1]) - 15.0, np.maximum(985.0 - u, u - 1033.0)), 5.0)
    # полость и расточки
    cav = SD.poly2d(Q, np.array(CAV_R, float)); o = np.maximum(o, -cav)
    for u0, u1, rb in BORES:
        o = np.maximum(o, -np.maximum(r - rb, np.maximum(u0 - u, u - u1)))
    o = np.maximum(o, -np.maximum(r - 110.0 - (u - 1027.0) * 1.15, np.maximum(1027.0 - u, u - 1034.0)))                           # фаска под кольцо крышки
    o = np.maximum(o, -np.maximum(np.hypot(v + 160.0, u - 983.0) - 16.0, np.maximum(-40.0 - w, w - 300.0))); o = np.maximum(o, -np.maximum(np.hypot(v + 164.0, w - 300.0) - 19.0, u - 990.0))
    o = np.maximum(o, -np.maximum(np.hypot(w, u - 983.0) - 12.0, np.maximum(-160.0 - v, v + 90.0)))                         # канал к подшипникам
    o = np.maximum(o, -np.maximum(np.hypot(u - 1000.0, w) - 10.3, 80.0 - v))                                                    # датчик оборотов M22 — резьба ОЦЕНКА
    return np.maximum(np.maximum(o, D.U_CASE[1] - u), u - 1033.0)


def mesh(field, lo, hi, step):
    """Сетка поля в осях Blender модуля (u, −w, v), м."""
    G = SD.Grid((0, 0, 0), np.eye(3), (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
    bm = G.mesh_fn(field, 1e3)
    for q in bm.verts:
        x, y, z = q.co; q.co = (x, -z, y)
    bm.normal_update(); return bm


def main_shell(bm):
    """Оставить самую большую связную оболочку + сообщить об остальных (внутренние полости канала допустимы)."""
    bm.verts.ensure_lookup_table(); seen = np.zeros(len(bm.verts), bool); sh = []
    for s in bm.verts:
        if seen[s.index]:
            continue
        st, c = [s], []; seen[s.index] = True
        while st:
            q = st.pop(); c.append(q)
            for e in q.link_edges:
                t = e.other_vert(q)
                if not seen[t.index]:
                    seen[t.index] = True; st.append(t)
        sh.append(c)
    sh.sort(key=len, reverse=True); drop = [q for c in sh[1:] for q in c]; n = [len(c) for c in sh]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
    return n


CASE_BOX, REAR_BOX = ((10, -368, -440), (836, 370, 440)), ((826, -372, -376), (1038, 372, 376))
if __name__ == "__main__":
    import sys, time
    t = time.time(); step = float(sys.argv[1]); out = sys.argv[2]; bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.data.collections.new("tx_case"); bpy.context.scene.collection.children.link(c)
    for tag, f, b in (("tx_case", case_field, CASE_BOX), ("tx_rear_case", rear_field, REAR_BOX)):
        bm = mesh(f, b[0], b[1], step); n = main_shell(bm); me = bpy.data.meshes.new(tag); bm.to_mesh(me); me.shade_smooth() if hasattr(me, "shade_smooth") else None
        V = np.array([q.co[:] for q in bm.verts]) * 1e3; op = sum(len(e.link_faces) != 2 for e in bm.edges); vol = L.vol(bm) if hasattr(L, "vol") else 0
        X_ = len(bm.verts) - len(bm.edges) + len(bm.faces); print("ПРОБА", tag, "оболочки", n[:6], "габарит u/−w/v", V.min(0).round(1), V.max(0).round(1), "открытых", op, "род", 1 - X_ / 2, "грани", len(bm.faces), "%.0f с" % (time.time() - t))
        o = bpy.data.objects.new(tag, me); c.objects.link(o); bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=out)
