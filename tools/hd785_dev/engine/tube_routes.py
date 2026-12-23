"""Трассы 12 трубок высокого давления (рис. 83) «на бумаге»: углы ломаных с рисунка + плоскость вдоль ряда → 3D; зазоры трубка–трубка и трубка–двигатель (сетки emix.blend цилиндра 1 L.H. повторены на все цилиндры).
Запуск: python3 tube_routes.py <emix.blend> [выход.json]. Оси двигателя, мм: x назад, y вверх, z влево."""
import json, math, os, sys
import numpy as np
import hd785_fuel_rails as FR
CA, SA = math.cos(math.radians(25)), math.sin(math.radians(25))
route, radii, rmax = FR.route, FR.radii, FR.rmax

def dense(P, R=None, step=3.0):
    out = [P[0]]; R = radii(P) if R is None else R
    for k in range(1, len(P) - 1):
        a, b = P[k - 1] - P[k], P[k + 1] - P[k]; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb; th = math.acos(max(-1, min(1, a @ b))); t = R[k - 1] / math.tan(th / 2); w = math.sin(th / 2)
        u = np.linspace(0, 1, 9)[:, None]; out += list(((1 - u) ** 2 * (P[k] + a * t) + 2 * u * (1 - u) * w * P[k] + u ** 2 * (P[k] + b * t)) / ((1 - u) ** 2 + 2 * u * (1 - u) * w + u ** 2))
    out.append(P[-1]); o = np.array(out); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; t = np.arange(0, q[-1], step); return np.stack([np.interp(t, q, o[:, j]) for j in range(3)], 1)

if __name__ == "__main__":
    P = {(s, n): route(s, n) for s in (1, -1) for n in range(1, 7)}
    for k, p in P.items():
        off = np.abs(p[:, 2]) * CA - p[:, 1] * SA; h = p[:, 1] * CA + np.abs(p[:, 2]) * SA - 474; print(k, " ".join("(%.0f %.0f %.0f|h%.0f o%.0f)" % (*q, a, b) for q, a, b in zip(p, h, off)), "R", radii(p), "длина %.0f" % (3 * len(dense(p))))
    D = {k: dense(p) for k, p in P.items()}; ks = list(D); print("трубка–трубка, зазор < 8 мм:")
    for i in range(12):
        for j in range(i + 1, 12):
            if ks[i][0] != ks[j][0]: continue
            q = np.linalg.norm(D[ks[i]][:, None] - D[ks[j]][None], axis=2); m = np.unravel_index(q.argmin(), q.shape)
            if q[m] - 8 < 8: print("  ", ks[i], ks[j], "%.1f" % (q[m] - 8), D[ks[i]][m[0]].round(0))
    import bpy
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    import hd785_head as HH
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); T = []; M0 = np.array(HH.head_matrix(1, 0))
    for o in bpy.data.objects:
        if o.type != "MESH" or len(o.data.polygons) < 1: continue
        col = o.users_collection[0].name; n = len(o.data.vertices); c = np.empty(n * 3); o.data.vertices.foreach_get("co", c); w = np.array(o.matrix_world); c = c.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        T.append((o.name, col, BVHTree.FromPolygons([Vector(q) for q in c], [tuple(f.vertices) for f in o.data.polygons]), c.min(0) - .03, c.max(0) + .03))
    print("сеток", len(T), "| трубка–двигатель, зазор < 6 мм:")
    for k, d in D.items():
        b = np.c_[d[:, 0], -d[:, 2], d[:, 1]] / 1e3; b = b[int(24 / 3) if 1 else 0:]; R = {}
        def test(q, sel, note):
            for nm, col, t, lo, hi in T:
                if col not in sel or not ((q > lo) & (q < hi)).all(1).any(): continue
                for x in q[((q > lo) & (q < hi)).all(1)]:
                    p, nn, f, dd = t.find_nearest(Vector(x), .03)
                    if p is not None:
                        g = (dd if (Vector(x) - p).dot(nn) > 0 or dd > .012 else -dd) * 1e3 - 4; m = R.get((nm, note))
                        if m is None or g < m[0]: R[(nm, note)] = (g, x)
        test(b, ("blk",), "")
        for i in range(6):
            W = np.linalg.inv(np.array(HH.head_matrix(k[0], i))); q = np.c_[b, np.ones(len(b))] @ (M0 @ W).T; test(q[:, :3], ("head1", "vt1", "inj1"), "ц%d" % (i + 1))
        for (nm, note), (g, x) in sorted(R.items(), key=lambda a: a[1][0]):
            if g < 6: print("  ", k, "%6.1f" % g, nm, note, (np.array([x[0], x[2], -x[1]]) * 1e3).round(0))
    if len(sys.argv) > 2: json.dump({"%d,%d" % k: p.round(1).tolist() for k, p in P.items()}, open(sys.argv[2], "w"))
