"""Komatsu HD785-7 — клапан управления разгрузкой (EPC подъёма кузова) 56B-43-12402, H3410-036013 (рис. 400), 20 позиций.

Источники: рис. 400 — состав; мануал SRU05913 стр. 242–243 (9JY04658) — пять видов, разрез A-A, разрезы по корпусу и распределителю, схема; фото komatsu.com
`56B-43-12402_PB-JPG-01…06` — вид и цвет; ISO 4401-03 (NG6) — присоединительная плоскость распределителя 14. Таблица — docs/measure/hyd_H3410-036013.md.
Местные оси, мм: u — вправо, v — вверх, w — от привалочной плоскости наружу (вид спереди мануала). Место на машине — параметры build_epc (frame):
клапан стоит на кронштейне 561-61-81431 (H3410-036014), его место на машине пока не найдено.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402
import hd785_sdf as SD  # noqa: E402

V = Vector
FIG, ASM = "H3410-036013", "56B-43-12402"
# ---------------------------------------------------------------- таблица (docs/measure/hyd_H3410-036013.md), мм
BU, BV, BW = 117.0, 139.7, 56.0                       # Т1 корпус
MNT = ((9.6, 10.4), (106.5, 10.4), (106.3, 96.5))     # Т2 три отверстия Ø11 под болты M10×80
VC = (52.5, 115.8)                                    # Т3 середина распределителя; болты M5 — ISO 4401-03: 40,5 × 31
VB = [(VC[0] - 20.25, VC[1] - 15.5), (VC[0] + 20.25, VC[1] - 15.5), (VC[0] + 20.25, VC[1] + 15.5), (VC[0] - 20.25, VC[1] + 15.5)]
VP, VT, VA, VBp = (53.75, 105.4), (53.75, 126.2), (45.0, 115.8), (62.5, 115.8)   # Т3 каналы P, T, A, B на плоскости (P — ближе к соленоиду b, разрез A-A)
SB = (54.2, 73.5)                                     # Т4 ось пропорционального соленоида b
SBS = (18.4, 12.4)                                    # Т4 винты фланца от оси
RV = (45.7, 33.4)                                     # Т5 ось предохранительного клапана 15 (v, w)
PA, PT2, PB, PP1 = (115.0, 23.4), (72.7, 23.4), (115.0, 23.4), (65.7, 33.8)      # Т6 порты A, T2 (левая грань), B, P1 (правая) — (v, w)
T1, P8A, P8B, P16 = (30.1, 32.7), (74.5, 32.7), (54.5, 14.1), (54.3, 32.3)       # Т7 нижняя грань: T1, пробки 8 (обратный клапан, фильтр), пробка 16 — (u, w)
P19 = (53.8, 17.4)                                    # Т8 пробка 19 на порту P2 (передняя грань)
C2, C3, TV = (54.3, 41.0), (54.3, 31.4), (23.0, 45.0)  # Т9 вертикальные каналы от верхней грани (u, w): к P, обратная связь, слив T
C2R, C3R, TVR = 2.5, 2.6, 3.0
TU = (123.6, 48.4, 2.4)                               # Т9 канал слива T вдоль u (v, w, R)
BF = (59.8, 2.4)                                      # Т9 канал питания от задней грани (v, R)
W_BAR = 21.0                                          # дно гнезда гильзы 3


def body_fn(P):
    u, v, w = P[:, 0], P[:, 1], P[:, 2]
    cu = lambda c, R, a, b: SD.cyl(P, (0, c[0], c[1]), 0, R, a, b)          # вдоль u, c = (v, w)
    cv = lambda c, R, a, b: SD.cyl(P, (c[0], 0, c[1]), 1, R, a, b)          # вдоль v, c = (u, w)
    cw = lambda c, R, a, b: SD.cyl(P, (c[0], c[1], 0), 2, R, a, b)          # вдоль w, c = (u, v)
    d = SD.box(P, (BU / 2, BV / 2, BW / 2), (BU / 2, BV / 2, BW / 2), 0.6); D = []

    def port(ax, c, h0, sg, pn7, depth, spot):
        """Порт с фаской под кольцо (ISO 6149) и цековкой spot; сверло под резьбу."""
        d_, pt, _, _ = H.BOSS[pn7]; rr = d_ / 2 - 0.34 * pt; x = P[:, ax]; h = (x - h0) * sg; o = [i for i in range(3) if i != ax]
        rad = np.hypot(P[:, o[0]] - c[0], P[:, o[1]] - c[1])
        D.append(np.maximum(rad - spot, np.maximum(h - 0.8, -h - 3))); D.append(np.maximum(np.maximum(rad - (d_ / 2 + 1.75 - np.clip(h - 0.8, 0, 2.4) * 0.65), h - 3.3), -h - 3)); D.append(np.maximum(np.maximum(rad - rr, h - depth), -h - 3))
    for c in MNT:
        D.append(cw(c, 5.5, -2, BW + 2))
    for c in VB:
        D.append(cw(c, 2.1, BW - 15, BW + 2))
    for s in (-1, 1):
        D.append(cw((SB[0] + s * SBS[0], SB[1] + s * SBS[1]), 2.1, BW - 13, BW + 2))
    D += [cw(VP, 3.75, C3[1] - 1, BW + 2), cw(VT, 3.75, 47.0, BW + 2), cw(VA, 3.75, PA[1] - 3, BW + 2), cw(VBp, 3.75, PB[1] - 3, BW + 2)]
    port(0, PA, 0, 1, "07002-61423", 16, 16.3); D.append(cu(PA, 3.75, 10, VA[0] + 3))
    port(0, PB, BU, -1, "07002-61423", 16, 14.5); D.append(cu(PB, 3.75, VBp[0] - 3, BU - 10))
    port(0, PT2, 0, 1, "07002-61423", 16, 16.3); D.append(cu(PT2, 2.4, 10, SB[0]))
    port(0, PP1, BU, -1, "07002-62034", 20, 17.0); D += [cu(PP1, 8.0, 82, BU - 15), cu(PP1, 5.0, P8A[0], 84)]
    port(1, T1, 0, 1, "07002-62034", 20, 19.0); D.append(cv(T1, 7.5, 15, RV[0]))
    D += [cu(RV, 11.0, -2, 22), cu(RV, 12.4, 21.9, 37), cu(RV, 10.0, 36.9, 44), cu(RV, 8.0, 43.9, 49), cu(RV, 5.0, 48.9, P8A[0])]
    for c, r2, v2 in ((P8A, 6.6, 52.0), (P8B, 7.0, 26.0)):
        D += [cv(c, 14.1, -2, 0.8), cv(c, 8.45, -2, 15.0), cv(c, r2, 14.9, v2)]
    D += [cv(P8A, 4.5, 51.9, PP1[0]), cv(P8B, 5.6, 25.9, 41.0), cv(P8B, 2.7, 40.9, BF[0])]
    D += [cv(P16, 3.9, -2, RV[0]), cw(P19, 6.5, 37, BW + 2), cw(P19, 16.0, BW - 0.8, BW + 2), cw((54.3, P19[1]), 3.5, P8B[1], 38)]
    r = np.hypot(u - P19[0], v - P19[1]); D.append(np.maximum(r - (8.75 - np.clip(BW - 0.8 - w, 0, 2.4) * 0.65), np.maximum(BW - 3.3 - w, w - BW - 2)))
    D += [cw(SB, 7.02, W_BAR, BW + 2), cw(SB, 9.0, BW - 6, BW + 2), cw((54.3, BF[0]), BF[1], -2, 37.0), cv((54.3, 36.0), 1.9, BF[0], SB[1])]
    D += [cv(C2, C2R, SB[1], BV + 2), cv(C3, C3R, SB[1], BV + 2), cv(TV, TVR, 50.0, BV + 2), cu(TU[:2], TU[2], -2, VT[0])]
    for q in D:
        d = np.maximum(d, -q)
    return d


def valve_fn(P):
    """Корпус распределителя 14 (4WE6): брус 69,4 × 44 × 48, расточка золотника Ø12 с пятью камерами, каналы P / A / B / T."""
    d = SD.box(P, (VC[0] + 1.1, VC[1], BW + 24.0), (34.7, 22.0, 24.0), 0.8); x0 = VC[0] + 1.1; cu = lambda R, a, b: SD.cyl(P, (0, VC[1], BW + 24.0), 0, R, x0 + a, x0 + b); D = [cu(6.03, -40, 40), cu(9.0, -36, -25.5), cu(9.0, 25.5, 36)]
    for c, w_ in ((-21.0, 6.0), (-10.0, 5.0), (0.0, 5.0), (10.0, 5.0), (21.0, 6.0)):                               # T, A, P, B, T
        D.append(cu(9.2, c - w_ / 2, c + w_ / 2))
    zc = BW + 24.0
    D += [SD.cyl(P, (VP[0], VP[1], 0), 2, 3.6, BW - 2, zc - 4), SD.cyl(P, (VA[0], VA[1], 0), 2, 3.6, BW - 2, zc), SD.cyl(P, (VBp[0], VBp[1], 0), 2, 3.6, BW - 2, zc), SD.cyl(P, (VT[0], VT[1], 0), 2, 3.6, BW - 2, zc + 13.5)]
    D += [SD.capsule(P, (VP[0], VP[1], zc - 5), (x0, VC[1] - 6.5, zc - 5), 2.6), SD.cyl(P, (0, VT[1], zc + 11.5), 0, 2.4, x0 - 21, x0 + 21)]                       # P — к средней камере; T — вдоль верха к крайним
    D += [SD.capsule(P, (x0 + s * 21.0, VT[1], zc + 11.5), (x0 + s * 21.0, VC[1] + 6.0, zc + 4.0), 2.2) for s in (-1, 1)]
    for c in VB:
        D += [SD.cyl(P, (c[0], c[1], 0), 2, 2.75, BW - 2, BW + 60), SD.cyl(P, (c[0], c[1], 0), 2, 4.8, BW + 48 - 5.5, BW + 60)]
    for c in (VP, VT, VA, VBp):                                                                                   # гнёзда колец 9,25 × 1,78
        D.append(SD.cyl(P, (c[0], c[1], 0), 2, 6.1, BW - 2, BW + 1.35))
    for q in D:
        d = np.maximum(d, -q)
    return d


def build_epc(coll, M, O=(0.0, 0.0, 0.0), eu=(1, 0, 0), ev=(0, 1, 0), ew=(0, 0, 1)):
    """Клапан целиком; O — левый нижний угол привалочной плоскости (м, оси машины), eu / ev / ew — его оси."""
    H.mats(M); O, eu, ev, ew = V(O), V(eu).normalized(), V(ev).normalized(), V(ew).normalized(); mm = 1e-3; out = []
    q3 = lambda a, b, c: O + (eu * a + ev * b + ew * c) * mm
    L = lambda pr: _ax([(r * mm, t * mm) for r, t in pr])

    def part(tag, pn, mat="hyd_steel", rho=7850.0):
        q = H.Part(coll, M, tag, pn, FIG); return q, q.add(mat, rho)

    def sdf(q, fn, lo, hi, step, mat, rho):
        G = SD.Grid((0, 0, 0), np.eye(3), np.array(lo, float) - 0.0371, np.array(hi, float), step); bm = G.mesh_fn(fn)
        for x in bm.verts:
            x.co = H._bl(q3(*x.co))
        q.p.append((bm, mat, rho))

    def lat(tag, pn, p, a, prof, mat="hyd_steel", n=36, closed=None, sub=False, rho=7850.0):
        q, bm = part(tag, pn, mat, rho); H.lathe(bm, p, a, L(prof), n, closed); o = q.done(sub=sub); out.append(o); return o

    def spring(tag, pn, p, a, R, r, L0, n, sub=False):
        q, bm = part(tag, pn, "hyd_wire"); e, f = H.perp(a); k = 18; N = int(k * (n + 1.6))
        pts = [p + a * (r + (L0 - 2 * r) * min(1, max(0, (i / k - 0.8) / n))) * mm + (e * math.cos(2 * math.pi * i / k) + f * math.sin(2 * math.pi * i / k)) * R * mm for i in range(N + 1)]
        H.solid(bm, pts, r * mm, 8); out.append(q.done(sub=sub))

    def shcs(pn, p, a, d, Lb, tag="bolt", sub=False):
        """Винт с внутренним шестигранником DIN 912: опорная плоскость головки p, стержень вдоль −a."""
        q, bm = part(tag, pn, "hyd_zinc"); h = {5.0: (8.5, 5.0, 4.0)}[d]
        H.lathe(bm, p, a, L([(0, 0), (h[0] / 2, 0), (h[0] / 2, h[1] - 0.4), (h[0] / 2 - 0.4, h[1]), (0, h[1])]), 28, False); H.cut(bm, [_hexcut(p + a * (h[1] - 2.6) * mm, a, h[2] * mm, 3.0 * mm)])
        X.FST.stud(q.add("hyd_zinc"), p - a * (Lb - 0.0) * mm, a, d * mm, (Lb + 0.2) * mm, conv=H._bl); out.append(q.done(sub=sub))
    # ------------------------------------------------ 1 корпус
    q = H.Part(coll, M, "epc_body", "UCR971019811", FIG); sdf(q, body_fn, (0, 0, 0), (BU, BV, BW), 0.62, "hyd_rexroth", 7200.0)
    a0 = q3(101.7, 61.4, BW + 0.02); X.plate(q.add("hyd_plastic", 2700.0), a0, eu, ev, ew, X.rpoly([(-0.0078, -0.0183), (0.0078, -0.0183), (0.0078, 0.0183), (-0.0078, 0.0183)], 0.0006, 2), 0.0008, r=0.0)
    for s in (-1, 1):
        H.lathe(q.add("hyd_steel"), a0 + ev * s * 0.0150 + ew * 0.0008, ew, L([(0, 0), (1.6, 0), (1.3, 0.8), (0, 1.1)]), 16, False)
    out.append(q.done(smooth=38.0))
    # ------------------------------------------------ 9 пробки каналов ×5, 16
    def cplug(tag, pn, p, a, R, h):
        q, bm = part(tag, pn); H.lathe(bm, p - a * h * mm, a, L([(0, 0), (R - 0.15, 0), (R, 0.6), (R + 0.02, h - 0.3), (0, h - 0.3)]), 28, False); H.cut(bm, [_hexcut(p - a * 3.4 * mm, a, R * 0.95 * mm, 4.0 * mm)]); out.append(q.done())
    cplug("plug", "UC1701538797", q3(C2[0], BV, C2[1]), ev, C2R, 8.0); cplug("plug", "UC1701538797", q3(C3[0], BV, C3[1]), ev, C3R, 8.0); cplug("plug", "UC1701538797", q3(TV[0], BV, TV[1]), ev, TVR, 8.0)
    cplug("plug", "UC1701538797", q3(0, TU[0], TU[1]), -eu, TU[2], 8.0); cplug("plug", "UC1701538797", q3(54.3, BF[0], 0), -ew, BF[1], 8.0); cplug("plug", "UC1701538687", q3(P16[0], 0, P16[1]), -ev, 3.9, 9.0)
    # ------------------------------------------------ 3 гильза, 4 золотник, 6 пружина, 11 кольцо, 2 соленоид b, 10 винты
    pb = q3(SB[0], SB[1], 0)
    q, bm = part("epc_barrel", "UC1100351542")
    H.lathe(bm, pb, ew, L([(4.0, 26), (6.5, 26), (7.0, 26.5), (7.0, 29.5), (5.9, 29.5), (5.9, 33.0), (7.0, 33.0), (7.0, 34.5), (5.9, 34.5), (5.9, 37.0), (7.0, 37.0), (7.0, 38.5), (5.9, 38.5), (5.9, 43.5), (7.0, 43.5), (7.0, 49.8), (4.0, 49.8)]), 40, True)
    H.cut(bm, [H.cyl(pb + ew * w_ * mm - d_ * 8 * mm, d_, r_ * mm, 16 * mm, 16) for w_, r_ in ((31.2, 0.6), (35.8, 0.95), (41.0, 1.5)) for d_ in (eu, ev)]); out.append(q.done())
    lat("epc_spool", "UC1100351533", pb, ew, [(0, 26.5), (3.4, 26.5), (3.96, 27), (3.96, 30.2), (3.2, 30.2), (3.2, 32.2), (3.96, 32.2), (3.96, 36.4), (2.6, 36.6), (2.6, 41.2), (3.96, 41.4), (3.96, 48.4), (3.0, 49), (3.0, 50.0), (0, 50.0)], n=32, closed=False)
    spring("epc_spring6", "UC1100343651", q3(SB[0], SB[1], W_BAR + 0.05), ew, 2.6, 0.4, 5.3, 4)
    out.append(H.oring(coll, M, FIG, "UC1300049005", q3(SB[0], SB[1], BW - 1.2), ew, 8.0 * mm, 0.95 * mm))
    q, bm = part("solenoid_b", "UC1100676511", "hyd_zinc", 5200.0); r = 6.2; e = V((SBS[0], SBS[1])); Lf = e.length; e = e / Lf; nrm = V((-e.y, e.x)); pol = []
    for s in (1, -1):                                                                                             # фланец — ромб со скруглениями у винтов и серединой Ø35
        pol += [tuple(e * s * Lf + (e * s * math.cos(t) + nrm * s * math.sin(t)) * r) for t in np.linspace(-0.95, 0.95, 9)]; pol += [tuple((e * s * math.cos(t) + nrm * s * math.sin(t)) * 17.8) for t in np.linspace(1.05, 2.09, 9)]
    X.plate(bm, q3(SB[0], SB[1], BW + 0.05), eu, ev, ew, [(a * mm, b * mm) for a, b in pol], 3.2 * mm, [X.circ(0, 0, 8.3 * mm, 32)] + [X.circ(s * SBS[0] * mm, s * SBS[1] * mm, 2.75 * mm, 18) for s in (-1, 1)], r=0.0003)
    H.lathe(q.add("hyd_zinc", 5200.0), pb, ew, L([(9.0, BW + 3.3), (17.0, BW + 3.3), (17.0, BW + 57.5), (15.8, BW + 59.0), (11.6, BW + 59.0), (11.6, BW + 63.6), (11.0, BW + 64.2), (6.0, BW + 64.2), (6.0, BW + 45), (9.0, BW + 45)]), 48, True); out.append(q.done())
    lat("solenoid_b_tube", "UC1100676511", pb, ew, [(7.6, BW - 0.2), (8.2, BW - 0.2), (8.2, BW + 3.2), (8.8, BW + 3.4), (8.8, BW + 44.8), (0, BW + 44.8), (0, BW + 42.5), (7.6, BW + 42.5)], n=36, closed=False, sub=True)
    lat("solenoid_b_armature", "UC1100676511", pb, ew, [(0, 50.05), (1.9, 50.05), (1.9, BW + 7.8), (7.4, BW + 8), (7.4, BW + 40), (0, BW + 40)], n=32, closed=False, sub=True)
    lat("solenoid_b_pole", "UC1100676511", pb, ew, [(2.1, 50.2), (6.9, 50.2), (6.9, BW - 0.4), (7.5, BW - 0.2), (7.5, BW + 5.5), (2.1, BW + 5.5)], n=32, closed=True, sub=True)
    for s in (1, -1):
        shcs("UC1301514005", q3(SB[0] + s * SBS[0], SB[1] + s * SBS[1], BW + 3.3), ew, 5.0, 14.0, "bolt")
    # ------------------------------------------------ 5, 7, 8 обратный клапан; 17, 18, 8 фильтр
    p5 = q3(P8A[0], 0, P8A[1])
    q, bm = part("epc_plunger", "UC1100170884"); H.lathe(bm, p5, ev, L([(4.2, 28.0), (6.4, 28.0), (6.4, 44.0), (5.0, 45.0), (5.0, 48.0), (6.4, 48.6), (6.4, 50.4), (3.6, 53.0), (0, 53.0), (0, 47.0), (4.2, 46.0)]), 36, False); H.cut(bm, [H.cyl(p5 + ev * 46.4 * mm - eu * 7 * mm, eu, 0.7 * mm, 14 * mm, 14)]); out.append(q.done())
    spring("epc_spring7", "UC1100170903", p5 + ev * 14.1 * mm, ev, 3.3, 0.5, 31.5, 9)

    def plug8(p):
        q, bm = part("plug_assembly", "UC4100104435", "hyd_rexroth")
        H.lathe(bm, p, -ev, L([(0, -14.0), (4.4, -14.0), (7.9, -14.0), (7.9, -2.6), (7.2, -2.2), (7.2, -0.2), (11.5, -0.2), (11.5, 2.6), (10.9, 3.1), (0, 3.1)]), 40, False); H.cut(bm, [_hexcut(p + ev * 3.0 * mm, -ev, 8.0 * mm, 7.0 * mm)])
        H.thread(q.add("hyd_zinc"), p + ev * 13.8 * mm, -ev, 11.0 * mm, 18 * mm, 1.5 * mm, 7.91 * mm, n=40); H.torus(q.add("hyd_rubber", 1250.0), p + ev * 1.2 * mm, -ev, 8.35 * mm, 0.95 * mm, 40, 10); out.append(q.done())
    plug8(p5); p6 = q3(P8B[0], 0, P8B[1]); plug8(p6)
    _strainer(part, out, "element", "UCR971009471", p6 + ev * 26.4 * mm, ev, 5.4, 13.0)
    lat("epc_retainer", "UC1100437729", p6, ev, [(3.4, 14.3), (6.7, 14.3), (6.7, 25.7), (5.3, 26.0), (3.4, 26.0)], n=32, closed=True)
    # ------------------------------------------------ 19, 20 пробка порта P2
    pp = q3(P19[0], P19[1], BW - 0.8); q, bm = part("plug", "07040-11409", "hyd_zinc")
    H.lathe(bm, pp, ew, L([(0, -15.5), (6.15, -15.5), (6.15, -2.6), (5.8, -2.2), (5.8, 0.02), (11.4, 0.02), (11.4, 1.4), (0, 1.4)]), 36, False); H.thread(q.add("hyd_zinc"), pp - ew * 15.2 * mm, ew, 12.2 * mm, 14 * mm, 1.5 * mm, 6.16 * mm, n=40); H.hexa(q.add("hyd_zinc"), pp + ew * 1.4 * mm, ew, 0.022, 0.0065); out.append(q.done())
    out.append(H.oring(coll, M, FIG, "07002-21423", pp - ew * 1.35 * mm, ew, 7.0 * mm, 0.95 * mm))
    # ------------------------------------------------ 13, 12 сетки, 15 предохранительный клапан
    _strainer(part, out, "element", "UC1100651035", q3(91.0, *PP1), -eu, 7.8, 8.8)
    _strainer(part, out, "element", "UCR971019821", q3(44.4, *RV), eu, 7.8, 4.4)
    _relief(part, out, L, q3(0, *RV), eu, ev)
    _wh4(coll, M, part, out, sdf, lat, spring, shcs, L, q3, eu, ev, ew)
    _cables(coll, M, part, out, q3, eu, ev, ew)
    return out


def _ax(pr):
    """Профиль с двумя соседними точками на оси → начинается и кончается на оси (сплошной конец без осевой щели)."""
    n = len(pr)
    for i in range(n):
        if pr[i][0] < 1e-9 and pr[(i + 1) % n][0] < 1e-9:
            return pr[i + 1:] + pr[:i + 1]
    return pr


def _hexcut(p, a, S_, d):
    bm = bmesh.new(); H.hexa(bm, p, a, S_, d); return bm


def _strainer(part, out, tag, pn, p, a, R, h):
    """Сетчатый фильтр-напёрсток: обойма, конус из сетки, дно."""
    mm = 1e-3; q, bm = part(tag, pn, "hyd_steel"); r1 = R * 0.62
    H.lathe(bm, p, a, _ax([(x * mm, t * mm) for x, t in ((R - 2.2, 0), (R, 0), (R, 1.8), (R - 0.7, 1.8), (r1 + 0.35, h - 0.7), (r1 + 0.35, h), (0, h), (0, h - 0.6), (r1, h - 0.7), (R - 1.1, 1.6), (R - 2.2, 1.6))]), 36, False); out.append(q.done())


def _relief(part, out, L, p, eu, ev):
    """15 — предохранительный клапан: патрон с резьбой M24, тарелка с пружиной, шток с винтом настройки под колпачком (разрез 9JY04658)."""
    mm = 1e-3; pn = "UCJ2310A0716-0"
    q, bm = part("epc_relief", pn, "hyd_zinc")
    H.lathe(bm, p, eu, L([(7.6, -28.5), (13.0, -28.5), (13.0, -8.0), (12.2, -7.2), (12.2, -3.6), (13.0, -2.8), (13.0, -0.05), (10.2, -0.05), (10.2, 3.0), (10.4, 3.2), (10.4, 21.0), (8.8, 22.0), (8.8, 36.5), (9.9, 37.2), (9.9, 38.6), (8.4, 38.8), (8.4, 41.2), (9.9, 41.4), (9.9, 43.6), (4.0, 43.6), (4.0, 41.5), (7.0, 38.0), (7.0, -12.0), (7.6, -12.4)]), 44, True)
    H.cut(bm, [H.cyl(p + eu * 29 * mm - ev * 10 * mm, ev, 2.0 * mm, 20 * mm, 18), H.cyl(p + eu * 29 * mm - ev.cross(eu) * 10 * mm, ev.cross(eu), 2.0 * mm, 20 * mm, 18)]); H.thread(q.add("hyd_zinc"), p + eu * 4 * mm, eu, 16.0 * mm, 23.5 * mm, 1.5 * mm, 10.41 * mm, n=44)
    H.torus(q.add("hyd_rubber", 1250.0), p + eu * 40.0 * mm, eu, 9.15 * mm, 0.85 * mm, 40, 10); H.torus(q.add("hyd_rubber", 1250.0), p + eu * 1.4 * mm, eu, 10.75 * mm, 0.7 * mm, 40, 10); out.append(q.done())
    def sub(tag, prof, mat="hyd_steel", n=32, closed=False):
        q, bm = part(tag, pn, mat); H.lathe(bm, p, eu, L(prof), n, closed); out.append(q.done(sub=True))
    sub("epc_relief_poppet", [(0, 42.6), (2.2, 42.6), (4.6, 39.6), (6.6, 37.4), (6.6, 31.0), (4.6, 31.0), (4.6, 34.5), (0, 34.5)]); q, bm = part("epc_relief_spring", pn, "hyd_wire"); e, f = H.perp(eu)
    pts = [p + eu * (34.0 - 0.8 - (33.4) * min(1, max(0, (i / 18 - 0.8) / 7.0))) * mm + (e * math.cos(2 * math.pi * i / 18) + f * math.sin(2 * math.pi * i / 18)) * 3.7 * mm for i in range(18 * 9)]; H.solid(bm, pts, 0.75 * mm, 8); out.append(q.done(sub=True))
    sub("epc_relief_seat", [(0, -7.0), (6.8, -7.0), (6.8, -1.3), (2.4, -0.9), (2.4, 3.0), (0, 3.0)])
    q, bm = part("epc_relief_adjuster", pn, "hyd_zinc"); H.lathe(bm, p, eu, L([(0, -33.0), (3.4, -33.0), (3.4, -12.0), (4.4, -11.6), (4.4, -7.1), (0, -7.1)]), 28, False); X.FST.stud(q.add("hyd_zinc"), p - eu * 45.0 * mm, eu, 8 * mm, 12.2 * mm, conv=H._bl)
    H.lathe(q.add("hyd_zinc"), p, eu, L([(3.5, -28.4), (7.5, -28.4), (7.5, -16.0), (3.5, -16.0)]), 32, True); H.hexa(q.add("hyd_zinc"), p - eu * 34.5 * mm, eu, 13 * mm, 5.5 * mm, bore=4.05 * mm); out.append(q.done(sub=True))
    sub("epc_relief_cap", [(13.05, -26.0), (14.9, -26.0), (14.6, -52.0), (13.2, -57.5), (11.0, -59.0), (0, -59.0), (0, -57.0), (10.6, -57.0), (12.2, -55.0), (13.05, -50.0)], "hyd_orange", 40, False)


def _wh4(coll, M, part, out, sdf, lat, spring, shcs, L, q3, eu, ev, ew):
    """14 — распределитель 4/2 NG6 с соленоидом a: корпус, золотник, пружина, толкатель, якорь в трубке, катушка, гайка, пробка, 4 винта M5, 4 кольца."""
    mm = 1e-3; pn = "UCR901209140"; zc = BW + 24.0; xc = VC[0] + 1.1; p = q3(xc, VC[1], zc)
    q = H.Part(coll, M, "epc_valve14", pn, FIG); sdf(q, valve_fn, (xc - 35.5, VC[1] - 23, BW - 0.5), (xc + 35.5, VC[1] + 23, BW + 49), 0.55, "hyd_rexroth", 7200.0)
    X.plate(q.add("hyd_cast", 2700.0), q3(xc, VC[1], BW + 48.0), eu, ev, ew, X.rpoly([(-0.0300, -0.0105), (0.0300, -0.0105), (0.0300, 0.0105), (0.0170, 0.0105), (0.0170, 0.0185), (-0.0150, 0.0185), (-0.0150, 0.0105), (-0.0300, 0.0105)], 0.0012, 3), 0.0008, r=0.0); out.append(q.done(smooth=38.0))
    lat("epc_v14_spool", pn, p, eu, [(0, -26), (3.6, -26), (3.6, -24.6), (5.98, -24.2), (5.98, -13.4), (3.6, -13.0), (3.6, -7.0), (5.98, -6.6), (5.98, 6.6), (3.6, 7.0), (3.6, 13.0), (5.98, 13.4), (5.98, 24.2), (3.6, 24.6), (3.6, 26), (0, 26)], n=32, closed=False, sub=True)
    lat("epc_v14_seat", pn, p, eu, [(3.7, 25.6), (8.4, 25.6), (8.4, 27.2), (3.7, 27.2)], n=32, closed=True, sub=True); spring("epc_v14_spring", pn, p + eu * 27.25 * mm, eu, 5.6, 0.8, 10.9, 4, True)
    q, bm = part("epc_v14_plug", pn, "hyd_rexroth"); H.lathe(bm, p, eu, L([(6.6, 30.0), (8.95, 30.0), (8.95, 34.75), (11.0, 34.75), (11.0, 40.0), (0, 40.0), (0, 38.3), (6.6, 38.3)]), 36, False); H.hexa(q.add("hyd_rexroth"), p + eu * 40.0 * mm, eu, 19 * mm, 6.0 * mm); out.append(q.done(sub=True))
    # соленоид a: трубка с сердечником, якорь, толкатель, катушка-восьмигранник, гайка, кнопка ручного управления
    lat("epc_v14_pole", pn, p, eu, [(2.1, -26.2), (8.95, -26.2), (8.95, -34.6), (8.0, -34.9), (8.0, -44.0), (2.1, -44.0)], n=32, closed=True, sub=True); lat("epc_v14_pushrod", pn, p, eu, [(0, -26.1), (1.9, -26.1), (1.9, -46.9), (0, -46.9)], n=20, closed=False, sub=True)
    lat("epc_v14_armature", pn, p, eu, [(0, -47.0), (7.8, -47.0), (7.8, -76.0), (0, -76.0)], n=32, closed=False, sub=True)
    lat("epc_v14_tube", pn, p, eu, [(8.05, -36.0), (9.2, -36.0), (9.2, -92.0), (7.0, -93.0), (3.2, -93.0), (3.2, -84.0), (8.05, -84.0)], n=36, closed=True, sub=True); lat("epc_v14_button", pn, p, eu, [(0, -76.3), (2.9, -76.3), (2.9, -91.5), (2.3, -92.2), (0, -92.2)], "hyd_yellow", 24, False, True)
    q = H.Part(coll, M, "epc_v14_coil", pn, FIG); a8 = 22.2; c8 = 9.0; pol = [(-a8 + c8, -a8), (a8 - c8, -a8), (a8, -a8 + c8), (a8, a8 - c8), (a8 - c8, a8), (-a8 + c8, a8), (-a8, a8 - c8), (-a8, -a8 + c8)]
    X.plate(q.add("hyd_hose", 3600.0), p - eu * 34.8 * mm, ew, ev, -eu, X.rpoly([(a * mm, b * mm) for a, b in pol], 0.002, 3), 55.0 * mm, [X.circ(0, 0, 9.4 * mm, 36)], r=0.0015)
    H.hexa(q.add("hyd_hose", 1400.0), p - eu * 104.2 * mm, eu, 32 * mm, 14.2 * mm, bore=9.3 * mm)
    X.plate(q.add("hyd_hose", 1400.0), p - eu * 51.0 * mm - ev * 21.8 * mm, eu, ew, -ev, X.rpoly([(-0.0160, -0.0175), (0.0160, -0.0175), (0.0160, 0.0175), (-0.0160, 0.0175)], 0.003, 3), 11.0 * mm, r=0.001); H.lathe(q.add("hyd_hose", 1400.0), p - eu * 51.0 * mm, -ev, L([(0, 32.6), (11.6, 32.6), (11.6, 36.0), (6.5, 37.0), (6.5, 40.0), (0, 40.0)]), 28, False); out.append(q.done(sub=True))
    for c in VB:
        shcs(pn, q3(c[0], c[1], BW + 42.5), ew, 5.0, 54.0, "epc_v14_bolt", True)
    for c in (VP, VT, VA, VBp):
        q, bm = part("epc_v14_oring", pn, "hyd_rubber", 1250.0); H.torus(bm, q3(c[0], c[1], BW + 0.72), ew, 4.95 * mm, 0.72 * mm, 32, 10); out.append(q.done(sub=True))


def _cables(coll, M, part, out, q3, eu, ev, ew):
    """Выводы соленоидов: провода в оболочке Ø7 и разъёмы DT (3-контактный у соленоида a, 2-контактный у b) — рис. 400, вид мануала. Укладка — ОЦЕНКА:
    обе петли сведены к правому краю корпуса, их стягивает хомут поз. 4 рис. 401 (H3410-036014)."""
    mm = 1e-3
    def con(q, P, a, n, k):
        b = a.cross(n).normalized(); w = 0.0105 if k == 2 else 0.0125
        X.plate(q.add("hyd_hose", 1400.0), P, n, b, a, X.rpoly([(-w * 0.62, -w), (w * 0.62, -w), (w * 0.62, w), (-w * 0.62, w)], 0.0025, 3), 0.030, r=0.0008)
        X.plate(q.add("hyd_hose", 1400.0), P + a * 0.0300, n, b, a, X.rpoly([(-w * 0.52, -w * 0.88), (w * 0.52, -w * 0.88), (w * 0.52, w * 0.88), (-w * 0.52, w * 0.88)], 0.002, 3), 0.016, r=0.0006)
        X.plate(q.add("hyd_hose", 1400.0), P + a * 0.006 + n * w * 0.60, a, b, n, X.rpoly([(0, -0.0035), (0.026, -0.0035), (0.026, 0.0035), (0, 0.0035)], 0.001, 2), 0.0035, r=0.0004)
    xa = VC[0] + 1.1 - 51.0; ya = VC[1] - 40.0
    q = H.Part(coll, M, "epc_v14_cable", "UCR901209140", FIG); e = q3(xa, ya, BW + 24.0)
    pts = H.polyline([e - ev * 0.0001, e - ev * 0.042, e - ev * 0.060 + ew * 0.030 + eu * 0.030, e - ev * 0.066 + ew * 0.032 + eu * 0.080], 0.018, 8); H.solid(q.add("hyd_hose", 1700.0), pts, 0.0035, 16); d = (pts[-1] - pts[-2]).normalized(); con(q, pts[-1] - d * 0.002, d, ew, 3); out.append(q.done(sub=True))
    q = H.Part(coll, M, "solenoid_b_cable", "UC1100676511", FIG); e = q3(SB[0], SB[1], BW + 64.2)
    pts = H.polyline([e + ew * 0.0001, e + ew * 0.028, e + ew * 0.028 + eu * 0.046 - ev * 0.008, e - ew * 0.012 + eu * 0.050 - ev * 0.008], 0.014, 8); H.solid(q.add("hyd_hose", 1700.0), pts, 0.0035, 16); d = (pts[-1] - pts[-2]).normalized(); con(q, pts[-1] - d * 0.002, d, eu, 2); out.append(q.done(sub=True))
