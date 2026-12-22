"""Ход рулевого всем механизмом: зазоры и касания по углу левого кулака −30,7…+41° (22.12.2026).
  BLEND=<узлы + рама + соседи> [ANG=-30.7,-25,…,41] [SKIP=regex] [NEAR=0.03] [BASE=1] python3 steer_sweep.py > sweep.log
Движутся группы steer_kin (кулак с колесом и тормозом, рычаг, тяги, гильзы, штоки), всё остальное стоит. Для каждой пары групп — наименьшее расстояние по вершинам обеих деталей
(внутри — со знаком минус, «внутри» — чётность лучей, 4 из 5 направлений). Пары, касающиеся уже при 0° (посадки, стыки), выводятся отдельно и в таблицу углов не входят, если глубина не растёт."""
import math
import os
import re
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
import steer_kin as kin  # noqa: E402

NEAR = float(os.environ.get("NEAR", "0.03")); skip = re.compile(os.environ.get("SKIP") or r"^(boot|oring|dustseal|шланг|спираль|weld|cap@)")
ANG = [float(a) for a in os.environ.get("ANG", "-30.7,-25,-20,-15,-10,-5,0,5,10,15,20,25,30,35,40,41").split(",")]
rig = kin.Rig(); grp = {o.name: k for k in rig.g for o in rig.g[k]}; P = {}; T = {}; BX = {}
objs = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) and not skip.search(o.name)]
print("групп:", {k: len(v) for k, v in rig.g.items()}, "деталей", len(objs), flush=True)
for o in objs:
    V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); m = np.array(o.matrix_world); P[o.name] = V.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]; BX[o.name] = (P[o.name].min(0), P[o.name].max(0))


def tree(n):
    if n not in T:
        me = bpy.data.objects[n].data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t)
        T[n] = BVHTree.FromPolygons([Vector(p) for p in P[n]], t.reshape(-1, 3).tolist(), all_triangles=True)
    return T[n]


DIRS = [Vector(d).normalized() for d in ((0.731, 0.412, 0.544), (-0.377, 0.823, 0.425), (0.291, -0.518, 0.804), (-0.642, -0.335, -0.690), (0.517, 0.683, -0.516))]


def inside(t, p):
    v = 0
    for d in DIRS:
        n = 0; q = p.copy()
        for _ in range(200):
            h = t.ray_cast(q, d)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-5
        v += n % 2
    return v >= 4


def dist(a, b, M, lim):
    """Наименьшее расстояние вершин a (в осях b, матрица M) до поверхности b; отрицательное — глубина. Точка — в исходных осях b."""
    X = P[a] @ M[:3, :3].T + M[:3, 3]; lo, hi = BX[b]; k = np.nonzero(((X > lo - lim) & (X < hi + lim)).all(1))[0]
    if not len(k): return 9.0, None
    if len(k) > 6000: k = k[np.random.default_rng(1).choice(len(k), 6000, replace=False)]
    t = tree(b); best, bp = 9.0, None; deep = 0.0
    for i in k:
        p = Vector(X[i]); h = t.find_nearest(p, lim)
        if h[0] is None:
            continue
        d = h[3]
        if d < 0.0002: d = 0.0
        elif (p - h[0]).dot(h[1]) < 0 and inside(t, p): d = -d
        if d < best: best, bp = d, X[i]
    return best, bp


names = [o.name for o in objs]; C = np.array([(BX[n][0] + BX[n][1]) / 2 for n in names]); H = np.array([(BX[n][1] - BX[n][0]) / 2 for n in names]); gi = [grp.get(n, "НЕПОДВ") for n in names]
mov = [i for i, g in enumerate(gi) if g != "НЕПОДВ"]; base = {}; table = {}; order = sorted(ANG, key=abs)
for ang in order:
    mv, pose = rig.moves(math.radians(ang)); MM = {k: np.array(m) for k, m in mv.items()}; MM["НЕПОДВ"] = np.eye(4); res = {}
    c2 = np.array([MM[g][:3, :3] @ c + MM[g][:3, 3] for g, c in zip(gi, C)]); h2 = np.array([np.abs(MM[g][:3, :3]) @ h for g, h in zip(gi, H)])
    for i in mov:
        for j in np.nonzero((np.abs(c2[i] - c2) < h2[i] + h2 + NEAR).all(1))[0]:
            if gi[i] == gi[j] or (gi[j] != "НЕПОДВ" and j < i): continue
            a, b = names[i], names[j]; R1 = np.linalg.inv(MM[gi[j]]) @ MM[gi[i]]; d, p = dist(a, b, R1, NEAR); d2, p2 = dist(b, a, np.linalg.inv(R1), NEAR)
            if d2 < d: d, p, Mb = d2, p2, MM[gi[i]]
            else: Mb = MM[gi[j]]
            if p is None: continue
            q = Mb[:3, :3] @ np.array(p) + Mb[:3, 3]; q = (q[0], q[2], -q[1])
            if ang == 0: base[a, b] = d
            elif (a, b) in base and base[a, b] < 0.001 and d > base[a, b] - 0.0012: continue                 # посадка: глубина не растёт
            key = tuple(sorted((gi[i], gi[j]))); res.setdefault(key, []).append((d, a, b, q))
    print("УГОЛ %6.1f° | правое %6.1f° | рычаг %6.1f° | цилиндры %+.0f / %+.0f мм | ошибка тяг %.4f мм" % (ang, math.degrees(pose['thR']), math.degrees(pose['phi']), pose['ext_L'] * 1000, pose['ext_R'] * 1000,
          1000 * max(abs(pose['tie_err_L']), abs(pose['tie_err_R']))), "| %.0f с" % (time.time() - t0))
    for key, L in sorted(res.items(), key=lambda q: min(x[0] for x in q[1])):
        L = [x for x in L if ang != 0 or x[0] > 0.001 or x[0] < -0.0004]; L.sort()
        if L: table[ang, key] = L[0][0]
        for d, a, b, q in L[:int(os.environ.get("TOP", "3"))]:
            if d < 0.012: print("   %+7.1f мм  %-15s %s  x  %s  (%.3f; %.3f; %.3f)" % (d * 1000, "/".join(key), a[:46], b[:46], *q))
    sys.stdout.flush()
keys = sorted({k for _, k in table}); print("\nНАИМЕНЬШИЕ ЗАЗОРЫ, мм (пусто — больше %.0f)" % (NEAR * 1000)); print("%-20s" % "пара" + "".join("%7.0f" % a for a in ANG))
for k in keys: print("%-20s" % "/".join(k) + "".join(("%7.1f" % (table[a, k] * 1000)) if (a, k) in table else "      ·" for a in ANG))
