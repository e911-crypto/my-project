"""Komatsu HD785-7 — тормозной клапан (предохранительный, масло охлаждения тормозов) 561-60-69900 с трубой 561-61-85860 и кронштейном:
H0125-002001 / 002 / 003A или H0125-004001 / 002 / 003 (рис. 382, 383, 385 / 384).

Обе группы — один и тот же узел в двух вариантах: одни рисунки, один клапан и одна труба, разные кронштейны (561-61-81422 с разъёмом 12 или 561-84-8A420).
Клапан — по ортогональным видам рис. 382 (1,62 пкс/мм), труба и кронштейн — по изометрии рис. 384 (±15 мм, ОЦЕНКА). Таблица — docs/measure/hyd_H0125.md.
Местные оси, мм: a — вдоль корпуса от грани порта, b — поперёк (к кронштейну), c — вверх; c = 0 — стык клапана с блоком трубы. Место на машине — параметры
build_brake_valve: узел стоит на лонжероне у передней опоры КПП (рис. 383), опора ждёт перестройки агрегата.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402
import hd785_sdf as SD  # noqa: E402

V = Vector
LA, LB, LC = 161.0, 120.0, 117.3                      # Т1 корпус
AX = (70.4, 56.2)                                     # Т2 ось золотника (a, b)
MNT = [(15.4, 14.8), (146.2, 14.8), (15.4, 105.2), (146.2, 105.2)]   # Т3 болты M12×140
PC = 60.8                                             # Т4 ось порта по высоте; фланец код 61, 2": 77,8 × 42,9
F2L, F2S = 77.8, 42.9
TH = 78.0                                             # Т8 высота блока трубы
BB = ((31.0, -12.0), (117.0, -12.0), (117.0, -46.0))   # Т9 болты 5 (a, c) сквозь блок в кронштейн
PL_L = [(72.0, 24.0, -40.0), (72.0, -80.0, -40.0), (-184.0, -80.0, -92.0)]      # Т10 левая труба 2": ось
PL_R = [(74.0, 60.0, -50.0), (74.0, 60.0, -163.0), (378.0, 60.0, -163.0)]    # Т11 правая труба 1½"


def valve_fn(P):
    """Корпус 561-60-69810 в осях (a, b, c)."""
    d = SD.box(P, (LA / 2, LB / 2, LC / 2), (LA / 2, LB / 2, LC / 2), 1.0); cz = lambda R, z0, z1: SD.cyl(P, (AX[0], AX[1], 0), 2, R, z0, z1); D = []
    for a, b in MNT:
        D.append(SD.cyl(P, (a, b, 0), 2, 6.75, -2, LC + 2))
    r = np.hypot(P[:, 0] - AX[0], P[:, 1] - AX[1]); D += [np.maximum(r - np.clip(19.0 - np.clip(P[:, 2] - 20.0, 0, 7.0) * 0.96, 12.3, 19.0), np.maximum(P[:, 2] - 27.0, -P[:, 2] - 2)), cz(12.3, 26, 41)]       # вход снизу Ø38, седло Ø24,6
    D += [cz(14.85, 39.5, 92), cz(30.2, 40.0, 67.3), cz(17.25, 88.0, LC + 2), cz(20.6, LC - 3.0, LC + 2)]                                                                     # расточка, камера, гнездо пробки
    D.append(SD.cyl(P, (0, AX[1], PC), 0, 19.0, -2, 46.0)); D.append(SD.capsule(P, (40.0, AX[1], PC - 4.0), (AX[0], AX[1], PC - 8.0), 13.0))
    for sb in (-1, 1):
        for sc in (-1, 1):
            D.append(SD.cyl(P, (0, AX[1] + sb * F2S / 2, PC + sc * F2L / 2), 0, 5.1, -2, 30.0))
    for q in D:
        d = np.maximum(d, -q)
    return d


def _pipe(P, pts, R):
    """Поле трубы по ломаной с дугами (точки — уже сглаженная ось)."""
    d = np.full(len(P), 1e3)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, SD.capsule(P, a, b, R))
    return d


def axis_pts(L, R):
    return [tuple(p) for p in H.polyline([V(q) for q in L], R, 10)]


def tube_fn(P):
    """Сварная труба 561-61-85860: блок со скосом, две трубы, фланцы, бобышка пробки 6, швы — галтелью."""
    a, b, c = P[:, 0], P[:, 1], P[:, 2]; A1, A2 = axis_pts(PL_L, 76.0), axis_pts(PL_R, 57.0)
    blk = SD.box(P, (LA / 2, LB / 2, -TH / 2), (LA / 2, LB / 2, TH / 2), 1.5); blk = np.maximum(blk, (a - 161.0) * 0.756 - (c + 26.0) * 0.654)          # скос снизу у дальнего конца
    cut = lambda q, p, n: np.maximum(q, (P - np.asarray(p, float)) @ (np.asarray(n, float) / np.linalg.norm(n)))
    n1 = np.subtract(A1[-1], A1[-2]); n2 = np.array([1.0, 0, 0])
    t1 = cut(_pipe(P, A1, 30.25), A1[-1], n1); t2 = cut(_pipe(P, A2, 24.3), A2[-1], n2)
    d = SD.smin(SD.smin(blk, t1, 6.0), t2, 6.0)
    e1 = n1 / np.linalg.norm(n1); s1 = np.array([0, 1.0, 0]); l1 = np.cross(e1, s1); Q = P - np.asarray(A1[-1]); w1, x1, y1 = Q @ e1, Q @ s1, Q @ l1
    f1 = SD.box(np.stack([w1, x1, y1], 1), (-9.0, 0, 0), (9.0, 46.0, 46.0), 1.0); f1 = np.maximum(f1, (np.abs(x1) + np.abs(y1)) - 84.0)                   # фланец с четырьмя болтами, углы срезаны (рис. 384)
    Q = P - np.asarray(A2[-1]); f2 = SD.box(Q, (-11.0, 0, 0), (11.0, 28.0, 47.0), 1.0); f2 = np.maximum(f2, np.abs(Q[:, 1]) * 0.8 + np.abs(Q[:, 2]) - 57.0)  # фланец 1½" код 61: 69,9 по высоте
    d = SD.smin(SD.smin(d, f1, 5.0), f2, 5.0); bs = SD.cyl(P, (322.0, 60.0, 0), 2, 9.5, -143.0, -125.0, 0.8); d = SD.smin(d, bs, 4.0)
    D = [_pipe(P, A1, 26.4), _pipe(P, A2, 20.6), SD.cyl(P, (AX[0], AX[1], 0), 2, 19.0, -45.0, 3.0), SD.box(P, (72.0, 58.0, -45.0), (31.0, 34.0, 18.0), 8.0), SD.cyl(P, (322.0, 60.0, 0), 2, 4.65, -145.0, -120.0)]
    D[0] = np.maximum(D[0], -b - 200.0)
    D.append(np.maximum(np.abs(np.hypot(x1, y1) - 30.6) - 2.0, np.abs(w1) - 2.5))                                                                            # канавка кольца 3 — 07000-A2060
    r = np.hypot(a - AX[0], b - AX[1]); D.append(np.maximum(np.abs(r - 25.9) - 2.4, np.abs(c) - 2.6))                                                       # канавка кольца 2 — 07000-A3048
    for (x, y) in MNT:
        D.append(SD.cyl(P, (x, y, 0), 2, 5.1, -27.0, 3.0))
    for (x, z) in BB:
        D.append(SD.cyl(P, (x, 0, z), 1, 6.75, -3.0, LB + 3))
    for s in (-1, 1):
        for t in (-1, 1):
            D.append(np.maximum(np.hypot(x1 - s * 35.0, y1 - t * 35.0) - 5.1, np.abs(w1 + 9.0) - 12.0)); D.append(np.maximum(np.hypot(Q[:, 1] - s * 17.85, Q[:, 2] - t * 34.95) - 5.1, np.abs(Q[:, 0] + 11.0) - 14.0))
    for q in D:
        d = np.maximum(d, -q)
    return d


def build_brake_valve(coll, M, O=(0.0, 0.0, 0.0), ea=(0, 0, 1), eb=(1, 0, 0), ec=(0, 1, 0), var="H0125-002"):
    """Узел целиком; O — точка a = b = c = 0 (м, оси машины). var: H0125-002 (кронштейн 561-61-81422 с разъёмом 12) или H0125-004 (561-84-8A420)."""
    H.mats(M); mm = 1e-3; O, ea, eb, ec = V(O), V(ea), V(eb), V(ec); out = []; q3 = lambda a, b, c: O + (ea * a + eb * b + ec * c) * mm
    F1, F2, F3 = (var + "001", var + "002", var + ("003A" if var.endswith("002") else "003"))
    L = lambda pr: [(r * mm, t * mm) for r, t in pr]

    def sdf(q, fn, lo, hi, step, mat, rho, dc=0.0):
        G = SD.Grid((0, 0, 0), np.eye(3), np.array(lo, float) - 0.0371, np.array(hi, float), step); bm = G.mesh_fn(fn)
        for x in bm.verts:
            a, b, c = x.co; x.co = H._bl(q3(a, b, c + dc))
        q.p.append((bm, mat, rho))
    # ------------------------------------------------ клапан 561-60-69900
    q = H.Part(coll, M, "brake_valve_block", "561-60-69810", F1); sdf(q, valve_fn, (0, 0, 0), (LA, LB, LC), 0.8, "hyd_cast", 7850.0); out.append(q.done(smooth=38.0)); p = q3(AX[0], AX[1], 0)
    q = H.Part(coll, M, "brake_valve_poppet", "568-61-15630", F1); bm = q.add("hyd_steel")
    H.lathe(bm, p, ec, L([(0, 33.0), (10.0, 33.0), (12.1, 34.5), (12.1, 40.2), (14.7, 42.8), (14.7, 86.5), (11.6, 86.5), (11.6, 52.0), (0, 52.0)]), 48, False); H.cut(bm, [H.cyl(p + ec * 46.0 * mm - d_ * 16 * mm, d_, 3.0 * mm, 32 * mm, 20) for d_ in (ea,)] + [H.cyl(p + ec * 45.0 * mm, ec, 3.0 * mm, 9.0 * mm, 20)]); out.append(q.done())
    q = H.Part(coll, M, "brake_valve_spring", "561-60-11170", F1); e, f = H.perp(ec); k = 18; n = 10; r = 1.5; L0 = 101.9 - 52.1
    H.solid(q.add("hyd_wire"), [p + ec * (52.05 + r + (L0 - 2 * r) * min(1, max(0, (i / k - 0.8) / n))) * mm + (e * math.cos(2 * math.pi * i / k) + f * math.sin(2 * math.pi * i / k)) * 9.6 * mm for i in range(int(k * (n + 1.6)) + 1)], r * mm, 8); out.append(q.done())
    q = H.Part(coll, M, "brake_valve_plug", "566-16-11351", F1); bm = q.add("hyd_zinc"); t = LC
    H.lathe(bm, p, ec, L([(0, 102.0), (12.4, 102.0), (12.4, 90.0), (16.4, 90.0), (16.4, t - 5.0), (15.9, t - 4.6), (15.9, t + 0.02), (22.2, t + 0.02), (22.2, t + 2.4), (0, t + 2.4)]), 48, False)
    H.thread(q.add("hyd_zinc"), p + ec * 91.0 * mm, ec, (t - 6.2 - 91.0) * mm, 36 * mm, 1.5 * mm, 16.41 * mm, n=48); H.hexa(q.add("hyd_zinc"), p + ec * (t + 2.4) * mm, ec, 0.041, 0.0125); out.append(q.done())
    out.append(H.oring(coll, M, F1, "07000-A3032", p + ec * (t - 1.5) * mm, ec, 18.0 * mm, 1.65 * mm))
    for a, b in MNT:
        out += H.bolt(coll, M, F2, "01011-81240", "01643-31232", 0.012, 0.140, q3(a, b, LC), ec)
    # ------------------------------------------------ труба 1 с кольцами 2, 3, пробка 6 с кольцом 7
    q = H.Part(coll, M, "brake_tube", "561-61-85860", F3); sdf(q, tube_fn, (-215, -120, -215), (380, LB + 2, 1.5), 1.25, "hyd_tube", 7850.0); out.append(q.done(smooth=40.0))
    out.append(H.oring(coll, M, F3, "07000-A3048", q3(AX[0], AX[1], -1.15), ec, 25.9 * mm, 1.45 * mm))
    A1 = axis_pts(PL_L, 76.0); n1 = (V(A1[-1]) - V(A1[-2])).normalized(); g = ea * n1.x + eb * n1.y + ec * n1.z; pe = q3(*A1[-1])
    out.append(H.oring(coll, M, F3, "07000-A2060", pe - g * 1.1 * mm, g, 30.6 * mm, 1.45 * mm))
    pb = q3(322.0, 60.0, -125.0); q = H.Part(coll, M, "plug", "07040-11007", F3); bm = q.add("hyd_zinc")
    H.lathe(bm, pb, ec, L([(0, -11.0), (4.35, -11.0), (4.35, -2.4), (4.0, -2.0), (4.0, 0.02), (8.2, 0.02), (8.2, 1.2), (0, 1.2)]), 32, False); H.thread(q.add("hyd_zinc"), pb - ec * 10.8 * mm, ec, 8.2 * mm, 10 * mm, 1.0 * mm, 4.36 * mm, n=36); H.hexa(q.add("hyd_zinc"), pb + ec * 1.2 * mm, ec, 0.017, 0.006); out.append(q.done())
    out.append(H.oring(coll, M, F3, "07002-61023", pb - ec * 1.1 * mm, ec, 5.0 * mm, 0.95 * mm))
    # полуфланцы 9 с болтами 10 на фланце 1½"
    fl, holes = H.split_flange(coll, M, F3, "07371-31465", q3(*PL_R[-1]), ea, ec); out += fl
    for h_ in holes:
        out += H.bolt(coll, M, F3, "07372-21240", "01643-51232", 0.012, 0.040, h_, ea)
    # ------------------------------------------------ кронштейн 8, болты 5
    pn8 = "561-61-81422" if var.endswith("002") else "561-84-8A420"; q = H.Part(coll, M, "brake_bracket", pn8, F3); T = 9.0; b0 = LB + 0.05; bm = q.add("hyd_cast")
    hol = [X.circ(a * mm, c * mm, 6.75 * mm, 24) for a, c in BB] + [X.circ(a * mm, c * mm, 6.75 * mm, 24) for a, c in ((219.0, 8.0), (220.0, -51.0), (-34.0, -55.0))]
    X.plate(bm, q3(0, b0, 0), ea, ec, eb, X.rpoly([(-0.064, -0.072), (0.238, -0.072), (0.240, 0.030), (0.190, 0.032), (-0.064, 0.034)], [0.014, 0.010, 0.018, 0.0, 0.010], 5), T * mm, hol, r=0.0008)
    for a, c in BB:                                                                                                # приварные гайки M12 под болты 5
        H.hexa(q.add("hyd_zinc"), q3(a, b0 + T - 0.05, c), eb, 0.019, 0.0105, bore=0.00522)
    for a, c in ((219.0, 8.0), (220.0, -51.0), (-34.0, -55.0)):                                                  # бобышки под болты рамы (рис. 384)
        H.lathe(q.add("hyd_cast"), q3(a, b0 + T - 0.05, c), eb, L([(6.75, 0), (14.0, 0), (14.0, 12.0), (13.2, 12.8), (6.75, 12.8)]), 32, True)
    _strap(q, q3, b0 + T, ea, eb, ec)                                                                              # стойка: вверх и полка над трубой, полоса 40 × 6
    X.plate(q.add("hyd_cast"), q3(161.0 - 20.0, b0 + T + 3.0 - 176.0, 249.0 - 40.4), ea, ec, -eb, X.rpoly([(0.0, 0.0), (0.040, 0.0), (0.040, 0.0375), (0.0, 0.0375)], 0.004, 3), 0.005, [X.circ(0.020, 0.012, 0.0045, 18)], r=0.0006); out.append(q.done())
    for a, c in BB:
        out += H.bolt(coll, M, F3, "01011-81245", "01643-31232", 0.012, 0.145, q3(a, 0.0, c), -eb)
    if var.endswith("002"):                                                                                        # 12 — разъём 561-06-63730 на полке кронштейна (заглушка жгута, форма — ОЦЕНКА по рис. 385)
        q = H.Part(coll, M, "connector", "561-06-63730", F3); pc = q3(161.0, b0 + T + 3.0 - 105.0, 249.0 + 3.1)
        X.plate(q.add("hyd_hose", 1400.0), pc, ea, eb, ec, X.rpoly([(-0.011, -0.022), (0.011, -0.022), (0.011, 0.022), (-0.011, 0.022)], 0.003, 3), 0.020, r=0.001); X.plate(q.add("hyd_hose", 1400.0), pc + ec * 0.0200, ea, eb, ec, X.rpoly([(-0.004, -0.014), (0.004, -0.014), (0.004, 0.014), (-0.004, 0.014)], 0.001, 2), 0.003, r=0.0004); out.append(q.done())
    return out


def _strap(q, q3, b1, ea, eb, ec):
    """Стойка кронштейна: полоса 40 × 6 вверх с гибом R 16 и полкой над трубой (лента по средней линии)."""
    import bmesh
    t = 3.0; pts = H.polyline([q3(161.0, b1 + t, -29.0), q3(161.0, b1 + t, 249.0), q3(161.0, b1 + t - 214.0, 249.0)], 0.016, 8); bm = q.add("hyd_cast"); rg = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = d.cross(ea).normalized(); rg.append([bm.verts.new(H._bl(p + ea * a + n * k)) for a, k in ((-0.020, -0.003), (0.020, -0.003), (0.020, 0.003), (-0.020, 0.003))])
    for A, B in zip(rg[:-1], rg[1:]):
        for i in range(4):
            bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
    bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1])
    ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 1.0]; bmesh.ops.bevel(bm, geom=ed, offset=0.0008, segments=2, affect='EDGES')
