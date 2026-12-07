"""Проверка ног: пересечение левой и правой ноги (BVH) и наименьший зазор по высотам. python leg_contact.py -- file.blend"""
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["body_hunter"]
vg = {g.name: g.index for g in o.vertex_groups}; n = len(o.data.vertices); wl = np.zeros(n); wr = np.zeros(n)
for v in o.data.vertices:
    for g in v.groups:
        nm = o.vertex_groups[g.group].name
        if any(nm.startswith(p) for p in ("DEF-thigh", "DEF-shin", "DEF-foot", "DEF-toe")):
            if nm.endswith(".L") or ".L." in nm: wl[v.index] += g.weight
            if nm.endswith(".R") or ".R." in nm: wr[v.index] += g.weight
co = np.array([v.co[:] for v in o.data.vertices]); L = wl > 0.6; R = wr > 0.6
pL = [p.vertices[:] for p in o.data.polygons if all(L[i] for i in p.vertices)]; pR = [p.vertices[:] for p in o.data.polygons if all(R[i] for i in p.vertices)]
bL = BVHTree.FromPolygons(co.tolist(), pL); bR = BVHTree.FromPolygons(co.tolist(), pR); ov = bL.overlap(bR)
print("вершин ноги L %d, R %d; пересечений граней L×R: %d" % (L.sum(), R.sum(), len(ov)))
d, _ = cKDTree(co[R]).query(co[L]); zl = co[L, 2]
for z0 in np.arange(0.04, 0.84, 0.08):
    s = (zl >= z0) & (zl < z0 + 0.08)
    if s.any(): print("  z %.2f–%.2f: наименьший зазор %.1f мм" % (z0, z0 + 0.08, d[s].min() * 1e3))
zs = sorted(set(round(float(np.mean(co[list(pL[i]), 2])), 2) for i, j in ov)); print("высоты пересечений ног:", zs[:30])
