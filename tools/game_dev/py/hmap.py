"""Карта высот салона лучами сверху: python3 hmap.py <glb> <y начала> x0 x1 шаг z0 z1 шаг. Печатает высоту (мм) и наклон нормали."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[1]); V, F, N = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH": continue
    b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]
    for p in o.data.polygons: F.append([b + i for i in p.vertices]); N.append(o.name + "/" + (o.data.materials[p.material_index].name if o.data.materials else ""))
T = BVHTree.FromPolygons(V, F); y0 = float(a[2]); X = np.arange(float(a[3]), float(a[4]) + 1e-6, float(a[5])); Z = np.arange(float(a[6]), float(a[7]) + 1e-6, float(a[8])); seen = {}
print("x\\z   " + " ".join("%6.2f" % z for z in Z))
for x in X:
    r = []
    for z in Z:
        h = T.ray_cast(Vector((x, -z, y0)), Vector((0, 0, -1)))
        if h[0] is None: r.append("     —"); continue
        r.append("%4d%s" % (round(h[0].z * 1000), "%2d" % min(99, round(np.degrees(np.arccos(min(1, abs(h[1].z))))))))
        seen[N[h[2]]] = seen.get(N[h[2]], 0) + 1
    print("%5.2f " % x + " ".join(r))
print(seen)
