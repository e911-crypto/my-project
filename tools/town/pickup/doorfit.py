"""Точки борта двери под знак: x поверхности в сетке 3×3. python3 doorfit.py <glb> <узел> y z w h"""
import sys, bpy, numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); o = bpy.data.objects[sys.argv[2]]; bpy.context.view_layer.update(); M = np.array(o.matrix_world)
V = np.array([v.co for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]; V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); t = BVHTree.FromPolygons(V.tolist(), [tuple(p.vertices) for p in o.data.polygons]); y, z, w, h = map(float, sys.argv[3:7])
for b in (1, 0, -1): print(*["%.4f" % (lambda q: q[0].x if q[0] else float("nan"))(t.ray_cast((1.5, y + b * h / 2, z + a * w / 2), (-1, 0, 0))) for a in (1, 0, -1)])
