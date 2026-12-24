"""Оболочки и род каждой сетки; детали без опоры (ближайшая соседняя поверхность дальше 0,35 мм); болты без резьбы вокруг стержня."""
import bpy, os, numpy as np, collections, math
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
bpy.ops.wm.open_mainfile(filepath=os.environ["R"] + "/tx/inner/inner.blend"); O = list(bpy.data.collections["tx_inner"].objects); W, T, L, H = {}, {}, {}, {}; seen = {}
for o in O:
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); m = np.array(o.matrix_world); W[o.name] = P = V @ m[:3, :3].T + m[:3, 3]; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); T[o.name] = t.reshape(-1, 3); L[o.name], H[o.name] = P.min(0), P.max(0)
    if me.name not in seen:
        n = len(V); f = T[o.name]; c, lb = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (n, n)), directed=False); ne = 1.5 * len(f); seen[me.name] = (o.name.split(".")[0], c, c - (n - ne + len(f)) / 2)
print("ОБОЛОЧКИ > 1:", [(a, c) for a, c, g in seen.values() if c > 1 and not a.startswith(("bearing", "needle", "bolt", "tie"))]); print("РОД:", "; ".join("%s %d" % (a.split("@")[1], g) for a, c, g in seen.values() if a.split("@")[0] in ("carrier", "clutch_housing", "piston", "cover", "hub", "ring_gear", "ring_gear_drum", "drum", "plate", "sun_gear", "shaft", "clutch_cover", "cage", "collar", "retainer", "planet_pin", "pressure_plate", "clutch_plate")))
lo = np.array([L[o.name] for o in O]) - 4e-4; hi = np.array([H[o.name] for o in O]) + 4e-4; B = {}
bv = lambda n: B.setdefault(n, None) or B.__setitem__(n, BVHTree.FromPolygons(W[n].tolist(), T[n].tolist())) or B[n]
fl = []
for i, o in enumerate(O):
    k = [j for j in np.nonzero(((lo[i] < hi) & (lo < hi[i])).all(1))[0] if j != i]; P = W[o.name]; best = 9.0; rng = np.random.default_rng(0)
    for j in sorted(k, key=lambda j: np.linalg.norm((lo[j] + hi[j] - lo[i] - hi[i]))):
        q = P[((P > lo[j]) & (P < hi[j])).all(1)]; q = q if len(q) < 160 else q[rng.choice(len(q), 160, False)]; t = bv(O[j].name)
        for p in q:
            r = t.find_nearest(p, 0.002)[3]
            if r is not None and r < best: best = r
        if best > 3.5e-4:
            Q = W[O[j].name]; Q = Q[((Q > lo[i]) & (Q < hi[i])).all(1)]; Q = Q if len(Q) < 160 else Q[rng.choice(len(Q), 160, False)]; t = bv(o.name)
            for p in Q:
                r = t.find_nearest(p, 0.002)[3]
                if r is not None and r < best: best = r
        if best <= 3.5e-4: break
    if best > 3.5e-4: fl.append((o.name.split(".")[0], round(best * 1e3, 2)))
print("БЕЗ ОПОРЫ:", collections.Counter(a for a, b in fl), "мм", {a: b for a, b in fl})
bad = collections.Counter()
for o in O:                                                     # болт: у конца стержня вокруг резьбы должен быть металл соседа (8 лучей)
    if not o.name.startswith(("bolt", "tie_bolt", "plug@07043", "plug@7720")): continue
    P = W[o.name]; ax = np.array([1.0, 0, 0]); c = (L[o.name] + H[o.name]) / 2; u = P[:, 0]; r = np.linalg.norm(P[:, 1:] - c[1:], axis=1)
    if o.name.startswith("plug"): continue
    big = r > 0.8 * r.max(); hu = u[big].mean(); end = u.min() if hu > (u.min() + u.max()) / 2 else u.max(); s = 1 if hu > end else -1; d = r[abs(u - end) < 0.004].max(); hit = 0; near = [j for j in np.nonzero(((lo[O.index(o)] < hi) & (lo < hi[O.index(o)])).all(1))[0] if O[j] is not o]
    for z in (0.004, 0.008, 0.012):
        for a in range(8):
            v = (0, math.cos(a * .785), math.sin(a * .785)); p0 = (end + s * z, c[1], c[2])
            for j in near:
                h = bv(O[j].name).ray_cast(p0, v, d + 0.0015)
                if h[0] is not None and h[3] > d * 0.7: hit += 1; break
    if hit < 18: bad[o.name.split(".")[0]] += 1
print("БОЛТЫ БЕЗ РЕЗЬБЫ В СОСЕДЕ:", dict(bad))
