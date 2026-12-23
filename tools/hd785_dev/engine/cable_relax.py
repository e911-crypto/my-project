"""Укладка кабелей двигателя среди соседей: каждая линия — упругий стержень (наименьший изгиб), скобы и концы закреплены, соседние детали — препятствия с зазором GAP.
BLEND=<двигатель> KEY=hm_ python3 cable_relax.py <дамп.json> <итог.json>   (дамп — CABLE_RAW=1 CABLE_DUMP=… при сборке узла; итог сводится в tools/blender/data/cable_lines.json)."""
import json
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize

GAP, DS, KEY = float(os.environ.get("GAP", 2.0)), 3.0, os.environ["KEY"]; D = json.load(open(sys.argv[1])); bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
OWN = r"clip|tie_|connector@|clamp@|sensor@|heater11|plug@|grommet|spacer|sensor_boot"; CAB = r"^(hs|hm|hi|xs|bb|fs)_.*(cable|harness@|harness_cable|conduit|sensor_harness)"
B = []
for o in bpy.data.objects:
    if o.type != "MESH" or not len(o.data.polygons) or re.search(CAB, o.name) or re.search(OWN, o.name) and not re.search(r"^(of_|wp_|er_)", o.name): continue
    c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", c); M = np.array(o.matrix_world); p = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; p = np.c_[p[:, 0], p[:, 2], -p[:, 1]] * 1e3; B.append((o, p, p.min(0), p.max(0)))
def trees(lo, hi):
    T = []
    for o, p, a, b in B:
        if (a > hi).any() or (b < lo).any(): continue
        me = o.data; n = len(me.polygons); st = np.empty(n, int); tt = np.empty(n, int); me.polygons.foreach_get("loop_start", st); me.polygons.foreach_get("loop_total", tt); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
        q = p[li]; l, h = np.minimum.reduceat(q, st), np.maximum.reduceat(q, st); k = np.where(((h >= lo) & (l <= hi)).all(1))[0]
        if len(k): F = [li[st[i]:st[i] + tt[i]] for i in k]; u, inv = np.unique(np.concatenate(F), return_inverse=True); cut = np.cumsum([len(f) for f in F])[:-1]; T.append((o.name, BVHTree.FromPolygons(p[u].tolist(), [f.tolist() for f in np.split(inv, cut)])))
    return T
def relax(G, r, pins):
    G = np.array(G); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]; n = max(6, int(round(s[-1] / DS))); t = np.linspace(0, s[-1], n + 1); ds = s[-1] / n; X0 = np.array([np.interp(t, s, G[:, i]) for i in range(3)]).T
    fix = (t < 5.0) | (t > s[-1] - 5.0); free = (t > 9.0) & (t < s[-1] - 9.0)
    for q in pins:
        d = np.linalg.norm(X0 - np.array(q), axis=1)
        if d.min() < 4.0: j = d.argmin(); fix |= abs(t - t[j]) < 6.5; free &= abs(t - t[j]) > 9.0
    T = trees(X0.min(0) - 45, X0.max(0) + 45); need = r + GAP; k0 = ds ** 2 / max(16.0, 5.0 * r); mv = ~fix
    def hits(Y):
        for i in np.where(free)[0]:
            for nm, q in T:
                h, nr, _, d = q.find_nearest(Vector(Y[i]), need + 6.0)
                if h is None: continue
                v = Y[i] - np.array(h); sg = 1.0 if v @ np.array(nr) >= 0 else -1.0; pen = need - sg * d
                if pen > 0: yield i, pen, (sg * v / d if d > 1e-4 else np.array(nr)), nm
    def f(y, X):
        Y = X.copy(); Y[mv] = y.reshape(-1, 3); g = 0.02 * (Y - X0); e = 0.01 * ((Y - X0) ** 2).sum(); d = np.diff(Y, axis=0); l = np.linalg.norm(d, axis=1); e += 2.0 * ((l - ds) ** 2).sum(); a = (4.0 * (l - ds) / l)[:, None] * d; g[1:] += a; g[:-1] -= a
        k = Y[2:] - 2 * Y[1:-1] + Y[:-2]; m = np.linalg.norm(k, axis=1); ov = np.maximum(m - k0, 0); w = 25.0 + 400.0 * ov / np.maximum(m, 1e-9); e += 12.5 * (k ** 2).sum() + 200.0 * (ov ** 2).sum(); a = w[:, None] * k; g[2:] += a; g[1:-1] -= 2 * a; g[:-2] += a
        for i, pen, u, _ in hits(Y): e += 15.0 * pen ** 2; g[i] -= 30.0 * pen * u
        return e, g[mv].ravel()
    def go(X):
        r_ = minimize(f, X[mv].ravel(), args=(X,), jac=True, method="L-BFGS-B", options=dict(maxiter=160, maxfun=220)); Y = X.copy(); Y[mv] = r_.x.reshape(-1, 3); H = list(hits(Y)); return max([h[1] for h in H], default=0.0), r_.fun, Y, H
    H0 = list(hits(X0))
    if not H0: return None
    best = go(X0)
    if best[0] > GAP - 0.2:                                      # линия прошла сквозь деталь: пробы с обходом в 6 сторон у худшего места
        i = max(best[3], key=lambda h: h[1])[0]; tg = X0[min(i + 1, n)] - X0[max(i - 1, 0)]; tg /= np.linalg.norm(tg); u = np.cross(tg, [0.31, 0.52, 0.79]); u /= np.linalg.norm(u); v = np.cross(tg, u)
        for a in np.arange(6) * np.pi / 3:
            Z = best[2] + np.exp(-((t - t[i]) / 28.0) ** 2)[:, None] * (u * np.cos(a) + v * np.sin(a)) * (r + 14.0); Z[fix] = X0[fix]; c = go(Z)
            if (max(c[0], GAP - 0.2), c[1]) < (max(best[0], GAP - 0.2), best[1]): best = c
    p, _, Y, H = best; ss = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Y, axis=0), axis=1))]; cs = CubicSpline(ss, Y); Z = cs(np.linspace(0, ss[-1], max(8, int(ss[-1] / 1.8)))); a, b = np.diff(Z, axis=0)[:-1], np.diff(Z, axis=0)[1:]; th = np.arccos(np.clip((a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1), -1, 1)); R = (np.linalg.norm(a, axis=1) / np.maximum(th, 1e-6)).min()
    w = max(H, key=lambda h: h[1]) if H else None; w0 = max(H0, key=lambda h: h[1]); print("%s r %.1f длина %4.0f: зазор был %5.1f (%s) → стал %4.1f%s, отвод до %.0f мм, радиус ≥ %.0f" % (KEY, r, s[-1], GAP - w0[1], w0[3][:26], GAP - p, " (%s %s)" % (w[3][:30], Y[w[0]].round()) if w else "", np.linalg.norm(Y - X0, axis=1).max(), R), flush=True); return Z
O, seen = [], set(); PI, PN = (int(x) for x in os.environ.get("PART", "0/1").split("/"))      # PART=i/n — своя доля линий на процесс
for q in D:
    G = q["G"]; h = (q["r"], tuple(np.round(G[0])), tuple(np.round(G[-1])))
    if q["key"] != KEY or h in seen: continue
    seen.add(h)
    if (len(seen) - 1) % PN != PI: continue
    Z = relax(G, q["r"], q["pins"])
    if Z is not None: O.append(dict(r=q["r"], a=G[0], b=G[-1], X=Z.round(2).tolist()))
json.dump(O, open(sys.argv[2], "w")); print(KEY, "линий", len(seen), "переложено", len(O))
