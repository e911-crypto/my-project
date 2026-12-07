"""Каре (оболочка-причёска Нияры из сборки V80) на модель с новым телом: перенос объектов hair/hair_t, сдвиг по совпадению свода головы,
проверка зазора «кожа головы — волосы» (лучом по нормали), где мало — оболочка выталкивается. python hunter_hair.py -- body.blend hairsrc.blend out.blend"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=S + a[1]); src = np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices]); srcH = src[src[:, 2] > 1.66]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]
dst = np.array([v.co[:] for v in bo.data.vertices]); dstH = dst[dst[:, 2] > 1.66]
off = np.array([np.median(dstH[:, 0]) - np.median(srcH[:, 0]), np.median(dstH[:, 1]) - np.median(srcH[:, 1]), dstH[:, 2].max() - srcH[:, 2].max()])
print("сдвиг причёски по своду головы: %s мм" % np.round(off * 1e3, 1))
with bpy.data.libraries.load(S + a[1]) as (s_, d_): d_.objects = [n for n in s_.objects if n in ("hair", "hair_t")]
dg = bpy.context.evaluated_depsgraph_get(); em = bo.evaluated_get(dg).to_mesh(); V = [v.co.copy() for v in em.vertices]
scalp = np.array([v.co[:] for v in em.vertices]); nrm = np.array([v.normal[:] for v in em.vertices]); sm_ = (scalp[:, 2] > 1.62) & (nrm[:, 2] > -0.3)
for o in d_.objects:
    sc.collection.objects.link(o); o.location = (o.location[0] + off[0], o.location[1] + off[1], o.location[2] + off[2])
bpy.context.view_layer.update(); bvh_s = BVHTree.FromPolygons([v.co[:] for v in em.vertices], [p.vertices[:] for p in em.polygons])
for o in d_.objects:
    me = o.data; M = np.array(o.matrix_world); co = np.array([v.co[:] for v in me.vertices]); W = co @ M[:3, :3].T + M[:3, 3]; mv = 0
    for i in range(len(W)):
        r = bvh_s.find_nearest(Vector(W[i]), 0.02)
        if r[0] is None: continue
        d = (W[i] - np.array(r[0])) @ np.array(r[1])
        if d < E("GAP", 0.003): W[i] = np.array(r[0]) + np.array(r[1]) * E("GAP", 0.003); mv += 1
    co = (W - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T; me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.update()
    print("%s: вершин %d, вытолкнуто из-под кожи головы %d" % (o.name, len(W), mv))
bpy.ops.wm.save_as_mainfile(filepath=S + a[2])
