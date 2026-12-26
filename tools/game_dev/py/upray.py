import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True)
for g in a[6:]: bpy.ops.import_scene.gltf(filepath=g)
V, F, N = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH": continue
    b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]
    for p in o.data.polygons: F.append([b + i for i in p.vertices]); N.append(o.name + "/" + o.data.materials[p.material_index].name)
T = BVHTree.FromPolygons(V, F); y0 = float(a[1])
for x in map(float, a[2].split(",")):
    for z in np.arange(float(a[3]), float(a[4]) + 1e-6, float(a[5])):
        h = T.ray_cast(Vector((x, -z, y0)), Vector((0, 0, 1))); print("%.2f %.2f %s" % (x, z, "—" if h[0] is None else "%d %s" % (round(h[0].z * 1000), N[h[2]])))
