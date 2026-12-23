"""solid.py <blend> <regex> "x,y,z;…" — в каких деталях лежит точка (мм, оси двигателя), 5 лучей."""
import bpy, sys, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
f, rx, pts = sys.argv[1:4]
with bpy.data.libraries.load(f) as (s, d): d.objects = [n for n in s.objects if re.search(rx, n)]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
T = [(o.name, BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])) for o in d.objects if o.type == "MESH"]
DD = [Vector(v).normalized() for v in ((.31, .52, .79), (-.71, .33, .62), (.45, -.81, .37), (-.2, -.6, .77), (.9, .1, .42))]
def inside(t, p):
    k = 0
    for d in DD:
        q = p.copy(); n = 0
        while n < 200:
            h = t.ray_cast(q, d)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-6
        k += n % 2
    return k >= 4
for s in pts.split(";"):
    x, y, z = [float(v) / 1e3 for v in s.split(",")]; p = Vector((x, -z, y)); print(s, [n for n, t in T if inside(t, p)])
