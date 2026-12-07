"""Затенение складки между бёдрами и паха (по геометрии, лучами): чем теснее щель, тем темнее; форма тела НЕ меняется, рельеф не добавляется.
python crotch_ao.py -- in.blend out.blend   (env AMIN — самый тёмный тон, ZLO/ZHI — зона по высоте, NRAY, REACH)"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); em = ev.to_mesh(); em.calc_loop_triangles()
bvh = BVHTree.FromPolygons([v.co[:] for v in em.vertices], [t.vertices[:] for t in em.loop_triangles])
co = np.array([v.co[:] for v in me.vertices]); nrm = np.array([v.normal[:] for v in me.vertices]); n = len(co)
zlo, zhi = E("ZLO", 0.55), E("ZHI", 1.00); zone = np.nonzero((co[:, 2] > zlo) & (co[:, 2] < zhi) & (np.abs(co[:, 0]) < E("XM", 0.16)))[0]
K = int(E("NRAY", 64)); i_ = np.arange(K) + 0.5; phi = np.arccos(1 - 2 * i_ / K); th = np.pi * (1 + 5 ** 0.5) * i_; D = np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]
free = np.ones(n); reach = E("REACH", 0.14)
for i in zone:
    nv = nrm[i] / np.linalg.norm(nrm[i]); dd = D[D @ nv > 0.10]; p = Vector(co[i] + nv * 0.0035)
    hit = 0.0
    for d in dd:
        h = bvh.ray_cast(p, Vector(d), reach)
        if h[0] is not None: hit += 1.0 - h[3] / reach * 0.6          # близкое препятствие затеняет сильнее далёкого
    free[i] = 1.0 - hit / len(dd)
ed = np.array([e.vertices[:] for e in me.edges]); A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (n, n)).tocsr(); dg_ = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
for _ in range(int(E("SMI", 4))): free = 0.5 * free + 0.5 * (A @ free) / dg_
amin = E("AMIN", 0.22); gam = E("GAM", 1.15); ao_new = amin + (1 - amin) * np.clip(free, 0, 1) ** gam
ca = me.color_attributes.get("ao") or me.color_attributes.new("ao", 'FLOAT_COLOR', 'POINT'); old = np.array([d.color[0] for d in ca.data]) if len(ca.data) else np.ones(n)
res = old.copy(); res[zone] = np.minimum(old[zone], ao_new[zone])
for i, d in enumerate(ca.data): d.color = (res[i], res[i], res[i], 1.0)
print("затенение складки между бёдрами: вершин %d, самая тёмная %.2f, тёмнее 0.6: %d" % (len(zone), res[zone].min(), (res[zone] < 0.6).sum()))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
