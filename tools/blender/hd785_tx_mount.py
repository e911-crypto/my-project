"""Опоры агрегата ГТР + КПП: рис. 273 (F3300-008026) — пальцы 1 / 8, подушки 2, хомуты 7, траверса 10, головки 11; рис. 320 (F3810-001001) — болты к раме,
прокладки 1, плиты 4, вилки 5 с приварными гайками. Таблица размеров — docs/measure/tx_mount_273.md.

Оси узла, мм: u назад, v вверх, w влево; агрегат наклонён на 5,07°. Полки рамы горизонтальны: хомут 7 стоит на полке и повёрнут на подушке, у головки 11 палец лежит на
полке, а гильза — в глазу траверсы (резина перекошена на 5,07°). Сетки — в осях Blender узла (u, −w, v), как у остальных модулей hd785_tx_*."""
import math

import bpy
import bmesh
import numpy as np

import hd785_eng_lib as L
import hd785_fastener as FST
import hd785_frame as HF
import hd785_frame_dims as FD
import hd785_sdf as SD
import hd785_tx_case as C
import hd785_tx_pose as TP
from hd785_eng_lib import V, dv, mv

FIG, FIG2 = "F3300-008026", "F3810-001001"
c, s_ = math.cos(TP.TILT), math.sin(TP.TILT)
BK, UP, W = V(c, s_, 0), V(-s_, c, 0), V(0, 0, 1)                      # машина назад, вверх, влево — в осях узла
WASH, RUB, CAST = "01643-31645", 1.2e-6 * 1e6 / 1e6, 7.2               # плотности берёт K.ob (кг/дм³ — см. hd785_eng_lib)

# ---- задние опоры
PIN = (897.0, 14.5)                                                    # ось пальцев (u, v), ±2 мм: площадки корпуса, виды K / Y
PLATE = (852.0, 983.0, -94.0, 122.0)                                   # плита пальца (u, v), рис. 273 ±3 мм
W0, T_PL = 368.0, 24.0                                                 # площадка корпуса |w|; толщина плиты (22…26)
W_C = FD.TX_REAR_X * 1e3                                               # середина подушки и хомута
B_CU, R_CU, R_PIN, R_COL = 84.0, 51.0, 32.5, 40.0                      # подушка Ø102 × 84, палец Ø65, буртик Ø80
B_BR, R_BR, EAR, H_EAR = 80.0, 67.0, 110.0, 40.0                       # хомут: ширина, наружный R кольца, вылет ушек, толщина ушек
H_SHIM = 0.5
# ---- передняя опора
U_TR = -480.5                                                          # середина кольца траверсы: перёд вровень со втулкой 561-13-75380 (u −508,6…−433,6). План 9JY03181: 147 мм от крестовины B → −484; пунктир на разрезе 9JB03518 −480. Было −471,1 (середина втулки)
DROP, W_EYE = 60.0, FD.TX_FRONT_X * 1e3                                # ось глаз ниже оси агрегата (57 ± 5 по общей подгонке рис. 273); полушаг глаз
HL = 28.0                                                              # полудлина кольца и глаз (по виду сквозь расточки 53…56 мм)
R_HUB, R_BOSS, R_EYE, R_HOLE, R_BUSH = 165.0, 144.0, 75.0, 54.0, 122.75
WEB = (-10.0, 26.0)                                                    # стенка траверсы вдоль u: толщина 31…36 мм по кромкам, сзади почти вровень с глазами — ОЦЕНКА
H_PIN, B_BOLT, T_SH_F, T_SH_R = 17.0, 56.0, 22.0, 25.0                 # полутолщина лысок пальца головки, болты ±56, толщины полок рамы


def frame_level(y_z):
    """Точка рамы (z, y), м → место в осях узла (u, v), мм, при новой позе агрегата."""
    z, y = y_z; Z, Y = TP.NEW; b, h = (Z - z) * 1e3, (y - Y) * 1e3
    return b * c - h * s_, b * s_ + h * c


def lev(o, b, h, w):
    return V(o[0], o[1], 0) + BK * b + UP * h + W * w


def _nipple(p, a):
    """Маслёнка 07020-00000: шестигранник 7/16, шейка, шар, канал."""
    bm = bmesh.new(); a = L.nrm(a); FST.pin(bm, mv(V(p) + a * 0.5), dv(-a), 0.0044, 0.0085, conv=HF._bl)
    k = bmesh.new(); L.rev(k, p, a, [(1.2, 0.2), (6.3, 0.2), (6.3, 5.0), (3.4, 6.2), (2.6, 7.2), (2.6, 9.6), (3.25, 11.0), (3.25, 12.2), (2.0, 13.6), (1.2, 13.6)], 6)
    SD.bool_bm(bm, k, "UNION"); k.free(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


# ------------------------------------------------------------------ задние опоры
def pin_weldment(s):
    """Плита с приваренным пальцем: отверстие плиты Ø73, конец пальца утоплен на 5 мм (видно на рис. 273, деталь B), буртик Ø80, конец с резьбой М16."""
    bm = bmesh.new(); a, b, y0, y1 = PLATE; A = V(0, 0, s); O = V(PIN[0], PIN[1], s * W0)
    L.plate(bm, (0, 0, s * W0), (1, 0, 0), (0, 1, 0), (0, 0, s), L.rpoly([(a, y0), (b, y0), (b, y1), (a, y1)], 5.0), T_PL, r=1.5)
    w1 = W_C - B_CU / 2 - W0; w2 = W_C + B_CU / 2 - 1.0 - W0; k = bmesh.new()
    L.rev(k, O, A, [(0, 5.0), (36.45, 5.0), (36.45, T_PL - 1.0), (47.0, T_PL - 1.0), (47.0, T_PL + 1.0), (42.5, T_PL + 2.6), (R_COL, T_PL + 6.5), (R_COL, w1 - 1.0), (R_COL - 1.0, w1), (R_PIN + 1.5, w1), (R_PIN, w1 + 1.5), (R_PIN, w2 - 2.0), (R_PIN - 2.0, w2), (0, w2)], 72, False)
    bmesh.ops.recalc_face_normals(k, faces=k.faces[:]); SD.bool_bm(bm, k, "UNION"); k.free()
    h = [(O, A, 36.5, 5.0), (O + A * w2, -A, L.TAP[16], 36.0)] + [(V(u, v, s * W0), A, 9.05 if i == 1 else 8.8, T_PL + 1.0) for i, (u, v) in enumerate(C.MOUNT_B)]
    return L.cut(bm, h, 32)


def bracket7(s):
    """Хомут 561-16-62131: кольцо R 67 под подушку Ø102 и два ушка 40 мм с 4 отверстиями; контур с галтелями, низ ушек обработан."""
    from shapely.geometry import Point, box
    h0 = HS + 2 * H_SHIM; q = Point(0, 0).buffer(R_BR, 48).union(box(-EAR, h0, EAR, h0 + H_EAR)); q = q.buffer(4, 16).buffer(-4, 16).union(q.buffer(13, 24).buffer(-13, 24).intersection(box(-EAR, h0 + 8, EAR, 90))).buffer(-3.5, 12).buffer(3.5, 12)      # снизу галтель R 4: у ушек лежат прокладки
    P = [p for i, p in enumerate(list(q.exterior.coords)[:-1])]; o = [P[0]]
    for p in P[1:]:
        if math.dist(p, o[-1]) > 0.7: o.append(p)
    bm = bmesh.new(); L.plate(bm, lev(PIN, 0, 0, s * (W_C - B_BR / 2)), BK, UP, W * s, o if q.exterior.is_ccw else o[::-1], B_BR, r=2.0)
    L.cut(bm, [(lev(PIN, 0, 0, s * (W_C - B_BR / 2)), W * s, R_CU + 0.02, B_BR + 1.0)], 96)
    return L.cut(bm, [(lev(PIN, b, h0 + H_EAR, s * (W_C + w)), -UP, 8.8, H_EAR + 1.0) for b in RB for w in (-20.0, 20.0)], 32)


def rear(k, k2, s):
    A = V(0, 0, s); at = lambda w: V(PIN[0], PIN[1], s * w); w1, w2 = W_C - B_CU / 2, W_C + B_CU / 2
    k.ob("tx_pin", "561-16-82180" if s < 0 else "561-16-82150", pin_weldment(s))
    ring = lambda tag, prof, mat, rho: k.ob(tag, "569-14-41130", L.rev(bmesh.new(), at(w1), A, prof, 72), mat, rho)
    ring("cushion_inner", [(R_PIN + 0.05, 2.2), (R_PIN + 2.2, 0), (38.0, 0), (38.0, B_CU), (R_PIN + 0.05, B_CU)], "steel", L.ST); ring("cushion_outer", [(46.0, 2.0), (R_CU, 2.0), (R_CU, B_CU - 2.0), (46.0, B_CU - 2.0)], "steel", L.ST)
    ring("cushion_rubber", [(38.02, 2.5), (40.5, 5.5), (43.5, 5.5), (45.98, 3.5), (45.98, B_CU - 3.5), (43.5, B_CU - 5.5), (40.5, B_CU - 5.5), (38.02, B_CU - 2.5)], "rubber", L.RB)
    k.ob("pin_washer", "565-54-12841", L.rev(bmesh.new(), at(w2), A, [(8.8, 0), (40.0, 0), (41.0, 1.0), (41.0, 7.0), (40.0, 8.0), (8.8, 8.0)], 64)); k.bolt("01010-81630", at(w2 + 8.0), A, WASH)
    for i, (u, v) in enumerate(C.MOUNT_B):
        if i != 1: k.bolt("01010-81655", V(u, v, s * (W0 + T_PL)), A, WASH)
    u, v = C.MOUNT_B[1]; bm = bmesh.new(); FST.pin(bm, mv(V(u, v, s * (W0 + T_PL - 1.0))), dv(-A), 0.009, 0.042, conv=HF._bl); k.ob("dowel", "04020-01842", bm)
    k.ob("tx_bracket", "561-16-62131", bracket7(s), rho=L.ST); sq = L.rpoly([(-15, -17), (15, -17), (15, 17), (-15, 17)], 2.0)
    for b in RB:
        for w in (-20.0, 20.0):
            for i in range(2): bm = bmesh.new(); L.plate(bm, lev(PIN, b, HS + i * H_SHIM + 0.01, s * (W_C + w)), BK, W * s, UP, sq, H_SHIM - 0.02, [(0, 0, 8.8)], r=0.0); k2.ob("shim", "566-14-41140", bm)
            k2.bolt("01010-81690", lev(PIN, b, HS + 2 * H_SHIM + H_EAR, s * (W_C + w)), UP, WASH)
        bm = bmesh.new(); top = lev(PIN, b, HS - T_SH_R - 0.05, s * W_C); L.plate(bm, top, BK, W * s, -UP, L.rpoly([(-18, -35), (18, -35), (18, 35), (-18, 35)], 3.0), 20.0, r=0.8)
        k2.ob("tap_plate", "566-14-41190", L.cut(bm, [(top + W * (s * w), -UP, L.TAP[16], 21.0) for w in (-20.0, 20.0)], 24))


# ------------------------------------------------------------------ передняя опора
_OUT = None


def _outline(P2):
    """Плоское поле контура траверсы (w, v): ступица R 165, глаза R 75, плечи — верх прямой 13,4°, низ выгнут (рис. 273: v −64 при w ±250)."""
    x, v = np.abs(P2[:, 0]), P2[:, 1]; hub = np.hypot(x, v) - R_HUB; e = np.hypot(x - W_EYE, v + DROP) - R_EYE; t = math.radians(13.4)
    top = (v + DROP - (W_EYE - x) * math.tan(t)) * math.cos(t) - R_EYE; low = np.interp(x, [0, 140, 200, 250, 300, 350, 400, 440, 470], [-60, -61, -62, -64, -69, -79, -95, -120, -134.5]) - v
    arm = np.maximum(np.maximum(top, low * 0.93), np.maximum(x - W_EYE, 60.0 - x))
    return SD.smin(SD.smin(hub, arm, 22.0), e, 4.0)


PADS = [(sw * 210.0, sv * 36.0) for sw in (1, -1) for sv in (1, -1)]     # площадки с тремя отверстиями у ступицы: назначение — НЕТ ДАННЫХ, места ±4 мм


def trunnion_field(P):
    u, v, w = P[:, 0] - U_TR, P[:, 1], P[:, 2]; o = _outline(np.stack([w, v], 1)); lim = lambda d, a, b, r: SD.smax(d, np.maximum(a - u, u - b), r)
    d = lim(o, WEB[0], WEB[1], 5.0); r = np.hypot(v, w); e = np.hypot(np.abs(w) - W_EYE, v + DROP)
    d = SD.smin(d, lim(r - R_BOSS, -HL - 1.3, HL + 1.3, 4.0), 9.0); d = SD.smin(d, lim(e - R_EYE, -HL - 1.3, HL + 1.3, 4.0), 6.0)
    for pw, pv in PADS: q = np.stack([np.maximum(np.abs(w - pw) - 28.0, 0.0), v - pv], 1); d = SD.smin(d, lim(np.hypot(q[:, 0], q[:, 1]) - 17.0, WEB[0] - 9.3, 0.0, 3.0), 5.0)
    d = np.maximum(d, -np.maximum(r - (R_BUSH - 1.3), np.abs(u) - 60.0)); return np.maximum(d, -np.maximum(e - (R_HOLE - 1.3), np.abs(u) - 60.0))


def trunnion(k):
    U = (1.0, 0.0, 0.0); f0, f1 = U_TR - HL, U_TR + HL; lo, hi = (U_TR - 34.0, -172.0, -545.0), (U_TR + 34.0, 172.0, 545.0)
    h = [((f0 - 8.0, -160.0, -560.0), (f0, 160.0, -W_EYE + 90.0)), ((f0 - 8.0, -160.0, W_EYE - 90.0), (f0, 160.0, 560.0)), ((f0 - 8.0, -150.0, -150.0), (f0, 150.0, 150.0)), ((f1, -180.0, -560.0), (f1 + 8.0, 180.0, 560.0))]      # торцы кольца и глаз фрезерованы
    h += [((U_TR + WEB[0] - 14.0, pv - 22.0, pw - 50.0), (U_TR + WEB[0] - 8.0, pv + 22.0, pw + 50.0)) for pw, pv in PADS]
    h += [(V(f0 - 1, 0, 0), U, R_BUSH, 2 * HL + 2), (V(U_TR - 5.0, 0, 0), U, 126.0, 10.0, R_BUSH - 0.4)] + [(V(f0 - 1, -DROP, q * W_EYE), U, R_HOLE + 0.02, 2 * HL + 2) for q in (1, -1)]
    xp = U_TR + WEB[0] - 8.0; h += [(V(xp, pv, pw + q), U, L.TAP[10] if q else 2.5, 22.0 if q else 10.0) for pw, pv in PADS for q in (-28.0, 0.0, 28.0)]
    g = V(U_TR, -R_HUB, 0); h += [(g + V(0, -3.0, 0), (0, 1, 0), 9.0, 6.0), (g + V(0, 2.0, 0), (0, 1, 0), L.TAP[10] if False else 4.45, 11.0), (g + V(0, 12.0, 0), (0, 1, 0), 2.5, 28.0)]                                        # маслёнка снизу → канавка втулки
    X, F = SD.cast_np(trunnion_field, np.array(lo) / 1e3, np.array(hi) / 1e3, 2.5e-3, log="trunnion", ang=0)
    X, F, gen = SD.cut_manifold(X, F, [(np.array(q[0], float) / 1e3, np.array(q[1], float) / 1e3) if len(q) == 2 else (np.array(q[0], float) / 1e3, q[1]) + tuple(z / 1e3 for z in q[2:]) for q in h], log="trunnion")
    X, F = SD.refine_cast(X, F, trunnion_field, log="trunnion"); print("траверса: род", gen, "(ожидалось 4: три расточки + канал маслёнки в расточку)")
    me = bpy.data.meshes.new("t"); me.from_pydata(X @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float), [], F); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    o = k.ob("trunnion", "561-16-82111", bm, "steel", C.CAST); SD.field_normals(o.data, trunnion_field, lambda A: np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1), log="trunnion")
    k.ob("grease_fitting", "07020-00000", _nipple(g + V(0, 3.0, 0), (0, -1, 0)), "zinc"); return gen


def head(k, k2, s):
    """Головка 515-50-11731: стальная гильза Ø108 в глазу, резина, палец Ø60 с лысками под болты М16; под полкой вилка 5 с двумя приварными гайками."""
    E = (U_TR, -DROP); o = lev(E, 0, 0, s * W_EYE); A = V(1, 0, 0); pn = "515-50-11731"
    k.ob("head_sleeve", pn, L.rev(bmesh.new(), o - A * HL, A, [(47.5, 1.0), (48.5, 0), (R_HOLE - 1.5, 0), (R_HOLE, 1.5), (R_HOLE, 2 * HL - 1.5), (R_HOLE - 1.5, 2 * HL), (48.5, 2 * HL), (47.5, 2 * HL - 1.0)], 72))

    def f(P):
        b, h, w = P[:, 0], P[:, 1], P[:, 2]; r = np.hypot(h, w); d = SD.smax(r - 30.0, np.abs(b) - 83.0, 2.0); pl = np.where(np.abs(b) > B_BOLT, np.hypot(np.abs(b) - B_BOLT, w) - 27.0, -30.0); d = SD.smax(d, pl, 2.0)
        d = SD.smax(d, -np.maximum(32.0 - np.abs(b), H_PIN - np.abs(h)), 1.5)
        for q in (-B_BOLT, B_BOLT): d = np.maximum(d, 8.8 - np.hypot(b - q, w))
        return d
    k.ob("head_pin", pn, L.sdf((-88, -34, -34), (88, 34, 34), 1.4, f, o, np.stack([BK, UP, W], 1)))
    bm = bmesh.new(); prof = [("i", t) for t in np.linspace(-25, 25, 9)] + [("m", 25)] + [("o", t) for t in np.linspace(24, -24, 9)] + [("m", -25)]; R = []
    for i in range(72):
        a = 2 * math.pi * i / 72; ca, sa = math.cos(a), math.sin(a); row = []
        for q, t in prof:
            pi, po = o + BK * t + (UP * ca + W * sa) * 30.03, o + A * t + (V(0, 1, 0) * ca + W * sa) * 47.47
            row.append(bm.verts.new(L.bl(pi if q == "i" else po if q == "o" else (o + BK * (t * 0.86) + (UP * ca + W * sa) * 30.03) * 0.5 + (o + A * (t * 0.80) + (V(0, 1, 0) * ca + W * sa) * 47.47) * 0.5)))
        R.append(row)
    n = len(prof)
    for i in range(72):
        for j in range(n): bm.faces.new((R[i][j], R[i][(j + 1) % n], R[(i + 1) % 72][(j + 1) % n], R[(i + 1) % 72][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); k.ob("head_rubber", pn, bm, "rubber", L.RB)
    hb = -H_PIN - T_SH_F - 0.05; t5 = 6.0; m = bmesh.new()                                              # вилка 5: лист 6 мм, рожки назад и вперёд от проушины, гайки М16 снизу
    out = L.rpoly([(-70, -20), (-38, -20), (-38, 77.5), (38, 77.5), (38, -20), (70, -20), (70, 86), (-70, 86)], [4, 4, 6, 6, 4, 4, 6, 6]); L.plate(m, lev(E, 0, hb, s * W_EYE), BK, W * s, -UP, out, t5, [(q, 0, 8.9) for q in (-B_BOLT, B_BOLT)], r=0.8)
    for q in (-B_BOLT, B_BOLT): FST.nut(m, mv(lev(E, q, hb - t5 - 0.02, s * W_EYE)), dv(-UP), 0.016, 0.013, conv=HF._bl)
    k2.ob("nut_bracket", "561-16-82120", m)
    for q in (-B_BOLT, B_BOLT): k2.bolt("01010-81680", lev(E, q, H_PIN, s * W_EYE), UP, WASH)


# ------------------------------------------------------------------ сборка
_p = frame_level(FD.TX_REAR); _d = V(_p[0] - PIN[0], _p[1] - PIN[1], 0)
HS = float(_d @ UP); RB = [float(_d @ BK) + q for q in (-86.5, 86.5)]     # верх задней полки относительно оси пальца; отверстия полки вдоль машины
_q = frame_level(FD.TX_FRONT); FRONT_GAP = (float((V(_q[0] - U_TR, _q[1] + DROP, 0)) @ BK), float((V(_q[0] - U_TR, _q[1] + DROP, 0)) @ UP))


def build_mount(coll, M, parts=("rear", "front", "trunnion")):
    """Все позиции рис. 273 и 320 → [объекты]. Сетки в осях узла; в машину — hd785_tx_pose (NEW)."""
    n0 = len(coll.objects); k, k2 = L.K(coll, M, FIG), L.K(coll, M, FIG2)
    assert abs(HS + 7.2) < 0.6 and max(map(abs, FRONT_GAP)) < 1.0, "рама и агрегат не сошлись: полка %.2f, головка %s" % (HS, FRONT_GAP)
    for s in (1, -1):
        if "rear" in parts: rear(k, k2, s)
        if "front" in parts: head(k, k2, s)
    if "trunnion" in parts: trunnion(k)
    return list(coll.objects)[n0:]


def to_machine():
    """Оси сетки узла → Blender машины при новой позе."""
    from mathutils import Matrix
    return Matrix.Translation((0.0, -TP.NEW[0], TP.NEW[1])) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(TP.TILT, 4, 'Y')
