"""Дренажные шланги сапунов (рис. 35, поз. 9 и 26): форма — равновесие упругого стержня под своим весом (правило заказчика 20.12.2026), соседи — препятствия.
BLEND=<двигатель> python3 hose_sag.py → tools/blender/data/breather_drain.json (оси двигателя, мм). Резина с кордом: E 15 МПа, 1250 кг/м³ — ОЦЕНКА."""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../blender"))
import hd785_eng_breather as B  # noqa: E402
import hd785_eng_lib as L  # noqa: E402

V = lambda *a: np.array(a, float); bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"]); RO, RI = B.RH, B.RHI; EI = 15.0 * np.pi / 4 * (RO ** 4 - RI ** 4); W = np.pi * (RO ** 2 - RI ** 2) * 1.25e-6 * 9.81       # Н·мм², Н/мм
def tree(lo, hi):
    P, F, n = [], [], 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not len(o.data.polygons) or "drain_hose" in o.name or "07285-00220" in o.name or "04434-52310" in o.name or "8750" in o.name or "8780" in o.name: continue
        c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", c); M = np.array(o.matrix_world); p = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; p = np.c_[p[:, 0], p[:, 2], -p[:, 1]] * 1e3
        if (p.max(0) < lo).any() or (p.min(0) > hi).any(): continue
        for f in o.data.polygons:
            v = list(f.vertices); q = p[v]
            if (q.max(0) >= lo).all() and (q.min(0) <= hi).all(): P += q.tolist(); F.append(tuple(range(n, n + len(v)))); n += len(v)
    print("граней соседей", len(F)); return BVHTree.FromPolygons(P, F)
def sag(p0, t0, Len, ref, N=80, gap=3.0):
    ds = Len / N; t0 = L.nrm(t0); X0 = np.array(L.fillet(ref, 60.0)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X0, axis=0), axis=1))]; q = np.linspace(0, Len, N + 1); X = np.array([np.interp(q, s, X0[:, i]) for i in range(3)]).T
    if s[-1] < Len: X[q > s[-1]] = X0[-1] + np.outer(q[q > s[-1]] - s[-1], L.nrm(X0[-1] - X0[-2]))
    X[0], X[1] = p0, p0 + t0 * ds; T = tree(X.min(0) - 260, X.max(0) + 260); ks = 20.0
    def f(y):
        Y = X.copy(); Y[2:] = y.reshape(-1, 3); G = np.zeros_like(Y); d = np.diff(Y, axis=0); l = np.linalg.norm(d, axis=1); e = ks / 2 * ((l - ds) ** 2).sum(); g = (ks * (l - ds) / l)[:, None] * d; G[1:] += g; G[:-1] -= g
        k = Y[2:] - 2 * Y[1:-1] + Y[:-2]; c = EI / ds ** 3; e += c / 2 * (k ** 2).sum(); G[2:] += c * k; G[1:-1] -= 2 * c * k; G[:-2] += c * k; e += W * ds * Y[:, 1].sum(); G[:, 1] += W * ds
        for i in range(2, N + 1):
            h, n, _, dist = T.find_nearest(Vector(Y[i]), RO + gap + 25)
            if h is None: continue
            v = Y[i] - np.array(h); sg = 1.0 if v @ np.array(n) >= 0 else -1.0; pen = RO + gap - sg * dist
            if pen > 0: u = sg * v / max(dist, 1e-6); e += 2.0 * pen ** 2 / 2; G[i] -= 2.0 * pen * u
        return e, G[2:].ravel()
    for _ in range(3): r = minimize(f, X[2:].ravel(), jac=True, method="L-BFGS-B", options=dict(maxiter=1500, maxfun=2500, maxcor=30)); X[2:] = r.x.reshape(-1, 3)
    D = [T.find_nearest(Vector(p))[3] - RO for p in X[3:]]; print("длина %.0f, наименьший радиус %.0f мм, зазор до соседей %.1f мм, конец %s, шагов %d" % (np.linalg.norm(np.diff(X, axis=0), axis=1).sum(), L.bend(X)[0], min(D), X[-1].round(), r.nit)); return X
O = {}; yl, zt = -208.7, -292.0; e = V(-646.0, yl - 26.0, zt); t = L.nrm(e - V(-694.0, yl, zt)); cz = -204.0 - 14.0 - 0.02 - 1.6 - RO; c = V(*B.CLIP15[:2], cz); tc = V(np.cos(np.radians(B.CLIP15[2])), -np.sin(np.radians(B.CLIP15[2])), 0); D = np.linalg.norm(c - e) * 1.2; u = np.linspace(0, 1, 81)[:, None]
A = np.r_[[e - t * 22.0, e - t * 11.0], (2 * u ** 3 - 3 * u ** 2 + 1) * e + (u ** 3 - 2 * u ** 2 + u) * t * D + (-2 * u ** 3 + 3 * u ** 2) * c + (u ** 3 - u ** 2) * tc * D, [c + tc * 7.0, c + tc * 14.0]]                 # трубка → скоба 15: плавная кривая наименьшего изгиба
la = np.linalg.norm(np.diff(A, axis=0), axis=1).sum(); X = sag(A[-1], tc, 900.0 - la, [A[-1], A[-1] + tc * 120, A[-1] + tc * 150 + V(20, -60, -12), A[-1] + tc * 150 + V(40, -600, -12)]); O["rh"] = np.r_[A[:-1], X].round(2).tolist(); print("шланг 9: до скобы", round(la), "радиус", round(L.bend(np.array(O["rh"]))[0]))
xl = B.XF - 6.02; x2 = xl - 3.2 - B.RT + 0.3; t = L.nrm(V(1, 0, 1)); e = V(x2, -218.0, 260.0) + t * 66.0; p0 = e; X = sag(p0, t, 978.0, [p0, p0 + t * 120 + V(30, 10, 0), p0 + t * 170 + V(80, -120, 0), p0 + t * 170 + V(90, -800, 0)]); O["lh"] = np.r_[[(e - t * 22.0)], X].round(2).tolist()
json.dump(O, open(os.path.join(HERE, "../../blender/data/breather_drain.json"), "w")); print("записано")
