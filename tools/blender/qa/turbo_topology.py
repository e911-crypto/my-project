"""Корпус турбины 6505-61-4370 (hd785_turbo_cast) — шаг 4 «Порядка моделирования детали», без Blender.
Запуск: PYTHONPATH=<numpy, scipy, scikit-image> python3 turbo_topology.py [шаг сетки, мм — по умолчанию 1.0]

Считает на воксельной сетке (χ = тела + пустоты − род):
  1) род по частям тела: outer (ожидается 0), outer − отверстия (4: сквозные отверстия входного фланца; резьбовые — глухие),
     outer − полость (3: расточка стороны подшипников, выход, 2 окна входа = 4 проёма одной полости), с перегородкой (3),
     полное тело (7);
  2) число тел (1; осколки печатаются) и замкнутых пустот (0);
  3) прорывы полости наружу, кроме штатных проёмов (0 кластеров);
  4) каждое отверстие: выход в полость (0), выход наружу у глухих (0), запас до полости;
  5) минимальную стенку между полостью и наружной поверхностью (без штатных проёмов).
Код возврата 1 — есть расхождение с ожидаемым."""
import math
import os
import sys

import numpy as np
from scipy import ndimage
from skimage.measure import euler_number, label

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hd785_turbo_cast as C  # noqa: E402
from hd785_exhaust_cast import slab  # noqa: E402

h = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
EXPECT = {"outer": 0, "outer − отверстия": 4, "outer − полость": 3, "outer − полость + перегородка": 3, "полное тело": 7}
ps, qs, ts = C.grid(h)
P, Q, T = np.meshgrid(ps, qs, ts, indexing="ij")
O, I, D, H = C.outer(P, Q, T), C.inner(P, Q, T), C.divider(P, Q, T), C.holes(P, Q, T)
bad = 0


def topo(name, S):
    global bad
    S = S.copy()
    S[0] = S[-1] = False; S[:, 0] = S[:, -1] = False; S[:, :, 0] = S[:, :, -1] = False
    L = label(S, connectivity=1)
    sz = np.bincount(L.ravel())[1:]
    main = L == (1 + int(np.argmax(sz)))
    voids = label(~main, connectivity=1).max() - 1
    g = 1 + voids - euler_number(main, connectivity=1)
    ok = g == EXPECT[name] and len(sz) == 1 and voids == 0
    bad += 0 if ok else 1
    print("%-30s тел %d (осколки, вокс.: %s), пустот %d, род %d (ожидается %d) %s"
          % (name, len(sz), sorted(sz.tolist())[:-1] or "нет", voids, g, EXPECT[name], "✓" if ok else "✗"))


topo("outer", O < 0)
topo("outer − отверстия", (O < 0) & (H > 0))
topo("outer − полость", (O < 0) & (I > 0))
topo("outer − полость + перегородка", (O < 0) & ~((I < 0) & (D > 0)))
topo("полное тело", C.field(P, Q, T) < 0)

# ---- прорывы полости наружу (кроме штатных проёмов)
R = np.hypot(P, Q)
port = (P > C.PF - C.WALL - 1) | ((T < 4) & (R < C.R_CB + 1)) | ((T > C.T_OUT - 4) & (R < C.R_OUT + 1))
lab, n = ndimage.label((I < 0) & (O > -2.0) & ~port)
big = [k for k in range(1, n + 1) if (lab == k).sum() >= 3]
print("прорывы полости наружу (стенка < 2 мм): %d кластеров %s" % (len(big), "✓" if not big else "✗"))
bad += 1 if big else 0
for k in big:
    m = lab == k
    print("   %d вокс.: p %.0f..%.0f q %.0f..%.0f t %.0f..%.0f" % (m.sum(), P[m].min(), P[m].max(), Q[m].min(), Q[m].max(), T[m].min(), T[m].max()))
cav = (I < 0) & (O < 0) & ~port
wall = float((-O[cav]).min()) if cav.any() else float("nan")
k = np.argmin(np.where(cav, -O, 1e9))
print("минимальная стенка полость — наружная поверхность: %.1f мм (задано %.0f; сетка %.2f мм) у p %.0f q %.0f t %.0f"
      % (wall, C.WALL, h, P.ravel()[k], Q.ravel()[k], T.ravel()[k]))

# ---- отверстия по одному
solid = (O < 0) & ~((I < 0) & (D > 0))


def hole(name, hk, mouth, through):
    global bad
    Hk = hk < 0
    ring = ndimage.binary_dilation(Hk, iterations=2) & ~Hk
    leak = ring & ~solid & ~mouth
    to_cav = int((leak & (I < 0) & (O < 0)).sum())
    to_out = int((leak & (O >= 0)).sum())
    gap = float(I[Hk & (O < 0)].min()) if (Hk & (O < 0)).any() else float("nan")
    ok = to_cav == 0 and (to_out > 0 if through else to_out == 0)
    bad += 0 if ok else 1
    print("  %-12s %s: в полость %d вокс., наружу %d вокс., до полости %.1f мм %s"
          % (name, "сквозное" if through else "глухое", to_cav, to_out, gap, "✓" if ok else "✗"))


print("отверстия:")
for a in C.B_HOLES:
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    hole("М10 %5.1f°" % a, np.maximum(np.hypot(P - C.RBC_B * ca, Q - C.RBC_B * sa) - C.R_TAP_B, slab(T, -3.0, C.L_TAP_B)), T < 1.5, False)
for a in C.O_HOLES:
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    hole("М8 %5.1f°" % a, np.maximum(np.hypot(P - C.RBC_O * ca, Q - C.RBC_O * sa) - C.R_TAP_O, slab(T, C.T_OUT - C.L_TAP_O, C.T_OUT + 3.0)),
         T > C.T_OUT - 1.5, False)
for sq in (-1, 1):
    for st in (-1, 1):
        rr = np.hypot(Q - C.QF - sq * C.FHQ, T - C.TF - st * C.FHT)
        hk = np.minimum(np.maximum(rr - C.F_HOLE, slab(P, C.PF - C.T_FLI - 3.0, C.PF + 3.0)),
                        np.maximum(rr - C.F_NUT_R, slab(P, C.PF - C.T_FLI - C.F_NUT_L, C.PF - C.T_FLI)))
        hole("фланец q%+d t%+d" % (sq, st), hk, P > C.PF - 1.5, True)
print("ИТОГО расхождений:", bad)
sys.exit(1 if bad else 0)
