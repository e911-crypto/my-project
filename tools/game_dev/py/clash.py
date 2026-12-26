# clash.py <файл zz_dump> [шаблон A …] : пересечения предметов салона с остальными деталями; на пару — сколько граней, где и глубина ОЦЕНКА по рамке
import bpy, sys, struct, re, numpy as np
from mathutils.bvhtree import BVHTree
b = open(sys.argv[1], "rb").read(); o = 0; M = []
while o < len(b):
    n = struct.unpack_from("<I", b, o)[0]; nm = b[o + 4:o + 4 + n].decode(); o += 4 + n; v, k = struct.unpack_from("<II", b, o); o += 8
    V = np.frombuffer(b, np.float32, v * 3, o).reshape(-1, 3); o += v * 12; I = np.frombuffer(b, np.int32, k, o).reshape(-1, 3); o += k * 4; M.append((nm, V, I))
pat = re.compile("|".join(sys.argv[2:]) or "thing_|charm_|cord|Cord|fan"); A = [m for m in M if pat.search(m[0])]; print("деталей", len(M), "проверяется", len(A)); T = {}
def tree(m):
    if m[0] not in T or T[m[0]][1] is not m: T[m[0]] = (BVHTree.FromPolygons(m[1].tolist(), m[2].tolist(), epsilon=0.), m)
    return T[m[0]][0]
sh = lambda s: s.replace("sprung/body/", "").replace("CabinThings/", ""); own = lambda s: s.split("|")[0].rsplit("/", 2)[-2]; seen = set()
for a in A:
    lo, hi = a[1].min(0) - .002, a[1].max(0) + .002
    for m in M:
        if m is a or own(m[0]) == own(a[0]) and "thing_" in m[0] or (id(m), id(a)) in seen: continue
        seen.add((id(a), id(m))); q = m[1][m[2]]; k = np.all((q.max(1) >= lo) & (q.min(1) <= hi), 1)
        if not k.any(): continue
        t = BVHTree.FromPolygons(q[k].reshape(-1, 3).tolist(), np.arange(k.sum() * 3).reshape(-1, 3).tolist()); r = tree(a).overlap(t)
        if len(r):
            f = np.unique([i for i, _ in r]); p = a[1][a[2][f]].reshape(-1, 3); print("  %-34s × %-34s граней %5d  x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f" % (sh(a[0]), sh(m[0]), len(f), p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max(), p[:, 2].min(), p[:, 2].max()))
