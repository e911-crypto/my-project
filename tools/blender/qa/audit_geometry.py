"""Геометрическая часть полного аудита самосвала (22.12.2026): по всей собранной сцене за один проход.

  python3 audit_geometry.py <show.blend> <out.json> [виды.npz]

1) сетки: граничные рёбра и рёбра с числом граней ≠ 2 (по каждой отдельной сетке, до слияния и после слияния совпадающих вершин ≤ 1 мкм);
2) дубли: одна и та же деталь дважды в одной точке (рамка вершин совпала до 0,5 мм и имя без суффикса одинаковое);
3) вне габарита: ниже земли (y < −0,005 м) или вне рамки машины (|x| > 3,45, z вне −5,6…5,5, y > 6,0);
4) висящие: связность по касанию (4 мм) всех видимых деталей; компонента без рамы — висит;
5) силуэты сбоку и сзади по коллекциям (для наложения на чертёж) — в npz."""
import collections
import json
import sys
import time

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

src, out = sys.argv[1], sys.argv[2]
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=src)
bpy.context.view_layer.update()
objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and len(o.data.vertices)]
print("OBJ", len(objs), "%.0f c" % (time.time() - t0), flush=True)


def base(n):
    return n[:-4] if len(n) > 4 and n[-4] == '.' and n[-3:].isdigit() else n


MESH = {}


def edges_bad(me):
    """(граничных, немногообразных) до и после слияния вершин ближе 1 мкм."""
    n = len(me.loops)
    if not n:
        return (0, 0, 0, 0)
    ev = np.empty(n, np.int32); me.loops.foreach_get("edge_index", ev)
    c = np.bincount(ev, minlength=len(me.edges)); r = [int((c == 1).sum()), int((c > 2).sum())]
    if r == [0, 0]:
        return (0, 0, 0, 0)
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = np.round(V.reshape(-1, 3) * 1e6).astype(np.int64)
    _, inv = np.unique(V, axis=0, return_inverse=True); inv = inv.reshape(-1)
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = np.sort(inv[E.reshape(-1, 2)], axis=1)
    key = E[:, 0].astype(np.int64) * (inv.max() + 1) + E[:, 1]; keep = E[:, 0] != E[:, 1]
    _, ki = np.unique(key, return_inverse=True); cc = np.zeros(ki.max() + 1, np.int64); np.add.at(cc, ki.reshape(-1), np.where(keep, c, 0))
    return (r[0], r[1], int((cc % 2 == 1).sum()), int((cc > 2).sum()))


rows, B, W = [], np.zeros((len(objs), 6)), {}
for i, o in enumerate(objs):
    me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    M = np.array(o.matrix_world); P = V @ M[:3, :3].T + M[:3, 3]; B[i, :3] = P.min(0); B[i, 3:] = P.max(0)
    if me.name not in MESH:
        MESH[me.name] = edges_bad(me)
    rows.append((o.name, o.users_collection[0].name if o.users_collection else "", MESH[me.name]))
print("MESHES", len(MESH), "%.0f c" % (time.time() - t0), flush=True)
bad = [(n, c, e) for n, c, e in rows if e[2] or e[3]]
print("НЕЗАМКНУТЫЕ после слияния", len(bad), dict(collections.Counter(c for _, c, _ in bad)), flush=True)
d = collections.defaultdict(list)
for i, (n, c, _) in enumerate(rows):
    d[(base(n).split('@')[0],) + tuple(np.round(B[i] * 2000).astype(int))].append(n)
dup = [v for v in d.values() if len(v) > 1]
print("ДУБЛИ", len(dup), dup[:10], flush=True)
oob = [rows[i][0] for i in range(len(objs)) if B[i, 2] < -0.005 or B[i, 5] > 6.0 or max(abs(B[i, 0]), abs(B[i, 3])) > 3.45 or -B[i, 4] < -5.6 or -B[i, 1] > 5.5]
print("ВНЕ ГАБАРИТА", len(oob), oob[:12], flush=True)
json.dump({"bad": bad, "dup": dup, "oob": oob}, open(out, "w"), ensure_ascii=False)
if len(sys.argv) > 3:       # силуэты по коллекциям: метка ближайшей к зрителю детали, 389.1 пкс/м пополам
    K = 194.55; res = {}
    names = sorted({r[1] for r in rows}); ci = {n: k + 1 for k, n in enumerate(names)}
    for tag, (a, sa, b, dep, sd) in {"left": (1, 1, 2, 0, 1), "rear": (0, -1, 2, 1, 1), "top": (1, 1, 0, 2, 1)}.items():
        L = np.zeros((1400, 2400), np.uint8); Z = np.full(L.shape, -1e9, np.float32); I = np.zeros(L.shape, np.int32)
        for i, o in enumerate(objs):
            me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
            M = np.array(o.matrix_world); P = (V @ M[:3, :3].T + M[:3, 3]).astype(np.float32)
            me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
            A = P[T]; w = np.abs(A - np.roll(A, 1, 1)).max((1, 2)) * K
            U = [P]
            for lo, hi, k in ((1, 4, 4), (4, 12, 12), (12, 40, 40), (40, 1e9, 160)):
                m = (w > lo) & (w <= hi)
                if m.any():
                    q = np.stack(np.meshgrid(np.arange(k + 1), np.arange(k + 1)), -1).reshape(-1, 2) / k; q = q[q.sum(1) <= 1.0001]
                    for s in np.array_split(np.nonzero(m)[0], max(1, int(m.sum() * len(q) / 4e6))):
                        t = A[s]; U.append((t[:, None, 0] + q[None, :, :1] * (t[:, None, 1] - t[:, None, 0]) + q[None, :, 1:] * (t[:, None, 2] - t[:, None, 0])).reshape(-1, 3))
            for Q in U:
                x = (Q[:, a] * sa * K + 1200).astype(int); y = (1350 - Q[:, b] * K).astype(int) if tag != "top" else (700 - Q[:, b] * K).astype(int); z = Q[:, dep] * sd
                k = (x >= 0) & (x < 2400) & (y >= 0) & (y < 1400); x, y, z = x[k], y[k], z[k]; o_ = np.argsort(z); x, y, z = x[o_], y[o_], z[o_]
                f = z > Z[y, x]; x, y, z = x[f], y[f], z[f]; Z[y, x] = z; L[y, x] = ci[rows[i][1]]; I[y, x] = i + 1
        res[tag] = L; res[tag + "_id"] = I; res[tag + "_z"] = Z
        print("ВИД", tag, "%.0f c" % (time.time() - t0), flush=True)
    np.savez_compressed(sys.argv[3], names=np.array(names), objn=np.array([r[0] for r in rows]), **res)
# висящие
N = len(objs); par = list(range(N)); tol = 0.004; T = {}


def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x


def tree(i):
    if i not in T:
        o = objs[i]; me = o.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        M = np.array(o.matrix_world); P = V @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles()
        q = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", q); q = q.reshape(-1, 3)
        T[i] = (BVHTree.FromPolygons(P.tolist(), q.tolist()), P[::max(1, len(P) // 250)].tolist())
        if len(T) > 900:
            for k in list(T)[:300]:
                if k != i: del T[k]
    return T[i]


order = np.argsort(-np.prod(B[:, 3:] - B[:, :3], axis=1))
for c, i in enumerate(order):
    cand = np.where(np.all(B[:, :3] <= B[i, 3:] + tol, axis=1) & np.all(B[:, 3:] >= B[i, :3] - tol, axis=1))[0]
    for j in cand:
        if j == i or find(i) == find(j):
            continue
        ta, va = tree(i); tb, vb = tree(j)
        if any(tb.find_nearest(v, tol)[0] is not None for v in va) or any(ta.find_nearest(v, tol)[0] is not None for v in vb) or ta.overlap(tb):
            par[find(i)] = find(j)
    if c % 1000 == 0:
        print("связность", c, "%.0f c" % (time.time() - t0), flush=True)
comp = collections.defaultdict(list)
for i in range(N):
    comp[find(i)].append(i)
root = find([i for i, r in enumerate(rows) if r[0].startswith('frame_weldment')][0]); fl = []
for r, m in sorted(comp.items(), key=lambda kv: -len(kv[1])):
    if r != root:
        fl.append([[rows[i][0], rows[i][1], np.round(B[i], 3).tolist()] for i in m])
print("КОМПОНЕНТ", len(comp), "с рамой", len(comp[root]), "висит групп", len(fl), "деталей", sum(map(len, fl)), flush=True)
for f in fl[:60]:
    print("  ", len(f), f[0][0], f[0][1], f[0][2], flush=True)
json.dump({"bad": bad, "dup": dup, "oob": oob, "floating": fl}, open(out, "w"), ensure_ascii=False)
print("ГОТОВО %.0f c" % (time.time() - t0))
