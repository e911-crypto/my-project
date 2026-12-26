import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1])
V, F = [], []; keep = set(sys.argv[2].split(","))
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.name.split(".")[0] not in keep: continue
    b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]
    for p in o.data.polygons:
        m = o.data.materials[p.material_index].name.split(".")[0]
        if m in ("wall", "ceil", "lino", "body", "chassis", "alu", "glass"): F.append([b + i for i in p.vertices])
T = BVHTree.FromPolygons(V, F)
def ray(p, d):      # оси игры
    h = T.ray_cast(Vector((p[0], -p[2], p[1])), Vector((d[0], -d[2], d[1])))
    return None if h[0] is None else (round(h[0].x, 3), round(h[0].z, 3), round(-h[0].y, 3))
print("стены x:")
for y in (.9, 1.1, 1.4, 1.55, 1.75, 2.2, 2.55, 2.65, 2.72, 2.78):
    print(y, [(z, (ray((0, y, z), (1, 0, 0)) or [0])[0], (ray((0, y, z), (-1, 0, 0)) or [0])[0]) for z in (2.3, 1.9, 1.5, 1.05, .5, 0., -.6, -1.2, -2.1, -3.0, -3.6)])
print("потолок y:")
for x in (0, .3, .5, .7, .85, .95, 1.0): print(x, [(z, (ray((x, 2.3, z), (0, 1, 0)) or [0, 0])[1]) for z in (2.7, 2.4, 1.9, 1.4, .9, .5, 0., -.6, -1.2, -1.6, -2.1, -3.0, -3.5)])
print("пол y:")
for x in (-1.12, -1.05, -1.0, -.9, -.8, -.7, -.6, -.5, 0, .6, 1.0): print(x, [(z, (ray((x, 1.5, z), (0, -1, 0)) or [0, 0])[1]) for z in (2.4, 1.6, 1.2, 1.0, .95, .9, .7, .54, .3, .15, .1, 0., -.6, -1.4, -1.8, -2.2, -2.6, -3.4)])
print("корма z:", [(y, (ray((0, y, -2.5), (0, 0, -1)) or [0, 0, 0])[2]) for y in (.9, 1.2, 1.5, 1.7, 2.2, 2.7)])
for z in (.1, .2, .54, .9, .98): print("ступени при z", z, [(x, (ray((x, 1.5, z), (0, -1, 0)) or [0, 0])[1]) for x in (-1.14, -1.1, -1.05, -1., -.95, -.9, -.85, -.8, -.7, -.6)])
