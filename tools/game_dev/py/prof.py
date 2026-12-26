"""Профиль всех поверхностей вдоль z при заданных x: python3 prof.py <glb> x,x,.. z0 z1 шаг y0 y1 — все пересечения вертикального луча."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[1]); V, F, N = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH": continue
    b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]
    for p in o.data.polygons: F.append([b + i for i in p.vertices]); N.append(o.name + "/" + o.data.materials[p.material_index].name)
T = BVHTree.FromPolygons(V, F); y0, y1 = float(a[6]), float(a[7])
for x in map(float, a[2].split(",")):
    print("x", x)
    for z in np.arange(float(a[3]), float(a[4]) + 1e-6, float(a[5])):
        y = y1; r = []
        while len(r) < 7:
            h = T.ray_cast(Vector((x, -z, y)), Vector((0, 0, -1)))
            if h[0] is None or h[0].z < y0: break
            r.append("%d %s%s" % (round(h[0].z * 1000), N[h[2]], "" if h[1].z > 0 else "↓")); y = h[0].z - 1e-4
        print("  %.3f " % z, " | ".join(r))
