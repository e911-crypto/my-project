"""Стоячая модель: пересечения кожи частей тела (подмышки и т.п.) — найти числом и развести упором мягких тканей.
python stand_fix.py -- in.blend out.blend"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree as BT
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
P = np.array([v.co[:] for v in me.vertices]); N = len(P); vgn = {g.index: g.name for g in bo.vertex_groups}
cat = np.zeros(N, int)
for v in me.vertices:
    best, bw = None, 0
    for g in v.groups:
        if g.weight > bw: bw, best = g.weight, vgn[g.group]
    if not best: continue
    sd = 1 if best.endswith(".L") or ".L." in best else 2
    if any(k in best for k in ("upper_arm", "forearm", "hand", "f_", "thumb", "palm")): cat[v.index] = sd
    elif any(k in best for k in ("thigh", "shin", "foot", "toe")): cat[v.index] = 2 + sd
polys = [p.vertices[:] for p in me.polygons]; pc = np.array([np.bincount(cat[list(p)], minlength=5).argmax() for p in polys])
adj = {}
for e in me.edges: x, y = e.vertices; adj.setdefault(x, set()).add(y); adj.setdefault(y, set()).add(x)
nbl = [np.array(sorted(adj.get(i, ())), int) for i in range(N)]
def nring(vs, k):
    r = set(vs)
    for _ in range(k):
        r2 = set(r)
        for v in r: r2 |= adj.get(v, set())
        r = r2
    return r
PAIRS = ((1, 0), (2, 0), (3, 0), (4, 0), (3, 4), (1, 3), (2, 4))
def bad(P):
    tr = {k: (BT.FromPolygons([Vector(p) for p in P], [polys[i] for i in np.where(pc == k)[0]]), np.where(pc == k)[0]) for k in range(5)}; out = []
    for a_, b_ in PAIRS:
        for i, j in tr[a_][0].overlap(tr[b_][0]):
            fi, fj = tr[a_][1][i], tr[b_][1][j]; si, sj = set(polys[fi]), set(polys[fj])
            if si & sj or nring(si, 1) & sj: continue
            out.append((fi, fj))
    return out
def fn(P, f):
    n = np.zeros(3)
    for t in range(len(f)): n += np.cross(P[f[t]], P[f[(t + 1) % len(f)]])
    return n / (np.linalg.norm(n) + 1e-12)
G = 0.0008
for rnd in range(int(E("R", 80))):
    pr = bad(P); print("круг %d: пар граней %d" % (rnd, len(pr))) if rnd % 5 == 0 or not pr else None
    if not pr: break
    D = np.zeros_like(P); C = np.zeros(N)
    for fi, fj in pr:
        for f1, f2 in ((fi, fj), (fj, fi)):
            n2 = fn(P, polys[f2]); c2 = P[list(polys[f2])].mean(0)
            for v in polys[f1]:
                d = np.dot(P[v] - c2, n2)
                if d < G: D[v] += n2 * (G - d) * 0.6; C[v] += 1
    m = C > 0; D[m] /= C[m][:, None]; band = np.array(sorted(nring(np.where(m)[0].tolist(), 3))); Dm = D.copy()
    for _ in range(4):
        L = np.array([Dm[nbl[i]].mean(0) if len(nbl[i]) else np.zeros(3) for i in band]); Dm[band] = np.where(m[band][:, None], D[band], L)
    P += Dm
print("итог: пересекающихся пар граней %d" % len(bad(P)))
me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
