"""Фактический низ кузова над лонжероном: лучи снизу вверх в сетке x 0,67…0,89, z с шагом 0,05 → min y попадания."""
import sys
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/bodyfix3")
import bpy, json
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import body_views as BV
bpy.ops.wm.read_factory_settings(use_empty=True)
body = BV.place(BV.imp(sys.argv[1]), Matrix.Translation(BV.B(*BV.PIV)))
dg = bpy.context.evaluated_depsgraph_get()
vs, fs = [], []
for o in body:
    if o.type != 'MESH': continue
    me = o.evaluated_get(dg).to_mesh(); me.transform(o.matrix_world)
    b = len(vs); vs += [v.co.copy() for v in me.vertices]; fs += [tuple(i + b for i in p.vertices) for p in me.polygons]
T = BVHTree.FromPolygons(vs, fs)
res = {}
for k in range(0, 121):
    z = 1.60 - 0.04 * k
    row = []
    for x in (0.67, 0.70, 0.73, 0.76, 0.79, 0.82, 0.85, 0.89):
        best = None
        for sx in (1, -1):
            h = T.ray_cast(BV.B(sx * x, 1.0, z), Vector((0, 0, 1)))
            if h[0] is not None:
                y = h[0].z
                best = y if best is None else min(best, y)
        row.append(best)
    res[round(z, 3)] = row
    ok = [v for v in row if v is not None]
    print('z %6.2f  низ кузова над рамой: min %s  (x0,67 %s)' % (z, '%.3f' % min(ok) if ok else '—', '%.3f' % row[0] if row[0] else '—'))
json.dump(res, open(sys.argv[2], 'w'))
