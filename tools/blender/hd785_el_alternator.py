"""Komatsu HD785-7 — генератор 600-825-9332 (24 В, 90 А, бесщёточный, Nikko) с внутренними деталями A6010-002001B (рис. 123).

Исполнение: после модернизации (508796-) — та же конструкция, что 9331, плюс шпонка поз. 2. Масштаб рис. 123 — 1,13 пкс/мм (статор Ø190, подшипники
поз. 5 и 11). Местная система: s — вдоль вала, 0 — передняя плоскость передней крышки 7, шкив — в сторону −s; u — вверх к уху натяжителя.
Принцип: обмотка возбуждения 19 неподвижна (на задней крышке), когти ротора вращаются вокруг неё — щёток и колец нет.
Размеры — docs/measure/el_alternator.md; все размеры, кроме стандартных подшипников и резьб, — ОЦЕНКА по рисунку.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_sdf as SD  # noqa: E402
from hd785_el_lib import new, obj  # noqa: E402
from hd785_el_starter import MM, Fr, gear, pn_, tn  # noqa: E402
from hd785_ext_lib import circ, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G = "A6010-002001B"
NSL, NP = 36, 6                                                        # пазы статора; когтей на полюсную половину
RSO, RSI, RRO = 95.0, 73.0, 72.4                                       # статор: наружный и внутренний радиус; ротор (зазор 0,6 мм)
SS0, SS1 = 52.0, 92.0                                                  # пакет статора вдоль оси
EARU, EARF, EARR = 118.0, (-118.0, 0.0), (-118.0, 0.0)                 # ухо натяжителя (u), опорные лапы передней и задней крышек (u, v)
THB = [math.radians(a) for a in (45, 135, 225, 315)]                   # 4 стяжных болта 13 (М8×80)
RT, RB = 100.0, 99.0
R_AP, S_AP = 54.0, (-53.0, -30.5)                                    # шкив 14: Ø 108 (рис. 128: 57,7 пкс / 540), 2 ручья через 22,5 под ремень шириной 19 мм


def patch(bm, F, r0, r1, sa, n=8, m=6):
    """Тело между цилиндрами r0…r1: sa(k/n) → (s, θ0, θ1) — границы по длине (коготь, сектор)."""
    G_ = []
    for i in range(n + 1):
        s, t0, t1 = sa(i / n); G_.append([[bm.verts.new(_bl(F.p(s, r * math.cos(t0 + (t1 - t0) * j / m), r * math.sin(t0 + (t1 - t0) * j / m)))) for j in range(m + 1)] for r in ((r0(i / n) if callable(r0) else r0), r1)])
    for i in range(n):
        for j in range(m):
            A, B = G_[i], G_[i + 1]; bm.faces.new((A[1][j], A[1][j + 1], B[1][j + 1], B[1][j])); bm.faces.new((A[0][j + 1], A[0][j], B[0][j], B[0][j + 1]))
        for j, fl in ((0, 0), (m, 1)):
            f = (G_[i][0][j], G_[i][1][j], G_[i + 1][1][j], G_[i + 1][0][j]); bm.faces.new(f if not fl else f[::-1])
    for i, fl in ((0, 0), (n, 1)):
        for j in range(m):
            f = (G_[i][0][j], G_[i][0][j + 1], G_[i][1][j + 1], G_[i][1][j]); bm.faces.new(f if not fl else f[::-1])


def ring_ears(rc, ears, re, n=180):
    """Контур: круг rc с ушами [(u, v)] радиуса re — выпуклая оболочка по каждому уху."""
    P = [(rc * math.cos(2 * math.pi * k / n), rc * math.sin(2 * math.pi * k / n)) for k in range(n)]
    pts = P + [(u + re * math.cos(2 * math.pi * k / 24), v + re * math.sin(2 * math.pi * k / 24)) for u, v in ears for k in range(24)]; pts = sorted(set((round(a, 4), round(b, 4)) for a, b in pts)); H = []
    for seq in (pts, pts[::-1]):
        h = []
        for q in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(q)
        H += h[:-1]
    return H


def build_unit(coll, M, F):
    out = []; A = F.a
    def add(tag, pn, bm, mat, rho=X.STEEL, **kw):
        o = obj(coll, M, tag, pn, G, bm, mat, rho, **kw); out.append(o); return o
    ROT = []
    # ---------------------------------------------------------------- ротор 1: вал, передняя когтевая половина с задним кольцом (через немагнитное), постоянный зазор под катушку
    bm = new(); tn(bm, F, 0, 0, [(0, -65.2), (12.5, -64.8), (12.5, -17.0), (15.0, -16.8), (15.0, 36.0), (17.5, 36.2), (17.5, 60.0), (16.0, 61.0), (16.0, 96.0), (12.5, 97.0), (12.5, 128.0), (11.5, 128.5), (11.5, 146.0), (0, 146.0)], 40)
    cu = new(); q = F.p(-40.0, 12.5, 0) - F.u * 0.0032; X.plate(cu, F.p(-40.0, 9.3) - F.v * 0.0020, F.a, F.v, F.u, X.stadium(0.0, 0.0020, 0.0160, 0.0040), 0.0060, r=0.0); X.boolean(bm, cu)
    for k in range(3):                                                   # резьба М20 конца вала под гайку 17
        pass
    ROT.append(add("alt_rotor_shaft", "KD0-35100-0311", bm, "el_steel")); bm = new(); FST.stud(bm, F.p(-89.0), A, 0.0200, 0.0236, conv=_bl); ROT.append(add("alt_rotor_shaft_thread", "KD0-35100-0311", bm, "el_steel"))
    bm = new(); tn(bm, F, 42.0, 0, [(17.6, 0), (62.0, 0), (62.0, 9.0), (34.0, 9.2), (34.0, 13.6), (17.6, 13.6)], 56)                             # диск передней половины
    pa = 2 * math.pi / NP
    for i in range(NP):                                                  # 6 когтей назад: корень широкий, конец узкий, снизу скос
        c = pa * i; patch(bm, F, lambda f: 60.5 + 4.6 * f, RRO, lambda f, c=c: (42.0 + 52.0 * f, c - pa * (0.33 - 0.16 * f), c + pa * (0.33 - 0.16 * f)))
    ROT.append(add("alt_rotor_claw_front", "KD0-35100-0311", bm, "el_lam")); bm = new()
    tn(bm, F, 89.6, 0, [(63.9, 0), (RRO, 0), (RRO, 9.0), (63.9, 9.0)] if False else [(65.6, 5.0), (RRO, 5.0), (RRO, 12.5), (65.6, 12.5)], 72)
    for i in range(NP):
        c = pa * (i + 0.5); patch(bm, F, lambda f: 60.5 + 4.6 * f, RRO, lambda f, c=c: (102.0 - 52.0 * f, c - pa * (0.33 - 0.16 * f), c + pa * (0.33 - 0.16 * f)))
    ROT.append(add("alt_rotor_claw_rear", "KD0-35100-0311", bm, "el_lam")); bm = new()
    tn(bm, F, 70.0, 0, [(61.9, 0), (65.0, 0), (65.0, 4.0), (61.9, 4.0)] if False else [(57.8, 0), (60.2, 0), (60.2, 5.0), (57.8, 5.0)], 64); ROT.append(add("alt_rotor_nonmagnetic_ring", "KD0-35100-0311", bm, "el_zincw", 7900.0)); bm = new()
    X.plate(bm, F.p(-40.0, 9.4), F.a, F.v, F.u, X.stadium(0.0, 0.0, 0.0158, 0.00396), 0.0058, r=0.0003); ROT.append(add("alt_key", "KD1-0416-04160", bm, "el_steel"))
    for tg, pn, s0, prof in (("alt_collar", "KD1-33923-0890", -16.6, [(15.1, 0), (22.0, 0), (22.5, 0.5), (22.5, 21.5), (15.1, 21.8)]), ("alt_collar_rear", "KD1-35923-0030", 24.8, [(15.1, 0), (22.0, 0), (22.0, 11.0), (15.1, 11.0)])):
        bm = new(); tn(bm, F, s0, 0, prof, 40); ROT.append(add(tg, pn, bm, "el_steel"))
    # ---------------------------------------------------------------- подшипники 11 (6306), 5 (6305)
    b11 = E.bearing(coll, M, G, "KD0-09201-1570", F.p(5.5), A, 0.030, 0.072, 0.019, 8, "alt_bearing_front", True); b5 = E.bearing(coll, M, G, "KD0-09201-0770", F.p(110.0), A, 0.025, 0.062, 0.017, 7, "alt_bearing_rear", True); out.extend(b11 + b5)
    # ---------------------------------------------------------------- передняя крышка 7: ступица, 8 спиц, обод, ухо натяжителя сверху и лапа снизу, 4 проушины болтов
    bm = new(); ears = [(EARU, 0.0), EARF]; ct = X.clean(ring_ears(99.0, ears, 15.0), 0.02); tc = [(RT * math.cos(a), RT * math.sin(a)) for a in THB]
    tn(bm, F, 0, 0, [(27.0, 0.0), (45.0, 0.0), (46.5, 1.5), (46.5, 7.0), (39.8, 9.0), (39.8, 27.0), (36.1, 27.0), (36.1, 4.8), (27.0, 4.8)], 56)
    win = [rpoly([(48.0 * math.cos(a - 0.26), 48.0 * math.sin(a - 0.26)), (82.0 * math.cos(a - 0.31), 82.0 * math.sin(a - 0.31)), (86.0 * math.cos(a), 86.0 * math.sin(a)), (82.0 * math.cos(a + 0.31), 82.0 * math.sin(a + 0.31)), (48.0 * math.cos(a + 0.26), 48.0 * math.sin(a + 0.26))], 4.0, 3) for a in [math.pi / 4 * k + math.pi / 8 for k in range(8)]]
    pn_(bm, F, 0.5, ct, 7.0, [circ(0, 0, 45.8, 56)] + win + [circ(EARU, 0, 5.3, 20), circ(*EARF, 6.4, 20)], r=1.2)
    for a, b in ears:                                                    # утолщённые бобышки ушей
        pn_(bm, F, 7.3, circ(a, b, 15.0, 32), 12.0, [circ(a, b, 5.3 if a > 0 else 6.4, 20)], r=1.2)
    tn(bm, F, 7.3, 0, [(90.5, 0), (99.0, 0), (99.0, 40.0), (96.5, 44.5), (95.2, 44.5), (95.2, 49.0), (92.0, 49.0) if False else (95.2, 46.0), (90.5, 44.6)], 72)
    for a in THB:
        e = (RT + 6.0); pn_(bm, F, 18.0, [(e * math.cos(a) + r * math.cos(t), e * math.sin(a) + r * math.sin(t)) for r, t in [(10.0, 2 * math.pi * k / 24) for k in range(24)]], 32.0, [circ(e * math.cos(a), e * math.sin(a), 4.3, 16)], r=1.0)
    for k in range(5):                                                   # приливы под винты держателя 8
        t = 2 * math.pi * k / 5 + 0.3; tn(bm, F, 10.0, 43.0 * math.cos(t), [(2.65, 0), (5.2, 0), (5.2, 17.0), (2.65, 17.0)], 14, 43.0 * math.sin(t))
    add("alt_front_bracket", "KD0-35300-0202", bm, "el_alu", 2700.0)
    # держатели и сальники подшипника: 12, 9 — спереди; 10, 9, 8 — сзади
    bm = new(); tn(bm, F, 4.9, 0, [(23.2, 0), (35.9, 0), (35.9, 0.5), (23.2, 0.5)], 48); add("alt_retainer_front", "KD1-33926-0790", bm, "el_zincw"); bm = new()
    tn(bm, F, 0.3, 0, [(22.7, 0), (26.8, 0), (26.8, 4.2), (22.7, 4.2)], 48); add("alt_packing", "KD0-35951-0080", bm, "el_foam", 300.0)
    st5 = [(43.0 * math.cos(2 * math.pi * k / 5 + 0.3), 43.0 * math.sin(2 * math.pi * k / 5 + 0.3)) for k in range(5)]; q5 = lambda ro: X.clean([p for k in range(5) for p in [((43.0 + 6.0 * math.cos(b)) * math.cos(2 * math.pi * k / 5 + 0.3) - 6.0 * math.sin(b) * math.sin(2 * math.pi * k / 5 + 0.3), (43.0 + 6.0 * math.cos(b)) * math.sin(2 * math.pi * k / 5 + 0.3) + 6.0 * math.sin(b) * math.cos(2 * math.pi * k / 5 + 0.3)) for b in [-1.35 + 2.7 * j / 8 for j in range(9)]] + [(ro * math.cos(2 * math.pi * (k + 0.5) / 5 + 0.3 + d), ro * math.sin(2 * math.pi * (k + 0.5) / 5 + 0.3 + d)) for d in (-0.25, 0.0, 0.25)]], 0.05)
    bm = new(); pn_(bm, F, 27.2, q5(39.0), 1.4, [circ(0, 0, 25.0, 40)] + [circ(a, b, 2.8, 12) for a, b in st5], r=0.2); add("alt_retainer_inner", "KD1-33926-0660", bm, "el_zincw"); bm = new()
    tn(bm, F, 28.8, 0, [(22.2, 0), (29.5, 0), (29.5, 3.6), (22.2, 3.6)], 48); add("alt_packing", "KD0-35951-0080", bm, "el_foam", 300.0); bm = new()
    pn_(bm, F, 28.8, q5(39.0), 1.5, [circ(0, 0, 29.8, 44)] + [circ(a, b, 2.8, 12) for a, b in st5], r=0.2); tn(bm, F, 28.8, 0, [(29.7, 0), (31.2, 0), (31.2, 5.0), (24.0, 5.0), (24.0, 3.8), (29.7, 3.8)], 48); add("alt_retainer_rear", "KD0-35926-0080", bm, "el_zincw")
    for a, b in st5:
        bm = new(); E.pan(bm, F.p(30.4, a, b), A, 0.005, 0.0140); add("alt_retainer_screw", "KD0-35926-0080", bm, "zinc")
    # ---------------------------------------------------------------- статор 6: пакет 36 пазов, 18 катушек, 3 вывода
    P = []; tp = 2 * math.pi / NSL
    for i in range(NSL):
        c = tp * i
        for r, f in ((RSI, -0.38), (RSI, 0.0), (RSI, 0.38), (RSI + 1.6, 0.30), (RSI + 2.4, 0.22), (87.0, 0.24)):
            P.append((r, c + tp * f))
        P += [(87.0, c + tp * (1 - 0.24)), (RSI + 2.4, c + tp * (1 - 0.22)), (RSI + 1.6, c + tp * (1 - 0.30))]
    slot = X.clean([(r * math.cos(t), r * math.sin(t)) for r, t in P], 0.02); bm = new(); nl = 16
    for k in range(nl):
        pn_(bm, F, SS0 + (SS1 - SS0) / nl * k, circ(0, 0, RSO, 96), (SS1 - SS0) / nl - 0.12, [slot], r=0.10, n=1)
    add("alt_stator_core", "KD0-35200-0320", bm, "el_lam", 7600.0); bm = new()
    for i in range(NSL // 2):                                            # катушка в соседних пазах: 3 витка, лобовые части отогнуты наружу
        c1, c2 = tp * (2 * i + 0.5), tp * (2 * i + 1.5); mid = (c1 + c2) / 2
        for k in range(3):
            r = 77.6 + 3.3 * k; g = lambda t, rr, s: F.p(s, rr * math.cos(t), rr * math.sin(t)); w = 1.0 + 0.10 * k; b_ = 7.0 + 3.2 * k; o_ = 3.0 + 1.0 * k
            loop = [g(mid, r + o_, SS0 - b_), g(c1, r + o_ * 0.5, SS0 - b_ * 0.72), g(c1, r, SS0 - 0.5), g(c1, r, SS1 + 0.5), g(c1, r + o_ * 0.5, SS1 + b_ * 0.72), g(mid, r + o_, SS1 + b_), g(c2, r + o_ * 0.5, SS1 + b_ * 0.72), g(c2, r, SS1 + 0.5), g(c2, r, SS0 - 0.5), g(c2, r + o_ * 0.5, SS0 - b_ * 0.72), g(mid + 0.002, r + o_, SS0 - b_ - 0.2)]
            E.sweep(bm, E.fillet(loop, 0.005, 3), 0.00155, 0.0, 6)
    add("alt_stator_winding", "KD0-35200-0320", bm, "el_enamel", 8900.0); bm = new(); LD = []
    for k in range(3):
        t = math.radians((200, 250, 160)[k]); a = F.p(SS1 + 12.0, 84.0 * math.cos(t), 84.0 * math.sin(t)); b = F.p(133.8, 79.0 * math.cos(t), 79.0 * math.sin(t)); E.sweep(bm, E.spline([a, (a + b) / 2 + F.d(math.cos(t), math.sin(t)) * 0.003, b], A, A, 6), 0.0016, 0.0, 8); LD.append((t, b))
    add("alt_stator_lead", "KD0-35200-0320", bm, "el_copper", 8900.0)
    # ---------------------------------------------------------------- катушка возбуждения 19 на сердечнике задней крышки
    bm = new(); tn(bm, F, 58.6, 0, [(35.5, 0), (56.8, 0), (56.8, 1.6), (37.0, 1.8), (37.0, 38.0), (56.8, 38.2), (56.8, 39.8), (35.5, 39.8)], 56); add("alt_field_bobbin", "KD0-35120-0250", bm, "el_blk", 1400.0); bm = new()
    tn(bm, F, 60.5, 0, [(37.2, 0)] + [(55.0 + (1.0 if k % 2 else 0.0), 0.4 + 1.76 * k) for k in range(21)] + [(37.2, 36.0)], 56); add("alt_field_winding", "KD0-35120-0250", bm, "el_enamel", E.COPPER); bm = new()
    tn(bm, F, 57.6, 0, [(18.6, 0), (35.3, 0), (35.3, 41.0), (52.0, 41.2), (57.0, 42.0), (57.0, 49.0), (31.2, 49.0), (31.2, 47.5), (18.6, 47.0)], 56)
    cu = new()
    for a, b in S39:
        E.cyl(cu, F.p(96.0, a, b), F.a, 0.00285, 0.0140, 14)
    X.boolean(bm, cu); add("alt_field_core", "KD0-35120-0250", bm, "el_lam"); bm = new(); LF = []
    for d in (-0.10, 0.10):
        t = math.radians(60) + d; a = F.p(98.6, 50.0 * math.cos(t), 50.0 * math.sin(t)); b = F.p(141.6, 57.0 * math.cos(t), 57.0 * math.sin(t)); E.sweep(bm, E.spline([F.p(107.2, 58.6 * math.cos(t), 58.6 * math.sin(t)), F.p(125.0, 60.0 * math.cos(t), 60.0 * math.sin(t)), b], A, A, 6), 0.0010, 0.0, 6)
    add("alt_field_lead", "KD0-35120-0250", bm, "el_red", 5000.0)
    # ---------------------------------------------------------------- задняя крышка 20
    bm = new(); ctr = X.clean(ring_ears(98.5, [EARR], 18.0), 0.02)
    tn(bm, F, 0, 0, [(90.5, 99.6), (95.2, 98.0), (95.2, 92.6), (97.5, 92.6), (98.5, 94.0), (98.5, 158.0), (96.0, 163.0), (90.5, 163.0)], 72); cu = new()
    for a, b in ((0.0050, 0.0050), (0.0290, 0.0430)):                           # резьба М5 под винты 44
        E.cyl(cu, F.p(102.0, 85.0, -24.0) + F.a * a + F.v * b, F.u, 0.00240, 0.0300, 14)
    X.boolean(bm, cu)
    vent = [rpoly([(50.5 * math.cos(a - w), 50.5 * math.sin(a - w)), (78.0 * math.cos(a - w), 78.0 * math.sin(a - w)), (78.0 * math.cos(a + w), 78.0 * math.sin(a + w)), (50.5 * math.cos(a + w), 50.5 * math.sin(a + w))], 2.5, 3) for a, w in [(math.radians(d), w) for d, w in ((101, 0.14), (137.5, 0.11), (167, 0.12), (197, 0.12), (227.5, 0.11), (261, 0.14))]]
    TB_, TR_ = (15.7, -68.2), (47.7, -51.2)                              # выводы: B (болт 30, М10), R (болт 27, М6); E — болт 42 на стенке крышки
    pn_(bm, F, 157.0, circ(0, 0, 91.5, 72), 6.0, vent + [circ(*TB_, 9.2, 24), circ(*TR_, 5.6, 20)] + [circ(a, b, 3.3, 12) for a, b in REC] + [circ(a, b, 5.8, 20) for a, b in S39] + [circ(a, b, 2.3, 12) for a, b in RGS], r=0.8)
    cb, cu = new(), new(); tn(cb, F, 0, 0, [(31.05, 106.8), (57.2, 106.8), (57.2, 113.0), (40.0, 114.0), (40.0, 157.2), (34.5, 157.2), (34.5, 128.4), (31.05, 128.2)], 56)
    for a, b in S39:                                                     # колодцы винтов 39: винт М6 × 45 тянет сердечник обмотки 19 к крышке
        E.cyl(cu, F.p(105.0, a, b), F.a, 0.0033, 0.0400, 16); E.cyl(cu, F.p(142.0, a, b), F.a, 0.0058, 0.0180, 20)
    X.boolean(cb, cu); E.join(bm, cb)
    for a, b in S39:
        tn(bm, F, 0, a, [(3.3, 112.6), (8.2, 112.6), (8.2, 157.2), (5.8, 157.2), (5.8, 142.0), (3.3, 142.0)], 24, b)
    pn_(bm, F, 134.0, ctr, 12.0, [circ(0, 0, 90.8, 72), circ(*EARR, 6.4, 20), circ(*GND42, 2.75, 14)], r=1.2); pn_(bm, F, 145.8, circ(*EARR, 18.0, 32), 12.0, [circ(*EARR, 6.4, 20)], r=1.2)
    for a in THB:
        e = RT + 6.0; tn(bm, F, 94.0, e * math.cos(a), [(4.0, 0), (9.5, 0), (9.5, 26.0), (4.0, 26.0)], 22, e * math.sin(a))
    for d in (20, 345, 328):                                             # наружные рёбра стенки
        t = math.radians(d); ex, ey = F.d(math.cos(t), math.sin(t)), F.d(-math.sin(t), math.cos(t)); X.plate(bm, F.p(162.8) + ex * 0.0200 - ey * 0.0015, ex, A, ey, [(0.0, 0.0), (0.0680, 0.0), (0.0680, 0.0020), (0.0, 0.0034)], 0.0030, r=0.0004)
    add("alt_rear_bracket", "KD0-35710-0890", bm, "el_alu", 2700.0)
    # ---------------------------------------------------------------- выпрямитель 21: два радиатора-подковы, 6 диодов, 3 диода возбуждения, шпильки
    hs = lambda r0, r1: [(r1 * math.cos(t), r1 * math.sin(t)) for t in [math.radians(90 + 208 * k / 40) for k in range(41)]] + [(r0 * math.cos(t), r0 * math.sin(t)) for t in [math.radians(90 + 208 * k / 40) for k in range(40, -1, -1)]]
    DP, DN = [math.radians(a) for a in (110, 170, 230)], [math.radians(a) for a in (135, 195, 255)]
    for tg, s0, own, oth in (("alt_heatsink_pos", 148.5, DP, DN), ("alt_heatsink_neg", 139.5, DN, DP)):
        bm = new(); pn_(bm, F, s0, hs(50.5, 84.0), 3.2, [circ(67.0 * math.cos(t), 67.0 * math.sin(t), 6.3, 22) for t in own] + [circ(67.0 * math.cos(t), 67.0 * math.sin(t), 7.6, 18) for t in oth] + [circ(a, b, 4.6 if tg.endswith("pos") else 3.2, 14) for a, b in REC] + ([circ(*TB_, 5.2, 18)] if tg.endswith("pos") else [circ(*TB_, 9.0, 18)]), r=0.4)
        for t in [math.radians(94 + 11 * k) for k in range(19) if abs(94 + 11 * k - 283) > 9]:         # рёбра радиатора
            ex, ey = F.d(math.cos(t), math.sin(t)), F.d(-math.sin(t), math.cos(t)); X.plate(bm, F.p(s0 + (3.0 if tg.endswith("pos") else -3.6)) + ex * 0.0770 - ey * 0.0008, ex, A, ey, rect(0.0, 0.0, 0.0065, 0.0038), 0.0016, r=0.0)
        add(tg, "KD0-35730-1200", bm, "el_alu", 2700.0); bm = new()
        for t in own:                                                    # запрессованные диоды: стакан, изолятор, вывод к шпильке фазы
            u_, v_ = 67.0 * math.cos(t), 67.0 * math.sin(t); tn(bm, F, s0 - 0.8, u_, [(0, 0), (6.2, 0), (6.2, 5.0), (4.4, 5.6), (3.2, 8.6), (0, 8.6)] if not tg.endswith("pos") else [(0, 0), (3.2, 0), (4.4, -0.0 + 0.4), (6.2, 0.6), (6.2, 5.4), (0, 5.4)], 20, v_)
        add("alt_diode_%s" % tg[-3:], "KD0-35730-1200", bm, "el_steel"); 
    bm = new(); pn_(bm, F, 134.2, [(r * math.cos(t), r * math.sin(t)) for r, t in [(84.0, math.radians(92 + 204 * k / 40)) for k in range(41)] + [(74.0, math.radians(92 + 204 * k / 40)) for k in range(40, -1, -1)]], 1.6, [circ(a, b, 5.0 if i in (0, 3) else 3.2, 14) for i, (a, b) in enumerate(REC)], r=0.2); add("alt_rectifier_board", "KD0-35730-1200", bm, "el_enamel", 1900.0); bm = new()
    for a, b in REC:                                                     # стойки: изоляторы 26, болты с гайками 25
        tn(bm, F, 143.0, a, [(3.3, 0), (6.5, 0), (6.5, 5.3), (4.4, 5.4), (4.4, 8.9), (6.5, 9.0), (6.5, 13.8), (3.3, 13.8)], 18, b)
    add("alt_rectifier_insulator", "KD0-35730-1200", bm, "el_red", 1500.0)
    for a, b in (REC[0], REC[3]):
        bm = new(); tn(bm, F, 0, a, [(3.15, 132.5), (7.2, 132.5), (7.2, 134.0), (4.9, 134.1), (4.9, 135.8), (3.15, 135.8)], 20, b); add("alt_bushing28", "KD1-33943-0450", bm, "el_red", 1500.0)
    for i, (a, b) in enumerate(REC):
        bm = new(); FST.bolt(bm, F.p(132.4 if i in (0, 3) else 134.0, a, b), -A, 0.006, 0.0376 if i in (0, 3) else 0.0360, conv=_bl); add("alt_rectifier_bolt", "KD0-35730-1200", bm, "zinc"); bm = new(); FST.nut(bm, F.p(163.2, a, b), A, 0.006, 0.0050, conv=_bl); add("alt_nut25", "KD0-33902-0080", bm, "zinc")
    # вывод B: болт 30, шина 22, втулки 29, 32, гайки 33 и 36, шайбы 34, 35
    bm = new(); FST.bolt(bm, F.p(148.3, *TB_), -A, 0.010, 0.0500, conv=_bl); add("alt_terminal_B", "KD0-09001-5280", bm, "el_brass", 8500.0); bm = new()
    pn_(bm, F, 151.8, rpoly([(TB_[0] - 9, TB_[1] - 9), (TB_[0] + 9, TB_[1] - 9), (TB_[0] + 9, TB_[1] + 9), (TB_[0] - 9, TB_[1] + 9)], 3, 3), 1.6, [circ(*TB_, 5.2, 18)], r=0.2); add("alt_bar", "KD0-35784-0224", bm, "el_copper", 8900.0); bm = new()
    tn(bm, F, 153.5, TB_[0], [(5.2, 0), (8.9, 0), (8.9, 9.4), (5.2, 9.4)], 24, TB_[1]); add("alt_bushing29", "KD0-09103-0451", bm, "el_red", 1500.0); bm = new()
    tn(bm, F, 163.1, TB_[0], [(5.2, 0), (12.0, 0), (12.0, 5.0), (8.5, 6.0), (5.2, 6.0)], 26, TB_[1]); add("alt_bushing32", "KD0-35943-0100", bm, "el_red", 1500.0); bm = new()
    FST.ring_washer(bm, F.p(169.2, *TB_), A, 0.0053, 0.0100, 0.0018, conv=_bl); add("alt_washer34", "KD1-0331-08020", bm, "zinc"); bm = new(); FST.ring_washer(bm, F.p(171.1, *TB_), A, 0.0052, 0.0090, 0.0022, conv=_bl); add("alt_spring_washer35", "KD1-0335-08002", bm, "zinc"); bm = new(); FST.nut(bm, F.p(173.4, *TB_), A, 0.010, 0.0080, conv=_bl); add("alt_nut33", "KD0-33902-0100", bm, "el_brass", 8500.0)
    bm = new(); FST.ring_washer(bm, F.p(181.5 + LUG, *TB_), A, 0.0053, 0.0100, 0.0018, conv=_bl); add("alt_washer34", "KD1-0331-08020", bm, "zinc"); bm = new(); FST.ring_washer(bm, F.p(183.4 + LUG, *TB_), A, 0.0052, 0.0090, 0.0022, conv=_bl); add("alt_spring_washer35", "KD1-0335-08002", bm, "zinc")
    bm = new(); FST.nut(bm, F.p(185.7 + LUG, *TB_), A, 0.010, 0.0080, conv=_bl); add("alt_nut36", "KD0-0291-08010", bm, "el_brass", 8500.0)
    # вывод R: болт 27 с изолятором 26, втулкой 23, гайкой 24
    bm = new(); FST.bolt(bm, F.p(152.2, *TR_), -A, 0.006, 0.0300, conv=_bl); add("alt_terminal_R", "KD0-33901-0630", bm, "el_brass", 8500.0); bm = new(); tn(bm, F, 152.4, TR_[0], [(3.2, 0), (7.0, 0), (7.0, 4.4), (5.4, 4.5), (5.4, 10.5), (3.2, 10.5)], 20, TR_[1]); add("alt_bushing26", "KD1-33943-0870", bm, "el_red", 1500.0); bm = new()
    tn(bm, F, 163.1, TR_[0], [(3.2, 0), (7.5, 0), (7.5, 3.0), (3.2, 3.0)], 20, TR_[1]); add("alt_bushing23", "KD0-35943-0211", bm, "el_red", 1500.0); bm = new(); FST.nut(bm, F.p(166.3, *TR_), A, 0.006, 0.0050, conv=_bl); add("alt_nut24", "KD0-33902-0090", bm, "zinc")
    # регулятор 38 на внутренней стороне стенки (4 винта 39), кронштейн конденсатора 31, крышка 43 с винтами 44, болт «массы» 42
    bm = new(); pn_(bm, F, 142.0, rpoly([(RG[0] - 17, RG[1] - 17), (RG[0] + 17, RG[1] - 17), (RG[0] + 17, RG[1] + 17), (RG[0] - 17, RG[1] + 17)], 4, 3), 11.0, [circ(a, b, 4.2, 12) for a, b in RGS], r=1.0); add("alt_regulator", "KD7-35719-0183", bm, "el_blk", 1800.0); bm = new()
    pn_(bm, F, 153.2, rpoly([(RG[0] - 19, RG[1] - 18), (RG[0] + 19, RG[1] - 18), (RG[0] + 19, RG[1] + 18), (RG[0] - 19, RG[1] + 18)], 4, 3), 1.5, [circ(a, b, 2.1, 12) for a, b in RGS], r=0.3)
    for d in (-6.0, 0.0, 6.0):
        X.plate(bm, F.p(142.1, RG[0] - 15.0, RG[1] + d - 1.6), -F.u, F.v, -A, rect(0.0, 0.0, 0.0100, 0.0032), 0.0008, r=0.0)
    for a, b in RGS:
        FST.bolt(bm, F.p(153.0, a, b), -A, 0.004, 0.0170, conv=_bl)
    add("alt_regulator_plate", "KD7-35719-0183", bm, "el_alu", 2700.0)
    for a, b in RGS:
        bm = new(); tn(bm, F, 154.8, a, [(2.3, 0), (4.5, 0), (4.5, 2.1), (2.3, 2.1)], 18, b); add("alt_collar37", "KD0-35923-0120", bm, "zinc"); bm = new(); FST.nut(bm, F.p(163.1, a, b), A, 0.004, 0.0040, conv=_bl); add("alt_nut25", "KD0-33902-0080", bm, "zinc")
    for a, b in S39:
        bm = new(); FST.ring_washer(bm, F.p(142.1, a, b), A, 0.0032, 0.0055, 0.0012, conv=_bl); add("alt_washer40", "KD1-0330-06012", bm, "zinc"); bm = new(); FST.ring_washer(bm, F.p(143.4, a, b), A, 0.0031, 0.0053, 0.0015, conv=_bl); add("alt_spring_washer41", "KD1-0335-06002", bm, "zinc")
        bm = new(); E.pan(bm, F.p(145.0, a, b), A, 0.006, 0.0450); add("alt_screw39", "KD1-0020-06452", bm, "zinc")
    C_ = (61.6, -28.7); bm = new(); pn_(bm, F, 146.0, rpoly([(C_[0] - 9, C_[1] - 13), (C_[0] + 9, C_[1] - 13), (C_[0] + 9, C_[1] + 13), (C_[0] - 9, C_[1] + 13)], 3, 3), 10.8, r=0.8); add("alt_condenser", "KD0-09170-1860", bm, "el_zincw", 2000.0)
    bm = new(); FST.ring_washer(bm, F.p(146.1 + LUGE, *GND42), A, 0.0032, 0.0060, 0.0012, conv=_bl); add("alt_washer40", "KD1-0330-06012", bm, "zinc"); bm = new(); FST.ring_washer(bm, F.p(147.4 + LUGE, *GND42), A, 0.0031, 0.0056, 0.0015, conv=_bl); add("alt_spring_washer41", "KD1-0335-06002", bm, "zinc"); bm = new(); FST.bolt(bm, F.p(149.0 + LUGE, *GND42), A, 0.006, 0.0140, conv=_bl); add("alt_ground_bolt", "KD0-0080-06142", bm, "zinc")
    bm = new(); ex = F.u; X.plate(bm, F.p(102.0, 99.0, -24.0), F.a, F.v, F.u, rpoly(rect(0.0, 0.0, 0.0340, 0.0480), 0.003, 3), 0.0012, [circ(0.0050, 0.0050, 0.0028, 12), circ(0.0290, 0.0430, 0.0028, 12)], r=0.0002)
    add("alt_cover43", "KD0-35761-0190", bm, "el_zincw")
    for a, b in ((0.0050, 0.0050), (0.0290, 0.0430)):
        q = F.p(102.0, 100.3, -24.0) + F.a * a + F.v * b; bm = new(); E.pan(bm, q, F.u, 0.005, 0.0120); add("alt_screw44", "KD0-0055-05122", bm, "zinc")
    # ---------------------------------------------------------------- стяжные болты 13, вентилятор 15, шкив 14, шайбы 18, 16, гайка 17
    for a in THB:
        e = RT + 6.0; bm = new(); FST.bolt(bm, F.p(17.9, e * math.cos(a), e * math.sin(a)), -A, 0.008, 0.0800, conv=_bl); add("alt_through_bolt", "KD0-0083-08802", bm, "zinc")
    bm = new(); nb = 11; pn_(bm, F, -18.6, circ(0, 0, 62.0, 66), 1.8, [circ(0, 0, 12.6, 28)] + [rpoly([(26.0 * math.cos(a - 0.10), 26.0 * math.sin(a - 0.10)), (46.0 * math.cos(a - 0.07), 46.0 * math.sin(a - 0.07)), (46.0 * math.cos(a + 0.07), 46.0 * math.sin(a + 0.07)), (26.0 * math.cos(a + 0.10), 26.0 * math.sin(a + 0.10))], 1.5, 2) for a in [2 * math.pi * (k + 0.5) / nb for k in range(nb)]], r=0.2)
    for k in range(nb):                                                  # лопасти: язык диска и отогнутая назад лопатка
        a = 2 * math.pi * k / nb; pn_(bm, F, -18.6, [(60.5 * math.cos(a - 0.16), 60.5 * math.sin(a - 0.16)), (82.0 * math.cos(a - 0.10), 82.0 * math.sin(a - 0.10)), (82.0 * math.cos(a + 0.13), 82.0 * math.sin(a + 0.13)), (60.5 * math.cos(a + 0.16), 60.5 * math.sin(a + 0.16))], 1.8, r=0.2)
        p0, p1 = F.p(-17.0, 61.0 * math.cos(a + 0.155), 61.0 * math.sin(a + 0.155)), F.p(-17.0, 81.8 * math.cos(a + 0.128), 81.8 * math.sin(a + 0.128)); ex = (p1 - p0).normalized(); X.plate(bm, p0, ex, A, ex.cross(A), rpoly(rect(0.0, 0.0, (p1 - p0).length, 0.0150), [0.0003, 0.0003, 0.004, 0.004], 3), 0.0018, r=0.0003)
    ROT.append(add("alt_fan", "KD0-35421-0190", bm, "el_zincy")); bm = new()
    gr = lambda s0: [(R_AP, s0 - 9.75), (R_AP - 14.0, s0 - 5.2), (R_AP - 14.0, s0 + 5.2), (R_AP, s0 + 9.75)]; tn(bm, F, 0, 0, [(12.55, -64.4), (30.0, -64.4), (R_AP, -64.4)] + gr(S_AP[0]) + gr(S_AP[1]) + [(R_AP, -19.0), (12.55, -19.0)], 84)
    cu = new(); X.plate(cu, F.p(-60.0, 11.0) - F.v * 0.0020, F.v, F.a, F.u, rect(0.0, 0.0, 0.0040, 0.0450), 0.0043, r=0.0); X.boolean(bm, cu); ROT.append(add("alt_pulley", "KD0-35411-0851", bm, "el_gunmetal")); bm = new()
    FST.ring_washer(bm, F.p(-67.0), A, 0.0102, 0.0190, 0.0024, conv=_bl); ROT.append(add("alt_washer18", "KD1-35921-0010", bm, "zinc")); bm = new(); pn_(bm, F, -71.6, _split(10.3, 17.0, 0.05), 4.4, r=0.3); ROT.append(add("alt_spring_washer16", "KD1-0335-20002", bm, "zinc")); bm = new(); FST.nut(bm, F.p(-71.8), -A, 0.020, 0.0160, conv=_bl); ROT.append(add("alt_nut17", "KD0-0290-20022", bm, "zinc"))
    for o in ROT:
        X.joint(o, "alternator_rotor", "rot", F.p(0), A, 0.0, 360.0, "Ротор генератора с вентилятором и шкивом")
    return out


REC = [(58.0 * math.cos(math.radians(a)), 58.0 * math.sin(math.radians(a))) for a in (122.5, 152.5, 212.5, 242.5)]          # стойки выпрямителя (u, v)


S39 = [(41.0 * math.cos(math.radians(a)), 41.0 * math.sin(math.radians(a))) for a in (20.0, 110.0, 200.0, 290.0)]          # винты 39 (4 отверстия в торце сердечника 19, рис. 123)
RG = (32.0, 57.0)                                                      # регулятор 38: центр (u, v)
RGS = ((20.5, 57.0), (43.5, 57.0))                                     # шпильки регулятора 38 (втулки 37)
GND42 = (-101.0, 26.0)                                                   # болт «массы» 42 (рис. 123: на приливе у опорной лапы)
LUG = LUGE = 0.0                                                              # толщина наконечника кабеля на выводе B, мм (ставит build_alternator)


def _split(ri, ro, gap):
    N = 36; a = [gap + (2 * math.pi - 2 * gap) * k / N for k in range(N + 1)]; return [(ro * math.cos(t), ro * math.sin(t)) for t in a] + [(ri * math.cos(t), ri * math.sin(t)) for t in a[::-1]]


def build_one(coll, M):
    """Генератор вдоль оси x — стенд (шкив к −x)."""
    E.mats(M); return build_unit(coll, M, Fr((0, 0, 0), (1, 0, 0), (0, 1, 0)))


# ================================================================ привод генератора A6030-002001 (рис. 130), исполнение 508796- (6266-21-3400)
GD = "A6030-002001"
# Все размеры — по фото изготовителя 6266-21-3400 (виды 01, 03, 08, 10) и 6219-81-6280 (01, 10): docs/measure/el_alternator.md, «Привод». v — к середине двигателя, u — вверх.
HU, HV = 51.0, 55.0                                                    # отверстия М12 фланца: 102 × 110 мм (масштаб — поясок Ø100 и кольцо 07000-72016)
EAR = (-52.6, -100.9)                                                  # торец уха с пробкой 8: наружу и чуть ниже нижнего наружного отверстия
OIL = (-51.5, -89.4)                                                   # гнездо кольца 10 (Ø20,6) на задней плоскости уха — подвод масла из крышки
R_DP, S_DP = 90.0, (-117.75, -89.75)                                    # шкив 14: Ø180, 2 ручья через 28 мм (отверстия Ø9 на фото = 25 пкс)
S_HUB = -121.0                                                         # передняя плоскость ступицы 3 (под шкив)


PH_ALT = math.radians(12.95)                                            # фаза шестерни 6215-21-3441 по сечениям шестерни распредвала R.H. (qa: probe/altph.py; просвет ±0,15°)


def helgear(bm, F, s0, L, z, mn, beta, bore, n=8, hand=-1, ph=0.0):
    """Косозубая шестерня: профиль торцевого сечения поворачивается вдоль оси; hand −1 — левый наклон. Возвращает радиус вершин, мм."""
    mt = mn / math.cos(math.radians(beta)); g = gear(z, mt, mn / mt, 1.25 * mn / mt, 0.48); r = z * mt / 2; tw = L * math.tan(math.radians(beta)) / r * hand; N = len(g); O, I = [], []
    for j in range(n + 1):
        a = ph + tw * j / n; ca, sa = math.cos(a), math.sin(a); O.append([bm.verts.new(_bl(F.p(s0 + L * j / n, u * ca - v * sa, u * sa + v * ca))) for u, v in g])
    for s_, a in ((s0, ph), (s0 + L, ph + tw)):
        I.append([bm.verts.new(_bl(F.p(s_, bore * math.cos(math.atan2(v, u) + a), bore * math.sin(math.atan2(v, u) + a)))) for u, v in g])
    for k in range(N):
        l = (k + 1) % N
        for j in range(n):
            bm.faces.new((O[j][k], O[j][l], O[j + 1][l], O[j + 1][k]))
        bm.faces.new((O[0][l], O[0][k], I[0][k], I[0][l])); bm.faces.new((O[n][k], O[n][l], I[1][l], I[1][k])); bm.faces.new((I[0][l], I[0][k], I[1][k], I[1][l]))
    return r + mn


def grid(F, lo, hi, step):
    """Поле расстояний в местной системе (s, u, v), мм."""
    e = [_bl(q) for q in (F.a, F.u, F.v)]; k = 0.001; o = _bl(F.o); g = SD.Grid([o.x, o.y, o.z], [[e[j][i] for j in range(3)] for i in range(3)], [q * k for q in lo], [q * k for q in hi], step * k); g.lo = g.lo - 3.71e-5
    g.ax = [g.lo[i] + g.step * np.arange(g.n[i]) for i in range(3)]; return g


def drive_housing(F):
    """Корпус 1 6215-21-3411: квадратный фланец с приливами, передняя шейка Ø115 под сальник, задняя Ø74, ухо подвода масла; поле расстояний + точные расточки."""
    sm = SD.smin; fl = [(-66.0, -71.0), (66.0, -71.0), (66.0, 71.0), (-66.0, 71.0)]; ear = [(-66.0, -60.0), (-68.5, -98.0), (-42.0, -113.6), (-33.0, -94.0), (-14.0, -66.0)]
    def fn(P):
        s, Q = P[:, 0], P[:, 1:]
        d = SD.extrude(SD.poly2d(Q, fl) , s, -14.0, 0.0, 1.5); d = np.maximum(d, SD.box(P, (0, 0, 0), (60.0, 66.0, 71.0), 15.0))
        bos = np.minimum.reduce([SD.cyl(P, (0, u, v), 0, 15.0, -h, 0.0, 1.0) for u, v, h in ((-HU, HV, 16.0), (HU, HV, 16.0), (HU, -HV, 20.0), (-HU, -HV, 38.0))]); d = sm(d, bos, 5.0)
        d = sm(d, SD.cyl(P, (0, 0, 0), 0, 57.5, -78.0, -4.0, 1.5), 9.0); d = sm(d, SD.extrude(SD.poly2d(Q, ear), s, -28.0, 0.0, 3.0), 5.0)
        d = sm(d, SD.cyl(P, (0, 0, 0), 0, 37.2, -4.0, 42.0, 1.5), 1.0); d = sm(d, SD.cyl(P, (0, 0, 0), 0, 45.5, -2.0, 8.5, 0.5), 8.0)
        d = np.maximum(d, np.minimum(s, np.hypot(Q[:, 0], Q[:, 1]) - 50.5))                                  # задняя плоскость фланца — точно s = 0
        # расточки и отверстия — вычитанием в поле (без булевых операций по плотной сетке): точность поверхности ≤ 0,03 мм, кромки притуплены на ≈ 0,5 мм
        cut = [cyl_(P, 0, 0, 42.45, -90.0, -64.0), cyl_(P, 0, 0, 36.0, -65.0, -60.0), cyl_(P, 0, 0, 23.05, -61.0, 50.0), cyl_(P, 0, 0, 26.0, -34.0, 16.0), cyl_(P, *OIL, 2.5, -13.0, 1.0), cyl_(P, *OIL, 10.3, -1.75, 2.0)]
        for u, v, h in FH:
            cut += [cyl_(P, u, v, 15.5, -h - 60.0, -h), cyl_(P, u, v, 6.75, -h - 1.0, 3.0)]
        cut += [SD.capsule(P, qa, qa + qe * 108.0, 4.0), SD.capsule(P, np.array((-60.0, -33.0, 6.0)), np.array((20.0, -42.2, 6.0)), 2.5)]          # канал масла к втулкам и слив из полости сальника
        t = (P - qa) @ qe; rr = np.linalg.norm(P - qa - t[:, None] * qe, axis=1); cut += [np.maximum(rr - 9.0, t - 0.6), np.maximum(rr - 5.0, t - 14.0)]
        return np.maximum(d, -np.minimum.reduce(cut))
    FH = ((-HU, HV, 16.0), (HU, HV, 16.0), (HU, -HV, 20.0), (-HU, -HV, 38.0)); cyl_ = lambda P, u, v, R, s0, s1: np.maximum(np.hypot(P[:, 1] - u, P[:, 2] - v) - R, np.maximum(s0 - P[:, 0], P[:, 0] - s1))
    qa = np.array((-14.0, *EAR)); qe = np.array((0.0, -8.0, 0.0)) - np.array((0.0, *EAR)); qe /= np.linalg.norm(qe)
    bm = grid(F, (-80.0, -72.0, -117.0), (44.0, 70.0, 75.0), 1.0).mesh_fn(fn, 1e3)
    ring = new(); tn(ring, F, 0, 0, [(44.6, -1.0), (49.95, -1.0), (49.95, 1.4), (47.2, 1.5), (47.2, 5.0), (49.95, 5.1), (49.95, 7.5), (49.0, 8.5), (44.6, 8.5)], 84); E.join(bm, ring)       # поясок Ø100 с канавкой кольца 9
    return bm, F.p(-14.0, *EAR), F.d(qe[1], qe[2])


def drive_unit(coll, M, F):
    """Привод генератора: s = 0 — передняя плоскость передней крышки, шкив — в сторону −s, u — вверх, v — к середине двигателя."""
    out = []; A = F.a
    def add(tag, pn, bm, mat, rho=X.STEEL):
        o = obj(coll, M, tag, pn, GD, bm, mat, rho); out.append(o); return o
    bm, qp, ep = drive_housing(F); add("alt_drive_housing", "6215-21-3411", bm, "el_gunmetal", 7200.0)
    # вал 2: шейки Ø38 под втулки 5, спереди Ø32 под ступицу, сзади Ø33 под шестерню
    bm = new(); tn(bm, F, 0, 0, [(0, -118.6), (15.0, -118.6), (16.0, -117.6), (16.0, -61.9), (19.0, -61.8), (19.0, 43.8), (16.5, 43.9), (16.5, 73.6), (15.6, 74.4), (1.6, 74.4), (1.6, 71.0), (0, 70.0)], 40); sh = [add("alt_drive_shaft", "6215-21-3421", bm, "el_steel")]
    for s0 in (-59.6, 16.6):
        bm = new(); tn(bm, F, s0, 0, [(19.05, 0.6), (19.6, 0), (22.4, 0), (23.0, 0.6), (23.0, 24.4), (22.4, 25.0), (19.6, 25.0), (19.05, 24.4)], 40); add("alt_drive_bushing", "6266-21-3470", bm, "el_brass", 8800.0)
    for s0, sg in ((-61.7, -1), (42.05, 1)):                             # упорные кольца 6 с 8 смазочными канавками
        bm = new(); pn_(bm, F, s0 if sg > 0 else s0 + 0.4, circ(0, 0, 32.0, 48), 1.2, [circ(0, 0, 19.2, 40)], r=0.15)
        for k in range(8):
            a0, a1 = 2 * math.pi * k / 8 + 0.10, 2 * math.pi * (k + 1) / 8 - 0.10; N = 6; th = [a0 + (a1 - a0) * i / N for i in range(N + 1)]
            pn_(bm, F, s0 + (1.1 if sg > 0 else 0.0), [(31.6 * math.cos(q), 31.6 * math.sin(q)) for q in th] + [(20.0 * math.cos(q), 20.0 * math.sin(q)) for q in th[::-1]], 0.5, r=0.1)
        add("alt_drive_thrust", "6266-21-3490", bm, "el_brass", 8800.0)
    bm = new(); tn(bm, F, -77.0, 0, [(30.2, 5.0), (31.5, 0.2), (33.5, 0), (40.5, 0), (42.3, 0.8), (42.3, 11.6), (41.8, 12.0), (39.0, 12.0), (39.0, 2.2), (34.0, 2.4), (33.2, 6.0), (33.4, 10.5), (30.8, 10.8), (30.2, 8.0)], 56); add("alt_drive_seal", "6215-21-3481", bm, "ext_rubber", 1500.0)
    # ступица 3: диск Ø99 с 6 резьбами М8 на Ø73,7, шейка Ø60 под сальник, поясок под шкив и шестигранник 32 для проворачивания (фото 08, 10)
    bm = new(); tn(bm, F, 0, 0, [(0, S_HUB - 8.0), (18.6, S_HUB - 8.0), (18.75, S_HUB - 7.6), (18.75, S_HUB), (48.8, S_HUB), (49.5, S_HUB + 0.7), (49.5, -83.7), (48.8, -83.0), (31.5, -83.0), (30.1, -81.5), (30.1, -62.4), (29.6, -61.95), (16.02, -61.95), (16.02, -118.8), (0, -118.8)], 64); cu = new(); b6 = [(36.85 * math.cos(2 * math.pi * k / 6), 36.85 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
    for a, b in b6:
        E.cyl(cu, F.p(S_HUB - 1.0, a, b), F.a, 0.00375, 0.0180, 16)
    X.boolean(bm, cu); FST.hex_body(bm, F.p(S_HUB - 7.9), -A, 0.0160, 0.0165, conv=_bl); sh.append(add("alt_drive_hub", "6215-21-3430", bm, "el_steel"))
    bm = new(); helgear(bm, F, 44.0, 30.0, 19, 3.5, 21.04, 16.52, ph=PH_ALT); sh.append(add("alt_drive_gear", "6215-21-3441", bm, "el_steel"))
    bm = new(); E.turn(bm, F.p(3.25), A, [((48.75 + 1.40 * math.cos(q)) * MM, 1.45 * math.sin(q) * MM) for q in [2 * math.pi * j / 12 for j in range(12)]], 72, F.u); add("alt_drive_oring9", "07000-72100", bm, "ext_rubber", 1200.0)
    # шкив 14: диск на ступице, стакан открыт назад над шейкой корпуса, 2 ручья под ремень 19 мм
    R = R_DP; gr = lambda s0: [(R, s0 - 9.75), (R - 15.0, s0 - 4.9), (R - 15.0, s0 + 4.9), (R, s0 + 9.75)]; f0 = S_HUB - 8.0
    bm = new(); tn(bm, F, 0, 0, [(18.9, f0), (R - 0.8, f0), (R, f0 + 0.7)] + gr(S_DP[0]) + gr(S_DP[1]) + [(R, f0 + 49.8), (R - 0.8, f0 + 50.5), (65.5, f0 + 50.5), (64.75, f0 + 49.8), (64.75, f0 + 20.0), (62.0, f0 + 11.5), (54.0, f0 + 7.95), (18.9, f0 + 7.95)], 96); cu = new()
    for a, b in b6:
        E.cyl(cu, F.p(f0 - 1.0, a, b), F.a, 0.0045, 0.0100, 18)
    X.boolean(bm, cu); sh.append(add("alt_drive_pulley", "6219-81-6280", bm, "el_gunmetal", 7200.0))
    for a, b in b6:
        bm = new(); FST.bolt(bm, F.p(f0 - 0.1, a, b), -A, 0.008, 0.0200, conv=_bl); sh.append(add("bolt", "01010-80820", bm, "zinc"))
    for o in sh:
        X.joint(o, "alternator_drive", "rot", F.p(0), A, 0.0, 360.0, "Вал привода генератора со шкивом и шестернёй")
    # болты: 11 ×2 М12 × 30 — внутренние, 12 М12 × 90 — верхний наружный, 13 М12 × 100 — у уха (длинные проходят крышку насквозь)
    for (u, v), h, L, pn in (((-HU, HV), 16.0, 0.030, "01010-81230"), ((HU, HV), 16.0, 0.030, "01010-81230"), ((HU, -HV), 20.0, 0.090, "01010-81290"), ((-HU, -HV), 38.0, 0.100, "01011-81200")):
        bm = new(); FST.bolt(bm, F.p(-h - 0.1, u, v), -A, 0.012, L, conv=_bl); add("bolt", pn, bm, "zinc")
    # пробка 8 с внутренним шестигранником и кольцом в торце уха; кольцо 10
    bm = new(); b0 = qp + ep * 0.0006; hx = 0.0025
    E.turn(bm, b0, ep, [(hx, 0.0), (0.0085, 0.0), (0.0088, -0.0004), (0.0088, -0.0046), (0.0082, -0.0052), (hx, -0.0052)], 24); X.plate(bm, b0, *E.basis(ep), ep, circ(0, 0, 0.0049, 24), 0.0110, r=0.0002); add("alt_drive_plug", "6732-21-1960", bm, "el_gunmetal")
    bm = new(); E.turn(bm, b0 + ep * 0.0104, ep, [(0.0037 + 0.0009 * math.cos(q_), 0.0014 + 0.0009 * math.sin(q_)) for q_ in [2 * math.pi * j / 10 for j in range(10)]], 24); add("alt_drive_plug_oring", "6735-21-1970", bm, "ext_rubber", 1200.0)
    bm = new(); E.turn(bm, F.p(-0.85, *OIL), A, [((8.9 + 1.15 * math.cos(q_)) * MM, 0.85 * math.sin(q_) * MM) for q_ in [2 * math.pi * j / 10 for j in range(10)]], 28, F.u); add("alt_drive_oring10", "07000-72016", bm, "ext_rubber", 1200.0)
    return out


def build_drive(coll, M):
    """Привод генератора вдоль оси x — стенд (шкив к −x)."""
    E.mats(M); return drive_unit(coll, M, Fr((0, 0, 0), (1, 0, 0), (0, 1, 0)))
