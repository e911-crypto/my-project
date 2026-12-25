"""Опустить предметы до касания опоры в готовом geo.pkl (свет не пересчитывается: порядок вершин тот же). drop_items.py <модуль> <geo.pkl> <начало имени>"""
import sys, os, pickle, importlib, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector
importlib.import_module(sys.argv[1]); p = sys.argv[2]; D = pickle.load(open(p, "rb")); it = D["R"].items; vt, lm = D["G"]["vt"], D["G"]["lm"]; lo = np.array([c["P"].min(0) for c in it]); hi = np.array([c["P"].max(0) for c in it]); res = []
for i, c in enumerate(it):
    if not c["name"].startswith(sys.argv[3]): continue
    me = BVHTree.FromPolygons(c["P"].tolist(), c["F"].astype(int).tolist()); g = 9.0
    for j, o in enumerate(it):
        if j == i or (lo[i] > hi[j] + 0.04).any() or (lo[j] > hi[i]).any(): continue
        T = BVHTree.FromPolygons(o["P"].tolist(), o["F"].astype(int).tolist())
        q = o["F"].astype(int); Q = np.concatenate([o["P"][q[:, 0]] * a + o["P"][q[:, 1]] * b + o["P"][q[:, 2]] * (1 - a - b) for a in np.linspace(0, 1, 9) for b in np.linspace(0, 1 - a, 9)])
        Q = Q[(Q[:, 0] > lo[i][0]) & (Q[:, 0] < hi[i][0]) & (Q[:, 2] > lo[i][2]) & (Q[:, 2] < hi[i][2]) & (Q[:, 1] < lo[i][1] + 0.05) & (Q[:, 1] > lo[i][1] - 0.04)]
        for v in Q:
            h = me.ray_cast(Vector((v[0], v[1] - 0.001, v[2])), Vector((0, 1, 0)), 0.06)
            if h[0]: g = min(g, h[3] - 0.001)
        for v in c["P"][c["P"][:, 1] < lo[i][1] + 0.03]:
            h = T.ray_cast(Vector((v[0], v[1] + 0.001, v[2])), Vector((0, -1, 0)), 0.06)
            if h[0]: g = min(g, h[3] - 0.001)
    if not 0.002 < g < 0.04: res.append((c["name"], round(g * 1000, 1), "не трогаю")); continue
    key = {tuple(k) for k in np.round(c["P"], 4)}; n = 0
    for G in (vt, lm):
        P = np.asarray(G["P"]); k = np.where(np.all(P > lo[i] - 1e-3, 1) & np.all(P < hi[i] + 1e-3, 1))[0]; k = np.array([a for a in k if tuple(np.round(P[a], 4)) in key], int); n += len(k)
        if len(k): P[k, 1] -= g - 0.0005; G["P"] = P
    c["P"] = c["P"].copy(); c["P"][:, 1] -= g - 0.0005; res.append((c["name"], round(g * 1000, 1), "вершин в сетке", n, "у предмета", len(c["P"])))
[print(*r) for r in res]; pickle.dump(D, open(p + ".t", "wb")); os.replace(p + ".t", p)
