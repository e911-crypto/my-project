"""Демпфер крутильных колебаний и шкив коленвала SAA12V140E-3 (HD785-7).

Каталог: A2370-001001 «Crank Pulley» (шкив 6215-31-1530, 6 болтов 6162-33-5321, штифт 04020-01024) и
A2330-001001 «Vibration Damper» (демпфер 6215-31-8200, 12 болтов 01010-81235 с шайбами 01643-31232, штифт 04020-01024).
По рисункам: шкив ступицей садится на торец носка коленвала и притянут 6 болтами через дно чашки; демпфер надет на ступицу,
его внутренний фланец притянут к заднему торцу шкива 12 болтами со стороны двигателя. Размеры — ОЦЕНКА.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_crank as HC  # noqa: E402

FIG_P, FIG_D = "A2370-001001", "A2330-001001"
RHO = 7850.0
X = Vector((1, 0, 0))
XN = HC.X_NOSE                                   # торец носка
X_DR = XN - 0.077                                # задний торец барабана шкива
X_FLOOR, X_FRONT = XN - 0.105, XN - 0.185        # дно чашки и передний торец
R_HUB, R_DRUM, R_CUP = 0.050, 0.095, 0.062
WEB_T = 0.012
R_D_IN, R_D_REC, R_D_OUT = 0.052, 0.115, 0.190
D_X0, D_X1 = X_DR - 0.017, X_DR + 0.038          # наружное кольцо демпфера; 23.12.2026: на 6 мм назад (было −0,023/+0,032) — ремень 1 касался торца; по CAD оно ещё дальше (engine_pose.md, −26 ± 8)
PCD_D, N_D = 0.078, 12
DOWEL_A = HC.DOWEL_A


def nose_dowel():
    """Отверстие под штифт шкива в торце носка: (точка, радиус, глубина)."""
    return Vector((XN, HC.DOWEL_R * math.cos(DOWEL_A), HC.DOWEL_R * math.sin(DOWEL_A))), 0.0051, 0.0125


def _pc(r, k, n, ph=0.0):
    a = 2 * math.pi * k / n + ph
    return r * math.cos(a), r * math.sin(a)


# ручьи ремней вентилятора 6215-61-3250 (5 шт., профиль A — ОЦЕНКА по ширине барабана): шаг 15, угол 38°, ширина по верху 13,2, глубина 12;
# расчётный Ø шкива 182 (Shop Manual 12V140E-3: Crankshaft pulley 182). 20.12.2026 было 8 мелких канавок 7 мм — не под клиновые ремни.
BELT_X = (-0.886, -0.901, -0.916, -0.931, -0.946)
V_TOP, V_BOT, V_DEPTH = 0.0066, 0.0025, 0.012


def v_grooves(R_top, xs, t_of_x):
    """Точки профиля (r, t) ручьёв по оси: на каждой x — V-ручей глубиной V_DEPTH (по возрастанию t)."""
    out = []
    for x in sorted(xs, key=t_of_x):
        tc = t_of_x(x)
        out += [(R_top, tc - V_TOP), (R_top - V_DEPTH, tc - V_BOT), (R_top - V_DEPTH, tc + V_BOT), (R_top, tc + V_TOP)]
    return out


def build_damper(coll, M):
    new = lambda tag, bm, mat="steel": HF._obj(coll, M, tag, bm, mat, RHO, True)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    build_pulley(coll, M)
    _build_damper(coll, M, new, ob)


def build_pulley(coll, M):
    new = lambda tag, bm, mat="steel": HF._obj(coll, M, tag, bm, mat, RHO, True)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    # ---- шкив 6215-31-1530
    HW._fig(FIG_P)
    L = XN - X_FRONT
    prof = [(HF.TINY, 0), (R_HUB, 0), (R_HUB, XN - X_DR), (R_DRUM, XN - X_DR), (R_DRUM, XN - X_DR + 0.024)]
    prof += v_grooves(R_DRUM, BELT_X, lambda x: XN - x)
    prof += [(R_DRUM, L), (R_CUP, L), (R_CUP, XN - X_FLOOR), (HF.TINY, XN - X_FLOOR)]
    bm = bmesh.new(); HF._rev(bm, (XN, 0, 0), -X, prof, 64)
    pul = new("crank_pulley", bm)
    holes = [(Vector((X_FLOOR, *_pc(HC.NOSE_PCD_R, k, 6, HC.NOSE_PH))), X, 0.0106, XN - X_FLOOR + 0.002) for k in range(6)]
    holes += [(Vector((X_DR, *_pc(PCD_D, k, N_D))), -X, 0.0062, 0.026) for k in range(N_D)]
    holes += [(Vector((X_DR, *_pc(PCD_D, 0, N_D, math.pi / N_D))), -X, 0.0051, 0.0125)]
    p, r, d = nose_dowel(); holes += [(p, -X, r, d)]
    HF._drill(pul, holes)
    ob("crank_pulley", "6215-31-1530", pul)
    for k in range(6):
        y, z = _pc(HC.NOSE_PCD_R, k, 6, HC.NOSE_PH)
        bm = bmesh.new(); HF._rev(bm, (X_FLOOR, y, z), -X, [(HF.TINY, 0), (0.0175, 0), (0.0175, 0.003), (HF.TINY, 0.003)], 24)
        HF._bolt(bm, (X_FLOOR - 0.0025, y, z), -X, 0.020, XN - X_FLOOR + 0.040 - 0.0025)      # М20 — рис. 62
        ob("crank_pulley_bolt", "6162-33-5321", new("crank_pulley_bolt", bm))
    p, r, d = nose_dowel()
    bm = bmesh.new(); HF._cyl(bm, p - X * 0.012, X, 0.0050, 0.024, 12)
    ob("crank_pulley_dowel", "04020-01024", new("crank_pulley_dowel", bm))


def _build_damper(coll, M, new, ob):
    # ---- демпфер 6215-31-8200
    HW._fig(FIG_D)
    x0 = X_DR                                   # привалочная плоскость фланца демпфера к шкиву
    prof = [(R_D_IN, 0), (R_D_REC, 0), (R_D_REC, x0 - D_X0), (R_D_OUT - 0.004, x0 - D_X0), (R_D_OUT, x0 - D_X0 - 0.004), (R_D_OUT, x0 - D_X1 + 0.004),
            (R_D_OUT - 0.004, x0 - D_X1), (R_D_REC + 0.010, x0 - D_X1), (R_D_REC + 0.010, -WEB_T), (R_D_IN, -WEB_T)]
    bm = bmesh.new(); HF._rev(bm, (x0, 0, 0), -X, prof, 96)
    dmp = new("damper", bm)
    holes = [(Vector((x0 + WEB_T, *_pc(PCD_D, k, N_D))), -X, 0.0065, WEB_T + 0.002) for k in range(N_D)]
    holes += [(Vector((x0, *_pc(PCD_D, 0, N_D, math.pi / N_D))), X, 0.0051, 0.0118)]
    HF._drill(dmp, holes)
    ob("damper", "6215-31-8200", dmp)
    for k in range(N_D):
        y, z = _pc(PCD_D, k, N_D)
        bm = bmesh.new(); HF._tube(bm, (x0 + WEB_T, y, z), X, 0.0063, 0.0120, 0.0025, 16)
        ob("damper_washer", "01643-31232", new("damper_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (x0 + WEB_T + 0.0025, y, z), X, 0.012, 0.035)
        ob("damper_bolt", "01010-81235", new("damper_bolt", bm))
    y, z = _pc(PCD_D, 0, N_D, math.pi / N_D)
    bm = bmesh.new(); HF._cyl(bm, (x0 - 0.012, y, z), X, 0.0050, 0.0235, 12)
    ob("damper_dowel", "04020-01024", new("damper_dowel", bm))
    return coll
