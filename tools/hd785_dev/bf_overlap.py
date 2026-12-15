"""Пересечения кузов ↔ рама: центры треугольников КУЗОВА в парах (кластеры 5 см) и глубина (луч из центра треугольника рамы)."""
import sys
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/bodyfix3")
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import body_views as BV
bpy.ops.wm.read_factory_settings(use_empty=True)
body = BV.place(BV.imp(sys.argv[1]), Matrix.Translation(BV.B(*BV.PIV)))
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=sys.argv[2])
frame = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
dg = bpy.context.evaluated_depsgraph_get()
def tm(o):
    me = o.evaluated_get(dg).to_mesh(); me.transform(o.matrix_world)
    return me, BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
bms = [(o.name,) + tm(o) for o in body if o.type == 'MESH']
tot = 0
for o in frame:
    me, t = tm(o)
    for bn, bme, bt in bms:
        pr = bt.overlap(t)
        if not pr: continue
        tot += len(pr)
        cl = {}
        for i, j in pr:
            c = bme.polygons[i].center; g = (round(c.x / 0.05) * 0.05, round(c.z / 0.05) * 0.05, round(-c.y / 0.05) * 0.05)
            cl.setdefault(g, set()).add(i)
        print('РАМА %s ↔ кузов: %d пар' % (o.name, len(pr)))
        for g, js in sorted(cl.items(), key=lambda kv: (kv[0][2], kv[0][0])):
            print('   кузов x %+.2f y %.2f z %+.2f: %d тр.' % (g + (len(js),)))
print('ВСЕГО пар', tot)
